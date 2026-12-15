# চালু করার নিয়ম (একবারই করতে হবে)

1. github.com এ ফ্রি অ্যাকাউন্ট খুলুন। New repository, নাম দিন `signal-bot`, Public রাখুন।
2. `bot.py` আপলোড করুন (Add file > Upload files)।
3. Add file > Create new file দিয়ে এই তিনটি ফাইল বানান। নামের ঘরে পুরো পাথ লিখে ভেতরের লেখা কপি-পেস্ট করুন:
   - `docs/index.html`
   - `docs/data.json` (ভেতরে শুধু `{}`)
   - `.github/workflows/bot.yml`
4. console.anthropic.com থেকে API key নিন এবং কিছু ক্রেডিট যোগ করুন। সেখানে মাসিক খরচের সীমা (spend limit) অবশ্যই দিন।
5. Repository > Settings > Secrets and variables > Actions > New repository secret।
   নাম `ANTHROPIC_API_KEY`, মান আপনার key। Key কখনো কোডের ভেতরে লিখবেন না।
6. Settings > Pages > Deploy from a branch > `main`, ফোল্ডার `/docs` > Save।
7. Actions ট্যাব > signal-bot > Run workflow (প্রথমবার পরীক্ষা)।

আপনার পেজ: `https://আপনার-ইউজারনেম.github.io/signal-bot/`

## জানা দরকার
- বট প্রায় ৩০ মিনিট পর পর চলে। GitHub মাঝে মাঝে দেরি করে।
- শুধু High impact USD নিউজের ২৪ ঘণ্টা আগে থেকে AI সার্চ করে, তাতে খরচ কমে।
- ১০০ হলো সর্বোচ্চ সীমা। সত্যি যত মতামত পাওয়া যাবে তত দেখাবে, প্রায়ই ১০০-র অনেক কম হবে।
- সার্চ ফি প্রতি ১০০০ সার্চে $10। ডিফল্টে প্রতি রানে সর্বোচ্চ ১০টি সার্চ, সাথে AI token খরচ আলাদা।
- AI ভুল বুঝতে পারে। ট্রেডের আগে সোর্স লিংক খুলে দেখুন।
