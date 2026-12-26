import argparse
import hashlib
import html
import json
import os
import random
import re
import time
import urllib.parse

import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv

try:
    from curl_cffi import requests as cffi_requests
except Exception:
    cffi_requests = None

# ==============================================================================
# MONITOR LOCAL DE MERCADO LIBRE (IP RESIDENCIAL / PC DEL USUARIO)
# ------------------------------------------------------------------------------
# Corre únicamente en tu PC (no en GitHub Actions, donde ML bloquea IPs de nube).
# Lee búsquedas filtradas desde ml_busquedas.json, revisa 1-2 páginas de manera
# cortés, corta limpio si aparece login/CAPTCHA (nunca evade controles) y manda
# alertas con foto y bloque "Listo para X:" a tu Telegram.
# ==============================================================================
CONFIG_DEFAULT = "ml_busquedas.json"
ARCHIVO_VISTOS = "vistos_ml_local.json"
TTL_ENVIADO = 48 * 3600        # 48h cooldown
REAVISO_CAIDA_EXTRA = 0.85     # Reavisa si baja >=15% extra
TIMEOUT_REQ = 15

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    "Accept-Language": "es-AR,es;q=0.9",
}

WALL_RE = re.compile(
    r"(?:account-verification|suspicious_traffic|security/check|/jms/mla/lgz/login|"
    r"gz/account-verification|g-recaptcha|hcaptcha|cf-turnstile|altcha|"
    r"para continuar,?\s+ingres[aá]\s+a\s+tu\s+cuenta|"
    r"necesitamos\s+validar\s+que\s+no\s+sos\s+un\s+robot)",
    re.IGNORECASE,
)


def pesos(x):
    return f"${round(x):,.0f}".replace(",", ".")


def cargar_json(ruta, default):
    if os.path.exists(ruta):
        try:
            with open(ruta, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError):
            return default
    return default


def guardar_json(ruta, data):
    tmp = f"{ruta}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    os.replace(tmp, ruta)


def _limpiar_url_busqueda(url):
    return url.split("#", 1)[0].strip()


def _aplicar_afiliado_ml(url):
    if not url or not url.startswith(("http://", "https://")):
        return url
    matt_word = os.getenv("ML_MATT_WORD", "").strip()
    matt_tool = os.getenv("ML_MATT_TOOL", "").strip()
    if not matt_word and not matt_tool:
        return url
    parts = urllib.parse.urlsplit(url)
    params = dict(urllib.parse.parse_qsl(parts.query, keep_blank_values=True))
    if matt_word:
        params["matt_word"] = matt_word
    if matt_tool:
        params["matt_tool"] = matt_tool
    return urllib.parse.urlunsplit((parts.scheme, parts.netloc, parts.path, urllib.parse.urlencode(params), ""))


def _limpiar_link_producto(url):
    if not url:
        return ""
    sin_frag = url.split("#", 1)[0]
    limpio = sin_frag.split("?", 1)[0].strip()
    return _aplicar_afiliado_ml(limpio)


def _extraer_mla_id(url):
    m = re.search(r"(MLA-?\d+)", url or "", re.IGNORECASE)
    if m:
        return m.group(1).upper().replace("-", "")
    return ""


def _parsear_entero_precio(texto):
    digs = re.sub(r"[^\d]", "", texto or "")
    return int(digs) if digs else 0


def _es_pared_antibot(final_url, status_code, html_text):
    if status_code in (403, 429):
        return f"HTTP {status_code}"
    low_url = (final_url or "").lower()
    if any(tok in low_url for tok in ("account-verification", "/login", "suspicious_traffic", "captcha")):
        return f"redirección a verificación/login ({final_url[:70]})"
    if html_text and WALL_RE.search(html_text):
        return "detección de login wall o CAPTCHA"
    return ""


def _fetch_pagina(url, session):
    """Realiza GET cortés; usa curl_cffi si está disponible para TLS estándar de navegador."""
    if cffi_requests is not None:
        try:
            r = cffi_requests.get(url, headers=HEADERS, impersonate="chrome", timeout=TIMEOUT_REQ, allow_redirects=True)
            return r.status_code, str(r.url), r.text
        except Exception:
            pass
    r = session.get(url, headers=HEADERS, timeout=TIMEOUT_REQ, allow_redirects=True)
    return r.status_code, str(r.url), r.text


