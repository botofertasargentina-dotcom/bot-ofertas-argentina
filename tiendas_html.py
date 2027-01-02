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
# CONFIGURACIÓN SCANNER HTML / JSON (ELECTRO, DEPORTES, OUTDOOR)
# ==============================================================================
ARCHIVO_VISTOS = "vistos_html.json"
ARCHIVO_HISTORIAL = "historial_html.json"
TTL_ENVIADO = 48 * 3600            # 48h cooldown
TTL_HISTORIAL = 60 * 24 * 3600
REAVISO_CAIDA_EXTRA = 0.80         # Reavisa si baja otro >=20%
MAX_ALERTAS_POR_TIENDA = 5
PAUSA_REQ = 1.2
TIMEOUT_REQ = 14
PRECIO_MINIMO_ARS = 5_000

HEADERS_HTML = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "es-AR,es;q=0.9",
}

HEADERS_JSON = {
    "User-Agent": HEADERS_HTML["User-Agent"],
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "es-AR,es;q=0.9",
}

WAF_RE = re.compile(
    r"(?:cf-browser-verification|__cf_chl_|challenge-platform|"
    r"<title[^>]*>[^<]*(?:just a moment|attention required|access denied|request blocked)[^<]*</title>|"
    r"_incapsula_resource|incapsula incident id|px-captcha|datadome|captcha)",
    re.IGNORECASE,
)

TIENDAS_HTML = [
    {
        "nombre": "Sodimac",
        "url": "https://www.sodimac.com.ar",
        "rubro": "electro",
        "metodo": "sodimac",
        "rutas": [
            "/sodimac-ar/search/?Ntt=taladro+inalambrico",
            "/sodimac-ar/search/?Ntt=hidrolavadora",
            "/sodimac-ar/search/?Ntt=termotanque+electrico",
            "/sodimac-ar/search/?Ntt=silla+oficina+ergonomica",
            "/sodimac-ar/search/?Ntt=aire+acondicionado+inverter",
            "/sodimac-ar/search/?Ntt=carpa+camping",
            "/sodimac-ar/search/?Ntt=termo+stanley",
        ],
    },
    {
        "nombre": "Megatone",
        "url": "https://www.megatone.net",
        "rubro": "electro",
        "metodo": "megatone",
        "rutas": [
            "/listado/electrodomesticos/climatizacion/",
            "/listado/electrodomesticos/heladeras-freezers/",
            "/listado/electrodomesticos/lavado/",
            "/listado/electrodomesticos/cocina-electro/",
            "/listado/tecnologia/celulares/smartphones-celulares/",
            "/listado/tecnologia/informatica/notebooks/",
            "/listado/tv-audio-video/tv-led-smart-tv/",
        ],
    },
    {
        "nombre": "Gadnic",
        "url": "https://www.gadnic.com.ar",
        "rubro": "electro",
        "metodo": "gadnic",
        "rutas": [
            "/notebooks",
            "/monitores",
            "/celulares-y-relojes",
            "/audio",
            "/hogar",
        ],
    },
    {
        "nombre": "Tienda Personal",
        "url": "https://www.personal.com.ar",
        "rubro": "electro",
        "metodo": "personal",
        "rutas": [
            "/tienda/celulares/liberados",
            "/tienda/televisores/e",
            "/tienda/computacion/notebooks",
            "/tienda/promocion-personal/e",
        ],
    },
    {
        "nombre": "Tienda Claro",
        "url": "https://tienda.claro.com.ar",
        "rubro": "electro",
        "metodo": "claro",
        "rutas": [
            "/plp/celulares-liberados",
            "/plp/celulares-samsung",
            "/plp/celulares-motorola",
            "/plp/celulares-xiaomi",
            "/plp/descuentos-y-promociones",
            "/plp/equipos",
        ],
    },
    {
        "nombre": "Drean",
        "url": "https://drean.com.ar",
        "rubro": "electro",
        "metodo": "drean",
        "pausa_req": 10.0,  # Crawl-delay: 10 en robots.txt
        "rutas": [
            "/es_AR/Lavado/Lavarropas/Lavarropas-Carga-Frontal/c/57",
            "/es_AR/Lavado/Lavarropas/Lavarropas-Carga-Superior/c/58",
            "/es_AR/Lavado/Lavasecarropas/c/19",
            "/es_AR/Refrigeraci%C3%B3n/Heladeras/Heladeras-No-Frost/c/61",
        ],
    },
    {
        "nombre": "Mercado Sitio",
        "url": "https://www.mercadositio.com",
        "rubro": "electro",
        "metodo": "mercadositio",
        "rutas": [
            "/productos/ofertas",
            "/productos/celulares",
            "/productos/tecnologia",
            "/productos/electrodomesticos",
        ],
    },
    {
        "nombre": "Baires IT",
        "url": "https://www.bairesit.com.ar",
        "rubro": "electro",
        "metodo": "bairesit",
        "rutas": [
            "/tienda/ofertas-baires-it",
            "/tienda/celulares",
            "/tienda/nubia",
            "/tienda/notebooks",
            "/tienda/monitores",
            "/tienda/electrodomesticos/heladeras",
            "/tienda/electrodomesticos/lavarropas",
            "/tienda/climatizacion/aires-acondicionados",
            "/tienda/electrodomesticos/cocina/microondas",
            "/tienda/hisense",
            "/tienda/tienda-tcl",
            "/tienda/bicicletas",
        ],
    },
    {
        "nombre": "Montagne",
        "url": "https://www.montagne.com.ar",
        "rubro": "outdoor",
        "metodo": "montagne",
        "rutas": [
            "/categoria/12-camperas-de-hombre",
            "/categoria/165-camperas-abrigo",
            "/categoria/104-zapatillas",
            "/categoria/112-zapatillas",
            "/categoria/105-botas",
            "/categoria/10-mochilas-bolsos",
        ],
    },
    {
        "nombre": "Grimoldi",
        "url": "https://www.grimoldi.com",
        "rubro": "deportes",
        "metodo": "grimoldi_api",
        "excluir_marcas": ["vans", "the north face"],
        "queries": [
            "zapatilla",
            "merrell",
            "timberland",
            "hush puppies",
            "caterpillar",
            "on running",
            "dr martens",
            "bota",
            "borcego",
        ],
    },
    {
        "nombre": "Vans AR",
        "url": "https://www.vans.com.ar",
        "rubro": "deportes",
        "metodo": "grimoldi_api",
        "solo_marcas": ["vans"],
        "queries": [
            "vans old skool",
            "vans sk8",
            "vans authentic",
            "vans era",
            "vans knu",
            "vans ultrarange",
            "vans slip",
            "vans buzo",
            "vans campera",
            "vans remera",
            "vans mochila",
        ],
    },
    {
        "nombre": "The North Face AR",
        "url": "https://www.thenorthface.com.ar",
        "rubro": "outdoor",
        "metodo": "grimoldi_api",
        "solo_marcas": ["the north face"],
        "queries": [
            "north face campera",
            "north face buzo",
            "north face zapatilla",
            "north face bota",
            "north face mochila",
            "north face chaleco",
            "north face pantalon",
            "north face remera",
        ],
    },
    {
        "nombre": "Springwall",
        "url": "https://springwall.com.ar",
        "rubro": "electro",
        "metodo": "jsonld",
        "rutas": [
            "/colchones",
            "/sommiers",
        ],
    },
    {
        "nombre": "Piero",
        "url": "https://www.piero.com.ar",
        "rubro": "electro",
        "metodo": "spartacus",
        "rutas": [
            "/c/Colchones",
            "/c/Colchones?currentPage=1",
            "/c/Sommiers",
            "/c/Sommiers?currentPage=1",
            "/c/Ofertas",
        ],
    },
    {
        "nombre": "Suavestar",
        "url": "https://www.suavestar.com.ar",
        "rubro": "electro",
        "metodo": "spartacus",
        "rutas": [
            "/c/Colchones",
            "/c/Colchones?currentPage=1",
            "/c/Sommiers",
            "/c/Sommiers?currentPage=1",
            "/c/Ofertas",
        ],
    },
    {
        "nombre": "Calm",
        "url": "https://calmessimple.com.ar",
        "rubro": "electro",
        "metodo": "calm_next",
        "rutas": [
            "/colchones",
            "/combos",
        ],
    },
    {
        "nombre": "Cannon",
        "url": "https://www.cannon.com.ar",
        "occ_base": "https://api.cba37irei6-gpvsocied1-p1-public.model-t.cc.commerce.ondemand.com",
        "occ_site": "cannonSite",
        "rubro": "electro",
        "metodo": "occ_spartacus",
        "max_paginas": 3,
    },
    {
        "nombre": "CyberKoopa",
        "url": "https://cyberkoopa.com",
        "rubro": "coleccionables",
        "metodo": "cyberkoopa",
        "max_paginas": 5,
        "rutas": [
            "/ofertas-especiales",
            "/buscar?q=banpresto",
            "/category/16",  # Banpresto
            "/category/19",  # Funko
            "/category/58",  # McFarlane Toys
            "/category/70",  # Blokees
            "/category/34",  # Bandai
            "/category/61",  # S.H. Figuarts
            "/category/12",  # Hasbro
            "/category/49",  # NECA
            "/category/62",  # Jada Toys
            "/category/41",  # Marvel
        ],
    },
    {
        "nombre": "Ferbi",
        "url": "https://ferbi.com.ar",
        "rubro": "electro",
        "metodo": "ferbi",
        "max_paginas": 4,
        "rutas": [
            "/shop/category/celulares-reacondicionados-49",
            "/shop/category/celulares-nuevo-61",
            "/shop/category/smartwatches-31",
            "/shop/category/audio-auriculares-reacondicionados-236",
            "/shop/category/audio-auricular-nuevo-69",
        ],
    },
]

# ==============================================================================
# REGLAS CANÓNICAS DE NEGOCIO Y EXCLUSIONES
# ==============================================================================
KIDS_RE = re.compile(
    r"\b(kids?|ni[ñn][oa]s?|infantil(?:es)?|beb[eé]s?|junior|jr|toddler|infant|youth|"
    r"preescolar|school|escolar|boys?|girls?|gs|ps|td|baby)\b",
    re.IGNORECASE,
)

EXCLUIR_GLOBAL_RE = re.compile(
    r"\b(respaldo|cer[aá]mic[oa]s?|porcelanato|grifer[ií]a|"
    r"inodoro|bidet|bacha|pintura|ladrillo|cemento|vuelo|hotel|paquete\s+tur[ií]stico|"
    r"cubrecolch[oó]n|cubre\s+colch[oó]n|cubresommier|cubre\s+sommier|"
    r"boca\s+juniors|river\s+plate|club\s+atletico\s+boca|club\s+atletico\s+river|"
    r"camiseta\s+boca|camiseta\s+river)\b",
    re.IGNORECASE,
)

EXCLUIR_ELECTRO_RE = re.compile(
    r"\b(?:funda|vidrio|templado|cable|malla|correa|repuesto|adaptador|protector|"
    r"cargador|film|pava\s+silbadora|"
    r"set\s+de\s+herramientas)\b",
    re.IGNORECASE,
)

TIENDAS_LISTA_INFLADA_HTML = {"tienda newsan", "gadnic", "bidcom"}
MARCAS_LISTA_INFLADA_RE = re.compile(
    r"\b(?:atma|philco|noblex|sansei|liliana|peabody|gadnic|kanji|suono|dinax)\b",
    re.IGNORECASE,
)

# Categorías de electro con tope duro en pesos (NO pasan solo por % OFF tachado inflado)
CATEGORIAS_CON_TOPE_ESTRICTO_RE = re.compile(
    r"\b(aire\s+acondicionado|split|lavarropas|lavasecarropas|heladera|frigobar|freezer|"
    r"smart\s*tv|televisor|\btv\b|monitor|notebook|laptop|macbook|celular|smartphone|bicicleta|"
    r"colch[oó]n(?:es)?|sommier)\b",
    re.IGNORECASE,
)

ACCESORIOS_DEP_RE = re.compile(
    r"\b(ojotas?|chinelas?|sandalias?\s+de\s+ba[ñn]o|zuecos?|mochilas?|bolsos?|ri[ñn]oneras?|"
    r"medias?|soquetes?|gorras?|gorros?|piluso|viseras?|cuellito|guantes?|bufanda|"
    r"billeteras?|llaveros?|botellas?|vaso\s+t[eé]rmico|mu[ñn]equera|vincha|cintur[oó]n|"
    r"cordones?|plantillas?|canilleras?|pelotas?)\b",
    re.IGNORECASE,
)

BOTIN_RE = re.compile(r"\b(bot[ií]n|botines)\b", re.IGNORECASE)
ZAPATILLA_RE = re.compile(r"\b(zapatillas?|sneakers?|shoes?|calzado|running\s+shoe)\b", re.IGNORECASE)
INDUMENTARIA_RE = re.compile(
    r"\b(remeras?|camisetas?|chombas?|buzos?|hoodies?|sweaters?|camperas?|chalecos?|"
    r"pantal[oó]n(?:es)?|joggers?|jeans?|shorts?|bermudas?|calzas?|tops?|mallas?|"
    r"conjuntos?|musculosas?|camisas?|polleras?|vestidos?|botas?|borcegos?)\b",
    re.IGNORECASE,
)

TRIMMERS_RE = re.compile(
    r"\b(trimmer|cortadora\s+de\s+pelo|cortapelo|corta\s+pelo|cortabarba|cortacabello|"
    r"afeitadora|patillera|barbero|wmark|kemei|vgr)\b",
    re.IGNORECASE,
)

MARCAS_TOP_DEPORTE = (
    "adidas", "nike", "puma", "under armour", "vans", "salomon",
)

MARCAS_RESTO_DEPORTE = (
    "asics", "reebok", "new balance", "fila", "converse",
    "mizuno", "saucony", "olympikus", "kappa", "le coq", "umbro",
    "diadora", "jordan", "skechers", "dc shoes", "lotto",
    "merrell", "timberland", "hush puppies", "caterpillar", "on",
    "dr. martens", "dr martens", "kickers",
)


def _tiene_marca(texto, marcas):
    t = (texto or "").lower()
    return any(re.search(rf"\b{re.escape(m)}\b", t) for m in marcas)


def pesos(x):
    return f"${round(x):,.0f}".replace(",", ".")


def parsear_precio_ar(texto):
    if texto is None:
        return 0
    if isinstance(texto, (int, float)):
        return int(round(texto))
    limpio = re.sub(r"[^\d,.]", "", str(texto).strip())
    if not limpio:
        return 0
    if "," in limpio and "." in limpio:
        if limpio.rfind(",") > limpio.rfind("."):
            limpio = limpio.replace(".", "").replace(",", ".")
        else:
            limpio = limpio.replace(",", "")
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


def _slug_tienda(nombre):
    return re.sub(r"[^A-Z0-9]", "", nombre.upper())


def _slug_url(texto):
    s = re.sub(r"[^a-z0-9]+", "-", str(texto or "").lower()).strip("-")
    return s


def _quote_url(url):
    try:
        parts = urllib.parse.urlsplit(url)
        path = urllib.parse.quote(urllib.parse.unquote(parts.path), safe="/:@")
        return urllib.parse.urlunsplit((parts.scheme, parts.netloc, path, parts.query, parts.fragment))
    except Exception:
        return url


def _unwrap_img_bidcom(src):
    if not src:
        return None
    if "images.bidcom.com.ar/resize" in src and "src=" in src:
        try:
            qs = urllib.parse.parse_qs(urllib.parse.urlsplit(src).query)
            if qs.get("src"):
                return qs["src"][0]
        except Exception:
            pass
    return src


def _es_bloqueo_waf(status_code, text=""):
    if status_code in (202, 403, 429):
        return True
    if text and len(text) < 25_000 and WAF_RE.search(text):
        return True
    return False


def _talle_solo_ninos(titulo):
    m = re.findall(r"\b(?:talle|t|eu|ar)\s*(\d{2})\b", titulo, re.IGNORECASE)
    if not m:
        return False
    nums = [int(x) for x in m if 15 <= int(x) <= 49]
    return bool(nums) and max(nums) <= 34


def _es_excluido(titulo, url="", categoria=""):
    blob = f"{titulo} {url} {categoria}"
    if KIDS_RE.search(blob) or EXCLUIR_GLOBAL_RE.search(blob):
        return True
    if _talle_solo_ninos(titulo):
        return True
    return False


# ==============================================================================
# PARSERS POR TIENDA
# ==============================================================================
def _scrapear_megatone(session, tienda):
    base = tienda["url"].rstrip("/")
    slug_t = _slug_tienda(tienda["nombre"])
    productos = []
    vistos_links = set()

    for idx, ruta in enumerate(tienda.get("rutas", [])):
        if idx > 0:
            time.sleep(PAUSA_REQ)
        url = f"{base}{ruta}"
        try:
            r = session.get(url, headers=HEADERS_HTML, timeout=TIMEOUT_REQ)
            if _es_bloqueo_waf(r.status_code, r.text):
                print(f"   ⚠️ {tienda['nombre']}: bloqueo WAF/HTTP {r.status_code} en {ruta} — corto tienda", flush=True)
                return productos, True
            if r.status_code != 200:
                continue
        except requests.RequestException as e:
            msg_e = str(e)
            print(f"   ⚠️ {tienda['nombre']}: error red en {ruta}: {e}", flush=True)
            if any(k in msg_e for k in ("Connection refused", "NewConnectionError", "Name or service not known", "Failed to establish")):
                print(f"   ⚠️ {tienda['nombre']}: host sin acceso — corto tienda rápido.", flush=True)
                return productos, True
            continue

        soup = BeautifulSoup(r.text, "html.parser")
        cards = soup.select('a.CajaProductoGrilla[href*="/producto/"]')
        for card in cards:
            texto_low = card.get_text(" ", strip=True).lower()
            if any(s in texto_low for s in ("sin stock", "agotado", "no disponible")):
                continue

            href_raw = (card.get("href") or "").strip()
            href_clean = href_raw.split("?")[0]
            link = urllib.parse.urljoin(base + "/", href_clean)
            if link in vistos_links:
                continue

            sku = ""
            titulo = ""
            precio = 0

            # 1. Intentar JSON embebido en img.agregarCarritoBtn[onclick]
            btn = card.select_one("img.agregarCarritoBtn[onclick]")
            if btn:
                oc = btn.get("onclick") or ""
                m_json = re.search(r"(\{.*\})\s*\)", oc)
                if m_json:
                    try:
                        payload = json.loads(m_json.group(1))
                        sku = str(payload.get("sku") or "").strip()
                        titulo = html.unescape(str(payload.get("nombre") or "").strip())
                        precio = parsear_precio_ar(((payload.get("precios") or {}).get("web") or {}).get("promocional"))
                    except Exception:
                        pass

            # 2. Fallback a gtmClickProductoListado(...) en el <a>
            if not (titulo and precio):
                oc_a = card.get("onclick") or ""
                m_gtm = re.search(
                    r"gtmClickProductoListado\(\s*'([^']*)'\s*,\s*\d+\s*,\s*([\d\.]+)\s*,\s*'([^']*)'",
                    oc_a,
                )
                if m_gtm:
                    sku = sku or m_gtm.group(1).strip()
                    precio = precio or parsear_precio_ar(m_gtm.group(2))
                    titulo = titulo or html.unescape(m_gtm.group(3).strip())

            h3 = card.select_one("h3.TituloListado, h3")
            if h3:
                h3_txt = html.unescape(h3.get_text(" ", strip=True))
                if h3_txt and (not titulo or len(h3_txt) > len(titulo)):
                    titulo = h3_txt

            if not precio:
                p_el = card.select_one(".PrecioFinal, .precioFinal, .PrecioOferta")
                if p_el:
                    precio = parsear_precio_ar(p_el.get_text())

            if not titulo or precio < PRECIO_MINIMO_ARS:
                continue

            precio_lista = precio
            tachado_el = card.select_one(".PrecioTachado")
            if tachado_el:
                pl = parsear_precio_ar(tachado_el.get_text())
                if pl > precio:
                    precio_lista = pl

            img_el = card.select_one("img.imagenListado, article img")
            imagen = None
            if img_el:
                raw = (img_el.get("data-src") or img_el.get("src") or "").strip()
                if raw and not raw.startswith("data:") and "placeholder" not in raw.lower():
                    imagen = urllib.parse.urljoin(base + "/", raw)

            vistos_links.add(link)
            pid = sku or hashlib.md5(link.encode("utf-8")).hexdigest()[:12]
            desc = round(((precio_lista - precio) / precio_lista) * 100) if precio_lista > precio else 0

            productos.append({
                "uid": f"HTML_{slug_t}_{pid}",
                "tienda": tienda["nombre"],
                "titulo": titulo,
                "precio": precio,
                "precio_lista": precio_lista,
                "descuento": desc,
                "link": link,
                "imagen": imagen,
                "categoria": ruta,
            })

    return productos, False


def _scrapear_gadnic(session, tienda):
    base = tienda["url"].rstrip("/")
    slug_t = _slug_tienda(tienda["nombre"])
    productos = []
    vistos_ids = set()

    for idx, ruta in enumerate(tienda.get("rutas", [])):
        if idx > 0:
            time.sleep(PAUSA_REQ)
        url = f"{base}{ruta}"
        try:
            r = session.get(url, headers=HEADERS_HTML, timeout=TIMEOUT_REQ)
            if _es_bloqueo_waf(r.status_code, r.text):
                print(f"   ⚠️ {tienda['nombre']}: bloqueo WAF/HTTP {r.status_code} en {ruta} — corto tienda", flush=True)
                return productos, True
            if r.status_code != 200:
                continue
        except requests.RequestException as e:
            print(f"   ⚠️ {tienda['nombre']}: error red en {ruta}: {e}", flush=True)
            continue

        # Mapa auxiliar desde dataLayer
        dl_map = {}
        m_dl = re.search(r"dataLayer\s*=\s*(\[\{.*?\}\]);", r.text, re.S)
        if m_dl:
            try:
                dl_obj = json.loads(m_dl.group(1))
                for entry in dl_obj:
                    for it in entry.get("id-skus") or []:
                        if isinstance(it, dict) and it.get("id"):
                            dl_map[str(it["id"]).strip().upper()] = it
            except Exception:
                pass

        soup = BeautifulSoup(r.text, "html.parser")
        bloques_precio = soup.select(".container-precio-card-listado")
        for bp in bloques_precio:
            # Subir hasta encontrar el contenedor de card con título h3
            card = bp
            link_tag = None
            for _ in range(7):
                if card is None:
                    break
                if card.name == "a" and card.get("href"):
                    link_tag = card
                if card.find("h3") and (card.select_one(".codigo-producto") or link_tag or card.find_parent("a", href=True)):
                    if link_tag is None:
                        parent_a = card.find_parent("a", href=True)
                        if parent_a:
                            link_tag = parent_a
                    break
                card = card.parent

            if card is None:
                continue

            texto_low = card.get_text(" ", strip=True).lower()
            if any(s in texto_low for s in ("sin stock", "agotado", "preventa")):
                continue

            sku = ""
            cod_el = card.select_one(".codigo-producto")
            if cod_el:
                m_sku = re.search(r"COD\.\s*([A-Z0-9_\-]+)", cod_el.get_text(" ", strip=True), re.I)
                if m_sku:
                    sku = m_sku.group(1).strip().upper()

            dl_info = dl_map.get(sku, {})
            h3 = card.find("h3")
            titulo = html.unescape(h3.get_text(" ", strip=True)) if h3 else html.unescape(str(dl_info.get("name") or "").strip())
            if not titulo or len(titulo) < 4:
                continue

            precio = 0
            p_el = bp.select_one(".txt-22")
            if p_el:
                precio = parsear_precio_ar(p_el.get_text())
            if not precio and dl_info.get("item_price"):
                precio = parsear_precio_ar(dl_info.get("item_price"))
            if precio < PRECIO_MINIMO_ARS:
                continue

            precio_lista = precio
            pl_el = card.select_one(".precio-anterior span, .precio-anterior")
            if pl_el:
                pl = parsear_precio_ar(pl_el.get_text())
                if pl > precio:
                    precio_lista = pl

            link = ""
            if link_tag and link_tag.get("href"):
                link = urllib.parse.urljoin(base + "/", link_tag.get("href").strip())
            elif card.select_one("a[href]"):
                link = urllib.parse.urljoin(base + "/", card.select_one("a[href]").get("href").strip())
            elif dl_info.get("url"):
                link = str(dl_info["url"]).strip()

            if not link:
                continue

            pid = sku or hashlib.md5(link.encode("utf-8")).hexdigest()[:12]
            if pid in vistos_ids:
                continue
            vistos_ids.add(pid)

            imagen = dl_info.get("image")
            if not imagen:
                img_el = card.select_one("img[src]")
                if img_el:
                    src = (img_el.get("data-src") or img_el.get("src") or "").strip()
                    if src and "estrellas" not in src.lower() and "rate-" not in src.lower() and not src.startswith("data:"):
                        imagen = _unwrap_img_bidcom(urllib.parse.urljoin(base + "/", src))

            desc = round(((precio_lista - precio) / precio_lista) * 100) if precio_lista > precio else 0

            productos.append({
                "uid": f"HTML_{slug_t}_{pid}",
                "tienda": tienda["nombre"],
                "titulo": titulo,
                "precio": precio,
                "precio_lista": precio_lista,
                "descuento": desc,
                "link": link,
                "imagen": imagen,
                "categoria": ruta,
            })

    return productos, False


