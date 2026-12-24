import argparse
import html
import re
import time
import unicodedata
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests
import tiendas as core

core.ARCHIVO_VISTOS = "vistos_electro.json"
core.ARCHIVO_HISTORIAL = "historial_electro.json"
core.ARCHIVO_TURNOS = "turnos_electro.json"
core.MINUTOS_MAXIMOS = 16
core.MAX_COMP_POR_TIENDA = 60
core.MAX_ALERTAS_POR_TIENDA = 10

SEGUNDOS_RETAIL = 240
SEGUNDOS_RESTO = 60

# Reglas escalonadas de frío
PRECIOS_FRIO = {
    "nfi_300": {"label": "NO FROST INVERTER >=300L", "max": 1_000_000, "litros_min": 300},
    "nfi_200": {"label": "NO FROST INVERTER >=200L", "max": 700_000, "litros_min": 200},
    "comun_200": {"label": "HELADERA COMUN >=200L", "max": 500_000, "litros_min": 200},
    "frigobar_40": {"label": "FRIGOBAR >=40L", "max": 200_000, "litros_min": 40},
}

UMBRAL_TICKET_BAJO = 20_000
DESCUENTO_MIN_BARATO = 70
TTL_HELADERA = 7 * 24 * 3600

HEADERS = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
    "Accept": "application/json",
}


def pesos(x):
    return f"${x:,.0f}".replace(",", ".")


def normalizar(texto):
    t = unicodedata.normalize("NFKD", str(texto).lower())
    return "".join(c for c in t if not unicodedata.combining(c))


def parchear_ticket_bajo():
    """Descarta antes de comparar (sin gastar HTTP) el ticket bajo (< $20k) con menos de 70% OFF."""
    original = getattr(core, "extraer_candidatos_oferta", None)
    if original is None:
        print("⚠️ core.extraer_candidatos_oferta no existe: filtro de ticket bajo INACTIVO", flush=True)
        return

    def filtrado(producto, base_url):
        info = original(producto, base_url)
        if info and info["precio"] < UMBRAL_TICKET_BAJO and info["descuento"] < DESCUENTO_MIN_BARATO:
            return None
        return info

    core.extraer_candidatos_oferta = filtrado


def extraer_litros(texto):
    # Captura 2 o 3 dígitos seguidos de l / lt / lts / litros (ej. 45L, 90 lts, 340L)
    m = re.search(r"\b([3-9]\d|[1-8]\d{2})\s*(?:l|lt|lts|litros)\b", texto)
    return int(m.group(1)) if m else None


def clasificar_frio(p):
    """
    Devuelve (categoria_key, litros) si el producto es elegible para alguna regla,
    o (None, motivo_descarte).
    """
    nombre = normalizar(p.get("productName", ""))
    if re.search(r"\b(cava|exhibidora|repuesto|burlete|placa|termostato|motor|estante|cajon|funda)\b", nombre):
        return None, "no_coincide"

    es_frigobar = "frigobar" in nombre or "mini bar" in nombre or "minibar" in nombre
    es_heladera = "heladera" in nombre
    if not es_frigobar and not es_heladera:
        return None, "no_coincide"

    partes = [nombre]
    for clave in p.get("allSpecifications") or []:
        for valor in p.get(clave) or []:
            c, v = normalizar(clave), normalizar(valor)
            if v.strip() in ("si", "yes"):
                partes.append(c)
            elif v.strip() != "no":
                partes.append(f"{c} {v}" if "inverter" not in c else v)
    texto = " | ".join(partes)

    litros = extraer_litros(nombre)
    if litros is None:
        litros = extraer_litros(texto)

    if es_frigobar:
        if litros is None or litros < PRECIOS_FRIO["frigobar_40"]["litros_min"]:
            return None, "frigobar_chico_o_sin_litros"
        return "frigobar_40", litros

    # Es heladera
    if litros is None or litros < 200:
        return None, "heladera_chica_o_sin_litros"

    es_no_frost = bool(re.search(r"no[\s-]?frost", texto))
    es_inverter = "inverter" in texto

    if es_no_frost and es_inverter:
        if litros >= 300:
            return "nfi_300", litros
        return "nfi_200", litros

    return "comun_200", litros


def mejor_oferta(p):
    """Devuelve el seller más barato con stock entre todos los SKUs (incluye marketplace)."""
    mejor = None
    for it in p.get("items") or []:
        for s in it.get("sellers") or []:
            of = s.get("commertialOffer") or {}
            precio = of.get("Price") or 0
            if (of.get("AvailableQuantity") or 0) > 0 and precio > 0:
                if mejor is None or precio < mejor["precio"]:
                    mejor = {
                        "precio": precio,
                        "lista": of.get("ListPrice") or precio,
                        "sku": it.get("itemId"),
                        "seller": s.get("sellerId"),
                        "vende": s.get("sellerName") or "",
                    }
    return mejor


def traer_frio(tienda):
    base = tienda["url"].rstrip("/")
    url = f"{base}/api/catalog_system/pub/products/search"
    productos, estado = [], []
    vistos_ids = set()
    busquedas = (("heladera", 300), ("frigobar", 100))

    with requests.Session() as s:
        for termino, tope in busquedas:
            for desde in range(0, tope, 50):
                params = {"ft": termino, "_from": desde, "_to": desde + 49}
                try:
                    r = s.get(url, params=params, headers=HEADERS, timeout=10)
                    data = r.json() if r.status_code in (200, 206) else None
                except (requests.RequestException, ValueError) as e:
                    estado.append(f"{termino}:{type(e).__name__}")
                    break
                if not isinstance(data, list):
                    estado.append(f"{termino}:HTTP {r.status_code}")
                    break
                for p in data:
                    pid = p.get("productId") or p.get("link")
                    if pid not in vistos_ids:
                        vistos_ids.add(pid)
                        productos.append(p)
                if len(data) < 50:
                    break
    return tienda, productos, estado


def escanear_heladeras_prioritarias(tiendas, vistos, dry_run=False):
    print(
        "\n🧊 === BARRIDO FRIO "
        "(NFI >=300L <=$1M | NFI >=200L <=$700k | Común >=200L <=$500k | Frigobar >=40L <=$200k) ===",
        flush=True,
    )
    total = 0
    with ThreadPoolExecutor(max_workers=8) as ex, requests.Session() as sesion:
        for fut in as_completed([ex.submit(traer_frio, t) for t in tiendas]):
            tienda, productos, estado = fut.result()
            motivos = Counter()
            for p in productos:
                cat, info = clasificar_frio(p)
                if not cat:
                    motivos[info] += 1
                    continue
                litros = info
                regla = PRECIOS_FRIO[cat]
                precio_max = regla["max"]

                o = mejor_oferta(p)
                if not o:
                    motivos["sin_stock"] += 1
                    continue
                if o["precio"] > precio_max or o["precio"] <= 0:
                    motivos[f"fuera_precio_{cat}"] += 1
                    continue

                clave = f"frio_directo::{p.get('link')}"
                previo = vistos.get(clave)
                if isinstance(previo, dict) and o["precio"] > previo.get("precio", 0) * 0.97:
                    motivos["ya_avisada"] += 1
                    continue

                if hasattr(core, "verificar_precio_y_stock_real"):
                    real = core.verificar_precio_y_stock_real(sesion, tienda["url"], o["sku"], o["seller"])
                    if not isinstance(real, (int, float)) or real <= 0 or real > precio_max:
                        motivos["checkout_no_confirma"] += 1
                        continue
                    o["precio"] = real

                desc = round((1 - o["precio"] / o["lista"]) * 100) if o["lista"] > o["precio"] else 0
                extra = f" (lista {pesos(o['lista'])}, -{desc}%)" if desc else ""
                vende = f"\n🏪 Vende: {html.escape(o['vende'])}" if str(o["seller"]) != "1" else ""
                nombre_p = p.get("productName", "")

                if dry_run:
                    print(
                        f"   🧪 [DRY-RUN] [{regla['label']}] {tienda['nombre']} | "
                        f"{litros}L | {pesos(o['precio'])}{extra} | {nombre_p[:55]}",
                        flush=True,
                    )
                    motivos["SIMULADA"] += 1
                    total += 1
                    continue

                try:
                    core.enviar_telegram(
                        f"🧊 <b>{regla['label']} ({html.escape(tienda['nombre'])})</b>\n"
                        f"{html.escape(nombre_p)} ({litros}L)\n"
                        f"💰 <b>{pesos(o['precio'])}</b>{extra}{vende}\n"
                        f"🔗 {html.escape(p.get('link', ''))}"
                    )
                    print(
                        f"   🧊 ENVIADA [{regla['label']}] ({tienda['nombre']}): "
                        f"{nombre_p[:50]} | {litros}L | {pesos(o['precio'])}{extra}",
                        flush=True,
                    )
                except Exception as e:
                    motivos["error_telegram"] += 1
                    print(f"   ⚠️ Telegram: {e}", flush=True)
                    continue

                vistos[clave] = {"exp": time.time() + TTL_HELADERA, "precio": o["precio"]}
                motivos["ENVIADA"] += 1
                total += 1

            print(f"   · {tienda['nombre']}: {len(productos)} prods | {dict(motivos)} {estado or ''}", flush=True)
    print(f"🧊 === FIN BARRIDO FRIO: {total} enviadas ===\n", flush=True)
    return total


