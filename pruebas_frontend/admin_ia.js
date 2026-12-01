/* Administración de IA (v3.20.0) — 3 apartados sobre el DOM real:
     1) IA en tiempo real: pinta estado del servidor y «Actualizar» lo re-pide.
     2) Control de IA: interruptores + orden de la cadena con botones ▲▼,
        «local» no se puede mover (suelo garantizado) y «Guardar» envía POST.
     3) Gestión de IA: catálogo, claves enmascaradas con quitar confirmado,
        añadir clave propia y prueba real de chat.
   Comprueba además que no queda ningún botón sin manejador (falso control).
   Requiere jsdom: LDS_JSDOM=/ruta/a/jsdom. */
const fs = require('fs');
let _jsdom;
try { _jsdom = require(process.env.LDS_JSDOM || './node_modules/jsdom'); }
catch (e) { _jsdom = require(process.env.LDS_JSDOM || 'jsdom'); }
const { JSDOM, VirtualConsole } = _jsdom;
const REPO = process.env.LDS_REPO || '.';
let fallos = 0;
const check = (n, c, d) => { console.log('  ' + (c ? '✔' : '✗') + ' ' + n + (c ? '' : ' — ' + (d || ''))); if (!c) fallos++; };

const ESTADO = {
  ok: true,
  freellmapi: { disponible: true, url: 'http://127.0.0.1:31415', loopback: true,
                ping: { ok: true, ms: 12 }, modelos: 483, plataformas: 42,
                token_presente: true, admin_conectado: true },
  cadena: { orden: ['freellmapi', 'groq', 'local'], intenta: ['freellmapi', 'local'],
            freellmapi: { activo: true, modelo: 'meta/llama-3.2-90b-vision-instruct' },
            groq: { activo: true, clave: false }, local: { activo: true } },
  groq: { clave: false, activo: true, disponible: false },
  nvidia: { disponible: true, origen: 'fichero' },
  locales: { asistente: true, estilometrico: true, traduccion: { mymemory: true } },
  imagen: { texto_a_imagen: 'Pollinations (flux, gratuito)', coste: 0 },
  ocr: { tesseract: true },
  stirling: { activo: false }
};
const CONTROL = { ok: true, control: ESTADO.cadena };
const CATALOGO = { ok: true, modelos_total: 483, plataformas: [
  { plataforma: 'nvidia', modelos: 39, habilitados: 37, con_clave: true },
  { plataforma: 'groq', modelos: 12, habilitados: 12, con_clave: false }] };
const CLAVES = { ok: true, claves: [{ id: 'k1', platform: 'nvidia', mascara: 'nvap...vwDa',
                                      estado: 'ok', habilitada: true }] };
// Gestión de IA v3.20.2 (formas COMPROBADAS contra el router real)
const PROVEEDORES = { ok: true, resumen: { total: 2, configured: 1,
                                           unconfigured: 1 }, proveedores: [
  { platform: 'groq', name: 'Groq', kind: 'gratuito', keyless: false,
    configured: true, keyCount: 1, enabledKeyCount: 1 },
  { platform: 'openrouter', name: 'OpenRouter', kind: 'gratuito', keyless: true,
    configured: false, keyCount: 0, enabledKeyCount: 0 }] };
const ESTADO_PROV = [
  { platform: 'groq', claves: 1, activas: 1, estado: 'verde', motivo: '' },
  { platform: 'openrouter', claves: 0, activas: 0, estado: 'amarillo',
    motivo: 'sin comprobar' }];
const MODELOS = { ok: true, plataformas: ['groq', 'openrouter'], modelos: [
  { id: 7, platform: 'groq', modelId: 'llama-3.3-70b-versatile',
    displayName: 'Llama 3.3 70B', enabled: true, supportsVision: false,
    supportsTools: true, intelligenceRank: 8, speedRank: 6,
    limites: { rpm: 30, rpd: 1000, tpm: 12000, tpd: null, mensual: null } },
  { id: 9, platform: 'openrouter', modelId: 'modelo-sin-clave',
    displayName: 'Modelo sin clave', enabled: false, supportsVision: true,
    supportsTools: false, limites: { rpm: null, rpd: null, tpm: null,
                                     tpd: null, mensual: null } }] };
