import telebot
import requests
import json
import os
import time
import threading
import logging
import pytz
import random
from datetime import datetime, timedelta
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton

# ================= STYLED BUTTON =================
class _StyledIKB(InlineKeyboardButton):
    def __init__(self, text, style=None, emoji_id=None, **kwargs):
        super().__init__(text, **kwargs)
        self.__style = style
        self.__emoji_id = emoji_id

    def to_dict(self):
        d = super().to_dict()
        if self.__style:
            d['style'] = self.__style
        if self.__emoji_id:
            d['icon_custom_emoji_id'] = self.__emoji_id
        return d

# ================= CONFIG — APNA TOKEN YAHAN DALO =================
BOT_TOKEN    = os.environ.get("BOT_TOKEN", "YOUR_BOT_TOKEN_HERE")
OWNER_ID     = int(os.environ.get("OWNER_ID", "0"))

CHANNEL_1      = os.environ.get("CHANNEL_1", "@yourchannel")
CHANNEL_2      = int(os.environ.get("CHANNEL_2", "0"))
CHANNEL_1_LINK = os.environ.get("CHANNEL_1_LINK", "https://t.me/yourchannel")
CHANNEL_2_LINK = os.environ.get("CHANNEL_2_LINK", "https://t.me/yourchannel")

BACKUP_CHANNEL   = int(os.environ.get("BACKUP_CHANNEL", "0"))
BACKUP_INTERVAL  = 60  # seconds

# ── FF Account Credentials (apna FF game ka UID aur password) ──
FF_UID      = os.environ.get("FF_UID", "")        # e.g. "2093756995"
FF_PASSWORD = os.environ.get("FF_PASSWORD", "")   # FF account password

# ── Like API (user /like command) ──
# Sirf uid chahiye — https://r-bota-20-like-api.co08.art/like?uid=xxx
USER_LIKE_API = "https://r-bota-20-like-api.co08.art/like"

# ── Auto-Like API (alag — /add command ke liye) ──
AUTOLIKE_API     = "https://15010095autolike.vercel.app/like"
AUTOLIKE_API_KEY = "KHAN"

# ── Admin Like API ──
ADMIN_LIKE_API = "https://15010095autolike.vercel.app/like"
ADMIN_API_KEY  = "KHAN"

# ── Info API ──
INFO_API     = "https://frux-info-api.vercel.app/api/info"
INFO_API_KEY = "frux07"

# ── Guild Like API ──
GUILD_LIKE_API  = "http://217.154.114.227:10468/like"
GUILD_LIKE_PASS = "MAHIR@123"

# ── Files ──
COOLDOWN_FILE      = "cooldown.json"
USER_COOLDOWN_FILE = "user_cooldown.json"
ADMINS_FILE        = "admins.json"
GROUPS_FILE        = "groups.json"
AUTOLIKE_FILE      = "autolike.json"
AUTOGUILD_FILE     = "autoguild.json"
VIP_FILE           = "vip.json"
CREDITS_FILE       = "credits.json"

COOLDOWN_HOURS        = 1
COOLDOWN_SECONDS      = COOLDOWN_HOURS * 3600
USER_COOLDOWN_SECONDS = 600
FFLIKE_CREDIT_COST    = 5

IST = pytz.timezone("Asia/Kolkata")

WELCOME_VIDEOS = [
    "https://o.uguu.se/zTGlwysr.mp4",
    "https://n.uguu.se/AgaSerRa.mp4",
    "https://o.uguu.se/JBegesxY.mp4",
]

def random_video():
    return random.choice(WELCOME_VIDEOS)

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

bot = telebot.TeleBot(BOT_TOKEN, parse_mode="HTML")

# ================= DATA =================
cooldowns      = {}
user_cooldowns = {}
bot_admins     = []
admin_groups   = []
autolikes      = {}
autoguilds     = {}
vip_users      = {}
credits        = {}

autolike_lock = threading.Lock()
autoguild_lock = threading.Lock()
data_lock     = threading.Lock()

answered_callbacks = set()
_user_cb_lock = {}
_CB_COOLDOWN = 2.0

def clear_callbacks_loop():
    while True:
        time.sleep(300)
        answered_callbacks.clear()
        now = time.time()
        expired = [k for k, v in list(_user_cb_lock.items()) if now - v > 10]
        for k in expired:
            del _user_cb_lock[k]

threading.Thread(target=clear_callbacks_loop, daemon=True).start()

def is_cb_duplicate(call):
    if call.id in answered_callbacks:
        return True
    answered_callbacks.add(call.id)
    uid = call.from_user.id
    now = time.time()
    if now - _user_cb_lock.get(uid, 0) < _CB_COOLDOWN:
        return True
    _user_cb_lock[uid] = now
    return False

def load_all():
    global cooldowns, user_cooldowns, bot_admins, admin_groups
    global autolikes, autoguilds, vip_users, credits

    file_map = {
        COOLDOWN_FILE:      "cooldowns",
        USER_COOLDOWN_FILE: "user_cooldowns",
        ADMINS_FILE:        "bot_admins",
        GROUPS_FILE:        "admin_groups",
        AUTOLIKE_FILE:      "autolikes",
        AUTOGUILD_FILE:     "autoguilds",
        VIP_FILE:           "vip_users",
        CREDITS_FILE:       "credits",
    }
    for file, var in file_map.items():
        if os.path.exists(file):
            try:
                with open(file) as f:
                    data = json.load(f)
                    if var == "cooldowns":      cooldowns      = data
                    elif var == "user_cooldowns": user_cooldowns = data
                    elif var == "bot_admins":   bot_admins     = data
                    elif var == "admin_groups": admin_groups   = data
                    elif var == "autolikes":    autolikes      = data
                    elif var == "autoguilds":   autoguilds     = data
                    elif var == "vip_users":    vip_users      = data
                    elif var == "credits":      credits        = data
            except Exception as e:
                logger.error(f"Load error {file}: {e}")

def save_json(file, data):
    with data_lock:
        with open(file, "w") as f:
            json.dump(data, f, indent=2)

load_all()

# ================= HELPERS =================
def is_owner(uid):       return uid == OWNER_ID
def is_admin(uid):       return uid == OWNER_ID or uid in bot_admins
def is_vip(uid):         return str(uid) in vip_users
def is_admin_group(cid): return cid in admin_groups
def validate_uid(uid):   return uid.isdigit() and 5 <= len(uid) <= 15
def validate_region(r):  return r.lower() in ["ind","bd","sg","th","id","my","pk","br","us","sac","me","vn"]

def bq(text):  return f"<blockquote>{text}</blockquote>"

def IKB(text, callback_data=None, url=None, emoji_id="5445355530111437729", style="primary"):
    kwargs = {}
    if callback_data: kwargs["callback_data"] = callback_data
    if url:           kwargs["url"] = url
    return _StyledIKB(text, style=style, emoji_id=emoji_id, **kwargs)

def e(eid, fb): return f'<tg-emoji emoji-id="{eid}">{fb}</tg-emoji>'

def get_credits(uid):   return credits.get(str(uid), 0)

def add_credits(uid, amount):
    key = str(uid)
    credits[key] = credits.get(key, 0) + amount
    save_json(CREDITS_FILE, credits)

def use_credits(uid, amount):
    key = str(uid)
    if credits.get(key, 0) >= amount:
        credits[key] -= amount
        save_json(CREDITS_FILE, credits)
        return True
    return False

def check_joined(user_id):
    try:
        m1 = bot.get_chat_member(CHANNEL_1, user_id)
        if m1.status in ["left", "kicked"]: return False
    except: return False
    if CHANNEL_2 != 0:
        try:
            m2 = bot.get_chat_member(CHANNEL_2, user_id)
            if m2.status in ["left", "kicked"]: return False
        except: return False
    return True

def check_user_cooldown(uid):
    key = str(uid)
    if key in user_cooldowns:
        elapsed = time.time() - user_cooldowns[key]
        if elapsed < USER_COOLDOWN_SECONDS:
            return False, USER_COOLDOWN_SECONDS - elapsed
    return True, 0

def set_user_cooldown(uid):
    user_cooldowns[str(uid)] = time.time()
    save_json(USER_COOLDOWN_FILE, user_cooldowns)

def join_keyboard():
    kb = InlineKeyboardMarkup()
    kb.add(IKB(f"📢 Channel 1", url=CHANNEL_1_LINK))
    if CHANNEL_2_LINK:
        kb.add(IKB(f"📢 Channel 2", url=CHANNEL_2_LINK))
    return kb

# ================= LIKE APIs =================
def call_user_like_api(uid, region=None):
    """
    Naya API: https://r-bota-20-like-api.co08.art/like?uid=xxx
    FF_UID aur FF_PASSWORD config mein set hain (agar API chahiye to).
    """
    try:
        params = {"uid": uid}
        if FF_UID:       params["ff_uid"]      = FF_UID
        if FF_PASSWORD:  params["ff_password"]  = FF_PASSWORD
        r = requests.get(USER_LIKE_API, params=params, timeout=50)
        if r.status_code == 200:
            raw = r.json()
            # Common response fields try karo
            likes_given = (raw.get("LikesGivenByAPI")
                        or raw.get("likes_given")
                        or raw.get("liked")
                        or 0)
            likes_before = (raw.get("LikesbeforeCommand")
                         or raw.get("likes_before")
                         or raw.get("before")
                         or 0)
            likes_after  = (raw.get("LikesafterCommand")
                         or raw.get("likes_after")
                         or raw.get("after")
                         or likes_before + likes_given)
            nickname     = (raw.get("PlayerNickname")
                         or raw.get("nickname")
                         or raw.get("name")
                         or "Unknown")
            return {
                "status":          1 if likes_given > 0 else 0,
                "LikesGivenByAPI": likes_given,
                "LikesBefore":     likes_before,
                "LikesAfter":      likes_after,
                "PlayerNickname":  nickname,
                "_raw":            raw,  # debug ke liye
            }
    except Exception as ex:
        logger.error(f"User Like API error: {ex}")
    return None

def call_admin_like_api(uid, region):
    try:
        r = requests.get(ADMIN_LIKE_API, params={"uid": uid, "region": region.upper(), "key": ADMIN_API_KEY}, timeout=50)
        if r.status_code == 200:
            return r.json()
    except Exception as ex:
        logger.error(f"Admin Like API error: {ex}")
    return None

def call_autolike_api(uid, region):
    try:
        r = requests.get(AUTOLIKE_API, params={"uid": uid, "region": region.upper(), "key": AUTOLIKE_API_KEY}, timeout=50)
        if r.status_code == 200:
            return r.json()
    except Exception as ex:
        logger.error(f"Autolike API error: {ex}")
    return None

def call_guild_like_api(uid, region="BD"):
    """Bot2 se liya hua direct guild like API"""
    try:
        r = requests.get(GUILD_LIKE_API,
            params={"uid": uid, "server_name": region.upper(), "password": GUILD_LIKE_PASS},
            timeout=50)
        if r.status_code == 200:
            return r.json()
    except Exception as ex:
        logger.error(f"Guild Like API error: {ex}")
    return None

def call_info_api(uid):
    try:
        r = requests.get(INFO_API, params={"uid": uid, "key": INFO_API_KEY}, timeout=50)
        if r.status_code == 200:
            return r.json()
    except Exception as ex:
        logger.error(f"Info API error: {ex}")
    return None

# ================= LIKE RESULT SENDER =================
def send_like_result(chat_id, data, uid, region, by_name=None, is_auto=False,
                     added_by=None, days=None, end_ts=None, by_user_id=None,
                     is_guild=False):
    likes_given  = data.get("LikesGivenByAPI", 0)
    likes_before = data.get("LikesBefore", 0)
    likes_after  = data.get("LikesAfter", 0)
    nickname     = data.get("PlayerNickname", "Unknown")

    if by_user_id:
        display_by = f'<a href="tg://user?id={by_user_id}"><b>{by_name or added_by or "User"}</b></a>'
    else:
        display_by = f"<b>{added_by or by_name or 'Auto'}</b>"

    label = "Guild Auto-Like" if is_guild else ("Auto-Like" if is_auto else "Like")

    if likes_given > 0:
        if is_auto and end_ts and days is not None:
            end_date  = datetime.fromtimestamp(end_ts).strftime("%Y-%m-%d")
            days_left = max(0, int((end_ts - time.time()) / 86400))
            msg = (
                f"<blockquote><b>╭━〔 {e('6199474129985346279','💕')} {label} Results {e('6199474129985346279','💕')} 〕━╮</b>\n\n"
                f"{e('6035070298087231243','👤')} <b>Name</b> » <b>{nickname}</b>\n"
                f"{e('5445355530111437729','🆔')} <b>UID</b> » <code>{uid}</code>\n"
                f"{e('5445355530111437729','🌍')} <b>Region</b> » <b>{region.upper()}</b>\n"
                f"{e('5445355530111437729','🗓️')} <b>Days Left</b> » <b>{days_left}</b>\n"
                f"{e('5445355530111437729','📅')} <b>Expiry</b> » <b>{end_date}</b>\n\n"
                f"{e('5445355530111437729','❤️')} <b>Likes Status</b>\n"
                f"├ <b>Before</b> » <b>{likes_before:,}</b>\n"
                f"├ <b>Given</b>  » <b>{likes_given}</b>\n"
                f"└ <b>After</b>  » <b>{likes_after:,}</b>\n\n"
                f"  {e('5445355530111437729','🙂')} <b>By</b> » {display_by}\n"
                f"<b>━━━━━━✦{e('5445355530111437729','✅')}✦━━━━━━━</b></blockquote>"
            )
        else:
            msg = (
                f"<blockquote><b>╭━〔 {e('5445355530111437729','💕')} {label} Results {e('5445355530111437729','💕')} 〕━╮</b>\n\n"
                f"{e('6035070298087231243','👤')} <b>Name</b> » <b>{nickname}</b>\n"
                f"{e('5445355530111437729','🆔')} <b>UID</b> » <code>{uid}</code>\n"
                f"{e('5445355530111437729','🌍')} <b>Region</b> » <b>{region.upper()}</b>\n\n"
                f"{e('5445355530111437729','❤️')} <b>Likes Status</b>\n"
                f"├ <b>Before</b> » <b>{likes_before:,}</b>\n"
                f"├ <b>Given</b>  » <b>{likes_given}</b>\n"
                f"└ <b>After</b>  » <b>{likes_after:,}</b>\n\n"
                f"  {e('5445355530111437729','🙂')} <b>By</b> » {display_by}\n"
                f"<b>━━━━━━✦{e('5445355530111437729','✅')}✦━━━━━━━</b></blockquote>"
            )
    else:
        msg = (
            f"<blockquote><b>╭━〔 {e('6113872536968104754','❌')} {label} Failed {e('6113872536968104754','❌')} 〕━╮</b>\n\n"
            f"{e('6035070298087231243','👤')} <b>Name</b> » <b>{nickname}</b>\n"
            f"{e('5445355530111437729','🆔')} <b>UID</b> » <code>{uid}</code>\n"
            f"{e('5445355530111437729','🌍')} <b>Region</b> » <b>{region.upper()}</b>\n\n"
            f"{e('5445355530111437729','❤️')} <b>Likes Status</b>\n"
            f"├ <b>Before</b> » <b>{likes_before:,}</b>\n"
            f"├ <b>Given</b>  » <b>0</b>\n"
            f"└ <b>After</b>  » <b>{likes_before:,}</b>\n\n"
            f"  {e('5445355530111437729','⚠️')} <b>Likes Already At Maximum!</b>\n"
            f"<b>━━━━━━✦{e('5445355530111437729','💔')}✦━━━━━━━</b></blockquote>"
        )
    try:
        bot.send_video(chat_id, random_video(), caption=msg)
    except Exception:
        bot.send_message(chat_id, msg)

# ================= /start =================
@bot.message_handler(commands=["start"])
def cmd_start(message):
    uid = message.from_user.id
    name = message.from_user.first_name
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(
        IKB("📢 Channel", url=CHANNEL_1_LINK),
        IKB("❤️ Like Now", callback_data="help_like"),
    )
    bot.send_message(message.chat.id,
        f"<b>╭━━━━━━━━━━━━━━━━━━━━✪\n"
        f"│  {e('5445355530111437729','🔥')} FF TCP Like Bot\n"
        f"╰━━━━━━━━━━━━━━━━━━━━✪</b>\n\n"
        f"<blockquote>"
        f"Welcome <b>{name}</b>!\n\n"
        f"{e('5445355530111437729','❤️')} <b>/like</b> uid region — Send Likes\n"
        f"{e('5445355530111437729','🏰')} <b>/guildlike</b> uid region — Guild Likes\n"
        f"{e('5445355530111437729','🔄')} <b>/autoguild</b> uid region days — Auto Guild Like\n"
        f"{e('5445355530111437729','ℹ️')} <b>/info</b> uid — Player Info\n"
        f"{e('5445355530111437729','💰')} <b>/credits</b> — My Credits\n"
        f"</blockquote>",
        reply_markup=kb
    )

@bot.callback_query_handler(func=lambda c: c.data == "help_like")
def cb_help_like(call):
    if is_cb_duplicate(call): return
    bot.answer_callback_query(call.id)
    bot.send_message(call.message.chat.id,
        bq(f"{e('5445355530111437729','❤️')} Usage:\n"
           f"/like uid — send likes (default: IND)\n"
           f"/like region uid — example: /like bd 123456789\n\n"
           f"{e('5445355530111437729','🌍')} Regions: ind, bd, sg, th, id, my, pk, br, us"))

# ================= /like — User Like =================
@bot.message_handler(commands=["like"])
def cmd_like(message):
    if not check_joined(message.from_user.id):
        bot.reply_to(message, bq(f"{e('5445355530111437729','⚠️')} Please join our channels first:"), reply_markup=join_keyboard())
        return

    args = message.text.split()
    if len(args) == 2:
        uid, region = args[1], "ind"
    elif len(args) == 3:
        region, uid = args[1].lower(), args[2]
    else:
        bot.reply_to(message, bq(f"{e('5445355530111437729','❌')} Usage: /like uid\nOr: /like region uid")); return

    if not validate_uid(uid):
        bot.reply_to(message, bq(f"{e('5445355530111437729','❌')} Invalid UID!")); return
    if not validate_region(region):
        bot.reply_to(message, bq(f"{e('5445355530111437729','❌')} Invalid Region! (ind/bd/sg/th/id...)")); return

    can_like, remaining = check_user_cooldown(message.from_user.id)
    if not can_like:
        rm = int(remaining // 60)
        bot.reply_to(message, bq(f"{e('5445355530111437729','⚠️')} You are on cooldown!\n{e('5445355530111437729','⏰')} Time Remaining: {rm}m")); return

    sm = bot.reply_to(message, bq(f"{e('5445355530111437729','⏳')} Sending likes, please wait..."))
    data = call_user_like_api(uid, region)
    try: bot.delete_message(message.chat.id, sm.message_id)
    except: pass

    if not data:
        bot.send_message(message.chat.id, bq(f"{e('5445355530111437729','❌')} API Error! Please try again later.")); return

    if data.get("LikesGivenByAPI", 0) > 0:
        set_user_cooldown(message.from_user.id)

    send_like_result(message.chat.id, data, uid, region,
        by_name=message.from_user.first_name,
        by_user_id=message.from_user.id)

# ================= /guildlike — Guild Like =================
@bot.message_handler(commands=["guildlike"])
def cmd_guildlike(message):
    if not check_joined(message.from_user.id):
        bot.reply_to(message, bq(f"{e('5445355530111437729','⚠️')} Please join our channels first:"), reply_markup=join_keyboard())
        return

    args = message.text.split()
    if len(args) == 2:
        uid, region = args[1], "BD"
    elif len(args) == 3:
        uid, region = args[1], args[2].upper()
    else:
        bot.reply_to(message, bq(f"{e('5445355530111437729','❌')} Usage: /guildlike uid\nOr: /guildlike uid region")); return

    if not validate_uid(uid):
        bot.reply_to(message, bq(f"{e('5445355530111437729','❌')} Invalid UID!")); return

    # Cooldown check
    can_like, remaining = check_user_cooldown(message.from_user.id)
    if not can_like and not is_admin(message.from_user.id):
        rm = int(remaining // 60)
        bot.reply_to(message, bq(f"{e('5445355530111437729','⚠️')} Cooldown! {rm}m remaining.")); return

    sm = bot.reply_to(message, bq(f"{e('5445355530111437729','⏳')} Sending guild likes..."))
    data = call_guild_like_api(uid, region)
    try: bot.delete_message(message.chat.id, sm.message_id)
    except: pass

    if not data:
        # Fallback to normal API
        data = call_user_like_api(uid, region.lower())

    if not data:
        bot.send_message(message.chat.id, bq(f"{e('5445355530111437729','❌')} API Error! Try again later.")); return

    if data.get("LikesGivenByAPI", 0) > 0:
        set_user_cooldown(message.from_user.id)

    send_like_result(message.chat.id, data, uid, region,
        by_name=message.from_user.first_name,
        by_user_id=message.from_user.id,
        is_guild=True)

# ================= /autoguild — Auto Guild Like (Admin Only) =================
@bot.message_handler(commands=["autoguild"])
def cmd_autoguild(message):
    if not is_admin(message.from_user.id):
        bot.reply_to(message, bq(f"{e('5445355530111437729','⚠️')} Only admins can use this!")); return

    # Usage: /autoguild uid region days tgid(optional)
    args = message.text.split()
    if len(args) < 4:
        bot.reply_to(message, bq(
            f"{e('5445355530111437729','❌')} Usage:\n"
            f"/autoguild uid region days\n"
            f"Example: /autoguild 123456789 BD 30\n\n"
            f"This will auto-send guild likes every day!"
        )); return

    uid    = args[1]
    region = args[2].upper()
    try:
        days = max(1, min(365, int(args[3])))
    except:
        bot.reply_to(message, bq(f"{e('5445355530111437729','❌')} Invalid days number!")); return

    tgid = str(args[4]) if len(args) >= 5 else str(message.from_user.id)

    if not validate_uid(uid):
        bot.reply_to(message, bq(f"{e('5445355530111437729','❌')} Invalid UID!")); return

    end_ts   = time.time() + (days * 86400)
    end_date = datetime.fromtimestamp(end_ts).strftime("%Y-%m-%d")
    key      = f"guild:{region}:{uid}"
    added_by = f"@{message.from_user.username}" if message.from_user.username else message.from_user.first_name

    with autoguild_lock:
        autoguilds[key] = {
            "uid":       uid,
            "region":    region,
            "end_ts":    end_ts,
            "last_sent": None,
            "group_id":  message.chat.id,
            "total_sent":0,
            "added_by":  added_by,
            "tgid":      int(tgid)
        }
        save_json(AUTOGUILD_FILE, autoguilds)

    bot.reply_to(message,
        bq(f"{e('5445355530111437729','✅')} Auto Guild Like Scheduled!\n\n"
           f"{e('5445355530111437729','🆔')} UID: <code>{uid}</code>\n"
           f"{e('5445355530111437729','🌍')} Region: {region}\n"
           f"{e('5445355530111437729','📅')} Duration: {days} days\n"
           f"{e('5445355530111437729','⏹️')} Expires: {end_date}\n\n"
           f"{e('5445355530111437729','🔄')} Likes will be sent daily at 4:00 AM IST!"))

# ================= /stopautoguild — Stop Auto Guild Like =================
@bot.message_handler(commands=["stopautoguild"])
def cmd_stopautoguild(message):
    if not is_admin(message.from_user.id):
        bot.reply_to(message, bq(f"{e('5445355530111437729','⚠️')} Only admins can use this!")); return

    args = message.text.split()
    if len(args) < 2:
        bot.reply_to(message, bq(f"{e('5445355530111437729','❌')} Usage: /stopautoguild uid")); return

    uid = args[1]
    removed = False
    with autoguild_lock:
        for key in list(autoguilds.keys()):
            if autoguilds[key]["uid"] == uid:
                del autoguilds[key]
                removed = True
        if removed:
            save_json(AUTOGUILD_FILE, autoguilds)

    if removed:
        bot.reply_to(message, bq(f"{e('5445355530111437729','✅')} Auto guild like stopped for UID: <code>{uid}</code>"))
    else:
        bot.reply_to(message, bq(f"{e('5445355530111437729','❌')} No auto guild like found for UID: <code>{uid}</code>"))

# ================= /listautoguild =================
@bot.message_handler(commands=["listautoguild"])
def cmd_listautoguild(message):
    if not is_admin(message.from_user.id):
        bot.reply_to(message, bq(f"{e('5445355530111437729','⚠️')} Only admins can use this!")); return

    with autoguild_lock:
        if not autoguilds:
            bot.reply_to(message, bq(f"{e('5445355530111437729','ℹ️')} No active auto guild likes!")); return

        text = f"<b>{e('5445355530111437729','🔄')} Active Auto Guild Likes:</b>\n\n"
        for i, (key, entry) in enumerate(autoguilds.items(), 1):
            days_left = max(0, int((entry['end_ts'] - time.time()) / 86400))
            text += (
                f"<b>{i}.</b> UID: <code>{entry['uid']}</code>\n"
                f"   Region: {entry['region']} | Days Left: {days_left}\n"
                f"   By: {entry.get('added_by','?')} | Sent: {entry.get('total_sent',0)}x\n\n"
            )
    bot.reply_to(message, text)

# ================= /add — Admin Auto Like =================
@bot.message_handler(commands=["add"])
def cmd_add(message):
    if not is_admin(message.from_user.id):
        bot.reply_to(message, bq(f"{e('5445355530111437729','⚠️')} Only admins can use this!")); return

    # /add uid days tgid OR /add region uid days tgid
    args = message.text.split()
    if len(args) == 4:
        uid, region, days, tgid = args[1], "ind", args[2], args[3]
    elif len(args) == 5:
        region, uid, days, tgid = args[1].lower(), args[2], args[3], args[4]
    else:
        bot.reply_to(message, bq(
            f"Usage:\n/add uid days tgid\nOr: /add region uid days tgid\n"
            f"Example: /add ind 123456789 7 8703382327"
        )); return

    if not validate_uid(uid):
        bot.reply_to(message, bq(f"{e('5445355530111437729','❌')} Invalid UID!")); return
    if not validate_region(region):
        bot.reply_to(message, bq(f"{e('5445355530111437729','❌')} Invalid Region!")); return
    try:
        days = max(1, min(365, int(days)))
    except:
        bot.reply_to(message, bq(f"{e('5445355530111437729','❌')} Invalid days!")); return

    end_ts   = time.time() + (days * 86400)
    end_date = datetime.fromtimestamp(end_ts).strftime("%Y-%m-%d")
    key      = f"{region}:{uid}"
    added_by = f"@{message.from_user.username}" if message.from_user.username else message.from_user.first_name

    with autolike_lock:
        autolikes[key] = {
            "uid":       uid,
            "region":    region,
            "end_ts":    end_ts,
            "last_sent": None,
            "group_id":  message.chat.id,
            "total_sent":0,
            "added_by":  added_by,
            "tgid":      int(tgid)
        }
        save_json(AUTOLIKE_FILE, autolikes)

    bot.reply_to(message,
        bq(f"{e('5445355530111437729','✅')} Auto-Like Scheduled!\n\n"
           f"UID: <code>{uid}</code>\n"
           f"Region: {region.upper()}\n"
           f"Duration: {days} days\n"
           f"Expires: {end_date}"))

# ================= /list_autolike =================
@bot.message_handler(commands=["list_autolike"])
def cmd_list_autolike(message):
    if not is_admin(message.from_user.id):
        bot.reply_to(message, bq(f"{e('5445355530111437729','⚠️')} Only admins can use this!")); return
    with autolike_lock:
        if not autolikes:
            bot.reply_to(message, bq(f"{e('5445355530111437729','ℹ️')} No active auto-likes!")); return
        text = f"<b>{e('5445355530111437729','🔄')} Active Auto-Likes:</b>\n\n"
        for i, (key, entry) in enumerate(autolikes.items(), 1):
            days_left = max(0, int((entry['end_ts'] - time.time()) / 86400))
            text += (f"<b>{i}.</b> UID: <code>{entry['uid']}</code> | Region: {entry['region']}\n"
                     f"   Days Left: {days_left} | Sent: {entry.get('total_sent',0)}x\n\n")
    bot.reply_to(message, text)

# ================= /remove_autolike =================
@bot.message_handler(commands=["remove_autolike"])
def cmd_remove_autolike(message):
    if not is_admin(message.from_user.id):
        bot.reply_to(message, bq(f"{e('5445355530111437729','⚠️')} Only admins can use this!")); return
    args = message.text.split()
    if len(args) < 2:
        bot.reply_to(message, bq(f"{e('5445355530111437729','❌')} Usage: /remove_autolike uid")); return
    uid = args[1]
    removed = False
    with autolike_lock:
        for key in list(autolikes.keys()):
            if autolikes[key]["uid"] == uid:
                del autolikes[key]; removed = True
        if removed: save_json(AUTOLIKE_FILE, autolikes)
    bot.reply_to(message, bq(f"{e('5445355530111437729','✅')} Removed!" if removed else f"{e('5445355530111437729','❌')} Not found!"))

# ================= /addadmin =================
@bot.message_handler(commands=["addadmin"])
def cmd_addadmin(message):
    if not is_owner(message.from_user.id):
        bot.reply_to(message, bq(f"{e('5445355530111437729','⚠️')} Only owner can use this!")); return
    args = message.text.split()
    if len(args) < 2:
        bot.reply_to(message, bq(f"{e('5445355530111437729','❌')} Usage: /addadmin user_id")); return
    try:
        admin_id = int(args[1])
        if admin_id not in bot_admins:
            bot_admins.append(admin_id)
            save_json(ADMINS_FILE, bot_admins)
        bot.reply_to(message, bq(f"{e('5445355530111437729','✅')} Admin added: <code>{admin_id}</code>"))
    except:
        bot.reply_to(message, bq(f"{e('5445355530111437729','❌')} Invalid user ID!"))

# ================= /removeadmin =================
@bot.message_handler(commands=["removeadmin"])
def cmd_removeadmin(message):
    if not is_owner(message.from_user.id):
        bot.reply_to(message, bq(f"{e('5445355530111437729','⚠️')} Only owner can use this!")); return
    args = message.text.split()
    if len(args) < 2:
        bot.reply_to(message, bq(f"{e('5445355530111437729','❌')} Usage: /removeadmin user_id")); return
    try:
        admin_id = int(args[1])
        if admin_id in bot_admins:
            bot_admins.remove(admin_id)
            save_json(ADMINS_FILE, bot_admins)
        bot.reply_to(message, bq(f"{e('5445355530111437729','✅')} Admin removed: <code>{admin_id}</code>"))
    except:
        bot.reply_to(message, bq(f"{e('5445355530111437729','❌')} Invalid user ID!"))

# ================= /addvip =================
@bot.message_handler(commands=["addvip"])
def cmd_addvip(message):
    if not is_admin(message.from_user.id):
        bot.reply_to(message, bq(f"{e('5445355530111437729','⚠️')} Only admins can use this!")); return
    args = message.text.split()
    if len(args) < 3:
        bot.reply_to(message, bq(f"{e('5445355530111437729','❌')} Usage: /addvip user_id days")); return
    try:
        vip_id = str(args[1])
        days   = int(args[2])
        end_ts = time.time() + (days * 86400)
        vip_users[vip_id] = {"end_ts": end_ts}
        save_json(VIP_FILE, vip_users)
        bot.reply_to(message, bq(f"{e('5445355530111437729','✅')} VIP added for {days} days!\nID: <code>{vip_id}</code>"))
    except:
        bot.reply_to(message, bq(f"{e('5445355530111437729','❌')} Invalid input!"))

# ================= /credits =================
@bot.message_handler(commands=["credits"])
def cmd_credits(message):
    uid = message.from_user.id
    c = get_credits(uid)
    bot.reply_to(message, bq(f"{e('5445355530111437729','💰')} Your Credits: <b>{c}</b>"))

# ================= /addcredits =================
@bot.message_handler(commands=["addcredits"])
def cmd_addcredits(message):
    if not is_admin(message.from_user.id):
        bot.reply_to(message, bq(f"{e('5445355530111437729','⚠️')} Only admins can use this!")); return
    args = message.text.split()
    if len(args) < 3:
        bot.reply_to(message, bq(f"{e('5445355530111437729','❌')} Usage: /addcredits user_id amount")); return
    try:
        add_credits(args[1], int(args[2]))
        bot.reply_to(message, bq(f"{e('5445355530111437729','✅')} Added {args[2]} credits to <code>{args[1]}</code>"))
    except:
        bot.reply_to(message, bq(f"{e('5445355530111437729','❌')} Invalid input!"))

# ================= /info =================
@bot.message_handler(commands=["info", "ffinfo"])
def cmd_info(message):
    if not check_joined(message.from_user.id):
        bot.reply_to(message, bq(f"{e('5445355530111437729','⚠️')} Please join our channels first:"), reply_markup=join_keyboard()); return
    args = message.text.split()
    if len(args) < 2:
        bot.reply_to(message, bq(f"{e('5445355530111437729','❌')} Usage: /info uid")); return
    uid = args[1]
    if not validate_uid(uid):
        bot.reply_to(message, bq(f"{e('5445355530111437729','❌')} Invalid UID!")); return

    sm = bot.reply_to(message, bq(f"{e('5445355530111437729','⏳')} Fetching player info..."))
    data = call_info_api(uid)
    try: bot.delete_message(message.chat.id, sm.message_id)
    except: pass

    if not data:
        bot.send_message(message.chat.id, bq(f"{e('5445355530111437729','❌')} API Error or Invalid UID!")); return

    basic   = data.get("basicInfo", {})
    clan    = data.get("clanBasicInfo", {})
    captain = data.get("captainBasicInfo", {})

    created_ts  = basic.get("createAt")
    last_login_ts = basic.get("lastLoginAt")
    created     = datetime.fromtimestamp(int(created_ts)).strftime("%Y-%m-%d") if created_ts else "?"
    last_login  = datetime.fromtimestamp(int(last_login_ts)).strftime("%Y-%m-%d %H:%M") if last_login_ts else "?"

    msg = (
        f"<b>╭━━━━━━━━━━━━━━━━━━━━✪\n"
        f"│  {e('5445355530111437729','🎮')} FF Player Info\n"
        f"╰━━━━━━━━━━━━━━━━━━━━✪</b>\n\n"
        f"<blockquote>"
        f"<b>╭━ {e('6035070298087231243','👤')} Basic Info</b>\n"
        f"│ {e('5445355530111437729','😺')} Name: <b>{basic.get('nickname','?')}</b>\n"
        f"│ {e('5445355530111437729','🆔')} UID: <code>{basic.get('accountId','?')}</code>\n"
        f"│ {e('5445355530111437729','🌍')} Region: <b>{basic.get('region','?')}</b>\n"
        f"│ {e('5445355530111437729','🏆')} Level: <b>{basic.get('level','?')}</b>\n"
        f"│ {e('5445355530111437729','❤️')} Likes: <b>{basic.get('liked',0):,}</b>\n"
        f"│ {e('5445355530111437729','📅')} Created: <b>{created}</b>\n"
        f"│ {e('5445355530111437729','🕐')} Last Login: <b>{last_login}</b>\n"
        f"<b>╰━━━━━━━━━━━━━━━✪</b>"
        f"</blockquote>"
    )

    if clan:
        msg += (
            f"\n<blockquote>"
            f"<b>╭━ {e('5445355530111437729','🏰')} Guild Info</b>\n"
            f"│ Name: <b>{clan.get('clanName','?')}</b>\n"
            f"│ ID: <code>{clan.get('clanId','?')}</code>\n"
            f"│ Level: <b>{clan.get('clanLevel','?')}</b>\n"
            f"│ Members: <b>{clan.get('memberNum','?')}/{clan.get('capacity','?')}</b>\n"
            f"<b>╰━━━━━━━━━━━━━━━✪</b>"
            f"</blockquote>"
        )

    bot.send_message(message.chat.id, msg)

# ================= /stats =================
@bot.message_handler(commands=["stats"])
def cmd_stats(message):
    if not is_admin(message.from_user.id):
        bot.reply_to(message, bq(f"{e('5445355530111437729','⚠️')} Only admins!")); return
    with autolike_lock:
        al_count = len(autolikes)
    with autoguild_lock:
        ag_count = len(autoguilds)
    bot.reply_to(message,
        bq(f"{e('5445355530111437729','📊')} Bot Stats:\n\n"
           f"Auto-Likes: {al_count}\n"
           f"Auto-Guild-Likes: {ag_count}\n"
           f"Admins: {len(bot_admins)}\n"
           f"VIPs: {len(vip_users)}"))

# ================= AUTO-LIKE LOOP =================
def autolike_loop():
    logger.info("Auto-like loop started")
    last_run_date = None
    while True:
        try:
            now   = datetime.now(IST)
            today = now.strftime("%Y-%m-%d")
            if now.hour == 4 and now.minute < 3 and last_run_date != today:
                last_run_date = today
                logger.info(f"Running auto-like for {today}")

                with autolike_lock:
                    keys_to_delete = []
                    for key in list(autolikes.keys()):
                        entry = autolikes.get(key)
                        if not entry: continue
                        if time.time() > entry["end_ts"]:
                            keys_to_delete.append(key); continue
                        if entry.get("last_sent") == today: continue

                        uid      = entry["uid"]
                        region   = entry["region"]
                        group_id = entry.get("group_id")
                        tgid     = entry.get("tgid")
                        added_by = entry.get("added_by", "")

                        entry["last_sent"]   = today
                        entry["total_sent"]  = entry.get("total_sent", 0) + 1
                        save_json(AUTOLIKE_FILE, autolikes)

                        data      = call_autolike_api(uid, region)
                        days_left = max(0, int((entry["end_ts"] - time.time()) / 86400))

                        if data and group_id:
                            try:
                                send_like_result(group_id, data, uid, region,
                                    is_auto=True, added_by=added_by,
                                    days=days_left, end_ts=entry["end_ts"])
                            except Exception as ex:
                                logger.error(f"Group send error: {ex}")
                        if data and tgid:
                            try:
                                send_like_result(tgid, data, uid, region,
                                    is_auto=True, added_by=added_by,
                                    days=days_left, end_ts=entry["end_ts"])
                            except Exception as ex:
                                logger.error(f"DM send error: {ex}")

                    for key in keys_to_delete:
                        if key in autolikes:
                            tgid = autolikes[key].get("tgid")
                            uid  = autolikes[key].get("uid","")
                            del autolikes[key]
                            if tgid:
                                try:
                                    bot.send_message(tgid,
                                        bq(f"{e('5445355530111437729','⚠️')} Auto-Like for <code>{uid}</code> has expired!"))
                                except: pass
                    if keys_to_delete:
                        save_json(AUTOLIKE_FILE, autolikes)
        except Exception as ex:
            logger.error(f"autolike_loop error: {ex}")
        time.sleep(60)

# ================= AUTO-GUILD-LIKE LOOP =================
def autoguild_loop():
    logger.info("Auto-guild-like loop started")
    last_run_date = None
    while True:
        try:
            now   = datetime.now(IST)
            today = now.strftime("%Y-%m-%d")
            if now.hour == 4 and now.minute < 5 and last_run_date != today:
                last_run_date = today
                logger.info(f"Running auto-guild-like for {today}")

                with autoguild_lock:
                    keys_to_delete = []
                    for key in list(autoguilds.keys()):
                        entry = autoguilds.get(key)
                        if not entry: continue
                        if time.time() > entry["end_ts"]:
                            keys_to_delete.append(key); continue
                        if entry.get("last_sent") == today: continue

                        uid      = entry["uid"]
                        region   = entry["region"]
                        group_id = entry.get("group_id")
                        tgid     = entry.get("tgid")
                        added_by = entry.get("added_by","")

                        entry["last_sent"]  = today
                        entry["total_sent"] = entry.get("total_sent", 0) + 1
                        save_json(AUTOGUILD_FILE, autoguilds)

                        # Try guild API first, fallback to normal
                        data = call_guild_like_api(uid, region)
                        if not data:
                            data = call_autolike_api(uid, region.lower())

                        days_left = max(0, int((entry["end_ts"] - time.time()) / 86400))

                        if data and group_id:
                            try:
                                send_like_result(group_id, data, uid, region,
                                    is_auto=True, is_guild=True, added_by=added_by,
                                    days=days_left, end_ts=entry["end_ts"])
                            except Exception as ex:
                                logger.error(f"Guild group send error: {ex}")
                        if data and tgid:
                            try:
                                send_like_result(tgid, data, uid, region,
                                    is_auto=True, is_guild=True, added_by=added_by,
                                    days=days_left, end_ts=entry["end_ts"])
                            except Exception as ex:
                                logger.error(f"Guild DM send error: {ex}")

                    for key in keys_to_delete:
                        if key in autoguilds:
                            tgid = autoguilds[key].get("tgid")
                            uid  = autoguilds[key].get("uid","")
                            del autoguilds[key]
                            if tgid:
                                try:
                                    bot.send_message(tgid,
                                        bq(f"{e('5445355530111437729','⚠️')} Auto-Guild-Like for <code>{uid}</code> has expired!"))
                                except: pass
                    if keys_to_delete:
                        save_json(AUTOGUILD_FILE, autoguilds)
        except Exception as ex:
            logger.error(f"autoguild_loop error: {ex}")
        time.sleep(60)

# ================= MAIN =================
if __name__ == "__main__":
    logger.info("Starting FF TCP Like Bot...")
    threading.Thread(target=autolike_loop,  daemon=True).start()
    threading.Thread(target=autoguild_loop, daemon=True).start()
    logger.info("Bot polling started!")
    while True:
        try:
            bot.polling(none_stop=True, timeout=60, long_polling_timeout=60)
        except Exception as ex:
            logger.error(f"Polling error: {ex}")
            time.sleep(5)
