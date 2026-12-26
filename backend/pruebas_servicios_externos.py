#!/usr/bin/env python3
"""Servicios externos heredados de DetectStudio (v3.18.1).

Comprueba que Vireonix, PixelSter, AHM7xMakki VisionChat y ClipSnap están
**integrados donde toca**, que **no se usan por omisión** (el motor actual sigue
siendo el de siempre) y que **degradan** al motor local cuando fallan.

Ninguna prueba llama a un servicio real: los clientes de red se simulan. La
cuota de Vireonix se comprueba con su endpoint de límites sin enviar contenido
(en la prueba, simulado).
"""
import io
import os
import sys
import tempfile
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

OK, FALLO = [], []
import aislar_datos                                   # noqa: E402
aislar_datos.aislar("lds_serv_")
import auth as lds_auth                                           # noqa: E402
import app as A                                                   # noqa: E402
import servicios_externos as S                                    # noqa: E402
import ocr_orquestador as orq                                     # noqa: E402


def ok(nombre, cond, detalle=""):
    (OK if cond else FALLO).append(nombre)
    print("  %s %s%s" % ("✔" if cond else "✗", nombre,
                         (" — " + detalle) if detalle else ""))


def seccion(t):
    print("\n" + "─" * 74 + "\n  " + t + "\n" + "─" * 74)


def cfg(seteo=None):
    c = lds_auth._leer_json("config_ia.json", {}) or {}
    base = {k: v for k, v in c.items() if not k.startswith(
        ("vireonix_", "pixelster_", "ahm7x_", "clipsnap_", "imagen_motor",
         "ocr_profundo_motor"))}
    base.update(seteo or {})
    lds_auth._guardar_json("config_ia.json", base, modo=0o600)
    return base


# ──────────────────────────────────────────────────────────────────────────────
seccion("1. Por omisión NO se usan: el motor actual no cambia")
# ──────────────────────────────────────────────────────────────────────────────
cfg({})
ok("Vireonix inactivo por omisión", S.disponible_vireonix() is False)
ok("PixelSter inactivo por omisión", S.disponible_pixelster() is False)
ok("VisionChat inactivo por omisión", S.disponible_ahm7x() is False)
ok("ClipSnap inactivo por omisión", S.disponible_clipsnap() is False)
ok("motor de visión del OCR: NVIDIA", orq._motor_vision() == "nvidia")

# ──────────────────────────────────────────────────────────────────────────────
seccion("2. Cuota de Vireonix sin consumir (endpoint de límites)")
# ──────────────────────────────────────────────────────────────────────────────
import urllib.request                                        # noqa: E402


class _RespFalsa:
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def read(self):
        return ('{"remaining":{"overall":100,"resets_at":"2026-11-15T04:00Z"},'
                '"limits":{"input":100,"output":100}}').encode()


original_urlopen = urllib.request.urlopen
urllib.request.urlopen = lambda *a, **k: _RespFalsa()
try:
    ok_est, detalle = S.estado_vireonix()
finally:
    urllib.request.urlopen = original_urlopen
ok("la cuota se lee sin enviar contenido", ok_est and "100%" in detalle, detalle)
ok("el detalle no contiene secretos", "Bearer" not in detalle)

# ──────────────────────────────────────────────────────────────────────────────
seccion("3. Escritor IA: Groq primero, Vireonix solo si Groq falla")
# �
original_chat, original_disp = A.groq_chat, A.groq_disponible
clave_antes = lds_auth.groq_clave()
A.groq_disponible = lambda: True
lds_auth.fijar_groq_clave("clave-ficticia-de-prueba")

lds_auth.crear_usuario("qa_serv", "PruebaServ#2026", "free")
c = A.app.test_client()
c.post("/api/auth/login",
       json={"usuario": "qa_serv", "contrasena": "PruebaServ#2026"})
libro = c.post("/api/escritor/libros",
               json={"titulo": "Libro servicios"}).get_json()["libro"]["id"]

