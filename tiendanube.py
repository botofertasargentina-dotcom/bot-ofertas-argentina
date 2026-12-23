import hashlib
import html
import json
import os
import re
import time
import urllib.parse

import requests
from bs4 import BeautifulSoup

from bot import enviar_telegram

# ==============================================================================
# CONFIGURACIÓN TIENDANUBE (COLECCIONABLES / COMIQUERÍAS)
# ==============================================================================
DESCUENTO_MIN_TIENDANUBE = 50      # Mínimo % sobre precio tachado
CAIDA_HISTORIAL_TN = 0.80          # Alerta si cayó >=20% vs su propio historial
REAVISO_CAIDA_EXTRA = 0.80         # Solo reavisa si baja otro >=20%
PRECIO_MINIMO_ARS = 5000
MAX_ALERTAS_POR_TIENDA_TN = 5
TTL_ENVIADO = 14 * 24 * 3600

ARCHIVO_VISTOS = "vistos.json"
ARCHIVO_HISTORIAL = "historial_precios.json"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "es-AR,es;q=0.9",
}

TIENDAS_TIENDANUBE = [
    {"nombre": "Club del Cómic", "url": "https://www.clubdelcomic.com.ar", "rutas": ["/ofertas/", "/productos/"]},
    {"nombre": "Sector 2814", "url": "https://www.sector2814.com.ar", "rutas": ["/ofertas/", "/productos/"]},
    {"nombre": "Crossover", "url": "https://www.crossovercomics.com.ar", "rutas": ["/ofertas/", "/productos/"]},
]

PALABRAS_EXCLUIR = (
    "bootleg", "replica", "réplica", "alternativo", "impreso 3d",
    "impresion 3d", "impresión 3d", "generico", "genérico", "sin caja",
    "imitacion", "imitación", "sticker", "poster", "póster", "taza",
)


def pesos(x):
    return f"${round(x):,.0f}".replace(",", ".")


def parsear_precio_ar(texto):
    if not texto:
        return 0
    limpio = re.sub(r"[^\d,.]", "", texto.strip())
    if not limpio:
        return 0
    if "," in limpio and "." in limpio:
        limpio = limpio.replace(".", "").replace(",", ".")
    elif "." in limpio:
        partes = limpio.split(".")
        if len(partes[-1]) == 3:
            limpio = limpio.replace(".", "")
    elif "," in limpio:
        partes = limpio.split(",")
        if len(partes[-1]) == 2:
            limpio = limpio.replace(",", ".")
        else:
            limpio = limpio.replace(",", "")
    try:
        return int(round(float(limpio)))
    except ValueError:
        return 0


def cargar_json(ruta, default):
    if os.path.exists(ruta):
        try:
            with open(ruta, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError):
            return default
    return default


def guardar_json(ruta, data):
    tmp = f"{ruta}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    os.replace(tmp, ruta)


def scrapear_tienda_tiendanube(session, tienda):
    base = tienda["url"].rstrip("/")
    encontrados = []
    vistos_urls = set()

    for ruta in tienda["rutas"]:
        url = f"{base}{ruta}"
        try:
            r = session.get(url, headers=HEADERS, timeout=12)
            if r.status_code != 200:
                continue
        except requests.RequestException:
            continue

        soup = BeautifulSoup(r.text, "html.parser")
        cards = soup.select(".js-item-product, div[data-product-id]")

        for card in cards:
            texto_card = card.get_text(" ", strip=True).lower()
            if "sin stock" in texto_card or "agotado" in texto_card:
                continue

            name_el = card.select_one(".js-item-name, .item-name")
            link_el = card.select_one("a[href*='/productos/'], a.item-link")
            price_el = card.select_one(".js-price-display, .item-price")
            compare_el = card.select_one(".js-compare-price-display, .item-price-compare")

            if not (name_el and link_el and price_el):
                continue

            titulo = name_el.get_text(strip=True)
            t_low = titulo.lower()
            if any(bad in t_low for bad in PALABRAS_EXCLUIR):
                continue

            href = link_el.get("href", "").strip()
            link = urllib.parse.urljoin(base + "/", href)
            if link in vistos_urls:
                continue
            vistos_urls.add(link)

            precio = parsear_precio_ar(price_el.get_text())
            precio_lista = parsear_precio_ar(compare_el.get_text()) if compare_el else precio
            if precio < PRECIO_MINIMO_ARS:
                continue

            descuento = round(((precio_lista - precio) / precio_lista) * 100) if precio_lista > precio else 0
            pid = card.get("data-product-id") or hashlib.md5(link.encode("utf-8")).hexdigest()[:12]
            uid = f"TN_{tienda['nombre'].upper().replace(' ', '')}_{pid}"

            encontrados.append({
                "uid": uid,
                "tienda": tienda["nombre"],
                "titulo": titulo,
                "precio": precio,
                "precio_lista": precio_lista,
                "descuento": descuento,
                "link": link,
            })

    encontrados.sort(key=lambda x: (x["descuento"], -x["precio"]), reverse=True)
    return encontrados


