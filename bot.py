import os
import requests
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")


def enviar_telegram(mensaje):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    datos = {
        "chat_id": CHAT_ID,
        "text": mensaje,
        "parse_mode": "HTML",
        "disable_web_page_preview": False,
    }
    respuesta = requests.post(url, data=datos, timeout=20)
    respuesta.raise_for_status()
    print("Alerta enviada a Telegram!")
    try:
        return (respuesta.json().get("result") or {}).get("message_id") or True
    except Exception:
        return True