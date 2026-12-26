import argparse
import base64
import hashlib
import json
import os
import secrets
import time
import urllib.parse
import webbrowser

import requests
from dotenv import load_dotenv

# ==============================================================================
# PRUEBA OFICIAL OAUTH DE USUARIO - MERCADO LIBRE (authorization_code + refresh)
# ------------------------------------------------------------------------------
# Autoriza tu propia cuenta una vez para obtener un access_token de usuario y
# verificar si tu app de ML Developers tiene acceso a /sites/MLA/search.
# Guarda el token en ml_user_token.json (ignorado por .gitignore).
# ==============================================================================
TOKEN_FILE = "ml_user_token.json"
AUTH_URL = "https://auth.mercadolibre.com.ar/authorization"
TOKEN_URL = "https://api.mercadolibre.com/oauth/token"
API_BASE = "https://api.mercadolibre.com"
TIMEOUT_REQ = 20


def generar_pkce():
    """Genera par (code_verifier, code_challenge) con método S256."""
    verifier = base64.urlsafe_b64encode(secrets.token_bytes(48)).decode("ascii").rstrip("=")
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    challenge = base64.urlsafe_b64encode(digest).decode("ascii").rstrip("=")
    return verifier, challenge


def extraer_codigo(entrada):
    """Extrae el parámetro 'code' desde una URL de redirección completa o devuelve el código suelto."""
    texto = (entrada or "").strip()
    if not texto:
        return ""
    if "code=" in texto:
        parsed = urllib.parse.urlparse(texto)
        qs = urllib.parse.parse_qs(parsed.query)
        if qs.get("code"):
            return qs["code"][0].strip()
        # Fallback si pegó solo "code=TG-..." sin dominio
        qs2 = urllib.parse.parse_qs(texto.lstrip("?"))
        if qs2.get("code"):
            return qs2["code"][0].strip()
    return texto


def cargar_token_cache():
    if os.path.exists(TOKEN_FILE):
        try:
            with open(TOKEN_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError):
            return None
    return None


def guardar_token_cache(datos):
    expires_at = time.time() + int(datos.get("expires_in", 21600)) - 300
    registro = {
        "access_token": datos.get("access_token", ""),
        "refresh_token": datos.get("refresh_token", ""),
        "user_id": datos.get("user_id"),
        "scope": datos.get("scope", ""),
        "expires_at": expires_at,
    }
    tmp = f"{TOKEN_FILE}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(registro, f, indent=2)
    os.replace(tmp, TOKEN_FILE)
    return registro


def refrescar_token(client_id, client_secret, refresh_token):
    payload = {
        "grant_type": "refresh_token",
        "client_id": client_id,
        "client_secret": client_secret,
        "refresh_token": refresh_token,
    }
    r = requests.post(TOKEN_URL, data=payload, timeout=TIMEOUT_REQ)
    if r.status_code != 200:
        print(f"⚠️ No se pudo refrescar el token (HTTP {r.status_code}): {r.text[:250]}")
        return None
    return guardar_token_cache(r.json())


def autorizar_por_navegador(client_id, client_secret, redirect_uri="", usar_pkce=False):
    if not redirect_uri:
        print("\nNecesito la 'URL de redireccionamiento' (Redirect URI) configurada en tu app de ML:")
        print("  -> Revisala en https://developers.mercadolibre.com.ar/devcenter")
        redirect_uri = input("Pegá tu Redirect URI exacta: ").strip()
        if not redirect_uri:
            print("❌ No ingresaste Redirect URI. Cancelado.")
            return None

    if not usar_pkce:
        resp = input("¿Tu app tiene PKCE activado en ML Developers? [s/N]: ").strip().lower()
        usar_pkce = resp in ("s", "si", "sí", "y", "yes")

    state = secrets.token_urlsafe(12)
    params = {
        "response_type": "code",
        "client_id": client_id,
        "redirect_uri": redirect_uri,
        "state": state,
    }
    code_verifier = ""
    if usar_pkce:
        code_verifier, code_challenge = generar_pkce()
        params["code_challenge"] = code_challenge
        params["code_challenge_method"] = "S256"

    url_auth = f"{AUTH_URL}?{urllib.parse.urlencode(params)}"
    print("\n1) Abrí este link en tu navegador (si no se abre solo, copialo y pegalo):")
    print(f"\n   {url_auth}\n")
    try:
        webbrowser.open(url_auth)
    except Exception:
        pass

    print("2) Iniciá sesión en Mercado Libre y aceptá los permisos de tu app.")
    print("3) Cuando el navegador te redirija (aunque la página no cargue),")
    print("   copiá la URL COMPLETA de la barra de direcciones (o solo el TG-...) y pegala acá:")
    entrada = input("\nPegá la URL o el código: ").strip()
    code = extraer_codigo(entrada)
    if not code:
        print("❌ No se encontró ningún código válido. Cancelado.")
        return None

    payload = {
        "grant_type": "authorization_code",
        "client_id": client_id,
        "client_secret": client_secret,
        "code": code,
        "redirect_uri": redirect_uri,
    }
    if code_verifier:
        payload["code_verifier"] = code_verifier

    print("\n🔄 Intercambiando código por token de usuario...")
    r = requests.post(TOKEN_URL, data=payload, timeout=TIMEOUT_REQ)
    if r.status_code != 200:
        print(f"❌ Error obteniendo token (HTTP {r.status_code}):")
        print(f"   {r.text[:400]}")
        return None

    reg = guardar_token_cache(r.json())
    print(f"✅ Token de usuario guardado en {TOKEN_FILE} (user_id={reg.get('user_id')}).")
    return reg


