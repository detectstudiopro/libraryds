#!/usr/bin/env node
/* ══════════════════════════════════════════════════════════════════════════
   Pruebas DOM REALES del panel Traducción (v3.15.1) — LibraryDS
   ──────────────────────────────────────────────────────────────────────────
   Carga el HTML y el script.js REALES del árbol de pruebas aislado, inicia
   sesión con la cookie del servidor local y ejecuta el flujo del frontal de
   verdad: rellenar listas, cargar origen, traducir, sondear y comprobar el
   DOM (resultado pintado, tarjetas de expresiones, RTL, morfología, motor
   declarado, exportación real y coordinación por documento).

   No es una prueba visual (sin navegador): comprueba el COMPORTAMIENTO del
   frontal real sobre un DOM real. Encontró bugs reales (campo
   «traduccion» vs «texto_traducido»).

   Requisitos: node + jsdom (npm install jsdom) y el árbol de pruebas:
       /usr/local/bin/python3 backend/preparar_ui_v3150.py
       cd /tmp/lds_v3150_ui/app/backend
       LDS_DATOS=/tmp/lds_v3150_ui/datos PORT=5402 LDS_IA_EDITORIAL=1 \
         LDS_IA_LITERARIA=1 LDS_NVIDIA_CLAVE=nvapi-ficticia-ui \
         /usr/local/bin/python3 entrada_prueba.py

   Uso:
       curl -c cj.txt -X POST http://127.0.0.1:5402/api/auth/login \
         -H 'Content-Type: application/json' \
         -d '{"usuario":"uiv3150","contrasena":"UiV3150!x"}'
       LDS_COOKIE='lds_sesion=<valor de cj.txt>' \
         node backend/pruebas_dom_traduccion.js
   ══════════════════════════════════════════════════════════════════════════ */
const fs = require('fs');
const path = require('path');
// jsdom se resuelve igual que en el resto de baterías: LDS_JSDOM si está
// definido (se instala fuera del repo, nunca en el paquete de despliegue).
let _jsdom;
try { _jsdom = require(process.env.LDS_JSDOM || 'jsdom'); }
catch (e) { _jsdom = require('jsdom'); }
const { JSDOM, VirtualConsole } = _jsdom;

const APP = process.env.LDS_ARBOL || '/tmp/lds_v3150_ui/app';
const COOKIE = process.env.LDS_COOKIE || '';
// Puerto configurable, igual que LIBRARYDS_PORT en backend/app.py: antes
// estaba fijo en 5402 y chocaba con cualquier servidor local ya levantado.
const PUERTO = process.env.LDS_PUERTO || '5402';
const espera = (ms) => new Promise((r) => setTimeout(r, ms));

async function main() {
  const consola = new VirtualConsole();
  consola.on('error', (...a) => console.log('    [página error]', String(a[0]).slice(0, 140)));
  const html = fs.readFileSync(path.join(APP, 'frontend', 'index.html'), 'utf8');
  const dom = new JSDOM(html, {
    url: 'http://127.0.0.1:' + PUERTO + '/',
    runScripts: 'dangerously',
    pretendToBeVisual: true,
    virtualConsole: consola,
  });
  const win = dom.window;
  // jsdom no implementa innerText: se define sobre todos los elementos para
  // que docGetText()/docSetText() del frontal funcionen de verdad.
  Object.defineProperty(win.HTMLElement.prototype, 'innerText', {
    get() { return this.textContent; },
    set(v) { this.textContent = v; },
    configurable: true,
  });
  // El fetch del frontal lleva la cookie a mano (jsdom no comparte cookies).
  const _fetch = win.fetch ? win.fetch.bind(win) : fetch;
  win.fetch = (url, opciones = {}) => _fetch(url, {
    ...opciones,
    headers: { ...(opciones.headers || {}), Cookie: win.document.cookie },
  });
  if (COOKIE) win.document.cookie = COOKIE;
  // i18n REAL: diccionario español del árbol de pruebas
  const dict = JSON.parse(fs.readFileSync(
      path.join(APP, 'frontend', 'idiomas', 'es.json'), 'utf8'));
  win.eval(`
    window.__prueba = true;
    var __dict = ${JSON.stringify(dict).replace(/</g, '\\u003c')};
    if (!window.i18n) {
      window.i18n = {
        t: function (c, p) {
          var t = __dict[c] !== undefined ? __dict[c] : c;
          if (p) { Object.keys(p).forEach(function (k) {
            t = t.split('{' + k + '}').join(String(p[k])); }); }
          return t;
        },
        idioma: function () { return 'es'; },
        nombreIdioma: function (c) { return __dict['lang_' + c] || c; },
        arrancar: function () {}, cambiar: function () { return Promise.resolve(); },
        vozPara: function () { return null; },
      };
    }
    if (!window.__ldsSesionAplicada) {
      window.__ldsSesionAplicada = function (u, r, inv, identidad) {};
    }
  `);
  // Script.js real + un accesorio para leer el estado del seguimiento
  const js = fs.readFileSync(path.join(APP, 'frontend', 'script.js'), 'utf8');
  win.eval(js + '\n;window.__tradSeg = function () { return tradSeguimiento; };');
  // jsdom ya parseó el documento: DOMContentLoaded no volverá a saltar, así que
  // se ejecuta a mano lo que el arranque del frontal hace.
  try {
    win.eval('tradPintarListas(); tradAplicarDireccion('
             + "document.getElementById('idioma-destino').value || 'en');"
             + ' tradConsultarMotores();');
  } catch (e) { console.log('  (init manual:', e.message, ')'); }

  const doc = win.document;
  const $ = (s) => doc.querySelector(s);
  const OK = [];
  const comprobar = (nombre, cond, detalle) => {
    OK.push({ nombre, cond });
    console.log('  ' + (cond ? '✔' : '✗') + ' ' + nombre +
                (cond || !detalle ? '' : ' — ' + String(detalle).slice(0, 160)));
  };

  // ── 1) listas de idiomas y motor ────────────────────────────────────────
  const selOrigen = $('#idioma-origen');
  const selDestino = $('#idioma-destino');
  comprobar('lista de origen con 14 idiomas + auto',
            selOrigen && selOrigen.options.length === 15,
            selOrigen ? selOrigen.options.length : 'sin select');
  comprobar('lista de destino con 14 idiomas',
            selDestino && selDestino.options.length === 14,
            selDestino ? selDestino.options.length : 'sin select');
  comprobar('grupos modernos/clásicas en las listas',
            selOrigen && selOrigen.querySelectorAll('optgroup').length === 2);
  comprobar('árabe marcado RTL en el destino',
            selDestino && [...selDestino.options].some((o) => o.value === 'ar' && o.dataset.rtl === '1'));
  comprobar('selector de motor con 4 opciones',
            $('#trad-motor') && $('#trad-motor').options.length === 4);

  // ── 2) flujo real: cargar documento y traducir ──────────────────────────
  const TEXTO = '¡Choca los cinco! Lo hemos conseguido.';
  $('#doc-editor').textContent = TEXTO;
  $('#doc-editor').dispatchEvent(new win.Event('input', { bubbles: true }));
  $('#trad-origen-texto').value = 'documento';
  $('#btn-cargar-origen').click();
  comprobar('el botón Cargar pasa el documento al origen',
            $('#trad-texto-origen').value.indexOf('Choca los cinco') >= 0,
            $('#trad-texto-origen').value.slice(0, 40));
  $('#idioma-destino').value = 'en';
  $('#idioma-destino').dispatchEvent(new win.Event('change', { bubbles: true }));
  comprobar('el resultado se marca LTR para inglés',
            $('#resultado-traduccion').getAttribute('dir') === 'ltr');
  $('#btn-traduccion').click();
  let listo = false;
  for (let i = 0; i < 180; i++) {
    await espera(500);
    const t = $('#resultado-traduccion').innerText || '';
    if (t.length > 60 && !/llegando|Recuperando/.test(t)) { listo = true; break; }
  }
  comprobar('la traducción real se pinta en el resultado', listo,
            $('#resultado-traduccion').innerText.slice(0, 70));
  /* El texto traducido debe ser la traducción del TEXTO de muestra de arriba
     («¡Choca los cinco! Lo hemos conseguido.»). La comprobación anterior
     esperaba palabras de otro documento («manuscrito», «monastery»…), que ya
     no es el que carga esta batería: quedaba obsoleta y fallaba aunque la
     traducción fuese correcta. */
  comprobar('el texto traducido aparece (campo «traduccion»)',
            /High five|We did it/i.test(
              $('#resultado-traduccion').innerText),
            $('#resultado-traduccion').innerText.slice(0, 90));
  comprobar('aparecen las acciones de exportación',
            $('#trad-acciones-resultado') && !$('#trad-acciones-resultado').hidden);

  // ── 3) expresiones idiomáticas con sus 11 datos ─────────────────────────
  const zona = $('#trad-zona-expresiones');
  const tarjetas = doc.querySelectorAll('.trad-exp-tarjeta');
  comprobar('la zona de expresiones se muestra solo si hay contenido',
            zona && !zona.hidden);
  comprobar('se genera una tarjeta por expresión detectada',
            tarjetas.length === 1, tarjetas.length + ' tarjetas');
  if (tarjetas.length) {
    const txt = tarjetas[0].innerText.replace(/\s+/g, ' ');
    const patrones = ['Significado literal', 'Significado real',
      'Traducción elegida', 'Por qué no', 'Qué significa', 'Justificación',
      'Alternativas', 'coloquial', 'Idiomas', '¡Choca los cinco!'];
    comprobar('la tarjeta explica los 11 datos pedidos',
              patrones.every((p) => new RegExp(p, 'i').test(txt)),
              patrones.filter((p) => !new RegExp(p, 'i').test(txt)).join(', '));
    comprobar('la tarjeta muestra el equivalente natural',
              /High five/.test(txt), txt.slice(0, 110));
  }

  // ── 4) cabecera con el motor usado ──────────────────────────────────────
  comprobar('la cabecera declara el motor y el proveedor',
            /NVIDIA Step 5|Contextual/.test($('#resultado-traduccion').innerText),
            $('#resultado-traduccion').innerText.slice(-70));

  // ── 5) árabe: RTL y escritura ───────────────────────────────────────────
  $('#trad-texto-origen').value = 'La biblioteca guardaba silencio. Nadie encendió la luz.';
  $('#idioma-destino').value = 'ar';
  $('#idioma-destino').dispatchEvent(new win.Event('change', { bubbles: true }));
  comprobar('el resultado se marca RTL para árabe',
            $('#resultado-traduccion').getAttribute('dir') === 'rtl');
  $('#btn-traduccion').click();
  let listoAr = false;
  for (let i = 0; i < 180; i++) {
    await espera(500);
    if (/[\u0600-\u06ff]/.test($('#resultado-traduccion').innerText)) { listoAr = true; break; }
  }
  comprobar('la traducción al árabe contiene escritura árabe', listoAr,
            $('#resultado-traduccion').innerText.slice(0, 60));

  // ── 6) latín: análisis morfológico visible ──────────────────────────────
  $('#trad-texto-origen').value = 'Puella librum legit in bibliotheca magna.';
  $('#idioma-origen').value = 'la';
  $('#idioma-destino').value = 'es';
  $('#btn-traduccion').click();
  const morf = $('#trad-morfologia');
  let morfoOK = false;
  for (let i = 0; i < 180; i++) {
    await espera(500);
    if (morf && !morf.hidden && /Análisis morfológico/.test(morf.innerText)) { morfoOK = true; break; }
  }
  comprobar('el análisis morfológico se muestra para latín', morfoOK,
            morf ? morf.innerText.replace(/\s+/g, ' ').slice(0, 90) : 'sin zona');

  // ── 7) exportación real: el botón pide el fichero al backend ────────────
  let exportoOK = false;
  const _fetchOrig = win.fetch;
  win.fetch = async (url, op) => {
    if (String(url).indexOf('/api/exportar') >= 0) {
      exportoOK = true;
      return new win.Response('datos', { status: 200,
        headers: { 'Content-Type': 'application/pdf' } });
    }
    return _fetchOrig(url, op);
  };
  $('#btn-trad-exportar-pdf').click();
  await espera(2500);
  comprobar('el botón PDF pide el documento real al backend', exportoOK);
  win.fetch = _fetchOrig;

  // ── 8) coordinación: un texto nuevo crea un seguimiento nuevo ───────────
  const _seg = () => win.__tradSeg && win.__tradSeg();
  const genAntes = (_seg() || {}).gen || -1;
  $('#trad-texto-origen').value = 'Otro texto completamente distinto para coordinar.';
  $('#btn-traduccion').click();
  await espera(2500);
  const segObj = _seg();
  comprobar('un texto nuevo crea un seguimiento nuevo',
            segObj && segObj.gen !== genAntes,
            'gen ' + genAntes + ' → ' + (segObj ? segObj.gen : '?'));

  const fallos = OK.filter((x) => !x.cond).length;
  console.log('\n  ═══ DOM Traducción v3.15.1: %d comprobaciones, %d fallos ═══',
              OK.length, fallos);
  process.exit(fallos ? 1 : 0);
}

main().catch((e) => { console.error('  ✗ excepción:', e); process.exit(2); });
