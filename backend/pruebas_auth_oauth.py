#!/usr/bin/env python3
"""Batería de autenticación: recuperación de contraseña, Google y Apple
(OpenID Connect), vínculo de métodos y SMTP — LibraryDS v2.5.0.

Las pruebas de Google/Apple se ejecutan contra servidores simulados LOCALES
que firman id_token de verdad (RS256 con claves RSA/EC generadas aquí): se
comprueba la validación REAL del servidor (state, nonce, PKCE, firma, iss,
aud, exp) sin llamar a Internet. Los accesos REALES con Google/Apple
necesitan credenciales oficiales: quedan marcados como pendientes.

Uso:   /Library/Frameworks/Python.framework/Versions/3.14/bin/python3 \
           backend/pruebas_auth_oauth.py
"""

import base64
import io
import json
import os
import re
import shutil
import sys
import tempfile
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

DIR_TMP = tempfile.mkdtemp(prefix="lds_auth_")
os.environ["LDS_DATOS"] = DIR_TMP
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import app as app_mod            # noqa: E402
import auth as lds_auth          # noqa: E402
import oauth_externo as lds_oauth  # noqa: E402

OK, FALLOS = [], []


def comprobar(nombre, condicion, detalle=""):
    if condicion:
        OK.append(nombre)
        print(f"  ✓ {nombre}")
    else:
        FALLOS.append((nombre, detalle))
        print(f"  ✗ {nombre}" + (f" — {detalle}" if detalle else ""))


def seccion(titulo):
    print(f"\n═ {titulo} " + "═" * max(0, 60 - len(titulo)))


app_mod.app.config["TESTING"] = True

# ── Claves reales para los id_token simulados ────────────────
from cryptography.hazmat.primitives import hashes          # noqa: E402
from cryptography.hazmat.primitives.asymmetric import ec, padding, rsa  # noqa: E402
from cryptography.hazmat.primitives import serialization   # noqa: E402

RSA_CLAVE = rsa.generate_private_key(public_exponent=65537, key_size=2048)
RSA_KID = "rsa-test-1"
EC_CLAVE = ec.generate_private_key(ec.SECP256R1())          # Apple .p8


def _b64(datos):
    return base64.urlsafe_b64encode(datos).rstrip(b"=").decode("ascii")


def _b64dec(texto):
    return base64.urlsafe_b64decode(texto + "=" * (-len(texto) % 4))


def firmar_rsa(payload, clave=RSA_CLAVE, kid=RSA_KID, alg="RS256"):
    cabecera = _b64(json.dumps({"alg": alg, "kid": kid, "typ": "JWT"}).encode())
    cuerpo = _b64(json.dumps(payload).encode())
    firma = _b64(clave.sign((cabecera + "." + cuerpo).encode("ascii"),
                           padding.PKCS1v15(), hashes.SHA256()))
    return cabecera + "." + cuerpo + "." + firma


def firmar_rsa_manipulado(payload, kid=RSA_KID):
    """Token con la firma alterada en un byte: debe rechazarse."""
    token = firmar_rsa(payload, kid=kid)
    cabecera, cuerpo, firma = token.split(".")
    bruto = bytearray(_b64dec(firma))
    bruto[0] ^= 0x01
    return f"{cabecera}.{cuerpo}.{_b64(bytes(bruto))}"


_FALSO = {"google": {}, "apple": {}, "recibido": {}}


class _ProveedorFalso(BaseHTTPRequestHandler):
    """Simula /google/token, /google/jwks y los de Apple. Firma de verdad."""

    def log_message(self, *args):
        pass

    def _json(self, datos):
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(datos).encode("utf-8"))

    def _acepta(self):
        largo = int(self.headers.get("Content-Length") or 0)
        params = urllib.parse.parse_qs(self.rfile.read(largo).decode("utf-8"))
        return {k: v[0] if v else "" for k, v in params.items()}

    def do_POST(self):
        datos = self._acepta()
        _FALSO["recibido"][self.path] = datos
        self._json({"id_token": _FALSO[self.path.split("/")[1]]["respuesta"]})

    def do_GET(self):
        proveedor = self.path.split("/")[1]
        jwks = {"keys": [{
            "kty": "RSA", "use": "sig", "alg": "RS256",
            "kid": RSA_KID, "n": _b64(RSA_CLAVE.public_key().public_numbers()
                                      .n.to_bytes(256, "big")),
            "e": _b64(RSA_CLAVE.public_key().public_numbers()
                      .e.to_bytes(3, "big")),
        }]}
        self._json(jwks)


SERVIDOR = ThreadingHTTPServer(("127.0.0.1", 0), _ProveedorFalso)
threading.Thread(target=SERVIDOR.serve_forever, daemon=True).start()
URL = f"http://127.0.0.1:{SERVIDOR.server_address[1]}"

# Usuarios de prueba (contraseñas >= 8)
PW = "Autenticacion1!"
lds_auth.crear_usuario("admin", PW, "admin", email="admin@example.com")
lds_auth.crear_usuario("ana", PW, "free", email="ana@example.com")
lds_auth.crear_usuario("luis", PW, "free", email="luis@example.com")
# Usuario dedicado a las pruebas de recuperación: al cambiarle la contraseña
# se le revocan TODAS las sesiones (comportamiento exigido), y así no se
# invalidan las sesiones de los demás clientes de prueba.
lds_auth.crear_usuario("rec", PW, "free", email="rec@example.com")


def cliente(usuario=None, clave=None):
    c = app_mod.app.test_client()
    if usuario:
        r = c.post("/api/auth/login",
                   json={"usuario": usuario, "contrasena": clave})
        assert r.status_code == 200, f"login {usuario}: {r.data}"
    return c


C_ADMIN = cliente("admin", PW)
C_ANA = cliente("ana", PW)
C_LUIS = cliente("luis", PW)
C_ANON = cliente()


def _microsoft_claims(**cambios):
    """id_token de Microsoft: el emisor lleva el GUID del inquilino."""
    import time as _t
    ahora = int(_t.time())
    base = {
        "iss": "https://login.microsoftonline.com/9188040d-6c67-4c5b-b112-36a304b66dad/v2.0",
        "aud": "cliente-microsoft-test",
        "sub": "sub-microsoft-1",
        "email": "persona.ms@example.com",
        "email_verified": True,
        "preferred_username": "persona.ms@example.com",
        "name": "Persona Microsoft",
        "nonce": "nonce-ok",
        "exp": ahora + 3600,
        "iat": ahora,
    }
    base.update(cambios)
    return base


def _google_claims(**cambios):
    ahora = time.time()
    base = {
        "iss": "https://accounts.google.com",
        "aud": "cliente-google-test",
        "sub": "sub-google-1",
        "email": "persona.nueva@example.com",
        "email_verified": True,
        "nonce": "nonce-ok",
        "name": "Persona Nueva",
        "exp": ahora + 3600,
        "iat": ahora,
    }
    base.update(cambios)
    return base


def config_google(activo=True, id_token_manipulado=False):
    c = lds_auth._leer_json("config_ia.json", {})
    if activo:
        c["google_client_id"] = "cliente-google-test"
        c["google_client_secret"] = "secreto-de-prueba"
        c["google_token_url"] = URL + "/google/token"
        c["google_jwks_url"] = URL + "/google/jwks"
    else:
        for k in ("google_client_id", "google_client_secret",
                  "google_token_url", "google_jwks_url"):
            c.pop(k, None)
    lds_auth._guardar_json("config_ia.json", c, modo=0o600)


def config_microsoft(activo=True):
    c = lds_auth._leer_json("config_ia.json", {})
    if activo:
        c["microsoft_client_id"] = "cliente-microsoft-test"
        c["microsoft_client_secret"] = "secreto-de-prueba"
        c["microsoft_token_url"] = URL + "/microsoft/token"
        c["microsoft_jwks_url"] = URL + "/microsoft/jwks"
    else:
        for k in ("microsoft_client_id", "microsoft_client_secret",
                  "microsoft_token_url", "microsoft_jwks_url"):
            c.pop(k, None)
    lds_auth._guardar_json("config_ia.json", c, modo=0o600)


def config_apple(activo=True):
    c = lds_auth._leer_json("config_ia.json", {})
    if activo:
        pem = EC_CLAVE.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption()).decode("utf-8")
        c["apple_client_id"] = "cliente-apple-test"
        c["apple_team_id"] = "EQUIPO123"
        c["apple_key_id"] = "CLAVE123"
        c["apple_clave_pem"] = pem
        c["apple_token_url"] = URL + "/apple/token"
        c["apple_jwks_url"] = URL + "/apple/jwks"
    else:
        for k in ("apple_client_id", "apple_team_id", "apple_key_id",
                  "apple_clave_pem", "apple_token_url",
                  "apple_jwks_url"):
            c.pop(k, None)
    lds_auth._guardar_json("config_ia.json", c, modo=0o600)


# ──────────────────────────────────────────────────────────────
# 1. Recuperación de contraseña
# ──────────────────────────────────────────────────────────────

def pruebas_recuperacion():
    seccion("1. Recuperación de contraseña (código de 6 cifras y enlace)")

    # ── sin enumeración de cuentas: la respuesta es SIEMPRE la misma ──
    r_no = C_ANON.post("/api/auth/recuperar/solicitar",
                       json={"email": "no.existe@example.com"}).get_json()
    r_si = C_ANON.post("/api/auth/recuperar/solicitar",
                       json={"email": "rec@example.com"}).get_json()
    comprobar("1.1 · respuesta idéntica exista o no el correo (sin enumeración)",
              r_no.get("mensaje") == r_si.get("mensaje")
              and r_no.get("ok") == r_si.get("ok") == True
              and r_no.get("fallo_envio") == r_si.get("fallo_envio"),
              f"{r_no} vs {r_si}")
    if r_si.get("fallo_envio"):
        # Sin SMTP el envío falla de verdad: se dice, no se simula.
        comprobar("1.1b · si el envío falla, se dice (no se simula)",
                  "No se ha podido enviar" in r_si.get("mensaje", ""),
                  r_si.get("mensaje", "")[:80])
    else:
        comprobar("1.1b · el texto habla del CÓDIGO, no de un enlace",
                  "código" in r_si.get("mensaje", "")
                  and "enlace" not in r_si.get("mensaje", ""),
                  r_si.get("mensaje", "")[:80])
    comprobar("1.2 · el estado del envío (SMTP) se dice siempre igual",
              r_no.get("pendiente_correo") is True
              and r_si.get("pendiente_correo") is True)

    # ── el correo se genera y queda en el buzón local (SMTP inactivo) ──
    pend = lds_auth._leer_json("correos_pendientes.json", [])
    cuerpo = pend[-1].get("cuerpo", "") if pend else ""
    con_token = None
    if "?recuperar=" in cuerpo:
        con_token = cuerpo.split("?recuperar=")[1].split("\n")[0].strip()
    m_cod = re.search(r"\n\s+(\d{6})\s*\n", cuerpo)
    con_codigo = m_cod.group(1) if m_cod else None
    comprobar("1.3 · el correo trae un CÓDIGO de 6 cifras", bool(con_codigo))
    comprobar("1.3b · el correo trae también el enlace (equivalente)",
              bool(con_token))
    comprobar("1.3c · el correo ya no presenta el enlace como única vía",
              "abre este enlace" not in cuerpo)
    if con_token:
        guardado = open(os.path.join(DIR_TMP, "recuperaciones.json"),
                        encoding="utf-8").read()
        comprobar("1.4 · en disco SOLO el hash (nunca el token ni el código)",
                  con_token not in guardado and con_codigo not in guardado
                  and lds_auth._hash_token(con_token) in guardado)

    # ── flujo completo con el CÓDIGO ──
    c_vieja = cliente("rec", PW)
    r = C_ANON.post("/api/auth/recuperar/verificar",
                    json={"email": "rec@example.com", "codigo": "000000"})
    comprobar("1.4b · código incorrecto → 400", r.status_code == 400)
    r = C_ANON.post("/api/auth/recuperar/verificar",
                    json={"email": "rec@example.com",
                          "codigo": con_codigo or ""})
    comprobar("1.4c · código correcto → 200", r.status_code == 200)
    r = C_ANON.post("/api/auth/recuperar/confirmar", json={
        "email": "rec@example.com", "token": con_codigo or "",
        "nueva": "ClaveNueva12345!", "repetir": "ClaveNueva12345!"})
    comprobar("1.5 · confirmar con el código → ok",
              r.status_code == 200 and r.get_json().get("ok"))
    c_nueva = cliente()
    r = c_nueva.post("/api/auth/login",
                     json={"usuario": "rec", "contrasena": "ClaveNueva12345!"})
    comprobar("1.6 · entra con la contraseña nueva", r.status_code == 200)
    r = c_nueva.post("/api/auth/login",
                     json={"usuario": "rec", "contrasena": PW})
    comprobar("1.7 · la contraseña antigua ya no vale", r.status_code == 401)
    r = c_vieja.post("/analyze", json={"texto": "texto de prueba"})
    comprobar("1.8 · las sesiones anteriores quedan invalidadas",
              r.status_code == 401, f"{r.status_code}")
    r = C_ANON.post("/api/auth/recuperar/confirmar", json={
        "email": "rec@example.com", "token": con_codigo or "",
        "nueva": "OtraClave12345!", "repetir": "OtraClave12345!"})
    comprobar("1.9 · el código es de UN SOLO uso (segunda vez → 400)",
              r.status_code == 400
              and r.status_code == 400
              and ("válido" in (r.get_json() or {}).get("error", "")
                   or "utilizado" in (r.get_json() or {}).get("error", "")),
              str(r.get_json())[:80])
    r = C_ANON.post("/api/auth/recuperar/confirmar", json={
        "token": "t" * 64, "nueva": "ClaveCualquiera1!"})
    comprobar("1.10 · token manipulado/inventado → 400",
              r.status_code == 400)
    r = C_ANON.post("/api/auth/recuperar/confirmar", json={
        "token": "", "nueva": "ClaveCualquiera1!"})
    comprobar("1.11 · sin token → 400 claro", r.status_code == 400)
    r = C_ANON.post("/api/auth/recuperar/confirmar", json={
        "token": "x" * 64, "nueva": "corta"})
    comprobar("1.12 · contraseña nueva corta → 400", r.status_code == 400)
    r = C_ANON.post("/api/auth/recuperar/confirmar", json={
        "email": "rec@example.com", "token": con_codigo or "",
        "nueva": "ClaveLarga1234!", "repetir": "ClaveDistinta1234!"})
    comprobar("1.12b · contraseñas nuevas que no coinciden → 400",
              r.status_code == 400
              and "coincide" in (r.get_json() or {}).get("error", ""))

    # una petición nueva invalida el código anterior
    C_ANON.post("/api/auth/recuperar/solicitar",
                json={"email": "rec@example.com"})
    r = C_ANON.post("/api/auth/recuperar/verificar",
                    json={"email": "rec@example.com",
                          "codigo": con_codigo or ""})
    comprobar("1.12c · un código nuevo invalida el anterior",
              r.status_code == 400)

    # fuerza bruta sobre el código: 5 fallos y se invalida
    C_ANON.post("/api/auth/recuperar/solicitar",
                json={"email": "rec@example.com"})
    pend = lds_auth._leer_json("correos_pendientes.json", [])
    m2 = re.search(r"\n\s+(\d{6})\s*\n",
                   pend[-1].get("cuerpo", "") if pend else "")
    bueno = m2.group(1) if m2 else None
    for i in range(lds_auth.RECUP_CODIGO_INTENTOS):
        C_ANON.post("/api/auth/recuperar/verificar",
                    json={"email": "rec@example.com",
                          "codigo": "00000%d" % i})
    r = C_ANON.post("/api/auth/recuperar/verificar",
                    json={"email": "rec@example.com", "codigo": bueno or ""})
    comprobar("1.12d · tras 5 fallos el código bueno ya no sirve",
              r.status_code == 400)

    # la cuenta sin contraseña (creada por un proveedor) NO fija una por aquí
    reg_ext, _ = lds_auth.crear_usuario_externo(
        "solo.proveedor@example.com", "google", "sub-sin-password")
    d_ext, _ = lds_auth.solicitar_recuperacion("solo.proveedor@example.com")
    comprobar("1.12f · la cuenta de proveedor genera aviso, no contraseña",
              bool(d_ext) and d_ext.get("sin_contrasena") is True
              and d_ext.get("proveedor") == "google", str(d_ext)[:100])
    r = C_ANON.post("/api/auth/recuperar/confirmar", json={
        "email": "solo.proveedor@example.com",
        "token": (d_ext or {}).get("codigo", ""),
        "nueva": "ClaveRara12345!", "repetir": "ClaveRara12345!"})
    comprobar("1.12g · no se pone contraseña a una cuenta de proveedor",
              r.status_code == 400
              and "proveedor" in (r.get_json() or {}).get("error", ""),
              str(r.get_json())[:100])

    # caducidad: se falsifica la fecha en disco
    d2, _ = lds_auth.solicitar_recuperacion("rec@example.com")
    if d2:
        ruta = os.path.join(DIR_TMP, "recuperaciones.json")
        rec = json.load(open(ruta, encoding="utf-8"))
        rec[lds_auth._hash_token(d2["token"])]["caduca"] = time.time() - 10
        json.dump(rec, open(ruta, "w", encoding="utf-8"))
        r = C_ANON.post("/api/auth/recuperar/confirmar", json={
            "email": "rec@example.com", "token": d2["token"],
            "nueva": "ClaveX12345678!", "repetir": "ClaveX12345678!"})
        comprobar("1.13 · registro caducado → 400 claro",
                  r.status_code == 400
                  and "caducado" in (r.get_json() or {}).get("error", ""),
                  str(r.get_json())[:100])

    # límite de peticiones: 3 por ventana de 15 minutos
    resp_lim = None
    for _ in range(lds_auth.RECUP_MAX_PETICIONES + 1):
        resp_lim = (C_ANON.post("/api/auth/recuperar/solicitar",
                                json={"email": "limite@example.com"})
                    .get_json() or {})
    comprobar("1.14 · demasiadas peticiones se avisan sin detallar",
              "demasiados" in (resp_lim or {}).get("mensaje", ""),
              str(resp_lim)[:100])


# ──────────────────────────────────────────────────────────────
# 2. Google (flujo real contra el servidor simulado)
# ──────────────────────────────────────────────────────────────

_n_estado = [0]


def _callback(proveedor, code="codigo-ok", state=None, cliente_http=None,
              nonce_token="nonce-ok", cookie_state=None, sesion_activa=False):
    """Simula el callback. El state se ROTA en cada llamada (como en la vida
    real: el limitador cuenta intentos por state). Con `cookie_state` se
    puede simular una cookie distinta de la del query (ataque CSRF)."""
    c = cliente_http or C_ANON
    _n_estado[0] += 1
    state = state or f"state-ok-{_n_estado[0]}"
    cookie_state = cookie_state or state
    # Sin sesión previa salvo que se pida: el cliente de pruebas guarda las
    # cookies de llamadas anteriores y con una sesión activa el callback
    # vincularía en lugar de crear/avisar.
    if not sesion_activa:
        c.delete_cookie("lds_sesion", domain="localhost")
    c.set_cookie("lds_oauth_state", cookie_state, domain="localhost")
    c.set_cookie("lds_oauth_nonce", "nonce-ok", domain="localhost")
    c.set_cookie("lds_oauth_verifier", "verifier-ok", domain="localhost")
    ruta = f"/api/auth/oauth/{proveedor}/callback"
    params = f"?code={urllib.parse.quote(code)}&state={urllib.parse.quote(state)}"
    if proveedor == "apple":
        return c.post(ruta + params)
    return c.get(ruta + params)


