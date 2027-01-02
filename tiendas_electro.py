import argparse
import html
import json
import os
import re
import time
import unicodedata
import urllib.parse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime

import requests
import tiendas as core

core.ARCHIVO_VISTOS = "vistos_electro.json"
core.ARCHIVO_HISTORIAL = "historial_electro.json"
core.ARCHIVO_TURNOS = "turnos_electro.json"
core.MINUTOS_MAXIMOS = 28
core.MAX_WORKERS_TIENDAS = 12
core.MAX_COMP_POR_TIENDA = 60
core.MAX_ALERTAS_POR_TIENDA = 10

ARCHIVO_BASE_DATOS = "base_electro.jsonl"  # Registro histórico append-only

SEGUNDOS_RETAIL = 180
SEGUNDOS_RESTO = 90

# Reglas escalonadas de frío (con pisos mínimos para bloquear repuestos, muebles y máquinas de helado)
PRECIOS_FRIO = {
    "side_by_side": {"label": "HELADERA SIDE BY SIDE < $1M", "min": 400_000, "max": 999_999},
    "nfi_400_top": {"label": "NO FROST INVERTER >=420L (MARCA TOP)", "min": 500_000, "max": 1_299_999, "litros_min": 420},
    "nfi_400": {"label": "NO FROST INVERTER >=420L", "min": 500_000, "max": 1_199_999, "litros_min": 420},
    "nfi_390": {"label": "NO FROST INVERTER 390-419L < $1M", "min": 450_000, "max": 999_999, "litros_min": 390},
    "nfi_300_top": {"label": "NO FROST INVERTER >=300L (MARCA TOP)", "min": 400_000, "max": 1_000_000, "litros_min": 300},
    "nfi_300": {"label": "NO FROST INVERTER >=300L", "min": 400_000, "max": 900_000, "litros_min": 300},
    "nfi_200": {"label": "NO FROST INVERTER >=200L", "min": 250_000, "max": 620_000, "litros_min": 200},
    "comun_200": {"label": "HELADERA COMUN >=200L", "min": 180_000, "max": 500_000, "litros_min": 200},
    "frigobar_40": {"label": "FRIGOBAR >=40L", "min": 70_000, "max": 200_000, "litros_min": 40},
    "freezer_inv_cuotas": {"label": "FREEZER INVERTER >=200L (CUOTAS)", "min": 200_000, "max": 600_000, "litros_min": 200},
    "freezer_inv_contado": {"label": "FREEZER INVERTER >=200L", "min": 200_000, "max": 550_000, "litros_min": 200},
    "cava_electrica": {"label": "CAVA DE VINOS ELECTRICA", "min": 50_000, "max": 150_000},
}

MARCAS_TOP_FRIO_RE = re.compile(
    r"\b(samsung|lg|whirlpool|electrolux|bosch|general electric|ge|ariston)\b",
    re.IGNORECASE,
)

# Reglas escalonadas de TV (QLED/MiniLED y LED 4K)
PRECIOS_TV = {
    "qled_50": {"label": "TV QLED/MINI LED 50\" 4K", "min": 200_000, "max": 550_000},
    "qled_55": {"label": "TV QLED/MINI LED 55\" 4K", "min": 250_000, "max": 700_000},
    "qled_60": {"label": "TV QLED/MINI LED 60\" 4K", "min": 300_000, "max": 1_000_000},
    "qled_65_top": {"label": "TV QLED/MINI LED 65\" 4K (TOP) <= $1.2M", "min": 350_000, "max": 1_200_000},
    "qled_65": {"label": "TV QLED/MINI LED 65\" 4K <= $1.05M", "min": 350_000, "max": 1_050_000},
    "qled_75_top": {"label": "TV QLED/MINI LED 75\"+ 4K (TOP) < $1.9M", "min": 500_000, "max": 1_899_999},
    "qled_75": {"label": "TV QLED/MINI LED 75\"+ 4K < $1.7M", "min": 500_000, "max": 1_699_999},
    "oled_55": {"label": "TV OLED 55\" 4K <= $1.4M", "min": 500_000, "max": 1_400_000},
    "oled_65": {"label": "TV OLED 65\" 4K <= $2.1M", "min": 700_000, "max": 2_100_000},
    "tv_85": {"label": "TV 85\" 4K <= $2.4M", "min": 900_000, "max": 2_400_000},
    "led_50": {"label": "TV LED 50\" 4K", "min": 180_000, "max": 480_000},
    "led_55": {"label": "TV LED 55\" 4K", "min": 220_000, "max": 600_000},
    "led_65_top": {"label": "TV LED 65\" 4K (TOP) <= $950k", "min": 280_000, "max": 950_000},
    "led_60_65": {"label": "TV LED 60\"/65\" 4K <= $850k", "min": 280_000, "max": 850_000},
    "led_75_top": {"label": "TV LED 75\"+ 4K (TOP) <= $1.75M", "min": 450_000, "max": 1_750_000},
    "led_75": {"label": "TV LED 75\"+ 4K <= $1.6M", "min": 450_000, "max": 1_600_000},
}

# Reglas de Notebooks (RTX gamer + MacBook + generaciones anteriores + últimas generaciones)
PRECIOS_NOTEBOOKS = {
    "macbook_pro": {"label": "MACBOOK PRO M2/M3/M4 <= $2.4M", "min": 1_000_000, "max": 2_400_000},
    "macbook_air": {"label": "MACBOOK AIR M2/M3/M4 <= $1.65M", "min": 700_000, "max": 1_650_000},
    "gamer_rtx_alta": {"label": "NOTEBOOK GAMER RTX 4060+ <= $1.95M", "min": 800_000, "max": 1_950_000},
    "gamer_rtx": {"label": "NOTEBOOK GAMER RTX < $1.55M", "min": 600_000, "max": 1_549_999},
    "basica": {"label": "NOTEBOOK BASICA", "min": 150_000, "max": 300_000},
    "entrada": {"label": "NOTEBOOK i3 / RYZEN 3", "min": 250_000, "max": 650_000},
    "entrada_nueva": {"label": "NOTEBOOK i3 / RYZEN 3 (NUEVA GEN)", "min": 300_000, "max": 750_000},
    "media": {"label": "NOTEBOOK i5 / RYZEN 5", "min": 350_000, "max": 900_000},
    "media_nueva": {"label": "NOTEBOOK i5 / RYZEN 5 (NUEVA GEN)", "min": 400_000, "max": 1_000_000},
    "alta": {"label": "NOTEBOOK i7 / RYZEN 7", "min": 500_000, "max": 1_200_000},
    "alta_nueva": {"label": "NOTEBOOK i7 / RYZEN 7 (NUEVA GEN)", "min": 550_000, "max": 1_350_000},
}

# Impresoras WiFi a color
PRECIOS_IMPRESORAS = {
    "imp_continuo_wifi": {"label": "IMPRESORA SISTEMA CONTINUO WIFI COLOR < $280k", "min": 70_000, "max": 279_999},
    "imp_multi_wifi": {"label": "IMPRESORA MULTIFUNCION WIFI COLOR < $200k", "min": 45_000, "max": 199_999},
}

# Pendrives USB
PRECIOS_PENDRIVES = {
    "pendrive_64": {"label": "PENDRIVE 64GB < $13k", "min": 2_000, "max": 12_999},
    "pendrive_128": {"label": "PENDRIVE 128GB < $25k", "min": 3_000, "max": 24_999},
    "pendrive_256": {"label": "PENDRIVE 256GB < $40k", "min": 5_000, "max": 39_999},
}

# Lavasecarropas >8kg
PRECIOS_LAVASECA = {
    "lavaseca": {"label": "LAVASECARROPAS >8KG", "min": 350_000, "max": 900_000},
}

# Lavarropas automáticos >=5kg (carga superior < $400k, frontal < $500k, inverter frontal <= $515k)
PRECIOS_LAVARROPAS = {
    "lavarropas_sup": {"label": "LAVARROPAS CARGA SUP < $400k", "min": 150_000, "max": 399_999},
    "lavarropas_front": {"label": "LAVARROPAS AUTOMATICO < $500k", "min": 180_000, "max": 499_999},
    "lavarropas_inv_front": {"label": "LAVARROPAS INVERTER FRONTAL <= $515k", "min": 200_000, "max": 515_000},
}

# Combos Sommier + Colchón (OBLIGATORIO ambos juntos)
PRECIOS_SOMMIER = {
    "sommier_1p": {"label": "SOMMIER + COLCHÓN 1 PLAZA < $250k", "min": 80_000, "max": 249_999},
    "sommier_1pm": {"label": "SOMMIER + COLCHÓN 1 1/2 PLAZA < $340k", "min": 110_000, "max": 339_999},
    "sommier_2p": {"label": "SOMMIER + COLCHÓN 2 / 2 1/2 PLAZAS < $450k", "min": 150_000, "max": 449_999},
    "sommier_queen": {"label": "SOMMIER + COLCHÓN QUEEN < $500k", "min": 180_000, "max": 499_999},
    "sommier_king": {"label": "SOMMIER + COLCHÓN KING < $600k", "min": 220_000, "max": 599_999},
}

# Colchones solos (sin sommier, sin accesorios ni inflables/cuna/colchonetas)
PRECIOS_COLCHON = {
    "colchon_1p": {"label": "COLCHÓN 1 PLAZA < $70k", "min": 25_000, "max": 69_999},
    "colchon_1pm": {"label": "COLCHÓN 1 1/2 PLAZA < $120k", "min": 40_000, "max": 119_999},
    "colchon_2p": {"label": "COLCHÓN 2 / 2 1/2 PLAZAS < $160k", "min": 60_000, "max": 159_999},
    "colchon_queen": {"label": "COLCHÓN QUEEN < $200k", "min": 80_000, "max": 199_999},
    "colchon_king": {"label": "COLCHÓN KING < $350k", "min": 120_000, "max": 349_999},
}

# Pequeños electro: Air Fryer >=6L <= $80k | Microondas >20L < $110k | Cafeteras | Pava < $20k
PRECIOS_PEQUENOS = {
    "airfryer_6l": {"label": "AIR FRYER >=6L", "min": 30_000, "max": 80_000},
    "microondas_20l": {"label": "MICROONDAS >20L < $110k", "min": 45_000, "max": 109_999},
    "cafetera_capsulas": {"label": "CAFETERA CÁPSULAS NESPRESSO/DOLCE GUSTO < $160k", "min": 45_000, "max": 159_999},
    "cafetera_espresso": {"label": "CAFETERA ESPRESSO 15-20 BAR < $110k", "min": 40_000, "max": 109_999},
    "pava_electrica": {"label": "PAVA ELÉCTRICA < $16k", "min": 8_000, "max": 15_999},
}

# Celulares (Ultra/Fold + Flagship S25+ + 4 tiers sin engaño de RAM virtual) y Tablets (100% nuevas)
PRECIOS_MOVILES = {
    "celu_ultra_fold": {"label": "CELULAR ULTRA / PRO MAX / Z FOLD < $1.55M", "min": 750_000, "max": 1_549_999},
    "celu_flagship_s25": {"label": "CELULAR FLAGSHIP NUEVO (S25+) < $1.2M", "min": 550_000, "max": 1_199_999},
    "celu_gama_alta": {"label": "CELULAR GAMA ALTA", "min": 550_000, "max": 1_150_000},
    "celu_edge50_fusion": {"label": "MOTO EDGE 50 FUSION < $550k", "min": 350_000, "max": 549_999},
    "celu_media_alta": {"label": "CELULAR GAMA MEDIA-ALTA", "min": 350_000, "max": 600_000},
    "celu_oukitel": {"label": "CELULAR OUKITEL", "min": 150_000, "max": 420_000},
    "celu_camon_30s_pro": {"label": "TECNO CAMON 30S PRO < $350k", "min": 150_000, "max": 349_999},
    "celu_tcl_605": {"label": "TCL 605 8/256 < $320k", "min": 150_000, "max": 319_999},
    "celu_8_256_120hz": {"label": "CELULAR 8/256 120Hz", "min": 150_000, "max": 420_000},
    "celu_bueno": {"label": "CELULAR 8/256 BUEN SPEC", "min": 150_000, "max": 380_000},
    "celu_4_256": {"label": "CELULAR 4/256 ECONÓMICO", "min": 110_000, "max": 230_000},
    "tablet_idea_tab11": {"label": "LENOVO IDEA TAB 11 < $520k", "min": 200_000, "max": 519_999},
    "tablet_alta_nueva": {"label": "TABLET GAMA MEDIA-ALTA/ALTA < $650k", "min": 220_000, "max": 649_999},
    "tablet_120hz": {"label": "TABLET 120Hz BUENA", "min": 150_000, "max": 450_000},
    "tablet_90hz": {"label": "TABLET 90Hz", "min": 100_000, "max": 300_000},
}

# Reglas de Aires Split Inverter por FRIGORÍAS reales
PRECIOS_AIRES = {
    "aire_inv_chico": {"label": "AIRE INVERTER <3000 FG", "min": 250_000, "max": 599_999},
    "aire_inv_3000": {"label": "AIRE INVERTER 3000-3999 FG", "min": 280_000, "max": 699_999},
    "aire_inv_4000": {"label": "AIRE INVERTER 4000-4499 FG", "min": 350_000, "max": 899_999},
    "aire_inv_4500": {"label": "AIRE INVERTER 4500-4999 FG < $1.1M", "min": 400_000, "max": 1_099_999},
    "aire_inv_5000": {"label": "AIRE INVERTER >=5000 FG < $1.35M", "min": 450_000, "max": 1_349_999},
}