def _detectar_tienda_oficial(card):
    seller_el = card.select_one(".poly-component__seller, .ui-search-official-store-label")
    seller_txt = seller_el.get_text(" ", strip=True) if seller_el else ""
    seller_html = str(seller_el).lower() if seller_el else ""
    card_html = str(card).lower()

    vendedor = re.sub(r"^\s*por\s+", "", seller_txt, flags=re.IGNORECASE).strip()

    tiene_badge = any(
        tok in seller_html or tok in card_html
        for tok in (
            "poly-component__verified",
            "verified-badge",
            "official-store",
            "official_store",
            "tienda oficial",
            "ui-search-official-store-label",
            "poly_verified",
            "icon-verified",
        )
    )
    if not tiene_badge and seller_el:
        if seller_el.select_one("svg, img[alt*='oficial' i], img[alt*='verific' i]"):
            tiene_badge = True

    return bool(tiene_badge), vendedor


def _extraer_precio_card(card):
    # Precio actual (nunca leer dentro de .poly-price__installments para evitar cuotas)
    current_el = card.select_one(".poly-price__current, .ui-search-price__second-line")
    precio = 0
    if current_el:
        frac = current_el.select_one(".andes-money-amount__fraction")
        if frac:
            precio = _parsear_entero_precio(frac.get_text())

    if not precio:
        # Fallback excluyendo explícitamente bloques de cuotas
        for el in card.select(".andes-money-amount"):
            if el.find_parent(class_=re.compile(r"installment|cuota|previous|discount", re.I)):
                continue
            if el.name == "s":
                continue
            frac = el.select_one(".andes-money-amount__fraction")
            if frac:
                precio = _parsear_entero_precio(frac.get_text())
                if precio > 0:
                    break

    precio_lista = precio
    old_el = card.select_one("s.andes-money-amount .andes-money-amount__fraction, .andes-money-amount--previous .andes-money-amount__fraction")
    if old_el:
        pl = _parsear_entero_precio(old_el.get_text())
        if pl > precio:
            precio_lista = pl

    desc = 0
    if precio_lista > precio > 0:
        desc = round(((precio_lista - precio) / precio_lista) * 100)
    else:
        desc_el = card.select_one(".andes-money-amount__discount, .poly-price__disc_label")
        if desc_el:
            m = re.search(r"(\d+)\s*%", desc_el.get_text())
            if m:
                desc = int(m.group(1))

    return precio, precio_lista, desc


def parsear_listado_ml(html_text):
    soup = BeautifulSoup(html_text, "html.parser")
    cards = soup.select(".poly-card, li.ui-search-layout__item, div.ui-search-result__wrapper")
    items = []
    vistos_uid = set()

    for card in cards:
        title_el = card.select_one("a.poly-component__title, .poly-component__title, h2.ui-search-item__title, h3.poly-component__title-wrapper a")
        if not title_el:
            continue

        titulo = html.unescape(title_el.get_text(" ", strip=True))
        if not titulo:
            continue

        link_el = title_el if title_el.name == "a" and title_el.get("href") else card.select_one("a[href*='mercadolibre.com.ar']")
        if not link_el:
            continue

        href = (link_el.get("href") or "").strip()
        # Evitar links de tracking/clicks sin MLA real cuando haya alternativa
        link = _limpiar_link_producto(href)
        mla = _extraer_mla_id(link)
        uid = f"ML_{mla}" if mla else f"ML_{hashlib.md5(titulo.lower().encode('utf-8')).hexdigest()[:12]}"
        if uid in vistos_uid:
            continue
        vistos_uid.add(uid)

        precio, precio_lista, descuento = _extraer_precio_card(card)
        if precio <= 0:
            continue

        es_oficial, vendedor = _detectar_tienda_oficial(card)

        img_el = card.select_one("img.poly-component__picture, img.ui-search-result-image__element, img")
        imagen = None
        if img_el:
            for attr in ("data-src", "src"):
                raw = (img_el.get(attr) or "").strip()
                if raw.startswith("http"):
                    imagen = raw
                    break

        items.append({
            "uid": uid,
            "titulo": titulo,
            "precio": precio,
            "precio_lista": precio_lista,
            "descuento": descuento,
            "link": link,
            "imagen": imagen,
            "es_tienda_oficial": es_oficial,
            "vendedor": vendedor,
        })

    # Buscar link a la página siguiente
    next_el = soup.select_one("li.andes-pagination__button--next a[href], a.andes-pagination__link[title*='Siguiente' i]")
    next_url = _limpiar_url_busqueda(next_el.get("href", "")) if next_el else ""
    return items, next_url


