#!/usr/bin/env python3
"""Proves de la Fase 2+3: llibre sencer i univers complet (local).

Textos sintètics en català, castellà i anglès, DOCX i EPUB generats
aquí mateix, pausa/represa amb estat JSON, duplicats entre capítols,
evidència falsa rebutjada, capítol amb error i capítol llarg.
Cap proveïdor extern, cap producció, cap Mac.
"""
import copy
import io
import json
import os
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import libro_completo as lc  # noqa: E402

OK, FALLOS = [], []


def comprobar(nombre, condicion, detalle=""):
    if condicion:
        OK.append(nombre)
        print("  ✓ %s" % nombre)
    else:
        FALLOS.append((nombre, detalle))
        print("  ✗ %s%s" % (nombre, " — " + detalle if detalle else ""))


LIBRO_ES = """Índice
Capítulo 1 .... 5
Capítulo 2 .... 20

Prólogo
Esta historia la cuenta Andrea muchos años después, cuando Andrea ya no vive en Girona y Clara tampoco. Andrea recuerda a Clara y a Girona con una mezcla de cariño y de miedo que todavía la despierta algunas noches.

Capítulo 1: La llegada
Andrea, de 19 años, llegó a Girona el 12 de mayo de 1998 cuando todavía era de noche. Andrea era alta y pelirroja, y llevaba una llave de latón en el bolsillo. Clara esperaba a Andrea en Girona porque Clara era la hermana de Andrea. Clara guardó la llave en una caja y Andrea miró la llave sin decir nada. Girona era una ciudad pequeña y silenciosa aquella mañana.

***
Por la tarde, Andrea volvió a Girona con Clara. Clara se rio y Andrea guardó la carta que Clara le había dado en Girona. Andrea leyó la carta dos veces y Clara esperó junto al río de Girona. La fecha 03/04/1998 quedó escrita en la carta de Clara para Andrea.

Capítulo 2
Tres años después, Andrea tenía 22 años y vivía lejos de Girona. Andrea volvió a Girona con la llave en el bolsillo y buscó a Clara por todas partes. Clara ya no estaba en Girona, pero Andrea encontró la carta sobre la mesa. Andrea leyó la carta y lloró porque Clara se había marchado hacía dos meses.
"""

LIBRO_CA = """Índex
Capítol primer .... 5
Capítol segon .... 21

Pròleg
Aquesta història l'explica l'Andrea molts anys després, quan l'Andrea ja no viu a Girona i la Clara tampoc. L'Andrea recorda la Clara i Girona amb una barreja d'estima i de por que encara la desperta algunes nits.

Capítol primer: L'arribada
L'Andrea, de 19 anys, va arribar a Girona el 12 de maig de 1998 quan encara era fosc. L'Andrea era alta i pèl-roja, i duia una clau de llautó a la butxaca. La Clara esperava l'Andrea a Girona perquè la Clara era la germana de l'Andrea. La Clara va guardar la clau en una capsa i l'Andrea va mirar la clau sense dir res. Girona era una ciutat petita i silenciosa aquell matí.

***
A la tarda, l'Andrea va tornar a Girona amb la Clara. La Clara va riure i l'Andrea va guardar la carta que la Clara li havia donat a Girona. L'Andrea va llegir la carta dues vegades i la Clara va esperar vora el riu de Girona.

Capítol segon
Tres anys després, l'Andrea tenia 22 anys i vivia lluny de Girona. L'Andrea va tornar a Girona amb la clau a la butxaca i va buscar la Clara pertot arreu. La Clara ja no era a Girona, però l'Andrea va trobar la carta sobre la taula. L'Andrea va llegir la carta i va plorar perquè la Clara havia marxat feia dos mesos.
"""

