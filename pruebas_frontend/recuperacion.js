/* Pantalla de recuperación de contraseña (auth.js real, jsdom).
   Comprueba las TRES pantallas que ve el usuario y que ninguna habla de
   «enlaces» cuando el sistema envía un CÓDIGO de 6 cifras:
     1. pedir el código (correo) → 2. código + contraseña nueva → 3. confirmación.
   Requiere jsdom: LDS_JSDOM=/ruta/a/jsdom. */
const fs = require('fs');
let _jsdom;
try { _jsdom = require(process.env.LDS_JSDOM || './node_modules/jsdom'); }
catch (e) { _jsdom = require(process.env.LDS_JSDOM || 'jsdom'); }
const { JSDOM, VirtualConsole } = _jsdom;
const REPO = process.env.LDS_REPO || '.';
let fallos = 0;
const check = (n, c, d) => { console.log('  ' + (c ? '✔' : '✗') + ' ' + n + (c ? '' : ' — ' + (d || ''))); if (!c) fallos++; };

/* Monta la pantalla de acceso con un servidor simulado que permite contar las
   peticiones y comprobar que el flujo avanza. */
async function montar() {
  const consola = new VirtualConsole();
  consola.on('error', () => {});
  const html = fs.readFileSync(REPO + '/frontend/index.html', 'utf8');
  const dom = new JSDOM(html, { url: 'https://libraryds.duckdns.org/', runScripts: 'dangerously',
    pretendToBeVisual: true, virtualConsole: consola });
  const win = dom.window;
  win.__DICC = JSON.parse(fs.readFileSync(REPO + '/frontend/idiomas/es.json', 'utf8'));
  win.eval(`
    window.i18n = { t: function (c, v) {
        var s = (window.__DICC[c] !== undefined) ? window.__DICC[c] : "[" + c + "]";
        if (v) { Object.keys(v).forEach(function (k) { s = s.split("{" + k + "}").join(v[k]); }); }
        return s; },
      idioma: function () { return 'es'; }, nombreIdioma: function (c) { return c; },
      arrancar: function () {}, cambiar: function () { return Promise.resolve(); },
      vozPara: function () { return null; }, registrar: function () {} };
    // Producción: script.js define _t en el ámbito léxico global y auth.js lo
    // usa al renderizar. Esta prueba no carga script.js: MISMO atajo.
    var _t = function (clave, campos) {
      return window.i18n ? window.i18n.t(clave, campos) : clave;
    };
  `);
  const llamadas = [];
  const resp = function (o) {
    return Promise.resolve({ status: 200, json: function () { return Promise.resolve(o); } });
  };
  win.fetch = function (ruta, opciones) {
    const u = String(ruta);
    llamadas.push({ ruta: u, cuerpo: opciones && opciones.body ? JSON.parse(opciones.body) : null });
    if (u.indexOf('/api/auth/oauth/estado') >= 0)
      return resp({ ok: true, proveedores: { google: true, microsoft: true }, smtp: true });
    if (u.indexOf('/api/auth/session') >= 0)
      return resp({ autenticado: false });
    if (u.indexOf('/api/auth/recuperar/solicitar') >= 0) {
      const email = llamadas[llamadas.length - 1].cuerpo.email;
      return resp({ ok: true,
        mensaje: "Si el correo pertenece a una cuenta, recibirás un código de "
                 + "recuperación de 6 cifras (válido 15 minutos)." });
    }
    if (u.indexOf('/api/auth/recuperar/verificar') >= 0) {
      const c = llamadas[llamadas.length - 1].cuerpo;
      return resp(c.codigo === "123456"
        ? { ok: true, mensaje: "Código correcto. Escribe la contraseña nueva." }
        : { ok: false, error: "Código no válido o caducado." });
    }
    if (u.indexOf('/api/auth/recuperar/confirmar') >= 0) {
      const c = llamadas[llamadas.length - 1].cuerpo;
      return resp(c.nueva === c.repetir && c.nueva.length >= 8
        ? { ok: true, mensaje: "Contraseña cambiada." }
        : { ok: false, error: "no coincide" });
    }
    return resp({ ok: true, datos: {} });
  };
  try { win.eval(fs.readFileSync(REPO + '/frontend/auth.js', 'utf8')); }
  catch (e) { check('auth.js se evalúa sin error', false, e.message); }
  await new Promise(r => setTimeout(r, 500));
  return { win: win, llamadas: llamadas };
}
const $ = (w, id) => w.document.getElementById(id);
const visible = (w, id) => { const e = $(w, id); return !!e && e.style.display !== 'none'; };

