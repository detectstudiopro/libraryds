#!/usr/bin/env node
/* ══════════════════════════════════════════════════════════════════════════
   Pruebas del panel de calidad «No AI SLOP» de ESCRITOR (v3.21.0)
   ──────────────────────────────────────────────────────────────────────────
   Comprueba el código REAL de `frontend/escritor.js` (el bloque marcado
   NOAISLOP-PANEL-INICIO/FIN), cargado tal cual, contra un DOM mínimo
   propio: SIN jsdom, SIN dependencias, SIN red. Lo que se verifica:

     · sin bloque `calidad` (o revisado=false) → NO se pinta nada;
     · con `cambios > 0` y sin hallazgos → nota honesta con el número
       (comportamiento de v3.18.0, sin regresión);
     · con señales y `cambios = 0` → panel con el encabezado
       «Pueden ser intencionados» y SIN nota de mejoras;
     · con defectos y señales → los dos bloques separados, en orden;
     · duplicados (mismo código+fragmento) → se pintan una vez;
     · segunda consulta → el panel se REEMPLAZA (no se acumula);
     · hallazgo sin `tipo` (payload antiguo) → se trata como defecto;
     · señal sin `motivo` → se muestra el fragmento;
     · el texto del motor nunca se interpreta como HTML (textContent);
     · las claves es/ca/en existen con paridad.

   Uso:  node pruebas_frontend/calidad_escritor_senales.js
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

/* ── DOM mínimo propio (suficiente para notaCalidad) ───────────────────── */
function nuevoEl(tag) {
  return { tag: tag, className: '', textContent: '', children: [], parent: null,
           appendChild: function (h) { h.parent = this; this.children.push(h); return h; },
           querySelector: function (clase) { return buscarel(this, clase); },
           remove: function () {
             if (this.parent) {
               const i = this.parent.children.indexOf(this);
               if (i >= 0) this.parent.children.splice(i, 1);
               this.parent = null;
             }
           } };
}
function clasesDe(nodo) { return (nodo.className || '').split(/\s+/); }
function buscarel(nodo, selector) {
  // El frontal real usa selectores CSS con punto: querySelector('.clase').
  const clase = selector.replace(/^\./, '');
  for (const h of nodo.children || []) {
    if (clasesDe(h).indexOf(clase) >= 0) return h;
    const r = buscarel(h, selector);
    if (r) return r;
  }
  return null;
}
function texto(nodo) {
  if (typeof nodo.texto === 'string') return nodo.texto;   // nodo de texto
  let s = nodo.textContent || '';
  for (const h of nodo.children || []) s += texto(h);
  return s;
}
function clases(nodo, acum) {
  acum = acum || [];
  if (nodo.className) acum.push(nodo.className);
  for (const h of nodo.children || []) clases(h, acum);
  return acum;
}
function cuenta(n, predicado) {
  let k = 0;
  for (const h of n.children || []) { if (predicado(h)) k++; k += cuenta(h, predicado); }
  return k;
}
const DOC = { createElement: nuevoEl, createTextNode: function (t) { return { texto: String(t) }; } };

/* ── Código REAL del panel, cargado tal cual ───────────────────────────── */
const ruta = REPO + '/frontend/escritor.js';
const src = fs.readFileSync(ruta, 'utf8');
const marcaIni = src.indexOf('NOAISLOP-PANEL-INICIO');
const marcaFin = src.indexOf('NOAISLOP-PANEL-FIN');
if (!check('marcadores NOAISLOP-PANEL presentes en escritor.js',
           marcaIni >= 0 && marcaFin > marcaIni)) process.exit(1);
// El bloque de código va DESDE el final de la línea del marcador de inicio
// HASTA el inicio de la línea del marcador de fin (los marcadores van en su
// propia línea de comentario: así el corte es código puro).
const desde = src.indexOf('\n', marcaIni) + 1;
const hasta = src.lastIndexOf('\n', marcaFin) + 1;
const bloque = src.slice(desde, hasta);
if (!check('el bloque extraído contiene las funciones del panel',
           /function notaCalidad/.test(bloque)
           && /function separarHallazgos/.test(bloque))) process.exit(1);
