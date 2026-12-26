import os
import re
import json
import time
import sqlite3
import urllib.robotparser
from datetime import datetime, timedelta
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

# --- Conexión segura con tu core (tiendas.py) ---
try:
    import tiendas as core
    TIENE_CORE = True
except Exception as e:
    print(f"[WARN] No se pudo importar tiendas.py ({e}). Se usará salida por consola.")
    core = None
    TIENE_CORE = False

# --- Configuración ---
BASE_URL = "https://www.stockcenter.com.ar"
DB_PATH = os.environ.get("STOCKCENTER_DB", "stockcenter_v2.db")
PAUSA_SEGUNDOS = 2.0
TTL_ALERTA_HORAS = 48
MAX_PRODUCTOS_POR_CORRIDA = 100
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0.0.0 Safari/537.36"
)

CATEGORIAS = [
    "/calzado/zapatillas",
    "/calzado/botines",
    "/calzado/running",
    "/calzado/training",
    "/calzado/basquet",
    "/calzado/urbano",
    "/hombre/calzado",
    "/mujer/calzado",
    "/hombre/indumentaria/remeras",
    "/hombre/indumentaria/buzos",
    "/hombre/indumentaria/camperas",
    "/hombre/indumentaria/pantalones",
    "/mujer/indumentaria/remeras",
    "/mujer/indumentaria/buzos",
    "/mujer/indumentaria/camperas",
    "/mujer/indumentaria/pantalones",
]

# Reglas alineadas a tiendas_resto.py
MARCAS_TOP = ("adidas", "puma", "reebok", "new balance", "under armour", "asics", "fila", "jordan")
PALABRAS_EXCLUIDAS = ("kids", "niño", "niña", "niños", "bebé", "bebe", "infantil", "junior", "jr", "ps ", "td ", "gs ")
PALABRAS_ALTO_OFF_75 = ("ojota", "sandalia", "chinela", "mochila", "bolso", "riñonera", "gorra", "media", "medias", "accesorio")
PALABRAS_BOTINES = ("botin", "botín", "botines")

session = requests.Session()
session.headers.update({
    "User-Agent": USER_AGENT,
    "Accept-Language": "es-AR,es;q=0.9,en;q=0.8",
})


# --- Robots.txt ---
def cargar_robots():
    rp = urllib.robotparser.RobotFileParser()
    rp.set_url(urljoin(BASE_URL, "/robots.txt"))
    try:
        rp.read()
    except Exception as e:
        print(f"[WARN] No se pudo leer robots.txt: {e}")
    return rp


def permitido(rp, url):
    try:
        return rp.can_fetch("*", url)
    except Exception:
        return True


# --- Base de datos SQLite ---
def init_db():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS productos (
            url TEXT PRIMARY KEY,
            nombre TEXT,
            marca TEXT,
            precio REAL,
            precio_lista REAL,
            ultima_actualizacion TEXT,
            ultima_alerta TEXT
        )
    """)
    conn.commit()
    return conn


def obtener_producto_db(conn, url):
    cur = conn.cursor()
    cur.execute(
        "SELECT precio, precio_lista, ultima_alerta FROM productos WHERE url = ?",
        (url,)
    )
    return cur.fetchone()


def guardar_producto_db(conn, url, nombre, marca, precio, precio_lista, ultima_alerta=None):
    ahora = datetime.utcnow().isoformat()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO productos (url, nombre, marca, precio, precio_lista, ultima_actualizacion, ultima_alerta)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(url) DO UPDATE SET
            nombre = excluded.nombre,
            marca = excluded.marca,
            precio = excluded.precio,
            precio_lista = excluded.precio_lista,
            ultima_actualizacion = excluded.ultima_actualizacion,
            ultima_alerta = COALESCE(excluded.ultima_alerta, productos.ultima_alerta)
    """, (url, nombre, marca, precio, precio_lista, ahora, ultima_alerta))
    conn.commit()


def en_cooldown_alerta(ultima_alerta_str):
    if not ultima_alerta_str:
        return False
    try:
        ultima = datetime.fromisoformat(ultima_alerta_str)
        return (datetime.utcnow() - ultima) < timedelta(hours=TTL_ALERTA_HORAS)
    except Exception:
        return False


# --- HTTP seguro ---
def fetch(url):
    time.sleep(PAUSA_SEGUNDOS)
    try:
        r = session.get(url, timeout=20)
        if r.status_code in (403, 429):
            print(f"[BLOQUEO] HTTP {r.status_code} en {url}. Cortando ejecución.")
            raise SystemExit(0)
        if r.status_code != 200:
            print(f"[SKIP] HTTP {r.status_code} en {url}")
            return None
        return r.text
    except requests.RequestException as e:
        print(f"[ERROR] {url}: {e}")
        return None


