# -*- coding: utf-8 -*-
"""v2.9.1: internacionaliza la ventana de Servidor (auth.js) y los textos
sueltos que quedaban en español (paleta, recuento, nota de IA, panel admin)."""
import io
import sys

# ── cadenas de auth.js (ventana de Servidor) ─────────────────────────
AUTH = [
    # estados y títulos
    ('"<h3>\\uD83D\\uDEE1\\uFE0F Servidor</h3>"',
     '"<h3>\\uD83D\\uDEE1\\uFE0F " + T(\'srv_titulo\') + "</h3>"'),
    ("'<p id=\"lds-srv-estado\" style=\"color:#64748b;font-size:13px;margin:4px 0 8px\">Cargando\\u2026</p>'",
     "'<p id=\"lds-srv-estado\" style=\"color:#64748b;font-size:13px;margin:4px 0 8px\">'\n"
     "      + T('srv_cargando') + '</p>'"),
    ('\'<div class="lds-bloque"><b style="font-size:13px;color:\' + MARRON + \'">Usuarios</b>\'',
     '\'<div class="lds-bloque"><b style="font-size:13px;color:\' + MARRON + \'">\'\n'
     '      + T(\'srv_usuarios\') + \'</b>\''),
    ("'<input id=\"lds-nu-usuario\" autocomplete=\"username\" placeholder=\"usuario\">'",
     "'<input id=\"lds-nu-usuario\" autocomplete=\"username\" '\n"
     "      + 'placeholder=\"' + T('srv_ph_usuario') + '\">'"),
    ("'<input id=\"lds-nu-contrasena\" type=\"password\" autocomplete=\"new-password\" placeholder=\"contrase\\u00f1a (m\\u00edn. 8)\">'",
     "'<input id=\"lds-nu-contrasena\" type=\"password\" autocomplete=\"new-password\" '\n"
     "      + 'placeholder=\"' + T('srv_ph_contrasena') + '\">'"),
    ("'<select id=\"lds-nu-rol\" aria-label=\"Rol del nuevo usuario\">'",
     "'<select id=\"lds-nu-rol\" aria-label=\"' + T('srv_rol_nuevo') + '\">'"),
    ("'<button id=\"lds-nu-crear\" class=\"lds-btn\">Crear</button></form></div></div>'",
     "'<button id=\"lds-nu-crear\" class=\"lds-btn\">' + T('btn_crear')\n"
     "      + '</button></form></div></div>'"),
    ('\'<div class="lds-bloque"><b style="font-size:13px;color:\' + MARRON + \'">Claves Pro</b>\'',
     '\'<div class="lds-bloque"><b style="font-size:13px;color:\' + MARRON + \'">\'\n'
     '      + T(\'srv_claves_pro\') + \'</b>\''),
    ("'<button id=\"lds-clave-gen\" class=\"lds-btn2\">Generar clave</button>'",
     "'<button id=\"lds-clave-gen\" class=\"lds-btn2\">' + T('srv_generar_clave')\n"
     "      + '</button>'"),
    ('\'<div class="lds-bloque"><b style="font-size:13px;color:\' + MARRON + \'">IA (Groq)</b>\'',
     '\'<div class="lds-bloque"><b style="font-size:13px;color:\' + MARRON + \'">\'\n'
     '      + T(\'srv_ia_groq\') + \'</b>\''),
    ("'<input id=\"lds-groq-clave\" type=\"password\" placeholder=\"Clave de API de Groq\" style= autocomplete=\"off\"\"flex:1;min-width:200px\">'",
     "'<input id=\"lds-groq-clave\" type=\"password\" '\n"
     "      + 'placeholder=\"' + T('srv_ph_groq') + '\" style= autocomplete=\"off\"\"flex:1;min-width:200px\">'"),
    ("'<button id=\"lds-groq-guardar\" class=\"lds-btn\">Guardar</button>'",
     "'<button id=\"lds-groq-guardar\" class=\"lds-btn\">' + T('btn_guardar') + '</button>'"),
    ("'<button id=\"lds-groq-borrar\" class=\"lds-btn2\">Quitar</button></form></div>'",
     "'<button id=\"lds-groq-borrar\" class=\"lds-btn2\">' + T('btn_quitar') + '</button></form></div>'"),
    ("'<p style=\"font-size:12px;color:#6d4c41;margin:6px 0 0\">La clave se guarda solo en el servidor (0600) y nunca se muestra.</p></div>';",
     "'<p style=\"font-size:12px;color:#6d4c41;margin:6px 0 0\">'\n"
     "      + T('srv_groq_nota') + '</p></div>';"),
    # Google / Apple
    ('"<h3>\\uD83D\\uDD10 Acceso con Google/Apple</h3>"',
     '"<h3>\\uD83D\\uDD10 " + T(\'srv_oauth_titulo\') + "</h3>"'),
    ("'<p id=\"lds-oa-estado\" style=\"font-size:13px;color:#475569;margin:4px 0 8px\">Cargando\\u2026</p>'",
     "'<p id=\"lds-oa-estado\" style=\"font-size:13px;color:#475569;margin:4px 0 8px\">'\n"
     "      + T('srv_cargando') + '</p>'"),
    ('\'<div class="lds-bloque"><b style="font-size:13px;color:\' + MARRON + \'">Google</b>\'',
     '\'<div class="lds-bloque"><b style="font-size:13px;color:\' + MARRON + \'">\'\n'
     '      + T(\'srv_google\') + \'</b>\''),
    ("'<input id=\"lds-oa-gid\" placeholder=\"Client ID (p\\u00fablico)\" style=\"flex:1;min-width:220px\">'",
     "'<input id=\"lds-oa-gid\" placeholder=\"' + T('srv_ph_client_id') + '\" '\n"
     "      + 'style=\"flex:1;min-width:220px\">'"),
    ("'<input id=\"lds-oa-gsecret\" type=\"password\" autocomplete=\"off\" placeholder=\"Client Secret (se guarda en el servidor)\" style=\"flex:1;min-width:220px\"></form></div>'",
     "'<input id=\"lds-oa-gsecret\" type=\"password\" autocomplete=\"off\" '\n"
     "      + 'placeholder=\"' + T('srv_ph_secret') + '\" style=\"flex:1;min-width:220px\"></form></div>'"),
    ("'<div class=\"lds-fila\"><button id=\"lds-oa-gguardar\" class=\"lds-btn\">Guardar Google</button>'",
     "'<div class=\"lds-fila\"><button id=\"lds-oa-gguardar\" class=\"lds-btn\">'\n"
     "      + T('srv_guardar_google') + '</button>'"),
    ("'<button id=\"lds-oa-gquitar\" class=\"lds-btn2\">Quitar</button></div>'",
     "'<button id=\"lds-oa-gquitar\" class=\"lds-btn2\">' + T('btn_quitar') + '</button></div>'"),
    ("'<p style=\"font-size:12px;color:#6d4c41;margin:6px 0 0\">Consola: console.cloud.google.com \\u2192 ' +\n"
     "      'Credenciales \\u2192 ID de cliente OAuth 2.0 (aplicaci\\u00f3n web). URI de redirecci\\u00f3n: ' +",
     "'<p style=\"font-size:12px;color:#6d4c41;margin:6px 0 0\">'\n"
     "      + T('srv_google_consola') + ' +"),
    ('\'<div class="lds-bloque"><b style="font-size:13px;color:\' + MARRON + \'">Apple</b>\'',
     '\'<div class="lds-bloque"><b style="font-size:13px;color:\' + MARRON + \'">\'\n'
     '      + T(\'srv_apple\') + \'</b>\''),
    ("'<input id=\"lds-oa-aid\" placeholder=\"Services ID (p\\u00fablico)\" style=\"flex:1;min-width:220px\">'",
     "'<input id=\"lds-oa-aid\" placeholder=\"' + T('srv_ph_services_id') + '\" '\n"
     "      + 'style=\"flex:1;min-width:220px\">'"),
    ("'<input id=\"lds-oa-ateam\" placeholder=\"Team ID\" style=\"width:140px\">'",
     "'<input id=\"lds-oa-ateam\" placeholder=\"' + T('srv_ph_team_id') + '\" '\n"
     "      + 'style=\"width:140px\">'"),
    ("'<input id=\"lds-oa-akey\" placeholder=\"Key ID\" style=\"width:140px\"></div>'",
     "'<input id=\"lds-oa-akey\" placeholder=\"' + T('srv_ph_key_id') + '\" '\n"
     "      + 'style=\"width:140px\"></div>'"),
    ("'<textarea id=\"lds-oa-aagrapem\" rows=\"3\" placeholder=\"Contenido del fichero .p8 (AuthKey_XXXXXXXX.p8)\" '",
     "'<textarea id=\"lds-oa-aagrapem\" rows=\"3\" '\n"
     "      + 'placeholder=\"' + T('srv_ph_p8') + '\" '"),
    ("'<div class=\"lds-fila\"><button id=\"lds-oa-aguardar\" class=\"lds-btn\">Guardar Apple</button>'",
     "'<div class=\"lds-fila\"><button id=\"lds-oa-aguardar\" class=\"lds-btn\">'\n"
     "      + T('srv_guardar_apple') + '</button>'"),
    ("'<button id=\"lds-oa-aquitar\" class=\"lds-btn2\">Quitar</button></div>'",
     "'<button id=\"lds-oa-aquitar\" class=\"lds-btn2\">' + T('btn_quitar') + '</button></div>'"),
    ("'<p style=\"font-size:12px;color:#6d4c41;margin:6px 0 0\">Portal de Apple: developer.apple.com \\u2192 ' +\n"
     "      'Identifiers \\u2192 Services ID (con \\u00abSign In with Apple\\u00bb) y clave .p8 (Sign in with Apple). ' +\n"
     "      'URI de redirecci\\u00f3n y vuelta: <code>' + location.origin +",
     "'<p style=\"font-size:12px;color:#6d4c41;margin:6px 0 0\">'\n"
     "      + T('srv_apple_portal') + '<code>' + location.origin +"),
    # Correo (SMTP)
    ('"<h3>\\u2709 Correo (SMTP)</h3>"',
     '"<h3>\\u2709 " + T(\'srv_smtp_titulo\') + "</h3>"'),
    ("'<input id=\"lds-cor-host\"placeholder=\"servidor SMTP (p. ej. smtp.gmail.com)\" style=\"flex:1;min-width:200px\">'",
     "'<input id=\"lds-cor-host\"placeholder=\"' + T('srv_ph_smtp_host') + '\" '\n"
     "      + 'style=\"flex:1;min-width:200px\">'"),
    ("'<input id=\"lds-cor-usuario\" placeholder=\"usuario\" style=\"flex:1;min-width:160px\">'",
     "'<input id=\"lds-cor-usuario\" placeholder=\"' + T('srv_ph_usuario') + '\" '\n"
     "      + 'style=\"flex:1;min-width:160px\">'"),
    ("'<input id=\"lds-cor-contrasena\" type=\"password\" placeholder= autocomplete=\"off\" \"contrase\\u00f1a\" style=\"flex:1;min-width:160px\">'",
     "'<input id=\"lds-cor-contrasena\" type=\"password\" '\n"
     "      + 'placeholder=' + ' autocomplete=\"off\" \"' + T('srv_ph_contrasena2') + '\" style=\"flex:1;min-width:160px\">'"),
    ("'<input id=\"lds-cor-desde\" placeholder=\"remitente (De:)\" style=\"flex:1;min-width:180px\"></form></div>'",
     "'<input id=\"lds-cor-desde\" placeholder=\"' + T('srv_ph_remitente') + '\" '\n"
     "      + 'style=\"flex:1;min-width:180px\"></form></div>'"),
    ("'<div class=\"lds-fila\"><label style=\"font-size:13px\"><input type=\"checkbox\" id=\"lds-cor-tls\" checked> STARTTLS</label>'",
     "'<div class=\"lds-fila\"><label style=\"font-size:13px\"><input type=\"checkbox\" id=\"lds-cor-tls\" checked> '\n"
     "      + T('srv_starttls') + '</label>'"),
    ("'<label style=\"font-size:13px\"><input type=\"checkbox\" id=\"lds-cor-activo\"> Env\\u00edo activo</label>'",
     "'<label style=\"font-size:13px\"><input type=\"checkbox\" id=\"lds-cor-activo\"> '\n"
     "      + T('srv_envio_activo') + '</label>'"),
    ("'<button id=\"lds-cor-guardar\" class=\"lds-btn\">Guardar correo</button></div>'",
     "'<button id=\"lds-cor-guardar\" class=\"lds-btn\">' + T('srv_guardar_correo') + '</button></div>'"),
    ("'<p style=\"font-size:12px;color:#6d4c41;margin:6px 0 0\">Mientras el env\\u00edo est\\u00e9 inactivo, ' +\n"
     "      'los enlaces de recuperaci\\u00f3n se guardan en el buz\\u00f3n local del servidor: no se ' +\n"
     "      'simula ning\\u00fan correo enviado.</p></div>';",
     "'<p style=\"font-size:12px;color:#6d4c41;margin:6px 0 0\">'\n"
     "      + T('srv_smtp_nota') + '</p></div>';"),
    # Registro de seguridad
    ('"<h3>\\uD83D\\uDEE1 Registro de seguridad</h3>"',
     '"<h3>\\uD83D\\uDEE1 " + T(\'srv_registro_titulo\') + "</h3>"'),
    ('\'<p style="font-size:12.5px;color:#6d4c41;margin:4px 0 8px">\' +\n'
     '      "Cambios de contrase\\u00f1a, recuperaciones, v\\u00ednculos y cierres remotos " +\n'
     '      "de sesiones.</p>" +',
     '\'<p style="font-size:12.5px;color:#6d4c41;margin:4px 0 8px">\' +\n'
     '      T(\'srv_registro_nota\') + \'</p>\' +'),
    ('": "<p style=\'color:#6d4c41;margin:0\'>Sin eventos registrados.</p>";',
     '": "<p style=\'color:#6d4c41;margin:0\'>" + T(\'srv_sin_eventos\') + "</p>";'),
    # estado «N usuarios · M sesiones activas»
    ('$("lds-srv-estado").textContent = r.datos.usuarios + " usuarios \\u00b7 " +\n'
     '            r.datos.sesiones_activas + " sesiones activas";',
     '$("lds-srv-estado").textContent = T(\'srv_estado\', {\n'
     '              usuarios: r.datos.usuarios,\n'
     '              sesiones: r.datos.sesiones_activas\n'
     '            });'),
    # tabla de usuarios
    ('"<th style=\'text-align:left;padding:4px\'>Usuario</th>" +',
     '"<th style=\'text-align:left;padding:4px\'>" + T(\'srv_col_usuario\') + "</th>" +'),
    ('"<th style=\'text-align:left;padding:4px\'>Rol</th>" +',
     '"<th style=\'text-align:left;padding:4px\'>" + T(\'srv_col_rol\') + "</th>" +'),
    ('"<th style=\'text-align:left;padding:4px\'>Creado</th>" +',
     '"<th style=\'text-align:left;padding:4px\'>" + T(\'srv_col_creado\') + "</th>" +'),
    ('"<th style=\'text-align:left;padding:4px\'>Correo</th>" +',
     '"<th style=\'text-align:left;padding:4px\'>" + T(\'srv_col_correo\') + "</th>" +'),
    ('"<th style=\'text-align:left;padding:4px\'>Acciones</th>" +',
     '"<th style=\'text-align:left;padding:4px\'>" + T(\'srv_col_acciones\') + "</th>" +'),
    ("\"placeholder='correo (para recuperaci\\u00f3n)' value='\" + esc(u.email || \"\") + \"' \"",
     "\"placeholder='\" + T('srv_ph_correo_recuperacion') + \"' value='\" + esc(u.email || \"\") + \"' \""),
    ('"aria-label=\'Rol de " + esc(u.usuario) + "\'>" +',
     '"aria-label=\'" + T(\'srv_col_rol\') + " " + esc(u.usuario) + "\'>" +'),
    ('(u.estado === "activo" ? "Bloquear" : "Activar") + "</button> " +',
     '(u.estado === "activo" ? T(\'srv_bloquear\') : T(\'srv_activar\'))\n'
     '                + "</button> " +'),
    ('"<p style=\'font-size:12px;color:#6d4c41;margin:8px 0 0\'>El correo se guarda al " +\n'
     '          "cambiar de casilla. Es imprescindible para poder recuperar la contrase\\u00f1a.</p>";',
     '"<p style=\'font-size:12px;color:#6d4c41;margin:8px 0 0\'>"\n'
     '          + T(\'srv_tabla_nota\') + "</p>";'),
    ('if (!r.datos.ok) alert(r.datos.error || "no se pudo guardar el correo");',
     'if (!r.datos.ok) alert(r.datos.error || T(\'srv_no_guardo_correo\'));'),
    # claves Pro
    ('": "<p style=\'font-size:13px;color:#6d4c41;margin:0\'>Sin claves generadas.</p>";',
     '": "<p style=\'font-size:13px;color:#6d4c41;margin:0\'>"\n'
     '          + T(\'srv_sin_claves\') + "</p>";'),
    # estado de Groq
    ('$("lds-srv-ia").textContent = "Groq: " + (g.activo\n'
     '          ? "activo" + (g.configurada_por_admin ? " (clave del administrador)" : " (clave del entorno)")\n'
     '          : "sin clave \\u2014 las funciones de IA de segunda opini\\u00f3n quedar\\u00e1n inactivas");',
     '$("lds-srv-ia").textContent = T(\'srv_groq\') + ": " + (g.activo\n'
     '          ? T(\'activo\') + (g.configurada_por_admin\n'
     '              ? " " + T(\'srv_clave_admin\') : " " + T(\'srv_clave_entorno\'))\n'
     '          : T(\'srv_sin_clave_groq\'));'),
    # estado de Google/Apple
    ('$("lds-oa-estado").textContent =\n'
     '          "Google: " + (a.google ? "activo" : "sin credenciales") +\n'
     '          " \\u00b7 Apple: " + (a.apple ? "activo" : "sin credenciales") +\n'
     '          ". Sin credenciales, los botones de acceso aparecen desactivados.";',
     '$("lds-oa-estado").textContent =\n'
     '          T(\'srv_google\') + ": " + (a.google ? T(\'activo\') : T(\'srv_sin_credenciales\')) +\n'
     '          " \\u00b7 " + T(\'srv_apple\') + ": " + (a.apple ? T(\'activo\') : T(\'srv_sin_credenciales\')) +\n'
     '          ". " + T(\'srv_sin_credenciales_nota\');'),
    # correo: estado y pendientes
    ('$("lds-cor-estado").textContent = s.activo\n'
     '          ? "Env\\u00edo de correo: activo."\n'
     '          : "Env\\u00edo de correo: INACTIVO (los enlaces quedan en el buz\\u00f3n local).";',
     '$("lds-cor-estado").textContent = s.activo\n'
     '          ? T(\'srv_correo_activo\') : T(\'srv_correo_inactivo\');'),
    ('? ("Enlaces de recuperaci\\u00f3n pendientes de enviar: " + r.datos.pendientes + ".")\n'
     '          : "Sin correos pendientes.";',
     '? (T(\'srv_enlaces_pendientes\') + " " + r.datos.pendientes + ".")\n'
     '          : T(\'srv_sin_correos\');'),
    ('"style=\'font-size:12px;color:" + MARRON_CLARO + "\'>abrir enlace</a>";',
     '"style=\'font-size:12px;color:" + MARRON_CLARO + "\'>"\n'
     '                    + T(\'srv_abrir_enlace\') + "</a>";'),
    ('? " credenciales de Google guardadas en el servidor."\n'
     '            : "No se pudo guardar: " + (r.datos.error || "error");',
     '? " " + T(\'srv_google_guardadas\')\n'
     '            : T(\'no_se_pudo\') + ": " + (r.datos.error || "error");'),
    ('? "Credenciales de Apple guardadas en el servidor."\n'
     '            : "No se pudo guardar: " + (r.datos.error || "error");',
     '? T(\'srv_apple_guardadas\')\n'
     '            : T(\'no_se_pudo\') + ": " + (r.datos.error || "error");'),
]