def pruebas_google():
    seccion("2. Google (validación real de id_token contra simulado local)")

    config_google(activo=False)
    r = _callback("google")
    destino = urllib.parse.unquote(r.headers.get("Location", ""))
    comprobar("2.1 · sin credenciales configuradas → error claro",
              "no está configurado" in destino or r.status_code == 400,
              f"{r.status_code} {destino[:60]}")

    config_google(activo=True)
    _FALSO["google"]["respuesta"] = firmar_rsa(_google_claims())
    _FALSO["apple"] = {}
    config_apple(activo=False)

    r = _callback("google", state="state-malo", cookie_state="state-bueno")
    motivo = urllib.parse.unquote(
        urllib.parse.parse_qs(urllib.parse.urlparse(r.headers.get(
            "Location", "")).fragment).get("motivo", [""])[0])
    comprobar("2.2 · state inválido → rechazo (CSRF)",
              "state" in motivo, motivo)

    r = _callback("google")
    motivo = urllib.parse.unquote(
        urllib.parse.parse_qs(urllib.parse.urlparse(r.headers.get(
            "Location", "")).fragment).get("motivo", [""])[0])
    if motivo:
        comprobar("2.3 · callback válido → sesión creada", False, motivo)
    else:
        accion = urllib.parse.parse_qs(urllib.parse.urlparse(
            r.headers.get("Location", "")).fragment).get("auth", [""])[0]
        cookies = " ".join(r.headers.getlist("Set-Cookie"))
        comprobar("2.3 · callback válido → sesión creada",
                  accion == "vale" and "lds_sesion=" in cookies,
                  f"{accion} {cookies[:60]}")

    # segundo login con el MISMO sub: no duplica
    usuarios_antes = len(lds_auth._leer_json("usuarios.json", {})["usuarios"])
    _FALSO["google"]["respuesta"] = firmar_rsa(_google_claims())
    _callback("google")
    usuarios_despues = len(lds_auth._leer_json("usuarios.json", {})["usuarios"])
    comprobar("2.4 · segundo acceso con la misma identidad → sin duplicados",
              usuarios_antes == usuarios_despues,
              f"{usuarios_antes} → {usuarios_despues}")

    # la cuenta creada es free, sin contraseña, con Google vinculado
    reg = lds_auth.usuario_por_sub("google", "sub-google-1")
    comprobar("2.5 · cuenta creada por Google: rol free, sin contraseña",
              reg and reg.get("rol") == "free" and not reg.get("hash")
              and not reg.get("sal"), str(reg)[:90])
    m = lds_auth.metodos_acceso(reg)
    comprobar("2.6 · métodos: google vinculado, contraseña ausente",
              m["google"] == "sub-google-1" and m["password"] is False)
    c_sub = cliente()
    r = c_sub.post("/api/auth/login",
                   json={"usuario": reg["usuario"], "contrasena": "loquesea1!"})
    comprobar("2.7 · una cuenta de Google NO se puede tomar por contraseña",
              r.status_code == 401, r.status_code)

    # nonce incorrecto en el token
    _FALSO["google"]["respuesta"] = firmar_rsa(_google_claims(nonce="otro"))
    r = _callback("google")
    motivo = urllib.parse.unquote(
        urllib.parse.parse_qs(urllib.parse.urlparse(r.headers.get(
            "Location", "")).fragment).get("motivo", [""])[0])
    comprobar("2.8 · nonce que no coincide → rechazo", "nonce" in motivo, motivo)

    _FALSO["google"]["respuesta"] = firmar_rsa(_google_claims(iss="https://malvado.example"))
    r = _callback("google")
    motivo = urllib.parse.unquote(
        urllib.parse.parse_qs(urllib.parse.urlparse(r.headers.get(
            "Location", "")).fragment).get("motivo", [""])[0])
    comprobar("2.9 · emisor inválido → rechazo", "emisor" in motivo, motivo)

    _FALSO["google"]["respuesta"] = firmar_rsa(_google_claims(aud="otra-app"))
    r = _callback("google")
    motivo = urllib.parse.unquote(
        urllib.parse.parse_qs(urllib.parse.urlparse(r.headers.get(
            "Location", "")).fragment).get("motivo", [""])[0])
    comprobar("2.10 · audiencia de otra app → rechazo",
              "no es para esta aplicación" in motivo, motivo)

    _FALSO["google"]["respuesta"] = firmar_rsa(
        _google_claims(exp=time.time() - 600))   # 10 min: fuera de tolerancia
    r = _callback("google")
    motivo = urllib.parse.unquote(
        urllib.parse.parse_qs(urllib.parse.urlparse(r.headers.get(
            "Location", "")).fragment).get("motivo", [""])[0])
    comprobar("2.11 · id_token caducado → rechazo", "caducado" in motivo, motivo)

    _FALSO["google"]["respuesta"] = firmar_rsa_manipulado(_google_claims())
    r = _callback("google")
    motivo = urllib.parse.unquote(
        urllib.parse.parse_qs(urllib.parse.urlparse(r.headers.get(
            "Location", "")).fragment).get("motivo", [""])[0])
    comprobar("2.12 · firma manipulada → rechazo",
              "firma" in motivo, motivo)

    _FALSO["google"]["respuesta"] = firmar_rsa(_google_claims(), kid="otra-clave")
    r = _callback("google")
    motivo = urllib.parse.unquote(
        urllib.parse.parse_qs(urllib.parse.urlparse(r.headers.get(
            "Location", "")).fragment).get("motivo", [""])[0])
    comprobar("2.13 · kid desconocido → rechazo", "clave" in motivo, motivo)

    # correo NO verificado: se crea la cuenta pero sin guardar el correo
    _FALSO["google"]["respuesta"] = firmar_rsa(
        _google_claims(sub="sub-google-sinverif",
                       email="sin.verificar@example.com",
                       email_verified=False))
    _callback("google")
    reg = lds_auth.usuario_por_sub("google", "sub-google-sinverif")
    usuarios_antes = len(lds_auth._leer_json("usuarios.json",
                                              {})["usuarios"])
    comprobar("2.14 · correo no verificado → cuenta sin correo guardado",
              reg and not reg.get("email"), str(reg)[:90])

    # correo verificado que YA tiene cuenta (ana): aviso, sin vincular
    _FALSO["google"]["respuesta"] = firmar_rsa(
        _google_claims(sub="sub-google-ana", email="ana@example.com"))
    r = _callback("google")
    accion = urllib.parse.parse_qs(urllib.parse.urlparse(r.headers.get(
        "Location", "")).fragment).get("auth", [""])[0]
    motivo = urllib.parse.unquote(
        urllib.parse.parse_qs(urllib.parse.urlparse(r.headers.get(
            "Location", "")).fragment).get("motivo", [""])[0])
    # El PROVEEDOR verificó el correo: la cuenta que ya lo tiene es de la misma
    # persona. Se VINCULA (no se crea una cuenta duplicada) y se abre sesión.
    comprobar("2.15 · correo verificado de cuenta existente → se VINCULA",
              accion == "vale" and "lds_sesion=" in " ".join(
                  r.headers.getlist("Set-Cookie")),
              f"{accion} {motivo[:60]}")
    reg_ana = lds_auth.usuario_por_sub("google", "sub-google-ana")
    comprobar("2.15b · la identidad queda en la cuenta de ana (sin duplicar)",
              reg_ana and reg_ana["usuario"] == "ana", str(reg_ana)[:60])
    comprobar("2.15c · no se ha creado ninguna cuenta nueva",
              len(lds_auth._leer_json("usuarios.json", {})["usuarios"])
              == usuarios_antes)

    # intento de secuestro del admin con correo NO VERIFICADO: no se vincula
    # (nadie ha demostrado controlar esa dirección).
    _FALSO["google"]["respuesta"] = firmar_rsa(
        _google_claims(sub="sub-atacante", email="admin@example.com",
                       email_verified=False))
    r = _callback("google")
    accion = urllib.parse.parse_qs(urllib.parse.urlparse(r.headers.get(
        "Location", "")).fragment).get("auth", [""])[0]
    comprobar("2.17 · correo no verificado NO se vincula a la cuenta ajena",
              lds_auth.usuario_por_sub("google", "sub-atacante") is None
              or lds_auth.usuario_por_sub("google",
                                          "sub-atacante")["usuario"] != "admin",
              accion)
    vin = lds_auth._vinculaciones()["google"]
    comprobar("2.17b · el sub atacante no apunta a la cuenta del admin",
              all(n != "admin" for s2, n in vin.items()
                  if s2 == "sub-atacante"), str(vin.get("sub-atacante")))

    # vínculo por callback con sesión ACTIVA (lo que hace «Vincular» en
    # «Mi cuenta»): la cuenta en uso queda vinculada, sin cambiar de sesión
    lds_auth.crear_usuario("sesionlink", PW, "free")
    c_link = cliente("sesionlink", PW)
    _FALSO["google"]["respuesta"] = firmar_rsa(
        _google_claims(sub="sub-link-sesion", email="link.sesion@example.com"))
    r = _callback("google", cliente_http=c_link, sesion_activa=True)
    accion2 = urllib.parse.parse_qs(urllib.parse.urlparse(
        r.headers.get("Location", "")).fragment).get("auth", [""])[0]
    reg_link = lds_auth.usuario_por_sub("google", "sub-link-sesion")
    comprobar("2.20 · callback con sesión activa VINCULA (no cambia de cuenta)",
              accion2 == "vinculado"
              and reg_link and reg_link["usuario"] == "sesionlink",
              f"{accion2} {reg_link and reg_link['usuario']}")

    # correo del admin vinculado por el PROPIO admin (desde Mi cuenta)
    _FALSO["google"]["respuesta"] = firmar_rsa(
        _google_claims(sub="sub-admin", email="admin@example.com"))
    r = C_ADMIN.post("/api/auth/vinculos",
                     json={"proveedor": "google",
                           "id_token": _FALSO["google"]["respuesta"]})
    comprobar("2.18 · el admin SÍ puede vincular su cuenta desde su sesión",
              r.status_code == 200, r.get_data(as_text=True)[:80])
    m = r.get_json() or {}
    comprobar("2.19 · el vínculo queda registrado",
              (m.get("metodos") or {}).get("google") == "sub-admin")


# ──────────────────────────────────────────────────────────────
# 3. Vinculación y desvinculación
# ──────────────────────────────────────────────────────────────

def pruebas_vinculacion():
    seccion("3. Vinculación segura de métodos")
    _FALSO["google"]["respuesta"] = firmar_rsa(
        _google_claims(sub="sub-para-luis", email="luis.google@example.com"))
    r = C_LUIS.post("/api/auth/vinculos", json={
        "proveedor": "google",
        "id_token": _FALSO["google"]["respuesta"]})
    comprobar("3.1 · vincular Google a la cuenta activa → ok",
              r.status_code == 200, r.get_data(as_text=True)[:80])

    # otro usuario no puede robar ese vínculo
    r = C_ANA.post("/api/auth/vinculos", json={
        "proveedor": "google",
        "id_token": _FALSO["google"]["respuesta"]})
    comprobar("3.2 · el mismo vínculo desde otra cuenta → rechazo",
              r.status_code == 400
              and "otro usuario" in (r.get_json() or {}).get("error", ""))

    # luis ya tiene google: vincular otro sub → error
    _FALSO["google"]["respuesta"] = firmar_rsa(
        _google_claims(sub="sub-segundo", email="luis.segunda@example.com"))
    r = C_LUIS.post("/api/auth/vinculos", json={
        "proveedor": "google",
        "id_token": _FALSO["google"]["respuesta"]})
    comprobar("3.3 · segunda cuenta Google a la misma cuenta → rechazo",
              r.status_code == 400 and "desvincú" in
              (r.get_json() or {}).get("error", ""))

    # sin id_token
    r = C_ANA.post("/api/auth/vinculos", json={"proveedor": "google"})
    comprobar("3.4 · vincular sin identidad del proveedor → 400",
              r.status_code == 400)

    # ana tiene contraseña: puede desvincular
    r = C_ANA.delete("/api/auth/vinculos/google")
    comprobar("3.5 · desvincular Google teniendo contraseña → ok",
              r.status_code == 200)
    m = r.get_json() or {}
    comprobar("3.6 · tras desvincular, google desaparece y password sigue",
              (m.get("metodos") or {}).get("google") is None
              and (m.get("metodos") or {}).get("password") is True)

    # cuenta creada por Google sin contraseña: no puede quedarse sin método
    _FALSO["google"]["respuesta"] = firmar_rsa(
        _google_claims(sub="sub-solo-google", email="solo.google@example.com"))
    _callback("google")
    reg = lds_auth.usuario_por_sub("google", "sub-solo-google")
    c_solo = None
    if reg:
        c_solo = app_mod.app.test_client()
        c_solo.set_cookie(lds_auth.COOKIE, lds_auth.nueva_sesion(reg),
                          domain="localhost")
    if c_solo:
        r = c_solo.delete("/api/auth/vinculos/google")
        comprobar("3.7 · quedar sin ningún método → rechazo claro",
                  r.status_code == 400
                  and "único método" in (r.get_json() or {}).get("error", ""))
    else:
        comprobar("3.7 · quedar sin ningún método → rechazo claro", False,
                  "no se pudo crear la cuenta de prueba")

    # sesiones: los roles no cambian por vincular/desvincular
    reg_ana = lds_auth.usuario_por_nombre("ana")
    comprobar("3.8 · vincular/desvincular no altera el rol (sigue free)",
              reg_ana.get("rol") == "free"
              and lds_auth.rol_real(reg_ana) == "free")


# ──────────────────────────────────────────────────────────────
# 4. Apple
# ──────────────────────────────────────────────────────────────

