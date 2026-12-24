import argparse
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
import tiendas as core

core.ARCHIVO_VISTOS = "vistos_electro.json"
core.ARCHIVO_HISTORIAL = "historial_electro.json"
core.ARCHIVO_TURNOS = "turnos_electro.json"
core.MINUTOS_MAXIMOS = 16

core.MAX_COMP_POR_TIENDA = 120
core.MAX_ALERTAS_POR_TIENDA = 10
core.SEGUNDOS_POR_TIENDA = 360
core.QUERIES_DIRECTAS_ELECTRO = (
    ("heladera no frost inverter", "OrderByPriceASC"),
    ("heladera inverter", "OrderByPriceASC"),
    ("lavasecarropas", "OrderByPriceASC"),
    ("lavarropas inverter", "OrderByPriceASC"),
    ("cocina", "OrderByPriceASC"),
    ("aire inverter", "OrderByPriceASC"),
)

PALABRAS_BAZAR_EXCLUIR = (
    "arbol navide", "árbol navide", "arbol pino", "árbol pino", "navidad", "guirnalda",
    "espatula", "espátula", "cortador de pizza", "organizador cajon", "organizador cajón",
    "caja rigida", "caja rígida", "almohadon", "almohadón", "manta polar", "manta frazada",
    "frazada", "cajonera modular", "cubresommier", "basurero", "calendario 3d",
    "posa ollas", "accesorios de baño", "accesorios de bano", "linterna led",
    "aerocamara", "aerocámara", "oximetro", "oxímetro", "boquilla", "manguera",
    "alfombra de agua", "juguete de arrastre",
)

PRECIO_MINIMO_ELECTRO_NO_TARGET = 20000


def parchear_filtros_electro():
    orig_interesante = core.es_producto_interesante

    def nuevo_es_producto_interesante(titulo, categoria, rubro, marca=""):
        t_low = titulo.lower()
        if rubro == "electro" and any(w in t_low for w in PALABRAS_BAZAR_EXCLUIR):
            return False
        return orig_interesante(titulo, categoria, rubro, marca)

    core.es_producto_interesante = nuevo_es_producto_interesante

    if hasattr(core, "evaluar_y_enviar_oferta"):
        orig_eval = core.evaluar_y_enviar_oferta

        def nuevo_eval(prod, *args, **kwargs):
            precio = prod.get("precio", 0) or 0
            es_target = kwargs.get("es_target", False)
            if not es_target and precio < PRECIO_MINIMO_ELECTRO_NO_TARGET:
                return False
            return orig_eval(prod, *args, **kwargs)

        core.evaluar_y_enviar_oferta = nuevo_eval


def main():
    parser = argparse.ArgumentParser(description="Scanner VTEX - Tiendas Electro / Supermercados")
    parser.add_argument("--reset", action="store_true", help="Borra vistos e historial de Electro")
    args = parser.parse_args()

    parchear_filtros_electro()

    if args.reset:
        core.resetear_archivos_estado()
        print("🧹 Estado de Electro reiniciado.", flush=True)

    tiendas_activas = [
        t for t in core.TIENDAS_VTEX
        if t.get("escanear", True) and t["rubro"] == "electro"
    ]
    retail = [t for t in tiendas_activas if t["grupo"] in core.GRUPOS_RETAIL_ELECTRO]
    resto = [t for t in tiendas_activas if t["grupo"] not in core.GRUPOS_RETAIL_ELECTRO]
    tiendas_activas = retail + resto

    print(
        f"⚡ Electro Scanner ({len(tiendas_activas)} tiendas activas | {len(retail)} retail prioritarias | "
        f"max comp: {core.MAX_COMP_POR_TIENDA} | max alertas: {core.MAX_ALERTAS_POR_TIENDA})",
        flush=True,
    )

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

    try:
        alertas_totales += core.enviar_resumen_2x1(vistos)
    except Exception as e:
        print(f"   ⚠️ Error enviando 2x1: {e}", flush=True)

    core.guardar_json_atomico(core.ARCHIVO_VISTOS, vistos)
    core.guardar_json_atomico(core.ARCHIVO_HISTORIAL, historial)
    core.guardar_json_atomico(core.ARCHIVO_TURNOS, turnos)

    sin_alertas = sorted(n for n, cnt, rev in resultados if cnt == 0 and rev > 0)
    bloqueadas = sorted(n for n, cnt, rev in resultados if rev == 0)
    if sin_alertas:
        print(f"\n📋 Electro sin alertas (revisar a mano): {', '.join(sin_alertas)}", flush=True)
    if bloqueadas:
        print(f"🚫 Electro 403 / sin lectura: {', '.join(bloqueadas)}", flush=True)
    print(f"\n✅ Electro finalizado en {round(time.time() - inicio, 1)}s. Alertas: {alertas_totales}", flush=True)


if __name__ == "__main__":
    main()
