import argparse
import json
import re
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor, as_completed

import tiendas as core

core.ARCHIVO_VISTOS = "vistos_varios.json"
core.ARCHIVO_HISTORIAL = "historial_varios.json"
core.ARCHIVO_TURNOS = "turnos_varios.json"
core.MINUTOS_MAXIMOS = 12
core.MAX_COMP_POR_TIENDA = 25
core.MAX_ALERTAS_POR_TIENDA = 6
core.SEGUNDOS_POR_TIENDA = 90

ARCHIVO_BASE_DATOS = "base_varios.jsonl"

RUBROS_VARIOS = {
    "bebidas_cafe",
    "accesorios",
    "bazar",
    "outdoor",
    "libreria",
    "varios",
}

# Umbrales para rubros varios
DESCUENTO_MIN_GENERAL = 60
DESCUENTO_MIN_BARATO = 70           # Ticket < $20.000
DESCUENTO_MIN_MODA_VALIJAS = 65     # XL, valijas, mochilas, blanquería
DESCUENTO_MIN_SELLER_EXTERNO = 75   # Marketplace con seller != 1
UMBRAL_TICKET_BAJO = 20_000
CUBIERTA_MAX_PRECIO = 100_000

BASURA_RE = re.compile(
    r"\b(repuesto|burlete|sticker|calcomania|muestra|sample|bolsa\s+de\s+regalo|gift\s*card|"
    r"tarjeta\s+de\s+regalo|envase\s+vacio|caja\s+vacia|señalador|marcador\s+de\s+pagina)\b",
    re.IGNORECASE,
)

MODA_VALIJAS_RE = re.compile(
    r"\b(valijas?|carry\s*on|equipaje|mochila|cartera|billetera|riñonera|bolso|cinturon|"
    r"sabana|acolchado|cubrecama|frazada|mantel|cortina|almohadon|toalla|toallon)\b",
    re.IGNORECASE,
)


def normalizar(texto):
    t = unicodedata.normalize("NFKD", str(texto).lower())
    return "".join(c for c in t if not unicodedata.combining(c))


def solo_envio_internacional(producto):
    hay_local = False
    hay_inter = False
    for it in producto.get("items") or []:
        for s in it.get("sellers") or []:
            of = s.get("commertialOffer") or {}
            if (of.get("AvailableQuantity") or 0) <= 0 or (of.get("Price") or 0) <= 0:
                continue
            vende = normalizar(s.get("sellerName") or "")
            if "internacional" in vende:
                hay_inter = True
            else:
                hay_local = True
    return hay_inter and not hay_local


def registrar_en_base_datos(registro):
    with open(ARCHIVO_BASE_DATOS, "a", encoding="utf-8") as f:
        f.write(json.dumps(registro, ensure_ascii=False) + "\n")


def parchear_filtros_varios():
    original = getattr(core, "extraer_candidatos_oferta", None)
    if original is None:
        print("⚠️ core.extraer_candidatos_oferta no existe: filtros previos INACTIVOS", flush=True)
        return

    def filtrado(producto, base_url):
        nombre = normalizar(producto.get("productName", ""))
        if BASURA_RE.search(nombre):
            return None
        if "envio internacional" in nombre or solo_envio_internacional(producto):
            return None

        info = original(producto, base_url)
        if not info:
            return None

        vendedor = normalizar(info.get("seller_name") or "")
        if "internacional" in vendedor:
            return None

        seller_id = str(info.get("seller_id") or "")
        if seller_id and seller_id != "1" and info["descuento"] < DESCUENTO_MIN_SELLER_EXTERNO:
            return None

        # Cubiertas / neumáticos en Norauto: solo si son precio real de ganga
        if re.search(r"\b(cubierta|neumatico|neumaticos)\b", nombre) and info["precio"] > CUBIERTA_MAX_PRECIO:
            return None

        # Valijas, mochilas, carteras, blanquería
        if MODA_VALIJAS_RE.search(nombre) and info["descuento"] < DESCUENTO_MIN_MODA_VALIJAS:
            return None

        # Tickets bajos (< $20.000) exigen descuento fuerte
        if info["precio"] < UMBRAL_TICKET_BAJO and info["descuento"] < DESCUENTO_MIN_BARATO:
            return None

        if info["descuento"] < DESCUENTO_MIN_GENERAL:
            return None

        return info

    core.extraer_candidatos_oferta = filtrado


def main():
    parser = argparse.ArgumentParser(description="Scanner VTEX - Tiendas Varios")
    parser.add_argument("--reset", action="store_true", help="Borra vistos, historial y turnos de Varios")
    args = parser.parse_args()

    if args.reset:
        core.resetear_archivos_estado()
        print("🧹 Estado de Varios reiniciado.", flush=True)

    core.DESCUENTO_MINIMO = DESCUENTO_MIN_GENERAL
    core.DESCUENTO_MIN_SIN_COMP_GENERAL = DESCUENTO_MIN_GENERAL
    parchear_filtros_varios()

    activas = [
        t for t in core.TIENDAS_VTEX
        if t.get("escanear", True) and t["rubro"] in RUBROS_VARIOS
    ]
    print(f"📦 Varios Scanner: {len(activas)} tiendas activas", flush=True)

    vistos = core.limpiar_vistos_expirados(core.cargar_json(core.ARCHIVO_VISTOS, {}))
    historial = core.limpiar_historial_viejo(core.cargar_json(core.ARCHIVO_HISTORIAL, {}))
    turnos = core.cargar_json(core.ARCHIVO_TURNOS, {})

    inicio = time.time()
    core._deadline = inicio + core.MINUTOS_MAXIMOS * 60
    core._fallos_dominio.clear()
    core._enviados_titulo_precio.clear()

    alertas = 0
    resultados = []
    with ThreadPoolExecutor(max_workers=core.MAX_WORKERS_COMPETENCIA) as c_exec, \
         ThreadPoolExecutor(max_workers=min(core.MAX_WORKERS_TIENDAS, len(activas) or 1)) as t_exec:
        futuros = {
            t_exec.submit(core.escanear_una_tienda, t, c_exec, vistos, historial, turnos): t["nombre"]
            for t in activas
        }
        for fut in as_completed(futuros):
            nombre = futuros[fut]
            try:
                cnt, nom, rev = fut.result()
                alertas += cnt
                resultados.append((nom, cnt, rev))
            except Exception as e:
                print(f"   ⚠️ Error en {nombre}: {e!r}", flush=True)
                resultados.append((nombre, 0, 0))
            core.checkpoint(vistos, historial)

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
    print(f"\n✅ Varios finalizado en {round(time.time() - inicio)}s. Alertas: {alertas}", flush=True)


if __name__ == "__main__":
    main()
