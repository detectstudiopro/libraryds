#!/usr/bin/env python3
"""Regressions del corpus real de domini públic (23/12/2026).

Textos sintètics curts que reprodueixen els patrons trobats als
llibres descarregats (docs/2026-12-23-CORPUS-PROVES.md): teatre amb
parlants TitleCase i actes amb ##, diàleg amb --, la «i» catalana,
reculls de contes, assaig llarg que no és novel·la, variants de nom
que són paraules comunes, capítols romans amb punt, «cap d'avall»,
índex que s'empassa el llibre i personatges que són pronoms.
Sense xarxa; no llegeix el corpus.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analisis_texto as at  # noqa: E402
import asesor_libro as asesor  # noqa: E402
import editorial_analisis as ed  # noqa: E402
import genero_documento as gen  # noqa: E402
import libro_completo as lc  # noqa: E402

OK, FALLOS = [], []


def comprobar(nombre, condicion, detalle=""):
    if condicion:
        OK.append(nombre)
        print("  ✓ %s" % nombre)
    else:
        FALLOS.append((nombre, detalle))
        print("  ✗ %s%s" % (nombre, " — " + str(detalle) if detalle else ""))


TEATRE_CA = (
    "# Obra de prova\n\n## Acte primer\n\n### Escena primera\n\n"
    "_Una sala amb una porta al fons i una finestra oberta._\n\n"
    + "".join(
        "Comte d'Orlof: No hem tingut gens de sort avui, amic %d.\n\n"
        "Baró d'Arding: Jo encara he vist el riu número %d.\n\n"
        "Carlot: Jo voldria dir la cosa %d als senyors ara.\n\n"
        % (i, i, i)
        for i in range(6))
    + "\n## Acte segon\n\n### Escena primera\n\n"
    + "".join(
        "Comte d'Orlof: Torna la conversa %d de sempre a casa.\n\n"
        "Baró d'Arding: La casa %d és gran i el jardí és verd.\n\n"
        "Carlot: El poble %d dorm i la nit és clara i serena.\n\n"
        % (i, i, i)
        for i in range(6))
)

NARRATIVA_CA = (
    "La Marta caminava pel carrer i mirava les cases i els arbres i "
    "pensava en el seu germà i en la seva mare i en el poble. "
    "Ella recordava la casa vella i el jardí i la llum de la tarda "
    "i el silenci de la nit i el vent entre les fulles. " * 8
)

RECULL_ES = "".join(
    "#Cuento %s#\n\n" % nombre
    + ("--¿Quién viene por el camino? --preguntó Marta mirando "
       "la casa y el campo y el río.\n\n"
       "--Soy yo, que volvía del pueblo --respondió Juan, y ella "
       "sonrió mientras el viento movía los árboles del jardín.\n\n"
       "Marta caminaba despacio y pensaba en lo que había pasado "
       "aquella mañana en la casa de su madre, cuando el sol "
       "entraba por la ventana y todo parecía tranquilo y claro.\n\n"
       ) * 6
    for nombre in ("uno", "dos", "tres", "cuatro", "cinco", "seis",
                   "siete", "ocho", "nueve", "diez"))

ASSAIG_EN = (
    "Therefore the mind must examine itself, however difficult "
    "that examination may be, because reason is the guide of life "
    "and the soul that neglects reason neglects its own nature. "
    "For example, a man who was angry yesterday and is calm today "
    "has learned something about himself, and society is better "
    "for that learning, as history shows in every age. " * 30
)


def pruebas_genero():
    print("\n═ Gènere: patrons del corpus")
    r = gen.detectar_genero(TEATRE_CA)
    comprobar("teatre TitleCase amb actes ## és teatre",
              r["genero_principal"] == "teatro", r["generos"][:3])
    r = gen.detectar_genero(NARRATIVA_CA)
    comprobar("la «i» catalana no és primera persona anglesa",
              r["metricas"]["marcas_primera_persona"] < 20,
              r["metricas"]["marcas_primera_persona"])
    r = gen.detectar_genero(RECULL_ES)
    comprobar("recull de contes amb diàleg -- és relat",
              r["genero_principal"] == "relato", r["generos"][:3])
    r = gen.detectar_genero(ASSAIG_EN)
    comprobar("assaig llarg amb participis no és novel·la",
              r["genero_principal"] != "novela", r["generos"][:3])


def pruebas_asesor():
    print("\n═ Assessor: variants que no són noms")
    texto = (
        "Allí estaba Clara y allá lejos se veía la casa. Allí volvió "
        "Clara porque allá no había nadie. Todo era silencio y todo "
        "parecía quieto. Cómo lo supo Clara, como siempre, mirando. "
        "La Clara miró a Marc y Marc miró a la Clara con calma. "
        "Después Clara escribió Marcla en la carta por error, y Marc "
        "leyó Marcla dos veces sin entender aquella palabra rara. "
        "Marc guardó la carta y Clara cerró la puerta de la casa.")
    r = asesor.analizar_libro([texto], idioma="ca")
    nombres = [a for a in r["avisos"] if a["categoria"] == "nombres"]
    comprobar("Allí/Allá, Todo, Cómo/Como no són variants de nom",
              not any(x in a["que_pasa"] for a in nombres
                      for x in ("Allí", "Todo", "Cómo")),
              [a["que_pasa"] for a in nombres])
    comprobar("Marc no és el mes de març (segueix sent nom)",
              asesor._es_no_nombre("Marc") is False
              and asesor._es_no_nombre("Març") is True
              and asesor._es_no_nombre("Allí") is True)


def pruebas_secciones():
    print("\n═ Seccions: capítols romans, cap, actes, índex")
    texto = ("## I.\n\n" + "La Marta caminava pel carrer del poble "
             "i mirava les cases amb calma. " * 60
             + "\n\n## II.\n\n" + "El Joan tornava a casa seva "
             "quan ja era fosc i plovia. " * 60)
    secs = lc.dividir_en_secciones(texto)
    comprobar("capítols «## I.» i «## II.» reconeguts",
              [s["numero"] for s in secs if s["tipo"] == "capitulo"]
              == [1, 2], [(s["tipo"], s["numero"]) for s in secs])
    texto2 = ("La barca anava cap d'avall del riu i la Marta mirava "
              "l'aigua amb els ulls oberts i el cor tranquil. " * 20)
    secs = lc.dividir_en_secciones(texto2)
    comprobar("«cap d'avall» no és un capítol",
              not any(s["tipo"] == "capitulo" for s in secs),
              [(s["tipo"], s["titulo"]) for s in secs])
    secs = lc.dividir_en_secciones(TEATRE_CA)
    comprobar("actes de teatre com a seccions analitzables",
              sum(1 for s in secs if s["tipo"] == "capitulo") == 2
              and all(s["analizable"] for s in secs
                      if s["tipo"] == "capitulo"),
              [(s["tipo"], s["titulo"]) for s in secs])
    texto3 = ("Contents\n\n" + "Clara walked through the market and "
              "looked at the stalls in the morning light. " * 200)
    secs = lc.dividir_en_secciones(texto3)
    comprobar("índex que s'empassa el llibre queda analitzable",
              any(s["analizable"] and s["palabras"] > 1500
                  for s in secs),
              [(s["tipo"], s["palabras"], s["analizable"])
               for s in secs])
    texto4 = ("contenido era muy frágil cuando la caja se abrió y "
              "Clara miró dentro con sorpresa y con miedo. " * 30)
    secs = lc.dividir_en_secciones(texto4)
    comprobar("prosa que comença «contenido era...» no és índex",
              not any(s["tipo"] == "indice" for s in secs),
              [(s["tipo"], s["titulo"]) for s in secs])


def pruebas_analisis_editorial():
    print("\n═ Anàlisi de text i editorial")
    texto = (
        "Ella caminava pel carrer i ell la mirava des de la finestra. "
        "Què volia ella? Què pensava ell? La Marta va obrir la porta "
        "i la Marta va entrar a casa seva amb la carta a la mà. "
        "Marta llegia la carta i Marta plorava en silenci aquella nit. "
        "Per què havia de ser ella? Per què sempre ella i mai ell? "
        "La Marta va tancar la porta i va guardar la carta al calaix.")
    r, error = at.analizar_texto(texto, idioma="ca")
    nombres = [p["nombre"] for p in r["personajes"]] if r else []
    comprobar("personatges: Marta sí, Ella/Què/Per no",
              "Marta" in nombres
              and not any(n in nombres for n in ("Ella", "Què", "Per")),
              nombres)
    dl = ed.dialogo_lineas(RECULL_ES)
    comprobar("diàleg amb -- comptat com a diàleg",
              len(dl) >= 20, len(dl))
    dl = ed.dialogo_lineas(TEATRE_CA)
    comprobar("parlants de teatre comptats com a diàleg",
              len(dl) >= 20
              and any(d["hablante_bruto"] for d in dl), len(dl))


if __name__ == "__main__":
    pruebas_genero()
    pruebas_asesor()
    pruebas_secciones()
    pruebas_analisis_editorial()
    print("\n%d OK, %d fallos" % (len(OK), len(FALLOS)))
    for nombre, detalle in FALLOS:
        print("  ✗ %s — %s" % (nombre, detalle))
    sys.exit(1 if FALLOS else 0)