let panel;
try {
  // T(): el frontal real traduce; aquí devuelve la clave Y LOS PARÁMETROS
  // para poder afirmar sobre el número de mejoras.
  const T = function (clave, campos) {
    let s = 'T(' + clave + ')';
    if (campos) for (const k of Object.keys(campos)) s += '{' + k + '=' + campos[k] + '}';
    return s;
  };
  panel = (new Function('document', 'T', 'window',
                        bloque + '\nreturn {notaCalidad:notaCalidad,' +
                        'separarHallazgos:separarHallazgos,' +
                        '_calidadBloque:_calidadBloque};'))(DOC, T, {});
  check('el bloque del panel se carga y expone sus funciones',
        typeof panel.notaCalidad === 'function'
        && typeof panel.separarHallazgos === 'function');
} catch (e) {
  check('el bloque del panel se carga sin errores de sintaxis', false, e.message);
  process.exit(1);
}

function cajaNueva() { return nuevoEl('div'); }
function pintar(calidad) {
  const caja = cajaNueva();
  panel.notaCalidad(caja, calidad);
  return caja;
}

/* ── 1. Sin calidad o sin revisar: nada ─────────────────────────────────── */
console.log('\n  ── 1. Sin calidad o sin revisar ──');
check('calidad ausente: no se pinta nada', texto(pintar(null)).trim() === '');
check('calidad no revisada: no se pinta nada',
      texto(pintar({ revisado: false, cambios: 0, hallazgos: [] })).trim() === '');

/* ── 2. Nota de mejoras (regresión v3.18.0) ─────────────────────────────── */
console.log('\n  ── 2. Nota honesta de mejoras (sin hallazgos) ──');
const cajaNota = pintar({ revisado: true, cambios: 3, hallazgos: [] });
const t2 = texto(cajaNota);
check('con cambios>0 aparece la nota con el número',
      t2.indexOf('T(esc_calidad_titulo)') >= 0 && t2.indexOf('{n=3}') >= 0, t2.trim());
check('sin hallazgos no hay bloques de lista',
      buscarel(cajaNota, 'esc-cal-bloque') === null);

/* ── 3. Solo señales (cambios = 0): el objetivo de B1 ───────────────────── */
console.log('\n  ── 3. Señales sin cortes (cambios = 0) ──');
const cajaSen = pintar({
  revisado: true, cambios: 0,
  hallazgos: [{ codigo: 'ritmo_monotono', donde: 'respuesta',
                antes: 'El gato duerme.',
                motivo: 'la cadencia no varía', tipo: 'valoracion' }]
});
const t3 = texto(cajaSen);
check('con señales y cambios=0 SÍ se pinta el panel', t3.trim() !== '');
check('aparece el encabezado «Pueden ser intencionados»',
      t3.indexOf('T(esc_calidad_valora_titulo)') >= 0);
check('NO aparece la nota de mejoras (cambios = 0)',
      t3.indexOf('T(esc_calidad_titulo)') < 0);
check('la señal muestra su motivo', t3.indexOf('la cadencia no varía') >= 0);
check('la señal muestra su fragmento', t3.indexOf('El gato duerme') >= 0);

/* ── 4. Defectos y señales a la vez: dos bloques separados ───────────────── */
console.log('\n  ── 4. Defectos + señales simultáneos ──');
const cajaMix = pintar({
  revisado: true, cambios: 2,
  hallazgos: [
    { codigo: 'relleno', donde: 'respuesta', antes: 'en definitiva, llovía',
      despues: 'llovía', tipo: 'defecto' },
    { codigo: 'cliche_emocional', donde: 'respuesta',
      antes: 'fue un torbellino de emociones', despues: 'fue intenso',
      tipo: 'defecto' },
    { codigo: 'dialogo_uniforme', donde: 'respuesta',
      antes: 'dijo él con calma', motivo: 'las voces se uniformizan',
      tipo: 'valoracion' }
  ]
});
const t4 = texto(cajaMix);
const bloques = cuenta(cajaMix, h => h.tag === 'div'
                       && clasesDe(h).indexOf('esc-cal-bloque') >= 0);
check('se pintan dos bloques separados', bloques === 2, 'bloques=' + bloques);
check('están la nota de mejoras y los dos encabezados',
      t4.indexOf('T(esc_calidad_titulo)') >= 0
      && t4.indexOf('T(esc_calidad_defectos_titulo)') >= 0
      && t4.indexOf('T(esc_calidad_valora_titulo)') >= 0);
check('los defectos muestran original y resultado',
      t4.indexOf('en definitiva, llovía') >= 0 && t4.indexOf('→ llovía') >= 0);
const listaClases = clases(cajaMix).join('|');
const ordenOk = listaClases.indexOf('esc-cal-defectos')
                < listaClases.indexOf('esc-cal-valoracion');
check('orden: primero defectos, después valoraciones', ordenOk);

