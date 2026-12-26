import argparse
import html
import json
import os
import re
import time

import requests

try:
    import tiendas as core
    TIENE_CORE = True
except Exception as e:
    print(f"[WARN] No se pudo importar tiendas.py ({e}). Se usará salida por consola.")
    core = None
    TIENE_CORE = False

ARCHIVO_VISTOS = "vistos_apis.json"
ARCHIVO_HISTORIAL = "historial_apis.json"
TTL_ALERTA_SEG = 48 * 3600
TTL_HISTORIAL_SEG = 60 * 24 * 3600
MAX_ALERTAS_POR_TIENDA = 10
TIMEOUT_REQ = 12

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json",
    "Accept-Language": "es-AR,es;q=0.9,en;q=0.8",
}

TIENDAS_API = [
    # Shopify (products.json abierto)
    {"nombre": "Kappa AR", "url": "https://www.kappastore.com.ar", "tipo": "shopify", "rubro": "deportes"},
    {"nombre": "Salomon AR", "url": "https://www.salomonstore.com.ar", "tipo": "shopify", "rubro": "deportes"},
    {"nombre": "Skechers AR", "url": "https://www.skechers.com.ar", "tipo": "shopify", "rubro": "deportes"},
    {"nombre": "Ansilta", "url": "https://www.ansilta.com", "tipo": "shopify", "rubro": "outdoor"},
    {"nombre": "Columbia AR", "url": "https://www.columbiasportswear.com.ar", "tipo": "shopify", "rubro": "outdoor"},
    # WooCommerce (Store API abierta)
    {"nombre": "Cristóbal Colón", "url": "https://www.cristobalcolon.com", "tipo": "woocommerce", "rubro": "deportes"},
    {"nombre": "Xiaomi Store AR", "url": "https://xiaomistore.com.ar", "tipo": "woocommerce", "rubro": "electro"},
    {"nombre": "Acuario Insumos", "url": "https://www.acuarioinsumos.com.ar", "tipo": "woocommerce", "rubro": "hardware"},
]

MARCAS_TOP = (
    "adidas", "puma", "reebok", "new balance", "under armour",
    "asics", "fila", "jordan", "vans", "salomon",
)
PALABRAS_EXCLUIDAS_KIDS = (
    "kids", "kid", "niño", "niña", "niños", "niñas",
    "nino", "nina", "ninos", "ninas", "nene", "nena",
    "bebé", "bebe", "infantil", "infantiles", "toddler",
    "junior", "jr", "youth", "preescolar", "colegial",
    "ps", "td", "gs",
)
KIDS_RE = re.compile(
    r"(?<![a-z0-9])(?:" + "|".join(re.escape(p) for p in PALABRAS_EXCLUIDAS_KIDS) + r")(?![a-z0-9])",
    re.IGNORECASE,
)
NO_ES_ZAPATILLA_RE = re.compile(
    r"\b(?:"
    r"remera|camiseta|musculosa|chomba|buzo|campera|chaleco|pantalon|pantalón|"
    r"jogging|jogger|short|bermuda|calza|legging|top|conjunto|sweater|vestido|"
    r"pollera|media|medias|soquete|gorra|visera|piluso|mochila|bolso|riñonera|"
    r"botin|botín|botines|ojota|ojotas|sandalia|chinela|chancleta|zueco|bota|"
    r"borcego|pantufla|pelota|guante|guantes|plantilla|cordon|cordones|limpiador"
    r")\b",
    re.IGNORECASE,
)
PALABRAS_ALTO_OFF_75 = (
    "ojota", "sandalia", "chinela", "mochila", "bolso",
    "riñonera", "gorra", "media", "medias", "accesorio",
)
PALABRAS_BOTINES = ("botin", "botín", "botines")

