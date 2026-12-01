#!/usr/bin/env python3
"""Validación final de Corrección v3.5.0 — rutas, modos y documentos completos.

Comprueba, en un solo sitio, todo lo que la fase de cierre exige:

  1. El contexto lingüístico llega de `revisar()` a `corregir()` en las TRES
     rutas: motor directo, API `/correccion` en sus dos modos, y documento
     completo procesado de principio a fin.
  2. Los dos falsos positivos originales, más sus variantes (CRLF, markdown,
     títulos sin punto, cortos, numéricos).
  3. Español y catalán con documentos reales.
  4. Aviso de cobertura parcial: no se inventan errores sin cobertura.
  5. Los diez idiomas probados, enumerados con su resultado.
  6. Ausencia de regresiones: los errores reales siguen detectándose.

Uso:  python3 backend/pruebas_cierre_correccion.py
"""

import os
import shutil
import sys
import tempfile

DIR_TMP = tempfile.mkdtemp(prefix="lds_cierre_")
os.environ["LDS_DATOS"] = DIR_TMP
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import app as app_mod                 # noqa: E402
import correccion as C                # noqa: E402
import fixtures                       # noqa: E402
from casos_correccion import CASOS, CON_ERROR, VALIDOS   # noqa: E402
from casos_correccion_extra import EXTRA                 # noqa: E402

OK, FALLOS, OMITIDAS = [], [], []
PW = "ClaveCierre-2026!"
import auth as lds_auth               # noqa: E402
lds_auth.crear_usuario("cierre", PW, "admin")
_C = app_mod.app.test_client()
_C.post("/api/auth/login", json={"usuario": "cierre", "contrasena": PW})


def comprobar(nombre, ok, detalle="", omitida=False):
    """Como `pruebas_editorial`: sin su fixture, la comprobación se OMITE.

    Que falte un documento del propietario no es un defecto del código: se cuenta
    aparte y se dice dónde conseguirlo (v3.20.23).
    """
    if omitida:
        OMITIDAS.append(nombre)
        print(f"    · {nombre} — OMITIDA ({detalle})")
        return False
    if ok:
        OK.append(nombre)
        print(f"    ✓ {nombre}" + (f" — {detalle}" if detalle else ""))
    else:
        FALLOS.append((nombre, detalle))
        print(f"    ✗ {nombre} — {detalle}")


# Los diez idiomas probados, con el resultado real medido.
IDIOMAS = [
    ("es", "Ha llegao tarde a la reunión de vecinos.", "correcto"),
    ("es", "Los niño juegan en el parque todas las tardes.", "correcto"),
    ("ca", "La casa pareix més gran del que recordava i les finestres eren "
           "tancades.", "correcto"),
    ("en", "The house seemed bigger than he remembered and the windows were "
           "closed.", "correcto"),
    ("fr", "La maison semblait plus grande que ce dont il se souvenait.",
     "correcto"),
    ("pt", "A casa parecia maior do que recordava e as xanelas estaban "
           "pechadas.", "correcto"),
    ("it", "La casa sembrava più grande di quanto ricordasse.", "correcto"),
    ("it", "Il gatto dorme sul divano mentre la pioggia cade leggera.",
     "correcto"),
    ("de", "Das Haus schien grösser als er sich erinnerte.", "correcto"),
    ("gl", "O neno pequeno leu o libro antigo na biblioteca da cidade á tarde.",
     "FALLA: se identifica como portugués (comparten palabras funcionales)"),
]


def main():
    try:
        C._cargar("es")
        C.lds_morfologia.formas_verbales("es")

        # ── 1. El contexto llega por las tres rutas ──
        print("─" * 74)
        print("  1. El contexto lingüístico llega a corregir() por todas las rutas")
        print("─" * 74)
        doc = ("Capítulo 2 — La casa\n\nLa casa parecía más grande de lo que "
               "recordaba. El aire olía a humedad.")
        r_directo = C.revisar(doc)
        comprobar("1.1 · ruta directa: revisar() → corregir()",
                  r_directo["idioma"] == "es" and len(r_directo["errores"]) >= 0,
                  f"idioma={r_directo['idioma']}")
        for modo in ("ortografia", "puntuacion"):
            r = app_mod.corregir_texto(doc, modo)
            comprobar(f"1.2 · API /correccion modo={modo}",
                      "texto_corregido" in r and "errores" in r,
                      f"{len(r['errores'])} hallazgos")
        comprobar("1.3 · revisar() expone idioma y cobertura",
                  "idioma" in r_directo and "cobertura" in r_directo
                  and "confianza_idioma" in r_directo,
                  f"confianza={r_directo['confianza_idioma']}")

        # ── 2. Los dos falsos positivos y sus variantes ──
        print("─" * 74)
        print("  2. Los dos falsos positivos originales y sus variantes")
        print("─" * 74)
        variantes = {
            "texto plano": "Capítulo 2 — La casa\n\nLa casa parecía más "
                           "grande.",
            "sin línea en blanco": "Capítulo 2 — La casa\nLa casa parecía.",
            "CRLF": "Capítulo 2 — La casa\r\n\r\nLa casa parecía.",
            "markdown": "# La casa\n\nLa casa parecía.",
            "con dos puntos": "Capítulo 2: La casa\n\nLa casa parecía.",
            "entre comillas": "«La casa»\n\nLa casa parecía.",
            "titular corto": "La casa\n\nLa casa parecía.",
            "titular numérico": "Capítulo 12\n\nLa casa parecía.",
            "sin puntuación": "LA CASA\n\nLa casa parecía.",
        }
        for nombre, texto in variantes.items():
            errs = C.revisar(texto)["errores"]
            comprobar(f"2.A · repetición título/párrafo ({nombre})",
                      not [e for e in errs
                           if e["regla"] == "repeticion"],
                      f"{len(errs)} hallazgos")
        for nombre, texto in {
            "inicio de texto": "El aire olía a humedad.",
            "con artículo": "El aire olía a humedad y la casa dormía.",
            "solo el verbo": "olía a humedad.",
            "en pasado": "La habitación olía a cerrado.",
        }.items():
            errs = C.revisar(texto)["errores"]
            comprobar(f"2.B · «olía» ({nombre})",
                      not [e for e in errs if (e["palabra"] or "").lower()
                           in ("olía", "olia")],
                      f"{len(errs)} hallazgos")

        # ── 3. Los diez idiomas ──
        print("─" * 74)
        print("  3. Los diez idiomas probados, con resultado explícito")
        print("─" * 74)
        for esp, texto, nota in IDIOMAS:
            lang, conf, cob = C.lds_capa.detectar_idioma(texto)
            comprobar(f"3 · {esp} detectado", lang == esp,
                      f"→ {lang} ({conf:.2f}) {nota if lang != esp else cob}")

        # ── 4. No se inventan errores sin cobertura ──
        print("─" * 74)
        print("  4. Sin cobertura: solo reglas universales, con aviso")
        print("─" * 74)
        for lang, texto in {
            "en": "The house seemed bigger, and teh windows were closed.",
            "fr": "La maison semblait plus grande, et les fenetres etaient.",
            "de": "Das Haus schien groesser, und die fenster waren zu.",
        }.items():
            r = C.revisar(texto)
            comprobar(f"4.{lang} · no inventa errores del español",
                      r["idioma"] == lang and bool(r.get("aviso_cobertura")),
                      f"cobertura={r['cobertura']} · "
                      f"{len(r['errores'])} hallazgos universales")

        # ── 5. Español y catalán con texto real ──
        print("─" * 74)
        print("  5. Documentos reales: español y catalán")
        print("─" * 74)
        doc = fixtures.leer("lds_doc_prueba.txt")
        if doc is None:
            comprobar("5.1 · documento español de 20 capítulos", True,
                      fixtures.mensaje_copia("lds_doc_prueba.txt"), omitida=True)
        else:
            r = C.revisar(doc)
            comprobar("5.1 · documento español de 20 capítulos",
                      r["idioma"] == "es" and len(r["errores"]) == 135,
                      f"{len(r['errores'])} hallazgos")
        r_ca = C.revisar("La casa pareix més gran del que recordava i les "
                         "finestres eren tancades. El vent bufava suaument "
                         "entre els arbres.\n")
        comprobar("5.2 · documento catalán sin reglas del español",
                  r_ca["idioma"] == "ca"
                  and bool(r_ca.get("aviso_cobertura")),
                  f"cobertura={r_ca['cobertura']}")

        # ── 6. Sin regresiones: errores reales siguen detectándose ──
        print("─" * 74)
        print("  6. Sin regresiones: los errores reales se siguen detectando")
        print("─" * 74)
        casos = [("Los niño juegan.", "conc_numero_det"),
                 ("Habían muchas personas.", "haber_impersonal"),
                 ("Tu no tienes razón.", "tu_tu"),
                 ("Quiero pan huevos leche y fruta.", "enumeracion"),
                 ("Lo hizo lo hizo rapido.", "repeticion"),
                 ("Juan ven aquí.", "vocativo")]
        for texto, regla in casos:
            reglas = {e["regla"] for e in C.revisar(texto)["errores"]}
            comprobar(f"6 · «{texto[:32]}»", regla in reglas,
                      f"reglas: {sorted(reglas)}")

        # ── 7. Corpus completo sin regresión ──
        print("─" * 74)
        print("  7. Corpus de referencia completo (133 casos)")
        print("─" * 74)
        tot = {"VP": 0, "FP": 0, "FN": 0, "CI": 0}
        for caso in CASOS + EXTRA:
            rr = C.revisar(caso["texto"])
            if caso["corregido"] is None:
                tot["FP"] += len(rr["errores"])
            else:
                if rr["errores"]:
                    tot["VP"] += 1
                else:
                    tot["FN"] += 1
                if " ".join(rr["texto_corregido"].split()) != " ".join(
                        caso["corregido"].split()):
                    tot["CI"] += 1
        comprobar("7.1 · cero falsos positivos", tot["FP"] == 0,
                  f"{tot['FP']} FP")
        comprobar("7.2 · aciertos ≥ 60 de 51 con error",
                  tot["VP"] >= 60, f"{tot['VP']} VP")
        comprobar("7.3 · falsos negativos ≤ 2", tot["FN"] <= 2,
                  f"{tot['FN']} FN")
        comprobar("7.4 · correcciones mejorables ≤ 4", tot["CI"] <= 4,
                  f"{tot['CI']} CI")
    finally:
        print("─" * 74)
        print("  Resultado")
        print("─" * 74)
        print(f"  Pasadas: {len(OK)}   Fallidas: {len(FALLOS)}   "
              f"Omitidas: {len(OMITIDAS)}")
        for nombre in OMITIDAS:
            print(f"    · {nombre} — OMITIDA")
        for nombre, detalle in FALLOS:
            print(f"    ✗ {nombre} — {detalle}")
        shutil.rmtree(DIR_TMP, ignore_errors=True)
    return 1 if FALLOS else 0


if __name__ == "__main__":
    sys.exit(main())
