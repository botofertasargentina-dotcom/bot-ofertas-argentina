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
# CONFIGURACIÓN MAGENTO 2 (DEPORTES / ELECTRO)
# ==============================================================================
ARCHIVO_VISTOS = "vistos_magento.json"
ARCHIVO_HISTORIAL = "historial_magento.json"
TTL_ENVIADO = 48 * 3600            # 48h cooldown
TTL_HISTORIAL = 60 * 24 * 3600
REAVISO_CAIDA_EXTRA = 0.80         # Reavisa si baja otro >=20%
MAX_ALERTAS_POR_TIENDA = 6
PAUSA_REQ = 1.2
TIMEOUT_REQ = 12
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

TIENDAS_MAGENTO = [
    {
        "nombre": "Rodó",
        "url": "https://www.rodo.com.ar",
        "rubro": "electro",
        "metodo": "graphql",
        "max_paginas": 10,
        "page_size": 50,
    },
    {
        "nombre": "Tienda Movistar",
        "url": "https://tiendaonline.movistar.com.ar",
        "rubro": "electro",
        "metodo": "rest",
        "max_paginas": 6,
        "page_size": 50,
    },
    {
        "nombre": "Open Sports",
        "url": "https://www.opensports.com.ar",
        "rubro": "deportes",
        "metodo": "html",
        "rutas": [
            "/sale.html",
            "/hombre/zapatillas.html",
            "/mujer/zapatillas.html",
            "/hombre/botines.html",
            "/hombre/indumentaria.html",
            "/mujer/indumentaria.html",
            "/hombre/accesorios/mochilas.html",
        ],
        "max_paginas": 4,
    },
    {
        "nombre": "Trip Store",
        "url": "https://www.tripstore.com.ar",
        "rubro": "deportes",
        "metodo": "html",
        "rutas": [
            "/sale.html",
            "/hombre/zapatillas.html",
            "/mujer/zapatillas.html",
            "/hombre/indumentaria.html",
            "/mujer/indumentaria.html",
        ],
        "max_paginas": 4,
    },
    {
        "nombre": "Casa del Audio",
        "url": "https://www.casadelaudio.com",
        "rubro": "electro",
        "metodo": "html",
        "rutas": [
            "/tecnologia.html",
            "/tv-y-audio.html",
            "/electrodomesticos.html",
            "/climatizacion.html",
            "/belleza-y-cuidado-personal.html",
        ],
        "max_paginas": 4,
    },
    {
        "nombre": "Solo Deportes",
        "url": "https://www.solodeportes.com.ar",
        "rubro": "deportes",
        "metodo": "html",
        "rutas": [
            "/",
            "/calzado.html",
            "/indumentaria.html",
        ],
        "max_paginas": 3,
    },
    {
        "nombre": "Tienda Newsan",
        "url": "https://tiendanewsan.com.ar",
        "rubro": "electro",
        "metodo": "html",
        "rutas": [
            "/ofertas-del-dia.html",
            "/electrodomesticos.html",
            "/aire-y-climatizacion.html",
            "/tv-y-audio.html",
            "/tv-y-tecnologia.html",
            "/celulares.html",
            "/tecnologia.html",
            "/los-mas-vendidos.html",
        ],
        "max_paginas": 4,
    },
    {
        "nombre": "Oscar Barbieri",
        "url": "https://www.oscarbarbieri.com",
        "rubro": "electro",
        "metodo": "html",
        "rutas": [
            "/celulares-notebooks-tecno/celulares/celulares-y-smartphones",
            "/celulares-notebooks-tecno/informatica/notebooks",
            "/celulares-notebooks-tecno/informatica/monitores",
            "/celulares-notebooks-tecno/gaming-pc/monitores-gamer",
            "/tv-audio-y-video/smart-tv/tv-hasta-50-pulgadas",
            "/tv-audio-y-video/smart-tv/tv-mas-de-50-pulgadas",
            "/electrodomesticos/heladeras-y-freezers/heladeras-con-freezer",
            "/electrodomesticos/lavado-lavarropas-secarropas-lavavajillas/lavarropas",
            "/electrodomesticos/lavado-lavarropas-secarropas-lavavajillas/lavasecarropas",
            "/electrodomesticos/climatizacion/aire-acondicionado",
            "/celulares-notebooks-tecno/videojuegos/consolas",
        ],
        "max_paginas": 4,
    },
]

# Exclusiones estrictas de negocio
KIDS_RE = re.compile(
    r"\b(kids?|ni[ñn][oa]s?|infantil(?:es)?|beb[eé]s?|junior|jr|toddler|infant|youth|"
    r"preescolar|school|escolar|boys?|girls?|gs|ps|td|baby)\b",
    re.IGNORECASE,
)

EXCLUIR_GLOBAL_RE = re.compile(
    r"\b(colch[oó]n(?:es)?|sommier|respaldo|cer[aá]mic[oa]s?|porcelanato|grifer[ií]a|"
    r"inodoro|bidet|bacha|pintura|ladrillo|cemento|vuelo|hotel|paquete\s+tur[ií]stico|"
    r"boca\s+juniors|river\s+plate|club\s+atletico\s+boca|club\s+atletico\s+river|"
    r"camiseta\s+boca|camiseta\s+river|"
    r"movistar\s+tv|abono\s+mensual|portabilidad|plan\s+pospago|plan\s+prepago|chip\s+prepago)\b",
    re.IGNORECASE,
)

PLAN_FIBRA_RE = re.compile(
    r"\b(?:internet\s+movistar|movistar\s+fibra|fibra\s+\d+\s*(?:mb|gb))\b",
    re.IGNORECASE,
)

# Categorías de electro con tope duro en pesos (NO pueden entrar solo por % OFF tachado inflado)
CATEGORIAS_CON_TOPE_ESTRICTO_RE = re.compile(
    r"\b(aire\s+acondicionado|split|lavarropas?|lavasecarropas?|heladera|frigobar|freezer|"
    r"smart\s*tv|televisor|\btv\b|monitor|notebook|laptop|macbook|celular|smartphone|bicicleta)\b",
    re.IGNORECASE,
)

EXCLUIR_ELECTRO_RE = re.compile(
    r"\b(?:funda|vidrio|templado|cable|malla|correa|repuesto|adaptador|protector|"
    r"cargador|film|pava\s+silbadora|"
    r"set\s+de\s+herramientas)\b",
    re.IGNORECASE,
)

TIENDAS_LISTA_INFLADA_MAG = {"tienda newsan", "gadnic"}
MARCAS_LISTA_INFLADA_RE = re.compile(
    r"\b(?:atma|philco|noblex|sansei|liliana|peabody|gadnic|kanji|suono|dinax)\b",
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
    r"conjuntos?|musculosas?|camisas?|polleras?|vestidos?)\b",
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

TRIMMERS_RE = re.compile(
    r"\b(trimmer|cortadora\s+de\s+pelo|cortapelo|corta\s+pelo|cortabarba|cortacabello|"
    r"afeitadora|patillera|barbero|wmark|kemei|vgr)\b",
    re.IGNORECASE,
)

PRIORIDAD_ELECTRO_RE = re.compile(
    r"\b(celular|smartphone|notebook|laptop|macbook|tablet|ipad|tv|smart\s*tv|"
    r"heladera|frigobar|lavarropas|lavasecarropas|aire\s+acondicionado|split|inverter|"
    r"monitor|consola|ps5|xbox|nintendo\s+switch|placa\s+de\s+video|procesador|auricular(?:es)?)\b",
    re.IGNORECASE,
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


def _es_bloqueo_waf(status_code, text=""):
    if status_code in (202, 403, 429):
        return True
    if text and len(text) < 25_000 and WAF_RE.search(text):
        return True
    return False


def _talle_solo_ninos(titulo):
    """True si el título menciona únicamente talles numéricos de calzado <= 34."""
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


def _parsear_html_magento(html_text, base, nombre_tienda, ruta=""):
    soup = BeautifulSoup(html_text, "html.parser")
    cards = soup.select("li.product-item, div.product-item-info")
    encontrados = []
    vistos_urls = set()

    for card in cards:
        texto_low = card.get_text(" ", strip=True).lower()
        if any(s in texto_low for s in ("agotado", "sin stock", "out of stock", "no disponible")):
            continue

        link_el = card.select_one("a.product-item-link[href], a.product-item-photo[href], a[href$='.html']")
        name_el = card.select_one("strong.product-item-name, .product-item-name, .product-item-link")
        if not (link_el and name_el):
            continue

        titulo = html.unescape(name_el.get_text(" ", strip=True))
        titulo = re.sub(r"\s+\$\s*[\d\.,]+.*$", "", titulo).strip()
        if not titulo or len(titulo) < 4:
            continue

        href = (link_el.get("href") or "").strip()
        link = urllib.parse.urljoin(base + "/", href)
        if link in vistos_urls:
            continue
        vistos_urls.add(link)

        # Precio final y precio tachado estándar de Magento 2
        final_el = card.select_one('[data-price-type="finalPrice"]')
        old_el = card.select_one('[data-price-type="oldPrice"]')

        precio = 0
        if final_el:
            precio = parsear_precio_ar(final_el.get("data-price-amount") or final_el.get_text())
        if not precio:
            p_fb = card.select_one(".special-price .price, .price-final_price .price, span.price")
            if p_fb:
                precio = parsear_precio_ar(p_fb.get_text())

        precio_lista = precio
        if old_el:
            pl = parsear_precio_ar(old_el.get("data-price-amount") or old_el.get_text())
            if pl > precio:
                precio_lista = pl
        elif card.select_one(".old-price .price"):
            pl = parsear_precio_ar(card.select_one(".old-price .price").get_text())
            if pl > precio:
                precio_lista = pl

        if precio < PRECIO_MINIMO_ARS:
            continue

        img_el = card.select_one("img.product-image-photo")
        if img_el is None:
            for cand_img in card.select("img"):
                s_c = f"{cand_img.get('data-src') or ''} {cand_img.get('src') or ''}".lower()
                if any(b in s_c for b in ("cucarda", "promo", "badge", "sello", "placeholder", "data:")):
                    continue
                img_el = cand_img
                break
        imagen = None
        if img_el:
            for attr in ("data-src", "src"):
                raw = (img_el.get(attr) or "").strip()
                if (
                    raw
                    and not raw.startswith("data:")
                    and not any(b in raw.lower() for b in ("cucarda", "placeholder", "sello"))
                ):
                    imagen = urllib.parse.urljoin(base + "/", raw)
                    break

        descuento = round(((precio_lista - precio) / precio_lista) * 100) if precio_lista > precio else 0
        pid = card.get("data-product-id") or hashlib.md5(link.encode("utf-8")).hexdigest()[:12]
        slug_t = re.sub(r"[^A-Z0-9]", "", nombre_tienda.upper())

        encontrados.append({
            "uid": f"MAG_{slug_t}_{pid}",
            "tienda": nombre_tienda,
            "titulo": titulo,
            "precio": precio,
            "precio_lista": precio_lista,
            "descuento": descuento,
            "link": link,
            "imagen": imagen,
            "categoria": ruta,
        })

    return encontrados


def _scrapear_graphql(session, tienda):
    base = tienda["url"].rstrip("/")
    endpoint = f"{base}/graphql"
    page_size = tienda.get("page_size", 50)
    max_paginas = tienda.get("max_paginas", 10)
    turno = int(time.time() // (3 * 3600))
    slug_t = re.sub(r"[^A-Z0-9]", "", tienda["nombre"].upper())

    productos = []
    vistos_sku = set()
    total_pages = None
    pagina_inicio = 1

    for idx in range(max_paginas):
        if total_pages is not None and total_pages > max_paginas:
            page = ((turno * max_paginas + idx) % total_pages) + 1
        else:
            page = pagina_inicio + idx
            if total_pages is not None and page > total_pages:
                break

        query = (
            f'{{ products(filter: {{ price: {{ from: "{PRECIO_MINIMO_ARS}" }} }}, '
            f'pageSize: {page_size}, currentPage: {page}) {{ '
            'total_count items { name sku url_key stock_status image { url } small_image { url } '
            'price_range { minimum_price { regular_price { value } final_price { value } '
            'discount { percent_off } } } } } }'
        )
        try:
            r = session.post(endpoint, json={"query": query}, headers=HEADERS_JSON, timeout=TIMEOUT_REQ)
            if _es_bloqueo_waf(r.status_code, r.text):
                print(f"   ⚠️ {tienda['nombre']}: bloqueo WAF/HTTP {r.status_code} en GraphQL — corto tienda", flush=True)
                return productos, True
            if r.status_code != 200:
                print(f"   ⚠️ {tienda['nombre']}: GraphQL HTTP {r.status_code}", flush=True)
                break
            data = r.json()
        except Exception as e:
            print(f"   ⚠️ {tienda['nombre']}: error GraphQL p{page}: {e}", flush=True)
            break

        prod_obj = (data.get("data") or {}).get("products") or {}
        if total_pages is None:
            tc = prod_obj.get("total_count") or 0
            total_pages = max(1, (tc + page_size - 1) // page_size)

        items = prod_obj.get("items") or []
        if not items:
            break

        for it in items:
            if it.get("stock_status") and it.get("stock_status") != "IN_STOCK":
                continue
            sku = str(it.get("sku") or "").strip()
            if not sku or sku in vistos_sku:
                continue
            vistos_sku.add(sku)

            nombre = html.unescape(str(it.get("name") or "").strip())
            url_key = str(it.get("url_key") or "").strip()
            if not nombre or not url_key:
                continue

            mp = ((it.get("price_range") or {}).get("minimum_price") or {})
            final_val = parsear_precio_ar((mp.get("final_price") or {}).get("value"))
            reg_val = parsear_precio_ar((mp.get("regular_price") or {}).get("value"))
            if final_val < PRECIO_MINIMO_ARS:
                continue
            if reg_val < final_val:
                reg_val = final_val

            disc = int(round(((reg_val - final_val) / reg_val) * 100)) if reg_val > final_val else 0
            img_url = (it.get("image") or {}).get("url") or (it.get("small_image") or {}).get("url")
            if img_url and "placeholder" in img_url.lower():
                img_url = None

            productos.append({
                "uid": f"MAG_{slug_t}_{sku}",
                "tienda": tienda["nombre"],
                "titulo": nombre,
                "precio": final_val,
                "precio_lista": reg_val,
                "descuento": disc,
                "link": f"{base}/{url_key.lstrip('/')}.html",
                "imagen": img_url,
                "categoria": "electro",
            })

        time.sleep(0.5)

    return productos, False


def _cargar_mapa_opciones_movistar(session, base, attr_code):
    try:
        r = session.get(f"{base}/rest/V1/products/attributes/{attr_code}/options", headers=HEADERS_JSON, timeout=TIMEOUT_REQ)
        if r.status_code == 200:
            return {
                str(o.get("value")): str(o.get("label") or "").strip()
                for o in (r.json() or [])
                if isinstance(o, dict) and o.get("value") and o.get("label")
            }
    except Exception:
        pass
    return {}


def _limpiar_html_breve(valor, max_len=1200):
    if not valor:
        return ""
    txt = html.unescape(str(valor))
    txt = re.sub(r"<[^>]+>", " ", txt)
    txt = re.sub(r"\s+", " ", txt).strip()
    return txt[:max_len]


def _scrapear_rest(session, tienda):
    base = tienda["url"].rstrip("/")
    page_size = tienda.get("page_size", 50)
    max_paginas = tienda.get("max_paginas", 6)
    slug_t = re.sub(r"[^A-Z0-9]", "", tienda["nombre"].upper())
    productos = []
    vistos_sku = set()

    mapa_ram = _cargar_mapa_opciones_movistar(session, base, "movistar_rammemory") if "movistar" in base else {}
    mapa_mem = _cargar_mapa_opciones_movistar(session, base, "movistar_internalmemory") if "movistar" in base else {}

    for page in range(1, max_paginas + 1):
        params = {
            "searchCriteria[filter_groups][0][filters][0][field]": "status",
            "searchCriteria[filter_groups][0][filters][0][value]": "1",
            "searchCriteria[filter_groups][1][filters][0][field]": "price",
            "searchCriteria[filter_groups][1][filters][0][condition_type]": "gt",
            "searchCriteria[filter_groups][1][filters][0][value]": "0",
            "searchCriteria[pageSize]": str(page_size),
            "searchCriteria[currentPage]": str(page),
            "searchCriteria[sortOrders][0][field]": "price",
            "searchCriteria[sortOrders][0][direction]": "ASC",
        }
        try:
            r = session.get(f"{base}/rest/V1/products", params=params, headers=HEADERS_JSON, timeout=TIMEOUT_REQ)
            if _es_bloqueo_waf(r.status_code, r.text):
                print(f"   ⚠️ {tienda['nombre']}: bloqueo WAF/HTTP {r.status_code} en REST — corto tienda", flush=True)
                return productos, True
            if r.status_code != 200:
                print(f"   ⚠️ {tienda['nombre']}: REST HTTP {r.status_code}", flush=True)
                break
            data = r.json()
        except Exception as e:
            print(f"   ⚠️ {tienda['nombre']}: error REST p{page}: {e}", flush=True)
            break

        items = data.get("items") or []
        if not items:
            break

        for it in items:
            if it.get("status") != 1:
                continue
            sku = str(it.get("sku") or it.get("id") or "").strip()
            if not sku or sku in vistos_sku:
                continue
            vistos_sku.add(sku)

            nombre = html.unescape(str(it.get("name") or "").strip())
            attrs = {a.get("attribute_code"): a.get("value") for a in (it.get("custom_attributes") or []) if isinstance(a, dict)}
            url_key = str(attrs.get("url_key") or "").strip()
            if not nombre or not url_key:
                continue

            precio_reg = parsear_precio_ar(it.get("price"))
            precio_esp = parsear_precio_ar(attrs.get("special_price")) if attrs.get("special_price") else 0
            precio = precio_esp if (precio_esp >= PRECIO_MINIMO_ARS and (not precio_reg or precio_esp < precio_reg)) else precio_reg
            if precio < PRECIO_MINIMO_ARS:
                continue
            precio_lista = max(precio, precio_reg)
            desc = int(round(((precio_lista - precio) / precio_lista) * 100)) if precio_lista > precio else 0

            small_img = str(attrs.get("small_image") or "").strip()
            imagen = None
            if small_img and small_img != "no_selection":
                imagen = f"{base}/media/catalog/product{small_img if small_img.startswith('/') else '/' + small_img}"

            partes_desc = []
            ram_lbl = mapa_ram.get(str(attrs.get("movistar_rammemory") or ""))
            mem_lbl = mapa_mem.get(str(attrs.get("movistar_internalmemory") or ""))
            if ram_lbl:
                partes_desc.append(f"RAM {ram_lbl}")
            if mem_lbl:
                partes_desc.append(f"Almacenamiento {mem_lbl}")
            for k_d in ("short_description", "meta_description", "description"):
                limpio = _limpiar_html_breve(attrs.get(k_d), max_len=800)
                if limpio:
                    partes_desc.append(limpio)

            productos.append({
                "uid": f"MAG_{slug_t}_{sku}",
                "tienda": tienda["nombre"],
                "titulo": nombre,
                "precio": precio,
                "precio_lista": precio_lista,
                "descuento": desc,
                "link": f"{base}/{url_key.lstrip('/')}.html",
                "imagen": imagen,
                "categoria": "electro",
                "descripcion": " | ".join(partes_desc)[:1200],
            })

        if len(items) < page_size:
            break
        time.sleep(0.6)

    return productos, False


def _scrapear_html(session, tienda):
    base = tienda["url"].rstrip("/")
    max_paginas = tienda.get("max_paginas", 2)
    productos = []
    vistos_links = set()

    for ruta in tienda.get("rutas", []):
        for page in range(1, max_paginas + 1):
            sep = "&" if "?" in ruta else "?"
            params = []
            if "product_list_order=" not in ruta and not tienda.get("sin_orden"):
                params.append("product_list_order=price&product_list_dir=asc")
            if page > 1:
                params.append(f"p={page}")
            url = f"{base}{ruta}{sep}{'&'.join(params)}" if params else f"{base}{ruta}"
            hdrs_req = dict(HEADERS_HTML)
            hdrs_req["Referer"] = f"{base}/"
            try:
                r = session.get(url, headers=hdrs_req, timeout=TIMEOUT_REQ)
                if _es_bloqueo_waf(r.status_code, r.text):
                    print(f"   ⚠️ {tienda['nombre']}: bloqueo WAF/HTTP {r.status_code} en {ruta} — corto tienda", flush=True)
                    return productos, True
                if r.status_code != 200:
                    break
            except requests.RequestException as e:
                print(f"   ⚠️ {tienda['nombre']}: error red en {ruta}: {e}", flush=True)
                break

            items = _parsear_html_magento(r.text, base, tienda["nombre"], ruta=ruta)
            if not items:
                break

            nuevos = 0
            for it in items:
                if it["link"] in vistos_links:
                    continue
                vistos_links.add(it["link"])
                productos.append(it)
                nuevos += 1

            if page < max_paginas:
                if nuevos == 0:
                    break
                time.sleep(PAUSA_REQ)

        time.sleep(0.4)

    _enriquecer_desc_celulares_magento(session, productos, max_fetches=12)
    return productos, False


_CELU_PDP_MAG_RE = re.compile(
    r"\b(?:celular|smartphone|iphone|galaxy\s*[saz]\d+|moto\s*[ge]\d+|motorola\s+edge|"
    r"razr\s*\d+|redmi|poco|xiaomi|camon|tecno|infinix|nubia|zte|honor|realme|oppo|tcl|pixel\s*\d+)\b",
    re.IGNORECASE,
)
_ACC_CELU_MAG_RE = re.compile(
    r"\b(?:funda|vidrio|templado|cargador|cable|auricular|film|protector|soporte|malla|correa|carcasa|tablet|ipad|usado|reacondicionado)\b",
    re.IGNORECASE,
)
_RAM_EXPL_MAG_RE = re.compile(
    r"\b(?:2|3|4|6|8|12|16)\s*gb\b|\b(?:32|64|128|256|512)\s*gb\b|\b(?:2|3|4|6|8|12|16)\s*/\s*(?:32|64|128|256|512)\b|\b(?:32|64|128|256|512)\s*/\s*(?:2|3|4|6|8|12|16)\b",
    re.IGNORECASE,
)
_SPEC_SNIP_MAG_RE = re.compile(
    r".{0,25}(?:\b(?:memoria\s+)?ram\s*:?\s*\d{1,2}\s*gb\b|\b\d{1,2}\s*gb\s*(?:de\s+)?ram\b|\b(?:120|144|90)\s*hz\b|\b(?:amoled|oled|poled|snapdragon|dimensity|exynos|helio\s*g\d+)\b).{0,35}",
    re.IGNORECASE,
)


def _enriquecer_desc_celulares_magento(session, productos, max_fetches=12):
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
        if not _CELU_PDP_MAG_RE.search(titulo) or _ACC_CELU_MAG_RE.search(titulo):
            continue
        if _RAM_EXPL_MAG_RE.search(f"{titulo} {item.get('descripcion', '')}"):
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
                '#description, .product.attribute.description, .additional-attributes-wrapper, '
                'table.additional-attributes, [itemprop="description"], .product-info-main .overview'
            )
            txt = re.sub(r"\s+", " ", " ".join(b.get_text(" ", strip=True) for b in bloques))
            vistos_s = set()
            for m in _SPEC_SNIP_MAG_RE.finditer(txt):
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


def evaluar_producto(item, rubro, previo_ult):
    titulo = item["titulo"]
    precio = item["precio"]
    desc = item["descuento"]
    url = item.get("link", "")
    cat = item.get("categoria", "")

    if EXCLUIR_GLOBAL_RE.search(f"{titulo} {url} {cat}"):
        return False, "", 0
    if KIDS_RE.search(f"{titulo} {url} {cat}") or _talle_solo_ninos(titulo):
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

    # Regla universal cross-rubro: monitores, TVs, celus, bicis, etc. se detectan en CUALQUIER tienda
    # Para celulares y electro con ficha, incluye descripción/características cuando están disponibles
    if not EXCLUIR_ELECTRO_RE.search(t_low) and not es_acc_electro_grande and TIENE_CORE and core is not None:
        extra_ctx = f"{cat} {item.get('descripcion', '')}".strip()
        tag_target = core.detectar_precio_target(titulo, precio, extra_ctx)
        if tag_target:
            return True, f"TARGET: {tag_target}", 120 + desc
        core.registrar_casi_tope(item.get("tienda", ""), titulo, precio, extra_ctx)

    # Colchones / sommiers: SOLO por parámetros objetivo, nunca por % inflado
    if re.search(r"\b(colch[oó]n(?:es)?|sommier|cama\s+con\s+carro)\b", t_low):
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

    # Rubro electro
    # Permitir plan de fibra Movistar (luego ejecutar_magento manda máximo 1 por corrida)
    if PLAN_FIBRA_RE.search(titulo):
        if desc >= 40 or caida_hist >= 25 or precio <= 25_000:
            return True, "PLAN_FIBRA", max(desc, 50)
        return False, "", 0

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
        tienda_low in TIENDAS_LISTA_INFLADA_MAG
        or bool(MARCAS_LISTA_INFLADA_RE.search(t_low))
        or precio < 30_000
    )
    desc_req = 75 if es_inflada else 70
    hist_req = 40 if es_inflada else 35
    if desc >= desc_req or caida_hist >= hist_req:
        return True, f"ELECTRO -{max(desc, caida_hist)}%", max(desc, caida_hist)
    return False, "", 0


def _orden_talle_magento(lbl):
    s = str(lbl or "").strip().upper()
    m = re.match(r"^(\d+(?:[.,]\d+)?)", s)
    if m:
        return (0, float(m.group(1).replace(",", ".")), s)
    orden_letras = {"XXS": 1, "XS": 2, "S": 3, "M": 4, "L": 5, "XL": 6, "XXL": 7, "2XL": 7, "XXXL": 8, "3XL": 8, "4XL": 9, "UNICO": 20, "U": 20}
    return (1, orden_letras.get(s, 99), s)


def _extraer_talles_de_config_json(cfg):
    if not isinstance(cfg, dict):
        return []
    attrs = cfg.get("attributes") or {}
    if not isinstance(attrs, dict):
        return []
    talles_ok = []
    # 1) Preferir atributos explícitos de talle / size
    for attr in attrs.values():
        if not isinstance(attr, dict):
            continue
        meta = f"{attr.get('code', '')} {attr.get('label', '')}".lower()
        if any(k in meta for k in ("talle", "talla", "size", "numeracion", "número", "numero")):
            for opt in (attr.get("options") or []):
                if not isinstance(opt, dict):
                    continue
                lbl = str(opt.get("label") or "").strip()
                prods = opt.get("products") or []
                if lbl and prods and lbl not in talles_ok:
                    talles_ok.append(lbl)
    # 2) Fallback: atributo único cuyos labels parecen talles de calzado/ropa (Solo Deportes custom)
    if not talles_ok:
        pat_talle = re.compile(r"^(?:\d{2}(?:[.,]5)?|XXS|XS|S|M|L|XL|XXL|2XL|3XL|4XL|XXXL|UNICO|U)(?:\s*(?:AR|ARG|US|UK|EU))?$", re.I)
        for attr in attrs.values():
            if not isinstance(attr, dict):
                continue
            opts = [o for o in (attr.get("options") or []) if isinstance(o, dict) and str(o.get("label") or "").strip()]
            if not opts:
                continue
            hits = sum(1 for o in opts if pat_talle.match(str(o.get("label") or "").strip()))
            if hits >= max(1, int(len(opts) * 0.6)):
                for opt in opts:
                    lbl = str(opt.get("label") or "").strip()
                    prods = opt.get("products") or []
                    if lbl and prods and lbl not in talles_ok:
                        talles_ok.append(lbl)
    return talles_ok


def extraer_talles_magento_html(texto_html):
    """Extrae talles disponibles con stock desde una PDP Magento 2 (jsonConfig, spConfig, swatches HTML o select)."""
    if not texto_html:
        return []
    dec = json.JSONDecoder()
    # Revisar HTML crudo y versión desescapada (por data-mage-init con &quot;)
    fuentes = [texto_html]
    if "&quot;jsonConfig&quot;" in texto_html or "&quot;spConfig&quot;" in texto_html:
        fuentes.append(html.unescape(texto_html))

    for src in fuentes:
        for key in ("jsonConfig", "spConfig"):
            for m in re.finditer(rf'"{key}"\s*:\s*\{{', src):
                pos = m.end() - 1
                try:
                    cfg, _ = dec.raw_decode(src, pos)
                except Exception:
                    continue
                talles = _extraer_talles_de_config_json(cfg)
                if talles:
                    return sorted(talles, key=_orden_talle_magento)

    # Fallback HTML: swatches o select de talle/size (ignorando opciones deshabilitadas o placeholders)
    try:
        soup = BeautifulSoup(texto_html, "html.parser")
        talles_html = []
        skip_re = re.compile(r"^(elegi|elige|seleccion|choose|select|\-\-|talle$|size$)", re.I)
        for wrap in soup.select('[data-attribute-code], .swatch-attribute'):
            code = f"{wrap.get('data-attribute-code') or ''} {wrap.get('attribute-code') or ''} {' '.join(wrap.get('class') or [])}".lower()
            if not any(k in code for k in ("talle", "talla", "size", "numeracion")):
                continue
            for sw in wrap.select('[data-option-label], .swatch-option'):
                clases = " ".join(sw.get("class") or []).lower()
                if any(b in clases for b in ("disabled", "out-of-stock", "agotado", "sin-stock")):
                    continue
                if sw.has_attr("disabled") or str(sw.get("aria-disabled") or "").lower() == "true":
                    continue
                lbl = (sw.get("data-option-label") or sw.get("option-label") or sw.get("aria-label") or sw.get_text(" ", strip=True) or "").strip()
                if lbl and len(lbl) <= 18 and not skip_re.match(lbl) and lbl not in talles_html:
                    talles_html.append(lbl)
        if talles_html:
            return sorted(talles_html, key=_orden_talle_magento)

        for sel in soup.select('select[name^="super_attribute"], select[id*="talle" i], select[id*="size" i], select[data-selector*="super_attribute"]'):
            meta = f"{sel.get('name') or ''} {sel.get('id') or ''} {sel.get('aria-label') or ''}".lower()
            # Si hay varios super_attribute, validar que al menos uno parezca talle o que las opciones sean talles
            pat_talle = re.compile(r"^(?:\d{2}(?:[.,]5)?|XXS|XS|S|M|L|XL|XXL|2XL|3XL|4XL|XXXL|UNICO|U)(?:\s*(?:AR|ARG|US|UK|EU))?$", re.I)
            cands = []
            for opt in sel.select("option"):
                val = (opt.get("value") or "").strip()
                if not val or opt.has_attr("disabled"):
                    continue
                lbl = opt.get_text(" ", strip=True)
                lbl = re.sub(r"\s*\((?:sin stock|agotado)\)\s*$", "", lbl, flags=re.I).strip()
                if not lbl or len(lbl) > 18 or skip_re.match(lbl):
                    continue
                if lbl not in cands:
                    cands.append(lbl)
            if not cands:
                continue
            es_talle_meta = any(k in meta for k in ("talle", "talla", "size"))
            hits = sum(1 for c in cands if pat_talle.match(c))
            if es_talle_meta or hits >= max(1, int(len(cands) * 0.6)):
                return sorted(cands, key=_orden_talle_magento)
    except Exception:
        pass
    return []


def _enriquecer_detalle_magento(item):
    """Obtiene cuotas sin interés reales (ej. Rodó 18 cuotas s/int), talles e imagen og:image si falta."""
    link = (item or {}).get("link") or ""
    if not link.startswith("http"):
        return
    try:
        r = requests.get(link, headers=HEADERS_HTML, timeout=8)
        if r.status_code != 200:
            return
        texto_html = r.text
        # 1) Imagen og:image si faltaba
        if not item.get("imagen"):
            m_og = re.search(r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']', texto_html, re.I)
            if not m_og:
                m_og = re.search(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image["\']', texto_html, re.I)
            if m_og and m_og.group(1).startswith("http"):
                item["imagen"] = m_og.group(1).strip()

        # 1b) Talles disponibles desde PDP Magento (Open Sports / Trip Store / Solo Deportes)
        if not item.get("talles"):
            talles_ok = extraer_talles_magento_html(texto_html)
            if talles_ok:
                item["talles"] = talles_ok

        # 2) Mejor plan de cuotas sin interés (excluye 1 cuota / 1 pago)
        texto_plano = re.sub(r"<[^>]+>", " ", html.unescape(texto_html))
        texto_plano = re.sub(r"\s+", " ", texto_plano)
        mejor_n = 0
        mejor_val = ""
        for m in re.finditer(
            r"(?:hasta\s+)?(\d{1,2})\s*(?:cuotas?|x)\s*sin\s*inter[eé]s(?:\s*(?:de|:)\s*:?\s*(\$[\s\d.,]+))?",
            texto_plano,
            re.I,
        ):
            n = int(m.group(1))
            if 3 <= n <= 36 and n > mejor_n:
                mejor_n = n
                raw_val = (m.group(2) or "").strip()
                mejor_val = re.sub(r"\s+", "", raw_val) if raw_val else ""
        if mejor_n >= 3:
            if item.get("precio", 0) > 0:
                cuota_val = round(item["precio"] / mejor_n)
                item["cuotas_txt"] = f"hasta {mejor_n} cuotas s/interés de {pesos(cuota_val)}"
            else:
                item["cuotas_txt"] = f"hasta {mejor_n} cuotas s/interés"
    except Exception:
        return


def _enviar_alerta(item, etiqueta, previo_ult, dry_run=False):
    if not dry_run and (not item.get("cuotas_txt") or not item.get("talles")):
        _enriquecer_detalle_magento(item)
    etiqueta_vis = "PLAN FIBRA MOVISTAR" if etiqueta == "PLAN_FIBRA" else etiqueta
    linea_lista = (
        f"💸 Lista: <s>{pesos(item['precio_lista'])}</s> (-{item['descuento']}%)\n"
        if item["precio_lista"] > item["precio"] else ""
    )
    linea_hist = (
        f"📉 Bajó desde {pesos(previo_ult)}\n"
        if previo_ult and previo_ult > item["precio"] else ""
    )
    linea_cuotas = (
        f"💳 Financiación: {html.escape(item['cuotas_txt'])}\n"
        if item.get("cuotas_txt") else ""
    )
    linea_talles = (
        f"📏 Talles: {html.escape(', '.join(item['talles'][:14]))}\n"
        if item.get("talles") else ""
    )
    es_rodo_alerta = "rodo" in (item.get("link") or "").lower() or bool(re.search(r"\brod[oó]\b", item.get("tienda", ""), re.I))
    linea_envio = "📍 Envío limitado: solo CABA y Bs. As.\n" if es_rodo_alerta else ""
    mensaje = (
        f"🛍️ <b>Oferta en {html.escape(item['tienda'])}</b>\n"
        f"📂 {html.escape(etiqueta_vis)}\n\n"
        f"📦 <b>{html.escape(item['titulo'])}</b>\n"
        f"{linea_lista}"
        f"💰 <b>Precio: {pesos(item['precio'])}</b>\n"
        f"{linea_cuotas}"
        f"{linea_talles}"
        f"{linea_envio}"
        f"{linea_hist}\n"
        f"🔗 <a href='{html.escape(item['link'], quote=True)}'>Ver en {html.escape(item['tienda'])}</a>"
    )
    if dry_run:
        resumen = re.sub(r"<[^>]+>", "", mensaje).replace("\n", " | ")[:180]
        print(f"   [DRY-RUN] {resumen}", flush=True)
        return True
    if TIENE_CORE and core is not None:
        return bool(core.enviar_telegram_seguro(mensaje, foto=item.get("imagen")))
    print(f"   [NO-CORE] {mensaje}", flush=True)
    return False


def ejecutar_magento(dry_run=False, solo_rubro=""):
    rubros_filtro = {r.strip().lower() for r in solo_rubro.split(",") if r.strip()}
    if rubros_filtro:
        sufijo = sorted(rubros_filtro)[0]
        archivo_vistos = f"vistos_magento_{sufijo}.json"
        archivo_historial = f"historial_magento_{sufijo}.json"
        tiendas_corrida = [t for t in TIENDAS_MAGENTO if t["rubro"].lower() in rubros_filtro]
    else:
        archivo_vistos = ARCHIVO_VISTOS
        archivo_historial = ARCHIVO_HISTORIAL
        tiendas_corrida = list(TIENDAS_MAGENTO)

    print(f"\n🏬 Escaneando {len(tiendas_corrida)} tiendas Magento ({solo_rubro or 'todas'})...", flush=True)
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

    with requests.Session() as session:
        for tienda in tiendas_corrida:
            metodo = tienda["metodo"]
            if metodo == "graphql":
                items, bloqueada = _scrapear_graphql(session, tienda)
            elif metodo == "rest":
                items, bloqueada = _scrapear_rest(session, tienda)
            else:
                items, bloqueada = _scrapear_html(session, tienda)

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
            modelos_enviados = set()
            color_ruido = {
                "negro", "negra", "blanco", "blanca", "gris", "azul", "verde", "rojo", "roja",
                "amarillo", "amarilla", "dorado", "dorada", "plateado", "celeste", "violeta",
                "rosa", "beige", "titanio", "titanium", "lavanda", "lavender", "naranja",
                "black", "white", "grey", "gray", "blue", "green", "red", "yellow", "gold",
                "silver", "pink", "purple", "orange", "interestelar", "interstellar", "cyber",
                "shadow", "midnight", "mindnight", "olive", "cream", "graphite", "phantom",
            }
            fibra_enviada = False
            es_rodo = "rodo" in (tienda.get("url") or "").lower() or bool(re.search(r"\brod[oó]\b", tienda.get("nombre", ""), re.I))
            filtros_bsas_enviados = set()
            for _, item, etiqueta, previo_ult in candidatos:
                if enviadas_tienda >= MAX_ALERTAS_POR_TIENDA:
                    break
                if etiqueta == "PLAN_FIBRA":
                    if fibra_enviada:
                        continue
                cat_filtro = ""
                if es_rodo:
                    if TIENE_CORE and core is not None and hasattr(core, "categoria_filtro_electro"):
                        cat_filtro = core.categoria_filtro_electro(item["titulo"], etiqueta)
                    else:
                        cat_filtro = re.sub(r"[^a-z0-9]+", " ", (etiqueta or item["titulo"]).lower()).strip()
                    if cat_filtro in filtros_bsas_enviados:
                        continue
                clave_tit = re.sub(r"[^a-z0-9]+", " ", item["titulo"].lower()).strip()
                toks_mod = [
                    w for w in re.findall(r"[a-z0-9]+", item["titulo"].lower())
                    if w not in color_ruido
                ]
                clave_mod = " ".join(toks_mod[:6])
                if clave_tit in titulos_enviados or (clave_mod and clave_mod in modelos_enviados):
                    continue
                try:
                    if _enviar_alerta(item, etiqueta, previo_ult, dry_run=dry_run):
                        titulos_enviados.add(clave_tit)
                        if clave_mod:
                            modelos_enviados.add(clave_mod)
                        if etiqueta == "PLAN_FIBRA":
                            fibra_enviada = True
                        if es_rodo and cat_filtro:
                            filtros_bsas_enviados.add(cat_filtro)
                        if not dry_run:
                            vistos[item["uid"]] = {"exp": ahora + TTL_ENVIADO, "precio": item["precio"]}
                        enviadas_tienda += 1
                        total_enviadas += 1
                        print(f"   📤 MAG ({item['tienda']}): {item['titulo'][:45]} | {pesos(item['precio'])} | {etiqueta}", flush=True)
                        if not dry_run:
                            time.sleep(0.8)
                except Exception as e:
                    print(f"   ⚠️ Error Telegram MAG ({item['uid']}): {e}", flush=True)

    if not dry_run:
        guardar_json(archivo_vistos, vistos)
        guardar_json(archivo_historial, historial)

    if TIENE_CORE and core is not None:
        core.imprimir_casi_topes_vtex()
    print(f"✅ Magento finalizado. Revisados: {total_revisados} | Alertas enviadas: {total_enviadas}", flush=True)
    return total_enviadas


def main():
    parser = argparse.ArgumentParser(description="Scanner tiendas Magento 2 (Deportes / Electro)")
    parser.add_argument("--reset", action="store_true", help="Borra vistos e historial Magento")
    parser.add_argument("--dry-run", action="store_true", help="No envía a Telegram ni guarda estado")
    parser.add_argument("--solo-rubro", default="", help="Filtrar rubro (ej: electro, deportes)")
    args = parser.parse_args()

    rubros_filtro = {r.strip().lower() for r in args.solo_rubro.split(",") if r.strip()}
    if rubros_filtro:
        sufijo = sorted(rubros_filtro)[0]
        archivos_reset = (f"vistos_magento_{sufijo}.json", f"historial_magento_{sufijo}.json")
    else:
        archivos_reset = (ARCHIVO_VISTOS, ARCHIVO_HISTORIAL)

    if args.reset and not args.dry_run:
        for f in archivos_reset:
            if os.path.exists(f):
                os.remove(f)
        print(f"🧹 Estado Magento reseteado ({archivos_reset[0]}).", flush=True)

    ejecutar_magento(dry_run=args.dry_run, solo_rubro=args.solo_rubro)


if __name__ == "__main__":
    main()