EXCLUIR_ELECTRO_RE = re.compile(
    r"\b(?:funda|vidrio|templado|cable|malla|correa|repuesto|adaptador|protector|cargador|film)\b",
    re.IGNORECASE,
)
EXCLUIR_HARDWARE_RE = re.compile(
    r"\b(?:cable|adaptador|soporte|pad|mousepad|pasta\s+t[eé]rmica|repuesto|funda|limpiador|pila|pilas|conector|splitter)\b",
    re.IGNORECASE,
)


def _tiene_marca(texto, marcas):
    return any(re.search(rf"\b{re.escape(m)}\b", texto) for m in marcas)


def _es_solo_talles_ninos(talles):
    nums = []
    for t in talles or []:
        m = re.match(r"^(\d{2})(?:[.,]\d)?$", str(t).strip())
        if m:
            nums.append(int(m.group(1)))
    return bool(nums) and max(nums) <= 34


def formatear_precio_ar(valor):
    return f"${int(round(valor)):,}".replace(",", ".")


def cargar_json(ruta, default):
    if os.path.exists(ruta):
        try:
            with open(ruta, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError):
            return default
    return default


def guardar_json_atomico(ruta, data):
    tmp = f"{ruta}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, ruta)


def _parse_float(val):
    if val is None or val == "":
        return 0.0
    try:
        return float(val)
    except (ValueError, TypeError):
        return 0.0


def parsear_producto_shopify(p, base_url):
    variants = p.get("variants") or []
    disponibles = [
        v for v in variants
        if isinstance(v, dict) and v.get("available") is True and _parse_float(v.get("price")) > 0
    ]
    if not disponibles:
        return None

    mejor_v = min(disponibles, key=lambda v: _parse_float(v.get("price")))
    precio = _parse_float(mejor_v.get("price"))
    comp = _parse_float(mejor_v.get("compare_at_price"))
    precio_lista = comp if comp > precio else precio

    # Detectar índice de opción para talles
    size_idx = None
    for idx, opt in enumerate(p.get("options") or [], start=1):
        if isinstance(opt, dict):
            opt_name = str(opt.get("name") or "").lower()
            if "talle" in opt_name or "size" in opt_name:
                size_idx = f"option{idx}"
                break

    talles = []
    if size_idx:
        for v in disponibles:
            val = str(v.get(size_idx) or "").strip()
            if val and val.lower() != "default title" and val not in talles:
                talles.append(val)

    handle = (p.get("handle") or "").strip()
    url = f"{base_url.rstrip('/')}/products/{handle}" if handle else base_url
    imgs = p.get("images") or []
    imagen = imgs[0].get("src") if imgs and isinstance(imgs[0], dict) else None
    tags = p.get("tags") or []
    if isinstance(tags, str):
        tags = [tags]
    categoria = " ".join(
        part for part in (
            str(p.get("product_type") or ""),
            str(p.get("vendor") or ""),
            " ".join(str(t) for t in tags),
        ) if part
    ).strip()

    return {
        "uid": f"SH_{base_url}_{p.get('id') or handle}",
        "nombre": html.unescape(str(p.get("title") or "").strip()),
        "marca": str(p.get("vendor") or "").strip(),
        "precio": precio,
        "precio_lista": precio_lista,
        "url": url,
        "imagen": imagen,
        "talles": talles,
        "categoria": categoria,
    }


def traer_shopify(session, tienda, max_paginas=4):
    base = tienda["url"].rstrip("/")
    productos = []
    for page in range(1, max_paginas + 1):
        try:
            r = session.get(
                f"{base}/products.json",
                headers=HEADERS,
                params={"limit": 250, "page": page},
                timeout=TIMEOUT_REQ,
            )
            if r.status_code != 200:
                print(f"   ⚠️ {tienda['nombre']} Shopify HTTP {r.status_code} (p{page})")
                break
            items = (r.json() or {}).get("products") or []
        except Exception as e:
            print(f"   ⚠️ {tienda['nombre']} Shopify error (p{page}): {e}")
            break
        if not items:
            break
        for p in items:
            if not isinstance(p, dict):
                continue
            prod = parsear_producto_shopify(p, base)
            if prod and prod["nombre"]:
                productos.append(prod)
        if len(items) < 250:
            break
    return productos


