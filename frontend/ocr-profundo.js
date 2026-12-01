/* ────────────────────────────────────────────────────────────────────────
   OCR PROFUNDO con IA multimodal (v3.9.0)
   ────────────────────────────────────────────────────────────────────────
   Cuando el motor universal detecta en una imagen una estructura que la
   lectura local no puede resolver (varios bloques, idiomas, mapa…), el
   servidor ofrece una segunda pasada con visión (NVIDIA Step 5 Preview).

   Esa pasada tarda minutos, así que funciona en SEGUNDO PLANO: aquí solo se
   (a) se ofrece, (b) se muestra el PROGRESO REAL que informa el servidor
   (porcentaje, fase, segundos, regiones hechas y pendientes, motores) y
   (c) al terminar se refresca el texto del documento.

   La interfaz no cambia: se reutiliza el mismo panel de progreso del OCR del
   navegador, para que el usuario vea lo de siempre.
   ─────────────────────────────────────────────────────────────────────── */

(function () {
    'use strict';

    const ESPERA_MS = 5000;      // el servidor tarda minutos: no se le satura
    let temporizador = null;
    let trabajando = false;

    /* Traducción: la interfaz es multilingüe, igual que el resto de la app. */
    function t(clave, vars) {
        if (typeof _t === 'function') {
            try { return _t(clave, vars || {}); } catch (e) { /* sin diccionario */ }
        }
        return clave;
    }

    /* ¿El navegador puede mostrar el progreso del OCR profundo? */
    function disponible() {
        return typeof abrirModal === 'function' && typeof fetch === 'function';
    }

    /* Se llama tras una subida: si el servidor dice que vale la pena la pasada
       con visión, se informa y se ofrece (sin lanzarla sin preguntar). */
    function ofrecerSiHaceFalta(datos, archivo) {
        if (!datos || !datos.ocr_profundo || !disponible()) return;
        const docId = datos.id;
        if (!docId) return;
        const motores = datos.motor ? datos.motor : 'motor local';
        abrirModal(t('orqp_titulo'), `
            <p class="ocr-doc">${escapeHtml(archivo ? archivo.name : (datos.original_filename || ''))}</p>
            <p>${t('orqp_intro', { palabras: datos.word_count || 0,
                                   regiones: datos.ocr_regiones || 1 })}</p>
            <p>${t('orqp_tiempo')}</p>
            <div class="ocr-botones">
                <button class="btn-accion" id="orqp-lanzar">${t('orqp_lanzar')}</button>
                <button class="btn-accion ocr-secundario" id="orqp-seguir">${t('orqp_seguir')}</button>
            </div>`);
        const btnLanzar = document.getElementById('orqp-lanzar');
        const btnSeguir = document.getElementById('orqp-seguir');
        if (btnLanzar) btnLanzar.addEventListener('click', () => {
            cerrarModalSeguro();
            lanzar(docId, archivo);
        });
        if (btnSeguir) btnSeguir.addEventListener('click', cerrarModalSeguro);
    }

    function cerrarModalSeguro() {
        const fondos = document.querySelectorAll('.lib-modal-fondo');
        // Se cierra el último abierto: es el de este módulo (el de progreso del
        // OCR del navegador, si estuviera abierto, es anterior).
        if (fondos.length) {
            const fondo = fondos[fondos.length - 1];
            if (fondo && fondo.parentNode) fondo.parentNode.removeChild(fondo);
        }
    }

    /* Arranca el proceso y muestra su panel de progreso. */
    async function lanzar(docId, archivo) {
        if (trabajando) return;
        trabajando = true;
        let panel = null;
        try {
            const resp = await fetch(`${API_BASE}/api/documents/${docId}/ocr/profundo`,
                { method: 'POST' });
            const datos = await resp.json().catch(() => ({}));
            if (!resp.ok) {
                informar(t('orqp_titulo'), mensajeErrorServidor(datos, t('orqp_error')));
                trabajando = false;
                return;
            }
            panel = panelProgreso(archivo ? archivo.name : (datos.id || ''));
            if (datos.estado) pintar(datos.estado);
            consultar(docId, panel, 0);
        } catch (e) {
            console.warn('LibraryDS · OCR profundo', e);
            informar('Error de red', 'No se ha podido hablar con el servidor.');
            trabajando = false;
        }
    }

    function panelProgreso(nombre) {
        const fondo = abrirModal(t('orqp_proceso'), `
            <p class="ocr-doc">${escapeHtml(nombre)}</p>
            <div class="ocr-barra"><div class="ocr-barra-relleno" id="orqp-barra"
                 style="width:3%"></div></div>
            <p class="ocr-estado" id="orqp-estado">Preparando…</p>
            <div class="ocr-detalle" id="orqp-detalle"></div>
            <p class="ocr-nota" id="orqp-nota">${t('orqp_nota')}</p>
            <div class="ocr-botones">
                <button class="btn-accion ocr-secundario" id="orqp-cerrar">Ocultar</button>
            </div>`);
        const btn = document.getElementById('orqp-cerrar');
        if (btn) btn.addEventListener('click', cerrarModalSeguro);
        return fondo;
    }

    /* Progreso REAL del servidor: porcentaje, fase, segundos, regiones y motores. */
    function pintar(e) {
        if (!e) return;
        const barra = document.getElementById('orqp-barra');
        const estado = document.getElementById('orqp-estado');
        const detalle = document.getElementById('orqp-detalle');
        const pct = Math.max(0, Math.min(100, Math.round(e.porcentaje || 0)));
        if (barra) barra.style.width = Math.max(3, pct) + '%';
        if (estado) {
            estado.textContent = e.fin ? t('orqp_listo_corto')
                                             : (e.texto_fase || t('ocr_preparando'));
        }
        if (detalle) {
            const trozos = [pct + ' %'];
            if (e.fase) trozos.push('fase ' + e.fase);
            if (e.regiones_total) {
                trozos.push('regiones ' + (e.regiones_hechas || 0) + '/' +
                    e.regiones_total);
            }
            if (e.franja) trozos.push('franja ' + e.franja);
            if (e.motores && e.motores.length) {
                trozos.push('motores: ' + e.motores.join(', '));
            }
            trozos.push((e.segundos || 0).toFixed ? e.segundos.toFixed(0) + ' s'
                                                  : (e.segundos || 0) + ' s');
            if (e.mensaje) trozos.push(e.mensaje);
            detalle.textContent = trozos.join(' · ');
        }
    }

    async function consultar(docId, panel, vueltas) {
        if (vueltas > 720) {          // 1 hora de espera como máximo
            trabajando = false;
            return;
        }
        try {
            const resp = await fetch(`${API_BASE}/api/documents/${docId}/ocr/profundo`);
            const datos = await resp.json().catch(() => ({}));
            if (!resp.ok) throw new Error('consulta');
            pintar(datos.estado);
            const fin = datos.estado && datos.estado.fin;
            if (fin && !datos.en_curso) {
                trabajando = false;
                await refrescarTexto(docId, datos);
                return;
            }
            temporizador = setTimeout(() => consultar(docId, panel, vueltas + 1),
                ESPERA_MS);
        } catch (e) {
            // Un fallo de red puntual no debe tirar el proceso: se reintenta.
            temporizador = setTimeout(() => consultar(docId, panel, vueltas + 1),
                ESPERA_MS * 2);
        }
    }

    /* Al terminar, el texto del documento se sustituye por la transcripción
       con visión: los módulos de siempre (Corrección, Traducción, Literario,
       Editorial) trabajan con ella por la vía habitual. */
    async function refrescarTexto(docId, datos) {
        try {
            const resp = await fetch(`${API_BASE}/api/documents/${docId}/text`);
            const dt = await resp.json().catch(() => ({}));
            if (resp.ok && typeof docSetText === 'function') docSetText(dt.text || '');
            if (typeof actualizarContador === 'function') actualizarContador();
            const regiones = (datos.estado && datos.estado.regiones_total) || 0;
            informar(t('orqp_titulo'), t('orqp_listo', { regiones: regiones }));
        } catch (e) {
            console.warn('LibraryDS · refresco tras OCR profundo', e);
        }
    }

    function informar(titulo, texto) {
        if (typeof window.ldsInforme === 'function') {
            window.ldsInforme(titulo, texto);
            return;
        }
        if (typeof abrirModal === 'function') {
            abrirModal(titulo, `<p>${escapeHtml(texto)}</p>`);
        }
    }

    window.ldsProfundo = {
        ofrecerSiHaceFalta: ofrecerSiHaceFalta,
        lanzar: lanzar,
        detener: function () {
            if (temporizador) clearTimeout(temporizador);
            trabajando = false;
        }
    };
})();