def probar_endpoints(access_token):
    headers = {"Authorization": f"Bearer {access_token}"}
    search_ok = False

    print("\n============================================")
    print("  Probando API oficial de Mercado Libre")
    print("============================================")

    # 1. /users/me
    r = requests.get(f"{API_BASE}/users/me", headers=headers, timeout=TIMEOUT_REQ)
    if r.status_code == 200:
        u = r.json()
        print(f"[1] /users/me           -> HTTP 200 OK | usuario: {u.get('nickname')} (id={u.get('id')}, site={u.get('site_id')})")
    else:
        print(f"[1] /users/me           -> HTTP {r.status_code} | {r.text[:180]}")

    # 2. /sites/MLA/search
    r = requests.get(
        f"{API_BASE}/sites/MLA/search",
        headers=headers,
        params={"q": "banpresto", "condition": "new", "sort": "price_asc", "limit": 5},
        timeout=TIMEOUT_REQ,
    )
    if r.status_code == 200:
        search_ok = True
        data = r.json()
        total = (data.get("paging") or {}).get("total", 0)
        res = data.get("results") or []
        print(f"[2] /sites/MLA/search   -> HTTP 200 OK | total={total}, devueltos={len(res)}")
        for it in res[:3]:
            precio = it.get("price")
            p_txt = f"${precio:,.0f}".replace(",", ".") if isinstance(precio, (int, float)) else str(precio)
            print(f"     • {str(it.get('title', ''))[:58]} | {p_txt}")
    else:
        print(f"[2] /sites/MLA/search   -> HTTP {r.status_code} | {r.text[:220]}")

    # 3. /products/search (catálogo oficial)
    r = requests.get(
        f"{API_BASE}/products/search",
        headers=headers,
        params={"status": "active", "site_id": "MLA", "q": "banpresto", "limit": 5},
        timeout=TIMEOUT_REQ,
    )
    if r.status_code == 200:
        data = r.json()
        res = data.get("results") or []
        total = (data.get("paging") or {}).get("total", len(res))
        print(f"[3] /products/search    -> HTTP 200 OK | total={total}, devueltos={len(res)}")
        for it in res[:3]:
            print(f"     • {str(it.get('name', ''))[:65]}")
    else:
        print(f"[3] /products/search    -> HTTP {r.status_code} | {r.text[:220]}")

    # 4. /sites/MLA/categories
    r = requests.get(f"{API_BASE}/sites/MLA/categories", headers=headers, timeout=TIMEOUT_REQ)
    if r.status_code == 200:
        cats = r.json()
        cnt = len(cats) if isinstance(cats, list) else 0
        print(f"[4] /sites/MLA/categories -> HTTP 200 OK | {cnt} categorías")
    else:
        print(f"[4] /sites/MLA/categories -> HTTP {r.status_code} | {r.text[:180]}")

    print("\n============================================")
    if search_ok:
        print("✅ TU APP TIENE ACCESO A /sites/MLA/search — podemos armar el monitor 100% automático con API oficial!")
    else:
        print("⚠️ /sites/MLA/search devolvió 403 incluso con OAuth de usuario (restricción de ML). Pasemos a Opción 2 (botón 1 clic en tu navegador).")
    print("============================================\n")


def main():
    parser = argparse.ArgumentParser(description="Prueba oficial OAuth de usuario de Mercado Libre")
    parser.add_argument("--reauth", action="store_true", help="Fuerza nueva autorización en navegador")
    parser.add_argument("--pkce", action="store_true", help="Activa PKCE (S256) sin preguntar")
    args = parser.parse_args()

    load_dotenv()
    client_id = (os.getenv("ML_CLIENT_ID") or "").strip()
    client_secret = (os.getenv("ML_CLIENT_SECRET") or "").strip()
    redirect_uri = (os.getenv("ML_REDIRECT_URI") or "").strip()

    if not client_id or not client_secret:
        print("❌ Faltan credenciales en tu archivo .env:")
        if not client_id:
            print("   - Falta ML_CLIENT_ID")
        if not client_secret:
            print("   - Falta ML_CLIENT_SECRET")
        print("\nAgregalas a tu .env (en la misma carpeta) y volvé a ejecutar probar_ml_oauth.bat.")
        return

    cache = None if args.reauth else cargar_token_cache()
    token_data = None
    if cache and cache.get("access_token"):
        if time.time() < cache.get("expires_at", 0):
            print(f"♻️ Usando token vigente de {TOKEN_FILE} (user_id={cache.get('user_id')}).")
            token_data = cache
        elif cache.get("refresh_token"):
            print("🔄 Token vencido, intentando refrescar con refresh_token...")
            token_data = refrescar_token(client_id, client_secret, cache["refresh_token"])

    if not token_data:
        token_data = autorizar_por_navegador(client_id, client_secret, redirect_uri=redirect_uri, usar_pkce=args.pkce)

    if not token_data or not token_data.get("access_token"):
        return

    probar_endpoints(token_data["access_token"])


if __name__ == "__main__":
    main()