def pruebas_apple():
    seccion("4. Apple (Sign in with Apple, ES256 local)")
    config_apple(activo=True)
    r = C_ANON.get("/api/auth/oauth/estado").get_json()
    comprobar("4.1 · con la clave configurada, Apple aparece activo",
              r["proveedores"]["apple"] is True)

    # el secreto de cliente ES256 se firma aquí: se verifica su contenido
    secreto = lds_oauth._secreto_apple()
    cabecera, cuerpo, firma = secreto.split(".")
    claims = json.loads(_b64dec(cuerpo))
    publica = EC_CLAVE.public_key()
    try:
        publica.verify(_b64dec(firma),
                       (cabecera + "." + cuerpo).encode("ascii"),
                       ec.ECDSA(hashes.SHA256()))
        firma_ok = True
    except Exception:
        firma_ok = False
    comprobar("4.2 · client_secret de Apple: ES256 válido y con iss/aud correctos",
              firma_ok and json.loads(_b64dec(cabecera)).get("alg") == "ES256"
              and claims.get("iss") == "EQUIPO123"
              and claims.get("aud") == "https://appleid.apple.com",
              str(claims)[:80])


    # callback Apple: sub estable y correo privado (relay)
    _FALSO["apple"]["respuesta"] = firmar_rsa({
        "iss": "https://appleid.apple.com",
        "aud": "cliente-apple-test",
        "sub": "sub-apple-1",
        "email": "privado@privaterelay.appleid.com",
        "email_verified": "true",
        "nonce": "nonce-ok",
        "exp": time.time() + 3600,
    })
    r = _callback("apple")
    accion = urllib.parse.parse_qs(urllib.parse.urlparse(r.headers.get(
        "Location", "")).fragment).get("auth", [""])[0]
    comprobar("4.3 · callback Apple válido → cuenta creada y sesión",
              accion == "vale", accion)
    recibido = _FALSO["recibido"].get("/apple/token", {})
    comprobar("4.4 · el canje con Apple envía el client_id y el secreto ES256",
              recibido.get("client_id") == "cliente-apple-test"
              and (recibido.get("client_secret", "").count(".") == 2),
              str({k: (v[:20] + "…") if isinstance(v, str) else v
                   for k, v in recibido.items()})[:120])
    reg = lds_auth.usuario_por_sub("apple", "sub-apple-1")
    comprobar("4.5 · cuenta Apple: reconocida por identificador estable (sub)",
              reg is not None and reg.get("rol") == "free"
              and reg.get("email") == "privado@privaterelay.appleid.com")
    usuarios_antes = len(lds_auth._leer_json("usuarios.json", {})["usuarios"])
    _callback("apple")
    usuarios_despues = len(lds_auth._leer_json("usuarios.json", {})["usuarios"])
    comprobar("4.6 · segundo acceso con Apple → sin duplicados",
              usuarios_antes == usuarios_despues)

    # Apple sin correo (usuario que lo ocultó): se identifica igual por sub
    _FALSO["apple"]["respuesta"] = firmar_rsa({
        "iss": "https://appleid.apple.com", "aud": "cliente-apple-test",
        "sub": "sub-apple-sincorreo", "nonce": "nonce-ok",
        "exp": time.time() + 3600})
    _callback("apple")
    reg2 = lds_auth.usuario_por_sub("apple", "sub-apple-sincorreo")
    comprobar("4.7 · Apple sin correo → cuenta válida por sub (no se inventa email)",
              reg2 is not None and not reg2.get("email"))

    # Apple mal configurado
    config_apple(activo=False)
    r = _callback("apple")
    destino = urllib.parse.unquote(r.headers.get("Location", ""))
    comprobar("4.8 · sin configurar, Apple queda desactivado (no «falso»)",
              r.status_code == 400 or "no está configurado" in destino,
              destino[:60])


# ──────────────────────────────────────────────────────────────
# 5. Administración: credenciales y correo
# ──────────────────────────────────────────────────────────────

# ──────────────────────────────────────────────────────────────
# 5b. Administración de credenciales OAuth (Google / Microsoft)
#     Incidencias reales corregidas:
#       a) guardar con el campo de secreto vacío BORRABA el secreto guardado;
#       b) el resumen no distinguía «sin secreto» de «sin Client ID», así que
#          la interfaz no podía indicar si un proveedor estaba completo.
# ──────────────────────────────────────────────────────────────

def pruebas_admin_credenciales():
    seccion("5b. Credenciales OAuth: guardar, conservar y quitar")

    # --- Google: credenciales completas de partida ---
    config_google(activo=True)
    r = lds_oauth.resumen_config()
    comprobar("5b.1 · el resumen indica Client ID y secreto guardados",
              r["google_client_id"] == "cliente-google-test"
              and r["google_secreto"] is True, str(r)[:120])
    comprobar("5b.2 · Google figura como activo (Credenciales completas)",
              lds_oauth.estado()["google"] is True)

    # --- guardar con el secreto VACÍO: debe CONSERVARLO ---
    lds_oauth.fijar_config("google", {"google_client_id": "cliente-google-test",
                                      "google_client_secret": ""})
    r = lds_oauth.resumen_config()
    c = lds_auth._leer_json("config_ia.json", {})
    comprobar("5b.3 · guardar sin escribir el secreto lo CONSERVA",
              c.get("google_client_secret") == "secreto-de-prueba"
              and r["google_secreto"] is True,
              "secreto en disco: %s / resumen: %s" % (
                  "presente" if c.get("google_client_secret") else "AUSENTE",
                  r["google_secreto"]))
    comprobar("5b.4 · y el proveedor sigue activo tras conservarlo",
              lds_oauth.estado()["google"] is True)

    # --- sustituir el secreto por uno nuevo ---
    lds_oauth.fijar_config("google", {"google_client_secret": "secreto-sustituido"})
    c = lds_auth._leer_json("config_ia.json", {})
    comprobar("5b.5 · un secreto nuevo sustituye al anterior",
              c.get("google_client_secret") == "secreto-sustituido")

    # --- Microsoft: guardar desde cero ---
    lds_oauth.fijar_config("microsoft", {"microsoft_client_id": "cliente-ms-test",
                                         "microsoft_client_secret": "secreto-ms"})
    r = lds_oauth.resumen_config()
    comprobar("5b.6 · Microsoft queda con Client ID y secreto guardados",
              r["microsoft_client_id"] == "cliente-ms-test"
              and r["microsoft_secreto"] is True, str(r)[:120])
    comprobar("5b.7 · Microsoft figura activo al estar completo",
              lds_oauth.estado()["microsoft"] is True)

    # --- aislamiento entre proveedores ---
    c = lds_auth._leer_json("config_ia.json", {})
    comprobar("5b.8 · guardar Microsoft NO toca las credenciales de Google",
              c.get("google_client_id") == "cliente-google-test"
              and c.get("google_client_secret") == "secreto-sustituido")

    # --- credenciales incompletas: solo Client ID ---
    lds_oauth.fijar_config("microsoft", {"microsoft_client_id": "cliente-ms-solo-id"})
    r = lds_oauth.resumen_config()
    comprobar("5b.9 · con solo el Client ID, el resumen lo indica (incompletas)",
              r["microsoft_client_id"] == "cliente-ms-solo-id"
              and r["microsoft_secreto"] is True,
              "el secreto previo se conserva: %s" % r["microsoft_secreto"])
    lds_oauth.fijar_config("apple", {"apple_client_id": "solo-id-apple"})
    r = lds_oauth.resumen_config()
    comprobar("5b.10 · Apple con solo Client ID no está activo",
              r["apple_client_id"] == "solo-id-apple"
              and r["apple_secreto"] is False
              and lds_oauth.estado()["apple"] is False)
    lds_oauth.fijar_config("apple", {})     # limpia Apple para el resto

    # --- «Quitar»: borra todo y pide confirmación en la interfaz ---
    lds_oauth.fijar_config("microsoft", {})
    r = lds_oauth.resumen_config()
    comprobar("5b.11 · «Quitar» deja Microsoft sin Client ID ni secreto",
              r["microsoft_client_id"] == "" and r["microsoft_secreto"] is False)
    comprobar("5b.12 · «Quitar» deja Microsoft inactivo",
              lds_oauth.estado()["microsoft"] is False)
    c = lds_auth._leer_json("config_ia.json", {})
    comprobar("5b.13 · «Quitar» de Microsoft no afecta a Google",
              c.get("google_client_id") == "cliente-google-test"
              and c.get("google_client_secret") == "secreto-sustituido")

    # --- el resumen Nunca contiene valores de secreto ---
    import json as _json
    r = lds_oauth.resumen_config()
    texto = _json.dumps(r)
    comprobar("5b.14 · el resumen JSON no contiene ningún valor de secreto",
              "secreto-sustituido" not in texto and "secreto-de-prueba" not in texto
              and "clave_pem" not in texto, texto[:120])
    comprobar("5b.15 · el resumen solo trae booleanos de secreto",
              isinstance(r["google_secreto"], bool)
              and isinstance(r["microsoft_secreto"], bool)
              and isinstance(r["apple_secreto"], bool))

    # --- el resumen no arrastra claves muertas ni estados ficticios ---
    esperadas = {"google_client_id", "microsoft_client_id", "apple_client_id",
                 "google_secreto", "microsoft_secreto", "apple_secreto"}
    comprobar("5b.15b · el resumen tiene exactamente las claves esperadas",
              set(r) == esperadas,
              "recibidas: %s" % sorted(set(r) ^ esperadas))
    comprobar("5b.15c · ninguna clave sugiere «configurado» sin estarlo",
              not any("configurado" in k for k in r), sorted(r))

    # --- por HTTP: GET y POST tampoco filtran secretos ---
    r = C_ADMIN.get("/api/admin/oauth")
    cuerpo = r.get_data(as_text=True)
    comprobar("5b.16 · GET /api/admin/oauth no filtra el secreto",
              r.status_code == 200 and "secreto-sustituido" not in cuerpo
              and '"google_secreto"' in cuerpo, cuerpo[:120])
    r = C_ADMIN.post("/api/admin/oauth", json={
        "proveedor": "google",
        "valores": {"google_client_id": "cliente-google-test",
                    "google_client_secret": ""}})
    comprobar("5b.17 · POST /api/admin/oauth responde ok sin filtrar el secreto",
              r.status_code == 200 and "secreto-sustituido" not in r.get_data(as_text=True),
              r.get_data(as_text=True)[:120])
    c = lds_auth._leer_json("config_ia.json", {})
    comprobar("5b.18 · el POST con secreto vacío conserva el guardado",
              c.get("google_client_secret") == "secreto-sustituido")
    r = C_ADMIN.post("/api/admin/oauth", json={"proveedor": "inventado",
                                               "valores": {}})
    comprobar("5b.19 · proveedor no válido → 400", r.status_code == 400)
    r = C_ANA.post("/api/admin/oauth", json={"proveedor": "google", "valores": {}})
    comprobar("5b.20 · un no-admin no puede cambiar credenciales (403)",
              r.status_code == 403)

    # --- estado público: solo dice si el proveedor puede iniciar el acceso ---
    r = C_ADMIN.get("/api/auth/oauth/estado")
    d = r.get_json()
    comprobar("5b.21 · el estado público no incluye credenciales",
              r.status_code == 200 and "config" not in d
              and set(d.get("proveedores", {})) == {"google", "microsoft", "apple"},
              str(d)[:120])

    # restaurar Google para las pruebas siguientes
    config_google(activo=True)