LIBRO_EN = """Contents
Chapter One .... 5
Chapter 2 .... 20

Prologue
Andrea tells this story many years later, when Andrea no longer lives in Girona and Clara does not either. Andrea remembers Clara and Girona with a mixture of love and fear that still wakes her some nights.

Chapter One: The arrival
Andrea, 19 years old, arrived in Girona on May 12, 1998 while it was still dark. Andrea was tall and red-haired, and she carried a brass key in her pocket. Clara was waiting for Andrea in Girona because Clara was the sister of Andrea. Clara kept the key in a box and Andrea looked at the key without a word. Girona was a small and quiet city that morning.

***
In the afternoon, Andrea returned to Girona with Clara. Clara laughed and Andrea kept the letter that Clara had given her in Girona. Andrea read the letter twice and Clara waited by the river in Girona.

Chapter 2
Three years later, Andrea was 22 years old and lived far from Girona. Andrea returned to Girona with the key in her pocket and looked for Clara everywhere. Clara was no longer in Girona, but Andrea found the letter on the table. Andrea read the letter and cried because Clara had left two months ago.
"""


def _por_nombre(propuestas, nombre):
    return [p for p in propuestas if p["datos"].get("nombre") == nombre]


def _revisar_libro(etiqueta, texto, idioma_esperado):
    universo, estado, error = lc.analizar_libro(texto)
    comprobar("%s: s'analitza sense error" % etiqueta, error is None,
              str(error))
    if error:
        return None, None
    comprobar("%s: idioma detectat %s" % (etiqueta, idioma_esperado),
              estado["idioma"] == idioma_esperado, estado["idioma"])
    tipos = [s["tipo"] for s in estado["secciones"]]
    comprobar("%s: índex i pròleg separats del cos" % etiqueta,
              tipos[0] == "indice" and "prologo" in tipos
              and tipos.count("capitulo") == 2, str(tipos))
    indice = estado["secciones"][0]
    comprobar("%s: l'índex no s'analitza" % etiqueta,
              not indice["analizable"] and indice["estado"] == "omitido")
    prog = lc.progreso(estado)
    comprobar("%s: progrés real 3/3" % etiqueta,
              prog["capitulos_total"] == 3
              and prog["capitulos_completados"] == 3
              and prog["porcentaje"] == 100.0, str(prog))
    andreas = _por_nombre(universo["personajes"], "Andrea")
    comprobar("%s: Andrea una sola vegada (sense duplicats)" % etiqueta,
              len(andreas) == 1, str(len(andreas)))
    if andreas:
        datos = andreas[0]["datos"]
        comprobar("%s: aparicions acumulades entre capítols" % etiqueta,
                  datos["apariciones"] >= 10
                  and len(datos["capitulos_presente"]) == 3,
                  str(datos["apariciones"]))
        edades = [(e["edad"], e["certeza"]) for e in datos.get("edades", [])]
        comprobar("%s: evolució d'edat explícita 19 -> 22" % etiqueta,
                  edades == [(19, "explicita"), (22, "explicita")],
                  str(edades))
        comprobar("%s: evolució per capítol amb presència" % etiqueta,
                  len(datos["evolucion"]) == 3
                  and all(e["apariciones"] > 0
                          for e in datos["evolucion"]))
        descripciones = [a["valor"] for a in datos["afirmaciones"]
                         if a["campo"] == "descripcion"]
        comprobar("%s: descripció extreta amb evidència" % etiqueta,
                  any("alta" in d or "tall" in d for d in descripciones),
                  str(descripciones))
    comprobar("%s: Girona és lloc, una sola vegada" % etiqueta,
              len(_por_nombre(universo["lugares"], "Girona")) == 1)
    comprobar("%s: objectes candidats (clau/llave/key, carta/letter)"
              % etiqueta, len(universo["objetos"]) >= 2,
              str([o["datos"]["nombre"] for o in universo["objetos"]]))
    explicitas = [r for r in universo["relaciones"]
                  if r["certeza"] == "explicita"]
    comprobar("%s: relació explícita de germanes" % etiqueta,
              any(r["datos"]["tipo_relacion"] in
                  ("hermana", "germana", "sister") for r in explicitas),
              str([r["datos"] for r in universo["relaciones"]]))
    fechas = [c for c in universo["cronologia"]
              if c["datos"]["tipo_evento"] == "fecha"
              and c["datos"]["valor_normalizado"] == "1998-05-12"]
    comprobar("%s: data explícita normalitzada a ISO" % etiqueta,
              len(fechas) == 1)
    duraciones = [c for c in universo["cronologia"]
                  if c["datos"]["tipo_evento"] == "duracion"]
    comprobar("%s: durades relatives sense data inventada" % etiqueta,
              any(c["datos"]["valor_normalizado"]["direccion"] == "despues"
                  and c["datos"]["valor_normalizado"]["cantidad"] == 3
                  for c in duraciones)
              and all("fecha" not in str(c["datos"]["valor_normalizado"])
                      for c in duraciones),
              str([c["datos"]["valor_texto"] for c in duraciones]))
    comprobar("%s: documentació extractiva per capítol" % etiqueta,
              len(universo["documentacion"]) == 3
              and all(p["pruebas"][0]["fragmento"]
                      in p["datos"]["resumen"]
                      for p in universo["documentacion"]))
    validas, rechazadas = lc.validar_pruebas(universo, estado)
    comprobar("%s: totes les proves exactes (%d)" % (etiqueta, validas),
              rechazadas == 0 and validas > 50,
              "v=%d r=%d" % (validas, rechazadas))
    exactas = all(
        estado["texto"][p["inicio_global"]:p["fin_global"]]
        == p["fragmento"]
        for prop in universo["propuestas"] for p in prop["pruebas"])
    comprobar("%s: text[inici:fi] == fragment a tot arreu" % etiqueta,
              exactas)
    return universo, estado



