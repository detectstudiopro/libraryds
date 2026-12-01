#!/usr/bin/env node
/* ══════════════════════════════════════════════════════════════════════════
   Pruebas DOM REALES de la capa de calidad «No AI Slop» (v3.17.0) — LibraryDS
   ──────────────────────────────────────────────────────────────────────────
   Carga el HTML REAL y el script.js REAL del repositorio en jsdom, con el
   diccionario i18n real (es/ca/en), y ejecuta el renderizador real del panel
   «Análisis IA» (renderAnalisisIA) con:

     · un informe SIN revisión   → no debe aparecer ninguna nota de calidad;
     · un informe CON Cambios    → debe aparecer la nota traducida (es/ca/en);
     · un informe con calidad revisada pero 0 cambios → nota tampoco.

   Comprueba también que la clave i18n existe en los tres idiomas con el
   mismo número de parámetros ({n}).

   Uso:  LDS_REPO=$PWD LDS_JSDOM=/tmp/lds_jsdom/node_modules/jsdom \
         node pruebas_frontend/calidad_ia.js
   ══════════════════════════════════════════════════════════════════════════ */
const fs = require('fs');
const REPO = process.env.LDS_REPO || '.';
let _jsdom;
try { _jsdom = require(process.env.LDS_JSDOM || './node_modules/jsdom'); }
catch (e) { _jsdom = require('jsdom'); }

let OK = 0, FALLOS = 0;
function ok(nombre, cond, detalle) {
  if (cond) { OK++; console.log('  ✔ ' + nombre + (detalle ? ' — ' + detalle : '')); }
  else { FALLOS++; console.log('  ✗ ' + nombre + (detalle ? ' — ' + detalle : '')); }
}

const DICC = {};
for (const l of ['es', 'ca', 'en']) {
  DICC[l] = JSON.parse(fs.readFileSync(REPO + '/frontend/idiomas/' + l + '.json', 'utf8'));
}

async function montar(idioma) {
  const consola = new _jsdom.VirtualConsole();
  consola.on('error', () => {});
  consola.on('jsdomError', () => {});
  const html = fs.readFileSync(REPO + '/frontend/index.html', 'utf8')
    .replace(/\{\{LDS_VERSION\}\}/g, '3.17.0');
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
  // script.js real (jsdom no carga ficheros externos)
  const js = fs.readFileSync(REPO + '/frontend/script.js', 'utf8');
  win.eval(js);
  return win;
}

const INFORME = {
  categoria: 'humano', probabilidad_humano: 62, probabilidad_ambiguo: 26,
  probabilidad_ia: 12, confianza: 58,
  motivo: 'El texto alterna frases de 6 a 22 palabras y usa 14 conectores.',
  indicadores: { variabilidad_frases: 0.62 },
  evidencias: [{ texto: 'La repetición de «y» abre 9 oraciones.', fragmento: 'y … y …' }],
  limitaciones: ['La estimación no es un veredicto de autoría.'],
  proveedor: 'heurística local'
};

(async function main() {
  console.log('\n══ Capa de calidad «No AI Slop» — frontal real (jsdom) ══\n');

  // ── 1. informe sin bloque calidad → ninguna nota ─────────────────────
  let win = await montar('es');
  win.renderAnalisisIA(JSON.parse(JSON.stringify(INFORME)));
  let html = win.document.getElementById('ia-informe').innerHTML;
  ok('sin calidad: no aparece nota de calidad',
     !html.includes('ia-calidad') && !html.includes('Capa de calidad'), html.slice(0, 60));
  ok('sin calidad: el informe se pinta igual',
     html.includes('heurística local'));

  // ── 2. informe con cambios → nota traducida (es) ─────────────────────
  const CON_CAMBIOS = JSON.parse(JSON.stringify(INFORME));
  CON_CAMBIOS.calidad = { revisado: true, cambios: 2,
                          hallazgos: [{ codigo: 'relleno', donde: 'motivo' }],
                          idioma: 'es' };
  win.renderAnalisisIA(CON_CAMBIOS);
  html = win.document.getElementById('ia-informe').innerHTML;
  ok('con cambios (es): aparece la nota', html.includes('ia-calidad'));
  ok('con cambios (es): dice «Capa de calidad»',
     html.includes('Capa de calidad'));
  ok('con cambios (es): indica el número de mejoras (2)',
     html.includes('2 mejora'), html.match(/2 mejora[^<]*/));
  ok('con cambios (es): aclara que las cifras no cambian',
     html.includes('no cambian'));

  // ── 3. mismo informe en catalán e inglés ─────────────────────────────
  win = await montar('ca');
  win.renderAnalisisIA(JSON.parse(JSON.stringify(CON_CAMBIOS)));
  html = win.document.getElementById('ia-informe').innerHTML;
  ok('con cambios (ca): nota traducida',
     html.includes('Capa de qualitat') && html.includes('2 millora'), html.slice(0, 80));

  win = await montar('en');
  win.renderAnalisisIA(JSON.parse(JSON.stringify(CON_CAMBIOS)));
  html = win.document.getElementById('ia-informe').innerHTML;
  ok('con cambios (en): nota traducida',
     html.includes('Quality layer') && html.includes('2 quality improvement'));

  // ── 4. revisado pero sin cambios → nota tampoco ──────────────────────
  win = await montar('es');
  const SIN_CAMBIOS = JSON.parse(JSON.stringify(INFORME));
  SIN_CAMBIOS.calidad = { revisado: true, cambios: 0, hallazgos: [], idioma: 'es' };
  win.renderAnalisisIA(SIN_CAMBIOS);
  html = win.document.getElementById('ia-informe').innerHTML;
  ok('revisado sin cambios: ninguna nota', !html.includes('ia-calidad'));

  // ── 5. claves i18n: existencia y paridad de parámetros ───────────────
  const claves = ['ia_calidad_titulo', 'ia_calidad_nota'];
  for (const c of claves) {
    ok('clave ' + c + ' en es/ca/en',
       ['es', 'ca', 'en'].every(l => DICC[l][c]));
  }
  const params = l => (DICC[l].ia_calidad_nota.match(/\{[a-z]+\}/g) || []).sort().join(',');
  ok('mismo parámetro ({n}) en los tres idiomas',
     params('es') === params('ca') && params('ca') === params('en'), params('es'));

  console.log('\n══ Calidad IA frontal: ' + OK + ' OK · ' + FALLOS + ' fallos ══\n');
  process.exit(FALLOS ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });