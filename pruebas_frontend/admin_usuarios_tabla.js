#!/usr/bin/env node
/* ══════════════════════════════════════════════════════════════════════════
   Regresión de MAQUETACIÓN del panel de Administración (v3.23.2/v3.23.3)
   ──────────────────────────────────────────────────────────────────────────
   Defecto medido por el propietario (25/11/2026, captura del móvil): la tabla
   de usuarios se salía del cuadro del panel («Servidor»), con el correo y las
   acciones desbordados. La tabla no tenía `table-layout` fijo ni límites por
   columna, así que el selector + el botón + la papelera imponían su ancho.

   Esta prueba carga el `auth.js` real, monta la sesión de administrador con un
   servidor simulado y comprueba que NADA se sale del cuadro:

     · `table-layout: fixed` con `<colgroup>` (cinco columnas definidas);
     · un envoltorio con `overflow-x: auto` (si algo fallara, desplaza DENTRO
       del cuadro, no fuera);
     · `overflow-wrap` en todas las celdas (correos y nombres largos envuelven);
     · la celda de acciones acepta dos líneas (`white-space: normal`);
     · los textos largos del panel (la URI de callback de OAuth en <code>,
       las notas de Google/Microsoft) envuelven gracias a la regla de
       `style.css` (v3.23.3);

   y, con datos REALES de la app —incluido un correo larguísimo y un nombre de
   usuario enorme—:

     · el HTML sigue bien formado y ESCAPADO (nada de inyección);
     · no queda ninguna celda sin style de ajuste.

   Requiere jsdom: LDS_JSDOM=/ruta/a/jsdom.
   Uso: node pruebas_frontend/admin_usuarios_tabla.js
   ══════════════════════════════════════════════════════════════════════════ */
const fs = require('fs');
let _jsdom;
try { _jsdom = require(process.env.LDS_JSDOM || './node_modules/jsdom'); }
catch (e) { _jsdom = require(process.env.LDS_JSDOM || 'jsdom'); }
const { JSDOM, VirtualConsole } = _jsdom;
const REPO = process.env.LDS_REPO || '.';
let fallos = 0, hechas = 0;
const check = (n, c, d) => { hechas++;
  console.log('  ' + (c ? '✔' : '✗') + ' ' + n + (c ? '' : ' — ' + (d || '')));
  if (!c) fallos++; };
const espera = ms => new Promise(r => setTimeout(r, ms));

const DICC = JSON.parse(fs.readFileSync(REPO + '/frontend/idiomas/es.json', 'utf8'));

/* Usuarios reales de la app, más dos bestias para forzar el desborde. */
const USUARIOS = [
  { id: 'u1', usuario: 'albertruiz', email: 'usuario@example.test',
    rol: 'admin', estado: 'activo', creado: '2026-11-07' },
  { id: 'u2', usuario: 'persona_fba941f1e33c', email: 'usuario@example.test',
    rol: 'pro', estado: 'activo', creado: '2026-11-12' },
  { id: 'u3', usuario: 'x'.repeat(48), email: 'y'.repeat(60) + '@example.test',
    rol: 'free', estado: 'bloqueado', creado: '2026-11-20' },
  { id: 'u4', usuario: '<script>alert(1)</script>',
    email: '" onfocus="alert(2)" x="', rol: 'free', estado: 'activo',
    creado: '2026-11-20' },
  { id: 'u5', usuario: "l'apostrofe", email: "x'onvalid='alert(9)'@example.test",
    rol: 'free', estado: 'activo', creado: '2026-11-20' }
];