def evaluar_item_ml(item, cfg):
    titulo_low = item["titulo"].lower()
    precio = item["precio"]
    precio_max = cfg.get("precio_max") or 0

    if precio <= 0:
        return False, "precio_invalido"
    if precio_max and precio > precio_max:
        return False, "sobre_precio_max"
    if cfg.get("solo_tienda_oficial") and not item["es_tienda_oficial"]:
        return False, "no_es_tienda_oficial"

    for bad in cfg.get("excluir") or []:
        if str(bad).lower() in titulo_low:
            return False, f"excluido:{bad}"

    incluir = [str(w).lower() for w in (cfg.get("incluir") or []) if str(w).strip()]
    if incluir and not any(w in titulo_low for w in incluir):
        return False, "sin_keyword_incluir"

    return True, "ok"


def construir_texto_x(item, etiqueta):
    """Genera bloque limpio igual a tiendas.py: sin hashtags, sin muletillas y sin 6 cuotas."""
    lineas = [
        "🔥 Oferta en Mercado Libre",
        item["titulo"],
    ]
    if item["precio_lista"] > item["precio"] and item["descuento"] >= 5:
        lineas.append(f"💰 {pesos(item['precio'])} (lista {pesos(item['precio_lista'])}, -{item['descuento']}%)")
    else:
        lineas.append(f"💰 {pesos(item['precio'])}")

    cuerpo = "\n".join(lineas)
    link = item.get("link") or ""
    sufijo = f"\n\n👉 {link}" if link else ""
    largo_x = len(cuerpo) + (len("\n\n👉 ") + 23 if link else 0)
    if largo_x > 275 and link:
        margen = 275 - (len("\n\n👉 ") + 23) - 3
        if margen > 30:
            cuerpo = cuerpo[:margen].rstrip() + "..."
    return cuerpo + sufijo


def enviar_telegram_ml(token, chat_id, item, cfg):
    etiqueta = cfg.get("etiqueta") or cfg.get("nombre") or "MERCADO LIBRE"
    vendedor_line = ""
    if item.get("vendedor"):
        marca = "✔ Tienda Oficial" if item["es_tienda_oficial"] else "Vendedor"
        vendedor_line = f"🏪 {marca}: {html.escape(item['vendedor'])}\n"

    lista_line = ""
    if item["precio_lista"] > item["precio"]:
        lista_line = f"💸 Antes: <s>{pesos(item['precio_lista'])}</s> (-{item['descuento']}%)\n"

    mensaje = (
        f"🛒 <b>Hallazgo Mercado Libre</b>\n"
        f"📂 {html.escape(etiqueta)}\n\n"
        f"📦 <b>{html.escape(item['titulo'])}</b>\n"
        f"{lista_line}"
        f"💰 <b>Precio: {pesos(item['precio'])}</b>\n"
        f"{vendedor_line}\n"
        f"🔗 <a href='{html.escape(item['link'], quote=True)}'>Ver en Mercado Libre</a>"
    )
    listo_x = f"<pre>{html.escape(construir_texto_x(item, etiqueta))}</pre>"

    foto = item.get("imagen")
    ok = False
    if foto:
        try:
            r = requests.post(
                f"https://api.telegram.org/bot{token}/sendPhoto",
                json={"chat_id": chat_id, "photo": foto, "caption": mensaje[:1024], "parse_mode": "HTML"},
                timeout=15,
            )
            ok = r.status_code == 200
        except requests.RequestException:
            ok = False

    if not ok:
        r = requests.post(
            f"https://api.telegram.org/bot{token}/sendMessage",
            json={"chat_id": chat_id, "text": mensaje, "parse_mode": "HTML", "disable_web_page_preview": False},
            timeout=15,
        )
        ok = r.status_code == 200

    if ok:
        requests.post(
            f"https://api.telegram.org/bot{token}/sendMessage",
            json={"chat_id": chat_id, "text": f"📋 <b>Listo para X:</b>\n{listo_x}", "parse_mode": "HTML", "disable_web_page_preview": True},
            timeout=15,
        )
    return ok


