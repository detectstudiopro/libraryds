# -*- coding: utf-8 -*-
"""v2.8.2: traduce los textos que compone el frontend y manda el idioma
de la interfaz al backend (X-LDS-Idioma)."""
import io
import sys

RUTA = 'frontend/script.js'
PARES = [
    # ── 1) cabecera de idioma en TODAS las peticiones a la API ─────────
    ("""async function apiFetch(ruta, opciones = {}) {
    try {
        const respuesta = await fetch(`${API_BASE}${ruta}`, {
            ...opciones,
            headers: { 'Content-Type': 'application/json', ...(opciones.headers || {}) }
        });""",
     """async function apiFetch(ruta, opciones = {}) {
    try {
        // v2.8.2: el idioma de la interfaz viaja al servidor para que los
        // informes que GENERA el backend (análisis editorial, literario,
        // autoría IA) lleguen traducidos (backend/i18n.py, X-LDS-Idioma).
        const cabeceras = { 'Content-Type': 'application/json',
                            ...(opciones.headers || {}) };
        if (window.i18n && !cabeceras['X-LDS-Idioma']) {
            cabeceras['X-LDS-Idioma'] = window.i18n.idioma();
        }
        const respuesta = await fetch(`${API_BASE}${ruta}`, { ...opciones, headers: cabeceras });"""),

    # ── 2) etiquetas de los indicadores editoriales ───────────────────
    ("""const ETIQUETAS_INDICADORES = {
    ritmo: 'Ritmo',
    dialogo: 'Diálogo',
    estructura: 'Estructura',
    coherencia_temporal: 'Coherencia temporal',
    coherencia_espacial: 'Coherencia espacial',
    personajes: 'Personajes',
    repeticiones: 'Repeticiones',
    descripcion: 'Descripción'
};""",
     """/* v2.8.2: se resuelven al pintar, no al cargar: así el cambio de idioma
   las traduce sin recargar la página. */
function etiquetaIndicador(clave) {
    return _t('ed_lbl_' + clave);
}"""),
    ("""        filas.push([ETIQUETAS_INDICADORES[k] || k, `${ind.puntuacion ?? '—'}/10`,""",
     """        filas.push([etiquetaIndicador(k), `${ind.puntuacion ?? '—'}/10`,"""),
    ("""                    <span class="ed-indicador-nombre"><img class="ed-ind-icon" src="img/iconos/${ICONOS_INDICADORES[k] || k}.svg" alt="" aria-hidden="true"> ${ETIQUETAS_INDICADORES[k]}</span>""",
     """                    <span class="ed-indicador-nombre"><img class="ed-ind-icon" src="img/iconos/${ICONOS_INDICADORES[k] || k}.svg" alt="" aria-hidden="true"> ${etiquetaIndicador(k)}</span>"""),

    # ── 3) estados vacíos por clave de traducción ─────────────────────
    ("""const ESTADOS_VACIOS = {
    editorial: {
        icono: "\\u{1F4CA}",
        titulo: "Análisis editorial",
        texto: "Todavía no has preparado el análisis. Carga o escribe un documento en la pestaña Documento y pulsa «Preparar análisis»."
    },
    literario: {
        icono: "\\u{1F4DA}",
        titulo: "Análisis literario",
        texto: "El análisis del manuscrito aparece aquí después de pulsar «Preparar análisis» con un documento cargado."
    },
    correccion: {
        icono: "\\u{1F524}",
        titulo: "Corrección",
        texto: "Pulsa «Corregir ortografía» o «Corregir puntuación» para revisar el documento cargado. Los errores se resaltan y se pueden consultar uno a uno."
    },
    traducciones: {
        icono: "\\u{1F30D}",
        titulo: "Traducción",
        texto: "Elige los idiomas y pulsa «Traducir». También puedes traducir solo la selección del documento."
    },
    ia: {
        icono: "\\u{1F916}",
        titulo: "Análisis de autoría IA",
        texto: "Es una estimación estadística orientativa, no un veredicto. Pulsa «Preparar análisis» para ejecutarla sobre el documento activo."
    },
    consultas: {
        icono: "\\u{1F4AC}",
        titulo: "Consultas IA",
        texto: "Elige una fuente y pulsa «Analizar». La respuesta aparecerá en este panel."
    }
};""",
     """/* v2.8.2: título y texto son CLAVES de traducción: se resuelven cada vez
   que se pintan, de modo que el cambio de idioma los traduce sin recargar. */
const ESTADOS_VACIOS = {
    editorial: {
        icono: "\\u{1F4CA}", claveTitulo: 'ev_titulo_editorial',
        claveTexto: 'ev_texto_editorial'
    },
    literario: {
        icono: "\\u{1F4DA}", claveTitulo: 'ev_titulo_literario',
        claveTexto: 'ev_texto_literario'
    },
    correccion: {
        icono: "\\u{1F524}", claveTitulo: 'ev_titulo_correccion',
        claveTexto: 'ev_texto_correccion'
    },
    traducciones: {
        icono: "\\u{1F30D}", claveTitulo: 'ev_titulo_traduccion',
        claveTexto: 'ev_texto_traduccion'
    },
    ia: {
        icono: "\\u{1F916}", claveTitulo: 'ev_titulo_ia',
        claveTexto: 'ev_texto_ia'
    },
    consultas: {
        icono: "\\u{1F4AC}", claveTitulo: 'ev_titulo_consultas',
        claveTexto: 'ev_texto_consultas'
    }
};"""),
    ("""    const conf = Object.assign({}, ESTADOS_VACIOS[panel] || {}, opciones || {});
    const caja = document.createElement("div");
    caja.className = "estado-vacio";
    caja.dataset.estadoVacio = panel;
    caja.innerHTML =
        `<div class="estado-vacio-icono" aria-hidden="true">${conf.icono || "\\u{1F4C4}"}</div>` +
        `<p class="estado-vacio-titulo">${conf.titulo || ""}</p>` +
        `<p class="estado-vacio-texto">${conf.texto || ""}</p>` +
        (conf.accion ? `<div class="estado-vacio-accion">${conf.accion}</div>` : "");""",
     """    const conf = Object.assign({}, ESTADOS_VACIOS[panel] || {}, opciones || {});
    const titulo = conf.claveTitulo ? _t(conf.claveTitulo) : (conf.titulo || "");
    const texto = conf.claveTexto ? _t(conf.claveTexto) : (conf.texto || "");
    const caja = document.createElement("div");
    caja.className = "estado-vacio";
    caja.dataset.estadoVacio = panel;
    caja.innerHTML =
        `<div class="estado-vacio-icono" aria-hidden="true">${conf.icono || "\\u{1F4C4}"}</div>` +
        `<p class="estado-vacio-titulo">${titulo}</p>` +
        `<p class="estado-vacio-texto">${texto}</p>` +
        (conf.accion ? `<div class="estado-vacio-accion">${conf.accion}</div>` : "");"""),

    # ── 4) recuentos del documento ────────────────────────────────────
    ("""    document.getElementById('doc-stats').textContent = palabras
        ? `${palabras} palabras · ${texto.length} caracteres`
        : 'Sin contenido todavía';""",
     """    document.getElementById('doc-stats').textContent = palabras
        ? _t('ctx_recuento', { n: palabras, m: texto.length })
        : _t('ctx_sin_contenido');"""),
    ("""    nombreDisplay.textContent = `${archivo.name} (${datos.word_count} palabras)`;""",
     """    nombreDisplay.textContent = _t('ctx_palabras_archivo',
        { nombre: archivo.name, n: datos.word_count });"""),

    # ── 5) traducciones: marcadores de posición ───────────────────────
    ("""        origen.placeholder = 'El texto a traducir aparecerá aquí (o pégalo directamente)';""",
     """        origen.placeholder = _t('trad_origen_ph');"""),
    ("""    if (resultado) resultado.innerHTML = '<p class="trad-placeholder">La traducción aparecerá aquí.</p>';""",
     """    if (resultado) resultado.innerHTML =
        `<p class="trad-placeholder">${_t('trad_destino_vacio')}</p>`;"""),

    # ── 6) panel de autoría IA ────────────────────────────────────────
    ("""    let html = `<div class="ia-resumen">
        <p class="ia-categoria-linea">Resultado principal: <strong>${escapeHtml(etiquetaCat[d.categoria] || d.categoria || '—')}</strong>
        · confianza de la estimación: <strong>${d.confianza ?? '—'}%</strong></p>
        <p>${escapeHtml(d.motivo || '')}</p>`;

    if (d.indicadores) {
        html += '<div class="ia-indicadores"><p class="ia-sub">Indicadores calculados</p><ul>';""",
     """    let html = `<div class="ia-resumen">
        <p class="ia-categoria-linea">${_t('ia_res_principal')}: <strong>${escapeHtml(etiquetaCat[d.categoria] || d.categoria || '—')}</strong>
        · ${_t('ia_res_confianza')}: <strong>${d.confianza ?? '—'}%</strong></p>
        <p>${escapeHtml(d.motivo || '')}</p>`;

    if (d.indicadores) {
        html += `<div class="ia-indicadores"><p class="ia-sub">${_t('ia_sub_indicadores')}</p><ul>`;"""),
    ("""        html += '<div class="ia-evidencias"><p class="ia-sub">Evidencias en el texto</p><ul>';""",
     """        html += `<div class="ia-evidencias"><p class="ia-sub">${_t('ia_sub_evidencias')}</p><ul>`;"""),
    ("""        html += `<div class="ia-bloques"><p class="ia-sub">Documento largo: análisis por bloques</p>`
            + `<p>${rb.bloques} bloques; probabilidad IA media ${rb.media_ia}%; dispersión entre bloques `
            + `${rb.dispersion}${rb.heterogeneo ? ' (texto heterogéneo: la confianza baja)' : ''}.</p></div>`;""",
     """        html += `<div class="ia-bloques"><p class="ia-sub">${_t('ia_sub_bloques')}</p>`
            + `<p>${_t('ia_bloques_txt', { n: rb.bloques, m: rb.media_ia, d: rb.dispersion })}`
            + `${rb.heterogeneo ? _t('ia_bloques_heterogeneo') : ''}.</p></div>`;"""),
    ("""        html += `<p class="ia-groq"><strong>Segunda opinión (LLM Groq, si el administrador lo activó):</strong> `
            + `${d.segunda_opinion_groq.ia}% compatible con IA — ${escapeHtml(d.segunda_opinion_groq.comentario || '')}</p>`;""",
     """        html += `<p class="ia-groq"><strong>${_t('ia_groq_titulo')}</strong> `
            + `${d.segunda_opinion_groq.ia}${_t('ia_groq_compat')}${escapeHtml(d.segunda_opinion_groq.comentario || '')}</p>`;"""),
    ("""        html += '<div class="ia-limitaciones"><p class="ia-sub">Limitaciones</p><ul>'""",
     """        html += `<div class="ia-limitaciones"><p class="ia-sub">${_t('ia_sub_limitaciones')}</p><ul>`"""),
    ("""    html += `<p class="ia-pie"><small>Motor: ${escapeHtml(d.proveedor || 'heurística local')}`
        + `${d.modelo_usado ? ' | ' + escapeHtml(d.modelo_usado) : ''}`
        + '. Resultado orientativo; no sustituye la valoración humana.</small></p></div>';""",
     """    html += `<p class="ia-pie"><small>${_t('ia_pie_motor')} ${escapeHtml(d.proveedor || 'heurística local')}`
        + `${d.modelo_usado ? ' | ' + escapeHtml(d.modelo_usado) : ''}`
        + `. ${_t('ia_pie_nota')}</small></p></div>`;"""),
    ("    const etiquetaCat = { humano: 'Probablemente humano', ambiguo: 'Zona ambigua', ia: 'Compatible con IA' };",
     "    const etiquetaCat = { humano: _t('ia_cat_humano'), ambiguo: _t('ia_cat_ambiguo'), ia: _t('ia_cat_ia') };"),

    # ── 7) consultas: estado de la fuente elegida ─────────────────────
    ("""        if (f === 'documento') texto = tieneDoc ? `Documento cargado: ${estadoApp.documentoActual || 'texto en Documento'}. Se usará como fuente del análisis.` : 'No hay documento cargado.';
        else if (f === 'adicional') texto = 'Se usará el texto que escribas en el cuadro TEXTO ADICIONAL.';
        else if (f === 'sin_texto') texto = 'Consulta directa sin texto de entrada. La conversación usa el asistente local de LibraryDS.';
        else if (f === 'imagen') texto = imagenCargada ? `Imagen cargada: ${imagenCargada.nombre}. El análisis hará OCR con tesseract y responderá.` : 'Carga una imagen en la zona IMAGEN (será procesada localmente con OCR).';
        else if (f === 'texto_a_imagen') texto = imagenCargada ? '' : 'Escribe una instrucción (prompt) y se generará una imagen con Pollinations/flux (requiere conexión).';
        if (f === 'texto_a_imagen' && !imagenCargada) texto = 'Escribe la instrucción (prompt) en la zona INSTRUCCIÓN y pulsa «Generar imagen».';
        if (f === 'imagen_a_imagen') texto = imagenCargada ? 'Se transformará la imagen cargada según la instrucción.' : 'Carga una imagen y escribe la instrucción para transformarla.';
        if (f === 'mejorar_imagen') texto = imagenCargada ? `Imagen cargada: ${imagenCargada.nombre}. Ajusta los parámetros y pulsa «🛠️ Mejorar imagen».` : 'Carga la imagen a mejorar con los parámetros de nitidez/restauración.';
        estado.textContent = texto;
        estado.classList.toggle('ok', imagenCargada != null || (f === 'documento' && tieneDoc));
        estado.classList.toggle('aviso', texto.includes('Carga una imagen') || texto.includes('No hay documento'));""",
     """        if (f === 'documento') texto = tieneDoc
            ? _t('con_doc_cargado', { nombre: estadoApp.documentoActual || _t('con_sin_documento') })
            : _t('con_sin_documento');
        else if (f === 'adicional') texto = _t('con_texto_adicional');
        else if (f === 'sin_texto') texto = _t('con_sin_texto');
        else if (f === 'imagen') texto = imagenCargada
            ? _t('con_img_cargada', { nombre: imagenCargada.nombre })
            : _t('con_img_cargar');
        else if (f === 'texto_a_imagen') texto = imagenCargada ? '' : '';
        if (f === 'texto_a_imagen' && !imagenCargada) texto = _t('con_txt_img_prompt');
        if (f === 'imagen_a_imagen') texto = imagenCargada ? _t('con_img_a_img_trans') : _t('con_img_a_img_cargar');
        if (f === 'mejorar_imagen') texto = imagenCargada
            ? _t('con_mejorar_ok', { nombre: imagenCargada.nombre })
            : _t('con_mejorar_cargar');
        estado.textContent = texto;
        estado.classList.toggle('ok', imagenCargada != null || (f === 'documento' && tieneDoc));
        estado.classList.toggle('aviso',
            texto.indexOf(_t('con_img_cargar').slice(0, 8)) === 0
            || texto.indexOf(_t('con_sin_documento')) === 0);"""),

    # ── 8) etiqueta dinámica del cuadro de texto y resultado vacío ────
    ("""    if (etiqueta) {
        etiqueta.textContent =
            f === 'documento' ? 'TEXTO CARGADO'
            : f === 'adicional' ? 'TEXTO SOBRE EL QUE TRABAJAR'
            : modosImagen.includes(f) ? 'IMAGEN'
            : f === 'texto_a_imagen' ? 'PROMPT'
            : 'TEXTO';
    }""",
     """    if (etiqueta) {
        // v2.8.2: la clave se guarda en data-i18n para que el cambio de idioma
        // la vuelva a traducir, y el texto se resuelve ahora mismo.
        const claveEtiqueta = f === 'documento' ? 'con_etiq_texto_cargado'
            : f === 'adicional' ? 'con_etiq_trabajar'
            : modosImagen.includes(f) ? 'con_etiq_imagen'
            : f === 'texto_a_imagen' ? 'con_etiq_prompt'
            : 'con_etiq_texto';
        etiqueta.setAttribute('data-i18n', claveEtiqueta);
        etiqueta.textContent = _t(claveEtiqueta);
    }"""),
    ("""            cajaResultado.innerHTML = '<div class="vacio">Aquí aparecerá la respuesta.</div>';""",
     """            cajaResultado.innerHTML = `<div class="vacio">${_t('consultas_vacio')}</div>`;"""),
    ("""    if (!instruccion) { mostrarEnResultado('<p>Escribe la instrucción (prompt) para generar la imagen.</p>', false); return; }""",
     """    if (!instruccion) {
        mostrarEnResultado(`<p>${_t('con_instruccion_necesaria')}</p>`, false);
        return;
    }"""),
]

