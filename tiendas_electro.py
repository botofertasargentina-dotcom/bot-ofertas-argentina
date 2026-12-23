import argparse
import os
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
import requests
import tiendas as core

core.ARCHIVO_VISTOS = "vistos_electro.json"
core.ARCHIVO_HISTORIAL = "historial_electro.json"
core.ARCHIVO_TURNOS = "turnos_electro.json"
core.MINUTOS_MAXIMOS = 16

# Ajustes para aprovechar el tiempo sobrante (~8m usados de 16m) sin tocar tiendas.py
core.MAX_COMP_POR_TIENDA = 60
core.MAX_ALERTAS_POR_TIENDA = 10
core.SEGUNDOS_POR_TIENDA = 300
core.QUERIES_DIRECTAS_ELECTRO = (
    ("heladera no frost inverter", "OrderByPriceASC"),
    ("heladera inverter", "OrderByPriceASC"),
    ("lavasecarropas", "OrderByPriceASC"),
    ("lavarropas inverter", "OrderByPriceASC"),
    ("cocina", "OrderByPriceASC"),
    ("aire inverter", "OrderByPriceASC"),
)

# Ruido de bazar/navidad/ticket muy bajo que no suma en Electro
PALABRAS_BAZAR_EXCLUIR = (
    "arbol navide", "árbol navide", "arbol pino", "árbol pino", "navidad", "guirnalda",
    "espatula", "espátula", "cortador de pizza", "organizador cajon", "organizador cajón",
    "caja rigida", "caja rígida", "almohadon", "almohadón", "manta polar", "cajonera modular",
)

ML_API = "https://api.mercadolibre.com"
_ml_token = {"valor": None, "vence": 0}


def parchear_filtros_electro():
    orig_interesante = core.es_producto_interesante

    def nuevo_es_producto_interesante(titulo, categoria, rubro, marca=""):
        t_low = titulo.lower()
        if rubro == "electro" and any(w in t_low for w in PALABRAS_BAZAR_EXCLUIR):
            return False
        return orig_interesante(titulo, categoria, rubro, marca)

    core.es_producto_interesante = nuevo_es_producto_interesante


def _obtener_token_ml(session):
    if time.time() >= _ml_token["vence"]:
        r = session.post(
            f"{ML_API}/oauth/token",
            timeout=10,
            data={
                "grant_type": "client_credentials",
                "client_id": os.environ["ML_CLIENT_ID"],
                "client_secret": os.environ["ML_CLIENT_SECRET"],
            },
        )
        if r.status_code != 200:
            raise RuntimeError(f"Token ML HTTP {r.status_code}: {r.text[:200]}")
        d = r.json()
        _ml_token["valor"] = d["access_token"]
        _ml_token["vence"] = time.time() + d.get("expires_in", 21600) - 300
    return _ml_token["valor"]


def _ml_get(session, ruta, **params):
    for intento in range(3):
        r = session.get(
            f"{ML_API}{ruta}",
            params=params,
            timeout=10,
            headers={"Authorization": f"Bearer {_obtener_token_ml(session)}"},
        )
        if r.status_code != 429:
            return r
        time.sleep(2 ** intento)
    return r


def probar_catalogo_ml(consultas=("antonio banderas blue seduction 100 ml", "heladera inverter")):
    """Diagnóstico en vivo de Mercado Libre por catálogo usando Secrets de entorno."""
    if not (os.environ.get("ML_CLIENT_ID") and os.environ.get("ML_CLIENT_SECRET")):
        print("ℹ️ ML_CLIENT_ID / ML_CLIENT_SECRET no configurados en entorno; se salta diagnóstico ML.", flush=True)
        return

    print("\n🧪 === DIAGNÓSTICO MERCADO LIBRE (Catálogo) ===", flush=True)
    with requests.Session() as s:
        try:
            _obtener_token_ml(s)
            print("   ✅ OAuth token ML obtenido OK", flush=True)
        except Exception as e:
            print(f"   ❌ Error obteniendo token ML: {e}", flush=True)
            return

        primer_item_id = None
        for q in consultas:
            try:
                r = _ml_get(s, "/products/search", site_id="MLA", status="active", q=q, limit=5)
                print(f"   · /products/search '{q}' -> HTTP {r.status_code}", flush=True)
                if r.status_code != 200:
                    continue
                ofertas = []
                for p in r.json().get("results", []):
                    ri = _ml_get(s, f"/products/{p['id']}/items")
                    if ri.status_code == 404:
                        continue
                    if ri.status_code != 200:
                        print(f"     ⚠️ /products/{p['id']}/items -> HTTP {ri.status_code}", flush=True)
                        continue
                    for it in ri.json().get("results", []):
                        if it.get("condition") == "new" and it.get("currency_id") == "ARS" and it.get("price"):
                            ofertas.append({
                                "nombre": p.get("name", ""),
                                "precio": it["price"],
                                "item_id": it.get("item_id"),
                                "link": f"https://www.mercadolibre.com.ar/p/{p['id']}",
                            })
                ofertas.sort(key=lambda o: o["precio"])
                print(f"     → {len(ofertas)} ofertas nuevas en ARS", flush=True)
                for o in ofertas[:5]:
                    print(f"       ${o['precio']:>11,.0f} | {o['nombre'][:50]} | {o['link']}", flush=True)
                if not primer_item_id and ofertas and ofertas[0]["item_id"]:
                    primer_item_id = ofertas[0]["item_id"]
            except Exception as e:
                print(f"   ⚠️ Error buscando '{q}': {e}", flush=True)

        print("   🔎 Test rápido de permisos de tu app ML:", flush=True)
        pruebas = [
            ("/sites/MLA/search", {"q": consultas[0]}),
            ("/highlights/MLA/category/MLA1051", {}),
        ]
        if primer_item_id:
            pruebas += [
                (f"/items/{primer_item_id}", {}),
                (f"/items/{primer_item_id}/sale_price", {}),
                (f"/items/{primer_item_id}/prices", {}),
            ]
        for ruta, params in pruebas:
            try:
                r = _ml_get(s, ruta, **params)
                extra = "" if r.ok else f" ({r.text[:100].replace(chr(10), ' ')})"
                print(f"     {r.status_code} {ruta}{extra}", flush=True)
            except Exception as e:
                print(f"     ERR {ruta}: {e}", flush=True)
    print("🧪 === FIN DIAGNÓSTICO ML ===\n", flush=True)


def main():
    parser = argparse.ArgumentParser(description="Scanner VTEX - Tiendas Electro / Supermercados + Diagnóstico ML")
    parser.add_argument("--reset", action="store_true", help="Borra vistos e historial de Electro")
    parser.add_argument("--solo-ml", action="store_true", help="Corre únicamente el diagnóstico de Mercado Libre")
    args = parser.parse_args()

    probar_catalogo_ml()
    if args.solo_ml:
        return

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
