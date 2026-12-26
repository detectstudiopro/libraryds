/* ══════════════════════════════════════════════════════════════════════
   SEMÀFOR VISUAL de LibraryDS (2026-12-23)
   Petició d'Albert: «a la gent li agrada veure les coses visualment.
   Verd = correcte, taronja = alerta, vermell = alguna cosa està
   malament», amb un entorn amigable i iconografia pròpia, càlida i
   reconeixible de LibraryDS — no icones genèriques d'estoc.

   Regles que aquest mòdul fa complir a tot arreu on s'usa:
   · MAI només color: cada estat porta icona pròpia + etiqueta de text
     (accessibilitat i daltonisme). La forma també codifica: full
     (correcte), fanalet (alerta) i segell de cera (malament) es
     distingeixen fins i tot en blanc i negre.
   · Una sola font de veritat: badge() pinta, i les funcions
     nivel*() decideixen el nivell a partir de les dades reals
     (confiança, severitat, recomptes). Cap pantalla inventa el seu
     propi criteri de colors.
   · Textos per i18n (claus sem_* en ca/es/en, amb paritat): el
     component es repinta sol quan canvia l'idioma de la interfície.

   Ús:  LDSemafor.badge('ok') · badge('alerta', '3 avisos')
        badge(LDSemafor.nivelConfianza(0.82), 'Confiança 82 %')
        LDSemafor.leyenda()  → HTML de la llegenda completa
   ══════════════════════════════════════════════════════════════════════ */
