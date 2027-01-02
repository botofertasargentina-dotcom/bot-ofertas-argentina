import argparse
import csv
import hashlib
import html
import json
import os
import random
import re
import statistics
import sys
import threading
import time
import unicodedata
import urllib.parse
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from bot import enviar_telegram

# Forzar impresión en vivo (sin búfer) en GitHub Actions y CMD
try:
    sys.stdout.reconfigure(line_buffering=True)
    sys.stderr.reconfigure(line_buffering=True)
except Exception:
    pass

# ==============================================================================
# CONFIGURACIÓN PRINCIPAL - VTEX PRO + HARDGAMERS v4.33
# ==============================================================================
DESCUENTO_MINIMO = 50                 # Mínimo % sobre ListPrice (con comparación)
DESCUENTO_MIN_SIN_COMP_GENERAL = 60   # Sin comparable: exige >=60% OFF real
DESCUENTO_MIN_SIN_COMP_ELECTRO = 55   # Sin comparable en retail electro: exige >=55% OFF real
DESCUENTO_MIN_LISTA_INFLADA = 75      # Marcas/tiendas con lista inflada (Liliana, Las Margaritas, etc.): >=75% OFF sin comp
DESCUENTO_MAXIMO = 93                 # Hasta 93% para errores reales de carga
DESCUENTO_MIN_ACCESORIOS_ROPA = 65    # Gorras, medias, remeras, blusas, accesorios: mínimo 65% OFF
DESCUENTO_MIN_CALZADO_BOTINES = 66    # Botines: >65% OFF
DESCUENTO_MIN_CALZADO_SECUNDARIO = 75 # Botas, borcegos, zuecos y marcas raras: mínimo 75% OFF
DESCUENTO_MIN_SKATE_PATIN = 72        # Skates, longboards, rollers y patines: mínimo 72% OFF
DESCUENTO_MIN_SMARTWATCH = 60         # Smartwatches y relojes inteligentes: mínimo 60% OFF
DESCUENTO_MIN_MAQUILLAJE_SET = 65     # Sets de maquillaje, brochas y cosmética no-skincare: mínimo 65% OFF
DESCUENTO_MIN_JUGUETES_NO_TOP = 65    # Juguetes genéricos (no Funko/Bandai/LEGO/etc.): mínimo 65% OFF
DESCUENTO_MIN_BLANQUERIA = 65         # Sábanas, acolchados, cubrecamas, manteles: mínimo 65% OFF
DESCUENTO_MIN_NESPRESSO = 65          # Cafeteras Nespresso: mínimo 65% OFF
DESCUENTO_MIN_TRIMMERS = 80           # Máquinas de corte / trimmers / cortadoras de pelo: mínimo 80% OFF
DESCUENTO_MIN_CONSTRUCCION_EASY = 65  # Cerámicas, ladrillos, placas, ferretería en Easy: mínimo 65% OFF
DESCUENTO_MIN_TIENDA_LUJO = 75        # La Martina / indumentaria cara / Volf: solo bugs o liquidación >=75% OFF
DESCUENTO_MIN_SUPERMERCADO = 75       # Comestibles, limpieza, repelentes, etc.: solo casi bug (>=75% OFF)
DESCUENTO_MIN_PANALES = 55            # Pañales (solo packs grandes >=48u): mínimo 55% OFF
DESCUENTO_MIN_AUTOS_ESCALA = 55       # Autos a escala (Hot Wheels, Bburago, Maisto, etc.): mínimo 55% OFF
DESCUENTO_MIN_PERFUME = 50            # Perfumes de marca top: estrictamente >50% OFF
DESCUENTO_MIN_SKINCARE = 55           # Skincare / dermocosmética facial de marca TOP: mínimo 55% OFF
DESCUENTO_MIN_FARMACIA_RESTO = 65     # Maquillaje, solares sin marca top, capilar común: mínimo 65% OFF
DESCUENTO_MIN_ESMALTES_UNAS = 75      # Esmaltes, uñas, semipermanente, manicura: mínimo 75% OFF
DESCUENTO_MIN_BANDAS_FITNESS = 75     # Tubos de resistencia, tiraband, bandas elásticas: mínimo 75% OFF
DESCUENTO_MIN_MOCHILAS = 75           # Mochilas escolares / infantiles: mínimo 75% OFF
DESCUENTO_MIN_PARLANTE_TORRE = 85     # Parlantes torre / bafles sin comparable: mínimo 85% OFF
PRECIO_MINIMO_ARS = 3500              # Permite gangas reales de ticket bajo
PRECIO_MINIMO_CONSTRUCCION = 15000    # Piso más alto para cerámicas, ladrillos, placas y similares
PRECIO_TICKET_ALTO_MIN = 20000        # Debajo de $20.000 exige ganga extrema
PRECIO_LISTA_MAXIMO = 40_000_000      # Ignora ListPrice absurdos

FILTRAR_POR_RUBRO = False

# Modo caída fuerte / error de precio / reaviso
DETECTAR_BUGS_PRECIO = True
CAIDA_HISTORIAL_BUG = 0.49            # Alerta si cayó >50% vs último precio visto o mediana
FACTOR_BUG_COMPETENCIA = 0.49         # Alerta si está >50% abajo del MENOR precio afuera
REAVISO_CAIDA_EXTRA = 0.80            # En el mismo día, solo reavisa si cae OTRO >=20% real

# Sellers de marketplace con doble filtro
SELLERS_ESCRUTINIO = ("ecomodico",)
FACTOR_COMPETENCIA_ESCRUTINIO = 0.65

# Tiendas oficiales de marca
TIENDAS_OFICIALES_MARCA = {
    "Under Armour", "Sony Store", "Motorola", "Whirlpool", "Oster",
    "BGH", "Electrolux", "Fila", "Topper", "Levi's", "Tienda LG",
    "Samsung Store", "Philips Store AR",
    "Gafa", "Smartlife", "Exo", "Tramontina", "Asics", "Ricky Sarkany", "Viamo",
}
TIENDAS_LUJO_SOLO_BUG = {
    "La Martina",
    "47 Street", "Mimo", "Portsaid", "Ayres", "Cuesta Blanca",
    "Tommy Hilfiger", "Legacy", "Tascani", "Equus", "Desiderata",
    "Volf",
}
TIENDAS_LISTA_INFLADA = {"Liliana", "Las Margaritas", "Style Store"}
DESC_EXCLUSIVO_OFICIAL = 60
DESC_EXCLUSIVO_JUGUETERIA = 60

# Sub-grupos de retail electro para priorizar comparación y escaneo primero
GRUPOS_RETAIL_ELECTRO = {
    "fravega", "cetrogar", "naldo", "oncity", "pardo",
    "castillo", "maxihogar", "coppel", "toledo",
    "authogar", "saturnohogar",
}

# Búsquedas directas por palabra clave (agarra ofertas aunque tengan poco % OFF en lista)
QUERIES_DIRECTAS_ELECTRO = (
    ("heladera inverter", "OrderByPriceASC"),
    ("lavasecarropas", "OrderByPriceASC"),
    ("cocina", "OrderByPriceASC"),
    ("aire inverter", "OrderByPriceASC"),
    ("frigobar", "OrderByPriceASC"),
    ("bajo mesada", "OrderByPriceASC"),
    ("caloventor 2000", "OrderByPriceASC"),
    ("bicicleta rodado 29", "OrderByPriceASC"),
    ("impresora 3d", "OrderByPriceASC"),
    ("ps5", "OrderByPriceASC"),
    ("xbox series", "OrderByPriceASC"),
)
QUERIES_DIRECTAS_DEPORTES = (
    ("zapatilla", "OrderByBestDiscountDESC"),
)
QUERIES_DIRECTAS_JUGUETERIA = (
    ("funko", "OrderByPriceASC"),
    ("banpresto", "OrderByPriceASC"),
    ("mcfarlane", "OrderByPriceASC"),
    ("blokees", "OrderByPriceASC"),
    ("iron studios", "OrderByPriceASC"),
    ("sh figuarts", "OrderByPriceASC"),
    ("neca", "OrderByPriceASC"),
    ("nendoroid", "OrderByPriceASC"),
    ("bandai", "OrderByBestDiscountDESC"),
    ("marvel legends", "OrderByBestDiscountDESC"),
    ("black series", "OrderByBestDiscountDESC"),
    ("transformers", "OrderByBestDiscountDESC"),
    ("playmobil", "OrderByBestDiscountDESC"),
    ("lego", "OrderByPriceASC"),
    ("domez", "OrderByPriceASC"),
)
QUERIES_DIRECTAS_VARIOS = (
    ("termo stanley", "OrderByPriceASC"),
    ("termo waterdog", "OrderByPriceASC"),
    ("termo coleman", "OrderByPriceASC"),
    ("silla ergonomica", "OrderByPriceASC"),
    ("camara tapo", "OrderByPriceASC"),
    ("camara ezviz", "OrderByPriceASC"),
)

# Límites y alcance
MAX_ALERTAS_POR_TIENDA = 5
UMBRAL_SALIDA_DIRECTA = 45

PAGINAS_GLOBALES = 8
ORDENES_GLOBALES = (
    "OrderByBestDiscountDESC",
    "OrderByTopSaleDESC",
    "OrderByReleaseDateDESC",
)
MAX_SUBCATEGORIAS_POR_TIENDA = 24
PRODUCTOS_POR_CATEGORIA = 50

# --- VERIFICACIÓN REAL CONTRA EL MENOR PRECIO DEL MERCADO ---
VERIFICAR_COMPETENCIA_VTEX = True
VERIFICAR_MERCADOLIBRE_PUBLICO = False
EXIGIR_COMPARABLE = True
MIN_GRUPOS_COMPARABLES = 2
FACTOR_COMPETENCIA = 0.70
FACTOR_TARGET_COMPETENCIA = 0.92

ESCAPE_DESCUENTO_REAL_PCT = 55

# --- CONCURRENCIA Y TIMINGS ---
MAX_WORKERS_TIENDAS = 8
MAX_WORKERS_COMPETENCIA = 16
MAX_REQ_POR_DOMINIO = 3
PAUSA_ENTRE_REQUESTS = 0.08
PAUSA_ENTRE_ALERTAS = 1.8

# --- TTL DE PERSISTENCIA ---
TTL_ENVIADO = 14 * 24 * 3600
TTL_DESCARTADO = 12 * 3600
TTL_HISTORIAL = 60 * 24 * 3600
MIN_DIAS_MEDIANA = 3

ARCHIVO_VISTOS = "vistos.json"
ARCHIVO_HISTORIAL = "historial_precios.json"
ARCHIVO_TURNOS = "turnos_tiendas.json"
ARCHIVO_LOG_CSV = "decisiones.csv"

ERROR_TEMPORAL = object()

# Tope interno en 17 min para cerrar limpio antes del timeout de 20m de GitHub Actions
MINUTOS_MAXIMOS = float(os.environ.get("MINUTOS_MAXIMOS", "28"))
SEGUNDOS_POR_TIENDA = 240
MAX_COMP_POR_TIENDA = 65
TTL_DESCARTE_CON_ERRORES = 20 * 60
MAX_FALLOS_DOMINIO = 8
_deadline = float("inf")
_fallos_dominio = {}
_ultimo_guardado = [0.0]

_thread_local = threading.local()
_state_lock = threading.RLock()
_en_vuelo = set()
_enviados_titulo_precio = set()
_domain_semaphores = {}
_domain_lock = threading.Lock()

_promos_2x1 = {}
_promos_lock = threading.Lock()
_telegram_send_lock = threading.Lock()
REGEX_2X1 = re.compile(r"\b2\s*[xX]\s*1\b")

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json",
    "Accept-Language": "es-AR,es;q=0.9",
}

try:
    from curl_cffi import requests as cffi_requests
except Exception:
    cffi_requests = None

_fravega_session = None
_fravega_bloqueada = False


def _get_fravega_json(url, params=None, timeout=10):
    global _fravega_session, _fravega_bloqueada
    if cffi_requests is None or _fravega_bloqueada:
        return None
    try:
        if _fravega_session is None:
            _fravega_session = cffi_requests.Session(impersonate="chrome131")
            _fravega_session.get("https://www.fravega.com/", timeout=timeout)
        r = _fravega_session.get(
            url,
            params=params,
            headers={
                "Accept": "application/json, text/plain, */*",
                "Accept-Language": "es-AR,es;q=0.9",
                "Referer": "https://www.fravega.com/",
            },
            timeout=timeout,
        )
        if r.status_code in (200, 206):
            return r.json()
        print(f"   ⚠️ Frávega curl_cffi HTTP {r.status_code}", flush=True)
        if r.status_code == 403:
            _fravega_bloqueada = True
    except Exception as e:
        print(f"   ⚠️ Frávega curl_cffi error: {e}", flush=True)
    return None


def _es_alerta_provincia_compras(mensaje_html: str, link_final: str = "") -> bool:
    """Detecta si la alerta pertenece realmente a Provincia Compras (evita falsos positivos por líneas de comparación)."""
    if "provinciacompras.com.ar" in (link_final or "").lower():
        return True
    raw_msg = mensaje_html or ""
    primera_linea = ""
    for ln in raw_msg.splitlines():
        limpia = html.unescape(re.sub(r"<[^>]+>", " ", ln)).strip()
        if not limpia:
            continue
        if not primera_linea:
            primera_linea = limpia.lower()
        # Ignorar líneas de comparación/búsqueda externa al buscar el dominio
        if not limpia.startswith(("📊", "🔎")) and "provinciacompras.com.ar" in ln.lower():
            return True
    return "provincia compras" in primera_linea


def formatear_para_x(mensaje_html: str) -> str:
    """Convierte la alerta de Telegram en un texto limpio listo para copiar y pegar en @OfertasRealesAR."""
    # Rescatar link si viene en <a href='...'>
    m_link = re.search(r"<a\s+href=['\"]([^'\"]+)['\"][^>]*>(?:Ver en|https?://)", mensaje_html, re.I)
    link_final = html.unescape(m_link.group(1)) if m_link else ""

    texto = re.sub(r"<[^>]+>", "", mensaje_html)
    texto = html.unescape(texto)

    lineas_limpias = []
    lista_precio = ""
    talle = ""

    for l in texto.splitlines():
        ls = l.strip()
        if not ls:
            continue

        # 0. Encabezados explícitos de VTEX / HardGamers / Tiendanube / Juegos (antes del filtro genérico de emojis)
        if ls.startswith("🎁 JUEGO GRATIS en "):
            m_t = re.search(r"\ben\s+(.+?)(?:\s*\([^)]*\))?$", ls)
            if m_t:
                lineas_limpias.append(f"🎁 Juego gratis en {m_t.group(1).strip()}")
            continue
        if ls.startswith(("🔥 Baja fuerte de precio en ", "🔥 Baja fuerte en ", "📉 Nuevo mínimo registrado en ", "🏷️ Oferta verificada en ", "🧸 Oferta Tiendanube en ", "🛍️ Oferta en ", "🎮 Oferta en ")):
            m_t = re.search(r"\ben\s+(.+?)(?:\s*\([^)]*\))?$", ls)
            if m_t:
                lineas_limpias.append(f"🔥 Oferta en {m_t.group(1).strip()}")
            continue

        # Ignorar líneas internas de Telegram que no van en X
        if ls.startswith((
            "🔎 Chequear afuera:",
            "✅ Cumple:",
            "📈 Precio habitual",
            "🏆 El más bajo",
            "📂 ",
            "🎯 Precio objetivo (",
            "🔎 Sin comparables",
            "🏷️ ",
            "🏪 Vende:",
            "⚠️ Seller externo:",
            "📊 ",
            "📉 ",
            "🚨 ",
        )):
            continue
        if ls.startswith("🔗 Ver en ") and link_final:
            continue
        if ls.startswith("🔗 "):
            ls = ls.replace("🔗 ", "", 1).strip()
        if re.match(r"^https?://", ls):
            if not link_final:
                link_final = ls
            continue

        # 1. Encabezado de tiendas_electro.py: "🧊 NO FROST INVERTER >=300L (MARCA TOP) (Carrefour)" -> "🔥 Oferta en Carrefour"
        if re.match(r"^(?:🧊|🧺|📺|💻|🍳|📱|❄️|🔥|🖨️|🎮|🖥️|🚲)\s+", ls):
            m_tienda = re.search(r"\(([^()]+)\)\s*$", ls)
            if m_tienda:
                ls = f"🔥 Oferta en {m_tienda.group(1).strip()}"
            else:
                continue
        # 2. Encabezado de tiendas_resto.py: "👟 [ZAPA TOP -60%] Under Armour" -> "🔥 Oferta en Under Armour"
        elif re.match(r"^(?:👟|👕|🧥|🩳|🎒|⚽|🏃)\s+\[[^\]]+\]\s+", ls):
            ls = re.sub(r"^(?:👟|👕|🧥|🩳|🎒|⚽|🏃)\s+\[[^\]]+\]\s+", "🔥 Oferta en ", ls).strip()
        # 3. Encabezados de HardGamers target -> "🔥 Oferta en <Tienda>"
        elif ls.startswith("🎯 Precio objetivo en "):
            ls = re.sub(r"^🎯 Precio objetivo en\s+", "🔥 Oferta en ", ls)
            ls = re.sub(r"\s*\([^)]*\)\s*$", "", ls).strip()

        # Guardar lista tienda para juntarla con 💰 Precio
        if ls.startswith(("💸 Lista tienda:", "💸 Lista:")):
            m_lp = re.search(r"\$[\d\.,]+", ls)
            if m_lp:
                lista_precio = m_lp.group(0)
            continue

        # Guardar talle o presentación (soporta "📏 Talles en stock: ...", "📏 Presentación en oferta: ..." y "Talles: ...")
        if ls.startswith("📏") or re.match(r"^(?:Talles?|Presentaci[oó]n(?:\s+en\s+oferta)?):\s*", ls, re.I):
            talle = re.sub(r"^(?:📏\s*)?(?:Talles?(?:\s+en\s+stock)?|Presentaci[oó]n(?:\s+en\s+oferta)?):\s*", "", ls, flags=re.I)
            talle = re.sub(r"\s*\(único talle\)", "", talle, flags=re.I).strip()
            if talle.lower() in {"0", "00", "u", "unico", "único", "s/t", "st", "sin talle", "n/a", "na", "no aplica", "-"}:
                talle = ""
            continue

        # Limpiar prefijos y unificar 💰
        if ls.startswith("📦 "):
            ls = ls.replace("📦 ", "", 1).strip()
        elif ls.startswith("💰 Precio:"):
            ls = ls.replace("💰 Precio:", "💰", 1).strip()
        elif re.match(r"^\$[\d\.,]+", ls):
            ls = f"💰 {ls}"
        elif ls.startswith("💳 Financiación: hasta "):
            ls = ls.replace("💳 Financiación: hasta ", "💳 Hasta ", 1).strip()

        lineas_limpias.append(ls)

    # Pegar talle o presentación (ml/cc/gr/oz) al título si existía
    if talle and len(lineas_limpias) >= 2:
        if re.search(r"\b\d+\s*(?:ml|cc|gr|g|oz)\b", talle, re.I):
            suf = f" ({talle})"
        else:
            suf = f" (talle {talle})" if "," not in talle else f" (talles {talle})"
        lineas_limpias[1] = lineas_limpias[1] + suf

    # Agregar "(lista $X, -Y%)" o sumar ", -Y%" si ya venía "(lista $X)" sin porcentaje
    for i, ls in enumerate(lineas_limpias):
        if not ls.startswith("💰"):
            continue
        if lista_precio and "(lista " not in ls:
            ls_sin_pct = re.sub(r"\s*\(-\d{1,3}%\)", "", ls)
            m_act = re.search(r"\$([\d\.,]+)", ls_sin_pct)
            if m_act:
                try:
                    p_act = float(m_act.group(1).replace(".", "").replace(",", "."))
                    p_lst = float(lista_precio.replace("$", "").replace(".", "").replace(",", "."))
                    if p_lst > p_act > 0:
                        pct = round((1 - p_act / p_lst) * 100)
                        lineas_limpias[i] = f"{ls_sin_pct} (lista {lista_precio}, -{pct}%)"
                    else:
                        lineas_limpias[i] = f"{ls_sin_pct} (lista {lista_precio})"
                except ValueError:
                    lineas_limpias[i] = f"{ls_sin_pct} (lista {lista_precio})"
            break
        m_ya = re.search(r"\$([\d\.,]+)\s*\(lista\s*\$([\d\.,]+)\)", ls, re.I)
        if m_ya:
            try:
                p_act = float(m_ya.group(1).replace(".", "").replace(",", "."))
                p_lst = float(m_ya.group(2).replace(".", "").replace(",", "."))
                if p_lst > p_act > 0:
                    pct = round((1 - p_act / p_lst) * 100)
                    lineas_limpias[i] = re.sub(
                        r"\(lista\s*\$([\d\.,]+)\)",
                        rf"(lista $\1, -{pct}%)",
                        ls,
                        count=1,
                        flags=re.I,
                    )
            except ValueError:
                pass
            break

    # Aviso de envío limitado en Provincia Compras (solo si la alerta es de Provincia Compras, no si aparece en comparación)
    es_provincia = _es_alerta_provincia_compras(mensaje_html, link_final)
    if es_provincia and not any("caba" in ln.lower() for ln in lineas_limpias):
        lineas_limpias.append("📍 Solo CABA y Bs. As.")

    # Limpiar parámetros utm_ de HardGamers (o cualquier otra tienda)
    if link_final and "utm_" in link_final:
        link_final = re.sub(r"[?&]utm_[^&]+", "", link_final).rstrip("?&")

    cuerpo = "\n".join(lineas_limpias)
    sufijo_link = f"\n\n👉 {link_final}" if link_final else ""

    # En X cualquier link cuenta como 23 caracteres, sin importar el largo real de la URL
    largo_en_x = len(cuerpo) + (len("\n\n👉 ") + 23 if link_final else 0)
    if largo_en_x > 275 and link_final:
        margen = 275 - (len("\n\n👉 ") + 23) - 3
        if margen > 30:
            cuerpo = cuerpo[:margen].rstrip() + "..."

    return cuerpo + sufijo_link

def _registrar_oferta_reciente(mensaje_html: str, texto_x: str):
    ruta_log = (os.environ.get("OFERTAS_LOG_FILE") or "").strip()
    if not ruta_log:
        return
    try:
        ahora = time.time()
        rubro = (os.environ.get("OFERTAS_RUBRO") or "general").strip().lower()
        plano = html.unescape(re.sub(r"<[^>]+>", " ", mensaje_html))
        plano_norm = re.sub(r"\s+", " ", plano).strip()

        m_link = re.search(r"👉\s*(https?://\S+)", texto_x)
        link = m_link.group(1).strip() if m_link else ""

        lineas_x = [l.strip() for l in (texto_x or "").splitlines() if l.strip()]
        tienda = ""
        titulo = ""
        if lineas_x:
            m_t = re.search(r"Oferta en\s+(.+)$", lineas_x[0])
            tienda = m_t.group(1).strip() if m_t else lineas_x[0].replace("🔥", "").strip()
        if len(lineas_x) >= 2:
            titulo = lineas_x[1][:110]

        precio = 0
        m_p = re.search(r"💰\s*\$([\d\.]+)", texto_x or "")
        if m_p:
            precio = int(m_p.group(1).replace(".", ""))

        precio_lista = precio
        descuento = 0
        m_l = re.search(r"(?:lista|antes)\s*\$([\d\.]+)", texto_x or "", re.I)
        if m_l:
            pl = int(m_l.group(1).replace(".", ""))
            if pl > precio > 0:
                precio_lista = pl
                descuento = round(((pl - precio) / pl) * 100)
        if descuento == 0:
            m_d = re.search(r"-(\d{2})%", plano_norm)
            if m_d:
                descuento = int(m_d.group(1))

        low = plano_norm.lower()
        es_bug = ("posible bug" in low) or ("baja fuerte" in low) or ("error de precio" in low)
        es_target = ("precio objetivo" in low) or ("cumple:" in low) or ("target:" in low)

        reg = {
            "ts": ahora,
            "rubro": rubro,
            "tienda": tienda,
            "titulo": titulo or plano_norm[:90],
            "precio": precio,
            "precio_lista": precio_lista,
            "descuento": descuento,
            "es_bug": es_bug,
            "es_target": es_target,
            "link": link,
        }

        # Mantener ventana liviana de 24h
        previas = []
        if os.path.exists(ruta_log):
            with open(ruta_log, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        obj = json.loads(line)
                        if isinstance(obj, dict) and (ahora - float(obj.get("ts", 0))) < 24 * 3600:
                            previas.append(obj)
                    except Exception:
                        pass
        previas.append(reg)
        tmp = f"{ruta_log}.tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            for obj in previas:
                f.write(json.dumps(obj, ensure_ascii=False) + "\n")
        os.replace(tmp, ruta_log)
    except Exception:
        pass


def _resolver_destino_telegram(topic_env_override=None):
    """Resuelve chat_id (prioriza grupo privado con Topics) y topic_id opcional (message_thread_id)."""
    chat_id = (
        os.environ.get("TELEGRAM_GROUP_CHAT_ID")
        or os.environ.get("TELEGRAM_CHAT_ID")
        or os.environ.get("CHAT_ID")
        or ""
    ).strip()
    raw_topic = (topic_env_override or os.environ.get("TELEGRAM_TOPIC_ID") or "").strip()
    topic_id = int(raw_topic) if raw_topic.isdigit() and int(raw_topic) > 0 else None
    return chat_id, topic_id


_VISTOS_SIEMPRE_LOCK = threading.Lock()
_VISTOS_SIEMPRE_CACHE = None


def _ruta_vistos_siempre_propia() -> str:
    rubro = re.sub(r"[^a-z0-9_]+", "", (os.environ.get("OFERTAS_RUBRO") or "local").strip().lower()) or "local"
    return f"vistos_siempre_{rubro}.jsonl"


def _normalizar_url_clave(u: str) -> str:
    u = html.unescape(u or "").strip()
    base, _, qs = u.partition("#")[0].partition("?")
    keep = []
    if qs:
        for part in qs.split("&"):
            low_p = part.lower()
            if low_p.startswith(("skuid=", "variant=")):
                keep.append(part)
    return (base.rstrip("/").lower() + ("?" + "&".join(keep) if keep else ""))[:260]


def _clave_unica_oferta(mensaje_html: str) -> str:
    m_href = re.search(r"<a\s+href=['\"]([^'\"]+)['\"][^>]*>", mensaje_html or "", re.I)
    if m_href:
        return _normalizar_url_clave(m_href.group(1))
    txt = html.unescape(re.sub(r"<[^>]+>", " ", mensaje_html or ""))
    m_url = re.search(r"https?://[^\s<>'\"]+", txt, re.I)
    if m_url:
        return _normalizar_url_clave(m_url.group(0))
    txt = re.sub(r"\s+", " ", txt).strip().lower()
    return txt[:180]


def _cargar_vistos_siempre() -> set:
    vistos_set = set()
    try:
        for fname in sorted(os.listdir(".")):
            if fname.startswith("vistos_siempre_") and fname.endswith(".jsonl"):
                try:
                    with open(fname, "r", encoding="utf-8", errors="ignore") as f:
                        for line in f:
                            k = line.strip()
                            if k and not k.startswith(("<<<<<<<", "=======", ">>>>>>>")):
                                vistos_set.add(k)
                except Exception:
                    pass
    except Exception:
        pass
    return vistos_set


def marcar_o_verificar_nuevo(mensaje_html: str) -> bool:
    """True si esta oferta nunca salió antes en ningún workflow.
    Cada workflow escribe SOLO su propio vistos_siempre_<rubro>.jsonl (sin conflictos git)
    pero lee TODOS los vistos_siempre_*.jsonl al iniciar. Nunca se borra con reset=true."""
    global _VISTOS_SIEMPRE_CACHE
    clave = _clave_unica_oferta(mensaje_html)
    if not clave:
        return False
    with _VISTOS_SIEMPRE_LOCK:
        if _VISTOS_SIEMPRE_CACHE is None:
            _VISTOS_SIEMPRE_CACHE = _cargar_vistos_siempre()
        if clave in _VISTOS_SIEMPRE_CACHE:
            return False
        _VISTOS_SIEMPRE_CACHE.add(clave)
        ruta = _ruta_vistos_siempre_propia()
        try:
            with open(ruta, "a", encoding="utf-8") as f:
                f.write(clave + "\n")
        except Exception:
            pass
        return True


def enviar_copia_x_telegram(mensaje_html: str, reply_to_message_id=None):
    """Manda un segundo mensaje chiquito con el bloque tocable para copiar en 1 clic, encadenado como reply."""
    token = os.environ.get("TELEGRAM_BOT_TOKEN") or os.environ.get("TELEGRAM_TOKEN") or os.environ.get("BOT_TOKEN")
    chat_id, topic_id = _resolver_destino_telegram()
    if not (token and chat_id):
        return
    texto_x = formatear_para_x(mensaje_html)
    if not texto_x:
        return
    _registrar_oferta_reciente(mensaje_html, texto_x)
    url_msg = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": f"📋 <b>Listo para X:</b>\n<pre>{html.escape(texto_x)}</pre>",
        "parse_mode": "HTML",
        "disable_web_page_preview": True,
    }
    if topic_id is not None:
        payload["message_thread_id"] = topic_id
    if isinstance(reply_to_message_id, int) and not isinstance(reply_to_message_id, bool) and reply_to_message_id > 0:
        payload["reply_to_message_id"] = reply_to_message_id
        payload["allow_sending_without_reply"] = True
    for intento in range(4):
        try:
            r = requests.post(url_msg, data=payload, timeout=12)
            if r.status_code == 200:
                return
            if r.status_code == 429 and intento < 3:
                try:
                    wait_s = int((r.json().get("parameters") or {}).get("retry_after") or 5) + 2
                except Exception:
                    wait_s = 7
                wait_s = min(45, max(2, wait_s))
                print(f"   ⚠️ copia X HTTP 429, esperando {wait_s}s ({intento+1}/4)", flush=True)
                time.sleep(wait_s)
                continue
            print(f"   ⚠️ copia X HTTP {r.status_code}: {r.text[:100]}", flush=True)
            break
        except Exception as e:
            if intento < 3:
                time.sleep(2.0)
                continue
            print(f"   ⚠️ copia X error: {e}", flush=True)
            break


def mejorar_calidad_imagen(url):
    """Sube thumbnails conocidos (Tiendanube, VTEX, Woo, Magento, Shopify) a mayor resolución."""
    if not url or not isinstance(url, str):
        return url
    u = url.strip()
    if u.startswith("//"):
        u = f"https:{u}"
    low = u.lower()
    if "mitiendanube.com" in low or "tiendanube.com" in low:
        return re.sub(r"-\d{2,4}-(?:0|\d{2,4})(\.(?:jpg|jpeg|png|webp))", r"-1024-1024\1", u, flags=re.I)
    if "vteximg.com.br" in low or "vtexassets.com" in low:
        return re.sub(r"(/arquivos/ids/\d+)-\d+-\d+/", r"\1/", u)
    if "wp-content/uploads" in low:
        return re.sub(r"-\d{2,4}x\d{2,4}(?=\.(?:jpg|jpeg|png|webp)(?:\?|$))", "", u, flags=re.I)
    if "/media/catalog/product/cache/" in low:
        return re.sub(r"/media/catalog/product/cache/[a-f0-9]+/", "/media/catalog/product/", u, flags=re.I)
    if "cdn.shopify.com" in low or "/cdn/shop/" in low:
        u = re.sub(r"_(?:small|medium|large|compact|pico|icon|thumb|\d{2,3}x\d{0,3})(\.(?:jpg|jpeg|png|webp))", r"\1", u, flags=re.I)
        u = re.sub(r"([?&]width=)\d{2,3}(?=&|$)", r"\g<1>1200", u)
        return u
    return u


def enviar_telegram_seguro(mensaje, foto=None, intentos=3):
    token = os.environ.get("TELEGRAM_BOT_TOKEN") or os.environ.get("TELEGRAM_TOKEN") or os.environ.get("BOT_TOKEN")
    chat_id, topic_id = _resolver_destino_telegram()

    m_low = (mensaje or "").lower()
    if _es_alerta_provincia_compras(mensaje) and "caba" not in m_low:
        mensaje = mensaje.rstrip() + "\n📍 <i>Envío solo CABA y Bs. As.</i>"
    mensaje_orig = mensaje
    if marcar_o_verificar_nuevo(mensaje_orig):
        mensaje = mensaje.rstrip() + "\n🆕 <i>PRIMERA VEZ VISTO</i>"

    if foto:
        foto = mejorar_calidad_imagen(foto)
    with _telegram_send_lock:
        for i in range(intentos):
            try:
                if foto and not any(bad in str(foto).lower() for bad in (".svg", "star.svg", "image-not-available")):
                    # 1) Intenta usando bot.enviar_telegram si acepta foto=
                    try:
                        res_f = enviar_telegram(mensaje, foto=foto)
                        rid = res_f if (isinstance(res_f, int) and not isinstance(res_f, bool)) else None
                        enviar_copia_x_telegram(mensaje_orig, reply_to_message_id=rid)
                        return True
                    except TypeError:
                        pass

                    # 2) Fallback directo a Telegram API (sendPhoto) igual que tiendas_electro.py
                    if token and chat_id:
                        photo_data = {
                            "chat_id": chat_id,
                            "photo": foto,
                            "caption": mensaje,
                            "parse_mode": "HTML",
                        }
                        if topic_id is not None:
                            photo_data["message_thread_id"] = topic_id
                        r = requests.post(
                            f"https://api.telegram.org/bot{token}/sendPhoto",
                            data=photo_data,
                            timeout=15,
                        )
                        if r.status_code == 200:
                            print("Alerta enviada a Telegram (con foto)!", flush=True)
                            msg_id = None
                            try:
                                if (r.headers.get("content-type") or "").startswith("application/json"):
                                    msg_id = (r.json().get("result") or {}).get("message_id")
                            except Exception:
                                msg_id = None
                            rid = msg_id if (isinstance(msg_id, int) and not isinstance(msg_id, bool)) else None
                            enviar_copia_x_telegram(mensaje_orig, reply_to_message_id=rid)
                            return True
                        if r.status_code == 429 and i < intentos - 1:
                            try:
                                wait_s = int((r.json().get("parameters") or {}).get("retry_after") or 3)
                            except Exception:
                                wait_s = 3
                            wait_s = min(30, max(3, wait_s + 2))
                            print(f"   ⚠️ sendPhoto HTTP 429, esperando {wait_s}s ({i+1}/{intentos})", flush=True)
                            time.sleep(wait_s)
                            continue
                        # 2b) Si Telegram no pudo bajar la URL (hotlink/Cloudflare/sin extensión), probamos bajarla acá y subirla
                        if r.status_code == 400 and "failed to get http url content" in (r.text or "").lower():
                            try:
                                _parsed_f = urllib.parse.urlparse(foto)
                                _hdr_img = {
                                    "User-Agent": HEADERS["User-Agent"],
                                    "Accept": "image/avif,image/webp,image/apng,image/*,*/*;q=0.8",
                                    "Referer": f"{_parsed_f.scheme}://{_parsed_f.netloc}/",
                                }
                                r_img = requests.get(foto, headers=_hdr_img, timeout=10)
                                if r_img.status_code != 200:
                                    try:
                                        from curl_cffi import requests as _cffi_req
                                        r_img = _cffi_req.get(foto, headers=_hdr_img, impersonate="chrome", timeout=12)
                                    except Exception:
                                        pass
                                ctype = (r_img.headers.get("content-type") or "").lower()
                                if r_img.status_code == 200 and r_img.content and ctype.startswith("image/") and "svg" not in ctype:
                                    ext = "png" if "png" in ctype else ("webp" if "webp" in ctype else "jpg")
                                    up_data = {
                                        "chat_id": chat_id,
                                        "caption": mensaje,
                                        "parse_mode": "HTML",
                                    }
                                    if topic_id is not None:
                                        up_data["message_thread_id"] = topic_id
                                    r_up = requests.post(
                                        f"https://api.telegram.org/bot{token}/sendPhoto",
                                        data=up_data,
                                        files={"photo": (f"oferta.{ext}", r_img.content, ctype.split(";")[0])},
                                        timeout=20,
                                    )
                                    if r_up.status_code == 200:
                                        print("Alerta enviada a Telegram (con foto subida)!", flush=True)
                                        msg_id = None
                                        try:
                                            if (r_up.headers.get("content-type") or "").startswith("application/json"):
                                                msg_id = (r_up.json().get("result") or {}).get("message_id")
                                        except Exception:
                                            msg_id = None
                                        rid = msg_id if (isinstance(msg_id, int) and not isinstance(msg_id, bool)) else None
                                        enviar_copia_x_telegram(mensaje_orig, reply_to_message_id=rid)
                                        return True
                                else:
                                    print(f"   ℹ️ Foto inaccesible (HTTP {r_img.status_code}), envío en texto.", flush=True)
                            except Exception:
                                print("   ℹ️ No se pudo descargar foto, envío en texto.", flush=True)
                        else:
                            print(f"   ⚠️ sendPhoto HTTP {r.status_code}: {r.text[:120]}", flush=True)

                # 3) Fallback sin foto
                res_txt = enviar_telegram(mensaje)
                rid = res_txt if (isinstance(res_txt, int) and not isinstance(res_txt, bool)) else None
                enviar_copia_x_telegram(mensaje_orig, reply_to_message_id=rid)
                return True
            except Exception as e:
                if i == intentos - 1:
                    raise
                wait_s = 1.5 * (i + 1)
                if "429" in str(e):
                    wait_s = max(5.0, wait_s)
                    try:
                        resp_e = getattr(e, "response", None)
                        if resp_e is not None:
                            ra = int((resp_e.json().get("parameters") or {}).get("retry_after") or 0)
                            if ra > 0:
                                wait_s = min(30.0, float(ra) + 2.0)
                    except Exception:
                        pass
                print(f"   ⚠️ Retry Telegram ({i+1}/{intentos}): {e}", flush=True)
                time.sleep(wait_s)
    return False


HEADERS_WEB = {
    "User-Agent": HEADERS["User-Agent"],
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "es-AR,es;q=0.9",
}

# ==============================================================================
# CONFIGURACIÓN HARDGAMERS (Hardware / Periféricos / Redes)
# ==============================================================================
HG_PAUSA_REQ = 2.0
HG_MAX_ALERTAS = 40
HG_MAX_POR_FAMILIA = 3
HG_CAIDA_HISTORIAL = 0.82
HG_MAX_BLOQUEOS = 3

HG_BUSQUEDAS = [
    ("nvme 512gb", 125_000, "NVMe 512GB <= $125k"),
    ("nvme 1tb", 250_000, "NVMe 1TB <= $250k"),
    ("nvme 2tb", 420_000, "NVMe 2TB <= $420k"),
    ("ssd 120gb", 32_000, "SSD SATA 120-128GB <= $32k"),
    ("ssd 128gb", 32_000, "SSD SATA 120-128GB <= $32k"),
    ("ssd 480gb", 70_000, "SSD SATA 480-512GB <= $70k"),
    ("ssd 512gb", 102_000, "SSD SATA 512GB <= $102k"),
    ("ssd 1tb", 120_000, "SSD SATA 1TB <= $120k"),
    ("ddr4 16gb", 200_000, "RAM DIMM DDR4 16GB <= $200k"),
    ("ddr5 8gb", 220_000, "RAM DIMM DDR5 8GB <= $220k"),
    ("ddr5 16gb", 400_000, "RAM DIMM DDR5 16GB <= $400k"),
    ("sodimm ddr4 8gb", 80_000, "RAM SO-DIMM DDR4 8GB <= $80k"),
    ("sodimm ddr4 16gb", 150_000, "RAM SO-DIMM DDR4 16GB <= $150k"),
    ("sodimm ddr5 16gb", 280_000, "RAM SO-DIMM DDR5 16GB <= $280k"),
    ("mother b550", 160_000, "Motherboard AM4 B550 <= $160k"),
    ("mother b650", 230_000, "Motherboard AM5 B650 <= $230k"),
    ("mother x670", 325_000, "Motherboard AM5 X670 <= $325k"),
    ("mother x870", 382_000, "Motherboard AM5 X870 <= $382k"),
    ("mother b760", 141_999, "Motherboard Intel B760 < $142k"),
    ("mother z790", 360_000, "Motherboard Intel Z790 <= $360k"),
    ("mother b860", 280_000, "Motherboard Intel B860 <= $280k"),
    ("ryzen 3 3200g", 85_000, "CPU Ryzen 3 3200G <= $85k"),
    ("ryzen 5 3400g", 110_000, "CPU Ryzen 5 3400G <= $110k"),
    ("ryzen 5 3500x", 105_000, "CPU Ryzen 5 3500X <= $105k"),
    ("ryzen 5 4500", 115_000, "CPU Ryzen 5 4500 <= $115k"),
    ("ryzen 5 5500", 145_000, "CPU Ryzen 5 5500 <= $145k"),
    ("ryzen 5 4600g", 150_000, "CPU Ryzen 5 4600G <= $150k"),
    ("ryzen 5 5600g", 195_000, "CPU Ryzen 5 5600G/GT <= $195k"),
    ("ryzen 5 5600", 225_000, "CPU Ryzen 5 5600/5600X <= $225k"),
    ("ryzen 7 5700x", 245_000, "CPU Ryzen 7 5700X <= $245k"),
    ("ryzen 5 7500f", 255_000, "CPU Ryzen 5 7500F <= $255k"),
    ("ryzen 5 7600", 310_000, "CPU Ryzen 5 7600/7600X <= $310k"),
    ("ryzen 7 5700x3d", 360_000, "CPU Ryzen 7 5700X3D <= $360k"),
    ("ryzen 7 7700", 390_000, "CPU Ryzen 7 7700/7700X <= $390k"),
    ("ryzen 7 7800x3d", 607_999, "CPU Ryzen 7 7800X3D < $608k"),
    ("ryzen 7 9800x3d", 680_000, "CPU Ryzen 7 9800X3D <= $680k"),
    ("i3 12100f", 135_000, "CPU Intel i3-12100F <= $135k"),
    ("i3 13100f", 158_000, "CPU Intel i3-13100F <= $158k"),
    ("i5 12400f", 195_000, "CPU Intel i5-12400F <= $195k"),
    ("i5 13400f", 265_000, "CPU Intel i5-13400F <= $265k"),
    ("i5 14400f", 295_000, "CPU Intel i5-14400F <= $295k"),
    ("i5 14600k", 420_000, "CPU Intel i5-14600K <= $420k"),
    ("i7 14700k", 590_000, "CPU Intel i7-14700K <= $590k"),
    ("ultra 5 245k", 450_000, "CPU Intel Core Ultra 5 245K <= $450k"),
    ("rx 6600", 370_000, "GPU Radeon RX 6600 <= $370k"),
    ("rx 7600", 460_000, "GPU Radeon RX 7600 <= $460k"),
    ("rx 9050", 600_000, "GPU Radeon RX 9050 <= $600k"),
    ("rx 9060", 800_000, "GPU Radeon RX 9060 <= $800k"),
    ("rx 9060 xt", 850_000, "GPU Radeon RX 9060 XT <= $850k"),
    ("rx 9060 xt 8gb", 899_999, "GPU Radeon RX 9060 XT 8GB < $900k"),
    ("rx 7700 xt", 690_000, "GPU Radeon RX 7700 XT <= $690k"),
    ("rx 7800 xt", 840_000, "GPU Radeon RX 7800 XT <= $840k"),
    ("rx 9070", 1_200_000, "GPU Radeon RX 9070 <= $1.2M"),
    ("rx 9070 gre", 1_199_999, "GPU Radeon RX 9070 GRE < $1.2M"),
    ("rx 9070 xt", 1_500_000, "GPU Radeon RX 9070 XT <= $1.5M"),
    ("rtx 4060", 510_000, "GPU GeForce RTX 4060 <= $510k"),
    ("rtx 4060 ti", 660_000, "GPU GeForce RTX 4060 Ti <= $660k"),
    ("rtx 5060", 910_000, "GPU GeForce RTX 5060 <= $910k"),
    ("rtx 5060 ti", 1_000_000, "GPU GeForce RTX 5060 Ti 8GB <= $1M"),
    ("rtx 5060 ti 16gb", 1_400_000, "GPU GeForce RTX 5060 Ti 16GB <= $1.4M"),
    ("rtx 4070", 880_000, "GPU GeForce RTX 4070 <= $880k"),
    ("rtx 4070 super", 990_000, "GPU GeForce RTX 4070 Super <= $990k"),
    ("rtx 5070", 1_500_000, "GPU GeForce RTX 5070 <= $1.5M"),
    ("rtx 5070 ti", 2_200_000, "GPU GeForce RTX 5070 Ti <= $2.2M"),
    ("rtx 5080", 2_900_000, "GPU GeForce RTX 5080 <= $2.9M"),
    ("rtx 5090", 4_200_000, "GPU GeForce RTX 5090 <= $4.2M"),
    ("ryzen 9 9950x", 850_000, "CPU Ryzen 9 9950X <= $850k"),
    ("ryzen 9 9900x", 620_000, "CPU Ryzen 9 9900X <= $620k"),
    ("ryzen 9 7950x3d", 850_000, "CPU Ryzen 9 7950X3D <= $850k"),
    ("ultra 7 265k", 680_000, "CPU Intel Core Ultra 7 265K <= $680k"),
    ("i9 14900k", 680_000, "CPU Intel i9-14900K <= $680k"),
    ("ddr5 32gb", 650_000, "RAM DDR5 32GB <= $650k"),
    ("ddr4 32gb", 320_000, "RAM DDR4 32GB <= $320k"),
    ("nvme 4tb", 680_000, "NVMe 4TB <= $680k"),
    ("monitor oled", 950_000, "Monitor OLED/QD-OLED <= $950k"),
    ("monitor ultrawide 34", 480_000, "Monitor Ultrawide 34\" <= $480k"),
    ("monitor qhd", 259_999, "Monitor QHD/2K < $260k"),
    ("monitor 2k", 259_999, "Monitor QHD/2K < $260k"),
    ("monitor 4k", 399_999, "Monitor 4K < $400k"),
    ("monitor 180hz", 174_999, "Monitor 180Hz-239Hz < $175k"),
    ("monitor 240hz", 204_999, "Monitor 240Hz-309Hz < $205k"),
    ("monitor 280hz", 204_999, "Monitor 240Hz-309Hz < $205k"),
    ("monitor 300hz", 204_999, "Monitor 240Hz-309Hz < $205k"),
    ("monitor 320hz", 274_999, "Monitor >310Hz < $275k"),
    ("monitor 360hz", 274_999, "Monitor >310Hz < $275k"),
    ("monitor 24", 84_999, "Monitor 24\" < $85k"),
    ("monitor 22", 69_999, "Monitor 21\"-22\" < $70k"),
    ("monitor 19", 54_999, "Monitor <=20\" < $55k"),
    ("fuente 80 plus white", 49_999, "Fuente 80 Plus White < $50k"),
    ("fuente 80 plus bronze", 59_000, "Fuente 80 Plus Bronze <= $59k"),
    ("fuente 80 plus silver", 62_000, "Fuente 80 Plus Silver <= $62k"),
    ("fuente 80 plus gold", 90_000, "Fuente 80 Plus Gold <= $90k"),
    ("fuente full modular", 101_500, "Fuente Full Modular <= $101.5k"),
    ("watercooling", 70_500, "Watercooling <= $70.5k"),
    ("refrigeracion liquida", 70_000, "Watercooling <= $70k"),
    ("gabinete mesh", 65_000, "Gabinete Mesh + Fans <= $65k"),
    ("teclado mecanico", 26_000, "Teclado mecánico <= $26k"),
    ("teclado magnetico", 45_000, "Teclado magnético <= $45k"),
    ("mouse 3395se", 35_000, "Mouse PAW3395SE <= $35k"),
    ("mouse 3395", 50_000, "Mouse PAW3395 <= $50k"),
    ("mouse 3950", 100_000, "Mouse PAW3950/3955 <= $100k"),
    ("mouse 3955", 100_000, "Mouse PAW3950/3955 <= $100k"),
    ("joystick hall effect", 40_000, "Joystick Hall Effect <= $40k"),
    ("gamepad hall effect", 40_000, "Joystick Hall Effect <= $40k"),
    ("silla gamer", 80_000, "Silla gamer <= $80k"),
    ("mousepad xxl", 8_000, "Mousepad XXL <= $8k"),
    ("mouse pad xxl", 8_000, "Mousepad XXL <= $8k"),
    ("router ax1500", 42_000, "Router Wi-Fi 6 AX1500/1800 <= $42k"),
    ("router ax1800", 42_000, "Router Wi-Fi 6 AX1500/1800 <= $42k"),
    ("router ax3000", 75_000, "Router Wi-Fi 6 AX3000+ <= $75k"),
]

HG_EXCLUIR = (
    "cable", "adaptador", "soporte", "cooler", "disipador",
    "ventilador", "fan", "repuesto", "funda",
    "pad", "mousepad", "keycap", "switch", "pasta termica", "pasta térmica",
    "caddy", "enclosure", "carry disk", "pc armada", "pc gamer", "equipo armado",
    "combo actualizacion", "combo actualización", "notebook", "laptop",
)

HG_PERMITIDAS = {
    "gabinete": {"fan", "cooler", "ventilador"},
    "teclado": {"switch", "keycap", "cable"},
    "mouse": {"cable"},
    "mousepad": {"pad", "mousepad"},
    "mouse pad": {"pad", "mousepad"},
    "ryzen": {"cooler", "disipador", "fan"},
    "i3 ": {"cooler", "disipador", "fan"},
    "i5 ": {"cooler", "disipador", "fan"},
    "i7 ": {"cooler", "disipador", "fan"},
    "ultra ": {"cooler", "disipador", "fan"},
    "nvme": {"disipador"},
    "sodimm": {"notebook", "laptop"},
    "monitor": {"soporte"},
    "watercooling": {"cooler", "ventilador", "fan"},
    "refrigeracion": {"cooler", "ventilador", "fan"},
}

PALABRAS_SODIMM = ("sodimm", "so-dimm", "so dimm", "notebook", "laptop")

PALABRAS_CONSTRUCCION_EASY = (
    "ceramica", "cerámica", "porcelanato", "ladrillo", "ladrillo vidrio",
    "placa antihumedad", "trabavolante", "membrana", "revestimiento",
    "cemento", "cal ", "arena ", "malla sima", "caño ", "cano ",
    "durlock", "yeso", "pegamento", "pastina", "fragua", "esmalte sintetico",
)

PALABRAS_BLANQUERIA = (
    "sabana", "sábana", "acolchado", "edredon", "edredón", "cubrecama",
    "frazada", "mantel", "almohada", "juego de sábanas", "juego de sabanas",
)

PALABRAS_TRIMMERS = (
    "trimmer", "patillera", "maquina de corte", "máquina de corte", "clipper",
    "cortadora de pelo", "cortapelo", "corta pelo", "cortadora de barba",
    "cortabarba", "corta barba", "maquina de cortar pelo", "máquina de cortar pelo",
    "cortadora profesional", "barbero", "shaver", "afeitadora", "cortacabello",
    "wmark", "kemei", "vgr",
)

MARCAS_TRIMMER_TOP = (
    "philips", "oneblade", "braun", "wahl", "babyliss", "andis",
    "remington", "panasonic", "oster", "gillette", "rowenta", "xiaomi",
)

PALABRAS_ESMALTES_UNAS = (
    "esmalte", "esmaltes", "semipermanente", "manicura", "manicuría",
    "uñas", "unas", "gel on off", "cabina uv", "cabina led",
)

PALABRAS_BANDAS_FITNESS = (
    "tubo de resistencia", "tiraband", "banda elastica", "banda elástica",
    "banda de resistencia", "bandas de resistencia", "liga de resistencia",
)

PALABRAS_PARLANTE_TORRE = (
    "torre", "tower", "bafle",
)

MARCAS_COLECCIONABLES = (
    "funko", "bandai", "banpresto", "tamashii", "sh figuarts", "s.h.figuarts",
    "mcfarlane", "iron studios", "blokees", "good smile", "nendoroid", "figma",
    "sega", "hasbro", "marvel legends", "black series", "mezco", "hot toys",
    "medicom", "mafex", "zd toys", "neca", "mattel", "lego",
)

MARCAS_AUTOS_ESCALA = (
    "hot wheels", "majorette", "bburago", "maisto", "greenlight", "jada toys",
    "matchbox", "minigt", "mini gt", "tarmac", "kaido house",
)

PALABRAS_EXCLUIR_COLECCIONABLES = (
    "bootleg", "replica", "réplica", "alternativo", "impreso 3d", "impresion 3d",
    "impresión 3d", "generico", "genérico", "sin caja", "imitacion", "imitación",
)

PALABRAS_PERFUMES = (
    "perfume", "fragancia", "eau de parfum", "eau de toilette", "edp", "edt",
    "elixir", "parfum", "eau de cologne",
)

PALABRAS_RUIDO_QUERY_PERFUME = {
    "edt", "edp", "eau", "de", "toilette", "parfum", "cologne", "spray",
    "vaporizador", "vap", "vapo", "hombre", "mujer", "unisex", "pour", "homme",
    "femme", "men", "women", "ml", "100ml", "50ml", "30ml", "200ml", "150ml",
    "75ml", "90ml", "80ml", "60ml", "125ml", "perfume", "fragancia",
}

MARCAS_PERFUMES_TOP = (
    "dior", "chanel", "carolina herrera", "paco rabanne", "rabanne",
    "jean paul gaultier", "lancome", "lancôme", "yves saint laurent", "ysl",
    "giorgio armani", "armani", "givenchy", "versace", "hugo boss",
    "calvin klein", "kenzo", "moschino", "guerlain", "tom ford", "mugler",
    "dolce & gabbana", "dolce gabbana", "burberry", "bvlgari", "bulgari",
    "loewe", "valentino", "prada", "narciso rodriguez", "azzaro",
    "issey miyake", "montblanc", "antonio banderas", "nina ricci", "chloe",
    "chloé", "hermes", "hermès", "creed", "acqua di parma",
)

MARCAS_SKINCARE_TOP = (
    "la roche", "la roche-posay", "vichy", "eucerin", "cerave", "isdin",
    "bioderma", "avene", "avène", "cetaphil", "neutrogena", "dermaglos",
    "dermaglós", "lidherma", "idraet", "acf", "the ordinary", "kiehl",
    "clinique", "estee lauder", "estée lauder", "shiseido", "uriage", "svr",
    "martiderm", "sesderma", "filorga", "biotherm", "clarins",
)

PALABRAS_SKINCARE_FACIAL = (
    "serum", "sérum", "protector solar", "fotoprotector", "crema facial",
    "crema hidratante", "crema antiage", "antiage", "anti-age",
    "contorno de ojos", "retinol", "acido hialuronico", "ácido hialurónico",
    "vitamina c", "niacinamida", "agua micelar", "limpiador facial",
    "gel de limpieza",
)

PALABRAS_CAPILAR_COMUN = (
    "hair food", "mascarilla capilar", "baño de crema", "bano de crema",
    "crema para peinar", "crema de peinar", "ampolla capilar", "oleo capilar",
    "óleo capilar", "tintura", "matizador", "fructis", "elvive", "pantene",
    "sedal", "dove", "tresemme", "tresemmé", "head & shoulders",
)

MARCAS_CALZADO_TOP = (
    "nike", "adidas", "puma", "under armour", "asics", "new balance",
    "saucony", "hoka", "mizuno", "salomon", "jordan", "on running",
)

PALABRAS_CALZADO = (
    "zapatilla", "botin", "botín", "ojota", "sandalia", "calzado", "borcego", "bota",
)

PALABRAS_ROPA_ACCESORIOS = (
    "gorra", "media", "medias", "soquete", "remera", "camiseta", "musculosa",
    "short", "bermuda", "buzo", "campera", "pantalon", "pantalón", "calza",
    "jogging", "mochila", "bolso", "riñonera", "guante", "pelota", "chomba",
    "sweater", "pullover", "jean", "conjunto", "blazer", "saco", "camisa", "blusa",
)

PALABRAS_NINOS = (
    "niño", "nino", "niños", "ninos", "niña", "nina", "niñas", "ninas",
    "junior", "jr", "juvenil", "juveniles", "kids", "kid", "infantil",
    "infantiles", "bebe", "bebé", "bebes", "bebés", "toddler", "escolar",
)

TIENDAS_SUPERMERCADO = {
    "Carrefour", "Jumbo", "Disco", "Vea", "Día", "MasOnline", "Toledo",
    "Comodín",
}

PALABRAS_NO_COMESTIBLE_SUPER = (
    "tv", "smart tv", "televisor", "heladera", "freezer", "lavarropas",
    "lavasecarropas", "secarropas", "aire acondicionado", "split", "ventilador",
    "microondas", "horno", "freidora", "airfryer", "cafetera", "licuadora",
    "mixer", "batidora", "pava", "aspiradora", "tostadora", "plancha",
    "notebook", "laptop", "tablet", "celular", "smartphone", "monitor",
    "auricular", "parlante", "smartwatch", "consola", "playstation", "xbox",
    "nintendo", "joystick", "bicicleta", "monopatin", "monopatín", "colchon",
    "colchón", "sommier", "taladro", "amoladora", "hidrolavadora",
    "impresora", "router", "ssd", "disco externo", "pañal", "panal", "pañales",
)

PALABRAS_CONSUMO_SUPER = (
    "jabon liquido", "jabón líquido", "jabon en polvo", "jabón en polvo",
    "suavizante", "detergente", "lavandina", "limpiador", "desodorante de ambiente",
    "papel higienico", "papel higiénico", "rollo de cocina", "shampoo", "acondicionador",
    "dentifrico", "dentífrico", "pasta dental", "desodorante", "antitranspirante",
    "yerba", "cafe", "café", "azucar", "azúcar", "arroz", "fideo", "fideos",
    "aceite", "harina", "galletita", "galletitas", "alfajor", "chocolate",
    "cerveza", "vino", "gaseosa", "agua mineral", "leche", "queso", "yogur",
    "atun", "atún", "salsa", "pure de tomate", "puré de tomate", "snack", "papas fritas",
    "mani", "maní", "cereal", "cereales", "granola", "noodles", "sopa", "repelente",
)

REGLAS_NOTEBOOK_MAX = {
    "celeron": 300_000, "pentium": 300_000, "athlon": 300_000,
    "n4020": 300_000, "n4500": 300_000, "n100": 300_000,
    "core i3": 650_000, "i3-": 650_000, "ryzen 3": 650_000, "r3-": 650_000,
    "ryzen 5": 900_000, "r5-": 900_000, "core i5": 1_000_000, "i5-": 1_000_000,
    "core i7": 1_200_000, "i7-": 1_200_000, "ryzen 7": 1_200_000, "r7-": 1_200_000,
}

BUENOS_PROCESADORES_CELU_TABLET = (
    "snapdragon", "dimensity", "exynos", "tensor", "bionic",
    "a14", "a15", "a16", "a17", "a18", "m1", "m2", "m3", "m4", "helio g99",
)

MARCAS_TABLET_TOP = (
    "samsung", "galaxy tab", "lenovo", "xiaomi", "redmi pad", "poco pad",
    "ipad", "apple", "motorola", "moto tab", "tcl", "huawei",
)

TIENDAS_VTEX = [
    {"nombre": "Frávega", "url": "https://www.fravega.com", "grupo": "fravega", "rubro": "electro", "escanear": False},
    {"nombre": "Cetrogar", "url": "https://www.cetrogar.com.ar", "grupo": "cetrogar", "rubro": "electro", "escanear": True},
    {"nombre": "Naldo", "url": "https://www.naldo.com.ar", "grupo": "naldo", "rubro": "electro", "escanear": True},
    {"nombre": "On City", "url": "https://www.oncity.com", "grupo": "oncity", "rubro": "electro", "escanear": True},
    {"nombre": "Pardo", "url": "https://www.pardo.com.ar", "grupo": "pardo", "rubro": "electro", "escanear": True},
    {"nombre": "Castillo", "url": "https://www.castillo.com.ar", "grupo": "castillo", "rubro": "electro", "escanear": True},
    {"nombre": "Maxihogar", "url": "https://www.maxihogar.com.ar", "grupo": "maxihogar", "rubro": "electro", "escanear": True},
    {"nombre": "Coppel", "url": "https://www.coppel.com.ar", "grupo": "coppel", "rubro": "electro", "escanear": True},
    {"nombre": "Carrefour", "url": "https://www.carrefour.com.ar", "grupo": "carrefour", "rubro": "electro", "escanear": True},
    {"nombre": "Easy", "url": "https://www.easy.com.ar", "grupo": "cencosud_easy", "rubro": "electro", "escanear": True},
    {"nombre": "MasOnline", "url": "https://www.masonline.com.ar", "grupo": "masonline", "rubro": "electro", "escanear": True},
    {"nombre": "Jumbo", "url": "https://www.jumbo.com.ar", "grupo": "cencosud_super", "rubro": "electro", "escanear": True},
    {"nombre": "Disco", "url": "https://www.disco.com.ar", "grupo": "cencosud_super", "rubro": "electro", "escanear": True},
    {"nombre": "Vea", "url": "https://www.vea.com.ar", "grupo": "cencosud_super", "rubro": "electro", "escanear": True},
    {"nombre": "Día", "url": "https://diaonline.supermercadosdia.com.ar", "grupo": "dia", "rubro": "electro", "escanear": True},
    {"nombre": "Toledo", "url": "https://www.toledodigital.com.ar", "grupo": "toledo", "rubro": "electro", "escanear": False},
    {"nombre": "Provincia Compras", "url": "https://www.provinciacompras.com.ar", "grupo": "provinciacompras", "rubro": "electro", "escanear": True},
    {"nombre": "Yuhmak", "url": "https://www.yuhmak.com", "grupo": "yuhmak", "rubro": "electro", "escanear": True},
    {"nombre": "Samsung Store", "url": "https://shop.samsung.com/ar", "grupo": "samsung", "rubro": "electro", "escanear": True},
    {"nombre": "Sony Store", "url": "https://store.sony.com.ar", "grupo": "sony", "rubro": "electro", "escanear": True},
    {"nombre": "Tienda LG", "url": "https://shop.lg.com.ar", "grupo": "lg", "rubro": "electro", "escanear": True},
    {"nombre": "Style Store", "url": "https://www.stylestore.com.ar", "grupo": "stylestore", "rubro": "deportes", "escanear": True},
    {"nombre": "Tecnocompro", "url": "https://www.tecnocompro.com", "grupo": "tecnocompro", "rubro": "electro", "escanear": True},
    {"nombre": "Motorola", "url": "https://www.motorola.com.ar", "grupo": "motorola", "rubro": "electro", "escanear": True},
    {"nombre": "Liliana", "url": "https://www.liliana.com.ar", "grupo": "liliana", "rubro": "electro", "escanear": True},
    {"nombre": "Oster", "url": "https://www.osterargentina.com", "grupo": "oster", "rubro": "electro", "escanear": True},
    {"nombre": "Whirlpool", "url": "https://www.whirlpool.com.ar", "grupo": "whirlpool", "rubro": "electro", "escanear": True},
    {"nombre": "Arredo", "url": "https://www.arredo.com.ar", "grupo": "arredo", "rubro": "electro", "escanear": True},
    {"nombre": "La Cardeuse", "url": "https://www.lacardeuse.com.ar", "grupo": "lacardeuse", "rubro": "electro", "escanear": True},
    {"nombre": "Simmons AR", "url": "https://www.simmons.com.ar", "grupo": "simmons", "rubro": "electro", "escanear": True},
    {"nombre": "BGH", "url": "https://www.bgh.com.ar", "grupo": "bgh", "rubro": "electro", "escanear": True},
    {"nombre": "Electrolux", "url": "https://www.tienda.electrolux.com.ar", "grupo": "electrolux", "rubro": "electro", "escanear": True},
    {"nombre": "Sporting", "url": "https://www.sporting.com.ar", "grupo": "sporting", "rubro": "deportes", "escanear": True},
    {"nombre": "Woker", "url": "https://www.wokerbysporting.com.ar", "grupo": "sporting", "rubro": "deportes", "escanear": True},
    {"nombre": "Paco García", "url": "https://www.pacogarcia.com.ar", "grupo": "pacogarcia", "rubro": "deportes", "escanear": True},
    {"nombre": "Sportotal", "url": "https://www.sportotal.com.ar", "grupo": "sportotal", "rubro": "deportes", "escanear": True},
    {"nombre": "Rossetti", "url": "https://www.rossettideportes.com", "grupo": "rossetti", "rubro": "deportes", "escanear": True, "max_alertas": 5},
    {"nombre": "Dash", "url": "https://www.tiendadash.com.ar", "grupo": "dash", "rubro": "deportes", "escanear": True},
    {"nombre": "Grid", "url": "https://www.grid.com.ar", "grupo": "grid", "rubro": "deportes", "escanear": True},
    {"nombre": "Newsport", "url": "https://www.newsport.com.ar", "grupo": "newsport", "rubro": "deportes", "escanear": True},
    {"nombre": "Vallejo Calzados", "url": "https://www.vallejocalzados.com.ar", "grupo": "vallejo", "rubro": "deportes", "escanear": True, "max_alertas": 2},
    {"nombre": "Sportline", "url": "https://www.sportline.com.ar", "grupo": "sportline", "rubro": "deportes", "escanear": True},
    {"nombre": "Seven Sport", "url": "https://www.sevensport.com.ar", "grupo": "sevensport", "rubro": "deportes", "escanear": True},
    {"nombre": "ShowSport", "url": "https://www.showsport.com.ar", "grupo": "showsport", "rubro": "deportes", "escanear": True},
    {"nombre": "Under Armour", "url": "https://www.underarmour.com.ar", "grupo": "underarmour", "rubro": "deportes", "escanear": True},
    {"nombre": "Fila", "url": "https://www.fila.com.ar", "grupo": "fila", "rubro": "deportes", "escanear": True},
    {"nombre": "Topper", "url": "https://www.topper.com.ar", "grupo": "topper", "rubro": "deportes", "escanear": True},
    {"nombre": "Levi's", "url": "https://www.levi.com.ar", "grupo": "levis", "rubro": "deportes", "escanear": True},
    {"nombre": "La Martina", "url": "https://www.lamartina.com.ar", "grupo": "lamartina", "rubro": "deportes", "escanear": True},
    {"nombre": "Batistella", "url": "https://www.batistella.com.ar", "grupo": "batistella", "rubro": "deportes", "escanear": True},
    {"nombre": "Megasports", "url": "https://www.megasports.com.ar", "grupo": "megasports", "rubro": "deportes", "escanear": True},
    {"nombre": "Chelsea", "url": "https://www.chelsea.com.ar", "grupo": "chelsea", "rubro": "deportes", "escanear": True},
    {"nombre": "Juleriaque", "url": "https://www.juleriaque.com.ar", "grupo": "juleriaque", "rubro": "perfumeria", "escanear": True},
    {"nombre": "Fiorani", "url": "https://www.fiorani.com", "grupo": "fiorani", "rubro": "perfumeria", "escanear": True},
    {"nombre": "Perfumerías Rouge", "url": "https://www.perfumeriasrouge.com", "grupo": "rouge", "rubro": "perfumeria", "escanear": True},
    {"nombre": "Beauty 24", "url": "https://www.beauty24.com.ar", "grupo": "beauty24", "rubro": "perfumeria", "escanear": True},
    {"nombre": "Simplicity", "url": "https://www.simplicity.com.ar", "grupo": "farmacity_grp", "rubro": "perfumeria", "escanear": True},
    {"nombre": "Get The Look", "url": "https://www.getthelook.com.ar", "grupo": "farmacity_grp", "rubro": "perfumeria", "escanear": True},
    {"nombre": "Farmacity", "url": "https://www.farmacity.com", "grupo": "farmacity_grp", "rubro": "perfumeria", "escanear": True},
    {"nombre": "Farmaonline", "url": "https://www.farmaonline.com", "grupo": "farmaonline", "rubro": "perfumeria", "escanear": True},
    {"nombre": "Farmaplus", "url": "https://www.farmaplus.com.ar", "grupo": "farmaplus", "rubro": "perfumeria", "escanear": True},
    {"nombre": "Farmalife", "url": "https://www.farmalife.com.ar", "grupo": "farmalife", "rubro": "perfumeria", "escanear": True},
    {"nombre": "Farmacias del Pueblo", "url": "https://www.farmaciasdelpueblo.com.ar", "grupo": "farmaciasdelpueblo", "rubro": "perfumeria", "escanear": True},
    {"nombre": "Pigmento", "url": "https://www.perfumeriaspigmento.com.ar", "grupo": "pigmento", "rubro": "perfumeria", "escanear": True},
    {"nombre": "Las Margaritas", "url": "https://www.lasmargaritas.com.ar", "grupo": "lasmargaritas", "rubro": "perfumeria", "escanear": True},
    {"nombre": "El Mundo del Juguete", "url": "https://www.elmundodeljuguete.com.ar", "grupo": "elmundodeljuguete", "rubro": "jugueteria", "escanear": True},
    {"nombre": "Cebra", "url": "https://www.cebra.com.ar", "grupo": "cebra", "rubro": "jugueteria", "escanear": True},
    {"nombre": "Bonafide", "url": "https://www.bonafide.com.ar", "grupo": "bonafide", "rubro": "bebidas_cafe", "escanear": True},
    {"nombre": "XL Extra Large", "url": "https://www.xlshop.com.ar", "grupo": "xlshop", "rubro": "accesorios", "escanear": True},
    {"nombre": "Randers", "url": "https://www.randers.com.ar", "grupo": "randers", "rubro": "varios", "escanear": True},
    {"nombre": "Piñata", "url": "https://www.pinata.com.ar", "grupo": "pinata", "rubro": "bazar", "escanear": True},
    {"nombre": "Scandinavian", "url": "https://www.scandinavian.com.ar", "grupo": "scandinavian", "rubro": "outdoor", "escanear": True},
    {"nombre": "Kel Ediciones", "url": "https://www.kelediciones.com", "grupo": "kelediciones", "rubro": "libreria", "escanear": True},
    {"nombre": "SBS Librería Internacional", "url": "https://www.sbs.com.ar", "grupo": "sbs", "rubro": "libreria", "escanear": True},
    {"nombre": "Natural Life", "url": "https://www.natural-life.com.ar", "grupo": "naturallife", "rubro": "varios", "escanear": True},
    {"nombre": "Norauto AR", "url": "https://www.norauto.com.ar", "grupo": "norauto", "rubro": "varios", "escanear": True},
    {"nombre": "Daytona", "url": "https://www.daytona.com.ar", "grupo": "daytona", "rubro": "varios", "escanear": True},
    {"nombre": "LS2 921", "url": "https://ls2.921.com.ar", "grupo": "ls2_921", "rubro": "varios", "escanear": True},
    {"nombre": "Blaisten", "url": "https://www.blaisten.com.ar", "grupo": "blaisten", "rubro": "varios", "escanear": True},
    {"nombre": "Prestigio", "url": "https://www.prestigio.com.ar", "grupo": "prestigio", "rubro": "varios", "escanear": True},

    # --- NUEVAS: FILTRO ESTÁNDAR (HTTP 206) ---
    {"nombre": "Shop Gallery", "url": "https://www.shopgallery.com", "grupo": "shopgallery", "rubro": "perfumeria", "escanear": True},
    {"nombre": "Comodín", "url": "https://www.comodinencasa.com.ar", "grupo": "comodin", "rubro": "electro", "escanear": True},
    {"nombre": "Puppis", "url": "https://www.puppis.com.ar", "grupo": "puppis", "rubro": "electro", "escanear": True},
    {"nombre": "Authogar", "url": "https://www.authogar.com", "grupo": "authogar", "rubro": "electro", "escanear": True},
    {"nombre": "Saturno Hogar", "url": "https://www.saturnohogar.com.ar", "grupo": "saturnohogar", "rubro": "electro", "escanear": True},
    {"nombre": "Gafa", "url": "https://www.gafa.com.ar", "grupo": "gafa", "rubro": "electro", "escanear": True},
    {"nombre": "Smartlife", "url": "https://www.smartlife.com.ar", "grupo": "smartlife", "rubro": "electro", "escanear": True},
    {"nombre": "Exo", "url": "https://www.tiendaexo.com", "grupo": "exo", "rubro": "electro", "escanear": True},
    {"nombre": "Tramontina", "url": "https://www.tramontina.com.ar", "grupo": "tramontina", "rubro": "electro", "escanear": True},
    {"nombre": "Asics", "url": "https://www.asics.com.ar", "grupo": "asics", "rubro": "deportes", "escanear": False},  # 0 stock en todo el catálogo VTEX AR
    {"nombre": "Redsport", "url": "https://www.redsportonline.com.ar", "grupo": "redsport", "rubro": "deportes", "escanear": True},
    {"nombre": "Ricky Sarkany", "url": "https://www.rickysarkany.com", "grupo": "rickysarkany", "rubro": "deportes", "escanear": True},
    {"nombre": "Viamo", "url": "https://www.viamo.com", "grupo": "viamo", "rubro": "deportes", "escanear": True},
    {"nombre": "Philips Store AR", "url": "https://www.tienda.philips.com.ar", "grupo": "philips", "rubro": "electro", "escanear": True},

    # --- NUEVAS: FILTRO EXAGERADO (>=75% OFF / SOLO BUGS) ---
    {"nombre": "47 Street", "url": "https://www.47street.com.ar", "grupo": "47street", "rubro": "deportes", "escanear": True},
    {"nombre": "Mimo", "url": "https://www.mimo.com.ar", "grupo": "mimo", "rubro": "deportes", "escanear": True},
    {"nombre": "Portsaid", "url": "https://www.portsaid.com.ar", "grupo": "portsaid", "rubro": "deportes", "escanear": True},
    {"nombre": "Ayres", "url": "https://www.ayres.com.ar", "grupo": "ayres", "rubro": "deportes", "escanear": True},
    {"nombre": "Cuesta Blanca", "url": "https://www.cuestablanca.com", "grupo": "cuestablanca", "rubro": "deportes", "escanear": True},
    {"nombre": "Tommy Hilfiger", "url": "https://ar.tommy.com", "grupo": "tommy", "rubro": "deportes", "escanear": True},
    {"nombre": "Legacy", "url": "https://www.legacy.com.ar", "grupo": "legacy", "rubro": "deportes", "escanear": True},
    {"nombre": "Tascani", "url": "https://www.tascani.com.ar", "grupo": "tascani", "rubro": "deportes", "escanear": True, "max_alertas": 2},
    {"nombre": "Equus", "url": "https://www.equus.com.ar", "grupo": "equus", "rubro": "deportes", "escanear": True},
    {"nombre": "Desiderata", "url": "https://www.desiderata.com.ar", "grupo": "desiderata", "rubro": "deportes", "escanear": True},
    {"nombre": "Volf", "url": "https://www.volf.com.ar", "grupo": "volf", "rubro": "electro", "escanear": True},
]

