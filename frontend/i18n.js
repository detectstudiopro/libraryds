/* ══════════════════════════════════════════════════════════════
   Internacionalización de la interfaz — LibraryDS v2.5.16 (Bloque D)

   Arquitectura tomada de DetectStudio (auditada en solo lectura) y
   adaptada a la web, que es donde vive LibraryDS:

   · Diccionarios JSON PLANOS por idioma, mismas claves y mismo orden
     (frontend/idiomas/{es,ca,en}.json, generados por
     despliegue/generar_diccionarios_i18n.py).
   · UN cargador con caché: cada idioma se pide una sola vez.
   · Gestor OBSERVADOR: cualquier componente se registra y se le avisa
     cuando cambia el idioma, sin recargar la página.
   · _t(clave, **campos) tolerante: si la clave no existe devuelve la
     propia clave (nunca un hueco en blanco) y formatea con {campos}.
   · Persistencia en localStorage['ls_idioma'], con 'es' de respaldo.

   NO confundir con el idioma del DOCUMENTO (backend/idiomas.py): esto
   es solo el idioma en que se muestra la interfaz.
   ══════════════════════════════════════════════════════════════ */
(function () {
  "use strict";

  var IDIOMAS = { es: "Español", ca: "Català", en: "English" };
  var RESPALDO = "es";
  var CLAVE_STORAGE = "ls_idioma";
  var RUTA = "/idiomas/";
  var cache = {};
  var observadores = [];
  /* Auditoría UI 2026-12-23: `actual` arranca con la preferencia guardada,
     no con el respaldo. Antes valía 'es' hasta que arrancar() resolvía, y
     auth.js (conDiccionario) pedía cambiar(idioma()) = cambiar('es') en
     paralelo: ganaba la promesa que resolviera última y la interfaz caía
     a castellano (medido: ca 6/10 y en 8/10 arranques en 'es', con la
     preferencia guardada reescrita a 'es'). */
  var actual = (function () {
    try {
      var g = localStorage.getItem(CLAVE_STORAGE);
      if (g && IDIOMAS[g]) return g;
    } catch (e) { /* sin storage: respaldo */ }
    return RESPALDO;
  })();
  var listo = false;
  var _secuenciaCambio = 0;

  /* SEO-PRESENCIA-001. No hay rutas por idioma: la interfaz conserva una sola
     URL y su preferencia vive en localStorage. Los metadatos acompañan al
     idioma de interfaz sin crear URLs ni estructuras paralelas. Los valores
     iniciales en index.html son los españoles para rastreadores sin JS. */
  var SEO = {
    es: {
      titulo: "LibraryDS · Detector de IA, traductor, análisis literario y corrector en un solo taller",
      descripcion: "Detector de autoría con IA y evidencias, traductor en 14 idiomas, análisis literario y editorial y corrección de textos sin coste.",
      locale: "es_ES",
      imagenAlt: "Logo de LibraryDS"
    },
    ca: {
      titulo: "LibraryDS · Detector d'IA, traductor, anàlisi literària i corrector en un sol taller",
      descripcion: "Detector d'autoria amb IA i evidències, traductor en 14 idiomes, anàlisi literària i editorial i correcció de textos sense cost.",
      locale: "ca_ES",
      imagenAlt: "Logotip de LibraryDS"
    },
    en: {
      titulo: "LibraryDS · AI detector, translator, literary analysis and proofreading in one workshop",
      descripcion: "AI authorship detector with evidence, translator in 14 languages, literary and editorial analysis, and text proofreading at no cost.",
      locale: "en_US",
      imagenAlt: "LibraryDS logo"
    }
  };

  function meta(nombre, valor, esPropiedad) {
    var selector = esPropiedad ? 'meta[property="' + nombre + '"]'
                              : 'meta[name="' + nombre + '"]';
    var el = document.querySelector(selector);
    if (el) el.setAttribute("content", valor);
  }

  function aplicarSEO(codigo) {
    var datos = SEO[codigo] || SEO[RESPALDO];
    document.title = datos.titulo;
    meta("description", datos.descripcion, false);
    meta("og:locale", datos.locale, true);
    meta("og:title", datos.titulo, true);
    meta("og:description", datos.descripcion, true);
    meta("og:image:alt", datos.imagenAlt, true);
    meta("twitter:title", datos.titulo, false);
    meta("twitter:description", datos.descripcion, false);
  }

  /* ── cargador ─────────────────────────────────────────────── */
  function cargar(codigo) {
    if (cache[codigo]) return Promise.resolve(cache[codigo]);
    /* v2.8.2: sin anticaché el navegador se quedaba con diccionarios viejos
       y las claves nuevas salían sin traducir hasta vaciar la caché a mano. */
    return fetch(RUTA + codigo + ".json" + _anti_cache(),
                 { credentials: "same-origin", cache: "no-cache" })
      .then(function (r) {
        if (!r.ok) throw new Error("idioma " + codigo + " no disponible");
        return r.json();
      })
      .then(function (d) {
        cache[codigo] = d;
        return d;
      });
  }

  /* v3.26.0 · caché: si el JSON de idiomas se sirve desde la copia vieja del
     navegador, las cadenas nuevas salen como claves («libro_vacio»), medido en
     el móvil del propietario el 09/12/2026. Se pide con la misma versión que
     lleva index.html en sus <script src=?v=…>, así que al desplegar cambia. */
  function _anti_cache() {
    try {
      var src = (document.currentScript && document.currentScript.src) || "";
      var m = src.match(/[?&]v=([^&]+)/);
      if (m) return "?v=" + m[1];
    } catch (e) { /* sin currentScript: se pide sin versión, como antes */ }
    return "";
  }

  /* ── gestor observador ────────────────────────────────────── */
  function registrar(fn) {
    if (typeof fn === "function" && observadores.indexOf(fn) < 0) {
      observadores.push(fn);
      if (listo) fn(actual);
    }
  }

  function notificar() {
    observadores.forEach(function (fn) { fn(actual); });
    sincronizarSelectores(actual);
  }

  /* ── _t: traducción tolerante ─────────────────────────────────
     _t('nav_documento')               -> "📄 Documento"
     _t('doc_palabras', {palabras:12}) -> "12 palabras · ..."
     _t('clave_inexistente')           -> "clave_inexistente" */
  function t(clave, campos) {
    var d = cache[actual] || {};
    var texto = Object.prototype.hasOwnProperty.call(d, clave)
      ? d[clave] : clave;
    if (campos) {
      try {
        texto = texto.replace(/\{(\w+)\}/g, function (m, k) {
          return Object.prototype.hasOwnProperty.call(campos, k)
            ? String(campos[k]) : m;
        });
      } catch (e) { /* texto sin sustituir: mejor que romper la interfaz */ }
    }
    return texto;
  }

  function idioma() { return actual; }
  function nombreIdioma(cod) { return IDIOMAS[cod || actual] || cod; }
  function disponibles() { return Object.keys(IDIOMAS); }
  /* v3.25.1 · ¿está el diccionario cargado? `t()` tolera que no lo esté
     (devuelve la clave), pero hay pantallas —el acceso y los avisos de sesión—
     que prefieren ESPERAR a que llegue antes de pintar. */
  function lista() { return listo; }

  /* ── cambio de idioma ─────────────────────────────────────────
     Aplica SIN recargar: traduce el DOM estático (data-i18n) y avisa
     a los observadores para lo dinámico. */
  function cambiar(codigo, opciones) {
    opciones = opciones || {};
    if (!IDIOMAS[codigo]) codigo = RESPALDO;
    if (codigo === actual && listo) {
      if (!opciones.silencioso) notificar();
      return Promise.resolve(codigo);
    }
    /* Último cambio pedido gana: si el usuario cambia ca→en y el JSON de
       ca llega después, no debe pisar el en ya aplicado. */
    var miSecuencia = ++_secuenciaCambio;
    return cargar(codigo)
      .then(function () {
        if (miSecuencia !== _secuenciaCambio) return actual;
        actual = codigo;
        listo = true;
        try { localStorage.setItem(CLAVE_STORAGE, codigo); } catch (e) { }
        aplicarDOM();
        aplicarSEO(codigo);
        document.documentElement.setAttribute("lang", codigo);
        notificar();
        return codigo;
      })
      .catch(function () {
        if (miSecuencia !== _secuenciaCambio) return actual;
        // Diccionario ausente o ilegible: se vuelve al de respaldo, nunca
        // se deja la interfaz a medias.
        if (codigo !== RESPALDO) return cambiar(RESPALDO, opciones);
        listo = true;
        actual = RESPALDO;
        aplicarDOM();
        aplicarSEO(RESPALDO);
        return RESPALDO;
      });
  }

  /* ── aplicación al DOM estático ─────────────────────────────
     <span data-i18n="nav_documento">…</span>
     <input data-i18n-placeholder="auth_usuario">
     <button data-i18n-title="ribbon_leer">                            */
  function aplicarDOM(raiz) {
    raiz = raiz || document;
    /* Auditoría UI 2026-12-23: la raíz también cuenta. El observador de
       nodos nuevos llama aplicarDOM(nodo) y querySelectorAll no incluye
       el propio nodo: una <option data-i18n> recién creada quedaba en
       castellano («Detección automática» en ca/en). */
    function todos(selector) {
      var lista = Array.prototype.slice.call(raiz.querySelectorAll(selector));
      if (raiz.nodeType === 1 && raiz.matches && raiz.matches(selector)) {
        lista.unshift(raiz);
      }
      return lista;
    }
    todos("[data-i18n]").forEach(function (el) {
      var clave = el.getAttribute("data-i18n");
      var texto = t(clave);
      if (texto !== clave) el.textContent = texto;
    });
    todos("[data-i18n-placeholder]").forEach(function (el) {
      var clave = el.getAttribute("data-i18n-placeholder");
      var texto = t(clave);
      if (texto !== clave) el.setAttribute("placeholder", texto);
    });
    todos("[data-i18n-aria]").forEach(function (el) {
      var clave = el.getAttribute("data-i18n-aria");
      var texto = t(clave);
      if (texto !== clave) el.setAttribute("aria-label", texto);
    });
    todos("[data-i18n-title]").forEach(function (el) {
      var clave = el.getAttribute("data-i18n-title");
      var texto = t(clave);
      if (texto !== clave) {
        el.setAttribute("title", texto);
        /* NO se toca el <span data-i18n> interior: tiene su propia clave
           (etiqueta corta). Antes se le copiaba el texto del tooltip y
           el ribbon mostraba «Poner tu firma en el documento» en vez de
           «Firma», desalineando y ensanchando toda la barra. */
      }
    });
    /* v4.0.4: el enlace al manual lleva el idioma de la app (?idioma=ca),
       para que abra en ese idioma y no en castellano por defecto. */
    document.querySelectorAll('a[href^="manual/"]').forEach(function (a) {
      a.href = "manual/index.html?idioma=" + actual;
    });
    /* El título de la pestaña se gestiona con aplicarSEO(), porque los títulos
       para buscadores describen la portada y no el nombre breve de la app. */
  }

  /* Observador de nodos nuevos: los modales y diálogos que se crean
     después del arranque se traducen solos (defecto evitado: un modal
     que se abría a medio traducir). */
  if (typeof MutationObserver === "function") {
    var mo = new MutationObserver(function (muts) {
      muts.forEach(function (m) {
        for (var i = 0; i < m.addedNodes.length; i++) {
          var n = m.addedNodes[i];
          if (n.nodeType !== 1) continue;
          if (n.hasAttribute && (n.hasAttribute("data-i18n") ||
              n.querySelector && n.querySelector("[data-i18n]"))) {
            aplicarDOM(n);
          }
        }
      });
    });
    var arrancarObservador = function () {
      mo.observe(document.body, { childList: true, subtree: true });
    };
    if (document.body) arrancarObservador();
    else document.addEventListener("DOMContentLoaded", arrancarObservador);
  }

  /* ── arranque: preferencia guardada, con respaldo ─────────── */
  function arrancar() {
    var guardado = null;
    try { guardado = localStorage.getItem(CLAVE_STORAGE); } catch (e) { }
    if (!guardado || !IDIOMAS[guardado]) guardado = RESPALDO;
    return cambiar(guardado, { silencioso: true })
      .then(function () { pintarSelectoresIdioma(); });
  }

  /* ── selector de idioma de interfaz (v2.5.18, iconos v2.5.19) ────
     Referencia: el combo de banderas de DetectStudio (ventana_principal.py,
     barra principal junto al título). Allí cada idioma lleva su icono; aquí
     se usan LOS MISMOS FICHEROS ORIGINALES de DetectStudio
     (recursos/iconos/{espana,senyera,inglaterra}.png, copiados sin modificar
     a frontend/img/banderas/). Los emojis se retiraron a propósito: el de
     Català se renderizaba como tres cuadrados de color.
     · icono + nombre NATIVO del idioma;
     · cambio INMEDIATO al elegir, sin botón de guardar;
     · disponible para Invitado, Free, Pro y Admin (no depende de permisos);
     · se pinta en varios contenedores a la vez (cabecera y pantalla de
       acceso) y todos quedan sincronizados con el idioma activo.
     Un <option> nativo no admite imágenes, por eso la lista es propia: la
     LÓGICA sigue siendo la misma (clic → i18n.cambiar(código)). */
  var BANDERAS = {
    es: "img/banderas/espana.png",
    ca: "img/banderas/senyera.png",
    en: "img/banderas/inglaterra.png"
  };
  var ALT_BANDERA = { es: "Bandera de España", ca: "Senyalera de Catalunya",
                      en: "Union Jack" };

  function banderaImg(cod, clase) {
    var img = document.createElement("img");
    img.src = BANDERAS[cod] || "";
    img.alt = ALT_BANDERA[cod] || "";
    img.className = clase || "bandera-idioma";
    img.setAttribute("aria-hidden", "true");
    img.width = 22;
    img.height = 22;
    img.loading = "lazy";
    img.decoding = "async";
    return img;
  }

  function sincronizarSelectores(cod) {
    document.querySelectorAll(".lds-idioma").forEach(function (caja) {
      caja.setAttribute("data-cod", cod);
      var trig = caja.querySelector(".lds-idioma-disparador");
      if (trig) {
        var etiqueta = trig.querySelector("span");
        if (etiqueta) etiqueta.textContent = nombreIdioma(cod);
        var imgVieja = trig.querySelector("img");
        if (imgVieja) imgVieja.remove();
        trig.insertBefore(banderaImg(cod), trig.firstChild);
        trig.setAttribute("aria-label", t("admin_idioma") + ": " + nombreIdioma(cod));
      }
      caja.querySelectorAll("[role=option]").forEach(function (li) {
        li.setAttribute("aria-selected", li.getAttribute("data-cod") === cod ? "true" : "false");
        li.classList.toggle("elegido", li.getAttribute("data-cod") === cod);
      });
    });
  }

  function cerrarListaIdioma(caja) {
    var lista = caja.querySelector(".lds-idioma-lista");
    if (lista) lista.hidden = true;
    var trig = caja.querySelector(".lds-idioma-disparador");
    if (trig) trig.setAttribute("aria-expanded", "false");
  }

  function abrirListaIdioma(caja) {
    document.querySelectorAll(".lds-idioma").forEach(cerrarListaIdioma);
    var lista = caja.querySelector(".lds-idioma-lista");
    if (lista) lista.hidden = false;
    var trig = caja.querySelector(".lds-idioma-disparador");
    if (trig) trig.setAttribute("aria-expanded", "true");
  }

  var _idiomaCierreFuera = false;
  function asegurarCierreFuera() {
    if (_idiomaCierreFuera) return;
    _idiomaCierreFuera = true;
    document.addEventListener("click", function (e) {
      var caja = e.target.closest ? e.target.closest(".lds-idioma") : null;
      if (!caja) document.querySelectorAll(".lds-idioma").forEach(cerrarListaIdioma);
    });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape") {
        document.querySelectorAll(".lds-idioma").forEach(cerrarListaIdioma);
      }
    });
  }

  function pintarSelectorIdiomaUI(contenedor) {
    if (!contenedor || contenedor.getAttribute("data-idioma-ui") === "1") return;
    contenedor.setAttribute("data-idioma-ui", "1");
    var caja = document.createElement("div");
    caja.className = "lds-idioma";
    caja.setAttribute("data-cod", actual);

    var trig = document.createElement("button");
    trig.type = "button";
    trig.className = "lds-idioma-disparador selector-idioma-ui";
    trig.setAttribute("aria-haspopup", "listbox");
    trig.setAttribute("aria-expanded", "false");
    trig.setAttribute("aria-label", t("admin_idioma") + ": " + nombreIdioma(actual));
    trig.title = t("admin_idioma");
    trig.appendChild(banderaImg(actual));
    var etiqueta = document.createElement("span");
    etiqueta.textContent = nombreIdioma(actual);
    trig.appendChild(etiqueta);
    var flecha = document.createElement("span");
    flecha.className = "lds-idioma-flecha";
    flecha.textContent = "▾";
    flecha.setAttribute("aria-hidden", "true");
    trig.appendChild(flecha);
    trig.addEventListener("click", function (e) {
      e.stopPropagation();
      var lista = caja.querySelector(".lds-idioma-lista");
      if (lista && lista.hidden) abrirListaIdioma(caja);
      else cerrarListaIdioma(caja);
    });
    caja.appendChild(trig);

    var lista = document.createElement("ul");
    lista.className = "lds-idioma-lista";
    lista.setAttribute("role", "listbox");
    lista.hidden = true;
    disponibles().forEach(function (cod) {
      var li = document.createElement("li");
      li.setAttribute("role", "option");
      li.setAttribute("data-cod", cod);
      li.setAttribute("aria-selected", cod === actual ? "true" : "false");
      li.className = cod === actual ? "elegido" : "";
      li.appendChild(banderaImg(cod));
      var t = document.createElement("span");
      t.textContent = nombreIdioma(cod);
      li.appendChild(t);
      li.addEventListener("click", function (e) {
        e.stopPropagation();
        if (cod !== actual) cambiar(cod);
        cerrarListaIdioma(caja);
      });
      lista.appendChild(li);
    });
    caja.appendChild(lista);
    contenedor.appendChild(caja);
    asegurarCierreFuera();
    return caja;
  }

  function pintarSelectoresIdioma() {
    pintarSelectorIdiomaUI(document.getElementById("zona-idioma-ui"));
    pintarSelectorIdiomaUI(document.getElementById("zona-idioma-login"));
  }

  /* ── lectura en voz alta: resolución robusta de voces ────────────
     Safari (iPhone) entrega getVoices() vacío al principio y las voces
     llegan por 'voiceschanged'. Reservar la voz por idioma evita que un
     fragmento catalán acabe con voz española. */
  function esperarVoces(maximo_ms, cada_ms) {
    return new Promise(function (resolver) {
        var t0 = Date.now();
        var comprobar = function () {
            var v = [];
            try { v = window.speechSynthesis.getVoices() || []; } catch (e) { }
            if (v.length || Date.now() - t0 >= maximo_ms) { resolver(v); return; }
            setTimeout(comprobar, cada_ms || 150);
        };
        comprobar();
    });
  }

  /* ── lectura en voz alta: voz por idioma ────────────────────────
     BCP-47 para SpeechSynthesis. Devuelve null si el idioma no se reconoce:
     mejor no forzar un idioma que no sabemos (limitación documentada en
     IDIOMAS-DOCUMENTO.md) que leer con una voz de otro idioma. */
  var VOZ_LANG = {
    'es': 'es-ES',
    'ca': 'ca-ES',
    'en': 'en-US',
    'pt': 'pt-PT',
    'fr': 'fr-FR',
    'de': 'de-DE',
    'it': 'it-IT'
  };

  function lang_tts(codigo) {
    if (!codigo) return null;
    return VOZ_LANG[String(codigo).split("-")[0].toLowerCase()] || null;
  }

  function vozPara(codigo) {
    var lang = lang_tts(codigo);
    if (!lang || !window.speechSynthesis) return null;
    try {
        var voces = window.speechSynthesis.getVoices() || [];
        var dos = lang.slice(0, 2).toLowerCase();
        var exacta = voces.filter(function (v) {
            return (v.lang || "").toLowerCase().replace("_", "-") === lang;
        });
        var familia = voces.filter(function (v) {
            return (v.lang || "").toLowerCase().replace("_", "-").slice(0, 2) === dos;
        });
        return exacta[0] || familia[0] || null;
    } catch (e) { return null; }
  }

  window.i18n = {
    t: t,
    cambiar: cambiar,
    registrar: registrar,
    arrancar: arrancar,
    idioma: idioma,
    nombreIdioma: nombreIdioma,
    disponibles: disponibles,
    lista: lista,
    aplicarDOM: aplicarDOM,
    pintarSelectorIdiomaUI: pintarSelectorIdiomaUI,
    pintarSelectoresIdioma: pintarSelectoresIdioma,
    esperarVoces: esperarVoces,
    vozPara: vozPara,
    lang_tts: lang_tts,
    IDIOMAS: IDIOMAS,
    RESPALDO: RESPALDO
  };
})();
