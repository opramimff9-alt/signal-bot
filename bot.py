"""News signal bot. Runs every 30 minutes, writes docs/data.json.
Every opinion it keeps must have a link that really appeared in a web search result."""
import json, os, re, urllib.request
from datetime import datetime, timedelta, timezone
from urllib.parse import urlparse

FEED = "https://nfs.faireconomy.media/ff_calendar_thisweek.json"   # Forex Factory weekly export
DATA = "docs/data.json"
MODEL = os.getenv("MODEL", "claude-haiku-5-5")
MAX_SEARCHES = int(os.getenv("MAX_SEARCHES", "5"))
TARGET = 100

def now_utc():
    return datetime.now(timezone.utc)

def parse(t):
    return datetime.fromisoformat(t).astimezone(timezone.utc)

def fetch_calendar():
    req = urllib.request.Request(FEED, headers={"User-Agent": "Mozilla/5.0 news-signal-bot"})
    with urllib.request.urlopen(req, timeout=30) as r:
        rows = json.load(r)
    events = {}
    for x in rows:
        if x.get("country") != "USD" or x.get("impact") != "High":
            continue
        key = parse(x["date"]).isoformat()
        events.setdefault(key, []).append(
            {"title": x["title"], "forecast": x.get("forecast", ""), "previous": x.get("previous", "")})
    return [{"time": k, "items": v} for k, v in sorted(events.items())]

def ask(client, prompt):
    """One AI call with web search. Returns (text, set of URLs the search really returned)."""
    messages = [{"role": "user", "content": prompt}]
    text, urls = "", set()
    for _ in range(4):
        r = client.messages.create(
            model=MODEL, max_tokens=8000, messages=messages,
            tools=[{"type": "web_search_20250305", "name": "web_search", "max_uses": MAX_SEARCHES}])
        for b in r.content:
            if b.type == "text":
                text += b.text
            elif b.type == "web_search_tool_result" and isinstance(b.content, list):
                urls.update(i.url for i in b.content)
        if r.stop_reason != "pause_turn":
            break
        messages.append({"role": "assistant", "content": r.content})
    return text, urls

def json_array(text):
    for m in re.finditer(r"\[", text):
        try:
            v, _ = json.JSONDecoder().raw_decode(text[m.start():])
            if isinstance(v, list) and all(isinstance(i, dict) for i in v):
                return v
        except ValueError:
            pass
    return []

def domain(url):
    return urlparse(url).netloc.lower().removeprefix("www.")

def collect(client, event, kind, have):
    """kind = 'website' or 'expert'. Adds only new, sourced opinions to `have`."""
    names = ", ".join(i["title"] for i in event["items"])
    fc = "; ".join(f'{i["title"]} forecast {i["forecast"] or "n/a"}, previous {i["previous"] or "n/a"}' for i in event["items"])
    key = "site" if kind == "website" else "name"
    known = ", ".join(x[key] for x in have) or "none"
    what = ("different websites" if kind == "website"
            else "different named analysts, economists or bank research teams")
    text, urls = ask(client, f"""Today is {now_utc():%Y-%m-%d %H:%M} UTC. Upcoming US release: {names} at {event["time"]}.
{fc}
Search the web for {what} discussing THIS upcoming release and what they expect for gold.
Already collected, skip these: {known}.
Rules: only report what a page you found actually says. Never guess or fill in. Ignore pages about earlier months.
"stance" is "up" or "down" (their expectation for GOLD), or "neutral". If they only discuss the data
and give no view that implies a gold direction, use "neutral". Fewer results is fine.
Finish with only a JSON array: [{{"name": "person, team or page", "stance": "up|down|neutral", "why": "one short sentence", "url": "exact url from search"}}]""")
    for o in json_array(text):
        url, name, stance = o.get("url"), str(o.get("name", "")).strip(), o.get("stance")
        if url not in urls or not name or stance not in ("up", "down", "neutral") or len(have) >= TARGET:
            continue
        item = {"name": name, "site": domain(url), "stance": stance, "why": str(o.get("why", ""))[:200], "url": url}
        if item[key].lower() not in {x[key].lower() for x in have}:
            have.append(item)

def find_actual(client, event):
    names = ", ".join(i["title"] for i in event["items"])
    text, urls = ask(client, f"""The US release {names} was published at {event["time"]}.
Search for the officially released actual values for that exact release. Do not guess; omit anything not found.
Finish with only a JSON array: [{{"title": "...", "actual": "...", "url": "exact url from search"}}]""")
    return [a for a in json_array(text) if a.get("url") in urls]

def score(opinions):
    up = sum(o["stance"] == "up" for o in opinions)
    down = sum(o["stance"] == "down" for o in opinions)
    n = up + down
    return {"found": len(opinions), "up": up, "down": down, "neutral": len(opinions) - n,
            "up_pct": round(100 * up / n) if n else None}

def run(client, calendar, data, now):
    data["calendar"] = calendar
    near = [e for e in calendar if -3 * 3600 <= (parse(e["time"]) - now).total_seconds() <= 24 * 3600]
    just_out = [e for e in near if parse(e["time"]) <= now]
    ahead = [e for e in near if parse(e["time"]) > now]
    events = data.setdefault("events", {})
    for e in just_out[-1:] + ahead[:1]:
        rec = events.setdefault(e["time"], {"websites": [], "experts": []})
        rec["items"] = e["items"]
        if parse(e["time"]) > now:
            collect(client, e, "website", rec["websites"])
            collect(client, e, "expert", rec["experts"])
        elif not rec.get("actual"):
            rec["actual"] = find_actual(client, e)
        rec["website_score"] = score(rec["websites"])
        rec["expert_score"] = score(rec["experts"])
    for k in sorted(events)[:-12]:
        del events[k]
    data["updated"] = now.isoformat()
    return data

def main():
    import anthropic
    try:
        with open(DATA) as f:
            data = json.load(f)
    except (OSError, ValueError):
        data = {}
    try:
        calendar = fetch_calendar()
    except Exception as ex:          # feed down or rate limited: keep the last schedule
        print("Calendar failed:", ex)
        calendar = data.get("calendar", [])
    run(anthropic.Anthropic(), calendar, data, now_utc())
    with open(DATA, "w") as f:
        json.dump(data, f, indent=1)

if __name__ == "__main__":
    main()
