#!/usr/bin/env python3
"""Batería v4.10 (editorial): tiempos verbales, escenas por categoría,
capítulos y menciones — regresiones de las pruebas con epub real
(docs/2026-12-22-PROVES-EPUB-REAL.md, puntos 2, 7 y 11).

    2. Tiempos: pretérito/condicional ya no salen a 0 por normalizar
       acentos; novela en pasado/presente/futuro y ensayo en es/ca/en;
       falsos amigos (café, dominó, corazón, casa, valor, ojo…).
    7. Escenas: categoría principal que suma ~100 % + marcas solapadas
       declaradas; el prólogo no es evidencia de explícitas/terror;
       marcas débiles no bastan; la evidencia contiene las marcas.
    11. Capítulos: 27 capítulos + prólogo + índice = 27, no 28 (es/ca/en).
    +  Menciones de personajes = recuento real, sin doble conteo.

Uso: python3 backend/pruebas_v410_editorial.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import editorial_analisis as ed  # noqa: E402

OK, FALLOS = [], []


def comprobar(nombre, ok, detalle=""):
    if ok:
        OK.append(nombre)
        print(f"    ✓ {nombre}" + (f" — {detalle}" if detalle else ""))
    else:
        FALLOS.append((nombre, detalle))
        print(f"    ✗ {nombre} — {detalle}")
    return bool(ok)


def seccion(titulo):
    print("\n" + "─" * 74)
    print("  " + titulo)
    print("─" * 74)


def totales(texto):
    return ed.analizar_linguistica(texto)["totales"]


# ── 2 · tiempos verbales ─────────────────────────────────────────────
def grupo_tiempos():
    seccion("2. Tiempos verbales es/ca/en (pretérito/condicional ≠ 0)")

    casos = {
        "es_pasado": (
            "Andrea miró la puerta y cerró la ventana. Marc llegó, "
            "sonrió y dijo que volvería. Ella pensó que lo haría "
            "mañana. Había silencio y la casa estaba quieta. Cantaba "
            "mientras caminaba. El café estaba frío y el sofá era "
            "viejo.", "es"),
        "es_presente": (
            "Andrea mira la puerta y cierra la ventana. Marc llega, "
            "sonríe y dice que vuelve mañana. Ella piensa que lo hace "
            "bien. Hay silencio y la casa está quieta. Canta mientras "
            "camina.", "es"),
        "es_futuro": (
            "Andrea mirará la puerta y cerrará la ventana. Marc "
            "llegará y dirá que volverá. Ella pensará que lo hará "
            "mañana. Cantará mientras caminará. Va a cantar y va a "
            "mirar el mar.", "es"),
        "es_ensayo": (
            "El ensayo analiza la obra y sostiene una tesis clara. El "
            "autor muestra que la memoria importa y la historia "
            "significa mucho. La novela representa una época y el "
            "texto implica una crítica.", "es"),
        "ca_passat": (
            "L'Andrea mirà la porta i tancà la finestra. En Marc "
            "arribà, somrigué i digué que tornaria. Ella pensà que ho "
            "faria demà. Hi havia silenci i la casa estava quieta. "
            "Cantava mentre caminava. Va cantar i va mirar el mar.",
            "ca"),
        "ca_present": (
            "L'Andrea mira la porta i tanca la finestra. En Marc "
            "arriba, somriu i diu que torna demà. Ella pensa que ho "
            "fa bé. Hi ha silenci i la casa està quieta. Canta mentre "
            "camina.", "ca"),
        "ca_futur": (
            "L'Andrea mirarà la porta i tancarà la finestra. En Marc "
            "arribarà i dirà que tornarà. Ella pensarà que ho farà "
            "demà. Cantarà mentre caminarà.", "ca"),
        "ca_assaig": (
            "L'assaig analitza l'obra i sosté una tesi clara. L'autor "
            "mostra que la memòria importa i la història significa "
            "molt. La novel·la representa una època i el text implica "
            "una crítica.", "ca"),
        "en_past": (
            "Andrea looked at the door and closed the window. Marc "
            "arrived, smiled and said that he would return. She "
            "thought that she would do it tomorrow. There was silence "
            "and the house was quiet. She sang while she walked.",
            "en"),
        "en_present": (
            "Andrea looks at the door and closes the window. Marc "
            "arrives, smiles and says that he returns tomorrow. She "
            "thinks that she does it well. She sings while she walks.",
            "en"),
        "en_future": (
            "Andrea will look at the door and will close the window. "
            "Marc will arrive and will say that he will return. She "
            "would sing if she could.", "en"),
    }
    for nombre, (texto, idioma) in casos.items():
        tot = totales(texto)
        comprobar(f"{nombre}: idioma {idioma}",
                  tot["idioma"] == idioma, str(tot["idioma"]))
        pasado = tot["pretérito"] + tot["imperfecto"] + tot["perfecto"]
        if nombre.endswith(("pasado", "passat", "past")):
            comprobar(f"{nombre}: pasado domina y condicional > 0",
                      pasado >= 8 and tot["condicional"] >= 1
                      and tot["presente"] == 0,
                      f"pret {tot['pretérito']} imp {tot['imperfecto']} "
                      f"cond {tot['condicional']} pres {tot['presente']}")
        elif nombre.endswith(("presente", "present", "ensayo",
                              "assaig")):
            comprobar(f"{nombre}: presente domina, pasado 0",
                      tot["presente"] >= 6 and pasado == 0,
                      f"pres {tot['presente']} pasado {pasado}")
        elif nombre.endswith(("futuro", "futur", "future")):
            comprobar(f"{nombre}: futuro domina",
                      tot["futuro"] >= 5 and pasado == 0,
                      f"fut {tot['futuro']} cond {tot['condicional']}")

    # formas sueltas: acento que distingue tiempo
    sueltas = [
        ("miró", "es", "preterito"), ("miro", "es", "presente"),
        ("cantaría", "es", "condicional"), ("cantará", "es", "futuro"),
        ("cantaba", "es", "imperfecto"), ("había", "es", "imperfecto"),
        ("estaba", "es", "imperfecto"), ("dijo", "es", "preterito"),
        ("mirà", "ca", "preterito"), ("mira", "ca", "presente"),
        ("cantaria", "ca", "condicional"), ("cantarà", "ca", "futuro"),
        ("cantava", "ca", "imperfecto"), ("havia", "ca", "imperfecto"),
        ("estava", "ca", "imperfecto"), ("digué", "ca", "preterito"),
        ("llegeix", "ca", "presente"), ("llegia", "ca", "imperfecto"),
        ("walked", "en", "preterito"), ("walks", "en", "presente"),
        ("will", "en", "futuro"), ("would", "en", "condicional"),
        ("went", "en", "preterito"),
    ]
    mal = [(w, ed.tiempo_verbal(w, i)) for w, i, esperado in sueltas
           if ed.tiempo_verbal(w, i) != esperado]
    comprobar("formas sueltas es/ca/en con su tiempo", not mal, str(mal))

    # falsos amigos: sustantivos en -ó/-é/-í/-á/-ú, -ía y raíces cortas
    falsos = ["café", "sofá", "corazón", "canción", "camión", "avión",
              "inglés", "interés", "después", "también", "papá",
              "dominó", "champú", "menú", "policía", "alegría",
              "panadería", "casa", "calle", "cama", "campo", "sala",
              "tema", "amor", "amigo", "valor", "ojo", "oreja",
              "letra", "lejos", "humano", "entrada", "salida",
              "mirada", "cafè", "cor", "cançó", "camió", "avió",
              "anglès", "interès", "després", "també", "policia",
              "alegria", "carrer", "ull", "orella", "lletra", "lluny",
              "humà", "thing", "king", "red", "books"]
    mal = [w for w in falsos if ed.tiempo_verbal(w) is not None
           or ed.clase_verbal(w) is not None]
    comprobar("falsos amigos no son verbos ni clase verbal", not mal,
              str(mal))

    # raíces cortas solo con desinencia válida
    comprobar("cae/cayó/caía son movimiento, casa/calle no",
              ed.clase_verbal("cayó", "es") == "movimiento"
              and ed.clase_verbal("cae", "es") == "movimiento"
              and ed.clase_verbal("casa", "es") is None
              and ed.clase_verbal("calle", "es") is None)
    comprobar("vio/veía percepción, valor/ventana no",
              ed.clase_verbal("vio", "es") == "percepcion"
              and ed.clase_verbal("veía", "es") == "percepcion"
              and ed.clase_verbal("valor", "es") is None
              and ed.clase_verbal("ventana", "es") is None)
    comprobar("oyó/oía percepción, ojo/oreja no",
              ed.clase_verbal("oyó", "es") == "percepcion"
              and ed.clase_verbal("ojo", "es") is None
              and ed.clase_verbal("oreja", "es") is None)
    comprobar("lee/leía comunicación, letra/lejos no",
              ed.clase_verbal("lee", "es") == "comunicacion"
              and ed.clase_verbal("leía", "es") == "comunicacion"
              and ed.clase_verbal("letra", "es") is None
              and ed.clase_verbal("lejos", "es") is None)
    comprobar("ama/amaba afecto, amor/amigo no",
              ed.clase_verbal("amaba", "es") == "afecto"
              and ed.clase_verbal("amor", "es") is None
              and ed.clase_verbal("amigo", "es") is None)

    # presente no residual: participio/infinitivo aparte
    tot = totales("Andrea ha cantado y ha mirado el mar. Quiere cantar "
                  "y mirar otra vez.")
    comprobar("perfecto y infinitivo no se publican como presente",
              tot["perfecto"] == 2 and tot["infinitivo"] == 2
              and tot["presente"] == 1,
              f"perf {tot['perfecto']} inf {tot['infinitivo']} "
              f"pres {tot['presente']}")
    comprobar("criterio de tiempos declarado en los totales",
              "presente no residual" in tot["criterio_tiempos"])


# ── 7 · escenas por categoría ────────────────────────────────────────
def grupo_escenas():
    seccion("7. Escenas: principal ~100 % + marcas solapadas")

    cap = lambda n, txt: f"\n\nCapítulo {n}\n\n" + txt  # noqa: E731
    texto = (
        "Prólogo\n\n"
        + "El sexo y el terror y la sangre del prólogo no cuentan. " * 10
        + cap(1, "Andrea besó a Marc y lo abrazó con amor. Ella "
                 "acarició su cara y él la besó otra vez con ternura "
                 "y pasión. " * 6)
        + cap(2, "El terror crecía en la oscuridad. La sangre "
                 "manchaba el suelo y una amenaza resonaba en la "
                 "casa. El miedo y el pánico temblaban en cada "
                 "rincón con horror. " * 6)
        + cap(3, "—Ven aquí ahora mismo —dijo Andrea. —No quiero ir "
                 "—respondió Marc. —Pues ven de una vez —insistió "
                 "ella. —Vale, voy ahora —contestó él. " * 6)
        + cap(4, "Andrea corrió hacia la puerta, saltó la valla, "
                 "cruzó la calle y escapó del hombre que la "
                 "perseguía. Marc entró corriendo, empujó la mesa y "
                 "salió por la ventana. " * 6)
        + cap(5, "Andrea miró el mar, observó las barcas, escuchó "
                 "las gaviotas y contempló la luz de la tarde. Vio "
                 "el faro, oyó el viento y sintió la sal en la "
                 "piel. " * 6)
        + cap(6, "Andrea preparó café en la cocina y habló del "
                 "trabajo con Laura durante la mañana tranquila del "
                 "martes en la oficina del pueblo. " * 6))
    cats = ed.escenas_por_categoria(texto)
    suma = sum(v["porcentaje"] for v in cats.values())
    comprobar("los porcentajes principales suman ~100 %",
              99.0 <= suma <= 101.0, f"{suma:.2f} %")
    comprobar("cada escena tiene una sola categoría principal",
              sum(v["numero_escenas"] for v in cats.values())
              == len(ed.escenas(texto, ed.capitulos(texto))),
              f"{sum(v['numero_escenas'] for v in cats.values())} "
              f"principales")
    comprobar("solapamiento y definición declarados en cada categoría",
              all(v["solapamiento"] and "con marca" in v["definicion"]
                  and "no suman 100" in v["definicion"]
                  for v in cats.values()))
    comprobar("campos de marca presentes (escenas_con_marca…)",
              all({"escenas_con_marca", "palabras_con_marca",
                   "porcentaje_con_marca", "marcas_evidencia",
                   "capitulo_evidencia"} <= set(v)
                  for v in cats.values()))
    comprobar("el prólogo no es evidencia de explícitas ni de terror",
              cats["explicitas"]["escenas_con_marca"] == 0
              and cats["terror"]["capitulo_evidencia"] == "2",
              f"explícitas marca {cats['explicitas']['escenas_con_marca']}"
              f", terror cap {cats['terror']['capitulo_evidencia']}")
    comprobar("románticas: principal y evidencia con marcas",
              cats["romanticas"]["numero_escenas"] == 1
              and cats["romanticas"]["marcas_evidencia"]
              and any(m.lower() in cats["romanticas"]["evidencia"].lower()
                      for m in cats["romanticas"]["marcas_evidencia"]),
              cats["romanticas"]["evidencia"][:70])
    comprobar("diálogo/acción/descripción con su escena principal",
              cats["dialogo"]["numero_escenas"] == 1
              and cats["accion"]["numero_escenas"] == 1
              and cats["descripcion"]["numero_escenas"] == 1,
              ", ".join(f"{k} {cats[k]['numero_escenas']}"
                        for k in ("dialogo", "accion", "descripcion")))

    # marcas débiles / mención suelta no bastan
    debil = (
        "Prólogo\n\n"
        + "El cuerpo y la piel y el deseo y el corazón latían en la "
          "oscuridad de la casa. El sexo y el miedo aparecían una "
          "vez. " * 10
        + cap(1, "Andrea preparó café y habló con Laura sobre el "
                 "trabajo del día en la oficina del pueblo durante "
                 "la mañana. " * 20))
    cats = ed.escenas_por_categoria(debil)
    comprobar("prólogo débil no crea explícitas/terror/románticas",
              cats["explicitas"]["escenas_con_marca"] == 0
              and cats["terror"]["escenas_con_marca"] == 0
              and cats["romanticas"]["escenas_con_marca"] == 0
              and cats["otras"]["porcentaje"] == 100.0,
              f"otras {cats['otras']['porcentaje']} %")

    suelta = (
        "Capítulo 1\n\nAndrea mencionó el sexo una sola vez en una "
        "conversación normal sobre el trabajo y la casa del pueblo "
        "durante la mañana tranquila del martes con Laura y Marc en "
        "la cocina de la casa grande del barrio viejo de la ciudad. "
        + "Hablaron del tiempo, del mercado, de la escuela y de los "
          "planes del verano con calma y sin prisa alguna. " * 8)
    cats = ed.escenas_por_categoria(suelta)
    comprobar("una mención suelta de «sexo» no es escena explícita",
              cats["explicitas"]["escenas_con_marca"] == 0
              and cats["explicitas"]["evidencia"] == "")

    fuerte = (
        "Capítulo 1\n\n"
        + "Ella estaba desnuda y el sexo era explícito, con un "
          "orgasmo tras otro y el cuerpo erótico excitado. " * 5
        + cap(2, "La risa estalló en la cocina. Era una broma "
                 "graciosa y todos soltaron una carcajada. El "
                 "chiste hizo reír a Marc y sonreír a Laura. " * 5)
        + cap(3, "Andrea pensó en el pasado y recordó la promesa. "
                 "Imaginó otro futuro, dudó de todo y comprendió que "
                 "debía decidir. Reflexionó en silencio y consideró "
                 "cada opción. " * 5))
    cats = ed.escenas_por_categoria(fuerte)
    comprobar("explícita/humor/reflexión fuertes sí se detectan",
              cats["explicitas"]["numero_escenas"] == 1
              and cats["humor"]["numero_escenas"] == 1
              and cats["reflexion"]["numero_escenas"] == 1,
              ", ".join(f"{k} {cats[k]['numero_escenas']}"
                        for k in ("explicitas", "humor", "reflexion")))
    comprobar("la evidencia explícita contiene sus marcas",
              bool(cats["explicitas"]["marcas_evidencia"])
              and all(m.lower() in cats["explicitas"]["evidencia"].lower()
                      for m in cats["explicitas"]["marcas_evidencia"]),
              str(cats["explicitas"]["marcas_evidencia"]))


# ── 11 · capítulos ───────────────────────────────────────────────────
def grupo_capitulos():
    seccion("11. Capítulos: prólogo/índice no son capítulo (27, no 28)")

    partes = ["Índice\n\n1. Uno · pág. 7\n2. Dos · pág. 20\n\n"
              "Prólogo\n\n"
              + "Texto del prólogo con una historia breve. " * 30]
    for i in range(1, 28):
        partes.append(f"\n\nCapítulo {i}\n\n"
                      + "Andrea caminaba por la casa y miraba el mar "
                        "con calma. " * 20)
    partes.append("\n\nEpílogo\n\n" + "Texto del epílogo final. " * 30)
    partes.append("\n\nAgradecimientos\n\n" + "Gracias a todas. " * 30)
    texto = "".join(partes)
    caps = ed.capitulos(texto)
    comprobar("27 capítulos + prólogo + índice + epílogo = 27",
              len(caps) == 27
              and [c["numero"] for c in caps[:3]] == ["1", "2", "3"],
              f"{len(caps)} capítulos")
    secs = [c for c in ed.secciones(texto) if not c["es_capitulo"]]
    comprobar("secciones no capítulo declaradas con subtipo",
              [c["subtipo"] for c in secs]
              == ["indice", "prólogo", "epílogo", "agradecimientos"],
              str([c["subtipo"] for c in secs]))
    mem = ed.memoria_narrativa(texto)
    comprobar("memoria: total_capitulos 27 y secciones aparte",
              mem["documento"]["total_capitulos"] == 27
              and mem["documento"]["total_secciones_no_capitulo"] == 4,
              f"{mem['documento']['total_capitulos']} caps, "
              f"{mem['documento']['total_secciones_no_capitulo']} "
              f"secciones")
    comprobar("las escenas salen solo de capítulos",
              all(s["capitulo"] is not None
                  for s in ed.escenas(texto, caps)))

    for nombre, txt, esperado in [
            ("ca", "Índex\n\n1. Un · pàg. 7\n\nPròleg\n\n"
                   + "Text del pròleg amb una història breu. " * 30
                   + "\n\nCapítol 1\n\n"
                   + "L'Andrea caminava per la casa i mirava el "
                     "mar. " * 20
                   + "\n\nCapítol 2\n\n"
                   + "En Marc parlava amb la Laura a la cuina. " * 20
                   + "\n\nEpíleg\n\n" + "Text final. " * 30, 2),
            ("en", "Contents\n\n1. One .... 7\n\nPrologue\n\n"
                   + "Prologue text with a short story. " * 30
                   + "\n\nChapter 1\n\n"
                   + "Andrea walked through the house and looked at "
                     "the sea. " * 20
                   + "\n\nChapter 2\n\n"
                   + "Marc talked with Laura in the kitchen. " * 20
                   + "\n\nEpilogue\n\n" + "Final text. " * 30, 2),
            ("numerado", "Índice\n\n1. El calor\n2. La casa\n"
                         "3. El mar\n\n1. El calor\n\n"
                         + "Andrea caminaba por la casa y miraba el "
                           "mar con calma. " * 20
                         + "\n\n2. La casa\n\n"
                         + "Marc hablaba con Laura en la cocina de "
                           "la casa. " * 20
                         + "\n\n3. El mar\n\n"
                         + "Clara miraba el mar y pensaba en el "
                           "verano. " * 20, 3)]:
        caps = ed.capitulos(txt)
        comprobar(f"capítulos {nombre}: {esperado} (índice fuera)",
                  len(caps) == esperado,
                  str([(c["numero"], c["titulo"]) for c in caps]))


# ── menciones ────────────────────────────────────────────────────────
def grupo_menciones():
    seccion("Menciones de personajes = recuento real")
    texto = ("Prólogo\n\nAndrea y Laura en el prólogo. Andrea otra "
             "vez.\n\nCapítulo 1\n\n"
             + "Andrea miró a Laura. Laura sonrió a Andrea. —Ven "
               "—dijo Andrea. —Voy —respondió Laura. Andrea "
               "caminaba y Laura corría. " * 5)
    pers = {p["nombre"]: p
            for p in ed.capa_personajes(texto)["personajes"]}
    comprobar("Andrea/Laura cuadran con el recuento del texto",
              pers.get("Andrea", {}).get("menciones_total")
              == texto.count("Andrea")
              and pers.get("Laura", {}).get("menciones_total")
              == texto.count("Laura"),
              f"Andrea {pers.get('Andrea', {}).get('menciones_total')}"
              f"/{texto.count('Andrea')}, Laura "
              f"{pers.get('Laura', {}).get('menciones_total')}"
              f"/{texto.count('Laura')}")
    andrea = pers.get("Andrea", {})
    comprobar("por_capitulo + fuera_capitulos = total",
              andrea.get("menciones_en_capitulos", 0)
              + andrea.get("menciones_fuera_capitulos", 0)
              == andrea.get("menciones_total")
              and andrea.get("menciones_fuera_capitulos") == 2,
              f"en {andrea.get('menciones_en_capitulos')}, fuera "
              f"{andrea.get('menciones_fuera_capitulos')}")
    comprobar("criterio de menciones declarado",
              "sin doble conteo" in andrea.get("criterio_menciones", ""))


def main():
    print("  ═══ EDITORIAL v4.10 · tiempos, escenas, capítulos ═══")
    grupo_tiempos()
    grupo_escenas()
    grupo_capitulos()
    grupo_menciones()
    seccion("Resultado")
    print(f"  Pasadas: {len(OK)}   Fallidas: {len(FALLOS)}")
    for nombre, detalle in FALLOS:
        print(f"    ✗ {nombre} — {detalle}")
    return 1 if FALLOS else 0


if __name__ == "__main__":
    sys.exit(main())
