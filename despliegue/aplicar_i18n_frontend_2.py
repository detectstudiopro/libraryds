# -*- coding: utf-8 -*-
"""v2.8.2 (2ª tanda): traduce modales del ribbon, glosario, cuenta,
etiquetas IA y paleta de acciones."""
import io
import json
import re
import sys

PARES_JS = [
    # ── Documento: nombre de archivo y restauración ──────────────────
    ("    if (nombreDisplay) nombreDisplay.textContent = 'Ningún archivo cargado';",
     "    if (nombreDisplay) nombreDisplay.textContent = _t('doc_sin_archivo');"),
    ("        if (nd) nd.textContent = `${estadoApp.documentoActual} (restaurado de la sesión anterior)`;",
     "        if (nd) nd.textContent = _t('doc_restaurado',\n"
     "            { nombre: estadoApp.documentoActual });"),

    # ── Modal «pegar» ────────────────────────────────────────────────
    ("        abrirModal(_t('dlg_pegar'), '<p>Por seguridad, el navegador puede bloquear el pegado automático.<br>Haz clic dentro del documento y usa <strong>Ctrl/Cmd+V</strong>.</p>');",
     "        abrirModal(_t('dlg_pegar'),\n"
     "            '<p>' + _t('dlg_pegar_texto') + '</p>');"),

    # ── Recuento del documento ───────────────────────────────────────
    ("""    let html = `<h3>${_t('dlg_contar')}</h3>
        <ul>
            <li><strong>Palabras:</strong> ${palabras}</li>
            <li><strong>Caracteres:</strong> ${texto.length} (sin espacios: ${texto.replace(/\\s/g, '').length})</li>
            <li><strong>Oraciones:</strong> ${oraciones.length}</li>
            <li><strong>Párrafos:</strong> ${parrafos.length}</li>
            <li><strong>Tiempo de lectura est.:</strong> ${minutos} min</li>
        </ul>`;""",
     """    let html = `<h3>${_t('dlg_contar')}</h3>
        <ul>
            <li><strong>${_t('rec_palabras')}</strong> ${palabras}</li>
            <li><strong>${_t('rec_caracteres')}</strong> ${texto.length}
                ${_t('rec_sin_espacios', { n: texto.replace(/\\s/g, '').length })}</li>
            <li><strong>${_t('rec_oraciones')}</strong> ${oraciones.length}</li>
            <li><strong>${_t('rec_parrafos')}</strong> ${parrafos.length}</li>
            <li><strong>${_t('rec_tiempo')}</strong> ${minutos} min</li>
        </ul>`;"""),

    # ── Ortografía sin documento y sin problemas ─────────────────────
    ("        abrirModal(_t('dlg_ortografia'), '<p>Carga o escribe un documento primero.</p>');",
     "        abrirModal(_t('dlg_ortografia'),\n"
     "            '<p>' + _t('doc_sin_texto_primero') + '</p>');"),
    ("""        ${filas || '<p>Sin problemas ortográficos detectados. 🎉</p>'}
        <p><button class="btn-accion" id="lib-ortografia-aplicar">Aplicar correcciones al documento</button></p>`;""",
     """        ${filas || '<p>' + _t('cor_sin_problemas') + '</p>'}
        <p><button class="btn-accion" id="lib-ortografia-aplicar">${_t('cor_aplicar')}</button></p>`;"""),

    # ── Comentario ───────────────────────────────────────────────────
    ('<textarea id="lib-comentario-texto" rows="4" placeholder="Escribe el comentario sobre el documento…"',
     '<textarea id="lib-comentario-texto" rows="4" data-i18n-ph="com_placeholder" placeholder="Escribe el comentario sobre el documento…"'),
    ('        <button class="btn-accion" id="lib-guardar-comentario">Guardar comentario</button>',
     '        <button class="btn-accion" id="lib-guardar-comentario" data-i18n="com_guardar">Guardar comentario</button>'),

    # ── Ayuda del ribbon ─────────────────────────────────────────────
    ("""    abrirModal(_t('dlg_ayuda'), `
        <ul>
            <li><strong>Portapapeles</strong>: cortar, copiar, pegar, deshacer y rehacer sobre el documento.</li>
            <li><strong>Texto</strong>: fuente, tamaño, negrita, cursiva, subrayado, tachado, color y resaltado.</li>
            <li><strong>Párrafo</strong>: alineaciones, sangrías, viñetas y numeración.</li>
            <li><strong>Estilos</strong>: aplica Normal, Título, Título 1 y Título 2.</li>
            <li><strong>Revisar</strong>: lectura en voz alta, ortografía, traducir, idioma, comentarios y recuento.</li>
            <li><strong>Vistas</strong>: Libro, Páginas y Tipografía cambian la presentación del documento.</li>
            <li><strong>Ayuda</strong>: abre esta pantalla.</li>
        </ul>
        <p>El formato real se guarda con el documento; el análisis (Editorial, Literario, Corrección…) se calcula sobre el texto.</p>`);""",
     """    const A = (clave) => _t(clave);
    abrirModal(_t('dlg_ayuda'), `
        <ul>
            <li>${A('ayuda_portapapeles')}</li>
            <li>${A('ayuda_texto')}</li>
            <li>${A('ayuda_parrafo')}</li>
            <li>${A('ayuda_estilos')}</li>
            <li>${A('ayuda_revisar')}</li>
            <li>${A('ayuda_vistas')}</li>
            <li>${A('ayuda_ayuda')}</li>
        </ul>
        <p>${A('ayuda_formato')}</p>`);"""),

    # ── Modal «Idioma del documento» ─────────────────────────────────
    ("""    const opciones = [
        ['es', 'Español'], ['en', 'Inglés'], ['ca', 'Catalán'], ['fr', 'Francés'],
        ['de', 'Alemán'], ['it', 'Italiano'], ['pt', 'Portugués'], ['auto', 'Detección automática']
    ].map(([v, n]) => `<option value="${v}" ${(estadoApp.config.idiomaDocumento === v) || (v === 'auto' && !estadoApp.config.idiomaDocumento) ? 'selected' : ''}>${n}</option>`).join('');""",
     """    const ORDEN_IDIOMAS = ['es', 'ca', 'en', 'fr', 'de', 'it', 'pt', 'auto'];
    const opciones = ORDEN_IDIOMAS
        .map(v => `<option value="${v}" ${(estadoApp.config.idiomaDocumento === v) || (v === 'auto' && !estadoApp.config.idiomaDocumento) ? 'selected' : ''}>${_t('lang_' + v)}</option>`).join('');"""),
    ("""        <div id="lib-idioma-detectado"><p style="font-size:13px;color:#6d4c41;">Detectando el idioma del documento…</p></div>
        <p style="font-size:12.5px;color:#6d4c41;margin:12px 0 6px">Este idioma lo usa la lectura en voz alta
        y el origen al traducir. En «Detección automática» se calcula en cada documento.</p>""",
     """        <div id="lib-idioma-detectado"><p style="font-size:13px;color:#6d4c41;">${_t('lang_detectando')}</p></div>
        <p style="font-size:12.5px;color:#6d4c41;margin:12px 0 6px">${_t('lang_explicacion')}</p>"""),
    ("""            '<p style="font-size:13px;color:#6d4c41;">No hay documento cargado: no se puede detectar.</p>';""",
     """            '<p style="font-size:13px;color:#6d4c41;">' + _t('lang_sin_documento') + '</p>';"""),
    ("""                caja.innerHTML = '<p style="font-size:13px;color:#6d4c41;">No hay señal suficiente ' +
                    'para afirmar el idioma (texto corto o mezcla muy equilibrada).</p>';""",
     """                caja.innerHTML = '<p style="font-size:13px;color:#6d4c41;">'
                    + _t('lang_sin_senal') + '</p>';"""),
    ("""                <p style="font-size:14px;margin:0 0 6px">Idioma predominante: <b>${escapeHtml(d.nombre)}</b>
                <span style="color:#6d4c41">(confianza ${Math.round((d.confianza || 0) * 100)} %)</span></p>""",
     """                <p style="font-size:14px;margin:0 0 6px">${_t('lang_predominante')} <b>${escapeHtml(d.nombre)}</b>
                <span style="color:#6d4c41">${_t('lang_confianza', { n: Math.round((d.confianza || 0) * 100) })}</span></p>"""),
    ("""                ${d.muestreo ? '<p style="font-size:12px;color:#6d4c41">Documento grande: análisis por muestreo de inicio, centro y final.</p>' : ''}`;""",
     """                ${d.muestreo ? '<p style="font-size:12px;color:#6d4c41">' + _t('lang_muestreo') + '</p>' : ''}`;"""),

    # ── Modo lectura ─────────────────────────────────────────────────
    ("        salir.textContent = 'Salir de lectura (Esc)';",
     "        salir.textContent = _t('lectura_salir');"),

    # ── Glosario ─────────────────────────────────────────────────────
    ("""        ul.innerHTML = '<li class="glosario-vacio">Aún no hay entradas. Añade términos, '
            + 'nombres propios, personajes o lugares para tenerlos a mano al traducir.</li>';""",
     """        ul.innerHTML = '<li class="glosario-vacio">' + _t('glosario_vacio_texto') + '</li>';"""),
    ("const GLOSARIO_TIPOS = ['Término', 'Nombre propio', 'Personaje', 'Lugar',\n                        'Variante', 'Definición', 'Nota'];",
     "/* v2.8.2: el valor guardado sigue siendo el texto en español (las entradas\n"
     "   antiguas lo usan); para MOSTRAR se traduce con esta tabla. */\n"
     "const GLOSARIO_TIPOS = ['Término', 'Nombre propio', 'Personaje', 'Lugar',\n"
     "                        'Variante', 'Definición', 'Nota'];\n"
     "const GLOSARIO_TIPOS_CLAVE = {\n"
     "    'Término': 'glosario_tipo_termino',\n"
     "    'Nombre propio': 'glosario_tipo_propio',\n"
     "    'Personaje': 'glosario_tipo_personaje',\n"
     "    'Lugar': 'glosario_tipo_lugar',\n"
     "    'Variante': 'glosario_tipo_variante',\n"
     "    'Definición': 'glosario_tipo_definicion',\n"
     "    'Nota': 'glosario_tipo_nota'\n"
     "};\n"
     "function glosarioTipoTexto(tipo) {\n"
     "    const clave = GLOSARIO_TIPOS_CLAVE[tipo];\n"
     "    return clave ? _t(clave) : (tipo || _t(GLOSARIO_TIPOS_CLAVE['Término']));\n"
     "}"),
    ("            <span class=\"glosario-tipo\">${escapeHtml(e.tipo || 'Término')}</span>",
     "            <span class=\"glosario-tipo\">${escapeHtml(glosarioTipoTexto(e.tipo))}</span>"),
    ("<button class=\"glosario-borrar\" data-ind=\"${i}\" aria-label=\"Quitar ${escapeHtml(e.termino || 'entrada')}\">✕</button>",
     "<button class=\"glosario-borrar\" data-ind=\"${i}\" aria-label=\"${_t('glosario_quitar', { termino: escapeHtml(e.termino || 'entrada') })}\">✕</button>"),
    ("        tipo.innerHTML = GLOSARIO_TIPOS.map(t => `<option>${t}</option>`).join('');",
     "        tipo.innerHTML = GLOSARIO_TIPOS\n"
     "            .map(t => `<option value=\"${t}\">${glosarioTipoTexto(t)}</option>`).join('');"),
    ("    const tipo = document.getElementById('glosario-tipo')?.value || 'Término';",
     "    const tipo = document.getElementById('glosario-tipo')?.value\n"
     "        || GLOSARIO_TIPOS_CLAVE['Término'] ? document.getElementById('glosario-tipo')?.value || 'Término' : 'Término';"),

    # ── Etiquetas de los indicadores IA ──────────────────────────────
    ("        filas.push(['Indicador: ' + k.replace(/_/g, ' '), String(v), exp]);",
     "        filas.push([_t('ia_ind_' + k) || k, String(v), exp]);"),
    ("            filas.push([k.replace(/_/g, ' '), String(v),",
     "            filas.push([_t('ia_ind_' + k) || k, String(v),"),
    ("            html += `<li><strong>${escapeHtml(k.replace(/_/g, ' '))}</strong>: ${escapeHtml(String(v))}`",
     "            html += `<li><strong>${escapeHtml(_t('ia_ind_' + k) || k)}</strong>: ${escapeHtml(String(v))}`"),

    # ── Aviso de «Preparar análisis» sin texto ───────────────────────
    ("        abrirModal(_t('dlg_analisis_ia'),\n"
     "            '<p>No hay texto que analizar. Carga o escribe un documento en la pestaña '\n"
     "            + 'Documento y vuelve a pulsar «Preparar texto».</p>');",
     "        abrirModal(_t('dlg_preparar_analisis'),\n"
     "            '<p>' + _t('aviso_preparar_sin_texto') + '</p>');"),

    # ── Paleta de acciones ───────────────────────────────────────────
    ("        return (a.texto + \" \" + a.categoria + \" \" + a.palabras).toLowerCase().includes(t);",
     "        // La búsqueda incluye el texto TRADUCIDO: quien usa la interfaz en\n"
     "        // catalán escribe en catalán (v2.8.2).\n"
     "        const buscable = [_t(a.clave) || a.texto, _t(a.claveCat) || a.categoria,\n"
     "                          a.palabras].join(' ').toLowerCase();\n"
     "        return buscable.includes(t);"),
    ("            <span class=\"paleta-op-texto\">${a.texto}</span>\n"
     "            <span class=\"paleta-op-cat\">${a.categoria}</span>",
     "            <span class=\"paleta-op-texto\">${_t(a.clave) || a.texto}</span>\n"
     "            <span class=\"paleta-op-cat\">${_t(a.claveCat) || a.categoria}</span>"),
    ("         '<li class=\"paleta-vacio\" role=\"presentation\">Ninguna acción coincide.</li>';",
     "         '<li class=\"paleta-vacio\" role=\"presentation\">'\n"
     "         + _t('paleta_vacio') + '</li>';"),

    # ── Resultado de traducción vacío ────────────────────────────────
    ("    if (resTrad) resTrad.innerHTML = '<p class=\"trad-placeholder\">La traducción aparecerá aquí.</p>';",
     "    if (resTrad) resTrad.innerHTML =\n"
     "        `<p class=\"trad-placeholder\">${_t('trad_destino_vacio')}</p>`;"),
]

