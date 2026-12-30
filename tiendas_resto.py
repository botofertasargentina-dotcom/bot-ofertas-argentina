import argparse
import html
import re
import time
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
import tiendas as core

core.ARCHIVO_VISTOS = "vistos_resto.json"
core.ARCHIVO_HISTORIAL = "historial_resto.json"
core.ARCHIVO_TURNOS = "turnos_resto.json"
core.MINUTOS_MAXIMOS = 24
core.MAX_ALERTAS_POR_TIENDA = 15  # tope 15 (Rossetti, Rouge, Juleriaque, Shop Gallery, etc.)

TTL_RESTO = 2 * 24 * 3600  # 48 horas (2 días) sin repetir ofertas ya enviadas
MAX_ALERTAS_DIRECTO_POR_TIENDA = 15
TOPES_TOTAL_TIENDA_RESTO = {
    "rossetti": 5,
    "tascani": 2,
    "vallejo calzados": 2,
}
MAX_SOLO_TALLE_CHICO_POR_TIENDA = 3  # Máx 3 ofertas solo talle 34/34.5/35 por tienda
MAX_MELISSA_POR_CORRIDA = 1          # Máx 1 zapatilla/calzado Melissa por pasada

RUBROS_EXCLUIDOS_RESTO = {
    "electro",
    "bebidas_cafe",
    "accesorios",
    "bazar",
    "outdoor",
    "libreria",
    "varios",
}

# ── Config cazador de gangas Resto ────────────────────────────────────────────
PRECIO_MAX_ZAPA_NIKE = 65_000
PRECIO_MAX_ZAPA_TOP = 50_000
PRECIO_MAX_ZAPA_RESTO = 30_000
PRECIO_MAX_ZAPA_TOPPER = 25_000

DESC_MIN_ZAPA_TOP = 60          # adidas, nike, puma, under armour, vans, salomon
DESC_MIN_ZAPA_RESTO = 60        # asics, new balance, reebok, mizuno, saucony, fila, etc.
DESC_MIN_ZAPA_TOPPER = 65
DESC_MIN_MARCA_COMUN = 75       # marcas genéricas de zapatería (Claris, etc.)
DESC_MIN_SANDALIA_ZUECO = 80    # zuecos, ojotas, sandalias, pantuflas
DESC_MIN_BOTIN = 66             # >65% OFF
DESC_MIN_ACCESORIO = 80
DESC_MIN_KIDS = 75

EXCLUSIONES_SIEMPRE = (
    "lunchera", "cartuchera", "pistola de agua", "water gun",
)

ACCESORIOS_RUIDO = (
    "gorra", "visera", "piluso", "medias ", "soquete", "muñequera",
    "vincha", "cordon", "cordones", "plantilla", "llavero", "botella",
)

SANDALIA_ZUECO_RUIDO = (
    "zueco", "zuecos", "ojota", "ojotas", "chancleta", "sandalia",
    "pantufla", "chinela", "slide", "mula", "alpargata",
)

NO_ES_ZAPATILLA = (
    "chancleta", "ojota", "sandalia", "alpargata", "pantufla", "chinela",
    "zueco", "slide", "mula", "botin", "botín", "botineta", "bota ", "borcego",
    "bolso", "mochila", "limpiador", "cleaner", "spray", "cepillo",
    "impermeabilizante", "desodorante", "plantilla", "cordon", "cordones",
    "media ", "medias ", "soquete", "funda",
)

ES_KIDS = (
    "kids", "kid ", "kid-", "niño", "niña", "nino", "nina", "nene", "nena",
    "infantil", "bebe", "bebé", "toddler", "junior", "-jr", " jr", "youth",
    "crianca", "criança", "preescolar", "colegial",
)

MARCAS_TOP_DEPORTE = (
    "adidas", "nike", "puma", "under armour", "vans", "salomon",
)

MARCAS_RESTO_DEPORTE = (
    "asics", "reebok", "new balance", "fila", "converse",
    "mizuno", "saucony", "olympikus", "kappa", "le coq", "umbro",
    "diadora", "jordan", "skechers", "dc shoes", "lotto",
)

TODAS_MARCAS_DEPORTE = MARCAS_TOP_DEPORTE + MARCAS_RESTO_DEPORTE + ("topper",)

