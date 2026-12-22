import argparse
import csv
import html
import json
import os
import re
import threading
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from bot import enviar_telegram

# ==============================================================================
# CONFIGURACIÓN PRINCIPAL - VTEX PRO v4.4 (ANTI-CLICKBAIT / REGLAS DE VALOR)
# ==============================================================================
DESCUENTO_MINIMO = 35              # Mínimo % sobre ListPrice (modo oferta normal)
DESCUENTO_MAXIMO = 92              # Hasta 92% para errores reales de carga
PRECIO_MINIMO_ARS = 2000           # Piso mínimo en ARS
PRECIO_LISTA_MAXIMO = 40_000_000   # Ignora ListPrice absurdos

FILTRAR_POR_RUBRO = False

# Modo caída fuerte / error de precio
DETECTAR_BUGS_PRECIO = True
CAIDA_HISTORIAL_BUG = 0.62         # Alerta si cayó >=38% vs último precio visto en esta tienda
FACTOR_BUG_COMPETENCIA = 0.65      # Alerta si está >=35% abajo del MENOR precio afuera

# Límites y alcance
MAX_ALERTAS_POR_TIENDA = 6         # Top N mejores por tienda
UMBRAL_SALIDA_DIRECTA = 45         # % abajo del menor precio afuera -> sale directo

PAGINAS_GLOBALES = 8               # 8 x 50 = 400 productos por orden global
ORDENES_GLOBALES = (
    "OrderByBestDiscountDESC",
    "OrderByTopSaleDESC",
    "OrderByReleaseDateDESC",
)
MAX_SUBCATEGORIAS_POR_TIENDA = 24
PRODUCTOS_POR_CATEGORIA = 50

# --- VERIFICACIÓN REAL CONTRA EL MENOR PRECIO DEL MERCADO ---
VERIFICAR_COMPETENCIA_VTEX = True
VERIFICAR_MERCADOLIBRE_PUBLICO = True
EXIGIR_COMPARABLE = True
MIN_GRUPOS_COMPARABLES = 3         # Exige 3+ grupos económicos distintos del mismo rubro
FACTOR_COMPETENCIA = 0.80          # Al menos 20% MÁS BARATO que el MENOR precio afuera

# --- VÁLVULA DE ESCAPE POR DESCUENTO REAL ---
ESCAPE_DESCUENTO_REAL_PCT = 40     # Si está >=40% abajo del mínimo afuera, nunca se bloquea por tope

# --- CONCURRENCIA Y TIMINGS ---
MAX_WORKERS_TIENDAS = 4
MAX_WORKERS_COMPETENCIA = 12
MAX_REQ_POR_DOMINIO = 3
PAUSA_ENTRE_REQUESTS = 0.10
PAUSA_ENTRE_ALERTAS = 0.8

# --- TTL DE PERSISTENCIA ---
TTL_ENVIADO = 7 * 24 * 3600        # 7 días para ofertas ya enviadas
TTL_DESCARTADO = 24 * 3600         # 24 h para descartes
TTL_HISTORIAL = 45 * 24 * 3600     # 45 días de memoria de precios

ARCHIVO_VISTOS = "vistos.json"
ARCHIVO_HISTORIAL = "historial_precios.json"
ARCHIVO_LOG_CSV = "decisiones.csv"

ERROR_TEMPORAL = object()
_thread_local = threading.local()
_state_lock = threading.RLock()
_en_vuelo = set()
_domain_semaphores = {}
_domain_lock = threading.Lock()

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json",
    "Accept-Language": "es-AR,es;q=0.9",
}

HEADERS_WEB = {
    "User-Agent": HEADERS["User-Agent"],
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "es-AR,es;q=0.9",
}

# ==============================================================================
# REGLAS DE VALOR POR TIER (NOTEBOOKS) Y SEÑALES DE BUENA COMPRA
# ==============================================================================
REGLAS_NOTEBOOK_MAX = {
    # Gama muy básica
    "celeron": 420_000,
    "pentium": 420_000,
    "athlon": 420_000,
    "n4020": 420_000,
    "n4500": 420_000,
    "n100": 420_000,
    # Entrada
    "core i3": 650_000,
    "i3-": 650_000,
    "ryzen 3": 650_000,
    "r3-": 650_000,
    # Media
    "ryzen 5": 900_000,
    "r5-": 900_000,
    "core i5": 1_000_000,
    "i5-": 1_000_000,
    # Alta
    "core i7": 1_200_000,
    "i7-": 1_200_000,
    "ryzen 7": 1_200_000,
    "r7-": 1_200_000,
}

BUENOS_PROCESADORES_CELU = (
    "snapdragon", "dimensity", "exynos", "tensor", "bionic",
    "a15", "a16", "a17", "a18", "helio g99",
)