PRECIOS_LAVAVAJILLAS_TERMO = {
    "lavavajillas_compacto": {"label": "LAVAVAJILLAS COMPACTO < $310k", "min": 150_000, "max": 309_999},
    "lavavajillas_grande": {"label": "LAVAVAJILLAS 12-15+ CUBIERTOS < $560k", "min": 220_000, "max": 559_999},
    "termotanque_elec_70": {"label": "TERMOTANQUE ELÉCTRICO >=70L < $290k", "min": 120_000, "max": 289_999},
    "termotanque_elec_40": {"label": "TERMOTANQUE ELÉCTRICO 40-69L < $250k", "min": 100_000, "max": 249_999},
}

PRECIOS_HOGAR_SEG_MOV = {
    "hidro_inalambrica": {"label": "HIDROLAVADORA INALÁMBRICA < $45k", "min": 15_000, "max": 44_999},
    "monopatin_500w": {"label": "MONOPATÍN ELÉCTRICO >=500W < $450k", "min": 150_000, "max": 449_999},
    "camara_entrada_top": {"label": "CÁMARA WIFI ENTRADA TOP < $35k", "min": 12_000, "max": 34_999},
    "camara_media_top": {"label": "CÁMARA WIFI GAMA MEDIA TOP < $45k", "min": 15_000, "max": 44_999},
    "termo_stanley": {"label": "TERMO STANLEY < $85k", "min": 30_000, "max": 84_999},
    "termo_pro": {"label": "TERMO ACERO MARCA TOP < $40k", "min": 15_000, "max": 39_999},
    "termo_coleman_bidon": {"label": "TERMO COLEMAN PLÁSTICO/BIDÓN < $15k", "min": 5_000, "max": 14_999},
    "silla_oficina_erg": {"label": "SILLA PC OFICINA ERGONÓMICA < $50k", "min": 20_000, "max": 49_999},
}

PRECIOS_CLIMA_CHICO = {
    "caloventor_2000w": {"label": "CALOVENTOR 2000W", "min": 5_000, "max": 17_999},
}

PRECIOS_IMPRESORAS_3D = {
    "impresora_3d": {"label": "IMPRESORA 3D DE MARCA", "min": 80_000, "max": 249_999},
}

PRECIOS_CONSOLAS = {
    "ps5": {"label": "CONSOLA PS5", "min": 500_000, "max": 1_499_999},
    "xbox_series_x": {"label": "CONSOLA XBOX SERIES X", "min": 450_000, "max": 1_500_000},
    "xbox_series_s": {"label": "CONSOLA XBOX SERIES S", "min": 250_000, "max": 850_000},
    "switch_oled": {"label": "NINTENDO SWITCH OLED <= $480k", "min": 200_000, "max": 480_000},
    "switch_2": {"label": "NINTENDO SWITCH 2 <= $780k", "min": 350_000, "max": 780_000},
    "handheld_pc": {"label": "HANDHELD PC GAMER <= $950k", "min": 400_000, "max": 950_000},
}

PRECIOS_MONITORES = {
    "mon_oled": {"label": "MONITOR OLED / QD-OLED 27-32\" <= $950k", "min": 350_000, "max": 950_000},
    "mon_ultrawide_34": {"label": "MONITOR ULTRAWIDE 34\" <= $480k", "min": 200_000, "max": 480_000},
    "mon_4k": {"label": "MONITOR 4K / UHD", "min": 150_000, "max": 399_999},
    "mon_320hz": {"label": "MONITOR >310Hz", "min": 150_000, "max": 274_999},
    "mon_qhd": {"label": "MONITOR QHD / 2K", "min": 120_000, "max": 259_999},
    "mon_240hz": {"label": "MONITOR 240Hz-309Hz", "min": 100_000, "max": 204_999},
    "mon_180hz": {"label": "MONITOR 180Hz-239Hz", "min": 80_000, "max": 174_999},
    "mon_19_barato": {"label": 'MONITOR <=20" < $55k', "min": 20_000, "max": 54_999},
    "mon_22_barato": {"label": 'MONITOR 21"-22" < $70k', "min": 25_000, "max": 69_999},
    "mon_24_barato": {"label": 'MONITOR 24" < $85k', "min": 25_000, "max": 84_999},
}

PRECIOS_BICIS = {
    "bici_r29": {"label": "BICICLETA RODADO 29", "min": 70_000, "max": 199_999},
    "bici_carbono": {"label": "BICICLETA R29 CUADRO CARBONO", "min": 300_000, "max": 1_500_000},
    "bici_ruta_carbono": {"label": "BICICLETA RUTA/GRAVEL CARBONO", "min": 350_000, "max": 1_500_000},
}

UMBRAL_TICKET_BAJO = 20_000
DESCUENTO_MIN_BARATO = 70
DESCUENTO_MIN_MUEBLES_VALIJAS = 68  # Juegos de mesa/sillas, valijas, equipaje, árboles de pino/navidad
DESCUENTO_GALACTICO_DECO = 85  # Lámparas, láminas, cojines, mantas, bazar barato o Easy <$20k
DESCUENTO_MIN_SELLER_EXTERNO = 78  # Sellers externos de marketplace (LCS IMPORT, Que Paquete, MJ Maderas, etc.)
CUBIERTA_MAX_PRECIO = 100_000
INFLADOR_MAX_PRECIO = 30_000
DESCUENTO_MIN_COPPEL_NO_CALZADO = 70
DESCUENTO_MIN_LILIANA = 75
TTL_DIRECTO = 7 * 24 * 3600

# Solo se estira un 10% si es un descuentazo >= 45%
DESC_OFERTON_FLEXIBLE = 45
MULT_TOLERANCIA_OFERTON = 1.10

BASURA_GENERAL_RE = re.compile(
    r"\b(aerocamara|aero\s*camara|boquilla|acople|espatula|rattan|cajonera|organizador|calendario|"
    r"anaquel|huevera|burlete|termostato|bisagra|bandeja|tanque|dispenser|repuesto|"
    r"posa\s*ollas|basurero|cesto|almohadon|oximetro|"
    r"esterilizadores?|biberones?|mamaderas?|tapers?|contenedores?|hermetic[oa]s?|"
    r"moldes?|silicona|muebles?|repisas?|porta\s*microondas|botelleros?|nichos?|"
    r"papel\s+parchment|rollo\s+de\s+cocina|bolsas?\s+para\s+freezer|mesada|gabinete|"
    r"bateria\s+de\s+cocina|juego\s+de\s+ollas|sartenes?|cacerolas?|juguete|arrastre|"
    r"plato\s+microondas|plato\s+giratorio|"
    r"malla\s+metalica|malla\s+iman|malla\s+silicona|correa\s+para|malla\s+para|"
    r"corbatero|capturadora|cama\s+perro|cama\s+gato|cucha|rascador|mascotas?|"
    r"hamaca|balancin|montessori|pikler|waldorf|pelotero|tobogan|trampolin|cama\s+elastica|"
    r"cubrecolchon|cubre\s+colchon|cubresommier|cubre\s+sommier)\b",
    re.IGNORECASE,
)

MUEBLES_VALIJAS_RE = re.compile(
    r"\b(juego\s+de\s+mesa|sillas?|valijas?|carry\s*on|equipaje|arbol\s+pino|navidad)\b",
    re.IGNORECASE,
)

DECO_BAZAR_RE = re.compile(
    r"\b(lamparas?|velador|plafon|aplique|laminas?|cuadros?|poster|cojin|cojines|"
    r"almohada|almohadon|mantas?|frazada|alfombra|cortina|florero|maceta|adorno|"
    r"espejo\s+deco|portarretrato|camino\s+de\s+mesa|individual|punta\s+hexagonal|mecha|broca|"
    r"microfono|tripode|aro\s+de\s+luz)\b",
    re.IGNORECASE,
)

EXCLUIR_NOTEBOOK_RE = re.compile(
    r"\b(cargador|fuente|bateria|mochila|base|cooler|pad|funda|estuche|"
    r"repuesto|teclado|pantalla|display|combo|kit|dock|hub|chromebook|"
    r"refurbished|reacondicionado|cable|adaptador|soporte)\b",
    re.IGNORECASE,
)

CALZADO_RE = re.compile(
    r"\b(zapatillas?|botas?|botines?|zapatos?|sandalias?|ojotas?|borcegos?|mocasines?)\b",
    re.IGNORECASE,
)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
    "Accept": "application/json",
}

PREFIJOS_DIRECTOS = (
    "frio_directo",
    "ls_directo",
    "tv_directo",
    "nb_directo",
    "peq_directo",
    "mov_directo",
    "aire_directo",
    "clima_directo",
    "imp3d_directo",
    "consola_directo",
    "mon_directo",
    "bici_directo",
    "lav_directo",
    "sommier_directo",
    "colchon_directo",
    "pendrive_directo",
)

_modelos_enviados_corrida = set()
_conteo_modelo_corrida = Counter()
_mejor_precio_modelo_tienda = {}
_vistos_directos_ref = {}
MAX_ALERTAS_MISMO_MODELO_GLOBAL = 3


def pesos(x):
    return f"${x:,.0f}".replace(",", ".")


def normalizar(texto):
    t = unicodedata.normalize("NFKD", str(texto).lower())
    return "".join(c for c in t if not unicodedata.combining(c))


def clave_modelo_dedup(nombre):
    """Genera una clave canónica para evitar duplicar el mismo modelo (ej. Oppo A5 8GB 256GB vs Oppo A5 5G (256+8GB) Blanco, o Tecno Camon 30S Pro en distintos colores)."""
    t = normalizar(nombre)
    t = re.sub(r"\b(\d{1,3})\s*[+/]\s*(\d{1,4})\s*gb\b", r"\1gb \2gb", t)
    t = re.sub(
        r"\b(telefono|celular|smartphone|movil|liberado|dual|sim|4g|5g|lte|nfc|"
        r"blanco|blanca|negro|negra|gris|silver|inox|acero\s+inoxidable|dorado|"
        r"azul|verde|rosa|violeta|celeste|titanio|beige|rojo|roja|amarillo|"
        r"naranja|purpura|graphite|black|white|blue|green|gold|grey|gray|"
        r"interstellar|shim|magic|skin|orbit|artic|glow|titanium|obsidian|"
        r"charcoal|phantom|mystic|aurora|emerald|pearl|midnight|starlight|"
        r"coral|lavender|cream|dark|light|brillante|mate|matte)\b",
        " ",
        t,
    )
    tokens = re.findall(r"[a-z0-9]+", t)
    # Caso frecuente con variantes que omiten RAM/storage en el título (ej: Tecno Camon 30S Pro Gold vs 256+8gb Shim Silver)
    if "camon" in tokens and "30s" in tokens:
        return "tecno camon 30s pro"
    caps = []
    base = []
    for tok in tokens:
        m_cap = re.match(r"^(\d{1,4})(gb|tb)$", tok)
        if m_cap:
            val_gb = int(m_cap.group(1)) * (1024 if m_cap.group(2) == "tb" else 1)
            caps.append((val_gb, tok))
        elif tok.isdigit() and tok in ("128", "256", "512", "8", "12", "16"):
            continue
        else:
            base.append(tok)
    if caps:
        caps_ord = []
        seen_c = set()
        for _, tok in sorted(caps, key=lambda x: x[0]):
            if tok not in seen_c:
                seen_c.add(tok)
                caps_ord.append(tok)
        return " ".join(base[:4] + caps_ord)
    return " ".join(base[:6])


def registrar_en_base_datos(registro):
    """Guarda cada oferta enviada en base_electro.jsonl sin bloquear futuras corridas."""
    with open(ARCHIVO_BASE_DATOS, "a", encoding="utf-8") as f:
        f.write(json.dumps(registro, ensure_ascii=False) + "\n")


def extraer_imagen_vtex(producto):
    """Obtiene la primera URL de imagen válida del producto en VTEX."""
    for it in producto.get("items") or []:
        for img in it.get("images") or []:
            url = (img.get("imageUrl") or "").strip()
            if url.startswith("http"):
                return url
    return None


