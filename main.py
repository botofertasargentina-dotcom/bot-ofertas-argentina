import os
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


def armar_publicacion(linea: str) -> tuple[str, str] | None:
    # Acepta tanto '|' como ' / ' (con espacios) para que no reniegues con el teclado
    if "|" in linea:
        partes = [p.strip() for p in linea.split("|")]
    elif " / " in linea:
        partes = [p.strip() for p in linea.split(" / ")]
    else:
        return None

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
            f"<blockquote>"
            f"🔥 <b>{off}% OFF REAL</b>\n"
            f"💰 <b>Ahora: {precio_txt}</b>\n"
            f"🏷 Antes: <s>{antes_txt}</s>\n"
            f"✨ Ahorrás: <b>{ahorro_txt}</b>"
            f"</blockquote>"
        )
    else:
        bloque_precio = (
            f"<blockquote>"
            f"💰 <b>Precio: {precio_txt}</b>"
            f"</blockquote>"
        )

    texto = (
        f"🟡 <b>OFERTA EN MERCADO LIBRE</b>\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"📦 <b>{titulo_esc}</b>\n\n"
        f"{bloque_precio}\n"
        f"⚡ <i>Stock y precio verificados al momento de publicar</i>"
    )
    return texto, link


def publicar_en_canal(texto: str, link: str) -> bool:
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    r = requests.post(
        url,
        json={
            "chat_id": TELEGRAM_CHAT_ID,
            "text": texto,
            "parse_mode": "HTML",
            "disable_web_page_preview": False,
            "reply_markup": {
                "inline_keyboard": [
                    [{"text": "🔥 VER OFERTA EN MERCADO LIBRE", "url": link}]
                ]
            },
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
        if chat.get("type") != "private":
            continue

        texto = (msg.get("text") or "").strip()
        if "|" not in texto and " / " not in texto:
            continue

        for linea in texto.splitlines():
            res = armar_publicacion(linea.strip())
            if res and publicar_en_canal(res[0], res[1]):
                publicadas += 1

    if nuevo_offset > offset:
        guardar_offset(nuevo_offset)

    print(f"Ofertas manuales de ML publicadas: {publicadas}")


if __name__ == "__main__":
    main()
