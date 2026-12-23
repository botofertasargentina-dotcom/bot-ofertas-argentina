import os
import json
import html
import requests

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "").strip()
OFFSET_FILE = "ml_manual_offset.txt"


def cargar_offset() -> int:
    if os.path.exists(OFFSET_FILE):
        try:
            with open(OFFSET_FILE, "r", encoding="utf-8") as f:
                return int(f.read().strip() or 0)
        except Exception:
            return 0
    return 0


def guardar_offset(offset: int):
    with open(OFFSET_FILE, "w", encoding="utf-8") as f:
        f.write(str(offset))


def formatear_ars(valor_str: str) -> int | None:
    limpio = (
        valor_str.replace("$", "")
        .replace("ARS", "")
        .replace(".", "")
        .replace(",", "")
        .strip()
    )
    return int(limpio) if limpio.isdigit() else None


def armar_mensaje(linea: str) -> str | None:
    partes = [p.strip() for p in linea.split("|")]
    if len(partes) < 3:
        return None

    link = partes[0]
    if not link.startswith(("http://", "https://")):
        return None

    titulo = partes[1]
    precio_ahora = formatear_ars(partes[2])
    precio_antes = formatear_ars(partes[3]) if len(partes) >= 4 else None

    if not titulo or precio_ahora is None:
        return None

    titulo_esc = html.escape(titulo)
    precio_txt = f"${precio_ahora:,.0f}".replace(",", ".")

    if precio_antes and precio_antes > precio_ahora:
        off = round((1 - (precio_ahora / precio_antes)) * 100)
        antes_txt = f"${precio_antes:,.0f}".replace(",", ".")
        ahorro_txt = f"${(precio_antes - precio_ahora):,.0f}".replace(",", ".")
        bloque_precio = (
            f"🔥 <b>{off}% OFF REAL</b>\n"
            f"💰 <b>Ahora: {precio_txt}</b>\n"
            f"🏷 Antes: <s>{antes_txt}</s> (Ahorrás {ahorro_txt})"
        )
    else:
        bloque_precio = f"💰 <b>Precio: {precio_txt}</b>"

    return (
        f"🛒 <b>OFERTA MERCADO LIBRE</b>\n\n"
        f"<b>{titulo_esc}</b>\n\n"
        f"{bloque_precio}\n\n"
        f"🔗 <a href=\"{html.escape(link, quote=True)}\">Ver oferta en Mercado Libre</a>"
    )


def publicar_en_canal(texto: str) -> bool:
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    r = requests.post(
        url,
        json={
            "chat_id": TELEGRAM_CHAT_ID,
            "text": texto,
            "parse_mode": "HTML",
            "disable_web_page_preview": False,
        },
        timeout=15,
    )
    return r.status_code == 200


def main():
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        print("Faltan TELEGRAM_BOT_TOKEN o TELEGRAM_CHAT_ID.")
        return

    offset = cargar_offset()
    params = {"timeout": 5}
    if offset:
        params["offset"] = offset + 1

    r = requests.get(
        f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/getUpdates",
        params=params,
        timeout=15,
    )
    if r.status_code != 200:
        print(f"Error en getUpdates: HTTP {r.status_code} - {r.text[:200]}")
        return

    updates = r.json().get("result", [])
    if not updates:
        print("Sin ofertas manuales nuevas de ML.")
        return

    nuevo_offset = offset
    publicadas = 0

    for upd in updates:
        upd_id = upd.get("update_id", 0)
        if upd_id > nuevo_offset:
            nuevo_offset = upd_id

        msg = upd.get("message") or {}
        chat = msg.get("chat") or {}
        # Solo procesa mensajes de tu chat privado con el bot (no lo que ya está en el canal)
        if chat.get("type") != "private":
            continue

        texto = (msg.get("text") or "").strip()
        if "|" not in texto:
            continue

        for linea in texto.splitlines():
            aviso = armar_mensaje(linea.strip())
            if aviso and publicar_en_canal(aviso):
                publicadas += 1

    if nuevo_offset > offset:
        guardar_offset(nuevo_offset)

    print(f"Ofertas manuales de ML publicadas: {publicadas}")


if __name__ == "__main__":
    main()