def enviar_alerta_telegram(mensaje_html, foto_url=None):
    """
    Envía por Telegram con foto (sendPhoto) si hay imagen disponible en VTEX.
    Si falla la foto o no hay token directo en core, cae a core.enviar_telegram.
    Incluye 1 reintento automático ante cortes de conexión (ej: ConnectionResetError 104).
    """
    m_low = (mensaje_html or "").lower()
    es_provincia = (
        core._es_alerta_provincia_compras(mensaje_html)
        if hasattr(core, "_es_alerta_provincia_compras")
        else (
            "provinciacompras.com.ar" in m_low
            or "provincia compras" in re.sub(r"<[^>]+>", " ", (mensaje_html or "").split("\n", 1)[0]).lower()
        )
    )
    if es_provincia and "caba" not in m_low:
        mensaje_html = mensaje_html.rstrip() + "\n📍 <i>Envío solo CABA y Bs. As.</i>"

    token = getattr(core, "TELEGRAM_TOKEN", None) or os.getenv("TELEGRAM_BOT_TOKEN") or os.getenv("TELEGRAM_TOKEN", "")
    if hasattr(core, "_resolver_destino_telegram"):
        chat_id, topic_id = core._resolver_destino_telegram()
    else:
        chat_id = (
            os.getenv("TELEGRAM_GROUP_CHAT_ID")
            or getattr(core, "CHAT_ID", None)
            or os.getenv("TELEGRAM_CHAT_ID")
            or os.getenv("CHAT_ID", "")
        ).strip()
        raw_topic = (os.getenv("TELEGRAM_TOPIC_ID") or "").strip()
        topic_id = int(raw_topic) if raw_topic.isdigit() and int(raw_topic) > 0 else None

    mensaje_orig = mensaje_html
    if hasattr(core, "marcar_o_verificar_nuevo") and core.marcar_o_verificar_nuevo(mensaje_orig):
        mensaje_html = mensaje_html.rstrip() + "\n🆕 <i>PRIMERA VEZ VISTO</i>"
    lock = getattr(core, "_telegram_send_lock", None)
    if lock is not None:
        lock.acquire()
    try:
        if foto_url and hasattr(core, "mejorar_calidad_imagen"):
            foto_url = core.mejorar_calidad_imagen(foto_url)
        if foto_url and token and chat_id:
            url_photo = f"https://api.telegram.org/bot{token}/sendPhoto"
            payload = {
                "chat_id": chat_id,
                "photo": foto_url,
                "caption": mensaje_html[:1024],
                "parse_mode": "HTML",
            }
            if topic_id is not None:
                payload["message_thread_id"] = topic_id
            for intento in range(3):
                try:
                    r = requests.post(url_photo, json=payload, timeout=15)
                    if r.status_code == 200:
                        print("Alerta enviada a Telegram (con foto)!", flush=True)
                        msg_id = None
                        try:
                            msg_id = (r.json().get("result") or {}).get("message_id")
                        except Exception:
                            msg_id = None
                        rid = msg_id if (isinstance(msg_id, int) and not isinstance(msg_id, bool)) else None
                        core.enviar_copia_x_telegram(mensaje_orig, reply_to_message_id=rid)
                        return
                    if r.status_code == 429:
                        if intento < 2:
                            try:
                                wait_s = int((r.json().get("parameters") or {}).get("retry_after") or 5) + 2
                            except Exception:
                                wait_s = 7
                            wait_s = min(40, max(2, wait_s))
                            print(f"   ⚠️ sendPhoto HTTP 429, esperando {wait_s}s ({intento+1}/3)", flush=True)
                            time.sleep(wait_s)
                            continue
                        break
                    # Fallback: bajar la imagen localmente y subirla multipart si Telegram rechaza la URL
                    try:
                        ri = requests.get(foto_url, headers={"User-Agent": HEADERS["User-Agent"]}, timeout=12)
                        if ri.status_code == 200 and ri.content and len(ri.content) < 9_500_000:
                            data_mp = {"chat_id": chat_id, "caption": mensaje_html[:1024], "parse_mode": "HTML"}
                            if topic_id is not None:
                                data_mp["message_thread_id"] = topic_id
                            r2 = requests.post(url_photo, data=data_mp, files={"photo": ("foto.jpg", ri.content)}, timeout=20)
                            if r2.status_code == 200:
                                print("Alerta enviada a Telegram (con foto multipart)!", flush=True)
                                msg_id = (r2.json().get("result") or {}).get("message_id")
                                rid = msg_id if (isinstance(msg_id, int) and not isinstance(msg_id, bool)) else None
                                core.enviar_copia_x_telegram(mensaje_orig, reply_to_message_id=rid)
                                return
                    except Exception:
                        pass
                    break  # si Telegram rechaza la foto, hacemos fallback a texto
                except Exception as e:
                    if intento == 0:
                        time.sleep(1.0)
                        continue
                    print(f"   ⚠️ Fallback foto->texto por error: {e}", flush=True)

        # Fallback a mensaje de texto normal con 1 reintento
        for intento in range(2):
            try:
                res_txt = core.enviar_telegram(mensaje_html)
                rid = res_txt if (isinstance(res_txt, int) and not isinstance(res_txt, bool)) else None
                core.enviar_copia_x_telegram(mensaje_orig, reply_to_message_id=rid)
                return
            except Exception as e:
                if intento == 0:
                    time.sleep(3.0 if "429" in str(e) else 1.0)
                    continue
                raise
    finally:
        if lock is not None:
            lock.release()


def texto_completo_producto(p):
    """Combina nombre, marca, especificaciones VTEX y descripción limpia."""
    partes = [
        normalizar(p.get("productName", "")),
        normalizar(p.get("brand", "")),
    ]
    for clave in p.get("allSpecifications") or []:
        for valor in p.get(clave) or []:
            c, v = normalizar(clave), normalizar(valor)
            if v.strip() in ("si", "yes"):
                partes.append(c)
            elif v.strip() != "no":
                partes.append(f"{c} {v}" if "inverter" not in c else v)
    desc = re.sub(r"<[^>]+>", " ", str(p.get("description") or ""))
    if desc.strip():
        partes.append(normalizar(desc[:1200]))
    return " | ".join(partes)


def solo_envio_internacional(producto):
    """True si todos los sellers con stock del producto son envío internacional."""
    hay_local = False
    hay_inter = False
    for it in producto.get("items") or []:
        for s in it.get("sellers") or []:
            of = s.get("commertialOffer") or {}
            if (of.get("AvailableQuantity") or 0) <= 0 or (of.get("Price") or 0) <= 0:
                continue
            vende = normalizar(s.get("sellerName") or "")
            if re.search(r"\b(glic|tiendamia|nocnoc|internacional|international|importado\s+directo)\b", vende):
                hay_inter = True
            else:
                hay_local = True
    return hay_inter and not hay_local


def ya_enviado_en_directo(link, precio):
    """Evita que el barrido general repita un producto ya guardado en vistos_electro.json por los barridos directos."""
    if not link or not _vistos_directos_ref:
        return False
    for pref in PREFIJOS_DIRECTOS:
        previo = _vistos_directos_ref.get(f"{pref}::{link}")
        if isinstance(previo, dict) and precio > previo.get("precio", 0) * 0.97:
            return True
    return False


def parchear_filtros_electro():
    """Descarta antes de comparar en core: basura, muebles/valijas <68%, deco/bazar sin ganga galáctica (>=85%), envío internacional, sellers externos sin ganga real (>=78%), heladeras no-top >900k, infladores >30k, Coppel <70% (salvo calzado), Liliana <75%, impresoras 3D >=250k y duplicados del barrido directo."""
    original = getattr(core, "extraer_candidatos_oferta", None)
    if original is None:
        print("⚠️ core.extraer_candidatos_oferta no existe: filtros previos INACTIVOS", flush=True)
        return

    def filtrado(producto, base_url):
        nombre = normalizar(producto.get("productName", ""))
        if BASURA_GENERAL_RE.search(nombre):
            return None

        if "envio internacional" in nombre or solo_envio_internacional(producto):
            return None

        info = original(producto, base_url)
        if not info:
            return None

        # Evita repetir en el barrido general lo que ya mandó el barrido directo (ej. Lavasecarropas Hisense/Kanjihome o Oppo A5 5G)
        mk_fil = clave_modelo_dedup(nombre)
        if (mk_fil, int(info["precio"])) in _modelos_enviados_corrida:
            return None
        prev_p_mod = _mejor_precio_modelo_tienda.get((normalizar(base_url), mk_fil))
        if prev_p_mod is not None and info["precio"] >= prev_p_mod * 0.95:
            return None
        if ya_enviado_en_directo(producto.get("link") or "", info["precio"]):
            return None

        vendedor = normalizar(info.get("vendedor") or info.get("seller") or info.get("sellerName") or "")
        if "internacional" in vendedor:
            return None

        # Sellers externos de marketplace (seller_id != "1"): suelen inflar lista un 60%, exigir >= 78% OFF
        seller_id = str(info.get("sellerId") or info.get("seller_id") or "")
        es_seller_externo = (seller_id and seller_id != "1") or (
            vendedor and vendedor not in (
                "1", "on city", "fravega", "megatone", "naldo", "musimundo",
                "cetrogar", "casa del audio", "hendel", "coppel", "easy",
                "carrefour", "coto", "jumbo", "disco", "vea", "changomas",
                "authogar", "saturno hogar", "gafa", "smartlife", "exo",
                "tramontina", "volf", "comodin", "puppis",
            )
        )
        if es_seller_externo and info["descuento"] < DESCUENTO_MIN_SELLER_EXTERNO:
            return None

        base_norm = normalizar(base_url)

        # Juegos de mesa/sillas, valijas/carry on/equipaje, árbol pino/navidad: exigir >= 68% OFF
        if MUEBLES_VALIJAS_RE.search(nombre) and info["descuento"] < DESCUENTO_MIN_MUEBLES_VALIJAS:
            return None

        # Freno en barrido general para impresoras 3D >= $250.000 (cubre "Impresora EXO Smart 3D")
        if re.search(r"\bimpresoras?\b.{0,25}\b3d\b", nombre) and info["precio"] >= 250_000:
            return None

        es_caloventor_bueno = bool(re.search(r"\bcaloventor\b", nombre)) and info["precio"] < 18_000

        # Lámparas, láminas, cojines, mantas, micrófonos, accesorios de herramienta o Easy <$20k: solo ganga galáctica (>=85% OFF)
        if not es_caloventor_bueno and (DECO_BAZAR_RE.search(nombre) or ("easy" in base_norm and info["precio"] < UMBRAL_TICKET_BAJO)):
            if info["descuento"] < DESCUENTO_GALACTICO_DECO:
                return None

        # Coppel: indumentaria y cosas varias solo si tienen >= 70% OFF (salvo calzado que pasa normal)
        if "coppel" in base_norm and not CALZADO_RE.search(nombre):
            if info["descuento"] < DESCUENTO_MIN_COPPEL_NO_CALZADO:
                return None

        # Liliana: descuento mínimo 75%
        if "liliana" in base_norm and info["descuento"] < DESCUENTO_MIN_LILIANA:
            return None

        # Freno para el barrido general de core: heladeras >900k solo si son marca top
        if "heladera" in nombre and info["precio"] > 900_000:
            marca = normalizar(producto.get("brand", ""))
            if not MARCAS_TOP_FRIO_RE.search(f"{nombre} {marca}"):
                return None

        # Freno para infladores / compresores de auto > $30.000
        if re.search(r"\b(inflador|compresor\s+auto|compresor\s+12v)\b", nombre) and info["precio"] > INFLADOR_MAX_PRECIO:
            return None

        if re.search(r"\b(cubierta|neumatico|neumaticos)\b", nombre) and info["precio"] > CUBIERTA_MAX_PRECIO:
            return None

        if not es_caloventor_bueno and info["precio"] < UMBRAL_TICKET_BAJO and info["descuento"] < DESCUENTO_MIN_BARATO:
            return None

        return info

    core.extraer_candidatos_oferta = filtrado


def extraer_litros(texto):
    m = re.search(r"\b([1-9]\d{1,2})\s*(?:l|lt|lts|litros)\b", texto)
    return int(m.group(1)) if m else None


def tiene_buenas_cuotas(producto):
    """Detecta si algún seller local con stock ofrece >= 9 cuotas sin interés."""
    for it in producto.get("items") or []:
        for s in it.get("sellers") or []:
            of = s.get("commertialOffer") or {}
            if (of.get("AvailableQuantity") or 0) <= 0 or (of.get("Price") or 0) <= 0:
                continue
            for inst in of.get("Installments") or []:
                n = inst.get("NumberOfInstallments") or 0
                tasa = inst.get("InterestRate") or 0
                if n >= 9 and tasa == 0:
                    return True
    return False


