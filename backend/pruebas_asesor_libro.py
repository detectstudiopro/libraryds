#!/usr/bin/env python3
"""Proves de la Fase 4: assessor personal del llibre (motor local).

Errors plantats en català, castellà i anglès; flashback/somni/carta NO
marcats com a error; decisió intencional silenciada en reanalitzar;
totes les proves exactes texto[inicio:fin] == fragmento.
Sense proveïdor extern, sense tocar producció ni el Mac d'Albert.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import asesor_libro as asesor  # noqa: E402

OK, FALLOS = [], []


def comprobar(nombre, condicion, detalle=""):
    if condicion:
        OK.append(nombre)
        print("  ✓ %s" % nombre)
    else:
        FALLOS.append((nombre, detalle))
        print("  ✗ %s%s" % (nombre, " — " + str(detalle)[:400] if detalle else ""))


def caps(*textos):
    return [{"id": "cap%d" % (i + 1), "titulo": "Capítol %d" % (i + 1),
             "texto": t} for i, t in enumerate(textos)]


def pruebas_exactas(resultado, capitulos):
    for aviso in resultado["avisos"] + resultado["recursos"]:
        for p in aviso["pruebas"]:
            texto = capitulos[p["capitulo_indice"]]["texto"]
            if texto[p["inicio"]:p["fin"]] != p["fragmento"]:
                return False
    return True


def de_categoria(resultado, categoria):
    return [a for a in resultado["avisos"] if a["categoria"] == categoria]


# ── Català: edat plantada ─────────────────────────────────────────────
def pruebas_ca_edad():
    print("\n═ Català: edat que canvia sense pas de temps")
    capitulos = caps(
        "L'Andrea, de 19 anys, va arribar a Girona quan encara era fosc. "
        "Andrea va mirar el riu i va pensar en la Clara. La Clara va dir "
        "que no tenia por, però Andrea sabia que la Clara mentia una mica.",
        "L'endemà, Andrea tenia 24 anys i va tornar al mercat amb la Clara. "
        "Clara va riure i Andrea va guardar la carta a la butxaca mentre "
        "Girona despertava amb olor de pa calent i de pluja recent.",
    )
    r = asesor.analizar_libro(capitulos, idioma="ca")
    edad = [a for a in r["avisos"] if "19" in a["que_pasa"]
            and "24" in a["que_pasa"]]
    comprobar("ca: edat 19→24 sense pas declarat detectada", len(edad) == 1,
              [a["que_pasa"] for a in r["avisos"]])
    if edad:
        a = edad[0]
        comprobar("ca: severitat i interpretació d'error probable",
                  a["interpretacion"] == "error_probable"
                  and a["severidad"] in ("critica", "moderada"), a)
        comprobar("ca: correcció exacta substitueix 24 per 19",
                  a["correccion"]["texto_propuesto"].startswith("19")
                  and a["correccion"]["donde"]["fragmento_original"]
                  .startswith("24"), a["correccion"])
        texto2 = capitulos[1]["texto"]
        corregido = asesor.aplicar_correccion_texto(texto2, a["correccion"])
        comprobar("ca: aplicar la correcció canvia només l'edat",
                  "tenia 19 anys" in corregido
                  and "24 anys" not in corregido, corregido)
        try:
            asesor.aplicar_correccion_texto("Text canviat del tot.",
                                            a["correccion"])
            comprobar("ca: àncora trencada no s'aplica a cegues", False)
        except ValueError:
            comprobar("ca: àncora trencada no s'aplica a cegues", True)
    comprobar("ca: totes les proves exactes",
              pruebas_exactas(r, capitulos))
    comprobar("ca: resultat JSON-serialitzable",
              bool(json.dumps(r, ensure_ascii=False)))

    # Amb pas de temps declarat, no hi ha avís d'edat.
    capitulos_ok = caps(
        capitulos[0]["texto"],
        "Cinc anys després, Andrea tenia 24 anys i va tornar al mercat "
        "amb la Clara. Clara va riure i Andrea va guardar la carta.",
    )
    r2 = asesor.analizar_libro(capitulos_ok, idioma="ca")
    comprobar("ca: «cinc anys després» explica 19→24, sense avís",
              not [a for a in r2["avisos"] if "24" in a["que_pasa"]],
              [a["que_pasa"] for a in r2["avisos"]])

    # Edat menor en flashback: recurs, no error.
    capitulos_fb = caps(
        "Andrea tenia 24 anys i vivia a Girona amb la Clara. Andrea va "
        "mirar el riu i va pensar que tot havia començat molt abans.",
        "Feia anys, quan Andrea tenia 19 anys, recordava la primera "
        "vegada que va veure la Clara al mercat de Girona, amb olor de pa.",
    )
    r3 = asesor.analizar_libro(capitulos_fb, idioma="ca")
    comprobar("ca: edat menor en flashback NO és error",
              not [a for a in r3["avisos"] if "19" in a["que_pasa"]],
              [a["que_pasa"] for a in r3["avisos"]])
    comprobar("ca: flashback d'edat registrat com a recurs",
              any(x["tipo"] == "flashback" for x in r3["recursos"]),
              r3["recursos"])


# ── Català: grup, dos llocs, objecte ──────────────────────────────────
def pruebas_ca_continuidad():
    print("\n═ Català: recompte de grup, dos llocs, objecte")
    capitulos = caps(
        "Els quatre amics —Marc, Clara i Joan— van entrar a la casa de "
        "Girona quan ja era fosc. Marc va mirar la Clara i Joan va riure.",
    )
    r = asesor.analizar_libro(capitulos, idioma="ca")
    grupo = [a for a in r["avisos"] if "quatre" in a["que_pasa"]]
    comprobar("ca: «els quatre» amb 3 noms detectat", len(grupo) == 1,
              [a["que_pasa"] for a in r["avisos"]])
    if grupo:
        comprobar("ca: correcció del recompte proposa «tres»",
                  grupo[0]["correccion"]["texto_propuesto"] == "tres",
                  grupo[0]["correccion"])
    comprobar("ca: proves del grup exactes", pruebas_exactas(r, capitulos))

    capitulos = caps(
        "Marc era a Girona i, al mateix temps, Marc també era a Barcelona "
        "amb la Clara. Ningú no ho entenia i tothom mirava el rellotge.",
    )
    r = asesor.analizar_libro(capitulos, idioma="ca")
    comprobar("ca: personatge en dos llocs alhora detectat",
              any("Girona" in a["que_pasa"] and "Barcelona" in a["que_pasa"]
                  for a in r["avisos"]),
              [a["que_pasa"] for a in r["avisos"]])
    comprobar("ca: dos llocs, proves exactes", pruebas_exactas(r, capitulos))

    capitulos = caps(
        "La clau era de Marc i ningú més no la tocava mai. Marc la "
        "guardava a la butxaca i la Clara ho sabia perfectament bé.",
        "Aquella nit, la clau era de Clara i ella la va amagar al calaix "
        "sense dir res a ningú de la casa de Girona, com si fos seva.",
    )
    r = asesor.analizar_libro(capitulos, idioma="ca")
    comprobar("ca: objecte que canvia de propietari sense entrega",
              any("clau" in a["que_pasa"] for a in r["avisos"]),
              [a["que_pasa"] for a in r["avisos"]])
    capitulos_ok = caps(
        capitulos[0]["texto"],
        "Marc va donar la clau a la Clara davant de tothom. Després, "
        "la clau era de Clara i ella la va amagar al calaix de Girona.",
    )
    r2 = asesor.analizar_libro(capitulos_ok, idioma="ca")
    comprobar("ca: entrega explicada, sense avís d'objecte",
              not [a for a in r2["avisos"] if "clau" in a["que_pasa"]],
              [a["que_pasa"] for a in r2["avisos"]])


# ── Castellà: variant de nom, naixement, dates ────────────────────────
def pruebas_es():
    print("\n═ Castellà: variant de nom i dates contradictòries")
    capitulos = caps(
        "Katarina llegó a la estación y Katarina miró el reloj. Clara "
        "esperaba a Katarina con una carta en la mano y mucho frío. "
        "Katarina sonrió y Clara abrazó a Katarina sin decir nada.",
        "Al día siguiente, Katerina volvió a la estación con Clara. "
        "Clara pensó que todo seguía igual que la noche anterior.",
    )
    r = asesor.analizar_libro(capitulos, idioma="es")
    nombres = de_categoria(r, "nombres")
    comprobar("es: Katarina/Katerina detectat com a variant",
              len(nombres) == 1
              and nombres[0]["correccion"]["texto_propuesto"] == "Katarina",
              [a["que_pasa"] for a in r["avisos"]])
    comprobar("es: proves exactes", pruebas_exactas(r, capitulos))

    capitulos = caps(
        "Marc nació el 3 de mayo de 1990 en Girona, según contaba su "
        "madre siempre que Clara preguntaba por la familia de Marc.",
        "Muchos años después, Clara leyó que Marc había nacido el "
        "5 de mayo de 1990 y no entendió qué fecha era la verdadera.",
    )
    r = asesor.analizar_libro(capitulos, idioma="es")
    comprobar("es: dues dates de naixement detectades",
              any(a["categoria"] == "fechas" and a["severidad"] == "critica"
                  for a in r["avisos"]),
              [a["que_pasa"] for a in r["avisos"]])
    comprobar("es: proves de dates exactes", pruebas_exactas(r, capitulos))

    capitulos = caps(
        "Todo ocurrió el lunes 12 de marzo de 2024 en Girona. Clara "
        "llegó temprano y Marc miró el río sin decir una palabra más.",
    )
    r = asesor.analizar_libro(capitulos, idioma="es")
    comprobar("es: dilluns que no quadra amb la data (era dimarts)",
              any(a["categoria"] == "fechas" for a in r["avisos"]),
              [a["que_pasa"] for a in r["avisos"]])
    capitulos_ok = caps(
        "Todo ocurrió el martes 12 de marzo de 2024 en Girona. Clara "
        "llegó temprano y Marc miró el río sin decir una palabra más.",
    )
    r2 = asesor.analizar_libro(capitulos_ok, idioma="es")
    comprobar("es: data correcta sense avís de dates",
              not de_categoria(r2, "fechas"),
              [a["que_pasa"] for a in r2["avisos"]])

    capitulos = caps(
        "La fiesta sería el 31 de febrero de 2024 en la casa de Clara, "
        "y Marc pensó que aquella fecha sonaba rara desde el principio.",
    )
    r = asesor.analizar_libro(capitulos, idioma="es")
    comprobar("es: 31 de febrer, data inexistent detectada",
              any(a["categoria"] == "fechas" for a in r["avisos"]),
              [a["que_pasa"] for a in r["avisos"]])


# ── Anglès: edat, grup, objecte-lloc ──────────────────────────────────
def pruebas_en():
    print("\n═ Anglès: edat, recompte i objecte")
    capitulos = caps(
        "Andrea was 19 years old when she arrived in Girona. Andrea "
        "looked at the river and Clara waited for Andrea near the market.",
        "The next morning Andrea was 24 years old and Clara laughed. "
        "Andrea kept the letter and Clara walked beside Andrea slowly.",
    )
    r = asesor.analizar_libro(capitulos, idioma="en")
    comprobar("en: edat 19→24 sense pas declarat detectada",
              any("19" in a["que_pasa"] and "24" in a["que_pasa"]
                  for a in r["avisos"]),
              [a["que_pasa"] for a in r["avisos"]])
    comprobar("en: proves exactes", pruebas_exactas(r, capitulos))

    capitulos = caps(
        "The four friends —Marc, Clara and Joan— entered the house in "
        "Girona after dark. Marc looked at Clara and Joan laughed aloud.",
    )
    r = asesor.analizar_libro(capitulos, idioma="en")
    grupo = [a for a in r["avisos"] if "four" in a["que_pasa"]]
    comprobar("en: «the four» amb 3 noms detectat", len(grupo) == 1,
              [a["que_pasa"] for a in r["avisos"]])
    if grupo:
        comprobar("en: correcció proposa «three»",
                  grupo[0]["correccion"]["texto_propuesto"] == "three",
                  grupo[0]["correccion"])

    capitulos = caps(
        "The key was in Girona and nobody touched it. Clara knew the "
        "key was there and Marc never asked about it at all that week.",
        "That night the key was in Barcelona, hidden in a drawer. "
        "Clara said nothing and Marc looked at the empty table silently.",
    )
    r = asesor.analizar_libro(capitulos, idioma="en")
    comprobar("en: objecte que canvia de lloc sense explicació",
              any("key" in a["que_pasa"] for a in r["avisos"]),
              [a["que_pasa"] for a in r["avisos"]])


# ── Veu/persona/temps ─────────────────────────────────────────────────
PRESENTE_CA = (
    "La Clara camina pel mercat i mira les parades. Clara riu i pensa "
    "que el dia és clar. Ella entra a la botiga, obre la porta i saluda. "
    "La Clara torna al carrer, seu al banc i espera. Ella somriu, "
    "respira a fons i mira el riu mentre Girona desperta a poc a poc."
)
PASADO_CA = (
    "La Clara caminava pel mercat i mirava les parades. Clara reia i "
    "pensava que el dia era clar. Ella entrava a la botiga, obria la "
    "porta i saludava. La Clara tornava al carrer, seia al banc i "
    "esperava. Ella somreia, respirava a fons i mirava el riu."
)


def pruebas_voz():
    print("\n═ Veu, persona i temps verbal")
    v = asesor.voz_capitulo(PRESENTE_CA, "ca")
    comprobar("ca: present dominant amb recompte",
              v["tiempo"] == "presente"
              and v["conteo"]["presente"] > v["conteo"]["pasado"], v)
    v = asesor.voz_capitulo(PASADO_CA, "ca")
    comprobar("ca: passat dominant amb recompte",
              v["tiempo"] == "pasado"
              and v["conteo"]["pasado"] > v["conteo"]["presente"], v)

    # Canvi present→passat SENSE senyal: avís de possible error.
    capitulos = caps(PRESENTE_CA, PASADO_CA)
    r = asesor.analizar_libro(capitulos, idioma="ca")
    voz = de_categoria(r, "voz")
    comprobar("ca: canvi de temps sense senyal avisat com a possible error",
              len(voz) >= 1
              and all(a["interpretacion"] == "posible_error" for a in voz),
              [a["que_pasa"] for a in r["avisos"]])
    comprobar("ca: proves de veu exactes", pruebas_exactas(r, capitulos))
    comprobar("ca: voz_por_capitulo amb persona/temps i recompte",
              len(r["voz_por_capitulo"]) == 2
              and r["voz_por_capitulo"][0]["tiempo"] == "presente"
              and r["voz_por_capitulo"][1]["tiempo"] == "pasado"
              and "conteo" in r["voz_por_capitulo"][0],
              r["voz_por_capitulo"])

    # El mateix canvi AMB senyal de flashback: recurs vàlid, NO error.
    capitulos_fb = caps(
        PRESENTE_CA,
        "Feia anys, la Clara recordava aquell mercat. " + PASADO_CA)
    r = asesor.analizar_libro(capitulos_fb, idioma="ca")
    comprobar("ca: flashback amb senyal NO marcat com a error",
              not de_categoria(r, "voz"),
              [a["que_pasa"] for a in r["avisos"]])
    comprobar("ca: flashback explicat com a recurs vàlid",
              any(x["tipo"] == "flashback" for x in r["recursos"]),
              r["recursos"])

    # Somni en anglès: recurs, no error.
    presente_en = (
        "Clara walks through the market and looks at the stalls. She "
        "laughs and thinks the day is bright. Clara enters the shop, "
        "opens the door and smiles. She returns to the street, sits "
        "on the bench and waits. Clara breathes slowly and watches "
        "the river while the town wakes around her quietly today.")
    pasado_en = (
        "Clara walked through the market and looked at the stalls. She "
        "laughed and thought the day was bright. Clara entered the "
        "shop, opened the door and smiled. She returned to the street, "
        "sat on the bench and waited. Clara breathed slowly and "
        "watched the river while the town woke around her quietly.")
    capitulos = caps(presente_en, "In the dream, " + pasado_en)
    r = asesor.analizar_libro(capitulos, idioma="en")
    comprobar("en: somni amb senyal NO marcat com a error",
              not de_categoria(r, "voz"),
              [a["que_pasa"] for a in r["avisos"]])
    comprobar("en: somni registrat com a recurs",
              any(x["tipo"] == "somni" for x in r["recursos"]),
              r["recursos"])
    capitulos = caps(presente_en, pasado_en)
    r = asesor.analizar_libro(capitulos, idioma="en")
    comprobar("en: canvi de temps sense senyal avisat",
              len(de_categoria(r, "voz")) >= 1,
              [a["que_pasa"] for a in r["avisos"]])

    # Carta en castellà: primera persona amb senyal, recurs.
    tercera_es = (
        "Clara caminaba por el mercado y miraba los puestos. Ella reía "
        "y pensaba que el día era claro. Clara entraba en la tienda, "
        "abría la puerta y saludaba. Ella volvía a la calle, se sentaba "
        "y esperaba. Clara sonreía, respiraba hondo y miraba el río "
        "mientras Girona despertaba poco a poco aquella mañana fría.")
    carta_es = (
        "Querida Clara: yo camino por el mercado y miro los puestos. "
        "Yo río y pienso que el día es claro. Yo entro en la tienda, "
        "abro la puerta y saludo. Yo vuelvo a la calle y espero. Mi "
        "carta es corta porque yo escribo deprisa y pienso en ti.")
    capitulos = caps(tercera_es, carta_es)
    r = asesor.analizar_libro(capitulos, idioma="es")
    comprobar("es: carta en primera persona NO marcada com a error",
              not de_categoria(r, "voz"),
              [a["que_pasa"] for a in r["avisos"]])
    comprobar("es: carta registrada com a recurs",
              any(x["tipo"] == "carta" for x in r["recursos"]),
              r["recursos"])


def pruebas_voz_interna_y_edad_palabras():
    print("\n═ Veu dins del capítol i edat en paraules")
    capitulos = caps(PRESENTE_CA + "\n\n" + PASADO_CA)
    r = asesor.analizar_libro(capitulos, idioma="ca")
    comprobar("ca: canvi de temps dins del capítol sense senyal avisat",
              len(de_categoria(r, "voz")) >= 1,
              [a["que_pasa"] for a in r["avisos"]])
    capitulos = caps(PRESENTE_CA + "\n\nFeia anys, recordava aquell "
                     "mercat.\n\n" + PASADO_CA)
    r = asesor.analizar_libro(capitulos, idioma="ca")
    comprobar("ca: flashback dins del capítol NO és error",
              not de_categoria(r, "voz"),
              [a["que_pasa"] for a in r["avisos"]])

    capitulos = caps(
        "Andrea tenía diecinueve años cuando llegó a Girona. Andrea "
        "miró el río y Clara esperaba a Andrea junto al mercado viejo.",
        "Al día siguiente Andrea tenía veinticuatro años, según Clara. "
        "Clara rio y Andrea guardó la carta en el bolsillo del abrigo.",
    )
    r = asesor.analizar_libro(capitulos, idioma="es")
    comprobar("es: edat en paraules diecinueve→veinticuatro detectada",
              any("19" in a["que_pasa"] and "24" in a["que_pasa"]
                  for a in r["avisos"]),
              [a["que_pasa"] for a in r["avisos"]])


# ── Fil obert: personatge que desapareix ──────────────────────────────
def pruebas_desaparece():
    print("\n═ Fils: personatge que desapareix molts capítols")
    con_joan = ("Joan va arribar a Girona amb la Clara. Clara va mirar "
                "en Joan i Joan va riure. Joan va guardar la carta i la "
                "Clara va pensar que Joan tornaria l'endemà al mercat.")
    sin_joan = ("La Clara va caminar pel mercat de Girona i va mirar el "
                "riu. Clara va pensar en la carta i va tornar a casa "
                "mentre el dia s'acabava a poc a poc sobre la ciutat.")
    capitulos = caps(con_joan, con_joan, *([sin_joan] * 8))
    r = asesor.analizar_libro(
        capitulos, idioma="ca",
        entidades={"personajes": ["Joan", "Clara"], "lugares": ["Girona"]})
    fils = de_categoria(r, "fils")
    comprobar("ca: Joan desapareix 8 capítols, avís menor de fil",
              len(fils) == 1 and fils[0]["severidad"] == "menor"
              and "Joan" in fils[0]["que_pasa"],
              [a["que_pasa"] for a in r["avisos"]])
    comprobar("ca: proves del fil exactes", pruebas_exactas(r, capitulos))
    if fils:
        comprobar("ca: accions acceptar/editar/rebutjar/intencional",
                  fils[0]["acciones"] == ["aceptar", "editar", "rechazar",
                                          "intencional"], fils[0])


# ── Decisions: intencional silenciat ──────────────────────────────────
def pruebas_decisiones():
    print("\n═ Decisions de l'autor")
    capitulos = caps(
        "L'Andrea, de 19 anys, va arribar a Girona quan encara era fosc. "
        "Andrea va mirar el riu i va pensar en la Clara una bona estona.",
        "L'endemà, Andrea tenia 24 anys i va tornar al mercat amb la "
        "Clara. Clara va riure i Andrea va guardar la carta a la butxaca.",
    )
    r = asesor.analizar_libro(capitulos, idioma="ca")
    aviso = next(a for a in r["avisos"] if "24" in a["que_pasa"])
    estado = asesor.aplicar_decision(asesor.estado_vacio(), aviso["id"],
                                     "intencional",
                                     nota="És un misteri del llibre")
    comprobar("estat serialitzable en JSON",
              bool(json.dumps(estado, ensure_ascii=False))
              and estado["decisiones"][aviso["id"]]["estado"]
              == "intencional", estado)
    r2 = asesor.analizar_libro(capitulos, idioma="ca", decisiones=estado)
    comprobar("intencional: no es torna a avisar",
              not [a for a in r2["avisos"] if a["id"] == aviso["id"]]
              and r2["resumen"]["silenciados_por_decision"] >= 1,
              r2["resumen"])
    # L'id és estable entre anàlisis (mateixa clau, no posició).
    r3 = asesor.analizar_libro(capitulos, idioma="ca")
    comprobar("id d'avís estable entre reanàlisis",
              any(a["id"] == aviso["id"] for a in r3["avisos"]))
    estado_rechazo = asesor.aplicar_decision(asesor.estado_vacio(),
                                             aviso["id"], "rechazar")
    r4 = asesor.analizar_libro(capitulos, idioma="ca",
                               decisiones=estado_rechazo)
    comprobar("rebutjat: tampoc es torna a avisar",
              not [a for a in r4["avisos"] if a["id"] == aviso["id"]])
    try:
        asesor.aplicar_decision(asesor.estado_vacio(), aviso["id"], "borrar")
        comprobar("acció invàlida rebutjada", False)
    except ValueError:
        comprobar("acció invàlida rebutjada", True)


# ── Conservador: text net i porta de veritat ──────────────────────────
def pruebas_conservador():
    print("\n═ Conservador: text net, porta de veritat")
    capitulos = caps(
        "La Clara caminava pel mercat de Girona i mirava les parades. "
        "Ella pensava que el dia era clar i que la carta esperava a "
        "casa. Clara tornava a poc a poc mentre el riu baixava tranquil.",
        "L'endemà la Clara tornava al mercat i mirava el riu. Ella "
        "pensava en la carta i somreia perquè tot seguia igual que "
        "sempre a Girona, amb olor de pa calent i de pluja recent.",
    )
    r = asesor.analizar_libro(capitulos, idioma="ca")
    comprobar("text net sense errors plantats: cap avís",
              r["avisos"] == [], [a["que_pasa"] for a in r["avisos"]])

    falsos = [{
        "id": "av_fals", "categoria": "continuidad",
        "pruebas": [{"capitulo_indice": 0, "inicio": 0, "fin": 9,
                     "fragmento": "Inventada"}],
    }]
    validos, rechazados = asesor.validar_avisos(falsos, capitulos)
    comprobar("porta de veritat: prova falsa rebutjada",
              validos == [] and rechazados == 1, (validos, rechazados))

    # Detecció d'idioma sense paràmetre.
    r = asesor.analizar_libro(caps(
        "Clara walked through the market and looked at the river. She "
        "thought about the letter and smiled because the morning was "
        "bright and the town was waking slowly around her that day."))
    comprobar("detecció d'idioma anglès sense paràmetre",
              r["idioma"] == "en", r["idioma"])



def pruebas_prova_real():
    """Regressions prova real 2026-12-23: El salto publicat donava
    94 avisos (69 noms + 25 fils) gairebé tots falsos; Consumo
    (poesia) en donava 6. Ara: verbs/pronoms no són noms, les
    variants estrangeres intencionals no s'avisen i en gènere no
    narratiu no hi ha continuïtat de novel·la."""
    print("\n═ Prova real: falsos avisos de noms, fils i poesia")
    capitulos = caps(
        "Como si pudiera verlo. —¿Cómo estás? —preguntó Clara. "
        "Clara miró a Marc y Marc sonrió a Clara en Girona. "
        "Estabas sonriendo, Marc. Estábamos los dos en Girona. "
        "Ya voy, Clara. Ya era tarde y Marc lo sabía bien. "
        "Marc marcó el número de Clara con los dedos temblorosos. "
        "Representando a Italia, Sofia Ricci salió al tapiz. "
        "—Prochaine au sol, représentant l'Italie… Sofia Ricci!",
        "Clara y Marc volvieron a Girona. Marc abrazó a Clara y "
        "Clara guardó la carta de Marc en el bolsillo del abrigo. "
        "Sofia Ricci saludó a Clara y a Marc desde la grada. "
        "Como siempre, Marc pensó en Clara toda la mañana.",
    )
    r = asesor.analizar_libro(capitulos, idioma="es")
    comprobar("verbs/pronoms/estranger: cap avís de noms",
              de_categoria(r, "nombres") == [],
              [a["que_pasa"] for a in r["avisos"]])
    # Katarina/Katerina (variant real a mig frase) segueix detectada.
    capitulos = caps(
        "Katarina llegó y Katarina miró el reloj. Clara esperaba a "
        "Katarina con una carta. Katarina sonrió y Clara abrazó a "
        "Katarina sin decir nada en la estación de Girona.",
        "Al día siguiente, Katerina volvió con Clara a Girona. "
        "Clara pensó que todo seguía igual que la noche anterior.",
    )
    r = asesor.analizar_libro(capitulos, idioma="es")
    comprobar("variant real Katarina/Katerina segueix detectada",
              len(de_categoria(r, "nombres")) == 1,
              [a["que_pasa"] for a in r["avisos"]])
    # Fils: paraules comunes no desapareixen; un secundari sí.
    con = ("Joan va arribar amb la Clara. Clara va mirar en Joan i "
           "Joan va riure. Joan va guardar la carta i la Clara va "
           "pensar que Joan tornaria. —Joder —va dir la Clara. "
           "Joder, quina nit. Joder, ja era tard a Girona. "
           "Joder, va repetir la Clara mirant el riu de Girona.")
    sin = ("La Clara va caminar pel mercat de Girona i va mirar el "
           "riu. Clara va pensar en la carta i va tornar a casa "
           "mentre el dia s'acabava sobre la ciutat de Girona.")
    capitulos = caps(con, con, *([sin] * 8))
    r = asesor.analizar_libro(capitulos, idioma="ca")
    fils = de_categoria(r, "fils")
    comprobar("fil: Joan sí, «Joder» no",
              [a for a in fils if "Joan" in a["que_pasa"]]
              and not [a for a in fils if "Joder" in a["que_pasa"]],
              [a["que_pasa"] for a in fils])
    # Poesia: amb gènere no narratiu, sense continuïtat.
    poemas = caps(
        "Llevo dentro lo que siento,\npienso y recuerdo,\n"
        "todos tenemos una habilidad.\nYo sigo adelante.",
        "Llego por último,\nlleno los agujeros,\n"
        "piensa, mantente en la liga,\ncon ellos conecto.",
    )
    r = asesor.analizar_libro(poemas, idioma="es", genero="poesia")
    comprobar("poesia: cap avís de continuïtat, nota de gènere",
              r["avisos"] == [] and r["nota_genero"], r["avisos"])


def main():
    pruebas_ca_edad()
    pruebas_prova_real()
    pruebas_ca_continuidad()
    pruebas_es()
    pruebas_en()
    pruebas_voz()
    pruebas_voz_interna_y_edad_palabras()
    pruebas_desaparece()
    pruebas_decisiones()
    pruebas_conservador()
    print("\n%d proves correctes, %d fallades" % (len(OK), len(FALLOS)))
    if FALLOS:
        for nombre, detalle in FALLOS:
            print("  ✗ %s — %s" % (nombre, str(detalle)[:300]))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
