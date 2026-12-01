/* Administración → Acceso con Google/Microsoft (auth.js real).
   Comprueba, sobre el DOM que produce auth.js de verdad:
     · los campos Client ID / Client Secret de Google y Microsoft existen y son editables;
     · el estado de credenciales se pinta sin mostrar nunca el secreto;
     · los URI de redirección son HTTPS y apuntan al dominio público;
     · «Guardar» envía el proveedor correcto con los valores escritos;
     · «Quitar» pide confirmación y, si se cancela, no llama al servidor.
   Requiere jsdom (dependencia de prueba): LDS_JSDOM=/ruta/a/jsdom. */
const fs = require('fs');
let _jsdom;
try { _jsdom = require(process.env.LDS_JSDOM || './node_modules/jsdom'); }
catch (e) { _jsdom = require(process.env.LDS_JSDOM || 'jsdom'); }
const { JSDOM, VirtualConsole } = _jsdom;
const REPO = process.env.LDS_REPO || '.';
let fallos = 0;
const check = (n, c, d) => { console.log('  ' + (c ? '✔' : '✗') + ' ' + n + (c ? '' : ' — ' + (d || ''))); if (!c) fallos++; };

/* Monta la página real con una sesión (admin o invitado) y una configuración OAuth
   dada. Devuelve { win, llamadas } donde `llamadas` guarda las peticiones. */
async function montar(config, activo, sesion, rutas) {
  sesion = sesion || { autenticado: true, usuario: 'admin', rol: 'admin',
                       identidad: 'admin', prueba: null };
  const consola = new VirtualConsole();
  consola.on('error', () => {});
  const html = fs.readFileSync(REPO + '/frontend/index.html', 'utf8');
  const dom = new JSDOM(html, { url: 'https://libraryds.duckdns.org/', runScripts: 'dangerously',
    pretendToBeVisual: true, virtualConsole: consola });
  const win = dom.window;
  /* i18n real del proyecto: así se comprueban las cadenas que verá el usuario. */
  win.__DICC = JSON.parse(fs.readFileSync(REPO + '/frontend/idiomas/es.json', 'utf8'));
  win.eval(`
    window.i18n = { t: function (c) { return (window.__DICC[c] !== undefined)
        ? window.__DICC[c] : "[" + c + "]"; },
      idioma: function () { return 'es'; }, nombreIdioma: function (c) { return c; },
      arrancar: function () {}, cambiar: function () { return Promise.resolve(); },
      vozPara: function () { return null; }, registrar: function () {} };
  `);
  const estado = {
    google: !!activo.google, microsoft: !!activo.microsoft, apple: !!activo.apple
  };
  const llamadas = [];
  const resp = function (o) {
    return Promise.resolve({ status: 200, json: function () { return Promise.resolve(o); } });
  };
  win.fetch = function (ruta, opciones) {
    const u = String(ruta);
    try {
      llamadas.push({ ruta: u,
                      metodo: (opciones && opciones.method) || 'GET',
                      cuerpo: opciones && opciones.body
                        ? JSON.parse(opciones.body) : null });
    } catch (e) { llamadas.push({ ruta: u, cuerpo: null }); }
    if (rutas) { const r = rutas(u, opciones); if (r) return r; }
    if (u.indexOf('/api/admin/oauth') >= 0) {
      if (opciones && opciones.method === 'POST') {
        let cuerpo = {};
        try { cuerpo = JSON.parse(opciones.body || '{}'); } catch (e) {}
        llamadas.push({ ruta: u, cuerpo: cuerpo });
        return resp({ ok: true });
      }
      return resp({ ok: true, config: config, activo: estado });
    }
    if (u.indexOf('/api/auth/session') >= 0) {
      return resp(sesion);
    }
    if (u.indexOf('/api/auth/oauth/estado') >= 0) {
      return resp({ ok: true, proveedores: estado, smtp: false });
    }
    if (u.indexOf('/api/admin/ia') >= 0 || u.indexOf('/api/admin/estado') >= 0) {
      return resp({ ok: true, proveedores: { groq: { activo: false } } });
    }
    if (u.indexOf('/api/admin/usuarios') >= 0) return resp({ ok: true, usuarios: [] });
    if (u.indexOf('/api/admin/claves') >= 0) return resp({ ok: true, claves: [] });
    return resp({ ok: true, datos: { proveedores: { groq: { activo: false } } } });
  };
  try { win.eval(fs.readFileSync(REPO + '/frontend/auth.js', 'utf8')); }
  catch (e) { check('auth.js se evalúa sin error de sintaxis', false, e.message); }
  /* confirm() del navegador: se controla desde la prueba. */
  win.confirm = function () { return win.__confirmar === true; };
  await new Promise(r => setTimeout(r, 400));
  const boton = win.document.getElementById('btn-abrir-admin');
  if (boton) boton.click();
  await new Promise(r => setTimeout(r, 1200));
  return { win: win, llamadas: llamadas };
}
const vis = (w, id) => { const el = w.document.getElementById(id);
  return (!el || (el.style && el.style.display === 'none')) ? 'oculto' : 'visible'; };

