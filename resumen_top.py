import argparse
import glob
import html
import json
import os
import re
import time

import requests
from dotenv import load_dotenv

# ==============================================================================
# RESUMEN AUTOMÁTICO: TOP 3 POR RUBRO (SIN BASURA NI REPETIDOS)
# ------------------------------------------------------------------------------
# Lee todos los recientes_*.jsonl generados por los 4 workflows por rubro,
# descarta ruido/bajo valor/rubros cruzados, puntúa por impacto precio/calidad
# (anclas + target + bug real + % OFF + marca top) y diversifica por tipo de
# producto para mandar 1 solo mensaje ultra escaneable a Telegram.
# ==============================================================================
MARCAS_TOP_RE = re.compile(
    r"\b(nike|adidas|puma|new\s+balance|asics|salomon|vans|under\s+armour|"
    r"samsung|lg|sony|apple|iphone|xiaomi|motorola|lenovo|hp|asus|dell|acer|"
    r"philips|whirlpool|electrolux|bosch|bgh|surrey|drean|jbl|logitech|razer|"
    r"ps5|playstation|xbox|nintendo|rtx|ryzen|intel|corsair|kingston|"
    r"nvidia|geforce|radeon|amd|gigabyte|msi|asrock|ktc|arkham|fantech|atk|glorious|"
    r"banpresto|funko|bandai|mcfarlane|blokees|iron\s+studios|minico|"
    r"bullpadel|babolat|head|nox|siux|wilson|yonex|"
    r"versace|dior|chanel|rabanne|carolina\s+herrera|calvin\s+klein|givenchy|"
    r"armani|lanc[oô]me|jean\s+paul\s+gaultier|hugo\s+boss|"
    r"reebok|converse|fila|mizuno|montagne|the\s+north\s+face)\b",
    re.IGNORECASE,
)

MARCAS_ZAPA_TIER1_RE = re.compile(
    r"\b(nike|adidas|asics|new\s+balance|under\s+armour|salomon|vans|puma)\b",
    re.IGNORECASE,
)
MARCAS_ZAPA_TIER2_RE = re.compile(
    r"\b(reebok|converse|skechers|fila|mizuno|saucony|topper|dc\s+shoes|"
    r"olympikus|diadora|umbro|lotto)\b",
    re.IGNORECASE,
)
MARCAS_PERFUME_TOP_RE = re.compile(
    r"\b(versace|dior|chanel|rabanne|carolina\s+herrera|calvin\s+klein|ck\s+one|"
    r"givenchy|armani|lanc[oô]me|jean\s+paul\s+gaultier|hugo\s+boss|"
    r"boss\s+the\s+scent|moschino|ysl|yves\s+saint\s+laurent|tom\s+ford|"
    r"bulgari|bvlgari|kenzo|issey\s+miyake|dolce)\b",
    re.IGNORECASE,
)
MARCAS_OUTDOOR_TOP_RE = re.compile(
    r"\b(montagne|the\s+north\s+face|columbia|salomon)\b",
    re.IGNORECASE,
)
MARCAS_PADEL_TENIS_TOP_RE = re.compile(
    r"\b(bullpadel|babolat|head|adidas|nox|siux|wilson|dunlop|yonex|tecnifibre|prince)\b",
    re.IGNORECASE,
)
TIENDAS_MODA_INFLADA = {
    "tascani", "47 street", "equus", "legacy", "portsaid",
    "ayres", "cuesta blanca", "desiderata", "mimo",
}

RUBRO_LABELS = {
    "electro": "⚡ Electro y Tecnología",
    "hardware": "🖥️ Hardware y PC",
    "deportes": "👟 Deportes, Calzado y Moda",
    "varios": "🧸 Varios y Coleccionables",
}
RUBRO_ORDEN = ("electro", "hardware", "deportes", "varios")

EXCLUIR_TOP_GLOBAL_RE = re.compile(
    r"\b(outlet|usado|usada|reacondicionado|refurbished|exhibici[oó]n|"
    r"exhibicion|caja\s+abierta|vencimiento)\b",
    re.IGNORECASE,
)
EXCLUIR_TOP_ELECTRO_RE = re.compile(
    r"\b(zapatillas?|bot[ií]n(?:es)?|sandalias?|ojotas?|cable|cargador|funda|"
    r"vidrio|templado|exprimidor|pava\s+silbadora|secador\s+de\s+pelo|"
    r"tostadora|mousepad|repuesto|silla\s+plegable|set\s+de\s+herramientas)\b",
    re.IGNORECASE,
)
EXCLUIR_TOP_HARDWARE_RE = re.compile(
    r"\b(cable|adaptador|pad|mousepad|pasta\s+t[eé]rmica|soporte)\b",
    re.IGNORECASE,
)
EXCLUIR_TOP_DEPORTES_RE = re.compile(
    r"\b(ojotas?|medias?|soquetes?|gorras?|cordones?|botinetas?|melissa|"
    r"lipstick|labial|highlighter|iluminador|eye\s+palette|foundation|"
    r"base\s+de\s+maquillaje|maquillaje|lip\s+trio|set\s+set)\b",
    re.IGNORECASE,
)
NOTEBOOK_CPU_VIEJA_RE = re.compile(
    r"\b(ryzen\s*5\s*3500u|ryzen\s*3\s*3250u|celeron|pentium|athlon)\b",
    re.IGNORECASE,
)