def clasificar_frio(p):
    nombre = normalizar(p.get("productName", ""))
    if re.search(
        r"\b(exhibidora|repuesto|burlete|placa|termostato|motor|estante|cajon|funda|"
        r"anaquel|huevera|fabrica de hielo|tapa|bandeja|tanque|filtro|bisagra|"
        r"bolsa|bolsas|helado|helado casero|antiguo estilo|cuartos de galon)\b",
        nombre,
    ):
        return None, "no_coincide"

    es_cava = "cava" in nombre
    es_freezer = "freezer" in nombre and "heladera" not in nombre and "top freezer" not in nombre
    es_frigobar = "frigobar" in nombre or "mini bar" in nombre or "minibar" in nombre or "bajo mesada" in nombre
    es_heladera = "heladera" in nombre
    if not es_cava and not es_freezer and not es_frigobar and not es_heladera:
        return None, "no_coincide"

    texto = texto_completo_producto(p)

    # Cava de vinos eléctrica <= $150k (bloquea madera, muebles, botelleros y accesorios)
    if es_cava:
        if re.search(
            r"\b(madera|pino|melamina|mueble|botellero|rack|soporte|repisa|estante|"
            r"sacacorchos|accesorio|decantador|copa|copas|funda|vidrio|puerta)\b",
            nombre,
        ):
            return None, "cava_no_electrica"
        es_elec = bool(
            re.search(
                r"\b(electrica|termoelectrica|compresor|display|digital|led|220v|watts|"
                r"temperatura|panel tactil|vondom|peabody|wine|\d+\s*botellas)\b",
                texto,
            )
        )
        if not es_elec:
            return None, "cava_sin_indicio_electrico"
        m_bot = re.search(r"\b(\d{1,2})\s*botellas?\b", texto)
        det_bot = f"{m_bot.group(1)} bot | " if m_bot else ""
        return "cava_electrica", f"{det_bot}Cava eléctrica <=$150k"

    if re.search(r"\b(helado casero|cuartos de galon|hacer helado|maquina de helado)\b", texto):
        return None, "no_coincide"

    litros = extraer_litros(nombre)
    if litros is None:
        litros = extraer_litros(texto)

    if es_freezer:
        if "inverter" not in texto:
            return None, "freezer_no_inverter"
        if litros is None or litros < 200 or litros > 650:
            return None, "freezer_chico_o_sin_litros"
        cat = "freezer_inv_cuotas" if tiene_buenas_cuotas(p) else "freezer_inv_contado"
        return cat, f"{litros}L | Freezer Inverter >=200L"

    if es_frigobar:
        if litros is None or litros < PRECIOS_FRIO["frigobar_40"]["litros_min"] or litros > 150:
            return None, "frigobar_chico_o_sin_litros"
        return "frigobar_40", f"{litros}L | Frigobar >=40L"

    es_side_by_side = bool(re.search(r"\bside[\s\-]*by[\s\-]*side\b", texto))
    if es_side_by_side and (litros is None or 300 <= litros <= 850):
        lbl_l = f"{litros}L | " if litros else ""
        return "side_by_side", f"{lbl_l}Heladera Side by Side < $1M"

    if litros is None or litros < 200 or litros > 750:
        return None, "heladera_chica_o_sin_litros"

    es_no_frost = bool(re.search(r"no[\s-]?frost", texto))
    es_inverter = "inverter" in texto

    if es_no_frost and es_inverter:
        marca = normalizar(p.get("brand", ""))
        es_top = bool(MARCAS_TOP_FRIO_RE.search(f"{nombre} {marca}"))
        if litros >= 420:
            cat = "nfi_400_top" if es_top else "nfi_400"
            tag_m = "Marca TOP <$1.3M" if es_top else "Marca estándar <$1.2M"
            return cat, f"{litros}L | No Frost Inverter ({tag_m})"
        if 390 <= litros <= 419:
            return "nfi_390", f"{litros}L | No Frost Inverter (390-419L <$1M)"
        if litros >= 300:
            cat = "nfi_300_top" if es_top else "nfi_300"
            tag_m = "Marca TOP" if es_top else "Marca estándar <=$900k"
            return cat, f"{litros}L | No Frost Inverter ({tag_m})"
        return "nfi_200", f"{litros}L | No Frost Inverter >=200L"
    return "comun_200", f"{litros}L | Heladera común >=200L"


def clasificar_tv(p):
    nombre = normalizar(p.get("productName", ""))
    if not re.search(r"\b(tv|smart tv|televisor|qled)\b", nombre):
        return None, "no_coincide"
    if re.search(
        r"\b(soporte|control|remoto|cable|antena|funda|barra de sonido|soundbar|rack|mesa|tv box|stick|"
        r"tira led|tiras led|hue play|gradient|retroiluminacion|luces|kit led|proyector|fhd|full\s*hd|hd\s*720)\b",
        nombre,
    ):
        return None, "no_coincide"

    nombre_tv = re.sub(r"/\s*77\b", " ", nombre)
    m = (
        re.search(r"\b(50|55|60|65|75|77|82|85)\s*(?:\"|''|pulg|pulgadas)(?!\s*hz)", nombre_tv)
        or re.search(r"\b(?:smart\s*tv|televisor|tv|qled|led|uhd)\b.{0,28}\b(75|85)\b(?!\s*(?:hz|w|cm|kg))", nombre_tv)
    )
    if not m:
        return None, "otra_pulgada"
    pulg = int(m.group(1))

    texto = texto_completo_producto(p)
    if not re.search(r"\b(4k|uhd|ultra\s*hd|3840\s*x\s*2160)\b", texto):
        return None, "no_es_4k"

    es_oled = bool(re.search(r"\boled\b", nombre))
    if es_oled:
        if pulg == 65:
            return "oled_65", '65" | OLED 4K <=$2.1M'
        if pulg == 55:
            return "oled_55", '55" | OLED 4K <=$1.4M'
    if pulg >= 85:
        return "tv_85", f'{pulg}" | Smart TV 4K <=$2.4M'

    es_qled_mini = bool(re.search(r"\b(qled|mini\s*led|miniled|qd-mini|neo qled)\b", nombre))
    es_top_tv = bool(re.search(r"\b(samsung|lg|sony|tcl|hisense|philips)\b", f"{nombre} {normalizar(p.get('brand', ''))}"))
    if pulg >= 75:
        if es_qled_mini:
            return ("qled_75_top", f'{pulg}" | QLED/MiniLED TOP <$1.9M') if es_top_tv else ("qled_75", f'{pulg}" | QLED/MiniLED <$1.7M')
        return ("led_75_top", f'{pulg}" | LED 4K TOP <=$1.75M') if es_top_tv else ("led_75", f'{pulg}" | LED 4K <=$1.6M')
    if pulg == 65:
        if es_qled_mini:
            return ("qled_65_top", f'{pulg}" | QLED/MiniLED TOP <=$1.2M') if es_top_tv else ("qled_65", f'{pulg}" | QLED/MiniLED <=$1.05M')
        return ("led_65_top", f'{pulg}" | LED 4K TOP <=$950k') if es_top_tv else ("led_60_65", f'{pulg}" | LED 4K <=$850k')
    if es_qled_mini:
        return f"qled_{pulg}", f'{pulg}" | Panel QLED/MiniLED 4K'
    if pulg in (50, 55):
        return f"led_{pulg}", f'{pulg}" | Panel LED 4K'
    return "led_60_65", f'{pulg}" | Panel LED 4K'


def clasificar_notebook(p):
    nombre = normalizar(p.get("productName", ""))
    if not re.search(r"\b(notebook|laptop|netbook|macbook)\b", nombre):
        return None, "no_coincide"
    if EXCLUIR_NOTEBOOK_RE.search(nombre):
        return None, "accesorio_o_excluida"

    texto = texto_completo_producto(p)
    if re.search(r"\b(usad[oa]|reacondicionado|refurbished)\b", texto):
        return None, "accesorio_o_excluida"

    es_outlet = bool(re.search(r"\b(outlet|pixel quemado)\b", texto))
    tag_outlet = " · ⚠️ OUTLET" if es_outlet else ""

    if not es_outlet and "macbook pro" in nombre and re.search(r"\bm[234]\b", f"{nombre} {texto}"):
        return "macbook_pro", "MacBook Pro M2/M3/M4 <=$2.4M"
    if not es_outlet and "macbook air" in nombre and re.search(r"\bm[234]\b", f"{nombre} {texto}"):
        return "macbook_air", "MacBook Air M2/M3/M4 <=$1.65M"
    if not es_outlet and re.search(r"\brtx\s*(?:4060|4070|5060|5070)\b", f"{nombre} {texto}"):
        return "gamer_rtx_alta", "Notebook Gamer RTX 4060+ <=$1.95M"
    if not es_outlet and re.search(r"\brtx\s*(?:2050|3050|3060|3070|3080|4050|4060|4070|4080|4090|5050|5060|5070|5080|5090)?\b", f"{nombre} {texto}"):
        return "gamer_rtx", "Notebook Gamer RTX <$1.55M"

    es_nueva_gen = bool(re.search(
        r"\b(?:i[357][\s\-]?1[34]\d{2,3}[a-z]*|1[34](?:va|th)\s*gen|"
        r"core\s*(?:ultra\s*)?[357]\s*(?:1\d{2}|2\d{2})[a-z]*|core\s+ultra\s*[57]|"
        r"ryzen\s*(?:ai\s*)?[357][\s\-]?(?:7\d{3}|8\d{3}|9\d{3}|3\d{2})[a-z]*|"
        r"r[357][\s\-]?(?:7\d{3}|8\d{3}|9\d{3})[a-z]*)\b",
        texto,
    ))
    if re.search(r"\b(core\s*(?:ultra\s*)?7|i7[\s\-]?[0-9a-z]*|ryzen\s*(?:ai\s*)?7|ryzen7|r7[\s\-][0-9a-z]+|\br7\b)\b", texto):
        if es_nueva_gen:
            return "alta_nueva", f"CPU i7 / Ryzen 7 Nueva Gen{tag_outlet}"
        return "alta", f"CPU i7 / Ryzen 7{tag_outlet}"
    if re.search(r"\b(core\s*(?:ultra\s*)?5|i5[\s\-]?[0-9a-z]*|ryzen\s*(?:ai\s*)?5|ryzen5|r5[\s\-][0-9a-z]+|\br5\b)\b", texto):
        if es_nueva_gen:
            return "media_nueva", f"CPU i5 / Ryzen 5 Nueva Gen{tag_outlet}"
        return "media", f"CPU i5 / Ryzen 5{tag_outlet}"
    if re.search(r"\b(core\s*(?:ultra\s*)?3|i3[\s\-]?[0-9a-z]*|ryzen\s*(?:ai\s*)?3|ryzen3|r3[\s\-][0-9a-z]+|\br3\b)\b", texto):
        if es_nueva_gen:
            return "entrada_nueva", f"CPU i3 / Ryzen 3 Nueva Gen{tag_outlet}"
        return "entrada", f"CPU i3 / Ryzen 3{tag_outlet}"
    if re.search(r"\b(celeron|pentium|athlon|n4020|n4500|n100)\b", texto):
        return "basica", f"CPU Básica (Celeron/Pentium/N100){tag_outlet}"
    return None, "cpu_no_detectado"


def clasificar_lavaseca(p):
    nombre = normalizar(p.get("productName", ""))
    if "lavasecarropas" not in nombre and "lavaseca" not in nombre:
        return None, "no_coincide"
    if re.search(
        r"\b(turbina|reparacion|service|mantenimiento|motor|plaqueta|placa|tambor|fuelle|"
        r"correa|ruleman|rodamiento|puerta|tapa|resistencia|electrovalvula|presostato|"
        r"manguera|filtro|bomba|repuesto|funda|cobertor|juguete|mini|portatil|por\s+calor)\b",
        nombre,
    ):
        return None, "repuesto_o_calor"
    m_kg = re.search(r"\b(\d{1,2})\s*(?:kg|k\b|/\d)", nombre)
    if m_kg and int(m_kg.group(1)) <= 8:
        return None, "lavaseca_8kg_o_menos"
    return "lavaseca", "Lavasecarropas >8kg"


def clasificar_lavarropas(p):
    nombre = normalizar(p.get("productName", ""))
    if "lavarropas" not in nombre or "lavaseca" in nombre or "lavasecarropas" in nombre:
        return None, "no_coincide"
    texto = texto_completo_producto(p)
    blob = f"{nombre} {texto}"
    if re.search(
        r"\b(semiautomatico|semi[\s\-]+automatico|carga\s+manual|manual|clasico|familia|"
        r"lrdr\w*|ltdr\w*|codini|wanke|steelhome|columbia\s+lsc|turbina|reparacion|service|"
        r"mantenimiento|motor|plaqueta|placa|tambor|fuelle|correa|ruleman|rodamiento|puerta|"
        r"tapa|resistencia|electrovalvula|presostato|mini|portatil|"
        r"manguera|filtro|bomba|repuesto|funda|cobertor|base|soporte|carrito|ruedas?|"
        r"juguete|jabon|suavizante|quitamanchas|secarropas\s+por\s+calor|centrifugo|paleta|tacho)\b",
        blob,
    ):
        return None, "no_automatico_o_repuesto"
    m_kg = re.search(r"\b(\d{1,2}(?:[.,]\d)?)\s*kg\b", nombre) or re.search(r"\b(\d{1,2}(?:[.,]\d)?)\s*kg\b", texto)
    if m_kg and float(m_kg.group(1).replace(",", ".")) < 5.0:
        return None, "lavarropas_chico_menos_5kg"
    blob_sin_des = re.sub(r"desagote\s+auto(?:matico)?", " ", blob)
    es_auto = bool(
        re.search(r"\b(automatico|inverter|carga\s+frontal|fuzzy|next|concept)\b", blob_sin_des)
        and "concept 5.05" not in blob_sin_des
    )
    if not es_auto:
        return None, "no_automatico"
    es_carga_sup = bool(
        re.search(r"\b(carga\s+superior|c/superior|c\.\s*superior|sup\.|superior|wmcvsl\w*|top\s+load)\b", blob)
    )
    kg_txt = f"{m_kg.group(1)}kg | " if m_kg else ""
    if es_carga_sup:
        return "lavarropas_sup", f"{kg_txt}Lavarropas automático carga sup <$400k"
    if "inverter" in blob_sin_des:
        return "lavarropas_inv_front", f"{kg_txt}Lavarropas inverter frontal <=$515k"
    return "lavarropas_front", f"{kg_txt}Lavarropas automático <$500k"