_dedup_lock = threading.Lock()
_enviados_resto = set()
_melissa_enviadas = 0
_enviadas_por_tienda_resto = {}


def _limpiar_html(texto: str) -> str:
    return re.sub(r"<[^>]+>", " ", texto or "").strip()


def _normalizar(texto: str) -> str:
    t = _limpiar_html(texto).replace("📦", "").strip()
    return re.sub(r"\s+", " ", t.lower()).strip()


def _tiene_marca(texto: str, marcas) -> bool:
    """Match por palabra exacta para que 'fila' no matchee 'filan'."""
    t = (texto or "").lower()
    return any(re.search(rf"\b{re.escape(m)}\b", t) for m in marcas)


def _extraer_titulo_y_precio(txt: str):
    """Extrae título del producto, precio de oferta y el mayor % de descuento."""
    lineas = [l.strip() for l in _limpiar_html(txt).splitlines() if l.strip()]
    titulo = ""
    precios = []
    for l in lineas[1:8]:
        l_limpia = l.replace("📦", "").strip()
        if (
            not titulo
            and "$" not in l_limpia
            and "http" not in l_limpia
            and not l_limpia.lower().startswith(("talles", "📂", "📏", "💸", "💰"))
            and len(l_limpia) >= 6
        ):
            titulo = l_limpia
        for m in re.findall(r"\$([\d\.]+)", l):
            val = int(m.replace(".", ""))
            if val >= 1000:
                precios.append(val)
    if not titulo and lineas:
        titulo = lineas[0].replace("📦", "").strip()
    precio_actual = min(precios) if precios else 0
    descs = [int(d) for d in re.findall(r"-(\d{1,2})%", txt)]
    descuento = max(descs) if descs else 0
    return titulo, precio_actual, descuento


def _extraer_talle_sku(sku: dict) -> str:
    INVALIDOS = {"0", "00", "u", "unico", "único", "s/t", "st", "sin talle", "n/a", "na", "no aplica", "-"}
    for clave in ("Talle", "talle", "Tamaño", "Size", "size"):
        vals = sku.get(clave)
        if isinstance(vals, list) and vals:
            v = vals[0]
            if isinstance(v, dict):
                return ""
            res = str(v).strip()
            return "" if res.lower() in INVALIDOS else res
        if isinstance(vals, str) and vals.strip():
            res = vals.strip()
            return "" if res.lower() in INVALIDOS else res
    name = (sku.get("name") or sku.get("nameComplete") or "").strip()
    m = re.search(r"\b(\d{2}(?:[.,]5)?)\b", name)
    if not m:
        return ""
    res = m.group(1).replace(",", ".")
    return "" if res.lower() in INVALIDOS else res


def _es_solo_talles_ninos(talles: list[str]) -> bool:
    nums = []
    for t in talles:
        m = re.match(r"^(\d{2})(?:\.\d)?$", t.strip())
        if m:
            nums.append(int(m.group(1)))
    return bool(nums) and max(nums) <= 34


def _es_solo_talles_chicos_35(talles: list[str]) -> bool:
    """True si todos los talles numéricos disponibles son <= 35.5 (ej. 34, 34.5, 35)."""
    nums = []
    for t in talles:
        m = re.match(r"^(\d{2}(?:[.,]5)?)$", t.strip())
        if m:
            val = float(m.group(1).replace(",", "."))
            if 20 <= val <= 49:
                nums.append(val)
    return bool(nums) and max(nums) <= 35.5


