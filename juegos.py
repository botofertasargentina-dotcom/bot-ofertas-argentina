#!/usr/bin/env python3
"""
Scanner de juegos digitales para Argentina (PC / Multiplataforma):
- Epic Games Store: juegos 100% GRATIS semanales / diarios (sin placeholders Mystery Game)
- Steam AR (USD): 100% gratis temporales, ofertones >=80% OFF y joyas baratas en juegos conocidos y bien puntuados
- Microsoft / Xbox Store AR (ARS): 100% gratis temporales, bugs/regalados en pesos (<= $1.500 ARS) y ofertones >=80% OFF en juegos conocidos

Se conecta a core.enviar_telegram_seguro para mandar portada HD + bloque "Listo para X:" encadenado.
"""

import argparse
import html
import json
import os
import re
import time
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

MAX_ALERTAS_STEAM = 6
MAX_ALERTAS_XBOX = 6
MAX_ALERTAS_EPIC = 4

STEAM_SHOVELWARE_RE = re.compile(
    r"\b(?:hentai|waifu|furry|nsfw|porn|sex|boobs|clicker|mahjong|solitaire|"
    r"coloring\s+book|jigsaw|puzzle\s+hentai|anime\s+girls?|sexy\s+girls?)\b",
    re.IGNORECASE,
)

XBOX_EXCLUIR_RE = re.compile(
    r"\b(?:v-bucks|fc\s+points|cod\s+points|robux|monedas|season\s+pass|pase\s+de\s+batalla|"
    r"complemento|dlc|starter\s+pack|pack\s+de\s+inicio|paquete\s+de|add-on|"
    r"demo|trial|edici[oó]n\s+de\s+prueba|prueba\s+gratuita|soundtrack|banda\s+sonora|"
    r"artbook|upgrade|actualizaci[oó]n|moneda\s+virtual|silver|platinum|atoms|credits)\b",
    re.IGNORECASE,
)

KNOWN_PUBLISHERS_RE = re.compile(
    r"\b(?:rockstar|electronic\s+arts|ea\s+sports|ubisoft|capcom|square\s+enix|"
    r"bandai\s+namco|sega|bethesda|activision|blizzard|warner\s+bros|wb\s+games|"
    r"2k|take-two|cd\s+projekt|fromsoftware|sony|playstation|microsoft|"
    r"xbox\s+game\s+studios|larian|konami|remedy|focus\s+entertainment|devolver|"
    r"paradox|deep\s+silver|thq\s+nordic|krafton|kojima|505\s+games|atlus|"
    r"bioware|id\s+software|arkane|gearbox|frontier|expansive\s+worlds|avalanche|"
    r"capcom|netherrealm|insomniac|valve|team\s+cherry|re-logic|coffee\s+stain)\b",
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


def formatear_usd(valor):
    if valor <= 0:
        return "USD 0"
    return f"USD {valor:.2f}".replace(".", ",")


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
        valido = False
        etiqueta = ""
        score = 0

        if es_gratis and rev_count >= 150 and pos_pct >= 65:
            valido = True
            etiqueta = "GRATIS 100% (PC)"
            score = 950 + rev_count / 1000
        elif desc >= 80 and ((rev_count >= 2500 and pos_pct >= 80) or (rev_count >= 8000 and pos_pct >= 75)):
            valido = True
            etiqueta = f"OFERTÓN -{desc}%"
            score = 600 + desc * 2 + min(rev_count / 1000, 120)
        elif desc >= 75 and price_usd <= 5.0 and rev_count >= 10000 and pos_pct >= 85:
            valido = True
            etiqueta = f"JOYA -{desc}% (<= USD 5)"
            score = 520 + desc * 2 + min(rev_count / 1000, 120)

        if not valido:
            continue

        vistos_ids.add(appid)
        rev_str = f"{pos_pct}% positivas ({rev_count:,} reseñas)".replace(",", ".")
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
            "extra_linea": f"⭐ {rev_str}",
            "link": f"https://store.steampowered.com/app/{appid}/",
            "imagen": f"https://shared.fastly.steamstatic.com/store_item_assets/steam/apps/{appid}/header.jpg",
            "score": score,
            "sort_key": (1 if es_gratis else 0, desc, rev_count),
        })
    return items