def parsear_producto_woocommerce(p, base_url):
    if not p.get("is_in_stock"):
        return None
    prices = p.get("prices") or {}
    minor = int(prices.get("currency_minor_unit") or 0)
    divisor = 10 ** minor if minor >= 0 else 1
    precio = _parse_float(prices.get("price")) / divisor
    regular = _parse_float(prices.get("regular_price")) / divisor
    precio_lista = regular if regular > precio else precio
    if precio <= 0:
        return None

    nombre = html.unescape(str(p.get("name") or "").strip())
    url = str(p.get("permalink") or "").strip()
    if not nombre or not url:
        return None

    imgs = p.get("images") or []
    imagen = imgs[0].get("src") if imgs and isinstance(imgs[0], dict) else None

    cats = p.get("categories") or []
    categoria = " | ".join(
        str(c.get("name") or "") for c in cats if isinstance(c, dict) and c.get("name")
    )

    talles = []
    for attr in p.get("attributes") or []:
        if not isinstance(attr, dict):
            continue
        aname = str(attr.get("name") or "").lower()
        if "talle" in aname or "size" in aname:
            for term in attr.get("terms") or []:
                if isinstance(term, dict) and term.get("name"):
                    val = str(term["name"]).strip()
                    if val and val not in talles:
                        talles.append(val)

    return {
        "uid": f"WC_{base_url}_{p.get('id') or url}",
        "nombre": nombre,
        "marca": "",
        "precio": precio,
        "precio_lista": precio_lista,
        "url": url,
        "imagen": imagen,
        "talles": talles,
        "categoria": categoria,
    }


def traer_woocommerce(session, tienda, max_paginas=5):
    base = tienda["url"].rstrip("/")
    productos = []
    for page in range(1, max_paginas + 1):
        try:
            r = session.get(
                f"{base}/wp-json/wc/store/v1/products",
                headers=HEADERS,
                params={"per_page": 100, "page": page},
                timeout=TIMEOUT_REQ,
            )
            if r.status_code != 200:
                print(f"   ⚠️ {tienda['nombre']} Woo HTTP {r.status_code} (p{page})")
                break
            items = r.json()
            if not isinstance(items, list):
                break
        except Exception as e:
            print(f"   ⚠️ {tienda['nombre']} Woo error (p{page}): {e}")
            break
        if not items:
            break
        for p in items:
            if not isinstance(p, dict):
                continue
            prod = parsear_producto_woocommerce(p, base)
            if prod:
                productos.append(prod)
        if len(items) < 100:
            break
    return productos