def _pasa_filtros_resto(txt: str):
    t_norm = _normalizar(txt)
    titulo, precio, desc = _extraer_titulo_y_precio(txt)
    tit_norm = _normalizar(titulo)

    # 1) Exclusiones directas de juguetería
    if any(p in t_norm for p in EXCLUSIONES_SIEMPRE):
        return False, "excluido_jugueteria"

    # 2) Accesorios de ruido (gorras, medias, etc.): solo si es ganga absurda (>=80%)
    if any(p in tit_norm for p in ACCESORIOS_RUIDO) and desc and desc < DESC_MIN_ACCESORIO:
        return False, f"accesorio_desc_bajo({desc}%)"

    # 3) Zuecos, ojotas, sandalias, pantuflas: exigir >= 80% OFF
    if any(p in tit_norm for p in SANDALIA_ZUECO_RUIDO) and desc and desc < DESC_MIN_SANDALIA_ZUECO:
        return False, f"zueco_sandalia_desc_bajo({desc}%)"

    # 4) Botines (no botinetas): recién a partir de 65%
    if ("botin" in tit_norm or "botín" in tit_norm) and "botineta" not in tit_norm and desc and desc < DESC_MIN_BOTIN:
        return False, f"botin_desc_bajo({desc}%)"

    # 5) Paletas de pádel / raquetas de tenis: solo líneas Pro o ganga extrema en recreativas/iniciación
    es_pal_raq = bool(re.search(r"\b(?:paleta|pala)\b.*\bpadel\b|\braqueta\b.*\btenis\b", tit_norm))
    if es_pal_raq:
        if core.EXCLUIR_PALETA_RAQUETA_RE.search(tit_norm):
            return False, "paleta_raqueta_accesorio_o_jr"
        es_rec_ini = bool(
            core.RAQUETA_RECREATIVA_ALUMINIO_RE.search(tit_norm)
            or core.PALETA_INICIACION_FIBRA_RE.search(tit_norm)
        )
        if es_rec_ini:
            if not (desc >= 75 and precio <= 55_000):
                return False, f"paleta_raqueta_recreativa({desc}%/${precio})"
        else:
            es_target_pr = bool(core.detectar_paleta_raqueta_target(titulo, precio))
            es_marca_pr = bool(core.MARCAS_PADEL_TOP_RE.search(tit_norm) or core.MARCAS_TENIS_TOP_RE.search(tit_norm))
            if not (es_target_pr or (es_marca_pr and desc >= 65)):
                return False, f"paleta_raqueta_no_ganga({desc}%)"

    # 6) Si es explícitamente infantil (o Melissa Inf/Bb/Mini), exigir descuento mucho más alto o bloquear
    if re.search(r"\bmelissa\b.*\b(?:inf|bb)\b|\bmini\s+melissa\b", tit_norm):
        return False, "melissa_kids_inf"
    if any(k in tit_norm for k in ES_KIDS) and desc and desc < DESC_MIN_KIDS:
        return False, f"kids_desc_bajo({desc}%)"

    # 7) Si es tienda de deportes/calzado (excepto Style Store) y NO es marca deportiva conocida, exigir >=75% OFF
    if (
        "deportes" in t_norm
        and "style store" not in t_norm
        and not es_pal_raq
        and not _tiene_marca(tit_norm, TODAS_MARCAS_DEPORTE)
    ):
        if desc and desc < DESC_MIN_MARCA_COMUN:
            return False, f"marca_comun_desc_bajo({desc}%)"

    # 8) Perfumes: exigir estrictamente >50% OFF (salvo baja extra sobre descuento previo)
    if "perfumeria" in t_norm and "baja extra sobre descuento" not in t_norm:
        abajos = [int(d) for d in re.findall(r"(\d{1,2})%\s*abajo", t_norm)]
        pct_eff = max([desc] + abajos) if abajos else desc
        if pct_eff > 0 and pct_eff <= 50:
            return False, f"perfume_desc_bajo({pct_eff}%)"

    # 9) Cortadoras de pelo / trimmers no-top (Wmark, Kemei, VGR, etc.): bloquear lista inflada sin comp real >=45%
    if any(w in tit_norm for w in core.PALABRAS_TRIMMERS):
        if not any(m in tit_norm for m in core.MARCAS_TRIMMER_TOP):
            abajos_tr = [int(d) for d in re.findall(r"(\d{1,2})%\s*abajo", t_norm)]
            comp_ok = bool(abajos_tr and max(abajos_tr) >= 45)
            liq_ok = bool(precio > 0 and precio <= 18_000 and desc >= 85)
            if not (comp_ok or liq_ok):
                return False, f"trimmer_no_top_inflado({desc}%/${precio})"

    return True, "ok"


