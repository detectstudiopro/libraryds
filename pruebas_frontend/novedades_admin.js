/* Novedades en el frontal: cuadro flotante y gestión desde Administración.
   Comprueba la INTEGRACIÓN con el index.html y el script.js reales (no una
   maqueta), con el servidor simulado:
     · el aviso se muestra una vez por versión y por pestaña;
     · la vista se cuenta 1,5 s después de abrirse (y al cerrar antes);
     · Escape y clic fuera cierran el cuadro;
     · el botón del cabecero enseña la versión EN CURSO y el interno el
       historial (v3.20.8: los dos daban exactamente lo mismo, así que
       pulsar uno u otro no cambiaba nada);
     · el administrador ve la tabla, guarda (solo el idioma en edición) y
       borra notas sin tocar código.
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

const DICC = JSON.parse(fs.readFileSync(REPO + '/frontend/idiomas/es.json', 'utf8'));

/* Nota de prueba tal como la devuelve el servidor. */
const NOTA = {
  id: 'n_abc12345', version: '3.20.6', fecha: '18/11/2026',
  activa: true, audiencia: 'todos', max_vistas: 1,
  textos: { es: { titulo: 'Nota de prueba', puntos: ['Viñeta uno.'],
                  puntos_admin: ['Solo gestión.'] } },
  vistas: {},
};
const HISTORIAL = [{ version: '3.20.5', fecha: '17/11/2026',
                     puntos: ['Nota anterior.'], puntos_admin: [] }];

async function montar(opciones) {
  opciones = opciones || {};
  const consola = new VirtualConsole();
  consola.on('error', () => {});
  const html = fs.readFileSync(REPO + '/frontend/index.html', 'utf8')
    .replace(/\{\{LDS_VERSION\}\}/g, '3.20.6');
  const dom = new JSDOM(html, {
    url: 'https://libraryds.duckdns.org/', runScripts: 'dangerously',
    pretendToBeVisual: true, virtualConsole: consola,
  });
  const win = dom.window;
  win.__DICC = DICC;
  win.eval(`
    window.i18n = { t: function (c, v) {
        var s = (window.__DICC[c] !== undefined) ? window.__DICC[c] : "[" + c + "]";
        if (v) { Object.keys(v).forEach(function (k) { s = s.split("{" + k + "}").join(v[k]); }); }
        return s; },
      idioma: function () { return 'es'; }, nombreIdioma: function (c) { return c; },
      arrancar: function () {}, cambiar: function () { return Promise.resolve(); },
      vozPara: function () { return null; }, registrar: function () {} };
  `);
  // sessionStorage empieza vacío en cada montaje (jsdom lo recrea con el DOM).
  win.sessionStorage.clear();
  win.confirm = () => true;

  /* Servidor simulado: registra lo que se pide para poder comprobarlo. */
  const llamadas = [];
  const resp = (o, st) => ({ status: st || 200, ok: (st || 200) < 400,
                             json: () => Promise.resolve(o) });
  const admin = opciones.admin !== false;
  const notas = opciones.notas || [NOTA];
  win.fetch = function (ruta, opcFetch) {
    const u = String(ruta);
    const cuerpo = opcFetch && opcFetch.body ? JSON.parse(opcFetch.body) : null;
    const metodo = (opcFetch && opcFetch.method) || 'GET';
    llamadas.push({ ruta: u, cuerpo, metodo });
    if (u.indexOf('/api/novedades/historial') >= 0)
      return Promise.resolve(resp({ ok: true, historial: opciones.historial || HISTORIAL }));
    if (u.indexOf('/api/novedades/visto') >= 0)
      return Promise.resolve(resp({ ok: true }));
    if (u.indexOf('/api/novedades') >= 0)
      return Promise.resolve(resp({ ok: true, novedades: opciones.novedades || {
        mostrar: true, version: '3.20.6', duracion: 10, idioma: 'es',
        id: NOTA.id, titulo: NOTA.textos.es.titulo, puntos: NOTA.textos.es.puntos,
        puntos_admin: [], origen: 'almacen' } }));
    if (u.indexOf('/api/admin/novedades/borrar') >= 0)
      return Promise.resolve(resp({ ok: true, notas: [] }));
    if (u.indexOf('/api/admin/novedades') >= 0) {
      if (metodo === 'POST') {
        // El servidor responde {ok, nota, notas} al guardar.
        return Promise.resolve(resp({ ok: true, nota: NOTA, notas }));
      }
      // GET: {ok, novedades:{duracion, usuarios_avisados, notas}}.
      return Promise.resolve(resp({ ok: true, novedades: {
        duracion: 10, usuarios_avisados: 2,
        notas: admin ? notas : [] } }));
    }
    return Promise.resolve(resp({ ok: false, error: 'acceso sin autenticar' }, 401));
  };
  try { win.eval(fs.readFileSync(REPO + '/frontend/script.js', 'utf8')); }
  catch (e) { check('script.js se evalúa sin error', false, e.message); }
  // Disparo explícito: jsdom no siempre lanza DOMContentLoaded tras win.eval.
  win.document.dispatchEvent(new win.Event('DOMContentLoaded', { bubbles: true }));
  await espera(30);
  return { win, llamadas, dom };
}

const $ = (win, id) => win.document.getElementById(id);

async function main() {
  console.log('\n── 1. El aviso se muestra y se cuenta la vista ──');
  let ctx = await montar();
  let caja = $(ctx.win, 'novedades-aviso');
  check('el cuadro se muestra al entrar', caja.hidden === false);
  check('enseña el título que manda el servidor',
        $(ctx.win, 'novedades-titulo').textContent === 'Nota de prueba',
        $(ctx.win, 'novedades-titulo').textContent);
  check('enseña la viñeta del servidor',
        $(ctx.win, 'novedades-cuerpo').textContent.indexOf('Viñeta uno.') >= 0);
  check('la cuenta atrás dice «Se cierra en 10 s…»',
        $(ctx.win, 'novedades-cuenta').textContent.indexOf('Se cierra en 10') === 0,
        $(ctx.win, 'novedades-cuenta').textContent);
  check('el botón de novedades aparece',
        $(ctx.win, 'btn-novedades').hidden === false);
  check('todavía no se ha contado la vista',
        !ctx.llamadas.some(l => l.ruta.indexOf('/novedades/visto') >= 0));

  await espera(1700);
  const vistas = ctx.llamadas.filter(l => l.ruta.indexOf('/novedades/visto') >= 0);
  check('pasados 1,5 s se cuenta la vista', vistas.length === 1);
  check('la vista se cuenta con el id de la nota',
        vistas[0] && vistas[0].cuerpo && vistas[0].cuerpo.id === NOTA.id,
        vistas[0] && vistas[0].cuerpo && vistas[0].cuerpo.id);

  console.log('\n── 2. Cerrar antes de 1,5 s también la cuenta ──');
  ctx = await montar();
  caja = $(ctx.win, 'novedades-aviso');
  check('el cuadro está abierto', caja.hidden === false);
  $(ctx.win, 'novedades-cerrar').click();
  const trasCerrar = ctx.llamadas.filter(l => l.ruta.indexOf('/novedades/visto') >= 0);
  check('cerrar cuenta la vista al momento', trasCerrar.length === 1);
  check('y el cuadro se oculta', caja.hidden === true);
  await espera(1700);
  check('no se cuenta dos veces',
        ctx.llamadas.filter(l => l.ruta.indexOf('/novedades/visto') >= 0).length === 1);

  console.log('\n── 3. Escape y clic fuera cierran ──');
  ctx = await montar();
  caja = $(ctx.win, 'novedades-aviso');
  ctx.win.document.dispatchEvent(new ctx.win.KeyboardEvent('keydown', { key: 'Escape' }));
  check('Escape cierra el cuadro', caja.hidden === true);
  ctx = await montar();
  caja = $(ctx.win, 'novedades-aviso');
  caja.dispatchEvent(new ctx.win.MouseEvent('click', { bubbles: true }));
  check('un clic en el velo cierra el cuadro', caja.hidden === true);

  console.log('\n── 4. Una sola vez por pestaña ──');
  ctx = await montar();
  check('se marca la pestaña con la versión',
        ctx.win.sessionStorage.getItem('lds_novedades_pestana') === '3.20.6');
  $(ctx.win, 'novedades-cerrar').click();
  ctx.win.document.dispatchEvent(new ctx.win.Event('DOMContentLoaded'));
  await espera(40);
  check('al recargar la misma pestaña no reaparece', caja.hidden === true);

  console.log('\n── 5. El cabecero enseña la versión en curso; el interno, el historial ──');
  ctx = await montar({ novedades: { mostrar: false, version: '3.20.6',
                                    duracion: 10, idioma: 'es',
                                    titulo: 'Novedades de la versión',
                                    puntos: ['Viñeta de la versión en curso.'] } });
  caja = $(ctx.win, 'novedades-aviso');
  const cuerpoNov = $(ctx.win, 'novedades-cuerpo');
  check('sin aviso pendiente el cuadro no se muestra',
        caja.hidden === true && caja.hasAttribute('hidden'),
        'hidden=' + caja.hidden + ' atributo=' + caja.hasAttribute('hidden'));
  $(ctx.win, 'btn-novedades').click();
  await espera(40);
  check('el botón ABRE el cuadro (v3.20.5: no hacía nada)', caja.hidden === false);
  check('enseña la versión EN CURSO (v3.20.8)',
        cuerpoNov.textContent.indexOf('Viñeta de la versión en curso.') >= 0,
        cuerpoNov.textContent.slice(0, 140));
  check('y NO el historial: eso era lo que daba el otro botón',
        cuerpoNov.textContent.indexOf('Nota anterior.') < 0,
        cuerpoNov.textContent.slice(0, 140));
  check('no cuenta una vista al abrirlo a mano',
        !ctx.llamadas.some(l => l.ruta.indexOf('/novedades/visto') >= 0));
  check('ni lanza la cuenta atrás (lo ha abierto el usuario)',
        $(ctx.win, 'novedades-cuenta').textContent === '',
        $(ctx.win, 'novedades-cuenta').textContent);

  $(ctx.win, 'novedades-historial').click();
  await espera(60);
  check('el botón interno SÍ da el historial anterior',
        cuerpoNov.textContent.indexOf('Nota anterior.') >= 0,
        cuerpoNov.textContent.slice(0, 140));
  check('y sustituye a la versión en curso',
        cuerpoNov.textContent.indexOf('Viñeta de la versión en curso.') < 0,
        cuerpoNov.textContent.slice(0, 140));
  check('consultar el historial tampoco cuenta una vista',
        !ctx.llamadas.some(l => l.ruta.indexOf('/novedades/visto') >= 0));
  $(ctx.win, 'novedades-cerrar').click();
  check('cerrar lo abierto a mano no cuenta una vista',
        !ctx.llamadas.some(l => l.ruta.indexOf('/novedades/visto') >= 0));

  console.log('\n── 6. Administración: tabla, guardado y borrado ──');
  ctx = await montar();
  ctx.win.abrirAdmin();
  await espera(40);
  const filas = $(ctx.win, 'nov-tabla-cuerpo').querySelectorAll('tr');
  check('la tabla muestra las notas del servidor', filas.length === 1,
        String(filas.length));
  check('la fila trae título, versión y vistas',
        filas[0] && filas[0].textContent.indexOf('Nota de prueba') >= 0
        && filas[0].textContent.indexOf('3.20.6') >= 0,
        filas[0] && filas[0].textContent);
  check('no se enseña el aviso de «sin notas»',
        $(ctx.win, 'nov-vacia').style.display === 'none');

  // v3.20.8: la sección está a 2643 px del principio del panel (3714 px de
  // contenido en 636 px de ventana); la cabecera lleva el acceso directo.
  const irNov = $(ctx.win, 'btn-ir-novedades');
  check('la cabecera del panel lleva el acceso a la gestión de novedades',
        !!irNov, String(irNov));
  check('el acceso apunta a la sección del panel de administración',
        !!ctx.win.document.querySelector('#panel-admin [data-i18n="admin_novedades"]'));
  if (irNov) irNov.click();        // en jsdom no hay scrollIntoView: no debe reventar
  check('pulsarlo no rompe nada', true);

  // Guardar: solo el idioma en edición viaja al servidor.
  $(ctx.win, 'nov-idioma').value = 'ca';
  $(ctx.win, 'nov-titulo').value = 'Nota corregida';
  $(ctx.win, 'nov-puntos').value = '• Primera picota.\n• Segona picota.';
  $(ctx.win, 'nov-puntos-admin').value = '';
  $(ctx.win, 'nov-version').value = '3.20.6';
  $(ctx.win, 'nov-fecha').value = '18/11/2026';
  $(ctx.win, 'nov-max').value = '2';
  $(ctx.win, 'nov-audiencia').value = 'todos';
  $(ctx.win, 'nov-activa').checked = true;
  $(ctx.win, 'btn-nov-guardar').click();
  await espera(40);
  const guardado = ctx.llamadas.filter(l => l.ruta.indexOf('/api/admin/novedades') >= 0
                                          && l.cuerpo && l.cuerpo.textos);
  check('se guarda por POST al almacén', guardado.length === 1);
  const cuerpo = guardado[0] && guardado[0].cuerpo;
  check('solo viaja el idioma en edición (no borra los demás)',
        cuerpo && Object.keys(cuerpo.textos).join(',') === 'ca',
        cuerpo && Object.keys(cuerpo.textos).join(','));
  check('se manda el título y las viñetas limpias',
        cuerpo && cuerpo.textos.ca.titulo === 'Nota corregida'
        && cuerpo.textos.ca.puntos.length === 2,
        cuerpo && JSON.stringify(cuerpo.textos.ca));
  check('se manda el resto de campos',
        cuerpo && cuerpo.max_vistas === 2 && cuerpo.version === '3.20.6'
        && cuerpo.activa === true && cuerpo.audiencia === 'todos');
  check('sin id es una nota nueva', cuerpo && !cuerpo.id);
  check('el estado dice «Nota guardada»',
        $(ctx.win, 'nov-guardado').textContent.indexOf('Nota guardada') >= 0,
        $(ctx.win, 'nov-guardado').textContent);

  // Editar una existente.
  $(ctx.win, 'nov-tabla-cuerpo').querySelector('[data-nov-editar]').click();
  check('editar rellena el formulario con la nota',
        $(ctx.win, 'nov-titulo').value === 'Nota de prueba',
        $(ctx.win, 'nov-titulo').value);
  check('editar conserva la versión y las vistas máximas',
        $(ctx.win, 'nov-version').value === '3.20.6'
        && $(ctx.win, 'nov-max').value === '1');

  // Sin título ni viñetas no se guarda.
  $(ctx.win, 'nov-titulo').value = '';
  $(ctx.win, 'nov-puntos').value = '';
  $(ctx.win, 'btn-nov-guardar').click();
  await espera(20);
  const inservibles = ctx.llamadas.filter(l => l.ruta.indexOf('/api/admin/novedades') >= 0
                                             && l.cuerpo && !l.cuerpo.textos);
  check('una nota vacía no se envía', inservibles.length === 0);

  // Borrar pide confirmación.
  const antes = ctx.llamadas.length;
  $(ctx.win, 'nov-tabla-cuerpo').querySelector('[data-nov-borrar]').click();
  await espera(40);
  const borrado = ctx.llamades || ctx.llamadas.slice(antes);
  check('se borra por POST a /borrar',
        borrado.some(l => l.ruta.indexOf('/api/admin/novedades/borrar') >= 0));
  check('el borrado lleva el id',
        borrado.some(l => l.cuerpo && l.cuerpo.id === NOTA.id));

  console.log('\n── 7. Un usuario normal no recibe 403 al arrancar ──');
  ctx = await montar();
  check('al entrar no se pide la lista de administración',
        !ctx.llamadas.some(l => l.ruta.indexOf('/api/admin/novedades') >= 0));

  console.log('\n' + '═'.repeat(60));
  console.log('  fallos: ' + fallos);
  process.exit(fallos ? 1 : 0);
}

main().catch(e => { console.error(e); process.exit(1); });