RUBROS_FILTRO = {
    "electro": (
        "celular", "smartphone", "iphone", "motorola", "samsung", "xiaomi", "redmi", "poco",
        "tablet", "ipad", "notebook", "laptop", "macbook", "pc ", "monitor", "teclado", "mouse",
        "auricular", "parlante", "smartwatch", "reloj inteligente", "impresora", "router", "ssd",
        "nvme", "ram", "memoria", "fuente", "gabinete",
        "tv", "smart tv", "televisor", "soundbar", "barra de sonido", "proyector",
        "consola", "playstation", "ps5", "ps4", "xbox", "nintendo", "switch", "joystick",
        "heladera", "freezer", "lavarropas", "lavasecarropas", "secarropas", "lavavajillas", "cocina", "anafe",
        "aire acondicionado", "split", "ventilador", "estufa", "calefactor", "termotanque",
        "microondas", "horno", "freidora", "airfryer", "cafetera", "nespresso", "licuadora",
        "mixer", "batidora", "pava electrica", "pava eléctrica", "aspiradora",
        "tostadora", "plancha", "procesadora", "multiprocesadora", "afeitadora", "oneblade",
        "depiladora", "secador de pelo", "planchita",
        "taladro", "amoladora", "sierra", "hidrolavadora", "lijadora",
        "soldadora", "compresor", "bordeadora", "cortadora de cesped", "cortadora de césped",
        "bicicleta", "monopatin", "monopatín", "colchon", "colchón", "sommier",
        "acolchado", "edredon", "edredón", "frazada", "sabana", "sábana",
    ),
    "deportes": PALABRAS_CALZADO + PALABRAS_ROPA_ACCESORIOS,
    "perfumeria": PALABRAS_PERFUMES + PALABRAS_SKINCARE_FACIAL + MARCAS_SKINCARE_TOP,
    "jugueteria": MARCAS_COLECCIONABLES + MARCAS_AUTOS_ESCALA,
}

PALABRAS_EXCLUIDAS_GLOBAL = (
    "sticker", "calcomania", "templado", "vidrio templado", "carcasa",
    "protector de pantalla", "film", "correa para", "estuche para",
    "repuesto", "accesorio para", "cable usb", "cable de datos", "cable usb-c",
    "cable tipo c", "cable lightning", "cable hdmi", "cable auxiliar",
    "cable cargador", "cable micro usb", "adaptador", "soporte para",
    "porta celular", "portacelular", "soporte celular",
    "cuadro", "portarretrato", "vinilo decorativo", "adorno",
    "control remoto", "bolsa para", "filtro para", "cuchilla de repuesto",
    "anaquel", "estante", "burlete", "cajon para", "cajón para", "bandeja para",
    "cartucho", "toner", "tóner", "resma", "muestra", "sample", "vial",
    "toallita humeda", "toallitas humedas", "toallitas húmedas", "oleo calcareo",
    "óleo calcáreo", "chupete", "mamadera", "babero",
    "bolsa plana", "bolsas freezer", "separadores de freezer", "set globos",
    "hoja caladora", "hoja de caladora", "autotest", "jibbitz",
    "cubrecolchon", "cubrecolchón", "cubre colchon", "cubre colchón",
    "cubresommier", "cubre sommier", "protector de colchon", "protector de colchón",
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

VARIANTES_GAMA = {"pro", "max", "ultra", "plus", "fe", "mini", "lite", "ti", "super", "xt", "edge"}


def pesos(x):
    return f"${round(x):,.0f}".replace(",", ".")


def tiene(texto, palabras):
    return any(re.search(rf"\b{re.escape(p)}(?:s|es)?\b", texto) for p in palabras)


def get_domain_semaphore(base_url):
    host = urllib.parse.urlparse(base_url).netloc.lower()
    with _domain_lock:
        if host not in _domain_semaphores:
            _domain_semaphores[host] = threading.Semaphore(MAX_REQ_POR_DOMINIO)
        return _domain_semaphores[host]


def crear_sesion():
    s = requests.Session()
    retry = Retry(
        total=1,
        backoff_factor=0.25,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=("GET", "POST"),
        raise_on_status=False,
        respect_retry_after_header=False,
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
            json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
        os.replace(tmp, ruta)


def resetear_archivos_estado():
    for ruta in (ARCHIVO_VISTOS, ARCHIVO_HISTORIAL, ARCHIVO_TURNOS, ARCHIVO_LOG_CSV):
        try:
            if os.path.exists(ruta):
                os.remove(ruta)
        except OSError:
            pass
    guardar_json_atomico(ARCHIVO_VISTOS, {})
    guardar_json_atomico(ARCHIVO_HISTORIAL, {})
    guardar_json_atomico(ARCHIVO_TURNOS, {})


def checkpoint(vistos, historial, forzar=False):
    with _state_lock:
        if not forzar and time.time() - _ultimo_guardado[0] < 45:
            return
        _ultimo_guardado[0] = time.time()
        guardar_json_atomico(ARCHIVO_VISTOS, vistos)
        guardar_json_atomico(ARCHIVO_HISTORIAL, historial)


def log_csv(uid, tienda, rubro, titulo, precio, min_comp, cant_grupos, motivo):
    with _state_lock:
        existe = os.path.exists(ARCHIVO_LOG_CSV) and os.path.getsize(ARCHIVO_LOG_CSV) > 0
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
                    uid, tienda, rubro, titulo[:85], round(precio), round(min_comp), cant_grupos, motivo,
                ])
        except OSError:
            pass


def limpiar_vistos_expirados(vistos):
    ahora = time.time()
    return {k: v for k, v in vistos.items() if isinstance(v, dict) and v.get("exp", 0) > ahora}


def limpiar_historial_viejo(historial):
    ahora = time.time()
    limpio = {}
    for k, v in historial.items():
        if isinstance(v, (int, float)):
            limpio[k] = {"min": v, "ultimo": v, "ts": ahora, "dias": {}}
        elif isinstance(v, dict) and (ahora - v.get("ts", 0)) < TTL_HISTORIAL:
            if "dias" not in v or not isinstance(v["dias"], dict):
                v["dias"] = {}
            limpio[k] = v
    return limpio


def marcar_visto(vistos, uid, ttl, precio=None):
    with _state_lock:
        ahora = time.time()
        entry = {"exp": ahora + ttl, "ts": ahora}
        if precio is not None:
            entry["precio"] = precio
        vistos[uid] = entry


