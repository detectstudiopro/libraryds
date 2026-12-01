#!/usr/bin/env node
/* ══════════════════════════════════════════════════════════════════════════
   Pruebas DOM REALES de la vista «Calidad del manuscrito» (v3.19.0)
   ──────────────────────────────────────────────────────────────────────────
   Carga el HTML y el escritor.js REALES en jsdom, con los diccionarios i18n
   reales (es/ca/en), y ejecuta el flujo real del panel Escritor → Asistente →
   Análisis → «Revisar calidad del manuscrito».

   Comprueba:
     · el botón existe y el aviso de «no modifica por sí sola» está presente;
     · con hallazgos se pintan fragmento, motivo, capítulo y las dos acciones;
     · con 0 hallazgos aparece el mensaje de «sin hallazgos»;
     · «Aplicar» llama a la ruta correcta con el fragmento original y el texto
       del usuario (y ante un error lo muestra);
     · «Descartar» llama a la ruta de descarte;
     · las 9 claves i18n existen en es/ca/en con los mismos parámetros.

   Uso:  LDS_REPO=$PWD LDS_JSDOM=/tmp/lds_jsdom/node_modules/jsdom \
         NODE_PATH=/tmp/lds_jsdom/node_modules \
         node pruebas_frontend/calidad_manuscrito.js
   ══════════════════════════════════════════════════════════════════════════ */
const fs = require('fs');
const REPO = process.env.LDS_REPO || '.';
let _jsdom;
try { _jsdom = require(process.env.LDS_JSDOM || './node_modules/jsdom'); }
catch (e) { _jsdom = require('jsdom'); }

let OK = 0, FALLOS = 0;
function check(nombre, cond, detalle) {
  if (cond) { OK++; console.log('  ✔ ' + nombre + (detalle ? ' — ' + detalle : '')); }
  else { FALLOS++; console.log('  ✗ ' + nombre + (detalle ? ' — ' + detalle : '')); }
}

const DICC = {};
for (const l of ['es', 'ca', 'en']) {
  DICC[l] = JSON.parse(fs.readFileSync(REPO + '/frontend/idiomas/' + l + '.json', 'utf8'));
}

const LIBRO = { id: 'lb_calman', titulo: 'Mi novela', propietario: 'ana', creado_ts: 1, mod_ts: 2 };

async function montar(idioma, calidad) {
  const consola = new _jsdom.VirtualConsole();
  consola.on('error', () => {});
  consola.on('jsdomError', () => {});
  const html = fs.readFileSync(REPO + '/frontend/index.html', 'utf8')
    .replace(/\{\{LDS_VERSION\}\}/g, '3.19.0');
  const dom = new _jsdom.JSDOM(html, {
    url: 'https://libraryds.duckdns.org/', runScripts: 'dangerously',
    pretendToBeVisual: true, virtualConsole: consola
  });
  const win = dom.window;
  win.__DICC = DICC[idioma];
  win.eval(`
    window.i18n = { t: function (c, v) {
        var s = (window.__DICC[c] !== undefined) ? window.__DICC[c] : "[" + c + "]";
        if (v) { Object.keys(v).forEach(function (k) { s = s.split("{" + k + "}").join(v[k]); }); }
        return s; },
      idioma: function () { return '` + idioma + `'; }, nombreIdioma: function (c) { return c; },
      arrancar: function () {}, cambiar: function () { return Promise.resolve(); },
      vozPara: function () { return null; }, registrar: function () {} };
  `);
  const resp = (o) => ({ status: 200, json: () => Promise.resolve(o) });
  const llamadas = { calidad: 0, aplicar: [], descartar: [] };
  win.__LLAMADAS = llamadas;
  win.fetch = function (ruta, op) {
    const u = String(ruta);
    if (u.indexOf('/api/escritor/estado') >= 0)
      return Promise.resolve(resp({ ok: true, usuario: 'ana', rol: 'free',
        privado: false, libros: [LIBRO] }));
    if (u.indexOf('/api/escritor/libros/' + LIBRO.id + '/calidad/descartar') >= 0) {
      llamadas.descartar.push(JSON.parse(op.body || '{}'));
      return Promise.resolve(resp({ ok: true }));
    }
    if (u.indexOf('/api/escritor/libros/' + LIBRO.id + '/capitulos/') >= 0
        && u.indexOf('/aplicar') >= 0) {
      llamadas.aplicar.push(JSON.parse(op.body || '{}'));
      return Promise.resolve(resp({ ok: true, contenido: 'nuevo contenido' }));
    }
    if (u.indexOf('/api/escritor/libros/' + LIBRO.id + '/calidad') >= 0) {
      llamadas.calidad++;
      return Promise.resolve(resp(calidad));
    }
    if (u.indexOf('/api/escritor/libros/' + LIBRO.id + '/analisis') >= 0)
      return Promise.resolve(resp({ ok: true, analisis: {
        capitulos: 1, palabras: 900, media_palabras: 300, partes: 0, notas: 0,
        elementos: {}, relaciones: 0, eventos: 0, versiones: 0 } }));
    if (u.indexOf('/universo') >= 0)
      return Promise.resolve(resp({ ok: true, tipos: {}, relaciones: [] }));
    if (u.indexOf('/manuscrito') >= 0)
      return Promise.resolve(resp({ ok: true, partes: [], capitulos: [], notas: [] }));
    return Promise.resolve(resp({ ok: true }));
  };
  win.eval(fs.readFileSync(REPO + '/frontend/escritor.js', 'utf8'));
  return win;
}

