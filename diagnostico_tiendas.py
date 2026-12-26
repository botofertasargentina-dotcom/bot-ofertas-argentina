import ast
import csv
import json
import os
import re
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from urllib.parse import urlparse

import requests

try:
    from curl_cffi import requests as cffi_requests
except Exception:
    cffi_requests = None

OUTPUT_CSV = "tiendas_estado.csv"
MAX_WORKERS = 12
TIMEOUT_REQ = 8
TIMEOUT_VTEX_PROBE = 6

HEADERS_JSON = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "es-AR,es;q=0.9,en;q=0.8",
}

HEADERS_HTML = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "es-AR,es;q=0.9,en;q=0.8",
}

TIENDAS_CANDIDATAS = [
    # Deportes / Calzado / Outdoor
    {"nombre": "Dexter", "url": "https://www.dexter.com.ar", "rubro": "deportes"},
    {"nombre": "Moov", "url": "https://www.moov.com.ar", "rubro": "deportes"},
    {"nombre": "Solo Deportes", "url": "https://www.solodeportes.com.ar", "rubro": "deportes"},
    {"nombre": "Open Sports", "url": "https://www.opensports.com.ar", "rubro": "deportes"},
    {"nombre": "Digital Sport", "url": "https://www.digitalsport.com.ar", "rubro": "deportes"},
    {"nombre": "Chelsea", "url": "https://www.chelsea.com.ar", "rubro": "deportes"},
    {"nombre": "Trip Store", "url": "https://www.tripstore.com.ar", "rubro": "deportes"},
    {"nombre": "Cristóbal Colón", "url": "https://www.cristobalcolon.com", "rubro": "deportes"},
    {"nombre": "Grimoldi", "url": "https://www.grimoldi.com", "rubro": "deportes"},
    {"nombre": "Adidas AR", "url": "https://www.adidas.com.ar", "rubro": "deportes"},
    {"nombre": "Nike AR", "url": "https://www.nike.com.ar", "rubro": "deportes"},
    {"nombre": "Puma AR", "url": "https://ar.puma.com", "rubro": "deportes"},
    {"nombre": "Reebok AR", "url": "https://www.reebok.com.ar", "rubro": "deportes"},
    {"nombre": "New Balance AR", "url": "https://www.newbalance.com.ar", "rubro": "deportes"},
    {"nombre": "Vans AR", "url": "https://www.vans.com.ar", "rubro": "deportes"},
    {"nombre": "Converse AR", "url": "https://www.converse.com.ar", "rubro": "deportes"},
    {"nombre": "Salomon AR", "url": "https://www.salomonstore.com.ar", "rubro": "deportes"},
    {"nombre": "Skechers AR", "url": "https://www.skechers.com.ar", "rubro": "deportes"},
    {"nombre": "Umbro AR", "url": "https://www.umbro.com.ar", "rubro": "deportes"},
    {"nombre": "Kappa AR", "url": "https://www.kappastore.com.ar", "rubro": "deportes"},
    {"nombre": "Olympikus AR", "url": "https://www.olympikus.com.ar", "rubro": "deportes"},
    {"nombre": "Montagne", "url": "https://www.montagne.com.ar", "rubro": "outdoor"},
    {"nombre": "Ansilta", "url": "https://www.ansilta.com", "rubro": "outdoor"},
    {"nombre": "The North Face AR", "url": "https://www.thenorthface.com.ar", "rubro": "outdoor"},
    {"nombre": "Columbia AR", "url": "https://www.columbiasportswear.com.ar", "rubro": "outdoor"},
    # Electro / Tecno / Oficiales
    {"nombre": "Megatone", "url": "https://www.megatone.net", "rubro": "electro"},
    {"nombre": "Musimundo", "url": "https://www.musimundo.com", "rubro": "electro"},
    {"nombre": "Casa del Audio", "url": "https://www.casadelaudio.com", "rubro": "electro"},
    {"nombre": "Hendel", "url": "https://www.hendel.com", "rubro": "electro"},
    {"nombre": "Rodó", "url": "https://www.rodo.com.ar", "rubro": "electro"},
    {"nombre": "Casa Silvia", "url": "https://www.casasilvia.com", "rubro": "electro"},
    {"nombre": "Bidcom", "url": "https://www.bidcom.com.ar", "rubro": "electro"},
    {"nombre": "Gadnic", "url": "https://www.gadnic.com.ar", "rubro": "electro"},
    {"nombre": "Start_", "url": "https://www.start.com.ar", "rubro": "electro"},
    {"nombre": "Tienda Newsan", "url": "https://www.tiendanewsan.com.ar", "rubro": "electro"},
    {"nombre": "Philips Store AR", "url": "https://www.tienda.philips.com.ar", "rubro": "electro"},
    {"nombre": "Peabody", "url": "https://www.peabody.com.ar", "rubro": "electro"},
    {"nombre": "Drean", "url": "https://www.drean.com.ar", "rubro": "electro"},
    {"nombre": "Midea Store AR", "url": "https://www.mideastore.com.ar", "rubro": "electro"},
    {"nombre": "Xiaomi Store AR", "url": "https://xiaomistore.com.ar", "rubro": "electro"},
    {"nombre": "JBL AR", "url": "https://www.jbl.com.ar", "rubro": "electro"},
    {"nombre": "HP Store AR", "url": "https://www.hp.com/ar-es/shop", "rubro": "electro"},
    {"nombre": "Lenovo AR", "url": "https://www.lenovo.com/ar/es", "rubro": "electro"},
    {"nombre": "Nespresso AR", "url": "https://www.nespresso.com/ar/es", "rubro": "electro"},
    {"nombre": "Tienda Personal", "url": "https://www.personal.com.ar", "rubro": "electro"},
    {"nombre": "Tienda Movistar", "url": "https://tiendaonline.movistar.com.ar", "rubro": "electro"},
    {"nombre": "Tienda Claro", "url": "https://tienda.claro.com.ar", "rubro": "electro"},
    {"nombre": "Tienda BNA+", "url": "https://www.tiendabna.com.ar", "rubro": "electro"},
    {"nombre": "Tienda Clic", "url": "https://www.tiendaclic.com.ar", "rubro": "electro"},
    {"nombre": "ICBC Mall", "url": "https://mall.icbc.com.ar", "rubro": "electro"},
    # Hardware / PC
    {"nombre": "Compra Gamer", "url": "https://compragamer.com", "rubro": "hardware"},
    {"nombre": "Libre Opción", "url": "https://www.libreopcion.com", "rubro": "hardware"},
    {"nombre": "Venex", "url": "https://www.venex.com.ar", "rubro": "hardware"},
    {"nombre": "Mexx", "url": "https://www.mexx.com.ar", "rubro": "hardware"},
    {"nombre": "FullH4rd", "url": "https://www.fullh4rd.com.ar", "rubro": "hardware"},
    {"nombre": "Maximus Gaming", "url": "https://www.maximus.com.ar", "rubro": "hardware"},
    {"nombre": "Gezatek", "url": "https://www.gezatek.com.ar", "rubro": "hardware"},
    {"nombre": "Maldito Hard", "url": "https://www.malditohard.com.ar", "rubro": "hardware"},
    {"nombre": "Hypergaming", "url": "https://www.hypergaming.com.ar", "rubro": "hardware"},
    {"nombre": "Acuario Insumos", "url": "https://www.acuarioinsumos.com.ar", "rubro": "hardware"},
    {"nombre": "Armytech", "url": "https://www.armytech.com.ar", "rubro": "hardware"},
    {"nombre": "XT-PC", "url": "https://www.xt-pc.com.ar", "rubro": "hardware"},
    # Perfumería / Fragancias / Juguetería
    {"nombre": "Parfumerie", "url": "https://www.parfumerie.com.ar", "rubro": "perfumeria"},
    {"nombre": "Perfumería Cortassa", "url": "https://www.cortassa.com.ar", "rubro": "perfumeria"},
    {"nombre": "Somos Los Juguetes", "url": "https://www.somoslosjuguetes.com", "rubro": "jugueteria"},
    # Indumentaria selectiva (sin kids)
    {"nombre": "Wrangler AR", "url": "https://www.wrangler.com.ar", "rubro": "indumentaria"},
    {"nombre": "Lee AR", "url": "https://www.lee.com.ar", "rubro": "indumentaria"},
    {"nombre": "Original Penguin AR", "url": "https://www.originalpenguin.com.ar", "rubro": "indumentaria"},
    {"nombre": "Lacoste AR", "url": "https://www.lacoste.com/ar", "rubro": "indumentaria"},
    {"nombre": "Bensimon", "url": "https://www.bensimon.com.ar", "rubro": "indumentaria"},
    {"nombre": "Prototype", "url": "https://www.prototype.com.ar", "rubro": "indumentaria"},
    {"nombre": "Key Biscayne", "url": "https://www.keybiscayne.com.ar", "rubro": "indumentaria"},
]