(async () => {
  console.log('  ═══ la tabla de usuarios no se sale del cuadro ═══');
  const consola = new VirtualConsole();
  consola.on('error', () => {});
  const html = fs.readFileSync(REPO + '/frontend/index.html', 'utf8');
  const dom = new JSDOM(html, { url: 'https://libraryds.duckdns.org/',
    runScripts: 'dangerously', pretendToBeVisual: true, virtualConsole: consola });
  const win = dom.window;
  win.__DICC = DICC;
  win.eval(`
    window.i18n = { t: function (c) { return (window.__DICC[c] !== undefined)
        ? window.__DICC[c] : "[" + c + "]"; },
      idioma: function () { return 'es'; }, nombreIdioma: function (c) { return c; },
      arrancar: function () {}, cambiar: function () { return Promise.resolve(); },
      vozPara: function () { return null; }, registrar: function () {} };
    // Producción: script.js define _t en el ámbito léxico global y auth.js lo
    // usa al renderizar. Esta prueba no carga script.js: MISMO atajo.
    var _t = function (clave, campos) {
      return window.i18n ? window.i18n.t(clave, campos) : clave;
    };
  `);
  win.sessionStorage.setItem('lds_sesion', '1');
  win.confirm = () => true;
  const resp = o => ({ status: 200, json: () => Promise.resolve(o) });
  win.fetch = function (ruta, opciones) {
    const u = String(ruta);
    // Sesión de ADMINISTRADOR (igual que en admin_ia.js): sin ella el panel de
    // servidor no se pinta y la prueba no comprobaría nada.
    if (u.indexOf('/api/auth/session') >= 0)
      return Promise.resolve({ status: 200, json: () => Promise.resolve(
        { autenticado: true, usuario: 'admin', rol: 'admin' }) });
    if (u.indexOf('/api/admin/estado') >= 0)
      return Promise.resolve(resp({ ok: true, usuarios: USUARIOS,
                                    sesiones_activas: 64 }));
    if (u.indexOf('/api/admin/usuarios') >= 0)
      return Promise.resolve(resp({ ok: true, usuarios: USUARIOS }));
    if (u.indexOf('/api/admin/ia') >= 0)
      /* La sección «Gestionar no...» (IA) se pinta en el mismo panel: sin su
         estado, auth.js se rompe antes de llegar a la tabla de usuarios. */
      return Promise.resolve(resp({ ok: true,
        proveedores: { groq: { activo: true, configurada_por_admin: false } },
        estilometria_local: { activo: true }, traduccion: { activo: true },
        stirling_pdf: { activo: false }, modelos: [] }));
    if (u.indexOf('/api/admin/claves') >= 0)
      return Promise.resolve(resp({ ok: true, claves: [] }));
    if (u.indexOf('/api/admin/pro/solicitudes') >= 0)
      return Promise.resolve(resp({ ok: true, solicitudes: [] }));
    return Promise.resolve(resp({ ok: false, error: 'acceso sin autenticar' }));
  };
  try { win.eval(fs.readFileSync(REPO + '/frontend/auth.js', 'utf8')); }
  catch (e) { check('auth.js se evalúa sin error', false, e.message); return; }
  win.document.dispatchEvent(new win.Event('DOMContentLoaded', { bubbles: true }));
  await espera(900);

  const tabla = win.document.querySelector('#lds-srv-usuarios table');
  check('la tabla de usuarios se pinta', !!tabla);
  if (!tabla) return;

  const estilo = tabla.getAttribute('style') || '';
  check('table-layout: fixed (las columnas respetan el cuadro)',
        /table-layout\s*:\s*fixed/.test(estilo), estilo);
  check('cinco columnas definidas con <colgroup>',
        tabla.querySelectorAll('colgroup col').length === 5,
        String(tabla.querySelectorAll('colgroup col').length));

  const envoltorio = tabla.parentElement;
  check('hay envoltorio con overflow-x: auto (desplaza DENTRO, no fuera)',
        envoltorio && envoltorio.tagName === 'DIV'
        && /overflow-x\s*:\s*auto/.test(envoltorio.getAttribute('style') || ''),
        envoltorio && envoltorio.getAttribute('style'));

  const celdas = tabla.querySelectorAll('td');
  const conWrap = [...celdas].filter(td =>
    /overflow-wrap/.test(td.getAttribute('style') || '')).length;
  check('todas las celdas envuelven (correos y nombres largos)',
        celdas.length > 0 && conWrap === celdas.length,
        conWrap + '/' + celdas.length);

  const accion = [...tabla.querySelectorAll('td')].pop();
  check('la celda de acciones acepta dos líneas (white-space: normal)',
        accion && /white-space\s*:\s*normal/.test(accion.getAttribute('style') || ''),
        accion && accion.getAttribute('style'));

  /* Con las bestias: el HTML sigue sano y nadie se inyecta. */
  const inyeccion = tabla.querySelector('script');
  check('el usuario con <script> NO crea ningún elemento script',
        !inyeccion);
  /* El texto se VE tal cual (nada de etiquetas ejecutables) y no hay
     elemento <script>: se comprueba sobre el texto de la celda, no sobre la
     serialización, para no depender de cómo se escriban las entidades. */
  const celdaUsuario = [...tabla.querySelectorAll('tbody tr')]
    .map(tr => tr.children[0].textContent)
    .find(t => t.indexOf('<script>') >= 0);
  check('...y el usuario ve el texto tal cual, sin que se ejecute',
        celdaUsuario === '<script>alert(1)</script>',
        JSON.stringify(celdaUsuario));
  const inputMail = [...tabla.querySelectorAll('input.lds-mail')]
    .find(i => (i.getAttribute('data-mail') || '').indexOf('<script>') >= 0);
  check('el correo con comillas dobles queda dentro de su atributo',
        !!inputMail && inputMail.getAttribute('value') === '" onfocus="alert(2)" x="',
        inputMail ? JSON.stringify(inputMail.getAttribute('value')) : 'sin input');
  /* v3.23.2 · el apostrofe: con atributos entre comillas simples, sin escaparlo
     se rompía el atributo y se podía inyectar (medido). */
  const comilla = [...tabla.querySelectorAll('tr')][0];
  check("la fila se mantiene íntegra con el apostrofe (no se rompe el td)",
        comilla && comilla.children.length === 5,
        String(comilla && comilla.children.length));
  const sinAtributosRotos = tabla.querySelectorAll('[onfocus], [onerror]').length;
  check('ningún atributo de evento inyectado en la tabla',
        sinAtributosRotos === 0, String(sinAtributosRotos));

  /* La tabla tiene el mismo número de filas que de usuarios. */
  check('una fila por usuario (bestias + los reales)',
        tabla.querySelectorAll('tbody tr').length === USUARIOS.length);

  /* ── v3.23.3 · los textos largos del panel envuelven ────────────────────
     La nota de OAuth lleva la URI de callback dentro de <code>: es UNA
     palabra sin espacios y se salía del cuadro en el móvil (medido por el
     propietario). La regla vive en style.css para todos los paneles. */
  const codigos = [...tabla.ownerDocument.querySelectorAll('.panel-content code')];
  check('los <code> del panel existen y no traen white-space nowrap',
        codigos.length >= 2
        && codigos.every(c => !/white-space\s*:\s*nowrap/.test(c.getAttribute('style') || '')),
        codigos.length + ' elementos');
  const css = fs.readFileSync(REPO + '/frontend/style.css', 'utf8');
  check('style.css tiene la regla de envoltura para los paneles',
        /\.panel-content p[^{]*\{[^}]*overflow-wrap\s*:\s*anywhere/.test(css));
  const notasLargas = [...tabla.ownerDocument
    .querySelectorAll('.panel-content p')]
    .filter(p => /libraryds\.duckdns\.org|console\.cloud\.google\.com/.test(p.textContent));
  check('las notas con URIs largas no traen nowrap propio',
        notasLargas.length >= 2
        && notasLargas.every(p => !/white-space\s*:\s*nowrap/.test(p.getAttribute('style') || '')),
        notasLargas.length + ' notas');

  console.log('\n' + '═'.repeat(74));
  console.log('  Maquetación del panel: %d correctas, %d fallos',
              hechas - fallos, fallos);
  console.log('═'.repeat(74));
  process.exit(fallos ? 1 : 0);
})();