# ── cadenas de script.js ─────────────────────────────────────────────
SCRIPT = [
    # pie de la paleta
    ("'  <p id=\"paleta-pie\">Esc para cerrar · Ctrl+K (o Cmd+K) desde cualquier pantalla</p>' +",
     "'  <p id=\"paleta-pie\">' + _t('paleta_pie') + '</p>' +"),
    # ficha de lectura del informe
    ("`<div class=\"chip\"><strong>Lectura est.:</strong> ${stats.tiempo_lectura_min ?? '—'} min</div>`;",
     "`<div class=\"chip\"><strong>${_t('rec_tiempo')}</strong> ${stats.tiempo_lectura_min ?? '—'} min</div>`;"),
    ("`<div class=\"chip\"><strong>Párrafos:</strong> ${stats.parrafos ?? '—'}</div>` +",
     "`<div class=\"chip\"><strong>${_t('rec_parrafos')}</strong> ${stats.parrafos ?? '—'}</div>` +"),
    ("`<div class=\"chip\"><strong>Oraciones:</strong> ${stats.oraciones ?? '—'}</div>` +",
     "`<div class=\"chip\"><strong>${_t('rec_oraciones')}</strong> ${stats.oraciones ?? '—'}</div>` +"),
    # nota inferior del panel de autoría IA
    ("'ⓘ Los indicadores se calculan sobre el manuscrito completo. Son orientativos y no sustituyen la revisión humana. La valoración global es la media de los ocho indicadores.'",
     "_t('ia_nota_indicadores')"),
    # estado de los proveedores (panel admin)
    ('estado.innerHTML = `<p>Motor local LibraryDS: <strong style="color:var(--verde-savia);">activo</strong>\n'
     '                ${groqOk ? \' · Groq (LLM real): <strong style="color:var(--verde-savia);">disponible</strong>\'\n'
     '                         : \' · Groq (LLM real): <strong style="color:var(--terracota);">no configurado en el servidor</strong>\'}\n'
     '                · Traducción: <strong>MyMemory</strong></p>`;',
     'estado.innerHTML =\n'
     '            `<p>${_t(\'ia_motor_local\')}: <strong style="color:var(--verde-savia);">${_t(\'activo\')}</strong>\n'
     '                ${groqOk ? ` · ${_t(\'ia_groq_real\')}: <strong style="color:var(--verde-savia);">${_t(\'disponible\')}</strong>`\n'
     '                         : ` · ${_t(\'ia_groq_real\')}: <strong style="color:var(--terracota);">${_t(\'srv_no_config\')}</strong>`}\n'
     '                · ${_t(\'ia_traduccion\')}: <strong>MyMemory</strong></p>`;'),
    # título del panel de administración (ya tiene clave: se comprueba)
    ("        cb.title = 'El panel Documento es la vista base y no puede desactivarse.';",
     "        cb.title = _t('doc_panel_base');"),
    ("'Si no hay clave GROQ_API_KEY configurada, LibraryDS usa el motor estilométrico local, el asistente local y MyMemory (gratuito) para traducciones.'",
     "_t('admin_groq_nota2')"),
]