WAF_STRICT_RE = re.compile(
    r"(?:cf-browser-verification|__cf_chl_|challenge-platform|"
    r"<title[^>]*>[^<]*(?:just a moment|attention required|access denied|request blocked)[^<]*</title>|"
    r"_incapsula_resource|incapsula incident id|errors\.edgesuite\.net|"
    r"akamai reference #|perimeterx|px-captcha|datadome)",
    re.IGNORECASE,
)


def _cargar_constante_ast(ruta, nombre):
    with open(ruta, encoding="utf-8") as f:
        tree = ast.parse(f.read())
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id == nombre:
                    return ast.literal_eval(node.value)
    raise KeyError(f"No se encontró {nombre} en {ruta}")


def _cargar_tiendas_novtex():
    try:
        with open("novtex.py", encoding="utf-8") as f:
            tree = ast.parse(f.read())
        env = {}
        for node in tree.body:
            if isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name) and target.id in ("BASE_URL", "CATEGORIAS", "TIENDAS_NOVTEX"):
                        env[target.id] = eval(compile(ast.Expression(node.value), "novtex.py", "eval"), {"__builtins__": {}}, env)
        return env.get("TIENDAS_NOVTEX") or []
    except Exception:
        return [{"nombre": "Stock Center", "base_url": "https://www.stockcenter.com.ar", "dominio": "stockcenter.com.ar"}]