# ==============================================================================
# CATÁLOGO DE 36 TIENDAS VTEX ARGENTINA VERIFICADAS
# ==============================================================================
TIENDAS_VTEX = [
    # ---------- RUBRO: ELECTRO / HOGAR / MULTIRUBRO (19) ----------
    {"nombre": "Frávega", "url": "https://www.fravega.com", "grupo": "fravega", "rubro": "electro", "escanear": True},
    {"nombre": "Cetrogar", "url": "https://www.cetrogar.com.ar", "grupo": "cetrogar", "rubro": "electro", "escanear": True},
    {"nombre": "Naldo", "url": "https://www.naldo.com.ar", "grupo": "naldo", "rubro": "electro", "escanear": True},
    {"nombre": "On City", "url": "https://www.oncity.com", "grupo": "oncity", "rubro": "electro", "escanear": True},
    {"nombre": "Pardo", "url": "https://www.pardo.com.ar", "grupo": "pardo", "rubro": "electro", "escanear": True},
    {"nombre": "Castillo", "url": "https://www.castillo.com.ar", "grupo": "castillo", "rubro": "electro", "escanear": True},
    {"nombre": "Coppel", "url": "https://www.coppel.com.ar", "grupo": "coppel", "rubro": "electro", "escanear": True},
    {"nombre": "Carrefour", "url": "https://www.carrefour.com.ar", "grupo": "carrefour", "rubro": "electro", "escanear": True},
    {"nombre": "Easy", "url": "https://www.easy.com.ar", "grupo": "cencosud_easy", "rubro": "electro", "escanear": True},
    {"nombre": "MasOnline", "url": "https://www.masonline.com.ar", "grupo": "masonline", "rubro": "electro", "escanear": True},
    {"nombre": "Jumbo", "url": "https://www.jumbo.com.ar", "grupo": "cencosud_super", "rubro": "electro", "escanear": True},
    {"nombre": "Disco", "url": "https://www.disco.com.ar", "grupo": "cencosud_super", "rubro": "electro", "escanear": False},
    {"nombre": "Vea", "url": "https://www.vea.com.ar", "grupo": "cencosud_super", "rubro": "electro", "escanear": False},
    {"nombre": "Sony Store", "url": "https://store.sony.com.ar", "grupo": "sony", "rubro": "electro", "escanear": True},
    {"nombre": "Motorola", "url": "https://www.motorola.com.ar", "grupo": "motorola", "rubro": "electro", "escanear": True},
    {"nombre": "Liliana", "url": "https://www.liliana.com.ar", "grupo": "liliana", "rubro": "electro", "escanear": True},
    {"nombre": "Oster", "url": "https://www.osterargentina.com", "grupo": "oster", "rubro": "electro", "escanear": True},
    {"nombre": "Whirlpool", "url": "https://www.whirlpool.com.ar", "grupo": "whirlpool", "rubro": "electro", "escanear": True},
    {"nombre": "Arredo", "url": "https://www.arredo.com.ar", "grupo": "arredo", "rubro": "electro", "escanear": True},

    # ---------- RUBRO: DEPORTES / INDUMENTARIA / CALZADO (12) ----------
    {"nombre": "Sporting", "url": "https://www.sporting.com.ar", "grupo": "sporting", "rubro": "deportes", "escanear": True},
    {"nombre": "Dash", "url": "https://www.tiendadash.com.ar", "grupo": "dash", "rubro": "deportes", "escanear": True},
    {"nombre": "Grid", "url": "https://www.grid.com.ar", "grupo": "grid", "rubro": "deportes", "escanear": True},
    {"nombre": "Newsport", "url": "https://www.newsport.com.ar", "grupo": "newsport", "rubro": "deportes", "escanear": True},
    {"nombre": "Vallejo Calzados", "url": "https://www.vallejocalzados.com.ar", "grupo": "vallejo", "rubro": "deportes", "escanear": True},
    {"nombre": "Sportline", "url": "https://www.sportline.com.ar", "grupo": "sportline", "rubro": "deportes", "escanear": True},
    {"nombre": "Seven Sport", "url": "https://www.sevensport.com.ar", "grupo": "sevensport", "rubro": "deportes", "escanear": True},
    {"nombre": "ShowSport", "url": "https://www.showsport.com.ar", "grupo": "showsport", "rubro": "deportes", "escanear": True},
    {"nombre": "Under Armour", "url": "https://www.underarmour.com.ar", "grupo": "underarmour", "rubro": "deportes", "escanear": True},
    {"nombre": "Fila", "url": "https://www.fila.com.ar", "grupo": "fila", "rubro": "deportes", "escanear": True},
    {"nombre": "Topper", "url": "https://www.topper.com.ar", "grupo": "topper", "rubro": "deportes", "escanear": True},
    {"nombre": "Levi's", "url": "https://www.levi.com.ar", "grupo": "levis", "rubro": "deportes", "escanear": True},

    # ---------- RUBRO: PERFUMERÍA / BELLEZA (5) ----------
    {"nombre": "Juleriaque", "url": "https://www.juleriaque.com.ar", "grupo": "juleriaque", "rubro": "perfumeria", "escanear": True},
    {"nombre": "Perfumerías Rouge", "url": "https://www.perfumeriasrouge.com", "grupo": "rouge", "rubro": "perfumeria", "escanear": True},
    {"nombre": "Simplicity", "url": "https://www.simplicity.com.ar", "grupo": "farmacity_grp", "rubro": "perfumeria", "escanear": True},
    {"nombre": "Get The Look", "url": "https://www.getthelook.com.ar", "grupo": "farmacity_grp", "rubro": "perfumeria", "escanear": False},
    {"nombre": "Farmaonline", "url": "https://www.farmaonline.com", "grupo": "farmaonline", "rubro": "perfumeria", "escanear": True},
]

RUBROS_FILTRO = {
    "electro": (
        "celular", "smartphone", "iphone", "motorola", "samsung", "xiaomi", "redmi", "poco",
        "tablet", "ipad", "notebook", "laptop", "macbook", "pc ", "monitor", "teclado", "mouse",
        "auricular", "parlante", "smartwatch", "reloj inteligente", "impresora", "router", "ssd",
        "tv", "smart tv", "televisor", "soundbar", "barra de sonido", "proyector",
        "consola", "playstation", "ps5", "ps4", "xbox", "nintendo", "switch", "joystick",
        "heladera", "freezer", "lavarropas", "secarropas", "lavavajillas", "cocina", "anafe",
        "aire acondicionado", "split", "ventilador", "estufa", "calefactor", "termotanque",
        "microondas", "horno", "freidora", "airfryer", "cafetera", "nespresso", "licuadora",
        "mixer", "batidora", "pava electrica", "pava eléctrica", "aspiradora", "robot aspiradora",
        "tostadora", "plancha", "procesadora", "multiprocesadora", "afeitadora", "oneblade",
        "depiladora", "secador de pelo", "planchita",
        "taladro", "amoladora", "sierra", "hidrolavadora", "lijadora",
        "soldadora", "compresor", "bordeadora", "cortadora de cesped", "cortadora de césped",
        "bicicleta", "monopatin", "monopatín", "colchon", "colchón", "sommier",
        "acolchado", "edredon", "edredón", "frazada", "sabana", "sábana",
    ),
    "deportes": (
        "zapatilla", "botin", "botín", "ojota", "sandalia", "calzado", "borcego", "bota",
        "camiseta", "remera", "buzo", "campera", "pantalon", "pantalón", "short", "jean",
        "calza", "conjunto", "jogging", "mochila", "gorra", "pelota", "guante", "musculosa",
        "chomba", "sweater", "pullover",
    ),
    "perfumeria": (
        "perfume", "fragancia", "eau de parfum", "eau de toilette", "edp", "edt",
        "colonia", "serum", "sérum", "crema", "maquillaje", "base de maquillaje",
        "labial", "mascara de pestañas", "máscara", "corrector", "rubor", "protector solar",
        "agua micelar", "desmaquillante", "shampoo", "acondicionador",
    ),
}

PALABRAS_EXCLUIDAS_GLOBAL = (
    "sticker", "calcomania", "templado", "vidrio templado", "carcasa",
    "protector de pantalla", "film", "correa para", "estuche para",
    "repuesto", "accesorio para", "cable usb", "adaptador", "soporte para",
    "control remoto", "bolsa para", "filtro para", "cuchilla de repuesto",
    "cartucho", "toner", "tóner", "resma", "muestra", "sample", "vial",
)

STOPWORDS = {
    "talle", "color", "de", "la", "el", "en", "con", "para", "por", "sin",
    "y", "a", "un", "una", "del", "al", "negro", "blanco", "gris", "rojo",
    "azul", "verde", "rosa", "plateado", "dorado", "amarillo", "violeta",
    "celeste", "marron", "beige", "titanio", "grafito", "s", "m", "l", "xl", "xxl",
    "cm", "mm", "kg", "gr", "lts", "lt", "pul", "pulgadas", "cuotas", "envio", "gratis",
    "ml", "unisex", "hombre", "mujer", "niño", "nino", "niña", "nina",
}

TOKENS_GENERICOS_MODELO = {
    "4k", "8k", "5g", "4g", "3d", "220v", "110v", "50hz", "60hz",
    "uhd", "fhd", "hd", "qled", "oled", "led", "wifi", "bt", "usb",
    "100ml", "50ml", "30ml", "200ml", "150ml",
}


def pesos(x):
    return f"${round(x):,.0f}".replace(",", ".")


