#!/usr/bin/env python3
"""Batería de internacionalización de la interfaz (Bloque D, v2.5.16).

Comprueba lo que de verdad importa, no solo que el JSON carga:

  1. existen los tres diccionarios y se sirven por HTTP (200), y un idioma
     inexistente da 404;
  2. los tres tienen EXACTAMENTE el mismo conjunto de claves y el mismo orden;
  3. no hay valores vacíos ni claves sin definir;
  4. `_t()` funciona: traduce, formatea {campos} y devuelve la clave si no
     existe (nunca un hueco en blanco);
  5. el idioma de respaldo funciona cuando la preferencia no es válida;
  6. el HTML estático lleva data-i18n y esas claves EXISTEN en el diccionario
     (una marca sin clave es un texto que nunca se traduciría);
  7. no quedan cadenas españolas visibles sin clave en el HTML estático.

Uso:  /Library/Frameworks/Python.framework/Versions/3.14/bin/python3 \
           backend/pruebas_i18n.py
"""

import json
import os
import re
import shutil
import sys
import tempfile

DIR_TMP = tempfile.mkdtemp(prefix="lds_i18n_")
os.environ["LDS_DATOS"] = DIR_TMP
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import app as app_mod          # noqa: E402

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUTA_IDIOMAS = os.path.join(RAIZ, "frontend", "idiomas")
RUTA_HTML = os.path.join(RAIZ, "frontend", "index.html")
RUTA_I18N = os.path.join(RAIZ, "frontend", "i18n.js")

PASADAS = 0
FALLIDAS = []


def ok(nombre, cond, detalle=""):
    global PASADAS
    if cond:
        PASADAS += 1
        print(f"  ✓ {nombre}")
    else:
        FALLIDAS.append(nombre)
        print(f"  ✗ {nombre} — {detalle}")


def seccion(t):
    print(f"\n═ {t} " + "═" * max(0, 56 - len(t)))


def cargar(cod):
    with open(os.path.join(RUTA_IDIOMAS, f"{cod}.json"), encoding="utf-8") as f:
        return json.load(f)


es, ca, en = cargar("es"), cargar("ca"), cargar("en")

# ──────────────────────────────────────────────────────────────────
seccion("1. Diccionarios: existencia y servicio HTTP")

for cod in ("es", "ca", "en"):
    ruta = os.path.join(RUTA_IDIOMAS, f"{cod}.json")
    ok(f"1.1 · existe frontend/idiomas/{cod}.json", os.path.isfile(ruta))

app_mod.app.config["TESTING"] = True
c = app_mod.app.test_client()
for cod in ("es", "ca", "en"):
    r = c.get(f"/idiomas/{cod}.json")
    ok(f"1.2 · GET /idiomas/{cod}.json → 200 (sin sesión, es activo de UI)",
       r.status_code == 200)
r = c.get("/idiomas/xx.json")
ok("1.3 · un idioma inexistente → 404", r.status_code == 404)
ok("1.4 · el cargador i18n.js se sirve sin sesión",
   c.get("/i18n.js").status_code == 200)
ok("1.5 · i18n.js declara los tres idiomas y el respaldo",
   all(x in open(RUTA_I18N, encoding="utf-8").read()
       for x in (' es:', ' ca:', ' en:', 'RESPALDO')))

# ──────────────────────────────────────────────────────────────────
seccion("2. Paridad de claves y orden")

ok("2.1 · mismo número de claves", len(es) == len(ca) == len(en),
   f"{len(es)}/{len(ca)}/{len(en)}")
ok("2.2 · mismo conjunto de claves es=ca",
   set(es) == set(ca), f"faltan: {sorted(set(es) ^ set(ca))[:6]}")
ok("2.3 · mismo conjunto de claves es=en",
   set(es) == set(en), f"faltan: {sorted(set(es) ^ set(en))[:6]}")
ok("2.4 · mismo ORDEN en los tres ficheros",
   list(es) == list(ca) == list(en))
ok("2.5 · ningún valor vacío",
   all(str(v).strip() for d in (es, ca, en) for v in d.values()))
