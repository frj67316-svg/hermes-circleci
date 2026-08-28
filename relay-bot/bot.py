#!/usr/bin/env python3
"""
Telegram -> CircleCI relay bot (hosted on Render).

Flow:
  Telegram message  ->  this bot (webhook)  ->  triggers a CircleCI pipeline
  (with the message text)  ->  CircleCI runs Hermes, which replies on Telegram
  via the bot token (sending only; this bot owns receiving, no conflict).

Env vars (set on Render, never in code):
  TELEGRAM_BOT_TOKEN   - the bot token
  TELEGRAM_ALLOWED_USERS - comma-separated chat ids allowed to wake Hermes
  CCI_TOKEN            - CircleCI personal API token
  CCI_PROJECT_SLUG    - e.g. circleci/KTqUMxSGh7zCdKJnfSYVU3/LkUCKqosqbugxaiXgZ4Kjr
  PORT                 - Render provides this
"""
import os
import sys
import json
import time
import threading
import requests
from flask import Flask, request, abort

app = Flask(__name__)

TG_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
ALLOWED = {u.strip() for u in os.environ.get("TELEGRAM_ALLOWED_USERS", "").split(",") if u.strip()}
CCI_TOKEN = os.environ.get("CCI_TOKEN", "")
CCI_SLUG = os.environ.get("CCI_PROJECT_SLUG", "")
BASE = f"https://api.telegram.org/bot{TG_TOKEN}" if TG_TOKEN else ""
CCI_API = "https://circleci.com/api/v2"


def tg_send(chat_id, text):
    if not TG_TOKEN:
        return
    # Telegram caps messages at 4096 chars
    text = text[:4000]
    try:
        requests.post(f"{BASE}/sendMessage",
                      data={"chat_id": chat_id, "text": text, "parse_mode": "Markdown"},
                      timeout=20)
    except Exception as e:
        print("tg_send err:", e, file=sys.stderr)


def trigger_hermes(message):
    """Trigger the CircleCI pipeline, passing the message as a parameter."""
    if not CCI_TOKEN or not CCI_SLUG:
        return False, "relay not configured (CCI_TOKEN/CCI_PROJECT_SLUG missing)"
    try:
        r = requests.post(
            f"{CCI_API}/project/{CCI_SLUG}/pipeline",
            headers={"Circle-Token": CCI_TOKEN, "Content-Type": "application/json"},
            json={"parameters": {"MSG": message}},
            timeout=30,
        )
        if r.status_code in (200, 201):
            return True, r.json().get("id", "")
        return False, f"CircleCI {r.status_code}: {r.text[:200]}"
    except Exception as e:
        return False, str(e)


@app.route("/telegram", methods=["POST"])
def telegram_webhook():
    data = request.get_json(force=True, silent=True)
    if not data:
        abort(400)
    msg = data.get("message") or data.get("edited_message") or {}
    chat = msg.get("chat", {})
    chat_id = str(chat.get("id", ""))
    text = (msg.get("text") or msg.get("caption") or "").strip()
    if not text:
        return "ok"
    if ALLOWED and chat_id not in ALLOWED:
        tg_send(chat_id, "مسموحش يا عم، مش من رقمك.")
        return "ok"
    # Ack first so the user knows it's waking
    tg_send(chat_id, "⏳ بصحّي هيرمس على CircleCI... هيرد عليك كده كده.")
    ok, info = trigger_hermes(text)
    if not ok:
        tg_send(chat_id, f"⚠️ حصلت مشكلة في التشغيل: {info}")
        print("trigger failed:", info, file=sys.stderr)
    return "ok"


@app.route("/healthz")
def health():
    return "ok", 200


def set_webhook():
    """Point Telegram at this Render app's /telegram endpoint."""
    url = os.environ.get("PUBLIC_URL")  # e.g. https://hermes-relay.onrender.com
    if not (TG_TOKEN and url):
        print("set_webhook skipped (no token/url)", file=sys.stderr)
        return
    try:
        r = requests.post(f"{BASE}/setWebhook", data={"url": f"{url.rstrip('/')}/telegram"},
                          timeout=20)
        print("setWebhook:", r.status_code, r.text[:120], file=sys.stderr)
    except Exception as e:
        print("setWebhook err:", e, file=sys.stderr)


if __name__ == "__main__":
    threading.Thread(target=set_webhook, daemon=True).start()
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port)
