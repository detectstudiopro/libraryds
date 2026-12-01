# -*- coding: utf-8 -*-
"""Sustituye las cadenas españolas de los informes por lds_i18n.t(...)."""
import io
import sys

RUTA = 'backend/app.py'
I18N = 'import i18n as lds_i18n\n'
HOOK = '''@app.before_request
def _idioma_de_la_peticion():
    """Idioma de los textos que GENERA el backend (informes de analisis).

    Lo manda el frontend en la cabecera X-LDS-Idioma con el valor actual del
    selector de idioma de la interfaz; sin ella se usa Accept-Language. Un
    idioma desconocido NO se inventa: cae a espanol (backend/i18n.py).
    """
    lds_i18n.fijar(lds_i18n.de_cabeceras(request.headers))
'''.lstrip('\n')

# (texto exacto actual, texto nuevo) — se verifica que cada uno aparezca 1 vez
PARES = [
    # ── marcas de escena ────────────────────────────────────────────
    ('"nombre": "Escenas románticas", "icono": "❤️", "color": "#ec407a",',
     '"nombre": lds_i18n.t("esc_romanticas"), "icono": "❤️", "color": "#ec407a",'),
    ('"nombre": "Escenas explícitas", "icono": "🔥", "color": "#ff7043",',
     '"nombre": lds_i18n.t("esc_explicitas"), "icono": "🔥", "color": "#ff7043",'),
    ('"nombre": "Humor", "icono": "😊", "color": "#fbc02d",',
     '"nombre": lds_i18n.t("esc_humor"), "icono": "😊", "color": "#fbc02d",'),
    ('"nombre": "Terror / tensión", "icono": "👻", "color": "#8e24aa",',
     '"nombre": lds_i18n.t("esc_terror"), "icono": "👻", "color": "#8e24aa",'),
    ('"nombre": "Drama", "icono": "😣", "color": "#5c6bc0",',
     '"nombre": lds_i18n.t("esc_drama"), "icono": "😣", "color": "#5c6bc0",'),
    ('"nombre": "Acción", "icono": "✖", "color": "#ef5350",',
     '"nombre": lds_i18n.t("esc_accion"), "icono": "✖", "color": "#ef5350",'),
    ('"nombre": "Reflexión / introspección", "icono": "💬", "color": "#42a5f5",',
     '"nombre": lds_i18n.t("esc_reflexion"), "icono": "💬", "color": "#42a5f5",'),

    # ── editorial: mensajes ─────────────────────────────────────────
    ('''        msg_ritmo = (f"Las oraciones tienden a ser largas (media de {media_frase} palabras) "
                     "con ritmo pausado; valora alternarlas con frases cortas en los momentos de tensión.")''',
     '''        msg_ritmo = lds_i18n.t("ed_ritmo_largas", n=media_frase)'''),
    ('''        msg_ritmo = (f"Predominan las oraciones cortas (media de {media_frase} palabras); "
                     "buen ritmo para la acción, aunque puede faltar matiz en escenas reflexivas.")''',
     '''        msg_ritmo = lds_i18n.t("ed_ritmo_cortas", n=media_frase)'''),
    ('        msg_ritmo = f"Longitud media de oración equilibrada ({media_frase} palabras)."',
     '        msg_ritmo = lds_i18n.t("ed_ritmo_media", n=media_frase)'),
    ('''    msg_dialogo = (f"El {round(ratio_dial * 100)}% de las líneas contiene diálogo. "
                   "Revisa que cada voz sea reconocible sin etiquetas.") if ratio_dial > 0 else \\
                  "No se detectan líneas de diálogo (rayas, comillas o guiones de inciso)."''',
     '''    msg_dialogo = lds_i18n.t("ed_dialogo_pct", n=round(ratio_dial * 100)) \\
        if ratio_dial > 0 else lds_i18n.t("ed_dialogo_no")'''),
    ('        msg_estruc = f"{len(lens)} párrafos con longitud media de {round(media)} palabras."',
     '        msg_estruc = lds_i18n.t("ed_estructura_n", n=len(lens), media=round(media))'),
    ('        msg_estruc = "Texto sin división en varios párrafos; la estructura se valora como neutral."',
     '        msg_estruc = lds_i18n.t("ed_estructura_neutro")'),
    ('''        msg_t = (f"{t} referencias temporales ({t / palabras_n * 100:.1f}% del texto){don_t}. "
                 "Con tan pocos marcadores el texto no permite valorar la secuencia: "
                 "revisa tú el orden de los hechos.")''',
     '''        msg_t = lds_i18n.t("ed_temp_n", n=t,
                           pct=f"{t / palabras_n * 100:.1f}", donde=don_t)'''),
    ('''        msg_t = ("No se detectan referencias temporales: el texto no permite valorar "
                 "la secuencia (no es prueba de que haya saltos).")''',
     '''        msg_t = lds_i18n.t("ed_temp_no")'''),
    ('''        msg_e = (f"{s} marcadores espaciales ({s / palabras_n * 100:.1f}% del texto){don_e}. "
                 "Revisa la continuidad geográfica entre escenas.")''',
     '''        msg_e = lds_i18n.t("ed_esp_n", n=s,
                           pct=f"{s / palabras_n * 100:.1f}", donde=don_e)'''),
    ('''        msg_e = ("No se detectan marcadores espaciales: la ubicación de las escenas "
                 "queda poco definida (no es prueba de incoherencia).")''',
     '''        msg_e = lds_i18n.t("ed_esp_no")'''),
    ('''    msg_pers = ("Posibles personajes (pista estadística, no verificado): "
                 + ", ".join(f"{p['nombre']} ({p['menciones']})" for p in personajes[:4])) if personajes \\
        else "Sin nombres propios recurrentes detectados."''',
     '''    msg_pers = lds_i18n.t(
        "ed_pers_si",
        lista=", ".join(f"{p['nombre']} ({p['menciones']})" for p in personajes[:4])
    ) if personajes else lds_i18n.t("ed_pers_no")'''),
    ('''    msg_rep = ("Sin repeticiones relevantes de vocabulario." if repeticiones >= 7 else
                "Repeticiones frecuentes: " + ", ".join(f"{w} ({c})" for w, c in top_rep[:4]) +
                ". Revísalas en contexto: no siempre son errores. Los nombres propios y "
                "los encabezados de capítulo están excluidos de esta lista.")''',
     '''    msg_rep = lds_i18n.t("ed_rep_ok") if repeticiones >= 7 else lds_i18n.t(
        "ed_rep_frec",
        lista=", ".join(f"{w} ({c})" for w, c in top_rep[:4]))'''),
    ('    msg_desc = f"El léxico descriptivo supone un {round(desc_ratio,1)}% del texto ({desc_hits} marcas)."',
     '    msg_desc = lds_i18n.t("ed_desc", pct=round(desc_ratio, 1), n=desc_hits)'),

    # ── editorial: recomendaciones por indicador ────────────────────
    ("'recomendacion': 'Alterna frases largas y cortas para modular el ritmo.'",
     "'recomendacion': lds_i18n.t(\"ed_rec_ritmo\")"),
    ("'recomendacion': 'Asegura diálogos con función dramática y voz diferenciada.'",
     "'recomendacion': lds_i18n.t(\"ed_rec_dialogo\")"),
    ("'recomendacion': 'Revisa el equilibrio y la función de los capítulos.'",
     "'recomendacion': lds_i18n.t(\"ed_rec_estructura\")"),
    ("'recomendacion': 'Mantén una secuencia temporal clara entre escenas.'",
     "'recomendacion': lds_i18n.t(\"ed_rec_temp\")"),
    ("'recomendacion': 'Cuida la continuidad espacial entre escenas.'",
     "'recomendacion': lds_i18n.t(\"ed_rec_esp\")"),
    ("'recomendacion': 'Los personajes deben aparecer con contexto reconocible.'",
     "'recomendacion': lds_i18n.t(\"ed_rec_pers\")"),
    ("'recomendacion': 'Revisa repeticiones en contexto narrativo.'",
     "'recomendacion': lds_i18n.t(\"ed_rec_rep\")"),
    ("'recomendacion': 'La descripción debe tener función narrativa concreta.'",
     "'recomendacion': lds_i18n.t(\"ed_rec_desc\")"),

    # ── editorial: diagnóstico global ───────────────────────────────
    ('        recomendaciones_globales.append("Revisar la variación de la longitud de las oraciones.")',
     '        recomendaciones_globales.append(lds_i18n.t("ed_diag_rec_frases"))'),
    ('        recomendaciones_globales.append("Revisar la función narrativa y distribución del diálogo.")',
     '        recomendaciones_globales.append(lds_i18n.t("ed_diag_rec_dialogo"))'),
    ('        recomendaciones_globales.append("Revisar la función y equilibrio de los capítulos.")',
     '        recomendaciones_globales.append(lds_i18n.t("ed_diag_rec_caps"))'),
    ('        recomendaciones_globales.append("Revisar las repeticiones detectadas en contexto.")',
     '        recomendaciones_globales.append(lds_i18n.t("ed_diag_rec_rep"))'),
    ('''        recomendaciones_globales.append("No aparecen indicadores globales especialmente bajos; "
                                        "conviene centrarse en las escenas que más se aparten de la media.")''',
     '''        recomendaciones_globales.append(lds_i18n.t("ed_diag_ok"))'''),
    ('''        'interpretacion': (f"Los indicadores editoriales producen una valoración orientativa global de "
                           f"{media_global:.1f}/10. Esta cifra resume señales de distintos análisis y "
                           "no sustituye la lectura literaria del manuscrito."),''',
     '''        'interpretacion': lds_i18n.t("ed_diag_global", n=f"{media_global:.1f}"),'''),
    ('''    resultado['recomendaciones'] = [
        f"Conviene revisar {k.replace('_', ' ')}: {resultado[k]['recomendacion']}"
        for k in claves if resultado[k]['puntuacion'] < 6
    ] or recomendaciones_globales''',
     '''    resultado['recomendaciones'] = [
        lds_i18n.t("ed_conviene", clave=lds_i18n.t("ed_clave_" + k),
                   texto=resultado[k]['recomendacion'])
        for k in claves if resultado[k]['puntuacion'] < 6
    ] or recomendaciones_globales'''),
    ('''    msg_rep_frases = ('Sin frases repetidas de forma consecutiva en el manuscrito.'
                      if not repetidas else
                      'Frases repetidas: ' + '; '.join(
                          f'«{r["frase"][:60]}…» ×{r["veces"]}{r["donde"]}'
                          for r in repetidas[:3]))''',
     '''    msg_rep_frases = lds_i18n.t("ed_frases_ok") if not repetidas else lds_i18n.t(
        "ed_frases_rep",
        lista='; '.join(f'«{r["frase"][:60]}…» ×{r["veces"]}{r["donde"]}'
                       for r in repetidas[:3]))'''),
    ("""            {'tema': 'Coherencia temporal', 'estado': co_temp < 5.5, 'detalle': msg_t},""",
     """            {'tema': lds_i18n.t("ed_tema_temp"),
             'estado': co_temp < 5.5, 'detalle': msg_t},"""),
    ("""            {'tema': 'Coherencia espacial', 'estado': co_esp < 5.5, 'detalle': msg_e},""",
     """            {'tema': lds_i18n.t("ed_tema_esp"),
             'estado': co_esp < 5.5, 'detalle': msg_e},"""),
    ("""            {'tema': 'Personajes', 'estado': puntuacion_pers < 5.5, 'detalle': msg_pers},""",
     """            {'tema': lds_i18n.t("ed_tema_pers"),
             'estado': puntuacion_pers < 5.5, 'detalle': msg_pers},"""),
    ("""            {'tema': 'Frases repetidas', 'estado': bool(repetidas), 'detalle': msg_rep_frases},""",
     """            {'tema': lds_i18n.t("ed_tema_frases"),
             'estado': bool(repetidas), 'detalle': msg_rep_frases},"""),

    # ── niveles de legibilidad ──────────────────────────────────────
    ("    if fh >= 90: nivel = 'muy fácil'", '    if fh >= 90: nivel = lds_i18n.t("niv_muy_facil")'),
    ("    elif fh >= 70: nivel = 'fácil'", '    elif fh >= 70: nivel = lds_i18n.t("niv_facil")'),
    ("    elif fh >= 60: nivel = 'algo fácil'", '    elif fh >= 60: nivel = lds_i18n.t("niv_algo_facil")'),
    ("    elif fh >= 50: nivel = 'normal'", '    elif fh >= 50: nivel = lds_i18n.t("niv_normal")'),
    ("    elif fh >= 30: nivel = 'difícil'", '    elif fh >= 30: nivel = lds_i18n.t("niv_dificil")'),
    ("    else: nivel = 'muy difícil (académico)'", '    else: nivel = lds_i18n.t("niv_muy_dificil")'),

    # ── categorías literarias: descripciones ────────────────────────
    ("""                        'tío', 'madre mía'], 'Vocabulario cotidiano e informal'),""",
     """                        'tío', 'madre mía'], lds_i18n.t("def_coloquialismos")),"""),
    ("""                            'sinapsis', 'latencia', 'compilador', 'gradiente'], 'Vocabulario técnico o especializado'),""",
     """                            'sinapsis', 'latencia', 'compilador', 'gradiente'],
      lds_i18n.t("def_tecnicismos")),"""),
    ("""                     'status quo', 'per se'], 'Latinismos y expresiones clásicas'),""",
     """                     'status quo', 'per se'], lds_i18n.t("def_latinismos")),"""),
    ("""                       'lóbrego', 'proceloso', 'perenne', 'subrepticio'], 'Vocabulario culto o literario'),""",
     """                       'lóbrego', 'proceloso', 'perenne', 'subrepticio'],
      lds_i18n.t("def_cultismos")),"""),
    ("""                                  'no pegar ojo', 'quedarse de piedra', 'salir por la tangente',
                                  'ver las estrellas'], 'Expresiones idiomáticas'),""",
     """                                  'no pegar ojo', 'quedarse de piedra', 'salir por la tangente',
                                  'ver las estrellas'],
      lds_i18n.t("def_modismos")),"""),
    ("""                               'meme', 'post', 'wifi', 'smartphone'], 'Vocabulario contemporáneo'),""",
     """                               'meme', 'post', 'wifi', 'smartphone'],
      lds_i18n.t("def_terminos_recientes")),"""),

    # ── literario: NOMBRES / EQUIVALENTES ───────────────────────────
    ("        'repeticiones': 'palabras repetidas',\n        'duplicados': 'palabras duplicadas seguidas',\n        'frecuencia': 'palabras con frecuencia especialmente alta',\n        'coloquialismos': 'coloquialismos',\n        'vulgarismos': 'vulgarismos o insultos',\n        'tecnicismos': 'tecnicismos',\n        'cultismos': 'cultismos o voces cultas',\n        'latinismos': 'latinismos',\n        'modismos': 'modismos o frases hechas',\n        'arcaismos': 'arcaísmos',\n        'extranjerismos': 'extranjerismos',\n        'terminos_recientes': 'términos recientes',",
     "        'repeticiones': lds_i18n.t(\"cat_repeticiones\"),\n        'duplicados': lds_i18n.t(\"cat_duplicados\"),\n        'frecuencia': lds_i18n.t(\"cat_frecuencia\"),\n        'coloquialismos': lds_i18n.t(\"cat_coloquialismos\"),\n        'vulgarismos': lds_i18n.t(\"cat_vulgarismos\"),\n        'tecnicismos': lds_i18n.t(\"cat_tecnicismos\"),\n        'cultismos': lds_i18n.t(\"cat_cultismos\"),\n        'latinismos': lds_i18n.t(\"cat_latinismos\"),\n        'modismos': lds_i18n.t(\"cat_modismos\"),\n        'arcaismos': lds_i18n.t(\"cat_arcaismos\"),\n        'extranjerismos': lds_i18n.t(\"cat_extranjerismos\"),\n        'terminos_recientes': lds_i18n.t(\"cat_terminos_recientes\"),"),
    ("        'coloquialismos': 'coloquialismos',\n        'vulgarismos': 'vulgarismos',\n        'tecnicismos': 'tecnicismos',\n        'cultismos': 'cultismos',\n        'latinismos': 'latinismos (crudos y adaptados)',\n        'modismos': 'modismos o frases hechas',",
     "        'coloquialismos': lds_i18n.t(\"eq_coloquialismos\"),\n        'vulgarismos': lds_i18n.t(\"eq_vulgarismos\"),\n        'tecnicismos': lds_i18n.t(\"eq_tecnicismos\"),\n        'cultismos': lds_i18n.t(\"eq_cultismos\"),\n        'latinismos': lds_i18n.t(\"eq_latinismos\"),\n        'modismos': lds_i18n.t(\"eq_modismos\"),"),

    # ── literario: DEFINICIONES ─────────────────────────────────────
    ("        'coloquialismos': 'Vocabulario cotidiano e informal, propio del habla diaria.',",
     "        'coloquialismos': lds_i18n.t(\"def_coloquialismos\"),"),
    ("        'vulgarismos': 'Palabras soeces o insultos: valora si encajan en el registro.',",
     "        'vulgarismos': lds_i18n.t(\"def_vulgarismos\"),"),
    ("        'tecnicismos': 'Términos especializados de un campo del saber.',",
     "        'tecnicismos': lds_i18n.t(\"def_tecnicismos\"),"),
    ("        'cultismos': 'Voces cultas o literarias, poco frecuentes en el uso común.',",
     "        'cultismos': lds_i18n.t(\"def_cultismos\"),"),
    ("        'latinismos': 'Expresiones latinas conservadas sin traducir.',",
     "        'latinismos': lds_i18n.t(\"def_latinismos\"),"),
    ("        'modismos': 'Expresiones hechas cuyo sentido no es literal.',",
     "        'modismos': lds_i18n.t(\"def_modismos\"),"),
    ("        'arcaismos': 'Palabras antiguas, en desuso o de sabor literario.',",
     "        'arcaismos': lds_i18n.t(\"def_arcaismos\"),"),
    ("        'extranjerismos': 'Préstamos de otras lenguas sin adaptar o adaptados.',",
     "        'extranjerismos': lds_i18n.t(\"def_extranjerismos\"),"),
    ("        'terminos_recientes': 'Neologismos ligados a la tecnología y la cultura digital.',",
     "        'terminos_recientes': lds_i18n.t(\"def_terminos_recientes\"),"),
    ("        'repeticiones': 'Palabras que aparecen con frecuencia; no son errores en sí.',",
     "        'repeticiones': lds_i18n.t(\"def_repeticiones\"),"),
    ("        'frecuencia': 'Palabras con frecuencia especialmente alta en el texto.',",
     "        'frecuencia': lds_i18n.t(\"def_frecuencia\"),"),

    # ── literario: caja «Resumen del análisis» ──────────────────────
    ("        cant = f'{apar} apariciones' + (f' ({distintas} elementos distintos)'\n                                        if distintas != apar else '')",
     "        cant = lds_i18n.t(\"lit_apariciones\", n=apar) + (lds_i18n.t(\n            \"lit_apariciones_dist\", n=distintas)\n            if distintas != apar else '')"),
    ("""            '<li><b>Palabras duplicadas seguidas</b>: '
            + ', '.join(f'«{d["texto"]}»' for d in duplicados[:8])
            + ' — pueden ser erratas, pero también una repetición '
              'intencionada (énfasis, diálogo, leitmotiv): revísalas en su '
              'contexto antes de eliminarlas.</li>')""",
     """            f'<li><b>{lds_i18n.t("lit_dup")}</b>: '
            + lds_i18n.t("lit_dup_txt",
                         lista=', '.join(f'«{d["texto"]}»' for d in duplicados[:8]))
            + '</li>')"""),
    ("""            '<li><b>Frases o párrafos repetidos</b>: '
            + '; '.join(f'«{f["frase"][:40]}…» ×{f["veces"]}{f["donde"]}'
                        for f in frases_repetidas)
            + '.</li>')""",
     """            f'<li><b>{lds_i18n.t("lit_frases_repetidas")}</b>: '
            + '; '.join(f'«{f["frase"][:40]}…» ×{f["veces"]}{f["donde"]}'
                        for f in frases_repetidas)
            + '.</li>')"""),
    ("""            '<li><b>Vocabulario frecuente a revisar</b>: '
            + ', '.join(f'{f["palabra"]} ({f["veces"]})' for f in frecuentes['candidatas'][:5])
            + ' — revísalas en contexto, no siempre son errores.</li>')""",
     """            f'<li><b>{lds_i18n.t("lit_vocab_frec")}</b>: '
            + lds_i18n.t("lit_vocab_txt",
                         lista=', '.join(f'{f["palabra"]} ({f["veces"]})'
                                         for f in frecuentes['candidatas'][:5]))
            + '</li>')"""),
    ("""            '<li><b>Nombres propios frecuentes</b>: '
            + ', '.join(f'{f["palabra"]} ({f["veces"]})' for f in frecuentes['nombres_propios'][:5])
            + ' — es normal en narrativa, no se consideran repeticiones de estilo.</li>')""",
     """            f'<li><b>{lds_i18n.t("lit_nombres_frec")}</b>: '
            + lds_i18n.t("lit_nombres_txt",
                         lista=', '.join(f'{f["palabra"]} ({f["veces"]})'
                                         for f in frecuentes['nombres_propios'][:5]))
            + '</li>')"""),
    ("""        resumen_detalle_html = (
            '<p><b>Resumen del análisis</b></p>'
            '<p>Se han encontrado los siguientes tipos de elementos:</p>'
            '<ul>' + ''.join(resumen_detalle) + '</ul>'
            '<p>Haz clic sobre cualquier elemento resaltado para consultar su detalle.</p>')""",
     """        resumen_detalle_html = (
            f'<p><b>{lds_i18n.t("lit_resumen")}</b></p>'
            f'<p>{lds_i18n.t("lit_resumen_lista")}</p>'
            '<ul>' + ''.join(resumen_detalle) + '</ul>'
            f'<p>{lds_i18n.t("lit_click_detalle")}</p>')"""),
    ("""        resumen_detalle_html = (
            '<p><b>Resumen del análisis</b></p>'
            '<p>No se han detectado elementos literarios específicos.</p>')""",
     """        resumen_detalle_html = (
            f'<p><b>{lds_i18n.t("lit_resumen")}</b></p>'
            f'<p>{lds_i18n.t("lit_resumen_vacio")}</p>')"""),

    # ── literario: leyenda y análisis final ─────────────────────────
    ("""    bloques_leyenda = ['<p><b>Análisis literario</b></p>']""",
     """    bloques_leyenda = [f'<p><b>{lds_i18n.t("lit_titulo_generico")}</b></p>']"""),
    ("        bloques_leyenda.append('<p>No se han detectado categorías literarias específicas.</p>')",
     "        bloques_leyenda.append(f'<p>{lds_i18n.t(\"lit_leyenda_vacia\")}</p>')"),
    ("""    bloques = ['<p><b>Análisis literario</b></p>']""",
     """    bloques = [f'<p><b>{lds_i18n.t("lit_titulo_generico")}</b></p>']"""),
    ("""        bloques.append('<p>El análisis ha localizado distintos patrones de lenguaje y estilo '
                       'en el texto. Los resaltados permiten revisarlos directamente '
                       'sobre el manuscrito.</p>')""",
     """        bloques.append(f'<p>{lds_i18n.t("lit_final_intro")}</p>')"""),
    ("""        bloques.append('<p>No se han localizado patrones literarios específicos '
                       'con los criterios actuales.</p>')""",
     """        bloques.append(f'<p>{lds_i18n.t("lit_final_vacio")}</p>')"""),
    ("""        bloques.append(f'<p><b>Repeticiones:</b> {cantidad_distinta(categorias["repeticiones"])} '
                       'palabras presentan una frecuencia relevante. '
                       'Esto no implica que sean errores.</p>')""",
     """        bloques.append('<p><b>' + lds_i18n.t("cat_repeticiones").capitalize()
                       + ':</b> ' + lds_i18n.t(
                           "lit_rep_txt",
                           n=cantidad_distinta(categorias["repeticiones"])) + '</p>')"""),
    ("""        bloques.append(f'<p><b>Frecuencia especialmente alta:</b> '
                       f'{cantidad_distinta(categorias["frecuencia"])} palabras destacan '
                       'por su frecuencia.</p>')""",
     """        bloques.append('<p><b>' + lds_i18n.t("lit_frecuencia_lbl")
                       + ':</b> ' + lds_i18n.t(
                           "lit_frecuencia_txt",
                           n=cantidad_distinta(categorias["frecuencia"])) + '</p>')"""),
    ("""        bloques.append(f'<p><b>Modismos:</b> {cantidad_distinta(categorias["modismos"])} '
                       'expresiones idiomáticas detectadas.</p>')""",
     """        bloques.append('<p><b>' + lds_i18n.t("cat_modismos").capitalize()
                       + ':</b> ' + lds_i18n.t(
                           "lit_modismos_txt",
                           n=cantidad_distinta(categorias["modismos"])) + '</p>')"""),
    ("""        bloques.append(f'<p><b>Latinismos:</b> {cantidad_distinta(categorias["latinismos"])} '
                       'conservados sin traducir.</p>')""",
     """        bloques.append('<p><b>' + lds_i18n.t("cat_latinismos").capitalize()
                       + ':</b> ' + lds_i18n.t(
                           "lit_latinismos_txt",
                           n=cantidad_distinta(categorias["latinismos"])) + '</p>')"""),
    ("""        bloques.append(f'<p><b>Palabras duplicadas seguidas:</b> {len(duplicados)} '
                       '(p. ej. «extraño extraño»). Suelen ser erratas: están resaltadas '
                       'en el manuscrito.</p>')""",
     """        bloques.append('<p><b>' + lds_i18n.t("lit_dup") + ':</b> '
                       + lds_i18n.t("lit_dup_final", n=len(duplicados)) + '</p>')"""),
    ("""        bloques.append(f'<p><b>Frases o párrafos repetidos:</b> {len(frases_repetidas)} '
                       'segmentos aparecen más de una vez. Puede ser intencional '
                       '(un leitmotiv) o un descuido: revísalas.</p>')""",
     """        bloques.append('<p><b>' + lds_i18n.t("lit_frases_repetidas") + ':</b> '
                       + lds_i18n.t("lit_frases_final",
                                    n=len(frases_repetidas)) + '</p>')"""),
    ("""    bloques.append(f'<p><b>Legibilidad (Fernández-Huerta):</b> {fh}/100 ({nivel}). '
                   'Mide sílabas por palabra y frases por palabra; no valora '
                   'la calidad literaria.</p>')""",
     """    bloques.append('<p><b>' + lds_i18n.t("lit_legibilidad_lbl")
                   + f':</b> {fh}/100 ({nivel}). '
                   + lds_i18n.t("lit_legibilidad_txt") + '</p>')"""),
    ("""    bloques.append(f'<p><b>Riqueza léxica (MATTR):</b> {ttr}. '
                   'Proporción de palabras distintas en ventanas de 100 palabras; '
                   'valores altos indican vocabulario variado.</p>')""",
     """    bloques.append('<p><b>' + lds_i18n.t("lit_mattr_lbl")
                   + f':</b> {ttr}. '
                   + lds_i18n.t("lit_mattr_txt") + '</p>')"""),
    ("""        bloques.append('<p>La riqueza léxica es alta: el texto evita la repetición '
                       'de palabras frecuentes.</p>')""",
     """        bloques.append(f'<p>{lds_i18n.t("lit_mattr_alta")}</p>')"""),
    ("""        bloques.append('<p>La riqueza léxica es moderada o baja: conviene revisar '
                       'el vocabulario repetido.</p>')""",
     """        bloques.append(f'<p>{lds_i18n.t("lit_mattr_baja")}</p>')"""),

    # ── autoría IA ──────────────────────────────────────────────────
    ('''    if categoria == 'humano':
        motivo = ("El texto muestra variabilidad marcada en la longitud de las oraciones "
                  "y un perfil léxico irregular, patrones más habituales en escritura humana.")
    elif categoria == 'ia':
        motivo = ("Uniformidad en la longitud de las oraciones, conectores frecuentes y "
                  "vocabulario regular: perfil más habitual en generación automática.")
    else:
        motivo = "Las señales analizadas no se decantan claramente hacia un origen humano o automático."''',
     '''    motivo = {
        'humano': lds_i18n.t("ia_motivo_humano"),
        'ia': lds_i18n.t("ia_motivo_ia"),
        'ambiguo': lds_i18n.t("ia_motivo_amb"),
    }[categoria]'''),
    ("""    explicacion = {
        'variabilidad_frases': 'Desviación típica de la longitud de las oraciones frente a su media. Mide regularidad del ritmo, no calidad literaria.',
        'riqueza_lexica_ttr': 'Proporción de palabras distintas sobre el total (en textos largos, media de ventanas de 100 palabras). Mide variedad de vocabulario, ni originalidad ni estilo.',
        'inicios_repetidos': 'Oraciones que empiezan por la misma palabra no funcional (p. ej. el mismo sujeto al abrir frase). Indica monotonía de arranque.',
        'densidad_conectores': 'Conectores discursivos por cada cien palabras. Mide densidad de enlaces, no sofisticación del texto.',
    }""",
     """    explicacion = {
        'variabilidad_frases': lds_i18n.t("ia_exp_variabilidad"),
        'riqueza_lexica_ttr': lds_i18n.t("ia_exp_ttr"),
        'inicios_repetidos': lds_i18n.t("ia_exp_inicios"),
        'densidad_conectores': lds_i18n.t("ia_exp_conectores"),
    }"""),
    ("""    limitaciones = [
        'Es una estimación estadística orientativa, no un veredicto de autoría.',
        'Los textos breves o muy regulares (listas, fichas técnicas) producen señales poco fiables.',
        'No analiza contenido, intención ni fuentes: solo rasgos medibles de estilo.',
        'Un texto humano puede parecer automático y viceversa; revise siempre el motivo y las evidencias.',
    ]""",
     """    limitaciones = [
        lds_i18n.t("ia_lim_1"),
        lds_i18n.t("ia_lim_2"),
        lds_i18n.t("ia_lim_3"),
        lds_i18n.t("ia_lim_4"),
    ]"""),
    ("""            'texto': (f'{len(frases)} frases de NARRACIÓN empiezan por «{w}». '
                      'No se cuentan aquí encabezados ni diálogos.'),""",
     """            'texto': lds_i18n.t("ia_ev_inicios", n=len(frases), palabra=w),"""),
    ("""            'texto': (f'{n_caps} encabezados de capítulo. No computan como '
                      'arranques de frase narrativa.'),""",
     """            'texto': lds_i18n.t("ia_ev_caps", n=n_caps),"""),
    ("""            'texto': (f'{len(dialogo)} intervenciones de diálogo, separadas de '
                      'la narración en el análisis.'),""",
     """            'texto': lds_i18n.t("ia_ev_dialogo", n=len(dialogo)),"""),
    ("            'texto': 'Revisar si la repetición de arranque es intencional (anáfora) o descuido.',",
     "            'texto': lds_i18n.t(\"ia_ev_revisar\"),"),
    ("""                'texto': f'{conns} conectores en {n} palabras.',""",
     """                'texto': lds_i18n.t("ia_ev_conectores", n=conns, m=n),"""),
    ("""            'texto': (f'Frases entre {largos_frases[-1]} y {largos_frases[0]} palabras; '
                      f'media {indicadores["variabilidad_frases"]} de desviación relativa.'),""",
     """            'texto': lds_i18n.t("ia_ev_frases",
                                 a=largos_frases[-1], b=largos_frases[0],
                                 m=indicadores["variabilidad_frases"]),"""),
    ("        'proveedor': 'Motor estilométrico LibraryDS (heurística local)',",
     "        'proveedor': lds_i18n.t(\"ia_proveedor\"),"),

    # ── mensajes de error de las rutas ──────────────────────────────
    ("            return jsonify({'error': 'No hay texto para analizar'}), 400",
     "            return jsonify({'error': lds_i18n.t('err_no_hay_texto_analizar')}), 400"),
    ("            return jsonify({'error': 'No hay texto para el análisis literario'}), 400",
     "            return jsonify({'error': lds_i18n.t('err_no_hay_texto_literario')}), 400"),
    ("            return jsonify({'error': 'No hay texto para corregir'}), 400",
     "            return jsonify({'error': lds_i18n.t('err_no_hay_texto_corregir')}), 400"),
    ("            return jsonify({'error': 'No hay texto para análisis IA'}), 400",
     "            return jsonify({'error': lds_i18n.t('err_no_hay_texto_ia')}), 400"),
]