def clasificar_pequenos(p):
    nombre = normalizar(p.get("productName", ""))
    if BASURA_GENERAL_RE.search(nombre):
        return None, "basura_o_accesorio"

    if re.search(r"\b(air\s*fryer|airfryer|freidora\s+de\s+aire|freidora\s+sin\s+aceite)\b", nombre):
        if re.search(r"\b(molde|papel|silicona|bandeja|accesorio|canasta|repuesto|set|pack|combo)\b", nombre):
            return None, "accesorio_airfryer"
        litros = extraer_litros(nombre) or extraer_litros(texto_completo_producto(p))
        if litros is None or litros < 6:
            return None, "airfryer_chica_o_sin_litros"
        return "airfryer_6l", f"{litros}L | Air Fryer >=6L"

    if re.search(r"\b(horno\s+microondas|microondas)\b", nombre):
        if re.search(
            r"\b(para\s+microondas|plato|giratorio|puerta|panel|mica|magnetron|"
            r"esterilizador|biberon|biberones|mamadera|vapor|tapa|mueble|porta|repisa)\b",
            nombre,
        ):
            return None, "no_es_microondas"
        litros = extraer_litros(nombre) or extraer_litros(texto_completo_producto(p))
        if litros is None or litros <= 20 or litros > 50:
            return None, "microondas_chico_o_sin_litros"
        return "microondas_20l", f"{litros}L | Microondas >20L <$110k"

    if re.search(r"\bcafetera\b", nombre):
        if re.search(
            r"^\s*(?:espumador|aeroccino|filtro|jarra|vaso|taza|portacapsulas?|porta\s*capsulas?|organizador|descalcificador|limpiador|tamper|molinillo|aceite|lubricante|repuesto|capsulas?)\b|"
            r"\b(para\s+cafetera|para\s+nespresso|para\s+dolce|capsulas?\s+de\s+cafe|"
            r"capsulas?\s+compatibles?|pack\s+x?\s*\d+|x\s*\d+\s*capsulas?|"
            r"cafe\s+molido|cafe\s+en\s+grano|granos?\s+de\s+cafe|polvo|descafeinado|"
            r"aeroccino|portacapsulas?|porta\s*capsulas?|organizador|aceite\s+lubricante|"
            r"descalcificador|limpiador|filtro\s+(?:de\s+papel|permanente|repuesto)|jarra\s+(?:de\s+)?repuesto|"
            r"repuesto|junta|anillo|deposito\s+de|tanque\s+de|bandeja\s+de|cuchara|tamper|molinillo|"
            r"moka|italiana|francesa|prensa|embolo|goteo|cafetera\s+de\s+filtro|manual|portatil|12\s*v|juguete|infantil)\b",
            nombre,
        ):
            return None, "cafetera_excluida_o_accesorio"
        if re.search(
            r"\b(nespresso|dolce\s*gusto|capsulas?|essenza|inissia|pixie|citiz|"
            r"vertuo|genio\s*s|piccolo|minime|mini\s*me|lumio|infinissima|"
            r"krups|delonghi|de\s*longhi|oster\s+prima\s*latte)\b",
            nombre,
        ):
            return "cafetera_capsulas", "Cafetera Nespresso/Dolce Gusto <$160k"
        texto_caf = texto_completo_producto(p)
        if re.search(r"\b(espresso|expreso|(?:15|19|20)\s*bar(?:es)?)\b", f"{nombre} {texto_caf}"):
            return "cafetera_espresso", "Cafetera Espresso 15-20 Bar <$110k"
        return None, "cafetera_no_objetivo"

    if re.search(r"\bpava\b", nombre) and re.search(r"\belectric[oa]\b", nombre):
        if re.search(
            r"\b(12\s*v|24\s*v|auto\b|camion|encendedor|plegable|silicona|viaje|500\s*ml|600\s*ml|0[.,][56]\s*l|"
            r"juguete|infantil|repuesto|base\s+sola|resistencia|tapa\s+para|filtro\s+para)\b",
            nombre,
        ):
            return None, "pava_excluida"
        return "pava_electrica", "Pava Eléctrica <$16k"

    return None, "no_coincide"


def clasificar_moviles(p):
    nombre = normalizar(p.get("productName", ""))
    texto = texto_completo_producto(p)
    if BASURA_GENERAL_RE.search(nombre) or re.search(
        r"\b(funda|vidrio|templado|cargador|cable|auricular|film|protector|soporte|"
        r"malla|correa|usado|usada|reacondicionad[oa]|refurbished|renovad[oa]|renewed|remanufacturad[oa]|exhibicion|caja\s+abierta|outlet|"
        r"moto\s*care|seguro|garantia\s+extendida|proteccion\s+contra\s+accidente|plan\s+de\s+proteccion|care\s*\+)\b",
        nombre,
    ) or re.search(r"\b(usad[oa]|reacondicionad[oa]|refurbished|renovad[oa]|renewed|remanufacturad[oa])\b", texto):
        return None, "accesorio_o_usado"

    es_tablet = bool(re.search(r"\b(tablet|ipad|galaxy tab|redmi pad|poco pad|xiaomi pad|moto tab|idea\s*tab)\b", nombre))
    es_celu = bool(re.search(
        r"\b(celular|smartphone|iphone|galaxy\s*[saz]\d+|moto\s*[ge]\d+|motorola edge|"
        r"razr\s*\d+|redmi|poco|xiaomi|camon|tecno|infinix|nubia|zte|honor|realme|oppo|tcl|bgh|pixel\s*\d+)\b",
        nombre,
    ))
    if not es_tablet and not es_celu:
        return None, "no_coincide"

    # Detectar 4GB física en el título (ej: (256+4GB), 4+4GB, 4/256, 4GB RAM)
    if es_celu and not es_tablet and core.es_celular_4gb_fisica(nombre):
        if re.search(r"\b256\s*gb\b|\b256\s*[+/]", nombre):
            return "celu_4_256", "4GB física / 256GB (económico <=$230k)"
        return None, "4gb_fisica_bloqueada"

    if re.search(r"\b4\s*/\s*64\b|\b4\s*gb\b.{0,20}\b64\s*gb\b|\b64\s*gb\b.{0,20}\b4\s*gb\b", texto):
        return None, "4_64_bloqueado"

    texto_sin_expandible = core.texto_sin_ram_virtual(texto)

    tiene_12_256_plus = bool(
        re.search(r"\b(?:12|16)\s*(?:gb)?\s*[/+]\s*(?:256|512)\b|\b(?:256|512)\s*(?:gb)?\s*[+/]\s*(?:12|16)\s*gb\b", texto_sin_expandible)
        or (re.search(r"\b(?:12|16)\s*gb\b", texto_sin_expandible) and re.search(r"\b(?:256|512)\s*gb\b", texto_sin_expandible))
    )
    tiene_8_256 = bool(
        re.search(r"\b(?:8|12|16)\s*(?:gb)?\s*[/+]\s*(?:256|512)\b|\b(?:256|512)\s*(?:gb)?\s*[+/]\s*(?:8|12|16)\s*gb\b", texto_sin_expandible)
        or (re.search(r"\b(?:8|12|16)\s*gb\b", texto_sin_expandible) and re.search(r"\b(?:256|512)\s*gb\b", texto_sin_expandible))
    )
    tiene_90hz = bool(re.search(r"\b90\s*hz\b", texto))
    tiene_120hz = bool(re.search(r"\b(120|144)\s*hz\b", texto))
    tiene_buen_chip = bool(
        re.search(
            r"\b(snapdragon|dimensity|exynos|tensor|bionic|helio\s*g99|helio\s*g100|g100|g99|"
            r"2\.2\s*ghz|2\.4\s*ghz|2\.5\s*ghz|2\.6\s*ghz|3\.0\s*ghz)\b",
            texto,
        )
    )

    if es_tablet:
        if re.search(r"\blenovo\s+idea\s*tab\b.*\b11\b|\bidea\s*tab\s*11\b", f"{nombre} {texto}"):
            if re.search(r"\b4\s*gb\b", texto_sin_expandible) and not re.search(r"\b(?:6|8|12|16)\s*gb\b", texto_sin_expandible):
                return None, "tablet_4gb_descartada"
            return "tablet_idea_tab11", "Lenovo Idea Tab 11 <$520k"
        es_tab_alta = bool(
            (re.search(r"\bipad\b", nombre) and not re.search(r"\b(ipad\s*[2-8]\b|a1822|a1893|a2197|32\s*gb|16\s*gb|mini\s*[1-5])\b", f"{nombre} {texto}"))
            or re.search(r"\bgalaxy\s*tab\s*s(?:8|9|10|11)\b", nombre)
            or re.search(r"\b(xiaomi\s+pad\s*[67]|redmi\s+pad\s+pro|poco\s+pad|tab\s+p1[12]\s*pro|tab\s+p12|yoga\s+tab)\b", nombre)
            or (re.search(r"\b(?:8|12|16)\s*gb\b", texto_sin_expandible) and re.search(r"\b(2\.5k|3k|3\.2k|oled|amoled|144\s*hz)\b", texto))
        )
        if es_tab_alta:
            return "tablet_alta_nueva", "Tablet Gama Media-Alta/Alta <$650k"
        if tiene_120hz and (tiene_8_256 or tiene_buen_chip or re.search(r"\b(6|8|12)\s*gb\b", texto_sin_expandible)):
            return "tablet_120hz", "Tablet 120Hz + RAM/Chip"
        if tiene_90hz:
            if re.search(r"\b64\s*gb\b", nombre):
                return None, "tablet_90hz_64gb_descartada"
            return "tablet_90hz", "Tablet 90Hz <=$300k"
        return None, "tablet_sin_hz_o_ram"

    # Tier -1: Ultra / Pro Max / Z Fold (< $1.55M)
    es_ultra_fold = bool(
        re.search(r"\bgalaxy\s*s2[56]\s*ultra\b", nombre)
        or re.search(r"\biphone\s*1[67]\s*pro(?:\s*max)?\b", nombre)
        or re.search(r"\bgalaxy\s*z\s*fold\b", nombre)
    )
    if es_ultra_fold:
        return "celu_ultra_fold", "Celular Ultra/Pro Max/Fold <$1.55M"

    # Tier 0: Flagships nuevos del S25 para arriba (< $1.2M)
    es_flagship_s25 = bool(
        (re.search(r"\bgalaxy\s*s2[5-9](?:\s*(?:plus|\+|ultra|edge))?\b", nombre) and not re.search(r"\bfe\b", nombre))
        or re.search(r"\bgalaxy\s*z\s*fold\s*[6-9]\b", nombre)
        or (re.search(r"\biphone\s*(?:16|17)\b", nombre) and not re.search(r"\b(?:16e|se)\b", nombre))
        or (re.search(r"\bxiaomi\s*1[5-9](?:\s*(?:pro|ultra))?\b", nombre) and not re.search(r"\b(?:redmi|lite|15t)\b", nombre))
    )
    if es_flagship_s25:
        return "celu_flagship_s25", "Celular Flagship Nuevo (S25+) <$1.2M"

    # Tier 1: Gama Alta / Flagship ($550k - $1.15M)
    es_gama_alta = bool(
        (re.search(r"\biphone\s*(?:14|15|16|17)\b", nombre) and not re.search(r"\b(?:se|11|12|13)\b", nombre))
        or (re.search(r"\bgalaxy\s*s2[3-6]\b", nombre) and not re.search(r"\bfe\b", nombre))
        or re.search(r"\bgalaxy\s*z\s*(?:flip|fold)\b", nombre)
        or re.search(r"\b(?:edge\s*50\s*ultra|razr\s*(?:50|60))\b", nombre)
        or (re.search(r"\bxiaomi\s*(?:14|15)\b", nombre) and not re.search(r"\b(?:redmi|lite)\b", nombre))
        or (re.search(r"\bpixel\s*(?:8|9|10)\b", nombre) and not re.search(r"\bpixel\s*(?:8|9|10)a\b", nombre))
    )
    if es_gama_alta:
        return "celu_gama_alta", "Celular Gama Alta <=$1.15M"

    if re.search(r"\bedge\s*50\s*fusion\b", nombre):
        return "celu_edge50_fusion", "Moto Edge 50 Fusion <$550k"

    # Tier 2: Gama Media-Alta ($350k - $600k)
    es_media_alta = bool(
        re.search(r"\bgalaxy\s*a5[56]\b", nombre)
        or re.search(r"\bgalaxy\s*s2[3-5]\s*fe\b", nombre)
        or re.search(r"\bedge\s*(?:50|60)\s*(?:pro|fusion|neo)\b", nombre)
        or re.search(r"\bpoco\s*(?:x6\s*pro|x7\s*pro|f6|f7)\b", nombre)
        or re.search(r"\bredmi\s*note\s*(?:13\s*pro\+|14\s*pro(?:\+)?)\b", nombre)
        or re.search(r"\bxiaomi\s*(?:13|14)t\b", nombre)
        or re.search(r"\bhonor\s*200\b", nombre)
        or re.search(r"\bnothing\s*phone\b", nombre)
        or re.search(r"\bpixel\s*[78]a\b", nombre)
        or (tiene_12_256_plus and "5g" in texto and re.search(r"\b(?:amoled|oled|poled|snapdragon|dimensity)\b", texto))
    )
    if es_media_alta and "oukitel" in nombre:
        return "celu_oukitel", "Oukitel <=$420k"
    if es_media_alta:
        return "celu_media_alta", "Celular Gama Media-Alta <=$600k"

    if es_celu and "camon 30s pro" in nombre:
        return "celu_camon_30s_pro", "Tecno Camon 30S Pro <$350k"
    if es_celu and re.search(r"\btcl\s*605\b", nombre):
        return "celu_tcl_605", "TCL 605 8/256 <$320k"

    if es_celu:
        marca_txt = f"{nombre} {normalizar(p.get('brand', ''))}"
        if hasattr(core, "MARCAS_CELU_CONOCIDAS_RE") and not core.MARCAS_CELU_CONOCIDAS_RE.search(marca_txt):
            return None, "marca_celu_desconocida"
        if hasattr(core, "es_celular_6gb_o_128gb_en_titulo") and core.es_celular_6gb_o_128gb_en_titulo(nombre):
            return None, "6gb_o_128gb_titulo"
        if tiene_8_256 and tiene_120hz:
            return "celu_8_256_120hz", "8GB/256GB + 120Hz"
        if tiene_8_256 and tiene_buen_chip:
            return "celu_bueno", "8GB/256GB + Buen Procesador"
        if tiene_8_256:
            return "celu_bueno", "8GB/256GB"
        return None, "celu_sin_specs_minimas"

    return None, "no_coincide"


def clasificar_aires(p):
    nombre = normalizar(p.get("productName", ""))
    if not re.search(r"\b(aire\s+acondicionado|split)\b", nombre):
        return None, "no_coincide"
    if re.search(
        r"\b(unidad\s+exterior|unidad\s+interior|evaporadora|condensadora|compresor|plaqueta|"
        r"reparacion|service|mantenimiento|portatil|ventana|cortina\s+de\s+aire|control\s+remoto|deflector|soporte|mensula|"
        r"ca[ñn]o|aislante|funda|filtro|placa|motor|turbina|capacitor|gas\s+refrigerante|kit\s+(?:de\s+)?instalacion|instalacion)\b",
        nombre,
    ):
        return None, "accesorio_o_no_split"

    if re.search(r"\bon[\s\-]?off\b", nombre):
        return None, "on_off"

    texto = texto_completo_producto(p)
    if "inverter" not in texto:
        return None, "no_inverter"

    fg = core.extraer_frigorias_aire(nombre) or core.extraer_frigorias_aire(texto)
    if not fg or fg < 2000 or fg > 12000:
        return None, "fg_no_detectadas"
    if fg < 3000:
        return "aire_inv_chico", f"{fg} fg | Split Inverter <3000 fg (<$600k)"
    if fg < 4000:
        return "aire_inv_3000", f"{fg} fg | Split Inverter 3000-3999 fg (<$700k)"
    if fg < 4500:
        return "aire_inv_4000", f"{fg} fg | Split Inverter 4000-4499 fg (<$900k)"
    if fg < 5000:
        return "aire_inv_4500", f"{fg} fg | Split Inverter 4500-4999 fg (<$1.1M)"
    return "aire_inv_5000", f"{fg} fg | Split Inverter >=5000 fg (<$1.35M)"


def clasificar_clima_chico(p):
    nombre = normalizar(p.get("productName", ""))
    if "caloventor" not in nombre:
        return None, "no_coincide"
    if re.search(r"\b(repuesto|resistencia|termostato|motor|rejilla|funda)\b", nombre):
        return None, "accesorio"
    texto = texto_completo_producto(p)
    if not re.search(r"\b2000\s*w(?:atts)?\b", texto):
        return None, "no_2000w"
    return "caloventor_2000w", "Caloventor 2000W <$18k"


def clasificar_impresoras_3d(p):
    nombre = normalizar(p.get("productName", ""))
    if not re.search(r"\bimpresoras?\b.{0,20}\b3d\b", nombre):
        return None, "no_coincide"
    if re.search(
        r"\b(filamento|pla\b|abs\b|petg|resina|boquilla|nozzle|extrusor|cama\s+caliente|hotend|"
        r"repuesto|correa|motor|sensor|espatula|lapiz\s*3d|pluma\s*3d|scanner\s*3d|escaner\s*3d|"
        r"camara|filmina|fep|secador|curado|lavado|tanque|vat\b|lcd\b|pantalla|cubierta|tapa|placa|"
        r"fuente|laminas?|pegamento|"
        r"mesa|soporte|wifi\s*box|smart\s*box|\bbox\b|para\s+impresoras?|modulo|kit|accesorio)\b",
        nombre,
    ):
        return None, "accesorio_o_consumible"
    texto = texto_completo_producto(p)
    marca = normalizar(p.get("brand", ""))
    if not re.search(
        r"\b(creality|ender|bambu\s*lab|bambulab|anycubic|elegoo|artillery|prusa|flashforge|qidi|sovol|voxelab|hellbot)\b",
        f"{nombre} {marca} {texto}",
    ):
        return None, "sin_marca_reconocida"
    return "impresora_3d", "Impresora 3D de Marca <$250k"


def clasificar_consolas(p):
    nombre = normalizar(p.get("productName", ""))
    if re.search(
        r"\b(joystick|control|mando|dualsense|dualshock|razer|raiju|esports|hori|nacon|logitech|scuf|"
        r"thrustmaster|shifter|volante|pedalera|simulador|racing\s+wheel|palanca|playseat|cockpit|"
        r"inalambric[oa]s?|wireless|auricular(?:es)?|headset|pulse\s+(?:explore|3d|elite)|base|cargador|dock|soporte|funda|carcasa|skin|"
        r"cable|hdmi|fuente|juego|juegos|cd\b|disco|camara|vr2|psvr|portal|"
        r"lector|tapa|cover|bolso|mochila|estuche|cooler|ventilador|reparacion|upgrade|servicio|"
        r"mantenimiento|tecnico|afectada|stick|fight|arcade|ssd|accesorio|kit\s+de)\b",
        nombre,
    ):
        return None, "accesorio_o_servicio_consola"

    if re.search(r"\b(playstation\s*5|play\s*station\s*5|ps5)\b", nombre):
        if "consola" not in nombre and "sony" not in nombre and not re.search(r"\b(slim|digital|standard|estandar|1\s*tb|825\s*gb|2\s*tb)\b", nombre):
            return None, "no_es_consola_ps5"
        return "ps5", "Consola PS5 <$1.5M"

    if re.search(r"\bxbox\s+series\s+x\b", nombre):
        if not re.search(r"\b(consola|512\s*gb|1\s*tb|2\s*tb|standard|digital|all[\s\-]*digital|carbon\s+black|robot\s+white)\b", nombre):
            return None, "no_es_consola_xbox_x"
        return "xbox_series_x", "Consola Xbox Series X <$1.5M"

    if re.search(r"\bxbox\s+series\s+s\b", nombre):
        if not re.search(r"\b(consola|512\s*gb|1\s*tb|2\s*tb|standard|digital|all[\s\-]*digital|carbon\s+black|robot\s+white)\b", nombre):
            return None, "no_es_consola_xbox_s"
        return "xbox_series_s", "Consola Xbox Series S <$850k"

    if re.search(r"\bnintendo\s+switch\s*2\b", nombre):
        return "switch_2", "Nintendo Switch 2 <=$780k"
    if re.search(r"\bswitch\s+oled\b", nombre):
        return "switch_oled", "Nintendo Switch OLED <=$480k"
    if re.search(r"\b(steam\s+deck|rog\s+ally|legion\s+go)\b", nombre):
        return "handheld_pc", "Handheld PC Gamer <=$950k"

    return None, "no_coincide"


def clasificar_sommier(p):
    """Clasifica combos Sommier + Colchón (OBLIGATORIO ambos juntos; usa slug/linkText y evita falso King Koil)."""
    nombre = normalizar(p.get("productName", ""))
    slug = normalizar(p.get("linkText", "")).replace("-", " ")
    blob = f"{nombre} {slug}".strip()
    if not re.search(r"\bsommier\b", nombre) or not re.search(r"\bcolchon(?:es)?\b", nombre):
        return None, "falta_sommier_o_colchon"
    if core.EXCLUIR_SOMMIER_RE.search(blob):
        return None, "accesorio_o_individual"
    med = core.clasificar_medida_colchon(blob)
    if med == "king":
        return "sommier_king", "Combo Sommier + Colchón King <$600k"
    if med == "queen":
        return "sommier_queen", "Combo Sommier + Colchón Queen <$500k"
    if med == "2p":
        return "sommier_2p", "Combo Sommier + Colchón 2 / 2 1/2 plazas <$450k"
    if med == "1pm":
        return "sommier_1pm", "Combo Sommier + Colchón 1 1/2 plaza <$340k"
    if med == "1p":
        return "sommier_1p", "Combo Sommier + Colchón 1 plaza <$250k"
    return None, "medida_no_detectada"


def clasificar_colchon(p):
    """Clasifica colchones solos (sin sommier, sin cubrecolchón, sin inflables ni falso King Koil)."""
    nombre = normalizar(p.get("productName", ""))
    slug = normalizar(p.get("linkText", "")).replace("-", " ")
    blob = f"{nombre} {slug}".strip()
    if not re.search(r"\bcolchon(?:es)?\b", nombre) or re.search(r"\bsommier\b", nombre):
        return None, "no_es_colchon_solo"
    if core.EXCLUIR_COLCHON_RE.search(blob):
        return None, "accesorio_o_no_colchon"
    med = core.clasificar_medida_colchon(blob)
    if med == "king":
        return "colchon_king", "Colchón King <$350k"
    if med == "queen":
        return "colchon_queen", "Colchón Queen <$200k"
    if med == "2p":
        return "colchon_2p", "Colchón 2 / 2 1/2 plazas <$160k"
    if med == "1pm":
        return "colchon_1pm", "Colchón 1 1/2 plaza <$120k"
    if med == "1p":
        return "colchon_1p", "Colchón 1 plaza <$70k"
    return None, "medida_no_detectada"


def clasificar_pendrive(p):
    """Clasifica pendrives USB (64GB < $13k, 128GB < $25k, 256GB < $40k)."""
    nombre = normalizar(p.get("productName", ""))
    if not re.search(r"\b(pendrive|pen\s*drive|memoria\s+usb)\b", nombre):
        return None, "no_coincide"
    if re.search(
        r"\b(funda|estuche|adaptador|cable|hub|lector|micro\s*sd|sdhc|sdxc|tarjeta|disco|ssd|nvme|duplicador)\b",
        nombre,
    ):
        return None, "accesorio_o_no_pendrive"
    if re.search(r"\b256\s*gb\b", nombre):
        return "pendrive_256", "Pendrive 256GB <$40k"
    if re.search(r"\b128\s*gb\b", nombre):
        return "pendrive_128", "Pendrive 128GB <$25k"
    if re.search(r"\b64\s*gb\b", nombre):
        return "pendrive_64", "Pendrive 64GB <$13k"
    return None, "capacidad_no_objetivo"


def clasificar_impresoras(p):
    """Impresoras WiFi a color: sistema continuo < $280k, multifuncion < $200k."""
    nombre = normalizar(p.get("productName", ""))
    texto = texto_completo_producto(p)
    if not re.search(r"\b(impresora|multifuncion|ecotank|smart\s*tank|ink\s*tank)\b", nombre):
        return None, "no_coincide"
    if re.search(
        r"\b(tinta|tintas|botella|botellas|cartucho|cartuchos|toner|cabezal|repuesto|kit|cinta|papel|"
        r"termica|etiquetas?|rotulador|matricial|3d|fotografica|laser|usada|reacondicionada|"
        r"monocromatic[ao]|monocromo|blanco\s+y\s+negro|b\s*/\s*n|mono|mantenimiento|caja\s+de|sublimacion)\b",
        nombre,
    ):
        return None, "accesorio_o_no_color"
    if re.search(r"\b(monocromatic[ao]|blanco\s+y\s+negro)\b", texto):
        return None, "monocromatica"
    if not re.search(r"\b(wi\s*-?\s*fi|wifi|inalambric[ao])\b", texto):
        return None, "sin_wifi"
    if re.search(r"\b(ecotank|sistema\s+continuo|smart\s*tank|ink\s*tank|megatank|g3110|g4110|g5010|g6010|l3250|l3560|l4260|l5590|l6270)\b", nombre):
        return "imp_continuo_wifi", "Impresora Sistema Continuo WiFi Color"
    if re.search(r"\bmultifuncion\b", nombre):
        return "imp_multi_wifi", "Impresora Multifuncion WiFi Color"
    return None, "tipo_no_objetivo"


def clasificar_monitores(p):
    nombre = normalizar(p.get("productName", ""))
    if not re.search(r"\bmonitor\b", nombre):
        return None, "no_coincide"
    if core._es_monitor_accesorio(nombre):
        return None, "accesorio_monitor"

    pulg = core._pulgadas_monitor(nombre)
    if pulg is not None and pulg < 18.0:
        return None, "monitor_portatil_chico"

    texto = texto_completo_producto(p)
    if re.search(r"\b(qd[\-\s]?oled|oled)\b", nombre) and pulg is not None and 26.5 <= pulg <= 32.5:
        return "mon_oled", f'Monitor OLED {pulg:g}" <=$950k'
    if re.search(r"\bultrawide\b", nombre) and pulg is not None and 33.5 <= pulg <= 35.0 and re.search(r"\b(qhd|wqhd|1440p|3440|144\s*hz|165\s*hz|180\s*hz|240\s*hz)\b", f"{nombre} {texto}"):
        return "mon_ultrawide_34", 'Monitor Ultrawide 34" <=$480k'

    if core._es_monitor_4k_real(nombre):
        return "mon_4k", "Monitor 4K <$400k"

    if core._es_monitor_qhd_real(nombre):
        return "mon_qhd", "Monitor QHD/2K <$260k"

    texto = texto_completo_producto(p)
    m_hz = re.search(r"\b(\d{3})\s*hz\b", nombre) or re.search(r"\b(\d{3})\s*hz\b", texto)
    if m_hz:
        hz = int(m_hz.group(1))
        if hz > 310:
            return "mon_320hz", f"Monitor {hz}Hz <$275k"
        if 240 <= hz <= 309:
            return "mon_240hz", f"Monitor {hz}Hz <$205k"
        if 180 <= hz <= 239:
            return "mon_180hz", f"Monitor {hz}Hz <$175k"

    if pulg is not None and 18.0 <= pulg <= 20.5:
        return "mon_19_barato", f'Monitor {pulg:g}" <$55k'
    if pulg is not None and 20.5 < pulg <= 22.5:
        return "mon_22_barato", f'Monitor {pulg:g}" <$70k'
    if pulg is not None and 22.5 < pulg <= 24.5:
        return "mon_24_barato", f'Monitor {pulg:g}" <$85k'

    return None, "monitor_fuera_de_reglas"


