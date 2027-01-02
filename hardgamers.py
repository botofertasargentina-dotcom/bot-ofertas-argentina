import argparse
import hashlib
import re
import time
import urllib.parse
import requests
from bs4 import BeautifulSoup
import tiendas as core

core.ARCHIVO_VISTOS = "vistos_hg.json"
core.ARCHIVO_HISTORIAL = "historial_hg.json"
core.MINUTOS_MAXIMOS = 20
core.HG_PAUSA_REQ = 6.5
core.PRECIO_MINIMO_ARS = 0  # Sin piso mínimo en NINGÚN producto
core.HG_MAX_ALERTAS = 80

# Queries muertas que se eliminan
QUERIES_ELIMINAR = {
    "ryzen 5 4600g",
    "ryzen 5 7500f",
    "ryzen 7 5700x3d",
    "i5 13400f",
    "rx 6600",
    "rx 7700 xt",
    "rx 7800 xt",
    "rtx 4060 ti",
    "rtx 4070",
    "rtx 4070 super",
    "gamepad hall effect",
    "fuente 500w 80",
    "fuente 600w 80",
    "mouse pad xxl",
    "monitor 280hz",
    "monitor 300hz",
    "rx 9050",
}

# Topes máximos exactos (por query en minúsculas)
NUEVOS_TOPES = {
    "ssd 1tb": 190_000,
    "sodimm ddr4 8gb": 85_000,
    "mother b550": 120_000,
    "mother b650": 129_999,
    "mother b760": 141_999,
    "mother b860": 159_999,
    "ryzen 5 5600g": 250_000,
    "i5 14400f": 230_000,
    "ultra 5 245k": 349_999,
    "core ultra 5 245k": 349_999,
    "ultra 5 245kf": 348_999,
    "core ultra 5 245kf": 348_999,
    "rx 7600": 600_000,
    "rx 9070 xt": 1_500_000,
    "rtx 4060": 900_000,
    "rtx 5070 ti": 2_200_000,
    "gabinete mesh": 39_999,
    "mouse 3395se": 35_000,
    "mouse 3395": 50_000,
    "mouse 3950": 69_999,
    "mouse 3955": 89_999,
    "router ax1500": 38_000,
    "router ax1800": 38_000,
    "router ax3000": 55_000,
    "silla gamer": 299_999,
    "fuente full modular": 101_500,
    "i3 13100f": 158_000,
    "nvme 512gb": 125_000,
    "ssd 512gb": 102_000,
    "ryzen 7 7800x3d": 607_999,
}

# Queries extra genéricas (sin marcas ni modelos fijos)
QUERIES_AGREGAR = [
    ("gabinete gamer corsair", 84_999, "Gabinete gamer Corsair < $85k"),
    ("gabinete gamer asus", 84_999, "Gabinete gamer Asus < $85k"),
    ("gabinete gamer msi", 84_999, "Gabinete gamer Msi < $85k"),
    ("gabinete gamer nzxt", 84_999, "Gabinete gamer Nzxt < $85k"),
    ("gabinete gamer lian li", 84_999, "Gabinete gamer Lian Li < $85k"),
    ("gabinete gamer cougar", 64_999, "Gabinete gamer Cougar < $65k"),
    ("gabinete gamer xpg", 64_999, "Gabinete gamer Xpg < $65k"),
    ("gabinete gamer thermaltake", 64_999, "Gabinete gamer Thermaltake < $65k"),
    ("gabinete gamer cooler master", 64_999, "Gabinete gamer Cooler Master < $65k"),
    ("gabinete gamer deepcool", 64_999, "Gabinete gamer Deepcool < $65k"),
    ("i5 14600kf", 390_000, "CPU Intel i5-14600KF <= $390k"),
    ("i7 14700kf", 550_000, "CPU Intel i7-14700KF <= $550k"),
    ("watercooler", 70_500, "Watercooler <= $70.5k"),
    ("teclado hall effect", 45_000, "Teclado Hall Effect / HE <= $45k"),
    ("teclado he", 45_000, "Teclado HE <= $45k"),
    ("pendrive 64gb", 12_999, "Pendrive 64GB < $13k"),
    ("pendrive 128gb", 24_999, "Pendrive 128GB < $25k"),
    ("pendrive 256gb", 39_999, "Pendrive 256GB < $40k"),
    # Marcas top periféricos (filtro aparte con mayor tope)
    ("teclado magnetico razer", 95_000, "Teclado Magnético Razer <= $95k"),
    ("teclado magnetico logitech", 95_000, "Teclado Magnético Logitech <= $95k"),
    ("teclado magnetico corsair", 95_000, "Teclado Magnético Corsair <= $95k"),
    ("teclado logitech", 55_000, "Teclado Mecánico Logitech <= $55k"),
    ("teclado razer", 55_000, "Teclado Mecánico Razer <= $55k"),
    ("teclado hyperx", 55_000, "Teclado Mecánico HyperX <= $55k"),
    ("teclado corsair", 55_000, "Teclado Mecánico Corsair <= $55k"),
    ("mouse logitech g pro", 75_000, "Mouse Logitech G Pro <= $75k"),
    ("mouse logitech superlight", 85_000, "Mouse Logitech Superlight <= $85k"),
    ("mouse razer viper", 75_000, "Mouse Razer Viper <= $75k"),
    ("mouse razer deathadder v3", 75_000, "Mouse Razer DeathAdder V3 <= $75k"),
    # Auriculares gamer (marcas top y wireless buenas specs)
    ("auricular hyperx", 55_000, "Auricular HyperX <= $55k"),
    ("auricular razer", 55_000, "Auricular Razer <= $55k"),
    ("auricular logitech wireless", 85_000, "Auricular Logitech Wireless <= $85k"),
    ("auricular corsair wireless", 85_000, "Auricular Corsair Wireless <= $85k"),
    ("auricular wireless gamer", 25_000, "Auricular Gamer Wireless <= $25k"),
]


