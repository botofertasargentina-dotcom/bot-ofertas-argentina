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

SEGUNDOS_RETAIL = 240   # 10 tiendas retail prioritarias
SEGUNDOS_RESTO = 60     # supermercados y tiendas de marca
HELADERA_MIN, HELADERA_MAX = 400_000, 1_000_000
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


def es_heladera_buscada(p):
    nombre = normalizar(p.get("productName", ""))
    if "heladera" not in nombre or re.search(r"\b(cava|exhibidora|frigobar|repuesto|burlete|placa)\b", nombre):
        return False
    partes = [nombre]
    for clave in p.get("allSpecifications") or []:
        for valor in p.get(clave) or []:
            c, v = normalizar(clave), normalizar(valor)
            if v.strip() in ("si", "yes"):
                partes.append(c)
            elif v.strip() != "no":
                partes.append(f"{c} {v}" if "inverter" not in c else v)
    texto = " | ".join(partes)
    return bool(re.search(r"no[\s-]?frost", texto)) and "inverter" in texto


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


def traer_heladeras(tienda):
    base = tienda["url"].rstrip("/")
    url = f"{base}/api/catalog_system/pub/products/search"
    productos, estado = [], []
    with requests.Session() as s:
        for filtro in (f"P:[{HELADERA_MIN} TO {HELADERA_MAX}]", None):
            for desde in range(0, 500, 50):
                params = {"ft": "heladera", "_from": desde, "_to": desde + 49}
                if filtro:
                    params["fq"] = filtro
                try:
                    r = s.get(url, params=params, headers=HEADERS, timeout=10)
                    data = r.json() if r.status_code in (200, 206) else None
                except (requests.RequestException, ValueError) as e:
                    estado.append(type(e).__name__)
                    break
                if not isinstance(data, list):
                    estado.append(f"HTTP {r.status_code}")
                    break
                productos += data
                if len(data) < 50:
                    break
            if productos:
                break
    return tienda, productos, estado


def escanear_heladeras_prioritarias(tiendas, vistos, dry_run=False):
    print(f"\n🧊 === BARRIDO HELADERAS NO FROST INVERTER ({pesos(HELADERA_MIN)} - {pesos(HELADERA_MAX)}) ===", flush=True)
    total = 0
    with ThreadPoolExecutor(max_workers=8) as ex, requests.Session() as sesion:
        for fut in as_completed([ex.submit(traer_heladeras, t) for t in tiendas]):
            tienda, productos, estado = fut.result()
            motivos = Counter()
            for p in productos:
                if not es_heladera_buscada(p):
                    motivos["no_coincide"] += 1
                    continue
                o = mejor_oferta(p)
                if not o:
                    motivos["sin_stock"] += 1
                    continue
                if not HELADERA_MIN <= o["precio"] <= HELADERA_MAX:
                    motivos["fuera_de_precio"] += 1
                    continue
                clave = f"heladera_directa::{p.get('link')}"
                previo = vistos.get(clave)
                if isinstance(previo, dict) and o["precio"] > previo.get("precio", 0) * 0.97:
                    motivos["ya_avisada"] += 1
                    continue
                if hasattr(core, "verificar_precio_y_stock_real"):
                    real = core.verificar_precio_y_stock_real(sesion, tienda["url"], o["sku"], o["seller"])
                    if not isinstance(real, (int, float)) or not (HELADERA_MIN <= real <= HELADERA_MAX):
                        motivos["checkout_no_confirma"] += 1
                        continue
                    o["precio"] = real
                desc = round((1 - o["precio"] / o["lista"]) * 100) if o["lista"] > o["precio"] else 0
                extra = f" (lista {pesos(o['lista'])}, -{desc}%)" if desc else ""
                vende = f"\n🏪 Vende: {html.escape(o['vende'])}" if str(o["seller"]) != "1" else ""
                if dry_run:
                    print(f"   🧪 [DRY-RUN] {tienda['nombre']} | {pesos(o['precio'])}{extra} | {p.get('productName', '')[:60]}", flush=True)
                    motivos["SIMULADA"] += 1
                    total += 1
                    continue
                try:
                    core.enviar_telegram(
                        f"🧊 <b>HELADERA TARGET ({html.escape(tienda['nombre'])})</b>\n"
                        f"{html.escape(p.get('productName', ''))}\n"
                        f"💰 <b>{pesos(o['precio'])}</b>{extra}{vende}\n"
                        f"🔗 {html.escape(p.get('link', ''))}"
                    )
                except Exception as e:
                    motivos["error_telegram"] += 1
                    print(f"   ⚠️ Telegram: {e}", flush=True)
                    continue
                vistos[clave] = {"exp": time.time() + TTL_HELADERA, "precio": o["precio"]}
                motivos["ENVIADA"] += 1
                total += 1
            print(f"   · {tienda['nombre']}: {len(productos)} prods | {dict(motivos)} {estado or ''}", flush=True)
    print(f"🧊 === FIN: {total} enviadas ===\n", flush=True)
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
    parser.add_argument("--dry-run", action="store_true", help="Simula heladeras sin enviar Telegram ni guardar archivos")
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
