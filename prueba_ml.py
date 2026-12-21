
import requests

url = "https://api.mercadolibre.com/sites/MLA"

try:
    respuesta = requests.get(url, timeout=20)
    respuesta.raise_for_status()

    datos = respuesta.json()

    print("¡CONEXION EXITOSA!")
    print("Mercado Libre:", datos.get("name"))
    print("Pais:", datos.get("id"))
    print("Moneda:", datos.get("default_currency_id"))

except requests.RequestException as error:
    print("Error de conexion:", error)