def _normalizar_gpu_sufijos(texto):
    """Separa sufijos pegados en GPUs/modelos: 5070ti -> 5070 ti, 9070xt -> 9070 xt, 4070super -> 4070 super."""
    t = core.normalizar_texto(texto)
    t = re.sub(r"\b(\d{4})(ti|xt|xtx|super|gre)\b", r"\1 \2", t)
    return t


def _clave_dedup_gabinete(titulo):
    """Normaliza títulos de gabinetes para detectar duplicados con palabras reordenadas o 'kit'."""
    t = core.normalizar_texto(titulo)
    ruido = {"gabinete", "kit", "con", "fuente", "gamer", "atx", "mid", "tower"}
    tokens = sorted(w for w in re.findall(r"[a-z0-9]+", t) if w not in ruido)
    return " ".join(tokens)


def _extraer_precio_art(art):
    """Lee el precio desde content='...' y, si falta o da 0, desde el texto visible."""
    precio_el = art.select_one('span[itemprop="price"]')
    if precio_el:
        crudo = (precio_el.get("content") or "").strip()
        if crudo:
            try:
                val = int(float(crudo))
                if val > 0:
                    return val
            except ValueError:
                pass
        txt = precio_el.get_text(" ", strip=True)
        digs = re.sub(r"[^\d]", "", txt)
        if digs:
            try:
                val = int(digs)
                if val > 0:
                    return val
            except ValueError:
                pass
    return 0