# --- Parsers ---
def limpiar_precio(valor):
    if valor is None:
        return None
    if isinstance(valor, (int, float)):
        return float(valor)
    texto = str(valor).strip()
    texto = re.sub(r"[^\d.,]", "", texto)
    if not texto:
        return None
    # Formato AR: 129.999,00 -> 129999.00
    if "," in texto and "." in texto:
        if texto.rfind(",") > texto.rfind("."):
            texto = texto.replace(".", "").replace(",", ".")
        else:
            texto = texto.replace(",", "")
    elif "." in texto:
        partes = texto.split(".")
        if len(partes[-1]) == 3:
            texto = texto.replace(".", "")
    elif "," in texto:
        partes = texto.split(",")
        if len(partes[-1]) == 2:
            texto = texto.replace(",", ".")
        else:
            texto = texto.replace(",", "")
    try:
        return float(texto)
    except ValueError:
        return None


def extraer_links_categoria(html):
    soup = BeautifulSoup(html, "html.parser")
    links = set()
    for a in soup.select("a[href]"):
        href = a["href"].split("?")[0]
        if href.endswith(".html") and "/on/demandware" not in href:
            full = urljoin(BASE_URL, href)
            if urlparse(full).netloc.endswith("stockcenter.com.ar"):
                links.add(full)
    return list(links)


def extraer_datos_producto(html, url):
    soup = BeautifulSoup(html, "html.parser")
    nombre = None
    marca = ""
    precio = None
    precio_lista = None

    # 1. JSON-LD (más limpio y estable)
    for script in soup.select('script[type="application/ld+json"]'):
        try:
            data = json.loads(script.string or "{}")
            items = data if isinstance(data, list) else [data]
            for item in items:
                if isinstance(item, dict) and item.get("@type") == "Product":
                    nombre = item.get("name") or nombre
                    b = item.get("brand")
                    if isinstance(b, dict):
                        marca = b.get("name") or marca
                    elif isinstance(b, str):
                        marca = b
                    offers = item.get("offers")
                    if isinstance(offers, dict):
                        precio = limpiar_precio(offers.get("price")) or precio
                    elif isinstance(offers, list) and offers:
                        precio = limpiar_precio(offers[0].get("price")) or precio
        except Exception:
            continue

    # 2. Fallbacks HTML Demandware
    if not nombre:
        h1 = soup.select_one("h1.product-name, h1")
        if h1:
            nombre = h1.get_text(strip=True)

    if precio is None:
        sel_precio = soup.select_one(".sales .value, .price .sales, [itemprop='price']")
        if sel_precio:
            precio = limpiar_precio(sel_precio.get("content") or sel_precio.get_text(strip=True))

    sel_lista = soup.select_one(".strike-through .value, .price .list .value, .price-list")
    if sel_lista:
        precio_lista = limpiar_precio(sel_lista.get("content") or sel_lista.get_text(strip=True))

    if not nombre or not precio or precio <= 0:
        return None

    if not precio_lista or precio_lista < precio:
        precio_lista = precio

    return {
        "url": url,
        "nombre": nombre,
        "marca": (marca or "").strip(),
        "precio": precio,
        "precio_lista": precio_lista,
    }


# --- Evaluación de filtros ---
def evaluar_oferta(prod, precio_anterior):
    nombre_low = prod["nombre"].lower()
    marca_low = prod["marca"].lower()
    precio = prod["precio"]
    lista = prod["precio_lista"]

    # 1. Excluir kids / niños
    if any(p in nombre_low for p in PALABRAS_EXCLUIDAS):
        return False, ""

    off_lista = round((1 - (precio / lista)) * 100) if lista > precio else 0
    baja_hist = round((1 - (precio / precio_anterior)) * 100) if (precio_anterior and precio_anterior > precio) else 0
    mejor_off = max(off_lista, baja_hist)

    # 2. Ojotas, mochilas, gorras y accesorios -> >= 75%
    if any(p in nombre_low for p in PALABRAS_ALTO_OFF_75):
        if mejor_off >= 75:
            return True, f"Accesorio/Ojota -{mejor_off}%"
        return False, ""

    # 3. Botines -> >= 65%
    if any(p in nombre_low for p in PALABRAS_BOTINES):
        if mejor_off >= 65:
            return True, f"Botines -{mejor_off}%"
        return False, ""

    # 4. Zapatillas -> topes de precio directo
    if "zapatilla" in nombre_low or "running" in nombre_low or "training" in nombre_low:
        if "nike" in marca_low or "nike" in nombre_low:
            if precio < 65000:
                return True, f"Zapatilla Nike < $65k"
        elif any(m in marca_low or m in nombre_low for m in MARCAS_TOP):
            if precio < 50000:
                return True, f"Zapatilla Marca Top < $50k"
        elif "topper" in marca_low or "topper" in nombre_low:
            if precio < 25000:
                return True, f"Zapatilla Topper < $25k"
        else:
            if precio < 30000:
                return True, f"Zapatilla < $30k"

    # 5. Caída real histórica >= 30%
    if baja_hist >= 30:
        return True, f"Bajó -{baja_hist}% vs historial"

    return False, ""