def _extraer_productos_personal_json(texto_html):
    """Extrae objetos de producto JSON embebidos en el HTML SSR de Tienda Personal."""
    decoder = json.JSONDecoder()
    objs = []
    # Buscar tanto texto sin escapar como escapes JSON (si vinieran en string)
    candidatos_texto = [texto_html]
    if '\\"familySlugNew\\"' in texto_html:
        candidatos_texto.append(texto_html.replace('\\"', '"'))

    for fuente in candidatos_texto:
        pos = 0
        while True:
            idx = fuente.find('{"id":"', pos)
            if idx == -1:
                break
            pos = idx + 7
            # Filtro rápido antes de decodificar
            ventana = fuente[idx:idx + 2500]
            if '"familySlugNew"' not in ventana or '"price"' not in ventana:
                continue
            try:
                obj, _ = decoder.raw_decode(fuente, idx)
            except Exception:
                continue
            if isinstance(obj, dict) and obj.get("name") and obj.get("price") and (obj.get("familySlugNew") or obj.get("slug")):
                objs.append(obj)
        if objs:
            break
    return objs


def _scrapear_personal(session, tienda):
    base = tienda["url"].rstrip("/")
    slug_t = _slug_tienda(tienda["nombre"])
    productos = []
    vistos_ids = set()

    for idx, ruta in enumerate(tienda.get("rutas", [])):
        if idx > 0:
            time.sleep(PAUSA_REQ)
        url = f"{base}{ruta}"
        try:
            r = session.get(url, headers=HEADERS_HTML, timeout=TIMEOUT_REQ)
            if _es_bloqueo_waf(r.status_code, r.text):
                print(f"   ⚠️ {tienda['nombre']}: bloqueo WAF/HTTP {r.status_code} en {ruta} — corto tienda", flush=True)
                return productos, True
            if r.status_code != 200:
                continue
        except requests.RequestException as e:
            print(f"   ⚠️ {tienda['nombre']}: error red en {ruta}: {e}", flush=True)
            continue

        objs = _extraer_productos_personal_json(r.text)
        for obj in objs:
            if obj.get("inStock") is False or obj.get("hasStock") is False:
                continue
            pid = str(obj.get("id") or obj.get("slug") or "").strip()
            if not pid or pid in vistos_ids:
                continue

            titulo = html.unescape(str(obj.get("name") or "").strip())
            precio = parsear_precio_ar(obj.get("price"))
            if not titulo or precio < PRECIO_MINIMO_ARS:
                continue
            full_price = parsear_precio_ar(obj.get("fullPrice"))
            precio_lista = max(precio, full_price)
            desc = round(((precio_lista - precio) / precio_lista) * 100) if precio_lista > precio else 0

            cat_slug = _slug_url(obj.get("category") or "celulares")
            brand_slug = _slug_url(obj.get("brand") or "")
            fam_slug = str(obj.get("familySlugNew") or obj.get("slug") or "").strip()
            if brand_slug and fam_slug:
                link = f"{base}/tienda/{cat_slug}/{brand_slug}/{fam_slug}/f"
            elif fam_slug:
                link = f"{base}/tienda/{cat_slug}/{fam_slug}/f"
            else:
                link = url

            img_obj = obj.get("img")
            imagen = img_obj.get("url") if isinstance(img_obj, dict) else None
            vistos_ids.add(pid)

            partes_spec = [
                str(obj.get(k) or "").strip()
                for k in ("storage", "internalStorage", "deviceStorage", "processor", "screenType", "screenSize", "mainCamera")
                if obj.get(k)
            ]
            productos.append({
                "uid": f"HTML_{slug_t}_{pid}",
                "tienda": tienda["nombre"],
                "titulo": titulo,
                "precio": precio,
                "precio_lista": precio_lista,
                "descuento": desc,
                "link": link,
                "imagen": imagen,
                "categoria": str(obj.get("category") or ruta),
                "descripcion": " | ".join(partes_spec),
            })

    _enriquecer_desc_celulares_html(session, productos, max_fetches=15)
    return productos, False


def _buscar_lista_productos_claro(obj):
    if isinstance(obj, dict):
        if "products" in obj and isinstance(obj["products"], list) and obj["products"]:
            first = obj["products"][0]
            if isinstance(first, dict) and ("offer_price" in first or "display_price" in first) and "sku" in first:
                return obj["products"]
        for v in obj.values():
            res = _buscar_lista_productos_claro(v)
            if res:
                return res
    elif isinstance(obj, list):
        for v in obj:
            res = _buscar_lista_productos_claro(v)
            if res:
                return res
    return []


def _scrapear_claro(session, tienda):
    base = tienda["url"].rstrip("/")
    slug_t = _slug_tienda(tienda["nombre"])
    productos = []
    vistos_sku = set()

    for idx, ruta in enumerate(tienda.get("rutas", [])):
        if idx > 0:
            time.sleep(PAUSA_REQ)
        url = f"{base}{ruta}"
        try:
            r = session.get(url, headers=HEADERS_HTML, timeout=TIMEOUT_REQ)
            if _es_bloqueo_waf(r.status_code, r.text):
                print(f"   ⚠️ {tienda['nombre']}: bloqueo WAF/HTTP {r.status_code} en {ruta} — corto tienda", flush=True)
                return productos, True
            if r.status_code != 200:
                continue
        except requests.RequestException as e:
            print(f"   ⚠️ {tienda['nombre']}: error red en {ruta}: {e}", flush=True)
            continue

        m_next = re.search(r'<script[^>]*id="__NEXT_DATA__"[^>]*>(.*?)</script>', r.text, re.S)
        if not m_next:
            continue
        try:
            nd = json.loads(m_next.group(1))
        except Exception:
            continue

        items = _buscar_lista_productos_claro(nd)
        for p in items:
            if not isinstance(p, dict):
                continue
            if p.get("in_stock") == 0 or p.get("in_stock") is False:
                continue
            sku = str(p.get("sku") or p.get("parent_sku") or "").strip()
            if not sku or sku in vistos_sku:
                continue

            titulo = html.unescape(str(p.get("itemTitle") or p.get("title") or "").strip())
            precio = parsear_precio_ar((p.get("offer_price") or {}).get("amount"))
            if not titulo or precio < PRECIO_MINIMO_ARS:
                continue
            display = parsear_precio_ar((p.get("display_price") or {}).get("amount"))
            precio_lista = max(precio, display)
            desc = round(((precio_lista - precio) / precio_lista) * 100) if precio_lista > precio else 0

            seo_url = str(p.get("seo_url") or p.get("seoUrl") or "").strip()
            if not seo_url:
                continue
            link = urllib.parse.urljoin(base + "/", seo_url.split("?")[0])

            raw_img = str(p.get("full_image") or p.get("thumbnail") or "").strip()
            imagen = urllib.parse.urljoin(base + "/", raw_img) if raw_img else None
            vistos_sku.add(sku)

            productos.append({
                "uid": f"HTML_{slug_t}_{sku}",
                "tienda": tienda["nombre"],
                "titulo": titulo,
                "precio": precio,
                "precio_lista": precio_lista,
                "descuento": desc,
                "link": link,
                "imagen": imagen,
                "categoria": str(p.get("category") or ruta),
            })

    _enriquecer_desc_celulares_html(session, productos, max_fetches=12)
    return productos, False


def _scrapear_drean(session, tienda):
    base = tienda["url"].rstrip("/")
    slug_t = _slug_tienda(tienda["nombre"])
    pausa = float(tienda.get("pausa_req", 10.0))
    productos = []
    vistos_links = set()

    rutas = tienda.get("rutas", [])
    for idx, ruta in enumerate(rutas):
        if idx > 0:
            time.sleep(pausa)
        url = f"{base}{ruta}"
        try:
            r = session.get(url, headers=HEADERS_HTML, timeout=TIMEOUT_REQ)
            if _es_bloqueo_waf(r.status_code, r.text):
                print(f"   ⚠️ {tienda['nombre']}: bloqueo WAF/HTTP {r.status_code} en {ruta} — corto tienda", flush=True)
                return productos, True
            if r.status_code != 200:
                continue
        except requests.RequestException as e:
            print(f"   ⚠️ {tienda['nombre']}: error red en {ruta}: {e}", flush=True)
            continue

        soup = BeautifulSoup(r.text, "html.parser")
        name_links = soup.select("a.product__list--name[href]")
        for a in name_links:
            link = urllib.parse.urljoin(base + "/", (a.get("href") or "").strip())
            if link in vistos_links:
                continue
            titulo = html.unescape(a.get_text(" ", strip=True))
            if not titulo or len(titulo) < 4:
                continue

            # Buscar el bloque contenedor de producto con .product__listing--price
            card = a.find_parent("li")
            if card is None or not card.select_one(".product__listing--price, .navBarPrice"):
                cur = a.parent
                for _ in range(5):
                    if cur is None:
                        break
                    if cur.select_one(".product__listing--price, .navBarPrice"):
                        card = cur
                        break
                    cur = cur.parent
            if card is None:
                continue

            texto_low = card.get_text(" ", strip=True).lower()
            if any(s in texto_low for s in ("sin stock", "agotado", "out of stock")):
                continue

            price_zone = card.select_one(".product__listing--price") or card
            # Leer únicamente .navBarPrice (excluir .quotas-box / .quotas-list-box para no tomar el valor de la cuota)
            nav_prices = [el.get_text(" ", strip=True) for el in price_zone.select(".navBarPrice")]
            valores = []
            for txt_p in nav_prices:
                if "cuota" in txt_p.lower():
                    continue
                for pv in re.findall(r"\$\s*([\d\.,]+)", txt_p):
                    val = parsear_precio_ar(pv)
                    if val >= 10_000:
                        valores.append(val)
            valores = sorted(set(valores))
            if not valores:
                continue
            precio = valores[0]
            precio_lista = valores[-1] if len(valores) > 1 else precio
            desc = round(((precio_lista - precio) / precio_lista) * 100) if precio_lista > precio else 0

            img_el = card.select_one("img[src]")
            imagen = None
            if img_el:
                raw_img = (img_el.get("data-src") or img_el.get("src") or "").strip()
                if raw_img and not raw_img.startswith("data:") and "payway" not in raw_img.lower():
                    imagen = urllib.parse.urljoin(base + "/", raw_img)

            vistos_links.add(link)
            pid = hashlib.md5(link.encode("utf-8")).hexdigest()[:12]

            productos.append({
                "uid": f"HTML_{slug_t}_{pid}",
                "tienda": tienda["nombre"],
                "titulo": titulo,
                "precio": precio,
                "precio_lista": precio_lista,
                "descuento": desc,
                "link": link,
                "imagen": imagen,
                "categoria": ruta,
            })

    return productos, False


