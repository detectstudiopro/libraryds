#!/usr/bin/env node
/* ══════════════════════════════════════════════════════════════════════════
   Pruebas DOM REALES de la capa de calidad «No AI Slop» en ESCRITOR (v3.18.0)
   ──────────────────────────────────────────────────────────────────────────
   Carga el HTML y el escritor.js REALES en jsdom, con el diccionario i18n real
   (es/ca/en), y ejecuta el flujo real de la pestaña Escritor → Asistente →
   Consultas: rellenar la pregunta, enviar y comprobar el DOM.

   Comprueba:
     · sin bloque `calidad` en la respuesta → NO aparece ninguna nota;
     · con `cambios > 0` → aparece la nota traducida (es/ca/en) con el número;
     · con `revisado: true, cambios: 0` → tampoco aparece la nota;
     · la nota se reemplaza (no se acumula) en una segunda consulta;
     · la respuesta del motor se muestra igual que antes (sin regresión);
     · las dos claves i18n existen en los tres idiomas con el mismo parámetro.

   Uso:  LDS_REPO=$PWD LDS_JSDOM=/tmp/lds_jsdom/node_modules/jsdom \
         NODE_PATH=/tmp/lds_jsdom/node_modules \
         node pruebas_frontend/calidad_escritor.js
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

const LIBRO = { id: 'lb_cal', titulo: 'Mi novela', propietario: 'ana',
                creado_ts: 1, mod_ts: 2 };

async function montar(idioma, respuesta) {
  const consola = new _jsdom.VirtualConsole();
  consola.on('error', () => {});
  const html = fs.readFileSync(REPO + '/frontend/index.html', 'utf8')
    .replace(/\{\{LDS_VERSION\}\}/g, '3.18.0');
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
  const respJson = (o) => ({ status: 200, json: () => Promise.resolve(o) });
  win.fetch = function (ruta) {
    const u = String(ruta);
    if (u.indexOf('/api/escritor/estado') >= 0)
      return Promise.resolve(respJson({ ok: true, usuario: 'ana', rol: 'free',
        privado: false, libros: [LIBRO] }));
    if (u.indexOf('/api/escritor/ia/') >= 0)
      return Promise.resolve(respJson(respuesta));
    if (u.indexOf('/universo') >= 0)
      return Promise.resolve(respJson({ ok: true, tipos: {}, relaciones: [] }));
    if (u.indexOf('/manuscrito') >= 0)
      return Promise.resolve(respJson({ ok: true, partes: [], capitulos: [], notas: [] }));
    return Promise.resolve(respJson({ ok: true }));
  };
  win.eval(fs.readFileSync(REPO + '/frontend/escritor.js', 'utf8'));
  return win;
}

async function consultar(win) {
  const doc = win.document;
  const tab = [...doc.querySelectorAll('.esc-pestana')]
    .find(p => p.getAttribute('data-universo') === 'asistente');
  tab.click();
  await new Promise(r => setTimeout(r, 300));
  const cat = [...doc.querySelectorAll('.esc-cat')]
    .find(b => b.getAttribute('data-cat') === 'consultas');
  cat.click();
  await new Promise(r => setTimeout(r, 300));
  const ta = doc.getElementById('esc-ia-q');
  ta.value = '¿Cómo es el clímax?';
  doc.getElementById('esc-ia-enviar').click();
  await new Promise(r => setTimeout(r, 600));
  return doc;
}

const RESPUESTA = 'La escena del gimnasio cierra con una pregunta sin respuesta.';

(async function main() {
  console.log('\n══ Capa de calidad «No AI Slop» en Escritor — frontal real ══\n');

  /* 1. sin bloque calidad → ninguna nota */
  let win = await montar('es', { ok: true, respuesta: RESPUESTA, motor: 'groq' });
  let doc = await consultar(win);
  const caja = doc.getElementById('esc-ia-resp');
  check('la respuesta del motor se muestra', caja.textContent.includes(RESPUESTA));
  check('sin bloque calidad: no aparece ninguna nota',
        !caja.querySelector('.esc-ia-calidad'), caja.textContent.slice(0, 50));

  /* 2. con cambios > 0 → nota traducida (es) */
  win = await montar('es', { ok: true, respuesta: RESPUESTA, motor: 'groq',
    calidad: { revisado: true, cambios: 3, avisos: 0, perfil: 'literario',
               hallazgos: [] } });
  doc = await consultar(win);
  let caja2 = doc.getElementById('esc-ia-resp');
  let nota = caja2.querySelector('.esc-ia-calidad');
  check('con mejoras: aparece la nota', !!nota);
  if (nota) {
    check('la nota dice «Capa de calidad»', /Capa de calidad/.test(nota.textContent),
          nota.textContent.slice(0, 40));
    check('la nota indica 3 mejoras', /3 mejora/.test(nota.textContent),
          nota.textContent.slice(0, 90));
    check('la nota va DESPUÉS de la respuesta',
          caja2.textContent.indexOf(RESPUESTA)
          < caja2.textContent.indexOf('Capa de calidad'));
  }

  /* 3. catalán e inglés */
  win = await montar('ca', { ok: true, respuesta: RESPUESTA, motor: 'groq',
    calidad: { revisado: true, cambios: 2, avisos: 0, perfil: 'literario',
               hallazgos: [] } });
  doc = await consultar(win);
  nota = doc.querySelector('#esc-ia-resp .esc-ia-calidad');
  check('ca: nota traducida', nota && /Capa de qualitat/.test(nota.textContent)
        && /2 millora/.test(nota.textContent),
        nota ? nota.textContent.slice(0, 70) : 'sin nota');

  win = await montar('en', { ok: true, respuesta: RESPUESTA, motor: 'groq',
    calidad: { revisado: true, cambios: 2, avisos: 0, perfil: 'literario',
               hallazgos: [] } });
  doc = await consultar(win);
  nota = doc.querySelector('#esc-ia-resp .esc-ia-calidad');
  check('en: nota traducida', nota && /Quality layer/.test(nota.textContent)
        && /2 quality improvement/.test(nota.textContent),
        nota ? nota.textContent.slice(0, 70) : 'sin nota');

  /* 4. revisado pero sin cambios → ninguna nota */
  win = await montar('es', { ok: true, respuesta: RESPUESTA, motor: 'groq',
    calidad: { revisado: true, cambios: 0, avisos: 1, perfil: 'literario',
               hallazgos: [] } });
  doc = await consultar(win);
  check('revisado sin cambios: ninguna nota',
        !doc.querySelector('#esc-ia-resp .esc-ia-calidad'));
  check('revisado sin cambios: la respuesta sigue visible',
        doc.getElementById('esc-ia-resp').textContent.includes(RESPUESTA));

  /* 5. la nota se sustituye, no se acumula */
  let llamadas = 0;
  const win2 = await montar('es', { ok: true, respuesta: RESPUESTA, motor: 'groq',
    calidad: { revisado: true, cambios: 2, avisos: 0, perfil: 'literario',
               hallazgos: [] } });
  doc = await consultar(win2);
  doc.getElementById('esc-ia-q').value = 'Otra pregunta';
  doc.getElementById('esc-ia-enviar').click();
  await new Promise(r => setTimeout(r, 600));
  check('segunda consulta: sigue habiendo UNA sola nota',
        doc.querySelectorAll('#esc-ia-resp .esc-ia-calidad').length === 1,
        String(doc.querySelectorAll('#esc-ia-resp .esc-ia-calidad').length));

  /* 6. claves i18n: existencia y paridad de parámetros */
  for (const c of ['esc_calidad_titulo', 'esc_calidad_nota']) {
    check('clave ' + c + ' en es/ca/en',
          ['es', 'ca', 'en'].every(l => DICC[l][c]));
  }
  const params = l => (DICC[l].esc_calidad_nota.match(/\{[a-z]+\}/g) || []).sort().join(',');
  check('mismo parámetro ({n}) en los tres idiomas',
        params('es') === params('ca') && params('ca') === params('en'), params('es'));

  console.log('\n══ Calidad Escritor frontal: ' + OK + ' OK · ' + FALLOS + ' fallos ══\n');
  process.exit(FALLOS ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });