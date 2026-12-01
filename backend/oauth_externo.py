"""Acceso con Google y Apple (OpenID Connect) — LibraryDS v2.5.0.

Diseño (sin secretos en el cliente, sin imitaciones):
  - El navegador solo abre la URL OFICIAL del proveedor con state, nonce y
    PKCE (S256). Nunca recibe credenciales.
  - El servidor canjea el código (client_secret en config_ia.json, 0600),
    valida el id_token: algoritmo RS256, firma contra las JWKS oficiales,
    `iss`, `aud` (== nuestro Client ID), `exp` y `nonce`.
  - Se usa el identificador ESTABLE del proveedor (`sub`), no el correo:
    los correos privados de Apple y los cambios de correo en Google no
    rompen la identidad. Si el proveedor da correo, se guarda; si no, no
    se inventa.
  - Sin credenciales configuradas, `estado()` marca el proveedor como
    «sin configurar» y la interfaz lo muestra desactivado: no hay acceso
    social «falso» que no se haya podido validar de verdad.
"""

import base64
import hashlib
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request

import auth as lds_auth

def _meta(proveedor):
    """Metadatos del proveedor. Los endpoints oficiales se pueden
    sobreescribir por configuración (clave `<proveedor>_token_url` /
    `<proveedor>_jwks_url`) para pruebas locales y despliegues con proxy;
    nunca se inventan valores: si no hay override, se usa el oficial."""
    if proveedor == "google":
        meta = dict(_GOOGLE)
    elif proveedor == "microsoft":
        meta = dict(_MICROSOFT)
    else:
        meta = dict(_APPLE)
    c = _config()
    for destino, campo in (("auth", "_auth_url"), ("token", "_token_url"),
                           ("jwks", "_jwks_url")):
        override = str(c.get(proveedor + campo) or "").strip()
        if override:
            meta[destino] = override
    return meta


def _config():
    return lds_auth._leer_json("config_ia.json", {})

# Endpoints OFICIALES de los proveedores (no inventados).
_GOOGLE = {
    "auth": "https://accounts.google.com/o/oauth2/v2/auth",
    "token": "https://oauth2.googleapis.com/token",
    "jwks": "https://www.googleapis.com/oauth2/v3/certs",
    "iss": ("https://accounts.google.com", "accounts.google.com"),
    "scope": "openid email",
}
_APPLE = {
    "auth": "https://appleid.apple.com/auth/authorize",
    "token": "https://appleid.apple.com/auth/token",
    "jwks": "https://appleid.apple.com/auth/keys",
    "iss": "https://appleid.apple.com",
    "scope": "name email",
}

# Microsoft Identity Platform (v3.15.3). El endpoint «common» admite cuentas
# Microsoft (Entra ID) y personales con el mismo cliente de aplicación; por eso
# el EMISOR del id_token lleva un GUID de inquilino variable y se valida por
# prefijo + sufijo, nunca con una comparación exacta.
_MICROSOFT = {
    "auth": "https://login.microsoftonline.com/common/oauth2/v2.0/authorize",
    "token": "https://login.microsoftonline.com/common/oauth2/v2.0/token",
    "jwks": "https://login.microsoftonline.com/common/discovery/v2.0/keys",
    "iss": ("prefijo", "https://login.microsoftonline.com/", "/v2.0"),
    "scope": "openid email profile",
}

_limite_intentos = {}          # clave -> [ventana, intentos] (protección)
_LIMITE = 10                   # intentos por ventana
_VENTANA = 300                 # 5 minutos
_cache_jwks = {}               # url -> (timestamp, {kid: clave_publica})
_cache_apple_secret = [None, 0.0]

_SSL_CTX = None
try:
    import certifi
    _SSL_CTX = __import__("ssl").create_default_context(cafile=certifi.where())
except Exception:
    try:
        _SSL_CTX = __import__("ssl").create_default_context(
            cafile="/etc/ssl/cert.pem")
    except Exception:
        _SSL_CTX = None


# ──────────────────────────────────────────────────────────────
# Configuración (cliente: público; secreto: solo config_ia.json 0600)
# ──────────────────────────────────────────────────────────────

def estado():
    """Estado para la interfaz: qué proveedor está listo para usar."""
    c = _config()
    google_ok = bool(str(c.get("google_client_id") or "").strip()
                     and str(c.get("google_client_secret") or "").strip())
    microsoft_ok = bool(str(c.get("microsoft_client_id") or "").strip()
                        and str(c.get("microsoft_client_secret") or "").strip())
    apple_ok = bool(str(c.get("apple_client_id") or "").strip()
                    and (str(c.get("apple_clave_pem") or "").strip()
                         or str(c.get("apple_client_secret") or "").strip()))
    return {"google": google_ok, "microsoft": microsoft_ok, "apple": apple_ok}


