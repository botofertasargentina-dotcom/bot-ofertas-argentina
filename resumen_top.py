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
    r"banpresto|funko|bandai|mcfarlane|blokees|iron\s+studios|minico|"
    r"bullpadel|babolat|head|nox|siux|wilson|yonex|"
    r"versace|dior|chanel|rabanne|carolina\s+herrera|calvin\s+klein|givenchy|"
    r"armani|lanc[oô]me|jean\s+paul\s+gaultier|hugo\s+boss|"
    r"reebok|converse|fila|mizuno|montagne|the\s+north\s+face)\b",
    re.IGNORECASE,
)

RUBRO_LABELS = {
    "electro": "⚡ Electro y Tecnología",
    "hardware": "🖥️ Hardware y PC",
    "deportes": "👟 Deportes, Calzado y Moda",
    "varios": "🧸 Varios y Coleccionables",
}
RUBRO_ORDEN = ("electro", "hardware", "deportes", "varios")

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
    r"\b(ojotas?|medias?|soquetes?|gorras?|cordones?)\b",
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


def _es_elegible_top(it):
    rubro = str(it.get("rubro") or "").lower()
    tit = str(it.get("titulo") or "")
    precio = int(it.get("precio") or 0)

    if rubro == "electro":
        if precio < 40_000:
            return False
        if EXCLUIR_TOP_ELECTRO_RE.search(tit):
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
            ("mother", r"\b(?:mother|motherboard|b550|b650|b760|b860|h810|x670|z790)\b"),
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
            ("celular", r"\b(?:celular|smartphone|iphone|galaxy\s*[sa]\d+|moto\s*[ge]\d+|edge\s*\d+)\b"),
            ("monitor", r"\bmonitor\b"),
            ("tablet", r"\b(?:tablet|ipad)\b"),
            ("consola", r"\b(?:ps5|playstation\s*5|xbox\s+series|nintendo\s+switch)\b"),
            ("bici", r"\b(?:bicicleta|mountain\s*bike|mtb)\b"),
            ("audio", r"\b(?:auricular|buds|parlante|soundbar|barra\s+de\s+sonido|jbl)\b"),
            ("pequeno", r"\b(?:air\s*fryer|freidora|microondas|cafetera|pava|licuadora|aspiradora)\b"),
        )
        for cat, pat in reglas:
            if re.search(pat, t):
                return cat
        return "otro"

    if r == "deportes":
        # Agrupar por modelo base para no repetir 2 variantes de la misma zapatilla (ej. Puma Carina)
        if re.search(r"\b(?:paleta|padel|p[aá]del)\b", t):
            return "padel"
        if re.search(r"\braqueta\b", t):
            return "tenis"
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


def calcular_score(it):
    rubro = str(it.get("rubro") or "").lower()
    tit = str(it.get("titulo") or "")
    precio = int(it.get("precio") or 0)
    desc = int(it.get("descuento") or 0)

    score = 0
    if it.get("es_target"):
        score += 40
    if it.get("es_bug") and precio >= 25_000:
        score += 35

    if rubro == "electro" and ANCLA_ELECTRO_RE.search(tit):
        score += 45
    elif rubro == "hardware" and ANCLA_HARDWARE_RE.search(tit):
        score += 30

    score += min(80, desc)
    if MARCAS_TOP_RE.search(tit):
        score += 15

    if rubro == "deportes" and _es_solo_talle_chico_texto(tit):
        score -= 45

    return score


def cargar_recientes(horas=4.0, patron="recientes_*.jsonl"):
    ahora = time.time()
    corte = ahora - (horas * 3600)
    vistos = set()
    ofertas = []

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
                    link = str(obj.get("link") or "").strip()
                    tit = str(obj.get("titulo") or "").strip()
                    if not tit:
                        continue
                    clave = link or re.sub(r"[^a-z0-9]+", " ", tit.lower()).strip()[:60]
                    if clave in vistos:
                        continue
                    vistos.add(clave)
                    if not _es_elegible_top(obj):
                        continue
                    obj["_score"] = calcular_score(obj)
                    ofertas.append(obj)
        except OSError:
            continue

    ofertas.sort(key=lambda x: (-x["_score"], -int(x.get("descuento") or 0), int(x.get("precio") or 0)))
    return ofertas