# Bloque que se inserta antes de la sección del análisis editorial.
CABECERA = """
/* ══════════════════════════════════════════════════════════════════
   v2.8.2 · textos compuestos por el frontend
   ══════════════════════════════════════════════════════════════════
   `_t` es el atajo de `window.i18n.t`: traduce con el idioma activo de la
   interfaz (independiente del idioma del documento y del de lectura), y si
   la clave no existe devuelve la clave en lugar de romper el panel. */
const _t = (clave, campos) =>
    (window.i18n ? window.i18n.t(clave, campos) : clave);

/* Al cambiar el idioma se repintan los textos que se componen aquí (estados
   vacíos) y se vuelven a pedir al servidor los informes que estuviera
   mostrando el usuario: las narraciones de análisis las GENERA el backend
   (backend/i18n.py), así que necesita una petición nueva para llegar
   traducidas. La protección anti-carrera del cambio de idioma sigue intacta. */
function _ldsRepintarTextosDinamicos() {
    document.querySelectorAll('.estado-vacio[data-estado-vacio]').forEach(caja => {
        const panel = caja.dataset.estadoVacio;
        if (panel) estadoVacio(panel);
    });
    const est = document.getElementById('estado_fuente');
    if (est && typeof actualizarEstadoFuente === 'function') actualizarEstadoFuente();
    if (!_ldsUltimoAnalisis.editorial && !_ldsUltimoAnalisis.literario
        && !_ldsUltimoAnalisis.ia) return;
    // Sin texto cargado no hay nada que volver a pedir.
    const texto = typeof docGetText === 'function' ? docGetText() : '';
    if (!texto || !texto.trim()) return;
    if (_ldsUltimoAnalisis.editorial && typeof analizarDocumento === 'function') {
        analizarDocumento();
    }
    if (_ldsUltimoAnalisis.literario && typeof analizarLiterario === 'function') {
        analizarLiterario();
    }
    if (_ldsUltimoAnalisis.ia && typeof prepararAnalisisIA === 'function') {
        prepararAnalisisIA();
    }
}
const _ldsUltimoAnalisis = { editorial: false, literario: false, ia: false };
if (window.i18n && window.i18n.registrar) {
    window.i18n.registrar(_ldsRepintarTextosDinamicos);
}

"""


def main():
    t = io.open(RUTA, encoding='utf-8').read()
    ok = mal = 0
    for viejo, nuevo in PARES:
        n = t.count(viejo)
        if n != 1:
            print(f'  ✗ {n}× {viejo[:64]!r}')
            mal += 1
            continue
        t = t.replace(viejo, nuevo, 1)
        ok += 1
    print(f'  pares aplicados: {ok} · fallidos: {mal}')

    ancla = """/* ------------------------------------------------------------------ */
/* 6. Análisis editorial (dashboard 3 columnas, datos reales)          */
/* ------------------------------------------------------------------ */
"""
    if '_ldsRepintarTextosDinamicos' not in t:
        assert t.count(ancla) == 1, 'ancla de la sección editorial no encontrada'
        t = t.replace(ancla, CABECERA.lstrip('\n') + ancla, 1)
        print('  cabecera de textos dinámicos insertada')
    io.open(RUTA, 'w', encoding='utf-8').write(t)
    return 0 if mal == 0 else 1


sys.exit(main())
