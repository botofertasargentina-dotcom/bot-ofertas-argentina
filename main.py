import os
import json
import time
import statistics
import requests
from auth import obtener_token
from bot import enviar_telegram

# --- CONFIGURACIÓN GENERAL ---
DESCUENTO_MINIMO = 50        # Mínimo % de descuento real (original_price vs price)
LIMITE_POR_BUSQUEDA = 50     # Máximo permitido por request en ML (para calcular bien la mediana)
PRECIO_MINIMO_ARS = 5000     # Ignora accesorios muy baratos (fundas, cables, stickers, etc.)
MAX_ALERTAS_POR_CORRIDA = 20 # Tope para no spammear Telegram si aparecen muchas juntas
PAUSA_ENTRE_BUSQUEDAS = 0.5  # Segundos de pausa entre cada categoría para cuidar la API

ARCHIVO_VISTOS = "vistos.json"
ARCHIVO_HISTORIAL = "historial_precios.json"

# --- FILTRO ANTI-"FALSO DESCUENTO" ---
# El precio de la oferta debe ser menor o igual a este porcentaje de la mediana del listado.
# Ej: 0.85 significa que debe estar al menos un 15% por debajo del precio típico de esa búsqueda.
FACTOR_MEDIANA_REAL = 0.85

# --- 39 CATEGORÍAS Y BÚSQUEDAS (NO COMESTIBLES) ---
OBJETIVOS = [
    # --- ELECTRO & HOGAR ---
    {"nombre": "Electro Grandes", "q": "heladera lavarropas aire acondicionado microondas"},
    {"nombre": "Pequeños Electro", "q": "freidora aire cafetera licuadora batidora pava electrica"},
    {"nombre": "Limpieza del Hogar", "q": "aspiradora robot hidrolavadora mopa"},
    {"nombre": "Climatización", "q": "ventilador estufa caloventor split"},
    {"nombre": "Smart TV & Audio", "q": "smart tv barra de sonido parlante bluetooth jbl"},

    # --- CASA, DECO & BAZAR ---
    {"nombre": "Deco & Iluminación", "q": "lampara velador espejo cuadro reloj pared deco"},
    {"nombre": "Muebles & Oficina", "q": "silla ergonomica escritorio biblioteca mesa luz"},
    {"nombre": "Bazar & Cocina", "q": "juego de ollas sarten termolar stanley vasos"},
    {"nombre": "Blanquería", "q": "acolchado sabanas toallas almohada inteligente"},
    {"nombre": "Organización", "q": "organizador cajonera estante zapatero"},

    # --- PERFUMES & BELLEZA ---
    {"nombre": "Perfumes Hombre", "q": "perfume hombre eau de parfum original"},
    {"nombre": "Perfumes Mujer", "q": "perfume mujer eau de parfum original"},
    {"nombre": "Perfumes Importados", "q": "perfume importado carolina herrera dior paco rabanne"},
    {"nombre": "Perfumes Árabes", "q": "perfume arabe lattafa armaf"},
    {"nombre": "Skincare & Maquillaje", "q": "skincare serum crema facial maquillaje loreal maybelline"},
    {"nombre": "Cuidado Personal", "q": "planchita pelo secador pelo afeitadora electrica philips"},

    # --- JUGUETES, COLECCIONABLES & FIGURAS ---
    {"nombre": "Figuras de Acción", "q": "figura de accion marvel legends star wars dragon ball funko pop"},
    {"nombre": "Juguetes Generales", "q": "juguetes lego hasbro mattel hot wheels barbie"},
    {"nombre": "Juegos de Mesa", "q": "juego de mesa monopoly catan uno teg"},

    # --- TECNOLOGÍA, GAMER & PERIFÉRICOS ---
    {"nombre": "Celulares & Tablets", "q": "celular samsung motorola xiaomi iphone tablet"},
    {"nombre": "Notebooks & PC", "q": "notebook laptop ssd memoria ram"},
    {"nombre": "Computación Gamer", "q": "monitor gamer placa de video silla gamer gabinete"},
    {"nombre": "Periféricos", "q": "teclado mecanico mouse gamer auriculares microfono webcam"},
    {"nombre": "Consolas & Joysticks", "q": "playstation xbox nintendo switch joystick dualsense"},
    {"nombre": "Smartwatch & Accesorios", "q": "smartwatch reloj inteligente cargador inalambrico powerbank"},

    # --- ACCESORIOS DE VEHÍCULOS (AUTO & MOTO) ---
    {"nombre": "Accesorios Auto", "q": "stereo auto camara retroceso funda asiento alfombra auto"},
    {"nombre": "Mantenimiento Auto", "q": "compresor aire portatil cargador bateria cera pulidora auto"},
    {"nombre": "Accesorios Moto", "q": "casco moto guantes moto baul moto campera moto"},
    {"nombre": "Neumáticos & Repuestos", "q": "neumatico cubierta lampara led h7 auto"},

    # --- ZAPATILLAS, INDUMENTARIA & ACCESORIOS ---
    {"nombre": "Zapatillas de Marca", "q": "zapatillas nike adidas puma vans converse new balance"},
    {"nombre": "Indumentaria de Marca", "q": "campera buzo remera jean nike adidas levis lacoste"},
    {"nombre": "Mochilas & Valijas", "q": "mochila urbana valija viaje cartera bolso"},
    {"nombre": "Relojes & Anteojos", "q": "reloj casio g-shock anteojos de sol ray ban"},

    # --- HERRAMIENTAS & JARDÍN ---
    {"nombre": "Herramientas", "q": "taladro inalambrico amoladora caja herramientas bosch dewalt makita"},
    {"nombre": "Jardín & Aire Libre", "q": "bordeadora cortadora cesped parrilla reposera carpa camping"},

    # --- DEPORTES, FITNESS & MASCOTAS ---
    {"nombre": "Fitness & Deporte", "q": "mancuernas colchoneta bicicleta fija botella deportiva"},
    {"nombre": "Mascotas", "q": "cama perro rascador gato transportadora mascota bebedero"},

    # --- BEBÉS & LIBRERÍA ---
    {"nombre": "Bebés", "q": "cochecito bebe cuna practicuna silla auto bebe"},
    {"nombre": "Libros & Librería", "q": "libro bestseller manga set marcadores mochila escolar"},
]