def escanear_grupo(tiendas, segundos, c_exec, vistos, historial, turnos, resultados, dry_run=False):
    core.SEGUNDOS_POR_TIENDA = segundos
    total = 0
    with ThreadPoolExecutor(max_workers=core.MAX_WORKERS_TIENDAS) as t_exec:
        futuros = {
            t_exec.submit(core.escanear_una_tienda, t, c_exec, vistos, historial, turnos): t["nombre"]
            for t in tiendas
        }
        for fut in as_completed(futuros):
            nombre = futuros[fut]
            try:
                cnt, nom, rev = fut.result()
                total += cnt
                resultados.append((nom, cnt, rev))
            except Exception as e:
                print(f"   ⚠️ Error en {nombre}: {e!r}", flush=True)
                resultados.append((nombre, 0, 0))
            if not dry_run:
                core.checkpoint(vistos, historial)
    return total


def main():
    parser = argparse.ArgumentParser(description="Scanner VTEX - Electro / Supermercados")
    parser.add_argument("--reset", action="store_true", help="Borra vistos e historial de Electro")
    parser.add_argument("--dry-run", action="store_true", help="Simula barrido de frío sin enviar Telegram ni guardar archivos")
    args = parser.parse_args()

    parchear_ticket_bajo()
    if args.reset and not args.dry_run:
        core.resetear_archivos_estado()
        print("🧹 Estado de Electro reiniciado.", flush=True)

    activas = [t for t in core.TIENDAS_VTEX if t.get("escanear", True) and t["rubro"] == "electro"]
    retail = [t for t in activas if t["grupo"] in core.GRUPOS_RETAIL_ELECTRO]
    resto = [t for t in activas if t["grupo"] not in core.GRUPOS_RETAIL_ELECTRO]
    print(f"⚡ Electro Scanner: {len(retail)} retail + {len(resto)} resto", flush=True)

    vistos = core.limpiar_vistos_expirados(core.cargar_json(core.ARCHIVO_VISTOS, {}))
    historial = core.limpiar_historial_viejo(core.cargar_json(core.ARCHIVO_HISTORIAL, {}))
    turnos = core.cargar_json(core.ARCHIVO_TURNOS, {})

    inicio = time.time()
    core._deadline = inicio + core.MINUTOS_MAXIMOS * 60
    core._fallos_dominio.clear()
    core._enviados_titulo_precio.clear()

    alertas = escanear_heladeras_prioritarias(activas, vistos, dry_run=args.dry_run)
    if args.dry_run:
        print(f"🧪 DRY-RUN finalizado en {round(time.time() - inicio)}s (no se enviaron mensajes ni se guardó estado).", flush=True)
        return

    core.checkpoint(vistos, historial)

    resultados = []
    with ThreadPoolExecutor(max_workers=core.MAX_WORKERS_COMPETENCIA) as c_exec:
        alertas += escanear_grupo(retail, SEGUNDOS_RETAIL, c_exec, vistos, historial, turnos, resultados)
        alertas += escanear_grupo(resto, SEGUNDOS_RESTO, c_exec, vistos, historial, turnos, resultados)

    try:
        alertas += core.enviar_resumen_2x1(vistos)
    except Exception as e:
        print(f"   ⚠️ Error enviando 2x1: {e}", flush=True)

    core.guardar_json_atomico(core.ARCHIVO_VISTOS, vistos)
    core.guardar_json_atomico(core.ARCHIVO_HISTORIAL, historial)
    core.guardar_json_atomico(core.ARCHIVO_TURNOS, turnos)

    sin_alertas = sorted(n for n, c, r in resultados if c == 0 and r > 0)
    sin_lectura = sorted(n for n, c, r in resultados if r == 0)
    if sin_alertas:
        print(f"\n📋 Sin alertas: {', '.join(sin_alertas)}", flush=True)
    if sin_lectura:
        print(f"🚫 0 productos revisados (403, error o sin tiempo): {', '.join(sin_lectura)}", flush=True)
    print(f"\n✅ Electro finalizado en {round(time.time() - inicio)}s. Alertas: {alertas}", flush=True)


if __name__ == "__main__":
    main()