def clasificar_bicis(p):
    nombre = normalizar(p.get("productName", ""))
    if not re.search(r"\b(bicicleta|mountain\s*bike|mtb|gravel)\b", nombre):
        return None, "no_coincide"
    texto = texto_completo_producto(p)
    if re.search(r"\b(bmx|freestyle|plegable|php|mbc066)\b", f"{nombre} {texto}"):
        return None, "bmx_o_plegable"
    if re.search(r"\b(ruta|gravel)\b", f"{nombre} {texto}") and re.search(r"\b(700c|700\b|r\s*28|r28|rodado\s*28)\b", texto) and re.search(r"\b(fibra\s+de\s+carbono|cuadro\s+(?:de\s+)?carbono|carbono|carbon\s+frame)\b", texto):
        if not re.search(r"\b(casco|inflador|cubierta|camara|horquilla|rueda|cuadro\s+solo|repuesto|asiento|funda|portabicicleta)\b", nombre):
            return "bici_ruta_carbono", "Bicicleta Ruta/Gravel Carbono <=$1.5M"
    if re.search(
        r"\b(fija|spinning|eliptica|sin\s+pedales|pata\s+pata|camicleta|infantil|ni[ñn]o|ni[ñn]a|"
        r"portabicicleta|porta\s*bicicleta|soporte|casco|inflador|cubierta|camara|cadena|asiento|"
        r"manubrio|horquilla|pedales|guantes|luces|candado|linga|carama[ñn]ola|funda|bmx|freestyle|plegable|paseo|urbana|rodado\s*(?:12|14|16|20|24|26|27[\.,]?5|28)|r\s*(?:12|14|16|20|24|26|27[\.,]?5|28))\b",
        nombre,
    ):
        return None, "accesorio_o_fija"

    if not re.search(r"\b(rodado\s*29|r\s*29|r29|29\s*(?:\"|pulgadas))", texto):
        return None, "no_es_rodado_29"
    if re.search(r"\b(fibra\s+de\s+carbono|cuadro\s+de\s+carbono|cuadro\s+carbono|carbon\s+frame)\b", texto):
        return "bici_carbono", "Bicicleta R29 Cuadro Carbono <=$1.5M"
    return "bici_r29", "Bicicleta Rodado 29 <$200k"

    return None, "otro_rodado_o_material"


def clasificar_lavavajillas_termo(p):
    nombre = normalizar(p.get("productName", ""))
    if re.search(r"\b(repuesto|pastilla|detergente|canasto|filtro|kit|soporte|funda|anodo|resistencia|valvula)\b", nombre):
        return None, "accesorio"
    if re.search(r"\blavavajillas?\b", nombre):
        if re.search(r"\b(secarropas|lavarropas|lavasecarropas|lavaseca|semi\s*automatico|semiautomatico)\b", nombre):
            return None, "no_coincide"
        texto = texto_completo_producto(p)
        m = re.search(r"\b(\d{1,2})\s*(?:cubiertos|servicios|puestos)\b", texto)
        n = int(m.group(1)) if m else None
        if n is not None and n >= 12 or re.search(r"\b(60\s*cm|completo)\b", nombre):
            return "lavavajillas_grande", "Lavavajillas 12-15+ cubiertos <$560k"
        if n is not None and n <= 8 or re.search(r"\b(compacto|mini|sobremesada|mesada)\b", nombre):
            return "lavavajillas_compacto", "Lavavajillas compacto <$310k"
        return None, "cubiertos_no_determinados"
    if re.search(r"\btermotanque\b", nombre) and re.search(r"\b(electric[oa]s?|electrico)\b", nombre):
        if re.search(r"\b(gas|solar|colector)\b", nombre):
            return None, "no_electrico"
        m_l = re.search(r"\b(\d{2,3})\s*(?:l|lt|lts|litros)\b", nombre) or re.search(r"\b(\d{2,3})\s*(?:l|lt|lts|litros)\b", texto_completo_producto(p))
        lit = int(m_l.group(1)) if m_l else 0
        if lit >= 70:
            return "termotanque_elec_70", f"Termotanque eléctrico {lit}L <$290k"
        if 40 <= lit < 70:
            return "termotanque_elec_40", f"Termotanque eléctrico {lit}L <$250k"
        return None, "litros_no_objetivo"
    return None, "no_coincide"


def clasificar_hogar_seg_mov(p):
    nombre = normalizar(p.get("productName", ""))
    if re.search(r"\b(repuesto|funda|soporte|tapa|cargador|manguera|accesorio|kit|boquilla|lanza|vaso|botella|bombilla|cuello|cobertor|ruedas?|casco|rodilleras?|cubierta|camara\s+de\s+aire|apoyabrazos|almohadon|respaldo)\b", nombre):
        return None, "accesorio"
    if re.search(r"\bhidrolavadora\b", nombre) and re.search(r"\b(inalambric[ao]|bateria|litio|bater[ií]a|cordless)\b", nombre):
        return "hidro_inalambrica", "Hidrolavadora inalámbrica <$45k"
    if re.search(r"\bmonopat[ií]n\b", nombre) and re.search(r"\b(electric[oa]|electrico)\b", nombre):
        m = re.search(r"\b(\d{3,4})\s*w\b", texto_completo_producto(p))
        if m and int(m.group(1)) >= 500:
            return "monopatin_500w", "Monopatín eléctrico >=500W <$450k"
        return None, "potencia_baja"
    if re.search(r"\b(camara|c[aá]mara)\b", nombre) and re.search(r"\b(wifi|wi\s*fi|ip)\b", nombre) and re.search(r"\b(tapo|tp[\s-]?link|ezviz|imou|dahua|hikvision|xiaomi|reolink|eufy|ring)\b", nombre):
        if re.search(r"\b(2k|3mp|4mp|5mp|4k|ptz|360|bateria|solar|exterior|c2[0-9]{2}|c3[0-9]{2}|tc[0-9]{2}|h8c|h9c|cs-c6)\b", nombre):
            return "camara_media_top", "Cámara WiFi gama media top <$45k"
        return "camara_entrada_top", "Cámara WiFi entrada top <$35k"
    if re.search(r"\b(termo|botella\s+termica)\b", nombre):
        if re.search(r"\bstanley\b", nombre):
            return "termo_stanley", "Termo Stanley <$85k"
        if "coleman" in nombre and not re.search(r"\b(acero|inox|stainless)\b", nombre):
            return "termo_coleman_bidon", "Termo Coleman Plástico/Bidón <$15k"
        if re.search(r"\b(waterdog|coleman|contigo|hydro\s*flask|yeti|thermos|lumilagro\s+pro|owala)\b", nombre):
            return "termo_pro", "Termo marca top <$40k"
        return None, "marca_no_objetivo"
    if re.search(r"\bsilla\b", nombre) and re.search(r"\b(ergonomic[ao]|oficina)\b", nombre) and not re.search(r"\b(gamer|gaming|infantil|comedor|plegable|banqueta|auxiliar|visita)\b", nombre):
        return "silla_oficina_erg", "Silla PC oficina ergonómica <$50k"
    return None, "no_coincide"


def mejor_oferta(p):
    """Devuelve el seller local más barato con stock (ignora Envío Internacional), con cuotas y 1 pago."""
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
                    cuotas_csi = core.extraer_cuotas_sin_interes(of) if hasattr(core, "extraer_cuotas_sin_interes") else 0
                    p_1pago, pct_1pago = (
                        core.extraer_precio_un_pago(of, precio, p)
                        if hasattr(core, "extraer_precio_un_pago")
                        else (None, 0)
                    )
                    mejor = {
                        "precio": precio,
                        "lista": of.get("ListPrice") or precio,
                        "sku": it.get("itemId"),
                        "seller": s.get("sellerId"),
                        "vende": vende,
                        "cuotas_csi": cuotas_csi,
                        "precio_1pago": p_1pago,
                        "pct_1pago": pct_1pago,
                    }
    return mejor


def traer_busquedas(tienda, busquedas):
    base = tienda["url"].rstrip("/")
    productos, estado = [], []
    vistos_ids = set()

    with requests.Session() as s:
        for termino, tope in busquedas:
            termino_enc = urllib.parse.quote(termino, safe="")
            for desde in range(0, tope, 50):
                url = f"{base}/api/catalog_system/pub/products/search?ft={termino_enc}&_from={desde}&_to={desde + 49}"
                try:
                    r = s.get(url, headers=HEADERS, timeout=10)
                    data = r.json() if r.status_code in (200, 206) else None
                except (requests.RequestException, ValueError) as e:
                    estado.append(f"{termino}:{type(e).__name__}")
                    break
                if not isinstance(data, list):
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


def resumir_motivos_corto(motivos, estado):
    env = motivos.get("ENVIADA", 0) + motivos.get("SIMULADA", 0)
    fuera_p = sum(v for k, v in motivos.items() if k.startswith("fuera_precio"))
    s_stock = motivos.get("sin_stock", 0)
    ya = motivos.get("ya_avisada", 0)
    desc = sum(
        v for k, v in motivos.items()
        if k not in ("ENVIADA", "SIMULADA", "sin_stock", "ya_avisada") and not k.startswith("fuera_precio")
    )
    partes = [f"env {env}", f"fuera_p {fuera_p}", f"s/stock {s_stock}", f"desc {desc}"]
    if ya:
        partes.append(f"ya {ya}")
    if estado:
        partes.append(f"err {','.join(estado)}")
    return " | ".join(partes)