def escanear_steam(session):
    candidatos = []
    vistos_ids = set()
    urls = [
        "https://store.steampowered.com/search/results/?query&start=0&count=50&maxprice=free&specials=1&category1=998&cc=ar&l=spanish&infinite=1",
    ] + [
        f"https://store.steampowered.com/search/results/?query&start={s}&count=50&specials=1&category1=998&filter=topsellers&cc=ar&l=spanish&infinite=1"
        for s in (0, 50, 100, 150)
    ]

    for idx, url in enumerate(urls):
        if idx > 0:
            time.sleep(0.7)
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
    return candidatos[:MAX_ALERTAS_STEAM]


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

    for page in range(1, 7):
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
            is_known = (rating_count >= 100 and avg_rating >= 3.6) or known_pub

            uid = f"GAME_XBOX_{pid}"
            prev_h = historial.get(uid)
            previo_ult = float(prev_h.get("ultimo", 0)) if isinstance(prev_h, dict) else 0.0
            baja_hist = round((1 - price_ars / previo_ult) * 100) if (previo_ult > price_ars > 0) else 0

            es_gratis = (price_ars == 0 and msrp_ars > 0 and off >= 99)
            es_bug = (
                is_known
                and 0 < price_ars <= 1_500
                and (off >= 50 or rating_count >= 250 or known_pub)
            )
            es_oferton = is_known and off >= 80 and price_ars > 0
            es_baja_hist = is_known and baja_hist >= 45 and price_ars > 0

            if not (is_known and (es_gratis or es_bug or es_oferton or es_baja_hist)):
                continue

            vistos_ids.add(pid)
            plataforma = _mapear_plataforma_xbox(p.get("availableOn"))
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
            else:
                etiqueta = f"OFERTÓN -{off}% ({plataforma})"

            rat_txt = f"⭐ {avg_rating:.1f}/5 ({rating_count} votos)" if rating_count > 0 else ""
            candidatos.append({
                "uid": uid,
                "tienda": "Xbox Store AR",
                "titulo": titulo,
                "plataforma": plataforma,
                "precio_num": round(price_ars),
                "precio_txt": "GRATIS 100%" if es_gratis else f"{pesos(price_ars)}" + (f" (-{off}%)" if off >= 5 else ""),
                "lista_txt": pesos(msrp_ars) if msrp_ars > price_ars else "",
                "descuento": off,
                "es_gratis": es_gratis,
                "es_bug": es_bug,
                "etiqueta": etiqueta,
                "extra_linea": rat_txt,
                "link": f"https://www.xbox.com/es-AR/games/store/-/{pid}",
                "imagen": foto,
                "sort_key": (1 if es_gratis else 0, 1 if es_bug else 0, off, rating_count),
            })

    candidatos.sort(key=lambda x: x["sort_key"], reverse=True)
    return candidatos[:MAX_ALERTAS_XBOX]


# ===================== MENSAJE Y ENVÍO =====================
def construir_mensaje(item):
    linea_lista = f"💸 Lista: <s>{html.escape(item['lista_txt'])}</s>\n" if item.get("lista_txt") else ""
    extra = f"{html.escape(item['extra_linea'])}\n" if item.get("extra_linea") else ""
    return (
        f"🎮 <b>Oferta en {html.escape(item['tienda'])}</b>\n"
        f"📂 {html.escape(item['etiqueta'])}\n\n"
        f"📦 <b>{html.escape(item['titulo'])}</b> ({html.escape(item['plataforma'])})\n"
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


def main():
    parser = argparse.ArgumentParser(description="Scanner de juegos digitales AR (Epic / Steam / Xbox Store)")
    parser.add_argument("--dry-run", action="store_true", help="Simula sin enviar Telegram ni guardar estado")
    parser.add_argument("--reset", action="store_true", help="Borra vistos_juegos.json e historial_juegos.json")
    parser.add_argument("--solo-tienda", default="", help="Filtrar tiendas separadas por coma: epic,steam,xbox")
    args = parser.parse_args()

    filtro = {x.strip().lower() for x in args.solo_tienda.split(",") if x.strip()}
    if not filtro:
        filtro = {"epic", "steam", "xbox"}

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
        bloques = []
        if "epic" in filtro:
            bloques.append(("Epic Games", escanear_epic(session)))
        if "steam" in filtro:
            bloques.append(("Steam AR", escanear_steam(session)))
        if "xbox" in filtro:
            bloques.append(("Xbox Store AR", escanear_xbox(session, historial)))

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
