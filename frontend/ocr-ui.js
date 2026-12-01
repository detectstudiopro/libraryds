/* ══════════════════════════════════════════════════════════════════
   OCR LOCAL — interfaz (v3.0.0)

   Se engancha a la carga de documentos que ya existe: si la extracción
   convencional no saca texto útil (documento escaneado o imagen), se OFRECE
   el OCR en el navegador. Si el usuario acepta, se descarga el motor
   (autoalojado) y se reconoce página a página con progreso y cancelación.

   No hay ninguna petición de red con el contenido del documento: el
   reconocimiento ocurre en el dispositivo.
   ══════════════════════════════════════════════════════════════════ */

/* ── estado ─────────────────────────────────────────────────────── */
let ocrPendiente = null;        // {archivo, docId, nombreReal}
let ocrSenal = null;            // {cancelado:false}
let ocrIdiomaElegido = null;    // idioma del MODELO OCR elegido
let ocrIdiomaDetectado = null;  // idioma medido del contenido del documento
let ocrReloj = null;            // temporizador del progreso

/* El motor usa el traductor de la interfaz si está disponible (v3.0.2). */
if (window.ldsOCR && window.ldsOCR.usarTraduccion) {
    window.ldsOCR.usarTraduccion(function (clave) { return _t(clave); });
}

/* ── textos auxiliares (se traducen por clave) ──────────────────── */
function ocrTitulo(clave) { return _t(clave); }

/* ── 1. aviso de consentimiento ─────────────────────────────────── */
function ocrAbrirConsentimiento(archivo, docId, nombreReal) {
    ocrPendiente = { archivo, docId, nombreReal };
    // v3.0.4: el idioma del documento NO se toma del idioma de la interfaz.
    // Se usa el idioma que el usuario haya fijado para el documento (cinta
    // «Idioma»); si está en automático, se propone el idioma del contenido
    // cuando ya se pudo medir, y si no, ninguno preseleccionado.
    const idiomaDoc = (estadoApp.config && estadoApp.config.idiomaDocumento)
        ? estadoApp.config.idiomaDocumento : 'auto';
    const detectado = ocrIdiomaDetectado;
    let sugerido = null;
    if (idiomaDoc && idiomaDoc !== 'auto' && window.ldsOCR.IDIOMAS_OCR[idiomaDoc]) {
        sugerido = idiomaDoc;
    } else if (detectado && window.ldsOCR.IDIOMAS_OCR[detectado]) {
        sugerido = detectado;
    }
    ocrIdiomaElegido = sugerido;

    const opciones = window.ldsOCR.idiomasDisponibles().map(i =>
        `<option value="${i.codigo}" ${i.codigo === sugerido ? 'selected' : ''}>`
        + `${escapeHtml(i.nombre)} (${escapeHtml(i.peso)})</option>`).join('');

    const fondo = abrirModal(_t('ocr_titulo'), `
        <p>${_t('ocr_consent_explica')}</p>
        <ul class="ocr-lista">
            <li>${_t('ocr_consent_local')}</li>
            <li>${_t('ocr_consent_privado')}</li>
            <li>${_t('ocr_consent_recursos')}</li>
            <li>${_t('ocr_consent_descarga', {
                peso: escapeHtml(sugerido ? window.ldsOCR.pesoIdioma(sugerido) : '') })}</li>
        </ul>
        <p class="ocr-nota">${_t('ocr_consent_rechazo')}</p>
        <p class="ocr-nota ocr-nota-idioma">${_t('ocr_idioma_no_interfaz')}</p>
        <label class="ocr-campo" for="ocr-idioma">${_t('ocr_idioma_lbl')}</label>
        <select id="ocr-idioma" class="ocr-select">${opciones}</select>
        <div class="ocr-botones">
            <button class="btn-accion" id="ocr-aceptar">${_t('ocr_aceptar')}</button>
            <button class="btn-accion ocr-secundario" id="ocr-rechazar">${_t('ocr_rechazar')}</button>
        </div>`);

    fondo.querySelector('#ocr-idioma').addEventListener('change', (e) => {
        ocrIdiomaElegido = e.target.value;
        const peso = document.querySelector('#ocr-aviso-peso');
        if (peso) peso.textContent = window.ldsOCR.pesoIdioma(ocrIdiomaElegido);
    });
    fondo.querySelector('#ocr-aceptar').addEventListener('click', () => {
        // Consentimiento recordado para no volver a preguntar en esta sesión
        // de navegador (solo cuando se ACEPTA).
        try { sessionStorage.setItem('lds_ocr_consent', 'concedido'); } catch (_) {}
        fondo.remove();
        ocrEjecutar();
    });
    fondo.querySelector('#ocr-rechazar').addEventListener('click', () => {
        fondo.remove();
        ocrPendiente = null;
        ocrInformar(_t('ocr_titulo'), _t('ocr_rechazado'));
    });
}