# claves nuevas que hay que añadir al módulo
NUEVAS = '''
    "lit_frecuencia_lbl": ("Frecuencia especialmente alta",
                           "Freqüència especialment alta",
                           "Especially high frequency"),
    "lit_legibilidad_lbl": ("Legibilidad (Fernández-Huerta)",
                            "Llegibilitat (Fernández-Huerta)",
                            "Readability (Fernández-Huerta)"),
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
'''


def main():
    t = io.open(RUTA, encoding='utf-8').read()

    # 1) importar el módulo justo después de la capa lingüística común
    if 'lds_i18n' not in t:
        marca = 'import idiomas\n'
        assert t.count(marca) == 1, 'ancla del import no encontrada'
        t = t.replace(marca, marca + I18N, 1)
        print('  import añadido')
    else:
        print('  import ya presente')

    # 2) hook de idioma justo antes del before_request de autorización
    ancla = '@app.before_request\ndef _proteger():'
    if '_idioma_de_la_peticion' not in t:
        assert t.count(ancla) == 1, 'ancla del hook no encontrada'
        t = t.replace(ancla, HOOK + '\n\n' + ancla, 1)
        print('  hook de idioma añadido')

    # 3) pares de sustitución
    ok = fail = 0
    for viejo, nuevo in PARES:
        n = t.count(viejo)
        if n != 1:
            print(f'  ✗ {n}× {viejo[:58]!r}')
            fail += 1
            continue
        t = t.replace(viejo, nuevo, 1)
        ok += 1
    print(f'  pares aplicados: {ok} · fallidos: {fail}')

    # 4) claves nuevas en el módulo
    m = io.open('backend/i18n.py', encoding='utf-8').read()
    if 'lit_frecuencia_lbl' not in m:
        m = m.replace('}\n\n_local = threading.local()', NUEVAS + '}\n\n_local = threading.local()', 1)
        io.open('backend/i18n.py', 'w', encoding='utf-8').write(m)
        print('  claves nuevas añadidas a backend/i18n.py')

    io.open(RUTA, 'w', encoding='utf-8').write(t)
    return 0 if fail == 0 else 1


sys.exit(main())