def cargar_json(ruta, default):
    if os.path.exists(ruta):
        try:
            with open(ruta, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError):
            return default
    return default


def guardar_json(ruta, data):
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def buscar_productos(termino, token):
    url = "https://api.mercadolibre.com/sites/MLA/search"
    headers = {"Authorization": f"Bearer {token}"}
    params = {
        "q": termino,
        "limit": LIMITE_POR_BUSQUEDA,
        "sort": "relevance",
    }
    respuesta = requests.get(url, headers=headers, params=params, timeout=20)
    respuesta.raise_for_status()
    return respuesta.json().get("results", [])


def es_descuento_real(precio, precio_original, mediana_grupo, item_id, historial):
    # 1. Descuento >= 50% según Mercado Libre
    if not (precio and precio_original and precio_original > precio):
        return False, 0

    if precio < PRECIO_MINIMO_ARS:
        return False, 0

    descuento_ml = round(((precio_original - precio) / precio_original) * 100)
    if descuento_ml < DESCUENTO_MINIMO:
        return False, 0

    # 2. Comparación contra la mediana de los otros productos de esa misma búsqueda
    if mediana_grupo and precio > (mediana_grupo * FACTOR_MEDIANA_REAL):
        return False, descuento_ml

    # 3. Comparación contra nuestro historial propio (si ya lo vimos antes)
    minimo_historico = historial.get(item_id)
    if minimo_historico and precio >= minimo_historico:
        return False, descuento_ml

    return True, descuento_ml


def ejecutar_bot():
    print("Iniciando Bot Ofertas Argentina (Modo 50%+ Real - 39 Categorías)...")
    token = obtener_token()
    vistos = set(cargar_json(ARCHIVO_VISTOS, []))
    historial = cargar_json(ARCHIVO_HISTORIAL, {})
    alertas_enviadas = 0

    for objetivo in OBJETIVOS:
        if alertas_enviadas >= MAX_ALERTAS_POR_CORRIDA:
            print("Se alcanzó el tope de alertas por corrida.")
            break

        nombre_cat = objetivo["nombre"]
        termino = objetivo["q"]
        print(f"🔎 Revisando [{nombre_cat}] -> '{termino}'...")

        try:
            productos = buscar_productos(termino, token)
        except requests.RequestException as e:
            print(f"   ⚠️ Error consultando '{termino}': {e}")
            time.sleep(PAUSA_ENTRE_BUSQUEDAS)
            continue

        # Calculamos la mediana de precios válidos para tener una referencia real
        precios_validos = [
            p.get("price") for p in productos
            if p.get("price") and p.get("price") >= PRECIO_MINIMO_ARS
        ]
        mediana_grupo = statistics.median(precios_validos) if len(precios_validos) >= 5 else None

        for item in productos:
            if alertas_enviadas >= MAX_ALERTAS_POR_CORRIDA:
                break

            item_id = item.get("id")
            precio = item.get("price")
            precio_original = item.get("original_price")

            # Actualizamos siempre el mínimo histórico que vimos para este producto
            if item_id and precio and precio >= PRECIO_MINIMO_ARS:
                previo = historial.get(item_id)
                if previo is None or precio < previo:
                    historial[item_id] = precio

            if not item_id or item_id in vistos:
                continue

            es_real, descuento = es_descuento_real(
                precio, precio_original, mediana_grupo, item_id, historial
            )

            if es_real:
                titulo = item.get("title", "Sin título")
                link = item.get("permalink", "")
                condicion = "Nuevo" if item.get("condition") == "new" else "Usado"
                envio_gratis = "🚚 Envío gratis" if item.get("shipping", {}).get("free_shipping") else ""

                extra_ref = ""
                if mediana_grupo:
                    diff_mediana = round(((mediana_grupo - precio) / mediana_grupo) * 100)
                    extra_ref = f"\n📉 <b>{diff_mediana}% abajo</b> del promedio de la búsqueda"

                mensaje = (
                    f"🔥 <b>¡OFERTA REAL {descuento}% OFF!</b>\n"
                    f"🏷️ Categoría: <b>{nombre_cat}</b> ({condicion})\n\n"
                    f"📦 {titulo}\n"
                    f"💸 Antes: <s>${precio_original:,.0f}</s>\n"
                    f"💰 <b>Ahora: ${precio:,.0f}</b>"
                    f"{extra_ref}\n"
                    f"{envio_gratis}\n\n"
                    f"🔗 <a href='{link}'>Ver en Mercado Libre</a>"
                )
                enviar_telegram(mensaje)
                vistos.add(item_id)
                alertas_enviadas += 1
                time.sleep(1)

    guardar_json(ARCHIVO_VISTOS, list(vistos))
    guardar_json(ARCHIVO_HISTORIAL, historial)
    print(f"✅ Corrida finalizada. Alertas enviadas: {alertas_enviadas}")


if __name__ == "__main__":
    ejecutar_bot()


