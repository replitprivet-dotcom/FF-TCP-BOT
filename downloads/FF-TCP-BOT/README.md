# 🔥 FF TCP Like Bot

Ek powerful Free Fire Like Bot — Telegram se guild pe auto like bhejo!

---

## ✅ Features

| Feature | Command |
|---|---|
| Player ko like bhejo | `/like uid` or `/like region uid` |
| Guild ko like bhejo | `/guildlike uid region` |
| Auto guild like set karo | `/autoguild uid region days` |
| Auto guild like stop karo | `/stopautoguild uid` |
| Auto guild likes list | `/listautoguild` |
| Player info dekho | `/info uid` |
| Admin auto-like add | `/add region uid days tgid` |
| Auto-like list | `/list_autolike` |
| Auto-like remove | `/remove_autolike uid` |
| Admin add karo | `/addadmin user_id` |
| Admin remove karo | `/removeadmin user_id` |
| VIP add karo | `/addvip user_id days` |
| Credits dekho | `/credits` |
| Credits add karo | `/addcredits user_id amount` |
| Stats | `/stats` |

---

## ⚙️ Setup

### 1. Clone repo
```bash
git clone https://github.com/yourusername/FF-TCP-BOT
cd FF-TCP-BOT
```

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Config set karo
`.env.example` ko copy karo `.env` mein aur apna token dalo:
```bash
cp .env.example .env
nano .env
```

Ya seedha `bot.py` mein config change karo:
```python
BOT_TOKEN = "your_token_here"
OWNER_ID  = 123456789  # Your Telegram ID
CHANNEL_1 = "@yourchannel"
```

### 4. Bot run karo
```bash
python bot.py
```

---

## 🌍 Supported Regions
`ind` `bd` `sg` `th` `id` `my` `pk` `br` `us` `sac` `me` `vn`

---

## ⏰ Auto Like Schedule
Auto likes daily **4:00 AM IST** pe automatically bhejte hain.

---

## 💡 Usage Examples

```
/like 123456789            → IND region mein like
/like bd 123456789         → BD region mein like
/guildlike 123456789 BD    → Guild pe like
/autoguild 123456789 BD 30 → 30 din ke liye auto guild like
/info 123456789            → Player info dekho
```

---

**Made with ❤️ — FF TCP Bot**