def _scrapear_montagne(session, tienda):
    base = tienda["url"].rstrip("/")
    slug_t = _slug_tienda(tienda["nombre"])
    productos = []
    vistos_links = set()

    for idx, ruta in enumerate(tienda.get("rutas", [])):
        if idx > 0:
            time.sleep(PAUSA_REQ)
        url = f"{base}{ruta}"
        try:
            r = session.get(url, headers=HEADERS_HTML, timeout=TIMEOUT_REQ)
            if _es_bloqueo_waf(r.status_code, r.text):
                print(f"   ⚠️ {tienda['nombre']}: bloqueo WAF/HTTP {r.status_code} en {ruta} — corto tienda", flush=True)
                return productos, True
            if r.status_code != 200:
                continue
        except requests.RequestException as e:
            print(f"   ⚠️ {tienda['nombre']}: error red en {ruta}: {e}", flush=True)
            continue

        soup = BeautifulSoup(r.text, "html.parser")
        cards = soup.select("div.product-list")
        for card in cards:
            texto_low = card.get_text(" ", strip=True).lower()
            if any(s in texto_low for s in ("sin stock", "agotado")):
                continue

            link_el = card.select_one('a[href*="/producto/"]')
            if not link_el:
                continue
            link = urllib.parse.urljoin(base + "/", (link_el.get("href") or "").strip())
            if link in vistos_links:
                continue

            titulo = html.unescape((link_el.get("title") or "").strip())
            if not titulo:
                t_div = card.select_one(".product-list-info-title div")
                t_h3 = card.select_one(".product-list-info-title h3")
                partes = [
                    t_div.get_text(" ", strip=True) if t_div else "",
                    t_h3.get_text(" ", strip=True) if t_h3 else "",
                ]
                titulo = html.unescape(" ".join(p for p in partes if p).strip())
            if not titulo or len(titulo) < 4:
                continue

            offer_el = card.select_one(".price-offer")
            reg_el = card.select_one(".price-regular, .price-old")

            precio_offer = parsear_precio_ar(offer_el.get_text()) if offer_el else 0
            precio_reg = parsear_precio_ar(reg_el.get_text()) if reg_el else 0

            if precio_offer >= PRECIO_MINIMO_ARS:
                precio = precio_offer
                precio_lista = max(precio, precio_reg)
            elif precio_reg >= PRECIO_MINIMO_ARS:
                precio = precio_reg
                precio_lista = precio
            else:
                continue

            desc = round(((precio_lista - precio) / precio_lista) * 100) if precio_lista > precio else 0

            imagen = None
            img_el = card.select_one("img[data-src], img[src]")
            if img_el:
                raw_img = (img_el.get("data-src") or img_el.get("src") or "").strip()
                if raw_img and not raw_img.startswith("data:"):
                    imagen = urllib.parse.urljoin(base + "/", raw_img)
            if not imagen:
                swatch = card.select_one("a[data-img]")
                if swatch:
                    imagen = urllib.parse.urljoin(base + "/", swatch.get("data-img").strip())

            vistos_links.add(link)
            pid = hashlib.md5(link.encode("utf-8")).hexdigest()[:12]

            productos.append({
                "uid": f"HTML_{slug_t}_{pid}",
                "tienda": tienda["nombre"],
                "titulo": titulo,
                "precio": precio,
                "precio_lista": precio_lista,
                "descuento": desc,
                "link": link,
                "imagen": imagen,
                "categoria": ruta,
            })

    return productos, False


def _scrapear_grimoldi_api(session, tienda):
    """Consume /Product/GetArticuloBuscado sin enviar el parámetro 'skip' (respeta robots.txt)."""
    base = tienda["url"].rstrip("/")
    slug_t = _slug_tienda(tienda["nombre"])
    solo_marcas = [m.lower() for m in (tienda.get("solo_marcas") or [])]
    excluir_marcas = [m.lower() for m in (tienda.get("excluir_marcas") or [])]
    productos = []
    vistos_cod = set()

    for idx, q in enumerate(tienda.get("queries", [])):
        if idx > 0:
            time.sleep(0.8)
        try:
            r = session.get(
                f"{base}/Product/GetArticuloBuscado",
                params={"query": q, "take": "50"},
                headers=HEADERS_JSON,
                timeout=TIMEOUT_REQ,
            )
            if _es_bloqueo_waf(r.status_code, r.text):
                print(f"   ⚠️ {tienda['nombre']}: bloqueo WAF/HTTP {r.status_code} en q={q} — corto tienda", flush=True)
                return productos, True
            if r.status_code != 200:
                continue
            data = r.json()
        except Exception as e:
            print(f"   ⚠️ {tienda['nombre']}: error API q={q}: {e}", flush=True)
            continue

        for it in data.get("items") or []:
            if not isinstance(it, dict):
                continue
            stock = it.get("stock")
            # GetArticuloBuscado devuelve stock=0 fijo como placeholder aunque el producto esté disponible
            if stock is False or (isinstance(stock, (int, float)) and not isinstance(stock, bool) and stock < 0):
                continue

            genero = str(it.get("genero") or "").lower()
            if re.search(r"ni[ñn]|kid|junior|infantil|beb", genero):
                continue

            marca = str(it.get("marca") or "").strip()
            marca_low = marca.lower()
            if solo_marcas and not any(sm in marca_low for sm in solo_marcas):
                continue
            if excluir_marcas and any(em in marca_low for em in excluir_marcas):
                continue

            cod = str(it.get("codigo") or "").strip()
            if not cod or cod in vistos_cod:
                continue

            nombre = html.unescape(str(it.get("nombre") or "").strip())
            cat = html.unescape(str(it.get("categoria") or "").strip())
            if not nombre:
                continue

            partes_tit = []
            if cat and cat.lower() not in nombre.lower():
                partes_tit.append(cat)
            if marca and marca.lower() not in nombre.lower() and marca.lower() not in cat.lower():
                partes_tit.append(marca)
            partes_tit.append(nombre)
            titulo = " ".join(partes_tit).strip()

            precio = parsear_precio_ar(it.get("precioActual"))
            if precio < PRECIO_MINIMO_ARS:
                continue
            precio_ant = parsear_precio_ar(it.get("precioAnterior"))
            precio_lista = max(precio, precio_ant)
            desc = round(((precio_lista - precio) / precio_lista) * 100) if precio_lista > precio else 0

            raw_url = str(it.get("urlPaginaSugerida") or "").strip()
            if raw_url:
                link = _quote_url(urllib.parse.urljoin(base + "/", raw_url))
            else:
                link = _quote_url(f"{base}/product/detail/{cod}")

            imagen = str(it.get("urlImagenPD") or "").strip() or None
            vistos_cod.add(cod)

            productos.append({
                "uid": f"HTML_{slug_t}_{re.sub(r'[^A-Za-z0-9]+', '_', cod)}",
                "tienda": tienda["nombre"],
                "titulo": titulo,
                "precio": precio,
                "precio_lista": precio_lista,
                "descuento": desc,
                "link": link,
                "imagen": imagen,
                "categoria": cat or q,
            })

    return productos, False


# ==============================================================================
# EVALUACIÓN Y ALERTAS
# ==============================================================================
def _es_kids_item(titulo, url="", categoria=""):
    blob = f"{titulo} {url} {categoria}"
    return bool(KIDS_RE.search(blob) or _talle_solo_ninos(titulo))


def evaluar_producto(item, rubro, previo_ult):
    titulo = item["titulo"]
    precio = item["precio"]
    desc = item["descuento"]
    url = item.get("link", "")
    cat = item.get("categoria", "")

    if EXCLUIR_GLOBAL_RE.search(f"{titulo} {url} {cat}"):
        return False, "", 0
    if _es_kids_item(titulo, url, cat):
        if desc > 80:
            return True, f"KIDS -{desc}%", desc + 5
        return False, "", 0

    caida_hist = round(((previo_ult - precio) / previo_ult) * 100) if (previo_ult and previo_ult > precio) else 0
    t_low = titulo.lower()

    es_acc_electro_grande = bool(re.search(
        r"\b(?:carrito|soporte|base\s+(?:extensible|con\s+ruedas|para|m[oó]vil|ajustable)|"
        r"ruedas?|tapa|manguera|estante|para\s+(?:heladera|lavarropas|freezer|aire|tv|televisor|monitor|notebook|celular))\b",
        t_low,
    ))

    # Ferbi reacondicionados: exige >=50% OFF + excluye modelos muy viejos + debe cumplir filtros del bot
    if item.get("tienda") == "Ferbi" and item.get("reacondicionado"):
        if re.search(
            r"\b(iphone\s*(?:6|7|8|x|xr|xs|11|se)\b|"
            r"galaxy\s*(?:s[89]|s10|s20|s21|a0[1-4]|a1[0-3]|a2[0-3]|a3[0-2]|a5[0-2]|j\d)\b|"
            r"moto\s*(?:g[1-9]\b|g10|g20|g22|g3[0-2]|g4[12]|g5[12]|e[1-7]\b|e13|e2[02]|e32|e40)|"
            r"redmi\s*(?:[789]\b|10\b|a[1-3]))\b",
            t_low,
        ):
            return False, "", 0
        if desc < 50:
            return False, "", 0
        if TIENE_CORE and core is not None:
            titulo_limpio = re.sub(r"\b(reacondicionad[oa]|usad[oa]|seminuev[oa]|grado\s*[abc]|aceptable|como\s+nuevo|re\s*bueno|bueno)\b", " ", titulo, flags=re.IGNORECASE)
            titulo_limpio = re.sub(r"\s+", " ", titulo_limpio).strip()
            extra_ctx = f"{cat} {item.get('descripcion', '')}".strip()
            tag_f = core.detectar_precio_target(titulo_limpio, precio, extra_ctx)
            if tag_f:
                return True, f"FERBI REACOND -{desc}% | {tag_f}", 135 + desc
        return False, "", 0

    # Regla universal cross-rubro: monitores, TVs, celus, bicis, etc. se detectan en CUALQUIER tienda
    # Incluye descripción/características de celulares cuando están disponibles
    if not EXCLUIR_ELECTRO_RE.search(t_low) and not es_acc_electro_grande and TIENE_CORE and core is not None:
        extra_ctx = f"{cat} {item.get('descripcion', '')}".strip()
        tag_target = core.detectar_precio_target(titulo, precio, extra_ctx)
        if tag_target:
            return True, f"TARGET: {tag_target}", 120 + desc
        core.registrar_casi_tope(item.get("tienda", ""), titulo, precio, extra_ctx)

    # Colchones / sommiers: SOLO por parámetros objetivo, nunca por % inflado
    if (
        re.search(r"\b(colch[oó]n(?:es)?|sommier|cama\s+con\s+carro)\b", t_low)
        or item.get("tienda") in ("Springwall", "Piero", "Suavestar", "Calm", "Cannon")
    ):
        return False, "", 0

    if rubro == "deportes":
        if BOTIN_RE.search(titulo):
            if desc >= 66 or caida_hist >= 35:
                return True, f"BOTIN -{max(desc, caida_hist)}%", max(desc, caida_hist) + 5
            return False, "", 0
        if ACCESORIOS_DEP_RE.search(titulo):
            if desc >= 75 or caida_hist >= 40:
                return True, f"ACCESORIO -{max(desc, caida_hist)}%", max(desc, caida_hist)
            return False, "", 0
        es_nike = _tiene_marca(t_low, ("nike",))
        es_top = _tiene_marca(t_low, MARCAS_TOP_DEPORTE)
        es_resto = _tiene_marca(t_low, MARCAS_RESTO_DEPORTE)
        es_topper = _tiene_marca(t_low, ("topper",))
        if ZAPATILLA_RE.search(titulo):
            if es_nike and (precio < 65_000 or desc >= 60):
                return True, ("ZAPA NIKE < $65k" if precio < 65_000 else f"ZAPA NIKE -{desc}%"), max(desc, 65 if precio < 65_000 else 0) + 20
            if es_top and (precio < 50_000 or (desc >= 60 and (precio <= 100_000 or desc >= 70))):
                return True, ("ZAPA TOP < $50k" if precio < 50_000 else f"ZAPA TOP -{desc}%"), max(desc, 62 if precio < 50_000 else 0) + 15
            if es_resto and precio <= 100_000 and (precio < 30_000 or desc >= 60):
                return True, ("ZAPA < $30k" if precio < 30_000 else f"ZAPA -{desc}%"), max(desc, 60 if precio < 30_000 else 0) + 10
            if es_topper and (precio < 25_000 or desc >= 65):
                return True, ("ZAPA TOPPER < $25k" if precio < 25_000 else f"ZAPA TOPPER -{desc}%"), max(desc, caida_hist) + 5
            if not (es_nike or es_top or es_resto or es_topper) and desc >= 75:
                return True, f"ZAPA -{desc}%", desc
            if caida_hist >= 35:
                return True, f"ZAPA -{caida_hist}% hist", caida_hist
            return False, "", 0
        if INDUMENTARIA_RE.search(titulo):
            if es_top and (desc >= 66 or caida_hist >= 35):
                return True, f"INDUMENTARIA TOP -{max(desc, caida_hist)}%", max(desc, caida_hist) + 10
            if not es_top and (desc >= 70 or caida_hist >= 35):
                return True, f"INDUMENTARIA -{max(desc, caida_hist)}%", max(desc, caida_hist)
            return False, "", 0
        if desc >= 75 or caida_hist >= 40:
            return True, f"OFERTA -{max(desc, caida_hist)}%", max(desc, caida_hist)
        return False, "", 0

    if rubro == "outdoor":
        if ACCESORIOS_DEP_RE.search(titulo):
            if desc >= 75 or caida_hist >= 40:
                return True, f"ACCESORIO -{max(desc, caida_hist)}%", max(desc, caida_hist)
            return False, "", 0
        if precio < 15_000:
            return False, "", 0
        if desc >= 55 or caida_hist >= 30:
            return True, f"OUTDOOR -{max(desc, caida_hist)}%", max(desc, caida_hist)
        return False, "", 0

    if rubro == "coleccionables":
        if TIENE_CORE and core is not None:
            if getattr(core, "EXCLUIR_COLECCIONABLE_RE", None) and core.EXCLUIR_COLECCIONABLE_RE.search(titulo):
                return False, "", 0
            tag_col = core.detectar_coleccionable_target(titulo, precio)
            if tag_col:
                return True, f"TARGET: {tag_col}", 130 + desc
            if hasattr(core, "coleccionable_supera_tope_linea") and core.coleccionable_supera_tope_linea(titulo, precio):
                return False, "", 0
        if re.search(
            r"\b(bootleg|replica|réplica|alternativo|impreso\s*3d|impresion\s*3d|impresión\s*3d|"
            r"generico|genérico|sin\s+caja|llavero|keychain|pocket\s+pop|protector|funda|"
            r"acrilico|acrílico|base\s+sola|bases?|peanas?|stands?|soportes?|expositores?|"
            r"accesorios?|diorama\s+vacio|para\s+figuras?|repuestos?|sticker|poster|póster|taza)\b",
            titulo,
            re.IGNORECASE,
        ):
            return False, "", 0
        es_marca_col = bool(
            (TIENE_CORE and core is not None and getattr(core, "MARCAS_COLECCIONABLES_PREMIUM_RE", None) and core.MARCAS_COLECCIONABLES_PREMIUM_RE.search(titulo))
            or re.search(
                r"\b(bandai|banpresto|funko|mcfarlane|blokees|iron\s*studios|minico|ichibansho|"
                r"s\.?h\.?\s*figuarts|hasbro|neca|hot\s*toys|mezco|super\s*7|jada\s*toys|"
                r"marvel\s*legends|black\s*series|tamashii|good\s*smile|nendoroid|figma|kotobukiya|jakks|"
                r"transformers|takara|playmobil|domez|jazwares)\b",
                titulo,
                re.IGNORECASE,
            )
        )
        if (desc >= 65 or caida_hist >= 45) and es_marca_col:
            return True, f"FIGURA -{max(desc, caida_hist)}%", 100 + max(desc, caida_hist)
        return False, "", 0

    # Rubro electro
    if EXCLUIR_ELECTRO_RE.search(t_low):
        return False, "", 0

    if not es_acc_electro_grande and TIENE_CORE and core is not None:
        try:
            if core.es_relacion_calidad_precio_absurda(titulo, precio):
                return False, "", 0
        except Exception:
            pass

    # Categorías grandes con tope estricto: NO pasan solo por % OFF inflado
    if CATEGORIAS_CON_TOPE_ESTRICTO_RE.search(titulo):
        return False, "", 0

    if TRIMMERS_RE.search(titulo):
        es_trimmer_top = bool(re.search(
            r"\b(philips|oneblade|braun|wahl|babyliss|andis|remington|panasonic|oster|gillette|rowenta|xiaomi)\b",
            t_low,
        ))
        if es_trimmer_top:
            if desc >= 80 or caida_hist >= 45:
                return True, f"TRIMMER -{max(desc, caida_hist)}%", max(desc, caida_hist)
        elif (precio <= 18_000 and desc >= 85) or caida_hist >= 50:
            return True, f"TRIMMER -{max(desc, caida_hist)}%", max(desc, caida_hist)
        return False, "", 0

    if precio < 20_000:
        return False, "", 0

    tienda_low = (item.get("tienda") or "").strip().lower()
    es_inflada = (
        tienda_low in TIENDAS_LISTA_INFLADA_HTML
        or bool(MARCAS_LISTA_INFLADA_RE.search(t_low))
        or precio < 30_000
    )
    desc_req = 75 if es_inflada else 70
    hist_req = 40 if es_inflada else 35
    if desc >= desc_req or caida_hist >= hist_req:
        return True, f"ELECTRO -{max(desc, caida_hist)}%", max(desc, caida_hist)
    return False, "", 0