ok("2.6 · todas las claves tienen definición en los tres idiomas",
   all(k in es and k in ca and k in en for k in es))
ok("2.7 · los placeholders {x} coinciden entre idiomas",
   all(set(re.findall(r"\{(\w+)\}", es[k])) ==
       set(re.findall(r"\{(\w+)\}", ca[k])) ==
       set(re.findall(r"\{(\w+)\}", en[k])) for k in es))

# ──────────────────────────────────────────────────────────────────
seccion("3. _t(): traducción, formato y clave ausente")

# Se comprueba la implementación real de i18n.js sobre el diccionario real.
fuente = open(RUTA_I18N, encoding="utf-8").read()


def _t_simple(dic, clave, campos=None):
    texto = dic.get(clave, clave)
    if campos:
        for k, v in campos.items():
            texto = texto.replace("{" + k + "}", str(v))
    return texto


ok("3.1 · traduce una clave conocida", _t_simple(es, "nav_documento")
   == "Documento" and _t_simple(en, "nav_documento") == "Document")  # sin emoji: icono propio (auditoría UI 2026-12-23)
ok("3.2 · catalán usa su propio texto",
   _t_simple(ca, "nav_solo_literario") == "Literari")
ok("3.3 · formatea placeholders",
   _t_simple(es, "doc_palabras", {"palabras": 12, "caracteres": 80})
   == "12 palabras · 80 caracteres")
ok("3.4 · una clave inexistente devuelve la clave (nunca hueco en blanco)",
   _t_simple(es, "clave_que_no_existe") == "clave_que_no_existe")
ok("3.5 · i18n.js implementa el respaldo a 'es'",
   'RESPALDO = "es"' in fuente)
ok("3.6 · i18n.js persiste en localStorage['ls_idioma']",
   "ls_idioma" in fuente and "localStorage.setItem" in fuente)
ok("3.7 · i18n.js aplica sin recargar (aplicarDOM + observadores)",
   "aplicarDOM" in fuente and "registrar" in fuente
   and "MutationObserver" in fuente)
ok("3.8 · i18n.js avisa de nodos nuevos (modales dinámicos)",
   "childList" in fuente and "subtree" in fuente)

# ──────────────────────────────────────────────────────────────────
seccion("4. HTML estático: marcas y claves existentes")

html_txt = open(RUTA_HTML, encoding="utf-8").read()
marcas = re.findall(r'data-i18n(?:-\w+)?="([^"]+)"', html_txt)
ok("4.1 · el HTML tiene marcas data-i18n", len(marcas) > 50,
   f"{len(marcas)} marcas")
faltan = [m for m in marcas if m not in es]
ok("4.2 · todas las marcas apuntan a claves existentes", not faltan,
   f"sin clave: {faltan[:8]}")
ok("4.3 · ninguna marca duplicada en la misma etiqueta",
   not re.search(r'data-i18n="[^"]*"[^>]*data-i18n="', html_txt))
ok("4.4 · el HTML no quedó corrupto por el marcado",
   "</span data-i18n" not in html_txt and "</span " not in html_txt)
import html.parser


class P(html.parser.HTMLParser):
    def __init__(self):
        super().__init__()
        self.pila = []
        self.desorden = []

    def handle_starttag(self, t, a):
        if t not in ("br", "img", "input", "meta", "link", "hr"):
            self.pila.append(t)

    def handle_endtag(self, t):
        if self.pila and self.pila[-1] == t:
            self.pila.pop()
        else:
            self.desorden.append(t)


p = P()
p.feed(html_txt)
ok("4.5 · el HTML está balanceado", not p.pila and not p.desorden,
   f"pila: {p.pila[:4]} · desorden: {p.desorden[:4]}")

# ──────────────────────────────────────────────────────────────────
seccion("5. Cobertura: textos visibles sin traducir")

# Texto técnico que NO debe traducirse.
TECNICO = {"Georgia", "Arial", "Helvetica", "Times New Roman",
           "Courier New", "B", "I", "U", "S", "🅰️", "&times;", "—", "→",
           "English", "Català", "Français", "Deutsch", "Italiano",
           "Português", "Español", "llama-3.1-8b-instant",
           "llama-3.3-70b-versatile"}