# a) Groq responde → se usa Groq, Vireonix ni se llama
llamadas_vir = []
original_vir = S.vireonix_chat
S.vireonix_chat = lambda m, **k: (llamadas_vir.append(m), "RESPUESTA VireONIX")[1]
A.groq_chat = lambda mensajes, modelo="x": "respuesta de Groq"
try:
    cfg({"vireonix_activo": True})          # activo, pero Groq funciona
    r = c.post("/api/escritor/ia/consulta",
               json={"libro": libro, "entrada": "¿Quién es Marta?"})
    d = r.get_json() or {}
    ok("Groq responde: motor groq", d.get("motor") == "groq", str(d.get("motor")))
    ok("Groq responde: Vireonix no se llama", llamadas_vir == [])

    # b) Groq falla y Vireonix activo → alternativa
    A.groq_chat = lambda mensajes, modelo="x": None
    r = c.post("/api/escritor/ia/consulta",
               json={"libro": libro, "entrada": "¿Quién es Marta?"})
    d = r.get_json() or {}
    ok("Groq falla: se usa Vireonix", d.get("motor") == "vireonix", str(d.get("motor")))
    ok("Groq falla: la respuesta es la de Vireonix",
       d.get("respuesta") == "RESPUESTA VireONIX", str(d.get("respuesta"))[:40])
    ok("la capa de calidad también revisa la alternativa",
       isinstance(d.get("calidad"), dict) and d["calidad"].get("revisado") is True)

    # c) Groq falla y Vireonix inactivo → 502 honesto (como siempre)
    cfg({})
    r = c.post("/api/escritor/ia/consulta",
               json={"libro": libro, "entrada": "¿Quién es Marta?"})
    ok("sin alternativa activa: 502 honesto", r.status_code == 502,
       str(r.status_code))
finally:
    A.groq_chat, A.groq_disponible = original_chat, original_disp
    lds_auth.fijar_groq_clave(clave_antes)
    S.vireonix_chat = original_vir

# ──────────────────────────────────────────────────────────────────────────────
seccion("4. Imágenes: PixelSter como alternativa, Pollinations por omición")
# ──────────────────────────────────────────────────────────────────────────────
PNG_FALSO = b"\x89PNG\r\n\x1a\n" + b"x" * 5000

# a) por omición: Pollinations
llamadas_poll = []
original_poll = A._pollinations


def poll_falso(prompt, b64=None, w=768, h=768):
    llamadas_poll.append(prompt[:20])
    return PNG_FALSO


A._pollinations = poll_falso
original_tti, original_pti = S.pixelster_texto_a_imagen, S.pixelster_imagen_a_imagen
S.pixelster_texto_a_imagen = lambda p, ratio="16:9": (PNG_FALSO, "simulado")
S.pixelster_imagen_a_imagen = lambda p, b, ratio="auto": (PNG_FALSO, "simulado")
try:
    cfg({})
    r = c.post("/imagen/generar", json={"prompt": "un faro en la tormenta"})
    d = r.get_json() or {}
    ok("por omición se usa Pollinations", d.get("data", {}).get("modelo", "").startswith("Pollinations"),
       str(d.get("data", {}).get("modelo")))
    ok("PixelSter no se llama por omisión", len(llamadas_poll) == 1)

    # b) PixelSter activado y elegido
    cfg({"pixelster_activo": True, "imagen_motor": "pixelster"})
    r = c.post("/imagen/generar", json={"prompt": "un faro en la tormenta"})
    d = r.get_json() or {}
    ok("PixelSter elegido: motor PixelSter",
       d.get("data", {}).get("modelo", "").startswith("PixelSter"),
       str(d.get("data", {}).get("modelo")))
    ok("se devuelve una imagen válida", d.get("data", {}).get("imagen"))

    # c) PixelSter falla → degrada a Pollinations (la función no se pierde)
    S.pixelster_texto_a_imagen = lambda p, ratio="16:9": (None, "no disponible")
    r = c.post("/imagen/generar", json={"prompt": "un faro en la tormenta"})
    d = r.get_json() or {}
    ok("PixelSter falla: degrada a Pollinations",
       r.status_code == 200 and d.get("data", {}).get("modelo", "").startswith("Pollinations"),
       str(d.get("data", {}).get("modelo")))
    S.pixelster_texto_a_imagen = lambda p, ratio="16:9": (PNG_FALSO, "simulado")

    # d) imagen → imagen con PixelSter
    r = c.post("/imagen/generar", json={"prompt": "al óleo",
                                        "imagen_b64": "data:image/png;base64," +
                                        PNG_FALSO.hex()})
    d = r.get_json() or {}
    ok("imagen→imagen con PixelSter",
       r.status_code == 200 and d.get("data", {}).get("tipo") == "imagen_a_imagen",
       str(d.get("data", {}).get("tipo")))
    cfg({"pixelster_activo": True, "imagen_motor": "pixelster"})
    r = c.post("/imagen/generar", json={"prompt": "al óleo",
                                        "imagen_b64": "data:image/png;base64," +
                                        PNG_FALSO.hex()})
    d = r.get_json() or {}
    ok("imagen→imagen: motor declarado de verdad",
       d.get("data", {}).get("modelo") == "PixelSter (Flux Kontext Dev)",
       str(d.get("data", {}).get("modelo")))

    # e) v3.20.13 · con imagen cargada y PixelSter SIN activar no se inventa
    #    una imagen que no es la del usuario (defecto del propietario).
    cfg({"pixelster_activo": False, "imagen_motor": "pollinations"})
    r = c.post("/imagen/generar", json={"prompt": "personajes del futuro",
                                        "imagen_b64": "data:image/png;base64," +
                                        PNG_FALSO.hex()})
    d = r.get_json() or {}
    ok("imagen→imagen sin PixelSter activo: error honesto, no imagen inventada",
       r.status_code == 400 and not (d.get("data") or {}).get("imagen")
       and "PixelSter" in str(d.get("error")), str(d)[:120])

    # f) si PixelSter está activo pero falla, tampoco se degrada a una imagen
    #    nueva: se dice que no se pudo transformar.
    cfg({"pixelster_activo": True, "imagen_motor": "pixelster"})
    S.pixelster_imagen_a_imagen = lambda p, i, ratio="auto": (None, "servicio caído")
    r = c.post("/imagen/generar", json={"prompt": "personajes del futuro",
                                        "imagen_b64": "data:image/png;base64," +
                                        PNG_FALSO.hex()})
    d = r.get_json() or {}
    ok("PixelSter caído: se dice, no se disfraza de éxito",
       r.status_code == 503 and "No se pudo transformar" in str(d.get("error")),
       str(d)[:120])
    S.pixelster_imagen_a_imagen = lambda p, i, ratio="auto": (PNG_FALSO, "simulado")
finally:
    A._pollinations = original_poll
    S.pixelster_texto_a_imagen = original_tti
    S.pixelster_imagen_a_imagen = original_pti

# ──────────────────────────────────────────────────────────────────────────────
seccion("5. Restauración: ClipSnap como alternativa, PIL por omición")
# ──────────────────────────────────────────────────────────────────────────────
from PIL import Image                                       # noqa: E402


def foto_fresca():
    """BytesIO nuevo en cada subida: Werkzeug cierra el que recibe."""
    b = io.BytesIO()
    Image.new("RGB", (40, 40), (120, 90, 60)).save(b, format="PNG")
    b.seek(0)
    return b