def parchear_filtro_hg():
    orig_coincide = core._hg_coincide_categoria
    orig_familia = core._hg_familia_query

    core.HG_PERMITIDAS["teclado"] = {"switch", "switches", "keycap", "cable", "pad"}
    core.HG_PERMITIDAS["watercooler"] = {"cooler", "ventilador", "fan", "disipador"}
    core.HG_PERMITIDAS["watercooling"] = {"cooler", "ventilador", "fan", "disipador"}
    core.HG_PERMITIDAS["refrigeracion"] = {"cooler", "ventilador", "fan", "disipador"}
    core.HG_PERMITIDAS["water"] = {"cooler", "ventilador", "fan", "disipador"}

    def nueva_familia(query):
        q_low = query.strip().lower()
        if q_low.startswith("gabinete gamer"):
            return "gabinete_top"
        if "fuente" in q_low:
            if "white" in q_low:
                return "fuente_white"
            if "bronze" in q_low:
                return "fuente_bronze"
            if "silver" in q_low:
                return "fuente_silver"
            if "gold" in q_low:
                return "fuente_gold"
            if "modular" in q_low:
                return "fuente_modular"
            return "fuente"
        if "water" in q_low or "refrigeracion" in q_low:
            return "watercooling"
        if "teclado" in q_low:
            if any(b in q_low for b in ("logitech", "razer", "hyperx", "corsair", "steelseries", "wooting", "keychron")):
                return "teclado_mag_top" if "magnetico" in q_low else "teclado_mec_top"
            if any(w in q_low for w in ("magnetico", "hall", " he")) or q_low.endswith(" he"):
                return "teclado_magnetico"
            return "teclado_mecanico"
        if "sodimm" in q_low:
            return "ram_sodimm"
        if "ddr5" in q_low:
            return "ram_ddr5"
        if "ddr4" in q_low:
            return "ram_ddr4"
        if "mother" in q_low:
            if any(c in q_low for c in ("b760", "z790", "b860")):
                return "mother_intel"
            if "b550" in q_low:
                return "mother_am4"
            return "mother_am5"
        if "ryzen" in q_low:
            return "cpu_amd"
        if any(k in q_low for k in ("i3 ", "i5 ", "i7 ", "ultra ")):
            return "cpu_intel"
        if "rx " in q_low:
            return "gpu_amd"
        if "rtx" in q_low:
            return "gpu_nvidia"
        if "monitor" in q_low:
            if "qhd" in q_low or "2k" in q_low:
                return "monitor_qhd"
            if "4k" in q_low:
                return "monitor_4k"
            if any(h in q_low for h in ("320hz", "360hz")):
                return "monitor_320"
            if any(h in q_low for h in ("240hz", "280hz", "300hz")):
                return "monitor_240"
            if "180hz" in q_low:
                return "monitor_180"
            if "monitor 22" in q_low:
                return "monitor_22"
            if "monitor 24" in q_low:
                return "monitor_24"
            return "monitor_hz"
        if "mousepad" in q_low or "mouse pad" in q_low:
            return "mousepad"
        if "mouse" in q_low:
            if any(b in q_low for b in ("logitech", "razer", "superlight", "viper", "deathadder")):
                return "mouse_top"
            if "3950" in q_low or "3955" in q_low:
                return "mouse_3950"
            return "mouse_3395"
        if "pendrive" in q_low:
            return "pendrive"
        if "silla" in q_low:
            return "silla_gamer"
        if "auricular" in q_low:
            return "auricular_gamer"
        return orig_familia(query)

    def nuevo_coincide(query, t_low):
        q_low = _normalizar_gpu_sufijos(query.strip().lower())
        t_norm = _normalizar_gpu_sufijos(t_low)

        if q_low.startswith("gabinete gamer"):
            marca_q = q_low.replace("gabinete gamer", "").strip()
            if not re.search(r"\b(gabinete|case|chasis)\b", t_norm):
                return False
            if re.search(
                r"\b(cooler|coolers|fan|fans|ventilador(?:es)?|riser|kit|soporte|filtro|filtros|tira|tiras|led\s+strip|"
                r"controladora|hub|fuente|panel|repuesto|cable|bracket|liquid|watercooler|aio|radiador|disipador|pasta)\b",
                t_norm,
            ):
                # permitir "4 fans incluidos" en gabinetes reales, pero no coolers sueltos
                if not re.search(r"\b(gabinete|case)\b.*\b(mid\s*tower|full\s*tower|atx|micro\s*atx|vidrio|templado|tempered|glass)\b", t_norm):
                    return False
                if re.search(r"^\s*(cooler|fan|ventilador|kit|riser|soporte)\b", t_norm):
                    return False
            return marca_q.replace(" ", "") in t_norm.replace(" ", "")

        if q_low.startswith("pendrive"):
            if re.search(r"\b(aerosol|aire\s+comprimido|limpiador|soplador|cable|adaptador|hub|micro\s*sd|sdhc|sdxc|ssd|nvme)\b", t_norm):
                return False
            if not re.search(r"\b(pendrive|pen\s*drive|memoria\s+usb|flash\s+drive|usb\s+flash|cruzer|datatraveler|exodia)\b", t_norm):
                return False
            m_cap = re.search(r"\b(64|128|256)\s*gb\b", q_low)
            if m_cap:
                cap = m_cap.group(1)
                return bool(re.search(rf"\b{cap}\s*gb\b", t_norm))
            return True

        if q_low == "silla gamer":
            if "silla" not in t_norm or not re.search(r"\b(gamer|gaming|ergonomica)\b", t_norm):
                return False
            if re.search(r"\b(ruedas?|piston|base|estrella|apoyabrazos|almohadon|cojin|funda|alfombra|repuesto|escritorio|mesa|infantil|kids|nino)\b", t_norm):
                return False
            return bool(re.search(
                r"\b(corsair|razer|dxracer|akracing|secretlab|cougar|vertagear|noblechairs|"
                r"asus\s+rog|msi|cooler\s+master|thermaltake|thunderx3|aerocool|redragon|herman\s+miller|logitech)\b",
                t_norm,
            ))

        if q_low.startswith("auricular"):
            if not re.search(r"\b(auricular(?:es)?|headset)\b", t_norm):
                return False
            if re.search(r"\b(soporte|stand|almohadillas?|earpads?|cable|adaptador|splitter|funda|estuche|dongle|receptor|repuesto|vincha\s+de\s+repuesto|h110|h111|h151|h340|h390|h540|h570|h600|h800|zone|diadema|call\s*center|oficina|philips)\b", t_norm):
                return False
            if "hyperx" in q_low:
                return "hyperx" in t_norm
            if "razer" in q_low:
                return "razer" in t_norm
            if "logitech" in q_low:
                return "logitech" in t_norm and bool(re.search(r"\b(wireless|inalambric[oa]|lightspeed|2\.4\s*ghz|bluetooth)\b", t_norm))
            if "corsair" in q_low:
                return "corsair" in t_norm and bool(re.search(r"\b(wireless|inalambric[oa]|slipstream|2\.4\s*ghz|bluetooth)\b", t_norm))
            if "wireless" in q_low:
                return bool(re.search(r"\b(wireless|inalambric[oa]|2\.4\s*ghz)\b", t_norm)) and bool(re.search(
                    r"\b(redragon|fantech|havit|mchose|vgn|atk|vsg|cougar|cooler\s+master|fifine|hyperx|logitech|razer|corsair|steelseries|jbl\s+quantum)\b",
                    t_norm,
                ))
            return True

        if q_low == "mouse 3395":
            if "3395se" in t_norm or re.search(r"\bse\+?\b", t_norm):
                return False

        if q_low.startswith("mouse ") and any(b in q_low for b in ("logitech", "razer")):
            if "mouse" not in t_norm or any(bad in t_norm for bad in ("pad", "mousepad", "skate", "grip", "cable", "receiver", "dongle", "combo")):
                return False
            if re.search(r"\b(g203|g102|m170|m185|m220|m280|m90|essential|basilisk\s*x)\b", t_norm):
                return False
            if "superlight" in q_low:
                return "logitech" in t_norm and "superlight" in t_norm
            if "g pro" in q_low:
                return "logitech" in t_norm and bool(re.search(r"\bg\s*pro\b", t_norm))
            if "viper" in q_low:
                return "razer" in t_norm and "viper" in t_norm and bool(re.search(r"\b(v2|v3|ultimate|focus\s*pro|8k)\b", t_norm))
            if "deathadder v3" in q_low:
                return "razer" in t_norm and "deathadder" in t_norm and "v3" in t_norm

        if q_low.startswith("teclado ") and any(b in q_low for b in ("logitech", "razer", "hyperx", "corsair")):
            if "teclado" not in t_norm or any(bad in t_norm for bad in ("switch", "keycap", "cable", "funda", "combo", "pad", "reposamuneca")):
                return False
            marca = next(b for b in ("logitech", "razer", "hyperx", "corsair") if b in q_low)
            if marca not in t_norm:
                return False
            if "magnetico" in q_low:
                return any(w in t_norm for w in ("magnetico", "magnetic", "hall effect", "analog")) or bool(re.search(r"\bhe\d*\b", t_norm))
            return any(w in t_norm for w in ("mecanico", "mechanical", "switch", "optical", "optico"))

        if q_low == "teclado mecanico":
            if "teclado" not in t_norm:
                return False
            if any(w in t_norm for w in ("magnetico", "magnetic", "hall effect")) or re.search(r"\bhe\d*\b", t_norm):
                return False
            return True

        if q_low in ("teclado magnetico", "teclado hall effect", "teclado he"):
            if "teclado" not in t_norm:
                return False
            return (
                any(w in t_norm for w in ("magnetico", "magnetic", "hall effect", "hall"))
                or bool(re.search(r"\bhe\d*\b", t_norm))
            )

        if q_low in ("watercooler", "watercooling", "refrigeracion liquida"):
            return any(w in t_norm for w in (
                "watercool", "water cool", "liquid", "liquida", "líquida",
                "refrigeracion liquida", "refrigeración líquida", "aio"
            ))

        if "monitor" in q_low:
            return orig_coincide(q_low, t_norm)

        # GPUs con soporte para sufijos pegados (5070ti, 9070xt, etc.) y límites de palabra
        if "rtx" in q_low or "rx " in q_low:
            tiene_ti = bool(re.search(r"\bti\b", t_norm))
            tiene_xt = bool(re.search(r"\bxt\b", t_norm))
            tiene_xtx = bool(re.search(r"\bxtx\b", t_norm))
            tiene_super = bool(re.search(r"\bsuper\b", t_norm))

            if "5060 ti 16gb" in q_low:
                return "5060" in t_norm and tiene_ti and "16gb" in t_norm
            if "super" in q_low:
                base_num = q_low.split()[1]
                return base_num in t_norm and tiene_super
            if "ti" in q_low:
                base_num = q_low.split()[1]
                return base_num in t_norm and tiene_ti and "16gb" not in t_norm
            if "xt" in q_low:
                base_num = q_low.split()[1]
                return base_num in t_norm and tiene_xt
            if any(x in q_low for x in ("4060", "4070", "5060", "5070", "9050", "9060", "9070")):
                base_num = q_low.split()[1]
                return base_num in t_norm and not (tiene_super or tiene_ti or tiene_xt or tiene_xtx)

        return orig_coincide(q_low, t_norm)

    def nuevo_buscar_hardgamers(session, query, precio_tope):
        q_low = query.strip().lower()
        max_paginas = 3 if ("teclado" in q_low or "water" in q_low or "refrigeracion" in q_low) else 1
        encontrados = []
        vistos_uid = set()

        for page in range(1, max_paginas + 1):
            # SIN &sort=price_asc (HardGamers ya ordena por precio por defecto)
            url = f"https://www.hardgamers.com.ar/search?text={urllib.parse.quote_plus(query)}"
            if page > 1:
                url += f"&page={page}"
            r = None
            for intento in range(3):
                try:
                    r = session.get(url, headers=core.HEADERS_WEB, timeout=10)
                    if r.status_code == 429 and intento < 2:
                        ra = (r.headers.get("Retry-After") or "").strip()
                        wait_s = int(ra) if ra.isdigit() else (18 if intento == 0 else 30)
                        wait_s = min(45, max(12, wait_s))
                        print(f"   ⏳ HG HTTP 429 en '{query}' (p{page}), esperando {wait_s}s y reintentando...", flush=True)
                        time.sleep(wait_s)
                        continue
                    break
                except requests.RequestException as e:
                    print(f"   ⚠️ HG error red en '{query}': {e}", flush=True)
                    return None if page == 1 else encontrados
            if r is None or r.status_code != 200:
                code = r.status_code if r is not None else "ERR"
                print(f"   ⚠️ HG HTTP {code} en '{query}' (p{page})", flush=True)
                return None if page == 1 else encontrados

            soup = BeautifulSoup(r.text, "html.parser")
            arts = soup.select("article.One-Bit-Product")
            if not arts:
                break

            max_precio_pag = 0
            for art in arts:
                disp_el = art.select_one('link[itemprop="availability"]')
                if disp_el and "OutOfStock" in disp_el.get("href", ""):
                    continue

                nombre_el = art.select_one("p.product-name")
                tienda_el = art.select_one("p.store")
                link_el = (
                    art.select_one("a.img-container[href]")
                    or art.select_one("a[href*='/product/']")
                    or art.select_one("a[href]")
                )

                if not (nombre_el and link_el):
                    continue

                precio = _extraer_precio_art(art)
                if precio <= 0 or precio < core.PRECIO_MINIMO_ARS:
                    continue
                if precio > max_precio_pag:
                    max_precio_pag = precio

                titulo = nombre_el.get_text(strip=True)
                t_low = titulo.lower()
                permitidas = set().union(*(v for k, v in core.HG_PERMITIDAS.items() if k in q_low))
                if core.tiene(t_low, [p for p in core.HG_EXCLUIR if p not in permitidas]):
                    continue
                if not core._hg_coincide_categoria(query, t_low):
                    continue

                tienda = tienda_el.get_text(strip=True) if tienda_el else "HardGamers"
                img_el = art.select_one('img[itemprop="image"], a.img-container img')
                imagen = None
                if img_el:
                    raw_img = (img_el.get("src") or img_el.get("data-src") or "").strip()
                    if raw_img and "image-not-available" not in raw_img.lower() and "star.svg" not in raw_img.lower():
                        if raw_img.startswith("//"):
                            imagen = f"https:{raw_img}"
                        elif raw_img.startswith("/"):
                            imagen = f"https://www.hardgamers.com.ar{raw_img}"
                        else:
                            imagen = raw_img

                href = link_el.get("href", "")
                link = f"https://www.hardgamers.com.ar{href}" if href.startswith("/") else href
                if "/product/" in href:
                    uid = f"HG_{href.split('/product/')[-1]}"
                else:
                    digest = hashlib.md5(f"{titulo}|{tienda}".encode("utf-8")).hexdigest()[:12]
                    uid = f"HG_{digest}"

                if uid in vistos_uid:
                    continue
                vistos_uid.add(uid)

                encontrados.append({
                    "uid": uid, "titulo": titulo, "tienda": tienda,
                    "precio": precio, "tope": precio_tope, "link": link,
                    "imagen": imagen,
                })

            if page < max_paginas:
                if len(encontrados) >= 5 or max_precio_pag > precio_tope * 1.25:
                    break
                time.sleep(4.0)

        encontrados.sort(key=lambda x: x["precio"])

        # Deduplicación de gabinetes iguales: deja solo el más barato
        if "gabinete" in q_low:
            filtrados = []
            modelos_vistos = set()
            for item in encontrados:
                clave = _clave_dedup_gabinete(item["titulo"])
                if clave in modelos_vistos:
                    continue
                modelos_vistos.add(clave)
                filtrados.append(item)
            return filtrados

        return encontrados

    core._hg_familia_query = nueva_familia
    core._hg_coincide_categoria = nuevo_coincide
    core.buscar_hardgamers = nuevo_buscar_hardgamers


