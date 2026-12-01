#!/usr/bin/env python3
"""Integración de Groq en LibraryDS (v3.18.1).

Comprueba lo recuperado de la integración de DetectStudio
(`/Users/albertruiz/DetectStudio/core/motor_ia.py`, solo lectura):

  1. User-Agent de navegador (sin él, Cloudflare responde 403).
  2. `reasoning_effort`/`reasoning_format` desactivados para no gastar tokens
     en razonamiento oculto, **con reintento sin esos campos** si el modelo
     devuelve HTTP 400.
  3. Sin clave configurada → ninguna petición (honestidad, coste 0).
  4. Error del proveedor → `None` y degradación (nunca se inventa respuesta).
  5. La auditoría de Escritor registra motor y duración, nunca contenido.
  6. El traductor usa el modelo del catálogo, no uno fijo.

**Coste 0 €**: ninguna prueba llama al proveedor real; `urlopen` se simula.
"""
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

OK, FALLO = [], []
import aislar_datos                                   # noqa: E402
aislar_datos.aislar("lds_groq_")

import auth as lds_auth                                         # noqa: E402
import app as A                                                 # noqa: E402
import urllib.request                                          # noqa: E402
import urllib.error                                            # noqa: E402


def ok(nombre, cond, detalle=""):
    (OK if cond else FALLO).append(nombre)
    print("  %s %s%s" % ("✔" if cond else "✗", nombre,
                         (" — " + detalle) if detalle else ""))


def seccion(t):
    print("\n" + "─" * 74 + "\n  " + t + "\n" + "─" * 74)


class _Resp:
    def __init__(self, datos):
        self._d = json.dumps(datos).encode()

    def read(self):
        return self._d

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def _respuesta(texto="respuesta de prueba"):
    return {"choices": [{"message": {"content": texto}}]}


original_urlopen = urllib.request.urlopen
peticiones = []          # (url, cabeceras, cuerpo)


def urlopen_simulado(req, timeout=None, context=None, **k):
    peticiones.append((req.full_url, dict(req.headers), req.data))
    return _Resp(_respuesta())


def urlopen_400(req, timeout=None, context=None, **k):
    """Primera petición: HTTP 400 (el modelo no acepta los campos)."""
    peticiones.append((req.full_url, dict(req.headers), req.data))
    if not any('reasoning_effort' not in json.loads(p[2]) for p in peticiones):
        raise urllib.error.HTTPError(req.full_url, 400, "Bad Request", {},
                                     None)
    raise urllib.error.HTTPError(req.full_url, 400, "Bad Request", {}, None)


clave_antes = lds_auth.groq_clave()

# ──────────────────────────────────────────────────────────────────────────────
seccion("1. Sin clave → ninguna petición (coste 0, honestidad)")
# ──────────────────────────────────────────────────────────────────────────────
lds_auth.fijar_groq_clave("")
peticiones.clear()
urllib.request.urlopen = urlopen_simulado
try:
    r = A.groq_chat([{"role": "user", "content": "hola"}])
finally:
    urllib.request.urlopen = original_urlopen
ok("sin clave: devuelve None", r is None)
ok("sin clave: no se hace ninguna petición", peticiones == [])

# ──────────────────────────────────────────────────────────────────────────────
seccion("2. Con clave: cabecera de navegador y razonamiento desactivado")
# ──────────────────────────────────────────────────────────────────────────────
lds_auth.fijar_groq_clave("clave-ficticia-de-prueba")
peticiones.clear()
urllib.request.urlopen = urlopen_simulado
try:
    r = A.groq_chat([{"role": "user", "content": "hola"}])
finally:
    urllib.request.urlopen = original_urlopen
ok("respuesta obtenida", r == "respuesta de prueba", str(r)[:40])
url, cab, cuerpo = peticiones[0]
ok("endpoint correcto de Groq",
   url == "https://api.groq.com/openai/v1/chat/completions", url)
_ua = next((v for k, v in cab.items() if k.lower() == "user-agent"), "")
ok("User-Agent de navegador (evita el 403 de Cloudflare)",
   "Mozilla/5.0" in _ua, _ua[:40])
_auth = next((v for k, v in cab.items() if k.lower() == "authorization"), "")
ok("autorización Bearer presente", _auth.startswith("Bearer "))
datos = json.loads(cuerpo)
ok("razonamiento desactivado (no gasta tokens en pensar)",
   datos.get("reasoning_effort") == "none"
   and datos.get("reasoning_format") == "hidden")
ok("modelo por defecto", datos.get("model") == "llama-3.1-8b-instruct",
   str(datos.get("model")))

# ──────────────────────────────────────────────────────────────────────────────
seccion("3. Modelo que rechaza los campos → reintento sin ellos")
# ──────────────────────────────────────────────────────────────────────────────
peticiones.clear()
intentos = {"n": 0}