def pruebas_admin_extras():
    seccion("5. Administración (OAuth y SMTP)")

    r = C_ADMIN.get("/api/admin/oauth").get_data(as_text=True)
    comprobar("5.1 · /api/admin/oauth no filtra secretos",
              "secreto-de-prueba" not in r and "clave_pem" not in r
              and "google_client_id" in r, r[:100])
    r = C_ANA.get("/api/admin/oauth")
    comprobar("5.2 · solo el admin consulta configuración OAuth (403)",
              r.status_code == 403)
    r = C_ANA.get("/api/admin/correo")
    comprobar("5.3 · solo el admin consulta el correo (403)",
              r.status_code == 403)

    # guardar SMTP: la respuesta nunca devuelve la contraseña
    r = C_ADMIN.post("/api/admin/correo", json={
        "smtp_host": "smtp.example.com", "smtp_puerto": 587,
        "smtp_usuario": "correo@example.com",
        "smtp_contrasena": "SecretoSMTP123", "smtp_desde": "correo@example.com",
        "smtp_starttls": True, "smtp_activo": True})
    cuerpo = r.get_data(as_text=True)
    comprobar("5.4 · guardar SMTP → ok y sin devolver la contraseña",
              r.status_code == 200 and "SecretoSMTP123" not in cuerpo, cuerpo)
    r = C_ADMIN.get("/api/admin/correo").get_data(as_text=True)
    comprobar("5.5 · el estado del correo tampoco expone la contraseña",
              "SecretoSMTP123" not in r and '"host"' in r, r[:100])

    # buzón local: contiene el enlace de recuperación pendiente
    r = C_ADMIN.get("/api/admin/correos-pendientes")
    pend = (r.get_json() or {}).get("pendientes", [])
    comprobar("5.6 · el buzón local guarda los enlaces no enviados",
              r.status_code == 200 and any("?recuperar=" in c.get("cuerpo", "")
                                           for c in pend),
              str(pend)[:80])

    # el admin puede fijar el correo (necesario para la recuperación)
    r = C_ADMIN.post("/api/admin/usuarios/luis/correo",
                     json={"email": "luis.ds@example.com"})
    comprobar("5.8 · el admin fija el correo de una cuenta",
              r.status_code == 200, r.get_data(as_text=True)[:80])
    r = C_ADMIN.post("/api/admin/usuarios/luis/correo",
                     json={"email": "correo-invalido"})
    comprobar("5.9 · correo con formato inválido → 400", r.status_code == 400)
    r = C_ADMIN.post("/api/admin/usuarios/ana/correo",
                     json={"email": "luis.ds@example.com"})
    comprobar("5.10 · no se repite el correo de otra cuenta (400)",
              r.status_code == 400)
    r = C_ANA.post("/api/admin/usuarios/luis/correo",
                   json={"email": "intento@example.com"})
    comprobar("5.11 · un no-admin no puede fijar correos (403)",
              r.status_code == 403)
    r = C_ADMIN.post("/api/admin/usuarios/noexiste/correo",
                     json={"email": "x@example.com"})
    comprobar("5.12 · usuario inexistente → 404", r.status_code == 404)
    r = C_ADMIN.get("/api/admin/usuarios")
    luis = [u for u in (r.get_json() or {}).get("usuarios", [])
            if u.get("usuario") == "luis"][0]
    comprobar("5.13 · el correo queda visible en el listado de usuarios",
              luis.get("email") == "luis.ds@example.com", str(luis)[:80])
    # vaciar el correo se permite (queda sin recuperación posible)
    r = C_ADMIN.post("/api/admin/usuarios/luis/correo", json={"email": ""})
    comprobar("5.14 · se puede dejar el correo vacío", r.status_code == 200)

    # ── oleada 1: borrar usuario cierra sus sesiones ──
    r = C_ADMIN.post("/api/admin/usuarios", json={
        "usuario": "borrado", "contrasena": "ClaveBorrado1!", "rol": "free"})
    c_borra = cliente("borrado", "ClaveBorrado1!")
    r = c_borra.post("/analyze", json={"texto": "texto de prueba"})
    comprobar("5.26 · antes de borrar, la cuenta funciona",
              r.status_code == 200, f"{r.status_code}")
    r = C_ADMIN.delete("/api/admin/usuarios/borrado")
    comprobar("5.27 · borrar usuario → ok",
              r.status_code == 200
              and (r.get_json() or {}).get("sesiones_cerradas") is True)
    r = c_borra.post("/analyze", json={"texto": "texto de prueba"})
    comprobar("5.28 · tras borrar, su sesión deja de funcionar (401)",
              r.status_code == 401, f"{r.status_code}")
    # tokens de recuperación caducados se limpian al pedir uno nuevo
    import time as _t
    viejos = {"hashfalso": {"usuario": "ana", "caduca": _t.time() - 10}}
    json.dump(viejos, open(os.path.join(DIR_TMP, "recuperaciones.json"), "w"))
    lds_auth.solicitar_recuperacion("luis@example.com")
    restantes = json.load(open(os.path.join(DIR_TMP, "recuperaciones.json")))
    comprobar("5.29 · los tokens caducados se purgan al solicitar uno nuevo",
              "hashfalso" not in restantes, str(list(restantes)))

    # ── oleada 4: cierre de sesiones remotas y registro de seguridad ──
    lds_auth.crear_usuario("multisesion", "ClaveMulti1!", "free")
    c_m1 = cliente("multisesion", "ClaveMulti1!")
    c_m2 = cliente("multisesion", "ClaveMulti1!")
    r = c_m1.post("/api/auth/sesiones/cerrar-todas", json={})
    comprobar("5.38 · cerrar sesiones en otros dispositivos → ok",
              r.status_code == 200, r.get_data(as_text=True)[:60])
    n = (r.get_json() or {}).get("sesiones_cerradas")
    comprobar("5.39 · informa de cuántas sesiones cerró",
              isinstance(n, int) and n >= 1, str(n))
    r = c_m1.post("/analyze", json={"texto": "sigo dentro"})
    comprobar("5.40 · la sesión actual sigue funcionando",
              r.status_code == 200, f"{r.status_code}")
    r = c_m2.post("/analyze", json={"texto": "cerrada"})
    comprobar("5.41 · la otra sesión quedó cerrada (401)",
              r.status_code == 401, f"{r.status_code}")
    r = C_ADMIN.get("/api/admin/eventos")
    comprobar("5.42 · el admin ve el registro de seguridad",
              r.status_code == 200 and "eventos" in (r.get_json() or {}),
              r.get_data(as_text=True)[:60])
    cuerpo = r.get_data(as_text=True)
    comprobar("5.43 · el registro no contiene secretos",
              "hash" not in cuerpo.lower() and "clave" not in cuerpo.lower(),
              cuerpo[:80])
    r = C_ANA.get("/api/admin/eventos")
    comprobar("5.44 · un usuario no puede ver el registro (403)",
              r.status_code == 403)

    # ── oleada 1: rol y estado afectan a las sesiones abiertas ──
    lds_auth.crear_usuario("degradado", "ClaveDegra1!", "admin")
    c_deg = cliente("degradado", "ClaveDegra1!")
    r = c_deg.get("/api/admin/usuarios")
    comprobar("5.30 · siendo admin, administra (200)", r.status_code == 200)
    r = C_ADMIN.post("/api/admin/usuarios/degradado/rol", json={"rol": "free"})
    comprobar("5.31 · bajar de rol → ok con sesiones cerradas",
              r.status_code == 200
              and (r.get_json() or {}).get("sesiones_cerradas") is True)
    r = c_deg.get("/api/admin/usuarios")
    comprobar("5.32 · tras degradarle, su sesión ya no administra (401)",
              r.status_code == 401, f"{r.status_code}")
    r = c_deg.post("/analyze", json={"texto": "hola"})
    comprobar("5.33 · y tampoco accede a la app hasta volver a entrar",
              r.status_code == 401, f"{r.status_code}")
    c_deg2 = cliente("degradado", "ClaveDegra1!")
    r = c_deg2.get("/api/auth/session")
    comprobar("5.34 · puede volver a entrar como free",
              r.status_code == 200
              and (r.get_json() or {}).get("rol") == "free")
    # bloqueo: acceso cerrado de inmediato
    lds_auth.crear_usuario("bloqueado", "ClaveBloq1!", "free")
    c_bloq = cliente("bloqueado", "ClaveBloq1!")
    r = C_ADMIN.post("/api/admin/usuarios/bloqueado/estado",
                     json={"estado": "bloqueado"})
    comprobar("5.35 · bloquear → ok con sesiones cerradas",
              r.status_code == 200
              and (r.get_json() or {}).get("sesiones_cerradas") is True)
    r = c_bloq.post("/analyze", json={"texto": "hola"})
    comprobar("5.36 · bloqueado: su sesión abierta deja de funcionar (401)",
              r.status_code == 401, f"{r.status_code}")
    r = C_ADMIN.post("/api/admin/usuarios/bloqueado/estado",
                     json={"estado": "activo"})
    c_bloq2 = cliente()
    r = c_bloq2.post("/api/auth/login",
                     json={"usuario": "bloqueado", "contrasena": "ClaveBloq1!"})
    comprobar("5.37 · reactivado: entra de nuevo",
              r.status_code == 200, f"{r.status_code}")

    # ── oleada 1: endurecimiento de cuentas ──
    r = C_ADMIN.post("/api/admin/usuarios", json={
        "usuario": "Invitado", "contrasena": "RoboCuenta1!", "rol": "free"})
    comprobar("5.15 · el nombre «Invitado» queda reservado (400)",
              r.status_code == 400)
    r = C_ADMIN.post("/api/admin/usuarios", json={
        "usuario": "duplicado", "contrasena": "ClaveDuplic1!", "rol": "free",
        "email": "ana@example.com"})
    comprobar("5.16 · no se crean dos cuentas con el mismo correo (400)",
              r.status_code == 400
              and "correo" in (r.get_json() or {}).get("error", ""))
    # sesión anónima: ninguna operación de cuenta
    c_inv = cliente()
    r = c_inv.post("/api/auth/invitado")
    r = c_inv.get("/api/auth/metodos")
    comprobar("5.17 · el acceso Free anónimo no ve métodos de cuenta (403)",
              r.status_code == 403, f"{r.status_code}")
    r = c_inv.post("/api/auth/vinculos",
                   json={"proveedor": "google", "id_token": "x.y.z"})
    comprobar("5.18 · el acceso Free anónimo no puede vincular (403)",
              r.status_code == 403)
    r = c_inv.delete("/api/auth/vinculos/google")
    comprobar("5.19 · el acceso Free anónimo no puede desvincular (403)",
              r.status_code == 403)
    r = c_inv.post("/api/auth/cambiar-contrasena",
                   json={"actual": "", "nueva": "ClaveRobo1234!"})
    comprobar("5.20 · el acceso Free anónimo no cambia contraseñas (403)",
              r.status_code == 403)
    r = c_inv.post("/api/auth/contrasena",
                   json={"actual": "", "nueva": "ClaveRobo1234!"})
    # 404/405 (el 405 es del catch-all de estáticos, que solo admite GET):
    # lo importante es que YA NO hay una ruta POST que cambie contraseñas.
    comprobar("5.21 · el endpoint duplicado de contraseña ya no existe",
              r.status_code in (404, 405)
              and not (r.get_json() or {}).get("ok"), f"{r.status_code}")

    # cuenta sin contraseña (Google): puede DEFINIR una
    _FALSO["google"]["respuesta"] = firmar_rsa(
        _google_claims(sub="sub-definir-pw", email="definir.pw@example.com"))
    _FALSO["apple"] = {}
    config_google(activo=True)
    _callback("google")
    reg = lds_auth.usuario_por_sub("google", "sub-definir-pw")
    c_def = None
    if reg:
        c_def = app_mod.app.test_client()
        c_def.set_cookie(lds_auth.COOKIE, lds_auth.nueva_sesion(reg),
                         domain="localhost")
    if c_def:
        r = c_def.post("/api/auth/cambiar-contrasena",
                       json={"actual": "", "nueva": "ClaveDefinida1!"})
        comprobar("5.22 · cuenta sin contraseña PUEDE definirla",
                  r.status_code == 200, r.get_data(as_text=True)[:80])
        c_def2 = cliente()
        r = c_def2.post("/api/auth/login", json={
            "usuario": reg["usuario"], "contrasena": "ClaveDefinida1!"})
        comprobar("5.23 · y entrar despu\u00e9s con usuario y contrase\u00f1a",
                  r.status_code == 200, f"{r.status_code}")
        m = lds_auth.metodos_acceso(lds_auth.usuario_por_nombre(reg["usuario"]))
        comprobar("5.24 · los m\u00e9todos quedan contrase\u00f1a + Google",
                  m["password"] is True and m["google"] == "sub-definir-pw",
                  str(m))
        # ahora s\u00ed hace falta la contrase\u00f1a actual para cambiarla
        r = c_def2.post("/api/auth/cambiar-contrasena",
                        json={"actual": "no-es", "nueva": "OtraClave1234!"})
        comprobar("5.25 · con contrase\u00f1a definida, cambiarla exige la actual",
                  r.status_code == 400)
    else:
        comprobar("5.22 · cuenta sin contraseña PUEDE definirla", False,
                  "no se pudo crear la cuenta de prueba")

    # estado público de proveedores (sin secretos)
    r = C_ANON.get("/api/auth/oauth/estado").get_json()
    comprobar("5.7 · /api/auth/oauth/estado da disponibilidad sin secretos",
              r["ok"] and "secreto" not in json.dumps(r).lower()
              and isinstance(r["proveedores"].get("google"), bool))