def get_domain_semaphore(base_url):
    host = urllib.parse.urlparse(base_url).netloc.lower()
    with _domain_lock:
        if host not in _domain_semaphores:
            _domain_semaphores[host] = threading.Semaphore(MAX_REQ_POR_DOMINIO)
        return _domain_semaphores[host]


def crear_sesion():
    s = requests.Session()
    retry = Retry(
        total=2,
        backoff_factor=0.35,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=("GET", "POST"),
        raise_on_status=False,
    )
    adapter = HTTPAdapter(pool_connections=16, pool_maxsize=16, max_retries=retry)
    s.mount("https://", adapter)
    s.mount("http://", adapter)
    return s


def get_thread_session():
    if not hasattr(_thread_local, "session"):
        _thread_local.session = crear_sesion()
    return _thread_local.session


def cargar_json(ruta, default):
    if os.path.exists(ruta):
        try:
            with open(ruta, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError):
            return default
    return default


def guardar_json_atomico(ruta, data):
    with _state_lock:
        tmp = f"{ruta}.tmp.{threading.get_ident()}"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        os.replace(tmp, ruta)


def log_csv(uid, tienda, rubro, titulo, precio, min_comp, cant_grupos, motivo):
    with _state_lock:
        existe = os.path.exists(ARCHIVO_LOG_CSV)
        try:
            with open(ARCHIVO_LOG_CSV, "a", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                if not existe:
                    writer.writerow([
                        "fecha", "uid", "tienda", "rubro", "titulo", "precio",
                        "min_comp", "grupos_comp", "motivo"
                    ])
                writer.writerow([
                    time.strftime("%Y-%m-%d %H:%M:%S"),
                    uid,
                    tienda,
                    rubro,
                    titulo[:85],
                    round(precio),
                    round(min_comp),
                    cant_grupos,
                    motivo,
                ])
        except OSError:
            pass


def limpiar_vistos_expirados(vistos):
    ahora = time.time()
    return {
        k: v for k, v in vistos.items()
        if isinstance(v, dict) and v.get("exp", 0) > ahora
    }


def limpiar_historial_viejo(historial):
    ahora = time.time()
    limpio = {}
    for k, v in historial.items():
        if isinstance(v, (int, float)):
            limpio[k] = {"min": v, "ultimo": v, "ts": ahora}
        elif isinstance(v, dict) and (ahora - v.get("ts", 0)) < TTL_HISTORIAL:
            limpio[k] = v
    return limpio


def marcar_visto(vistos, uid, ttl):
    with _state_lock:
        vistos[uid] = {"exp": time.time() + ttl}


def reservar_claves(vistos, claves):
    with _state_lock:
        for c in claves:
            if c and (c in vistos or c in _en_vuelo):
                return False
        for c in claves:
            if c:
                _en_vuelo.add(c)
        return True


def liberar_claves(claves):
    with _state_lock:
        for c in claves:
            if c:
                _en_vuelo.discard(c)


def corregir_link(base_url, url):
    url = str(url or "").strip()
    if not url:
        return ""
    if url.startswith("/"):
        url = base_url.rstrip("/") + url
    if not url.startswith("http"):
        url = "https://" + url.lstrip("/")
    if "fravega.com" in url:
        url = re.sub(r"(fravega\.com)/p/+", r"\1/", url)
        url = url.rstrip("/")
        if not url.endswith("/p"):
            url += "/p"
    return url


def normalizar_texto(titulo):
    t = str(titulo).lower()
    t = re.sub(r"(\d+)\s*(gb|tb|mb|ml|gr|g)\b", r"\1\2", t)
    t = re.sub(r"(\d+)\s*(?:pulgadas|pulg|pul|\"|'')\b", r"\1pulg", t)
    t = re.sub(r'(\d+)"', r"\1pulg", t)
    t = re.sub(r"(\d+)\s*(watts|watt|w|fg|frigorias|btu|litros|lts|lt|hz)\b", r"\1\2", t)
    return t


def limpiar_palabras(titulo):
    limpio = re.sub(r"[^a-záéíóúñü0-9\s]", " ", normalizar_texto(titulo))
    return [p for p in limpio.split() if len(p) > 1 and p not in STOPWORDS]


def extraer_atributos_criticos(titulo):
    t = normalizar_texto(titulo)
    caps = set(re.findall(r"\b\d+(?:gb|tb)\b", t))
    vols = set(re.findall(r"\b\d+(?:ml)\b", t))
    pulg = set(re.findall(r"\b\d{2,3}pulg\b", t))
    if not pulg and any(w in t for w in ("tv", "televisor", "monitor")):
        pulg = {f"{m}pulg" for m in re.findall(r"\b(24|27|32|40|42|43|50|55|58|65|70|75|85)\b", t)}
    return caps, vols, pulg


def tokens_modelo(titulo):
    return {
        t for t in limpiar_palabras(titulo)
        if any(c.isdigit() for c in t) and t not in TOKENS_GENERICOS_MODELO
    }


def clave_modelo_global(marca, titulo):
    modelos = sorted(tokens_modelo(titulo))
    if marca and modelos:
        return f"MOD_{marca.lower().strip()}_{'_'.join(modelos[:4])}"
    return None


def ean_valido(ean):
    if not ean or not ean.isdigit() or len(ean) not in (8, 12, 13):
        return False
    digs = [int(d) for d in ean]
    cuerpo, check = digs[:-1], digs[-1]
    suma = 0
    for i, d in enumerate(reversed(cuerpo)):
        suma += d * (3 if i % 2 == 0 else 1)
    return (10 - (suma % 10)) % 10 == check


def coincide_producto(titulo_a, titulo_b, marca_a="", marca_b=""):
    if any(p in titulo_b.lower() for p in PALABRAS_EXCLUIDAS_GLOBAL):
        return False
    if marca_a and marca_b:
        ma_low, mb_low = marca_a.lower().strip(), marca_b.lower().strip()
        if ma_low != mb_low and ma_low not in mb_low and mb_low not in ma_low:
            return False

    caps_a, vols_a, pulg_a = extraer_atributos_criticos(titulo_a)
    caps_b, vols_b, pulg_b = extraer_atributos_criticos(titulo_b)
    if caps_a and caps_b and caps_a != caps_b:
        return False
    if vols_a and vols_b and vols_a != vols_b:
        return False
    if pulg_a and pulg_b and pulg_a != pulg_b:
        return False

    ma, mb = tokens_modelo(titulo_a), tokens_modelo(titulo_b)
    if ma and mb:
        match_modelo = bool(ma & mb) or any(
            (a in b or b in a) for a in ma for b in mb if len(a) >= 4 and len(b) >= 4
        )
        if not match_modelo:
            return False

    ta, tb = set(limpiar_palabras(titulo_a)), set(limpiar_palabras(titulo_b))
    if not ta or not tb:
        return False
    return len(ta & tb) / len(ta | tb) >= 0.40


def es_relacion_calidad_precio_absurda(titulo, precio, diff_comp=0):
    """
    Bloquea notebooks sobrepreciadas por tier (Ryzen 3/5/7, i3/i5/i7, Celeron/4GB),
    pero deja pasar equipos con RTX <= $1.5M o descuentos reales >= 40% vs mínimo afuera.
    """
    if diff_comp >= ESCAPE_DESCUENTO_REAL_PCT:
        return False

    t = normalizar_texto(titulo)
    es_notebook = any(w in t for w in ("notebook", "laptop", "netbook", "chromebook"))
    if not es_notebook:
        return False

    if "rtx" in t and precio <= 1_500_000:
        return False

    for patron, tope in REGLAS_NOTEBOOK_MAX.items():
        if re.search(rf"\b{re.escape(patron)}", t) and precio > tope:
            return True

    if "4gb" in t and precio > 420_000:
        return True

    return False


def bonus_ejemplo_real(titulo, precio, diff_comp=0):
    """
    Suma prioridad en el ranking SIN descartar gamas altas con buen % real afuera
    (ej: Asics $200k -> $80k o celulares gama alta con buena baja).
    """
    t = normalizar_texto(titulo)
    bonus = 0

    # Notebooks con RTX < $1.5M
    if any(w in t for w in ("notebook", "laptop")) and "rtx" in t and precio < 1_500_000:
        bonus += 35

    # Celulares < $400k con 120Hz, 8GB RAM o buen procesador
    if any(w in t for w in ("celu", "celular", "smartphone", "iphone", "motorola", "samsung", "xiaomi")):
        if precio < 400_000:
            if "120hz" in t:
                bonus += 20
            if "8gb" in t:
                bonus += 15
            if any(p in t for p in BUENOS_PROCESADORES_CELU):
                bonus += 15
        elif diff_comp >= ESCAPE_DESCUENTO_REAL_PCT:
            bonus += 35

    # Zapatillas de primera marca (< $50k o gamas altas con >=40% real afuera)
    marcas_zapas = ("nike", "adidas", "puma", "under armour", "asics")
    if any(m in t for m in marcas_zapas) and any(w in t for w in ("zapatilla", "calzado", "botin", "botín")):
        if precio < 50_000:
            bonus += 30
        elif diff_comp >= ESCAPE_DESCUENTO_REAL_PCT:
            bonus += 35

    # Perfumes importados / fragancias baratas
    if any(w in t for w in ("perfume", "eau de parfum", "eau de toilette", "edp", "edt")):
        if precio < 30_000:
            bonus += 25
        elif precio < 50_000:
            bonus += 15

    return bonus


def es_producto_interesante(titulo, categoria, rubro):
    t = titulo.lower()
    c = categoria.lower()
    if any(p in t or p in c for p in PALABRAS_EXCLUIDAS_GLOBAL):
        return False
    if FILTRAR_POR_RUBRO:
        palabras_rubro = RUBROS_FILTRO.get(rubro, ())
        if palabras_rubro and not any(r in t or r in c for r in palabras_rubro):
            return False
    return True


def link_valido(session, base_url, url):
    if not url or not url.startswith("http"):
        return False
    sem = get_domain_semaphore(base_url)
    try:
        with sem:
            r = session.get(url, headers=HEADERS_WEB, allow_redirects=True, timeout=8, stream=True)
            final_url = r.url
            status = r.status_code
            r.close()
    except requests.RequestException:
        return None
    if status in (403, 429, 503):
        return None
    if status != 200:
        return False
    if "fravega.com/p/" in final_url:
        return False

    final_path = urllib.parse.unquote(urllib.parse.urlparse(final_url).path).rstrip("/").lower()
    if any(err in final_path for err in ("/404", "/not-found", "/error", "/busca")):
        return False
    return True


def verificar_precio_y_stock_real(session, base_url, sku_id, seller_id):
    if not sku_id or not seller_id:
        return ERROR_TEMPORAL
    url = f"{base_url.rstrip('/')}/api/checkout/pub/orderForms/simulation"
    payload = {
        "items": [{"id": str(sku_id), "quantity": 1, "seller": str(seller_id)}],
        "country": "ARG",
    }
    sem = get_domain_semaphore(base_url)
    try:
        with sem:
            r = session.post(url, headers=HEADERS, json=payload, timeout=7)
        if r.status_code != 200:
            return ERROR_TEMPORAL
        data = r.json()
        items = data.get("items") or []
        if not items:
            return None
        item = items[0] or {}
        if item.get("availability") != "available":
            return None
        precio_centavos = item.get("sellingPrice") or item.get("price") or 0
        if precio_centavos > 0:
            return round(precio_centavos / 100)
        return ERROR_TEMPORAL
    except (requests.RequestException, ValueError):
        return ERROR_TEMPORAL


def generar_links_comparacion(titulo):
    palabras = limpiar_palabras(titulo)[:6]
    query = " ".join(palabras) if palabras else titulo[:40]
    q_url = urllib.parse.quote_plus(query)
    link_ml = f"https://listado.mercadolibre.com.ar/{q_url.replace('+', '-')}"
    link_google = f"https://www.google.com.ar/search?tbm=shop&q={q_url}"
    return link_ml, link_google


def obtener_subcategorias(session, base_url):
    url = f"{base_url.rstrip('/')}/api/catalog_system/pub/category/tree/2"
    sem = get_domain_semaphore(base_url)
    try:
        with sem:
            r = session.get(url, headers=HEADERS, timeout=10)
        if r.status_code not in (200, 206):
            return []
        data = r.json()
        if not isinstance(data, list):
            return []
        cats = []
        for raiz in data:
            hijos = raiz.get("children") or []
            if hijos:
                for h in hijos:
                    if h.get("id"):
                        cats.append({"id": h["id"], "name": h.get("name", ""), "fq": f"C:/{raiz['id']}/{h['id']}/"})
            elif raiz.get("id"):
                cats.append({"id": raiz["id"], "name": raiz.get("name", ""), "fq": f"C:/{raiz['id']}/"})
        return cats
    except (requests.RequestException, ValueError):
        return []


def buscar_vtex(session, base_url, desde, hasta, fq=None, orden="OrderByBestDiscountDESC"):
    base = base_url.rstrip("/")
    url = f"{base}/api/catalog_system/pub/products/search"
    params = {"_from": desde, "_to": hasta, "O": orden}
    if fq:
        params["fq"] = fq

    sem = get_domain_semaphore(base_url)
    try:
        with sem:
            r = session.get(url, headers=HEADERS, params=params, timeout=12)
        if r.status_code in (200, 206):
            data = r.json()
            if isinstance(data, list):
                return data
    except (requests.RequestException, ValueError):
        pass

    if not fq:
        try:
            page = (desde // 50) + 1
            sort_map = {
                "OrderByBestDiscountDESC": "discount:desc",
                "OrderByTopSaleDESC": "orders:desc",
                "OrderByReleaseDateDESC": "release:desc",
            }
            sort_is = sort_map.get(orden, "discount:desc")
            is_url = f"{base}/_v/api/intelligent-search/product_search/trade-policy/1"
            with sem:
                r = session.get(is_url, headers=HEADERS, params={"count": 50, "page": page, "sort": sort_is}, timeout=10)
            if r.status_code == 200:
                prods = r.json().get("products") or []
                if isinstance(prods, list):
                    return prods
        except (requests.RequestException, ValueError, AttributeError):
            pass
    return []


def consultar_precio_mercadolibre_publico(titulo, marca, precio_oferta):
    if not VERIFICAR_MERCADOLIBRE_PUBLICO:
        return None
    session = get_thread_session()
    palabras = limpiar_palabras(titulo)[:6]
    if len(palabras) < 2:
        return None
    query = " ".join(palabras)
    url = "https://api.mercadolibre.com/sites/MLA/search"
    sem = get_domain_semaphore(url)
    precios_validos = []
    try:
        with sem:
            r = session.get(
                url,
                headers=HEADERS,
                params={"q": query, "condition": "new", "limit": 8},
                timeout=6,
            )
        if r.status_code != 200:
            return None
        resultados = r.json().get("results") or []
        for item in resultados:
            titulo_ml = str(item.get("title") or "")
            p = item.get("price") or 0
            if p <= 0 or not coincide_producto(titulo, titulo_ml, marca, ""):
                continue
            if (precio_oferta * 0.45) <= p <= (precio_oferta * 4.0):
                precios_validos.append(p)
        if len(precios_validos) >= 2:
            precios_validos.sort()
            return precios_validos[1]
        if len(precios_validos) == 1:
            return precios_validos[0]
    except Exception:
        return None
    return None


def _consultar_una_tienda(
    tienda_info, params, precio_oferta, titulo_orig, marca_orig, validar_texto=False, factor_techo=8.0
):
    session = get_thread_session()
    base_url = tienda_info["url"].rstrip("/")
    url = f"{base_url}/api/catalog_system/pub/products/search"
    sem = get_domain_semaphore(base_url)
    mejor = None
    try:
        with sem:
            r = session.get(url, headers=HEADERS, params=params, timeout=6)
        if r.status_code not in (200, 206):
            return None
        productos = r.json()
        if not isinstance(productos, list):
            return None

        for prod in productos:
            if not isinstance(prod, dict):
                continue
            marca_comp = str(prod.get("brand") or "")
            for item in (prod.get("items") or []):
                if not isinstance(item, dict):
                    continue
                nombre_comp = str(item.get("nameComplete") or prod.get("productName") or "")
                if validar_texto and not coincide_producto(titulo_orig, nombre_comp, marca_orig, marca_comp):
                    continue
                for s in (item.get("sellers") or []):
                    of = s.get("commertialOffer") or {}
                    p = of.get("Price") or 0
                    lp = of.get("ListPrice") or p
                    stock = of.get("AvailableQuantity") or 0
                    if stock > 0 and (precio_oferta * 0.45) <= p <= (precio_oferta * factor_techo):
                        if mejor is None or p < mejor[0]:
                            mejor = (p, lp)
    except Exception:
        return None
    return (tienda_info["nombre"], tienda_info["grupo"], mejor[0], mejor[1]) if mejor is not None else None


def comparar_en_competencia_vtex(
    executor, tienda_actual_info, uid, titulo, marca, ean, ref_id, precio_oferta, precio_lista,
    seller_name="", es_modo_bug=False
):
    grupo_actual = tienda_actual_info["grupo"]
    rubro_actual = tienda_actual_info["rubro"]
    seller_low = str(seller_name or "").lower().strip()

    otras_tiendas = [
        t for t in TIENDAS_VTEX
        if t["nombre"] != tienda_actual_info["nombre"]
        and t["grupo"] != grupo_actual
        and t["rubro"] == rubro_actual
        and not (seller_low and (t["grupo"] in seller_low or t["nombre"].lower() in seller_low))
    ]
    por_grupo = {}
    metodo = "EAN"

    def registrar(res):
        if not res:
            return
        nom, grp, p, lp = res
        if grp not in por_grupo or p < por_grupo[grp][1]:
            por_grupo[grp] = (nom, p, lp)

    if ean_valido(ean):
        params_ean = {"fq": f"alternateIds_Ean:{ean}", "_from": 0, "_to": 3}
        futuros = [
            executor.submit(_consultar_una_tienda, t, params_ean, precio_oferta, titulo, marca, False, 12.0)
            for t in otras_tiendas
        ]
        for fut in as_completed(futuros):
            registrar(fut.result())

    if len(por_grupo) < MIN_GRUPOS_COMPARABLES and ref_id and len(ref_id) >= 5:
        if not por_grupo:
            metodo = "RefId"
        params_ref = {"fq": f"alternateIds_RefId:{ref_id}", "_from": 0, "_to": 3}
        faltantes = [t for t in otras_tiendas if t["grupo"] not in por_grupo]
        futuros = [
            executor.submit(_consultar_una_tienda, t, params_ref, precio_oferta, titulo, marca, True, 8.0)
            for t in faltantes
        ]
        for fut in as_completed(futuros):
            registrar(fut.result())

    palabras = limpiar_palabras(titulo)
    if len(por_grupo) < MIN_GRUPOS_COMPARABLES and len(palabras) >= 2:
        if not por_grupo:
            metodo = "similar"
        query_4 = " ".join(palabras[:4])
        params_q = {"ft": query_4, "_from": 0, "_to": 5}
        faltantes = [t for t in otras_tiendas if t["grupo"] not in por_grupo]
        futuros = [
            executor.submit(_consultar_una_tienda, t, params_q, precio_oferta, titulo, marca, True, 8.0)
            for t in faltantes
        ]
        for fut in as_completed(futuros):
            registrar(fut.result())

    precio_ml = consultar_precio_mercadolibre_publico(titulo, marca, precio_oferta)
    if precio_ml and precio_ml > 0:
        por_grupo["mercadolibre"] = ("Mercado Libre", precio_ml, precio_ml)

    cant_grupos = len(por_grupo)
    if cant_grupos < MIN_GRUPOS_COMPARABLES:
        log_csv(uid, tienda_actual_info["nombre"], rubro_actual, titulo, precio_oferta, 0, cant_grupos, "sin_comparable")
        if EXIGIR_COMPARABLE:
            return False, "", 0, 0, 0
        return True, "\n🔎 Sin comparables en stock", 0, 0, 0

    ordenados = sorted(por_grupo.values(), key=lambda x: x[1])
    precios = [v[1] for v in ordenados]
    tiendas_nombres = [v[0] for v in ordenados]
    menor_afuera = precios[0]

    factor_req = FACTOR_BUG_COMPETENCIA if es_modo_bug else FACTOR_COMPETENCIA
    if precio_oferta > (menor_afuera * factor_req):
        log_csv(uid, tienda_actual_info["nombre"], rubro_actual, titulo, precio_oferta, menor_afuera, cant_grupos, "caro_vs_min")
        return False, "", 0, cant_grupos, 0

    diferencia_pesos = round(menor_afuera - precio_oferta)
    diff = round((diferencia_pesos / menor_afuera) * 100)
    etiqueta = "mismo modelo" if metodo in ("EAN", "RefId") else "similar"

    log_csv(uid, tienda_actual_info["nombre"], rubro_actual, titulo, precio_oferta, menor_afuera, cant_grupos, f"OK_{diff}pct")
    texto = (
        f"\n📊 <b>{diff}% abajo</b> del menor precio relevado ({etiqueta}, desde {pesos(menor_afuera)} en {', '.join(tiendas_nombres[:3])})"
    )
    return True, texto, diff, cant_grupos, diferencia_pesos


def extraer_cuotas_sin_interes(oferta):
    cuotas = oferta.get("Installments") or []
    max_csi = 0
    for c in cuotas:
        if not isinstance(c, dict):
            continue
        tasa = c.get("InterestRate")
        n = c.get("NumberOfInstallments") or 0
        if (tasa == 0 or tasa == 0.0) and n > max_csi:
            max_csi = n
    return max_csi


def extraer_precio_un_pago(oferta, precio_base):
    if not precio_base or precio_base <= 0:
        return None, 0

    mejor_1pago = None
    for c in (oferta.get("Installments") or []):
        if not isinstance(c, dict):
            continue
        if (c.get("NumberOfInstallments") or 0) == 1:
            total = c.get("TotalValuePlusInterestRate") or c.get("Value") or 0
            if 0 < total < (precio_base * 0.99):
                if mejor_1pago is None or total < mejor_1pago:
                    mejor_1pago = round(total)

    if mejor_1pago is not None:
        pct = round(((precio_base - mejor_1pago) / precio_base) * 100)
        return mejor_1pago, pct

    teasers = oferta.get("Teasers") or oferta.get("PromotionTeasers") or []
    for t in teasers:
        texto = json.dumps(t, ensure_ascii=False).lower()
        if any(k in texto for k in ("1 pago", "un pago", "1 cuota", "transferencia", "contado")):
            m = re.search(r"(\d{1,2})\s*%", texto)
            if m:
                pct = int(m.group(1))
                if 3 <= pct <= 40:
                    return round(precio_base * (1 - pct / 100)), pct

    return None, 0


def extraer_candidatos_oferta(producto, base_url):
    if not isinstance(producto, dict):
        return None
    titulo_base = str(producto.get("productName") or "Sin título").strip()
    marca = str(producto.get("brand") or "").strip()
    ref_id = str(producto.get("productReference") or "").strip()
    link = corregir_link(base_url, producto.get("link") or "")
    prod_id = str(producto.get("productId") or "").strip()
    categorias = producto.get("categories") or []
    categoria = categorias[0].strip("/").split("/")[-1] if categorias else "General"

    if not prod_id or not link:
        return None

    mejor = None
    for item in (producto.get("items") or []):
        if not isinstance(item, dict):
            continue
        sku_id = str(item.get("itemId") or "").strip()
        ean = str(item.get("ean") or "").strip()
        titulo = str(item.get("nameComplete") or titulo_base).strip()
        imagenes = item.get("images") or []
        imagen = str(imagenes[0].get("imageUrl") or "") if imagenes and isinstance(imagenes[0], dict) else ""

        sellers = item.get("sellers") or []
        if not sellers:
            continue

        seller_oficial = next(
            (s for s in sellers if str(s.get("sellerId")) == "1" and (s.get("commertialOffer") or {}).get("AvailableQuantity", 0) > 0),
            None,
        ) or next(
            (s for s in sellers if s.get("sellerDefault")),
            sellers[0],
        )

        seller_id = str(seller_oficial.get("sellerId") or "1").strip()
        seller_name = str(seller_oficial.get("sellerName") or "").strip()
        oferta = seller_oficial.get("commertialOffer") or {}
        stock = oferta.get("AvailableQuantity") or 0
        precio = oferta.get("Price") or 0
        precio_lista = oferta.get("ListPrice") or precio

        if stock <= 0 or precio < PRECIO_MINIMO_ARS or precio_lista > PRECIO_LISTA_MAXIMO:
            continue

        descuento = round(((precio_lista - precio) / precio_lista) * 100) if precio_lista > precio else 0
        cuotas_csi = extraer_cuotas_sin_interes(oferta)
        precio_1pago, pct_1pago = extraer_precio_un_pago(oferta, precio)

        candidato = {
            "id": prod_id,
            "sku_id": sku_id,
            "seller_id": seller_id,
            "seller_name": seller_name,
            "ean": ean,
            "ref_id": ref_id,
            "marca": marca,
            "titulo": titulo,
            "link": link,
            "imagen": imagen,
            "categoria": categoria,
            "precio": precio,
            "precio_lista": precio_lista,
            "descuento": descuento,
            "cuotas_csi": cuotas_csi,
            "precio_1pago": precio_1pago,
            "pct_1pago": pct_1pago,
            "stock": stock,
        }
        if mejor is None or descuento > mejor["descuento"] or (descuento == mejor["descuento"] and precio < mejor["precio"]):
            mejor = candidato
    return mejor


def enviar_alerta_telegram(alerta):
    info = alerta["info"]
    nombre_tienda = alerta["tienda"]
    rubro = alerta["rubro"].upper()
    precio_real = alerta["precio_real"]
    diff_comp = alerta["diff_comp"]
    es_bug = alerta["es_bug"]
    previo_min = alerta["previo_min"]

    if es_bug or diff_comp >= 45:
        encabezado = f"🔥 <b>Baja fuerte de precio en {html.escape(nombre_tienda)}</b>"
    elif previo_min is not None and precio_real < previo_min:
        encabezado = f"📉 <b>Nuevo mínimo registrado en {html.escape(nombre_tienda)}</b>"
    else:
        encabezado = f"🏷️ <b>Oferta verificada en {html.escape(nombre_tienda)}</b>"

    titulo_seguro = html.escape(info["titulo"])
    categoria_segura = html.escape(info["categoria"])
    link_seguro = html.escape(info["link"], quote=True)
    link_ml, link_google = generar_links_comparacion(info["titulo"])

    linea_antes = f"💸 Lista tienda: <s>{pesos(info['precio_lista'])}</s>\n" if info["precio_lista"] > precio_real else ""
    linea_1pago = ""
    if info.get("precio_1pago") and info.get("pct_1pago", 0) >= 3:
        linea_1pago = f"💵 En 1 pago: <b>{pesos(info['precio_1pago'])}</b> (-{info['pct_1pago']}% extra)\n"
    linea_cuotas = (
        f"💳 Financiación: hasta {info['cuotas_csi']} cuotas s/interés (según banco/tarjeta)\n"
        if info["cuotas_csi"] >= 3
        else ""
    )
    linea_seller = (
        f"🏪 Vende: {html.escape(info['seller_name'])}\n"
        if info["seller_name"] and info["seller_id"] != "1"
        else ""
    )

    mensaje = (
        f"{encabezado}\n"
        f"📂 {rubro} · {categoria_segura}\n\n"
        f"📦 <b>{titulo_seguro}</b>\n"
        f"{linea_antes}"
        f"💰 <b>Precio: {pesos(precio_real)}</b>\n"
        f"{linea_1pago}"
        f"{alerta['texto_comp'].lstrip()}\n"
        f"{linea_cuotas}"
        f"{linea_seller}\n"
        f"🔗 <a href='{link_seguro}'>Ver en {html.escape(nombre_tienda)}</a>\n"
        f"🔎 Chequear afuera: <a href='{link_ml}'>Mercado Libre</a> · <a href='{link_google}'>Google Shopping</a>"
    )
    enviar_telegram(mensaje)


def persistir_alerta_enviada(alerta, vistos, historial):
    uid = alerta["uid"]
    precio_real = alerta["precio_real"]
    previo_min = alerta["previo_min"]

    with _state_lock:
        nuevo_min = min(precio_real, previo_min) if previo_min is not None else precio_real
        historial[uid] = {"min": nuevo_min, "ultimo": precio_real, "ts": time.time()}
        vistos[uid] = {"exp": time.time() + TTL_ENVIADO}
        if alerta["clave_ean"]:
            vistos[alerta["clave_ean"]] = {"exp": time.time() + TTL_ENVIADO}
        if alerta["clave_mod"]:
            vistos[alerta["clave_mod"]] = {"exp": time.time() + TTL_ENVIADO}

    guardar_json_atomico(ARCHIVO_VISTOS, vistos)
    guardar_json_atomico(ARCHIVO_HISTORIAL, historial)


def evaluar_lote_productos(
    session, comp_executor, tienda_info, productos, vistos, historial, candidatos_tienda, enviadas_instantaneas, stats, orden=""
):
    nombre_tienda = tienda_info["nombre"]
    base_url = tienda_info["url"]
    rubro = tienda_info["rubro"]
    prefijo = nombre_tienda.upper().replace(" ", "")

    for prod in productos:
        info = extraer_candidatos_oferta(prod, base_url)
        if not info:
            continue

        stats["revisados"] += 1
        if info["descuento"] > stats["max_desc"]:
            stats["max_desc"] = info["descuento"]

        if not es_producto_interesante(info["titulo"], info["categoria"], rubro):
            stats["fuera_rubro"] += 1
            continue

        uid = f"{prefijo}_{info['id']}"
        clave_ean = f"EAN_{info['ean']}" if ean_valido(info["ean"]) else None
        clave_mod = clave_modelo_global(info["marca"], info["titulo"])
        claves = (uid, clave_ean, clave_mod)

        if uid in stats["procesados_vuelta"]:
            stats["ya_vistos"] += 1
            continue
        stats["procesados_vuelta"].add(uid)

        if not reservar_claves(vistos, claves):
            stats["ya_vistos"] += 1
            continue

        enviado_o_encolado = False
        try:
            with _state_lock:
                reg_hist = historial.get(uid)

            previo_min = reg_hist.get("min") if isinstance(reg_hist, dict) else reg_hist
            previo_ult = reg_hist.get("ultimo") if isinstance(reg_hist, dict) else reg_hist

            if reg_hist is None and info["precio"] > 0:
                with _state_lock:
                    historial[uid] = {"min": info["precio"], "ultimo": info["precio"], "ts": time.time()}

            es_desc_normal = DESCUENTO_MINIMO <= info["descuento"] <= DESCUENTO_MAXIMO
            es_caida_hist = bool(
                DETECTAR_BUGS_PRECIO and previo_ult and info["precio"] <= (previo_ult * CAIDA_HISTORIAL_BUG)
            )
            es_candidato_bug = bool(
                DETECTAR_BUGS_PRECIO and info["descuento"] < DESCUENTO_MINIMO and orden in ("OrderByTopSaleDESC", "CATEGORIA")
            )

            if not (es_desc_normal or es_caida_hist or es_candidato_bug):
                stats["desc_bajo"] += 1
                continue

            if info["descuento"] > DESCUENTO_MAXIMO:
                continue

            es_modo_bug = not es_desc_normal
            if es_modo_bug and not es_caida_hist:
                if stats["bugs_chequeados"] >= 25:
                    continue
                stats["bugs_chequeados"] += 1

            precio_real = verificar_precio_y_stock_real(session, base_url, info["sku_id"], info["seller_id"])
            if precio_real is ERROR_TEMPORAL:
                stats["err_temp"] += 1
                continue
            if precio_real is None:
                stats["sin_stock"] += 1
                marcar_visto(vistos, uid, TTL_DESCARTADO)
                continue
            if precio_real > info["precio"] * 1.05:
                stats["precio_cambio"] += 1
                continue

            info["precio"] = precio_real
            if info["precio_lista"] > precio_real:
                info["descuento"] = round(((info["precio_lista"] - precio_real) / info["precio_lista"]) * 100)
            if not es_modo_bug and info["descuento"] < DESCUENTO_MINIMO:
                stats["desc_bajo"] += 1
                continue

            es_real, texto_comp, diff_comp, cant_grupos, ahorro_ars = comparar_en_competencia_vtex(
                comp_executor, tienda_info, uid, info["titulo"], info["marca"],
                info["ean"], info["ref_id"], precio_real, info["precio_lista"],
                seller_name=info["seller_name"], es_modo_bug=es_modo_bug
            )
            if not es_real:
                stats["falso_desc"] += 1
                marcar_visto(vistos, uid, TTL_DESCARTADO)
                continue

            # Filtro de valor por tier en notebooks (CON válvula de escape si diff_comp >= 40%)
            if es_relacion_calidad_precio_absurda(info["titulo"], precio_real, diff_comp=diff_comp):
                stats["falso_desc"] += 1
                marcar_visto(vistos, uid, TTL_DESCARTADO)
                log_csv(uid, nombre_tienda, rubro, info["titulo"], precio_real, 0, cant_grupos, "notebook_inflada")
                continue

            estado_link = link_valido(session, base_url, info["link"])
            if estado_link is None:
                stats["err_temp"] += 1
                continue
            if estado_link is False:
                stats["link_roto"] += 1
                marcar_visto(vistos, uid, TTL_DESCARTADO)
                log_csv(uid, nombre_tienda, rubro, info["titulo"], precio_real, 0, cant_grupos, "link_roto")
                continue

            bonus = bonus_ejemplo_real(info["titulo"], precio_real, diff_comp=diff_comp)
            score = (diff_comp * 100) + min(ahorro_ars / 5000, 50) + (cant_grupos * 10) + bonus
            alerta = {
                "uid": uid,
                "tienda": nombre_tienda,
                "rubro": rubro,
                "info": info,
                "precio_real": precio_real,
                "texto_comp": texto_comp,
                "diff_comp": diff_comp,
                "cant_grupos": cant_grupos,
                "ahorro_ars": ahorro_ars,
                "es_bug": es_modo_bug,
                "previo_min": previo_min,
                "clave_ean": clave_ean,
                "clave_mod": clave_mod,
                "score": score,
            }

            if (es_modo_bug or diff_comp >= UMBRAL_SALIDA_DIRECTA) and enviadas_instantaneas[0] < MAX_ALERTAS_POR_TIENDA:
                try:
                    enviar_alerta_telegram(alerta)
                    persistir_alerta_enviada(alerta, vistos, historial)
                    enviadas_instantaneas[0] += 1
                    enviado_o_encolado = True
                    print(f"   📤 ENVIADA ({nombre_tienda}): {info['titulo'][:40]} | -{diff_comp}% vs min afuera")
                    time.sleep(PAUSA_ENTRE_ALERTAS)
                except Exception as e:
                    print(f"   ⚠️ Error Telegram ({uid}): {e}")
            else:
                candidatos_tienda.append(alerta)
                enviado_o_encolado = True
        finally:
            if not enviado_o_encolado:
                liberar_claves(claves)


def escanear_una_tienda(tienda_info, comp_executor, vistos, historial):
    nombre = tienda_info["nombre"]
    base_url = tienda_info["url"]
    rubro = tienda_info["rubro"]
    session = get_thread_session()
    candidatos_tienda = []
    enviadas_instantaneas = [0]
    stats = {
        "revisados": 0, "max_desc": 0, "ya_vistos": 0, "fuera_rubro": 0,
        "desc_bajo": 0, "sin_stock": 0, "precio_cambio": 0, "link_roto": 0,
        "falso_desc": 0, "err_temp": 0, "bugs_chequeados": 0, "procesados_vuelta": set(),
    }

    print(f"🏬 Escaneando {nombre} [{rubro}]...")

    for orden in ORDENES_GLOBALES:
        if enviadas_instantaneas[0] >= MAX_ALERTAS_POR_TIENDA:
            break
        for pagina in range(PAGINAS_GLOBALES):
            if enviadas_instantaneas[0] >= MAX_ALERTAS_POR_TIENDA:
                break
            desde = pagina * 50
            hasta = desde + 49
            productos = buscar_vtex(session, base_url, desde, hasta, orden=orden)
            if not productos:
                break
            evaluar_lote_productos(
                session, comp_executor, tienda_info, productos, vistos, historial,
                candidatos_tienda, enviadas_instantaneas, stats, orden=orden
            )
            time.sleep(PAUSA_ENTRE_REQUESTS)

    if enviadas_instantaneas[0] < MAX_ALERTAS_POR_TIENDA:
        palabras_r = RUBROS_FILTRO.get(rubro, ())
        subcats = obtener_subcategorias(session, base_url)
        subcats.sort(key=lambda c: any(r in c["name"].lower() for r in palabras_r), reverse=True)
        for cat in subcats[:MAX_SUBCATEGORIAS_POR_TIENDA]:
            if enviadas_instantaneas[0] >= MAX_ALERTAS_POR_TIENDA:
                break
            productos = buscar_vtex(
                session, base_url, 0, PRODUCTOS_POR_CATEGORIA - 1,
                fq=cat["fq"], orden="OrderByBestDiscountDESC"
            )
            if productos:
                evaluar_lote_productos(
                    session, comp_executor, tienda_info, productos, vistos, historial,
                    candidatos_tienda, enviadas_instantaneas, stats, orden="CATEGORIA"
                )
            time.sleep(PAUSA_ENTRE_REQUESTS)

    cupo_restante = MAX_ALERTAS_POR_TIENDA - enviadas_instantaneas[0]
    candidatos_tienda.sort(key=lambda a: a["score"], reverse=True)
    enviadas_top = 0
    for alerta in candidatos_tienda[:cupo_restante]:
        try:
            enviar_alerta_telegram(alerta)
            persistir_alerta_enviada(alerta, vistos, historial)
            enviadas_top += 1
            time.sleep(PAUSA_ENTRE_ALERTAS)
        except Exception as e:
            print(f"   ⚠️ Error Telegram ({alerta['uid']}): {e}")
        finally:
            liberar_claves((alerta["uid"], alerta["clave_ean"], alerta["clave_mod"]))

    for alerta in candidatos_tienda[cupo_restante:]:
        liberar_claves((alerta["uid"], alerta["clave_ean"], alerta["clave_mod"]))

    total_tienda = enviadas_instantaneas[0] + enviadas_top
    print(
        f"   -> {nombre}: {total_tienda} enviadas ({enviadas_instantaneas[0]} directas, {enviadas_top} top) | "
        f"rev: {stats['revisados']} | desc: {stats['fuera_rubro']} excl, "
        f"{stats['sin_stock']} s/stock, {stats['falso_desc']} falsos/caros, {stats['link_roto']} rotos"
    )
    return total_tienda


def probar_tiendas():
    print("🧪 Probando conectividad de las 36 tiendas VTEX...\n")
    with crear_sesion() as session:
        for t in TIENDAS_VTEX:
            base = t["url"].rstrip("/")
            try:
                r = session.get(
                    f"{base}/api/catalog_system/pub/products/search",
                    headers=HEADERS,
                    params={"_from": 0, "_to": 4, "O": "OrderByBestDiscountDESC"},
                    timeout=8,
                )
                ok_cat = r.status_code in (200, 206) and isinstance(r.json(), list) and len(r.json()) > 0
                extra = f"({len(r.json())} prods)" if ok_cat else f"(HTTP {r.status_code})"
                print(f"{'✅' if ok_cat else '❌'} {t['nombre']:18} | {t['rubro']:10} | {t['grupo']:14} | {extra}")
            except Exception as e:
                print(f"❌ {t['nombre']:18} | {t['rubro']:10} | {e}")


def ejecutar_tiendas():
    tiendas_activas = [t for t in TIENDAS_VTEX if t.get("escanear", True)]
    print(
        f"\n🚀 Bot VTEX PRO v4.4 ({len(tiendas_activas)} activas / {len(TIENDAS_VTEX)} comparables | "
        f"min {DESCUENTO_MINIMO}% OFF | min {pesos(PRECIO_MINIMO_ARS)} | Nacional | {MIN_GRUPOS_COMPARABLES}+ grupos vs MIN)"
    )

    vistos_raw = cargar_json(ARCHIVO_VISTOS, {})
    vistos = limpiar_vistos_expirados(vistos_raw if isinstance(vistos_raw, dict) else {})
    historial_raw = cargar_json(ARCHIVO_HISTORIAL, {})
    historial = limpiar_historial_viejo(historial_raw if isinstance(historial_raw, dict) else {})

    alertas_totales = 0
    inicio = time.time()

    with ThreadPoolExecutor(max_workers=MAX_WORKERS_TIENDAS) as tienda_exec, \
         ThreadPoolExecutor(max_workers=MAX_WORKERS_COMPETENCIA) as comp_exec:
        futuros = [
            tienda_exec.submit(escanear_una_tienda, t, comp_exec, vistos, historial)
            for t in tiendas_activas
        ]
        for fut in as_completed(futuros):
            try:
                alertas_totales += fut.result()
            except Exception as e:
                print(f"   ⚠️ Error en hilo de tienda: {e}")

    guardar_json_atomico(ARCHIVO_VISTOS, vistos)
    guardar_json_atomico(ARCHIVO_HISTORIAL, historial)

    duracion = round(time.time() - inicio, 1)
    print(f"\n✅ Barrido finalizado en {duracion}s. Alertas totales enviadas: {alertas_totales}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Bot VTEX PRO v4.4")
    parser.add_argument("--test-tiendas", action="store_true", help="Verifica qué tiendas responden OK")
    parser.add_argument("--loop", action="store_true", help="Ejecuta en bucle continuo")
    parser.add_argument("--intervalo", type=int, default=300, help="Segundos entre pasadas en modo --loop")
    args = parser.parse_args()

    if args.test_tiendas:
        probar_tiendas()
    elif args.loop:
        while True:
            try:
                ejecutar_tiendas()
            except Exception as e:
                print(f"⚠️ Error crítico en vuelta: {e}")
            print(f"⏳ Esperando {args.intervalo}s para la próxima vuelta...")
            time.sleep(args.intervalo)
    else:
        ejecutar_tiendas()