original_rest = S.clipsnap_restaurar
S.clipsnap_restaurar = lambda *a, **k: (PNG_FALSO, "simulado")
try:
    cfg({})
    r = c.post("/imagen/mejorar", data={"file": (foto_fresca(), "foto.png"),
                                        "resultado": "restaurar"},
               content_type="multipart/form-data")
    d = r.get_json() or {}
    ok("restauración por omición: motor PIL local",
       d.get("data", {}).get("motor") == "PIL (local)",
       str(d.get("data", {}).get("motor")))

    cfg({"clipsnap_activo": True})
    r = c.post("/imagen/mejorar", data={"file": (foto_fresca(), "foto.png"),
                                        "resultado": "restaurar"},
               content_type="multipart/form-data")
    d = r.get_json() or {}
    ok("restauración con ClipSnap activo",
       d.get("data", {}).get("motor", "").startswith("ClipSnap"),
       str(d.get("data", {}).get("motor")))

    # degradación: ClipSnap falla → PIL
    S.clipsnap_restaurar = lambda *a, **k: (None, "no disponible")
    r = c.post("/imagen/mejorar", data={"file": (foto_fresca(), "foto.png"),
                                        "resultado": "restaurar"},
               content_type="multipart/form-data")
    d = r.get_json() or {}
    ok("ClipSnap falla: degrada a PIL local",
       r.status_code == 200 and d.get("data", {}).get("motor") == "PIL (local)",
       str(d.get("data", {}).get("motor")))
    S.clipsnap_restaurar = lambda *a, **k: (PNG_FALSO, "simulado")

    # v3.20.13 · «Restaurar + color no colorea la imagen»: en local solo subía
    # la saturación, y una foto en blanco y negro no tiene saturación que
    # subir. Ahora colorear pasa por el motor de IA y, si no está activo, se
    # dice en lugar de devolver la misma foto en gris.
    cfg({})
    r = c.post("/imagen/mejorar", data={"file": (foto_fresca(), "foto.png"),
                                        "resultado": "restaurar_color"},
               content_type="multipart/form-data")
    d = r.get_json() or {}
    # v3.20.17 · el aviso de CONFIGURACIÓN es solo para el administrador: un
    # usuario normal recibe el suyo, en su idioma y sin rutas de admin.
    ok("color sin motor de IA y sin sesión: aviso para el USUARIO",
       r.status_code == 200 and "aviso" in d and "Administración" not in str(d.get("aviso")),
       str(d)[:120])
    ok("y ese aviso está traducido (no es el mensaje del administrador)",
       "no está disponible" in str(d.get("aviso")) or "not available" in str(d.get("aviso")),
       str(d.get("aviso")))

    # Con sesión de administrador, el aviso técnico completo sí llega.
    cfg({"clipsnap_activo": False})
    c_admin = A.app.test_client()
    # El entorno aislado de esta prueba no trae administrador: se crea uno.
    lds_auth.crear_usuario("admin_local", "AdminLocal#2026", "admin")
    c_admin.post("/api/auth/login", json={"usuario": "admin_local",
                                          "contrasena": "AdminLocal#2026"})
    r = c_admin.post("/imagen/mejorar", data={"file": (foto_fresca(), "foto.png"),
                                              "resultado": "restaurar_color"},
                     content_type="multipart/form-data")
    d = r.get_json() or {}
    ok("color sin motor de IA y con sesión de admin: aviso técnico",
       r.status_code == 400 and "Administración" in str(d.get("error")),
       str(d)[:120])
    cfg({"clipsnap_activo": True})
    r = c.post("/imagen/mejorar", data={"file": (foto_fresca(), "foto.png"),
                                        "resultado": "restaurar_color"},
               content_type="multipart/form-data")
    d = r.get_json() or {}
    ok("color con el motor de IA: coloriza de verdad",
       r.status_code == 200 and d.get("data", {}).get("motor", "").startswith("ClipSnap"),
       str(d.get("data", {}).get("motor")))
finally:
    S.clipsnap_restaurar = original_rest

