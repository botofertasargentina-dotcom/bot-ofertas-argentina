import argparse
import hashlib
import html
import json
import os
import re
import time
import urllib.parse

import requests
from bs4 import BeautifulSoup

try:
    import tiendas as core
    TIENE_CORE = True
except Exception as e:
    print(f"[WARN] No se pudo importar tiendas.py ({e}). Se usará salida por consola.", flush=True)
    core = None
    TIENE_CORE = False

# ==============================================================================
# CONFIGURACIÓN TIENDANUBE (COLECCIONABLES / COMIQUERÍAS / FIGURAS)
# ==============================================================================
DESCUENTO_MIN_TIENDANUBE = 50      # Mínimo % sobre precio tachado (solo marcas coleccionables premium)
CAIDA_HISTORIAL_TN = 0.70          # Alerta si cayó >=30% vs su propio historial
REAVISO_CAIDA_EXTRA = 0.80         # Solo reavisa si baja otro >=20%
PRECIO_MINIMO_ARS = 2_000          # Permite Blokees chicos < $6.5k
MAX_ALERTAS_POR_TIENDA_TN = 2      # 0, 1 o máximo 2 joyas difíciles por tienda
MAX_PAGINAS_POR_RUTA = 2
PAUSA_REQ = 1.0
TTL_ENVIADO = 48 * 3600            # 48h cooldown
TTL_HISTORIAL = 60 * 24 * 3600

ARCHIVO_VISTOS = "vistos_tn.json"
ARCHIVO_HISTORIAL = "historial_tn.json"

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
    {
        "nombre": "Somos Los Juguetes",
        "url": "https://www.somoslosjuguetes.com",
        "rutas": [
            "/categorias/figuras-coleccionables/",
            "/categorias/personajes-y-figuras/",
            "/juguetes-del-mes/",
            "/productos/",
        ],
    },
]

PALABRAS_EXCLUIR = (
    "bootleg", "replica", "réplica", "alternativo", "impreso 3d",
    "impresion 3d", "impresión 3d", "generico", "genérico", "sin caja",
    "imitacion", "imitación", "sticker", "poster", "póster", "taza",
    # Primera infancia / bebés (especialmente útil para Somos Los Juguetes)
    "sonajero", "mordillo", "chupete", "mamadera", "bebe", "bebé",
    "pelotero", "andador", "cuna", "pañal", "panal", "primera infancia",
    "didactico bebe", "didáctico bebé",
)