const CONFIG_G = {
  google_client_id: 'GID-google', google_secreto: true,
  microsoft_client_id: '', microsoft_secreto: false,
  apple_client_id: '', apple_secreto: false
};
const CONFIG_M = {
  google_client_id: '', google_secreto: false,
  microsoft_client_id: 'MID-entra', microsoft_secreto: true,
  apple_client_id: '', apple_secreto: false
};

(async () => {
  console.log('  ═══ administración OAuth (auth.js real) ═══');

  /* ---- 1. formulario: los campos existen y son del tipo correcto ---- */
  let m = await montar(CONFIG_G, { google: true, microsoft: false });
  const doc = m.win.document;
  for (const [id, tipo] of [['lds-oa-gid', 'text'], ['lds-oa-gsecret', 'password'],
                            ['lds-oa-mid', 'text'], ['lds-oa-msecret', 'password']]) {
    const el = doc.getElementById(id);
    check('campo ' + id + ' existe y es de tipo ' + tipo,
      !!el && (el.type || 'text') === tipo, el ? 'tipo=' + el.type : 'ausente');
  }
  check('el campo de Client ID de Google muestra el Client ID guardado',
    doc.getElementById('lds-oa-gid').value === 'GID-google',
    doc.getElementById('lds-oa-gid').value);
  check('el campo de secreto de Google se muestra VACÍO (nunca se rellena)',
    doc.getElementById('lds-oa-gsecret').value === '');
  check('el campo de secreto tiene autocomplete=off',
    doc.getElementById('lds-oa-gsecret').getAttribute('autocomplete') === 'off'
    && doc.getElementById('lds-oa-msecret').getAttribute('autocomplete') === 'off');

  /* ---- 2. estado de credenciales, sin filtrar el secreto ---- */
  const estG = doc.getElementById('lds-oa-gestado-g').textContent;
  const estM = doc.getElementById('lds-oa-gestado-m').textContent;
  check('Google con ID y secreto: dice «guardado» en ambos',
    /Client ID:\s*guardado/.test(estG) && /Secreto:\s*guardado/.test(estG), estG);
  check('Microsoft sin configurar: dice «ausente» en ambos',
    /Client ID:\s*ausente/.test(estM) && /Secreto:\s*ausente/.test(estM), estM);
  check('el estado general distingue credenciales completas de «sin credenciales»',
    /Google: Credenciales completas/.test(doc.getElementById('lds-oa-estado').textContent)
    && /Microsoft: sin credenciales/.test(doc.getElementById('lds-oa-estado').textContent),
    doc.getElementById('lds-oa-estado').textContent);
  check('Apple sigue «Aplazado» y sin botones',
    /Apple: Aplazado/.test(doc.getElementById('lds-oa-estado').textContent)
    && vis(m.win, 'lds-oauth-apple') !== 'visible');

  /* credenciales incompletas: solo el Client ID */
  m = await montar({ google_client_id: 'GID-parcial', google_secreto: false,
                     microsoft_client_id: '', microsoft_secreto: false,
                     apple_client_id: '', apple_secreto: false },
                   { google: false, microsoft: false });
  check('con solo el Client ID: se indica «Credenciales incompletas», no «completas»',
    /Google: Credenciales incompletas/.test(m.win.document.getElementById('lds-oa-estado').textContent),
    m.win.document.getElementById('lds-oa-estado').textContent);
  check('incompletas: Client ID guardado, secreto ausente',
    /Client ID:\s*guardado/.test(m.win.document.getElementById('lds-oa-gestado-g').textContent)
    && /Secreto:\s*ausente/.test(m.win.document.getElementById('lds-oa-gestado-g').textContent),
    m.win.document.getElementById('lds-oa-gestado-g').textContent);

  /* ---- 3. URI de redirección ---- */
  const codigos = [...doc.querySelectorAll('[data-bloque-srv] code')].map(c => c.textContent);
  check('URI de redirección de Google es HTTPS y del dominio público',
    codigos.indexOf('https://libraryds.duckdns.org/api/auth/oauth/google/callback') >= 0,
    JSON.stringify(codigos));
  check('URI de redirección de Microsoft es HTTPS y del dominio público',
    codigos.indexOf('https://libraryds.duckdns.org/api/auth/oauth/microsoft/callback') >= 0,
    JSON.stringify(codigos));

  /* ---- 4. Guardar: envía el proveedor y los valores escritos ---- */
  m = await montar(CONFIG_M, { google: false, microsoft: true });
  m.win.document.getElementById('lds-oa-mid').value = '  MID-nuevo  ';
  m.win.document.getElementById('lds-oa-msecret').value = 'secreto-nuevo';
  m.win.document.getElementById('lds-oa-mguardar').click();
  await new Promise(r => setTimeout(r, 300));
  const post = m.llamadas.find(l => l.ruta.indexOf('/api/admin/oauth') >= 0
                                 && l.metodo === 'POST');
  check('«Guardar Microsoft» envía proveedor «microsoft»', !!post && post.cuerpo.proveedor === 'microsoft',
    JSON.stringify(post && post.cuerpo.proveedor));
  check('«Guardar Microsoft» envía los valores recortados',
    !!post && post.cuerpo.valores.microsoft_client_id === 'MID-nuevo'
    && post.cuerpo.valores.microsoft_client_secret === 'secreto-nuevo',
    JSON.stringify(post && post.cuerpo.valores));
  const antesM = m.llamadas.length;
  m.win.document.getElementById('lds-oa-gguardar').click();
  await new Promise(r => setTimeout(r, 300));
  const postG = m.llamadas.filter(l => l.ruta.indexOf('/api/admin/oauth') >= 0
                                   && l.metodo === 'POST')[1];
  check('«Guardar Google» envía proveedor «google» (no se cruzan los proveedores)',
    !!postG && postG.cuerpo.proveedor === 'google', JSON.stringify(postG && postG.cuerpo));

  /* ---- 5. Quitar: confirmación y cancelación ---- */
  m = await montar(CONFIG_G, { google: true, microsoft: false });
  m.win.__confirmar = false;            // el administrador cancela
  m.win.document.getElementById('lds-oa-gquitar').click();
  await new Promise(r => setTimeout(r, 250));
  check('si se cancela la confirmación, NO se envía ningún cambio',
    !m.llamadas.some(l => l.metodo === 'POST' || l.metodo === 'DELETE'),
    JSON.stringify(m.llamadas.map(x => x.ruta + ' ' + x.metodo)));
  m = await montar(CONFIG_G, { google: true, microsoft: false });
  m.win.__confirmar = true;             // el administrador confirma
  m.win.document.getElementById('lds-oa-gquitar').click();
  await new Promise(r => setTimeout(r, 250));
  const quita = m.llamadas.find(l => l.ruta.indexOf('/api/admin/oauth') >= 0
                                 && l.metodo === 'POST');
  check('si se confirma, se envía «quitar» con valores vacíos',
    !!quita && quita.cuerpo.proveedor === 'google'
    && Object.keys(quita.cuerpo.valores || {}).length === 0,
    JSON.stringify(quita && quita.cuerpo));

  /* ---- 6. el botón de acceso público sigue al estado real ----
     Sin sesión se pinta la pantalla de acceso, que es donde viven los botones. */
  const PUBLICO = { autenticado: false, usuario: null, rol: null, identidad: null };
  m = await montar(CONFIG_M, { google: false, microsoft: true }, PUBLICO);
  check('con Microsoft configurado, el botón público de Microsoft es visible',
    vis(m.win, 'lds-oauth-microsoft') === 'visible', vis(m.win, 'lds-oauth-microsoft'));
  check('con Google sin configurar, su botón público está oculto',
    vis(m.win, 'lds-oauth-google') === 'oculto', vis(m.win, 'lds-oauth-google'));
  m = await montar(CONFIG_G, { google: true, microsoft: false }, PUBLICO);
  check('con Google configurado, el botón público de Google es visible',
    vis(m.win, 'lds-oauth-google') === 'visible', vis(m.win, 'lds-oauth-google'));
  check('con Microsoft sin configurar, su botón público está oculto',
    vis(m.win, 'lds-oauth-microsoft') === 'oculto', vis(m.win, 'lds-oauth-microsoft'));

  /* ---- 7. ningún valor de secreto viaja al frontal ---- */
  const htmlPanel = m.win.document.getElementById('panel-admin').innerHTML;
  check('el HTML del panel no contiene ningún valor de secreto',
    htmlPanel.indexOf('secreto-nuevo') < 0 && !/value="[A-Za-z0-9_-]{12,}"/.test(htmlPanel));

  /* ═══ «Mi cuenta»: Microsoft, nombre y protección del último método ═══ */
  /* Montaje con sesión de cuenta y respuestas propias: aquí se prueba lo que
     ve el usuario en su perfil, no la administración. */
  async function montarCuenta(metodos, proveedores, desvincular_falla) {
    const rutas = function (u, opciones) {
      const resp = (o) => Promise.resolve({ status: 200, json: () => Promise.resolve(o) });
      if (u.indexOf('/api/auth/metodos') >= 0)
        return resp({ ok: true, usuario: 'persona_1', email: 'p1@example.com',
                      metodos: metodos, proveedores: proveedores });
      if (u.indexOf('/api/auth/nombre/disponible') >= 0) {
        const nom = decodeURIComponent((u.split('nombre=')[1] || ''));
        return resp(nom === 'Nombre Ocupado'
          ? { ok: true, disponible: false,
              motivo: 'Nombre de usuario ya en uso, prueba otro' }
          : { ok: true, disponible: true, motivo: null });
      }
      if (u.indexOf('/api/auth/nombre') >= 0
          && opciones && opciones.method === 'POST') {
        const c = JSON.parse(opciones.body || '{}');
        if (c.nombre === 'Nombre Ocupado')
          return resp({ ok: false,
                        error: 'Nombre de usuario ya en uso, prueba otro' });
        return resp({ ok: true, usuario: c.nombre,
                      mensaje: 'Nombre de usuario actualizado.' });
      }
      if (u.indexOf('/api/auth/pro/solicitar') >= 0)
        return resp({ ok: true, mensaje: 'Solicitud enviada.' });
      if (u.indexOf('/api/auth/vinculos/') >= 0
          && opciones && opciones.method === 'DELETE' && desvincular_falla) {
        return Promise.resolve({ status: 400, json: function () {
          return Promise.resolve({ ok: false,
            error: 'es tu único método de acceso: define una contraseña antes '
                   + 'de desvincularlo' }); } });
      }
      return null;                        // el resto, al manejador normal
    };
    const m0 = await montar(
      { google_client_id: metodos.google ? 'GID' : '',
        google_secreto: !!metodos.google,
        microsoft_client_id: metodos.microsoft ? 'MID' : '',
        microsoft_secreto: !!metodos.microsoft,
        apple_client_id: '', apple_secreto: false },
      { google: !!proveedores.google, microsoft: !!proveedores.microsoft,
        apple: false },
      { autenticado: true, usuario: 'persona_1', rol: 'free',
        identidad: 'persona_1', prueba: null },
      rutas);
    m0.win.document.getElementById('lds-btn-cuenta').click();
    await new Promise(r => setTimeout(r, 400));
    return m0;
  }

  let mc = await montarCuenta({ password: true, google: 'sub-g',
                                microsoft: null, apple: null },
                              { google: true, microsoft: true, apple: false });
  const caja = mc.win.document.getElementById('lds-cuenta-metodos');
  check('«Mi cuenta» se abre con la sesión', !!caja);
  check('aparece la fila de Microsoft en métodos de acceso',
        caja.textContent.indexOf('Microsoft') >= 0, caja.textContent.slice(0, 140));
  check('aparece la fila de Google', caja.textContent.indexOf('Google') >= 0);
  check('aparece la fila de Contraseña',
        caja.textContent.indexOf('Contraseña') >= 0);
  check('hay campo para cambiar el nombre de usuario',
        !!mc.win.document.getElementById('lds-cuenta-nombre'));
  check('el campo arranca con el nombre actual de la cuenta',
        mc.win.document.getElementById('lds-cuenta-nombre').value === 'persona_1',
        mc.win.document.getElementById('lds-cuenta-nombre').value);
  check('Microsoft sin vincular y configurado → botón «Vincular»',
        [...mc.win.document.querySelectorAll('[data-vinc]')]
          .some(b => b.getAttribute('data-vinc') === 'microsoft'));
  check('Google vinculado → botón «Desvincular»',
        [...mc.win.document.querySelectorAll('[data-des]')]
          .some(b => b.getAttribute('data-des') === 'google'));

  /* nombre ocupado: mensaje EXACTO del servidor */
  mc.win.document.getElementById('lds-cuenta-nombre').value = 'Nombre Ocupado';
  mc.win.document.getElementById('lds-nombre-guardar').click();
  await new Promise(r => setTimeout(r, 300));
  const avNom = mc.win.document.getElementById('lds-nombre-aviso').textContent;
  check('nombre ocupado → «Nombre de usuario ya en uso, prueba otro»',
        avNom === 'Nombre de usuario ya en uso, prueba otro', avNom);

  /* nombre libre: se guarda en el servidor */
  mc.win.document.getElementById('lds-cuenta-nombre').value = 'Nombre Nuevo';
  mc.win.document.getElementById('lds-nombre-guardar').click();
  await new Promise(r => setTimeout(r, 300));
  const postNom = mc.llamadas.filter(l => l.ruta.indexOf('/api/auth/nombre') >= 0
                                      && l.metodo === 'POST' && l.cuerpo);
  check('nombre libre → se envía al servidor',
        postNom.length === 1 && postNom[0].cuerpo.nombre === 'Nombre Nuevo',
        JSON.stringify(postNom.map(x => x.cuerpo)));

  /* desvincular el único método: el servidor lo impide y se ve el motivo */
  mc = await montarCuenta({ password: false, google: 'sub-g',
                            microsoft: null, apple: null },
                          { google: true, microsoft: true, apple: false });
  const originalFetch = mc.win.fetch;
  mc.win.fetch = function (ruta, opciones) {
    if (String(ruta).indexOf('/api/auth/vinculos/') >= 0
        && opciones && opciones.method === 'DELETE') {
      return Promise.resolve({ status: 400, json: function () {
        return Promise.resolve({ ok: false,
          error: 'es tu único método de acceso: define una contraseña antes de '
                 + 'desvincularlo' }); } });
    }
    return originalFetch(ruta, opciones);
  };
  mc.win.confirm = function () { return true; };
  const btnDes = [...mc.win.document.querySelectorAll('[data-des]')]
    .find(b => b.getAttribute('data-des') === 'google');
  check('aparece «Desvincular» cuando hay proveedor vinculado', !!btnDes);
  if (btnDes) {
    btnDes.click();
    await new Promise(r => setTimeout(r, 300));
    check('desvincular llama al servidor (no es un botón decorativo)',
          mc.llamadas.some(l => String(l.ruta).indexOf('/api/auth/vinculos/') >= 0),
          JSON.stringify(mc.llamadas.map(x => x.ruta)));
  }

  /* ═══ aviso al iniciar sesión y solicitud de cuenta Pro ═══
     El aviso se muestra AL APLICAR LA SESIÓN de una cuenta Free (no durante la
     navegación), así que se monta con una sesión Free ya abierta. */
  const ms = await montarCuenta({ password: true, google: null,
                                  microsoft: null, apple: null },
                                { google: true, microsoft: true, apple: false });
  await new Promise(r => setTimeout(r, 400));
  const aviso = ms.win.document.getElementById('lds-aviso-sesion');
  check('al iniciar sesión como Free aparece el aviso', !!aviso);
  check('el aviso ofrece «Solicitar cuenta Pro»',
        aviso && (ms.win.document.getElementById('lds-aviso-sesion-accion')
                  || { textContent: '' }).textContent.indexOf('Pro') >= 0,
        aviso && aviso.textContent.slice(0, 60));
  check('el aviso se puede cerrar sin hacer nada',
        aviso && !!ms.win.document.getElementById('lds-aviso-sesion-cerrar'));
  check('el aviso no habla de enlaces ni de códigos',
        aviso && aviso.textContent.indexOf('enlace') < 0, '');
  ms.win.document.getElementById('lds-aviso-sesion-cerrar').click();
  check('cerrado, desaparece de la pantalla',
        !ms.win.document.getElementById('lds-aviso-sesion'));

  /* el botón abre el formulario de solicitud Pro y la envía de verdad */
  const ms2 = await montarCuenta({ password: true, google: null,
                                   microsoft: null, apple: null },
                                 { google: true, microsoft: true, apple: false });
  await new Promise(r => setTimeout(r, 400));
  if (ms2.win.document.getElementById('lds-aviso-sesion-accion')) {
    ms2.win.document.getElementById('lds-aviso-sesion-accion').click();
    await new Promise(r => setTimeout(r, 300));
    check('el botón abre el formulario de solicitud Pro',
          !!ms2.win.document.getElementById('lds-pro-sol'));
    ms2.win.document.getElementById('lds-pro-sol-enviar').click();
    await new Promise(r => setTimeout(r, 300));
    check('enviar la solicitud llama al servidor',
          ms2.llamadas.some(l => l.ruta.indexOf('/api/auth/pro/solicitar') >= 0
                                && l.metodo === 'POST'),
          JSON.stringify(ms2.llamadas.map(x => x.ruta + ' ' + x.metodo)));
    check('se confirma al usuario que se ha recibido',
          (ms2.win.document.getElementById('lds-pro-sol-msg').textContent)
            .indexOf('Solicitud enviada') >= 0,
          ms2.win.document.getElementById('lds-pro-sol-msg').textContent);
  }

  console.log('  ═══ ' + (fallos ? fallos + ' FALLOS' : 'administración OAuth correcta') + ' ═══');
  process.exit(fallos ? 1 : 0);
})();
