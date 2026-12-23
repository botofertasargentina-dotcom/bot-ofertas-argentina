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
core.MINUTOS_MAXIMOS = 14
core.HG_PAUSA_REQ = 4.5
core.PRECIO_MINIMO_ARS = 0  # Sin piso mínimo en NINGÚN producto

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
}

# Topes máximos exactos (por query en minúsculas)
NUEVOS_TOPES = {
    "mother b550": 120_000,
    "mother b650": 129_999,
    "mother b760": 155_000,
    "mother b860": 159_999,
    "i5 14400f": 230_000,
    "ultra 5 245k": 349_999,
    "core ultra 5 245k": 349_999,
    "ultra 5 245kf": 348_999,
    "core ultra 5 245kf": 348_999,
    "gabinete mesh": 39_999,
    "mouse 3395se": 35_000,
    "mouse 3395": 50_000,
    "mouse 3950": 69_999,
    "mouse 3955": 89_999,
    "router ax1500": 38_000,
    "router ax1800": 38_000,
    "router ax3000": 55_000,
}

# Queries extra genéricas (sin marcas ni modelos fijos)
QUERIES_AGREGAR = [
    ("i5 14600kf", 390_000, "CPU Intel i5-14600KF <= $390k"),
    ("i7 14700kf", 550_000, "CPU Intel i7-14700KF <= $550k"),
    ("watercooler", 70_000, "Watercooler <= $70k"),
    ("teclado hall effect", 45_000, "Teclado Hall Effect / HE <= $45k"),
    ("teclado he", 45_000, "Teclado HE <= $45k"),
]


def parchear_filtro_hg():
    """
    1. Evita que HG_EXCLUIR mate teclados ('switch', 'cable', 'pad') y watercoolers ('cooler', 'fan', 'ventilador').
    2. Separa bien 'teclado mecanico' de 'teclado magnetico'/'hall effect'/'he' (no más Shenlong mecánico en 'teclado he').
    3. Evita que el sensor 3395SE / VXE R1 SE+ se cuele en 'mouse 3395'.
    4. Parchea buscar_hardgamers para leer hasta 2 páginas en teclados y watercoolers
       (evita que los banners/patrocinados de HG oculten los más baratos).
    """
    orig_coincide = core._hg_coincide_categoria
    orig_familia = core._hg_familia_query

    core.HG_PERMITIDAS["teclado"] = {"switch", "switches", "keycap", "cable", "pad"}
    core.HG_PERMITIDAS["watercooler"] = {"cooler", "ventilador", "fan", "disipador"}
    core.HG_PERMITIDAS["watercooling"] = {"cooler", "ventilador", "fan", "disipador"}
    core.HG_PERMITIDAS["refrigeracion"] = {"cooler", "ventilador", "fan", "disipador"}
    core.HG_PERMITIDAS["water"] = {"cooler", "ventilador", "fan", "disipador"}

    def nueva_familia(query):
        q_low = query.strip().lower()
        if "water" in q_low or "refrigeracion" in q_low:
            return "watercooling"
        return orig_familia(query)

    def nuevo_coincide(query, t_low):
        q_low = query.strip().lower()
        t_norm = core.normalizar_texto(t_low)

        if q_low == "mouse 3395":
            if "3395se" in t_norm or re.search(r"\bse\+?\b", t_norm):
                return False

        if q_low == "teclado mecanico":
            if "teclado" not in t_norm:
                return False
            # No mezclar magnéticos/HE acá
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

        return orig_coincide(query, t_low)

    def nuevo_buscar_hardgamers(session, query, precio_tope):
        q_low = query.strip().lower()
        max_paginas = 2 if ("teclado" in q_low or "water" in q_low or "refrigeracion" in q_low) else 1
        encontrados = []
        vistos_uid = set()

        for page in range(1, max_paginas + 1):
            url = f"https://www.hardgamers.com.ar/search?text={urllib.parse.quote_plus(query)}&sort=price_asc"
            if page > 1:
                url += f"&page={page}"
            try:
                r = session.get(url, headers=core.HEADERS_WEB, timeout=10)
                if r.status_code != 200:
                    print(f"   ⚠️ HG HTTP {r.status_code} en '{query}' (p{page})", flush=True)
                    return None if page == 1 else encontrados
            except requests.RequestException as e:
                print(f"   ⚠️ HG error red en '{query}': {e}", flush=True)
                return None if page == 1 else encontrados

            soup = BeautifulSoup(r.text, "html.parser")
            arts = soup.select("article.One-Bit-Product")
            if not arts:
                break

            for art in arts:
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
                permitidas = set().union(*(v for k, v in core.HG_PERMITIDAS.items() if k in q_low))
                if core.tiene(t_low, [p for p in core.HG_EXCLUIR if p not in permitidas]):
                    continue
                if not core._hg_coincide_categoria(query, t_low):
                    continue

                tienda = tienda_el.get_text(strip=True) if tienda_el else "HardGamers"
                try:
                    precio = int(float(precio_el.get("content", "0")))
                except ValueError:
                    continue

                if precio < core.PRECIO_MINIMO_ARS:
                    continue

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
                })

            if page < max_paginas:
                time.sleep(1.5)

        encontrados.sort(key=lambda x: x["precio"])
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
            etiqueta = f"{etiqueta.split('<=')[0].strip()} <= ${tope // 1000}k"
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