# ──────────────────────────────────────────────────────────────

def pruebas_microsoft():
    seccion("6. Microsoft (flujo completo con id_token validado)")
    config_microsoft(activo=False)
    r = _callback("microsoft")
    destino = urllib.parse.unquote(r.headers.get("Location", ""))
    comprobar("6.1 · sin credenciales → error claro",
              "no está configurado" in destino or r.status_code == 400,
              f"{r.status_code} {destino[:60]}")

    config_microsoft(activo=True)
    config_google(activo=False)
    config_apple(activo=False)

    # 6.2 el estado declara Microsoft activo
    r_est = C_ANON.get("/api/auth/oauth/estado").get_json()
    comprobar("6.2 · el servidor publica Microsoft como activo",
              r_est["proveedores"].get("microsoft") is True,
              str(r_est["proveedores"]))

    # 6.3 /inicio redirige a Microsoft con el callback HTTPS y PKCE
    c_ini = app_mod.app.test_client()
    r_ini = c_ini.get("/api/auth/oauth/microsoft/inicio")
    loc = r_ini.headers.get("Location", "")
    comprobar("6.3 · el inicio redirige a Microsoft Identity Platform",
              "login.microsoftonline.com" in loc, loc[:60])
    comprobar("6.3 · el callback viaja con https (no http)",
              "https://" in loc and "http://" not in loc.split("state=")[0].replace("https://", ""),
              loc[:120])
    comprobar("6.3 · el callback es el acordado",
              urllib.parse.unquote(loc).find(
                  "/api/auth/oauth/microsoft/callback") > 0, loc[:120])
    comprobar("6.3 · PKCE y state presentes",
              "code_challenge=" in loc and "state=" in loc)

    # 6.4 flujo completo: sesión creada
    _FALSO["microsoft"] = {}
    _FALSO["microsoft"]["respuesta"] = firmar_rsa(_microsoft_claims())
    r = _callback("microsoft")
    frag = urllib.parse.parse_qs(
        urllib.parse.urlparse(r.headers.get("Location", "")).fragment)
    comprobar("6.4 · callback válido → sesión creada",
              frag.get("auth", [""])[0] == "vale"
              and "lds_sesion=" in " ".join(r.headers.getlist("Set-Cookie")),
              f"{frag.get('auth')}")

    # 6.5 misma identidad otra vez → sin duplicados
    antes = len(lds_auth._leer_json("usuarios.json", {})["usuarios"])
    _FALSO["microsoft"]["respuesta"] = firmar_rsa(_microsoft_claims())
    _callback("microsoft")
    despues = len(lds_auth._leer_json("usuarios.json", {})["usuarios"])
    comprobar("6.5 · segundo acceso con la misma identidad → sin duplicados",
              antes == despues, f"{antes} → {despues}")

    # 6.6 la cuenta queda sin contraseña y con Microsoft vinculado
    reg = lds_auth.usuario_por_sub("microsoft", "sub-microsoft-1")
    comprobar("6.6 · cuenta de Microsoft: rol free y sin contraseña",
              reg and reg.get("rol") == "free" and not reg.get("hash"),
              str(reg)[:80])
    m = lds_auth.metodos_acceso(reg)
    comprobar("6.6 · Microsoft vinculado a la cuenta",
              m.get("microsoft") == "sub-microsoft-1", str(m))
    c_sub = cliente()
    r_pw = c_sub.post("/api/auth/login",
                      json={"usuario": reg["usuario"], "contrasena": "loquesea1!"})
    comprobar("6.7 · una cuenta de Microsoft no se toma por contraseña",
              r_pw.status_code == 401, r_pw.status_code)

    # 6.8 firma manipulada → rechazo
    _FALSO["microsoft"]["respuesta"] = firmar_rsa_manipulado(
        _microsoft_claims())
    r = _callback("microsoft")
    motivo = urllib.parse.unquote(
        urllib.parse.parse_qs(urllib.parse.urlparse(r.headers.get(
            "Location", "")).fragment).get("motivo", [""])[0])
    comprobar("6.8 · id_token con firma alterada → rechazo",
              bool(motivo), motivo)

    # 6.9 emisor ajeno → rechazo (aunque el GUID sea válido para Microsoft)
    _FALSO["microsoft"]["respuesta"] = firmar_rsa(
        _microsoft_claims(iss="https://accounts.google.com"))
    r = _callback("microsoft")
    motivo = urllib.parse.unquote(
        urllib.parse.parse_qs(urllib.parse.urlparse(r.headers.get(
            "Location", "")).fragment).get("motivo", [""])[0])
    comprobar("6.9 · emisor que no es de Microsoft → rechazo",
              "emisor" in motivo, motivo)

    # 6.10 audiencia ajena → rechazo
    _FALSO["microsoft"]["respuesta"] = firmar_rsa(
        _microsoft_claims(aud="otro-cliente"))
    r = _callback("microsoft")
    motivo = urllib.parse.unquote(
        urllib.parse.parse_qs(urllib.parse.urlparse(r.headers.get(
            "Location", "")).fragment).get("motivo", [""])[0])
    comprobar("6.10 · id_token de otra aplicación → rechazo",
              "aplicaci" in motivo or "aud" in motivo.lower(), motivo)

    # 6.11 state inválido → rechazo (CSRF)
    r = _callback("microsoft", state="state-malo", cookie_state="state-bueno")
    motivo = urllib.parse.unquote(
        urllib.parse.parse_qs(urllib.parse.urlparse(r.headers.get(
            "Location", "")).fragment).get("motivo", [""])[0])
    comprobar("6.11 · state inválido → rechazo (CSRF)", "state" in motivo, motivo)

    # 6.12 el correo VERIFICADO coincide con una cuenta existente → se
    #      vincula a esa cuenta: ni cuenta duplicada ni cuenta ajena tocada.
    existente = lds_auth.usuario_por_email("ana@example.com")
    _FALSO["microsoft"]["respuesta"] = firmar_rsa(
        _microsoft_claims(sub="sub-microsoft-2",
                          email="ana@example.com"))
    r = _callback("microsoft")
    destino = urllib.parse.unquote(r.headers.get("Location", ""))
    comprobar("6.12 · correo verificado de cuenta existente → se vincula",
              destino.endswith("#auth=vale")
              and "lds_sesion=" in " ".join(r.headers.getlist("Set-Cookie")),
              destino[:70])
    reg_ms = lds_auth.usuario_por_sub("microsoft", "sub-microsoft-2")
    comprobar("6.12b · la identidad de Microsoft queda en la cuenta de ana",
              reg_ms and reg_ms["usuario"] == existente["usuario"],
              str(reg_ms)[:60])
    comprobar("6.12c · no se ha creado ninguna cuenta duplicada",
              len([u for u in lds_auth._leer_json("usuarios.json",
                                                  {})["usuarios"]
                   if u.get("email") == "ana@example.com"]) == 1)

    # 6.12d correo de otra cuenta SIN verificar → nunca se vincula
    _FALSO["microsoft"]["respuesta"] = firmar_rsa(
        _microsoft_claims(sub="sub-microsoft-atacante",
                          email="admin@example.com",
                          email_verified=False))
    r = _callback("microsoft")
    destino = urllib.parse.unquote(r.headers.get("Location", ""))
    vin_ms = lds_auth._vinculaciones()["microsoft"]
    comprobar("6.12d · correo no verificado NO se vincula a la cuenta ajena",
              vin_ms.get("sub-microsoft-atacante") != "admin",
              destino[:70])

    # 6.13 cancelación del usuario (sin código) → error claro
    r = _callback("microsoft", code="")
    motivo = urllib.parse.unquote(
        urllib.parse.parse_qs(urllib.parse.urlparse(r.headers.get(
            "Location", "")).fragment).get("motivo", [""])[0])
    comprobar("6.13 · el usuario cancela en Microsoft → error claro",
              "código" in motivo or "code" in motivo.lower(), motivo)

    # 6.14 el administrador puede guardar y quitar credenciales
    c_adm = cliente("admin", PW)
    r_ok = c_adm.post("/api/admin/oauth", json={
        "proveedor": "microsoft",
        "valores": {"microsoft_client_id": "cliente-microsoft-test",
                    "microsoft_client_secret": "secreto-de-prueba"}})
    comprobar("6.14 · el administrador guarda credenciales de Microsoft",
              r_ok.get_json().get("ok") is True
              and r_ok.get_json()["activo"]["microsoft"] is True)
    r_quitar = c_adm.post("/api/admin/oauth", json={
        "proveedor": "microsoft", "valores": {}})
    comprobar("6.14 · el administrador puede quitarlas (Microsoft)",
              r_quitar.get_json()["activo"]["microsoft"] is False)
    # regresión: «quitar» debe borrar de verdad (antes no hacía nada)
    c_adm.post("/api/admin/oauth", json={
        "proveedor": "google",
        "valores": {"google_client_id": "cliente-google-test",
                    "google_client_secret": "secreto-de-prueba"}})
    c_adm.post("/api/admin/oauth", json={
        "proveedor": "google", "valores": {}})
    cfg = lds_oauth._config()
    comprobar("6.14 · «quitar» borra las credenciales de google también",
              not cfg.get("google_client_id")
              and not cfg.get("google_client_secret"),
              str(list(cfg.keys()))[:80])
    # 6.15 el secreto nunca viaja al cliente
    r_cfg = c_adm.get("/api/admin/oauth").get_json()
    comprobar("6.15 · la configuración pública no contiene el secreto",
              "microsoft_client_secret" not in json.dumps(r_cfg))
    comprobar("6.15 · el estado público (login) tampoco",
              "microsoft_client_secret" not in json.dumps(r_est))
    config_microsoft(activo=False)


