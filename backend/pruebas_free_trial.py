#!/usr/bin/env python3
"""Batería de la prueba gratuita Free (v2.5.13) — LibraryDS.

Comprueba el mecanismo adaptado de SkateDS sobre la arquitectura propia de
LibraryDS: registro independiente (free_prueba.json), código por correo
HASHEADO y de un solo uso, caducidad de 7 días controlada por el servidor,
prueba anónima atada al dispositivo, límites antiabuso y cierre real de las
funciones al caducar (conservando los datos y la clave Pro como salida).

No envía correo real: SMTP está desactivado, así que se comprueba que el
código NUNCA viaja en la respuesta HTTP.

Uso:   /Library/Frameworks/Python.framework/Versions/3.14/bin/python3 \
           backend/pruebas_free_trial.py
"""

import json
import os
import shutil
import sys
import tempfile
import time

DIR_TMP = tempfile.mkdtemp(prefix="lds_free_")
os.environ["LDS_DATOS"] = DIR_TMP
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import app as app_mod            # noqa: E402
import auth as lds_auth          # noqa: E402

PASADAS = 0
FALLIDAS = []


def ok(nombre, condicion, detalle=""):
    global PASADAS
    if condicion:
        PASADAS += 1
        print(f"  ✓ {nombre}")
    else:
        FALLIDAS.append(nombre)
        print(f"  ✗ {nombre} — {detalle}")


def cliente():
    app_mod.app.config["TESTING"] = True
    return app_mod.app.test_client()


def seccion(t):
    print(f"\n═ {t} " + "═" * max(0, 58 - len(t)))


# ──────────────────────────────────────────────────────────────────
seccion("1. Acceso Free anónimo: prueba de 7 días atada al dispositivo")

c = cliente()
r = c.post("/api/auth/invitado", json={"dispositivo": "disp-1"})
j = r.get_json()
ok("1.1 · el acceso Free abre sesión", r.status_code == 200 and j.get("ok"))
ok("1.2 · rol free (nunca admin/pro)", j.get("rol") == "free")
ok("1.3 · la prueba arranca activa con 7 días",
   j["prueba"]["estado"] == "activa" and j["prueba"]["dias"] == 7
   and j["prueba"]["restante_s"] > 6.9 * 86400)

r = c.post("/consultar", json={"consulta": "hola"})
ok("1.4 · con prueba activa las funciones responden", r.status_code == 200)

r = c.get("/api/auth/session").get_json()
ok("1.5 · la sesión informa del estado de la prueba",
   r["prueba"]["estado"] == "activa" and not r.get("prueba_caducada"))

# el mismo dispositivo recupera la MISMA prueba (no una nueva al recargar)
d = lds_auth._leer_json("free_prueba.json", {"usuarios": {}})
u = d["usuarios"].get("disp-1")
ok("1.6 · la prueba queda registrada por dispositivo",
   u is not None and u.get("verificada"))
ok("1.7 · otro dispositivo abre su propia prueba",
   c.post("/api/auth/invitado", json={"dispositivo": "disp-2"}).status_code == 200)

r = c.post("/api/auth/invitado", json={})
ok("1.8 · sin identificador de dispositivo se mantiene el comportamiento "
   "anterior (compatibilidad)", r.status_code == 200 and r.get_json().get("ok"))

# ──────────────────────────────────────────────────────────────────
seccion("2. La prueba caduca y las funciones se cierran (datos intactos)")

antes = c.post("/api/auth/invitado", json={"dispositivo": "disp-caduca"}).get_json()
d = lds_auth._leer_json("sesiones.json", {})
for t, s in d.items():
    if s.get("invitado_id") == antes["identidad"]:
        s["prueba_caduca"] = time.time() - 60
lds_auth._guardar_json("sesiones.json", d)

r = c.post("/consultar", json={"consulta": "hola"})
j = r.get_json()
ok("2.1 · una función queda cerrada al caducar", r.status_code == 403)
ok("2.2 · el cierre se identifica como prueba caducada",
   j.get("prueba_caducada") is True)