(function (raiz) {
  'use strict';

  function t(clave, campos) {
    if (raiz && raiz.i18n && raiz.i18n.t) return raiz.i18n.t(clave, campos);
    return clave;
  }
  function esc(s) {
    return String(s === null || s === undefined ? '' : s)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  /* Iconografia pròpia de LibraryDS, acabat editorial professional:
     graella de 24, línia fina i precisa (1,6), geometria neta i un
     toc de llum (ompliment suau del mateix color; la flama del
     fanalet plena). Res de traç infantil ni clipart: tres motius de
     taller de llibres — fulla, fanalet de lectura i segell — que es
     distingeixen per la forma fins i tot en blanc i negre.
       ok     → fulla amb la nervadura central
       alerta → fanalet simètric amb la flama encesa
       error  → segell de doble anell amb la creu                    */
  var ICONOS = {
    ok: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" ' +
      'stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" ' +
      'aria-hidden="true" focusable="false">' +
      '<path d="M5.5 18.5C5.5 11 10 6 18.5 5.5c0 8.5-5 13-13 13Z" ' +
      'fill="currentColor" fill-opacity="0.12"/>' +
      '<path d="M6.2 17.8 15.8 8.2" stroke-width="1.2"/></svg>',
    alerta: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" ' +
      'stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" ' +
      'aria-hidden="true" focusable="false">' +
      '<path d="M9.2 5.2a2.8 2.8 0 0 1 5.6 0"/>' +
      '<path d="M8.2 5.2h7.6l.7 2.3H7.5l.7-2.3Z"/>' +
      '<path d="M7.5 7.5h9l.8 9.5H6.7L7.5 7.5Z" ' +
      'fill="currentColor" fill-opacity="0.10"/>' +
      '<path d="M9.6 7.5l.4 9.5M14.4 7.5l-.4 9.5" stroke-width="1"/>' +
      '<path d="M6.2 19.8h11.6M6.7 17h10.6"/>' +
      '<path d="M12 9.6c.7.9 1.2 1.7 1.2 2.6a1.2 1.2 0 1 1-2.4 0c0-.6.3-1.2.7-1.8.2.3.4.5.7.6-.1-.5-.2-1-.2-1.4Z" ' +
      'fill="currentColor" stroke="none"/></svg>',
    error: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" ' +
      'stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" ' +
      'aria-hidden="true" focusable="false">' +
      '<circle cx="12" cy="12" r="8.2" fill="currentColor" fill-opacity="0.10"/>' +
      '<circle cx="12" cy="12" r="5.9" stroke-width="1"/>' +
      '<path d="m9.7 9.7 4.6 4.6M14.3 9.7l-4.6 4.6"/></svg>'
  };

  var NIVELES = {
    ok:     { clave: 'sem_ok',     claveDesc: 'sem_ok_desc' },
    alerta: { clave: 'sem_alerta', claveDesc: 'sem_alerta_desc' },
    error:  { clave: 'sem_error',  claveDesc: 'sem_error_desc' }
  };

  function nivelValido(nivel) {
    return Object.prototype.hasOwnProperty.call(NIVELES, nivel)
      ? nivel : 'alerta';   /* desconegut = revisar, mai «correcte» */
  }

  /* Badge: icona pròpia + etiqueta. `extra` és text ja traduït que
     concreta l'estat («Confiança 82 %», «3 errors»…); si no n'hi ha,
     l'etiqueta del nivell ja diu què passa. */
  function badge(nivel, extra, opciones) {
    var n = nivelValido(nivel);
    opciones = opciones || {};
    var etiqueta = t(NIVELES[n].clave);
    var texto = extra ? etiqueta + ' · ' + extra : etiqueta;
    var rol = opciones.rol ? ' role="' + esc(opciones.rol) + '"' : '';
    return '<span class="lds-sem lds-sem--' + n + '" data-semafor="' + n +
      '"' + rol + ' aria-label="' + esc(texto) + '">' +
      '<span class="lds-sem-icono" aria-hidden="true">' + ICONOS[n] +
      '</span><span class="lds-sem-texto">' + esc(texto) + '</span></span>';
  }

  /* Llegenda completa: els tres estats amb la seva explicació. */
  function leyenda() {
    var items = ['ok', 'alerta', 'error'].map(function (n) {
      return '<span class="lds-sem-leyenda-item">' + badge(n) +
        '<span class="lds-sem-leyenda-desc">' +
        esc(t(NIVELES[n].claveDesc)) + '</span></span>';
    }).join('');
    return '<span class="lds-sem-leyenda-titulo">' + esc(t('sem_titulo')) +
      '</span>' + items;
  }

  function pintarLeyenda() {
    if (!raiz || !raiz.document) return;
    var caja = raiz.document.getElementById('lds-semafor-leyenda');
    if (caja) caja.innerHTML = leyenda();
  }

  /* ── Criteris únics de nivell (dades reals → color) ──────────────
     Confiança 0..1 (o 0..100): ≥70 % verd, 45–69 % taronja,
     <45 % vermell (no és fiable: cal confirmar-ho). Si el motor ja
     marca la dada com a dubtosa, mai surt verda. */
  function nivelConfianza(valor, dudoso) {
    if (valor === null || valor === undefined || valor === '') return 'alerta';
    var v = Number(valor);
    if (!isFinite(v)) return 'alerta';
    if (v > 1) v = v / 100;
    if (v < 0.45) return 'error';
    if (v < 0.70 || dudoso) return 'alerta';
    return 'ok';
  }
  function claveConfianza(valor, dudoso) {
    var n = nivelConfianza(valor, dudoso);
    return n === 'ok' ? 'sem_conf_alta'
      : (n === 'alerta' ? 'sem_conf_media' : 'sem_conf_baja');
  }
  /* Severitat de l'assessor: critica → vermell; moderada/menor →
     taronja (són avisos per revisar, no errors segurs). */
  function nivelSeveridad(severidad) {
    return severidad === 'critica' ? 'error' : 'alerta';
  }
  /* Gravetat de qualitat del manuscrit: alta → vermell, resta taronja. */
  function nivelGravedad(gravedad) {
    return gravedad === 'alta' ? 'error' : 'alerta';
  }
  /* Recompte de correcció: errors → vermell; només suggeriments →
     taronja; res → verd. */
  function nivelConteo(errores, sugerencias) {
    if (Number(errores) > 0) return 'error';
    if (Number(sugerencias) > 0) return 'alerta';
    return 'ok';
  }
  /* Puntuació d'indicador 0..10 (mateixos llindars que ja feia servir
     claseIndicador: <5 baix, <7 mitjà). */
  function nivelPuntuacion(valor) {
    var v = Number(valor);
    if (!isFinite(v)) return 'alerta';
    if (v < 5) return 'error';
    if (v < 7) return 'alerta';
    return 'ok';
  }
  /* Estat d'una funció/servei: actiu → verd; desactivat o sense
     configurar (opcional) → taronja; fallada → vermell. */
  function nivelFuncion(estado) {
    if (estado === true || estado === 'ok' || estado === 'activo' ||
        estado === 'disponible') return 'ok';
    if (estado === 'error' || estado === 'fallo') return 'error';
    return 'alerta';
  }

  var api = {
    badge: badge,
    leyenda: leyenda,
    pintarLeyenda: pintarLeyenda,
    nivelConfianza: nivelConfianza,
    claveConfianza: claveConfianza,
    nivelSeveridad: nivelSeveridad,
    nivelGravedad: nivelGravedad,
    nivelConteo: nivelConteo,
    nivelPuntuacion: nivelPuntuacion,
    nivelFuncion: nivelFuncion,
    iconos: ICONOS
  };

  if (raiz) {
    raiz.LDSemafor = api;
    if (raiz.document) {
      if (raiz.document.readyState === 'loading') {
        raiz.document.addEventListener('DOMContentLoaded', pintarLeyenda);
      } else {
        pintarLeyenda();
      }
    }
    /* La llegenda segueix l'idioma de la interfície sense recarregar. */
    if (raiz.i18n && raiz.i18n.registrar) raiz.i18n.registrar(pintarLeyenda);
  }
  if (typeof module !== 'undefined' && module.exports) {
    module.exports = api;
  }
})(typeof window !== 'undefined' ? window : null);
