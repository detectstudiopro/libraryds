/* ══════════════════════════════════════════════════════════════════════════
   ESCRITOR — espacio de trabajo para escritores, integrado en LibraryDS.
   ──────────────────────────────────────────────────────────────────────────
   No es una aplicación aparte: usa el i18n, la sesión y el navegador de
   LibraryDS. Este módulo solo añade la sección «Escritor».

   Estados que siempre se distinguen (nunca se afirma un guardado que no ha
   ocurrido):  cargando · guardando · guardado · cambios pendientes · error.
   ══════════════════════════════════════════════════════════════════════════ */
(function () {
  'use strict';

  var $ = function (id) { return document.getElementById(id); };
  var T = function (c, v) {
    return (window.i18n && window.i18n.t) ? window.i18n.t(c, v) : c;
  };
  var esc = function (s) {
    return String(s === null || s === undefined ? '' : s)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  };

  /* ── estado del módulo ─────────────────────────────────────────────── */
  var E = {
    libro: null,          // libro actual (id)
    universo: 'libro',    // libro | manuscrito | asistente
    privado: false,
    categoria: {},        // categoría abierta por universo
    pendiente: 0,         // operaciones en vuelo
    datos: { universo: null, manuscrito: null }
  };

  /* Las cinco categorías del manuscrito y las seis del universo del libro son
     fijas: no se añaden más (requisito del producto). */
  var CATS_LIBRO = [
    /* Vista visual de l'univers (2026-12-23): icona pròpia de traç fi
       de mapa-universo.js; sense el mòdul, queda el text de la pestanya. */
    { id: 'mapa',
      icono: (window.LDMapaUniverso && window.LDMapaUniverso.iconos.mapa) || '',
      clave: 'esc_cat_mapa' },
    { id: 'personaje', icono: '👤', clave: 'esc_cat_personajes' },
    { id: 'lugar', icono: '📍', clave: 'esc_cat_lugares' },
    { id: 'objeto', icono: '🔹', clave: 'esc_cat_objetos' },
    { id: 'evento', icono: '🕰', clave: 'esc_cat_cronologia' },
    { id: 'relaciones', icono: '🔗', clave: 'esc_cat_relaciones' },
    { id: 'documentacion', icono: '📚', clave: 'esc_cat_documentacion' },
    { id: 'buscar', icono: '🔎', clave: 'esc_cat_buscar' }
  ];
  var CATS_MANUSCRITO = [
    { id: 'partes', icono: '📚', clave: 'esc_cat_partes' },
    { id: 'capitulos', icono: '📄', clave: 'esc_cat_capitulos' },
    { id: 'escritura', icono: '✍️', clave: 'esc_cat_escritura' },
    { id: 'notas', icono: '🗒', clave: 'esc_cat_notas' },
    { id: 'versiones', icono: '🕘', clave: 'esc_cat_versiones' }
  ];
  var CATS_ASISTENTE = [
    { id: 'consultas', icono: '💬', clave: 'esc_cat_consultas' },
    { id: 'continuidad', icono: '🧭', clave: 'esc_cat_continuidad' },
    { id: 'analisis', icono: '🔍', clave: 'esc_cat_analisis' },
    { id: 'herramientas', icono: '🧰', clave: 'esc_cat_herramientas' }
  ];

  /* Títulos de cada categoría de elementos: mapa EXPLÍCITO, no pluralizar
     a ojo («lugar» + «s» daría «lugars»; pasó en la primera versión y la
     prueba del frontal lo cazó). */
  var TITULOS_ELEMENTO = {
    personaje: 'esc_cat_personajes',
    lugar: 'esc_cat_lugares',
    objeto: 'esc_cat_objetos',
    evento: 'esc_cat_eventos'
  };

  /* ── Semàfor visual (2026-12-23): badge verd/taronja/vermell amb
     icona pròpia + etiqueta (frontend/semafor.js). Sense el mòdul,
     queda l'etiqueta de text: mai un color sol. ─────────────────── */
  function sem(nivel, extra) {
    if (window.LDSemafor) return window.LDSemafor.badge(nivel, extra);
    return esc(T('sem_' + nivel) + (extra ? ' · ' + extra : ''));
  }
  function semNivel(fn) {
    var args = Array.prototype.slice.call(arguments, 1);
    return window.LDSemafor ? window.LDSemafor[fn].apply(null, args) : 'alerta';
  }

  /* ── indicador de estado: semàfor + texto, nunca solo color ─────── */
  function estado(texto, tipo) {
    var p = $('esc-estado');
    if (!p) return;
    var nivel = (tipo === 'guardado' || tipo === 'ok') ? 'ok'
      : (tipo === 'error' ? 'error'
      : ((tipo === 'cargando' || tipo === 'guardando') ? 'alerta' : null));
    if (texto && nivel) p.innerHTML = sem(nivel, texto);
    else p.textContent = texto || '';
    p.className = 'esc-estado' + (tipo ? ' esc-estado--' + tipo : '');
  }
  function cargando(texto) { estado(texto || T('esc_estado_cargando'), 'cargando'); }
  function error(txt) { estado(txt, 'error'); }

  /* ── Panel de calidad «No AI Slop» (v3.21.0) ─────────────────────────────
     La nota honesta de mejoras REALES (v3.18.0) se conserva tal cual. Se
     añaden dos listas con lo que el backend ya calculó y etiquetó:
       · defectos: lo que se corrigió (fragmento original y resultado);
       · valoraciones: señales que pueden ser voz del autor. NUNCA se
         reescriben ni se presentan como errores: solo se muestran.
     Todo se pinta con textContent (nunca innerHTML): el texto viene de un
     motor IA. Si no hay nada que mostrar, no se añade nada. */
  // NOAISLOP-PANEL-INICIO (marca para pruebas_frontend sin jsdom)
  function separarHallazgos(calidad) {
    var lista = (calidad && calidad.hallazgos) || [];
    var vistos = {}, defectos = [], valoraciones = [];
    for (var i = 0; i < lista.length; i++) {
      var h = lista[i] || {};
      var antes = String(h.antes || '');
      var motivo = String(h.motivo || '');
      var clave = String(h.codigo || '') + '|' + antes;
      if (vistos[clave]) continue;              // sin duplicados
      if (!antes && !motivo) continue;          // sin estados vacíos
      vistos[clave] = 1;
      var item = { codigo: h.codigo || '', antes: antes,
                   despues: String(h.despues || ''), motivo: motivo,
                   tipo: h.tipo === 'valoracion' ? 'valoracion' : 'defecto' };
      if (item.tipo === 'valoracion') valoraciones.push(item);
      else defectos.push(item);
    }
    return { defectos: defectos, valoraciones: valoraciones };
  }
  function _calidadBloque(titulo, clase, items, conMotivo) {
    var div = document.createElement('div');
    div.className = 'esc-cal-bloque ' + clase;
    var t = document.createElement('strong');
    t.className = 'esc-cal-bloque-t';
    t.textContent = titulo;
    div.appendChild(t);
    var ul = document.createElement('ul');
    ul.className = 'esc-cal-lista';
    for (var i = 0; i < items.length; i++) {
      var li = document.createElement('li');
      if (conMotivo && items[i].motivo) {
        li.appendChild(document.createTextNode(items[i].motivo));
        if (items[i].antes) {
          li.appendChild(document.createTextNode(' «' + items[i].antes + '»'));
        }
      } else {
        li.appendChild(document.createTextNode(items[i].antes));
        if (items[i].despues && items[i].despues !== items[i].antes) {
          li.appendChild(document.createTextNode(' → ' + items[i].despues));
        }
      }
      ul.appendChild(li);
    }
    div.appendChild(ul);
    return div;
  }
  function notaCalidad(caja, calidad) {
    if (!caja) return;
    var vieja = caja.querySelector('.esc-ia-calidad');
    if (vieja) vieja.remove();
    if (!calidad || calidad.revisado !== true) return;
    var partes = separarHallazgos(calidad);
    // Sin mejoras y sin señales: no se añade nada (igual que en v3.18.0).
    if (!calidad.cambios && !partes.defectos.length
        && !partes.valoraciones.length) return;
    var p = document.createElement('p');
    p.className = 'esc-ia-calidad';
    if (calidad.cambios) {
      var b = document.createElement('strong');
      b.textContent = T('esc_calidad_titulo');
      p.appendChild(b);
      p.appendChild(document.createTextNode(
        ' ' + T('esc_calidad_nota', { n: calidad.cambios })));
    }
    if (partes.defectos.length) {
      p.appendChild(_calidadBloque(T('esc_calidad_defectos_titulo'),
                                   'esc-cal-defectos',
                                   partes.defectos, false));
    }
    if (partes.valoraciones.length) {
      p.appendChild(_calidadBloque(T('esc_calidad_valora_titulo'),
                                   'esc-cal-valoracion',
                                   partes.valoraciones, true));
    }
    caja.appendChild(p);
  }
  // NOAISLOP-PANEL-FIN

  /* ── peticiones al backend (reutiliza el api() de auth.js si existe) ── */
  function api(ruta, opciones) {
    if (typeof window.api === 'function') return window.api(ruta, opciones);
    opciones = opciones || {};
    opciones.headers = { 'Content-Type': 'application/json' };
    return fetch(ruta, opciones).then(function (r) {
      return r.json().catch(function () { return {}; })
        .then(function (j) { return { status: r.status, datos: j }; });
    });
  }

  /* ════════════════════════════════════════════════════════════════════
     CONTEXTO: el libro
     ════════════════════════════════════════════════════════════════════ */
  function pintarLibros(lista) {
    var caja = $('esc-libro');
    if (!caja) return;
    if (!lista.length) {
      caja.innerHTML =
        '<div class="esc-vacio">' +
        '<p>' + T('esc_sin_libro') + '</p>' +
        '<button id="esc-crear-libro" class="esc-btn">' + T('esc_crear_libro') + '</button>' +
        '</div>';
      $('esc-crear-libro').addEventListener('click', function () {
        pedirTitulo(T('esc_libro_titulo_preg'), function (t) {
          api('/api/escritor/libros', { method: 'POST',
              body: JSON.stringify({ titulo: t }) })
            .then(function (r) {
              if (!r.datos.ok) { error(r.datos.error); return; }
              /* Auditoría UI 2026-12-23: abrir el universo sin repintar
                 la cabecera dejaba «aún no tienes ningún libro» sobre el
                 libro recién creado. La lista era vacía: [libro] es la
                 lista completa. */
              abrirLibro(r.datos.libro);
              pintarLibros([r.datos.libro]);
            });
        });
      });
      $('esc-universos').hidden = true;
      return;
    }
    var opciones = lista.map(function (l) {
      return '<option value="' + esc(l.id) + '"' +
        (E.libro === l.id ? ' selected' : '') + '>' + esc(l.titulo) + '</option>';
    }).join('');
    caja.innerHTML =
      '<div class="esc-libro-fila">' +
      '<label class="esc-libro-lbl" for="esc-libro-sel">' + T('esc_libro_actual') + '</label>' +
      '<select id="esc-libro-sel" class="esc-libro-sel">' + opciones + '</select>' +
      '<button id="esc-libro-nuevo" class="esc-btn2">' + T('esc_crear_libro') + '</button>' +
      '<button id="esc-libro-renombrar" class="esc-btn2">' + T('esc_renombrar') + '</button>' +
      '<button id="esc-libro-borrar" class="esc-btn2 esc-btn2--peligro">' + T('esc_borrar') + '</button>' +
      '</div>';
    $('esc-libro-sel').addEventListener('change', function () {
      var l = lista.filter(function (x) { return x.id === this.value; })[0];
      if (l) abrirLibro(l);
    });
    $('esc-libro-nuevo').addEventListener('click', function () {
      pedirTitulo(T('esc_libro_titulo_preg'), function (t) {
        api('/api/escritor/libros', { method: 'POST',
            body: JSON.stringify({ titulo: t }) })
          .then(function (r) {
            if (!r.datos.ok) { error(r.datos.error); return; }
            cargar();
          });
      });
    });
    $('esc-libro-renombrar').addEventListener('click', function () {
      var l = lista.filter(function (x) { return x.id === E.libro; })[0];
      if (!l) return;
      pedirTitulo(T('esc_renombrar'), function (t) {
        api('/api/escritor/libros/' + l.id, { method: 'POST',
            body: JSON.stringify({ titulo: t }) }).then(cargar);
      }, l.titulo);
    });
    $('esc-libro-borrar').addEventListener('click', function () {
      var l = lista.filter(function (x) { return x.id === E.libro; })[0];
      if (!l) return;
      if (!confirm(T('esc_borrar_libro_confirmar') + '\n\n' + l.titulo)) return;
      api('/api/escritor/libros/' + l.id, { method: 'DELETE' })
        .then(function () { E.libro = null; cargar(); });
    });
    if (!E.libro && lista.length) abrirLibro(lista[0]);
    else if (E.libro) $('esc-universos').hidden = false;
  }

  function abrirLibro(libro) {
    /* Si hay texto sin guardar del libro anterior, se guarda antes de cambiar
       de contexto: cambiar de libro nunca puede perder escritura. */
    var abrir = function () {
      E.libro = libro ? libro.id : null;
      E.datos = { universo: null, manuscrito: null };
      editor = null;
      if ($('esc-universos')) $('esc-universos').hidden = !E.libro;
      if (E.libro) pintarUniverso();
    };
    if (editor && editor.pendiente) navegarSeguro(abrir);
    else abrir();
  }

  /* Diálogo mínimos (reutiliza el estilo de los avisos de LibraryDS). */
  function pedirTitulo(pregunta, alAceptar, valorInicial) {
    var viejo = $('esc-dialogo');
    if (viejo) viejo.remove();
    var caja = document.createElement('div');
    caja.id = 'esc-dialogo';
    caja.className = 'esc-dialogo';
    caja.innerHTML =
      '<div class="esc-dialogo-caja">' +
      '<p>' + esc(pregunta) + '</p>' +
      '<input id="esc-dialogo-in" maxlength="120" value="' +
      esc(valorInicial || '') + '">' +
      '<div class="esc-dialogo-fila">' +
      '<button id="esc-dialogo-ok" class="esc-btn">' + T('btn_aceptar') + '</button>' +
      '<button id="esc-dialogo-no" class="esc-btn2">' + T('btn_cancelar') + '</button>' +
      '</div></div>';
    document.body.appendChild(caja);
    var ok = function () {
      var v = $('esc-dialogo-in').value.trim();
      if (!v) return;
      caja.remove();
      alAceptar(v);
    };
    $('esc-dialogo-ok').addEventListener('click', ok);
    $('esc-dialogo-in').addEventListener('keydown', function (e) {
      if (e.key === 'Enter') ok();
    });
    $('esc-dialogo-no').addEventListener('click', function () { caja.remove(); });
    $('esc-dialogo-in').focus();
  }

  /* ════════════════════════════════════════════════════════════════════
     PROTECCIÓN DEL TEXTO: nada se pierde por cambiar de capítulo, de universo
     o de libro. Antes de cualquier navegación se vacía lo pendiente; si el
     guardado falla, el texto SIGUE en el editor y se avisa.
     ════════════════════════════════════════════════════════════════════ */
  var editor = null;      // {capitulo, libro, pendiente, guardando, ultimo}
  var _contador = 0;      // peticiones de guardado: la última gana

  function marcaEditor(texto, tipo) {
    var s = $('esc-ed-estado');
    if (!s) return;
    s.textContent = texto;
    s.className = 'esc-ed-estado esc-ed-estado--' + (tipo || '');
    editor.pendiente = (tipo === 'pendiente');
  }

  function vaciarEditor() {
    /* Devuelve una promesa: resuelta cuando no queda nada pendiente.
       Si falla, promueve el error para que el llamador pueda avisar. */
    if (!editor || !editor.pendiente || editor.guardando) {
      return Promise.resolve();
    }
    var cuerpo = $('esc-ed-texto') ? $('esc-ed-texto').value : editor.ultimo;
    var mio = ++_contador;
    editor.guardando = true;
    marcaEditor(T('esc_estado_guardando'), 'guardando');
    return api('/api/escritor/libros/' + editor.libro + '/capitulos/' +
               editor.capitulo, { method: 'POST',
                 body: JSON.stringify({ contenido: cuerpo }) })
      .then(function (r) {
        editor.guardando = false;
        if (mio !== _contador) return;            // hay una petición más nueva
        if (!r.datos.ok) {
          marcaEditor(r.datos.error || T('esc_error_guardar'), 'error');
          throw new Error('guardado');
        }
        editor.ultimo = cuerpo;
        marcaEditor(T('esc_estado_guardado'), 'guardado');
      })
      .catch(function (e) {
        editor.guardando = false;
        if (e && e.message === 'guardado') throw e;
        marcaEditor(T('esc_error_guardar'), 'error');
        throw new Error('guardado');
      });
  }

  /* Navegación segura: intenta vaciar y, si no puede, NO cambia de vista
     (el texto se queda en pantalla para que el usuario decida). */
  function navegarSeguro(accion) {
    return vaciarEditor().then(accion).catch(function () {
      error(T('esc_no_pierdes_texto'));
    });
  }

  /* ════════════════════════════════════════════════════════════════════
     LOS TRES UNIVERSOS
     ════════════════════════════════════════════════════════════════════ */
  function pintarUniverso() {
    if (!E.libro) return;
    /* Antes de repintar se protege el texto pendiente del editor. */
    navegarSeguro(function () { _pintarUniverso(); });
  }

  function _pintarUniverso() {
    var cont = $('esc-contenido');
    if (!cont) return;
    pintarAyuda();
    var cats = E.universo === 'libro' ? CATS_LIBRO
      : E.universo === 'manuscrito' ? CATS_MANUSCRITO : CATS_ASISTENTE;
    var html = '<nav class="esc-cats" aria-label="' + T('esc_categorias') + '">';
    cats.forEach(function (c) {
      html += '<button class="esc-cat' +
        (E.categoria[E.universo] === c.id || (!E.categoria[E.universo] && cats[0] === c)
          ? ' active' : '') + '" data-cat="' + c.id + '">' +
        '<span class="esc-cat-ico">' + c.icono + '</span>' +
        '<span>' + T(c.clave) + '</span></button>';
    });
    html += '</nav><div id="esc-cat-cuerpo" class="esc-cat-cuerpo"></div>';
    cont.innerHTML = html;
    cont.querySelectorAll('.esc-cat').forEach(function (b) {
      b.addEventListener('click', function () {
        E.categoria[E.universo] = b.getAttribute('data-cat');
        pintarUniverso();
      });
    });
    var actual = E.categoria[E.universo] || cats[0].id;
    var fn = E.universo === 'libro' ? vistaLibro
      : E.universo === 'manuscrito' ? vistaManuscrito : vistaAsistente;
    fn(actual);
  }

  /* Cambio de universo o de libro: primero se protege el texto pendiente. */
  function cambiarUniverso(clave) {
    if (E.universo === clave) return;
    E.universo = clave;
    navegarSeguro(pintarUniverso);
  }

  /* Ayuda contextual: una frase que explica el universo que está abierto
     (nada que ocultar: el usuario siempre sabe dónde está). */
  function pintarAyuda() {
    var caja = $('esc-ayuda');
    if (!caja) return;
    caja.textContent = T('esc_ayuda_' + E.universo);
  }

  /* ── Universo del libro ────────────────────────────────────────────── */
  function buscarEnLibro(q) {
    if (!E.libro) return;
    cargando(T('esc_estado_cargando'));
    api('/api/escritor/libros/' + E.libro + '/buscar?q=' + encodeURIComponent(q))
      .then(function (r) {
        if (r.status !== 200) { error(T('esc_error_cargar')); return; }
        pintarResultados(r.datos.resultado, q);
      });
  }

  function pintarResultados(res, q) {
    var caja = $('esc-cat-cuerpo');
    if (!caja) return;
    if (!res.total) {
      caja.innerHTML = '<p class="esc-vacio-txt">' + T('esc_buscar_nada', { q: q })
        + '</p>';
      return;
    }
    var h = '<p class="esc-buscar-resumen">' + T('esc_buscar_resumen',
      { n: res.total, q: q }) + '</p>';
    if (res.elementos.length) {
      h += '<h4>' + T('esc_res_universo') + '</h4><ul class="esc-lista">';
      res.elementos.forEach(function (e) {
        h += '<li class="esc-item"><b>' + esc(e.nombre) + '</b>' +
          ' <span class="esc-cuando">' + esc(e.tipo) + '</span>' +
          (e.fragmento ? '<p>' + esc(e.fragmento) + '</p>' : '') + '</li>';
      });
      h += '</ul>';
    }
    if (res.capitulos.length) {
      h += '<h4>' + T('esc_cat_capitulos') + '</h4><ul class="esc-lista">';
      res.capitulos.forEach(function (c) {
        h += '<li class="esc-item"><b>' + esc(c.titulo) + '</b>' +
          (c.fragmento ? '<p>' + esc(c.fragmento) + '</p>' : '') + '</li>';
      });
      h += '</ul>';
    }
    if (res.notas.length) {
      h += '<h4>' + T('esc_cat_notas') + '</h4><ul class="esc-lista">';
      res.notas.forEach(function (n) {
        h += '<li class="esc-item"><p>' + esc(n.texto) + '</p></li>';
      });
      h += '</ul>';
    }
    if (res.documentos.length) {
      h += '<h4>' + T('esc_cat_documentacion') + '</h4><ul class="esc-lista">';
      res.documentos.forEach(function (d) {
        h += '<li class="esc-item"><b>' + esc(d.original) + '</b></li>';
      });
      h += '</ul>';
    }
    caja.innerHTML = h;
    estado('');
  }

  /* ── Vista visual de l'univers (2026-12-23) ──────────────────────
     El mapa el construeix el backend des de les dades reals
     (mapa_universo.py) i el pinta frontend/mapa-universo.js.
     L'autor corregeix etiqueta, nota, semàfor i llavors; les seves
     edicions viuen a part i cap reanàlisi les toca. */
  function _mapaBuscar(clave) {
    var m = E.datos.mapa || {};
    var cols = [].concat(m.nodos || [], m.aristas || [], m.temas || [],
                         m.semillas || [], m.cronologia || []);
    return cols.filter(function (x) { return x.clave === clave; })[0] || {};
  }
  function _mapaGuardar(cambios, caja) {
    cargando(T('esc_estado_guardando'));
    api('/api/escritor/libros/' + E.libro + '/mapa-universo/ediciones', {
      method: 'POST', body: JSON.stringify(cambios)
    }).then(function (r) {
      if (r.status !== 200 || !r.datos.ok) {
        error(T('mapa_ed_error')); return;
      }
      E.datos.mapa = r.datos.mapa;
      _pintarMapa(caja);
      estado(T('mapa_ed_guardado'), 'guardado');
    }).catch(function () { error(T('mapa_ed_error')); });
  }
  function _mapaEditor(caja, clave, titulo) {
    var actual = _mapaBuscar(clave);
    var previo = $('esc-mapa-editor');
    if (previo) previo.remove();
    var sem = (actual.semafor && actual.semafor.manual)
      ? actual.semafor.nivel : '';
    var div = document.createElement('div');
    div.id = 'esc-mapa-editor';
    div.className = 'mapa-editor';
    div.innerHTML =
      '<h4>' + esc(T('mapa_editar_titulo', { titulo: titulo || '' })) + '</h4>' +
      '<label>' + esc(T('mapa_ed_etiqueta')) +
      '<input id="esc-mapa-etiqueta" maxlength="120" value="' +
      esc(actual.etiqueta && actual.etiqueta !== actual.nombre &&
          actual.etiqueta !== actual.tema && actual.etiqueta !== actual.titulo
        ? actual.etiqueta : '') + '"></label>' +
      '<label>' + esc(T('mapa_ed_nota')) +
      '<textarea id="esc-mapa-nota" rows="3" maxlength="1000">' +
      esc(actual.nota_autor || '') + '</textarea></label>' +
      '<label>' + esc(T('mapa_ed_semafor')) +
      '<select id="esc-mapa-semafor">' +
      '<option value="">' + esc(T('mapa_ed_semafor_auto')) + '</option>' +
      ['ok', 'alerta', 'error'].map(function (nivel) {
        return '<option value="' + nivel + '"' +
          (sem === nivel ? ' selected' : '') + '>' +
          esc(T('mapa_sem_' + nivel)) + '</option>';
      }).join('') + '</select></label>' +
      '<div class="mapa-editor-fila">' +
      '<label class="mapa-ed-ocultar"><input type="checkbox" ' +
      'id="esc-mapa-oculto"' + (actual.oculto ? ' checked' : '') + '> ' +
      esc(T('mapa_ed_ocultar')) + '</label>' +
      '<button type="button" id="esc-mapa-guardar" class="esc-btn">' +
      esc(T('btn_guardar')) + '</button>' +
      '<button type="button" id="esc-mapa-cancelar" class="esc-btn2">' +
      esc(T('btn_cancelar')) + '</button></div>';
    caja.insertBefore(div, caja.firstChild);
    div.scrollIntoView({ block: 'nearest' });
    $('esc-mapa-cancelar').addEventListener('click', function () {
      div.remove();
    });
    $('esc-mapa-guardar').addEventListener('click', function () {
      _mapaGuardar({
        clave: clave,
        etiqueta: $('esc-mapa-etiqueta').value.trim() || null,
        nota: $('esc-mapa-nota').value.trim() || null,
        semafor: $('esc-mapa-semafor').value || null,
        oculto: $('esc-mapa-oculto').checked
      }, caja);
    });
  }
  function _pintarMapa(caja) {
    if (!window.LDMapaUniverso) { error(T('esc_error_cargar')); return; }
    caja.innerHTML = window.LDMapaUniverso.render(E.datos.mapa, { t: T });
    caja.querySelectorAll('[data-mapa-editar]').forEach(function (b) {
      b.addEventListener('click', function () {
        _mapaEditor(caja, b.getAttribute('data-mapa-editar'),
                    b.getAttribute('data-mapa-titulo'));
      });
    });
    caja.querySelectorAll('[data-mapa-semilla]').forEach(function (b) {
      b.addEventListener('click', function () {
        _mapaGuardar({ clave: b.getAttribute('data-clave'),
          semilla: b.getAttribute('data-mapa-semilla') || null }, caja);
      });
    });
    caja.querySelectorAll('[data-mapa-restaurar]').forEach(function (b) {
      b.addEventListener('click', function () {
        _mapaGuardar({ clave: b.getAttribute('data-mapa-restaurar'),
          oculto: false }, caja);
      });
    });
  }
  function vistaMapa(caja) {
    cargando(T('esc_estado_cargando'));
    api('/api/escritor/libros/' + E.libro + '/mapa-universo')
      .then(function (r) {
        if (r.status !== 200 || !r.datos.ok) {
          error(T('esc_error_cargar'));
          caja.innerHTML = '<p class="esc-vacio-txt">' +
            esc(T('esc_error_cargar')) + '</p>';
          return;
        }
        E.datos.mapa = r.datos.mapa;
        _pintarMapa(caja);
        estado('');
      })
      .catch(function () { error(T('esc_error_cargar')); });
  }

  function vistaLibro(cat) {
    var caja = $('esc-cat-cuerpo');
    if (cat === 'mapa') { vistaMapa(caja); return; }
    if (cat === 'buscar') { vistaBuscar(caja); return; }
    if (cat === 'relaciones') { vistaRelaciones(caja); return; }
    if (cat === 'documentacion') { vistaDocumentacion(caja); return; }
    var tipo = cat;
    cargando(T('esc_estado_cargando'));
    api('/api/escritor/libros/' + E.libro + '/universo').then(function (r) {
      if (r.status !== 200) { error(T('esc_error_cargar')); return; }
      E.datos.universo = r.datos;
      var lista = (r.datos.tipos && r.datos.tipos[tipo]) || [];
      var h = '<div class="esc-lista-cabeza"><h3>' +
        T(TITULOS_ELEMENTO[cat] || cat) +
        '</h3><button id="esc-nuevo" class="esc-btn">' + T('esc_nuevo') + '</button></div>';
      if (!lista.length) {
        h += '<p class="esc-vacio-txt">' + T('esc_vacio_' + cat) + '</p>';
      } else {
        h += '<ul class="esc-lista">';
        lista.forEach(function (e) {
          h += '<li class="esc-item" data-id="' + esc(e.id) + '">' +
            '<b>' + esc(e.nombre) + '</b>' +
            (cat === 'evento' && e.cuando
              ? ' <span class="esc-cuando">' + esc(e.cuando) + '</span>' : '') +
            '<p>' + esc(e.descripcion) + '</p>' +
            (e.notas ? '<p class="esc-notas">' + esc(e.notas) + '</p>' : '') +
            '<span class="esc-item-acciones">' +
            '<button class="esc-mini" data-ed="' + esc(e.id) + '">' + T('esc_editar') + '</button>' +
            '<button class="esc-mini esc-mini--peligro" data-bo="' + esc(e.id) + '">' +
            T('esc_eliminar') + '</button></span></li>';
        });
        h += '</ul>';
      }
      caja.innerHTML = h;
      estado('');
      var nuevo = $('esc-nuevo');
      if (nuevo) nuevo.addEventListener('click', function () {
        formularioElemento(tipo, null, function () { vistaLibro(cat); });
      });
      caja.querySelectorAll('[data-ed]').forEach(function (b) {
        b.addEventListener('click', function () {
          var el = lista.filter(function (x) {
            return x.id === b.getAttribute('data-ed'); })[0];
          formularioElemento(tipo, el, function () { vistaLibro(cat); });
        });
      });
      caja.querySelectorAll('[data-bo]').forEach(function (b) {
        b.addEventListener('click', function () {
          var el = lista.filter(function (x) {
            return x.id === b.getAttribute('data-bo'); })[0];
          if (!confirm(T('esc_eliminar_confirmar') + '\n\n' + el.nombre)) return;
          api('/api/escritor/libros/' + E.libro + '/elementos/' + el.id,
              { method: 'DELETE' }).then(function () { vistaLibro(cat); });
        });
      });
    });
  }

  function vistaBuscar(caja) {
    caja.innerHTML =
      '<div class="esc-buscador">' +
      '<label class="esc-buscador-lbl" for="esc-buscar-q">' + T('esc_buscar_en') +
      '</label>' +
      '<div class="esc-buscador-fila">' +
      '<input id="esc-buscar-q" type="search" maxlength="80" ' +
      'placeholder="' + T('esc_buscar_ph') + '">' +
      '<button id="esc-buscar-ir" class="esc-btn">' + T('esc_buscar') + '</button>' +
      '</div>' +
      '<p class="esc-buscador-nota">' + T('esc_buscar_nota') + '</p>' +
      '</div>' +
      '<div id="esc-buscar-res"></div>';
    var ir = function () {
      var q = $('esc-buscar-q').value.trim();
      if (!q) return;
      buscarEnLibro(q);
    };
    $('esc-buscar-ir').addEventListener('click', ir);
    $('esc-buscar-q').addEventListener('keydown', function (e) {
      if (e.key === 'Enter') ir();
    });
    $('esc-buscar-q').focus();
  }

  function formularioElemento(tipo, elemento, alGuardar) {
    var caja = $('esc-cat-cuerpo');
    var e = elemento || { nombre: '', descripcion: '', notas: '', cuando: '' };
    var h = '<h3>' + (elemento ? T('esc_editar') : T('esc_nuevo')) + ' · ' +
      T(TITULOS_ELEMENTO[tipo] || tipo) + '</h3>' +
      '<div class="esc-form">' +
      '<label>' + T('esc_campo_nombre') +
      '<input id="esc-f-nombre" maxlength="120" value="' + esc(e.nombre) + '"></label>' +
      (tipo === 'evento'
        ? '<label>' + T('esc_campo_cuando') +
          '<input id="esc-f-cuando" maxlength="120" value="' + esc(e.cuando) + '"></label>' +
          '<label>' + T('esc_campo_posicion') +
          '<input id="esc-f-t" type="number" inputmode="numeric" maxlength="9" ' +
          'value="' + (e.t === null || e.t === undefined ? '' : e.t) + '" ' +
          'placeholder="0"></label>' +
          '<p class="esc-ayuda">' + T('esc_posicion_ayuda') + '</p>'
        : '') +
      '<label>' + T('esc_campo_descripcion') +
      '<textarea id="esc-f-desc" rows="5">' + esc(e.descripcion) + '</textarea></label>' +
      '<label>' + T('esc_campo_notas') +
      '<textarea id="esc-f-notas" rows="4">' + esc(e.notas) + '</textarea></label>' +
      /* Biblia del libro: campos estructurado del tipo (v3.19.0). El mismo
         espejo de `backend/fichas.py`; el backend valida y recorta. */
      camposFicha(tipo, e.ficha || {}) +
      '<div class="esc-form-fila">' +
      '<button id="esc-f-guardar" class="esc-btn">' + T('btn_guardar') + '</button>' +
      '<button id="esc-f-cancelar" class="esc-btn2">' + T('btn_cancelar') + '</button>' +
      '</div><p id="esc-f-msg" class="esc-form-msg"></p></div>';
    caja.innerHTML = h;
    $('esc-f-cancelar').addEventListener('click', alGuardar);
    $('esc-f-guardar').addEventListener('click', function () {
      var cuerpo = { tipo: tipo,
                     nombre: $('esc-f-nombre').value,
                     descripcion: $('esc-f-desc').value,
                     notas: $('esc-f-notas').value };
      if (tipo === 'evento') {
        cuerpo.cuando = $('esc-f-cuando').value;
        cuerpo.t = $('esc-f-t').value === '' ? null : $('esc-f-t').value;
      }
      cuerpo.ficha = leerFicha(tipo);
      var yo = this;
      yo.disabled = true;                    // evita el doble envío
      estado(T('esc_estado_guardando'), 'guardando');
      var ruta = '/api/escritor/libros/' + E.libro + '/elementos';
      if (elemento) ruta += '/' + elemento.id;
      api(ruta, { method: 'POST', body: JSON.stringify(cuerpo) })
        .then(function (r) {
          yo.disabled = false;
          if (!r.datos.ok) {
            estado(r.datos.error || T('esc_error_guardar'), 'error');
            return;
          }
          estado(T('esc_estado_guardado'), 'guardado');
          alGuardar();
        })
        .catch(function () {
          yo.disabled = false;
          estado(T('esc_error_guardar'), 'error');
        });
    });
    $('esc-f-nombre').focus();
  }

  /* Campos de la biblia del libro (espejo de `backend/fichas.py`). */
  var FICHAS_CAMPOS = {
    personaje: ['rasgos', 'personalidad', 'motivaciones', 'objetivos',
                'evolucion', 'primera_aparicion'],
    lugar: ['rasgos', 'historia', 'relevancia'],
    objeto: ['rasgos', 'historia', 'relevancia'],
    evento: ['detalle', 'consecuencias'],
    documentacion: ['resumen', 'detalle']
  };

  function camposFicha(tipo, ficha) {
    var campos = FICHAS_CAMPOS[tipo] || [];
    if (!campos.length) return '';
    var h = '<fieldset class="esc-ficha"><legend>' +
      T('esc_ficha_titulo') + '</legend>';
    campos.forEach(function (c) {
      h += '<label>' + T('esc_ficha_' + c) +
        '<textarea id="esc-ff-' + c + '" rows="2" maxlength="2000">' +
        esc(ficha[c] || '') + '</textarea></label>';
    });
    return h + '</fieldset>';
  }

  function leerFicha(tipo) {
    var campos = FICHAS_CAMPOS[tipo] || [];
    var f = {};
    campos.forEach(function (c) {
      var el = $('esc-ff-' + c);
      if (el && el.value.trim()) f[c] = el.value.trim();
    });
    return f;
  }

  function vistaRelaciones(caja) {
    cargando(T('esc_estado_cargando'));
    api('/api/escritor/libros/' + E.libro + '/universo').then(function (r) {
      if (r.status !== 200) { error(T('esc_error_cargar')); return; }
      E.datos.universo = r.datos;
      var todos = [];
      Object.keys(r.datos.tipos || {}).forEach(function (t) {
        (r.datos.tipos[t] || []).forEach(function (e) { todos.push(e); });
      });
      var nombre = {};
      todos.forEach(function (e) { nombre[e.id] = e.nombre; });
      var rel = r.datos.relaciones || [];
      var h = '<div class="esc-lista-cabeza"><h3>' + T('esc_cat_relaciones') +
        '</h3><button id="esc-nuevo" class="esc-btn">' + T('esc_nuevo') + '</button></div>';
      if (!rel.length) {
        h += '<p class="esc-vacio-txt">' + T('esc_vacio_relaciones') + '</p>';
      } else {
        h += '<ul class="esc-lista">';
        rel.forEach(function (x) {
          h += '<li class="esc-item"><b>' + esc(nombre[x.origen] || '?') +
            '</b> ' + T('esc_relacion_con') + ' <b>' +
            esc(nombre[x.destino] || '?') + '</b>' +
            (x.tipo ? ' <span class="esc-cuando">' + esc(x.tipo) + '</span>' : '') +
            (x.nota ? '<p>' + esc(x.nota) + '</p>' : '') +
            '<span class="esc-item-acciones">' +
            '<button class="esc-mini" data-re="' + esc(x.id) + '">' +
            T('esc_editar') + '</button>' +
            '<button class="esc-mini esc-mini--peligro" data-rb="' + esc(x.id) + '">' +
            T('esc_eliminar') + '</button></span></li>';
        });
        h += '</ul>';
      }
      caja.innerHTML = h;
      estado('');
      $('esc-nuevo').addEventListener('click', function () {
        if (todos.length < 2) {
          estado(T('esc_relacion_minimo'), 'error');
          return;
        }
        var ops = todos.map(function (e) {
          return '<option value="' + esc(e.id) + '">' + esc(e.nombre) + '</option>';
        }).join('');
        caja.innerHTML = '<h3>' + T('esc_nueva_relacion') + '</h3><div class="esc-form">' +
          '<label>' + T('esc_relacion_origen') +
          '<select id="esc-r-a">' + ops + '</select></label>' +
          '<label>' + T('esc_relacion_destino') +
          '<select id="esc-r-b">' + ops + '</select></label>' +
          '<label>' + T('esc_relacion_tipo') +
          '<input id="esc-r-t" maxlength="120"></label>' +
          '<div class="esc-form-fila">' +
          '<button id="esc-r-ok" class="esc-btn">' + T('btn_guardar') + '</button>' +
          '<button id="esc-r-no" class="esc-btn2">' + T('btn_cancelar') + '</button></div>' +
          '<p id="esc-r-msg" class="esc-form-msg"></p></div>';
        $('esc-r-no').addEventListener('click', function () { vistaRelaciones(caja); });
        $('esc-r-ok').addEventListener('click', function () {
          api('/api/escritor/libros/' + E.libro + '/relaciones',
              { method: 'POST', body: JSON.stringify({
                  origen: $('esc-r-a').value, destino: $('esc-r-b').value,
                  tipo: $('esc-r-t').value }) })
            .then(function (r) {
              if (!r.datos.ok) { $('esc-r-msg').textContent = r.datos.error; return; }
              vistaRelaciones(caja);
            });
        });
      });
      function editarRelacion(rid) {
        var rel = rel.filter(function (x) { return x.id === rid; })[0];
        if (!rel) return;
        var ops = todos.map(function (e) {
          return '<option value="' + esc(e.id) + '"' +
            (e.id === rel.origen ? ' selected' : '') + '>' + esc(e.nombre) + '</option>';
        }).join('');
        var ops2 = todos.map(function (e) {
          return '<option value="' + esc(e.id) + '"' +
            (e.id === rel.destino ? ' selected' : '') + '>' + esc(e.nombre) + '</option>';
        }).join('');
        caja.innerHTML = '<h3>' + T('esc_editar_relacion') + '</h3><div class="esc-form">' +
          '<label>' + T('esc_relacion_origen') +
          '<select id="esc-e-a">' + ops + '</select></label>' +
          '<label>' + T('esc_relacion_destino') +
          '<select id="esc-e-b">' + ops2 + '</select></label>' +
          '<label>' + T('esc_relacion_tipo') +
          '<input id="esc-e-t" maxlength="120" value="' + esc(rel.tipo) + '"></label>' +
          '<label>' + T('esc_campo_notas') +
          '<textarea id="esc-e-n" rows="3">' + esc(rel.nota) + '</textarea></label>' +
          '<div class="esc-form-fila">' +
          '<button id="esc-e-ok" class="esc-btn">' + T('btn_guardar') + '</button>' +
          '<button id="esc-e-no" class="esc-btn2">' + T('btn_cancelar') + '</button></div>' +
          '<p id="esc-e-msg" class="esc-form-msg"></p></div>';
        $('esc-e-no').addEventListener('click', function () { vistaRelaciones(caja); });
        $('esc-e-ok').addEventListener('click', function () {
          api('/api/escritor/libros/' + E.libro + '/relaciones/' + rid,
              { method: 'POST', body: JSON.stringify({
                  origen: $('esc-e-a').value, destino: $('esc-e-b').value,
                  tipo: $('esc-e-t').value, nota: $('esc-e-n').value }) })
            .then(function (r) {
              if (!r.datos.ok) {
                $('esc-e-msg').textContent = r.datos.error;
                return;
              }
              vistaRelaciones(caja);
            });
        });
      }
      caja.querySelectorAll('[data-re]').forEach(function (b) {
        b.addEventListener('click', function () {
          editarRelacion(b.getAttribute('data-re'));
        });
      });
      caja.querySelectorAll('[data-rb]').forEach(function (b) {
        b.addEventListener('click', function () {
          api('/api/escritor/libros/' + E.libro + '/relaciones/' +
              b.getAttribute('data-rb'), { method: 'DELETE' })
            .then(function () { vistaRelaciones(caja); });
        });
      });
    });
  }

  /* Documentación: usa el almacén de documentos de LibraryDS. */
  var _docElementos = null;
  function vistaDocumentacion(caja) {
    cargando(T('esc_estado_cargando'));
    Promise.all([
      api('/api/escritor/libros/' + E.libro + '/documentos'),
      api('/api/escritor/libros/' + E.libro + '/universo')
    ]).then(function (rs) {
      if (rs[0].status !== 200 || rs[1].status !== 200) {
        error(T('esc_error_cargar'));
        return;
      }
      var docs = rs[0].datos.documentos || [];
      _docElementos = [];
      Object.keys(rs[1].datos.tipos || {}).forEach(function (t) {
        (rs[1].datos.tipos[t] || []).forEach(function (e) {
          _docElementos.push(e);
        });
      });
      var h = '<div class="esc-lista-cabeza"><h3>' + T('esc_cat_documentacion') +
        '</h3><button id="esc-doc-subir" class="esc-btn">' + T('esc_doc_subir') +
        '</button></div>';
      h += '<p class="esc-ayuda">' + T('esc_doc_ayuda') + '</p>';
      if (!docs.length) {
        h += '<p class="esc-vacio-txt">' + T('esc_doc_vacio') + '</p>';
      } else {
        h += '<ul class="esc-lista">';
        docs.forEach(function (d) {
          var el = _docElementos.filter(function (e) {
            return e.id === d.elemento; })[0];
          h += '<li class="esc-item"><b>' + esc(d.original) + '</b>' +
            ' <span class="esc-cuando">' + Math.max(1, Math.round(d.bytes / 1024)) +
            ' KB' +
            (el ? ' · ' + esc(el.nombre) : '') + '</span>' +
            '<span class="esc-item-acciones">' +
            '<a class="esc-mini" href="/api/escritor/libros/' + esc(E.libro) +
            '/documentos/' + esc(d.id) + '/descargar">' + T('esc_doc_descargar') +
            '</a>' +
            '<button class="esc-mini" data-dcas="' + esc(d.id) + '">' +
            T('esc_doc_asociar') + '</button>' +
            '<button class="esc-mini esc-mini--peligro" data-dcel="' + esc(d.id) + '">' +
            T('esc_eliminar') + '</button></span></li>';
        });
        h += '</ul>';
      }
      caja.innerHTML = h;
      estado('');
      $('esc-doc-subir').addEventListener('click', formularioSubir);
      caja.querySelectorAll('[data-dcas]').forEach(function (b) {
        b.addEventListener('click', function () {
          formularioAsociar(b.getAttribute('data-dcas'));
        });
      });
      caja.querySelectorAll('[data-dcel]').forEach(function (b) {
        b.addEventListener('click', function () {
          if (!confirm(T('esc_eliminar_confirmar'))) return;
          api('/api/escritor/libros/' + E.libro + '/documentos/' +
              b.getAttribute('data-dcel'), { method: 'DELETE' })
            .then(function () { vistaDocumentacion(caja); });
        });
      });
    });
  }

  function formularioSubir() {
    var caja = $('esc-cat-cuerpo');
    var ops = (_docElementos || []).map(function (e) {
      return '<option value="' + esc(e.id) + '">' + esc(e.nombre) + '</option>';
    }).join('');
    caja.innerHTML = '<h3>' + T('esc_doc_subir') + '</h3><div class="esc-form">' +
      '<label>' + T('esc_doc_archivo') +
      '<input id="esc-d-file" type="file"></label>' +
      '<label>' + T('esc_doc_asociar_a') +
      '<select id="esc-d-el"><option value="">' + T('esc_doc_sin_asociar') +
      '</option>' + ops + '</select></label>' +
      '<div class="esc-form-fila">' +
      '<button id="esc-d-ok" class="esc-btn">' + T('btn_guardar') + '</button>' +
      '<button id="esc-d-no" class="esc-btn2">' + T('btn_cancelar') + '</button></div>' +
      '<p id="esc-d-msg" class="esc-form-msg"></p></div>';
    $('esc-d-no').addEventListener('click', function () { vistaDocumentacion(caja); });
    $('esc-d-ok').addEventListener('click', function () {
      var f = $('esc-d-file').files && $('esc-d-file').files[0];
      if (!f) { $('esc-d-msg').textContent = T('esc_doc_falta'); return; }
      var fd = new FormData();
      fd.append('archivo', f);
      var el = $('esc-d-el').value;
      if (el) fd.append('elemento', el);
      var yo = this;
      yo.disabled = true;
      estado(T('esc_estado_guardando'), 'guardando');
      fetch('/api/escritor/libros/' + E.libro + '/documentos',
                    { method: 'POST', body: fd })
        .then(function (r) { return r.json(); })
        .then(function (d) {
          yo.disabled = false;
          if (!d.ok) {
            estado(d.error || T('esc_error_guardar'), 'error');
            return;
          }
          estado(T('esc_estado_guardado'), 'guardado');
          vistaDocumentacion(caja);
        })
        .catch(function () {
          yo.disabled = false;
          estado(T('esc_error_guardar'), 'error');
        });
    });
  }

  function formularioAsociar(docId) {
    var caja = $('esc-cat-cuerpo');
    var ops = (_docElementos || []).map(function (e) {
      return '<option value="' + esc(e.id) + '">' + esc(e.nombre) + '</option>';
    }).join('');
    caja.innerHTML = '<h3>' + T('esc_doc_asociar') + '</h3><div class="esc-form">' +
      '<label>' + T('esc_doc_asociar_a') +
      '<select id="esc-a-el"><option value="">' + T('esc_doc_sin_asociar') +
      '</option>' + ops + '</select></label>' +
      '<div class="esc-form-fila">' +
      '<button id="esc-a-ok" class="esc-btn">' + T('btn_guardar') + '</button>' +
      '<button id="esc-a-no" class="esc-btn2">' + T('btn_cancelar') + '</button></div></div>';
    $('esc-a-no').addEventListener('click', function () { vistaDocumentacion(caja); });
    $('esc-a-ok').addEventListener('click', function () {
      api('/api/escritor/libros/' + E.libro + '/documentos/' + docId,
          { method: 'POST',
            body: JSON.stringify({ elemento: $('esc-a-el').value }) })
        .then(function () { vistaDocumentacion(caja); });
    });
  }

  /* ── Universo Manuscrito ──────────────────────────────────────────── */
  function vistaManuscrito(cat) {
    var caja = $('esc-cat-cuerpo');
    cargando(T('esc_estado_cargando'));
    api('/api/escritor/libros/' + E.libro + '/manuscrito').then(function (r) {
      if (r.status !== 200) { error(T('esc_error_cargar')); return; }
      E.datos.manuscrito = r.datos;
      estado('');
      if (cat === 'partes') vistaPartes(caja, r.datos);
      else if (cat === 'capitulos') vistaCapitulos(caja, r.datos);
      else if (cat === 'escritura') vistaEscritura(caja, r.datos);
      else if (cat === 'notas') vistaNotas(caja, r.datos);
      else vistaVersiones(caja, r.datos);
    });
  }

  function nombreParte(partes, id) {
    var p = partes.filter(function (x) { return x.id === id; })[0];
    return p ? p.titulo : '';
  }

  function vistaPartes(caja, d) {
    var h = '<div class="esc-lista-cabeza"><h3>' + T('esc_cat_partes') +
      '</h3><button id="esc-nuevo" class="esc-btn">' + T('esc_nuevo') + '</button></div>';
    if (!d.partes.length) {
      h += '<p class="esc-vacio-txt">' + T('esc_vacio_partes') + '</p>';
    } else {
      h += '<ul class="esc-lista">';
      d.partes.forEach(function (p) {
        var n = d.capitulos.filter(function (c) { return c.parte === p.id; }).length;
        h += '<li class="esc-item"><b>' + esc(p.titulo) + '</b>' +
          ' <span class="esc-cuando">' + n + ' ' + T('esc_capitulos_min') + '</span>' +
          '<span class="esc-item-acciones">' +
          '<button class="esc-mini" data-pup="' + esc(p.id) + '">' + T('esc_subir') + '</button>' +
          '<button class="esc-mini" data-pdn="' + esc(p.id) + '">' + T('esc_bajar') + '</button>' +
          '<button class="esc-mini" data-pe="' + esc(p.id) + '">' + T('esc_editar') + '</button>' +
          '<button class="esc-mini esc-mini--peligro" data-pb="' + esc(p.id) + '">' +
          T('esc_eliminar') + '</button></span></li>';
      });
      h += '</ul>';
    }
    caja.innerHTML = h;
    $('esc-nuevo').addEventListener('click', function () {
      pedirTitulo(T('esc_parte_titulo_preg'), function (t) {
        api('/api/escritor/libros/' + E.libro + '/partes',
            { method: 'POST', body: JSON.stringify({ titulo: t }) })
          .then(function () { vistaManuscrito('partes'); });
      });
    });
    caja.querySelectorAll('[data-pe]').forEach(function (b) {
      b.addEventListener('click', function () {
        var p = d.partes.filter(function (x) {
          return x.id === b.getAttribute('data-pe'); })[0];
        pedirTitulo(T('esc_renombrar'), function (t) {
          api('/api/escritor/libros/' + E.libro + '/partes/' + p.id,
              { method: 'POST', body: JSON.stringify({ titulo: t }) })
            .then(function () { vistaManuscrito('partes'); });
        }, p.titulo);
      });
    });
    function moverParte(pid, delta) {
      var ids = d.partes.map(function (x) { return x.id; });
      var i = ids.indexOf(pid);
      var j = i + delta;
      if (i < 0 || j < 0 || j >= ids.length) return;
      ids.splice(j, 0, ids.splice(i, 1)[0]);
      api('/api/escritor/libros/' + E.libro + '/orden-partes',
          { method: 'POST', body: JSON.stringify({ ids: ids }) })
        .then(function () { vistaManuscrito('partes'); });
    }
    caja.querySelectorAll('[data-pup]').forEach(function (b) {
      b.addEventListener('click', function () { moverParte(b.getAttribute('data-pup'), -1); });
    });
    caja.querySelectorAll('[data-pdn]').forEach(function (b) {
      b.addEventListener('click', function () { moverParte(b.getAttribute('data-pdn'), 1); });
    });
    caja.querySelectorAll('[data-pb]').forEach(function (b) {
      b.addEventListener('click', function () {
        var p = d.partes.filter(function (x) {
          return x.id === b.getAttribute('data-pb'); })[0];
        var n = d.capitulos.filter(function (c) { return c.parte === p.id; }).length;
        var msg = T('esc_borrar_parte_confirmar');
        if (n) msg += '\n\n' + T('esc_parte_con_capitulos', { n: n });
        if (!confirm(msg + '\n\n' + p.titulo)) return;
        api('/api/escritor/libros/' + E.libro + '/partes/' + p.id,
            { method: 'DELETE' }).then(function () { vistaManuscrito('partes'); });
      });
    });
  }

  function vistaCapitulos(caja, d) {
    var h = '<div class="esc-lista-cabeza"><h3>' + T('esc_cat_capitulos') +
      '</h3><button id="esc-nuevo" class="esc-btn">' + T('esc_nuevo') + '</button></div>';
    if (!d.capitulos.length) {
      h += '<p class="esc-vacio-txt">' + T('esc_vacio_capitulos') + '</p>';
    } else {
      h += '<ul class="esc-lista">';
      d.capitulos.forEach(function (c) {
        var palabras = (c.contenido || '').trim().split(/\s+/)
          .filter(Boolean).length;
        h += '<li class="esc-item"><b>' + esc(c.titulo) + '</b>' +
          (c.parte ? ' <span class="esc-cuando">' +
                     esc(nombreParte(d.partes, c.parte)) + '</span>' : '') +
          ' <span class="esc-cuando">' + palabras + ' ' + T('esc_palabras') + '</span>' +
          '<span class="esc-item-acciones">' +
          '<button class="esc-mini" data-ce="' + esc(c.id) + '">' + T('esc_abrir') + '</button>' +
          '<button class="esc-mini esc-mini--peligro" data-cb="' + esc(c.id) + '">' +
          T('esc_eliminar') + '</button></span></li>';
      });
      h += '</ul>';
    }
    caja.innerHTML = h;
    $('esc-nuevo').addEventListener('click', function () {
      var partes = d.partes.map(function (p) {
        return '<option value="' + esc(p.id) + '">' + esc(p.titulo) + '</option>';
      }).join('');
      caja.innerHTML = '<h3>' + T('esc_nuevo_capitulo') + '</h3><div class="esc-form">' +
        '<label>' + T('esc_campo_titulo') +
        '<input id="esc-c-t" maxlength="120"></label>' +
        '<label>' + T('esc_campo_parte') +
        '<select id="esc-c-p"><option value="">' + T('esc_sin_parte') +
        '</option>' + partes + '</select></label>' +
        '<div class="esc-form-fila">' +
        '<button id="esc-c-ok" class="esc-btn">' + T('btn_guardar') + '</button>' +
        '<button id="esc-c-no" class="esc-btn2">' + T('btn_cancelar') + '</button></div>' +
        '<p id="esc-c-msg" class="esc-form-msg"></p></div>';
      $('esc-c-no').addEventListener('click', function () { vistaManuscrito('capitulos'); });
      $('esc-c-ok').addEventListener('click', function () {
        api('/api/escritor/libros/' + E.libro + '/capitulos',
            { method: 'POST', body: JSON.stringify({
                titulo: $('esc-c-t').value, parte: $('esc-c-p').value || null }) })
          .then(function (r) {
            if (!r.datos.ok) { $('esc-c-msg').textContent = r.datos.error; return; }
            vistaManuscrito('capitulos');
          });
      });
    });
    caja.querySelectorAll('[data-ce]').forEach(function (b) {
      b.addEventListener('click', function () {
        E.capituloActual = b.getAttribute('data-ce');
        E.categoria.manuscrito = 'escritura';
        vistaManuscrito('escritura');
      });
    });
    caja.querySelectorAll('[data-cb]').forEach(function (b) {
      b.addEventListener('click', function () {
        var c = d.capitulos.filter(function (x) {
          return x.id === b.getAttribute('data-cb'); })[0];
        if (!confirm(T('esc_borrar_capitulo_confirmar') + '\n\n' + c.titulo)) return;
        api('/api/escritor/libros/' + E.libro + '/capitulos/' + c.id,
            { method: 'DELETE' }).then(function () { vistaManuscrito('capitulos'); });
      });
    });
  }

  /* Escritura: editor amplio con autoguardado y estado visible.
     - Autoguardado con espera breve tras la última modificación.
     - Manual: mismo endpoint, confirma solo con respuesta real.
     - En error, el texto NO se borra ni se marca como guardado. */
  function vistaEscritura(caja, d) {
    if (!d.capitulos.length) {
      caja.innerHTML = '<p class="esc-vacio-txt">' + T('esc_vacio_capitulos') + '</p>' +
        '<button id="esc-ir-cap" class="esc-btn">' + T('esc_crear_capitulo') + '</button>';
      $('esc-ir-cap').addEventListener('click', function () {
        E.categoria.manuscrito = 'capitulos';
        vistaManuscrito('capitulos');
      });
      return;
    }
    var actual = d.capitulos.filter(function (c) {
      return c.id === E.capituloActual; })[0] || d.capitulos[0];
    E.capituloActual = actual.id;
    var ops = d.capitulos.map(function (c) {
      return '<option value="' + esc(c.id) + '"' +
        (c.id === actual.id ? ' selected' : '') + '>' + esc(c.titulo) + '</option>';
    }).join('');
    var ESTADOS_CAP = ['pendiente', 'en_desarrollo', 'revisado',
                       'terminado'];
    caja.innerHTML =
      '<div class="esc-editor">' +
      '<div class="esc-editor-cabeza">' +
      '<label class="esc-editor-cap" for="esc-ed-sel">' + T('esc_capitulo') + '</label>' +
      '<select id="esc-ed-sel" class="esc-editor-sel">' + ops + '</select>' +
      '<button id="esc-ed-guardar" class="esc-btn">' + T('btn_guardar') + '</button>' +
      '<button id="esc-ed-version" class="esc-btn2">' + T('esc_guardar_version') + '</button>' +
      '<span id="esc-ed-estado" class="esc-ed-estado"></span>' +
      '</div>' +
      '<textarea id="esc-ed-texto" class="esc-ed-texto" spellcheck="true"' +
      ' aria-label="' + T('esc_cat_escritura') + '">' +
      esc(actual.contenido || '') + '</textarea>' +
      '</div>' +
      /* Planificación (v3.19.0): estado del capítulo y escenas asociadas a
         personajes, lugares y acontecimientos. Se guarda con el capítulo. */
      '<div class="esc-plan">' +
      '<label class="esc-editor-cap" for="esc-ed-st">' + T('esc_estado_titulo') +
      '</label><select id="esc-ed-st" class="esc-editor-sel">' +
      ESTADOS_CAP.map(function (e) {
        return '<option value="' + e + '"' +
          ((actual.estado || 'pendiente') === e ? ' selected' : '') + '>' +
          T('esc_estado_' + e) + '</option>';
      }).join('') + '</select>' +
      '<div class="esc-escenas" id="esc-escenas"></div>' +
      '<button id="esc-esc-add" class="esc-btn2">' + T('esc_escena_add') + '</button>' +
      '</div>';
    var txt = $('esc-ed-texto'), sel = $('esc-ed-sel');
    var _auto = null;
    editor = { capitulo: actual.id, libro: E.libro, pendiente: false,
               guardando: false, ultimo: actual.contenido || '' };
    marcaEditor(T('esc_estado_guardado'), 'guardado');

    function guardar(manual) {
      var cuerpo = txt.value;
      var mio = ++_contador;
      if (manual) {
        marcaEditor(T('esc_estado_guardando'), 'guardando');
        $('esc-ed-guardar').disabled = true;
      }
      api('/api/escritor/libros/' + E.libro + '/capitulos/' + E.capituloActual,
          { method: 'POST', body: JSON.stringify({ contenido: cuerpo }) })
        .then(function (r) {
          if (manual) $('esc-ed-guardar').disabled = false;
          if (mio !== _contador) return;      // hay una petición más nueva
          if (!r.datos.ok) {
            marcaEditor(r.datos.error || T('esc_error_guardar'), 'error');
            return;
          }
          editor.ultimo = cuerpo;
          marcaEditor(T('esc_estado_guardado'), 'guardado');
          var cap = E.datos.manuscrito.capitulos.filter(function (c) {
            return c.id === E.capituloActual; })[0];
          if (cap) cap.contenido = cuerpo;    // no recargar: no perder el foco
        })
        .catch(function () {
          if (manual) $('esc-ed-guardar').disabled = false;
          marcaEditor(T('esc_error_guardar'), 'error');
        });
    }
    txt.addEventListener('input', function () {
      marcaEditor(T('esc_estado_pendiente'), 'pendiente');
      if (_auto) clearTimeout(_auto);
      _auto = setTimeout(function () { guardar(false); }, 1500);
    });
    sel.addEventListener('change', function () {
      var destino = sel.value;
      if (destino === E.capituloActual) return;
      navegarSeguro(function () {
        if (_auto) { clearTimeout(_auto); _auto = null; }
        E.capituloActual = destino;
        editor.capitulo = destino;
        var c = d.capitulos.filter(function (x) { return x.id === destino; })[0];
        txt.value = c ? (c.contenido || '') : '';
        editor.ultimo = txt.value;
        marcaEditor(T('esc_estado_guardado'), 'guardado');
      });
    });
    $('esc-ed-guardar').addEventListener('click', function () { guardar(true); });
    $('esc-ed-version').addEventListener('click', function () {
      api('/api/escritor/libros/' + E.libro + '/capitulos/' + E.capituloActual +
          '/versiones', { method: 'POST', body: JSON.stringify({ etiqueta: '' }) })
        .then(function (r) {
          marca(r.datos.ok ? T('esc_version_guardada') : T('esc_error_guardar'),
                r.datos.ok ? 'guardado' : 'error');
        });
    });
    /* Planificación (v3.19.0): estado del capítulo y escenas. */
    var escenasLocal = (actual.escenas || []).map(function (e) {
      return { id: e.id || ('sc_' + Math.random().toString(36).slice(2, 8)),
               titulo: e.titulo || '', objetivo: e.objetivo || '',
               resumen: e.resumen || '', personajes: e.personajes || [],
               lugares: e.lugares || [], eventos: e.eventos || [] };
    });
    var universo = E.datos.universo || { tipos: {} };

    function opciones(tipo, elegidos) {
      return (universo.tipos[tipo] || []).map(function (el) {
        var sel = (elegidos || []).indexOf(el.id) >= 0 ? ' selected' : '';
        return '<option value="' + esc(el.id) + '"' + sel + '>' +
          esc(el.nombre) + '</option>';
      }).join('');
    }
    function pintarEscenas() {
      var caja = $('esc-escenas');
      if (!caja) return;
      if (!escenasLocal.length) {
        caja.innerHTML = '<p class="esc-ayuda">' + T('esc_escenas_ayuda') + '</p>';
        return;
      }
      caja.innerHTML = escenasLocal.map(function (e, i) {
        return '<div class="esc-escena" data-esc="' + i + '">' +
          '<label>' + T('esc_escena_titulo') +
          '<input class="esc-esc-t" maxlength="120" value="' + esc(e.titulo) + '"></label>' +
          '<label>' + T('esc_escena_objetivo') +
          '<input class="esc-esc-o" maxlength="200" value="' + esc(e.objetivo) + '"></label>' +
          '<label>' + T('esc_escena_personajes') +
          '<select class="esc-esc-p" multiple size="3">' + opciones('personaje', e.personajes) +
          '</select></label>' +
          '<label>' + T('esc_escena_lugares') +
          '<select class="esc-esc-l" multiple size="3">' + opciones('lugar', e.lugares) +
          '</select></label>' +
          '<label>' + T('esc_escena_eventos') +
          '<select class="esc-esc-e" multiple size="3">' + opciones('evento', e.eventos) +
          '</select></label>' +
          '<button class="esc-mini esc-mini--peligro" data-esc-del="' + i + '">' +
          T('esc_eliminar') + '</button></div>';
      }).join('');
      caja.querySelectorAll('[data-esc-del]').forEach(function (b) {
        b.addEventListener('click', function () {
          escenasLocal.splice(Number(b.getAttribute('data-esc-del')), 1);
          pintarEscenas();
        });
      });
    }
    function leerEscenas() {
      return escenasLocal.map(function (e, i) {
        var bl = $('esc-escenas').querySelectorAll('.esc-escena')[i];
        if (!bl) return null;
        var vals = function (sel) {
          return [].filter.call(sel.options, function (o) { return o.selected; })
            .map(function (o) { return o.value; });
        };
        return { titulo: bl.querySelector('.esc-esc-t').value.trim(),
                 objetivo: bl.querySelector('.esc-esc-o').value.trim(),
                 personajes: vals(bl.querySelector('.esc-esc-p')),
                 lugares: vals(bl.querySelector('.esc-esc-l')),
                 eventos: vals(bl.querySelector('.esc-esc-e')) };
      }).filter(function (e) { return e && (e.titulo || e.objetivo); });
    }
    function guardarEscenas() {
      var cuerpo = { escenas: leerEscenas() };
      api('/api/escritor/libros/' + E.libro + '/capitulos/' + E.capituloActual,
          { method: 'POST', body: JSON.stringify(cuerpo) })
        .then(function (r) {
          estado(r.datos.ok ? T('esc_estado_guardado') : T('esc_error_guardar'),
                 r.datos.ok ? 'guardado' : 'error');
        });
    }
    var stSel = $('esc-ed-st');
    if (stSel) {
      pintarEscenas();
      stSel.addEventListener('change', function () {
        api('/api/escritor/libros/' + E.libro + '/capitulos/' + E.capituloActual,
            { method: 'POST', body: JSON.stringify({ estado: stSel.value }) })
          .then(function (r) {
            estado(r.datos.ok ? T('esc_estado_guardado')
                              : T('esc_error_guardar'),
                   r.datos.ok ? 'guardado' : 'error');
          });
      });
      $('esc-esc-add').addEventListener('click', function () {
        escenasLocal.push({ titulo: '', objetivo: '', resumen: '',
                            personajes: [], lugares: [], eventos: [] });
        pintarEscenas();
      });
    }
  }

  function vistaNotas(caja, d) {
    var h = '<div class="esc-lista-cabeza"><h3>' + T('esc_cat_notas') +
      '</h3><button id="esc-nuevo" class="esc-btn">' + T('esc_nuevo') + '</button></div>';
    if (!d.notas.length) {
      h += '<p class="esc-vacio-txt">' + T('esc_vacio_notas') + '</p>';
    } else {
      h += '<ul class="esc-lista">';
      d.notas.forEach(function (n) {
        var cap = d.capitulos.filter(function (c) { return c.id === n.capitulo; })[0];
        h += '<li class="esc-item"><p>' + esc(n.texto) + '</p>' +
          (cap ? '<span class="esc-cuando">' + esc(cap.titulo) + '</span>' : '') +
          '<span class="esc-item-acciones">' +
          '<button class="esc-mini" data-ne="' + esc(n.id) + '">' + T('esc_editar') + '</button>' +
          '<button class="esc-mini esc-mini--peligro" data-nb="' + esc(n.id) + '">' +
          T('esc_eliminar') + '</button></span></li>';
      });
      h += '</ul>';
    }
    caja.innerHTML = h;
    function formulario(nota) {
      var caps = d.capitulos.map(function (c) {
        return '<option value="' + esc(c.id) + '"' +
          (nota && nota.capitulo === c.id ? ' selected' : '') + '>' +
          esc(c.titulo) + '</option>';
      }).join('');
      var partes = d.partes.map(function (p) {
        return '<option value="' + esc(p.id) + '"' +
          (nota && nota.parte === p.id ? ' selected' : '') + '>' +
          esc(p.titulo) + '</option>';
      }).join('');
      caja.innerHTML = '<h3>' + (nota ? T('esc_editar') : T('esc_nueva_nota')) +
        '</h3><div class="esc-form">' +
        '<label>' + T('esc_campo_texto') +
        '<textarea id="esc-n-t" rows="6">' + esc(nota ? nota.texto : '') +
        '</textarea></label>' +
        '<label>' + T('esc_campo_parte') +
        '<select id="esc-n-p"><option value="">' + T('esc_nota_general') +
        '</option>' + partes + '</select></label>' +
        '<label>' + T('esc_campo_capitulo') +
        '<select id="esc-n-c"><option value="">' + T('esc_nota_general') +
        '</option>' + caps + '</select></label>' +
        '<p class="esc-ayuda">' + T('esc_nota_ayuda') + '</p>' +
        '<div class="esc-form-fila">' +
        '<button id="esc-n-ok" class="esc-btn">' + T('btn_guardar') + '</button>' +
        '<button id="esc-n-no" class="esc-btn2">' + T('btn_cancelar') + '</button></div>' +
        '<p id="esc-n-msg" class="esc-form-msg"></p></div>';
      $('esc-n-no').addEventListener('click', function () { vistaManuscrito('notas'); });
      $('esc-n-ok').addEventListener('click', function () {
        var cuerpo = { texto: $('esc-n-t').value,
                       capitulo: $('esc-n-c').value || null,
                       parte: $('esc-n-p').value || null };
        var ruta = '/api/escritor/libros/' + E.libro + '/notas';
        if (nota) ruta += '/' + nota.id;
        api(ruta, { method: 'POST', body: JSON.stringify(cuerpo) })
          .then(function (r) {
            if (!r.datos.ok) { $('esc-n-msg').textContent = r.datos.error; return; }
            vistaManuscrito('notas');
          });
      });
      $('esc-n-t').focus();
    }
    $('esc-nuevo').addEventListener('click', function () { formulario(null); });
    caja.querySelectorAll('[data-ne]').forEach(function (b) {
      b.addEventListener('click', function () {
        formulario(d.notas.filter(function (x) {
          return x.id === b.getAttribute('data-ne'); })[0]);
      });
    });
    caja.querySelectorAll('[data-nb]').forEach(function (b) {
      b.addEventListener('click', function () {
        api('/api/escritor/libros/' + E.libro + '/notas/' + b.getAttribute('data-nb'),
            { method: 'DELETE' }).then(function () { vistaManuscrito('notas'); });
      });
    });
  }

  function vistaVersiones(caja, d) {
    var conVersiones = d.capitulos.filter(function (c) {
      return (c.versiones || []).length; });
    var h = '<h3>' + T('esc_cat_versiones') + '</h3>';
    if (!conVersiones.length) {
      h += '<p class="esc-vacio-txt">' + T('esc_vacio_versiones') + '</p>';
    } else {
      conVersiones.forEach(function (c) {
        h += '<div class="esc-bloque"><h4>' + esc(c.titulo) + '</h4><ul class="esc-lista">';
        (c.versiones || []).forEach(function (v) {
          h += '<li class="esc-item"><b>' + esc(v.etiqueta || T('esc_version_sin_etiqueta')) +
            '</b> <span class="esc-cuando">' +
            new Date(v.ts * 1000).toLocaleString() + '</span>' +
            '<p>' + esc((v.contenido || '').slice(0, 240)) +
            ((v.contenido || '').length > 240 ? '…' : '') + '</p>' +
            '<span class="esc-item-acciones">' +
            '<button class="esc-mini" data-vr="' + esc(v.id) + '" data-vc="' +
            esc(c.id) + '">' + T('esc_recuperar') + '</button>' +
            '<button class="esc-mini" data-cmp="' + esc(v.id) + '" data-cmpc="' +
            esc(c.id) + '">' + T('esc_comparar') + '</button></span></li>';
        });
        h += '</ul></div>';
      });
    }
    caja.innerHTML = h;
    caja.querySelectorAll('[data-vr]').forEach(function (b) {
      b.addEventListener('click', function () {
        if (!confirm(T('esc_recuperar_confirmar'))) return;
        api('/api/escritor/libros/' + E.libro + '/capitulos/' +
            b.getAttribute('data-vc') + '/versiones/' +
            b.getAttribute('data-vr') + '/recuperar', { method: 'POST', body: '{}' })
          .then(function (r) {
            estado(r.datos.ok ? T('esc_version_recuperada') : T('esc_error_guardar'),
                   r.datos.ok ? 'guardado' : 'error');
            vistaManuscrito('versiones');
          });
      });
    });
    /* Comparar una versión con el contenido actual (diff real, sin modificar). */
    caja.querySelectorAll('[data-cmp]').forEach(function (b) {
      b.addEventListener('click', function () {
        var capId = b.getAttribute('data-cmpc');
        var vId = b.getAttribute('data-cmp');
        var destino = b.parentNode.parentNode;
        var previo = destino.querySelector('.esc-diff');
        if (previo) { previo.remove(); return; }
        api('/api/escritor/libros/' + E.libro + '/capitulos/' + capId +
            '/comparar?desde=' + vId + '&hasta=actual')
          .then(function (r) {
            if (!r.datos.ok) { estado(r.datos.error || T('esc_error_cargar'), 'error'); return; }
            var cp = r.datos.comparacion || {};
            var res = cp.resumen || {};
            var h = '<div class="esc-diff"><p class="esc-ayuda">' +
              T('esc_cmp_resumen', { a: res.añadidas || 0, q: res.quitadas || 0,
                                     i: res.iguales || 0 }) + '</p>';
            (cp.bloques || []).forEach(function (bl) {
              h += '<p class="esc-diff-' + bl.tipo + '">' +
                esc(bl.texto) + '</p>';
            });
            h += '</div>';
            destino.insertAdjacentHTML('beforeend', h);
          })
          .catch(function () { estado(T('esc_error_cargar'), 'error'); });
      });
    });
  }

  /* ── Asistente y análisis ─────────────────────────────────────────── */
  function vistaAsistente(cat) {
    var caja = $('esc-cat-cuerpo');
    if (!E.libro) {
      caja.innerHTML = '<p class="esc-vacio-txt">' + T('esc_sin_libro') + '</p>';
      return;
    }
    if (cat === 'analisis') return vistaAnalisis(caja);
    if (cat === 'continuidad') return vistaContinuidad(caja);
    if (cat === 'herramientas') return vistaHerramientas(caja);
    return vistaConsultas(caja);
  }

  /* ── Consultas IA (salen SOLO por /api/escritor/ia/<funcion>) ────── */
  function vistaConsultas(caja) {
    caja.innerHTML =
      '<h3>' + T('esc_cat_consultas') + '</h3>' +
      (E.privado ? '<p class="esc-aviso">' + T('esc_privado_bloquea') + '</p>' : '') +
      '<div class="esc-form">' +
      '<label>' + T('esc_consulta_preg') +
      '<textarea id="esc-ia-q" rows="5" placeholder="' +
      T('esc_consulta_ph') + '"></textarea></label>' +
      '<div class="esc-form-fila">' +
      '<button id="esc-ia-enviar" class="esc-btn">' +
      T('esc_consulta_enviar') + '</button></div>' +
      '<p id="esc-ia-msg" class="esc-form-msg"></p></div>' +
      '<div id="esc-ia-resp" class="esc-ia-resp" hidden></div>';
    $('esc-ia-enviar').addEventListener('click', function () {
      var entrada = $('esc-ia-q').value.trim();
      var msg = $('esc-ia-msg'), resp = $('esc-ia-resp');
      if (!entrada) { msg.textContent = T('esc_consulta_vacia'); return; }
      msg.textContent = T('esc_estado_guardando');
      $('esc-ia-enviar').disabled = true;
      api('/api/escritor/ia/consulta', { method: 'POST',
          body: JSON.stringify({ libro: E.libro, entrada: entrada }) })
        .then(function (r) {
          $('esc-ia-enviar').disabled = false;
          msg.textContent = '';
          if (r.datos.ok) {
            resp.hidden = false;
            resp.textContent = r.datos.respuesta;
            notaCalidad(resp, r.datos.calidad);
            return;
          }
          resp.hidden = true;
          // 403 privado, 503 sin motor, 502 sin respuesta: se avisa tal cual,
          // junto al formulario, para que no se pierda el mensaje.
          msg.textContent = r.datos.error || T('esc_ia_error');
          msg.className = 'esc-form-msg esc-form-msg--error';
          error(r.datos.error || T('esc_ia_error'));
        })
        .catch(function () {
          $('esc-ia-enviar').disabled = false;
          msg.textContent = T('esc_ia_error');
          msg.className = 'esc-form-msg esc-form-msg--error';
          error(T('esc_ia_error'));
        });
    });
    estado('');
  }

  /* ── Continuidad: comprobaciones LOCALES (sin motor IA) ──────────── */
  function vistaContinuidad(caja) {
    caja.innerHTML =
      '<h3>' + T('esc_cat_continuidad') + '</h3>' +
      '<p class="esc-ayuda">' + T('esc_continuidad_ayuda') + '</p>' +
      '<button id="esc-cont-ir" class="esc-btn">' +
      T('esc_continuidad_ir') + '</button>' +
      '<div id="esc-cont-res" class="esc-lista-res" hidden></div>';
    $('esc-cont-ir').addEventListener('click', function () {
      $('esc-cont-ir').disabled = true;
      api('/api/escritor/libros/' + E.libro + '/continuidad')
        .then(function (r) {
          $('esc-cont-ir').disabled = false;
          var res = $('esc-cont-res');
          res.hidden = false;
          if (!r.datos.ok) { error(T('esc_error_cargar')); return; }
          var c = r.datos.continuidad || { hallazgos: [], total: 0 };
          if (!c.total) {
            res.innerHTML = '<p>' + sem('ok', T('esc_continuidad_ok')) + '</p>';
            return;
          }
          res.innerHTML = '<p class="lds-sem-resumen">' +
            sem('alerta', T('esc_continuidad_n', { n: c.total })) +
            '</p><ul class="lds-sem-lista">' +
            c.hallazgos.map(function (f) {
              return '<li class="lds-sem-aviso lds-sem-aviso--alerta">' +
                sem('alerta', f.donde) + '<p>' + esc(f.mensaje) + '</p></li>';
            }).join('') + '</ul>';
        })
        .catch(function () {
          $('esc-cont-ir').disabled = false;
          error(T('esc_error_cargar'));
        });
    });
    estado('');
  }

  /* ── Importación local de un capítulo: propuestas con pruebas ───── */
  function cargarPropuestas() {
    var caja = $('esc-imp-propuestas');
    if (!caja) return;
    caja.innerHTML = '<p class="esc-ayuda">' + T('esc_estado_cargando') + '</p>';
    api('/api/escritor/libros/' + E.libro + '/importaciones')
      .then(function (r) {
        if (!r.datos.ok) {
          caja.innerHTML = '<p class="esc-aviso">' + T('esc_error_cargar') + '</p>';
          return;
        }
        pintarPropuestas(r.datos.propuestas || []);
      })
      .catch(function () {
        caja.innerHTML = '<p class="esc-aviso">' + T('esc_error_cargar') + '</p>';
      });
  }

  function pintarPropuestas(propuestas) {
    var caja = $('esc-imp-propuestas');
    if (!caja) return;
    var pendientes = propuestas.filter(function (p) {
      return p.estado === 'pendiente';
    });
    var html = '<h4>' + T('esc_imp_propuestas') + '</h4>';
    if (!pendientes.length) {
      caja.innerHTML = html + '<p class="esc-vacio-txt">' +
        T('esc_imp_sin_propuestas') + '</p>';
      return;
    }
    html += '<ul class="esc-lista">' + pendientes.map(function (p) {
      var d = p.datos || {};
      var tipoClave = p.tipo === 'personaje' ? 'esc_imp_personaje' :
        (p.tipo === 'lugar' ? 'esc_imp_lugar' : 'esc_imp_escena');
      var valor = p.tipo === 'escena' ? (d.titulo || '') : (d.nombre || '');
      var etiqueta = p.tipo === 'escena' ?
        T('esc_imp_titulo_escena') : T('esc_imp_nombre');
      var meta = T('esc_imp_confianza', {
        n: Math.round((p.confianza || 0) * 100)
      });
      if (d.apariciones) {
        meta += ' · ' + T('esc_imp_apariciones', { n: d.apariciones });
      }
      if (d.edad) meta += ' · ' + T('esc_imp_edad', { n: d.edad });
      var pruebas = (p.pruebas || []).map(function (prueba) {
        return '<blockquote class="esc-imp-prueba">“' +
          esc(prueba.fragmento) + '”</blockquote>';
      }).join('');
      return '<li class="esc-item esc-imp-item" data-propuesta="' + esc(p.id) + '">' +
        '<b>' + T(tipoClave) + '</b> ' +
        sem(semNivel('nivelConfianza', p.confianza), meta) + ' ' +
        '<label>' + etiqueta +
        '<input class="esc-imp-valor" value="' + esc(valor) + '"></label>' +
        (p.tipo === 'escena' ?
          '<label>' + T('esc_imp_resumen') +
          '<textarea class="esc-imp-resumen" rows="3">' +
          esc(d.resumen || '') + '</textarea></label>' : '') +
        '<p class="esc-ayuda">' + T('esc_imp_pruebas') + '</p>' + pruebas +
        '<div class="esc-form-fila">' +
        '<button class="esc-btn" data-imp-aceptar="' + esc(p.id) + '">' +
        T('esc_imp_aceptar') + '</button>' +
        '<button class="esc-btn2" data-imp-rechazar="' + esc(p.id) + '">' +
        T('esc_imp_rechazar') + '</button></div></li>';
    }).join('') + '</ul>';
    caja.innerHTML = html;

    caja.querySelectorAll('[data-imp-aceptar]').forEach(function (b) {
      b.addEventListener('click', function () {
        var item = b.closest('[data-propuesta]');
        var propuesta = pendientes.filter(function (p) {
          return p.id === b.getAttribute('data-imp-aceptar');
        })[0];
        var valor = item.querySelector('.esc-imp-valor').value.trim();
        var cuerpo = {};
        if (propuesta.tipo === 'escena') {
          cuerpo.titulo = valor;
          cuerpo.resumen = item.querySelector('.esc-imp-resumen').value.trim();
        } else {
          cuerpo.nombre = valor;
        }
        b.disabled = true;
        api('/api/escritor/libros/' + E.libro + '/propuestas/' +
            propuesta.id + '/aceptar',
            { method: 'POST', body: JSON.stringify(cuerpo) })
          .then(function (r) {
            if (r.datos.ok) {
              estado(T('esc_imp_aceptada'), 'guardado');
              cargarPropuestas();
    (function () {
      function nitRes(texto) {
        var el = $('esc-nit-res'); if (el) el.textContent = texto;
      }
      function nitHtml(html) {
        var el = $('esc-nit-res'); if (el) el.innerHTML = html;
      }
      /* Assessor: avisos estructurats amb semàfor per severitat
         (crítica = vermell, moderada/menor = taronja; sense avisos =
         verd). Abans això sortia com a JSON cru en un <pre>. */
      function nitAsesor(a) {
        var avisos = a.avisos || [];
        var res = a.resumen || {};
        if (!avisos.length) {
          nitHtml('<p>' + sem('ok', T('sem_sin_avisos')) + '</p>');
          return;
        }
        var html = '<p class="lds-sem-resumen">' +
          sem(res.criticas ? 'error' : 'alerta',
              T('sem_avisos_n', { n: avisos.length }));
        ['critica', 'moderada', 'menor'].forEach(function (sev) {
          var n = res[sev + 's'] || avisos.filter(function (x) {
            return x.severidad === sev; }).length;
          if (n) html += sem(semNivel('nivelSeveridad', sev),
                             T('sem_sev_' + sev) + ': ' + n);
        });
        html += '</p><ul class="lds-sem-lista">' + avisos.map(function (x) {
          var nivel = semNivel('nivelSeveridad', x.severidad);
          var pruebas = (x.pruebas || []).map(function (pr) {
            return '<blockquote class="esc-imp-prueba">“' +
              esc(pr.fragmento || '') + '”</blockquote>';
          }).join('');
          var corr = x.correccion || {};
          return '<li class="lds-sem-aviso lds-sem-aviso--' + nivel + '">' +
            sem(nivel, T('sem_sev_' + (x.severidad || 'menor'))) +
            '<p><b>' + esc(x.que_pasa || '') + '</b></p>' +
            (x.por_que_importa ? '<p>' + esc(x.por_que_importa) + '</p>' : '') +
            pruebas +
            (corr.descripcion ? '<p>' + esc(corr.descripcion) + '</p>' : '') +
            (corr.texto_propuesto
              ? '<p><i>' + esc(corr.texto_propuesto) + '</i></p>' : '') +
            '</li>';
        }).join('') + '</ul>';
        nitHtml(html);
      }
      /* Gènere + confiança: badge segons la confiança real del motor;
         si el motor el marca dubtós, mai surt verd. */
      function nitGenero(g, comentario) {
        var pct = Math.round((g.confianza || 0) * 100);
        var nivel = semNivel('nivelConfianza', g.confianza, g.dudoso);
        var clave = window.LDSemafor
          ? window.LDSemafor.claveConfianza(g.confianza, g.dudoso)
          : 'sem_conf_media';
        nitHtml('<p class="lds-sem-resumen">' +
          sem(nivel, (g.etiqueta || '') + ' · ' + pct + ' % · ' + T(clave)) +
          '</p>' + (g.nota ? '<p>' + esc(g.nota) + '</p>' : '') +
          (comentario ? '<p>' + esc(comentario) + '</p>' : ''));
      }
      function nitJson(r) {
        if (!r.datos.ok) {
          nitHtml('<p>' + sem('error', r.datos.error || T('esc_error_cargar')) + '</p>');
          return;
        }
        var d = r.datos;
        if (d.recomendacion && d.recomendacion.estado === 'opt_out') {
          nitRes(T('esc_reco_optout')); return;
        }
        if (d.recomendacion && d.recomendacion.recomendacion) {
          var r = d.recomendacion.recomendacion, g = r.gancho || {};
          nitRes(r.titulo + ' — ' + r.autor + ' (' + r.ano_publicacion + ')\n\n'
            + (g.por_que_captiva || '') + '\n\n'
            + (g.tema || '') + '\n' + (g.recurso_o_idea_clave || '') + '\n\n'
            + (g.pregunta_para_pensar || '') + '\n\n'
            + T('esc_reco_correo_nota'));
          return;
        }
        if (d.preferencias) { nitRes(T('esc_reco_guardat')); return; }
        if (d.gancho && d.gancho.texto_gancho) { nitRes(d.gancho.texto_gancho); return; }
        if (d.asesor) { nitAsesor(d.asesor); return; }
        if (d.genero && d.analisis && d.analisis.comentario_redactado) {
          nitGenero(d.genero, d.analisis.comentario_redactado); return;
        }
        if (d.genero) { nitGenero(d.genero, ''); return; }
        nitRes(JSON.stringify(d, null, 2).slice(0, 30000));
      }
      function nitGet(ruta) {
        nitHtml('<p>' + sem('alerta', T('sem_en_curso')) + ' ' +
                esc(T('esc_estado_cargando')) + '</p>');
        api(ruta).then(nitJson).catch(function () { nitHtml('<p>' + sem('error', T('esc_error_cargar')) + '</p>'); });
      }
      var base = '/api/escritor/libros/' + E.libro;
      $('esc-nit-asesor').addEventListener('click', function () { nitGet(base + '/asesor'); });
      $('esc-nit-gancho').addEventListener('click', function () { nitGet(base + '/gancho'); });
      $('esc-nit-salida').addEventListener('click', function () { nitGet(base + '/salida-editorial'); });
      $('esc-nit-reco').addEventListener('click', function () { nitGet('/api/recomendacion-semanal'); });
      function nitRecoPref(activo) {
        nitHtml('<p>' + sem('alerta', T('sem_en_curso')) + ' ' +
                esc(T('esc_estado_cargando')) + '</p>');
        /* Opt-in explícit (2026-12-23): apuntar-se desa el consentiment
           de correu setmanal i l'idioma de la interfície; donar-se de
           baixa ho apaga tot. Sense apuntar-se, cap correu. */
        var idioma = (window.i18n && window.i18n.idioma)
          ? window.i18n.idioma() : 'ca';
        api('/api/recomendacion-semanal/preferencias', {
          method: 'POST',
          body: JSON.stringify({ activo: activo,
                                 correo_consentimiento: activo,
                                 idioma: idioma })
        }).then(function (r) {
          if (r.datos && r.datos.ok) {
            nitRes(T(activo ? 'esc_reco_alta_ok' : 'esc_reco_baja_ok'));
          } else { nitJson(r); }
        }).catch(function () { nitHtml('<p>' + sem('error', T('esc_error_cargar')) + '</p>'); });
      }
      $('esc-nit-reco-on').addEventListener('click', function () { nitRecoPref(true); });
      $('esc-nit-reco-off').addEventListener('click', function () { nitRecoPref(false); });
      $('esc-nit-analisis').addEventListener('click', function () {
        nitHtml('<p>' + sem('alerta', T('sem_en_curso')) + ' ' +
                esc(T('esc_estado_cargando')) + '</p>');
        api(base + '/analisis-texto', { method: 'POST', body: JSON.stringify({}) })
          .then(nitJson).catch(function () { nitHtml('<p>' + sem('error', T('esc_error_cargar')) + '</p>'); });
      });
      $('esc-nit-libro').addEventListener('click', function () {
        var f = $('esc-nit-archivo').files[0];
        if (!f) { nitRes(T('esc_nit_archivo')); return; }
        nitHtml('<p>' + sem('alerta', T('sem_en_curso')) + ' ' +
                esc(T('esc_estado_cargando')) + '</p>');
        var fd = new FormData(); fd.append('archivo', f);
        fetch(base + '/libro-completo', { method: 'POST', body: fd,
          credentials: 'same-origin' })
          .then(function (r) { return r.json(); })
          .then(function (d) { nitJson({ datos: d }); })
          .catch(function () { nitHtml('<p>' + sem('error', T('esc_error_cargar')) + '</p>'); });
      });
    })();
            } else {
              estado(r.datos.error || T('esc_error_cargar'), 'error');
              b.disabled = false;
            }
          })
          .catch(function () {
            estado(T('esc_error_cargar'), 'error');
            b.disabled = false;
          });
      });
    });
    caja.querySelectorAll('[data-imp-rechazar]').forEach(function (b) {
      b.addEventListener('click', function () {
        b.disabled = true;
        api('/api/escritor/libros/' + E.libro + '/propuestas/' +
            b.getAttribute('data-imp-rechazar') + '/rechazar',
            { method: 'POST', body: '{}' })
          .then(function (r) {
            if (r.datos.ok) {
              estado(T('esc_imp_rechazada'), 'guardado');
              cargarPropuestas();
            } else {
              estado(r.datos.error || T('esc_error_cargar'), 'error');
              b.disabled = false;
            }
          })
          .catch(function () {
            estado(T('esc_error_cargar'), 'error');
            b.disabled = false;
          });
      });
    });
  }

  /* ── Análisis: números reales calculados en el servidor ──────────── */
  function vistaAnalisis(caja) {
    caja.innerHTML = '<h3>' + T('esc_cat_analisis') + '</h3>' +
      '<div class="esc-form esc-imp-form">' +
      '<h4>' + T('esc_imp_titulo') + '</h4>' +
      '<p class="esc-ayuda">' + T('esc_imp_ayuda') + '</p>' +
      '<label>' + T('esc_imp_capitulo') +
      '<input id="esc-imp-titulo" maxlength="120"></label>' +
      '<label>' + T('esc_imp_idioma') +
      '<select id="esc-imp-idioma">' +
      '<option value="">' + T('esc_imp_auto') + '</option>' +
      '<option value="ca">Català</option>' +
      '<option value="es">Castellano</option>' +
      '<option value="en">English</option></select></label>' +
      '<label>' + T('esc_imp_texto') +
      '<textarea id="esc-imp-texto" rows="10"></textarea></label>' +
      '<div class="esc-form-fila"><button id="esc-imp-boton" class="esc-btn">' +
      T('esc_imp_boton') + '</button></div>' +
      '<p id="esc-imp-msg" class="esc-form-msg"></p></div>' +
      '<div id="esc-imp-propuestas"></div>' +
      '<div class="esc-form esc-nit-form"><h4>' + T('esc_nit_titulo') + '</h4>' +
      '<p class="esc-ayuda">' + T('esc_nit_ayuda') + '</p>' +
      '<label>' + T('esc_nit_archivo') +
      '<input id="esc-nit-archivo" type="file" accept=".docx,.epub,.txt,.md"></label>' +
      '<div class="esc-form-fila">' +
      '<button id="esc-nit-libro" class="esc-btn">' + T('esc_nit_libro') + '</button>' +
      '<button id="esc-nit-asesor" class="esc-btn2">' + T('esc_nit_asesor') + '</button>' +
      '<button id="esc-nit-analisis" class="esc-btn2">' + T('esc_nit_analisis') + '</button>' +
      '<button id="esc-nit-gancho" class="esc-btn2">' + T('esc_nit_gancho') + '</button>' +
      '<button id="esc-nit-salida" class="esc-btn2">' + T('esc_nit_salida') + '</button>' +
      '<button id="esc-nit-reco" class="esc-btn2">' + T('esc_nit_reco') + '</button>' +
      '<button id="esc-nit-reco-on" class="esc-btn2">' + T('esc_reco_on') + '</button>' +
      '<button id="esc-nit-reco-off" class="esc-btn2">' + T('esc_reco_off') + '</button></div>' +
      '<p class="esc-ayuda">' + T('esc_reco_correo_nota') + '</p>' +
      '<div id="esc-nit-res" class="esc-nit-res" aria-live="polite"></div></div>' +
      '<p class="esc-ayuda">' + T('esc_analisis_ayuda') + '</p>' +
      '<div id="esc-an-res" class="esc-analisis">' +
      T('esc_estado_cargando') + '</div>' +
      '<div class="esc-form-fila" style="margin-top:12px">' +
      '<button id="esc-cal-btn" class="esc-btn2">' +
      T('esc_calman_btn') + '</button></div>' +
      '<p class="esc-ayuda">' + T('esc_calman_nota') + '</p>' +
      '<div id="esc-cal-res"></div>';
    $('esc-imp-boton').addEventListener('click', function () {
      var boton = $('esc-imp-boton');
      var msg = $('esc-imp-msg');
      boton.disabled = true;
      msg.textContent = T('esc_estado_cargando');
      api('/api/escritor/libros/' + E.libro + '/importaciones', {
        method: 'POST',
        body: JSON.stringify({
          titulo: $('esc-imp-titulo').value.trim(),
          idioma: $('esc-imp-idioma').value,
          texto: $('esc-imp-texto').value
        })
      }).then(function (r) {
        boton.disabled = false;
        if (!r.datos.ok) {
          msg.textContent = r.datos.error || T('esc_error_cargar');
          msg.className = 'esc-form-msg esc-form-msg--error';
          return;
        }
        msg.textContent = T('esc_imp_importado', {
          n: (r.datos.propuestas || []).length
        });
        msg.className = 'esc-form-msg';
        $('esc-imp-texto').value = '';
        pintarPropuestas(r.datos.propuestas || []);
      }).catch(function () {
        boton.disabled = false;
        msg.textContent = T('esc_error_cargar');
        msg.className = 'esc-form-msg esc-form-msg--error';
      });
    });
    cargarPropuestas();
    api('/api/escritor/libros/' + E.libro + '/analisis')
      .then(function (r) {
        var res = $('esc-an-res');
        if (!res) return;
        if (!r.datos.ok) { res.innerHTML = T('esc_error_cargar'); return; }
        var a = r.datos.analisis || {};
        var filas = [
          ['esc_analisis_capitulos', a.capitulos],
          ['esc_analisis_palabras', a.palabras],
          ['esc_analisis_media', a.media_palabras],
          ['esc_analisis_partes', a.partes],
          ['esc_analisis_notas', a.notas],
          ['esc_analisis_elementos',
           Object.values(a.elementos || {}).reduce(function (x, y) {
             return x + y; }, 0)],
          ['esc_analisis_relaciones', a.relaciones],
          ['esc_analisis_eventos', a.eventos],
          ['esc_analisis_versiones', a.versiones]
        ];
        var html = '<ul class="esc-lista">' + filas.map(function (f) {
          return '<li class="esc-item esc-an-fila"><span>' + T(f[0]) +
            '</span><b>' + esc(String(f[1])) + '</b></li>';
        }).join('') + '</ul>';
        if (a.capitulo_mas_largo) {
          html += '<p class="esc-ayuda">' +
            T('esc_analisis_largo', { t: a.capitulo_mas_largo }) + '</p>';
        }
        if (a.capitulos_vacios && a.capitulos_vacios.length) {
          html += '<p>' + sem('alerta',
            T('esc_analisis_vacios', { n: a.capitulos_vacios.length })) + '</p>';
        }
        res.innerHTML = html;
      })
      .catch(function () {
        var res = $('esc-an-res');
        if (res) res.innerHTML = T('esc_error_cargar');
      });
    // Calidad del manuscrito: local, propone y no modifica por sí sola.
    $('esc-cal-btn').addEventListener('click', function () { calidadManuscrito(); });
    estado('');
  }

  /* Calidad del manuscrito: analiza el texto y propone, sin modificar. */
  function calidadManuscrito() {
    var caja = $('esc-cal-res');
    if (!caja) return;
    caja.innerHTML = '<p class=\"esc-ayuda\">' + T('esc_estado_cargando') + '</p>';
    api('/api/escritor/libros/' + E.libro + '/calidad')
      .then(function (r) {
        if (!r.datos.ok) { caja.innerHTML = T('esc_error_cargar'); return; }
        var inf = r.datos.calidad || {};
        var hs = inf.hallazgos || [];
        var res = inf.resumen || {};
        var html = '<p class=\"esc-ayuda\">' +
          T('esc_calman_resumen', { n: res.capitulos_analizados || 0,
                                     h: res.hallazgos || 0 }) + '</p>';
        if (!hs.length) {
          html += '<p>' + sem('ok', T('esc_calman_vacia')) + '</p>';
          caja.innerHTML = html;
          return;
        }
        html += '<ul class=\"esc-lista\">';
        hs.forEach(function (h, i) {
          html += '<li class=\"esc-item esc-cal-item\">' +
            sem(semNivel('nivelGravedad', h.gravedad), h.gravedad) + ' ' +
            '<b>' + T('esc_calman_capitulo') + ' ' + esc(h.capitulo_titulo) +
            '</b> · ' + esc(h.codigo) +
            '<p class=\"esc-cal-frag\">“' + esc(h.fragmento) + '”</p>' +
            '<p class=\"esc-ayuda\">' + esc(h.motivo) + '</p>' +
            '<div class=\"esc-form-fila\">' +
            '<textarea id=\"esc-cal-t' + i + '\" rows=\"2\" placeholder=\"' +
            T('esc_calman_sug_ph') + '\"></textarea></div>' +
            '<div class=\"esc-form-fila\">' +
            '<button class=\"esc-btn2\" data-cal-aplicar=\"' + i + '\">' +
            T('esc_calman_aplicar') + '</button> ' +
            '<button class=\"esc-btn2\" data-cal-descartar=\"' + i + '\">' +
            T('esc_calman_descartar') + '</button></div></li>';
        });
        html += '</ul>';
        caja.innerHTML = html;
        caja.querySelectorAll('[data-cal-aplicar]').forEach(function (b) {
          b.addEventListener('click', function () {
            var i = Number(b.getAttribute('data-cal-aplicar'));
            var h = hs[i];
            var ta = $('esc-cal-t' + i);
            var nuevo = ta ? ta.value.trim() : '';
            if (!nuevo) { estado(T('esc_calman_sug_ph'), 'error'); return; }
            b.disabled = true;
            api('/api/escritor/libros/' + E.libro + '/capitulos/' +
                h.capitulo_id + '/aplicar',
                { method: 'POST', body: JSON.stringify({
                    original: h.fragmento, nuevo: nuevo }) })
              .then(function (r) {
                if (r.datos.ok) {
                  estado(T('esc_calman_aplicada'), 'ok');
                  calidadManuscrito();          // refresca: el hallazgo se fue
                } else {
                  estado(r.datos.error || T('esc_error_cargar'), 'error');
                  b.disabled = false;
                }
              })
              .catch(function () { estado(T('esc_error_cargar'), 'error'); });
          });
        });
        caja.querySelectorAll('[data-cal-descartar]').forEach(function (b) {
          b.addEventListener('click', function () {
            var i = Number(b.getAttribute('data-cal-descartar'));
            var h = hs[i];
            var clave = h.capitulo_id + '|' + h.codigo + '|' + h.posicion;
            api('/api/escritor/libros/' + E.libro + '/calidad/descartar',
                { method: 'POST', body: JSON.stringify({ clave: clave }) })
              .then(function () { calidadManuscrito(); })
              .catch(function () { estado(T('esc_error_cargar'), 'error'); });
          });
        });
      })
      .catch(function () { caja.innerHTML = T('esc_error_cargar'); });
  }

  /* ── Herramientas: resumen y mejora (IA) o aviso honesto ─────────── */
  function vistaHerramientas(caja) {
    caja.innerHTML =
      '<h3>' + T('esc_cat_herramientas') + '</h3>' +
      (E.privado ? '<p class="esc-aviso">' + T('esc_privado_bloquea') + '</p>' : '') +
      '<div class="esc-form">' +
      '<div class="esc-form-fila">' +
      '<button id="esc-h-resumen" class="esc-btn">' +
      T('esc_herr_resumen') + '</button></div>' +
      '<label>' + T('esc_herr_mejorar') +
      '<textarea id="esc-h-txt" rows="5"></textarea></label>' +
      '<div class="esc-form-fila">' +
      '<button id="esc-h-mejorar" class="esc-btn">' +
      T('esc_herr_mejorar_btn') + '</button></div>' +
      '<p id="esc-h-msg" class="esc-form-msg"></p></div>' +
      '<div id="esc-h-resp" class="esc-ia-resp" hidden></div>' +
      /* ── Mis datos: integridad, copias, exportación, auditoría y
             borrado (bloque 5). Todo local: nada de esto sale de
             este entorno. ── */
      '<div class="esc-form esc-datos">' +
      '<h4>' + T('esc_d_titulo') + '</h4>' +
      '<p class="esc-form-msg">' + T('esc_d_desc') + '</p>' +
      '<div class="esc-form-fila">' +
      '<button id="esc-d-integridad" class="esc-btn2">' +
      T('esc_d_integridad') + '</button>' +
      '<button id="esc-d-respaldo" class="esc-btn2">' +
      T('esc_d_respaldo') + '</button>' +
      '<button id="esc-d-exportar" class="esc-btn2">' +
      T('esc_d_exportar') + '</button>' +
      '<button id="esc-d-auditoria" class="esc-btn2">' +
      T('esc_d_auditoria') + '</button>' +
      '</div>' +
      '<div class="esc-form-fila">' +
      '<button id="esc-d-borrar" class="esc-btn2">' +
      T('esc_d_borrar') + '</button>' +
      '</div>' +
      '<p id="esc-d-msg" class="esc-form-msg"></p>' +
      '<div id="esc-d-lista" class="esc-ia-resp" hidden></div>' +
      '</div>';

    /* ── Edició de PDF (2026-12-23): panell propi, sense estat ── */
    if (window.LDPdfEditar) {
      window.LDPdfEditar.pintar(caja, { T: T, esc: esc, sem: sem });
    }

    function dmsg(txt, tipo) {
      var m = $('esc-d-msg');
      if (m) m.textContent = txt || '';
      estado(txt || '', tipo);
    }

    /* Descarga un JSON como fichero (Blob si el navegador lo permite). */
    function descargar(nombre, contenido) {
      var url = null, blob = null;
      try {
        if (typeof Blob === 'function' && window.URL &&
            typeof window.URL.createObjectURL === 'function') {
          blob = new Blob([contenido], { type: 'application/json' });
          url = window.URL.createObjectURL(blob);
        }
      } catch (e) { blob = null; url = null; }
      if (!url) {
        url = 'data:application/json;charset=utf-8,' +
              encodeURIComponent(contenido);
      }
      var a = document.createElement('a');
      a.href = url;
      a.download = nombre;
      document.body.appendChild(a);
      a.click();
      a.remove();
      if (blob && typeof window.URL.revokeObjectURL === 'function') {
        setTimeout(function () { window.URL.revokeObjectURL(url); }, 1000);
      }
    }

    function llamar(funcion, entrada) {
      var msg = $('esc-h-msg'), resp = $('esc-h-resp');
      msg.textContent = T('esc_estado_guardando');
      api('/api/escritor/ia/' + funcion, { method: 'POST',
          body: JSON.stringify({ libro: E.libro, entrada: entrada || '' }) })
        .then(function (r) {
          msg.textContent = '';
          if (r.datos.ok) {
            resp.hidden = false;
            resp.textContent = r.datos.respuesta;
            notaCalidad(resp, r.datos.calidad);
            return;
          }
          resp.hidden = true;
          error(r.datos.error || T('esc_ia_error'));
        })
        .catch(function () {
          msg.textContent = '';
          error(T('esc_ia_error'));
        });
    }
    $('esc-h-resumen').addEventListener('click', function () {
      llamar('resumen', 'resumen');
    });
    $('esc-h-mejorar').addEventListener('click', function () {
      var t = $('esc-h-txt').value.trim();
      if (!t) { $('esc-h-msg').textContent = T('esc_consulta_vacia'); return; }
      llamar('mejorar', t);
    });

    /* ── Mis datos ─────────────────────────────────────────────── */
    $('esc-d-integridad').addEventListener('click', function () {
      dmsg(T('esc_estado_guardando'));
      api('/api/escritor/integridad').then(function (r) {
        var lista = $('esc-d-lista');
        if (!r.datos.ok) {
          dmsg(r.datos.error || T('esc_d_error'), 'error');
          return;
        }
        var h = r.datos.hallazgos || [];
        if (!h.length) {
          lista.hidden = true;
          dmsg(T('esc_d_ok_integridad',
                 { n: (r.datos.ficheros || []).length }), 'guardado');
          return;
        }
        lista.hidden = false;
        lista.innerHTML = '<p>' + T('esc_d_hallazgos', { n: h.length }) +
          '</p><ul>' + h.map(function (x) {
            return '<li>' + esc(x.codigo) + ': ' + esc(x.detalle) + '</li>';
          }).join('') + '</ul>';
        dmsg(T('esc_d_hallazgos', { n: h.length }), 'error');
      }).catch(function () { dmsg(T('esc_d_error'), 'error'); });
    });

    $('esc-d-respaldo').addEventListener('click', function () {
      dmsg(T('esc_estado_guardando'));
      api('/api/escritor/respaldo', { method: 'POST', body: '{}' })
        .then(function (r) {
          if (!r.datos.ok) {
            dmsg(r.datos.error || T('esc_d_error'), 'error');
            return;
          }
          dmsg(T('esc_d_ok_respaldo', { n: r.datos.ficheros }), 'guardado');
        })
        .catch(function () { dmsg(T('esc_d_error'), 'error'); });
    });

    $('esc-d-exportar').addEventListener('click', function () {
      dmsg(T('esc_estado_guardando'));
      api('/api/escritor/exportar').then(function (r) {
        if (r.status !== 200 || !r.datos || r.datos.formato !==
            'libraryds-escritor') {
          dmsg(T('esc_d_error'), 'error');
          return;
        }
        descargar('escritor-datos.json',
                  JSON.stringify(r.datos, null, 1));
        dmsg(T('esc_d_ok_exportar',
               { n: (r.datos.libros || []).length }), 'guardado');
      }).catch(function () { dmsg(T('esc_d_error'), 'error'); });
    });

    $('esc-d-auditoria').addEventListener('click', function () {
      dmsg(T('esc_estado_guardando'));
      api('/api/escritor/auditoria').then(function (r) {
        var lista = $('esc-d-lista');
        if (!r.datos.ok) { dmsg(T('esc_d_error'), 'error'); return; }
        var ev = r.datos.eventos || [];
        if (!ev.length) {
          lista.hidden = true;
          dmsg(T('esc_d_auditoria_vacio'), 'guardado');
          return;
        }
        lista.hidden = false;
        lista.innerHTML = '<ul>' + ev.map(function (e) {
          var f = '';
          try { f = new Date(e.ts * 1000).toLocaleString() + ' — '; }
          catch (err) { /* fecha ilegible: se muestra solo la acción */ }
          return '<li>' + esc(f) + esc(e.accion) +
                 (e.detalle ? ' · ' + esc(e.detalle) : '') + '</li>';
        }).join('') + '</ul>';
        dmsg(T('esc_d_ok_auditoria', { n: ev.length }), 'guardado');
      }).catch(function () { dmsg(T('esc_d_error'), 'error'); });
    });

    /* Borrado total: hay que escribir BORRAR (el backend también lo
       exige; sin esa confirmación NO se borra nada). */
    $('esc-d-borrar').addEventListener('click', function () {
      pedirTitulo(T('esc_d_borrar_preg'), function (v) {
        if (v !== 'BORRAR') {
          dmsg(T('esc_d_borrar_mal'), 'error');
          return;
        }
        dmsg(T('esc_estado_guardando'));
        api('/api/escritor/borrar-datos', { method: 'POST',
            body: JSON.stringify({ confirmar: 'BORRAR' }) })
          .then(function (r) {
            if (!r.datos.ok) {
              dmsg(r.datos.error || T('esc_d_error'), 'error');
              return;
            }
            var b = r.datos.borrado || {};
            dmsg(T('esc_d_ok_borrado',
                   { n: b.libros || 0, m: b.documentos || 0 }), 'guardado');
            cargar();   /* la lista de libros queda vacía y se repinta */
          })
          .catch(function () { dmsg(T('esc_d_error'), 'error'); });
      }, '');
    });

    estado('');
  }

  /* ════════════════════════════════════════════════════════════════════
     CARGA Y ARRANQUE
     ════════════════════════════════════════════════════════════════════ */
  function cargar() {
    cargando(T('esc_estado_cargando'));
    api('/api/escritor/estado').then(function (r) {
      if (r.status !== 200) { error(T('esc_error_cargar')); return; }
      E.privado = !!r.datos.privado;
      var chk = $('esc-privado-check');
      if (chk) chk.checked = E.privado;
      pintarLibros(r.datos.libros || []);
      pintarAyuda();
      estado('');
    }).catch(function () { error(T('esc_error_cargar')); });
  }

  function arrancar() {
    var pestanas = document.querySelectorAll('.esc-pestana');
    pestanas.forEach(function (b) {
      b.addEventListener('click', function () {
        pestanas.forEach(function (x) {
          x.classList.remove('active');
          x.setAttribute('aria-selected', 'false');
        });
        b.classList.add('active');
        b.setAttribute('aria-selected', 'true');
        cambiarUniverso(b.getAttribute('data-universo'));
        pintarAyuda();
      });
    });
    var chk = $('esc-privado-check');
    if (chk) {
      chk.addEventListener('change', function () {
        api('/api/escritor/privado', { method: 'POST',
            body: JSON.stringify({ activo: chk.checked }) })
          .then(function (r) {
            E.privado = !!r.datos.privado;
            chk.checked = E.privado;
            estado(E.privado ? T('esc_privado_on') : T('esc_privado_off'),
                   E.privado ? 'error' : 'guardado');
            pintarUniverso();
          });
      });
    }
    /* Al abrir la pestaña se cargan los datos (y al cambiar de libro). */
    var btn = document.querySelector('.nav-btn[data-panel="escritor"]');
    if (btn) btn.addEventListener('click', function () { cargar(); });
    cargar();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', arrancar);
  } else {
    arrancar();
  }
  /* También se expone para las pruebas del frontal (jsdom). */
  /* Carrera de arranque: las pestañas de categorías se pintan al abrir un
     libro, y si el diccionario del idioma todavía no había llegado, se
     quedaban con la clave a la vista («esc_cat_personajes») hasta cambiar de
     idioma a mano. Registrado en el repintado único de `script.js`: se
     repintan cuando el diccionario esté listo y en cada cambio de idioma.
     `pintarUniverso` ya protege el texto pendiente del editor. */
  if (typeof window.ldsRegistrarRepintado === 'function') {
    window.ldsRegistrarRepintado(function () {
      if (E.libro) pintarUniverso();
    });
  }

  window.Escritor = { estado: E, cargar: cargar, pintarUniverso: pintarUniverso,
                      arrancar: arrancar, api: api };
})();
