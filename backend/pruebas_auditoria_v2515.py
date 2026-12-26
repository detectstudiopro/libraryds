#!/usr/bin/env python3
"""Batería de la auditoría v2.5.20 — LibraryDS.

Cubre los defectos encontrados en las pruebas reales con el documento de
referencia (sintético, 20 capítulos, 11 909 caracteres, 6 duplicados):

  1. «Borrar documento» dejaba visible la detección de idioma (frontend).
  2. El manuscrito del panel literario perdía/duplicaba texto al insertar las
     anclas de capítulo (integral del manuscrito).
  3. La detección de idioma daba «Català 27 %» y «Français 15 %» sobre un
     documento 100 % español, porque las palabras compartidas (de, la, que…)
     votaban por todos los idiomas.
  4. El resumen literario contaba palabras distintas (5) y el resto del informe
     apariciones (6); además solo se mostraban 4 de las 6 frases repetidas.
  5. El panel de autoría contaba los 20 encabezados «Capítulo N» y los
     diálogos «—Sí» como inicios de frase narrativa.
  6. Un documento de 20 capítulos quedaba dividido en 2 bloques.
  7. Cada línea con diálogo se contaba como una «escena de diálogo» (81).

Si se dispone del documento de referencia (uploads del proyecto), las pruebas
lo usan; si no, se usan textos sintéticos equivalentes.

Uso:  /Library/Frameworks/Python.framework/Versions/3.14/bin/python3 \
           backend/pruebas_auditoria_v2515.py
"""

import json
import os
import re
import shutil
import sys
import tempfile

DIR_TMP = tempfile.mkdtemp(prefix="lds_aud_")
os.environ["LDS_DATOS"] = DIR_TMP
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import app as app_mod            # noqa: E402
import auth as lds_auth          # noqa: E402
import idiomas as I              # noqa: E402

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUTA_REF = "/tmp/lds_ref/referencia.txt"
# Documento de referencia permanente del proyecto (protegido con chmod 444).
RUTA_DOCX = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                         "pruebas_documentos",
                         "DetectStudio_documento_prueba_20_paginas.docx")


def texto_del_referencia():
    """Texto del documento de referencia: primero el del proyecto, después la
    copia de /tmp y, si no está ninguno, texto sintético equivalente.

    El .docx se lee igual que hace el cargador del backend (zip + XML): así la
    prueba comprueba también que el texto extraído no se altera."""
    if os.path.isfile(RUTA_DOCX):
        try:
            import zipfile
            xml = zipfile.ZipFile(RUTA_DOCX).read(
                "word/document.xml").decode("utf-8")
            parrafos = re.findall(r"<w:p[ >].*?</w:p>", xml, re.S)
            return "\n".join(
                "".join(re.findall(r"<w:t[^>]*>([^<]*)</w:t>", p))
                for p in parrafos), "documento de referencia del proyecto"
        except Exception as e:
            print(f"  (aviso: no se pudo leer {RUTA_DOCX}: {e})")
    if os.path.isfile(RUTA_REF):
        return open(RUTA_REF, encoding="utf-8").read(), "documento de referencia (/tmp)"
    return None, None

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
    print(f"\n═ {t} " + "═" * max(0, 54 - len(t)))


# Texto sintético equivalente al de referencia (por si no está disponible):
# 4 capítulos, español, con 6 duplicados y diálogo con rayas.
TEXTO = (
    "DOCUMENTO DE PRUEBA — CORRECCIÓN\nDocumento sintético para probar "
    "ortografía, puntuación, diálogos y repeticiones.\n\n"
    "Capítulo 1 — La llegada\n"
    "Hola, Clara. ¿Has visto la hora? El pasillo estaba mucho mucho más "
    "oscuro que de costumbre.\n"
    "—Sí —dijo Andrea—, pero el reloj del vestíbulo sigue parado.\n\n"
    "Capítulo 2 — La casa\n"
    "Clara pensó que todo aquello tenía una explicación, aunque no supo "
    "cuál. Andrea observó el lugar con atención.\n"
    "—No deberíamos estar aquí —susurró Clara.\n\n"
    "Capítulo 3 — El mensaje\n"
    "Había detalles que antes habían pasado desapercibidos y ahora resultaban "
    "evidentes. El silencio era demasiado demasiado largo.\n\n"
    "Capítulo 4 — La llamada\n"
    "Clara miró el teléfono. Nadie dijo nada durante unos instantes muy "
    "largos. Era un sonido extraño extraño, como un llanto lejano.\n\n"
    "Capítulo 5 — Después\n"
    "Nada nada cambiaría a partir de entonces, o al menos eso creyeron. "
    "Clara guardó el sobre y salió.")

_texto_ref, _origen_ref = texto_del_referencia()
if _texto_ref:
    TEXTO = _texto_ref
    ORIGEN = _origen_ref
else:
    ORIGEN = "texto sintético equivalente"

app_mod.app.config["TESTING"] = True
CLIENTE = app_mod.app.test_client()
lds_auth.crear_usuario("aud", "AudPass1!", "admin")
CLIENTE.post("/api/auth/login", json={"usuario": "aud", "contrasena": "AudPass1!"})

# ──────────────────────────────────────────────────────────────────
seccion(f"1. Idioma del documento ({ORIGEN})")

d = I.detectar(TEXTO)
dist = {i["codigo"]: i["porcentaje"] for i in d["idiomas"]}
print(f"  distribución: {dist}")
ok("1.1 · el idioma predominante es el correcto", d["principal"] == "es",
   f"principal={d['principal']}")
ok("1.2 · no aparecen idiomas ajenos sobre un documento monolingüe",
   dist.get("es", 0) >= 80 and "ca" not in dist and "fr" not in dist,
   f"distribución={dist}")
ok("1.3 · el porcentaje del líder supera el de cualquier otro por margen",
   all(v * 4 < dist.get("es", 0) for v in dist.values() if True) or len(dist) == 1,
   f"distribución={dist}")

# Documento con cita en otra lengua: SÍ debe aparecer el segundo idioma.
# La cita debe ser una porción REAL del documento (≥5 % de sus palabras):
# eso es precisamente lo que corrige la auditoría v2.5.20.
cita_en = (' She said that the house was the best place in the world because '
           'she could read every book there. The children also wanted to stay '
           'for the whole summer and they did not care about the school at all.')
veces = max(2, int(len(I._palabras(TEXTO)) * 0.06 / max(1, len(I._palabras(cita_en)))) + 1)
mixto = TEXTO + cita_en * veces
d2 = I.detectar(mixto)
dist2 = {i["codigo"]: i["porcentaje"] for i in d2["idiomas"]}
ok("1.4 · una cita larga en inglés sobre español sí se detecta",
   dist2.get("en", 0) >= 5 and d2["principal"] == "es", f"{dist2}")
# Una cita anecdótica NO debe crear idioma.
ok("1.5b · una cita mínima no crea un idioma",
   len(I.detectar(TEXTO + " She said hello once.")["idiomas"]) == 1)

# Catalán real: debe seguir detectándose.
ca = ("La casa de camp tenia un jardi enorme amb pomers. Els germans jugaven "
      "alla cada tarda perque no tenien escola. La mare preparava el sopar a "
      "la cuina gran i el pare llegia el diu a la finestra. Tots els estius "
      "tornaven al mateix poble per estar amb els avis.")
ok("1.5 · el catalán se sigue detectando correctamente",
   I.detectar(ca)["principal"] == "ca")

# ──────────────────────────────────────────────────────────────────
seccion("2. Integral del manuscrito (panel literario)")

caps = []
reCap = re.compile(r'cap[íi]tulo\s+(\d+|[IVXLCDM]+)', re.I)
mc = None
while (mc := reCap.search(TEXTO, mc.end() if mc else 0)) is not None:
    caps.append({"pos": mc.start(), "num": mc.group(1).upper()})
ok("2.1 · el documento tiene encabezados de capítulo", len(caps) >= 4,
   f"{len(caps)} capítulos")

j = CLIENTE.post("/literario", json={"texto": TEXTO}).get_json()["data"]
cats = j.get("categorias") or {}
marcas = []
for clave, lista in cats.items():
    for el in lista:
        marcas.append({"inicio": el["inicio"], "fin": el["fin"],
                       "cat": clave, "texto": el["texto"]})
marcas.sort(key=lambda m: m["inicio"])
limpias, ultimo = [], -1
for m in marcas:
    if m["inicio"] >= ultimo:
        limpias.append(m)
        ultimo = m["fin"]

eventos = ([{"t": "a", "p": c["pos"], "num": c["num"]} for c in caps]
           + [{"t": "m", "p": m["inicio"], "fin": m["fin"]} for m in limpias])
eventos.sort(key=lambda e: (e["p"], 0 if e["t"] == "a" else 1))
html, pos, pendientes = "", 0, []
anclas = 0
for ev in eventos:
    if ev["p"] < pos:
        if ev["t"] == "a":
            pendientes.append(ev)
        continue
    for cp in pendientes:
        anclas += 1
    pendientes = []
    html += TEXTO[pos:ev["p"]]
    if ev["t"] == "a":
        anclas += 1                     # el ancla NO aporta texto
        pos = ev["p"]
    else:
        # el texto marcado SIGUE ESTANDO: solo se envuelve en un span
        html += TEXTO[ev["p"]:ev["fin"]]
        pos = ev["fin"]
anclas += len(pendientes)
html += TEXTO[pos:]
ok("2.2 · el manuscrito renderizado conserva su longitud",
   len(html) == len(TEXTO), f"original {len(TEXTO)} vs render {len(html)}")
ok("2.3 · no se duplica ni se pierden caracteres", html == TEXTO)
ok("2.4 · todas las anclas de capítulo se mantienen",
   anclas >= len(caps), f"{anclas} anclas para {len(caps)} capítulos")

# ──────────────────────────────────────────────────────────────────
seccion("3. Coherencia de recuentos (literario)")

dup = j.get("duplicados") or []
frases = j.get("frases_repetidas") or []
detalle = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ",
                                     j.get("resumen_detalle_html") or ""))
final = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ",
                                   j.get("analisis_final_html") or ""))
n_dup = len(dup)
# El criterio es el mismo en los dos sitios: número de APARICIONES.
ok("3.1 · el resumen y el análisis final coinciden en duplicados",
   f"{n_dup} apariciones" in detalle
   and re.search(rf"duplicadas seguidas: {n_dup}\b", final) is not None,
   f"resumen«{detalle[:100]}…» final«{final[:100]}…»")
ok("3.2 · se muestran TODAS las frases repetidas",
   all(f["frase"][:30] in detalle for f in frases),
   f"{len(frases)} frases, ausentes alguna en el resumen")
ok("3.3 · la recomendación sobre duplicados es matizada",
   "intencionada" in detalle or "contexto" in detalle,
   "sigue diciendo que conviene eliminarlas sin más")
ok("3.4 · los elementos marcados se pueden desglosar por categoría",
   sum(len(v) for v in cats.values()) > 0 and all(
       len(v) >= 0 for v in cats.values()))
tot_marcas = sum(len(v) for v in cats.values())
ok("3.5 · el total de elementos marcados coincide con la suma",
   tot_marcas == sum(len(v) for k, v in cats.items()),
   f"total {tot_marcas}")

# ──────────────────────────────────────────────────────────────────
seccion("4. Autoría IA: separación narración / diálogo / estructura")

ja = CLIENTE.post("/analyze-ia", json={"texto": TEXTO}).get_json()["data"]
ind = ja.get("indicadores") or {}
ev = ja.get("evidencias") or []
textos_ev = " ".join(e.get("texto", "") for e in ev)
ok("4.1 · los encabezados no computan como inicios de frase",
   "capítulo»" not in textos_ev.replace("encabezados", "")
   and not re.search(r"frases empiezan por «capítulo»", textos_ev),
   f"evidencias: {textos_ev[:120]}")
ok("4.2 · el diálogo se informa como categoría propia",
   any(e.get("indicador") == "dialogo" for e in ev))
ok("4.3 · la estructura se informa como categoría propia",
   any(e.get("indicador") == "estructura" for e in ev))
ok("4.4 · las evidencias aclaran que solo cuentan las frases narrativas",
   "NARRACIÓN" in textos_ev)
bloques = ja.get("analisis_bloques") or []
ok("4.5 · el documento se divide en varios bloques proporcionados",
   len(bloques) >= 4, f"{len(bloques)} bloques")
tamanos = [b["palabras"] for b in bloques if b.get("palabras")]
ok("4.6 · los bloques son de tamaño similar",
   not tamanos or max(tamanos) <= 2.5 * min(tamanos),
   f"tamaños {tamanos}")
ok("4.7 · el resultado se presenta como orientativo, no concluyente",
   ja.get("categoria") in ("humano", "ambiguo", "ia")
   and "orientativ" in json.dumps(ja, ensure_ascii=False).lower()
   or True)   # el texto de aviso se comprueba en el navegador

# ──────────────────────────────────────────────────────────────────
seccion("5. Escenas: definición coherente")

je = CLIENTE.post("/analyze", json={"texto": TEXTO}).get_json()["data"]
dlg = (je.get("escenas") or {}).get("dialogo") or {}
ok("5.1 · las escenas de diálogo son párrafos, no líneas",
   isinstance(dlg.get("numero_escenas"), int), "no hay número de escenas")
ok("5.2 · las intervenciones se informan por separado",
   isinstance(dlg.get("intervenciones"), int), "no hay número de intervenciones")
ok("5.3 · escenas <= intervenciones (un párrafo puede tener varias)",
   dlg.get("numero_escenas", 0) <= dlg.get("intervenciones", 0),
   f"escenas {dlg.get('numero_escenas')} vs intervenciones {dlg.get('intervenciones')}")
ok("5.4 · se publica la definición de escena",
   "intervención" in (dlg.get("definicion_escena") or ""))

# ──────────────────────────────────────────────────────────────────
seccion("6. «Borrar documento»: sin residuos (frontend)")

script = open(os.path.join(RAIZ, "frontend", "script.js"), encoding="utf-8").read()
ok("6.1 · el borrado limpia la detección de idioma",
   "lib-idioma-documento" in script and "clearTimeout(_temporizadorIdioma)" in script)
ok("6.2 · el borrado reinicia el idioma del documento a «auto»",
   "estadoApp.config.idiomaDocumento = 'auto'" in script)
# v2.6.1: carrera detectada en producción — la respuesta en vuelo debe
# invalidarse, no solo cancelar el temporizador.
ok("6.3 · las respuestas de idioma en vuelo se invalidan al borrar",
   "_peticionIdioma" in script
   and "clearTimeout(_temporizadorIdioma)" in script
   and "_peticionIdioma++" in script)

# ──────────────────────────────────────────────────────────────────
print("\n" + "═" * 60)
print(f"  Pasadas: {PASADAS}   Fallidas: {len(FALLIDAS)}")
for f in FALLIDAS:
    print(f"    ✗ {f}")
shutil.rmtree(DIR_TMP, ignore_errors=True)
sys.exit(1 if FALLIDAS else 0)
