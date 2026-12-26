/* ══════════════════════════════════════════════════════════════════
   EDICIÓ DE PDF — LibraryDS (2026-12-23, ordre d'Albert)
   Connecta backend/pdf_editar.py a la interfície: operacions
   estructurals honestes (extreure, esborrar, rotar, reordenar,
   dividir, fusionar, metadades, xifrar, desxifrar, comprimir).
   NO edita el text intern de la pàgina i ho diu clar. Sense estat:
   el fitxer puja, torna editat com a descàrrega i res no es desa.
   Semàfor visual verd/taronja/vermell amb icona + text (mai color
   sol) i iconografia pròpia professional de traç fi.
   ══════════════════════════════════════════════════════════════════ */
(function () {
  'use strict';

  var ICONO = '<svg class="lds-pdf-icono" viewBox="0 0 24 24" width="18" ' +
    'height="18" fill="none" stroke="currentColor" stroke-width="1.5" ' +
    'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' +
    '<path d="M6 2.5h8L19 7.5v14H6z"/><path d="M14 2.5v5h5"/>' +
    '<path d="M9 17.5c1.8-2.6 3.4-4.4 6-5.6"/>' +
    '<circle cx="9" cy="17.5" r="1.1"/><circle cx="15" cy="11.9" r="1.1"/>' +
    '</svg>';

  function pintar(caja, ayuda) {
    var T = ayuda.T, esc = ayuda.esc, sem = ayuda.sem;
    var $ = function (id) { return document.getElementById(id); };
    var ops = ['extraer', 'borrar', 'rotar', 'reordenar', 'dividir',
               'fusionar', 'metadatos', 'cifrar', 'descifrar', 'comprimir'];
    var opciones = ops.map(function (op) {
      return '<option value="' + op + '">' + esc(T('pdf_op_' + op)) +
        '</option>';
    }).join('');

    var div = document.createElement('div');
    div.className = 'esc-form esc-pdf';
    div.innerHTML =
      '<h4>' + ICONO + ' ' + esc(T('pdf_titulo')) + '</h4>' +
      '<p class="esc-ayuda">' + esc(T('pdf_ayuda')) + '</p>' +
      '<label>' + esc(T('pdf_archivo')) +
      '<input id="esc-pdf-archivo" type="file" accept=".pdf,application/pdf" multiple></label>' +
      '<div class="esc-form-fila">' +
      '<button id="esc-pdf-info" class="esc-btn2" type="button">' +
      esc(T('pdf_info_btn')) + '</button></div>' +
      '<label>' + esc(T('pdf_operacion')) +
      '<select id="esc-pdf-op">' + opciones + '</select></label>' +
      '<label>' + esc(T('pdf_paginas')) +
      '<input id="esc-pdf-paginas" type="text" placeholder="1,3-5" ' +
      'autocomplete="off"></label>' +
      '<p class="esc-ayuda">' + esc(T('pdf_paginas_ayuda')) + '</p>' +
      '<label>' + esc(T('pdf_grados')) +
      '<select id="esc-pdf-grados">' +
      '<option value="90">90°</option><option value="180">180°</option>' +
      '<option value="270">270°</option></select></label>' +
      '<label>' + esc(T('pdf_meta_titulo')) +
      '<input id="esc-pdf-meta-titulo" type="text"></label>' +
      '<label>' + esc(T('pdf_meta_autor')) +
      '<input id="esc-pdf-meta-autor" type="text"></label>' +
      '<label>' + esc(T('pdf_clave_actual')) +
      '<input id="esc-pdf-clave" type="password" autocomplete="off"></label>' +
      '<label>' + esc(T('pdf_clave_nueva')) +
      '<input id="esc-pdf-clave-nueva" type="password" autocomplete="off"></label>' +
      '<div class="esc-form-fila">' +
      '<button id="esc-pdf-editar" class="esc-btn" type="button">' +
      esc(T('pdf_editar_btn')) + '</button></div>' +
      '<div id="esc-pdf-res" aria-live="polite"></div>';
    caja.appendChild(div);

    function res(nivel, texto) {
      var el = $('esc-pdf-res');
      if (el) el.innerHTML = '<p>' + sem(nivel, texto) + '</p>';
    }
    function archivos() {
      var input = $('esc-pdf-archivo');
      return input && input.files ? Array.prototype.slice.call(input.files) : [];
    }
    function formulario() {
      var fd = new FormData();
      archivos().forEach(function (f) { fd.append('archivos', f); });
      fd.append('operacion', $('esc-pdf-op').value);
      fd.append('paginas', $('esc-pdf-paginas').value.trim());
      fd.append('grados', $('esc-pdf-grados').value);
      fd.append('titulo', $('esc-pdf-meta-titulo').value.trim());
      fd.append('autor', $('esc-pdf-meta-autor').value.trim());
      fd.append('contrasena', $('esc-pdf-clave').value);
      fd.append('contrasena_nueva', $('esc-pdf-clave-nueva').value);
      return fd;
    }

    $('esc-pdf-info').addEventListener('click', function () {
      var lista = archivos();
      if (!lista.length) { res('alerta', T('pdf_sin_archivo')); return; }
      res('alerta', T('sem_en_curso'));
      var fd = new FormData();
      fd.append('archivo', lista[0]);
      fd.append('contrasena', $('esc-pdf-clave').value);
      fetch('/api/pdf/info', { method: 'POST', body: fd,
                               credentials: 'same-origin' })
        .then(function (r) { return r.json(); })
        .then(function (d) {
          if (!d.ok) { res('error', d.error || T('esc_error_cargar')); return; }
          var i = d.info || {};
          res(i.cifrado ? 'alerta' : 'ok',
              T('pdf_info_res', { n: i.paginas,
                                  t: i.titulo || '—',
                                  a: i.autor || '—' }) +
              (i.cifrado ? ' · ' + T('pdf_cifrado') : ''));
        })
        .catch(function () { res('error', T('esc_error_cargar')); });
    });

    $('esc-pdf-editar').addEventListener('click', function () {
      var lista = archivos();
      var op = $('esc-pdf-op').value;
      if (!lista.length) { res('alerta', T('pdf_sin_archivo')); return; }
      if (op === 'fusionar' && lista.length < 2) {
        res('alerta', T('pdf_fusionar_dos')); return;
      }
      if (op === 'cifrar' && !$('esc-pdf-clave-nueva').value) {
        res('alerta', T('pdf_clave_nueva_falta')); return;
      }
      var boton = $('esc-pdf-editar');
      boton.disabled = true;
      res('alerta', T('sem_en_curso'));
      fetch('/api/pdf/editar', { method: 'POST', body: formulario(),
                                 credentials: 'same-origin' })
        .then(function (r) {
          if (!r.ok) {
            return r.json().then(function (d) {
              throw new Error(d.error || T('esc_error_cargar'));
            });
          }
          var nombre = 'documento-editado.pdf';
          var disp = r.headers.get('Content-Disposition') || '';
          var m = disp.match(/filename="([^"]+)"/);
          if (m) nombre = m[1];
          var paginas = r.headers.get('X-LibraryDS-Paginas');
          return r.blob().then(function (blob) {
            return { blob: blob, nombre: nombre, paginas: paginas };
          });
        })
        .then(function (salida) {
          var url = URL.createObjectURL(salida.blob);
          var a = document.createElement('a');
          a.href = url;
          a.download = salida.nombre;
          document.body.appendChild(a);
          a.click();
          a.remove();
          setTimeout(function () { URL.revokeObjectURL(url); }, 4000);
          res('ok', T('pdf_hecho', { nombre: salida.nombre }) +
              (salida.paginas
                ? ' · ' + T('pdf_paginas_res', { n: salida.paginas }) : ''));
        })
        .catch(function (e) { res('error', e.message || T('esc_error_cargar')); })
        .then(function () { boton.disabled = false; });
    });
  }

  window.LDPdfEditar = { pintar: pintar, icono: ICONO };
})();