def actualizar_historial(historial, uid, precio):
    if precio <= 0:
        return None, None, None, 0
    ahora = time.time()
    hoy_key = str(int(ahora // 86400))
    limite_dia = int(ahora // 86400) - 60

    with _state_lock:
        reg = historial.get(uid)
        if not isinstance(reg, dict):
            val = reg if isinstance(reg, (int, float)) else None
            reg = {"min": val or precio, "ultimo": val or precio, "ts": ahora, "dias": {}}
            previo_min = val
            previo_ult = val
        else:
            previo_min = reg.get("min", precio)
            previo_ult = reg.get("ultimo", precio)

        dias = {d: p for d, p in (reg.get("dias") or {}).items() if int(d) >= limite_dia}
        previos_vals = [p for d, p in dias.items() if d != hoy_key and isinstance(p, (int, float)) and p > 0]
        mediana = statistics.median(previos_vals) if len(previos_vals) >= MIN_DIAS_MEDIANA else None
        cant_dias = len(previos_vals)

        if hoy_key not in dias or precio < dias[hoy_key]:
            dias[hoy_key] = precio

        historial[uid] = {
            "min": min(previo_min, precio) if previo_min is not None else precio,
            "ultimo": precio,
            "ts": ahora,
            "dias": dias,
        }
        return previo_min, previo_ult, mediana, cant_dias


def obtener_turno_tienda(turnos, base_url):
    with _state_lock:
        n = turnos.get(base_url, 0)
        turnos[base_url] = n + 1
    return n


def rotar_lista(lista, turno, cuantas):
    if len(lista) <= cuantas:
        return lista
    inicio = (turno * cuantas) % len(lista)
    return (lista + lista)[inicio:inicio + cuantas]


def reservar_claves(vistos, claves, precio_actual=None):
    ahora = time.time()
    COOLDOWN_SEGUNDOS = 24 * 3600

    with _state_lock:
        for c in claves:
            if not c:
                continue
            if c in _en_vuelo:
                return False
            if c in vistos:
                info = vistos[c] if isinstance(vistos[c], dict) else {}
                p_prev = info.get("precio")
                ts_prev = info.get("ts") or info.get("timestamp") or 0
                bajo_extra = bool(p_prev and precio_actual is not None and precio_actual <= p_prev * REAVISO_CAIDA_EXTRA)
                pasaron_24h = bool(ts_prev and (ahora - ts_prev) >= COOLDOWN_SEGUNDOS)
                precio_similar_o_mejor = bool(not p_prev or precio_actual is None or precio_actual <= p_prev * 1.05)
                if not (bajo_extra or (pasaron_24h and precio_similar_o_mejor)):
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
    t = re.sub(r"(\d+)\s*(gb|tb|mb|ml|gr|g)\b(?!it)", r"\1\2", t)
    t = re.sub(r"(\d+)\s*(?:pulgadas|pulg|pul|\"|'')\b", r"\1pulg", t)
    t = re.sub(r'(\d+)"', r"\1pulg", t)
    t = re.sub(r"(\d+)\s*(watts|watt|w|fg|frigorias|frigorías|btu|litros|lts|lt|hz)\b", r"\1\2", t)
    return t


def limpiar_palabras(titulo):
    limpio = re.sub(r"[^a-záéíóúñü0-9\s]", " ", normalizar_texto(titulo))
    return [p for p in limpio.split() if len(p) > 1 and p not in STOPWORDS]


def extraer_atributos_criticos(titulo):
    t = normalizar_texto(titulo)
    caps = set(re.findall(r"\b\d+(?:gb|tb)\b(?!it)", t))
    vols = set(re.findall(r"\b\d+(?:ml)\b", t))
    pulg = set(re.findall(r"\b\d{2,3}pulg\b", t))
    if not pulg and any(w in t for w in ("tv", "televisor", "monitor")):
        pulg = {f"{m}pulg" for m in re.findall(r"\b(24|27|32|40|42|43|50|55|58|65|70|75|85)\b", t)}
    return caps, vols, pulg


def tokens_modelo(titulo):
    return {
        t for t in limpiar_palabras(titulo)
        if any(c.isdigit() for c in t) and t not in TOKENS_GENERICOS_MODELO and not t.endswith("gbit")
    }


_COLORES_DEDUP_RE = frozenset({
    "negro", "negra", "blanco", "blanca", "azul", "celeste", "turquesa", "rosa", "rosado", "rosada",
    "rojo", "roja", "verde", "gris", "amarillo", "amarilla", "violeta", "lila", "naranja", "marron",
    "beige", "dorado", "dorada", "plateado", "plateada", "bordo", "fucsia", "coral", "aqua", "crema",
    "black", "white", "blue", "pink", "red", "green", "grey", "gray", "silver", "gold", "purple",
    "yellow", "orange", "brown", "navy", "mint", "teal",
})


def clave_modelo_global(marca, titulo):
    unidad = re.compile(r"^\d+(gb|tb|mb|ml|g|gr|kg|w|hz|lt|lts|l|litros|pulg|btu|fg|cm|mm|u)$")
    modelos = sorted(
        t for t in tokens_modelo(titulo)
        if len(t) >= 4 and any(c.isalpha() for c in t) and not unidad.match(t)
    )
    m_norm = normalizar_texto(marca or "").strip()
    if m_norm and modelos:
        return f"MOD_{m_norm}_{'_'.join(modelos[:4])}"

    # Fallback: normalizar sin colores (evita 2 luncheras iguales de distinto color y perfumes duplicados cross-tienda)
    t_norm = normalizar_texto(titulo or "")
    ruido_fb = _COLORES_DEDUP_RE | {"de", "del", "la", "el", "los", "las", "en", "con", "para", "por", "edp", "edt", "eau", "parfum", "toilette", "perfume", "fragancia", "unisex", "mujer", "hombre", "x", "cm"}
    _sing = {"zapatos": "zapato", "zapatillas": "zapatilla", "botines": "botin", "sandalias": "sandalia", "ojotas": "ojota", "zuecos": "zueco", "mocasines": "mocasin", "mocassinos": "mocassino"}
    toks = [_sing.get(w, w) for w in re.findall(r"[a-z0-9]+", t_norm) if len(w) > 1 and w not in ruido_fb]
    if len(toks) >= 2:
        vols = sorted(set(re.findall(r"\b\d{2,4}\s*ml\b", t_norm.replace(" ", ""))))
        base_toks = toks[:5] + vols
        return f"MODFB_{'_'.join(base_toks)}"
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
    inicio_b = " ".join(titulo_b.lower().split()[:3])
    if tiene(inicio_b, PALABRAS_EXCLUIDAS_GLOBAL):
        return False
    marca_coincide = False
    if marca_a and marca_b:
        ma_low, mb_low = marca_a.lower().strip(), marca_b.lower().strip()
        if ma_low != mb_low and ma_low not in mb_low and mb_low not in ma_low:
            return False
        marca_coincide = True

    ta_low, tb_low = titulo_a.lower(), titulo_b.lower()
    if any(w in ta_low for w in PALABRAS_SODIMM) != any(w in tb_low for w in PALABRAS_SODIMM):
        return False

    pal_a = set(limpiar_palabras(titulo_a))
    pal_b = set(limpiar_palabras(titulo_b))
    if (pal_a & VARIANTES_GAMA) != (pal_b & VARIANTES_GAMA):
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
        if ma != mb and not bool(ma & mb):
            return False

    if not pal_a or not pal_b:
        return False
    umbral = 0.26 if marca_coincide else 0.32
    return len(pal_a & pal_b) / len(pal_a | pal_b) >= umbral


def es_seller_escrutinio(seller_name):
    s = str(seller_name or "").lower()
    return any(x in s for x in SELLERS_ESCRUTINIO)


def detectar_2x1(producto):
    for sku in (producto.get("items") or []):
        for s in (sku.get("sellers") or []):
            of = s.get("commertialOffer") or {}
            if (of.get("AvailableQuantity") or 0) <= 0:
                continue
            texto = json.dumps([of.get(k) for k in ("Teasers", "PromotionTeasers", "DiscountHighLight")], ensure_ascii=False)
            if REGEX_2X1.search(texto):
                return True
    return False


def extraer_cupon_teaser(oferta):
    bloques = [
        oferta.get("Teasers") or [],
        oferta.get("PromotionTeasers") or [],
        oferta.get("RatesAndBenefitsIdentifiers") or [],
    ]
    texto = json.dumps(bloques, ensure_ascii=False)
    m = re.search(r"(?:cup[oó]n|c[oó]digo)\s*[:\-]?\s*([A-Z0-9]{4,18})", texto, re.I)
    return m.group(1).upper() if m else None


def es_calzado_o_ropa_ninos(titulo, categoria=""):
    tc = f"{titulo} {categoria}".lower()
    es_prenda_o_calz = tiene(tc, PALABRAS_CALZADO) or tiene(tc, PALABRAS_ROPA_ACCESORIOS)
    return es_prenda_o_calz and tiene(tc, PALABRAS_NINOS)


def _es_monitor_accesorio(texto):
    t = normalizar_texto(texto)
    return bool(re.search(
        r"\b(soporte|brazo|base|elevador|cable|adaptador|funda|protector|filtro|barra\s+de\s+luz|"
        r"fuente|bebes?|cardiaco|presion|parlante|estudio|monitor\s+de\s+estudio|monitores\s+de\s+estudio|"
        r"audio|altavoz|studio|switch|kvm|splitter|hub|dock(?:ing)?|selector|conmutador|extensor|"
        r"conversor|capturadora|matriz|divisor|repetidor|transmisor|receptor|portatil|portable|de\s+viaje|"
        r"para\s+\d*\s*monitores?|\d+\s+monitores)\b",
        t,
    ))


def _es_monitor_qhd_real(texto):
    t = normalizar_texto(texto)
    if re.search(r"\b(fhd|full\s*hd|1080p?|1920\s*x\s*1080|1440\s*x\s*900|1600\s*x\s*900|1366\s*x\s*768|1280\s*x\s*720)\b", t):
        return False
    return bool(re.search(r"\b(qhd|wqhd|2k|1440p|2560\s*x\s*1440|3440\s*x\s*1440)\b", t))


def _es_monitor_4k_real(texto):
    t = normalizar_texto(texto)
    if re.search(r"\b(fhd|full\s*hd|1080p?|1920\s*x\s*1080)\b", t):
        return False
    return bool(re.search(r"\b(4k|uhd|ultra\s*hd|3840\s*x\s*2160|2160p)\b", t))


def _pulgadas_monitor(texto):
    t = normalizar_texto(texto)
    m = re.search(r'\b(1[0-9]|2[0-9]|3[0-9]|4[0-9])(?:[.,](\d))?\s*(?:"|\'\'|´´|”|″|pulg(?:adas)?\.?|in\b)', t)
    if m:
        ent, dec = m.group(1), m.group(2)
        return float(f"{ent}.{dec}") if dec else float(ent)
    m2 = re.search(r"\bmonitor\s+(?:gamer\s+|led\s+|ips\s+|va\s+|fhd\s+|curvo\s+){0,3}(1[0-9]|2[0-9]|3[0-9]|4[0-9])(?:[.,](\d))?\b(?!\s*(?:hz|ms|w|v|k|p))", t)
    if m2:
        ent, dec = m2.group(1), m2.group(2)
        return float(f"{ent}.{dec}") if dec else float(ent)
    return None


def extraer_frigorias_aire(texto):
    """Extrae frigorías reales de un aire acondicionado (prioriza F/fg/frigorías; si solo hay watts, convierte * 0.86)."""
    t = normalizar_texto(texto)
    # Evitar confundir códigos alfanuméricos tipo "NXIN37HA2AN"
    m_fg = re.search(r"\b(\d{4,5})\s*(?:fg|frig(?:orias|orías)?|f)\b", t)
    if m_fg:
        val = int(m_fg.group(1))
        if 2000 <= val <= 12000:
            return val
    m_w = re.search(r"\b(\d{4,5})\s*w(?:atts)?\b", t)
    if m_w:
        watts = int(m_w.group(1))
        if 2000 <= watts <= 14000:
            fg = round(watts * 0.86)
            if 2000 <= fg <= 12000:
                return fg
    return 0


MARCAS_COLECCIONABLES_PREMIUM_RE = re.compile(
    r"\b(tamashii|figuarts|bandai|neca|good\s+smile|nendoroid|figma|max\s+factory|kotobukiya|"
    r"hot\s+toys|mezco|mafex|revoltech|marvel\s+legends|black\s+series|"
    r"storm\s+collectibles|sideshow|funko|banpresto|ichibansho|ichiban\s*kuji|mcfarlane|blokees|"
    r"minico|iron\s+studios|hasbro|takara\s*tomy|transformers|playmobil|domez|jazwares|"
    r"inart|myth\s+cloth|threezero|"
    r"zd\s+toys|joytoy|jada\s+toys|super7|hiya(?:\s*toys)?)\b",
    re.IGNORECASE,
)

EXCLUIR_COLECCIONABLE_RE = re.compile(
    r"\b(bootleg|replica|réplica|alternativo|impreso\s*3d|impresion\s*3d|impresión\s*3d|"
    r"generico|genérico|sin\s+caja|llavero|keychain|pocket\s+pop|"
    r"ct\s+toys|demoniacal(?:\s+fit)?|legend\s+creation|body[\s\-]*kun|body[\s\-]*chan|maniqui|maniquí|"
    r"tipo\s+(?:sh|figuarts|nendoroid|figma|neca|funko)|estilo\s+(?:nendoroid|figma|funko)|"
    r"protector|funda|acrilico|acrílico|base\s+sola|bases?|peanas?|stands?|soportes?|"
    r"expositores?|accesorios?|diorama\s+vacio|para\s+figuras?|repuestos?|"
    r"sticker|poster|póster|taza|taz[oó]n(?:es)?|mates?\b|bombillas?|vasos?|botellas?|cantimploras?|"
    r"c[oó]mics?|mangas?|tomos?|revistas?|libros?|enciclopedias?|retropick|"
    r"cartucheras?|mochilas?|remeras?|buzos?|medias|pijamas?|gorras?|peluches?|plush|almohad[oó]n|"
    r"pins?|pin\s+de|sonajero|mordillo|chupete|mamadera|pelotero|primera\s+infancia)\b",
    re.IGNORECASE,
)


BANPRESTO_MINI_RE = re.compile(
    r"\b(?:wcf|wci|ewc|awc|world\s+collecta?ble(?:\s+figure)?|mega\s+wcf|"
    r"whole\s+cake\s+island|treasure\s+rally|wanokuni\s+vol|land\s+of\s+wano\s+vol|"
    r"piratas?\s+de\s+kaido|beasts?\s+pirates?|sofvime|sofvimate|"
    r"serie\s+flash|dragon\s+ball\s+flash|adverge|gashapon|capsule|chibi\s+masters|deformed|"
    r"tinytan|petit|chibi|paldolce|fluffy\s+puffy|mini\s+figure|(?:[5-9]|1[0-2])\s*cm)\b",
    re.IGNORECASE,
)

BANPRESTO_GRANDE_RE = re.compile(
    r"\b(?:grandista|masterlise|ichiban\s*kuji|ichibansho|king\s+of\s+artist|"
    r"maximatic|smsp|super\s+master\s+stars|megahouse|figuarts\s+zero|"
    r"scale\s*1/[4-8]|(?:2[5-9]|3[0-9])\s*cm)\b",
    re.IGNORECASE,
)

MCFARLANE_BENDY_RE = re.compile(
    r"\b(?:bendy|estirables?|poppy\s+playtime)\b",
    re.IGNORECASE,
)

MCFARLANE_CHICO_RE = re.compile(
    r'\b(?:3|4|5)\s*(?:"|\'\'|pulg|in\b)|\b(?:[5-9]|1[0-4])\s*cm\b|'
    r"\b(?:mini|pocket|clips?|llavero|keychain|retro\s*66|super\s+powers|dc\s+retro)\b",
    re.IGNORECASE,
)

MCFARLANE_GRANDE_EXPLICITO_RE = re.compile(
    r'\b(?:7|8|9|10|12)\s*(?:"|\'\'|pulg|in\b)|\b(?:1[7-9]|2\d|3\d)\s*cm\b',
    re.IGNORECASE,
)


def _es_mcfarlane_chico(t):
    if MCFARLANE_CHICO_RE.search(t):
        return True
    if "demon slayer" in t and not MCFARLANE_GRANDE_EXPLICITO_RE.search(t):
        return True
    return False


def coleccionable_supera_tope_linea(titulo, precio):
    """True si la figura excede el tope estricto de su línea (impide saltarse el límite por % OFF genérico)."""
    t = normalizar_texto(titulo or "")
    if "funko" in t and "bitty" in t and precio >= 8_000:
        return True
    if "funko" in t and "pop" in t and "bitty" not in t and not re.search(r"\bpins?\b", t):
        es_ed_lim = bool(re.search(
            r"\b(edicion\s+limitada|limited\s+edition|chase|special\s+edition|exclusive|exclusivo|"
            r"glow\s+in\s+the\s+dark|gitd|metallic|flocked|diamond|black\s+light|comic\s+cover|"
            r"deluxe|super\s+sized|jumbo|10\s*pulg|moment|rides|sdcc|nycc|target\s+exclusive|hot\s+topic)\b",
            t,
        ))
        if es_ed_lim and precio > 20_000:
            return True
        if not es_ed_lim and precio > 18_600:
            return True
    if "ichibansho" in t and precio >= 60_000:
        return True
    if "banpresto" in t:
        if BANPRESTO_MINI_RE.search(t) and precio >= 14_000:
            return True
        if re.search(r"\bq\s*posket\b", t) and precio > 30_000:
            return True
        if not BANPRESTO_GRANDE_RE.search(t) and precio > 49_999:
            return True
    if "bandai" in t and "figuarts" not in t and BANPRESTO_MINI_RE.search(t) and precio >= 14_000:
        return True
    if "mcfarlane" in t:
        if MCFARLANE_BENDY_RE.search(t) and precio >= 15_000:
            return True
        if _es_mcfarlane_chico(t) and precio >= 12_000:
            return True
    if "minico" in t and precio >= 32_000:
        return True
    if "domez" in t and precio >= 9_000:
        return True
    if re.search(r"\bneca\b", t):
        if re.search(r"\b(toony\s+(?:terrors?|classics?)|ben\s+cooper|head\s*knocker|scalers?)\b", t) and precio >= 38_000:
            return True
        if re.search(r"\bclassics?\b", t) and precio >= 45_000:
            return True
        if re.search(r"\b(stitch|lilo|sesame\s+street|retro|reaction|re[\-\s]?action|glow\s+in\s+the\s+dark|gitd|mego|bendy|body\s*knocker|pocket|minifig|tiny|chibi|cute|vinyl|toon)\b", t) and precio >= 50_000:
            return True
        if precio >= 75_000:
            return True
    if re.search(r"\bmarvel\s+legends\b", t) and precio >= 25_000:
        return True
    if re.search(r"\btransformers\b", t) and re.search(
        r"\b(titan\s*master|titans?\s*returns?|prime\s*master|battle\s*master|micro\s*master|core\s+class|legends\s+class|legion|scout|targetmaster|headmaster|mini[\s\-]*con|domez|jazwares)\b",
        t,
    ) and precio >= 15_000:
        return True
    if re.search(r"\blego\b", t) and re.search(r"\bcreator\b", t):
        m_lp = re.search(r"\b(\d{2,4})\s*(?:piezas?|pzs?|pcs?)\b", t)
        if m_lp and int(m_lp.group(1)) < 250 and precio >= 25_000:
            return True
    return False


def detectar_coleccionable_target(titulo, precio):
    """Topes estrictos canónicos para figuras y coleccionables originales."""
    t = normalizar_texto(titulo)
    # Funko Pop Pin (pines): solo si < $10k
    if "funko" in t and re.search(r"\bpins?\b", t):
        if re.search(r"\b(llavero|keychain|bootleg|replica|generico)\b", t):
            return None
        return "Funko Pop Pin < $10k" if 2_000 <= precio <= 9_999 else None
    if EXCLUIR_COLECCIONABLE_RE.search(t):
        return None

    # Funko Bitty < $8k
    if "funko" in t and "bitty" in t:
        if 2_000 <= precio <= 7_999:
            return "Funko Bitty < $8k"
        return None

    # Funko Pop <= $18.6k (ediciones limitadas hasta $20k)
    if "funko" in t and "pop" in t:
        es_ed_lim = bool(re.search(
            r"\b(edicion\s+limitada|limited\s+edition|chase|special\s+edition|exclusive|exclusivo|"
            r"glow\s+in\s+the\s+dark|gitd|metallic|flocked|diamond|black\s+light|comic\s+cover|"
            r"deluxe|super\s+sized|jumbo|10\s*pulg|moment|rides|sdcc|nycc|target\s+exclusive|hot\s+topic)\b",
            t,
        ))
        if es_ed_lim and 6_000 <= precio <= 20_000:
            return "Funko Pop Ed. Limitada <= $20k"
        if 6_000 <= precio <= 18_600:
            return "Funko Pop <= $18.6k"
        return None

    # Ichibansho < $60k
    if "ichibansho" in t:
        if 10_000 <= precio <= 59_999:
            return "Ichibansho < $60k"
        return None

    # Banpresto / Bandai mini: WCF/EWC/AWC/WCI/Whole Cake Island/Treasure Rally/Serie Flash/10cm < $14k | Q Posket <= $30k | regular < $40k
    if "banpresto" in t:
        if BANPRESTO_MINI_RE.search(t):
            return "Banpresto mini/WCF < $14k" if 4_000 <= precio <= 13_999 else None
        if re.search(r"\bq\s*posket\b", t):
            return "Banpresto Q Posket <= $30k" if 8_000 <= precio <= 30_000 else None
        if 10_000 <= precio <= 39_999:
            return "Banpresto < $40k"
        return None
    if "bandai" in t and "figuarts" not in t and BANPRESTO_MINI_RE.search(t):
        return "Bandai/Banpresto mini < $14k" if 4_000 <= precio <= 13_999 else None

    # McFarlane: Bendy/estirable/Poppy Playtime < $15k | pequeños < $12k | grandes < $30k
    if "mcfarlane" in t:
        if MCFARLANE_BENDY_RE.search(t):
            return "McFarlane Bendy/Estirable < $15k" if 4_000 <= precio <= 14_999 else None
        if _es_mcfarlane_chico(t):
            return "McFarlane chico < $12k" if 4_000 <= precio <= 11_999 else None
        return "McFarlane grande < $30k" if 10_000 <= precio <= 29_999 else None

    # Blokees: chicos < $6.5k | medianos < $18k | grandes < $45k
    if "blokees" in t:
        if re.search(r"\b(defender|galaxy|blind\s*box|mini|pocket|[5-9]\s*cm|10\s*cm)\b", t):
            return "Blokees chico < $6.5k" if 2_000 <= precio <= 6_499 else None
        if re.search(r"\b(action\s+edition|master|deluxe|18\s*cm|20\s*cm|22\s*cm)\b", t):
            return "Blokees grande < $45k" if 18_000 <= precio <= 44_999 else None
        return "Blokees mediano < $18k" if 6_500 <= precio <= 17_999 else None

    # MiniCo / Iron Studios < $32k
    if "minico" in t or "iron studios" in t:
        if 8_000 <= precio <= 31_999:
            return "MiniCo / Iron Studios < $32k"
        return None

    # Evitar falsos cruces de títulos mixtos (ej. "Funko STAR WARS Black Series" o "Transformers Blokees")
    if "funko" in t or "blokees" in t:
        return None

    # S.H. Figuarts / Figuarts Mini / Figuarts Zero (Bandai Tamashii Original; piso $48k anti-bootleg)
    if re.search(r"\b(s\.?\s*h\.?\s*figuarts|shfiguarts|figuarts)\b", t):
        if re.search(r"\bfiguarts\s+mini\b", t):
            return "Figuarts Mini < $32k" if 12_000 <= precio <= 31_999 else None
        if 48_000 <= precio <= 84_999:
            return "S.H. Figuarts Original < $85k"
        return None

    # Nendoroid Original (Good Smile Company; piso $42k anti-bootleg chino y excluye rubber mascot/strap/petit)
    if "nendoroid" in t:
        if re.search(r"\b(rubber|mascot|strap|petit|more|face\s+parts|outfit|pouch|plus)\b", t):
            return None
        if 42_000 <= precio <= 69_999:
            return "Nendoroid Original < $70k"
        return None

    # Figma Original (Max Factory / Good Smile; piso $50k anti-bootleg y sin maniquíes Body-kun/archetype)
    if re.search(r"\bfigma\b", t):
        if re.search(r"\b(archetype|he\s+ver|she\s+ver|dibujo|boceto)\b", t):
            return None
        if 50_000 <= precio <= 84_999:
            return "Figma Original < $85k"
        return None

    # NECA Original: excluye basura/accesorios; Toony/Ben Cooper < $38k | chicos/Stitch/Retro/Glow < $50k | Ultimate/7"+ < $75k
    if re.search(r"\bneca\b", t):
        if re.search(
            r"\b(magnet|iman|keychain|llavero|pins?|badge|sticker|calco|taza|mug|vaso|gorra|remera|"
            r"poster|puzzle|rompecabezas|blanket|manta|toalla|funda|display|stand\s+solo|base\s+sola|"
            r"accessory\s+set|diorama\s+solo|plush|peluche|squishy|clip|charm|collar|pulsera|anillo|"
            r"billetera|mochila|bolso|cartuchera|libreta|cuaderno|lampara|velador|reloj|blind\s*box|"
            r"mystery|sorpresa|surtido|random|3\.75)\b",
            t,
        ):
            return None
        if re.search(r"\b(toony\s+(?:terrors?|classics?)|ben\s+cooper|head\s*knocker|scalers?)\b", t):
            return "NECA Toony < $38k" if 18_000 <= precio <= 37_999 else None
        if re.search(r"\bclassics?\b", t):
            return "NECA Classics < $45k" if 18_000 <= precio <= 44_999 else None
        if re.search(
            r"\b(stitch|lilo|sesame\s+street|retro|reaction|re[\-\s]?action|glow\s+in\s+the\s+dark|"
            r"gitd|mego|bendy|body\s*knocker|pocket|minifig|tiny|chibi|cute|vinyl|toon|"
            r"(?:4|5|6)\s*(?:\"|pulg)|1[2-5]\s*cm)\b",
            t,
        ):
            return "NECA Chico/Retro < $50k" if 18_000 <= precio <= 49_999 else None
        if 42_000 <= precio <= 74_999:
            return "NECA Original < $75k"
        return None

    # Marvel Legends (Hasbro 6"; tope bajado a < $25k)
    if re.search(r"\bmarvel\s+legends\b", t):
        if re.search(r"\b(titan\s+hero|epic\s+hero|bend\s+and\s+flex|mech\s+strike|stunt\s+squad|3\.75|retro\s+375|casco|helmet|escudo|shield|mascara)\b", t):
            return None
        if 10_000 <= precio <= 24_999:
            return "Marvel Legends < $25k"
        return None

    # Star Wars The Black Series (Hasbro 6"; sin cascos/lightsabers/Micro Galaxy)
    if re.search(r"\bblack\s+series\b", t):
        if re.search(r"\b(casco|helmet|lightsaber|sable|force\s+fx|micro\s+galaxy|mission\s+fleet|epic\s+hero|credit\s+collection\s+pin)\b", t):
            return None
        if 22_000 <= precio <= 49_999:
            return "Star Wars Black Series < $50k"
        return None

    # Jazwares Domez (coleccionables chicos en cúpula, no son Hasbro): tope < $9k
    if re.search(r"\bdomez\b", t):
        if 2_000 <= precio <= 8_999:
            return "Jazwares Domez < $9k"
        return None

    # Transformers Hasbro / Takara: chicos/Titan Master/Core/Legends < $15k | resto no infantil < $45k
    if re.search(r"\btransformers\b", t) and re.search(r"\b(hasbro|takara|studio\s+series|legacy|generations|war\s+for\s+cybertron|siege|earthrise|kingdom|age\s+of\s+the\s+primes|masterpiece|dramatic\s+capture|titans?\s*returns?|titan\s*master|core|voyager|leader|deluxe|legends)\b", t):
        if not re.search(r"\b(domez|jazwares|authentics|cyberverse|earthspark|botbots|rescue\s+bots|one\s+step|1[\s\-]*step|smash|changer|blokees|funko|mochila|lunchera|(?:[89]|1[0-2])\s*cm|mascara|disfraz|llavero|peluche)\b", t):
            if re.search(r"\b(titans?\s*returns?|titan\s*master|prime\s*master|battle\s*master|micro\s*master|core\s+class|\bcore\b|legends\s+class|legion|scout|targetmaster|headmaster|mini[\s\-]*con|b4697)\b", t):
                return "Transformers Chico/Titan < $15k" if 5_000 <= precio <= 14_999 else None
            if 15_000 <= precio <= 44_999:
                return "Transformers Hasbro < $45k"

    # Playmobil Original (sets grandes >=70 piezas o licencias de colección; excluye blisters de 1-2 muñecos)
    if re.search(r"\bplaymobil\b", t) and not re.search(
        r"\b(special\s+plus|duo\s*pack|figures|serie\s+\d|1[\.\s]*2[\.\s]*3|junior|starter\s+pack\s+mini)\b",
        t,
    ):
        m_pzs = re.search(r"\b(\d{2,4})\s*(?:piezas?|pzs?|pcs?)\b", t)
        es_set_grande = bool(m_pzs and int(m_pzs.group(1)) >= 70)
        es_licencia_col = bool(re.search(
            r"\b(volver\s+al\s+futuro|back\s+to\s+the\s+future|delorean|ghostbusters|cazafantasmas|"
            r"star\s+trek|auto\s+fantastico|knight\s+rider|kitt|brigada\s+a|a[\-\s]?team|magnum|"
            r"naruto|asterix|porsche|ferrari|mercedes|volkswagen|combi|beetle|escarabajo|aston\s+martin|007|james\s+bond)\b",
            t,
        ))
        if (es_set_grande or es_licencia_col) and 22_000 <= precio <= 47_999:
            return "Playmobil Set/Licencia < $48k"

    # LEGO Original: Polybags (< 100 piezas) < $14.5k | Sets >= 100 piezas de líneas buenas < $40k
    if re.search(r"\blego\b", t) and not re.search(
        r"\b(compatible|simil|tipo\s+lego|bloques?\s+tipo|alternativo|generico|duplo|dots|"
        r"classic\s+(?:ladrillos|caja|creative\s+brick|bricks)|reloj|despertador|alarma|luz\s+led|"
        r"linterna|storage|caja\s+organizadora|organizador|llavero|botella|vaso|taza|mochila|cartuchera)\b",
        t,
    ):
        m_lego_pz = re.search(r"\b(\d{2,4})\s*(?:piezas?|pzs?|pcs?)\b", t)
        cant_pz = int(m_lego_pz.group(1)) if m_lego_pz else 0
        es_polybag = bool(
            (25 <= cant_pz < 100)
            or re.search(r"\b(?:polybag|30[67]\d{2})\b", t)
        )
        es_linea_buena = bool(re.search(
            r"\b(star\s*wars|technic|speed\s+champions|marvel|avengers|spider[\-\s]?man|dc\b|batman|"
            r"harry\s+potter|jurassic|minecraft|ninjago|creator|icons|botanicals?|architecture|ideas|"
            r"super\s+mario|sonic|disney|indiana\s+jones|lord\s+of\s+the\s+rings|fortnite|city\s+(?:auto|race|space|police|fire|f1)|f1\b|formula\s*1)\b",
            t,
        ))
        if cant_pz >= 100 and es_linea_buena:
            if re.search(r"\bcreator\b", t) and cant_pz < 250:
                return f"LEGO Creator {cant_pz} pzs < $25k" if 10_000 <= precio <= 24_999 else None
            if 14_500 <= precio <= 39_999:
                return f"LEGO {cant_pz} pzs < $40k"
        if es_polybag and 4_000 <= precio <= 14_499:
            return "LEGO Polybag < $14.5k"

    return None


def texto_sin_ram_virtual(texto):
    """Elimina menciones de RAM virtual/expandible y almacenamiento externo SD para no inflar specs."""
    t = normalizar_texto(texto or "")
    t = re.sub(r"(?:expandible|virtual|fusion|extendida|dinamica|ram\s*plus|ram\s*boost)\s*(?:de|a|hasta)?\s*\d{1,2}\s*gb", " ", t)
    t = re.sub(r"\bhasta\s+\d{1,2}\s*gb(?:\s+de\s+ram)?\b", " ", t)
    t = re.sub(r"(?:micro\s*sd|tarjeta\s+sd|memoria\s+externa|expandible\s+(?:hasta|a)|soporta\s+hasta)\s*(?:de|hasta)?\s*\d{2,4}\s*(?:gb|tb)", " ", t)
    return t


def es_celular_6gb_o_128gb_en_titulo(nombre):
    """True si el título declara explícitamente 6GB RAM o 128GB almacenamiento (sin 8/12/16GB ni 256/512GB)."""
    t = normalizar_texto(nombre or "")
    if re.search(r"\b6\s*(?:gb)?\s*[/+]\s*128\s*(?:gb)?\b|\b128\s*(?:gb)?\s*[/+]\s*6\s*(?:gb)?\b", t):
        return True
    tiene_6gb = bool(re.search(r"\b6\s*gb\b", t))
    tiene_8_plus = bool(re.search(r"\b(?:8|12|16)\s*gb\b", t))
    if tiene_6gb and not tiene_8_plus:
        return True
    tiene_128gb = bool(re.search(r"\b128\s*gb\b", t))
    tiene_256_plus = bool(re.search(r"\b(?:256|512)\s*gb\b", t))
    if tiene_128gb and not tiene_256_plus:
        return True
    return False


def es_celular_4gb_fisica(texto):
    """True si el texto indica explícitamente 4GB de RAM física (ej: (256+4GB), 4 + 8 Gb, 4+4GB, 4/256, 4GB RAM)."""
    t = normalizar_texto(texto or "")
    return bool(re.search(
        r"\b4\s*(?:gb)?\s*[/+]\s*(?:64|128|256)\s*(?:gb)?\b|"
        r"\b(?:64|128|256)\s*(?:gb)?\s*[/+]\s*4\s*(?:gb)?\b|"
        r"\b4\s*(?:gb)?\s*\+\s*(?:2|4|6|8|12)\s*gb\b|"
        r"\b4\s*gb\s+(?:de\s+)?ram\b|"
        r"\bram\s*(?:de\s*)?4\s*gb\b|"
        r"\b4\s*gb\s+(?:128|256)\s*gb\b|"
        r"\b(?:128|256)\s*gb\s+4\s*gb\b",
        t,
    ))


MARCAS_CELU_CONOCIDAS_RE = re.compile(
    r"\b(samsung|galaxy|motorola|moto\s*[ge]\d+|moto\s+edge|moto\s+razr|xiaomi|redmi|poco|"
    r"iphone|apple|tecno|infinix|nubia|zte|honor|realme|oppo|tcl|huawei|"
    r"google\s+pixel|pixel\s*\d|nothing\s+phone|nokia|alcatel|oneplus|vivo|iqoo|"
    r"asus|rog\s+phone|sony\s+xperia|blu)\b",
    re.IGNORECASE,
)


def detectar_celular_target(nombre, texto_extra, precio):
    """Clasifica celulares en 4 tiers limpios evitando el engaño de 4GB+4GB virtual, 6/128, marcas genéricas y Moto Care."""
    n = normalizar_texto(nombre or "")
    if re.search(
        r"\b(funda|vidrio|templado|cargador|cable|auricular|film|protector|soporte|"
        r"malla|correa|carcasa|modulo|display|bateria|repuesto|usado|usada|"
        r"reacondicionado|refurbished|renovad[oa]|renewed|remanufacturad[oa]|exhibicion|caja\s+abierta|tablet|ipad|"
        r"moto\s*care|seguro|garantia\s+extendida|proteccion\s+contra\s+accidente|plan\s+de\s+proteccion|care\s*\+)\b",
        n,
    ):
        return None, None
    es_celu = bool(re.search(
        r"\b(celular|smartphone|iphone|galaxy\s*[saz]\d+|moto\s*[ge]\d+|moto\s+edge|motorola\s+edge|"
        r"razr\s*\d+|redmi|poco|xiaomi|camon|tecno|infinix|nubia|zte|honor|realme|oppo|tcl|pixel\s*\d+)\b",
        n,
    ))
    if not es_celu:
        return None, None

    t_full = normalizar_texto(f"{nombre or ''} {texto_extra or ''}")
    t_sin_virt = texto_sin_ram_virtual(t_full)

    # Bloquear gama baja declarada en el título (2GB/3GB RAM o 32GB/64GB almacenamiento)
    if re.search(r"\b(?:2|3)\s*gb\b|\b(?:32|64)\s*gb\b|\b(?:2|3)\s*/\s*(?:32|64|128)\b|\b(?:32|64)\s*/\s*(?:2|3|4)\b", n):
        if not (re.search(r"\b(?:8|12|16)\s*gb\b", n) and re.search(r"\b(?:256|512)\s*gb\b", n)):
            return None, "gama_baja_2_3_64gb"

    # Tier 4 (entrada): 4GB física — solo pasa si tiene 256GB y precio <= $230k
    if es_celular_4gb_fisica(n):
        if re.search(r"\b256\s*gb\b|\b256\s*[+/]", n) and 110_000 <= precio <= 230_000:
            return "celu_4_256", "4GB física / 256GB <= $230k"
        return None, "4gb_fisica_bloqueada"

    # Tier 0: Flagships nuevos del S25 para arriba (< $1.200.000, 100% nuevos)
    es_flagship_s25_plus = bool(
        (re.search(r"\bgalaxy\s*s2[5-9](?:\s*(?:plus|\+|ultra|edge))?\b", n) and not re.search(r"\bfe\b", n))
        or re.search(r"\bgalaxy\s*z\s*fold\s*[6-9]\b", n)
        or (re.search(r"\biphone\s*(?:16|17)\b", n) and not re.search(r"\b(?:16e|se)\b", n))
        or (re.search(r"\bxiaomi\s*1[5-9](?:\s*(?:pro|ultra))?\b", n) and not re.search(r"\b(?:redmi|lite|15t)\b", n))
    )
    if es_flagship_s25_plus:
        if 550_000 <= precio <= 1_199_999:
            return "celu_flagship_s25", "Celular Flagship Nuevo (S25+) < $1.2M"
        if precio >= 1_200_000:
            return None, "flagship_s25_caro"

    # Tier 1: Gama Alta / Flagship ($550k - $1.15M)
    es_gama_alta = bool(
        (re.search(r"\biphone\s*(?:14|15|16|17)\b", n) and not re.search(r"\b(?:se|11|12|13)\b", n))
        or (re.search(r"\bgalaxy\s*s2[3-6]\b", n) and not re.search(r"\bfe\b", n))
        or re.search(r"\bgalaxy\s*z\s*(?:flip|fold)\b", n)
        or re.search(r"\b(?:edge\s*50\s*ultra|razr\s*(?:50|60))\b", n)
        or (re.search(r"\bxiaomi\s*(?:14|15)\b", n) and not re.search(r"\b(?:redmi|lite)\b", n))
        or (re.search(r"\bpixel\s*(?:8|9|10)\b", n) and not re.search(r"\bpixel\s*(?:8|9|10)a\b", n))
    )
    if es_gama_alta:
        if 550_000 <= precio <= 1_150_000:
            return "celu_gama_alta", "Celular Gama Alta <= $1.15M"
        if precio > 1_150_000:
            return None, "gama_alta_caro"

    # Tier 2: Gama Media-Alta ($350k - $680k)
    tiene_12_256_plus = bool(
        re.search(r"\b(?:12|16)\s*(?:gb)?\s*[/+]\s*(?:256|512)\b|\b(?:256|512)\s*(?:gb)?\s*[+/]\s*(?:12|16)\s*gb\b", t_sin_virt)
        or (re.search(r"\b(?:12|16)\s*gb\b", t_sin_virt) and re.search(r"\b(?:256|512)\s*gb\b", t_sin_virt))
    )
    # Caso puntual: Moto Edge 50 Fusion solo si < $550k
    if re.search(r"\bedge\s*50\s*fusion\b", n):
        if 350_000 <= precio <= 549_999:
            return "celu_media_alta", "Moto Edge 50 Fusion < $550k"
        return None, "edge_50_fusion_caro"

    es_media_alta = bool(
        re.search(r"\bgalaxy\s*a5[56]\b", n)
        or re.search(r"\bgalaxy\s*s2[3-5]\s*fe\b", n)
        or re.search(r"\bedge\s*(?:50|60)\s*(?:pro|fusion|neo)\b", n)
        or re.search(r"\bpoco\s*(?:x6\s*pro|x7\s*pro|f6|f7)\b", n)
        or re.search(r"\bredmi\s*note\s*(?:13\s*pro\+|14\s*pro(?:\+)?)\b", n)
        or re.search(r"\bxiaomi\s*(?:13|14)t\b", n)
        or re.search(r"\bhonor\s*200\b", n)
        or re.search(r"\bnothing\s*phone\b", n)
        or re.search(r"\bpixel\s*[78]a\b", n)
        or (tiene_12_256_plus and "5g" in t_full and re.search(r"\b(?:amoled|oled|poled|snapdragon|dimensity)\b", t_full))
    )
    if es_media_alta and "oukitel" in n:
        if 150_000 <= precio <= 420_000:
            return "celu_media_alta", "Oukitel Gama Media <= $420k"
        return None, "oukitel_caro"
    if es_media_alta:
        if 350_000 <= precio <= 600_000:
            return "celu_media_alta", "Celular Gama Media-Alta <= $600k"
        if precio > 600_000:
            return None, "media_alta_caro"

    # Caso puntual: Tecno Camon 30S Pro solo si < $350k
    if "camon 30s pro" in n:
        if 150_000 <= precio <= 349_999:
            return "celu_camon_30s_pro", "Tecno Camon 30S Pro < $350k"
        return None, "camon_30s_pro_caro"
    if re.search(r"\btcl\s*605\b", n):
        if 150_000 <= precio <= 319_999:
            return "celu_tcl_605", "TCL 605 8/256 < $320k"
        return None, "tcl_605_caro"

    # Rechazar marcas desconocidas / genéricas (ej: VIVAHHX) en Tier 3
    if not MARCAS_CELU_CONOCIDAS_RE.search(t_full):
        return None, "marca_celu_desconocida"

    # Rechazar 6GB o 128GB declarados en el título antes de evaluar Tier 3 (8GB/256GB)
    if es_celular_6gb_o_128gb_en_titulo(n):
        return None, "6gb_o_128gb_titulo"

    # Tier 3: Gama Media 8GB+ física / 256GB+ ($150k - $420k si 120Hz, $380k resto)
    tiene_8_256 = bool(
        re.search(r"\b(?:8|12|16)\s*(?:gb)?\s*[/+]\s*(?:256|512)\b|\b(?:256|512)\s*(?:gb)?\s*[+/]\s*(?:8|12|16)\s*gb\b", t_sin_virt)
        or (re.search(r"\b(?:8|12|16)\s*gb\b", t_sin_virt) and re.search(r"\b(?:256|512)\s*gb\b", t_sin_virt))
    )
    tiene_120hz = bool(re.search(r"\b(?:120|144)\s*hz\b", t_full))
    if tiene_8_256 and tiene_120hz:
        return ("celu_8_256_120hz", "8GB/256GB + 120Hz <= $420k") if 150_000 <= precio <= 420_000 else (None, "8_256_caro")
    if tiene_8_256:
        return ("celu_bueno", "8GB/256GB <= $380k") if 150_000 <= precio <= 380_000 else (None, "8_256_caro")

    return None, "celu_sin_specs_minimas"


MARCAS_PADEL_TOP_RE = re.compile(
    r"\b(?:babolat|bullpadel|head|adidas|nox|siux|wilson|dunlop|drop\s*shot|"
    r"royal\s*padel|varlion|starvie|kuikma|oda|steel\s*custom|sane)\b",
    re.IGNORECASE,
)
MARCAS_TENIS_TOP_RE = re.compile(
    r"\b(?:babolat|wilson|head|yonex|tecnifibre|dunlop|prince)\b",
    re.IGNORECASE,
)
EXCLUIR_PALETA_RAQUETA_RE = re.compile(
    r"\b(?:funda|grip|overgrip|cubregrip|pelota|tubo|bolso|paletero|mochila|"
    r"cuerda|antivibrador|protector|mu[ñn]equera|junior|jr|juvenil|ni[ñn][oa]|kids|"
    r"infantil|19\"|21\"|23\"|25\"|26\")\b",
    re.IGNORECASE,
)


RAQUETA_RECREATIVA_ALUMINIO_RE = re.compile(
    r"\b(?:aluminio|aluminium|recreativa|iniciacion|principiante|advantage|tour\s*slam|"
    r"federer|precision(?:\s*xl)?|power\s*xl|minions|roland\s*garros\s*(?:elite|triumph|equipe)|"
    r"evoke|falcon|eagle|nadal|mx\s*(?:attitude|cyber|spark)|ti\.?\s*(?:s6|conquest|reward|instinct)|"
    r"ig\s*challenge|tristorm)\b",
    re.IGNORECASE,
)
LINEAS_TENIS_PRO_GRAFITO_RE = re.compile(
    r"\b(?:blade(?:\s*(?:98|100|104|v[789]|pro|team|feel))?|clash(?:\s*(?:98|100|108|v[123]|pro))?|"
    r"pro\s*staff(?!\s*precision)|ultra\s*(?:100|108|v[345]|pro|tour)|shift\s*99|burn\s*100|"
    r"pure\s*(?:aero|drive|strike)|evo\s*(?:aero|drive)|speed\s*(?:mp|pro|team|pwr)|"
    r"radical\s*(?:mp|pro|team)|extreme\s*(?:mp|pro|team|tour)|boom\s*(?:mp|pro|team)|"
    r"prestige|gravity(?:\s*(?:mp|pro|team|tour))?|ezone|vcore|percept|tfight|t-fight|tf40|"
    r"100%\s*grafito|full\s*graphite)\b",
    re.IGNORECASE,
)
PALETA_INICIACION_FIBRA_RE = re.compile(
    r"\b(?:fibra\s+de\s+vidrio|glass\s*fiber|iniciacion|principiante|"
    r"drive|match|indiga|contact|storm|reflex|x-one|optix|flash|pr190|pr500)\b",
    re.IGNORECASE,
)
PALETA_CARBONO_PRO_RE = re.compile(
    r"\b(?:carbono|carbon|3k|6k|12k|15k|18k|24k|adipower|metalbone|vertex|hack|neuron|"
    r"technical\s*viper|air\s*viper|counter\s*viper|at10|ml10|delta\s*pro|speed\s*pro|"
    r"extreme\s*pro|bela\s*pro)\b",
    re.IGNORECASE,
)


def detectar_paleta_raqueta_target(titulo, precio):
    """Detecta únicamente gangas de paletas de pádel (Carbono) o raquetas de tenis adulto (líneas Pro Grafito)."""
    t = normalizar_texto(titulo or "")
    if EXCLUIR_PALETA_RAQUETA_RE.search(t):
        return None
    if re.search(r"\b(?:paleta|pala)\b", t) and re.search(r"\bpadel\b", t):
        if MARCAS_PADEL_TOP_RE.search(t) and not PALETA_INICIACION_FIBRA_RE.search(t) and PALETA_CARBONO_PRO_RE.search(t):
            if re.search(
                r"\b(?:12k|15k|18k|24k|adipower|metalbone|vertex|hack|neuron|"
                r"technical\s*viper|air\s*viper|counter\s*viper|at10|ml10|"
                r"delta\s*pro|speed\s*pro|extreme\s*pro|bela\s*pro)\b",
                t,
            ) and 40_000 <= precio <= 145_000:
                return "Paleta Pádel Pro Carbono <= $145k"
            if 35_000 <= precio <= 115_000:
                return "Paleta Pádel Carbono <= $115k"
    if re.search(r"\braqueta\b", t) and re.search(r"\btenis\b", t):
        if (
            MARCAS_TENIS_TOP_RE.search(t)
            and not RAQUETA_RECREATIVA_ALUMINIO_RE.search(t)
            and LINEAS_TENIS_PRO_GRAFITO_RE.search(t)
            and 45_000 <= precio <= 170_000
        ):
            return "Raqueta Tenis Pro Grafito <= $170k"
    return None


EXCLUIR_COLCHON_RE = re.compile(
    r"\b(cubre\s*colch[oó]n(?:es)?|cubre\s*sommier|infl?ables?|hinchables?|climatizador(?:es)?|calentador(?:es)?|calefactor(?:es)?|manta\s+termica|de\s+aire|aires|camping|pileta|agua|"
    r"flotador|bestway|intex|broksol|coleman|klimber|natway|waterdog|spinit|plegable|"
    r"perro|gato|mascota|cucha|cuna|practicuna|bebe|bebé|moises|moisés|cambiador|colchoneta|"
    r"yoga|gimnasia|pilates|playa|reposera|sillon|sillón|futon|futón|almohada|cubre|funda|"
    r"protector|sabana|sábana|acolchado|topper|respaldo|cabecera|antiescaras|"
    r"masajeador|camilla|juguete|muñeca|muneca|base\s+sola|base\s+de\s+sommier|catre)\b",
    re.IGNORECASE,
)

EXCLUIR_SOMMIER_RE = re.compile(
    r"\b(respaldo|cabecera|almohada|sabana|sábana|acolchado|cubre|cubre\s*colch[oó]n(?:es)?|"
    r"cubre\s*sommier|funda|protector|base\s+sola|base\s+de\s+sommier|base\s+sommier|"
    r"solo\s+sommier|solo\s+colchon|colchon\s+solo|infl?ables?|hinchables?|climatizador(?:es)?|plegable|"
    r"infantil|bebe|bebé|cuna|broksol|bestway|intex|coleman)\b",
    re.IGNORECASE,
)

MARCAS_TOP_PERIFERICOS_RE = re.compile(
    r"\b(logitech|razer|corsair|hyperx|steelseries|asus\s+rog|rog|wooting|keychron|"
    r"glorious|pulsar|lamzu|zowie|endgame\s+gear|finalmouse)\b",
    re.IGNORECASE,
)


def clasificar_medida_colchon(texto):
    """Detecta la medida real del colchón/sommier sin confundir la marca 'King Koil' con tamaño King.
    Evalúa plazas y dimensiones explícitas SIEMPRE antes de 'queen' o 'king'.
    Retorna: '1pm', '1p', '2p', 'queen', 'king', o None.
    """
    t = re.sub(r"\b(king\s+koil|maxi\s*king|maxiking|king\s+rest)\b", " ", normalizar_texto(texto or ""))
    if re.search(r"\b(1\s*plaza\s*y\s*media|1\s*1/2|plaza\s*y\s*media|100\s*x?\s*190|190\s*x?\s*100|100\s*x?\s*200|200\s*x?\s*100|105\s*x?\s*190|190\s*x?\s*105)\b", t):
        return "1pm"
    if re.search(r"\b(1\s*plaza|una\s*plaza|1\s*pl\b|0?80\s*x?\s*190|190\s*x?\s*0?80|0?90\s*x?\s*190|190\s*x?\s*0?90|0?80\s*x?\s*200|200\s*x?\s*0?80|0?90\s*x?\s*200|200\s*x?\s*0?90)\b", t):
        return "1p"
    if re.search(r"\b(2\s*plazas?\s*y\s*media|2\s*1/2|dos\s*plazas|2\s*plazas?|130\s*x?\s*190|190\s*x?\s*130|140\s*x?\s*190|190\s*x?\s*140|150\s*x?\s*190|190\s*x?\s*150)\b", t):
        return "2p"
    if re.search(r"\b(queen(?:\s*size)?|160\s*x?\s*190|190\s*x?\s*160|160\s*x?\s*200|200\s*x?\s*160)\b", t):
        return "queen"
    if re.search(r"\b(king(?:\s*size)?|180\s*x?\s*200|200\s*x?\s*180|200\s*x?\s*200)\b", t):
        return "king"
    return None


def detectar_precio_target(titulo, precio, categoria=""):
    t = normalizar_texto(titulo)
    tc = normalizar_texto(f"{titulo} {categoria}")

    # 1. Heladeras / Frigobar / Bajo mesada
    if ("heladera" in t or "frigobar" in tc) and not any(
        w in tc for w in ("anaquel", "estante", "repuesto", "burlete", "cajon", "cajón", "funda", "iman", "imán", "juguete", "infantil")
    ):
        m_litros = re.search(r"\b(\d{2,3})(?:lt|l|litros)?\b", t)
        litros = int(m_litros.group(1)) if m_litros else 0

        if ("bajo mesada" in tc or "bajomesada" in tc or "frigobar" in tc) and litros >= 40 and precio <= 200_000:
            return f"Frigobar / Bajo mesada {litros}L <= $200k"
        if re.search(r"\bside[\s\-]*by[\s\-]*side\b", tc) and precio <= 999_999:
            return "Heladera Side by Side < $1M"
        if "no frost" in tc and "inverter" in tc and litros >= 420:
            es_top_frio = bool(re.search(r"\b(samsung|lg|whirlpool|electrolux|bosch|general\s+electric|ge|ariston)\b", tc))
            if es_top_frio and precio <= 1_299_999:
                return f"Heladera {litros}L No Frost Inverter (TOP) < $1.3M"
            if not es_top_frio and precio <= 1_199_999:
                return f"Heladera {litros}L No Frost Inverter < $1.2M"
        if "no frost" in tc and "inverter" in tc and 390 <= litros <= 419 and precio <= 999_999:
            return f"Heladera {litros}L No Frost Inverter < $1M"
        if "no frost" in tc and "inverter" in tc and 300 <= litros <= 389 and precio <= 1_000_000:
            return "Heladera >300L No Frost Inverter <= $1M"
        if litros >= 250 and "inverter" in tc and precio <= 700_000:
            return "Heladera >=250L Inverter <= $700k"
        if litros >= 230 and precio <= 500_000:
            return "Heladera >=230L económica <= $500k"

    # 2. Lavasecarropas >8kg <= $900.000
    if ("lavasecarropas" in tc or "lavaseca" in tc) and precio <= 900_000:
        tc_ls = "".join(c for c in unicodedata.normalize("NFKD", tc) if not unicodedata.combining(c))
        if not re.search(
            r"\b(turbina|reparacion|service|mantenimiento|motor|plaqueta|placa|tambor|fuelle|"
            r"correa|ruleman|rodamiento|puerta|tapa|resistencia|electrovalvula|presostato|"
            r"manguera|filtro|bomba|repuesto|funda|cobertor|juguete|mini|portatil|por\s+calor)\b",
            tc_ls,
        ):
            m_kg = re.search(r"\b(\d{1,2}(?:[.,]\d)?)\s*(?:kg|k\b|/\d)", t)
            if not (m_kg and float(m_kg.group(1).replace(",", ".")) <= 8.0):
                return "Lavasecarropas >8kg <= $900k"

    # 3. Lavarropas automático >=5kg (sin semiautomáticos, carga manual, clásicos, repuestos ni "desagote auto")
    if "lavarropas" in tc and "lavasecarropas" not in tc and "lavaseca" not in tc:
        tc_sa = "".join(c for c in unicodedata.normalize("NFKD", tc) if not unicodedata.combining(c))
        if not re.search(
            r"\b(semiautomatico|semi[\s\-]+automatico|carga\s+manual|manual|clasico|familia|"
            r"lrdr\w*|ltdr\w*|codini|wanke|steelhome|columbia\s+lsc|turbina|reparacion|service|"
            r"mantenimiento|motor|plaqueta|placa|tambor|fuelle|correa|ruleman|rodamiento|puerta|"
            r"tapa|resistencia|electrovalvula|presostato|manguera|filtro|bomba|mini|portatil|"
            r"paleta|centrifugador|tacho|infantil|juguete|nino|nina|sonido|repuesto|funda)\b",
            tc_sa,
        ):
            m_kg_lav = re.search(r"\b(\d{1,2}(?:[.,]\d)?)\s*kg\b", tc_sa)
            if not (m_kg_lav and float(m_kg_lav.group(1).replace(",", ".")) < 5.0):
                t_sin_des = re.sub(r"desagote\s+auto(?:matico)?", " ", tc_sa)
                es_auto = bool(
                    re.search(r"\b(automatico|inverter|carga\s+frontal|fuzzy|next|concept)\b", t_sin_des)
                    and "concept 5.05" not in t_sin_des
                )
                if es_auto:
                    es_carga_superior = bool(
                        re.search(r"\b(carga\s+superior|c/superior|c\.\s*superior|sup\.|superior|wmcvsl\w*|top\s+load)\b", tc_sa)
                    )
                    if es_carga_superior:
                        if 150_000 <= precio <= 399_999:
                            return "Lavarropas automático carga superior < $400k"
                    else:
                        es_inverter = "inverter" in tc_sa
                        es_marca_top = any(m in tc_sa for m in ("samsung", "lg", "whirlpool", "bosch"))
                        if es_inverter and precio <= 515_000:
                            return "Lavarropas Inverter <= $515k"
                        if es_marca_top and precio <= 499_999:
                            return "Lavarropas marca top < $500k"
                        if precio <= 499_999:
                            return "Lavarropas automático < $500k"

    # 4. Cocinas reales ($120.000 a $340.000)
    if (
        re.search(r"\bcocina\b", t)
        and 120_000 <= precio <= 340_000
        and not any(
            w in tc for w in (
                "anafe", "horno", "campana", "extractor", "purificador", "repuesto",
                "juguete", "infantil", "valija", "set de cocina", "juego de cocina",
                "kit", "combo", "mesada", "mueble", "bajo mesada", "alacena", "isla",
                "aparador", "despensero", "vitrina", "modulado",
                "griferia", "grifería", "bacha", "tabla", "balanza", "robot", "utensilio",
                "sarten", "sartén", "olla", "cuchillo", "cortina", "delantal", "paño",
                "paños", "pano", "panos", "repasador", "repasadores", "servilleta",
                "individual", "agarradera", "manopla", "guante", "textil", "mantel",
                "toalla", "luces", "luz", "sonido", "piezas",
            )
        )
    ):
        return "Cocina <= $340k"

    # 5. Smart TV 4K / QLED por pulgadas (ignora códigos /77 de Philips AR)
    if any(w in t for w in ("tv", "televisor", "smart tv")) and not any(w in tc for w in ("soporte", "control", "rack", "mesa", "tira led", "tiras led")):
        es_4k = any(w in tc for w in ("4k", "uhd", "qled", "oled", "miniled", "mini led"))
        es_qled = any(w in t for w in ("qled", "oled", "miniled", "mini led"))
        t_tv_clean = re.sub(r"/\s*77\b", " ", t)
        m_pulg = re.search(r"\b(50|55|58|60|65|70|75|85)pulg\b", t_tv_clean) or re.search(r"\b(50|55|58|60|65|70|75|85)\b(?!\s*hz)", t_tv_clean)
        if m_pulg and es_4k:
            pulg = int(m_pulg.group(1))
            es_top_tv = bool(re.search(r"\b(samsung|lg|sony|tcl|hisense|philips)\b", t))
            if pulg >= 75 and es_qled:
                if es_top_tv and 500_000 <= precio <= 1_899_999:
                    return f'TV {pulg}" QLED (TOP) < $1.9M'
                if not es_top_tv and 500_000 <= precio <= 1_699_999:
                    return f'TV {pulg}" QLED < $1.7M'
            elif pulg >= 75:
                if es_top_tv and 450_000 <= precio <= 1_750_000:
                    return f'TV {pulg}" 4K (TOP) <= $1.75M'
                if not es_top_tv and 450_000 <= precio <= 1_600_000:
                    return f'TV {pulg}" 4K <= $1.6M'
            elif 65 <= pulg < 75 and es_qled:
                if es_top_tv and precio <= 1_200_000:
                    return f'TV {pulg}" QLED (TOP) <= $1.2M'
                if not es_top_tv and precio <= 1_050_000:
                    return f'TV {pulg}" QLED <= $1.05M'
            elif 65 <= pulg < 75:
                if es_top_tv and precio <= 950_000:
                    return f'TV {pulg}" 4K (TOP) <= $950k'
                if not es_top_tv and precio <= 850_000:
                    return f'TV {pulg}" 4K <= $850k'
            if 55 <= pulg < 65 and es_qled and precio <= 650_000:
                return f'TV {pulg}" QLED <= $650k'
            if 55 <= pulg < 65 and precio <= 580_000:
                return f'TV {pulg}" 4K <= $580k'
            if 50 <= pulg < 55 and es_qled and precio <= 550_000:
                return f'TV {pulg}" QLED <= $550k'
            if 50 <= pulg < 55 and precio <= 500_000:
                return f'TV {pulg}" 4K <= $500k'

    # 6. Combos Sommier + Colchón (OBLIGATORIO ambos juntos; excluye cubrecolchón/plegable/inflable/King Koil falso)
    tc_ms = "".join(c for c in unicodedata.normalize("NFKD", normalizar_texto(tc)) if not unicodedata.combining(c))
    if re.search(r"\bsommier\b", tc_ms) and re.search(r"\bcolchon(?:es)?\b", tc_ms) and not EXCLUIR_SOMMIER_RE.search(tc_ms):
        med = clasificar_medida_colchon(tc_ms)
        if med == "king" and 220_000 <= precio <= 599_999:
            return "Sommier + Colchón King < $600k"
        if med == "queen" and 180_000 <= precio <= 499_999:
            return "Sommier + Colchón Queen < $500k"
        if med == "2p" and 150_000 <= precio <= 449_999:
            return "Sommier + Colchón 2 / 2 1/2 plazas < $450k"
        if med == "1pm" and 110_000 <= precio <= 339_999:
            return "Sommier + Colchón 1 1/2 plaza < $340k"
        if med == "1p" and 80_000 <= precio <= 249_999:
            return "Sommier + Colchón 1 plaza < $250k"

    # 6b. Colchones solos (sin sommier, sin cubrecolchón, sin inflables ni boludeces)
    if re.search(r"\bcolchon(?:es)?\b", tc_ms) and not re.search(r"\bsommier\b", tc_ms) and not EXCLUIR_COLCHON_RE.search(tc_ms):
        med = clasificar_medida_colchon(tc_ms)
        if med == "king" and 120_000 <= precio <= 349_999:
            return "Colchón King < $350k"
        if med == "queen" and 80_000 <= precio <= 199_999:
            return "Colchón Queen < $200k"
        if med == "2p" and 60_000 <= precio <= 159_999:
            return "Colchón 2 / 2 1/2 plazas < $160k"
        if med == "1pm" and 40_000 <= precio <= 119_999:
            return "Colchón 1 1/2 plaza < $120k"
        if med == "1p" and 25_000 <= precio <= 69_999:
            return "Colchón 1 plaza < $70k"

    # 7. Aire Split Inverter por FRIGORÍAS reales (sin unidad exterior/interior, controles, reparación ni portátiles)
    if ("aire acondicionado" in tc_ms or "split" in tc_ms) and "inverter" in tc_ms and not re.search(
        r"\b(unidad\s+exterior|unidad\s+interior|evaporadora|condensadora|compresor|plaqueta|placa|"
        r"reparacion|service|mantenimiento|portatil|ventana|control\s+remoto|soporte|mensula|"
        r"kit\s+(?:de\s+)?instalacion|cano|funda|repuesto|deflector|motor|turbina)\b",
        tc_ms,
    ):
        fg = extraer_frigorias_aire(t) or extraer_frigorias_aire(tc)
        if fg >= 5000 and 450_000 <= precio <= 1_349_999:
            return f"Aire Split Inverter {fg}fg < $1.35M"
        if 4500 <= fg < 5000 and 400_000 <= precio <= 1_099_999:
            return f"Aire Split Inverter {fg}fg < $1.1M"
        if 4000 <= fg < 4500 and 350_000 <= precio <= 899_999:
            return f"Aire Split Inverter {fg}fg < $900k"
        if 3000 <= fg < 4000 and 280_000 <= precio <= 699_999:
            return f"Aire Split Inverter {fg}fg < $700k"
        if 2000 <= fg < 3000 and 250_000 <= precio <= 599_999:
            return f"Aire Split Inverter {fg}fg < $600k"

    # 8. Freidora de aire >=6L <= $90.000
    if any(w in tc for w in ("freidora de aire", "airfryer", "air fryer")) and precio <= 90_000:
        if any(w in t for w in ("6lt", "6.5lt", "7lt", "7.5lt", "8lt", "9lt", "doble")):
            return "Airfryer >=6L <= $90k"

    # 9. Pañales pack grande (>=48u y <= $220 c/u)
    if any(w in tc for w in ("pañal", "panal", "pañales")):
        m_u = re.search(r"\b(\d{2,3})\s*(?:u|ud|un|unid|unidades)\b", t)
        if m_u:
            cant = int(m_u.group(1))
            if cant >= 48 and (precio / cant) <= 220:
                return f"Pañales {cant}u <= $220 c/u"

    # 10. Zapatillas Marca Top adulto <= $50.000
    if "zapatilla" in t and not es_calzado_o_ropa_ninos(titulo, categoria) and any(m in t for m in MARCAS_CALZADO_TOP) and precio <= 50_000:
        return "Zapatillas marca top <= $50k"

    # 11. Bicicletas: ESTRICTAMENTE Rodado 29 y NADA de BMX / otros rodados / accesorios
    if "bicicleta" in tc and not any(
        w in tc for w in (
            "casco", "inflador", "pedal", "pedales", "asiento", "cubierta", "camara", "cámara",
            "cadena", "luz", "luces", "candado", "porta", "soporte", "guante", "funda",
            "canasto", "guardabarro", "rueditas", "bolso", "mochila", "caramañola",
            "horquilla", "stem", "manubrio", "freno solo", "repuesto", "fija", "spinning",
            "sin pedales", "camicleta", "infantil", "niño", "niña", "triciclo",
        )
    ) and not re.search(
        r"\b(bmx|freestyle|dirt\s*jump|trial|fixie|playera|paseo|plegable|"
        r"(?:r|rod(?:ado)?\.?)\s*(?:12|14|16|18|20|24|26|27(?:[.,]5)?|28|700))\b",
        tc_ms,
    ):
        es_r29 = bool(re.search(r"\b(?:r29|r\.?\s*29|rodado\s*29|rod\.?\s*29|29\s*pulg|29er|mtb\s*29)\b", tc_ms))
        if es_r29:
            es_carbono = any(w in tc for w in ("fibra de carbono", "cuadro de carbono", "cuadro carbono", "carbono"))
            if es_carbono and not re.search(r"\b(php|mbc066)\b", tc_ms) and 300_000 <= precio <= 1_500_000:
                return "Bicicleta R29 cuadro fibra de carbono <= $1.5M"
            es_hidraulica = any(w in tc for w in ("hidraulico", "hidráulico", "hidraulicos", "hidráulicos"))
            if es_hidraulica and 80_000 <= precio <= 350_000:
                return "Bicicleta R29 frenos hidráulicos <= $350k"
            if 70_000 <= precio <= 200_000:
                return "Bicicleta R29 <= $200k"

    # 12. Tablets (100% nuevas — nada de usado/reacondicionado; Idea Tab 11 < $520k | Media-Alta/Alta < $650k)
    if ("tablet" in tc or "ipad" in tc or "galaxy tab" in tc or "redmi pad" in tc or "poco pad" in tc or "xiaomi pad" in tc) and not re.search(
        r"\b(funda|vidrio|templado|cargador|cable|lapiz\s+para|stylus\s+para|teclado\s+para|soporte|protector|"
        r"usad[oa]|reacondicionad[oa]|refurbished|renovad[oa]|renewed|remanufacturad[oa]|exhibicion|caja\s+abierta|outlet)\b",
        tc_ms,
    ):
        _tab_sin_exp = texto_sin_ram_virtual(tc_ms)
        _tab_es_4gb = bool(re.search(r"\b4\s*gb\b", _tab_sin_exp) and not re.search(r"\b(?:6|8|12|16)\s*gb\b", _tab_sin_exp))
        if not _tab_es_4gb and re.search(r"\blenovo\s+idea\s*tab\b.*\b11(?:pulg|\b)|\bidea\s*tab\s*11(?:pulg|\b)", tc_ms) and 200_000 <= precio <= 519_999:
            return "Lenovo Idea Tab 11 < $520k"
        es_tablet_gama_alta = bool(
            (re.search(r"\bipad\b", tc_ms) and not re.search(r"\b(ipad\s*[2-8]\b|a1822|a1893|a2197|32\s*gb|16\s*gb|mini\s*[1-5])\b", tc_ms))
            or re.search(r"\bgalaxy\s*tab\s*s(?:8|9|10|11)\b", tc_ms)
            or re.search(r"\b(xiaomi\s+pad\s*[67]|redmi\s+pad\s+(?:pro|se\s+8\.7\s+no)|poco\s+pad|tab\s+p1[12]\s*pro|tab\s+p12|yoga\s+tab)\b", tc_ms)
            or (
                any(m in tc for m in MARCAS_TABLET_TOP)
                and re.search(r"\b(?:8|12|16)\s*gb\b", tc_ms)
                and re.search(r"\b(2\.5k|3k|3\.2k|oled|amoled|144\s*hz)\b", tc_ms)
            )
        )
        if es_tablet_gama_alta and 220_000 <= precio <= 649_999:
            return "Tablet Gama Media-Alta / Alta < $650k"
        if any(m in tc for m in MARCAS_TABLET_TOP):
            tiene_8gb_plus = bool(re.search(r"\b(?:8|12|16)gb\b", t))
            tiene_6gb = bool(re.search(r"\b6gb\b", t))
            tiene_4gb = bool(re.search(r"\b4gb\b", t))
            es_panel_top = any(w in t for w in ("120hz", "144hz", "oled", "amoled", "2.5k", "3k"))
            tiene_chip_top = any(p in t for p in BUENOS_PROCESADORES_CELU_TABLET)
            if tiene_8gb_plus and (es_panel_top or tiene_chip_top or "ipad" in t) and precio <= 420_000:
                return "Tablet 8GB+ 120Hz/Chip Top <= $420k"
            if tiene_8gb_plus and precio <= 300_000:
                return "Tablet 8GB+ RAM <= $300k"
            if tiene_6gb and precio <= 230_000:
                return "Tablet 6GB RAM <= $230k"
            if tiene_4gb and precio <= 130_000:
                return "Tablet 4GB RAM <= $130k"

    # 13. Caloventor 2000W <= $18.000 (sin accesorios/repuestos)
    if "caloventor" in t and ("2000w" in t or "2000 w" in t) and precio <= 18_000 and not any(
        w in tc for w in ("repuesto", "soporte", "funda", "resistencia", "motor")
    ):
        return "Caloventor 2000W <= $18k"

    # 14. Celulares (Flagships S25+, Gama Alta, Media-Alta, 8/256 real, 4/256 económico)
    tier_celu, label_celu = detectar_celular_target(titulo, categoria, precio)
    if tier_celu:
        return label_celu

    # 15. Impresora 3D de marca <= $250.000 (sin EXO, filamentos ni accesorios)
    if (
        "impresora 3d" in tc
        and "exo" not in tc
        and not any(
            w in tc for w in (
                "filamento", "pla", "petg", "abs", "resina", "boquilla", "nozzle",
                "cama caliente", "repuesto", "extrusor", "kit", "sensor", "soporte",
                "base", "funda", "herramienta", "espatula", "espátula", "bolsa",
            )
        )
        and any(
            m in tc for m in (
                "bambu", "creality", "ender", "anycubic", "elegoo", "prusa",
                "artillery", "flashforge", "qidi", "sovol", "voron", "two trees", "kingroon",
            )
        )
        and precio <= 250_000
    ):
        return "Impresora 3D de marca <= $250k"

    # 16. Consolas PS5 / Xbox Series X / Xbox Series S (solo consola, sin joysticks ni accesorios)
    if not any(
        w in tc for w in (
            "joystick", "control", "dualsense", "mando", "juego", "game", "fc24", "fc25", "fc26",
            "fifa", "gta", "gift card", "tarjeta", "suscripcion", "suscripción", "plus", "game pass",
            "auricular", "headset", "cargador", "dock", "base", "soporte", "funda", "skin",
            "volante", "cable", "camara", "cámara", "vr2", "portal", "lector", "tapa", "faceplate",
            "cooler", "ventilador", "repuesto", "caja vacia", "reparacion", "reparación", "upgrade", "servicio", "mantenimiento", "fight stick", "stick", "arcade",
        )
    ):
        if any(w in tc for w in ("ps5", "playstation 5")) and "consola" in tc and precio <= 1_500_000:
            return "Consola PS5 <= $1.5M"
        if "xbox series x" in tc and "consola" in tc and precio <= 1_500_000:
            return "Consola Xbox Series X <= $1.5M"
        if "xbox series s" in tc and "consola" in tc and precio <= 850_000:
            return "Consola Xbox Series S <= $850k"

    # 17. Monitores: 4K < $400k | >310Hz < $275k | QHD/2K < $260k | 240-309Hz < $205k | 180-239Hz < $175k | 24" < $85k | 21"-22" < $70k | <=20" < $55k
    if re.search(r"\bmonitor\b", t) and not _es_monitor_accesorio(tc):
        pulg_m = _pulgadas_monitor(t)
        if pulg_m is None or pulg_m >= 18.0:
            m_hz = re.search(r"\b(\d{3})\s*hz\b", t)
            if _es_monitor_4k_real(t) and precio <= 399_999:
                return "Monitor 4K < $400k"
            if m_hz and int(m_hz.group(1)) > 310 and precio <= 274_999:
                return "Monitor >310Hz < $275k"
            if "27dq721" in t:
                return "Monitor KTC 27DQ721 <= $225k" if precio <= 225_000 else None
            if _es_monitor_qhd_real(t) and precio <= 259_999:
                return "Monitor QHD/2K < $260k"
            if m_hz and 240 <= int(m_hz.group(1)) <= 309 and precio <= 204_999:
                return "Monitor 240Hz-309Hz < $205k"
            if m_hz and 180 <= int(m_hz.group(1)) <= 239 and precio <= 174_999:
                return "Monitor 180Hz-239Hz < $175k"
            if pulg_m is not None and 18.0 <= pulg_m <= 20.5 and 20_000 <= precio <= 54_999:
                return 'Monitor <=20" < $55k'
            if pulg_m is not None and 20.5 < pulg_m <= 22.5 and 25_000 <= precio <= 69_999:
                return 'Monitor 21"-22" < $70k'
            if pulg_m is not None and 22.5 < pulg_m <= 24.5 and 25_000 <= precio <= 84_999:
                return 'Monitor 24" < $85k'

    # 18. Coleccionables / Figuras originales / LEGO
    tag_col = detectar_coleccionable_target(titulo, precio)
    if tag_col:
        return tag_col

    # 19. Paletas de pádel / Raquetas de tenis (solo gangas de marca top, sin accesorios ni junior)
    tag_pal = detectar_paleta_raqueta_target(titulo, precio)
    if tag_pal:
        return tag_pal

    # 20. Pendrives USB (64GB < $13k, 128GB < $25k, 256GB < $40k)
    if re.search(r"\b(pendrive|pen\s*drive|memoria\s+usb)\b", t) and not re.search(
        r"\b(funda|estuche|adaptador|cable|hub|lector|micro\s*sd|sdhc|sdxc|tarjeta|disco|ssd|nvme|duplicador)\b",
        tc,
    ):
        if re.search(r"\b256\s*gb\b", t) and 5_000 <= precio <= 39_999:
            return "Pendrive 256GB < $40k"
        if re.search(r"\b128\s*gb\b", t) and 3_000 <= precio <= 24_999:
            return "Pendrive 128GB < $25k"
        if re.search(r"\b64\s*gb\b", t) and 2_000 <= precio <= 12_999:
            return "Pendrive 64GB < $13k"

    # 21. Notebooks Gamer RTX (< $1.55M) y últimas generaciones
    if re.search(r"\b(notebook|laptop)\b", t) and not re.search(
        r"\b(cargador|fuente|bateria|batería|mochila|base|cooler|funda|estuche|"
        r"repuesto|teclado|pantalla|display|chromebook|cable|adaptador|soporte|"
        r"usad[oa]|reacondicionado|refurbished)\b",
        tc,
    ):
        if re.search(r"\brtx\s*(?:2050|3050|3060|3070|3080|4050|4060|4070|4080|4090|5050|5060|5070|5080|5090)?\b", tc_ms) and 600_000 <= precio <= 1_549_999:
            return "Notebook Gamer RTX < $1.55M"
        es_nueva_gen = bool(re.search(
            r"\b(?:i[357][\s\-]?1[34]\d{2,3}[a-z]*|1[34](?:va|th)\s*gen|"
            r"core\s*(?:ultra\s*)?[357]\s*(?:1\d{2}|2\d{2})[a-z]*|core\s+ultra\s*[57]|"
            r"ryzen\s*(?:ai\s*)?[357][\s\-]?(?:7\d{3}|8\d{3}|9\d{3}|3\d{2})[a-z]*|"
            r"r[357][\s\-]?(?:7\d{3}|8\d{3}|9\d{3})[a-z]*)\b",
            tc,
        ))
        if es_nueva_gen:
            if re.search(r"\b(i7|r7|ryzen\s*(?:ai\s*)?7|ultra\s*7|core\s*7)\b", tc) and 550_000 <= precio <= 1_350_000:
                return "Notebook i7/R7 nueva gen <= $1.35M"
            if re.search(r"\b(i5|r5|ryzen\s*(?:ai\s*)?5|ultra\s*5|core\s*5)\b", tc) and 400_000 <= precio <= 1_000_000:
                return "Notebook i5/R5 nueva gen <= $1M"
            if re.search(r"\b(i3|r3|ryzen\s*(?:ai\s*)?3|ultra\s*3|core\s*3)\b", tc) and 300_000 <= precio <= 750_000:
                return "Notebook i3/R3 nueva gen <= $750k"

    # 22. Periféricos gamer: teclados magnéticos/mecánicos y mouse (topes separados para marcas top vs genéricas)
    if re.search(r"\bteclado\b", t) and not re.search(r"\b(switch(?:es)?|keycap(?:s)?|cable|funda|combo|pad|mousepad|soporte|reposamuneca|tablet|ipad)\b", tc_ms):
        es_top_per = bool(MARCAS_TOP_PERIFERICOS_RE.search(tc_ms))
        es_mag = bool(re.search(r"\b(magnetico|magnetic|hall\s*effect|he\d*)\b", tc_ms))
        es_mec = bool(re.search(r"\b(mecanico|mechanical)\b", tc_ms)) and not es_mag
        if es_mag:
            if es_top_per and 20_000 <= precio <= 95_000:
                return "Teclado Magnético Marca Top <= $95k"
            if not es_top_per and 15_000 <= precio <= 45_000:
                return "Teclado Magnético/HE <= $45k"
        if es_mec:
            if es_top_per and 15_000 <= precio <= 55_000:
                return "Teclado Mecánico Marca Top <= $55k"
            if not es_top_per and 10_000 <= precio <= 26_000:
                return "Teclado Mecánico <= $26k"
    if re.search(r"\bmouse\b", t) and not re.search(r"\b(pad|mousepad|skates?|grip|cable|receiver|dongle|bateria|repuesto|combo)\b", tc_ms):
        es_mouse_entrada = bool(re.search(
            r"\b(m170|m185|m220|m280|m90|g203|g102|essential|deathadder\s+essential|"
            r"harpoon|katar|pulsefire\s+core|rival\s+3|basilisk\s+x)\b",
            tc_ms,
        ))
        es_mouse_sensor_top = bool(re.search(
            r"\b(superlight|g\s*pro|hero\s*25k|hero\s*2|g502\s*x|g502\s*hero|focus\s*pro|focus\+|"
            r"viper\s*v[23]|viper\s+ultimate|deathadder\s*v3|basilisk\s*v3|"
            r"paw\s*3395|3395|3950|3955|pulsar|lamzu|zowie|endgame\s+gear|op1|xm2|finalmouse)\b",
            tc_ms,
        ))
        if not es_mouse_entrada and es_mouse_sensor_top and 20_000 <= precio <= 75_000:
            return "Mouse Gamer Marca Top <= $75k"

    # 23. Sillas Gamer Marca Top < $300k
    if re.search(r"\bsilla\b", tc_ms) and re.search(r"\b(gamer|gaming|ergonomica)\b", tc_ms) and not re.search(
        r"\b(ruedas?|piston|base|estrella|apoyabrazos|almohadon|cojin|funda|alfombra|repuesto|escritorio|mesa|infantil|kids|nino)\b",
        tc_ms,
    ):
        if re.search(
            r"\b(corsair|razer|dxracer|akracing|secretlab|cougar|vertagear|noblechairs|"
            r"asus\s+rog|msi|cooler\s+master|thermaltake|thunderx3|aerocool|redragon|herman\s+miller|logitech)\b",
            tc_ms,
        ) and 90_000 <= precio <= 299_999:
            return "Silla Gamer Marca Top < $300k"

    # 24. Auriculares Gamer (2 tiers: Marca Top vs Buenas Specs; sin oficina/diademas H390)
    if re.search(r"\b(auricular(?:es)?|headset|audifonos?)\b", tc_ms) and not re.search(
        r"\b(soporte|stand|almohadillas?|earpads?|cable|adaptador|splitter|funda|estuche|dongle|receptor|repuesto|microfono\s+solo|vincha\s+de\s+repuesto|"
        r"h110|h111|h151|h340|h390|h540|h570|h600|h800|zone\s*(?:vibe|300|learn|wired)|diadema|call\s*center|oficina|escolar|manos\s*libres|vincha\s+usb\s+oficina)\b",
        tc_ms,
    ):
        es_auri_top = bool(re.search(
            r"\b(hyperx|logitech|razer|steelseries|corsair|astro|sennheiser|epos|"
            r"audio[\-\s]?technica|beyerdynamic|asus\s+rog|sony\s+inzone|jbl\s+quantum|turtle\s+beach)\b",
            tc_ms,
        ))
        es_auri_wireless = bool(re.search(
            r"\b(wireless|inalambric[oa]|bluetooth|lightspeed|slipstream|2\.4\s*ghz)\b",
            tc_ms,
        ))
        if es_auri_top:
            if es_auri_wireless and 25_000 <= precio <= 85_000:
                return "Auricular Gamer Top Wireless <= $85k"
            if not es_auri_wireless and 18_000 <= precio <= 55_000:
                return "Auricular Gamer Top <= $55k"
        else:
            es_auri_budget_marca = bool(re.search(
                r"\b(redragon|fantech|havit|mchose|vgn|atk|vsg|cougar|cooler\s+master|fifine|kz|moondrop|truthear)\b",
                tc_ms,
            ))
            tiene_buenas_specs = bool(re.search(
                r"\b(wireless|inalambric[oa]|2\.4\s*ghz|7\.1|anc|cancelacion|usb|50\s*mm|53\s*mm|hi[\-\s]?res|iem)\b",
                tc_ms,
            ))
            if es_auri_budget_marca and tiene_buenas_specs and 10_000 <= precio <= 25_000:
                return "Auricular Gamer Buenas Specs <= $25k"

    # 25. Microondas >20L < $110k
    if re.search(r"\b(horno\s+microondas|microondas)\b", tc_ms) and not re.search(
        r"\b(para\s+microondas|plato|giratorio|puerta|panel|mica|magnetron|esterilizador|biberon|biberones|mamadera|tapa|mueble|porta|repisa)\b",
        tc_ms,
    ):
        m_lt = re.search(r"\b(\d{2})\s*(?:l|lt|lts|litros)\b", tc_ms)
        if (not m_lt or 20 < int(m_lt.group(1)) <= 50) and 45_000 <= precio <= 109_999:
            return "Microondas >20L < $110k"

    # 26. Cafeteras: Cápsulas Nespresso / Dolce Gusto < $160k | Espresso 15-20 bar estándar < $110k
    if re.search(r"\bcafetera\b", tc_ms) and not re.search(
        r"^\s*(?:espumador|aeroccino|filtro|jarra|vaso|taza|portacapsulas?|porta\s*capsulas?|organizador|descalcificador|limpiador|tamper|molinillo|aceite|lubricante|repuesto|capsulas?)\b|"
        r"\b(para\s+cafetera|para\s+nespresso|para\s+dolce|capsulas?\s+de\s+cafe|"
        r"capsulas?\s+compatibles?|pack\s+x?\s*\d+|x\s*\d+\s*capsulas?|"
        r"cafe\s+molido|cafe\s+en\s+grano|granos?\s+de\s+cafe|polvo|descafeinado|"
        r"aeroccino|portacapsulas?|porta\s*capsulas?|organizador|aceite\s+lubricante|"
        r"descalcificador|limpiador|filtro\s+(?:de\s+papel|permanente|repuesto)|jarra\s+(?:de\s+)?repuesto|"
        r"repuesto|junta|anillo|deposito\s+de|tanque\s+de|bandeja\s+de|cuchara|tamper|molinillo|"
        r"moka|italiana|francesa|prensa|embolo|goteo|cafetera\s+de\s+filtro|manual|portatil|12\s*v|juguete|infantil)\b",
        tc_ms,
    ):
        if re.search(
            r"\b(nespresso|dolce\s*gusto|capsulas?|essenza|inissia|pixie|citiz|"
            r"vertuo|genio\s*s|piccolo|minime|mini\s*me|lumio|infinissima|"
            r"krups|delonghi|de\s*longhi|oster\s+prima\s*latte)\b",
            tc_ms,
        ) and 45_000 <= precio <= 159_999:
            return "Cafetera Cápsulas Nespresso/Dolce Gusto < $160k"
        if re.search(r"\b(espresso|expreso|(?:15|19|20)\s*bar(?:es)?)\b", tc_ms) and 40_000 <= precio <= 109_999:
            return "Cafetera Espresso 15-20 Bar < $110k"

    # 27. Relojes de marca (excluye líneas básicas baratas tipo Casio F91/A158/A168/MQ24/W59/MTP-V00x)
    if re.search(r"\breloj\b", tc_ms) and not re.search(
        r"\b(smartwatch|inteligente|de\s+pared|despertador|de\s+mesa|malla|correa|"
        r"estuche|caja|pila|bateria|vidrio|protector|repuesto|infantil|kids|nino)\b",
        tc_ms,
    ) and not re.search(
        r"\b(f[\-\s]?91|f[\-\s]?105|f[\-\s]?201|mq[\-\s]?24|mw[\-\s]?240|mw[\-\s]?59|w[\-\s]?59|"
        r"w[\-\s]?217|w[\-\s]?218|w[\-\s]?800|ae[\-\s]?1000|ae[\-\s]?1200|mrw[\-\s]?200|"
        r"la[\-\s]?20|la[\-\s]?670|lq[\-\s]?139|a158|a159|a168|ca[\-\s]?53|"
        r"mtp[\-\s]?v00[1-6]|ltp[\-\s]?v00[1-6])\b",
        tc_ms,
    ):
        if re.search(r"\b(seiko|citizen|orient|tissot|bulova|hamilton|victorinox)\b", tc_ms) and 45_000 <= precio <= 180_000:
            return "Reloj Marca Top <= $180k"
        if re.search(r"\b(g[\-\s]?shock|edifice)\b", tc_ms) and 45_000 <= precio <= 125_000:
            return "Reloj Casio G-Shock/Edifice <= $125k"
        if "casio" in tc_ms and re.search(r"\b(duro|marlin|mdv[\-\s]?10[67]|mtp[\-\s]?1302)\b", tc_ms) and 35_000 <= precio <= 68_000:
            return "Reloj Casio Duro/MTP-1302 <= $68k"
        if re.search(r"\b(timex|swatch|fossil|tommy\s+hilfiger|festina|skagen|diesel|lacoste)\b", tc_ms) and 30_000 <= precio <= 75_000:
            return "Reloj Marca <= $75k"

    # 28. Smartwatches de gama media/alta (excluye smartbands, modelos viejos, gamas de entrada y ropa Polar/fleece)
    if re.search(
        r"\b(smartwatch|reloj\s+inteligente|galaxy\s+watch|apple\s+watch|"
        r"garmin\s+(?:forerunner|venu|instinct|fenix|vivoactive)|amazfit|"
        r"huawei\s+watch|xiaomi\s+watch|redmi\s+watch|fitbit|"
        r"polar\s+(?:ignite|vantage|pacer|grit\s*x|unite|m430|loop))\b",
        tc_ms,
    ) and not re.search(
        r"\b(malla|correa|funda|carcasa|protector|templado|vidrio|film|cargador|cable|base|soporte|repuesto|infantil|kids|nino|"
        r"campera|buzo|chaleco|pantalon|calza|remera|pullover|sweater|fleece|indumentaria|ropa|abrigo|microfleece|microchill|half\s*zip|"
        r"polar\s+(?:hombre|mujer|unisex|tech|micro|quest|fast|ali|full\s*zip)|"
        r"band\b|smart\s*band|mi\s*band|galaxy\s+fit\s*[123]?|"
        r"redmi\s+watch\s*(?:[123]\b|3\s+active|4\s+active|5\s+active|5\s+lite|lite|active)|"
        r"mi\s+watch\s+lite|amazfit\s+(?:bip\s*(?:[123u]|lite)\b|gts\s*[12]\b|gtr\s*[12]\b)|"
        r"galaxy\s+watch\s*[1-4]\b|apple\s+watch\s*(?:series\s*[1-6]\b|s[1-6]\b|se\s*1\b)|"
        r"haylou|colmi|kieslect|gadnic|noblex|noga|soul|exo|stromberg|zl02|t500|t800|t900|w26|dt\d+|hk\d+)\b",
        tc_ms,
    ):
        if re.search(
            r"\b(apple\s+watch\s*(?:series\s*(?:8|9|10)|s(?:8|9|10)\b|ultra|se\s*2)|"
            r"galaxy\s+watch\s*(?:6|7|ultra|fe)|garmin|huawei\s+watch\s+gt\s*[45]|"
            r"polar\s+(?:ignite|vantage|pacer|grit\s*x|unite|m430|loop))\b",
            tc_ms,
        ) and 75_000 <= precio <= 235_000:
            return "Smartwatch Marca Top <= $235k"
        if re.search(
            r"\b(amazfit\s+(?:gtr\s*[34]|gts\s*[34]|balance|active|cheetah|t[\-\s]?rex|bip\s*5)|"
            r"xiaomi\s+watch\s*(?:s[134]|2\b|2\s*pro)|redmi\s+watch\s*[45]\b|"
            r"huawei\s+watch\s+fit\s*[23]|fitbit\s+(?:versa\s*[34]|sense))\b",
            tc_ms,
        ) and 38_000 <= precio <= 95_000:
            return "Smartwatch Buenas Specs <= $95k"

    # 29. Auriculares Inalámbricos (TWS / Bluetooth) de marca (sin Philips/gama baja)
    if re.search(
        r"\b(auricular(?:es)?|earbuds?|airpods|galaxy\s+buds|buds\s*\d|freebuds|"
        r"wf[\-\s]?1000|wh[\-\s]?1000|wh[\-\s]?ch|tune\s+\d|live\s+\d|tour\s+pro|soundcore)\b",
        tc_ms,
    ) and re.search(
        r"\b(wireless|inalambric[oa]|bluetooth|tws|airpods|galaxy\s+buds|freebuds|buds\s*\d|wf[\-\s]?1000|wh[\-\s]?1000)\b",
        tc_ms,
    ) and not re.search(
        r"\b(funda|estuche\s+para|carcasa|almohadilla|gomita|punta|cable|cargador|repuesto|soporte|stand|solo\s+estuche|caja\s+de\s+carga|"
        r"philips|tat\d+|tah\d+|tune\s*5[012]0|wh[\-\s]?ch5[12]0|redmi\s+buds\s*(?:play|essential|active|4\s+lite|6\s+play))\b",
        tc_ms,
    ):
        if re.search(
            r"\b(airpods\s+pro|airpods\s+[34]|wh[\-\s]?1000xm\d?|wf[\-\s]?1000xm\d?|bose\s+quietcomfort|"
            r"galaxy\s+buds\s*(?:2\s+pro|3\s+pro|3\b)|sennheiser\s+momentum|beats\s+studio|jbl\s+tour|marshall)\b",
            tc_ms,
        ) and 40_000 <= precio <= 160_000:
            return "Auriculares Inalámbricos Premium <= $160k"
        if re.search(
            r"\b(sony|jbl|samsung|galaxy\s+buds|anker|soundcore|sennheiser|bose|beats|apple|"
            r"airpods|marshall|nothing\s+ear|huawei\s+freebuds|xiaomi\s+buds|redmi\s+buds|"
            r"edifier)\b",
            tc_ms,
        ) and 15_000 <= precio <= 45_000:
            return "Auriculares Inalámbricos Marca <= $45k"

    # 30. Impresoras WiFi color (Sistema Continuo < $280k | Multifuncional < $200k; sin monocromo ni insumos)
    if re.search(r"\b(impresora|multifuncion(?:al)?)\b", tc_ms) and re.search(r"\b(wifi|wi[\-\s]?fi|inalambric[oa])\b", tc_ms) and not re.search(
        r"^\s*(?:tinta|botella|kit\s+de\s+tinta|pack\s+tinta|cartucho|toner|cabezal|papel|resma)\b|"
        r"\b(cartucho|tinta\s+para|botellas?\s+de\s+tinta|kit\s+de?\s+tintas?|pack\s+x?\s*\d*\s*tintas?|"
        r"toner|resma|papel|cabezal|almohadilla|reset|chip|cable|fuente|transformador|"
        r"bandeja|rodillo|fusor|drum|tambor|unidad\s+de\s+imagen|correa|engranaje|repuesto|"
        r"reparacion|service|funda|soporte|mesa|termica|comanda|ticket|etiqueta|etiquetadora|"
        r"portatil|bolsillo|instantanea|3d|filamento|pla\b|resina|monocromatic[oa]|blanco\s+y\s+negro|"
        r"laser\s+mono|neverstop|m11\d|m21\d|gm\d{3,4}|hl[\-\s]?\d+|dcp[\-\s]?l\d+|mfc[\-\s]?l\d+|"
        r"laserjet\s+(?:pro\s+)?m\d+|usad[oa]|reacondicionad[oa]|sin\s+cabezal|para\s+repuesto)\b",
        tc_ms,
    ):
        if re.search(
            r"\b(sistema\s+continuo|ecotank|ink\s*tank|smart\s*tank|megatank|"
            r"pixma\s+g[234567]\d{2,3}|epson\s+l[34568]\d{2,3}|brother\s+dcp[\-\s]?t\d{3,4}|"
            r"hp\s+(?:smart\s+tank|gt\d{3,4}))\b",
            tc_ms,
        ) and 70_000 <= precio <= 279_999:
            return "Impresora Sistema Continuo WiFi Color < $280k"
        if re.search(
            r"\b(multifuncion(?:al)?|3\s*en\s*1|all[\-\s]?in[\-\s]?one|escanea|copia|"
            r"deskjet\s+(?:ink\s+advantage|27\d\d|28\d\d|41\d\d|42\d\d)|"
            r"pixma\s+(?:mg|ts|tr)\d+|epson\s+xp[\-\s]?\d+)\b",
            tc_ms,
        ) and 45_000 <= precio <= 199_999:
            return "Impresora Multifuncional WiFi Color < $200k"

    # 31. Gabinetes Gamer Marca Top (excluye coolers/fans/accesorios)
    if re.search(r"\bgabinete\b", tc_ms) and not re.search(
        r"^\s*(?:cooler|refrigeracion|ventilador|fan|kit\s+cooler|pack\s+cooler)\b|"
        r"\b(?:cooler|refrigeracion|ventilador|fan)s?\s+(?:para\s+|de\s+)?gabinete\b|"
        r"\b(tira\s+led|controladora|hub|filtro\s+antipolvo|soporte\s+gpu|riser|"
        r"panel\s+lateral|repuesto|kit\s+teclado|combo\s+gabinete)\b",
        tc_ms,
    ):
        if re.search(
            r"\b(corsair|nzxt|lian\s+li|fractal|be\s+quiet|phanteks|hyte|"
            r"asus\s+(?:rog|tuf|ap201|a21|a31)|msi\s+(?:mag|mpg))\b",
            tc_ms,
        ) and 35_000 <= precio <= 84_999:
            return "Gabinete Gamer Premium < $85k"
        if re.search(
            r"\b(cooler\s+master|thermaltake|deepcool|cougar|xpg|antec|silverstone)\b",
            tc_ms,
        ) and 30_000 <= precio <= 64_999:
            return "Gabinete Gamer Marca Top < $65k"

    # 32. Neumáticos de auto nuevos R13–R17 (estándar vs Marca Top; sin herramientas, servicios, usados ni DOT viejo <=2024)
    m_neu = re.search(r"\b(1[4-9]5|2[0-9]5)\s*/\s*([3-8][05])\s*(?:z?r|r\b|/|\s|-)\s*(1[3-7])(?:\b|c)", tc_ms)
    if m_neu and not re.search(
        r"\b(banco|rectificador|martillo|pistola|llave|clavadora|amoladora|taladro|"
        r"compresor|inflador|criquet|gato|silla|alineacion|balanceo|rotacion|colocacion|"
        r"servicio|camara\b|llanta\s+sola|taza\s+de\s+rueda|cubre\s+rueda|"
        r"cadenas?\s+(?:de|para)\s+nieve|parche|tarugo|valvula|moto|cuatriciclo|bicicleta|"
        r"carretilla|tractor|autoelevador|producto\s+test|usad[oa]|recapad[oa]|reconstruid[oa]|"
        r"vulcanizad[oa]|detalle|falla|outlet|exhibicion)\b|"
        r"\bdot\s*(?:201\d|202[0-4]|\d{2}(?:1\d|2[0-4])\b)|\b(?:fabricacion|ano)\s*(?:201\d|202[0-4])\b",
        tc_ms,
    ):
        rod = int(m_neu.group(3))
        es_neu_top = bool(re.search(
            r"\b(michelin|bridgestone|pirelli|goodyear|continental|dunlop|yokohama|"
            r"hankook|firestone|bfgoodrich|kumho|toyo|falken|nexen)\b",
            tc_ms,
        ))
        caps_std = {13: 64_999, 14: 74_999, 15: 84_999, 16: 94_999, 17: 119_999}
        mins_std = {13: 28_000, 14: 32_000, 15: 36_000, 16: 42_000, 17: 50_000}
        caps_top = {13: 81_999, 14: 94_999, 15: 109_999, 16: 129_999, 17: 159_999}
        mins_top = {13: 35_000, 14: 40_000, 15: 45_000, 16: 52_000, 17: 62_000}
        if es_neu_top and mins_top[rod] <= precio <= caps_top[rod]:
            return f"Neumático R{rod} Marca Top < ${round((caps_top[rod] + 1) / 1000)}k"
        if not es_neu_top and mins_std[rod] <= precio <= caps_std[rod]:
            return f"Neumático R{rod} < ${round((caps_std[rod] + 1) / 1000)}k"

    # 33. Cascos de moto con certificación ECE 22.06 (nuevos y fabricación reciente)
    if re.search(r"\bcasco\b", tc_ms) and re.search(r"\bece\s*(?:r?\s*)?22[\.\-\s]*06\b", tc_ms) and not re.search(
        r"\b(visor|mica|pinlock|intercomunicador|funda|bolso|soporte|mentonera|almohadilla|"
        r"interior|repuesto|tornillo|mecanismo|antiparra|guante|campera|baul|bicicleta|"
        r"ciclismo|mtb|skate|ski|obra|industrial|nino|kids|infantil|usad[oa]|exhibicion|"
        r"detalle|falla|outlet)\b|\b(?:fabricacion|ano)\s*(?:201\d|202[0-4])\b",
        tc_ms,
    ):
        es_casco_top = bool(re.search(
            r"\b(ls2|mt\s+helmets|\bmt\b|hjc|agv|shoei|arai|shark|nolan|bell|"
            r"scorpion|kyt|airoh|caberg|nexx|schuberth|icon|alpinestars)\b",
            tc_ms,
        ))
        if re.search(r"\b(rebatible|modular|flip[\-\s]?up)\b", tc_ms):
            if es_casco_top and 60_000 <= precio <= 194_999:
                return "Casco Rebatible ECE 22.06 Top < $195k"
            if not es_casco_top and 45_000 <= precio <= 134_999:
                return "Casco Rebatible ECE 22.06 < $135k"
        elif re.search(r"\b(cross|enduro|motocross|off[\-\s]?road|dual)\b", tc_ms):
            if es_casco_top and 55_000 <= precio <= 174_999:
                return "Casco Cross ECE 22.06 Top < $175k"
            if not es_casco_top and 40_000 <= precio <= 124_999:
                return "Casco Cross ECE 22.06 < $125k"
        elif re.search(r"\b(abierto|jet\b|open\s+face)\b", tc_ms):
            if es_casco_top and 35_000 <= precio <= 94_999:
                return "Casco Jet ECE 22.06 Top < $95k"
            if not es_casco_top and 25_000 <= precio <= 74_999:
                return "Casco Jet ECE 22.06 < $75k"
        else:
            if es_casco_top and 50_000 <= precio <= 154_999:
                return "Casco Integral ECE 22.06 Top < $155k"
            if not es_casco_top and 35_000 <= precio <= 109_999:
                return "Casco Integral ECE 22.06 < $110k"

    # 34. Parlantes Bluetooth de marca (sin radio reloj, accesorios ni imitación)
    if re.search(
        r"\b(parlante|altavoz|speaker|jbl\s+(?:go|clip|flip|charge|xtreme|boombox|partybox)|"
        r"marshall\s+(?:willen|emberton|middleton|acton|stanmore)|sony\s+(?:srs|ult\s+field)|"
        r"bose\s+soundlink)\b",
        tc_ms,
    ) and not re.search(
        r"\b(funda|estuche|cargador|cable|soporte|tripode|correa|bateria\s+de\s+repuesto|"
        r"repuesto|reparacion|placa|radio\s+reloj|despertador|horizon|imitacion|generico|"
        r"simil|tipo\s+jbl|replica|auricular|barra\s+de\s+sonido|soundbar|techo|embutir|"
        r"6x9|tweeter|subwoofer\s+auto|para\s+auto)\b",
        tc_ms,
    ):
        if re.search(r"\b(jbl\s+go\s*[34]|srs[\-\s]?xb100)\b", tc_ms) and 15_000 <= precio <= 63_000:
            return "Parlante BT JBL Go / Sony XB100 <= $63k"
        if re.search(r"\bjbl\s+clip\s*[45]\b", tc_ms) and 20_000 <= precio <= 82_500:
            return "Parlante BT JBL Clip <= $82.5k"
        if re.search(r"\b(jbl\s+flip\s*[67]|ult\s+field\s*1|srs[\-\s]?xe200)\b", tc_ms) and 40_000 <= precio <= 172_500:
            return "Parlante BT JBL Flip / Sony <= $172.5k"
        if re.search(r"\b(jbl\s+charge\s*[56]|marshall\s+(?:emberton|willen)|bose\s+soundlink\s+flex)\b", tc_ms) and 60_000 <= precio <= 247_500:
            return "Parlante BT Charge/Marshall/Bose <= $247.5k"
        if re.search(r"\b(jbl\s+xtreme\s*[34]|marshall\s+(?:acton|stanmore|middleton)|ult\s+field\s*7)\b", tc_ms) and 100_000 <= precio <= 420_000:
            return "Parlante BT Xtreme/Marshall <= $420k"
        if re.search(r"\b(jbl\s+(?:boombox\s*3|partybox))\b", tc_ms) and 140_000 <= precio <= 675_000:
            return "Parlante BT JBL Boombox/Partybox <= $675k"

    # 35. Herramientas inalámbricas 18V/20V marca top (topes BIEN bajos = solo gangas reales, sin solo cuerpo/accesorios)
    if re.search(r"\b(dewalt|makita|bosch|milwaukee|metabo|einhell)\b", tc_ms) and re.search(
        r"\b(18\s*v|20\s*v)\b", tc_ms
    ) and re.search(
        r"\b(taladro|atornillador|percutor|amoladora|llave\s+de\s+impacto|rotomartillo|sierra\s+circular|sierra\s+caladora)\b",
        tc_ms,
    ) and not re.search(
        r"^\s*(?:bateria|cargador|maletin|disco|mecha|hoja)\b|"
        r"\b(sin\s+bateria|solo\s+cuerpo|bare\s+tool|sin\s+cargador|mechas?|brocas?|discos?|puntas?|"
        r"set\s+de|bateria\s+sola|cargador\s+de\s+bateria|cargador\s+18v|cargador\s+20v|maletin\s+vacio|"
        r"bolso|carbon|carbones|mandril|interruptor|rotor|inducido|repuesto|accesorio|hoja\s+de|"
        r"lija|cadena|espada|carretel|tanza|linterna|soplador|aspiradora|12\s*v|3\.6\s*v|4\s*v)\b",
        tc_ms,
    ):
        if re.search(r"\b(dewalt|makita|bosch|milwaukee|metabo)\b", tc_ms) and 50_000 <= precio <= 165_000:
            return "Herramienta 18V/20V Marca Top <= $165k"
        if "einhell" in tc_ms and 35_000 <= precio <= 95_000:
            return "Herramienta 18V Einhell <= $95k"

    t_tit_ms = "".join(c for c in unicodedata.normalize("NFKD", normalizar_texto(t)) if not unicodedata.combining(c))
    # 36. Lavavajillas: matchear SIEMPRE en título (nunca en descripción para no traer lavarropas)
    if re.search(r"\blavavajillas?\b", t_tit_ms) and not re.search(
        r"\b(lavarropas|lavasecarropas|lavaseca|secarropas|semi\s*automatico|semiautomatico|"
        r"para\s+lavavajillas?|apta\s+lavavajillas?|apto\s+lavavajillas?|sal\s+regeneradora|abrillantador|pastillas?\s+lavavajillas?|juguete|infantil)\b|"
        r"^\s*(?:sal|abrillantador|detergente|pastillas?|jabon|tabletas?|limpiador|manguera|canasto|cesto|repuesto|bomba|electrovalvula|funda)\b",
        t_tit_ms,
    ):
        m_cub = re.search(r"\b(\d{1,2})\s*cubiertos?\b", tc_ms)
        cub = int(m_cub.group(1)) if m_cub else 0
        es_compacto = bool(
            (0 < cub <= 8)
            or re.search(r"\b(compacto|portatil|mesada|sobre\s*mesada|sobremesada|[3-6]\s*(?:l|litros))\b", t_tit_ms)
        )
        if es_compacto and 150_000 <= precio <= 309_999:
            return "Lavavajillas Compacto < $310k"
        if (cub >= 12 or (cub == 0 and not es_compacto)) and 220_000 <= precio <= 559_999:
            return "Lavavajillas 12-15+ Cubiertos < $560k"

    # 37. Termotanque eléctrico: >=70L < $290k | 40-69L < $250k (matchear en título)
    if re.search(r"\btermotanque\b", t_tit_ms) and re.search(r"\belectric[oa]\b", t_tit_ms) and not re.search(
        r"^\s*(?:instalacion|servicio|anodo|resistencia|termostato|kit|conexion|soporte|tanque\s+auxiliar|prellenado|valvula)\b|"
        r"\b(instalacion\s+termotanque|para\s+termotanque|prellenado|solar|multigas|gas\s+natural|gas\s+envasado|"
        r"anodo\s+de\s+magnesio|resistencia\s+electrica|repuesto)\b",
        t_tit_ms,
    ):
        m_lit_tt = re.search(r"\b(\d{2,3})\s*(?:l|lt|lts|litros)\b", t_tit_ms) or re.search(r"\b(\d{2,3})\s*(?:l|lt|lts|litros)\b", tc_ms)
        lit_tt = int(m_lit_tt.group(1)) if m_lit_tt else 0
        if lit_tt >= 70 and 120_000 <= precio <= 289_999:
            return f"Termotanque Eléctrico {lit_tt}L < $290k"
        if 40 <= lit_tt < 70 and 100_000 <= precio <= 249_999:
            return f"Termotanque Eléctrico {lit_tt}L < $250k"

    # 38. Hidrolavadora inalámbrica < $45k (con batería, sin solo cuerpo ni lanzas/mangueras/accesorios)
    if re.search(r"\bhidrolavadora\b", tc_ms) and re.search(
        r"\b(inalambric[oa]|bateria|18\s*v|20\s*v|21\s*v|24\s*v|36\s*v|48\s*v)\b", tc_ms
    ) and not re.search(
        r"^\s*(?:lanza|manguera|pico|boquilla|espumero|acople|filtro|pistola\s+de\s+repuesto|bateria|cargador|repuesto)\b|"
        r"\b(sin\s+bateria|solo\s+cuerpo|bare\s+tool|para\s+hidrolavadora|repuesto|acople\s+rapido|espumera\s+para)\b",
        tc_ms,
    ):
        if 15_000 <= precio <= 44_999:
            return "Hidrolavadora Inalámbrica < $45k"

    # 39. Pava eléctrica < $20k (hogar >=1L, sin 12V auto, plegables chicas, juguete ni repuestos)
    if re.search(r"\bpava\b", tc_ms) and re.search(r"\belectric[oa]\b", tc_ms) and not re.search(
        r"\b(12\s*v|24\s*v|auto\b|camion|encendedor|plegable|silicona|viaje|500\s*ml|600\s*ml|0[.,][56]\s*l|"
        r"juguete|infantil|repuesto|base\s+sola|resistencia|tapa\s+para|filtro\s+para)\b",
        tc_ms,
    ):
        if 8_000 <= precio <= 15_999:
            return "Pava Eléctrica < $16k"

    # 40. Monopatín eléctrico >= 500W < $450k (sin infantiles, ruedas ni repuestos)
    if re.search(r"\bmonopatin\b", tc_ms) and re.search(r"\belectric[oa]\b", tc_ms) and not re.search(
        r"\b(infantil|nino|nina|kids|3\s+ruedas|triciclo|juguete|rueda|cubierta|camara|maciza|"
        r"cargador|fuente|bateria\s+para|bateria\s+repuesto|asiento\s+para|bolso|funda|soporte|gancho|freno|pastilla|repuesto)\b",
        tc_ms,
    ):
        m_w_mono = re.search(r"\b([5-9]\d{2}|[1-3]\d{3})\s*w(?:atts)?\b", tc_ms)
        if m_w_mono and int(m_w_mono.group(1)) >= 500 and 150_000 <= precio <= 449_999:
            return f"Monopatín Eléctrico {m_w_mono.group(1)}W < $450k"

    # 41. Cámaras de Seguridad WiFi Marca Top (Entrada < $35k | Gama Media 360°/2K/Exterior < $45k)
    if re.search(r"\b(camara|tapo\s+c\d{3}|ezviz\s+(?:c\d|h\d|ty\d)|imou\s+(?:ranger|cruiser|cue|bullet))\b", tc_ms) and re.search(
        r"\b(tp[\-\s]?link|tapo|ezviz|imou|hikvision|dahua|reolink|eufy|ubiquiti|unifi|xiaomi\s+(?:smart\s+camera|mi\s+camera|c[2345]00|cw\d+))\b",
        tc_ms,
    ) and not re.search(
        r"\b(cartel|reja|jaula|protector|soporte|caja\s+estanca|fuente|alimentacion|balun|cable|ficha|"
        r"memoria|micro\s*sd|disco|webcam|camara\s+web|deportiva|gopro|auto|retroceso|endoscopica|juguete|infantil|falsa|simulada|dummy)\b",
        tc_ms,
    ):
        es_cam_media = bool(re.search(
            r"\b(tapo\s+c(?:2\d\d|3\d\d|4\d\d|5\d\d)|ezviz\s+(?:c6|ty1|ty2|c3|c8|h3|h6|h8)|"
            r"imou\s+(?:ranger|cruiser|bullet|rex)|xiaomi\s+(?:c300|c400|c500|cw\d+)|"
            r"360|ptz|domo|motorizada|robotizada|exterior|intemperie|ip6[567]|2k|3k|4k|[3458]\s*mp)\b",
            tc_ms,
        ))
        if es_cam_media and 15_000 <= precio <= 44_999:
            return "Cámara WiFi Gama Media Top < $45k"
        if not es_cam_media and re.search(r"\b(wifi|wi[\-\s]?fi|ip|cloud|tapo\s+c1\d\d|ezviz\s+(?:h1c|c1c|c2c)|imou\s+cue)\b", tc_ms) and 12_000 <= precio <= 34_999:
            return "Cámara WiFi Entrada Top < $35k"

    # 42. Termos de Acero Marca: Stanley < $85k | Waterdog / Coleman / Pro < $40k
    if re.search(r"\btermo\b", tc_ms) and not re.search(
        r"^\s*(?:mate|bombilla|vaso|mug|tumbler|quencher|tapon|pico|funda|matera|bolso|conservadora|repuesto)\b|"
        r"\b(tapon\s+cebador|tapon\s+para|pico\s+cebador|repuesto|para\s+termo|bolso\s+matero|set\s+matero\s+economico|"
        r"imitacion|replica|simil|tipo\s+stanley|generico|plastico|ampolla\s+de\s+vidrio|de\s+vidrio|infantil|juguete|termotanque)\b",
        tc_ms,
    ):
        if re.search(r"\bstanley\b", tc_ms) and 30_000 <= precio <= 84_999:
            return "Termo Stanley < $85k"
        es_termo_pro = bool(
            re.search(r"\b(waterdog|coleman|thermos|contigo|hydro\s*flask|zojirushi|montagne|kambukka|aladdin)\b", tc_ms)
            or ("lumilagro" in tc_ms and re.search(r"\b(acero|inox)\b", tc_ms))
        )
        _es_coleman_bidon = "coleman" in tc_ms and not re.search(r"\b(acero|inox|stainless)\b", tc_ms)
        if _es_coleman_bidon:
            if 5_000 <= precio <= 14_999:
                return "Termo Coleman Plástico/Bidón < $15k"
        elif es_termo_pro and 15_000 <= precio <= 39_999:
            return "Termo Acero Marca Top < $40k"

    # 43. Silla PC / Oficina Ergonómica < $50k
    if re.search(r"\bsilla\b", tc_ms) and re.search(
        r"\b(ergonomic[oa]|oficina|escritorio|pc\b|ejecutiva|gerencial)\b", tc_ms
    ) and not re.search(
        r"^\s*(?:ruedas?|kit\s+x?\s*\d*\s*de\s+ruedas?|piston|estrella|base|apoyabrazos|almohadon|funda|repuesto)\b|"
        r"\b(para\s+silla|comer\s+bebe|de\s+comer|booster|bebe|infantil|nino|kids|camping|playa|jardin|"
        r"plegable|plastico|comedor|cocina|bar\b|taburete|banqueta|estetica|peluqueria|ruedas\s+de\s+goma)\b",
        tc_ms,
    ):
        if 20_000 <= precio <= 49_999:
            return "Silla PC Oficina Ergonómica < $50k"

    # 44. Gama Alta (Hardware tope, OLED, Apple, portátiles, Ultra/Fold, cocina pro, LiDAR, ANC, drones, ruta carbono)
    # 44a. Hardware PC tope (cross-rubro)
    if re.search(r"\brtx\s*5090\b", tc_ms) and 1_500_000 <= precio <= 4_200_000:
        return "GPU GeForce RTX 5090 <= $4.2M"
    if re.search(r"\bryzen\s*9\s*9950x\b", tc_ms) and 300_000 <= precio <= 850_000:
        return "CPU Ryzen 9 9950X <= $850k"
    if re.search(r"\bryzen\s*9\s*9900x\b", tc_ms) and 250_000 <= precio <= 620_000:
        return "CPU Ryzen 9 9900X <= $620k"
    if re.search(r"\bryzen\s*9\s*7950x3d\b", tc_ms) and 300_000 <= precio <= 850_000:
        return "CPU Ryzen 9 7950X3D <= $850k"
    if re.search(r"\bultra\s*7\s*265k\b", tc_ms) and 250_000 <= precio <= 680_000:
        return "CPU Intel Core Ultra 7 265K <= $680k"
    if re.search(r"\bi9[\s\-]?14900k\b", tc_ms) and 250_000 <= precio <= 680_000:
        return "CPU Intel i9-14900K <= $680k"
    if "ddr5" in tc_ms and re.search(r"\b32\s*gb\b", tc_ms) and not re.search(r"\b(so[\-\s]?dimm|notebook|laptop)\b", tc_ms) and 150_000 <= precio <= 650_000:
        return "RAM DDR5 32GB <= $650k"
    if "ddr4" in tc_ms and re.search(r"\b32\s*gb\b", tc_ms) and not re.search(r"\b(so[\-\s]?dimm|notebook|laptop)\b", tc_ms) and 80_000 <= precio <= 320_000:
        return "RAM DDR4 32GB <= $320k"
    if "nvme" in tc_ms and re.search(r"\b4\s*tb\b", tc_ms) and 200_000 <= precio <= 680_000:
        return "NVMe 4TB <= $680k"
    if re.search(r"\bmonitor\b", tc_ms) and not re.search(r"\b(soporte|brazo|base|cable|funda|tv\b|televisor|smart\s*tv)\b", tc_ms):
        if re.search(r"\b(qd[\-\s]?oled|oled)\b", tc_ms) and re.search(r"\b(27|32)\s*(?:\"|pulg|\b)", tc_ms) and 350_000 <= precio <= 950_000:
            return "Monitor OLED 27-32\" <= $950k"
        if re.search(r"\bultrawide\b", tc_ms) and re.search(r"\b34\s*(?:\"|pulg|\b)", tc_ms) and re.search(r"\b(qhd|wqhd|1440p|3440|144\s*hz|165\s*hz|180\s*hz|240\s*hz)\b", tc_ms) and 200_000 <= precio <= 480_000:
            return "Monitor Ultrawide 34\" <= $480k"

    # 44b. TV OLED y 85"
    if re.search(r"\b(tv|smart\s*tv|televisor)\b", tc_ms) and not re.search(r"\b(soporte|control|rack|mesa|deco|box|barra\s+de\s+sonido)\b", tc_ms):
        if re.search(r"\boled\b", t_tit_ms):
            if re.search(r"\b65\s*(?:\"|pulg|\b)", t_tit_ms) and 700_000 <= precio <= 2_100_000:
                return "TV OLED 65\" <= $2.1M"
            if re.search(r"\b55\s*(?:\"|pulg|\b)", t_tit_ms) and 500_000 <= precio <= 1_400_000:
                return "TV OLED 55\" <= $1.4M"
        if re.search(r"\b85\s*(?:\"|pulg|\b)", t_tit_ms) and re.search(r"\b(4k|uhd|qled|miniled)\b", tc_ms) and 900_000 <= precio <= 2_400_000:
            return "TV 85\" 4K <= $2.4M"

    # 44c. MacBook Air/Pro y Notebook Gamer RTX 4060+
    if not re.search(r"\b(funda|carcasa|cargador|cable|adaptador|soporte|mochila|protector|reacondicionad[oa]|usad[oa])\b", t_tit_ms):
        if re.search(r"\bmacbook\s+pro\b", t_tit_ms) and re.search(r"\bm[234]\b", tc_ms) and 1_000_000 <= precio <= 2_400_000:
            return "MacBook Pro M2/M3/M4 <= $2.4M"
        if re.search(r"\bmacbook\s+air\b", t_tit_ms) and re.search(r"\bm[234]\b", tc_ms) and 700_000 <= precio <= 1_650_000:
            return "MacBook Air M2/M3/M4 <= $1.65M"
        if re.search(r"\b(notebook|laptop)\b", t_tit_ms) and re.search(r"\brtx\s*(?:4060|4070|5060|5070)\b", tc_ms) and 800_000 <= precio <= 1_950_000:
            return "Notebook Gamer RTX 4060+ <= $1.95M"

    # 44d. Consolas portátiles / Nintendo
    if not re.search(r"\b(funda|estuche|vidrio|templado|cargador|dock|joy[\-\s]?con|control|mando|juego|juegos|soporte|grip|skin|reparacion)\b", t_tit_ms):
        if re.search(r"\bnintendo\s+switch\s*2\b", t_tit_ms) and 350_000 <= precio <= 780_000:
            return "Nintendo Switch 2 <= $780k"
        if re.search(r"\bswitch\s+oled\b", t_tit_ms) and 200_000 <= precio <= 480_000:
            return "Nintendo Switch OLED <= $480k"
        if re.search(r"\b(steam\s+deck|rog\s+ally|legion\s+go)\b", t_tit_ms) and 400_000 <= precio <= 950_000:
            return "Handheld PC Gamer <= $950k"

    # 44e. Celulares Ultra / Pro Max / Z Fold (< $1.55M)
    if not re.search(r"\b(funda|vidrio|templado|cable|cargador|repuesto|modulo|bateria|carcasa|protector|malla|seguro|usad[oa]|reacondicionad[oa])\b", t_tit_ms):
        if (
            re.search(r"\bgalaxy\s*s2[56]\s*ultra\b", t_tit_ms)
            or re.search(r"\biphone\s*1[67]\s*pro(?:\s*max)?\b", t_tit_ms)
            or re.search(r"\bgalaxy\s*z\s*fold\b", t_tit_ms)
        ) and 750_000 <= precio <= 1_549_999:
            return "Celular Ultra/Fold < $1.55M"

    # 44f. Cocina / Hogar Pro (Superautomática, Horno eléctrico, Anafe inducción/vitro, Robot LiDAR)
    if re.search(r"\bcafetera\b", t_tit_ms) and re.search(r"\b(superautomatica|magnifica|lattego|saeco)\b", tc_ms) and not re.search(r"\b(filtro|repuesto|descalcificador|taza|jarra)\b", t_tit_ms) and 220_000 <= precio <= 649_999:
        return "Cafetera Superautomática < $650k"
    if re.search(r"\bhorno\b", t_tit_ms) and re.search(r"\belectric[oa]\b", t_tit_ms) and not re.search(r"\b(repuesto|bandeja|resistencia|termometro|juguete|gas|microondas)\b", t_tit_ms):
        if re.search(r"\b(empotrable|empotrar)\b", tc_ms) and 100_000 <= precio <= 279_999:
            return "Horno Eléctrico Empotrable < $280k"
        m_hl = re.search(r"\b(\d{2,3})\s*(?:l|lt|lts|litros)\b", tc_ms)
        if m_hl and int(m_hl.group(1)) >= 45 and 45_000 <= precio <= 119_999:
            return "Horno Eléctrico >=45L < $120k"
    if re.search(r"\banafe\b", t_tit_ms) and re.search(r"\b(induccion|vitroceramico|vitrocerámica)\b", tc_ms) and re.search(r"\b4\s*(?:hornallas|zonas|fuegos|quemadores)\b", tc_ms) and 120_000 <= precio <= 379_999:
        return "Anafe Inducción/Vitro 4H < $380k"
    if re.search(r"\baspiradora\s+robot\b", t_tit_ms) and re.search(r"\b(roborock|xiaomi|roomba|dreame|ecovacs)\b", tc_ms) and re.search(r"\b(lidar|mapeo|laser)\b", tc_ms) and not re.search(r"\b(filtro|cepillo|mopa|repuesto|bolsa|bateria)\b", t_tit_ms) and 120_000 <= precio <= 349_999:
        return "Aspiradora Robot LiDAR < $350k"

    # 44g. Audio ANC Tope / Cámaras Acción / Drones
    if not re.search(r"\b(funda|estuche|almohadilla|cable|repuesto|bateria|helice|cargador|soporte|carcasa)\b", t_tit_ms):
        if re.search(r"\b(wh[\-\s]?1000xm[56]|bose\s+(?:qc|quietcomfort)\s+ultra|airpods\s+pro\s*[23])\b", tc_ms) and 120_000 <= precio <= 360_000:
            return "Auriculares ANC Tope <= $360k"
        if re.search(r"\b(gopro\s+hero\s*1[23]|dji\s+osmo\s+(?:action|pocket\s*3))\b", t_tit_ms) and 180_000 <= precio <= 550_000:
            return "Cámara Acción/Vlog Top <= $550k"
        if re.search(r"\bdji\s+mini\s*[34]\b", t_tit_ms) and 300_000 <= precio <= 850_000:
            return "Drone DJI Mini 3/4 <= $850k"

    # 44h. Bici Ruta / Gravel Cuadro Carbono (700c / R28)
    if re.search(r"\b(bicicleta|bici)\b", t_tit_ms) and re.search(r"\b(ruta|gravel)\b", tc_ms) and re.search(r"\b(700c|700\b|r\s*28|r28|rodado\s*28)\b", tc_ms) and re.search(r"\b(carbono|carbon)\b", tc_ms) and not re.search(r"\b(bmx|freestyle|plegable|php|mbc066|casco|horquilla|rueda|cuadro\s+solo|repuesto|asiento|cubierta)\b", t_tit_ms) and 350_000 <= precio <= 1_500_000:
        return "Bici Ruta/Gravel Carbono <= $1.5M"

    return None


CASI_TOPES_VTEX = []


def registrar_casi_tope(tienda, titulo, precio, categoria=""):
    """Registra un producto que quedó <= +5% arriba de un tope (para el resumen universal)."""
    try:
        ct = detectar_casi_tope_target(titulo, precio, categoria)
        if ct:
            CASI_TOPES_VTEX.append((tienda, (titulo or "")[:60], precio, ct))
    except Exception:
        pass


def imprimir_casi_topes_vtex(limite=25):
    """Resumen universal 👀 CASI-TOPE (<= +5%) de todo lo evaluado por el core VTEX."""
    if not CASI_TOPES_VTEX:
        return
    items = sorted(CASI_TOPES_VTEX, key=lambda x: x[3][0])
    print(f"\n👀 Resumen CASI-TOPE (<= +5%): {len(items)} detectadas", flush=True)
    for tienda, tit, precio, (pct, tope, tag) in items[:limite]:
        print(f"   👀 CASI-TOPE (+{pct:.1f}%): {tit} a {pesos(precio)} vs tope {pesos(tope)} [{tag}] ({tienda})", flush=True)


def detectar_casi_tope_target(titulo, precio, categoria="", margen=1.05):
    """Detecta si un producto quedó apenas arriba (<= +5%) de un tope de detectar_precio_target."""
    try:
        p = int(precio)
    except Exception:
        return None
    if p <= 0:
        return None
    if detectar_precio_target(titulo, p, categoria):
        return None
    p_low = max(1, int(p / margen))
    tag = detectar_precio_target(titulo, p_low, categoria)
    if not tag:
        return None
    lo, hi = p_low, p
    for _ in range(9):
        mid = (lo + hi) // 2
        if detectar_precio_target(titulo, mid, categoria):
            lo = mid
        else:
            hi = mid
    if lo <= 0 or lo >= p:
        return None
    pct = (p / lo - 1.0) * 100.0
    if 0 < pct <= (margen - 1.0) * 100.0 + 0.15:
        return (pct, lo, tag)
    return None



def es_relacion_calidad_precio_absurda(titulo, precio, diff_comp=0, cant_grupos=0):
    t = "".join(c for c in unicodedata.normalize("NFKD", normalizar_texto(titulo)) if not unicodedata.combining(c))
    es_colchon_o_sommier = bool(re.search(r"\b(sommier|colchon(?:es)?)\b", t))
    if es_colchon_o_sommier:
        solo_colchon = not re.search(r"\bsommier\b", t)
        if solo_colchon and EXCLUIR_COLCHON_RE.search(t):
            return True
        if not solo_colchon and EXCLUIR_SOMMIER_RE.search(t):
            return True
        med = clasificar_medida_colchon(t)
        if med == "king":
            return precio > (350_000 if solo_colchon else 600_000)
        if med == "queen":
            return precio > (200_000 if solo_colchon else 500_000)
        if med == "1pm":
            return precio > (120_000 if solo_colchon else 340_000)
        if med == "1p":
            return precio > (70_000 if solo_colchon else 250_000)
        return precio > (160_000 if solo_colchon else 450_000)

    if cant_grupos >= 2 and diff_comp >= ESCAPE_DESCUENTO_REAL_PCT:
        return False
    if "lavarropas" in t and "lavasecarropas" not in t and precio > 850_000:
        return True
    if "aire acondicionado" in t and "split" in t and precio > 1_300_000:
        return True
    if any(w in t for w in ("notebook", "laptop", "netbook", "chromebook")):
        if "rtx" in t and precio <= 1_500_000:
            return False
        for patron, tope in REGLAS_NOTEBOOK_MAX.items():
            if re.search(rf"\b{re.escape(patron)}", t) and precio > tope:
                return True
        if "4gb" in t and precio > 300_000:
            return True
    if any(w in t for w in ("freidora de aire", "airfryer", "air fryer")) and precio > 120_000:
        return True
    if any(w in t for w in ("calefactor", "estufa", "convector", "caloventor", "vitroconvector", "ventilador")):
        if "aire acondicionado" not in t and "split" not in t and precio > 45_000:
            return True
    if "tablet" in t and any(r in t for r in ("2gb", "3gb", "4gb")) and precio > 165_000:
        return True
    if "bicicleta" in t and not any(w in t for w in ("hidraulico", "hidráulico", "electrica", "eléctrica", "carbono")):
        if precio > 300_000:
            return True
    if any(w in t for w in ("celu", "celular", "smartphone", "motorola", "samsung", "xiaomi", "redmi", "tecno", "infinix", "tcl", "zte")):
        if "iphone" not in t and "galaxy s" not in t and "razr" not in t and "edge" not in t:
            es_recortado = (
                "128gb" in t or "6gb" in t or "4gb" in t
                or re.search(r"\b(?:30s|40s|50s|lite|a0\d|a1\d|a2\d|g0\d|g1\d|g2\d|e1\d|e2\d)\b", t)
            )
            if es_recortado and precio > 300_000:
                return True
    if "router" in t and any(w in t for w in ("ax1500", "ax1800")) and precio > 45_000:
        return True
    return False


def bonus_ejemplo_real(titulo, precio, descuento=0, diff_comp=0, tag_target=None):
    t = normalizar_texto(titulo)
    bonus = 30 if tag_target else 0
    if any(w in t for w in ("notebook", "laptop")) and "rtx" in t and precio < 1_500_000:
        bonus += 35
    if any(w in t for w in ("celu", "celular", "smartphone", "iphone", "motorola", "samsung", "xiaomi")):
        if precio < 350_000:
            if "120hz" in t:
                bonus += 20
            if any(r in t for r in ("8gb", "12gb")):
                bonus += 15
            if "256gb" in t or "512gb" in t:
                bonus += 15
        elif diff_comp >= ESCAPE_DESCUENTO_REAL_PCT:
            bonus += 35
    if any(w in t for w in PALABRAS_CALZADO) and descuento >= 55:
        bonus += 30
    if any(w in t for w in PALABRAS_PERFUMES) and any(m in t for m in MARCAS_PERFUMES_TOP):
        bonus += 25
    if any(m in t for m in MARCAS_SKINCARE_TOP):
        bonus += 20
    if any(m in t for m in MARCAS_COLECCIONABLES):
        bonus += 25
    return bonus


def es_ropa_o_accesorio_no_calzado(titulo, categoria):
    tc = f"{titulo} {categoria}".lower()
    return False if tiene(tc, PALABRAS_CALZADO) else tiene(tc, PALABRAS_ROPA_ACCESORIOS)


def es_calzado_marca_secundaria(titulo, marca=""):
    tm = f"{titulo} {marca}".lower()
    return tiene(tm, PALABRAS_CALZADO) and not any(m in tm for m in MARCAS_CALZADO_TOP)


def es_panal(titulo, categoria=""):
    tc = f"{titulo} {categoria}".lower()
    return any(w in tc for w in ("pañal", "panal", "pañales"))


def es_panal_pack_chico(titulo):
    t = titulo.lower()
    if not es_panal(t):
        return False
    m = re.search(r"\b(\d{1,3})\s*(?:u|ud|un|unid|unidades)\b", t)
    return bool(m and int(m.group(1)) < 48)


def es_consumo_supermercado(titulo, categoria, nombre_tienda=""):
    tc = f"{titulo} {categoria}".lower()
    if es_panal(tc) or tiene(tc, PALABRAS_NO_COMESTIBLE_SUPER):
        return False
    if tiene(tc, PALABRAS_CONSUMO_SUPER) or tiene(tc, PALABRAS_CAPILAR_COMUN):
        return True
    return nombre_tienda in TIENDAS_SUPERMERCADO


def es_auto_escala(titulo, marca=""):
    tm = f"{titulo} {marca}".lower()
    return any(m in tm for m in MARCAS_AUTOS_ESCALA)


def clasificar_producto_perfumeria(titulo, categoria, marca=""):
    tcm = f"{titulo} {categoria} {marca}".lower()
    if any(w in tcm for w in PALABRAS_CAPILAR_COMUN) or any(w in tcm for w in ("fps15", "fps 15", "fps20", "fps 20", "bronceador")):
        return "resto"
    if (any(w in tcm for w in PALABRAS_PERFUMES) or any(m in tcm for m in MARCAS_PERFUMES_TOP)) and "desodorante" not in tcm and "antitranspirante" not in tcm:
        return "perfume"
    if any(m in tcm for m in MARCAS_SKINCARE_TOP):
        return "skincare"
    return "resto"


def es_producto_interesante(titulo, categoria, rubro, marca=""):
    t = titulo.lower()
    c = categoria.lower()
    tm = f"{t} {marca.lower()}"
    inicio = " ".join(t.split()[:3])
    if tiene(inicio, PALABRAS_EXCLUIDAS_GLOBAL) or es_panal_pack_chico(t):
        return False
    if rubro == "jugueteria" and any(p in tm for p in PALABRAS_EXCLUIR_COLECCIONABLES):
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
            r = session.get(url, headers=HEADERS_WEB, allow_redirects=True, timeout=6, stream=True)
            final_url = r.url
            status = r.status_code
            r.close()
    except requests.RequestException:
        return None
    if status in (403, 429, 503):
        return None
    if status != 200 or "fravega.com/p/" in final_url:
        return False
    final_path = urllib.parse.unquote(urllib.parse.urlparse(final_url).path).rstrip("/").lower()
    return not any(err in final_path for err in ("/404", "/not-found", "/error", "/busca"))


def verificar_precio_y_stock_real(session, base_url, sku_id, seller_id):
    if not sku_id or not seller_id:
        return ERROR_TEMPORAL
    es_samsung = "samsung.com" in (base_url or "").lower()
    url = f"{base_url.rstrip('/')}/api/checkout/pub/orderForms/simulation"
    payload = {"items": [{"id": str(sku_id), "quantity": 1, "seller": str(seller_id)}], "country": "ARG"}
    if es_samsung:
        payload["postalCode"] = "1000"
    sem = get_domain_semaphore(base_url)
    try:
        with sem:
            r = session.post(url, headers=HEADERS, json=payload, timeout=5)
        if r.status_code != 200:
            return ERROR_TEMPORAL
        data = r.json()
        items = data.get("items") or []
        if not items:
            return None
        item = items[0] or {}
        if item.get("availability") != "available":
            return None
        if es_samsung:
            logistics = data.get("logisticsInfo") or []
            if not logistics or not (logistics[0].get("slas") or []):
                return None
        precio_centavos = item.get("sellingPrice") or item.get("price") or 0
        return round(precio_centavos / 100) if precio_centavos > 0 else ERROR_TEMPORAL
    except (requests.RequestException, ValueError):
        return ERROR_TEMPORAL


def generar_links_comparacion(titulo):
    palabras = limpiar_palabras(titulo)[:6]
    query = " ".join(palabras) if palabras else titulo[:40]
    q_url = urllib.parse.quote_plus(query)
    return (
        f"https://listado.mercadolibre.com.ar/{q_url.replace('+', '-')}",
        f"https://www.google.com.ar/search?tbm=shop&q={q_url}",
    )


def obtener_subcategorias(session, base_url):
    url = f"{base_url.rstrip('/')}/api/catalog_system/pub/category/tree/2"
    if "fravega.com" in base_url:
        data = _get_fravega_json(url, timeout=8)
    else:
        sem = get_domain_semaphore(base_url)
        try:
            with sem:
                r = session.get(url, headers=HEADERS, timeout=8)
            data = r.json() if r.status_code in (200, 206) else None
        except (requests.RequestException, ValueError):
            return []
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


def buscar_vtex(session, base_url, desde, hasta, fq=None, ft=None, orden="OrderByBestDiscountDESC"):
    base = base_url.rstrip("/")
    url = f"{base}/api/catalog_system/pub/products/search"
    params = {"_from": desde, "_to": hasta, "O": orden}
    if fq:
        params["fq"] = fq
    if ft:
        params["ft"] = ft

    if "fravega.com" in base_url:
        data = _get_fravega_json(url, params=params, timeout=10)
        if isinstance(data, list):
            return data

    sem = get_domain_semaphore(base_url)
    try:
        with sem:
            r = session.get(url, headers=HEADERS, params=params, timeout=15)
        if r.status_code in (200, 206):
            data = r.json()
            if isinstance(data, list):
                return data
        elif r.status_code == 403:
            data = _get_fravega_json(url, params=params, timeout=15)
            if isinstance(data, list):
                return data
    except (requests.RequestException, ValueError):
        pass

    if not fq and not ft:
        try:
            page = (desde // 50) + 1
            sort_map = {
                "OrderByBestDiscountDESC": "discount:desc",
                "OrderByTopSaleDESC": "orders:desc",
                "OrderByReleaseDateDESC": "release:desc",
            }
            is_url = f"{base}/_v/api/intelligent-search/product_search/trade-policy/1"
            with sem:
                r = session.get(is_url, headers=HEADERS, params={"count": 50, "page": page, "sort": sort_map.get(orden, "discount:desc")}, timeout=8)
            if r.status_code == 200:
                prods = r.json().get("products") or []
                if isinstance(prods, list):
                    return prods
        except (requests.RequestException, ValueError, AttributeError):
            pass
    return []


def _consultar_una_tienda(tienda_info, params, precio_oferta, titulo_orig, marca_orig, validar_texto=False, factor_techo=8.0):
    session = get_thread_session()
    base_url = tienda_info["url"].rstrip("/")
    url = f"{base_url}/api/catalog_system/pub/products/search"
    sem = get_domain_semaphore(base_url)
    mejor = None
    piso_precio = precio_oferta * (0.45 if validar_texto else 0.15)
    if _fallos_dominio.get(base_url, 0) >= MAX_FALLOS_DOMINIO:
        return None
    if time.time() > _deadline:
        return ERROR_TEMPORAL
    try:
        with sem:
            r = session.get(url, headers=HEADERS, params=params, timeout=4.0)
        if r.status_code == 429 or r.status_code >= 500:
            _fallos_dominio[base_url] = _fallos_dominio.get(base_url, 0) + 1
            return ERROR_TEMPORAL
        _fallos_dominio[base_url] = 0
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
                    if stock > 0 and piso_precio <= p <= (precio_oferta * factor_techo):
                        if mejor is None or p < mejor[0]:
                            mejor = (p, lp)
    except requests.RequestException:
        _fallos_dominio[base_url] = _fallos_dominio.get(base_url, 0) + 1
        return ERROR_TEMPORAL
    except Exception:
        return None
    return (tienda_info["nombre"], tienda_info["grupo"], mejor[0], mejor[1]) if mejor is not None else None


def _ordenar_tiendas_mismo_tipo(tiendas, grupo_actual, rubro_actual):
    if rubro_actual == "electro" and grupo_actual in GRUPOS_RETAIL_ELECTRO:
        return sorted(tiendas, key=lambda t: (0 if t["grupo"] in GRUPOS_RETAIL_ELECTRO else 1, t["nombre"]))
    return tiendas


def _queries_busqueda_competencia(titulo, marca, rubro=""):
    queries = []
    marca_clean = re.sub(r"[^a-záéíóúñü0-9\s]", " ", str(marca or "").lower()).strip()

    if rubro == "perfumeria":
        limpio = re.sub(r"[^a-záéíóúñü0-9\s]", " ", normalizar_texto(titulo))
        pals = [p for p in limpio.split() if len(p) > 1 and p not in PALABRAS_RUIDO_QUERY_PERFUME and p not in STOPWORDS]
        if marca_clean and pals:
            sin_marca = [p for p in pals if p not in marca_clean.split()]
            if sin_marca:
                queries.append(f"{marca_clean} {' '.join(sin_marca[:2])}")
                queries.append(f"{marca_clean} {sin_marca[0]}")
        if len(pals) >= 2:
            q_p = " ".join(pals[:3])
            if q_p not in queries:
                queries.append(q_p)
        return queries[:3]

    modelos = sorted(
        [t for t in tokens_modelo(titulo) if len(t) >= 4 and any(c.isalpha() for c in t)],
        key=len,
        reverse=True,
    )
    if marca_clean and modelos:
        queries.append(f"{marca_clean} {modelos[0]}")
    elif modelos:
        queries.append(modelos[0])

    palabras = limpiar_palabras(titulo)
    if len(palabras) >= 4:
        q4 = " ".join(palabras[:4])
        if q4 not in queries:
            queries.append(q4)
    if len(palabras) >= 3:
        q3 = " ".join(palabras[:3])
        if q3 not in queries:
            queries.append(q3)
    return queries[:3]


def comparar_en_competencia_vtex(
    executor, tienda_actual_info, uid, titulo, marca, ean, ref_id, precio_oferta, precio_lista,
    seller_name="", es_modo_bug=False, es_precio_target=False, es_ropa_acc=False, es_calz_sec=False,
    es_caida_hist=False, es_baja_sobre_desc=False, previo_ult=0, errores=None
):
    grupo_actual = tienda_actual_info["grupo"]
    rubro_actual = tienda_actual_info["rubro"]
    seller_low = str(seller_name or "").lower().strip()
    es_escrutinio = es_seller_escrutinio(seller_name)
    es_ticket_bajo = precio_oferta < PRECIO_TICKET_ALTO_MIN

    otras_tiendas = [
        t for t in TIENDAS_VTEX
        if t["nombre"] != tienda_actual_info["nombre"]
        and t["grupo"] != grupo_actual
        and t["rubro"] == rubro_actual
        and not (seller_low and (t["grupo"] in seller_low or t["nombre"].lower() in seller_low))
    ]
    otras_tiendas = _ordenar_tiendas_mismo_tipo(otras_tiendas, grupo_actual, rubro_actual)

    todas_otras_tiendas = [
        t for t in TIENDAS_VTEX
        if t["nombre"] != tienda_actual_info["nombre"]
        and t["grupo"] != grupo_actual
        and not (seller_low and (t["grupo"] in seller_low or t["nombre"].lower() in seller_low))
    ]
    por_grupo = {}
    metodo = "EAN"

    def registrar(res):
        if res is ERROR_TEMPORAL:
            if errores is not None:
                errores.append(1)
            return
        if not res:
            return
        nom, grp, p, lp = res
        if grp not in por_grupo or p < por_grupo[grp][1]:
            por_grupo[grp] = (nom, p, lp)

    def consultar_tanda(tiendas_lista, params, validar_texto, factor_techo):
        faltantes = [t for t in tiendas_lista if t["grupo"] not in por_grupo]
        if not faltantes:
            return
        futuros = [
            executor.submit(_consultar_una_tienda, t, params, precio_oferta, titulo, marca, validar_texto, factor_techo)
            for t in faltantes
        ]
        for fut in as_completed(futuros):
            registrar(fut.result())

    if ean_valido(ean):
        params_ean = {"fq": f"alternateIds_Ean:{ean}", "_from": 0, "_to": 3}
        consultar_tanda(otras_tiendas, params_ean, False, 12.0)
        if len(por_grupo) < MIN_GRUPOS_COMPARABLES:
            otros_rubros = [t for t in todas_otras_tiendas if t["rubro"] != rubro_actual][:14]
            consultar_tanda(otros_rubros, params_ean, False, 12.0)

    if len(por_grupo) < MIN_GRUPOS_COMPARABLES and ref_id and len(ref_id) >= 5:
        if not por_grupo:
            metodo = "RefId"
        params_ref = {"fq": f"alternateIds_RefId:{ref_id}", "_from": 0, "_to": 3}
        consultar_tanda(otras_tiendas, params_ref, True, 8.0)

    queries_txt = _queries_busqueda_competencia(titulo, marca, rubro=rubro_actual)
    if queries_txt:
        if not por_grupo:
            metodo = "similar"
        for q_txt in queries_txt:
            params_q = {"ft": q_txt, "_from": 0, "_to": 6}
            consultar_tanda(otras_tiendas, params_q, True, 8.0)

    cant_grupos = len(por_grupo)
    ordenados = sorted(por_grupo.values(), key=lambda x: x[1])

    if cant_grupos < MIN_GRUPOS_COMPARABLES:
        descuento_tienda = round(((precio_lista - precio_oferta) / precio_lista) * 100) if precio_lista > precio_oferta else 0

        if es_escrutinio:
            log_csv(uid, tienda_actual_info["nombre"], rubro_actual, titulo, precio_oferta, 0, cant_grupos, "sin_comparable_escrutinio")
            return False, "", 0, 0, 0

        if cant_grupos == 1:
            nom_u, p_u, _ = ordenados[0]
            diff_u = max(0, round(((p_u - precio_oferta) / p_u) * 100)) if p_u > 0 else 0
            ahorro_u = max(0, round(p_u - precio_oferta))
            etiqueta_u = "mismo modelo" if metodo in ("EAN", "RefId") else "similar"

            if es_modo_bug and not es_caida_hist:
                es_acc_bug = bool(re.search(
                    r"\b(?:inflador|canillera|media|medias|cordon|cordones|gorra|llavero|botella|"
                    r"munequera|vincha|pelota|accesorio|funda|cable|adaptador|protector|film)\b",
                    normalizar_texto(titulo),
                ))
                if (
                    not es_acc_bug
                    and diff_u >= 65
                    and (precio_oferta >= 25_000 or ahorro_u >= 50_000)
                    and (metodo in ("EAN", "RefId") or diff_u >= 70)
                ):
                    log_csv(uid, tienda_actual_info["nombre"], rubro_actual, titulo, precio_oferta, p_u, 1, f"BUG_1comp_{diff_u}pct")
                    texto = f"\n🚨 <b>[POSIBLE BUG · 1 comp] {diff_u}% abajo</b> de {nom_u} ({etiqueta_u}, desde {pesos(p_u)})"
                    return True, texto, diff_u, 1, ahorro_u
                log_csv(uid, tienda_actual_info["nombre"], rubro_actual, titulo, precio_oferta, p_u, 1, "BUG_requiere_2comp")
                return False, "", 0, 1, 0

            if es_precio_target:
                if precio_oferta > p_u * FACTOR_TARGET_COMPETENCIA:
                    log_csv(uid, tienda_actual_info["nombre"], rubro_actual, titulo, precio_oferta, p_u, 1, "TARGET_caro_vs_1")
                    return False, "", 0, 1, 0
                log_csv(uid, tienda_actual_info["nombre"], rubro_actual, titulo, precio_oferta, p_u, 1, f"TARGET_OK_1comp_{diff_u}pct")
                texto = (
                    f"\n📊 <b>{diff_u}% abajo</b> de {nom_u} ({etiqueta_u}, desde {pesos(p_u)})"
                    if diff_u >= 5 else f"\n📊 Ref. afuera desde {pesos(p_u)} en {nom_u}"
                )
                return True, texto, diff_u, 1, ahorro_u

            if precio_oferta <= p_u * 0.75 or (es_caida_hist and precio_oferta <= p_u * 0.90):
                log_csv(uid, tienda_actual_info["nombre"], rubro_actual, titulo, precio_oferta, p_u, 1, f"OK_1comp_{diff_u}pct")
                if es_baja_sobre_desc and previo_ult:
                    texto = f"\n📉 <b>Baja extra sobre descuento previo</b> (antes {pesos(previo_ult)} → ahora {pesos(precio_oferta)}, -{descuento_tienda}% total)\n📊 <b>{diff_u}% abajo</b> del precio relevado ({etiqueta_u}, desde {pesos(p_u)} en {nom_u})"
                else:
                    texto = f"\n📊 <b>{diff_u}% abajo</b> del precio relevado ({etiqueta_u}, desde {pesos(p_u)} en {nom_u})"
                return True, texto, diff_u, 1, ahorro_u

            if precio_oferta > p_u * 0.95:
                log_csv(uid, tienda_actual_info["nombre"], rubro_actual, titulo, precio_oferta, p_u, 1, "caro_vs_1comp")
                return False, "", 0, 1, 0

        if es_precio_target:
            log_csv(uid, tienda_actual_info["nombre"], rubro_actual, titulo, precio_oferta, precio_lista or 0, cant_grupos, "TARGET_sin_comp")
            texto = "\n🎯 Precio objetivo (sin comparables en stock)"
            return True, texto, descuento_tienda, cant_grupos, max(0, round(precio_lista - precio_oferta)) if precio_lista > precio_oferta else 0

        if es_caida_hist:
            log_csv(uid, tienda_actual_info["nombre"], rubro_actual, titulo, precio_oferta, precio_lista or 0, cant_grupos, f"CAIDA_HIST_sin_comp_{descuento_tienda}pct")
            if es_baja_sobre_desc and previo_ult:
                texto = f"\n📉 <b>Baja extra sobre descuento previo</b> (antes {pesos(previo_ult)} → ahora {pesos(precio_oferta)}, -{descuento_tienda}% total)"
            else:
                texto = f"\n📉 Caída fuerte vs historial propio · <b>{descuento_tienda}% OFF</b> sobre lista"
            return True, texto, descuento_tienda, cant_grupos, max(0, round(precio_lista - precio_oferta)) if precio_lista > precio_oferta else 0

        tit_low = titulo.lower()
        if any(w in tit_low for w in PALABRAS_PARLANTE_TORRE) and descuento_tienda < DESCUENTO_MIN_PARLANTE_TORRE:
            log_csv(uid, tienda_actual_info["nombre"], rubro_actual, titulo, precio_oferta, precio_lista, cant_grupos, "parlante_torre_sin_comp")
            return False, "", 0, cant_grupos, 0
        if "mochila" in tit_low and precio_oferta > 20_000:
            log_csv(uid, tienda_actual_info["nombre"], rubro_actual, titulo, precio_oferta, precio_lista, cant_grupos, "mochila_cara_sin_comp")
            return False, "", 0, cant_grupos, 0

        if es_modo_bug and not es_caida_hist:
            log_csv(uid, tienda_actual_info["nombre"], rubro_actual, titulo, precio_oferta, precio_lista, cant_grupos, "bug_sin_comparable")
            return False, "", 0, cant_grupos, 0

        if any(w in tit_low for w in PALABRAS_TRIMMERS):
            es_trimmer_top = any(m in f"{tit_low} {marca.lower()}" for m in MARCAS_TRIMMER_TOP)
            if not es_trimmer_top:
                if not (precio_oferta <= 18_000 and descuento_tienda >= 85):
                    log_csv(uid, tienda_actual_info["nombre"], rubro_actual, titulo, precio_oferta, precio_lista, cant_grupos, "trimmer_no_top_sin_comp")
                    return False, "", 0, cant_grupos, 0
            elif descuento_tienda < DESCUENTO_MIN_TRIMMERS:
                log_csv(uid, tienda_actual_info["nombre"], rubro_actual, titulo, precio_oferta, precio_lista, cant_grupos, "trimmer_top_desc_bajo")
                return False, "", 0, cant_grupos, 0

        es_oficial = tienda_actual_info["nombre"] in TIENDAS_OFICIALES_MARCA
        es_coleccionable = rubro_actual == "jugueteria" and any(
            m in f"{titulo} {marca}".lower() for m in (MARCAS_COLECCIONABLES + MARCAS_AUTOS_ESCALA)
        )
        min_excl = 75 if es_ticket_bajo else DESC_EXCLUSIVO_OFICIAL
        if not es_calz_sec and not es_calzado_o_ropa_ninos(titulo) and (
            (es_oficial and descuento_tienda >= min_excl)
            or (es_coleccionable and descuento_tienda >= DESC_EXCLUSIVO_JUGUETERIA)
        ):
            etiqueta_excl = "tienda oficial" if es_oficial else "coleccionable/juguetería"
            log_csv(uid, tienda_actual_info["nombre"], rubro_actual, titulo, precio_oferta, precio_lista, cant_grupos, f"EXCLUSIVO_{descuento_tienda}pct")
            texto = f"\n🏷️ <b>{descuento_tienda}% OFF directo</b> en {etiqueta_excl} (sin comparables en stock)"
            return True, texto, descuento_tienda, cant_grupos, max(0, round(precio_lista - precio_oferta))

        es_ninos = es_calzado_o_ropa_ninos(titulo)
        if es_ninos:
            min_sin_comp = 80
        elif tienda_actual_info["nombre"] in TIENDAS_LISTA_INFLADA:
            min_sin_comp = DESCUENTO_MIN_LISTA_INFLADA
        elif rubro_actual == "electro" and grupo_actual in GRUPOS_RETAIL_ELECTRO and not es_ropa_acc:
            min_sin_comp = DESCUENTO_MIN_SIN_COMP_ELECTRO
        elif es_calz_sec:
            min_sin_comp = DESCUENTO_MIN_CALZADO_SECUNDARIO
        elif es_ropa_acc:
            min_sin_comp = DESCUENTO_MIN_ACCESORIOS_ROPA
        else:
            min_sin_comp = DESCUENTO_MIN_SIN_COMP_GENERAL

        if not es_ticket_bajo and descuento_tienda >= min_sin_comp:
            log_csv(uid, tienda_actual_info["nombre"], rubro_actual, titulo, precio_oferta, precio_lista, cant_grupos, f"SIN_COMP_FUERTE_{descuento_tienda}pct")
            texto = f"\n🔎 Sin comparables en stock · <b>{descuento_tienda}% OFF</b> sobre lista de tienda"
            return True, texto, descuento_tienda, cant_grupos, max(0, round(precio_lista - precio_oferta))

        log_csv(uid, tienda_actual_info["nombre"], rubro_actual, titulo, precio_oferta, 0, cant_grupos, "sin_comparable")
        return False, "", 0, cant_grupos, 0

    precios = [v[1] for v in ordenados]
    tiendas_nombres = [v[0] for v in ordenados]
    menor_afuera = precios[0]

    if es_escrutinio:
        factor_req = min(FACTOR_COMPETENCIA_ESCRUTINIO, FACTOR_BUG_COMPETENCIA if es_modo_bug else 1.0)
    elif es_ticket_bajo and not es_precio_target:
        factor_req = 0.45
    elif es_baja_sobre_desc:
        factor_req = 0.65
    elif es_modo_bug:
        factor_req = FACTOR_BUG_COMPETENCIA
    elif es_ropa_acc or es_calz_sec:
        factor_req = 0.65
    elif es_precio_target:
        factor_req = FACTOR_TARGET_COMPETENCIA
    else:
        factor_req = FACTOR_COMPETENCIA

    if any(w in titulo.lower() for w in PALABRAS_TRIMMERS):
        if not any(m in f"{titulo} {marca}".lower() for m in MARCAS_TRIMMER_TOP):
            factor_req = min(factor_req, 0.55)

    if precio_oferta > (menor_afuera * factor_req):
        motivo = "escrutinio_caro" if es_escrutinio else "caro_vs_min"
        log_csv(uid, tienda_actual_info["nombre"], rubro_actual, titulo, precio_oferta, menor_afuera, cant_grupos, motivo)
        return False, "", 0, cant_grupos, 0

    diferencia_pesos = round(menor_afuera - precio_oferta)
    diff = max(0, round((diferencia_pesos / menor_afuera) * 100))
    etiqueta = "mismo modelo" if metodo in ("EAN", "RefId") else "similar"

    log_csv(uid, tienda_actual_info["nombre"], rubro_actual, titulo, precio_oferta, menor_afuera, cant_grupos, f"OK_{diff}pct")
    prefijo_extra = ""
    if es_baja_sobre_desc and previo_ult:
        prefijo_extra = f"\n📉 <b>Baja extra sobre descuento previo</b> (antes {pesos(previo_ult)} → ahora {pesos(precio_oferta)})"
    if diff >= 5:
        texto = f"{prefijo_extra}\n📊 <b>{diff}% abajo</b> del menor precio relevado ({etiqueta}, desde {pesos(menor_afuera)} en {', '.join(tiendas_nombres[:3])})"
    else:
        texto = f"{prefijo_extra}\n📊 Igual o debajo del menor precio relevado (desde {pesos(menor_afuera)} en {', '.join(tiendas_nombres[:3])})"
    return True, texto, diff, cant_grupos, max(0, diferencia_pesos)


def extraer_cuotas_sin_interes(oferta):
    max_csi = 0
    precio_base = oferta.get("Price") or 0

    # 1) Buscar en Installments (InterestRate == 0 o total == precio base)
    for c in (oferta.get("Installments") or []):
        if not isinstance(c, dict):
            continue
        n = int(c.get("NumberOfInstallments") or 0)
        if n < 3:
            continue
        tasa = c.get("InterestRate")
        total = c.get("TotalValuePlusInterestRate") or 0
        sin_int_tasa = (tasa == 0 or tasa == 0.0)
        sin_int_total = (precio_base > 0 and total > 0 and total <= precio_base * 1.01)
        if (sin_int_tasa or sin_int_total) and n > max_csi:
            max_csi = n

    # 2) Fallback: buscar texto de cuotas en Teasers / PromotionTeasers / RatesAndBenefitsIdentifiers
    if max_csi == 0:
        bloques = [
            oferta.get("Teasers") or [],
            oferta.get("PromotionTeasers") or [],
            oferta.get("RatesAndBenefitsIdentifiers") or [],
        ]
        texto = json.dumps(bloques, ensure_ascii=False)
        for m in re.finditer(r"\b(3|6|9|12|18|24)\s*(?:cuotas?|ctas?)\s*(?:sin\s*inter[eé]s|s/int|s/inter[eé]s|csi)", texto, re.I):
            n = int(m.group(1))
            if n > max_csi:
                max_csi = n

    return max_csi


def extraer_precio_un_pago(oferta, precio_base, producto=None):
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
        if 3 <= pct <= 30:
            return mejor_1pago, pct
        return None, 0

    bloques = [
        oferta.get("DiscountHighLight") or [],
        oferta.get("Teasers") or [],
        oferta.get("PromotionTeasers") or [],
        oferta.get("RatesAndBenefitsIdentifiers") or [],
    ]
    if isinstance(producto, dict):
        bloques.extend([
            producto.get("clusterHighlights") or {},
            producto.get("productClusters") or {},
        ])

    # Solo acepta si el porcentaje está PEGADO (<=30 chars) a "1 pago / transferencia / contado / débito / off extra"
    patrones_1pago = (
        r"(\d{1,2})\s*%\s*(?:off|desc|descuento|dto)?[^0-9]{0,25}(?:1\s*pago|un\s*pago|1\s*cuota|transferencia|contado|d[eé]bito|off\s*extra)",
        r"(?:1\s*pago|un\s*pago|1\s*cuota|transferencia|contado|d[eé]bito|off\s*extra)[^0-9]{0,25}(\d{1,2})\s*%",
    )

    mejor_pct = 0
    for bloque in bloques:
        texto = json.dumps(bloque, ensure_ascii=False).lower()
        for pat in patrones_1pago:
            for m in re.finditer(pat, texto):
                pct = int(m.group(1))
                if 3 <= pct <= 30 and pct > mejor_pct:
                    mejor_pct = pct

    if mejor_pct >= 3:
        return round(precio_base * (1 - mejor_pct / 100)), mejor_pct

    return None, 0


def extraer_talle_item(item, titulo_base):
    for var_key in ("Talle", "talle", "Talla", "talla", "Talle Pantalón", "Talle Calzado", "Número", "Numero", "Tamaño", "Size", "size"):
        vals = item.get(var_key)
        if isinstance(vals, list) and vals:
            v = str(vals[0]).strip()
            if v and len(v) <= 10:
                return v

    for v_name in (item.get("variations") or []):
        if any(k in str(v_name).lower() for k in ("talle", "talla", "size", "num")):
            vals = item.get(v_name)
            if isinstance(vals, list) and vals:
                v = str(vals[0]).strip()
                if v and len(v) <= 10:
                    return v

    nombre_item = str(item.get("name") or item.get("nameComplete") or "").strip()
    if titulo_base and nombre_item.lower().startswith(titulo_base.lower()):
        resto = nombre_item[len(titulo_base):].strip(" -_/")
        if resto and len(resto) <= 10:
            return resto

    m = re.search(r"(?:talle|talla|t\.?)\s*([0-9]{2}(?:[.,]5)?|xs|s|m|l|xl|xxl|xxxl)\b", nombre_item, re.I)
    if m:
        return m.group(1).upper()

    m_end = re.search(r"[\s\-]([0-9]{2}(?:[.,]5)?|xs|s|m|l|xl|xxl|xxxl)$", nombre_item, re.I)
    if m_end:
        return m_end.group(1).upper()
    return None


def limpiar_talle_de_titulo(titulo):
    t = re.sub(r"(?:\s+[-|]?\s*|\s*[-|]\s*)(?:talle\s*)?([0-9]{2}(?:[.,]5)?|xs|s|m|l|xl|xxl|xxxl)$", "", titulo, flags=re.I).strip()
    return t or titulo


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
    talles_disponibles = []
    skus_talles = []

    for item in (producto.get("items") or []):
        if not isinstance(item, dict):
            continue
        sku_id = str(item.get("itemId") or "").strip()
        ean = str(item.get("ean") or "").strip()
        titulo_raw = str(item.get("nameComplete") or titulo_base).strip()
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

        talle = extraer_talle_item(item, titulo_base)
        if talle:
            if talle not in talles_disponibles:
                talles_disponibles.append(talle)
            skus_talles.append((talle, precio))

        descuento = round(((precio_lista - precio) / precio_lista) * 100) if precio_lista > precio else 0
        cuotas_csi = extraer_cuotas_sin_interes(oferta)
        precio_1pago, pct_1pago = extraer_precio_un_pago(oferta, precio, producto)
        cupon = extraer_cupon_teaser(oferta)

        link_sku = f"{link}?skuId={sku_id}" if (sku_id and "skuId=" not in link) else link

        candidato = {
            "id": prod_id, "sku_id": sku_id, "seller_id": seller_id, "seller_name": seller_name,
            "ean": ean, "ref_id": ref_id, "marca": marca,
            "titulo": titulo_base if talles_disponibles else titulo_raw,
            "link": link_sku, "imagen": imagen, "categoria": categoria,
            "precio": precio, "precio_lista": precio_lista, "descuento": descuento,
            "cuotas_csi": cuotas_csi, "precio_1pago": precio_1pago, "pct_1pago": pct_1pago,
            "cupon": cupon, "stock": stock, "talles": [], "talle_oferta": talle or "",
        }
        if mejor is None or descuento > mejor["descuento"] or (descuento == mejor["descuento"] and precio < mejor["precio"]):
            mejor = candidato

    if mejor and talles_disponibles:
        def clave_talle(x):
            m_num = re.match(r"^(\d+(?:[.,]\d+)?)", x.strip())
            if m_num:
                try:
                    return (0, float(m_num.group(1).replace(",", ".")))
                except ValueError:
                    pass
            return (1, x)
        tol = max(50, mejor["precio"] * 0.02)
        talles_en_oferta = []
        for t, p_sku in skus_talles:
            if abs(p_sku - mejor["precio"]) <= tol and t not in talles_en_oferta:
                talles_en_oferta.append(t)
        base_talles = talles_en_oferta if talles_en_oferta else talles_disponibles
        mejor["talles"] = sorted(base_talles, key=clave_talle)
        mejor["titulo"] = limpiar_talle_de_titulo(mejor["titulo"])

    return mejor


def enviar_alerta_telegram(alerta):
    info = alerta["info"]
    nombre_tienda = alerta["tienda"]
    rubro = alerta["rubro"].upper()
    precio_real = alerta["precio_real"]
    diff_comp = alerta["diff_comp"]
    es_bug = alerta["es_bug"]
    previo_min = alerta["previo_min"]
    mediana = alerta.get("mediana")
    cant_dias = alerta.get("cant_dias", 0)
    tag_target = alerta.get("tag_target")

    clave_dup = (
        nombre_tienda.lower().strip(),
        re.sub(r"\s+", " ", info["titulo"].lower().strip()),
        int(round(precio_real)),
    )
    with _state_lock:
        if clave_dup in _enviados_titulo_precio:
            return False
        _enviados_titulo_precio.add(clave_dup)

    if es_bug or diff_comp >= 45:
        encabezado = f"🔥 <b>Baja fuerte de precio en {html.escape(nombre_tienda)}</b>"
    elif tag_target:
        encabezado = f"🎯 <b>Precio objetivo en {html.escape(nombre_tienda)}</b> ({html.escape(tag_target)})"
    elif previo_min is not None and precio_real < previo_min:
        encabezado = f"📉 <b>Nuevo mínimo registrado en {html.escape(nombre_tienda)}</b>"
    else:
        encabezado = f"🏷️ <b>Oferta verificada en {html.escape(nombre_tienda)}</b>"

    titulo_seguro = html.escape(info["titulo"])
    categoria_segura = html.escape(info["categoria"])
    link_seguro = html.escape(info["link"], quote=True)
    link_ml, link_google = generar_links_comparacion(info["titulo"])

    linea_antes = f"💸 Lista tienda: <s>{pesos(info['precio_lista'])}</s>\n" if info["precio_lista"] > precio_real else ""
    linea_1pago = f"💵 En 1 pago: <b>{pesos(info['precio_1pago'])}</b> (-{info['pct_1pago']}% extra)\n" if info.get("precio_1pago") and info.get("pct_1pago", 0) >= 3 else ""
    linea_cupon = f"🎟️ Cupón detectado: <code>{html.escape(info['cupon'])}</code>\n" if info.get("cupon") else ""
    _talles_validos = [
        t for t in (info.get("talles") or [])
        if str(t).strip().lower() not in ("", "0", "u", "unico", "único", "talle unico", "talle único", "s/t", "n/a", "-")
    ]
    if _talles_validos:
        if len(_talles_validos) == 1:
            if rubro == "PERFUMERIA" or re.search(r"\b\d+\s*(?:ml|cc|gr|g|oz)\b", _talles_validos[0], re.I):
                linea_talles = f"📏 Presentación en oferta: <b>{html.escape(_talles_validos[0])}</b>\n"
            else:
                linea_talles = f"📏 Talle en stock: <b>{html.escape(_talles_validos[0])}</b> (único talle)\n"
        else:
            linea_talles = f"📏 Talles en stock: <b>{html.escape(', '.join(_talles_validos))}</b>\n"
    else:
        linea_talles = ""
    linea_cuotas = f"💳 Financiación: hasta {info['cuotas_csi']} cuotas s/interés (según banco/tarjeta)\n" if info["cuotas_csi"] >= 3 else ""

    linea_hist = ""
    if mediana and previo_min and cant_dias >= MIN_DIAS_MEDIANA:
        linea_hist = f"\n📈 Precio habitual {pesos(mediana)} · mínimo previo {pesos(previo_min)} ({cant_dias} días)"
        if precio_real < previo_min:
            linea_hist += f"\n🏆 <b>El más bajo en {cant_dias} días registrados</b>"

    linea_seller = ""
    if info["seller_name"] and info["seller_id"] != "1":
        if es_seller_escrutinio(info["seller_name"]):
            linea_seller = f"⚠️ Seller externo: <b>{html.escape(info['seller_name'])}</b> (chequeá reputación/envío)\n"
        else:
            linea_seller = f"🏪 Vende: {html.escape(info['seller_name'])}\n"

    mensaje = (
        f"{encabezado}\n"
        f"📂 {rubro} · {categoria_segura}\n\n"
        f"📦 <b>{titulo_seguro}</b>\n"
        f"{linea_talles}"
        f"{linea_antes}"
        f"💰 <b>Precio: {pesos(precio_real)}</b>\n"
        f"{linea_1pago}"
        f"{linea_cupon}"
        f"{alerta['texto_comp'].lstrip()}"
        f"{linea_hist}\n"
        f"{linea_cuotas}"
        f"{linea_seller}\n"
        f"🔗 <a href='{link_seguro}'>Ver en {html.escape(nombre_tienda)}</a>\n"
        f"🔎 Chequear afuera: <a href='{link_ml}'>Mercado Libre</a> · <a href='{link_google}'>Google Shopping</a>"
    )
    return enviar_telegram_seguro(mensaje, foto=info.get("imagen") or None)


def enviar_resumen_2x1(vistos):
    with _promos_lock:
        pendientes = dict(_promos_2x1)
        _promos_2x1.clear()

    hoy = int(time.time() // 86400)
    enviadas = 0
    for tienda, items in pendientes.items():
        if not items:
            continue
        clave = f"PROMO2X1_{tienda}_{hoy}"
        with _state_lock:
            if clave in vistos:
                continue
        lineas = [
            f"• <a href='{html.escape(link, quote=True)}'>{html.escape(titulo[:60])}</a> "
            f"({pesos(precio)} c/u → <b>{pesos(precio / 2)}</b> c/u en 2x1)"
            for titulo, (precio, link) in list(items.items())[:10]
        ]
        mensaje = (
            f"🛒 <b>2x1 reales en {html.escape(tienda)}</b> (precio unitario no inflado)\n\n"
            + "\n".join(lineas)
            + "\n\n⚠️ Confirmá condiciones en el carrito antes de pagar."
        )
        try:
            enviar_telegram_seguro(mensaje)
            marcar_visto(vistos, clave, 24 * 3600)
            enviadas += 1
            time.sleep(PAUSA_ENTRE_ALERTAS)
        except Exception as e:
            print(f"   ⚠️ Error Telegram 2x1 ({tienda}): {e}", flush=True)
    return enviadas


def persistir_alerta_enviada(alerta, vistos, historial):
    uid = alerta["uid"]
    precio_real = alerta["precio_real"]
    ahora = time.time()

    with _state_lock:
        reg = {"exp": ahora + TTL_ENVIADO, "ts": ahora, "precio": precio_real}
        vistos[uid] = dict(reg)
        if alerta["clave_ean"]:
            vistos[alerta["clave_ean"]] = dict(reg)
        if alerta["clave_mod"]:
            vistos[alerta["clave_mod"]] = dict(reg)

    guardar_json_atomico(ARCHIVO_VISTOS, vistos)
    guardar_json_atomico(ARCHIVO_HISTORIAL, historial)


def evaluar_lote_productos(
    session, comp_executor, tienda_info, productos, vistos, historial, candidatos_tienda, enviadas_instantaneas, stats, orden=""
):
    nombre_tienda = tienda_info["nombre"]
    base_url = tienda_info["url"]
    rubro = tienda_info["rubro"]
    prefijo = nombre_tienda.upper().replace(" ", "")
    max_al = tienda_info.get("max_alertas") or MAX_ALERTAS_POR_TIENDA
    defer_para_top = bool(tienda_info.get("max_alertas"))

    for prod in productos:
        info = extraer_candidatos_oferta(prod, base_url)
        if not info:
            continue

        stats["revisados"] += 1
        if info["descuento"] > stats["max_desc"]:
            stats["max_desc"] = info["descuento"]

        if not es_producto_interesante(info["titulo"], info["categoria"], rubro, info["marca"]):
            stats["fuera_rubro"] += 1
            continue

        uid = f"{prefijo}_{info['id']}"
        clave_ean = f"EAN_{info['ean']}" if ean_valido(info["ean"]) else None
        clave_mod = clave_modelo_global(info["marca"], info["titulo"])
        claves = (uid, clave_ean, clave_mod)

        previo_min, previo_ult, mediana, cant_dias = actualizar_historial(historial, uid, info["precio"])

        if detectar_2x1(prod) and mediana and info["precio"] <= (mediana * 1.05):
            with _promos_lock:
                _promos_2x1.setdefault(nombre_tienda, {})[info["titulo"]] = (info["precio"], info["link"])

        if uid in stats["procesados_vuelta"]:
            stats["ya_vistos"] += 1
            continue
        stats["procesados_vuelta"].add(uid)

        if enviadas_instantaneas[0] >= max_al or time.time() > stats.get("fin", _deadline):
            continue

        if not reservar_claves(vistos, claves, precio_actual=info["precio"]):
            stats["ya_vistos"] += 1
            continue

        enviado_o_encolado = False
        try:
            tit_low = info["titulo"].lower()
            tc_low = f"{tit_low} {info['categoria'].lower()}"

            es_construccion = any(w in tc_low for w in PALABRAS_CONSTRUCCION_EASY)
            if es_construccion and info["precio"] < PRECIO_MINIMO_CONSTRUCCION:
                stats["desc_bajo"] += 1
                continue

            tag_target = detectar_precio_target(info["titulo"], info["precio"], info["categoria"])
            if not tag_target:
                try:
                    _ct = detectar_casi_tope_target(info["titulo"], info["precio"], info["categoria"])
                    if _ct:
                        CASI_TOPES_VTEX.append((nombre_tienda, info["titulo"][:60], info["precio"], _ct))
                except Exception:
                    pass
            if tag_target and rubro == "jugueteria" and not (
                tag_target.startswith("Pañales")
                or detectar_coleccionable_target(info["titulo"], info["precio"])
            ):
                tag_target = None

            es_colchon_sommier = bool(
                re.search(r"\b(colch[oó]n(?:es)?|sommier|cama\s+con\s+carro)\b", tc_low)
                or nombre_tienda in ("Simmons AR", "La Cardeuse")
            )
            if es_colchon_sommier and not tag_target:
                stats["desc_bajo"] += 1
                continue

            es_tienda_lujo = nombre_tienda in TIENDAS_LUJO_SOLO_BUG
            es_ropa_acc = es_ropa_o_accesorio_no_calzado(info["titulo"], info["categoria"])
            es_calz_sec = es_calzado_marca_secundaria(info["titulo"], info["marca"])
            es_ninos = es_calzado_o_ropa_ninos(info["titulo"], info["categoria"])
            es_panales = es_panal(info["titulo"], info["categoria"])
            es_super = es_consumo_supermercado(info["titulo"], info["categoria"], nombre_tienda)
            es_auto = rubro == "jugueteria" and es_auto_escala(info["titulo"], info["marca"])
            tipo_perf = clasificar_producto_perfumeria(info["titulo"], info["categoria"], info["marca"]) if rubro == "perfumeria" else None
            es_perf_resto = tipo_perf == "resto"
            es_blanqueria = any(w in tc_low for w in PALABRAS_BLANQUERIA)
            es_nespresso = "nespresso" in tit_low
            es_trimmer = any(w in tit_low for w in PALABRAS_TRIMMERS)
            es_esmalte = any(w in tc_low for w in PALABRAS_ESMALTES_UNAS)
            es_banda_fit = any(w in tc_low for w in PALABRAS_BANDAS_FITNESS)
            if es_banda_fit and info["precio"] >= 5_500:
                stats["desc_bajo"] += 1
                continue
            es_mochila = "mochila" in tc_low
            es_ticket_bajo = info["precio"] < PRECIO_TICKET_ALTO_MIN

            if es_tienda_lujo:
                desc_min_req = DESCUENTO_MIN_TIENDA_LUJO
            elif es_super:
                desc_min_req = DESCUENTO_MIN_SUPERMERCADO
            elif es_panales:
                desc_min_req = DESCUENTO_MIN_PANALES
            elif es_ropa_acc:
                desc_min_req = DESCUENTO_MIN_ACCESORIOS_ROPA
            elif es_auto:
                desc_min_req = DESCUENTO_MIN_AUTOS_ESCALA
            elif tipo_perf == "perfume":
                desc_min_req = DESCUENTO_MIN_PERFUME
            elif tipo_perf == "skincare":
                desc_min_req = DESCUENTO_MIN_SKINCARE
            elif es_perf_resto:
                desc_min_req = DESCUENTO_MIN_FARMACIA_RESTO
            else:
                desc_min_req = DESCUENTO_MINIMO

            if es_construccion:
                desc_min_req = max(desc_min_req, DESCUENTO_MIN_CONSTRUCCION_EASY)
            if es_blanqueria:
                desc_min_req = max(desc_min_req, DESCUENTO_MIN_BLANQUERIA)
            if es_nespresso:
                desc_min_req = max(desc_min_req, DESCUENTO_MIN_NESPRESSO)
            if es_trimmer:
                desc_min_req = max(desc_min_req, DESCUENTO_MIN_TRIMMERS)
            if es_esmalte:
                desc_min_req = max(desc_min_req, DESCUENTO_MIN_ESMALTES_UNAS)
            if es_banda_fit:
                desc_min_req = max(desc_min_req, DESCUENTO_MIN_BANDAS_FITNESS)
            if es_mochila:
                desc_min_req = max(desc_min_req, DESCUENTO_MIN_MOCHILAS)

            es_botin = "botin" in tit_low or "botín" in tit_low
            es_smartwatch = any(w in tit_low for w in ("smartwatch", "reloj inteligente"))
            es_maquillaje_set = any(w in tit_low for w in ("makeup set", "make up set", "set de maquillaje", "brocha", "brush"))
            es_skate = any(w in tit_low for w in ("skate", "skateboard", "longboard", "roller", "rollers", "patin", "patín"))
            es_juguete_no_top = rubro == "jugueteria" and not any(
                m in f"{tit_low} {info['marca'].lower()}"
                for m in (MARCAS_COLECCIONABLES + MARCAS_AUTOS_ESCALA)
            )
            if es_botin:
                desc_min_req = max(desc_min_req, DESCUENTO_MIN_CALZADO_BOTINES)
            if es_calz_sec:
                desc_min_req = max(desc_min_req, DESCUENTO_MIN_CALZADO_SECUNDARIO)
            if es_skate:
                desc_min_req = max(desc_min_req, DESCUENTO_MIN_SKATE_PATIN)
            if es_smartwatch:
                desc_min_req = max(desc_min_req, DESCUENTO_MIN_SMARTWATCH)
            if es_maquillaje_set:
                desc_min_req = max(desc_min_req, DESCUENTO_MIN_MAQUILLAJE_SET)
            if es_juguete_no_top:
                desc_min_req = max(desc_min_req, DESCUENTO_MIN_JUGUETES_NO_TOP)

            if es_ninos:
                desc_min_req = max(desc_min_req, 80)

            if es_ticket_bajo and not tag_target and tipo_perf != "perfume":
                desc_min_req = max(desc_min_req, 70)

            es_desc_normal = desc_min_req <= info["descuento"] <= DESCUENTO_MAXIMO
            ref_hist = max(previo_ult or 0, mediana or 0)
            es_baja_sobre_desc = bool(
                DETECTAR_BUGS_PRECIO
                and previo_ult and previo_ult > 0
                and info["precio_lista"] > 0
                and previo_ult <= info["precio_lista"] * 0.75
                and info["precio"] <= previo_ult * 0.82
                and info["precio"] <= info["precio_lista"] * 0.50
            )
            es_caida_hist = bool(
                (DETECTAR_BUGS_PRECIO and ref_hist > 0 and info["precio"] <= (ref_hist * CAIDA_HISTORIAL_BUG))
                or es_baja_sobre_desc
            )
            es_candidato_bug = bool(
                DETECTAR_BUGS_PRECIO and not es_ropa_acc and not es_super and not es_auto and not es_perf_resto and not es_panales and not es_tienda_lujo and not es_ninos and not es_construccion and not es_esmalte and not es_banda_fit and not es_trimmer
                and info["descuento"] < desc_min_req
                and orden in ("OrderByTopSaleDESC", "CATEGORIA")
            )

            if not (es_desc_normal or tag_target or es_caida_hist or es_candidato_bug):
                stats["desc_bajo"] += 1
                continue

            if info["descuento"] > DESCUENTO_MAXIMO:
                continue

            es_modo_bug = not (es_desc_normal or tag_target)
            if es_modo_bug and not es_caida_hist:
                if stats["bugs_chequeados"] >= 20:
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
            tag_target = detectar_precio_target(info["titulo"], precio_real, info["categoria"])
            if tag_target and rubro == "jugueteria" and not (
                tag_target.startswith("Pañales")
                or detectar_coleccionable_target(info["titulo"], precio_real)
            ):
                tag_target = None

            if not es_modo_bug and not tag_target and info["descuento"] < desc_min_req:
                stats["desc_bajo"] += 1
                continue

            if stats["comp_chequeadas"] >= MAX_COMP_POR_TIENDA:
                continue
            stats["comp_chequeadas"] += 1

            errores = []
            es_real, texto_comp, diff_comp, cant_grupos, ahorro_ars = comparar_en_competencia_vtex(
                comp_executor, tienda_info, uid, info["titulo"], info["marca"],
                info["ean"], info["ref_id"], precio_real, info["precio_lista"],
                seller_name=info["seller_name"], es_modo_bug=es_modo_bug,
                es_precio_target=bool(tag_target),
                es_ropa_acc=(es_ropa_acc or es_super or es_perf_resto),
                es_calz_sec=es_calz_sec,
                es_caida_hist=es_caida_hist,
                es_baja_sobre_desc=es_baja_sobre_desc,
                previo_ult=previo_ult or 0,
                errores=errores,
            )
            if not es_real:
                if errores and cant_grupos < MIN_GRUPOS_COMPARABLES:
                    stats["err_temp"] += 1
                    marcar_visto(vistos, uid, TTL_DESCARTE_CON_ERRORES, precio=precio_real)
                else:
                    stats["falso_desc"] += 1
                    marcar_visto(vistos, uid, TTL_DESCARTADO, precio=precio_real)
                continue

            if es_relacion_calidad_precio_absurda(info["titulo"], precio_real, diff_comp=diff_comp, cant_grupos=cant_grupos):
                stats["falso_desc"] += 1
                marcar_visto(vistos, uid, TTL_DESCARTADO, precio=precio_real)
                log_csv(uid, nombre_tienda, rubro, info["titulo"], precio_real, 0, cant_grupos, "calidad_precio_absurda")
                continue

            estado_link = link_valido(session, base_url, info["link"])
            if estado_link is None:
                stats["err_temp"] += 1
                continue
            if estado_link is False:
                stats["link_roto"] += 1
                marcar_visto(vistos, uid, TTL_DESCARTADO, precio=precio_real)
                log_csv(uid, nombre_tienda, rubro, info["titulo"], precio_real, 0, cant_grupos, "link_roto")
                continue

            bonus = bonus_ejemplo_real(
                info["titulo"], precio_real, descuento=info["descuento"],
                diff_comp=diff_comp, tag_target=tag_target
            )
            score = (diff_comp * 100) + min(ahorro_ars / 5000, 50) + (cant_grupos * 10) + bonus
            alerta = {
                "uid": uid, "tienda": nombre_tienda, "rubro": rubro, "info": info,
                "precio_real": precio_real, "texto_comp": texto_comp, "diff_comp": diff_comp,
                "cant_grupos": cant_grupos, "ahorro_ars": ahorro_ars, "es_bug": es_modo_bug,
                "tag_target": tag_target, "previo_min": previo_min, "mediana": mediana,
                "cant_dias": cant_dias, "clave_ean": clave_ean, "clave_mod": clave_mod, "score": score,
            }

            if (not defer_para_top) and (es_modo_bug or tag_target or diff_comp >= UMBRAL_SALIDA_DIRECTA) and enviadas_instantaneas[0] < max_al:
                try:
                    ok_env = enviar_alerta_telegram(alerta)
                    if ok_env is not False:
                        persistir_alerta_enviada(alerta, vistos, historial)
                        enviadas_instantaneas[0] += 1
                        enviado_o_encolado = True
                        motivo_log = "TARGET" if tag_target else ("BUG" if es_modo_bug else "OK")
                        print(
                            f"   📤 ENVIADA ({nombre_tienda}) [{motivo_log}]: {info['titulo'][:40]} | "
                            f"{pesos(precio_real)} (lista {pesos(info['precio_lista'])}) | "
                            f"-{diff_comp}% vs ref | {cant_grupos} comp",
                            flush=True,
                        )
                        time.sleep(PAUSA_ENTRE_ALERTAS)
                except Exception as e:
                    print(f"   ⚠️ Error Telegram ({uid}): {e}", flush=True)
            else:
                candidatos_tienda.append(alerta)
                enviado_o_encolado = True
        finally:
            if not enviado_o_encolado:
                liberar_claves(claves)


def mezclar_top_por_tier(items, limite, tier_fn=None, mult_pool=2.5, bonus_pool=4):
    """Mantiene arriba los mejores tiers (bugs/targets/mega-off) y rota
    aleatoriamente los candidatos equivalentes dentro del pool superior.
    Asume que `items` ya esta ordenado de mejor a peor.
    """
    if len(items) <= 1 or limite <= 0:
        return items
    pool_size = min(len(items), max(limite, int(limite * mult_pool) + bonus_pool))
    pool = list(items[:pool_size])
    resto = list(items[pool_size:])
    if tier_fn is None:
        random.shuffle(pool)
        return pool + resto
    grupos = {}
    orden_tiers = []
    for it in pool:
        t = tier_fn(it)
        if t not in grupos:
            grupos[t] = []
            orden_tiers.append(t)
        grupos[t].append(it)
    salida = []
    for t in orden_tiers:
        g = grupos[t]
        random.shuffle(g)
        salida.extend(g)
    return salida + resto


def despachar_cola(candidatos, enviadas, vistos, historial, max_alertas=None):
    limite = max_alertas if max_alertas is not None else MAX_ALERTAS_POR_TIENDA
    candidatos.sort(key=lambda a: a["score"], reverse=True)
    candidatos = mezclar_top_por_tier(
        candidatos,
        limite,
        tier_fn=lambda a: (
            1 if a.get("tag_target") else 0,
            1 if a.get("es_bug") else 0,
            int(a.get("score", 0) // 15),
        ),
    )
    for alerta in candidatos:
        try:
            if enviadas[0] < limite:
                ok_env = enviar_alerta_telegram(alerta)
                if ok_env is not False:
                    persistir_alerta_enviada(alerta, vistos, historial)
                    enviadas[0] += 1
                    motivo_log = "TARGET" if alerta.get("tag_target") else ("BUG" if alerta.get("es_bug") else "OK")
                    print(
                        f"   📤 ENVIADA ({alerta['tienda']}) [{motivo_log}]: {alerta['info']['titulo'][:40]} | "
                        f"{pesos(alerta['precio_real'])} (lista {pesos(alerta['info']['precio_lista'])}) | "
                        f"-{alerta['diff_comp']}% vs ref | {alerta['cant_grupos']} comp",
                        flush=True,
                    )
                    time.sleep(PAUSA_ENTRE_ALERTAS)
        except Exception as e:
            print(f"   ⚠️ Error Telegram ({alerta['uid']}): {e}", flush=True)
        finally:
            liberar_claves((alerta["uid"], alerta["clave_ean"], alerta["clave_mod"]))
    candidatos.clear()
    checkpoint(vistos, historial)


def escanear_una_tienda(tienda_info, comp_executor, vistos, historial, turnos):
    nombre = tienda_info["nombre"]
    base_url = tienda_info["url"]
    rubro = tienda_info["rubro"]
    grupo = tienda_info["grupo"]
    max_al = tienda_info.get("max_alertas") or MAX_ALERTAS_POR_TIENDA
    defer_para_top = bool(tienda_info.get("max_alertas"))
    session = get_thread_session()
    candidatos_tienda = []
    enviadas_instantaneas = [0]
    stats = {
        "revisados": 0, "max_desc": 0, "ya_vistos": 0, "fuera_rubro": 0,
        "desc_bajo": 0, "sin_stock": 0, "precio_cambio": 0, "link_roto": 0,
        "falso_desc": 0, "err_temp": 0, "bugs_chequeados": 0, "comp_chequeadas": 0,
        "procesados_vuelta": set(),
    }

    if time.time() > _deadline:
        print(f"⏭️ {nombre}: sin tiempo en esta vuelta", flush=True)
        return 0, nombre, 0
    print(f"🏬 Escaneando {nombre} [{rubro}]...", flush=True)
    fin_tienda = min(_deadline, time.time() + SEGUNDOS_POR_TIENDA)
    stats["fin"] = fin_tienda

    # 1) Búsquedas directas por palabra clave
    if rubro == "electro" and grupo in GRUPOS_RETAIL_ELECTRO:
        for q_ft, q_ord in QUERIES_DIRECTAS_ELECTRO:
            if time.time() > fin_tienda or enviadas_instantaneas[0] >= max_al:
                break
            productos = buscar_vtex(session, base_url, 0, 29, ft=q_ft, orden=q_ord)
            if productos:
                evaluar_lote_productos(
                    session, comp_executor, tienda_info, productos, vistos, historial,
                    candidatos_tienda, enviadas_instantaneas, stats, orden="CATEGORIA"
                )
            time.sleep(PAUSA_ENTRE_REQUESTS)
    elif rubro == "deportes":
        for q_ft, q_ord in QUERIES_DIRECTAS_DEPORTES:
            if time.time() > fin_tienda or enviadas_instantaneas[0] >= max_al:
                break
            productos = buscar_vtex(session, base_url, 0, 49, ft=q_ft, orden=q_ord)
            if productos:
                evaluar_lote_productos(
                    session, comp_executor, tienda_info, productos, vistos, historial,
                    candidatos_tienda, enviadas_instantaneas, stats, orden="CATEGORIA"
                )
            time.sleep(PAUSA_ENTRE_REQUESTS)
    elif rubro == "jugueteria":
        for q_ft, q_ord in QUERIES_DIRECTAS_JUGUETERIA:
            if time.time() > fin_tienda or enviadas_instantaneas[0] >= max_al:
                break
            productos = buscar_vtex(session, base_url, 0, 29, ft=q_ft, orden=q_ord)
            if productos:
                evaluar_lote_productos(
                    session, comp_executor, tienda_info, productos, vistos, historial,
                    candidatos_tienda, enviadas_instantaneas, stats, orden="CATEGORIA"
                )
            time.sleep(PAUSA_ENTRE_REQUESTS)
    elif rubro in ("outdoor", "bazar", "varios", "accesorios"):
        for q_ft, q_ord in QUERIES_DIRECTAS_VARIOS:
            if time.time() > fin_tienda or enviadas_instantaneas[0] >= max_al:
                break
            productos = buscar_vtex(session, base_url, 0, 29, ft=q_ft, orden=q_ord)
            if productos:
                evaluar_lote_productos(
                    session, comp_executor, tienda_info, productos, vistos, historial,
                    candidatos_tienda, enviadas_instantaneas, stats, orden="CATEGORIA"
                )
            time.sleep(PAUSA_ENTRE_REQUESTS)

    # 2) Barrido global rotado
    turno = obtener_turno_tienda(turnos, base_url)
    ordenes_rotadas = ORDENES_GLOBALES[turno % len(ORDENES_GLOBALES):] + ORDENES_GLOBALES[:turno % len(ORDENES_GLOBALES)]
    for orden in ordenes_rotadas:
        for pagina in range(PAGINAS_GLOBALES):
            if time.time() > fin_tienda:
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
            if not defer_para_top:
                despachar_cola(candidatos_tienda, enviadas_instantaneas, vistos, historial, max_alertas=max_al)
            time.sleep(PAUSA_ENTRE_REQUESTS)

    # 3) Subcategorías rotadas
    palabras_r = RUBROS_FILTRO.get(rubro, ())
    subcats = obtener_subcategorias(session, base_url)
    subcats.sort(key=lambda c: any(r in c["name"].lower() for r in palabras_r), reverse=True)
    bloque = rotar_lista(subcats, turno, MAX_SUBCATEGORIAS_POR_TIENDA)
    for cat in bloque:
        if time.time() > fin_tienda:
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

    despachar_cola(candidatos_tienda, enviadas_instantaneas, vistos, historial, max_alertas=max_al)
    total_tienda = enviadas_instantaneas[0]
    print(
        f"   -> {nombre}: {total_tienda} enviadas | "
        f"rev: {stats['revisados']} | desc: {stats['fuera_rubro']} excl, "
        f"{stats['sin_stock']} s/stock, {stats['falso_desc']} falsos/caros, {stats['link_roto']} rotos, "
        f"{stats['err_temp']} errores, {stats['desc_bajo']} desc bajo",
        flush=True,
    )
    return total_tienda, nombre, stats["revisados"]


# ==============================================================================
# MÓDULO HARDGAMERS (Hardware / Periféricos / Redes)
# ==============================================================================
def _hg_familia_query(query):
    for fam in (
        "nvme", "ssd", "ddr4", "ddr5", "sodimm", "mother", "ryzen",
        "i3 ", "i5 ", "i7 ", "ultra ", "rx ", "rtx", "monitor",
        "fuente", "watercooling", "refrigeracion", "gabinete", "teclado", "mousepad",
        "mouse pad", "mouse", "joystick", "gamepad", "silla", "router",
    ):
        if fam in query:
            if fam in ("ryzen", "i3 ", "i5 ", "i7 ", "ultra "):
                return "cpu"
            if fam in ("rx ", "rtx"):
                return "gpu"
            if fam in ("ddr4", "ddr5", "sodimm"):
                return "ram"
            if fam in ("watercooling", "refrigeracion"):
                return "watercooling"
            if fam in ("mousepad", "mouse pad"):
                return "mousepad"
            if fam in ("joystick", "gamepad"):
                return "joystick"
            return fam.strip()
    return query.split()[0]


def _hg_coincide_categoria(query, t_low):
    t_norm = normalizar_texto(t_low)
    if "nvme" in query or "ssd" in query:
        if "nvme" in query:
            if not any(w in t_norm for w in ("nvme", "m.2", "m2")):
                return False
        else:
            if "ssd" not in t_norm or any(w in t_norm for w in ("nvme", "m.2", "m2")):
                return False

        if any(c in query for c in ("120gb", "128gb")):
            return bool(re.search(r"\b(?:120|128)gb\b", t_norm)) and not re.search(r"\b(?:240|250|256|480|500|512|960)gb\b|\b(?:1tb|2tb|4tb)\b", t_norm)
        if any(c in query for c in ("480gb", "512gb")):
            return bool(re.search(r"\b(?:480|500|512)gb\b", t_norm)) and not re.search(r"\b(?:960gb|1tb|2tb|4tb)\b", t_norm)
        if "1tb" in query:
            return bool(re.search(r"\b(?:960gb|1000gb|1024gb|1tb)\b", t_norm)) and not re.search(r"\b(?:480|500|512)gb\b|\b(?:2tb|4tb)\b", t_norm)
        if "2tb" in query:
            return bool(re.search(r"\b(?:2000gb|2048gb|2tb)\b", t_norm)) and not re.search(r"\b(?:480|500|512|960)gb\b|\b(?:1tb|4tb)\b", t_norm)
        return True
    if "ddr4" in query or "ddr5" in query:
        gen_ok = ("ddr4" in t_norm) if "ddr4" in query else ("ddr5" in t_norm)
        if not gen_ok:
            return False
        es_sodimm_prod = any(w in t_norm for w in PALABRAS_SODIMM)
        if ("sodimm" in query) != es_sodimm_prod:
            return False
        if re.search(r"\b8\s*gb\b(?!it)", query):
            return bool(re.search(r"\b8\s*gb\b(?!it)", t_norm)) and not re.search(r"\b(?:16|32|64)\s*gb\b(?!it)|2x8", t_norm)
        if re.search(r"\b16\s*gb\b(?!it)", query):
            if re.search(r"\b8\s*gb\b(?!it)", t_norm) and "2x8" not in t_norm:
                return False
            return bool(re.search(r"\b16\s*gb\b(?!it)|2x8", t_norm)) and not re.search(r"\b(?:32|64)\s*gb\b(?!it)|2x16", t_norm)
        return True
    if "mother" in query:
        if any(bad in t_norm for bad in ("a320", "a520", "h310", "h410", "h510", "h610")):
            return False
        chipset = query.replace("mother", "").strip()
        return chipset in t_norm
    if any(k in query for k in ("ryzen", "i3 ", "i5 ", "i7 ", "ultra ")):
        tokens_q = query.split()
        return all(tok in t_norm for tok in tokens_q)
    if "rtx" in query or "rx " in query:
        if "9060 xt 8gb" in query:
            return "9060" in t_norm and "xt" in t_norm and "8gb" in t_norm
        if "9070 gre" in query:
            return "9070" in t_norm and "gre" in t_norm
        if "5060 ti 16gb" in query:
            return "5060" in t_norm and "ti" in t_norm and "16gb" in t_norm
        if "super" in query:
            return "4070" in t_norm and "super" in t_norm
        if "ti" in query:
            base_num = query.split()[1]
            if base_num == "5060":
                return base_num in t_norm and "ti" in t_norm and "16gb" not in t_norm
            return base_num in t_norm and "ti" in t_norm
        if "xt" in query:
            base_num = query.split()[1]
            return base_num in t_norm and "xt" in t_norm and "gre" not in t_norm
        if any(x in query for x in ("4060", "4070", "5060", "5070", "5080", "9050", "9060", "9070")):
            base_num = query.split()[1]
            return base_num in t_norm and not any(w in t_norm for w in ("super", "ti", "xt", "gre"))
        tokens_q = query.split()
        return all(tok in t_norm for tok in tokens_q)
    if "monitor" in query:
        if not re.search(r"\bmonitor\b", t_norm) or _es_monitor_accesorio(t_norm):
            return False
        if "qhd" in query or "2k" in query:
            return _es_monitor_qhd_real(t_norm)
        if "4k" in query:
            return _es_monitor_4k_real(t_norm)
        m_hz = re.search(r"\b(\d{3})\s*hz\b", t_norm)
        if any(h in query for h in ("320hz", "360hz")):
            return bool(m_hz and int(m_hz.group(1)) > 310)
        if any(h in query for h in ("240hz", "280hz", "300hz")):
            return bool(m_hz and 240 <= int(m_hz.group(1)) <= 309)
        if "180hz" in query:
            return bool(m_hz and 180 <= int(m_hz.group(1)) <= 239)
        if "monitor 19" in query:
            pulg = _pulgadas_monitor(t_norm)
            return pulg is not None and pulg <= 20.5
        if "monitor 22" in query:
            pulg = _pulgadas_monitor(t_norm)
            return pulg is not None and 20.5 < pulg <= 22.5
        if "monitor 24" in query:
            pulg = _pulgadas_monitor(t_norm)
            return pulg is not None and 22.5 < pulg <= 24.5
        return True
    if "watercooling" in query or "refrigeracion" in query:
        return any(w in t_norm for w in ("watercooling", "water cooling", "liquid", "liquida", "líquida", "aio"))
    if "80 plus white" in query:
        return "fuente" in t_norm and "white" in t_norm and "gabinete" not in t_norm and "cooler" not in t_norm
    if "80 plus bronze" in query:
        return "fuente" in t_norm and "bronze" in t_norm and "gabinete" not in t_norm and "cooler" not in t_norm
    if "80 plus silver" in query:
        return "fuente" in t_norm and "silver" in t_norm and "gabinete" not in t_norm and "cooler" not in t_norm
    if "80 plus gold" in query:
        return "fuente" in t_norm and "gold" in t_norm and "gabinete" not in t_norm and "cooler" not in t_norm
    if "full modular" in query:
        return (
            "fuente" in t_norm
            and "modular" in t_norm
            and "full" in t_norm
            and "semi" not in t_norm
            and "gabinete" not in t_norm
            and "cooler" not in t_norm
        )
    if "fuente" in query:
        return "fuente" in t_norm and "gabinete" not in t_norm and "cooler" not in t_norm
    if "gabinete" in query:
        return "gabinete" in t_norm
    if "teclado" in query:
        return "teclado" in t_norm
    if "mousepad" in query or "mouse pad" in query:
        return ("mousepad" in t_norm or "mouse pad" in t_norm) and "xxl" in t_norm
    if "mouse" in query:
        if "mouse" not in t_norm or "mousepad" in t_norm:
            return False
        if "3395se" in query:
            return "3395se" in t_norm
        if "3395" in query:
            return "3395" in t_norm and "3395se" not in t_norm
        return True
    if "joystick" in query or "gamepad" in query:
        return "joystick" in t_norm or "gamepad" in t_norm
    if "silla gamer" in query:
        return "silla" in t_norm
    if "router" in query:
        return "router" in t_norm
    return True


def buscar_hardgamers(session, query, precio_tope):
    url = f"https://www.hardgamers.com.ar/search?text={urllib.parse.quote_plus(query)}&sort=price_asc"
    try:
        r = session.get(url, headers=HEADERS_WEB, timeout=10)
        if r.status_code != 200:
            print(f"   ⚠️ HG HTTP {r.status_code} en '{query}'", flush=True)
            return None
    except requests.RequestException as e:
        print(f"   ⚠️ HG error red en '{query}': {e}", flush=True)
        return None

    soup = BeautifulSoup(r.text, "html.parser")
    encontrados = []

    for art in soup.select("article.One-Bit-Product"):
        disp_el = art.select_one('link[itemprop="availability"]')
        if disp_el and "OutOfStock" in disp_el.get("href", ""):
            continue

        nombre_el = art.select_one("p.product-name")
        tienda_el = art.select_one("p.store")
        precio_el = art.select_one('span[itemprop="price"]')
        link_el = art.select_one("a.img-container[href]")

        if not (nombre_el and precio_el and link_el):
            continue

        titulo = nombre_el.get_text(strip=True)
        t_low = titulo.lower()
        permitidas = set().union(*(v for k, v in HG_PERMITIDAS.items() if k in query))
        if tiene(t_low, [p for p in HG_EXCLUIR if p not in permitidas]):
            continue
        if not _hg_coincide_categoria(query, t_low):
            continue

        tienda = tienda_el.get_text(strip=True) if tienda_el else "HardGamers"
        try:
            precio = int(float(precio_el.get("content", "0")))
        except ValueError:
            continue

        if precio < PRECIO_MINIMO_ARS:
            continue

        href = link_el.get("href", "")
        link = f"https://www.hardgamers.com.ar{href}" if href.startswith("/") else href
        if "/product/" in href:
            uid = f"HG_{href.split('/product/')[-1]}"
        else:
            digest = hashlib.md5(f"{titulo}|{tienda}".encode("utf-8")).hexdigest()[:12]
            uid = f"HG_{digest}"

        img_el = art.select_one('img[itemprop="image"]') or art.select_one("img.img")
        imagen = ""
        if img_el:
            raw_img = (img_el.get("data-src") or img_el.get("src") or "").strip()
            raw_low = raw_img.lower()
            if not any(bad in raw_low for bad in (".svg", "star.svg", "image-not-available", "no-image", "no_image", "sin-imagen", "sin_imagen", "imagen-no-disponible", "imagen_no_disponible", "noimage", "nofound", "placeholder", "not-found", "not_found")):
                if raw_img.startswith("//"):
                    imagen = f"https:{raw_img}"
                elif raw_img.startswith("/"):
                    imagen = f"https://www.hardgamers.com.ar{raw_img}"
                elif raw_img.startswith("http"):
                    imagen = raw_img

        encontrados.append({
            "uid": uid, "titulo": titulo, "tienda": tienda,
            "precio": precio, "tope": precio_tope, "link": link,
            "imagen": imagen or None,
        })

    encontrados.sort(key=lambda x: x["precio"])
    return encontrados


def _verificar_stock_destino_hg(session, url):
    """Chequeo liviano de stock en la tienda destino de HardGamers (fail-open ante 403/timeout)."""
    if not url or not url.startswith("http"):
        return True
    try:
        r = session.get(url, headers=HEADERS_WEB, timeout=7, allow_redirects=True)
    except requests.RequestException:
        return True
    if r.status_code in (404, 410):
        return False
    if r.status_code != 200:
        return True
    low = (r.text or "").lower()
    if any(
        frase in low
        for frase in (
            "producto no disponible",
            "no se encuentra disponible en este momento",
            "no hay stock disponible",
            "este producto está agotado",
            "este producto esta agotado",
            "avisarme cuando haya stock",
            "sin stock por el momento",
            "no disponible por el momento",
            "producto agotado",
            "out of stock",
            "sold out",
            "publicación finalizada",
            "publicacion finalizada",
        )
    ):
        return False
    if "schema.org/outofstock" in low and "schema.org/instock" not in low:
        return False
    if re.search(r"<(?:button|div|span|p)[^>]*class=[\"'][^\"']*(?:out-of-stock|sin-stock|agotado)[^\"']*[\"']", low):
        return False
    return True


def obtener_link_final_hardgamers(session, hg_url):
    dominios_ignorar = (
        "hardgamers.com.ar", "facebook.com", "instagram.com",
        "twitter.com", "x.com", "youtube.com", "whatsapp.com",
        "google.com", "googletagmanager.com", "mercadolibre.com",
        "althaus.agency", "afip.gob.ar", "mercadopago.com",
        "linkedin.com", "tiktok.com", "twitch.tv", "discord.gg",
        "discord.com", "github.com", "cloudflare.com", "w3.org",
        "schema.org", "fonts.googleapis.com", "datafiscal",
    )

    def _ignorar_url(url_chk):
        if not url_chk:
            return True
        try:
            host = (urllib.parse.urlparse(url_chk).netloc or "").lower().split(":")[0]
        except Exception:
            return True
        if not host:
            return True
        return any(host == d or host.endswith(f".{d}") for d in dominios_ignorar)

    try:
        r = session.get(hg_url, headers=HEADERS_WEB, timeout=8)
        if r.status_code != 200:
            return hg_url
        soup = BeautifulSoup(r.text, "html.parser")
        for tag in soup.select("footer, header, nav"):
            tag.decompose()

        for a in soup.select("a[href]"):
            texto = a.get_text(" ", strip=True).lower()
            href = a.get("href", "").strip()
            if not href or href.startswith("#") or href.startswith("javascript:"):
                continue

            if "ver producto en" in texto or "ir a la tienda" in texto or "comprar" in texto:
                if href.startswith("http") and not _ignorar_url(href):
                    return href
                url_redir = f"https://www.hardgamers.com.ar{href}" if href.startswith("/") else href
                try:
                    rr = session.get(url_redir, headers=HEADERS_WEB, allow_redirects=True, timeout=7, stream=True)
                    final_url = rr.url
                    rr.close()
                    if final_url and not _ignorar_url(final_url):
                        return final_url
                except requests.RequestException:
                    pass

        for a in soup.select("main a[href^='http'], article a[href^='http']"):
            href = a.get("href", "").strip()
            if not _ignorar_url(href):
                return href
    except requests.RequestException:
        pass
    return hg_url


def _clave_dedup_hg_modelo(titulo):
    """Agrupa variantes del mismo modelo (ej: 3 Arkham/Arkhan 25 320Hz aunque una tienda meta spam 180/240/280/300Hz)."""
    t = normalizar_texto(titulo or "").replace("full hd", "fhd").replace("arkhan", "arkham")
    if "monitor" in t:
        m_marca = re.search(
            r"\b(arkham|asus|msi|lg|samsung|gigabyte|aoc|acer|benq|viewsonic|dell|hp|lenovo|"
            r"philips|dahua|hikvision|koorui|redragon|noblex|tcl|xiaomi|valkyrie|solarmax|level\s*up)\b",
            t,
        )
        m_pulg = re.search(r"\b(19|20|22|24|25|27|28|32|34)(?:\s*pulg(?:adas)?)?\b", t)
        hz_vals_m = [int(h) for h in re.findall(r"\b(\d{2,3})\s*hz\b", t)]
        if m_marca and hz_vals_m:
            marca_k = re.sub(r"\s+", "", m_marca.group(1))
            pulg_k = m_pulg.group(1) if m_pulg else "x"
            return f"mon_{marca_k}_{pulg_k}_{max(hz_vals_m)}hz"
    ruido = {
        "monitor", "gamer", "gaming", "pulgadas", "pulg", "ips", "va", "tn", "led",
        "fhd", "hd", "1ms", "0", "5ms", "hdmi", "dp", "displayport", "vga", "usb",
        "negro", "black", "blanco", "white", "rgb", "argb", "curvo", "plano", "freesync",
    }
    toks = [w for w in re.findall(r"[a-z0-9]+", t) if w not in ruido and len(w) > 1]
    hz_vals = [int(m.group(1)) for w in toks if (m := re.fullmatch(r"(\d{2,3})hz", w))]
    if hz_vals:
        max_hz = f"{max(hz_vals)}hz"
        toks = [w for w in toks if not re.fullmatch(r"\d{2,3}hz", w)] + [max_hz]
    return " ".join(sorted(set(toks), key=lambda w: (w[0].isdigit(), w))[:5])


def ejecutar_hardgamers(vistos, historial):
    print("\n🖥️ Escaneando HardGamers (Hardware / Periféricos / Redes)...", flush=True)
    enviadas = 0
    bloqueos_seguidos = 0
    por_familia = {}
    por_modelo_hg = {}
    enviados_vuelta = set()
    casi_topes = []
    with crear_sesion() as session:
        for query, tope, etiqueta in HG_BUSQUEDAS:
            if enviadas >= HG_MAX_ALERTAS or time.time() > _deadline:
                break

            fam = _hg_familia_query(query)
            if por_familia.get(fam, 0) >= HG_MAX_POR_FAMILIA:
                continue

            resultados = buscar_hardgamers(session, query, tope)
            if resultados is None:
                bloqueos_seguidos += 1
                if bloqueos_seguidos >= HG_MAX_BLOQUEOS:
                    print("   🛑 HardGamers cortado por bloqueos/rate-limit seguidos.", flush=True)
                    break
                time.sleep(HG_PAUSA_REQ * 2)
                continue
            bloqueos_seguidos = 0

            if not resultados:
                print(f"   · HG '{query}': 0 matches filtrados", flush=True)
            elif resultados[0]["precio"] > tope:
                p_min = resultados[0]["precio"]
                if p_min <= tope * 1.03:
                    pct_extra = (p_min / tope - 1) * 100
                    print(
                        f"   👀 CASI-TOPE HG (+{pct_extra:.1f}%): '{query}' -> {resultados[0]['titulo'][:50]} "
                        f"a {pesos(p_min)} vs tope {pesos(tope)} ({resultados[0]['tienda']})",
                        flush=True,
                    )
                    casi_topes.append((pct_extra, query, resultados[0]["titulo"][:50], p_min, tope, resultados[0]["tienda"]))
                else:
                    print(f"   · HG '{query}': más barato {pesos(p_min)} > tope {pesos(tope)}", flush=True)

            for item in resultados[:5]:
                if enviadas >= HG_MAX_ALERTAS or por_familia.get(fam, 0) >= HG_MAX_POR_FAMILIA:
                    break

                clave_dup = (re.sub(r"\s+", " ", item["titulo"].lower().strip()), item["tienda"].lower().strip(), item["precio"])
                if clave_dup in enviados_vuelta:
                    continue
                clave_mod_hg = _clave_dedup_hg_modelo(item["titulo"])
                limite_mod_hg = 2 if "monitor" in item["titulo"].lower() else 1
                if clave_mod_hg and por_modelo_hg.get(clave_mod_hg, 0) >= limite_mod_hg:
                    continue

                previo_min, previo_ult, mediana, cant_dias = actualizar_historial(historial, item["uid"], item["precio"])
                ref_hist = max(previo_ult or 0, mediana or 0)
                es_baja_hist = bool(
                    ref_hist > 0 and cant_dias >= 1 and item["precio"] <= (ref_hist * HG_CAIDA_HISTORIAL)
                )
                _tope_item = 225_000 if "27dq721" in item["titulo"].lower() else item["tope"]
                es_target_ok = item["precio"] <= _tope_item

                if not (es_target_ok or es_baja_hist):
                    continue

                with _state_lock:
                    reg_visto = vistos.get(item["uid"])
                    if isinstance(reg_visto, dict):
                        p_prev = reg_visto.get("precio")
                        ts_prev = reg_visto.get("ts") or 0
                        bajo_extra = bool(p_prev and item["precio"] <= p_prev * REAVISO_CAIDA_EXTRA)
                        pasaron_24h = bool(ts_prev and (time.time() - ts_prev) >= 24 * 3600)
                        precio_ok = bool(not p_prev or item["precio"] <= p_prev * 1.05)
                        if not (bajo_extra or (pasaron_24h and precio_ok)):
                            continue

                motivo_hg = (
                    f"🎯 <b>Precio objetivo en {html.escape(item['tienda'])}</b> ({html.escape(etiqueta)})"
                    if es_target_ok
                    else f"🔥 <b>Baja fuerte en {html.escape(item['tienda'])}</b> (-{round((1 - item['precio'] / ref_hist) * 100)}% vs historial)"
                )

                extra_hist = f"\n📉 Bajó desde {pesos(ref_hist)}" if es_baja_hist else ""
                if mediana and previo_min and cant_dias >= MIN_DIAS_MEDIANA:
                    extra_hist += f"\n📈 Habitual {pesos(mediana)} · mín. {pesos(previo_min)} ({cant_dias} días)"

                link_final = obtener_link_final_hardgamers(session, item["link"])
                if link_final and link_final != item["link"] and not _verificar_stock_destino_hg(session, link_final):
                    print(f"   🗑️ [SIN_STOCK_DESTINO] {item['titulo'][:45]} | {item['tienda']}", flush=True)
                    continue
                texto_boton = (
                    f"Ver en {html.escape(item['tienda'])}"
                    if link_final != item["link"]
                    else "Ver en HardGamers"
                )

                mensaje = (
                    f"{motivo_hg}\n"
                    f"📂 HARDWARE · HardGamers\n\n"
                    f"📦 <b>{html.escape(item['titulo'])}</b>\n"
                    f"💰 <b>Precio: {pesos(item['precio'])}</b>{extra_hist}\n\n"
                    f"🔗 <a href='{html.escape(link_final, quote=True)}'>{texto_boton}</a>"
                )
                try:
                    enviar_telegram_seguro(mensaje, foto=item.get("imagen"))
                    marcar_visto(vistos, item["uid"], TTL_ENVIADO, precio=item["precio"])
                    guardar_json_atomico(ARCHIVO_VISTOS, vistos)
                    guardar_json_atomico(ARCHIVO_HISTORIAL, historial)
                    enviados_vuelta.add(clave_dup)
                    if clave_mod_hg:
                        por_modelo_hg[clave_mod_hg] = por_modelo_hg.get(clave_mod_hg, 0) + 1
                    por_familia[fam] = por_familia.get(fam, 0) + 1
                    enviadas += 1
                    print(f"   📤 HG ENVIADA: {item['titulo'][:45]} | {pesos(item['precio'])} ({item['tienda']})", flush=True)
                    time.sleep(PAUSA_ENTRE_ALERTAS)
                except Exception as e:
                    print(f"   ⚠️ Error Telegram HG: {e}", flush=True)

            time.sleep(HG_PAUSA_REQ)

    if casi_topes:
        casi_topes.sort(key=lambda x: (x[0], x[3]))
        print(f"\n👀 Resumen Casi-Tope HG (<= +3%): {len(casi_topes)} detectadas", flush=True)
        for pct_extra, q_ct, tit_ct, p_ct, tope_ct, tienda_ct in casi_topes:
            print(
                f"   · (+{pct_extra:.1f}%) '{q_ct}': {tit_ct} | {pesos(p_ct)} vs tope {pesos(tope_ct)} ({tienda_ct})",
                flush=True,
            )

    print(f"✅ HardGamers finalizado. Alertas enviadas: {enviadas}", flush=True)
    return enviadas


def probar_tiendas():
    print(f"🧪 Probando conectividad de las {len(TIENDAS_VTEX)} tiendas VTEX...\n", flush=True)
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
                print(f"{'✅' if ok_cat else '❌'} {t['nombre']:22} | {t['rubro']:10} | {t['grupo']:16} | {extra}", flush=True)
            except Exception as e:
                print(f"❌ {t['nombre']:22} | {t['rubro']:10} | {e}", flush=True)


def ejecutar_tiendas():
    tiendas_activas = [t for t in TIENDAS_VTEX if t.get("escanear", True)]
    print(
        f"\n🚀 Bot VTEX PRO + HardGamers v4.33 ({len(tiendas_activas)} activas / {len(TIENDAS_VTEX)} comparables | "
        f"min {DESCUENTO_MINIMO}% OFF | sin comp {DESCUENTO_MIN_SIN_COMP_GENERAL}% | electro {DESCUENTO_MIN_SIN_COMP_ELECTRO}% | comp -{round((1-FACTOR_COMPETENCIA)*100)}% | super {DESCUENTO_MIN_SUPERMERCADO}% OFF | min {pesos(PRECIO_MINIMO_ARS)})",
        flush=True,
    )

    vistos_raw = cargar_json(ARCHIVO_VISTOS, {})
    vistos = limpiar_vistos_expirados(vistos_raw if isinstance(vistos_raw, dict) else {})
    historial_raw = cargar_json(ARCHIVO_HISTORIAL, {})
    historial = limpiar_historial_viejo(historial_raw if isinstance(historial_raw, dict) else {})
    turnos_raw = cargar_json(ARCHIVO_TURNOS, {})
    turnos = turnos_raw if isinstance(turnos_raw, dict) else {}

    global _deadline
    alertas_totales = 0
    resultados_tienda = []
    inicio = time.time()
    _deadline = inicio + MINUTOS_MAXIMOS * 60
    _fallos_dominio.clear()
    _enviados_titulo_precio.clear()

    tiendas_retail_electro = [t for t in tiendas_activas if t["grupo"] in GRUPOS_RETAIL_ELECTRO]
    tiendas_resto = [t for t in tiendas_activas if t["grupo"] not in GRUPOS_RETAIL_ELECTRO]
    if tiendas_resto:
        salto = (obtener_turno_tienda(turnos, "_orden_tiendas") * 24) % len(tiendas_resto)
        tiendas_resto = tiendas_resto[salto:] + tiendas_resto[:salto]
    tiendas_activas = tiendas_retail_electro + tiendas_resto

    with ThreadPoolExecutor(max_workers=MAX_WORKERS_TIENDAS) as tienda_exec, \
         ThreadPoolExecutor(max_workers=MAX_WORKERS_COMPETENCIA) as comp_exec, \
         ThreadPoolExecutor(max_workers=1) as hg_exec:
        futuro_hg = hg_exec.submit(ejecutar_hardgamers, vistos, historial)
        futuros = {
            tienda_exec.submit(escanear_una_tienda, t, comp_exec, vistos, historial, turnos): t["nombre"]
            for t in tiendas_activas
        }
        for fut in as_completed(futuros):
            nombre_t = futuros[fut]
            try:
                cnt, nom, rev = fut.result()
                alertas_totales += cnt
                resultados_tienda.append((nom, cnt, rev))
            except Exception as e:
                print(f"   ⚠️ Error en hilo de tienda ({nombre_t}): {e}", flush=True)
                resultados_tienda.append((nombre_t, 0, 0))
            checkpoint(vistos, historial)
        try:
            alertas_totales += futuro_hg.result()
        except Exception as e:
            print(f"   ⚠️ Error en HardGamers: {e}", flush=True)

    try:
        alertas_totales += enviar_resumen_2x1(vistos)
    except Exception as e:
        print(f"   ⚠️ Error enviando 2x1: {e}", flush=True)

    guardar_json_atomico(ARCHIVO_VISTOS, vistos)
    guardar_json_atomico(ARCHIVO_HISTORIAL, historial)
    guardar_json_atomico(ARCHIVO_TURNOS, turnos)

    imprimir_casi_topes_vtex()
    sin_alertas = sorted(n for n, cnt, rev in resultados_tienda if cnt == 0 and rev > 0)
    bloqueadas_o_vacias = sorted(n for n, cnt, rev in resultados_tienda if rev == 0)
    if sin_alertas:
        print(f"\n📋 Sin alertas en esta pasada (revisar a mano): {', '.join(sin_alertas)}", flush=True)
    if bloqueadas_o_vacias:
        print(f"🚫 403 / sin lectura en runner: {', '.join(bloqueadas_o_vacias)}", flush=True)

    duracion = round(time.time() - inicio, 1)
    print(f"\n✅ Barrido total finalizado en {duracion}s. Alertas enviadas: {alertas_totales}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Bot VTEX PRO + HardGamers v4.33")
    parser.add_argument("--test-tiendas", action="store_true", help="Verifica qué tiendas responden OK")
    parser.add_argument("--reset", action="store_true", help="Vacía vistos, historial, turnos y decisiones.csv antes de correr")
    parser.add_argument("--loop", action="store_true", help="Ejecuta en bucle continuo")
    parser.add_argument("--intervalo", type=int, default=300, help="Segundos entre pasadas en modo --loop")
    args = parser.parse_args()

    if args.reset:
        resetear_archivos_estado()
        print("🧹 Estado reiniciado (vistos, historial, turnos y decisiones.csv vaciados).", flush=True)

    if args.test_tiendas:
        probar_tiendas()
    elif args.loop:
        while True:
            try:
                ejecutar_tiendas()
            except Exception as e:
                print(f"⚠️ Error crítico en vuelta: {e}", flush=True)
            print(f"⏳ Esperando {args.intervalo}s para la próxima vuelta...", flush=True)
            time.sleep(args.intervalo)
    else:
        ejecutar_tiendas()