def ejecutar_tiendanube(vistos=None, historial=None):
    print(f"\n🛍️ Escaneando {len(TIENDAS_TIENDANUBE)} tiendas Tiendanube (coleccionables)...")
    propio = vistos is None or historial is None
    if vistos is None:
        vistos = cargar_json(ARCHIVO_VISTOS, {})
    if historial is None:
        historial = cargar_json(ARCHIVO_HISTORIAL, {})

    enviadas = 0
    ahora = time.time()

    with requests.Session() as session:
        for tienda in TIENDAS_TIENDANUBE:
            enviadas_tienda = 0
            items = scrapear_tienda_tiendanube(session, tienda)
            print(f"   • {tienda['nombre']}: {len(items)} productos en stock revisados")

            for item in items:
                if enviadas_tienda >= MAX_ALERTAS_POR_TIENDA_TN:
                    break

                uid = item["uid"]
                precio = item["precio"]
                reg_hist = historial.get(uid)
                previo_ult = reg_hist.get("ultimo") if isinstance(reg_hist, dict) else (reg_hist if isinstance(reg_hist, (int, float)) else None)

                historial[uid] = {
                    "min": min(previo_ult, precio) if previo_ult else precio,
                    "ultimo": precio,
                    "ts": ahora,
                    "dias": (reg_hist.get("dias", {}) if isinstance(reg_hist, dict) else {}),
                }

                es_desc_ok = item["descuento"] >= DESCUENTO_MIN_TIENDANUBE
                es_baja_hist = bool(previo_ult and precio <= previo_ult * CAIDA_HISTORIAL_TN)

                if not (es_desc_ok or es_baja_hist):
                    continue

                reg_visto = vistos.get(uid)
                if isinstance(reg_visto, dict) and reg_visto.get("exp", 0) > ahora:
                    p_prev = reg_visto.get("precio")
                    if not (p_prev and precio <= p_prev * REAVISO_CAIDA_EXTRA):
                        continue

                linea_antes = f"💸 Lista: <s>{pesos(item['precio_lista'])}</s> (-{item['descuento']}%)\n" if item["precio_lista"] > precio else ""
                linea_hist = f"📉 Bajó desde {pesos(previo_ult)}\n" if es_baja_hist else ""

                mensaje = (
                    f"🧸 <b>Oferta Tiendanube en {html.escape(item['tienda'])}</b>\n"
                    f"📂 COLECCIONABLES / COMIQUERÍA\n\n"
                    f"📦 <b>{html.escape(item['titulo'])}</b>\n"
                    f"{linea_antes}"
                    f"💰 <b>Precio: {pesos(precio)}</b>\n"
                    f"{linea_hist}\n"
                    f"🔗 <a href='{html.escape(item['link'], quote=True)}'>Ver en {html.escape(item['tienda'])}</a>"
                )
                try:
                    enviar_telegram(mensaje)
                    vistos[uid] = {"exp": ahora + TTL_ENVIADO, "precio": precio}
                    enviadas += 1
                    enviadas_tienda += 1
                    print(f"   📤 TN ENVIADA ({item['tienda']}): {item['titulo'][:45]} | {pesos(precio)}")
                    time.sleep(0.8)
                except Exception as e:
                    print(f"   ⚠️ Error Telegram TN ({uid}): {e}")

    if propio:
        guardar_json(ARCHIVO_VISTOS, vistos)
        guardar_json(ARCHIVO_HISTORIAL, historial)

    print(f"✅ Tiendanube finalizado. Alertas enviadas: {enviadas}")
    return enviadas


if __name__ == "__main__":
    ejecutar_tiendanube()
