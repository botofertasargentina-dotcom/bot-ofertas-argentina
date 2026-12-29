#!/usr/bin/env python3
"""
Scanner de juegos digitales para Argentina (PC / Multiplataforma):
- Epic Games Store: juegos 100% GRATIS semanales / diarios (sin placeholders Mystery Game)
- Microsoft Store PC AR (ARS): bugs/regalados en pesos (<= $1.500 ARS) y ofertones >=80% OFF en juegos conocidos (incluye comparativa directa vs Steam)
- Steam AR (USD): 100% gratis temporales, ofertones >=80% OFF y joyas baratas en juegos conocidos y bien puntuados
- Xbox Store AR (ARS): 100% gratis temporales, bugs/regalados en pesos (<= $1.500 ARS) y ofertones >=80% OFF en juegos conocidos

Comparador cruzado entre plataformas:
- Usa dólar oficial de referencia (dolarapi.com) para comparar Steam USD vs Microsoft Store AR (ARS).
- Si Epic lo regala, omite el mismo título en las demás tiendas.
- Deduplica títulos repetidos entre Microsoft Store PC y Xbox Store AR.
- Si el mismo juego está más barato (o empatado) en Microsoft Store AR que en Steam USD, oculta el de Steam y anota la comparativa.

Se conecta a core.enviar_telegram_seguro para mandar portada HD + bloque "Listo para X:" encadenado.
"""

import argparse
import html
import json
import os
import re
import time
import unicodedata
import urllib.parse
from datetime import datetime, timezone

import requests
from bs4 import BeautifulSoup

try:
    import tiendas as core
    TIENE_CORE = True
except Exception as e:
    print(f"[WARN] No se pudo importar tiendas.py ({e}). Se usará salida por consola.", flush=True)
    core = None
    TIENE_CORE = False

ARCHIVO_VISTOS = "vistos_juegos.json"
ARCHIVO_HISTORIAL = "historial_juegos.json"
TTL_VISTOS_SEG = 72 * 3600           # 72h cooldown sin repetir
TTL_HISTORIAL_SEG = 90 * 24 * 3600   # 90 días historial
REAVISO_FACTOR = 0.85                # Reavisa si baja otro >=15% o se vuelve gratis
TIMEOUT_REQ = 15

HEADERS_WEB = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "es-AR,es;q=0.9,en;q=0.8",
}

MAX_ALERTAS_EPIC = 4
MAX_ALERTAS_MSSTORE = 18
MAX_ALERTAS_STEAM = 8
MAX_ALERTAS_XBOX = 8
MAX_ALERTAS_XBOX_CONSOLA = 3
MAX_ALERTAS_NINTENDO_BUGS = 2

STEAM_SHOVELWARE_RE = re.compile(
    r"\b(?:hentai|waifu|furry|nsfw|porn|sex|boobs|clicker|mahjong|solitaire|"
    r"coloring\s+book|jigsaw|puzzle\s+hentai|anime\s+girls?|sexy\s+girls?)\b",
    re.IGNORECASE,
)

MS_SHOVELWARE_PUB_RE = re.compile(
    r"\b(?:exceptionalstudio|novasoftwares|pandasoftwares|gaming\s+limited|"
    r"vr\s+game\s+studio|playlabs|neodymium|osim\s+games|"
    r"17studio|cgi\s+lab|lykke\s+studios|commando\s+panda|"
    r"we\s+dig\s+games|bd\s+games|johnny\s+ostad|chorrus\s+games)\b",
    re.IGNORECASE,
)

MS_SHOVELWARE_TITULO_RE = re.compile(
    r"\b(?:word\s+search|word\s+blocks|hexa\s+puzzle|sliding\s+puzzle|"
    r"air\s+hockey|forklift|wheelchair\s+on\s+city|pawworld|"
    r"block\s+craft|planetcraft|takemeout|catgirls?)\b",
    re.IGNORECASE,
)

XBOX_EXCLUIR_RE = re.compile(
    r"\b(?:v-bucks|fc\s+points|cod\s+points|robux|monedas|season\s+pass|pase\s+de\s+batalla|"
    r"complemento|contenido\s+extra|dlc|starter\s+pack|pack\s+de\s+inicio|paquete\s+de|add-on|"
    r"demo|trial|edici[oó]n\s+de\s+prueba|prueba\s+gratuita|soundtrack|banda\s+sonora|"
    r"artbook|upgrade|actualizaci[oó]n|moneda\s+virtual|silver|platinum|atoms|credits)\b",
    re.IGNORECASE,
)

KNOWN_PUBLISHERS_RE = re.compile(
    r"\b(?:rockstar|electronic\s+arts|ea\s+sports|ubisoft|capcom|square\s+enix|"
    r"bandai\s+namco|sega|bethesda|activision|blizzard|warner\s+bros|wb\s+games|"
    r"2k|take-two|cd\s+projekt|fromsoftware|sony|playstation|microsoft|"
    r"xbox\s+game\s+studios|larian|konami|remedy|focus\s+entertainment|"
    r"paradox|deep\s+silver|thq\s+nordic|krafton|kojima|505\s+games|atlus|"
    r"bioware|id\s+software|arkane|gearbox|frontier|expansive\s+worlds|avalanche|"
    r"netherrealm|insomniac|valve|crystal\s+dynamics|rebellion|"
    r"codemasters|lucasarts|eidos|io\s+interactive|rocksteady|obsidian|"
    r"supergiant|techland|saber\s+interactive|mojang|nintendo|"
    r"disney|marvel|lucasfilm|riot|epic\s+games|snk|koei\s+tecmo|"
    r"arc\s+system\s+works|spike\s+chunsoft|quantic\s+dream|supermassive|"
    r"dontnod|hazelight|bohemia\s+interactive|milestone|nacon)\b",
    re.IGNORECASE,
)

AAA_FRANCHISES_RE = re.compile(
    r"\b(?:resident\s+evil|dirt\s*[2-5]|dirt\s+rally|jurassic\s+world|"
    r"grand\s+theft\s+auto|gta\s+v|red\s+dead|the\s+witcher|cyberpunk\s*2077|"
    r"elden\s+ring|dark\s+souls|sekiro|armored\s+core|assassin'?s\s+creed|"
    r"far\s+cry|watch\s+dogs|rainbow\s+six|tom\s+clancy|splinter\s+cell|"
    r"prince\s+of\s+persia|monster\s+hunter|devil\s+may\s+cry|street\s+fighter|"
    r"mega\s*man|dragon'?s\s+dogma|dead\s+rising|final\s+fantasy|tomb\s+raider|"
    r"kingdom\s+hearts|nier|dragon\s+quest|life\s+is\s+strange|just\s+cause|"
    r"deus\s+ex|hitman|batman|arkham|mortal\s+kombat|hogwarts\s+legacy|"
    r"middle[\-\s]earth|shadow\s+of\s+(?:mordor|war)|mad\s+max|"
    r"lego\s+(?:star\s+wars|batman|marvel|harry\s+potter|jurassic)|injustice|"
    r"doom|fallout|elder\s+scrolls|skyrim|starfield|dishonored|wolfenstein|"
    r"prey|the\s+evil\s+within|quake|forza|halo|gears\s+of\s+war|gears\s*5|"
    r"age\s+of\s+empires|sea\s+of\s+thieves|state\s+of\s+decay|minecraft|"
    r"call\s+of\s+duty|diablo|starcraft|warcraft|crash\s+bandicoot|spyro|"
    r"tony\s+hawk|battlefield|star\s+wars\s+jedi|mass\s+effect|dragon\s+age|"
    r"dead\s+space|need\s+for\s+speed|titanfall|it\s+takes\s+two|a\s+way\s+out|"
    r"fc\s*2[456]|fifa|f1\s*2[2-6]|wrc|bioshock|borderlands|civilization|"
    r"xcom|mafia|nba\s*2k|wwe\s*2k|metal\s+gear|silent\s+hill|castlevania|"
    r"tekken|soulcalibur|dragon\s+ball|naruto|one\s+piece|yakuza|"
    r"like\s+a\s+dragon|persona|sonic|total\s+war|football\s+manager|"
    r"god\s+of\s+war|spider[\-\s]?man|the\s+last\s+of\s+us|horizon|"
    r"ghost\s+of\s+tsushima|uncharted|days\s+gone|detroit:\s+become\s+human|"
    r"metro\s+(?:2033|last\s+light|exodus)|dying\s+light|saints\s+row|"
    r"dead\s+island|crysis|alan\s+wake|control|max\s+payne|quantum\s+break|"
    r"baldur'?s\s+gate|divinity:\s+original\s+sin|subnautica|hollow\s+knight|"
    r"cuphead|hades|stardew\s+valley|terraria|portal|half[\-\s]life|"
    r"left\s+4\s+dead|counter[\-\s]strike|payday|sniper\s+elite|warhammer|"
    r"chivalry|mount\s*&\s*blade|kingdom\s+come|no\s+man'?s\s+sky|"
    r"planet\s+(?:zoo|coaster)|cities:\s+skylines|crusader\s+kings|"
    r"europa\s+universalis|hearts\s+of\s+iron|stellaris)\b",
    re.IGNORECASE,
)

_EDICIONES_RE = re.compile(
    r"\b(?:"
    r"digital\s+deluxe\s+edition|digital\s+deluxe|deluxe\s+edition|deluxe|"
    r"definitive\s+edition|legendary\s+edition|complete\s+edition|ultimate\s+edition|"
    r"gold\s+edition|reloaded\s+edition|special\s+edition|legacy\s+edition|"
    r"game\s+of\s+the\s+year\s+edition|goty|remastered|"
    r"edicion\s+deluxe|edicion\s+definitiva|edicion\s+legacy|edicion\s+corazon\s+vacio|"
    r"the\s+final\s+cut|extended\s+edition|year\s+one\s+edition|imperial\s+edition|"
    r"crimewave\s+edition|digital\s+extras\s+edition|standard\s+edition|base\s+game|pc\s+edition"
    r")\b",
    re.IGNORECASE,
)

_PLATAFORMAS_TITULO_RE = re.compile(
    r"\(\s*(?:windows\s+pc|windows|pc|xbox)\s*\)|\b(?:para\s+windows\s+10|windows\s+10)\b",
    re.IGNORECASE,
)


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


def pesos(valor):
    return f"${round(valor):,.0f}".replace(",", ".")


def pesos_juego(valor):
    v = float(valor or 0)
    if 0 < v < 1000 and abs(v - round(v)) >= 0.01:
        return f"${v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return pesos(v)


def formatear_usd(valor):
    if valor <= 0:
        return "USD 0"
    return f"USD {valor:.2f}".replace(".", ",")


def _parsear_count_corto(txt):
    if txt is None:
        return 0
    s = str(txt).strip().upper().replace(" ", "")
    if not s:
        return 0
    mult = 1
    if s.endswith("K"):
        mult = 1000
        s = s[:-1]
    elif s.endswith("M"):
        mult = 1_000_000
        s = s[:-1]
    s = s.replace(",", ".")
    try:
        return int(round(float(s) * mult))
    except ValueError:
        digits = re.sub(r"\D", "", s)
        return int(digits) if digits else 0


def _clave_juego(titulo):
    if not titulo:
        return ""
    t = unicodedata.normalize("NFKD", str(titulo).lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    t = re.sub(r"[®™©]", "", t)
    t = _PLATAFORMAS_TITULO_RE.sub(" ", t)
    t = _EDICIONES_RE.sub(" ", t)
    t = re.sub(r"[^a-z0-9]+", " ", t)
    return " ".join(t.split())


def obtener_dolar_referencia(session):
    try:
        r = session.get("https://dolarapi.com/v1/dolares/oficial", timeout=8)
        if r.status_code == 200:
            venta = float((r.json() or {}).get("venta") or 0)
            if venta > 500:
                return venta
    except Exception as e:
        print(f"   ⚠️ dolarapi.com error ({e}), usando referencia $1.650", flush=True)
    return 1650.0


def _parsear_usd(texto):
    if not texto:
        return 0.0
    t = str(texto).strip().lower()
    if "gratis" in t or "free" in t:
        return 0.0
    limpio = re.sub(r"[^\d,.]", "", t)
    if not limpio:
        return 0.0
    if "," in limpio and "." in limpio:
        if limpio.rfind(",") > limpio.rfind("."):
            limpio = limpio.replace(".", "").replace(",", ".")
        else:
            limpio = limpio.replace(",", "")
    elif "," in limpio:
        partes = limpio.split(",")
        limpio = limpio.replace(",", ".") if len(partes[-1]) == 2 else limpio.replace(",", "")
    try:
        return float(limpio)
    except ValueError:
        return 0.0


def _parsear_reviews_steam(tooltip):
    """Extrae (pos_pct, review_count) del data-tooltip-html de Steam en español/inglés."""
    if not tooltip:
        return 0, 0
    plano = html.unescape(re.sub(r"<[^>]+>", " ", tooltip))
    # Español: "El 97 % de las 37,405 reseñas..." o "El 97% de las 37.405 reseñas..."
    m = re.search(r"(\d{1,3})\s*%[^0-9]{1,25}([\d.,]+)\s*(?:rese[ñn]as|user\s+reviews)", plano, re.I)
    if not m:
        return 0, 0
    pct = int(m.group(1))
    num_raw = m.group(2).replace(",", "").replace(".", "")
    try:
        count = int(num_raw)
    except ValueError:
        count = 0
    return pct, count


def _formatear_fecha_corta(iso_str):
    if not iso_str:
        return ""
    try:
        dt = datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
        return dt.strftime("%d/%m")
    except Exception:
        return ""


def _es_promo_vigente(promo_block):
    if not isinstance(promo_block, dict):
        return None
    ahora = datetime.now(timezone.utc)
    for grupo in promo_block.get("promotionalOffers") or []:
        for of in (grupo or {}).get("promotionalOffers") or []:
            try:
                ini = datetime.fromisoformat(of["startDate"].replace("Z", "+00:00"))
                fin = datetime.fromisoformat(of["endDate"].replace("Z", "+00:00"))
                if ini <= ahora <= fin:
                    ds = of.get("discountSetting") or {}
                    if int(ds.get("discountPercentage", 100)) == 0:
                        return of
            except Exception:
                continue
    return None


# ===================== 1. EPIC GAMES STORE =====================
def escanear_epic(session):
    url = (
        "https://store-site-backend-static-ipv4.ak.epicgames.com/"
        "freeGamesPromotions?locale=es-ES&country=AR&allowCountries=AR"
    )
    try:
        r = session.get(url, headers=HEADERS_WEB, timeout=TIMEOUT_REQ)
        if r.status_code != 200:
            print(f"   ⚠️ Epic Games HTTP {r.status_code}", flush=True)
            return []
        elements = (
            r.json()
            .get("data", {})
            .get("Catalog", {})
            .get("searchStore", {})
            .get("elements", [])
        )
    except Exception as e:
        print(f"   ⚠️ Epic Games error: {e}", flush=True)
        return []

    items = []
    for el in elements:
        if not isinstance(el, dict):
            continue
        titulo = str(el.get("title") or "").strip()
        if not titulo or "mystery game" in titulo.lower():
            continue
        promo = _es_promo_vigente(el.get("promotions"))
        if not promo:
            continue
        total_p = (el.get("price") or {}).get("totalPrice") or {}
        if int(total_p.get("discountPrice", -1)) != 0:
            continue
        orig_raw = int(total_p.get("originalPrice") or 0)
        orig_fmt = ((total_p.get("fmtPrice") or {}).get("originalPrice") or "").strip()

        slug = ""
        cat_maps = ((el.get("catalogNs") or {}).get("mappings") or [])
        if cat_maps and isinstance(cat_maps[0], dict) and cat_maps[0].get("pageSlug"):
            slug = str(cat_maps[0]["pageSlug"]).strip()
        if not slug:
            off_maps = el.get("offerMappings") or []
            if off_maps and isinstance(off_maps[0], dict) and off_maps[0].get("pageSlug"):
                slug = str(off_maps[0]["pageSlug"]).strip()
        if not slug:
            raw_slug = el.get("productSlug") or el.get("urlSlug") or ""
            if isinstance(raw_slug, str):
                slug = raw_slug.strip()
        if not slug or slug.lower() == "home":
            link = "https://store.epicgames.com/es-ES/free-games"
        else:
            slug = slug.replace("/home", "").strip("/")
            link = f"https://store.epicgames.com/es-ES/p/{slug}"

        foto = None
        prefer_types = ("OfferImageWide", "DieselStoreFrontWide", "Thumbnail", "OfferImageTall")
        key_imgs = el.get("keyImages") or []
        for ptype in prefer_types:
            for ki in key_imgs:
                if ki.get("type") == ptype and str(ki.get("url", "")).startswith("http"):
                    foto = ki["url"]
                    break
            if foto:
                break

        fin_txt = _formatear_fecha_corta(promo.get("endDate"))
        pid = str(el.get("id") or titulo)
        items.append({
            "uid": f"GAME_EPIC_{pid}",
            "tienda": "Epic Games",
            "titulo": titulo,
            "plataforma": "PC",
            "precio_num": 0,
            "precio_txt": "GRATIS 100%",
            "lista_txt": orig_fmt if orig_raw > 0 else "",
            "descuento": 100,
            "es_gratis": True,
            "es_bug": False,
            "etiqueta": f"GRATIS 100% (hasta {fin_txt})" if fin_txt else "GRATIS 100% (PC)",
            "extra_linea": f"⏳ Disponible gratis hasta el {fin_txt}" if fin_txt else "",
            "link": link,
            "imagen": foto,
            "score": 1000,
        })
    return items[:MAX_ALERTAS_EPIC]


# ===================== 2. STEAM AR (USD) =====================
def _parsear_steam_pagina(html_text, vistos_ids):
    soup = BeautifulSoup(html_text, "html.parser")
    items = []
    for row in soup.select("a.search_result_row"):
        appid_raw = str(row.get("data-ds-appid") or "").strip()
        if not appid_raw:
            continue
        appid = appid_raw.split(",")[0].strip()
        if not appid.isdigit() or appid in vistos_ids:
            continue

        title_el = row.select_one(".title")
        titulo = title_el.get_text(" ", strip=True) if title_el else ""
        if not titulo or STEAM_SHOVELWARE_RE.search(titulo):
            continue

        disc_el = row.select_one(".discount_pct")
        disc_txt = disc_el.get_text(strip=True) if disc_el else ""
        m_d = re.search(r"(\d{1,3})\s*%", disc_txt)
        desc = int(m_d.group(1)) if m_d else 0
        if desc < 75:
            continue

        fin_el = row.select_one(".discount_final_price")
        orig_el = row.select_one(".discount_original_price")
        price_usd = _parsear_usd(fin_el.get_text(strip=True) if fin_el else "")
        orig_usd = _parsear_usd(orig_el.get_text(strip=True) if orig_el else "")
        if desc == 100:
            price_usd = 0.0
        if orig_usd <= 0:
            continue

        rev_el = row.select_one(".search_review_summary")
        pos_pct, rev_count = _parsear_reviews_steam(rev_el.get("data-tooltip-html", "") if rev_el else "")

        es_gratis = (desc == 100 and price_usd == 0.0)
        es_aaa_saga = bool(AAA_FRANCHISES_RE.search(titulo))
        valido = False
        etiqueta = ""
        score = 0

        if es_gratis and rev_count >= 500 and pos_pct >= 70:
            valido = True
            etiqueta = "GRATIS 100% (PC)"
            score = 950 + rev_count / 1000
        elif es_aaa_saga and desc >= 75 and rev_count >= 1000 and pos_pct >= 75:
            valido = True
            etiqueta = f"OFERTÓN -{desc}%" if desc >= 80 else f"AAA -{desc}%"
            score = 700 + desc * 2 + min(rev_count / 1000, 120)
        elif desc >= 80 and rev_count >= 15000 and pos_pct >= 82:
            valido = True
            etiqueta = f"OFERTÓN -{desc}%"
            score = 600 + desc * 2 + min(rev_count / 1000, 120)

        if not valido:
            continue

        vistos_ids.add(appid)
        items.append({
            "uid": f"GAME_STEAM_{appid}",
            "tienda": "Steam",
            "titulo": titulo,
            "plataforma": "PC",
            "precio_num": round(price_usd, 2),
            "precio_txt": "GRATIS 100%" if es_gratis else f"{formatear_usd(price_usd)} (-{desc}%)",
            "lista_txt": formatear_usd(orig_usd),
            "descuento": desc,
            "es_gratis": es_gratis,
            "es_bug": False,
            "etiqueta": etiqueta,
            "extra_linea": "",
            "link": f"https://store.steampowered.com/app/{appid}/",
            "imagen": f"https://shared.fastly.steamstatic.com/store_item_assets/steam/apps/{appid}/header.jpg",
            "score": score,
            "sort_key": (1 if es_gratis else 0, 1 if es_aaa_saga else 0, desc, rev_count, pos_pct),
        })
    return items


def escanear_steam(session):
    candidatos = []
    vistos_ids = set()
    urls = [
        "https://store.steampowered.com/search/results/?query&start=0&count=50&maxprice=free&specials=1&category1=998&cc=ar&l=spanish&infinite=1",
    ] + [
        f"https://store.steampowered.com/search/results/?query&start={s}&count=50&specials=1&category1=998&filter=topsellers&cc=ar&l=spanish&infinite=1"
        for s in (0, 50, 100, 150, 200)
    ]

    for idx, url in enumerate(urls):
        if idx > 0:
            time.sleep(0.6)
        try:
            r = session.get(url, headers=HEADERS_WEB, timeout=TIMEOUT_REQ)
            if r.status_code != 200:
                print(f"   ⚠️ Steam HTTP {r.status_code} en {url[:80]}", flush=True)
                continue
            html_chunk = r.json().get("results_html", "")
            if html_chunk:
                candidatos.extend(_parsear_steam_pagina(html_chunk, vistos_ids))
        except Exception as e:
            print(f"   ⚠️ Steam error: {e}", flush=True)
            continue

    candidatos.sort(key=lambda x: x["sort_key"], reverse=True)
    return candidatos[:25]


# ===================== 2b. MICROSOFT STORE PC AR (ARS) =====================
def _extraer_imagen_msstore(p):
    for key in ("boxArtUrl", "posterArtUrl", "iconUrl"):
        u = p.get(key)
        if isinstance(u, str) and u.startswith("http"):
            return u
    for img in p.get("images") or []:
        if not isinstance(img, dict):
            continue
        if img.get("imageType") in ("Poster", "BoxArt") and str(img.get("url", "")).startswith("http"):
            return img["url"]
    return None


def _extraer_imagen_displaycatalog(p):
    lp = (p.get("LocalizedProperties") or [{}])[0] or {}
    imgs = lp.get("Images") or []
    for pref in ("Poster", "BoxArt", "BrandedKeyArt", "TitledHeroArt", "SuperHeroArt"):
        for im in imgs:
            if not isinstance(im, dict):
                continue
            if im.get("ImagePurpose") == pref and im.get("Uri"):
                uri = str(im["Uri"])
                return f"https:{uri}" if uri.startswith("//") else uri
    return None


def escanear_msstore_pc(session, historial):
    candidatos = []
    vistos_ids = set()
    headers = {
        "User-Agent": HEADERS_WEB["User-Agent"],
        "Accept": "application/json",
    }

    for pg in range(1, 31):
        if pg > 1:
            time.sleep(0.3)
        url = (
            "https://apps.microsoft.com/api/Reco/GetComputedProductsList"
            f"?hl=es-ar&gl=AR&listName=Deal&mediaType=games&pgNo={pg}"
        )
        try:
            r = session.get(url, headers=headers, timeout=TIMEOUT_REQ)
            if r.status_code != 200:
                print(f"   ⚠️ Microsoft Store PC HTTP {r.status_code} en pág {pg}", flush=True)
                continue
            data = r.json() or {}
            prods = data.get("productsList") or []
        except Exception as e:
            print(f"   ⚠️ Microsoft Store PC error pág {pg}: {e}", flush=True)
            continue

        if not prods:
            break

        for p in prods:
            if not isinstance(p, dict):
                continue
            if not p.get("isGame"):
                continue
            pid_raw = str(p.get("productId") or "").strip()
            pid_up = pid_raw.upper()
            titulo = str(p.get("title") or "").strip()
            pub = str(p.get("publisherName") or "").strip()
            if not pid_up or not titulo or pid_up in vistos_ids:
                continue
            if (
                XBOX_EXCLUIR_RE.search(titulo)
                or STEAM_SHOVELWARE_RE.search(titulo)
                or MS_SHOVELWARE_TITULO_RE.search(titulo)
                or MS_SHOVELWARE_PUB_RE.search(pub)
            ):
                continue

            pi = p.get("priceInfo") or {}
            price_ars = float(pi.get("price") if pi.get("price") is not None else (p.get("price") or 0))
            msrp_ars = float(pi.get("msrp") or 0)
            if price_ars == 0 and msrp_ars == 0:
                continue

            off = round((1 - price_ars / msrp_ars) * 100) if (msrp_ars > price_ars >= 0) else 0
            if off == 0:
                badge = str(pi.get("badgeText") or "")
                m_b = re.search(r"(\d{1,3})\s*%", badge)
                if m_b:
                    off = int(m_b.group(1))

            avg_rating = float(p.get("averageRating") or 0.0)
            rating_count = _parsear_count_corto(p.get("ratingCountFormatted"))
            known_pub = bool(KNOWN_PUBLISHERS_RE.search(pub))
            es_aaa_saga = bool(AAA_FRANCHISES_RE.search(titulo))
            # Filtro estricto: SOLO publishers conocidos o sagas AAA (cero indies desconocidos)
            if rating_count >= 30 and avg_rating < 3.5:
                continue
            is_known = bool((known_pub or es_aaa_saga) and (rating_count == 0 or avg_rating >= 3.5))
            if not is_known:
                continue

            uid = f"GAME_MS_{pid_up}"
            prev_h = historial.get(uid)
            previo_ult = float(prev_h.get("ultimo", 0)) if isinstance(prev_h, dict) else 0.0
            baja_hist = round((1 - price_ars / previo_ult) * 100) if (previo_ult > price_ars > 0) else 0

            es_gratis = (price_ars == 0 and msrp_ars > 0 and off >= 99)
            es_bug = (
                0 < price_ars <= 1_500
                and (off >= 50 or (off >= 30 and rating_count >= 500))
            )
            es_oferton = ((off >= 75 if es_aaa_saga else off >= 80) and price_ars > 0)
            es_baja_hist = (baja_hist >= 45 and price_ars > 0)

            if not (es_gratis or es_bug or es_oferton or es_baja_hist):
                continue

            vistos_ids.add(pid_up)
            if es_gratis:
                etiqueta = "GRATIS 100% (PC)"
            elif es_bug:
                etiqueta = "BUG / REGALADO EN ARS (PC)"
            elif es_baja_hist and not es_oferton:
                etiqueta = f"BAJA -{baja_hist}% vs hist (PC)"
            elif es_aaa_saga and off < 80:
                etiqueta = f"AAA -{off}% (PC)"
            else:
                etiqueta = f"OFERTÓN -{off}% (PC)"

            candidatos.append({
                "uid": uid,
                "pid": pid_up,
                "tienda": "Microsoft Store AR",
                "titulo": titulo,
                "plataforma": "PC",
                "precio_num": round(price_ars, 2),
                "precio_txt": "GRATIS 100%" if es_gratis else f"{pesos_juego(price_ars)}" + (f" (-{off}%)" if off >= 5 else ""),
                "lista_txt": pesos_juego(msrp_ars) if msrp_ars > price_ars else "",
                "descuento": off,
                "es_gratis": es_gratis,
                "es_bug": es_bug,
                "etiqueta": etiqueta,
                "extra_linea": "",
                "link": f"https://www.xbox.com/es-AR/games/store/-/{pid_up}",
                "imagen": _extraer_imagen_msstore(p),
                "sort_key": (
                    1 if es_gratis else 0,
                    1 if es_bug else 0,
                    1 if es_aaa_saga else 0,
                    1 if off >= 90 else 0,
                    off,
                    round(avg_rating * 10),
                    rating_count,
                ),
            })

        if not data.get("hasMorePages"):
            break

    candidatos.sort(key=lambda x: x["sort_key"], reverse=True)
    return candidatos


def _obtener_plataforma_compra_ms(p):
    """Determina si un producto de DisplayCatalog es comprable en PC, PC / Xbox o solo Xbox consola."""
    buy_plats = set()
    for s in p.get("DisplaySkuAvailabilities") or []:
        for av in s.get("Availabilities") or []:
            actions = set(av.get("Actions") or [])
            if "Purchase" not in actions:
                continue
            for ap in ((av.get("Conditions") or {}).get("ClientConditions") or {}).get("AllowedPlatforms") or []:
                pn = ap.get("PlatformName")
                if pn:
                    buy_plats.add(pn)
    tiene_pc = "Windows.Desktop" in buy_plats
    tiene_xbox = "Windows.Xbox" in buy_plats
    if tiene_pc and tiene_xbox:
        return "PC / Xbox"
    if tiene_pc:
        return "PC"
    if tiene_xbox:
        return "Xbox"
    return "PC"


def _buscar_msstore_por_titulo(session, titulo_steam):
    clave_obj = _clave_juego(titulo_steam)
    if not clave_obj:
        return None
    base_q = re.sub(r"[®™©]", "", titulo_steam).split(":")[0].strip()
    palabras_q = base_q.split()
    queries = [base_q]
    if len(palabras_q) > 3:
        queries.append(" ".join(palabras_q[:3]))

    headers = {"User-Agent": HEADERS_WEB["User-Agent"], "Accept": "application/json"}
    match_ids = []
    prods = []
    for q_txt in queries:
        q = urllib.parse.quote(q_txt, safe="")
        url = (
            "https://displaycatalog.mp.microsoft.com/v7.0/productFamilies/Games/products"
            f"?market=AR&languages=es-AR&query={q}&top=12"
        )
        try:
            r = session.get(url, headers=headers, timeout=10)
            if r.status_code != 200:
                continue
            prods = (r.json() or {}).get("Products") or []
        except Exception:
            continue

        for p in prods:
            if not isinstance(p, dict):
                continue
            if "Game" not in str(p.get("ProductBSchema") or p.get("ProductKind") or "Game"):
                continue
            lp = (p.get("LocalizedProperties") or [{}])[0] or {}
            prod_title = str(lp.get("ProductTitle") or "").strip()
            if not prod_title or XBOX_EXCLUIR_RE.search(prod_title):
                continue
            if _clave_juego(prod_title) != clave_obj:
                continue
            pid_up = str(p.get("ProductId") or "").strip().upper()
            if pid_up and pid_up not in match_ids:
                match_ids.append(pid_up)
        if match_ids:
            break

    if not match_ids:
        return None

    # Consultar detalle real (bigIds) para conocer con exactitud si corre en PC o solo Xbox consola
    try:
        r_det = session.get(
            f"https://displaycatalog.mp.microsoft.com/v7.0/products?bigIds={','.join(match_ids[:5])}&market=AR&languages=es-AR",
            headers=headers,
            timeout=10,
        )
        det_prods = (r_det.json() or {}).get("Products") or [] if r_det.status_code == 200 else []
    except Exception:
        det_prods = []
    if not det_prods:
        det_prods = [p for p in prods if str(p.get("ProductId") or "").upper() in match_ids]

    mejor_pc = None
    mejor_xbox = None
    for p in det_prods:
        lp = (p.get("LocalizedProperties") or [{}])[0] or {}
        prod_title = str(lp.get("ProductTitle") or "").strip()
        pid_up = str(p.get("ProductId") or "").strip().upper()
        if not prod_title or not pid_up or XBOX_EXCLUIR_RE.search(prod_title):
            continue
        skus = p.get("DisplaySkuAvailabilities") or []
        if not skus:
            continue
        price_ars = None
        msrp_ars = 0.0
        for s in skus:
            for av in (s.get("Availabilities") or []):
                pr = ((av.get("OrderManagementData") or {}).get("Price") or {})
                if str(pr.get("CurrencyCode") or "").upper() != "ARS":
                    continue
                lp_val = pr.get("ListPrice")
                if lp_val is None:
                    continue
                v = float(lp_val)
                m_val = float(pr.get("MSRP") or 0)
                if v > 0 or (v == 0 and m_val > 0):
                    if price_ars is None or v < price_ars:
                        price_ars = v
                        msrp_ars = m_val
        if price_ars is None:
            continue
        plataforma = _obtener_plataforma_compra_ms(p)
        es_pc = "PC" in plataforma
        off = round((1 - price_ars / msrp_ars) * 100) if msrp_ars > price_ars >= 0 else 0
        cand = {
            "uid": f"GAME_MS_{pid_up}" if es_pc else f"GAME_XBOX_{pid_up}",
            "pid": pid_up,
            "tienda": "Microsoft Store AR" if es_pc else "Xbox Store AR",
            "titulo": prod_title,
            "plataforma": plataforma,
            "precio_num": round(price_ars, 2),
            "precio_txt": "GRATIS 100%" if (price_ars == 0 and msrp_ars > 0) else f"{pesos_juego(price_ars)}" + (f" (-{off}%)" if off >= 5 else ""),
            "lista_txt": pesos_juego(msrp_ars) if msrp_ars > price_ars else "",
            "descuento": off,
            "es_gratis": (price_ars == 0 and msrp_ars > 0 and off >= 99),
            "es_bug": (0 < price_ars <= 1_500 and off >= 50),
            "etiqueta": (
                f"GRATIS 100% ({plataforma})"
                if (price_ars == 0 and msrp_ars > 0)
                else (
                    f"BUG / REGALADO EN ARS ({plataforma})"
                    if (0 < price_ars <= 1_500 and off >= 50)
                    else (f"OFERTÓN -{off}% ({plataforma})" if off >= 5 else f"PRECIO REGIONAL AR ({plataforma})")
                )
            ),
            "extra_linea": "",
            "link": (
                f"https://www.xbox.com/es-AR/games/store/-/{pid_up}"
                if es_pc
                else f"https://www.xbox.com/es-AR/games/store/-/{pid_up}"
            ),
            "imagen": _extraer_imagen_displaycatalog(p),
            "sort_key": (1 if price_ars == 0 else 0, 1 if (0 < price_ars <= 1_500) else 0, 1 if off >= 90 else 0, off, -price_ars),
        }
        if es_pc:
            if mejor_pc is None or cand["precio_num"] < mejor_pc["precio_num"]:
                mejor_pc = cand
        else:
            if mejor_xbox is None or cand["precio_num"] < mejor_xbox["precio_num"]:
                mejor_xbox = cand
    return mejor_pc or mejor_xbox


def _anotar_linea(item, nota):
    if not nota:
        return
    extra = (item.get("extra_linea") or "").strip()
    if nota in extra:
        return
    item["extra_linea"] = f"{extra} | {nota}" if extra else nota


def comparar_y_filtrar_plataformas(session, epic_list, steam_list, msstore_list, xbox_list, dolar_ars):
    epic_final = list(epic_list)[:MAX_ALERTAS_EPIC]
    claves_epic = {_clave_juego(x["titulo"]) for x in epic_final if _clave_juego(x["titulo"])}

    # 1. Si Epic lo regala, descartar el mismo juego en el resto de tiendas
    ms_work = [x for x in msstore_list if _clave_juego(x["titulo"]) not in claves_epic]
    steam_work = [x for x in steam_list if _clave_juego(x["titulo"]) not in claves_epic]
    xbox_work = [x for x in xbox_list if _clave_juego(x["titulo"]) not in claves_epic]

    ms_by_pid = {str(x.get("pid") or "").upper(): x for x in ms_work if x.get("pid")}
    ms_by_clave = {}
    for x in ms_work:
        ck = _clave_juego(x["titulo"])
        if ck and (ck not in ms_by_clave or x["precio_num"] < ms_by_clave[ck]["precio_num"]):
            ms_by_clave[ck] = x

    # 2. Comparar SIEMPRE cada candidato de Steam (USD) vs Microsoft Store AR / Xbox Store AR (ARS)
    steam_filtrado = []
    ms_uids_en_lista = {x["uid"] for x in ms_work}
    ms_ganadores_uids = set()
    ms_perdedores_uids = set()
    for st in steam_work:
        if st.get("es_gratis"):
            steam_filtrado.append(st)
            continue
        ck = _clave_juego(st["titulo"])
        ms_match = ms_by_clave.get(ck) if ck else None
        if ms_match is None and msstore_list is not None:
            ms_match = _buscar_msstore_por_titulo(session, st["titulo"])
            time.sleep(0.15)
        if not ms_match or ms_match["precio_num"] <= 0:
            steam_filtrado.append(st)
            continue

        steam_usd = float(st["precio_num"])
        steam_ars_eq = steam_usd * dolar_ars
        ms_price = float(ms_match["precio_num"])
        es_pc_match = "PC" in str(ms_match.get("plataforma") or "")

        if not es_pc_match:
            # La versión barata en Xbox Store es SOLO consola: NO ocultamos la oferta de PC en Steam
            if ms_price < steam_ars_eq * 0.90:
                _anotar_linea(st, f"💡 En Xbox consola: {pesos_juego(ms_price)}")
            steam_filtrado.append(st)
            continue

        if ms_price <= steam_ars_eq * 1.05:
            # Microsoft Store / Xbox Play Anywhere (PC) es más barato o empatado -> gana MS Store AR
            nota = f"💡 Más barato que en Steam ({formatear_usd(steam_usd)} ≈ {pesos(steam_ars_eq)})"
            _anotar_linea(ms_match, nota)
            sk = ms_match.get("sort_key") or (0, 0, 0, 0, 0, 0)
            ms_match["sort_key"] = (max(sk[0], 0), max(sk[1], 1 if ms_price < steam_ars_eq * 0.85 else sk[1]), 1, max(sk[3], ms_match.get("descuento", 0)), sk[4] if len(sk) > 4 else 0, sk[5] if len(sk) > 5 else 0)
            ms_ganadores_uids.add(ms_match["uid"])
            if ms_match["uid"] not in ms_uids_en_lista:
                ms_work.append(ms_match)
                ms_uids_en_lista.add(ms_match["uid"])
                if ck:
                    ms_by_clave[ck] = ms_match
                if ms_match.get("pid"):
                    ms_by_pid[str(ms_match["pid"]).upper()] = ms_match
            print(f"   🔄 [MS < Steam] {st['titulo']}: MS {pesos_juego(ms_price)} vs Steam {formatear_usd(steam_usd)} (≈{pesos(steam_ars_eq)})", flush=True)
        elif steam_ars_eq < ms_price * 0.90:
            # Steam es claramente más barato -> gana Steam
            _anotar_linea(st, f"💡 Más barato que en MS Store ({pesos_juego(ms_price)})")
            ms_perdedores_uids.add(ms_match["uid"])
            steam_filtrado.append(st)
            print(f"   🔄 [Steam < MS] {st['titulo']}: Steam {formatear_usd(steam_usd)} (≈{pesos(steam_ars_eq)}) vs MS {pesos_juego(ms_price)}", flush=True)
        else:
            steam_filtrado.append(st)

    ms_work = [x for x in ms_work if x["uid"] not in ms_perdedores_uids]
    ms_by_pid = {str(x.get("pid") or "").upper(): x for x in ms_work if x.get("pid")}
    ms_by_clave = {}
    for x in ms_work:
        ck = _clave_juego(x["titulo"])
        if ck and (ck not in ms_by_clave or x["precio_num"] < ms_by_clave[ck]["precio_num"]):
            ms_by_clave[ck] = x

    # 3. Deduplicar Xbox Store AR vs Microsoft Store PC AR
    xbox_filtrado = []
    ms_descartar_uids = set()
    for xb in xbox_work:
        xpid = str(xb.get("pid") or xb.get("uid", "").replace("GAME_XBOX_", "")).upper()
        if xpid and xpid in ms_by_pid:
            ms_by_pid[xpid]["plataforma"] = "PC / Xbox"
            continue
        ck = _clave_juego(xb["titulo"])
        if ck and ck in ms_by_clave:
            ms_item = ms_by_clave[ck]
            if ms_item["precio_num"] <= xb["precio_num"]:
                continue
            ms_descartar_uids.add(ms_item["uid"])
            if "Más barato que en Steam" in (ms_item.get("extra_linea") or ""):
                m_note = re.search(r"💡 Más barato que en Steam \([^)]+\)", ms_item["extra_linea"])
                if m_note:
                    _anotar_linea(xb, m_note.group(0))
        xbox_filtrado.append(xb)

    ms_work = [x for x in ms_work if x["uid"] not in ms_descartar_uids]
    ms_work.sort(
        key=lambda x: (1 if x["uid"] in ms_ganadores_uids else 0, x.get("sort_key") or (0, 0, 0, 0, 0, 0)),
        reverse=True,
    )
    steam_filtrado.sort(key=lambda x: x.get("sort_key") or (0, 0, 0, 0), reverse=True)

    # Priorizar PC / Xbox (Play Anywhere) y topar exclusivos solo-consola en MAX_ALERTAS_XBOX_CONSOLA (3)
    xbox_filtrado.sort(
        key=lambda x: (1 if "PC" in str(x.get("plataforma") or "") else 0, x.get("sort_key") or (0, 0, 0, 0)),
        reverse=True,
    )
    xbox_final = []
    solo_consola_cnt = 0
    for xb in xbox_filtrado:
        es_solo_consola = "PC" not in str(xb.get("plataforma") or "")
        if es_solo_consola and solo_consola_cnt >= MAX_ALERTAS_XBOX_CONSOLA:
            continue
        if es_solo_consola:
            solo_consola_cnt += 1
        xbox_final.append(xb)
        if len(xbox_final) >= MAX_ALERTAS_XBOX:
            break

    return (
        epic_final,
        ms_work[:MAX_ALERTAS_MSSTORE],
        steam_filtrado[:MAX_ALERTAS_STEAM],
        xbox_final,
    )


# ===================== 3. MICROSOFT / XBOX STORE AR (ARS) =====================
def _mapear_plataforma_xbox(available_on):
    vals = {str(x).lower() for x in (available_on or [])}
    tiene_pc = any("pc" in v or "windows" in v for v in vals)
    tiene_xbox = any("xbox" in v for v in vals)
    if tiene_pc and tiene_xbox:
        return "PC / Xbox"
    if tiene_pc:
        return "PC"
    if tiene_xbox:
        return "Xbox"
    return "PC / Xbox"


def escanear_xbox(session, historial):
    candidatos = []
    vistos_ids = set()
    headers = {
        "User-Agent": HEADERS_WEB["User-Agent"],
        "ms-cv": "1.0",
        "Accept": "application/json",
    }

    for page in range(1, 13):
        if page > 1:
            time.sleep(0.6)
        url = f"https://emerald.xboxservices.com/xboxcomfd/browse?locale=es-ar&pageNumber={page}"
        try:
            r = session.get(url, headers=headers, timeout=TIMEOUT_REQ)
            if r.status_code != 200:
                print(f"   ⚠️ Xbox/MS HTTP {r.status_code} en pág {page}", flush=True)
                continue
            summaries = r.json().get("productSummaries") or []
        except Exception as e:
            print(f"   ⚠️ Xbox/MS error pág {page}: {e}", flush=True)
            continue

        for p in summaries:
            if not isinstance(p, dict):
                continue
            if str(p.get("productKind") or "") != "Game":
                continue
            pid = str(p.get("productId") or "").strip()
            titulo = str(p.get("title") or "").strip()
            if not pid or not titulo or pid in vistos_ids:
                continue
            if XBOX_EXCLUIR_RE.search(titulo):
                continue

            purchaseable = (p.get("specificPrices") or {}).get("purchaseable") or []
            if not purchaseable:
                continue
            p0 = purchaseable[0] or {}
            if str(p0.get("currency") or "").upper() != "ARS":
                continue

            list_p = p0.get("listPrice")
            msrp_p = p0.get("msrp")
            if list_p is None or msrp_p is None:
                continue
            price_ars = float(list_p)
            msrp_ars = float(msrp_p)
            off = round(float(p0.get("discountPercentage") or 0))
            if off == 0 and msrp_ars > price_ars > 0:
                off = round((1 - price_ars / msrp_ars) * 100)

            # Ignorar free-to-play permanentes
            if price_ars == 0 and msrp_ars == 0:
                continue

            rating_count = int(p.get("ratingCount") or 0)
            avg_rating = float(p.get("averageRating") or 0.0)
            pub_dev = f"{p.get('publisherName') or ''} {p.get('developerName') or ''}"
            known_pub = bool(KNOWN_PUBLISHERS_RE.search(pub_dev))
            es_aaa_saga = bool(AAA_FRANCHISES_RE.search(titulo))
            plataforma = _mapear_plataforma_xbox(p.get("availableOn"))
            es_solo_consola = "PC" not in plataforma

            if es_solo_consola:
                # Exclusivos solo de consola: únicamente los mejores y más populares
                is_known = bool((known_pub or es_aaa_saga) and rating_count >= 100 and avg_rating >= 4.0)
            else:
                if rating_count >= 30 and avg_rating < 3.5:
                    continue
                is_known = bool((known_pub or es_aaa_saga) and (rating_count == 0 or avg_rating >= 3.5))

            uid = f"GAME_XBOX_{pid}"
            prev_h = historial.get(uid)
            previo_ult = float(prev_h.get("ultimo", 0)) if isinstance(prev_h, dict) else 0.0
            baja_hist = round((1 - price_ars / previo_ult) * 100) if (previo_ult > price_ars > 0) else 0

            es_gratis = (price_ars == 0 and msrp_ars > 0 and off >= 99)
            es_bug = (
                is_known
                and 0 < price_ars <= 1_500
                and (off >= 50 or rating_count >= 250 or known_pub or es_aaa_saga)
            )
            es_oferton = is_known and (off >= 75 if es_aaa_saga else off >= 80) and price_ars > 0
            es_baja_hist = is_known and baja_hist >= 45 and price_ars > 0

            if not (is_known and (es_gratis or es_bug or es_oferton or es_baja_hist)):
                continue

            vistos_ids.add(pid)
            imgs = p.get("images") or {}
            foto = None
            for k_img in ("titledHeroArt", "boxArt", "poster", "superHeroArt"):
                u_img = (imgs.get(k_img) or {}).get("url")
                if isinstance(u_img, str) and u_img.startswith("http"):
                    foto = u_img
                    break

            if es_gratis:
                etiqueta = f"GRATIS 100% ({plataforma})"
            elif es_bug:
                etiqueta = f"BUG / REGALADO EN ARS ({plataforma})"
            elif es_baja_hist and not es_oferton:
                etiqueta = f"BAJA -{baja_hist}% vs hist ({plataforma})"
            elif es_aaa_saga and off < 80:
                etiqueta = f"AAA -{off}% ({plataforma})"
            else:
                etiqueta = f"OFERTÓN -{off}% ({plataforma})"

            candidatos.append({
                "uid": uid,
                "pid": pid.upper(),
                "tienda": "Xbox Store AR",
                "titulo": titulo,
                "plataforma": plataforma,
                "precio_num": round(price_ars, 2),
                "precio_txt": "GRATIS 100%" if es_gratis else f"{pesos_juego(price_ars)}" + (f" (-{off}%)" if off >= 5 else ""),
                "lista_txt": pesos_juego(msrp_ars) if msrp_ars > price_ars else "",
                "descuento": off,
                "es_gratis": es_gratis,
                "es_bug": es_bug,
                "etiqueta": etiqueta,
                "extra_linea": "",
                "link": f"https://www.xbox.com/es-AR/games/store/-/{pid}",
                "imagen": foto,
                "sort_key": (
                    1 if es_gratis else 0,
                    1 if es_bug else 0,
                    1 if es_aaa_saga else 0,
                    off,
                    round(avg_rating * 10),
                    rating_count,
                ),
            })

    candidatos.sort(key=lambda x: x["sort_key"], reverse=True)
    return candidatos


# ===================== MENSAJE Y ENVÍO =====================
def construir_mensaje(item):
    linea_lista = f"💸 Lista: <s>{html.escape(item['lista_txt'])}</s>\n" if item.get("lista_txt") else ""
    extra = f"{html.escape(item['extra_linea'])}\n" if item.get("extra_linea") else ""
    plat_txt = f" ({html.escape(item['plataforma'])})" if f"({item['plataforma'].lower()})" not in item["titulo"].lower() else ""
    if item.get("es_gratis"):
        header = f"🎁 <b>JUEGO GRATIS en {html.escape(item['tienda'])}</b>"
    else:
        header = f"🎮 <b>Oferta en {html.escape(item['tienda'])}</b>"
    return (
        f"{header}\n"
        f"📂 {html.escape(item['etiqueta'])}\n\n"
        f"📦 <b>{html.escape(item['titulo'])}</b>{plat_txt}\n"
        f"{linea_lista}"
        f"💰 <b>{html.escape(item['precio_txt'])}</b>\n"
        f"{extra}\n"
        f"🔗 <a href='{html.escape(item['link'], quote=True)}'>Ver en {html.escape(item['tienda'])}</a>"
    )


def enviar_alerta(item, dry_run=False):
    msg = construir_mensaje(item)
    if dry_run:
        resumen = re.sub(r"<[^>]+>", "", msg).replace("\n", " | ")[:220]
        print(f"   🧪 [DRY-RUN] {resumen}", flush=True)
        return True
    if TIENE_CORE and core is not None and hasattr(core, "enviar_telegram_seguro"):
        return bool(core.enviar_telegram_seguro(msg, foto=item.get("imagen")))
    print(msg, flush=True)
    return True


# ===================== 4. NINTENDO eSHOP AR (SOLO BUGS) =====================
def escanear_nintendo_bugs(session):
    """Solo bugs/regalados reales en ARS en Nintendo Switch (eShop AR vía Algolia)."""
    url = "https://U3B6GR4UA3-dsn.algolia.net/1/indexes/store_game_es_ar/query"
    headers = {
        "User-Agent": HEADERS_WEB["User-Agent"],
        "X-Algolia-Application-Id": "U3B6GR4UA3",
        "X-Algolia-API-Key": "a29c6927638bfd8cee23993e51e721c9",
        "Content-Type": "application/json",
    }
    payload = {
        "params": (
            "hitsPerPage=100"
            "&facetFilters=%5B%5B%22topLevelFilters%3AOfertas%22%5D%5D"
            "&numericFilters=price.finalPrice%3E0,price.finalPrice%3C%3D3000,price.percentOff%3E%3D75"
        )
    }
    try:
        r = session.post(url, headers=headers, json=payload, timeout=TIMEOUT_REQ)
        if r.status_code != 200:
            print(f"   ⚠️ Nintendo eShop AR HTTP {r.status_code}", flush=True)
            return []
        hits = (r.json() or {}).get("hits") or []
    except Exception as e:
        print(f"   ⚠️ Nintendo eShop AR error: {e}", flush=True)
        return []

    candidatos = []
    vistos_ids = set()
    for h in hits:
        if not isinstance(h, dict):
            continue
        if h.get("isOnlyDlc") or h.get("isUpgrade"):
            continue
        nsuid = str(h.get("nsuid") or "").strip()
        titulo = str(h.get("title") or "").strip()
        pub = str(h.get("softwarePublisher") or "").strip()
        if not nsuid or not titulo or nsuid in vistos_ids:
            continue
        if (
            XBOX_EXCLUIR_RE.search(titulo)
            or STEAM_SHOVELWARE_RE.search(titulo)
            or MS_SHOVELWARE_TITULO_RE.search(titulo)
            or MS_SHOVELWARE_PUB_RE.search(pub)
        ):
            continue

        pr = h.get("price") or {}
        price_ars = float(pr.get("finalPrice") or 0)
        reg_ars = float(pr.get("regPrice") or 0)
        off = round(float(pr.get("percentOff") or 0))
        if price_ars <= 0 or reg_ars <= price_ars:
            continue

        pop = h.get("popularityRank")
        pop_val = int(pop) if isinstance(pop, (int, float)) else 999999
        known_pub = bool(KNOWN_PUBLISHERS_RE.search(pub))
        es_bug_real = (
            (known_pub and price_ars <= 2_000 and off >= 75)
            or (known_pub and price_ars <= 3_000 and off >= 85 and pop_val <= 2000)
            or (price_ars <= 1_000 and off >= 90 and pop_val <= 1500)
        )
        if not es_bug_real:
            continue

        vistos_ids.add(nsuid)
        rel_url = str(h.get("url") or "").strip()
        link = f"https://www.nintendo.com{rel_url}" if rel_url.startswith("/") else (rel_url or "https://www.nintendo.com/es-ar/store/games/")
        prod_img = str(h.get("productImage") or "").strip().lstrip("/")
        foto = f"https://assets.nintendo.com/image/upload/f_auto/q_auto/w_600/{prod_img}" if prod_img else None

        candidatos.append({
            "uid": f"GAME_NSW_{nsuid}",
            "tienda": "Nintendo eShop AR",
            "titulo": titulo,
            "plataforma": "Switch",
            "precio_num": round(price_ars, 2),
            "precio_txt": f"{pesos_juego(price_ars)} (-{off}%)",
            "lista_txt": pesos_juego(reg_ars),
            "descuento": off,
            "es_gratis": False,
            "es_bug": True,
            "etiqueta": "BUG / REGALADO EN ARS (Switch)",
            "extra_linea": "",
            "link": link,
            "imagen": foto,
            "sort_key": (-1 if known_pub else 0, pop_val, -off, price_ars),
        })

    candidatos.sort(key=lambda x: x["sort_key"])
    return candidatos[:MAX_ALERTAS_NINTENDO_BUGS]


# ===================== 5. MÍNIMO HISTÓRICO (CHEAPSHARK) =====================
_cheapshark_bloqueado = False


def enriquecer_minimos_historicos_cheapshark(session, items, dolar_ars):
    """Marca '🏆 Mínimo histórico real' en PC (Steam / MS Store) vía CheapShark (fail-soft ante 429)."""
    global _cheapshark_bloqueado
    if _cheapshark_bloqueado or not items:
        return
    headers = {"User-Agent": "BotOfertasAR/1.0", "Accept": "application/json"}
    cache = {}
    for item in items:
        if _cheapshark_bloqueado:
            break
        if item.get("es_gratis"):
            continue
        if item.get("tienda") not in ("Steam", "Microsoft Store AR"):
            continue
        clave = _clave_juego(item["titulo"])
        if not clave:
            continue
        if clave not in cache:
            cache[clave] = None
            try:
                q_base = re.sub(r"[®™©]", "", item["titulo"]).split(":")[0].split(" - ")[0].strip()
                q = urllib.parse.quote(q_base, safe="")
                r = session.get(f"https://www.cheapshark.com/api/1.0/games?title={q}&limit=3", headers=headers, timeout=8)
                if r.status_code in (403, 429):
                    _cheapshark_bloqueado = True
                    print(f"   ℹ️ CheapShark bloqueado/rate-limited ({r.status_code}), omito mínimos históricos en esta corrida.", flush=True)
                    break
                if r.status_code == 200:
                    game_id = None
                    for g in (r.json() or []):
                        if _clave_juego(g.get("external") or "") == clave:
                            game_id = g.get("gameID")
                            break
                    if game_id:
                        time.sleep(0.35)
                        rg = session.get(f"https://www.cheapshark.com/api/1.0/games?id={game_id}", headers=headers, timeout=8)
                        if rg.status_code in (403, 429):
                            _cheapshark_bloqueado = True
                            break
                        if rg.status_code == 200:
                            cpe = ((rg.json() or {}).get("cheapestPriceEver") or {}).get("price")
                            if cpe is not None:
                                cache[clave] = float(cpe)
                time.sleep(0.35)
            except Exception:
                cache[clave] = None

        hist_usd = cache.get(clave)
        if not hist_usd or hist_usd <= 0:
            continue
        precio_usd_eq = float(item["precio_num"]) if item["tienda"] == "Steam" else (float(item["precio_num"]) / max(dolar_ars, 1.0))
        if precio_usd_eq <= hist_usd * 1.05:
            _anotar_linea(item, "🏆 Mínimo histórico real")


def main():
    parser = argparse.ArgumentParser(description="Scanner de juegos digitales AR (Epic / Microsoft Store PC / Steam / Xbox / Switch bugs)")
    parser.add_argument("--dry-run", action="store_true", help="Simula sin enviar Telegram ni guardar estado")
    parser.add_argument("--reset", action="store_true", help="Borra vistos_juegos.json e historial_juegos.json")
    parser.add_argument("--solo-tienda", default="", help="Filtrar tiendas separadas por coma: epic,msstore,steam,xbox,nintendo")
    args = parser.parse_args()

    filtro = {x.strip().lower() for x in args.solo_tienda.split(",") if x.strip()}
    if not filtro:
        filtro = {"epic", "msstore", "steam", "xbox", "nintendo"}

    if args.reset and not args.dry_run:
        for ruta in (ARCHIVO_VISTOS, ARCHIVO_HISTORIAL):
            if os.path.exists(ruta):
                os.remove(ruta)
        print("🧹 Estado de Juegos reiniciado.", flush=True)

    ahora = time.time()
    vistos_raw = cargar_json(ARCHIVO_VISTOS, {})
    vistos = {k: v for k, v in vistos_raw.items() if isinstance(v, dict) and v.get("exp", 0) > ahora}
    hist_raw = cargar_json(ARCHIVO_HISTORIAL, {})
    historial = {k: v for k, v in hist_raw.items() if isinstance(v, dict) and (ahora - v.get("ts", 0)) < TTL_HISTORIAL_SEG}

    inicio = time.time()
    total_env = 0
    print(f"🎮 Juegos Scanner iniciado | Tiendas: {', '.join(sorted(filtro))} | Modo={'DRY-RUN' if args.dry_run else 'REAL'}", flush=True)

    with requests.Session() as session:
        dolar_ars = obtener_dolar_referencia(session)
        print(f"💵 Dólar oficial ref (dolarapi.com): {pesos(dolar_ars)}", flush=True)

        epic_raw = escanear_epic(session) if "epic" in filtro else []
        ms_raw = escanear_msstore_pc(session, historial) if "msstore" in filtro else []
        steam_raw = escanear_steam(session) if "steam" in filtro else []
        xbox_raw = escanear_xbox(session, historial) if "xbox" in filtro else []
        nsw_raw = escanear_nintendo_bugs(session) if "nintendo" in filtro else []

        epic_f, ms_f, steam_f, xbox_f = comparar_y_filtrar_plataformas(
            session, epic_raw, steam_raw, ms_raw, xbox_raw, dolar_ars
        )

        # Marcar mínimos históricos reales (CheapShark) en finalistas PC
        enriquecer_minimos_historicos_cheapshark(session, ms_f + steam_f, dolar_ars)

        bloques = []
        if "epic" in filtro:
            bloques.append(("Epic Games", epic_f))
        if "msstore" in filtro or ms_f:
            bloques.append(("Microsoft Store AR", ms_f))
        if "steam" in filtro:
            bloques.append(("Steam AR", steam_f))
        if "xbox" in filtro:
            bloques.append(("Xbox Store AR", xbox_f))
        if "nintendo" in filtro:
            bloques.append(("Nintendo eShop AR (Bugs)", nsw_raw))

        for nombre_t, lista in bloques:
            env_t = 0
            for item in lista:
                uid = item["uid"]
                precio = float(item["precio_num"])
                prev_v = vistos.get(uid)
                en_cooldown = False
                if isinstance(prev_v, dict) and prev_v.get("exp", 0) > ahora:
                    prev_p = float(prev_v.get("precio", 0))
                    if item["es_gratis"] and prev_p > 0:
                        en_cooldown = False
                    elif prev_p == 0 and item["es_gratis"]:
                        en_cooldown = True
                    elif precio > prev_p * REAVISO_FACTOR:
                        en_cooldown = True

                if not en_cooldown:
                    if enviar_alerta(item, dry_run=args.dry_run):
                        env_t += 1
                        total_env += 1
                        if not args.dry_run:
                            vistos[uid] = {"exp": ahora + TTL_VISTOS_SEG, "precio": precio}
                        time.sleep(0.4)

                if not args.dry_run and precio > 0:
                    prev_h = historial.get(uid)
                    historial[uid] = {
                        "min": min(float(prev_h.get("min", precio)), precio) if isinstance(prev_h, dict) else precio,
                        "ultimo": precio,
                        "ts": ahora,
                    }
            print(f"· {nombre_t}: cand {len(lista)} | env {env_t}", flush=True)

    if not args.dry_run:
        guardar_json_atomico(ARCHIVO_VISTOS, vistos)
        guardar_json_atomico(ARCHIVO_HISTORIAL, historial)

    print(f"\n✅ Juegos finalizado en {round(time.time() - inicio, 1)}s. Alertas: {total_env}", flush=True)


if __name__ == "__main__":
    main()
