import argparse
import html
import re
import time
import unicodedata
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests
import tiendas as core

core.ARCHIVO_VISTOS = "vistos_electro.json"
core.ARCHIVO_HISTORIAL = "historial_electro.json"
core.ARCHIVO_TURNOS = "turnos_electro.json"
core.MINUTOS_MAXIMOS = 16
core.MAX_COMP_POR_TIENDA = 60
core.MAX_ALERTAS_POR_TIENDA = 10

SEGUNDOS_RETAIL = 240
SEGUNDOS_RESTO = 60

PRECIOS_FRIO = {
    "side_by_side": {"label": "SIDE BY SIDE / FRENCH DOOR", "min": 350_000, "max": 950_000},
    "nfi_300_top": {"label": "NO FROST INVERTER >=300L (MARCA TOP)", "min": 400_000, "max": 1_000_000, "litros_min": 300},
    "nfi_300": {"label": "NO FROST INVERTER >=300L", "min": 400_000, "max": 900_000, "litros_min": 300},
    "nfi_200": {"label": "NO FROST INVERTER >=200L", "min": 250_000, "max": 650_000, "litros_min": 200},
    "comun_200": {"label": "HELADERA COMUN >=200L", "min": 180_000, "max": 480_000, "litros_min": 200},
    "freezer_inv_cuotas": {"label": "FREEZER INVERTER >=200L (CUOTAS)", "min": 200_000, "max": 600_000},
    "freezer_inv": {"label": "FREEZER INVERTER >=200L", "min": 200_000, "max": 550_000},
    "cava_vino": {"label": "CAVA DE VINOS ELECTRICA", "min": 60_000, "max": 150_000},
    "frigobar_40": {"label": "FRIGOBAR >=40L", "min": 70_000, "max": 200_000, "litros_min": 40},
}

MARCAS_TOP_FRIO_RE = re.compile(
    r"\b(samsung|lg|whirlpool|electrolux|bosch|general electric|ge|ariston)\b",
    re.IGNORECASE,
)

PRECIOS_TV = {
    "qled_50": {"label": "TV QLED/MINI LED 50\"", "min": 200_000, "max": 550_000},
    "qled_55": {"label": "TV QLED/MINI LED 55\"", "min": 250_000, "max": 700_000},
    "qled_60": {"label": "TV QLED/MINI LED 60\"", "min": 300_000, "max": 1_000_000},
    "qled_65": {"label": "TV QLED/MINI LED 65\"", "min": 350_000, "max": 1_200_000},
    "led_50": {"label": "TV LED 50\"", "min": 180_000, "max": 480_000},
    "led_55": {"label": "TV LED 55\"", "min": 220_000, "max": 600_000},
    "led_60_65": {"label": "TV LED 60\"/65\"", "min": 280_000, "max": 850_000},
}

PRECIOS_NOTEBOOK = {
    "entrada": {"label": "NOTEBOOK ENTRADA", "min": 120_000, "max": 300_000},
    "core_i3": {"label": "NOTEBOOK CORE I3 / R3", "min": 250_000, "max": 650_000},
    "ryzen_5": {"label": "NOTEBOOK RYZEN 5", "min": 350_000, "max": 900_000},
    "core_i5": {"label": "NOTEBOOK CORE I5", "min": 350_000, "max": 1_000_000},
    "alto": {"label": "NOTEBOOK I7 / R7", "min": 450_000, "max": 1_200_000},
}

