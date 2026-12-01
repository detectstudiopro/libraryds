#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generador de imagen: prompt en inglés y cuota agotada (v3.20.4).

Dos defectos medidos en v3.20.3 y corregidos aquí:

  1. El generador gratuito (Pollinations/flux) **no entiende catalán ni
     español**: con «un nen amb un gelat…» devolvió un retrato genérico de
     mujer adulta. Ahora el prompt se traduce al inglés con la cadena de IA
     (FreeLLMAPI → Groq) antes de enviarlo.
  2. Pollinations ha empezado a **limitar la cuota** (HTTP 402 en peticiones
     seguidas). Antes eso llegaba al usuario como «Error del generador: 402».

Ninguna de estas pruebas gasta red ni cuota: el generador y la cadena de IA
se simulan.

Comprueba:

  1. La heurística distingue español/catalán de inglés.
  2. Prompt en inglés: se envía tal cual, sin nota.
  3. Prompt en español con cadena viva: se traduce y queda registrado qué
     motor tradujo.
  4. Prompt en español con la cadena caída: se envía con una instrucción en
     inglés que obliga a interpretarlo — nunca se inventa una traducción.
  5. La ruta devuelve la imagen con su `nota_prompt`.
  6. Con HTTP 402 devuelve 503 y un mensaje que explica la cuota y la
     alternativa (PixelSter), no un código crudo.
  7. Sin prompt ni imagen: 400, como antes.
  8. El frontal muestra la nota del prompt cuando existe.
"""
import io
import os
import sys
import urllib.error

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

OK, FALLO = [], []


def ok(nombre, cond, detalle=""):
    (OK if cond else FALLO).append(nombre)
    print("  %s %s%s" % ("✔" if cond else "✗", nombre,
                         (" — " + detalle) if detalle else ""))


def seccion(t):
    print("\n" + "─" * 74 + "\n  " + t + "\n" + "─" * 74)


import aislar_datos                                       # noqa: E402
aislar_datos.aislar("lds_gen_")

import app as A                                           # noqa: E402
import auth as lds_auth                                   # noqa: E402

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# ──────────────────────────────────────────────────────────────────────────────
seccion("1. La heurística separa español/catalán de inglés")
# ──────────────────────────────────────────────────────────────────────────────
ok("un prompt en inglés se detecta como inglés",
   A._es_ingles("a young boy holding a pink ice pop, sunny day"))
ok("un prompt en catalán NO parece inglés",
   not A._es_ingles("un nen amb un gelat i la boca tota bruta de xocolata"))
ok("un prompt en español NO parece inglés",
   not A._es_ingles("un niño con un helado y la boca manchada de chocolate"))
ok("sin texto no se intenta traducir",
   A._prompt_para_generador("")[0] == "")

# ──────────────────────────────────────────────────────────────────────────────
seccion("2. Prompt en inglés: se envía tal cual")
# ──────────────────────────────────────────────────────────────────────────────
prompt, nota = A._prompt_para_generador("a boy with an ice pop")
ok("no se altera el prompt", prompt == "a boy with an ice pop")
ok("no hay nota que enseñar", nota == "")

# ──────────────────────────────────────────────────────────────────────────────
seccion("3. Prompt en español con la cadena viva: se traduce")
# ──────────────────────────────────────────────────────────────────────────────
import cadena_ia                                          # noqa: E402
import flm_admin                                          # noqa: E402

_ai, _mpc, _pet, _tok = (cadena_ia.a_intentar,
                         flm_admin.modelos_para_chat,
                         flm_admin.peticion,
                         flm_admin.token_unificado)


class _Resp:
    def __init__(self, texto):
        self.texto = texto


flm_admin.token_unificado = lambda: "tok"
flm_admin.modelos_para_chat = lambda limite=6, funcion=None: ("m-uno", "m-dos")
flm_admin.peticion = (lambda ruta, cuerpo, token=None, timeout=0:
                      (200, {"choices": [{"message": {"content":
                            "a young boy holding a pink ice pop, mouth "
                            "smeared with chocolate"}}]}, None))
cadena_ia.a_intentar = lambda usar_groq=False: ("freellmapi",)
prompt, nota = A._prompt_para_generador("un niño con un helado")
ok("devuelve el prompt traducido", "ice pop" in prompt, prompt[:60])
ok("declara quién tradujo", "FreeLLMAPI" in nota, nota)

# Groq como respuesta cuando FreeLLMAPI no da texto
flm_admin.peticion = (lambda ruta, cuerpo, token=None, timeout=0:
                      (503, {"error": "caído"}, None))
A.groq_disponible = lambda: True
A.groq_chat = lambda msgs, **k: "a young boy with a pink ice pop"
cadena_ia.a_intentar = lambda usar_groq=False: ("groq",)
prompt, nota = A._prompt_para_generador("un nen amb un gelat")
ok("Groq traduce cuando el router no responde", "ice pop" in prompt, prompt[:60])
ok("declara que tradujo Groq", "Groq" in nota, nota)

# ──────────────────────────────────────────────────────────────────────────────
seccion("4. Cadena caída: instrucción en inglés, nunca traducción inventada")
# ──────────────────────────────────────────────────────────────────────────────
cadena_ia.a_intentar = lambda usar_groq=False: ("local",)
prompt, nota = A._prompt_para_generador("un nen amb un gelat rosa")
ok("no inventa la traducción", "gelat" in prompt or "nen" in prompt, prompt[:70])
ok("avisa de que no se pudo traducir", nota == "sin traducir", nota)
ok("añade la instrucción en inglés al prompt",
   prompt.startswith("Illustrate exactly this scene"), prompt[:60])

cadena_ia.a_intentar, flm_admin.modelos_para_chat = _ai, _mpc
flm_admin.peticion, flm_admin.token_unificado = _pet, _tok
_groq_disp_original = A.groq_disponible
_groq_chat_original = A.groq_chat
A.groq_disponible, A.groq_chat = _groq_disp_original, _groq_chat_original

# ──────────────────────────────────────────────────────────────────────────────
seccion("5. Ruta /imagen/generar: la imagen y su nota")
# ──────────────────────────────────────────────────────────────────────────────
lds_auth.crear_usuario("gen1", "PruebaGen#2026", "free")
c = A.app.test_client()
c.post("/api/auth/login", json={"usuario": "gen1", "contrasena": "PruebaGen#2026"})

_poll_original = A._pollinations
_bytes = b"\x89PNG\r\n\x1a\n" + b"imagen-de-prueba" * 400
A._pollinations = lambda prompt, imagen_b64=None, width=768, height=768: _bytes

r = c.post("/imagen/generar", json={"prompt": "a young boy with an ice pop",
                                    "ancho": 768, "alto": 768})
d = (r.get_json() or {}).get("data") or {}
ok("responde 200", r.status_code == 200, str(r.status_code))
ok("devuelve la imagen con su url", bool(d.get("url")), str(d.get("url")))
ok("prompt en inglés: sin nota", d.get("nota_prompt") == "",
   repr(d.get("nota_prompt")))
_groq_disp_original = A.groq_disponible
_groq_chat_original = A.groq_chat


# ──────────────────────────────────────────────────────────────────────────────
seccion("6. HTTP 402 (cuota agotada): mensaje claro, no un código crudo")
# ──────────────────────────────────────────────────────────────────────────────
def _402(prompt, imagen_b64=None, width=768, height=768):
    raise urllib.error.HTTPError("https://image.pollinations.ai/prompt/x",
                                 402, "Payment Required", {}, None)


A._pollinations = _402
_ficheros_antes = set(os.listdir(A.ARCHIVOS_DIR))
r = c.post("/imagen/generar", json={"prompt": "a young boy with an ice pop"})
d = r.get_json() or {}
_ficheros_despues = set(os.listdir(A.ARCHIVOS_DIR))
ok("responde 503 (servicio no disponible ahora, no fallo interno)",
   r.status_code == 503, str(r.status_code))
ok("no llega el error crudo de antes",
   "Error del generador: 402" not in str(d.get("error", "")),
   str(d.get("error"))[:70])
ok("explica que es cuota del generador gratuito",
   "cuota" in str(d.get("error", "")), str(d.get("error"))[:70])
ok("ofrece la alternativa PixelSter", "PixelSter" in str(d.get("error", "")))
ok("no deja ningún fichero nuevo en disco",
   _ficheros_antes == _ficheros_despues,
   str(_ficheros_despues - _ficheros_antes))

# ──────────────────────────────────────────────────────────────────────────────
seccion("7. Sin prompt ni imagen: se rechaza como antes")
# ──────────────────────────────────────────────────────────────────────────────
r = c.post("/imagen/generar", json={"prompt": ""})
ok("responde 400", r.status_code == 400, str(r.status_code))
ok("con el mensaje de siempre",
   "Falta el prompt" in str((r.get_json() or {}).get("error", "")))

A._pollinations = _poll_original

# ──────────────────────────────────────────────────────────────────────────────
seccion("8. Frontal: muestra la nota del prompt")
# ──────────────────────────────────────────────────────────────────────────────
js = open(os.path.join(REPO, "frontend", "script.js"), encoding="utf-8").read()
ok("lee nota_prompt", "x.nota_prompt" in js)
ok("solo la pinta cuando existe", "notaPrompt" in js and "?" in js)

# ──────────────────────────────────────────────────────────────────────────────
print("\n" + "═" * 74)
print("  Generador de imagen: %d correctas, %d fallos" % (len(OK), len(FALLO)))
if FALLO:
    for f in FALLO:
        print("    ✗", f)
print("═" * 74)
sys.exit(1 if FALLO else 0)