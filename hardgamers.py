import argparse
import re
import time
import tiendas as core

core.ARCHIVO_VISTOS = "vistos_hg.json"
core.ARCHIVO_HISTORIAL = "historial_hg.json"
core.MINUTOS_MAXIMOS = 14
core.HG_PAUSA_REQ = 4.5
core.PRECIO_MINIMO_ARS = 0  # Sin piso mínimo en NINGÚN producto

# Queries que dieron '0 matches filtrados' -> se eliminan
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

# Nuevos topes máximos por query exacta
NUEVOS_TOPES = {
    "mother b550": 120_000,
    "mother b650": 180_000,
    "mother b760": 155_000,
    "i5 14400f": 230_000,
    "router ax1500": 38_000,
    "router ax1800": 38_000,
    "router ax3000": 55_000,
    "mouse 3395se": 35_000,
}

# Queries extra genéricas (sin marcas ni modelos fijos) + variantes con tilde
QUERIES_AGREGAR = [
    ("i5 14600kf", 390_000, "CPU Intel i5-14600KF <= $390k"),
    ("i7 14700kf", 550_000, "CPU Intel i7-14700KF <= $550k"),
    ("teclado mecánico", 26_000, "Teclado mecánico (tilde) <= $26k"),
    ("teclado magnético", 45_000, "Teclado magnético (tilde) <= $45k"),
    ("teclado magneticos", 45_000, "Teclado magnético (plural) <= $45k"),
    ("teclado magnéticos", 45_000, "Teclado magnético (plural tilde) <= $45k"),
    ("teclado hall effect", 45_000, "Teclado Hall Effect <= $45k"),
    ("refrigeración líquida", 70_000, "Watercooling (tildes) <= $70k"),
    ("refrigeración liquida", 70_000, "Watercooling (tilde) <= $70k"),
]


def parchear_filtro_hg():
    """
    1. Evita que el sensor 3395SE / VXE R1 SE+ se cuele por la query de 'mouse 3395'.
    2. Asegura que las variantes con tilde ('refrigeración') pasen la misma regla que 'watercooling'.
    """
    orig_coincide = core._hg_coincide_categoria
    orig_familia = core._hg_familia_query

    # Permitir cooler/ventilador/fan también cuando la query lleva tilde
    if "refrigeración" not in core.HG_PERMITIDAS:
        core.HG_PERMITIDAS["refrigeración"] = {"cooler", "ventilador", "fan"}

    def nueva_familia(query):
        if "refrigeración" in query:
            return "watercooling"
        return orig_familia(query)

    def nuevo_coincide(query, t_low):
        t_norm = core.normalizar_texto(t_low)
        if query == "mouse 3395":
            if "3395se" in t_norm or re.search(r"\bse\+?\b", t_norm):
                return False
        if "refrigeración" in query:
            return any(w in t_norm for w in ("watercooling", "water cooling", "liquid", "liquida", "líquida", "aio"))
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
        f"+{agregadas} agregadas (KF/tildes/genéricos), precio mínimo en $0.",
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