def normalizar_host(url):
    parsed = urlparse(url if "://" in url else f"https://{url}")
    host = parsed.netloc.lower().strip()
    if host.startswith("www."):
        host = host[4:]
    return host


def cargar_inventario():
    vtex = _cargar_constante_ast("tiendas.py", "TIENDAS_VTEX")
    rubros_varios = _cargar_constante_ast("tiendas_varios.py", "RUBROS_VARIOS")
    novtex_list = _cargar_tiendas_novtex()
    try:
        apis_list = _cargar_constante_ast("tiendas_api.py", "TIENDAS_API")
    except Exception:
        apis_list = []
    try:
        magento_list = _cargar_constante_ast("tiendas_magento.py", "TIENDAS_MAGENTO")
    except Exception:
        magento_list = []
    try:
        html_list = _cargar_constante_ast("tiendas_html.py", "TIENDAS_HTML")
    except Exception:
        html_list = []
    tiendanube_list = _cargar_constante_ast("tiendanube.py", "TIENDAS_TIENDANUBE")

    inventario = []
    hosts_vistos = set()

    def agregar(entry):
        host = normalizar_host(entry["url"])
        if host in hosts_vistos:
            return False
        hosts_vistos.add(host)
        inventario.append(entry)
        return True

    for t in vtex:
        rubro = t.get("rubro", "")
        if not t.get("escanear", True):
            estado = "desactivada_403"
        elif rubro == "electro":
            estado = "activa_electro"
        elif rubro in rubros_varios:
            estado = "activa_varios"
        else:
            estado = "activa_resto"
        agregar({
            "nombre": t["nombre"],
            "url": t["url"].rstrip("/"),
            "rubro": rubro,
            "plataforma": "vtex",
            "estado_scanner": estado,
            "tipo_probe": "vtex",
        })

    for t in novtex_list:
        agregar({
            "nombre": t["nombre"],
            "url": t["base_url"].rstrip("/"),
            "rubro": t.get("rubro", "deportes"),
            "plataforma": "sfcc",
            "estado_scanner": "activa_novtex",
            "tipo_probe": "candidata",
        })

    for t in apis_list:
        agregar({
            "nombre": t["nombre"],
            "url": t["url"].rstrip("/"),
            "rubro": t.get("rubro", "varios"),
            "plataforma": t.get("tipo", "api"),
            "estado_scanner": "activa_apis",
            "tipo_probe": "candidata",
        })

    for t in magento_list:
        agregar({
            "nombre": t["nombre"],
            "url": t["url"].rstrip("/"),
            "rubro": t.get("rubro", "varios"),
            "plataforma": "magento",
            "estado_scanner": "activa_magento",
            "tipo_probe": "candidata",
        })

    for t in html_list:
        agregar({
            "nombre": t["nombre"],
            "url": t["url"].rstrip("/"),
            "rubro": t.get("rubro", "varios"),
            "plataforma": t.get("metodo", "html_custom"),
            "estado_scanner": "activa_html",
            "tipo_probe": "candidata",
        })

    for t in tiendanube_list:
        agregar({
            "nombre": t["nombre"],
            "url": t["url"].rstrip("/"),
            "rubro": t.get("rubro", "coleccionables"),
            "plataforma": "tiendanube",
            "estado_scanner": "activa_tn",
            "tipo_probe": "candidata",
        })

    agregar({
        "nombre": "HardGamers",
        "url": "https://www.hardgamers.com.ar",
        "rubro": "hardware",
        "plataforma": "agregador",
        "estado_scanner": "activa_hg",
        "tipo_probe": "hardgamers",
    })

    agregar({
        "nombre": "Mercado Libre",
        "url": "https://www.mercadolibre.com.ar",
        "rubro": "marketplace",
        "plataforma": "mercadolibre",
        "estado_scanner": "manual_ml",
        "tipo_probe": "mercadolibre",
    })

    for c in TIENDAS_CANDIDATAS:
        agregar({
            "nombre": c["nombre"],
            "url": c["url"].rstrip("/"),
            "rubro": c["rubro"],
            "plataforma": "por_detectar",
            "estado_scanner": "candidata",
            "tipo_probe": "candidata",
        })

    return inventario


def _safe_get(url, headers, timeout, params=None):
    try:
        r = requests.get(url, headers=headers, params=params, timeout=timeout, allow_redirects=True)
        return r.status_code, r.text, dict(r.headers), None
    except requests.RequestException as e:
        return None, "", {}, type(e).__name__


def _safe_get_cffi(url, headers, timeout, params=None):
    if cffi_requests is None:
        return None, "", {}, "sin_curl_cffi"
    try:
        r = cffi_requests.get(
            url,
            headers=headers,
            params=params,
            timeout=timeout,
            allow_redirects=True,
            impersonate="chrome131",
        )
        return r.status_code, r.text, dict(r.headers), None
    except Exception as e:
        return None, "", {}, type(e).__name__


def _es_json_lista_no_vacia(texto):
    try:
        import json
        data = json.loads(texto)
        return isinstance(data, list) and len(data) > 0, len(data) if isinstance(data, list) else 0
    except Exception:
        return False, 0


def _es_waf_o_challenge(status, texto):
    if status in (403, 429, 503) and WAF_STRICT_RE.search(texto or ""):
        return True
    if status == 200 and len(texto or "") < 60000 and WAF_STRICT_RE.search(texto or ""):
        return True
    return False


def _probar_vtex_endpoints(base):
    legacy_url = f"{base}/api/catalog_system/pub/products/search"
    params = {"_from": 0, "_to": 4, "O": "OrderByBestDiscountDESC"}
    status, body, _, err = _safe_get(legacy_url, HEADERS_JSON, TIMEOUT_REQ, params=params)
    if status in (200, 206):
        ok, cnt = _es_json_lista_no_vacia(body)
        if ok:
            return "200/206" if status == 206 else "200", "vtex_legacy", f"{cnt} prods"
        return str(status), "vtex_legacy_vacio", "respuesta vacia"

    # Intelligent Search fallback
    is_url = f"{base}/_v/api/intelligent-search/product_search/trade-policy/1"
    is_status, is_body, _, _ = _safe_get(is_url, HEADERS_JSON, TIMEOUT_REQ, params={"count": 5, "page": 1})
    if is_status == 200:
        try:
            import json
            prods = json.loads(is_body).get("products")
            if isinstance(prods, list) and len(prods) > 0:
                return "200", "vtex_intelligent", f"IS {len(prods)} prods (legacy {status or err})"
        except Exception:
            pass

    if status == 403 and cffi_requests is not None:
        c_status, c_body, _, c_err = _safe_get_cffi(legacy_url, HEADERS_JSON, TIMEOUT_REQ, params=params)
        if c_status in (200, 206):
            ok, cnt = _es_json_lista_no_vacia(c_body)
            if ok:
                return f"{c_status}_cffi", "vtex_legacy_cffi", f"{cnt} prods con curl_cffi"
        if c_status == 403:
            return "403", "bloqueada_waf", "403 req y cffi"
        return str(c_status or c_err), "error_http", f"legacy {status}, cffi {c_status or c_err}"

    if status == 403:
        return "403", "bloqueada_waf", "403 legacy"
    if err:
        return "ERROR", "error_red", err
    return str(status), "error_http", f"legacy HTTP {status}"


def _probar_hardgamers(base):
    url = f"{base}/search?text=ssd+1tb"
    status, body, _, err = _safe_get(url, HEADERS_HTML, TIMEOUT_REQ)
    if err:
        return "agregador", "ERROR", "error_red", err
    cnt = len(re.findall(r'article[^>]*One-Bit-Product', body or "", re.I))
    if status == 200 and cnt > 0:
        return "agregador", "200", "hg_html", f"{cnt} prods en ssd 1tb"
    if status == 403 or _es_waf_o_challenge(status, body):
        return "agregador", str(status), "bloqueada_waf", "bloqueada HG"
    return "agregador", str(status), "hg_html_sin_items", f"cnt={cnt}"


def _probar_mercadolibre():
    notas = []
    # 1. API pública sin token
    pub_status, pub_body, _, pub_err = _safe_get(
        "https://api.mercadolibre.com/sites/MLA/search",
        HEADERS_JSON,
        TIMEOUT_REQ,
        params={"q": "auriculares", "limit": 3},
    )
    notas.append(f"pub_api={pub_status or pub_err}")

    # 2. API con OAuth client_credentials si están los secrets
    cid = os.getenv("ML_CLIENT_ID", "").strip()
    csec = os.getenv("ML_CLIENT_SECRET", "").strip()
    auth_status = None
    if cid and csec:
        try:
            rt = requests.post(
                "https://api.mercadolibre.com/oauth/token",
                data={"grant_type": "client_credentials", "client_id": cid, "client_secret": csec},
                timeout=TIMEOUT_REQ,
            )
            if rt.status_code == 200:
                tok = rt.json().get("access_token", "")
                hdr = dict(HEADERS_JSON, Authorization=f"Bearer {tok}")
                auth_status, auth_body, _, auth_err = _safe_get(
                    "https://api.mercadolibre.com/sites/MLA/search",
                    hdr,
                    TIMEOUT_REQ,
                    params={"q": "auriculares", "limit": 3},
                )
                extra = ""
                if auth_status == 200:
                    try:
                        extra = f"({len(json.loads(auth_body).get('results', []))} res)"
                    except Exception:
                        pass
                notas.append(f"oauth_api={auth_status or auth_err}{extra}")
            else:
                notas.append(f"oauth_token={rt.status_code}")
        except Exception as e:
            notas.append(f"oauth_err={type(e).__name__}")
    else:
        notas.append("oauth=sin_secrets")

    # 3. Web /ofertas
    web_status, web_body, _, web_err = _safe_get("https://www.mercadolibre.com.ar/ofertas", HEADERS_HTML, TIMEOUT_REQ)
    if web_status == 403 and cffi_requests is not None:
        cw_status, cw_body, _, cw_err = _safe_get_cffi("https://www.mercadolibre.com.ar/ofertas", HEADERS_HTML, TIMEOUT_REQ)
        web_tag = f"web={web_status}/cffi={cw_status or cw_err}"
        web_waf = _es_waf_o_challenge(cw_status, cw_body) or cw_status == 403
    else:
        web_tag = f"web={web_status or web_err}"
        web_waf = _es_waf_o_challenge(web_status, web_body) or web_status == 403
    if web_waf:
        web_tag += "(waf)"
    elif web_status == 200 and "captcha" in (web_body or "").lower()[:15000]:
        web_tag += "(posible_captcha)"
    notas.append(web_tag)

    http_summary = f"pub:{pub_status or pub_err}|oauth:{auth_status or '-'}|web:{web_status or web_err}"
    if auth_status == 200 or pub_status == 200:
        metodo = "ml_api_ok"
    elif web_status == 200 and not web_waf:
        metodo = "ml_web_revisar"
    else:
        metodo = "bloqueada_waf"
    return "mercadolibre", http_summary, metodo, " ; ".join(notas)