def _enviar_alerta(item, etiqueta, previo_ult, dry_run=False):
    linea_lista = (
        f"💸 Lista: <s>{pesos(item['precio_lista'])}</s> (-{item['descuento']}%)\n"
        if item["precio_lista"] > item["precio"] else ""
    )
    linea_hist = (
        f"📉 Bajó desde {pesos(previo_ult)}\n"
        if previo_ult and previo_ult > item["precio"] else ""
    )
    mensaje = (
        f"🛍️ <b>Oferta en {html.escape(item['tienda'])}</b>\n"
        f"📂 {html.escape(etiqueta)}\n\n"
        f"📦 <b>{html.escape(item['titulo'])}</b>\n"
        f"{linea_lista}"
        f"💰 <b>Precio: {pesos(item['precio'])}</b>\n"
        f"{linea_hist}\n"
        f"🔗 <a href='{html.escape(item['link'], quote=True)}'>Ver en {html.escape(item['tienda'])}</a>"
    )
    if dry_run:
        resumen = re.sub(r"<[^>]+>", "", mensaje).replace("\n", " | ")[:190]
        print(f"   [DRY-RUN] {resumen}", flush=True)
        return True
    if TIENE_CORE and core is not None:
        return bool(core.enviar_telegram_seguro(mensaje, foto=item.get("imagen")))
    print(f"   [NO-CORE] {mensaje}", flush=True)
    return False


def _scrapear_mercadositio(session, tienda):
    """Scraper HTML SSR para Mercado Sitio (Billowshop): usa precio Transferencia online (NO Efectivo presencial)."""
    base = tienda["url"].rstrip("/")
    slug_t = _slug_tienda(tienda["nombre"])
    productos = []
    vistos_cod = set()
    excluir_estado_re = re.compile(r"\b(outlet|exhibicion|exhibici[oó]n|usado|reacondicionado|refurbished)\b", re.I)

    for ruta in tienda["rutas"]:
        url = f"{base}{ruta}"
        try:
            r = session.get(url, headers=HEADERS_HTML, timeout=TIMEOUT_REQ)
            if r.status_code in (403, 429):
                print(f"   ⚠️ {tienda['nombre']}: HTTP {r.status_code} en {ruta} — corto tienda", flush=True)
                return productos, True
            if r.status_code != 200:
                continue
            if WAF_RE.search(r.text[:4000]):
                print(f"   ⚠️ {tienda['nombre']}: WAF detectado en {ruta} — corto tienda", flush=True)
                return productos, True
        except requests.RequestException as e:
            print(f"   ⚠️ {tienda['nombre']}: error red en {ruta}: {e}", flush=True)
            continue

        soup = BeautifulSoup(r.text, "html.parser")
        for card in soup.select("div.module-item"):
            a = card.select_one("h2.title a.module-item-link, a.module-item-link[href*='/ficha-']")
            if not a:
                continue
            titulo = html.unescape((a.get("data-title") or a.get_text(" ", strip=True)).strip())
            href = (a.get("href") or "").strip()
            if not titulo or not href:
                continue
            if excluir_estado_re.search(titulo):
                continue

            card_txt_low = card.get_text(" ", strip=True).lower()
            if not card.select_one(".js-view-add-to-cart") or "sin stock" in card_txt_low or "agotado" in card_txt_low:
                continue

            pid = (a.get("data-id") or href).strip()
            if pid in vistos_cod:
                continue

            p_old_el = card.select_one(".price-old")
            precio_old = parsear_precio_ar(p_old_el.get_text()) if p_old_el else 0

            p_card_el = card.select_one("span.price-avanzado")
            precio_card = parsear_precio_ar(p_card_el.get_text()) if p_card_el else 0

            # Usar SOLO Transferencia online; ignorar "Off Efectivo" (pago billete en sucursal)
            precio_transf = 0
            for block in card.select(".lowest-price-container .price-block"):
                title_el = block.select_one(".price-title")
                disp_el = block.select_one(".price-display")
                if not (title_el and disp_el):
                    continue
                if "transferencia" in title_el.get_text(" ", strip=True).lower():
                    val = parsear_precio_ar(disp_el.get_text())
                    if val > 0:
                        precio_transf = val
                        break

            precio = precio_transf if precio_transf > 0 else precio_card
            if precio <= 0:
                continue
            precio_lista = max(precio_old, precio_card, precio)
            desc = round(((precio_lista - precio) / precio_lista) * 100) if precio_lista > precio else 0

            img_el = card.select_one("img[data-default], img[src]")
            imagen = ""
            if img_el:
                raw_img = (img_el.get("data-default") or img_el.get("src") or "").strip()
                if raw_img.startswith("//"):
                    imagen = f"https:{raw_img}"
                elif raw_img.startswith("http"):
                    imagen = raw_img
                elif raw_img.startswith("/"):
                    imagen = urllib.parse.urljoin(base + "/", raw_img)

            vistos_cod.add(pid)
            productos.append({
                "uid": f"HTML_{slug_t}_{re.sub(r'[^A-Za-z0-9]+', '_', pid)}",
                "tienda": tienda["nombre"],
                "titulo": titulo,
                "precio": precio,
                "precio_lista": precio_lista,
                "descuento": desc,
                "link": urllib.parse.urljoin(base + "/", href),
                "imagen": imagen,
                "categoria": ruta.strip("/").split("/")[-1],
            })

    return productos, False


def _scrapear_bairesit(session, tienda):
    base = tienda["url"].rstrip("/")
    slug_t = _slug_tienda(tienda["nombre"])
    productos = []
    vistos_skus = set()

    for idx, ruta in enumerate(tienda.get("rutas", [])):
        if idx > 0:
            time.sleep(PAUSA_REQ)
        url = f"{base}{ruta}?page=1&recsPerPage=48"
        try:
            r = session.get(url, headers=HEADERS_HTML, timeout=TIMEOUT_REQ)
            if _es_bloqueo_waf(r.status_code, r.text):
                print(f"   ⚠️ {tienda['nombre']}: bloqueo WAF/HTTP {r.status_code} en {ruta} — corto tienda", flush=True)
                return productos, True
            if r.status_code != 200:
                continue
        except requests.RequestException as e:
            print(f"   ⚠️ {tienda['nombre']}: error red en {ruta}: {e}", flush=True)
            continue

        soup = BeautifulSoup(r.text, "html.parser")
        for card in soup.select("article.PRODUCT_BOX"):
            meta = card.select_one("[data-sku]")
            sku = (meta.get("data-sku") if meta else "").strip()
            cat_meta = (meta.get("data-category") if meta else "").strip()
            texto_low = card.get_text(" ", strip=True).lower()
            if any(s in texto_low for s in ("sin stock", "agotado", "out of stock", "no disponible")):
                continue

            link_el = card.select_one("a.onbody[href], a[href^='/tienda/']")
            if not link_el:
                continue
            href = (link_el.get("href") or "").strip()
            if not href:
                continue
            link = urllib.parse.urljoin(base + "/", href.split("?")[0])

            img_el = card.select_one("img.firstImage, img[itemprop='image'], img[src]")
            titulo = ""
            imagen = None
            if img_el:
                titulo = html.unescape((img_el.get("alt") or img_el.get("title") or "").strip())
                raw_img = (img_el.get("src") or img_el.get("data-src") or "").strip()
                if raw_img and "no-image" not in raw_img.lower() and not raw_img.startswith("data:"):
                    imagen = urllib.parse.urljoin(base + "/", raw_img)
            if not titulo:
                t_el = card.select_one("h2, h3, h4, .title, .name, .product-name")
                if t_el:
                    titulo = html.unescape(t_el.get_text(" ", strip=True))
            if not titulo or len(titulo) < 4:
                continue

            pid = sku or hashlib.md5(link.encode("utf-8")).hexdigest()[:12]
            if pid in vistos_skus:
                continue

            p_el = card.select_one(".price")
            if not p_el:
                continue
            precio = parsear_precio_ar(p_el.get_text(" ", strip=True))
            if precio < PRECIO_MINIMO_ARS:
                continue

            pl_el = card.select_one(".tachado")
            precio_lista = parsear_precio_ar(pl_el.get_text(" ", strip=True)) if pl_el else precio
            precio_lista = max(precio_lista, precio)
            desc = round(((precio_lista - precio) / precio_lista) * 100) if precio_lista > precio else 0

            vistos_skus.add(pid)
            productos.append({
                "uid": f"HTML_{slug_t}_{re.sub(r'[^A-Za-z0-9]+', '_', pid)}",
                "tienda": tienda["nombre"],
                "titulo": titulo,
                "precio": precio,
                "precio_lista": precio_lista,
                "descuento": desc,
                "link": link,
                "imagen": imagen,
                "categoria": cat_meta or ruta.strip("/").split("/")[-1],
            })

    _enriquecer_desc_celulares_html(session, productos, max_fetches=12)
    return productos, False


