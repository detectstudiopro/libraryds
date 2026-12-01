#!/usr/bin/env python3
"""Capa de calidad «No AI Slop» sobre los informes de Análisis IA (v3.17.0).

Comprueba, con informes de prueba controlados:

  1. un informe BUENO se conserva sin cambios (ni una coma);
  2. un informe GENÉRICO (muletillas + dato concreto) se mejora cortando el
     relleno y conservando el dato;
  3. un informe SUPERFICIAL (cláusulas en gerundio) se depura;
  4. una conclusión NO FUNDAMENTADA (atribución difusa, cifra citada) se
     matiza o se señala: nunca se vuelve más contundente;
  5. las repeticiones literales se eliminan;
  6. los tres idiomas (es/ca/en) se respetan;
  7. degradación segura: entradas inválidas nunca rompen el informe;
  8. integración real por la ruta /analyze-ia (el campo calidad viaja con la
     respuesta y el informe se presenta mejorado).

No inventa datos ni falsifica disponibilidades: todo se ejecuta en local con
LDS_DATOS aislada.
"""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

OK, FALLO = [], []
LIMITE_DATOS = os.environ.get("LDS_DATOS") or tempfile.mkdtemp(prefix="lds_cal_")
os.environ["LDS_DATOS"] = LIMITE_DATOS
os.environ.setdefault("LDS_IA_EDITORIAL", "0")
os.environ.setdefault("LDS_IA_LITERARIA", "0")

import calidad_ia as C                                     # noqa: E402
import auth as lds_auth                                    # noqa: E402
import app as A                                            # noqa: E402


def ok(nombre, cond, detalle=""):
    (OK if cond else FALLO).append(nombre)
    print("  %s %s%s" % ("✔" if cond else "✗", nombre,
                         (" — " + detalle) if detalle else ""))


def seccion(t):
    print("\n" + "─" * 74 + "\n  " + t + "\n" + "─" * 74)


def revisar(informe, documento, idioma="es"):
    if isinstance(informe, dict):
        informe = dict(informe)
    return C.revisar_informe(informe, documento, idioma)


DOC = ("El texto alterna frases de 6 a 22 palabras y usa 14 conectores en "
       "1 200 palabras, con una repetición deliberada de la conjunción «y».")


# ──────────────────────────────────────────────────────────────────────────────
seccion("1. Informe bueno → se conserva tal cual")
# ──────────────────────────────────────────────────────────────────────────────
bueno = {
    "motivo": DOC,
    "evidencias": [{"texto": "La repetición de «y» abre 9 de 40 oraciones."}],
    "explicacion_indicadores": {"variabilidad_frases":
                                "Las oraciones van de 6 a 22 palabras."},
    "limitaciones": ["La estimación no es un veredicto de autoría."],
}
inf, cal = revisar(bueno, DOC)
ok("informe bueno: 0 cambios", cal["cambios"] == 0, str(cal["cambios"]))
ok("informe bueno: motivo idéntico", inf["motivo"] == DOC)
ok("informe bueno: evidencias idénticas",
   inf["evidencias"][0]["texto"] == bueno["evidencias"][0]["texto"])
ok("informe bueno: limitaciones idénticas",
   inf["limitaciones"] == bueno["limitaciones"])
ok("informe bueno: sin hallazgos", cal["hallazgos"] == [])

# ──────────────────────────────────────────────────────────────────────────────
seccion("2. Informe genérico → relleno cortado, dato conservado")
# ──────────────────────────────────────────────────────────────────────────────
generico = {"motivo": "Cabe destacar que el texto presenta un ritmo variado, "
                      "con oraciones de 6 a 22 palabras."}
inf, cal = revisar(generico, DOC)
ok("genérico: se mejoró", cal["cambios"] >= 1)
ok("genérico: la muletilla desaparece",
   "cabe destacar" not in inf["motivo"].lower(), inf["motivo"])
ok("genérico: el dato concreto se conserva",
   "6 a 22 palabras" in inf["motivo"], inf["motivo"])
ok("genérico: hallazgo con código y campo",
   cal["hallazgos"] and "codigo" in cal["hallazgos"][0]
   and "donde" in cal["hallazgos"][0])

# relleno puro: el campo NUNCA queda vacío
puro = {"motivo": "En definitiva, el texto presenta características "
                  "destacables en términos generales."}
inf, cal = revisar(puro, DOC)
ok("relleno puro: campo no vaciado", bool(inf["motivo"].strip()))
ok("relleno puro: texto conservado (sin campo en blanco)",
   inf["motivo"] == puro["motivo"])
ok("relleno puro: sin cambios ficticios", cal["cambios"] == 0)

# ──────────────────────────────────────────────────────────────────────────────
seccion("3. Informe superficial → cláusulas que fingen explicar")
# ──────────────────────────────────────────────────────────────────────────────
superficial = {"motivo": "El texto emplea oraciones largas y pausadas, "
                         "mostrando el compromiso del autor con la calidad."}
inf, cal = revisar(superficial, DOC)
ok("superficial: gerundio cortado", "mostrando" not in inf["motivo"].lower(),
   inf["motivo"])
ok("superficial: el hecho se conserva",
   "oraciones largas" in inf["motivo"], inf["motivo"])

# ──────────────────────────────────────────────────────────────────────────────
seccion("4. Conclusión no fundamentada → se matiza, no se endurece")
# ──────────────────────────────────────────────────────────────────────────────
atrib = {"motivo": "Los expertos coinciden en que el texto mantiene un ritmo "
                   "medido y pausado."}
inf, cal = revisar(atrib, "Un texto con oraciones largas.")
ok("atribución difusa: se señala la limitación",
   "no verificable" in inf["motivo"], inf["motivo"])
ok("atribución difusa: NO se inventa ninguna fuente",
   "según" not in inf["motivo"].lower() and "fuente:" not in inf["motivo"])

cita = {"motivo": "El 87 % de los lectores considera que el texto es "
                  "innovador y rompedor."}
inf, cal = revisar(cita, DOC)
ok("cifra citada sin respaldo: se matiza",
   "no localizada" in inf["motivo"], inf["motivo"])
ok("cifra citada: no se convierte en afirmación más contundente",
   "innovador" in inf["motivo"])   # se conserva, pero con el matiz puesto

# ──────────────────────────────────────────────────────────────────────────────
seccion("5. Repeticiones literales")
# ──────────────────────────────────────────────────────────────────────────────
rep = {"motivo": "El texto es medido. El texto es medido. Además emplea "
                 "12 conectores entre sus oraciones."}
inf, cal = revisar(rep, DOC)
ok("repetición: la frase duplicada se elimina",
   inf["motivo"].lower().count("el texto es medido") == 1, inf["motivo"])
ok("repetición: el resto se conserva",
   "12 conectores" in inf["motivo"], inf["motivo"])

# ──────────────────────────────────────────────────────────────────────────────
seccion("6. Tres idiomas")
# ──────────────────────────────────────────────────────────────────────────────
filler_es = {"motivo": "Cabe destacar que el texto presenta un ritmo variado, "
                       "con oraciones de 6 a 22 palabras."}
inf, cal = revisar(filler_es, DOC, "es")
ok("es: muletilla cortada", "cabe destacar" not in inf["motivo"].lower())

filler_ca = {"motivo": "Cal destacar que el text presenta un ritme variat, "
                       "amb oracions de 6 a 22 paraules."}
inf, cal = revisar(filler_ca, DOC, "ca")
ok("ca: muletilla cortada", "cal destacar" not in inf["motivo"].lower(),
   inf["motivo"])

filler_en = {"motivo": "It's worth noting that the text shows a varied pace, "
                       "with sentences of 6 to 22 words."}
inf, cal = revisar(filler_en, DOC, "en")
ok("en: muletilla cortada",
   "worth noting" not in inf["motivo"].lower(), inf["motivo"])

# idioma desconocido → español (nunca inventa idioma)
inf, cal = revisar(filler_es, DOC, "fr")
ok("idioma desconocido: cae a español", cal["idioma"] == "es")

# ──────────────────────────────────────────────────────────────────────────────
seccion("7. Degradación segura")
# ──────────────────────────────────────────────────────────────────────────────
inf, cal = revisar({}, "", "es")
ok("sin informe: no revienta", cal["revisado"] is False)
inf, cal = revisar("no es dict", DOC, "es")
ok("informe no-dict: no revienta", cal["revisado"] is False)
inf, cal = revisar({"motivo": None, "evidencias": "no lista"}, DOC, "es")
ok("camos deformes: no revienta", cal["revisado"] is True)
ok("campos deformes: motivo intacto", inf["motivo"] is None)
inf, cal = revisar({"motivo": "x" * 5000, "limitaciones": [1, 2]}, DOC, "es")
ok("valores no-texto: no revientan", isinstance(inf["limitaciones"], list))
ok("texto largo: se procesa sin romperse", isinstance(inf["motivo"], str))

# ──────────────────────────────────────────────────────────────────────────────
seccion("8. Integración real por la ruta /analyze-ia")
# ──────────────────────────────────────────────────────────────────────────────
lds_auth.crear_usuario("qa_cal", "PruebaCal#2026", "free")
# sesión real vía login (misma cookie lds_sesion que usa la aplicación)
c = A.app.test_client()
r = c.post("/api/auth/login",
           json={"usuario": "qa_cal", "contrasena": "PruebaCal#2026"})
ok("login de prueba ok (200)", r.status_code == 200, str(r.status_code))
r = c.post("/analyze-ia", json={"texto": DOC})
d = r.get_json() or {}
ok("ruta responde 200 con el informe", r.status_code == 200 and d.get("data"))
ok("la respuesta lleva el bloque calidad",
   isinstance(d["data"].get("calidad"), dict), str(d["data"].get("calidad")))
ok("calidad Revisado", d["data"]["calidad"].get("revisado") is True)
ok("el informe conserva sus cifras reales",
   d["data"].get("probabilidad_ia") is not None)
ok("sin sesión, la ruta sigue exigiendo sesión (401)",
   A.app.test_client().post("/analyze-ia",
                            json={"texto": DOC}).status_code == 401)

# ──────────────────────────────────────────────────────────────────────────────
print("\n" + "═" * 74)
print("  Calidad IA: %d correctas, %d fallos" % (len(OK), len(FALLO)))
if FALLO:
    for f in FALLO:
        print("    ✗", f)
print("═" * 74)
sys.exit(1 if FALLO else 0)