# ── cadenas del HTML (panel de administración) ───────────────────────
HTML = [
    ('<label class="check-inline"><input type="checkbox" id="config-groq-activo"> Usar Groq (LLM real)</label>',
     '<label class="check-inline" data-i18n-title="admin_groq_usar"\n'
     '                              title="Usar Groq (LLM real)"><input type="checkbox" id="config-groq-activo">\n'
     '                              <span data-i18n="admin_groq_usar">Usar Groq (LLM real)</span></label>'),
    ('<p style="font-size:13px;color:var(--texto-secundario);">\n'
     '                            Si no hay clave GROQ_API_KEY configurada, LibraryDS',
     '<p style="font-size:13px;color:var(--texto-secundario);" data-i18n="admin_groq_nota2">\n'
     '                            Si no hay clave GROQ_API_KEY configurada, LibraryDS'),
    ('<p style="font-size:13px;color:var(--texto-secundario);">\n'
     '                            Servicio autoalojado para fusión y OCR',
     '<p style="font-size:13px;color:var(--texto-secundario);" data-i18n="admin_stirling_nota">\n'
     '                            Servicio autoalojado para fusión y OCR'),
    ('<input type="text" id="config-stirling-url" placeholder="vacío = sin Stirling"',
     '<input type="text" id="config-stirling-url" data-i18n-placeholder="admin_stirling_vacio"\n'
     '                                      placeholder="vacío = sin Stirling"'),
    ('<label class="check-inline" style="margin-top:8px;"><input type="checkbox" id="config-stirling-activo"> Activar Stirling PDF (OCR de PDF escaneados y fusión)</label>',
     '<label class="check-inline" style="margin-top:8px;" data-i18n-title="admin_stirling_activar"\n'
     '                              title="Activar Stirling PDF (OCR de PDF escaneados y fusión)">\n'
     '                              <input type="checkbox" id="config-stirling-activo">\n'
     '                              <span data-i18n="admin_stirling_activar">Activar Stirling PDF (OCR de PDF escaneados y fusión)</span></label>'),
]


def aplicar(ruta, pares):
    t = io.open(ruta, encoding='utf-8').read()
    ok = mal = 0
    for viejo, nuevo in pares:
        n = t.count(viejo)
        if n != 1:
            print(f'  ✗ {n}× {viejo[:66]!r}')
            mal += 1
            continue
        t = t.replace(viejo, nuevo, 1)
        ok += 1
    io.open(ruta, 'w', encoding='utf-8').write(t)
    print(f'  {ruta}: {ok} aplicados · {mal} fallidos')
    return mal


def main():
    mal = 0
    mal += aplicar('frontend/auth.js', AUTH)
    mal += aplicar('frontend/script.js', SCRIPT)
    mal += aplicar('frontend/index.html', HTML)
    return 0 if mal == 0 else 1


sys.exit(main())
