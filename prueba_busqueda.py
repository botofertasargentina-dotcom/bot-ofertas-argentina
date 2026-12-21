import requests

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) BotOfertas/0.1",
    "Accept": "application/json",
}

URLS = [
    ("site_mla", "https://api.mercadolibre.com/sites/MLA"),
    ("search_auriculares", "https://api.mercadolibre.com/sites/MLA/search?q=auriculares&limit=5"),
    ("highlights_mla", "https://api.mercadolibre.com/highlights/MLA/category/MLA1648"),
]

for nombre, url in URLS:
    try:
        r = requests.get(url, headers=HEADERS, timeout=15)
        print(f"{nombre}: HTTP {r.status_code}")
        print("  respuesta:", r.text[:220].replace("\n", " "))
    except requests.RequestException as e:
        print(f"{nombre}: ERROR -> {e}")