PARES_HTML = [
    # «Ir a capítulo» del panel literario
    ("<label class=\"lit-cap-nav\" for=\"lit-cap-select\">Ir a capítulo",
     "<label class=\"lit-cap-nav\" for=\"lit-cap-select\" data-i18n=\"lit_cap_nav\">Ir a capítulo"),
    # placeholder del resultado de traducción
    ('<div id="resultado-traduccion"><p class="trad-placeholder" data-i18n="trad_vacio">La traducción aparecerá aquí.</p></div>',
     '<div id="resultado-traduccion"><p class="trad-placeholder" data-i18n="trad_destino_vacio">La traducción aparecerá aquí.</p></div>'),
]


def slug(txt):
    t = txt.lower()
    for a, b in (('á', 'a'), ('é', 'e'), ('í', 'i'), ('ó', 'o'),
                 ('ú', 'u'), ('ü', 'u'), ('ñ', 'n')):
        t = t.replace(a, b)
    return re.sub(r'[^a-z0-9]+', '_', t).strip('_')


def main():
    t = io.open('frontend/script.js', encoding='utf-8').read()
    ok = mal = 0
    for viejo, nuevo in PARES_JS:
        n = t.count(viejo)
        if n != 1:
            print(f'  ✗ {n}× {viejo[:70]!r}')
            mal += 1
            continue
        t = t.replace(viejo, nuevo, 1)
        ok += 1
    print(f'  script.js: {ok} aplicados · {mal} fallidos')

    # paleta: añadir clave y claveCat a cada entrada
    paleta = json.load(open('/tmp/lds_paleta.json', encoding='utf-8'))
    puestos = 0
    for texto, categoria, _p, _s, _a in paleta:
        ancla = '{ texto: "%s", categoria: "%s",' % (texto, categoria)
        if t.count(ancla) != 1:
            print(f'  ✗ paleta: {ancla[:48]!r} ×{t.count(ancla)}')
            continue
        nuevo = ('{ texto: "%s", clave: "acc_%s", categoria: "%s", claveCat: "cat_%s",'
                 % (texto, slug(texto), categoria, slug(categoria)))
        t = t.replace(ancla, nuevo, 1)
        puestos += 1
    print(f'  paleta: {puestos}/{len(paleta)} entradas con clave')
    io.open('frontend/script.js', 'w', encoding='utf-8').write(t)

    h = io.open('frontend/index.html', encoding='utf-8').read()
    ok2 = mal2 = 0
    for viejo, nuevo in PARES_HTML:
        n = h.count(viejo)
        if n != 1:
            print(f'  ✗ html {n}× {viejo[:64]!r}')
            mal2 += 1
            continue
        h = h.replace(viejo, nuevo, 1)
        ok2 += 1
    io.open('frontend/index.html', 'w', encoding='utf-8').write(h)
    print(f'  index.html: {ok2} aplicados · {mal2} fallidos')
    return 0 if (mal == 0 and mal2 == 0 and puestos == len(paleta)) else 1


sys.exit(main())