def urlopen_400_y_ok(req, timeout=None, context=None, **k):
    peticiones.append((req.full_url, dict(req.headers), req.data))
    cuerpo = json.loads(req.data)
    if "reasoning_effort" in cuerpo:
        intentos["n"] += 1
        raise urllib.error.HTTPError(req.full_url, 400, "Bad Request", {}, None)
    return _Resp(_respuesta("respuesta sin razonamiento"))


urllib.request.urlopen = urlopen_400_y_ok
try:
    r = A.groq_chat([{"role": "user", "content": "hola"}])
finally:
    urllib.request.urlopen = original_urlopen
ok("HTTP 400 en la primera petición", intentos["n"] == 1)
ok("reintenta sin los campos y obtiene respuesta",
   r == "respuesta sin razonamiento", str(r)[:40])
cuerpo2 = json.loads(peticiones[-1][2])
ok("el reintento no lleva los campos prohibidos",
   "reasoning_effort" not in cuerpo2)

# ──────────────────────────────────────────────────────────────────────────────
seccion("4. Error del proveedor → degradación honesta")
# ──────────────────────────────────────────────────────────────────────────────
peticiones.clear()


def urlopen_500(req, timeout=None, context=None, **k):
    peticiones.append((req.full_url, dict(req.headers), req.data))
    raise urllib.error.HTTPError(req.full_url, 500, "Server Error", {}, None)


urllib.request.urlopen = urlopen_500
try:
    r = A.groq_chat([{"role": "user", "content": "hola"}])
finally:
    urllib.request.urlopen = original_urlopen
ok("HTTP 500 → None (no inventa respuesta)", r is None)

# ──────────────────────────────────────────────────────────────────────────────
seccion("5. Auditoría de Escritor: motor y duración, sin contenido")
# ──────────────────────────────────────────────────────────────────────────────
lds_auth.crear_usuario("qa_groq", "PruebaGroq#2026", "free")
c = A.app.test_client()
c.post("/api/auth/login",
       json={"usuario": "qa_groq", "contrasena": "PruebaGroq#2026"})
libro = c.post("/api/escritor/libros",
               json={"titulo": "Libro groq"}).get_json()["libro"]["id"]
COLA = [SLOP := ("En resumen, la obra es una profunda reflexión sobre la "
                 "condición humana, aunque el autor se apoya en un torbellino "
                 "de emociones para explicar el clímax.")]


def falso(mensajes, modelo="x"):
    return COLA.pop(0) if COLA else "respuesta"


original_chat, original_disp = A.groq_chat, A.groq_disponible
A.groq_disponible = lambda: True
A.groq_chat = falso
try:
    r = c.post("/api/escritor/ia/consulta",
               json={"libro": libro, "entrada": "¿Quién es Marta?"})
    d = r.get_json() or {}
    ok("ruta IA responde 200", r.status_code == 200)
    ok("motor declarado groq", d.get("motor") == "groq", str(d.get("motor")))
    ok("la capa de calidad revisa la respuesta",
       (d.get("calidad") or {}).get("revisado") is True)
    evs = lds_auth._leer_json("escritor_auditoria.json", {}).get("eventos", [])
    ultimo = evs[-1] if evs else {}
    detalle = str(ultimo.get("detalle", ""))
    ok("la auditoría registra el motor", "motor=groq" in detalle, detalle[:60])
    ok("la auditoría registra la duración", "s" in detalle and "." in detalle,
       detalle[:60])
    ok("la auditoría NO guarda la respuesta ni la clave",
       "torbellino" not in detalle and "clave" not in detalle.lower())
finally:
    A.groq_chat, A.groq_disponible = original_chat, original_disp

# ──────────────────────────────────────────────────────────────────────────────
seccion("6. Traducción: modelo del catálogo, no fijo")
# ──────────────────────────────────────────────────────────────────────────────
import modelos_ia                                              # noqa: E402
import traductor as T                                          # noqa: E402
ok("el traductor pide el modelo al catálogo",
   T._modelo_texto() == modelos_ia.modelo_texto(),
   T._modelo_texto())
modelos_ia.fijar("deepseek-ai/deepseek-v4.1-flash", "texto")
ok("cambia con el catálogo", T._modelo_texto() == "deepseek-ai/deepseek-v4.1-flash")
modelos_ia.fijar("stepfun-ai/step-5-preview", "texto")
ok("vuelve al valor por defecto",
   T._modelo_texto() == "stepfun-ai/step-5-preview")

lds_auth.fijar_groq_clave(clave_antes)

# ──────────────────────────────────────────────────────────────────────────────
print("\n" + "═" * 74)
print("  Groq: %d correctas, %d fallos" % (len(OK), len(FALLO)))
if FALLO:
    for f in FALLO:
        print("    ✗", f)
print("═" * 74)
sys.exit(1 if FALLO else 0)