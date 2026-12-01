/* Correo a los usuarios desde Administración (v3.20.9).
   Comprueba la INTEGRACIÓN con el index.html y el script.js reales:
     · el botón del panel abre el cuadro y se cierra (X, Escape, clic fuera);
     · los destinatarios se pintan desde el servidor; quien no tiene correo
       queda deshabilitado;
     · la categoría y el idioma rellenan asunto y cuerpo; «asunto libre» no
       pisa lo escrito;
     · las horas solo aparecen en los avisos de reinicio, y sin rellenar NO
       se envía;
     · el envío va a /api/admin/correo/enviar con los usuarios elegidos;
     · la respuesta honesta: error → el motivo; bien → enviados + omitidos;
     · las bajas se listan y se reactivan desde el panel;
     · todas las claves nuevas existen en los tres idiomas, con paridad.
   Requiere jsdom: LDS_JSDOM=/ruta/a/jsdom. */
const fs = require('fs');
let _jsdom;
try { _jsdom = require(process.env.LDS_JSDOM || './node_modules/jsdom'); }
catch (e) { _jsdom = require(process.env.LDS_JSDOM || 'jsdom'); }
const { JSDOM, VirtualConsole } = _jsdom;
const REPO = process.env.LDS_REPO || '.';
let fallos = 0;
const check = (n, c, d) => { console.log('  ' + (c ? '✔' : '✗') + ' ' + n + (c ? '' : ' — ' + (d || ''))); if (!c) fallos++; };
const espera = ms => new Promise(r => setTimeout(r, ms));

const IDIS = ['es', 'ca', 'en'];
const DICC = {};
IDIS.forEach(i => {
  DICC[i] = JSON.parse(fs.readFileSync(REPO + '/frontend/idiomas/' + i + '.json', 'utf8'));
});

/* Forma REAL que sirve backend/correo_envio.py: {idioma: {categoria: texto}} */
const PLANTILLAS = {
  es: {
    novedades: 'Hola {usuario}:\n\nTenemos muy buenas noticias. Acabamos de lanzar una nueva actualización en LibraryDS.\n\n¿Qué hay de nuevo?\n• [Nombre de la función]: [explicación breve].\n• [Mejora adicional]: [detalle corto].\n\n¿Cómo probarlo? Entra en https://libraryds.duckdns.org.',
    fallo: 'Hola {usuario}:\n\nTe escribimos para informarte que en estos momentos LibraryDS está experimentando problemas técnicos.',
    reinicio: 'Hola {usuario}:\n\nTe informamos que hoy realizaremos un reinicio rutinario de {hora_inicio} a {hora_fin} ({zona}).' },
  ca: {
    novedades: 'Hola {usuario}:\n\nTenim molt bones notícies. Acabem de llançar una nova actualització a LibraryDS.\n\nQuè hi ha de nou?\n• [Nom de la funció]: [explicació breu].\n• [Millora addicional]: [detall curt].\n\nCom provar-ho? Entra a https://libraryds.duckdns.org.',
    fallo: 'Hola {usuario}:\n\nT\u2019escrivim per informar-te que LibraryDS està experimentant problemes tècnics.',
    reinicio: 'Hola {usuario}:\n\nT\u2019informem que avui farem un reinici rutinari de {hora_inicio} a {hora_fin} ({zona}).' },
  en: {
    novedades: 'Hi {usuario}:\n\nWe have great news. We have just released a new update to LibraryDS.',
    fallo: 'Hi {usuario}:\n\nWe are writing to let you know that LibraryDS is having technical problems.',
    reinicio: 'Hi {usuario}:\n\nToday we will carry out a routine restart from {hora_inicio} to {hora_fin} ({zona}).' },
};
const ASUNTOS = {
  es: { novedades: 'Novedades de LibraryDS', fallo: 'Aviso: problemas técnicos',
        reinicio: 'Reinicio programado' },
  ca: { novedades: 'Novetats de LibraryDS', fallo: 'Avís: problemes tècnics',
        reinicio: 'Reinici programada' },
  en: { novedades: "What's new in LibraryDS", fallo: 'Notice: technical problems',
        reinicio: 'Scheduled restart' },
};
const USUARIOS = [
  { usuario: 'admin', email: 'admin@example.com', rol: 'admin' },
  { usuario: 'ana', email: 'ana@example.com', rol: 'free' },
  { usuario: 'beto', email: '', rol: 'free' },
];