def actualizar_busquedas_hg():
    nueva = []
    existentes = set()
    eliminadas = 0
    ajustadas = 0

    for query, tope, etiqueta in core.HG_BUSQUEDAS:
        q_low = query.strip().lower()
        if q_low in QUERIES_ELIMINAR:
            eliminadas += 1
            continue
        existentes.add(q_low)
        if q_low in NUEVOS_TOPES:
            tope = NUEVOS_TOPES[q_low]
            base_etq = re.split(r"<=|<", etiqueta)[0].strip()
            if tope % 1000 == 999:
                etiqueta = f"{base_etq} < ${(tope + 1) // 1000}k"
            else:
                etiqueta = f"{base_etq} <= ${tope // 1000}k"
            ajustadas += 1
        nueva.append((query, tope, etiqueta))

    agregadas = 0
    for q_new, tope_new, etq_new in QUERIES_AGREGAR:
        if q_new.lower() not in existentes:
            nueva.append((q_new, tope_new, etq_new))
            agregadas += 1

    core.HG_BUSQUEDAS = nueva
    print(
        f"🔧 HG_BUSQUEDAS: -{eliminadas} sin match, {ajustadas} topes ajustados, "
        f"+{agregadas} agregadas, precio mínimo en $0.",
        flush=True,
    )


def main():
    parser = argparse.ArgumentParser(description="Scanner aislado de HardGamers")
    parser.add_argument("--reset", action="store_true", help="Borra vistos e historial de HardGamers")
    args = parser.parse_args()

    if args.reset:
        core.resetear_archivos_estado()
        print("🧹 Estado de HardGamers reiniciado.", flush=True)

    parchear_filtro_hg()
    actualizar_busquedas_hg()

    vistos = core.limpiar_vistos_expirados(core.cargar_json(core.ARCHIVO_VISTOS, {}))
    historial = core.limpiar_historial_viejo(core.cargar_json(core.ARCHIVO_HISTORIAL, {}))
    core._deadline = time.time() + core.MINUTOS_MAXIMOS * 60

    enviadas = core.ejecutar_hardgamers(vistos, historial)
    core.guardar_json_atomico(core.ARCHIVO_VISTOS, vistos)
    core.guardar_json_atomico(core.ARCHIVO_HISTORIAL, historial)
    print(f"✅ HardGamers finalizado. Alertas enviadas: {enviadas}", flush=True)


if __name__ == "__main__":
    main()