r = c.get("/api/auth/session").get_json()
ok("2.3 · la sesión NO se destruye (puede avisar y activar Pro)",
   r.get("autenticado") and r.get("prueba_caducada"))
ok("2.4 · el estado público dice expirada", r["prueba"]["estado"] == "expirada")

for ruta in ("/api/auth/free/estado", "/api/auth/logout", "/api/auth/session"):
    metodo = "post" if ruta.endswith("logout") else "get"
    rr = getattr(c, metodo)(ruta)
    ok(f"2.5 · {ruta} sigue permitida", rr.status_code == 200)

d = lds_auth._leer_json("free_prueba.json", {"usuarios": {}})
ok("2.6 · los datos de la prueba se conservan al caducar",
   "disp-caduca" in d["usuarios"])

# ──────────────────────────────────────────────────────────────────
sección = "3. Prueba por correo: código hasheado, de un solo uso"
seccion(sección)

r = lds_auth.free_solicitar("uno@correo.es", "10.0.0.1", "disp-correo")
codigo = r.get("codigo")
ok("3.1 · se prepara un código de 6 cifras", bool(codigo) and len(codigo) == 6)

# El código se compara por hash: en el registro solo hay PBKDF2, nunca el valor
# en claro (comprobado sobre el fichero real que se acaba de escribir).
import glob
registro = ""
for fichero in glob.glob(os.path.join(DIR_TMP, "free_prueba.json")):
    with open(fichero, "r", encoding="utf-8") as fh:
        registro = fh.read()
ok("3.2 · el registro no guarda el código en claro",
   codigo not in registro and len(registro) > 50)

r = lds_auth.free_verificar("uno@correo.es", codigo, "10.0.0.1", "disp-correo")
ok("3.3 · con el código correcto la prueba se abre",
   r.get("ok") and r.get("estado") == "activa" and r.get("access_token"))

r = lds_auth.free_verificar("uno@correo.es", codigo, "10.0.0.1", "disp-correo")
ok("3.4 · el código NO se puede reutilizar",
   not r.get("ok") and "no válido" in r.get("error", ""))

r = lds_auth.free_verificar("uno@correo.es", "000000", "10.0.0.1", "disp-correo")
ok("3.5 · un código incorrecto se rechaza con el mismo mensaje",
   not r.get("ok") and r.get("error") ==
   lds_auth.free_verificar("noexiste@correo.es", "123456", "10.0.0.1",
                           "disp-x").get("error"))

c2 = cliente()
# IP propia para estas pruebas: el límite antiabuso (5 pruebas por red) ya está
# cubierto en el punto 4, y aquí se quiere comprobar la respuesta HTTP.
IP_HTTP = {"REMOTE_ADDR": "10.9.9.9"}
r = c2.post("/api/auth/free/solicitar", json={"email": "dos@correo.es",
                                              "dispositivo": "disp-http"},
            environ_base=IP_HTTP)
j = r.get_json()
ok("3.6 · la respuesta HTTP NUNCA contiene el código", "codigo" not in j)
ok("3.7 · avisa de que el correo está desactivado",
   j.get("pendiente_correo") is True, f"pendiente_correo={j.get('pendiente_correo')!r}")

r = c2.post("/api/auth/free/verificar", json={"email": "dos@correo.es",
                                              "codigo": "123456",
                                              "dispositivo": "disp-http"},
            environ_base=IP_HTTP)
ok("3.8 · no se puede entrar con un código inventado",
   r.status_code == 400 and not r.get_json().get("ok"))

reg = lds_auth.free_consumir_acceso(
    lds_auth.free_verificar("tres@correo.es",
                            lds_auth.free_solicitar("tres@correo.es", "10.0.0.1",
                                                    "disp-tres")["codigo"],
                            "10.0.0.1", "disp-tres")["access_token"])
