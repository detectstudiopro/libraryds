#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Proves del detector de gènere + pla d'anàlisi i del ganxo per a
coautors (backend/genero_documento.py, backend/gancho_coautores.py).

Textos sintètics en ca/es/en: novel·la multi-capítol, document estil
«Consumo del pensar» de Dídac Ruiz Aguilar (poesia contemporània +
prosa poètica + reflexions + autoajuda; NO tenim el fitxer real, el
text d'aquí és inventat en aquell estil), teatre curt, assaig,
autoajuda pura, infantil, manual tècnic, memòries/diari, relat i un
text administratiu dubtós. Totes les evidències han de complir
texto[inicio:fin] == fragmento. Sense xarxa ni producció.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import gancho_coautores as gancho  # noqa: E402
import genero_documento as genero  # noqa: E402

OK, FALLOS = [], []


def comprobar(nombre, condicion, detalle=""):
    if condicion:
        OK.append(nombre)
        print("  ✓ %s" % nombre)
    else:
        FALLOS.append((nombre, detalle))
        print("  ✗ %s%s" % (nombre,
                            " — " + str(detalle)[:500] if detalle else ""))


def evidencias_exactas_genero(resultado, texto):
    for senal in resultado["senales"]:
        for ev in senal["evidencias"]:
            if texto[ev["inicio"]:ev["fin"]] != ev["fragmento"]:
                return False, (senal["tipo"], ev)
    return True, ""


# ── Textos sintètics ────────────────────────────────────────────────

NOVELA_CAPS = [
    {"id": "c1", "titulo": "Capítulo 1", "autor": "Albert",
     "texto": "Capítulo 1\n\n"
     "Andrea llegó a Girona cuando todavía era de noche y la estación "
     "estaba vacía. Andrea caminaba deprisa porque llevaba la carta de "
     "Clara en el bolsillo y no quería que nadie la viera. Clara le "
     "había escrito que el hermano de Andrea, Marc, guardaba un secreto "
     "desde hacía años.\n"
     "—No abras la carta hasta que llegues a casa —le había dicho Clara "
     "la noche anterior, mirando hacia la puerta.\n"
     "—Te lo prometo —respondió Andrea, aunque sabía que mentía.\n"
     "Marc esperaba en la plaza con las manos en los bolsillos. Marc "
     "miró a Andrea y sonrió como si nada hubiera pasado entre ellos."},
    {"id": "c2", "titulo": "Capítulo 2", "autor": "Albert",
     "texto": "Capítulo 2\n\n"
     "Al día siguiente, Andrea desayunó con Clara en la cocina pequeña "
     "de Clara. Clara preparaba café mientras Andrea leía la carta por "
     "tercera vez. La carta decía que Marc había vendido la casa de la "
     "familia sin decir nada a nadie.\n"
     "—Tenemos que hablar con Marc hoy mismo —dijo Clara, dejando la "
     "taza sobre la mesa con un golpe seco.\n"
     "—Marc no va a decir la verdad —respondió Andrea en voz baja.\n"
     "Clara abrazó a Andrea y Andrea lloró por primera vez en meses, "
     "mientras Girona despertaba con olor a pan caliente."},
    {"id": "c3", "titulo": "Capítulo 3",
     "texto": "Capítulo 3\n\n"
     "[Autor: Dídac]\n"
     "Andrea cruzó el río al atardecer y buscó a Marc en el taller "
     "viejo. El taller olía a madera y a lluvia reciente. Andrea llamó "
     "a la puerta dos veces, pero nadie respondió desde dentro.\n"
     "—Marc, sé que estás ahí —gritó Andrea contra la puerta cerrada.\n"
     "El silencio duró un minuto entero. Después Andrea escuchó pasos "
     "lentos y la llave giró despacio en la cerradura oxidada."},
    {"id": "c4", "titulo": "Capítulo 4", "autor": "Dídac",
     "texto": "Capítulo 4\n\n"
     "Andrea entró en el taller y encontró la mesa vacía. Sobre la "
     "mesa había una segunda carta, escrita con la letra temblorosa de "
     "Marc. Andrea la leyó de pie, con el corazón golpeándole el "
     "pecho, mientras la luz caía sobre las herramientas ordenadas.\n"
     "—¿Dónde has ido, Marc? ¿Por qué no me lo dijiste antes? "
     "—preguntó Andrea al taller vacío.\n"
     "Nadie sabía dónde estaba Marc aquella noche, y Andrea guardó la "
     "carta en el bolsillo antes de salir a la calle oscura."},
]
NOVELA_TEXTO = "\n\n".join(c["texto"] for c in NOVELA_CAPS)

# Estil «Consumo del pensar»: poesia contemporània + prosa poètica +
# reflexions + autoajuda (mirar cap endins, aturar el soroll exterior,
# autoestima, família/amistats, emocions, seguir endavant). Inventat.
CONSUMO = """El ruido de fuera

Todos hablan a la vez,
todos corren sin mirar.
Yo me quedo en silencio
y escucho mi corazón.

Hay días en que el mundo pesa demasiado. Entonces respiro, cierro los ojos y miro hacia dentro, porque ahí, en mi interior, todavía queda una luz pequeña que no se apaga.

La familia es raíz,
las amistades son luz.
Cuando la ansiedad aprieta,
busca tu interior y respira.

Aprende a parar el ruido exterior. Recuerda que tu valor no depende de lo que digan los demás: tu autoestima crece cuando te permites ser tú, sin pedir permiso.

A veces lloro en la sombra,
a veces río con la luna.
Mi alma busca la calma
entre la ceniza y el amanecer.

No olvides cuidar tus emociones. Deja de compararte y sigue adelante aunque el miedo grite: sanar la herida lleva tiempo, y el crecimiento personal empieza en silencio, mirando hacia dentro.
"""

TEATRO = """ACTO PRIMERO

ESCENA 1

(Una cocina pequeña. Entra MARIA con una carta en la mano.)

MARIA
No puedo seguir callando. Esta carta lo cambia todo.

JOAN
(levantándose de la silla)
¿De quién es esa carta, Maria? Dime la verdad.

MARIA
Es de tu hermano. Dice que la casa ya no es nuestra.

JOAN
Eso es imposible. Nuestro padre nos dejó la casa a los dos.

MARIA
Pues escucha lo que dice, Joan, y después decides.

JOAN
Lee. Pero lee despacio, que quiero entender cada palabra.

MARIA
(abriendo el sobre con manos temblorosas)
«Queridos hijos: perdonadme por lo que hice aquel invierno.»
"""

ENSAYO = """La prisa como forma de vida

En primer lugar, conviene preguntarse por qué la sociedad actual
confunde velocidad con progreso. Sin embargo, la historia demuestra
que las decisiones importantes rara vez nacen de la urgencia: por el
contrario, necesitan tiempo, silencio y una cierta distancia.

Por ejemplo, en este ensayo defiendo una tesis sencilla: la prisa
empobrece el pensamiento. Es decir, cuando todo debe resolverse hoy,
el argumento se sustituye por el eslogan y la reflexión por la
reacción. En cambio, una cultura que se da tiempo produce mejores
preguntas, y las mejores preguntas producen mejores respuestas.

En segundo lugar, cabe destacar que la tecnología no es la culpable
única. Por tanto, el problema no es la herramienta, sino el uso que
hacemos de ella. En definitiva, desde mi punto de vista, recuperar
la lentitud no es nostalgia: es una condición del pensamiento libre.
En conclusión, la sociedad que no sabe esperar tampoco sabe pensar.
"""

AUTOAYUDA = """Capítulo 1. Empieza por ti

Debes saber una cosa: tienes que dejar de esperar a que los demás
cambien. Aprende a mirarte con cariño y recuerda que tu autoestima
no depende de la aprobación de nadie. No olvides que eres
suficiente tal como eres.

Capítulo 2. Tus hábitos

Empieza por un hábito pequeño cada mañana. Permítete fallar sin
castigarte: el crecimiento personal no es una carrera. Tienes que
cuidar tus emociones, respirar antes de responder y soltar lo que
ya no te hace bien. Confía en ti y sigue adelante, paso a paso.
"""

INFANTIL = """Había una vez un conejo muy pequeño que vivía junto al río.
El conejo tenía las orejas largas. El conejo tenía el pelo suave.
Un día, el zorro llegó al río. El zorro quería cruzar el río.
—¡No sé nadar! —dijo el zorro con voz triste.
—Yo te ayudo —dijo el conejo—. Sube a mi barca de hojas.
El zorro subió a la barca. La barca era pequeña. La barca era verde.
La tortuga miró desde la orilla y sonrió muy contenta.
Y vivieron felices junto al río, el conejo, el zorro y la tortuga.
"""

TECNICO = """Manual de instalación de SoundDS

Requisitos: un ordenador con conexión y un navegador actualizado.
Siga los pasos en orden y no cierre la pantalla de configuración.

Paso 1. Descargar el archivo de instalación desde la carpeta de
descargas y abrir el menú de ajustes del sistema.

Paso 2. Haga clic en el botón de instalación y pulse la tecla
de confirmación cuando la pantalla lo pida.

Paso 3. Escriba su nombre de usuario y su contraseña en los
campos de la pantalla de acceso al servidor.

Paso 4. Compruebe la versión instalada en el menú de usuario.
Si la actualización falla, consulte la solución de problemas.
"""

MEMORIAS = """12 de marzo de 1985

Querido diario: hoy he vuelto a la casa de mi infancia y todo
seguía igual. Recuerdo cuando era niño y mi madre solía cantar en
la cocina mientras preparaba la cena para toda la familia.

3 de abril de 1985

Recuerdo cuando mi padre me enseñó a montar en bicicleta en
aquellos años. Mi infancia fue sencilla: la calle, los amigos y el
olor del pan por la mañana. En aquellos años no sabíamos que
éramos felices, y eso era lo mejor de todo.
"""

RELATO = """La última carta

Elena encontró la carta dentro del libro de cocina de su abuela,
entre una receta de sopa y otra de bizcocho. Elena leyó la primera
línea de pie, junto a la ventana, mientras la lluvia golpeaba el
cristal con dedos impacientes.

—No puede ser —murmuró Elena, y volvió a leerla desde el principio.

La carta era de un hombre que Elena no conocía, y hablaba de un
verano lejano, de una estación de tren y de una promesa que nadie
había cumplido. Elena guardó la carta en el bolsillo y sonrió sin
saber por qué, como quien recibe un secreto que no es suyo.
"""

ADMIN = """Acta de la reunión del martes. Asistentes: la directora, el
secretario y dos vocales. Se aprueba el presupuesto del trimestre
y se acuerda enviar el informe antes del viernes. La próxima
reunión será el día doce a las diez en la sala pequeña.
"""

POESIA_EN = """The sea at dawn

The sea keeps every name
we whispered to the wind.
The moon forgets our faces,
the tide remembers skin.

I walk the empty harbour
with silence in my hands.
My heart is a small lantern
the darkness understands.

The rain writes on the rooftops
a letter made of light.
My soul, a paper boat,
still sails into the night.
"""


def pruebas_genero():
    print("\n═ Gènere: novel·la, Consumo, teatre, assaig")
    r = genero.detectar_genero(NOVELA_TEXTO)
    comprobar("novel·la multi-capítol detectada",
              r["genero_principal"] == "novela", r["generos"])
    comprobar("novel·la: pla amb univers i assessor",
              r["plan_analisis"]["extraer_entidades"]
              and "libro_completo" in r["plan_analisis"]["flujo_sugerido"],
              r["plan_analisis"])
    ok, det = evidencias_exactas_genero(r, NOVELA_TEXTO)
    comprobar("novel·la: evidències exactes", ok, det)

    r = genero.detectar_genero(CONSUMO)
    claves = [g["genero"] for g in r["generos"][:3]]
    comprobar("Consumo: NO és novel·la ni relat",
              r["genero_principal"] not in ("novela", "relato"),
              r["generos"])
    comprobar("Consumo: híbrid poesia/prosa poètica + autoajuda",
              r["es_mixto"]
              and any(c in ("poesia", "prosa_poetica") for c in claves)
              and "autoayuda" in claves, r["generos"])
    comprobar("Consumo: pla sense entitats ni esquema de novel·la",
              not r["plan_analisis"]["extraer_entidades"]
              and any(e["analisis"] == "personajes_escenas_novela"
                      for e in r["plan_analisis"]["evitar"]),
              r["plan_analisis"])
    aplicar = [a["analisis"] for a in r["plan_analisis"]["aplicar"]]
    comprobar("Consumo: pla aplica recursos/temes o consells",
              any(a in aplicar for a in ("recursos_literarios",
                                         "tema_imagenes",
                                         "temas_crecimiento",
                                         "estructura_consejos")),
              aplicar)
    ok, det = evidencias_exactas_genero(r, CONSUMO)
    comprobar("Consumo: evidències exactes (accents inclosos)", ok, det)
    print("    Consumo -> %s + %s (confiança %.2f, mixt=%s)"
          % (r["genero_principal"], r["segunda_opcion"],
             r["confianza"], r["es_mixto"]))

    r = genero.detectar_genero(TEATRO)
    comprobar("teatre curt detectat", r["genero_principal"] == "teatro",
              r["generos"])
    comprobar("teatre: parlants MARIA i JOAN a les mètriques",
              set(r["metricas"]["hablantes_distintos"]) >= {"MARIA", "JOAN"},
              r["metricas"]["hablantes_distintos"])
    aplicar = [a["analisis"] for a in r["plan_analisis"]["aplicar"]]
    comprobar("teatre: pla d'actes/escenes i personatges que parlen",
              "actos_escenas" in aplicar
              and "personajes_que_hablan" in aplicar, aplicar)
    ok, det = evidencias_exactas_genero(r, TEATRO)
    comprobar("teatre: evidències exactes", ok, det)

    r = genero.detectar_genero(ENSAYO)
    comprobar("assaig detectat", r["genero_principal"] == "ensayo",
              r["generos"])
    aplicar = [a["analisis"] for a in r["plan_analisis"]["aplicar"]]
    comprobar("assaig: pla de tesi i arguments",
              "tesis_argumentos" in aplicar, aplicar)
    ok, det = evidencias_exactas_genero(r, ENSAYO)
    comprobar("assaig: evidències exactes", ok, det)


def pruebas_genero_resto():
    print("\n═ Gènere: autoajuda, infantil, tècnic, memòries, relat, "
          "poesia en, dubtós")
    casos = [(AUTOAYUDA, "autoayuda", "autoajuda pura"),
             (INFANTIL, "infantil", "infantil"),
             (TECNICO, "tecnico_manual", "manual tècnic"),
             (MEMORIAS, "memorias_diario", "memòries/diari"),
             (RELATO, "relato", "relat"),
             (POESIA_EN, "poesia", "poesia en anglès")]
    for texto, esperado, nombre in casos:
        r = genero.detectar_genero(texto)
        comprobar("%s detectat com a %s" % (nombre, esperado),
                  r["genero_principal"] == esperado, r["generos"][:3])
        ok, det = evidencias_exactas_genero(r, texto)
        comprobar("%s: evidències exactes" % nombre, ok, det)
        comprobar("%s: confiança sense certesa falsa (<=0,92)" % nombre,
                  r["confianza"] <= 0.92, r["confianza"])

    r = genero.detectar_genero(ADMIN)
    comprobar("text administratiu: altre/dubtós, no un gènere inventat",
              r["genero_principal"] == "otro" and r["dudoso"]
              and r["confianza"] < 0.55, r["generos"])
    comprobar("dubtós: el pla demana preguntar a l'autor",
              r["plan_analisis"]["preguntar_al_autor"]
              and not r["plan_analisis"]["extraer_entidades"],
              r["plan_analisis"])
    r = genero.detectar_genero("Hola.")
    comprobar("text massa curt: altre/dubtós amb nota",
              r["genero_principal"] == "otro" and bool(r["nota"]), r)

    # Pla directe per clau de gènere, en català.
    plan = genero.plan_analisis("poesia", "ca")
    comprobar("pla poesia (ca): mètrica i recursos, sense novel·la",
              any(a["analisis"] == "metrica_ritmo_estrofas"
                  for a in plan["aplicar"])
              and any(e["analisis"] == "personajes_escenas_novela"
                      for e in plan["evitar"])
              and not plan["extraer_entidades"], plan)
    comprobar("etiquetes ca/es/en",
              genero.etiqueta_genero("novela", "ca") == "novel·la"
              and genero.etiqueta_genero("autoayuda", "en")
              .startswith("self-help"))
    comprobar("resultat JSON-serialitzable",
              bool(json.dumps(genero.detectar_genero(CONSUMO),
                              ensure_ascii=False)))


def pruebas_gancho_novela():
    print("\n═ Ganxo: novel·la multi-capítol i multi-autor")
    g = gancho.generar_gancho(
        capitulos=NOVELA_CAPS,
        decisiones=[{"texto": "Marc desapareix a propòsit; no és un "
                              "error de continuïtat.",
                     "autor": "Albert"}])
    comprobar("ganxo novel·la: gènere narratiu",
              g["genero"]["genero_principal"] == "novela"
              and g["genero"]["narrativo"], g["genero"])
    comprobar("on som: últim capítol 4 de 4, de Dídac",
              g["donde_estamos"]["ultimo_capitulo"]["indice"] == 3
              and g["donde_estamos"]["ultimo_capitulo"]["autor"] == "Dídac",
              g["donde_estamos"])
    comprobar("on som: tancament literal amb prova exacta",
              "Nadie sabía dónde estaba Marc"
              in g["donde_estamos"]["cierre_literal"],
              g["donde_estamos"]["cierre_literal"])
    comprobar("què ha passat: 4 resums extractius marcats inferida",
              len(g["que_ha_pasado"]) == 4
              and all(c["certeza"] == "inferida"
                      and c["resumen_extractivo"]
                      for c in g["que_ha_pasado"]),
              g["que_ha_pasado"])
    ausentes = [h for h in g["hilos_abiertos"]
                if h["tipo"] == "personaje_ausente"]
    comprobar("fil obert: Clara absent des del capítol 2",
              any(h["nombre"] == "Clara" for h in ausentes),
              g["hilos_abiertos"])
    preguntas = [h for h in g["hilos_abiertos"]
                 if h["tipo"] in ("pregunta_sin_respuesta",
                                  "misterio_declarado")]
    comprobar("fil obert: pregunta/misteri del final detectat",
              len(preguntas) >= 1, g["hilos_abiertos"])
    comprobar("com continuar: tot marcat suggeriment, cap fet",
              g["como_continuar"]
              and all(s["certeza"] == "sugerencia"
                      for s in g["como_continuar"]),
              g["como_continuar"])
    autoria = {a["autor"]: a["capitulos"] for a in g["autoria"]}
    comprobar("autoria: Albert caps 1-2, Dídac caps 3-4 (metadada+marca)",
              autoria.get("Albert") == [0, 1]
              and autoria.get("Dídac") == [2, 3], g["autoria"])
    comprobar("decisions declarades, no verificades",
              g["decisiones"]
              and g["decisiones"][0]["certeza"] == "declarada",
              g["decisiones"])
    validas, rechazadas = gancho.validar_pruebas_gancho(g, NOVELA_CAPS)
    comprobar("totes les proves del ganxo exactes (%d)" % validas,
              validas > 0 and rechazadas == 0,
              (validas, rechazadas))
    comprobar("texto_gancho Markdown amb les 4 seccions",
              all(s in g["texto_gancho"] for s in
                  ("Dónde estamos", "Qué ha pasado", "Hilos abiertos",
                   "Cómo continuar")), g["texto_gancho"][:300])
    comprobar("ganxo JSON-serialitzable",
              bool(json.dumps(g, ensure_ascii=False)))

    # Amb univers de libro_completo (format real de consolidar()).
    universo = {"personajes": [{
        "tipo": "personaje",
        "datos": {"nombre": "Clara", "apariciones": 9,
                  "capitulos_presente": [0, 1]},
        "capitulos": [0, 1], "pruebas": []}],
        "objetos": [], "documentacion": []}
    g2 = gancho.generar_gancho(capitulos=NOVELA_CAPS, universo=universo)
    comprobar("amb univers: fil de Clara amb origen univers",
              any(h["nombre"] == "Clara"
                  and h["origen"] == "universo_libro_completo"
                  for h in g2["hilos_abiertos"]), g2["hilos_abiertos"])

    # Integració real: univers de libro_completo sobre el mateix text.
    import libro_completo as lc
    universo_real, _estado, error = lc.analizar_libro(NOVELA_TEXTO)
    comprobar("libro_completo analitza la novel·la sintètica",
              error is None and bool(universo_real["personajes"]),
              error)
    if universo_real:
        g3 = gancho.generar_gancho(capitulos=NOVELA_CAPS,
                                   universo=universo_real)
        comprobar("ganxo amb univers real: personatges presents per "
                  "capítol sense inventar-ne",
                  any(c["personajes_presentes"]
                      for c in g3["que_ha_pasado"]),
                  g3["que_ha_pasado"])
        validas, rechazadas = gancho.validar_pruebas_gancho(
            g3, NOVELA_CAPS)
        comprobar("ganxo amb univers real: proves exactes (%d)"
                  % validas, validas > 0 and rechazadas == 0,
                  (validas, rechazadas))


def pruebas_gancho_otros():
    print("\n═ Ganxo: Consumo, teatre, assaig, sense text")
    g = gancho.generar_gancho(texto=CONSUMO)
    comprobar("Consumo: ganxo no narratiu, sense personatges inventats",
              not g["genero"]["narrativo"]
              and not g["donde_estamos"]["personajes_en_ultimo_capitulo"]
              and all(not c["personajes_presentes"]
                      for c in g["que_ha_pasado"]), g["genero"])
    comprobar("Consumo: fils de tema recurrent, no de personatge",
              g["hilos_abiertos"]
              and all(h["tipo"] == "tema_recurrente"
                      for h in g["hilos_abiertos"]),
              g["hilos_abiertos"])
    comprobar("Consumo: suggeriment de no forçar esquema de novel·la",
              any("sin forzar" in s["sugerencia"]
                  for s in g["como_continuar"]), g["como_continuar"])
    comprobar("Consumo: sense autoria atribuïda a ningú",
              g["autoria"] == [] and bool(g["autoria_nota"]), g["autoria"])
    validas, rechazadas = gancho.validar_pruebas_gancho(
        g, [{"texto": CONSUMO}])
    comprobar("Consumo: proves exactes (%d)" % validas,
              validas > 0 and rechazadas == 0, (validas, rechazadas))

    g = gancho.generar_gancho(texto=TEATRO)
    comprobar("teatre: ganxo narratiu de gènere teatre",
              g["genero"]["genero_principal"] == "teatro", g["genero"])
    comprobar("teatre: resum extractiu present",
              g["que_ha_pasado"]
              and bool(g["que_ha_pasado"][0]["resumen_extractivo"]),
              g["que_ha_pasado"])

    g = gancho.generar_gancho(texto=ENSAYO)
    comprobar("assaig: ganxo no narratiu amb fils de tema",
              g["genero"]["genero_principal"] == "ensayo"
              and not g["genero"]["narrativo"]
              and all(h["tipo"] != "personaje_ausente"
                      for h in g["hilos_abiertos"]), g["genero"])

    g = gancho.generar_gancho(texto="")
    comprobar("sense text: error honest, cap ganxo inventat",
              g.get("error") == "sin_texto" and g["texto_gancho"] == "",
              g)

    # Català: sortida en l'idioma del document.
    catala = ("Capítol 1\n\nLa Marta va arribar a Girona quan encara "
              "era fosc i la Marta va mirar el riu amb por. La Marta "
              "portava una carta de la Clara a la butxaca.\n"
              "—No obris la carta —va dir la Clara la nit abans.\n"
              "—T'ho prometo —va respondre la Marta, tot i que la "
              "Marta sabia que mentia una mica.\n\n"
              "Capítol 2\n\nL'endemà la Marta va esmorzar amb la Clara "
              "a la cuina petita. La Clara feia cafè mentre la Marta "
              "llegia la carta per tercera vegada en silenci.\n"
              "—Hem de parlar amb en Marc avui mateix —va dir la Clara.\n"
              "La Marta va abraçar la Clara i Girona es despertava "
              "amb olor de pa calent i de pluja recent.\n\n"
              "Capítol 3\n\nLa Marta va creuar el riu al capvespre i "
              "va buscar en Marc al taller vell. El taller feia olor "
              "de fusta i de pluja. La Marta va trucar dues vegades.\n"
              "—Marc, sé que ets aquí —va cridar la Marta.\n"
              "Ningú no sabia on era en Marc aquella nit, i la Marta "
              "va guardar la carta abans de sortir al carrer fosc.")
    g = gancho.generar_gancho(texto=catala)
    comprobar("català: ganxo en català (On som / Què ha passat)",
              "On som" in g["texto_gancho"]
              and "Què ha passat" in g["texto_gancho"],
              g["texto_gancho"][:200])



def pruebas_prova_real():
    """Regressions prova real 2026-12-23: novel·la llarga no és
    híbrid tècnic/autoajuda per soroll lèxic ni per l'índex numerat,
    i novel·la+relat no és un híbrid."""
    print("\n═ Gènere prova real: densitat i família")
    prosa = ("Andrea caminaba por Girona mientras Clara la esperaba "
             "junto al río con la carta en la mano. —No puede ser "
             "—murmuró Clara, y Andrea miró el agua en silencio. "
             "Marc pensaba en la temporada y en el campeonato de "
             "gimnasia que se acercaba en la ciudad de Londres. ")
    indice = "\n".join("%d. Capítulo %d" % (i, i) for i in range(1, 31))
    novela = ("Índice provisional\n" + indice + "\n\n"
              + "\n\n".join("Capítulo %d\n%s" % (i, prosa * 40)
                             for i in range(1, 11)))
    r = genero.detectar_genero(novela)
    comprobar("novel·la llarga amb índex: novel·la, no híbrid tècnic",
              r["genero_principal"] == "novela" and not r["es_mixto"],
              r["generos"][:4])
    comprobar("pla de novel·la sense anàlisi tècnica",
              "analisis_tecnico" not in r["plan_analisis"]["flujo_sugerido"],
              r["plan_analisis"]["flujo_sugerido"])


def main():
    pruebas_genero()
    pruebas_prova_real()
    pruebas_genero_resto()
    pruebas_gancho_novela()
    pruebas_gancho_otros()
    print("\n%d OK, %d fallos" % (len(OK), len(FALLOS)))
    return 1 if FALLOS else 0


if __name__ == "__main__":
    sys.exit(main())
