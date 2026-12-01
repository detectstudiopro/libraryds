#!/usr/bin/env python3
"""Batería MULTILINGÜE de la capa lingüística (v3.5.0).

Dos grupos:

    1. Detección de idioma: nueve idiomas, con textos cortos y largos. Se
       exige acierto; un fallo aquí significa aplicar reglas del español a un
       texto en otro idioma, que es el peor error posible.
    2. Enrutamiento: un texto en catalán, inglés o francés NO debe recibir
       reglas de tildes, ortografía ni concordancia del español. Debe recibir
       solo las universales y un aviso de cobertura.

Uso:  python3 backend/pruebas_idiomas.py
"""

import os
import shutil
import sys
import tempfile

DIR_TMP = tempfile.mkdtemp(prefix="lds_idiomas_")
os.environ["LDS_DATOS"] = DIR_TMP
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import capa_linguistica as lds_capa        # noqa: E402
import correccion as C                     # noqa: E402

OK, FALLOS = [], []


def comprobar(nombre, ok, detalle=""):
    if ok:
        OK.append(nombre)
        print(f"    ✓ {nombre}" + (f" — {detalle}" if detalle else ""))
    else:
        FALLOS.append((nombre, detalle))
        print(f"    ✗ {nombre} — {detalle}")


# (idioma esperado, texto)
MUESTRAS = [
    ("es", "Ha llegao tarde a la reunión de vecinos."),          # error real
    ("es", "Los niño juegan en el parque todas las tardes."),
    ("es", "El aire olía a humedad y la casa parecía más grande."),
    ("es", "Quiero pan huevos leche y fruta para la semana."),
    ("ca", "La casa pareix més gran del que recordava i les finestres "
           "eren tancades."),
    ("ca", "El pa amb tomaquet i un bon raon es menjava lentament."),
    ("en", "The house seemed bigger than he remembered and the windows "
           "were closed."),
    ("en", "She said she would arrive before noon but the train was late."),
    ("fr", "La maison semblait plus grande que ce dont il se souvenait."),
    ("fr", "Il a dit quil arriverait avant midi mais le train était en "
           "retard."),
    ("pt", "A casa parecia maior do que recordava e as xanelas estaban "
           "pechadas."),
    ("pt", "Ele disse que chegaria antes do meio dia mas o comboio "
           "atrasou."),
    ("it", "La casa sembrava più grande di quanto ricordasse."),
    ("it", "Il gatto dorme sul divano mentre la pioggia cade leggera."),
    ("de", "Das Haus schien grösser als er sich erinnerte."),
    ("de", "Sie sagte dass sie vor Mittag ankommen würde aber der Zug "
           "hatte Verspätung."),
]

# Textos que NO deben recibir reglas del español.
AJENOS = {
    "ca": "La casa pareix més gran del que recordava.",
    "en": "The house seemed bigger than he remembered.",
    "fr": "La maison semblait plus grande quil se souvenait.",
    "pt": "A casa parecia maior do que recordava.",
    "de": "Das Haus schien grösser als er sich erinnerte.",
}

# Errores reales que SÍ deben seguir detectándose en español.
REALES_ES = [
    ("Los niño juegan en el parque.", "conc_numero_det"),
    ("Habían muchas personas esperando.", "haber_impersonal"),
    ("Tu no tienes razón en este asunto.", "tu_tu"),
    ("Quiero pan huevos leche y fruta.", "enumeracion"),
    ("Lo hizo lo hizo en menos de un minuto.", "repeticion"),
]


def main():
    try:
        C._cargar("es")
        C.lds_morfologia.formas_verbales("es")

        print("─" * 74)
        print("  1. Detección de idioma")
        print("─" * 74)
        aciertos = 0
        for esperado, texto in MUESTRAS:
            lang, conf, cob = lds_capa.detectar_idioma(texto)
            ok = lang == esperado
            aciertos += ok
            comprobar(f"{esperado} · «{texto[:38]}…»", ok,
                      f"→ {lang} ({conf:.2f}) {cob}")
        comprobar("1.x · acierto ≥ 14/16", aciertos >= 14,
                  f"{aciertos}/{len(MUESTRAS)}")

        print("─" * 74)
        print("  2. Enrutamiento: nada de reglas del español fuera del español")
        print("─" * 74)
        for lang, texto in AJENOS.items():
            r = C.revisar(texto)
            reglas = {e["regla"] for e in r["errores"]}
            # Reglas exclusivamente españolas que NUNCA deben aparecer.
            espanolas = {"tu_tu", "el_el", "mi_mi", "se_se", "mas_mas",
                         "esta_esta", "tilde_faltante", "lusismo",
                         "conc_numero_det", "conc_numero_sing",
                         "haber_impersonal", "dequeismo", "tilde_verbal_tercera",
                         "interrogativa_indirecta", "estas_estas"}
            prohibidas = reglas & espanolas
            comprobar(f"2.{lang} · sin reglas del español", not prohibidas,
                      f"reglas: {sorted(reglas) or 'ninguna'}")
            comprobar(f"2.{lang} · avisa de la cobertura",
                      bool(r.get("aviso_cobertura")),
                      f"cobertura={r['cobertura']}")

        print("─" * 74)
        print("  3. Los errores reales del español se siguen detectando")
        print("─" * 74)
        for texto, regla in REALES_ES:
            reglas = {e["regla"] for e in C.revisar(texto)["errores"]}
            comprobar(f"3 · «{texto[:34]}» → {regla}", regla in reglas,
                      f"reglas: {sorted(reglas)}")

        print("─" * 74)
        print("  4. Los dos falsos positivos históricos siguen resueltos")
        print("─" * 74)
        caso_a = "Capítulo 2 — La casa\n\nLa casa parecía más grande de lo que recordaba."
        caso_b = "El aire olía a humedad."
        comprobar("4.A · título + párrafo no es repetición",
                  not C.revisar(caso_a)["errores"])
        comprobar("4.B · «olía» no se corrige",
                  not [e for e in C.revisar(caso_b)["errores"]
                       if (e["palabra"] or "").lower() == "olía"])
    finally:
        print("─" * 74)
        print("  Resultado")
        print("─" * 74)
        print(f"  Pasadas: {len(OK)}   Fallidas: {len(FALLOS)}")
        for nombre, detalle in FALLOS:
            print(f"    ✗ {nombre} — {detalle}")
        shutil.rmtree(DIR_TMP, ignore_errors=True)
    return 1 if FALLOS else 0


if __name__ == "__main__":
    sys.exit(main())