def pruebas_identidad_y_pro():
    """Nombre de usuario (perfil + unicidad real) y solicitudes de cuenta Pro."""
    seccion("7. Identidad, nombre de usuario y cuentas Pro")

    # ── nombre desde el perfil del proveedor ──
    _FALSO["google"]["respuesta"] = firmar_rsa(
        _google_claims(sub="sub-nombre-perfil",
                       email="nombre.perfil@example.com",
                       name="Ana Ruiz Alonso"))
    r = _callback("google")
    reg = lds_auth.usuario_por_sub("google", "sub-nombre-perfil")
    comprobar("7.1 · el nombre sale del PERFIL del proveedor",
              bool(reg) and reg["usuario"] == "Ana Ruiz Alonso",
              str(reg and reg.get("usuario")))
    nombre_perfil = reg["usuario"] if reg else ""

    # ── unicidad: en el navegador Y en el servidor ──
    lds_auth.crear_usuario("Nombre Ocupado", "ClaveOcupado12", "free")
    c_ocr = cliente("ana", PW)
    r = c_ocr.post("/api/auth/nombre",
                   json={"nombre": "Nombre Ocupado"})
    comprobar("7.2 · al guardar, el servidor rechaza un nombre ocupado",
              r.status_code == 400, str(r.get_json())[:80])
    err = (r.get_json() or {}).get("error", "")
    comprobar("7.2b · el mensaje es EXACTAMENTE el pedido",
              err == "Nombre de usuario ya en uso, prueba otro", err)

    # dos peticiones simultáneas con el mismo nombre: solo una puede ganar
    import threading
    lds_auth.crear_usuario("renombrable", "ClaveRen12", "free")
    resultados = []
    def renombrar():
        try:
            cc = cliente("renombrable", "ClaveRen12")
            resultados.append(cc.post("/api/auth/nombre",
                                      json={"nombre": "Nombre Unico"}).status_code)
        except Exception as e:
            # En un runner lento (la CI) una peticion simultanea puede morir
            # dentro del hilo: sin recogerla, el informe dice [200, 200] y no
            # se ve que falta una. Se recoge siempre para que el fallo se vea.
            resultados.append("EXC:%s" % type(e).__name__)
    hilos = [threading.Thread(target=renombrar) for _ in range(3)]
    for h in hilos:
        h.start()
    for h in hilos:
        h.join()
    # v3.20.24 · la aserción original exigía [400, 200, 200]: dos de las tres
    # peticiones DEBÍAN fallar. Eso codificaba el defecto. Tres peticiones
    # simultáneas de la MISMA cuenta pidiendo el MISMO nombre son una sola
    # intención repetida (dos pestañas, un doble clic): lo correcto es que las
    # tres salgan bien, que el nombre se escriba UNA sola vez y que no queden
    # dos cuentas con ese nombre. Lo que de verdad hay que proteger —que dos
    # cuentas distintas no acaben con el mismo nombre— se comprueba en 7.7.
    comprobar("7.3 · con 3 peticiones simultáneas de la misma cuenta, ninguna "
              "recibe un falso «ya en uso»",
              resultados.count(200) == 3 and resultados.count(400) == 0,
              str(resultados))
    comprobar("7.3b · y el nombre queda guardado una sola vez",
              len([u for u in lds_auth._leer_json("usuarios.json",
                                                  {})["usuarios"]
                   if u.get("usuario") == "Nombre Unico"]) == 1)
    comprobar("7.3c · y el cambio se registró una sola vez en la auditoría",
              len([e for e in (lds_auth._leer_json("eventos_seguridad.json",
                                                   []) or [])
                   if e.get("tipo") == "cambio_nombre"]) == 1,
              "eventos cambio_nombre: %d" %
              len([e for e in (lds_auth._leer_json("eventos_seguridad.json",
                                                   []) or [])
                   if e.get("tipo") == "cambio_nombre"]))

    # el nombre propio se puede «guardar» sin que sea un cambio ni un error
    c_dup = cliente("Nombre Unico", "ClaveRen12")
    r = c_dup.post("/api/auth/nombre", json={"nombre": "Nombre Unico"})
    comprobar("7.3c · guardar el nombre propio no da error",
              r.status_code == 200, str(r.get_json())[:80])

    # la consulta de disponibilidad informa sin decidir
    r = c_ocr.get("/api/auth/nombre/disponible?nombre="
                  + urllib.parse.quote(nombre_perfil))
    d = r.get_json() or {}
    comprobar("7.4 · la consulta de disponibilidad dice que está ocupado",
              r.status_code == 200 and d.get("disponible") is False
              and d.get("motivo") == "Nombre de usuario ya en uso, prueba otro",
              str(d)[:120])

    # nombres no válidos
    for nombre, etiqueta in (("ab", "demasiado corto"),
                             ("Invitado", "reservado"),
                             ("a" * 41, "demasiado largo")):
        r = c_ocr.post("/api/auth/nombre", json={"nombre": nombre})
        comprobar("7.5 · nombre inválido (%s) → 400" % etiqueta,
                  r.status_code == 400, str(r.get_json())[:80])

    # tras cambiar el nombre, la sesión SIGUE (no se expulsa) y los documentos
    # (que van por identificador interno) no se tocan
    reg_ren = lds_auth.usuario_por_nombre("Nombre Unico")
    identidad_antes = reg_ren["id"]
    c_ren = cliente("Nombre Unico", "ClaveRen12")
    r = c_ren.post("/analyze", json={"texto": "documento de la cuenta"})
    comprobar("7.6 · la sesión sigue funcionando tras el cambio de nombre",
              r.status_code == 200, str(r.status_code))
    c_ren.post("/api/auth/nombre", json={"nombre": "Nombre Renombrado"})
    r = c_ren.get("/api/auth/session").get_json()
    comprobar("7.6b · la sesión mantiene la cuenta tras otro renombrado",
              r.get("usuario") == "Nombre Renombrado", str(r)[:80])
    comprobar("7.6c · el identificador interno no cambia (documentos intactos)",
              lds_auth.usuario_por_nombre("Nombre Renombrado")["id"]
              == identidad_antes)

    # ══════════════════════════════════════════════════════════════════════
    # 7.7 · CONCURRENCIA (v3.20.24): lo que de verdad protege la unicidad
    # ══════════════════════════════════════════════════════════════════════
    # 7.3 comprueba que la MISMA cuenta no reciba falsos errores. Aquí se
    # comprueba lo contrario y complementario: cuentas DISTINTAS peleándose por
    # el mismo nombre. Tiene que ganar exactamente una, la otra tiene que
    # recibir 400 con el mensaje exacto, y no pueden quedar dos cuentas con ese
    # nombre ni perderse la cuenta perdedora.

    # ── A) dos cuentas distintas, el mismo nombre, a la vez ──
    lds_auth.crear_usuario("cuenta_a", "ClaveA1234", "free")
    lds_auth.crear_usuario("cuenta_b", "ClaveB1234", "free")
    res_ab = []

    def pelear(usuario, pw):
        cc = cliente(usuario, pw)
        r = cc.post("/api/auth/nombre", json={"nombre": "Nombre Disputado"})
        res_ab.append((usuario, r.status_code, (r.get_json() or {}).get("error")))

    hilos = [threading.Thread(target=pelear, args=("cuenta_a", "ClaveA1234")),
             threading.Thread(target=pelear, args=("cuenta_b", "ClaveB1234"))]
    for h in hilos:
        h.start()
    for h in hilos:
        h.join()
    codigos = sorted(c for _u, c, _e in res_ab)
    usuarios_con_ese_nombre = [u["usuario"] for u in
                               lds_auth._leer_json("usuarios.json",
                                                   {})["usuarios"]
                               if u.get("usuario") == "Nombre Disputado"]
    comprobar("7.7a · dos cuentas a la vez por el mismo nombre: gana una sola",
              codigos == [200, 400], str(res_ab))
    msg_perdedor = [e for e in res_ab if e[1] == 400]
    comprobar("7.7b · el perdedor recibe el mensaje exacto",
              len(msg_perdedor) == 1
              and msg_perdedor[0][2] == "Nombre de usuario ya en uso, "
              "prueba otro", str(res_ab))
    comprobar("7.7c · y no quedan dos cuentas con ese nombre",
              usuarios_con_ese_nombre == ["Nombre Disputado"],
              str(usuarios_con_ese_nombre))
    perdedora = [u for u in ("cuenta_a", "cuenta_b")
                 if lds_auth.usuario_por_nombre(u) is not None]
    comprobar("7.7d · la cuenta perdedora NO se pierde ni se renombra",
              len(perdedora) == 1 and perdedora[0] != "Nombre Disputado",
              str(perdedora))

    # ── B) la cuenta ganadora conserva su identificador y sigue operando ──
    ganadora = lds_auth.usuario_por_nombre("Nombre Disputado")
    quien_gano = [u for u, c, _e in res_ab if c == 200]
    clave_ganadora = {"cuenta_a": "ClaveA1234",
                      "cuenta_b": "ClaveB1234"}.get(
                          quien_gano[0] if quien_gano else "", "")
    comprobar("7.7e · el ganador conserva su id (documentos intactos)",
              ganadora is not None and ganadora.get("id") is not None)
    if clave_ganadora:
        c_gan = cliente("Nombre Disputado", clave_ganadora)
        r = c_gan.post("/analyze", json={"texto": "texto de la ganadora"})
        comprobar("7.7f · la cuenta ganadora sigue operando tras la carrera",
                  r.status_code == 200, str(r.status_code))
    else:
        comprobar("7.7f · la cuenta ganadora sigue operando tras la carrera",
                  False, "no se pudo determinar el ganador")

    # ── C) ráfaga más larga: cinco peticiones de la misma cuenta ──
    lds_auth.crear_usuario("rafaga", "ClaveR1234", "free")
    res_raf = []

    def rafaga():
        cc = cliente("rafaga", "ClaveR1234")
        r = cc.post("/api/auth/nombre", json={"nombre": "Nombre Rafaga"})
        res_raf.append(r.status_code)

    hilos = [threading.Thread(target=rafaga) for _ in range(5)]
    for h in hilos:
        h.start()
    for h in hilos:
        h.join()
    comprobar("7.7g · ráfaga de 5 peticiones de la misma cuenta: todas 200",
              res_raf.count(200) == 5, str(res_raf))
    comprobar("7.7h · y el nombre sigue estando una sola vez",
              len([u for u in lds_auth._leer_json("usuarios.json",
                                                  {})["usuarios"]
                   if u.get("usuario") == "Nombre Rafaga"]) == 1)

    # ── D) una sesión abierta antes del cambio sigue siendo válida ──
    lds_auth.crear_usuario("sesion_vieja", "ClaveS1234", "free")
    c_vieja = cliente("sesion_vieja", "ClaveS1234")
    c_vieja.post("/api/auth/nombre", json={"nombre": "Nombre Nuevo Sesion"})
    r = c_vieja.get("/api/auth/session")
    comprobar("7.7i · la sesión sobrevive al renombrado (no se expulsa)",
              r.status_code == 200 and (r.get_json() or {}).get("usuario")
              == "Nombre Nuevo Sesion", str(r.get_json())[:80])

    # ── solicitudes de cuenta Pro ──
    c_free = cliente("ana", PW)
    r = c_free.post("/api/auth/pro/solicitar", json={})
    comprobar("7.7 · un usuario Free puede solicitar cuenta Pro",
              r.status_code == 200, str(r.get_json())[:80])
    r = c_free.post("/api/auth/pro/solicitar", json={})
    comprobar("7.7b · no se puede duplicar una solicitud pendiente",
              r.status_code == 400, str(r.get_json())[:80])

    # el usuario NO puede aprobarse a sí mismo
    r = c_free.post("/api/admin/pro/resolver",
                    json={"usuario": "ana", "aprobar": True})
    comprobar("7.8 · un usuario no puede concederse Pro (403)",
              r.status_code == 403, str(r.status_code))

    # el administrador ve la solicitud y la resuelve
    r = C_ADMIN.get("/api/admin/pro/solicitudes")
    sols = (r.get_json() or {}).get("solicitudes", [])
    comprobar("7.9 · el administrador ve las solicitudes",
              r.status_code == 200
              and any(s.get("usuario") == "ana" and s.get("estado") == "pendiente"
                      for s in sols), str(sols)[:100])

    antes = time.time()
    r = C_ADMIN.post("/api/admin/pro/resolver",
                     json={"usuario": "ana", "aprobar": True})
    comprobar("7.10 · el administrador aprueba → ok",
              r.status_code == 200, str(r.get_json())[:80])
    est = lds_auth.pro_estado("ana")
    comprobar("7.10b · la cuenta queda Pro con 365 días de vigencia",
              est["pro"] is True and est["dias"] in (365, 366),
              str(est))
    comprobar("7.10c · la fecha de inicio queda registrada",
              est["desde"] is not None and est["desde"] >= antes - 1, str(est))
    r = C_ANA.post("/api/auth/pro/solicitar", json={})
    comprobar("7.10d · resuelta la anterior, se puede pedir otra vez",
              r.status_code == 200, str(r.get_json())[:80])
    r = C_ANA.post("/api/auth/pro/solicitar", json={})
    comprobar("7.10e · pero no dos PENDIENTES a la vez",
              r.status_code == 400
              and "pendiente" in (r.get_json() or {}).get("error", ""),
              str(r.get_json())[:80])

    # rol: Pro ve como pro; caducado, baja a free (sin tocar los datos)
    c_pro = cliente("ana", PW)
    r = c_pro.get("/api/auth/session").get_json()
    comprobar("7.11 · la sesión refleja el rol Pro",
              r.get("rol") == "pro" and r["pro"]["pro"] is True
              and r["pro"]["dias"] in (365, 366), str(r)[:120])
    r = c_pro.post("/analyze", json={"texto": "analisis de una cuenta pro"})
    comprobar("7.11b · la cuenta Pro sigue analizando",
              r.status_code == 200, str(r.status_code))

    # rechazo de una solicitud
    C_LUIS.post("/api/auth/pro/solicitar", json={})
    r = C_ADMIN.post("/api/admin/pro/resolver",
                     json={"usuario": "luis", "aprobar": False,
                           "motivo": "falta información"})
    comprobar("7.12 · el administrador puede rechazar",
              r.status_code == 200, str(r.get_json())[:80])
    est_luis = lds_auth.pro_estado("luis")
    comprobar("7.12b · el rechazo NO convierte la cuenta en Pro",
              est_luis["pro"] is False, str(est_luis))

    # aviso de 7 días: una sola vez por ciclo
    with lds_auth._lock:
        datos = lds_auth._leer_json("usuarios.json", {"usuarios": []})
        for u in datos["usuarios"]:
            if u.get("usuario") == "ana":
                u["pro_hasta"] = time.time() + 5 * 86400   # quedan 5 días
        lds_auth._guardar_json("usuarios.json", datos)
    comprobar("7.13 · con 5 días restantes toca avisar",
              lds_auth.pro_aviso_pendiente("ana") is True)
    comprobar("7.13b · y no se ha avisado todavía en este ciclo",
              not any(a.get("ciclo") == str(int(
                  lds_auth.pro_estado("ana")["hasta"] // 86400))
                      for a in lds_auth._avisos_pro()["avisos"]))
    lds_auth.pro_aviso_registrar("ana", True)
    comprobar("7.13c · tras registrar el envío ya no vuelve a avisar",
              lds_auth.pro_aviso_pendiente("ana") is False)
    # un ciclo nuevo (renovación) permite avisar de nuevo
    with lds_auth._lock:
        datos = lds_auth._leer_json("usuarios.json", {"usuarios": []})
        for u in datos["usuarios"]:
            if u.get("usuario") == "ana":
                u["pro_hasta"] = time.time() + 200 * 86400
        lds_auth._guardar_json("usuarios.json", datos)
    lds_auth.pro_aviso_registrar("ana", True)
    with lds_auth._lock:
        datos = lds_auth._leer_json("usuarios.json", {"usuarios": []})
        for u in datos["usuarios"]:
            if u.get("usuario") == "ana":
                u["pro_hasta"] = time.time() + 6 * 86400
        lds_auth._guardar_json("usuarios.json", datos)
    comprobar("7.13d · una vigencia nueva permite avisar otra vez",
              lds_auth.pro_aviso_pendiente("ana") is True)

    # Pro caducado: se ve como Free pero los datos no se tocan
    with lds_auth._lock:
        datos = lds_auth._leer_json("usuarios.json", {"usuarios": []})
        for u in datos["usuarios"]:
            if u.get("usuario") == "ana":
                u["pro_hasta"] = time.time() - 10
        lds_auth._guardar_json("usuarios.json", datos)
    c_cad = cliente("ana", PW)
    r = c_cad.get("/api/auth/session").get_json()
    comprobar("7.14 · Pro caducado se ve como Free",
              r.get("rol") == "free" and r["pro"]["pro"] is False, str(r)[:100])
    comprobar("7.14b · y el registro conserva sus datos",
              lds_auth.usuario_por_nombre("ana").get("pro_hasta") is not None)

    # devolver a ana a free para no afectar al resto de las pruebas
    with lds_auth._lock:
        datos = lds_auth._leer_json("usuarios.json", {"usuarios": []})
        for u in datos["usuarios"]:
            if u.get("usuario") == "ana":
                u["rol"] = "free"
                u["pro_hasta"] = None
        lds_auth._guardar_json("usuarios.json", datos)
    lds_auth.pro_aviso_registrar("ana", False)


def pruebas_ms_sesion_estable():
    """Microsoft: la sesión creada en el callback DEBE mantenerse."""
    seccion("8. Microsoft: sesión estable tras el callback")

    config_microsoft(activo=True)
    _FALSO["microsoft"] = {}
    _FALSO["microsoft"]["respuesta"] = firmar_rsa(_microsoft_claims())

    # el callback con una identidad nueva crea la cuenta y la sesión
    r = _callback("microsoft")
    destino = urllib.parse.unquote(r.headers.get("Location", ""))
    cookies = " ".join(r.headers.getlist("Set-Cookie"))
    comprobar("8.1 · el callback abre sesión (no vuelve al login)",
              destino.endswith("#auth=vale") and "lds_sesion=" in cookies,
              destino[:70])

    # la sesión emitida sirve para las peticiones siguientes.
    # OJO: el callback borra las cookies de estado OAuth antes de poner la de
    # sesión, así que hay VARIAS cabeceras Set-Cookie: se lee una a una (unir
    # la lista y partir por «;» deja la cookie de sesión a mitad de un trozo).
    token = None
    for cab in r.headers.getlist("Set-Cookie"):
        nombre_valor = cab.split(";")[0].strip()
        if nombre_valor.startswith("lds_sesion="):
            token = nombre_valor.split("=", 1)[1]
    comprobar("8.2 · la cookie de sesión viaja en la respuesta",
              bool(token))
    c_ms = app_mod.app.test_client()
    if token:
        c_ms.set_cookie("lds_sesion", token, domain="localhost")
    r = c_ms.get("/api/auth/session")
    d = r.get_json() or {}
    comprobar("8.3 · la sesión es válida tras el callback",
              r.status_code == 200 and d.get("autenticado") is True
              and d.get("usuario") not in (None, "Invitado"),
              str(d)[:120])
    r = c_ms.post("/analyze", json={"texto": "analisis tras entrar con Microsoft"})
    comprobar("8.4 · la cuenta puede trabajar (no la expulsan)",
              r.status_code == 200, str(r.status_code))
    r = c_ms.get("/api/documentos")
    comprobar("8.5 · la navegación por secciones sigue autenticada",
              r.status_code in (200, 404), str(r.status_code))

    # segundo acceso con la MISMA identidad: misma cuenta, sin duplicados
    antes = len(lds_auth._leer_json("usuarios.json", {})["usuarios"])
    _FALSO["microsoft"]["respuesta"] = firmar_rsa(_microsoft_claims())
    r2 = _callback("microsoft")
    despues = len(lds_auth._leer_json("usuarios.json", {})["usuarios"])
    reg2 = lds_auth.usuario_por_sub("microsoft", "sub-microsoft-1")
    comprobar("8.6 · segundo acceso con Microsoft → misma cuenta, sin duplicar",
              antes == despues and bool(reg2), f"{antes}→{despues}")

    # el nombre de la cuenta sale del perfil de Microsoft
    _FALSO["microsoft"]["respuesta"] = firmar_rsa(
        _microsoft_claims(sub="sub-ms-nombre", name="Persona Microsoft",
                          email="persona.ms2@example.com"))
    _callback("microsoft")
    reg_n = lds_auth.usuario_por_sub("microsoft", "sub-ms-nombre")
    comprobar("8.7 · la cuenta de Microsoft toma el nombre del perfil",
              bool(reg_n) and reg_n["usuario"].startswith("Persona Microsoft"),
              str(reg_n and reg_n.get("usuario")))

    # sin credenciales: error honesto (nunca sesión falsa)
    config_microsoft(activo=False)
    r = _callback("microsoft")
    motivo = urllib.parse.unquote(
        urllib.parse.parse_qs(urllib.parse.urlparse(r.headers.get(
            "Location", "")).fragment).get("motivo", [""])[0])
    comprobar("8.8 · sin credenciales → error claro, sin sesión",
              "no está configurado" in motivo
              and "lds_sesion=" not in " ".join(r.headers.getlist("Set-Cookie")),
              motivo[:60])
    config_microsoft(activo=True)

    # «Mi cuenta» ve Microsoft entre los métodos
    r = c_ms.get("/api/auth/metodos")
    d = r.get_json() or {}
    comprobar("8.9 · «Mi cuenta» informa del método Microsoft",
              "microsoft" in (d.get("metodos") or {}), str(d)[:120])

    # desvincular Microsoft dejaría la cuenta sin método: se impide
    reg_ms = lds_auth.usuario_por_sub("microsoft", "sub-microsoft-1")
    ok, motivo = lds_auth.desvincular_externo(reg_ms, "microsoft")
    comprobar("8.10 · no se puede desvincular el ÚNICO método de acceso",
              ok is False and "único" in (motivo or ""), motivo)

    # con contraseña definida ya sí se puede
    c_ms.post("/api/auth/cambiar-contrasena",
              json={"actual": "", "nueva": "ClaveMs123456!"})
    ok, motivo = lds_auth.desvincular_externo(reg_ms, "microsoft")
    comprobar("8.11 · con contraseña definida, desvincular Microsoft funciona",
              ok is True, motivo or "")


def main():
    try:
        pruebas_recuperacion()
        pruebas_google()
        pruebas_vinculacion()
        pruebas_microsoft()
        pruebas_apple()
        pruebas_admin_credenciales()
        pruebas_identidad_y_pro()
        pruebas_ms_sesion_estable()
        pruebas_admin_extras()
    finally:
        seccion("Resultado")
        print(f"  Pasadas: {len(OK)}   Fallidas: {len(FALLOS)}")
        for nombre, detalle in FALLOS:
            print(f"    ✗ {nombre} — {detalle}")
        SERVIDOR.shutdown()
        SERVIDOR.server_close()
        shutil.rmtree(DIR_TMP, ignore_errors=True)
    return 1 if FALLOS else 0


if __name__ == "__main__":
    sys.exit(main())