def correr_pasada(config_path, dry_run=False):
    load_dotenv()
    token = os.getenv("TELEGRAM_BOT_TOKEN") or os.getenv("TELEGRAM_TOKEN", "")
    chat_id = os.getenv("TELEGRAM_CHAT_ID") or os.getenv("CHAT_ID", "")

    if not dry_run and (not token or not chat_id):
        print("⚠️ Faltan TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID en .env (corriendo como --dry-run).", flush=True)
        dry_run = True

    busquedas = cargar_json(config_path, [])
    activas = [b for b in busquedas if isinstance(b, dict) and b.get("activo")]
    if not activas:
        print(f"ℹ️ No hay búsquedas activas en {config_path}.", flush=True)
        return 0

    vistos = cargar_json(ARCHIVO_VISTOS, {})
    ahora = time.time()
    vistos = {k: v for k, v in vistos.items() if isinstance(v, dict) and v.get("exp", 0) > ahora}

    total_enviadas = 0

    with requests.Session() as session:
        for cfg in activas:
            nombre = cfg.get("nombre", "Sin nombre")
            url_actual = _limpiar_url_busqueda(cfg.get("url", ""))
            max_pag = max(1, min(4, int(cfg.get("max_paginas", 4))))
            max_alertas = int(cfg.get("max_alertas", 5))
            if not url_actual:
                continue

            print(f"\n🔎 ML Local: {nombre} (hasta {max_pag} págs)...", flush=True)
            recolectados = []
            vistas_pagina = set()

            for pag in range(1, max_pag + 1):
                if not url_actual or url_actual in vistas_pagina:
                    break
                vistas_pagina.add(url_actual)

                try:
                    status, final_url, body = _fetch_pagina(url_actual, session)
                except Exception as e:
                    print(f"   ⚠️ Error de red en pág {pag}: {e}", flush=True)
                    break

                bloqueo = _es_pared_antibot(final_url, status, body)
                if bloqueo:
                    print(f"   🛑 Corte limpio en '{nombre}': {bloqueo}. No se intenta evadir el control.", flush=True)
                    break

                items, next_url = parsear_listado_ml(body)
                print(f"   • Pág {pag}: {len(items)} publicaciones leídas", flush=True)
                recolectados.extend(items)

                if pag < max_pag:
                    if not next_url:
                        break
                    url_actual = next_url
                    time.sleep(random.uniform(3.0, 5.0))

            # Ordenar de menor precio a mayor y filtrar
            recolectados.sort(key=lambda x: x["precio"])
            enviadas_cfg = 0
            for item in recolectados:
                if enviadas_cfg >= max_alertas:
                    break
                ok, motivo = evaluar_item_ml(item, cfg)
                if not ok:
                    continue

                reg = vistos.get(item["uid"])
                if isinstance(reg, dict) and reg.get("exp", 0) > ahora:
                    p_prev = reg.get("precio")
                    if not (p_prev and item["precio"] <= p_prev * REAVISO_CAIDA_EXTRA):
                        continue

                if dry_run:
                    marca = "OFICIAL" if item["es_tienda_oficial"] else "común"
                    print(f"   [DRY-RUN] {item['titulo'][:55]} | {pesos(item['precio'])} | {marca} ({item['vendedor']}) | {item['link']}", flush=True)
                    enviadas_cfg += 1
                    total_enviadas += 1
                else:
                    if enviar_telegram_ml(token, chat_id, item, cfg):
                        vistos[item["uid"]] = {"exp": ahora + TTL_ENVIADO, "precio": item["precio"]}
                        enviadas_cfg += 1
                        total_enviadas += 1
                        print(f"   📤 ML enviada: {item['titulo'][:50]} | {pesos(item['precio'])}", flush=True)
                        time.sleep(1.0)

            print(f"   -> {nombre}: {enviadas_cfg} alertas", flush=True)
            time.sleep(random.uniform(2.0, 3.5))

    if not dry_run:
        guardar_json(ARCHIVO_VISTOS, vistos)

    print(f"\n✅ Pasada ML Local finalizada. Alertas: {total_enviadas}", flush=True)
    return total_enviadas


def main():
    parser = argparse.ArgumentParser(description="Monitor local de Mercado Libre para PC residencial")
    parser.add_argument("--config", default=CONFIG_DEFAULT, help="Archivo JSON de búsquedas (default: ml_busquedas.json)")
    parser.add_argument("--dry-run", action="store_true", help="Muestra hallazgos en consola sin mandar a Telegram")
    parser.add_argument("--reset", action="store_true", help="Borra vistos_ml_local.json antes de correr")
    parser.add_argument("--loop", type=int, default=0, help="Repetir cada N minutos (0 = una sola pasada)")
    args = parser.parse_args()

    if args.reset and not args.dry_run and os.path.exists(ARCHIVO_VISTOS):
        os.remove(ARCHIVO_VISTOS)
        print("🧹 Estado vistos_ml_local.json reseteado.", flush=True)

    if args.loop > 0:
        while True:
            correr_pasada(args.config, dry_run=args.dry_run)
            print(f"⏳ Próxima revisión en {args.loop} minutos...", flush=True)
            time.sleep(args.loop * 60)
    else:
        correr_pasada(args.config, dry_run=args.dry_run)


if __name__ == "__main__":
    main()