c2.set_cookie("lds_sesion", lds_auth.nueva_sesion_prueba(reg))
r = c2.post("/consultar", json={"consulta": "hola"})
ok("3.9 · la sesión de prueba por correo abre las funciones",
   r.status_code == 200)

# ──────────────────────────────────────────────────────────────────
seccion("4. Límites antiabuso y validaciones")

ok("4.1 · correo sin formato se rechaza",
   not lds_auth.free_solicitar("correo-mal", "10.0.0.2", "disp-mal").get("ok"))
ok("4.2 · dispositivo no reconocido se rechaza",
   not lds_auth.free_solicitar("cuatro@correo.es", "10.0.0.2",
                               "disp no valido!!").get("ok"))
for _ in range(6):
    lds_auth.free_solicitar("cinco@correo.es", "10.0.0.2", "disp-limite")
r = lds_auth.free_solicitar("cinco@correo.es", "10.0.0.2", "disp-limite")
ok("4.3 · limita los envíos por hora", not r.get("ok"))
ok("4.4 · una segunda prueba desde el mismo dispositivo se rechaza",
   not lds_auth.free_solicitar("otra@correo.es", "10.0.0.3",
                               "disp-correo").get("ok"))

# ──────────────────────────────────────────────────────────────────
seccion("5. Cuentas free de siempre y roles con y sin prueba")

lds_auth.crear_usuario("freecta", "FreeCta1!", "free")
c3 = cliente()
r = c3.post("/api/auth/login", json={"usuario": "freecta",
                                     "contrasena": "FreeCta1!"}).get_json()
ok("5.1 · una cuenta free recibe prueba desde su creación",
   r["prueba"]["estado"] == "activa")
ok("5.2 · la sesión guarda la fecha de caduca",
   lds_auth.sesion_de_token(list(lds_auth._leer_json("sesiones.json", {}))[-1])
   .get("prueba_caduca") is not None)

lds_auth.crear_usuario("adm", "AdmPass1!", "admin")
c4 = cliente()
r = c4.post("/api/auth/login", json={"usuario": "adm",
                                     "contrasena": "AdmPass1!"}).get_json()
ok("5.3 · admin y pro no llevan prueba",
   r["prueba"]["estado"] == "cuenta" and r["rol"] == "admin")
r = c4.post("/consultar", json={"consulta": "hola"})
ok("5.4 · admin nunca se bloquea por prueba", r.status_code == 200)

# los datos de un usuario bloqueado NO se borran
lds_auth.revocar_sesiones("freecta")
r = cliente().post("/api/auth/login", json={"usuario": "freecta",
                                            "contrasena": "FreeCta1!"})
ok("5.5 · el fichero de usuarios se conserva íntegro",
   os.path.exists(os.path.join(DIR_TMP, "usuarios.json")))

# ──────────────────────────────────────────────────────────────────
seccion("6. Aislamiento de la prueba (sin datos entre sesiones)")

a = cliente()
a.post("/api/auth/invitado", json={"dispositivo": "iso-A"})
b = cliente()
b.post("/api/auth/invitado", json={"dispositivo": "iso-B"})
ra = a.get("/api/auth/session").get_json()
rb = b.get("/api/auth/session").get_json()
ok("6.1 · cada sesión anónima tiene su propia identidad",
   ra["identidad"] != rb["identidad"])
d = lds_auth._leer_json("free_prueba.json", {"usuarios": {}})
ok("6.2 · cada dispositivo tiene su propio registro",
   "iso-A" in d["usuarios"] and "iso-B" in d["usuarios"]
   and d["usuarios"]["iso-A"]["id"] != d["usuarios"]["iso-B"]["id"])

# ──────────────────────────────────────────────────────────────────
print("\n" + "═" * 62)
print(f"  Pasadas: {PASADAS}   Fallidas: {len(FALLIDAS)}")
for f in FALLIDAS:
    print(f"    ✗ {f}")
shutil.rmtree(DIR_TMP, ignore_errors=True)
sys.exit(1 if FALLIDAS else 0)
