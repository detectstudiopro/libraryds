/* ══════════════════════════════════════════════════════════════
   VISOR EXACTO (v3.26.0) · el documento TAL COMO ES
   ──────────────────────────────────────────────────────────────
   Las vistas Documento / Libro / Páginas / Tipografía pintan el TEXTO
   (lo que analizan los motores). Esta vista pinta el DOCUMENTO de verdad,
   con su maquetación: fuentes, tamaños, colores, tablas, imágenes, márgenes
   y saltos de página. No es una aproximación: es el propio fichero.

   · PDF: se renderiza página a página con PDF.js, que ya viene autoalojado
     en /vendor/pdfjs/ (el mismo que usa el OCR local). Ningún dato sale del
     navegador.
   · DOCX: se maqueta con docx-preview (Apache-2.0), autoalojado en
     /vendor/docx-preview.min.js. También en el navegador.
   · El resto de formatos (ODT, ODP, PPTX, EPUB, XLSX, ODS): se dice sin
     adornos que todavía no tienen visor exacto y se ofrece el original.
     Está anotado en DOCUMENTACION-TECNICA (ruta para cada uno).

   Todo ocurre en el navegador: en el servidor no se ejecuta nada nuevo y no
   se descarga ninguna dependencia en tiempo de ejecución.
   ══════════════════════════════════════════════════════════════ */