_CELU_PDP_RE = re.compile(
    r"\b(?:celular|smartphone|iphone|galaxy\s*[saz]\d+|moto\s*[ge]\d+|motorola\s+edge|"
    r"razr\s*\d+|redmi|poco|xiaomi|camon|tecno|infinix|nubia|zte|honor|realme|oppo|tcl|pixel\s*\d+)\b",
    re.IGNORECASE,
)
_ACC_CELU_PDP_RE = re.compile(
    r"\b(?:funda|vidrio|templado|cargador|cable|auricular|film|protector|soporte|malla|correa|carcasa|tablet|ipad|usado|reacondicionado)\b",
    re.IGNORECASE,
)
_RAM_EXPLICITA_RE = re.compile(
    r"\b(?:2|3|4|6|8|12|16)\s*gb\b|\b(?:32|64|128|256|512)\s*gb\b|\b(?:2|3|4|6|8|12|16)\s*/\s*(?:32|64|128|256|512)\b|\b(?:32|64|128|256|512)\s*/\s*(?:2|3|4|6|8|12|16)\b",
    re.IGNORECASE,
)
_SPEC_SNIPPET_RE = re.compile(
    r".{0,25}(?:\b(?:memoria\s+)?ram\s*:?\s*\d{1,2}\s*gb\b|\b\d{1,2}\s*gb\s*(?:de\s+)?ram\b|\b(?:120|144|90)\s*hz\b|\b(?:amoled|oled|poled|snapdragon|dimensity|exynos|helio\s*g\d+)\b).{0,35}",
    re.IGNORECASE,
)


def _enriquecer_desc_celulares_html(session, productos, max_fetches=12):
    """Para celulares cuyo título omite RAM/specs, lee solo bloques de descripción/ficha PDP (sin relacionados)."""
    vistos_urls = set()
    fetches = 0
    for item in productos:
        if fetches >= max_fetches:
            break
        titulo = item.get("titulo") or ""
        precio = item.get("precio") or 0
        link = item.get("link") or ""
        if not link or link in vistos_urls or not (110_000 <= precio <= 1_150_000):
            continue
        if not _CELU_PDP_RE.search(titulo) or _ACC_CELU_PDP_RE.search(titulo):
            continue
        combo = f"{titulo} {item.get('descripcion', '')}"
        if _RAM_EXPLICITA_RE.search(combo):
            continue
        vistos_urls.add(link)
        fetches += 1
        try:
            r = session.get(link, headers=HEADERS_HTML, timeout=10)
            if _es_bloqueo_waf(r.status_code, r.text):
                break
            if r.status_code != 200:
                continue
            soup = BeautifulSoup(r.text, "html.parser")
            partes = []
            meta_d = soup.select_one('meta[name="description"]')
            if meta_d and meta_d.get("content"):
                partes.append(html.unescape(str(meta_d["content"]).strip())[:300])
            bloques = soup.select(
                '#description, [itemprop="description"], .product-description, .product-specs, '
                '.specs, .specifications, .caracteristicas, .ficha-tecnica, main table, main dl'
            )
            txt = re.sub(r"\s+", " ", " ".join(b.get_text(" ", strip=True) for b in bloques))
            if not txt:
                # Fallback acotado: quitar carruseles/relacionados/footer antes de leer main
                main_el = soup.select_one("main, #maincontent, .product-detail")
                if main_el:
                    for rel in main_el.select(".related, .upsell, .crosssell, .carousel, .slick-slider, footer, nav, header"):
                        rel.decompose()
                    txt = re.sub(r"\s+", " ", main_el.get_text(" ", strip=True))
            vistos_s = set()
            for m in _SPEC_SNIPPET_RE.finditer(txt):
                frag = m.group(0).strip()
                if frag not in vistos_s:
                    vistos_s.add(frag)
                    partes.append(frag)
                    if len(partes) >= 8:
                        break
            extra = " | ".join(partes)[:900]
            if extra:
                prev = item.get("descripcion") or ""
                item["descripcion"] = f"{prev} | {extra}".strip(" |") if prev else extra
            time.sleep(0.35)
        except Exception:
            continue


def _scrapear_jsonld(session, tienda):
    base = tienda["url"].rstrip("/")
    slug_t = _slug_tienda(tienda["nombre"])
    productos = []
    vistos_links = set()

    for idx, ruta in enumerate(tienda.get("rutas", [])):
        if idx > 0:
            time.sleep(PAUSA_REQ)
        url = f"{base}{ruta}"
        try:
            r = session.get(url, headers=HEADERS_HTML, timeout=TIMEOUT_REQ)
            if _es_bloqueo_waf(r.status_code, r.text):
                print(f"   ⚠️ {tienda['nombre']}: bloqueo WAF/HTTP {r.status_code} en {ruta} — corto tienda", flush=True)
                return productos, True
            if r.status_code != 200:
                continue
        except requests.RequestException as e:
            print(f"   ⚠️ {tienda['nombre']}: error red en {ruta}: {e}", flush=True)
            continue

        soup = BeautifulSoup(r.text, "html.parser")
        for sc in soup.select('script[type="application/ld+json"]'):
            raw = (sc.string or sc.get_text() or "").strip()
            if not raw or "Product" not in raw:
                continue
            try:
                data = json.loads(raw)
            except Exception:
                continue
            objs = data if isinstance(data, list) else [data]
            for obj in objs:
                if not isinstance(obj, dict):
                    continue
                if obj.get("@type") != "Product":
                    continue
                titulo = html.unescape(str(obj.get("name") or "").strip())
                if not titulo:
                    continue
                offers = obj.get("offers")
                if isinstance(offers, list):
                    offers = offers[0] if offers else {}
                if not isinstance(offers, dict):
                    continue
                avail = str(offers.get("availability") or "").lower()
                if "outofstock" in avail or "soldout" in avail or "discontinued" in avail:
                    continue
                precio = parsear_precio_ar(offers.get("price"))
                if precio < PRECIO_MINIMO_ARS:
                    continue
                link_raw = (
                    offers.get("url")
                    or obj.get("url")
                    or ((obj.get("mainEntityOfPage") or {}).get("@id") if isinstance(obj.get("mainEntityOfPage"), dict) else "")
                    or ""
                ).strip()
                if not link_raw:
                    continue
                link = urllib.parse.urljoin(base + "/", link_raw.split("?")[0])
                if link in vistos_links:
                    continue
                img_raw = obj.get("image")
                if isinstance(img_raw, list):
                    img_raw = img_raw[0] if img_raw else ""
                elif isinstance(img_raw, dict):
                    img_raw = img_raw.get("url") or ""
                imagen = str(img_raw).strip() if (img_raw and str(img_raw).startswith("http")) else None
                precio_lista = precio
                pid = str(obj.get("sku") or hashlib.md5(link.encode("utf-8")).hexdigest()[:12])
                vistos_links.add(link)
                productos.append({
                    "uid": f"HTML_{slug_t}_{pid}",
                    "tienda": tienda["nombre"],
                    "titulo": titulo,
                    "precio": precio,
                    "precio_lista": precio_lista,
                    "descuento": 0,
                    "link": link,
                    "imagen": imagen,
                    "categoria": ruta,
                })
    return productos, False


def _scrapear_piero_spartacus(session, tienda):
    """Scraper para tiendas SAP Spartacus (Piero / Suavestar)."""
    base = tienda["url"].rstrip("/")
    slug_t = _slug_tienda(tienda["nombre"])
    productos = []
    vistos_links = set()

    for idx, ruta in enumerate(tienda.get("rutas", [])):
        if idx > 0:
            time.sleep(PAUSA_REQ)
        url = f"{base}{ruta}"
        try:
            r = session.get(url, headers=HEADERS_HTML, timeout=TIMEOUT_REQ)
            if _es_bloqueo_waf(r.status_code, r.text):
                print(f"   ⚠️ {tienda['nombre']}: bloqueo WAF/HTTP {r.status_code} en {ruta} — corto tienda", flush=True)
                return productos, True
            if r.status_code != 200:
                continue
        except requests.RequestException as e:
            print(f"   ⚠️ {tienda['nombre']}: error red en {ruta}: {e}", flush=True)
            continue

        soup = BeautifulSoup(r.text, "html.parser")
        for card in soup.select("div.product-card"):
            a = card.select_one('a[href*="/product/"]')
            if not a:
                continue
            href = (a.get("href") or "").strip()
            if not href:
                continue
            link = urllib.parse.urljoin(base + "/", href.split("?")[0])
            if link in vistos_links:
                continue

            txt_full = html.unescape(card.get_text(" | ", strip=True))
            txt_cut = re.split(r"(?:CFT\s+|Precio\s+sin\s+impuestos|\d+\s+cuotas\s+sin)", txt_full, maxsplit=1, flags=re.IGNORECASE)[0]
            txt_low = txt_full.lower()
            if any(s in txt_low for s in ("sin stock", "agotado", "no disponible")):
                continue

            # Extraer precios ($ 428.700, $ 779.456)
            precios_raw = re.findall(r"\$\s*([\d\.]+(?:,\d{1,2})?)", txt_cut)
            vals = [parsear_precio_ar(pv) for pv in precios_raw]
            vals = [v for v in vals if v >= PRECIO_MINIMO_ARS]
            if not vals:
                continue
            precio = min(vals)
            precio_lista = max(vals)

            # Nombre desde URL (incluye medida tipo 190x140) o desde texto
            titulo = ""
            m_slug = re.search(r"/product/([^/]+)/([^/?#]+)", href)
            sku = m_slug.group(1) if m_slug else hashlib.md5(link.encode("utf-8")).hexdigest()[:12]
            if m_slug:
                titulo = urllib.parse.unquote(m_slug.group(2)).strip()
            if not titulo or len(titulo) < 4:
                partes = [p.strip() for p in txt_cut.split("|") if p.strip() and "$" not in p and p.strip().lower() not in ("envío gratis", "más vendido", "nuevo", "cyber")]
                titulo = " ".join(partes[:2]).strip()
            if not titulo or len(titulo) < 4:
                continue

            # Sumar dimensión si aparece en texto (ej. "190 × 140 cm") y no está en el título
            m_dim = re.search(r"\b(\d{2,3})\s*[×xX]\s*(\d{2,3})\s*cm\b", txt_cut)
            if m_dim and not re.search(r"\d{2,3}\s*[×xX]\s*\d{2,3}", titulo):
                titulo = f"{titulo} {m_dim.group(1)}x{m_dim.group(2)}"

            imagen = None
            for img_el in card.select("img"):
                raw_img = (img_el.get("src") or img_el.get("data-src") or "").strip()
                if not raw_img or "svg" in raw_img.lower() or raw_img.startswith("data:"):
                    continue
                if raw_img.startswith("http"):
                    imagen = raw_img
                    break

            vistos_links.add(link)
            desc = round(((precio_lista - precio) / precio_lista) * 100) if precio_lista > precio else 0
            productos.append({
                "uid": f"HTML_{slug_t}_{sku}",
                "tienda": tienda["nombre"],
                "titulo": titulo,
                "precio": precio,
                "precio_lista": precio_lista,
                "descuento": desc,
                "link": link,
                "imagen": imagen,
                "categoria": ruta,
            })
    return productos, False


