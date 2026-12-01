#!/usr/bin/env node
/* ══════════════════════════════════════════════════════════════════════════
   Pruebas del panel «Correo automático de novedades» (v3.22.0)
   ──────────────────────────────────────────────────────────────────────────
   Carga el bloque REAL de `frontend/auth.js` (marcas CAUTO-INICIO/FIN) contra
   un DOM mínimo propio, como `calidad_escritor_senales.js`: SIN jsdom, SIN
   dependencias, SIN red. Comprueba:
     · el estado se pide al servidor y rellena los campos (activo, hora,
       minuto, modo, cada, idioma, base);
     · el detalle muestra próximo/último/destinatarios/estado;
     · el historial se pinta ESCAPADO (nunca como HTML);
     · «Guardar» manda exactamente la configuración de los campos;
     · error de validación → se muestran los errores, no se inventa el éxito;
     · «Enviar prueba» y «Enviar ahora» llaman a SU ruta y muestran el
       resultado honesto (éxito o motivo de fallo);
     · las claves srv_auto_* existen con paridad en es/ca/en.
   Uso:  node pruebas_frontend/correo_automatico.js
   ══════════════════════════════════════════════════════════════════════════ */
'use strict';
const fs = require('fs');
const REPO = process.env.LDS_REPO || '.';

let OK = 0, FALLOS = 0;
function check(nombre, cond, detalle) {
  if (cond) { OK++; console.log('  ✔ ' + nombre + (detalle ? ' — ' + detalle : '')); }
  else { FALLOS++; console.log('  ✗ ' + nombre + (detalle ? ' — ' + detalle : '')); }
  return cond;
}

/* ── Diccionario real (para T y para la paridad) ────────────────────────── */
const DIC = {};
for (const idm of ['es', 'ca', 'en']) {
  DIC[idm] = JSON.parse(fs.readFileSync(
    REPO + '/frontend/idiomas/' + idm + '.json', 'utf8'));
}
const T = (clave, campos) => {
  let s = DIC.es[clave] !== undefined ? DIC.es[clave] : '[' + clave + ']';
  if (campos) for (const k of Object.keys(campos)) {
    s = s.split('{' + k + '}').join(campos[k]);
  }
  return s;
};

/* ── DOM mínimo ─────────────────────────────────────────────────────────── */
const elementos = {};
function nuevoEl(id) {
  return { id: id, value: '', checked: false, textContent: '',
           innerHTML: '', style: {}, disabled: false, hijos: [],
           _escuchadores: {},
           addEventListener: function (tipo, fn) {
             (this._escuchadores[tipo] = this._escuchadores[tipo] || [])
               .push(fn);
           },
           click: function () {
             (this._escuchadores.click || []).forEach(fn => fn.call(this));
           } };
}
const $ = (id) => (elementos[id] = elementos[id] || nuevoEl(id));
/* El MISMO escape que auth.js (con escapes \u para que el fichero no dependa
   de cómo se codifiquen las entidades al escribirlo). */
/* El MISMO escape que auth.js (con chr(38) para que el fichero no
   dependa de cómo se codifiquen las entidades al escribirlo). */
const _A = String.fromCharCode(38);
const esc = (s) => String(s === null || s === undefined ? "" : s)
  .replace(/&/g, _A + "amp;").replace(/</g, _A + "lt;")
  .replace(/>/g, _A + "gt;").replace(/"/g, _A + "quot;");
/* ── Código REAL del panel ──────────────────────────────────────────────── */
const src = fs.readFileSync(REPO + '/frontend/auth.js', 'utf8');
const ini = src.indexOf('CAUTO-INICIO');
const fin = src.indexOf('CAUTO-FIN');
if (!check('marcas CAUTO presentes en auth.js', ini >= 0 && fin > ini)) {
  process.exit(1);
}
const bloque = src.slice(src.indexOf('\n', ini) + 1,
                         src.lastIndexOf('\n', fin) + 1);
if (!check('el bloque contiene las funciones del panel',
           /function pintarCorreoAuto/.test(bloque)
           && /function cautoGuardar/.test(bloque))) process.exit(1);

/* ── Servidor simulado ──────────────────────────────────────────────────── */
const peticiones = [];
let respuestaEstado = {};
let respuestaGuardar = {};
let respuestaPrueba = {};
let respuestaEjecutar = {};
const api = (ruta, opciones) => {
  const cuerpo = opciones && opciones.body ? JSON.parse(opciones.body) : null;
  peticiones.push({ ruta, cuerpo, metodo: (opciones && opciones.method) || 'GET' });
  const fin2 = (o) => Promise.resolve({ status: o.status || 200,
                                        datos: o.datos });
  if (ruta.indexOf('/api/admin/correo/automatico/probar') >= 0)
    return fin2(respuestaPrueba);
  if (ruta.indexOf('/api/admin/correo/automatico/ejecutar') >= 0)
    return fin2(respuestaEjecutar);
  if (ruta.indexOf('/api/admin/correo/automatico') >= 0 && cuerpo)
    return fin2(respuestaGuardar);
  return fin2(respuestaEstado);
};

let panel;
try {
  panel = new Function('$', 'api', 'T', 'esc',
                       bloque + '\nreturn {pintarCorreoAuto: pintarCorreoAuto,' +
                       'cautoGuardar: cautoGuardar, cautoMensaje: cautoMensaje};'
                       )($, api, T, esc);
  check('el bloque del panel se carga y expone sus funciones',
        typeof panel.pintarCorreoAuto === 'function');
} catch (e) {
  check('el bloque del panel se carga sin errores de sintaxis', false, e.message);
  process.exit(1);
}

const dormir = () => new Promise(r => setTimeout(r, 0));

(async () => {
  console.log('\n  ── 1. Estado ──');
  respuestaEstado = { datos: { ok: true, config: { activo: true, hora: 8,
      minuto: 30, modo: 'versiones', cada: 2, idioma: 'ca',
      base: 'https://libraryds.duckdns.org' },
    version_actual: '3.21.2', version_enviada: '3.20.0',
    ultimo: '20/11/2026 09:00', proximo: '24/11/2026 08:30',
    toca: true, motivo: 'toca', destinatarios: 7,
    historial: [{ ts: '20/11 09:00', version: '3.20.0', motivo: 'auto',
                  enviados: 7, fallidos: 0 }] } };
  panel.pintarCorreoAuto();
  await dormir();
  check('pide el estado al servidor',
        peticiones.some(p => p.ruta.indexOf('/api/admin/correo/automatico') >= 0));
  check('rellena el interruptor y la hora',
        $('lds-cauto-activo').checked === true
        && $('lds-cauto-hora').value === 8
        && $('lds-cauto-minuto').value === 30);
  check('rellena modo, cada, idioma y base',
        $('lds-cauto-modo').value === 'versiones'
        && $('lds-cauto-cada').value === 2
        && $('lds-cauto-idioma').value === 'ca'
        && $('lds-cauto-base').value === 'https://libraryds.duckdns.org');
  const det = $('lds-cauto-detalle').textContent;
  check('el detalle muestra próximo, último y destinatarios',
        det.indexOf('24/11/2026 08:30') >= 0
        && det.indexOf('20/11/2026 09:00') >= 0
        && det.indexOf('7') >= 0, det);
  check('el estado dice «activo»',
        $('lds-cauto-estado').textContent.indexOf('ACTIVO') >= 0,
        $('lds-cauto-estado').textContent);
  const hist = $('lds-cauto-hist').innerHTML;
  check('el historial se pinta con la versión y los enviados',
        hist.indexOf('v3.20.0') >= 0 && hist.indexOf('7') >= 0);

  console.log('\n  ── 2. Historial escapado ──');
  respuestaEstado.datos.historial = [{ ts: '<b>20/11</b>', version: '3.20.0',
    motivo: 'auto<img src=x>', enviados: 7, fallidos: 1 }];
  panel.pintarCorreoAuto();
  await dormir();
  const hist2 = $('lds-cauto-hist').innerHTML;
  const ESCAPADO_B = _A + 'lt;b' + _A + 'gt;';
  const ESCAPADO_IMG = _A + 'lt;img src=x' + _A + 'gt;';
  check('la fecha del servidor se pinta escapada, no como etiqueta',
        hist2.indexOf(ESCAPADO_B + '20/11') >= 0
        && hist2.indexOf('<b>20/11') < 0);
check('no se cuela HTML del servidor',
        hist2.indexOf(ESCAPADO_IMG) >= 0 && hist2.indexOf('<img') < 0);
  check('los fallidos se muestran cuando los hay',
        hist2.indexOf('fallidos') >= 0);

  console.log('\n  ── 3. Guardar ──');
  $('lds-cauto-hora').value = 6;
  $('lds-cauto-minuto').value = 15;
  $('lds-cauto-modo').value = 'dias';
  $('lds-cauto-cada').value = 3;
  $('lds-cauto-idioma').value = 'en';
  $('lds-cauto-base').value = 'https://otro.example';
  $('lds-cauto-activo').checked = true;
  respuestaGuardar = { datos: { ok: true, config: { activo: true, hora: 6,
    minuto: 15, modo: 'dias', cada: 3, idioma: 'en',
    base: 'https://otro.example' } } };
  peticiones.length = 0;
  $('lds-cauto-guardar').click();
  await dormir();
  const p = peticiones.find(x => x.ruta.indexOf('/api/admin/correo/automatico') >= 0
                           && x.metodo === 'POST');
  check('«Guardar» hace POST a la ruta del programa',
        !!p && p.cuerpo.hora === 6 && p.cuerpo.minuto === 15
        && p.cuerpo.modo === 'dias' && p.cuerpo.cada === 3
        && p.cuerpo.idioma === 'en' && p.cuerpo.base === 'https://otro.example'
        && p.cuerpo.activo === true, JSON.stringify(p && p.cuerpo));
  check('tras guardar confirma en su propia línea',
        $('lds-cauto-mensaje').textContent.indexOf('guardado') >= 0,
        $('lds-cauto-mensaje').textContent);

  console.log('\n  ── 4. Respuesta honesta ──');
  respuestaGuardar = { status: 400,
    datos: { ok: false, errores: ['valor fuera de rango (0-23)'] } };
  $('lds-cauto-guardar').click();
  await dormir();
  check('guardar con error: muestra los errores, no inventa éxito',
        $('lds-cauto-mensaje').textContent.indexOf('fuera de rango') >= 0,
        $('lds-cauto-mensaje').textContent);
  respuestaGuardar = { datos: { ok: true } };

  respuestaPrueba = { datos: { ok: true, para: 'yo@example.test' } };
  $('lds-cauto-probar').click();
  await dormir();
  check('«Enviar prueba» llama a SU ruta y confirma con el destino',
        $('lds-cauto-mensaje').textContent.indexOf('yo@example.test') >= 0);
  respuestaPrueba = { status: 400, datos: { ok: false,
    error: 'No se pudo enviar: SMTP no configurado' } };
  $('lds-cauto-probar').click();
  await dormir();
  check('prueba fallida: muestra el motivo real',
        $('lds-cauto-mensaje').textContent.indexOf('SMTP no configurado') >= 0,
        $('lds-cauto-mensaje').textContent);

  respuestaEjecutar = { datos: { ok: true, enviados: 5, version: '3.21.2' } };
  $('lds-cauto-ejecutar').click();
  await dormir();
  check('«Enviar ahora» confirma con el número de correos',
        $('lds-cauto-mensaje').textContent.indexOf('5') >= 0,
        $('lds-cauto-mensaje').textContent);
  respuestaEjecutar = { status: 400, datos: { ok: false,
    motivo: 'suelo anti-spam: menos de un día desde el último envío' } };
  $('lds-cauto-ejecutar').click();
  await dormir();
  check('ejecutar bloqueado: muestra el motivo (anti-spam)',
        $('lds-cauto-mensaje').textContent.indexOf('anti-spam') >= 0,
        $('lds-cauto-mensaje').textContent);

  console.log('\n  ── 5. Paridad i18n ──');
  const claves = Object.keys(DIC.es).filter(k => k.indexOf('srv_auto_') === 0);
  for (const idm of ['ca', 'en']) {
    const faltan = claves.filter(k => DIC[idm][k] === undefined);
    check(idm + ': las ' + claves.length + ' claves existen y no están vacías',
          faltan.length === 0
          && claves.every(k => String(DIC[idm][k]).trim() !== ''),
          faltan.join(', '));
  }

  console.log('\n' + '═'.repeat(74));
  console.log('  Panel correo automático: %d correctas, %d fallos', OK, FALLOS);
  console.log('═'.repeat(74));
  process.exit(FALLOS ? 1 : 0);
})();