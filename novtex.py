import argparse
import html
import json
import os
import re
import sqlite3
import threading
import time
import urllib.robotparser
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta, timezone
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

try:
    from curl_cffi import requests as cffi_requests
except Exception:
    cffi_requests = None

# --- Conexión segura con tu core (tiendas.py) ---
try:
    import tiendas as core
    TIENE_CORE = True
except Exception as e:
    print(f"[WARN] No se pudo importar tiendas.py ({e}). Se usará salida por consola.")
    core = None
    TIENE_CORE = False

# --- Configuración ---
BASE_URL = "https://www.stockcenter.com.ar"
DB_PATH = os.environ.get("STOCKCENTER_DB", "stockcenter_v2.db")
PAUSA_SEGUNDOS = 1.0
TTL_ALERTA_HORAS = 48
MAX_PRODUCTOS_POR_CORRIDA = 200
MAX_ALERTAS_POR_TIENDA = 10
MAX_CATS_POR_CORRIDA = 10
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0.0.0 Safari/537.36"
)

CATEGORIAS = [
    "/ofertas?srule=product-discount&start=0&sz=120",
    "/calzado/zapatillas?srule=product-discount&start=0&sz=120",
    "/calzado/botines?srule=product-discount&start=0&sz=120",
    "/calzado/running?srule=product-discount&start=0&sz=120",
    "/calzado/training",
    "/calzado/basquet",
    "/hombre/calzado",
    "/mujer/calzado",
    "/hombre/indumentaria/remeras",
    "/hombre/indumentaria/buzos",
    "/hombre/indumentaria/camperas",
    "/hombre/indumentaria/pantalones",
    "/hombre/indumentaria/shorts",
    "/mujer/indumentaria/remeras",
    "/mujer/indumentaria/buzos",
    "/mujer/indumentaria/camperas",
    "/mujer/indumentaria/pantalones",
    "/mujer/indumentaria/shorts",
]

TIENDAS_NOVTEX = [
    {
        "nombre": "Stock Center",
        "base_url": BASE_URL,
        "dominio": "stockcenter.com.ar",
        "rubro": "deportes",
        "usar_cffi": False,
        "usar_sz": True,
        "categorias": CATEGORIAS,
    },
    {
        "nombre": "Dexter",
        "max_alertas": 12,
        "base_url": "https://www.dexter.com.ar",
        "dominio": "dexter.com.ar",
        "rubro": "deportes",
        "usar_cffi": False,
        "usar_sz": True,
        "categorias": [
            "/sale?cgid=sale&srule=product-discount&start=0&sz=120",
            "/calzado/zapatillas?srule=product-discount&start=0&sz=120",
            "/calzado/botines?srule=product-discount&start=0&sz=120",
            "/calzado/running?srule=product-discount&start=0&sz=120",
            "/hombre/calzado",
            "/mujer/calzado",
            "/hombre/indumentaria/remeras",
            "/hombre/indumentaria/buzos",
            "/hombre/indumentaria/camperas",
            "/hombre/indumentaria/shorts",
        ],
    },
    {
        "nombre": "Moov",
        "max_alertas": 12,
        "base_url": "https://www.moov.com.ar",
        "dominio": "moov.com.ar",
        "rubro": "deportes",
        "usar_cffi": False,
        "usar_sz": True,
        "categorias": [
            "/sale?cgid=sale&srule=product-discount&start=0&sz=120",
            "/calzado/zapatillas?srule=product-discount&start=0&sz=120",
            "/hombre/calzado",
            "/mujer/calzado",
            "/hombre/indumentaria/remeras",
            "/hombre/indumentaria/buzos",
            "/hombre/indumentaria/camperas",
            "/hombre/indumentaria/shorts",
            "/mujer/indumentaria/remeras",
            "/mujer/indumentaria/buzos",
            "/mujer/indumentaria/shorts",
        ],
    },
    {
        "nombre": "New Balance AR",
        "base_url": "https://www.newbalance.com.ar",
        "dominio": "newbalance.com.ar",
        "rubro": "deportes",
        "usar_cffi": False,
        "categorias": [
            "/hombre/zapatillas/",
            "/mujer/zapatillas/",
            "/hombre-1/",
            "/mujer-1/",
        ],
    },
    {
        "nombre": "Puma AR",
        "base_url": "https://ar.puma.com",
        "dominio": "puma.com",
        "rubro": "deportes",
        "usar_cffi": False,
        "usar_mobify": True,
        "categorias": [
            "/outlet?sort=price-low-to-high",
            "/outlet?page=2",
            "/outlet?page=3",
            "/outlet/ultimos-talles?sort=price-low-to-high",
            "/calzado/zapatillas/zapatillas-urbanas?page=1",
            "/calzado/zapatillas/zapatillas-urbanas?page=2",
            "/calzado/zapatillas/zapatillas-urbanas?page=3",
            "/calzado/zapatillas/zapatillas-urbanas?page=4",
            "/calzado/zapatillas?sort=price-low-to-high",
            "/calzado/zapatillas?page=2",
            "/calzado/zapatillas?page=3",
            "/calzado/botines?sort=price-low-to-high",
            "/colecciones/colaboraciones/puma-x-pokemon",
            "/promociones?sort=price-low-to-high",
        ],
    },
    {
        "nombre": "JBL AR",
        "base_url": "https://www.jbl.com.ar",
        "dominio": "jbl.com.ar",
        "rubro": "electro",
        "usar_cffi": False,
        "categorias": [
            "/ofertas/",
            "/auriculares/",
            "/parlantes/",
            "/barras-de-sonido/",
            "/gaming/",
        ],
    },
]