/* ── idioma del DOCUMENTO (independiente del de la interfaz) ─────
   Se mide sobre el texto reconocido con la misma capa lingüística que usan
   Documento y Corrección (/api/idiomas). Si el resultado difiere del modelo
   con el que se reconoció, se avisa y se ofrece volver a hacerlo con el
   modelo correcto: el usuario manda, no la interfaz (v3.0.4). */
async function ocrDetectarIdioma(texto, modeloUsado) {
    if (!texto || texto.trim().length < 60) return;
    try {
        const r = await apiFetch('/api/idiomas', {
            method: 'POST', body: JSON.stringify({ texto: texto.slice(0, 4000) })
        });
        const d = (r && r.data) || r;
        if (!d || !d.principal) return;
        const medido = d.principal;
        ocrIdiomaDetectado = medido;
        const confianza = Math.round((d.confianza || 0) * 100);
        if (medido === modeloUsado) return;
        if (!window.ldsOCR.IDIOMAS_OCR[medido]) return;
        const nombre = window.ldsOCR.IDIOMAS_OCR[medido].nombre;
        const usado = (window.ldsOCR.IDIOMAS_OCR[modeloUsado] || {}).nombre
            || modeloUsado;
        const fondo = abrirModal(_t('ocr_titulo'), `
            <p>${_t('ocr_idioma_distinto', {
                medido: escapeHtml(nombre),
                usado: escapeHtml(usado),
                confianza: confianza })}</p>
            <div class="ocr-botones">
                <button class="btn-accion" id="ocr-otro-idioma">${_t('ocr_reconocer_con', { idioma: escapeHtml(nombre) })}</button>
                <button class="btn-accion ocr-secundario" id="ocr-dejar">${_t('ocr_dejar_asi')}</button>
            </div>`);
        fondo.querySelector('#ocr-otro-idioma').addEventListener('click', () => {
            fondo.remove();
            const p = ocrPendiente;
            if (p) {
                ocrIdiomaElegido = medido;
                ocrAbrirConsentimiento(p.archivo, p.docId, p.nombreReal);
            }
        });
        fondo.querySelector('#ocr-dejar').addEventListener('click', () => fondo.remove());
    } catch (_) { /* la detección es informativa: si falla, no se estorba */ }
}

/* ── 2. ventana de progreso ─────────────────────────────────────── */
function ocrAbrirProgreso(nombre) {
    const fondo = abrirModal(_t('ocr_proceso_titulo'), `
        <p class="ocr-doc">${escapeHtml(nombre)}</p>
        <div class="ocr-barra"><div class="ocr-barra-relleno" id="ocr-barra"></div></div>
        <p class="ocr-estado" id="ocr-estado">${_t('ocr_preparando')}</p>
        <div class="ocr-detalle" id="ocr-detalle"></div>
        <div class="ocr-botones">
            <button class="btn-accion ocr-secundario" id="ocr-cancelar">${_t('ocr_cancelar')}</button>
        </div>`);
    fondo.querySelector('#ocr-cancelar').addEventListener('click', () => {
        if (ocrSenal) ocrSenal.cancelado = true;
    });
    // Reloj visible: en un PDF grande la preparación puede tardar decenas de
    // segundos y el usuario necesita ver que algo está ocurriendo (v3.0.4).
    ocrReloj = setInterval(() => {
        const det = document.getElementById('ocr-detalle');
        if (det && !det.textContent) {
            const seg = Math.round((Date.now() - ocrInicio) / 1000);
            det.textContent = _t('ocr_tiempo', { segundos: seg });
        }
    }, 1000);
    return fondo;
}
let ocrInicio = 0;

function ocrPintarProgreso(m) {
    const barra = document.getElementById('ocr-barra');
    const estado = document.getElementById('ocr-estado');
    const detalle = document.getElementById('ocr-detalle');
    if (!barra || !estado) return;

    let pct = null, txt = '';
    if (m && m.status === 'loading tesseract core') {
        txt = _t('ocr_cargando_motor');
    } else if (m && m.status === 'initializing tesseract') {
        txt = _t('ocr_iniciando', { idioma: window.ldsOCR.IDIOMAS_OCR[ocrIdiomaElegido].nombre });
    } else if (m && m.status === 'loading language traineddata') {
        txt = _t('ocr_cargando_idioma');
    } else if (m && m.status === 'recognizing text') {
        const pag = m.__pagina || 1, tot = m.__total || 1;
        pct = Math.round(((pag - 1) + (m.progress || 0)) / tot * 100);
        txt = _t('ocr_reconociendo', { pagina: pag, total: tot });
    } else if (m && m.status === 'done' && m.__pagina) {
        pct = Math.round(m.__pagina / m.__total * 100);
        txt = _t('ocr_pagina_lista', { pagina: m.__pagina, total: m.__total });
    }
    if (txt) estado.textContent = txt;
    if (pct !== null) {
        barra.style.width = Math.max(3, Math.min(100, pct)) + '%';
        detalle.textContent = pct + ' %';
    }
}

