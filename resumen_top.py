import argparse
import glob
import html
import json
import os
import re
import time

import requests
from dotenv import load_dotenv

# ==============================================================================
# RESUMEN AUTOMÁTICO: TOP 3 POR RUBRO + TOP 10 GLOBAL
# ------------------------------------------------------------------------------
# Lee todos los recientes_*.jsonl generados por los 4 workflows por rubro,
# puntúa cada oferta (BUG / baja fuerte / target / % OFF / marca top) y manda
# un único mensaje súper escaneable a Telegram para elegir qué publicar en X.
# ==============================================================================
MARCAS_TOP_RE = re.compile(
    r"\b(nike|adidas|puma|new\s+balance|asics|salomon|vans|under\s+armour|"
    r"samsung|lg|sony|apple|iphone|xiaomi|motorola|lenovo|hp|asus|dell|acer|"
    r"philips|whirlpool|electrolux|bosch|bgh|surrey|drean|jbl|logitech|razer|"
    r"ps5|playstation|xbox|nintendo|rtx|ryzen|intel|corsair|kingston|"
    r"banpresto|funko|bandai|mcfarlane|blokees|iron\s+studios|minico)\b",
    re.IGNORECASE,
)

RUBRO_LABELS = {
    "electro": "⚡ Electro y Tecnología",
    "hardware": "🖥️ Hardware y PC",
    "deportes": "👟 Deportes, Calzado y Moda",
    "varios": "🧸 Varios y Coleccionables",
}
RUBRO_ORDEN = ("electro", "hardware", "deportes", "varios")


def pesos(val):
    return f"${round(val):,.0f}".replace(",", ".")


def calcular_score(it):
    score = 0
    if it.get("es_bug"):
        score += 50
    if it.get("es_target"):
        score += 35
    score += min(95, int(it.get("descuento") or 0))
    if MARCAS_TOP_RE.search(str(it.get("titulo") or "")):
        score += 15
    return score


def cargar_recientes(horas=4.0, patron="recientes_*.jsonl"):
    ahora = time.time()
    corte = ahora - (horas * 3600)
    vistos = set()
    ofertas = []

    for ruta in sorted(glob.glob(patron)):
        try:
            with open(ruta, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        obj = json.loads(line)
                    except Exception:
                        continue
                    if not isinstance(obj, dict):
                        continue
                    if float(obj.get("ts") or 0) < corte:
                        continue
                    link = str(obj.get("link") or "").strip()
                    tit = str(obj.get("titulo") or "").strip()
                    if not tit:
                        continue
                    clave = link or re.sub(r"[^a-z0-9]+", " ", tit.lower()).strip()[:60]
                    if clave in vistos:
                        continue
                    vistos.add(clave)
                    obj["_score"] = calcular_score(obj)
                    ofertas.append(obj)
        except OSError:
            continue

    ofertas.sort(key=lambda x: (-x["_score"], -int(x.get("descuento") or 0), int(x.get("precio") or 0)))
    return ofertas


def _formatear_linea(idx, it):
    titulo = html.escape(str(it.get("titulo") or "")[:62])
    tienda = html.escape(str(it.get("tienda") or "").strip())
    precio = int(it.get("precio") or 0)
    desc = int(it.get("descuento") or 0)
    link = str(it.get("link") or "").strip()

    marca_bug = "🚨 " if it.get("es_bug") else ("🎯 " if it.get("es_target") else "")
    p_txt = f"<b>{pesos(precio)}</b>" if precio > 0 else ""
    d_txt = f" (-{desc}%)" if desc >= 5 else ""
    t_txt = f" · {tienda}" if tienda else ""
    if link:
        return f"{idx}. {marca_bug}<a href='{html.escape(link, quote=True)}'>{titulo}</a>\n    💰 {p_txt}{d_txt}{t_txt}"
    return f"{idx}. {marca_bug}{titulo}\n    💰 {p_txt}{d_txt}{t_txt}"


def construir_mensajes_resumen(ofertas, horas):
    if not ofertas:
        return []

    total = len(ofertas)
    # 1) Top 3 por rubro
    partes_rubro = [f"🏆 <b>TOP 3 POR RUBRO (últimas {int(horas) if float(horas).is_integer() else horas}h · {total} ofertas)</b>"]
    for rubro in RUBRO_ORDEN:
        grupo = [o for o in ofertas if str(o.get("rubro") or "").lower() == rubro][:3]
        if not grupo:
            continue
        partes_rubro.append(f"\n<b>{RUBRO_LABELS.get(rubro, rubro)}</b>")
        for i, it in enumerate(grupo, 1):
            partes_rubro.append(_formatear_linea(i, it))

    # Otros rubros si hubiera
    otros = [o for o in ofertas if str(o.get("rubro") or "").lower() not in RUBRO_ORDEN][:3]
    if otros:
        partes_rubro.append("\n<b>📦 Otros</b>")
        for i, it in enumerate(otros, 1):
            partes_rubro.append(_formatear_linea(i, it))

    return ["\n".join(partes_rubro)[:4000]]


def enviar_telegram_html(token, chat_id, texto):
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": texto,
        "parse_mode": "HTML",
        "disable_web_page_preview": True,
    }
    for intento in range(2):
        r = requests.post(url, json=payload, timeout=15)
        if r.status_code == 200:
            return True
        if r.status_code == 429 and intento == 0:
            try:
                wait_s = int((r.json().get("parameters") or {}).get("retry_after") or 3)
            except Exception:
                wait_s = 3
            time.sleep(min(15, max(2, wait_s)))
            continue
        print(f"⚠️ Error Telegram resumen: HTTP {r.status_code} {r.text[:180]}")
        return False
    return False


def main():
    parser = argparse.ArgumentParser(description="Resumen Top 3 por rubro")
    parser.add_argument("--horas", type=float, default=4.0, help="Ventana en horas (default: 4)")
    parser.add_argument("--dry-run", action="store_true", help="Muestra en consola sin mandar a Telegram")
    args = parser.parse_args()

    load_dotenv()
    token = (os.getenv("TELEGRAM_BOT_TOKEN") or os.getenv("TELEGRAM_TOKEN") or "").strip()
    chat_id = (os.getenv("TELEGRAM_CHAT_ID") or os.getenv("CHAT_ID") or "").strip()

    ofertas = cargar_recientes(horas=args.horas)
    if not ofertas:
        print(f"ℹ️ Sin ofertas registradas en las últimas {args.horas:g}h. No se envía resumen.")
        return

    mensajes = construir_mensajes_resumen(ofertas, args.horas)
    print(f"📊 Resumen armado con {len(ofertas)} ofertas recientes ({len(mensajes)} mensajes).")

    if args.dry_run or not token or not chat_id:
        for i, m in enumerate(mensajes, 1):
            print(f"\n--- MENSAJE {i} ---")
            print(re.sub(r"<[^>]+>", "", html.unescape(m)))
        return

    for m in mensajes:
        enviar_telegram_html(token, chat_id, m)
        time.sleep(0.8)
    print("✅ Resumen Top 3 por rubro enviado a Telegram.")


if __name__ == "__main__":
    main()