def evaluar_producto(prod, precio_anterior, rubro):
    nombre_low = prod["nombre"].lower()
    url_low = (prod.get("url") or "").lower()
    cat_low = (prod.get("categoria") or "").lower()
    marca_low = (prod.get("marca") or "").lower()
    precio = prod["precio"]
    lista = prod["precio_lista"]

    if KIDS_RE.search(nombre_low) or KIDS_RE.search(url_low) or KIDS_RE.search(cat_low):
        return False, "", 0
    if _es_solo_talles_ninos(prod.get("talles")):
        return False, "", 0

    off_lista = round((1 - (precio / lista)) * 100) if lista > precio else 0
    baja_hist = round((1 - (precio / precio_anterior)) * 100) if (precio_anterior and precio_anterior > precio) else 0
    mejor_off = max(off_lista, baja_hist)

    if rubro == "deportes":
        if any(re.search(rf"\b{re.escape(p)}(?:s|es)?\b", nombre_low) for p in PALABRAS_ALTO_OFF_75):
            return (True, f"Accesorio/Ojota -{mejor_off}%", mejor_off) if mejor_off >= 75 else (False, "", 0)
        if any(re.search(rf"\b{re.escape(p)}\b", nombre_low) for p in PALABRAS_BOTINES):
            return (True, f"Botines -{mejor_off}%", mejor_off) if mejor_off >= 65 else (False, "", 0)
        if ("zapatilla" in nombre_low or "zapatillas" in nombre_low) and not NO_ES_ZAPATILLA_RE.search(nombre_low):
            texto_marca = f"{marca_low} {nombre_low}"
            if _tiene_marca(texto_marca, ("nike",)) and precio < 65000:
                return True, "Zapatilla Nike < $65k", mejor_off
            if _tiene_marca(texto_marca, MARCAS_TOP) and precio < 50000:
                return True, "Zapatilla Marca Top < $50k", mejor_off
            if _tiene_marca(texto_marca, ("topper",)) and precio < 25000:
                return True, "Zapatilla Topper < $25k", mejor_off
            if precio < 30000:
                return True, "Zapatilla < $30k", mejor_off
            if off_lista >= 60:
                return True, f"Zapatilla -{off_lista}%", off_lista
        if off_lista >= 60:
            return True, f"Deportes -{off_lista}%", off_lista
        if baja_hist >= 30:
            return True, f"Bajó -{baja_hist}% vs historial", baja_hist
        return False, "", 0

    if rubro == "outdoor":
        if any(re.search(rf"\b{re.escape(p)}(?:s|es)?\b", nombre_low) for p in PALABRAS_ALTO_OFF_75):
            return (True, f"Accesorio -{mejor_off}%", mejor_off) if mejor_off >= 75 else (False, "", 0)
        if precio < 15000:
            return False, "", 0
        if off_lista >= 55:
            return True, f"Outdoor -{off_lista}%", off_lista
        if baja_hist >= 30:
            return True, f"Bajó -{baja_hist}% vs historial", baja_hist
        return False, "", 0

    if rubro == "electro":
        if EXCLUIR_ELECTRO_RE.search(nombre_low) or precio < 15000:
            return False, "", 0
        if off_lista >= 50:
            return True, f"Electro -{off_lista}%", off_lista
        if baja_hist >= 30:
            return True, f"Bajó -{baja_hist}% vs historial", baja_hist
        return False, "", 0

    if rubro == "hardware":
        if EXCLUIR_HARDWARE_RE.search(nombre_low) or precio < 15000:
            return False, "", 0
        if off_lista >= 45:
            return True, f"Hardware -{off_lista}%", off_lista
        if baja_hist >= 25:
            return True, f"Bajó -{baja_hist}% vs historial", baja_hist
        return False, "", 0

    return False, "", 0


def construir_mensaje(prod, motivo, tienda_nombre, rubro, precio_anterior=None):
    precio_txt = formatear_precio_ar(prod["precio"])
    lista_txt = ""
    if prod["precio_lista"] > prod["precio"]:
        pct = round((1 - prod["precio"] / prod["precio_lista"]) * 100)
        lista_txt = f" (lista {formatear_precio_ar(prod['precio_lista'])}, -{pct}%)"

    talles = prod.get("talles") or []
    talles_txt = f"\nTalles: {', '.join(talles[:12])}" if (talles and rubro in ("deportes", "outdoor")) else ""

    hist_txt = ""
    if precio_anterior and precio_anterior > prod["precio"]:
        hist_txt = f"\n📉 Antes en historial: {formatear_precio_ar(precio_anterior)}"

    if rubro in ("deportes", "outdoor"):
        header = f"👟 <b>[{html.escape(motivo)}] {html.escape(tienda_nombre)}</b>"
    else:
        header = f"🔥 <b>{html.escape(motivo)} ({html.escape(tienda_nombre)})</b>"

    return (
        f"{header}\n"
        f"{html.escape(prod['nombre'])}\n"
        f"<b>{precio_txt}</b>{lista_txt}{talles_txt}{hist_txt}\n"
        f"{html.escape(prod['url'])}"
    )


def enviar_alerta(mensaje, foto=None, dry_run=False):
    if dry_run:
        print("\n" + "=" * 60)
        print("[DRY-RUN] Alerta simulada:")
        print(mensaje)
        print("=" * 60)
        return True
    if TIENE_CORE and hasattr(core, "enviar_telegram_seguro"):
        return core.enviar_telegram_seguro(mensaje, foto=foto)
    print(mensaje)
    return True