def _scrapear_calm_next(session, tienda):
    """Scraper __NEXT_DATA__ para Calm es simple (/colchones, /combos)."""
    base = tienda["url"].rstrip("/")
    slug_t = _slug_tienda(tienda["nombre"])
    productos = []
    vistos = set()

    def _add_calm_item(it, cat_ruta):
        if not isinstance(it, dict):
            return
        nombre = html.unescape(str(it.get("name") or "").strip())
        if not nombre:
            return
        stock = str(it.get("stock") or "").strip().lower()
        if stock in ("outofstock", "sin stock", "0") and not it.get("backorder"):
            return
        precio = parsear_precio_ar(it.get("price"))
        if precio < PRECIO_MINIMO_ARS:
            return
        reg = parsear_precio_ar(it.get("regular_price"))
        precio_lista = max(precio, reg)
        # Anexar medida si está en attributes
        attrs_txt = ""
        attrs = it.get("attributes")
        if isinstance(attrs, dict):
            attrs_txt = " ".join(str(v) for v in attrs.values() if v)
        elif isinstance(attrs, list):
            attrs_txt = " ".join(str(a.get("value") or a.get("option") or "") for a in attrs if isinstance(a, dict))
        titulo = f"Calm {nombre} {attrs_txt}".strip() if "calm" not in nombre.lower() else f"{nombre} {attrs_txt}".strip()
        titulo = re.sub(r"\s+", " ", titulo)
        link_padre = str(it.get("linkPadre") or "").strip()
        sku = str(it.get("sku") or it.get("id_prod") or it.get("id") or hashlib.md5(titulo.encode("utf-8")).hexdigest()[:10]).strip()
        if link_padre.startswith("http"):
            link = link_padre
        elif link_padre.startswith("/"):
            link = f"{base}{link_padre}"
        elif it.get("sku"):
            link = f"{base}/producto/{urllib.parse.quote(str(it['sku']).strip())}"
        else:
            link = f"{base}{cat_ruta}"
        uid = f"HTML_{slug_t}_{re.sub(r'[^A-Za-z0-9]+', '_', sku)}_{precio}"
        if uid in vistos:
            return
        vistos.add(uid)
        img = str(it.get("image") or it.get("image_url") or "").strip() or None
        desc = round(((precio_lista - precio) / precio_lista) * 100) if precio_lista > precio else 0
        productos.append({
            "uid": uid,
            "tienda": tienda["nombre"],
            "titulo": titulo,
            "precio": precio,
            "precio_lista": precio_lista,
            "descuento": desc,
            "link": link,
            "imagen": img if (img and img.startswith("http")) else None,
            "categoria": cat_ruta,
        })

    for idx, ruta in enumerate(tienda.get("rutas", [])):
        if idx > 0:
            time.sleep(PAUSA_REQ)
        try:
            r = session.get(f"{base}{ruta}", headers=HEADERS_HTML, timeout=TIMEOUT_REQ)
            if _es_bloqueo_waf(r.status_code, r.text):
                print(f"   ⚠️ {tienda['nombre']}: bloqueo WAF/HTTP {r.status_code} en {ruta} — corto tienda", flush=True)
                return productos, True
            if r.status_code != 200:
                continue
        except requests.RequestException as e:
            print(f"   ⚠️ {tienda['nombre']}: error red en {ruta}: {e}", flush=True)
            continue

        m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', r.text, re.S)
        if not m:
            continue
        try:
            nd = json.loads(m.group(1))
        except Exception:
            continue
        pp = (nd.get("props") or {}).get("pageProps") or {}
        for p in (pp.get("products") or []):
            _add_calm_item(p, ruta)
        for grp in (pp.get("childrenProducts") or []):
            if not isinstance(grp, dict):
                continue
            for p in (grp.get("products") or []):
                _add_calm_item(p, ruta)
                for ch in (p.get("children") or []):
                    if isinstance(ch, dict):
                        _add_calm_item(ch, ruta)
    return productos, False


def _scrapear_cannon_occ(session, tienda):
    """Scraper SAP Spartacus OCC API (ordenado por menor precio) para Cannon."""
    base = tienda["url"].rstrip("/")
    occ_base = tienda["occ_base"].rstrip("/")
    occ_site = tienda["occ_site"]
    max_paginas = int(tienda.get("max_paginas", 3))
    slug_t = _slug_tienda(tienda["nombre"])
    productos = []
    vistos = set()

    for page in range(max_paginas):
        if page > 0:
            time.sleep(0.7)
        try:
            r = session.get(
                f"{occ_base}/occ/v2/{occ_site}/products/search",
                params={
                    "query": ":price-asc",
                    "pageSize": "40",
                    "currentPage": str(page),
                    "fields": "FULL",
                },
                headers=HEADERS_JSON,
                timeout=TIMEOUT_REQ,
            )
            if _es_bloqueo_waf(r.status_code, r.text):
                print(f"   ⚠️ {tienda['nombre']}: bloqueo WAF/HTTP {r.status_code} en OCC — corto tienda", flush=True)
                return productos, True
            if r.status_code != 200:
                break
            data = r.json()
        except Exception as e:
            print(f"   ⚠️ {tienda['nombre']}: error OCC p{page}: {e}", flush=True)
            break

        items = data.get("products") or []
        if not items:
            break
        for p in items:
            code = str(p.get("code") or "").strip()
            if not code or code in vistos:
                continue
            stock_info = p.get("stock") or {}
            if str(stock_info.get("stockLevelStatus") or "").lower() == "outofstock":
                continue
            nombre = html.unescape(str(p.get("name") or "").strip())
            if not nombre:
                continue
            price_obj = p.get("price") or {}
            precio = parsear_precio_ar(price_obj.get("value"))
            if precio < PRECIO_MINIMO_ARS:
                continue
            list_obj = p.get("previousPrice") or p.get("listPrice") or p.get("strikeThroughPrice") or {}
            precio_lista = max(precio, parsear_precio_ar(list_obj.get("value")) if isinstance(list_obj, dict) else 0)
            desc = round(((precio_lista - precio) / precio_lista) * 100) if precio_lista > precio else 0
            rel_url = str(p.get("url") or "").strip()
            link = urllib.parse.urljoin(base + "/", rel_url) if rel_url else f"{base}/p/{code}"
            imagen = None
            for img in (p.get("images") or []):
                if isinstance(img, dict) and img.get("url"):
                    iu = str(img["url"]).strip()
                    imagen = iu if iu.startswith("http") else f"{occ_base}{iu}"
                    break
            vistos.add(code)
            productos.append({
                "uid": f"HTML_{slug_t}_{code}",
                "tienda": tienda["nombre"],
                "titulo": nombre,
                "precio": precio,
                "precio_lista": precio_lista,
                "descuento": desc,
                "link": link,
                "imagen": imagen,
                "categoria": "occ_price_asc",
            })
        pag = data.get("pagination") or {}
        if page + 1 >= int(pag.get("totalPages") or 1):
            break
    return productos, False


def _scrapear_cyberkoopa(session, tienda):
    """Scraper HTML SSR para CyberKoopa (cyberkoopa.com): ofertas + categorías de marcas originales."""
    base = tienda["url"].rstrip("/")
    slug_t = _slug_tienda(tienda["nombre"])
    max_paginas = int(tienda.get("max_paginas", 3))
    productos = []
    vistos = set()

    for r_idx, ruta in enumerate(tienda.get("rutas", [])):
        for page in range(1, max_paginas + 1):
            if r_idx > 0 or page > 1:
                time.sleep(0.8)
            sep = "&" if "?" in ruta else "?"
            url = f"{base}{ruta}" if page == 1 else f"{base}{ruta}{sep}page={page}"
            try:
                r = session.get(url, headers=HEADERS_HTML, timeout=TIMEOUT_REQ)
                if _es_bloqueo_waf(r.status_code, r.text):
                    print(f"   ⚠️ {tienda['nombre']}: bloqueo WAF/HTTP {r.status_code} en {ruta} — corto tienda", flush=True)
                    return productos, True
                if r.status_code != 200:
                    break
            except requests.RequestException as e:
                print(f"   ⚠️ {tienda['nombre']}: error red en {url}: {e}", flush=True)
                break

            soup = BeautifulSoup(r.text, "html.parser")
            cards = soup.select(".product-card")
            if not cards:
                break

            nuevos_pag = 0
            for c in cards:
                a_el = c.select_one('a[href*="/producto/"]')
                if not a_el:
                    continue
                href = (a_el.get("href") or "").strip()
                link = urllib.parse.urljoin(base + "/", href)
                if link in vistos:
                    continue

                card_txt_low = c.get_text(" ", strip=True).lower()
                if any(k in card_txt_low for k in ("sin stock", "agotado", "preventa", "pre-venta", "pre venta")):
                    continue

                h3 = c.select_one("h3")
                titulo = html.unescape(h3.get_text(" ", strip=True)) if h3 else ""
                if not titulo:
                    titulo = html.unescape((a_el.get("aria-label") or "").replace("Ver detalles de ", "").strip())
                if not titulo:
                    continue
                brand_el = c.select_one("p.product-brand")
                marca = brand_el.get_text(" ", strip=True) if brand_el else ""
                if marca and marca.lower() not in titulo.lower() and marca.lower() not in ("varias", "generico", "genérico"):
                    titulo = f"{marca} {titulo}"

                price_el = c.select_one(".price-section span.font-bold")
                list_el = c.select_one(".price-section span.line-through")
                precio = parsear_precio_ar(price_el.get_text(" ", strip=True)) if price_el else 0
                if precio <= 0:
                    montos = [parsear_precio_ar(m) for m in re.findall(r"\$\s*[\d.]+(?:,\d{2})?", card_txt_low)]
                    montos = [m for m in montos if m > 0]
                    if not montos:
                        continue
                    precio = min(montos)
                    precio_lista = max(montos) if len(set(montos)) > 1 else 0
                else:
                    precio_lista = parsear_precio_ar(list_el.get_text(" ", strip=True)) if list_el else 0
                if precio < PRECIO_MINIMO_ARS:
                    continue
                precio_lista = max(precio, precio_lista)
                desc = round(((precio_lista - precio) / precio_lista) * 100) if precio_lista > precio else 0

                img_el = c.select_one("img")
                imagen = None
                if img_el:
                    src = (img_el.get("src") or img_el.get("data-src") or "").strip()
                    if src and "no-image" not in src.lower():
                        imagen = urllib.parse.urljoin(base + "/", src)

                m_id = re.search(r"-(\d+)$", href.rstrip("/"))
                pid = m_id.group(1) if m_id else hashlib.md5(link.encode("utf-8")).hexdigest()[:10]
                vistos.add(link)
                nuevos_pag += 1
                productos.append({
                    "uid": f"HTML_{slug_t}_{pid}",
                    "tienda": tienda["nombre"],
                    "titulo": titulo,
                    "precio": precio,
                    "precio_lista": precio_lista,
                    "descuento": desc,
                    "link": link,
                    "imagen": imagen,
                    "categoria": ruta,
                })

            if nuevos_pag == 0:
                break

    productos.sort(key=lambda x: (-x["descuento"], x["precio"]))
    return productos, False


