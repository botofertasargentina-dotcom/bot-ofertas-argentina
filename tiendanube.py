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
DESCUENTO_MIN_TIENDANUBE = 65      # Mínimo % sobre precio tachado para otras figuras (salvo topes ya aclarados)
CAIDA_HISTORIAL_TN = 0.70          # Alerta si cayó >=30% vs su propio historial
REAVISO_CAIDA_EXTRA = 0.80         # Solo reavisa si baja otro >=20%
PRECIO_MINIMO_ARS = 2_000          # Permite Blokees chicos < $6.5k
MAX_ALERTAS_POR_TIENDA_TN = 6      # Hasta 6 joyas por tienda (mientras se arma el catálogo de figuras)
MAX_ALERTAS_POR_TIENDA_INDU = 3    # Máximo 3 gangas selectivas por tienda de indumentaria
PRECIO_MIN_INDU = 15_000           # Piso para indumentaria masculina selectiva
DESC_MIN_INDU = 65                 # Descuento mínimo en prendas/calzado de indumentaria
DESC_MIN_INDU_ACC = 75             # Accesorios/ropa interior exigen >=75% OFF
CAIDA_HISTORIAL_INDU = 0.65        # Alerta si cayó >=35% vs historial
CAIDA_HISTORIAL_INDU_ACC = 0.60    # Accesorios exigen >=40% caída histórica
MAX_PAGINAS_POR_RUTA = 3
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
    {
        "nombre": "Q Point",
        "url": "https://qpoint.com.ar",
        "rubro": "perfumeria",
        "rutas": ["/sale/sale-perfumes/", "/sale/", "/perfumes/"],
    },
    {"nombre": "Club del Cómic", "url": "https://www.clubdelcomic.com.ar", "rubro": "coleccionables", "rutas": ["/ofertas/", "/productos/"]},
    {"nombre": "Crossover", "url": "https://www.crossovercomics.com.ar", "rubro": "coleccionables", "rutas": ["/ofertas/", "/productos/"]},
    {
        "nombre": "Somos Los Juguetes",
        "url": "https://www.somoslosjuguetes.com",
        "rubro": "coleccionables",
        "rutas": [
            "/categorias/figuras-coleccionables/",
            "/categorias/personajes-y-figuras/",
            "/juguetes-del-mes/",
            "/productos/",
        ],
    },
    {"nombre": "Zampaku", "url": "https://zampaku.com.ar", "rubro": "coleccionables", "rutas": ["/hasbro/", "/blokees/", "/hot-toys/", "/productos/"]},
    {"nombre": "Blinktrashh", "url": "https://www.blinktrashh.com.ar", "rubro": "coleccionables", "rutas": ["/hot-toys/", "/blokees/", "/bandai/", "/productos/"]},
    {"nombre": "All4Toys", "url": "https://www.all4toys.com.ar", "rubro": "coleccionables", "rutas": ["/figuras-de-coleccion/", "/productos/"]},
    {"nombre": "Somos Shift", "url": "https://www.somosshift.com.ar", "rubro": "coleccionables", "rutas": ["/figuras-coleccionables/", "/productos/"]},
    {"nombre": "Polybius", "url": "https://www.polybiustore.com.ar", "rubro": "coleccionables", "rutas": ["/figuras_y_juguetes/funko/", "/figuras_y_juguetes/", "/productos/"]},
    {"nombre": "Multiversos", "url": "https://www.multiversostoys.com.ar", "rubro": "coleccionables", "rutas": ["/juegos-y-juguetes/figuras-y-coleccionables/", "/productos/"]},
    {"nombre": "Elektra Comics", "url": "https://www.elektracomics.com.ar", "rubro": "coleccionables", "rutas": ["/productos/"]},
    {"nombre": "La Revistería", "url": "https://www.larevisteria.com", "rubro": "coleccionables", "rutas": ["/figuras/", "/merchandising/", "/productos/"]},
    {"nombre": "ToysToing", "url": "https://toystoing.com.ar", "rubro": "coleccionables", "rutas": ["/productos/"]},
    {"nombre": "Game City Comics", "url": "https://www.gamecitycomics.com.ar", "rubro": "coleccionables", "rutas": ["/ofertas/", "/productos/"]},
    {"nombre": "Hadriatica", "url": "https://hadriatica.com", "rubro": "coleccionables", "rutas": ["/productos/"]},
    {"nombre": "FavJuguetes", "url": "https://favjuguetes.com.ar", "rubro": "coleccionables", "rutas": ["/funko-pop/", "/banpresto-kbebc/", "/jugueteria/munecos-y-figuras/", "/productos/"]},
    {"nombre": "Moto Delta", "url": "https://motodelta.com.ar", "rubro": "cascos", "rutas": ["/cascos/"]},
    {"nombre": "Boulevard Moto", "url": "https://www.boulevardmoto.com.ar", "rubro": "cascos", "rutas": ["/cascos/"]},
    {"nombre": "VXV Motos", "url": "https://vxvmotos.com.ar", "rubro": "cascos", "rutas": ["/cascos/"]},
    {"nombre": "Tienda MTG", "url": "https://tiendamtg.com.ar", "rubro": "cascos", "rutas": ["/cascos/"]},
    {"nombre": "Motomercado", "url": "https://www.motomercado.com.ar", "rubro": "cascos", "rutas": ["/cascos/"]},
    {"nombre": "Muvin", "url": "https://www.muvin.com.ar", "rubro": "cascos", "rutas": ["/cascos/"]},
    {"nombre": "FAS Motos", "url": "https://fasmotos.com.ar", "rubro": "cascos", "rutas": ["/cascos4/"]},
    {"nombre": "LocuraMagic", "url": "https://www.locuramagic.com", "rubro": "coleccionables", "rutas": ["/productos/"]},
    {"nombre": "Neumáticos Gallo", "url": "https://tienda.neumaticosgallo.com.ar", "rubro": "neumaticos", "rutas": ["/productos/"]},
    {"nombre": "Bensimon", "url": "https://www.bensimon.com.ar", "rubro": "indumentaria", "rutas": ["/productos/", "/coleccion/remeras-y-chombas/", "/coleccion/buzos-y-joggings/", "/calzado/zapatillas/"]},
    {"nombre": "Key Biscayne", "url": "https://www.keybiscayne.com.ar", "rubro": "indumentaria", "rutas": ["/sale/", "/productos/"]},
    {"nombre": "Prototype", "url": "https://www.prototype.com.ar", "rubro": "indumentaria", "rutas": ["/sale/", "/hombre/", "/productos/"]},
    # Nuevas tiendas verificadas (200 OK, sin WAF)
    {"nombre": "Educando", "url": "https://www.educando.com.ar", "rubro": "coleccionables", "rutas": ["/ofertas/", "/productos/"]},
    {"nombre": "Osito Azul", "url": "https://www.ositoazul.com.ar", "rubro": "coleccionables", "rutas": ["/lego/", "/ofertas/", "/productos/"]},
    {"nombre": "CityKids", "url": "https://www.citykids.com.ar", "rubro": "coleccionables", "rutas": ["/lego/", "/ofertas/", "/productos/"]},
    {"nombre": "Waterdog", "url": "https://www.waterdog.com.ar", "rubro": "outdoor", "rutas": ["/termos/", "/sale/", "/productos/"]},
    {"nombre": "Morph", "url": "https://www.morph.com.ar", "rubro": "outdoor", "rutas": ["/sale/", "/productos/"]},
    {"nombre": "Saucony AR", "url": "https://www.saucony.com.ar", "rubro": "indumentaria", "rutas": ["/sale/", "/productos/"]},
    {"nombre": "Billabong AR", "url": "https://www.billabong.com.ar", "rubro": "indumentaria", "rutas": ["/sale/", "/productos/"]},
    {"nombre": "Jugueterías Cachavacha", "url": "https://www.cachavacha.com", "rubro": "coleccionables", "rutas": ["/ofertas/", "/lego/", "/productos/"]},
    {"nombre": "Yenny El Ateneo", "url": "https://www.yenny-elateneo.com", "rubro": "coleccionables", "rutas": ["/productos/"]},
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

KIDS_RE = re.compile(
    r"\b(kids?|ni[ñn][oa]s?|infantil(?:es)?|beb[eé]s?|junior|jr|youth|toddler|boys?|girls?|escolar|school|baby)\b",
    re.IGNORECASE,
)

EXCLUIR_GLOBAL_INDU_RE = re.compile(
    r"\b(colch[oó]n(?:es)?|sommier|cer[aá]mic[oa]s?|grifer[ií]a|viaje|boca|river)\b",
    re.IGNORECASE,
)

ACCESORIOS_INDU_RE = re.compile(
    r"\b(gorra|visera|piluso|medias?|soquetes?|cintur[oó]n(?:es)?|billeteras?|llaveros?|"
    r"bufandas?|cuellitos?|mochilas?|bolsos?|ri[ñn]oneras?|b[oó]xers?|calzoncillos?|"
    r"slips?|ojotas?|sandalias?|perfumes?|fragancias?)\b",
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


def _upgrade_img_tn(url):
    if not url:
        return url
    if url.startswith("//"):
        url = f"https:{url}"
    # Tiendanube suele mandar thumbnails chicos (-100-0 / -240-0 / -320-0); subir a 1024x1024
    return re.sub(r"-\d{2,4}-(?:0|\d{2,4})(\.(?:jpg|jpeg|png|webp))", r"-1024-1024\1", url, flags=re.I)


def _extraer_imagen_card(card, base):
    img = card.select_one("img.js-item-image, img.item-image, img")
    if not img:
        return None
    for attr in ("data-srcset", "srcset"):
        raw = (img.get(attr) or "").strip()
        if raw:
            partes = [p.strip().split(" ")[0] for p in raw.split(",") if p.strip() and not p.strip().startswith("data:")]
            if partes:
                elegida = partes[-1]  # mayor resolución
                return _upgrade_img_tn(urllib.parse.urljoin(base + "/", elegida) if not elegida.startswith(("http", "//")) else elegida)
    for attr in ("data-src", "src"):
        raw = (img.get(attr) or "").strip()
        if raw and not raw.startswith("data:"):
            return _upgrade_img_tn(urllib.parse.urljoin(base + "/", raw) if not raw.startswith(("http", "//")) else raw)
    return None


_PERFUMERIAS_COMP_VTEX = (
    ("Shop Gallery", "https://www.shopgallery.com"),
    ("Perfumerías Rouge", "https://www.perfumeriasrouge.com"),
    ("Juleriaque", "https://www.juleriaque.com.ar"),
    ("Beauty 24", "https://www.beauty24.com.ar"),
)
_RUIDO_PERF_COMP = {
    "de", "del", "la", "el", "los", "las", "for", "her", "him", "woman", "women", "men", "man",
    "hombre", "mujer", "unisex", "eau", "parfum", "toilette", "edp", "edt", "elixir", "vap",
    "vaporizador", "spray", "set", "cofre", "estuche", "edicion", "limitada", "refill", "tester",
}


def _tokens_perfume_comp(texto):
    t = re.sub(r"[^a-z0-9]+", " ", (texto or "").lower())
    return [w for w in t.split() if len(w) >= 3 and w not in _RUIDO_PERF_COMP and not re.match(r"^\d+ml$", w)]


def _enriquecer_ml_tiendanube(item):
    """Lee LS.variants en la PDP de Tiendanube para agregar el ml exacto de la variante en oferta."""
    link = (item or {}).get("link") or ""
    if not link.startswith("http"):
        return
    base_link = link.partition("#")[0].partition("?")[0]
    precio = int(item.get("precio") or 0)
    try:
        r = requests.get(base_link, headers=HEADERS, timeout=10)
        if r.status_code != 200:
            return
        m = re.search(r"LS\.variants\s*=\s*(\[.*?\]);", r.text, re.S)
        if not m:
            return
        vars_ = json.loads(m.group(1))
        if not isinstance(vars_, list) or not vars_:
            return
        disponibles = [v for v in vars_ if v.get("available") is not False and (v.get("price_number") or 0) > 0]
        if not disponibles:
            return
        # Elegir la variante que coincide con el precio publicado (o la más cercana con descuento)
        elegida = min(disponibles, key=lambda v: (abs(int(v.get("price_number") or 0) - precio), 0 if (v.get("compare_at_price_number") or 0) > (v.get("price_number") or 0) else 1))
        if precio > 0 and abs(int(elegida.get("price_number") or 0) - precio) > max(500, precio * 0.05):
            return
        ml_txt = ""
        for k in ("option0", "option1", "option2", "option3"):
            val = str(elegida.get(k) or "").strip()
            mm = re.search(r"\b(\d{2,4})\s*ml\b", val, re.I)
            if mm:
                ml_txt = f"{mm.group(1)}ml"
                break
        if ml_txt and not re.search(r"\b\d{2,4}\s*ml\b", item.get("titulo") or "", re.I):
            item["titulo"] = f"{item['titulo'].strip()} {ml_txt}"
        vid = elegida.get("id")
        if vid:
            item["link"] = f"{base_link}?variant={vid}"
        else:
            item["link"] = base_link
    except Exception:
        return


_QPOINT_COMP_CACHE = {}
_FLANKERS_PERF_COMP = {
    "cobalt", "black", "rose", "white", "red", "blue", "bleu", "noir", "blanc", "gold", "silver",
    "royal", "intense", "extreme", "absolu", "absolute", "aqua", "sport", "fresh", "paradise",
    "blossom", "flame", "energy", "platinum", "prive", "victory", "coral", "bloom", "pink",
    "yellow", "green", "orange", "oud", "vanilla", "amber", "musk", "leather", "tobacco",
    "night", "summer", "winter", "sparkling", "glitter", "mystic", "shadow", "elixir",
}


def _conc_perfume(texto):
    t = re.sub(r"[^a-z0-9]+", " ", (texto or "").lower())
    if re.search(r"\b(extrait|le parfum|parfum intense|elixir)\b", t):
        return "parfum"
    if re.search(r"\b(edp|eau de parfum)\b", t):
        return "edp"
    if re.search(r"\b(edt|eau de toilette)\b", t):
        return "edt"
    if re.search(r"\bparfum\b", t):
        return "parfum"
    return None


def _norm_flankers(texto):
    t = re.sub(r"[^a-z0-9]+", " ", (texto or "").lower().replace("é", "e"))
    return {w for w in t.split() if w in _FLANKERS_PERF_COMP}


def _qpoint_es_mas_barato_o_exclusivo(titulo, precio_qp):
    """True si ninguna otra perfumería VTEX tiene el mismo perfume (flanker + concentración + ml) en stock <= precio_qp."""
    toks_q = _tokens_perfume_comp(titulo)
    if len(toks_q) < 2:
        return True
    cache_key = (" ".join(toks_q[:6]), int(precio_qp))
    if cache_key in _QPOINT_COMP_CACHE:
        return _QPOINT_COMP_CACHE[cache_key]

    consulta = " ".join(toks_q[:4])
    m_ml = re.search(r"\b(\d{2,3})\s*ml\b", titulo.lower())
    ml_q = int(m_ml.group(1)) if m_ml else None
    conc_q = _conc_perfume(titulo)
    flank_q = _norm_flankers(titulo)
    q_enc = urllib.parse.quote(consulta, safe="")
    set_q = set(toks_q[:5])

    for nom_c, base_c in _PERFUMERIAS_COMP_VTEX:
        try:
            r = requests.get(
                f"{base_c}/api/catalog_system/pub/products/search?ft={q_enc}&_from=0&_to=8",
                headers=HEADERS, timeout=6,
            )
            if r.status_code not in (200, 206):
                continue
            data = r.json()
            if not isinstance(data, list):
                continue
            for p in data:
                pn = p.get("productName") or ""
                if not pn:
                    continue
                set_p = set(_tokens_perfume_comp(pn))
                comun = len(set_q & set_p)
                if comun < min(3, len(set_q)):
                    continue
                # Flanker estricto: evita comparar Bad Boy Cobalt vs Bad Boy EDT, o 212 VIP Black vs Rosé
                flank_p = _norm_flankers(pn)
                if flank_q != flank_p and (flank_q or flank_p):
                    continue
                # Concentración: no mezclar EDP vs EDT vs Parfum
                conc_p = _conc_perfume(pn)
                if conc_q and conc_p and conc_q != conc_p:
                    continue
                if ml_q is not None:
                    m_mp = re.search(r"\b(\d{2,3})\s*ml\b", pn.lower())
                    if m_mp and int(m_mp.group(1)) != ml_q:
                        continue
                for it in p.get("items") or []:
                    for s in it.get("sellers") or []:
                        of = s.get("commertialOffer") or {}
                        pr = of.get("Price") or 0
                        if (of.get("AvailableQuantity") or 0) > 0 and pr > 0 and pr <= precio_qp:
                            print(f"     ↳ Q Point omitido ({titulo[:42]} ${precio_qp}): {nom_c} lo tiene a ${int(pr)} ({pn[:40]})", flush=True)
                            _QPOINT_COMP_CACHE[cache_key] = False
                            return False
        except Exception:
            continue
    _QPOINT_COMP_CACHE[cache_key] = True
    return True


def _es_target_coleccionable(titulo, precio):
    if TIENE_CORE and core is not None and hasattr(core, "detectar_coleccionable_target"):
        return core.detectar_coleccionable_target(titulo, precio) or ""
    t = titulo.lower()
    if "funko" in t and "pop" in t and 6_000 <= precio <= 18_600:
        return "Funko Pop <= $18.6k"
    if "banpresto" in t and 10_000 <= precio <= 39_999:
        return "Banpresto < $40k"
    return ""


def scrapear_tienda_tiendanube(session, tienda):
    base = tienda["url"].rstrip("/")
    rubro = tienda.get("rubro", "coleccionables")
    encontrados = []
    vistos_urls = set()
    bloqueada = False

    for ruta in tienda["rutas"]:
        if bloqueada:
            break
        for page in range(1, MAX_PAGINAS_POR_RUTA + 1):
            sep = "&" if "?" in ruta else "?"
            params = []
            if rubro == "coleccionables" and "sort_by=" not in ruta:
                params.append("sort_by=price-ascending")
            if page > 1:
                params.append(f"page={page}")
            url = f"{base}{ruta}{sep}{'&'.join(params)}" if params else f"{base}{ruta}"
            try:
                r = session.get(url, headers=HEADERS, timeout=12)
                if r.status_code in (403, 429):
                    print(f"   ⚠️ {tienda['nombre']}: HTTP {r.status_code} en {ruta} — corto tienda", flush=True)
                    bloqueada = True
                    break
                if "/password" in (r.url or "").lower():
                    print(f"   🔒 {tienda['nombre']}: tienda en mantenimiento (/password) — corto tienda", flush=True)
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
                # Preferir data-variants JSON cuando existe (evita falsos "sin stock" de labels ocultos por CSS)
                var_el = card.select_one("[data-variants]")
                tiene_stock = None
                if var_el and var_el.get("data-variants"):
                    try:
                        vs = json.loads(var_el.get("data-variants"))
                        if isinstance(vs, list) and vs:
                            tiene_stock = any(
                                isinstance(v, dict) and v.get("available") is True
                                for v in vs
                            )
                    except Exception:
                        tiene_stock = None
                if tiene_stock is False:
                    continue
                if tiene_stock is None:
                    texto_card = card.get_text(" ", strip=True).lower()
                    if "sin stock" in texto_card or "agotado" in texto_card:
                        continue

                name_el = card.select_one(".js-item-name, .item-name, .product-item_name")
                link_el = card.select_one("a[href*='/productos/'], a.item-link")
                price_el = card.select_one(".js-price-display, .item-price, .product-item_price")
                compare_el = card.select_one(".js-compare-price-display, .item-price-compare, .product-item_compare-price, .product-item_promo-price")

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

                if rubro == "indumentaria":
                    blob = f"{titulo} {link} {ruta}"
                    if KIDS_RE.search(blob) or EXCLUIR_GLOBAL_INDU_RE.search(blob):
                        continue

                precio = parsear_precio_ar(price_el.get_text())
                precio_lista = parsear_precio_ar(compare_el.get_text()) if compare_el else precio
                piso = PRECIO_MIN_INDU if rubro == "indumentaria" else PRECIO_MINIMO_ARS
                if precio < piso:
                    continue

                descuento = round(((precio_lista - precio) / precio_lista) * 100) if precio_lista > precio else 0
                pid = card.get("data-product-id") or hashlib.md5(link.encode("utf-8")).hexdigest()[:12]
                uid = f"TN_{re.sub(r'[^A-Z0-9]', '', tienda['nombre'].upper())}_{pid}"
                imagen = _extraer_imagen_card(card, base)
                if rubro == "coleccionables":
                    target = _es_target_coleccionable(titulo, precio)
                elif rubro in ("cascos", "neumaticos", "outdoor") and TIENE_CORE and core is not None:
                    ctx_tn = "casco moto" if rubro == "cascos" else ("neumatico auto" if rubro == "neumaticos" else "")
                    target = core.detectar_precio_target(titulo, precio, ctx_tn) or ""
                else:
                    target = ""

                encontrados.append({
                    "uid": uid,
                    "tienda": tienda["nombre"],
                    "rubro": rubro,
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

    encontrados.sort(key=lambda x: (1 if (x["target"] or x["descuento"] >= 70) else 0, x["descuento"], -x["precio"]), reverse=True)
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


def _archivos_estado(solo_rubro=""):
    rubros_filtro = {r.strip().lower() for r in solo_rubro.split(",") if r.strip()}
    if not rubros_filtro or rubros_filtro == {"coleccionables"}:
        return ARCHIVO_VISTOS, ARCHIVO_HISTORIAL, rubros_filtro
    sufijo = sorted(rubros_filtro)[0]
    return f"vistos_tn_{sufijo}.json", f"historial_tn_{sufijo}.json", rubros_filtro


def ejecutar_tiendanube(vistos=None, historial=None, dry_run=False, solo_rubro=""):
    archivo_vistos, archivo_historial, rubros_filtro = _archivos_estado(solo_rubro)
    if rubros_filtro:
        tiendas_corrida = [t for t in TIENDAS_TIENDANUBE if t.get("rubro", "coleccionables").lower() in rubros_filtro]
    else:
        tiendas_corrida = list(TIENDAS_TIENDANUBE)

    etiqueta_corrida = solo_rubro or "todas"
    print(f"\n🛍️ Escaneando {len(tiendas_corrida)} tiendas Tiendanube ({etiqueta_corrida})...", flush=True)
    propio = vistos is None or historial is None
    if vistos is None:
        vistos = cargar_json(archivo_vistos, {})
    if historial is None:
        historial = cargar_json(archivo_historial, {})

    ahora = time.time()
    # Limpieza básica de expirados
    vistos = {k: v for k, v in vistos.items() if isinstance(v, dict) and v.get("exp", 0) > ahora}
    historial = {
        k: v for k, v in historial.items()
        if isinstance(v, dict) and (ahora - v.get("ts", ahora)) < TTL_HISTORIAL
    }

    enviadas = 0

    with requests.Session() as session:
        for tienda in tiendas_corrida:
            rubro = tienda.get("rubro", "coleccionables")
            max_alertas = MAX_ALERTAS_POR_TIENDA_INDU if rubro == "indumentaria" else MAX_ALERTAS_POR_TIENDA_TN
            enviadas_tienda = 0
            titulos_enviados = set()
            items = scrapear_tienda_tiendanube(session, tienda)
            print(f"   • {tienda['nombre']} ({rubro}): {len(items)} productos en stock revisados", flush=True)

            candidatos = []
            min_por_marca = {}
            for item in items:
                uid = item["uid"]
                precio = item["precio"]
                if rubro == "coleccionables":
                    tl = item["titulo"].lower()
                    for marca_diag in ("funko", "banpresto", "mcfarlane", "blokees", "minico", "figuarts", "nendoroid", "figma", "neca", "marvel legends", "black series", "transformers", "playmobil", "hasbro", "hot toys", "bandai"):
                        if marca_diag in tl:
                            prev_m = min_por_marca.get(marca_diag)
                            if prev_m is None or precio < prev_m:
                                min_por_marca[marca_diag] = precio
                reg_hist = historial.get(uid)
                previo_ult = reg_hist.get("ultimo") if isinstance(reg_hist, dict) else (reg_hist if isinstance(reg_hist, (int, float)) else None)

                historial[uid] = {
                    "min": min(previo_ult, precio) if previo_ult else precio,
                    "ultimo": precio,
                    "ts": ahora,
                    "dias": (reg_hist.get("dias", {}) if isinstance(reg_hist, dict) else {}),
                }

                if rubro in ("cascos", "neumaticos"):
                    es_target = bool(item["target"])
                    if not es_target:
                        if TIENE_CORE and core is not None and hasattr(core, "registrar_casi_tope"):
                            core.registrar_casi_tope(item["tienda"], item["titulo"], precio, "casco moto" if rubro == "cascos" else "neumatico auto")
                        continue
                    es_baja_hist = False
                    score = 150 + item["descuento"]
                elif rubro == "perfumeria":
                    t_low = item["titulo"].lower()
                    es_marca_p = bool(TIENE_CORE and core is not None and any(m in t_low for m in core.MARCAS_PERFUMES_TOP))
                    desc_req = 50 if es_marca_p else 60
                    es_desc_ok = precio >= 15_000 and item["descuento"] >= desc_req
                    es_baja_hist = bool(previo_ult and precio <= previo_ult * 0.70)
                    es_target = False
                    if not (es_desc_ok or es_baja_hist):
                        continue
                    if not re.search(r"\b\d{2,4}\s*ml\b", item["titulo"], re.I):
                        _enriquecer_ml_tiendanube(item)
                    if not _qpoint_es_mas_barato_o_exclusivo(item["titulo"], precio):
                        continue
                    score = (40 if es_marca_p else 0) + item["descuento"] + (30 if es_baja_hist else 0)
                elif rubro == "indumentaria":
                    es_acc = bool(ACCESORIOS_INDU_RE.search(item["titulo"]))
                    desc_req = DESC_MIN_INDU_ACC if es_acc else DESC_MIN_INDU
                    factor_hist = CAIDA_HISTORIAL_INDU_ACC if es_acc else CAIDA_HISTORIAL_INDU
                    es_desc_ok = item["descuento"] >= desc_req
                    es_baja_hist = bool(previo_ult and precio <= previo_ult * factor_hist)
                    es_target = False
                    if not (es_desc_ok or es_baja_hist):
                        continue
                    score = item["descuento"] + (30 if es_baja_hist else 0)
                elif rubro == "outdoor":
                    es_target = bool(item["target"])
                    es_acc = bool(ACCESORIOS_INDU_RE.search(item["titulo"]))
                    desc_req = 75 if es_acc else 55
                    es_desc_ok = precio >= 15_000 and item["descuento"] >= desc_req
                    es_baja_hist = bool(previo_ult and precio <= previo_ult * 0.70 and precio >= 15_000)
                    if not (es_target or es_desc_ok or es_baja_hist):
                        if TIENE_CORE and core is not None and hasattr(core, "registrar_casi_tope"):
                            core.registrar_casi_tope(item["tienda"], item["titulo"], precio, "")
                        continue
                    score = (150 + item["descuento"]) if es_target else (item["descuento"] + (30 if es_baja_hist else 0))
                else:
                    supera_tope_col = bool(
                        TIENE_CORE and core is not None and hasattr(core, "coleccionable_supera_tope_linea")
                        and core.coleccionable_supera_tope_linea(item["titulo"], precio)
                    )
                    es_premium = bool(
                        TIENE_CORE and core is not None and hasattr(core, "MARCAS_COLECCIONABLES_PREMIUM_RE")
                        and core.MARCAS_COLECCIONABLES_PREMIUM_RE.search(item["titulo"])
                    )
                    es_desc_ok = (not supera_tope_col) and es_premium and item["descuento"] >= DESCUENTO_MIN_TIENDANUBE
                    es_baja_hist = (not supera_tope_col) and bool(es_premium and previo_ult and precio <= previo_ult * CAIDA_HISTORIAL_TN)
                    es_target = bool(item["target"])

                    if not (es_desc_ok or es_baja_hist or es_target):
                        if TIENE_CORE and core is not None and hasattr(core, "registrar_casi_tope"):
                            core.registrar_casi_tope(item["tienda"], item["titulo"], precio, "")
                        continue

                    score = (100 if (es_target or item["descuento"] >= 70) else 0) + item["descuento"]

                reg_visto = vistos.get(uid)
                if isinstance(reg_visto, dict) and reg_visto.get("exp", 0) > ahora:
                    p_prev = reg_visto.get("precio")
                    if not (p_prev and precio <= p_prev * REAVISO_CAIDA_EXTRA):
                        continue

                candidatos.append((score, item, previo_ult, es_baja_hist))

            if rubro == "coleccionables" and min_por_marca:
                resumen_m = ", ".join(f"{k}: {pesos(v)}" for k, v in sorted(min_por_marca.items()))
                print(f"     ↳ mín. vistos ({tienda['nombre']}): {resumen_m}", flush=True)

            candidatos.sort(key=lambda x: (x[0], -x[1]["precio"]), reverse=True)
            if core is not None and hasattr(core, "mezclar_top_por_tier"):
                candidatos = core.mezclar_top_por_tier(
                    candidatos,
                    max_alertas,
                    tier_fn=lambda x: int(x[0] // 10),
                )

            for _, item, previo_ult, es_baja_hist in candidatos:
                if enviadas_tienda >= max_alertas:
                    break

                clave_tit = re.sub(r"[^a-z0-9]+", " ", item["titulo"].lower()).strip()
                if rubro in ("indumentaria", "perfumeria", "outdoor") and clave_tit in titulos_enviados:
                    continue

                uid = item["uid"]
                precio = item["precio"]
                linea_antes = f"💸 Lista: <s>{pesos(item['precio_lista'])}</s> (-{item['descuento']}%)\n" if item["precio_lista"] > precio else ""
                linea_hist = f"📉 Bajó desde {pesos(previo_ult)}\n" if es_baja_hist else ""

                if rubro == "indumentaria":
                    etiqueta_cat = f"INDUMENTARIA -{item['descuento']}%" if item["descuento"] > 0 else "INDUMENTARIA"
                    mensaje = (
                        f"🛍️ <b>Oferta en {html.escape(item['tienda'])}</b>\n"
                        f"📂 {html.escape(etiqueta_cat)}\n\n"
                        f"📦 <b>{html.escape(item['titulo'])}</b>\n"
                        f"{linea_antes}"
                        f"💰 <b>Precio: {pesos(precio)}</b>\n"
                        f"{linea_hist}\n"
                        f"🔗 <a href='{html.escape(item['link'], quote=True)}'>Ver en {html.escape(item['tienda'])}</a>"
                    )
                else:
                    linea_target = f"🎯 Precio objetivo ({html.escape(item['target'])})\n" if item["target"] else ""
                    etq_rubro_tn = {
                        "perfumeria": "PERFUMERÍA",
                        "outdoor": "OUTDOOR / HOGAR",
                        "cascos": "CASCOS MOTO",
                        "neumaticos": "NEUMÁTICOS",
                    }.get(rubro, "COLECCIONABLES / FIGURAS")
                    icono_tn = "🏕️" if rubro == "outdoor" else ("🪖" if rubro == "cascos" else ("🚗" if rubro == "neumaticos" else ("🧴" if rubro == "perfumeria" else "🧸")))
                    mensaje = (
                        f"{icono_tn} <b>Oferta Tiendanube en {html.escape(item['tienda'])}</b>\n"
                        f"📂 {etq_rubro_tn}\n\n"
                        f"📦 <b>{html.escape(item['titulo'])}</b>\n"
                        f"{linea_antes}"
                        f"💰 <b>Precio: {pesos(precio)}</b>\n"
                        f"{linea_target}"
                        f"{linea_hist}\n"
                        f"🔗 <a href='{html.escape(item['link'], quote=True)}'>Ver en {html.escape(item['tienda'])}</a>"
                    )
                try:
                    if _enviar_mensaje(mensaje, foto_url=item.get("imagen"), dry_run=dry_run):
                        titulos_enviados.add(clave_tit)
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
        guardar_json(archivo_vistos, vistos)
        guardar_json(archivo_historial, historial)

    if TIENE_CORE and core is not None and hasattr(core, "imprimir_casi_topes_vtex"):
        core.imprimir_casi_topes_vtex()
    print(f"✅ Tiendanube finalizado ({etiqueta_corrida}). Alertas enviadas: {enviadas}", flush=True)
    return enviadas


def main():
    parser = argparse.ArgumentParser(description="Scanner Tiendanube (coleccionables / indumentaria)")
    parser.add_argument("--solo-rubro", default="", help="Filtra por rubro (ej: coleccionables o indumentaria)")
    parser.add_argument("--reset", action="store_true", help="Borra vistos e historial del rubro seleccionado")
    parser.add_argument("--dry-run", action="store_true", help="No envía a Telegram ni guarda estado")
    args = parser.parse_args()

    archivo_vistos, archivo_historial, _ = _archivos_estado(args.solo_rubro)
    if args.reset and not args.dry_run:
        for f in (archivo_vistos, archivo_historial):
            if os.path.exists(f):
                os.remove(f)
        print(f"🧹 Estado Tiendanube reseteado ({archivo_vistos}, {archivo_historial}).", flush=True)

    ejecutar_tiendanube(dry_run=args.dry_run, solo_rubro=args.solo_rubro)


if __name__ == "__main__":
    main()