def parchear_filtros_resto():
    orig_enviar = core.enviar_telegram_seguro

    def enviar_filtrado(mensaje, *args, **kwargs):
        global _melissa_enviadas
        txt = mensaje if isinstance(mensaje, str) else str(mensaje)

        ok, motivo = _pasa_filtros_resto(txt)
        if not ok:
            titulo, precio, _ = _extraer_titulo_y_precio(txt)
            print(f"   🚫 Filtrado Resto [{motivo}]: {titulo[:55]} | ${precio}", flush=True)
            return False

        titulo, precio, _ = _extraer_titulo_y_precio(txt)
        es_melissa = bool(re.search(r"\bmelissa\b", titulo, re.IGNORECASE))
        txt_limpio_low = _limpiar_html(txt).lower()
        tienda_cap = next((k for k in TOPES_TOTAL_TIENDA_RESTO if k in txt_limpio_low), None)
        clave = (_normalizar(titulo), precio)
        if titulo and precio:
            with _dedup_lock:
                if es_melissa and _melissa_enviadas >= MAX_MELISSA_POR_CORRIDA:
                    print(f"   🚫 Melissa omitida (máx {MAX_MELISSA_POR_CORRIDA}/corrida): {titulo[:50]}", flush=True)
                    return False
                if tienda_cap and _enviadas_por_tienda_resto.get(tienda_cap, 0) >= TOPES_TOTAL_TIENDA_RESTO[tienda_cap]:
                    print(
                        f"   🚫 {tienda_cap.title()} omitida (tope total {TOPES_TOTAL_TIENDA_RESTO[tienda_cap]}/corrida): {titulo[:50]}",
                        flush=True,
                    )
                    return False
                if clave in _enviados_resto:
                    print(f"   ⏭️ Duplicado omitido: {titulo[:55]} | ${precio}", flush=True)
                    return False
                _enviados_resto.add(clave)
                if es_melissa:
                    _melissa_enviadas += 1
                if tienda_cap:
                    _enviadas_por_tienda_resto[tienda_cap] = _enviadas_por_tienda_resto.get(tienda_cap, 0) + 1

        res = orig_enviar(mensaje, *args, **kwargs)
        if res is False:
            with _dedup_lock:
                if es_melissa:
                    _melissa_enviadas = max(0, _melissa_enviadas - 1)
                if tienda_cap:
                    _enviadas_por_tienda_resto[tienda_cap] = max(0, _enviadas_por_tienda_resto.get(tienda_cap, 0) - 1)
        return res

    core.enviar_telegram_seguro = enviar_filtrado