EXCLUIR_RE = re.compile(
    "|".join(rf"\b{re.escape(p)}\b" for p in PALABRAS_EXCLUIR),
    re.IGNORECASE,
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


def _extraer_imagen_card(card, base):
    img = card.select_one("img.js-item-image, img.item-image, img")
    if not img:
        return None
    for attr in ("data-srcset", "srcset"):
        raw = (img.get(attr) or "").strip()
        if raw:
            primera = raw.split(",")[0].strip().split(" ")[0]
            if primera and not primera.startswith("data:"):
                if primera.startswith("//"):
                    return f"https:{primera}"
                return urllib.parse.urljoin(base + "/", primera)
    for attr in ("data-src", "src"):
        raw = (img.get(attr) or "").strip()
        if raw and not raw.startswith("data:"):
            if raw.startswith("//"):
                return f"https:{raw}"
            return urllib.parse.urljoin(base + "/", raw)
    return None


def _es_target_coleccionable(titulo, precio):
    if TIENE_CORE and core is not None and hasattr(core, "detectar_coleccionable_target"):
        return core.detectar_coleccionable_target(titulo, precio) or ""
    t = titulo.lower()
    if "funko" in t and "pop" in t and 6_000 <= precio <= 19_999:
        return "Funko Pop < $20k"
    if "banpresto" in t and 10_000 <= precio <= 39_999:
        return "Banpresto < $40k"
    return ""


def scrapear_tienda_tiendanube(session, tienda):
    base = tienda["url"].rstrip("/")
    encontrados = []
    vistos_urls = set()
    bloqueada = False

    for ruta in tienda["rutas"]:
        if bloqueada:
            break
        for page in range(1, MAX_PAGINAS_POR_RUTA + 1):
            url = f"{base}{ruta}" if page == 1 else f"{base}{ruta}?page={page}"
            try:
                r = session.get(url, headers=HEADERS, timeout=12)
                if r.status_code in (403, 429):
                    print(f"   ⚠️ {tienda['nombre']}: HTTP {r.status_code} en {ruta} — corto tienda", flush=True)
                    bloqueada = True
                    break
                if r.status_code != 200:
                    break
            except requests.RequestException as e:
                print(f"   ⚠️ {tienda['nombre']}: error red en {ruta}: {e}", flush=True)
                break

            soup = BeautifulSoup(r.text, "html.parser")
            cards = soup.select(".js-item-product, div[data-product-id]")
            if not cards:
                break

            nuevos_en_pagina = 0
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

                titulo = html.unescape(name_el.get_text(" ", strip=True))
                if EXCLUIR_RE.search(titulo):
                    continue

                href = link_el.get("href", "").strip()
                link = urllib.parse.urljoin(base + "/", href)
                if link in vistos_urls:
                    continue
                vistos_urls.add(link)
                nuevos_en_pagina += 1

                precio = parsear_precio_ar(price_el.get_text())
                precio_lista = parsear_precio_ar(compare_el.get_text()) if compare_el else precio
                if precio < PRECIO_MINIMO_ARS:
                    continue

                descuento = round(((precio_lista - precio) / precio_lista) * 100) if precio_lista > precio else 0
                pid = card.get("data-product-id") or hashlib.md5(link.encode("utf-8")).hexdigest()[:12]
                uid = f"TN_{re.sub(r'[^A-Z0-9]', '', tienda['nombre'].upper())}_{pid}"
                imagen = _extraer_imagen_card(card, base)
                target = _es_target_coleccionable(titulo, precio)

                encontrados.append({
                    "uid": uid,
                    "tienda": tienda["nombre"],
                    "titulo": titulo,
                    "precio": precio,
                    "precio_lista": precio_lista,
                    "descuento": descuento,
                    "link": link,
                    "imagen": imagen,
                    "target": target,
                })

            if page < MAX_PAGINAS_POR_RUTA:
                if nuevos_en_pagina == 0:
                    break
                time.sleep(PAUSA_REQ)

    encontrados.sort(key=lambda x: (1 if x["target"] else 0, x["descuento"], -x["precio"]), reverse=True)
    return encontrados


def _enviar_mensaje(mensaje, foto_url=None, dry_run=False):
    if dry_run:
        resumen = re.sub(r"<[^>]+>", "", mensaje).replace("\n", " | ")[:180]
        print(f"   [DRY-RUN] {resumen}", flush=True)
        return True
    if TIENE_CORE and core is not None:
        return bool(core.enviar_telegram_seguro(mensaje, foto=foto_url))
    print(f"   [NO-CORE] {mensaje}", flush=True)
    return False


def ejecutar_tiendanube(vistos=None, historial=None, dry_run=False):
    print(f"\n🛍️ Escaneando {len(TIENDAS_TIENDANUBE)} tiendas Tiendanube (coleccionables)...", flush=True)
    propio = vistos is None or historial is None
    if vistos is None:
        vistos = cargar_json(ARCHIVO_VISTOS, {})
    if historial is None:
        historial = cargar_json(ARCHIVO_HISTORIAL, {})

    ahora = time.time()
    # Limpieza básica de expirados
    vistos = {k: v for k, v in vistos.items() if isinstance(v, dict) and v.get("exp", 0) > ahora}
    historial = {
        k: v for k, v in historial.items()
        if isinstance(v, dict) and (ahora - v.get("ts", ahora)) < TTL_HISTORIAL
    }

    enviadas = 0

    with requests.Session() as session:
        for tienda in TIENDAS_TIENDANUBE:
            enviadas_tienda = 0
            items = scrapear_tienda_tiendanube(session, tienda)
            print(f"   • {tienda['nombre']}: {len(items)} productos en stock revisados", flush=True)

            candidatos = []
            for item in items:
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

                es_premium = bool(
                    TIENE_CORE and core is not None and hasattr(core, "MARCAS_COLECCIONABLES_PREMIUM_RE")
                    and core.MARCAS_COLECCIONABLES_PREMIUM_RE.search(item["titulo"])
                )
                es_desc_ok = es_premium and item["descuento"] >= DESCUENTO_MIN_TIENDANUBE
                es_baja_hist = bool(es_premium and previo_ult and precio <= previo_ult * CAIDA_HISTORIAL_TN)
                es_target = bool(item["target"])

                if not (es_desc_ok or es_baja_hist or es_target):
                    continue

                reg_visto = vistos.get(uid)
                if isinstance(reg_visto, dict) and reg_visto.get("exp", 0) > ahora:
                    p_prev = reg_visto.get("precio")
                    if not (p_prev and precio <= p_prev * REAVISO_CAIDA_EXTRA):
                        continue

                score = (100 if es_target else 0) + item["descuento"]
                candidatos.append((score, item, previo_ult, es_baja_hist))

            candidatos.sort(key=lambda x: (x[0], -x[1]["precio"]), reverse=True)

            for _, item, previo_ult, es_baja_hist in candidatos:
                if enviadas_tienda >= MAX_ALERTAS_POR_TIENDA_TN:
                    break

                uid = item["uid"]
                precio = item["precio"]
                linea_antes = f"💸 Lista: <s>{pesos(item['precio_lista'])}</s> (-{item['descuento']}%)\n" if item["precio_lista"] > precio else ""
                linea_hist = f"📉 Bajó desde {pesos(previo_ult)}\n" if es_baja_hist else ""
                linea_target = f"🎯 Precio objetivo ({html.escape(item['target'])})\n" if item["target"] else ""

                mensaje = (
                    f"🧸 <b>Oferta Tiendanube en {html.escape(item['tienda'])}</b>\n"
                    f"📂 COLECCIONABLES / FIGURAS\n\n"
                    f"📦 <b>{html.escape(item['titulo'])}</b>\n"
                    f"{linea_antes}"
                    f"💰 <b>Precio: {pesos(precio)}</b>\n"
                    f"{linea_target}"
                    f"{linea_hist}\n"
                    f"🔗 <a href='{html.escape(item['link'], quote=True)}'>Ver en {html.escape(item['tienda'])}</a>"
                )
                try:
                    if _enviar_mensaje(mensaje, foto_url=item.get("imagen"), dry_run=dry_run):
                        if not dry_run:
                            vistos[uid] = {"exp": ahora + TTL_ENVIADO, "precio": precio}
                        enviadas += 1
                        enviadas_tienda += 1
                        print(f"   📤 TN ({item['tienda']}): {item['titulo'][:45]} | {pesos(precio)}", flush=True)
                        if not dry_run:
                            time.sleep(0.8)
                except Exception as e:
                    print(f"   ⚠️ Error Telegram TN ({uid}): {e}", flush=True)

    if propio and not dry_run:
        guardar_json(ARCHIVO_VISTOS, vistos)
        guardar_json(ARCHIVO_HISTORIAL, historial)

    print(f"✅ Tiendanube finalizado. Alertas enviadas: {enviadas}", flush=True)
    return enviadas


def main():
    parser = argparse.ArgumentParser(description="Scanner Tiendanube (comiquerías y coleccionables)")
    parser.add_argument("--reset", action="store_true", help="Borra vistos e historial de Tiendanube")
    parser.add_argument("--dry-run", action="store_true", help="No envía a Telegram ni guarda estado")
    args = parser.parse_args()

    if args.reset and not args.dry_run:
        for f in (ARCHIVO_VISTOS, ARCHIVO_HISTORIAL):
            if os.path.exists(f):
                os.remove(f)
        print("🧹 Estado Tiendanube reseteado.", flush=True)

    ejecutar_tiendanube(dry_run=args.dry_run)


if __name__ == "__main__":
    main()
