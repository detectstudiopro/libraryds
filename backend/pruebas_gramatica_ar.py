#!/usr/bin/env python3
"""Bateria àrab fuṣḥā (26/12/2026, prova real d'Albert).

Criteri estricte: només errors inequívocs (hamza, أن/إن, tanwīn
adverbial, الذين, لم يره, من ثلاثين, dual, وعدوا, أن يلتقوا).
NO s'ha de marcar la vocalització oculta (كان الجو جميل, مكان فارغ)
ni construccions correctes (رجل كبير في العمر, لا أحد كان يعرف,
سوف يصل, قصص مختلفة, مرة أخرى). I mai fals net: un text àrab o
d'un altre alfabet no llatí no pot donar 0 errors sense avís.

Ús:  python3 backend/pruebas_gramatica_ar.py
"""

import os
import sys

os.environ.setdefault("LDS_LANGUAGETOOL", "0")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import capa_linguistica as capa   # noqa: E402
import correccion as C            # noqa: E402
import gramatica_ar as G          # noqa: E402

OK, FALLOS = [], []


def comprobar(nombre, ok, detalle=""):
    if ok:
        OK.append(nombre)
        print("    ✓ %s%s" % (nombre, " — " + detalle if detalle else ""))
    else:
        FALLOS.append((nombre, detalle))
        print("    ✗ %s — %s" % (nombre, detalle))


def marcas(texto):
    return [(e["palabra"], e["reemplazo"]) for e in G.gramatica_ar(texto)]


def main():
    print("─" * 74)
    print("  1. Errors inequívocs detectats (cada aparició compta)")
    print("─" * 74)
    casos = [
        ("في احد الايام قرر احمد ان يذهب الى المدينة",
         [("احد", "أحد"), ("الايام", "الأيام"), ("احمد", "أحمد"),
          ("ان", "أن"), ("الى", "إلى")]),
        ("صديقه الذي لم يراه منذ سنوات طويله",
         [("يراه", "يره"), ("طويله", "طويلة")]),
        ("لم اخرج من البيت مبكرا والان اجاب انا",
         [("اخرج", "أخرج"), ("مبكرا", "مبكراً"), ("والان", "والآن"),
          ("اجاب", "أجاب"), ("انا", "أنا")]),
        ("قطار اخر منذ اكثر من ثلاثون سنة",
         [("اخر", "آخر"), ("اكثر", "أكثر"), ("ثلاثون", "ثلاثين")]),
        ("وصل اخيرا ورأى المباني والاشجار تمر امامه",
         [("اخيرا", "أخيراً"), ("والاشجار", "والأشجار"),
          ("امامه", "أمامه")]),
        ("بعد ساعة تقريبا لم يعرف اين انت واليه اخرى قريبا جدا",
         [("تقريبا", "تقريباً"), ("اين", "أين"), ("انت", "أنت"),
          ("واليه", "وإليه"), ("اخرى", "أخرى"), ("قريبا", "قريباً"),
          ("جدا", "جداً")]),
        ("الناس الذي كانوا ذاهبين الى السوق",
         [("الذي", "الذين"), ("الى", "إلى")]),
        ("جلس الاثنان يتحدثون ووعدو بعضهم ان يلتقو",
         [("يتحدثون", "يتحدثان"), ("ووعدو", "ووعدوا"),
          ("ان", "أن"), ("يلتقو", "يلتقوا")]),
    ]
    for texto, esperadas in casos:
        got = marcas(texto)
        comprobar("1 · «%s…»" % texto[:28],
                  all(e in got for e in esperadas),
                  "marcas=%s" % (got,))

    print("─" * 74)
    print("  2. NO marcar: vocalització oculta i correctes")
    print("─" * 74)
    netos = [
        "كان الجو جميل والشمس تشرق من بين الغيوم.",
        "وجد مكان فارغ بجانب النافذة وجلس فيه.",
        "جاء رجل كبير في العمر وجلس بجانبه.",
        "لا أحد كان يعرف المكان بالضبط.",
        "هناك قطار آخر سوف يصل بعد نصف ساعة.",
        "كان كل واحد منهما يحكي قصص مختلفة عن حياته.",
        "وعدوا بعضهم أن يلتقوا مرة أخرى قريباً.",
        "في أحد الأيام قرر أحمد أن يذهب إلى المدينة القديمة "
        "ليزور صديقه الذي لم يره منذ سنوات طويلة.",
        "ابن الجيران اسمه إبراهيم وهو طالب في الجامعة.",
        "قال: هل تنتظر أحداً؟ أجاب أحمد: أنا أنتظر القطار.",
        "سأذهب إن تذهب معي إلى السوق غداً.",
        "الكتاب الذي قرأته والمدينة التي زرتها جميلة.",
    ]
    for texto in netos:
        got = [(e["regla"], e["palabra"])
               for e in G.gramatica_ar(texto)
               if e["reemplazo"] is not None]
        comprobar("2 · net «%s…»" % texto[:28], not got,
                  "marcas=%s" % (got,))

    print("─" * 74)
    print("  3. Diàleg: suggeriment, mai aplicat sol")
    print("─" * 74)
    e = G.gramatica_ar("سأله هل تنتظر أحداً؟ وقال هل أنت سامي؟")
    comprobar("3 · dos suggeriments de diàleg",
              len(e) == 2 and all(x["reemplazo"] is None for x in e),
              "%s" % [(x["regla"], x["palabra"]) for x in e])

    print("─" * 74)
    print("  4. Mai fals net: detecció d'alfabet i avís honest")
    print("─" * 74)
    arabe = ("في احد الايام قرر احمد ان يذهب الى المدينة القديمة "
             "لكي يزور صديقه الذي لم يراه منذ سنوات طويله.")
    comprobar("4 · detectar_idioma àrab",
              capa.detectar_idioma(arabe)[0] == "ar",
              "%s" % (capa.detectar_idioma(arabe),))
    for idi in (None, "ar", "es"):
        r = C.revisar(arabe, idioma=idi)
        comprobar("4 · revisar(idioma=%s) àrab amb errors i avís" % idi,
                  r["idioma"] == "ar" and len(r["errores"]) >= 7
                  and bool(r["aviso_cobertura"]),
                  "idioma=%s errores=%d" % (r["idioma"],
                                            len(r["errores"])))
    ruso = ("Привет мир, это русский текст для проверки детектора "
            "языка и алфавита, с ошибками и без них.")
    r = C.revisar(ruso)
    comprobar("4 · cirílic: 0 errors però avís honest, no castellà",
              r["idioma"] == "cyr" and r["cobertura"] == "ninguna"
              and bool(r["aviso_cobertura"]),
              "idioma=%s cobertura=%s" % (r["idioma"], r["cobertura"]))
    cita = ("El título en árabe السلام عليكم aparece una vez en el "
            "capítulo y luego sigue el texto en castellano con "
            "muchas palabras más para todos los lectores.")
    comprobar("4 · cita àrab breu no segresta el castellà",
              capa.detectar_idioma(cita)[0] == "es",
              "%s" % (capa.detectar_idioma(cita),))

    print("─" * 74)
    print("  %d OK · %d fallos" % (len(OK), len(FALLOS)))
    return 1 if FALLOS else 0


if __name__ == "__main__":
    sys.exit(main())
