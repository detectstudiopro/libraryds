/* ══════════════════════════════════════════════════════════════════════
   VISTA VISUAL DE L'UNIVERS de LibraryDS (2026-12-23)
   Referència gràfica d'Albert: mapes editorials de la seva trilogia.
   Les dades vénen del backend (mapa_universo.py) i són reals: extretes
   del llibre amb proves, elements de l'autor, avisos de l'assessor i
   temes de l'anàlisi de text. Aquest mòdul només pinta; no inventa.

   Acabat editorial professional: línia fina, llum suau, color amb
   intenció (tinta, terracota, sàlvia, or sobre marfil), tipografia
   neta. Iconografia pròpia dibuixada en SVG de traç fi; on una icona
   no aportaria, mana la tipografia (inicials, versaletes, filets).

   Semàfor d'escriptura: verd «desenvolupar ara», taronja «tractar amb
   cura», vermell «no precipitar» — sempre icona + text (icones de
   semafor.js: fulla / fanalet / segell), mai només color.
   ══════════════════════════════════════════════════════════════════════ */
(function (raiz) {
  'use strict';

  function tDef(clave, campos) {
    if (raiz && raiz.i18n && raiz.i18n.t) return raiz.i18n.t(clave, campos);
    var s = clave;
    if (campos) s = s.replace(/\{(\w+)\}/g, function (m, k) {
      return k in campos ? campos[k] : m;
    });
    return s;
  }
  function esc(s) {
    return String(s === null || s === undefined ? '' : s)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  /* ── Iconografia pròpia, traç fi editorial (currentColor) ─────── */
  function ico(paths) {
    return '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" ' +
      'stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" ' +
      'aria-hidden="true" focusable="false">' + paths + '</svg>';
  }
  var ICONOS = {
    /* Constel·lació de relacions: nodes units per filets. */
    mapa: ico('<circle cx="12" cy="12" r="2.6"/><circle cx="5" cy="6" r="1.8"/>' +
      '<circle cx="19" cy="6.5" r="1.8"/><circle cx="6" cy="18.5" r="1.8"/>' +
      '<circle cx="18.5" cy="18" r="1.8"/>' +
      '<path d="M6.4 7.3 9.9 10.3M17.6 7.7 14.2 10.2M7.3 17.2l2.9-3.2' +
      'M17.2 16.7l-3-3"/>'),
    /* Bust serè amb coll en V. */
    personaje: ico('<circle cx="12" cy="8" r="3.4"/>' +
      '<path d="M5 20c.8-3.4 3.4-5 7-5s6.2 1.6 7 5"/>' +
      '<path d="m9.6 15.4 2.4 2.2 2.4-2.2"/>'),
    /* Arcada de lloc amb punt de llum. */
    lugar: ico('<path d="M6 20.5v-8a6 6 0 0 1 12 0v8.5"/>' +
      '<path d="M3.5 20.5h17"/><circle cx="12" cy="12.5" r="1.6"/>'),
    /* Clau antiga, anella i dents. */
    objeto: ico('<circle cx="8" cy="15.5" r="4.2"/>' +
      '<path d="m11.2 12.3 7.3-7.3M15.5 8l2.6 2.6M18 5.5l1.8 1.8"/>'),
    /* Rellotge de sorra. */
    evento: ico('<path d="M7 4h10M7 20h10"/>' +
      '<path d="M8.5 4c0 4 3.5 4.6 3.5 8s-3.5 4-3.5 8' +
      'M15.5 4c0 4-3.5 4.6-3.5 8s3.5 4 3.5 8"/>'),
    /* Arc de personatge: corba amb passos marcats. */
    arco: ico('<path d="M4 19C7 8 12 5 20 6"/>' +
      '<circle cx="4" cy="19" r="1.7"/><circle cx="11" cy="8.6" r="1.4"/>' +
      '<circle cx="20" cy="6" r="1.7"/>'),
    /* Cronologia: filet amb fites. */
    cronologia: ico('<path d="M3.5 12h17"/>' +
      '<circle cx="6.5" cy="12" r="1.9"/><circle cx="12.5" cy="12" r="1.4"/>' +
      '<circle cx="18.5" cy="12" r="1.9"/>' +
      '<path d="M6.5 6.5v2M18.5 15.5v2"/>'),
    /* Llibre obert. */
    capitulo: ico('<path d="M12 6.5C10 4.8 7 4.4 4 5v13c3-.6 6-.2 8 1.5' +
      ' 2-1.7 5-2.1 8-1.5V5c-3-.6-6-.2-8 1.5Z"/><path d="M12 6.5v13"/>'),
    /* Nus de continuïtat. */
    continuidad: ico('<path d="M8.5 7.5a3.5 3.5 0 1 1 3.4 4.3' +
      'c-.6.3-1.2.5-1.9.5A3.5 3.5 0 1 1 8.5 7.5Z"/>' +
      '<path d="M15.5 16.5a3.5 3.5 0 1 1-3.4-4.3c.6-.3 1.2-.5 1.9-.5' +
      'a3.5 3.5 0 1 1 1.5 4.8Z"/>'),
    /* Etiqueta de nom. */
    nombres: ico('<path d="M4 4h7.5L20 12.5a2.1 2.1 0 0 1 0 3L15.5 20' +
      'a2.1 2.1 0 0 1-3 0L4 11.5Z"/><circle cx="8" cy="8" r="1.5"/>'),
    /* Calendari. */
    fechas: ico('<rect x="4" y="5.5" width="16" height="15" rx="1.6"/>' +
      '<path d="M4 10h16M8 3.5v4M16 3.5v4"/><circle cx="12" cy="15" r="1.4"/>'),
    /* Ona de veu. */
    voz: ico('<path d="M4 10v4M8 7.5v9M12 5v14M16 7.5v9M20 10v4"/>'),
    /* Fil solt amb agulla. */
    fils: ico('<path d="M4 18c5 0 5-9 10-9 3.4 0 4 2.4 6 2.4"/>' +
      '<circle cx="4" cy="18" r="1.6"/><path d="m17.5 8.5 3-3"/>'),
    /* Brot de tema / llavor. */
    tema: ico('<path d="M12 20.5v-7"/>' +
      '<path d="M12 13.5C12 9.5 9 7 5 7c0 4.4 2.8 6.8 7 6.5Z"/>' +
      '<path d="M12 11.5c0-3.4 2.4-5.4 6-5.5 0 3.8-2.4 5.7-6 5.5Z"/>'),
    semilla: ico('<path d="M12 20.5v-6"/>' +
      '<path d="M12 14.5C12 10.8 9.4 8.6 6 8.5c0 4 2.5 6.2 6 6Z"/>' +
      '<path d="M12 12.5c0-3.2 2.2-5 5.5-5.2 0 3.5-2.2 5.3-5.5 5.2Z"/>' +
      '<path d="M5 20.5h14"/>'),
    conflicto: ico('<path d="M12 4 3.5 19.5h17Z"/>' +
      '<path d="M12 10v4.2"/><circle cx="12" cy="17" r=".4" fill="currentColor"/>'),
    recurso: ico('<path d="M5 19C5 11 9 5.5 19 4.5c-.6 10-5.4 14.4-13 14.6"/>' +
      '<path d="M5 19c1.8-4.6 4.6-8.2 8.6-10.6"/>')
  };
  var ICONO_CATEGORIA = {
    continuidad: 'continuidad', nombres: 'nombres', fechas: 'fechas',
    voz: 'voz', fils: 'fils'
  };

  /* Color amb intenció per tipus de node (tinta/terracota/sàlvia/or). */
  var COLOR_TIPO = {
    personaje: '#a04000', lugar: '#5f7350', objeto: '#9a7418',
    evento: '#6d5a7a'
  };
  var FONDO_TIPO = {
    personaje: '#f7e8dd', lugar: '#e9efe2', objeto: '#f6eed6',
    evento: '#ece7f0'
  };

  function chipSemafor(t, semafor) {
    var nivel = (semafor && semafor.nivel) || 'alerta';
    if (['ok', 'alerta', 'error'].indexOf(nivel) < 0) nivel = 'alerta';
    var etiqueta = t('mapa_sem_' + nivel);
    var icono = (raiz && raiz.LDSemafor && raiz.LDSemafor.iconos)
      ? raiz.LDSemafor.iconos[nivel] : '';
    return '<span class="lds-sem lds-sem--' + nivel +
      ' mapa-sem-chip" data-semafor="' + nivel + '" aria-label="' +
      esc(etiqueta) + '"><span class="lds-sem-icono" aria-hidden="true">' +
      icono + '</span><span class="lds-sem-texto">' + esc(etiqueta) +
      '</span></span>';
  }

  function motivosHtml(t, semafor) {
    var motivos = (semafor && semafor.motivos) || [];
    if (!motivos.length) return '';
    return '<span class="mapa-motivos">' + motivos.map(function (m) {
      var campos = {};
      if (m.n !== undefined) campos.n = m.n;
      if (m.alias) campos.alias = m.alias.join(', ');
      if (m.confianza !== undefined) {
        campos.pct = Math.round(m.confianza * 100);
      }
      return esc(t('mapa_mot_' + m.codigo, campos));
    }).join(' · ') + '</span>';
  }

  function certezaHtml(t, certeza, confianza) {
    var txt = t('mapa_cer_' + (certeza || 'inferida'));
    if (typeof confianza === 'number' && certeza !== 'manual') {
      txt += ' · ' + Math.round(confianza * 100) + ' %';
    }
    return '<span class="mapa-certeza mapa-certeza--' +
      esc(certeza || 'inferida') + '">' + esc(txt) + '</span>';
  }

  function pruebasHtml(pruebas) {
    if (!pruebas || !pruebas.length) return '';
    return pruebas.map(function (p) {
      return '<blockquote class="mapa-prueba">“' + esc(p.fragmento) + '”' +
        '</blockquote>';
    }).join('');
  }

  function botonEditar(t, clave, titulo) {
    return '<button type="button" class="mapa-editar" data-mapa-editar="' +
      esc(clave) + '" data-mapa-titulo="' + esc(titulo || '') + '">' +
      esc(t('esc_editar')) + '</button>';
  }

  /* ── Mapa SVG de relacions ────────────────────────────────────── */
  var MAX_NODOS_DIBUJADOS = 18;

  function disposicion(nodos, aristas) {
    var grado = {};
    aristas.forEach(function (a) {
      grado[a.origen] = (grado[a.origen] || 0) + 1;
      grado[a.destino] = (grado[a.destino] || 0) + 1;
    });
    var ordenados = nodos.slice().sort(function (a, b) {
      var pa = (a.tipo === 'personaje' ? 1000 : 0) +
        (grado[a.clave] || 0) * 40 + (a.apariciones || 0);
      var pb = (b.tipo === 'personaje' ? 1000 : 0) +
        (grado[b.clave] || 0) * 40 + (b.apariciones || 0);
      return pb - pa;
    });
    var dibujados = ordenados.slice(0, MAX_NODOS_DIBUJADOS);
    var W = 960, H = nodos.length <= 7 ? 520 : 600;
    var cx = W / 2, cy = H / 2 - 8;
    var pos = {};
    if (!dibujados.length) return { pos: pos, dibujados: dibujados, W: W, H: H };
    var centro = dibujados[0];
    pos[centro.clave] = { x: cx, y: cy, nodo: centro };
    var resto = dibujados.slice(1);
    var anillo1 = resto.filter(function (n) { return n.tipo === 'personaje'; });
    var anillo2 = resto.filter(function (n) { return n.tipo !== 'personaje'; });
    /* Si hi ha pocs personatges, tot va a un sol anell ample. */
    if (anillo1.length + anillo2.length <= 7) {
      anillo1 = resto; anillo2 = [];
    }
    function anillo(lista, rx, ry, fase) {
      lista.forEach(function (n, i) {
        var ang = fase + (i / Math.max(lista.length, 1)) * Math.PI * 2;
        pos[n.clave] = {
          x: cx + Math.cos(ang) * rx,
          y: cy + Math.sin(ang) * ry,
          nodo: n
        };
      });
    }
    if (!anillo2.length) {
      anillo(anillo1, 272, 178, -Math.PI / 2);
    } else {
      anillo(anillo1, 300, 205, -Math.PI / 2);
      anillo(anillo2, 415, 252, -Math.PI / 2 + 0.35);
    }
    return { pos: pos, dibujados: dibujados, W: W, H: H,
             ocultosPorLimite: ordenados.length - dibujados.length };
  }

  function iniciales(nombre) {
    var partes = String(nombre || '?').trim().split(/\s+/);
    var s = (partes[0] || '?').charAt(0);
    if (partes.length > 1) s += partes[partes.length - 1].charAt(0);
    return s.toUpperCase();
  }
  function radio(nodo) {
    var base = nodo.tipo === 'personaje' ? 30 : 24;
    return Math.min(46, base + Math.sqrt(nodo.apariciones || 0) * 2.2);
  }
  function truncar(s, n) {
    s = String(s || '');
    return s.length > n ? s.slice(0, n - 1) + '…' : s;
  }

  function svgMapa(t, mapa) {
    var nodos = (mapa.nodos || []).filter(function (n) { return !n.oculto; });
    var aristas = (mapa.aristas || []).filter(function (a) { return !a.oculto; });
    if (!nodos.length) return '';
    var d = disposicion(nodos, aristas);
    var pos = d.pos;
    var defs = '<defs>' +
      '<radialGradient id="mapa-luz" cx="50%" cy="38%" r="75%">' +
      '<stop offset="0%" stop-color="#fffdf7"/>' +
      '<stop offset="62%" stop-color="#faf4e8"/>' +
      '<stop offset="100%" stop-color="#f1e6d2"/></radialGradient>' +
      ['personaje', 'lugar', 'objeto', 'evento'].map(function (tipo) {
        return '<radialGradient id="mapa-nodo-' + tipo +
          '" cx="38%" cy="30%" r="80%">' +
          '<stop offset="0%" stop-color="#fffefb"/>' +
          '<stop offset="100%" stop-color="' + FONDO_TIPO[tipo] +
          '"/></radialGradient>';
      }).join('') +
      '<marker id="mapa-flecha" viewBox="0 0 10 10" refX="8.5" refY="5" ' +
      'markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">' +
      '<path d="M1 1.5 9 5 1 8.5" fill="none" stroke="#8a6a4a" ' +
      'stroke-width="1.4" stroke-linecap="round"/></marker></defs>';

    var lineas = '', etiquetas = '';
    aristas.forEach(function (a, i) {
      var p1 = pos[a.origen], p2 = pos[a.destino];
      if (!p1 || !p2) return;
      var dx = p2.x - p1.x, dy = p2.y - p1.y;
      var dist = Math.sqrt(dx * dx + dy * dy) || 1;
      var r1 = radio(p1.nodo) + 3, r2 = radio(p2.nodo) + 7;
      var x1 = p1.x + dx / dist * r1, y1 = p1.y + dy / dist * r1;
      var x2 = p2.x - dx / dist * r2, y2 = p2.y - dy / dist * r2;
      /* Corba suau, alternant el costat perquè no se solapin. */
      var curva = Math.min(46, dist * 0.14) * (i % 2 ? 1 : -1);
      var mx = (x1 + x2) / 2 - dy / dist * curva;
      var my = (y1 + y2) / 2 + dx / dist * curva;
      var trazo = a.certeza === 'dudosa' ? 'stroke-dasharray="1.5 5"'
        : (a.certeza === 'inferida' ? 'stroke-dasharray="6 5"' : '');
      var ancho = 1.1 + Math.min(1.6, (a.coapariciones_escenas || 0) * 0.22);
      var color = a.certeza === 'manual' || a.certeza === 'explicita'
        ? '#8a5a33' : '#b09a7d';
      lineas += '<path d="M' + x1.toFixed(1) + ' ' + y1.toFixed(1) +
        ' Q' + mx.toFixed(1) + ' ' + my.toFixed(1) + ' ' +
        x2.toFixed(1) + ' ' + y2.toFixed(1) + '" fill="none" stroke="' +
        color + '" stroke-width="' + ancho.toFixed(2) + '" ' + trazo +
        ' marker-end="url(#mapa-flecha)"><title>' +
        esc(a.origen_nombre + ' — ' + a.destino_nombre) + '</title></path>';
      var etiqueta = a.es_coaparicion
        ? t('mapa_rel_coaparicion', { n: a.coapariciones_escenas || 0 })
        : (a.etiqueta || t('mapa_rel_sin_etiqueta'));
      var lx = (x1 + 2 * mx + x2) / 4, ly = (y1 + 2 * my + y2) / 4;
      etiquetas += '<text class="mapa-svg-etiqueta" x="' + lx.toFixed(1) +
        '" y="' + (ly - 4).toFixed(1) + '" text-anchor="middle">' +
        esc(truncar(etiqueta, 30)) + '</text>';
    });

    var circulos = d.dibujados.map(function (n) {
      var p = pos[n.clave], r = radio(n);
      var nivel = (n.semafor && n.semafor.nivel) || 'alerta';
      var colorSem = { ok: '#4a7c1e', alerta: '#b45f06', error: '#b3261e' }[nivel];
      var simbolo = { ok: '✓', alerta: '!', error: '×' }[nivel];
      var sx = p.x + r * 0.72, sy = p.y - r * 0.72;
      return '<g class="mapa-svg-nodo"><title>' +
        esc(n.etiqueta || n.nombre) + ' · ' +
        esc(t('mapa_sem_' + nivel)) + '</title>' +
        '<circle cx="' + p.x + '" cy="' + p.y + '" r="' + (r + 4.5) +
        '" fill="none" stroke="' + COLOR_TIPO[n.tipo] +
        '" stroke-width="0.7" opacity="0.45"/>' +
        '<circle cx="' + p.x + '" cy="' + p.y + '" r="' + r +
        '" fill="url(#mapa-nodo-' + n.tipo + ')" stroke="' +
        COLOR_TIPO[n.tipo] + '" stroke-width="1.3"/>' +
        '<text class="mapa-svg-iniciales" x="' + p.x + '" y="' +
        (p.y + 1) + '" text-anchor="middle" dominant-baseline="middle" ' +
        'fill="' + COLOR_TIPO[n.tipo] + '">' +
        esc(iniciales(n.nombre)) + '</text>' +
        '<circle cx="' + sx.toFixed(1) + '" cy="' + sy.toFixed(1) +
        '" r="9" fill="#fffdf7" stroke="' + colorSem +
        '" stroke-width="1.4"/>' +
        '<text class="mapa-svg-sem" x="' + sx.toFixed(1) + '" y="' +
        (sy + 0.5).toFixed(1) + '" text-anchor="middle" ' +
        'dominant-baseline="middle" fill="' + colorSem + '">' +
        simbolo + '</text>' +
        '<text class="mapa-svg-nombre" x="' + p.x + '" y="' +
        (p.y + r + 17) + '" text-anchor="middle">' +
        esc(truncar(n.etiqueta || n.nombre, 22)) + '</text>' +
        (n.apariciones
          ? '<text class="mapa-svg-dato" x="' + p.x + '" y="' +
            (p.y + r + 31) + '" text-anchor="middle">' +
            esc(t('mapa_apariciones', { n: n.apariciones })) + '</text>'
          : '') +
        '</g>';
    }).join('');

    var resumen = t('mapa_mapa_resumen', {
      n: d.dibujados.length, r: aristas.length
    });
    return '<figure class="mapa-figura">' +
      '<svg class="mapa-svg" viewBox="0 0 ' + d.W + ' ' + d.H +
      '" role="img" aria-label="' + esc(resumen) + '">' + defs +
      '<rect x="1" y="1" width="' + (d.W - 2) + '" height="' + (d.H - 2) +
      '" rx="14" fill="url(#mapa-luz)" stroke="#e0d5c5"/>' +
      '<ellipse cx="' + (d.W / 2) + '" cy="' + (d.H / 2 - 8) +
      '" rx="272" ry="178" fill="none" stroke="#d8c3a5" ' +
      'stroke-width="0.7" stroke-dasharray="2 6" opacity="0.65"/>' +
      '<ellipse cx="' + (d.W / 2) + '" cy="' + (d.H / 2 - 8) +
      '" rx="415" ry="252" fill="none" stroke="#d8c3a5" ' +
      'stroke-width="0.7" stroke-dasharray="2 6" opacity="0.4"/>' +
      lineas + etiquetas + circulos + '</svg>' +
      (d.ocultosPorLimite
        ? '<figcaption class="mapa-nota">' +
          esc(t('mapa_mas_nodos', { n: d.ocultosPorLimite })) +
          '</figcaption>' : '') +
      '</figure>';
  }

  /* ── Seccions ─────────────────────────────────────────────────── */
  function seccion(t, icono, claveTitulo, claveAyuda, cuerpo) {
    return '<section class="mapa-seccion"><header class="mapa-seccion-cab">' +
      '<span class="mapa-seccion-ico" aria-hidden="true">' +
      (ICONOS[icono] || '') + '</span><div><h4>' + esc(t(claveTitulo)) +
      '</h4>' + (claveAyuda
        ? '<p class="mapa-ayuda">' + esc(t(claveAyuda)) + '</p>' : '') +
      '</div></header>' + cuerpo + '</section>';
  }
  function sinDatos(t, clave) {
    return '<p class="mapa-vacio">' + esc(t(clave || 'mapa_sin_datos')) + '</p>';
  }

  function listaRelaciones(t, mapa) {
    var aristas = (mapa.aristas || []).filter(function (a) { return !a.oculto; });
    if (!aristas.length) return sinDatos(t, 'mapa_sin_relaciones');
    return '<ul class="mapa-lista">' + aristas.map(function (a) {
      var etiqueta = a.es_coaparicion
        ? t('mapa_rel_coaparicion', { n: a.coapariciones_escenas || 0 })
        : (a.etiqueta || t('mapa_rel_sin_etiqueta'));
      return '<li class="mapa-tarjeta mapa-tarjeta--relacion">' +
        '<div class="mapa-tarjeta-cab"><strong>' +
        esc(a.origen_nombre) + ' <span class="mapa-flecha">→</span> ' +
        esc(a.destino_nombre) + '</strong>' +
        chipSemafor(t, a.semafor) + botonEditar(t, a.clave,
          a.origen_nombre + ' — ' + a.destino_nombre) + '</div>' +
        '<p class="mapa-etiqueta-rel">«' + esc(etiqueta) + '» ' +
        certezaHtml(t, a.certeza, a.confianza) + '</p>' +
        motivosHtml(t, a.semafor) +
        (a.nota_autor ? '<p class="mapa-nota-autor">' +
          esc(a.nota_autor) + '</p>' : '') +
        pruebasHtml(a.pruebas) + '</li>';
    }).join('') + '</ul>';
  }

  function arcosHtml(t, mapa) {
    var arcos = mapa.arcos || [];
    if (!arcos.length) return sinDatos(t, 'mapa_sin_personajes');
    return '<div class="mapa-rejilla">' + arcos.map(function (a) {
      var pasos = (a.pasos || []).map(function (p) {
        var datos = [];
        if (p.apariciones) {
          datos.push(t('mapa_apariciones', { n: p.apariciones }));
        }
        (p.edades || []).forEach(function (e) {
          datos.push(t('mapa_edad_n', { n: e }));
        });
        return '<li><span class="mapa-paso-cap">' +
          esc(t('mapa_capitulo_n', { n: p.capitulo })) + '</span>' +
          '<span class="mapa-paso-datos">' + esc(datos.join(' · ')) +
          '</span>' + (p.descripciones && p.descripciones.length
            ? '<span class="mapa-paso-desc">«' +
              esc(p.descripciones.join('; ')) + '»</span>' : '') + '</li>';
      }).join('');
      var ficha = [['esc_ficha_personalidad', a.personalidad],
                   ['esc_ficha_motivaciones', a.motivaciones],
                   ['esc_ficha_objetivos', a.objetivos],
                   ['esc_ficha_evolucion', a.evolucion_ficha]]
        .filter(function (x) { return x[1]; })
        .map(function (x) {
          return '<p class="mapa-ficha"><span>' + esc(t(x[0])) +
            '</span>' + esc(x[1]) + '</p>';
        }).join('');
      return '<article class="mapa-tarjeta mapa-tarjeta--arco">' +
        '<div class="mapa-tarjeta-cab"><span class="mapa-ico-tipo" ' +
        'style="color:' + COLOR_TIPO.personaje + '">' + ICONOS.personaje +
        '</span><strong>' + esc(a.etiqueta || a.nombre) + '</strong>' +
        chipSemafor(t, a.semafor) +
        botonEditar(t, a.clave, a.nombre) + '</div>' +
        '<p class="mapa-datos">' +
        (a.apariciones ? esc(t('mapa_apariciones', { n: a.apariciones })) +
          ' · ' : '') +
        (a.primera_capitulo
          ? esc(t('mapa_primera', { n: a.primera_capitulo })) + ' · ' : '') +
        (a.ultima_capitulo
          ? esc(t('mapa_ultima', { n: a.ultima_capitulo })) : '') +
        ' ' + certezaHtml(t, a.certeza, a.confianza) + '</p>' +
        motivosHtml(t, a.semafor) +
        (a.descripcion ? '<p class="mapa-desc">«' + esc(a.descripcion) +
          '»</p>' : '') +
        ficha +
        (pasos ? '<ol class="mapa-pasos">' + pasos + '</ol>'
               : '<p class="mapa-vacio">' + esc(t('mapa_sin_pasos')) + '</p>') +
        '</article>';
    }).join('') + '</div>';
  }

  function cronologiaHtml(t, mapa) {
    var eventos = (mapa.cronologia || []).filter(function (e) { return !e.oculto; });
    if (!eventos.length) return sinDatos(t, 'mapa_sin_cronologia');
    return '<ol class="mapa-linea-tiempo">' + eventos.map(function (e) {
      var valor = e.valor_normalizado;
      var iso = typeof valor === 'string' ? valor : '';
      return '<li class="mapa-hito mapa-hito--' + esc(e.certeza) + '">' +
        '<span class="mapa-hito-punto" aria-hidden="true"></span>' +
        '<div><strong>' + esc(e.nombre) + '</strong> ' +
        certezaHtml(t, e.certeza, e.confianza) +
        '<p class="mapa-datos">' +
        esc(t('mapa_evento_' + (e.tipo_evento || 'manual'))) +
        (iso ? ' · ' + esc(iso) : '') +
        (e.entidad ? ' · ' + esc(e.entidad) : '') +
        (e.capitulo ? ' · ' + esc(t('mapa_capitulo_n', { n: e.capitulo })) : '') +
        '</p>' +
        (e.nota ? '<p class="mapa-desc">' + esc(e.nota) + '</p>' : '') +
        pruebasHtml(e.pruebas) + '</div></li>';
    }).join('') + '</ol>';
  }

  var ICONO_SECCION_CAP = {
    capitulo: 'capitulo', prologo: 'tema', epilogo: 'semilla',
    parte: 'estructura', preliminar: 'capitulo', sin_titulo: 'capitulo'
  };
  function estructuraHtml(t, mapa) {
    var caps = mapa.estructura || [];
    if (!caps.length) return sinDatos(t, 'mapa_sin_capitulos');
    var maxPalabras = Math.max.apply(null,
      caps.map(function (c) { return c.palabras || 0; }).concat([1]));
    return '<ol class="mapa-estructura">' + caps.map(function (c) {
      var icono = ICONOS[ICONO_SECCION_CAP[c.tipo] || 'capitulo'] ||
        ICONOS.capitulo;
      var ancho = Math.max(3, Math.round((c.palabras || 0) / maxPalabras * 100));
      return '<li class="mapa-capitulo"><span class="mapa-ico-tipo">' +
        icono + '</span><div class="mapa-capitulo-cuerpo">' +
        '<div class="mapa-capitulo-cab"><strong>' +
        esc(c.titulo || t('mapa_capitulo_n', { n: (c.indice || 0) + 1 })) +
        '</strong><span class="mapa-datos">' +
        esc(t('mapa_palabras', { n: c.palabras || 0 })) +
        (c.escenas ? ' · ' + esc(t('mapa_escenas_n', { n: c.escenas })) : '') +
        (c.voz && (c.voz.persona || c.voz.tiempo)
          ? ' · ' + esc([c.voz.persona, c.voz.tiempo].filter(Boolean).join(', '))
          : '') + '</span></div>' +
        '<div class="mapa-barra" aria-hidden="true"><span style="width:' +
        ancho + '%"></span></div>' +
        (c.personajes && c.personajes.length
          ? '<p class="mapa-datos">' + esc(c.personajes.join(' · ')) + '</p>'
          : '') +
        (c.resumen ? '<p class="mapa-desc">' + esc(c.resumen) + '</p>' : '') +
        '</div></li>';
    }).join('') + '</ol>';
  }

  function conflictosHtml(t, mapa) {
    var conflictos = mapa.conflictos || [];
    var recursos = mapa.recursos || [];
    if (!conflictos.length && !recursos.length) {
      return '<p class="mapa-vacio mapa-vacio--ok">' +
        esc(t('mapa_sin_conflictos')) + '</p>';
    }
    var html = '';
    if (conflictos.length) {
      html += '<ul class="mapa-lista">' + conflictos.map(function (c) {
        var icono = ICONOS[ICONO_CATEGORIA[c.categoria] || 'conflicto'];
        var nivel = c.severidad === 'critica' ? 'error' : 'alerta';
        return '<li class="mapa-tarjeta mapa-tarjeta--conflicto">' +
          '<div class="mapa-tarjeta-cab"><span class="mapa-ico-tipo ' +
          'mapa-ico-tipo--' + nivel + '">' + icono + '</span>' +
          '<strong>' + esc(t('mapa_conf_' + (c.categoria || 'continuidad'))) +
          '</strong>' +
          chipSemafor(t, { nivel: nivel }) +
          '<span class="mapa-datos">' +
          esc(t('sem_sev_' + (c.severidad || 'menor'))) + '</span></div>' +
          '<p><strong>' + esc(c.que_pasa) + '</strong></p>' +
          (c.por_que_importa ? '<p class="mapa-desc">' +
            esc(c.por_que_importa) + '</p>' : '') +
          pruebasHtml(c.pruebas) +
          (c.correccion ? '<p class="mapa-correccion"><span>' +
            esc(t('mapa_correccion')) + '</span>' + esc(c.correccion) +
            '</p>' : '') + '</li>';
      }).join('') + '</ul>';
    }
    if (recursos.length) {
      html += '<h5 class="mapa-subtitulo">' + esc(t('mapa_recursos')) +
        '</h5><ul class="mapa-lista">' + recursos.map(function (r) {
        return '<li class="mapa-tarjeta mapa-tarjeta--recurso">' +
          '<div class="mapa-tarjeta-cab"><span class="mapa-ico-tipo">' +
          ICONOS.recurso + '</span><strong>' +
          esc(t('mapa_recurso_valido')) + '</strong></div>' +
          '<p>' + esc(r.que_pasa) + '</p>' + pruebasHtml(r.pruebas) +
          '</li>';
      }).join('') + '</ul>';
    }
    return html;
  }

  function temasHtml(t, mapa) {
    var temas = (mapa.temas || []).filter(function (x) { return !x.oculto; });
    if (!temas.length) return sinDatos(t, 'mapa_sin_temas');
    return '<div class="mapa-rejilla">' + temas.map(function (x) {
      return '<article class="mapa-tarjeta mapa-tarjeta--tema">' +
        '<div class="mapa-tarjeta-cab"><span class="mapa-ico-tipo" ' +
        'style="color:#5f7350">' + ICONOS.tema + '</span><strong>' +
        esc(x.etiqueta || x.tema) + '</strong>' +
        chipSemafor(t, x.semafor) + botonEditar(t, x.clave, x.tema) +
        '</div><p class="mapa-datos">' +
        esc(t(x.es_principal ? 'mapa_tema_principal' : 'mapa_subtema')) +
        ' · ' + esc(t('mapa_menciones', { n: x.menciones })) + ' ' +
        certezaHtml(t, x.certeza) + '</p>' +
        motivosHtml(t, x.semafor) +
        (x.nota_autor ? '<p class="mapa-nota-autor">' +
          esc(x.nota_autor) + '</p>' : '') +
        pruebasHtml(x.pruebas) + '</article>';
    }).join('') + '</div>';
  }

  function semillasHtml(t, mapa) {
    var semillas = (mapa.semillas || []).filter(function (s) { return !s.oculto; });
    if (!semillas.length) return sinDatos(t, 'mapa_sin_semillas');
    return '<ul class="mapa-lista">' + semillas.map(function (s) {
      var estado = s.estado || 'candidata';
      return '<li class="mapa-tarjeta mapa-tarjeta--semilla ' +
        'mapa-tarjeta--semilla-' + esc(estado) + '">' +
        '<div class="mapa-tarjeta-cab"><span class="mapa-ico-tipo" ' +
        'style="color:#5f7350">' + ICONOS.semilla + '</span><strong>' +
        esc(s.etiqueta || s.titulo) + '</strong>' +
        '<span class="mapa-estado-semilla">' +
        esc(t('mapa_semilla_' + estado)) + '</span></div>' +
        '<p class="mapa-datos">' +
        esc(t('mapa_criterio_' + s.criterio, s.datos || {})) + '</p>' +
        (s.nota_autor ? '<p class="mapa-nota-autor">' +
          esc(s.nota_autor) + '</p>' : '') +
        '<div class="mapa-acciones">' +
        (estado !== 'marcada'
          ? '<button type="button" class="mapa-accion" ' +
            'data-mapa-semilla="marcada" data-clave="' + esc(s.clave) +
            '">' + esc(t('mapa_semilla_marcar')) + '</button>' : '') +
        (estado !== 'descartada'
          ? '<button type="button" class="mapa-accion" ' +
            'data-mapa-semilla="descartada" data-clave="' + esc(s.clave) +
            '">' + esc(t('mapa_semilla_descartar')) + '</button>'
          : '<button type="button" class="mapa-accion" ' +
            'data-mapa-semilla="" data-clave="' + esc(s.clave) + '">' +
            esc(t('mapa_restaurar')) + '</button>') +
        botonEditar(t, s.clave, s.titulo) + '</div></li>';
    }).join('') + '</ul>';
  }

  function leyendaSemafor(t) {
    return '<div class="mapa-leyenda-sem">' +
      '<span class="mapa-leyenda-titulo">' +
      esc(t('mapa_sem_titulo')) + '</span>' +
      ['ok', 'alerta', 'error'].map(function (nivel) {
        return '<span class="mapa-leyenda-item">' +
          chipSemafor(t, { nivel: nivel }) +
          '<span class="mapa-leyenda-desc">' +
          esc(t('mapa_sem_' + nivel + '_desc')) + '</span></span>';
      }).join('') +
      '<p class="mapa-nota">' + esc(t('mapa_sem_criterio')) + '</p></div>';
  }

  function resumenHtml(t, mapa) {
    var r = mapa.resumen || {};
    var cifras = [
      [r.personajes, 'esc_cat_personajes'], [r.lugares, 'esc_cat_lugares'],
      [r.objetos, 'esc_cat_objetos'], [r.relaciones, 'esc_cat_relaciones'],
      [r.capitulos, 'esc_cat_capitulos'], [r.conflictos, 'mapa_conflictos'],
      [r.temas, 'mapa_temas'], [r.semillas, 'mapa_semillas']
    ];
    return '<div class="mapa-resumen">' + cifras.map(function (c) {
      return '<span class="mapa-cifra"><strong>' + (c[0] || 0) +
        '</strong><span>' + esc(t(c[1])) + '</span></span>';
    }).join('') + '</div>';
  }

  function ocultosHtml(t, mapa) {
    var ocultos = []
      .concat(mapa.nodos || [], mapa.aristas || [], mapa.temas || [])
      .filter(function (x) { return x.oculto; });
    if (!ocultos.length) return '';
    return '<p class="mapa-ocultos"><span>' + esc(t('mapa_ocultos')) +
      '</span>' + ocultos.map(function (x) {
        return '<button type="button" class="mapa-accion" ' +
          'data-mapa-restaurar="' + esc(x.clave) + '">' +
          esc(x.etiqueta || x.nombre || x.tema ||
              (x.origen_nombre + ' — ' + x.destino_nombre)) +
          ' · ' + esc(t('mapa_restaurar')) + '</button>';
      }).join('') + '</p>';
  }

  function render(mapa, opciones) {
    var t = (opciones && opciones.t) || tDef;
    mapa = mapa || {};
    if (mapa.vacio) {
      return '<div class="mapa-universo"><header class="mapa-cab">' +
        '<span class="mapa-cab-ico" aria-hidden="true">' + ICONOS.mapa +
        '</span><div><h3>' + esc(t('mapa_titulo')) + '</h3>' +
        '<p class="mapa-ayuda">' + esc(t('mapa_intro')) + '</p></div>' +
        '</header><div class="mapa-vacio-grande"><strong>' +
        esc(t('mapa_vacio_titulo')) + '</strong><p>' +
        esc(t('mapa_vacio_txt')) + '</p></div></div>';
    }
    var leyendaLineas = '<p class="mapa-leyenda-lineas">' +
      '<span><i class="mapa-muestra mapa-muestra--solida"></i>' +
      esc(t('mapa_leyenda_solida')) + '</span>' +
      '<span><i class="mapa-muestra mapa-muestra--discontinua"></i>' +
      esc(t('mapa_leyenda_discontinua')) + '</span>' +
      '<span><i class="mapa-muestra mapa-muestra--puntejada"></i>' +
      esc(t('mapa_leyenda_puntejada')) + '</span>' +
      ['personaje', 'lugar', 'objeto'].map(function (tipo) {
        return '<span><i class="mapa-muestra-punto" style="border-color:' +
          COLOR_TIPO[tipo] + ';background:' + FONDO_TIPO[tipo] + '"></i>' +
          esc(t('esc_cat_' + { personaje: 'personajes', lugar: 'lugares',
                                objeto: 'objetos' }[tipo])) + '</span>';
      }).join('') + '</p>';

    return '<div class="mapa-universo">' +
      '<header class="mapa-cab"><span class="mapa-cab-ico" ' +
      'aria-hidden="true">' + ICONOS.mapa + '</span><div><h3>' +
      esc(t('mapa_titulo')) + '</h3><p class="mapa-ayuda">' +
      esc(t('mapa_intro')) + '</p></div></header>' +
      resumenHtml(t, mapa) + leyendaSemafor(t) +
      seccion(t, 'mapa', 'mapa_mapa_titulo', 'mapa_mapa_ayuda',
        svgMapa(t, mapa) + leyendaLineas + listaRelaciones(t, mapa)) +
      seccion(t, 'arco', 'mapa_arcos_titulo', 'mapa_arcos_ayuda',
        arcosHtml(t, mapa)) +
      seccion(t, 'cronologia', 'mapa_cronologia_titulo',
        'mapa_cronologia_ayuda', cronologiaHtml(t, mapa)) +
      seccion(t, 'capitulo', 'mapa_estructura_titulo',
        'mapa_estructura_ayuda', estructuraHtml(t, mapa)) +
      seccion(t, 'conflicto', 'mapa_conflictos_titulo',
        'mapa_conflictos_ayuda', conflictosHtml(t, mapa)) +
      seccion(t, 'tema', 'mapa_temas_titulo', 'mapa_temas_ayuda',
        temasHtml(t, mapa)) +
      seccion(t, 'semilla', 'mapa_semillas_titulo', 'mapa_semillas_ayuda',
        semillasHtml(t, mapa)) +
      ocultosHtml(t, mapa) +
      '<p class="mapa-nota mapa-nota--fuentes">' +
      esc(t('mapa_fuentes')) + '</p></div>';
  }

  var api = {
    render: render,
    svgMapa: function (mapa, opciones) {
      return svgMapa((opciones && opciones.t) || tDef, mapa || {});
    },
    disposicion: disposicion,
    chipSemafor: function (semafor, opciones) {
      return chipSemafor((opciones && opciones.t) || tDef, semafor);
    },
    iconos: ICONOS
  };
  if (raiz) raiz.LDMapaUniverso = api;
  if (typeof module !== 'undefined' && module.exports) {
    module.exports = api;
  }
})(typeof window !== 'undefined' ? window : null);
