import io
import os
import shutil
import subprocess

BASE = "/tmp/lds_v3150_ui"
REPO = "/Users/albertruiz/LibraryDS"

if os.path.exists(BASE):
    shutil.rmtree(BASE)
os.makedirs(BASE)
APP = os.path.join(BASE, "app")

subprocess.run(["rsync", "-a", "--exclude=versiones", "--exclude=uploads",
                "--exclude=datos", "--exclude=__pycache__",
                "--exclude=app.py.bak*", "--exclude=*.bak*",
                REPO + "/", APP + "/"], check=True)

DATOS = os.path.join(BASE, "datos")
os.makedirs(DATOS, exist_ok=True)
with io.open(os.path.join(DATOS, "control_ia.json"), "w") as f:
    f.write('{"retardo_s": 0.4, "fallo": null}')
open(os.path.join(DATOS, "llamadas.log"), "w").close()
with io.open(os.path.join(DATOS, "llamadas.total"), "w") as f:
    f.write("0")

ENTRADA = '''# -*- coding: utf-8 -*-
"""Servidor de pruebas de la pestaña Traducción (v3.15.0).

IA/ traducción simuladas y controladas por control_ia.json. Nunca llama a
NVIDIA. Identifica el documento en la lectura y simula expresiones
idiomáticas cuando el texto las contiene.
"""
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


TEXTOS = {
    "en": "The monastery library kept three thousand hand-bound volumes.",
    "es": "El manuscrito guarda silencio en la biblioteca.",
    "ca": "El manuscrit guarda silenci a la biblioteca.",
    "fr": "Le manuscrit garde le silence dans la bibliotheque.",
    "de": "Das Manuskript bewahrt Stille in der Bibliothek.",
    "ar": "تحفظ المخطوطة صمتها في المكتبة.",
    "zh": "手稿在图书馆里保持着沉默。",
    "la": "Manuscriptum silentium in bibliotheca servat.",
    "el": "Το χειρόγραφο διατηρεί σιωπή στη βιβλιοθήκη.",
    "grc": "Τὸ χειρόγραφον σιωπὴν ἐν τῇ βιβλιοθήκῃ φυλάσσει.",
}
EXPRESIONES = {
    "Choca los cinco": {
        "expresion_original": "¡Choca los cinco!",
        "significado_literal": "Golpear el numero cinco",
        "significado_real": "Gesto de chocar las palmas en senal de alegria",
        "traduccion_elegida": "High five!",
        "porque_no_literal": "Formula de saludo asociada a un gesto",
        "significado_equivalente": "Invitacion a chocar las palmas",
        "registro": "coloquial",
        "alternativas": ["Give me five!", "Gimme five!"],
        "justificacion": "La mas usada en ingles coloquial",
        "confianza": "seguro"},
    "toca el dos": {
        "expresion_original": "toca el dos",
        "significado_literal": "Tocar el numero dos",
        "significado_real": "Marcharse de un lugar con rapidez",
        "traduccion_elegida": "hit the road",
        "porque_no_literal": "Expresion idiomatica sin relacion con el numero",
        "significado_equivalente": "Ponerse en camino",
        "registro": "coloquial",
        "alternativas": ["take off", "head out"],
        "justificacion": "Conserva el registro informal y el sentido de marcha",
        "confianza": "seguro"},
    "fet figa": {
        "expresion_original": "fer figa",
        "significado_literal": "Hacer un higo",
        "significado_real": "Fallar de repente, dejar tirado",
        "traduccion_elegida": "dejar tirado",
        "porque_no_literal": "La locucion no designa la fruta sino un fallo",
        "significado_equivalente": "Averiarse y abandonar a alguien",
        "registro": "coloquial",
        "alternativas": ["quedarse parado"],
        "justificacion": "Equivalente natural y usual",
        "confianza": "seguro"},
}


def ia_simulada(texto, timeout=300):
    c = _cfg()
    _anotar(texto)
    if c.get("retardo_s"):
        time.sleep(float(c["retardo_s"]))
    if c.get("fallo"):
        return None, c["fallo"]
    return {"valoracion_general": "lectura de prueba", "registro": "neutro",
            "fortalezas": ["f"], "riesgos": ["r"]}, None


def _traducir_sim(texto, origen, destino, instrucciones="", glosario="",
                  timeout=300):
    c = _cfg()
    _anotar(texto)
    if c.get("retardo_s"):
        time.sleep(float(c["retardo_s"]))
    if c.get("fallo"):
        return None, c["fallo"]
    expresiones = []
    for clave, exp in EXPRESIONES.items():
        if clave.lower() in texto.lower():
            e = dict(exp)
            e["idioma_origen"] = origen
            e["idioma_destino"] = destino
            expresiones.append(e)
    trad = TEXTOS.get(destino, "[%s] " % destino) + " " + texto[:60]
    if instrucciones.strip():
        trad += " [instrucciones aplicadas]"
    return {"traduccion": trad, "expresiones": expresiones, "notas": [],
            "trozos": 1}, None


import literario_analisis as _L
import editorial_analisis as _E
import traductor as _T
_L.ia_literaria = ia_simulada
_E.ia_editorial = ia_simulada
_T.traducir_llm = _traducir_sim
_T.llm_disponible = lambda: True
try:
    import motor_argos as _MA
    _T.motor_argos = _MA
except Exception:
    pass
import app as _A
_A.app.run(host="127.0.0.1", port=int(os.environ["PORT"]),
           debug=False, use_reloader=False, threaded=True)
'''
with io.open(os.path.join(APP, "backend", "entrada_prueba.py"), "w") as f:
    f.write(ENTRADA)

with io.open(os.path.join(APP, "frontend", "index.html"),
             encoding="utf-8") as f:
    html = f.read()
inyeccion = ('<script>window.LDS_IA_CONFIG = {esperaInicial: 1500, '
             'espera: 4000, intentos: 60};</script>\n')
html = html.replace("<script src=", inyeccion + "<script src=", 1)
with io.open(os.path.join(APP, "frontend", "index.html"), "w") as f:
    f.write(html)

ent = dict(os.environ)
ent["LDS_DATOS"] = DATOS
r = subprocess.run(["/usr/local/bin/python3", "crear_admin.py",
                    "uiv3150", "UiV3150!x", "admin"],
                   cwd=os.path.join(APP, "backend"), env=ent,
                   capture_output=True, text=True)
print("  usuario:", r.stdout.strip().split("\n")[0] or r.stderr[-200:])
print("  arbol:", APP)
print("  datos:", DATOS)
