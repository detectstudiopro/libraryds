#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Prepara el árbol aislado de pruebas de interfaz de v3.14.1 (LOCAL).

Copia el repositorio a /tmp/lds_v3141_ui/app, inyecta un proveedor de IA
SIMULADO (nunca llama a NVIDIA) controlado por `<datos>/control_ia.json`
(`retardo_s` y `fallo`), crea un usuario de prueba con datos aislados y deja el
servidor listo para arrancar en el puerto 5401.

Uso:
    /usr/local/bin/python3 backend/preparar_ui_v3141.py
    cd /tmp/lds_v3141_ui/app/backend
    LDS_DATOS=/tmp/lds_v3141_ui/datos PORT=5401 LDS_IA_EDITORIAL=1 \
      LDS_IA_LITERARIA=1 LDS_NVIDIA_CLAVE=nvapi-ficticia-ui \
      /usr/local/bin/python3 entrada_prueba.py

Durante la prueba, el comportamiento del proveedor se cambia sin reiniciar:
    /usr/local/bin/python3 -c "import io,json; \
      io.open('/tmp/lds_v3141_ui/datos/control_ia.json','w') \
      .write(json.dumps({'retardo_s': 35.0, 'fallo': None}))"

Con `retardo_s` alto y el horizonte de sondeo reducido en el index.html del árbol
(`window.LDS_IA_CONFIG = {esperaInicial: 800, espera: 2000, intentos: 8}`) se
reproducen en ~35 s los escenarios de «trabajo más largo que el ciclo de sondeo».

Nunca transfiere nada a producción ni toca /datos real.
"""
import io
import os
import shutil
import subprocess

BASE = "/tmp/lds_v3141_ui"
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

if os.path.exists(BASE):
    shutil.rmtree(BASE)
os.makedirs(BASE)
APP = os.path.join(BASE, "app")

# 1. árbol con el código actual (== lo que se va a empaquetar)
subprocess.run(["rsync", "-a", "--exclude=versiones", "--exclude=uploads",
                "--exclude=datos", "--exclude=__pycache__",
                REPO + "/", APP + "/"], check=True)

# 2. proveedor SIMULADO y configurable (nunca llama a NVIDIA)
DATOS = os.path.join(BASE, "datos")
os.makedirs(DATOS, exist_ok=True)
with io.open(os.path.join(DATOS, "control_ia.json"), "w") as f:
    f.write('{"retardo_s": 0.3, "fallo": null}')
open(os.path.join(DATOS, "llamadas.log"), "w").close()
with io.open(os.path.join(DATOS, "llamadas.total"), "w") as f:
    f.write("0")

ENTRADA = '''# -*- coding: utf-8 -*-
"""Servidor de pruebas: IA simulada controlada por control_ia.json."""
import io
import json
import os
import time

DATOS = os.environ["LDS_DATOS"]
CTRL = os.path.join(DATOS, "control_ia.json")
LOG = os.path.join(DATOS, "llamadas.log")
CONTADOR = os.path.join(DATOS, "llamadas.total")


def _cfg():
    try:
        with io.open(CTRL, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def _anotar(texto):
    with io.open(LOG, "a", encoding="utf-8") as f:
        f.write("%f %s\\n" % (time.time(), texto[:12]))
    try:
        with io.open(CONTADOR) as f:
            n = int(f.read() or "0")
    except Exception:
        n = 0
    with io.open(CONTADOR, "w") as f:
        f.write(str(n + 1))


def ia_simulada(texto, timeout=300):
    """Proveedor simulado: identifica el documento en la lectura para poder
    comprobar de qué documento es cada resultado."""
    c = _cfg()
    _anotar(texto)
    if c.get("retardo_s"):
        time.sleep(float(c["retardo_s"]))
    if c.get("fallo"):
        return None, c["fallo"]
    return {"valoracion_general": ("[%s] " % texto[:24].strip())
            + "El manuscrito construye una atmosfera contenida.",
            "registro": "culto",
            "voz_narrativa": "tercera persona focalizada",
            "personajes_principales": ["Ada", "Marcos"],
            "fortalezas": ["Imagen sensorial precisa."],
            "riesgos": ["Fragmento breve: no permite calibrar arcos."],
            "repeticiones_deliberadas": ["el silencio"]}, None


import literario_analisis as _L
import editorial_analisis as _E
_L.ia_literaria = ia_simulada
_E.ia_editorial = ia_simulada
import app as _A
_A.app.run(host="127.0.0.1", port=int(os.environ["PORT"]),
           debug=False, use_reloader=False, threaded=True)
'''
with io.open(os.path.join(APP, "backend", "entrada_prueba.py"), "w") as f:
    f.write(ENTRADA)

# 3. inyección de la configuración de sondeo (solo en el árbol de pruebas)
with io.open(os.path.join(APP, "frontend", "index.html"),
             encoding="utf-8") as f:
    html = f.read()
inyeccion = ('<script>window.LDS_IA_CONFIG = {esperaInicial: 1500, '
             'espera: 4000, intentos: 60};</script>\n')
assert "<script src=" in html
html = html.replace("<script src=", inyeccion + "<script src=", 1)
with io.open(os.path.join(APP, "frontend", "index.html"), "w") as f:
    f.write(html)

# 4. usuario de prueba (datos aislados)
ent = dict(os.environ)
ent["LDS_DATOS"] = DATOS
r = subprocess.run(["/usr/local/bin/python3", "crear_admin.py",
                    "uiv3141", "UiV3141!x", "admin"],
                   cwd=os.path.join(APP, "backend"), env=ent,
                   capture_output=True, text=True)
print("  usuario:", r.stdout.strip().split("\n")[0] or r.stderr[-200:])
print("  arbol:", APP)
print("  datos:", DATOS)
