# -*- coding: utf-8 -*-
"""Claves de la ventana de Servidor y textos sueltos (v2.9.1)."""

import io
import sys

RUTA = 'despliegue/generar_diccionarios_i18n.py'

NUEVAS = {
    # ── pie de la paleta ─────────────────────────────────────────────
    'paleta_pie': ('Esc para cerrar · Ctrl+K (o Cmd+K) desde cualquier pantalla',
                   'Esc per tancar · Ctrl+K (o Cmd+K) des de qualsevol pantalla',
                   'Esc to close · Ctrl+K (or Cmd+K) from any screen'),
    # ── pie del panel editorial ──────────────────────────────────────
    'ed_footer_nota': (
        'ⓘ Los indicadores se calculan sobre el manuscrito completo. Son '
        'orientativos y no sustituyen la revisión humana. La valoración '
        'global es la media de los ocho indicadores.',
        'ⓘ Els indicadors es calculen sobre el manuscrit complet. Són '
        'orientatius i no substitueixen la revisió humana. La valoració '
        'global és la mitjana dels vuit indicadors.',
        'ⓘ The indicators are computed over the whole manuscript. They are '
        'indicative and do not replace human review. The overall score is '
        'the average of the eight indicators.'),
    # ── estado de proveedores (panel de administración) ──────────────
    'ia_motor_local': ('Motor local LibraryDS', 'Motor local LibraryDS',
                       'Local LibraryDS engine'),
    'ia_groq_real': ('Groq (LLM real)', 'Groq (LLM real)',
                     'Groq (real LLM)'),
    'ia_traduccion': ('Traducción', 'Traducció', 'Translation'),
    'activo': ('activo', 'actiu', 'active'),
    'disponible': ('disponible', 'disponible', 'available'),
    'srv_no_config': ('no configurado en el servidor',
                      'no configurat al servidor',
                      'not configured on the server'),
    'admin_groq_nota2': (
        'Si no hay clave GROQ_API_KEY configurada, LibraryDS usa el motor '
        'estilométrico local, el asistente local y MyMemory (gratuito) para '
        'traducciones.',
        'Si no hi ha clau GROQ_API_KEY configurada, LibraryDS usa el motor '
        'estilomètric local, l\'assistent local i MyMemory (gratuït) per a '
        'les traduccions.',
        'If no GROQ_API_KEY is configured, LibraryDS uses the local '
        'stylometric engine, the local assistant and MyMemory (free) for '
        'translations.'),
    'doc_panel_base': ('El panel Documento es la vista base y no puede '
                       'desactivarse.',
                       'El panell Document és la vista base i no es pot '
                       'desactivar.',
                       'The Document panel is the base view and cannot be '
                       'disabled.'),
    # ── ventana de Servidor ──────────────────────────────────────────
    'srv_titulo': ('Servidor', 'Servidor', 'Server'),
    'srv_cargando': ('Cargando…', 'Carregant…', 'Loading…'),
    'srv_usuarios': ('Usuarios', 'Usuaris', 'Users'),
    'srv_ph_usuario': ('usuario', 'usuari', 'username'),
    'srv_ph_contrasena': ('contraseña (mín. 8)', 'contrasenya (mín. 8)',
                          'password (min. 8)'),
    'srv_ph_contrasena2': ('contraseña', 'contrasenya', 'password'),
    'srv_rol_nuevo': ('Rol del nuevo usuario', 'Rol del nou usuari',
                      'New user role'),
    'btn_crear': ('Crear', 'Crear', 'Create'),
    'srv_claves_pro': ('Claves Pro', 'Claus Pro', 'Pro keys'),
    'srv_generar_clave': ('Generar clave', 'Generar clau', 'Generate key'),
    'srv_sin_claves': ('Sin claves generadas.',
                       'Sense claus generades.', 'No keys generated.'),
    'srv_ia_groq': ('IA (Groq)', 'IA (Groq)', 'AI (Groq)'),
    'srv_ph_groq': ('Clave de API de Groq', 'Clau d\'API de Groq',
                    'Groq API key'),
    'btn_guardar': ('Guardar', 'Guardar', 'Save'),
    'btn_quitar': ('Quitar', 'Treure', 'Remove'),
    'srv_groq_nota': ('La clave se guarda solo en el servidor (0600) y '
                      'nunca se muestra.',
                      'La clau es guarda només al servidor (0600) i mai es '
                      'mostra.',
                      'The key is stored only on the server (0600) and is '
                      'never shown.'),
    'srv_groq': ('Groq', 'Groq', 'Groq'),
    'srv_clave_admin': ('(clave del administrador)',
                        '(clau de l\'administrador)',
                        '(administrator key)'),
    'srv_clave_entorno': ('(clave del entorno)', '(clau de l\'entorn)',
                          '(environment key)'),
    'srv_sin_clave_groq': ('sin clave — las funciones de IA de segunda '
                           'opinión quedarán inactivas',
                           'sense clau — les funcions d\'IA de segona '
                           'opinió quedaran inactives',
                           'no key — second-opinion AI features stay idle'),
    'srv_oauth_titulo': ('Acceso con Google/Apple',
                         'Accés amb Google/Apple',
                         'Google/Apple sign-in'),
    'srv_google': ('Google', 'Google', 'Google'),
    'srv_apple': ('Apple', 'Apple', 'Apple'),
    'srv_ph_client_id': ('Client ID (público)', 'Client ID (públicic)',
                         'Client ID (public)'),
    'srv_ph_secret': ('Client Secret (se guarda en el servidor)',
                      'Client Secret (es guarda al servidor)',
                      'Client Secret (stored on the server)'),
    'srv_guardar_google': ('Guardar Google', 'Guardar Google',
                           'Save Google'),
    'srv_google_guardadas': ('credenciales de Google guardadas en el '
                             'servidor.',
                             'credencials de Google guardades al servidor.',
                             'Google credentials stored on the server.'),
    'srv_apple_guardadas': ('Credenciales de Apple guardadas en el '
                            'servidor.',
                            'Credencials d\'Apple guardades al servidor.',
                            'Apple credentials stored on the server.'),
    'srv_ph_services_id': ('Services ID (público)', 'Services ID (públicic)',
                           'Services ID (public)'),
    'srv_ph_team_id': ('Team ID', 'Team ID', 'Team ID'),
    'srv_ph_key_id': ('Key ID', 'Key ID', 'Key ID'),
    'srv_ph_p8': ('Contenido del fichero .p8 (AuthKey_XXXXXXXX.p8)',
                  'Contingut del fitxer .p8 (AuthKey_XXXXXXXX.p8)',
                  'Contents of the .p8 file (AuthKey_XXXXXXXX.p8)'),
    'srv_guardar_apple': ('Guardar Apple', 'Guardar Apple', 'Save Apple'),
    'srv_google_consola': (
        'Consola: console.cloud.google.com → Credenciales → ID de cliente '
        'OAuth 2.0 (aplicación web). URI de redirección:',
        'Consola: console.cloud.google.com → Credencials → ID de client '
        'OAuth 2.0 (aplicació web). URI de redirecció:',
        'Console: console.cloud.google.com → Credentials → OAuth 2.0 '
        'Client ID (web application). Redirect URI:'),
    'srv_apple_portal': (
        'Portal de Apple: developer.apple.com → Identifiers → Services ID '
        '(con «Sign In with Apple») y clave .p8 (Sign in with Apple). '
        'URI de redirección y vuelta:',
        'Portal d\'Apple: developer.apple.com → Identifiers → Services ID '
        '(amb «Sign In with Apple») i clau .p8 (Sign in with Apple). '
        'URI de redirecció i tornada:',
        'Apple portal: developer.apple.com → Identifiers → Services ID '
        '(with “Sign In with Apple”) and a .p8 key (Sign in with Apple). '
        'Redirect URI:'),
    'srv_sin_credenciales': ('sin credenciales', 'sense credencials',
                             'no credentials'),
    'srv_sin_credenciales_nota': ('Sin credenciales, los botones de acceso '
                                  'aparecen desactivados.',
                                  'Sense credencials, els botons d\'accés '
                                  'apareixen desactivats.',
                                  'Without credentials, the sign-in buttons '
                                  'appear disabled.'),
    'srv_smtp_titulo': ('Correo (SMTP)', 'Correu (SMTP)', 'Email (SMTP)'),
    'srv_ph_smtp_host': ('servidor SMTP (p. ej. smtp.gmail.com)',
                         'servidor SMTP (p. ex. smtp.gmail.com)',
                         'SMTP server (e.g. smtp.gmail.com)'),
    'srv_ph_remitente': ('remitente (De:)', 'remitent (De:)',
                         'sender (From:)'),
    'srv_starttls': ('STARTTLS', 'STARTTLS', 'STARTTLS'),
    'srv_envio_activo': ('Envío activo', 'Enviament actiu',
                         'Sending enabled'),
    'srv_guardar_correo': ('Guardar correo', 'Guardar correu',
                           'Save email settings'),
    'srv_smtp_nota': ('Mientras el envío esté inactivo, los enlaces de '
                      'recuperación se guardan en el buzón local del '
                      'servidor: no se simula ningún correo enviado.',
                      'Mentre l\'enviament estigui inactiu, els enllaços '
                      'de recuperació es guarden a la bústia local del '
                      'servidor: no es simula cap correu enviat.',
                      'While sending is disabled, recovery links are kept '
                      'in the server\'s local mailbox: no sent email is '
                      'simulated.'),
    'srv_correo_activo': ('Envío de correo: activo.',
                          'Enviament de correu: actiu.',
                          'Email sending: enabled.'),
    'srv_correo_inactivo': ('Envío de correo: INACTIVO (los enlaces quedan '
                            'en el buzón local).',
                            'Enviament de correu: INACTIU (els enllaços '
                            'queden a la bústia local).',
                            'Email sending: DISABLED (links stay in the '
                            'local mailbox).'),
    'srv_sin_correos': ('Sin correos pendientes.',
                        'Sense correus pendents.',
                        'No pending emails.'),
    'srv_enlaces_pendientes': ('Enlaces de recuperación pendientes de '
                               'enviar:',
                               'Enllaços de recuperació pendents d\'enviar:',
                               'Recovery links pending delivery:'),
    'srv_abrir_enlace': ('abrir enlace', 'obrir enllaç', 'open link'),
    'srv_registro_titulo': ('Registro de seguridad',
                            'Registre de seguretat',
                            'Security log'),
    'srv_registro_nota': ('Cambios de contraseña, recuperaciones, vínculos '
                          'y cierres remotos de sesiones.',
                          'Canvis de contrasenya, recuperacions, vincles i '
                          'tancaments remots de sessions.',
                          'Password changes, recoveries, links and remote '
                          'session sign-outs.'),
    'srv_sin_eventos': ('Sin eventos registrados.',
                        'Sense esdeveniments registrats.',
                        'No events recorded.'),
    'srv_estado': ('{usuarios} usuarios · {sesiones} sesiones activas',
                   '{usuarios} usuaris · {sesiones} sessions actives',
                   '{usuarios} users · {sesiones} active sessions'),
    'srv_col_usuario': ('Usuario', 'Usuari', 'User'),
    'srv_col_rol': ('Rol', 'Rol', 'Role'),
    'srv_col_creado': ('Creado', 'Creat', 'Created'),
    'srv_col_correo': ('Correo', 'Correu', 'Email'),
    'srv_col_acciones': ('Acciones', 'Accions', 'Actions'),
    'srv_ph_correo_recuperacion': ('correo (para recuperación)',
                                   'correu (per a la recuperació)',
                                   'email (for recovery)'),
    'srv_bloquear': ('Bloquear', 'Bloquejar', 'Block'),
    'srv_activar': ('Activar', 'Activar', 'Unblock'),
    'srv_tabla_nota': ('El correo se guarda al cambiar de casilla. Es '
                       'imprescindible para poder recuperar la contraseña.',
                       'El correu es guarda en canviar de casella. És '
                       'imprescindible per poder recuperar la contrasenya.',
                       'The email is saved when you leave the field. It is '
                       'required to recover the password.'),
    'srv_no_guardo_correo': ('no se pudo guardar el correo',
                             'no s\'ha pogut guardar el correu',
                             'the email could not be saved'),
    'no_se_pudo': ('No se pudo guardar', 'No s\'ha pogut guardar',
                   'Could not save'),
    # ── panel de administración: Stirling y etiquetas ────────────────
    'admin_groq_usar': ('Usar Groq (LLM real)', 'Usar Groq (LLM real)',
                        'Use Groq (real LLM)'),
    'admin_stirling_nota': (
        'Servicio autoalojado para fusión y OCR de PDF. Desactivado: '
        'mientras no se configure una URL, LibraryDS lee los PDF con su '
        'motor local (pypdf) y no se envía nada a ningún servicio. Al '
        'activarlo, el archivo de la operación que se pida viajará a la '
        'URL indicada.',
        'Servei autoallotjat per a fusió i OCR de PDF. Desactivat: mentre '
        'no es configuri una URL, LibraryDS llegeix els PDF amb el seu '
        'motor local (pypdf) i no s\'envia res a cap servei. En activar-lo, '
        'el fitxer de l\'operació que es demani viatjarà a la URL '
        'indicada.',
        'Self-hosted service for PDF merging and OCR. Disabled: until a URL '
        'is configured, LibraryDS reads PDFs with its local engine (pypdf) '
        'and nothing is sent to any service. When enabled, the file of the '
        'requested operation will travel to the given URL.'),
    'admin_stirling_vacio': ('vacío = sin Stirling',
                             'buit = sense Stirling',
                             'empty = no Stirling'),
    'admin_stirling_activar': ('Activar Stirling PDF (OCR de PDF escaneados '
                               'y fusión)',
                               'Activar Stirling PDF (OCR de PDF escanejats '
                               'i fusió)',
                               'Enable Stirling PDF (scanned PDF OCR and '
                               'merge)'),
}


