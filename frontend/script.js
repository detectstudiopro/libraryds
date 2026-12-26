// ══════════════════════════════════════════════════════════════
// LibraryDS v2.6 – Lógica completa conectada al backend
// v2.6 (app v1.7.4): badge de versión en cabecera (vía /health, fuente única
//       backend/version.txt); selector «Seleccionar archivo» accesible que
//       elimina el texto nativo «cap arxiu seleccionat»; botón «Borrar» (con
//       confirmación, no borra el archivo original) y menú «Exportar»
//       (DOCX/PDF/RTF/TXT) en columna; eliminado «Cerrar» residual del Admin.
// v2.5: al cargar un documento nuevo se reinician los comentarios del anterior
//       (eran huérfanos de un texto que ya no existe); sustitución limpia.
// v2.4: corrección estructural del Ribbon en Safari — la barra nativa declarada
//       con altura 0 (::-webkit-scrollbar / scrollbar-width) ya no ocupa espacio
//       ni recorta contenido; ajustarRibbonGutter retirado (ya no es necesario).
// v2.3: pestaña Documento no desactivable (evita app sin panel visible) +
//       auto-reparación de configs antiguas; nota honesta del idioma de interfaz
// v2.2: ajustarRibbonGutter mide y reserva el espacio de la barra horizontal clásica
//       (Safari); no-op con barras overlay (Chrome). Corrección definitiva del recorte.
// v2.1: Admin como ventana superpuesta (fondo, Esc, clic fuera, foco accesible, cierre único)
// v2.0: docGetText conserva párrafos (serializa <br>/bloques como '\n');
//       clic en marca de comentario abre el detalle (con eliminar) y acceso a «Ver todos»
// v1.9: pegar usa Clipboard API real (fallback a aviso Ctrl/Cmd+V);
//       consultas: cabecera «ANALIZANDO…» solo durante peticiones reales
// v1.8: pestañas desactivadas desde Admin ocultan también su botón de navegación
// v1.7: comentarios del Ribbon conservan la selección (selectionchange) y marcan texto
// Paridad funcional con DetectStudio (seven panels + Ribbon real)
// El DOM objetivo es el index.html actual (superficie tipo DetectStudio).
// ══════════════════════════════════════════════════════════════

/* ------------------------------------------------------------------ */
/* 0. Utilidades base                                                  */
/* ------------------------------------------------------------------ */
const $ = (sel) => document.querySelector(sel);
const $$ = (sel) => [...document.querySelectorAll(sel)];
const API_BASE = window.location.origin;

/* Bloque D (v2.5.16): atajo de traducción tolerante (i18n.js).
   Si i18n.js no ha cargado, devuelve la clave: nunca rompe la interfaz. */
const _t = (clave, campos) => (window.i18n ? window.i18n.t(clave, campos) : clave);

/* Semàfor visual (2026-12-23): badge verd/taronja/vermell amb icona
   pròpia + etiqueta (frontend/semafor.js). Si el mòdul no ha carregat,
   queda l'etiqueta de text: mai un color sol sense paraula. */
const semBadge = (nivel, extra) => (window.LDSemafor
    ? window.LDSemafor.badge(nivel, extra)
    : escapeHtml(_t('sem_' + nivel) + (extra ? ' · ' + extra : '')));
const semNivel = (fn, ...args) => (window.LDSemafor ? window.LDSemafor[fn](...args) : 'alerta');

const escapeHtml = (s) => String(s ?? '')
  .replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;')
  .replaceAll('"', '&quot;').replaceAll("'", '&#39;');

// Registro un listener solo si el elemento existe (nada puede romper el arranque)
function on(id, evento, fn) {
    const el = typeof id === 'string' ? document.getElementById(id) : id;
    if (el) el.addEventListener(evento, fn);
    return el;
}

async function apiFetch(ruta, opciones = {}) {
    try {
        // v2.8.2: el idioma de la interfaz viaja al servidor para que los
        // informes que GENERA el backend (análisis editorial, literario,
        // autoría IA) lleguen traducidos (backend/i18n.py, X-LDS-Idioma).
        const cabeceras = { 'Content-Type': 'application/json',
                            ...(opciones.headers || {}) };
        if (window.i18n && !cabeceras['X-LDS-Idioma']) {
            cabeceras['X-LDS-Idioma'] = window.i18n.idioma();
        }
        const respuesta = await fetch(`${API_BASE}${ruta}`, { ...opciones, headers: cabeceras });
        const datos = await respuesta.json().catch(() => ({}));
        if (!respuesta.ok) {
            console.warn(`LibraryDS · ${ruta} → HTTP ${respuesta.status}`, datos);
            // Se devuelve el cuerpo junto con su estado HTTP: quien llama decide
            // si muestra el mensaje CONCRETO del servidor (por ejemplo «el texto
            // es demasiado largo») en lugar de un aviso genérico (v2.2.1).
            if (datos && typeof datos === 'object') datos.__estado = respuesta.status;
            return datos;
        }
        return datos;
    } catch (err) {
        console.warn('LibraryDS · red:', err);
        return null;
    }
}

/* Modal genérico (Ribbon: ortografía, comentario, ayuda, recuento, idioma) */
function abrirModal(titulo, html) {
    const fondo = document.createElement('div');
    fondo.className = 'lib-modal-fondo';
    fondo.innerHTML = `
        <div class="lib-modal" role="dialog" aria-label="${escapeHtml(titulo)}">
            <button class="lib-modal-cerrar" title="Cerrar">✕</button>
            <h3>${escapeHtml(titulo)}</h3>
            <div class="lib-modal-contenido">${html}</div>
        </div>`;
    fondo.addEventListener('click', (e) => {
        if (e.target === fondo || e.target.classList.contains('lib-modal-cerrar')) fondo.remove();
    });
    document.body.appendChild(fondo);
    return fondo;
}

function descargarArchivo(nombre, texto, tipo = 'text/plain;charset=utf-8') {
    const blob = new Blob([texto], { type: tipo });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url; a.download = nombre;
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1500);
}

/* ------------------------------------------------------------------ */
/* 1. Estado de la aplicación y persistencia                           */
/* ------------------------------------------------------------------ */
let estadoApp = {
    documentoActual: null,          // nombre del archivo cargado
    cargaFallida: null,             // v3.0.4: {nombre, motivo} si la carga falló
    panelActual: 'documento',
    config: {
        idioma: 'es',
        idiomaDocumento: 'auto',
        tema: 'claro',
        vista: 'documento',
        pestañas: [
            { nombre: '📄 Documento', activo: true },
            { nombre: '📊 Editorial', activo: true },
            { nombre: '📚 Literario', activo: true },
            { nombre: '🔧 Corrección', activo: true },
            { nombre: '🌐 Traducciones', activo: true },
            { nombre: '🤖 Análisis IA', activo: true },
            { nombre: '💬 Consultas IA', activo: true }
        ],
        proveedoresIA: { groq: { activo: false, modelo: 'llama-3.1-8b-instant' } }
    },
    comentarios: []
};

/* Aislamiento de datos por IDENTIDAD (no por navegador): las claves de
   localStorage llevan prefijo de identidad, así que en un mismo navegador cada
   cuenta tiene su propio espacio y la sesión anónima «Invitado» no hereda
   documentos de la sesión anterior. La identidad la fija auth.js al validar la
   sesión (window.__ldsSesionAplicada). */
let identidadActiva = null;   // p.ej. 'user_admin', 'invitado', null

function ldsPrefijo() {
    return 'libraryds_' + (identidadActiva || 'anon') + '_';
}

/* ¿Sigue siendo la misma identidad? Una petición larga (análisis, traducción)
   puede terminar DESPUÉS de que la sesión haya cambiado o caducado. Su
   resultado se descarta: no debe pintarse ni guardarse en la sesión nueva
   (cierre de sesión con peticiones pendientes, Punto B, v2.2.0). */
function sigueSiendoMismaIdentidad(identidad) {
    return identidadActiva === identidad;
}

/* Mensaje de error concreto del servidor, si lo hay (v2.2.1).
   El backend responde {'error': '...'} o {'detail': '...'}; mostrarlo evita
   avisos genéricos cuando la causa es clara (texto demasiado largo, sesión
   caducada, formato no soportado…). */
function mensajeErrorServidor(respuesta, generico) {
    const concreto = respuesta && (respuesta.error || respuesta.detail);
    if (typeof concreto === 'string' && concreto.trim()) return concreto.trim();
    return generico;
}

/* Pone en cuarentena el espacio de una identidad anónima que deja de estar
   activa (sesión caducada y sustituida por otra nueva): los datos se conservan
   bajo libraryds_huerfano_<identidad>_* y quedan aislados —no se muestran
   automáticamente en la sesión siguiente ni se destruyen (Punto B, v2.2.0). */
function _cuarentenar_espacio(identidad) {
    try {
        const destino = `libraryds_huerfano_${identidad}_`;
        ['doc', 'nombre', 'comentarios', 'traduccion', 'config'].forEach(k => {
            const clave = `libraryds_${identidad}_${k}`;
            const valor = localStorage.getItem(clave);
            if (valor !== null) {
                // no sobrescribe una cuarentena anterior del mismo espacio
                if (localStorage.getItem(destino + k) === null) {
                    localStorage.setItem(destino + k, valor);
                }
                localStorage.removeItem(clave);
            }
        });
    } catch (_) { /* sin localStorage: nada que mover */ }
}

// Objeto con getters: todos los usos existentes (LS_CLAVES.doc, …) aíslan solos.
const LS_CLAVES = {
    get doc() { return ldsPrefijo() + 'doc'; },
    get nombre() { return ldsPrefijo() + 'nombre'; },
    get config() { return ldsPrefijo() + 'config'; },
    get comentarios() { return ldsPrefijo() + 'comentarios'; },
    get traduccion() { return ldsPrefijo() + 'traduccion'; },
    get glosario() { return ldsPrefijo() + 'glosario'; },   // v2.7.0 Bloque F
};

/* Cuarentena única de datos antiguos (claves genéricas sin propietario): se
   mueven a libraryds_huerfano_* para no perderlos y no exponerlos a otra
   identidad. No se reasignan a ninguna cuenta. */
(function migrarClavesHuerfanas() {
    try {
        if (localStorage.getItem('libraryds_migracion_huerfanos')) return;
        ['doc', 'nombre', 'comentarios', 'traduccion'].forEach(k => {
            const claveVieja = 'libraryds_' + k;
            const valor = localStorage.getItem(claveVieja);
            if (valor !== null) {
                localStorage.setItem('libraryds_huerfano_' + k, valor);
                localStorage.removeItem(claveVieja);
            }
        });
        localStorage.setItem('libraryds_migracion_huerfanos', '1');
    } catch (_) { /* sin localStorage: se ignora la migración */ }
})();

/* Limpia el estado del documento en pantalla y en memoria (sin tocar disco ni
   configuración). Se aplica al cambiar de identidad y al cerrar sesión. */
function limpiarEstadoDocumentoVisible() {
    const ed = editor();
    if (ed) ed.innerText = '';
    estadoApp.documentoActual = null;
    estadoApp.comentarios = [];
    try { pintarMarcasComentario(); } catch (_) { /* editor aún sin montar */ }
    const nombreDisplay = document.getElementById('file-name');
    if (nombreDisplay) nombreDisplay.textContent = _t('doc_sin_archivo');
    mostrarLinkOriginal(null);   // sin documento activo no hay original que bajar
    // v3.14.1: ningún trabajo de IA de la identidad anterior puede pintar aquí
    try { iaInvalidarDocumento(); } catch (_) { /* coordinación aún sin definir */ }
    try { limpiarResultadosAnalisis(); } catch (_) { /* función definida más abajo */ }
    // v2.7.0 Bloque B: los paneles vuelven a explicar qué hacer
    Object.keys(ESTADOS_VACIOS).forEach(p => estadoVacio(p));
    actualizarContador();
    actualizarIdiomaDocumento();
}

/* Restaura del espacio de la identidad activa (no del navegador). */
function restaurarDocumentoIdentidad() {
    const docGuardado = localStorage.getItem(LS_CLAVES.doc);
    const ed = editor();
    if (docGuardado && ed) {
        docSetText(docGuardado);
        estadoApp.documentoActual = localStorage.getItem(LS_CLAVES.nombre) || 'documento guardado';
        const nd = document.getElementById('file-name');
        if (nd) nd.textContent = _t('doc_restaurado',
            { nombre: estadoApp.documentoActual });
        return;
    }
    /* v4.0.1: sin borrador en localStorage (limpiado, quota…) → IndexedDB.
       Solo si el usuario NO acaba de borrar el documento a propósito. */
    if (window.__borradorBorradoAProposito) return;
    _borradorIdbRestaurar().then(respaldo => {
        if (!respaldo || !respaldo.texto || !respaldo.texto.trim()) return;
        if (!docIsEmpty()) return;   // entre medias llegó otro documento
        docSetText(respaldo.texto);
        estadoApp.documentoActual = respaldo.nombre || 'documento guardado';
        const nd = document.getElementById('file-name');
        if (nd) nd.textContent = _t('doc_restaurado',
            { nombre: estadoApp.documentoActual }) + ' ·';
    });
}

/* Invitada por auth.js tras validar la sesión. esInvitado = sesión anónima
   («Invitado»): no restaura nada y su espacio se limpia al entrar.
   «identidad» la determina el SERVIDOR (cookie lds_sesion): para una sesión
   anónima es única, de modo que una sesión anónima nueva no herede los datos
   de otra caducada aunque sea el mismo navegador (Punto B, v2.2.0). */
window.__ldsSesionAplicada = function (usuario, rol, esInvitado, identidad) {
    rolActivo = rol || null;   /* v2.7.0 Bloque D: filtra acciones de la paleta */
    var previa = identidadActiva;
    limpiarEstadoDocumentoVisible();          // nunca arrastra la identidad anterior
    if (esInvitado) {
        // Espacio propio de ESTA sesión anónima (identidad del servidor). Sin
        // identidad recibida se mantiene el prefijo anónimo genérico.
        identidadActiva = identidad || 'invitado';
        // El espacio anónimo GENÉRICO (libraryds_invitado_*, de cuando todas
        // las sesiones anónimas compartían claves) no pertenece a ninguna
        // sesión concreta: se aísla en cuarentena para que una sesión anónima
        // nueva no lo herede (Punto B, v2.2.0).
        if (identidadActiva !== 'invitado') {
            _cuarentenar_espacio('invitado');
        }
        // Solo se limpia si veníamos de una CUENTA: así la sesión anónima no
        // hereda documentos de una cuenta previa en el mismo navegador.
        if (previa && previa.indexOf('inv') !== 0 && previa !== 'invitado') {
            ['doc', 'nombre', 'comentarios', 'traduccion'].forEach(k => {
                try { localStorage.removeItem(ldsPrefijo() + k); } catch (_) {}
            });
        }
        // Si venimos de OTRA sesión anónima distinta (la anterior caducó), su
        // espacio no se muestra ni se borra: pasa a cuarentena aislada.
        if (previa && previa !== identidadActiva
            && (previa.indexOf('inv') === 0 || previa === 'invitado')) {
            _cuarentenar_espacio(previa);
        }
    } else {
        // Cuenta: espacio user_<usuario> (mismo prefijo que v2.0.0, para no
        // perder datos ya guardados). La identidad la fija el servidor.
        identidadActiva = 'user_' + (identidad || usuario);
        // Al entrar con cuenta, el espacio anónimo se retira (no se mezclan).
        ['doc', 'nombre', 'comentarios', 'traduccion'].forEach(k => {
            try { localStorage.removeItem('libraryds_invitado_' + k); } catch (_) {}
        });
    }
    cargarEstado();
    // Restaurar del espacio de esta identidad (la sesión anónima conserva sus
    // datos mientras dure en este navegador; se vacía al entrar con cuenta o al
    // cerrar sesión, nunca al recargar).
    restaurarDocumentoIdentidad();
    actualizarContador();
    actualizarIdiomaDocumento();
    /* v3.14.1: si esta identidad tenía un trabajo de IA en curso para el
       documento restaurado, se REANUDA la consulta (el resultado persiste en
       el servidor; nunca se relanza el trabajo). */
    try { iaReanudarPendiente(); } catch (_) { /* coordinación aún sin definir */ }
    /* Cambio 1 (v2.5.12): si esta identidad tenía documento guardado, la
       fuente «documento» se habilita y selecciona como al cargar un archivo. */
    seleccionarFuenteDocumento();
    /* v3.20.8: el aviso de novedades se pedía SOLO en el DOMContentLoaded,
       que ocurre con la pantalla de acceso aún sin sesión → 401. Quien entraba
       con usuario y contraseña (sin recargar) se quedaba sin botón
       «Novedades» ni aviso hasta pulsar F5. Ahora se pide también al aplicar
       la sesión; `novedadesConsultaPendiente` evita duplicar la petición
       cuando ambas rutas coinciden. */
    try { novedadesConsultar(); } catch (_) { /* las novedades nunca rompen */ }
};

/* Invitada por auth.js al cerrar sesión. Limpia la vista y deja los datos de
   la sesión anónima en cuarentena aislada: nada se destruye y la sesión
   siguiente (anónima o de cuenta) no los hereda (Punto B, v2.2.0). */
window.__ldsCerrarSesionDatos = function () {
    limpiarEstadoDocumentoVisible();
    ['doc', 'nombre', 'comentarios', 'traduccion'].forEach(k => {
        try { localStorage.removeItem('libraryds_invitado_' + k); } catch (_) {}
    });
    // El espacio de la sesión anónima que se cierra no se borra ni se muestra:
    // queda aislado bajo libraryds_huerfano_<identidad>_*.
    if (identidadActiva && identidadActiva.indexOf('inv') === 0) {
        _cuarentenar_espacio(identidadActiva);
    }
    identidadActiva = null;
};

function cargarEstado() {
    try {
        let cfg = localStorage.getItem(LS_CLAVES.config);
        // preferencias antiguas (clave genérica) como respaldo para no perderlas
        if (cfg === null && identidadActiva) cfg = localStorage.getItem('libraryds_config');
        cfg = cfg ? JSON.parse(cfg) : null;
        if (cfg) Object.assign(estadoApp.config, cfg);
        /* Migración única (v2.5.15): el ajuste «Idioma del documento» arrancaba
           fijo en 'es' y la lectura lo usaba tal cual, así que un texto en
           catalán se pronunciaba con voz española. Ahora arranca en detección
           automática; quien quiera forzar un idioma lo elige en el Ribbon. */
        if (!localStorage.getItem('libraryds_migracion_idioma_doc')) {
            if (estadoApp.config.idiomaDocumento === 'es') estadoApp.config.idiomaDocumento = 'auto';
            localStorage.setItem('libraryds_migracion_idioma_doc', '1');
            guardarConfig();
        }
    } catch (_) { /* config corrupta: se mantiene la de fábrica */ }
    try {
        estadoApp.comentarios = JSON.parse(localStorage.getItem(LS_CLAVES.comentarios) || '[]') || [];
    } catch (_) { estadoApp.comentarios = []; }
    // Fase C (v2.4.0): las pestañas que el admin desactivó se aplican AL
    // ARRANCAR (antes solo al guardar en el modal, así que tras recargar
    // volvían a verse los botones y paneles desactivados).
    actualizarPestanas();
}
function guardarConfig() {
    localStorage.setItem(LS_CLAVES.config, JSON.stringify(estadoApp.config));
}
function guardarComentarios() {
    localStorage.setItem(LS_CLAVES.comentarios, JSON.stringify(estadoApp.comentarios));
}

/* ------------------------------------------------------------------ */
/* 2. Editor de documento (editor con formato estilo DetectStudio)     */
/* ------------------------------------------------------------------ */
const editor = () => document.getElementById('doc-editor');

function docGetText() {
    const ed = editor();
    if (!ed) return '';
    // innerText del editor devuelve los <br> sin '\n' (quirk del motor con
    // white-space:pre-wrap); serializamos manualmente para que el análisis
    // y el guardado conserven los párrafos igual que QTextEdit.toPlainText
    const clon = ed.cloneNode(true);
    clon.querySelectorAll('br').forEach(br => br.replaceWith(clon.ownerDocument.createTextNode('\n')));
    clon.querySelectorAll('p, div, h1, h2, h3, h4, h5, h6, blockquote, li').forEach(b => {
        b.parentNode.insertBefore(clon.ownerDocument.createTextNode('\n'), b);
        b.parentNode.appendChild(clon.ownerDocument.createTextNode('\n'));
    });
    return (clon.textContent || '')
        .replace(/\u00a0/g, ' ')
        .replace(/[ \t]+\n/g, '\n')
        .replace(/\n{3,}/g, '\n\n')
        .trim();
}
function docSetText(texto) {
    const ed = editor();
    if (!ed) return;
    ed.innerText = texto;
    guardarDocumento();
    pintarMarcasComentario();
    // v3.25.0: en vista Libro el texto se re-pagina: si no, las páginas
    // seguirían mostrando el documento anterior (pasa al aplicar una
    // corrección, al traducir o al cargar otro archivo).
    if (document.body.classList.contains('modo-libro')) libroAbrir();
}
function docIsEmpty() {
    return !docGetText().trim();
}
function guardarDocumento() {
    if (docIsEmpty()) return;
    try {
        localStorage.setItem(LS_CLAVES.doc, docGetText());
        if (estadoApp.documentoActual) localStorage.setItem(LS_CLAVES.nombre, estadoApp.documentoActual);
        _borradorIdbGuardar();
    } catch (e) {
        // v4.0.1: localStorage lleno (quota). El borrador sobrevive en
        // IndexedDB, que aguanta cientos de MB. Restauración: _borradorIdbRestaurar().
        console.warn('LibraryDS · localStorage lleno, borrador solo en IndexedDB', e);
        _borradorIdbGuardar();
    }
}

/* ── v4.0.1 · Borrador local robusto ───────────────────────────────
   Dos mejoras sobre el guardado automático:
   1. DEBOUNCE: mientras se escribe, el guardado real ocurre 1,5 s después
      de la última tecla (con marcado inmediato de "guardando"). Antes,
      cada tecla serializaba el documento entero: en novelas grandes se
      notaba como lag de escritura.
   2. RESPALDO IndexedDB: el mismo borrador se copia en IndexedDB, que
      aguanta cientos de MB (localStorage: ~5 MB). Si localStorage se
      llena o se limpia, el borrador se recupera de IndexedDB al volver.
   El servidor NO recibe nada nuevo: sigue siendo el dispositivo del
   usuario quien guarda el borrador (decisión de producto v4.0.0). */
var _guardadoTimer = null;

function guardarDocumentoDiferido() {
    // el texto ya es legible al instante; la serialización va diferida
    clearTimeout(_guardadoTimer);
    _guardadoTimer = setTimeout(guardarDocumento, 1500);
}

var _idbPromesa = null;

function _idbAbrir() {
    if (_idbPromesa) return _idbPromesa;
    _idbPromesa = new Promise((resolver, rechazar) => {
        try {
            function abrir(version) {
                const peticion = indexedDB.open('libraryds_borrador', version);
                peticion.onupgradeneeded = () => {
                    const db = peticion.result;
                    if (!db.objectStoreNames.contains('docs')) {
                        db.createObjectStore('docs', { keyPath: 'clave' });
                    }
                };
                peticion.onsuccess = () => {
                    const db = peticion.result;
                    /* v4.0.1: BD pre-existente SIN el store (creada por un
                       script ajeno o una versión antigua). Reabrir con
                       versión+1 para que onupgradeneeded cree el store. */
                    if (!db.objectStoreNames.contains('docs')) {
                        const v = db.version;
                        db.close();
                        resolver(abrir(v + 1));
                        return;
                    }
                    resolver(db);
                };
                peticion.onerror = () => rechazar(peticion.error);
                peticion.onblocked = () => rechazar(new Error('bloqueada'));
            }
            abrir(1);
        } catch (e) { rechazar(e); }
    });
    return _idbPromesa;
}

function _borradorIdbGuardar() {
    if (!window.indexedDB) return;   // navegador sin IndexedDB: solo localStorage
    const texto = docGetText();
    const clave = (typeof ldsPrefijo === 'function' ? ldsPrefijo() : '') + 'doc';
    _idbAbrir().then(db => {
        const tx = db.transaction('docs', 'readwrite');
        tx.objectStore('docs').put({
            clave,
            texto,
            nombre: estadoApp.documentoActual || '',
            cuando: Date.now()
        });
    }).catch(() => { /* sin IndexedDB: queda el localStorage */ });
}

function _borradorIdbGuardarVacio() {
    if (!window.indexedDB) return;
    const clave = (typeof ldsPrefijo === 'function' ? ldsPrefijo() : '') + 'doc';
    _idbAbrir().then(db => {
        const tx = db.transaction('docs', 'readwrite');
        tx.objectStore('docs').put({ clave, texto: '', nombre: '', cuando: Date.now() });
    }).catch(() => {});
}

function _borradorIdbRestaurar() {
    if (!window.indexedDB) return Promise.resolve(null);
    const clave = (typeof ldsPrefijo === 'function' ? ldsPrefijo() : '') + 'doc';
    return _idbAbrir().then(db => new Promise(resolver => {
        const tx = db.transaction('docs', 'readonly');
        const peticion = tx.objectStore('docs').get(clave);
        peticion.onsuccess = () => resolver(peticion.result || null);
        peticion.onerror = () => resolver(null);
    })).catch(() => null);
}

/* --- Comentarios sobre el documento (Ribbon) --- */
function pintarMarcasComentario() {
    // Las marcas viven en el propio HTML del editor; tras restaurar un texto
    // plano se pierden. Se re-aplican solo cuando el editor contiene marcas.
    void estadoApp.comentarios.length; // almacenamiento listo
}
function agregarComentario() {
    // Selección preferente: la activa; si el clic ya la limpió, la última recordada
    // dentro del editor (selectionchange). Soporte completo de la marca en ambos casos.
    let sel = window.getSelection();
    let citado = sel && !sel.isCollapsed ? sel.toString() : '';
    let rangoUsable = null;
    if (citado && sel.rangeCount > 0) {
        rangoUsable = sel.getRangeAt(0);
    } else if (estadoApp.ultimaSelEditor?.texto) {
        citado = estadoApp.ultimaSelEditor.texto;
        rangoUsable = estadoApp.ultimaSelEditor.rango;
        sel = null;
    }
    const fondo = abrirModal(_t('dlg_nuevo_comentario'), `
        ${citado ? `<p><em>${_t('com_cita')}</em> «${escapeHtml(citado.slice(0, 180))}»</p>` : ''}
        <textarea id="lib-comentario-texto" rows="4" data-i18n-placeholder="com_placeholder" placeholder="Escribe el comentario sobre el documento…"
            style="width:100%;min-height:90px;"></textarea>
        <button class="btn-accion" id="lib-guardar-comentario" data-i18n="com_guardar">Guardar comentario</button>
        ${estadoApp.comentarios.length ? `<p style="margin:10px 0 0;"><button class="btn-accion" id="lib-ver-comentarios" style="background:var(--verde-savia);">${_t('com_ver_todos', { n: estadoApp.comentarios.length })}</button></p>` : ''}`);
    fondo.querySelector('#lib-ver-comentarios')?.addEventListener('click', () => {
        fondo.remove();
        listarComentarios();
    });
    fondo.querySelector('#lib-guardar-comentario')?.addEventListener('click', () => {
        const texto = fondo.querySelector('#lib-comentario-texto').value.trim();
        if (!texto) return;
        const comentario = {
            id: `com-${Date.now()}`,
            cita: citado.slice(0, 300),
            texto,
            fecha: new Date().toLocaleString('es-ES')
        };
        estadoApp.comentarios.push(comentario);
        guardarComentarios();
        if (citado && rangoUsable) {
            // marca la selección (rango activo o recordado)
            try {
                const marco = document.createElement('mark');
                marco.className = 'comentario-marca';
                marco.dataset.comentario = comentario.id;
                marco.title = texto;
                marco.appendChild(rangoUsable.extractContents());
                rangoUsable.insertNode(marco);
                if (sel) sel.removeAllRanges();
            } catch (_) { /* selección multi-nodo compleja: se guarda sin marca */ }
        }
        fondo.remove();
    });
    setTimeout(() => fondo.querySelector('#lib-comentario-texto')?.focus(), 50);
}

function listarComentarios() {
    if (!estadoApp.comentarios.length) {
        abrirModal(_t('dlg_comentarios'),
            '<p>' + _t('com_sin_comentarios') + '</p>');
        return;
    }
    const filas = estadoApp.comentarios.map(c => `
        <div class="fila-error">
            <strong>${escapeHtml(c.fecha)}</strong><br>
            ${c.cita ? `<em>«${escapeHtml(c.cita)}»</em><br>` : ''}
            ${escapeHtml(c.texto)}
        </div>`).join('');
    abrirModal(_t('dlg_comentarios'), `
        <p style="margin:0 0 10px;"><button class="btn-accion" id="lib-exportar-comentarios">💾 Exportar comentarios (.md)</button></p>
        ${filas}`);
    document.getElementById('lib-exportar-comentarios')
        ?.addEventListener('click', exportarComentarios);
}

/* Exportar los comentarios del documento activo (Markdown, con la cita de
   cada uno). Datos propios del usuario, generados en local como el resto de
   exportaciones. */
function exportarComentarios() {
    if (!estadoApp.comentarios.length) return;
    const nombre = (estadoApp.documentoActual || 'documento')
        .replace(/\.[^.]+$/, '');
    const lineas = [
        `# Comentarios · ${nombre}`,
        '',
        `Generado por LibraryDS el ${new Date().toLocaleString('es-ES')}`,
        ''
    ];
    estadoApp.comentarios.forEach((c, i) => {
        lineas.push(`## ${i + 1}. ${c.fecha}`);
        if (c.cita) lineas.push(`> ${c.cita.replace(/\s+/g, ' ').trim()}`);
        lineas.push('', c.texto, '');
    });
    descargarArchivo(`${nombre}_comentarios.md`, lineas.join('\n'));
}

/* Detalle de un comentario concreto (clic sobre su marca en el editor).
   Paridad con DetectStudio: el resaltado es la entrada al comentario. */
function mostrarComentario(id) {
    const comentario = estadoApp.comentarios.find(c => c.id === id);
    if (!comentario) return;
    const fondo = abrirModal(_t('dlg_comentario'), `
        <p><strong>${escapeHtml(comentario.fecha)}</strong></p>
        ${comentario.cita ? `<p><em>«${escapeHtml(comentario.cita)}»</em></p>` : ''}
        <p>${escapeHtml(comentario.texto)}</p>
        <button class="btn-accion" id="lib-eliminar-comentario">🗑️ Eliminar comentario</button>`);
    fondo.querySelector('#lib-eliminar-comentario')?.addEventListener('click', () => {
        eliminarComentario(id);
        fondo.remove();
    });
}

function eliminarComentario(id) {
    const i = estadoApp.comentarios.findIndex(c => c.id === id);
    if (i === -1) return;
    estadoApp.comentarios.splice(i, 1);
    guardarComentarios();
    // desenvolver la marca: sus hijos vuelven al documento
    const marca = editor()?.querySelector(`mark.comentario-marca[data-comentario="${id}"]`);
    if (marca?.parentNode) {
        while (marca.firstChild) marca.parentNode.insertBefore(marca.firstChild, marca);
        marca.remove();
        guardarDocumento();
    }
}

/* ------------------------------------------------------------------ */
/* 3. Ribbon — paridad con interfaz/componentes/ribbon_editor.py       */
/* ------------------------------------------------------------------ */
function conSeleccionEd(comando, valor = null) {
    const ed = editor();
    if (!ed) return;
    ed.focus();
    try {
        document.execCommand('styleWithCSS', false, true);
        document.execCommand(comando, false, valor);
    } catch (err) {
        console.warn('LibraryDS · formato no soportado:', comando, err);
    }
    guardarDocumento();
}

function portapapeles(comando) {
    const ed = editor();
    if (!ed) return;
    ed.focus();
    const hecho = document.execCommand(comando, false, null);
    if (!hecho && comando === 'paste') {
        // vía real alternativa: Clipboard API (permitida tras clic del usuario
        // cuando el navegador concede el permiso)
        if (navigator.clipboard?.readText) {
            navigator.clipboard.readText().then((texto) => {
                if (texto) {
                    document.execCommand('insertText', false, texto);
                    guardarDocumento();
                } else {
                    avisoPegado();
                }
            }).catch(avisoPegado);
            return;
        }
        avisoPegado();
    } else if (!hecho) {
        abrirModal(_t('dlg_cortar'), `<p>La operación <strong>${comando}</strong> no se completó. Asegúrate de tener texto seleccionado en el documento.</p>`);
    }
    guardarDocumento();
}

function avisoPegado() {
    abrirModal(_t('dlg_pegar'),
        '<p>' + _t('dlg_pegar_texto') + '</p>');
}

/* Recuento real de palabras (local, como _contar_palabras de DetectStudio) */
function dialogoRecuento() {
    const texto = docGetText();
    const palabras = (texto.match(/[A-Za-zÁÉÍÓÚÜÑáéíóúüñ0-9]+(?:['’-][A-Za-zÁÉÍÓÚÜÑáéíóúüñ]+)*/g) || []);
    const oraciones = texto.split(/[.!?…]+(?:\s|$)/).filter(o => o.trim());
    const parrafos = texto.split(/\n\s*\n/).filter(p => p.trim());
    const minutos = Math.max(1, Math.round(palabras.length / 200));
    abrirModal(_t('dlg_contar'), `
        <ul>
            <li><strong>${_t('rec_palabras')}</strong> ${palabras.length}</li>
            <li><strong>${_t('rec_caracteres')}</strong> ${texto.length}
                ${_t('rec_sin_espacios', { n: texto.replace(/\s/g, '').length })}</li>
            <li><strong>${_t('rec_oraciones')}</strong> ${oraciones.length}</li>
            <li><strong>${_t('rec_parrafos')}</strong> ${parrafos.length}</li>
            <li><strong>${_t('rec_tiempo')}</strong> ${minutos} min</li>
        </ul>`);
}

/* Lectura en voz alta real (SpeechSynthesis; capta el equivalente web de 'say')
   v2.5.15 — defecto corregido: antes el idioma salía de un ajuste MANUAL
   (idiomaDocumento) y todo lo que no era español o inglés se leía con 'es-ES':
   un texto en catalán se pronunciaba con acento español. Ahora:
     1. el idioma de cada fragmento lo detecta la capa lingüística del backend;
     2. se busca una voz compatible con ESE idioma (ca-ES para catalán);
     3. Safari carga las voces de forma asíncrona: se espera 'voiceschanged'
        en lugar de usar una lista vacía y caer en la voz por defecto;
     4. si no hay voz para el idioma, se avisa en vez de fingir que sí. */
let lecturaActiva = false;
function leerAlto() {
    if (lecturaActiva) {
        window.speechSynthesis.cancel();
        lecturaActiva = false;
        return;
    }
    const texto = docGetText().trim();
    if (!texto) {
        abrirModal(_t('dlg_lectura'),
            '<p>' + _t('msg_doc_vacio') + '</p>');
        return;
    }
    /* v2.5.17 — lectura multilingüe correcta:
       1. el idioma de cada fragmento lo detecta la capa común del backend;
       2. se ESPERA a que el navegador entregue sus voces (Safari/iPhone las
          carga de forma asíncrona y 'voiceschanged' puede tardar segundos);
       3. se busca una voz COMPATIBLE con ese idioma (ca-ES para catalán);
       4. si no hay voz para el idioma del fragmento, se AVISA y el fragmento
          se omite: no se lee con una voz de otro idioma disimulando (ese era
          el defecto: un documento catalán leído con acento español). */
    const arrancarLectura = (fragmentos) => {
        lecturaActiva = true;
        let i = 0;
        const avisados = {};
        const leerSiguiente = () => {
            if (!lecturaActiva || i >= fragmentos.length) { lecturaActiva = false; return; }
            const frag = fragmentos[i];
            const voz = window.i18n ? window.i18n.vozPara(frag.codigo) : null;
            if (frag.codigo && !voz) {
                // Sin voz para este idioma: se informa una vez y se omite el
                // fragmento. Leerlo con otra voz sería pronunciarlo mal.
                if (!avisados[frag.codigo]) {
                    avisados[frag.codigo] = 1;
                    const nombre = window.i18n
                        ? window.i18n.nombreIdioma(frag.codigo) : frag.codigo;
                    abrirModal(_t('dlg_lectura'),
                        '<p>Este navegador no tiene voz para <b>' + escapeHtml(nombre) +
                        '</b>, así que los fragmentos en ese idioma se omitirán.</p>' +
                        '<p style="font-size:12.5px;color:#6d4c41">En iPhone/Safari las voces ' +
                        'se descargan en Ajustes › Accesibilidad › Voces.</p>');
                }
                i += 1;
                leerSiguiente();
                return;
            }
            const parte = new SpeechSynthesisUtterance(frag.texto);
            if (voz) {
                parte.lang = voz.lang;
                parte.voice = voz;      // la voz se mantiene durante la lectura
            }
            parte.onend = () => { i += 1; leerSiguiente(); };
            parte.onerror = () => { lecturaActiva = false; };
            window.speechSynthesis.speak(parte);
        };
        leerSiguiente();
    };
    // El idioma se detecta en el servidor (capa común), no se supone. Si el
    // usuario fijó uno a mano en el Ribbon, se respeta como base.
    const base = estadoApp.config.idiomaDocumento;
    apiFetch('/api/idiomas', { method: 'POST',
        body: JSON.stringify({ texto, base: (base && base !== 'auto') ? base : '' }) })
        .then(async r => {
            const d = (r && r.data) || r || {};
            const frags = d.fragmentos || [];
            // Espera real de las voces: hasta 6 s comprobando cada 150 ms.
            const esperar = (window.i18n && window.i18n.esperarVoces)
                ? window.i18n.esperarVoces(6000, 150)
                : Promise.resolve([]);
            await esperar;
            if (!frags.length) {
                arrancarLectura([{ texto, codigo: d.principal || null }]);
                return;
            }
            // Aviso previo si falta voz para algún idioma presente.
            if (window.i18n && window.i18n.vozPara) {
                const faltan = (d.idiomas || []).filter(x =>
                    !window.i18n.vozPara(x.codigo));
                if (faltan.length) {
                    abrirModal(_t('dlg_lectura'),
                        '<p>El documento está en <b>' +
                        escapeHtml(d.nombre || d.principal || 'varios idiomas') +
                        '</b> y hay fragmentos en otros idiomas. Este navegador no tiene voz para ' +
                        faltan.map(v => escapeHtml(v.nombre)).join(', ') +
                        '; se leerán solo los fragmentos con voz disponible.</p>' +
                        '<p style="font-size:12.5px;color:#6d4c41">En iPhone/Safari las voces se ' +
                        'descargan en Ajustes › Accesibilidad › Voces.</p>');
                }
            }
            arrancarLectura(frags);
        })
        .catch(async () => {
            await (window.i18n && window.i18n.esperarVoces
                ? window.i18n.esperarVoces(6000, 150) : Promise.resolve([]));
            arrancarLectura([{ texto, codigo: null }]);
        });
}

/* Ortografía desde el Ribbon usa el motor real del backend */
async function ribbonOrtografia() {
    const texto = docGetText();
    if (!texto.trim()) {
        abrirModal(_t('dlg_ortografia'),
            '<p>' + _t('doc_sin_texto_primero') + '</p>');
        return;
    }
    const fondo = abrirModal(_t('dlg_ortografia'),
        '<p>' + _t('cor_analizando') + '</p>');
    const r = await apiFetch('/correccion', { method: 'POST', body: JSON.stringify({ texto, modo: 'ortografia' }) });
    const d = r && r.data ? r.data : null;
    if (!d) { fondo.querySelector('.lib-modal-contenido').innerHTML =
        '<p>' + escapeHtml(mensajeErrorServidor(d, 'No se pudo contactar con el motor de corrección.')) + '</p>'; return; }
    /* Capa lingüística (v2.5.15): si el documento contiene otros idiomas, se
       avisa ANTES de la lista de errores. El corrector solo conoce el idioma
       principal: una palabra correcta en otra lengua puede aparecer marcada y
       el usuario debe saberlo en vez de "corregirla" a ciegas. */
    let avisoIdiomas = '';
    try {
        const li = await apiFetch('/api/idiomas', { method: 'POST', body: JSON.stringify({ texto }) });
        const dd = (li && li.data) || li;
        const otros = ((dd && dd.idiomas) || []).filter(x => x.porcentaje >= 8);
        if (otros.length) {
            avisoIdiomas = `<p style="background:#fdf3e3;border:1px solid #e8d9c0;border-radius:8px;
                padding:8px 12px;font-size:12.5px;color:#7a5a12;margin:0 0 12px">
                ${_t('cor_aviso_idiomas', {
                    lista: otros.map(x => escapeHtml(x.nombre) + ' ' + x.porcentaje + ' %').join(', '),
                    principal: escapeHtml((dd.nombre) || _t('cor_idioma_principal'))
                })}</p>`;
        }
    } catch (e) { /* sin aviso: no es un fallo que deba parar la corrección */ }
    const filas = d.errores.slice(0, 40).map(e => `
        <div class="fila-error">
            <strong>${escapeHtml(e.palabra || '?')}</strong>${e.sugerencias?.length ? ' → ' + e.sugerencias.slice(0, 3).map(escapeHtml).join(', ') : ''}
            <br><small>${escapeHtml(e.mensaje || '')}</small>
            ${e.contexto ? `<br><em style="color:#5d4037;">…${escapeHtml(e.contexto)}…</em>` : ''}
        </div>`).join('');
    fondo.querySelector('.lib-modal-contenido').innerHTML = `
        <p>${semBadge(semNivel('nivelConteo', d.conteo.errores, d.conteo.sugerencias))}
        <strong>${d.conteo.errores}</strong> ${_t('correccion_problemas', {errores: d.conteo.errores, sugerencias: d.conteo.sugerencias})}</p>
        ${avisoIdiomas}
        ${filas || '<p>' + semBadge('ok', _t('cor_sin_problemas')) + '</p>'}
        <p><button class="btn-accion" id="lib-ortografia-aplicar">${_t('cor_aplicar')}</button></p>`;
    fondo.querySelector('#lib-ortografia-aplicar')?.addEventListener('click', () => {
        docSetText(d.texto_corregido);
        fondo.remove();
        analizarDocumento();  // re-análisis al aplicar
    });
}

function ribbonAyuda() {
    const A = (clave) => _t(clave);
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
        <p>${A('ayuda_formato')}</p>`);
}

function ribbonIdioma() {
    const ORDEN_IDIOMAS = ['es', 'ca', 'en', 'fr', 'de', 'it', 'pt', 'auto'];
    const opciones = ORDEN_IDIOMAS
        .map(v => `<option value="${v}" ${(estadoApp.config.idiomaDocumento === v) || (v === 'auto' && !estadoApp.config.idiomaDocumento) ? 'selected' : ''}>${_t('lang_' + v)}</option>`).join('');
    const texto = docGetText();
    const fondo = abrirModal(_t('dlg_idioma'), `
        <div id="lib-idioma-detectado"><p style="font-size:13px;color:#6d4c41;">${_t('lang_detectando')}</p></div>
        <p style="font-size:12.5px;color:#6d4c41;margin:12px 0 6px">${_t('lang_explicacion')}</p>
        <select id="lib-idioma-select" style="width:100%;padding:8px;">${opciones}</select>
        <button class="btn-accion" id="lib-idioma-guardar">Guardar</button>`);
    fondo.querySelector('#lib-idioma-guardar')?.addEventListener('click', () => {
        estadoApp.config.idiomaDocumento = fondo.querySelector('#lib-idioma-select').value;
        guardarConfig();
        fondo.remove();
    });
    if (!texto.trim()) {
        fondo.querySelector('#lib-idioma-detectado').innerHTML =
            '<p style="font-size:13px;color:#6d4c41;">' + _t('lang_sin_documento') + '</p>';
        return;
    }
    // Capa lingüística común (v2.5.15): el idioma se mide, no se supone.
    apiFetch('/api/idiomas', { method: 'POST', body: JSON.stringify({ texto }) })
        .then(r => {
            const d = (r && r.data) || r;
            const caja = fondo.querySelector('#lib-idioma-detectado');
            if (!caja) return;
            if (!d || !d.principal) {
                caja.innerHTML = '<p style="font-size:13px;color:#6d4c41;">'
                    + _t('lang_sin_senal') + '</p>';
                return;
            }
            const lista = (d.idiomas || []).map(x =>
                `<li>${escapeHtml(x.nombre)}: <b>${x.porcentaje} %</b></li>`).join('');
            caja.innerHTML = `
                <p style="font-size:14px;margin:0 0 6px">${_t('lang_predominante')} <b>${escapeHtml(d.nombre)}</b>
                ${semBadge(semNivel('nivelConfianza', d.confianza), _t('lang_confianza', { n: Math.round((d.confianza || 0) * 100) }))}</p>
                ${lista.length ? `<ul style="margin:0 0 8px;font-size:13px">${lista}</ul>` : ''}
                ${d.muestreo ? '<p style="font-size:12px;color:#6d4c41">' + _t('lang_muestreo') + '</p>' : ''}`;
        })
        .catch(() => { const c = fondo.querySelector('#lib-idioma-detectado');
            if (c) c.innerHTML = '<p style="font-size:13px;color:#b91c1c">'
        + _t('err_detector') + '</p>'; });
}

function sincronizarBotonesFormato() {
    try {
        const rb = document.getElementById('rb-negrita');
        if (rb) rb.classList.toggle('activo', document.queryCommandState('bold'));
    } catch (_) { /* navegadores que no exponen estado */ }
}

function inicializarRibbon() {
    /* Portapapeles */
    on('rb-cortar', 'click', () => portapapeles('cut'));
    on('rb-copiar', 'click', () => portapapeles('copy'));
    on('rb-pegar', 'click', () => portapapeles('paste'));
    on('rb-deshacer', 'click', () => conSeleccionEd('undo'));
    on('rb-rehacer', 'click', () => conSeleccionEd('redo'));

    /* Texto */
    on('rb-fuente', 'change', (e) => conSeleccionEd('fontName', e.target.value));
    on('rb-tamano', 'change', (e) => {
        const ed = editor();
        if (!ed) return;
        ed.focus();
        const px = Math.max(6, Math.min(96, parseInt(e.target.value, 10) || 15));
        // execCommand fontSize solo acepta 1-7; envolvemos la selección en un span con px
        const sel = window.getSelection();
        if (!sel || sel.isCollapsed) { ed.style.fontSize = px + 'px'; return; }
        try {
            document.execCommand('styleWithCSS', false, true);
            document.execCommand('fontSize', false, '4');
            // normaliza los <font size="4"> creados al tamaño px pedido
            ed.querySelectorAll('font[size="4"]').forEach(f => {
                const span = document.createElement('span');
                span.style.fontSize = px + 'px';
                span.innerHTML = f.innerHTML;
                f.replaceWith(span);
            });
            /* Auditoría UI 2026-12-23: Chrome no crea <font size="4">,
               crea <span style="font-size: large"> y el tamaño pedido
               (22px) nunca se aplicaba. Se normalizan también esos. */
            ed.querySelectorAll('span[style*="font-size"]').forEach(sp => {
                if (/font-size:\s*(large|x-large|medium)/.test(sp.getAttribute('style') || '')) {
                    sp.style.fontSize = px + 'px';
                }
            });
        } catch (err) { console.warn('tamaño:', err); }
        guardarDocumento();
    });
    on('rb-negrita', 'click', () => conSeleccionEd('bold'));
    on('rb-cursiva', 'click', () => conSeleccionEd('italic'));
    on('rb-subrayado', 'click', () => conSeleccionEd('underline'));
    on('rb-tachado', 'click', () => conSeleccionEd('strikeThrough'));
    on('rb-color', 'click', () => {
        const fondo = abrirModal(_t('dlg_color'), `
            <input type="color" id="lib-color-texto" value="#2c1810" style="width:120px;height:44px;">
            <button class="btn-accion" id="lib-color-guardar">Aplicar</button>`);
        fondo.querySelector('#lib-color-guardar')?.addEventListener('click', () => {
            conSeleccionEd('foreColor', fondo.querySelector('#lib-color-texto').value);
            fondo.remove();
        });
    });
    on('rb-resaltado', 'click', () => {
        const fondo = abrirModal(_t('dlg_resaltado'), `
            <input type="color" id="lib-color-resaltado" value="#ffe9a8" style="width:120px;height:44px;">
            <button class="btn-accion" id="lib-resal-guardar">Aplicar</button>`);
        fondo.querySelector('#lib-resal-guardar')?.addEventListener('click', () => {
            conSeleccionEd('hiliteColor', fondo.querySelector('#lib-color-resaltado').value);
            fondo.remove();
        });
    });

    /* Párrafo */
    on('rb-izquierda', 'click', () => conSeleccionEd('justifyLeft'));
    on('rb-centro', 'click', () => conSeleccionEd('justifyCenter'));
    on('rb-derecha', 'click', () => conSeleccionEd('justifyRight'));
    on('rb-justificar', 'click', () => conSeleccionEd('justifyFull'));
    on('rb-menos-sangria', 'click', () => conSeleccionEd('outdent'));
    on('rb-mas-sangria', 'click', () => conSeleccionEd('indent'));
    on('rb-vinetas', 'click', () => conSeleccionEd('insertUnorderedList'));
    on('rb-numeracion', 'click', () => conSeleccionEd('insertOrderedList'));

    /* Estilos */
    on('rb-estilo', 'change', (e) => {
        const bloques = { titulo1: 'h1', titulo2: 'h2', titulo: 'h2', normal: 'p' };
        conSeleccionEd('formatBlock', bloques[e.target.value] || 'p');
    });

    /* Revisar */
    on('rb-leer', 'click', leerAlto);
    on('rb-ortografia', 'click', ribbonOrtografia);
    on('rb-traducir', 'click', () => {
        // Como DetectStudio: salta a Traducciones con el texto cargado
        const btn = $$('.nav-btn').find(b => b.dataset.panel === 'traducciones');
        if (btn) btn.click();
        const ed = $('#trad-origen-texto');
        if (ed) ed.value = 'documento';
        cargarOrigenTraduccion();
    });
    on('rb-idioma', 'click', ribbonIdioma);
    on('rb-comentario', 'click', agregarComentario);
    on('rb-contar', 'click', dialogoRecuento);

    /* Vistas */
    on('rb-vistas', 'change', (e) => aplicarVista(e.target.value));
    libroEventos();

    /* Ayuda */
    on('rb-ayuda', 'click', ribbonAyuda);
}

/* v3.25.0: la antigua vista «Libro» (texto de corrido, tipo Word) es ahora
   DOCUMENTO, y «Libro» es el lector de dos páginas. Vistas sobre el editor:
   documento / paginas / tipografia. «libro» pinta aparte (libro-marco). */
function aplicarVista(vista) {
    const ed = editor();
    if (!ed) return;
    const sel = document.getElementById('rb-vistas');
    if (sel && sel.value !== vista) sel.value = vista;
    if (vista === 'libro') {
        ed.classList.remove('vista-documento', 'vista-paginas', 'vista-tipografia');
        document.body.classList.add('modo-libro');
        /* No se puede leer un libro en un panel oculto: si el usuario cambia
           la vista desde otro panel, se viene al de Documento (y así las
           páginas se miden con el panel ya visible). */
        const btnDoc = document.querySelector('.nav-btn[data-panel="documento"]');
        if (btnDoc && !btnDoc.classList.contains('active')) btnDoc.click();
        libroAbrir();
    } else if (vista === 'original') {
        /* v3.26.0: el documento TAL COMO ES. No se edita ni se analiza aquí:
           se ve (PDF página a página, DOCX maquetado) y se puede descargar. */
        document.body.classList.remove('modo-libro');
        document.body.classList.add('modo-original');
        const marcoB = libroMarco();
        if (marcoB) marcoB.hidden = true;
        ed.classList.remove('vista-documento', 'vista-paginas', 'vista-tipografia');
        const btnDoc2 = document.querySelector('.nav-btn[data-panel="documento"]');
        if (btnDoc2 && !btnDoc2.classList.contains('active')) btnDoc2.click();
        visorExactoAbrir();
    } else {
        document.body.classList.remove('modo-libro', 'modo-original');
        const marco = libroMarco();
        if (marco) marco.hidden = true;
        const visor = document.getElementById('visor-exacto');
        if (visor) visor.hidden = true;
        if (window.visorExacto && window.visorExacto.cerrar) window.visorExacto.cerrar();
        ed.classList.remove('vista-documento', 'vista-paginas', 'vista-tipografia');
        ed.classList.add(`vista-${['documento', 'paginas', 'tipografia'].includes(vista)
            ? vista : 'documento'}`);
    }
    /* La vista NO se guarda entre sesiones (v3.26.1): el propietario pidió
       «por defecto, vista Documento, no Libro». Antes quedaba en la
       configuración y le abría siempre en Libro. Dentro de la sesión se
       cambia las veces que hagan falta. */
    delete estadoApp.config.vista;
}

/* ── Vista ORIGINAL (v3.26.0) ───────────────────────────────────────────
   Le pasa al visor el fichero de disco que se guardó al subir el documento.
   Si no hay fichero guardado (documento pegado o restaurado), se dice: la
   vista exacta necesita el archivo, no el texto. */
function visorExactoAbrir() {
    const visor = document.getElementById('visor-exacto');
    if (!visor || !window.visorExacto) return;
    visor.hidden = false;
    const disco = estadoApp.nombreDisco;
    const nombre = estadoApp.documentoActual || disco || '';
    if (!disco) {
        const zona = document.getElementById('visor-contenido');
        if (zona) {
            zona.innerHTML = '';
            const p = document.createElement('p');
            p.className = 'visor-error';
            p.textContent = _t('visor_sin_archivo');
            zona.appendChild(p);
        }
        const sin = document.getElementById('visor-no-disponible');
        if (sin) sin.hidden = true;
        const tit = document.getElementById('visor-titulo');
        if (tit) tit.textContent = nombre;
        return;
    }
    const ext = (nombre.toLowerCase().match(/\.[a-z0-9]+$/) || [''])[0];
    window.__visorT = _t;
    /* El HTML maquetado se pide por doc_id: el servidor comprueba la
       propiedad igual que en /text (nadie lee el documento de otro). */
    const idDoc = estadoApp.docIdActual || null;
    window.visorExacto.abrir({
        url: `${API_BASE}/archivos/${encodeURIComponent(disco)}`,
        nombre: nombre,
        extension: ext,
        id: idDoc,
        maqueta: idDoc ? `${API_BASE}/api/documents/${idDoc}/maqueta` : null
    });
}

/* ──────────────────────────────────────────────────────────────
   4.bis · VISTA LIBRO (v3.25.0): lector de dos páginas con paso de hoja

   NO se duplica el documento: #doc-editor sigue siendo el texto de verdad
   (los análisis, la corrección, el guardado y la exportación leen de ahí).
   Aquí se MIDE ese texto y se pinta en páginas. Es una vista de LECTURA:
   los comentarios y el formato en línea se ven en la vista Documento.

   Paginación: se parte el texto en «tokens» (palabras y saltos de línea,
   con el mismo criterio de <br>/bloques que docGetText) y se rellena una
   página oculta con las métricas exactas de una página real. Para no medir
   palabra por palabra en un libro entero, se rellena a trozos crecientes y
   se afina con bisección: un libro de 100.000 palabras se pagina en unas
   decenas de mediciones, no en cien mil.
   ────────────────────────────────────────────────────────────── */
const LIBRO = { paginas: [], actual: -1, girando: false, medidor: null,
                capitulos: [] };

function libroMarco() { return document.getElementById('libro-marco'); }

/* ── detección de capítulos e índice (v3.26.0) ─────────────────────────────
   Un manuscrito trae sus capítulos como líneas propias («Capítulo 3», «Capítol
   III») y muchas veces un índice («Índice» + «1. Títol · pàg. 7»). Se reconocen
   para que el libro se comporte como uno de papel: capítulo en página nueva y a
   la derecha, índice con puntos de línea y navegable. Las reglas son
   deliberadamente conservadoras: si no se reconoce nada, todo va como cuerpo. */
const RE_CAPITULO = /^(cap.t[ou]lo?s?\.?|chapter)\s+([0-9]+|[ivxlcdm]+)\b[:.\-–—]?\s*(.*)$/i;
const RE_INDICE = /^(.?ndex|.?ndice|index|sumari|taula de continguts|contents|table of contents)\b/i;
const RE_ENTRADA = /(\d{1,3})[.)]\s*([^·•\n]{2,90}?)\s*[·•]\s*(?:p[aáà]g(?:ina|ines)?\.?s?|pàg(?:ines)?\.?|pg\.?|p\.)\s*(\d{1,4})/gi;

/* Un bloque por línea del documento. Los espacios en blanco NO se conservan:
   en un libro los párrafos van con sangría, no separados por línea vacía. */
/* ¿Esta línea es una ENTRADA DEL ÍNDICE del documento y no un capítulo?
   Medido en un manuscrito real de 1023 páginas el 09/12/2026: su índice trae
   «Capítulo 110 · Capítulo 238 · Capítulo 364…» (título y número de página
   seguidos, sin separador) y el libro se inventaba 27 capítulos. La regla:
   una línea con forma de capítulo que va en una RACHA de tres o más iguales
   es el índice del documento, no un capítulo de verdad. */
function libroRachasIndice(lineas) {
    /* v3.26.3 · ¿esta línea con forma de capítulo es del ÍNDICE del documento?
       Regla: una línea de capítulo cuya SIGUIENTE línea con texto (como mucho a
       dos de distancia, saltando los blancos) también tiene forma de capítulo
       es una entrada de índice. Un capítulo de verdad no va seguido de otro
       capítulo: va seguido de su título o del texto.
       Medido el 09/12/2026 con un manuscrito de 1062 páginas que trae un
       índice de capítulos («Capítulo 110 · 238 · 364…»): el libro se inventaba
       27 capítulos y abría página nueva con cada uno. */
    const rachas = new Array(lineas.length).fill(false);
    const esCapitulo = (k) => {
        if (k < 0 || k >= lineas.length) return false;
        const t = (lineas[k] || '').trim();
        return !!t && RE_CAPITULO.test(t);
    };
    for (let i = 0; i < lineas.length; i++) {
        if (!esCapitulo(i)) continue;
        for (let k = i + 1; k <= Math.min(lineas.length - 1, i + 2); k++) {
            if (!(lineas[k] || '').trim()) continue;       // blanco: se sigue mirando
            if (esCapitulo(k)) rachas[i] = true;
            break;                                          // otra cosa: no es índice
        }
    }
    return rachas;
}

function libroBloques() {
    const lineas = docGetText().split('\n');
    const rachas = libroRachasIndice(lineas);
    const bloques = [];
    let trasCapitulo = false;
    const parrafo = (texto) => {
        bloques.push({ tipo: trasCapitulo ? 'inicial' : 'parrafo', texto: texto });
        trasCapitulo = false;
    };
    for (let n = 0; n < lineas.length; n++) {
        const linea = lineas[n].trim();
        if (!linea) continue;                       // el aire lo pone el CSS
        if (RE_INDICE.test(linea)) {
            bloques.push({ tipo: 'indice-titulo', texto: linea });
            trasCapitulo = false;
            continue;
        }
        if (rachas[n]) {
            /* Índice del documento: se pinta como línea de índice (con su
               número), NUNCA como capítulo: no abre página ni aparece en el
               índice navegable. */
            bloques.push({ tipo: 'indice-linea', texto: linea });
            trasCapitulo = false;
            continue;
        }
        if (RE_CAPITULO.test(linea)) {
            bloques.push({ tipo: 'capitulo', texto: linea });
            trasCapitulo = true;
            continue;
        }
        /* El índice puede venir TODO EN UNA LÍNEA (medido en un manuscrito real
           el 08/12/2026: «Índex 1. La calor… · pàg. 7 2. Cicatrius… · pàg. 17»):
           se trocea en entradas y lo que quede delante se lee como párrafo. */
        RE_ENTRADA.lastIndex = 0;
        let m = RE_ENTRADA.exec(linea);
        if (m) {
            let previo = 0;
            while (m) {
                if (m.index > previo) parrafo(linea.slice(previo, m.index).trim());
                bloques.push({ tipo: 'entrada', titulo: m[2].trim(), pagina: m[3] });
                trasCapitulo = false;
                previo = m.index + m[0].length;
                m = RE_ENTRADA.exec(linea);
            }
            if (previo < linea.length) parrafo(linea.slice(previo).trim());
            continue;
        }
        if (/^[*\-–—_•·\s]{3,}$/.test(linea)) {
            /* Separador de escena: en los manuscritos va CENTRADO (medido el
               09/12/2026: salía pegado a la izquierda como un párrafo más). */
            bloques.push({ tipo: 'separador', texto: linea.trim() });
            trasCapitulo = false;
            continue;
        }
        parrafo(linea);
    }
    return bloques;
}

function libroHtmlBloque(b) {
    if (b.tipo === 'capitulo')
        return '<h3 class="libro-cap">' + escapeHtml(b.texto) + '</h3>';
    if (b.tipo === 'indice-titulo')
        return '<h4 class="libro-ind-tit">' + escapeHtml(b.texto) + '</h4>';
    if (b.tipo === 'indice-linea')
        return '<p class="libro-ind-linea">' + escapeHtml(b.texto) + '</p>';
    if (b.tipo === 'separador')
        return '<p class="libro-separador">' + escapeHtml(b.texto) + '</p>';
    if (b.tipo === 'entrada') {
        return '<p class="libro-toc"><span class="t">' + escapeHtml(b.titulo)
            + '</span><span class="d"></span><span class="f">'
            + escapeHtml(b.pagina) + '</span></p>';
    }
    return '<p class="libro-p' + (b.tipo === 'inicial' ? ' libro-p-inicial' : '')
        + '">' + escapeHtml(b.texto) + '</p>';
}

function libroMedidor() {
    if (LIBRO.medidor) return LIBRO.medidor;
    const m = document.createElement('div');
    m.className = 'libro-medidor';
    m.setAttribute('aria-hidden', 'true');
    /* Dentro del libro abierto: los porcentajes deben resolver contra el mismo
       contenedor que las páginas o se mide otro ancho (fallo medido en el
       navegador: 460 px de medidor frente a 416 px de página → texto fuera). */
    const spread = document.getElementById('libro-spread');
    (spread || document.body).appendChild(m);
    LIBRO.medidor = m;
    return m;
}

/* ¿Cuántas palabras de este bloque caben tras el HTML que ya hay en la página?
   Relleno a trozos crecientes y bisección: un libro entero se pagina en
   decenas de mediciones, no en una por palabra. */
/* La única pregunta al navegador: «¿cabe este HTML en la página?». Vive en un
   sitio único para que las pruebas puedan sustituirla (jsdom no maqueta). */
function libroCabeHtml(m, html) {
    m.innerHTML = html;
    return m.scrollHeight <= m.clientHeight + 1;
}

function libroCabenPalabras(m, htmlBase, palabras, tipo) {
    const prueba = (k) => libroCabeHtml(
        m, htmlBase + libroHtmlBloque({ tipo: tipo, texto: palabras.slice(0, k).join(' ') }));
    if (!prueba(1)) return 0;                       // ni una palabra cabe
    let ok = 1, fin = Math.min(palabras.length, 40);
    while (fin < palabras.length && prueba(fin)) {
        ok = fin;
        fin = Math.min(fin * 2, palabras.length);
    }
    if (prueba(fin)) return fin;
    let lo = ok, hi = fin;
    while (hi - lo > 1) {
        const mid = (lo + hi) >> 1;
        if (prueba(mid)) lo = mid; else hi = mid;
    }
    return lo;
}

function libroPaginar() {
    const bloques = libroBloques();
    if (!bloques.length) return [];           // sin texto no hay páginas
    const m = libroMedidor();
    const paginas = [];                 // cada página: {bloques: [], cap: ''}
    LIBRO.capitulos = [];
    let actual = [];
    let capActual = '';
    const htmlDe = (lista) => lista.map(libroHtmlBloque).join('');
    const cierra = (recto) => {
        paginas.push({ bloques: actual, cap: capActual });
        actual = [];
        /* Capítulo en página nueva y A LA DERECHA, como en los libros de papel:
           si la próxima página caería a la izquierda, se deja una en blanco. */
        if (recto && paginas.length % 2 === 0) paginas.push({ bloques: [], cap: capActual });
    };
    for (const b of bloques) {
        if (b.tipo === 'capitulo') {
            cierra(true);
            capActual = b.texto;
        } else if (b.tipo === 'indice-titulo' && actual.length) {
            cierra(false);
        }
        let bloque = b;
        while (bloque) {
            if (libroCabeHtml(m, htmlDe(actual) + libroHtmlBloque(bloque))) {
                if (bloque.tipo === 'capitulo')
                    LIBRO.capitulos.push({ texto: bloque.texto, pagina: paginas.length });
                actual.push(bloque);
                bloque = null;
                break;
            }
            /* No cabe. Los capítulos, los títulos y las entradas de índice no se
               parten por palabras: se pasa el bloque a la página siguiente. */
            if (bloque.tipo !== 'parrafo' && bloque.tipo !== 'inicial') {
                cierra(false);
                continue;
            }
            const palabras = (bloque.texto || '').split(/\s+/).filter(Boolean);
            const tipo = bloque.tipo === 'inicial' ? 'parrafo' : bloque.tipo;
            const k = libroCabenPalabras(m, htmlDe(actual), palabras, tipo);
            if (k <= 0 || k >= palabras.length) { cierra(false); continue; }
            actual.push({ tipo: tipo, texto: palabras.slice(0, k).join(' ') });
            cierra(false);
            bloque = { tipo: tipo, texto: palabras.slice(k).join(' ') };
        }
    }
    if (actual.length || paginas.length === 0) paginas.push({ bloques: actual, cap: capActual });
    else if (actual.length) paginas.push({ bloques: actual, cap: capActual });
    return paginas;
}

/* El texto del documento se escapa SIEMPRE: esta vista pinta HTML (hace falta
   para los capítulos y los puntos del índice) y un manuscrito que contenga
   etiquetas no debe poder inyectar nada. */
function libroPoner(el, indice) {
    if (!el) return;
    const p = LIBRO.paginas[indice];
    if (!p || !p.bloques.length) {
        el.innerHTML = '';
        el.classList.add('libro-pagina-vacia');
        el.dataset.folio = '';
        el.dataset.cap = p ? p.cap : '';
        return;
    }
    el.classList.remove('libro-pagina-vacia');
    el.innerHTML = p.bloques.map(libroHtmlBloque).join('');
    el.dataset.folio = String(indice + 1);
    el.dataset.cap = p.cap || '';
}

/* Índice navegable (v3.26.0): los capítulos que se han reconocido, con la
   página REAL del libro. Si el documento trae su propio índice con números
   impresos, esos se ven en el texto; este manda a la página de verdad. */
function libroPintarIndice() {
    const lista = document.getElementById('libro-indice-lista');
    if (!lista) return;
    const caps = LIBRO.capitulos;
    if (!caps.length) {
        lista.innerHTML = '<p class="libro-indice-vacio">'
            + escapeHtml(_t('libro_indice_vacio')) + '</p>';
        return;
    }
    lista.innerHTML = caps.map((c) =>
        '<button type="button" class="libro-indice-item" data-pag="' + c.pagina + '">'
        + '<span class="t">' + escapeHtml(c.texto) + '</span>'
        + '<span class="d"></span><span class="f">' + (c.pagina + 1) + '</span>'
        + '</button>').join('');
}

function libroIrA(pagina) {
    LIBRO.actual = Math.max(0, Math.min(pagina, LIBRO.paginas.length - 1));
    libroPintar();
}

function libroPintar() {
    const izq = document.getElementById('libro-pagina-izq');
    const der = document.getElementById('libro-pagina-der');
    const estado = document.getElementById('libro-estado');
    const prev = document.getElementById('libro-prev');
    const next = document.getElementById('libro-next');
    if (!izq || !der) return;
    const n = LIBRO.paginas.length;
    if (!n) {
        libroPoner(izq, -1);
        libroPoner(der, -1);
        LIBRO.actual = -1;
        if (estado) estado.textContent = _t('libro_vacio');
        if (prev) prev.disabled = true;
        if (next) next.disabled = true;
        return;
    }
    LIBRO.actual = Math.max(0, Math.min(LIBRO.actual, n - 1));
    const L = (LIBRO.actual % 2 === 0) ? LIBRO.actual : LIBRO.actual - 1;
    libroPoner(izq, L);
    libroPoner(der, L + 1);
    if (estado) estado.textContent = _t('libro_estado', { n: L + 1, total: n });
    if (prev) prev.disabled = LIBRO.girando || L === 0;
    if (next) next.disabled = LIBRO.girando || L + 2 >= n;
}


function libroAbrir() {
    /* El marco se muestra ANTES de medir: con el libro oculto el medidor da
       0 px de ancho y TODO el documento cabría en una página (medido en el
       navegador el 08/12/2026: entraba en Libro y salía «Página 1 de 1»). */
    const marco = libroMarco();
    if (marco) marco.hidden = false;
    LIBRO.paginas = libroPaginar();
    LIBRO.actual = 0;
    libroPintar();
    const nota = document.getElementById('libro-nota');
    if (nota && _t('libro_solo_lectura') !== 'libro_solo_lectura') {
        nota.textContent = _t('libro_solo_lectura');
    }
    libroPintarIndice();
}

/* Giro de hoja. Debajo ya está pintado el destino: la hoja tapa justo lo que
   cambia. Al pasar página: el frente es la página derecha actual y el dorso
   la izquierda del destino. Al retroceder, al revés y partiendo ya girada. */
function libroGirar(sentido) {
    if (LIBRO.girando || !LIBRO.paginas.length) return;
    const L = (LIBRO.actual % 2 === 0) ? LIBRO.actual : LIBRO.actual - 1;
    const nuevoL = sentido > 0 ? L + 2 : L - 2;
    if (nuevoL < 0 || nuevoL >= LIBRO.paginas.length) return;
    const hoja = document.getElementById('libro-hoja');
    const frente = document.getElementById('libro-cara-frente');
    const dorso = document.getElementById('libro-cara-dorso');
    LIBRO.actual = nuevoL;
    const sinMov = window.matchMedia
        && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (!hoja || !frente || !dorso || sinMov) {   // sin animación: cambio directo
        libroPintar();
        return;
    }
    libroPintar();
    libroPoner(frente, sentido > 0 ? L + 1 : nuevoL + 1);
    libroPoner(dorso, sentido > 0 ? nuevoL : L);
    hoja.hidden = false;
    LIBRO.girando = true;
    libroPintar();
    if (sentido < 0) {
        hoja.classList.add('girando');            // parte girada (-180°)
        void hoja.offsetWidth;                    // reflow: sin esto no anima
        hoja.classList.remove('girando');         // y vuelve a 0°
    } else {
        hoja.classList.remove('girando');
        void hoja.offsetWidth;
        hoja.classList.add('girando');
    }
    let hecho = false;
    const fin = () => {
        if (hecho) return;
        hecho = true;
        hoja.removeEventListener('transitionend', alTerminar);
        hoja.hidden = true;
        hoja.classList.remove('girando');
        LIBRO.girando = false;
        libroPintar();
    };
    const alTerminar = (e) => { if (e.propertyName === 'transform') fin(); };
    hoja.addEventListener('transitionend', alTerminar);
    setTimeout(fin, 950);                         // respaldo si no salta el evento
}

/* Teclado y clic en las páginas, como en un lector de EPUB. */
function libroEventos() {
    on('libro-prev', 'click', () => libroGirar(-1));
    on('libro-next', 'click', () => libroGirar(1));
    /* v3.26.2: ir al principio y al final (pedido explícito del propietario). */
    on('libro-inicio', 'click', () => libroIrA(0));
    on('libro-fin', 'click', () => libroIrA(LIBRO.paginas.length - 1));
    const btnIndice = document.getElementById('libro-indice-btn');
    if (btnIndice) {
        btnIndice.addEventListener('click', () => {
            const caja = document.getElementById('libro-indice');
            if (!caja) return;
            caja.hidden = !caja.hidden;
            btnIndice.setAttribute('aria-expanded', caja.hidden ? 'false' : 'true');
            if (!caja.hidden) libroPintarIndice();
        });
    }
    const lista = document.getElementById('libro-indice-lista');
    if (lista) {
        lista.addEventListener('click', (e) => {
            const item = e.target.closest ? e.target.closest('.libro-indice-item') : null;
            if (!item) return;
            const pagina = Number(item.dataset.pag);
            if (Number.isFinite(pagina)) libroIrA(pagina);
            const caja = document.getElementById('libro-indice');
            if (caja) caja.hidden = true;
            if (btnIndice) btnIndice.setAttribute('aria-expanded', 'false');
        });
    }
    const ed = document.getElementById('doc-editor');
    document.addEventListener('keydown', (e) => {
        if (!document.body.classList.contains('modo-libro')) return;
        const t = e.target;
        if (t && (t.tagName === 'INPUT' || t.tagName === 'TEXTAREA'
                  || t.tagName === 'SELECT' || t.isContentEditable)) return;
        if (e.key === 'ArrowRight') { e.preventDefault(); libroGirar(1); }
        else if (e.key === 'ArrowLeft') { e.preventDefault(); libroGirar(-1); }
    });
    ['libro-pagina-izq', 'libro-pagina-der'].forEach((id) => {
        const el = document.getElementById(id);
        if (!el) return;
        el.addEventListener('click', () => {
            const seleccion = window.getSelection && window.getSelection().toString();
            if (seleccion) return;                // no se corta una selección
            libroGirar(id === 'libro-pagina-der' ? 1 : -1);
        });
    });
    // Cambiar el tamaño de la ventana cambia cuánto cabe en cada página.
    let reajuste = null;
    window.addEventListener('resize', () => {
        if (!document.body.classList.contains('modo-libro')) return;
        clearTimeout(reajuste);
        reajuste = setTimeout(() => { libroAbrir(); }, 250);
    });
    void ed;
}

/* ------------------------------------------------------------------ */
/* 4. Navegación de paneles                                            */
/* ------------------------------------------------------------------ */
function inicializarNavegacion() {
    $$('.nav-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            $$('.nav-btn').forEach(b => {
                b.classList.remove('active');
                b.removeAttribute('aria-current');   /* v2.7.0 Bloque C */
            });
            btn.classList.add('active');
            /* aria-current = ubicacion actual (no confundir con aria-selected,
               que es para pestanas/tablist: aqui son botones de navegacion). */
            btn.setAttribute('aria-current', 'page');
            $$('.panel').forEach(p => p.classList.remove('active'));
            const panel = document.getElementById('panel-' + btn.dataset.panel);
            if (panel) panel.classList.add('active');
            estadoApp.panelActual = btn.dataset.panel;
            estadoApp.config.panelActual = btn.dataset.panel;
            guardarConfig();
            // v3.25.0: al volver al panel Documento en vista Libro, las
            // páginas se re-miden (el panel estaba oculto: no había ancho).
            if (btn.dataset.panel === 'documento'
                && document.body.classList.contains('modo-libro')) libroAbrir();
            // El bloque FUENTE refleja la disponibilidad del documento
            actualizarEstadoFuente();
        });
    });
    restaurarPanel();
}

function restaurarPanel() {
    const CLAVES = ['documento', 'editorial', 'literario', 'correccion', 'traducciones', 'ia', 'consultas', 'escritor'];
    const guardado = estadoApp.config.panelActual;
    const clave = CLAVES.includes(guardado) ? guardado : 'documento';
    const btn = $$('.nav-btn').find(b => b.dataset.panel === clave);
    if (btn) btn.click(); else $$('.nav-btn').find(b => b.dataset.panel === 'documento')?.click();
}

/* ------------------------------------------------------------------ */
/* 5. Documento: carga de archivos, exportar, contador                 */
/* ------------------------------------------------------------------ */
/* Capa lingüística (v2.5.15): resume el idioma del documento cargado en el
   panel Documento. Se calcula cuando cambia el texto, con una pausa, para no
   llamar al servidor en cada tecla. */
let _temporizadorIdioma = null;
let _peticionIdioma = 0;   // token anti-carrera: invalida respuestas en vuelo
function actualizarIdiomaDocumento() {
    const caja = document.getElementById('lib-idioma-documento');
    if (!caja) return;
    const texto = docGetText().trim();
    if (texto.length < 60) { caja.style.display = 'none'; caja.innerHTML = ''; return; }
    clearTimeout(_temporizadorIdioma);
    const token = ++_peticionIdioma;
    _temporizadorIdioma = setTimeout(async () => {
        try {
            const r = await apiFetch('/api/idiomas', { method: 'POST', body: JSON.stringify({ texto }) });
            if (token !== _peticionIdioma) return;      // borrado o cambio: obsoleto
            const d = (r && r.data) || r;
            if (!d || !d.principal) {
                caja.style.display = 'none';
                return;
            }
            const partes = (d.idiomas || []).slice(0, 3)
                .map(x => `${escapeHtml(x.nombre)} ${x.porcentaje} %`).join(' · ');
            caja.innerHTML = _t('lang_detectado_tit', { nombre: escapeHtml(d.nombre) }) +
                (partes ? ` <span style="color:#6d4c41">(${partes})</span>` : '') +
                (d.muestreo ? ' <span style="color:#6d4c41">· '
                    + _t('lang_muestreo_corto') + '</span>' : '');
            caja.style.display = '';
        } catch (_) { caja.style.display = 'none'; }
    }, 1200);
}

function actualizarContador() {
    const caja = document.getElementById('lib-contador-documento');
    if (!caja) return;
    const texto = docGetText();
    // Misma regla de conteo que el backend (_palabras: solo letras), para que
    // el contador, el nombre del archivo y las fichas del informe coincidan.
    const palabras = (texto.match(/[a-záéíóúüñA-ZÁÉÍÓÚÑÜ]+/g) || []).length;
    caja.textContent = texto.trim()
        ? _t('ctx_recuento', { n: palabras, m: texto.length })
        : _t('ctx_sin_contenido');
}

/* Fase C (v2.4.0): el archivo original subido se conserva en el servidor y
   ahora puede descargarse tal cual desde la UI (antes quedaba allí sin
   acceso desde la aplicación). El enlace solo aparece cuando se conoce el
   nombre de disco (subida hecha en esta sesión del navegador); el backend
   comprueba además la propiedad del fichero, así que otra identidad
   recibiría 404. No se borra nunca el original al borrar el documento. */
function mostrarLinkOriginal(nombreDisco, nombreOriginal) {
    const caja = document.getElementById('caja-original');
    if (!caja) return;
    caja.innerHTML = '';
    if (!nombreDisco) return;
    const enlace = document.createElement('a');
    enlace.href = `${API_BASE}/archivos/${encodeURIComponent(nombreDisco)}`;
    enlace.download = nombreOriginal || _t('doc_original_nombre');
    enlace.textContent = _t('doc_enlace_original');
    enlace.title = _t('doc_enlace_original_title');
    enlace.style.cssText = 'margin-left:8px;font-size:12.5px;';
    caja.appendChild(enlace);
}

/* v3.26.1 · la subida con PROGRESO real. En un móvil con un PDF de mil
   páginas, `fetch` no dice nada durante minutos y el usuario no sabe si se ha
   colgado: medido el 09/12/2026 («error de red» con el navegador esperando).
   XMLHttpRequest da el evento `progress`, y si la red falla de verdad se
   distingue de un error del servidor. */
function subirConProgreso(archivo, alProgreso) {
    return new Promise(function (resolver, rechazar) {
        const xhr = new XMLHttpRequest();
        const forma = new FormData();
        forma.append('file', archivo);
        xhr.open('POST', `${API_BASE}/api/documents/upload`);
        xhr.upload.onprogress = function (e) {
            if (e.lengthComputable && typeof alProgreso === 'function') {
                alProgreso(Math.round((e.loaded / e.total) * 100));
            }
        };
        xhr.onerror = function () { rechazar(new Error('red')); };
        xhr.ontimeout = function () { rechazar(new Error('red')); };
        xhr.onload = function () {
            let datos = {};
            try { datos = JSON.parse(xhr.responseText || '{}'); } catch (e) { /* sin cuerpo */ }
            if (xhr.status >= 200 && xhr.status < 300) resolver(datos);
            else { const err = new Error('servidor'); err.datos = datos; err.estado = xhr.status; rechazar(err); }
        };
        xhr.send(forma);
    });
}

/* El texto del documento se pide aparte: si la red falla ahí (PDF enorme,
        conexión móvil que se duerme), se REINTENTA una vez antes de rendirse. */
async function textoDeDocumento(docId) {
    for (var intento = 0; intento < 2; intento++) {
        try {
            const r = await fetch(`${API_BASE}/api/documents/${docId}/text`);
            return await r.json();
        } catch (e) {
            if (intento === 1) throw e;
            await new Promise(function (res) { setTimeout(res, 1200); });
        }
    }
}

async function cargarArchivo(archivo) {
    const nombreDisplay = document.getElementById('file-name');
    const millon = 1024 * 1024;
    if (archivo.size > 20 * millon) {
        // Aviso honesto: un PDF de mil páginas puede tardar y la red móvil
        // corta. Se dice ANTES, no después de media hora.
        nombreDisplay.textContent = `${archivo.name} ${_t('doc_grande_aviso', { mb: Math.round(archivo.size / millon) })}`;
    } else {
        nombreDisplay.textContent = `${archivo.name} ${_t('doc_procesando')}`;
    }
    try {
        const datos = await subirConProgreso(archivo, function (pct) {
            nombreDisplay.textContent = `${archivo.name} ${_t('doc_subiendo', { pct: pct })}`;
        });
        nombreDisplay.textContent = `${archivo.name} ${_t('doc_procesando')}`;
        /* v4.0.3 (auditoría): aquí quedaba un `if (!resp.ok)` de la versión
           anterior a `subirConProgreso`; `resp` no existe, así que TODA
           subida por la interfaz caía en el catch con «error de red»
           aunque el servidor hubiera respondido 200 y guardado el
           documento. `subirConProgreso` ya rechaza si el servidor no
           responde 2xx, y el catch de abajo pinta el motivo real. */
        const dt = await textoDeDocumento(datos.id);
        estadoApp.documentoActual = archivo.name;
        // v3.26.0: el id abre la puerta a la vista Original (fichero tal cual)
        // y a la exportacion exacta; se guarda con el documento, no en la
        // sesion del navegador, para que no sobreviva a otro archivo.
        estadoApp.docIdActual = datos.id;
        // Los comentarios pertenecen al documento cargado: al sustituirlo por
        // otro, se reinician (sus citas ya no existen en el texto nuevo).
        estadoApp.comentarios = [];
        guardarComentarios();
        docSetText(dt.text || '');
        nombreDisplay.textContent = _t('ctx_palabras_archivo',
        { nombre: archivo.name, n: datos.word_count });
        // v3.0.0: si la extracción convencional no sacó texto útil (documento
        // escaneado o imagen), se OFRECE el OCR local en el navegador. Los
        // módulos de siempre trabajan después con el texto reconocido por la
        // vía habitual, sin saber que vino de un OCR.
        if (window.ldsOCR && typeof ocrOfrecerSiHaceFalta === 'function') {
            ocrOfrecerSiHaceFalta(archivo, datos);
        }
        // v3.9.0: si el motor universal ha detectado estructura que la lectura
        // local no resuelve bien (varios idiomas, mapa, señalización), se OFRECE
        // la pasada con visión, que progresa en segundo plano con progreso real.
        // No se lanza sola: consume cuota del servicio y el usuario decide.
        if (window.ldsProfundo && typeof window.ldsProfundo.ofrecerSiHaceFalta === 'function') {
            window.ldsProfundo.ofrecerSiHaceFalta(datos, archivo);
        }
        // Fase C: enlace al original conservado en el servidor (descargable).
        /* v3.8.0: se recuerda para repintar el enlace al cambiar de
           idioma (antes se quedaba en el idioma de la carga). */
        estadoApp.nombreDisco = datos.archivo;
        estadoApp.nombreOriginal = archivo.name;
        mostrarLinkOriginal(datos.archivo, archivo.name);
        // El análisis NO se ejecuta automáticamente al cargar: lo lanza el
        // usuario con «Preparar análisis» (panel Documento) o con el botón de
        // análisis de cada panel. Solo se invalidan los resultados del
        // documento anterior para que ninguna pestaña muestre datos viejos.
        limpiarResultadosAnalisis();
        // v3.14.1: los trabajos de IA del documento anterior se invalidan
        // (el servidor conserva sus resultados; nadie los pinta aquí).
        iaInvalidarDocumento();
        // Cambio 1 (v2.5.12): con documento cargado, la fuente «documento» se
        // habilita y se selecciona (referencia DetectStudio: establecer_texto).
        // El estado se recalcula con la misma función que usan el resto de
        // flujos, así no hay lógica duplicada.
        actualizarEstadoFuente();
        seleccionarFuenteDocumento();
    } catch (err) {
        console.warn('LibraryDS · carga', err);
        // v3.26.1: se dice QUÉ pasó, no un «error de red» a secas.
        let motivo = _t('doc_error_red');
        if (err && err.message === 'servidor') {
            motivo = (err.datos && err.datos.codigo === 'archivo_grande')
                ? _t('err_archivo_grande', { mb: (err.datos && err.datos.limite_mb) || 48 })
                : mensajeErrorServidor(err.datos || {}, _t('doc_error_carga'));
            console.warn('LibraryDS · carga rechazada por el servidor', err.estado, err.datos);
        } else if (err && err.message === 'red') {
            motivo = _t('doc_error_red_movil');
        }
        estadoApp.cargaFallida = { nombre: archivo.name, motivo: motivo };
        nombreDisplay.textContent = `${archivo.name} — ${motivo}`;
        mostrarLinkOriginal(null);
        actualizarContador();
    }
}

function dragDropEditor() {
    const ed = editor();
    if (!ed) return;
    ed.addEventListener('dragover', (e) => { e.preventDefault(); e.dataTransfer.dropEffect = 'copy'; });
    ed.addEventListener('drop', (e) => {
        e.preventDefault();
        const archivo = e.dataTransfer?.files?.[0];
        if (archivo) cargarArchivo(archivo);
    });
}

// Exporta el documento activo en el formato pedido.
// · txt: descarga directa del texto (ruta existente, sin cambios).
// · rtf/docx/pdf: el backend genera el archivo real (/api/exportar) a partir
//   del texto del editor y de su HTML enriquecido (lo que se ve es lo que se
//   exporta: negritas, cursivas, títulos, listas y alineación del Ribbon).
async function exportarDocumentoActivo(formato) {
    const texto = docGetText();
    if (!texto.trim()) return;
    const nombre = (estadoApp.documentoActual || 'documento').replace(/\.[^.]+$/, '');
    if (formato === 'txt') {
        descargarArchivo(`${nombre}.txt`, texto);
        const nombreDisplay = document.getElementById('file-name');
        if (nombreDisplay) nombreDisplay.textContent = _t('doc_exportado',
        { nombre: `${nombre}.txt` });
        return;
    }
    const nombreDisplay = document.getElementById('file-name');
    try {
        const ed = editor();
        const resp = await fetch(`${API_BASE}/api/exportar`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ formato, texto, html: ed ? ed.innerHTML : '', titulo: nombre })
        });
        if (!resp.ok) {
            const datos = await resp.json().catch(() => ({}));
            nombreDisplay.textContent = `${nombre} — ${datos.detail || _t('doc_error_exportacion')}`;
            return;
        }
        const blob = await resp.blob();
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `${nombre}.${formato}`;
        document.body.appendChild(a); a.click(); a.remove();
        setTimeout(() => URL.revokeObjectURL(url), 1500);
        nombreDisplay.textContent = _t('doc_exportado',
        { nombre: `${nombre}.${formato}` });
    } catch (err) {
        console.warn('LibraryDS · exportar', err);
        nombreDisplay.textContent = `${nombre} — ${_t('doc_error_red_exportar')}`;
    }
}

/* ------------------------------------------------------------------ */
/* Exportar datos (Editorial / Literario)                              */
/*                                                                    */
/* Exporta exactamente el análisis que se está viendo en pantalla:     */
/*  · formatos de documento: pdf, html, png, docx, odt, txt, rtf       */
/*  · formatos de datos     : csv, xlsx, ods (columnas separadas)      */
/* El texto viaja al backend (/api/exportar), que construye el archivo */
/* real: lo que se ve es lo que se exporta.                           */
/* ------------------------------------------------------------------ */

/* Descarga servida por el backend. Exporta SIEMPRE el texto del informe que se
   le pasa; no se adjunta el HTML del editor a propósito: lo que se exporta son
   los datos del análisis visible, no el documento en edición (adjuntar el HTML
   del editor haría que los formatos con formato lo prefirieran sobre el
   informe). */
async function descargarBlobDelBackend(texto, nombre, formato, html = '') {
    const nombreDisplay = document.getElementById('file-name');
    const resp = await fetch(`${API_BASE}/api/exportar`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ formato, texto, html: html || '', titulo: nombre })
    });
    if (!resp.ok) {
        const datos = await resp.json().catch(() => ({}));
        if (nombreDisplay) nombreDisplay.textContent = `${nombre} — ${datos.detail || _t('doc_error_exportacion')}`;
        return false;
    }
    const blob = await resp.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${nombre}.${formato}`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 2000);
    if (nombreDisplay) nombreDisplay.textContent = _t('doc_exportado',
        { nombre: `${nombre}.${formato}` });
    return true;
}

/* Auditoría UI 2026-12-23: descripciones por clave i18n (antes el menú
   salía entero en castellano en ca/en). */
const FORMATOS_DATOS = {
    documentos: [
        ['pdf', 'exp_pdf'], ['html', 'exp_html'], ['png', 'exp_png'],
        ['docx', 'exp_docx'], ['odt', 'exp_odt'], ['txt', 'exp_txt'],
        ['rtf', 'exp_rtf']
    ],
    datos: [
        ['csv', 'exp_csv'], ['xlsx', 'exp_xlsx'], ['ods', 'exp_ods']
    ]
};

/* Menú de formatos junto al botón que lo abre. */
const menuFormatosAbierto = { el: null };
function cerrarMenuFormatos() {
    if (menuFormatosAbierto.el) {
        menuFormatosAbierto.el.remove();
        menuFormatosAbierto.el = null;
    }
    document.querySelectorAll('.btn-menu-datos[aria-expanded="true"]')
        .forEach(b => b.setAttribute('aria-expanded', 'false'));
}

function abrirMenuFormatos(boton, alElegir) {
    if (menuFormatosAbierto.el) { cerrarMenuFormatos(); return; }
    // Acercar el botón a la vista: así el desplegable cae DEBAJO del botón en
    // lugar de tener que abrirse hacia arriba por falta de espacio.
    try {
        boton.scrollIntoView({ block: 'nearest', inline: 'nearest' });
    } catch (_) { /* navegadores antiguos: se mide tal cual */ }
    const menu = document.createElement('div');
    menu.className = 'menu-formatos';
    const grupos = [
        ['documentos', _t('exp_grupo_documento')],
        ['datos', _t('exp_grupo_datos')]
    ];
    let html = '';
    grupos.forEach(([clave, titulo]) => {
        html += `<div class="mf-grupo">${titulo}</div>`;
        html += FORMATOS_DATOS[clave].map(([ext, desc]) =>
            `<button type="button" data-formato="${ext}">
                <span class="mf-ext">${ext.toUpperCase()}</span><span>${escapeHtml(_t(desc))}</span></button>`).join('');
    });
    html += `<p class="mf-nota">${escapeHtml(_t('exp_nota'))}</p>`;
    menu.innerHTML = html;
    menu.hidden = true;
    document.body.appendChild(menu);
    // Anclado al botón (coordenadas de viewport, coherentes con position:fixed).
    // Primero se coloca junto al botón y se muestra: así offsetWidth/Height
    // devuelven el tamaño REAL (con `hidden` miden 0 y el menú se salía de la
    // pantalla en pantallas estrechas).
    const r = boton.getBoundingClientRect();
    menu.hidden = false;
    // Anclado por el borde DERECHO del botón: la posición NO depende del ancho
    // del menú (que varía al renderizar la tipografía), así el desplegable
    // queda siempre pegado al botón. Solo la altura se mide (para decidir
    // arriba/abajo), con un segundo pase por si cambia al cargar la fuente.
    const colocar = () => {
        // Anclado por el borde DERECHO del botón (no depende del ancho del
        // menú, que varía al renderizar la tipografía).
        menu.style.left = 'auto';
        menu.style.right = Math.max(8, Math.min(window.innerWidth - r.right,
                                                window.innerWidth - 8 - 232)) + 'px';
        // Preferentemente DEBAJO del botón: si el hueco es menor que el alto
        // del menú, se limita su alto al disponible (scroll interno del menú,
        // que ya lo permite) en lugar de abrirlo hacia arriba. Solo se abre
        // hacia arriba cuando ni 200 px caben debajo.
        const espacio = window.innerHeight - r.bottom - 14;
        const altoNatural = menu.scrollHeight || 380;
        if (espacio >= 200) {
            menu.style.maxHeight = Math.max(200, Math.min(espacio, altoNatural)) + 'px';
            menu.style.top = (r.bottom + 6) + 'px';
        } else {
            menu.style.maxHeight = Math.max(160, window.innerHeight - 24) + 'px';
            menu.style.top = Math.max(8, r.top - Math.min(altoNatural, window.innerHeight - 24) - 6) + 'px';
        }
    };
    colocar();
    requestAnimationFrame(colocar);
    menuFormatosAbierto.el = menu;
    boton.setAttribute('aria-expanded', 'true');
    menu.querySelectorAll('button[data-formato]').forEach(b => {
        b.addEventListener('click', () => {
            const formato = b.dataset.formato;
            cerrarMenuFormatos();
            alElegir(formato);
        });
    });
}

/* Informe editorial en texto legible (documentos) y en filas (datos). */
function filasDatosEditorial(d) {
    const filas = [['Indicador', 'Valor', 'Mensaje', 'Recomendación']];
    const ed = d.editorial || {};
    const dg = ed.diagnostico_global || {};
    filas.push(['Diagnóstico global', `${dg.puntuacion ?? '—'}/10`, dg.interpretacion || '', '']);
    const claves = ['ritmo', 'dialogo', 'estructura', 'coherencia_temporal',
        'coherencia_espacial', 'personajes', 'repeticiones', 'descripcion'];
    claves.forEach(k => {
        const ind = ed[k];
        if (!ind) return;
        filas.push([etiquetaIndicador(k), `${ind.puntuacion ?? '—'}/10`,
            ind.mensaje || '', ind.recomendacion || '']);
    });
    if (ed.ia) {
        filas.push(['Lectura IA (Step 5)',
            `${ed.ia.puntuacion_sugerida ?? '—'}/10`,
            ed.ia.valoracion_general || '']);
    }
    if (ed.contraste_ia) {
        filas.push(['Contraste IA', '', ed.contraste_ia.resumen || '']);
    }
    if (ed.capas && ed.capas.auditoria) {
        filas.push(['Auditoría', String(ed.capas.auditoria.alertas ?? 0),
            `${ed.capas.auditoria.comprobaciones ?? 0} comprobaciones`]);
    }
    Object.entries(d.escenas || {}).forEach(([k, e]) =>
        filas.push(['Presencia: ' + (e.nombre || k), `${valorEscena(d, k, e)}%`,
            `${e.numero_escenas ?? 0} escena(s)`, '']));
    const st = d.estadisticas || {};
    filas.push(['Palabras', String(st.palabras ?? '—'), '', '']);
    filas.push(['Párrafos', String(st.parrafos ?? '—'), '', '']);
    filas.push(['Oraciones', String(st.oraciones ?? '—'), '', '']);
    filas.push(['Lectura estimada', `${st.tiempo_lectura_min ?? '—'} min`, '', '']);
    (d.checklist || []).forEach(c => filas.push(['Coherencia', c.estado ? 'revisar' : 'correcto',
        c.tema || '', c.detalle || '']));
    (ed.recomendaciones || []).forEach(x => filas.push(['Aspecto a revisar', '', x, '']));
    return filas;
}

function valorEscena(d, k, e) {
    const claves = Object.keys(d.escenas || {});
    const sobreTotal = document.getElementById('ed-distribucion-total')?.checked || false;
    if (sobreTotal) return Number(e.porcentaje) || 0;
    const suma = claves.reduce((s, kk) => s + ((d.escenas[kk] || {}).palabras || 0), 0) || 1;
    return Math.round(((e.palabras || 0) / suma) * 1000) / 10;
}

function textoInformeEditorial(d) {
    const filas = filasDatosEditorial(d);
    const lineas = ['Informe editorial', ''];
    filas.slice(1).forEach(f => {
        lineas.push(f.filter(Boolean).join(' · '));
    });
    lineas.push('', 'Generado por LibraryDS desde el análisis visible.');
    return lineas.join('\n');
}

/* Informe literario en texto legible y en filas. */
function filasDatosLiterario(d) {
    const filas = [['Métrica', 'Valor', 'Detalle']];
    const leg = d.legibilidad || {};
    filas.push(['Legibilidad', `${leg.indice ?? '—'}/100`,
        [leg.nivel || '', (leg.formula_etiqueta || {})[
            (document.documentElement.lang || 'es').slice(0, 2)] || leg.formula || '']
            .filter(Boolean).join(' · ')]);
    filas.push(['Riqueza léxica (MATTR)', String(d.riqueza_lexica ?? '—'), '']);
    filas.push(['Elementos marcados', String(Object.values(d.categorias || {})
        .reduce((s, l) => s + l.length, 0)), '']);
    filas.push(['Duplicados', String((d.duplicados || []).length), '']);
    filas.push(['Frases repetidas', String((d.frases_repetidas || []).length), '']);
    Object.entries(d.categorias || {}).forEach(([k, lista]) => {
        if (!lista.length) return;
        const ejemplo = lista.slice(0, 3).map(x => x.texto).filter(Boolean).join(', ');
        filas.push(['Categoría: ' + k, String(lista.length), ejemplo]);
    });
    return filas;
}

function textoInformeLiterario(d) {
    const filas = filasDatosLiterario(d);
    const lineas = ['Informe literario', ''];
    filas.slice(1).forEach(f => { if (f.filter(Boolean).length) lineas.push(f.filter(Boolean).join(' · ')); });
    lineas.push('', 'Generado por LibraryDS desde el análisis visible.');
    return lineas.join('\n');
}

/* Informe de autoría IA: filas para datos y texto legible. */
function filasDatosIA(d) {
    const filas = [['Indicador', 'Valor', 'Detalle']];
    filas.push(['Resultado principal', `${d.categoria || '—'}`, d.motivo || '']);
    filas.push(['Probablemente humano', `${d.probabilidad_humano ?? '—'}%`, '']);
    filas.push(['Zona ambigua', `${d.probabilidad_ambiguo ?? '—'}%`, '']);
    filas.push(['Compatible con IA', `${d.probabilidad_ia ?? '—'}%`, '']);
    filas.push(['Confianza de la estimación', `${d.confianza ?? '—'}%`, '']);
    Object.entries(d.indicadores || {}).forEach(([k, v]) => {
        const exp = (d.explicacion_indicadores || {})[k] || '';
        filas.push([etiquetaIndicadorIA(k), String(v), exp]);
    });
    if (d.resumen_bloques) {
        filas.push(['Análisis por bloques', String(d.resumen_bloques.bloques),
            `media IA ${d.resumen_bloques.media_ia}%; dispersión ${d.resumen_bloques.dispersion}`]);
    }
    if (d.segunda_opinion_groq) {
        filas.push(['Segunda opinión (Groq)', `${d.segunda_opinion_groq.ia}%`,
            d.segunda_opinion_groq.comentario || '']);
    }
    filas.push(['Motor', d.proveedor || 'heurística local', d.modelo_usado || '']);
    return filas;
}

function textoInformeIA(d) {
    const filas = filasDatosIA(d);
    const lineas = ['Informe de análisis de autoría (IA)', ''];
    filas.slice(1).forEach(f => {
        if (f.filter(Boolean).length) lineas.push(f.filter(Boolean).join(' · '));
    });
    (d.evidencias || []).slice(0, 10).forEach(e => {
        if (e.texto) lineas.push('Evidencia: ' + e.texto
            + (e.fragmento ? ' «' + e.fragmento + '»' : ''));
    });
    (d.limitaciones || []).forEach(l => lineas.push('Limitación: ' + l));
    lineas.push('', 'Estimación estadística orientativa, no un veredicto de autoría.');
    lineas.push('Generado por LibraryDS desde el análisis visible.');
    return lineas.join('\n');
}

/* ── Representación HTML común de los informes (v2.5.7) ──────────────
   Los paneles exportaban TEXTO PLANO: el PDF/DOCX/HTML perdían títulos,
   negritas, listas y tablas. Ahora cadapanel construye la misma estructura
   HTML que ve el usuario y la envía al backend, que adapta esa estructura a
   cada formato (una sola representación, adaptadores por formato). */
function _escHtml(s) {
    return String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;')
        .replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

function _htmlTabla(filas) {
    if (!filas || filas.length < 2) return '';
    const [cabecera, ...resto] = filas;
    const celdas = (fila, etiqueta) => fila.map(c =>
        `<${etiqueta}>${_escHtml(c)}</${etiqueta}>`).join('');
    return '<table><thead><tr>' + celdas(cabecera, 'th') + '</tr></thead>'
        + resto.map(f => '<tr>' + celdas(f, 'td') + '</tr>').join('')
        + '</table>';
}

function _htmlLista(items) {
    if (!items || !items.length) return '';
    return '<ul>' + items.map(i => `<li>${_escHtml(i)}</li>`).join('') + '</ul>';
}

function _htmlInforme(titulo, secciones) {
    return '<h1>' + _escHtml(titulo) + '</h1>' + secciones.join('');
}

function htmlInformeEditorial(d) {
    const partes = [];
    const ed = d.editorial || {};
    const dg = ed.diagnostico_global || {};
    partes.push(`<h2>Diagnóstico global</h2><p><b>${_escHtml(dg.puntuacion ?? '—')}/10</b> — ${_escHtml(dg.interpretacion || '')}</p>`);
    partes.push(_htmlTabla(filasDatosEditorial(d)));
    if ((ed.recomendaciones || []).length) {
        partes.push('<h2>Aspectos a revisar</h2>'
            + _htmlLista(ed.recomendaciones.map(x => `${x.aspecto || ''}: ${x.sugerencia || x}`)));
    }
    return _htmlInforme('Informe editorial', partes);
}

function htmlInformeLiterario(d) {
    const leg = d.legibilidad || {};
    const partes = ['<h2>Indicadores</h2>'
        + `<p>Legibilidad: <b>${_escHtml(leg.indice ?? '—')}/100</b> (${_escHtml(leg.nivel || '')}`
        + `${leg.formula ? ' · ' + _escHtml((leg.formula_etiqueta || {})[(document.documentElement.lang || 'es').slice(0, 2)] || leg.formula) : ''})</p>`
        + `<p>Riqueza léxica (MATTR): <b>${_escHtml(d.riqueza_lexica ?? '—')}</b></p>`,
        _htmlTabla(filasDatosLiterario(d))];
    if ((d.duplicados || []).length) {
        partes.push('<h2>Duplicados</h2>' + _htmlLista(d.duplicados.slice(0, 20)));
    }
    if ((d.frases_repetidas || []).length) {
        partes.push('<h2>Frases repetidas</h2>'
            + _htmlLista(d.frases_repetidas.slice(0, 20).map(f => f.texto || f)));
    }
    return _htmlInforme('Informe literario', partes);
}

function htmlInformeIA(d) {
    const partes = [`<h2>Resultado</h2><p>Categoría: <b>${_escHtml(d.categoria || '—')}</b> · confianza <b>${_escHtml(d.confianza ?? '—')}%</b></p>`,
        '<table><thead><tr><th>Categoría</th><th>Probabilidad</th></tr></thead>'
        + `<tr><td>Probablemente humano</td><td>${_escHtml(d.probabilidad_humano ?? '—')}%</td></tr>`
        + `<tr><td>Zona ambigua</td><td>${_escHtml(d.probabilidad_ambiguo ?? '—')}%</td></tr>`
        + `<tr><td>Compatible con IA</td><td>${_escHtml(d.probabilidad_ia ?? '—')}%</td></tr></table>`,
        `<p>${_escHtml(d.motivo || '')}</p>`];
    if (d.indicadores) {
        const filas = [['Indicador', 'Valor', 'Explicación']];
        Object.entries(d.indicadores).forEach(([k, v]) =>
            filas.push([etiquetaIndicadorIA(k), String(v),
                        (d.explicacion_indicadores || {})[k] || '']));
        partes.push('<h2>Indicadores calculados</h2>' + _htmlTabla(filas));
    }
    if ((d.evidencias || []).length) {
        partes.push('<h2>Evidencias</h2>' + _htmlLista(
            d.evidencias.slice(0, 15).map(e => e.fragmento ? `${e.texto} «${e.fragmento}»` : e.texto)));
    }
    if ((d.limitaciones || []).length) {
        partes.push('<h2>Limitaciones</h2>' + _htmlLista(d.limitaciones));
    }
    partes.push(`<p><i>Motor: ${_escHtml(d.proveedor || 'heurística local')}${d.modelo_usado ? ' | ' + _escHtml(d.modelo_usado) : ''}. Resultado orientativo; no sustituye la valoración humana.</i></p>`);
    return _htmlInforme('Informe de análisis de autoría (IA)', partes);
}

function htmlDelPanel(panel, d) {
    if (panel === 'editorial') return htmlInformeEditorial(d);
    if (panel === 'literario') return htmlInformeLiterario(d);
    return htmlInformeIA(d);
}

const ES_FORMATO_DATOS = (f) => ['csv', 'xlsx', 'ods'].includes(f);

async function exportarDatosPanel(panel, formato) {
    const d = panel === 'editorial' ? estadoApp.ultimoAnalisisEditorial
        : panel === 'literario' ? estadoApp.ultimoAnalisisLiterario
        : estadoApp.ultimoAnalisisIA;
    const nombreBase = (estadoApp.documentoActual || 'documento').replace(/\.[^.]+$/, '');
    if (!d) {
        abrirModal(_t('dlg_exportar'),
            '<p>Todavía no hay resultados de este panel.</p>' +
            '<p>Pulsa <strong>«Preparar análisis»</strong> en la pestaña Documento y, ' +
            'después, vuelve a <strong>«Exportar datos»</strong>.</p>');
        return;
    }
    const filas = panel === 'editorial' ? filasDatosEditorial(d)
        : panel === 'literario' ? filasDatosLiterario(d)
        : filasDatosIA(d);
    // Formatos de DATOS: filas tabulares. Documentos: la MISMA estructura en
    // HTML (títulos, negritas, listas y tablas) para que el PDF, el DOCX y el
    // HTML conserven la presentación del análisis.
    const esDocumento = !ES_FORMATO_DATOS(formato) && formato !== 'png';
    const texto = ES_FORMATO_DATOS(formato)
        ? filas.map(f => f.map(c => String(c).replace(/[\t\r\n]+/g, ' ')).join('\t')).join('\n')
        : (panel === 'editorial' ? textoInformeEditorial(d)
            : panel === 'literario' ? textoInformeLiterario(d)
            : textoInformeIA(d));
    const html = esDocumento ? htmlDelPanel(panel, d) : '';
    await descargarBlobDelBackend(texto, `${nombreBase}.informe-${panel}`, formato,
                                  html || undefined);
}

function engancharBotonExportar(panel) {
    const boton = document.getElementById(`btn-exportar-${panel}`);
    if (!boton || boton.dataset.listook) return;
    boton.dataset.listook = '1';
    boton.addEventListener('click', (e) => {
        e.stopPropagation();
        abrirMenuFormatos(boton, (formato) => exportarDatosPanel(panel, formato));
    });
}
engancharBotonExportar('editorial');
engancharBotonExportar('literario');
engancharBotonExportar('ia');
engancharBotonExportar('consultas');
document.addEventListener('click', (e) => {
    if (!e.target.closest('.menu-formatos') && !e.target.closest('.btn-menu-datos')) {
        cerrarMenuFormatos();
    }
}, true);
document.addEventListener('keydown', (e) => { if (e.key === 'Escape') cerrarMenuFormatos(); });

/* Borrar el documento activo (con confirmación). Limpia el contenido de
   trabajo, el nombre, las estadísticas y el estado de análisis asociados, y
   permite cargar otro documento después. NUNCA borra el archivo original del
   usuario del disco (solo se limpia el estado de la sesión en LibraryDS). */
/* Limpia SOLO los resultados derivados del documento actual: Editorial,
   Literario, Corrección, Traducciones e IA. No toca configuración general ni
   preferencias (vista, idiomas, proveedores IA) ni usuarios. Se usa al borrar
   y al cargar otro documento, para que ninguna pestaña muestre resultados del
   documento anterior. */
function limpiarResultadosAnalisis() {
    const vaciar = (sel) => { const el = $(sel); if (el) el.innerHTML = ''; };
    const ocultar = (sel) => { const el = $(sel); if (el) el.style.display = 'none'; };

    // Los resultados guardados ya no corresponden al documento activo: se
    // invalidan para que «Exportar datos» no exporte un análisis anterior.
    estadoApp.ultimoAnalisisEditorial = null;
    estadoApp.ultimoAnalisisLiterario = null;
    // Con un análisis IA en curso NO se invalida su resultado pendiente: la
    // limpieza puede llegar después de la respuesta (carrera real observada:
    // «Exportar» quedaba oculto con resultados a la vista).
    if (!analisisIAEnCurso) {
        analisisListo = false;
        estadoApp.ultimoAnalisisIA = null;
        try { localStorage.removeItem(ldsPrefijo() + 'ia'); } catch (_) {}
        const _cajaIA = $('#ia-resultado');
        if (_cajaIA) _cajaIA.style.display = 'none';
        actualizarBotonesAnalisis();
    }

    // Editorial: indicadores, diagnóstico, categorías, coherencia y aspectos
    vaciar('#ed-lista-indicadores');
    vaciar('#ed-categorias');
    vaciar('#ed-coherencia-lista');
    vaciar('#ed-aspectos-lista');
    ocultar('#editorial-dashboard');
    ocultar('#ed-aspectos');
    ocultar('#ed-footer');
    const docInfo = $('#doc-info');
    if (docInfo) { docInfo.style.display = 'none'; docInfo.innerHTML = ''; }

    // Literario: rejilla, franja de métricas, HTML generado y texto resaltado
    ocultar('#lit-franja');
    vaciar('#lit-detalle-html');
    vaciar('#lit-leyenda-html');
    vaciar('#lit-texto-resaltado');
    ocultar('#lit-grid');
    const leyenda = $('#leyenda');
    if (leyenda) {
        leyenda.style.display = '';
        leyenda.innerHTML = '<p>' + _t('lit_vacio_leyenda') + '</p>';
    }

    // Corrección: contador, marcas de error, sugerencias y botón «aplicar todo»
    const contador = $('#corr-contador');
    if (contador) { contador.style.display = 'none'; contador.textContent = ''; }
    /* Auditoría v2.5.20: la detección de idioma del documento (Bloque C) es
       también un resultado del análisis: si no se limpia aquí, «Borrar
       documento» dejaba a la vista «Idioma: Español (43 % · 27 % · 20 %)»
       con el editor vacío. */
    clearTimeout(_temporizadorIdioma);
    _peticionIdioma++;          // invalida cualquier respuesta ya en vuelo
    const idiomaDoc = $('#lib-idioma-documento');
    if (idiomaDoc) { idiomaDoc.style.display = 'none'; idiomaDoc.innerHTML = ''; }
    /* El diálogo de idioma del Ribbon muestra el ajuste manual: con el
       documento borrado vuelve a «Detección automática». */
    if (estadoApp.config.idiomaDocumento !== 'auto') {
        estadoApp.config.idiomaDocumento = 'auto';
        guardarConfig();
    }
    ocultar('#corr-texto-caja');
    vaciar('#corr-texto-resaltado');
    const suger = $('#corr-sugerencia');
    if (suger) { suger.style.display = 'none'; suger.innerHTML = ''; }
    $('#corr-aplicar-todo')?.remove();
    $('#corr-deshacer')?.remove();
    window.__correccionPrevia = null;

    // Traducciones: origen pegado y resultado. El cuadro de resultado NO se
    // oculta: siempre visible con su marcador (antes quedaba display:none y la
    // traducción se renderizaba dentro sin verse).
    const resTrad = $('#resultado-traduccion');
    if (resTrad) resTrad.innerHTML =
        /* v2.9.10: con marca, para que el cambio de idioma lo retraducida. */
        `<p class="trad-placeholder" data-i18n="trad_destino_vacio">${_t('trad_destino_vacio')}</p>`;
    const origenTrad = $('#trad-texto-origen');
    if (origenTrad) origenTrad.value = '';
    localStorage.removeItem(LS_CLAVES.traduccion);

    // IA: volver al estado inicial (sin resultados de la sesión anterior). El
    // panel no muestra mensaje de «sin análisis»: solo el aviso honesto.
    const iaResultado = $('#ia-resultado');
    if (iaResultado) iaResultado.style.display = 'none';
    estadoApp.ultimoAnalisisIA = null;
    const iaInforme = $('#ia-informe');
    if (iaInforme) iaInforme.innerHTML = '';
    ['ia-fill-humano', 'ia-fill-ambiguo', 'ia-fill-ia'].forEach(id => {
        const f = document.getElementById(id);
        if (f) f.style.width = '0%';
    });
    ['ia-pct-humano', 'ia-pct-ambiguo', 'ia-pct-ia'].forEach(id => {
        const p = document.getElementById(id);
        if (p) p.textContent = '—';
    });
    document.querySelectorAll('#ia-resultado .ia-cat').forEach(el => el.classList.remove('ia-dominante'));

    actualizarContador();
}

function borrarDocumento() {
    // v3.0.4: una carga fallida también es «algo que borrar». El texto del
    // error no está en el editor, así que la comprobación anterior (editor
    // vacío = nada que hacer) dejaba el mensaje pegado en pantalla.
    const habiaFallo = !!estadoApp.cargaFallida;
    if (docIsEmpty() && !habiaFallo) return;      // nada que borrar: no molesta
    const seguro = confirm(
        _t('borrar_confirmar_titulo') + '\n\n' + _t('borrar_confirmar_texto'));
    if (!seguro) return;                          // cancelar: sin cambios
    estadoApp.cargaFallida = null;

    const ed = editor();
    if (ed) ed.innerText = '';
    estadoApp.documentoActual = null;
    estadoApp.comentarios = [];
    mostrarLinkOriginal(null);   // copia de trabajo limpiada; el original del
                                 // servidor NO se elimina (por diseño)
    window.__borradorBorradoAProposito = true;   // v4.0.1: que IndexedDB no lo reviva
    localStorage.removeItem(LS_CLAVES.doc);
    localStorage.removeItem(LS_CLAVES.nombre);
    _borradorIdbGuardarVacio();
    guardarComentarios();

    const nombreDisplay = document.getElementById('file-name');
    if (nombreDisplay) nombreDisplay.textContent = _t('doc_sin_archivo');
    limpiarResultadosAnalisis();          // todas las pestañas vuelven a su estado vacío
    // v3.14.1: el trabajo de IA que pudiera seguir en curso deja de pertenecer
    // a este documento (su respuesta tardía ya no pintará aquí).
    iaInvalidarDocumento();
    actualizarContador();                 // v3.0.4: «Sin contenido todavía»
    actualizarEstadoFuente();
    /* Cambio 1 (v2.5.12): sin documento utilizable la fuente «documento» se
       deshabilita y la selección cae en una fuente válida (sin_texto). */
    seleccionarFuenteDocumento();
}

/* Versión visible en la cabecera: se lee de /health (fuente única
   backend/version.txt) para no duplicar el número en el HTML. */
async function cargarVersion() {
    const badge = document.getElementById('app-version');
    if (!badge) return;
    try {
        const r = await fetch(`${API_BASE}/health`);
        const d = await r.json();
        if (d && d.version) badge.textContent = `v${d.version}`;
    } catch (_) { /* sin conexión: el badge queda vacío, sin versión inventada */ }
}

function inicializarDocumento() {
    on('file-upload', 'change', (e) => {
        const archivo = e.target.files?.[0];
        if (archivo) cargarArchivo(archivo);
        e.target.value = '';            // permite recargar el mismo archivo
    });

    // Botón Exportar (v2.5.10): usa el SISTEMA CONSOLIDADO de la aplicación
    // (abrirMenuFormatos), el mismo que los botones «Exportar datos» de
    // Editorial, Literario y Análisis IA: mismo aspecto, mismo desplegable
    // anclado al botón y mismo cierre. TXT sigue con descarga directa desde el
    // cliente; DOCX/PDF/RTF/HTML los genera el backend.
    const herr = $('#panel-documento .doc-tools-der');
    if (herr && !document.getElementById('btn-exportar')) {
        const btn = document.createElement('button');
        btn.id = 'btn-exportar';
        btn.className = 'btn-menu-datos';
        btn.setAttribute('aria-haspopup', 'true');
        btn.setAttribute('aria-expanded', 'false');
        /* Auditoría UI 2026-12-23: sin data-i18n, si el botón nacía
           antes que el diccionario quedaba «btn_exportar» en crudo. */
        btn.setAttribute('data-i18n', 'btn_exportar');
        btn.textContent = _t('btn_exportar');
        herr.appendChild(btn);
        btn.addEventListener('click', (e) => {
            e.stopPropagation();
            abrirMenuFormatos(btn, async (formato) => {
                if (formato === 'txt') {
                    descargarArchivo('documento.txt', docGetText());   // directo, como siempre
                    return;
                }
                const ed = editor();
                await descargarBlobDelBackend(docGetText(),
                    (estadoApp.documentoActual || 'documento').replace(/\.[^.]+$/, ''),
                    formato, ed ? ed.innerHTML : '');
            });
        });
    }

    // Borrar documento activo (con confirmación; no toca el archivo original)
    on('btn-borrar', 'click', borrarDocumento);

    dragDropEditor();

    // Guardado automático mientras se edita
    const ed = editor();
    if (ed) {
        ed.addEventListener('input', () => { guardarDocumentoDiferido(); actualizarContador(); actualizarIdiomaDocumento(); });

        // Memoria de la última selección real dentro del editor: al pulsar un botón
        // del Ribbon el navegador limpia la selección del contenteditable, así que
        // la conservamos en selectionchange (mismo comportamiento que Qt en
        // DetectStudio, donde la selección sobrevive al clic).
        const recordarSel = () => {
            const sel = window.getSelection();
            if (!sel || sel.rangeCount === 0) return;
            const rango = sel.getRangeAt(0);
            // la memoria NO se invalida al salir del editor (el foco puede pasar
            // al modal de comentario): solo se sustituye por una selección nueva
            if (!ed.contains(rango.commonAncestorContainer)) return;
            if (sel.isCollapsed) return;   // simple caret: no toca la memoria
            estadoApp.ultimaSelEditor = {
                texto: sel.toString(),
                rango: rango.cloneRange()
            };
        };
        document.addEventListener('selectionchange', recordarSel);
        // una edición real invalida la selección anterior (su rango ya no existe)
        ed.addEventListener('input', () => { estadoApp.ultimaSelEditor = null; });

        // clic sobre una marca de comentario → detalle (con opción de eliminar)
        ed.addEventListener('click', (e) => {
            const marca = e.target.closest?.('mark.comentario-marca');
            if (marca?.dataset.comentario) mostrarComentario(marca.dataset.comentario);
        });
    }

    on('btn-preparar', 'click', prepararDocumento);

    // Restaurar documento guardado
    const docGuardado = localStorage.getItem(LS_CLAVES.doc);
    if (docGuardado && ed) {
        docSetText(docGuardado);
        estadoApp.documentoActual = localStorage.getItem(LS_CLAVES.nombre) || 'documento guardado';
        const nd = document.getElementById('file-name');
        if (nd) nd.textContent = _t('doc_restaurado',
            { nombre: estadoApp.documentoActual });
    }
    actualizarContador();
}

/* ══════════════════════════════════════════════════════════════════
   v2.8.2 · textos compuestos por el frontend
   ══════════════════════════════════════════════════════════════════
   `_t` (definido arriba, junto al resto de atajos) traduce con el idioma
   activo de la interfaz: si la clave no existe devuelve la clave en lugar de
   romper el panel. */

/* Al cambiar el idioma se repintan los textos que se componen aquí (estados
   vacíos) y se vuelven a pedir al servidor los informes que estuviera
   mostrando el usuario: las narraciones de análisis las GENERA el backend
   (backend/i18n.py), así que necesita una petición nueva para llegar
   traducidas. La protección anti-carrera del cambio de idioma sigue intacta. */
/* ═══════════════════════════════════════════════════════════════════════════
   REPINTADO DINÁMICO (v3.8.0) — mecanismo único de traducción en caliente
   ═══════════════════════════════════════════════════════════════════════════
   Todo texto que el código pide a `_t()` cuelga de una función de repintado
   registrada aquí. Al cambiar el idioma, i18n avisa a
   `_ldsRepintarTextosDinamicos`, que recorre ESTE registro completo: así
   ningún texto dinámico se queda en el idioma anterior.

   Antes la lista de elementos a repintar estaba escrita a mano dentro del
   observador y se quedaba corta: el síntoma visible era «Sense contingut
   encara» en español, pero afectaba al contador de palabras, a los contadores
   de corrección, al nombre del archivo, al enlace del original y a la paleta
   de acciones (la lupa).  */
var LDS_REPINTAR = [];

function ldsRegistrarRepintado(fn) {
    if (typeof fn === "function") LDS_REPINTAR.push(fn);
}

/* Un panel que falle no debe impedir que los demás se repinten. */
function _ldsRepintarSeguro(fn) {
    try { fn(); } catch (e) { /* sigue con el resto */ }
}

/* Resultado de la última corrección, para repintarlo sin volver a pedirlo. */
var _ldsUltimaCorreccion = null;      /* { texto, modo, datos } */

function _ldsRepintarCorreccion() {
    if (!_ldsUltimaCorreccion) return;
    var ult = _ldsUltimaCorreccion;
    if (typeof correccionContador === "function") correccionContador(ult.datos);
    if (typeof resaltarErrores === "function") {
        resaltarErrores(ult.texto, ult.datos.errores || [], "corr-texto-resaltado");
    }
}

/* Nombre del documento y enlace para descargar el original. */
function _ldsRepintarDocumentoVisible() {
    var nd = document.getElementById("file-name");
    if (nd) {
        nd.textContent = (estadoApp && estadoApp.documentoActual)
            ? _t("doc_archivo_cargado", { nombre: estadoApp.documentoActual })
            : _t("doc_sin_archivo");
    }
    if (typeof mostrarLinkOriginal === "function") {
        mostrarLinkOriginal(estadoApp ? estadoApp.nombreDisco : null,
                            estadoApp ? estadoApp.nombreOriginal : null);
    }
}

/* Salida del modo lectura. */
function _ldsRepintarLectura() {
    var salir = document.getElementById("lectura-salir");
    if (salir) salir.textContent = _t("lectura_salir");
}

/* Administración: título del checkbox de panel base. */
function _ldsRepintarAdmin() {
    var cb = document.getElementById("lds-panel-base-check");
    if (cb) cb.title = _t("doc_panel_base");
}

/* Motor OCR de Stirling: línea de estado. */
function _ldsRepintarStirling() {
    if (typeof cargarEstadoStirling === "function") cargarEstadoStirling();
}

/* Paleta de acciones (la lupa): resultados y marcador de posición. */
function _ldsRepintarPaleta() {
    if (typeof paletaRender === "function") paletaRender();
    var caja = document.getElementById("paleta-buscador");
    if (caja) caja.placeholder = _t("paleta_ph");
}

function _ldsRepintarTextosDinamicos() {
    document.querySelectorAll('.estado-vacio[data-estado-vacio]').forEach(caja => {
        const panel = caja.dataset.estadoVacio;
        if (panel) estadoVacio(panel);
    });
    /* El glosario se pinta UNA vez al arrancar, antes de tener diccionario:
       sin esto sus textos se quedaban con la clave a la vista (v2.8.2). */
    const selTipo = document.getElementById('glosario-tipo');
    if (selTipo) {
        const elegido = selTipo.value;
        selTipo.innerHTML = GLOSARIO_TIPOS
            .map(x => `<option value="${x}">${glosarioTipoTexto(x)}</option>`).join('');
        selTipo.value = elegido;
    }
    if (document.getElementById('glosario-lista')) glosarioRender();
    /* El texto de reserva del resultado se compara con el idioma activo
       (v2.9.5): si no se refresca, un cambio de idioma hacía que el exportador
       tratase el hueco como un resultado real. */
    textoVacioResultado();
    /* ── v3.8.0: TODO lo dinámico se repinta desde el registro único ──
       Contador de palabras, nombre del archivo, enlace del original,
       contadores de corrección, resultado de la traducción, paleta de la lupa,
       panel de idioma, modo lectura, administración y Stirling. Antes esta
       lista estaba escrita a mano dentro del observador y se quedaba corta. */
    LDS_REPINTAR.forEach(fn => _ldsRepintarSeguro(fn));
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
    /* v3.8.0: la traducción se vuelve a pedir si había una guardada,
       igual que los análisis de arriba (su resultado lleva texto del
       idioma activo). */
    if (typeof ejecutarTraduccion === 'function'
        && (localStorage.getItem(LS_CLAVES.traduccion) || '').trim()) {
        ejecutarTraduccion();
    }
}
const _ldsUltimoAnalisis = { editorial: false, literario: false, ia: false };
if (window.i18n && window.i18n.registrar) {
    window.i18n.registrar(_ldsRepintarTextosDinamicos);
}

/* ── v3.8.0: altas en el registro de repintado ───────────────────────────
   Cada función pinta texto visible que debe seguir al idioma activo. */
ldsRegistrarRepintado(actualizarContador);
ldsRegistrarRepintado(_ldsRepintarDocumentoVisible);
ldsRegistrarRepintado(_ldsRepintarCorreccion);
ldsRegistrarRepintado(_ldsRepintarPaleta);
ldsRegistrarRepintado(_ldsRepintarLectura);
ldsRegistrarRepintado(_ldsRepintarAdmin);
ldsRegistrarRepintado(_ldsRepintarStirling);

/* ------------------------------------------------------------------ */
/* 6. Análisis editorial (dashboard 3 columnas, datos reales)          */
/* ------------------------------------------------------------------ */
/* v2.8.2: se resuelven al pintar, no al cargar: así el cambio de idioma
   las traduce sin recargar la página. */
/* v2.8.2: las claves de «coherencia» son más cortas que el identificador
   interno del indicador; sin este mapa salían las claves a la vista. */
/* v2.8.2: las claves de los indicadores de autoría IA no coinciden con el
   identificador interno que devuelve el backend. */
function etiquetaIndicadorIA(clave) {
    const mapa = {
        variabilidad_frases: 'ia_ind_variabilidad',
        riqueza_lexica_ttr: 'ia_ind_ttr',
        inicios_repetidos: 'ia_ind_inicios',
        densidad_conectores: 'ia_ind_conectores'
    };
    const k = mapa[clave] || ('ia_ind_' + clave);
    const texto = _t(k);
    return texto === k ? clave : texto;
}

const ETIQUETA_INDICADOR_CLAVE = {
    coherencia_temporal: 'ed_lbl_temp',
    coherencia_espacial: 'ed_lbl_esp',
    personajes: 'ed_lbl_pers',
    repeticiones: 'ed_lbl_rep',
    descripcion: 'ed_lbl_desc'
};
function etiquetaIndicador(clave) {
    const k = ETIQUETA_INDICADOR_CLAVE[clave] || 'ed_lbl_' + clave;
    const texto = _t(k);
    return texto === k ? clave : texto;
}

/* Iconos originales de DetectStudio recuperados (frontend/img/iconos/, SVG
   vectoriales de la app de referencia). Mapean 1:1 con las claves de los
   indicadores; el nombre del fichero es el valor del mapa. */
const ICONOS_INDICADORES = {
    ritmo: 'ritmo', dialogo: 'dialogo', estructura: 'estructura',
    coherencia_temporal: 'temporal', coherencia_espacial: 'espacial',
    personajes: 'personajes', repeticiones: 'repeticiones', descripcion: 'descripcion'
};

function claseIndicador(valor) {
    return valor < 5 ? 'bajo' : (valor < 7 ? 'medio' : '');
}

/* ══════════════════════════════════════════════════════════════
   ESTADOS VACÍOS Y PROGRESO (v2.7.0, Bloque B)
   ══════════════════════════════════════════════════════════════ */
/* v2.8.2: título y texto son CLAVES de traducción: se resuelven cada vez
   que se pintan, de modo que el cambio de idioma los traduce sin recargar. */
const ESTADOS_VACIOS = {
    editorial: {
        icono: "\u{1F4CA}", claveTitulo: 'ev_titulo_editorial',
        claveTexto: 'ev_texto_editorial'
    },
    literario: {
        icono: "\u{1F4DA}", claveTitulo: 'ev_titulo_literario',
        claveTexto: 'ev_texto_literario'
    },
    correccion: {
        icono: "\u{1F524}", claveTitulo: 'ev_titulo_correccion',
        claveTexto: 'ev_texto_correccion'
    },
    traducciones: {
        icono: "\u{1F30D}", claveTitulo: 'ev_titulo_traduccion',
        claveTexto: 'ev_texto_traduccion'
    },
    ia: {
        icono: "\u{1F916}", claveTitulo: 'ev_titulo_ia',
        claveTexto: 'ev_texto_ia'
    },
    consultas: {
        icono: "\u{1F4AC}", claveTitulo: 'ev_titulo_consultas',
        claveTexto: 'ev_texto_consultas'
    }
};

function estadoVacio(panel, opciones) {
    const contenedor = document.querySelector(`#panel-${panel} .panel-content`);
    if (!contenedor) return;
    quitarEstadoVacio(panel);
    const conf = Object.assign({}, ESTADOS_VACIOS[panel] || {}, opciones || {});
    const titulo = conf.claveTitulo ? _t(conf.claveTitulo) : (conf.titulo || "");
    const texto = conf.claveTexto ? _t(conf.claveTexto) : (conf.texto || "");
    const caja = document.createElement("div");
    caja.className = "estado-vacio";
    caja.dataset.estadoVacio = panel;
    caja.innerHTML =
        `<div class="estado-vacio-icono" aria-hidden="true">${conf.icono || "\u{1F4C4}"}</div>` +
        `<p class="estado-vacio-titulo">${titulo}</p>` +
        `<p class="estado-vacio-texto">${texto}</p>` +
        (conf.accion ? `<div class="estado-vacio-accion">${conf.accion}</div>` : "");
    contenedor.insertBefore(caja, contenedor.firstChild);
    /* v3.20.12 · Defecto medido en producción (lo vio el propietario: «la
       página está mal distribuida»). En el panel «Consultes IA» el contenido
       ES la rejilla de dos columnas, y este cuadro se colaba como tercer
       elemento de la rejilla: empujaba FUENTE a la columna derecha y dejaba
       el resultado debajo del cuadro, en la izquierda. Un cuadro a lo ancho
       arregla la distribución sin tocar la maquetación de ningún panel. */
    if (getComputedStyle(contenedor).display === 'grid') {
        caja.style.gridColumn = '1 / -1';
    }
}

function quitarEstadoVacio(panel) {
    const viejo = document.querySelector(`#panel-${panel} .estado-vacio`);
    if (viejo) viejo.remove();
}

function estadosVaciosIniciales() {
    Object.keys(ESTADOS_VACIOS).forEach(p => estadoVacio(p));
}

function progreso(etapa) {
    let barra = document.getElementById("lds-progreso");
    if (!barra) {
        barra = document.createElement("div");
        barra.id = "lds-progreso";
        barra.setAttribute("role", "status");
        barra.setAttribute("aria-live", "polite");
        barra.innerHTML =
            '<span id="lds-progreso-barra" aria-hidden="true"></span>' +
            '<span id="lds-progreso-etapa"></span>';
        document.querySelector(".app-container").insertBefore(
            barra, document.querySelector(".app-main"));
    }
    const etapaEl = document.getElementById("lds-progreso-etapa");
    if (etapa === null) {
        barra.classList.remove("activo");
        if (etapaEl) etapaEl.innerHTML = "";
        return;
    }
    if (etapaEl) etapaEl.innerHTML = semBadge('alerta', _t('sem_en_curso'))
        + ' ' + escapeHtml(etapa);
    barra.classList.add("activo");
}

/* ══════════════════════════════════════════════════════════════
   BUSCADOR DE ACCIONES (v2.7.0, Bloque D) — «paleta de comandos»
   No duplica funciones: cada accion PULSA el control real que ya
   existe (mismos permisos, confirmaciones y mensajes). Cmd/Ctrl+K
   abre; tambien hay boton en la cabecera para iPhone. Accesible:
   role=dialog, aria-modal, foco atrapado, Escape cierra, flechas y
   Enter navegan, resultados con nombre accesible.
   ══════════════════════════════════════════════════════════════ */
var rolActivo = null;   /* lo fija __ldsSesionAplicada: filtra acciones admin */

var ACCIONES_PALETA = [
    { texto: "Documento", clave: "acc_documento", categoria: "Ir a", claveCat: "cat_ir_a", palabras: "documento editor texto principal", sel: '[data-panel="documento"]' },
    { texto: "Análisis editorial", clave: "acc_analisis_editorial", categoria: "Ir a", claveCat: "cat_ir_a", palabras: "editorial indicadores escenas", sel: '[data-panel="editorial"]' },
    { texto: "Análisis literario", clave: "acc_analisis_literario", categoria: "Ir a", claveCat: "cat_ir_a", palabras: "literario manuscrito lectura", sel: '[data-panel="literario"]' },
    { texto: "Corrección", clave: "acc_correccion", categoria: "Ir a", claveCat: "cat_ir_a", palabras: "correccion ortografia puntuacion", sel: '[data-panel="correccion"]' },
    { texto: "Traducciones", clave: "acc_traducciones", categoria: "Ir a", claveCat: "cat_ir_a", palabras: "traduccion idiomas", sel: '[data-panel="traducciones"]' },
    { texto: "Análisis de autoría IA", clave: "acc_analisis_de_autoria_ia", categoria: "Ir a", claveCat: "cat_ir_a", palabras: "ia autoria inteligente", sel: '[data-panel="ia"]' },
    { texto: "Consultas IA", clave: "acc_consultas_ia", categoria: "Ir a", claveCat: "cat_ir_a", palabras: "consultas preguntas ia imagen", sel: '[data-panel="consultas"]' },
    { texto: "Preparar análisis", clave: "acc_preparar_analisis", categoria: "Documento", claveCat: "cat_documento", palabras: "analizar preparar editorial literario ia", sel: '#btn-preparar' },
    { texto: "Seleccionar archivo", clave: "acc_seleccionar_archivo", categoria: "Documento", claveCat: "cat_documento", palabras: "cargar abrir subir documento", sel: 'label[for="file-upload"]' },
    { texto: "Exportar documento", clave: "acc_exportar_documento", categoria: "Documento", claveCat: "cat_documento", palabras: "exportar docx pdf rtf txt html", sel: '#btn-exportar' },
    { texto: "Borrar documento", clave: "acc_borrar_documento", categoria: "Documento", claveCat: "cat_documento", palabras: "borrar eliminar limpiar", sel: '#btn-borrar' },
    { texto: "Corregir ortografía", clave: "acc_corregir_ortografia", categoria: "Corrección", claveCat: "cat_correccion", palabras: "ortografia deletrear", sel: '#btn-corregir-ortografia' },
    { texto: "Corregir puntuación", clave: "acc_corregir_puntuacion", categoria: "Corrección", claveCat: "cat_correccion", palabras: "puntuacion comas puntos", sel: '#btn-corregir-puntuacion' },
    { texto: "Traducir", clave: "acc_traducir", categoria: "Traducción", claveCat: "cat_traduccion", palabras: "traducir idioma destino", sel: '#btn-traduccion' },
    { texto: "Contar palabras", clave: "acc_contar_palabras", categoria: "Documento", claveCat: "cat_documento", palabras: "contar palabras caracteres estadisticas", sel: '#rb-contar' },
    { texto: "Leer en voz alta", clave: "acc_leer_en_voz_alta", categoria: "Documento", claveCat: "cat_documento", palabras: "leer voz alta escuchar", sel: '#rb-leer' },
    { texto: "Modo lectura", categoria: "Documento", palabras: "lectura enfocar sin distracciones concentracion", accion: () => alternarModoLectura() },
    { texto: "Ayuda", clave: "acc_ayuda", categoria: "Aplicación", claveCat: "cat_aplicacion", palabras: "ayuda ayuda ayuda tutorial", sel: '#rb-ayuda' },
    { texto: "Administración", clave: "acc_administracion", categoria: "Aplicación", claveCat: "cat_aplicacion", palabras: "admin administracion configurar usuarios ajustes", sel: '#btn-abrir-admin', soloAdmin: true }
];

function paletaAccionesFiltradas(q) {
    const t = (q || "").trim().toLowerCase();
    return ACCIONES_PALETA.filter(a => {
        if (a.soloAdmin && rolActivo !== "admin") return false;
        if (!t) return true;
        // La búsqueda incluye el texto TRADUCIDO: quien usa la interfaz en
        // catalán escribe en catalán (v2.8.2).
        const buscable = [_t(a.clave) || a.texto, _t(a.claveCat) || a.categoria,
                          a.palabras].join(' ').toLowerCase();
        return buscable.includes(t);
    });
}

function paletaRender(q) {
    const lista = document.getElementById("paleta-lista");
    if (!lista) return;
    const acciones = paletaAccionesFiltradas(q);
    const visibles = acciones.slice(0, 12);
    lista.innerHTML = visibles.map((a, i) =>
        `<li role="option" id="paleta-op-${i}" aria-selected="${i === 0 ? "true" : "false"}"
             data-sel="${a.sel || ''}" data-texto="${a.texto}" class="paleta-opcion${i === 0 ? " paleta-activa" : ""}">
           <span class="paleta-op-texto">${_t(a.clave) || a.texto}</span>
           <span class="paleta-op-cat">${_t(a.claveCat) || a.categoria}</span>
         </li>`).join("") ||
        '<li class="paleta-vacio" role="presentation">'
        + _t('paleta_vacio') + '</li>';
    lista.dataset.total = String(visibles.length);
    lista.dataset.indice = "0";
}

function paletaMover(delta) {
    const lista = document.getElementById("paleta-lista");
    if (!lista) return;
    const ops = [...lista.querySelectorAll('.paleta-opcion')];
    if (!ops.length) return;
    let i = Number(lista.dataset.indice || "0") + delta;
    i = Math.max(0, Math.min(ops.length - 1, i));
    ops.forEach(o => { o.classList.remove("paleta-activa"); o.setAttribute("aria-selected", "false"); });
    ops[i].classList.add("paleta-activa");
    ops[i].setAttribute("aria-selected", "true");
    lista.dataset.indice = String(i);
    ops[i].scrollIntoView({ block: "nearest" });
}

function paletaEjecutar() {
    const lista = document.getElementById("paleta-lista");
    if (!lista) return;
    const activa = lista.querySelector(".paleta-activa") || lista.querySelector(".paleta-opcion");
    if (!activa) return;
    const sel = activa.getAttribute("data-sel");
    const accion = ACCIONES_PALETA.find(a => a.texto === activa.getAttribute("data-texto"));
    paletaCerrar();
    if (accion && typeof accion.accion === "function") { accion.accion(); return; }
    const destino = document.querySelector(sel);
    if (destino) destino.click();
}

function paletaAbrir() {
    let fondo = document.getElementById("paleta-fondo");
    if (!fondo) {
        fondo = document.createElement("div");
        fondo.id = "paleta-fondo";
        fondo.innerHTML =
            '<div id="paleta-caja" role="dialog" aria-modal="true" aria-label="Buscar acciones">' +
            '  <input id="paleta-buscador" type="search" autocomplete="off" ' +
            '         placeholder="' + _t('paleta_ph') + '" ' +
            '         aria-controls="paleta-lista" aria-expanded="true">' +
            '  <ul id="paleta-lista" role="listbox" aria-label="Acciones"></ul>' +
            '  <p id="paleta-pie">' + _t('paleta_pie') + '</p>' +
            "</div>";
        document.body.appendChild(fondo);
        const input = document.getElementById("paleta-buscador");
        input.addEventListener("input", () => paletaRender(input.value));
        input.addEventListener("keydown", (e) => {
            if (e.key === "ArrowDown") { e.preventDefault(); paletaMover(1); }
            else if (e.key === "ArrowUp") { e.preventDefault(); paletaMover(-1); }
            else if (e.key === "Enter") { e.preventDefault(); paletaEjecutar(); }
            else if (e.key === "Escape") { e.preventDefault(); paletaCerrar(); }
        });
        fondo.addEventListener("click", (e) => { if (e.target === fondo) paletaCerrar(); });
        document.getElementById("paleta-lista").addEventListener("click", (e) => {
            const li = e.target.closest(".paleta-opcion");
            if (li) { li.classList.add("paleta-activa"); paletaEjecutar(); }
        });
    }
    fondo.style.display = "flex";
    paletaRender("");
    const input = document.getElementById("paleta-buscador");
    input.value = "";
    setTimeout(() => input.focus(), 30);
    document.addEventListener("keydown", paletaTecladoGlobal, true);
}

function paletaCerrar() {
    const fondo = document.getElementById("paleta-fondo");
    if (fondo) fondo.style.display = "none";
    document.removeEventListener("keydown", paletaTecladoGlobal, true);
}

function paletaTecladoGlobal(e) {
    if (e.key === "Escape") paletaCerrar();
}

function paletaAlternar() {
    const fondo = document.getElementById("paleta-fondo");
    if (fondo && fondo.style.display === "flex") paletaCerrar();
    else paletaAbrir();
}

function inicializarPaleta() {
    on("btn-paleta", "click", paletaAlternar);
    document.addEventListener("keydown", (e) => {
        if ((e.ctrlKey || e.metaKey) && (e.key === "k" || e.key === "K")) {
            e.preventDefault();
            paletaAlternar();
        }
    });
}

/* ══════════════════════════════════════════════════════════════
   MODO LECTURA SIN DISTRACCIONES (v2.7.0, Bloque G)
   Oculta ribbon, navegación y cabeceras de panel. NO toca el
   documento ni su estado: es una clase sobre <body>. Se puede
   activar/desactivar con el botón «Lectura» o con Escape.
   ══════════════════════════════════════════════════════════════ */
function modoLecturaActivo() {
    return document.body.classList.contains('modo-lectura');
}

function alternarModoLectura(forzar) {
    const activar = (typeof forzar === 'boolean') ? forzar : !modoLecturaActivo();
    document.body.classList.toggle('modo-lectura', activar);
    const btn = document.getElementById('rb-lectura');
    if (btn) btn.setAttribute('aria-pressed', String(activar));
    let salir = document.getElementById('lds-salir-lectura');
    if (activar && !salir) {
        salir = document.createElement('button');
        salir.id = 'lds-salir-lectura';
        salir.type = 'button';
        salir.textContent = _t('lectura_salir');
        salir.addEventListener('click', () => alternarModoLectura(false));
        document.body.appendChild(salir);
    } else if (!activar && salir) {
        salir.remove();
    }
    /* La barra de progreso debe seguir visible si hay un análisis en curso */
    if (activar) {
        const p = document.getElementById('lds-progreso');
        if (p) p.style.display = '';
    }
}

function inicializarModoLectura() {
    on('rb-lectura', 'click', () => alternarModoLectura());
    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape' && modoLecturaActivo()
            && !(document.getElementById('paleta-fondo')
                 && document.getElementById('paleta-fondo').style.display === 'flex')) {
            alternarModoLectura(false);
        }
    });
}

/* ══════════════════════════════════════════════════════════════
   GLOSARIO DEL DOCUMENTO (v2.7.0, Bloque F)
   Entradas del usuario (términos, nombres propios, personajes,
   lugares, variantes, definiciones, notas) guardadas en
   localStorage bajo la identidad activa: SIN servidor, SIN base de
   datos y con el MISMO aislamiento por usuario que el documento.
   Opcionalmente se adjunta a las instrucciones de traducción.
   ══════════════════════════════════════════════════════════════ */
/* v2.8.2: el valor guardado sigue siendo el texto en español (las entradas
   antiguas lo usan); para MOSTRAR se traduce con esta tabla. */
const GLOSARIO_TIPOS = ['Término', 'Nombre propio', 'Personaje', 'Lugar',
                        'Variante', 'Definición', 'Nota'];
const GLOSARIO_TIPOS_CLAVE = {
    'Término': 'glosario_tipo_termino',
    'Nombre propio': 'glosario_tipo_propio',
    'Personaje': 'glosario_tipo_personaje',
    'Lugar': 'glosario_tipo_lugar',
    'Variante': 'glosario_tipo_variante',
    'Definición': 'glosario_tipo_definicion',
    'Nota': 'glosario_tipo_nota'
};
function glosarioTipoTexto(tipo) {
    const clave = GLOSARIO_TIPOS_CLAVE[tipo];
    return clave ? _t(clave) : (tipo || _t(GLOSARIO_TIPOS_CLAVE['Término']));
}

function glosarioLeer() {
    try {
        const raw = localStorage.getItem(LS_CLAVES.glosario);
        const lista = raw ? JSON.parse(raw) : [];
        return Array.isArray(lista) ? lista : [];
    } catch (_) { return []; }
}

function glosarioGuardar(lista) {
    try { localStorage.setItem(LS_CLAVES.glosario, JSON.stringify(lista)); } catch (_) {}
}

function glosarioRender() {
    const ul = document.getElementById('glosario-lista');
    if (!ul) return;
    const lista = glosarioLeer();
    if (!lista.length) {
        ul.innerHTML = '<li class="glosario-vacio">' + _t('glosario_vacio_texto') + '</li>';
        return;
    }
    ul.innerHTML = lista.map((e, i) => `
        <li class="glosario-item">
            <span class="glosario-tipo">${escapeHtml(glosarioTipoTexto(e.tipo))}</span>
            <b>${escapeHtml(e.termino || '')}</b>
            ${e.definicion ? `<span class="glosario-def">${escapeHtml(e.definicion)}</span>` : ''}
            <button class="glosario-borrar" data-ind="${i}" aria-label="${_t('glosario_quitar', { termino: escapeHtml(e.termino || 'entrada') })}">✕</button>
        </li>`).join('');
    ul.querySelectorAll('.glosario-borrar').forEach(btn => {
        btn.addEventListener('click', () => {
            const lista2 = glosarioLeer();
            lista2.splice(parseInt(btn.dataset.ind, 10), 1);
            glosarioGuardar(lista2);
            glosarioRender();
        });
    });
}

function glosarioAnadir() {
    const termino = (document.getElementById('glosario-termino')?.value || '').trim();
    const tipo = document.getElementById('glosario-tipo')?.value
        || GLOSARIO_TIPOS_CLAVE['Término'] ? document.getElementById('glosario-tipo')?.value || 'Término' : 'Término';
    const definicion = (document.getElementById('glosario-definicion')?.value || '').trim();
    if (!termino) {
        const err = document.getElementById('glosario-error');
        if (err) err.textContent = _t('glosario_err_vacio');
        return;
    }
    const lista = glosarioLeer();
    if (lista.some(e => (e.termino || '').toLowerCase() === termino.toLowerCase())) {
        const err = document.getElementById('glosario-error');
        if (err) err.textContent = _t('glosario_err_duplicado');
        return;
    }
    lista.push({ tipo, termino, definicion, ts: Date.now() });
    glosarioGuardar(lista);
    const err = document.getElementById('glosario-error');
    if (err) err.textContent = '';
    const t = document.getElementById('glosario-termino');
    const d = document.getElementById('glosario-definicion');
    if (t) t.value = '';
    if (d) d.value = '';
    glosarioRender();
    if (t) t.focus();
}

/* Texto del glosario para adjuntarlo a una traducción (si está activado). */
function glosarioTextoParaTraduccion() {
    const usa = document.getElementById('glosario-usar');
    if (usa && !usa.checked) return '';
    const lista = glosarioLeer();
    if (!lista.length) return '';
    return 'Glosario del usuario (respétalo en la traducción): '
        + lista.map(e => `${e.termino}${e.definicion ? ' = ' + e.definicion : ''} [${e.tipo}]`).join('; ')
        + '.';
}

function inicializarGlosario() {
    const tipo = document.getElementById('glosario-tipo');
    if (tipo && !tipo.options.length) {
        tipo.innerHTML = GLOSARIO_TIPOS
            .map(t => `<option value="${t}">${glosarioTipoTexto(t)}</option>`).join('');
    }
    /* Auditoría UI 2026-12-23: el botón es type=submit; con click +
       submit, glosarioAnadir corría dos veces y la segunda (campo ya
       limpio) dejaba el error «escribe el término» tras añadir bien. */
    const form = document.getElementById('glosario-form');
    if (form) form.addEventListener('submit', (e) => { e.preventDefault(); glosarioAnadir(); });
    glosarioRender();
}

async function prepararDocumento() {
    /* v2.7.0 Bloque B: progreso visible por etapas REALES (tres análisis
       secuencionales). Indeterminado a propósito: no hay porcentaje real. */
    try {
        progreso(_t('doc_preparando_editorial'));
        await analizarDocumento();
        progreso(_t('doc_preparando_literario'));
        await analizarLiterario();
        progreso(_t('doc_preparando_ia'));
        await prepararAnalisisIA();
    } finally {
        progreso(null);   // siempre se limpia, también si algo falla
    }
}

/* Presencia por categorías. Dos vistas (control «distribución sobre el total»):
   · sin marcar (por defecto): reparto entre las categorías detectadas
     (cada una sobre la suma de palabras categorizadas; la suma es 100 %).
   · marcado: presencia sobre el total del manuscrito (puede sumar >100 %).
   Las barras se escalan respecto al valor máximo de la vista activa. */
function renderCategorias(data) {
    const cat = document.getElementById('ed-categorias');
    if (!cat || !data.escenas) return;
    const claves = Object.keys(data.escenas);
    const sobreTotal = document.getElementById('ed-distribucion-total')?.checked || false;
    const sumaCats = claves.reduce((s, k) => s + (data.escenas[k].palabras || 0), 0) || 1;
    const valor = (k) => {
        const e = data.escenas[k];
        if (sobreTotal) return Number(e.porcentaje) || 0;
        return Math.round((e.palabras || 0) / sumaCats * 1000) / 10;
    };
    const maxPct = Math.max(1, ...claves.map(valor));
    cat.innerHTML = claves.map(k => {
        const e = data.escenas[k];
        const pct = valor(k);
        return `
        <div class="ed-categoria">
            <div class="ed-categoria-fila">
                <span class="ed-categoria-nombre"><img class="ed-cat-icon" src="img/iconos/${k}.svg" alt="" aria-hidden="true"> ${escapeHtml(e.nombre || k)}</span>
                <span class="ed-categoria-escenas">${pct}% · ${e.numero_escenas ?? 0} escena(s)</span>
            </div>
            <div class="ed-categoria-barra">
                <div class="ed-categoria-fill" style="width:${Math.round(pct / maxPct * 100)}%;background:${e.color || '#90a4ae'}"></div>
            </div>
        </div>`;
    }).join('');
}

function renderChecklistEditorial(data) {
    const coh = document.getElementById('ed-coherencia-lista');
    if (coh && Array.isArray(data.checklist)) {
        coh.innerHTML = data.checklist.map(c => `
            <div class="ed-coherencia-item">
                ${semBadge(c.estado ? 'alerta' : 'ok')} <strong>${escapeHtml(c.tema)}</strong><br>${escapeHtml(c.detalle || '')}
            </div>`).join('');
    }
}

/* Contraste con NVIDIA Step 5 en segundo plano (v3.10.0).
   El análisis local ya está publicado; si la IA responde, su lectura se
   añade al panel, a los datos exportables y al checklist. Si falla, el
   análisis local sigue intacto y el servidor devuelve el motivo. */
/* v3.14.1: sondeo con estado, espera creciente y COORDINACIÓN explícita
   entre documento, trabajo y resultado.

   Medido en producción con v3.14.0:
     · un trabajo de IA podía tardar ~14 min (dos esperas de 300 s + reintento
       del proveedor) mientras el frontal dejaba de sondear a los ~7 min → el
       usuario se quedaba sin la lectura aunque el trabajo siguiera vivo;
     · si el documento cambiaba a mitad, la lectura del documento ANTERIOR
       aparecía después en el bloque (respuesta tardía sin dueño).

   Solución de raíz:
     1. el sondeo acompaña al trabajo MIENTRAS SIGA ACTIVO: el backend informa
        un estado explícito (pendiente / en_proceso / completado / fallo), la
        espera crece y hay un horizonte muy superior al peor caso medido. Si
        se agota, se dice la verdad sin darlo por perdido: el resultado queda
        en el servidor y se recupera al recargar o al reanalizar.
     2. cada resultado se aplica SOLO si sigue correspondiendo al documento y
        a la sesión que lo pidieron (huella del documento + identidad). Un
        cambio, borrado o sustitución invalida el bloque al instante: una
        respuesta tardía de otro trabajo no sobrescribe nada. Los resultados
        válidos siguen cacheados en el servidor para cuando se pidan.
     3. el trabajo se lanza UNA sola vez por documento: mientras hay uno en
        curso no se inicia otro, y el resultado cacheado no recalcula nada.

   sin IA el análisis local queda publicado igual. */
const IA_POLL_ESPERA = 15000;      // s entre sondeos (crece con el tiempo)
const IA_POLL_INTENTOS = 200;      // tope amplio: >> los 14 min del peor caso
const IA_CONFIG = Object.assign({
    esperaInicial: 4000,           // el primer sondeo es rápido
    espera: IA_POLL_ESPERA,
    intentos: IA_POLL_INTENTOS
}, (window.LDS_IA_CONFIG || {}));

/* Huella LOCAL del documento (no criptográfica a propósito: es solo una clave
   de coordinación en este navegador; el servidor guarda la suya por SHA-256). */
function iaHuellaDocumento(texto) {
    let h = 0x811c9dc5;
    for (let i = 0; i < texto.length; i++) {
        h ^= texto.charCodeAt(i) & 0xff;
        h = (h * 0x01000193) >>> 0;
    }
    return ('0000000' + h.toString(16)).slice(-8);
}

/* Documento que la interfaz está mostrando/consultando en este momento. */
let iaSeguimiento = null;
/* {huella, usuario, texto, gen, t0, recuperado,
    pendientes:{literario,editorial}, esperas:{}, temporizadores:{}} */
let iaGeneracion = 0;      // sube con cada invalidación: muere todo lo en vuelo

function iaVigente(gen, usuario) {
    return iaSeguimiento !== null
        && iaSeguimiento.gen === gen
        && sigueSiendoMismaIdentidad(usuario);
}

/* ¿Sigue siendo el documento (y la sesión) que pidió este resultado? */
function iaCoincide(texto, usuario) {
    return iaSeguimiento !== null
        && iaSeguimiento.huella === iaHuellaDocumento(texto)
        && sigueSiendoMismaIdentidad(usuario);
}

/* ¿Es el texto del documento que se está mostrando AHORA? Protege el pintado
   local de respuestas tardías: si el documento cambió mientras el motor
   respondía, sus resultados no tocan el documento nuevo. */
function iaEsDocumentoActivo(texto) {
    let actual = '';
    try { actual = docGetText(); } catch (_) { return false; }
    return !!actual.trim() && iaHuellaDocumento(actual) === iaHuellaDocumento(texto);
}

function iaEstadoDe(r) {
    if (!r || typeof r !== 'object') return 'error';
    if (r.estado === 'pendiente' || r.estado === 'en_proceso'
        || r.estado === 'completado' || r.estado === 'fallo') return r.estado;
    /* compatibilidad con respuestas antiguas (solo «status») */
    if (r.status === 'en_proceso') return 'en_proceso';
    if (r.status === 'success') return r.motivo ? 'fallo' : 'completado';
    return 'error';
}

/* ── trabajo pendiente recordado (recuperación al recargar la página) ── */
function iaPendienteClave() { return ldsPrefijo() + 'ia_trabajo'; }
function iaMarcarPendiente() {
    try {
        if (!iaSeguimiento) return;
        localStorage.setItem(iaPendienteClave(), JSON.stringify({
            huella: iaSeguimiento.huella,
            ts: iaSeguimiento.t0 }));
    } catch (_) { /* sin localStorage: nada que recordar */ }
}
function iaLimpiarPendiente() {
    try { localStorage.removeItem(iaPendienteClave()); } catch (_) {}
}

/* Detiene TODOS los sondeos en curso. Los bucles viejos se dan por vencidos
   en su próxima comprobación (su «gen» ya no coincide): ninguna respuesta
   tardía puede escribir en el documento nuevo. */
function iaDetenerSondeos() {
    if (iaSeguimiento) {
        Object.keys(iaSeguimiento.temporizadores || {}).forEach(d => {
            try { clearTimeout(iaSeguimiento.temporizadores[d]); } catch (_) {}
        });
        iaGeneracion++;
    }
    iaSeguimiento = null;
}

/* Cambio, borrado o sustitución de documento: el bloque de IA deja de
   pertenecer a lo que se ve. No se borra ningún resultado del servidor. */
function iaInvalidarDocumento() {
    iaDetenerSondeos();
    iaLimpiarPendiente();
}

/* ── bloque de lectura IA (panel Literario) ─────────────────────────── */
function iaBloqueLit() {
    /* Si el panel se volvió a renderizar (cambio de pestaña, limpieza de
       resultados), el bloque queda HUÉRFANO: ya no pinta en pantalla. Se
       detecta por `document.contains` y se reconstruye bajo el contenedor
       actual, para que un resultado tardío tenga dónde aparecer. */
    const b = document.getElementById('lit-ia-bloque');
    if (b && !document.contains(b)) b.remove();
    return document.getElementById('lit-ia-bloque');
}
function iaAsegurarBloqueLit() {
    /* Crea el bloque si no existe (lo necesita la recuperación al recargar:
       el panel llega vacío y la lectura guardada tiene que tener sitio). */
    let b = iaBloqueLit();
    if (!b) {
        const resumen = document.getElementById('lit-detalle-html');
        if (!resumen) return null;
        b = document.createElement('div');
        b.className = 'lit-ia';
        b.id = 'lit-ia-bloque';
        resumen.appendChild(b);
    }
    return b;
}
function iaTituloLit() { return `<h5>${_t('lit_detalle_ia_titulo')}</h5>`; }
function iaBloqueLitPintar(html) {
    const b = iaBloqueLit();
    if (b) b.innerHTML = html;
}
function iaBloqueLitPendiente(recuperando) {
    iaBloqueLitPintar(iaTituloLit() + '<p class="lit-ia-cargando">'
        + _t(recuperando ? 'ia_recuperando' : 'lit_detalle_ia_pendiente')
        + '</p>');
}
function iaBloqueLitProgreso(edadS) {
    const min = Math.max(1, Math.round((edadS || 0) / 60));
    iaBloqueLitPintar(iaTituloLit() + '<p class="lit-ia-cargando">'
        + _t('ia_llegando_con_min', { n: min }) + '</p>');
}
function iaBloqueLitFallo(motivo) {
    iaBloqueLitPintar(iaTituloLit() + '<p>' + _t('ia_fallo_mensaje',
        { motivo: escapeHtml(String(motivo || '')) }) + '</p>');
}
function iaBloqueLitSigueCurso() {
    iaBloqueLitPintar(iaTituloLit() + '<p>' + _t('ia_sigue_curso') + '</p>');
}
function iaNotaRecuperada() {
    return '<p class="ia-nota">' + _t('ia_nota_recuperada') + '</p>';
}

async function iaConsultar(ruta, dominio, texto, identidad, aplicar) {
    /* El seguimiento del documento lo crea la acción del usuario
       (`analizarDocumento`) o la reanudación (`iaReanudarPendiente`). Una
       LLAMADA TARDÍA con el texto de otro documento no toma el control: si el
       documento activo no es el suyo, aborta en silencio (su resultado sigue
       cacheado en el servidor para cuando se pida). */
    const huella = iaHuellaDocumento(texto);
    if (!iaSeguimiento || iaSeguimiento.huella !== huella) return;
    const seg = iaSeguimiento;
    if (seg.pendientes[dominio]) return;       // ya hay un bucle: no duplicar
    seg.pendientes[dominio] = true;
    seg.esperas[dominio] = IA_CONFIG.esperaInicial;

    const gen = seg.gen;
    const usuario = identidad;
    for (let intento = 0; intento < IA_CONFIG.intentos; intento++) {
        if (!iaVigente(gen, usuario)) return;  // documento o sesión distintos
        let r = null;
        try {
            r = await apiFetch(ruta, {
                method: 'POST', body: JSON.stringify({ texto })
            });
        } catch (e) {
            r = null;                           // red: se reintenta, no se rinde
        }
        if (!iaVigente(gen, usuario)) return;   // respuesta tardía sin dueño

        const estado = iaEstadoDe(r);
        if (estado === 'completado') {
            seg.pendientes[dominio] = false;
            iaProgresoFin();
            try { aplicar(r, { recuperado: seg.recuperado }); }
            catch (_) { /* pintar nunca rompe el análisis */ }
            return;
        }
        if (estado === 'fallo') {
            seg.pendientes[dominio] = false;
            iaProgresoFin();
            if (dominio === 'literario') {
                iaBloqueLitFallo(r && r.motivo);
            } else {
                try { aplicar(r, { recuperado: seg.recuperado }); }
                catch (_) { /* ídem */ }
            }
            return;
        }
        if (estado === 'error' && r) {           // el servidor dijo «error»
            seg.pendientes[dominio] = false;
            iaProgresoFin();
            if (dominio === 'literario') {
                iaBloqueLitFallo(r.error || 'error');
            }
            return;
        }
        /* pendiente o en_proceso: sigue trabajando, se espera y se reintenta */
        if (dominio === 'literario') {
            iaBloqueLitProgreso(r && r.edad_s ? r.edad_s
                : (Date.now() - seg.t0) / 1000);
        }
        if (Date.now() - seg.t0 > IA_CONFIG.espera * IA_CONFIG.intentos) {
            seg.pendientes[dominio] = false;
            iaProgresoFin();
            /* El trabajo NO se pierde: queda en el servidor. Se dice la verdad
               sin inventar resultado y sin dejarlo en «llegando» para siempre. */
            if (dominio === 'literario') iaBloqueLitSigueCurso();
            return;
        }
        await new Promise(ok => setTimeout(ok, seg.esperas[dominio]));
        /* espera creciente: sondeos frecuentes al principio, espaciados
           después (evita peticiones innecesarias en trabajos largos) */
        seg.esperas[dominio] = Math.min(
            seg.esperas[dominio] + 5000, IA_CONFIG.espera);
    }
    seg.pendientes[dominio] = false;
    iaProgresoFin();
    if (dominio === 'literario') iaBloqueLitSigueCurso();
}

/* El marcador del documento se CONSERVA también cuando el trabajo termina:
   así, al recargar la página o volver a entrar, la lectura (o el motivo) se
   recupera sola desde el servidor. Solo se borra al invalidar el documento
   (cambio, borrado o sustitución) o al empezar con otro documento. */
function iaProgresoFin() {
    return;
}

/* Recuperación al cargar: si el documento guardado tiene un trabajo
   recordado, se REANUDA la consulta (nunca se relanza el trabajo). */
function iaReanudarPendiente() {
    if (iaSeguimiento) {
        /* La reanudación puede haber arrancado antes de que auth.js aplicara
           la sesión (identidadActiva == null). Si la identidad cambió, el
           sondeo previo quedó sin dueño: se detiene y se rehace con la
           identidad real. Si es la misma, no se toca nada (idempotente). */
        if (iaSeguimiento.usuario === identidadActiva) return;
        iaDetenerSondeos();
    }
    let g = null;
    try {
        g = JSON.parse(localStorage.getItem(iaPendienteClave()) || 'null');
    } catch (_) { g = null; }
    if (!g || !g.huella) return;
    const texto = docGetText();
    if (!texto.trim() || iaHuellaDocumento(texto) !== g.huella) {
        iaLimpiarPendiente();                   // el documento ya no está
        return;
    }
    iaGeneracion++;
    /* El horizonte mide el esfuerzo de sondeo de ESTA sesión, no la edad
       total del trabajo: mientras el servidor dice «en_proceso» el trabajo
       vive, y darle un margen nuevo por página es lo correcto (la edad real
       se muestra igual, para que el usuario sepa cuánto lleva). */
    iaSeguimiento = { huella: g.huella, usuario: identidadActiva, texto,
        gen: iaGeneracion, t0: Date.now(), recuperado: true,
        pendientes: {}, esperas: {}, temporizadores: {} };
    iaAsegurarBloqueLit();      // el panel llega vacío: la lectura tendrá sitio
    iaBloqueLitPendiente(true);                 // «recuperando…»
    iaConsultar('/literario_ia', 'literario', texto, identidadActiva,
        (r, info) => {
            if (!iaCoincide(texto, identidadActiva)) return;
            const el = iaBloqueLit();
            if (!el) return;
            if (!r.ia) {                        // motivo real, legible
                el.innerHTML = iaTituloLit() + '<p>' + _t('ia_fallo_mensaje',
                    { motivo: escapeHtml(String(r.motivo || '')) }) + '</p>';
                return;
            }
            el.innerHTML = htmlLecturaIaLit(r.ia, r.contraste_ia)
                + iaNotaRecuperada();
        });
    /* El contraste editorial solo se pinta si el análisis local del documento
       está en pantalla; si no, queda cacheado en el servidor y aparecerá con
       el siguiente análisis (nada se inventa ni se relanza). */
    iaConsultar('/analyze_ia', 'editorial', texto, identidadActiva, (r) => {
        const data = estadoApp && estadoApp.ultimoAnalisisEditorial;
        if (!data || !data.editorial) return;   // sin panel: cache sirve
        if (r.ia) data.editorial.ia = r.ia;
        if (r.contraste_ia) data.editorial.contraste_ia = r.contraste_ia;
        if (r.checklist && Array.isArray(data.checklist)) {
            const i = data.checklist.findIndex(c => c.tema === r.checklist.tema);
            if (i >= 0) data.checklist[i] = r.checklist;
            else data.checklist.push(r.checklist);
            renderChecklistEditorial(data);
        }
    });
}

async function analizarIaEditorialSegundoPlano(texto, data, identidad) {
    await iaConsultar('/analyze_ia', 'editorial', texto, identidad, (r) => {
        /* Una respuesta tardía de OTRO documento o de otra sesión no toca
           estos datos: el contraste editorial pertenece a su documento. */
        if (!iaCoincide(texto, identidad)) return;
        if (!data || !data.editorial) return;
        if (r.ia) data.editorial.ia = r.ia;
        if (r.contraste_ia) data.editorial.contraste_ia = r.contraste_ia;
        if (r.checklist && Array.isArray(data.checklist)) {
            const i = data.checklist.findIndex(c => c.tema === r.checklist.tema);
            if (i >= 0) data.checklist[i] = r.checklist;
            else data.checklist.push(r.checklist);
            renderChecklistEditorial(data);
        }
    });
}

async function analizarDocumento() {
    const texto = docGetText();
    if (!texto.trim()) {
        const dash = document.getElementById('editorial-dashboard');
        if (dash) dash.style.display = 'none';
        // Sin documento no hay lectura que mostrar ni trabajo que seguir.
        iaInvalidarDocumento();
        return;
    }
    const identidadPeticion = identidadActiva;
    // v3.14.1: el seguimiento IA se fija para ESTE documento antes de lanzar
    // nada. Si el documento ya tiene un trabajo en curso, se le sigue (no se
    // inicia otro); si es un documento nuevo, el anterior deja de pintar.
    if (!iaSeguimiento || iaSeguimiento.huella !== iaHuellaDocumento(texto)) {
        iaInvalidarDocumento();
        iaGeneracion++;
        iaSeguimiento = { huella: iaHuellaDocumento(texto),
            usuario: identidadPeticion, texto, gen: iaGeneracion,
            t0: Date.now(), recuperado: false,
            pendientes: {}, esperas: {}, temporizadores: {} };
        iaMarcarPendiente();
    } else if (!iaSeguimiento.pendientes.literario
               && !iaSeguimiento.pendientes.editorial) {
        // mismo documento, trabajos ya resueltos: se vuelve a consultar (el
        // servidor responde desde caché, sin llamar al proveedor otra vez)
        iaSeguimiento.pendientes = {};
        iaSeguimiento.esperas = {};
        iaMarcarPendiente();
    }
    // El análisis local se publica ya; la lectura de NVIDIA Step 5 llega en
    // segundo plano por /analyze_ia y se añade al panel cuando responde.
    const r = await apiFetch('/analyze', {
        method: 'POST',
        body: JSON.stringify({ texto })
    });
    if (!r || !r.data) {
        // Antes se volvía en silencio: el usuario pulsaba «Preparar análisis» y
        // no ocurría nada. Ahora se dice qué ha pasado (v2.2.1).
        const leyenda = document.getElementById('leyenda') || document.getElementById('ed-lista-indicadores');
        const mensaje = escapeHtml(mensajeErrorServidor(r,
            'No se pudo completar el análisis. Vuelve a pulsar «Preparar análisis».'));
        if (leyenda) {
            leyenda.innerHTML = `<p style="color:var(--terracota);">${mensaje}</p>`;
        } else {
            abrirModal(_t('dlg_analisis_editorial'), `<p>${mensaje}</p>`);
        }
        return;
    }
    // la sesión cambió (o caducó) mientras se analizaba: se descarta
    if (!sigueSiendoMismaIdentidad(identidadPeticion)) return;
    // v3.14.1: el documento cambió (o se borró) mientras se analizaba: sus
    // resultados ya no corresponden a lo que se muestra.
    if (!iaEsDocumentoActivo(texto)) return;
    const data = r.data;
    const editorial = data.editorial || {};
    const stats = data.estadisticas || {};
    const dg = editorial.diagnostico_global || {};

    const dash = document.getElementById('editorial-dashboard');
    if (dash) dash.style.display = 'grid';
    const footer = document.getElementById('ed-footer');
    if (footer) footer.style.display = 'block';
    /* v2.9.11: con resultados, el aviso «aún no has preparado el análisis»
       deja de tener sentido y tapaba la cabecera descriptiva. */
    quitarEstadoVacio("editorial");

    /* Columna izquierda: indicadores con mensaje y recomendación */
    const lista = document.getElementById('ed-lista-indicadores');
    if (lista) {
        const claves = ['ritmo', 'dialogo', 'estructura', 'coherencia_temporal',
            'coherencia_espacial', 'personajes', 'repeticiones', 'descripcion'];
        lista.innerHTML = claves.map(k => {
            const ind = editorial[k];
            if (!ind) return '';
            const v = ind.puntuacion;
            const cls = claseIndicador(v);
            return `
            <div class="ed-indicador ${cls}" title="${_t('ed_indice_title')}">
                <div class="ed-indicador-fila">
                    <span class="ed-indicador-nombre"><img class="ed-ind-icon" src="img/iconos/${ICONOS_INDICADORES[k] || k}.svg" alt="" aria-hidden="true"> ${etiquetaIndicador(k)}</span>
                    <span class="ed-indicador-valor">${semBadge(semNivel('nivelPuntuacion', v), v.toFixed(1) + '/10')}</span>
                </div>
                <div class="ed-barra"><div class="ed-barra-fill" style="width:${Math.round(v * 10)}%"></div></div>
                <p class="ed-indicador-mensaje">${escapeHtml(ind.mensaje || '')}</p>
                <p class="ed-indicador-recomendacion">💡 ${escapeHtml(ind.recomendacion || '')}</p>
            </div>`;
        }).join('');
    }

    /* Columna izquierda arriba: diagnóstico global */
    if (lista) {
        const diagnostico = document.createElement('div');
        diagnostico.className = 'ed-diagnostico';
        diagnostico.innerHTML = `
            <div class="dg-puntuacion">${dg.puntuacion ?? '—'}/10 ${dg.puntuacion != null ? semBadge(semNivel('nivelPuntuacion', dg.puntuacion)) : ''}</div>
            <p class="dg-texto">${escapeHtml(dg.interpretacion || '')}</p>
            <ul>${(editorial.recomendaciones || []).map(x => `<li>${escapeHtml(x)}</li>`).join('')}</ul>`;
        lista.insertBefore(diagnostico, lista.firstChild);
    }

    /* Columna central: presencia por categorías (escenas reales del motor) */
    estadoApp.ultimoAnalisisEditorial = data;
    renderCategorias(data);

    /* Columna central abajo: coherencia e incongruencias (checklist real) */
    renderChecklistEditorial(data);

    /* NVIDIA Step 5 en segundo plano (v3.10.0): no bloquea el análisis */
    analizarIaEditorialSegundoPlano(texto, data, identidadPeticion);

    /* Columna derecha: aspectos que conviene revisar (recomendaciones) */
    const asp = document.getElementById('ed-aspectos-lista');
    if (asp) {
        const datos = editorial.recomendaciones || [];
        asp.innerHTML = datos.length
            ? datos.map(x => `<div class="ed-coherencia-item">• ${escapeHtml(x)}</div>`).join('')
            : '<div class="ed-coherencia-item">✓ Sin aspectos especialmente bajos: revisa las escenas que más se aparten de la media.</div>';
        const cajaAspectos = document.getElementById('ed-aspectos');
        if (cajaAspectos) cajaAspectos.style.display = 'block';
    }

    /* Info del panel Documento */
    const docInfo = document.getElementById('doc-info');
    if (docInfo) {
        docInfo.style.display = 'block';
        docInfo.innerHTML =
            `<div class="chip"><strong>${_t('rec_palabras')}</strong> ${stats.palabras ?? '—'}</div>` +
            `<div class="chip"><strong>${_t('rec_parrafos')}</strong> ${stats.parrafos ?? '—'}</div>` +
            `<div class="chip"><strong>${_t('rec_oraciones')}</strong> ${stats.oraciones ?? '—'}</div>` +
            `<div class="chip"><strong>${_t('rec_tiempo')}</strong> ${stats.tiempo_lectura_min ?? '—'} min</div>`;
    }
    actualizarContador();
    actualizarEstadoFuente();
    _ldsUltimoAnalisis.editorial = true;   // v2.8.2: se puede retraducir
}

on('ed-distribucion-total', 'change', () => {
    // Conmuta entre «reparto entre categorías detectadas» (por defecto) y
    // «distribución sobre el total del manuscrito», sin volver a analizar.
    if (estadoApp.ultimoAnalisisEditorial) renderCategorias(estadoApp.ultimoAnalisisEditorial);
});

/* ------------------------------------------------------------------ */
/* 7. Análisis literario (4 cajas + texto resaltado clicable)          */
/* ------------------------------------------------------------------ */
async function analizarLiterario() {
    const texto = docGetText();
    const rejilla = document.getElementById('lit-grid');
    const leyenda_vacia = document.getElementById('leyenda');
    if (!texto.trim()) {
        if (rejilla) rejilla.style.display = 'none';
        if (leyenda_vacia) leyenda_vacia.innerHTML = '<p>' + _t('lit_vacio_leyenda') + '</p>';
        return;
    }
    const identidadPeticion = identidadActiva;
    const r = await apiFetch('/literario', { method: 'POST', body: JSON.stringify({ texto }) });
    if (!r || !r.data) {
        if (leyenda_vacia) leyenda_vacia.innerHTML = '<p style="color:var(--terracota);">'
            + escapeHtml(mensajeErrorServidor(r, 'No se pudo contactar con el motor literario.'))
            + '</p>';
        return;
    }
    if (!sigueSiendoMismaIdentidad(identidadPeticion)) return;   // sesión cambiada
    // v3.14.1: el documento cambió (o se borró) mientras el motor literario
    // respondía: sus resultados no tocan el documento nuevo.
    if (!iaEsDocumentoActivo(texto)) return;
    const d = r.data;
    if (rejilla) rejilla.style.display = 'grid';
    if (leyenda_vacia) leyenda_vacia.style.display = 'none';
    const franja = document.getElementById('lit-franja');
    if (franja) franja.style.display = 'flex';

    // Franja superior: cinco métricas uniformes, cada una con su «qué mide»
    pintarIndicadoresLit(d);

    // Detalle (resumen + análisis final) y leyenda: HTML real del motor
    const setHtml = (id, html) => { const el = document.getElementById(id); if (el) el.innerHTML = html; };
    setHtml('lit-detalle-html', (d.resumen_detalle_html || '')
        + (d.analisis_final_html || ''));
    setHtml('lit-leyenda-html', d.leyenda_html || '');

    /* Texto analizado: reconstruye con marcas a partir de los rangos reales,
       con anclas de capítulo para poder saltar dentro del manuscrito */
    const caja = document.getElementById('lit-texto-resaltado');
    if (caja) {
        const cat = d.categorias || {};
        const COLORES_MARCA = {
            repeticiones: '#F1DC61', frecuencia: '#F4A261', coloquialismos: '#62B878',
            vulgarismos: '#F06A74', tecnicismos: '#128D8A', cultismos: '#5668B7',
            latinismos: '#D6A500', modismos: '#00A6A6', arcaismos: '#8D5524',
            extranjerismos: '#79B7E3', terminos_recientes: '#B77BC8',
            duplicados: '#E57373'
        };
        // anclas de capítulo (posición -> número) para el selector
        const caps = [];
        const reCap = /cap[íi]tulo\s+(\d+|[IVXLCDM]+)/gi;
        let mc;
        while ((mc = reCap.exec(texto)) !== null) caps.push({ pos: mc.index, num: mc[1].toUpperCase() });
        const marcas = [];
        for (const clave in cat) {
            for (const dEl of cat[clave]) {
                marcas.push({ inicio: dEl.inicio, fin: dEl.fin, texto: dEl.texto, cat: clave });
            }
        }
        marcas.sort((a, b) => a.inicio - b.inicio);
        // elimina solapamientos (el motor ya deduplica; por si acaso)
        const limpias = [];
        let ultimo = -1;
        for (const m of marcas) {
            if (m.inicio >= ultimo) { limpias.push(m); ultimo = m.fin; }
        }
        /* Auditoría v2.5.20 — el manuscrito se compone con emisión MONÓTONA.
           Antes, la ancla de capítulo podía escribir una posición ya emitida:
           `pos` retrocedía y el texto se volvía a cortar (defecto real
           reproducido con el documento de referencia: encabezados partidos
           «Capítulo 2 — La » y 1 511 caracteres perdidos de 11 909).
           Regla: nunca se retrocede. Una ancla que caiga dentro de una zona ya
           emitida se coloca en la siguiente posición libre (la navegación por
           capítulos sigue funcionando) en lugar de re-emitir texto. */
        let html = '';
        let pos = 0;
        let anclasPendientes = [];
        const vaciarAnclas = () => {
            for (const c of anclasPendientes) {
                html += `<a id="lit-cap-${c.num}" class="lit-ancla-cap"></a>`;
            }
            anclasPendientes = [];
        };
        const eventos = [
            ...caps.map(c => ({ t: 'a', p: c.pos, num: c.num })),
            ...limpias.map(m => ({ t: 'm', p: m.inicio, fin: m.fin, m }))
        ].sort((x, y) => x.p - y.p || (x.t === 'a' ? -1 : 1));
        for (const ev of eventos) {
            if (ev.p < pos) {
                if (ev.t === 'a') anclasPendientes.push(ev);   // se emitirá luego
                continue;                                      // una marca ya cubierta se omite
            }
            vaciarAnclas();
            html += escapeHtml(texto.slice(pos, ev.p));
            if (ev.t === 'a') {
                html += `<a id="lit-cap-${ev.num}" class="lit-ancla-cap"></a>`;
                pos = ev.p;
            } else {
                const color = COLORES_MARCA[ev.m.cat] || '#E0E0E0';
                html += `<span class="lit-marca" data-cat="${ev.m.cat}" style="background:${color};"
                    title="${escapeHtml(ev.m.cat)} ${_t('ed_click_detalle')}">${escapeHtml(ev.m.texto)}</span>`;
                pos = ev.fin;
            }
        }
        vaciarAnclas();
        html += escapeHtml(texto.slice(pos));
        caja.innerHTML = html;

        // selector «Ir a capítulo»
        const selCap = document.getElementById('lit-cap-select');
        if (selCap) {
            selCap.innerHTML = caps.length
                ? '<option value="">—</option>' + caps.map(c => `<option value="${c.num}">Cap. ${c.num}</option>`).join('')
                : '<option value="">(sin capítulos)</option>';
        }

        /* Panel Detalle ENRIQUECIDO (v3.12.0): categoría, apariciones,
           capítulos, contextos REALES (frases, no «…palabra…»), cómo lo
           detecta el motor, por qué merece o no revisión, recomendación y
           confianza. La lectura de la IA llega después, en segundo plano, y
           se añade aquí mismo sin borrar el resumen. */
        const _cajaElemento = document.getElementById('lit-elemento-detalle');
        const resumenHtml = (d.resumen_detalle_html || '')
            + (d.analisis_final_html || '');
        setHtml('lit-detalle-html', resumenHtml);
        if (_cajaElemento) { _cajaElemento.style.display = 'none'; _cajaElemento.innerHTML = ''; }

        const abrirElemento = (cat, textoMarca) => {
            if (!_cajaElemento) return;
            const detalleCat = (d.detalle || []).find(c => c.categoria === cat);
            const elementos = (d.categorias[cat] || [])
                .filter(x => x.texto.toLowerCase() === textoMarca.toLowerCase());
            const primera = elementos[0] || {};
            // Tipo real del elemento: un nombre propio, un rótulo de
            // capítulo o un verbo de atribución NUNCA son repeticiones de
            // estilo, aunque el motor los haya contado.
            const tipo = primera.tipo || null;
            const esEstilistica = tipo === 'nombre_propio'
                || tipo === 'elemento_estructural'
                || tipo === 'atribucion_de_dialogo';
            // contexto real: el motor ya manda la frase completa
            const contextos = [];
            for (const e of elementos.slice(0, 3)) {
                if (e.contexto && !contextos.includes(e.contexto)) {
                    contextos.push(e.contexto);
                }
            }
            const capitulos = [];
            for (const e of elementos) {
                const n = e.capitulo;
                if (n !== null && n !== undefined && !capitulos.includes(String(n))) {
                    capitulos.push(String(n));
                }
            }
            const filas = [];
            const nombreCat = (detalleCat && detalleCat.nombre)
                || nombreCategoriaLit(cat);
            const explicacion = (detalleCat && detalleCat.explicacion)
                || explicacionCategoriaLit(cat);
            filas.push(`<dt>${_t('lit_detalle_categoria')}</dt><dd>${escapeHtml(nombreCat)}</dd>`);
            filas.push(`<dt>${_t('lit_detalle_apariciones')}</dt><dd>${elementos.length || (primera.veces || 1)}</dd>`);
            if (capitulos.length) {
                filas.push(`<dt>${_t('lit_detalle_capitulos')}</dt><dd>${escapeHtml(capitulos.join(', '))}</dd>`);
            }
            if (explicacion) {
                filas.push(`<dt>${_t('lit_detalle_explicacion')}</dt><dd>${escapeHtml(explicacion)}</dd>`);
            }
            const motivo = !esEstilistica
                && (cat === 'duplicados'
                    || (cat === 'repeticiones'
                        && (detalleCat || {}).capitulos
                        && (detalleCat.capitulos.length || 0) <= 2
                        && elementos.length >= 3));
            if (tipo && TIPO_LIT_CLAVE[tipo]) {
                filas.push(`<dt>${_t('lit_detalle_tipo')}</dt><dd>${_t(TIPO_LIT_CLAVE[tipo])}</dd>`);
            }
            filas.push(`<dt>${_t('lit_detalle_motivo')}</dt><dd>${
                escapeHtml(motivo ? _t('lit_detalle_motivo_si')
                                  : _t('lit_detalle_motivo_no'))}</dd>`);
            filas.push(`<dt>${_t('lit_detalle_recomendacion')}</dt><dd>${
                escapeHtml(recomendacionCategoriaLit(cat, motivo))}</dd>`);
            const confianza = esEstilistica
                ? 'alta'
                : (elementos.length >= 3 ? 'alta'
                    : (elementos.length === 2 ? 'media' : 'baja'));
            filas.push(`<dt>${_t('lit_detalle_confianza')}</dt><dd>${semBadge(confianza === 'alta' ? 'ok' : (confianza === 'media' ? 'alerta' : 'error'), _t('lit_confianza_' + confianza))}</dd>`);
            const html = [`<h5>${escapeHtml(nombreCat)} · “${escapeHtml(textoMarca)}”</h5>`,
                '<dl>' + filas.join('') + '</dl>'];
            if (contextos.length) {
                html.push('<b>' + _t('lit_detalle_contextos') + '</b>');
                contextos.forEach(c => html.push(
                    `<span class="lit-ctx">“${escapeHtml(c)}”</span>`));
            }
            html.push(`<div class="lit-accion"><a href="#" data-lit-cerrar>${_t('lit_detalle_cerrar')}</a></div>`);
            _cajaElemento.innerHTML = html.join('');
            _cajaElemento.style.display = 'block';
            const cerrar = _cajaElemento.querySelector('[data-lit-cerrar]');
            if (cerrar) cerrar.addEventListener('click', (ev) => {
                ev.preventDefault();
                _cajaElemento.style.display = 'none';
                _cajaElemento.innerHTML = '';
                setHtml('lit-detalle-html', resumenHtml);
            });
        };

        caja.querySelectorAll('.lit-marca').forEach(marcar => {
            marcar.addEventListener('click', () => {
                caja.querySelectorAll('.lit-marca.lit-activa')
                    .forEach(m => m.classList.remove('lit-activa'));
                marcar.classList.add('lit-activa');
                abrirElemento(marcar.dataset.cat, marcar.textContent);
            });
        });
    }

    // guardado para la exportación de datos (informe y tablas)
    estadoApp.ultimoAnalisisLiterario = d;
    _ldsUltimoAnalisis.literario = true;   // v2.8.2: se puede retraducir
    quitarEstadoVacio("literario");        // v2.9.11: hay resultados
    actualizarContador();
    // La lectura de NVIDIA Step 5 llega en SEGUNDO PLANO y se añade al panel
    // Detalle sin borrar el resumen ni bloquear la interfaz (v3.12.0).
    analizarIaLiterariaSegundoPlano(texto, identidadPeticion);
}

// Selector de capítulo del manuscrito literario: salta al ancla correspondiente
on('lit-cap-select', 'change', (e) => {
    const num = e.target.value;
    if (!num) return;
    const ancla = document.getElementById('lit-cap-' + num);
    if (ancla) ancla.scrollIntoView({ behavior: 'smooth', block: 'start' });
});

/* ------------------------------------------------------------------ */
/* 7b. Análisis Literario: etiquetas, indicadores y capa IA (v3.12.0)   */
/* ------------------------------------------------------------------ */

/* Tipo real de un elemento marcado (lo clasifica el motor, no la
   categoría): un nombre propio o un rótulo estructural no es un defecto. */
const TIPO_LIT_CLAVE = {
    nombre_propio: 'lit_ind_nombre_propio',
    elemento_estructural: 'lit_ind_estructura',
    atribucion_de_dialogo: 'lit_ind_habla',
    frecuencia_alta_relativa: 'lit_ind_frecuencia'
};

/* Nombre visible de una categoría literaria (mismo mapa que el motor). */
function nombreCategoriaLit(clave) {
    const k = 'cat_' + clave;
    const t = _t(k);
    return t === k ? clave : t;
}

/* Explicación de la categoría: qué es y qué NO es. */
function explicacionCategoriaLit(clave) {
    const k = 'def_' + clave;
    const t = _t(k);
    return t === k ? '' : t;
}

/* Recomendación razonada: depende de la categoría y de si es acumulación. */
function recomendacionCategoriaLit(clave, acumulacion) {
    if (clave === 'duplicados') {
        return acumulacion
            ? _t('rec_dup_acumulado')
            : _t('rec_dup_simple');
    }
    if (clave === 'repeticiones' || clave === 'frecuencia') {
        return acumulacion ? _t('rec_rep_revisar') : _t('rec_rep_observar');
    }
    return _t('rec_generica_lit');
}

/* Tarjetas de la franja: valor + «qué mide» en el idioma activo. */
function pintarIndicadoresLit(d) {
    const poner = (id, txt) => { const el = document.getElementById(id); if (el) el.textContent = txt; };
    const leg = d.legibilidad || {};
    const _langUi = (document.documentElement.lang || 'es').slice(0, 2);
    const _formula = (leg.formula_etiqueta || {})[_langUi] || leg.formula || '';
    poner('lit-m-legibilidad', `${leg.indice ?? '—'}/100 (${leg.nivel_texto || '—'})`
        + (_formula ? ` · ${_formula}` : ''));
    poner('lit-m-mattr', String(d.riqueza_lexica ?? '—'));
    poner('lit-m-elementos', String(Object.values(d.categorias || {})
        .reduce((s, l) => s + l.length, 0)));
    poner('lit-m-duplicados', String((d.duplicados || []).length || 0));
    poner('lit-m-frases', String((d.frases_repetidas || []).length || 0));
    const peque = (id, clave) => {
        const el = document.getElementById(id);
        if (el) el.querySelector('small').textContent = _t(clave);
    };
    peque('lit-m-legibilidad-caja', 'ind_legibilidad_t');
    peque('lit-m-mattr-caja', 'ind_riqueza_t');
    peque('lit-m-elementos-caja', 'ind_elementos_t');
    peque('lit-m-duplicados-caja', 'ind_duplicados_t');
    peque('lit-m-frases-caja', 'ind_frases_t');
}

/* Lectura de la IA en SEGUNDO PLANO: el análisis local ya está publicado.
   Si la IA falla o no está, no se borra nada ni se bloquea la interfaz. */
async function analizarIaLiterariaSegundoPlano(texto, identidad) {
    const resumen = document.getElementById('lit-detalle-html');
    if (!resumen) return;
    /* Una respuesta tardía del documento anterior no toca el bloque del
       documento activo: ni lo crea ni lo pone «pendiente». */
    if (!iaSeguimiento || iaSeguimiento.huella !== iaHuellaDocumento(texto)) return;
    iaAsegurarBloqueLit();
    iaBloqueLitPendiente(false);
    await iaConsultar('/literario_ia', 'literario', texto, identidad,
        (r, info) => {
        /* Solo pinta si el documento y la sesión siguen siendo los mismos. */
        if (!iaCoincide(texto, identidad)) return;
        const el = document.getElementById('lit-ia-bloque');
        if (!el) return;
        if (!r.ia) {
            el.innerHTML = iaTituloLit() + '<p>' + _t('ia_fallo_mensaje',
                { motivo: escapeHtml(String(r.motivo || '')) }) + '</p>';
            return;
        }
        el.innerHTML = htmlLecturaIaLit(r.ia, r.contraste_ia)
            + (info && info.recuperado ? iaNotaRecuperada() : '');
    });
}

function htmlLecturaIaLit(ia, contraste) {
    const f = [];
    f.push(`<h5>${_t('lit_detalle_ia_titulo')}</h5>`);
    if (ia.valoracion_general) {
        f.push(`<p>${escapeHtml(ia.valoracion_general)}</p>`);
    }
    const lista = (etq, claves) => {
        if (!claves || !claves.length) return '';
        return `<b>${_t(etq)}</b><ul>${
            claves.map(x => `<li>${escapeHtml(String(x))}</li>`).join('')}</ul>`;
    };
    f.push(lista('lit_detalle_ia_fortalezas', ia.fortalezas));
    f.push(lista('lit_detalle_ia_riesgos', ia.riesgos));
    f.push(lista('lit_detalle_ia_rep_del', ia.repeticiones_deliberadas));
    f.push(lista('lit_detalle_ia_rep_inv', ia.repeticiones_involuntarias));
    const personajes = (ia.personajes_principales || []).join(', ');
    if (personajes) {
        f.push(`<p><b>${_t('lit_detalle_ia_personajes')}</b>: ${escapeHtml(personajes)}</p>`);
    }
    if (ia.registro) {
        f.push(`<p><b>${_t('lit_detalle_ia_registro')}</b>: ${escapeHtml(ia.registro)}</p>`);
    }
    if (ia.voz_narrativa) {
        f.push(`<p><b>${_t('lit_detalle_ia_voz')}</b>: ${escapeHtml(ia.voz_narrativa)}</p>`);
    }
    if (contraste && contraste.resumen) {
        f.push(`<p><b>${_t('lit_detalle_ia_contraste')}</b>: ${escapeHtml(contraste.resumen)}</p>`);
    }
    return f.join('');
}

/* ------------------------------------------------------------------ */
/* 8. Corrección (ortografía y puntuación con motor real del backend)  */
/* ------------------------------------------------------------------ */
function resaltarErrores(texto, errores, cajaId) {
    const caja = document.getElementById(cajaId);
    if (!caja) return;
    const limpias = [...errores]
        .filter(e => typeof e.offset === 'number' && typeof e.length === 'number')
        .sort((a, b) => a.offset - b.offset);
    let html = '';
    let pos = 0;
    limpias.forEach((e, i) => {
        if (e.offset < pos) return;
        html += escapeHtml(texto.slice(pos, e.offset));
        html += `<span class="corr-marca-error" data-ind="${i}"
            title="${escapeHtml(e.sugerencias?.length || 0)} ${_t('correccion_sugerencias_lbl')}">${escapeHtml(texto.substr(e.offset, e.length))}</span>`;
        pos = e.offset + e.length;
    });
    html += escapeHtml(texto.slice(pos));
    caja.innerHTML = html;
    caja.querySelectorAll('.corr-marca-error').forEach(m => {
        m.addEventListener('click', () => {
            m.parentElement.querySelectorAll('.corr-marca-error').forEach(x => x.classList.remove('seleccionada'));
            m.classList.add('seleccionada');
            const e = limpias[parseInt(m.dataset.ind, 10)];
            correccionRenderSugerencia(e, texto);   /* v2.7.0 Bloque E: con categoría */
        });
    });
}

/* ══════════════════════════════════════════════════════════════
   CORRECCIÓN CON CATEGORÍAS (v2.7.0, Bloque E)
   El motor (backend/app.py) ya devuelve «tipo» por error; aquí se
   hace visible: chip de categoría con color accesible y recuento.
   Los mensajes del motor NUNCA se inventan ni se endurecen: una
   falta de «¿» es puntuación, no un error gramatical inventado.
   ══════════════════════════════════════════════════════════════ */
const CATEGORIAS_CORRECCION = {
    "ortografía":   { etiqueta: "Ortografía",   clase: "corr-cat-ortografia",
                      desc: "Forma de la palabra" },
    "ortografia":   { etiqueta: "Ortografía",   clase: "corr-cat-ortografia",
                      desc: "Forma de la palabra" },
    "puntuación":   { etiqueta: "Puntuación",   clase: "corr-cat-puntuacion",
                      desc: "Signos y su colocación" },
    "puntuacion":   { etiqueta: "Puntuación",   clase: "corr-cat-puntuacion",
                      desc: "Signos y su colocación" },
    "duplicado":    { etiqueta: "Repetición",   clase: "corr-cat-duplicado",
                      desc: "Palabra repetida" }
};
function correccionCategoria(e) {
    /* v2.7.0: se prefiere «regla» (precisa) y se cae a «tipo». El motor
       usa regla=ortografia | palabra_duplicada | desconocida y
       tipo=ortografía | lenguaje | puntuación. */
    const reglas = {
        ortografia:         CATEGORIAS_CORRECCION["ortografía"],
        palabra_duplicada:  CATEGORIAS_CORRECCION["duplicado"],
        desconocida:        { etiqueta: "Revisar", clase: "corr-cat-revisar",
                              desc: "No está en el diccionario: revisa tú (puede ser nombre propio)" }
    };
    const tipo = (e && (e.regla || e.tipo)) || "";
    return reglas[tipo] || CATEGORIAS_CORRECCION[tipo] ||
        { etiqueta: "Revisar", clase: "corr-cat-revisar", desc: "" };
}
function correccionRenderSugerencia(e, texto) {
    const cat = correccionCategoria(e);
    const suger = document.getElementById('corr-sugerencia');
    if (!suger || !e) return;
    suger.style.display = 'block';
    suger.innerHTML = `
        ${semBadge(cat.clase === 'corr-cat-ortografia' ? 'error' : 'alerta', cat.etiqueta)}
        <strong>${escapeHtml(e.palabra || '—')}</strong> — ${escapeHtml(e.mensaje || '')}
        ${e.sugerencias?.length ? `<br>Sugerencias: ${e.sugerencias.slice(0, 5).map(s =>
            `<button class="corr-btn-aplicar" data-palabra="${escapeHtml(s)}">${escapeHtml(s)}</button>`).join(' ')}` : ''}
        <div><small>Clic en una sugerencia para aplicarla. ${cat.desc}</small></div>`;
    suger.querySelectorAll('.corr-btn-aplicar').forEach(btn => {
        btn.addEventListener('click', () => cambiarPalabra(e, btn.dataset.palabra, texto));
    });
}
function correccionContador(d) {
    const c = document.getElementById('corr-contador');
    if (!c || !d) return;
    const porTipo = {};
    (d.errores || []).forEach(e => {
        const etiqueta = correccionCategoria(e).etiqueta;
        porTipo[etiqueta] = (porTipo[etiqueta] || 0) + 1;
    });
    const desglose = Object.entries(porTipo)
        .map(([k, v]) => `${k}: ${v}`).join(' · ');
    c.style.display = 'block';
    c.innerHTML = semBadge(semNivel('nivelConteo',
            d.conteo?.errores ?? (d.errores || []).length,
            d.conteo?.sugerencias ?? 0)) + ' '
        + escapeHtml(_t('corr_contador_errores',
            { n: d.conteo?.errores ?? (d.errores || []).length })
        + _t('corr_contador_sugerencias',
            { n: d.conteo?.sugerencias ?? 0 })
        + (desglose ? _t('corr_contador_desglose', { detalle: desglose }) : ''));
}

function cambiarPalabra(error, nuevaPalabra, textoBase) {
    if (!error) return;
    const actual = docGetText();
    // aplica el reemplazo sobre el texto real del editor (puede haber cambiado)
    const antes = actual.slice(0, error.offset);
    const despues = actual.slice(error.offset + error.length);
    docSetText(antes + nuevaPalabra + despues);
    void textoBase;
}

let tokenCorreccion = 0;
async function ejecutarCorreccion(modo) {
    const texto = docGetText();
    quitarEstadoVacio("correccion");   // v2.7.0: hay resultados
    /* v2.9.10: `limpias` vive en resaltarErrores(); aquí no existe. La llamada
       estaba colocada al principio y provocaba un ReferenceError que mataba
       el botón en silencio: por eso «Corregir» no hacía nada. El contador por
       categorías se actualiza donde corresponde, con los errores recibidos. */
    const contador = document.getElementById('corr-contador');
    const caja = document.getElementById('corr-texto-caja');
    const suger = document.getElementById('corr-sugerencia');
    if (!texto.trim()) {
        if (contador) {
            contador.style.display = 'block';
            contador.innerHTML = semBadge('alerta', _t('correccion_sin_texto'));
        }
        return;
    }
    const miToken = ++tokenCorreccion;
    const botones = ['btn-corregir-ortografia', 'btn-corregir-puntuacion'].map(id => document.getElementById(id));
    botones.forEach(b => { if (b) b.disabled = true; });
    // v2.9.12: el nombre del modo se traduce; el locale del contador sigue
    // al idioma de la interfaz (antes estaba fijado en es-ES).
    const nombreModo = _t(modo === 'puntuacion' ? 'correccion_puntuacion' : 'correccion_ortografia');
    const localeNum = { es: 'es-ES', ca: 'ca-ES', en: 'en-GB' }[window.i18n?.idioma()] || 'es-ES';
    // Estado visible desde el primer instante (v2.5.7): Las dos herramientas
    // muestran el MISMO mensaje, con el tamaño real del texto y el tiempo
    // transcurrido (nada de porcentajes inventados).
    const t0 = performance.now();
    const refrescarEstado = () => {
        const seg = ((performance.now() - t0) / 1000).toFixed(1);
        if (contador) {
            contador.style.display = 'block';
            contador.innerHTML = semBadge('alerta', _t('sem_en_curso')) + ' '
                + escapeHtml(`${_t('correccion_corrigiendo')} ${nombreModo}… `
                + `${texto.length.toLocaleString(localeNum)} ${_t('rec_caracteres')} · ${seg} s`);
        }
    };
    refrescarEstado();
    const reloj = setInterval(() => {
        if (miToken !== tokenCorreccion) { clearInterval(reloj); return; }
        refrescarEstado();
    }, 250);
    const r = await apiFetch('/correccion', { method: 'POST', body: JSON.stringify({ texto, modo }) });
    // Los botones se rehabilitan SIEMPRE que esta ejecución siga siendo la
    // vigente (antes quedaban deshabilitados si la petición fallaba y los
    // botones «no hacían nada» en los intentos siguientes).
    clearInterval(reloj);
    if (miToken === tokenCorreccion) botones.forEach(b => { if (b) b.disabled = false; });
    if (miToken !== tokenCorreccion) return;   // una corrección más reciente sustituyó a esta
    if (!r || !r.data) {
        if (contador) {
            contador.style.display = 'block';
            contador.innerHTML = semBadge('error') + ' ' + escapeHtml(
                mensajeErrorServidor(r,
                _t('correccion_error_texto', { modo: nombreModo })));
        }
        return;
    }
    const d = r.data;
    const segEmpleados = ((performance.now() - t0) / 1000).toFixed(1);
    if (contador) {
        contador.style.display = 'block';
        contador.innerHTML = semBadge(semNivel('nivelConteo', d.conteo.errores, d.conteo.sugerencias)) + ' '
            + escapeHtml(`${_t(modo === 'puntuacion' ? 'correccion_puntuacion' : 'correccion_ortografia')}: `
            + `${d.conteo.errores} error(es) · ${d.conteo.sugerencias} ${_t('correccion_sugerencias_lbl')} · ${segEmpleados} s`);
    }
    if (caja) caja.style.display = 'block';
    if (suger) suger.style.display = 'none';
    correccionContador(d);
    // v4.1.0: avisos visibles (léxico ausente etc.), nunca degradación silenciosa
    let cajaAviso = document.getElementById('corr-aviso');
    if (!cajaAviso && contador) {
        cajaAviso = document.createElement('div');
        cajaAviso.id = 'corr-aviso';
        cajaAviso.className = 'trad-aviso';
        contador.after(cajaAviso);
    }
    if (cajaAviso) {
        const avisos = (d.avisos || []).map(a => a.mensaje || a).filter(Boolean);
        if (!avisos.length && d.aviso_lexico) avisos.push(d.aviso_lexico);
        cajaAviso.style.display = avisos.length ? 'block' : 'none';
        cajaAviso.innerHTML = avisos.map(a => semBadge('alerta') + ' ' + escapeHtml(a)).join('<br>');
    }
    resaltarErrores(texto, d.errores || [], 'corr-texto-resaltado');
    /* v3.8.0: se recuerda el resultado para repintarlo al cambiar de
       idioma sin volver a pedirlo (mismo patrón que los análisis). */
    _ldsUltimaCorreccion = { texto: texto, modo: modo, datos: d };
    // botón de aplicar todo
    const aplicar = document.getElementById('corr-aplicar-todo');
    if (aplicar) aplicar.remove();
    const btn = document.createElement('button');
    btn.id = 'corr-aplicar-todo';
    btn.className = 'btn-accion';
    btn.textContent = '✅ ' + _t('correccion_aplicar_todo');
    btn.addEventListener('click', () => {
        // «Aplicar todo» modifica el documento (y su copia local) de golpe: se
        // confirma con el recuento real y queda una memoria para deshacer en
        // esta sesión, para no perder el texto original del usuario.
        const errores = d.errores || [];
        const conSugerencia = errores.filter(e => e.sugerencias && e.sugerencias.length).length;
        const seguro = confirm(
            _t('correccion_confirm', {
                errores: d.conteo?.errores ?? errores.length,
                sugerencias: conSugerencia
            }));
        if (!seguro) return;
        const textoAntes = docGetText();
        window.__correccionPrevia = textoAntes;
        docSetText(d.texto_corregido);
        ejecutarCorreccion(modo);       // re-scan con el texto nuevo
        const previo = document.getElementById('corr-deshacer');
        if (previo) previo.remove();
        const undo = document.createElement('button');
        undo.id = 'corr-deshacer';
        undo.className = 'accion-secundaria';
        undo.textContent = '↩️ ' + _t('correccion_deshacer');
        undo.addEventListener('click', () => {
            const original = window.__correccionPrevia;
            if (!original) return;
            docSetText(original);
            window.__correccionPrevia = null;
            undo.remove();
            ejecutarCorreccion(modo);
        });
        caja?.appendChild(undo);
    });
    caja?.appendChild(btn);
}

on('btn-corregir-ortografia', 'click', () => ejecutarCorreccion('ortografia'));
on('btn-corregir-puntuacion', 'click', () => ejecutarCorreccion('puntuacion'));

/* ------------------------------------------------------------------ */
/* 9. Traducciones (MyMemory real + instrucciones de estilo)           */
/* ------------------------------------------------------------------ */
function cargarOrigenTraduccion() {
    const selector = document.getElementById('trad-origen-texto');
    const destino = document.getElementById('trad-texto-origen');
    if (!selector || !destino) return;
    if (selector.value === 'documento') {
        destino.value = docGetText();
    } else if (selector.value === 'seleccion') {
        // La selección se recuerda al cambiar de pestaña (estadoApp.ultimaSelEditor,
        // mantenida en selectionchange). Si no hay nada seleccionado se avisa:
        // NUNCA se sustituye en silencio por el documento completo.
        const memoria = estadoApp.ultimaSelEditor;
        const texto = memoria && memoria.texto ? memoria.texto.trim() : '';
        if (texto) {
            destino.value = memoria.texto;
        } else {
            destino.value = '';
            destino.placeholder = _t('trad_sin_seleccion');
        }
    } else {
        //valor inesperado (p. ej. antiguo placeholder vacío): cargar el documento
        //completo en vez de no hacer nada en silencio.
        destino.value = docGetText();
    }
}
on('btn-cargar-origen', 'click', cargarOrigenTraduccion);

/* ══════════════════════════════════════════════════════════════════════
   TRADUCCIÓN · v3.15.0 (motor contextual, idiomática, exportación real)
   ══════════════════════════════════════════════════════════════════════
   Arquitectura en el servidor (backend/traductor.py): capas de idioma,
   detección, análisis de contexto, traducción por LLM contextual (idiamática,
   registro, lenguas clásicas) con reserva gratuita honesta, detección de
   expresiones idiomáticas con explicación y comprobaciones de integridad.

   En el frontal:
     · los 14 idiomas se listan agrupados (modernos / clásicos), con marca RTL;
     · el trabajo es asíncrono: la petición responde «en_proceso» y se sondea
       mientras el servidor diga que sigue activo (mismo mecanismo probado en
       v3.14.1 para la IA), con espera creciente y horizonte amplio;
     · la coordinación por documento: cada resultado se pinta SOLO si sigue
       correspondiendo al texto y a la sesión que lo pidieron (una respuesta
       tardía de otro texto no sobrescribe nada);
     · las expresiones idiomáticas se muestran con sus 11 datos;
     · la exportación es real: el backend genera DOCX/PDF/HTML/ODT/TXT
       (/api/exportar), igual que los demás paneles. */

const TRAD_MODERNOS = [
    ['es', 'Español'], ['ca', 'Català'], ['gl', 'Galego'], ['eu', 'Euskara'],
    ['fr', 'Français'], ['en', 'English'], ['de', 'Deutsch'],
    ['pt', 'Português'], ['it', 'Italiano'], ['ar', 'العربية'], ['zh', '中文']
];
const TRAD_CLASICOS = [
    ['la', 'Latín'], ['el', 'Griego clásico'], ['grc', 'Griego homérico']
];
const TRAD_RTL = ['ar'];   // escrituras de derecha a izquierda

/* Estado de coordinación: qué texto se está traduciendo en esta pantalla.
   { huella, gen, t0, pendiente, usuario } */
let tradSeguimiento = null;
let tradGeneracion = 0;

function tradHuella(texto) {
    let h = 0x811c9dc5;
    for (let i = 0; i < texto.length; i++) {
        h ^= texto.charCodeAt(i) & 0xff;
        h = (h * 0x01000193) >>> 0;
    }
    return ('0000000' + h.toString(16)).slice(-8);
}

function tradVigente(gen, usuario) {
    return tradSeguimiento !== null
        && tradSeguimiento.gen === gen
        && sigueSiendoMismaIdentidad(usuario);
}

/* ── listas de idiomas ─────────────────────────────────────────────────── */
function tradRellenarSelect(sel, incluirAuto, presel) {
    if (!sel) return;
    const grupos = [['modernos', TRAD_MODERNOS, 'trad_grupo_modernos'],
                    ['clasicas', TRAD_CLASICOS, 'trad_grupo_clasicas']];
    const partes = [];
    if (incluirAuto) {
        partes.push(`<option value="auto" data-i18n="trad_auto_lbl">Detección automática</option>`);
    }
    grupos.forEach(([clave, lista, etiqueta]) => {
        const ops = lista.map(([cod, nombre]) => {
            const loc = nombreIdiomaTraducido(cod);
            const rt = TRAD_RTL.indexOf(cod) >= 0 ? ' data-rtl="1"' : '';
            return `<option value="${cod}"${rt}>${escapeHtml(loc)}</option>`;
        }).join('');
        partes.push(`<optgroup label="${escapeHtml(_t(etiqueta))}" data-etiqueta="${etiqueta}">${ops}</optgroup>`);
    });
    sel.innerHTML = partes.join('');
    if (presel) sel.value = presel;
}

/* Nombre del idioma en el idioma de la interfaz (reserva: endónimo). */
function nombreIdiomaTraducido(codigo) {
    const clave = 'lang_' + codigo;
    const traducido = window.i18n ? window.i18n.t(clave) : null;
    if (traducido && traducido !== clave) return traducido;
    const todos = TRAD_MODERNOS.concat(TRAD_CLASICOS);
    const encontrado = todos.find(x => x[0] === codigo);
    return encontrado ? encontrado[1] : codigo;
}

/* Marca RTL en la caja de resultado según el idioma destino. */
function tradAplicarDireccion(destino) {
    const caja = $('#resultado-traduccion');
    if (!caja) return;
    const rtl = TRAD_RTL.indexOf(destino) >= 0;
    caja.setAttribute('dir', rtl ? 'rtl' : 'ltr');
    caja.classList.toggle('trad-rtl', rtl);
}

/* ── mensajes de estado del trabajo ────────────────────────────────────── */
function tradMensajeEstado(estado, r) {
    if (estado === 'pendiente' || estado === 'en_proceso') {
        const min = r && r.edad_s ? Math.max(1, Math.round(r.edad_s / 60)) : 1;
        const det = (r && r.idioma_detectado && r.idioma_origen)
            ? `<p class="trad-nota">${_t('trad_detectado_de', { idioma: escapeHtml(nombreIdiomaTraducido(r.idioma_origen)) })}</p>` : '';
        const pr = r && r.progreso;
        if (pr && pr.total > 1) {
            const pct = Math.max(0, Math.min(100, pr.porcentaje || 0));
            let html = `<p class="trad-estado trad-estado--curso"><span class="trad-spin" aria-hidden="true"></span>`
                + _t('trad_progreso_trozos', { hechos: pr.hechos, total: pr.total, pct, n: min }) + '</p>'
                + `<div class="trad-barra" role="progressbar" aria-valuenow="${pct}" aria-valuemin="0" aria-valuemax="100"><span style="width:${pct}%"></span></div>`;
            if (pr.parcial) {
                html += `<p class="trad-texto-final trad-parcial">${escapeHtml(pr.parcial)}</p>`;
            }
            return det + html;
        }
        return det + `<p class="trad-estado trad-estado--curso"><span class="trad-spin" aria-hidden="true"></span>`
            + _t('ia_llegando_con_min', { n: min }) + '</p>';
    }
    return '';
}

/* ── petición + sondeo ─────────────────────────────────────────────────── */
/* Texto traducido de una respuesta: el backend v3.15.1 devuelve
   «traduccion»; se acepta también «texto_traducido» por compatibilidad. */
function tradTexto(r) {
    return (r && (r.traduccion || r.texto_traducido)) || '';
}

async function tradConsultar(destino) {
    const texto = ($('#trad-texto-origen')?.value || '').trim();
    const origen = $('#idioma-origen')?.value || 'auto';
    const instrucciones = $('#trad-instrucciones')?.value?.trim() || '';
    const glel = $('#glosario-usar');
    const glos = (glel && glel.checked) ? glosarioTextoParaTraduccion() : '';
    const instruccionesCompletas = glos ? (instrucciones ? instrucciones + ' ' + glos : glos) : instrucciones;
    if (!texto) {
        const resultado = $('#resultado-traduccion');
        resultado.innerHTML = '<p style="color:var(--terracota);">' + _t('trad_sin_texto') + '</p>';
        return;
    }
    quitarEstadoVacio('traducciones');

    /* Coordinación: si el texto cambia, el trabajo anterior deja de pintar. */
    const huella = tradHuella(texto);
    if (!tradSeguimiento || tradSeguimiento.huella !== huella) {
        tradGeneracion++;
        tradSeguimiento = { huella, gen: tradGeneracion, t0: Date.now(),
            pendiente: false, usuario: identidadActiva };
    }
    if (tradSeguimiento.pendiente) return;      // ya hay un sondeo en marcha
    tradSeguimiento.pendiente = true;

    const gen = tradSeguimiento.gen;
    const usuario = identidadActiva;
    const cuerpo = { texto, origen, destino,
        instrucciones: instruccionesCompletas };
    const btn = $('#btn-traduccion');
    if (btn) { btn.disabled = true; btn.textContent = _t('est_traduciendo'); }

    for (let intento = 0; intento < 200; intento++) {
        if (!tradVigente(gen, usuario)) return;   // otro texto o otra sesión
        let r = null;
        try {
            r = await apiFetch('/traducir', {
                method: 'POST', body: JSON.stringify(cuerpo)
            });
        } catch (e) { r = null; }
        if (!tradVigente(gen, usuario)) return;
        const estado = iaEstadoDe(r);
        if (estado === 'completado') {
            if (tradSeguimiento) tradSeguimiento.pendiente = false;
            if (btn) { btn.disabled = false; btn.textContent = _t('trad_traducir_btn'); }
            if (r && r.estado === 'aviso') { tradPintarAviso(r, destino); return; }
            tradPintarResultado(r, texto, gen, usuario);
            return;
        }
        if (estado === 'fallo') {
            if (tradSeguimiento) tradSeguimiento.pendiente = false;
            if (btn) { btn.disabled = false; btn.textContent = _t('trad_traducir_btn'); }
            tradPintarFallo(r);
            return;
        }
        if (estado === 'error' && r) {
            if (tradSeguimiento) tradSeguimiento.pendiente = false;
            if (btn) { btn.disabled = false; btn.textContent = _t('trad_traducir_btn'); }
            tradPintarFallo({ motivo: r.error || r.mensaje || 'error' });
            return;
        }
        /* sigue trabajando: se muestra el progreso y se espera */
        const caja = $('#resultado-traduccion');
        if (caja) caja.innerHTML = tradMensajeEstado('en_proceso', r);
        await new Promise(ok => setTimeout(ok, Math.min(1500 + intento * 1500, 15000)));
    }
    if (tradSeguimiento) tradSeguimiento.pendiente = false;
    if (btn) { btn.disabled = false; btn.textContent = _t('trad_traducir_btn'); }
    const caja = $('#resultado-traduccion');
    if (caja) caja.innerHTML = '<p>' + _t('trad_sigue_curso_msg') + '</p>';
}

/* ── pintado del resultado ─────────────────────────────────────────────── */
function tradPintarAviso(r, destino) {
    tradAplicarDireccion(destino);
    const resultado = $('#resultado-traduccion');
    resultado.innerHTML = `<p class="trad-aviso">${escapeHtml(r.mensaje || r.motivo || '')}</p>`;
    tradOcultarAcciones();
    tradOcultarExpresiones();
    tradOcultarCalidad();
}

function tradPintarFallo(r) {
    const resultado = $('#resultado-traduccion');
    resultado.innerHTML = `<p class="trad-fallo">${_t('ia_fallo_mensaje',
        { motivo: escapeHtml(String((r && (r.motivo || r.mensaje)) || 'error')) })}</p>`;
    tradOcultarAcciones();
    tradOcultarExpresiones();
    tradOcultarCalidad();
}

function tradOcultarAcciones() {
    const a = $('#trad-acciones-resultado');
    if (a) a.hidden = true;
}
function tradOcultarExpresiones() {
    const z = $('#trad-zona-expresiones');
    if (z) z.hidden = true;
}
function tradOcultarCalidad() {
    const z = $('#trad-zona-calidad');
    if (z) z.hidden = true;
    const m = $('#trad-morfologia');
    if (m) m.hidden = true;
}

/* Análisis morfológico de lenguas clásicas (motor recuperado): muestra las
   palabras analizadas con su lema y su categoría, para que el usuario vea la
   evidencia que usó el motor contextual. */
function tradPintarMorfologia(r) {
    const zona = $('#trad-morfologia');
    if (!zona) return;
    const a = r && r.analisis_morfologico;
    if (!a || !a.palabras || !a.palabras.length) {
        zona.hidden = true;
        return;
    }
    zona.hidden = false;
    const filas = a.palabras.filter(p => p.analisis && p.analisis.length)
        .slice(0, 24)
        .map(p => {
            const analisis = p.analisis[0];
            const detalle = analisis.detalle
                ? `<span class="trad-mor-det">${escapeHtml(analisis.detalle)}</span>`
                : '';
            const sentido = analisis.sentido
                ? `<span class="trad-mor-sen">${escapeHtml(analisis.sentido)}</span>`
                : '';
            return `<span class="trad-mor-pal">${escapeHtml(p.texto)}</span>`
                + `<span class="trad-mor-lem">${escapeHtml(analisis.lema)}</span>`
                + `<span class="trad-mor-cat">${escapeHtml(analisis.categoria)}</span>`
                + detalle + sentido;
        }).join('');
    const aviso = a.motor ? '' :
        `<p class="trad-nota">${_t('trad_mor_no_disponible')}</p>`;
    zona.innerHTML = `<h4 class="trad-zona-tit">${_t('trad_mor_titulo')}</h4>`
        + `<p class="trad-zona-desc">${escapeHtml(a.resumen || '')}</p>`
        + `<div class="trad-mor-lista">${filas || ''}</div>${aviso}`;
}

function tradPintarResultado(r, texto, gen, usuario) {
    if (!tradVigente(gen, usuario)) return;      // respuesta tardía sin dueño
    const destino = r.idioma_destino
        || ($('#idioma-destino')?.value || 'en');
    tradAplicarDireccion(destino);
    const origenMostrado = (r.idioma_origen && r.idioma_origen !== 'auto')
        ? r.idioma_origen : ($('#idioma-origen')?.value || 'auto');
    const motorUsado = r.motor || '';
    const camino = r.camino && r.camino !== 'directo' && r.camino !== 'identidad'
        ? ' · ' + _t('trad_camino_' + r.camino.replace('-', '_')) : '';
    const motorEtiqueta = { llm: 'trad_motor_llm_opc', apertium: 'trad_motor_apertium_opc', argos: 'trad_motor_argos_opc',
        gratuito: 'trad_motor_gratuito_opc', ninguno: 'trad_motor_ninguno' }[motorUsado];
    const cabecera = `<p class="trad-cabecera"><strong>`
        + `${nombreIdiomaTraducido(origenMostrado)}${r.idioma_detectado ? ' ' + _t('trad_detectado') : ''}`
        + ` → ${nombreIdiomaTraducido(destino)}</strong>`
        + `<span class="trad-motor">${escapeHtml(_t(motorEtiqueta || 'trad_motor_auto'))}`
        + `${r.modelo_usado ? ' · ' + escapeHtml(r.modelo_usado) : ''}`
        + `${r.proveedor ? ' · ' + escapeHtml(r.proveedor) : ''}`
        + `${camino}</span></p>`;
    const resultado = $('#resultado-traduccion');
    resultado.innerHTML = cabecera
        + `<p class="trad-texto-final">${escapeHtml(tradTexto(r))}</p>`;
    if (r.nota_truncamiento) {
        resultado.innerHTML += `<p class="trad-aviso">⚠️ ${escapeHtml(r.nota_truncamiento)}</p>`;
    }
    if (r.nota_instrucciones) {
        resultado.innerHTML += `<p class="trad-nota">ℹ️ ${escapeHtml(r.nota_instrucciones)}</p>`;
    }
    guardarUltimaTraduccion(tradTexto(r), LS_CLAVES.traduccion);
    tradUltimoResultado = r;                    // lo usan exportar/copiar
    const acc = $('#trad-acciones-resultado');
    if (acc) acc.hidden = false;
    tradPintarExpresiones(r);
    tradPintarCalidad(r);
    tradPintarMorfologia(r);
}

/* ── expresiones idiomáticas: una tarjeta por expresión, 11 datos ──────── */
function tradPintarExpresiones(r) {
    const zona = $('#trad-zona-expresiones');
    const lista = $('#trad-exp-lista');
    const resumen = $('#trad-exp-resumen');
    const expresiones = (r && r.expresiones) || [];
    if (!zona || !lista) return;
    if (!expresiones.length) {
        zona.hidden = true;
        lista.innerHTML = '';
        return;
    }
    zona.hidden = false;
    resumen.textContent = _t('trad_exp_resumen', { n: expresiones.length });
    lista.innerHTML = expresiones.map((e, i) => {
        const dudosa = e.confianza === 'probable';
        const campos = [
            ['trad_exp_significado_real', e.significado_real],
            ['trad_exp_porque_no_literal', e.porque_no_literal],
            ['trad_exp_significado_equivalente', e.significado_equivalente],
            ['trad_exp_justificacion', e.justificacion]
        ].filter(([, v]) => v);
        const alternativas = (e.alternativas || []).filter(Boolean);
        const partes = [];
        partes.push(`<div class="trad-exp-cab">`
            + `<span class="trad-exp-num">${i + 1}</span>`
            + `<span class="trad-exp-orig">${escapeHtml(e.expresion_original || '')}</span>`
            + `<span class="trad-exp-reg">${escapeHtml(e.registro || '—')}</span>`
            + (dudosa ? `<span class="trad-exp-dudosa" title="${escapeHtml(_t('trad_exp_dudosa_ayuda'))}">?</span>` : '')
            + `</div>`);
        partes.push(`<dl class="trad-exp-dl">`
            + dtdd('trad_exp_significado_literal', e.significado_literal)
            + dtdd('trad_exp_traduccion_elegida', e.traduccion_elegida)
            + dtdd('trad_exp_idiomas',
                   `${nombreIdiomaTraducido(codigoIdioma(e.idioma_origen) || '')} → `
                   + `${nombreIdiomaTraducido(codigoIdioma(e.idioma_destino) || '')}`)
            + campos.map(([clave, valor]) => dtdd(clave, valor)).join('')
            + `</dl>`);
        if (alternativas.length) {
            partes.push(`<p class="trad-exp-alt"><b>${_t('trad_exp_alternativas')}</b> `
                + alternativas.map(escapeHtml).join(' · ') + '</p>');
        }
        return `<article class="trad-tarjeta trad-exp-tarjeta${dudosa ? ' trad-exp-tarjeta--dudosa' : ''}">`
            + partes.join('') + '</article>';
    }).join('');

    function dtdd(clave, valor) {
        if (!valor) return '';
        return `<dt>${_t(clave)}</dt><dd>${escapeHtml(valor)}</dd>`;
    }
}

/* El backend manda el NOMBRE del idioma; se recupera el código para el nombre
   localizado. Se acepta también que ya llegue el código (2 letras). */
function codigoIdioma(valor) {
    if (!valor) return null;
    const todos = TRAD_MODERNOS.concat(TRAD_CLASICOS);
    if (todos.some(x => x[0] === valor)) return valor;      // ya es un código
    const encontrado = todos.find(x => x[1].toLowerCase() === valor.toLowerCase()
        || valor.toLowerCase().indexOf(x[1].toLowerCase()) === 0);
    return encontrado ? encontrado[0] : null;
}

/* ── calidad y advertencias ────────────────────────────────────────────── */
function tradPintarCalidad(r) {
    const zona = $('#trad-zona-calidad');
    const cuerpo = $('#trad-calidad-cuerpo');
    if (!zona || !cuerpo) return;
    const avisos = (r && r.avisos) || [];
    const notas = (r && r.notas) || [];
    if (!avisos.length && !notas.length) {
        zona.hidden = true;
        cuerpo.innerHTML = '';
        return;
    }
    zona.hidden = false;
    cuerpo.innerHTML = avisos.map(a => `<p class="trad-aviso">${semBadge('alerta')} ${escapeHtml(a)}</p>`).join('')
        + notas.map(n => `<p class="trad-nota">ℹ️ ${escapeHtml(n)}</p>`).join('');
}

/* ── exportación real ──────────────────────────────────────────────────── */
let tradUltimoResultado = null;

async function tradExportar(formato) {
    const r = tradUltimoResultado;
    if (!r || !tradTexto(r)) return;
    const nombre = 'traduccion-' + (r.idioma_destino || 'destino');
    if (formato === 'txt') {
        descargarArchivo(nombre + '.txt', tradTexto(r));
        return;
    }
    /* El resto de formatos los genera el backend (documento real). */
    const destino = r.idioma_destino || 'en';
    const html = '<article dir="' + (TRAD_RTL.indexOf(destino) >= 0 ? 'rtl' : 'ltr') + '">'
        + '<h1>' + escapeHtml(nombreIdiomaTraducido(r.idioma_origen) || '')
        + ' → ' + escapeHtml(nombreIdiomaTraducido(destino)) + '</h1>'
        + tradTexto(r).split(/\n{2,}/).filter(Boolean)
            .map(p => '<p>' + escapeHtml(p) + '</p>').join('')
        + '</article>';
    try {
        await descargarBlobDelBackend(tradTexto(r), nombre, formato, html);
    } catch (err) {
        console.warn('LibraryDS · exportar traducción', err);
    }
}

/* ── botones ───────────────────────────────────────────────────────────── */
on('btn-traduccion', 'click', () => {
    const destino = $('#idioma-destino')?.value || 'en';
    tradConsultar(destino);
});
on('btn-trad-borrar', 'click', () => {
    const origen = $('#trad-texto-origen');
    const instrucciones = $('#trad-instrucciones');
    const resultado = $('#resultado-traduccion');
    const tieneAlgo = (origen && origen.value.trim())
        || (instrucciones && instrucciones.value.trim())
        || (resultado && resultado.textContent.trim()
            && !resultado.querySelector('.trad-placeholder'));
    if (!tieneAlgo) return;
    const seguro = confirm(
        _t('trad_borrar_titulo') + '\n\n' + _t('trad_borrar_texto'));
    if (!seguro) return;
    if (origen) { origen.value = ''; origen.placeholder = _t('trad_origen_ph'); }
    if (instrucciones) instrucciones.value = '';
    if (resultado) {
        resultado.setAttribute('dir', 'ltr');
        resultado.innerHTML =
            `<p class="trad-placeholder" data-i18n="trad_destino_vacio">${_t('trad_destino_vacio')}</p>`;
    }
    try { localStorage.removeItem(LS_CLAVES.traduccion); } catch (_) {}
    tradSeguimiento = null;
    tradGeneracion++;
    tradUltimoResultado = null;
    tradOcultarAcciones();
    tradOcultarExpresiones();
    tradOcultarCalidad();
});
on('btn-trad-copiar', 'click', async () => {
    const t = tradTexto(tradUltimoResultado)
        || localStorage.getItem(LS_CLAVES.traduccion) || '';
    if (!t) return;
    try { await navigator.clipboard.writeText(t); } catch (_) {}
});
on('btn-trad-exportar-txt', 'click', () => tradExportar('txt'));
on('btn-trad-exportar-docx', 'click', () => tradExportar('docx'));
on('btn-trad-exportar-pdf', 'click', () => tradExportar('pdf'));
on('btn-trad-exportar-html', 'click', () => tradExportar('html'));
on('btn-trad-exportar-odt', 'click', () => tradExportar('odt'));
on('btn-trad-reemplazar', 'click', () => {
    const t = tradTexto(tradUltimoResultado);
    if (!t) return;
    docSetText(t);
    const resultado = $('#resultado-traduccion');
    if (resultado) resultado.innerHTML = '<p>' + _t('trad_reemplazado_aviso') + '</p>';
    tradOcultarAcciones();
});

/* Contador de caracteres del original (ayuda, no molesta). */
on('trad-texto-origen', 'input', () => {
    const c = $('#trad-contador-origen');
    const v = $('#trad-texto-origen')?.value || '';
    if (c) c.textContent = v.trim() ? _t('ctx_palabras', { n: v.trim().split(/\s+/).length }) : '';
});

/* Al arrancar: rellenar las listas y consultar qué motor hay. */
function tradPintarListas() {
    tradRellenarSelect($('#idioma-origen'), true,
                       $('#idioma-origen')?.value || 'auto');
    tradRellenarSelect($('#idioma-destino'), false,
                       $('#idioma-destino')?.value || 'en');
}

document.addEventListener('DOMContentLoaded', () => {
    tradPintarListas();
    tradAplicarDireccion($('#idioma-destino')?.value || 'en');
    tradConsultarMotores();
});

/* Información del motor disponible para la combinación elegida. */
async function tradConsultarMotores() {
    const origen = $('#idioma-origen')?.value || 'auto';
    const destino = $('#idioma-destino')?.value || 'en';
    try {
        const r = await apiFetch('/traducir/motores', {
            method: 'POST', body: JSON.stringify({ origen, destino })
        });
        const nota = $('#trad-nota-motor');
        if (nota && r && r.data) {
            nota.textContent = r.data.etiqueta || '';
            nota.dataset.motor = r.data.motor || '';
        }
    } catch (_) { /* la interfaz funciona igual: se decide al traducir */ }
}

on('idioma-origen', 'change', tradConsultarMotores);
on('idioma-destino', 'change', () => {
    tradAplicarDireccion($('#idioma-destino')?.value || 'en');
    tradConsultarMotores();
});

function guardarUltimaTraduccion(texto, clave) {
    try {
        localStorage.setItem(clave || LS_CLAVES.traduccion, texto || '');
    } catch (_) { /* sin localStorage: la copia local no es imprescindible */ }
}

/* Reanudión de la última traducción al cambiar el idioma de la interfaz
   (v2.9.10, mantenido en v3.15.0): lo guardado se vuelve a mostrar. */
window.__tradRestaurar = function () {
    const guardado = localStorage.getItem(LS_CLAVES.traduccion) || '';
    const resultado = $('#resultado-traduccion');
    if (guardado.trim() && resultado && resultado.querySelector('.trad-placeholder')) {
        resultado.innerHTML = `<p class="trad-texto-final">${escapeHtml(guardado)}</p>`;
    }
};

/* El idioma de la interfaz cambia sin recargar (i18n.js pone <html lang>):
   las etiquetas dinámicas del resultado se repintan en el idioma nuevo sin
   tocar el texto traducido (que es contenido, no interfaz). */
try {
    const _obsLang = new MutationObserver(() => {
        tradPintarListas();          // las etiquetas de grupo van en el idioma activo
        if (tradUltimoResultado && tradTexto(tradUltimoResultado)) {
            const r = tradUltimoResultado;
            const gen = tradSeguimiento ? tradSeguimiento.gen : ++tradGeneracion;
            const usuario = tradSeguimiento ? tradSeguimiento.usuario : identidadActiva;
            if (tradVigente(gen, usuario)) {
                tradPintarResultado(r, tradTexto(r), gen, usuario);
            }
        }
    });
    _obsLang.observe(document.documentElement,
                     { attributes: true, attributeFilter: ['lang'] });
} catch (_) { /* sin MutationObserver: el repintado ocurre al traducir */ }

// Acciones persistentes del panel (HTML también las declara fuera del resultado)
on('btn-trad-copiar', 'click', async () => {
    const t = localStorage.getItem(LS_CLAVES.traduccion) || '';
    if (!t) return;
    try { await navigator.clipboard.writeText(t); } catch (_) {}
});
on('btn-trad-exportar', 'click', () => {
    const t = localStorage.getItem(LS_CLAVES.traduccion) || '';
    if (t) descargarArchivo('traduccion.txt', t);
});
on('btn-trad-reemplazar', 'click', () => {
    const t = localStorage.getItem(LS_CLAVES.traduccion) || '';
    if (!t) return;
    docSetText(t);
});

/* ------------------------------------------------------------------ */
/* 10. Análisis de autoría IA (motor local real + Groq opcional)       */
/* ------------------------------------------------------------------ */
async function prepararAnalisisIA() {
    const texto = docGetText();
    if (!texto.trim()) {
        abrirModal(_t('dlg_preparar_analisis'),
            '<p>' + _t('aviso_preparar_sin_texto') + '</p>');
        return;
    }
    // Mientras se recalcula, los resultados previos dejan de ser válidos.
    quitarEstadoVacio("ia");   // v2.7.0
    analisisIAEnCurso = true;
    analisisListo = false;
    estadoApp.ultimoAnalisisIA = null;
    actualizarBotonesAnalisis();
    const identidadPeticion = identidadActiva;
    const r = await apiFetch('/analyze-ia', {
        method: 'POST',
        body: JSON.stringify({ texto, usar_groq: estadoApp.config.proveedoresIA.groq.activo })
    });
    if (!r || !r.data) {
        // Análisis fallido: los resultados anteriores ya no son válidos.
        estadoApp.ultimoAnalisisIA = null;
        try { localStorage.removeItem(ldsPrefijo() + 'ia'); } catch (_) {}
        const caja = document.getElementById('ia-resultado');
        if (caja) caja.style.display = 'none';
        analisisListo = false;
        actualizarBotonesAnalisis();
        abrirModal(_t('dlg_analisis_ia'), '<p>'
            + escapeHtml(mensajeErrorServidor(r,
                'No se pudo completar el análisis. Vuelve a pulsar «Preparar análisis» '
                + 'en la pestaña Documento; si el problema persiste, recarga la página.'))
            + '</p>');
        return;
    }
    analisisIAEnCurso = false;
    if (!sigueSiendoMismaIdentidad(identidadPeticion)) return;   // sesión cambiada
    // Se guarda el último análisis para poder exportarlo como el resto de
    // paneles (y para no reanalizar al recargar la página).
    estadoApp.ultimoAnalisisIA = r.data;
    try { localStorage.setItem(ldsPrefijo() + 'ia', JSON.stringify(r.data)); } catch (_) {}
    renderAnalisisIA(r.data);
    analisisListo = true;
    _ldsUltimoAnalisis.ia = true;          // v2.8.2: se puede retraducir
    actualizarBotonesAnalisis();
}

/* Pinta el resultado del análisis de autoría: tres categorías diferenciadas,
   porcentajes, motivo, indicadores explicados, evidencias y limitaciones.
   No presenta la estimación como veredicto. */
function renderAnalisisIA(d) {
    const caja = document.getElementById('ia-resultado');
    if (caja) caja.style.display = 'block';

    const pintarBarra = (idFill, idPct, valor) => {
        const fill = document.getElementById(idFill);
        const pct = document.getElementById(idPct);
        const v = Math.max(0, Math.min(100, Number(valor) || 0));
        if (fill) fill.style.width = v + '%';
        if (pct) pct.textContent = v + '%';
    };
    pintarBarra('ia-fill-humano', 'ia-pct-humano', d.probabilidad_humano);
    pintarBarra('ia-fill-ambiguo', 'ia-pct-ambiguo', d.probabilidad_ambiguo);
    pintarBarra('ia-fill-ia', 'ia-pct-ia', d.probabilidad_ia);

    // resalta la categoría dominante
    document.querySelectorAll('#ia-resultado .ia-cat').forEach(el => el.classList.remove('ia-dominante'));
    const claseDominante = { humano: 'ia-humano', ambiguo: 'ia-ambiguo', ia: 'ia-ia' }[d.categoria];
    if (claseDominante) document.querySelector('#ia-resultado .' + claseDominante)?.classList.add('ia-dominante');

    const etiquetaCat = { humano: _t('ia_cat_humano'), ambiguo: _t('ia_cat_ambiguo'), ia: _t('ia_cat_ia') };
    let html = `<div class="ia-resumen">
        <p class="ia-categoria-linea">${_t('ia_res_principal')}: <strong>${escapeHtml(etiquetaCat[d.categoria] || d.categoria || '—')}</strong>
        · ${_t('ia_res_confianza')}: ${semBadge(semNivel('nivelConfianza', d.confianza), (d.confianza ?? '—') + '%')}</p>
        <p>${escapeHtml(d.motivo || '')}</p>`;

    if (d.indicadores) {
        html += `<div class="ia-indicadores"><p class="ia-sub">${_t('ia_sub_indicadores')}</p><ul>`;
        Object.entries(d.indicadores).forEach(([k, v]) => {
            const exp = (d.explicacion_indicadores || {})[k];
            html += `<li><strong>${escapeHtml(etiquetaIndicadorIA(k))}</strong>: ${escapeHtml(String(v))}`
                + (exp ? `<br><span class="ia-exp">${escapeHtml(exp)}</span>` : '') + '</li>';
        });
        html += '</ul></div>';
    }

    if (d.evidencias && d.evidencias.length) {
        html += `<div class="ia-evidencias"><p class="ia-sub">${_t('ia_sub_evidencias')}</p><ul>`;
        d.evidencias.forEach(e => {
            html += `<li>${escapeHtml(e.texto || '')}`
                + (e.fragmento ? `<br><span class="ia-fragmento">«${escapeHtml(e.fragmento)}»</span>` : '')
                + '</li>';
        });
        html += '</ul></div>';
    }

    if (d.resumen_bloques) {
        const rb = d.resumen_bloques;
        html += `<div class="ia-bloques"><p class="ia-sub">${_t('ia_sub_bloques')}</p>`
            + `<p>${_t('ia_bloques_txt', { n: rb.bloques, m: rb.media_ia, d: rb.dispersion })}`
            + `${rb.heterogeneo ? _t('ia_bloques_heterogeneo') : ''}.</p></div>`;
    }

    if (d.segunda_opinion_groq) {
        html += `<p class="ia-groq"><strong>${_t('ia_groq_titulo')}</strong> `
            + `${d.segunda_opinion_groq.ia}${_t('ia_groq_compat')}${escapeHtml(d.segunda_opinion_groq.comentario || '')}</p>`;
    }

    if (d.limitaciones && d.limitaciones.length) {
        html += `<div class="ia-limitaciones"><p class="ia-sub">${_t('ia_sub_limitaciones')}</p><ul>`
            + d.limitaciones.map(l => `<li>${escapeHtml(l)}</li>`).join('') + '</ul></div>';
    }

    html += `<p class="ia-pie"><small>${_t('ia_pie_motor')} ${escapeHtml(d.proveedor || 'heurística local')}`
        + `${d.modelo_usado ? ' | ' + escapeHtml(d.modelo_usado) : ''}`
        + `. ${_t('ia_pie_nota')}</small></p></div>`;

    // Capa de calidad (v3.17.0): si el backend revisó el informe, se avisa
    // con una nota honesta (las cifras del análisis no cambian).
    if (d.calidad && d.calidad.revisado && d.calidad.cambios > 0) {
        html += `<p class="ia-calidad"><strong>${_t('ia_calidad_titulo')}</strong> `
            + `${_t('ia_calidad_nota', { n: d.calidad.cambios })}</p>`;
    }

    const informe = document.getElementById('ia-informe');
    if (informe) informe.innerHTML = html;
}

/* Testigo de análisis IA en curso (evita que una limpieza asíncrona invalide
   un resultado que acaba de llegar). */
let analisisIAEnCurso = false;

/* ══════════════════════════════════════════════════════════════
   BOTONES DEPENDIENTES DEL ANÁLISIS (v2.5.10)
   Permanecen ocultos hasta que «Preparar análisis» (pestaña Documento)
   termine correctamente. EXCEPCIONES expresas del usuario: las pestañas
   Traducciones y Consultas IA NO se ocultan (funcionan de forma
   independiente). Tampoco se ocultan los controles de documento
   (Seleccionar archivo, Preparar análisis, Borrar) ni los del Ribbon.
   ══════════════════════════════════════════════════════════════ */
const CONTROLES_ANALISIS = [
    'btn-exportar',                    // Documento: exportar
    'btn-corregir-ortografia',         // Corrección
    'btn-corregir-puntuacion',
    'btn-exportar-editorial',          // Editorial
    'ed-distribucion-total',
    'btn-exportar-literario',          // Literario
    'lit-cap-select',
    'btn-exportar-ia',                 // Análisis IA
];

function actualizarBotonesAnalisis() {
    const listo = analisisListo;
    CONTROLES_ANALISIS.forEach(id => {
        const el = document.getElementById(id);
        if (el) el.style.display = listo ? '' : 'none';
    });
    // El botón de IA sigue dependiendo además de tener resultados reales.
    if (typeof visibilidadExportarIA === 'function') visibilidadExportarIA();
}

/* Estado real del análisis: solo «Preparar análisis» completado lo activa. */
let analisisListo = false;

/* El botón «Preparar texto» del panel IA se retiró (v2.5.7): la preparada la
   hace «Preparar análisis» de la pestaña Documento, que llama a
   prepararAnalisisIA(). La función interna se mantiene para ese flujo. */
function visibilidadExportarIA() {
    const boton = document.getElementById('btn-exportar-ia');
    if (!boton) return;
    // Solo con resultados reales del análisis: ningún documento cargado ni
    // petición en curso habilita la exportación.
    const hayResultados = estadoApp.ultimoAnalisisIA !== null
        && estadoApp.ultimoAnalisisIA !== undefined;
    const caja = document.getElementById('ia-resultado');
    const resultadosVisibles = caja && caja.style.display !== 'none';
    boton.style.display = (hayResultados && resultadosVisibles) ? '' : 'none';
}

/* ------------------------------------------------------------------ */
/* 11. Consultas IA — bloque FUENTE estilo DetectStudio                */
/*     (rutas reales: /consultar, /imagen/analizar,                    */
/*      /imagen/generar, /imagen/mejorar)                              */
/* ------------------------------------------------------------------ */
let imagenCargada = null;   // { nombre, dataURL, b64 }
let ultimoResultadoExportable = null;
/* Cambio 5 (v2.5.12): última imagen mostrada como resultado (para ofrecer
   solo formatos de imagen cuando proceda). */
let ultimoResultadoImagen = null;

/* Texto de reserva que muestra el cuadro de resultado cuando no hay nada: si
   alguna vez llega al exportador, no es un resultado y no debe exportarse. */
/* v2.9.5: se resuelve con el idioma activo; se comparaba el texto
   fijo en español y dejaba de reconocer el hueco al cambiar de idioma. */
let TEXTO_VACIO_RESULTADO = 'Aquí aparecerá la respuesta.';
function textoVacioResultado() {
    TEXTO_VACIO_RESULTADO = _t('consultas_vacio');
    return TEXTO_VACIO_RESULTADO;
}

/* v3.20.13 · la ventana de formatos la abre el botón compartido
   (`abrirMenuFormatos`): ya no hay desplegable propio que rellenar. */
/* v3.26.4 · el botón «Exportar datos» de Consultas IA estaba SIN CONECTAR:
   el HTML lo declara (`btn-exportar-consultas`) pero nadie le añadía el
   listener del menú de formatos, así que no hacía nada. Conectado aquí,
   delegando en `exportarDatosConsultas` (texto: mismos formatos que el resto
   de paneles; imagen: los formatos de imagen + los docuales vía backend). */
function conectarExportarConsultas() {
    const boton = document.getElementById('btn-exportar-consultas');
    if (!boton || boton.dataset.conectado === '1') return;
    boton.dataset.conectado = '1';
    boton.addEventListener('click', (e) => {
        e.stopPropagation();
        abrirMenuFormatos(boton, (formato) => exportarDatosConsultas(formato));
    });
}

/* La zona EXPORTAR solo existe cuando hay un resultado real del tipo adecuado
   (referencia DetectStudio: mostrarExportador). */
function actualizarZonaExportarConsultas() {
    const zona = document.getElementById('zona_exportar');
    if (!zona) return;
    const hayResultado = (ultimoResultadoExportable != null && ultimoResultadoExportable !== '')
        || !!ultimoResultadoImagen;
    zona.style.display = hayResultado ? 'flex' : 'none';
    /* v3.26.4 · el botón se conecta aquí: la zona se muestra justo antes de
       que el usuario necesite el menú (y solo una vez, `dataset.conectado`). */
    conectarExportarConsultas();
}

/* Exportación vía backend (mismo camino que Editorial/Literario/Análisis IA). */
/* v3.20.13 · La exportación de Consultas IA usa el MISMO menú de formatos que
   Editorial/Literario/Análisis IA (el desplegable propio no coincidía ni en
   formatos ni en aspecto). El formato llega elegido desde el menú. */
async function exportarDatosConsultas(formato) {
    if (!formato) {
        mostrarEnResultado('<p>Elige primero un formato de exportación.</p>', false);
        return;
    }
    const nombreBase = (estadoApp.documentoActual || 'consulta')
        .replace(/\.[^.]+$/, '') || 'consulta';
    if (ultimoResultadoImagen) {
        /* v3.26.4 · exportación de IMAGEN en todos los formatos del menú:
           · png/jpg: conversión local con canvas (sin pérdida ni viajes extra)
           · resto (pdf, docx, odt, txt, html…): se manda el texto descriptivo
             por el backend, que genera el documento con la imagen incrustada
             cuando el formato lo permite (png). El original siempre disponible
             con su extensión real. */
        const FORMATOS_IMAGEN = ['png', 'jpg', 'jpeg', 'webp'];
        const baseNombre = `${nombreBase}_imagen`;
        try {
            if (FORMATOS_IMAGEN.includes(formato) || formato === 'original') {
                const resp = await fetch(ultimoResultadoImagen);
                if (!resp.ok) throw new Error('no disponible');
                const blob = await resp.blob();
                let mime = blob.type || 'image/png';
                let ext = (mime.split('/')[1] || 'png').replace('jpeg', 'jpg');
                let blobFinal = blob;
                /* conversión local png<->jpg<->webp con canvas */
                if (formato !== 'original' && formato !== ext) {
                    const bmp = await createImageBitmap(blob);
                    const lienzo = document.createElement('canvas');
                    lienzo.width = bmp.width; lienzo.height = bmp.height;
                    lienzo.getContext('2d').drawImage(bmp, 0, 0);
                    const mimeDest = formato === 'jpg' || formato === 'jpeg'
                        ? 'image/jpeg' : `image/${formato}`;
                    const nueva = await new Promise(res =>
                        lienzo.toBlob(res, mimeDest, 0.95));
                    if (nueva) { blobFinal = nueva; mime = mimeDest; ext = formato === 'jpeg' ? 'jpg' : formato; }
                }
                descargarArchivo(`${baseNombre}.${ext}`, blobFinal, mime);
                marcarResultado(_t('consultas_exportado'));
                return;
            }
            if (formato === 'pdf') {
                /* v3.26.4 · la imagen va DIRECTA al PDF: página única con la
                   imagen a tamaño real (canvas → JPEG → PDF mínimo con la
                   imagen incrustada). Hecho en el cliente: el motor mínimo
                   del backend es de texto y no soporta imágenes. */
                const resp = await fetch(ultimoResultadoImagen);
                if (!resp.ok) throw new Error('no disponible');
                const blob = await resp.blob();
                const bmp = await createImageBitmap(blob);
                const lienzo = document.createElement('canvas');
                const margen = 40;
                const esc = Math.min(1, (615 - margen * 2) / bmp.width,
                                        (842 - margen * 2) / bmp.height);
                lienzo.width = Math.round(bmp.width * esc);
                lienzo.height = Math.round(bmp.height * esc);
                lienzo.getContext('2d').drawImage(bmp, 0, 0, lienzo.width, lienzo.height);
                const jpegUrl = lienzo.toDataURL('image/jpeg', 0.95);
                const bytes = await (await fetch(jpegUrl)).arrayBuffer();
                let binario = '';
                const trozos = new Uint8Array(bytes);
                for (let i = 0; i < trozos.length; i++) {
                    binario += String.fromCharCode(trozos[i]);
                }
                const baseImg = btoa(binario);
                /* PDF mínimo con la imagen incrustada (XObject DCTDecode),
                   construido en el cliente — la imagen va a tamaño real en
                   una página A4 proporcional. */
                const wpt = lienzo.width * 72 / 96, hpt = lienzo.height * 72 / 96;
                const mx = (595 - wpt) / 2, my = (842 - hpt) / 2;
                const objetos = [
                    "<< /Type /Catalog /Pages 2 0 R >>",
                    "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
                    "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
                      + "/Resources << /XObject << /Im1 5 0 R >> "
                      + "/ProcSet [/PDF /ImageC] >> /Contents 4 0 R >>",
                    `<< /Length ${0} >> STREAM_PLACEHOLDER`,
                    `<< /Type /XObject /Subtype /Image /Width ${lienzo.width} `
                      + `/Height ${lienzo.height} /ColorSpace /DeviceRGB `
                      + "/BitsPerComponent 8 /Filter /DCTDecode /Length "
                      + `${baseImg.length} >> STREAM_IMG`,
                ];
                let contenido = `q ${wpt.toFixed(2)} 0 0 ${hpt.toFixed(2)} `
                    + `${mx.toFixed(2)} ${my.toFixed(2)} cm /Im1 Do Q`;
                let cuerpo = '';
                const numeros = [1, 2, 3, 4, 5];
                let total = 9 + contenido.length + baseImg.length;
                let offset = 0;
                let pdf = '%PDF-1.4\n';
                const offsets = [];
                let pos = pdf.length;
                const addObj = (num, cuerpoObj) => {
                    offsets[num] = pos;
                    const s = `${num} 0 obj\n${cuerpoObj}\nendobj\n`;
                    pdf += s; pos += s.length;
                };
                // orden: 1 catálogo, 2 páginas, 3 página, 4 contenido, 5 imagen
                contenido = contenido.replace('STREAM_PLACEHOLDER', '');
                addObj(1, objetos[0]);
                addObj(2, objetos[1]);
                addObj(3, objetos[2]);
                addObj(4, `<< /Length ${contenido.length} >>\nstream\n${contenido}\nendstream`);
                addObj(5, objetos[4].replace('STREAM_IMG',
                    `stream\n${binario}\nendstream`));
                const xref = pos;
                pdf += `xref\n0 6\n0000000000 65535 f \n`;
                for (let n = 1; n <= 5; n++) {
                    pdf += String(offsets[n]).padStart(10, '0') + ' 00000 n \n';
                }
                pdf += `trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n${xref}\n%%EOF`;
                const pdfBlob = new Blob([pdf], { type: 'application/pdf' });
                descargarArchivo(`${baseNombre}.pdf`, pdfBlob, 'application/pdf');
                marcarResultado(_t('consultas_exportado'));
                return;
            }
            /* formatos documento (docx, odt, txt, html, rtf, csv…):
               se exporta la descripción vía backend (la imagen no es texto). */
            const textoImg = `${nombreBase}: imagen generada/mejorada (${ultimoResultadoImagen})`;
            const okDoc = await descargarBlobDelBackend(
                textoImg, baseNombre, formato, '');
            if (okDoc) marcarResultado(_t('consultas_exportado'));
        } catch (e) {
            mostrarEnResultado('<p>No se pudo exportar la imagen. Vuelve a generarla.</p>', false);
        }
        return;
    }
    let texto = ultimoResultadoExportable != null ? ultimoResultadoExportable : boxHtmlATexto();
    /* Nunca se exporta un resultado que no existe: ni vacío ni el texto de
       reserva del cuadro (cambio de fuente sin consulta nueva). */
    if (!texto.trim() || texto.trim() === TEXTO_VACIO_RESULTADO) {
        mostrarEnResultado('<p>No hay resultado exportable todavía.</p>', false);
        return;
    }
    const ok = await descargarBlobDelBackend(texto, `${nombreBase}_consulta`, formato);
    if (ok) marcarResultado(_t('consultas_exportado'));
}
window.exportarDatos = exportarDatosConsultas;

function fuenteActual() {
    return document.querySelector('input[name="fuente"]:checked')?.value || 'sin_texto';
}

function actualizarEstadoFuente() {
    const estado = document.getElementById('estado_fuente');
    const radioDoc = document.querySelector('input[name="fuente"][value="documento"]');
    const tieneDoc = !docIsEmpty();
    if (radioDoc) radioDoc.disabled = !tieneDoc;
    if (estado) {
        const f = fuenteActual();
        let texto;
        if (f === 'documento') texto = tieneDoc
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
            || texto.indexOf(_t('con_sin_documento')) === 0);
    }
    /* La etiqueta del cuadro la gestiona sincronizarZonasFuente (Cambio 4):
       antes quedaba fija en «TEXTO ADICIONAL» para todos los modos. */
}

/* Fuente activa en la sincronización anterior: el resultado solo se invalida
   cuando la fuente CAMBIA de verdad (no al re-sincronizar por otros motivos). */
let fuenteSincronizada = null;

function sincronizarZonasFuente() {
    const f = fuenteActual();
    const cambioFuente = f !== fuenteSincronizada;
    fuenteSincronizada = f;
    const ver = (id, cond) => { const el = document.getElementById(id); if (el) el.style.display = cond ? 'block' : 'none'; };
    const modosImagen = ['imagen', 'imagen_a_imagen', 'mejorar_imagen'];
    const tieneDoc = !docIsEmpty();
    ver('zona_texto_fuente', f === 'adicional' || (f === 'documento' && tieneDoc));
    /* El cuadro refleja siempre el contenido real de la fuente: con
       «documento» muestra el texto cargado (referencia DetectStudio: TEXTO
       CARGADO). Es vista previa de solo lectura porque el documento se edita
       en su propio panel; en «adicional» sigue siendo editable. */
    const cajaTexto = document.getElementById('texto-fuente');
    if (cajaTexto) {
        if (f === 'documento' && tieneDoc) {
            const doc = docGetText();
            if (cajaTexto.value !== doc) cajaTexto.value = doc;
            cajaTexto.readOnly = true;
        } else if (f === 'adicional') {
            cajaTexto.readOnly = false;
        }
    }
    ver('zona_imagen', modosImagen.includes(f));
    ver('zona_mejorar_imagen', f === 'mejorar_imagen');
    /* v3.26.4 · la zona de imagen se muestra como «paso 3» con título y
       ayuda propias cuando el modo es «mejorar imagen»; en los otros modos
       de imagen mantiene la etiqueta clásica (IMAGEN) sin numeración. */
    const paso3 = document.getElementById('paso_imagen_3');
    if (paso3) paso3.classList.toggle('paso-mejora', f === 'mejorar_imagen');
    const tituloPaso3 = paso3?.querySelector('.paso-titulo');
    if (tituloPaso3) {
        tituloPaso3.setAttribute('data-i18n',
            f === 'mejorar_imagen' ? 'consultas_mejora_paso3' : 'consultas_imagen_lbl');
        tituloPaso3.textContent = _t(f === 'mejorar_imagen'
            ? 'consultas_mejora_paso3' : 'consultas_imagen_lbl');
    }
    const ayudaPaso3 = document.getElementById('ayuda_paso_3');
    if (ayudaPaso3) ayudaPaso3.style.display = f === 'mejorar_imagen' ? 'block' : 'none';
    // Cambio 3 (v2.5.12): en mejorar_imagen manda el botón específico de mejora,
    // no el análisis genérico (referencia DetectStudio).
    ver('zona_instruccion', f !== 'mejorar_imagen');

    const BtnAnalizar = document.getElementById('boton-analizar');
    const BtnGenerar = document.getElementById('boton_generar_imagen');
    if (BtnAnalizar) BtnAnalizar.style.display = ['texto_a_imagen', 'imagen_a_imagen', 'mejorar_imagen'].includes(f) ? 'none' : 'inline-block';
    if (BtnGenerar) BtnGenerar.style.display = ['texto_a_imagen', 'imagen_a_imagen', 'mejorar_imagen'].includes(f) ? 'inline-block' : 'none';
    if (BtnGenerar) {
        BtnGenerar.textContent = f === 'mejorar_imagen' ? _t('mejorar_imagen_btn')
            : f === 'imagen_a_imagen' ? _t('transf_imagen_btn') : _t('btn_generar_imagen');
    }

    // Cambio 4 (v2.5.12): etiqueta dinámica según la fuente (DetectStudio:
    // TEXTO CARGADO / TEXTO SOBRE EL QUE TRABAJAR / TEXTO / IMAGEN / PROMPT).
    const etiqueta = document.getElementById('etiqueta_texto');
    if (etiqueta) {
        // v2.8.2: la clave se guarda en data-i18n para que el cambio de idioma
        // la vuelva a traducir, y el texto se resuelve ahora mismo.
        const claveEtiqueta = f === 'documento' ? 'con_etiq_texto_cargado'
            : f === 'adicional' ? 'con_etiq_trabajar'
            : modosImagen.includes(f) ? 'con_etiq_imagen'
            : f === 'texto_a_imagen' ? 'con_etiq_prompt'
            : 'con_etiq_texto';
        etiqueta.setAttribute('data-i18n', claveEtiqueta);
        etiqueta.textContent = _t(claveEtiqueta);
    }

    // Cambio 2 (v2.5.12): solo si la fuente cambió se invalida el resultado
    // anterior (referencia DetectStudio). No toca el documento cargado.
    if (cambioFuente) {
        const cajaResultado = document.getElementById('resultado');
        if (cajaResultado) {
            /* v2.9.8: el hueco lleva su marca de traducción: si se crea
               sin ella, se quedaba en el idioma del último cambio. */
            cajaResultado.innerHTML = `<div class="vacio" data-i18n="consultas_vacio">${_t('consultas_vacio')}</div>`;
        }
        ultimoResultadoExportable = null;
        ultimoResultadoImagen = null;
    }
    actualizarZonaExportarConsultas();

    actualizarEstadoFuente();
}

function actualizarFuente() {
    sincronizarZonasFuente();
}

/* Cambio 1 (v2.5.12): con un documento utilizable, la fuente «documento» se
   habilita y queda seleccionada (como establecer_texto de DetectStudio). Si la
   carga falló o no hay texto, se deja tal cual: nunca se habilita a ciegas. */
function seleccionarFuenteDocumento() {
    const radio = document.querySelector('input[name="fuente"][value="documento"]');
    if (!radio) return;
    if (!docIsEmpty()) {
        radio.disabled = false;
        radio.checked = true;
    } else {
        radio.disabled = true;
        if (radio.checked) {
            const sinTexto = document.querySelector('input[name="fuente"][value="sin_texto"]');
            if (sinTexto) sinTexto.checked = true;
        }
    }
    sincronizarZonasFuente();   // aplica etiqueta, zonas y estado de la fuente
}

function cargarImagen(event) {
    const archivo = event.target.files?.[0];
    if (!archivo) return;
    const reader = new FileReader();
    reader.onload = () => {
        imagenCargada = {
            nombre: archivo.name,
            dataURL: reader.result,
            b64: String(reader.result).split(',')[1] || ''
        };
        const prev = document.getElementById('previsualizacion_imagen');
        if (prev) { prev.src = imagenCargada.dataURL; prev.style.display = 'block'; }
        const nom = document.getElementById('nombre_imagen');
        if (nom) nom.textContent = archivo.name;
        actualizarEstadoFuente();
    };
    reader.readAsDataURL(archivo);
}

function marcarResultado(titulo) {
    const t = document.getElementById('resultado_titulo');
    if (t) t.textContent = titulo;
}

/* v3.26.4 · Panel flotante (lightbox) para ver una imagen del resultado a
   pantalla completa: se abre con un clic y se cierra con Escape, clic fuera
   o el botón cerrar. Sin dependencias; se crea una sola vez y se reutiliza. */
function abrirPanelImagen(evento) {
    const origen = evento?.target;
    if (!origen) return;
    let panel = document.getElementById('lightbox-imagen');
    if (!panel) {
        panel = document.createElement('div');
        panel.id = 'lightbox-imagen';
        panel.innerHTML = `
            <button class="lb-cerrar" aria-label="Cerrar" data-i18n-aria>×</button>
            <img class="lb-img" alt="">`;
        document.body.appendChild(panel);
        panel.addEventListener('click', e => {
            if (e.target === panel || e.target.classList.contains('lb-cerrar')) {
                panel.classList.remove('abierto');
            }
        });
        document.addEventListener('keydown', e => {
            if (e.key === 'Escape') panel.classList.remove('abierto');
        });
    }
    const img = panel.querySelector('.lb-img');
    img.src = origen.currentSrc || origen.src;
    img.alt = origen.alt || '';
    panel.classList.add('abierto');
}

async function mostrarEnResultado(html, exportable) {
    const caja = document.getElementById('resultado');
    if (caja) {
        caja.style.whiteSpace = 'pre-wrap';
        caja.innerHTML = html;
        /* v3.20.13 · «El campo resultado se corta» (Imagen → Imagen): con una
           imagen dentro, el cuadro debe ajustarse a ella en lugar de recortarla
           con su `max-height`. */
        caja.classList.toggle('con-imagen', /<img\s/i.test(html));
        /* v3.26.4 · clic en la imagen del resultado → panel flotante que la
           muestra a su TAMAÑO REAL (sin encogerla): si es más grande que la
           pantalla, el propio panel hace scroll. */
        caja.querySelectorAll('img').forEach(im => {
            im.classList.add('img-ampliable');
            im.addEventListener('click', abrirPanelImagen);
        });
    }
    // Un resultado de texto desplaza a uno de imagen (y viceversa): la zona
    // EXPORTAR solo refleja el resultado que hay realmente ahora (Cambio 5).
    if (exportable || !ultimoResultadoImagen) ultimoResultadoImagen = null;
    ultimoResultadoExportable = exportable ? boxHtmlATexto() : null;
    const zonaExp = document.getElementById('zona_exportar');
    if (zonaExp) {
        const hayResultado = (ultimoResultadoExportable != null && ultimoResultadoExportable !== '')
            || !!ultimoResultadoImagen;
        zonaExp.style.display = hayResultado ? 'flex' : 'none';
    }
}

function boxHtmlATexto() {
    const caja = document.getElementById('resultado');
    return caja ? (caja.innerText || '').trim() : '';
}

async function consultasAnalizar() {
    const f = fuenteActual();
    const instruccion = (document.getElementById('instruccion')?.value || '').trim();
    // sin «ANALIZANDO…» global: cada rama marca su cabecera justo antes de la
    // petición real, así las salidas tempranas no dejan un falso «analizando»

    if (f === 'imagen') {
        if (!imagenCargada) { mostrarEnResultado('<p>' + escapeHtml(_t('consultas_carga_imagen')) + '</p>', false); return; }
        /* v3.20.13 · «En Análisis de imagen no hace nada» (medido: el análisis
           tarda entre 68 s y más de 150 s y la pantalla no cambiaba: el usuario
           lo leía como «no hace nada»). Ahora se VE que está trabajando, con los
           segundos pasando; y si algo falla se dice QUÉ ha fallado en lugar de
           «Sin conexión con el motor de imagen» para todo. */
        const _btn = document.getElementById('boton-analizar');
        const _textoBtn = _btn ? _btn.textContent : '';
        const _t0 = Date.now();
        if (_btn) { _btn.disabled = true; _btn.textContent = '⏳ ' + _t('consultas_analizando'); }
        marcarResultado(_t('consultas_cab_analisis'));
        mostrarEnResultado('<p>' + _t('consultas_espera_imagen') + '</p>'
            + '<p class="consultas-espera" id="consultas-espera">0 s</p>', false);
        const _reloj = setInterval(() => {
            const el = document.getElementById('consultas-espera');
            if (el) el.textContent = Math.round((Date.now() - _t0) / 1000) + ' s';
        }, 1000);
        const blob = await (await fetch(imagenCargada.dataURL)).blob();
        const fd = new FormData();
        fd.append('file', blob, imagenCargada.nombre || 'imagen.png');
        if (instruccion) fd.append('instruccion', instruccion);
        /* La cabecera se marca con la RESPUESTA (análisis pictórico o local),
           no antes: así el «analizando» no promete un motor que quizá no hay. */
        try {
            const r = await fetch(`${API_BASE}/imagen/analizar`, { method: 'POST', body: fd });
            const d = await r.json();
            if (d.error) { mostrarEnResultado(`<p style="color:var(--terracota);">${escapeHtml(d.error)}</p>`, false); return; }
            const x = d.data;
            /* v3.20.4: primero el ANÁLISIS PICTOGRÁFICO (motor de visión), que
               es lo que el usuario pide al elegir «Análisis de imagen»; el
               OCR y los metadatos quedan debajo como detalle, no como
               respuesta. */
            const bloques = [];
            if (x.analisis_visual) {
                bloques.push(`<strong>${escapeHtml(x.motor_analisis || 'Análisis visual')}</strong>\n${escapeHtml(x.analisis_visual)}`);
            } else if (x.respuesta) {
                bloques.push(escapeHtml(x.respuesta));
            }
            if (x.texto_ocr) {
                bloques.push(`<strong>Texto reconocido (tesseract):</strong>\n${escapeHtml(x.texto_ocr)}`);
            }
            if (x.aviso_vision) {
                bloques.push(`<p style="color:var(--terracota);">⚠️ ${escapeHtml(x.aviso_vision)}</p>`);
            }
            if (x.metadatos && Object.keys(x.metadatos).length) {
                bloques.push(`<strong>Metadatos:</strong> ${escapeHtml(JSON.stringify(x.metadatos))}`);
            }
            bloques.push(`<strong>Imagen:</strong> ${escapeHtml(x.imagen || '')}`);
            marcarResultado(_t(x.analisis_visual ? 'consultas_cab_analisis'
                 : 'consultas_cab_local'));
            mostrarEnResultado(bloques.join('\n\n'), !!(x.analisis_visual || x.texto_ocr || x.respuesta));
        } catch (e) {
            /* Tres fallos distintos, tres mensajes distintos: «sin conexión»,
               «tardó demasiado» y «el servidor respondió con un error». Antes
               los tres decían lo mismo y no se podía actuar. */
            const _tardado = Math.round((Date.now() - _t0) / 1000);
            const _msg = (e && e.name === 'AbortError')
                ? _t('consultas_tiempo_imagen', { s: _tardado })
                : (e && e.name === 'TypeError')
                    ? _t('consultas_sin_conexion')
                    : _t('consultas_error_imagen');
            mostrarEnResultado('<p style="color:var(--terracota);">' + escapeHtml(_msg) + '</p>'
                + '<p>' + escapeHtml(_t('consultas_reintenta')) + '</p>', false);
        } finally {
            clearInterval(_reloj);
            if (_btn) { _btn.disabled = false; _btn.textContent = _textoBtn; }
        }
        return;
    }

    if (f === 'mejorar_imagen') {
        if (!imagenCargada) { mostrarEnResultado('<p>Carga primero la imagen a mejorar.</p>', false); return; }
        const blob = await (await fetch(imagenCargada.dataURL)).blob();
        const fd = new FormData();
        fd.append('file', blob, imagenCargada.nombre || 'imagen.png');
        fd.append('resultado', document.getElementById('mejora_resultado')?.value || 'ruido_nitidez');
        fd.append('restauracion', document.getElementById('mejora_restauracion')?.value || 'normal');
        fd.append('personas', document.getElementById('mejora_personas')?.value || 'maxima');
        marcarResultado(_t('consultas_cab_mejora'));
        try {
            const r = await fetch(`${API_BASE}/imagen/mejorar`, { method: 'POST', body: fd });
            const d = await r.json();
            if (d.error) { mostrarEnResultado(`<p style="color:var(--terracota);">${escapeHtml(d.error)}</p>`, false); return; }
            /* v3.20.17 · el aviso de «no disponible» llega aquí: es para el
               USUARIO, en su idioma y sin rutas de administración (lo pidió el
               propietario). Anto eso salía el mensaje de configuración. */
            if (d.aviso) { mostrarEnResultado('<p>' + escapeHtml(d.aviso) + '</p>', false); return; }
            const x = d.data;
            mostrarEnResultado(`
<strong>Imagen mejorada:</strong> ${escapeHtml(x.imagen)}
<strong>Resultado:</strong> ${escapeHtml(x.resultado)} · <strong>motor:</strong> ${escapeHtml(x.motor)}
<strong>Dimensiones:</strong> ${x.dimensiones_original?.join('×')} → ${x.dimensiones_final?.join('×')}
${x.nota_personas ? `\n${escapeHtml(x.nota_personas)}` : ''}
${x.nota_motor ? `\n${escapeHtml(x.nota_motor)}` : ''}
<img src="${x.url}" alt="Imagen mejorada" style="margin-top:10px;max-width:100%;border-radius:8px;">`, true);
            ultimoResultadoExportable = null;   // la exportación es la imagen mostrada
            ultimoResultadoImagen = `${API_BASE}${x.url}`;
            actualizarZonaExportarConsultas();
        } catch (e) {
            mostrarEnResultado('<p style="color:var(--terracota);">'
                + escapeHtml(_t('consultas_sin_conexion')) + '</p>', false);
        }
        return;
    }

    /* Fuentes de texto: documento, adicional, sin_texto → asistente real */
    let contexto = '';
    if (f === 'documento') {
        if (docIsEmpty()) {
            mostrarEnResultado('<p>No hay documento cargado. Selecciona FUENTE «Sin texto» o carga un documento en el panel Documento.</p>', false);
            return;
        }
        contexto = docGetText();
    } else if (f === 'adicional') {
        contexto = document.getElementById('texto-fuente')?.value || '';
        if (!contexto.trim()) {
            mostrarEnResultado('<p>Escribe el texto adicional a usar como fuente.</p>', false);
            return;
        }
    }
    const consulta = instruccion || (f === 'sin_texto' ? '' : '');
    if (!consulta) {
        mostrarEnResultado('<p>Escribe la pregunta o instrucción en la zona «Instrucción».</p>', false);
        return;
    }
    marcarResultado('ASISTENTE LOCAL LIBRARYDS');
    const btnA = document.getElementById('boton-analizar');
    if (btnA) { btnA.disabled = true; btnA.dataset.prev = btnA.textContent; btnA.textContent = _t('est_pensando'); }
    const r = await apiFetch('/consultar', {
        method: 'POST',
        body: JSON.stringify({ consulta, contexto, usar_groq: estadoApp.config.proveedoresIA.groq.activo })
    });
    if (btnA) { btnA.disabled = false; btnA.textContent = btnA.dataset.prev || 'Analizar'; }
    if (!r || !r.data) {
        mostrarEnResultado('<p>' + escapeHtml(mensajeErrorServidor(r,
            'No se pudo contactar con el asistente local del backend.')) + '</p>', false);
        return;
    }
    mostrarEnResultado(`
<strong>Proveedor:</strong> ${escapeHtml(r.data.proveedor || '—')} · <strong>modelo:</strong> ${escapeHtml(r.data.modelo_usado || '—')}
\n${r.data.respuesta || ''}`, true);
}

/* windows funcion directamente llamadas por los HTML onclick */
window.actualizarFuente = actualizarFuente;
window.cargarImagen = cargarImagen;
window.consultasAnalizar = consultasAnalizar;

/* ── Novedades de la versión (v3.20.0) ─────────────────────────────────────
   Aviso una sola vez por usuario y versión, con cuenta atrás configurable
   desde el servidor. Cerrar o dejar pasar la cuenta no lo repite: se marca
   como visto en el servidor, así que cerrar sesión y volver a entrar no lo
   muestra de nuevo. El botón permanente da acceso al historial.

   v3.20.6 · el cuadro se cierra también con Escape y con un clic fuera; la
   vista se cuenta 1,5 s después de abrirse (si el service worker recarga la
   página justo después —pasa al cambiar de versión—, la vista no se pierde);
   y no se repite dentro de la misma pestaña. */
let novedadesTemporizador = null;
let novedadesCuentaAtras = null;
let novedadesVistaTemporizador = null;
let novedadesNotaActual = null;
/* v3.20.8: true cuando el cuadro lo ha abierto el usuario a mano (botón del
   cabecero o historial). En ese caso cerrar NO cuenta una vista. */
let novedadesSoloLectura = false;
const NOVEDADES_PESTANA = 'lds_novedades_pestana';

function novedadesYaEnPestana(version) {
    try { return sessionStorage.getItem(NOVEDADES_PESTANA) === String(version); }
    catch (e) { return false; }
}

function novedadesMarcarPestana(version) {
    try { sessionStorage.setItem(NOVEDADES_PESTANA, String(version)); }
    catch (e) { /* sin sessionStorage: se comporta como antes */ }
}

/* Dos llamadas concurrentes (DOMContentLoaded y sesión aplicada) no deben
   duplicar la petición: la segunda se apoya en la primera. */
let novedadesConsultaPendiente = false;

async function novedadesConsultar() {
    if (novedadesConsultaPendiente) return;
    novedadesConsultaPendiente = true;
    try {
        const r = await apiFetch('/api/novedades');
        if (!r || !r.ok || !r.novedades) return;
        window.__NOVEDADES_VERSION = r.novedades.puntos || [];
        /* v3.20.8: se guarda el aviso ENTERO (antes solo las viñetas) para
           que el botón del cabecero pueda volver a enseñar la versión en
           curso; sin esto solo quedaba el historial, que es lo que ya daba
           el botón interno (queja: «los dos botones enseñan lo mismo»). */
        window.__NOVEDADES_ACTUAL = r.novedades;
        novedadesPintarBoton(r.novedades.version);
        if (r.novedades.mostrar && !novedadesYaEnPestana(r.novedades.version)) {
            novedadesMostrar(r.novedades);
        }
    } catch (e) { /* silencioso: las novedades nunca rompen la app */ }
    finally { novedadesConsultaPendiente = false; }
}

function novedadesPintarBoton(version) {
    const b = document.getElementById('btn-novedades');
    if (!b) return;
    b.hidden = false;
    b.textContent = _t('nov_boton') + ' ' + version;
    /* Carrera de arranque: este botón se pinta en cuanto responde el servidor,
       que puede ser ANTES de que llegue el diccionario del idioma. Entonces
       `_t('nov_boton')` devuelve la clave y el botón se quedaba con
       «nov_boton 3.20.X» a la vista para siempre (v3.20.3). `i18n.registrar`
       no servía: avisa a los observadores, no repinta lo que se pintó a mano.
       Se registra en el repintado único (que ya se ejecuta cuando el
       diccionario está listo y cada vez que se cambia de idioma). */
    if (typeof ldsRegistrarRepintado === 'function') {
        ldsRegistrarRepintado(function () {
            const boton = document.getElementById('btn-novedades');
            if (boton && !boton.hidden) {
                boton.textContent = _t('nov_boton') + ' ' + version;
            }
        });
    }
}

function novedadesMostrar(d, opciones) {
    /* `manual`: el cuadro lo ha abierto el usuario con el botón del cabecero.
       Entonces NO se vuelve a contar la vista (agotaría `max_vistas` de una
       nota que solo se quería releer) ni corre la cuenta atrás: quien lo abre
       a mano decide cuándo cerrarlo. */
    const manual = !!(opciones && opciones.manual);
    const caja = document.getElementById('novedades-aviso');
    const cuerpo = document.getElementById('novedades-cuerpo');
    const cuenta = document.getElementById('novedades-cuenta');
    const titulo = document.getElementById('novedades-titulo');
    if (!caja || !cuerpo) return;
    /* El título lo compone el servidor (almacén editable o i18n del backend):
       antes se dejaba el del HTML y una nota traducida se abría con el título
       en español. */
    if (titulo && d.titulo) titulo.textContent = d.titulo;
    cuerpo.innerHTML = novedadesTextoVersion(d);
    if (cuenta) cuenta.textContent = manual ? '' : _t('nov_cierre_auto', { n: d.duracion });
    caja.hidden = false;
    novedadesSoloLectura = manual;
    novedadesNotaActual = manual ? null : (d.id || null);
    novedadesMarcarPestana(d.version);
    if (manual) {
        if (novedadesVistaTemporizador) {
            clearTimeout(novedadesVistaTemporizador);
            novedadesVistaTemporizador = null;
        }
        if (novedadesTemporizador) {
            clearInterval(novedadesTemporizador);
            novedadesTemporizador = null;
        }
        return;
    }
    // La vista se cuenta 1,5 s DESPUÉS de abrirse. Si el service worker
    // recarga la página justo después (pasa al cambiar de versión), la nota
    // ya está contada y no se pierde el aviso.
    if (novedadesVistaTemporizador) clearTimeout(novedadesVistaTemporizador);
    novedadesVistaTemporizador = setTimeout(() => novedadesContarVista(d), 1500);
    if (novedadesTemporizador) clearInterval(novedadesTemporizador);
    let restante = d.duracion;
    novedadesTemporizador = setInterval(() => {
        restante -= 1;
        if (restante <= 0) { novedadesCerrar(); return; }
        if (cuenta) cuenta.textContent = _t('nov_cierre_auto', { n: restante });
    }, 1000);
}

function novedadesContarVista(d) {
    if (novedadesVistaTemporizador) {
        clearTimeout(novedadesVistaTemporizador);
        novedadesVistaTemporizador = null;
    }
    // Con id concreto se cuenta en el almacén editable (respeta max_vistas);
    // sin id, se marca la versión del CHANGELOG, como siempre.
    const cuerpo = d && d.id ? JSON.stringify({ id: d.id }) : '{}';
    return apiFetch('/api/novedades/visto', { method: 'POST', body: cuerpo })
        .catch(() => {});
}

function novedadesAvisoTraduccion(d) {
    /* v3.20.23 · aviso honesto cuando una viñeta no se ha podido traducir al
       idioma elegido (MyMemory sin cuota y sin motor local para ese par). Sin
       esto, el texto salía en español como si fuera la traducción pedida.
       role="status": aviso estándar (aria-live="polite" implícito), que se
       anuncia en la siguiente pausa y no interrumpe al usuario. */
    if (!d || (!d.aviso_traduccion && !d.sin_traducir)) return '';
    const texto = _t('nov_sin_traducir');
    return '<p class="nov-aviso-trad" role="status">' + escapeHtml(texto) + '</p>';
}

function novedadesTextoVersion(d) {
    // Texto comprensible para usuarios normales, no descripción técnica.
    const puntos = (d && d.puntos && d.puntos.length)
        ? d.puntos : (window.__NOVEDADES_VERSION || []);
    if (!puntos.length) return '<p>' + _t('nov_sin') + '</p>';
    let html = '<ul>' + puntos.map(p => '<li>' + escapeHtml(p) + '</li>').join('') + '</ul>';
    const interno = (d && d.puntos_admin) || [];
    if (interno.length) {
        html += '<p style="margin:8px 0 2px;font-size:12px;color:var(--texto-secundario);">'
             + escapeHtml(_t('nov_admin_titulo')) + '</p><ul>'
             + interno.map(p => '<li>' + escapeHtml(p) + '</li>').join('') + '</ul>';
    }
    return html + novedadesAvisoTraduccion(d);
}

function novedadesCerrar() {
    const caja = document.getElementById('novedades-aviso');
    if (caja) caja.hidden = true;
    if (novedadesTemporizador) { clearInterval(novedadesTemporizador); novedadesTemporizador = null; }
    // Cerrar cuenta la vista: si no, quien cierra antes de 1,5 s volvería a
    // ver el mismo aviso en la siguiente entrada. El cuadro abierto A MANO
    // (v3.20.8) no cuenta: releer una nota no debe gastar su `max_vistas`.
    if (!novedadesSoloLectura) novedadesContarVista(novedadesNotaActual);
    novedadesSoloLectura = false;
}

/* v3.20.8 · Botón del cabecero «Novedades de la versión».

   Antes los DOS botones llamaban a `novedadesVerHistorial()`: el del cabecero
   enseñaba las mismas seis versiones anteriores que el botón interno, así que
   pulsarlo no cambiaba nada y parecía muerto (medido:6 bloques idénticos en
   ambos). Ahora el cabecero enseña SOLO la versión en curso y el interno
   sigue dando el historial. */
async function novedadesVerActual() {
    const caja = document.getElementById('novedades-aviso');
    // Si el aviso automático sigue abierto ya está mostrando esta versión:
    // no se reabre, para no cancelar la vista que está a punto de contarse.
    if (caja && !caja.hidden && !novedadesSoloLectura) return;
    let d = window.__NOVEDADES_ACTUAL;
    if (!d) {
        // Carrera rara: el botón solo se pinta tras la respuesta, pero si el
        // diccionario cambió de pestaña se vuelve a pedir en lugar de no
        // enseñar nada.
        try {
            const r = await apiFetch('/api/novedades');
            if (r && r.ok && r.novedades) {
                d = r.novedades;
                window.__NOVEDADES_ACTUAL = d;
            }
        } catch (e) { return; }
    }
    if (!d) return;
    novedadesMostrar(d, { manual: true });
}

/* v3.20.8 · Acceso directo a la sección de novedades dentro de   Administración. El panel mide 3714 px de contenido en 636 px de ventana y
   la sección empieza a 2643 px: sin esto había que bajar a ciegas. El
   `scroll-padding-top` de `#panel-admin` (style.css) deja el título por
   debajo de la cabecera fija, que si no se lo comía al llegar. */
function novedadesIrAGestion() {
    const seccion = document.querySelector('#panel-admin [data-i18n="admin_novedades"]');
    /* Salto directo, sin animación: `behavior:'smooth'` no llegaba a
       ejecutarse (medido: 0 eventos de scroll) y el botón quedaba mudo,
       que era justo la queja. El `scroll-padding-top` de #panel-admin deja
       el título 53 px por debajo de la cabecera fija (45 px), no tapado. */
    if (seccion && seccion.scrollIntoView) {
        seccion.scrollIntoView({ block: 'start' });
    }
}

async function novedadesVerHistorial() {
    try {
        const r = await apiFetch('/api/novedades/historial');
        const caja = document.getElementById('novedades-aviso');
        const cuerpo = document.getElementById('novedades-cuerpo');
        if (!r || !r.ok || !cuerpo) return;
        /* v3.20.5 (medido en producción): el botón «Novedades» no hacía nada
           visible. Se rellenaba el texto de un cuadro que seguía OCULTO: quien
           ya había cerrado el aviso automático no volvía a ver nada al pulsar.
           El botón existe justo para esto, así que abrir el cuadro es su mitad
           del trabajo. */
        if (caja) caja.hidden = false;
        // Consultar el historial NO es una vista de la nota en curso, ni
        // cuenta una nueva al cerrar (v3.20.8: se abre a mano).
        novedadesNotaActual = null;
        novedadesSoloLectura = true;
        if (novedadesVistaTemporizador) {
            clearTimeout(novedadesVistaTemporizador);
            novedadesVistaTemporizador = null;
        }
        const h = r.historial || [];
        if (!h.length) { cuerpo.innerHTML = '<p>' + _t('nov_sin') + '</p>'; return; }
        cuerpo.innerHTML = h.map(b =>
            '<div class="nov-bloque"><b>' + escapeHtml(b.version) + '</b>' +
            (b.fecha ? ' <span class="esc-cuando">' + escapeHtml(b.fecha) + '</span>' : '') +
            '<ul>' + b.puntos.map(p => '<li>' + escapeHtml(p) + '</li>').join('') + '</ul>' +
            ((b.puntos_admin && b.puntos_admin.length)
                ? '<ul class="nov-interno">' +
                  b.puntos_admin.map(p => '<li>' + escapeHtml(p) + '</li>').join('') + '</ul>'
                : '') +
            '</div>').join('');
        // v3.20.23 · si alguna viñeta no se pudo traducir, se avisa (en lugar de
        // dar por buena una traducción que no existe).
        const avisos = h.filter(b => b.aviso_traduccion || b.sin_traducir);
        if (avisos.length) {
            cuerpo.insertAdjacentHTML('beforeend',
                '<p class="nov-aviso-trad" role="status">'
                + escapeHtml(_t('nov_sin_traducir')) + '</p>');
        }
        const cuenta = document.getElementById('novedades-cuenta');
        if (cuenta) cuenta.textContent = '';
        if (novedadesTemporizador) { clearInterval(novedadesTemporizador); novedadesTemporizador = null; }
    } catch (e) { /* degradación silenciosa */ }
}

/* ── Administración · almacén de novedades (v3.20.6) ─────────────────────
   Antes publicar una nota obligaba a editar el CHANGELOG.md y redesplegar.
   Ahora el administrador crea, corrige y borra notas desde el panel, con
   los textos por idioma (corregir uno no toca los demás). */
let novNotas = [];                 // última lista recibida del servidor
let novEditando = null;            // id de la nota cargada en el formulario

function novTexto(nota, idioma) {
    // El título se muestra en el idioma del administrador, con respaldo.
    const textos = (nota && nota.textos) || {};
    return textos[idioma] || textos.es || textos[Object.keys(textos)[0]] || {};
}

function novPintarTabla() {
    const cuerpo = document.getElementById('nov-tabla-cuerpo');
    const vacia = document.getElementById('nov-vacia');
    if (!cuerpo) return;
    if (!novNotas.length) {
        cuerpo.innerHTML = '';
        if (vacia) vacia.style.display = '';
        return;
    }
    if (vacia) vacia.style.display = 'none';
    const idioma = window.i18n ? window.i18n.idioma() : 'es';
    cuerpo.innerHTML = novNotas.map(n => {
        const t = novTexto(n, idioma);
        const vistas = Object.keys(n.vistas || {}).length;
        const interna = n.audiencia === 'admin';
        return '<tr class="' + (n.activa ? '' : 'nov-inactiva') + '">'
            + '<td>' + escapeHtml(t.titulo || '—')
              + (interna ? ' <span class="nov-etiqueta admin">'
                + escapeHtml(_t('adm_nov_audiencia_admin')) + '</span>' : '')
              + '</td>'
            + '<td>' + escapeHtml(n.version || '—') + '</td>'
            + '<td>' + escapeHtml(n.fecha || '—') + '</td>'
            + '<td>' + escapeHtml(interna
                ? _t('adm_nov_audiencia_admin') : _t('adm_nov_audiencia_todos')) + '</td>'
            + '<td>' + (n.activa ? '✔' : '—') + '</td>'
            + '<td>' + vistas + '</td>'
            + '<td class="nov-acciones">'
              + '<button class="accion-secundaria" type="button" data-nov-editar="'
              + escapeHtml(n.id) + '">' + escapeHtml(_t('adm_nov_editar')) + '</button> '
              + '<button class="accion-secundaria" type="button" data-nov-borrar="'
              + escapeHtml(n.id) + '">' + escapeHtml(_t('adm_nov_borrar')) + '</button>'
              + '</td></tr>';
    }).join('');
}

function novLineasAPuntos(texto) {
    return String(texto || '').split('\n')
        .map(l => l.replace(/^\s*[•\-*]\s*/, '').trim())
        .filter(l => l.length);
}

function novPuntosALineas(puntos) {
    return (puntos || []).map(p => '• ' + p).join('\n');
}

async function novCargar() {
    const r = await apiFetch('/api/admin/novedades');
    if (!r || !r.ok) return;
    novNotas = ((r.novedades || {}).notas) || [];
    novPintarTabla();
    const info = document.getElementById('novedades-info');
    if (info) info.textContent = _t('admin_novedades_info',
                                   { n: (r.novedades || {}).usuarios_avisados || 0 });
}

function novLimpiarFormulario() {
    // OJO: no toca el mensaje de estado. Lo ponía a «—» justo después de
    // anunciar «Nota guardada», así que el usuario nunca veía la confirmación.
    novEditando = null;
    for (const id of ['nov-titulo', 'nov-puntos', 'nov-puntos-admin', 'nov-version',
                      'nov-fecha', 'nov-max']) {
        const el = document.getElementById(id);
        if (el) el.value = (id === 'nov-max' ? '1' : '');
    }
    const activa = document.getElementById('nov-activa');
    if (activa) activa.checked = true;
    const audiencia = document.getElementById('nov-audiencia');
    if (audiencia) audiencia.value = 'todos';
    const idioma = document.getElementById('nov-idioma');
    if (idioma && window.i18n) idioma.value = window.i18n.idioma();
}

function novCargarEnFormulario(id) {
    const nota = novNotas.find(n => n.id === id);
    if (!nota) return;
    novEditando = id;
    const idioma = (document.getElementById('nov-idioma') || {}).value
                   || (window.i18n ? window.i18n.idioma() : 'es');
    const t = novTexto(nota, idioma);
    const poner = (idc, valor) => { const el = document.getElementById(idc);
                                    if (el) el.value = valor; };
    poner('nov-titulo', t.titulo || '');
    poner('nov-puntos', novPuntosALineas(t.puntos));
    poner('nov-puntos-admin', novPuntosALineas(t.puntos_admin));
    poner('nov-version', nota.version || '');
    poner('nov-fecha', nota.fecha || '');
    poner('nov-max', String(nota.max_vistas || 1));
    const activa = document.getElementById('nov-activa');
    if (activa) activa.checked = !!nota.activa;
    const audiencia = document.getElementById('nov-audiencia');
    if (audiencia) audiencia.value = nota.audiencia === 'admin' ? 'admin' : 'todos';
    const estado = document.getElementById('nov-guardado');
    if (estado) estado.textContent = '';
}

async function novGuardar() {
    const estado = document.getElementById('nov-guardado');
    const valor = id => (document.getElementById(id) || {}).value || '';
    const titulo = valor('nov-titulo').trim();
    const puntos = novLineasAPuntos(valor('nov-puntos'));
    if (!titulo || !puntos.length) {
        if (estado) estado.textContent = _t('adm_nov_error');
        return;
    }
    const idioma = valor('nov-idioma') || 'es';
    // Solo se manda el idioma en edición: el servidor fusiona, así corregir
    // el español no borra el catalán ni el inglés.
    const textos = { [idioma]: {
        titulo,
        puntos,
        puntos_admin: novLineasAPuntos(valor('nov-puntos-admin')),
    } };
    const cuerpo = {
        textos,
        version: valor('nov-version').trim(),
        fecha: valor('nov-fecha').trim(),
        activa: !!(document.getElementById('nov-activa') || {}).checked,
        audiencia: valor('nov-audiencia'),
        max_vistas: Math.max(1, parseInt(valor('nov-max') || '1', 10) || 1),
    };
    if (novEditando) cuerpo.id = novEditando;
    const r = await apiFetch('/api/admin/novedades', {
        method: 'POST', body: JSON.stringify(cuerpo),
    });
    if (!r || !r.ok) {
        if (estado) estado.textContent = (r && r.error) || _t('adm_nov_error');
        return;
    }
    novNotas = r.notas || [];
    novEditando = null;
    novPintarTabla();
    if (estado) estado.textContent = _t('adm_nov_guardado');
    novLimpiarFormulario();
}

async function novBorrar(id) {
    if (!confirm(_t('adm_nov_confirmar'))) return;
    const r = await apiFetch('/api/admin/novedades/borrar', {
        method: 'POST', body: JSON.stringify({ id }),
    });
    if (!r || !r.ok) return;
    novNotas = r.notas || [];
    novPintarTabla();
    const estado = document.getElementById('nov-guardado');
    if (estado) estado.textContent = _t('adm_nov_borrada');
}

function novedadesIniciar() {
    const btn = document.getElementById('btn-novedades');
    if (btn) btn.addEventListener('click', novedadesVerActual);
    const cerrar = document.getElementById('novedades-cerrar');
    if (cerrar) cerrar.addEventListener('click', novedadesCerrar);
    const entendido = document.getElementById('novedades-entendido');
    if (entendido) entendido.addEventListener('click', novedadesCerrar);
    const hist = document.getElementById('novedades-historial');
    if (hist) hist.addEventListener('click', novedadesVerHistorial);
    // Administración: acceso directo a la sección (el panel es muy alto).
    const ir = document.getElementById('btn-ir-novedades');
    if (ir) ir.addEventListener('click', novedadesIrAGestion);
    // Administración: vista previa del correo (v3.20.19).
    const previaCerrar = document.getElementById('correo-previa-cerrar');
    if (previaCerrar) previaCerrar.addEventListener('click', correoPreviaCerrar);
    const previaCerrarBtn = document.getElementById('correo-previa-cerrar-btn');
    if (previaCerrarBtn) previaCerrarBtn.addEventListener('click', correoPreviaCerrar);
    const previaModal = document.getElementById('correo-modal-previa');
    if (previaModal) {
        previaModal.addEventListener('click', (e) => {
            if (e.target === previaModal) correoPreviaCerrar();
        });
    }
    document.addEventListener('keydown', (e) => {
        if (e.key !== 'Escape') return;
        if (previaModal && !previaModal.hidden) correoPreviaCerrar();
    });
    // Si se cambia algo, la previa se actualiza (lo que se ve es lo que se
    // manda): al escribir en asunto, cuerpo, idioma o horas.
    ['correo-asunto', 'correo-cuerpo', 'correo-idioma',
     'correo-hora-inicio', 'correo-hora-fin', 'correo-zona'].forEach(id => {
        const el = document.getElementById(id);
        if (!el) return;
        el.addEventListener(el.tagName === 'SELECT' ? 'change' : 'input',
                             () => correoPreviaRender(false));
    });
    document.querySelectorAll('#correo-lista input').forEach(c => {
        c.addEventListener('change', () => correoPreviaRender(false));
    });
    // Escape y clic fuera cierran el cuadro, como el resto de ventanas.
    const caja = document.getElementById('novedades-aviso');
    if (caja) {
        caja.addEventListener('click', (e) => {
            if (e.target === caja) novedadesCerrar();
        });
    }
    document.addEventListener('keydown', (e) => {
        if (e.key !== 'Escape') return;
        if (caja && !caja.hidden) novedadesCerrar();
    });
    // Administración: almacén de novedades.
    on('btn-nov-guardar', 'click', novGuardar);
    on('btn-nov-nueva', 'click', novLimpiarFormulario);
    // Administración: correo a los usuarios (v3.20.9).
    on('btn-correo-abrir', 'click', correoAbrir);
    on('correo-cerrar', 'click', correoCerrar);
    on('correo-cancelar', 'click', correoCerrar);
    on('correo-preview', 'click', correoPrevia);
    on('correo-enviar', 'click', correoEnviar);
    on('correo-idioma', 'change', correoAplicarPlantilla);
    on('correo-categoria', 'change', correoAplicarPlantilla);
    document.querySelectorAll('input[name="correo-destino"]').forEach(radio => {
        radio.addEventListener('change', correoAjustarRadios);
    });
    document.addEventListener('click', (e) => {
        const rei = e.target.closest('[data-correo-reactivar]');
        if (rei) correoReactivar(rei.getAttribute('data-correo-reactivar'));
    });
    // Escape y clic fuera cierran el cuadro, como el resto de ventanas.
    const cajaCorreo = document.getElementById('correo-aviso');
    if (cajaCorreo) {
        cajaCorreo.addEventListener('click', (e) => {
            if (e.target === cajaCorreo) correoCerrar();
        });
    }
    document.addEventListener('keydown', (e) => {
        if (e.key !== 'Escape') return;
        if (cajaCorreo && !cajaCorreo.hidden) correoCerrar();
    });
    document.addEventListener('click', (e) => {
        const editar = e.target.closest('[data-nov-editar]');
        if (editar) { novCargarEnFormulario(editar.getAttribute('data-nov-editar')); return; }
        const borrar = e.target.closest('[data-nov-borrar]');
        if (borrar) { novBorrar(borrar.getAttribute('data-nov-borrar')); }
    });
    novedadesConsultar();
    // La tabla de notas la carga quien ABRE el panel de administración: el
    // endpoint es solo para administradores y un usuario normal no debe
    // recibir un 403 en cada arranque.
}
document.addEventListener('DOMContentLoaded', novedadesIniciar);


async function consultasGenerarImagen() {
    const f = fuenteActual();
    /* Cambio 3 (v2.5.12): con «mejorar_imagen» el botón específico ejecuta la
       mejora real (/imagen/mejorar), no el generador de Pollinations. Se
       reutiliza la rama que ya existe en consultasAnalizar: misma operación,
       mismo trato de errores, sin lógica duplicada. */
    if (f === 'mejorar_imagen') {
        const btnM = document.getElementById('boton_generar_imagen');
        if (btnM) { btnM.disabled = true; btnM.dataset.prev = btnM.textContent; btnM.textContent = _t('est_mejorando'); }
        try { await consultasAnalizar(); }
        finally {
            if (btnM) { btnM.disabled = false; btnM.textContent = btnM.dataset.prev || _t('mejorar_imagen_btn'); }
        }
        return;
    }
    const instruccion = (document.getElementById('instruccion')?.value || '').trim();
    if (!instruccion) {
        mostrarEnResultado(`<p>${_t('con_instruccion_necesaria')}</p>`, false);
        return;
    }
    if (f === 'imagen_a_imagen' && !imagenCargada) {
        mostrarEnResultado('<p>' + escapeHtml(_t('msg_carga_imagen_transf')) + '</p>', false); return;
    }
    marcarResultado(_t('consultas_generador'));
    const btn = document.getElementById('boton_generar_imagen');
    if (btn) { btn.disabled = true; btn.textContent = _t('est_generando'); }
    try {
        const cuerpo = { prompt: instruccion, ancho: 768, alto: 768 };
        if (f === 'imagen_a_imagen' && imagenCargada) cuerpo.imagen_b64 = imagenCargada.b64;
        const r = await fetch(`${API_BASE}/imagen/generar`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(cuerpo)
        });
        const d = await r.json();
        if (btn) { btn.disabled = false; btn.textContent = _t('btn_generar_imagen'); }
        if (d.error) { mostrarEnResultado(`<p style="color:var(--terracota);">${escapeHtml(d.error)}</p>`, false); return; }
        const x = d.data;
        const notaPrompt = x.nota_prompt ? `\n<small style="color:var(--texto-secundario);">📝 ${escapeHtml(x.nota_prompt)}</small>` : '';
        mostrarEnResultado(`
<strong>Imagen generada:</strong> ${escapeHtml(x.imagen)} · <strong>modelo:</strong> ${escapeHtml(x.modelo)}
<strong>Tipo:</strong> ${escapeHtml(x.tipo)}${notaPrompt}
<img src="${x.url}" alt="Imagen generada" style="margin-top:10px;max-width:100%;border-radius:8px;">`, false);
        ultimoResultadoImagen = `${API_BASE}${x.url}`;
        actualizarZonaExportarConsultas();
    } catch (e) {
        if (btn) { btn.disabled = false; btn.textContent = _t('btn_generar_imagen'); }
        mostrarEnResultado('<p style="color:var(--terracota);">Sin conexión con el generador (requiere internet).</p>', false);
    }
}
window.consultasGenerarImagen = consultasGenerarImagen;

/* ------------------------------------------------------------------ */
/* 12. Admin — configuración persistente                               */
/* ------------------------------------------------------------------ */
const NOMBRES_PESTANAS = ['📄 Documento', '📊 Editorial', '📚 Literario', '🔧 Corrección', '🌐 Traducciones', '🤖 Análisis IA', '💬 Consultas IA'];

function actualizarPestanas() {
    const CLAVES = ['documento', 'editorial', 'literario', 'correccion', 'traducciones', 'ia', 'consultas', 'escritor'];
    estadoApp.config.pestañas.forEach((p, i) => {
        const clave = CLAVES[i];
        const panelId = `panel-${clave}`;
        const panelElement = document.getElementById(panelId);
        if (!panelElement) return;
        // Documento (i=0) es la vista base: configs antiguas que la tuvieran
        // desactivada se autorreparan aquí, sin tocar el resto de pestañas.
        const activa = i === 0 ? true : p.activo;
        // el botón de navegación refleja el estado de la pestaña (como en
        // DetectStudio, donde la pestaña desaparece de la barra)
        const navBtn = $$('.nav-btn').find(b => b.dataset.panel === clave);
        if (navBtn) navBtn.style.display = activa ? '' : 'none';
        if (activa) {
            panelElement.classList.remove('disabled');
        } else {
            panelElement.classList.add('disabled');
            // El panel desactivado NO puede conservar «active»: al volver a
            // activarlo desde Admin se mostraría junto al panel en uso (dos
            // paneles y dos botones activos a la vez, defecto real
            // reproducido). Se limpia su estado y el de su botón, y la vista
            // vuelve a Documento también en la config persistida (si no,
            // tras recargar restaurarPanel «abriría» el panel desactivado y
            // quedaría una pantalla en blanco).
            if (panelElement.classList.contains('active') && panelId !== 'panel-documento') {
                panelElement.classList.remove('active');
                navBtn?.classList.remove('active');
                document.getElementById('panel-documento')?.classList.add('active');
                $$('.nav-btn').find(b => b.dataset.panel === 'documento')?.classList.add('active');
                estadoApp.panelActual = 'documento';
                estadoApp.config.panelActual = 'documento';
                guardarConfig();
            } else if (estadoApp.config.panelActual === clave) {
                // Al arrancar con una config que apunta a esta pestaña
                // apagada: se corrige ANTES de restaurarPanel para que la
                // vista vuelva a Documento en lugar de ocultarlo todo.
                estadoApp.panelActual = 'documento';
                estadoApp.config.panelActual = 'documento';
                guardarConfig();
            }
        }
    });
}

/* --- Admin como ventana superpuesta (modal) ---
   El panel sale del flujo del grid (position:fixed en CSS) y se abre SOBRE la
   vista actual con un fondo oscuro. Cierre centralizado en cerrarAdmin() para
   que todos los caminos (×, Esc, clic fuera, Guardar) dejen el mismo estado. */
let adminFocoPrevio = null;

function fondoAdmin() {
    let fondo = document.getElementById('admin-fondo');
    if (!fondo) {
        fondo = document.createElement('div');
        fondo.id = 'admin-fondo';
        fondo.addEventListener('click', cerrarAdmin);   // clic fuera de la ventana
        document.body.appendChild(fondo);
    }
    return fondo;
}

function cerrarAdmin() {
    const modal = document.getElementById('panel-admin');
    if (modal) modal.style.display = 'none';
    const fondo = document.getElementById('admin-fondo');
    if (fondo) fondo.style.display = 'none';
    if (adminFocoPrevio?.focus) adminFocoPrevio.focus();  // devolver el foco
    adminFocoPrevio = null;
}

/* ------------------------------------------------------------------ */
/* 7z. Correo a los usuarios (v3.20.9, encargo CORREO-ADMIN-001)        */
/*                                                                    */
/* Un botón en Administración abre un cuadro flotante para avisar de   */
/* novedades, errores o caídas y reinicios programados. Todo sale en   */
/* CCO; el nombre del destinatario lo resuelve el servidor con los     */
/* datos de la cuenta (aquí NUNCA se escribe a mano); las horas del    */
/* reinicio sí se rellenan aquí. El pie lleva el enlace de baja.       */
/* ------------------------------------------------------------------ */
let correoDatos = null;        /* lo que da /api/admin/correo/redaccion */

const _correoValor = id => (document.getElementById(id) || {}).value || '';

async function correoCargar() {
    const r = await apiFetch('/api/admin/correo/redaccion');
    correoDatos = (r && r.ok) ? r : null;
    correoPintarPanel();
    return correoDatos;
}

function correoPintarPanel() {
    /* Resumen en el propio panel: si el correo está configurado y quién
       está de baja (para no llevarse sorpresas al redactar). */
    const smtp = (correoDatos && correoDatos.smtp) || {};
    const est = document.getElementById('correo-smtp-estado');
    if (est) est.textContent = smtp.activo ? _t('cor_smtp_estado')
                                           : _t('cor_smtp_apagado');
    const bajas = document.getElementById('correo-bajas-resumen');
    const lista = (correoDatos && correoDatos.bajas) || [];
    if (bajas) {
        bajas.textContent = lista.length
            ? _t('cor_omitidos', { lista: lista.join(', ') }) : '';
    }
}

async function correoAbrir() {
    const caja = document.getElementById('correo-aviso');
    if (!caja) return;
    if (!correoDatos) await correoCargar();
    if (!correoDatos) {
        const est = document.getElementById('correo-estado');
        if (est) { est.textContent = _t('adm_error_generico'); est.className = 'correo-estado correo-error'; }
        return;
    }
    /* v3.20.10: el cuadro se abre en el idioma ACTIVO de la interfaz (antes
       lo hacía siempre en español, aunque la app estuviera en catalán o
       inglés: medido en producción por el propietario). */
    const selIdioma = document.getElementById('correo-idioma');
    if (selIdioma) {
        const activo = (window.i18n && window.i18n.idioma()) || 'es';
        selIdioma.value = ['es', 'ca', 'en'].indexOf(activo) >= 0 ? activo : 'es';
    }
    correoPintarDestinatarios();
    correoPintarBajas();
    correoAplicarPlantilla();
    const previa = document.getElementById('correo-previa');
    if (previa) previa.hidden = true;
    caja.hidden = false;
    document.getElementById('correo-idioma')?.focus?.();
}

function correoCerrar() {
    const caja = document.getElementById('correo-aviso');
    if (caja) caja.hidden = true;
}

/* Destinatarios: uno, varios o todos. Siempre en CCO lo decide el
   servidor; aquí solo se elige A QUIÉN se escribe. */
function correoPintarDestinatarios() {
    /* v3.20.11 · Lista simple de cuentas. Quien está de baja NO se marca aquí:
       salía entre los demás con una nota entre paréntesis y se leía como un
       destinatario más (confusión del propietario). Las bajas tienen su propia
       sección abajo, donde además se reactivan. */
    const lista = document.getElementById('correo-lista');
    if (!lista || !correoDatos) return;
    const fila = u => {
        const sinCorreo = !u.email;
        return '<label class="' + (sinCorreo ? 'correo-sin' : '') + '">' +
               '<input type="checkbox" value="' + escapeHtml(u.usuario) + '"' +
               (sinCorreo ? ' data-sincorreo="1" disabled' : '') + '>' +
               '<span>' + escapeHtml(u.usuario) +
               (u.email ? ' <code>' + escapeHtml(u.email) + '</code>'
                        : ' <em>' + escapeHtml(_t('cor_sin_correo')) + '</em>') +
               '</span></label>';
    };
    lista.innerHTML = (correoDatos.usuarios || []).map(fila).join('');
    correoAjustarRadios();
}

function correoAjustarRadios() {
    const modo = (document.querySelector('input[name="correo-destino"]:checked')
                  || {}).value || 'uno';
    const casillas = [...document.querySelectorAll('#correo-lista input')];
    if (modo === 'todos') {
        casillas.forEach(c => { c.checked = !c.disabled; c.disabled = true; });
    } else {
        let primera = true;
        casillas.forEach(c => {
            c.disabled = c.hasAttribute('data-sincorreo');
            if (c.disabled) { c.checked = false; return; }
            if (modo === 'uno' && c.checked) {
                c.checked = primera;      // «a uno»: se queda la primera
                primera = false;
            }
        });
    }
    const ayuda = document.getElementById('correo-dest-ayuda');
    if (ayuda) ayuda.textContent = modo === 'uno' ? _t('cor_dest_ayuda') : '';
}

function correoElegidos() {
    const modo = (document.querySelector('input[name="correo-destino"]:checked')
                  || {}).value || 'uno';
    const casillas = [...document.querySelectorAll('#correo-lista input')];
    if (modo === 'todos') {
        return (correoDatos.usuarios || []).filter(u => u.email)
            .map(u => u.usuario);
    }
    return casillas.filter(c => c.checked && !c.disabled).map(c => c.value);
}

/* Plantillas: el idioma y el tipo de aviso rellenan asunto y cuerpo.
   «Asunto libre» deja lo que el administrador haya escrito. */
function correoAplicarPlantilla() {
    if (!correoDatos) return;
    const idioma = _correoValor('correo-idioma') || 'es';
    const cat = _correoValor('correo-categoria');
    const horas = document.getElementById('correo-horas');
    if (horas) horas.hidden = cat !== 'reinicio';
    if (cat === 'libre') return;
    const asunto = (correoDatos.asuntos[idioma] || {})[cat] || '';
    let cuerpo = (correoDatos.plantillas[idioma] || {})[cat] || '';
    /* v3.20.14 · La plantilla de «Novetats» se alimenta de las novedades
       REALES de la versión en curso (encargo del propietario): si las hay, se
       sustituyen los dos huecos por las viñetas reales; si no, se queda la
       plantilla editable de siempre. */
    if (cat === 'novedades' && correoDatos.novedades) {
        const puntos = correoDatos.novedades.puntos || [];
        if (puntos.length) {
            const reales = puntos.map(p => '• ' + p);
            /* Los dos huecos de la plantilla («• [Nombre de la función]: […]»)
               llevan corchetes DENTRO del texto: una expresión regular se
               atraganta. Se sustituyen línea a línea: cada línea que empieza
               por «• [» es un hueco y se cambia por la viñeta real. */
            const lineas = cuerpo.split('\n');
            let hecha = 0;
            for (let i = 0; i < lineas.length && hecha < reales.length; i++) {
                if (lineas[i].trim().startsWith('• [')) {
                    lineas[i] = reales[hecha];
                    hecha++;
                }
            }
            cuerpo = lineas.join('\n');
        }
    }
    const a = document.getElementById('correo-asunto');
    const c = document.getElementById('correo-cuerpo');
    if (a) a.value = asunto;
    if (c) c.value = cuerpo;
    correoAvisarPendientes();
}

/* Lo único que puede quedar sin rellenar son las horas: el nombre lo pone
   el servidor. Se avisa ANTES de enviar, no después. */
function correoAvisarPendientes() {
    const aviso = document.getElementById('correo-pendientes');
    if (!aviso) return;
    const cuerpo = _correoValor('correo-cuerpo');
    const faltan = [];
    if (cuerpo.indexOf('{hora_inicio}') >= 0 && !_correoValor('correo-hora-inicio')) {
        faltan.push(_t('cor_hora_inicio').replace(':', ''));
    }
    if (cuerpo.indexOf('{hora_fin}') >= 0 && !_correoValor('correo-hora-fin')) {
        faltan.push(_t('cor_hora_fin').replace(':', ''));
    }
    if (cuerpo.indexOf('{zona}') >= 0 && !_correoValor('correo-zona')) {
        faltan.push(_t('cor_zona').replace(':', ''));
    }
    aviso.textContent = faltan.length
        ? _t('cor_pendientes', { lista: faltan.join(', ') }) : '';
}

/* v3.20.19 · Vista previa REAL: el correo tal y como lo recibirá el usuario.

   Patrón tomado de SoundDS (revisado en el proyecto del propietario): un panel
   flotante DELANTE del de redactar, y el correo dentro de un `iframe` con
   «sandbox» para que el estilo del correo no toque la aplicación. Lo compone el
   servidor con el MISMO código que el envío real, así que lo que se ve es lo
   que se manda; y si se cambia algo, se vuelve a pedir y se ve reflejado.
*/
let correoPreviaAbierta = false;

async function correoPreviaRender(mostrarAviso) {
    if (!correoDatos || !correoPreviaAbierta) return;
    const marco = document.getElementById('correo-previa-marco');
    const aviso = document.getElementById('correo-previa-aviso');
    if (!marco) return;
    correoAvisarPendientes();
    const pend = document.getElementById('correo-pendientes');
    if (pend && pend.textContent && mostrarAviso && aviso) {
        aviso.textContent = pend.textContent;      // avisa, pero no bloquea
    }
    const marcados = [...document.querySelectorAll('#correo-lista input')]
        .filter(c => c.checked).map(c => c.value);
    const cuerpo = {
        destinatarios: marcados,
        asunto: (document.getElementById('correo-asunto') || {}).value || '',
        cuerpo: (document.getElementById('correo-cuerpo') || {}).value || '',
        idioma: (document.getElementById('correo-idioma') || {}).value || 'es',
        hora_inicio: (document.getElementById('correo-hora-inicio') || {}).value || '',
        hora_fin: (document.getElementById('correo-hora-fin') || {}).value || '',
        zona: (document.getElementById('correo-zona') || {}).value || '',
        base: (correoDatos && correoDatos.base) || ''
    };
    try {
        const r = await apiFetch('/api/admin/correo/previa',
                                 { method: 'POST', body: JSON.stringify(cuerpo) });
        if (!r || !r.ok) {
            if (aviso) aviso.textContent = (r && r.error) || _t('cor_previa_error');
            return;
        }
        if (aviso) aviso.textContent = '';
        if (marco.srcdoc !== r.html) marco.srcdoc = r.html || '';
        const nota = document.getElementById('correo-previa-nota');
        if (nota) {
            nota.textContent = _t('cor_previa_nota', {
                idioma: r.idioma, para: r.para || _t('cor_dest_usuarios') });
        }
    } catch (e) {
        if (aviso) aviso.textContent = _t('cor_previa_error');
    }
}

async function correoPrevia() {
    correoAvisarPendientes();
    const modal = document.getElementById('correo-modal-previa');
    if (!modal) return;
    correoPreviaAbierta = true;
    modal.hidden = false;
    await correoPreviaRender(true);
}

function correoPreviaCerrar() {
    correoPreviaAbierta = false;
    const modal = document.getElementById('correo-modal-previa');
    if (modal) modal.hidden = true;
    const marco = document.getElementById('correo-previa-marco');
    if (marco) marco.srcdoc = '';
}

function correoPintarBajas() {
    const ul = document.getElementById('correo-bajas-lista');
    const vacia = document.getElementById('correo-bajas-vacia');
    if (!ul || !correoDatos) return;
    const bajas = correoDatos.bajas || [];
    if (vacia) vacia.hidden = bajas.length > 0;
    ul.innerHTML = bajas.map(u =>
        '<li><span>' + escapeHtml(u) + '</span>' +
        '<button type="button" class="accion-secundaria correo-reactivar" ' +
        'data-correo-reactivar="' + escapeHtml(u) + '">' +
        escapeHtml(_t('cor_reactivar')) + '</button></li>').join('');
}

async function correoReactivar(usuario) {
    const r = await apiFetch('/api/admin/correo/reactivar', {
        method: 'POST', body: JSON.stringify({ usuario }),
    });
    const est = document.getElementById('correo-estado');
    if (!r || !r.ok) {
        if (est) { est.textContent = (r && r.error) || _t('adm_error_generico');
                   est.className = 'correo-estado correo-error'; }
        return;
    }
    correoDatos.bajas = (correoDatos.bajas || []).filter(u => u !== usuario);
    correoPintarBajas();
    correoPintarPanel();
    if (est) { est.textContent = _t('cor_bajas_ninguna');
               est.className = 'correo-estado correo-bien'; }
}

async function correoEnviar() {
    const est = document.getElementById('correo-estado');
    const usuarios = correoElegidos();
    if (!usuarios.length) {
        if (est) { est.textContent = _t('cor_dest_ayuda');
                   est.className = 'correo-estado correo-error'; }
        return;
    }
    correoAvisarPendientes();
    const pend = document.getElementById('correo-pendientes');
    if (pend && pend.textContent) {
        if (est) { est.textContent = pend.textContent;
                   est.className = 'correo-estado correo-error'; }
        return;
    }
    const cuerpo = {
        destinatarios: usuarios,
        idioma: _correoValor('correo-idioma') || 'es',
        asunto: _correoValor('correo-asunto').trim(),
        cuerpo: _correoValor('correo-cuerpo'),
        hora_inicio: _correoValor('correo-hora-inicio'),
        hora_fin: _correoValor('correo-hora-fin'),
        zona: _correoValor('correo-zona'),
    };
    if (!cuerpo.asunto || !cuerpo.cuerpo.trim()) {
        if (est) { est.textContent = _t('adm_error_generico');
                   est.className = 'correo-estado correo-error'; }
        return;
    }
    const boton = document.getElementById('correo-enviar');
    if (boton) boton.disabled = true;
    if (est) { est.textContent = _t('cor_enviando');
               est.className = 'correo-estado'; }
    const r = await apiFetch('/api/admin/correo/enviar', {
        method: 'POST', body: JSON.stringify(cuerpo),
    });
    if (boton) boton.disabled = false;
    if (!r || !r.ok) {
        if (est) { est.textContent = (r && r.error) || _t('cor_smtp_off');
                   est.className = 'correo-estado correo-error'; }
        return;
    }
    let msg = _t('cor_enviado_ok', { n: r.enviados });
    if (r.omitidos && r.omitidos.length) {
        msg += ' ' + _t('cor_omitidos', { lista: r.omitidos.join(', ') });
    }
    if (r.sin_correo && r.sin_correo.length) {
        msg += ' ' + _t('cor_sin_correo_aviso', { lista: r.sin_correo.join(', ') });
    }
    if (r.fallidos && r.fallidos.length) {
        msg += ' ' + _t('cor_fallidos', {
            lista: r.fallidos.map(f => f.usuario).join(', ') });
    }
    if (est) { est.textContent = msg; est.className = 'correo-estado correo-bien'; }
    correoDatos.bajas = (correoDatos.bajas || []);
    correoCargar();
}

function abrirAdmin() {
    const modal = document.getElementById('panel-admin');
    if (!modal) return;
    // v3.20.6: la tabla de novedades se rellena al abrir el panel.
    novCargar();
    // v3.20.9: estado del correo y bajas, al abrir el panel.
    correoCargar();
    novLimpiarFormulario();
    // El idioma que se muestra es el que está ACTIVO (i18n.js), no el guardado:
    // si otro dispositivo o la preferencia del navegador dicen otro, el selector
    // debe reflejar lo que el usuario está viendo.
    $('#config-idioma').value = (window.i18n && window.i18n.idioma())
        || estadoApp.config.idioma || 'es';
    estadoApp.config.idioma = $('#config-idioma').value;
    /* v2.5.17: el cambio de idioma se aplica AL SELECCIONAR, no al pulsar
       «Guardar configuración» (comportamiento de referencia: el combo de
       DetectStudio actúa con currentTextChanged). Guardar solo persiste la
       preferencia; i18n.cambiar ya la guarda en localStorage. */
    const selIdiomaAdmin = document.getElementById('config-idioma');
    if (selIdiomaAdmin && !selIdiomaAdmin.dataset.eventoInmediato) {
        selIdiomaAdmin.dataset.eventoInmediato = '1';
        selIdiomaAdmin.addEventListener('change', () => {
            if (window.i18n) window.i18n.cambiar(selIdiomaAdmin.value);
        });
    }
    $('#config-groq-activo').checked = estadoApp.config.proveedoresIA.groq.activo;
    $('#config-groq-modelo').value = estadoApp.config.proveedoresIA.groq.modelo;
    estadoApp.config.pestañas.forEach((p, i) => {
        const cb = document.getElementById(`pestaña-${i}`);
        if (!cb) return;
        if (i === 0) {
            // Documento es la vista base: no desactivable desde Admin
            cb.checked = true;
            cb.disabled = true;
            cb.title = _t('doc_panel_base');
        } else {
            cb.checked = p.activo;
            cb.disabled = false;
            cb.title = '';
        }
    });
    adminFocoPrevio = document.activeElement;
    fondoAdmin().style.display = 'block';
    modal.style.display = 'block';
    modal.querySelector('#admin-cerrar')?.focus?.();      // foco dentro de la ventana
    // Nota bajo el selector de idioma (v2.5.16): la interfaz ya está en los
    // tres idiomas, así que la nota dice lo que hay, no lo que falta.
    const selIdioma = document.getElementById('config-idioma');
    let notaIdioma = document.getElementById('nota-idioma-interfaz');
    if (selIdioma && !notaIdioma) {
        notaIdioma = document.createElement('p');
        notaIdioma.id = 'nota-idioma-interfaz';
        notaIdioma.style.cssText = 'font-size:12px;color:var(--texto-secundario);margin:4px 0 0;';
        notaIdioma.setAttribute('data-i18n', 'admin_nota_idioma');
        notaIdioma.textContent = window.i18n ? window.i18n.t('admin_nota_idioma')
            : 'La interfaz está disponible en español, catalán e inglés.';
        selIdioma.parentNode.insertBefore(notaIdioma, selIdioma.nextSibling);
    }
    apiFetch('/config-ia').then(r => {
        const estado = document.getElementById('ia-estado');
        if (r && r.data && estado) {
            const groqOk = r.data.groq_disponible;
            estado.innerHTML =
            `<p>${_t('ia_motor_local')}: ${semBadge('ok', _t('activo'))}
                ${groqOk ? ` · ${_t('ia_groq_real')}: ${semBadge('ok', _t('disponible'))}`
                         : ` · ${_t('ia_groq_real')}: ${semBadge('alerta', _t('srv_no_config'))}`}
                · ${_t('ia_traduccion')}: <strong>MyMemory</strong></p>`;
        }
    });
    cargarEstadoStirling();
    cargarEstadoNovedades();
    /* v3.20.0: Administración de IA (3 apartados reales) */
    cargarIATiempoReal();
    cargarControlIA();
    cargarClavesIA();
}

/* ── v3.20.0 · 1) IA EN TIEMPO REAL ─────────────────────────────────────
   Pinta el estado real que devuelve el servidor: router propio, cadena,
   Groq, NVIDIA, motores locales, imagen, OCR y Stirling. Sin secretos. */
async function cargarIATiempoReal() {
    const caja = document.getElementById('ia-tiempo-real');
    const aviso = document.getElementById('ia-real-aviso');
    if (!caja) return;
    if (aviso) aviso.textContent = _t('stir_probando');
    const r = await apiFetch('/api/admin/ia/estado');
    if (!r || !r.freellmapi) {
        caja.innerHTML = semBadge('error', _t('stir_no_consulta'));
        if (aviso) aviso.textContent = '—';
        return;
    }
    const ok = v => semBadge('ok', _t('activo'));
    const no = v => semBadge('alerta', _t('stir_desactivado'));
    const flm = r.freellmapi;
    const cad = r.cadena || {};
    const filas = [];
    filas.push(`<p><strong>FreeLLMAPI propio</strong>: ${flm.disponible ? ok() : no()}`
        + ` · ${escapeHtml(flm.url || '')}${flm.loopback ? ' · loopback ✓' : ''}`
        + (flm.modelos != null
            ? ` · ${_t('admin_ia_gest_modelos')}: ${flm.modelos} · ${_t('admin_ia_gest_plataformas')}: ${flm.plataformas}`
            : '')
        + ` · ping ${((flm.ping || {}).ms != null) ? (flm.ping.ms + ' ms') : '—'}</p>`);
    if (cad.orden) {
        filas.push(`<p><strong>${_t('admin_ia_ctrl_cadena')}</strong>: ${escapeHtml(cad.orden.join(' → '))}`
            + ` <span style="color:var(--texto-secundario);">(${_t('admin_ia_real_intenta')}: ${escapeHtml((cad.intenta || []).join(' → '))})</span></p>`);
    }
    filas.push(`<p><strong>Groq</strong>: ${r.groq && r.groq.clave ? (r.groq.disponible ? ok() : no()) : _t('srv_no_config')}</p>`);
    filas.push(`<p><strong>NVIDIA</strong>: ${r.nvidia && r.nvidia.disponible ? ok() : _t('srv_no_config')}</p>`);
    const loc = r.locales || {};
    filas.push(`<p><strong>${_t('admin_ia_real_locales')}</strong>: `
        + `${loc.asistente ? 'asistente ✓' : ''} ${loc.estilometrico ? '· estilométrico ✓' : ''} `
        + `${loc.traduccion ? '· MyMemory ✓' : ''}</p>`);
    if (r.imagen) filas.push(`<p><strong>${_t('admin_ia_real_imagen')}</strong>: ${escapeHtml(r.imagen.texto_a_imagen || '—')} ·0 €</p>`);
    if (r.ocr) filas.push(`<p><strong>OCR</strong>: ${r.ocr.tesseract ? 'tesseract ✓' : _t('srv_no_config')}</p>`);
    caja.innerHTML = filas.join('');
    if (aviso) aviso.textContent = '✅ ' + new Date().toLocaleTimeString();
}

/* ── v3.20.0 · 2) CONTROL DE IA ────────────────────────────────────────
   Interrupciones reales (checkboxes + orden de la cadena con botones). */
let cadenaIA = ['freellmapi', 'groq', 'local'];

function _pintarCadena() {
    const caja = document.getElementById('ia-cadena-lista');
    if (!caja) return;
    const nombres = { freellmapi: 'FreeLLMAPI', groq: 'Groq', local: 'Local',
                      freeinference: 'FreeInference', runcomputer: 'Runcomputer' };
    const traducido = { freellmapi: 'admin_ia_ctrl_op_flm', groq: 'admin_ia_ctrl_op_groq',
                        local: 'admin_ia_ctrl_op_local',
                        freeinference: 'admin_ia_ctrl_op_freeinference',
                        runcomputer: 'admin_ia_ctrl_op_runcomputer' };
    caja.innerHTML = '';
    cadenaIA.forEach((p, i) => {
        const fila = document.createElement('div');
        fila.style.cssText = 'display:flex;gap:8px;align-items:center;border:1px solid var(--borde-campo);'
            + 'border-radius:6px;padding:6px 10px;';
        const etiq = document.createElement('span');
        etiq.style.cssText = 'flex:1;font-size:13.5px;';
        const trad = _t(traducido[p] || p);
        etiq.textContent = `${i + 1}. ${(trad && trad[0] !== '[') ? trad : nombres[p]}`;
        fila.appendChild(etiq);
        if (p === 'local') {
            // «local» es el suelo garantizado: sin botones de mover. No hay
            // control que pueda dejar la aplicación sin ningún proveedor.
            const nota = document.createElement('span');
            nota.style.cssText = 'font-size:11.5px;color:var(--texto-secundario);';
            nota.textContent = _t('admin_ia_ctrl_local_suelo');
            fila.appendChild(nota);
            caja.appendChild(fila);
            return;
        }
        const arriba = document.createElement('button');
        arriba.type = 'button'; arriba.className = 'accion-secundaria';
        arriba.setAttribute('data-i18n-title', 'admin_ia_ctrl_arriba');
        arriba.title = _t('admin_ia_ctrl_arriba'); arriba.textContent = '▲';
        arriba.disabled = i === 0;
        arriba.addEventListener('click', () => {
            [cadenaIA[i - 1], cadenaIA[i]] = [cadenaIA[i], cadenaIA[i - 1]];
            _pintarCadena();
        });
        const abajo = document.createElement('button');
        abajo.type = 'button'; abajo.className = 'accion-secundaria';
        abajo.setAttribute('data-i18n-title', 'admin_ia_ctrl_abajo');
        abajo.title = _t('admin_ia_ctrl_abajo'); abajo.textContent = '▼';
        abajo.disabled = i === cadenaIA.length - 1;
        abajo.addEventListener('click', () => {
            [cadenaIA[i + 1], cadenaIA[i]] = [cadenaIA[i], cadenaIA[i + 1]];
            _pintarCadena();
        });
        fila.appendChild(arriba);
        fila.appendChild(abajo);
        caja.appendChild(fila);
    });
}

async function cargarControlIA() {
    const r = await apiFetch('/api/admin/ia/control');
    if (!r || !r.control) {
        const linea = document.getElementById('ia-ctrl-estado');
        if (linea) linea.textContent = _t('stir_no_consulta');
        return;
    }
    const c = r.control;
    const cbFlm = document.getElementById('config-flm-activo');
    const cbGroq = document.getElementById('config-groq-ia-activo');
    const modelo = document.getElementById('config-flm-modelo');
    if (cbFlm) cbFlm.checked = !!(c.freellmapi && c.freellmapi.activo);
    if (cbGroq) cbGroq.checked = !!(c.groq && c.groq.activo);
    if (modelo && !modelo.dataset.tocado) modelo.value = (c.freellmapi && c.freellmapi.modelo) || '';
    if (Array.isArray(c.orden)) cadenaIA = c.orden;
    _pintarCadena();
}

on('btn-ia-ctrl-guardar', 'click', async () => {
    const linea = document.getElementById('ia-ctrl-estado');
    const btn = document.getElementById('btn-ia-ctrl-guardar');
    if (btn && btn.dataset.guardando === '1') return;
    if (btn) { btn.dataset.guardando = '1'; btn.disabled = true; }
    if (linea) linea.textContent = _t('stir_probando');
    try {
        const cuerpo = {
            flm_activo: !!document.getElementById('config-flm-activo')?.checked,
            groq_activo: !!document.getElementById('config-groq-ia-activo')?.checked,
            flm_modelo: (document.getElementById('config-flm-modelo')?.value || '').trim(),
            ia_cadena: cadenaIA.slice()
        };
        const r = await apiFetch('/api/admin/ia/control',
            { method: 'POST', body: JSON.stringify(cuerpo) });
        if (!r || !r.ok) {
            if (linea) linea.textContent = _t('config_error_servidor',
                { error: (r && r.error) || _t('error_sin_respuesta') });
            return;
        }
        if (r.control && Array.isArray(r.control.orden)) cadenaIA = r.control.orden;
        _pintarCadena();
        if (linea) linea.textContent = '✅ ' + _t('admin_ia_ctrl_guardado');
    } finally {
        if (btn) { btn.dataset.guardando = '0'; btn.disabled = false; }
    }
});

/* ── v3.20.0 · 3) GESTIÓN DE IA ────────────────────────────────────────
   Catálogo del router, claves enmascaradas y prueba real de chat. */
async function cargarClavesIA() {
    const caja = document.getElementById('ia-claves');
    if (!caja) return;
    const r = await apiFetch('/api/admin/ia/claves');
    if (!r || !r.ok) {
        caja.innerHTML = `<span style="color:var(--texto-secundario);">${_t('admin_ia_gest_sin_claves')}</span>`;
        return;
    }
    const lista = r.claves || [];
    if (!lista.length) {
        caja.innerHTML = `<span style="color:var(--texto-secundario);">${_t('admin_ia_gest_sin_claves')}</span>`;
        return;
    }
    caja.innerHTML = '<p style="margin:2px 0 4px;"><strong>' + _t('admin_ia_gest_claves_titulo') + '</strong></p>';
    lista.forEach(k => {
        const fila = document.createElement('div');
        fila.style.cssText = 'display:flex;gap:8px;align-items:center;font-size:13px;padding:3px 0;';
        const txt = document.createElement('span');
        txt.style.flex = '1';
        txt.textContent = `${k.platform} · ${k.mascara} · ${k.estado}`;
        const btn = document.createElement('button');
        btn.type = 'button'; btn.className = 'accion-secundaria';
        btn.textContent = '🗑 ' + _t('admin_quitar');
        btn.setAttribute('data-i18n-aria', 'admin_quitar');
        btn.addEventListener('click', async () => {
            if (!window.confirm(_t('admin_ia_gest_quitar_confirm'))) return;
            const rr = await apiFetch('/api/admin/ia/claves/' + encodeURIComponent(k.id),
                { method: 'DELETE' });
            if (rr && rr.ok !== false) cargarClavesIA();
        });
        fila.appendChild(txt);
        fila.appendChild(btn);
        caja.appendChild(fila);
    });
}

on('btn-ia-claves-annadir', 'click', async () => {
    const aviso = document.getElementById('ia-gest-aviso');
    const sel = document.getElementById('ia-clave-plataforma');
    const prov = document.getElementById('ia-clave-proveedor');
    const valor = document.getElementById('ia-clave-valor');
    if (!sel || !valor) return;
    const cuerpo = { plataforma: sel.value };
    if (sel.value === 'otro') {
        cuerpo.plataforma = 'personalizada';   // nombre que espera el backend
        cuerpo.proveedor = (prov && prov.value || '').trim();
    }
    cuerpo.clave = (valor.value || '').trim();
    if (!cuerpo.clave) {
        if (aviso) aviso.textContent = '⚠️ ' + _t('admin_ia_gest_clave_requerida');
        return;
    }
    if (aviso) aviso.textContent = _t('stir_probando');
    const r = await apiFetch('/api/admin/ia/claves', { method: 'POST', body: JSON.stringify(cuerpo) });
    if (r && r.ok) {
        if (aviso) aviso.textContent = '✅ ' + _t('admin_ia_gest_clave_guardada')
            + (r.mascara ? ' · ' + r.mascara : '');
        valor.value = '';
        cargarClavesIA();
    } else {
        if (aviso) aviso.textContent = '⚠️ ' + ((r && r.error) || _t('error_sin_respuesta'));
    }
});

on('ia-clave-plataforma', 'change', (e) => {
    const prov = document.getElementById('ia-clave-proveedor');
    if (prov) prov.style.display = (e.target.value === 'otro') ? '' : 'none';
});

on('btn-ia-catalogo', 'click', async () => {
    const caja = document.getElementById('ia-catalogo');
    const aviso = document.getElementById('ia-gest-aviso');
    if (!caja) return;
    caja.innerHTML = `<span style="color:var(--texto-secundario);">${_t('stir_probando')}</span>`;
    const r = await apiFetch('/api/admin/ia/catalogo');
    if (!r || !r.ok) {
        caja.innerHTML = `<span style="color:var(--terracota);">⚠️ ${_t('admin_ia_gest_sin_catalogo')}`
            + `${r && r.error ? ': ' + escapeHtml(r.error) : ''}</span>`;
        return;
    }
    const filas = [`<p style="margin:2px 0 6px;"><strong>${_t('admin_ia_gest_modelos')}:</strong> ${r.modelos_total}`
        + ` · <strong>${_t('admin_ia_gest_plataformas')}:</strong> ${(r.plataformas || []).length}</p>`];
    (r.plataformas || []).slice(0, 50).forEach(p => {
        filas.push(`<div style="font-size:12.5px;padding:2px 0;">`
            + `${p.con_clave ? '🔑' : '·'} ${escapeHtml(p.plataforma)} — ${p.habilitados}/${p.modelos} `
            + `<span style="color:var(--texto-secundario);">${p.con_clave ? _t('admin_ia_gest_con_clave') : ''}</span></div>`);
    });
    caja.innerHTML = filas.join('');
    if (aviso) aviso.textContent = '✅ ' + _t('admin_ia_gest_catalogo') + ' · ' + new Date().toLocaleTimeString();
});

on('btn-ia-probar', 'click', async () => {
    const caja = document.getElementById('ia-prueba');
    const aviso = document.getElementById('ia-gest-aviso');
    if (!caja) return;
    caja.style.display = 'block';
    caja.innerHTML = `<span style="color:var(--texto-secundario);">${_t('admin_ia_gest_probando')}</span>`;
    const r = await apiFetch('/api/admin/ia/probar', { method: 'POST', body: '{}' });
    if (r && r.ok) {
        caja.innerHTML = semBadge('ok', _t('admin_ia_gest_prueba_ok'))
            + ` · ${escapeHtml(r.modelo || '')} · ${r.ms} ms<br><em>${escapeHtml((r.texto || '').slice(0, 200))}</em>`;
        if (aviso) aviso.textContent = '✅ ' + new Date().toLocaleTimeString();
    } else {
        caja.innerHTML = semBadge('error', _t('admin_ia_gest_prueba_error'))
            + `${r && r.error ? ': ' + escapeHtml(String(r.error).slice(0, 300)) : ''}`;
        if (aviso) aviso.textContent = '⚠️';
    }
});

/* ── Gestión de IA: proveedores, modelos, pruebas y asignación ──────────
   Todo habla con el router PROPIO de LibraryDS. No se muestra nunca el valor
   de una clave: solo metadatos y la salud que el router declara. */

const IA_COLOR = {
    verde: 'var(--verde-savia)', amarillo: '#c99700', rojo: 'var(--terracota)'
};

async function cargarProveedoresIA() {
    const caja = document.getElementById('ia-proveedores');
    if (!caja) return;
    caja.innerHTML = `<span style="color:var(--texto-secundario);">…</span>`;
    const r = await apiFetch('/api/admin/ia/proveedores');
    if (!r || !r.ok) {
        caja.innerHTML = `<span style="color:var(--texto-secundario);">${_t('admin_ia_gest_prov_sin')}</span>`;
        return;
    }
    const salud = {};
    (r.estado || []).forEach(p => { salud[p.platform] = p; });
    const lista = r.proveedores || [];
    if (!lista.length) {
        caja.innerHTML = `<span style="color:var(--texto-secundario);">${_t('admin_ia_gest_prov_sin')}</span>`;
        return;
    }
    caja.innerHTML = '';
    lista.forEach(p => {
        const s = salud[p.platform];
        const estado = s ? s.estado : (p.configured ? 'amarillo' : 'amarillo');
        const motivo = s ? (s.motivo || '') : '';
        const fila = document.createElement('div');
        fila.style.cssText = 'display:flex;gap:8px;align-items:center;font-size:13px;'
            + 'padding:4px 0;border-bottom:1px solid var(--borde-suave);';
        const punto = document.createElement('span');
        punto.innerHTML = semBadge(semNivel('nivelFuncion',
            estado === 'verde' ? 'ok' : (estado === 'rojo' ? 'error' : 'alerta')),
            estado);
        punto.title = motivo || estado;
        const txt = document.createElement('span');
        txt.style.flex = '1';
        txt.textContent = `${p.platform}${p.name && p.name !== p.platform ? ' · ' + p.name : ''}`
            + ` · ${_t('admin_ia_gest_prov_claves')}: ${p.keyCount || 0}`
            + `${motivo ? ' · ' + motivo : ''}`;
        fila.appendChild(punto);
        fila.appendChild(txt);
        caja.appendChild(fila);
    });
}

async function cargarModelosIA() {
    const caja = document.getElementById('ia-modelos');
    const lista = document.getElementById('ia-modelos-lista');
    if (!caja) return;
    caja.innerHTML = `<span style="color:var(--texto-secundario);">…</span>`;
    const r = await apiFetch('/api/admin/ia/modelos');
    if (!r || !r.ok) {
        caja.innerHTML = `<span style="color:var(--texto-secundario);">${_t('admin_ia_gest_mod_sin')}</span>`;
        return;
    }
    const modelos = r.modelos || [];
    if (lista && !lista.querySelector('option')) {
        // La lista general (texto e imagen) la deja llena; la de visión la
        // afina el selector de funciones.
        filtrarModelosPorFuncion();
    }
    if (lista) {
        lista.innerHTML = '';
        modelos.filter(m => m.enabled).forEach(m => {
            const o = document.createElement('option');
            o.value = m.platform + '/' + m.modelId;
            lista.appendChild(o);
        });
    }
    if (!modelos.length) {
        caja.innerHTML = `<span style="color:var(--texto-secundario);">${_t('admin_ia_gest_mod_sin')}</span>`;
        return;
    }
    caja.innerHTML = '';
    modelos.slice(0, 120).forEach(m => {
        const fila = document.createElement('div');
        fila.style.cssText = 'display:flex;gap:6px;align-items:center;font-size:12.5px;'
            + 'padding:4px 0;border-bottom:1px solid var(--borde-suave);flex-wrap:wrap;';
        const etiquetas = [];
        if (m.supportsVision) etiquetas.push('👁');
        if (m.supportsTools) etiquetas.push('🔧');
        const lim = [];
        if (m.limites && m.limites.rpm) lim.push(`${m.limites.rpm}/min`);
        if (m.limites && m.limites.rpd) lim.push(`${m.limites.rpd}/día`);
        const txt = document.createElement('span');
        txt.style.flex = '1';
        txt.textContent = `${m.platform}/${m.modelId} ${etiquetas.join(' ')}`
            + ` · ${m.enabled ? _t('admin_ia_gest_mod_activo') : _t('admin_ia_gest_mod_inactivo')}`
            + (lim.length ? ` · ${lim.join(', ')}` : '');
        const bAct = document.createElement('button');
        bAct.type = 'button'; bAct.className = 'accion-secundaria';
        bAct.textContent = m.enabled ? '⏸' : '▶';
        bAct.title = _t(m.enabled ? 'admin_ia_gest_mod_desactivar' : 'admin_ia_gest_mod_activar');
        bAct.addEventListener('click', async () => {
            await apiFetch('/api/admin/ia/modelos/' + encodeURIComponent(m.id),
                { method: 'PATCH', body: JSON.stringify({ enabled: !m.enabled }) });
            cargarModelosIA();
        });
        const bProbar = document.createElement('button');
        bProbar.type = 'button'; bProbar.className = 'accion-secundaria';
        bProbar.textContent = '🧪';
        bProbar.title = _t('admin_ia_gest_probar');
        bProbar.addEventListener('click', async () => {
            bProbar.disabled = true;
            bProbar.textContent = '…';
            const rr = await apiFetch('/api/admin/ia/modelos/' + encodeURIComponent(m.id) + '/probar',
                { method: 'POST', body: '{}' });
            bProbar.disabled = false;
            bProbar.textContent = '🧪';
            const aviso = document.getElementById('ia-gest-aviso');
            if (rr && rr.ok) {
                if (aviso) aviso.textContent = '✅ ' + m.modelId;
            } else if (aviso) {
                aviso.textContent = '⚠️ ' + ((rr && rr.error) || '').slice(0, 160);
            }
        });
        fila.appendChild(txt);
        fila.appendChild(bAct);
        fila.appendChild(bProbar);
        caja.appendChild(fila);
    });
}

on('btn-ia-proveedores', 'click', cargarProveedoresIA);
on('btn-ia-modelos', 'click', () => { cargarModelosIA(); cargarFuncionesIA(); });

on('btn-ia-sincronizar', 'click', async () => {
    const aviso = document.getElementById('ia-gest-aviso');
    if (aviso) aviso.textContent = _t('admin_ia_gest_sincronizando');
    const r = await apiFetch('/api/admin/ia/sincronizar', { method: 'POST', body: '{}' });
    if (aviso) {
        aviso.textContent = r && r.ok
            ? '✅ ' + _t('admin_ia_gest_sincronizado')
            : '⚠️ ' + ((r && r.error) || _t('admin_ia_gest_prueba_error')).slice(0, 180);
    }
    if (r && r.ok) cargarModelosIA();
});

on('btn-ia-probar-todos', 'click', async () => {
    const aviso = document.getElementById('ia-gest-aviso');
    if (aviso) aviso.textContent = _t('admin_ia_gest_probando');
    const r = await apiFetch('/api/admin/ia/probar-modelos', { method: 'POST', body: '{}' });
    if (aviso) {
        aviso.textContent = r && r.ok
            ? `✅ ${r.correctos}/${r.total} · ${r.fallos} ${_t('admin_ia_gest_mod_inactivo')}`
            : '⚠️ ' + ((r && r.error) || '').slice(0, 180);
    }
});

/* v3.20.18 · Asignación por ACCIÓN: qué modelo usa cada función de
   LibraryDS, incluida cada acción de Consultas IA. La lista la da el servidor
   y el selector solo ofrece los modelos que valen para cada tarea. */
let FUNCIONES_IA = [];      // [{id, etiqueta, tipo}]
let MODELOS_IA = [];        // catálogo, para filtrar por capacidad

async function cargarFuncionesIA() {
    const sel = document.getElementById('ia-funcion');
    if (!sel) return;
    const r = await apiFetch('/api/admin/ia');
    if (!r || !r.ok) return;
    FUNCIONES_IA = r.funciones || [];
    MODELOS_IA = (r.modelos_vision || []).filter(Boolean);
    if (!FUNCIONES_IA.length) return;      // servidor antiguo: no se toca
    sel.innerHTML = FUNCIONES_IA.map(f =>
        `<option value="${escapeHtml(f.id)}">${_t(f.etiqueta)}</option>`).join('');
    filtrarModelosPorFuncion();
}

/* Solo los modelos que sirven para la tarea elegida (v3.20.18). */
function filtrarModelosPorFuncion() {
    const sel = document.getElementById('ia-funcion');
    const lista = document.getElementById('ia-modelos-lista');
    const tipo = document.getElementById('ia-funcion-tipo');
    if (!sel) return;
    const f = FUNCIONES_IA.find(x => x.id === sel.value);
    if (tipo) {
        tipo.textContent = f && f.tipo === 'vision'
            ? '👁 ' + _t('ia_tipo_vision')
            : f && f.tipo === 'generacion' || f && f.tipo === 'imagen'
                ? '🖼 ' + _t('ia_tipo_imagen')
                : '💬 ' + _t('ia_tipo_texto');
    }
    if (!lista) return;
    if (f && f.tipo === 'vision') {
        // Los que admiten imagen de entrada.
        lista.innerHTML = MODELOS_IA.map(m =>
            `<option value="${escapeHtml(m)}"></option>`).join('');
    }
    // Para el resto, la lista general ya la rellena cargarModelosIA().
}

async function cargarAsignacionIA() {
    const sel = document.getElementById('ia-funcion');
    const campo = document.getElementById('ia-funcion-modelo');
    if (!sel || !campo) return;
    let cfg = {};
    try {
        const r = await apiFetch('/api/admin/ia/control');
        cfg = (r && r.control) || {};
    } catch (e) { cfg = {}; }
    const porFuncion = (cfg.asignacion) || {};
    const actual = porFuncion[sel.value] || cfg.modelo_general || '';
    if (!campo.dataset.tocado) campo.value = actual || '';
    campo.placeholder = actual || _t('admin_ia_gest_asig_modelo_ph');
}

document.getElementById('ia-funcion')?.addEventListener('change', () => {
    filtrarModelosPorFuncion();
    cargarAsignacionIA();
});
document.getElementById('ia-funcion-modelo')?.addEventListener('input', (e) => {
    e.target.dataset.tocado = '1';
});

on('btn-ia-asignar', 'click', async () => {
    const sel = document.getElementById('ia-funcion');
    const campo = document.getElementById('ia-funcion-modelo');
    const aviso = document.getElementById('ia-gest-aviso');
    if (!sel || !campo) return;
    const r = await apiFetch('/api/admin/ia/control', {
        method: 'POST',
        body: JSON.stringify({ asignar: { funcion: sel.value, modelo: campo.value.trim() } })
    });
    if (aviso) {
        aviso.textContent = r && r.ok !== false
            ? '✅ ' + _t('admin_ia_ctrl_guardado')
            : '⚠️ ' + ((r && r.error) || '').slice(0, 180);
    }
    campo.dataset.tocado = '';
});

on('btn-ia-real-actualizar', 'click', cargarIATiempoReal);
document.getElementById('config-flm-modelo')?.addEventListener('input', (e) => {
    e.target.dataset.tocado = '1';
});

/* Fase C (v2.4.0): Stirling PDF vive en el SERVIDOR (config_ia.json), así que
   al abrir Admin se pide su estado real y se rellenan los controles. */
async function cargarEstadoStirling() {
    const campo = document.getElementById('config-stirling-url');
    const cb = document.getElementById('config-stirling-activo');
    const linea = document.getElementById('stirling-estado');
    if (!campo || !cb || !linea) return;
    const r = await apiFetch('/api/admin/stirling');
    if (!r || !r.data) {
            linea.textContent = _t('stir_no_consulta');
            return;
        }
    campo.value = r.data.url || '';
    cb.checked = !!r.data.activo;
    if (r.data.conexion) {
        linea.textContent = (r.data.conexion.ok ? '✅ ' : '⚠️ ') + r.data.conexion.detalle;
    } else {
        linea.textContent = r.data.activo ? _t('stir_sin_comprobar')
                                          : _t('stir_desactivado');
    }
}
/* Novedades (v3.20.0): la duración vive en el servidor (config_ia.json). */
async function cargarEstadoNovedades() {
    const campo = document.getElementById('config-novedades-duracion');
    const linea = document.getElementById('novedades-estado');
    const info = document.getElementById('novedades-info');
    if (!campo) return;
    const r = await apiFetch('/api/admin/novedades');
    if (!r || !r.novedades) { if (linea) linea.textContent = _t('stir_no_consulta'); return; }
    campo.value = r.novedades.duracion;
    if (linea) linea.textContent = '—';
    if (info) info.textContent = _t('admin_novedades_info',
        { n: String(r.novedades.usuarios_avisados) });
}
on('btn-novedades-guardar', 'click', async () => {
    const campo = document.getElementById('config-novedades-duracion');
    const linea = document.getElementById('novedades-estado');
    if (!campo) return;
    if (linea) linea.textContent = _t('stir_probando');
    const r = await apiFetch('/api/admin/novedades', {
        method: 'POST',
        body: JSON.stringify({ duracion: parseInt(campo.value, 10) || 10 })
    });
    if (!r || !r.ok) {
        if (linea) linea.textContent = _t('config_error_servidor',
            { error: (r && r.error) || _t('error_sin_respuesta') });
        return;
    }
    campo.value = r.novedades.duracion;
    if (linea) linea.textContent = '✅ ' + _t('admin_novedades_guardado');
});
on('btn-stirling-probar', 'click', async () => {
    const linea = document.getElementById('stirling-estado');
    if (linea) linea.textContent = _t('stir_probando');
    const r = await apiFetch('/api/admin/stirling/probar', { method: 'POST' });
    if (linea) {
        linea.textContent = (r && r.conexion)
            ? (r.conexion.ok ? '✅ ' : '⚠️ ') + r.conexion.detalle
            : _t('stir_no_probar');
    }
});
on('btn-abrir-admin', 'click', abrirAdmin);

/* Esc cierra la ventana cuando está abierta (accesibilidad de teclado) */
on(document, 'keydown', (e) => {
    if (e.key !== 'Escape') return;
    const modal = document.getElementById('panel-admin');
    if (modal && modal.style.display !== 'none') cerrarAdmin();
});
on('admin-cerrar', 'click', cerrarAdmin);
on('guardar-config', 'click', async () => {
    // El guardado viaja al servidor (Stirling): un segundo clic mientras la
    // petición está en vuelo provocaba dos guardados concurrentes con
    // resultados cruzados (defecto real observado en pruebas). Se serializa.
    const btn = document.getElementById('guardar-config');
    if (btn && btn.dataset.guardando === '1') return;
    if (btn) { btn.dataset.guardando = '1'; btn.disabled = true; btn.textContent = _t('config_guardando'); }
    try {
        estadoApp.config.pestañas = NOMBRES_PESTANAS.map((nombre, i) => {
            // Documento es la vista base: si se desactivara, la app quedaría sin
            // ningún panel visible (y su botón de nav se oculta). Siempre activa.
            if (i === 0) return { nombre, activo: true };
            const cb = document.getElementById(`pestaña-${i}`);
            return { nombre, activo: cb ? cb.checked : true };
        });
        estadoApp.config.idioma = $('#config-idioma').value;
        /* Bloque D (v2.5.16): el selector de Administración cambia el idioma
           de la interfaz AL MOMENTO, sin recargar. La preferencia vive en
           localStorage['ls_idioma'] (capa i18n.js); el campo de configuración
           se mantiene por compatibilidad con lo que ya estaba guardado. */
        if (window.i18n) window.i18n.cambiar(estadoApp.config.idioma);
        estadoApp.config.proveedoresIA.groq.activo = $('#config-groq-activo').checked;
        estadoApp.config.proveedoresIA.groq.modelo = $('#config-groq-modelo').value;
        guardarConfig();
        actualizarPestanas();
        // Stirling PDF vive en el SERVIDOR: se guarda allí (config_ia.json). Si
        // falla, la ventana queda abierta mostrando el motivo (nada silencioso).
        const campo = document.getElementById('config-stirling-url');
        const cbSt = document.getElementById('config-stirling-activo');
        const linea = document.getElementById('stirling-estado');
        if (campo && cbSt) {
            const r = await apiFetch('/api/admin/stirling', {
                method: 'POST',
                body: JSON.stringify({ url: campo.value.trim(), activo: cbSt.checked })
            });
            if (!r || !r.ok) {
                if (linea) linea.textContent = _t('config_error_servidor',
                    { error: (r && r.error) || _t('error_sin_respuesta') });
                return;   // la ventana queda abierta para ver el error
            }
            if (linea) linea.textContent = cbSt.checked ? 'Guardado (activo)' : 'Guardado (desactivado)';
        }
        cerrarAdmin();
    } finally {
        if (btn) {
            btn.dataset.guardando = '0'; btn.disabled = false;
            btn.textContent = _t('btn_guardar_config');
        }
    }
});

/* ------------------------------------------------------------------ */
/* 13. Arranque                                                        */
/* ------------------------------------------------------------------ */
document.addEventListener('DOMContentLoaded', () => {
    estadosVaciosIniciales();   // v2.7.0 Bloque B
    try { inicializarPaleta(); } catch (_) { /* header aún sin botón */ }
    try { inicializarModoLectura(); } catch (_) { /* ribbon sin botón */ }
    try { inicializarGlosario(); } catch (_) { /* panel aún sin montar */ }
    cargarVersion();
    cargarEstado();
    actualizarBotonesAnalisis();   // v2.5.10: ocultos hasta «Preparar análisis»
    /* v3.26.1 · siempre se arranca en la vista Documento, aunque quedara otra
     guardada de una versión anterior. */
    delete estadoApp.config.vista;
    aplicarVista('documento');
    inicializarNavegacion();
    inicializarRibbon();
    inicializarDocumento();
    sincronizarZonasFuente();
    actualizarEstadoFuente();
    /* Bloque D (v2.5.16): la internacionalización arranca al final, para que
       el DOM ya exista y los componentes dinámicos se registren como
       observadores. No recarga la página. */
    if (window.i18n && window.i18n.arrancar) window.i18n.arrancar();
    /* v3.14.1: si la sesión se aplicó antes de que el DOM estuviera listo, o
       si no se recibió ganado de auth.js, se reintenta la reanudación de
       trabajos IA una sola vez (la función es idempotente). */
    try { iaReanudarPendiente(); } catch (_) { /* coordinación aún sin definir */ }
});