RUTAS_NO_PRODUCTO = (
    "/on/demandware",
    "preguntas-frecuentes",
    "terminos-y-condiciones",
    "politica-de-privacidad",
    "metodos-de-pago",
    "cambios-y-devoluciones",
    "contactanos",
    "guia-de-talles",
    "quienes-somos",
    "sucursales",
    "cuidado-de-los-productos",
    "programa-de-afiliados",
    "formulario-",
    "buy-authentic",
    "defensa-al-consumidor",
    "arrepentimiento",
)

# Reglas alineadas a tiendas_resto.py
MARCAS_TOP = (
    "nike", "adidas", "puma", "new balance", "under armour",
    "asics", "fila", "jordan", "vans", "salomon",
)
PALABRAS_EXCLUIDAS = (
    "kids", "kid", "niño", "niña", "niños", "niñas",
    "nino", "nina", "ninos", "ninas", "nene", "nena",
    "bebé", "bebe", "infantil", "infantiles", "toddler",
    "junior", "jr", "youth", "preescolar", "colegial",
    "ps", "td", "gs",
)
KIDS_RE = re.compile(
    r"(?<![a-z0-9])(?:" + "|".join(re.escape(p) for p in PALABRAS_EXCLUIDAS) + r")(?![a-z0-9])",
    re.IGNORECASE,
)
INDUMENTARIA_RE = re.compile(
    r"\b(?:"
    r"remera|remeras|camiseta|camisetas|chomba|chombas|buzo|buzos|hoodie|hoodies|"
    r"campera|camperas|chaleco|chalecos|pantalon|pantalón|pantalones|"
    r"jogging|jogger|joggers|short|shorts|bermuda|bermudas|calza|calzas|"
    r"legging|leggings|conjunto|conjuntos|sweater|musculosa|musculosas|camisa|camisas"
    r")\b",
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
ACCESORIOS_ELECTRO_RE = re.compile(
    r"\b(?:cable|funda|estuche|almohadilla|repuesto|adaptador|cargador|soporte|correa)\b",
    re.IGNORECASE,
)
TALLE_VALIDO_RE = re.compile(
    r"^(?:\d{2}(?:[.,]5)?|M\d+(?:[.,]5)?\s*/\s*W\d+(?:[.,]5)?|XS|S|M|L|XL|XXL|2XL|3XL)$",
    re.IGNORECASE,
)
PALABRAS_ALTO_OFF_75 = (
    "ojota", "sandalia", "chinela", "mochila", "bolso",
    "riñonera", "gorra", "media", "medias", "accesorio",
)
PALABRAS_BOTINES = ("botin", "botín", "botines")

session = requests.Session()
session.headers.update({
    "User-Agent": USER_AGENT,
    "Accept-Language": "es-AR,es;q=0.9,en;q=0.8",
})


class BloqueoHTTP(Exception):
    """Se dispara ante HTTP 403/429 para cortar limpiamente la tienda."""


def _tiene_marca(texto, marcas):
    return any(re.search(rf"\b{re.escape(m)}\b", texto) for m in marcas)


# --- Robots.txt ---
def cargar_robots(base_url=BASE_URL):
    rp = urllib.robotparser.RobotFileParser()
    rp.set_url(urljoin(base_url, "/robots.txt"))
    try:
        rp.read()
    except Exception as e:
        print(f"[WARN] No se pudo leer robots.txt de {base_url}: {e}")
    return rp


def permitido(rp, url):
    try:
        return rp.can_fetch("*", url)
    except Exception:
        return True


_db_lock = threading.Lock()


# --- Base de datos SQLite ---
def init_db():
    conn = sqlite3.connect(DB_PATH, timeout=30, check_same_thread=False)
    cur = conn.cursor()
    cur.execute("PRAGMA journal_mode=DELETE;")
    cur.execute("""
        CREATE TABLE IF NOT EXISTS productos (
            url TEXT PRIMARY KEY,
            nombre TEXT,
            marca TEXT,
            precio REAL,
            precio_lista REAL,
            ultima_actualizacion TEXT,
            ultima_alerta TEXT
        )
    """)
    conn.commit()
    return conn


def obtener_producto_db(conn, url):
    with _db_lock:
        cur = conn.cursor()
        cur.execute(
            "SELECT precio, precio_lista, ultima_alerta FROM productos WHERE url = ?",
            (url,)
        )
        return cur.fetchone()


def guardar_producto_db(conn, url, nombre, marca, precio, precio_lista, ultima_alerta=None):
    ahora = datetime.now(timezone.utc).isoformat()
    with _db_lock:
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO productos (url, nombre, marca, precio, precio_lista, ultima_actualizacion, ultima_alerta)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(url) DO UPDATE SET
                nombre = excluded.nombre,
                marca = excluded.marca,
                precio = excluded.precio,
                precio_lista = excluded.precio_lista,
                ultima_actualizacion = excluded.ultima_actualizacion,
                ultima_alerta = COALESCE(excluded.ultima_alerta, productos.ultima_alerta)
        """, (url, nombre, marca, precio, precio_lista, ahora, ultima_alerta))
        conn.commit()


def en_cooldown_alerta(ultima_alerta_str):
    if not ultima_alerta_str:
        return False
    try:
        ultima = datetime.fromisoformat(ultima_alerta_str)
        if ultima.tzinfo is None:
            ultima = ultima.replace(tzinfo=timezone.utc)
        return (datetime.now(timezone.utc) - ultima) < timedelta(hours=TTL_ALERTA_HORAS)
    except Exception:
        return False


# --- HTTP seguro ---
def fetch(url, usar_cffi=False, sess=None):
    time.sleep(PAUSA_SEGUNDOS)
    cliente = sess or session
    try:
        if usar_cffi and cffi_requests is not None:
            r = cffi_requests.get(
                url,
                headers=dict(cliente.headers),
                timeout=20,
                impersonate="chrome131",
            )
        else:
            r = cliente.get(url, timeout=20)
        if r.status_code in (403, 429):
            print(f"[BLOQUEO] HTTP {r.status_code} en {url}. Cortando ejecución de la tienda.")
            raise BloqueoHTTP(f"HTTP {r.status_code}")
        if r.status_code != 200:
            print(f"[SKIP] HTTP {r.status_code} en {url}")
            return None
        return r.text
    except BloqueoHTTP:
        raise
    except Exception as e:
        print(f"[ERROR] {url}: {e}")
        return None


# --- Parsers ---
def limpiar_precio(valor):
    if valor is None:
        return None
    if isinstance(valor, (int, float)):
        return float(valor)
    texto = str(valor).strip()
    texto = re.sub(r"[^\d.,]", "", texto)
    if not texto:
        return None
    # Formato AR: 129.999,00 -> 129999.00
    if "," in texto and "." in texto:
        if texto.rfind(",") > texto.rfind("."):
            texto = texto.replace(".", "").replace(",", ".")
        else:
            texto = texto.replace(",", "")
    elif "." in texto:
        partes = texto.split(".")
        if len(partes[-1]) == 3:
            texto = texto.replace(".", "")
    elif "," in texto:
        partes = texto.split(",")
        if len(partes[-1]) == 2:
            texto = texto.replace(",", ".")
        else:
            texto = texto.replace(",", "")
    try:
        return float(texto)
    except ValueError:
        return None


def extraer_links_categoria(html_doc, base_url=BASE_URL, dominio="stockcenter.com.ar"):
    soup = BeautifulSoup(html_doc, "html.parser")
    links = set()
    for a in soup.select("a[href]"):
        href = a["href"].split("?")[0].split("#")[0]
        href_low = href.lower()
        if not href_low.endswith(".html"):
            continue
        if any(pat in href_low for pat in RUTAS_NO_PRODUCTO):
            continue
        full = urljoin(base_url, href)
        netloc = urlparse(full).netloc.lower()
        if netloc.startswith("support."):
            continue
        if netloc.endswith(dominio):
            links.add(full)
    return list(links)


def extraer_datos_producto(html_doc, url):
    soup = BeautifulSoup(html_doc, "html.parser")
    nombre = None
    marca = ""
    precio = None
    precio_lista = None
    imagen = None
    talles = []
    categorias_meta = []
    tiene_attr_talle = False

    # 1. JSON-LD (más limpio y estable)
    for script in soup.select('script[type="application/ld+json"]'):
        try:
            data = json.loads(script.string or "{}")
            items = data if isinstance(data, list) else [data]
            for item in items:
                if isinstance(item, dict) and item.get("@type") == "Product":
                    nombre = item.get("name") or nombre
                    b = item.get("brand")
                    if isinstance(b, dict):
                        marca = b.get("name") or marca
                    elif isinstance(b, str):
                        marca = b
                    img = item.get("image")
                    if not imagen:
                        if isinstance(img, str) and img.startswith("http"):
                            imagen = img
                        elif isinstance(img, list) and img:
                            first = img[0]
                            if isinstance(first, str) and first.startswith("http"):
                                imagen = first
                            elif isinstance(first, dict) and str(first.get("url", "")).startswith("http"):
                                imagen = first.get("url")
                    offers = item.get("offers")
                    if isinstance(offers, dict):
                        precio = limpiar_precio(offers.get("price")) or precio
                    elif isinstance(offers, list) and offers:
                        precio = limpiar_precio(offers[0].get("price")) or precio
        except Exception:
            continue

    # 2. SFCC / Demandware productData (talles con stock, disponibilidad, precios y categoría)
    pd_input = soup.select_one('input#productData')
    if pd_input and pd_input.get("value"):
        try:
            product_data = json.loads(html.unescape(pd_input.get("value")))
        except Exception:
            product_data = None
        if isinstance(product_data, dict):
            if product_data.get("available") is False:
                return None
            # Excluir productos solo retiro por sucursal (sin envío a domicilio, ej. Munro OUTLET)
            if product_data.get("isOnlyAvailableForInStorePickup") is True:
                return None
            _low_msg = str((product_data.get("availability") or {}).get("lowStockMessageNewCC") or "").lower()
            if "solo retiro" in _low_msg:
                return None

            nombre = nombre or product_data.get("productName")
            if not marca and isinstance(product_data.get("brand"), str):
                marca = product_data.get("brand")

            p_block = product_data.get("price") or {}
            if isinstance(p_block, dict):
                sales = p_block.get("sales") or {}
                lst = p_block.get("list") or {}
                if isinstance(sales, dict):
                    p_sales = limpiar_precio(sales.get("value"))
                    if p_sales:
                        precio = p_sales
                if isinstance(lst, dict):
                    p_list = limpiar_precio(lst.get("value"))
                    if p_list:
                        precio_lista = p_list

            for va in product_data.get("variationAttributes") or []:
                if not isinstance(va, dict):
                    continue
                va_id = str(va.get("id") or "").strip().lower()
                if va_id in ("size", "talle"):
                    vals = va.get("values") or []
                    if vals:
                        tiene_attr_talle = True
                    for v in vals:
                        if isinstance(v, dict) and v.get("selectable") is True:
                            val_txt = str(v.get("displayValue") or v.get("value") or "").strip()
                            if val_txt and val_txt not in talles:
                                talles.append(val_txt)

            pinterest = product_data.get("pinterest") or {}
            if isinstance(pinterest, dict) and pinterest.get("category"):
                categorias_meta.append(str(pinterest.get("category")))

            gtm_raw = product_data.get("gtmData")
            gtm_obj = None
            if isinstance(gtm_raw, str):
                try:
                    gtm_obj = json.loads(gtm_raw)
                except Exception:
                    gtm_obj = None
            elif isinstance(gtm_raw, (dict, list)):
                gtm_obj = gtm_raw
            gtm_items = gtm_obj if isinstance(gtm_obj, list) else ([gtm_obj] if isinstance(gtm_obj, dict) else [])
            for gi in gtm_items:
                if not isinstance(gi, dict):
                    continue
                for k, v in gi.items():
                    if "category" in str(k).lower() and v:
                        categorias_meta.append(str(v))

    if tiene_attr_talle and not talles:
        return None

    # 3. Fallbacks HTML Demandware (cubre NB sin <h1>, JBL, Puma, etc.)
    if not nombre:
        h1 = soup.select_one("h1.product-name, h1, .product-name")
        if h1:
            nombre = h1.get_text(" ", strip=True)
    if not nombre:
        og_title = soup.select_one('meta[property="og:title"]')
        if og_title:
            nombre = (og_title.get("content") or "").strip()

    if not imagen:
        og_img = soup.select_one('meta[property="og:image"]')
        if og_img:
            content = (og_img.get("content") or "").strip()
            if content.startswith("http"):
                imagen = content

    if precio is None:
        sel_precio = soup.select_one(".sales .value, .price .sales, .unit_price, [itemprop='price']")
        if sel_precio:
            precio = limpiar_precio(sel_precio.get("content") or sel_precio.get_text(strip=True))

    if precio_lista is None:
        sel_lista = soup.select_one(".strike-through .value, .strike-through, .price .list .value, .price-list, del")
        if sel_lista:
            precio_lista = limpiar_precio(sel_lista.get("content") or sel_lista.get_text(strip=True))

    if not talles and not tiene_attr_talle:
        for li in soup.select("li.variation-attribute-size"):
            clases = li.get("class") or []
            if isinstance(clases, str):
                clases = clases.split()
            if "disabled" in clases:
                continue
            val_txt = str(li.get("data-attr-value") or "").strip()
            if not val_txt:
                span = li.select_one(".variationID")
                if span:
                    val_txt = span.get_text(strip=True)
            if val_txt and val_txt not in talles:
                talles.append(val_txt)

    if not talles and not tiene_attr_talle:
        for el in soup.select("[data-attr-value]"):
            clases = el.get("class") or []
            clases_txt = " ".join(clases).lower() if isinstance(clases, list) else str(clases).lower()
            if "disabled" in clases_txt or el.get("disabled") is not None:
                continue
            val_txt = str(el.get("data-attr-value") or "").strip()
            if not val_txt or not TALLE_VALIDO_RE.match(val_txt):
                continue
            if val_txt not in talles:
                talles.append(val_txt)

    for el in soup.select(".b-breadcrumb-item_link, .b-breadcrumb-last_item_link, .breadcrumb a"):
        bc_txt = el.get_text(" ", strip=True)
        if bc_txt:
            categorias_meta.append(bc_txt)

    if not nombre or not precio or precio <= 0:
        return None

    if not precio_lista or precio_lista < precio:
        precio_lista = precio

    categoria = " | ".join(dict.fromkeys(categorias_meta))

    return {
        "url": url,
        "nombre": nombre,
        "marca": (marca or "").strip(),
        "precio": precio,
        "precio_lista": precio_lista,
        "imagen": imagen,
        "talles": talles,
        "categoria": categoria,
    }


def _es_solo_talles_ninos(talles):
    nums = []
    for t in talles or []:
        m = re.match(r"^(\d{2})(?:[.,]\d)?$", str(t).strip())
        if m:
            nums.append(int(m.group(1)))
    return bool(nums) and max(nums) <= 34


# --- Evaluación de filtros ---
def evaluar_oferta(prod, precio_anterior, rubro="deportes"):
    nombre_low = prod["nombre"].lower()
    url_low = (prod.get("url") or "").lower()
    categoria_low = (prod.get("categoria") or "").lower()
    marca_low = prod["marca"].lower()
    precio = prod["precio"]
    lista = prod["precio_lista"]

    off_lista = round((1 - (precio / lista)) * 100) if lista > precio else 0
    baja_hist = round((1 - (precio / precio_anterior)) * 100) if (precio_anterior and precio_anterior > precio) else 0
    mejor_off = max(off_lista, baja_hist)

    # 1. Excluir kids / niños (salvo ganga > 80% OFF)
    es_kids = bool(
        KIDS_RE.search(nombre_low)
        or KIDS_RE.search(url_low)
        or KIDS_RE.search(categoria_low)
        or _es_solo_talles_ninos(prod.get("talles"))
    )
    if es_kids:
        if off_lista > 80:
            return True, f"Kids -{off_lista}%"
        return False, ""

    # Regla universal cross-rubro: monitores, TVs, celus, bicis, etc. se detectan en CUALQUIER tienda
    if TIENE_CORE and core is not None and not ACCESORIOS_ELECTRO_RE.search(nombre_low):
        tag_target = core.detectar_precio_target(prod["nombre"], precio, prod.get("categoria", ""))
        if tag_target:
            return True, f"TARGET: {tag_target}"
        core.registrar_casi_tope(prod.get("tienda", ""), prod["nombre"], precio, prod.get("categoria", ""))

    if rubro == "electro":
        if ACCESORIOS_ELECTRO_RE.search(nombre_low):
            return False, ""
        if precio < 25000:
            return False, ""
        if off_lista >= 65:
            return True, f"Electro -{off_lista}%"
        if baja_hist >= 40:
            return True, f"Bajó -{baja_hist}% vs historial"
        return False, ""

    if rubro == "indumentaria_lujo":
        if baja_hist >= 35:
            return True, f"Bajó -{baja_hist}% vs historial"
        if mejor_off >= 75:
            return True, f"Liquidación -{mejor_off}%"
        return False, ""

    # Rubro deportes / calzado (reglas Stock Center / Dexter / Moov / NB / Puma)
    # 2. Ojotas, mochilas, gorras y accesorios -> >= 75%
    if any(re.search(rf"\b{re.escape(p)}(?:s|es)?\b", nombre_low) for p in PALABRAS_ALTO_OFF_75):
        if mejor_off >= 75:
            return True, f"Accesorio/Ojota -{mejor_off}%"
        return False, ""

    # 3. Botines -> >65%
    if any(re.search(rf"\b{re.escape(p)}\b", nombre_low) for p in PALABRAS_BOTINES):
        if mejor_off >= 66:
            return True, f"Botines -{mejor_off}%"
        return False, ""

    # 4. Zapatillas reales -> topes de precio directo o liquidación fuerte (>=60% OFF)
    if ("zapatilla" in nombre_low or "zapatillas" in nombre_low) and not NO_ES_ZAPATILLA_RE.search(nombre_low):
        texto_marca = f"{marca_low} {nombre_low}"
        if _tiene_marca(texto_marca, ("nike",)):
            if precio < 65000:
                return True, "Zapatilla Nike < $65k"
            if off_lista >= 60:
                return True, f"Zapatilla Nike -{off_lista}%"
        elif _tiene_marca(texto_marca, MARCAS_TOP):
            if precio < 50000:
                return True, "Zapatilla Marca Top < $50k"
            if off_lista >= 60:
                return True, f"Zapatilla Marca Top -{off_lista}%"
        elif _tiene_marca(texto_marca, ("topper",)):
            if precio < 25000:
                return True, "Zapatilla Topper < $25k"
            if off_lista >= 65:
                return True, f"Zapatilla Topper -{off_lista}%"
        else:
            if precio < 30000:
                return True, "Zapatilla < $30k"
            if off_lista >= 60:
                return True, f"Zapatilla -{off_lista}%"

    # 4b. Indumentaria deportiva (top > 65% OFF, resto >= 70% OFF)
    if INDUMENTARIA_RE.search(nombre_low):
        texto_marca_ind = f"{marca_low} {nombre_low}"
        if _tiene_marca(texto_marca_ind, MARCAS_TOP) and mejor_off >= 66:
            return True, f"Indumentaria Top -{mejor_off}%"
        if mejor_off >= 70:
            return True, f"Indumentaria -{mejor_off}%"

    # 5. Caída real histórica >= 30%
    if baja_hist >= 30:
        return True, f"Bajó -{baja_hist}% vs historial"

    return False, ""


# --- Formato Telegram (compatible con core.formatear_para_x -> Listo para X único) ---
def formatear_precio_ar(valor):
    return f"${int(round(valor)):,}".replace(",", ".")


def construir_mensaje(prod, motivo, precio_anterior=None, tienda_nombre="Stock Center", rubro="deportes"):
    precio_txt = formatear_precio_ar(prod["precio"])
    lista_txt = ""
    if prod["precio_lista"] > prod["precio"]:
        pct = round((1 - prod["precio"] / prod["precio_lista"]) * 100)
        lista_txt = f" (lista {formatear_precio_ar(prod['precio_lista'])}, -{pct}%)"

    talles = prod.get("talles") or []
    talles_txt = f"\nTalles: {', '.join(talles[:12])}" if (talles and rubro != "electro") else ""

    hist_txt = ""
    if precio_anterior and precio_anterior > prod["precio"]:
        hist_txt = f"\n📉 Antes en historial: {formatear_precio_ar(precio_anterior)}"

    if rubro == "electro":
        header = f"🔥 <b>{html.escape(motivo)} ({html.escape(tienda_nombre)})</b>"
    else:
        header = f"👟 <b>[{html.escape(motivo)}] {html.escape(tienda_nombre)}</b>"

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
        if foto:
            print(f"[FOTO] {foto}")
        print("=" * 60 + "\n")
        return True
    if TIENE_CORE and hasattr(core, "enviar_telegram_seguro"):
        return core.enviar_telegram_seguro(mensaje, foto=foto)
    print("\n" + "=" * 60)
    print(mensaje)
    print("=" * 60 + "\n")
    return True


def _intercalar_round_robin(listas, limite):
    """Mezcla links de distintas categorías en orden round-robin sin duplicados hasta `limite`."""
    resultado = []
    vistos = set()
    max_len = max((len(lst) for lst in listas), default=0)
    for idx in range(max_len):
        for lst in listas:
            if idx < len(lst):
                u = lst[idx]
                if u not in vistos:
                    vistos.add(u)
                    resultado.append(u)
                    if len(resultado) >= limite:
                        return resultado
    return resultado


def _crear_sesion_tienda():
    s = requests.Session()
    s.headers.update({
        "User-Agent": USER_AGENT,
        "Accept-Language": "es-AR,es;q=0.9,en;q=0.8",
    })
    return s


def _extraer_productos_mobify(html_text, base_url, marca_default="Puma"):
    """Extrae productos reales (precio, lista, talles, imagen) desde <script id='mobify-data'> en SFCC PWA Kit (Puma AR)."""
    soup = BeautifulSoup(html_text, "html.parser")
    sc = soup.find("script", id="mobify-data")
    if not sc or not (sc.string or sc.get_text()):
        return []
    try:
        md = json.loads(sc.string or sc.get_text())
    except Exception:
        return []

    queries = (
        md.get("__PRELOADED_STATE__", {})
        .get("__reactQuery", {})
        .get("queries", [])
    )
    productos = []
    vistos_urls = set()
    for q in queries:
        qk = str(q.get("queryKey") or "")
        if "/product-search" not in qk:
            continue
        data = (q.get("state") or {}).get("data") or {}
        pages = data.get("pages") or []
        for pg in pages:
            for hit in (pg.get("hits") or []):
                if not isinstance(hit, dict):
                    continue
                if hit.get("orderable") is False:
                    continue
                nombre = str(hit.get("productName") or hit.get("name") or "").strip()
                if not nombre:
                    continue
                canon = str(hit.get("c_canonicalUrl") or "").strip()
                if not canon:
                    continue
                url = urljoin(base_url, canon)
                if url in vistos_urls:
                    continue
                try:
                    precio = float(hit.get("c_salePrice") or hit.get("price") or 0)
                    precio_lista = float(hit.get("c_listPrice") or hit.get("priceMax") or precio)
                except (TypeError, ValueError):
                    continue
                if precio <= 0:
                    continue
                if precio_lista < precio:
                    precio_lista = precio

                imagen = None
                for ig in (hit.get("imageGroups") or []):
                    imgs = (ig.get("images") or []) if isinstance(ig, dict) else []
                    if imgs and isinstance(imgs[0], dict) and imgs[0].get("link"):
                        imagen = str(imgs[0]["link"]).strip()
                        break

                talles = []
                for va in (hit.get("c_variationAttributes") or []):
                    if isinstance(va, dict) and va.get("id") == "size":
                        for val in (va.get("values") or []):
                            t_str = str((val or {}).get("name") or "").strip()
                            if t_str and TALLE_VALIDO_RE.match(t_str):
                                talles.append(t_str)
                        break

                cuotas_csi = 0
                inst = hit.get("c_installment")
                if isinstance(inst, dict):
                    try:
                        cuotas_csi = int(inst.get("installmentKey") or 0)
                    except (TypeError, ValueError):
                        cuotas_csi = 0

                vistos_urls.add(url)
                productos.append({
                    "url": url,
                    "nombre": nombre,
                    "marca": str(hit.get("brand") or marca_default).strip(),
                    "precio": precio,
                    "precio_lista": precio_lista,
                    "imagen": imagen,
                    "talles": talles,
                    "cuotas_csi": cuotas_csi,
                })
    return productos


def _score_candidato_novtex(prod, motivo):
    off = round((1 - (prod["precio"] / prod["precio_lista"])) * 100) if prod.get("precio_lista", 0) > prod["precio"] else 0
    m_low = str(motivo or "").lower()
    bonus = 0
    if "target:" in m_low:
        bonus += 40
    elif "zapatilla nike" in m_low:
        bonus += 25
    elif "zapatilla marca top" in m_low:
        bonus += 20
    elif "indumentaria top" in m_low or "botines" in m_low:
        bonus += 15
    elif "kids" in m_low:
        bonus += 10
    return off + bonus


def escanear_tienda(tienda, conn, dry_run=False):
    nombre = tienda["nombre"]
    base_url = tienda["base_url"]
    dominio = tienda["dominio"]
    rubro = tienda.get("rubro", "deportes")
    usar_cffi = bool(tienda.get("usar_cffi", False))
    usar_mobify = bool(tienda.get("usar_mobify", False))
    categorias = list(tienda["categorias"])

    print(f"[START] {nombre} [{rubro}] ({base_url})", flush=True)
    rp = cargar_robots(base_url)

    # Mantener fijas al frente las categorías ya ordenadas por mayor descuento (srule=product-discount)
    if categorias:
        fijas = [c for c in categorias if "srule=product-discount" in c]
        resto_cats = [c for c in categorias if "srule=product-discount" not in c]
        if resto_cats:
            turno = int(time.time() // (3 * 3600)) % len(resto_cats)
            resto_rot = resto_cats[turno:] + resto_cats[:turno]
        else:
            resto_rot = []
        cats_elegidas = (fijas + resto_rot)[:MAX_CATS_POR_CORRIDA]
    else:
        cats_elegidas = []

    urls_productos = []
    listas_por_cat = []
    candidatos = []
    revisados = 0
    alertas_enviadas = 0

    with _crear_sesion_tienda() as sess_tienda:
        usar_sz = bool(tienda.get("usar_sz", False))
        try:
            if usar_mobify:
                vistos_mob = set()
                for cat in cats_elegidas:
                    url_cat = urljoin(base_url, cat)
                    if not permitido(rp, url_cat):
                        print(f"[ROBOTS] Bloqueado por robots.txt: {url_cat}", flush=True)
                        continue
                    html_cat = fetch(url_cat, usar_cffi=usar_cffi, sess=sess_tienda)
                    if not html_cat:
                        continue
                    prods_mob = _extraer_productos_mobify(html_cat, base_url, marca_default=nombre.replace(" AR", ""))
                    print(f"[MOBIFY] {nombre} {cat}: {len(prods_mob)} productos", flush=True)
                    for prod in prods_mob:
                        if prod["url"] in vistos_mob:
                            continue
                        vistos_mob.add(prod["url"])
                        revisados += 1
                        prev = obtener_producto_db(conn, prod["url"])
                        precio_anterior = prev[0] if prev else None
                        ultima_alerta = prev[2] if prev else None
                        es_oferta, motivo = evaluar_oferta(prod, precio_anterior, rubro=rubro)
                        if es_oferta and not en_cooldown_alerta(ultima_alerta):
                            candidatos.append((_score_candidato_novtex(prod, motivo), -prod["precio"], prod, motivo, precio_anterior))
                        elif not dry_run:
                            guardar_producto_db(
                                conn,
                                prod["url"],
                                prod["nombre"],
                                prod["marca"],
                                prod["precio"],
                                prod["precio_lista"],
                                ultima_alerta=None,
                            )
                urls_productos = list(vistos_mob)
            else:
                for cat in cats_elegidas:
                    url_base_cat = urljoin(base_url, cat)
                    if not permitido(rp, url_base_cat):
                        print(f"[ROBOTS] Bloqueado por robots.txt: {url_base_cat}", flush=True)
                        continue
                    url_cat = url_base_cat
                    if usar_sz:
                        if "srule=" not in url_cat:
                            url_cat += f"{'&' if '?' in url_cat else '?'}srule=product-discount"
                        if "sz=" not in url_cat:
                            url_cat += f"{'&' if '?' in url_cat else '?'}sz=120"
                    html_cat = fetch(url_cat, usar_cffi=usar_cffi, sess=sess_tienda)
                    if not html_cat:
                        continue
                    encontrados = extraer_links_categoria(html_cat, base_url=base_url, dominio=dominio)
                    if encontrados:
                        listas_por_cat.append(encontrados)
                    print(f"[CAT] {nombre} {cat}: {len(encontrados)} links", flush=True)

                urls_productos = _intercalar_round_robin(listas_por_cat, MAX_PRODUCTOS_POR_CORRIDA)

                for url in urls_productos:
                    if not permitido(rp, url):
                        continue
                    html_prod = fetch(url, usar_cffi=usar_cffi, sess=sess_tienda)
                    if not html_prod:
                        continue
                    prod = extraer_datos_producto(html_prod, url)
                    if not prod:
                        continue
                    revisados += 1

                    prev = obtener_producto_db(conn, url)
                    precio_anterior = prev[0] if prev else None
                    ultima_alerta = prev[2] if prev else None

                    es_oferta, motivo = evaluar_oferta(prod, precio_anterior, rubro=rubro)
                    if es_oferta and not en_cooldown_alerta(ultima_alerta):
                        candidatos.append((_score_candidato_novtex(prod, motivo), -prod["precio"], prod, motivo, precio_anterior))
                    elif not dry_run:
                        guardar_producto_db(
                            conn,
                            prod["url"],
                            prod["nombre"],
                            prod["marca"],
                            prod["precio"],
                            prod["precio_lista"],
                            ultima_alerta=None,
                        )

            max_al_tienda = int(tienda.get("max_alertas") or MAX_ALERTAS_POR_TIENDA)
            # Ordenar de mejor a menor (score/%OFF + marca top, desempate más barato) y enviar hasta max_al_tienda
            candidatos.sort(key=lambda x: (x[0], x[1]), reverse=True)
            if core is not None and hasattr(core, "mezclar_top_por_tier"):
                candidatos = core.mezclar_top_por_tier(
                    candidatos,
                    max_al_tienda,
                    tier_fn=lambda x: int(x[0] // 10),
                )
            for _, _, prod, motivo, precio_anterior in candidatos:
                alerta_ts = None
                if alertas_enviadas < max_al_tienda:
                    msg = construir_mensaje(prod, motivo, precio_anterior, tienda_nombre=nombre, rubro=rubro)
                    ok = enviar_alerta(msg, foto=prod.get("imagen"), dry_run=dry_run)
                    if ok is not False:
                        alertas_enviadas += 1
                        if not dry_run:
                            alerta_ts = datetime.now(timezone.utc).isoformat()
                if not dry_run:
                    guardar_producto_db(
                        conn,
                        prod["url"],
                        prod["nombre"],
                        prod["marca"],
                        prod["precio"],
                        prod["precio_lista"],
                        ultima_alerta=alerta_ts,
                    )
        except BloqueoHTTP as e:
            print(f"[BLOQUEO] {nombre} cortado por {e}.", flush=True)

    print(f"[FIN] {nombre} | Revisados: {revisados} | Links: {len(urls_productos)} | Alertas enviadas: {alertas_enviadas}", flush=True)
    return revisados, alertas_enviadas


# --- Main ---
def main():
    global DB_PATH, MAX_PRODUCTOS_POR_CORRIDA
    parser = argparse.ArgumentParser(description="Scraper No-VTEX (SFCC / Demandware)")
    parser.add_argument("--dry-run", action="store_true", help="No envía Telegram ni escribe en SQLite")
    parser.add_argument("--reset", action="store_true", help="Borra la base SQLite antes de correr")
    parser.add_argument("--solo-rubro", default="", help="Filtrar rubro (ej: deportes, electro)")
    parser.add_argument("--solo-tienda", default="", help="Filtrar por nombre de tienda (separado por coma)")
    parser.add_argument("--max-productos", type=int, default=MAX_PRODUCTOS_POR_CORRIDA, help="Tope de productos por tienda")
    args = parser.parse_args()

    if args.max_productos > 0:
        MAX_PRODUCTOS_POR_CORRIDA = args.max_productos

    rubros_filtro = {r.strip().lower() for r in args.solo_rubro.split(",") if r.strip()}
    if rubros_filtro:
        if "electro" in rubros_filtro and "deportes" not in rubros_filtro:
            DB_PATH = os.environ.get("NOVTEX_ELECTRO_DB", "novtex_electro.db")
        tiendas_corrida = [t for t in TIENDAS_NOVTEX if t.get("rubro", "deportes").lower() in rubros_filtro]
    else:
        tiendas_corrida = list(TIENDAS_NOVTEX)

    if args.solo_tienda:
        filtro_t = {x.strip().lower() for x in args.solo_tienda.split(",") if x.strip()}
        tiendas_corrida = [t for t in tiendas_corrida if t["nombre"].lower() in filtro_t]

    if args.reset and not args.dry_run and os.path.exists(DB_PATH):
        os.remove(DB_PATH)
        print(f"[RESET] Base eliminada: {DB_PATH}", flush=True)

    conn = init_db()
    total_revisados = 0
    total_alertas = 0
    try:
        if len(tiendas_corrida) <= 1:
            for tienda in tiendas_corrida:
                rev, al = escanear_tienda(tienda, conn, dry_run=args.dry_run)
                total_revisados += rev
                total_alertas += al
        else:
            # 1 hilo por tienda (distintos dominios -> mantiene pausa respetuosa por dominio)
            with ThreadPoolExecutor(max_workers=len(tiendas_corrida)) as ex:
                futuros = {
                    ex.submit(escanear_tienda, tienda, conn, args.dry_run): tienda["nombre"]
                    for tienda in tiendas_corrida
                }
                for fut in as_completed(futuros):
                    t_nom = futuros[fut]
                    try:
                        rev, al = fut.result()
                        total_revisados += rev
                        total_alertas += al
                    except Exception as e:
                        print(f"[ERROR] Hilo {t_nom}: {e}", flush=True)
    finally:
        conn.close()

    print(f"[TOTAL] Revisados: {total_revisados} | Alertas enviadas: {total_alertas}", flush=True)


if __name__ == "__main__":
    main()