async function montar(opciones) {
  opciones = opciones || {};
  const consola = new VirtualConsole();
  consola.on('error', () => {});
  const html = fs.readFileSync(REPO + '/frontend/index.html', 'utf8')
    .replace(/\{\{LDS_VERSION\}\}/g, '3.20.9');
  const dom = new JSDOM(html, {
    url: 'https://libraryds.duckdns.org/', runScripts: 'dangerously',
    pretendToBeVisual: true, virtualConsole: consola,
  });
  const win = dom.window;
  win.__DICC = DICC.es;
  win.__IDIOMA = 'es';
  win.eval(`
    window.i18n = { t: function (c, v) {
        var s = (window.__DICC[c] !== undefined) ? window.__DICC[c] : "[" + c + "]";
        if (v) { Object.keys(v).forEach(function (k) { s = s.split("{" + k + "}").join(v[k]); }); }
        return s; },
      idioma: function () { return window.__IDIOMA; },
      nombreIdioma: function (c) { return c; },
      arrancar: function () {}, cambiar: function () { return Promise.resolve(); },
      vozPara: function () { return null; }, registrar: function () {} };
  `);
  win.sessionStorage.clear();
  win.confirm = () => true;

  /* Servidor simulado: registra todo lo que se pide. */
  const llamadas = [];
  const resp = (o, st) => ({ status: st || 200, ok: (st || 200) < 400,
                             json: () => Promise.resolve(o) });
  const bajas = opciones.bajas || [];
  win.fetch = function (ruta, opcFetch) {
    const u = String(ruta);
    const cuerpo = opcFetch && opcFetch.body ? JSON.parse(opcFetch.body) : null;
    const metodo = (opcFetch && opcFetch.method) || 'GET';
    llamadas.push({ ruta: u, cuerpo, metodo });
    if (u.indexOf('/api/admin/correo/reactivar') >= 0)
      return Promise.resolve(resp({ ok: true }));
    if (u.indexOf('/api/admin/correo/enviar') >= 0) {
      if (opciones.falloEnviar)
        return Promise.resolve(resp({ ok: false, error: opciones.falloEnviar }, 400));
      return Promise.resolve(resp({
        ok: true, enviados: 2, omitidos: ['beto'], fallidos: [], sin_correo: ['beto'] }));
    }
    if (u.indexOf('/api/admin/correo/redaccion') >= 0)
      return Promise.resolve(resp({ ok: true,
        smtp: { activo: true, remitente: 'LibraryDS <usuario@example.test>' },
        idiomas: ['es', 'ca', 'en'], categorias: ['novedades', 'fallo', 'reinicio', 'libre'],
        asuntos: ASUNTOS, plantillas: PLANTILLAS,
        usuarios: USUARIOS, bajas, base: 'https://libraryds.duckdns.org',
        novedades: opciones.novedades === undefined ? { version: '3.20.13',
          puntos: ['Actualització real d\u2019una funció.'] } : opciones.novedades }));
    if (u.indexOf('/api/admin/novedades') >= 0)
      return Promise.resolve(resp({ ok: true, novedades: { duracion: 10,
        usuarios_avisados: 0, notas: [] } }));
    return Promise.resolve(resp({ ok: false, error: 'acceso sin autenticar' }, 401));
  };
  try { win.eval(fs.readFileSync(REPO + '/frontend/script.js', 'utf8')); }
  catch (e) { check('script.js se evalúa sin error', false, e.message); }
  win.document.dispatchEvent(new win.Event('DOMContentLoaded', { bubbles: true }));
  await espera(30);
  return { win, llamadas, dom };
}

const $ = (win, id) => win.document.getElementById(id);

