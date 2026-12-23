import argparse
import re
import time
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
    "i5 14400f": 230_000,
    "core ultra 5 245kf": 348_999,
    "ultra 5 245kf": 348_999,
    "gabinete mesh": 39_999,
    "gabinete": 39_999,
    "mouse 3395se": 35_000,
    "mouse 3950": 69_999,
    "paw 3950": 69_999,
    "mouse paw3950": 69_999,
    "router ax1500": 38_000,
    "router ax1800": 38_000,
    "router ax3000": 55_000,
}

# Queries extra genéricas (sin marcas/modelos fijos ni tildes duplicadas)
QUERIES_AGREGAR = [
    ("i5 14600kf", 390_000, "CPU Intel i5-14600KF <= $390k"),
    ("i7 14700kf", 550_000, "CPU Intel i7-14700KF <= $550k"),
    ("watercooler", 70_000, "Watercooler <= $70k"),
    ("water cooler", 70_000, "Water cooler <= $70k"),
    ("teclado hall effect", 45_000, "Teclado Hall Effect / HE <= $45k"),
    ("teclado he", 45_000, "Teclado HE <= $45k"),
    ("mouse 3955", 89_999, "Mouse PAW3955 <= $90k"),
]


def parchear_filtro_hg():
    """
    1. Evita que el sensor 3395SE / VXE R1 SE+ se cuele en 'mouse 3395'.
    2. Relaja 'teclado mecanico', 'teclado magnetico'/'hall effect'/'he' y 'watercooler'/'watercooling'
       para que no se pierdan productos reales cuando el título viene recortado o sin la palabra exacta.
    3. Loguea si algún producto de teclado/watercooler es descartado por _hg_coincide_categoria.
    """
    orig_coincide = core._hg_coincide_categoria
    orig_familia = core._hg_familia_query

    if "watercooler" not in core.HG_PERMITIDAS:
        core.HG_PERMITIDAS["watercooler"] = {"cooler", "ventilador", "fan"}
    if "water" not in core.HG_PERMITIDAS:
        core.HG_PERMITIDAS["water"] = {"cooler", "ventilador", "fan"}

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

        # Como la búsqueda en HardGamers ya filtra por 'teclado mecanico' / 'magnetico' / 'he',
        # aceptamos cualquier resultado que sea un teclado para no perder los títulos cortos.
        if q_low in ("teclado mecanico", "teclado magnetico", "teclado hall effect", "teclado he"):
            ok = "teclado" in t_norm
            if not ok:
                print(f"   ⚠️ [DEBUG HG] '{query}' descartó: {t_low[:80]}", flush=True)
            return ok

        if q_low in ("watercooler", "water cooler", "watercooling", "refrigeracion liquida"):
            ok = any(w in t_norm for w in ("watercool", "water cool", "liquid", "liquida", "aio"))
            if not ok:
                print(f"   ⚠️ [DEBUG HG] '{query}' descartó: {t_low[:80]}", flush=True)
            return ok

        return orig_coincide(query, t_low)

    core._hg_familia_query = nueva_familia
    core._hg_coincide_categoria = nuevo_coincide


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