def pruebas_prova_real():
    """Regressions de la prova real 2026-12-23 (El vuelo, Consumo,
    Esa página final, El salto): índex que es menjava el llibre,
    números de pàgina com a capítols, PDF rebutjat, entitats falses."""
    print("\n═ Prova real: índex, pàgines, PDF, entitats")
    # Índex provisional + capítol amb títol curt i línies en blanc:
    # abans tot el llibre quedava dins de l'índex.
    prosa = ("Andrea caminaba por Girona mientras Clara la esperaba "
             "junto al río con la carta en la mano y el corazón "
             "acelerado por todo lo que había pasado aquella noche. ")
    texto = ("Prólogo\n\n" + prosa * 3 + "\n\nÍndice provisional\n\n"
             "1. La llegada\n\n2. La carta\n\n"
             "Capítulo 1\n\nLa llegada\n\n\n" + prosa * 8 + "\n\n"
             "Capítulo 2\n\nLa carta\n\n\n" + prosa * 8)
    secs = lc.dividir_en_secciones(texto)
    caps = [x for x in secs if x["tipo"] == "capitulo"]
    comprobar("índex provisional no es menja el llibre (2 capítols)",
              len(caps) == 2
              and all(x["palabras"] > 100 for x in caps), secs)
    # Entrades d'índex amb punts de guia: no són capítols espuris.
    texto2 = ("ÍNDICE\nCapítulo 1 — La llegada …………………… 13\n"
              "Capítulo 2 — La carta ………………………. 28\n\n"
              "Capítulo 1: La llegada\n" + prosa * 8 + "\n\n"
              "Capítulo 2: La carta\n" + prosa * 8)
    secs2 = lc.dividir_en_secciones(texto2)
    comprobar("entrades d'índex amb punts de guia fora del cos",
              [x["numero"] for x in secs2 if x["tipo"] == "capitulo"]
              == [1, 2], secs2)
    # Números de pàgina (amb salts, poc cos): cap capítol inventat.
    verso = "pienso en ti\ny sigo adelante\ncon el corazón abierto\n"
    texto3 = "\n\n".join("%d\n\n%s" % (n, verso * 3)
                           for n in (1, 5, 7, 9, 11, 13))
    secs3 = lc.dividir_en_secciones(texto3)
    comprobar("números de pàgina no són capítols",
              not [x for x in secs3 if x["tipo"] == "capitulo"], secs3)
    # Numeració sola consecutiva amb cos: sí que són capítols.
    texto4 = "\n\n".join("%d\n\n%s" % (n, prosa * 12)
                           for n in (1, 2, 3))
    secs4 = lc.dividir_en_secciones(texto4)
    comprobar("numeració sola consecutiva amb cos = capítols",
              len([x for x in secs4 if x["tipo"] == "capitulo"]) == 3,
              secs4)
    # PDF: acceptat amb motor, error clar sense motor/escanejat.
    try:
        lc.extraer_texto(b"%PDF-1.4 basura", nombre="x.pdf")
        comprobar("PDF corrupte: error clar", False)
    except ValueError as e:
        comprobar("PDF corrupte: error clar", bool(str(e)), e)
    # Entitats falses: paraula comuna capitalitzada i menció única fora.
    texto5 = ("Capítulo 1\n" + prosa * 4
              + "—Ya voy —dijo Clara. Ya era tarde y Clara lo sabía. "
              "Andrea miró a Clara y Clara sonrió a Andrea en Girona. "
              "El Uber frenó delante del hotel de Girona aquella noche.\n\n"
              "Capítulo 2\n" + prosa * 4
              + "—Ya voy —repitió Clara. Ya era de noche en Girona y "
              "Andrea esperaba a Clara junto al río de Girona. "
              "Clara abrazó a Andrea y Andrea guardó la carta.\n\n"
              "Capítulo 3\n" + prosa * 4
              + "Clara y Andrea volvieron a Girona. Andrea pensó en "
              "Clara y Clara pensó en Andrea toda la mañana en Girona.")
    universo, _estado, error = lc.analizar_libro(texto5, idioma="es")
    nombres = [x["datos"]["nombre"] for x in universo["personajes"]] \
        if universo else []
    comprobar("«Ya» no és personatge i menció única fora",
              error is None and "Ya" not in nombres
              and "Uber" not in nombres, nombres)
    comprobar("personatges reals sí que hi són",
              "Andrea" in nombres and "Clara" in nombres, nombres)
    # Gènere candidat: densitat baixa no afirma terror.
    texto6 = ("Capítulo 1\n" + prosa * 30
              + "Sintió miedo y temor en la oscuridad.\n\n"
              "Capítulo 2\n" + prosa * 30
              + "El miedo volvió con un fantasma de pesadilla.")
    universo6, _e, _err = lc.analizar_libro(texto6, idioma="es")
    comprobar("gènere candidat amb densitat baixa: cap",
              universo6["libro"]["genero_candidato"] is None,
              universo6["libro"]["genero_candidato"])


