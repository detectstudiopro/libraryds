#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Análisis pictográfico de imagen (v3.20.4).

Cubre el defecto reportado: «Análisis de imagen» terminaba en OCR y, con una
fotografía sin texto, respondía «no se reconoció texto» — que no es un análisis.

Comprueba:

  1. La clave de NVIDIA se busca primero donde SÍ existe en el servidor
     (variable de entorno o fichero privado `secrets/lds_nvidia_key`), y solo
     después en el Llavero del Mac. Antes solo miraba el Llavero: en Linux la
     visión quedaba muda sin ningún error.
  2. `analizar_visual()` devuelve texto y motor cuando el motor responde.
  3. Sin motor, devuelve `(None, motivo)` y **no inventa** un análisis.
  4. La imagen que se envía respeta el límite de peso del endpoint.
  5. La ruta `/imagen/analizar` devuelve `analisis_visual`, su motor y un aviso
     honesto cuando no hay análisis; y conserva OCR y metadatos.
  6. Los textos nuevos existen en español, catalán e inglés.
  7. El frontal pide `analisis_visual` y lo pinta como respuesta principal.
"""
import io
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

OK, FALLO = [], []


def ok(nombre, cond, detalle=""):
    (OK if cond else FALLO).append(nombre)
    print("  %s %s%s" % ("✔" if cond else "✗", nombre,
                         (" — " + detalle) if detalle else ""))


def seccion(t):
    print("\n" + "─" * 74 + "\n  " + t + "\n" + "─" * 74)


import aislar_datos                                       # noqa: E402
aislar_datos.aislar("lds_vis_")

import auth as lds_auth                                  # noqa: E402
import clave_nvidia                                      # noqa: E402
import i18n as lds_i18n                                  # noqa: E402
import ocr_orquestador as O                              # noqa: E402
import app as A                                          # noqa: E402

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# ──────────────────────────────────────────────────────────────────────────────
seccion("1. Clave de NVIDIA: portable primero, Llavero como reserva")
# ──────────────────────────────────────────────────────────────────────────────
_original_clave = clave_nvidia.clave_nvidia
_original_run = None


def _reset():
    O._nvidia_cache["clave"] = None


_reset()
clave_nvidia.clave_nvidia = lambda: "a" * 70
ok("con clave portable, la visión está disponible", O.nvidia_disponible())

_reset()
clave_nvidia.clave_nvidia = lambda: None
import subprocess                                          # noqa: E402


class _SinLlavero:
    stdout = ""


_run_original = subprocess.run
subprocess.run = lambda *a, **k: _SinLlavero()
ok("sin clave portable y sin Llavero, NO hay visión", not O.nvidia_disponible(),
   "así se comportaba en el servidor antes de la corrección")

_reset()
subprocess.run = lambda *a, **k: type("R", (), {"stdout": "b" * 70})()
ok("el Llavero sigue sirviendo de reserva en el Mac", O.nvidia_disponible())
subprocess.run = _run_original
clave_nvidia.clave_nvidia = _original_clave
_reset()

# ──────────────────────────────────────────────────────────────────────────────
seccion("2. analizar_visual: texto y motor con el motor en pie")
# ──────────────────────────────────────────────────────────────────────────────
from PIL import Image                                      # noqa: E402

imagen = Image.new("RGB", (400, 300), (120, 90, 60))
_original_llamar = O._nvidia_llamar
_original_motor = O._motor_vision
O._motor_vision = lambda: "nvidia"
O._nvidia_llamar = lambda b64, pista="", lado_max=0, prompt=None, timeout=0: (
    "Se ve un bote en el mar, con el cielo al fondo.", 3.2)
texto, motor = O.analizar_visual(imagen, "análisis pictográfico")
ok("devuelve el análisis", bool(texto), (texto or "")[:50])
ok("declara QUÉ motor lo hizo", "NVIDIA" in (motor or ""), motor)

# ──────────────────────────────────────────────────────────────────────────────
seccion("3. Sin respuesta del motor: motivo, nunca análisis inventado")
# ──────────────────────────────────────────────────────────────────────────────
O._nvidia_llamar = lambda b64, pista="", lado_max=0, prompt=None, timeout=0: (
    None, "HTTP 403")
texto, motivo = O.analizar_visual(imagen, "")
ok("no devuelve texto", texto is None)
ok("devuelve el motivo real", "403" in str(motivo) or "no devolvió" in str(motivo),
   str(motivo))

O._nvidia_llamar = _original_llamar
O._motor_vision = _original_motor

# ──────────────────────────────────────────────────────────────────────────────
seccion("4. La copia que se envía respeta el límite del endpoint")
# ──────────────────────────────────────────────────────────────────────────────
grande = Image.new("RGB", (4000, 3000), (200, 30, 30))
b64, peso = O._b64_para_vision(grande)
ok("imagen grande: el payload cabe en el límite", peso <= O.NVIDIA_PESO_MAX,
   "%d bytes (límite %d)" % (peso, O.NVIDIA_PESO_MAX))
ok("y se ha reducido de tamaño", max(Image.open(io.BytesIO(
    __import__("base64").b64decode(b64))).size) <= O.NVIDIA_LADO_MAX)

# ──────────────────────────────────────────────────────────────────────────────
seccion("5. Ruta /imagen/analizar: respuesta completa y honesta")
# ──────────────────────────────────────────────────────────────────────────────
lds_auth.crear_usuario("vis1", "PruebaVis#2026", "free")
c = A.app.test_client()
c.post("/api/auth/login", json={"usuario": "vis1", "contrasena": "PruebaVis#2026"})


def _png():
    buf = io.BytesIO()
    Image.new("RGB", (248, 148), (83, 68, 48)).save(buf, format="PNG")
    buf.seek(0)
    return buf


def _subir(instruccion="analisis pictografico"):
    return c.post("/imagen/analizar",
                  data={"file": (_png(), "bote.png"),
                        "instruccion": instruccion},
                  content_type="multipart/form-data")


O._motor_vision = lambda: "nvidia"
O._nvidia_llamar = lambda b64, pista="", lado_max=0, prompt=None, timeout=0: (
    "Un bote solitario en el mar, horizonte alto y luz de tarde.", 2.1)
r = _subir()
d = (r.get_json() or {}).get("data") or {}
ok("responde 200", r.status_code == 200, str(r.status_code))
ok("trae el análisis pictográfico", bool(d.get("analisis_visual")),
   (d.get("analisis_visual") or "")[:60])
ok("nombra el motor del análisis", bool(d.get("motor_analisis")),
   d.get("motor_analisis"))
ok("sin aviso cuando el análisis funciona", not d.get("aviso_vision"))
ok("conserva los metadatos locales", bool(d.get("metadatos")),
   str(d.get("metadatos"))[:60])
ok("conserva el motor de OCR", "tesseract" in (d.get("motor_ocr") or ""))

O._nvidia_llamar = lambda b64, pista="", lado_max=0, prompt=None, timeout=0: (
    None, "HTTP 403")
r = _subir()
d = (r.get_json() or {}).get("data") or {}
ok("sin motor: no hay análisis", not d.get("analisis_visual"))
ok("sin motor: el aviso lleva el motivo REAL del fallo",
   "HTTP 403" in (d.get("aviso_vision") or ""),
   (d.get("aviso_vision") or "")[:70])
ok("sin motor: la respuesta no se queda vacía", bool(d.get("respuesta")),
   (d.get("respuesta") or "")[:60])

O._nvidia_llamar = _original_llamar
O._motor_vision = _original_motor

# ──────────────────────────────────────────────────────────────────────────────
seccion("6. Textos en los tres idiomas del servidor")
# ──────────────────────────────────────────────────────────────────────────────
for clave in ("img_analisis_pictorico", "img_sin_motor", "img_respuesta_ocr",
              "img_aviso_vision"):
    textos = []
    for idioma in ("es", "ca", "en"):
        lds_i18n.fijar(idioma)
        textos.append(lds_i18n.t(clave))
    ok("la clave %s existe en es/ca/en" % clave,
       all(textos) and len(set(textos)) == 3,
       str([t[:28] for t in textos]))
lds_i18n.fijar("es")
aviso = lds_i18n.t("img_aviso_vision", motivo="HTTP 403")
ok("el aviso sustituye el motivo", "HTTP 403" in aviso, aviso[:70])

# ──────────────────────────────────────────────────────────────────────────────
seccion("7. Frontal: pinta el análisis como respuesta principal")
# ──────────────────────────────────────────────────────────────────────────────
js = open(os.path.join(REPO, "frontend", "script.js"), encoding="utf-8").read()
ok("el frontal lee analisis_visual", "x.analisis_visual" in js)
ok("lo pinta antes que el OCR",
   js.index("x.analisis_visual") < js.index("Texto reconocido (tesseract)"))
ok("muestra el aviso cuando no hay análisis", "x.aviso_vision" in js)
ok("la cabecera distingue pictórico de local",
   ("consultas_cab_analisis" in js and "consultas_cab_local" in js)
   or ("ANÁLISIS PICTOGRÁFICO" in js and "ANÁLISIS LOCAL" in js))
# La distinción se traduce: las dos claves del FRONTAL existen en los tres
# idiomas y no son la misma cadena (comportamiento real, no literales obsoletos
# escritos a mano en el JS).
import json                                                       # noqa: E402
_frontals = {}
for _idioma in ("es", "ca", "en"):
    with open(os.path.join(REPO, "frontend", "idiomas",
                           _idioma + ".json"), encoding="utf-8") as f:
        _frontals[_idioma] = json.load(f)
_titulos = {i: _frontals[i].get("consultas_cab_analisis") for i in _frontals}
_locales = {i: _frontals[i].get("consultas_cab_local") for i in _frontals}
ok("las dos cabeceras existen traducidas en es/ca/en",
   all(_titulos.values()) and all(_locales.values())
   and len(set(_titulos.values())) == 3 and len(set(_locales.values())) == 3
   and _titulos["es"] != _locales["es"],
   "es=%r ca=%r en=%r" % (_titulos["es"][:24], _titulos["ca"][:24],
                          _titulos["en"][:24]))

# ──────────────────────────────────────────────────────────────────────────────
print("\n" + "═" * 74)
print("  Análisis pictográfico: %d correctas, %d fallos" % (len(OK), len(FALLO)))
if FALLO:
    for f in FALLO:
        print("    ✗", f)
print("═" * 74)
sys.exit(1 if FALLO else 0)