(async () => {
  console.log('  ═══ recuperación de contraseña: 3 pantallas (auth.js real) ═══');
  let m = await montar();

  // pantalla 1: pedir el código
  check('la pantalla de recuperación existe', !!$(m.win, 'lds-rec-vista'));
  check('existe la pantalla del código', !!$(m.win, 'lds-codigo-vista'));
  check('existe la pantalla de confirmación', !!$(m.win, 'lds-reset-ok'));
  const titulo = ($(m.win, 'lds-rec-vista').querySelector('.lds-login-bloque-tit')
                  || { textContent: '' }).textContent;
  check('el título es «Recuperar contraseña»', titulo.indexOf('Recuperar') >= 0, titulo);
  const intro = ($(m.win, 'lds-rec-vista').querySelector('.lds-login-aviso')
                 || { textContent: '' }).textContent;
  check('el texto explica el CÓDIGO de 6 cifras',
        /6 cifras/.test(intro) && /15 minutos/.test(intro), intro);
  check('el texto ya NO promete un enlace', intro.indexOf('enviamos un enlace') < 0, intro);

  // el botón pide el código (no «un enlace»)
  const btnRec = ($(m.win, 'lds-rec-enviar') || { textContent: '' }).textContent;
  check('el botón dice «Enviarme un código»',
        btnRec.indexOf('código') >= 0 && btnRec.indexOf('enlace') < 0, btnRec);

  // simular la petición
  $(m.win, 'lds-rec-email').value = 'cuenta@example.com';
  $(m.win, 'lds-rec-enviar').click();
  await new Promise(r => setTimeout(r, 250));
  const sol = m.llamadas.filter(l => l.ruta.indexOf('/recuperar/solicitar') >= 0);
  check('se pide la recuperación al servidor', sol.length === 1);
  check('se envía el correo escrito',
        sol.length === 1 && sol[0].cuerpo.email === 'cuenta@example.com');
  check('tras enviar aparece la pantalla del CÓDIGO',
        visible(m.win, 'lds-codigo-vista') === true);

  // pantalla 2: el código
  check('hay campo para las 6 cifras', !!$(m.win, 'lds-codigo-valor'));
  check('el campo admite solo 6 y es numérico',
        $(m.win, 'lds-codigo-valor').getAttribute('maxlength') === '6'
        && $(m.win, 'lds-codigo-valor').getAttribute('inputmode') === 'numeric');
  check('hay botón de verificar', !!$(m.win, 'lds-codigo-verificar'));
  check('hay opción de reenviar el código', !!$(m.win, 'lds-codigo-reenviar'));
  check('se informa de la caducidad y del uso único',
        /15 minutos/.test($(m.win, 'lds-codigo-vista').textContent)
        && /una vez/.test($(m.win, 'lds-codigo-vista').textContent));

  // código incorrecto
  $(m.win, 'lds-codigo-valor').value = '000000';
  $(m.win, 'lds-codigo-verificar').click();
  await new Promise(r => setTimeout(r, 250));
  const msg = ($(m.win, 'lds-codigo-mensaje') || { textContent: '' }).textContent;
  check('un código incorrecto avisa y NO muestra el formulario',
        msg.indexOf('no válido') >= 0 && visible(m.win, 'lds-codigo-form') === false, msg);

  // reenviar
  $(m.win, 'lds-codigo-reenviar').click();
  await new Promise(r => setTimeout(r, 250));
  check('«reenviar» vuelve a pedir el código al servidor',
        m.llamadas.filter(l => l.ruta.indexOf('/recuperar/solicitar') >= 0).length === 2);

  // código correcto → formulario de contraseñas
  $(m.win, 'lds-codigo-valor').value = '123456';
  $(m.win, 'lds-codigo-verificar').click();
  await new Promise(r => setTimeout(r, 250));
  check('código correcto → aparece el formulario de contraseña nueva',
        visible(m.win, 'lds-codigo-form') === true);
  check('hay campo para repetir la contraseña', !!$(m.win, 'lds-codigo-pw2'));

  // contraseñas que no coinciden
  $(m.win, 'lds-codigo-pw').value = 'ClaveNueva1234!';
  $(m.win, 'lds-codigo-pw2').value = 'OtraDistinta1234!';
  $(m.win, 'lds-codigo-guardar').click();
  await new Promise(r => setTimeout(r, 250));
  const m2 = ($(m.win, 'lds-codigo-guardar-msg') || { textContent: '' }).textContent;
  check('contraseñas distintas → aviso, sin confirmar el cambio',
        /coinciden/.test(m2)
        && m.llamadas.filter(l => l.ruta.indexOf('/recuperar/confirmar') >= 0).length === 0,
        m2);

  // cambio correcto → pantalla de confirmación
  $(m.win, 'lds-codigo-pw2').value = 'ClaveNueva1234!';
  $(m.win, 'lds-codigo-guardar').click();
  await new Promise(r => setTimeout(r, 250));
  const conf = m.llamadas.filter(l => l.ruta.indexOf('/recuperar/confirmar') >= 0);
  check('se confirma el cambio con el código y las dos contraseñas',
        conf.length === 1 && conf[0].cuerpo.token === '123456'
        && conf[0].cuerpo.nueva === conf[0].cuerpo.repetir,
        JSON.stringify(conf[0] && conf[0].cuerpo));
  check('tras cambiar aparece la pantalla de confirmación',
        visible(m.win, 'lds-reset-ok') === true);
  check('la confirmación permite volver al acceso', !!$(m.win, 'lds-reset-ok-btn'));

  // enlace abierto desde el correo → sigue funcionando
  m = await montar();
  m.win.history.replaceState(null, '', '/?recuperar=' + 'a'.repeat(64));
  check('el enlace del correo sigue teniendo pantalla propia',
        !!$(m.win, 'lds-reset-vista'));

  /* Los tres idiomas deben tener el texto completo: si falta, el usuario ve la
     pantalla a medias. */
  console.log('  ═══ diccionarios (es, ca, en) ═══');
  for (const id of ['es', 'ca', 'en']) {
    const d = JSON.parse(fs.readFileSync(REPO + '/frontend/idiomas/' + id + '.json', 'utf8'));
    for (const k of ['auth_rec_intro', 'auth_rec_caduca', 'auth_rec_codigo_lbl',
                     'auth_rec_verificar', 'auth_rec_reenviar', 'reset_repetir',
                     'reset_ok', 'reset_ok_volver']) {
      check(id + ' · ' + k + ' tiene texto', typeof d[k] === 'string' && d[k].length > 5,
            String(d[k]).slice(0, 40));
    }
    check(id + ' · el texto explica el código de 6 cifras',
          /6[- ](cifras|xifres|digit)/i.test(d['auth_rec_intro']), d['auth_rec_intro']);
    check(id + ' · el texto menciona los 15 minutos',
          /15/.test(d['auth_rec_intro']) || /15/.test(d['auth_rec_caduca']));
    check(id + ' · ninguna clave habla de "enlace" como vía única',
          !/abre este enlace/.test(d['auth_rec_intro']));
  }

  console.log('  ═══ ' + (fallos ? fallos + ' FALLOS' : 'recuperación correcta') + ' ═══');
  process.exit(fallos ? 1 : 0);
})();