def main():
    parser = argparse.ArgumentParser(description="Scanner liviano APIs abiertas (Shopify / WooCommerce)")
    parser.add_argument("--dry-run", action="store_true", help="No envía Telegram ni guarda estado")
    parser.add_argument("--reset", action="store_true", help="Borra vistos e historial de APIs")
    args = parser.parse_args()

    if args.reset and not args.dry_run:
        for f in (ARCHIVO_VISTOS, ARCHIVO_HISTORIAL):
            if os.path.exists(f):
                os.remove(f)
        print("🧹 Estado de APIs reiniciado.")

    ahora = time.time()
    vistos_raw = cargar_json(ARCHIVO_VISTOS, {})
    vistos = {k: v for k, v in vistos_raw.items() if isinstance(v, dict) and v.get("exp", 0) > ahora}
    hist_raw = cargar_json(ARCHIVO_HISTORIAL, {})
    historial = {k: v for k, v in hist_raw.items() if isinstance(v, dict) and (ahora - v.get("ts", 0)) < TTL_HISTORIAL_SEG}

    inicio = time.time()
    total_prods = 0
    total_alertas = 0

    with requests.Session() as session:
        for tienda in TIENDAS_API:
            nombre = tienda["nombre"]
            tipo = tienda["tipo"]
            rubro = tienda["rubro"]
            if tipo == "shopify":
                prods = traer_shopify(session, tienda)
            else:
                prods = traer_woocommerce(session, tienda)

            total_prods += len(prods)
            candidatos = []

            for prod in prods:
                uid = prod["uid"]
                precio = prod["precio"]
                prev_h = historial.get(uid)
                precio_anterior = prev_h.get("ultimo") if isinstance(prev_h, dict) else None

                ok, motivo, mejor_off = evaluar_producto(prod, precio_anterior, rubro)
                if ok:
                    prev_v = vistos.get(uid)
                    en_cooldown = (
                        isinstance(prev_v, dict)
                        and prev_v.get("exp", 0) > ahora
                        and precio > prev_v.get("precio", 0) * 0.90
                    )
                    if not en_cooldown:
                        candidatos.append((mejor_off, precio, prod, motivo, precio_anterior))

                if not args.dry_run:
                    historial[uid] = {
                        "min": min(prev_h.get("min", precio), precio) if isinstance(prev_h, dict) else precio,
                        "ultimo": precio,
                        "ts": ahora,
                    }

            candidatos.sort(key=lambda x: (-x[0], x[1]))
            env_t = 0
            for mejor_off, precio, prod, motivo, precio_anterior in candidatos[:MAX_ALERTAS_POR_TIENDA]:
                msg = construir_mensaje(prod, motivo, nombre, rubro, precio_anterior=precio_anterior)
                try:
                    if enviar_alerta(msg, foto=prod.get("imagen"), dry_run=args.dry_run) is not False:
                        if not args.dry_run:
                            vistos[prod["uid"]] = {"exp": ahora + TTL_ALERTA_SEG, "precio": precio}
                        env_t += 1
                        total_alertas += 1
                        print(f"   📤 ENVIADA [{motivo}] ({nombre}): {prod['nombre'][:48]} | {formatear_precio_ar(precio)}")
                        time.sleep(0.5)
                except Exception as e:
                    print(f"   ⚠️ Error enviando {nombre}: {e}")

            print(f"· {nombre} [{tipo}/{rubro}]: {len(prods)} en stock | cand {len(candidatos)} | env {env_t}")

    if not args.dry_run:
        guardar_json_atomico(ARCHIVO_VISTOS, vistos)
        guardar_json_atomico(ARCHIVO_HISTORIAL, historial)

    print(f"\n✅ APIs finalizado en {round(time.time() - inicio, 1)}s. Productos: {total_prods} | Alertas: {total_alertas}")


if __name__ == "__main__":
    main()
