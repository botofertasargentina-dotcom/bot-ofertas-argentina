
import requests

url = "https://api.mercadolibre.com/sites/MLA/search"

parametros = {
    "q": "auriculares",
    "limit": 5
}

try:
    respuesta = requests.get(
        url,
        params=parametros,
        timeout=30
    )

    print("CODIGO HTTP:", respuesta.status_code)
    print("RESPUESTA DE MERCADO LIBRE:")
    print(respuesta.text[:2000])

except requests.RequestException as error:
    print("ERROR:", error)