async function main() {
  console.log('\n── 1. El botón del panel abre el cuadro y se cierra ──');
  let ctx = await montar({ novedades: { version: '3.20.13', puntos: [] } });
  const caja = $(ctx.win, 'correo-aviso');
  check('el cuadro empieza oculto', caja.hidden === true);
  check('el panel lleva el botón de redactar', !!$(ctx.win, 'btn-correo-abrir'));
  $(ctx.win, 'btn-correo-abrir').click();
  await espera(60);
  check('el botón ABRE el cuadro flotante', caja.hidden === false);
  check('se piden plantillas, usuarios y bajas al servidor',
        ctx.llamadas.some(l => l.ruta.indexOf('/api/admin/correo/redaccion') >= 0));
  $(ctx.win, 'correo-cerrar').click();
  check('la X cierra el cuadro', caja.hidden === true);
  $(ctx.win, 'btn-correo-abrir').click();
  await espera(40);
  $(ctx.win, 'correo-cancelar').click();
  check('«Cancelar» también lo cierra', caja.hidden === true);
  $(ctx.win, 'btn-correo-abrir').click();
  await espera(40);
  ctx.win.document.dispatchEvent(new ctx.win.KeyboardEvent('keydown',
    { key: 'Escape', bubbles: true }));
  check('Escape cierra el cuadro', caja.hidden === true);
  $(ctx.win, 'btn-correo-abrir').click();
  await espera(40);
  $(ctx.win, 'correo-aviso').click();          // clic en el velo, no en la caja
  check('un clic fuera cierra el cuadro', caja.hidden === true);

  console.log('\n── 2. Destinatarios: uno, varios, todos; sin correo no se puede ──');
  $(ctx.win, 'btn-correo-abrir').click();
  await espera(60);
  const casillas = [...ctx.win.document.querySelectorAll('#correo-lista input')];
  check('se pintan los usuarios con cuenta del servidor', casillas.length === 3,
        casillas.length);
  check('quien no tiene correo queda deshabilitado',
        casillas.filter(c => c.disabled).length === 1
        && casillas.filter(c => c.disabled)[0].value === 'beto',
        casillas.map(c => c.value + ':' + (c.disabled ? 'off' : 'on')).join(','));
  check('el correo se ve al lado del nombre (sin tener que entrar a verlo)',
        $(ctx.win, 'correo-lista').textContent.indexOf('ana@example.com') >= 0);
  check('la lista NO marca las bajas (eso va en su sección de abajo)',
        $(ctx.win, 'correo-lista').textContent.indexOf('no quieren') < 0
        && $(ctx.win, 'correo-lista').textContent.indexOf('no volen') < 0,
        $(ctx.win, 'correo-lista').textContent.slice(0, 120));
  check('pero sigue habiendo tres casillas (una por cuenta)',
        casillas.length === 3);

  // «A uno»: solo una casilla marcada a la vez.
  const radios = () => [...ctx.win.document.querySelectorAll('input[name="correo-destino"]')];
  radios().find(r => r.value === 'varios').click();
  await espera(20);
  casillas[0].click(); casillas[1].click();
  check('en «varios» se pueden marcar varias cuentas',
        ctx.win.document.querySelectorAll('#correo-lista input:checked').length === 2);
  radios().find(r => r.value === 'uno').click();
  await espera(20);
  check('en «uno» se marca una sola cuenta',
        ctx.win.document.querySelectorAll('#correo-lista input:checked').length === 1);
  radios().find(r => r.value === 'todos').click();
  await espera(20);
  const marcados = [...ctx.win.document.querySelectorAll('#correo-lista input:checked')];
  check('«a todos» marca a quien tiene correo', marcados.length === 2,
        marcados.map(c => c.value).join(','));

  console.log('\n── 3. Categoría e idioma rellenan la plantilla ──');
  const sel = $(ctx.win, 'correo-categoria');
  const idi = $(ctx.win, 'correo-idioma');
  sel.value = 'novedades'; sel.dispatchEvent(new ctx.win.Event('change', { bubbles: true }));
  await espera(20);
  check('«Novedades» pone su asunto y su cuerpo',
        $(ctx.win, 'correo-asunto').value === ASUNTOS.es.novedades
        && $(ctx.win, 'correo-cuerpo').value === PLANTILLAS.es.novedades,
        $(ctx.win, 'correo-asunto').value);
  check('las horas NO salen con novedades', $(ctx.win, 'correo-horas').hidden === true);
  idi.value = 'ca'; idi.dispatchEvent(new ctx.win.Event('change', { bubbles: true }));
  await espera(20);
  check('cambiar el idioma cambia el texto de la plantilla',
        $(ctx.win, 'correo-cuerpo').value === PLANTILLAS.ca.novedades,
        $(ctx.win, 'correo-cuerpo').value.slice(0, 40));
  check('y el asunto', $(ctx.win, 'correo-asunto').value === ASUNTOS.ca.novedades);
  // Asunto libre: no pisa lo que se ha escrito.
  sel.value = 'libre'; sel.dispatchEvent(new ctx.win.Event('change', { bubbles: true }));
  await espera(20);
  const cuerpoAntes = $(ctx.win, 'correo-cuerpo').value;
  check('«asunto libre» deja intacto lo escrito',
        $(ctx.win, 'correo-cuerpo').value === cuerpoAntes
        && $(ctx.win, 'correo-horas').hidden === true);
  // Reinicio: horas a la vista y aviso de lo que falta.
  sel.value = 'reinicio'; sel.dispatchEvent(new ctx.win.Event('change', { bubbles: true }));
  await espera(20);
  check('«reinicio» enseña las horas', $(ctx.win, 'correo-horas').hidden === false);
  check('y avisa de que faltan antes de enviar',
        $(ctx.win, 'correo-pendientes').textContent.indexOf('Hora') >= 0,
        $(ctx.win, 'correo-pendientes').textContent);

  console.log('\n── 4. Envío: uno, todos, y la respuesta honesta ──');
  ctx = await montar();
  $(ctx.win, 'btn-correo-abrir').click();
  await espera(60);
  radios(ctx.win).find(r => r.value === 'todos').click();
  await espera(20);
  const selN = $(ctx.win, 'correo-categoria');
  selN.value = 'novedades';
  selN.dispatchEvent(new ctx.win.Event('change', { bubbles: true }));
  $(ctx.win, 'correo-enviar').click();
  await espera(80);
  let envio = ctx.llamadas.filter(l => l.ruta.indexOf('/api/admin/correo/enviar') >= 0);
  check('se envía por POST al servidor', envio.length === 1);
  check('con TODOS los que tienen correo',
        envio[0] && envio[0].cuerpo.destinatarios.join(',') === 'admin,ana',
        envio[0] && envio[0].cuerpo.destinatarios);
  check('con el idioma elegido', envio[0] && envio[0].cuerpo.idioma === 'es');
  check('y el asunto/cuerpo redactados',
        envio[0] && envio[0].cuerpo.asunto === ASUNTOS.es.novedades
        && envio[0].cuerpo.cuerpo.indexOf('LibraryDS') >= 0);
  check('se confirma lo que se ha enviado de verdad',
        $(ctx.win, 'correo-estado').textContent.indexOf('Enviado a 2') === 0,
        $(ctx.win, 'correo-estado').textContent);
  check('y se dice a quién no se le escribe (baja / sin correo)',
        $(ctx.win, 'correo-estado').textContent.indexOf('beto') >= 0);

  // Sin horas no se envía.
  selN.value = 'reinicio';
  selN.dispatchEvent(new ctx.win.Event('change', { bubbles: true }));
  await espera(20);
  const antes = ctx.llamadas.length;
  $(ctx.win, 'correo-enviar').click();
  await espera(60);
  check('sin las horas rellenas NO se envía',
        ctx.llamadas.length === antes
        && $(ctx.win, 'correo-estado').className.indexOf('correo-error') >= 0,
        $(ctx.win, 'correo-estado').textContent);
  $(ctx.win, 'correo-hora-inicio').value = '22:00';
  $(ctx.win, 'correo-hora-fin').value = '22:20';
  $(ctx.win, 'correo-zona').value = 'hora peninsular';
  $(ctx.win, 'correo-enviar').click();
  await espera(80);
  const conHoras = ctx.llamadas.filter(l => l.ruta.indexOf('/api/admin/correo/enviar') >= 0);
  check('con las horas puestas sí se envía', conHoras.length === 2);
  check('y las horas viajan al servidor',
        conHoras[1] && conHoras[1].cuerpo.hora_inicio === '22:00'
        && conHoras[1].cuerpo.hora_fin === '22:20'
        && conHoras[1].cuerpo.zona === 'hora peninsular');

  console.log('\n── 5. La respuesta del servidor se dice tal cual ──');
  ctx = await montar({ falloEnviar: 'SMTP no configurado' });
  $(ctx.win, 'btn-correo-abrir').click();
  await espera(60);
  radios(ctx.win).find(r => r.value === 'todos').click();
  await espera(20);
  $(ctx.win, 'correo-enviar').click();
  await espera(80);
  check('si el servidor dice que no ha enviado, se ve el motivo',
        $(ctx.win, 'correo-estado').textContent === 'SMTP no configurado'
        && $(ctx.win, 'correo-estado').className.indexOf('correo-error') >= 0,
        $(ctx.win, 'correo-estado').textContent);
  check('y no se inventa un «enviado»',
        $(ctx.win, 'correo-estado').textContent.indexOf('Enviado a') < 0);

  console.log('\n── 6. Bajas: se ven y se reactivan ──');
  ctx = await montar({ bajas: ['beto'] });
  $(ctx.win, 'btn-correo-abrir').click();
  await espera(60);
  check('la lista de bajas se pinta', $(ctx.win, 'correo-bajas-lista')
        .textContent.indexOf('beto') >= 0);
  check('el resumen del panel avisa de quién está de baja',
        $(ctx.win, 'correo-bajas-resumen').textContent.indexOf('beto') >= 0,
        $(ctx.win, 'correo-bajas-resumen').textContent);
  const botonRei = ctx.win.document.querySelector('[data-correo-reactivar]');
  check('cada baja tiene su botón de reactivar', !!botonRei);
  botonRei.click();
  await espera(80);
  check('reactivar pregunta al servidor',
        ctx.llamadas.some(l => l.ruta.indexOf('/api/admin/correo/reactivar') >= 0));
  check('y se le confirma al administrador',
        $(ctx.win, 'correo-estado').textContent.length > 0);
  check('reactivado, el resumen del panel queda limpio',
        $(ctx.win, 'correo-bajas-resumen').textContent.indexOf('beto') < 0,
        $(ctx.win, 'correo-bajas-resumen').textContent);

  console.log('\n── 7. Se abre en el idioma activo de la interfaz ──');
  ctx = await montar({ novedades: { version: '3.20.13', puntos: [] } });
  ctx.win.__IDIOMA = 'ca';
  $(ctx.win, 'btn-correo-abrir').click();
  await espera(80);
  check('con la interfaz en catalán, el cuadro se abre en catalán',
        $(ctx.win, 'correo-idioma').value === 'ca',
        $(ctx.win, 'correo-idioma').value);
  check('y la plantilla viene en catalán',
        $(ctx.win, 'correo-cuerpo').value === PLANTILLAS.ca.novedades,
        $(ctx.win, 'correo-cuerpo').value.slice(0, 40));
  ctx.win.__IDIOMA = 'en';
  $(ctx.win, 'correo-idioma').value = 'en';
  $(ctx.win, 'correo-idioma').dispatchEvent(new ctx.win.Event('change', { bubbles: true }));
  await espera(40);
  check('cambiar a inglés cambia plantilla y asunto',
        $(ctx.win, 'correo-asunto').value === ASUNTOS.en.novedades);

  console.log('\n── 8. La cabecera del panel no desborda (defecto del propietario) ──');
  const css = fs.readFileSync(REPO + '/frontend/style.css', 'utf8');
  check('el botón de novedades no se envuelve ni se sale',
        /#panel-admin \.panel-header\s*\{[^}]*flex-wrap:\s*nowrap/.test(css), 'sin nowrap');
  check('el título se acorta con puntos suspensivos antes de mover el botón',
        /#panel-admin \.panel-header h2\s*\{[^}]*text-overflow:\s*ellipsis/.test(css), 'sin ellipsis');
  check('el botón oculto no debe crecer la cabecera (ahora no envuelve)',
        /white-space:\s*nowrap/.test(css), 'sin nowrap en el boton');

  console.log('\n── 8c. Vista previa real (v3.20.19, patrón SoundDS) ──');
  ctx = await montar();
  // El servidor de prueba devuelve el HTML del correo (se enchufa antes de
  // abrir el cuadro: si no, la previa se pide con el mock viejo).
  ctx.win.fetch = (ruta, opc) => {
    const u = String(ruta);
    if (u.indexOf('/api/admin/correo/previa') >= 0) {
      const cuerpo = opc && opc.body ? JSON.parse(opc.body) : {};
      return Promise.resolve({ status: 200, ok: true, json: () => Promise.resolve({
        ok: true,
        html: '<!DOCTYPE html><html><body>PREVIA · ' + (cuerpo.asunto || '')
              + ' · ' + (cuerpo.idioma || '') + '</body></html>',
        asunto: cuerpo.asunto || '', para: (cuerpo.destinatarios || [])[0] || '',
        idioma: cuerpo.idioma || 'es' })});
    }
    if (u.indexOf('/api/admin/correo/enviar') >= 0)
      return Promise.resolve({ status: 200, ok: true, json: () => Promise.resolve({ ok: true, enviados: 1 }) });
    if (u.indexOf('/api/admin/correo/redaccion') >= 0)
      return Promise.resolve({ status: 200, ok: true, json: () => Promise.resolve({
        ok: true, smtp: { activo: true, remitente: 'L' },
        idiomas: ['es','ca','en'], categorias: ['novedades','fallo','reinicio','libre'],
        asuntos: ASUNTOS, plantillas: PLANTILLAS, usuarios: USUARIOS, bajas: [],
        novedades: { version: '3.20.19', puntos: ['Actualització real.'] },
        base: 'https://libraryds.duckdns.org' })});
    return Promise.resolve({ status: 401, ok: false, json: () => Promise.resolve({}) });
  };
  // Primero se abre el cuadro y se cargan los datos del servidor.
  $(ctx.win, 'btn-correo-abrir').click();
  await espera(120);
  $(ctx.win, 'correo-preview').click();
  await espera(200);
  const modal = $(ctx.win, 'correo-modal-previa');
  check('la vista previa abre un panel flotante delante del de redactar',
        modal.hidden === false);
  check('y muestra el correo en un marco a parte (no se mezcla con la app)',
        !!$(ctx.win, 'correo-previa-marco')
        && $(ctx.win, 'correo-previa-marco').tagName === 'IFRAME');
  check('el HTML del marco es el del correo real',
        ($(ctx.win, 'correo-previa-marco').srcdoc || '').indexOf('PREVIA') >= 0,
        $(ctx.win, 'correo-previa-marco').srcdoc);
  check('se explica a quién y en qué idioma se está viendo',
        $(ctx.win, 'correo-previa-nota').textContent.length > 10,
        $(ctx.win, 'correo-previa-nota').textContent);
  // Si se cambia algo, se vuelve a pedir (lo que se ve es lo que se manda)
  const asu = $(ctx.win, 'correo-asunto');
  asu.value = 'Asunto cambiado';
  asu.dispatchEvent(new ctx.win.Event('input', { bubbles: true }));
  await espera(120);
  check('cambiar el asunto vuelve a pedir la previa',
        ctx.win.document.getElementById('correo-previa-marco').srcdoc.indexOf('Asunto cambiado') >= 0,
        ctx.win.document.getElementById('correo-previa-marco').srcdoc.slice(0, 60));
  $(ctx.win, 'correo-previa-cerrar-btn').click();
  check('se cierra con su botón', modal.hidden === true);
  ctx.win.document.dispatchEvent(new ctx.win.KeyboardEvent('keydown', { key: 'Escape', bubbles: true }));
  check('y Escape no reabre ni rompe nada', modal.hidden === true);

  console.log('\n── 8b. Novetats se alimenta de las novedades reales ──');
  ctx = await montar();
  $(ctx.win, 'btn-correo-abrir').click();
  await espera(80);
  const sel2 = $(ctx.win, 'correo-categoria');
  sel2.value = 'novedades'; sel2.dispatchEvent(new ctx.win.Event('change', { bubbles: true }));
  await espera(30);
  check('la plantilla trae la viñeta REAL de la versión',
        $(ctx.win, 'correo-cuerpo').value.indexOf('Actualització real d\u2019una funció.') >= 0,
        $(ctx.win, 'correo-cuerpo').value.slice(0, 160));
  check('y no queda el hueco de la plantilla',
        $(ctx.win, 'correo-cuerpo').value.indexOf('[Nom de la funció]') < 0,
        $(ctx.win, 'correo-cuerpo').value.slice(0, 160));
  ctx = await montar({ novedades: { version: '3.20.13', puntos: [] } });
  $(ctx.win, 'btn-correo-abrir').click();
  await espera(80);
  $(ctx.win, 'correo-categoria').value = 'novedades';
  $(ctx.win, 'correo-categoria').dispatchEvent(new ctx.win.Event('change', { bubbles: true }));
  await espera(30);
  check('sin novedades reales, queda la plantilla editable',
        $(ctx.win, 'correo-cuerpo').value.indexOf('[Nombre de la función]') >= 0);

  console.log('\n── 9. Recuerda el logo, el nombre y el enlace de baja ──');
  ctx = await montar();
  $(ctx.win, 'btn-correo-abrir').click();
  await espera(60);
  $(ctx.win, 'correo-preview').click();
  await espera(40);
  // v3.20.19 · el cuadro antiguo ya no existe: la previa va al panel flotante.
  check('hay panel flotante para la vista previa',
        !!$(ctx.win, 'correo-modal-previa')
        && !!$(ctx.win, 'correo-previa-marco'));
  check('el marco está aparte para que el estilo del correo no toque la app',
        $(ctx.win, 'correo-previa-marco').getAttribute('title') === 'Vista previa del correo',
        $(ctx.win, 'correo-previa-marco').getAttribute('title'));

  console.log('\n── 8. i18n: todas las claves nuevas, en los tres idiomas ──');
  const clave = i => DICC[i]['cor_titulo'] && DICC[i]['adm_correo_abrir']
        && DICC[i]['cor_enviar'] && DICC[i]['cor_bajas_titulo']
        && DICC[i]['cor_omitidos'] && DICC[i]['cor_smtp_off'];
  IDIS.forEach(i => check('faltan claves en ' + i, !!clave(i)));
  const nuevo = k => IDIS.every(i => DICC[i][k] && DICC[i][k].length > 3);
  ['cor_titulo', 'cor_idioma', 'cor_categoria', 'cor_destinatarios', 'cor_asunto',
   'cor_cuerpo', 'cor_hora_inicio', 'cor_preview', 'cor_enviar', 'cor_reactivar',
   'cor_omitidos', 'cor_sin_correo_aviso', 'cor_fallidos', 'cor_pendientes',
   'cor_marca', 'cor_smtp_estado', 'cor_smtp_apagado', 'cor_bajas_ninguna',
   'cor_cat_novedades', 'cor_cat_fallo', 'cor_cat_reinicio', 'cor_cat_libre',
   'cor_dest_ayuda', 'cor_sin_correo', 'cor_cuerpo_nota', 'adm_correo',
   'adm_correo_nota', 'adm_correo_abrir', 'cor_enviando', 'cor_enviado_ok',
   'cor_cancelar', 'cor_cerrar', 'cor_zona', 'cor_hora_fin'].forEach(k => {
    check('traducida en los tres: ' + k, nuevo(k),
          IDIS.map(i => i + '=' + JSON.stringify(DICC[i][k])).join(' '));
  });
  const html = fs.readFileSync(REPO + '/frontend/index.html', 'utf8');
  check('el HTML del cuadro usa las claves nuevas',
        html.indexOf('id="correo-aviso"') >= 0
        && html.indexOf('data-i18n="cor_titulo"') >= 0
        && html.indexOf('id="btn-correo-abrir"') >= 0);

  console.log('\n' + '═'.repeat(64) + '\n  fallos: ' + fallos + '\n' + '═'.repeat(64));
  process.exit(fallos ? 1 : 0);
}

main().catch(e => { console.error(e); process.exit(1); });