ANCLA_ELECTRO_RE = re.compile(
    r"\b(heladera|freezer|lavasecarropas|lavaseca|lavarropas|aire\s+acondicionado|"
    r"split|smart\s*tv|tv\s*4k|qled|oled|miniled|televisor|notebook|laptop|"
    r"celular|smartphone|iphone|galaxy|motorola|monitor|ps5|playstation\s*5|"
    r"xbox\s+series|tablet|ipad|bicicleta|paleta\s+.*padel|raqueta\s+.*tenis)\b",
    re.IGNORECASE,
)
ANCLA_HARDWARE_RE = re.compile(
    r"\b(rtx|rx\s*\d{4}|placa\s+de\s+video|ryzen|intel|procesador|monitor|"
    r"nvme|ssd|mother|motherboard|ddr4|ddr5|ram|teclado|mouse|fuente|"
    r"gabinete|auricular(?:es)?|micr[oó]fono)\b",
    re.IGNORECASE,
)


def pesos(val):
    return f"${round(val):,.0f}".replace(",", ".")


def _es_solo_talle_chico_texto(titulo):
    """True si el título menciona únicamente talles 34/34.5/35 o solo XXS/XS."""
    m = re.search(r"\((?:talles?|t\.?)\s*([^)]+)\)", str(titulo or ""), re.IGNORECASE)
    if not m:
        return False
    raw = m.group(1)
    nums = [float(x.replace(",", ".")) for x in re.findall(r"\b(\d{2}(?:[.,]5)?)\b", raw)]
    nums = [n for n in nums if 20 <= n <= 49]
    if nums:
        return max(nums) <= 35.5
    letras = [w.upper() for w in re.findall(r"\b(XXS|XS|S|M|L|XL|XXL|XXXL)\b", raw, re.IGNORECASE)]
    if letras:
        return all(t in ("XXS", "XS") for t in letras)
    return False


def _contar_talles_adulto(titulo):
    """Cuenta cuántos talles numéricos de adulto (>= 36) aparecen en el título."""
    m = re.search(r"\((?:talles?|t\.?)\s*([^)]+)\)", str(titulo or ""), re.IGNORECASE)
    if not m:
        return 0
    nums = [float(x.replace(",", ".")) for x in re.findall(r"\b(\d{2}(?:[.,]5)?)\b", m.group(1))]
    adultos = {n for n in nums if 36 <= n <= 49}
    return len(adultos)


def _es_elegible_top(it):
    rubro = str(it.get("rubro") or "").lower()
    tit = str(it.get("titulo") or "")
    precio = int(it.get("precio") or 0)

    if EXCLUIR_TOP_GLOBAL_RE.search(tit):
        return False

    if rubro == "electro":
        if precio < 40_000:
            return False
        if EXCLUIR_TOP_ELECTRO_RE.search(tit):
            return False
        if re.search(r"\b(notebook|laptop)\b", tit, re.IGNORECASE) and NOTEBOOK_CPU_VIEJA_RE.search(tit) and precio > 450_000:
            return False
    elif rubro == "hardware":
        if precio < 25_000:
            return False
        if EXCLUIR_TOP_HARDWARE_RE.search(tit):
            return False
    elif rubro == "deportes":
        if precio < 15_000:
            return False
        if EXCLUIR_TOP_DEPORTES_RE.search(tit):
            return False
    elif rubro == "varios":
        if precio < 6_000:
            return False
    return True


def _subcategoria_top(titulo, rubro):
    t = str(titulo or "").lower()
    r = str(rubro or "").lower()

    if r == "hardware":
        reglas = (
            ("mouse", r"\bmouse\b"),
            ("teclado", r"\bteclado\b"),
            ("monitor", r"\bmonitor\b"),
            ("gpu", r"\b(?:rtx|rx\s*\d{4}|placa\s+de\s+video|geforce|radeon)\b"),
            ("cpu", r"\b(?:ryzen|core\s*i\d|ultra\s*\d|procesador)\b"),
            ("mother", r"\b(?:mother|motherboard|b550|b650|b760|b860|h810|x670|x870|z790)\b"),
            ("ram", r"\b(?:ddr4|ddr5|sodimm|so-dimm|\bram\b)\b"),
            ("ssd", r"\b(?:nvme|ssd|m\.2)\b"),
            ("gabinete", r"\bgabinete\b"),
            ("fuente", r"\bfuente\b"),
            ("audio", r"\b(?:auricular|headset|micr[oó]fono|parlante)\b"),
            ("cooling", r"\b(?:watercool|cooler|refrigeraci[oó]n)\b"),
            ("router", r"\b(?:router|wifi|ax1500|ax1800|ax3000)\b"),
        )
        for cat, pat in reglas:
            if re.search(pat, t):
                return cat
        return "otro"

    if r == "electro":
        reglas = (
            ("heladera", r"\b(?:heladera|freezer|frigobar)\b"),
            ("lavado", r"\b(?:lavasecarropas|lavaseca|lavarropas)\b"),
            ("aire", r"\b(?:aire\s+acondicionado|split|caloventor)\b"),
            ("tv", r"\b(?:smart\s*tv|televisor|\btv\b|qled|oled|miniled)\b"),
            ("notebook", r"\b(?:notebook|laptop|macbook)\b"),
            ("celular", r"\b(?:celular|smartphone|iphone|galaxy\s*[sa]\d+|moto\s*[ge]\d+|edge\s*\d+|camon\s*\d+|oppo\s*[a-z]?\d+)\b"),
            ("monitor", r"\bmonitor\b"),
            ("tablet", r"\b(?:tablet|ipad)\b"),
            ("consola", r"(?<!\bjuego\s)\b(?:ps5|playstation\s*5|xbox\s+series|nintendo\s+switch)\b"),
            ("bici", r"\b(?:bicicleta|mountain\s*bike|mtb)\b"),
            ("audio", r"\b(?:auricular|buds|parlante|soundbar|barra\s+de\s+sonido|jbl)\b"),
            ("pequeno", r"\b(?:air\s*fryer|freidora|microondas|cafetera|pava|licuadora|aspiradora)\b"),
        )
        for cat, pat in reglas:
            if cat == "consola" and re.search(r"\b(?:juego|game|joystick|control|dualsense|auricular|funda|soporte)\b", t):
                continue
            if re.search(pat, t):
                return cat
        return "otro"

    if r == "deportes":
        if re.search(r"\b(?:edp|edt|parfum|eau\s+de)\b", t):
            return "perfume"
        if re.search(r"\b(?:paleta|padel|p[aá]del)\b", t):
            return "padel"
        if re.search(r"\braqueta\b", t):
            return "tenis"
        # Agrupar por modelo base para no repetir 2 variantes de la misma zapatilla (ej. Puma Carina)
        t_clean = re.sub(r"\([^)]*\)", "", t)
        t_clean = re.sub(
            r"\b(?:zapatillas?|running|urbanas?|urbano|mujer|hombre|unisex|training|deportivas?|"
            r"negro|negra|blanco|blanca|rosa|gris|azul|rojo|roja|beige|verde|adp|street|pearl|"
            r"\d+\.\d+)\b",
            " ",
            t_clean,
        )
        tokens = [w for w in re.findall(r"[a-z0-9]+", t_clean) if len(w) >= 2]
        if len(tokens) >= 2:
            return f"calz:{tokens[0]}_{tokens[1]}"
        if tokens:
            return f"calz:{tokens[0]}"
        return "otro"

    if r == "varios":
        for cat, pat in (
            ("funko", r"\bfunko\b"),
            ("banpresto", r"\bbanpresto\b"),
            ("mcfarlane", r"\bmcfarlane\b"),
            ("blokees", r"\bblokees\b"),
            ("minico", r"\b(?:minico|iron\s+studios)\b"),
        ):
            if re.search(pat, t):
                return cat
        return "otro"

    return "otro"