def main():
    pruebas_prova_real()
    print("== Llibres sintètics ca/es/en ==")
    u_es, e_es = _revisar_libro("es", LIBRO_ES, "es")
    _revisar_libro("ca", LIBRO_CA, "ca")
    _revisar_libro("en", LIBRO_EN, "en")

    # Data numèrica ambigua: mai ISO inventat.
    ambiguas = [c for c in u_es["cronologia"]
                if c["datos"]["valor_texto"] == "03/04/1998"]
    comprobar("es: data numèrica ambigua marcada dubtosa, sense ISO",
              len(ambiguas) == 1
              and ambiguas[0]["certeza"] == "dudosa"
              and ambiguas[0]["datos"]["valor_normalizado"] is None)

    print("== Pausa / represa ==")
    estado, error = lc.crear_estado(LIBRO_ES)
    comprobar("crear_estado sense error", error is None, str(error))
    copia_antes = copy.deepcopy(estado)
    parcial = lc.procesar(estado, max_capitulos=1)
    comprobar("procesar no muta l'estat d'entrada", estado == copia_antes)
    prog = lc.progreso(parcial)
    comprobar("progrés parcial real 1/3",
              prog["capitulos_completados"] == 1
              and prog["capitulos_pendientes"] == 2
              and not prog["completo"], str(prog))
    universo_parcial = lc.consolidar(parcial)
    comprobar("consolidació parcial marcada incompleta",
              universo_parcial["completo"] is False
              and len(universo_parcial["personajes"]) >= 1)
    guardado = lc.serializar_estado(parcial)
    reanudado = lc.deserializar_estado(guardado)
    comprobar("estat JSON serialitzable i reanudable",
              json.loads(guardado)["huella"] == parcial["huella"])
    final = lc.procesar(reanudado)
    universo_final = lc.consolidar(final)
    comprobar("represa == anàlisi sencera (mateix univers)",
              json.dumps(universo_final, sort_keys=True,
                         ensure_ascii=False)
              == json.dumps(u_es, sort_keys=True, ensure_ascii=False))
    try:
        manipulado = json.loads(guardado)
        manipulado["texto"] += " texto añadido a mano"
        lc.deserializar_estado(manipulado)
        comprobar("estat manipulat rebutjat per empremta", False)
    except ValueError:
        comprobar("estat manipulat rebutjat per empremta", True)

    print("== Evidència falsa ==")
    falso = copy.deepcopy(u_es)
    victima = falso["personajes"][0]
    for prueba in victima["pruebas"]:
        prueba["fragmento"] = "Esto no está en el libro de ninguna manera."
    validas, rechazadas = lc.validar_pruebas(falso, e_es)
    comprobar("prova falsa detectada", rechazadas >= 1,
              "r=%d" % rechazadas)
    limpio, rechazadas2 = lc.aplicar_validacion(falso, e_es)
    comprobar("proposta sense prova vàlida cau de l'univers",
              all(p["datos"]["nombre"] != victima["datos"]["nombre"]
                  for p in limpio["personajes"]) and rechazadas2 >= 1)
    falso2 = copy.deepcopy(u_es)
    andrea = _por_nombre(falso2["personajes"], "Andrea")[0]
    andrea["datos"]["afirmaciones"][0]["pruebas"][0]["fragmento"] = \
        "Andrea tenía 99 años según nadie."
    limpio2, _ = lc.aplicar_validacion(falso2, e_es)
    andrea2 = _por_nombre(limpio2["personajes"], "Andrea")[0]
    comprobar("afirmació amb prova falsa cau, la resta queda",
              all(a["valor"] != 99
                  for a in andrea2["datos"]["afirmaciones"])
              and len(andrea2["datos"]["afirmaciones"])
              == len(andrea["datos"]["afirmaciones"]) - 1)

    print("== DOCX / EPUB / TXT generats ==")
    docx = _docx_de_prueba()
    extraido = lc.extraer_texto(docx, "novela.docx")
    comprobar("DOCX: text i títol detectats",
              "Capítulo 1" in extraido["texto"]
              and extraido["titulo_detectado"] == "La llave de Girona")
    estado_docx, error = lc.crear_estado_desde_archivo(docx, "novela.docx")
    universo_docx = lc.consolidar(lc.procesar(estado_docx))
    comprobar("DOCX: llibre sencer analitzat",
              error is None
              and len(_por_nombre(universo_docx["personajes"],
                                  "Andrea")) == 1, str(error))
    epub = _epub_de_prueba()
    extraido = lc.extraer_texto(epub, "novela.epub")
    comprobar("EPUB: índex de navegació fora, capítols dins",
              "Capítulo 1" in extraido["texto"]
              and extraido["titulo_detectado"] == "La llave de Girona")
    estado_epub, error = lc.crear_estado_desde_archivo(epub, "novela.epub")
    universo_epub = lc.consolidar(lc.procesar(estado_epub))
    comprobar("EPUB: llibre sencer analitzat",
              error is None
              and len(_por_nombre(universo_epub["personajes"],
                                  "Andrea")) == 1, str(error))
    extraido = lc.extraer_texto(LIBRO_ES.encode("utf-8"), "novela.txt")
    comprobar("TXT: bytes UTF-8 llegits",
              extraido["formato"] == "txt"
              and "Capítulo 1" in extraido["texto"])
    for datos, nombre in ((b"esto no es un zip", "roto.docx"),
                          (b"esto no es un zip", "roto.epub"),
                          (b"texto", "roto.pdf")):
        try:
            lc.extraer_texto(datos, nombre)
            comprobar("fitxer invàlid %s rebutjat" % nombre, False)
        except ValueError:
            comprobar("fitxer invàlid %s rebutjat" % nombre, True)

    print("== Capítol amb error, capítol llarg, numeració sola ==")
    con_error = LIBRO_ES.replace(
        "Capítulo 2\nTres años después",
        "Capítulo 2\nAndrea llegó.\n\nCapítulo 3\nTres años después")
    estado, _ = lc.crear_estado(con_error)
    estado = lc.procesar(estado)
    prog = lc.progreso(estado)
    comprobar("capítol curt: error registrat, la resta continua",
              prog["capitulos_con_error"] == 1
              and prog["capitulos_completados"] == 3
              and prog["errores"][0]["error"], str(prog))
    comprobar("univers amb error marcat incomplet",
              lc.consolidar(estado)["completo"] is False)
    estado2 = lc.procesar(estado, reintentar_errores=True)
    comprobar("reintentar_errores torna a la cua (i torna a fallar)",
              lc.progreso(estado2)["capitulos_con_error"] == 1)

    parrafo = ("Andrea y Clara caminaban por Girona y Andrea hablaba "
               "con Clara del río de Girona aquella mañana. ")
    largo = ("Capítulo 1\n" + parrafo * 700
             + "\n\nCapítulo 2\n" + parrafo * 20)
    universo_largo, estado_largo, error = lc.analizar_libro(largo)
    comprobar("capítol de >60.000 caràcters analitzat per blocs",
              error is None
              and lc.progreso(estado_largo)["capitulos_completados"] == 2
              and _por_nombre(universo_largo["personajes"],
                              "Andrea")[0]["datos"]["apariciones"] > 700,
              str(error))

    numerado = ("1\n\n" + LIBRO_ES.split("Capítulo 1: La llegada\n")[1]
                .split("\n\nCapítulo 2")[0]
                + "\n\n2\n\n"
                + LIBRO_ES.split("Capítulo 2\n")[1])
    secciones = lc.dividir_en_secciones(numerado)
    comprobar("numeració sola en seqüència obre capítols",
              [s["numero"] for s in secciones] == [1, 2],
              str([(s["tipo"], s["numero"]) for s in secciones]))
    romano = LIBRO_ES.replace("Capítulo 1: La llegada", "Capítulo I") \
                     .replace("Capítulo 2", "Capítulo II")
    secciones = lc.dividir_en_secciones(romano)
    comprobar("numeració romana reconeguda",
              [s["numero"] for s in secciones
               if s["tipo"] == "capitulo"] == [1, 2])
    sin_titulos = (LIBRO_ES.split("Capítulo 1: La llegada\n")[1]
                   .replace("\n\nCapítulo 2\n", "\n\n"))
    secciones = lc.dividir_en_secciones(sin_titulos)
    comprobar("sense encapçalaments: una secció, confiança baixa",
              len(secciones) >= 1
              and secciones[0]["confianza"] <= 0.75)

    print("== Àlies i gènere: marcats, no inventats ==")
    alias = ("Capítulo 1\nAndrea Ruiz llegó a Girona de noche y Andrea "
             "Ruiz buscó a Clara en Girona. Andrea sonrió al ver a Clara "
             "y Andrea caminó con Clara por Girona hasta que Clara se "
             "marchó y Andrea se quedó sola en Girona pensando en Clara.")
    universo_alias, _, error = lc.analizar_libro(alias)
    nombres_alias = [p["datos"]["nombre"]
                     for p in universo_alias["personajes"]]
    comprobar("àlies possible marcat sense fusionar",
              error is None and "Andrea" in nombres_alias
              and "Andrea Ruiz" in nombres_alias
              and any(p["datos"].get("posibles_alias")
                      for p in universo_alias["personajes"]),
              str(nombres_alias))
    fantasia = ("Capítulo 1\nAndrea encontró la magia del reino y el "
                "dragón guardaba el hechizo de la bruja. Clara temía la "
                "magia y el dragón del reino, pero Andrea usó el "
                "hechizo y la magia venció al dragón. Clara abrazó a "
                "Andrea en el reino mientras la bruja huía de Girona.")
    universo_f, estado_f, _ = lc.analizar_libro(fantasia)
    genero = universo_f["libro"]["genero_candidato"]
    comprobar("gènere candidat inferit amb proves",
              genero is not None and genero["genero"] == "fantasía"
              and genero["certeza"] in ("inferida", "dudosa")
              and lc.validar_pruebas(universo_f, estado_f)[1] == 0,
              str(genero))
    comprobar("sense senyal de gènere, cap gènere afirmat",
              u_es["libro"]["genero_candidato"] is None
              or u_es["libro"]["genero_candidato"]["certeza"] == "dudosa")

    print("\n%d/%d proves correctes" % (len(OK), len(OK) + len(FALLOS)))
    if FALLOS:
        for nombre, detalle in FALLOS:
            print("  FALLO: %s %s" % (nombre, detalle))
        return 1
    return 0