def _probar_candidata(entry):
    base = entry["url"].rstrip("/")
    parsed = urlparse(base)
    root = f"{parsed.scheme}://{parsed.netloc}"

    # 0. Compra Gamer API JSON directa
    if "compragamer.com" in root:
        cg_status, cg_body, _, cg_err = _safe_get(
            "https://static.compragamer.com/productos", HEADERS_JSON, TIMEOUT_REQ
        )
        if cg_status == 200:
            ok, cnt = _es_json_lista_no_vacia(cg_body)
            if ok:
                return "compragamer", "200", "compragamer_json", f"API JSON OK ({cnt} prods)"
        return "compragamer", str(cg_status or cg_err), "error_http", f"API CG {cg_status or cg_err}"

    # 1. Probar si es VTEX legacy directo
    legacy_url = f"{base}/api/catalog_system/pub/products/search"
    l_status, l_body, _, l_err = _safe_get(legacy_url, HEADERS_JSON, TIMEOUT_VTEX_PROBE, params={"_from": 0, "_to": 4})
    if l_status in (200, 206):
        ok, cnt = _es_json_lista_no_vacia(l_body)
        if ok:
            return "vtex", "200/206" if l_status == 206 else "200", "vtex_legacy", f"VTEX detectado ({cnt} prods)"

    # 2. Fetch home HTML
    via_cffi = False
    status, body, headers, err = _safe_get(base, HEADERS_HTML, TIMEOUT_REQ)
    if status == 403 and cffi_requests is not None:
        c_status, c_body, c_headers, c_err = _safe_get_cffi(base, HEADERS_HTML, TIMEOUT_REQ)
        if c_status == 200:
            status, body, headers, err = c_status, c_body, c_headers, None
            via_cffi = True
        elif c_status is not None:
            status, body, headers, err = c_status, c_body, c_headers, c_err

    if err and status is None:
        return entry["plataforma"], "ERROR", "error_red", err

    http_label = f"{status}_cffi" if via_cffi else str(status)
    low = (body or "").lower()

    if _es_waf_o_challenge(status, body) or status == 403:
        extra = "WAF/challenge" if _es_waf_o_challenge(status, body) else "HTTP 403"
        return entry["plataforma"], http_label, "bloqueada_waf", extra

    if status != 200:
        return entry["plataforma"], http_label, "error_http", f"HTTP {status}"

    # 3. Clasificar plataforma
    if "demandware" in low or "dwvar_" in low or 'id="productdata"' in low or "/sites-" in low:
        return "sfcc", http_label, "sfcc_html", "Compatible con novtex.py"

    if "vtexassets" in low or "vteximg" in low or "__runtime__" in low or "vtex.com.br" in low:
        is_url = f"{base}/_v/api/intelligent-search/product_search/trade-policy/1"
        is_status, is_body, _, _ = _safe_get(is_url, HEADERS_JSON, TIMEOUT_VTEX_PROBE, params={"count": 5, "page": 1})
        if is_status == 200:
            try:
                import json
                prods = json.loads(is_body).get("products")
                if isinstance(prods, list) and len(prods) > 0:
                    return "vtex", http_label, "vtex_intelligent", f"IS OK ({len(prods)} prods), legacy={l_status or l_err}"
            except Exception:
                pass
        return "vtex", http_label, "vtex_sin_legacy", f"legacy={l_status or l_err}"

    if "cdn.shopify.com" in low or "shopify.theme" in low or "shopify-section" in low:
        s_status, s_body, _, _ = _safe_get(f"{root}/products.json", HEADERS_JSON, TIMEOUT_VTEX_PROBE, params={"limit": 3})
        if s_status == 200:
            try:
                import json
                prods = json.loads(s_body).get("products")
                if isinstance(prods, list) and len(prods) > 0:
                    return "shopify", http_label, "shopify_json", f"products.json OK ({len(prods)} prods)"
            except Exception:
                pass
        return "shopify", http_label, "shopify_html", "sin products.json abierto"

    if "tiendanube" in low or "nuvemshop" in low or "d26lpennugtm8s.cloudfront.net" in low:
        return "tiendanube", http_label, "tiendanube_html", "HTML Tiendanube"

    if "wp-content/plugins/woocommerce" in low or "woocommerce" in low:
        w_status, w_body, _, _ = _safe_get(
            f"{root}/wp-json/wc/store/v1/products",
            HEADERS_JSON,
            TIMEOUT_VTEX_PROBE,
            params={"per_page": 3},
        )
        if w_status == 200:
            ok, cnt = _es_json_lista_no_vacia(w_body)
            if ok:
                return "woocommerce", http_label, "woo_store_api", f"Store API OK ({cnt} prods)"
        return "woocommerce", http_label, "woo_html", "sin Store API abierta"

    if "magento_" in low or "mage/cookies" in low or "static/version" in low or "x-magento-init" in low:
        return "magento", http_label, "magento_html", "HTML Magento"

    if 'type="application/ld+json"' in low or "application/ld+json" in low:
        return "custom", http_label, "html_jsonld", "HTML con JSON-LD"

    return "custom", http_label, "html_custom", f"len={len(body or '')}"


def probar_tienda(entry):
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    tipo = entry["tipo_probe"]
    if tipo == "vtex":
        http_actions, api_o_metodo, notas = _probar_vtex_endpoints(entry["url"])
        plataforma = "vtex"
    elif tipo == "hardgamers":
        plataforma, http_actions, api_o_metodo, notas = _probar_hardgamers(entry["url"])
    elif tipo == "mercadolibre":
        plataforma, http_actions, api_o_metodo, notas = _probar_mercadolibre()
    else:
        plataforma, http_actions, api_o_metodo, notas = _probar_candidata(entry)

    return {
        "nombre": entry["nombre"],
        "url": entry["url"],
        "rubro": entry["rubro"],
        "plataforma": plataforma,
        "estado_scanner": entry["estado_scanner"],
        "http_actions": http_actions,
        "api_o_metodo": api_o_metodo,
        "notas": notas,
        "ultima_prueba": ts,
    }


def _clave_orden(row):
    prioridad_estado = {
        "activa_electro": 0,
        "activa_resto": 1,
        "activa_varios": 2,
        "activa_novtex": 3,
        "activa_apis": 4,
        "activa_magento": 5,
        "activa_tn": 6,
        "activa_hg": 7,
        "manual_ml": 8,
        "desactivada_403": 9,
        "candidata": 10,
    }
    prioridad_metodo = {
        "vtex_legacy": 0,
        "vtex_legacy_cffi": 1,
        "vtex_intelligent": 2,
        "sfcc_html": 3,
        "shopify_json": 4,
        "woo_store_api": 5,
        "compragamer_json": 5,
        "tiendanube_html": 6,
        "magento_html": 7,
        "shopify_html": 8,
        "woo_html": 9,
        "html_jsonld": 10,
        "html_custom": 11,
        "vtex_sin_legacy": 12,
        "ml_api_ok": 13,
        "ml_web_revisar": 14,
        "bloqueada_waf": 20,
        "error_http": 21,
        "error_red": 22,
    }
    est = row["estado_scanner"]
    if est == "candidata":
        return (
            prioridad_estado.get(est, 9),
            prioridad_metodo.get(row["api_o_metodo"], 15),
            row["rubro"],
            row["nombre"].lower(),
        )
    return (
        prioridad_estado.get(est, 9),
        0,
        row["rubro"],
        row["nombre"].lower(),
    )


