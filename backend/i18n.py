# -*- coding: utf-8 -*-
"""i18n del servidor: traduce los textos que GENERA el backend.

Los informes de análisis (editorial, literario, autoría IA, corrección) se
componen en Python, así que la interfaz no puede traducirlos con sus
diccionarios. Este módulo es la capa equivalente del lado del servidor:

  - `fijar(codigo)`  — selecciona el idioma de la petición en curso.
  - `t(clave, **p)`  — devuelve el texto traducido con los parámetros.

El idioma lo manda el frontend en la cabecera `X-LDS-Idioma` (valor actual del
selector de idioma de la interfaz). Si no llega, se usa `Accept-Language` y, en
último término, español: un valor desconocido NO inventa idioma.

Uso: lds_i18n.t("ed_ritmo_media", n=media_frase)
"""

import threading

IDIOMAS = ("es", "ca", "en")
BASICO = "es"

# clave: (español, catalán, inglés)
T = {
    # ── Panel Consultes IA: análisis de imagen ───────────────────────
    "img_analisis_pictorico": (
        "Analiza esta imagen con un análisis pictórico: qué se ve, los "
        "sujetos y su acción, la composición, los colores dominantes, el "
        "estilo y el texto visible si lo hubiera. Di solo lo que se ve, sin "
        "inventar datos; si algo no se puede identificar con seguridad, "
        "indícalo.",
        "Analitza aquesta imatge amb una anàlisi pictogràfica: què es veu, "
        "els subjectes i la seva acció, la composició, els colors dominants, "
        "l'estil i el text visible si n'hi hagués. Digues només el que es veu, "
        "sense inventar dades; si alguna cosa no es pot identificar amb "
        "seguretat, indica-ho.",
        "Analyse this image as a pictographic analysis: what is shown, the "
        "subjects and their action, the composition, the dominant colours, "
        "the style and any visible text. Report only what is visible, "
        "without inventing details; if something cannot be identified with "
        "confidence, say so."),
    "img_sin_motor": (
        "No hay motor de visión disponible en el servidor, así que no se "
        "puede describir la imagen. El análisis local (OCR y metadatos) sí "
        "está completo más abajo.",
        "No hi ha cap motor de visió disponible al servidor, així que no es "
        "pot descriure la imatge. L'anàlisi local (OCR i metadades) sí que "
        "està complet més avall.",
        "No vision engine is available on the server, so the image cannot be "
        "described. The local analysis (OCR and metadata) is complete below."),
    "img_respuesta_ocr": (
        "No se reconoció texto en la imagen con tesseract (spa+cat+eng) y no "
        "hay motor de visión disponible. Puede ser una fotografía sin texto.",
        "No s'ha reconegut text a la imatge amb tesseract (spa+cat+eng) i no "
        "hi ha cap motor de visió disponible. Pot ser una fotografia sense "
        "text.",
        "No text was recognised in the image with tesseract (spa+cat+eng) and "
        "no vision engine is available. It may be a photograph without text."),
    "img_aviso_vision": (
        "El análisis pictófico no está disponible en este momento ({motivo}). "
        "Debajo queda el análisis local: OCR y metadatos.",
        "L'anàlisi pictogràfica no està disponible en aquest moment ({motivo}). "
        "A sota queda l'anàlisi local: OCR i metadades.",
        "The pictographic analysis is not available at the moment ({motivo}). "
        "The local analysis — OCR and metadata — is shown below."),
    "img_color_no_disponible": (
        "Colorear una foto en blanco y negro no está disponible en este "
        "momento. Puedes probar más tarde o avisar al administrador.",
        "Colorejar una foto en blanc i negre no està disponible en aquest "
        "moment. Pots provar-ho més tard o avisar l'administrador.",
        "Colourising a black-and-white photo is not available at the moment. "
        "You can try again later or let the administrator know."),
    # ── Análisis editorial: mensajes de cada indicador ──────────────
    "ed_ritmo_largas": (
        "Las oraciones tienden a ser largas (media de {n} palabras) con ritmo "
        "pausado; valora alternarlas con frases cortas en los momentos de tensión.",
        "Les oracions tendeixen a ser llargues (mitjana de {n} paraules) amb "
        "ritme pausat; valora alternar-les amb frases curtes als moments de tensió.",
        "Sentences tend to be long (average {n} words) with a measured pace; "
        "consider alternating them with short sentences at moments of tension."),
    "ed_ritmo_cortas": (
        "Predominan las oraciones cortas (media de {n} palabras); buen ritmo "
        "para la acción, aunque puede faltar matiz en escenas reflexivas.",
        "Predominen les oracions curtes (mitjana de {n} paraules); bon ritme per "
        "a l'acció, encara que pot mancar matís en escenes reflexives.",
        "Short sentences predominate (average {n} words); good pace for action, "
        "though reflective scenes may lack nuance."),
    "ed_ritmo_media": (
        "Longitud media de oración equilibrada ({n} palabras).",
        "Longitud mitjana d'oració equilibrada ({n} paraules).",
        "Balanced average sentence length ({n} words)."),
    "ed_dialogo_pct": (
        "El {n}% de las líneas contiene diálogo. Revisa que cada voz sea "
        "reconocible sin etiquetas.",
        "El {n}% de les línies conté diàleg. Revisa que cada veu sigui "
        "recognoscible sense etiquetes.",
        "{n}% of the lines contain dialogue. Check that each voice is "
        "recognisable without tags."),
    "ed_dialogo_no": (
        "No se detectan líneas de diálogo (rayas, comillas o guiones de inciso).",
        "No es detecten línies de diàleg (guionets, cometes o guions d'incís).",
        "No dialogue lines are detected (dashes, quotes or parenthetical dashes)."),
    "ed_estructura_n": (
        "{n} párrafos con longitud media de {media} palabras.",
        "{n} paràgrafs amb longitud mitjana de {media} paraules.",
        "{n} paragraphs with an average length of {media} words."),
    "ed_estructura_neutro": (
        "Texto sin división en varios párrafos; la estructura se valora como "
        "neutral.",
        "Text sense divisió en diversos paràgrafs; l'estructura es valora com a "
        "neutral.",
        "Text with no division into paragraphs; the structure is rated as neutral."),
    "ed_temp_n": (
        "{n} referencias temporales ({pct}% del texto){donde}. Con tan pocos "
        "marcadores el texto no permite valorar la secuencia: revisa tú el "
        "orden de los hechos.",
        "{n} referències temporals ({pct}% del text){donde}. Amb tan pocs "
        "marcadors el text no permet valorar la seqüència: revisa tu l'ordre "
        "dels fets.",
        "{n} temporal references ({pct}% of the text){donde}. With so few "
        "markers the text does not allow the sequence to be judged: check the "
        "order of events yourself."),
    "ed_temp_no": (
        "No se detectan referencias temporales: el texto no permite valorar la "
        "secuencia (no es prueba de que haya saltos).",
        "No es detecten referències temporals: el text no permet valorar la "
        "seqüència (no és prova que hi hagi salts).",
        "No temporal references detected: the text does not allow the sequence "
        "to be judged (this is not proof of jumps)."),
    "ed_esp_n": (
        "{n} marcadores espaciales ({pct}% del texto){donde}. Revisa la "
        "continuidad geográfica entre escenas.",
        "{n} marcadors espacials ({pct}% del text){donde}. Revisa la "
        "continuïtat geogràfica entre escenes.",
        "{n} spatial markers ({pct}% of the text){donde}. Check the geographic "
        "continuity between scenes."),
    "ed_esp_no": (
        "No se detectan marcadores espaciales: la ubicación de las escenas "
        "queda poco definida (no es prueba de incoherencia).",
        "No es detecten marcadors espacials: la ubicació de les escenes queda "
        "poc definida (no és prova d'incohèrencia).",
        "No spatial markers detected: the location of the scenes is not well "
        "defined (this is not proof of incoherence)."),
    "ed_pers_si": (
        "Posibles personajes (pista estadística, no verificado): {lista}",
        "Possibles personatges (pista estadística, no verificada): {lista}",
        "Possible characters (statistical clue, unverified): {lista}"),
    "ed_pers_no": (
        "Sin nombres propios recurrentes detectados.",
        "Sense noms propis recurrents detectats.",
        "No recurring proper names detected."),
    "ed_rep_ok": (
        "Sin repeticiones relevantes de vocabulario.",
        "Sense repeticions rellevants de vocabulari.",
        "No significant vocabulary repetitions."),
    "ed_rep_frec": (
        "Repeticiones frecuentes: {lista}. Revísalas en contexto: no siempre "
        "son errores. Los nombres propios y los encabezados de capítulo están "
        "excluidos de esta lista.",
        "Repeticions freqüents: {lista}. Revisa-les en context: no sempre són "
        "errors. Els noms propis i els encapçalaments de capítol queden "
        "exclosos d'aquesta llista.",
        "Frequent repetitions: {lista}. Review them in context: they are not "
        "always errors. Proper names and chapter headings are excluded from "
        "this list."),
    "ed_desc": (
        "El léxico descriptivo supone un {pct}% del texto ({n} marcas).",
        "El lèxic descriptiu suposa un {pct}% del text ({n} marques).",
        "Descriptive lexis accounts for {pct}% of the text ({n} marks)."),

    # ── Análisis editorial: recomendaciones por indicador ───────────
    "ed_rec_ritmo": (
        "Alterna frases largas y cortas para modular el ritmo.",
        "Alterna frases llargues i curtes per modular el ritme.",
        "Alternate long and short sentences to vary the pace."),
    "ed_rec_dialogo": (
        "Asegura diálogos con función dramática y voz diferenciada.",
        "Assegura diàlegs amb funció dramàtica i veu diferenciada.",
        "Ensure dialogue has a dramatic function and a distinct voice."),
    "ed_rec_estructura": (
        "Revisa el equilibrio y la función de los capítulos.",
        "Revisa l'equilibri i la funció dels capítols.",
        "Review the balance and function of the chapters."),
    "ed_rec_temp": (
        "Mantén una secuencia temporal clara entre escenas.",
        "Mantín una seqüència temporal clara entre escenes.",
        "Keep a clear temporal sequence between scenes."),
    "ed_rec_esp": (
        "Cuida la continuidad espacial entre escenas.",
        "Cuida la continuïtat espacial entre escenes.",
        "Take care of the spatial continuity between scenes."),
    "ed_rec_pers": (
        "Los personajes deben aparecer con contexto reconocible.",
        "Els personatges han d'aparèixer amb context recognoscible.",
        "Characters should appear with recognisable context."),
    "ed_rec_rep": (
        "Revisa repeticiones en contexto narrativo.",
        "Revisa repeticions en context narratiu.",
        "Review repetitions in narrative context."),
    "ed_rec_desc": (
        "La descripción debe tener función narrativa concreta.",
        "La descripció ha de tenir funció narrativa concreta.",
        "Description should have a concrete narrative function."),

    # ── Diagnóstico global del editorial ────────────────────────────
    "ed_diag_global": (
        "Los indicadores editoriales producen una valoración orientativa "
        "global de {n}/10. Esta cifra resume señales de distintos análisis y "
        "no sustituye la lectura literaria del manuscrito.",
        "Els indicadors editorials produeixen una valoració orientativa global "
        "de {n}/10. Aquesta xifra resumeix senyals de diferents anàlisis i no "
        "substitueix la lectura literària del manuscrit.",
        "The editorial indicators produce an overall indicative score of "
        "{n}/10. This figure summarises signals from several analyses and does "
        "not replace a literary reading of the manuscript."),
    "ed_diag_rec_frases": (
        "Revisar la variación de la longitud de las oraciones.",
        "Revisar la variació de la longitud de les oracions.",
        "Review the variation in sentence length."),
    "ed_diag_rec_dialogo": (
        "Revisar la función narrativa y distribución del diálogo.",
        "Revisar la funció narrativa i distribució del diàleg.",
        "Review the narrative function and distribution of dialogue."),
    "ed_diag_rec_caps": (
        "Revisar la función y equilibrio de los capítulos.",
        "Revisar la funció i l'equilibri dels capítols.",
        "Review the function and balance of the chapters."),
    "ed_diag_rec_rep": (
        "Revisar las repeticiones detectadas en contexto.",
        "Revisar les repeticions detectades en context.",
        "Review the repetitions detected in context."),
    "ed_diag_ok": (
        "No aparecen indicadores globales especialmente bajos; conviene "
        "centrarse en las escenas que más se aparten de la media.",
        "No apareixen indicadors globals especialment baixos; convé centrar-se "
        "en les escenes que més s'aparten de la mitjana.",
        "No overall indicator appears especially low; it is worth focusing on "
        "the scenes that depart most from the average."),
    "ed_conviene": (
        "Conviene revisar {clave}: {texto}",
        "Convé revisar {clave}: {texto}",
        "Worth reviewing {clave}: {texto}"),
    "ed_frases_ok": (
        "Sin frases repetidas de forma consecutiva en el manuscrito.",
        "Sense frases repetides de forma consecutiva al manuscrit.",
        "No consecutive repeated sentences in the manuscript."),
    "ed_frases_rep": (
        "Frases repetidas: {lista}",
        "Frases repetides: {lista}",
        "Repeated sentences: {lista}"),

    # ── Nombres de indicador (aviso «Conviene revisar X») ───────────
    "ed_clave_ritmo": ("ritmo", "ritme", "pace"),
    "ed_clave_dialogo": ("diálogo", "diàleg", "dialogue"),
    "ed_clave_estructura": ("estructura", "estructura", "structure"),
    "ed_clave_temp": ("coherencia temporal", "coherència temporal",
                      "temporal coherence"),
    "ed_clave_esp": ("coherencia espacial", "coherència espacial",
                     "spatial coherence"),
    "ed_clave_pers": ("personajes", "personatges", "characters"),
    "ed_clave_rep": ("repeticiones", "repeticions", "repetitions"),
    "ed_clave_desc": ("descripción", "descripció", "description"),

    # ── Temas de la lista de comprobación (checklist) ───────────────
    "ed_tema_temp": ("Coherencia temporal", "Coherència temporal",
                     "Temporal coherence"),
    "ed_tema_esp": ("Coherencia espacial", "Coherència espacial",
                    "Spatial coherence"),
    "ed_tema_pers": ("Personajes", "Personatges", "Characters"),
    "ed_tema_frases": ("Frases repetidas", "Frases repetides",
                       "Repeated sentences"),

    # ── Escenas: nombre de cada categoría ───────────────────────────
    "esc_romanticas": ("Escenas románticas", "Escenes romàntiques",
                       "Romantic scenes"),
    "esc_explicitas": ("Escenas explícitas", "Escenes explícites",
                       "Explicit scenes"),
    "esc_humor": ("Humor", "Humor", "Humour"),
    "esc_terror": ("Terror / tensión", "Terror / tensió",
                   "Horror / suspense"),
    "esc_drama": ("Drama", "Drama", "Drama"),
    "esc_accion": ("Acción", "Acció", "Action"),
    "esc_reflexion": ("Reflexión / introspección", "Reflexió / introspecció",
                      "Reflection / introspection"),
    "esc_otras": ("Otras", "Altres", "Other"),
    "esc_dialogo": ("Diálogo", "Diàleg", "Dialogue"),
    "esc_desc": ("Descripción", "Descripció", "Description"),

    # ── Análisis literario: cajas del informe ───────────────────────
    "lit_resumen": ("Resumen del análisis", "Resum de l'anàlisi",
                    "Analysis summary"),
    "lit_resumen_lista": (
        "Se han encontrado los siguientes tipos de elementos:",
        "S'han trobat els següents tipus d'elements:",
        "The following types of elements were found:"),
    "lit_click_detalle": (
        "Haz clic sobre cualquier elemento resaltado para consultar su detalle.",
        "Fes clic sobre qualsevol element ressaltat per consultar-ne el detall.",
        "Click any highlighted element to see its detail."),
    "lit_resumen_vacio": (
        "No se han detectado elementos literarios específicos.",
        "No s'han detectat elements literaris específics.",
        "No specific literary elements detected."),
    "lit_dup": ("Palabras duplicadas seguidas", "Paraules duplicades seguides",
                "Consecutive repeated words"),
    "lit_dup_txt": (
        "{lista} — pueden ser erratas, pero también una repetición "
        "intencionada (énfasis, diálogo, leitmotiv): revísalas en su contexto "
        "antes de eliminarlas.",
        "{lista} — poden ser errades, però també una repetició intencionada "
        "(èmfasi, diàleg, leitmotiv): revisa-les en el seu context abans "
        "d'eliminar-les.",
        "{lista} — they may be typos, but also an intentional repetition "
        "(emphasis, dialogue, leitmotif): review them in context before "
        "deleting them."),
    "lit_frases_recurso": (
        "recurso narrativo", "recurs narratiu", "narrative device"),
    "lit_frases_defecto": (
        "acumulación por revisar", "acumulació per revisar",
        "accumulation to review"),
    "lit_frases_repetidas": ("Frases o párrafos repetidos",
                             "Frases o paràgrafs repetits",
                             "Repeated sentences or paragraphs"),
    "lit_vocab_frec": ("Vocabulario frecuente a revisar",
                       "Vocabulari freqüent a revisar",
                       "Frequent vocabulary to review"),
    "lit_vocab_txt": (
        "{lista} — revísalas en contexto, no siempre son errores.",
        "{lista} — revisa-les en context, no sempre són errors.",
        "{lista} — review them in context; they are not always errors."),
    "lit_nombres_frec": ("Nombres propios frecuentes", "Noms propis freqüents",
                         "Frequent proper names"),
    "lit_nombres_txt": (
        "{lista} — es normal en narrativa, no se consideran repeticiones "
        "de estilo.",
        "{lista} — és normal en narrativa, no es consideren repeticions "
        "d'estil.",
        "{lista} — this is normal in narrative; they are not counted as "
        "stylistic repetitions."),
    "lit_titulo_generico": ("Análisis literario", "Anàlisi literària",
                            "Literary analysis"),
    "lit_leyenda_vacia": (
        "No se han detectado categorías literarias específicas.",
        "No s'han detectat categories literàries específiques.",
        "No specific literary categories detected."),
    "lit_final_intro": (
        "El análisis ha localizado distintos patrones de lenguaje y estilo en "
        "el texto. Los resaltados permiten revisarlos directamente sobre el "
        "manuscrito.",
        "L'anàlisi ha localitzat diferents patrons de llenguatge i d'estil al "
        "text. Els ressaltats permeten revisar-los directament sobre el "
        "manuscrit.",
        "The analysis has found various language and style patterns in the "
        "text. The highlights let you review them directly on the manuscript."),
    "lit_final_vacio": (
        "No se han localizado patrones literarios específicos con los "
        "criterios actuales.",
        "No s'han localitzat patrons literaris específics amb els criteris "
        "actuals.",
        "No specific literary patterns were found with the current criteria."),
    "lit_rep_txt": (
        "{n} palabras presentan una frecuencia relevante. Esto no implica que "
        "sean errores.",
        "{n} paraules presenten una freqüència rellevant. Això no implica que "
        "siguin errors.",
        "{n} words show a relevant frequency. This does not mean they are "
        "errors."),
    "lit_frecuencia_txt": (
        "{n} palabras destacan por su frecuencia.",
        "{n} paraules destaquen per la seva freqüència.",
        "{n} words stand out for their frequency."),
    "lit_modismos_txt": (
        "{n} expresiones idiomáticas detectadas.",
        "{n} expressions idiomàtiques detectades.",
        "{n} idiomatic expressions detected."),
    "lit_latinismos_txt": (
        "{n} conservados sin traducir.",
        "{n} conservats sense traduir.",
        "{n} left untranslated."),
    "lit_dup_final": (
        "{n} (p. ej. «extraño extraño»). Suelen ser erratas: están "
        "resaltadas en el manuscrito.",
        "{n} (p. ex. «estrany estrany»). Solen ser errades: estan "
        "ressaltades al manuscrit.",
        "{n} (e.g. “strange strange”). They are usually typos: they are "
        "highlighted in the manuscript."),
    "lit_frases_final": (
        "{n} segmentos aparecen más de una vez. Puede ser intencional "
        "(un leitmotiv) o un descuido: revísalas.",
        "{n} segments apareixen més d'una vegada. Pot ser intencional (un "
        "leitmotiv) o un descuit: revisa-les.",
        "{n} segments appear more than once. It may be intentional (a "
        "leitmotif) or an oversight: review them."),
    "lit_legibilidad": (
        "Legibilidad: {n}/100 ({nivel}). Fórmula según el idioma del "
        "texto (Fernández-Huerta en español, Szigriszt-Pazos adaptada "
        "en catalán, Flesch en inglés); no valora la calidad literaria.",
        "Llegibilitat: {n}/100 ({nivel}). Fórmula segons l'idioma del "
        "text (Fernández-Huerta en castellà, Szigriszt-Pazos adaptada "
        "en català, Flesch en anglès); no valora la qualitat literària.",
        "Readability: {n}/100 ({nivel}). Formula by text language "
        "(Fernández-Huerta for Spanish, adapted Szigriszt-Pazos for "
        "Catalan, Flesch for English); it does not judge literary "
        "quality."),
    "lit_mattr": (
        "Riqueza léxica (MATTR): {n}. Proporción de palabras distintas en "
        "ventanas de 100 palabras; valores altos indican vocabulario variado.",
        "Riquesa lèxica (MATTR): {n}. Proporció de paraules diferents en "
        "finestres de 100 paraules; valors alts indiquen vocabulari variat.",
        "Lexical richness (MATTR): {n}. Proportion of distinct words in "
        "100-word windows; high values indicate varied vocabulary."),
    "lit_mattr_alta": (
        "La riqueza léxica es alta: el texto evita la repetición de "
        "palabras frecuentes.",
        "La riquesa lèxica és alta: el text evita la repetició de paraules "
        "freqüents.",
        "Lexical richness is high: the text avoids repeating frequent words."),
    "lit_mattr_baja": (
        "La riqueza léxica es moderada o baja: conviene revisar el "
        "vocabulario repetido.",
        "La riquesa lèxica és moderada o baixa: convé revisar el vocabulari "
        "repetit.",
        "Lexical richness is moderate or low: the repeated vocabulary is "
        "worth reviewing."),
    "lit_apariciones": ("{n} apariciones", "{n} aparicions",
                        "{n} occurrences"),
    "lit_apariciones_dist": (" ({n} elementos distintos)",
                             " ({n} elements diferents)",
                             " ({n} distinct elements)"),

    # ── Niveles de legibilidad ──────────────────────────────────────
    "niv_muy_facil": ("muy fácil", "molt fàcil", "very easy"),
    "niv_facil": ("fácil", "fàcil", "easy"),
    "niv_algo_facil": ("algo fácil", "una mica fàcil", "somewhat easy"),
    "niv_normal": ("normal", "normal", "normal"),
    "niv_dificil": ("difícil", "difícil", "difficult"),
    "niv_muy_dificil": ("muy difícil (académico)", "molt difícil (acadèmic)",
                        "very difficult (academic)"),

    # ── Literario: nombres de categoría (leyenda y detalle) ─────────
    "cat_repeticiones": ("palabras repetidas", "paraules repetides",
                         "repeated words"),
    "cat_duplicados": ("palabras duplicadas seguidas",
                       "paraules duplicades seguides",
                       "consecutive repeated words"),
    "cat_frecuencia": ("palabras con frecuencia especialmente alta",
                       "paraules amb freqüència especialment alta",
                       "words with especially high frequency"),
    "cat_coloquialismos": ("coloquialismos", "col·loquialismes",
                           "colloquialisms"),
    "cat_vulgarismos": ("vulgarismos o insultos", "vulgarismes o insults",
                        "vulgarisms or insults"),
    "cat_tecnicismos": ("tecnicismos", "tecnicismes", "technical terms"),
    "cat_cultismos": ("cultismos o voces cultas", "cultismes o veus cultes",
                      "learned words"),
    "cat_latinismos": ("latinismos", "latinismes", "Latinisms"),
    "cat_modismos": ("modismos o frases hechas", "modismes o frases fetes",
                     "idioms or set phrases"),
    "cat_arcaismos": ("arcaísmos", "arcaismes", "archaisms"),
    "cat_extranjerismos": ("extranjerismos", "extranjerismes",
                           "foreign words"),
    "cat_terminos_recientes": ("términos recientes", "termes recents",
                               "recent terms"),
    "eq_coloquialismos": ("coloquialismos", "col·loquialismes",
                          "colloquialisms"),
    "eq_vulgarismos": ("vulgarismos", "vulgarismes", "vulgarisms"),
    "eq_tecnicismos": ("tecnicismos", "tecnicismes", "technical terms"),
    "eq_cultismos": ("cultismos", "cultismes", "learned words"),
    "eq_latinismos": ("latinismos (crudos y adaptados)",
                      "latinismes (crus i adaptats)",
                      "Latinisms (raw and adapted)"),
    "eq_modismos": ("modismos o frases hechas", "modismes o frases fetes",
                    "idioms or set phrases"),
    "def_coloquialismos": (
        "Vocabulario cotidiano e informal, propio del habla diaria.",
        "Vocabulari quotidià i informal, propi de la parla diària.",
        "Everyday, informal vocabulary, typical of daily speech."),
    "def_vulgarismos": (
        "Palabras soeces o insultos: valora si encajan en el registro.",
        "Paraules grolleres o insults: valora si encaixen en el registre.",
        "Crude words or insults: judge whether they fit the register."),
    "def_tecnicismos": (
        "Términos especializados de un campo del saber.",
        "Termes especialitzats d'un camp del saber.",
        "Specialised terms from a field of knowledge."),
    "def_cultismos": (
        "Voces cultas o literarias, poco frecuentes en el uso común.",
        "Veus cultes o literàries, poc freqüents en l'ús comú.",
        "Learned or literary words, uncommon in everyday use."),
    "def_latinismos": (
        "Expresiones latinas conservadas sin traducir.",
        "Expressions llatines conservades sense traduir.",
        "Latin expressions preserved untranslated."),
    "def_modismos": (
        "Expresiones hechas cuyo sentido no es literal.",
        "Expressions fetes el sentit de les quals no és literal.",
        "Set expressions whose meaning is not literal."),
    "def_arcaismos": (
        "Palabras antiguas, en desuso o de sabor literario.",
        "Paraules antigues, en desús o de sabor literari.",
        "Old words, obsolete or with a literary flavour."),
    "def_extranjerismos": (
        "Préstamos de otras lenguas sin adaptar o adaptados.",
        "Manlleus d'altres llengües sense adaptar o adaptats.",
        "Borrowings from other languages, unadapted or adapted."),
    "def_terminos_recientes": (
        "Neologismos ligados a la tecnología y la cultura digital.",
        "Neologismes lligats a la tecnologia i la cultura digital.",
        "Neologisms tied to technology and digital culture."),
    "def_duplicados": (
        "Una palabra repetida inmediatamente después de sí misma. Casi "
        "siempre es un descuido; si es un énfasis buscado, déjala.",
        "Una paraula repetida immediatament després d'ella mateixa. Gairebé "
        "sempre és un descuit; si és un èmfasi buscat, deixa-la.",
        "A word repeated immediately after itself. Almost always an "
        "oversight; if it is a deliberate emphasis, leave it."),
    "def_repeticiones": (
        "Palabras que aparecen con frecuencia; no son errores en sí.",
        "Paraules que apareixen amb freqüència; no són errors en si.",
        "Words that appear frequently; they are not errors in themselves."),
    "def_frecuencia": (
        "Palabras con frecuencia especialmente alta en el texto.",
        "Paraules amb freqüència especialment alta al text.",
        "Words with especially high frequency in the text."),

    # ── Análisis de autoría IA ──────────────────────────────────────
    "ia_motivo_humano": (
        "El texto muestra variabilidad marcada en la longitud de las "
        "oraciones y un perfil léxico irregular, patrones más habituales en "
        "escritura humana.",
        "El text mostra variabilitat marcada en la longitud de les oracions i "
        "un perfil lèxic irregular, patrons més habituals en escriptura "
        "humana.",
        "The text shows marked variability in sentence length and an irregular "
        "lexical profile, patterns more common in human writing."),
    "ia_motivo_ia": (
        "Uniformidad en la longitud de las oraciones, conectores frecuentes y "
        "vocabulario regular: perfil más habitual en generación automática.",
        "Uniformitat en la longitud de les oracions, connectors freqüents i "
        "vocabulari regular: perfil més habitual en generació automàtica.",
        "Uniform sentence length, frequent connectors and regular vocabulary: "
        "a profile more common in automatic generation."),
    "ia_motivo_amb": (
        "Las señales analizadas no se decantan claramente hacia un origen "
        "humano o automático.",
        "Els senyals analitzats no es decanten clarament cap a un origen humà "
        "o automàtic.",
        "The analysed signals do not lean clearly towards a human or an "
        "automatic origin."),
    "ia_exp_variabilidad": (
        "Desviación típica de la longitud de las oraciones frente a su media. "
        "Mide regularidad del ritmo, no calidad literaria.",
        "Desviació típica de la longitud de les oracions respecte de la seva "
        "mitjana. Mesura regularitat del ritme, no qualitat literària.",
        "Standard deviation of sentence length relative to its mean. It "
        "measures regularity of pace, not literary quality."),
    "ia_exp_ttr": (
        "Proporción de palabras distintas sobre el total (en textos largos, "
        "media de ventanas de 100 palabras). Mide variedad de vocabulario, ni "
        "originalidad ni estilo.",
        "Proporció de paraules diferents sobre el total (en textos llargs, "
        "mitjana de finestres de 100 paraules). Mesura varietat de vocabulari, "
        "ni originalitat ni estil.",
        "Proportion of distinct words over the whole (in long texts, an "
        "average over 100-word windows). It measures vocabulary variety, "
        "neither originality nor style."),
    "ia_exp_inicios": (
        "Oraciones que empiezan por la misma palabra no funcional (p. ej. el "
        "mismo sujeto al abrir frase). Indica monotonía de arranque.",
        "Oracions que comencen per la mateixa paraula no funcional (p. ex. el "
        "mateix subjecte en obrir frase). Indica monotonia d'arrencada.",
        "Sentences that start with the same non-functional word (e.g. the same "
        "subject opening a sentence). It indicates monotonous openings."),
    "ia_exp_conectores": (
        "Conectores discursivos por cada cien palabras. Mide densidad de "
        "enlaces, no sofisticación del texto.",
        "Connectors discursius per cada cent paraules. Mesura densitat "
        "d'enllaços, no sofisticació del text.",
        "Discourse connectors per hundred words. It measures link density, not "
        "textual sophistication."),
    "ia_lim_1": (
        "Es una estimación estadística orientativa, no un veredicto "
        "de autoría.",
        "És una estimació estadística orientativa, no un veredicte "
        "d'autoria.",
        "It is an indicative statistical estimate, not a verdict on "
        "authorship."),
    "ia_lim_2": (
        "Los textos breves o muy regulares (listas, fichas técnicas) producen "
        "señales poco fiables.",
        "Els textos breus o molt regulars (llistes, fitxes tècniques) produeixen "
        "senyals poc fiables.",
        "Short or very regular texts (lists, data sheets) produce unreliable "
        "signals."),
    "ia_lim_3": (
        "No analiza contenido, intención ni fuentes: solo rasgos medibles "
        "de estilo.",
        "No analitza contingut, intenció ni fonts: només trets mesurables "
        "d'estil.",
        "It does not analyse content, intent or sources: only measurable style "
        "features."),
    "ia_lim_4": (
        "Un texto humano puede parecer automático y viceversa; revise siempre "
        "el motivo y las evidencias.",
        "Un text humà pot semblar automàtic i viceversa; revisi sempre el "
        "motiu i les evidències.",
        "A human text may look automatic and vice versa; always check the "
        "reasoning and the evidence."),
    "ia_ev_inicios": (
        "{n} frases de NARRACIÓN empiezan por «{palabra}». No se cuentan "
        "aquí encabezados ni diálogos.",
        "{n} frases de NARRACIÓ comencen per «{paraula}». No es compten "
        "aquí encapçalaments ni diàlegs.",
        "{n} NARRATION sentences start with “{word}”. Headings and "
        "dialogue are not counted here."),
    "ia_ev_caps": (
        "{n} encabezados de capítulo. No computan como arranques de frase "
        "narrativa.",
        "{n} encapçalaments de capítol. No es compten com a arrencades de "
        "frase narrativa.",
        "{n} chapter headings. They do not count as narrative sentence "
        "openings."),
    "ia_ev_dialogo": (
        "{n} intervenciones de diálogo, separadas de la narración en "
        "el análisis.",
        "{n} intervencions de diàleg, separades de la narració a "
        "l'anàlisi.",
        "{n} dialogue turns, kept apart from narration in the analysis."),
    "ia_ev_revisar": (
        "Revisar si la repetición de arranque es intencional (anáfora) o "
        "descuido.",
        "Revisar si la repetició d'arrencada és intencional (anàfora) o "
        "descuit.",
        "Check whether the repeated opening is intentional (anaphora) or an "
        "oversight."),
    "ia_ev_conectores": (
        "{n} conectores en {m} palabras.",
        "{n} connectors en {m} paraules.",
        "{n} connectors in {m} words."),
    "ia_ev_frases": (
        "Frases entre {a} y {b} palabras; media {m} de desviación relativa.",
        "Frases entre {a} i {b} paraules; mitjana {m} de desviació relativa.",
        "Sentences between {a} and {b} words; mean {m} relative deviation."),
    "ia_proveedor": (
        "Motor estilométrico LibraryDS (heurística local)",
        "Motor estilomètric LibraryDS (heurística local)",
        "LibraryDS stylometric engine (local heuristic)"),

    "lit_frecuencia_lbl": ("Frecuencia especialmente alta",
                           "Freqüència especialment alta",
                           "Especially high frequency"),
    "lit_legibilidad_lbl": ("Legibilidad", "Llegibilitat",
                            "Readability"),
    "lit_legibilidad_txt": (
        "Mide sílabas por palabra y frases por palabra; no valora la calidad "
        "literaria.",
        "Mesura síl·labes per paraula i frases per paraula; no valora la "
        "qualitat literària.",
        "It measures syllables per word and sentences per word; it does not "
        "judge literary quality."),
    "lit_mattr_lbl": ("Riqueza léxica (MATTR)", "Riquesa lèxica (MATTR)",
                      "Lexical richness (MATTR)"),
    "lit_mattr_txt": (
        "Proporción de palabras distintas en ventanas de 100 palabras; valores "
        "altos indican vocabulario variado.",
        "Proporció de paraules diferents en finestres de 100 paraules; valors "
        "alts indiquen vocabulari variat.",
        "Proportion of distinct words in 100-word windows; high values indicate "
        "varied vocabulary."),
    "err_no_hay_texto_analizar": ("No hay texto para analizar",
                                  "No hi ha text per analitzar",
                                  "There is no text to analyse"),
    "err_no_hay_texto_literario": ("No hay texto para el análisis literario",
                                   "No hi ha text per a l'anàlisi literària",
                                   "There is no text for the literary analysis"),
    "err_no_hay_texto_corregir": ("No hay texto para corregir",
                                  "No hi ha text per corregir",
                                  "There is no text to correct"),
    "err_no_hay_texto_ia": ("No hay texto para análisis IA",
                            "No hi ha text per a l'anàlisi d'IA",
                            "There is no text for AI analysis"),
    "lit_sin_texto_html": (
        "<p><b>{titulo}</b></p><p>No hay texto para analizar.</p>",
        "<p><b>{títol}</b></p><p>No hi ha text per analitzar.</p>",
        "<p><b>{title}</b></p><p>There is no text to analyse.</p>"),
    "lit_sin_texto_plano": ("No hay texto para analizar.",
                            "No hi ha text per analitzar.",
                            "There is no text to analyse."),
    "lit_resumen_detectadas": (
        "Se han detectado {n} categorías de elementos literarios que pueden "
        "merecer revisión.",
        "S'han detectat {n} categories d'elements literaris que poden merèixer "
        "revisió.",
        "{n} categories of literary elements that may be worth reviewing were "
        "detected."),
    # ── nombres de idioma (los muestra la interfaz; el idioma detectado se
    #    nombra en el idioma de la INTERFAZ, no en el suyo propio) ──────
    "lang_es": ("Español", "Espanyol", "Spanish"),
    "lang_ca": ("Catalán", "Català", "Catalan"),
    "lang_en": ("Inglés", "Anglès", "English"),
    "lang_eu": ("Euskera", "Euskera", "Basque"),
    "lang_gl": ("Galego", "Gallec", "Galician"),
    "lang_fr": ("Francés", "Francès", "French"),
    "lang_de": ("Alemán", "Alemany", "German"),
    "lang_it": ("Italiano", "Italià", "Italian"),
    "lang_pt": ("Portugués", "Portuguès", "Portuguese"),
    "lang_ja": ("Japonés", "Japonès", "Japanese"),
    "lang_zh": ("Chino", "Xinès", "Chinese"),
    "lang_ar": ("Árabe", "Àrab", "Arabic"),
    "lang_ru": ("Ruso", "Rus", "Russian"),
    "lang_ko": ("Coreano", "Coreà", "Korean"),
    "lang_hi": ("Hindi", "Hindi", "Hindi"),
    "lang_nl": ("Neerlandés", "Neerlandès", "Dutch"),
    "lang_sv": ("Sueco", "Suec", "Swedish"),
    "lang_tr": ("Turco", "Turc", "Turkish"),
    "lang_pl": ("Polaco", "Polonès", "Polish"),
    "lang_vi": ("Vietnamita", "Vietnamita", "Vietnamese"),
    "lang_id": ("Indonesio", "Indonesi", "Indonesian"),
    "lang_th": ("Tailandés", "Tailandès", "Thai"),
    "lang_fi": ("Finés", "Finès", "Finnish"),
    "lang_da": ("Danés", "Danès", "Danish"),
    "lang_cs": ("Checo", "Txec", "Czech"),
    "lang_he": ("Hebreo", "Hebreu", "Hebrew"),
    "err_no_hay_texto_analizar_extra": ("No hay texto que analizar.",
                                        "No hi ha text per analitzar.",
                                        "There is no text to analyse."),
    "err_texto_demasiado_largo": (
        "El texto supera el límite de {limite} caracteres.",
        "El text supera el límit de {limite} caràcters.",
        "The text exceeds the limit of {limite} characters."),
    # ── v3.10.0 · indicadores derivados del motor de 6 capas ─────────
    "ed_ritmo_vivo": (
        "Ritmo vivo: desviación de {var} palabras con media de {media}.",
        "Ritme viu: desviació de {var} paraules amb mitjana de {media}.",
        "Lively rhythm: deviation of {var} words with an average of {media}."),
    "ed_ritmo_regular": (
        "Ritmo regular: media de {media} palabras con variación de {var}.",
        "Ritme regular: mitjana de {media} paraules amb variació de {var}.",
        "Regular rhythm: average of {media} words with a variation of {var}."),
    "ed_ritmo_monotono": (
        "Ritmo monótono: variación baja ({var}) con media de {media} palabras.",
        "Ritme monòton: variació baixa ({var}) amb mitjana de {media} paraules.",
        "Monotonous rhythm: low variation ({var}) with an average of "
        "{media} words."),
    "ed_dialogo_bien": (
        "Diálogo equilibrado: el {n}% de las palabras es diálogo "
        "({lineas} intervenciones).",
        "Diàleg equilibrat: el {n}% de les paraules és diàleg "
        "({lineas} intervencions).",
        "Balanced dialogue: {n}% of the words are dialogue "
        "({lineas} interventions)."),
    "ed_dialogo_poco": (
        "Diálogo escaso: solo el {n}% de las palabras es diálogo "
        "({lineas} intervenciones).",
        "Diàleg escàs: només el {n}% de les paraules és diàleg "
        "({lineas} intervencions).",
        "Scarce dialogue: only {n}% of the words are dialogue "
        "({lineas} interventions)."),
    "ed_dialogo_excesivo": (
        "Diálogo muy denso: el {n}% de las palabras es diálogo; la narración "
        "puede quedar desdibujada ({lineas} intervenciones).",
        "Diàleg molt dens: el {n}% de les paraules és diàleg; la narració "
        "pot quedar desdibuixada ({lineas} intervencions).",
        "Very dense dialogue: {n}% of the words are dialogue; the narration "
        "may lose shape ({lineas} interventions)."),
    "ed_estructura_caps": (
        "{caps} capítulos y {escenas} escenas detectados por encabezados y "
        "marcas de escena del propio texto.",
        "{caps} capítols i {escenes} escenes detectats per capçaleres i "
        "marques d'escena del propi text.",
        "{caps} chapters and {escenas} scenes detected from headings and "
        "scene markers in the text itself."),
    "ed_estructura_pocos": (
        "Solo {caps} capítulos detectados con {escenas} escenas: revisa si el "
        "manuscrito contiene más divisiones marcadas.",
        "Només {caps} capítols detectats amb {escenes} escenes: revisa si el "
        "manuscrit conté més divisions marcades.",
        "Only {caps} chapters detected with {escenas} scenes: check whether "
        "the manuscript has more marked divisions."),
    "ed_estructura_sin_caps": (
        "Sin encabezados de capítulo detectados ({escenes} escenas): la "
        "división puede no estar marcada en el texto.",
        "Sense capçaleres de capítol detectades ({escenes} escenes): la "
        "divisió pot no estar marcada en el text.",
        "No chapter headings detected ({escenas} scenes): the division may "
        "not be marked in the text."),
    "ed_estructura_frag": (
        " Aviso: {escenas} escenas para {caps} capítulos; la detección puede "
        "haber partido en exceso.",
        " Avís: {escenes} escenes per a {caps} capítols; la detecció pot "
        "haver partit en excés.",
        " Warning: {escenas} scenes for {caps} chapters; detection may have "
        "split too much."),
    "ed_temp_sin_dato": (
        "Sin marcadores temporales en el manuscrito: la coherencia temporal "
        "no se puede valorar con evidencia.",
        "Sense marcadors temporals al manuscrit: la coherència temporal no es "
        "pot valorar amb evidència.",
        "No temporal markers in the manuscript: temporal coherence cannot be "
        "assessed with evidence."),
    "ed_temp_hitos": (
        "{n} hitos temporales detectados con {saltos} cambios de tramo; sin "
        "contradicciones candidatas.",
        "{n} fites temporals detectades amb {saltos} canvis de tram; sense "
        "contradiccions candidates.",
        "{n} temporal milestones detected with {saltos} stage changes; no "
        "candidate contradictions."),
    "ed_temp_contrad": (
        "{n} posibles contradicciones temporales marcadas como CANDIDATAS: "
        "requieren revisión humana antes de afirmar nada.",
        "{n} possibles contradiccions temporals marcades com a CANDIDATES: "
        "requereixen revisió humana abans d'affirmar res.",
        "{n} possible temporal contradictions marked as CANDIDATES: they "
        "require human review before any claim."),
    "ed_esp_sin_dato": (
        "Sin referencias espaciales detectadas: la coherencia espacial no se "
        "puede valorar con evidencia.",
        "Sense referències espacials detectades: la coherència espacial no es "
        "pot valorar amb evidència.",
        "No spatial references detected: spatial coherence cannot be assessed "
        "with evidence."),
    "ed_esp_lugares": (
        "{n} lugares detectados con {despl} desplazamientos entre escenas; "
        "sin contradicciones candidatas.",
        "{n} llocs detectats amb {despl} desplaçaments entre escenes; sense "
        "contradiccions candidates.",
        "{n} locations detected with {despl} moves between scenes; no "
        "candidate contradictions."),
    "ed_esp_contrad": (
        "{n} entradas de escena sin transición marcadas como CANDIDATAS: "
        "requieren revisión humana antes de afirmar nada.",
        "{n} entrades d'escena sense transició marcades com a CANDIDATES: "
        "requereixen revisió humana abans d'affirmar res.",
        "{n} scene entries without transition marked as CANDIDATES: they "
        "require human review before any claim."),
    "ed_pers_cero": (
        "Sin nombres propios recurrentes: no se detectan personajes en el "
        "manuscrito.",
        "Sense noms propis recurrents: no es detecten personatges al "
        "manuscrit.",
        "No recurring proper names: no characters detected in the "
        "manuscript."),
    "ed_pers_nota": (
        " Es una pista estadística sobre el texto, no una verdad absoluta.",
        " És una pista estadística sobre el text, no una veritat absoluta.",
        " This is a statistical clue about the text, not absolute truth."),
    "ed_pers_uno": (
        "Personaje principal detectado: {nombre} ({menciones} menciones).",
        "Personatge principal detectat: {nombre} ({menciones} mencions).",
        "Main character detected: {nombre} ({menciones} mentions)."),
    "ed_pers_varios": (
        "{n} personajes detectados: {lista}.",
        "{n} personatges detectats: {lista}.",
        "{n} characters detected: {lista}."),
    "ed_pers_concentr": (
        " Aviso: {nombre} concentra más del 60 % de las menciones.",
        " Avís: {nombre} concentra més del 60 % de les mencions.",
        " Warning: {nombre} concentrates over 60% of the mentions."),
    "ed_pers_sin_ev": (
        " Sin evidencia textual para: {lista}.",
        " Sense evidència textual per a: {lista}.",
        " No textual evidence for: {lista}."),
    "ed_rep_frases": (
        " {n} frases se repiten 3 o más veces.",
        " {n} frases es repeteixen 3 o més vegades.",
        " {n} sentences repeat 3 or more times."),
    "ed_desc_orac": (
        "Descripción presente en el {pct}% de las oraciones ({n} oraciones "
        "con percepción o afecto).",
        "Descripció present en el {pct}% de les oracions ({n} oracions amb "
        "percepció o afecte).",
        "Description present in {pct}% of the sentences ({n} sentences with "
        "perception or affect)."),
    # ── v3.10.0 · recomendaciones contextuales ────────────────────────
    "ed_rec_ritmo_bajo": (
        "Con media de {media} palabras por oración, alterna periodos largos "
        "con frases cortas en los momentos clave.",
        "Amb mitjana de {media} paraules per oració, alterna períodes llargs "
        "amb frases curtes en els moments clau.",
        "With an average of {media} words per sentence, alternate long "
        "periods with short sentences at key moments."),
    "ed_rec_dialogo_poco": (
        "Añade intervenciones de diálogo donde ahora solo hay narración "
        "(hoy el {n}% de las palabras).",
        "Afegeix intervencions de diàleg on ara només hi ha narració "
        "(avui el {n}% de les paraules).",
        "Add dialogue where there is only narration today "
        "(currently {n}% of the words)."),
    "ed_rec_dialogo_excesivo": (
        "Equilibra el diálogo ({n}% de las palabras) con narración de "
        "contexto entre intervencions.",
        "Equilibra el diàleg ({n}% de les paraules) amb narració de context "
        "entre intervencions.",
        "Balance the dialogue ({n}% of the words) with contextual narration "
        "between interventions."),
    "ed_rec_estructura_caps": (
        "Marca los capítulos con un encabezado claro para que la estructura "
        "sea detectable y navegable.",
        "Marca els capítols amb una capçalera clara perquè l'estructura sigui "
        "detectable i navegable.",
        "Mark chapters with a clear heading so the structure is detectable "
        "and navigable."),
    "ed_rec_temp_contrad": (
        "Revisa las {n} contradicciones temporales candidatas contra el "
        "manuscrito antes de cambiar nada.",
        "Revisa les {n} contradiccions temporals candidates contra el "
        "manuscrit abans de canviar res.",
        "Review the {n} candidate temporal contradictions against the "
        "manuscript before changing anything."),
    "ed_rec_temp_dato": (
        "Añade marcadores temporales (días, horas, estaciones) si la "
        "cronología es importante para la trama.",
        "Afegeix marcadors temporals (dies, hores, estacions) si la "
        "cronologia és important per a la trama.",
        "Add temporal markers (days, hours, seasons) if chronology matters "
        "to the plot."),
    "ed_rec_esp_contrad": (
        "Revisa las {n} entradas de escena sin transición: puede faltar un "
        "indicador de lugar.",
        "Revisa les {n} entrades d'escena sense transició: pot faltar un "
        "indicador de lloc.",
        "Review the {n} scene entries without transition: a location cue "
        "may be missing."),
    "ed_rec_esp_dato": (
        "Añade referencias de lugar al cambiar de escena para facilitar el "
        "seguimiento espacial.",
        "Afegeix referències de lloc en canviar d'escena per facilitar el "
        "seguiment espacial.",
        "Add location references when changing scenes to aid spatial "
        "tracking."),
    "ed_rec_pers_cero": (
        "Nombra a los personajes en sus primeras apariciones para que el "
        "lector pueda seguirlos.",
        "Nomena els personatges en les seves primeres aparicions perquè el "
        "lector pugui seguir-los.",
        "Name characters at their first appearances so readers can follow "
        "them."),
    "ed_rec_pers_concentr": (
        "Reparte la presencia: {nombre} acapara las menciones; da presencia "
        "al resto del reparto.",
        "Reparteix la presència: {nombre} acapara les mencions; dona "
        "presència a la resta del repartiment.",
        "Spread the presence: {nombre} dominates the mentions; give the rest "
        "of the cast some presence."),
    "ed_rec_rep_frases": (
        "Revisa las {n} frases repetidas: si son deliberadas, déjalas; si no, "
        "varíalas.",
        "Revisa les {n} frases repetides: si són deliberades, deixa-les; si "
        "no, varia-les.",
        "Review the {n} repeated sentences: if deliberate, keep them; "
        "otherwise, vary them."),
    "ed_rec_desc_baja": (
        "Añade detalles sensoriales en las escenas que lo necesiten (hoy "
        "{pct}% de oraciones con percepción).",
        "Afegeix detalls sensorials a les escenes que ho necessitin (avui "
        "{pct}% d'oracions amb percepció).",
        "Add sensory detail to the scenes that need it (currently {pct}% of "
        "sentences with perception)."),
    # ── v3.10.0 · auditoría y contraste con IA ────────────────────────
    "ed_tema_aud": ("Auditoría del análisis", "Auditoria de l'anàlise",
                    "Analysis audit"),
    "ed_aud_ok": ("Sin alertas de auditoría: todas las comprobaciones "
                  "crucian.",
                  "Sense alertes d'auditoria: totes les comprovacions "
                  "quadren.",
                  "No audit alerts: all key checks agree."),
    "ed_audt_sin_evidencia": ("análisis sin evidencia",
                              "anàlisi sense evidència",
                              "analysis without evidence"),
    "ed_audt_concentrada": ("presencia concentrada", "presència concentrada",
                            "concentrated presence"),
    "ed_audt_fragmentacion": ("posible fragmentación",
                              "possible fragmentació",
                              "possible fragmentation"),
    "ed_audt_otro": ("otra alerta", "una altra alerta", "other alert"),
    "ed_aud_alertas": (
        "{n} alertas de auditoría ({tipos}); revisa el análisis antes de "
        "apoyarte en él.",
        "{n} alertes d'auditoria ({tipos}); revisa l'anàlisi abans de "
        "recórrer-hi.",
        "{n} audit alerts ({tipos}); review the analysis before relying "
        "on it."),
    "ed_tema_ia": (
        "Contraste con IA (NVIDIA Step 5)", "Contrast amb IA (NVIDIA Step 5)",
        "AI contrast (NVIDIA Step 5)"),
          # ── Análisis literario (v3.11.0): detalle por categoría e indicadores ──
      "lit_detalle_apariciones_una": (
        "1 aparición", "1 aparició", "1 occurrence"),
    "lit_detalle_apariciones_varias": (
        "{n} apariciones", "{n} aparicions", "{n} occurrences"),
    "lit_detalle_distintas_una": (
        "1 elemento distinto", "1 element diferent", "1 distinct item"),
    "lit_detalle_distintas_varios": (
        "{n} elementos distintos", "{n} elements diferents",
        "{n} distinct items"),
    "lit_detalle_apariciones": (
          "{apariciones} apariciones ({distintas} elementos distintos)",
          "{apariciones} aparicions ({distintas} elements distints)",
          "{apariciones} occurrences ({distintas} distinct items)"),
      "lit_detalle_caps": (
          "capítulos {caps}",
          "capítols {caps}",
          "chapters {caps}"),
      "lit_resumen_dups": (
        "{n} apariciones. {matiz}",
        "{n} aparicions. {matiz}",
        "{n} occurrences. {matiz}"),
    "lit_resumen_dups_matiz": (
        "Suelen ser erratas, pero una repetición inmediata también puede ser "
        "un énfasis, una cita o la voz de un personaje: revísala en su "
        "contexto antes de cambiarla.",
        "Solen ser errades, però una repetició immediata també pot ser un "
        "èmfasi, una cita o la veu d'un personatge: revisa-la en el seu "
        "context abans de canviar-la.",
        "They are usually slips, but an immediate repetition can also be "
        "emphasis, a quotation or a character's voice: review it in context "
        "before changing it."),
    "lit_frases_final_detalle": (
          "{recurso} funcionan como recurso narrativo y {defecto} conviene "
          "revisarlas por acumulación en el mismo capítulo.",
          "{recurso} funcionen com a recurs narratiu i {defecto} convé revisar-"
          "les per acumulació en el mateix capítol.",
          "{recurso} work as narrative devices and {defecto} are worth "
          "reviewing for accumulation within the same chapter."),
      "ind_legibilidad": (
          "Índice de Fernández-Huata sobre sílabas y oraciones: mide la "
          "facilidad de lectura, no la calidad literaria.",
          "Índex de Fernández-Huata sobre síl·labes i oracions: mesura la "
          "facilitat de lectura, no la qualitat literària.",
          "Fernández-Huata index over syllables and sentences: it measures "
          "ease of reading, not literary quality."),
      "ind_riqueza": (
          "Media móvil de palabras únicas (MATTR): variedad del vocabulario "
          "a lo largo del texto. Un valor alto no implica mejor escritura.",
          "Mitjana móvil de paraules úniques (MATTR): varietat del vocabulari "
          "al llarg del text. Un valor alt no implica millor escriptura.",
          "Moving average of unique words (MATTR): vocabulary variety across "
          "the text. A high value does not imply better writing."),
      "ind_elementos": (
          "Total de marcas por categoría. Incluye todas las apariciones, "
          "también las que no son errores.",
          "Total de marques per categoria. Inclou totes les aparicions, també "
          "les que no són errors.",
          "Total marks by category. Includes every occurrence, including "
          "those that are not errors."),
      "ind_duplicados": (
          "Palabras repetidas seguidas y pleonasmos localizados.",
          "Paraules repetides seguides i pleonasmes localitzats.",
          "Immediately repeated words and located pleonasms."),
      "ind_frases": (
          "Frases que se repiten; se distingue la repetición con función "
          "narrativa de la acumulación en un mismo capítulo.",
          "Frases que es repeteixen; es distingeix la repetició amb funció "
          "narrativa de l'acumulació en un mateix capítol.",
          "Sentences that repeat; narrative repetition is distinguished from "
          "accumulation within a single chapter."),
      "lit_ia_lectura": (
          "Lectura literaria de la IA (Step 5)",
          "Lectura literària de la IA (Step 5)",
          "Literary reading by AI (Step 5)"),
"ed_ia_contraste": (
        "La lectura de la IA coincide en {coinciden} de {total} aspectos "
        "con el motor local.",
        "La lectura de la IA coincideix en {coinciden} de {total} aspectes "
        "amb el motor local.",
        "The AI reading matches the local engine in {coinciden} of {total} "
        "aspects."),
    "ed_ia_discrepa": (
        "La IA discrepa en {n} aspectos del motor local: se muestran las dos "
        "lecturas, sin elegir una en silencio.",
        "La IA discrepa en {n} aspectes del motor local: es mostren les dues "
        "lectures, sense triar-ne una en silenci.",
        "The AI differs from the local engine in {n} aspects: both readings "
        "are shown, none chosen silently."),
    "ed_ia_no_disponible": (
        "IA no disponible en este entorno: análisis completado solo con el "
        "motor local.",
        "IA no disponible en aquest entorn: anàlisi completat només amb el "
        "motor local.",
        "AI unavailable in this environment: analysis completed with the "
        "local engine only."),
    "ed_ia_error": (
        "La IA no respondió (motivo: {motivo}); el análisis local queda "
        "publicado igual.",
        "La IA no ha respost (motiu: {motivo}); l'anàlisi local es publica "
        "igualment.",
        "The AI did not respond (reason: {motivo}); the local analysis is "
        "published anyway."),
    # ── v3.10.0 · nombres de categorías de escena ya traducibles ──────
    "esc_romanticas_frase": (
        "Escenas románticas", "Escenes romàntiques", "Romantic scenes"),
    # ── Traducción (v3.15.0): mensajes que genera el motor ─────────
      "trad_err_no_texto": (
          "No hay texto para traducir.",
          "No hi ha text per traduir.",
          "There is no text to translate."),
      "trad_aviso_mismo_idioma": (
          "El idioma de origen y de destino son el mismo.",
          "L'idioma d'origen i de destí són el mateix.",
          "Source and target languages are the same."),
      "trad_aviso_no_detectado": (
          "No se pudo determinar el idioma de origen con seguridad. "
          "Selecciónalo manualmente y vuelve a traducir.",
          "No s'ha pogut determinar l'idioma d'origen amb seguretat. "
          "Selecciona'l manualment i torna a traduir.",
          "The source language could not be determined safely. "
          "Choose it manually and translate again."),
      "trad_err_idioma_no_soportado": (
          "Idioma no soportado: {idioma}.",
          "Idioma no suportat: {idioma}.",
          "Unsupported language: {idioma}."),
      "trad_err_gratuito_no_cubre": (
          "el motor gratuito no cubre el par {origen}→{destino}",
          "el motor gratuït no cobreix el parell {origen}→{destino}",
          "the free engine does not cover the {origen}→{destino} pair"),
      "trad_err_gratuito_limite": (
          "MyMemory rechazó la consulta (límite diario de uso o texto no permitido)",
          "MyMemory ha rebutjat la consulta (límit diari d'ús o text no permès)",
          "MyMemory rejected the request (daily usage limit or disallowed text)"),
      "trad_err_gratuito_red": (
          "Sin conexión con MyMemory (red caída o tiempo de espera agotado)",
          "Sense connexió amb MyMemory (xarxa caiguda o temps d'espera esgotat)",
          "No connection to MyMemory (network down or timeout)"),
      "trad_err_gratuito_ilegible": (
          "Respuesta ilegible de MyMemory",
          "Resposta il·legible de MyMemory",
          "Unreadable response from MyMemory"),
      "trad_err_gratuito_vacio": (
          "el motor gratuito devolvió una traducción vacía",
          "el motor gratuït ha retornat una traducció buida",
          "the free engine returned an empty translation"),
      "trad_err_gratuito_http": (
          "MyMemory respondió con error HTTP {codigo}",
          "MyMemory ha respost amb error HTTP {codigo}",
          "MyMemory responded with HTTP error {codigo}"),
      "trad_err_llm_json": (
          "el proveedor no devolvió un JSON válido",
          "el proveïdor no ha retornat un JSON vàlid",
          "the provider did not return valid JSON"),
      "trad_err_llm_vacio": (
          "el proveedor devolvió una traducción vacía",
          "el proveïdor ha retornat una traducció buida",
          "the provider returned an empty translation"),
      "trad_err_llm_red": (
          "error de red con el proveedor",
          "error de xarxa amb el proveïdor",
          "network error with the provider"),
      "trad_err_llm_sin_respuesta": (
          "el proveedor no responde",
          "el proveïdor no respon",
          "the provider does not respond"),
      "trad_nota_truncamiento": (
          "El texto supera los {limite} caracteres del motor gratuito: se han "
          "traducido solo los primeros {limite}; el resto queda sin traducir.",
          "El text supera els {limite} caràcters del motor gratuït: se n'han "
          "traduït només els primers {limite}; la resta queda sense traduir.",
          "The text exceeds the free engine's {limite} character limit: only "
          "the first {limite} characters were translated; the rest is not."),
      "trad_nota_degradado": (
          "El motor contextual no estuvo disponible ({motivo}); se usó el "
          "gratuito, que traduce de forma literal.",
          "El motor contextual no va estar disponible ({motivo}); s'ha usat el "
          "gratuït, que tradueix de forma literal.",
          "The contextual engine was unavailable ({motivo}); the free engine, "
          "which translates literally, was used instead."),
      "trad_nota_sin_instrucciones": (
          "El motor gratuito traduce de forma literal: las instrucciones de "
          "registro y las expresiones idiomáticas las aplica el motor contextual.",
          "El motor gratuït tradueix de forma literal: les instruccions de "
          "registre i les expressions idiomàtiques les aplica el motor contextual.",
          "The free engine translates literally: register instructions and "
          "idiomatic expressions are applied by the contextual engine."),
      "trad_aviso_integridad_parrafos": (
          "La traducción tiene muchos menos párrafos que el original "
          "({n} de {total}): revisa que no se haya perdido contenido.",
          "La traducció té molts menys paràgrafs que l'original "
          "({n} de {total}): revisa que no s'hagi perdut contingut.",
          "The translation has far fewer paragraphs than the original "
          "({n} of {total}): check that no content was lost."),
      "trad_aviso_alfabeto": (
          "El resultado no contiene escritura {alfabeto}: puede que la "
          "traducción no se haya producido en el idioma esperado.",
          "El resultat no conté escriptura {alfabeto}: pot ser que la "
          "traducció no s'hagi produït en l'idioma esperat.",
          "The result does not contain {alfabeto} script: the translation may "
          "not be in the expected language."),
      "trad_aviso_residuo": (
          "Parte del texto de origen aparece sin traducir en el resultado "
          "({n} de {total} frases). Revisa el resultado.",
          "Part del text d'origen apareix sense traduir al resultat "
          "({n} de {total} frases). Revisa el resultat.",
          "Part of the source text appears untranslated in the result "
          "({n} of {total} sentences). Check the result."),
      "trad_motor_llm": (
          "Motor contextual (expresiones idiomáticas, registro y lenguas clásicas).",
          "Motor contextual (expressions idiomàtiques, registre i llengües clàssiques).",
          "Contextual engine (idiomatic expressions, register and classical languages)."),
      "trad_motor_gratuito": (
          "Motor gratuito: traduce de forma literal, sin expresiones idiomáticas.",
          "Motor gratuït: tradueix de forma literal, sense expressions idiomàtiques.",
          "Free engine: literal translation, without idiomatic expressions."),
      "trad_nota_literal_argos": (
          "El motor local (Argos) traduce de forma literal: las expresiones "
          "idiomáticas y el registro fino los aporta el motor contextual.",
          "El motor local (Argos) tradueix de forma literal: les expressions "
          "idiomàtiques i el registre fi els aporta el motor contextual.",
          "The local engine (Argos) translates literally: idiomatic "
          "expressions and fine register come from the contextual engine."),
      "trad_nota_pivote": (
          "Traducido con lengua intermedia (inglés): puede perderse matiz; "
          "el motor contextual evita este paso.",
          "Traduït amb llengua intermitjana (anglès): pot perdre's matís; "
          "el motor contextual evita aquest pas.",
          "Translated through an intermediate language (English): nuance may "
          "be lost; the contextual engine avoids this step."),
      "trad_err_argos_no_cubre": (
          "el motor local no cubre el par {origen}→{destino}",
          "el motor local no cobreix el parell {origen}→{destino}",
          "the local engine does not cover the {origen}→{destino} pair"),
      "trad_aviso_clasico_gratuito": (
          "Lenguas clásicas traducidas con motor externo: la morfología "
          "latina/griega solo la analizan los motores especializados.",
          "Llengües clàssiques traduïdes amb motor extern: la morfologia "
          "llatina/grega només l'analitzen els motors especialitzats.",
          "Classical languages translated with an external engine: Latin and "
          "Greek morphology is only analysed by the specialised engines."),
      "trad_err_argos_no_operativo": (
          "el motor local (Argos) no está operativo: {detalle}",
          "el motor local (Argos) no està operatiu: {detalle}",
          "the local engine (Argos) is not operational: {detalle}"),
      "trad_motor_auto": (
          "Automático (mejor motor disponible)",
          "Automàtic (millor motor disponible)",
          "Automatic (best available engine)"),
      "trad_motor_llm_opc": (
          "Contextual (IA del servidor)",
          "Contextual (IA del servidor)",
          "Contextual (server AI)"),
      "trad_motor_argos_opc": (
          "Local gratuito (Argos)",
          "Local gratuït (Argos)",
          "Free local (Argos)"),
      "trad_motor_apertium_opc": (
          "Local gratuito es↔ca (Apertium)",
          "Local gratuït es↔ca (Apertium)",
          "Free local es↔ca (Apertium)"),
      "trad_nota_literal_apertium": (
          "El motor local (Apertium) traduce de forma literal: las expresiones "
          "idiomáticas y el registro fino los aporta el motor contextual.",
          "El motor local (Apertium) tradueix de forma literal: les expressions "
          "idiomàtiques i el registre fi els aporta el motor contextual.",
          "The local engine (Apertium) translates literally: idiomatic "
          "expressions and fine register come from the contextual engine."),
      "trad_nota_degradado_local": (
          "El motor contextual no estuvo disponible ({motivo}); se usó el "
          "motor local {motor}, sin cuota.",
          "El motor contextual no va estar disponible ({motivo}); s'ha usat el "
          "motor local {motor}, sense quota.",
          "The contextual engine was unavailable ({motivo}); the local "
          "{motor} engine, without quota, was used instead."),
      "trad_aviso_desconocidas": (
          "{n} palabras no estaban en el diccionario local y quedan sin "
          "traducir (p. ej. {ejemplos}). Revísalas.",
          "{n} paraules no eren al diccionari local i queden sense traduir "
          "(p. ex. {ejemplos}). Revisa-les.",
          "{n} words were not in the local dictionary and remain untranslated "
          "(e.g. {ejemplos}). Please review them."),
      "trad_nota_arcaico": (
          "Castellano arcaico detectado: se normalizaron las formas medievales "
          "(non, nin, ca, aquestas…) antes de traducir; el registro antiguo "
          "no se conserva en el destino.",
          "Castellà arcaic detectat: s'han normalitzat les formes medievals "
          "(non, nin, ca, aquestas…) abans de traduir; el registre antic no "
          "es conserva en el destí.",
          "Archaic Spanish detected: medieval forms (non, nin, ca, aquestas…) "
          "were normalised before translating; the old register is not kept "
          "in the target."),
      "trad_nota_anglicismos": (
          "{n} anglicismos se tradujeron por su equivalente (meeting → "
          "reunión, deadline → fecha límite…).",
          "{n} anglicismes s'han traduït pel seu equivalent (meeting → "
          "reunió, deadline → data límit…).",
          "{n} anglicisms were translated by their equivalent (meeting → "
          "reunión/reunió, deadline → fecha límite/data límit…)."),
      "trad_err_apertium_no_cubre": (
          "el motor local Apertium solo cubre es↔ca, no {origen}→{destino}",
          "el motor local Apertium només cobreix es↔ca, no {origen}→{destino}",
          "the local Apertium engine only covers es↔ca, not {origen}→{destino}"),
      "trad_err_llm_http": (
          "el proveedor respondió con error HTTP {codigo}",
          "el proveïdor ha respost amb error HTTP {codigo}",
          "the provider responded with HTTP error {codigo}"),
      "trad_motor_gratuito_opc": (
          "MyMemory (externo, con cuota)",
          "MyMemory (extern, amb quota)",
          "MyMemory (external, rate-limited)"),
      "trad_motor_ninguno": (
          "No hay motor disponible para esta combinación de idiomas.",
          "No hi ha motor disponible per a aquesta combinació d'idiomes.",
          "No engine is available for this language pair."),
    # ── Criterios literarios de Escritor (v3.20.2) ─────────────────────
    # Motivos que PUBLICAN los detectores de calidad_literaria.py. Viven aquí
    # (y no en frontend/idiomas) porque los genera el BACKEND.
    "lit_ritmo_monotono": (
        "{n} frases con longitud muy parecida (media {media} palabras): la "
        "cadencia no varía. Puede ser intencional; compruébalo.",
        "{n} frases amb longitud molt semblant (mitjana {media} paraules): la "
        "cadència no varia. Pot ser intencional; comprova-ho.",
        "{n} sentences of very similar length (average {media} words): the "
        "rhythm does not vary. It may be intentional; check it."),
    "lit_ritmo_ahogado": (
        "{n} de {total} frases pasan de 35 palabras: el ritmo se ahoga. "
        "Partir alguna puede dar aire.",
        "{n} de {total} frases passen de 35 paraules: el ritme s'ofega. "
        "Partir-ne alguna pot donar aire.",
        "{n} of {total} sentences run over 35 words: the rhythm suffocates. "
        "Splitting one may give it air."),
    "lit_apertura_repetida": (
        "{n} frases empiezan por «{palabra}». Si es anáfora deliberada, es "
        "voz del autor; si no, uniformiza la cadencia.",
        "{n} frases comencen per «{palabra}». Si és anàfora deliberada, és "
        "veu de l'autor; si no, uniformitza la cadència.",
        "{n} sentences start with \"{palabra}\". If it is deliberate "
        "anaphora, it is the author's voice; if not, it flattens the rhythm."),
    "lit_lenguaje_generico": (
        "{n} de {total} palabras son abstractores ({pct}%): el texto se "
        "vuelve genérico. Sustituir algunas por datos concretos lo acercaría "
        "al lector.",
        "{n} de {total} paraules són abstractores ({pct}%): el text es torna "
        "genèric. Substituir-ne algunes per dades concretes l'acostaria al "
        "lector.",
        "{n} of {total} words are abstractions ({pct}%): the text turns "
        "generic. Replacing some with concrete detail would bring the reader "
        "closer."),
    "lit_estereotipo": (
        "«{patron}» es una fórmula muy usada: si no buscas ese eco, conviene "
        "reformularla.",
        "«{patron}» és una fórmula molt usada: si no busques aquest eco, "
        "convé reformular-la.",
        "\"{patron}\" is a very common formula: unless you want that echo, "
        "it is worth rewording it."),
    "lit_transicion_repetida": (
        "«{patron}» aparece {n} veces: la estructura se vuelve mecánica. "
        "Variar el enlace airearía los párrafos.",
        "«{patron}» apareix {n} vegades: l'estructura es torna mecànica. "
        "Variar l'enllaç airejaria els paràgrafs.",
        "\"{patron}\" appears {n} times: the structure turns mechanical. "
        "Varying the link would give the paragraphs air."),
    "lit_explica_en_vez_de_mostrar": (
        "«{patron}» resume el estado interior. Mostrarlo con un detalle "
        "concreto suele acercar más al lector; decide tú si es lo que buscas.",
        "«{patron}» resumeix l'estat interior. Mostrar-ho amb un detall "
        "concret sol acostar més al lector; decideix tu si és el que busques.",
        "\"{patron}\" sums up an inner state. Showing it through a concrete "
        "detail usually brings the reader closer; it is your call."),
    "lit_prosa_violenta": (
        "«{patron}»: intensidad sin hecho. Si es la voz del texto, déjala; si "
        "no, mostrar el hecho concreto acerca más al lector.",
        "«{patron}»: intensitat sense fet. Si és la veu del text, deixa-la; si "
        "no, mostrar el fet concret acosta més al lector.",
        "\"{patron}\": intensity without fact. If it is the voice of the "
        "piece, keep it; if not, showing the concrete fact brings the reader "
        "closer."),
    "lit_adverbios_cadena": (
        "{n} adverbios en «-mente» en la misma frase: la cadena pesa. Puede "
        "ser intencional; compruébalo.",
        "{n} adverbis en «-ment» a la mateixa frase: la cadena pesa. Pot ser "
        "intencional; comprova-ho.",
        "{n} \"-ly\" adverbs in the same sentence: the chain weighs. It may "
        "be intentional; check it."),
    "lit_dialogo_uniforme": (
        "«{verbo}» aparece {n} de {total} incidencias de diálogo: las voces se "
        "uniformizan. Alternar el verbo (o quitarlo donde se sobreentienda) "
        "las diferenciaría.",
        "«{verbo}» apareix {n} de {total} incidències de diàleg: les veus "
        "s'uniformitzen. Alternar el verb (o treure'l on s'entengui) les "
        "diferenciaria.",
        "\"{verbo}\" appears in {n} of {total} dialogue tags: the voices "
        "blend together. Varying the verb (or dropping it where it is "
        "implied) would set them apart."),
    "lit_registro_mezclado": (
        "La frase mezcla registro formal y coloquial. Si es la voz de un "
        "personaje, es un acierto; si no, desentona.",
        "La frase barreja registre formal i col·loquial. Si és la veu d'un "
        "personatge, és un encert; si no, desentona.",
        "The sentence mixes formal and colloquial register. If it is a "
        "character's voice, it works; if not, it clashes."),

  }

_local = threading.local()

def fijar(codigo):
    """Selecciona el idioma de la petición en curso (hilo actual)."""
    cod = (codigo or "").strip().lower()[:2]
    _local.codigo = cod if cod in IDIOMAS else BASICO


def actual():
    return getattr(_local, "codigo", BASICO)


def t(_clave, **params):
    """Texto traducido de `_clave` con los parámetros sustituidos.

    Una clave desconocida o un parámetro ausente nunca rompen el informe: se
    devuelve el español con los huecos que se hayan podido rellenar.

    El primer parámetro se llama `_clave` (y no `clave`) para que las llamadas
    puedan usar `clave=` como marcador de posición sin colisión.
    """
    trio = T.get(_clave)
    if trio is None:
        return str(_clave)
    idx = IDIOMAS.index(actual()) if actual() in IDIOMAS else 0
    texto = trio[idx]
    for nombre, valor in params.items():
        texto = texto.replace("{" + nombre + "}", str(valor))
    return texto


def de_cabeceras(cabeceras):
    """Idioma solicitado por el cliente: cabecera propia y luego Accept-Language.

    No se inventa idioma: si nada de eso llega, se devuelve None y el llamador
    decide (por defecto español).
    """
    propio = (cabeceras.get("X-LDS-Idioma") or "").strip().lower()[:2]
    if propio in IDIOMAS:
        return propio
    aceptados = (cabeceras.get("Accept-Language") or "").split(",")
    for entrada in aceptados:
        cod = entrada.split(";")[0].strip().lower()[:2]
        if cod in IDIOMAS:
            return cod
    return None


def revision():
    """Informe de cobertura: claves sin traducir o incompletas (diagnóstico)."""
    huecos = []
    for clave, trio in T.items():
        if len(trio) != 3 or any(not str(p).strip() for p in trio):
            huecos.append(clave)
    return {"claves": len(T), "problemas": huecos}