(function () {
  'use strict';

  var RUTA_PDF = '/vendor/pdfjs/pdf.min.js';
  var RUTA_JSZIP = '/vendor/jszip.min.js';
  var RUTA_DOCX = '/vendor/docx-preview.min.js';
  var raiz = window;
  var estado = { pdfListo: false, docxListo: false, urlActual: null, cargando: null };

  function esc(t) { return String(t == null ? '' : t); }

  function cargarScript(src) {
    return new Promise(function (res, rech) {
      var s = document.createElement('script');
      s.src = src;
      s.onload = res;
      s.onerror = function () { rech(new Error('no se pudo cargar ' + src)); };
      document.head.appendChild(s);
    });
  }

  /* PDF.js en su build CLÁSICA (v3), igual que ocr.js: el worker es clásico
     y así no se queda colgado el renderizado. */
  function cargarPdf() {
    if (estado.pdfListo && raiz.__pdfjs) return Promise.resolve(raiz.__pdfjs);
    return cargarScript(RUTA_PDF).then(function () {
      var pdfjs = raiz.pdfjsLib || raiz['pdfjs-dist/build/pdf'];
      if (pdfjs && pdfjs.GlobalWorkerOptions) {
        pdfjs.GlobalWorkerOptions.workerSrc = RUTA_PDF.replace('pdf.min.js', 'pdf.worker.min.js');
      }
      raiz.__pdfjs = pdfjs;
      estado.pdfListo = true;
      return pdfjs;
    });
  }

  function cargarDocx() {
    if (estado.docxListo && raiz.docx) return Promise.resolve(raiz.docx);
    /* docx-preview se distribuye en UMD y espera un JSZip GLOBAL: sin él,
       renderAsync revienta con «Cannot read properties of undefined
       (reading 'loadAsync')» — medido en el navegador el 09/12/2026. */
    return cargarScript(RUTA_JSZIP).then(function () {
      raiz.JSZip = raiz.JSZip || (raiz.jspdf && raiz.jspdf.JSZip);
      return cargarScript(RUTA_DOCX);
    }).then(function () {
      estado.docxListo = true;
      return raiz.docx;
    });
  }

  function caja() { return document.getElementById('visor-exacto'); }
  function contenido() { return document.getElementById('visor-contenido'); }
  function pie() { return document.getElementById('visor-pie'); }

  /* Cuando el visor no puede pintar, NUNCA se deja al usuario sin salida:
     se ofrece el fichero original para descargarlo. */
  function ofrecerOriginal(cont) {
    var enlace = document.getElementById('visor-descargar');
    if (!enlace || !enlace.href) return;
    var p = document.createElement('p');
    p.className = 'visor-nota';
    var a = document.createElement('a');
    a.href = enlace.href;
    a.download = enlace.download;
    a.textContent = mensaje('visor_descargar');
    p.appendChild(a);
    cont.appendChild(p);
  }

  function mensaje(clave) {
    return (raiz.__visorT ? raiz.__visorT(clave) : clave);
  }

  function pintarCabecera(info) {
    var tit = document.getElementById('visor-titulo');
    if (tit) tit.textContent = info.nombre || '';
    var enlace = document.getElementById('visor-descargar');
    if (enlace) {
      enlace.href = info.url;
      enlace.download = info.nombre || 'documento';
    }
  }

  /* ── PDF: una página por lienzo, con su número ── */
  /* Tiempo de espera: si el render no responde (p. ej. un navegador que
     bloquea el worker), el usuario recibe un mensaje claro y el enlace al
     original, no un reloj de arena. */
  function conTiempo(promesa, ms, mensaje) {
    return new Promise(function (res, rech) {
      var t = setTimeout(function () { rech(new Error(mensaje)); }, ms);
      promesa.then(function (v) { clearTimeout(t); res(v); },
                   function (e) { clearTimeout(t); rech(e); });
    });
  }

  function pintarPdf(url) {
    var cont = contenido();
    cont.innerHTML = '';
    var nota = document.createElement('p');
    nota.className = 'visor-nota';
    nota.textContent = mensaje('visor_cargando');
    cont.appendChild(nota);
    return cargarPdf().then(function () {
      return fetch(url).then(function (r) {
        if (!r.ok) throw new Error('HTTP ' + r.status);
        return r.arrayBuffer();
      });
    }).then(function (buffer) {
      var pdfjs = raiz.__pdfjs;
      return conTiempo(
        pdfjs.getDocument({ data: new Uint8Array(buffer.slice(0)) }).promise,
        60000, mensaje('visor_pdf_lento'));
    }).then(function (doc) {
      cont.innerHTML = '';
      var total = doc.numPages;
      var cola = [];
      for (var i = 1; i <= total; i++) cola.push(i);
      /* Se pintan de una en una: un PDF de 300 páginas no debe colgar la
         pestaña. */
      function siguiente() {
        if (!cola.length) {
          if (pie) pie.textContent = total + ' ' + mensaje('visor_paginas');
          return;
        }
        var numero = cola.shift();
        return doc.getPage(numero).then(function (pagina) {
          var base = pagina.getViewport({ scale: 1 });
          var escala = Math.min(1.6, Math.max(0.6, 900 / Math.max(base.width, 1)));
          var viewport = pagina.getViewport({ scale: escala });
          var hoja = document.createElement('div');
          hoja.className = 'visor-hoja';
          var lienzo = document.createElement('canvas');
          lienzo.width = Math.floor(viewport.width);
          lienzo.height = Math.floor(viewport.height);
          lienzo.className = 'visor-lienzo';
          var ctx = lienzo.getContext('2d');
          ctx.fillStyle = '#ffffff';
          ctx.fillRect(0, 0, lienzo.width, lienzo.height);
          var num = document.createElement('span');
          num.className = 'visor-folio';
          num.textContent = String(numero);
          hoja.appendChild(lienzo);
          hoja.appendChild(num);
          cont.appendChild(hoja);
          return conTiempo(
            pagina.render({ canvasContext: ctx, viewport: viewport }).promise,
            30000, mensaje('visor_pdf_lento'))
            .then(siguiente, siguiente);
        });
      }
      return siguiente();
    }).catch(function (e) {
      cont.innerHTML = '';
      var err = document.createElement('p');
      err.className = 'visor-error';
      err.textContent = mensaje('visor_error') + ' (' + esc(e && e.message) + ')';
      cont.appendChild(err);
      ofrecerOriginal(cont);
    });
  }

  /* ── DOCX: maquetación real con docx-preview ── */
  function pintarDocx(url) {
    var cont = contenido();
    cont.innerHTML = '';
    var nota = document.createElement('p');
    nota.className = 'visor-nota';
    nota.textContent = mensaje('visor_cargando');
    cont.appendChild(nota);
    return cargarDocx().then(function (docx) {
      return fetch(url).then(function (r) {
        if (!r.ok) throw new Error('HTTP ' + r.status);
        return r.arrayBuffer();
      }).then(function (buffer) {
        cont.innerHTML = '';
        var zona = document.createElement('div');
        zona.className = 'visor-docx';
        cont.appendChild(zona);
        return docx.renderAsync(buffer, zona, undefined, {
          className: 'docx',
          inWrapper: true,
          ignoreWidth: false,
          ignoreHeight: false,
          splitLines: true,
          useBase64URL: true,
          breakPages: true
        });
      });
    }).then(function () {
      if (pie) pie.textContent = mensaje('visor_maquetado');
    }).catch(function (e) {
      cont.innerHTML = '';
      var err = document.createElement('p');
      err.className = 'visor-error';
      err.textContent = mensaje('visor_error') + ' (' + esc(e && e.message) + ')';
      cont.appendChild(err);
      ofrecerOriginal(cont);
    });
  }

  function disponible(extension) {
    return extension === '.pdf' || extension === '.docx';
  }

  /* ── ODT/ODP (y lo que venga): el servidor maqueta con SU estilo ── */
  function pintarMaqueta(info) {
    var cont = contenido();
    cont.innerHTML = '';
    var nota = document.createElement('p');
    nota.className = 'visor-nota';
    nota.textContent = mensaje('visor_cargando');
    cont.appendChild(nota);
    return fetch(info.maqueta).then(function (r) {
      if (r.status === 415) {
        return r.json().then(function (j) {
          throw new Error(j && j.detail ? j.detail : 'sin maquetador');
        });
      }
      if (!r.ok) throw new Error('HTTP ' + r.status);
      return r.text();
    }).then(function (html) {
      /* El HTML lo genera NUESTRO conversor desde el fichero del usuario:
         escapa el texto y las imágenes van como data URL, así que no puede
         traer scripts. Aun así se inyecta en un contenedor propio. */
      cont.innerHTML = '';
      var zona = document.createElement('div');
      zona.className = 'visor-maqueta';
      zona.innerHTML = html;
      cont.appendChild(zona);
      if (pie) pie.textContent = mensaje('visor_maquetado');
    }).catch(function (e) {
      cont.innerHTML = '';
      var err = document.createElement('p');
      err.className = 'visor-error';
      err.textContent = mensaje('visor_error') + ' (' + esc(e && e.message) + ')';
      cont.appendChild(err);
      ofrecerOriginal(cont);
    });
  }

  var CON_MAQUETADOR = ['.odt', '.odp'];
  var CON_TABLA = ['.xlsx', '.ods', '.csv'];

  /* Vista de CUADRÍCULA (v3.27.0): .xlsx/.ods/.csv se pintan como tabla,
     no como texto. Pide las filas/celdas al backend (mismo motor que la
     lectura, sin duplicar). Si el backend no tiene el fichero o falla, cae
     con honestidad en el aviso de siempre y ofrece el original. */
  function pintarTabla(info) {
    var cont = contenido();
    cont.innerHTML = '';
    if (!info.id) throw new Error('sin documento');
    var nota = document.createElement('p');
    nota.className = 'visor-nota';
    nota.textContent = mensaje('visor_cargando');
    cont.appendChild(nota);
    return fetch(info.id + '/tabla').then(function (r) {
      if (!r.ok) throw new Error('HTTP ' + r.status);
      return r.json();
    }).then(function (dato) {
      var hojas = (dato && dato.hojas) || [];
      cont.innerHTML = '';
      if (!hojas.length) {
        var fal = document.createElement('p');
        fal.className = 'visor-error';
        fal.textContent = mensaje('visor_vacio') || 'La hoja no tiene datos.';
        cont.appendChild(fal);
        return;
      }
      var totalCeldas = 0;
      hojas.forEach(function (capa, idx) {
        var filas = capa.filas || [];
        var cab = document.createElement('h3');
        cab.className = 'visor-tabla-hoja';
        cab.textContent = capa.nombre || ('Hoja ' + (idx + 1));
        cont.appendChild(cab);
        var tabla = document.createElement('table');
        tabla.className = 'visor-tabla';
        var envoltorio = document.createElement('div');
        envoltorio.className = 'visor-tabla-wrapper';
        var cuerpo = document.createElement('tbody');
        filas.forEach(function (fila) {
          var tr = document.createElement('tr');
          fila.forEach(function (celda, c) {
            var td = document.createElement('td');
            if (c === 0) td.className = 'visor-tabla-primera';
            td.textContent = (celda == null || celda === '') ? ' ' : String(celda);
            tr.appendChild(td);
            totalCeldas++;
          });
          cuerpo.appendChild(tr);
        });
        tabla.appendChild(cuerpo);
        envoltorio.appendChild(tabla);
        cont.appendChild(envoltorio);
      });
      if (pie) pie.textContent = hojas.length + ' ' +
        (mensaje('visor_hojas') || 'hoja(s)') + ' · ' + totalCeldas + ' celdas';
    });
  }

  function abrir(info) {
    var cont = contenido();
    if (!cont) return;
    var ext = String(info.extension || '').toLowerCase();
    estado.urlActual = info.url;
    pintarCabecera(info);
    var aviso = document.getElementById('visor-no-disponible');
    if (aviso) aviso.hidden = true;
    if (pie) pie.textContent = '';
    if (ext === '.pdf') return pintarPdf(info.url);
    if (ext === '.docx') return pintarDocx(info.url);
    if (CON_MAQUETADOR.indexOf(ext) >= 0 && info.maqueta)
      return pintarMaqueta(info);
    if (CON_TABLA.indexOf(ext) >= 0)
      return Promise.resolve().then(function () { return pintarTabla(info); })
        .catch(function () {
          /* Si el endpoint /tabla no existe o el doc perdió el fichero, se cae
             con honestidad en el aviso de siempre y se ofrece el original. */
          cont.innerHTML = '';
          var fal = document.createElement('p');
          fal.className = 'visor-error';
          fal.textContent = mensaje('visor_sin_visor') + ' ' + esc(ext);
          cont.appendChild(fal);
          ofrecerOriginal(cont);
        });
    /* Sin visor exacto para este formato: se dice, y se ofrece el original. */
    cont.innerHTML = '';
    var fal = document.createElement('p');
    fal.className = 'visor-error';
    fal.textContent = mensaje('visor_sin_visor') + ' ' + esc(ext);
    cont.appendChild(fal);
    return Promise.resolve();
  }

  function cerrar() {
    if (estado.cargando) estado.cargando._cancelado = true;
    estado.urlActual = null;
  }

  raiz.visorExacto = {
    abrir: abrir,
    cerrar: cerrar,
    disponible: disponible
  };
})();