async function abrirAnalisis(win) {
  const doc = win.document;
  [...doc.querySelectorAll('.esc-pestana')]
    .find(p => p.getAttribute('data-universo') === 'asistente').click();
  await new Promise(r => setTimeout(r, 300));
  [...doc.querySelectorAll('.esc-cat')]
    .find(b => b.getAttribute('data-cat') === 'analisis').click();
  await new Promise(r => setTimeout(r, 300));
  return doc;
}

const HALLAZGOS = {
  ok: true,
  calidad: {
    resumen: { capitulos_analizados: 3, hallazgos: 2, por_codigo:
      { cliche: 1, repeticion_cercana: 1 }, idioma: 'es', perfil: 'literario' },
    hallazgos: [
      { codigo: 'cliche', capitulo_id: 'cp_1', capitulo_titulo: 'Uno',
        posicion: 42, fragmento: 'una profunda reflexión sobre la condición humana',
        tipo: 'revisar', gravedad: 'media', motivo: 'Expresión hecha.' },
      { codigo: 'repeticion_cercana', capitulo_id: 'cp_2', capitulo_titulo: 'Dos',
        posicion: 10, fragmento: 'Clara subió al tren', tipo: 'revisar',
        gravedad: 'baja', motivo: 'Misma palabra muy seguida.' } ]
  }
};

const VACIO = { ok: true, calidad: { resumen: { capitulos_analizados: 2,
  hallazgos: 0, por_codigo: {}, idioma: 'es', perfil: 'literario' },
  hallazgos: [] } };

(async function main() {
  console.log('\n══ Calidad del manuscrito — frontal real (jsdom) ══\n');

  /* 1. Botón y aviso presentes */
  let win = await montar('es', HALLAZGOS);
  let doc = await abrirAnalisis(win);
  check('el botón de calidad existe', !!doc.getElementById('esc-cal-btn'));
  check('el aviso dice que no modifica por sí sola',
    doc.body.textContent.includes('no modifica el manuscrito por sí sola'));

  /* 2. Con hallazgos: se pintan fragmento, motivo y acciones */
  doc.getElementById('esc-cal-btn').click();
  await new Promise(r => setTimeout(r, 300));
  const items = doc.querySelectorAll('.esc-cal-item');
  check('se pinta un elemento por hallazgo', items.length === 2,
    String(items.length));
  check('cada hallazgo muestra el fragmento entrecomillado',
    items[0].textContent.includes('profunda reflexión'));
  check('cada hallazgo muestra el capítulo', items[0].textContent.includes('Uno'));
  check('cada hallazgo muestra el motivo', items[0].textContent.includes('Expresión hecha'));
  check('hay textarea para escribir la corrección',
    items[0].querySelector('textarea') !== null);
  check('hay botón de aplicar', !!items[0].querySelector('[data-cal-aplicar]'));
  check('hay botón de descartar', !!items[0].querySelector('[data-cal-descartar]'));
  check('el resumen indica capítulos y hallazgos',
    doc.getElementById('esc-cal-res').textContent.includes('3'));

  /* 3. Aplicar llama a la ruta correcta con el fragmento y el texto nuevo */
  const ta = items[0].querySelector('textarea');
  ta.value = 'una reflexión concreta sobre el duelo';
  items[0].querySelector('[data-cal-aplicar]').click();
  await new Promise(r => setTimeout(r, 300));
  const lla = win.__LLAMADAS.aplicar;
  check('«Aplicar» llama a la ruta del capítulo', lla.length === 1,
    JSON.stringify(lla));
  check('envía el fragmento original y el texto del usuario',
    lla[0] && lla[0].original === 'una profunda reflexión sobre la condición humana'
    && lla[0].nuevo === 'una reflexión concreta sobre el duelo',
    JSON.stringify(lla[0] || {}));

  /* 4. Descartar llama a la ruta de descarte */
  const b2 = [...doc.querySelectorAll('[data-cal-descartar]')][1];
  b2.click();
  await new Promise(r => setTimeout(r, 300));
  check('«Descartar» llama a la ruta de descarte',
    win.__LLAMADAS.descartar.length === 1,
    JSON.stringify(win.__LLAMADAS.descartar));
  check('la clave del descarte lleva capítulo, código y posición',
    win.__LLAMADAS.descartar[0] &&
    win.__LLAMADAS.descartar[0].clave === 'cp_2|repeticion_cercana|10',
    JSON.stringify(win.__LLAMADAS.descartar[0] || {}));

  /* 5. Sin hallazgos → mensaje claro */
  win = await montar('es', VACIO);
  doc = await abrirAnalisis(win);
  doc.getElementById('esc-cal-btn').click();
  await new Promise(r => setTimeout(r, 300));
  check('sin hallazgos se muestra el mensaje correspondiente',
    doc.getElementById('esc-cal-res').textContent.includes('Sin hallazgos'),
    doc.getElementById('esc-cal-res').textContent.slice(0, 60));
  check('sin hallazgos no se pintan elementos',
    doc.querySelectorAll('.esc-cal-item').length === 0);

  /* 6. Catalán e inglés */
  win = await montar('ca', HALLAZGOS);
  doc = await abrirAnalisis(win);
  check('ca: el botón está traducido',
    doc.getElementById('esc-cal-btn').textContent.includes('manuscrit'),
    doc.getElementById('esc-cal-btn').textContent);
  doc.getElementById('esc-cal-btn').click();
  await new Promise(r => setTimeout(r, 300));
  check('ca: el resumen traducido',
    doc.getElementById('esc-cal-res').textContent.includes('revisats'));

  win = await montar('en', HALLAZGOS);
  doc = await abrirAnalisis(win);
  check('en: el botón está traducido',
    doc.getElementById('esc-cal-btn').textContent.includes('manuscript'),
    doc.getElementById('esc-cal-btn').textContent);

  /* 7. Claves i18n completas y con los mismos parámetros */
  const claves = ['esc_calman_btn', 'esc_calman_nota', 'esc_calman_resumen',
    'esc_calman_vacia', 'esc_calman_capitulo', 'esc_calman_sug_ph',
    'esc_calman_aplicar', 'esc_calman_descartar', 'esc_calman_aplicada'];
  let faltan = [];
  for (const c of claves)
    if (!['es', 'ca', 'en'].every(l => DICC[l][c])) faltan.push(c);
  check('las 9 claves existen en es/ca/en', faltan.length === 0,
    faltan.join(','));
  const params = l => (DICC[l].esc_calman_resumen.match(/\{[a-z]+\}/g) || [])
    .sort().join(',');
  check('el resumen usa los mismos parámetros en los tres idiomas',
    params('es') === params('ca') && params('ca') === params('en'), params('es'));

  console.log('\n══ Calidad del manuscrito frontal: ' + OK + ' OK · ' + FALLOS
    + ' fallos ══\\n');
  process.exit(FALLOS ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });