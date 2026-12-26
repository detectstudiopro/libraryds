/* ══════════════════════════════════════════════════════════════
   FIRMA, DIBUJO E IMÁGENES DENTRO DEL DOCUMENTO (v3.26.0)
   ──────────────────────────────────────────────────────────────
   Tres herramientas, todas en el navegador (nada sale a ningún
   servidor) y todas insertan donde está el cursor del editor:

   · FIRMA — signature_pad (MIT), autoalojado en /vendor/.
   · DIBUJO — atrament (MIT), autoalojado en /vendor/.
   · IMAGEN — un fichero del disco (PNG, JPG, SVG, WEBP, GIF…).

   El resultado se inserta como <img> con data URL en el editor, así
   que viaja con el documento: se ve en todas las vistas, se guarda
   con el texto y se exporta (DOCX/ODT/RTF/HTML la incrustan).

   Nada de esto cambia el fichero original: se trabaja sobre la copia
   de trabajo del editor, como el resto de la edición.
   ══════════════════════════════════════════════════════════════ */
(function () {
  'use strict';

  var RUTA_FIRMA = '/vendor/signature_pad.min.js';
  var RUTA_ATRAMENT = '/vendor/atrament.min.js';
  var estado = { pad: null, atrament: null, modal: null };

  function cargarScript(src) {
    return new Promise(function (res, rech) {
      var s = document.createElement('script');
      s.src = src;
      s.onload = res;
      s.onerror = function () { rech(new Error('no se pudo cargar ' + src)); };
      document.head.appendChild(s);
    });
  }

  function t(clave) {
    /* Auditoría UI 2026-12-23: el puente __herramientasT nunca se
       conectó y los modales mostraban las claves en crudo
       («herr_firma_titulo») en los tres idiomas. La fuente real es
       window.i18n, como en el resto de la interfaz. */
    if (window.i18n && typeof window.i18n.t === 'function') {
      return window.i18n.t(clave);
    }
    return window.__herramientasT ? window.__herramientasT(clave) : clave;
  }

  /* Lienzo propio (auditoría UI 2026-12-23): signature_pad/atrament se
     cargaban de /vendor/, que en esta copia está vacío (404) y dejaba
     Firma y Dibujo rotos. Este trazo mínimo con Pointer Events cubre
     ratón y dedo sin depender de ningún fichero externo (0 €); si la
     librería vendorizada aparece, se sigue usando ella. */
  function lienzoPropio(c, opciones) {
    opciones = opciones || {};
    var ctx = c.getContext('2d');
    ctx.fillStyle = '#ffffff';
    ctx.fillRect(0, 0, c.width, c.height);
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';
    var api = {
      color: opciones.color || '#1c1208',
      _vacio: true,
      isEmpty: function () { return api._vacio; },
      clear: function () {
        ctx.fillStyle = '#ffffff';
        ctx.fillRect(0, 0, c.width, c.height);
        api._vacio = true;
      }
    };
    var dibujando = false, ultimo = null;
    function punto(e) {
      var r = c.getBoundingClientRect();
      return {
        x: (e.clientX - r.left) * (c.width / r.width),
        y: (e.clientY - r.top) * (c.height / r.height)
      };
    }
    c.style.touchAction = 'none';
    c.addEventListener('pointerdown', function (e) {
      dibujando = true; ultimo = punto(e);
      try { c.setPointerCapture(e.pointerId); } catch (err) { }
      e.preventDefault();
    });
    c.addEventListener('pointermove', function (e) {
      if (!dibujando || !ultimo) return;
      var p = punto(e);
      ctx.strokeStyle = api.color;
      ctx.lineWidth = opciones.ancho || 3;
      ctx.beginPath(); ctx.moveTo(ultimo.x, ultimo.y);
      ctx.lineTo(p.x, p.y); ctx.stroke();
      ultimo = p; api._vacio = false;
    });
    ['pointerup', 'pointercancel', 'pointerleave'].forEach(function (ev) {
      c.addEventListener(ev, function () { dibujando = false; ultimo = null; });
    });
    return api;
  }

  /* ── ventana modal única para las tres herramientas ── */
  function ventana(titulo, cuerpo) {
    cerrarVentana();
    var fondo = document.createElement('div');
    fondo.className = 'herr-fondo';
    var caja = document.createElement('div');
    caja.className = 'herr-caja';
    caja.setAttribute('role', 'dialog');
    caja.setAttribute('aria-modal', 'true');
    var h = document.createElement('h3');
    h.className = 'herr-titulo';
    h.textContent = titulo;
    caja.appendChild(h);
    caja.appendChild(cuerpo);
    fondo.appendChild(caja);
    fondo.addEventListener('click', function (e) {
      if (e.target === fondo) cerrarVentana();
    });
    document.body.appendChild(fondo);
    estado.modal = fondo;
    document.addEventListener('keydown', function alEsc(e) {
      if (e.key === 'Escape') {
        cerrarVentana();
        document.removeEventListener('keydown', alEsc);
      }
    });
    return caja;
  }

  function cerrarVentana() {
    if (estado.modal && estado.modal.parentNode) estado.modal.parentNode.removeChild(estado.modal);
    estado.modal = null;
    estado.pad = null;
    estado.atrament = null;
  }

  function botonera(caja, etiqueta, alAceptar) {
    var linea = document.createElement('div');
    linea.className = 'herr-botones';
    var limpiar = document.createElement('button');
    limpiar.type = 'button';
    limpiar.className = 'herr-boton';
    limpiar.textContent = t('herr_limpiar');
    limpiar.addEventListener('click', function () {
      if (estado.pad) estado.pad.clear();
      if (estado.atrament) estado.atrament.clear();
    });
    var cancelar = document.createElement('button');
    cancelar.type = 'button';
    cancelar.className = 'herr-boton';
    cancelar.textContent = t('herr_cancelar');
    cancelar.addEventListener('click', cerrarVentana);
    var aceptar = document.createElement('button');
    aceptar.type = 'button';
    aceptar.className = 'herr-boton herr-boton-principal';
    aceptar.textContent = etiqueta;
    aceptar.addEventListener('click', alAceptar);
    linea.appendChild(limpiar);
    linea.appendChild(cancelar);
    linea.appendChild(aceptar);
    caja.appendChild(linea);
  }

  function lienzo(clase) {
    var c = document.createElement('canvas');
    c.className = clase;
    c.width = 900;
    c.height = 320;
    c.setAttribute('aria-label', t('herr_lienzo_ayuda'));
    return c;
  }

  /* ── insertar en el editor, donde está el cursor ── */
  function insertarImg(dataUrl, alt) {
    var ed = document.getElementById('doc-editor');
    if (!ed) return;
    ed.focus();
    var sel = window.getSelection && window.getSelection();
    var img = document.createElement('img');
    img.src = dataUrl;
    img.alt = alt || '';
    img.className = 'doc-img-insertada';
    if (sel && sel.rangeCount && ed.contains(sel.anchorNode)) {
      var rango = sel.getRangeAt(0);
      rango.collapse(false);
      rango.insertNode(img);
      rango.setStartAfter(img);
      rango.collapse(true);
      sel.removeAllRanges();
      sel.addRange(rango);
    } else {
      ed.appendChild(img);
    }
    // Un párrafo después, para poder seguir escribiendo debajo.
    var salto = document.createElement('p');
    salto.appendChild(document.createElement('br'));
    img.parentNode.insertBefore(salto, img.nextSibling);
    if (typeof window.guardarDocumento === 'function') window.guardarDocumento();
    if (typeof window.pintarMarcasComentario === 'function') window.pintarMarcasComentario();
    var pie = document.getElementById('herr-aviso');
    if (pie) {
      pie.textContent = t('herr_insertada');
      pie.hidden = false;
      setTimeout(function () { pie.hidden = true; }, 2500);
    }
  }

  function imagenDeLienzo(c) {
    // Fondo blanco: los lienzos son transparentes y un PNG transparente sobre
    // papel crema se vería sucio.
    var salida = document.createElement('canvas');
    salida.width = c.width;
    salida.height = c.height;
    var ctx = salida.getContext('2d');
    ctx.fillStyle = '#ffffff';
    ctx.fillRect(0, 0, salida.width, salida.height);
    ctx.drawImage(c, 0, 0);
    return salida.toDataURL('image/png');
  }

  /* ── 1. FIRMA ── */
  function abrirFirma() {
    return cargarScript(RUTA_FIRMA).catch(function () { return null; })
    .then(function () {
      var Pad = window.SignaturePad;
      var cuerpo = document.createElement('div');
      var c = lienzo('herr-lienzo');
      cuerpo.appendChild(c);
      var pista = document.createElement('p');
      pista.className = 'herr-pista';
      pista.textContent = t('herr_firma_pista');
      cuerpo.appendChild(pista);
      var caja = ventana(t('herr_firma_titulo'), cuerpo);
      estado.pad = Pad ? new Pad(c, {
        backgroundColor: 'rgb(255,255,255)',
        penColor: 'rgb(28,18,8)',
        minWidth: 1.1,
        maxWidth: 3.4,
        velocityFilterWeight: 0.7
      }) : lienzoPropio(c, { color: '#1c1208', ancho: 2.6 });
      botonera(caja, t('herr_insertar_firma'), function () {
        if (estado.pad && !estado.pad.isEmpty()) {
          insertarImg(imagenDeLienzo(c), t('herr_alt_firma'));
          cerrarVentana();
        } else {
          pista.textContent = t('herr_firma_vacia');
        }
      });
    }).catch(function (e) {
      var cuerpo = document.createElement('p');
      cuerpo.className = 'herr-error';
      cuerpo.textContent = t('herr_error') + ' (' + e.message + ')';
      ventana(t('herr_firma_titulo'), cuerpo);
    });
  }

  /* ── 2. DIBUJO ── */
  function abrirDibujo() {
    return cargarScript(RUTA_ATRAMENT).catch(function () { return null; })
    .then(function () {
      var Atrament = window.Atrament || window.atrament;
      var cuerpo = document.createElement('div');
      var c = lienzo('herr-lienzo');
      cuerpo.appendChild(c);
      var colores = document.createElement('div');
      colores.className = 'herr-colores';
      ['#1c1208', '#a04000', '#1a4c8b', '#0b6b3a', '#b00020'].forEach(function (col, i) {
        var b = document.createElement('button');
        b.type = 'button';
        b.className = 'herr-color' + (i === 0 ? ' activo' : '');
        b.style.background = col;
        b.setAttribute('aria-label', col);
        b.addEventListener('click', function () {
          colores.querySelectorAll('.herr-color').forEach(function (x) {
            x.classList.remove('activo');
          });
          b.classList.add('activo');
          estado.atrament.color = col;
        });
        colores.appendChild(b);
      });
      cuerpo.appendChild(colores);
      var caja = ventana(t('herr_dibujo_titulo'), cuerpo);
      var inst = Atrament
        ? Atrament(c, { width: 3, color: '#1c1208', weight: 3 })
        : lienzoPropio(c, { color: '#1c1208', ancho: 3 });
      inst.mode = 'draw';
      estado.atrament = inst;
      botonera(caja, t('herr_insertar_dibujo'), function () {
        insertarImg(imagenDeLienzo(c), t('herr_alt_dibujo'));
        cerrarVentana();
      });
    }).catch(function (e) {
      var cuerpo = document.createElement('p');
      cuerpo.className = 'herr-error';
      cuerpo.textContent = t('herr_error') + ' (' + e.message + ')';
      ventana(t('herr_dibujo_titulo'), cuerpo);
    });
  }

  /* ── 3. IMAGEN del disco ── */
  function abrirImagen() {
    var entrada = document.createElement('input');
    entrada.type = 'file';
    entrada.accept = 'image/*';
    entrada.style.display = 'none';
    document.body.appendChild(entrada);
    entrada.addEventListener('change', function () {
      var f = entrada.files && entrada.files[0];
      if (!f) {
        entrada.remove();
        return;
      }
      var lector = new FileReader();
      lector.onload = function () {
        insertarImg(String(lector.result), f.name);
        entrada.remove();
      };
      lector.onerror = function () { entrada.remove(); };
      lector.readAsDataURL(f);
    });
    entrada.click();
  }

  function eventos() {
    var firma = document.getElementById('btn-firma');
    if (firma) firma.addEventListener('click', abrirFirma);
    var dib = document.getElementById('btn-dibujo');
    if (dib) dib.addEventListener('click', abrirDibujo);
    var img = document.getElementById('btn-imagen');
    if (img) img.addEventListener('click', abrirImagen);
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', eventos);
  } else {
    eventos();
  }

  window.herramientasDocumento = {
    abrirFirma: abrirFirma,
    abrirDibujo: abrirDibujo,
    abrirImagen: abrirImagen,
    insertarImg: insertarImg
  };
})();