def fijar_config(proveedor, valores):
    """Guarda credenciales (solo admin). `valores` vacíos borran la clave."""
    if proveedor not in ("google", "microsoft", "apple"):
        raise ValueError("proveedor no válido")
    campos = {"google": ("google_client_id", "google_client_secret",
                         "google_auth_url", "google_token_url",
                         "google_jwks_url"),
              "microsoft": ("microsoft_client_id", "microsoft_client_secret",
                            "microsoft_auth_url", "microsoft_token_url",
                            "microsoft_jwks_url", "microsoft_tenant"),
              "apple": ("apple_client_id", "apple_client_secret",
                        "apple_clave_pem", "apple_team_id", "apple_key_id",
                        "apple_auth_url", "apple_token_url", "apple_jwks_url")}
    c = _config()
    if not valores:
        # «Quitar»: sin valores se borran TODOS los campos del proveedor.
        # (Antes no hacía nada: el botón de quitar no llegaba a borrar.)
        for campo in campos[proveedor]:
            c.pop(campo, None)
    else:
        for campo, valor in valores.items():
            if campo not in campos[proveedor]:
                continue
            valor = str(valor or "").strip()
            if valor:
                c[campo] = valor
            elif campo.endswith("_secret") or campo == "apple_clave_pem":
                # SECRETO: un campo vacío significa «no lo toques» (el formulario
                # nunca muestra el valor guardado, así que vacío = sin cambios).
                # Antes borraba el secreto existente al guardar sin escribirlo.
                continue
            else:
                c.pop(campo, None)
    lds_auth._guardar_json("config_ia.json", c, modo=0o600)


def resumen_config():
    """Resumen sin secretos (para el panel de administración).

    Incluye, por proveedor, si hay Client ID y si hay secreto guardado (booleano:
    el valor NUNCA viaja). La interfaz lo usa para mostrar «Secreto guardado» y
    para distinguir «credenciales incompletas» de «no configurado».
    """
    c = _config()
    return {
        "google_client_id": str(c.get("google_client_id") or ""),
        "microsoft_client_id": str(c.get("microsoft_client_id") or ""),
        "apple_client_id": str(c.get("apple_client_id") or ""),
        "google_secreto": bool(str(c.get("google_client_secret") or "").strip()),
        "microsoft_secreto": bool(str(c.get("microsoft_client_secret") or "").strip()),
        "apple_secreto": bool(str(c.get("apple_client_secret")
                                  or c.get("apple_clave_pem") or "").strip()),
    }


# ──────────────────────────────────────────────────────────────
# PKCE / state / nonce
# ──────────────────────────────────────────────────────────────

def _b64url(datos):
    return base64.urlsafe_b64encode(datos).rstrip(b"=").decode("ascii")


def _pkce():
    verifier = _b64url(os.urandom(32))
    challenge = _b64url(hashlib.sha256(verifier.encode("ascii")).digest())
    return verifier, challenge


def _limitar(clave):
    ahora = time.time()
    marca = _limite_intentos.setdefault(clave, [ahora, 0])
    if ahora - marca[0] > _VENTANA:
        marca[0], marca[1] = ahora, 0
    marca[1] += 1
    return marca[1] <= _LIMITE


def url_autorizacion(proveedor, redirect_uri, state, nonce, code_challenge):
    """URL oficial del proveedor para que el usuario se identifique."""
    meta = _meta(proveedor)
    params = {
        "client_id": str(_config().get(f"{proveedor}_client_id") or ""),
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "scope": meta["scope"],
        "state": state,
        "nonce": nonce,
        "code_challenge": code_challenge,
        "code_challenge_method": "S256",
    }
    if proveedor == "apple":
        # Apple admite form_post, pero nuestra cookie de sesión es
        # «SameSite=Lax» (la app funciona igual en http local y https): un POST
        # de formulario desde el dominio del proveedor es «cross-site» y el
        # navegador NO envía la cookie, con lo que no se podría vincular la
        # cuenta desde una sesión abierta. La respuesta por redirección GET
        # sí envía la cookie (navegación de alto nivel) y mantiene el código
        # de un solo uso protegido por PKCE.
        params["response_mode"] = "query"
    return meta["auth"] + "?" + urllib.parse.urlencode(params)


# ──────────────────────────────────────────────────────────────
# JWT (id_token): lectura y verificación RS256
# ──────────────────────────────────────────────────────────────

def _b64url_decode(texto):
    relleno = "=" * (-len(texto) % 4)
    return base64.urlsafe_b64decode(texto + relleno)


