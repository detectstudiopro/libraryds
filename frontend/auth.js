/* LibraryDS — autenticación en el navegador (v1.6).
 *
 * NO toca script.js ni style.css del editor (DSWORD): todo lo que añade se
 * inyecta desde aquí. v1.6 (a partir de lo acordado con el usuario):
 *   · Pantalla de login INDEPENDIENTE y opaca (la app queda oculta, no
 *     atenuada detrás), con las opciones del acceso de SkateDS:
 *     usuario/contraseña + clave Pro/Activar Pro.
 *   · 🔑 (mi contraseña) y 🛡️ (administración de servidor) viven DENTRO del
 *     panel de la rueda ⚙️, que se rediseña con el estilo de la ventana
 *     Servidor. Nada de botones sueltos en la cabecera.
 *   · Badge de sesión: "Usuario: nombre" (una sola vez, en crema sobre el
 *     marrón de la cabecera).
 *   · "Cerrar sesión" apilado DEBAJO de la rueda ⚙️, con colores de la app.
 *
 * Los literales usan escapes \uXXXX para los caracteres especiales: una
 * versión anterior se rompía porque las entidades HTML se escribieron
 * decodificadas y el fichero no parseaba (el login no aparecía nunca).
 */
(function () {
  "use strict";

  var estado = { usuario: null, rol: null, autenticado: false, invitado: false };

  /* Atajo de traducción (v2.8.2): resuelve las cadenas de esta ventana con
     el idioma activo de la interfaz. Si i18n no está listo devuelve la clave
     en lugar de romper la pantalla de acceso. */
  function T(clave, campos) {
    return window.i18n ? window.i18n.t(clave, campos) : clave;
  }

  /* Proveedores de acceso externos (Google/Apple): se rellenan desde el
     servidor (/api/auth/oauth/estado). Si no están configurados, el botón
     aparece desactivado CON la razón: nunca se finge un acceso que no
     autentica de verdad. */
  /* Versión del paquete: sirve para que el navegador vuelva a descargar
     los recursos cuya dirección lleva ?v=… (iconos y CSS del acceso).
    backend/version.txt; si un día cambia, solo hay que tocar esta línea. */
  var VERSION = "3.8.0";

  var proveedores = { google: false, apple: false, smtp: false };

  function $(id) { return document.getElementById(id); }
  /* v3.23.2 · también escapa la comilla simple: los atributos de esta tabla
     van entre comillas simples (value='…', data-u='…'), así que un correo o
     un usuario con un apostrofe rompía el atributo y podía inyectar. Medido
     con la prueba admin_usuarios_tabla.js. */
  function esc(s) {
    return String(s === null || s === undefined ? "" : s)
      .replace(/&/g, "\u0026amp;")
      .replace(/</g, "\u0026lt;")
      .replace(/>/g, "\u0026gt;")
      .replace(/"/g, "\u0026quot;")
      .replace(/'/g, "\u0026#39;");
  }

  /* Paleta de LibraryDS (style.css) */
  var MARRON = "#3e2723";
  var MARRON_CLARO = "#5d4037";
  var CREMA = "#faf6e9";
  var CREMA_SOMBRA = "#f5f0ea";
  var ORO = "#b59244";

  /* ---------------- fetch con reacción a 401/403 ---------------- */
  var fetchOriginal = (typeof window.fetch === "function")
    ? window.fetch.bind(window) : null;

  if (fetchOriginal) {
    window.fetch = function () {
      return fetchOriginal.apply(null, arguments).then(function (r) {
        if (r.status === 401 && estado.autenticado) {
          estado.autenticado = false;
          estado.invitado = false;
          mostrarLogin("La sesi\u00f3n ha caducado. Vuelve a entrar.");
        }
        /* Prueba gratuita caducada (v2.5.13): el servidor cierra las funciones
           pero conserva la sesión, así que se avisa en el momento y se ofrece
           la clave Pro. El mensaje se muestra una sola vez por ráfaga. */
        if (r.status === 403) {
          try {
            r.clone().json().then(function (j) {
              if (j && j.prueba_caducada) avisarPruebaCaducada();
            });
          } catch (e) { /* no era JSON: sigue su curso */ }
        }
        return r;
      });
    };
  }

  function api(ruta, opciones) {
    opciones = opciones || {};
    opciones.headers = Object.assign({ "Content-Type": "application/json" },
                                     opciones.headers || {});
    return fetchOriginal(ruta, opciones).then(function (r) {
      return r.json().catch(function () { return {}; }).then(function (j) {
        return { status: r.status, datos: j };
      });
    });
  }

  /* ---------------------------------------------------------------
     PANTALLA DE LOGIN — independiente y opaca (como SkateDS: una pantalla
     propia, no un velo sobre la app). La app se OCULTA del todo mientras
     no hay sesión. Opciones = las del acceso de SkateDS: cuenta
     (usuario/contraseña) y clave Pro (Activar Pro).
     --------------------------------------------------------------- */
  function ocultarApp() {
    var app = document.querySelector(".app-container");
    if (app) app.style.display = "none";
    document.body.style.background = CREMA;
  }

  function mostrarApp() {
    var app = document.querySelector(".app-container");
    if (app) app.style.display = "";
    document.body.style.background = "";
  }

  /* Vistas de la pantalla de acceso: usuario/contraseña, pedir el código,
     introducir el código con la contraseña nueva, y confirmación. */
  function vista(cual) {
    var campos = $("lds-login-campos");
    var rec = $("lds-rec-vista");
    var cod = $("lds-codigo-vista");
    var hecho = $("lds-reset-ok");
    var reset = $("lds-reset-vista");
    if (campos) campos.style.display = (cual === "acceso") ? "" : "none";
    if (rec) rec.style.display = (cual === "recuperar") ? "" : "none";
    if (cod) cod.style.display = (cual === "codigo") ? "" : "none";
    if (hecho) hecho.style.display = (cual === "hecho") ? "" : "none";
    if (reset) reset.style.display = (cual === "reset") ? "" : "none";
    if (cual === "recuperar" && $("lds-rec-email")) $("lds-rec-email").focus();
    if (cual === "codigo" && $("lds-codigo-valor")) $("lds-codigo-valor").focus();
    if (cual === "reset" && $("lds-reset-token")) $("lds-reset-token").focus();
    if (cual === "acceso" && $("lds-login-user")) $("lds-login-user").focus();
  }

  function mostrarLogin(mensaje) {
    ocultarApp();
    var v = $("lds-login");
    if (!v) {
      v = document.createElement("div");
      v.id = "lds-login";
        v.className = "lds-login-fondo";
        /* El logo lleva la versión actual (caché del navegador): el recurso es
           el mismo img/icono-180.png que usa el acceso directo del iPhone. */
        v.innerHTML =
        '<div class="lds-login-tarjeta">' +
        /* Franja superior fina: solo el selector de idioma de la interfaz, para
           no ropar altura a la tarjeta (v2.5.17). */
        '<div class="lds-login-cabecera"><div id="zona-idioma-login"></div></div>' +
        '<div class="lds-login-cuerpo">' +

        /* ═════════ ZONA IZQUIERDA · IDENTIDAD Y ACCESO ═════════ */
        '<div class="lds-login-col lds-login-col-izq">' +
        '<div class="lds-login-identidad">' +
        '<img class="lds-login-logo" src="img/icono-180.png?v=' + VERSION + '" alt="LibraryDS">' +
        '<div class="lds-login-identidad-txt">' +
        '<div class="lds-login-nombre">LibraryDS</div>' +
        '<div class="lds-login-lema" data-i18n="auth_lema">' +
        "An\u00e1lisis literario y editorial</div>" +
        "</div></div>" +
        '<h2 class="lds-login-zona-tit" data-i18n="auth_zona_acceso">Acceso</h2>' +

        /* --- formulario de acceso (v2.7.0 Bloque C: <form> real) --- */
        '<form id="lds-login-form" novalidate>' +
        '<div id="lds-login-campos">' +
        '<div class="lds-login-campo">' +
        '<label class="lds-login-label" for="lds-login-user" data-i18n="auth_usuario">Usuario</label>' +
        '<input id="lds-login-user" class="lds-login-input" autocomplete="username" ' +
        'data-i18n-placeholder="auth_ph_usuario" placeholder="tu usuario">' +
        "</div>" +
        '<div class="lds-login-campo">' +
        '<label class="lds-login-label" for="lds-login-pass" data-i18n="auth_contrasena">Contrase\u00f1a</label>' +
        '<div class="lds-login-pass-caja">' +
        '<input id="lds-login-pass" class="lds-login-input" type="password" ' +
        'autocomplete="current-password" data-i18n-placeholder="auth_ph_contrasena" placeholder="tu contrase\u00f1a">' +
        '<button type="button" id="lds-login-ojo" class="lds-login-ojo" ' +
        'aria-pressed="false" aria-controls="lds-login-pass" ' +
        'data-i18n-title="tt_mostrar_pass" title="Mostrar la contrase\u00f1a">' +
        "\uD83D\uDC41</button>" +
        "</div></div>" +

        /* Recordar sesión (guarda el usuario en este dispositivo) junto al
           enlace de recuperación, como en los accesos habituales. */
        '<div class="lds-login-fila">' +
        '<label class="lds-login-check" for="lds-login-recordar">' +
        '<input type="checkbox" id="lds-login-recordar">' +
        '<span data-i18n="auth_recordar">Recordar sesi\u00f3n</span></label>' +
        '<a id="lds-login-olvide" class="lds-login-enlace" href="#" ' +
        'data-i18n="auth_recuperar">\u00bfHe olvidado mi contrase\u00f1a?</a>' +
        "</div>" +

        '<p id="lds-login-error" class="lds-login-error" role="alert"></p>' +
        '<button id="lds-login-btn" type="submit" class="lds-login-btn lds-login-btn--principal" ' +
        'data-i18n="auth_entrar_btn">Entrar</button>' +
        "</div>" +
        "</form>" +

        /* --- vista 1: pedir el código de 6 cifras --- */
        '<div id="lds-rec-vista" class="lds-login-vista" style="display:none">' +
        '<h3 class="lds-login-bloque-tit" data-i18n="auth_rec_titulo">Recuperar contrase\u00f1a</h3>' +
        '<p class="lds-login-aviso" data-i18n="auth_rec_intro">' +
        "Escribe el correo de tu cuenta y te enviaremos un código de 6 cifras " +
        "para cambiar la contrase\u00f1a. El código será válido durante 15 " +
        "minutos y solo podrás utilizarlo una vez.</p>" +
        '<div class="lds-login-campo">' +
        '<label class="lds-login-label" for="lds-rec-email" data-i18n="auth_rec_correo">' +
        "Correo de tu cuenta</label>" +
        '<input id="lds-rec-email" type="email" class="lds-login-input" autocomplete="email" ' +
        'data-i18n-placeholder="free_ph_correo" placeholder="tu@correo">' +
        "</div>" +
        '<button id="lds-rec-enviar" class="lds-login-btn lds-login-btn--fantasma" ' +
        'data-i18n="auth_rec_enviar">Enviarme un código</button>' +
        '<p id="lds-rec-mensaje" class="lds-login-aviso"></p>' +
        '<p><a id="lds-rec-volver" class="lds-login-enlace" href="#" ' +
        'data-i18n="auth_rec_volver">Volver al acceso</a></p>' +
        "</div>" +

        /* --- vista 2: introducir el código y la contraseña nueva --- */
        '<div id="lds-codigo-vista" class="lds-login-vista" style="display:none">' +
        '<h3 class="lds-login-bloque-tit" data-i18n="reset_titulo">Poner contrase\u00f1a nueva</h3>' +
        '<p class="lds-login-aviso" data-i18n="auth_rec_caduca">' +
        "El código es válido 15 minutos y solo se puede usar una vez.</p>" +
        '<div class="lds-login-campo">' +
        '<label class="lds-login-label" for="lds-codigo-valor" data-i18n="auth_rec_codigo_lbl">' +
        "Código de 6 cifras</label>" +
        '<input id="lds-codigo-valor" class="lds-login-input" inputmode="numeric" ' +
        'autocomplete="one-time-code" maxlength="6" ' +
        'data-i18n-placeholder="auth_rec_codigo_ph" placeholder="123456">' +
        '<div class="lds-login-fila" style="margin-top:6px">' +
        '<button id="lds-codigo-verificar" class="lds-login-btn lds-login-btn--fantasma" ' +
        'data-i18n="auth_rec_verificar">Verificar código</button>' +
        '<button id="lds-codigo-reenviar" class="lds-btn2" ' +
        'data-i18n="auth_rec_reenviar">Enviar otro código</button>' +
        "</div>" +
        '<p id="lds-codigo-mensaje" class="lds-login-aviso"></p>' +
        "</div>" +
        '<div id="lds-codigo-form" style="display:none">' +
        '<div class="lds-login-campo">' +
        '<label class="lds-login-label" for="lds-codigo-pw" data-i18n="auth_reset_nueva">' +
        "Contrase\u00f1a nueva</label>" +
        '<input id="lds-codigo-pw" type="password" class="lds-login-input" ' +
        'autocomplete="new-password" data-i18n-placeholder="auth_reset_ph_nueva" ' +
        'placeholder="Contrase\u00f1a nueva (m\u00edn. 8)">' +
        "</div>" +
        '<div class="lds-login-campo">' +
        '<label class="lds-login-label" for="lds-codigo-pw2" data-i18n="reset_repetir">' +
        "Repetir la contrase\u00f1a nueva</label>" +
        '<input id="lds-codigo-pw2" type="password" class="lds-login-input" ' +
        'autocomplete="new-password" data-i18n-placeholder="reset_repetir" ' +
        'placeholder="Repetir la contrase\u00f1a nueva">' +
        "</div>" +
        '<button id="lds-codigo-guardar" class="lds-login-btn lds-login-btn--principal" ' +
        'data-i18n="auth_reset_btn">Cambiar contrase\u00f1a</button>' +
        '<p id="lds-codigo-guardar-msg" class="lds-login-aviso"></p>' +
        "</div>" +
        '<p><a id="lds-codigo-volver" class="lds-login-enlace" href="#" ' +
        'data-i18n="auth_rec_volver">Volver al acceso</a></p>' +
        "</div>" +

        /* --- vista 4: confirmación --- */
        '<div id="lds-reset-ok" class="lds-login-vista" style="display:none">' +
        '<h3 class="lds-login-bloque-tit" data-i18n="reset_titulo">Contrase\u00f1a cambiada</h3>' +
        '<p class="lds-login-aviso" data-i18n="reset_ok"></p>' +
        '<button id="lds-reset-ok-btn" class="lds-login-btn lds-login-btn--principal" ' +
        'data-i18n="reset_ok_volver">Volver al acceso</button>' +
        "</div>" +

        /* --- vista: pegar el enlace recibido por correo (alternativa) --- */
        '<div id="lds-reset-vista" class="lds-login-vista" style="display:none">' +
        '<h3 class="lds-login-bloque-tit" data-i18n="auth_reset_titulo">Poner contrase\u00f1a nueva</h3>' +
        '<p class="lds-login-aviso" data-i18n="auth_reset_intro">' +
        "Pega el enlace recibido (o solo el c\u00f3digo) y escribe la contrase\u00f1a nueva.</p>" +
        '<div class="lds-login-campo">' +
        '<label class="lds-login-label" for="lds-reset-token" data-i18n="auth_reset_enlace">' +
        "Enlace o c\u00f3digo</label>" +
        '<input id="lds-reset-token" class="lds-login-input" autocomplete="off" ' +
        'data-i18n-placeholder="auth_reset_ph_enlace" placeholder="enlace o c\u00f3digo">' +
        "</div>" +
        '<div class="lds-login-campo">' +
        '<label class="lds-login-label" for="lds-reset-pw" data-i18n="auth_reset_nueva">' +
        "Contrase\u00f1a nueva</label>" +
        '<input id="lds-reset-pw" type="password" class="lds-login-input" ' +
        'autocomplete="new-password" data-i18n-placeholder="auth_reset_ph_nueva" ' +
        'placeholder="Contrase\u00f1a nueva (m\u00edn. 8)">' +
        "</div>" +
        '<button id="lds-reset-enviar" class="lds-login-btn lds-login-btn--fantasma" ' +
        'data-i18n="auth_reset_btn">Cambiar contrase\u00f1a</button>' +
        '<p id="lds-reset-mensaje" class="lds-login-aviso"></p>' +
        '<p><a id="lds-reset-volver" class="lds-login-enlace" href="#" ' +
        'data-i18n="auth_rec_volver">Volver al acceso</a></p>' +
        "</div>" +

                /* Acceso con Google / Microsoft (OpenID Connect real). Cada botón
           solo se muestra si el servidor tiene ESE proveedor configurado: un
           proveedor no operativo no enseña ningún botón ni aviso de
           «pendiente» al usuario. */
        '<div id="lds-oauth-zona" style="display:none">' +
        '<div class="lds-login-sep lds-login-sep--claro">' +
        '<span data-i18n="auth_o_entra">o entra con</span></div>' +
        '<button id="lds-oauth-google" class="lds-login-btn lds-login-btn--fantasma" ' +
        'style="display:none" data-i18n="auth_google">' +
        "Continuar con Google</button>" +
        '<button id="lds-oauth-microsoft" class="lds-login-btn lds-login-btn--fantasma" ' +
        'style="display:none" data-i18n="auth_microsoft">' +
        "Continuar con Microsoft</button>" +
        '<p id="lds-oauth-nota" class="lds-login-aviso" style="display:none"></p>' +
        "</div>" +
        "</div>" +

        /* ═════════ ZONA DERECHA · REGISTRO Y ACTIVACIÓN ═════════ */
        '<div class="lds-login-col lds-login-col-der">' +
        '<h2 class="lds-login-zona-tit" data-i18n="auth_zona_registro">' +
        "Registro y activaci\u00f3n</h2>" +
        /* Mismo significado que #lds-login-error: los avisos de esta zona se
           ven aquí, al lado del botón que los provoca. */
        '<p id="lds-login-error-der" class="lds-login-error" role="alert"></p>' +

        /* Prueba gratuita de 7 días (patrón SkateDS, v2.5.13). */
        '<div class="lds-login-bloque">' +
        '<h3 class="lds-login-bloque-tit" data-i18n="free_titulo">' +
        "\u00bfNO TIENES CUENTA PRO? Prueba gratuita de 7 d\u00edas</h3>" +
        '<p class="lds-login-nota" data-i18n="free_mensaje">' +
        "Si el correo es v\u00e1lido, recibir\u00e1s un c\u00f3digo de 6 cifras para abrir la prueba.</p>" +
        '<div class="lds-login-campo">' +
        '<label class="lds-login-label" for="lds-free-email" data-i18n="free_correo">' +
        "Correo para la prueba gratuita</label>" +
        '<div class="lds-login-fila-campo">' +
        '<input id="lds-free-email" type="email" class="lds-login-input" autocomplete="email" ' +
        'data-i18n-placeholder="free_ph_correo" placeholder="tu@correo">' +
        '<button id="lds-free-enviar" class="lds-login-btn lds-login-btn--oro lds-login-btn--alineado" ' +
        'data-i18n="free_enviar">Enviarme un c\u00f3digo</button>' +
        "</div></div>" +
        '<div id="lds-free-codigo-zona" style="display:none">' +
        '<div class="lds-login-campo">' +
        '<label class="lds-login-label" for="lds-free-codigo" data-i18n="free_codigo">' +
        "C\u00f3digo del correo</label>" +
        '<div class="lds-login-fila-campo">' +
        '<input id="lds-free-codigo" class="lds-login-input" inputmode="numeric" ' +
        'autocomplete="one-time-code" maxlength="10" data-i18n-placeholder="free_ph_codigo" ' +
        'placeholder="6 cifras del correo">' +
        '<button id="lds-free-verificar" class="lds-login-btn lds-login-btn--principal lds-login-btn--alineado" ' +
        'data-i18n="free_verificar">Verificar y entrar</button>' +
        "</div></div>" +
        '<p><a id="lds-free-reenviar" class="lds-login-enlace" href="#" ' +
        'data-i18n="free_reenviar">Enviar otro c\u00f3digo</a></p>' +
        "</div>" +
        '<p id="lds-free-mensaje" class="lds-login-aviso"></p>' +
        '<button id="lds-login-free" class="lds-login-btn lds-login-btn--oro" ' +
        'data-i18n="auth_free_btn">Entrar como Free</button>' +
        "</div>" +

        /* Activación de licencia Pro. */
        '<div class="lds-login-bloque">' +
        '<div class="lds-login-sep"><span data-i18n="auth_o">o</span></div>' +
        '<h3 class="lds-login-bloque-tit" data-i18n="auth_clave_pro">Clave Pro</h3>' +
        '<div class="lds-login-fila-campo">' +
        '<input id="lds-login-pro" class="lds-login-input" autocomplete="off" ' +
        'data-i18n-placeholder="auth_ph_pro" placeholder="Clave Pro (LDS-\u2026)">' +
        '<button id="lds-login-activar" class="lds-login-btn lds-login-btn--oro lds-login-btn--alineado" ' +
        'data-i18n="auth_activar_pro">Activar Pro</button>' +
        "</div>" +
        '<p class="lds-login-nota" data-i18n="auth_nota_pro">Para activar una clave Pro,' +
        " escribe tambi\u00e9n tu usuario y contrase\u00f1a.</p>" +
        "</div>" +
        '</div>' +
        /* Pie de página: atribución a DetectStudio con enlace de correo. */
        '<div class="lds-login-pie">' +
        '<small>' +
        _t('created_by').replace('DetectStudio', '<a href="mailto:detect.studio.pro@gmail.com">DetectStudio</a>') +
        '</small>' +
        '</div>' +
        '</div></div>';
      document.body.appendChild(v);
      /* v2.5.17: el selector de idioma se pinta AHORA que el contenedor
         existe (hacerlo antes no encontraba el elemento). Se pinta en cada
         muestra de la pantalla de acceso, así que también aparece cuando la
         sesión caduca o el usuario cierra sesión. */
      if (window.i18n && window.i18n.pintarSelectorIdiomaUI) {
        window.i18n.pintarSelectorIdiomaUI($("zona-idioma-login"));
      }
      /* Traducir esta pantalla con el idioma activo: se acaba de crear, después
         de que i18n pintara el DOM estático, así que si no, sus textos se
         quedarían con el reserva en español hasta cambiar de idioma. */
      if (window.i18n && window.i18n.aplicarDOM) {
        try { window.i18n.aplicarDOM(v); } catch (e) { /* sin i18n: se ve el reserva */ }
      }
      function entrar() {
        var u = $("lds-login-user").value.trim();
        var c = $("lds-login-pass").value;
        var err = $("lds-login-error");
        err.textContent = "";
        if (!u || !c) { err.textContent = T("auth_error_vacios"); return; }
        api("/api/auth/login", { method: "POST",
          body: JSON.stringify({ usuario: u, contrasena: c }) })
          .then(function (r) {
            if (r.status === 200 && r.datos.ok) {
              var clavePro = $("lds-login-pro").value.trim();
              var terminar = function () {
                v.remove();
                mostrarApp();
                aplicarSesion(r.datos.usuario, r.datos.rol, r.datos.identidad,
                           r.datos.prueba, r.datos.pro, r.datos.pago);
              };
              if (clavePro) {
                return api("/api/auth/activar-pro", { method: "POST",
                  body: JSON.stringify({ clave: clavePro }) })
                  .then(function (r2) {
                    if (!(r2.datos && r2.datos.ok)) {
                      err.textContent = T("auth_clave_invalida", { motivo: 
                            ((r2.datos && r2.datos.error) || T("auth_clave_no_valida")) });
                      return;
                    }
                    terminar();
                  });
              }
              terminar();
            } else {
              err.textContent = (r.datos && r.datos.error) || T("auth_error");
            }
          })
          .catch(function () {
            err.textContent = T("auth_sin_conexion");
          });
      }
      $("lds-login-btn").addEventListener("click", entrar);
      /* v2.7.0 Bloque C: Enter accede igual que el boton; la
         autenticacion (entrar) no cambia. */
      var forma = $("lds-login-form");
      if (forma) forma.addEventListener("submit", function (e) {
        e.preventDefault();
        entrar();
      });
      /* ── Prueba gratuita (v2.5.13, patrón SkateDS) ───────────────
         El dispositivo es un identificador aleatorio y persistente en este
         navegador: ata la prueba sin guardar ningún dato personal. */
      function dispositivo() {
        try {
          var d = localStorage.getItem("lds.dispositivo");
          if (!d) {
            d = "d_" + Math.random().toString(36).slice(2) +
                Date.now().toString(36);
            localStorage.setItem("lds.dispositivo", d);
          }
          return d;
        } catch (e) { return ""; }
      }
      function freeMsg(t) { $("lds-free-mensaje").textContent = t || ""; }
      /* El aviso se escribe en las dos zonas: el historrórico
         #lds-login-error (no se toca su comportamiento) y el de la columna
         derecha, que es donde está el botón que lo provoca. */
      function freeErr(t) {
        $("lds-login-error").textContent = t || "";
        var der = $("lds-login-error-der");
        if (der) der.textContent = t || "";
      }
      $("lds-free-enviar").addEventListener("click", function () {
        var email = $("lds-free-email").value.trim();
        freeErr(""); freeMsg("");
        if (!email) { freeMsg(T("free_sin_correo")); return; }
        freeMsg(T("free_enviando"));
        api("/api/auth/free/solicitar", { method: "POST",
          body: JSON.stringify({ email: email, dispositivo: dispositivo() }) })
          .then(function (r) {
            if (r.status === 200 && r.datos && r.datos.ok) {
              $("lds-free-codigo-zona").style.display = "block";
              freeMsg(r.datos.pendiente_correo
                ? "El servidor tiene el correo DESACTIVADO: configura el SMTP en "
                  + "Administración para recibir códigos. Hasta entonces puedes "
                  + "probar con el botón de prueba sin correo."
                : (r.datos.mensaje || T("free_revisa")));
              if (r.datos.access_token) freeEntrar(r.datos.access_token);
            } else {
              freeMsg((r.datos && r.datos.error) || T("free_error_inicio"));
            }
          })
          .catch(function () { freeMsg(T("auth_sin_conexion")); });
      });
      $("lds-free-reenviar").addEventListener("click", function (e) {
        e.preventDefault();
        $("lds-free-enviar").click();
      });
      /* Prueba ya verificada que se recupera desde un dispositivo conocido:
         el servidor canjea un token de UN SOLO uso; el usuario_id nunca viaja
         desde el navegador (mismo diseño que SkateDS). */
      function freeEntrar(token) {
        api("/api/auth/free/entrar", { method: "POST",
          body: JSON.stringify({ access_token: token,
                                 dispositivo: dispositivo() }) })
          .then(function (r) {
            if (r.status === 200 && r.datos && r.datos.ok) {
              v.remove();
              mostrarApp();
              aplicarSesion(r.datos.usuario, r.datos.rol, r.datos.identidad,
                           r.datos.prueba, r.datos.pro, r.datos.pago);
            } else {
              freeMsg((r.datos && r.datos.error) || T("free_error_entrar"));
            }
          })
          .catch(function () { freeMsg(T("auth_sin_conexion")); });
      }
      $("lds-free-verificar").addEventListener("click", function () {
        var email = $("lds-free-email").value.trim();
        var codigo = $("lds-free-codigo").value.trim();
        freeErr(""); freeMsg("");
        if (!email || !codigo) { freeMsg(T("free_falta_codigo")); return; }
        freeMsg(T("free_comprobando"));
        api("/api/auth/free/verificar", { method: "POST",
          body: JSON.stringify({ email: email, codigo: codigo,
                                 dispositivo: dispositivo() }) })
          .then(function (r) {
            if (r.status === 200 && r.datos && r.datos.ok) {
              v.remove();
              mostrarApp();
              aplicarSesion(r.datos.usuario, r.datos.rol, r.datos.identidad,
                           r.datos.prueba, r.datos.pro, r.datos.pago);
            } else {
              freeMsg((r.datos && r.datos.error) || T("free_codigo_no_valido"));
            }
          })
          .catch(function () { freeMsg(T("auth_sin_conexion")); });
      });
      // Acceso Free (tier gratuito, sin cuenta): sesión de rol «free».
      function entrarFree() {
        var err = $("lds-login-error");
        err.textContent = "";
        /* La prueba sin correo se ata a este dispositivo (v2.5.13) y caduca a
           los 7 días, igual que la verificada por correo. */
        api("/api/auth/invitado", { method: "POST",
          body: JSON.stringify({ dispositivo: dispositivo() }) })
          .then(function (r) {
            if (r.status === 200 && r.datos && r.datos.ok) {
              v.remove();
              mostrarApp();
              aplicarSesion(r.datos.usuario, r.datos.rol, r.datos.identidad,
                           r.datos.prueba, r.datos.pro, r.datos.pago);
            } else {
              err.textContent = (r.datos && r.datos.error) ||
                T("auth_error_free");
            }
          })
          .catch(function () {
            err.textContent = T("auth_sin_conexion");
          });
      }
      $("lds-login-free").addEventListener("click", entrarFree);
      /* Enter en el campo de usuario pasa a la contraseña sin enviar todavía
         el formulario; Enter en la contraseña sí accede (submit del form). */
      $("lds-login-user").addEventListener("keydown", function (e) {
        if (e.key === "Enter") {
          e.preventDefault();
          $("lds-login-pass").focus();
        }
      });
      $("lds-login-activar").addEventListener("click", entrar);
      /* v2.7.0 Bloque C: Enter accede igual que el boton; la
         autenticacion (entrar) no cambia. */
      /* ── mostrar/ocultar contraseña (v3.7.0) ───────────────────────────
         Un botón dentro del campo: alterna el tipo y lo dice por aria-pressed
         para que un lector de pantalla lo anuncie correctamente. */
      var ojo = $("lds-login-ojo");
      var campoPass = $("lds-login-pass");
      if (ojo && campoPass) {
        ojo.addEventListener("click", function () {
          var oculta = campoPass.type === "password";
          campoPass.type = oculta ? "text" : "password";
          ojo.setAttribute("aria-pressed", oculta ? "true" : "false");
          ojo.textContent = oculta ? "\uD83D\uDE48" : "\uD83D\uDC41";
          ojo.title = T(oculta ? "tt_ocultar_pass" : "tt_mostrar_pass");
          ojo.setAttribute("data-i18n-title",
                           oculta ? "tt_ocultar_pass" : "tt_mostrar_pass");
          try { campoPass.focus(); } catch (e) { /* sin foco: no pasa nada */ }
        });
      }

      /* ── recordar sesión (v3.7.0) ───────────────────────────────────────
         Guarda el usuario en este dispositivo para no volver a escribirlo.
         La sesión del servidor dura 30 días en todos los casos; esto solo
         recuerda el NOMBRE, y el usuario puede borrarlo en cualquier momento
         cerrando sesión. */
      var recuerda = $("lds-login-recordar");
      var CLARO = "lds.recordar.usuario";
      function aplicarRecordado() {
        var u = $("lds-login-user");
        if (!recuerda || !u) return;
        var guardado = "";
        try { guardado = localStorage.getItem(CLARO) || ""; } catch (e) { /* sin storage */ }
        if (guardado) {
          u.value = guardado;
          recuerda.checked = true;
        } else {
          recuerda.checked = false;
        }
      }
      if (recuerda) {
        recuerda.addEventListener("change", function () {
          var u = $("lds-login-user");
          try {
            if (recuerda.checked && u && u.value.trim()) {
              localStorage.setItem(CLARO, u.value.trim());
            } else {
              localStorage.removeItem(CLARO);
            }
          } catch (e) { /* sin storage: la app sigue funcionando igual */ }
        });
      }
      aplicarRecordado();

      /* ── vistas: acceso / recuperar / cambiar con enlace ── */
      function tokenDelCampo() {
        var bruto = $("lds-reset-token").value.trim();
        var i = bruto.indexOf("?recuperar=");
        if (i >= 0) return bruto.slice(i + 11).split(/[#&\s]/)[0];
        return bruto;
      }
      $("lds-login-olvide").addEventListener("click", function (e) {
        e.preventDefault();
        $("lds-login-error").textContent = "";
        vista("recuperar");
      });
      $("lds-rec-volver").addEventListener("click", function (e) {
        e.preventDefault(); vista("acceso");
      });
      $("lds-reset-volver").addEventListener("click", function (e) {
        e.preventDefault(); vista("acceso");
      });
      $("lds-rec-enviar").addEventListener("click", function () {
        var correo = $("lds-rec-email").value.trim();
        var m = $("lds-rec-mensaje");
        if (!correo) { m.style.color = "#b91c1c"; m.textContent = T("rec_sin_correo"); return; }
        m.style.color = "#475569";
        m.textContent = T("rec_enviando");
        api("/api/auth/recuperar/solicitar",
            { method: "POST", body: JSON.stringify({ email: correo }) })
          .then(function (r) {
            var d = r.datos || {};
            m.style.color = "#475569";
            m.textContent = d.mensaje || T("auth_rec_mensaje");
            if (d.pendiente_correo) {
              m.innerHTML += "<br>" + T("auth_rec_pendiente_nota");
            }
            if (d.sin_contrasena) {
              m.innerHTML += "<br>" + T("auth_rec_proveedor_nota");
            }
            /* Pasa a la pantalla del código: se recuerda el correo para poder
               reenviarlo y validarlo sin escribirlo otra vez. */
            if (!d.fallo_envio && !d.pendiente_correo) {
              window.__ldsRecCorreo = correo;
              $("lds-codigo-mensaje").textContent = "";
              $("lds-codigo-form").style.display = "none";
              $("lds-codigo-valor").value = "";
              vista("codigo");
            }
          })
          .catch(function () { m.style.color = "#b91c1c"; m.textContent = T("auth_sin_conexion"); });
      });
      $("lds-codigo-volver").addEventListener("click", function (e) {
        e.preventDefault(); vista("acceso");
      });
      $("lds-codigo-reenviar").addEventListener("click", function () {
        var correo = window.__ldsRecCorreo || $("lds-rec-email").value.trim();
        var m = $("lds-codigo-mensaje");
        if (!correo) { vista("recuperar"); return; }
        m.style.color = "#475569";
        m.textContent = T("rec_enviando");
        api("/api/auth/recuperar/solicitar",
            { method: "POST", body: JSON.stringify({ email: correo }) })
          .then(function (r) {
            var d = r.datos || {};
            m.style.color = d.fallo_envio ? "#b91c1c" : "#475569";
            m.textContent = d.mensaje || T("auth_rec_mensaje");
          })
          .catch(function () { m.style.color = "#b91c1c"; m.textContent = T("auth_sin_conexion"); });
      });
      $("lds-codigo-verificar").addEventListener("click", function () {
        var correo = window.__ldsRecCorreo || $("lds-rec-email").value.trim();
        var cifras = $("lds-codigo-valor").value.replace(/\D/g, "");
        var m = $("lds-codigo-mensaje");
        if (cifras.length !== 6) {
          m.style.color = "#b91c1c";
          m.textContent = T("auth_rec_codigo_lbl") + ": " + T("reset_falta_token");
          return;
        }
        m.style.color = "#475569";
        m.textContent = T("free_comprobando");
        api("/api/auth/recuperar/verificar",
            { method: "POST",
              body: JSON.stringify({ email: correo, codigo: cifras }) })
          .then(function (r) {
            var d = r.datos || {};
            if (!d.ok) {
              m.style.color = "#b91c1c";
              m.textContent = d.error || T("free_codigo_no_valido");
              return;
            }
            m.style.color = "#2e7d32";
            m.textContent = d.mensaje;
            window.__ldsRecCodigo = cifras;
            $("lds-codigo-form").style.display = "";
            $("lds-codigo-pw").focus();
          })
          .catch(function () { m.style.color = "#b91c1c"; m.textContent = T("auth_sin_conexion"); });
      });
      $("lds-codigo-guardar").addEventListener("click", function () {
        var m = $("lds-codigo-guardar-msg");
        var pw = $("lds-codigo-pw").value;
        var pw2 = $("lds-codigo-pw2").value;
        if (pw.length < 8) {
          m.style.color = "#b91c1c"; m.textContent = T("reset_pw_corta"); return;
        }
        if (pw !== pw2) {
          m.style.color = "#b91c1c"; m.textContent = T("cuenta_pw_no_coincide"); return;
        }
        m.style.color = "#475569";
        m.textContent = T("reset_cambiando");
        api("/api/auth/recuperar/confirmar",
            { method: "POST", body: JSON.stringify({
                email: window.__ldsRecCorreo,
                token: window.__ldsRecCodigo, nueva: pw, repetir: pw2 }) })
          .then(function (r) {
            var d = r.datos || {};
            if (!d.ok) {
              m.style.color = "#b91c1c";
              m.textContent = d.error || T("reset_error_enlace");
              return;
            }
            $("lds-codigo-pw").value = "";
            $("lds-codigo-pw2").value = "";
            vista("hecho");
          })
          .catch(function () { m.style.color = "#b91c1c"; m.textContent = T("auth_sin_conexion"); });
      });
      $("lds-reset-ok-btn").addEventListener("click", function () {
        vista("acceso");
      });
      $("lds-reset-enviar").addEventListener("click", function () {
        var token = tokenDelCampo();
        var m = $("lds-reset-mensaje");
        if (!token) { m.style.color = "#b91c1c"; m.textContent = T("reset_falta_token"); return; }
        var pw = $("lds-reset-pw").value;
        if (pw.length < 8) { m.style.color = "#b91c1c"; m.textContent = T("reset_pw_corta"); return; }
        m.style.color = "#475569";
        m.textContent = T("reset_cambiando");
        api("/api/auth/recuperar/confirmar",
            { method: "POST", body: JSON.stringify({ token: token, nueva: pw }) })
          .then(function (r) {
            m.style.color = (r.datos && r.datos.ok) ? "#2e7d32" : "#b91c1c";
            m.textContent = (r.datos && r.datos.ok)
              ? T("reset_ok")
              : T("reset_error") + ((r.datos && r.datos.error) || T("reset_error_enlace"));
            if (r.datos && r.datos.ok) {
              setTimeout(function () { vista("acceso"); }, 2500);
            }
          })
          .catch(function () { m.textContent = T("auth_sin_conexion"); });
      });

      pintarOAuthLogin();
     }

     /* ── Google / Microsoft: estado real y botones honestos ──
        Un proveedor solo aparece si el servidor lo tiene configurado; si no hay
        ninguno, la zona entera se oculta (el usuario no ve avisos de proveedores
        «pendiente»). Se puede volver a llamar tras cambiar credenciales. */
     function pintarOAuthLogin() {
       api("/api/auth/oauth/estado").then(function (r) {
         if (r.datos && r.datos.proveedores) proveedores = r.datos.proveedores;
         proveedores.smtp = !!(r.datos && r.datos.smtp);
         var zona = $("lds-oauth-zona");
         var google = !!proveedores.google;
         var microsoft = !!proveedores.microsoft;
         if (zona) zona.style.display = (google || microsoft) ? "" : "none";
         var bg = $("lds-oauth-google");
         if (bg) {
           bg.style.display = google ? "" : "none";
           if (google) {
             bg.onclick = function () { location.href = "/api/auth/oauth/google/inicio"; };
           }
         }
         var bm = $("lds-oauth-microsoft");
         if (bm) {
           bm.style.display = microsoft ? "" : "none";
           if (microsoft) {
             bm.onclick = function () { location.href = "/api/auth/oauth/microsoft/inicio"; };
           }
         }
       });
     }
    if (mensaje) {
      var err = $("lds-login-error");
      if (err) err.textContent = mensaje;
    }
    // Enlace de recuperación abierto desde el correo: se muestra directamente
    // el paso de la contraseña nueva, con el token ya puesto (el enlace y el
    // código de 6 cifras son equivalentes para el servidor).
    var mRec = /[?&]recuperar=([0-9a-f]+)/.exec(location.search || "");
    if (mRec && $("lds-reset-token")) {
      $("lds-reset-token").value = mRec[1];
      vista("reset");
      return;
    }
    $("lds-login-user").focus();
  }

  /* Retorno de Google/Apple: #auth=vale|error|aviso|vinculado&motivo=… */
  function tratarRetornoOAuth() {
    var h = location.hash || "";
    if (h.indexOf("#auth=") !== 0) return false;
    var params = {};
    h.slice(7).split("&").forEach(function (par) {
      var kv = par.split("=");
      params[kv[0]] = decodeURIComponent(kv.slice(1).join("=") || "");
    });
    history.replaceState(null, "", location.pathname);
    if (params.auth === "vale") {
      location.reload();               // la cookie de sesi\u00f3n ya est\u00e1 puesta
      return true;
    }
    if (params.auth === "vinculado") {
      // venía de «Mi cuenta»: se refrescan los métodos de la ventana abierta
      if ($("lds-cuenta")) abrirCuenta(true);
      return true;
    }
    if (params.auth === "error" || params.auth === "aviso") {
      mostrarLogin(params.motivo || "No se pudo completar el acceso.");
      return true;
    }
    return false;
  }

  /* ---------------------------------------------------------------
     MI CUENTA — una ventana propia (por identidad, no de servidor):
     métodos de acceso (contraseña, Google, Apple), vincular/desvincular
     y cambiar contraseña. Disponible para Free, Pro y Admin.
     --------------------------------------------------------------- */
  function filaMetodo(nombre, estado, accion) {
    return "<div style='display:flex;justify-content:space-between;align-items:center;" +
      "padding:5px 0;border-bottom:1px solid #e0d5c3'><span style='font-size:13.5px'>" +
      "<b>" + nombre + "</b> \u00b7 <span style='color:#64748b'>" + estado + "</span></span>" +
      (accion || "") + "</div>";
  }

  function pintarMetodos() {
    var caja = $("lds-cuenta-metodos");
    if (!caja) return;
    caja.textContent = "Consultando\u2026";
    api("/api/auth/metodos").then(function (r) {
      if (r.status !== 200) { caja.textContent = T("cuenta_sin_acceso"); return; }
      var d = r.datos || {};
      var filas = [];
      filas.push(filaMetodo(T('cuenta_metodo_contrasena'),
        d.metodos && d.metodos.password
        ? T('cuenta_activa') : T('cuenta_sin_definir'), null));
      ["google", "microsoft", "apple"].forEach(function (p) {
        var nombre = p === "google" ? T('cuenta_metodo_google')
          : p === "microsoft" ? T('cuenta_metodo_microsoft')
          : T('cuenta_metodo_apple');
        var sub = d.metodos ? d.metodos[p] : null;
        var accion = sub
          ? '<button class="lds-btn2" data-des="' + p + '">' + T('cuenta_desvincular') + '</button>'
          : (d.proveedores && d.proveedores[p]
              ? '<button class="lds-btn" data-vinc="' + p + '">' + T('cuenta_vincular') + '</button>'
              : '<span style="font-size:12px;color:#6d4c41">' + T('cuenta_no_config') + '</span>');
        filas.push(filaMetodo(nombre,
          sub ? T('cuenta_vinculada') : T('cuenta_sin_vincular'), accion));
      });
      caja.innerHTML = filas.join("");
      /* Bloque de contrase\u00f1a seg\u00fan exista o no: las cuentas creadas por
         Google/Apple no tienen contrase\u00f1a y aqu\u00ed pueden DEFINIRLA (m\u00e9todo
         alternativo de acceso). Las dem\u00e1s la cambian. */
      var conContrasena = !!(d.metodos && d.metodos.password);
      var titulo = $("lds-pw-titulo");
      if (titulo) titulo.textContent = conContrasena
        ? T('cuenta_cambiar_pw')
        : T('cuenta_definir_pw');
      var bloque = $("lds-cuenta-pw");
      if (bloque) {
        var estiloInput = "flex:1;min-width:150px;padding:8px 10px;" +
          "border:1px solid #d7ccc8;border-radius:7px";
        bloque.innerHTML =
                    /* v2.7.0 Bloque C: form real (aviso de consola) */
          '<form onsubmit="return false" style="display:flex;gap:8px;flex-wrap:wrap;flex:1;min-width:150px">' +
          '<input id="lds-pw-actual" type="password" autocomplete="current-password" '
          + 'placeholder="' + T('cuenta_pw_actual') + '" ' +
          (conContrasena
            ? 'style="' + estiloInput + '"'
            : 'style="display:none"') + ">" +
          '<input id="lds-pw-nueva" type="password" autocomplete="new-password" '
          + 'placeholder="' + T('cuenta_pw_nueva') + '" ' +
          'style="' + estiloInput + '">' +
          '<button id="lds-pw-guardar" data-tipo="' +
          (conContrasena ? "cambiar" : "definir") + '" class="lds-btn2" ' +
          'style="border:1px solid ' + ORO + ';border-radius:7px;padding:8px 12px;' +
          "background:#fff;color:" + MARRON + ';font-weight:600;cursor:pointer">' +
          (conContrasena ? T('btn_guardar') : T('cuenta_definir')) + "</button></form>";
        bloque.style.cssText = "display:flex;gap:8px;flex-wrap:wrap";
        $("lds-pw-guardar").addEventListener("click", function () {
          var tipo = this.getAttribute("data-tipo") || "cambiar";
          var av = $("lds-pw-aviso");
          var actualCampo = $("lds-pw-actual");
          var actual = actualCampo ? actualCampo.value : "";
          var nueva = $("lds-pw-nueva").value;
          if (nueva.length < 8) {
            av.style.color = "#b91c1c";
            av.textContent = "La contrase\u00f1a nueva debe tener al menos 8 caracteres.";
            return;
          }
          api("/api/auth/cambiar-contrasena", { method: "POST",
            body: JSON.stringify({ actual: actual, nueva: nueva }) })
            .then(function (r) {
              av.style.color = r.datos.ok ? "#2e7d32" : "#b91c1c";
              av.textContent = r.datos.ok
                ? (tipo === "definir" ? "Contrase\u00f1a definida."
                                      : "Contrase\u00f1a cambiada.") +
                  " Las dem\u00e1s sesiones se han cerrado por seguridad."
                : "No se pudo " + (tipo === "definir" ? "definir" : "cambiar") +
                  ": " + (r.datos.error || "error");
              if (r.datos.ok) {
                if (actualCampo) actualCampo.value = "";
                $("lds-pw-nueva").value = "";
                pintarMetodos();
              }
            });
        });
      }
      caja.querySelectorAll("[data-vinc]").forEach(function (b) {
        b.addEventListener("click", function () {
          location.href = "/api/auth/oauth/" + b.getAttribute("data-vinc") + "/inicio";
        });
      });
      caja.querySelectorAll("[data-des]").forEach(function (b) {
        b.addEventListener("click", function () {
          var p = b.getAttribute("data-des");
          if (!confirm("\u00bfDesvincular " + p + " de tu cuenta?")) return;
          fetchOriginal("/api/auth/vinculos/" + p, { method: "DELETE" })
            .then(function (r) { return r.json(); })
            .then(function () {
              if (typeof window.__ldsCerrarSesionDatos === "function") { /* nada */ }
              pintarMetodos();
            });
        });
      });
      function fila(nombre, estado, accion) {
        return "<div style='display:flex;justify-content:space-between;align-items:center;" +
          "padding:5px 0;border-bottom:1px solid #e0d5c3'><span style='font-size:13.5px'>" +
          "<b>" + nombre + "</b> \u00b7 <span style='color:#64748b'>" + estado + "</span></span>" +
          (accion || "") + "</div>";
      }
    });
  }

  function abrirCuenta(soloRefresco) {
    if (!soloRefresco) {
      var viejo = $("lds-cuenta");
      if (viejo) viejo.remove();
      var fondo = document.createElement("div");
      fondo.id = "lds-cuenta";
      fondo.style.cssText = "position:fixed;inset:0;background:rgba(62,39,35,.45);" +
        "display:flex;align-items:center;justify-content:center;z-index:99997;font-family:inherit";
      fondo.innerHTML =
        '<div style="width:min(460px,94vw);border-radius:14px;overflow:hidden;background:#fff;' +
        'box-shadow:0 24px 70px rgba(62,39,35,.35)">' +
        '<div style="background:linear-gradient(160deg,' + MARRON_CLARO + "," + MARRON + ");" +
        'padding:16px 20px;color:' + CREMA + ';display:flex;justify-content:space-between;' +
        'align-items:center"><h2 style="margin:0;font-size:18px">' + T('cuenta_pestana') + '</h2>' +
        '<span id="lds-cuenta-x" style="cursor:pointer;font-size:24px;line-height:1">&times;</span></div>' +
        '<div style="padding:18px 20px 22px">' +
        '<p id="lds-cuenta-info" style="font-size:13.5px;color:' + MARRON + ';margin:0 0 10px"></p>' +
        '<h3 style="color:' + MARRON + ';font-size:15px;margin:12px 0 6px">' + T('cuenta_nombre') + '</h3>' +
        '<div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center">' +
        '<input id="lds-cuenta-nombre" maxlength="40" autocomplete="off" ' +
        'data-i18n-placeholder="cuenta_nombre_ph" placeholder="tu nombre" ' +
        'style="flex:1;min-width:160px;padding:8px 10px;border:1px solid #d7ccc8;border-radius:7px">' +
        '<button id="lds-nombre-guardar" class="lds-btn2" style="border:1px solid ' + ORO + ';' +
        'border-radius:7px;padding:8px 12px;background:#fff;color:' + MARRON + ';' +
        'font-weight:600;cursor:pointer">' + T('cuenta_nombre_guardar') + '</button>' +
        '</div>' +
        '<p id="lds-nombre-aviso" style="font-size:12.5px;margin:6px 0 0;min-height:16px"></p>' +
        '<h3 style="color:' + MARRON + ';font-size:15px;margin:16px 0 6px">' + T('cuenta_metodos') + '</h3>' +
        '<div id="lds-cuenta-metodos"></div>' +
        '<p style="font-size:12px;color:#6d4c41;margin:8px 0 0">' + T('cuenta_oauth_texto') + '</p>' +
        '<h3 style="color:' + MARRON + ';font-size:15px;margin:16px 0 6px" ' +
        'id="lds-pw-titulo">' + T('cuenta_contrasena') + '</h3>' +
        '<div id="lds-cuenta-pw"></div>' +
        '<p id="lds-pw-aviso" style="font-size:12.5px;margin:8px 0 0;min-height:16px"></p>' +
        '<h3 style="color:' + MARRON + ';font-size:15px;margin:16px 0 6px">' + T('cuenta_sesiones') + '</h3>' +
        '<button id="lds-cerrar-sesiones" class="lds-btn2" style="border:1px solid ' + ORO + ';' +
        'border-radius:7px;padding:8px 12px;background:#fff;color:' + MARRON + ';font-weight:600;cursor:pointer">' +
        T('cuenta_cerrar_otros') + '</button>' +
        '<p id="lds-sesiones-aviso" style="font-size:12.5px;margin:8px 0 0;min-height:16px"></p>' +
        "</div></div>";
      document.body.appendChild(fondo);
      fondo.addEventListener("click", function (e) {
        if (e.target === fondo) fondo.remove();
      });
      $("lds-cuenta-x").addEventListener("click", function () { fondo.remove(); });
      document.addEventListener("keydown", function cerrarEsc(e) {
        if (e.key === "Escape") {
          fondo.remove();
          document.removeEventListener("keydown", cerrarEsc);
        }
      });
      /* El bot\u00f3n de contrase\u00f1a lo construye pintarMetodos (seg\u00fan la cuenta
         tenga o no contrase\u00f1a); all\u00ed se engancha su manejador. */
      $("lds-nombre-guardar").addEventListener("click", function () {
        var av = $("lds-nombre-aviso");
        var nuevo = $("lds-cuenta-nombre").value.trim();
        av.style.color = "#475569";
        av.textContent = T('srv_cargando');
        api("/api/auth/nombre/disponible?nombre=" +
            encodeURIComponent(nuevo)).then(function (r) {
          if (r.datos && r.datos.disponible === false && r.datos.motivo) {
            /* El servidor manda el motivo exacto, incluido el mensaje de
               «Nombre de usuario ya en uso, prueba otro». */
            av.style.color = "#b91c1c";
            av.textContent = r.datos.motivo;
            return;
          }
          api("/api/auth/nombre", { method: "POST",
              body: JSON.stringify({ nombre: nuevo }) })
            .then(function (r2) {
              av.style.color = r2.datos.ok ? "#2e7d32" : "#b91c1c";
              av.textContent = r2.datos.ok
                ? T('cuenta_nombre_ok')
                : (r2.datos.error || T('cuenta_no_pudo', { error: "error" }));
              if (r2.datos.ok) {
                $("lds-cuenta-nombre").value = r2.datos.usuario;
              }
            });
        });
      });
      $("lds-cerrar-sesiones").addEventListener("click", function () {
        if (!confirm(T('cuenta_confirm_cerrar'))) return;
        api("/api/auth/sesiones/cerrar-todas", { method: "POST", body: "{}" })
          .then(function (r) {
            var av = $("lds-sesiones-aviso");
            av.style.color = r.datos.ok ? "#2e7d32" : "#b91c1c";
            av.textContent = r.datos.ok
              ? T('cuenta_sesiones_ok', { n: (r.datos.sesiones_cerradas || 0) })
              : T('cuenta_no_pudo', { error: (r.datos.error || "error") });
          });
      });
    }
    api("/api/auth/metodos").then(function (r) {
      var info = $("lds-cuenta-info");
      if (info && r.datos) {
        info.innerHTML = T('cuenta_usuario') + ": <b>" + esc(r.datos.usuario) + "</b>" +
          (r.datos.email ? " \u00b7 " + T('cuenta_correo_lbl') + " " + esc(r.datos.email)
           : " \u00b7 " + T('cuenta_sin_correo')) +
          " \u00b7 " + T('cuenta_rol_lbl') + " " + esc(estado.rol);
      }
      /* El campo del nombre arranca con el nombre REAL de la cuenta (el que
         pone el proveedor al crearla): así se puede cambiar sin escribirlo. */
      var campoNombre = $("lds-cuenta-nombre");
      if (campoNombre && r.datos && r.datos.usuario) {
        campoNombre.value = r.datos.usuario;
      }
    });
    pintarMetodos();
  }

  /* ---------------- prueba gratuita: aviso y banner (v2.5.13) --------------
     Patrón SkateDS: el aviso se muestra cuando la prueba ya no sirve, sin
     esconder que los datos siguen intactos. Modal propio para no depender del
     orden de carga de los ficheros. */
  var avisoPruebaVisto = 0;
  /* ═══ Avisos al iniciar sesión ═══════════════════════════════════════
     · Free: recuerda que está en la versión Free y ofrece pedir la Pro.
     · Pro a 7 días de caducar: avisa y explica cómo renovar.
     Se muestran UNA vez por sesión (no durante la navegación) y con el mismo
     estilo discreto del resto de avisos de LibraryDS. */
  var avisoSesionVisto = 0;
  var avisoSesionPintar = null;

  function avisoSesion(claves, alPulsar) {
    /* v3.25.1 · los textos llegan como CLAVES y se traducen al PINTAR, no al
       llamar. Antes se traducían al llamar y, si el diccionario todavía venía
       de camino (la sesión se aplica antes de que i18n acabe de cargar), el
       aviso se quedaba con las claves en crudo: «free_aviso_titulo», medido
       en producción el 08/12/2026. */
    var ahora = Date.now();
    if (ahora - avisoSesionVisto < 4000) return;
    avisoSesionVisto = ahora;
    var viejo = $("lds-aviso-sesion");
    if (viejo) viejo.remove();
    var caja = document.createElement("div");
    caja.id = "lds-aviso-sesion";
    caja.style.cssText = "position:fixed;inset:0;background:rgba(62,39,35,.55);" +
      "display:flex;align-items:center;justify-content:center;z-index:10000;padding:20px";
    caja.innerHTML = '<div style="background:#fff;border-radius:14px;max-width:460px;' +
      'padding:22px 24px;box-shadow:0 24px 70px rgba(62,39,35,.35)">' +
      '<h2 id="lds-aviso-titulo" style="margin:0 0 10px;color:' + MARRON + ';font-size:18px"></h2>' +
      '<p id="lds-aviso-texto" style="font-size:14px;color:#3e2723;line-height:1.5;margin:0 0 16px"></p>' +
      '<div style="display:flex;gap:8px;flex-wrap:wrap">' +
      '<button id="lds-aviso-sesion-accion" style="border:0;border-radius:8px;' +
      'padding:9px 16px;background:' + MARRON + ';color:' + CREMA + ';' +
      'font-weight:600;cursor:pointer"></button>' +
      '<button id="lds-aviso-sesion-cerrar" style="border:1px solid ' + ORO + ';' +
      'border-radius:8px;padding:9px 16px;background:#fff;color:' + MARRON + ';' +
      'font-weight:600;cursor:pointer"></button>' +
      '</div></div>';
    document.body.appendChild(caja);
    var nodos = {
      titulo: $("lds-aviso-titulo"),
      texto: $("lds-aviso-texto"),
      boton: $("lds-aviso-sesion-accion"),
      cerrar: $("lds-aviso-sesion-cerrar")
    };
    function pintar() {
      if (!nodos.titulo) return;
      nodos.titulo.textContent = T(claves.titulo);
      nodos.texto.textContent = T(claves.texto);
      nodos.boton.textContent = T(claves.boton);
      nodos.cerrar.textContent = T(claves.cerrar);
    }
    pintar();
    avisoSesionPintar = pintar;            // el observador lo repinta si hace falta
    $("lds-aviso-sesion-cerrar").addEventListener("click", function () {
      caja.remove();
      avisoSesionPintar = null;
    });
    $("lds-aviso-sesion-accion").addEventListener("click", function () {
      caja.remove();
      avisoSesionPintar = null;
      if (alPulsar) alPulsar();
    });
  }

  /* Un único observador (no uno por aviso): si hay un aviso abierto, se
     repinta cuando el diccionario esté listo o el usuario cambie de idioma. */
  function repintarAvisoSesionSiAbierto() {
    if (avisoSesionPintar) avisoSesionPintar();
  }

  function avisarVersionFree() {
    avisoSesion({ titulo: 'free_aviso_titulo', texto: 'free_aviso_texto',
                  boton: 'free_aviso_boton', cerrar: 'free_aviso_cerrar' },
                function () { abrirSolicitudPro(); });
  }

  function avisarProCaduca(pro) {
    avisoSesion({ titulo: 'pro_aviso_titulo', texto: 'pro_aviso_texto',
                  boton: 'pro_aviso_boton', cerrar: 'pro_aviso_cerrar' },
                function () { abrirSolicitudPro(true); });
  }

  /* ═══ Solicitud de cuenta Pro (petición y aprobación administrativa) ═══ */
  function abrirSolicitudPro(renovacion) {
    var viejo = $("lds-pro-sol");
    if (viejo) viejo.remove();
    var caja = document.createElement("div");
    caja.id = "lds-pro-sol";
    caja.style.cssText = "position:fixed;inset:0;background:rgba(62,39,35,.55);" +
      "display:flex;align-items:center;justify-content:center;z-index:10000;padding:20px";
    caja.innerHTML = '<div style="background:#fff;border-radius:14px;max-width:460px;' +
      'padding:22px 24px;box-shadow:0 24px 70px rgba(62,39,35,.35)">' +
      '<h2 style="margin:0 0 10px;color:' + MARRON + ';font-size:18px">' +
      T(renovacion ? 'pro_renovar' : 'pro_solicitar_titulo') + '</h2>' +
      '<p style="font-size:14px;color:#3e2723;margin:0 0 12px">' +
      T('pro_solicitar_texto') + '</p>' +
      '<p id="lds-pro-sol-msg" style="font-size:13px;margin:0 0 12px;min-height:18px"></p>' +
      '<div style="display:flex;gap:8px;flex-wrap:wrap">' +
      '<a id="lds-pro-pagar" target="_blank" rel="noopener" hidden ' +
      'style="border:0;border-radius:8px;padding:9px 16px;background:' +
      MARRON + ';color:' + CREMA + ';font-weight:600;text-decoration:none">' +
      T('pro_pagar') + '</a>' +
      '<button id="lds-pro-sol-enviar" style="border:0;border-radius:8px;' +
      'padding:9px 16px;background:' + MARRON + ';color:' + CREMA + ';' +
      'font-weight:600;cursor:pointer">' + T('pro_solicitar_enviar') + '</button>' +
      '<button id="lds-pro-sol-cerrar" style="border:1px solid ' + ORO + ';' +
      'border-radius:8px;padding:9px 16px;background:#fff;color:' + MARRON + ';' +
      'font-weight:600;cursor:pointer">' + T('free_aviso_cerrar') + '</button>' +
      '</div></div>';
    document.body.appendChild(caja);
    /* Botó «Pagar»/«Pay»: només amb Payment Link https vàlid del servidor.
       PAYMENT_LINK_PRO és el de LibraryDS Pro 15 €/365 dies. */
    var pago = estado.pago || {};
    var linkPagar = String(pago.payment_link || "");
    if (linkPagar.indexOf("https://") === 0) {
      var btnPagar = $("lds-pro-pagar");
      btnPagar.href = linkPagar +
        (linkPagar.indexOf("?") >= 0 ? "&" : "?") +
        "client_reference_id=" +
        encodeURIComponent(pago.referencia || estado.usuario || "") +
        (pago.email
          ? "&prefilled_email=" + encodeURIComponent(pago.email) : "");
      btnPagar.hidden = false;
    }
    $("lds-pro-sol-cerrar").addEventListener("click", function () { caja.remove(); });
    $("lds-pro-sol-enviar").addEventListener("click", function () {
      this.disabled = true;                       // evita el doble envío
      var msg = $("lds-pro-sol-msg");
      msg.style.color = "#475569";
      msg.textContent = T('srv_cargando');
      api("/api/auth/pro/solicitar", { method: "POST", body: "{}" })
        .then(function (r) {
          msg.style.color = r.datos.ok ? "#2e7d32" : "#b91c1c";
          msg.textContent = r.datos.ok ? T('pro_solicitar_enviada')
                                       : (r.datos.error || T('cuenta_no_pudo',
                                                             { error: "error" }));
          if (r.datos.ok) {
            $("lds-pro-sol-enviar").disabled = true;
            setTimeout(function () { caja.remove(); }, 2200);
          } else {
            $("lds-pro-sol-enviar").disabled = false;
          }
        })
        .catch(function () {
          msg.style.color = "#b91c1c";
          msg.textContent = T('auth_sin_conexion');
          $("lds-pro-sol-enviar").disabled = false;
        });
    });
  }

  function avisarPruebaCaducada() {
    var ahora = Date.now();
    if (ahora - avisoPruebaVisto < 4000) return;      // una vez por ráfaga
    avisoPruebaVisto = ahora;
    var viejo = $("lds-aviso-prueba");
    if (viejo) viejo.remove();
    var caja = document.createElement("div");
    caja.id = "lds-aviso-prueba";
    caja.style.cssText = "position:fixed;inset:0;background:rgba(62,39,35,.55);" +
      "display:flex;align-items:center;justify-content:center;z-index:10000;padding:20px";
    caja.innerHTML = '<div style="background:#fff;border-radius:14px;max-width:440px;' +
      'padding:22px 24px;box-shadow:0 24px 70px rgba(62,39,35,.35)">' +
      '<h2 style="margin:0 0 10px;color:' + MARRON + ';font-size:18px">' +
      "Prueba gratuita finalizada</h2>" +
      '<p style="font-size:14px;color:#475569;margin:0 0 8px">' +
      "Los 7 d\u00edas de prueba han terminado. Tus documentos y an\u00e1lisis " +
      "guardados no se han borrado.</p>" +
      '<p style="font-size:14px;color:#475569;margin:0 0 14px">' +
      "Para seguir usando LibraryDS, activa una clave Pro desde la pantalla de " +
      "acceso.</p>" +
      '<button id="lds-aviso-prueba-cerrar" style="border:0;border-radius:8px;' +
      'padding:9px 16px;background:' + MARRON + ';color:' + CREMA + ';' +
      'font-weight:600;cursor:pointer">Entendido</button></div>';
    document.body.appendChild(caja);
    $("lds-aviso-prueba-cerrar").addEventListener("click", function () {
      caja.remove();
    });
  }

  /* Banner con los días que quedan: Free en prueba y Pro en vigor.
     Mismo tamaño, estilo y comportamiento para los dos (banda discreta); solo
     cambia el texto, que sale de los diccionarios (i18n). */
  function pintarBanda(prueba, pro) {
    var viejo = $("lds-banner-prueba");
    if (viejo) viejo.remove();
    var texto = null;
    if (pro && pro.pro && pro.dias > 0) {
      texto = pro.dias === 1 ? T('pro_banda_1') : T('pro_banda', { dias: pro.dias });
    } else if (prueba && prueba.estado !== "cuenta" && prueba.activa) {
      var dias = Math.ceil((prueba.restante_s || 0) / 86400);
      texto = dias === 1 ? T('free_banner_1') : T('free_banner', { dias: dias });
    }
    if (!texto) return;
    var banner = document.createElement("div");
    banner.id = "lds-banner-prueba";
    banner.style.cssText = "background:#fdf3e3;border-bottom:1px solid #e8d9c0;" +
      "color:#7a5a12;font-size:12.5px;padding:6px 16px;text-align:center";
    banner.textContent = texto;
    var app = document.querySelector(".app-container");
    if (app && app.parentNode) app.parentNode.insertBefore(banner, app);
  }

  /* ---------------- cabecera: badge + pila ⚙️ / Cerrar sesión ---------------- */
  function pintarCabecera() {
    var antiguo = $("lds-sesion-caja");
    if (antiguo) antiguo.remove();
    var antiguaPila = $("lds-pila-admin");
    if (antiguaPila) {
      /* La rueda de administración vive DENTRO de la pila: hay que sacarla
         ANTES de borrarla o desaparece del documento. Defecto real (v2.8.2):
         al cambiar de idioma se repinta la cabecera y el administrador se
         quedaba sin el acceso a Administración. */
      var rueda = $("btn-abrir-admin");
      if (rueda && antiguaPila.contains(rueda)) {
        (antiguaPila.parentNode || document.body)
          .insertBefore(rueda, antiguaPila);
      }
      antiguaPila.remove();
    }

    var adminBtn = $("btn-abrir-admin");
    if (adminBtn) {
      adminBtn.style.display = (estado.rol === "admin") ? "" : "none";
    }
    if (!estado.autenticado) return;

    var destino = document.querySelector(".header-actions");
    if (!destino) return;

    /* Badge de sesión: UNA mención, en crema (visible sobre el marrón).
       Bloque A (v2.5.13): la sesión Free («Invitado») se dice tal cual, para
       que nadie con cuenta propia crea que está dentro de ella. */
    var caja = document.createElement("span");
    caja.id = "lds-sesion-caja";
    caja.style.cssText = "font-size:13px;color:" + CREMA + ";margin-right:10px";
    caja.innerHTML = estado.invitado
      ? T('auth_badge_free_pre') + " · <b style=\"color:#fff\">"
        + T('auth_badge_invitado') + "</b>"
      : T('auth_badge_usuario') + ": <b style=\"color:#fff\">"
        + esc(estado.usuario) + "</b>";
    destino.appendChild(caja);

    /* Pila: «Mi cuenta» (todas las identidades), rueda ⚙️ (solo admin) y
       "Cerrar sesión" debajo (colores de la app). */
    var pila = document.createElement("div");
    pila.id = "lds-pila-admin";
    pila.style.cssText = "display:flex;flex-direction:column;gap:6px;align-items:stretch";
    /* Bloque A (v2.5.13): la sesión Free anónima ofrece «Identificarme», que
       lleva a la pantalla de acceso para entrar con una cuenta propia. Sin
       esto, un admin que acabó en una sesión «Invitado» no veía la rueda y no
       tenía a la vista el camino de vuelta a su cuenta. */
    if (estado.invitado) {
      var identificar = document.createElement("button");
      identificar.id = "lds-btn-identificar";
      identificar.title = T('auth_identificarme_title');
      identificar.className = "lds-btn-cabecera";
      identificar.textContent = T('auth_identificarme');
      identificar.addEventListener("click", function () {
        api("/api/auth/logout", { method: "POST" }).then(function () {
          if (typeof window.__ldsCerrarSesionDatos === "function") {
            window.__ldsCerrarSesionDatos();
          }
          estado.autenticado = false;
          estado.invitado = false;
          mostrarLogin();
        });
      });
      pila.appendChild(identificar);
    }
    var cuenta = document.createElement("button");
    cuenta.id = "lds-btn-cuenta";
    cuenta.title = T('auth_mi_cuenta_title');
    cuenta.className = "lds-btn-cabecera";
    cuenta.textContent = T('auth_mi_cuenta');
    cuenta.addEventListener("click", function () { abrirCuenta(); });
    pila.appendChild(cuenta);
    if (adminBtn) pila.appendChild(adminBtn);
    var salir = document.createElement("button");
    salir.id = "lds-btn-salir";
    salir.title = T('auth_cerrar_sesion');
    salir.className = "lds-btn-cabecera";
    salir.textContent = T('auth_cerrar_sesion');
    pila.appendChild(salir);
    destino.appendChild(pila);
    if (window.i18n && window.i18n.registrar) window.i18n.registrar(pintarCabecera);
    salir.addEventListener("click", function () {
      api("/api/auth/logout", { method: "POST" }).then(function () {
        // Aislamiento: borra los datos de esta identidad del cliente para que
        // la siguiente sesión (otra cuenta o Invitado) no los vea.
        if (typeof window.__ldsCerrarSesionDatos === "function") {
          window.__ldsCerrarSesionDatos();
        }
        estado.autenticado = false;
        estado.invitado = false;
        mostrarLogin(); // pantalla de login independiente
      });
    });

    if (estado.rol === "admin") montarPanelAdmin();

    /* v2.9.2: al cambiar de idioma se RECONSTRUYE el panel de administración
       (sus bloques se componen aquí, no llevan data-i18n) y se repinta la
       cabecera; así Servidor, Correo y el registro quedan en el idioma
       activo sin recargar la página. */
    if (window.i18n && window.i18n.registrar) {
      window.i18n.registrar(function (codigo) {
        if (estado.rol === "admin" && estado.autenticado) montarPanelAdmin();
      });
      /* v3.25.1: el aviso de sesión (Free / Pro a punto de caducar) se repinta
         cuando el diccionario esté listo o cambie el idioma. Sin esto, si la
         sesión se aplicaba antes de que i18n acabara de cargar, el aviso se
         quedaba con las claves en crudo («free_aviso_titulo»). */
      window.i18n.registrar(repintarAvisoSesionSiAbierto);
    }
  }

  function aplicarSesion(usuario, rol, identidad, prueba, pro, pago) {
    estado.autenticado = true;
    estado.usuario = usuario;
    estado.rol = rol;
    // Aislamiento por identidad: cada cuenta tiene su propio espacio de datos
    // en el navegador; la sesión «Invitado» no hereda la sesión anterior.
    // «identidad» la fija el SERVIDOR (api/auth/session, api/auth/invitado):
    // para una sesión anónima es un identificador único, de modo que una
    // sesión anónima nueva no hereda datos de otra caducada (v2.2.0).
    var esInvitado = usuario === "Invitado";
    estado.invitado = esInvitado;
    estado.identidad = identidad || null;
    estado.prueba = (typeof prueba === "object" && prueba) || null;
    estado.pro = (typeof pro === "object" && pro) || null;
    estado.pago = (typeof pago === "object" && pago) || estado.pago || null;
    pintarBanda(estado.prueba, estado.pro);
    if (estado.prueba && !estado.prueba.activa
        && estado.prueba.estado !== "cuenta") {
      avisarPruebaCaducada();
    }
    /* Avisos AL INICIAR SESIÓN (una sola vez, no durante la navegación):
       · Pro a 7 días de caducar: avisa y explica cómo renovar.
       · Free: recuerda que está en la versión Free y le ofrece pedir
         la cuenta Pro (sin mensajes agresivos ni obligación). */
    if (!esInvitado) {
      if (estado.pro && estado.pro.aviso_7_dias) {
        avisarProCaduca(estado.pro);
      } else if (rol === "free") {
        avisarVersionFree();
      }
    }
    if (typeof window.__ldsSesionAplicada === "function") {
      window.__ldsSesionAplicada(usuario, rol, esInvitado, identidad);
    }
    pintarCabecera();
  }

  /* ---------------------------------------------------------------
     PANEL DE LA RUEDA ⚙️ — rediseñado con el estilo de la ventana
     Servidor. Dentro viven: la configuración que ya gestionaba script.js
     (idioma, pestañas…), "Mi cuenta" (cambiar contraseña) y "Servidor"
     (usuarios, claves Pro, IA). Solo para administradores.
     --------------------------------------------------------------- */
  /* v2.9.2: el panel se RECONSTRUYE al cambiar de idioma. Antes el guard
     cortaba la segunda pasada y los bloques de Servidor se quedaban con las
     cadenas del idioma en que se abrieron por primera vez. */
  function montarPanelAdmin() {
    var panel = $("panel-admin");
    if (!panel) return;
    var contenido = panel.querySelector(".panel-content") || panel;
    /* Reconstrucción por cambio de idioma (v2.9.3): se quitan SOLO los
       bloques que crea este fichero (llevan data-bloque-srv), nunca la
       configuración estática del HTML. */
    contenido.querySelectorAll("[data-bloque-srv]").forEach(function (n) {
      n.remove();
    });
    /* El estilo se inserta UNA sola vez (v2.9.6): el bloque se reconstruye
       en cada cambio de idioma, pero la etiqueta <style> no se duplica. */
    var st = document.createElement("style");
    st.id = "lds-panel-estilo";
    st.textContent =
      "#panel-admin{background:#fff;border-radius:14px;box-shadow:" +
      "0 24px 70px rgba(62,39,35,.35);max-width:min(700px,94vw)}" +
      "#panel-admin .panel-header{background:linear-gradient(160deg," +
      MARRON_CLARO + "," + MARRON + ");color:" + CREMA + ";border-radius:14px 14px 0 0}" +
      "#panel-admin .panel-header h2{color:" + CREMA + "}" +
      "#panel-admin .panel-header .modal-close{color:" + CREMA + ";opacity:.9}" +
      "#panel-admin .panel-content{max-height:72vh;overflow:auto;padding:18px 22px 24px}" +
      "#panel-admin h3{color:" + MARRON + ";border-bottom:2px solid " + ORO +
      ";padding-bottom:4px;margin-top:22px}" +
      "#panel-admin .lds-bloque{background:" + CREMA_SOMBRA + ";border:1px solid #e0d5c3;" +
      "border-radius:10px;padding:12px 14px;margin:8px 0}" +
      "#panel-admin .lds-fila{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin:8px 0}" +
      "#panel-admin input,#panel-admin select{padding:7px 9px;border:1px solid #d7ccc8;" +
      "border-radius:7px;background:#fff;color:" + MARRON + "}" +
      "#panel-admin .lds-btn{border:0;border-radius:7px;padding:8px 14px;cursor:pointer;" +
      "font-weight:600;background:" + MARRON + ";color:" + CREMA + "}" +
      "#panel-admin .lds-btn2{border:1px solid " + ORO + ";border-radius:7px;padding:7px 12px;" +
      "cursor:pointer;font-weight:600;background:#fff;color:" + MARRON + "}";
    if (!$("lds-panel-estilo")) document.head.appendChild(st);

    var contenido = panel.querySelector(".panel-content") || panel;

    /* «Mi cuenta» (métodos de acceso y contraseña) vive en su propia ventana
       por identidad (botón «Mi cuenta» de la cabecera): aquí no se duplica. */

    /* — Servidor — */
    var srv = document.createElement("div");
    srv.dataset.bloqueSrv = "1";
    srv.innerHTML = "<h3>\uD83D\uDEE1\uFE0F " + T('srv_titulo') + "</h3>" +
      /* v3.23.2 · la línea de estado lleva los idiomas de la interfaz: que
         envuelva en cualquier punto antes de salirse del cuadro. */
      '<p id="lds-srv-estado" style="color:#64748b;font-size:13px;margin:4px 0 8px;'
      + 'overflow-wrap:anywhere">'
      + T('srv_cargando') + '</p>' +
      '<div class="lds-bloque"><b style="font-size:13px;color:' + MARRON + '">'
      + T('srv_usuarios') + '</b>' +
      '<div id="lds-srv-usuarios" style="margin-top:6px"></div>' +
      '<div class="lds-fila">' +
            '<form onsubmit="return false" style="display:flex;gap:8px;flex-wrap:wrap;flex:1">' +   /* v2.7.0 Bloque C */
      '<input id="lds-nu-usuario" autocomplete="username" '
      + 'placeholder="' + T('srv_ph_usuario') + '">' +
      '<input id="lds-nu-contrasena" type="password" autocomplete="new-password" '
      + 'placeholder="' + T('srv_ph_contrasena') + '">' +
      '<input id="lds-nu-email" type="email" autocomplete="off" '
      + 'placeholder="' + T('srv_ph_correo_nuevo') + '">' +
      '<select id="lds-nu-rol" aria-label="' + T('srv_rol_nuevo') + '">' +
      '<option value="free">free</option>' +
      '<option value="pro">pro</option><option value="admin">admin</option></select>' +
      '<button id="lds-nu-crear" class="lds-btn">' + T('btn_crear')
      + '</button></form></div></div>' +
      '<div class="lds-bloque"><b style="font-size:13px;color:' + MARRON + '">'
      + T('srv_claves_pro') + '</b>' +
      '<div id="lds-srv-claves" style="margin-top:6px"></div>' +
      '<div class="lds-fila">' +
      '<button id="lds-clave-gen" class="lds-btn2">' + T('srv_generar_clave')
      + '</button>' +
      '<span id="lds-clave-nueva" style="font-family:monospace;font-size:13px"></span></div></div>' +
      '<div class="lds-bloque"><b style="font-size:13px;color:' + MARRON + '">'
      + T('srv_ia_groq') + '</b>' +
      '<p id="lds-srv-ia" style="font-size:13px;color:#475569;margin:4px 0 6px"></p>' +
      '<div class="lds-fila">' +
      '<form onsubmit="return false" style="display:flex;gap:8px;flex-wrap:wrap;flex:1">' +   /* v2.7.0 Bloque C */
      '<input id="lds-groq-clave" type="password" autocomplete="off" '
      + 'placeholder="' + T('srv_ph_groq') + '" style="flex:1;min-width:200px">' +
      '<button id="lds-groq-guardar" class="lds-btn">' + T('btn_guardar') + '</button>' +
      '<button id="lds-groq-borrar" class="lds-btn2">' + T('btn_quitar') + '</button></form></div>' +
      '<p style="font-size:12px;color:#6d4c41;margin:6px 0 0">'
      + T('srv_groq_nota') + '</p></div>';
    contenido.appendChild(srv);

    /* — Acceso con Google / Microsoft / Apple (OpenID Connect) — */
    var oa = document.createElement("div");
    oa.dataset.bloqueSrv = "1";
    oa.innerHTML = "<h3>\uD83D\uDD10 " + T('srv_oauth_titulo') + "</h3>" +
      '<p id="lds-oa-estado" style="font-size:13px;color:#475569;margin:4px 0 8px">'
      + T('srv_cargando') + '</p>' +

      /* Google */
      '<div class="lds-bloque"><b style="font-size:13px;color:' + MARRON + '">'
      + T('srv_google') + '</b>' +
      '<div class="lds-fila">' +
      '<form onsubmit="return false" style="display:flex;gap:8px;flex-wrap:wrap;flex:1">' +   /* v2.7.0 Bloque C */
      '<input id="lds-oa-gid" placeholder="' + T('srv_ph_client_id') + '" '
      + 'style="flex:1;min-width:220px">' +
      '<input id="lds-oa-gsecret" type="password" autocomplete="off" '
      + 'placeholder="' + T('srv_ph_secret') + '" style="flex:1;min-width:220px"></form></div>' +
      '<div class="lds-fila"><button id="lds-oa-gguardar" class="lds-btn">'
      + T('srv_guardar_google') + '</button>' +
      '<button id="lds-oa-gquitar" class="lds-btn2">' + T('btn_quitar') + '</button></div>' +
      '<p id="lds-oa-gestado-g" class="lds-oa-cred" style="font-size:12.5px;margin:6px 0 0"></p>' +
      '<p style="font-size:12px;color:#6d4c41;margin:6px 0 0">'
      + T('srv_google_consola') + ' <code>' + location.origin
      + "/api/auth/oauth/google/callback</code></p></div>" +

      /* Microsoft (Microsoft Identity Platform / Entra ID) */
      '<div class="lds-bloque"><b style="font-size:13px;color:' + MARRON + '">'
      + T('srv_microsoft') + '</b>' +
      '<div class="lds-fila">' +
      '<form onsubmit="return false" style="display:flex;gap:8px;flex-wrap:wrap;flex:1">' +
      '<input id="lds-oa-mid" placeholder="' + T('srv_ph_client_id') + '" '
      + 'style="flex:1;min-width:220px">' +
      '<input id="lds-oa-msecret" type="password" autocomplete="off" '
      + 'placeholder="' + T('srv_ph_secret') + '" style="flex:1;min-width:220px"></form></div>' +
      '<div class="lds-fila"><button id="lds-oa-mguardar" class="lds-btn">'
      + T('srv_guardar_microsoft') + '</button>' +
      '<button id="lds-oa-mquitar" class="lds-btn2">' + T('btn_quitar') + '</button></div>' +
      '<p id="lds-oa-gestado-m" class="lds-oa-cred" style="font-size:12.5px;margin:6px 0 0"></p>' +
      '<p style="font-size:12px;color:#6d4c41;margin:6px 0 0">'
      + T('srv_microsoft_consola') + ' <code>' + location.origin
      + "/api/auth/oauth/microsoft/callback</code></p>" +
      '<p style="font-size:12px;color:#6d4c41;margin:6px 0 0">'
      + T('srv_microsoft_nota') + '</p></div>' +

      /* Apple: aplazado (sin credenciales ni acciones) */
      '<div class="lds-bloque"><b style="font-size:13px;color:#9e9e9e">'
      + T('srv_apple') + ' \u00b7 ' + T('srv_aplazado') + '</b>' +
      '<p style="font-size:12.5px;color:#6d4c41;margin:6px 0 0">'
      + T('srv_apple_aplazado') + '</p></div>';
    contenido.appendChild(oa);

    /* — Correo (SMTP) — */
    var cor = document.createElement("div");
    cor.dataset.bloqueSrv = "1";
    cor.innerHTML = "<h3>\u2709 " + T('srv_smtp_titulo') + "</h3>" +
      '<p id="lds-cor-estado" style="font-size:13px;color:#475569;margin:4px 0 8px">Cargando\u2026</p>' +
      '<div class="lds-bloque">' +
      '<div class="lds-fila">' +
      '<form onsubmit="return false" style="display:flex;gap:8px;flex-wrap:wrap;flex:1">' +   /* v2.7.0 Bloque C */
      '<input id="lds-cor-host"placeholder="' + T('srv_ph_smtp_host') + '" '
      + 'style="flex:1;min-width:200px">' +
      '<input id="lds-cor-puerto" placeholder="587" style="width:90px">' +
      '<input id="lds-cor-usuario" placeholder="' + T('srv_ph_usuario') + '" '
      + 'style="flex:1;min-width:160px">' +
      '<input id="lds-cor-contrasena" type="password" autocomplete="off" '
      + 'placeholder="' + T('srv_ph_contrasena2') + '" style="flex:1;min-width:160px">' +
      '<input id="lds-cor-desde" placeholder="' + T('srv_ph_remitente') + '" '
      + 'style="flex:1;min-width:180px"></form></div>' +
      '<div class="lds-fila"><label style="font-size:13px"><input type="checkbox" id="lds-cor-tls" checked> '
      + T('srv_starttls') + '</label>' +
      '<label style="font-size:13px"><input type="checkbox" id="lds-cor-activo"> '
      + T('srv_envio_activo') + '</label>' +
      '<button id="lds-cor-guardar" class="lds-btn">' + T('srv_guardar_correo') + '</button>' +
      '<button id="lds-cor-prueba" class="lds-btn2">' + T('srv_correo_prueba') + '</button>' +
      '<input id="lds-cor-prueba-para" placeholder="' + T('srv_ph_correo_prueba') + '" ' +
      'style="flex:1;min-width:200px"></div>' +
      '<p id="lds-cor-pend" style="font-size:12.5px;color:#6d4c41;margin:8px 0 0"></p>' +
      '<div id="lds-cor-buzon" style="margin-top:6px"></div>' +
      '<p style="font-size:12px;color:#6d4c41;margin:6px 0 0">'
      + T('srv_smtp_nota') + '</p></div>';
    contenido.appendChild(cor);

    /* — Correo automático de Novedades (v3.22.0) — */
    var cauto = document.createElement("div");
    cauto.dataset.bloqueSrv = "1";
    cauto.innerHTML = "<h3>\u2709 " + T('srv_auto_titulo') + "</h3>" +
      '<p style="font-size:12.5px;color:#6d4c41;margin:4px 0 8px">'
      + T('srv_auto_nota') + '</p>' +
      '<p id="lds-cauto-estado" style="font-size:13px;color:#475569;'
      + 'margin:4px 0 8px">Cargando\u2026</p>' +
      '<p id="lds-cauto-mensaje" style="font-size:12.5px;color:#475569;'
      + 'margin:0 0 8px"></p>' +
      '<div class="lds-bloque"><div class="lds-fila">' +
      '<label style="font-size:13px"><input type="checkbox" id="lds-cauto-activo"> '
      + T('srv_auto_activo') + '</label>' +
      '<label style="font-size:13px">' + T('srv_auto_hora') + ' ' +
      '<input id="lds-cauto-hora" type="number" min="0" max="23" '
      + 'style="width:60px"> : ' +
      '<input id="lds-cauto-minuto" type="number" min="0" max="59" '
      + 'style="width:60px"></label>' +
      '<label style="font-size:13px">' + T('srv_auto_cada') + ' ' +
      '<input id="lds-cauto-cada" type="number" min="1" max="30" '
      + 'style="width:70px">' +
      '<select id="lds-cauto-modo" style="margin-left:6px">' +
      '<option value="dias">' + T('srv_auto_dias') + '</option>' +
      '<option value="versiones">' + T('srv_auto_versiones') + '</option>' +
      '</select></label>' +
      '<label style="font-size:13px">' + T('srv_auto_idioma') + ' ' +
      '<select id="lds-cauto-idioma">' +
      '<option value="es">' + T('srv_auto_es') + '</option>' +
      '<option value="ca">' + T('srv_auto_ca') + '</option>' +
      '<option value="en">' + T('srv_auto_en') + '</option>' +
      '</select></label></div>' +
      '<div class="lds-fila">' +
      '<input id="lds-cauto-base" placeholder="https://..." '
      + 'style="flex:1;min-width:260px">' +
      '<button id="lds-cauto-guardar" class="lds-btn">'
      + T('srv_auto_guardar') + '</button>' +
      '<button id="lds-cauto-probar" class="lds-btn2">'
      + T('srv_auto_probar') + '</button>' +
      '<button id="lds-cauto-ejecutar" class="lds-btn2">'
      + T('srv_auto_ejecutar') + '</button></div>' +
      '<p style="font-size:12px;color:#6d4c41;margin:6px 0 0">'
      + T('srv_auto_suelo') + '</p>' +
      '<p id="lds-cauto-detalle" style="font-size:12.5px;color:#475569;'
      + 'margin:8px 0 0"></p>' +
      '<div id="lds-cauto-hist" style="margin-top:6px"></div></div>';
    contenido.appendChild(cauto);

    /* ── l\u00f3gica de las secciones nuevas ── */
    /* Estado de credenciales de un proveedor, sin mostrar ningún secreto:
       «Client ID guardado · Secreto guardado» / «Credenciales incompletas» /
       «No configurado». Denominaciones explícitas: nunca se da por configurado
       un proveedor solo porque exista el Client ID. */
    /* Texto para un dato booleano. Si el servidor no manda la clave (respuesta
       antigua) se dice «sin dato» en lugar de inventar «ausente»: durante un
       despliegue el frontal nuevo puede convivir unos minutos con el backend
       anterior, y afirmar que el secreto no está sería falso. */
    function credTexto(v) {
      if (v === undefined || v === null) return T('srv_cred_sindato');
      return v ? T('srv_cred_guardado') : T('srv_cred_ausente');
    }
    function credencialesTexto(c, prefijo, activo) {
      var id = c[prefijo + "_client_id"] || "";
      var sec = c[prefijo + "_secreto"];
      if (sec === undefined || sec === null) {
        /* Sin dato del secreto solo se puede afirmar «completas» cuando el
           servidor declara que el proveedor puede iniciar el acceso (que exige
           Client ID y secreto). Si además falta el Client ID, no hay nada. */
        if (activo && id) return T('srv_cred_completas');
        if (!id) return T('srv_sin_credenciales');
        return T('srv_cred_sindato');
      }
      if (activo && id && sec) return T('srv_cred_completas');
      if (id || sec) return T('srv_cred_incompletas');
      return T('srv_sin_credenciales');
    }
    function pintarCredenciales(c, prefijo, caja) {
      var el = $(caja);
      if (!el) return;
      var id = c[prefijo + "_client_id"] || "";
      var sec = c[prefijo + "_secreto"];
      var partes = [];
      partes.push(T('srv_cred_id') + ": " + credTexto(id ? true : false));
      partes.push(T('srv_cred_secreto') + ": " + credTexto(sec));
      el.textContent = partes.join(" \u00b7 ");
      el.style.color = (id && sec) ? "#527a1c" : "#8a6a1f";
    }
    function pintarOA() {
      api("/api/admin/oauth").then(function (r) {
        if (r.status !== 200) return;
        var c = r.datos.config || {}, a = r.datos.activo || {};
        $("lds-oa-gid").value = c.google_client_id || "";
        $("lds-oa-mid").value = c.microsoft_client_id || "";
        $("lds-oa-estado").textContent =
          T('srv_google') + ": " + credencialesTexto(c, 'google', a.google)
          + " \u00b7 "
          + T('srv_microsoft') + ": " + credencialesTexto(c, 'microsoft', a.microsoft)
          + " \u00b7 "
          + T('srv_apple') + ": " + T('srv_aplazado') + ". "
          + T('srv_sin_credenciales_nota');
        pintarCredenciales(c, 'google', 'lds-oa-gestado-g');
        pintarCredenciales(c, 'microsoft', 'lds-oa-gestado-m');
      });
    }
    function pintarCorreo() {
      api("/api/admin/correo").then(function (r) {
        if (r.status !== 200) return;
        var s = r.datos.smtp || {};
        $("lds-cor-host").value = s.host || "";
        $("lds-cor-puerto").value = s.puerto || 587;
        $("lds-cor-usuario").value = s.usuario || "";
        $("lds-cor-desde").value = s.desde || "";
        $("lds-cor-tls").checked = s.starttls !== false;
        $("lds-cor-activo").checked = !!s.activo;
        $("lds-cor-estado").textContent = s.activo
          ? T('srv_correo_activo') : T('srv_correo_inactivo');
        $("lds-cor-pend").textContent = r.datos.pendientes
          ? (T('srv_enlaces_pendientes') + " " + r.datos.pendientes + ".")
          : T('srv_sin_correos');
        api("/api/admin/correos-pendientes").then(function (r2) {
          var caja = $("lds-cor-buzon");
          if (!caja) return;
          var lista = (r2.datos && r2.datos.pendientes) || [];
          caja.innerHTML = lista.length
            ? lista.map(function (c) {
                var enlace = "";
                var m = /recuperar=([0-9a-f]+)/.exec(c.cuerpo || "");
                if (m) {
                  enlace = " <a href='/?recuperar=" + m[1] + "' target='_blank' " +
                    "style='font-size:12px;color:" + MARRON_CLARO + "'>"
                    + T('srv_abrir_enlace') + "</a>";
                }
                return "<div style='font-size:12.5px;padding:5px 0;border-bottom:1px solid #e0d5c3'>" +
                  "<b>" + esc(c.para) + "</b> \u00b7 " + esc(c.ts) + enlace + "</div>";
              }).join("")
            : "";
        });
      });
    }
    $("lds-oa-gguardar").addEventListener("click", function () {
      api("/api/admin/oauth", { method: "POST", body: JSON.stringify({
        proveedor: "google", valores: {
          google_client_id: $("lds-oa-gid").value.trim(),
          google_client_secret: $("lds-oa-gsecret").value.trim() } }) })
        .then(function (r) {
          $("lds-oa-estado").textContent = r.datos.ok
            ? " " + T('srv_google_guardadas')
            : T('no_se_pudo') + ": " + (r.datos.error || "error");
          pintarOA();
        });
    });
    function quitarProveedor(proveedor, nombre) {
      if (!confirm(T('srv_quitar_confirmar') + "\n\n" + nombre)) return;
      api("/api/admin/oauth", { method: "POST", body: JSON.stringify({
        proveedor: proveedor, valores: {} }) }).then(function () {
        pintarOA();
        if (typeof pintarOAuthLogin === "function") pintarOAuthLogin();
      });
    }
    $("lds-oa-gquitar").addEventListener("click", function () {
      quitarProveedor("google", T('srv_google'));
    });
    $("lds-oa-mguardar").addEventListener("click", function () {
      api("/api/admin/oauth", { method: "POST", body: JSON.stringify({
        proveedor: "microsoft", valores: {
          microsoft_client_id: $("lds-oa-mid").value.trim(),
          microsoft_client_secret: $("lds-oa-msecret").value.trim() } }) })
        .then(function (r) {
          $("lds-oa-estado").textContent = r.datos.ok
            ? T('srv_microsoft_guardadas')
            : T('no_se_pudo') + ": " + (r.datos.error || "error");
          pintarOA();
        });
    });
    $("lds-oa-mquitar").addEventListener("click", function () {
      quitarProveedor("microsoft", T('srv_microsoft'));
    });
    $("lds-cor-guardar").addEventListener("click", function () {
      api("/api/admin/correo", { method: "POST", body: JSON.stringify({
        smtp_host: $("lds-cor-host").value.trim(),
        smtp_puerto: $("lds-cor-puerto").value,
        smtp_usuario: $("lds-cor-usuario").value.trim(),
        smtp_contrasena: $("lds-cor-contrasena").value,
        smtp_desde: $("lds-cor-desde").value.trim(),
        smtp_starttls: $("lds-cor-tls").checked,
        smtp_activo: $("lds-cor-activo").checked }) })
        .then(function (r) {
          if (!r.datos.ok) return;
          $("lds-cor-contrasena").value = "";
          pintarCorreo();
        });
    });
    $("lds-cor-prueba").addEventListener("click", function () {
      var destino = $("lds-cor-prueba-para").value.trim();
      var yo = this;
      yo.disabled = true;
      api("/api/admin/correo/prueba", { method: "POST",
          body: JSON.stringify({ para: destino }) })
        .then(function (r) {
          yo.disabled = false;
          var caja = $("lds-cor-pend");
          caja.textContent = r.datos.ok
            ? T('srv_correo_prueba_ok', { para: r.datos.para })
            : (r.datos.error || T('srv_correo_prueba_fallo'));
          caja.style.color = r.datos.ok ? "#2e7d32" : "#b91c1c";
        })
        .catch(function () {
          yo.disabled = false;
          var caja = $("lds-cor-pend");
          caja.textContent = T('srv_correo_prueba_fallo');
          caja.style.color = "#b91c1c";
        });
    });

    /* — Correo automático de Novedades (v3.22.0): estado y acciones —
     CAUTO-INICIO */
    function cautoMensaje(texto, color) {
      /* Mensaje TRANSITORIO (resultado de una acción): vive en su propia
         línea para que el refresco periódico del estado no lo pise — medido:
         «guardado» desaparecía al repintar el estado justo después. */
      var caja = $("lds-cauto-mensaje");
      if (!caja) return;
      caja.textContent = texto;
      caja.style.color = color || "#475569";
    }
    function pintarCorreoAuto() {
      api("/api/admin/correo/automatico").then(function (r) {
        if (r.status !== 200) return;
        var d = r.datos || {};
        var c = d.config || {};
        $("lds-cauto-activo").checked = !!c.activo;
        $("lds-cauto-hora").value = c.hora;
        $("lds-cauto-minuto").value = c.minuto;
        $("lds-cauto-cada").value = c.cada;
        $("lds-cauto-modo").value = c.modo;
        $("lds-cauto-idioma").value = c.idioma;
        $("lds-cauto-base").value = c.base || "";
        var partes = [];
        if (d.proximo) {
          partes.push(T('srv_auto_proximo') + ": " + esc(d.proximo));
        }
        if (d.zona) {
          partes.push(T('srv_auto_zona') + ": " + esc(d.zona));
        }
        if (d.ultimo) {
          partes.push(T('srv_auto_ultimo') + ": " + esc(d.ultimo)
                      + " (v" + esc(d.version_enviada || "") + ")");
        }
        partes.push(T('srv_auto_destinatarios') + ": " + d.destinatarios);
        partes.push(T('srv_auto_motivo') + ": " + esc(d.motivo || ""));
        var det = $("lds-cauto-detalle");
        det.textContent = partes.join(" · ");
        var hist = (d.historial || []);
        var caja = $("lds-cauto-hist");
        if (caja) {
          caja.innerHTML = hist.length
            ? hist.map(function (h) {
                return "<div style='font-size:12.5px;padding:5px 0;"
                  + "border-bottom:1px solid #e0d5c3'><b>"
                  + esc(h.ts) + "</b> · v" + esc(h.version) + " · "
                  + esc(h.motivo) + ": " + T('srv_auto_enviados')
                  + " " + (h.enviados || 0)
                  + (h.fallidos ? " · " + T('srv_auto_fallidos') + " "
                                + h.fallidos : "") + "</div>";
              }).join("")
            : "<span style='font-size:12.5px;color:#6d4c41'>"
              + T('srv_auto_sin_historial') + "</span>";
        }
        // El estado (activo/inactivo) vive en SU línea; los resultados de las
        // acciones van en la línea transitoria. Confundirlas hacía que un
        // «guardado» o un «5 enviados» desapareciera al repintar el estado.
        var cEst = $("lds-cauto-estado");
        if (cEst) {
          cEst.textContent = c.activo
            ? T('srv_auto_activa') : T('srv_auto_inactiva');
        }
      });
    }
    function cautoGuardar() {
      var cuerpo = {
        activo: $("lds-cauto-activo").checked,
        hora: parseInt($("lds-cauto-hora").value, 10),
        minuto: parseInt($("lds-cauto-minuto").value, 10),
        modo: $("lds-cauto-modo").value,
        cada: parseInt($("lds-cauto-cada").value, 10),
        idioma: $("lds-cauto-idioma").value,
        base: $("lds-cauto-base").value.trim()
      };
      api("/api/admin/correo/automatico", { method: "POST",
          body: JSON.stringify(cuerpo) })
        .then(function (r) {
          if (r.datos.ok) {
            cautoMensaje(T('srv_auto_guardada'), "#2e7d32");
            pintarCorreoAuto();
          } else {
            cautoMensaje(T('srv_auto_error') + " "
              + (r.datos.errores || []).join(", "), "#b91c1c");
          }
        })
        .catch(function () { cautoMensaje(T('srv_auto_error'), "#b91c1c"); });
    }
    /* Los botones se enlazan SOLO si el bloque está pintado: el panel de
       administración se renderiza por secciones y, si esta no está en pantalla,
       enlazar igual rompería el resto de los manejadores (medido con
       pruebas_frontend/admin_ia.js: sin la guarda, el selector de motor por
       función se quedaba vacío). Patrón defensivo que ya usa este fichero. */
    function cautoEnlaza(id, tipo, fn) {
      var el = $(id);
      if (el) el.addEventListener(tipo, fn);
    }
    cautoEnlaza("lds-cauto-guardar", "click", cautoGuardar);
    cautoEnlaza("lds-cauto-probar", "click", function () {
      var yo = this;
      yo.disabled = true;
      api("/api/admin/correo/automatico/probar", { method: "POST",
          body: "{}" })
        .then(function (r) {
          yo.disabled = false;
          cautoMensaje(r.datos.ok
            ? T('srv_auto_prueba_ok', { para: r.datos.para })
            : (r.datos.error || T('srv_auto_error')),
            r.datos.ok ? "#2e7d32" : "#b91c1c");
        })
        .catch(function () {
          yo.disabled = false;
          cautoMensaje(T('srv_auto_error'), "#b91c1c");
        });
    });
    cautoEnlaza("lds-cauto-ejecutar", "click", function () {
      var yo = this;
      yo.disabled = true;
      api("/api/admin/correo/automatico/ejecutar", { method: "POST",
          body: "{}" })
        .then(function (r) {
          yo.disabled = false;
          cautoMensaje(r.datos.ok
            ? T('srv_auto_ejecutado_ok', { n: r.datos.enviados })
            : (r.datos.motivo || r.datos.error || T('srv_auto_nada')),
            r.datos.ok ? "#2e7d32" : "#b91c1c");
          pintarCorreoAuto();
        })
        .catch(function () {
          yo.disabled = false;
          cautoMensaje(T('srv_auto_error'), "#b91c1c");
        });
    });
    /* CAUTO-FIN */
    pintarOA();
    pintarCorreo();

    /* — Solicitudes de cuenta Pro (petición y aprobación administrativa) — */
    var sol = document.createElement("div");
    sol.dataset.bloqueSrv = "1";
    sol.innerHTML = "<h3>⭐ " + T('srv_pro_titulo') + "</h3>" +
      '<p style="font-size:12.5px;color:#6d4c41;margin:4px 0 8px">' +
      T('srv_pro_nota') + '</p>' +
      '<div id="lds-pro-solicitudes" style="font-size:13px"></div>';
    contenido.appendChild(sol);
    function pintarSolicitudesPro() {
      api("/api/admin/pro/solicitudes").then(function (r) {
        var caja = $("lds-pro-solicitudes");
        if (!caja) return;
        if (r.status !== 200) { caja.textContent = T("cuenta_sin_acceso"); return; }
        var l = r.datos.solicitudes || [];
        if (!l.length) { caja.textContent = T('srv_pro_sin'); return; }
        caja.innerHTML = l.map(function (s2) {
          var f = s2.pedida ? new Date(s2.pedida * 1000).toLocaleString() : "";
          var estado = s2.estado === "pendiente" ? T('srv_pro_pendiente')
            : s2.estado === "aprobada" ? T('srv_pro_aprobada')
            : T('srv_pro_rechazada');
          var acciones = s2.estado === "pendiente"
            ? '<button class="lds-btn" data-prosi="' + esc(s2.usuario) +
              '" data-ok="1">' + T('srv_pro_aprobar') + '</button> ' +
              '<button class="lds-btn2" data-prosi="' + esc(s2.usuario) +
              '" data-ok="0">' + T('srv_pro_rechazar') + '</button>'
            : "";
          return '<div class="lds-bloque" style="margin-bottom:6px">' +
            '<b>' + esc(s2.usuario) + '</b>' +
            (s2.email ? ' · ' + escapeHtml(s2.email) : '') +
            ' · <span style="color:#475569">' + estado + '</span>' +
            ' · <span style="color:#6d4c41;font-size:12px">' + f + '</span>' +
            (acciones ? '<div class="lds-fila" style="margin-top:6px">' +
                       acciones + '</div>' : '') +
            '</div>';
        }).join("");
        caja.querySelectorAll("[data-prosi]").forEach(function (b) {
          b.addEventListener("click", function () {
            var u = b.getAttribute("data-prosi");
            var ok = b.getAttribute("data-ok") === "1";
            b.disabled = true;
            api("/api/admin/pro/resolver", { method: "POST",
                body: JSON.stringify({ usuario: u, aprobar: ok }) })
              .then(function () { pintarSolicitudesPro(); });
          });
        });
      });
    }
    pintarSolicitudesPro();

    /* — Registro de seguridad (eventos de acceso, sin datos sensibles) — */
    var seg = document.createElement("div");
    seg.dataset.bloqueSrv = "1";
    seg.innerHTML = "<h3>\uD83D\uDEE1 " + T('srv_registro_titulo') + "</h3>" +
      '<p style="font-size:12.5px;color:#6d4c41;margin:4px 0 8px">' +
      T('srv_registro_nota') + '</p>' +
      '<div id="lds-seg-eventos" style="font-size:12.5px"></div>';
    contenido.appendChild(seg);
    function pintarSeguridad() {
      api("/api/admin/eventos").then(function (r) {
        var caja = $("lds-seg-eventos");
        if (!caja) return;
        if (r.status !== 200) { caja.textContent = T("cuenta_sin_acceso"); return; }
        var ev = r.datos.eventos || [];
        caja.innerHTML = ev.length
          ? ev.map(function (e) {
              return "<div style='padding:3px 0;border-bottom:1px solid #e0d5c3'>" +
                "<span style='color:#64748b'>" + esc(e.ts) + "</span> · " +
                "<b>" + esc(e.tipo) + "</b> · " + esc(e.usuario) + "</div>";
            }).join("")
          : "<p style='color:#6d4c41;margin:0'>" + T('srv_sin_eventos') + "</p>";
      });
    }
    pintarSeguridad();

    function refrescar() {
      api("/api/admin/estado").then(function (r) {
        if (r.status === 200) {
          /* La versión se muestra en la pantalla principal (junto al título),
             no como elemento destacado aquí: este panel queda con la
             información administrativa que le corresponde. */
          $("lds-srv-estado").textContent = T('srv_estado', {
              usuarios: r.datos.usuarios,
              sesiones: r.datos.sesiones_activas
            }) + (r.datos.por_rol
              ? " · admin " + (r.datos.por_rol.admin || 0)
                + " · pro " + (r.datos.pro_vigentes || 0)
                + " · free " + (r.datos.por_rol.free || 0)
                + " · ⛔ " + (r.datos.bloqueados || 0)
                + " · Pro pend. " + (r.datos.solicitudes_pro_pendientes || 0)
              : "");
        }
      });
      api("/api/admin/usuarios").then(function (r) {
        var caja = $("lds-srv-usuarios");
        if (r.status !== 200) { caja.textContent = T("cuenta_sin_acceso"); return; }
        caja.innerHTML = "<div style='overflow-x:auto;-webkit-overflow-scrolling:touch'>" +
          "<table style='width:100%;border-collapse:collapse;font-size:13px;"
          + "table-layout:fixed'>" +
          "<colgroup><col style='width:24%'><col style='width:11%'>"
          + "<col style='width:16%'><col style='width:26%'>"
          + "<col style='width:23%'></colgroup>" +
          "<thead><tr>" +
          "<th style='text-align:left;padding:4px'>" + T('srv_col_usuario') + "</th>" +
          "<th style='text-align:left;padding:4px'>" + T('srv_col_rol') + "</th>" +
          "<th style='text-align:left;padding:4px'>" + T('srv_col_creado') + "</th>" +
          "<th style='text-align:left;padding:4px'>" + T('srv_col_correo') + "</th>" +
          "<th style='text-align:left;padding:4px'>" + T('srv_col_acciones') + "</th>" +
          "</tr></thead><tbody>" +
          r.datos.usuarios.map(function (u) {
            return "<tr style='border-bottom:1px solid #e0d5c3'>" +
              "<td style='padding:6px 4px;overflow-wrap:anywhere'>"
              + "<b>" + esc(u.usuario) + "</b></td>" +
              "<td style='overflow-wrap:anywhere'>"
              + esc(u.rol) + (u.estado === "bloqueado" ? " \u26d4" : "") + "</td>" +
              "<td style='color:#6d4c41;overflow-wrap:anywhere'>"
              + esc(u.creado || "") + "</td>" +
              "<td style='overflow-wrap:anywhere'>"
              + "<input data-mail='" + esc(u.usuario) + "' class='lds-mail' " +
              "placeholder='" + T('srv_ph_correo_recuperacion') + "' value='" + esc(u.email || "") + "' " +
              "style='width:100%;min-width:0;font-size:12px;padding:4px 6px'></td>" +
              /* v3.23.2 · la celda de acciones envuelve: el selector, el botón
                 y la papelera caben en su columna fija en dos líneas si hace
                 falta, en lugar de desbordar el cuadro (medido en el móvil). */
              "<td style='overflow-wrap:anywhere;white-space:normal'>" +
              "<select data-u='" + esc(u.usuario) + "' class='lds-rol' " +
              "aria-label='" + T('srv_col_rol') + " " + esc(u.usuario) + "'>" +
              ["free", "pro", "admin"].map(function (x) {
                return "<option" + (u.rol === x ? " selected" : "") + ">" + x + "</option>";
              }).join("") + "</select> " +
              "<button data-bloq='" + esc(u.usuario) + "' data-estado='" + esc(u.estado) +
              "' class='lds-bloq lds-btn2'>" +
              (u.estado === "activo" ? T('srv_bloquear') : T('srv_activar'))
                + "</button> " +
              "<button data-reset='" + esc(u.usuario) + "' class='lds-reset lds-btn2'>"
              + T('srv_reset_clave') + "</button> " +
              "<button data-del='" + esc(u.usuario) + "' class='lds-del lds-btn2'>\uD83D\uDDD1</button>" +
              "</td></tr>";
          }).join("") + "</tbody></table></div>" +
          "<p style='font-size:12px;color:#6d4c41;margin:8px 0 0'>"
          + T('srv_tabla_nota') + "</p>";
        caja.querySelectorAll(".lds-rol").forEach(function (s) {
          s.addEventListener("change", function () {
            api("/api/admin/usuarios/" + encodeURIComponent(s.getAttribute("data-u")) + "/rol",
              { method: "POST", body: JSON.stringify({ rol: s.value }) })
              .then(function (r) { if (!r.datos.ok) alert(r.datos.error); refrescar(); });
          });
        });
        caja.querySelectorAll(".lds-mail").forEach(function (m) {
          var usuario = m.getAttribute("data-mail");
          m.addEventListener("change", function () {
            api("/api/admin/usuarios/" + encodeURIComponent(usuario) + "/correo",
              { method: "POST", body: JSON.stringify({ email: m.value.trim() }) })
              .then(function (r) {
                if (!r.datos.ok) alert(r.datos.error || T('srv_no_guardo_correo'));
                refrescar();
              });
          });
        });
        caja.querySelectorAll(".lds-reset").forEach(function (b) {
          b.addEventListener("click", function () {
            var usuario = b.getAttribute("data-reset");
            var nueva = prompt(T('srv_reset_prompt', { usuario: usuario }));
            if (!nueva) return;
            api("/api/admin/usuarios/" + encodeURIComponent(usuario) + "/contrasena",
              { method: "POST", body: JSON.stringify({ contrasena: nueva }) })
              .then(function (r) { if (!r.datos.ok) alert(r.datos.error); refrescar(); });
          });
        });
        caja.querySelectorAll(".lds-bloq").forEach(function (b) {
          b.addEventListener("click", function () {
            var nuevo = b.getAttribute("data-estado") === "activo" ? "bloqueado" : "activo";
            api("/api/admin/usuarios/" + encodeURIComponent(b.getAttribute("data-bloq")) + "/estado",
              { method: "POST", body: JSON.stringify({ estado: nuevo }) })
              .then(function (r) { if (!r.datos.ok) alert(r.datos.error); refrescar(); });
          });
        });
        caja.querySelectorAll(".lds-del").forEach(function (b) {
          b.addEventListener("click", function () {
            if (!confirm("\u00bfBorrar el usuario " + b.getAttribute("data-del") + "?")) return;
            api("/api/admin/usuarios/" + encodeURIComponent(b.getAttribute("data-del")),
              { method: "DELETE" })
              .then(function (r) { if (!r.datos.ok) alert(r.datos.error); refrescar(); });
          });
        });
      });
      api("/api/admin/claves").then(function (r) {
        var caja = $("lds-srv-claves");
        if (r.status !== 200) { caja.textContent = T("cuenta_sin_acceso"); return; }
        caja.innerHTML = r.datos.claves.length
          ? r.datos.claves.map(function (c) {
              return "<div style='font-size:13px;display:flex;justify-content:space-between;padding:3px 0'>" +
                "<span style='font-family:monospace'>" + esc(c.clave) + "</span>" +
                "<span>" + (c.activa ? "disponible" : "usada por " + esc(c.usada_por || "?")) +
                (c.activa ? " <button data-rev='" + esc(c.clave) + "' class='lds-rev lds-btn2'>revocar</button>" : "") +
                "</span></div>";
            }).join("")
          : "<p style='font-size:13px;color:#6d4c41;margin:0'>"
          + T('srv_sin_claves') + "</p>";
        caja.querySelectorAll(".lds-rev").forEach(function (b) {
          b.addEventListener("click", function () {
            api("/api/admin/claves/revocar", { method: "POST",
              body: JSON.stringify({ clave: b.getAttribute("data-rev") }) })
              .then(function () { refrescar(); });
          });
        });
      });
      try { pintarSeguridad(); } catch (e) { /* sección aún no montada */ }
      api("/api/admin/ia").then(function (r) {
        if (r.status !== 200) return;
        var g = r.datos.proveedores.groq;
        $("lds-srv-ia").textContent = T('srv_groq') + ": " + (g.activo
          ? T('activo') + (g.configurada_por_admin
              ? " " + T('srv_clave_admin') : " " + T('srv_clave_entorno'))
          : T('srv_sin_clave_groq'));
      });
    }
    $("lds-nu-crear").addEventListener("click", function () {
      api("/api/admin/usuarios", { method: "POST", body: JSON.stringify({
        usuario: $("lds-nu-usuario").value.trim(),
        contrasena: $("lds-nu-contrasena").value,
        email: $("lds-nu-email").value.trim(),
        rol: $("lds-nu-rol").value }) })
        .then(function (r) {
          if (!r.datos.ok) { alert(r.datos.error); return; }
          $("lds-nu-usuario").value = ""; $("lds-nu-contrasena").value = "";
          $("lds-nu-email").value = "";
          refrescar();
        });
    });
    $("lds-clave-gen").addEventListener("click", function () {
      api("/api/admin/claves", { method: "POST", body: JSON.stringify({ n: 1 }) })
        .then(function (r) {
          if (r.datos.ok && r.datos.claves[0]) {
            $("lds-clave-nueva").textContent = r.datos.claves[0];
          }
          refrescar();
        });
    });
    $("lds-groq-guardar").addEventListener("click", function () {
      api("/api/admin/ia/groq/clave", { method: "POST",
        body: JSON.stringify({ clave: $("lds-groq-clave").value.trim() }) })
        .then(function () { $("lds-groq-clave").value = ""; refrescar(); });
    });
    $("lds-groq-borrar").addEventListener("click", function () {
      api("/api/admin/ia/groq/clave", { method: "POST",
        body: JSON.stringify({ clave: "" }) })
        .then(function () { refrescar(); });
    });
    refrescar();
  }

  /* ---------------- detalles de interfaz (v1.7.4) ---------------- */
  function asegurarDetalles() {
    /* El indicador de versión de la cabecera lo rellena cargarVersion()
       (script.js) desde /health — fuente única backend/version.txt — y su
       estilo vive en style.css (.app-titulo/.app-version): no se inyecta
       nada aquí para no competir con ese diseño. */
    /* X del modal de configuración: nombre accesible y cierre por teclado. */
    var x = $("admin-cerrar");
    if (x && !x.getAttribute("data-lds-a11y")) {
      x.setAttribute("data-lds-a11y", "1");
      x.setAttribute("role", "button");
      x.setAttribute("tabindex", "0");
      x.setAttribute("title", "Cerrar");
      x.setAttribute("aria-label", "Cerrar");
      x.addEventListener("keydown", function (e) {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          if (typeof cerrarAdmin === "function") cerrarAdmin();
          else x.click();
        }
      });
    }
  }

  /* ---------------- arranque ---------------- */
  /* v3.25.1 · el diccionario de i18n puede venir de camino cuando la sesión
     ya ha respondido: pintar antes dejaba las CLAVES en crudo en la pantalla
     («free_aviso_titulo», medido el 08/12/2026). Se espera a i18n una sola
     vez; si i18n no existe (sin fichero), se sigue sin esperar. */
  function conDiccionario(fn) {
    /* Se espera al diccionario SOLO si se puede saber que todavía no está
       (`i18n.lista()`) y pedirle que lo cargue (`i18n.cambiar`). Así no se
       depende de que un observador avise: si i18n no está, es una versión
       antigua o el diccionario no se puede cargar, se pinta IGUAL —una
       pantalla en blanco es siempre peor que una pantalla por traducir—. */
    if (window.i18n && typeof window.i18n.lista === "function"
        && !window.i18n.lista() && typeof window.i18n.cambiar === "function") {
      Promise.resolve(window.i18n.cambiar(window.i18n.idioma())).then(fn, fn);
    } else {
      fn();
    }
  }

  function arrancar() {
    try { asegurarDetalles(); } catch (e) { /* sin UI posible */ }
    if (tratarRetornoOAuth()) return;   // venía de Google/Apple: hash manejado
    try {
      conDiccionario(function () {
        api("/api/auth/session").then(function (r) {
          if (r.datos && r.datos.autenticado) {
            aplicarSesion(r.datos.usuario, r.datos.rol, r.datos.identidad,
                          r.datos.prueba, r.datos.pro, r.datos.pago);
          } else {
            mostrarLogin(); // oculta la app y muestra la pantalla propia
          }
        }).catch(function () {
          mostrarLogin("Sin conexi\u00f3n con el servidor");
        });
      });
    } catch (e) {
      try { mostrarLogin(); } catch (e2) { /* sin UI posible */ }
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", arrancar);
  } else {
    arrancar();
  }
})();