def parts_join(partes):
    if max(len(x) for x in partes) <= 66:
        return ', '.join(partes)
    return '\n        ' + ',\n        '.join(partes) + '\n    '


def main():
    t = io.open(RUTA, encoding='utf-8').read()
    existentes = set(__import__('re').findall(r'^\s{4}"([a-z_0-9]+)":\s*\(',
                                              t, __import__('re').M))
    faltan = {k: v for k, v in NUEVAS.items() if k not in existentes}
    if not faltan:
        print('  no hay claves nuevas')
        return 0
    lineas = []
    for clave, trio in faltan.items():
        vals = []
        for valor in trio:
            v = valor.replace('\\', '\\\\').replace('"', '\\"')
            v = v.replace('\n', '\\n')
            vals.append(f'"{v}"')
        lineas.append(f'    "{clave}": (' + parts_join(vals) + '),')
    ins = ('\n\n    # ── v2.9.1: ventana de Servidor, pie de la paleta y estados '
           'de IA ──\n' + '\n'.join(lineas))
    cierre = t.rindex('\n}')
    t = t[:cierre] + ins + '\n}' + t[cierre + 3:]
    io.open(RUTA, 'w', encoding='utf-8').write(t)
    print(f'  claves nuevas añadidas: {len(faltan)}')
    return 0


sys.exit(main())