def escanear_gangas_deportes(tiendas_deporte, vistos):
    """Barrido directo VTEX ordenado por mejor descuento y menor precio (máx 15 por tienda)."""
    import requests

    sess = requests.Session()
    sess.headers.update({"User-Agent": "Mozilla/5.0"})
    enviadas = 0

    consultas = [
        ("zapatilla", "OrderByPriceASC", 3),
        ("zapatilla", "OrderByBestDiscountDESC", 3),
        ("botin", "OrderByBestDiscountDESC", 2),
        ("paleta padel", "OrderByBestDiscountDESC", 1),
        ("raqueta tenis", "OrderByBestDiscountDESC", 1),
    ]

    print("\n👟 === BARRIDO DIRECTO ZAPATILLAS / BOTINES ===", flush=True)
    for t in tiendas_deporte:
        base = (t.get("url") or "").rstrip("/")
        nom = t["nombre"]
        prefijo = nom.upper().replace(" ", "")
        if not base:
            continue
        env_t = 0
        env_chico = 0
        prods_t = 0
        limite_tienda_dir = int(t.get("max_alertas") or MAX_ALERTAS_DIRECTO_POR_TIENDA)
        vistos_prod = set()
        candidatos_t = []

        for q, orden, paginas in consultas:
            items = []
            for pg in range(paginas):
                f_idx = pg * 50
                t_idx = f_idx + 49
                try:
                    url = f"{base}/api/catalog_system/pub/products/search/?ft={q}&O={orden}&_from={f_idx}&_to={t_idx}"
                    r = sess.get(url, timeout=12)
                    if r.status_code not in (200, 206):
                        break
                    lote = r.json() if r.text.strip().startswith("[") else []
                except Exception:
                    break
                if not lote:
                    break
                items.extend(lote)
                if len(lote) < 50:
                    break

            for p in items:
                if not isinstance(p, dict):
                    continue
                link_check = p.get("link") or ""
                if not link_check or link_check in vistos_prod:
                    continue
                vistos_prod.add(link_check)
                prods_t += 1

                prod_id = str(p.get("productId") or "").strip()
                nombre_prod = (p.get("productName") or "").strip()
                link = link_check
                n_low = nombre_prod.lower()
                n_norm = core.normalizar_texto(nombre_prod)
                link_low = link.lower()
                brand_low = (p.get("brand") or "").lower()
                if not nombre_prod:
                    continue

                if any(k in n_low or k in link_low for k in ES_KIDS):
                    continue

                mejor = None
                talles_disp = set()
                for sku in p.get("items") or []:
                    if not isinstance(sku, dict):
                        continue
                    talle = _extraer_talle_sku(sku)
                    for seller in sku.get("sellers") or []:
                        if not isinstance(seller, dict):
                            continue
                        co = seller.get("commertialOffer") or {}
                        stock = co.get("AvailableQuantity") or 0
                        price = float(co.get("Price") or 0)
                        list_price = float(co.get("ListPrice") or 0)
                        if stock > 0 and price > 0:
                            if talle:
                                talles_disp.add(str(talle))
                            if mejor is None or price < mejor[0]:
                                img = ""
                                imgs = sku.get("images") or []
                                if imgs and isinstance(imgs[0], dict):
                                    img = imgs[0].get("imageUrl") or ""
                                mejor = (price, list_price, img)
                if not mejor:
                    continue

                price, list_price, img = mejor
                desc = int(round((1 - price / list_price) * 100)) if list_price > price else 0
                talles_ordenados = sorted(talles_disp)

                if _es_solo_talles_ninos(talles_ordenados) and desc < DESC_MIN_KIDS:
                    continue

                texto_marca = f"{n_low} {brand_low}"
                es_paleta_padel = bool(re.search(r"\b(?:paleta|pala)\b", n_norm) and re.search(r"\bpadel\b", n_norm))
                es_raqueta_tenis = bool(re.search(r"\braqueta\b", n_norm) and re.search(r"\btenis\b", n_norm))
                es_botin = ("botin" in n_low or "botín" in n_low) and "botineta" not in n_low
                es_nike = _tiene_marca(texto_marca, ("nike",))
                es_marca_top = _tiene_marca(texto_marca, MARCAS_TOP_DEPORTE)
                es_topper = _tiene_marca(texto_marca, ("topper",))
                es_marca_resto = _tiene_marca(texto_marca, MARCAS_RESTO_DEPORTE)

                motivo_ok = None
                prio = 9
                if es_paleta_padel or es_raqueta_tenis:
                    if not core.EXCLUIR_PALETA_RAQUETA_RE.search(n_norm):
                        es_rec_ini = bool(
                            core.RAQUETA_RECREATIVA_ALUMINIO_RE.search(n_norm)
                            or core.PALETA_INICIACION_FIBRA_RE.search(n_norm)
                        )
                        if es_rec_ini:
                            if desc >= 75 and price <= 55_000:
                                tipo_pr = "PALETA PÁDEL" if es_paleta_padel else "RAQUETA TENIS"
                                motivo_ok = f"{tipo_pr} -{desc}%"
                                prio = 2
                        else:
                            target_pr = core.detectar_paleta_raqueta_target(nombre_prod, price)
                            if target_pr:
                                motivo_ok = target_pr
                                prio = 1
                            elif desc >= 65 and (
                                (es_paleta_padel and core.MARCAS_PADEL_TOP_RE.search(texto_marca))
                                or (es_raqueta_tenis and core.MARCAS_TENIS_TOP_RE.search(texto_marca))
                            ):
                                tipo_pr = "PALETA PÁDEL" if es_paleta_padel else "RAQUETA TENIS"
                                motivo_ok = f"{tipo_pr} -{desc}%"
                                prio = 2
                elif es_botin:
                    if desc >= DESC_MIN_BOTIN:
                        motivo_ok = f"BOTÍN -{desc}%"
                        prio = 4
                else:
                    es_zapa_valida = (
                        "zapatilla" in n_low
                        and not any(x in n_low for x in NO_ES_ZAPATILLA)
                    )
                    if es_zapa_valida:
                        if es_nike and price < PRECIO_MAX_ZAPA_NIKE:
                            motivo_ok = f"NIKE -{desc}%" if desc > 0 else "NIKE"
                            prio = 0
                        elif es_marca_top and price < PRECIO_MAX_ZAPA_TOP:
                            motivo_ok = f"ZAPA TOP -{desc}%" if desc > 0 else "ZAPA TOP"
                            prio = 1
                        elif es_marca_top and desc >= DESC_MIN_ZAPA_TOP and (price <= 100_000 or desc >= 70):
                            motivo_ok = f"ZAPA TOP -{desc}%"
                            prio = 1
                        elif es_marca_resto and price <= 100_000 and (price < PRECIO_MAX_ZAPA_RESTO or desc >= DESC_MIN_ZAPA_RESTO):
                            motivo_ok = f"ZAPA -{desc}%" if desc > 0 else "ZAPA"
                            prio = 2
                        elif es_topper and (price < PRECIO_MAX_ZAPA_TOPPER or desc >= DESC_MIN_ZAPA_TOPPER):
                            motivo_ok = f"ZAPA TOPPER -{desc}%" if desc > 0 else "ZAPA TOPPER"
                            prio = 3

                if not motivo_ok:
                    continue
                # Rossetti: marcas top/raquetas/paletas/ofertones >=70%; Topper/Fila/Reebok solo <= $30k (máx 1)
                if t.get("nombre", "").strip().lower() == "rossetti":
                    _es_tfr = bool(re.search(r"\b(topper|fila|reebok)\b", texto_marca))
                    if _es_tfr:
                        if price > 30_000:
                            continue
                    elif not (es_nike or es_marca_top or es_paleta_padel or es_raqueta_tenis or desc >= 70):
                        continue

                clave_visto = f"deporte_directo::{link}"
                previo = vistos.get(clave_visto)
                if isinstance(previo, dict):
                    if previo.get("exp", 0) > time.time() and price > previo.get("precio", 0) * 0.95:
                        continue
                elif isinstance(previo, (int, float)) and (time.time() - previo) < TTL_RESTO:
                    continue

                es_raq_pal = es_paleta_padel or es_raqueta_tenis
                solo_chico = _es_solo_talles_chicos_35(talles_ordenados) if not es_raq_pal else False
                candidatos_t.append((
                    solo_chico, prio, desc, price, list_price, img, nombre_prod, link,
                    [] if es_raq_pal else talles_ordenados, motivo_ok, clave_visto, prod_id, es_raq_pal,
                ))

        # Priorizar talles >= 36 sobre solo 34/34.5/35, luego marcas top a bajo precio + buen descuento
        candidatos_t.sort(key=lambda x: (1 if x[0] else 0, x[1], -1 if x[2] >= 65 else 0, x[3], -x[2]))
        if hasattr(core, "mezclar_top_por_tier"):
            candidatos_t = core.mezclar_top_por_tier(
                candidatos_t,
                limite_tienda_dir,
                tier_fn=lambda x: (1 if x[0] else 0, x[1], -1 if x[2] >= 65 else 0),
            )
        env_tfr_rossetti = 0
        _es_rossetti = nom.strip().lower() == "rossetti"
        for solo_chico, prio, desc, price, list_price, img, nombre_prod, link, talles_ordenados, motivo_ok, clave_visto, prod_id, es_raq_pal in candidatos_t:
            if env_t >= limite_tienda_dir:
                break
            if solo_chico and env_chico >= MAX_SOLO_TALLE_CHICO_POR_TIENDA:
                continue
            _cand_tfr = _es_rossetti and bool(re.search(r"\b(topper|fila|reebok)\b", nombre_prod.lower()))
            if _cand_tfr and env_tfr_rossetti >= 1:
                continue

            lista_num = f"${list_price:,.0f}".replace(",", ".")
            if list_price > price and desc > 0:
                lista_txt = f" (lista {lista_num}, -{desc}%)"
            elif list_price > price:
                lista_txt = f" (lista {lista_num})"
            else:
                lista_txt = ""
            precio_txt = f"${price:,.0f}".replace(",", ".")
            talles_txt = f"\nTalles: {', '.join(talles_ordenados[:12])}" if (talles_ordenados and not es_raq_pal) else ""
            emoji_al = "🎾" if es_raq_pal else "👟"
            msg = (
                f"{emoji_al} <b>[{html.escape(motivo_ok)}] {html.escape(nom)}</b>\n"
                f"{html.escape(nombre_prod)}\n"
                f"<b>{precio_txt}</b>{lista_txt}{talles_txt}\n"
                f"{html.escape(link)}"
            )
            try:
                ok = core.enviar_telegram_seguro(msg, img) if img else core.enviar_telegram_seguro(msg)
                if ok is not False:
                    reg = {"exp": time.time() + TTL_RESTO, "ts": time.time(), "precio": price}
                    vistos[clave_visto] = dict(reg)
                    if prod_id:
                        vistos[f"{prefijo}_{prod_id}"] = dict(reg)
                    env_t += 1
                    if _cand_tfr:
                        env_tfr_rossetti += 1
                    if solo_chico:
                        env_chico += 1
                    enviadas += 1
                    print(f"   👟 ENVIADA [{motivo_ok}] ({nom}): {nombre_prod[:50]} | {precio_txt}{lista_txt}", flush=True)
            except Exception as e:
                print(f"   ⚠️ Error enviando {nombre_prod[:35]}: {e}", flush=True)

        if prods_t > 0:
            print(f"   · {nom}: {prods_t} prods | env {env_t} (solo <=35: {env_chico})", flush=True)

    print(f"👟 === FIN BARRIDO DIRECTO DEPORTES: {enviadas} enviadas ===\n", flush=True)
    return enviadas