PATRONES_CPU_NOTEBOOK = [
    ("alto", re.compile(r"\b(?:intel\s+)?(?:core\s+)?i7(?:[\s\-][0-9a-z]+|\b)|\bi7-|\b(?:amd\s+)?ryzen\s*7(?:\s+[0-9a-z]+|\b)|\br7-", re.I)),
    ("core_i5", re.compile(r"\b(?:intel\s+)?(?:core\s+)?i5(?:[\s\-][0-9a-z]+|\b)|\bi5-", re.I)),
    ("ryzen_5", re.compile(r"\b(?:amd\s+)?ryzen\s*5(?:\s+[0-9a-z]+|\b)|\br5-", re.I)),
    ("core_i3", re.compile(r"\b(?:intel\s+)?(?:core\s+)?i3(?:[\s\-][0-9a-z]+|\b)|\bi3-|\b(?:amd\s+)?ryzen\s*3(?:\s+[0-9a-z]+|\b)|\br3-", re.I)),
    ("entrada", re.compile(r"\b(?:intel\s+)?(?:n100|n4500|n4020|celeron|pentium|athlon)\b", re.I)),
]

BUENOS_PROCESADORES_CELU_TABLET = (
    "snapdragon", "dimensity", "exynos", "tensor", "bionic",
    "a14", "a15", "a16", "a17", "a18", "m1", "m2", "m3", "m4", "helio g99", "helio g100", "g100",
)

MARCAS_TABLET_TOP = (
    "samsung", "galaxy tab", "lenovo", "xiaomi", "redmi pad", "poco pad",
    "ipad", "apple", "motorola", "moto tab", "tcl", "huawei",
)

PRECIOS_TABLET_CELU = {
    "tablet_top": {"label": "TABLET TOP/CHIP", "min": 90_000, "max": 280_000},
    "tablet_pro": {"label": "TABLET CHIP PRO", "min": 180_000, "max": 550_000},
    "celu_8_256": {"label": "CELU 8GB/256GB+", "min": 120_000, "max": 330_000},
    "celu_chip": {"label": "CELULAR CHIP BUENO", "min": 120_000, "max": 360_000},
}

PRECIOS_PEQUENOS = {
    "air_fryer_6l": {"label": "AIR FRYER >=6L", "min": 35_000, "max": 90_000},
    "microondas": {"label": "MICROONDAS", "min": 40_000, "max": 100_000},
}

SUPERMERCADOS_NOMBRES = {
    "día", "dia", "carrefour", "disco", "vea", "jumbo", "toledo", "comodín", "comodin",
}

UMBRAL_TICKET_BAJO = 20_000
DESCUENTO_MIN_BARATO = 70
CUBIERTA_MAX_PRECIO = 100_000
TTL_DIRECTO = 7 * 24 * 3600
DESCUENTO_MIN_SUPER_DIRECTO = 20

MUEBLE_ACCESORIO_RE = re.compile(
    r"\b(muebles?|repisas?|porta\s*botellas|botelleros?|nichos?|melamina|madera|racks?|estantes?|"
    r"porta\s*microondas|esterilizadores?|tapers?|contenedores?|hermetic[oa]s?|moldes?|silicona|"
    r"bandejas?|accesorios?|set\s+x?\d+|pack\s+x?\d+|recipientes?|antiadherente|fundas?|cobertores?|"
    r"soportes?|platos?)\b",
    re.IGNORECASE,
)

BASURA_GENERAL_RE = re.compile(
    r"\b(aerocamara|aero\s*camara|boquilla|acople|espatula|rattan|cajonera|organizador|calendario|"
    r"anaquel|huevera|burlete|termostato|bisagra|tanque|dispenser|repuesto|"
    r"posa\s*ollas|basurero|cesto|almohadon|oximetro|cortador\s+de\s+pizza|"
    r"alacena|mesada|aparador|despensero|bolsas?\s+para\s+freezer)\b",
    re.IGNORECASE,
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
    r"lavandina|detergente|suavizante|limpiavidrios|insecticida|alimento\s+para\s+(perros|gatos)|"
    r"piedras\s+sanitarias|bolsas?\s+para\s+residuos)\b",
    re.IGNORECASE,
)

TECH_ELECTRO_GUARD_RE = re.compile(
    r"\b(notebook|laptop|netbook|tablet|ipad|galaxy\s+tab|smartphone|celular|iphone|"
    r"tv|smart\s+tv|televisor|qled|oled|heladera|freezer|frigobar|cava|vinoteca|"
    r"microondas|air\s*fryer|airfryer|freidora|lavarropas|lavasecarropas|cocina)\b",
    re.IGNORECASE,
)

EXCLUIR_NOTEBOOK_RE = re.compile(
    r"\b(cargador|fuente|bateria|batería|mochila|base|cooler|pad|funda|estuche|"
    r"repuesto|teclado|pantalla|display|combo|kit|dock|hub|chromebook|refurbished|reacondicionado)\b",
    re.IGNORECASE,
)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
    "Accept": "application/json",
}


def pesos(x):
    return f"${x:,.0f}".replace(",", ".")


def normalizar(texto):
    t = unicodedata.normalize("NFKD", str(texto).lower())
    return "".join(c for c in t if not unicodedata.combining(c))


def es_supermercado(tienda):
    return (
        tienda.get("grupo") == "cencosud_super"
        or tienda["nombre"].strip().lower() in SUPERMERCADOS_NOMBRES
    )


def es_basura_super(nombre_norm):
    if BASURA_GENERAL_RE.search(nombre_norm):
        return True
    if COMESTIBLE_CONSUMO_RE.search(nombre_norm) and not TECH_ELECTRO_GUARD_RE.search(nombre_norm):
        return True
    return False


def solo_envio_internacional(producto):
    hay_local = False
    hay_inter = False
    for it in producto.get("items") or []:
        for s in it.get("sellers") or []:
            of = s.get("commertialOffer") or {}
            if (of.get("AvailableQuantity") or 0) <= 0 or (of.get("Price") or 0) <= 0:
                continue
            vende = normalizar(s.get("sellerName") or "")
            if "internacional" in vende:
                hay_inter = True
            else:
                hay_local = True
    return hay_inter and not hay_local


def parchear_filtros_electro():
    original = getattr(core, "extraer_candidatos_oferta", None)
    if original is None:
        print("⚠️ core.extraer_candidatos_oferta no existe: filtros previos INACTIVOS", flush=True)
        return

    def filtrado(producto, base_url):
        nombre = normalizar(producto.get("productName", ""))
        if es_basura_super(nombre) or MUEBLE_ACCESORIO_RE.search(nombre):
            return None
        if "envio internacional" in nombre or solo_envio_internacional(producto):
            return None

        info = original(producto, base_url)
        if not info:
            return None

        vendedor = normalizar(info.get("vendedor") or info.get("seller") or info.get("sellerName") or "")
        if "internacional" in vendedor:
            return None

        precio = info["precio"]
        if re.search(r"\b(cubierta|neumatico|neumaticos)\b", nombre) and precio > CUBIERTA_MAX_PRECIO:
            return None
        if precio < UMBRAL_TICKET_BAJO and info["descuento"] < DESCUENTO_MIN_BARATO:
            return None

        # Candados de techo también para el escáner general de core
        if "heladera" in nombre:
            es_nfi = bool(re.search(r"no[\s-]?frost", nombre)) and "inverter" in nombre
            if not es_nfi and precio > 480_000:
                return None
            if es_nfi and precio > 1_000_000:
                return None
        if "microondas" in nombre and precio > 100_000:
            return None
        if re.search(r"\b(air\s*fryer|airfryer|freidora\s+de\s+aire)\b", nombre) and precio > 90_000:
            return None

        return info

    core.extraer_candidatos_oferta = filtrado


def extraer_litros(texto):
    m = re.search(r"\b([1-9]\d|[1-8]\d{2})\s*(?:l|lt|lts|litros)\b", texto)
    return int(m.group(1)) if m else None


def _extraer_promo_cuotas(offer, item):
    cuotas_sin_interes = 0
    for inst in offer.get("Installments") or []:
        if (inst.get("InterestRate") or 0) == 0:
            cuotas_sin_interes = max(cuotas_sin_interes, int(inst.get("NumberOfInstallments") or 0))

    beneficios = []
    for teaser in offer.get("Teasers") or []:
        name = (teaser.get("Name") or "").strip()
        if name:
            beneficios.append(name)
    for rb in item.get("teasers") or []:
        name = (rb.get("Name") or "").strip()
        if name:
            beneficios.append(name)

    partes = []
    if cuotas_sin_interes >= 6:
        partes.append(f"{cuotas_sin_interes} s/int")
    if beneficios:
        partes.append(", ".join(dict.fromkeys(beneficios))[:60])
    return cuotas_sin_interes, " | ".join(partes)


def clasificar_frio(p):
    nombre = normalizar(p.get("productName", ""))
    if es_basura_super(nombre) or MUEBLE_ACCESORIO_RE.search(nombre) or re.search(
        r"\b(exhibidora|repuesto|burlete|placa|termostato|motor|estante|cajon|funda|"
        r"anaquel|huevera|fabrica de hielo|tapa|bandeja|tanque|dispenser|filtro|bisagra)\b",
        nombre,
    ):
        return None, "no_coincide"

    if re.search(r"\b(cava|vinoteca)\b", nombre):
        if not re.search(r"\b(compresor|termoelectrica|electrica|climatizada|enfriadora|digital|led|display|\d+\s*w)\b", nombre):
            return None, "cava_mueble"
        litros = extraer_litros(nombre)
        return "cava_vino", litros or "CAVA"

    if re.search(r"\b(side\s*by\s*side|french\s*door)\b", nombre):
        return "side_by_side", "SBS"

    partes = [nombre]
    for clave in p.get("allSpecifications") or []:
        for valor in p.get(clave) or []:
            c, v = normalizar(clave), normalizar(valor)
            if v.strip() in ("si", "yes"):
                partes.append(c)
            elif v.strip() != "no":
                partes.append(f"{c} {v}" if "inverter" not in c else v)
    texto = " | ".join(partes)

    litros = extraer_litros(nombre) or extraer_litros(texto)
    es_freezer = "freezer" in nombre and "heladera" not in nombre
    es_frigobar = "frigobar" in nombre or "mini bar" in nombre or "minibar" in nombre
    es_heladera = "heladera" in nombre

    if es_freezer:
        if "inverter" in texto and (litros is None or litros >= 200):
            return "freezer_inv", litros or 200
        return None, "no_coincide"

    if not es_frigobar and not es_heladera:
        return None, "no_coincide"

    if es_frigobar:
        if litros is None or litros < PRECIOS_FRIO["frigobar_40"]["litros_min"]:
            return None, "frigobar_chico_o_sin_litros"
        return "frigobar_40", litros

    if litros is None or litros < 200:
        return None, "heladera_chica_o_sin_litros"

    es_no_frost = bool(re.search(r"no[\s-]?frost", texto))
    es_inverter = "inverter" in texto

    if es_no_frost and es_inverter:
        if litros >= 300:
            marca = normalizar(p.get("brand", ""))
            es_top = bool(MARCAS_TOP_FRIO_RE.search(f"{nombre} {marca}"))
            return ("nfi_300_top" if es_top else "nfi_300"), litros
        return "nfi_200", litros
    return "comun_200", litros


