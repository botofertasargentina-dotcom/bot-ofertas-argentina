import argparse
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
import tiendas as core

core.ARCHIVO_VISTOS = "vistos_resto.json"
core.ARCHIVO_HISTORIAL = "historial_resto.json"
core.ARCHIVO_TURNOS = "turnos_resto.json"
core.MINUTOS_MAXIMOS = 16


def main():
    parser = argparse.ArgumentParser(description="Scanner VTEX - Tiendas Deportes / Perfumería / Juguetería")
    parser.add_argument("--reset", action="store_true", help="Borra vistos e historial de Resto")
    args = parser.parse_args()

    if args.reset:
        core.resetear_archivos_estado()
        print("🧹 Estado de Resto reiniciado.", flush=True)

    tiendas_activas = [
        t for t in core.TIENDAS_VTEX
        if t.get("escanear", True) and t["rubro"] != "electro"
    ]
    print(f"🛍️ Resto Scanner ({len(tiendas_activas)} tiendas activas)", flush=True)

    vistos = core.limpiar_vistos_expirados(core.cargar_json(core.ARCHIVO_VISTOS, {}))
    historial = core.limpiar_historial_viejo(core.cargar_json(core.ARCHIVO_HISTORIAL, {}))
    turnos = core.cargar_json(core.ARCHIVO_TURNOS, {})

    inicio = time.time()
    core._deadline = inicio + core.MINUTOS_MAXIMOS * 60
    core._fallos_dominio.clear()
    core._enviados_titulo_precio.clear()

    alertas_totales = 0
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