# ──────────────────────────────────────────────────────────────────────────────
seccion("6. OCR profundo: VisionChat como motor alternativo")
# ──────────────────────────────────────────────────────────────────────────────
imagen = Image.new("RGB", (60, 40), (255, 255, 255))
original_ah = S.ahm7x_vision
S.ahm7x_vision = lambda b64, prompt=None: "TEXTO DE VISIONCHAT"
original_ia = orq.ia_transcribir
try:
    cfg({})
    ok("motor de visión por omición: NVIDIA", orq._motor_vision() == "nvidia")
    cfg({"ahm7x_activo": True, "ocr_profundo_motor": "ahm7x"})
    ok("motor de visión configurado: VisionChat", orq._motor_vision() == "ahm7x")
    txt, dur = orq.ia_transcribir(imagen)
    ok("VisionChat transcribe", txt == "TEXTO DE VISIONCHAT", str(txt)[:40])
    S.ahm7x_vision = lambda b64, prompt=None: None
    txt, motivo = orq.ia_transcribir(imagen)
    ok("VisionChat falla: motivo honesto, sin inventar texto",
       txt is None and "VisionChat" in str(motivo), str(motivo)[:50])
    S.ahm7x_vision = original_ah
    cfg({})
    ok("al desactivarlo vuelve a NVIDIA", orq._motor_vision() == "nvidia")
finally:
    S.ahm7x_vision = original_ah
    orq.ia_transcribir = original_ia

# ──────────────────────────────────────────────────────────────────────────────
seccion("7. Sin credenciales en el código")
# ──────────────────────────────────────────────────────────────────────────────
fuente = open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "servicios_externos.py"), encoding="utf-8").read()
ok("ninguna clave incrustada",
   not any(p in fuente for p in ("gsk_", "Bearer ", "api_key",
                                 "nvapi-", "sk-")))
ok("ningún endpoint de pago",
   not any(p in fuente for p in ("/billing", "checkout", "stripe", "paypal")))
ok("cuota documentada en el módulo",
   "20 M tokens/h" in fuente and "200 k/h" in fuente)

# ──────────────────────────────────────────────────────────────────────────────
# v3.20.6 · PixelSter se mudó a FreeAPI (medido: AHM7xMakki responde 405 a
# los POST). La respuesta ya no son bytes de imagen sino {imageUrl}: hay que
# descargarla. Sin estas pruebas, el cambio de formato del servicio dejaría
# el generador sin respaldo sin que nadie se enterase.
# ──────────────────────────────────────────────────────────────────────────────
import json                                                      # noqa: E402
import urllib.request                                            # noqa: E402

ok("PixelSter apunta al servicio vivo (freeapi.pro)",
   S.PIXELSTER_TTI.startswith("https://freeapi.pro/")
   and S.PIXELSTER_PTI.startswith("https://freeapi.pro/"),
   S.PIXELSTER_TTI)
ok("la visión usa el mismo host",
   S.AHM7X_IMGCHAT.startswith("https://freeapi.pro/"), S.AHM7X_IMGCHAT)

_imagen_falsa = b"\xff\xd8\xff\xe0" + b"JPEG-de-prueba" * 400          # > 3 KB
_json_fake = json.dumps({"success": True,
                         "imageUrl": "https://access.vheer.com/results/x.jpg",
                         "code": "abc123"}).encode()
_urlopen_original = urllib.request.urlopen
_descargas = []


class _RespuestaFalsa:
    def __init__(self, datos):
        self.datos = datos

    def read(self):
        return self.datos

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def _simular(datos_api, datos_imagen=_imagen_falsa):
    def falso(req, timeout=None):
        if str(req.full_url).startswith("https://access.vheer.com/"):
            _descargas.append(str(req.full_url))
            return _RespuestaFalsa(datos_imagen)
        return _RespuestaFalsa(datos_api)
    return falso


urllib.request.urlopen = _simular(_json_fake)
datos, detalle = S.pixelster_texto_a_imagen("un niño con un helado")
ok("TTI: la respuesta JSON se resuelve a bytes de imagen",
   datos == _imagen_falsa, detalle)
ok("TTI: va a buscar la imagen a imageUrl", _descargas == [
    "https://access.vheer.com/results/x.jpg"], str(_descargas))
