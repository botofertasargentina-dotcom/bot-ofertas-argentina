import argparse
import html
import json
import os
import re
import time

import requests

try:
    from curl_cffi import requests as cffi_requests
except Exception:
    cffi_requests = None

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
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "es-AR,es;q=0.9,en;q=0.8",
}

TIENDAS_API = [
    # Shopify (products.json abierto)
    {"nombre": "Kappa AR", "url": "https://www.kappastore.com.ar", "tipo": "shopify", "rubro": "deportes"},
    {"nombre": "Salomon AR", "url": "https://www.salomonstore.com.ar", "tipo": "shopify", "rubro": "deportes"},
    {"nombre": "Skechers AR", "url": "https://www.skechers.com.ar", "tipo": "shopify", "rubro": "deportes", "max_alertas": 1, "solo_zapatillas": True},
    {"nombre": "Ansilta", "url": "https://www.ansilta.com", "tipo": "shopify", "rubro": "outdoor"},
    {"nombre": "Columbia AR", "url": "https://www.columbiasportswear.com.ar", "tipo": "shopify", "rubro": "outdoor"},
    {"nombre": "Logitech AR", "url": "https://www.logitechargentina.com.ar", "tipo": "shopify", "rubro": "electro", "max_alertas": 2, "estricto_inflado": True},
    {"nombre": "Stanley AR", "url": "https://www.stanley1913.ar", "tipo": "shopify", "rubro": "varios", "max_alertas": 6},
    {
        "nombre": "Kinderland",
        "url": "https://www.kinderland.com.ar",
        "tipo": "shopify",
        "rubro": "coleccionables",
        "collections": ["banpresto", "mcfarlane", "iron-studios", "funko", "bandai", "hasbro", "coleccionables"],
        "max_paginas_col": 2,
        "max_alertas": 10,
    },
    # WooCommerce (Store API abierta)
    {"nombre": "Cristóbal Colón", "url": "https://www.cristobalcolon.com", "tipo": "woocommerce", "rubro": "deportes"},
    {"nombre": "Xiaomi Store AR", "url": "https://xiaomistore.com.ar", "tipo": "woocommerce", "rubro": "electro", "per_page": 25, "max_paginas": 8},
    {"nombre": "Acuario Insumos", "url": "https://www.acuarioinsumos.com.ar", "tipo": "woocommerce", "rubro": "hardware"},
    {"nombre": "Funko AR", "url": "https://funko.com.ar", "tipo": "woocommerce", "rubro": "coleccionables", "per_page": 50, "max_paginas": 5, "max_alertas": 6},
    {"nombre": "Neumen", "url": "https://neumen.ar", "tipo": "woocommerce", "rubro": "varios", "per_page": 50, "max_paginas": 5, "max_alertas": 5},
    {"nombre": "Bazar Chef", "url": "https://www.bazarchef.com.ar", "tipo": "woocommerce", "rubro": "varios", "per_page": 50, "max_paginas": 5, "max_alertas": 6},
    # API JSON directa de catálogo (Hardware)
    {
        "nombre": "Compra Gamer",
        "url": "https://compragamer.com",
        "api_url": "https://static.compragamer.com/productos",
        "tipo": "compragamer",
        "rubro": "hardware",
        "max_alertas": 10,
    },
]

EXCLUIR_JUEGOS_MESA_RE = re.compile(
    r"\b(?:juego\s+de\s+mesa|monopoly|rompecabezas|puzzle|play[\s-]?doh|nerf|clue|"
    r"twister|jenga|operando|batalla\s+naval|scrabble|candy\s+land|bop\s+it|"
    r"rubiks?|cubo\s+m[aá]gico|"
    r"furby|my\s+little\s+pony|peppa\s+pig|baby\s+alive|slime|plastilina)\b",
    re.IGNORECASE,
)

MARCAS_TOP_DEPORTE = (
    "adidas", "nike", "puma", "under armour", "vans", "salomon",
)
MARCAS_RESTO_DEPORTE = (
    "asics", "reebok", "new balance", "fila", "converse",
    "mizuno", "saucony", "olympikus", "kappa", "le coq", "umbro",
    "diadora", "jordan", "skechers", "dc shoes", "lotto",
)
MARCAS_TOP = MARCAS_TOP_DEPORTE + MARCAS_RESTO_DEPORTE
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
EXCLUIR_CG_EXTRA_RE = re.compile(
    r"\b(?:pc\s+armada|combo\s+actualizaci[oó]n|service|instalaci[oó]n\s+de\s+armado|armado\s+de\s+pc|"
    r"filtro\s+pop|pop\s+filter|usb\s+hub|hub|brazo\s+articulado)\b",
    re.IGNORECASE,
)

RUIDO_DEDUP = {
    "negro", "negra", "blanco", "blanca", "azul", "gris", "rojo", "roja",
    "verde", "beige", "rosa", "hombre", "mujer", "unisex", "black", "white",
}


def _tiene_marca(texto, marcas):
    return any(re.search(rf"\b{re.escape(m)}\b", texto) for m in marcas)