def _leer_jwt(token):
    partes = str(token).split(".")
    if len(partes) != 3:
        raise ValueError("id_token con formato inválido")
    try:
        cabecera = json.loads(_b64url_decode(partes[0]))
        cuerpo = json.loads(_b64url_decode(partes[1]))
    except Exception:
        raise ValueError("id_token ilegible")
    return cabecera, cuerpo, partes


def _claves_jwks(url):
    """JWKS oficiales con caché corta (los proveedores rotan claves)."""
    ahora = time.time()
    caché = _cache_jwks.get(url)
    if caché and ahora - caché[0] < 600:
        return caché[1]
    req = urllib.request.Request(url, headers={"User-Agent": "LibraryDS"})
    with urllib.request.urlopen(req, timeout=15, context=_SSL_CTX) as resp:
        jwks = json.loads(resp.read().decode("utf-8"))
    claves = {}
    from cryptography.hazmat.primitives.asymmetric import rsa
    for jwk in jwks.get("keys", []):
        try:
            numeros = jwk["n"], jwk["e"]
            enteros = [int.from_bytes(_b64url_decode(n), "big")
                       for n in numeros]
            claves[jwk["kid"]] = rsa.RSAPublicNumbers(enteros[1],
                                                      enteros[0]).public_key()
        except Exception:
            continue
    _cache_jwks[url] = (ahora, claves)
    return claves


def _verificar_firma(token, kid_esperado_url):
    cabecera, cuerpo, partes = _leer_jwt(token)
    if str(cabecera.get("alg", "")).upper() != "RS256":
        raise ValueError("algoritmo de id_token no permitido")
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import padding
    claves = _claves_jwks(kid_esperado_url)
    clave = claves.get(cabecera.get("kid", ""))
    if clave is None:
        raise ValueError("clave de firma desconocida; inténtalo de nuevo")
    firma = _b64url_decode(partes[2])
    mensaje = (partes[0] + "." + partes[1]).encode("ascii")
    try:
        clave.verify(firma, mensaje, padding.PKCS1v15(), hashes.SHA256())
    except Exception:
        raise ValueError("firma del id_token no válida")
    return cuerpo


# ──────────────────────────────────────────────────────────────
# Canje de código
# ──────────────────────────────────────────────────────────────

def _post_token(url, datos):
    cuerpo = urllib.parse.urlencode(datos).encode("utf-8")
    req = urllib.request.Request(url, data=cuerpo, method="POST", headers={
        "Content-Type": "application/x-www-form-urlencoded",
        "User-Agent": "LibraryDS"})
    try:
        with urllib.request.urlopen(req, timeout=20, context=_SSL_CTX) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        try:
            detalle = e.read().decode("utf-8", "replace")[:200]
        except Exception:
            detalle = ""
        raise ValueError(f"el proveedor rechazó el código ({e.code} {detalle})")
    except urllib.error.URLError:
        raise ValueError("sin conexión con el proveedor")


def _secreto_apple():
    """client_secret de Apple: JWT ES256 firmado con la clave .p8 configurada
    (o el secreto pregenerado, si el administrador lo puso a mano)."""
    c = _config()
    if str(c.get("apple_client_secret") or "").strip():
        return str(c["apple_client_secret"])
    pem = str(c.get("apple_clave_pem") or "")
    equipo = str(c.get("apple_team_id") or "")
    clave_id = str(c.get("apple_key_id") or "")
    if not (pem and equipo and clave_id):
        raise ValueError("Apple sin configurar (falta team_id/key_id o secreto)")
    ahora = int(time.time())
    if _cache_apple_secret[0] and ahora < _cache_apple_secret[1]:
        return _cache_apple_secret[0]
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives import serialization
    clave = serialization.load_pem_private_key(pem.encode("utf-8"), password=None)
    if not isinstance(clave, ec.EllipticCurvePrivateKey):
        raise ValueError("la clave de Apple no es EC P-256")
    cabecera = {"alg": "ES256", "kid": clave_id}
    cuerpo = {"iss": equipo, "iat": ahora, "exp": ahora + 3600,
              "aud": "https://appleid.apple.com",
              "sub": str(c.get("apple_client_id") or "")}
    firma = clave.sign(
        (_b64url(json.dumps(cabecera).encode()) + "."
         + _b64url(json.dumps(cuerpo).encode())).encode("ascii"),
        ec.ECDSA(hashes.SHA256()))
    secreto = (_b64url(json.dumps(cabecera).encode()) + "."
               + _b64url(json.dumps(cuerpo).encode()) + "."
               + _b64url(firma))
    _cache_apple_secret[0] = secreto
    _cache_apple_secret[1] = ahora + 300        # se refirma cada 5 min
    return secreto