/* ── 3. ejecución ───────────────────────────────────────────────── */
async function ocrEjecutar() {
    if (!ocrPendiente) return;
    const { archivo, docId, nombreReal } = ocrPendiente;
    ocrSenal = { cancelado: false };
    ocrInicio = Date.now();

    const fondo = ocrAbrirProgreso(nombreReal);
    try {
        const res = await window.ldsOCR.reconocer(archivo, ocrIdiomaElegido,
            ocrPintarProgreso, ocrSenal);
        if (!window.ldsOCR.textoUtil(res.texto)) {
            fondo.remove();
            ocrInformarConReintento(_t('ocr_titulo'), _t('ocr_sin_texto'));
            return;
        }
        // El texto reconocido se deposita en el documento de esta identidad
        // (el fichero original no se toca).
        const r = await apiFetch(`/api/documents/${docId}/ocr`, {
            method: 'POST',
            body: JSON.stringify({ texto: res.texto })
        });
        if (!r || !r.ok) {
            fondo.remove();
            ocrInformarConReintento(_t('ocr_titulo'),
                _t('ocr_error_guardar'));
            return;
        }
        if (ocrReloj) { clearInterval(ocrReloj); ocrReloj = null; }
        fondo.remove();
        // Mismo camino que una carga normal: el editor recibe el texto y los
        // módulos trabajan con él sin saber que vino de OCR.
        docSetText(res.texto);
        // v3.0.4: el idioma se mide del TEXTO reconocido, nunca de la interfaz.
        ocrDetectarIdioma(res.texto, ocrIdiomaElegido);
        const nombreDisplay = document.getElementById('file-name');
        if (nombreDisplay) {
            nombreDisplay.textContent = _t('ocr_listo_contador',
                { nombre: nombreReal, n: r.word_count, paginas: res.paginas });
        }
        limpiarResultadosAnalisis();
        actualizarEstadoFuente();
        ocrInformar(_t('ocr_titulo'),
            _t('ocr_listo', { paginas: res.paginas, palabras: r.word_count }));
        estadoApp.documentoActual = nombreReal;
        guardarConfig();
    } catch (err) {
        fondo.remove();
        ocrInformarConReintento(_t('ocr_titulo'),
            (err && (err.message || err.causa && err.causa.message))
                ? err.message : _t('ocr_error'));
    } finally {
        ocrSenal = null;
    }
}

/* ── 4. avisos ──────────────────────────────────────────────────── */
function ocrInformar(titulo, texto) {
    const fondo = abrirModal(titulo, `<p>${escapeHtml(texto)}</p>`);
    fondo.querySelector('.lib-modal-cerrar').addEventListener('click', () => fondo.remove());
}

function ocrInformarConReintento(titulo, texto) {
    const fondo = abrirModal(titulo, `
        <p>${escapeHtml(texto)}</p>
        <div class="ocr-botones">
            <button class="btn-accion" id="ocr-reintentar">${_t('ocr_reintentar')}</button>
            <button class="btn-accion ocr-secundario" id="ocr-cerrar-aviso">${_t('ocr_cerrar')}</button>
        </div>`);
    fondo.querySelector('#ocr-reintentar').addEventListener('click', () => {
        fondo.remove();
        const p = ocrPendiente;
        if (p) ocrAbrirConsentimiento(p.archivo, p.docId, p.nombreReal);
    });
    fondo.querySelector('#ocr-cerrar-aviso').addEventListener('click', () => fondo.remove());
}

/* ── 5. enganche con la carga (se llama tras subir el documento) ─── */
async function ocrOfrecerSiHaceFalta(archivo, datos) {
    let paginas = 1;
    try {
        paginas = datos.paginas || 1;
    } catch (_) { paginas = 1; }
    const haceFalta = window.ldsOCR.necesitaOcr({
        nombre: archivo.name,
        tipo: archivo.type,
        palabras: datos.word_count || 0,
        parrafos: datos.paragraph_count || 0,
        paginas: paginas
    });
    if (!haceFalta) return false;
    // Consentimiento recordado en esta sesión: no se vuelve a preguntar.
    const recordado = (typeof sessionStorage !== 'undefined')
        ? sessionStorage.getItem('lds_ocr_consent') : null;
    if (recordado === 'concedido') {
        ocrPendiente = { archivo, docId: datos.id, nombreReal: archivo.name };
        ocrEjecutar();
        return true;
    }
    ocrAbrirConsentimiento(archivo, datos.id, archivo.name);
    return true;
}

/* Al aceptar se recuerda la decisión para no repetir la pregunta en la misma
   sesión de navegador (el rechazo NO se recuerda: se pregunta otra vez). */