def clasificar_tv(p):
    nombre = normalizar(p.get("productName", ""))
    if es_basura_super(nombre) or MUEBLE_ACCESORIO_RE.search(nombre) or not re.search(r"\b(tv|smart tv|televisor|qled)\b", nombre):
        return None, "no_coincide"
    if re.search(
        r"\b(soporte|control|remoto|cable|antena|funda|barra de sonido|soundbar|rack|mesa|tv box|stick|"
        r"tira led|tiras led|hue play|gradient|retroiluminacion|luces|kit led|proyector)\b",
        nombre,
    ):
        return None, "no_coincide"

    m = re.search(r"\b(50|55|60|65)\s*(?:\"|''|pulg|pulgadas)?\b", nombre)
    if not m:
        return None, "otra_pulgada"
    pulg = int(m.group(1))

    partes = [nombre]
    for clave in p.get("allSpecifications") or []:
        for valor in p.get(clave) or []:
            partes.append(f"{normalizar(clave)} {normalizar(valor)}")
    texto = " | ".join(partes)

    es_qled_mini = bool(re.search(r"\b(qled|mini\s*led|miniled|qd-mini|neo qled|oled)\b", texto))
    if es_qled_mini:
        return f"qled_{pulg}", pulg
    if pulg in (50, 55):
        return f"led_{pulg}", pulg
    return "led_60_65", pulg


def clasificar_notebook(p):
    nombre = normalizar(p.get("productName", ""))
    if es_basura_super(nombre) or MUEBLE_ACCESORIO_RE.search(nombre) or not re.search(r"\b(notebook|laptop|netbook)\b", nombre):
        return None, "no_coincide"
    if EXCLUIR_NOTEBOOK_RE.search(nombre):
        return None, "accesorio_o_refurb"
    for clave, patron in PATRONES_CPU_NOTEBOOK:
        if patron.search(nombre):
            return clave, clave.upper()
    return None, "sin_cpu_regla"


def clasificar_tablet_celu(p):
    nombre = normalizar(p.get("productName", ""))
    if es_basura_super(nombre) or MUEBLE_ACCESORIO_RE.search(nombre) or EXCLUIR_NOTEBOOK_RE.search(nombre):
        return None, "no_coincide"
    tiene_chip = any(re.search(rf"\b{re.escape(c)}\b", nombre) for c in BUENOS_PROCESADORES_CELU_TABLET)
    es_tablet = bool(re.search(r"\b(tablet|ipad|galaxy tab|redmi pad|poco pad|moto tab)\b", nombre))
    es_celu = bool(re.search(r"\b(celular|smartphone|iphone|galaxy s\d+|galaxy a\d+|moto g\d+|motorola edge|redmi note|poco|camon)\b", nombre))
    if es_tablet:
        es_top = any(m in nombre for m in MARCAS_TABLET_TOP)
        if tiene_chip and (es_top or "ipad" in nombre):
            return "tablet_pro", "CHIP_TOP"
        if es_top or tiene_chip:
            return "tablet_top", "TAB"
    if es_celu:
        tiene_8_256 = bool(re.search(r"\b(8|12|16)\s*gb\b", nombre) and re.search(r"\b(256|512)\s*gb\b", nombre))
        if tiene_8_256:
            return "celu_8_256", "8/256+"
        if tiene_chip:
            return "celu_chip", "CHIP"
    return None, "no_coincide"


def clasificar_pequenos(p):
    nombre = normalizar(p.get("productName", ""))
    if es_basura_super(nombre) or MUEBLE_ACCESORIO_RE.search(nombre):
        return None, "no_coincide"
    if re.search(r"\b(air\s*fryer|airfryer|freidora\s+de\s+aire)\b", nombre):
        litros = extraer_litros(nombre)
        if litros is not None and litros >= 6:
            return "air_fryer_6l", litros
        return None, "air_fryer_chica_o_sin_L"
    if re.search(r"\b(horno\s+microondas|microondas)\b", nombre):
        litros = extraer_litros(nombre)
        return "microondas", f"{litros}L" if litros else "MW"
    return None, "no_coincide"


def mejor_oferta(p):
    mejor = None
    for it in p.get("items") or []:
        for s in it.get("sellers") or []:
            vende = s.get("sellerName") or ""
            if "internacional" in normalizar(vende):
                continue
            of = s.get("commertialOffer") or {}
            precio = of.get("Price") or 0
            if (of.get("AvailableQuantity") or 0) > 0 and precio > 0:
                if mejor is None or precio < mejor["precio"]:
                    cuotas_si, promo_txt = _extraer_promo_cuotas(of, it)
                    mejor = {
                        "precio": precio,
                        "lista": of.get("ListPrice") or precio,
                        "sku": it.get("itemId"),
                        "seller": s.get("sellerId"),
                        "vende": vende,
                        "cuotas_si": cuotas_si,
                        "promo_txt": promo_txt,
                    }
    return mejor


def traer_busquedas(tienda, busquedas):
    base = tienda["url"].rstrip("/")
    url = f"{base}/api/catalog_system/pub/products/search"
    productos, estado = [], []
    vistos_ids = set()
    es_super = es_supermercado(tienda)

    with requests.Session() as s:
        for termino, tope in busquedas:
            tope_efectivo = min(tope, 100) if es_super else tope
            for desde in range(0, tope_efectivo, 50):
                params = {"ft": termino, "_from": desde, "_to": desde + 49}
                try:
                    r = s.get(url, params=params, headers=HEADERS, timeout=10)
                    data = r.json() if r.status_code in (200, 206) else None
                except (requests.RequestException, ValueError) as e:
                    estado.append(f"{termino}:{type(e).__name__}")
                    break
                if not isinstance(data, list):
                    if r.status_code != 400:
                        estado.append(f"{termino}:HTTP {r.status_code}")
                    break
                for p in data:
                    pid = p.get("productId") or p.get("link")
                    if pid not in vistos_ids:
                        vistos_ids.add(pid)
                        productos.append(p)
                if len(data) < 50:
                    break
    return tienda, productos, estado


def escanear_categoria_directa(tiendas, vistos, titulo, emoji, busquedas, clasificador, reglas, prefijo_clave, sufijo_unidad, dry_run=False, log_compacto=True):
    print(f"\n{emoji} === BARRIDO {titulo} ===", flush=True)
    total = 0
    with ThreadPoolExecutor(max_workers=8) as ex, requests.Session() as sesion:
        for fut in as_completed([ex.submit(traer_busquedas, t, busquedas) for t in tiendas]):
            tienda, productos, estado = fut.result()
            es_super = es_supermercado(tienda)
            motivos = Counter()
            for p in productos:
                cat, info = clasificador(p)
                if not cat:
                    motivos[info] += 1
                    continue
                o = mejor_oferta(p)
                if not o:
                    motivos["sin_stock"] += 1
                    continue
                if cat == "freezer_inv" and o["cuotas_si"] >= 12:
                    cat = "freezer_inv_cuotas"

                regla = reglas[cat]
                if not (regla["min"] <= o["precio"] <= regla["max"]):
                    motivos["fuera_precio"] += 1
                    continue

                desc = round((1 - o["precio"] / o["lista"]) * 100) if o["lista"] > o["precio"] else 0
                if es_super and desc < DESCUENTO_MIN_SUPER_DIRECTO and o["cuotas_si"] < 12:
                    motivos["sin_ganga_super"] += 1
                    continue
                if cat in ("celu_chip", "tablet_top") and desc < 20 and o["cuotas_si"] < 12:
                    motivos["sin_descuento_tc"] += 1
                    continue

                clave = f"{prefijo_clave}::{p.get('link')}"
                previo = vistos.get(clave)
                if isinstance(previo, dict) and o["precio"] > previo.get("precio", 0) * 0.97:
                    motivos["ya_avisada"] += 1
                    continue

                if hasattr(core, "verificar_precio_y_stock_real"):
                    real = core.verificar_precio_y_stock_real(sesion, tienda["url"], o["sku"], o["seller"])
                    if not isinstance(real, (int, float)) or not (regla["min"] <= real <= regla["max"]):
                        motivos["checkout_no_confirma"] += 1
                        continue
                    o["precio"] = real

                extra = f" (lista {pesos(o['lista'])}, -{desc}%)" if desc else ""
                vende = f"\n🏪 Vende: {html.escape(o['vende'])}" if str(o["seller"]) != "1" else ""
                promo = f"\n💳 {html.escape(o['promo_txt'])}" if o.get("promo_txt") else ""
                nombre_p = p.get("productName", "")
                unidad = sufijo_unidad if isinstance(info, int) else ""

                if dry_run:
                    print(
                        f"   🧪 [DRY-RUN] [{regla['label']}] {tienda['nombre']} | "
                        f"{info}{unidad} | {pesos(o['precio'])}{extra} | {nombre_p[:55]}",
                        flush=True,
                    )
                    motivos["SIMULADA"] += 1
                    total += 1
                    continue

                try:
                    core.enviar_telegram(
                        f"{emoji} <b>{regla['label']} ({html.escape(tienda['nombre'])})</b>\n"
                        f"{html.escape(nombre_p)} ({info}{unidad})\n"
                        f"💰 <b>{pesos(o['precio'])}</b>{extra}{promo}{vende}\n"
                        f"🔗 {html.escape(p.get('link', ''))}"
                    )
                    print(
                        f"   {emoji} ENVIADA [{regla['label']}] ({tienda['nombre']}): "
                        f"{nombre_p[:50]} | {info}{unidad} | {pesos(o['precio'])}{extra}",
                        flush=True,
                    )
                except Exception as e:
                    motivos["error_telegram"] += 1
                    print(f"   ⚠️ Telegram: {e}", flush=True)
                    continue

                vistos[clave] = {"exp": time.time() + TTL_DIRECTO, "precio": o["precio"]}
                motivos["ENVIADA"] += 1
                total += 1

            resumen = (
                f"env {motivos['ENVIADA']} | fuera_p {motivos['fuera_precio']} | "
                f"s/stock {motivos['sin_stock']} | err {motivos['checkout_no_confirma'] + motivos['error_telegram']}"
                if log_compacto else str(dict(motivos))
            )
            print(f"   · {tienda['nombre']}: {len(productos)} prods | {resumen} {estado or ''}", flush=True)
    print(f"{emoji} === FIN BARRIDO {titulo}: {total} enviadas ===\n", flush=True)
    return total


def escanear_grupo(tiendas, segundos, c_exec, vistos, historial, turnos, resultados, dry_run=False):
    core.SEGUNDOS_POR_TIENDA = segundos
    total = 0
    with ThreadPoolExecutor(max_workers=core.MAX_WORKERS_TIENDAS) as t_exec:
        futuros = {
            t_exec.submit(core.escanear_una_tienda, t, c_exec, vistos, historial, turnos): t["nombre"]
            for t in tiendas
        }
        for fut in as_completed(futuros):
            nombre = futuros[fut]
            try:
                cnt, nom, rev = fut.result()
                total += cnt
                resultados.append((nom, cnt, rev))
            except Exception as e:
                print(f"   ⚠️ Error en {nombre}: {e!r}", flush=True)
                resultados.append((nombre, 0, 0))
            if not dry_run:
                core.checkpoint(vistos, historial)
    return total


def main():
    parser = argparse.ArgumentParser(description="Scanner VTEX - Electro / Supermercados")
    parser.add_argument("--reset", action="store_true", help="Borra vistos e historial de Electro")
    parser.add_argument("--dry-run", action="store_true", help="Simula barridos directos sin enviar Telegram ni guardar archivos")
    args = parser.parse_args()

    parchear_filtros_electro()
    if args.reset and not args.dry_run:
        core.resetear_archivos_estado()
        print("🧹 Estado de Electro reiniciado.", flush=True)

    activas = [t for t in core.TIENDAS_VTEX if t.get("escanear", True) and t["rubro"] == "electro"]
    retail = [t for t in activas if t["grupo"] in core.GRUPOS_RETAIL_ELECTRO]
    resto = [t for t in activas if t["grupo"] not in core.GRUPOS_RETAIL_ELECTRO]
    print(f"⚡ Electro Scanner: {len(retail)} retail + {len(resto)} resto", flush=True)

    vistos = core.limpiar_vistos_expirados(core.cargar_json(core.ARCHIVO_VISTOS, {}))
    historial = core.limpiar_historial_viejo(core.cargar_json(core.ARCHIVO_HISTORIAL, {}))
    turnos = core.cargar_json(core.ARCHIVO_TURNOS, {})

    inicio = time.time()
    core._deadline = inicio + core.MINUTOS_MAXIMOS * 60
    core._fallos_dominio.clear()
    core._enviados_titulo_precio.clear()

    alertas = 0
    alertas += escanear_categoria_directa(
        activas, vistos, "FRIO", "🧊",
        (("heladera", 300), ("frigobar", 100), ("freezer", 150), ("cava", 100)),
        clasificar_frio, PRECIOS_FRIO, "frio_directo", "L", dry_run=args.dry_run,
    )
    alertas += escanear_categoria_directa(
        activas, vistos, "TV (QLED / MINI LED / LED)", "📺",
        (("televisor", 200), ("qled", 100), ("smart", 150)),
        clasificar_tv, PRECIOS_TV, "tv_directo", '"', dry_run=args.dry_run,
    )
    alertas += escanear_categoria_directa(
        activas, vistos, "NOTEBOOKS", "💻",
        (("notebook", 150),),
        clasificar_notebook, PRECIOS_NOTEBOOK, "nb_directo", "", dry_run=args.dry_run,
    )
    alertas += escanear_categoria_directa(
        activas, vistos, "TABLETS / CELUS", "📱",
        (("tablet", 120), ("smartphone", 150), ("celular", 150)),
        clasificar_tablet_celu, PRECIOS_TABLET_CELU, "tc_directo", "", dry_run=args.dry_run,
    )
    alertas += escanear_categoria_directa(
        activas, vistos, "PEQUEÑOS ELECTRO", "🍳",
        (("airfryer", 120), ("freidora", 120), ("microondas", 120)),
        clasificar_pequenos, PRECIOS_PEQUENOS, "peq_directo", "L", dry_run=args.dry_run,
    )

    if args.dry_run:
        print(f"🧪 DRY-RUN finalizado en {round(time.time() - inicio)}s (no se enviaron mensajes ni se guardó estado).", flush=True)
        return

    core.checkpoint(vistos, historial)

    resultados = []
    with ThreadPoolExecutor(max_workers=core.MAX_WORKERS_COMPETENCIA) as c_exec:
        alertas += escanear_grupo(retail, SEGUNDOS_RETAIL, c_exec, vistos, historial, turnos, resultados)
        alertas += escanear_grupo(resto, SEGUNDOS_RESTO, c_exec, vistos, historial, turnos, resultados)

    try:
        alertas += core.enviar_resumen_2x1(vistos)
    except Exception as e:
        print(f"   ⚠️ Error enviando 2x1: {e}", flush=True)

    core.guardar_json_atomico(core.ARCHIVO_VISTOS, vistos)
    core.guardar_json_atomico(core.ARCHIVO_HISTORIAL, historial)
    core.guardar_json_atomico(core.ARCHIVO_TURNOS, turnos)

    sin_alertas = sorted(n for n, c, r in resultados if c == 0 and r > 0)
    sin_lectura = sorted(n for n, c, r in resultados if r == 0)
    if sin_alertas:
        print(f"\n📋 Sin alertas: {', '.join(sin_alertas)}", flush=True)
    if sin_lectura:
        print(f"🚫 0 productos revisados (403, error o sin tiempo): {', '.join(sin_lectura)}", flush=True)
    print(f"\n✅ Electro finalizado en {round(time.time() - inicio)}s. Alertas: {alertas}", flush=True)


if __name__ == "__main__":
    main()