def escanear_categoria_directa(tiendas, vistos, titulo, emoji, busquedas, clasificador, reglas, prefijo_clave, dry_run=False, flexible_oferton=False):
    print(f"\n{emoji} === BARRIDO {titulo} ===", flush=True)
    total = 0
    stats_por_tienda = {}
    todos_candidatos = []
    casi_tope_electro = []

    with ThreadPoolExecutor(max_workers=8) as ex, requests.Session() as sesion:
        for fut in as_completed([ex.submit(traer_busquedas, t, busquedas) for t in tiendas]):
            tienda, productos, estado = fut.result()
            motivos = Counter()
            stats_por_tienda[tienda["nombre"]] = {
                "n_prods": len(productos),
                "estado": estado,
                "motivos": motivos,
            }

            for p in productos:
                if "internacional" in normalizar(p.get("productName", "")) or solo_envio_internacional(p):
                    motivos["compra_internacional"] += 1
                    continue
                cat, detalle = clasificador(p)
                if not cat:
                    motivos[detalle] += 1
                    continue
                regla = reglas[cat]
                o = mejor_oferta(p)
                if not o:
                    motivos["sin_stock"] += 1
                    continue
                if re.search(r"\b(glic|tiendamia|nocnoc|internacional|international|importado\s+directo)\b", normalizar(o.get("vende") or "")):
                    motivos["seller_internacional"] += 1
                    continue

                desc_lista = round((1 - o["precio"] / o["lista"]) * 100) if o["lista"] > o["precio"] else 0
                permitir_flex = flexible_oferton and cat not in ("celu_camon_30s_pro", "celu_tcl_605", "celu_edge50_fusion")
                tope_max = regla["max"] * MULT_TOLERANCIA_OFERTON if (permitir_flex and desc_lista >= DESC_OFERTON_FLEXIBLE) else regla["max"]
                if not (regla["min"] <= o["precio"] <= tope_max):
                    motivos[f"fuera_precio_{cat}"] += 1
                    if tope_max < o["precio"] <= tope_max * 1.05:
                        pct_arriba = (o["precio"] / tope_max - 1) * 100
                        casi_tope_electro.append((
                            pct_arriba, cat, tienda["nombre"],
                            (p.get("productName") or "")[:52], o["precio"], tope_max,
                        ))
                    continue

                clave = f"{prefijo_clave}::{p.get('link')}"
                previo = vistos.get(clave)
                if isinstance(previo, dict) and o["precio"] > previo.get("precio", 0) * 0.97:
                    motivos["ya_avisada"] += 1
                    continue

                todos_candidatos.append({
                    "tienda": tienda,
                    "prod": p,
                    "cat": cat,
                    "detalle": detalle,
                    "regla": regla,
                    "oferta": o,
                    "clave": clave,
                    "tope_max": tope_max,
                })

        # Evaluar globalmente del más barato al más caro:
        # máx 1 por modelo dentro de la misma tienda y máx 3 por modelo entre todas las tiendas.
        modelos_enviados_tienda = Counter()
        todos_candidatos.sort(
            key=lambda x: (
                x["oferta"]["precio"],
                -(round((1 - x["oferta"]["precio"] / x["oferta"]["lista"]) * 100) if x["oferta"]["lista"] > x["oferta"]["precio"] else 0),
            )
        )
        for item in todos_candidatos:
            tienda = item["tienda"]
            motivos = stats_por_tienda[tienda["nombre"]]["motivos"]
            p = item["prod"]
            o = item["oferta"]
            regla = item["regla"]
            link = p.get("link", "")
            if link and o.get("sku") and "skuId=" not in link:
                link = f"{link}?skuId={o['sku']}"
            nombre_p = p.get("productName", "")

            modelo_key = clave_modelo_dedup(nombre_p)
            k_tienda_mod = (normalizar(tienda["url"]), modelo_key)
            if modelos_enviados_tienda[k_tienda_mod] >= 1:
                continue
            if _conteo_modelo_corrida[modelo_key] >= MAX_ALERTAS_MISMO_MODELO_GLOBAL:
                motivos["tope_3_modelo_global"] += 1
                continue

            if hasattr(core, "verificar_precio_y_stock_real"):
                real = core.verificar_precio_y_stock_real(sesion, tienda["url"], o["sku"], o["seller"])
                if not isinstance(real, (int, float)) or not (regla["min"] <= real <= item["tope_max"]):
                    motivos["checkout_no_confirma"] += 1
                    continue
                o["precio"] = real

            modelos_enviados_tienda[k_tienda_mod] += 1
            _conteo_modelo_corrida[modelo_key] += 1
            _modelos_enviados_corrida.add((modelo_key, int(o["precio"])))
            prev_mp = _mejor_precio_modelo_tienda.get(k_tienda_mod)
            if prev_mp is None or int(o["precio"]) < prev_mp:
                _mejor_precio_modelo_tienda[k_tienda_mod] = int(o["precio"])

            desc = round((1 - o["precio"] / o["lista"]) * 100) if o["lista"] > o["precio"] else 0
            extra = f" (lista {pesos(o['lista'])}, -{desc}%)" if desc else ""
            vende = f"\n🏪 Vende: {html.escape(o['vende'])}" if str(o["seller"]) != "1" else ""
            motivo_cumple = f"{item['detalle']} · tope {pesos(regla['max'])}"
            foto_url = extraer_imagen_vtex(p)

            linea_1pago = (
                f"\n💵 En 1 pago: <b>{pesos(o['precio_1pago'])}</b> (-{o['pct_1pago']}% extra)"
                if o.get("precio_1pago") and o.get("pct_1pago", 0) >= 3
                else ""
            )
            linea_cuotas = (
                f"\n💳 Hasta {o['cuotas_csi']} cuotas s/interés (según banco/tarjeta)"
                if o.get("cuotas_csi", 0) >= 3
                else ""
            )

            if dry_run:
                print(
                    f"   🧪 [DRY-RUN] [{regla['label']}] {tienda['nombre']} | "
                    f"{motivo_cumple} | {pesos(o['precio'])}{extra} | {nombre_p[:55]}",
                    flush=True,
                )
                motivos["SIMULADA"] += 1
                total += 1
                continue

            mensaje = (
                f"{emoji} <b>{html.escape(regla['label'])} ({html.escape(tienda['nombre'])})</b>\n"
                f"{html.escape(nombre_p)}\n"
                f"✅ <i>Cumple: {html.escape(motivo_cumple)}</i>\n"
                f"💰 <b>{pesos(o['precio'])}</b>{extra}"
                f"{linea_1pago}"
                f"{linea_cuotas}"
                f"{vende}\n"
                f"🔗 {html.escape(link)}"
            )

            try:
                enviar_alerta_telegram(mensaje, foto_url=foto_url)
                print(
                    f"   {emoji} ENVIADA [{regla['label']}] ({tienda['nombre']}): "
                    f"{nombre_p[:50]} | {item['detalle']} | {pesos(o['precio'])}{extra}",
                    flush=True,
                )
            except Exception as e:
                motivos["error_telegram"] += 1
                print(f"   ⚠️ Telegram: {e}", flush=True)
                continue

            registrar_en_base_datos({
                "fecha": datetime.now().isoformat(timespec="seconds"),
                "tienda": tienda["nombre"],
                "categoria": titulo,
                "subcategoria": regla["label"],
                "nombre": nombre_p,
                "sku": o["sku"],
                "seller": o["vende"],
                "precio": o["precio"],
                "lista": o["lista"],
                "descuento_pct": desc,
                "link": link,
            })

            vistos[item["clave"]] = {"exp": time.time() + TTL_DIRECTO, "precio": o["precio"]}
            motivos["ENVIADA"] += 1
            total += 1

        for nombre_t, st in stats_por_tienda.items():
            print(f"   · {nombre_t}: {st['n_prods']} prods | {resumir_motivos_corto(st['motivos'], st['estado'])}", flush=True)
    if casi_tope_electro:
        casi_tope_electro.sort(key=lambda x: x[0])
        vistos_ct = set()
        mostrados = 0
        for pct_a, cat_a, nom_t, tit_a, p_a, tope_a in casi_tope_electro:
            k_ct = (nom_t, tit_a)
            if k_ct in vistos_ct:
                continue
            vistos_ct.add(k_ct)
            print(f"   👀 CASI-TOPE ELECTRO (+{pct_a:.1f}%): [{cat_a}] {tit_a} a {pesos(p_a)} vs tope {pesos(tope_a)} ({nom_t})", flush=True)
            mostrados += 1
            if mostrados >= 15:
                break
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
    global _vistos_directos_ref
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
    _vistos_directos_ref = vistos
    historial = core.limpiar_historial_viejo(core.cargar_json(core.ARCHIVO_HISTORIAL, {}))
    turnos = core.cargar_json(core.ARCHIVO_TURNOS, {})

    inicio = time.time()
    core._deadline = inicio + core.MINUTOS_MAXIMOS * 60
    core._fallos_dominio.clear()
    core._enviados_titulo_precio.clear()
    _modelos_enviados_corrida.clear()
    _conteo_modelo_corrida.clear()
    _mejor_precio_modelo_tienda.clear()

    alertas = 0
    alertas += escanear_categoria_directa(
        activas, vistos, "FRIO", "🧊",
        (("heladera", 300), ("freezer", 150), ("frigobar", 100), ("cava", 100)),
        clasificar_frio, PRECIOS_FRIO, "frio_directo", dry_run=args.dry_run, flexible_oferton=False,
    )
    alertas += escanear_categoria_directa(
        activas, vistos, "LAVARROPAS", "🧺",
        (("lavarropas", 200),),
        clasificar_lavarropas, PRECIOS_LAVARROPAS, "lav_directo", dry_run=args.dry_run, flexible_oferton=False,
    )
    alertas += escanear_categoria_directa(
        activas, vistos, "LAVASECARROPAS", "🧺",
        (("lavasecarropas", 120), ("lavaseca", 100)),
        clasificar_lavaseca, PRECIOS_LAVASECA, "ls_directo", dry_run=args.dry_run, flexible_oferton=False,
    )
    alertas += escanear_categoria_directa(
        activas, vistos, "TV (QLED / MINI LED / LED 4K)", "📺",
        (("televisor", 200), ("qled", 100), ("smart", 150)),
        clasificar_tv, PRECIOS_TV, "tv_directo", dry_run=args.dry_run, flexible_oferton=False,
    )
    alertas += escanear_categoria_directa(
        activas, vistos, "NOTEBOOKS", "💻",
        (("notebook", 200),),
        clasificar_notebook, PRECIOS_NOTEBOOKS, "nb_directo", dry_run=args.dry_run, flexible_oferton=True,
    )
    alertas += escanear_categoria_directa(
        activas, vistos, "PEQUEÑOS ELECTRO (AIR FRYER / MW / CAFETERA)", "🍳",
        (
            ("airfryer", 120), ("freidora", 120), ("microondas", 150),
            ("cafetera nespresso", 100), ("cafetera dolce gusto", 100),
        ),
        clasificar_pequenos, PRECIOS_PEQUENOS, "peq_directo", dry_run=args.dry_run, flexible_oferton=True,
    )
    alertas += escanear_categoria_directa(
        activas, vistos, "CELULARES / TABLETS", "📱",
        (
            ("celular", 200), ("smartphone", 150),
            ("galaxy s24", 100), ("galaxy s25", 100),
            ("galaxy a55", 100), ("galaxy a56", 100),
            ("iphone 15", 100), ("iphone 16", 100),
            ("motorola edge", 100), ("tecno", 100), ("tablet", 150),
        ),
        clasificar_moviles, PRECIOS_MOVILES, "mov_directo", dry_run=args.dry_run, flexible_oferton=True,
    )
    alertas += escanear_categoria_directa(
        activas, vistos, "AIRES INVERTER (ESCALONADOS)", "❄️",
        (("aire acondicionado inverter", 200), ("split inverter", 150)),
        clasificar_aires, PRECIOS_AIRES, "aire_directo", dry_run=args.dry_run, flexible_oferton=False,
    )
    alertas += escanear_categoria_directa(
        activas, vistos, "CLIMA CHICO (CALOVENTOR 2000W)", "🔥",
        (("caloventor", 120),),
        clasificar_clima_chico, PRECIOS_CLIMA_CHICO, "clima_directo", dry_run=args.dry_run, flexible_oferton=False,
    )
    alertas += escanear_categoria_directa(
        activas, vistos, "IMPRESORAS 3D", "🖨️",
        (("impresora 3d", 100),),
        clasificar_impresoras_3d, PRECIOS_IMPRESORAS_3D, "imp3d_directo", dry_run=args.dry_run, flexible_oferton=False,
    )
    alertas += escanear_categoria_directa(
        activas, vistos, "IMPRESORAS WIFI COLOR", "🖨️",
        (("impresora ecotank", 100), ("impresora sistema continuo", 100), ("impresora multifuncion wifi", 120)),
        clasificar_impresoras, PRECIOS_IMPRESORAS, "imp_directo", dry_run=args.dry_run, flexible_oferton=False,
    )
    alertas += escanear_categoria_directa(
        activas, vistos, "CONSOLAS (PS5 / XBOX SERIES)", "🎮",
        (("playstation 5", 100), ("ps5", 100), ("xbox series", 100)),
        clasificar_consolas, PRECIOS_CONSOLAS, "consola_directo", dry_run=args.dry_run, flexible_oferton=False,
    )
    alertas += escanear_categoria_directa(
        activas, vistos, "MONITORES (>310Hz / 240-309Hz / 4K / QHD / 24\" <$85k / <=22\" <$70k)", "🖥️",
        (("monitor 320hz", 100), ("monitor 240hz", 100), ("monitor 300hz", 100), ("monitor 4k", 100), ("monitor qhd", 100), ("monitor 24", 100), ("monitor 22", 100)),
        clasificar_monitores, PRECIOS_MONITORES, "mon_directo", dry_run=args.dry_run, flexible_oferton=False,
    )
    alertas += escanear_categoria_directa(
        activas, vistos, "BICICLETAS (R29 / CARBONO)", "🚲",
        (("bicicleta rodado 29", 150), ("bicicleta carbono", 100), ("mountain bike", 100)),
        clasificar_bicis, PRECIOS_BICIS, "bici_directo", dry_run=args.dry_run, flexible_oferton=False,
    )
    alertas += escanear_categoria_directa(
        activas, vistos, "SOMMIER + COLCHÓN (AMBOS)", "🛏️",
        (("sommier y colchon", 150), ("sommier colchon", 150), ("conjunto sommier", 150)),
        clasificar_sommier, PRECIOS_SOMMIER, "sommier_directo", dry_run=args.dry_run, flexible_oferton=False,
    )
    alertas += escanear_categoria_directa(
        activas, vistos, "COLCHONES SOLOS", "🛏️",
        (("colchon", 200), ("colchon 1 plaza", 100), ("colchon 2 plazas", 100), ("colchon queen", 100), ("colchon king", 100)),
        clasificar_colchon, PRECIOS_COLCHON, "colchon_directo", dry_run=args.dry_run, flexible_oferton=False,
    )
    alertas += escanear_categoria_directa(
        activas, vistos, "LAVAVAJILLAS / TERMOTANQUE", "🍽️",
        (("lavavajillas", 150), ("termotanque electrico", 100)),
        clasificar_lavavajillas_termo, PRECIOS_LAVAVAJILLAS_TERMO, "lvv_directo", dry_run=args.dry_run, flexible_oferton=False,
    )
    alertas += escanear_categoria_directa(
        activas, vistos, "HOGAR / SEGURIDAD / MOVILIDAD", "🏠",
        (("hidrolavadora inalambrica", 100), ("monopatin electrico", 100), ("camara wifi", 100), ("termo stanley", 100), ("termo acero", 100), ("silla oficina ergonomica", 100)),
        clasificar_hogar_seg_mov, PRECIOS_HOGAR_SEG_MOV, "hsm_directo", dry_run=args.dry_run, flexible_oferton=False,
    )
    alertas += escanear_categoria_directa(
        activas, vistos, "PENDRIVES USB (64/128/256GB)", "💾",
        (("pendrive 64gb", 100), ("pendrive 128gb", 100), ("pendrive 256gb", 100)),
        clasificar_pendrive, PRECIOS_PENDRIVES, "pendrive_directo", dry_run=args.dry_run, flexible_oferton=False,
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

    core.imprimir_casi_topes_vtex()
    sin_alertas = sorted(n for n, c, r in resultados if c == 0 and r > 0)
    sin_lectura = sorted(n for n, c, r in resultados if r == 0)
    if sin_alertas:
        print(f"\n📋 Sin alertas: {', '.join(sin_alertas)}", flush=True)
    if sin_lectura:
        print(f"🚫 0 productos revisados (403, error o sin tiempo): {', '.join(sin_lectura)}", flush=True)
    print(f"\n✅ Electro finalizado en {round(time.time() - inicio)}s. Alertas: {alertas}", flush=True)


if __name__ == "__main__":
    main()