def _clave_dedup_modelo(nombre):
    t = str(nombre or "").lower()
    tokens = [
        tok for tok in re.findall(r"[a-z0-9]+", t)
        if tok not in RUIDO_DEDUP
    ]
    return " ".join(tokens[:6])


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


def _normalizar_gpu_sufijos(texto):
    return re.sub(r"\b(\d{4})(ti|xt|xtx|super|gre)\b", r"\1 \2", str(texto or "").lower())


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
        "tipo_fuente": "shopify",
    }


def traer_shopify(session, tienda, max_paginas=6):
    base = tienda["url"].rstrip("/")
    collections = tienda.get("collections") or []
    productos = []
    vistos_uid = set()

    if collections:
        max_p_col = int(tienda.get("max_paginas_col", 2))
        for col in collections:
            for page in range(1, max_p_col + 1):
                try:
                    r = session.get(
                        f"{base}/collections/{col}/products.json",
                        headers=HEADERS,
                        params={"limit": 250, "page": page},
                        timeout=TIMEOUT_REQ,
                    )
                    if r.status_code != 200:
                        print(f"   ⚠️ {tienda['nombre']} Shopify [{col}] HTTP {r.status_code} (p{page})")
                        break
                    items = (r.json() or {}).get("products") or []
                except Exception as e:
                    print(f"   ⚠️ {tienda['nombre']} Shopify [{col}] error (p{page}): {e}")
                    break
                if not items:
                    break
                for p in items:
                    if not isinstance(p, dict):
                        continue
                    prod = parsear_producto_shopify(p, base)
                    if prod and prod["nombre"] and prod["uid"] not in vistos_uid:
                        vistos_uid.add(prod["uid"])
                        productos.append(prod)
                if len(items) < 250:
                    break
        return productos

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
            if prod and prod["nombre"] and prod["uid"] not in vistos_uid:
                vistos_uid.add(prod["uid"])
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
        "tipo_fuente": "woocommerce",
    }


_DOLAR_OFICIAL_CACHE = {"val": 0.0}


def _obtener_dolar_oficial(session):
    if _DOLAR_OFICIAL_CACHE["val"] > 0:
        return _DOLAR_OFICIAL_CACHE["val"]
    try:
        r = session.get("https://dolarapi.com/v1/dolares/oficial", timeout=8)
        if r.status_code == 200:
            v = float((r.json() or {}).get("venta") or 0)
            if v > 500:
                _DOLAR_OFICIAL_CACHE["val"] = v
                return v
    except Exception:
        pass
    return 0.0


def traer_woocommerce(session, tienda, max_paginas=7):
    base = tienda["url"].rstrip("/")
    per_page = int(tienda.get("per_page", 50))
    max_p = int(tienda.get("max_paginas", max_paginas))
    headers = dict(HEADERS, Referer=f"{base}/")
    cffi_sess = None
    usar_cffi = False
    productos = []

    for page in range(1, max_p + 1):
        url = f"{base}/wp-json/wc/store/v1/products"
        params = {"per_page": per_page, "page": page, "orderby": "price", "order": "asc"}
        if tienda.get("search"):
            params["search"] = str(tienda["search"])
        try:
            if usar_cffi and cffi_sess is not None:
                r = cffi_sess.get(url, headers=headers, params=params, timeout=TIMEOUT_REQ)
            else:
                r = session.get(url, headers=headers, params=params, timeout=TIMEOUT_REQ)
                if r.status_code == 403 and cffi_requests is not None:
                    cffi_sess = cffi_requests.Session(impersonate="chrome131")
                    try:
                        cffi_sess.get(f"{base}/", headers={"Accept-Language": "es-AR,es;q=0.9"}, timeout=TIMEOUT_REQ)
                    except Exception:
                        pass
                    r = cffi_sess.get(url, headers=headers, params=params, timeout=TIMEOUT_REQ)
                    if r.status_code == 200:
                        usar_cffi = True
                        print(f"   ℹ️ {tienda['nombre']} Woo usando curl_cffi (p{page})")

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
                if (tienda.get("moneda") or "").upper() == "USD" or (p.get("prices") or {}).get("currency_code") == "USD":
                    tc_usd = _obtener_dolar_oficial(session)
                    if tc_usd <= 0:
                        continue
                    prod["precio"] = round(prod["precio"] * tc_usd)
                    prod["precio_lista"] = round(prod["precio_lista"] * tc_usd)
                    prod["tienda"] = tienda["nombre"]
                productos.append(prod)
        if len(items) < per_page:
            break
    return productos


def parsear_producto_compragamer(p):
    if p.get("vendible") != 1:
        return None
    if (p.get("stock") or 0) <= 0:
        return None
    if p.get("visible_solo_en_combo") or p.get("visible_solo_en_ATPC"):
        return None
    precio = _parse_float(p.get("precioEspecial"))
    if precio <= 0:
        return None

    nombre = html.unescape(str(p.get("nombre") or "").strip())
    if not nombre:
        return None
    n_low = nombre.lower()
    if "service " in n_low or "instalacion de armado" in n_low or "instalación de armado" in n_low:
        return None

    pid = p.get("id_producto")
    slug = re.sub(r"[^A-Za-z0-9]+", "_", nombre).strip("_") or "producto"
    url = f"https://compragamer.com/producto/{slug}_{pid}"

    # Usar solo precioEspecialAnterior para evitar confundir el spread ~11% efectivo vs lista
    esp_ant = _parse_float(p.get("precioEspecialAnterior"))
    precio_lista = esp_ant if esp_ant > precio else precio

    imagen = None
    imgs = p.get("imagenes") or []
    if imgs and isinstance(imgs[0], dict) and imgs[0].get("nombre"):
        imagen = f"https://imagenes.compragamer.com/productos/compragamer_Imganen_general_{imgs[0]['nombre']}.jpg"

    return {
        "uid": f"CG_{pid}",
        "nombre": nombre,
        "marca": "",
        "precio": precio,
        "precio_lista": precio_lista,
        "url": url,
        "imagen": imagen,
        "talles": [],
        "categoria": "Hardware",
        "es_outlet": bool(p.get("es_outlet")),
        "tipo_fuente": "compragamer",
    }


def traer_compragamer(session, tienda):
    api_url = tienda.get("api_url", "https://static.compragamer.com/productos")
    try:
        r = session.get(api_url, headers=HEADERS, timeout=15)
        if r.status_code != 200:
            print(f"   ⚠️ {tienda['nombre']} API HTTP {r.status_code}")
            return []
        data = r.json()
        if not isinstance(data, list):
            return []
    except Exception as e:
        print(f"   ⚠️ {tienda['nombre']} API error: {e}")
        return []

    productos = []
    for p in data:
        if isinstance(p, dict):
            prod = parsear_producto_compragamer(p)
            if prod:
                productos.append(prod)
    return productos


def _es_monitor_accesorio_api(t):
    if core is not None and hasattr(core, "_es_monitor_accesorio"):
        return core._es_monitor_accesorio(t)
    return bool(re.search(
        r"\b(soporte|brazo|base|elevador|cable|adaptador|funda|protector|filtro|"
        r"fuente|bebes?|cardiaco|presion|parlante|estudio|audio|altavoz|studio|"
        r"switch|kvm|splitter|hub|dock(?:ing)?|selector|conmutador|extensor|"
        r"conversor|capturadora|matriz|divisor|repetidor|transmisor|receptor|"
        r"para\s+\d*\s*monitores?|\d+\s+monitores)\b",
        t,
    ))


def _match_target_compragamer(nombre_low, precio):
    t = _normalizar_gpu_sufijos(nombre_low)
    es_mon = bool(re.search(r"\bmonitor\b", t)) and not _es_monitor_accesorio_api(t)
    checks = [
        # Almacenamiento
        (lambda: "nvme" in t and "4tb" in t, 680_000, "NVMe 4TB <= $680k"),
        (lambda: "nvme" in t and "2tb" in t, 420_000, "NVMe 2TB <= $420k"),
        (lambda: "nvme" in t and "1tb" in t, 250_000, "NVMe 1TB <= $250k"),
        (lambda: "ssd" in t and ("120gb" in t or "128gb" in t) and "externo" not in t, 32_000, "SSD 120-128GB <= $32k"),
        (lambda: "ssd" in t and "1tb" in t and "nvme" not in t and "externo" not in t, 190_000, "SSD 1TB <= $190k"),
        # RAM
        (lambda: ("sodimm" in t or "so-dimm" in t or "so dimm" in t) and "ddr4" in t and "8gb" in t, 85_000, "SO-DIMM DDR4 8GB <= $85k"),
        (lambda: "ddr5" in t and "32gb" in t and "sodimm" not in t and "so-dimm" not in t, 650_000, "RAM DDR5 32GB <= $650k"),
        (lambda: "ddr4" in t and "32gb" in t and "sodimm" not in t and "so-dimm" not in t, 320_000, "RAM DDR4 32GB <= $320k"),
        (lambda: "ddr5" in t and "16gb" in t and "sodimm" not in t and "so-dimm" not in t and "2x8" not in t, 400_000, "RAM DDR5 16GB <= $400k"),
        (lambda: "ddr4" in t and "16gb" in t and "sodimm" not in t and "so-dimm" not in t, 200_000, "RAM DDR4 16GB <= $200k"),
        # Mothers
        (lambda: "mother" in t and "b550" in t, 120_000, "Mother B550 <= $120k"),
        (lambda: "mother" in t and "b650" in t, 129_999, "Mother B650 <= $130k"),
        (lambda: "mother" in t and "b760" in t, 141_999, "Mother B760 < $142k"),
        (lambda: "mother" in t and "x870" in t, 382_000, "Mother X870 <= $382k"),
        (lambda: "mother" in t and "b860" in t, 159_999, "Mother B860 <= $160k"),
        # CPUs
        (lambda: "ryzen 5" in t and ("5600g" in t or "5600gt" in t), 250_000, "Ryzen 5 5600G/GT <= $250k"),
        (lambda: "ryzen 5" in t and bool(re.search(r"\b5600x?\b", t)) and "5600g" not in t and "5600gt" not in t, 225_000, "Ryzen 5 5600/X <= $225k"),
        (lambda: "ryzen 5" in t and bool(re.search(r"\b7600x?\b", t)), 310_000, "Ryzen 5 7600 <= $310k"),
        (lambda: "ryzen 7" in t and "7800x3d" in t, 590_000, "Ryzen 7 7800X3D <= $590k"),
        (lambda: "ryzen 7" in t and "9800x3d" in t, 680_000, "Ryzen 7 9800X3D <= $680k"),
        (lambda: "ryzen 9" in t and "9950x" in t and "x3d" not in t, 850_000, "Ryzen 9 9950X <= $850k"),
        (lambda: "ryzen 9" in t and "9900x" in t, 620_000, "Ryzen 9 9900X <= $620k"),
        (lambda: "ryzen 9" in t and "7950x3d" in t, 850_000, "Ryzen 9 7950X3D <= $850k"),
        (lambda: "14400f" in t, 230_000, "i5-14400F <= $230k"),
        (lambda: "14600k" in t or "14600kf" in t, 390_000, "i5-14600K/KF <= $390k"),
        (lambda: "14900k" in t, 680_000, "i9-14900K <= $680k"),
        (lambda: "245k" in t or "245kf" in t, 349_999, "Ultra 5 245K/KF <= $350k"),
        (lambda: "265k" in t, 680_000, "Ultra 7 265K <= $680k"),
        # GPUs
        (lambda: "rx 7600" in t and "xt" not in t, 600_000, "RX 7600 <= $600k"),
        (lambda: "rx 9060" in t and bool(re.search(r"\bxt\b", t)) and "8gb" in t, 899_999, "RX 9060 XT 8GB < $900k"),
        (lambda: "rx 9060" in t and bool(re.search(r"\bxt\b", t)) and "8gb" not in t, 850_000, "RX 9060 XT <= $850k"),
        (lambda: "rx 9070" in t and bool(re.search(r"\bgre\b", t)), 1_199_999, "RX 9070 GRE < $1.2M"),
        (lambda: "rx 9070" in t and bool(re.search(r"\bxt\b", t)), 1_500_000, "RX 9070 XT <= $1.5M"),
        (lambda: "rtx 4060" in t and not re.search(r"\bti\b", t), 900_000, "RTX 4060 <= $900k"),
        (lambda: "rtx 5060" in t and not re.search(r"\bti\b", t), 900_000, "RTX 5060 <= $900k"),
        (lambda: "rtx 5060" in t and bool(re.search(r"\bti\b", t)) and "16gb" in t, 1_400_000, "RTX 5060 Ti 16GB <= $1.4M"),
        (lambda: "rtx 5060" in t and bool(re.search(r"\bti\b", t)) and "16gb" not in t, 1_000_000, "RTX 5060 Ti 8GB <= $1M"),
        (lambda: "rtx 5070" in t and bool(re.search(r"\bti\b", t)), 2_200_000, "RTX 5070 Ti <= $2.2M"),
        (lambda: "rtx 5080" in t, 2_900_000, "RTX 5080 <= $2.9M"),
        (lambda: "rtx 5090" in t, 4_200_000, "RTX 5090 <= $4.2M"),
        # Monitores (sin accesorios / switches KVM / parlantes de estudio; rechazar FHD en QHD/4K)
        (lambda: es_mon and ("oled" in t) and bool(re.search(r"\b(27|32)\b", t)), 950_000, 'Monitor OLED 27-32" <= $950k'),
        (lambda: es_mon and "ultrawide" in t and "34" in t and bool(re.search(r"\b(qhd|wqhd|1440p|3440|144\s*hz|165\s*hz|180\s*hz|240\s*hz)\b", t)), 480_000, 'Monitor Ultrawide 34" <= $480k'),
        (lambda: es_mon and (lambda m: bool(m and int(m.group(1)) > 310))(re.search(r"\b(\d{3})\s*hz\b", t)), 274_999, "Monitor >310Hz < $275k"),
        (lambda: es_mon and (lambda m: bool(m and 240 <= int(m.group(1)) <= 309))(re.search(r"\b(\d{3})\s*hz\b", t)), 204_999, "Monitor 240Hz-309Hz < $205k"),
        (lambda: es_mon and core._es_monitor_4k_real(t), 399_999, "Monitor 4K < $400k"),
        (lambda: es_mon and "27dq721" in t, 225_000, "Monitor KTC 27DQ721 <= $225k"),
        (lambda: es_mon and core._es_monitor_qhd_real(t) and "27dq721" not in t, 259_999, "Monitor QHD/2K < $260k"),
        (lambda: es_mon and (lambda m: bool(m and 180 <= int(m.group(1)) <= 239))(re.search(r"\b(\d{3})\s*hz\b", t)), 174_999, "Monitor 180Hz-239Hz < $175k"),
        (lambda: es_mon and (lambda p: p is not None and p <= 20.5)(core._pulgadas_monitor(t)) and precio >= 20_000, 54_999, 'Monitor <=20" < $55k'),
        (lambda: es_mon and (lambda p: p is not None and 20.5 < p <= 22.5)(core._pulgadas_monitor(t)) and precio >= 25_000, 69_999, 'Monitor 21"-22" < $70k'),
        (lambda: es_mon and (lambda p: p is not None and 22.5 < p <= 24.5)(core._pulgadas_monitor(t)) and precio >= 25_000, 84_999, 'Monitor 24" < $85k'),
        # Fuentes / Cooling / Gabinete
        (lambda: "fuente" in t and ("80 plus" in t or "80+" in t) and "gold" in t, 90_000, "Fuente 80+ Gold <= $90k"),
        (lambda: "fuente" in t and "full modular" in t and "semi" not in t and "gabinete" not in t, 100_000, "Fuente Full Modular <= $100k"),
        (lambda: "fuente" in t and ("80 plus" in t or "80+" in t) and "silver" in t, 62_000, "Fuente 80+ Silver <= $62k"),
        (lambda: "fuente" in t and ("80 plus" in t or "80+" in t) and "bronze" in t, 59_000, "Fuente 80+ Bronze <= $59k"),
        (lambda: "fuente" in t and ("80 plus" in t or "80+" in t) and "white" in t, 49_999, "Fuente 80+ White < $50k"),
        (lambda: any(w in t for w in ("watercool", "water cool", "refrigeracion liquida", "refrigeración líquida", "liquid")), 70_000, "Watercooler <= $70k"),
        (lambda: "gabinete" in t and "mesh" in t, 39_999, "Gabinete Mesh <= $40k"),
        # Periféricos / Redes
        (lambda: "teclado" in t and any(w in t for w in ("magnetico", "magnético", "hall effect", "magnetic")) or ("teclado" in t and bool(re.search(r"\bhe\d*\b", t))), 45_000, "Teclado Hall Effect <= $45k"),
        (lambda: "teclado" in t and any(w in t for w in ("mecanico", "mecánico", "mechanical")) and not any(w in t for w in ("magnetico", "magnético", "hall")), 26_000, "Teclado mecánico <= $26k"),
        (lambda: "mouse" in t and "3955" in t, 89_999, "Mouse PAW3955 <= $90k"),
        (lambda: "mouse" in t and "3950" in t, 69_999, "Mouse PAW3950 <= $70k"),
        (lambda: "mouse" in t and "3395se" in t, 35_000, "Mouse PAW3395SE <= $35k"),
        (lambda: "mouse" in t and "3395" in t and "3395se" not in t, 50_000, "Mouse PAW3395 <= $50k"),
        (lambda: "router" in t and "ax3000" in t, 55_000, "Router AX3000 <= $55k"),
        (lambda: "router" in t and ("ax1500" in t or "ax1800" in t), 38_000, "Router AX1500/1800 <= $38k"),
    ]
    for pred, tope, label in checks:
        try:
            if pred() and precio <= tope:
                # Score alto para que los targets buenos queden arriba
                pct_margen = max(1, round((1 - precio / tope) * 100)) if tope > 0 else 1
                return True, label, pct_margen + 30
        except Exception:
            continue
    return False, "", 0


