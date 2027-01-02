#!/usr/bin/env python3
"""
Scanner local unificado para correr desde PC en Argentina (IP residencial).
Cubre TODAS las tiendas que bloquean IPs de GitHub Actions / cloud pero funcionan
desde una conexión residencial argentina, reutilizando las mismas reglas, filtros,
fotos, cuotas y bloque "Listo para X:" de los scripts activos en GitHub.

IMPORTANTE:
- La verificación de URL/SKU vivo (fq=skuId) y de envío por CP (CPS_TESTIGO)
  se aplica EXCLUSIVAMENTE a Frávega. El resto de las tiendas NO hace check de CP.
- Venex, FullH4rd y Maldito Hard ya se cubren en GitHub Actions vía HardGamers,
  por eso no se duplican acá.
"""

import argparse
import hashlib
import html
import json
import os
import random
import re
import sys
import time
import urllib.parse
from collections import Counter, defaultdict
from datetime import datetime

import requests as std_requests
from bs4 import BeautifulSoup

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# Asegurar compatibilidad de variables de entorno ANTES de importar tiendas.py / bot.py
_tg_tok = os.getenv("TELEGRAM_BOT_TOKEN") or os.getenv("TELEGRAM_TOKEN") or os.getenv("BOT_TOKEN") or ""
_tg_chat = os.getenv("TELEGRAM_CHAT_ID") or os.getenv("CHAT_ID") or ""
if _tg_tok:
    os.environ.setdefault("TELEGRAM_BOT_TOKEN", _tg_tok)
    os.environ.setdefault("TELEGRAM_TOKEN", _tg_tok)
if _tg_chat:
    os.environ.setdefault("TELEGRAM_CHAT_ID", _tg_chat)
    os.environ.setdefault("CHAT_ID", _tg_chat)
# Enrutar alertas locales al grupo con Topics por rubro (salvo que TELEGRAM_USE_PRIVATE=1)
if (os.getenv("TELEGRAM_USE_PRIVATE") or "").strip() != "1":
    os.environ.setdefault("TELEGRAM_GROUP_CHAT_ID", "-1005858259183")
    os.environ.setdefault("TELEGRAM_TOPIC_ELECTRO", "2")
    os.environ.setdefault("TELEGRAM_TOPIC_HARDWARE", "3")
    os.environ.setdefault("TELEGRAM_TOPIC_DEPORTES", "4")
    os.environ.setdefault("TELEGRAM_TOPIC_VARIOS", "5")

try:
    from curl_cffi import requests as cffi_requests
except ImportError:
    cffi_requests = None

# Importar módulos canónicos del repo para 100% paridad con GitHub Actions
import tiendas as core
import tiendas_electro as te
import tiendas_html as th
import tiendas_magento as tm

# ===================== CONFIGURACIÓN GENERAL =====================
ARCHIVO_VISTOS = "vistos_local.json"
ARCHIVO_HISTORIAL = "historial_local.json"
ARCHIVO_BASE_DATOS = "base_local.jsonl"

TTL_VISTOS_SEG = 48 * 3600          # 48h cooldown (reavisa si baja >=10%)
TTL_VISTOS_FRAVEGA = 7 * 24 * 3600  # 7d para Frávega en modo --usar-historial
TTL_HISTORIAL_SEG = 60 * 24 * 3600  # 60 días historial
REAVISO_FACTOR = 0.90               # Reavisa si baja otro >=10%
PRECIO_MINIMO_ARS = 5_000

HEADERS_HTML = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "es-AR,es;q=0.9,en;q=0.8",
}

HEADERS_JSON = {
    "User-Agent": HEADERS_HTML["User-Agent"],
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "es-AR,es;q=0.9,en;q=0.8",
}

# Zonas testigo EXCLUSIVAS de Frávega (para evitar SKUs falsos o sin entrega)
CPS_TESTIGO_FRAVEGA = {
    "CABA": "1000",
    "Córdoba": "5000",
    "Rosario": "2000",
    "Mendoza": "5500",
    "Tucumán": "4000",
}

# Lavarropas automáticos (carga superior <$400k, frontal <$500k, inverter frontal <=$515k)
PRECIOS_LAVARROPAS = {
    "lavarropas_sup": {"label": "LAVARROPAS CARGA SUP < $400k", "min": 150_000, "max": 399_999},
    "lavarropas_front": {"label": "LAVARROPAS AUTOMATICO < $500k", "min": 180_000, "max": 499_999},
    "lavarropas_inv_front": {"label": "LAVARROPAS INVERTER FRONTAL <= $515k", "min": 200_000, "max": 515_000},
}

SELLERS_INTERNACIONAL_RE = re.compile(
    r"\b(glic|tiendamia|nocnoc|internacional|international|importado\s+directo)\b",
    re.IGNORECASE,
)

RENOVADO_RE = re.compile(
    r"\b(renovad[oa]|reacondicionad[oa]|refurbished|renewed|remanufacturad[oa]|caja\s+abierta|exhibicion)\b",
    re.IGNORECASE,
)

MANTENIMIENTO_RE = re.compile(
    r"(?:sitio\s+en\s+mantenimiento|estamos\s+trabajando|p[aá]gina\s+en\s+mantenimiento|"
    r"volvemos\s+pronto|temporariamente\s+fuera\s+de\s+servicio)",
    re.IGNORECASE,
)

EXCLUIR_PERFUMERIA_RE = re.compile(
    r"\b(sample|vial|muestra|mini(?:atura)?|decant|refill|repuesto|recarga|"
    r"bolsa|neceser|cartuchera|jab[oó]n\s+l[ií]quido|algod[oó]n|hisopo|pa[ñn]uelo|"
    r"esmalte|lima|algodon|desmaquillante|toallitas?|maquillaje|labial|delineador|"
    r"r[ií]mel|m[aá]scara\s+de\s+pesta[ñn]as|corrector|rubor|sombra|brocha|pincel|"
    r"kids?|ni[ñn][oa]s?|infantil|beb[eé]|baby)\b",
    re.IGNORECASE,
)

PERFUME_RE = re.compile(
    r"\b(perfume|eau\s+de\s+(?:parfum|toilette|cologne)|edp|edt|edc|parfum|"
    r"fragancia|colonia|coffret|estuche\s+fragancia|set\s+perfume|elixir)\b",
    re.IGNORECASE,
)

SKINCARE_TOP_RE = re.compile(
    r"\b(la\s+roche[\s-]?posay|vichy|eucerin|cerave|isdin|avene|avène|"
    r"bioderma|cetaphil|neutrogena|loreal|l'oreal|clinique|estee\s+lauder|"
    r"lancome|lancôme|shiseido|kiehl'?s|serum|s[eé]rum|crema\s+facial|"
    r"protector\s+solar|contorno\s+de\s+ojos|tratamiento\s+facial|dermocosm[eé]tica)\b",
    re.IGNORECASE,
)

NO_ES_LAVARROPAS_RE = re.compile(
    r"\b(lavasecarropas|lavaseca|manguera|filtro|bomba|repuesto|funda|cobertor|"
    r"base|soporte|carrito|ruedas?|juguete|jab[oó]n|suavizante|quitamanchas|"
    r"limpiador|secarropas\s+por\s+calor|centrifugo|centr[ií]fugo)\b",
    re.IGNORECASE,
)

# ===================== CATÁLOGO DE TIENDAS LOCALES =====================
TIENDAS_LOCALES = [
    {
        "id": "fravega",
        "nombre": "Frávega",
        "url": "https://www.fravega.com",
        "rubro": "electro",
        "metodo": "vtex_fravega",
        "check_cp_sku": True,  # ÚNICA tienda con verificación de SKU vivo + multi-CP
        "max_alertas": 30,
    },
    {
        "id": "megatone",
        "nombre": "Megatone",
        "url": "https://www.megatone.net",
        "rubro": "electro",
        "metodo": "megatone",
        "check_cp_sku": False,
        "max_alertas": 8,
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
        "id": "musimundo",
        "nombre": "Musimundo",
        "url": "https://www.musimundo.com",
        "rubro": "electro",
        "metodo": "musimundo",
        "check_cp_sku": False,
        "max_alertas": 8,
        "rutas": [
            "/electrohogar/heladeras-freezers-y-cavas/c/6",
            "/electrohogar/lavarropas-y-secarropas/c/5",
            "/climatizacion/aires-acondicionados/c/10",
            "/informatica/notebooks/c/98",
            "/telefonia/telefonos-celulares/c/82",
            "/audio-tv-video/televisores/c/152",
        ],
    },
    {
        "id": "hendel",
        "nombre": "Hendel",
        "url": "https://www.hendel.com",
        "rubro": "electro",
        "metodo": "magento",
        "check_cp_sku": False,
        "max_alertas": 8,
        "max_paginas": 2,
        "rutas": [
            "/ofertas.html",
            "/electrodomesticos/heladeras-freezers-y-cavas.html",
            "/electrodomesticos/lavado.html",
            "/electrodomesticos/climatizacion/aires-acondicionados.html",
            "/tecnologia/celulares-y-telefonos/celulares-liberados.html",
            "/tecnologia/informatica/notebooks.html",
            "/tecnologia/tv-y-video/smart-tv.html",
        ],
    },
    {
        "id": "hp",
        "nombre": "HP Store AR",
        "url": "https://www.hp.com/ar-es/shop",
        "rubro": "electro",
        "metodo": "magento",
        "check_cp_sku": False,
        "max_alertas": 6,
        "max_paginas": 1,
        "warmup": True,
        "sin_orden": True,
        "rutas": [
            "/notebooks.html",
            "/impresoras.html",
        ],
    },
    {
        "id": "gadnic",
        "nombre": "Gadnic",
        "url": "https://www.gadnic.com.ar",
        "rubro": "electro",
        "metodo": "bidcom",
        "check_cp_sku": False,
        "max_alertas": 6,
        "rutas": [
            "/monitores",
            "/notebooks",
            "/aires-acondicionados",
            "/lavarropas",
            "/freidoras-de-aire",
            "/cafeteras",
            "/camaras-de-seguridad",
            "/ofertas-bomba",
        ],
    },
    {
        "id": "nike",
        "nombre": "Nike AR",
        "url": "https://www.nike.com.ar",
        "rubro": "deportes",
        "metodo": "vtex_deportes",
        "check_cp_sku": False,
        "max_alertas": 8,
        "busquedas": [
            ("zapatillas", 100),
            ("botines", 50),
            ("remera", 50),
            ("buzo", 50),
            ("campera", 50),
            ("pantalon", 50),
            ("short", 50),
            ("mochila", 50),
        ],
    },
    {
        "id": "adidas",
        "nombre": "Adidas AR",
        "url": "https://www.adidas.com.ar",
        "rubro": "deportes",
        "metodo": "adidas",
        "check_cp_sku": False,
        "max_alertas": 8,
        "queries": [
            "zapatillas-outlet",
            "calzado-outlet",
            "ropa-outlet",
            "outlet",
        ],
    },
    {
        "id": "digitalsport",
        "nombre": "Digital Sport",
        "url": "https://www.digitalsport.com.ar",
        "rubro": "deportes",
        "metodo": "digitalsport",
        "check_cp_sku": False,
        "max_alertas": 8,
        "rutas": [
            "/digitalsport/prods/?category[1]=1&category[2]=25&order=discount",
            "/digitalsport/prods/?category[1]=1&order=discount",
            "/digitalsport/prods/?category[1]=2&order=discount",
        ],
    },
    {
        "id": "parfumerie",
        "nombre": "Parfumerie",
        "url": "https://www.parfumerie.com.ar",
        "rubro": "perfumeria",
        "metodo": "magento_perfumeria",
        "check_cp_sku": False,
        "max_alertas": 6,
        "max_paginas": 2,
        "rutas": [
            "/fragancias/perfumes-de-hombre.html",
            "/fragancias/perfumes-de-mujer.html",
            "/ofertas.html",
            "/tratamiento.html",
        ],
    },
    {
        "id": "xiaomi",
        "nombre": "Xiaomi Store AR",
        "url": "https://xiaomistore.com.ar",
        "rubro": "electro",
        "metodo": "woocommerce",
        "check_cp_sku": False,
        "max_alertas": 6,
        "per_page": 25,
        "max_paginas": 8,
    },
    {
        "id": "solodeportes",
        "nombre": "Solo Deportes",
        "url": "https://www.solodeportes.com.ar",
        "rubro": "deportes",
        "metodo": "magento",
        "check_cp_sku": False,
        "max_alertas": 8,
        "max_paginas": 2,
        "rutas": [
            "/calzado.html",
            "/indumentaria.html",
            "/ofertas.html",
        ],
    },
]


class BloqueoFravega(Exception):
    """Se lanza cuando Frávega devuelve 403 o 429."""


class _CffiSessionAdapter:
    """Envuelve curl_cffi Session para que sus errores sean compatibles con requests.RequestException."""

    def __init__(self, cffi_session):
        self._s = cffi_session

    def get(self, url, **kwargs):
        try:
            return self._s.get(url, **kwargs)
        except Exception as e:
            raise std_requests.RequestException(str(e)) from e

    def post(self, url, **kwargs):
        try:
            return self._s.post(url, **kwargs)
        except Exception as e:
            raise std_requests.RequestException(str(e)) from e


# ===================== UTILIDADES =====================
def pesos(valor):
    return f"${round(valor):,.0f}".replace(",", ".")


def cargar_json(ruta, default):
    if not os.path.exists(ruta):
        return default
    try:
        with open(ruta, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def guardar_json_atomico(ruta, data):
    tmp = f"{ruta}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, ruta)


def registrar_en_base_datos(registro):
    with open(ARCHIVO_BASE_DATOS, "a", encoding="utf-8") as f:
        f.write(json.dumps(registro, ensure_ascii=False) + "\n")


def _crear_sesion_cffi():
    if cffi_requests is None:
        raise RuntimeError(
            "Falta 'curl_cffi'. Instalalo con: pip install curl_cffi python-dotenv"
        )
    return cffi_requests.Session(impersonate="chrome131")


def _es_solo_talles_ninos(talles):
    nums = []
    for t in talles or []:
        m = re.match(r"^(\d{2})(?:[.,]\d)?$", str(t).strip())
        if m:
            nums.append(int(m.group(1)))
    return bool(nums) and max(nums) <= 34


def _extraer_talles_vtex(producto):
    talles = []
    for it in producto.get("items") or []:
        disponible = False
        for s in it.get("sellers") or []:
            of = s.get("commertialOffer") or {}
            if (of.get("AvailableQuantity") or 0) > 0 and (of.get("Price") or 0) > 0:
                disponible = True
                break
        if not disponible:
            continue
        talle = ""
        for k in ("Talle", "Talla", "Size", "Tamaño", "talle"):
            vals = it.get(k)
            if isinstance(vals, list) and vals:
                talle = str(vals[0]).strip()
                break
        if not talle:
            m = re.search(r"(?:talle|talla|size)\s*[:\-]?\s*([A-Z0-9.,]{1,6})\b", str(it.get("name") or ""), re.I)
            if m:
                talle = m.group(1).strip()
        if talle and talle not in talles:
            talles.append(talle)
    return talles


def _enriquecer_detalle_cffi(sesion, item):
    """Obtiene cuotas sin interés reales e imagen og:image desde la PDP usando curl_cffi."""
    link = (item or {}).get("link") or ""
    if not link.startswith("http"):
        return
    try:
        r = sesion.get(link, headers=HEADERS_HTML, timeout=10)
        if r.status_code != 200:
            return
        texto_html = r.text
        if not item.get("imagen"):
            m_og = re.search(
                r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']',
                texto_html,
                re.I,
            )
            if not m_og:
                m_og = re.search(
                    r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image["\']',
                    texto_html,
                    re.I,
                )
            if m_og and m_og.group(1).startswith("http"):
                item["imagen"] = m_og.group(1).strip()

        if not item.get("talles") and (item.get("tienda") or "").strip().lower() in ("solo deportes", "open sports", "trip store"):
            talles_ok = tm.extraer_talles_magento_html(texto_html)
            if talles_ok:
                item["talles"] = talles_ok

        if not item.get("cuotas_csi"):
            max_csi = 0
            for m in re.finditer(
                r"(\d{1,2})\s*cuotas?\s*(?:sin\s*inter[eé]s|s/int(?:er[eé]s)?|csi)",
                re.sub(r"<[^>]+>", " ", texto_html),
                re.I,
            ):
                n = int(m.group(1))
                if 3 <= n <= 24 and n > max_csi:
                    max_csi = n
            if max_csi >= 3:
                item["cuotas_csi"] = max_csi
    except Exception:
        pass


def _rubro_para_fravega_prefijo(prefijo):
    p = (prefijo or "").strip().lower()
    if p in ("mon", "nb", "consola", "imp3d", "imp", "pendrive"):
        return "hardware"
    if p in ("bici",):
        return "deportes"
    return "electro"


def _rubro_para_item_local(tienda_rubro, titulo="", etiqueta=""):
    txt = f"{etiqueta or ''} {titulo or ''}".lower()
    if re.search(r"\b(monitor|notebook|laptop|nvme|ssd|ram|ddr[45]|mother|rtx|rx\s*\d{4}|teclado|mouse|auricular\s+gamer|headset|silla\s+gamer|gabinete|fuente\s+80|watercool|pendrive|pen\s*drive|impresora|multifuncion|consola|ps5|xbox)\b", txt):
        return "hardware"
    if re.search(r"\b(zapatilla|botin|bicicleta|bici|paleta|raqueta|remera|buzo|campera|short|pantalon|ojota|sandalia|indumentaria)\b", txt):
        return "deportes"
    if re.search(r"\b(perfume|edp|edt|fragancia|funko|banpresto|mcfarlane|blokees|minico|iron\s+studios|reloj|smartwatch|neumatico|cubierta|casco)\b", txt):
        return "varios"
    return (tienda_rubro or "electro").strip().lower()


def _topic_para_rubro_local(rubro):
    """Devuelve topic_id por rubro cuando TELEGRAM_GROUP_CHAT_ID está configurado."""
    if not (os.getenv("TELEGRAM_GROUP_CHAT_ID") or "").strip():
        return None
    r = (rubro or "").strip().lower()
    if r == "electro":
        return (os.getenv("TELEGRAM_TOPIC_ELECTRO") or "2").strip()
    if r in ("hardware", "juegos"):
        return (os.getenv("TELEGRAM_TOPIC_HARDWARE") or "3").strip()
    if r in ("deportes", "outdoor", "indumentaria"):
        return (os.getenv("TELEGRAM_TOPIC_DEPORTES") or "4").strip()
    if r in ("perfumeria", "varios", "coleccionables"):
        return (os.getenv("TELEGRAM_TOPIC_VARIOS") or "5").strip()
    return None


def enviar_alerta_local(mensaje, foto=None, dry_run=False, rubro=None):
    if dry_run:
        resumen = re.sub(r"<[^>]+>", "", mensaje).replace("\n", " | ")[:210]
        print(f"   🧪 [DRY-RUN] {resumen}", flush=True)
        return True
    token = os.getenv("TELEGRAM_BOT_TOKEN") or os.getenv("TELEGRAM_TOKEN") or os.getenv("BOT_TOKEN")
    chat_id = (
        os.getenv("TELEGRAM_GROUP_CHAT_ID")
        or os.getenv("TELEGRAM_CHAT_ID")
        or os.getenv("CHAT_ID")
    )
    if not (token and chat_id):
        raise RuntimeError(
            "Faltan TELEGRAM_BOT_TOKEN o TELEGRAM_CHAT_ID / TELEGRAM_GROUP_CHAT_ID en el entorno / archivo .env"
        )
    topic_override = _topic_para_rubro_local(rubro) if rubro else None
    prev_topic = os.environ.get("TELEGRAM_TOPIC_ID")
    try:
        if topic_override:
            os.environ["TELEGRAM_TOPIC_ID"] = topic_override
        return bool(core.enviar_telegram_seguro(mensaje, foto=foto))
    finally:
        if topic_override:
            if prev_topic is None:
                os.environ.pop("TELEGRAM_TOPIC_ID", None)
            else:
                os.environ["TELEGRAM_TOPIC_ID"] = prev_topic


def _construir_mensaje_std(item, etiqueta, previo_ult=None, emoji="🛍️"):
    linea_lista = (
        f"💸 Lista: <s>{pesos(item['precio_lista'])}</s> (-{item['descuento']}%)\n"
        if item.get("precio_lista", 0) > item["precio"]
        else ""
    )
    cuotas = int(item.get("cuotas_csi") or 0)
    linea_cuotas = (
        f"💳 Hasta {cuotas} cuotas s/interés\n" if cuotas >= 3 else ""
    )
    talles = item.get("talles") or []
    linea_talles = f"👟 Talles: {', '.join(talles[:12])}\n" if talles else ""
    linea_hist = (
        f"📉 Bajó desde {pesos(previo_ult)}\n"
        if previo_ult and previo_ult > item["precio"]
        else ""
    )
    return (
        f"{emoji} <b>Oferta en {html.escape(item['tienda'])}</b>\n"
        f"📂 {html.escape(etiqueta)}\n\n"
        f"📦 <b>{html.escape(item['titulo'])}</b>\n"
        f"{linea_lista}"
        f"💰 <b>Precio: {pesos(item['precio'])}</b>\n"
        f"{linea_cuotas}"
        f"{linea_talles}"
        f"{linea_hist}\n"
        f"🔗 <a href='{html.escape(item['link'], quote=True)}'>Ver en {html.escape(item['tienda'])}</a>"
    )


def _clave_dedup(titulo):
    return te.clave_modelo_dedup(titulo)


# ===================== EVALUADORES EXTRA =====================
def clasificar_lavarropas(p):
    """Clasificador estricto de lavarropas automáticos >=5kg (carga superior <$400k, frontal <$500k)."""
    nombre = te.normalizar(p.get("productName", ""))
    if "lavarropas" not in nombre:
        return None, "no_coincide"
    if NO_ES_LAVARROPAS_RE.search(nombre) or re.search(
        r"\b(semiautomatico|semi[\s\-]+automatico|carga\s+manual|manual|clasico|familia|"
        r"lrdr\w*|ltdr\w*|codini|wanke|steelhome|columbia\s+lsc|tacho|paleta|infantil)\b",
        nombre,
    ):
        return None, "no_automatico_o_repuesto"
    m_kg = re.search(r"\b(\d{1,2}(?:[.,]\d)?)\s*kg\b", nombre)
    if m_kg and float(m_kg.group(1).replace(",", ".")) < 5.0:
        return None, "lavarropas_mini_menor_5kg"
    n_sin_des = re.sub(r"desagote\s+auto(?:matico)?", " ", nombre)
    es_auto = bool(
        re.search(r"\b(automatico|inverter|carga\s+frontal|fuzzy|next|concept)\b", n_sin_des)
        and "concept 5.05" not in n_sin_des
    )
    if not es_auto:
        return None, "sin_indicio_automatico"
    if re.search(r"\b(carga\s+superior|c/superior|c\.\s*superior|sup\.|superior|wmcvsl\w*|top\s+load)\b", nombre):
        return "lavarropas_sup", "Lavarropas auto carga superior <$400k"
    if "inverter" in n_sin_des:
        return "lavarropas_inv_front", "Lavarropas inverter frontal <=$515k"
    return "lavarropas_front", "Lavarropas auto frontal <$500k"


def evaluar_perfumeria(item, previo_ult=None):
    """Regla estricta de perfumería: perfumes > 50% OFF; skincare top >= 55% OFF."""
    titulo = item["titulo"]
    precio = item["precio"]
    desc = item.get("descuento", 0)
    url = item.get("link", "")
    cat = item.get("categoria", "")

    if EXCLUIR_PERFUMERIA_RE.search(f"{titulo} {url} {cat}"):
        return False, "", 0
    if precio < 15_000:
        return False, "", 0

    caida_hist = round(((previo_ult - precio) / previo_ult) * 100) if (previo_ult and previo_ult > precio) else 0

    if PERFUME_RE.search(titulo):
        # Estricto: > 50% OFF (no acepta 40%-50% solo por precio de lista)
        if desc > 50:
            return True, f"PERFUME -{desc}%", desc + 15
        if caida_hist >= 25 and desc >= 50:
            return True, f"PERFUME -{desc}% (baja -{caida_hist}% hist)", desc + caida_hist
        return False, "", 0

    if SKINCARE_TOP_RE.search(titulo):
        if desc >= 55:
            return True, f"SKINCARE -{desc}%", desc + 5
        if caida_hist >= 30 and desc >= 50:
            return True, f"SKINCARE -{desc}% (baja -{caida_hist}% hist)", desc + caida_hist
        return False, "", 0

    if desc >= 65 or (caida_hist >= 35 and desc >= 50):
        return True, f"PERFUMERÍA -{max(desc, caida_hist)}%", max(desc, caida_hist)
    return False, "", 0


# ===================== 1. FRÁVEGA (EXCLUSIVA SKU VIVO + MULTI-CP) =====================
def _fravega_extraer_id_url(url_producto):
    s = str(url_producto or "")
    m = re.search(r"/p/[^?]*?-(\d+)/?(?:\?.*)?$", s) or re.search(r"-(\d+)/p/?(?:\?.*)?$", s)
    return m.group(1) if m else None


def _fravega_verificar_sku_vivo(sesion, sku_o_url, sku=None):
    """Frávega Next.js enruta /p/<slug>-<URL_ID>/ estrictamente por skuId=<URL_ID>.
    Si fq=skuId:<URL_ID> devuelve 0, el navegador muestra 'La página no existe' aunque
    productId o el ?skuId= de la oferta sigan en VTEX."""
    id_val = _fravega_extraer_id_url(sku_o_url) if "http" in str(sku_o_url) else str(sku_o_url or "").strip()
    if not id_val and sku:
        id_val = str(sku).strip()
    if not id_val:
        return False
    url = "https://www.fravega.com/api/catalog_system/pub/products/search"
    time.sleep(random.uniform(0.4, 0.8))
    try:
        r = sesion.get(url, params={"fq": f"skuId:{id_val}"}, headers=HEADERS_JSON, timeout=15)
    except Exception:
        return False
    if r.status_code in (403, 429):
        raise BloqueoFravega(f"HTTP {r.status_code} verificando skuId:{id_val}")
    if r.status_code not in (200, 206):
        return False
    try:
        data = r.json()
    except ValueError:
        return False
    return isinstance(data, list) and len(data) > 0


def _fravega_verificar_zonas_envio(sesion, sku, seller_id):
    if not sku or not seller_id:
        return list(CPS_TESTIGO_FRAVEGA.keys())
    url = "https://www.fravega.com/api/checkout/pub/orderForms/simulation"
    zonas_ok = []
    for zona, cp in CPS_TESTIGO_FRAVEGA.items():
        payload = {
            "items": [{"id": str(sku), "quantity": 1, "seller": str(seller_id)}],
            "postalCode": cp,
            "country": "ARG",
        }
        time.sleep(random.uniform(0.15, 0.3))
        try:
            r = sesion.post(url, json=payload, headers=HEADERS_JSON, timeout=15)
        except Exception:
            continue
        if r.status_code in (403, 429):
            raise BloqueoFravega(f"HTTP {r.status_code} simulando envío CP {cp}")
        if r.status_code != 200:
            continue
        try:
            data = r.json()
        except ValueError:
            continue
        items = data.get("items") or []
        if not items or items[0].get("availability") != "available":
            continue
        logistics = data.get("logisticsInfo") or []
        if logistics and (logistics[0].get("slas") or []):
            zonas_ok.append(zona)
    return zonas_ok


def _vtex_buscar_cffi(sesion, base_url, busquedas, pausa_min=2.0, pausa_max=4.0, extra_params=None, cortar_bloqueo=False):
    url = f"{base_url.rstrip('/')}/api/catalog_system/pub/products/search"
    productos = []
    vistos_ids = set()
    errores = []
    for termino, tope in busquedas:
        for desde in range(0, tope, 50):
            time.sleep(random.uniform(pausa_min, pausa_max))
            termino_enc = urllib.parse.quote(str(termino), safe="")
            req_url = f"{url}?ft={termino_enc}&_from={desde}&_to={desde + 49}"
            if extra_params:
                for k_ep, v_ep in extra_params.items():
                    req_url += f"&{urllib.parse.quote(str(k_ep), safe='')}={urllib.parse.quote(str(v_ep), safe='')}"
            try:
                r = sesion.get(req_url, headers=HEADERS_JSON, timeout=15)
                if r.status_code in (500, 502, 503, 504):
                    time.sleep(random.uniform(1.5, 2.5))
                    r = sesion.get(req_url, headers=HEADERS_JSON, timeout=15)
            except Exception as e:
                errores.append(f"{termino}:{type(e).__name__}")
                break
            if r.status_code in (403, 429):
                if cortar_bloqueo:
                    raise BloqueoFravega(f"HTTP {r.status_code} en '{termino}' (offset {desde})")
                errores.append(f"{termino}:HTTP {r.status_code}")
                return productos, errores
            if r.status_code not in (200, 206):
                errores.append(f"{termino}:HTTP {r.status_code}")
                break
            try:
                data = r.json()
            except ValueError:
                errores.append(f"{termino}:JSON_ERR")
                break
            if not isinstance(data, list):
                break
            for p in data:
                pid = p.get("productId") or p.get("link")
                if pid and pid not in vistos_ids:
                    vistos_ids.add(pid)
                    productos.append(p)
            if len(data) < 50:
                break
    return productos, errores


def _categorias_fravega():
    return [
        ("FRIO", "🧊", (("heladera", 350), ("freezer", 150), ("frigobar", 100), ("cava", 100)), te.clasificar_frio, te.PRECIOS_FRIO, "frio", False),
        ("LAVARROPAS", "🧺", (("lavarropas", 200),), clasificar_lavarropas, PRECIOS_LAVARROPAS, "lavarropas", False),
        ("LAVASECARROPAS", "🧺", (("lavasecarropas", 120), ("lavaseca", 100)), te.clasificar_lavaseca, te.PRECIOS_LAVASECA, "lavaseca", False),
        ("TV (QLED / MINI LED / LED 4K)", "📺", (("televisor", 200), ("qled", 100), ("smart", 150)), te.clasificar_tv, te.PRECIOS_TV, "tv", False),
        ("NOTEBOOKS", "💻", (("notebook", 200),), te.clasificar_notebook, te.PRECIOS_NOTEBOOKS, "nb", True),
        ("PEQUEÑOS ELECTRO (AIR FRYER / MW)", "🍳", (("airfryer", 120), ("freidora", 120), ("microondas", 150)), te.clasificar_pequenos, te.PRECIOS_PEQUENOS, "peq", True),
        ("CELULARES / TABLETS", "📱", (("celular", 200), ("smartphone", 150), ("tecno", 100), ("motorola edge", 100), ("tablet", 150)), te.clasificar_moviles, te.PRECIOS_MOVILES, "mov", True),
        ("AIRES INVERTER (FRIGORÍAS)", "❄️", (("aire acondicionado inverter", 200), ("split inverter", 150)), te.clasificar_aires, te.PRECIOS_AIRES, "aire", False),
        ("CLIMA CHICO (CALOVENTOR 2000W)", "🔥", (("caloventor", 120),), te.clasificar_clima_chico, te.PRECIOS_CLIMA_CHICO, "clima", False),
        ("IMPRESORAS 3D", "🖨️", (("impresora 3d", 100), ("creality", 100)), te.clasificar_impresoras_3d, te.PRECIOS_IMPRESORAS_3D, "imp3d", False),
        ("CONSOLAS (PS5 / XBOX SERIES)", "🎮", (("ps5", 100), ("playstation 5", 100), ("xbox series", 100)), te.clasificar_consolas, te.PRECIOS_CONSOLAS, "consola", False),
        ("MONITORES (>310Hz / 240-309Hz / 4K / QHD / 24\" / <=22\")", "🖥️", (("monitor", 250),), te.clasificar_monitores, te.PRECIOS_MONITORES, "mon", False),
        ("BICICLETAS (R29 / CARBONO)", "🚲", (("bicicleta rodado 29", 150), ("bicicleta carbono", 100), ("mountain bike", 100)), te.clasificar_bicis, te.PRECIOS_BICIS, "bici", False),
        ("SOMMIER + COLCHÓN (AMBOS)", "🛏️", (("sommier y colchon", 150), ("sommier colchon", 150), ("conjunto sommier", 150)), te.clasificar_sommier, te.PRECIOS_SOMMIER, "sommier", False),
        ("COLCHONES SOLOS", "🛏️", (("colchon", 200), ("colchon 2 plazas", 100), ("colchon queen", 100), ("colchon king", 100)), te.clasificar_colchon, te.PRECIOS_COLCHON, "colchon", False),
        ("LAVAVAJILLAS / TERMOTANQUE", "🍽️", (("lavavajillas", 150), ("termotanque electrico", 100)), te.clasificar_lavavajillas_termo, te.PRECIOS_LAVAVAJILLAS_TERMO, "lvv", False),
        ("HOGAR / SEGURIDAD / MOVILIDAD", "🏠", (("hidrolavadora inalambrica", 100), ("monopatin electrico", 100), ("camara wifi", 100), ("termo stanley", 100), ("termo acero", 100), ("silla oficina ergonomica", 100)), te.clasificar_hogar_seg_mov, te.PRECIOS_HOGAR_SEG_MOV, "hsm", False),
        ("PENDRIVES USB (64/128/256GB)", "💾", (("pendrive 64gb", 100), ("pendrive 128gb", 100), ("pendrive 256gb", 100)), te.clasificar_pendrive, te.PRECIOS_PENDRIVES, "pendrive", False),
    ]


def _escanear_fravega(sesion, tienda, vistos, historial, dry_run=False, usar_historial=False):
    alertas = 0
    ahora = time.time()
    print(f"\n🏠 === FRÁVEGA LOCAL (SKU vivo=ON | Multi-CP=ON: {', '.join(CPS_TESTIGO_FRAVEGA.keys())}) ===", flush=True)
    try:
        for titulo, emoji, busquedas, clasificador, reglas, prefijo, flexible in _categorias_fravega():
            print(f"\n{emoji} Frávega · {titulo}", flush=True)
            productos, errs = _vtex_buscar_cffi(
                sesion, tienda["url"], busquedas,
                pausa_min=2.5, pausa_max=5.0, cortar_bloqueo=True,
            )
            candidatos = []
            motivos = Counter()
            for p in productos:
                nombre_raw = p.get("productName", "")
                if "internacional" in te.normalizar(nombre_raw) or te.solo_envio_internacional(p):
                    motivos["compra_internacional"] += 1
                    continue
                if prefijo == "mov" and RENOVADO_RE.search(nombre_raw):
                    motivos["renovado_refurbished"] += 1
                    continue
                cat, detalle = clasificador(p)
                if not cat:
                    motivos[detalle] += 1
                    continue
                regla = reglas[cat]
                o = te.mejor_oferta(p)
                if not o:
                    motivos["sin_stock"] += 1
                    continue
                if SELLERS_INTERNACIONAL_RE.search(str(o.get("vende") or "")):
                    motivos["seller_internacional"] += 1
                    continue
                desc_lista = round((1 - o["precio"] / o["lista"]) * 100) if o["lista"] > o["precio"] else 0
                tope_max = regla["max"] * 1.10 if (flexible and desc_lista >= 45) else regla["max"]
                if not (regla["min"] <= o["precio"] <= tope_max):
                    motivos["fuera_precio"] += 1
                    continue
                clave_hist = f"FRAV::{prefijo}::{p.get('link')}"
                if usar_historial:
                    prev = vistos.get(clave_hist)
                    if isinstance(prev, dict) and prev.get("exp", 0) > ahora and o["precio"] > prev.get("precio", 0) * 0.97:
                        motivos["ya_avisada"] += 1
                        continue
                candidatos.append((p, cat, detalle, regla, o, clave_hist))

            candidatos.sort(
                key=lambda x: (
                    x[4]["precio"],
                    -(round((1 - x[4]["precio"] / x[4]["lista"]) * 100) if x[4]["lista"] > x[4]["precio"] else 0),
                )
            )
            modelos_env = set()
            env_cat = 0
            for p, cat, detalle, regla, o, clave_hist in candidatos:
                nombre_p = p.get("productName", "")
                mod_key = _clave_dedup(nombre_p)
                if mod_key in modelos_env:
                    continue
                link = p.get("link", "")
                if link and o.get("sku") and "skuId=" not in link:
                    link = f"{link}?skuId={o['sku']}"

                if not _fravega_verificar_sku_vivo(sesion, link, o.get("sku")):
                    motivos["pag_rota"] += 1
                    print(f"   🗑️ [PAG_ROTA] {nombre_p[:55]} | {pesos(o['precio'])}", flush=True)
                    continue

                zonas_ok = _fravega_verificar_zonas_envio(sesion, o["sku"], o["seller"])
                if not zonas_ok:
                    motivos["sin_envio"] += 1
                    print(f"   🚫 [SIN_ENVIO] {nombre_p[:55]} | {pesos(o['precio'])}", flush=True)
                    continue

                zonas_bd = "Nacional" if len(zonas_ok) == len(CPS_TESTIGO_FRAVEGA) else ", ".join(zonas_ok)
                texto_zonas = (
                    "\n📍 Envío: Nacional (CABA, CBA, ROS, MZA, TUC)"
                    if zonas_bd == "Nacional"
                    else f"\n📍 Envío disponible en: {zonas_bd}"
                )
                desc = round((1 - o["precio"] / o["lista"]) * 100) if o["lista"] > o["precio"] else 0
                extra = f" (lista {pesos(o['lista'])}, -{desc}%)" if desc else ""
                vende = f"\n🏪 Vende: {html.escape(o['vende'])}" if str(o["seller"]) != "1" else ""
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
                motivo_cumple = f"{detalle} · tope {pesos(regla['max'])}"
                mensaje = (
                    f"{emoji} <b>{html.escape(regla['label'])} (Frávega)</b>\n"
                    f"{html.escape(nombre_p)}\n"
                    f"✅ <i>Cumple: {html.escape(motivo_cumple)}</i>\n"
                    f"💰 <b>{pesos(o['precio'])}</b>{extra}"
                    f"{linea_1pago}"
                    f"{linea_cuotas}"
                    f"{vende}{texto_zonas}\n"
                    f"🔗 {html.escape(link)}"
                )
                foto = te.extraer_imagen_vtex(p)
                if enviar_alerta_local(mensaje, foto=foto, dry_run=dry_run, rubro=_rubro_para_fravega_prefijo(prefijo)):
                    modelos_env.add(mod_key)
                    env_cat += 1
                    alertas += 1
                    print(f"   {emoji} ENVIADA [{regla['label']}]: {nombre_p[:50]} | {pesos(o['precio'])} | {zonas_bd}", flush=True)
                    if not dry_run:
                        registrar_en_base_datos({
                            "fecha": datetime.now().isoformat(timespec="seconds"),
                            "tienda": "Frávega",
                            "categoria": titulo,
                            "subcategoria": regla["label"],
                            "nombre": nombre_p,
                            "sku": o["sku"],
                            "seller": o["vende"],
                            "precio": o["precio"],
                            "lista": o["lista"],
                            "descuento_pct": desc,
                            "zonas_envio": zonas_ok,
                            "link": link,
                        })
                        if usar_historial:
                            vistos[clave_hist] = {"exp": time.time() + TTL_VISTOS_FRAVEGA, "precio": o["precio"]}
            print(
                f"   · Frávega {titulo}: {len(productos)} prods | env {env_cat} | "
                f"pág_rota {motivos['pag_rota']} | sin_envío {motivos['sin_envio']} | ya {motivos['ya_avisada']}"
                + (f" | err {','.join(errs)}" if errs else ""),
                flush=True,
            )
    except BloqueoFravega as e:
        print(f"   🛑 BLOQUEO en Frávega: {e} — corto Frávega y sigo con el resto.", flush=True)
    return alertas


# ===================== 2. MUSIMUNDO (CON AUTO-DETECCIÓN DE MANTENIMIENTO) =====================
def _es_sitio_en_mantenimiento(texto_html):
    if not texto_html:
        return False
    # Chequear título o cuerpo visible corto
    m_title = re.search(r"<title[^>]*>(.*?)</title>", texto_html, re.I | re.S)
    title_txt = m_title.group(1) if m_title else ""
    if MANTENIMIENTO_RE.search(title_txt):
        return True
    soup_txt = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", texto_html[:8000]))
    if len(texto_html) < 25_000 and MANTENIMIENTO_RE.search(soup_txt):
        return True
    return False


def _parsear_musimundo_html(html_text, base, ruta=""):
    soup = BeautifulSoup(html_text, "html.parser")
    encontrados = []
    vistos_links = set()

    # 1) JSON-LD ItemList / Product si existe
    for script in soup.select('script[type="application/ld+json"]'):
        try:
            data = json.loads(script.string or "{}")
        except Exception:
            continue
        blobs = data if isinstance(data, list) else [data]
        for b in blobs:
            if not isinstance(b, dict):
                continue
            elems = b.get("itemListElement") or ([b] if b.get("@type") == "Product" else [])
            for el in elems:
                item = el.get("item", el) if isinstance(el, dict) else {}
                if not isinstance(item, dict) or item.get("@type") != "Product":
                    continue
                titulo = html.unescape(str(item.get("name") or "").strip())
                link = str(item.get("url") or "").strip()
                if not (titulo and link):
                    continue
                link = urllib.parse.urljoin(base + "/", link)
                if link in vistos_links:
                    continue
                offers = item.get("offers") or {}
                if isinstance(offers, list):
                    offers = offers[0] if offers else {}
                precio = th.parsear_precio_ar(offers.get("price"))
                if precio < PRECIO_MINIMO_ARS:
                    continue
                img = item.get("image")
                if isinstance(img, list):
                    img = img[0] if img else None
                imagen = img if isinstance(img, str) and img.startswith("http") else None
                vistos_links.add(link)
                encontrados.append({
                    "uid": f"LOC_MUSIMUNDO_{hashlib.md5(link.encode()).hexdigest()[:12]}",
                    "tienda": "Musimundo",
                    "titulo": titulo,
                    "precio": precio,
                    "precio_lista": precio,
                    "descuento": 0,
                    "link": link,
                    "imagen": imagen,
                    "categoria": ruta,
                })

    # 2) Fallback cards HTML (Hybris/SAP Commerce típico de Musimundo)
    if not encontrados:
        for card in soup.select("div.mus-pro-thumb, li.product-item, div.product-item, article.product"):
            a = card.select_one("a.mus-pro-name, a.name, a[href*='/p/']")
            if not a:
                continue
            titulo = html.unescape(a.get_text(" ", strip=True))
            href = (a.get("href") or "").strip()
            if not (titulo and href):
                continue
            link = urllib.parse.urljoin(base + "/", href)
            if link in vistos_links:
                continue
            p_el = card.select_one(".mus-pro-price-number, .price .sales, .price-current, .price")
            precio = th.parsear_precio_ar(p_el.get_text()) if p_el else 0
            if precio < PRECIO_MINIMO_ARS:
                continue
            pl_el = card.select_one(".mus-pro-price-list, .old-price, del")
            pl = th.parsear_precio_ar(pl_el.get_text()) if pl_el else precio
            precio_lista = max(precio, pl)
            desc = round(((precio_lista - precio) / precio_lista) * 100) if precio_lista > precio else 0
            img_el = card.select_one("img")
            imagen = None
            if img_el:
                raw_img = (img_el.get("data-src") or img_el.get("src") or "").strip()
                if raw_img and not raw_img.startswith("data:"):
                    imagen = urllib.parse.urljoin(base + "/", raw_img)
            vistos_links.add(link)
            encontrados.append({
                "uid": f"LOC_MUSIMUNDO_{hashlib.md5(link.encode()).hexdigest()[:12]}",
                "tienda": "Musimundo",
                "titulo": titulo,
                "precio": precio,
                "precio_lista": precio_lista,
                "descuento": desc,
                "link": link,
                "imagen": imagen,
                "categoria": ruta,
            })

    return encontrados


def _scrapear_musimundo(sesion, tienda):
    base = tienda["url"].rstrip("/")
    try:
        r_home = sesion.get(base, headers=HEADERS_HTML, timeout=14)
        if _es_sitio_en_mantenimiento(r_home.text):
            print("   🛠️ Musimundo sigue en mantenimiento — omitida limpiamente.", flush=True)
            return [], True
        if r_home.status_code in (403, 429):
            print(f"   ⚠️ Musimundo HTTP {r_home.status_code} en home — corto tienda.", flush=True)
            return [], True
    except Exception as e:
        print(f"   ⚠️ Musimundo sin conexión ({e}) — omitida.", flush=True)
        return [], True

    productos = []
    vistos_links = set()
    for ruta in tienda["rutas"]:
        time.sleep(random.uniform(1.0, 2.0))
        try:
            r = sesion.get(f"{base}{ruta}", headers=HEADERS_HTML, timeout=14)
            if _es_sitio_en_mantenimiento(r.text):
                print("   🛠️ Musimundo en mantenimiento — corto tienda.", flush=True)
                return productos, True
            if r.status_code != 200:
                continue
        except Exception:
            continue
        for it in _parsear_musimundo_html(r.text, base, ruta):
            if it["link"] not in vistos_links:
                vistos_links.add(it["link"])
                productos.append(it)
    return productos, False


# ===================== 3. NIKE AR (VTEX DEPORTES, SIN CP) =====================
def _calentar_cookies(sesion, base_url):
    """Hace un GET liviano a la home con headers de navegador para obtener cookies de sesión antes de la API."""
    hdrs = {
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "es-AR,es;q=0.9,en;q=0.8",
        "Sec-Fetch-Dest": "document",
        "Sec-Fetch-Mode": "navigate",
        "Sec-Fetch-Site": "none",
        "Upgrade-Insecure-Requests": "1",
    }
    try:
        sesion.get(base_url.rstrip("/") + "/", headers=hdrs, timeout=14)
        time.sleep(random.uniform(0.8, 1.5))
    except Exception:
        pass


def _nike_fallback_intelligent_search(sesion, base_url):
    """Fallback a VTEX Intelligent Search si el endpoint legacy responde 403."""
    hdrs = {
        **HEADERS_JSON,
        "Referer": base_url.rstrip("/") + "/",
    }
    url = (
        f"{base_url.rstrip('/')}/api/io/_v/api/intelligent-search/"
        "product_search/trade-policy/1?query=zapatillas&count=40&sort=price:asc"
    )
    try:
        r = sesion.get(url, headers=hdrs, timeout=15)
        if r.status_code not in (200, 206):
            print(f"   ⚠️ Nike AR IS fallback HTTP {r.status_code}", flush=True)
            return []
        data = r.json()
        return data.get("products") if isinstance(data, dict) else []
    except Exception as e:
        print(f"   ⚠️ Nike AR IS fallback err: {type(e).__name__}", flush=True)
        return []


def _scrapear_nike_playwright(tienda):
    """Fallback usando Chrome real vía Playwright si Nike AR devuelve 403 por TLS/WAF."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("   💡 Para destrabar Nike AR en local: pip install playwright", flush=True)
        return []
    base = tienda["url"].rstrip("/")
    items = []
    vistos = set()
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(channel="chrome", headless=True)
            ctx = browser.new_context(locale="es-AR", viewport={"width": 1366, "height": 900})
            page = ctx.new_page()
            for ruta in ("/zapatillas?order=OrderByBestDiscountDESC", "/sale?order=OrderByBestDiscountDESC"):
                try:
                    page.goto(f"{base}{ruta}", wait_until="domcontentloaded", timeout=25000)
                    page.wait_for_timeout(3500)
                    cards = page.evaluate("""() => {
                        const out = [];
                        document.querySelectorAll('a[href*="/p"]').forEach(a => {
                            const href = a.href || '';
                            if (!href.includes('/p')) return;
                            const txt = (a.innerText || '').trim();
                            if (!txt || txt.length < 6) return;
                            const img = a.querySelector('img');
                            out.push({href, txt, img: img ? (img.currentSrc || img.src || '') : ''});
                        });
                        return out;
                    }""")
                    for c in cards or []:
                        link = (c.get("href") or "").split("#")[0]
                        if not link or link in vistos:
                            continue
                        precios = re.findall(r"\$\s*([\d\.]+(?:,\d{1,2})?)", c.get("txt") or "")
                        vals = [th.parsear_precio_ar(pv) for pv in precios]
                        vals = [v for v in vals if v >= PRECIO_MINIMO_ARS]
                        if not vals:
                            continue
                        precio = min(vals)
                        lista = max(vals)
                        desc = round(((lista - precio) / lista) * 100) if lista > precio else 0
                        lineas = [ln.strip() for ln in (c.get("txt") or "").splitlines() if ln.strip() and "$" not in ln and "%" not in ln]
                        titulo = lineas[0] if lineas else ""
                        if not titulo:
                            continue
                        vistos.add(link)
                        items.append({
                            "uid": f"LOC_NIKE_{hashlib.md5(link.encode()).hexdigest()[:12]}",
                            "tienda": tienda["nombre"],
                            "titulo": f"Nike {titulo}" if "nike" not in titulo.lower() else titulo,
                            "precio": precio,
                            "precio_lista": lista,
                            "descuento": desc,
                            "link": link,
                            "imagen": c.get("img") if str(c.get("img") or "").startswith("http") else None,
                            "categoria": ruta,
                            "cuotas_csi": 0,
                            "talles": [],
                        })
                except Exception:
                    continue
            browser.close()
    except Exception as e:
        print(f"   ⚠️ Nike AR Playwright err: {type(e).__name__}", flush=True)
    return items


def _scrapear_adidas_playwright(tienda):
    """Fallback usando Chrome real vía Playwright si Adidas AR devuelve 403 por TLS/WAF."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("   💡 Para destrabar Adidas AR en local: pip install playwright", flush=True)
        return []
    base = tienda["url"].rstrip("/")
    items = []
    vistos = set()
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(channel="chrome", headless=True)
            ctx = browser.new_context(locale="es-AR", viewport={"width": 1366, "height": 900})
            page = ctx.new_page()
            for q in ("zapatillas-outlet", "outlet"):
                try:
                    page.goto(f"{base}/{q}", wait_until="domcontentloaded", timeout=25000)
                    page.wait_for_timeout(4000)
                    cards = page.evaluate("""() => {
                        const out = [];
                        document.querySelectorAll("[data-auto-id='glass-product-card'], article").forEach(card => {
                            const a = card.querySelector("a[href*='.html']");
                            if (!a) return;
                            const nameEl = card.querySelector("[data-auto-id='product-card-title'], p, h3");
                            const saleEl = card.querySelector(".gl-price-item--sale, [data-auto-id='product-card-price-sale']");
                            const stdEl = card.querySelector(".gl-price-item--crossed, [data-auto-id='product-card-price']");
                            const img = card.querySelector("img");
                            out.push({
                                href: a.href || '',
                                title: nameEl ? nameEl.innerText.trim() : '',
                                sale: saleEl ? saleEl.innerText.trim() : '',
                                std: stdEl ? stdEl.innerText.trim() : '',
                                txt: (card.innerText || '').trim(),
                                img: img ? (img.currentSrc || img.src || '') : ''
                            });
                        });
                        return out;
                    }""")
                    for c in cards or []:
                        link = (c.get("href") or "").split("#")[0]
                        if not link or link in vistos or not c.get("title"):
                            continue
                        p_sale = th.parsear_precio_ar(c.get("sale"))
                        p_std = th.parsear_precio_ar(c.get("std"))
                        if not (p_sale or p_std):
                            precios = re.findall(r"\$\s*([\d\.]+(?:,\d{1,2})?)", c.get("txt") or "")
                            vals = [th.parsear_precio_ar(pv) for pv in precios]
                            vals = [v for v in vals if v >= PRECIO_MINIMO_ARS]
                            if not vals:
                                continue
                            p_sale, p_std = min(vals), max(vals)
                        precio = p_sale if p_sale > 0 else p_std
                        lista = max(precio, p_std)
                        if precio < PRECIO_MINIMO_ARS:
                            continue
                        desc = round(((lista - precio) / lista) * 100) if lista > precio else 0
                        tit = c["title"].strip()
                        vistos.add(link)
                        items.append({
                            "uid": f"LOC_ADIDAS_{hashlib.md5(link.encode()).hexdigest()[:12]}",
                            "tienda": "Adidas AR",
                            "titulo": f"Adidas {tit}" if "adidas" not in tit.lower() else tit,
                            "precio": precio,
                            "precio_lista": lista,
                            "descuento": desc,
                            "link": link,
                            "imagen": c.get("img") if str(c.get("img") or "").startswith("http") else None,
                            "categoria": q,
                            "cuotas_csi": 0,
                            "talles": [],
                        })
                except Exception:
                    continue
            browser.close()
    except Exception as e:
        print(f"   ⚠️ Adidas AR Playwright err: {type(e).__name__}", flush=True)
    return items


def _scrapear_nike_vtex(sesion, tienda):
    _calentar_cookies(sesion, tienda["url"])
    raw_prods, errs = _vtex_buscar_cffi(
        sesion,
        tienda["url"],
        tienda["busquedas"],
        pausa_min=1.2,
        pausa_max=2.5,
        extra_params={"O": "OrderByBestDiscountDESC"},
        cortar_bloqueo=False,
    )
    if errs and not raw_prods and any("403" in str(e) for e in errs):
        print("   🔄 Nike AR legacy 403 — probando VTEX Intelligent Search...", flush=True)
        raw_prods = _nike_fallback_intelligent_search(sesion, tienda["url"])
        if not raw_prods:
            print("   🌐 Nike AR IS 403 — probando Chrome real (Playwright)...", flush=True)
            return _scrapear_nike_playwright(tienda)
    elif errs:
        print(f"   ⚠️ Nike AR avisos: {', '.join(errs[:4])}", flush=True)
    items = []
    for p in raw_prods:
        o = te.mejor_oferta(p)
        if not o:
            continue
        talles = _extraer_talles_vtex(p)
        if _es_solo_talles_ninos(talles):
            continue
        precio = int(round(o["precio"]))
        lista = int(round(max(o["lista"], o["precio"])))
        desc = round(((lista - precio) / lista) * 100) if lista > precio else 0
        link = p.get("link") or ""
        if link and o.get("sku") and "skuId=" not in link:
            link = f"{link}?skuId={o['sku']}"
        uid = f"LOC_NIKE_{p.get('productId') or hashlib.md5(link.encode()).hexdigest()[:12]}"
        cats = " ".join(str(c) for c in (p.get("categories") or []))
        items.append({
            "uid": uid,
            "tienda": tienda["nombre"],
            "titulo": str(p.get("productName") or "").strip(),
            "precio": precio,
            "precio_lista": lista,
            "descuento": desc,
            "link": link,
            "imagen": te.extraer_imagen_vtex(p),
            "categoria": cats,
            "cuotas_csi": o.get("cuotas_csi", 0),
            "talles": talles,
        })
    return items


# ===================== 4. ADIDAS AR (PLP API + FALLBACK HTML, SIN CP) =====================
def _parsear_adidas_json(data, base, query=""):
    raw = (data or {}).get("raw") if isinstance(data, dict) else {}
    item_list = (raw or {}).get("itemList") or {}
    prods = item_list.get("items") or []
    items = []
    for p in prods:
        if not isinstance(p, dict):
            continue
        titulo = str(p.get("displayName") or p.get("name") or "").strip()
        if not titulo:
            continue
        link = str(p.get("link") or "").strip()
        if link:
            link = urllib.parse.urljoin(base + "/", link)
        sale_p = th.parsear_precio_ar(p.get("salePrice") or (p.get("priceData") or {}).get("salePrice"))
        std_p = th.parsear_precio_ar(p.get("price") or (p.get("priceData") or {}).get("price"))
        precio = sale_p if sale_p > 0 else std_p
        if precio < PRECIO_MINIMO_ARS:
            continue
        lista = max(precio, std_p)
        desc = round(((lista - precio) / lista) * 100) if lista > precio else 0
        imagen = None
        img_obj = p.get("image") or {}
        if isinstance(img_obj, dict) and img_obj.get("src"):
            imagen = str(img_obj["src"]).strip()
        elif isinstance(p.get("images"), list) and p["images"]:
            first = p["images"][0]
            if isinstance(first, dict) and first.get("src"):
                imagen = str(first["src"]).strip()
        pid = str(p.get("productId") or hashlib.md5(link.encode()).hexdigest()[:12])
        items.append({
            "uid": f"LOC_ADIDAS_{pid}",
            "tienda": "Adidas AR",
            "titulo": f"Adidas {titulo}" if "adidas" not in titulo.lower() else titulo,
            "precio": precio,
            "precio_lista": lista,
            "descuento": desc,
            "link": link,
            "imagen": imagen,
            "categoria": str(p.get("subTitle") or query),
            "cuotas_csi": 0,
            "talles": [],
        })
    return items


def _scrapear_adidas(sesion, tienda):
    base = tienda["url"].rstrip("/")
    _calentar_cookies(sesion, base)
    productos = []
    vistos_links = set()
    for q in tienda["queries"]:
        time.sleep(random.uniform(1.2, 2.4))
        api_url = f"{base}/api/plp/content-engine"
        encontrados_q = []
        try:
            r = sesion.get(
                api_url,
                params={"sitePath": "ar", "query": q},
                headers=HEADERS_JSON,
                timeout=14,
            )
            if r.status_code == 200 and "json" in (r.headers.get("content-type") or "").lower():
                encontrados_q = _parsear_adidas_json(r.json(), base, q)
            elif r.status_code in (403, 429):
                print(f"   ⚠️ Adidas AR HTTP {r.status_code} en API ({q}) — pruebo HTML", flush=True)
        except Exception:
            pass

        if not encontrados_q:
            try:
                r_html = sesion.get(f"{base}/{q}", headers=HEADERS_HTML, timeout=14)
                if r_html.status_code == 200:
                    soup = BeautifulSoup(r_html.text, "html.parser")
                    for card in soup.select("[data-auto-id='glass-product-card'], article"):
                        a = card.select_one("a[href*='.html']")
                        if not a:
                            continue
                        link = urllib.parse.urljoin(base + "/", a.get("href", "").strip())
                        name_el = card.select_one("[data-auto-id='product-card-title'], p, h3")
                        titulo = html.unescape(name_el.get_text(" ", strip=True)) if name_el else ""
                        if not (titulo and link):
                            continue
                        p_sale = card.select_one(".gl-price-item--sale, [data-auto-id='product-card-price-sale']")
                        p_std = card.select_one(".gl-price-item--crossed, [data-auto-id='product-card-price']")
                        precio = th.parsear_precio_ar(p_sale.get_text()) if p_sale else (th.parsear_precio_ar(p_std.get_text()) if p_std else 0)
                        if precio < PRECIO_MINIMO_ARS:
                            continue
                        lista = max(precio, th.parsear_precio_ar(p_std.get_text()) if p_std else precio)
                        desc = round(((lista - precio) / lista) * 100) if lista > precio else 0
                        img_el = card.select_one("img")
                        imagen = (img_el.get("src") or img_el.get("data-src")) if img_el else None
                        encontrados_q.append({
                            "uid": f"LOC_ADIDAS_{hashlib.md5(link.encode()).hexdigest()[:12]}",
                            "tienda": "Adidas AR",
                            "titulo": f"Adidas {titulo}" if "adidas" not in titulo.lower() else titulo,
                            "precio": precio,
                            "precio_lista": lista,
                            "descuento": desc,
                            "link": link,
                            "imagen": imagen if (imagen and str(imagen).startswith("http")) else None,
                            "categoria": q,
                            "cuotas_csi": 0,
                            "talles": [],
                        })
                elif r_html.status_code in (403, 429):
                    print(f"   ⚠️ Adidas AR HTTP {r_html.status_code} en HTML ({q}) — corto tienda", flush=True)
                    break
            except Exception:
                continue

        for it in encontrados_q:
            if it["link"] and it["link"] not in vistos_links:
                vistos_links.add(it["link"])
                productos.append(it)
    if not productos:
        print("   🌐 Adidas AR 403 — probando Chrome real (Playwright)...", flush=True)
        productos = _scrapear_adidas_playwright(tienda)
    return productos


# ===================== 5. DIGITAL SPORT (HTML, SIN CP) =====================
def _parsear_digitalsport_html(html_text, base, ruta=""):
    soup = BeautifulSoup(html_text, "html.parser")
    items = []
    vistos_links = set()
    for card in soup.select("a.product, div.product, li.product, article.product"):
        link_el = card if card.name == "a" and card.get("href") else card.select_one("a[href]")
        if not link_el:
            continue
        href = (link_el.get("href") or "").strip()
        if not href or href == "#":
            continue
        link = urllib.parse.urljoin(base + "/", href)
        if link in vistos_links:
            continue
        marca_el = card.select_one(".brand, .marca, .product-brand")
        name_el = card.select_one(".name, .title, h3, h4, .product-name")
        marca = html.unescape(marca_el.get_text(" ", strip=True)) if marca_el else ""
        nombre = html.unescape(name_el.get_text(" ", strip=True)) if name_el else ""
        if not nombre:
            continue
        titulo = f"{marca} {nombre}".strip() if (marca and marca.lower() not in nombre.lower()) else nombre

        p_el = card.select_one(".price, .precio, .sale-price, strong")
        old_el = card.select_one(".old-price, .precio-anterior, del, s")
        precio = th.parsear_precio_ar(p_el.get_text()) if p_el else 0
        if precio < PRECIO_MINIMO_ARS:
            continue
        pl = th.parsear_precio_ar(old_el.get_text()) if old_el else precio
        lista = max(precio, pl)
        desc = round(((lista - precio) / lista) * 100) if lista > precio else 0

        cuotas = 0
        m_c = re.search(r"(\d{1,2})\s*cuotas?\s*(?:sin\s*inter[eé]s|s/int)", card.get_text(" ", strip=True), re.I)
        if m_c:
            cuotas = int(m_c.group(1))

        img_el = card.select_one("img")
        imagen = None
        if img_el:
            raw_img = (img_el.get("data-src") or img_el.get("src") or "").strip()
            if raw_img and not raw_img.startswith("data:"):
                imagen = urllib.parse.urljoin(base + "/", raw_img)

        vistos_links.add(link)
        items.append({
            "uid": f"LOC_DS_{hashlib.md5(link.encode()).hexdigest()[:12]}",
            "tienda": "Digital Sport",
            "titulo": titulo,
            "precio": precio,
            "precio_lista": lista,
            "descuento": desc,
            "link": link,
            "imagen": imagen,
            "categoria": ruta,
            "cuotas_csi": cuotas,
            "talles": [],
        })
    return items


def _scrapear_digitalsport(sesion, tienda):
    base = tienda["url"].rstrip("/")
    productos = []
    vistos_links = set()
    for ruta in tienda["rutas"]:
        time.sleep(random.uniform(1.0, 2.0))
        try:
            r = sesion.get(f"{base}{ruta}", headers=HEADERS_HTML, timeout=14)
            if r.status_code in (403, 429):
                print(f"   ⚠️ Digital Sport HTTP {r.status_code} en {ruta} — corto tienda", flush=True)
                break
            if r.status_code != 200:
                continue
        except Exception as e:
            print(f"   ⚠️ Digital Sport error red: {e}", flush=True)
            continue
        for it in _parsear_digitalsport_html(r.text, base, ruta):
            if it["link"] not in vistos_links:
                vistos_links.add(it["link"])
                productos.append(it)
    return productos


def _scrapear_jsonld_fallback(sesion, tienda, slug_prefijo):
    """Fallback genérico HTML/JSON-LD cuando el selector principal devuelve 0 items (ej. Bidcom / Parfumerie)."""
    base = tienda["url"].rstrip("/")
    productos = []
    vistos_links = set()
    for ruta in tienda.get("rutas", []):
        time.sleep(random.uniform(0.8, 1.5))
        try:
            r = sesion.get(f"{base}{ruta}", headers=HEADERS_HTML, timeout=12)
            if r.status_code in (403, 429):
                print(f"   ⚠️ {tienda['nombre']}: HTTP {r.status_code} en {ruta} — corto fallback", flush=True)
                break
            if r.status_code != 200:
                continue
        except Exception:
            break
        soup = BeautifulSoup(r.text, "html.parser")
        for sc in soup.select('script[type="application/ld+json"]'):
            try:
                data = json.loads(sc.string or "{}")
            except Exception:
                continue
            blobs = data if isinstance(data, list) else [data]
            for b in blobs:
                if not isinstance(b, dict):
                    continue
                elems = b.get("itemListElement") or ([b] if b.get("@type") == "Product" else [])
                for el in elems:
                    item = el.get("item", el) if isinstance(el, dict) else {}
                    if not isinstance(item, dict) or item.get("@type") != "Product":
                        continue
                    titulo = html.unescape(str(item.get("name") or "").strip())
                    raw_url = str(item.get("url") or "").strip()
                    if not (titulo and raw_url):
                        continue
                    link = urllib.parse.urljoin(base + "/", raw_url)
                    if link in vistos_links:
                        continue
                    offers = item.get("offers") or {}
                    if isinstance(offers, list):
                        offers = offers[0] if offers else {}
                    precio = th.parsear_precio_ar(offers.get("price"))
                    if precio < PRECIO_MINIMO_ARS:
                        continue
                    high_p = th.parsear_precio_ar(offers.get("highPrice"))
                    lista = max(precio, high_p)
                    desc = round(((lista - precio) / lista) * 100) if lista > precio else 0
                    img = item.get("image")
                    if isinstance(img, list):
                        img = img[0] if img else None
                    imagen = img if isinstance(img, str) and img.startswith("http") else None
                    vistos_links.add(link)
                    productos.append({
                        "uid": f"LOC_{slug_prefijo}_{hashlib.md5(link.encode()).hexdigest()[:12]}",
                        "tienda": tienda["nombre"],
                        "titulo": titulo,
                        "precio": precio,
                        "precio_lista": lista,
                        "descuento": desc,
                        "link": link,
                        "imagen": imagen,
                        "categoria": ruta,
                    })
    return productos


def _scrapear_megatone_fastfail(sesion, tienda):
    """Corta en la 1ra ruta si Megatone rechaza conexión en :443 para no esperar timeouts en las 7 rutas."""
    base = tienda["url"].rstrip("/")
    rutas = tienda.get("rutas", [])
    if not rutas:
        return [], False
    try:
        sesion.get(f"{base}{rutas[0]}", headers=HEADERS_HTML, timeout=8)
    except Exception as e:
        print(f"   ⚠️ Megatone sin acceso ({e}) — corto rápido sin reintentar las {len(rutas)} rutas.", flush=True)
        return [], True
    return th._scrapear_megatone(_CffiSessionAdapter(sesion), tienda)


# ===================== EJECUTOR GENÉRICO POR TIENDA =====================
def _ejecutar_tienda_estandar(sesion, tienda, vistos, historial, dry_run=False, usar_historial=True):
    metodo = tienda["metodo"]
    nombre = tienda["nombre"]
    rubro = tienda["rubro"]
    limite = int(tienda.get("max_alertas", 8))
    adapter = _CffiSessionAdapter(sesion)
    ahora = time.time()

    print(f"\n🏪 === {nombre} ({rubro} | {metodo} | CP/SKU=OFF) ===", flush=True)

    if metodo == "megatone":
        prods, _ = _scrapear_megatone_fastfail(sesion, tienda)
    elif metodo == "bidcom":
        prods, bloq = th._scrapear_gadnic(adapter, tienda)
        if not prods and not bloq:
            prods = _scrapear_jsonld_fallback(sesion, tienda, "GADNIC")
    elif metodo == "musimundo":
        prods, _ = _scrapear_musimundo(sesion, tienda)
    elif metodo in ("magento", "magento_perfumeria"):
        if tienda.get("warmup") and tienda.get("sin_orden"):
            base = tienda["url"].rstrip("/")
            hdrs_nativos = {"Accept-Language": "es-AR,es;q=0.9", "Referer": f"{base}/"}
            prods = []
            vistos_hp = set()
            try:
                sesion.get(f"{base}/", headers=hdrs_nativos, timeout=14)
            except Exception:
                pass
            for ruta in tienda.get("rutas", []):
                try:
                    r = sesion.get(f"{base}{ruta}", headers=hdrs_nativos, timeout=14)
                    if r.status_code in (403, 429):
                        print(f"   ⚠️ {nombre}: bloqueo WAF/HTTP {r.status_code} en {ruta} — continuo", flush=True)
                        continue
                    if r.status_code != 200:
                        continue
                    for it in tm._parsear_html_magento(r.text, base, nombre, ruta=ruta):
                        if it["link"] not in vistos_hp:
                            vistos_hp.add(it["link"])
                            prods.append(it)
                except Exception as e:
                    print(f"   ⚠️ {nombre}: error red en {ruta}: {e}", flush=True)
        else:
            if tienda.get("warmup"):
                try:
                    sesion.get(tienda["url"].rstrip("/") + "/", headers=HEADERS_HTML, timeout=12)
                except Exception:
                    pass
            prods, bloq = tm._scrapear_html(adapter, tienda)
            if not prods and not bloq and metodo == "magento_perfumeria":
                prods = _scrapear_jsonld_fallback(sesion, tienda, "PARFUM")
    elif metodo == "vtex_deportes":
        prods = _scrapear_nike_vtex(sesion, tienda)
    elif metodo == "adidas":
        prods = _scrapear_adidas(sesion, tienda)
    elif metodo == "digitalsport":
        prods = _scrapear_digitalsport(sesion, tienda)
    elif metodo == "woocommerce":
        import tiendas_api as ta
        raw_woo = ta.traer_woocommerce(adapter, tienda)
        prods = []
        for p in raw_woo:
            pr = int(round(p.get("precio") or 0))
            pl = max(pr, int(round(p.get("precio_lista") or pr)))
            desc = round(((pl - pr) / pl) * 100) if pl > pr else 0
            prods.append({
                "uid": p["uid"],
                "tienda": nombre,
                "titulo": p["nombre"],
                "precio": pr,
                "precio_lista": pl,
                "descuento": desc,
                "link": p["url"],
                "imagen": p.get("imagen"),
                "categoria": p.get("categoria", rubro),
            })
    else:
        print(f"   ⚠️ Método desconocido: {metodo}", flush=True)
        return 0

    candidatos = []
    for item in prods:
        uid = item["uid"]
        precio = item["precio"]
        prev_h = historial.get(uid)
        previo_ult = prev_h.get("ultimo") if isinstance(prev_h, dict) else None

        if metodo == "magento_perfumeria":
            ok, etiqueta, score = evaluar_perfumeria(item, previo_ult)
        elif metodo == "magento":
            ok, etiqueta, score = tm.evaluar_producto(item, rubro, previo_ult)
        else:
            ok, etiqueta, score = th.evaluar_producto(item, rubro, previo_ult)

        if ok:
            prev_v = vistos.get(uid)
            en_cooldown = (
                usar_historial
                and isinstance(prev_v, dict)
                and prev_v.get("exp", 0) > ahora
                and precio > prev_v.get("precio", 0) * REAVISO_FACTOR
            )
            if not en_cooldown:
                candidatos.append((score, precio, item, etiqueta, previo_ult))

        if not dry_run:
            historial[uid] = {
                "min": min(prev_h.get("min", precio), precio) if isinstance(prev_h, dict) else precio,
                "ultimo": precio,
                "ts": ahora,
            }

    candidatos.sort(key=lambda x: (-x[0], x[1]))
    if len(candidatos) > 1 and limite > 0:
        _pool_sz = min(len(candidatos), max(limite, int(limite * 2.5) + 4))
        _grupos, _orden = {}, []
        for _c in candidatos[:_pool_sz]:
            _t = int(_c[0] // 10)
            if _t not in _grupos:
                _grupos[_t] = []
                _orden.append(_t)
            _grupos[_t].append(_c)
        _mezclados = []
        for _t in _orden:
            random.shuffle(_grupos[_t])
            _mezclados.extend(_grupos[_t])
        candidatos = _mezclados + candidatos[_pool_sz:]
    modelos_env = set()
    env = 0
    emoji = "👟" if rubro == "deportes" else ("🧴" if rubro == "perfumeria" else "🛍️")

    for score, precio, item, etiqueta, previo_ult in candidatos:
        if env >= limite:
            break
        mod_key = _clave_dedup(item["titulo"])
        if mod_key in modelos_env:
            continue
        if metodo in ("magento", "magento_perfumeria") and (
            not item.get("imagen")
            or not item.get("cuotas_csi")
            or (rubro == "deportes" and not item.get("talles"))
        ):
            _enriquecer_detalle_cffi(sesion, item)
        msg = _construir_mensaje_std(item, etiqueta, previo_ult=previo_ult, emoji=emoji)
        if enviar_alerta_local(msg, foto=item.get("imagen"), dry_run=dry_run, rubro=_rubro_para_item_local(rubro, item.get("titulo"), etiqueta)):
            modelos_env.add(mod_key)
            env += 1
            print(f"   {emoji} ENVIADA [{etiqueta}] ({nombre}): {item['titulo'][:48]} | {pesos(precio)}", flush=True)
            if not dry_run:
                registrar_en_base_datos({
                    "fecha": datetime.now().isoformat(timespec="seconds"),
                    "tienda": nombre,
                    "categoria": rubro,
                    "subcategoria": etiqueta,
                    "nombre": item["titulo"],
                    "precio": precio,
                    "lista": item.get("precio_lista", precio),
                    "descuento_pct": item.get("descuento", 0),
                    "link": item["link"],
                })
                if usar_historial:
                    vistos[item["uid"]] = {"exp": ahora + TTL_VISTOS_SEG, "precio": precio}
            time.sleep(0.4)

    print(f"   · {nombre}: {len(prods)} prods | cand {len(candidatos)} | env {env}/{limite}", flush=True)
    return env


def main():
    parser = argparse.ArgumentParser(
        description="Scanner local unificado (IP residencial AR) con 100% paridad de reglas GitHub"
    )
    parser.add_argument("--dry-run", action="store_true", help="Simula sin enviar Telegram ni guardar estado")
    parser.add_argument("--usar-historial", action="store_true", help="Evita repetir alertas enviadas recientemente")
    parser.add_argument("--reset", action="store_true", help="Reinicia vistos_local.json e historial_local.json")
    parser.add_argument("--solo-tienda", default="", help="IDs separados por coma (ej: fravega,nike,megatone)")
    parser.add_argument("--solo-rubro", default="", help="Rubros separados por coma (ej: electro,deportes,perfumeria)")
    parser.add_argument("--listar", action="store_true", help="Lista todas las tiendas locales disponibles y sale")
    args = parser.parse_args()

    if args.listar:
        print("Tiendas configuradas en scanner_local.py:")
        for t in TIENDAS_LOCALES:
            cp_txt = "ON (exclusivo Frávega)" if t.get("check_cp_sku") else "OFF"
            print(f"  - {t['id']:13s} | {t['nombre']:15s} | {t['rubro']:10s} | {t['metodo']:18s} | CP/SKU={cp_txt}")
        return

    filtro_tiendas = {x.strip().lower() for x in args.solo_tienda.split(",") if x.strip()}
    filtro_rubros = {x.strip().lower() for x in args.solo_rubro.split(",") if x.strip()}
    tiendas_corrida = [
        t for t in TIENDAS_LOCALES
        if (not filtro_tiendas or t["id"].lower() in filtro_tiendas or t["nombre"].lower() in filtro_tiendas)
        and (not filtro_rubros or t["rubro"].lower() in filtro_rubros)
    ]
    if not tiendas_corrida:
        print("⚠️ Ninguna tienda coincidió con el filtro. Probá con --listar.", flush=True)
        sys.exit(1)

    if args.reset and not args.dry_run:
        for ruta in (ARCHIVO_VISTOS, ARCHIVO_HISTORIAL):
            if os.path.exists(ruta):
                os.remove(ruta)
        print("🧹 Estado local reiniciado.", flush=True)

    ahora = time.time()
    vistos = {
        k: v for k, v in cargar_json(ARCHIVO_VISTOS, {}).items()
        if isinstance(v, dict) and v.get("exp", 0) > ahora
    } if (args.usar_historial and not args.dry_run) else {}
    historial = {
        k: v for k, v in cargar_json(ARCHIVO_HISTORIAL, {}).items()
        if isinstance(v, dict) and (ahora - v.get("ts", 0)) < TTL_HISTORIAL_SEG
    }

    inicio = time.time()
    total_alertas = 0
    _gid = (os.getenv("TELEGRAM_GROUP_CHAT_ID") or "").strip()
    _dest_tg = (
        f"Grupo {_gid} (Topics: Electro={os.getenv('TELEGRAM_TOPIC_ELECTRO', '2')}, "
        f"HW={os.getenv('TELEGRAM_TOPIC_HARDWARE', '3')}, "
        f"Deportes={os.getenv('TELEGRAM_TOPIC_DEPORTES', '4')}, "
        f"Varios={os.getenv('TELEGRAM_TOPIC_VARIOS', '5')})"
        if _gid else f"Chat privado {os.getenv('TELEGRAM_CHAT_ID', '')}"
    )
    print(
        f"🚀 Scanner Local iniciado | Tiendas: {len(tiendas_corrida)} | "
        f"Historial={'ON' if args.usar_historial else 'OFF'} | Modo={'DRY-RUN' if args.dry_run else 'REAL'}",
        flush=True,
    )
    print(f"📢 Destino Telegram: {_dest_tg}", flush=True)

    with _crear_sesion_cffi() as sesion:
        for tienda in tiendas_corrida:
            topic_rubro = _topic_para_rubro_local(tienda.get("rubro"))
            prev_topic = os.environ.get("TELEGRAM_TOPIC_ID")
            try:
                if topic_rubro:
                    os.environ["TELEGRAM_TOPIC_ID"] = topic_rubro
                if tienda["metodo"] == "vtex_fravega":
                    total_alertas += _escanear_fravega(
                        sesion, tienda, vistos, historial,
                        dry_run=args.dry_run, usar_historial=args.usar_historial,
                    )
                else:
                    total_alertas += _ejecutar_tienda_estandar(
                        sesion, tienda, vistos, historial,
                        dry_run=args.dry_run, usar_historial=args.usar_historial,
                    )
            except Exception as e:
                print(f"   ⚠️ Error en {tienda['nombre']}: {e}", flush=True)
                continue
            finally:
                if topic_rubro:
                    if prev_topic is None:
                        os.environ.pop("TELEGRAM_TOPIC_ID", None)
                    else:
                        os.environ["TELEGRAM_TOPIC_ID"] = prev_topic

            if not args.dry_run:
                guardar_json_atomico(ARCHIVO_VISTOS, vistos)
                guardar_json_atomico(ARCHIVO_HISTORIAL, historial)

    print(
        f"\n✅ Scanner Local finalizado en {round(time.time() - inicio)}s. "
        f"Total alertas: {total_alertas}",
        flush=True,
    )


if __name__ == "__main__":
    main()