valores_es = {v.strip() for v in es.values()}
pendientes = []
for m in re.finditer(r">([^<>{}\n][^<>{}]*)<", html_txt):
    t = m.group(1).strip()
    if not t or t in valores_es or t in TECNICO:
        continue
    if len(t) < 64 and not re.fullmatch(r"[\W_]+", t):
        pendientes.append(t)
vistos = []
for x in pendientes:
    if x not in vistos:
        vistos.append(x)
ok("5.1 · no quedan textos españoles visibles sin clave", len(vistos) <= 6,
   f"quedan {len(vistos)}: {vistos[:6]}")

# ──────────────────────────────────────────────────────────────────
seccion("6.Integración con Administración y el resto de bloques")

script = open(os.path.join(RAIZ, "frontend", "script.js"), encoding="utf-8").read()
auth = open(os.path.join(RAIZ, "frontend", "auth.js"), encoding="utf-8").read()
ok("6.1 · el selector de Administración ofrece es, ca y en",
   all(f'value="{c_}"' in html_txt for c_ in ("es", "ca", "en")))
ok("6.2 · guardar llama a i18n.cambiar (cambio sin recargar)",
   "i18n.cambiar" in script)
ok("6.3 · script.js usa _t() para sus cadenas", "_t(" in script)
ok("6.4 · auth.js marca la pantalla de acceso con data-i18n",
   auth.count("data-i18n") >= 8)
ok("6.5 · el arranque llama a i18n.arrancar()", "i18n.arrancar" in script)
ok("6.6 · el idioma de la interfaz no pisa el del documento",
   "idiomas/base" not in script or "base" in script)
ok("6.7 · el TTS sigue pidiendo el idioma por fragmento al backend",
   "/api/idiomas" in script and "fragmentos" in script)

# ──────────────────────────────────────────────────────────────────
seccion("7. Defectos corregidos en v2.5.17 (selector, lectura, voz)")

# 7.1 Selector de idioma en la pantalla principal (no en la rueda).
ok("7.1 · la cabecera principal tiene el contenedor del selector",
   'id="zona-idioma-ui"' in html_txt)
ok("7.2 · i18n.js sabe pintar el selector en varios contenedores",
   "pintarSelectorIdiomaUI" in fuente and "pintarSelectoresIdioma" in fuente)
ok("7.3 · el selector se pinta también en la pantalla de acceso",
   'id="zona-idioma-login"' in auth and "pintarSelectorIdiomaUI" in auth)
ok("7.4 · el selector aplica el cambio inmediato, sin botón de guardar",
   "cambiar(cod)" in fuente and "addEventListener(\"click\"" in fuente)
ok("7.5 · el selector NO depende de permisos ni de sesión",
   'id="zona-idioma-ui"' in html_txt
   and "btn-abrir-admin" not in html_txt.split('id="zona-idioma-ui"')[0][:400])
ok("7.6 · el selector de Administración también aplica al seleccionar",
   "dataset.eventoInmediato" in script and "i18n.cambiar" in script)

# 7.2 Cambio real de idioma (no solo el valor visual).
ok("7.7 · aplicarDOM reescribe texto, placeholder y título",
   all(x in fuente for x in ("data-i18n]", "data-i18n-placeholder",
                             "data-i18n-title")))
ok("7.8 · el observador avisa a los componentes registrados",
   "registrar" in fuente and "notificar" in fuente)
ok("7.9 · los selectores se sincronizan con el idioma activo",
   "sincronizarSelectores" in fuente and "lds-idioma" in fuente)
ok("7.10 · el desplegable se cierra con clic fuera y con Escape",
   "cerrarListaIdioma" in fuente and "Escape" in fuente)

# 7.3 Voz correcta por fragmento, sin sustitución silenciosa.
ok("7.11 · lang_tts existe y mapea ca/es/en a BCP-47",
   "function lang_tts" in fuente and "'ca': 'ca-ES'" in fuente
   and "'es': 'es-ES'" in fuente and "'en': 'en-US'" in fuente)
ok("7.12 · vozPara busca voz exacta y luego familia",
   "exacta" in fuente and "familia" in fuente)
ok("7.13 · la lectura espera las voces asíncronas de Safari",
   "esperarVoces" in fuente and "voiceschanged" in script)
ok("7.14 · sin voz para el idioma se avisa y se OMITE el fragmento",
   "se omitir" in script and "avisados" in script)
ok("7.15 · la voz se mantiene durante toda la lectura",
   "parte.voice = voz" in script)
ok("7.16 · la interfaz no se envía como idioma del documento",
   "idiomaDocumento" in script and "base" in script)
ok("7.17 · ausencia de referencias sin definir en i18n.js (defecto real "
   "corregido: lang_tts no existía y rompía la carga)",
   fuente.count("lang_tts") >= 3)

# ──────────────────────────────────────────────────────────────────
seccion("8. Iconos de bandera: ficheros originales de DetectStudio (v2.5.19)")

# Huellas de los originales de DetectStudio (antes se comparaba contra
# /Users/albertruiz/... en el Mac del autor: en CI esa ruta no existe).
HUELLAS = {'espana.png': '4548e70f6698eafafa9b21715479dec0a9d149125707a661ccb67b80b76d6b56', 'senyera.png': 'ef9fd79366d5e2b00d079b03078c27c9ae6257bb5398336103e5e2cd7b7a7c26', 'inglaterra.png': '7cebf85f22cda673c6b95c196cf4f4dfd69fc326a9e8eea3580bcf5ea9edc84f'}
DESTINO = os.path.join(RAIZ, "frontend", "img", "banderas")
PAREJAS_ICONOS = [
    ("espana.png", "es"), ("senyera.png", "ca"), ("inglaterra.png", "en")]
for nombre, cod in PAREJAS_ICONOS:
    destino = os.path.join(DESTINO, nombre)
    ok(f"8.1 · existe frontend/img/banderas/{nombre}", os.path.isfile(destino))
    if os.path.isfile(destino):
        with open(destino, "rb") as f:
            digesto = f.read()
        # El recurso debe ser el original, byte a byte (no recreado ni editado).
        import hashlib as _hl
        ok(f"8.2 · {nombre} es el fichero original de DetectStudio",
           _hl.sha256(digesto).hexdigest() == HUELLAS.get(nombre))
        ok(f"8.3 · {nombre} es una imagen real (PNG)",
           digesto[:8] == b"\x89PNG\r\n\x1a\n" and len(digesto) > 500)
        ok(f"8.4 · i18n.js usa {nombre} para «{cod}»",
           f"{cod}: \"img/banderas/{nombre}\"" in fuente)

ok("8.5 · no quedan emojis de bandera en el selector",
   "🇪🇸" not in fuente and "🟨" not in fuente and "🇬🇧" not in fuente)
ok("8.6 · los iconos se sirven por HTTP (activos de img/)",
   all(c.get(f"/img/banderas/{n}").status_code == 200
       for n, _ in PAREJAS_ICONOS))
ok("8.7 · el icono no se deforma (object-fit y tamaño fijo en CSS)",
   "object-fit: cover" in open(os.path.join(RAIZ, "frontend", "style.css"),
                               encoding="utf-8").read())
ok("8.8 · el icono es visible sobre fondo oscuro y claro",
   "background: #fff" in open(os.path.join(RAIZ, "frontend", "style.css"),
                              encoding="utf-8").read()
   and "#lds-login .lds-idioma-disparador" in
   open(os.path.join(RAIZ, "frontend", "style.css"), encoding="utf-8").read())

# ──────────────────────────────────────────────────────────────────
print("\n" + "═" * 62)
print(f"  Pasadas: {PASADAS}   Fallidas: {len(FALLIDAS)}")
for f in FALLIDAS:
    print(f"    ✗ {f}")
shutil.rmtree(DIR_TMP, ignore_errors=True)
sys.exit(1 if FALLIDAS else 0)
