import argparse
import re
import time
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
import tiendas as core

core.ARCHIVO_VISTOS = "vistos_resto.json"
core.ARCHIVO_HISTORIAL = "historial_resto.json"
core.ARCHIVO_TURNOS = "turnos_resto.json"
core.MINUTOS_MAXIMOS = 16

EXCLUSIONES_RESTO = [
    "lunchera",
    "cartuchera",
    "pistola de agua",
    "water gun",
]

_dedup_lock = threading.Lock()
_enviados_resto = set()


def _normalizar_titulo(texto: str) -> str:
    return re.sub(r"\s+", " ", (texto or "").lower()).strip()


def parchear_filtros_resto():
    # 1) Exclusiones puntuales de ruido (juguetería) sin tocar sets/combos de perfumería
    if hasattr(core, "PALABRAS_EXCLUIDAS") and isinstance(core.PALABRAS_EXCLUIDAS, (list, set)):
        if isinstance(core.PALABRAS_EXCLUIDAS, set):
            core.PALABRAS_EXCLUIDAS.update(EXCLUSIONES_RESTO)
        else:
            existentes = {x.lower() for x in core.PALABRAS_EXCLUIDAS}
            for palabra in EXCLUSIONES_RESTO:
                if palabra not in existentes:
                    core.PALABRAS_EXCLUIDAS.append(palabra)

    # 2) Deduplicación thread-safe por (título, precio) en la misma corrida (ej. Equus)
    orig_enviar = core.enviar_telegram_seguro

    def enviar_sin_duplicados(mensaje, *args, **kwargs):
        txt = mensaje if isinstance(mensaje, str) else str(mensaje)
        m_precio = re.search(r"\$[\d\.]+", txt)
        precio = m_precio.group(0) if m_precio else ""
        primera_linea = txt.split("\n")[0]
        clave = (_normalizar_titulo(primera_linea), precio)

        if precio:
            with _dedup_lock:
                if clave in _enviados_resto:
                    print(f"   ⏭️ Duplicado omitido: {primera_linea[:60]} | {precio}", flush=True)
                    return False
                _enviados_resto.add(clave)

        return orig_enviar(mensaje, *args, **kwargs)

    core.enviar_telegram_seguro = enviar_sin_duplicados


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
    _enviados_resto.clear()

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
