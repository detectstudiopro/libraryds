/* Escritor en el frontal (auth.js/escritor.js reales, jsdom).
   Comprueba la INTEGRACIÓN, no una maqueta:
     · la pestaña «Escritor» existe y va después de «Consultas IA»;
     · el panel se abre y muestra los tres universos;
     · los tres universos muestran SUS categorías exactas (6, 5 y 4);
     · los textos del HTML de reserva y los diccionarios coinciden;
     · la identidad visual reutiliza las variables de LibraryDS;
     · en móvil no hay desbordamientos esenciales.
   Requiere jsdom: LDS_JSDOM=/ruta/a/jsdom. */
const fs = require('fs');
let _jsdom;
try { _jsdom = require(process.env.LDS_JSDOM || './node_modules/jsdom'); }
catch (e) { _jsdom = require(process.env.LDS_JSDOM || 'jsdom'); }
const { JSDOM, VirtualConsole } = _jsdom;
const REPO = process.env.LDS_REPO || '.';
let fallos = 0;
const check = (n, c, d) => { console.log('  ' + (c ? '✔' : '✗') + ' ' + n + (c ? '' : ' — ' + (d || ''))); if (!c) fallos++; };

const UNIVERSOS = {
  libro: ['esc_cat_personajes', 'esc_cat_lugares', 'esc_cat_objetos',
          'esc_cat_cronologia', 'esc_cat_relaciones', 'esc_cat_documentacion',
          'esc_cat_buscar'],
  manuscrito: ['esc_cat_partes', 'esc_cat_capitulos', 'esc_cat_escritura',
               'esc_cat_notas', 'esc_cat_versiones'],
  asistente: ['esc_cat_consultas', 'esc_cat_continuidad', 'esc_cat_analisis',
              'esc_cat_herramientas']
};

async function montar(ancho, datos) {
  const consola = new VirtualConsole();
  consola.on('error', () => {});
  const html = fs.readFileSync(REPO + '/frontend/index.html', 'utf8')
    .replace(/\{\{LDS_VERSION\}\}/g, '3.16.0');
  const dom = new JSDOM(html, {
    url: 'https://libraryds.duckdns.org/', runScripts: 'dangerously',
    pretendToBeVisual: true, virtualConsole: consola,
    resources: undefined
  });
  // jsdom no carga ficheros externos: se inyectan a mano (style.css, escritor.js)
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
    // usa al renderizar (por eso index.html carga script.js antes). En esta
    // prueba no se carga script.js: se inyecta el MISMO atajo (decisión de
    // entorno de pruebas, no cambia la aplicación).
    var _t = function (clave, campos) {
      return window.i18n ? window.i18n.t(clave, campos) : clave;
    };
  `);
  /* Servidor simulado: por defecto, sesión sin libros (Escritor pide un libro).
     Con `datos` se inyectan libros y contenido para probar el render real. */
  const rutas = datos || {};
  const resp = (o) => Promise.resolve({ status: 200, json: () => Promise.resolve(o) });
  const porDefecto = function (u) {
    if (u.indexOf('/api/escritor/estado') >= 0)
      return resp({ ok: true, usuario: 'ana', rol: 'free', privado: false,
                    libros: rutas._libros || [] });
    if (u.indexOf('/universo') >= 0)
      return resp({ ok: true, tipos: rutas._tipos || {}, relaciones: [] });
    if (u.indexOf('/manuscrito') >= 0)
      return resp(rutas._manuscrito ||
                  { ok: true, partes: [], capitulos: [], notas: [] });
    return resp({ ok: false, error: 'acceso sin autenticar' });
  };
  win.fetch = function (ruta, opciones) {
    const u = String(ruta);
    if (rutas[u]) return rutas[u](opciones);
    return porDefecto(u);
  };
  try { win.eval(fs.readFileSync(REPO + '/frontend/auth.js', 'utf8')); }
  catch (e) { /* auth.js puede necesitar más DOM: no es objeto de esta prueba */ }
  try { win.eval(fs.readFileSync(REPO + '/frontend/escritor.js', 'utf8')); }
  catch (e) { check('escritor.js se evalúa sin error', false, e.message); }
  if (ancho) {
    Object.defineProperty(win, 'innerWidth', { value: ancho, configurable: true });
  }
  await new Promise(r => setTimeout(r, 700));
  return win;
}

(async () => {
  console.log('  ═══ Escritor: integración en LibraryDS (frontal real) ═══');

  /* 1) navegación */
  const nav = fs.readFileSync(REPO + '/frontend/index.html', 'utf8');
  const orden = [...nav.matchAll(/data-panel="([a-z]+)"/g)].map(m => m[1]);
  check('la pestaña «Escritor» está en la navegación',
        orden.indexOf('escritor') >= 0, JSON.stringify(orden));
  check('va DESPUÉS de «Consultas IA»',
        orden.indexOf('escritor') === orden.indexOf('consultas') + 1,
        JSON.stringify(orden.slice(-3)));
  check('no se ha alterado el resto de pestañas',
        orden.length === 8 && orden[0] === 'documento', JSON.stringify(orden));
  check('el panel de Escritor existe en el HTML',
        /id="panel-escritor"/.test(nav));
  check('escritor.js se carga tras auth.js',
        nav.indexOf('escritor.js') > nav.indexOf('auth.js'));
  check('la carga usa la versión del servidor (marcador)',
        /escritor\.js\?v=\{\{LDS_VERSION\}\}/.test(nav));

  /* 2) tres universos y sus categorías (con un libro para que rendericen) */
  const CON_LIBRO = {
    _libros: [{ id: 'lb_prueba', titulo: 'Mi novela', propietario: 'ana',
                creado_ts: 1, mod_ts: 2 }],
    _tipos: { personaje: [], lugar: [], objeto: [], evento: [] }
  };
  let w = await montar(null, CON_LIBRO);
  const doc = w.document;
  const pestanas = [...doc.querySelectorAll('.esc-pestana')];
  check('hay exactamente TRES universos', pestanas.length === 3,
        String(pestanas.length));
  check('los universos son los acordados',
        pestanas.map(p => p.getAttribute('data-universo')).join(',')
        === 'libro,manuscrito,asistente',
        pestanas.map(p => p.getAttribute('data-universo')).join(','));
  for (const [clave, cats] of Object.entries(UNIVERSOS)) {
    const btn = pestanas.find(p => p.getAttribute('data-universo') === clave);
    btn.click();
    await new Promise(r => setTimeout(r, 300));
    const ids = [...doc.querySelectorAll('.esc-cat')].map(b => b.getAttribute('data-cat'));
    check(`universo ${clave}: muestra SUS ${cats.length} categorías`,
          ids.length === cats.length, JSON.stringify(ids));
    const textos = [...doc.querySelectorAll('.esc-cat')]
      .map(b => b.textContent.replace(/\s+/g, ' ').trim());
    check(`universo ${clave}: las categorías tienen texto (i18n)`,
          textos.every(t => t.length > 2 && !/^\[/.test(t)),
          JSON.stringify(textos));
  }

  /* 2b) el buscador funciona contra el servidor simulado
          (se vuelve al universo del libro: la última vista era el asistente) */
  const tabLibro = [...doc.querySelectorAll('.esc-pestana')]
    .find(p => p.getAttribute('data-universo') === 'libro');
  tabLibro.click();
  await new Promise(r => setTimeout(r, 300));
  const busc = [...doc.querySelectorAll('.esc-cat')]
    .find(b => b.getAttribute('data-cat') === 'buscar');
  check('existe la categoría «Buscar»', !!busc,
        JSON.stringify([...doc.querySelectorAll('.esc-cat')]
          .map(b => b.getAttribute('data-cat'))));
  if (busc) {
    busc.click();
    await new Promise(r => setTimeout(r, 300));
    check('el buscador tiene campo y botón',
          !!w.document.getElementById('esc-buscar-q')
          && !!w.document.getElementById('esc-buscar-ir'));
    // servidor que devuelve un resultado real
    w.fetch = (function (original) {
      return function (ruta) {
        if (String(ruta).indexOf('/buscar?q=') >= 0) {
          return Promise.resolve({ status: 200, json: function () {
            return Promise.resolve({ ok: true, resultado: {
              elementos: [{ id: 'e1', nombre: 'Madrid', tipo: 'lugar',
                            fragmento: '…la ciudad de Madrid…' }],
              capitulos: [], notas: [], documentos: [], total: 1 } }); } });
        }
        return original.apply(null, arguments);
      };
    })(w.fetch);
    w.document.getElementById('esc-buscar-q').value = 'Madrid';
    w.document.getElementById('esc-buscar-ir').click();
    await new Promise(r => setTimeout(r, 400));
    const txt = w.document.getElementById('esc-cat-cuerpo').textContent;
    check('la búsqueda muestra el resultado con su fragmento',
          txt.indexOf('Madrid') >= 0 && txt.indexOf('la ciudad de Madrid') >= 0,
          txt.slice(0, 90));
    check('indica cuántos resultados ha encontrado',
          /1 resultado/.test(txt), txt.slice(0, 60));
  }

  /* 2c) la documentación funciona (ya no es «En desarrollo») */
  const docBtn = [...doc.querySelectorAll('.esc-cat')]
    .find(b => b.getAttribute('data-cat') === 'documentacion');
  if (docBtn) {
    docBtn.click();
    await new Promise(r => setTimeout(r, 300));
    const tdocs = w.document.getElementById('esc-cat-cuerpo').textContent;
    check('la documentación tiene botón de subida',
          !!w.document.getElementById('esc-doc-subir'));
    check('la documentación ya no dice «En desarrollo»',
          tdocs.indexOf('En desarrollo') < 0, tdocs.slice(0, 60));
    check('explica que usa el almacén de LibraryDS',
          /mismo almac/.test(tdocs) || /LibraryDS/.test(tdocs), tdocs.slice(0, 60));
  }

  /* 2d) Universo Manuscrito: partes, editor y notas (bloque 3) */
  const CON_MANUSCRITO = {
    _libros: [{ id: 'lb_prueba', titulo: 'Mi novela', propietario: 'ana',
                creado_ts: 1, mod_ts: 2 }],
    _tipos: { personaje: [], lugar: [], objeto: [], evento: [] },
    '/api/escritor/libros/lb_prueba/manuscrito': () => Promise.resolve({ status: 200,
      json: () => Promise.resolve({ ok: true,
        partes: [{ id: 'pt_1', titulo: 'Primera parte', propietario: 'ana',
                   libro: 'lb_prueba', orden: 0 },
                 { id: 'pt_2', titulo: 'Segunda parte', propietario: 'ana',
                   libro: 'lb_prueba', orden: 1 }],
        capitulos: [{ id: 'cp_1', titulo: 'Capítulo 1', parte: 'pt_1',
                      contenido: 'Texto inicial del capítulo 1',
                      versiones: [], propietario: 'ana', libro: 'lb_prueba' },
                    { id: 'cp_2', titulo: 'Capítulo 2', parte: 'pt_1',
                      contenido: 'Texto del capítulo 2',
                      versiones: [], propietario: 'ana', libro: 'lb_prueba' }],
        notas: [{ id: 'nt_1', texto: 'idea suelta', capitulo: null, parte: null,
                  propietario: 'ana', libro: 'lb_prueba' }] }) })
  };
  let m = await montar(null, CON_MANUSCRITO);
  const mdoc = m.document;
  const pestM = [...mdoc.querySelectorAll('.esc-pestana')]
    .find(p => p.getAttribute('data-universo') === 'manuscrito');
  pestM.click();
  await new Promise(r => setTimeout(r, 300));

  /* partes: reordenar con los botones nuevos */
  const catPartes = [...mdoc.querySelectorAll('.esc-cat')]
    .find(b => b.getAttribute('data-cat') === 'partes');
  catPartes.click();
  await new Promise(r => setTimeout(r, 300));
  let cuerpo = mdoc.getElementById('esc-cat-cuerpo').textContent;
  check('partes: aparecen las partes del manuscrito',
        cuerpo.indexOf('Primera parte') >= 0 && cuerpo.indexOf('Segunda parte') >= 0,
        cuerpo.slice(0, 80));
  check('partes: hay botón de subir y de bajar',
        !!mdoc.querySelector('[data-pup]') && !!mdoc.querySelector('[data-pdn]'));
  check('partes: también editar y eliminar',
        !!mdoc.querySelector('[data-pe]') && !!mdoc.querySelector('[data-pb]'));
  // el reordenar manda la lista COMPLETA al servidor
  let ordenEnviado = null;
  m.fetch = (function (original) {
    return function (ruta, op) {
      if (String(ruta).indexOf('/orden-partes') >= 0) {
        ordenEnviado = JSON.parse(op.body).ids;
        return Promise.resolve({ status: 200, json: () => Promise.resolve({ ok: true }) });
      }
      return original.apply(null, arguments);
    };
  })(m.fetch);
  // subir la SEGUNDA parte (la primera ya está arriba: no debe hacer nada)
  mdoc.querySelectorAll('[data-pup]')[1].click();
  await new Promise(r => setTimeout(r, 300));
  check('partes: subir manda el orden completo al servidor',
        Array.isArray(ordenEnviado) && ordenEnviado.length === 2
        && ordenEnviado[0] === 'pt_2', JSON.stringify(ordenEnviado));

  /* editor: estados y protección del texto */
  const catEsc = [...mdoc.querySelectorAll('.esc-cat')]
    .find(b => b.getAttribute('data-cat') === 'escritura');
  catEsc.click();
  await new Promise(r => setTimeout(r, 300));
  const area = mdoc.getElementById('esc-ed-texto');
  check('editor: existe el área de escritura', !!area);
  check('editor: muestra el contenido real del capítulo',
        area && area.value === 'Texto inicial del capítulo 1',
        area && area.value.slice(0, 40));
  check('editor: arranca en estado «guardado»',
        mdoc.getElementById('esc-ed-estado').textContent.length > 0
        && mdoc.getElementById('esc-ed-estado').className.indexOf('guardado') >= 0,
        mdoc.getElementById('esc-ed-estado').className);
  // escribir → estado pendiente
  area.value = 'Texto editado a mano';
  area.dispatchEvent(new m.Event('input', { bubbles: true }));
  await new Promise(r => setTimeout(r, 50));
  check('editor: al escribir pasa a «pendiente»',
        mdoc.getElementById('esc-ed-estado').className.indexOf('pendiente') >= 0,
        mdoc.getElementById('esc-ed-estado').className);
  // guardar manual → vuelve a guardado
  let guardado = null;
  m.fetch = (function (original) {
    return function (ruta, op) {
      if (op && op.method === 'POST' && String(ruta).indexOf('/capitulos/cp_1') >= 0) {
        guardado = JSON.parse(op.body).contenido;
        return Promise.resolve({ status: 200, json: () => Promise.resolve({ ok: true }) });
      }
      return original.apply(null, arguments);
    };
  })(m.fetch);
  mdoc.getElementById('esc-ed-guardar').click();
  await new Promise(r => setTimeout(r, 300));
  check('editor: guardar manda el texto escrito TAL CUAL',
        guardado === 'Texto editado a mano', String(guardado).slice(0, 40));
  check('editor: vuelve al estado «guardado»',
        mdoc.getElementById('esc-ed-estado').className.indexOf('guardado') >= 0,
        mdoc.getElementById('esc-ed-estado').className);
  // cambiar de capítulo: conserva el texto de cada uno (navegación segura)
  const sel = mdoc.getElementById('esc-ed-sel');
  sel.value = 'cp_2';
  sel.dispatchEvent(new m.Event('change', { bubbles: true }));
  await new Promise(r => setTimeout(r, 400));
  check('editor: cambiar de capítulo muestra SU texto',
        mdoc.getElementById('esc-ed-texto').value === 'Texto del capítulo 2',
        mdoc.getElementById('esc-ed-texto').value.slice(0, 40));
  // cambiar de universo con texto pendiente y guardado que FALLA:
  // el texto no desaparece
  const area2 = mdoc.getElementById('esc-ed-texto');
  area2.value = 'texto que no debe perderse';
  area2.dispatchEvent(new m.Event('input', { bubbles: true }));
  await new Promise(r => setTimeout(r, 50));
  m.fetch = () => Promise.reject(new Error('sin red'));
  const pestLibroM = [...mdoc.querySelectorAll('.esc-pestana')]
    .find(p => p.getAttribute('data-universo') === 'libro');
  pestLibroM.click();
  await new Promise(r => setTimeout(r, 500));
  const trasFallo = mdoc.getElementById('esc-ed-texto');
  check('editor: si el guardado falla, el texto SIGUE en pantalla',
        trasFallo && trasFallo.value === 'texto que no debe perderse',
        trasFallo ? trasFallo.value.slice(0, 40) : 'sin editor');

  /* notas: separadas y con asociación a parte/capítulo */
  m = await montar(null, CON_MANUSCRITO);
  const ndoc = m.document;
  [...ndoc.querySelectorAll('.esc-pestana')]
    .find(p => p.getAttribute('data-universo') === 'manuscrito').click();
  await new Promise(r => setTimeout(r, 300));
  [...ndoc.querySelectorAll('.esc-cat')]
    .find(b => b.getAttribute('data-cat') === 'notas').click();
  await new Promise(r => setTimeout(r, 300));
  cuerpo = ndoc.getElementById('esc-cat-cuerpo').textContent;
  check('notas: muestra las notas existentes',
        cuerpo.indexOf('idea suelta') >= 0, cuerpo.slice(0, 60));
  ndoc.getElementById('esc-nuevo').click();
  await new Promise(r => setTimeout(r, 200));
  check('notas: el formulario tiene campo de PARTE',
        !!ndoc.getElementById('esc-n-p'));
  check('notas: y también de capítulo',
        !!ndoc.getElementById('esc-n-c'));
  check('notas: explica que no se mezcla con el manuscrito',
        ndoc.getElementById('esc-cat-cuerpo').textContent.indexOf('manuscrito') >= 0);
  check('notas: las partes del desplegable son las del libro',
        [...ndoc.getElementById('esc-n-p').options].some(o => o.value === 'pt_1'));

  /* versiones: vista real, no «En desarrollo» */
  [...ndoc.querySelectorAll('.esc-cat')]
    .find(b => b.getAttribute('data-cat') === 'versiones').click();
  await new Promise(r => setTimeout(r, 300));
  cuerpo = ndoc.getElementById('esc-cat-cuerpo').textContent;
  check('versiones: la vista está implementada',
        cuerpo.indexOf('En desarrollo') < 0, cuerpo.slice(0, 70));

  /* 2e) Asistente: análisis, continuidad, consultas y herramientas (bloque 4) */
  const CON_ASISTENTE = {
    _libros: [{ id: 'lb_prueba', titulo: 'Mi novela', propietario: 'ana',
                creado_ts: 1, mod_ts: 2 }],
    _tipos: { personaje: [], lugar: [], objeto: [], evento: [] },
    '/api/escritor/libros/lb_prueba/analisis': () => Promise.resolve({ status: 200,
      json: () => Promise.resolve({ ok: true, analisis: {
        partes: 1, capitulos: 3, capitulos_vacios: ['Capítulo 3'],
        palabras: 1500, caracteres: 9000, media_palabras: 500,
        capitulo_mas_largo: 'Capítulo 1',
        elementos: { personaje: 4, lugar: 2 }, notas: 5, relaciones: 3,
        versiones: 7, eventos: 6, posiciones_repetidas: 1 } }) }),
    '/api/escritor/libros/lb_prueba/continuidad': () => Promise.resolve({ status: 200,
      json: () => Promise.resolve({ ok: true, continuidad: {
        total: 2, hallazgos: [
          { codigo: 'capitulo_vacio', mensaje: '1 capítulo(s) sin texto: Capítulo 3',
            donde: 'manuscrito' },
          { codigo: 'posicion_repetida',
            mensaje: 'Dos acontecimientos ocupan la posición 2: El viaje y La espera',
            donde: 'cronologia' }] } }) })
  };
  let a = await montar(null, CON_ASISTENTE);
  const adoc = a.document;
  [...adoc.querySelectorAll('.esc-pestana')]
    .find(p => p.getAttribute('data-universo') === 'asistente').click();
  await new Promise(r => setTimeout(r, 300));
  const catsA = [...adoc.querySelectorAll('.esc-cat')].map(b => b.getAttribute('data-cat'));
  check('asistente: sus 4 categorías',
        JSON.stringify(catsA) === '["consultas","continuidad","analisis","herramientas"]',
        JSON.stringify(catsA));

  /* análisis: cifras reales, no «En desarrollo» */
  [...adoc.querySelectorAll('.esc-cat')]
    .find(b => b.getAttribute('data-cat') === 'analisis').click();
  await new Promise(r => setTimeout(r, 400));
  let t = adoc.getElementById('esc-cat-cuerpo').textContent;
  check('análisis: NO está en desarrollo', t.indexOf('En desarrollo') < 0,
        t.slice(0, 70));
  check('análisis: muestra palabras reales', t.indexOf('1500') >= 0, t.slice(0, 90));
  check('análisis: muestra el capítulo más largo',
        t.indexOf('Capítulo 1') >= 0, t.slice(0, 90));
  check('análisis: avisa de capítulos vacíos', t.indexOf('1') >= 0 &&
        /sin texto/.test(t), t.slice(0, 90));

  /* continuidad: hallazgos con su mensaje */
  [...adoc.querySelectorAll('.esc-cat')]
    .find(b => b.getAttribute('data-cat') === 'continuidad').click();
  await new Promise(r => setTimeout(r, 300));
  check('continuidad: botón de comprobación',
        !!adoc.getElementById('esc-cont-ir'));
  check('continuidad: explica que es local (sin motores IA)',
        /sin enviar nada|motores IA/.test(
          adoc.getElementById('esc-cat-cuerpo').textContent));
  adoc.getElementById('esc-cont-ir').click();
  await new Promise(r => setTimeout(r, 400));
  t = adoc.getElementById('esc-cat-cuerpo').textContent;
  check('continuidad: lista los hallazgos reales',
        t.indexOf('Capítulo 3') >= 0 && t.indexOf('posición 2') >= 0,
        t.slice(0, 120));
  check('continuidad: cuenta los hallazgos', /2/.test(t), t.slice(0, 60));

  /* consultas: formulario real que llama al punto único de IA */
  [...adoc.querySelectorAll('.esc-cat')]
    .find(b => b.getAttribute('data-cat') === 'consultas').click();
  await new Promise(r => setTimeout(r, 300));
  check('consultas: existe el campo de pregunta',
        !!adoc.getElementById('esc-ia-q') && !!adoc.getElementById('esc-ia-enviar'));
  // sin respuesta del servidor: se avisa, no se inventa nada
  a.fetch = () => Promise.resolve({ status: 503, json: () => Promise.resolve({
    ok: false, sin_motor: true,
    error: 'No hay ningún motor IA configurado en este entorno.' }) });
  adoc.getElementById('esc-ia-q').value = '¿Quién es Ana?';
  adoc.getElementById('esc-ia-enviar').click();
  await new Promise(r => setTimeout(r, 400));
  t = adoc.getElementById('esc-cat-cuerpo').textContent;
  check('consultas: sin motor se dice con claridad',
        t.indexOf('ningún motor IA configurado') >= 0, t.slice(0, 110));
  check('consultas: NO se muestra ninguna respuesta inventada',
        !/Ana es la protagonista/.test(t));

  /* herramientas: resumen y mejora reales */
  [...adoc.querySelectorAll('.esc-cat')]
    .find(b => b.getAttribute('data-cat') === 'herramientas').click();
  await new Promise(r => setTimeout(r, 300));
  check('herramientas: botón de resumen y campo de mejora',
        !!adoc.getElementById('esc-h-resumen')
        && !!adoc.getElementById('esc-h-txt')
        && !!adoc.getElementById('esc-h-mejorar'));
  let llamada = null;
  a.fetch = (ruta, op) => {
    llamada = { ruta: String(ruta), cuerpo: op && JSON.parse(op.body) };
    return Promise.resolve({ status: 200, json: () => Promise.resolve({
      ok: true, respuesta: 'Resumen de prueba' }) });
  };
  adoc.getElementById('esc-h-resumen').click();
  await new Promise(r => setTimeout(r, 300));
  check('herramientas: el resumen usa la ruta única de IA',
        llamada && llamada.ruta.indexOf('/api/escritor/ia/resumen') >= 0,
        llamada && llamada.ruta);
  check('herramientas: envía el libro abierto',
        llamada && llamada.cuerpo.libro === 'lb_prueba',
        JSON.stringify(llamada && llamada.cuerpo));
  t = adoc.getElementById('esc-cat-cuerpo').textContent;
  check('herramientas: muestra la respuesta del servidor',
        t.indexOf('Resumen de prueba') >= 0, t.slice(0, 80));

  /* 2f) con modo privado, el Asistente lo avisa en las categorías IA */
  a = await montar(null, Object.assign({}, CON_ASISTENTE, { _privado: true }));
  const a2 = a.document;
  // el servidor devuelve privado:true en /estado
  a.fetch = (function (original) {
    return function (ruta) {
      if (String(ruta).indexOf('/api/escritor/estado') >= 0)
        return Promise.resolve({ status: 200, json: () => Promise.resolve({
          ok: true, usuario: 'ana', rol: 'free', privado: true,
          libros: [{ id: 'lb_prueba', titulo: 'Mi novela' }] }) });
      return original.apply(null, arguments);
    };
  })(a.fetch);
  await a.Escritor.cargar();
  await new Promise(r => setTimeout(r, 300));
  [...a2.querySelectorAll('.esc-pestana')]
    .find(p => p.getAttribute('data-universo') === 'asistente').click();
  await new Promise(r => setTimeout(r, 300));
  [...a2.querySelectorAll('.esc-cat')]
    .find(b => b.getAttribute('data-cat') === 'consultas').click();
  await new Promise(r => setTimeout(r, 300));
  t = a2.getElementById('esc-cat-cuerpo').textContent;
  check('modo privado: el Asistente lo avisa en consultas',
        t.indexOf('desactiva todos los motores IA') >= 0
        || t.indexOf('modo privado') >= 0 || t.indexOf('IA están desactivadas') >= 0,
        t.slice(0, 110));

  /* 2g) «Mis datos»: integridad, copia, exportación, auditoría y borrado
         (bloque 5, acciones 121–150) */
  const CON_DATOS = {
    _libros: [{ id: 'lb_prueba', titulo: 'Mi novela', propietario: 'ana',
                creado_ts: 1, mod_ts: 2 }],
    _tipos: { personaje: [], lugar: [], objeto: [], evento: [] },
    '/api/escritor/integridad': () => Promise.resolve({ status: 200,
      json: () => Promise.resolve({ ok: true, total: 0,
        ficheros: [{ nombre: 'escritor_libros.json', permisos: '0o600',
                     legible: true, existe: true }],
        hallazgos: [] }) }),
    '/api/escritor/respaldo': () => Promise.resolve({ status: 200,
      json: () => Promise.resolve({ ok: true, directorio: '20261113_120000',
                                    ficheros: 7 }) }),
    '/api/escritor/exportar': () => Promise.resolve({ status: 200,
      json: () => Promise.resolve({ ok: true, formato: 'libraryds-escritor',
        version: 1, libros: [{ id: 'lb_prueba', titulo: 'Mi novela' }],
        manuscrito: { partes: [], capitulos: [], notas: [] } }) }),
    '/api/escritor/auditoria': () => Promise.resolve({ status: 200,
      json: () => Promise.resolve({ ok: true, eventos: [
        { ts: 1794500000, usuario: 'ana', accion: 'exportar',
          detalle: '1 libros' },
        { ts: 1794490000, usuario: 'ana', accion: 'respaldo',
          detalle: '7 ficheros' }] }) }),
    '/api/escritor/borrar-datos': () => Promise.resolve({ status: 200,
      json: () => Promise.resolve({ ok: true,
        borrado: { libros: 1, elementos: 2, documentos: 1 } }) })
  };
  let dm = await montar(null, CON_DATOS);
  const ddoc = dm.document;
  dm.HTMLAnchorElement.prototype.click = function () {};  // sin navegación
  [...ddoc.querySelectorAll('.esc-pestana')]
    .find(p => p.getAttribute('data-universo') === 'asistente').click();
  await new Promise(r => setTimeout(r, 300));
  [...ddoc.querySelectorAll('.esc-cat')]
    .find(b => b.getAttribute('data-cat') === 'herramientas').click();
  await new Promise(r => setTimeout(r, 300));
  const dmsg = () => ddoc.getElementById('esc-d-msg').textContent;
  const dlista = () => ddoc.getElementById('esc-d-lista');
  check('mis datos: están los cinco controles',
        ['esc-d-integridad', 'esc-d-respaldo', 'esc-d-exportar',
         'esc-d-auditoria', 'esc-d-borrar']
          .every(id => ddoc.getElementById(id)));
  check('mis datos: nada «En desarrollo»',
        ddoc.getElementById('esc-cat-cuerpo').textContent
          .indexOf('En desarrollo') < 0);

  /* integridad */
  ddoc.getElementById('esc-d-integridad').click();
  await new Promise(r => setTimeout(r, 300));
  check('mis datos: integridad informa si no hay incidencias',
        /Sin incidencias/.test(dmsg()), dmsg());

  /* hallazgos reales: se listan, no se ocultan */
  dm.fetch = (ruta) => {
    if (String(ruta).indexOf('/api/escritor/integridad') >= 0)
      return Promise.resolve({ status: 200, json: () => Promise.resolve({
        ok: true, total: 1,
        ficheros: [{ nombre: 'escritor_libros.json', permisos: '0o600',
                     legible: true, existe: true }],
        hallazgos: [{ codigo: 'nota_rota', donde: 'manuscrito',
                      detalle: 'apunta a un capítulo borrado' }] }) });
    return Promise.resolve({ status: 404, json: () => Promise.resolve({}) });
  };
  ddoc.getElementById('esc-d-integridad').click();
  await new Promise(r => setTimeout(r, 300));
  check('mis datos: los hallazgos se muestran con su código',
        /nota_rota/.test(dlista().textContent)
        && /capítulo borrado/.test(dlista().textContent),
        dlista().textContent.slice(0, 90));
  check('mis datos: avisa del número de hallazgos',
        /1 hallazgo/.test(dmsg()), dmsg());

  /* copia de seguridad */
  let llamadaD = null;
  dm.fetch = (ruta, op) => {
    llamadaD = { ruta: String(ruta), op: op };
    if (String(ruta).indexOf('/api/escritor/respaldo') >= 0)
      return Promise.resolve({ status: 200, json: () => Promise.resolve({
        ok: true, directorio: '20261113_120000', ficheros: 7 }) });
    if (String(ruta).indexOf('/api/escritor/exportar') >= 0)
      return Promise.resolve({ status: 200, json: () => Promise.resolve({
        ok: true, formato: 'libraryds-escritor', version: 1,
        libros: [{ id: 'lb_prueba', titulo: 'Mi novela' }],
        manuscrito: { partes: [], capitulos: [], notas: [] } }) });
    return Promise.resolve({ status: 404, json: () => Promise.resolve({}) });
  };
  ddoc.getElementById('esc-d-respaldo').click();
  await new Promise(r => setTimeout(r, 300));
  check('mis datos: la copia usa POST',
        llamadaD && llamadaD.ruta.indexOf('/api/escritor/respaldo') >= 0
        && llamadaD.op && llamadaD.op.method === 'POST',
        JSON.stringify(llamadaD && llamadaD.ruta));
  check('mis datos: informa cuántos ficheros copia',
        /7 ficheros/.test(dmsg()), dmsg());

  /* exportación */
  llamadaD = null;
  ddoc.getElementById('esc-d-exportar').click();
  await new Promise(r => setTimeout(r, 300));
  check('mis datos: la exportación pide su JSON',
        llamadaD && llamadaD.ruta.indexOf('/api/escritor/exportar') >= 0,
        llamadaD && llamadaD.ruta);
  check('mis datos: confirma con el número de libros exportados',
        /1 libro/.test(dmsg()), dmsg());

  /* auditoría */
  dm.fetch = (ruta) => {
    if (String(ruta).indexOf('/api/escritor/auditoria') >= 0)
      return Promise.resolve({ status: 200, json: () => Promise.resolve({
        ok: true, eventos: [
          { ts: 1794500000, usuario: 'ana', accion: 'exportar',
            detalle: '1 libros' },
          { ts: 1794490000, usuario: 'ana', accion: 'respaldo',
            detalle: '7 ficheros' }] }) });
    return Promise.resolve({ status: 404, json: () => Promise.resolve({}) });
  };
  ddoc.getElementById('esc-d-auditoria').click();
  await new Promise(r => setTimeout(r, 300));
  check('mis datos: la auditoría lista acciones reales',
        /exportar/.test(dlista().textContent)
        && /respaldo/.test(dlista().textContent),
        dlista().textContent.slice(0, 90));
  check('mis datos: cuenta los registros',
        /2 registro/.test(dmsg()), dmsg());

  /* auditoría vacía: se dice, no se inventa nada */
  dm.fetch = () => Promise.resolve({ status: 200,
    json: () => Promise.resolve({ ok: true, eventos: [] }) });
  ddoc.getElementById('esc-d-auditoria').click();
  await new Promise(r => setTimeout(r, 300));
  check('mis datos: sin registros se dice con claridad',
        /Todavía no hay registros/.test(dmsg()), dmsg());

  /* borrado: exige escribir BORRAR */
  let borradoLlamada = null;
  dm.fetch = (ruta, op) => {
    if (String(ruta).indexOf('/api/escritor/borrar-datos') >= 0) {
      borradoLlamada = { ruta: String(ruta), op: op };
      return Promise.resolve({ status: 200, json: () => Promise.resolve({
        ok: true, borrado: { libros: 1, elementos: 2, documentos: 1 } }) });
    }
    /* tras el borrado la interfaz recarga la lista de libros */
    return Promise.resolve({ status: 200, json: () => Promise.resolve({
      ok: true, usuario: 'ana', rol: 'free', privado: false, libros: [] }) });
  };
  ddoc.getElementById('esc-d-borrar').click();
  await new Promise(r => setTimeout(r, 200));
  check('mis datos: el borrado abre un diálogo de confirmación',
        !!ddoc.getElementById('esc-dialogo-in')
        && !!ddoc.getElementById('esc-dialogo-ok'));
  ddoc.getElementById('esc-dialogo-in').value = 'borrar';
  ddoc.getElementById('esc-dialogo-ok').click();
  await new Promise(r => setTimeout(r, 300));
  check('mis datos: sin BORRAR no se borra nada',
        /No se ha borrado nada/.test(dmsg())
        && borradoLlamada === null, dmsg());
  ddoc.getElementById('esc-d-borrar').click();
  await new Promise(r => setTimeout(r, 200));
  ddoc.getElementById('esc-dialogo-in').value = 'BORRAR';
  ddoc.getElementById('esc-dialogo-ok').click();
  await new Promise(r => setTimeout(r, 300));
  check('mis datos: con BORRAR se envía la confirmación exacta',
        borradoLlamada
        && borradoLlamada.ruta.indexOf('/api/escritor/borrar-datos') >= 0
        && JSON.parse(borradoLlamada.op.body).confirmar === 'BORRAR',
        JSON.stringify(borradoLlamada && borradoLlamada.op));
  check('mis datos: informa de lo borrado',
        /1 libro/.test(dmsg()) && /1 documento/.test(dmsg()), dmsg());

  /* error del servidor: se avisa, no se finge éxito */
  dm.fetch = () => Promise.resolve({ status: 500,
    json: () => Promise.resolve({ ok: false,
                                  error: 'Fallo interno' }) });
  ddoc.getElementById('esc-d-integridad').click();
  await new Promise(r => setTimeout(r, 300));
  check('mis datos: un fallo del servidor se muestra como error',
        /Fallo interno/.test(dmsg()), dmsg());

  /* 2h) ninguna clave i18n se escapa a la pantalla (fallo real visto en
          el navegador: «esc_cat_eventos» en la Cronología). Se recorren
          los 3 universos y sus 17 categorías con datos reales. */
  const CATEGORIAS = {
    libro: ['personaje', 'lugar', 'objeto', 'evento', 'relaciones',
            'documentacion', 'buscar'],
    manuscrito: ['partes', 'capitulos', 'escritura', 'notas', 'versiones'],
    asistente: ['consultas', 'continuidad', 'analisis', 'herramientas']
  };
  let wf = await montar(null, {
    _libros: [{ id: 'lb_prueba', titulo: 'Mi novela', propietario: 'ana',
                creado_ts: 1, mod_ts: 2 }],
    _tipos: { personaje: [{ id: 'el1', nombre: 'Ana', descripcion: 'protagonista',
                           notas: '', cuando: 'lunes', t: 1 }],
              lugar: [], objeto: [], evento: [{ id: 'ev1', nombre: 'El viaje',
                                               descripcion: 'al puerto',
                                               cuando: 'martes 2', t: 2 }] },
    _manuscrito: { partes: [{ id: 'pt1', titulo: 'Parte I', orden: 0 }],
                   capitulos: [{ id: 'cp1', titulo: 'Capítulo 1', contenido: 'texto',
                                 parte: 'pt1', orden: 0, versiones: [] }],
                   notas: [{ id: 'nt1', texto: 'revisar el puerto',
                             capitulo: 'cp1', parte: null }] },
    _relaciones: []
  });
  const fdoc = wf.document;
  const fugas = [];
  for (const [univ, cats] of Object.entries(CATEGORIAS)) {
    [...fdoc.querySelectorAll('.esc-pestana')]
      .find(p => p.getAttribute('data-universo') === univ).click();
    await new Promise(r => setTimeout(r, 250));
    for (const cat of cats) {
      const b = [...fdoc.querySelectorAll('.esc-cat')]
        .find(x => x.getAttribute('data-cat') === cat);
      if (!b) { fugas.push(univ + '/' + cat + ' (sin botón)'); continue; }
      b.click();
      await new Promise(r => setTimeout(r, 250));
      const txt = (fdoc.getElementById('esc-cat-cuerpo') || { textContent: '' })
        .textContent;
      const fuga = txt.match(/(esc|btn|doc|lit|nav|man)_[a-z0-9_]+/);
      if (fuga) fugas.push(univ + '/' + cat + ' → ' + fuga[0]);
    }
  }
  check('ninguna clave i18n se muestra como texto (17 categorías)',
        fugas.length === 0, fugas.join(' | '));

  /* 3) textos de reserva del HTML (si i18n no carga, no queda a medias) */
  check('el mensaje del modo privado es EXACTO',
        /Esta opción desactiva todos los motores IA para que los datos no salgan de este entorno/
          .test(fs.readFileSync(REPO + '/frontend/index.html', 'utf8')));

  /* 4) diccionarios: las tres idiomas tienen todo */
  for (const id of ['es', 'ca', 'en']) {
    const d = JSON.parse(fs.readFileSync(REPO + '/frontend/idiomas/' + id + '.json', 'utf8'));
    for (const k of ['nav_escritor', 'esc_titulo', 'esc_univ_libro',
                     'esc_univ_manuscrito', 'esc_univ_asistente',
                     'esc_privado_msg', 'esc_estado_guardando',
                     'esc_estado_guardado', 'esc_estado_pendiente',
                     'esc_error_guardar', 'esc_en_desarrollo',
                     'esc_nota_ayuda', 'esc_subir', 'esc_bajar',
                     'esc_no_pierdes_texto',
                     'esc_consulta_preg', 'esc_consulta_enviar',
                     'esc_continuidad_ir', 'esc_continuidad_ok',
                     'esc_analisis_palabras', 'esc_analisis_capitulos',
                     'esc_herr_resumen', 'esc_herr_mejorar_btn',
                     'esc_ia_error',
                     'esc_d_titulo', 'esc_d_desc', 'esc_d_integridad',
                     'esc_d_respaldo', 'esc_d_exportar', 'esc_d_auditoria',
                     'esc_d_borrar', 'esc_d_error', 'esc_d_ok_integridad',
                     'esc_d_hallazgos', 'esc_d_ok_respaldo',
                     'esc_d_ok_exportar', 'esc_d_auditoria_vacio',
                     'esc_d_ok_auditoria', 'esc_d_borrar_preg',
                     'esc_d_borrar_mal', 'esc_d_ok_borrado']) {
      check(id + ' · ' + k + ' traducida', typeof d[k] === 'string' && d[k].length > 3,
            String(d[k]).slice(0, 40));
    }
    for (const cats of Object.values(UNIVERSOS)) {
      for (const k of cats) {
        check(id + ' · categoría ' + k, typeof d[k] === 'string' && d[k].length > 2);
      }
    }
  }

  /* 5) identidad visual: reutiliza las variables de LibraryDS */
  const css = fs.readFileSync(REPO + '/frontend/style.css', 'utf8');
  const usaVariables = (css.match(/var\(--[a-z-]+\)/g) || []).length;
  check('los estilos de Escritor reutilizan las variables de color',
        usaVariables >= 20, String(usaVariables) + ' usos');
  check('no introduce una paleta propia independiente',
        !/esc--color-|#00bafc|#ff00aa/.test(css));
  check('hay regla de contraste/legibilidad en el editor',
        /\.esc-ed-texto\{[^}]*line-height/.test(css.replace(/\s+/g, '')) ||
        /\.esc-ed-texto \{[^}]*line-height/.test(css));

  /* 6) responsive: en móvil los controles siguen usables */
  w = await montar(390, CON_LIBRO);
  const ms = w.document;
  const panel = ms.getElementById('panel-escritor');
  check('el panel de Escritor existe también en móvil', !!panel);
  const catsM = [...ms.querySelectorAll('.esc-cat')];
  check('las categorías siguen siendo botones (no enlaces roTOS)',
        catsM.length > 0 && catsM.every(b => b.tagName === 'BUTTON'));
  check('el CSS cubre móvil para Escritor',
        /@media \(max-width: 640px\)\{[^}]*esc-ed-texto/.test(css.replace(/\s+/g, '')) ||
        /@media \(max-width: 640px\) \{[\s\S]{0,400}?esc-ed-texto/.test(css));

  console.log('  ═══ ' + (fallos ? fallos + ' FALLOS' : 'Escritor integrado correctamente') + ' ═══');
  process.exit(fallos ? 1 : 0);
})();
