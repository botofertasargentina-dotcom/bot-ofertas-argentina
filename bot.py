import os
import requests
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")


def enviar_telegram(mensaje):
    token = (os.getenv("TELEGRAM_BOT_TOKEN") or os.getenv("TELEGRAM_TOKEN") or TOKEN or "").strip()
    chat_id = (
        os.getenv("TELEGRAM_GROUP_CHAT_ID")
        or os.getenv("TELEGRAM_CHAT_ID")
        or os.getenv("CHAT_ID")
        or CHAT_ID
        or ""
    ).strip()
    raw_topic = (os.getenv("TELEGRAM_TOPIC_ID") or "").strip()
    topic_id = int(raw_topic) if raw_topic.isdigit() and int(raw_topic) > 0 else None

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    datos = {
        "chat_id": chat_id,
        "text": mensaje,
        "parse_mode": "HTML",
        "disable_web_page_preview": False,
    }
    if topic_id is not None:
        datos["message_thread_id"] = topic_id
    respuesta = requests.post(url, data=datos, timeout=20)
    respuesta.raise_for_status()
    print("Alerta enviada a Telegram!")
    try:
        return (respuesta.json().get("result") or {}).get("message_id") or True
    except Exception:
        return True