def _docx_de_prueba():
    parrafos = LIBRO_ES.split("\n\n")
    cuerpo = "".join(
        "<w:p><w:r><w:t xml:space=\"preserve\">%s</w:t></w:r></w:p>"
        % p.replace("&", "&amp;").replace("<", "&lt;")
        for p in parrafos if p.strip())
    documento = (
        "<?xml version=\"1.0\" encoding=\"UTF-8\"?>"
        "<w:document xmlns:w=\"http://schemas.openxmlformats.org/"
        "wordprocessingml/2006/main\"><w:body>%s</w:body></w:document>"
        % cuerpo)
    core = (
        "<?xml version=\"1.0\" encoding=\"UTF-8\"?>"
        "<cp:coreProperties xmlns:cp=\"http://schemas.openxmlformats.org/"
        "package/2006/metadata/core-properties\" "
        "xmlns:dc=\"http://purl.org/dc/elements/1.1/\">"
        "<dc:title>La llave de Girona</dc:title></cp:coreProperties>")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("[Content_Types].xml", "<Types/>")
        z.writestr("word/document.xml", documento)
        z.writestr("docProps/core.xml", core)
    return buf.getvalue()


def _epub_de_prueba():
    capitulo1 = LIBRO_ES.split("Capítulo 1: La llegada\n")[1] \
                        .split("\n\nCapítulo 2")[0]
    capitulo2 = LIBRO_ES.split("Capítulo 2\n")[1]

    def xhtml(titulo, texto):
        parrafos = "".join("<p>%s</p>" % p.replace("&", "&amp;")
                           for p in texto.split("\n\n") if p.strip())
        return ("<?xml version=\"1.0\" encoding=\"utf-8\"?>"
                "<html xmlns=\"http://www.w3.org/1999/xhtml\"><head>"
                "<title>La llave de Girona</title></head><body>"
                "<h1>%s</h1>%s</body></html>" % (titulo, parrafos))

    opf = (
        "<?xml version=\"1.0\" encoding=\"utf-8\"?>"
        "<package xmlns=\"http://www.idpf.org/2007/opf\" version=\"3.0\">"
        "<metadata xmlns:dc=\"http://purl.org/dc/elements/1.1/\">"
        "<dc:title>La llave de Girona</dc:title>"
        "<dc:language>es</dc:language></metadata>"
        "<manifest>"
        "<item id=\"nav\" href=\"nav.xhtml\" "
        "media-type=\"application/xhtml+xml\" properties=\"nav\"/>"
        "<item id=\"c1\" href=\"c1.xhtml\" "
        "media-type=\"application/xhtml+xml\"/>"
        "<item id=\"c2\" href=\"c2.xhtml\" "
        "media-type=\"application/xhtml+xml\"/>"
        "</manifest><spine><itemref idref=\"nav\"/>"
        "<itemref idref=\"c1\"/><itemref idref=\"c2\"/></spine></package>")
    container = (
        "<?xml version=\"1.0\"?>"
        "<container version=\"1.0\" xmlns=\"urn:oasis:names:tc:"
        "opendocument:xmlns:container\"><rootfiles>"
        "<rootfile full-path=\"OEBPS/content.opf\" "
        "media-type=\"application/oebps-package+xml\"/>"
        "</rootfiles></container>")
    nav = ("<?xml version=\"1.0\" encoding=\"utf-8\"?>"
           "<html xmlns=\"http://www.w3.org/1999/xhtml\" "
           "xmlns:epub=\"http://www.idpf.org/2007/ops\"><body>"
           "<nav epub:type=\"toc\"><ol>"
           "<li><a href=\"c1.xhtml\">Capítulo 1</a></li>"
           "<li><a href=\"c2.xhtml\">Capítulo 2</a></li>"
           "</ol></nav></body></html>")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("mimetype", "application/epub+zip")
        z.writestr("META-INF/container.xml", container)
        z.writestr("OEBPS/content.opf", opf)
        z.writestr("OEBPS/nav.xhtml", nav)
        z.writestr("OEBPS/c1.xhtml", xhtml("Capítulo 1: La llegada",
                                           capitulo1))
        z.writestr("OEBPS/c2.xhtml", xhtml("Capítulo 2", capitulo2))
    return buf.getvalue()


if __name__ == "__main__":
    sys.exit(main())