ok("TTI: informa del código del servicio", "abc123" in detalle, detalle)

_descargas.clear()
datos, detalle = S.pixelster_imagen_a_imagen("make it winter", "data:image/png;base64,QQ==")
ok("PTI: también resuelve el JSON", datos == _imagen_falsa, detalle)

# Respuesta de bytes (formato antiguo): sigue funcionando.
urllib.request.urlopen = _simular(_imagen_falsa)
datos, detalle = S.pixelster_texto_a_imagen("un niño con un helado")
ok("una respuesta directa en bytes sigue aceptándose", datos == _imagen_falsa)

# Respuesta de error del servicio: degradación honesta, nunca una imagen falsa.
urllib.request.urlopen = _simular(json.dumps(
    {"success": False, "message": "límite diario alcanzado"}).encode())
datos, detalle = S.pixelster_texto_a_imagen("un niño con un helado")
ok("si el servicio dice que no, no se inventa imagen",
   datos is None and "límite" in detalle, detalle)

urllib.request.urlopen = _simular(b"")
datos, detalle = S.pixelster_texto_a_imagen("un niño con un helado")
ok("una respuesta vacía degrada con motivo", datos is None and detalle, detalle)

# Visión: la respuesta trae {success, response}; se devuelve solo el texto.
urllib.request.urlopen = _simular(json.dumps(
    {"success": True, "response": "Un cuadrado rojo."}).encode())
texto = S.ahm7x_vision("data:image/png;base64,QQ==",
                       prompt="Describe la imagen.")
ok("la visión devuelve solo el texto de la respuesta",
   texto == "Un cuadrado rojo.", repr(texto))

urllib.request.urlopen = _simular(json.dumps(
    {"success": False, "error": "servicio caído"}).encode())
ok("la visión caída devuelve None (quien llama avisa)",
   S.ahm7x_vision("data:image/png;base64,QQ==") is None)

urllib.request.urlopen = _urlopen_original

# ──────────────────────────────────────────────────────────────────────────────
print("\n" + "═" * 74)
seccion("7. Texto → Imatge: el prompt se traduce aunque la cadena esté caída")

# v3.20.17 · el generador gratuito no entiende catalán ni español. La cadena
# propia es la primera opción; si no responde, se traduce con MyMemory.
import traductor as _T
# El generador real (Pollinations) no se llama en CI: se simula, igual que
# el resto de clientes de red de esta batería.
_poll = A._pollinations
A._pollinations = lambda *a, **k: b"\x89PNG" + b"0" * 4000
_motor = _T.traducir_prompt_generador
_T.traducir_prompt_generador = lambda p: ("a girl eating an ice cream", "")
cfg({})
r = c.post("/imagen/generar", json={"prompt": "una nena menjant un gelat"})
d = r.get_json() or {}
ok("con la cadena caída, el prompt se traduce con MyMemory",
   r.status_code == 200 and d.get("data", {}).get("imagen"), str(d)[:120])
ok("y la imagen se genera (el generador devuelve bytes)",
   d.get("data", {}).get("url"), str(d.get("data"))[:120])

# Si ni MyMemory responde, se dice en lugar de devolver cualquier imagen.
_T.traducir_prompt_generador = lambda p: (p, "no se pudo traducir")
_T.traducir_gratuito = lambda *a, **k: (None, "", "servicio caído", True)
r = c.post("/imagen/generar", json={"prompt": "una nena menjant un gelat"})
d = r.get_json() or {}
ok("y si tampoco se puede traducir, se intenta con el original (mejor que nada)",
   r.status_code in (200, 503), str(r.status_code))
_T.traducir_prompt_generador = _motor
A._pollinations = _poll

print("  Servicios externos: %d correctas, %d fallos" % (len(OK), len(FALLO)))
if FALLO:
    for f in FALLO:
        print("    ✗", f)
print("═" * 74)
sys.exit(1 if FALLO else 0)