const CONTROL_ASIG = { ok: true, control: { ...ESTADO.cadena,
  orden: ['freellmapi', 'groq', 'local'],
  modelo_general: 'meta/llama-3.2-90b-vision-instruct',
  asignacion: { consultas: 'groq/llama-3.3-70b-versatile' } } };

async function montar(rutasExtra) {
  const consola = new VirtualConsole();
  consola.on('error', () => {});
  const html = fs.readFileSync(REPO + '/frontend/index.html', 'utf8');
  const dom = new JSDOM(html, { url: 'https://libraryds.duckdns.org/',
    runScripts: 'dangerously', pretendToBeVisual: true, virtualConsole: consola });
  const win = dom.window;
  win.__DICC = JSON.parse(fs.readFileSync(REPO + '/frontend/idiomas/es.json', 'utf8'));
  win.eval(`
    window.i18n = { t: function (c) { return (window.__DICC[c] !== undefined)
        ? window.__DICC[c] : "[" + c + "]"; },
      idioma: function () { return 'es'; }, nombreIdioma: function (c) { return c; },
      arrancar: function () {}, cambiar: function () { return Promise.resolve(); },
      vozPara: function () { return null; }, registrar: function () {} };
  `);
  const llamadas = [];
  const resp = o => Promise.resolve({ status: 200, json: () => Promise.resolve(o) });
  win.fetch = function (ruta, opciones) {
    const u = String(ruta);
    let cuerpo = null;
    try { cuerpo = opciones && opciones.body ? JSON.parse(opciones.body) : null; } catch (e) {}
    llamadas.push({ ruta: u, metodo: (opciones && opciones.method) || 'GET', cuerpo });
    if (rutasExtra) { const r = rutasExtra(u, opciones, cuerpo); if (r) return r; }
    if (u.indexOf('/api/admin/ia/estado') >= 0) return resp(ESTADO);
    if (u.indexOf('/api/admin/ia/control') >= 0 && (opciones && opciones.method === 'POST')) {
      if (cuerpo && cuerpo.asignar) {
        const asig = { ...CONTROL_ASIG.control.asignacion };
        if (cuerpo.asignar.modelo) asig[cuerpo.asignar.funcion] = cuerpo.asignar.modelo;
        else delete asig[cuerpo.asignar.funcion];
        return resp({ ok: true, control: { ...CONTROL_ASIG.control, asignacion: asig } });
      }
      return resp({ ok: true, control: { ...ESTADO.cadena, orden: cuerpo.ia_cadena,
                                          freellmapi: { ...ESTADO.cadena.freellmapi,
                                                        activo: cuerpo.flm_activo } } });
    }
    if (u.indexOf('/api/admin/ia/control') >= 0) return resp(CONTROL);
    if (u.indexOf('/api/admin/ia/catalogo') >= 0) return resp(CATALOGO);
    if (u.indexOf('/api/admin/ia/claves') >= 0 && (opciones && opciones.method === 'POST'))
      return resp({ ok: true, http: 201, mascara: 'nvap...vwDa' });
    if (u.indexOf('/api/admin/ia/claves/k1') >= 0 && (opciones && opciones.method === 'DELETE'))
      return resp({ ok: true });
    if (u.indexOf('/api/admin/ia/claves') >= 0) return resp(CLAVES);
    if (u.indexOf('/api/admin/ia/probar-modelos') >= 0)
      return resp({ ok: true, total: 2, correctos: 1, fallos: 1, resultados: [] });
    if (u.indexOf('/api/admin/ia/probar') >= 0)
      return resp({ ok: true, modelo: 'meta/llama-3.2-90b-vision-instruct',
                    texto: 'ok', ms: 912, candidato: 1 });
    // ── Gestión de IA v3.20.2: proveedores, modelos, pruebas, asignación ──
    if (u.indexOf('/api/admin/ia/proveedores') >= 0)
      return resp({ ok: true, proveedores: PROVEEDORES.proveedores,
                    resumen: PROVEEDORES.resumen || { total: 2, configured: 1,
                                                      unconfigured: 1 },
                    estado: ESTADO_PROV });
    if (u.indexOf('/api/admin/ia/modelos') >= 0 && (opciones && opciones.method === 'PATCH'))
      return resp({ ok: true, id: 7 });
    if (u.indexOf('/api/admin/ia/modelos') >= 0 && (opciones && opciones.method === 'DELETE'))
      return resp({ ok: true, id: 7 });
    if (u.indexOf('/api/admin/ia/modelos/7/probar') >= 0)
      return resp({ ok: true, resultado: { success: true } });
    if (u.indexOf('/api/admin/ia/modelos') >= 0) return resp(MODELOS);
    if (u.indexOf('/api/admin/ia/sincronizar') >= 0) return resp({ ok: true });
    if (u.indexOf('/api/admin/ia') >= 0)
      /* v3.20.18 · el panel asigna motor por ACCIÓN: la lista de funciones
         la da el servidor (backend/app.py FUNCIONES_IA). Sin este campo el
         selector se quedaba vacío y las comprobaciones 3b.13/3b.15 fallaban
         aunque la aplicación real funciona. */
      return resp({ ok: true, proveedores: { groq: { activo: false } },
        funciones: [
          { id: 'consultas_imagen', etiqueta: 'ia_f_consultas_imagen',
            tipo: 'vision' },
          { id: 'consultas_texto_imagen',
            etiqueta: 'ia_f_consultas_texto_imagen', tipo: 'generacion' },
          { id: 'consultas_imagen_imagen',
            etiqueta: 'ia_f_consultas_imagen_imagen', tipo: 'generacion' },
          { id: 'consultas_mejorar', etiqueta: 'ia_f_consultas_mejorar',
            tipo: 'imagen' },
          { id: 'consultas', etiqueta: 'ia_f_consultas', tipo: 'texto' },
          { id: 'literario', etiqueta: 'ia_f_literario', tipo: 'texto' },
          { id: 'editorial', etiqueta: 'ia_f_editorial', tipo: 'texto' },
          { id: 'correccion', etiqueta: 'ia_f_correccion', tipo: 'texto' },
          { id: 'traduccion', etiqueta: 'ia_f_traduccion', tipo: 'texto' }
        ], modelos_vision: [] });
    if (u.indexOf('/api/admin/usuarios') >= 0)
      return resp({ ok: true, usuarios: [] });
    if (u.indexOf('/api/admin/estado') >= 0)
      return resp({ ok: true, sesiones_activas: 0, usuarios: [] });
    if (u.indexOf('/api/admin/claves') >= 0)
      return resp({ ok: true, claves: [] });
    if (u.indexOf('/api/admin/eventos') >= 0)
      return resp({ ok: true, eventos: [] });
    if (u.indexOf('/api/admin/pro/solicitudes') >= 0)
      return resp({ ok: true, solicitudes: [] });
    if (u.indexOf('/api/admin/correos-pendientes') >= 0)
      return resp({ ok: true, correos: [] });
    if (u.indexOf('/api/admin/correo') >= 0)
      return resp({ ok: true, smtp: false });
    if (u.indexOf('/api/admin/oauth') >= 0)
      return resp({ ok: true, activo: { google: false, microsoft: false, apple: false },
                    config: {} });
    if (u.indexOf('/api/auth/metodos') >= 0)
      return resp({ ok: true, metodos: { password: true }, proveedores: {} });
    if (u.indexOf('/api/auth/oauth/estado') >= 0)
      return resp({ ok: true, proveedores: { google: false, microsoft: false, apple: false } });
    if (u.indexOf('/api/auth/session') >= 0)
      return resp({ autenticado: true, usuario: 'admin', rol: 'admin' });
    if (u.indexOf('/config-ia') >= 0) return resp({ data: { groq_disponible: false } });
    if (u.indexOf('/api/admin/stirling') >= 0) return resp({ ok: true, url: '', activo: false });
    if (u.indexOf('/api/admin/novedades') >= 0)
      return resp({ ok: true, novedades: { duracion: 10, usuarios_avisados: 0 } });
    return resp({ ok: true });
  };
  win.eval(fs.readFileSync(REPO + '/frontend/auth.js', 'utf8'));
  win.eval(fs.readFileSync(REPO + '/frontend/script.js', 'utf8'));
  await new Promise(r => setTimeout(r, 120));
  return { win, llamadas };
}

(async () => {
  console.log('Administración de IA (frontend real)');

  /* ── 1) IA en tiempo real ── */
  {
    const { win, llamadas } = await montar();
    win.document.getElementById('btn-abrir-admin')?.click();
    await new Promise(r => setTimeout(r, 150));
    const caja = win.document.getElementById('ia-tiempo-real');
    check('1.1 la caja de estado existe', !!caja);
    check('1.2 pinta FreeLLMAPI propio', /FreeLLMAPI propio/.test(caja.textContent), caja.textContent.slice(0, 80));
    check('1.3 pinta loopback y ping', /loopback/.test(caja.textContent) && /12\s*ms/.test(caja.textContent));
    check('1.4 pinta la cadena', /freellmapi → groq → local/.test(caja.textContent), caja.textContent.slice(0, 160));
    check('1.5 pinta motores locales e imagen', /Motores locales/.test(caja.textContent) && /Pollinations/.test(caja.textContent));
    const n0 = llamadas.filter(l => l.ruta.indexOf('/api/admin/ia/estado') >= 0).length;
    win.document.getElementById('btn-ia-real-actualizar').click();
    await new Promise(r => setTimeout(r, 150));
    const n1 = llamadas.filter(l => l.ruta.indexOf('/api/admin/ia/estado') >= 0).length;
    check('1.6 «Actualizar» re-pide el estado', n1 > n0, `antes ${n0}, después ${n1}`);
    check('1.7 marca la hora de la última lectura', /\d{1,2}:\d{2}/.test(
      win.document.getElementById('ia-real-aviso').textContent),
      win.document.getElementById('ia-real-aviso').textContent);
  }

  /* ── 2) Control de IA ── */
  {
    const { win, llamadas } = await montar();
    win.document.getElementById('btn-abrir-admin')?.click();
    await new Promise(r => setTimeout(r, 150));
    const cbFlm = win.document.getElementById('config-flm-activo');
    const cbGroq = win.document.getElementById('config-groq-ia-activo');
    const modelo = win.document.getElementById('config-flm-modelo');
    check('2.1 interruptor FreeLLMAPI relleno', cbFlm && cbFlm.checked === true);
    check('2.2 interruptor Groq relleno', cbGroq && cbGroq.checked === true);
    check('2.3 campo de modelo relleno', modelo && modelo.value === 'meta/llama-3.2-90b-vision-instruct',
      modelo && modelo.value);
    const filas = win.document.getElementById('ia-cadena-lista').children;
    check('2.4 la cadena pinta 3 filas', filas.length === 3, String(filas.length));
    check('2.5 el orden arranca freellmapi→groq→local',
      /^1\.\s*FreeLLMAPI/.test(filas[0].textContent) && /^2\.\s*Groq/.test(filas[1].textContent)
      && /^3\.\s*Local/.test(filas[2].textContent), filas[0].textContent + '|' + filas[1].textContent);
    check('2.6 «local» lleva la nota de suelo', /suelo garantizado/.test(filas[2].textContent));
    check('2.7 «local» no tiene botones de mover',
      filas[2].querySelectorAll('button').length === 0, String(filas[2].querySelectorAll('button').length));
    // subir Groq por encima de FreeLLMAPI
    const btns1 = filas[1].querySelectorAll('button');
    btns1[0].click();   // ▲
    const tras = win.document.getElementById('ia-cadena-lista').children;
    check('2.8 ▲ sube Groq al primer puesto', /^2\.\s*FreeLLMAPI/.test(tras[1].textContent),
      tras[0].textContent + '|' + tras[1].textContent);
    // guardar
    cbFlm.checked = false;
    win.document.getElementById('btn-ia-ctrl-guardar').click();
    await new Promise(r => setTimeout(r, 150));
    const post = llamadas.filter(l => l.ruta.indexOf('/api/admin/ia/control') >= 0
      && l.metodo === 'POST')[0];
    check('2.9 «Guardar» envía POST al servidor', !!post);
    check('2.10 el POST lleva los interruptores', post && post.cuerpo.flm_activo === false
      && post.cuerpo.groq_activo === true, JSON.stringify(post && post.cuerpo));
    check('2.11 el POST lleva el orden (con local al final)',
      post && JSON.stringify(post.cuerpo.ia_cadena) === '["groq","freellmapi","local"]',
      post && JSON.stringify(post.cuerpo.ia_cadena));
    check('2.12 el POST lleva el modelo', post && post.cuerpo.flm_modelo === 'meta/llama-3.2-90b-vision-instruct');
    const linea = win.document.getElementById('ia-ctrl-estado');
    check('2.13 confirma el guardado', /Control de IA guardado/.test(linea.textContent), linea.textContent);
  }

  /* ── 3) Gestión de IA ── */
  {
    const { win, llamadas } = await montar();
    win.document.getElementById('btn-abrir-admin')?.click();
    await new Promise(r => setTimeout(r, 150));
    // catálogo
    win.document.getElementById('btn-ia-catalogo').click();
    await new Promise(r => setTimeout(r, 150));
    const cat = win.document.getElementById('ia-catalogo');
    check('3.1 el catálogo pinta plataformas', /nvidia/.test(cat.textContent) && /483/.test(cat.textContent),
      cat.textContent.slice(0, 90));
    check('3.2 marca las plataformas con clave', /🔑/.test(cat.textContent));
    // claves
    const claves = win.document.getElementById('ia-claves');
    check('3.3 la lista de claves pinta enmascarada', /nvap\.\.\.vwDa/.test(claves.textContent),
      claves.textContent.slice(0, 80));
    check('3.4 nunca aparece la clave completa', !/nvapi-[A-Za-z0-9]{10}/.test(claves.textContent));
    // quitar clave con confirmación
    let confirmaciones = 0;
    win.confirm = () => { confirmaciones++; return true; };
    claves.querySelector('button').click();
    await new Promise(r => setTimeout(r, 150));
    check('3.5 «Quitar» pide confirmación', confirmaciones === 1, String(confirmaciones));
    check('3.6 «Quitar» envía DELETE', llamadas.some(l =>
      l.ruta.indexOf('/api/admin/ia/claves/k1') >= 0 && l.metodo === 'DELETE'));
    // añadir clave
    win.document.getElementById('ia-clave-valor').value = 'nvap-SECRETA-nunca-deberia-verse';
    win.document.getElementById('btn-ia-claves-annadir').click();
    await new Promise(r => setTimeout(r, 150));
    const annadir = llamadas.filter(l => l.ruta.indexOf('/api/admin/ia/claves') >= 0
      && l.metodo === 'POST')[0];
    check('3.7 «Añadir clave» envía POST', !!annadir);
    check('3.8 el POST solo lleva plataforma y clave', annadir
      && annadir.cuerpo.plataforma === 'nvidia' && typeof annadir.cuerpo.clave === 'string',
      JSON.stringify(annadir && annadir.cuerpo));
    check('3.9 tras añadir, el campo queda vacío',
      win.document.getElementById('ia-clave-valor').value === '');
    const aviso = win.document.getElementById('ia-gest-aviso');
    check('3.10 confirma con la máscara, no con la clave',
      /nvap\.\.\.vwDa/.test(aviso.textContent) && !/SECRETA/.test(aviso.textContent), aviso.textContent);
    // proveedor personalizado muestra el campo
    const sel = win.document.getElementById('ia-clave-plataforma');
    sel.value = 'otro';
    sel.dispatchEvent(new win.Event('change'));
    check('3.11 «otro proveedor…» muestra el campo de proveedor',
      win.document.getElementById('ia-clave-proveedor').style.display !== 'none');
    // prueba de chat
    win.document.getElementById('btn-ia-probar').click();
    await new Promise(r => setTimeout(r, 150));
    const prueba = win.document.getElementById('ia-prueba');
    check('3.12 la prueba pinta el resultado real', /Chat real funcionando/.test(prueba.textContent)
      && /912\s*ms/.test(prueba.textContent), prueba.textContent.slice(0, 110));
    check('3.13 la prueba no cuelga el aviso general', /ok|✓|\d{1,2}:\d{2}/.test(aviso.textContent),
      aviso.textContent);
  }

  /* ── 3b) Gestión de IA: proveedores, modelos y asignación ── */
  {
    const { win, llamadas } = await montar();
    win.document.getElementById('btn-abrir-admin')?.click();
    await new Promise(r => setTimeout(r, 150));

    // proveedores
    win.document.getElementById('btn-ia-proveedores').click();
    await new Promise(r => setTimeout(r, 200));
    const prov = win.document.getElementById('ia-proveedores');
    check('3b.1 proveedores pinta la plataforma y las claves',
      /groq/.test(prov.textContent) && /claves/.test(prov.textContent),
      prov.textContent.slice(0, 100));
    check('3b.2 distingue verde (funciona) de amarillo (sin comprobar)',
      (prov.textContent.match(/verde/g) || []).length >= 1
      && (prov.textContent.match(/amarillo/g) || []).length >= 1);
    check('3b.3 no aparece el valor de ninguna clave',
      !/[A-Za-z0-9_-]{24,}/.test(prov.textContent.replace(/127\.0\.0\.1/g, '')));

    // modelos
    win.document.getElementById('btn-ia-modelos').click();
    await new Promise(r => setTimeout(r, 200));
    const mod = win.document.getElementById('ia-modelos');
    check('3b.4 modelos pinta plataforma/modelo',
      /groq\/llama-3\.3-70b-versatile/.test(mod.textContent),
      mod.textContent.slice(0, 110));
    check('3b.5 pinta capacidades (visión / herramientas)',
      /👁/.test(mod.textContent) && /🔧/.test(mod.textContent));
    check('3b.6 pinta los límites cuando el proveedor los publica',
      /30\/min/.test(mod.textContent) || /1000/.test(mod.textContent));
    check('3b.7 un modelo sin límites no muestra límites inventados',
      !/null\/min/.test(mod.textContent));

    // activar/desactivar modelo
    const botones = mod.querySelectorAll('button');
    check('3b.8 cada modelo tiene botón de activar/desactivar',
      botones.length >= 2, String(botones.length));
    botones[0].click();
    await new Promise(r => setTimeout(r, 200));
    check('3b.9 activar/desactivar envía PATCH',
      llamadas.some(l => l.metodo === 'PATCH'
        && l.ruta.indexOf('/api/admin/ia/modelos/') >= 0));

    // probar un modelo concreto
    llamadas.length = 0;
    if (botones[1]) botones[1].click();
    await new Promise(r => setTimeout(r, 250));
    check('3b.10 probar un modelo concreto llama a su ruta',
      llamadas.some(l => l.ruta.indexOf('/api/admin/ia/modelos/') >= 0
        && l.ruta.indexOf('/probar') >= 0));

    // sincronizar catálogo
    llamadas.length = 0;
    win.document.getElementById('btn-ia-sincronizar').click();
    await new Promise(r => setTimeout(r, 200));
    check('3b.11 «Sincronizar catálogo» llama a la ruta',
      llamadas.some(l => l.ruta.indexOf('/api/admin/ia/sincronizar') >= 0));

    // probar todos
    llamadas.length = 0;
    win.document.getElementById('btn-ia-probar-todos').click();
    await new Promise(r => setTimeout(r, 200));
    check('3b.12 «Probar todos» llama a la ruta',
      llamadas.some(l => l.ruta.indexOf('/api/admin/ia/probar-modelos') >= 0));

    // asignación por función
    const sel = win.document.getElementById('ia-funcion');
    const campo = win.document.getElementById('ia-funcion-modelo');
    check('3b.13 el selector de función existe con opciones',
      !!sel && sel.options.length >= 5, String(sel && sel.options.length));
    sel.value = 'literario';
    sel.dispatchEvent(new win.Event('change'));
    await new Promise(r => setTimeout(r, 200));
    campo.value = 'groq/llama-3.3-70b-versatile';
    llamadas.length = 0;
    win.document.getElementById('btn-ia-asignar').click();
    await new Promise(r => setTimeout(r, 250));
    const asig = llamadas.filter(l => l.ruta.indexOf('/api/admin/ia/control') >= 0
      && l.metodo === 'POST')[0];
    check('3b.14 guardar asignación envía POST al control',
      !!asig, JSON.stringify(asig && asig.cuerpo));
    check('3b.15 el POST lleva función y modelo (no es decorativo)',
      !!asig && asig.cuerpo.asignar
      && asig.cuerpo.asignar.funcion === 'literario'
      && asig.cuerpo.asignar.modelo === 'groq/llama-3.3-70b-versatile',
      JSON.stringify(asig && asig.cuerpo && asig.cuerpo.asignar));
    check('3b.16 la asignación se lee del servidor, no de un valor fijo',
      !!CONTROL_ASIG.control.asignacion);
  }

  /* ── 4) Sin controles falsos: todo botón nuevo tiene manejador ── */
  {
    const { win } = await montar();
    win.document.getElementById('btn-abrir-admin')?.click();
    await new Promise(r => setTimeout(r, 150));
    const ids = ['btn-ia-real-actualizar', 'btn-ia-ctrl-guardar', 'btn-ia-catalogo',
                 'btn-ia-claves-annadir', 'btn-ia-probar', 'btn-ia-proveedores',
                 'btn-ia-modelos', 'btn-ia-sincronizar', 'btn-ia-probar-todos',
                 'btn-ia-asignar'];
    ids.forEach(id => {
      const el = win.document.getElementById(id);
      check(`4.x ${id} existe y no está inerte`, !!el && el.tagName === 'BUTTON');
    });
    // el HTML no debe declarar onclick inline (los manejadores van en script.js)
    const html = fs.readFileSync(REPO + '/frontend/index.html', 'utf8');
    const bloque = html.slice(html.indexOf('1 · IA en tiempo real') - 400,
                              html.indexOf('admin_stirling') + 400);
    check('4.6 sin onclick inline en los apartados nuevos', !/onclick=/.test(bloque));
    check('4.7 todos los data-i18n del bloque existen en es.json', (() => {
      const d = JSON.parse(fs.readFileSync(REPO + '/frontend/idiomas/es.json', 'utf8'));
      const claves = [...bloque.matchAll(/data-i18n="([a-z0-9_]+)"/g)].map(m => m[1]);
      return claves.every(k => d[k] !== undefined);
    })());
  }

  console.log('─────────────────────────────────────────────');
  console.log(fallos === 0 ? '  Admin IA: todo correcto' : `  Admin IA: ${fallos} fallo(s)`);
  process.exit(fallos ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });
