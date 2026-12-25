# -*- coding: utf-8 -*-
# ربات تلگرام کافی نت جردن — متن‌ها در config.py
import os, datetime
from zoneinfo import ZoneInfo
import requests
from flask import Flask, request
import config

TOKEN = os.environ["BOT_TOKEN"]                      # توکن از BotFather
OPERATOR = os.environ.get("OPERATOR_CHAT_ID")         # آیدی عددی تلگرام شما (اختیاری)
BASE_URL = os.environ.get("RENDER_EXTERNAL_URL") or os.environ.get("BASE_URL")
SECRET = os.environ.get("WEBHOOK_SECRET", "jordan-secret")
API = f"https://api.telegram.org/bot{TOKEN}"

app = Flask(__name__)
PERSIAN_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")

# دکمه‌های منو
BUTTONS = {
    "📋 لیست خدمات": "1",
    "📄 مدارک لازم": "2",
    "💰 تعرفه‌ها": "3",
    "🕗 ساعت کاری": "4",
    "📍 آدرس و تماس": "5",
    "👤 صحبت با اپراتور": "6",
}
KEYBOARD = {
    "keyboard": [
        ["📋 لیست خدمات", "💰 تعرفه‌ها"],
        ["📄 مدارک لازم", "🕗 ساعت کاری"],
        ["📍 آدرس و تماس", "👤 صحبت با اپراتور"],
    ],
    "resize_keyboard": True,
}

def send(chat_id, text, keyboard=True):
    data = {"chat_id": chat_id, "text": text}
    if keyboard:
        data["reply_markup"] = KEYBOARD
    requests.post(f"{API}/sendMessage", json=data, timeout=10)

def is_open():
    h = datetime.datetime.now(ZoneInfo(config.TIMEZONE)).hour
    return config.OPEN_HOUR <= h < config.CLOSE_HOUR

def answer(text):
    t = text.strip().translate(PERSIAN_DIGITS)
    if t in BUTTONS:
        k = BUTTONS[t]; return config.REPLIES[k], k
    if t in config.REPLIES:
        return config.REPLIES[t], t
    for k, v in config.KEYWORDS.items():
        if k in t:
            return config.REPLIES[v], v
    return None, None

@app.post(f"/webhook/{SECRET}")
def incoming():
    upd = request.get_json(silent=True) or {}
    msg = upd.get("message") or {}
    chat = msg.get("chat", {})
    text = msg.get("text", "")
    if not chat:
        return "ok"
    cid = chat["id"]
    if text.startswith("/start") or not text:
        send(cid, config.WELCOME)
        return "ok"
    reply, key = answer(text)
    if reply is None:
        reply = config.WELCOME if is_open() else config.OUTSIDE_HOURS
    send(cid, reply)
    if key == "6" and OPERATOR:
        user = msg.get("from", {})
        name = (user.get("first_name", "") + " " + user.get("last_name", "")).strip()
        uname = "@" + user["username"] if user.get("username") else ""
        send(OPERATOR, f"🔔 مشتری درخواست اپراتور دارد:\n{name} {uname}\nپیام: {text}", keyboard=False)
    elif OPERATOR and reply in (config.WELCOME, config.OUTSIDE_HOURS):
        user = msg.get("from", {})
        uname = "@" + user["username"] if user.get("username") else user.get("first_name", "")
        send(OPERATOR, f"💬 پیام جدید از {uname}:\n{text}", keyboard=False)
    return "ok"

@app.get("/")
def home():
    return "Telegram bot is running"

@app.get("/setup")
def setup():
    if not BASE_URL:
        return "BASE_URL not set", 500
    r = requests.get(f"{API}/setWebhook", params={"url": f"{BASE_URL}/webhook/{SECRET}"}, timeout=10)
    return r.text

# تنظیم خودکار وبهوک هنگام اجرا
if BASE_URL:
    try:
        requests.get(f"{API}/setWebhook", params={"url": f"{BASE_URL}/webhook/{SECRET}"}, timeout=10)
    except Exception:
        pass

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
