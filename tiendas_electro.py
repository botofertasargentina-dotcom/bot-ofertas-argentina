import argparse
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
import requests
import tiendas as core

core.ARCHIVO_VISTOS = "vistos_electro.json"
core.ARCHIVO_HISTORIAL = "historial_electro.json"
core.ARCHIVO_TURNOS = "turnos_electro.json"
core.MINUTOS_MAXIMOS = 16

core.MAX_COMP_POR_TIENDA = 40
core.MAX_ALERTAS_POR_TIENDA = 10
core.SEGUNDOS_POR_TIENDA = 210

PRECIO_MAX_HELADERA_TARGET = 1000000
DESCUENTO_MIN_OFERTON_BARATO = 70  # Para cosas baratas (< $20.000): solo pasan ofertones reales >= 70% OFF
UMBRAL_TICKET_BAJO = 20000


def parchear_filtros_electro():
    """Deja pasar cualquier rubro y cualquier precio SI es un ofertón extremo (>= 70% OFF)."""
    if hasattr(core, "evaluar_y_enviar_oferta"):
        orig_eval = core.evaluar_y_enviar_oferta

        def nuevo_eval(prod, *args, **kwargs):
            precio = prod.get("precio", 0) or 0
            lista = prod.get("lista", 0) or precio
            es_target = kwargs.get("es_target", False)
            if not es_target and 0 < precio < UMBRAL_TICKET_BAJO:
                desc = round((1 - precio / lista) * 100) if lista > precio else 0
                if desc < DESCUENTO_MIN_OFERTON_BARATO:
                    return False
            return orig_eval(prod, *args, **kwargs)

        core.evaluar_y_enviar_oferta = nuevo_eval


def escanear_heladeras_prioritarias(tiendas_electro, vistos):
    """Barrido directo VTEX para No Frost Inverter <= $1M en TODAS las casas de electro."""
    print("\n🧊 === BARRIDO DIRECTO HELADERAS NO FROST INVERTER <= $1M ===", flush=True)
    headers = {"User-Agent": "Mozilla/5.0"}
    encontradas = 0
    vistos_urls = set()

    for t in tiendas_electro:
        base = t["url"].rstrip("/")
        for q in ("heladera no frost inverter", "heladera inverter"):
            try:
                r = requests.get(
                    f"{base}/api/catalog_system/pub/products/search/",
                    params={"ft": q, "O": "OrderByPriceASC", "_from": 0, "_to": 49},
                    headers=headers,
                    timeout=10,
                )
                if r.status_code not in (200, 206):
                    continue
                for p in r.json():
                    nombre = p.get("productName", "")
                    nl = nombre.lower()
                    if "heladera" not in nl or "inverter" not in nl or "no frost" not in nl:
                        continue
                    if any(x in nl for x in ("cava", "exhibidora", "frigobar", "repuesto", "burlete", "placa")):
                        continue
                    link = p.get("link", "")
                    if not link or link in vistos_urls:
                        continue
                    items = p.get("items") or []
                    if not items:
                        continue
                    sellers = items[0].get("sellers") or []
                    if not sellers:
                        continue
                    offer = sellers[0].get("commertialOffer") or {}
                    precio = offer.get("Price") or 0
                    lista = offer.get("ListPrice") or precio
                    stock = offer.get("AvailableQuantity") or 0
                    if stock <= 0 or precio <= 250000 or precio > PRECIO_MAX_HELADERA_TARGET:
                        continue
                    vistos_urls.add(link)
                    encontradas += 1
                    clave = f"heladera_directa::{link}"
                    desc = round((1 - precio / lista) * 100) if lista > precio else 0
                    print(f"   🧊 [{t['nombre']}] ${precio:,.0f} (lista ${lista:,.0f} | -{desc}%) | {nombre[:60]}", flush=True)
                    if clave not in vistos:
                        msg = (
                            f"🧊 <b>HELADERA TARGET ({t['nombre']})</b>\n"
                            f"{nombre}\n"
                            f"💰 <b>${precio:,.0f}</b> (lista ${lista:,.0f} | -{desc}%)\n"
                            f"🔗 {link}"
                        )
                        try:
                            core.enviar_telegram(msg)
                            vistos[clave] = time.time()
                        except Exception as e:
                            print(f"   ⚠️ Error enviando Telegram heladera: {e}", flush=True)
            except Exception as e:
                print(f"   ⚠️ Error heladeras {t['nombre']} ({q}): {e}", flush=True)

    print(f"🧊 === FIN BARRIDO HELADERAS ({encontradas} encontradas) ===\n", flush=True)
    return encontradas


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
    escanear_heladeras_prioritarias(retail, vistos)
    core.checkpoint(vistos, historial)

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
