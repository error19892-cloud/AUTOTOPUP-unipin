# 🎮 Free Fire Auto TopUp Telegram Bot

## Setup করার নিয়ম

### ধাপ ১ — Bot Token নিন
1. Telegram এ @BotFather তে যান
2. /newbot লিখুন
3. Bot এর নাম দিন
4. Token কপি করুন

### ধাপ ২ — Admin ID বের করুন
1. Telegram এ @userinfobot তে যান
2. /start লিখুন
3. আপনার ID নোট করুন

### ধাপ ৩ — bot.py এ config দিন
```python
BOT_TOKEN = "আপনার Bot Token"
ADMIN_ID  = আপনার Telegram ID
```

### ধাপ ৪ — Install করুন
```bash
pip install -r requirements.txt
```

### ধাপ ৫ — চালু করুন
```bash
python bot.py
```

## Bot এর কাজ
1. User /start দেবে
2. "TopUp শুরু করুন" বাটনে চাপবে
3. Player UID দেবে
4. UniPin Code দেবে
5. Automatic TopUp হয়ে যাবে ✅
6. Admin কে notification যাবে