def seleccionar_top_rubro(ofertas_rubro, rubro, limite=3):
    """Elige hasta `limite` ofertas diversificadas por subcategoría/modelo."""
    if not ofertas_rubro:
        return []

    elegidos = []
    claves_elegidas = set()
    cats_usadas = set()
    tiendas_usadas = set()
    talle_chico_usados = 0

    # Pasada 1: máxima diversidad (1 por subcategoría / modelo base, 1 por tienda en deportes, máx 1 talle chico único)
    for it in ofertas_rubro:
        if len(elegidos) >= limite:
            break
        clave = str(it.get("link") or it.get("titulo") or "")
        cat = _subcategoria_top(it.get("titulo", ""), rubro)
        tienda_key = str(it.get("tienda") or "").strip().lower()
        es_chico = rubro == "deportes" and _es_solo_talle_chico_texto(it.get("titulo", ""))
        if cat in cats_usadas:
            continue
        if rubro == "deportes" and tienda_key and tienda_key in tiendas_usadas:
            continue
        if es_chico and talle_chico_usados >= 1:
            continue
        elegidos.append(it)
        claves_elegidas.add(clave)
        cats_usadas.add(cat)
        if tienda_key:
            tiendas_usadas.add(tienda_key)
        if es_chico:
            talle_chico_usados += 1

    # Pasada 2: completar si quedaron menos de 3 válidas (sin repetir link ni exceder 1 talle chico en lo posible)
    if len(elegidos) < limite:
        for it in ofertas_rubro:
            if len(elegidos) >= limite:
                break
            clave = str(it.get("link") or it.get("titulo") or "")
            if clave in claves_elegidas:
                continue
            es_chico = rubro == "deportes" and _es_solo_talle_chico_texto(it.get("titulo", ""))
            if es_chico and talle_chico_usados >= 1:
                continue
            elegidos.append(it)
            claves_elegidas.add(clave)
            if es_chico:
                talle_chico_usados += 1

    # Pasada 3 (último recurso): si aún faltan, completar con el mejor remanente
    if len(elegidos) < limite:
        for it in ofertas_rubro:
            if len(elegidos) >= limite:
                break
            clave = str(it.get("link") or it.get("titulo") or "")
            if clave in claves_elegidas:
                continue
            elegidos.append(it)
            claves_elegidas.add(clave)

    return elegidos


def _formatear_linea(idx, it):
    titulo = html.escape(str(it.get("titulo") or "")[:62])
    tienda = html.escape(str(it.get("tienda") or "").strip())
    precio = int(it.get("precio") or 0)
    desc = int(it.get("descuento") or 0)
    link = str(it.get("link") or "").strip()

    marca_bug = "🚨 " if it.get("es_bug") else ("🎯 " if it.get("es_target") else "")
    p_txt = f"<b>{pesos(precio)}</b>" if precio > 0 else ""
    d_txt = f" (-{desc}%)" if desc >= 5 else ""
    t_txt = f" · {tienda}" if tienda else ""
    if link:
        return f"{idx}. {marca_bug}<a href='{html.escape(link, quote=True)}'>{titulo}</a>\n    💰 {p_txt}{d_txt}{t_txt}"
    return f"{idx}. {marca_bug}{titulo}\n    💰 {p_txt}{d_txt}{t_txt}"


def construir_mensajes_resumen(ofertas, horas):
    if not ofertas:
        return []

    total = len(ofertas)
    partes_rubro = [f"🏆 <b>TOP 3 POR RUBRO (últimas {int(horas) if float(horas).is_integer() else horas}h · {total} ofertas)</b>"]
    for rubro in RUBRO_ORDEN:
        pool = [o for o in ofertas if str(o.get("rubro") or "").lower() == rubro]
        grupo = seleccionar_top_rubro(pool, rubro, limite=3)
        if not grupo:
            continue
        partes_rubro.append(f"\n<b>{RUBRO_LABELS.get(rubro, rubro)}</b>")
        for i, it in enumerate(grupo, 1):
            partes_rubro.append(_formatear_linea(i, it))

    otros = [o for o in ofertas if str(o.get("rubro") or "").lower() not in RUBRO_ORDEN][:3]
    if otros:
        partes_rubro.append("\n<b>📦 Otros</b>")
        for i, it in enumerate(otros, 1):
            partes_rubro.append(_formatear_linea(i, it))

    return ["\n".join(partes_rubro)[:4000]]


def enviar_telegram_html(token, chat_id, texto):
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": texto,
        "parse_mode": "HTML",
        "disable_web_page_preview": True,
    }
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
    parser = argparse.ArgumentParser(description="Resumen Top 3 por rubro")
    parser.add_argument("--horas", type=float, default=4.0, help="Ventana en horas (default: 4)")
    parser.add_argument("--dry-run", action="store_true", help="Muestra en consola sin mandar a Telegram")
    args = parser.parse_args()

    load_dotenv()
    token = (os.getenv("TELEGRAM_BOT_TOKEN") or os.getenv("TELEGRAM_TOKEN") or "").strip()
    chat_id = (os.getenv("TELEGRAM_CHAT_ID") or os.getenv("CHAT_ID") or "").strip()

    ofertas = cargar_recientes(horas=args.horas)
    if not ofertas:
        print(f"ℹ️ Sin ofertas registradas en las últimas {args.horas:g}h. No se envía resumen.")
        return

    mensajes = construir_mensajes_resumen(ofertas, args.horas)
    print(f"📊 Resumen armado con {len(ofertas)} ofertas elegibles ({len(mensajes)} mensajes).")

    if args.dry_run or not token or not chat_id:
        for i, m in enumerate(mensajes, 1):
            print(f"\n--- MENSAJE {i} ---")
            print(re.sub(r"<[^>]+>", "", html.unescape(m)))
        return

    for m in mensajes:
        enviar_telegram_html(token, chat_id, m)
        time.sleep(0.8)
    print("✅ Resumen Top 3 por rubro enviado a Telegram.")


if __name__ == "__main__":
    main()
