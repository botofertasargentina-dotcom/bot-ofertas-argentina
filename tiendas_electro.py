import argparse
import os
import re
import sys
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor, as_completed

import tiendas as base

try:
    sys.stdout.reconfigure(line_buffering=True)
    sys.stderr.reconfigure(line_buffering=True)
except Exception:
    pass

# ==============================================================================
# TIENDAS_ELECTRO.PY — MÓDULO DEDICADO A RETAIL, LÍNEA BLANCA Y TECH (BLINDADO)
# ==============================================================================
MINUTOS_MAXIMOS_ELECTRO = float(os.environ.get("MINUTOS_MAXIMOS_ELECTRO", "16"))
MAX_WORKERS_TIENDAS_ELECTRO = 6
MAX_COMP_POR_TIENDA_ELECTRO = 60
MAX_ALERTAS_POR_TIENDA_ELECTRO = 8
PAGINAS_POR_CATEGORIA_ELECTRO = 4
PRODUCTOS_POR_PAGINA_ELECTRO = 50
PAUSA_ENTRE_REQUESTS_ELECTRO = 0.08
UMBRAL_SALIDA_DIRECTA_ELECTRO = 35
DESCUENTO_MIN_ELECTRO_GENERAL = 45
DESCUENTO_MIN_ELECTRO_SIN_COMP = 50
DESCUENTO_MIN_ELECTRO_BUG = 30

REGLAS_NOTEBOOK_MAX = {
    "celeron": 300_000, "pentium": 300_000, "athlon": 300_000,
    "n4020": 300_000, "n4500": 300_000, "n100": 300_000,
    "core i3": 650_000, "i3-": 650_000, "ryzen 3": 650_000, "r3-": 650_000,
    "ryzen 5": 900_000, "r5-": 900_000, "core i5": 1_000_000, "i5-": 1_000_000,
    "core i7": 1_200_000, "i7-": 1_200_000, "ryzen 7": 1_200_000, "r7-": 1_200_000,
}

BUENOS_PROCESADORES_CELU_TABLET = (
    "snapdragon", "dimensity", "exynos", "tensor", "bionic",
    "a14", "a15", "a16", "a17", "a18", "m1", "m2", "m3", "m4",
    "helio g99", "helio g100", "g100",
)

MARCAS_TABLET_TOP = (
    "samsung", "galaxy tab", "lenovo", "xiaomi", "redmi pad", "poco pad",
    "ipad", "apple", "motorola", "moto tab", "tcl", "huawei",
)

MARCAS_TOP_FRIO_RE = re.compile(
    r"\b(samsung|lg|whirlpool|electrolux|bosch|general electric|ge|ariston)\b",
    re.I,
)

PATRONES_CPU_NOTEBOOK = [
    ("core i7", r"\b(?:intel\s+)?(?:core\s+)?i7(?:-[0-9a-z]+|\s+[0-9a-z]+|\b)"),
    ("i7-", r"\bi7-"),
    ("ryzen 7", r"\b(?:amd\s+)?ryzen\s*7(?:\s+[0-9a-z]+|\b)"),
    ("r7-", r"\br7-"),
    ("core i5", r"\b(?:intel\s+)?(?:core\s+)?i5(?:-[0-9a-z]+|\s+[0-9a-z]+|\b)"),
    ("i5-", r"\bi5-"),
    ("ryzen 5", r"\b(?:amd\s+)?ryzen\s*5(?:\s+[0-9a-z]+|\b)"),
    ("r5-", r"\br5-"),
    ("core i3", r"\b(?:intel\s+)?(?:core\s+)?i3(?:-[0-9a-z]+|\s+[0-9a-z]+|\b)"),
    ("i3-", r"\bi3-"),
    ("ryzen 3", r"\b(?:amd\s+)?ryzen\s*3(?:\s+[0-9a-z]+|\b)"),
    ("r3-", r"\br3-"),
    ("n100", r"\b(?:intel\s+)?n100\b"),
    ("n4500", r"\b(?:intel\s+)?n4500\b"),
    ("n4020", r"\b(?:intel\s+)?n4020\b"),
    ("celeron", r"\b(?:intel\s+)?celeron\b"),
    ("pentium", r"\b(?:intel\s+)?pentium\b"),
    ("athlon", r"\b(?:amd\s+)?athlon\b"),
]