def imprimir_resumen(rows):
    print("\n" + "=" * 72)
    print("RESUMEN DIAGNOSTICO TIENDAS (desde GitHub Actions)")
    print("=" * 72)

    activas_mal = [
        r for r in rows
        if r["estado_scanner"].startswith("activa_")
        and r["api_o_metodo"] not in ("vtex_legacy", "vtex_intelligent", "hg_html", "sfcc_html", "html_jsonld", "html_custom", "magento_html", "shopify_json", "woo_store_api", "compragamer_json", "tiendanube_html")
    ]
    print(f"\n[1] Activas con problemas / 403 ({len(activas_mal)}):")
    for r in activas_mal:
        print(f"  - {r['nombre']} [{r['estado_scanner']}] -> {r['http_actions']} | {r['api_o_metodo']} | {r['notas']}")

    desact = [r for r in rows if r["estado_scanner"] == "desactivada_403"]
    print(f"\n[2] Desactivadas por 403 ({len(desact)}):")
    for r in desact:
        print(f"  - {r['nombre']} -> {r['http_actions']} | {r['api_o_metodo']} | {r['notas']}")

    cand = [r for r in rows if r["estado_scanner"] == "candidata"]
    grupos = [
        ("VTEX listas para sumar a TIENDAS_VTEX", ("vtex_legacy", "vtex_legacy_cffi", "vtex_intelligent")),
        ("SFCC / Demandware OK (listas para novtex.py)", ("sfcc_html",)),
        ("APIs JSON abiertas (Shopify / WooCommerce)", ("shopify_json", "woo_store_api")),
        ("HTML OK (Magento / Tiendanube / JSON-LD / Custom)", ("magento_html", "tiendanube_html", "shopify_html", "woo_html", "html_jsonld", "html_custom", "vtex_sin_legacy")),
        ("Bloqueadas 403 / WAF", ("bloqueada_waf",)),
        ("Errores HTTP / Red", ("error_http", "error_red")),
    ]
    idx = 3
    for titulo, metodos in grupos:
        items = [r for r in cand if r["api_o_metodo"] in metodos]
        print(f"\n[{idx}] {titulo} ({len(items)}):")
        for r in items:
            print(f"  - {r['nombre']} [{r['rubro']}] ({r['plataforma']}) -> {r['http_actions']} | {r['api_o_metodo']} | {r['notas']}")
        idx += 1

    ml = [r for r in rows if r["estado_scanner"] == "manual_ml"]
    print(f"\n[{idx}] Mercado Libre:")
    for r in ml:
        print(f"  - {r['http_actions']} | {r['api_o_metodo']} | {r['notas']}")
    print("=" * 72 + "\n")


def main():
    inicio = time.time()
    inventario = cargar_inventario()
    print(f"[START] Probando {len(inventario)} tiendas (curl_cffi={'SI' if cffi_requests else 'NO'})...")

    resultados = []
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as ex:
        futuros = {ex.submit(probar_tienda, e): e["nombre"] for e in inventario}
        for i, fut in enumerate(as_completed(futuros), 1):
            nom = futuros[fut]
            try:
                res = fut.result()
                resultados.append(res)
                print(f"  [{i:3}/{len(inventario)}] {res['nombre']:26} | {res['plataforma']:12} | {res['http_actions']:10} | {res['api_o_metodo']}")
            except Exception as e:
                print(f"  [{i:3}/{len(inventario)}] {nom:26} | ERROR {e!r}")
                resultados.append({
                    "nombre": nom,
                    "url": "",
                    "rubro": "",
                    "plataforma": "error",
                    "estado_scanner": "error",
                    "http_actions": "ERROR",
                    "api_o_metodo": "error_interno",
                    "notas": repr(e)[:120],
                    "ultima_prueba": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
                })

    resultados.sort(key=_clave_orden)

    campos = [
        "nombre", "url", "rubro", "plataforma", "estado_scanner",
        "http_actions", "api_o_metodo", "notas", "ultima_prueba",
    ]
    with open(OUTPUT_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=campos)
        writer.writeheader()
        writer.writerows(resultados)

    imprimir_resumen(resultados)
    print(f"[FIN] {OUTPUT_CSV} generado con {len(resultados)} filas en {round(time.time() - inicio, 1)}s.")


if __name__ == "__main__":
    main()
