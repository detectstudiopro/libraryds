/* Verifica la pantalla de acceso REAL (auth.js de produccion) contra el estado
   REAL de produccion (/api/auth/oauth/estado en vivo). */
const fs = require('fs');
let _jsdom;
try { _jsdom = require(process.env.LDS_JSDOM || './node_modules/jsdom'); }
catch (e) { _jsdom = require(process.env.LDS_JSDOM || 'jsdom'); }
const { JSDOM, VirtualConsole } = _jsdom;
const REPO = process.env.LDS_REPO || '.';
const BASE = 'https://libraryds.duckdns.org';
const https = require('https');
function get(ruta) {
  return new Promise((ok, err) => {
    https.get(BASE + ruta, { headers: { 'User-Agent': 'verificacion-despliegue' } }, res => {
      let b = ''; res.on('data', d => b += d); res.on('end', () => ok({ status: res.statusCode, body: b }));
    }).on('error', err);
  });
}
(async () => {
  const consola = new VirtualConsole(); consola.on('error', () => {});
  const dom = new JSDOM(fs.readFileSync(REPO + '/frontend/index.html', 'utf8'),
    { url: BASE + '/', runScripts: 'dangerously', pretendToBeVisual: true, virtualConsole: consola });
  const win = dom.window;
  // estado REAL de produccion
  const est = await get('/api/auth/oauth/estado');
  const proveedores = JSON.parse(est.body).proveedores;
  console.log('  estado real de produccion:', JSON.stringify(proveedores));
  // sesion: no autenticada → se pinta la pantalla de acceso
  win.eval(`
    window.i18n = { t: function (c) { return (window.__DICC && window.__DICC[c] !== undefined) ? window.__DICC[c] : "[" + c + "]"; },
      idioma: function () { return 'es'; }, nombreIdioma: function (c) { return c; },
      arrancar: function () {}, cambiar: function () { return Promise.resolve(); },
      vozPara: function () { return null; } };
    // Producción: script.js define _t en el ámbito léxico global y auth.js lo
    // usa al renderizar. Esta prueba no carga script.js: MISMO atajo.
    var _t = function (clave, campos) {
      return window.i18n ? window.i18n.t(clave, campos) : clave;
    };
    window.__prov = ${JSON.stringify(proveedores)};
  `);
  win.__DICC = JSON.parse((await get('/idiomas/es.json')).body);
  win.fetch = function (ruta) {
    const u = String(ruta);
    if (u.indexOf('/api/auth/oauth/estado') >= 0)
      return Promise.resolve({ status: 200, json: () => Promise.resolve({ ok: true, proveedores: win.__prov, smtp: false }) });
    if (u.indexOf('/api/auth/session') >= 0)
      return Promise.resolve({ status: 200, json: () => Promise.resolve({ autenticado: false }) });
    return Promise.resolve({ status: 200, json: () => Promise.resolve({}) });
  };
  win.eval(fs.readFileSync(REPO + '/frontend/auth.js', 'utf8'));
  await new Promise(r => setTimeout(r, 1500));
  const d = win.document;
  const vis = id => { const e = d.getElementById(id); return (!e || e.style.display === 'none') ? 'oculto' : 'visible'; };
  const zona = d.getElementById('lds-oauth-zona');
  console.log('  zona de acceso:', vis('lds-oauth-zona'));
  console.log('  boton Google     :', vis('lds-oauth-google'), '·', (d.getElementById('lds-oauth-google') || {}).textContent || '-');
  console.log('  boton Microsoft  :', vis('lds-oauth-microsoft'), '·', (d.getElementById('lds-oauth-microsoft') || {}).textContent || '-');
  console.log('  textos de "pendiente/construccion":', ((zona || {innerHTML:''}).innerHTML.match(/pendiente|construcc/gi) || []).length);
  process.exit(0);
})();