GRUPOS_ELECTRO_PRIORITARIOS = set(base.GRUPOS_RETAIL_ELECTRO) | {
    "samsung", "lg", "motorola", "whirlpool", "oster", "bgh", "electrolux",
    "liliana", "gafa", "smartlife", "exo", "tramontina", "masonline",
    "cencosud_easy", "cencosud_super", "carrefour", "dia", "comodin",
}

CATEGORIAS_ELECTRO_DIRECTAS = [
    ("Heladeras / No Frost / Inverter", "heladera inverter", "OrderByPriceASC"),
    ("Heladeras General", "heladera", "OrderByBestDiscountDESC"),
    ("Freezers y Cavas", "freezer", "OrderByPriceASC"),
    ("Lavasecarropas", "lavasecarropas", "OrderByPriceASC"),
    ("Lavaseca", "lavaseca", "OrderByPriceASC"),
    ("Lavarropas y Lavasecarropas", "lavarropas", "OrderByPriceASC"),
    ("Cocinas y Hornos", "cocina", "OrderByPriceASC"),
    ("Microondas", "microondas", "OrderByPriceASC"),
    ("Aires Split Inverter", "aire inverter", "OrderByPriceASC"),
    ("Smart TV / QLED / 4K", "smart tv", "OrderByBestDiscountDESC"),
    ("Freidoras de Aire", "airfryer", "OrderByPriceASC"),
    ("Notebooks", "notebook", "OrderByBestDiscountDESC"),
    ("Tablets", "tablet", "OrderByBestDiscountDESC"),
    ("Celulares / Smartphones", "smartphone", "OrderByBestDiscountDESC"),
]

REGLAS_PRECIO_ELECTRO = [
    {
        "tag": "Heladera Inverter <= $750k",
        "max": 750_000,
        "req": ("heladera",),
        "necesita": ("inverter",),
        "excluir": ("juguete", "infantil", "repuesto", "anaquel", "estante", "burlete", "cava", "vinoteca"),
    },
    {
        "tag": "Heladera No Frost <= $950k",
        "max": 950_000,
        "req": ("heladera",),
        "necesita": ("no frost",),
        "excluir": ("juguete", "infantil", "repuesto", "anaquel", "estante", "burlete", "cava", "vinoteca"),
    },
    {
        "tag": "Lavarropas Carga Sup <= $420k",
        "max": 420_000,
        "req": ("lavarropas",),
        "necesita": ("superior",),
        "excluir": ("juguete", "infantil", "semiautomatico", "semiautomático", "repuesto"),
    },
    {
        "tag": "Lavasecarropas <= $950k",
        "max": 950_000,
        "req": ("lavasecarropas", "lavaseca"),
        "necesita": (),
        "excluir": ("juguete", "infantil", "repuesto", "manguera", "filtro", "bomba"),
    },
    {
        "tag": "Cocina <= $360k",
        "max": 360_000,
        "req": ("cocina",),
        "necesita": (),
        "excluir": ("juguete", "infantil", "anafe", "campana", "valija", "repuesto", "combo"),
    },
    {
        "tag": "Aire Inverter <= $750k",
        "max": 750_000,
        "req": ("aire",),
        "necesita": ("inverter",),
        "excluir": ("control remoto", "soporte", "caño", "cano", "repuesto"),
    },
    {
        "tag": "TV 55+ 4K/QLED <= $650k",
        "max": 650_000,
        "req": ("tv", "televisor"),
        "necesita": ("4k",),
        "excluir": ("soporte", "control", "rack", "monitor"),
    },
    {
        "tag": "Microondas <= $100k",
        "max": 100_000,
        "req": ("microondas",),
        "necesita": (),
        "excluir": ("esterilizador", "biberon", "biberones", "mamadera", "vapor", "mueble", "porta", "repisa", "taper", "plato"),
    },
    {
        "tag": "Air Fryer <= $90k",
        "max": 90_000,
        "req": ("air fryer", "airfryer", "freidora"),
        "necesita": (),
        "excluir": ("repuesto", "papel", "silicona", "molde", "bandeja", "accesorio", "set", "pack"),
    },
]

MUEBLE_ACCESORIO_RE = re.compile(
    r"\b(muebles?|repisas?|porta\s*botellas|botelleros?|nichos?|melamina|madera|racks?|estantes?|"
    r"porta\s*microondas|esterilizadores?|biberones?|mamaderas?|tapers?|contenedores?|hermetic[oa]s?|"
    r"moldes?|silicona|bandejas?|accesorios?|set\s+x?\d+|pack\s+x?\d+|recipientes?|antiadherente|"
    r"fundas?|cobertores?|soportes?|platos?)\b",
    re.I,
)

BASURA_GENERAL_RE = re.compile(
    r"\b(funda|protector|vidrio templado|film|cable|adaptador|soporte|repuesto|"
    r"cartucho|toner|tóner|resma|juguete|infantil|peluche|muneca|muñeca|"
    r"aerocamara|aero\s*camara|boquilla|acople|espatula|rattan|cajonera|organizador|calendario|"
    r"anaquel|huevera|burlete|termostato|bisagra|tanque|dispenser|posa\s*ollas|basurero|cesto)\b",
    re.I,
)

COMESTIBLE_CONSUMO_RE = re.compile(
    r"\b(galleta|galletitas|bizcocho|alfajor|chocolate|snack|papas\s+fritas|mani|maní|"
    r"premezcla|harina|fideos|arroz|aceite|vinagre|aceto|sal|azucar|azúcar|yerba|cafe|café|"
    r"te|té|mate\s+cocido|leche|yogur|queso|manteca|crema|fiambre|jamon|jamón|salame|queso\s+rallado|"
    r"helado|postre|flan|gelatina|mermelada|dulce\s+de\s+leche|salsa|ketchup|mayonesa|mostaza|"
    r"caldo|sopa|conserva|atun|atún|arvejas|choclo|duraznos\s+en\s+almibar|gaseosa|agua\s+mineral|"
    r"jugo|cerveza|vino|fernet|licor|whisky|gin|aperitivo|sidra|energetica|energética|"
    r"shampoo|acondicionador|jabon|jabón|desodorante|pasta\s+dental|cepillo\s+de\s+dientes|"
    r"panal|pañal|toallitas\s+humedas|papel\s+higienico|rollo\s+de\s+cocina|servilleta|"
    r"lavandina|detergente|suavizante|limpiavidrios|insecticida)\b",
    re.I,
)

TECH_ELECTRO_GUARD_RE = re.compile(
    r"\b(notebook|laptop|netbook|tablet|ipad|galaxy\s+tab|smartphone|celular|iphone|"
    r"tv|smart\s+tv|televisor|qled|oled|heladera|freezer|frigobar|cava|vinoteca|"
    r"microondas|air\s*fryer|airfryer|freidora|lavarropas|lavasecarropas|cocina)\b",
    re.I,
)

EXCLUIR_NOTEBOOK_RE = re.compile(
    r"\b(cargador|fuente|bateria|batería|mochila|base|cooler|pad|funda|estuche|"
    r"repuesto|teclado|pantalla|display|combo|kit|dock|hub|chromebook|refurbished|reacondicionado)\b",
    re.I,
)

_electro_deadline = float("inf")


def _normalizar(texto):
    t = unicodedata.normalize("NFKD", str(texto or "").lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", t).strip()


def _es_basura_dura(texto_norm):
    if MUEBLE_ACCESORIO_RE.search(texto_norm) or BASURA_GENERAL_RE.search(texto_norm):
        return True
    if COMESTIBLE_CONSUMO_RE.search(texto_norm) and not TECH_ELECTRO_GUARD_RE.search(texto_norm):
        return True
    return False


def _precio_efectivo_1pago(info):
    p_base = info.get("precio") or 0
    p_1pago = info.get("precio_1pago")
    if isinstance(p_1pago, (int, float)) and 0 < p_1pago < p_base:
        return p_1pago, True
    return p_base, False


def _detectar_cpu_notebook(texto_norm):
    for clave, patron in PATRONES_CPU_NOTEBOOK:
        if re.search(patron, texto_norm, re.I):
            tope = REGLAS_NOTEBOOK_MAX.get(clave)
            if tope is not None:
                return clave, tope
    for short, clave in (
        ("i7", "core i7"), ("r7", "ryzen 7"),
        ("i5", "core i5"), ("r5", "ryzen 5"),
        ("i3", "core i3"), ("r3", "ryzen 3"),
    ):
        if re.search(rf"(?<![a-z0-9]){short}(?:[\s\-][0-9a-z]+|\b)", texto_norm, re.I):
            return clave, REGLAS_NOTEBOOK_MAX[clave]
    return None, None


def _evaluar_notebook_target(info):
    t = _normalizar(f"{info.get('titulo', '')} {info.get('categoria', '')}")
    if _es_basura_dura(t) or EXCLUIR_NOTEBOOK_RE.search(t):
        return None
    if not re.search(r"\b(notebook|laptop|netbook)\b", t):
        return None

    precio_ef, es_1pago = _precio_efectivo_1pago(info)
    if precio_ef <= 0:
        return None

    clave_cpu, tope = _detectar_cpu_notebook(t)
    if clave_cpu and tope and precio_ef <= tope:
        suf = " (1 pago)" if es_1pago else ""
        return f"Notebook {clave_cpu.upper()} <= {base.pesos(tope)}{suf}"
    return None


def _evaluar_tablet_celu_target(info):
    t = _normalizar(f"{info.get('titulo', '')} {info.get('categoria', '')}")
    if _es_basura_dura(t):
        return None

    precio_ef, es_1pago = _precio_efectivo_1pago(info)
    desc = info.get("descuento") or 0
    if precio_ef <= 0:
        return None

    tiene_chip_bueno = any(re.search(rf"\b{re.escape(p)}\b", t) for p in BUENOS_PROCESADORES_CELU_TABLET)
    es_tablet = bool(re.search(r"\b(tablet|ipad|galaxy tab|redmi pad|poco pad|moto tab)\b", t))
    es_celu = bool(re.search(r"\b(celular|smartphone|iphone|galaxy s\d+|galaxy a\d+|moto g\d+|motorola edge|redmi note|poco|camon)\b", t))
    es_4_64 = bool(re.search(r"\b4\s*/\s*64\b|\b4gb\b.*\b64gb\b", t))

    if es_tablet:
        if es_4_64 and desc < 35:
            return None
        es_marca_top = any(m in t for m in MARCAS_TABLET_TOP)
        if (es_marca_top or tiene_chip_bueno) and precio_ef <= 320_000 and desc >= 20:
            return f"Tablet Top/Chip <= $320k{' (1 pago)' if es_1pago else ''}"
        if tiene_chip_bueno and precio_ef <= 550_000 and desc >= 20:
            return f"Tablet Chip Bueno <= $550k{' (1 pago)' if es_1pago else ''}"

    if es_celu:
        tiene_8_256 = bool(re.search(r"\b(8|12|16)\s*gb\b", t) and re.search(r"\b(256|512)\s*gb\b", t))
        if tiene_8_256 and precio_ef <= 330_000:
            return f"Celular 8/256+ <= $330k{' (1 pago)' if es_1pago else ''}"
        if tiene_chip_bueno and precio_ef <= 360_000 and desc >= 20:
            return f"Celular Chip Bueno <= $360k{' (1 pago)' if es_1pago else ''}"

    return None


def _evaluar_regla_electro(info):
    t = _normalizar(f"{info.get('titulo', '')} {info.get('categoria', '')}")
    if _es_basura_dura(t):
        return None
    if "envio internacional" in t or "internacional" in _normalizar(info.get("seller_name", "")):
        return None

    tag_nb = _evaluar_notebook_target(info)
    if tag_nb:
        return tag_nb

    tag_tc = _evaluar_tablet_celu_target(info)
    if tag_tc:
        return tag_tc

    precio_ef, es_1pago = _precio_efectivo_1pago(info)
    if precio_ef <= 0:
        return None

    # Candados específicos de frío
    if "heladera" in t:
        if re.search(r"\b(cava|vinoteca)\b", t):
            return None
        es_nfi = bool(re.search(r"no[\s-]?frost", t)) and "inverter" in t
        es_top = bool(MARCAS_TOP_FRIO_RE.search(t))
        if not es_nfi and precio_ef > 480_000:
            return None
        if es_nfi and not es_top and precio_ef > 900_000:
            return None
        if es_nfi and es_top and precio_ef > 1_000_000:
            return None

    for regla in REGLAS_PRECIO_ELECTRO:
        if not any(re.search(rf"\b{re.escape(k)}\b", t) for k in regla["req"]):
            continue
        if any(k in t for k in regla["excluir"]):
            continue
        if regla["necesita"] and not any(k in t for k in regla["necesita"]):
            continue
        if precio_ef <= regla["max"]:
            return f"{regla['tag']} (1 pago)" if es_1pago else regla["tag"]
    return None


def _buscar_vtex_electro(session, base_url, desde, hasta, ft=None, fq=None, orden="OrderByBestDiscountDESC"):
    base_clean = base_url.rstrip("/")
    url = f"{base_clean}/api/catalog_system/pub/products/search"
    params = {"_from": desde, "_to": hasta, "O": orden}
    if ft:
        params["ft"] = ft
    if fq:
        params["fq"] = fq

    if "fravega.com" in base_clean:
        data = base._get_fravega_json(url, params=params, timeout=10)
        return data if isinstance(data, list) else []

    sem = base.get_domain_semaphore(base_clean)
    try:
        with sem:
            r = session.get(url, headers=base.HEADERS, params=params, timeout=10)
        if r.status_code in (200, 206):
            data = r.json()
            return data if isinstance(data, list) else []
    except Exception:
        pass
    return []


def _procesar_lote_electro(
    session, comp_executor, tienda_info, productos, vistos, historial,
    enviadas_tienda, stats, es_directa=False
):
    nombre = tienda_info["nombre"]
    base_url = tienda_info["url"]
    rubro = tienda_info["rubro"]
    prefijo = nombre.upper().replace(" ", "")

    for prod in productos:
        if time.time() > _electro_deadline or enviadas_tienda[0] >= MAX_ALERTAS_POR_TIENDA_ELECTRO:
            break

        prod_nombre = _normalizar(prod.get("productName", ""))
        if _es_basura_dura(prod_nombre):
            stats["excl_basura"] += 1
            continue

        info = base.extraer_candidatos_oferta(prod, base_url)
        if not info:
            continue

        stats["revisados"] += 1
        uid = f"{prefijo}_{info['id']}"
        clave_ean = f"EAN_{info['ean']}" if base.ean_valido(info.get("ean", "")) else None
        clave_mod = base.clave_modelo_global(info.get("marca", ""), info.get("titulo", ""))
        claves = (uid, clave_ean, clave_mod)

        previo_min, previo_ult, mediana, cant_dias = base.actualizar_historial(historial, uid, info["precio"])

        if uid in stats["procesados"]:
            stats["ya_vistos"] += 1
            continue
        stats["procesados"].add(uid)

        if not base.reservar_claves(vistos, claves, precio_actual=info["precio"]):
            stats["ya_vistos"] += 1
            continue

        enviado = False
        try:
            tag_regla = _evaluar_regla_electro(info)
            precio_ef, es_1pago = _precio_efectivo_1pago(info)

            # Si es basura dura por título final, cortar antes de competencia
            if _es_basura_dura(_normalizar(info.get("titulo", ""))):
                stats["excl_basura"] += 1
                continue

            ref_hist = max(previo_ult or 0, mediana or 0)
            es_caida_hist = bool(ref_hist > 0 and precio_ef <= ref_hist * base.CAIDA_HISTORIAL_BUG)
            desc_ok = info["descuento"] >= DESCUENTO_MIN_ELECTRO_GENERAL
            es_bug_candidato = (not es_directa) and (info["descuento"] >= DESCUENTO_MIN_ELECTRO_BUG) and (
                es_caida_hist or info["descuento"] >= 65
            )

            if not (tag_regla or desc_ok or es_bug_candidato):
                stats["desc_bajo"] += 1
                continue

            precio_real = base.verificar_precio_y_stock_real(session, base_url, info["sku_id"], info["seller_id"])
            if precio_real is base.ERROR_TEMPORAL:
                stats["err_temp"] += 1
                continue
            if precio_real is None:
                stats["sin_stock"] += 1
                base.marcar_visto(vistos, uid, base.TTL_DESCARTADO)
                continue
            if precio_real > info["precio"] * 1.05:
                stats["precio_cambio"] += 1
                continue

            info["precio"] = precio_real
            if info.get("precio_1pago") and info["precio_1pago"] > precio_real:
                info["precio_1pago"] = None
                info["pct_1pago"] = 0
            if info["precio_lista"] > precio_real:
                info["descuento"] = round(((info["precio_lista"] - precio_real) / info["precio_lista"]) * 100)

            tag_regla = _evaluar_regla_electro(info)
            precio_ef, es_1pago = _precio_efectivo_1pago(info)

            if stats["comp_chequeadas"] >= MAX_COMP_POR_TIENDA_ELECTRO:
                continue
            stats["comp_chequeadas"] += 1

            errores_comp = []
            es_real, texto_comp, diff_comp, cant_grupos, ahorro_ars = base.comparar_en_competencia_vtex(
                comp_executor,
                tienda_info,
                uid,
                info["titulo"],
                info["marca"],
                info.get("ean", ""),
                info.get("ref_id", ""),
                precio_ef,
                info["precio_lista"],
                seller_name=info.get("seller_name", ""),
                es_modo_bug=es_bug_candidato,
                es_precio_target=bool(tag_regla),
                es_caida_hist=es_caida_hist,
                errores=errores_comp,
            )
            if not es_real:
                if errores_comp and cant_grupos < base.MIN_GRUPOS_COMPARABLES:
                    stats["err_temp"] += 1
                    base.marcar_visto(vistos, uid, base.TTL_DESCARTE_CON_ERRORES, precio=precio_ef)
                else:
                    stats["falso_desc"] += 1
                    base.marcar_visto(vistos, uid, base.TTL_DESCARTADO, precio=precio_ef)
                continue

            if base.es_relacion_calidad_precio_absurda(info["titulo"], precio_ef, diff_comp=diff_comp, cant_grupos=cant_grupos):
                stats["falso_desc"] += 1
                base.marcar_visto(vistos, uid, base.TTL_DESCARTADO, precio=precio_ef)
                continue

            estado_link = base.link_valido(session, base_url, info["link"])
            if estado_link is None:
                stats["err_temp"] += 1
                continue
            if estado_link is False:
                stats["link_roto"] += 1
                base.marcar_visto(vistos, uid, base.TTL_DESCARTADO, precio=precio_ef)
                continue

            if not (tag_regla or es_bug_candidato or diff_comp >= UMBRAL_SALIDA_DIRECTA_ELECTRO or info["descuento"] >= DESCUENTO_MIN_ELECTRO_SIN_COMP):
                stats["desc_bajo"] += 1
                continue

            alerta = {
                "uid": uid,
                "tienda": nombre,
                "rubro": rubro,
                "info": info,
                "precio_real": precio_real,
                "texto_comp": texto_comp,
                "diff_comp": diff_comp,
                "cant_grupos": cant_grupos,
                "ahorro_ars": ahorro_ars,
                "es_bug": es_bug_candidato,
                "tag_target": tag_regla,
                "previo_min": previo_min,
                "mediana": mediana,
                "cant_dias": cant_dias,
                "clave_ean": clave_ean,
                "clave_mod": clave_mod,
            }
            base.enviar_alerta_telegram(alerta)
            base.persistir_alerta_enviada(alerta, vistos, historial)
            enviadas_tienda[0] += 1
            enviado = True
            print(
                f"   📤 ELECTRO ({nombre}): {info['titulo'][:42]} | "
                f"{base.pesos(precio_real)} (1p: {base.pesos(info['precio_1pago']) if es_1pago else '-'}) | "
                f"-{diff_comp}% vs ref | {tag_regla or 'DESC'}",
                flush=True,
            )
            time.sleep(base.PAUSA_ENTRE_ALERTAS)
        finally:
            if not enviado:
                base.liberar_claves(claves)


def escanear_tienda_electro(tienda_info, comp_executor, vistos, historial):
    nombre = tienda_info["nombre"]
    base_url = tienda_info["url"]
    session = base.get_thread_session()
    enviadas = [0]
    stats = {
        "revisados": 0, "ya_vistos": 0, "desc_bajo": 0, "sin_stock": 0,
        "precio_cambio": 0, "falso_desc": 0, "link_roto": 0, "err_temp": 0,
        "comp_chequeadas": 0, "excl_basura": 0, "procesados": set(),
    }

    if time.time() > _electro_deadline:
        return 0, nombre, 0, stats

    print(f"⚡ [ELECTRO] Escaneando {nombre}...", flush=True)

    for etiqueta, query, orden in CATEGORIAS_ELECTRO_DIRECTAS:
        if time.time() > _electro_deadline or enviadas[0] >= MAX_ALERTAS_POR_TIENDA_ELECTRO:
            break
        prods = _buscar_vtex_electro(session, base_url, 0, PRODUCTOS_POR_PAGINA_ELECTRO - 1, ft=query, orden=orden)
        if prods:
            _procesar_lote_electro(
                session, comp_executor, tienda_info, prods, vistos, historial,
                enviadas, stats, es_directa=True
            )
        time.sleep(PAUSA_ENTRE_REQUESTS_ELECTRO)

    for pagina in range(PAGINAS_POR_CATEGORIA_ELECTRO):
        if time.time() > _electro_deadline or enviadas[0] >= MAX_ALERTAS_POR_TIENDA_ELECTRO:
            break
        desde = pagina * PRODUCTOS_POR_PAGINA_ELECTRO
        hasta = desde + PRODUCTOS_POR_PAGINA_ELECTRO - 1
        prods = _buscar_vtex_electro(session, base_url, desde, hasta, orden="OrderByBestDiscountDESC")
        if not prods:
            break
        _procesar_lote_electro(
            session, comp_executor, tienda_info, prods, vistos, historial,
            enviadas, stats, es_directa=False
        )
        time.sleep(PAUSA_ENTRE_REQUESTS_ELECTRO)

    print(
        f"   -> {nombre}: {enviadas[0]} enviadas | rev {stats['revisados']} | "
        f"excl {stats['excl_basura']} | comp {stats['comp_chequeadas']} | err_temp {stats['err_temp']}",
        flush=True,
    )
    return enviadas[0], nombre, stats["revisados"], stats


def ejecutar_electro(reset=False):
    if reset:
        base.resetear_archivos_estado()

    tiendas_electro = [
        t for t in base.TIENDAS_VTEX
        if t.get("escanear", True) and t.get("rubro") == "electro"
    ]
    tiendas_electro.sort(key=lambda t: (0 if t.get("grupo") in GRUPOS_ELECTRO_PRIORITARIOS else 1, t["nombre"]))

    vistos = base.limpiar_vistos_expirados(base.cargar_json(base.ARCHIVO_VISTOS, {}))
    historial = base.limpiar_historial_viejo(base.cargar_json(base.ARCHIVO_HISTORIAL, {}))

    global _electro_deadline
    inicio = time.time()
    _electro_deadline = inicio + MINUTOS_MAXIMOS_ELECTRO * 60
    total_alertas = 0
    resultados = []

    print(f"\n⚡ Iniciando tiendas_electro.py ({len(tiendas_electro)} tiendas)...", flush=True)

    with ThreadPoolExecutor(max_workers=MAX_WORKERS_TIENDAS_ELECTRO) as t_exec, \
         ThreadPoolExecutor(max_workers=base.MAX_WORKERS_COMPETENCIA) as c_exec:
        futuros = {
            t_exec.submit(escanear_tienda_electro, t, c_exec, vistos, historial): t["nombre"]
            for t in tiendas_electro
        }
        for fut in as_completed(futuros):
            nom = futuros[fut]
            try:
                cnt, _, rev, st = fut.result()
                total_alertas += cnt
                resultados.append((nom, cnt, rev, st))
            except Exception as e:
                print(f"   ⚠️ Error en {nom}: {e}", flush=True)
                resultados.append((nom, 0, 0, {"err_temp": 1}))
            base.checkpoint(vistos, historial)

    base.guardar_json_atomico(base.ARCHIVO_VISTOS, vistos)
    base.guardar_json_atomico(base.ARCHIVO_HISTORIAL, historial)

    sin_alertas = sorted(n for n, cnt, rev, _ in resultados if cnt == 0 and rev > 0)
    sin_lectura = sorted(n for n, cnt, rev, _ in resultados if rev == 0)
    if sin_alertas:
        print(f"\n📋 Sin alertas en esta pasada (revisar a mano): {', '.join(sin_alertas)}", flush=True)
    if sin_lectura:
        print(f"🚫 Sin lectura / 403 en esta pasada: {', '.join(sin_lectura)}", flush=True)

    print(f"\n✅ Electro finalizado en {round(time.time() - inicio, 1)}s. Alertas: {total_alertas}", flush=True)
    return total_alertas


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Escáner dedicado de Retail / Electro / Tech")
    parser.add_argument("--reset", action="store_true", help="Reinicia archivos de estado antes de correr")
    args = parser.parse_args()
    ejecutar_electro(reset=args.reset)