def _scrapear_ferbi(session, tienda):
    """Scraper HTML SSR Odoo para Ferbi (ferbi.com.ar): reacondicionados (>=50% OFF) y nuevos."""
    base = tienda["url"].rstrip("/")
    slug_t = _slug_tienda(tienda["nombre"])
    max_paginas = int(tienda.get("max_paginas", 4))
    productos = []
    vistos = set()

    for r_idx, ruta in enumerate(tienda.get("rutas", [])):
        for page in range(1, max_paginas + 1):
            if r_idx > 0 or page > 1:
                time.sleep(0.8)
            url = f"{base}{ruta}" if page == 1 else f"{base}{ruta}/page/{page}"
            try:
                r = session.get(url, headers=HEADERS_HTML, timeout=TIMEOUT_REQ)
                if _es_bloqueo_waf(r.status_code, r.text):
                    print(f"   ⚠️ {tienda['nombre']}: bloqueo WAF/HTTP {r.status_code} en {ruta} — corto tienda", flush=True)
                    return productos, True
                if r.status_code != 200:
                    break
            except requests.RequestException as e:
                print(f"   ⚠️ {tienda['nombre']}: error red en {url}: {e}", flush=True)
                break

            soup = BeautifulSoup(r.text, "html.parser")
            cards = soup.select("form.oe_product_cart")
            if not cards:
                break

            nuevos_pag = 0
            for c in cards:
                a_el = c.select_one('a[href*="/shop/"]')
                if not a_el:
                    continue
                href = (a_el.get("href") or "").split("?")[0].strip()
                if not href or "/shop/category/" in href:
                    continue
                link = urllib.parse.urljoin(base + "/", href)
                if link in vistos:
                    continue

                card_txt_low = c.get_text(" ", strip=True).lower()
                if any(k in card_txt_low for k in ("sin stock", "agotado", "out of stock")):
                    continue

                img_el = c.select_one("img")
                titulo = html.unescape((img_el.get("alt") or "").strip()) if img_el else ""
                if not titulo:
                    t_el = c.select_one("a[itemprop='name'], h6 a, .o_wsale_products_item_title a")
                    titulo = html.unescape(t_el.get_text(" ", strip=True)) if t_el else ""
                if not titulo:
                    continue

                # Omitir "Precio sin impuestos nacionales" (3er .oe_currency_value)
                cur_vals = c.select(".oe_currency_value")
                del_el = c.select_one("del .oe_currency_value, s .oe_currency_value")
                precio = parsear_precio_ar(cur_vals[0].get_text(" ", strip=True)) if cur_vals else 0
                precio_lista = parsear_precio_ar(del_el.get_text(" ", strip=True)) if del_el else 0
                if not precio_lista and len(cur_vals) >= 2:
                    p_cand = parsear_precio_ar(cur_vals[1].get_text(" ", strip=True))
                    if p_cand > precio:
                        precio_lista = p_cand
                if precio < PRECIO_MINIMO_ARS:
                    continue
                precio_lista = max(precio, precio_lista)
                desc = round(((precio_lista - precio) / precio_lista) * 100) if precio_lista > precio else 0

                imagen = None
                if img_el:
                    src = (img_el.get("src") or img_el.get("data-src") or "").strip()
                    if src:
                        imagen = urllib.parse.urljoin(base + "/", src)

                m_id = re.search(r"-(\d+)$", href.rstrip("/"))
                pid = m_id.group(1) if m_id else hashlib.md5(link.encode("utf-8")).hexdigest()[:10]
                es_reac = ("reacondicionado" in ruta.lower()) or ("reacondicionado" in titulo.lower())
                vistos.add(link)
                nuevos_pag += 1
                productos.append({
                    "uid": f"HTML_{slug_t}_{pid}",
                    "tienda": tienda["nombre"],
                    "titulo": titulo,
                    "precio": precio,
                    "precio_lista": precio_lista,
                    "descuento": desc,
                    "link": link,
                    "imagen": imagen,
                    "categoria": ruta,
                    "reacondicionado": es_reac,
                })

            if nuevos_pag == 0:
                break

    productos.sort(key=lambda x: (-x["descuento"], x["precio"]))
    return productos, False


def _scrapear_sodimac(session, tienda):
    base = tienda["url"].rstrip("/")
    slug_t = _slug_tienda(tienda["nombre"])
    productos = []
    vistos_ids = set()

    for idx, ruta in enumerate(tienda.get("rutas", [])):
        if idx > 0:
            time.sleep(PAUSA_REQ)
        url = f"{base}{ruta}"
        try:
            r = session.get(url, headers=HEADERS_HTML, timeout=TIMEOUT_REQ)
            if _es_bloqueo_waf(r.status_code, r.text):
                print(f"   ⚠️ {tienda['nombre']}: bloqueo WAF/HTTP {r.status_code} en {ruta} — corto tienda", flush=True)
                return productos, True
            if r.status_code != 200:
                continue
        except requests.RequestException as e:
            print(f"   ⚠️ {tienda['nombre']}: error red en {ruta}: {e}", flush=True)
            continue

        m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', r.text, re.S)
        if not m:
            continue
        try:
            data = json.loads(m.group(1))
            results = (
                (((data.get("props") or {}).get("pageProps") or {}).get("searchProps") or {})
                .get("searchData") or {}
            ).get("results") or []
        except (ValueError, AttributeError):
            continue

        for it in results:
            pid = str(it.get("productId") or it.get("skuId") or "").strip()
            if not pid or pid in vistos_ids:
                continue
            avail = it.get("availability") or {}
            if isinstance(avail, dict) and not (avail.get("homeDelivery") or avail.get("clickAndCollect")):
                continue
            titulo = str(it.get("displayName") or "").strip()
            if not titulo:
                continue
            brand = str(it.get("brand") or "").strip()
            if brand and brand.lower() not in titulo.lower():
                titulo = f"{brand} {titulo}"

            precio = 0
            precio_lista = 0
            for pr in (it.get("prices") or []):
                raw_val = pr.get("priceWithoutFormatting")
                try:
                    val = int(round(float(raw_val))) if raw_val is not None else 0
                except (ValueError, TypeError):
                    val = 0
                if val <= 0:
                    continue
                ptype = str(pr.get("type") or "").upper()
                if ptype == "NORMAL":
                    precio_lista = max(precio_lista, val)
                elif ptype in ("INTERNET", "EVENT", "CMR_PRICE", "ONLINE"):
                    if precio == 0 or val < precio:
                        precio = val
                elif precio == 0:
                    precio = val
            if precio <= 0:
                continue
            if precio_lista < precio:
                precio_lista = precio
            desc = round((1 - precio / precio_lista) * 100) if precio_lista > precio else 0

            media = it.get("mediaUrls") or []
            imagen = str(media[0]) if media else ""
            if imagen and imagen.startswith("//"):
                imagen = f"https:{imagen}"
            link = f"{base}/sodimac-ar/product/{pid}/"
            vistos_ids.add(pid)
            productos.append({
                "uid": f"HTML_{slug_t}_{pid}",
                "tienda": tienda["nombre"],
                "rubro": tienda.get("rubro", "electro"),
                "titulo": titulo,
                "precio": precio,
                "precio_lista": precio_lista,
                "descuento": desc,
                "link": link,
                "imagen": imagen,
                "categoria": ruta,
                "reacondicionado": False,
            })

    productos.sort(key=lambda x: (-x["descuento"], x["precio"]))
    return productos, False


SCRAPERS = {
    "sodimac": _scrapear_sodimac,
    "megatone": _scrapear_megatone,
    "gadnic": _scrapear_gadnic,
    "personal": _scrapear_personal,
    "claro": _scrapear_claro,
    "drean": _scrapear_drean,
    "mercadositio": _scrapear_mercadositio,
    "bairesit": _scrapear_bairesit,
    "montagne": _scrapear_montagne,
    "grimoldi_api": _scrapear_grimoldi_api,
    "jsonld": _scrapear_jsonld,
    "spartacus": _scrapear_piero_spartacus,
    "calm_next": _scrapear_calm_next,
    "occ_spartacus": _scrapear_cannon_occ,
    "cyberkoopa": _scrapear_cyberkoopa,
    "ferbi": _scrapear_ferbi,
}


def _archivos_estado(solo_rubro=""):
    rubros_filtro = {r.strip().lower() for r in solo_rubro.split(",") if r.strip()}
    if rubros_filtro:
        sufijo = sorted(rubros_filtro)[0]
        return f"vistos_html_{sufijo}.json", f"historial_html_{sufijo}.json", rubros_filtro
    return ARCHIVO_VISTOS, ARCHIVO_HISTORIAL, rubros_filtro


def ejecutar_html(dry_run=False, solo_rubro="", solo_tienda=""):
    archivo_vistos, archivo_historial, rubros_filtro = _archivos_estado(solo_rubro)
    tiendas_corrida = list(TIENDAS_HTML)
    if rubros_filtro:
        tiendas_corrida = [t for t in tiendas_corrida if t["rubro"].lower() in rubros_filtro]
    if solo_tienda:
        filtro_t = {x.strip().lower() for x in solo_tienda.split(",") if x.strip()}
        tiendas_corrida = [t for t in tiendas_corrida if t["nombre"].lower() in filtro_t]

    print(f"\n🌐 Escaneando {len(tiendas_corrida)} tiendas HTML/JSON ({solo_rubro or solo_tienda or 'todas'})...", flush=True)
    vistos = cargar_json(archivo_vistos, {})
    historial = cargar_json(archivo_historial, {})
    ahora = time.time()

    vistos = {k: v for k, v in vistos.items() if isinstance(v, dict) and v.get("exp", 0) > ahora}
    historial = {
        k: v for k, v in historial.items()
        if isinstance(v, dict) and (ahora - v.get("ts", ahora)) < TTL_HISTORIAL
    }

    total_enviadas = 0
    total_revisados = 0
    melissa_enviadas = 0

    with requests.Session() as session:
        for tienda in tiendas_corrida:
            metodo = tienda["metodo"]
            fn = SCRAPERS.get(metodo)
            if not fn:
                print(f"   ⚠️ {tienda['nombre']}: método desconocido '{metodo}'", flush=True)
                continue
            items, bloqueada = fn(session, tienda)
            total_revisados += len(items)
            estado_txt = "BLOQUEADA" if bloqueada else "OK"
            print(f"   • {tienda['nombre']} ({metodo}): {len(items)} productos [{estado_txt}]", flush=True)

            candidatos = []
            for item in items:
                uid = item["uid"]
                precio = item["precio"]
                reg_hist = historial.get(uid)
                previo_ult = reg_hist.get("ultimo") if isinstance(reg_hist, dict) else None

                historial[uid] = {
                    "min": min(previo_ult, precio) if previo_ult else precio,
                    "ultimo": precio,
                    "ts": ahora,
                }

                ok, etiqueta, score = evaluar_producto(item, tienda["rubro"], previo_ult)
                if not ok:
                    continue

                reg_visto = vistos.get(uid)
                if isinstance(reg_visto, dict) and reg_visto.get("exp", 0) > ahora:
                    p_prev = reg_visto.get("precio")
                    if not (p_prev and precio <= p_prev * REAVISO_CAIDA_EXTRA):
                        continue

                candidatos.append((score, item, etiqueta, previo_ult))

            candidatos.sort(key=lambda x: (x[0], -x[1]["precio"]), reverse=True)
            if core is not None and hasattr(core, "mezclar_top_por_tier"):
                candidatos = core.mezclar_top_por_tier(
                    candidatos,
                    MAX_ALERTAS_POR_TIENDA,
                    tier_fn=lambda x: int(x[0] // 10),
                )
            enviadas_tienda = 0
            titulos_enviados = set()
            for _, item, etiqueta, previo_ult in candidatos:
                if enviadas_tienda >= MAX_ALERTAS_POR_TIENDA:
                    break
                es_melissa = bool(re.search(r"\bmelissa\b", item["titulo"], re.IGNORECASE))
                if es_melissa and melissa_enviadas >= 1:
                    continue
                clave_tit = re.sub(r"[^a-z0-9]+", " ", item["titulo"].lower()).strip()
                if clave_tit in titulos_enviados:
                    continue
                try:
                    if _enviar_alerta(item, etiqueta, previo_ult, dry_run=dry_run):
                        titulos_enviados.add(clave_tit)
                        if es_melissa:
                            melissa_enviadas += 1
                        if not dry_run:
                            vistos[item["uid"]] = {"exp": ahora + TTL_ENVIADO, "precio": item["precio"]}
                        enviadas_tienda += 1
                        total_enviadas += 1
                        print(f"   📤 HTML ({item['tienda']}): {item['titulo'][:45]} | {pesos(item['precio'])} | {etiqueta}", flush=True)
                        if not dry_run:
                            time.sleep(0.8)
                except Exception as e:
                    print(f"   ⚠️ Error Telegram HTML ({item['uid']}): {e}", flush=True)

    if not dry_run:
        guardar_json(archivo_vistos, vistos)
        guardar_json(archivo_historial, historial)

    if TIENE_CORE and core is not None:
        core.imprimir_casi_topes_vtex()
    print(f"✅ HTML/JSON finalizado. Revisados: {total_revisados} | Alertas enviadas: {total_enviadas}", flush=True)
    return total_enviadas


def main():
    parser = argparse.ArgumentParser(description="Scanner tiendas HTML/JSON (Electro / Deportes / Outdoor)")
    parser.add_argument("--solo-rubro", default="", help="Filtra por rubro (ej: electro o deportes,outdoor)")
    parser.add_argument("--solo-tienda", default="", help="Filtra por nombre de tienda (separado por coma)")
    parser.add_argument("--reset", action="store_true", help="Borra vistos e historial del rubro seleccionado")
    parser.add_argument("--dry-run", action="store_true", help="No envía a Telegram ni guarda estado")
    args = parser.parse_args()

    archivo_vistos, archivo_historial, _ = _archivos_estado(args.solo_rubro)
    if args.reset and not args.dry_run:
        for f in (archivo_vistos, archivo_historial):
            if os.path.exists(f):
                os.remove(f)
        print(f"🧹 Estado HTML/JSON reseteado ({archivo_vistos}, {archivo_historial}).", flush=True)

    ejecutar_html(dry_run=args.dry_run, solo_rubro=args.solo_rubro, solo_tienda=args.solo_tienda)


if __name__ == "__main__":
    main()