def main():
    parser = argparse.ArgumentParser(description="Scanner VTEX - Tiendas Deportes / Perfumería / Juguetería")
    parser.add_argument("--reset", action="store_true", help="Borra vistos e historial de Resto")
    args = parser.parse_args()

    if args.reset:
        core.resetear_archivos_estado()
        print("🧹 Estado de Resto reiniciado.", flush=True)

    parchear_filtros_resto()

    tiendas_activas = [
        t for t in core.TIENDAS_VTEX
        if t.get("escanear", True) and t["rubro"] not in RUBROS_EXCLUIDOS_RESTO
    ]
    tiendas_deporte = [t for t in tiendas_activas if t.get("rubro") == "deportes"]
    print(f"🛍️ Resto Scanner ({len(tiendas_activas)} tiendas activas)", flush=True)

    vistos = core.limpiar_vistos_expirados(core.cargar_json(core.ARCHIVO_VISTOS, {}))
    historial = core.limpiar_historial_viejo(core.cargar_json(core.ARCHIVO_HISTORIAL, {}))
    turnos = core.cargar_json(core.ARCHIVO_TURNOS, {})

    inicio = time.time()
    core._deadline = inicio + core.MINUTOS_MAXIMOS * 60
    core._fallos_dominio.clear()
    core._enviados_titulo_precio.clear()
    _enviados_resto.clear()
    global _melissa_enviadas
    _melissa_enviadas = 0
    _enviadas_por_tienda_resto.clear()

    alertas_totales = 0
    alertas_totales += escanear_gangas_deportes(tiendas_deporte, vistos)

    resultados = []
    with ThreadPoolExecutor(max_workers=core.MAX_WORKERS_TIENDAS) as t_exec, \
         ThreadPoolExecutor(max_workers=core.MAX_WORKERS_COMPETENCIA) as c_exec:
        futuros = {
            t_exec.submit(core.escanear_una_tienda, t, c_exec, vistos, historial, turnos): t["nombre"]
            for t in tiendas_activas
        }
        for fut in as_completed(futuros):
            nom_t = futuros[fut]
            try:
                cnt, nom, rev = fut.result()
                alertas_totales += cnt
                resultados.append((nom, cnt, rev))
            except Exception as e:
                print(f"   ⚠️ Error en {nom_t}: {e}", flush=True)
                resultados.append((nom_t, 0, 0))
            core.checkpoint(vistos, historial)

    core.guardar_json_atomico(core.ARCHIVO_VISTOS, vistos)
    core.guardar_json_atomico(core.ARCHIVO_HISTORIAL, historial)
    core.guardar_json_atomico(core.ARCHIVO_TURNOS, turnos)

    sin_alertas = sorted(n for n, cnt, rev in resultados if cnt == 0 and rev > 0)
    sin_lectura = sorted(n for n, cnt, rev in resultados if rev == 0)
    if sin_alertas:
        print(f"\n📋 Resto sin alertas: {', '.join(sin_alertas)}", flush=True)
    if sin_lectura:
        print(f"🚫 0 productos revisados (403, error o sin tiempo): {', '.join(sin_lectura)}", flush=True)
    print(f"\n✅ Resto finalizado en {round(time.time() - inicio, 1)}s. Alertas: {alertas_totales}", flush=True)


if __name__ == "__main__":
    main()
