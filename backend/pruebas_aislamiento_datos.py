# -*- coding: utf-8 -*-
"""Regresión del aislamiento del DIRECTORIO DE DATOS en las pruebas.

Incidencia real (v3.20.0, 16/11/2026): las baterías usaban

    os.environ.setdefault("LDS_DATOS", tempfile.mkdtemp(...))

`setdefault` solo sustituye cuando la variable NO existe. Con `LDS_DATOS=""`
(cadena vacía) la respetaba, la variable se quedaba en `""` y
`auth._d()` caía en `os.environ.get("LDS_DATOS") or backend/` → **las
pruebas leían y escribían los DATOS REALES** (`backend/usuarios.json`,
`backend/config_ia.json`). Sin error ni aviso.

Estas comprobaciones fijan la regla: `LDS_DATOS` vacía o ausente significa
«sin directorio configurado», y en una prueba eso tiene que ser un temporal.

Uso: python3 backend/pruebas_aislamiento_datos.py
"""
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import aislar_datos                                              # noqa: E402
import auth as lds_auth                                          # noqa: E402

OK, FALLO = [], []
BACKEND = os.path.dirname(os.path.abspath(__file__))
REAL_USUARIOS = os.path.join(BACKEND, "usuarios.json")
REAL_CONFIG = os.path.join(BACKEND, "config_ia.json")


def ok(nombre, cond, detalle=""):
    (OK if cond else FALLO).append(nombre)
    print("  %s %s%s" % ("✔" if cond else "✗", nombre,
                         (" — " + detalle) if detalle else ""))


def seccion(t):
    print("\n" + "─" * 74 + "\n  " + t + "\n" + "─" * 74)


# ── 1. El helper respeta la decisión explícita y corrige la vacía ──────────
seccion("1. aislar_datos: vacía o ausente → temporal; valor → se respeta")

tmp_vacia = aislar_datos.aislar("lds_iso_vacia_")
ok("LDS_DATOS vacía produce un directorio temporal nuevo",
   bool(tmp_vacia) and os.path.isdir(tmp_vacia) and tmp_vacia != BACKEND,
   tmp_vacia)
ok("el temporal NO es el directorio de datos reales (backend/)",
   os.path.realpath(tmp_vacia) != os.path.realpath(BACKEND))

os.environ["LDS_DATOS"] = ""
ok("con cadena vacía vuelve a aislar (no cae en backend/)",
   aislar_datos.aislar("lds_iso_vacia2_") != BACKEND)

os.environ.pop("LDS_DATOS", None)
ok("con la variable ausente también aísla",
   aislar_datos.aislar("lds_iso_ausente_") != BACKEND)

os.environ["LDS_DATOS"] = "/tmp/datos-explicitos-lds"
ok("un valor explícito no vacío se respeta",
   aislar_datos.aislar("lds_no_debe_usarse_") == "/tmp/datos-explicitos-lds")
os.environ.pop("LDS_DATOS", None)


# ── 2. La resolución de rutas real nunca depende de una cadena vacía ───────
seccion("2. auth._d(): '' y ausente deben resolver igual que un temporal")

os.environ["LDS_DATOS"] = ""
ruta_vacia = lds_auth._d("usuarios.json")
os.environ.pop("LDS_DATOS", None)
ruta_ausente = lds_auth._d("usuarios.json")
ok("'' y ausente resuelven a la misma ruta",
   ruta_vacia == ruta_ausente, ruta_vacia)
ok("ninguna de las dos depende del directorio de trabajo (cwd)",
   os.path.isabs(ruta_vacia) and os.path.isabs(ruta_ausente))


# ── 3. Ninguna batería conserva el patrón frágil ──────────────────────────
seccion("3. Ninguna batería usa setdefault(LDS_DATOS, ...)")

import ast                                                     # noqa: E402
import glob                                                    # noqa: E402
fragiles = []
for ruta in sorted(glob.glob(os.path.join(BACKEND, "pruebas_*.py"))):
    with open(ruta, encoding="utf-8") as f:
        fuente = f.read()
    try:
        arbol = ast.parse(fuente)
    except SyntaxError:
        fragiles.append("%s (no parseable)" % os.path.basename(ruta))
        continue
    # Solo cuenta una LLAMADA real a os.environ.setdefault('LDS_DATOS', …)
    for nodo in ast.walk(arbol):
        if not isinstance(nodo, ast.Call):
            continue
        if getattr(nodo.func, "attr", None) != "setdefault":
            continue
        if len(nodo.args) < 1:
            continue
        a0, a1 = nodo.args[0], nodo.args[1]
        es_environ = (isinstance(a0, ast.Attribute)
                      and a0.attr == "LDS_DATOS")
        if es_environ:
            fragiles.append("%s:%d (os.environ.setdefault)"
                            % (os.path.basename(ruta), nodo.lineno))
        if isinstance(a1, ast.Constant) and isinstance(a1.value, str):
            if "LDS_DATOS" in a1.value and "setdefault" in a1.value:
                fragiles.append("%s:%d (dentro de cadena de codigo)"
                                % (os.path.basename(ruta), nodo.lineno))
ok("no queda ninguna batería con setdefault(LDS_DATOS, …)",
   not fragiles, ", ".join(fragiles) or "ninguna")


# ── 4. Una batería real, lanzada con LDS_DATOS VACÍA, no toca datos reales ─
seccion("4. Prueba de humo: batería real con LDS_DATOS vacía")

antes = {}
for ruta in (REAL_USUARIOS, REAL_CONFIG):
    try:
        antes[ruta] = (os.path.getsize(ruta), os.path.getmtime(ruta))
    except OSError:
        antes[ruta] = None

p = subprocess.run([sys.executable, os.path.join(BACKEND, "pruebas_hojas.py")],
                   capture_output=True, text=True, cwd=os.path.dirname(BACKEND),
                   env=dict(os.environ, LDS_DATOS=""))
ok("pruebas_hojas.py en verde con LDS_DATOS=''", p.returncode == 0,
   (p.stdout or "").strip().splitlines()[-1][:80]
   if (p.stdout or "").strip() else "sin salida")

intactos = True
for ruta, estado in antes.items():
    try:
        ahora = (os.path.getsize(ruta), os.path.getmtime(ruta))
    except OSError:
        ahora = None
    if estado != ahora:
        intactos = False
ok("los ficheros de datos reales no se modificaron",
   intactos, "" if intactos else "cambió algún fichero real")


# ── resultado ─────────────────────────────────────────────────────────────
print("\n" + "═" * 74)
print("  Aislamiento de datos: %d correctas, %d fallos" % (len(OK), len(FALLO)))
print("═" * 74)
sys.exit(1 if FALLO else 0)