def _techo_monitor(t):
    m_hz = re.search(r"\b(\d{3})\s*hz\b", t)
    if m_hz:
        hz = int(m_hz.group(1))
        if hz > 310:
            return 350_000
        if 240 <= hz <= 309:
            return 200_000
        if 180 <= hz <= 239:
            return 175_000
    if re.search(r"\b(4k|uhd|ultra\s*hd|3840\s*x\s*2160|2160p)\b", t):
        return 400_000
    if re.search(r"\b(qhd|wqhd|2k|1440p?|2560\s*x\s*1440|3440\s*x\s*1440)\b", t):
        return 300_000
    if re.search(r"\b(2[0-4]|1[5-9])\s*(?:\"|\'\'|pulg|in\b)", t):
        return 80_000
    return 0


def _bonus_margen_target(titulo, precio, rubro):
    """Puntaje según cuánto por debajo del techo canónico quedó el precio ([-25, 45])."""
    if precio <= 0:
        return 0
    t = str(titulo or "").lower()
    r = str(rubro or "").lower()
    techo = 0

    if r == "electro":
        if "monitor" in t:
            techo = _techo_monitor(t)
        elif "frigobar" in t:
            techo = 200_000
        elif "heladera" in t or "freezer" in t:
            m_l = re.search(r"\b(\d{3})\s*(?:l|lt|lts|litros)\b", t)
            litros = int(m_l.group(1)) if m_l else 0
            es_nfi = ("inverter" in t) and bool(re.search(r"\b(no\s*frost|n/f)\b", t))
            if litros >= 300 and es_nfi:
                techo = 1_000_000 if re.search(r"\b(samsung|lg|whirlpool|electrolux|bosch)\b", t) else 900_000
            elif litros >= 200:
                techo = 500_000
        elif "lavasecarropas" in t or "lavaseca" in t:
            techo = 900_000
        elif "lavarropas" in t:
            techo = 500_000
        elif ("aire acondicionado" in t or "split" in t) and "inverter" in t:
            m_fg = re.search(r"\b(\d{4,5})\s*(?:fg|frig|f)\b", t)
            fg = int(m_fg.group(1)) if m_fg else 0
            if fg >= 4000:
                techo = 900_000
            elif fg >= 3000:
                techo = 700_000
            else:
                techo = 600_000
        elif re.search(r"\b(smart\s*tv|televisor|\btv\b)\b", t) and re.search(r"\b(4k|uhd|qled|oled|miniled)\b", t):
            m_p = re.search(r"\b(50|55|58|60|65|70|75|85)\s*(?:\"|\'\'|pulg|\b)", t)
            pulg = int(m_p.group(1)) if m_p else 0
            if pulg >= 65:
                techo = 1_100_000
            elif pulg >= 55:
                techo = 650_000
            elif pulg >= 50:
                techo = 550_000
        elif re.search(r"\b(celular|smartphone|iphone|galaxy\s*[sa]\d+|moto\s*[ge]\d+|edge\s*\d+|camon\s*\d+|oppo\s*[a-z]?\d+)\b", t):
            if re.search(r"\b(iphone\s*(?:14|15|16|17)|galaxy\s*s2[3-6]|galaxy\s*z\s*(?:flip|fold)|edge\s*50\s*ultra|razr\s*(?:50|60))\b", t) and not re.search(r"\bfe\b", t):
                techo = 1_150_000
            elif re.search(r"\b(galaxy\s*a5[56]|galaxy\s*s2[3-5]\s*fe|edge\s*(?:50|60)\s*(?:pro|fusion|neo)|poco\s*(?:x6\s*pro|x7\s*pro|f6|f7)|redmi\s*note\s*(?:13|14)\s*pro)\b", t):
                techo = 680_000
            elif re.search(r"\b(4\s*[+/]\s*256|256\s*[+/]\s*4|4\s*gb\s+ram)\b", t):
                techo = 230_000
            elif "camon 30s pro" in t or (re.search(r"\b(120|144)\s*hz\b", t) and "256" in t):
                techo = 420_000
            elif "256" in t and "8" in t:
                techo = 380_000
        elif re.search(r"\b(notebook|laptop)\b", t):
            if re.search(r"\b(i7|ryzen\s*7|ultra\s*7)\b", t):
                techo = 1_200_000
            elif re.search(r"\b(i5|ryzen\s*5|ultra\s*5)\b", t):
                techo = 900_000
            elif re.search(r"\b(i3|ryzen\s*3)\b", t):
                techo = 650_000
            else:
                techo = 300_000
        elif not re.search(r"\b(?:juego|game|joystick|control|dualsense|auricular|funda|soporte)\b", t) and re.search(r"\b(ps5|playstation\s*5|xbox\s+series\s*x)\b", t):
            techo = 1_500_000
        elif not re.search(r"\b(?:juego|game|joystick|control|dualsense|auricular|funda|soporte)\b", t) and "xbox series s" in t:
            techo = 850_000

    elif r == "hardware":
        if "monitor" in t:
            techo = _techo_monitor(t)
        elif re.search(r"\b5070\s*ti\b", t):
            techo = 2_200_000
        elif re.search(r"\b9070\s*xt\b", t):
            techo = 1_500_000
        elif re.search(r"\b5060\s*ti\b", t) and "16g" in t:
            techo = 1_400_000
        elif re.search(r"\b5060\s*ti\b", t):
            techo = 1_000_000
        elif re.search(r"\b(5060|4060)\b", t):
            techo = 900_000
        elif re.search(r"\b9060\s*xt\b", t):
            techo = 850_000
        elif re.search(r"\b7600\b", t):
            techo = 600_000
        elif re.search(r"\b(ultra\s*7|ryzen\s*7|core\s*i7)\b", t):
            techo = 550_000
        elif re.search(r"\b(ultra\s*5|ryzen\s*5|core\s*i5)\b", t):
            techo = 380_000
        elif re.search(r"\b(x870|x670)\b", t):
            techo = 400_000
        elif "b860" in t:
            techo = 160_000
        elif "b760" in t:
            techo = 155_000
        elif "h810" in t:
            techo = 150_000
        elif "b650" in t:
            techo = 130_000
        elif "b550" in t:
            techo = 120_000
        elif "nvme" in t and "2tb" in t:
            techo = 420_000
        elif "nvme" in t and "1tb" in t:
            techo = 250_000
        elif "ssd" in t and "1tb" in t:
            techo = 190_000
        elif "ddr5" in t and "16gb" in t:
            techo = 400_000
        elif "ddr4" in t and "16gb" in t:
            techo = 200_000
        elif "teclado" in t and re.search(r"\b(magn[eé]tico|hall\s*effect|magnetic|he\d*)\b", t):
            techo = 45_000
        elif "mouse" in t and "3950" in t:
            techo = 70_000
        elif "mouse" in t and "3395" in t:
            techo = 50_000
        elif re.search(r"\b(watercool|water\s+cool|refrigeraci[oó]n\s+l[ií]quida)\b", t):
            techo = 70_000
        elif "fuente" in t:
            techo = 60_000

    if techo <= 0:
        return 0
    margen = round(((techo - precio) / techo) * 100)
    return max(-25, min(45, margen))


