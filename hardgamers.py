import argparse
import time
import tiendas as core

core.ARCHIVO_VISTOS = "vistos_hg.json"
core.ARCHIVO_HISTORIAL = "historial_hg.json"
core.MINUTOS_MAXIMOS = 14
core.HG_PAUSA_REQ = 4.5

# Topes ajustados para motherboards (por modelo/chipset).
# La MSI PRO B550M-A salió en $124.492 / $126.990 / $127.550 -> bajamos b550 a $120.000
TOPES_MOTHER_MODELO = {
    "b550": 120000,
    "a520": 75000,
    "b450": 85000,
    "a620": 115000,
    "b650": 180000,
    "h610": 90000,
    "b760": 155000,
}


def ajustar_topes_mothers():
    """Baja los topes de motherboards en memoria sin modificar tiendas.py."""
    for attr in ("HG_QUERIES", "BUSQUEDAS_HG", "HARDGAMERS_QUERIES"):
        lista = getattr(core, attr, None)
        if not isinstance(lista, list):
            continue
        ajustadas = 0
        for item in lista:
            if isinstance(item, dict):
                q = str(item.get("query") or item.get("q") or "").lower()
                if "mother" in q or "b550" in q or "a520" in q or "b450" in q or "a620" in q or "b650" in q or "h610" in q or "b760" in q:
                    for modelo, nuevo_tope in TOPES_MOTHER_MODELO.items():
                        if modelo in q:
                            tope_actual = item.get("tope") or item.get("max_precio") or 0
                            if tope_actual == 0 or nuevo_tope < tope_actual:
                                if "tope" in item:
                                    item["tope"] = nuevo_tope
                                elif "max_precio" in item:
                                    item["max_precio"] = nuevo_tope
                                ajustadas += 1
                            break
        if ajustadas:
            print(f"🔧 Se ajustaron {ajustadas} topes de motherboards en {attr}.", flush=True)
            return


def main():
    parser = argparse.ArgumentParser(description="Scanner aislado de HardGamers")
    parser.add_argument("--reset", action="store_true", help="Borra vistos e historial de HardGamers")
    args = parser.parse_args()

    if args.reset:
        core.resetear_archivos_estado()
        print("🧹 Estado de HardGamers reiniciado.", flush=True)

    ajustar_topes_mothers()

    vistos = core.limpiar_vistos_expirados(core.cargar_json(core.ARCHIVO_VISTOS, {}))
    historial = core.limpiar_historial_viejo(core.cargar_json(core.ARCHIVO_HISTORIAL, {}))
    core._deadline = time.time() + core.MINUTOS_MAXIMOS * 60

    enviadas = core.ejecutar_hardgamers(vistos, historial)
    core.guardar_json_atomico(core.ARCHIVO_VISTOS, vistos)
    core.guardar_json_atomico(core.ARCHIVO_HISTORIAL, historial)
    print(f"✅ HardGamers finalizado. Alertas enviadas: {enviadas}", flush=True)


if __name__ == "__main__":
    main()