CATEGORIAS_CON_TOPE_ESTRICTO_API_RE = re.compile(
    r"\b(aire\s+acondicionado|split|lavarropas|lavasecarropas|heladera|frigobar|freezer|"
    r"smart\s*tv|televisor|\btv\b|monitor|notebook|laptop|macbook|celular|smartphone|bicicleta)\b",
    re.IGNORECASE,
)


def evaluar_producto(prod, precio_anterior, rubro, solo_zapatillas=False, estricto_inflado=False):
    nombre_low = prod["nombre"].lower()
    url_low = (prod.get("url") or "").lower()
    cat_low = (prod.get("categoria") or "").lower()
    marca_low = (prod.get("marca") or "").lower()
    precio = prod["precio"]
    lista = prod["precio_lista"]

    if prod.get("tipo_fuente") == "compragamer":
        if prod.get("es_outlet") or "outlet" in nombre_low:
            return False, "", 0
        if EXCLUIR_HARDWARE_RE.search(nombre_low) or EXCLUIR_CG_EXTRA_RE.search(nombre_low):
            return False, "", 0
        if re.search(r"\b(?:celeron|pentium)\b", nombre_low) and "notebook" not in nombre_low:
            return False, "", 0
        off_lista = round((1 - (precio / lista)) * 100) if lista > precio else 0
        baja_hist = round((1 - (precio / precio_anterior)) * 100) if (precio_anterior and precio_anterior > precio) else 0

        ok_t, label_t, score_t = _match_target_compragamer(nombre_low, precio)
        if ok_t:
            return True, label_t, score_t
        if precio >= 25000 and off_lista >= 45:
            return True, f"Bajó -{off_lista}% vs anterior", off_lista
        if precio >= 25000 and baja_hist >= 35:
            return True, f"Bajó -{baja_hist}% vs historial", baja_hist
        return False, "", 0

    off_lista = round((1 - (precio / lista)) * 100) if lista > precio else 0
    baja_hist = round((1 - (precio / precio_anterior)) * 100) if (precio_anterior and precio_anterior > precio) else 0
    mejor_off = max(off_lista, baja_hist)

    if rubro == "coleccionables":
        if EXCLUIR_JUEGOS_MESA_RE.search(nombre_low):
            return False, "", 0
        if precio < 2_000:
            return False, "", 0
        texto_col = nombre_low
        if (
            marca_low
            and marca_low not in nombre_low
            and TIENE_CORE
            and hasattr(core, "MARCAS_COLECCIONABLES_PREMIUM_RE")
            and core.MARCAS_COLECCIONABLES_PREMIUM_RE.search(marca_low)
        ):
            texto_col = f"{marca_low} {nombre_low}"
        if TIENE_CORE and hasattr(core, "EXCLUIR_COLECCIONABLE_RE") and core.EXCLUIR_COLECCIONABLE_RE.search(texto_col):
            return False, "", 0
        tag_target = (
            core.detectar_coleccionable_target(texto_col, precio)
            if (TIENE_CORE and hasattr(core, "detectar_coleccionable_target"))
            else None
        )
        if tag_target:
            return True, tag_target, 100 + mejor_off
        if TIENE_CORE and hasattr(core, "coleccionable_supera_tope_linea") and core.coleccionable_supera_tope_linea(texto_col, precio):
            return False, "", 0
        es_premium = bool(
            TIENE_CORE
            and hasattr(core, "MARCAS_COLECCIONABLES_PREMIUM_RE")
            and core.MARCAS_COLECCIONABLES_PREMIUM_RE.search(texto_col)
        )
        desc_min_col = 60 if "banpresto" in texto_col else 65
        if es_premium and off_lista >= desc_min_col:
            return True, f"Coleccionable -{off_lista}%", (100 + off_lista) if off_lista >= 70 else off_lista
        if es_premium and baja_hist >= 30:
            return True, f"Bajó -{baja_hist}% vs historial", baja_hist
        return False, "", 0

    if (
        KIDS_RE.search(nombre_low)
        or KIDS_RE.search(url_low)
        or KIDS_RE.search(cat_low)
        or _es_solo_talles_ninos(prod.get("talles"))
    ):
        if off_lista > 80:
            return True, f"Kids -{off_lista}%", off_lista + 5
        return False, "", 0

    es_zapa_real = (
        ("zapatilla" in nombre_low or "zapatillas" in nombre_low or "sneaker" in nombre_low)
        and not NO_ES_ZAPATILLA_RE.search(nombre_low)
    )
    if solo_zapatillas and not es_zapa_real:
        return False, "", 0

    es_acc_electro_grande = bool(re.search(
        r"\b(?:carrito|soporte|base\s+(?:extensible|con\s+ruedas|para|m[oó]vil|ajustable)|"
        r"ruedas?|tapa|manguera|estante|para\s+(?:heladera|lavarropas|freezer|aire|tv|televisor|monitor|notebook|celular))\b",
        nombre_low,
    ))

    # Regla universal cross-rubro: monitores, TVs, celus, bicis, etc. en CUALQUIER tienda
    if not solo_zapatillas and not EXCLUIR_ELECTRO_RE.search(nombre_low) and not es_acc_electro_grande and TIENE_CORE and core is not None:
        tag_target = core.detectar_precio_target(prod["nombre"], precio, prod.get("categoria", ""))
        if tag_target:
            return True, f"TARGET: {tag_target}", 120 + mejor_off
        core.registrar_casi_tope(prod.get("tienda", ""), prod["nombre"], precio, prod.get("categoria", ""))

    # Colchones / sommiers: SOLO por parámetros objetivo, nunca por % inflado
    if re.search(r"\b(colch[oó]n(?:es)?|sommier|cama\s+con\s+carro)\b", nombre_low):
        return False, "", 0

    if rubro == "varios":
        return False, "", 0

    if rubro == "deportes":
        if any(re.search(rf"\b{re.escape(p)}(?:s|es)?\b", nombre_low) for p in PALABRAS_ALTO_OFF_75):
            return (True, f"Accesorio/Ojota -{mejor_off}%", mejor_off) if mejor_off >= 75 else (False, "", 0)
        if any(re.search(rf"\b{re.escape(p)}\b", nombre_low) for p in PALABRAS_BOTINES):
            return (True, f"Botines -{mejor_off}%", mejor_off) if mejor_off >= 66 else (False, "", 0)
        texto_marca = f"{marca_low} {nombre_low}"
        es_nike = _tiene_marca(texto_marca, ("nike",))
        es_top = _tiene_marca(texto_marca, MARCAS_TOP_DEPORTE)
        es_resto = _tiene_marca(texto_marca, MARCAS_RESTO_DEPORTE)
        es_topper = _tiene_marca(texto_marca, ("topper",))
        if es_zapa_real:
            if es_nike and (precio < 65_000 or off_lista >= 60):
                return True, ("Zapatilla Nike < $65k" if precio < 65_000 else f"Zapatilla Nike -{off_lista}%"), max(mejor_off, 65 if precio < 65_000 else 0)
            if es_top and (precio < 50_000 or (off_lista >= 60 and (precio <= 100_000 or off_lista >= 70))):
                return True, ("Zapatilla Top < $50k" if precio < 50_000 else f"Zapatilla Top -{off_lista}%"), max(mejor_off, 62 if precio < 50_000 else 0)
            if es_resto and precio <= 100_000 and (precio < 30_000 or off_lista >= 60):
                return True, ("Zapatilla < $30k" if precio < 30_000 else f"Zapatilla -{off_lista}%"), max(mejor_off, 60 if precio < 30_000 else 0)
            if es_topper and (precio < 25_000 or off_lista >= 65):
                return True, ("Zapatilla Topper < $25k" if precio < 25_000 else f"Zapatilla Topper -{off_lista}%"), mejor_off
            if not (es_nike or es_top or es_resto or es_topper) and off_lista >= 75:
                return True, f"Zapatilla -{off_lista}%", off_lista
            if baja_hist >= 35:
                return True, f"Bajó -{baja_hist}% vs historial", baja_hist
            return False, "", 0
        # Indumentaria y resto de deportes
        if es_top and off_lista >= 60:
            return True, f"Deportes Top -{off_lista}%", off_lista
        if off_lista >= 70:
            return True, f"Deportes -{off_lista}%", off_lista
        if baja_hist >= 35:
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
        if not es_acc_electro_grande and TIENE_CORE and core is not None:
            try:
                if core.es_relacion_calidad_precio_absurda(prod["nombre"], precio):
                    return False, "", 0
            except Exception:
                pass
        if CATEGORIAS_CON_TOPE_ESTRICTO_API_RE.search(nombre_low):
            return False, "", 0
        if estricto_inflado:
            desc_req = 75 if "combo" in nombre_low else 72
            hist_req = 35
        else:
            desc_req = 50
            hist_req = 30
        if off_lista >= desc_req:
            return True, f"Electro -{off_lista}%", off_lista
        if baja_hist >= hist_req:
            return True, f"Bajó -{baja_hist}% vs historial", baja_hist
        return False, "", 0

    if rubro == "hardware":
        if EXCLUIR_HARDWARE_RE.search(nombre_low) or precio < 15000:
            return False, "", 0
        if not es_acc_electro_grande and TIENE_CORE and core is not None:
            try:
                if core.es_relacion_calidad_precio_absurda(prod["nombre"], precio):
                    return False, "", 0
            except Exception:
                pass
        if CATEGORIAS_CON_TOPE_ESTRICTO_API_RE.search(nombre_low):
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
    elif rubro == "coleccionables":
        header = f"🧸 <b>[{html.escape(motivo)}] {html.escape(tienda_nombre)}</b>"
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
    parser = argparse.ArgumentParser(description="Scanner liviano APIs abiertas (Shopify / WooCommerce / Compra Gamer)")
    parser.add_argument("--dry-run", action="store_true", help="No envía Telegram ni guarda estado")
    parser.add_argument("--reset", action="store_true", help="Borra vistos e historial de APIs")
    parser.add_argument("--solo-rubro", default="", help="Filtrar rubros separados por coma (ej: electro, hardware, deportes,outdoor)")
    args = parser.parse_args()

    rubros_filtro = {r.strip().lower() for r in args.solo_rubro.split(",") if r.strip()}
    if rubros_filtro:
        sufijo = "deportes" if ("deportes" in rubros_filtro) else sorted(rubros_filtro)[0]
        archivo_vistos = f"vistos_apis_{sufijo}.json"
        archivo_historial = f"historial_apis_{sufijo}.json"
        tiendas_corrida = [t for t in TIENDAS_API if t["rubro"].lower() in rubros_filtro]
    else:
        archivo_vistos = ARCHIVO_VISTOS
        archivo_historial = ARCHIVO_HISTORIAL
        tiendas_corrida = list(TIENDAS_API)

    if args.reset and not args.dry_run:
        for f in (archivo_vistos, archivo_historial):
            if os.path.exists(f):
                os.remove(f)
        print(f"🧹 Estado de APIs reiniciado ({archivo_vistos}).")

    ahora = time.time()
    vistos_raw = cargar_json(archivo_vistos, {})
    vistos = {k: v for k, v in vistos_raw.items() if isinstance(v, dict) and v.get("exp", 0) > ahora}
    hist_raw = cargar_json(archivo_historial, {})
    historial = {k: v for k, v in hist_raw.items() if isinstance(v, dict) and (ahora - v.get("ts", 0)) < TTL_HISTORIAL_SEG}

    inicio = time.time()
    total_prods = 0
    total_alertas = 0

    with requests.Session() as session:
        for tienda in tiendas_corrida:
            nombre = tienda["nombre"]
            tipo = tienda["tipo"]
            rubro = tienda["rubro"]
            limite_tienda = int(tienda.get("max_alertas", MAX_ALERTAS_POR_TIENDA))

            if tipo == "shopify":
                prods = traer_shopify(session, tienda)
            elif tipo == "compragamer":
                prods = traer_compragamer(session, tienda)
            else:
                prods = traer_woocommerce(session, tienda)

            total_prods += len(prods)
            candidatos = []
            casi_topes_cg = []

            for prod in prods:
                prod.setdefault("tienda", nombre)
                uid = prod["uid"]
                precio = prod["precio"]
                prev_h = historial.get(uid)
                precio_anterior = prev_h.get("ultimo") if isinstance(prev_h, dict) else None

                ok, motivo, mejor_off = evaluar_producto(
                    prod,
                    precio_anterior,
                    rubro,
                    solo_zapatillas=bool(tienda.get("solo_zapatillas")),
                    estricto_inflado=bool(tienda.get("estricto_inflado")),
                )
                if ok:
                    prev_v = vistos.get(uid)
                    en_cooldown = (
                        isinstance(prev_v, dict)
                        and prev_v.get("exp", 0) > ahora
                        and precio > prev_v.get("precio", 0) * 0.90
                    )
                    if not en_cooldown:
                        candidatos.append((mejor_off, precio, prod, motivo, precio_anterior))
                elif tipo == "compragamer":
                    n_low = prod["nombre"].lower()
                    if not (EXCLUIR_HARDWARE_RE.search(n_low) or EXCLUIR_CG_EXTRA_RE.search(n_low)):
                        ok_now, _, _ = _match_target_compragamer(n_low, precio)
                        if not ok_now:
                            ok_near, label_near, _ = _match_target_compragamer(n_low, precio / 1.03)
                            if ok_near:
                                # Estimar margen sobre tope usando búsqueda binaria simple o ratio fijo
                                # Mostramos el precio actual y la etiqueta del target que rozó
                                ratio_sort = precio
                                casi_topes_cg.append((label_near, ratio_sort, prod["nombre"], precio))

                if not args.dry_run:
                    historial[uid] = {
                        "min": min(prev_h.get("min", precio), precio) if isinstance(prev_h, dict) else precio,
                        "ultimo": precio,
                        "ts": ahora,
                    }

            if casi_topes_cg:
                # Ordenar por menor diferencia relativa usando el precio más cercano al tope (1.00 -> 1.03)
                def _pct_sobre_tope(item_ct):
                    n_l = item_ct[2].lower()
                    pr = item_ct[3]
                    lo, hi = 1.0, 1.031
                    for _ in range(10):
                        mid = (lo + hi) / 2
                        if _match_target_compragamer(n_l, pr / mid)[0]:
                            hi = mid
                        else:
                            lo = mid
                    return hi - 1.0

                casi_topes_cg.sort(key=lambda x: (_pct_sobre_tope(x), x[3]))
                for label_near, _, nom_cg, pr_cg in casi_topes_cg[:8]:
                    print(f"   👀 CASI-TOPE CG (<= +3%): {nom_cg[:52]} | {formatear_precio_ar(pr_cg)} ({label_near})")

            candidatos.sort(key=lambda x: (-x[0], x[1]))
            if core is not None and hasattr(core, "mezclar_top_por_tier"):
                candidatos = core.mezclar_top_por_tier(
                    candidatos,
                    limite_tienda,
                    tier_fn=lambda x: int(x[0] // 10),
                )
            modelos_enviados = set()
            titulos_enviados = set()
            mouses_env = 0
            mics_env = 0
            env_t = 0
            for mejor_off, precio, prod, motivo, precio_anterior in candidatos:
                if env_t >= limite_tienda:
                    break
                clave_mod = _clave_dedup_modelo(prod["nombre"])
                clave_tit = re.sub(r"[^a-z0-9]+", " ", prod["nombre"].lower()).strip()
                if clave_mod in modelos_enviados or clave_tit in titulos_enviados:
                    continue
                if tipo == "compragamer":
                    n_low = prod["nombre"].lower()
                    es_mouse = bool(re.search(r"\bmouse\b", n_low) and "mousepad" not in n_low)
                    es_mic = bool(re.search(r"\bmicr[oó]fono\b", n_low))
                    if es_mouse and mouses_env >= 2:
                        continue
                    if es_mic and mics_env >= 1:
                        continue
                msg = construir_mensaje(prod, motivo, nombre, rubro, precio_anterior=precio_anterior)
                try:
                    if enviar_alerta(msg, foto=prod.get("imagen"), dry_run=args.dry_run) is not False:
                        if not args.dry_run:
                            vistos[prod["uid"]] = {"exp": ahora + TTL_ALERTA_SEG, "precio": precio}
                        modelos_enviados.add(clave_mod)
                        titulos_enviados.add(clave_tit)
                        if tipo == "compragamer":
                            n_low = prod["nombre"].lower()
                            if re.search(r"\bmouse\b", n_low) and "mousepad" not in n_low:
                                mouses_env += 1
                            if re.search(r"\bmicr[oó]fono\b", n_low):
                                mics_env += 1
                        env_t += 1
                        total_alertas += 1
                        print(f"   📤 ENVIADA [{motivo}] ({nombre}): {prod['nombre'][:48]} | {formatear_precio_ar(precio)}")
                        time.sleep(0.5)
                except Exception as e:
                    print(f"   ⚠️ Error enviando {nombre}: {e}")

            print(f"· {nombre} [{tipo}/{rubro}]: {len(prods)} en stock | cand {len(candidatos)} | env {env_t}/{limite_tienda}")

    if TIENE_CORE and core is not None:
        core.imprimir_casi_topes_vtex()

    if not args.dry_run:
        guardar_json_atomico(archivo_vistos, vistos)
        guardar_json_atomico(archivo_historial, historial)

    print(f"\n✅ APIs finalizado en {round(time.time() - inicio, 1)}s. Productos: {total_prods} | Alertas: {total_alertas}")


if __name__ == "__main__":
    main()