# --- Formato Telegram + Listo para X (sin hashtags, link = 23 chars) ---
def formatear_precio_ar(valor):
    return f"${int(round(valor)):,}".replace(",", ".")


def construir_mensaje(prod, motivo, precio_anterior=None):
    precio_txt = formatear_precio_ar(prod["precio"])
    lista_txt = formatear_precio_ar(prod["precio_lista"])
    off_txt = ""
    if prod["precio_lista"] > prod["precio"]:
        pct = round((1 - prod["precio"] / prod["precio_lista"]) * 100)
        off_txt = f" ({pct}% OFF vs {lista_txt})"

    hist_txt = ""
    if precio_anterior and precio_anterior > prod["precio"]:
        hist_txt = f"\nAntes en historial: {formatear_precio_ar(precio_anterior)}"

    # Bloque 1: alerta Telegram
    bloque_tg = (
        f"🔥 STOCK CENTER | {motivo}\n"
        f"{prod['nombre']}\n"
        f"Precio: {precio_txt}{off_txt}{hist_txt}\n"
        f"{prod['url']}"
    )

    # Bloque 2: listo para X (sin hashtags, link cuenta como 23 caracteres)
    titulo_x = prod["nombre"]
    if len(titulo_x) > 110:
        titulo_x = titulo_x[:107].rstrip() + "..."
    extra_off = ""
    if prod["precio_lista"] > prod["precio"]:
        pct = round((1 - prod["precio"] / prod["precio_lista"]) * 100)
        extra_off = f" (-{pct}%)"
    post_x = f"{titulo_x} a {precio_txt}{extra_off} en Stock Center.\n{prod['url']}"
    largo_x = len(post_x) - len(prod["url"]) + 23

    return f"{bloque_tg}\n\nListo para X ({largo_x}/280):\n{post_x}"


def enviar_alerta(mensaje):
    if TIENE_CORE and hasattr(core, "enviar_telegram_seguro"):
        core.enviar_telegram_seguro(mensaje)
    else:
        print("\n" + "=" * 60)
        print(mensaje)
        print("=" * 60 + "\n")


# --- Main ---
def main():
    print("[START] Stock Center scraper")
    rp = cargar_robots()
    conn = init_db()

    urls_productos = []
    vistos_sesion = set()

    for cat in CATEGORIAS:
        url_cat = urljoin(BASE_URL, cat)
        if not permitido(rp, url_cat):
            print(f"[ROBOTS] Bloqueado por robots.txt: {url_cat}")
            continue
        html = fetch(url_cat)
        if not html:
            continue
        encontrados = extraer_links_categoria(html)
        for u in encontrados:
            if u not in vistos_sesion:
                vistos_sesion.add(u)
                urls_productos.append(u)
        print(f"[CAT] {cat}: {len(encontrados)} links (acum: {len(urls_productos)})")
        if len(urls_productos) >= MAX_PRODUCTOS_POR_CORRIDA:
            break

    urls_productos = urls_productos[:MAX_PRODUCTOS_POR_CORRIDA]
    alertas_enviadas = 0

    for url in urls_productos:
        if not permitido(rp, url):
            continue
        html = fetch(url)
        if not html:
            continue
        prod = extraer_datos_producto(html, url)
        if not prod:
            continue

        prev = obtener_producto_db(conn, url)
        precio_anterior = prev[0] if prev else None
        ultima_alerta = prev[2] if prev else None

        es_oferta, motivo = evaluar_oferta(prod, precio_anterior)
        alerta_ts = None

        if es_oferta and not en_cooldown_alerta(ultima_alerta):
            msg = construir_mensaje(prod, motivo, precio_anterior)
            enviar_alerta(msg)
            alertas_enviadas += 1
            alerta_ts = datetime.utcnow().isoformat()

        guardar_producto_db(
            conn,
            prod["url"],
            prod["nombre"],
            prod["marca"],
            prod["precio"],
            prod["precio_lista"],
            ultima_alerta=alerta_ts,
        )

    conn.close()
    print(f"[FIN] Revisados: {len(urls_productos)} | Alertas enviadas: {alertas_enviadas}")


if __name__ == "__main__":
    main()