def intercambiar_codigo(proveedor, codigo, code_verifier, redirect_uri):
    """Canjea el código por tokens. Devuelve el id_token validado."""
    c = _config()
    meta = _meta(proveedor)
    if proveedor in ("google", "microsoft"):
        datos = {"client_id": str(c.get(proveedor + "_client_id") or ""),
                 "client_secret": str(c.get(proveedor + "_client_secret") or ""),
                 "code": codigo, "grant_type": "authorization_code",
                 "redirect_uri": redirect_uri,
                 "code_verifier": code_verifier}
        # Microsoft valida el ámbito tal y como se pidió: se repite para que
        # el canje no falle por discrepancia (Google lo ignora sin más).
        datos["scope"] = meta["scope"]
    else:
        datos = {"client_id": str(c.get("apple_client_id") or ""),
                 "client_secret": _secreto_apple(),
                 "code": codigo, "grant_type": "authorization_code",
                 "redirect_uri": redirect_uri,
                 "code_verifier": code_verifier}
    if not str(datos.get("client_id") or "").strip():
        raise ValueError(f"{proveedor} no está configurado")
    respuesta = _post_token(meta["token"], datos)
    id_token = respuesta.get("id_token", "")
    if not id_token:
        raise ValueError("el proveedor no devolvió id_token")
    return id_token


def validar_id_token(proveedor, id_token, nonce):
    """Valida firma, emisor, audiencia, caducidad y nonce. Devuelve claims."""
    meta = _meta(proveedor)
    cuerpo = _verificar_firma(id_token, meta["jwks"])
    esperado_iss = meta["iss"]
    iss = str(cuerpo.get("iss", ""))
    if isinstance(esperado_iss, tuple) and esperado_iss[0] == "prefijo":
        # Microsoft: el inquilino (GUID) va en el emisor → prefijo + sufijo.
        if not (iss.startswith(esperado_iss[1]) and iss.endswith(esperado_iss[2])):
            raise ValueError("emisor del id_token no reconocido")
    elif isinstance(esperado_iss, tuple):
        if iss not in esperado_iss:
            raise ValueError("emisor del id_token no reconocido")
    elif iss != esperado_iss:
        raise ValueError("emisor del id_token no reconocido")
    aud = cuerpo.get("aud", "")
    cliente = str(_config().get(f"{proveedor}_client_id") or "")
    if not cliente or (aud != cliente and not (isinstance(aud, list)
                                               and cliente in aud)):
        raise ValueError("el id_token no es para esta aplicación")
    exp = cuerpo.get("exp", 0)
    if not exp or time.time() > float(exp) + 120:   # +2 min de reloj
        raise ValueError("el id_token ha caducado")
    if nonce:
        if str(cuerpo.get("nonce", "")) != str(nonce):
            raise ValueError("nonce del id_token no coincide")
    sub = str(cuerpo.get("sub") or "")
    if not sub:
        raise ValueError("el id_token no identifica a la cuenta")
    correo = (str(cuerpo.get("email") or "").strip().lower()
              or str(cuerpo.get("preferred_username") or "").strip().lower()
              or None)
    if correo and "@" not in correo:
        correo = None                      # no es un correo utilizable
    verificado = cuerpo.get("email_verified")
    if isinstance(verificado, str):
        verificado = verificado.lower() == "true"
    return {"sub": sub, "email": correo, "email_verificado": bool(verificado),
            "nombre": str(cuerpo.get("name") or "") or None}


def nuevo_reto():
    """state + nonce + PKCE (S256) para una identificación nueva."""
    verifier, challenge = _pkce()
    return {"state": os.urandom(16).hex(), "nonce": os.urandom(16).hex(),
            "verifier": verifier, "challenge": challenge}


def callback(proveedor, parametros, state_cookie, nonce_cookie=None,
             verifier_cookie=None, base_url=""):
    """Proceso completo del callback. Devuelve identidad validada.

    Lanza ValueError (mensaje en español) ante cualquier problema.
    """
    if proveedor not in ("google", "microsoft", "apple"):
        raise ValueError("proveedor no válido")
    if not estado().get(proveedor):
        raise ValueError(f"{proveedor} no está configurado")
    codigo = str(parametros.get("code") or "")
    state = str(parametros.get("state") or "")
    if not codigo:
        raise ValueError("el proveedor no devolvió código de autorización")
    if not state or not state_cookie or state != state_cookie:
        raise ValueError("state inválido (posible ataque CSRF)")
    if not _limitar("cb_" + state):
        raise ValueError("demasiados intentos con este código")
    redirect = f"{base_url}/api/auth/oauth/{proveedor}/callback"
    id_token = intercambiar_codigo(proveedor, codigo, verifier_cookie, redirect)
    return validar_id_token(proveedor, id_token, nonce_cookie)
