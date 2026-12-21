import os
import time
import json
import requests
from dotenv import load_dotenv

load_dotenv()

CLIENT_ID = os.getenv("ML_CLIENT_ID")
CLIENT_SECRET = os.getenv("ML_CLIENT_SECRET")
TOKEN_FILE = "token_cache.json"


def obtener_token():
    # 1. Revisar si ya hay un token guardado y vigente
    if os.path.exists(TOKEN_FILE):
        with open(TOKEN_FILE, "r", encoding="utf-8") as f:
            cache = json.load(f)
            if time.time() < cache.get("expires_at", 0):
                return cache["access_token"]

    # 2. Si no existe o venció, pedir uno nuevo
    url = "https://api.mercadolibre.com/oauth/token"
    payload = {
        "grant_type": "client_credentials",
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET,
    }
    respuesta = requests.post(url, data=payload, timeout=20)
    respuesta.raise_for_status()
    datos = respuesta.json()

    access_token = datos["access_token"]
    # Restamos 5 minutos de margen antes del vencimiento real
    expires_at = time.time() + datos.get("expires_in", 21600) - 300

    with open(TOKEN_FILE, "w", encoding="utf-8") as f:
        json.dump({"access_token": access_token, "expires_at": expires_at}, f)

    return access_token