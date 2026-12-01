/* Zona de acceso: botones solo si el proveedor está activo, sin «pendiente». */
const fs = require('fs');
/* Requiere jsdom:  npm install jsdom   (o LDS_JSDOM=/ruta/a/jsdom).
   Es una dependencia de PRUEBA del frontal, no de la aplicación. */
let _jsdom;
try { _jsdom = require(process.env.LDS_JSDOM || './node_modules/jsdom'); }
catch (e) { _jsdom = require(process.env.LDS_JSDOM || 'jsdom'); }
const { JSDOM, VirtualConsole } = _jsdom;
const REPO = process.env.LDS_REPO || '.';
let fallos = 0;
const check = (n, c, d) => { console.log('  ' + (c ? '✔' : '✗') + ' ' + n + (c ? '' : ' — ' + (d || ''))); if (!c) fallos++; };

async function montar(proveedores) {
  const consola = new VirtualConsole();
  consola.on('error', () => {});
  const html = fs.readFileSync(REPO + '/frontend/index.html', 'utf8');
  const dom = new JSDOM(html, { url: 'http://127.0.0.1:5402/', runScripts: 'dangerously',
    pretendToBeVisual: true, virtualConsole: consola });
  const win = dom.window;
  win.eval(`
    window.__prov = ${JSON.stringify(proveedores)};
    window.i18n = { t: function (c) { return c; }, idioma: function () { return 'es'; },
      nombreIdioma: function (c) { return c; }, arrancar: function () {},
      cambiar: function () { return Promise.resolve(); }, vozPara: function () { return null; } };
    // Producción: script.js define _t en el ámbito léxico global y auth.js lo
    // usa al renderizar (por eso index.html carga script.js antes). Esta
    // prueba no carga script.js: se inyecta el MISMO atajo (entorno de pruebas).
    var _t = function (clave, campos) {
      return window.i18n ? window.i18n.t(clave, campos) : clave;
    };
  `);
  try { win.eval(fs.readFileSync(REPO + '/frontend/i18n.js', 'utf8')); } catch (e) {}
  var __prov = proveedores;
  win.fetch = function (ruta) {
    if (String(ruta).indexOf('/api/auth/oauth/estado') >= 0) {
      return Promise.resolve({ status: 200, json: function () {
        return Promise.resolve({ ok: true, proveedores: __prov, smtp: false }); } });
    }
    return Promise.resolve({ status: 200, json: function () { return Promise.resolve({}); } });
  };
  try { win.eval(fs.readFileSync(REPO + '/frontend/auth.js', 'utf8')); } catch (e) {}
  win.eval(`
    window.api = function (ruta) {
      if (ruta === '/api/auth/oauth/estado') {
        return Promise.resolve({ status: 200, datos: { proveedores: window.__prov, smtp: false } });
      }
      return Promise.resolve({ status: 200, datos: {} });
    };
    if (typeof arrancar === 'function') { try { arrancar(); } catch (e) {} }
  `);
  await new Promise(r => setTimeout(r, 200));
  return win;
}
const vis = (win, id) => { const el = win.document.getElementById(id);
  return (!el || (el.style && el.style.display === 'none')) ? 'oculto' : 'visible'; };

(async () => {
  console.log('  ═══ zona de acceso (auth.js real) ═══');
  let w = await montar({ google: false, microsoft: false, apple: false });
  check('sin proveedores: la zona se oculta', vis(w, 'lds-oauth-zona') === 'oculto');
  w = await montar({ google: true, microsoft: false, apple: false });
  check('con Google activo: botón de Google visible', vis(w, 'lds-oauth-google') === 'visible', vis(w, 'lds-oauth-google'));
  check('con Google activo: Microsoft sigue oculto', vis(w, 'lds-oauth-microsoft') === 'oculto');
  w = await montar({ google: true, microsoft: true, apple: false });
  check('con Microsoft activo: su botón es visible', vis(w, 'lds-oauth-microsoft') === 'visible', vis(w, 'lds-oauth-microsoft'));
  check('con Microsoft activo: dice «Continuar con Microsoft»',
    (w.document.getElementById('lds-oauth-microsoft').textContent || '').indexOf('Continuar con Microsoft') >= 0);
  w = await montar({ google: true, microsoft: true, apple: false });
  const zona = (w.document.getElementById('lds-oauth-zona') || { innerHTML: '' }).innerHTML;
  check('nunca aparece «Pendiente de configurar»', zona.indexOf('Pendiente') < 0);
  check('nunca aparece «construcción»', /construcci/i.test(zona) === false);
  check('Apple no aparece en la zona pública', zona.indexOf('apple') < 0 && zona.indexOf('Apple') < 0);
  check('Google se mantiene', zona.indexOf('lds-oauth-google') >= 0);
  console.log('  ═══ ' + (fallos ? fallos + ' FALLOS' : 'zona de acceso correcta') + ' ═══');
  process.exit(fallos ? 1 : 0);
})();