/* ── 5. Duplicados: se pintan una sola vez ──────────────────────────────── */
console.log('\n  ── 5. Duplicados ──');
const cajaDup = pintar({
  revisado: true, cambios: 0,
  hallazgos: [
    { codigo: 'ritmo_monotono', antes: 'El gato duerme.', motivo: 'm1',
      tipo: 'valoracion' },
    { codigo: 'ritmo_monotono', antes: 'El gato duerme.', motivo: 'm1',
      tipo: 'valoracion' },
    { codigo: 'adverbios_cadena', antes: 'Rápidamente cerró.', motivo: 'm2',
      tipo: 'valoracion' }
  ]
});
const cuentaLis = cuenta(cajaDup, h => h.tag === 'li');
check('hallazgo duplicado: se pinta una vez', cuentaLis === 2, 'li=' + cuentaLis);

/* ── 6. Segunda consulta: reemplaza, no acumula ─────────────────────────── */
console.log('\n  ── 6. Reemplazo entre consultas ──');
const cajaRe = cajaNueva();
panel.notaCalidad(cajaRe, { revisado: true, cambios: 1, hallazgos: [] });
panel.notaCalidad(cajaRe, { revisado: true, cambios: 2, hallazgos: [] });
const notas = cuenta(cajaRe, h => clasesDe(h).indexOf('esc-ia-calidad') >= 0);
check('el panel se reemplaza (no se acumula)', notas === 1, 'notas=' + notas);
check('muestra el número de la última consulta',
      texto(cajaRe).indexOf('{n=2}') >= 0 && texto(cajaRe).indexOf('{n=1}') < 0);

/* ── 7. Payload antiguo sin «tipo» y falta de motivo ─────────────────────── */
console.log('\n  ── 7. Compatibilidad y mensajes ausentes ──');
const cajaViejo = pintar({
  revisado: true, cambios: 1,
  hallazgos: [{ codigo: 'relleno', antes: 'en definitiva, llovía',
                despues: 'llovía' }]   // sin tipo: payload de v3.18.0
});
check('hallazgo sin tipo: se trata como defecto',
      buscarel(cajaViejo, 'esc-cal-defectos') !== null
      && buscarel(cajaViejo, 'esc-cal-valoracion') === null);
const cajaSinMot = pintar({
  revisado: true, cambios: 0,
  hallazgos: [{ codigo: 'dialogo_uniforme', antes: 'dijo él', tipo: 'valoracion' }]
});
check('señal sin motivo: se muestra el fragmento (sin estado vacío)',
      texto(cajaSinMot).indexOf('dijo él') >= 0);
check('hallazgo sin fragmento ni motivo: se descarta',
      texto(pintar({ revisado: true, cambios: 0,
                     hallazgos: [{ codigo: 'x', tipo: 'valoracion' }] })).trim() === '');

/* ── 8. El texto del motor nunca es HTML ────────────────────────────────── */
console.log('\n  ── 8. Sin inyección de HTML ──');
const cajaHtml = pintar({
  revisado: true, cambios: 0,
  hallazgos: [{ codigo: 'dialogo_uniforme', antes: '<b>hola</b>',
                motivo: '<img src=x>', tipo: 'valoracion' }]
});
check('el contenido se pinta como texto, no como HTML',
      texto(cajaHtml).indexOf('<b>hola</b>') >= 0
      && texto(cajaHtml).indexOf('<img src=x>') >= 0);
check('no se crea ningún elemento <b>/<img> real',
      cuenta(cajaHtml, h => h.tag === 'b' || h.tag === 'img') === 0);

/* ── 9. Paridad de claves es/ca/en ──────────────────────────────────────── */
console.log('\n  ── 9. Paridad i18n ──');
const claves = ['esc_calidad_defectos_titulo', 'esc_calidad_valora_titulo'];
for (const idm of ['es', 'ca', 'en']) {
  const dic = JSON.parse(fs.readFileSync(REPO + '/frontend/idiomas/' + idm + '.json', 'utf8'));
  check(idm + ': las dos claves existen y no están vacías',
        claves.every(k => typeof dic[k] === 'string' && dic[k].trim() !== ''));
}

/* ── resumen ────────────────────────────────────────────────────────────── */
console.log('\n' + '═'.repeat(74));
console.log('  Panel No AI Slop (señales): %d correctas, %d fallos', OK, FALLOS);
if (FALLOS) {
  for (let i = 0; i < FALLOS; i++) console.log('    ✗ ver líneas marcadas arriba');
}
console.log('═'.repeat(74));
process.exit(FALLOS ? 1 : 0);