def calcular_score(it):
    rubro = str(it.get("rubro") or "").lower()
    tit = str(it.get("titulo") or "")
    t_low = tit.lower()
    tienda_low = str(it.get("tienda") or "").strip().lower()
    precio = int(it.get("precio") or 0)
    desc = int(it.get("descuento") or 0)
    cat = _subcategoria_top(tit, rubro)

    if rubro == "electro":
        score = 0
        if cat in ("heladera", "lavado", "aire", "tv", "consola"):
            score += 45
        elif cat in ("celular", "notebook"):
            score += 40
        elif cat in ("monitor", "tablet", "bici"):
            score += 35
        elif cat in ("audio", "pequeno"):
            score += 18

        if it.get("es_target"):
            score += 30
        if it.get("es_bug") and precio >= 40_000:
            score += 20

        score += _bonus_margen_target(tit, precio, rubro)

        if cat == "heladera":
            m_l = re.search(r"\b(\d{3})\s*(?:l|lt|lts|litros)\b", t_low)
            litros = int(m_l.group(1)) if m_l else 0
            if litros >= 330 or re.search(r"\binox(?:idable)?\b", t_low):
                score += 6
        elif cat == "lavado" and ("lavasecarropas" in t_low or "lavaseca" in t_low):
            m_kg = re.search(r"\b(1[0-4])\s*(?:/|kg)", t_low)
            if m_kg:
                score += 5

        if MARCAS_TOP_RE.search(tit):
            score += 15
        score += min(45, desc)
        if "provincia compras" in tienda_low:
            score -= 12
        return score

    if rubro == "hardware":
        score = 0
        if cat in ("gpu", "cpu", "monitor"):
            score += 75
        elif cat in ("mother", "ssd", "ram"):
            score += 55
        elif cat == "teclado" and re.search(r"\b(magn[eé]tico|hall\s*effect|magnetic|he\d*)\b", t_low):
            score += 45
        elif cat == "mouse" and re.search(r"\b(3395|3950|3955)\b", t_low):
            score += 45
        elif cat in ("teclado", "mouse", "fuente", "cooling"):
            score += 38
        else:
            score += 15

        if cat == "monitor" and re.search(r"\b(qhd|wqhd|2k|1440p?|2560\s*x\s*1440)\b", t_low) and re.search(r"\b(1[4-9]\d|2\d\d|3\d\d)\s*hz\b", t_low) and "ips" in t_low:
            score += 10
        if cat == "gpu" and re.search(r"\b(5060\s*ti|5070|9060\s*xt|9070\s*xt)\b", t_low):
            score += 10
        if cat == "mother" and "h810" in t_low:
            score -= 15

        if it.get("es_target"):
            score += 20
        if it.get("es_bug") and precio >= 25_000:
            score += 15

        score += _bonus_margen_target(tit, precio, rubro)
        if MARCAS_TOP_RE.search(tit):
            score += 12
        score += min(20, int(desc * 0.4))
        return score

    if rubro == "deportes":
        score = 0
        es_chico = _es_solo_talle_chico_texto(tit)
        es_zapa = "zapatilla" in t_low
        es_perfume = bool(re.search(r"\b(edp|edt|parfum|eau\s+de)\b", t_low)) and not bool(re.search(r"\b30\s*ml\b", t_low))
        es_padel_tenis = bool(re.search(r"\b(paleta|pala)\b.*\bpadel\b|\braqueta\b.*\btenis\b", t_low)) and bool(MARCAS_PADEL_TENIS_TOP_RE.search(tit))
        es_outdoor = "campera" in t_low and bool(MARCAS_OUTDOOR_TOP_RE.search(tit))
        talles_adulto = _contar_talles_adulto(tit)
        es_marca_top_dep = bool(MARCAS_ZAPA_TIER1_RE.search(tit) or MARCAS_PERFUME_TOP_RE.search(tit) or es_padel_tenis)

        if es_zapa and not es_chico and MARCAS_ZAPA_TIER1_RE.search(tit):
            score += 75 + (18 if talles_adulto >= 2 else (-15 if talles_adulto == 1 else 0))
        elif es_zapa and not es_chico and MARCAS_ZAPA_TIER2_RE.search(tit):
            score += 55 + (18 if talles_adulto >= 2 else (-15 if talles_adulto == 1 else 0))
        elif es_perfume and MARCAS_PERFUME_TOP_RE.search(tit) and desc > 50:
            score += 60
        elif es_padel_tenis or es_outdoor:
            score += 55
        elif MARCAS_ZAPA_TIER1_RE.search(tit):
            score += 30

        if it.get("es_bug") and es_marca_top_dep and tienda_low not in TIENDAS_MODA_INFLADA:
            score += 15

        if tienda_low in TIENDAS_MODA_INFLADA:
            score += min(35, desc)
        else:
            score += min(75, desc)

        if es_chico:
            score -= 55
        return score

    # varios
    score = 0
    if it.get("es_target"):
        score += 40
    if it.get("es_bug") and precio >= 25_000:
        score += 35
    score += min(70, desc)
    if MARCAS_TOP_RE.search(tit):
        score += 15
    return score


ARCHIVO_TOP3_HIST = "top3_enviados.json"
TTL_TOP3 = 24 * 3600
MIN_SCORE_TOP3 = 65
MIN_SCORE_TOP3_VARIOS = 50


def _cargar_top3_hist(ruta=ARCHIVO_TOP3_HIST):
    if not os.path.exists(ruta):
        return {}
    try:
        with open(ruta, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception:
        return {}
    if not isinstance(data, dict):
        return {}
    ahora = time.time()
    return {
        k: v for k, v in data.items()
        if isinstance(v, dict) and (ahora - float(v.get("ts") or 0)) < TTL_TOP3
    }


def _guardar_top3_hist(ruta, hist):
    ahora = time.time()
    limpio = {
        k: v for k, v in (hist or {}).items()
        if isinstance(v, dict) and (ahora - float(v.get("ts") or 0)) < TTL_TOP3
    }
    tmp = f"{ruta}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(limpio, f, ensure_ascii=False, indent=2)
    os.replace(tmp, ruta)


def _clave_item(obj):
    link = str(obj.get("link") or "").strip()
    tit = str(obj.get("titulo") or "").strip()
    return link or re.sub(r"[^a-z0-9]+", " ", tit.lower()).strip()[:60]


def cargar_recientes(horas=4.0, patron="recientes_*.jsonl", top3_hist=None):
    ahora = time.time()
    corte = ahora - (horas * 3600)
    vistos = set()
    ofertas = []
    hist = top3_hist or {}

    for ruta in sorted(glob.glob(patron)):
        try:
            with open(ruta, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        obj = json.loads(line)
                    except Exception:
                        continue
                    if not isinstance(obj, dict):
                        continue
                    if float(obj.get("ts") or 0) < corte:
                        continue
                    tit = str(obj.get("titulo") or "").strip()
                    if not tit:
                        continue
                    clave = _clave_item(obj)
                    if clave in vistos:
                        continue
                    vistos.add(clave)
                    precio = int(obj.get("precio") or 0)
                    prev = hist.get(clave)
                    if isinstance(prev, dict) and (ahora - float(prev.get("ts") or 0)) < TTL_TOP3:
                        prev_precio = int(prev.get("precio") or 0)
                        if prev_precio <= 0 or precio > prev_precio * 0.95:
                            continue
                    if not _es_elegible_top(obj):
                        continue
                    obj["_clave"] = clave
                    obj["_score"] = calcular_score(obj)
                    ofertas.append(obj)
        except OSError:
            continue

    ofertas.sort(key=lambda x: (-x["_score"], -int(x.get("descuento") or 0), int(x.get("precio") or 0)))
    return ofertas


def seleccionar_top_rubro(ofertas_rubro, rubro, limite=3):
    """Elige hasta `limite` ofertas diversificadas por subcategoría/modelo respetando piso de calidad."""
    if not ofertas_rubro:
        return []

    piso = MIN_SCORE_TOP3_VARIOS if str(rubro or "").lower() == "varios" else MIN_SCORE_TOP3
    pool = [it for it in ofertas_rubro if int(it.get("_score") or 0) >= piso]
    if not pool:
        return []

    elegidos = []
    claves_elegidas = set()
    cats_usadas = set()
    tiendas_usadas = set()
    pc_usadas = 0
    talle_chico_usados = 0

    # Pasada 1: máxima diversidad (1 por subcategoría/modelo, 1 por tienda en deportes, máx 1 Provincia Compras en electro, máx 1 talle chico)
    for it in pool:
        if len(elegidos) >= limite:
            break
        clave = str(it.get("_clave") or it.get("link") or it.get("titulo") or "")
        cat = _subcategoria_top(it.get("titulo", ""), rubro)
        tienda_key = str(it.get("tienda") or "").strip().lower()
        es_pc = rubro == "electro" and "provincia compras" in tienda_key
        es_chico = rubro == "deportes" and _es_solo_talle_chico_texto(it.get("titulo", ""))
        if cat in cats_usadas:
            continue
        if rubro == "deportes" and tienda_key and tienda_key in tiendas_usadas:
            continue
        if es_pc and pc_usadas >= 1:
            continue
        if es_chico and talle_chico_usados >= 1:
            continue
        elegidos.append(it)
        claves_elegidas.add(clave)
        cats_usadas.add(cat)
        if tienda_key:
            tiendas_usadas.add(tienda_key)
        if es_pc:
            pc_usadas += 1
        if es_chico:
            talle_chico_usados += 1

    # Pasada 2: completar si quedaron menos de 3 válidas (sin repetir link ni exceder 1 talle chico en lo posible)
    if len(elegidos) < limite:
        for it in pool:
            if len(elegidos) >= limite:
                break
            clave = str(it.get("_clave") or it.get("link") or it.get("titulo") or "")
            if clave in claves_elegidas:
                continue
            es_chico = rubro == "deportes" and _es_solo_talle_chico_texto(it.get("titulo", ""))
            if es_chico and talle_chico_usados >= 1:
                continue
            elegidos.append(it)
            claves_elegidas.add(clave)
            if es_chico:
                talle_chico_usados += 1

    # Pasada 3 (último recurso): completar solo dentro del pool que pasó el piso de calidad
    if len(elegidos) < limite:
        for it in pool:
            if len(elegidos) >= limite:
                break
            clave = str(it.get("_clave") or it.get("link") or it.get("titulo") or "")
            if clave in claves_elegidas:
                continue
            elegidos.append(it)
            claves_elegidas.add(clave)

    return elegidos


def _motivo_precio_calidad(it):
    rubro = str(it.get("rubro") or "").lower()
    tit = str(it.get("titulo") or "")
    t_low = tit.lower()
    precio = int(it.get("precio") or 0)
    desc = int(it.get("descuento") or 0)
    partes = []

    margen = _bonus_margen_target(tit, precio, rubro)
    if margen >= 8:
        partes.append(f"{margen}% bajo techo")
    elif desc > 0:
        partes.append(f"-{desc}%")

    if rubro == "deportes":
        talles_ad = _contar_talles_adulto(tit)
        if "zapatilla" in t_low and talles_ad >= 2:
            partes.append(f"{talles_ad} talles adultos")
        elif re.search(r"\b(edp|edt|parfum|eau\s+de)\b", t_low) and MARCAS_PERFUME_TOP_RE.search(tit):
            m_ml = re.search(r"\b(\d{2,3})\s*ml\b", t_low)
            partes.append(f"Perfume top {m_ml.group(1)}ml" if m_ml else "Perfume top")
        elif it.get("es_bug"):
            partes.append("Mínimo/Bug real")
    elif rubro == "hardware":
        m_hz = re.search(r"\b(\d{3})\s*hz\b", t_low)
        if "monitor" in t_low and m_hz:
            spec = f"{m_hz.group(1)}Hz"
            if re.search(r"\b(qhd|wqhd|2k|1440p?)\b", t_low):
                spec = f"QHD {spec}"
            if "ips" in t_low:
                spec += " IPS"
            partes.append(spec)
        elif re.search(r"\b(5060\s*ti|5070|9060\s*xt|9070\s*xt)\b", t_low):
            partes.append("GPU clave")
        elif re.search(r"\b(ultra\s*[57]|ryzen\s*[57])\b", t_low):
            partes.append("CPU clave")
        elif it.get("es_bug"):
            partes.append("Mínimo/Bug real")
    elif rubro == "electro":
        if "8" in t_low and "256" in t_low and re.search(r"\b(celular|smartphone|oppo|camon|moto|galaxy)\b", t_low):
            partes.append("8/256")
        elif "inverter" in t_low and re.search(r"\b(heladera|lavasecarropas|lavaseca|aire)\b", t_low):
            partes.append("Inverter")
        elif it.get("es_bug"):
            partes.append("Mínimo/Bug real")
    elif it.get("es_bug"):
        partes.append("Mínimo/Bug real")

    return " · ".join(partes[:2])


def _formatear_linea(idx, it):
    titulo = html.escape(str(it.get("titulo") or "")[:62])
    tienda_raw = str(it.get("tienda") or "").strip()
    tienda = html.escape(tienda_raw)
    precio = int(it.get("precio") or 0)
    desc = int(it.get("descuento") or 0)
    link = str(it.get("link") or "").strip()

    marca_bug = "🚨 " if it.get("es_bug") else ("🎯 " if it.get("es_target") else "")
    p_txt = f"<b>{pesos(precio)}</b>" if precio > 0 else ""
    d_txt = f" (-{desc}%)" if desc >= 5 else ""
    t_txt = f" · {tienda}" if tienda else ""
    pc_txt = " · 📍 Solo CABA/Bs.As." if "provincia compras" in tienda_raw.lower() else ""
    motivo = _motivo_precio_calidad(it)
    m_txt = f"\n    ✨ {html.escape(motivo)}" if motivo else ""
    if link:
        return f"{idx}. {marca_bug}<a href='{html.escape(link, quote=True)}'>{titulo}</a>\n    💰 {p_txt}{d_txt}{t_txt}{pc_txt}{m_txt}"
    return f"{idx}. {marca_bug}{titulo}\n    💰 {p_txt}{d_txt}{t_txt}{pc_txt}{m_txt}"


def construir_mensajes_por_rubro(ofertas, horas, limite=5):
    """Arma un mensaje Top N independiente para cada rubro (ideal para Telegram Topics)."""
    if not ofertas:
        return [], []

    resultado = []
    elegidos_todos = []
    for rubro in RUBRO_ORDEN:
        pool = [o for o in ofertas if str(o.get("rubro") or "").lower() == rubro]
        grupo = seleccionar_top_rubro(pool, rubro, limite=limite)
        if not grupo:
            continue
        elegidos_todos.extend(grupo)
        partes = [
            f"🏆 <b>TOP {limite} · {RUBRO_LABELS.get(rubro, rubro)}</b>",
            f"<i>Últimas {horas:g}h · {len(pool)} ofertas en este rubro</i>",
        ]
        for i, it in enumerate(grupo, 1):
            partes.append(_formatear_linea(i, it))
        resultado.append((rubro, "\n".join(partes)[:4000], grupo))

    otros = [o for o in ofertas if str(o.get("rubro") or "").lower() not in RUBRO_ORDEN and int(o.get("_score") or 0) >= MIN_SCORE_TOP3][:limite]
    if otros:
        elegidos_todos.extend(otros)
        partes = [
            f"🏆 <b>TOP {limite} · 📦 Otros</b>",
            f"<i>Últimas {horas:g}h</i>",
        ]
        for i, it in enumerate(otros, 1):
            partes.append(_formatear_linea(i, it))
        resultado.append(("otros", "\n".join(partes)[:4000], otros))

    return resultado, elegidos_todos


def construir_mensajes_resumen(ofertas, horas, limite=5):
    if not ofertas:
        return [], []

    total = len(ofertas)
    elegidos_todos = []
    partes_rubro = [f"🏆 <b>TOP {limite} POR RUBRO · MEJOR PRECIO-CALIDAD (últimas {horas:g}h · {total} ofertas)</b>"]
    secciones = 0
    for rubro in RUBRO_ORDEN:
        pool = [o for o in ofertas if str(o.get("rubro") or "").lower() == rubro]
        grupo = seleccionar_top_rubro(pool, rubro, limite=limite)
        if not grupo:
            continue
        secciones += 1
        elegidos_todos.extend(grupo)
        partes_rubro.append(f"\n<b>{RUBRO_LABELS.get(rubro, rubro)}</b>")
        for i, it in enumerate(grupo, 1):
            partes_rubro.append(_formatear_linea(i, it))

    otros = [o for o in ofertas if str(o.get("rubro") or "").lower() not in RUBRO_ORDEN and int(o.get("_score") or 0) >= MIN_SCORE_TOP3][:limite]
    if otros:
        secciones += 1
        elegidos_todos.extend(otros)
        partes_rubro.append("\n<b>📦 Otros</b>")
        for i, it in enumerate(otros, 1):
            partes_rubro.append(_formatear_linea(i, it))

    if secciones == 0:
        return [], []
    texto = "\n".join(partes_rubro)
    if len(texto) <= 4000:
        return [texto], elegidos_todos
    # Si el combinado supera 4000 caracteres, dividirlo limpiamente por rubro
    por_rubro, _ = construir_mensajes_por_rubro(ofertas, horas, limite=limite)
    return [m for _, m, _ in por_rubro], elegidos_todos


def _parse_topic_id(val):
    s = str(val or "").strip()
    return int(s) if s.isdigit() and int(s) > 0 else None


def enviar_telegram_html(token, chat_id, texto, topic_id=None):
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": texto,
        "parse_mode": "HTML",
        "disable_web_page_preview": True,
    }
    if topic_id is not None:
        payload["message_thread_id"] = topic_id
    for intento in range(2):
        r = requests.post(url, json=payload, timeout=15)
        if r.status_code == 200:
            return True
        if r.status_code == 429 and intento == 0:
            try:
                wait_s = int((r.json().get("parameters") or {}).get("retry_after") or 3)
            except Exception:
                wait_s = 3
            time.sleep(min(15, max(2, wait_s)))
            continue
        print(f"⚠️ Error Telegram resumen: HTTP {r.status_code} {r.text[:180]}")
        return False
    return False


def main():
    parser = argparse.ArgumentParser(description="Resumen Top 5 por rubro")
    parser.add_argument("--horas", type=float, default=3.5, help="Ventana en horas (default: 3.5)")
    parser.add_argument("--limite", type=int, default=5, help="Cantidad de ítems por rubro (default: 5)")
    parser.add_argument("--dry-run", action="store_true", help="Muestra en consola sin mandar a Telegram ni guardar historial")
    parser.add_argument("--reset", action="store_true", help="Borra el historial de Top enviados (top3_enviados.json)")
    parser.add_argument("--ignorar-historial", action="store_true", help="Ignora top3_enviados.json al seleccionar")
    args = parser.parse_args()

    limite = max(1, min(10, int(args.limite or 5)))

    if args.reset and not args.dry_run:
        if os.path.exists(ARCHIVO_TOP3_HIST):
            os.remove(ARCHIVO_TOP3_HIST)
        print("🧹 Historial Top reiniciado.")

    top3_hist = {} if (args.reset or args.ignorar_historial) else _cargar_top3_hist(ARCHIVO_TOP3_HIST)

    load_dotenv()
    token = (os.getenv("TELEGRAM_BOT_TOKEN") or os.getenv("TELEGRAM_TOKEN") or "").strip()
    chat_id = (os.getenv("TELEGRAM_GROUP_CHAT_ID") or os.getenv("TELEGRAM_CHAT_ID") or os.getenv("CHAT_ID") or "").strip()

    topic_map = {
        "electro": _parse_topic_id(os.getenv("TELEGRAM_TOPIC_ELECTRO")),
        "hardware": _parse_topic_id(os.getenv("TELEGRAM_TOPIC_HARDWARE")),
        "deportes": _parse_topic_id(os.getenv("TELEGRAM_TOPIC_DEPORTES")),
        "varios": _parse_topic_id(os.getenv("TELEGRAM_TOPIC_VARIOS")),
    }
    topic_top_default = _parse_topic_id(os.getenv("TELEGRAM_TOPIC_TOP") or os.getenv("TELEGRAM_TOPIC_ID"))
    usa_topics_por_rubro = any(v is not None for v in topic_map.values())

    ofertas = cargar_recientes(horas=args.horas, top3_hist=top3_hist)
    if not ofertas:
        print(f"ℹ️ Sin ofertas nuevas elegibles en las últimas {args.horas:g}h. No se envía resumen.")
        return

    if usa_topics_por_rubro:
        por_rubro, elegidos_todos = construir_mensajes_por_rubro(ofertas, args.horas, limite=limite)
        if not por_rubro:
            print(f"ℹ️ Ninguna oferta superó el piso de calidad para el Top {limite}. No se envía resumen.")
            return
        print(f"📊 Resumen Top {limite} por Topic armado con {len(ofertas)} ofertas elegibles ({len(elegidos_todos)} en Top {limite}, {len(por_rubro)} rubros).")
        if args.dry_run or not token or not chat_id:
            for rubro, m, _ in por_rubro:
                tid = topic_map.get(rubro) or topic_top_default
                print(f"\n--- TOPIC {rubro} (thread_id={tid}) ---")
                print(re.sub(r"<[^>]+>", "", html.unescape(m)))
            return
        enviado_ok = False
        for rubro, m, _ in por_rubro:
            tid = topic_map.get(rubro) or topic_top_default
            if enviar_telegram_html(token, chat_id, m, topic_id=tid):
                enviado_ok = True
            time.sleep(0.8)
    else:
        mensajes, elegidos_todos = construir_mensajes_resumen(ofertas, args.horas, limite=limite)
        if not mensajes:
            print(f"ℹ️ Ninguna oferta superó el piso de calidad para el Top {limite}. No se envía resumen.")
            return
        print(f"📊 Resumen Top {limite} armado con {len(ofertas)} ofertas elegibles ({len(elegidos_todos)} en Top {limite}, {len(mensajes)} mensajes).")

        if args.dry_run or not token or not chat_id:
            for i, m in enumerate(mensajes, 1):
                print(f"\n--- MENSAJE {i} (thread_id={topic_top_default}) ---")
                print(re.sub(r"<[^>]+>", "", html.unescape(m)))
            return

        enviado_ok = False
        for m in mensajes:
            if enviar_telegram_html(token, chat_id, m, topic_id=topic_top_default):
                enviado_ok = True
            time.sleep(0.8)

    if enviado_ok:
        ahora = time.time()
        for it in elegidos_todos:
            clave = str(it.get("_clave") or _clave_item(it))
            if clave:
                top3_hist[clave] = {"ts": ahora, "precio": int(it.get("precio") or 0)}
        _guardar_top3_hist(ARCHIVO_TOP3_HIST, top3_hist)
        print(f"✅ Resumen Top {limite} por rubro enviado a Telegram (historial guardado: {len(top3_hist)} ítems).")
    else:
        print(f"⚠️ No se pudo enviar el Resumen Top {limite} a Telegram.")


if __name__ == "__main__":
    main()
