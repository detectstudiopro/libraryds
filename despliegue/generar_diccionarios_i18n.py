#!/usr/bin/env python3
"""Genera los diccionarios de interfaz ES/CA/EN (Bloque D, v2.5.16).

Una sola estructura ordenada -> tres ficheros JSON con las MISMAS claves en el
MISMO orden. Generarlos desde aquí es lo que garantiza la paridad: un fichero a
mano siempre acaba con una clave de más en un idioma.

Uso:  python3 despliegue/generar_diccionarios_i18n.py
"""
import json
import os

RUTA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                    "frontend", "idiomas")

# clave: (es, ca, en)  — el orden de este dict ES el orden de los JSON.
T = {
    # ── aplicación ──────────────────────────────────────────────
    "app_nombre": ("LibraryDS", "LibraryDS", "LibraryDS"),
    "app_titulo": ("LibraryDS - Análisis Literario",
                   "LibraryDS - Anàlisi Literària",
                   "LibraryDS - Literary Analysis"),
    "app_subtitulo": ("Análisis literario y editorial de manuscritos",
                      "Anàlisi literària i editorial de manuscrits",
                      "Literary and editorial manuscript analysis"),

    # ── navegación ──────────────────────────────────────────────
    "nav_documento": ("📄 Documento", "📄 Document", "📄 Document"),
    "nav_editorial": ("📊 Editorial", "📊 Editorial", "📊 Editorial"),
    "nav_literario": ("✨ Literario", "✨ Literari", "✨ Literary"),
    "nav_correccion": ("🔤 Corrección", "🔤 Correcció", "🔤 Proofreading"),
    "nav_traduccion": ("Traducciones", "Traduccions", "Translations"),
    "nav_ia": ("🤖 Análisis IA", "🤖 Anàlisi IA", "🤖 AI Analysis"),
    "nav_consultas": ("Consultas IA", "Consultes IA", "AI Queries"),
    "nav_admin": ("⚙️", "⚙️", "⚙️"),

    # ── cabecera y sesión ───────────────────────────────────────
    "sesion_usuario": ("Usuario: {usuario}", "Usuari: {usuario}",
                       "User: {usuario}"),
    "sesion_free": ("Acceso Free · Invitado", "Accés Free · Convidat",
                    "Free access · Guest"),
    "sesion_mi_cuenta": ("Mi cuenta", "El meu compte", "My account"),
    "sesion_cerrar": ("Cerrar sesión", "Tancar sessió", "Sign out"),
    "sesion_identificarme": ("Identificarme", "Identificar-me", "Sign in"),
    "sesion_caducada": ("La sesión ha caducado. Vuelve a entrar.",
                        "La sessió ha caducat. Torna a entrar.",
                        "Your session has expired. Please sign in again."),

    # ── ribbon: grupos ──────────────────────────────────────────
    "ribbon_portapapeles": ("PORTAPAPELES", "PORTA-RETALLS", "CLIPBOARD"),
    "ribbon_texto": ("TEXTO", "TEXT", "TEXT"),
    "ribbon_parrafo": ("PÁRRAFO", "PARÀGRAF", "PARAGRAPH"),
    "ribbon_estilos": ("ESTILOS", "ESTILS", "STYLES"),
    "ribbon_revisar": ("REVISAR", "REVISAR", "REVIEW"),
    "ribbon_vistas": ("VISTAS", "VISTES", "VIEWS"),
    "ribbon_ayuda": ("AYUDA", "AJUDA", "HELP"),
    "ribbon_cortar": ("Cortar", "Retallar", "Cut"),
    "ribbon_copiar": ("Copiar", "Copiar", "Copy"),
    "ribbon_pegar": ("Pegar", "Enganxar", "Paste"),
    "ribbon_deshacer": ("Deshacer", "Desfer", "Undo"),
    "ribbon_rehacer": ("Rehacer", "Refer", "Redo"),
    "ribbon_negrita": ("Negrita", "Negreta", "Bold"),
    "ribbon_cursiva": ("Cursiva", "Cursiva", "Italic"),
    "ribbon_subrayado": ("Subrayado", "Subratllat", "Underline"),
    "ribbon_tachado": ("Tachado", "Barrat", "Strikethrough"),
    "ribbon_color": ("Color", "Color", "Colour"),
    "ribbon_resaltar": ("Resaltar", "Ressaltar", "Highlight"),
    "ribbon_izquierda": ("Alinear a la izquierda", "Alinear a l'esquerra",
                         "Align left"),
    "ribbon_centrar": ("Centrar", "Centrar", "Centre"),
    "ribbon_derecha": ("Alinear a la derecha", "Alinear a la dreta",
                       "Align right"),
    "ribbon_justificar": ("Justificar", "Justificar", "Justify"),
    "ribbon_sangria_menos": ("Reducir sangría", "Reduir sagnat",
                             "Decrease indent"),
    "ribbon_sangria_mas": ("Aumentar sangría", "Augmentar sagnat",
                           "Increase indent"),
    "ribbon_lista": ("Lista con viñetas", "Llista amb vinyetes",
                     "Bulleted list"),
    "ribbon_lista_num": ("Lista numerada", "Llista numerada",
                         "Numbered list"),
    "ribbon_normal": ("Normal", "Normal", "Normal"),
    "ribbon_titulo": ("Título", "Títol", "Title"),
    "ribbon_titulo1": ("Título 1", "Títol 1", "Heading 1"),
    "ribbon_titulo2": ("Título 2", "Títol 2", "Heading 2"),
    "ribbon_leer": ("Leer", "Llegir", "Read aloud"),
    "ribbon_ortografia": ("Ortografía", "Ortografia", "Spelling"),
    "ribbon_traducir": ("Traducir", "Traduir", "Translate"),
    "ribbon_idioma": ("Idioma", "Idioma", "Language"),
    "ribbon_comentario": ("Comentario", "Comentari", "Comment"),
    "ribbon_contar": ("Contar", "Comptar", "Count"),
    "ribbon_ayuda_btn": ("Ayuda", "Ajuda", "Help"),
    "ribbon_vista_libro": ("Libro", "Llibre", "Book"),
    "ribbon_vista_paginas": ("Páginas", "Pàgines", "Pages"),
    "ribbon_vista_tipografia": ("Tipografía", "Tipografia", "Typography"),

    # ── panel Documento ────────────────────────────────────────
    "doc_seleccionar": ("📁 Seleccionar archivo", "📁 Seleccionar fitxer",
                        "📁 Choose file"),
    "doc_sin_archivo": ("Ningún archivo cargado", "Cap fitxer carregat",
                        "No file loaded"),
    "doc_palabras": ("{palabras} palabras · {caracteres} caracteres",
                     "{palabras} paraules · {caracteres} caràcters",
                     "{palabras} words · {caracteres} characters"),
    "doc_preparar": ("Preparar análisis", "Preparar anàlisi",
                     "Prepare analysis"),
    "doc_borrar": ("Borrar", "Esborrar", "Delete"),
    "doc_exportar": ("Exportar", "Exportar", "Export"),
    "doc_exportar_datos": ("⬇️ Exportar datos", "⬇️ Exportar dades",
                           "⬇️ Export data"),
    "doc_contar": ("🔢 Contar palabras", "🔢 Comptar paraules",
                   "🔢 Count words"),
    "doc_idioma": ("🗣️ Idioma: {idioma}", "🗣️ Idioma: {idioma}",
                   "🗣️ Language: {idioma}"),
    "doc_idioma_muestreo": ("análisis por muestreo", "anàlisi per mostreig",
                            "sampled analysis"),

    # ── panel Editorial / Literario ────────────────────────────
    "editorial_titulo": ("Análisis Editorial", "Anàlisi Editorial",
                         "Editorial Analysis"),
    "editorial_pendiente": ("El análisis editorial aparecerá después de cargar "
                            "un documento y analizar.",
                            "L'anàlisi editorial apareixerà després de "
                            "carregar un document i analitzar.",
                            "The editorial analysis will appear after loading "
                            "a document and analysing it."),
    "literario_titulo": ("Análisis Literario", "Anàlisi Literària",
                         "Literary Analysis"),
    "literario_pendiente": ("El análisis literario aparecerá después de cargar "
                            "un documento y analizar.",
                            "L'anàlisi literària apareixerà després de "
                            "carregar un document i analitzar.",
                            "The literary analysis will appear after loading "
                            "a document and analysing it."),
    "capitulos": ("Capítulos", "Capítols", "Chapters"),
    "detalle": ("Detalle", "Detall", "Detail"),
    "leyenda": ("Leyenda", "Llegenda", "Legend"),

    # ── panel Corrección ───────────────────────────────────────
    "correccion_titulo": ("Corrección", "Correcció", "Proofreading"),
    "correccion_modo": ("Modo de corrección", "Mode de correcció",
                        "Proofreading mode"),
    "correccion_ortografia": ("Ortografía y gramática", "Ortografia i gramàtica",
                              "Spelling and grammar"),
    "correccion_puntuacion": ("Puntuación", "Puntuació", "Punctuation"),
    "correccion_estilo": ("Estilo", "Estil", "Style"),
    "correccion_aplicar": ("Aplicar todo", "Aplicar tot", "Apply all"),
    "correccion_deshacer": ("Deshacer corrección", "Desfer la correcció",
                            "Undo correction"),
    "correccion_sin_problemas": ("Sin problemas detectados. 🎉",
                                 "Cap problema detectat. 🎉",
                                 "No issues found. 🎉"),
    "correccion_problemas": ("{errores} problema(s) detectado(s) · "
                             "{sugerencias} sugerencia(s)",
                             "{errores} problema(es) detectat(s) · "
                             "{sugerencias} suggeriment(s)",
                             "{errores} issue(s) found · "
                             "{sugerencias} suggestion(s)"),
    "correccion_idiomas_aviso": ("Idiomas detectados: {idiomas}. El corrector "
                                 "revisa sobre {principal}: las palabras de "
                                 "los demás idiomas pueden marcarse como "
                                 "erróneas sin serlo.",
                                 "Idiomes detectats: {idiomas}. El corrector "
                                 "revisa sobre {principal}: les paraules dels "
                                 "altres idiomes poden marcar-se com a "
                                 "errònies sense ser-ho.",
                                 "Detected languages: {idiomas}. The checker "
                                 "works on {principal}: words from other "
                                 "languages may be flagged incorrectly."),

    # ── panel Traducción ───────────────────────────────────────
    "traduccion_titulo": ("Traducciones", "Traduccions", "Translations"),
    "traduccion_de": ("De", "De", "From"),
    "traduccion_a": ("A", "A", "To"),
    "traduccion_auto": ("Detectar automáticamente", "Detectar automàticament",
                        "Detect automatically"),
    "traduccion_texto": ("Texto a traducir", "Text a traduir",
                         "Text to translate"),
    "traduccion_traducir": ("Traducir", "Traduir", "Translate"),
    "traduccion_resultado": ("Traducción", "Traducció", "Translation"),
    "traduccion_origen_doc": ("Documento cargado", "Document carregat",
                              "Loaded document"),
    "traduccion_origen_manual": ("Texto introducido", "Text introduït",
                                 "Entered text"),

    # ── panel Consultas IA ────────────────────────────────────
    "consultas_titulo": ("Consultas IA", "Consultes IA", "AI Queries"),
    "consultas_fuente": ("FUENTE", "FONT", "SOURCE"),
    "consultas_documento": ("📄 Usar texto cargado en Documento",
                            "📄 Usar el text carregat a Document",
                            "📄 Use text loaded in Document"),
    "consultas_adicional": ("📝 Usar texto adicional", "📝 Usar text addicional",
                            "📝 Use additional text"),
    "consultas_sin_texto": ("🚫 Sin texto", "🚫 Sense text", "🚫 No text"),
    "consultas_imagen": ("🔎 Análisis de imagen", "🔎 Anàlisi d'imatge",
                         "🔎 Image analysis"),
    "consultas_texto_imagen": ("✨ Texto → imagen", "✨ Text → imatge",
                               "✨ Text → image"),
    "consultas_imagen_imagen": ("🖼️ Imagen → imagen", "🖼️ Imatge → imatge",
                                "🖼️ Image → image"),
    "consultas_mejorar": ("🛠️ Mejorar imagen", "🛠️ Millorar imatge",
                          "🛠️ Enhance image"),
    "consultas_instruccion": ("INSTRUCCIÓN", "INSTRUCCIÓ", "INSTRUCTION"),
    "consultas_instruccion_ph": ("¿Qué quieres que haga con la fuente?",
                                 "Què vols que faci amb la font?",
                                 "What should I do with the source?"),
    "consultas_analizar": ("Analizar", "Analitzar", "Analyse"),
    "consultas_generar": ("🎨 Generar imagen", "🎨 Generar imatge",
                          "🎨 Generate image"),
    "consultas_transformar": ("🖼️ Transformar imagen", "🖼️ Transformar imatge",
                              "🖼️ Transform image"),
    "consultas_mejorar_btn": ("🛠️ Mejorar imagen", "🛠️ Millorar imatge",
                              "🛠️ Enhance image"),
    "consultas_resultado": ("RESULTADO", "RESULTAT", "RESULT"),
    "consultas_vacio": ("Aquí aparecerá la respuesta.",
                        "Aquí apareixerà la resposta.",
                        "The answer will appear here."),
    "consultas_exportar": ("💾 Exportar", "💾 Exportar", "💾 Export"),
    "consultas_formato": ("Selecciona un formato...", "Selecciona un format...",
                          "Choose a format..."),
    "consultas_sin_formato": ("Elige primero un formato de exportación.",
                              "Tria primer un format d'exportació.",
                              "Choose an export format first."),
    "consultas_exportado": ("RESULTADO EXPORTADO", "RESULTAT EXPORTAT",
                            "RESULT EXPORTED"),

    # ── Administración ─────────────────────────────────────────
    "admin_titulo": ("⚙️ Configuración LibraryDS", "⚙️ Configuració LibraryDS",
                     "⚙️ LibraryDS Settings"),
    "admin_idioma": ("Idioma de interfaz", "Idioma de la interfície",
                     "Interface language"),
    "admin_idioma_etiqueta": ("Idioma:", "Idioma:", "Language:"),
    "admin_pestanas": ("Pestañas visibles", "Pestanyes visibles",
                       "Visible tabs"),
    "admin_servidor": ("🛡️ Servidor", "🛡️ Servidor", "🛡️ Server"),
    "admin_usuarios": ("Usuarios", "Usuaris", "Users"),
    "admin_crear_usuario": ("Crear", "Crear", "Create"),
    "admin_rol": ("Rol", "Rol", "Role"),
    "admin_claves": ("Claves Pro", "Claus Pro", "Pro keys"),
    "admin_generar_clave": ("Generar clave", "Generar clau", "Generate key"),
    "admin_ia": ("IA (Groq)", "IA (Groq)", "AI (Groq)"),
    "admin_guardar": ("Guardar", "Desar", "Save"),
    "admin_quitar": ("Quitar", "Treure", "Remove"),
    "admin_stirling": ("Stirling PDF (opcional)", "Stirling PDF (opcional)",
                       "Stirling PDF (optional)"),
    "admin_registro": ("🛡 Registro de seguridad", "🛡 Registre de seguretat",
                       "🛡 Security log"),
    "admin_oauth": ("🔐 Acceso con Google/Apple", "🔐 Accés amb Google/Apple",
                    "🔐 Google/Apple sign-in"),
    "admin_correo": ("✉ Correo (SMTP)", "✉ Correu (SMTP)", "✉ Email (SMTP)"),
    "admin_proveedores": ("Proveedores de IA", "Proveïdors d'IA",
                          "AI providers"),
    "admin_usuario": ("usuario", "usuari", "username"),
    "admin_contrasena": ("contraseña (mín. 8)", "contrasena (mín. 8)",
                         "password (min. 8)"),
    "admin_nota_idioma": ("La interfaz está disponible en español, catalán e "
                          "inglés.",
                          "La interfície està disponible en castellà, català "
                          "i anglès.",
                          "The interface is available in Spanish, Catalan "
                          "and English."),

    # ── acceso y autenticación ─────────────────────────────────
    "auth_titulo": ("Biblioteca personal", "Biblioteca personal",
                    "Personal library"),
    "auth_usuario": ("Usuario", "Usuari", "Username"),
    "auth_contrasena": ("Contraseña", "Contrasena", "Password"),
    "auth_entrar": ("Entrar", "Entrar", "Sign in"),
    "auth_error_vacios": ("Escribe usuario y contraseña.",
                          "Escriu usuari i contrasena.",
                          "Enter username and password."),
    "auth_error": ("No se pudo entrar", "No s'ha pogut entrar",
                   "Could not sign in"),
    "auth_sin_conexion": ("Sin conexión con el servidor",
                          "Sense connexió amb el servidor",
                          "No connection to the server"),
    "auth_clave_pro": ("Clave Pro", "Clau Pro", "Pro key"),
    "auth_activar_pro": ("Activar Pro", "Activar Pro", "Activate Pro"),
    "pro_pagar": ("Pagar", "Pagar", "Pay"),
    "auth_nota_pro": ("Para activar una clave Pro, escribe también tu usuario "
                      "y contraseña.",
                      "Per activar una clau Pro, escriu també el teu usuari "
                      "i contrasena.",
                      "To activate a Pro key, also enter your username and "
                      "password."),
    "auth_o_entra": ("o entra con", "o entra amb", "or sign in with"),
    "auth_google": ("Continuar con Google", "Continuar amb Google",
                    "Continue with Google"),
    "auth_apple": ("Continuar con Apple", "Continuar amb Apple",
                   "Continue with Apple"),
    "auth_pendiente": ("Pendiente de configurar", "Pendent de configurar",
                       "Not configured yet"),
    "auth_recuperar": ("¿He olvidado mi contraseña?",
                       "He oblidat la contrasena?",
                       "Forgot your password?"),
    "auth_rec_titulo": ("Recuperar contraseña", "Recuperar contrasena",
                        "Reset password"),
    "auth_rec_correo": ("Correo de tu cuenta", "Correu del teu compte",
                        "Your account email"),
    "auth_rec_enviar": ("Enviarme un enlace", "Envia'm un enllaç",
                        "Send me a link"),
    "auth_rec_mensaje": ("Si el correo está registrado, recibirás un enlace "
                         "para poner una contraseña nueva.",
                         "Si el correu està registrat, rebràs un enllaç per "
                         "posar una contrasena nova.",
                         "If the email is registered, you will receive a link "
                         "to set a new password."),
    "auth_rec_pendiente": ("El servidor tiene el correo DESACTIVADO: "
                           "configura el SMTP en Administración.",
                           "El servidor té el correu DESACTIVAT: configura "
                           "l'SMTP a Administració.",
                           "The server has email DISABLED: configure SMTP in "
                           "Administration."),
    "auth_rec_volver": ("Volver al acceso", "Tornar a l'accés",
                        "Back to sign in"),
    "auth_reset_titulo": ("Poner contraseña nueva", "Posar contrasena nova",
                          "Set a new password"),

    # ── acceso Free y prueba gratuita ─────────────────────────
    "free_titulo": ("¿NO TIENES CUENTA PRO? Prueba gratuita de 7 días",
                    "NO TENS COMPTE PRO? Prova gratuïta de 7 dies",
                    "NO PRO ACCOUNT? 7-day free trial"),
    "free_correo": ("Correo para la prueba gratuita",
                    "Correu per a la prova gratuïta",
                    "Email for the free trial"),
    "free_ph_correo": ("tu@correo", "el.teu@correu", "your@email"),
    "free_enviar": ("Enviarme un código", "Envia'm un codi",
                    "Send me a code"),
    "free_codigo": ("Código del correo", "Codi del correu",
                    "Email code"),
    "free_ph_codigo": ("6 cifras del correo", "6 xifres del correu",
                       "6 digits from the email"),
    "free_verificar": ("Verificar y entrar", "Verificar i entrar",
                       "Verify and sign in"),
    "free_reenviar": ("Enviar otro código", "Enviar un altre codi",
                      "Send another code"),
    "free_mensaje": ("Si el correo es válido, recibirás un código de 6 cifras "
                     "para abrir la prueba.",
                     "Si el correu és vàlid, rebràs un codi de 6 xifres per "
                     "obrir la prova.",
                     "If the email is valid, you will receive a 6-digit code "
                     "to start the trial."),
    "free_enviando": ("Enviando el código…", "Enviant el codi…",
                      "Sending the code…"),
    "free_comprobando": ("Comprobando el código…", "Comprovant el codi…",
                         "Checking the code…"),
    "free_recuperada": ("Prueba recuperada en este dispositivo.",
                        "Prova recuperada en aquest dispositiu.",
                        "Trial recovered on this device."),
    "free_sin_correo": ("Escribe tu correo para recibir el código.",
                        "Escriu el teu correu per rebre el codi.",
                        "Enter your email to receive the code."),
    "free_falta_codigo": ("Escribe el correo y el código.",
                          "Escriu el correu i el codi.",
                          "Enter the email and the code."),
    "free_banner": ("Prueba gratuita: te quedan {dias} días de prueba.",
                    "Prova gratuïta: et queden {dias} dies de prova.",
                    "Free trial: {dias} days left."),
    "free_banner_1": ("Prueba gratuita: te queda 1 día de prueba.",
                      "Prova gratuïta: et queda 1 dia de prova.",
                      "Free trial: 1 day left."),
    "free_caducada_titulo": ("Prueba gratuita finalizada",
                             "Prova gratuïta finalitzada",
                             "Free trial finished"),
    "free_caducada_texto": ("Los 7 días de prueba han terminado. Tus "
                            "documentos y análisis guardados no se han "
                            "borrado.",
                            "Els 7 dies de prova han acabat. Els documents i "
                            "anàlisis desats no s'han esborrat.",
                            "The 7-day trial has ended. Your saved documents "
                            "and analyses have not been deleted."),
    "free_caducada_salida": ("Para seguir usando LibraryDS, activa una clave "
                             "Pro desde la pantalla de acceso.",
                             "Per seguir usant LibraryDS, activa una clau Pro "
                             "des de la pantalla d'accés.",
                             "To keep using LibraryDS, activate a Pro key from "
                             "the sign-in screen."),
    "free_caducada_entendido": ("Entendido", "Entès", "Got it"),
    "free_sin_dispositivo": ("Este navegador no permite identificar el "
                             "dispositivo para la prueba.",
                             "Aquest navegador no permet identificar el "
                             "dispositiu per a la prova.",
                             "This browser cannot identify the device for the "
                             "trial."),

    # ── errores y validaciones ─────────────────────────────────
    "error_generico": ("No se pudo contactar con el servidor.",
                       "No s'ha pogut contactar amb el servidor.",
                       "Could not contact the server."),
    "error_sin_sesion": ("Acceso sin autenticar.", "Accés sense autenticar.",
                         "Not authenticated."),
    "error_solo_admin": ("Solo el administrador.", "Només l'administrador.",
                         "Administrator only."),
    "error_no_encontrado": ("No encontrado.", "No trobat.", "Not found."),
    "error_texto_vacio": ("No hay texto para analizar.",
                          "No hi ha text per analitzar.",
                          "No text to analyse."),
    "error_demasiado_largo": ("El texto es demasiado largo.",
                              "El text és massa llarg.",
                              "The text is too long."),
    "error_formato": ("Formato no soportado.", "Format no admès.",
                      "Unsupported format."),
    "val_minimo": ("Mínimo {n} caracteres.", "Mínim {n} caràcters.",
                   "Minimum {n} characters."),
    "aviso_guardado": ("Guardado.", "Desat.", "Saved."),
    "aviso_cargando": ("Cargando…", "Carregant…", "Loading…"),
    "aviso_analizando": ("Analizando…", "Analitzant…", "Analysing…"),

    # ── comunes ────────────────────────────────────────────────
    "comun_cerrar": ("Cerrar", "Tancar", "Close"),
    "comun_cancelar": ("Cancelar", "Cancel·lar", "Cancel"),
    "comun_aceptar": ("Aceptar", "Acceptar", "Accept"),
    "comun_si": ("Sí", "Sí", "Yes"),
    "comun_no": ("No", "No", "No"),
    "comun_guardar": ("Guardar", "Desar", "Save"),
    "comun_eliminar": ("Eliminar", "Eliminar", "Delete"),
    "comun_volver": ("Volver", "Tornar", "Back"),
    "comun_estado": ("Estado", "Estat", "Status"),
    "comun_acciones": ("Acciones", "Accions", "Actions"),
    "comun_rol": ("Rol", "Rol", "Role"),
    "comun_correo": ("Correo", "Correu", "Email"),
    "comun_creado": ("Creado", "Creat", "Created"),
    "comun_nota": ("Nota", "Nota", "Note"),
    "comun_idioma": ("Idioma", "Idioma", "Language"),
    "comun_vacio": ("Sin datos.", "Sense dades.", "No data."),

    # ── panel Documento: acciones y análisis ───────────────────
    "doc_borrar_btn": ("🗑️ Borrar", "🗑️ Esborrar", "🗑️ Delete"),
    "doc_preparar_btn": ("▶️ Preparar análisis", "▶️ Preparar anàlisi",
                         "▶️ Prepare analysis"),
    "doc_editorial_indicadores": ("Indicadores técnicos y narrativos",
                                  "Indicadors tècnics i narratius",
                                  "Technical and narrative indicators"),
    "doc_editorial_categorias": ("🎬 Presencia por categorías",
                                 "🎬 Presència per categories",
                                 "🎬 Presence by category"),
    "doc_editorial_categorias_nota": ("Tipos de escena detectados en el "
                                      "manuscrito",
                                      "Tipus d'escena detectats al manuscrit",
                                      "Scene types detected in the manuscript"),
    "doc_editorial_coherencia": ("✓ Coherencia e incongruencias",
                                 "✓ Coherència i incoherències",
                                 "✓ Consistency and inconsistencies"),
    "doc_editorial_coherencia_nota": ("Posibles incoherencias detectadas "
                                      "automáticamente",
                                      "Possibles incoherències detectades "
                                      "automàticament",
                                      "Possible inconsistencies detected "
                                      "automatically"),
    "doc_editorial_revisar": ("⚠️ Aspectos que conviene revisar",
                              "⚠️ Aspectes que convé revisar",
                              "⚠️ Points worth reviewing"),
    "lit_legibilidad": ("Legibilidad", "Llegibilitat", "Readability"),
    "lit_riqueza": ("Riqueza léxica", "Riquesa lèxica", "Lexical richness"),
    "lit_elementos": ("Elementos marcados", "Elements marcats",
                      "Flagged elements"),
    "lit_duplicados": ("Duplicados", "Duplicats", "Duplicates"),
    "lit_frases": ("Frases repetidas", "Frases repetides",
                   "Repeated sentences"),
    "lit_manuscrito": ("Manuscrito analizado", "Manuscrit analitzat",
                       "Analysed manuscript"),
    "lit_ir_capitulo": ("Ir a capítulo", "Anar al capítol", "Go to chapter"),

    # ── panel Corrección ───────────────────────────────────────
    "correccion_corregir_orto": ("🔤 Corregir ortografía",
                                 "🔤 Corregir ortografia",
                                 "🔤 Fix spelling"),
    "correccion_corregir_punt": ("❗ Corregir puntuación",
                                 "❗ Corregir puntuació",
                                 "❗ Fix punctuation"),
    "correccion_conteo": ("Errores: {errores} | Sugerencias: {sugerencias}",
                          "Errors: {errores} | Suggeriments: {sugerencias}",
                          "Errors: {errores} | Suggestions: {sugerencias}"),
    "correccion_ayuda": ("Haz clic sobre un error resaltado para ver la "
                         "sugerencia.",
                         "Fes clic sobre un error ressaltat per veure'n el "
                         "suggeriment.",
                         "Click a highlighted error to see the suggestion."),

    # ── panel Traducción ───────────────────────────────────────
    "trad_origen": ("Origen del texto", "Origen del text", "Text source"),
    "trad_documento": ("Documento completo", "Document complet",
                       "Whole document"),
    "trad_seleccion": ("Selección en Documento", "Selecció a Document",
                       "Selection in Document"),
    "trad_cargar": ("📥 Cargar", "📥 Carregar", "📥 Load"),
    "trad_instrucciones": ("Instrucciones adicionales",
                           "Instruccions addicionals",
                           "Additional instructions"),
    "trad_traducir_btn": ("🔄 Traducir", "🔄 Traduir", "🔄 Translate"),
    "trad_resultado": ("Resultado de la traducción", "Resultat de la traducció",
                       "Translation result"),
    "trad_vacio": ("La traducción aparecerá aquí.",
                   "La traducció apareixerà aquí.",
                   "The translation will appear here."),

    # ── idiomas (nombres visibles) ─────────────────────────────
    "idioma_es": ("Español", "Espanyol", "Spanish"),
    "idioma_en": ("Inglés", "Anglès", "English"),
    "idioma_ca": ("Catalán", "Català", "Catalan"),
    "idioma_fr": ("Francés", "Francès", "French"),
    "idioma_de": ("Alemán", "Alemany", "German"),
    "idioma_it": ("Italiano", "Italià", "Italian"),
    "idioma_pt": ("Portugués", "Portuguès", "Portuguese"),

    # ── Análisis IA ────────────────────────────────────────────
    "ia_titulo": ("🤖 Análisis de Autoría IA", "🤖 Anàlisi d'Autoria IA",
                  "🤖 AI Authorship Analysis"),
    "ia_humano": ("Probablemente Humano", "Probablement Humà",
                  "Probably Human"),
    "ia_ambiguo": ("Zona ambigua", "Zona ambigua", "Ambiguous zone"),
    "ia_ia": ("Compatible con IA", "Compatible amb IA", "AI-compatible"),

    # ── Consultas IA: parámetros de mejora ─────────────────────
    "consultas_mejora_nitidez": ("Eliminar ruido y mejorar nitidez",
                                 "Eliminar soroll i millorar nitidesa",
                                 "Remove noise and improve sharpness"),
    "consultas_mejora_restaurar": ("Restaurar foto", "Restaurar foto",
                                   "Restore photo"),
    "consultas_mejora_color": ("Restaurar + color", "Restaurar + color",
                               "Restore + colour"),
    "consultas_mejora_resolucion": ("Aumentar resolución",
                                    "Augmentar resolució",
                                    "Increase resolution"),
    "consultas_restauracion": ("RESTAURACIÓN", "RESTAURACIÓ", "RESTORATION"),
    "consultas_restauracion_suave": ("Suave", "Suau", "Light"),
    "consultas_restauracion_alta": ("Alta", "Alta", "High"),
    "consultas_personas": ("PROTECCIÓN DE PERSONAS", "PROTECCIÓ DE PERSONES",
                           "PEOPLE PROTECTION"),
    "consultas_personas_max": ("Máxima — no modificar caras ni personas",
                               "Màxima — no modificar cares ni persones",
                               "Maximum — do not alter faces or people"),
    "consultas_texto_cargado": ("TEXTO CARGADO", "TEXT CARREGAT",
                                "LOADED TEXT"),
    "consultas_imagen_lbl": ("IMAGEN", "IMATGE", "IMAGE"),

    # ── Administración: IA y Stirling ──────────────────────────
    "admin_ia_titulo": ("Proveedores de IA (autoría, consultas y traducción "
                        "literaria)",
                        "Proveïdors d'IA (autoria, consultes i traducció "
                        "literària)",
                        "AI providers (authorship, queries and literary "
                        "translation)"),
    "admin_ia_consultando": ("Consultando disponibilidad…",
                             "Consultant disponibilitat…",
                             "Checking availability…"),
    "admin_groq_usar": ("Usar Groq (LLM real)", "Usar Groq (LLM real)",
                        "Use Groq (real LLM)"),
    "admin_groq_modelo": ("Modelo Groq:", "Model Groq:", "Groq model:"),
    "admin_stirling_url": ("URL del servicio (p. ej. "
                           "http://192.168.1.10:8080):",
                           "URL del servei (p. ex. "
                           "http://192.168.1.10:8080):",
                           "Service URL (e.g. http://192.168.1.10:8080):"),
    "admin_stirling_activar": ("Activar Stirling PDF (OCR de PDF escaneados "
                               "y fusión)",
                               "Activar Stirling PDF (OCR de PDF escanejats "
                               "i fusió)",
                               "Enable Stirling PDF (scanned PDF OCR and "
                               "merge)"),
    "stir_no_consulta": ("No se pudo consultar el estado del servidor.", "No s'ha pogut consultar l'estat del servidor.", "Could not query the server status."),
    "stir_sin_comprobar": ("Sin comprobar (pulsa «Probar conexión»)", "Sense comprovar (prem «Provar connexió»)", "Unchecked (press “Test connection”)"),
    "stir_desactivado": ("Desactivado", "Desactivat", "Disabled"),
    "stir_probando": ("Probando…", "Provant…", "Testing…"),
    "stir_no_probar": ("No se pudo probar la conexión.", "No s'ha pogut provar la connexió.", "Could not test the connection."),
    "admin_stirling_probar": ("🔌 Probar conexión", "🔌 Provar connexió",
                              "🔌 Test connection"),
    "admin_guardar_config": ("Guardar configuración", "Desar configuració",
                             "Save settings"),

    # ── navegación y cabeceras de panel (texto visible exacto) ──
    "nav_solo_documento": ("Documento", "Document", "Document"),
    "nav_solo_editorial": ("Editorial", "Editorial", "Editorial"),
    "nav_solo_literario": ("Literario", "Literari", "Literary"),
    "nav_solo_correccion": ("Corrección", "Correcció", "Proofreading"),
    "nav_solo_traducciones": ("Traducciones", "Traduccions", "Translations"),
    "nav_solo_ia": ("Análisis IA", "Anàlisi IA", "AI Analysis"),
    "nav_solo_consultas": ("Consultas IA", "Consultes IA", "AI Queries"),
    "panel_editorial": ("📊 Análisis Editorial", "📊 Anàlisi Editorial",
                        "📊 Editorial Analysis"),
    "panel_literario": ("📚 Análisis Literario", "📚 Anàlisi Literària",
                        "📚 Literary Analysis"),
    "panel_correccion": ("🔧 Corrección", "🔧 Correcció",
                         "🔧 Proofreading"),
    "panel_traducciones": ("🌐 Traducciones", "🌐 Traduccions",
                           "🌐 Translations"),
    "panel_consultas": ("💬 Consultas IA", "💬 Consultes IA",
                        "💬 AI Queries"),
    "panel_documento": ("📄 Documento", "📄 Document", "📄 Document"),
    "panel_ia": ("🤖 Análisis IA", "🤖 Anàlisi IA", "🤖 AI Analysis"),
    "correccion_conteo_inicial": ("Errores: 0 | Sugerencias: 0",
                                  "Errors: 0 | Suggeriments: 0",
                                  "Errors: 0 | Suggestions: 0"),
    "trad_auto_lbl": ("Detección automática", "Detecció automàtica",
                      "Automatic detection"),

    # ── pantalla de acceso y cuenta (auth.js) ─────────────────
    "auth_entrar_btn": ("Entrar", "Entrar", "Sign in"),
    "auth_free_btn": ("Entrar como Free", "Entrar com a Free",
                      "Continue as Free"),
    "auth_ph_usuario": ("tu usuario", "el teu usuari", "your username"),
    "auth_ph_contrasena": ("tu contraseña", "la teva contrasena",
                           "your password"),
    "auth_ph_pro": ("Clave Pro (LDS-…)", "Clau Pro (LDS-…)",
                    "Pro key (LDS-…)"),
    "auth_error_free": ("No se pudo abrir el acceso Free",
                        "No s'ha pogut obrir l'accés Free",
                        "Could not start Free access"),
    "auth_clave_invalida": ("Clave Pro: {motivo}", "Clau Pro: {motivo}",
                            "Pro key: {motivo}"),
    "auth_clave_no_valida": ("no válida", "no vàlida", "not valid"),
    "cuenta_titulo": ("Mi cuenta", "El meu compte", "My account"),
    "cuenta_metodos": ("Métodos de acceso", "Mètodes d'accés",
                       "Sign-in methods"),
    "cuenta_usuario": ("Usuario", "Usuari", "Username"),
    "cuenta_sin_correo": ("sin correo registrado", "sense correu registrat",
                          "no email registered"),
    "cuenta_cambiar_pw": ("Cambiar contraseña", "Canviar contrasena",
                          "Change password"),
    "cuenta_pw_actual": ("Contraseña actual", "Contrasena actual",
                         "Current password"),
    "cuenta_pw_nueva": ("Contraseña nueva", "Contrasena nova",
                        "New password"),
    "cuenta_pw_repetir": ("Repetir la contraseña nueva",
                          "Repeteix la contrasena nova",
                          "Repeat the new password"),
    "cuenta_pw_minimo": ("La contraseña necesita 8 caracteres o más.",
                         "La contrasena necessita 8 caràcters o més.",
                         "The password needs 8 characters or more."),
    "cuenta_pw_no_coincide": ("Las contraseñas nuevas no coinciden.",
                              "Les contrasenes noves no coincideixen.",
                              "The new passwords do not match."),
    "cuenta_pw_cambiada": ("Contraseña actualizada.",
                           "Contrasena actualitzada.",
                           "Password updated."),
    "cuenta_cerrar_otros": ("Cerrar sesión en los demás dispositivos",
                            "Tancar sessió als altres dispositius",
                            "Sign out on other devices"),
    "cuenta_metodo_contrasena": ("Contraseña", "Contrasenya", "Password"),
    "cuenta_metodo_google": ("Google", "Google", "Google"),
    "cuenta_metodo_apple": ("Apple", "Apple", "Apple"),
    "cuenta_sin_metodos": ("Sin métodos de acceso.",
                           "Sense mètodes d'accés.",
                           "No sign-in methods."),
    "cuenta_vincular": ("Vincular", "Vincular", "Link"),
    "cuenta_activa": ("activa", "activa", "active"),
    "cuenta_sin_definir": ("sin definir", "sense definir", "not set"),
    "cuenta_desvincular": ("Desvincular", "Desvincular", "Unlink"),
    "cuenta_correo": ("correo (para recuperación)",
                      "correu (per a recuperació)",
                      "email (for recovery)"),
    "cuenta_ph_correo": ("tu@correo", "el.teu@correu", "your@email"),
    "reset_token_ph": ("enlace o código", "enllaç o codi", "link or code"),
    "reset_titulo": ("Poner contraseña nueva", "Posar contrasena nova",
                     "Set a new password"),
    "oauth_titulo": ("🔐 Acceso con Google/Apple", "🔐 Accés amb Google/Apple",
                     "🔐 Google/Apple sign-in"),
    "oauth_redir": ("URI de redirección y vuelta:", "URI de redirecció i tornada:",
                    "Redirect URI:"),
    "oauth_sin_correo": ("Este acceso está desactivado: no hay credenciales "
                         "configuradas, así que no se simula ningún correo "
                         "enviado.",
                         "Aquest accés està desactivat: no hi ha credencials "
                         "configurades, així que no es simula cap correu "
                         "enviat.",
                         "This sign-in is disabled: no credentials are "
                         "configured, so no email is simulated."),
    "oauth_google_title": ("Entrar con tu cuenta de Google",
                           "Entrar amb el teu compte de Google",
                           "Sign in with your Google account"),
    "oauth_apple_title": ("Entrar con tu ID de Apple",
                          "Entrar amb el teu ID d'Apple",
                          "Sign in with your Apple ID"),
    "smtp_titulo": ("✉ Correo (SMTP)", "✉ Correu (SMTP)", "✉ Email (SMTP)"),

    # ── diálogos y mensajes de script.js ──────────────────────
    "dlg_cortar": ("✂️ Portapapeles", "✂️ Porta-retalls", "✂️ Clipboard"),
    "dlg_pegar": ("📌 Pegar", "📌 Enganxar", "📌 Paste"),
    "dlg_color": ("🅰️ Color del texto", "🅰️ Color del text",
                  "🅰️ Text colour"),
    "dlg_resaltado": ("🖍️ Resaltado", "🖍️ Ressaltat", "🖍️ Highlight"),
    "dlg_ayuda": ("❓ Ayuda del Ribbon", "❓ Ajuda del Ribbon",
                  "❓ Ribbon help"),
    "dlg_contar": ("🔢 Recuento del documento", "🔢 Recompte del document",
                   "🔢 Document count"),
    "dlg_lectura": ("🔊 Lectura en voz alta", "🔊 Lectura en veu alta",
                    "🔊 Read aloud"),
    "dlg_idioma": ("🗣️ Idioma del documento", "🗣️ Idioma del document",
                   "🗣️ Document language"),
    "dlg_ortografia": ("Aa✓ Ortografía y gramática", "Aa✓ Ortografia i gramàtica",
                       "Aa✓ Spelling and grammar"),
    "dlg_analisis_ia": ("🧠 Análisis IA", "🧠 Anàlisi IA", "🧠 AI analysis"),
    "dlg_exportar": ("Exportar datos", "Exportar dades", "Export data"),
    "dlg_analisis_editorial": ("Análisis editorial", "Anàlisi editorial",
                               "Editorial analysis"),
    "dlg_comentario": ("💬 Comentario", "💬 Comentari", "💬 Comment"),
    "dlg_nuevo_comentario": ("💬 Nuevo comentario", "💬 Nou comentari",
                             "💬 New comment"),
    "dlg_comentarios": ("💬 Comentarios del documento",
                        "💬 Comentaris del document",
                        "💬 Document comments"),
    "msg_doc_vacio": ("El documento está vacío. Escribe o carga texto para "
                      "escucharlo.",
                      "El document està buit. Escriu o carrega text per "
                      "escoltar-lo.",
                      "The document is empty. Type or load text to listen."),
    "msg_doc_vacio_corto": ("Carga o escribe un documento primero.",
                            "Carrega o escriu un document primer.",
                            "Load or type a document first."),
    "msg_analizando": ("Analizando el documento con el motor de corrección…",
                       "Analitzant el document amb el motor de correcció…",
                       "Analysing the document with the proofreading engine…"),
    "btn_aplicar_correccion": ("Aplicar correcciones al documento",
                               "Aplicar correccions al document",
                               "Apply corrections to document"),
    "btn_borrar_comentario": ("Eliminar comentario", "Eliminar comentari",
                              "Delete comment"),
    "btn_ver_todos": ("Ver todos", "Veure'ls tots", "View all"),
    "est_pensando": ("Pensando…", "Pensant…", "Thinking…"),
    "est_generando": ("Generando…", "Generant…", "Generating…"),
    "est_mejorando": ("Mejorando…", "Millorant…", "Enhancing…"),
    "est_traduciendo": ("Traduciendo…", "Traduint…", "Translating…"),
    "est_analizando": ("Analizando…", "Analitzant…", "Analysing…"),
    "msg_sin_documento_consulta": ("No hay documento cargado. Selecciona "
                                   "FUENTE «Sin texto» o carga un documento "
                                   "en el panel Documento.",
                                   "No hi ha document carregat. Selecciona "
                                   "FONT «Sense text» o carrega un document "
                                   "al panell Document.",
                                   "No document loaded. Select SOURCE «No "
                                   "text» or load one in the Document panel."),
    "msg_escribe_texto_adicional": ("Escribe el texto adicional a usar como "
                                    "fuente.",
                                    "Escriu el text addicional a usar com a "
                                    "font.",
                                    "Type the additional text to use as the "
                                    "source."),
    "msg_escribe_instruccion": ("Escribe la pregunta o instrucción en la "
                                "zona «Instrucción».",
                                "Escriu la pregunta o instrucció a la zona "
                                "«Instrucció».",
                                "Type your question or instruction in the "
                                "«Instruction» area."),
    "msg_carga_imagen": ("Carga primero una imagen en la zona IMAGEN.",
                         "Carrega primer una imatge a la zona IMATGE.",
                         "Load an image in the IMAGE area first."),
    "msg_carga_imagen_mejorar": ("Carga primero la imagen a mejorar.",
                                 "Carrega primer la imatge a millorar.",
                                 "Load the image to enhance first."),
    "msg_carga_imagen_transf": ("Carga la imagen base para la "
                                "transformación.",
                                "Carrega la imatge base per a la "
                                "transformació.",
                                "Load the base image for the transformation."),
    "msg_sin_resultado_exportable": ("No hay resultado exportable todavía.",
                                     "No hi ha resultat exportable encara.",
                                     "No exportable result yet."),
    "msg_imagen_no_descargable": ("No se pudo descargar la imagen. Vuelve a "
                                  "generar el resultado.",
                                  "No s'ha pogut descarregar la imatge. "
                                  "Torna a generar el resultat.",
                                  "The image could not be downloaded. "
                                  "Generate the result again."),
    "msg_sin_texto_traducir": ("No hay texto que traducir.",
                               "No hi ha text per traduir.",
                               "No text to translate."),
    "msg_sin_texto_analizar": ("No hay texto que analizar.",
                               "No hi ha text per analitzar.",
                               "No text to analyse."),
    "msg_sin_texto_corregir": ("No hay texto para corregir.",
                               "No hi ha text per corregir.",
                               "No text to proofread."),
    "msg_analisis_listo": ("Análisis listo.", "Anàlisi llesta.",
                           "Analysis ready."),
    "msg_exportado": ("exportado", "exportat", "exported"),
    "msg_copiado": ("Copiado ✓", "Copiat ✓", "Copied ✓"),
    "doc_restaurado_sesion": ("restaurado de la sesión anterior",
                              "restaurat de la sessió anterior",
                              "restored from the previous session"),
    "correccion_sugerencias_lbl": ("sugerencia(s)", "suggeriment(s)",
                                   "suggestion(s)"),
    "correccion_errores_lbl": ("error(es)", "error(s)", "error(s)"),
    "correccion_sin_capitulos": ("(sin capítulos)", "(sense capítols)",
                                 "(no chapters)"),
    "consultas_fuente_texto": ("documento", "document", "document"),
    "consultas_sugerencias_lbl": ("sugerencia(s)", "suggeriment(s)",
                                  "suggestion(s)"),

    # ── tooltips (title) de controles — consolidación v2.8.1 ───────
    "tt_acciones": ("Buscar acciones (Ctrl+K)", "Cercar accions (Ctrl+K)",
                    "Search actions (Ctrl+K)"),
    "tt_fuente": ("Fuente", "Font", "Font"),
    "tt_tamano": ("Tamaño", "Mida", "Size"),
    "tt_color": ("Color del texto", "Color del text", "Text colour"),
    "tt_resaltado": ("Resaltado", "Ressaltat", "Highlight"),
    "tt_vietas": ("Viñetas", "Vinyetes", "Bullets"),
    "tt_numeracion": ("Numeración", "Numeració", "Numbering"),
    "tt_leer": ("Leer en voz alta", "Llegir en veu alta", "Read aloud"),
    "tt_idioma_doc": ("Idioma del documento", "Idioma del document",
                      "Document language"),
    "tt_contar": ("Contar palabras", "Comptar paraules", "Count words"),
    "tt_vista": ("Vista del documento: Libro, Páginas o Tipografía",
                 "Vista del document: Llibre, Pàgines o Tipografia",
                 "Document view: Book, Pages or Typography"),
    "tt_lectura": ("Modo lectura sin distracciones",
                   "Mode lectura sense distraccions",
                   "Distraction-free reading mode"),

    # ── glosario y manual (línea v2.7.0/v2.8.0, recuperadas en la
    #    consolidación v2.8.1: se habían perdido al regenerar los JSON) ──
    "ribbon_manual_btn": ("Manual", "Manual", "User manual"),
    "glossary_title": ("📖 Glosario del documento",
                       "📖 Glossari del document",
                       "📖 Document glossary"),
    "glossary_term": ("Término", "Terme", "Term"),
    "glossary_term_ph": ("Término, nombre o personaje",
                         "Terme, nom o personatge",
                         "Term, name or character"),
    "glossary_type": ("Tipo", "Tipus", "Type"),
    "glossary_def": ("Definición o nota", "Definició o nota",
                     "Definition or note"),
    "glossary_def_ph": ("Definición o nota (opcional)",
                        "Definició o nota (opcional)",
                        "Definition or note (optional)"),
    "glossary_add": ("➕ Añadir", "➕ Afegir", "➕ Add"),
    "glossary_use": ("Usar el glosario como contexto en las traducciones",
                     "Usar el glossari com a context en les traduccions",
                     "Use the glossary as context for translations"),
    "ribbon_lectura": ("Lectura", "Lectura", "Reading"),

    "ctx_sin_contenido": ("Sin contenido todavía", "Sense contingut encara",
                          "No content yet"),
    "ctx_palabras": ("({n} palabras)", "({n} paraules)", "({n} words)"),
    "ctx_recuento": ("{n} palabras · {m} caracteres",
                     "{n} paraules · {m} caràcters",
                     "{n} words · {m} characters"),
    "ctx_palabras_archivo": ("{nombre} ({n} palabras)",
                             "{nombre} ({n} paraules)",
                             "{nombre} ({n} words)"),

    # Etiquetas de los indicadores editoriales
    "ed_lbl_ritmo": ("Ritmo", "Ritme", "Pace"),
    "ed_lbl_dialogo": ("Diálogo", "Diàleg", "Dialogue"),
    "ed_lbl_estructura": ("Estructura", "Estructura", "Structure"),
    "ed_lbl_temp": ("Coherencia temporal", "Coherència temporal",
                    "Temporal coherence"),
    "ed_lbl_esp": ("Coherencia espacial", "Coherència espacial",
                   "Spatial coherence"),
    "ed_lbl_pers": ("Personajes", "Personatges", "Characters"),
    "ed_lbl_rep": ("Repeticiones", "Repeticions", "Repetitions"),
    "ed_lbl_desc": ("Descripción", "Descripció", "Description"),
    "ed_distrib_txt": (
        "Por defecto se muestra el reparto entre las categorías detectadas "
        "(su suma es el 100 %). Marca la casilla inferior para ver la "
        "presencia sobre el total del manuscrito, donde las categorías pueden "
        "solaparse y la suma superar el 100 %.",
        "Per defecte es mostra el repartiment entre les categories detectades "
        "(la seva suma és el 100 %). Marca la casella inferior per veure la "
        "presència sobre el total del manuscrit, on les categories poden "
        "solapar-se i la suma pot superar el 100 %.",
        "By default the split among detected categories is shown (they add up "
        "to 100 %). Tick the box below to see presence over the whole "
        "manuscript, where categories may overlap and the sum may exceed "
        "100 %."),
    "ed_distrib_chk": (
        "Ver la distribución sobre el total del manuscrito. Sin marcar, se "
        "muestra el reparto entre las categorías detectadas (su suma es el "
        "100 %).Las categorías pueden solaparse.",
        "Veure la distribució sobre el total del manuscrit. Sense marcar, es "
        "mostra el repartiment entre les categories detectades (la seva suma "
        "és el 100 %). Les categories poden solapar-se.",
        "Show the distribution over the whole manuscript. Unticked, the split "
        "among detected categories is shown (they add up to 100 %). Categories "
        "may overlap."),
    "ed_nota_orientativa": (
        "💡 Estas detecciones son orientativas. Conviene revisar las "
        "secciones señaladas.",
        "💡 Aquestes deteccions són orientatives. Convé revisar les seccions "
        "senyalades.",
        "💡 These detections are indicative. The highlighted sections are "
        "worth reviewing."),
    "lit_sub_detalle": (
        "Haz clic sobre cualquier elemento resaltado para ver su detalle. "
        "Desplaza dentro del recuadro para leer el manuscrito completo.",
        "Fes clic sobre qualsevol element ressaltat per veure'n el detall. "
        "Desplaça't dins del requadre per llegir el manuscrit complet.",
        "Click any highlighted element to see its detail. Scroll inside the "
        "box to read the whole manuscript."),
    "lit_cap_nav": ("Ir a capítulo", "Anar al capítol", "Go to chapter"),

    # Estados vacíos de cada panel
    "panel_editorial_desc": (
        "Es una herramienta indispensable de autocrítica profesional para saber qué funciona y qué hay que reescribir antes de enviar un texto o manuscrito a una editorial o autoeditarlo.",
        "És una eina indispensable d'autocrítica professional per saber què funciona i què s'ha de reescriure abans d'enviar un text o manuscrit a una editorial o d'autoeditar-lo.",
        "An indispensable tool of professional self-criticism: it shows what works and what must be rewritten before sending a text or manuscript to a publisher, or before self-publishing it."
    ),
    "panel_literario_desc": (
        "Es el proceso metódico de descomposición, examen e interpretación de una obra literaria para comprender sus elementos constitutivos, su significado profundo y el mecanismo formal utilizado por el autor.",
        "És el procés metòdic de descomposició, examen i interpretació d'una obra literària per comprendre els seus elements constitutius, el seu significat profund i el mecanisme formal utilitzat per l'autor.",
        "The methodical process of breaking down, examining and interpreting a literary work in order to understand its constituent elements, its deeper meaning and the formal mechanism used by the author."
    ),
    "panel_ia_desc": (
        "Es el proceso de investigar y verificar el origen, la trazabilidad digital, las huellas de estilo y las evidencias técnicas (como metadatos o patrones lingüísticos) para determinar en qué medida un texto, imagen u obra ha sido creado por un humano o generado por un sistema de inteligencia artificial",
        "És el procés d'investigar i verificar l'origen, la traçabilitat digital, les petjades d'estil i les evidències tècniques (com metadades o patrons lingüístics) per determinar en quina mesura un text, imatge o obra ha estat creat per un humà o generat per un sistema d'intel·ligència artificial",
        "The process of investigating and verifying the origin, the digital traceability, the stylistic fingerprints and the technical evidence (such as metadata or linguistic patterns) in order to determine to what extent a text, image or work was created by a human or generated by an artificial intelligence system."
    ),
    "ev_titulo_editorial": ("Análisis editorial", "Anàlisi editorial",
                            "Editorial analysis"),
    "ev_texto_editorial": (
        "Todavía no has preparado el análisis. Carga o escribe un documento "
        "en la pestaña Documento y pulsa «Preparar análisis».",
        "Encara no has preparat l'anàlisi. Carrega o escriu un document a la "
        "pestanya Document i prem «Preparar anàlisi».",
        "You have not prepared the analysis yet. Load or write a document in "
        "the Document tab and press “Prepare analysis”."),
    "ev_titulo_literario": ("Análisis literario", "Anàlisi literària",
                            "Literary analysis"),
    "ev_texto_literario": (
        "El análisis del manuscrito aparece aquí después de pulsar "
        "«Preparar análisis» con un documento cargado.",
        "L'anàlisi del manuscrit apareixerà aquí després de prem "
        "«Preparar anàlisi» amb un document carregat.",
        "The manuscript analysis appears here after pressing “Prepare "
        "analysis” with a document loaded."),
    "ev_titulo_correccion": ("Corrección", "Correcció", "Proofreading"),
    "ev_texto_correccion": (
        "Pulsa «Corregir ortografía» o «Corregir puntuación» para revisar el "
        "documento cargado. Los errores se resaltan y se pueden consultar uno "
        "a uno.",
        "Prem «Corregir ortografia» o «Corregir puntuació» per revisar el "
        "document carregat. Els errors es ressalten i es poden consultar un a "
        "un.",
        "Press “Correct spelling” or “Correct punctuation” to check the loaded "
        "document. Errors are highlighted and can be reviewed one by one."),
    "ev_titulo_traduccion": ("Traducción", "Traducció", "Translation"),
    "ev_texto_traduccion": (
        "Elige los idiomas y pulsa «Traducir». También puedes traducir solo "
        "la selección del documento.",
        "Tria els idiomes i prem «Traduir». També pots traduir només la "
        "selecció del document.",
        "Choose the languages and press “Translate”. You can also translate "
        "just the document selection."),
    "ev_titulo_ia": ("Análisis de autoría IA", "Anàlisi d'autoria IA",
                     "Authorship AI analysis"),
    "ev_texto_ia": (
        "Es una estimación estadística orientativa, no un veredicto. Pulsa "
        "«Preparar análisis» para ejecutarla sobre el documento activo.",
        "És una estimació estadística orientativa, no un veredicte. Prem "
        "«Preparar anàlisi» per executar-la sobre el document actiu.",
        "It is an indicative statistical estimate, not a verdict. Press "
        "“Prepare analysis” to run it on the active document."),
    "ev_titulo_consultas": ("Consultas IA", "Consultes IA", "AI queries"),
    "ev_texto_consultas": (
        "Elige una fuente y pulsa «Analizar». La respuesta aparecerá en este "
        "panel.",
        "Tria una font i prem «Analitzar». La resposta apareixerà en aquest "
        "panell.",
        "Choose a source and press “Analyse”. The answer will appear in this "
        "panel."),

    # Traducciones
    "trad_origen_ph": ("El texto a traducir aparecerá aquí (o pégalo "
                       "directamente)",
                       "El text a traduir apareixerà aquí (o enganxa'l "
                       "directament)",
                       "The text to translate will appear here (or paste it "
                       "directly)"),
    "trad_instrucciones_ph": (
        "Ej.: registro literario, trata a los personajes de usted, conserva "
        "los nombres propios…",
        "Ex.: registre literari, tracta els personatges de vostè, conserva "
        "els noms propis…",
        "E.g.: literary register, address the characters formally, keep "
        "proper names…"),
    "trad_detectado": ("(detectado)", "(detectat)",
                       "(detected)"),
    "trad_destino_vacio": ("La traducción aparecerá aquí.",
                           "La traducció apareixerà aquí.",
                           "The translation will appear here."),

    # Panel de autoría IA (maquetación del informe)
    "ia_aviso": ("Es una estimación estadística orientativa, no un veredicto definitivo de autoría. Los datos se preparan con «Preparar análisis» en la pestaña Documento.", "És una estimació estadística orientativa, no un veredicte definitiu d'autoria. Les dades es preparen amb «Preparar anàlisi» a la pestanya Document.", "It is an indicative statistical estimate, not a definitive verdict on authorship. The data is prepared with “Prepare analysis” in the Document tab."),
    "ia_sub_indicadores": ("Indicadores calculados", "Indicadors calculats",
                           "Calculated indicators"),
    "ia_sub_evidencias": ("Evidencias en el texto", "Evidències al text",
                          "Evidence in the text"),
    "ia_sub_bloques": ("Documento largo: análisis por bloques",
                       "Document llarg: anàlisi per blocs",
                       "Long document: block analysis"),
    "ia_sub_limitaciones": ("Limitaciones", "Limitacions", "Limitations"),
    "ia_res_principal": ("Resultado principal", "Resultat principal",
                         "Main result"),
    "ia_res_confianza": ("confianza de la estimación", "confiança de "
                          "l'estimació", "confidence of the estimate"),
    "ia_bloques_txt": ("{n} bloques; probabilidad IA media {m}%; dispersión "
                       "entre bloques {d}.",
                       "{n} blocs; probabilitat IA mitjana {m}%; dispersió "
                       "entre blocs {d}.",
                       "{n} blocks; mean AI probability {m}%; spread between "
                       "blocks {d}."),
    "ia_bloques_heterogeneo": (" (texto heterogéneo: la confianza baja)",
                               " (text heterogeni: la confiança baixa)",
                               " (heterogeneous text: lower confidence)"),
    "ia_pie_motor": ("Motor:", "Motor:", "Engine:"),
    "ia_pie_nota": ("Resultado orientativo; no sustituye la valoración "
                    "humana.",
                    "Resultat orientatiu; no substitueix la valoració humana.",
                    "Indicative result; it does not replace human judgement."),
    "ia_groq_titulo": ("Segunda opinión (LLM Groq, si el administrador lo "
                       "activó):",
                       "Segona opinió (LLM Groq, si l'administrador ho va "
                       "activar):",
                       "Second opinion (Groq LLM, if the administrator "
                       "enabled it):"),
    "ia_groq_compat": ("% compatible con IA — ", "% compatible amb IA — ",
                       "% compatible with AI — "),
    "ia_cat_humano": ("Probablemente humano", "Probablement humà",
                      "Probably human"),
    "ia_cat_ambiguo": ("Zona ambigua", "Zona ambigua", "Ambiguous zone"),
    "ia_cat_ia": ("Compatible con IA", "Compatible amb IA",
                  "Compatible with AI"),

    # Consultas IA: fuentes y estados
    "con_fuente_documento": ("📄 Usar texto cargado en Documento",
                             "📄 Usar el text carregat a Document",
                             "📄 Use text loaded in Document"),
    "con_fuente_adicional": ("📝 Usar texto adicional",
                             "📝 Usar text addicional",
                             "📝 Use additional text"),
    "con_fuente_sin_texto": ("🚫 Sin texto", "🚫 Sense text", "🚫 No text"),
    "con_fuente_imagen": ("🔎 Análisis de imagen", "🔎 Anàlisi d'imatge",
                          "🔎 Image analysis"),
    "con_fuente_texto_a_imagen": ("✨ Texto → imagen", "✨ Text → imatge",
                                  "✨ Text → image"),
    "con_fuente_imagen_a_imagen": ("🖼️ Imagen → imagen",
                                    "🖼️ Imatge → imatge",
                                    "🖼️ Image → image"),
    "con_fuente_mejorar_imagen": ("🛠️ Mejorar imagen", "🛠️ Millorar imatge",
                                  "🛠️ Improve image"),
    "con_doc_cargado": ("Documento cargado: {nombre}. Se usará como fuente "
                        "del análisis.",
                        "Document carregat: {nombre}. S'usarà com a font de "
                        "l'anàlisi.",
                        "Document loaded: {nombre}. It will be used as the "
                        "source of the analysis."),
    "con_sin_documento": ("No hay documento cargado.",
                          "No hi ha cap document carregat.",
                          "No document loaded."),
    "con_texto_adicional": ("Se usará el texto que escribas en el cuadro "
                            "TEXTO ADICIONAL.",
                            "S'usarà el text que escriguis al quadre TEXT "
                            "ADDICIONAL.",
                            "The text you write in the ADDITIONAL TEXT box "
                            "will be used."),
    "con_sin_texto": ("Consulta directa sin texto de entrada. La conversación "
                      "usa el asistente local de LibraryDS.",
                      "Consulta directa sense text d'entrada. La conversa usa "
                      "l'assistent local de LibraryDS.",
                      "Direct query with no input text. The conversation uses "
                      "the local LibraryDS assistant."),
    "con_img_cargada": ("Imagen cargada: {nombre}. El análisis hará OCR con "
                        "tesseract y responderá.",
                        "Imatge carregada: {nombre}. L'anàlisi farà OCR amb "
                        "tesseract i respondrà.",
                        "Image loaded: {nombre}. The analysis will run OCR "
                        "with tesseract and reply."),
    "con_img_cargar": ("Carga una imagen en la zona IMAGEN (será procesada "
                       "localmente con OCR).",
                       "Carrega una imatge a la zona IMATGE (es processarà "
                       "localment amb OCR).",
                       "Load an image in the IMAGE area (it will be processed "
                       "locally with OCR)."),
    "con_txt_img_prompt": ("Escribe la instrucción (prompt) en la zona "
                           "INSTRUCCIÓN y pulsa «Generar imagen».",
                           "Escriu la instrucció (prompt) a la zona "
                           "INSTRUCCIÓ i prem «Generar imatge».",
                           "Write the instruction (prompt) in the INSTRUCTION "
                           "area and press “Generate image”."),
    "con_img_a_img_trans": ("Se transformará la imagen cargada según la "
                            "instrucción.",
                            "Es transformarà la imatge carregada segons la "
                            "instrucció.",
                            "The loaded image will be transformed according "
                            "to the instruction."),
    "con_img_a_img_cargar": ("Carga una imagen y escribe la instrucción para "
                             "transformarla.",
                             "Carrega una imatge i escriu la instrucció per "
                             "transformar-la.",
                             "Load an image and write the instruction to "
                             "transform it."),
    "con_mejorar_ok": ("Imagen cargada: {nombre}. Ajusta los parámetros y "
                       "pulsa «🛠️ Mejorar imagen».",
                       "Imatge carregada: {nombre}. Ajusta els paràmetres i "
                       "prem «🛠️ Millorar imatge».",
                       "Image loaded: {nombre}. Adjust the parameters and "
                       "press “🛠️ Improve image”."),
    "con_mejorar_cargar": ("Carga la imagen a mejorar con los parámetros de "
                           "nitidez/restauración.",
                           "Carrega la imatge a millorar amb els paràmetres "
                           "de nitidesa/restauració.",
                           "Load the image to improve with the "
                           "sharpness/restoration parameters."),
    "con_etiq_texto_cargado": ("TEXTO CARGADO", "TEXT CARREGAT",
                               "LOADED TEXT"),
    "con_etiq_trabajar": ("TEXTO SOBRE EL QUE TRABAJAR",
                          "TEXT SOBRE EL QUE TREBALLAR", "TEXT TO WORK ON"),
    "con_etiq_imagen": ("IMAGEN", "IMATGE", "IMAGE"),
    "con_etiq_prompt": ("PROMPT", "PROMPT", "PROMPT"),
    "con_etiq_texto": ("TEXTO", "TEXT", "TEXT"),
    "gen_imagen_btn": ("🎨 Generar imagen", "🎨 Generar imatge",
                       "🎨 Generate image"),
    "transf_imagen_btn": ("🖼️ Transformar imagen", "🖼️ Transformar imatge",
                          "🖼️ Transform image"),
    "mejorar_imagen_btn": ("🛠️ Mejorar imagen", "🛠️ Millorar imatge",
                           "🖼️ Improve image".replace("🖼️", "🛠️")),
    "con_instruccion_necesaria": ("Escribe la instrucción (prompt) para "
                                  "generar la imagen.",
                                  "Escriu la instrucció (prompt) per generar "
                                  "la imatge.",
                                  "Write the instruction (prompt) to generate "
                                  "the image."),

    # Cabecera y cuenta
    "auth_badge_free": ("🔍 Acceso Free · Invitado",
                        "🔍 Accés Free · Convidat",
                        "🔍 Free access · Guest"),
    "auth_identificarme": ("Identificarme", "Identificar-me", "Sign in"),
    "auth_identificarme_title": ("Entrar con una cuenta propia",
                                 "Entrar amb un compte propi",
                                 "Sign in with your own account"),
    "auth_mi_cuenta": ("Mi cuenta", "El meu compte", "My account"),
    "auth_mi_cuenta_title": ("Mi cuenta: métodos de acceso y contraseña",
                             "El meu compte: mètodes d'accés i contrasenya",
                             "My account: sign-in methods and password"),
    "auth_cerrar_sesion": ("Cerrar sesión", "Tancar sessió", "Sign out"),
    "auth_badge_free_pre": ("Acceso Free", "Accés Free", "Free access"),
    "auth_badge_invitado": ("Invitado", "Convidat", "Guest"),
    "auth_badge_usuario": ("Usuario", "Usuari", "User"),
    "cuenta_titulo_ventana": ("Mi cuenta", "El meu compte", "My account"),
    "cuenta_cerrar_otros": ("Cerrar sesión en los demás dispositivos",
                            "Tancar sessió als altres dispositius",
                            "Sign out on all other devices"),
    "auth_cerrar_sesion_title": ("Cerrar sesión", "Tancar sessió",
                                 "Sign out"),

    # ── v2.8.2 (2ª tanda): documento, ribbon, glosario, cuenta,
    #    indicadores IA y paleta de acciones ──────────────────────
    "doc_restaurado": ("{nombre} (restaurado de la sesión anterior)", "{nombre} (restaurat de la sessió anterior)", "{nombre} (restored from the previous session)"),
    "aviso_preparar_sin_texto": (
        "No hay texto que analizar. Carga o escribe un documento y vuelve a pulsar «Preparar texto».",
        "No hi ha text per analitzar. Carrega o escriu un document i torna a prémer «Preparar text».",
        "There is no text to analyse. Load or write a document and press “Prepare text” again."
    ),
    "dlg_preparar_analisis": ("🧠 Preparar análisis", "🧠 Preparar anàlisi", "🧠 Prepare analysis"),
    "lang_es": ("Español", "Espanyol", "Spanish"),
    "lang_en": ("Inglés", "Anglès", "English"),
    "lang_ca": ("Catalán", "Català", "Catalan"),
    "lang_fr": ("Francés", "Francès", "French"),
    "lang_de": ("Alemán", "Alemany", "German"),
    "lang_it": ("Italiano", "Italià", "Italian"),
    "lang_pt": ("Portugués", "Portuguès", "Portuguese"),
    "lang_auto": ("Detección automática", "Detecció automàtica", "Automatic detection"),
    "lang_detectando": ("Detectando el idioma del documento…", "Detectant l'idioma del document…", "Detecting the document language…"),
    "lang_sin_documento": ("No hay documento cargado: no se puede detectar.", "No hi ha cap document carregat: no es pot detectar.", "No document loaded: it cannot be detected."),
    "lang_explicacion": (
        "Este idioma lo usa la lectura en voz alta y el origen al traducir. En «Detección automática» se calcula en cada documento.",
        "Aquest idioma l'usa la lectura en veu alta i l'origen en traduir. En «Detecció automàtica» es calcula en cada document.",
        "This language is used for reading aloud and as the source when translating. In “Automatic detection” it is computed for each document."
    ),
    "lang_sin_senal": (
        "No hay señal suficiente para afirmar el idioma (texto corto o mezcla muy equilibrada).",
        "No hi ha senyal suficient per afirmar l'idioma (text curt o barreja molt equilibrada).",
        "There is not enough signal to confirm the language (short text or a very even mix)."
    ),
    "lang_predominante": ("Idioma predominante:", "Idioma predominant:", "Predominant language:"),
    "lang_confianza": ("(confianza {n} %)", "(confiança {n} %)", "(confidence {n} %)"),
    "lang_muestreo_corto": ("análisis por muestreo",
                            "anàlisi per mostreig",
                            "analysis by sampling"),
    "lang_muestreo": (
        "Documento grande: análisis por muestreo de inicio, centro y final.",
        "Document gran: anàlisi per mostreig d'inici, centre i final.",
        "Large document: analysis by sampling the beginning, middle and end."
    ),
    "dlg_pegar_texto": (
        "Por seguridad, el navegador puede bloquear el pegado automático.<br>Haz clic dentro del documento y usa Ctrl/Cmd+V.",
        "Per seguretat, el navegador pot bloquejar l'enganxament automàtic.<br>Fes clic dins del document i usa Ctrl/Cmd+V.",
        "For security, the browser may block automatic pasting.<br>Click inside the document and use Ctrl/Cmd+V."
    ),
    "doc_sin_texto_primero": ("Carga o escribe un documento primero.", "Carrega o escriu un document primer.", "Load or write a document first."),
    "rec_palabras": ("Palabras:", "Paraules:", "Words:"),
    "rec_caracteres": ("Caracteres:", "Caràcters:", "Characters:"),
    "rec_sin_espacios": ("(sin espacios: {n})", "(sense espais: {n})", "(no spaces: {n})"),
    "rec_oraciones": ("Oraciones:", "Oracions:", "Sentences:"),
    "rec_parrafos": ("Párrafos:", "Paràgrafs:", "Paragraphs:"),
    "rec_tiempo": ("Tiempo de lectura est.:", "Temps de lectura est.:", "Est. reading time:"),
    "com_cita": ("Cita seleccionada:", "Fragment seleccionat:", "Selected quote:"),
    "com_ver_todos": ("Ver todos los comentarios ({n})", "Veure tots els comentaris ({n})", "View all comments ({n})"),
    "com_sin_comentarios": (
        "No hay comentarios en este documento todavía. Selecciona una parte del texto y pulsa «Comentario» en el Ribbon.",
        "No hi ha comentaris en aquest document encara. Selecciona una part del text i prem «Comentari» a la Ribbon.",
        "There are no comments in this document yet. Select part of the text and press “Comment” in the Ribbon."
    ),
    "com_placeholder": ("Escribe el comentario sobre el documento…", "Escriu el comentari sobre el document…", "Write a comment about the document…"),
    "com_guardar": ("Guardar comentario", "Guardar comentari", "Save comment"),
    "cor_analizando": ("Analizando el documento con el motor de corrección…",
                      "Analitzant el document amb el motor de correcció…",
                      "Analysing the document with the proofreading engine…"),
    "correccion_sin_texto": ("Carga o escribe un documento para corregir.", "Carrega o escriu un document per corregir.", "Load or write a document to correct."),
    "correccion_corrigiendo": ("Corrigiendo", "Corregint", "Correcting"),
    "correccion_aplicar_todo": ("Aplicar todo al documento", "Aplicar tot al document", "Apply everything to the document"),
    "correccion_confirm": (
        "El motor propone correcciones sobre el documento.\n\nErrores detectados: {errores} · con sugerencia concreta: {sugerencias}\n\nTras aplicar, podrás deshacerlo con «↩️ Deshacer corrección». ¿Aplicar las correcciones?",
        "El motor proposa correccions sobre el document.\n\nErrors detectats: {errores} · amb suggerència concreta: {sugerencias}\n\nDesprés d'aplicar, podràs desfer-ho amb «↩️ Desfer la correcció». Vols aplicar les correccions?",
        "The engine proposes corrections on the document.\n\nDetected errors: {errores} · with a concrete suggestion: {sugerencias}\n\nAfter applying, you can undo it with “↩️ Undo correction”. Apply the corrections?"
    ),
    "cor_sin_problemas": ("Sin problemas ortográficos detectados. 🎉", "Sense problemes ortogràfics detectats. 🎉", "No spelling problems detected. 🎉"),
    "cor_aplicar": ("Aplicar correcciones al documento", "Aplicar les correccions al document", "Apply corrections to the document"),
    "lectura_salir": ("Salir de lectura (Esc)", "Sortir de lectura (Esc)", "Exit reading (Esc)"),
    "ayuda_portapapeles": (
        "Portapapeles: cortar, copiar, pegar, deshacer y rehacer sobre el documento.",
        "Portaretalls: tallar, copiar, enganxar, desfer i refer sobre el document.",
        "Clipboard: cut, copy, paste, undo and redo on the document."
    ),
    "ayuda_texto": (
        "Texto: fuente, tamaño, negrita, cursiva, subrayado, tachado, color y resaltado.",
        "Text: font, mida, negreta, cursiva, subratllat, tatxonat, color i ressaltat.",
        "Text: font, size, bold, italic, underline, strikethrough, colour and highlight."
    ),
    "ayuda_parrafo": ("Párrafo: alineaciones, sangrías, viñetas y numeración.", "Paràgraf: alineacions, sagnies, vinyetes i numeració.", "Paragraph: alignment, indents, bullets and numbering."),
    "ayuda_estilos": ("Estilos: aplica Normal, Título, Título 1 y Título 2.", "Estils: aplica Normal, Títol, Títol 1 i Títol 2.", "Styles: apply Normal, Title, Heading 1 and Heading 2."),
    "ayuda_revisar": (
        "Revisar: lectura en voz alta, ortografía, traducir, idioma, comentarios y recuento.",
        "Revisar: lectura en veu alta, ortografia, traduir, idioma, comentaris i recompte.",
        "Review: read aloud, spelling, translate, language, comments and word count."
    ),
    "ayuda_vistas": (
        "Vistas: Libro, Páginas y Tipografía cambian la presentación del documento.",
        "Vistes: Llibre, Pàgines i Tipografia canvien la presentació del document.",
        "Views: Book, Pages and Typography change how the document is presented."
    ),
    "ayuda_ayuda": ("Ayuda: abre esta pantalla.", "Ajuda: obre aquesta pantalla.", "Help: opens this screen."),
    "ayuda_formato": (
        "El formato real se guarda con el documento; el análisis (Editorial, Literario, Corrección…) se calcula sobre el texto.",
        "El format real es guarda amb el document; l'anàlisi (Editorial, Literària, Correcció…) es calcula sobre el text.",
        "The real formatting is saved with the document; the analysis (Editorial, Literary, Proofreading…) is computed on the text."
    ),
    "glosario_vacio_texto": (
        "Aún no hay entradas. Añade términos, nombres propios, personajes o lugares para tenerlos a mano al traducir.",
        "Encara no hi ha entrades. Afegeix termes, noms propis, personatges o llocs per tenir-los a mà en traduir.",
        "There are no entries yet. Add terms, proper names, characters or places to have them at hand when translating."
    ),
    "glosario_tipo_termino": ("Término", "Terme", "Term"),
    "glosario_tipo_propio": ("Nombre propio", "Nom propi", "Proper name"),
    "glosario_tipo_personaje": ("Personaje", "Personatge", "Character"),
    "glosario_tipo_lugar": ("Lugar", "Lloc", "Place"),
    "glosario_tipo_variante": ("Variante", "Variant", "Variant"),
    "glosario_tipo_definicion": ("Definición", "Definició", "Definition"),
    "glosario_tipo_nota": ("Nota", "Nota", "Note"),
    "glosario_quitar": ("Quitar {termino}", "Treure {termino}", "Remove {termino}"),
    "ia_ind_variabilidad": ("Variabilidad de frases", "Variabilitat de frases", "Sentence variability"),
    "ia_ind_ttr": ("Riqueza léxica (TTR)", "Riquesa lèxica (TTR)", "Lexical richness (TTR)"),
    "ia_ind_inicios": ("Inicios repetidos", "Inicis repetits", "Repeated openings"),
    "ia_ind_conectores": ("Densidad de conectores", "Densitat de connectors", "Connector density"),
    "cuenta_pestana": ("Mi cuenta", "El meu compte", "My account"),
    "cuenta_correo_lbl": ("correo:", "correu:", "email:"),
    "cuenta_rol_lbl": ("rol:", "rol:", "role:"),
    "cuenta_no_config": ("no configurado en el servidor", "no configurat al servidor", "not configured on the server"),
    "cuenta_vinculada": ("vinculada", "vinculada", "linked"),
    "cuenta_sin_vincular": ("sin vincular", "sense vincular", "not linked"),
    "cuenta_definir_pw": ("Definir contraseña (esta cuenta entró con Google/Apple)", "Definir contrasenya (aquest compte va entrar amb Google/Apple)", "Set a password (this account signed in with Google/Apple)"),
    "cuenta_definir": ("Definir", "Definir", "Set"),
    "btn_guardar": ("Guardar", "Guardar", "Save"),
    "cuenta_sin_acceso": ("(sin acceso)", "(sense accés)", "(no access)"),
    "cuenta_oauth_texto": (
        "Vincular Google o Apple demuestra que controlas ambas identidades: se hace desde aquí, con tu sesión abierta.",
        "Vincular Google o Apple demostra que controles ambdues identitats: es fa des d'aquí, amb la sessió oberta.",
        "Linking Google or Apple proves you control both identities: it is done from here, with your session open."
    ),
    "cuenta_contrasena": ("Contraseña", "Contrasenya", "Password"),
    "cuenta_sesiones": ("Sesiones", "Sessions", "Sessions"),
    "cuenta_confirm_cerrar": (
        "¿Cerrar la sesión de todos los demás dispositivos?\n\nTendrán que volver a entrar. Esta sesión sigue abierta.",
        "Vols tancar la sessió de tots els altres dispositius?\n\nHauran de tornar a entrar. Aquesta sessió segueix oberta.",
        "Sign out all other devices?\n\nThey will have to sign in again. This session stays open."
    ),
    "cuenta_sesiones_ok": ("Sesiones cerradas: {n}.", "Sessions tancades: {n}.", "Sessions closed: {n}."),
    "cuenta_no_pudo": ("No se pudo: {error}", "No s'ha pogut: {error}", "Could not: {error}"),
    "paleta_ph": ("Buscar acción… (↑↓ para moverte, Enter para ejecutar)",
                  "Cercar acció… (↑↓ per moure\u2019t, Enter per executar)",
                  "Search action… (↑↓ to move, Enter to run)"),
    "paleta_vacio": ("Ninguna acción coincide.",
                      "Cap acció coincide.",
                      "No matching action."),
    "acc_documento": ("Documento", "Document", "Document"),
    "cat_ir_a": ("Ir a", "Anar a", "Go to"),
    "acc_analisis_editorial": ("Análisis editorial", "Anàlisi editorial", "Editorial analysis"),
    "acc_analisis_literario": ("Análisis literario", "Anàlisi literària", "Literary analysis"),
    "acc_correccion": ("Corrección", "Correcció", "Proofreading"),
    "acc_traducciones": ("Traducciones", "Traduccions", "Translations"),
    "acc_analisis_de_autoria_ia": ("Análisis de autoría IA", "Anàlisi d'autoria IA", "Authorship AI analysis"),
    "acc_consultas_ia": ("Consultas IA", "Consultes IA", "AI queries"),
    "acc_preparar_analisis": ("Preparar análisis", "Preparar anàlisi", "Prepare analysis"),
    "cat_documento": ("Documento", "Document", "Document"),
    "acc_seleccionar_archivo": ("Seleccionar archivo", "Seleccionar fitxer", "Select file"),
    "acc_exportar_documento": ("Exportar documento", "Exportar document", "Export document"),
    "acc_borrar_documento": ("Borrar documento", "Esborrar document", "Delete document"),
    "acc_corregir_ortografia": ("Corregir ortografía", "Corregir ortografia", "Correct spelling"),
    "cat_correccion": ("Corrección", "Correcció", "Proofreading"),
    "acc_corregir_puntuacion": ("Corregir puntuación", "Corregir puntuació", "Correct punctuation"),
    "acc_traducir": ("Traducir", "Traduir", "Translate"),
    "cat_traduccion": ("Traducción", "Traducció", "Translation"),
    "acc_contar_palabras": ("Contar palabras", "Comptar paraules", "Count words"),
    "acc_leer_en_voz_alta": ("Leer en voz alta", "Llegir en veu alta", "Read aloud"),
    "acc_ayuda": ("Ayuda", "Ajuda", "Help"),
    "cat_aplicacion": ("Aplicación", "Aplicació", "Application"),
    "acc_administracion": ("Administración", "Administració", "Administration"),

    # ── v2.9.1: ventana de Servidor, pie de la paleta y estados de IA ──
    "borrar_confirmar_titulo": ("¿Borrar el documento activo?", "Vols esborrar el document actiu?", "Delete the active document?"),
    "borrar_confirmar_texto": (
        "Se limpian el contenido de trabajo, el nombre, las estadísticas y los resultados de análisis de todas las pestañas. El archivo original NO se elimina de tu equipo.",
        "Es netegen el contingut de treball, el nom, les estadístiques i els resultats d'anàlisi de totes les pestanyes. El fitxer original NO s'elimina del teu equip.",
        "This clears the working content, the name, the statistics and the analysis results of every tab. The original file is NOT deleted from your computer."
    ),
    "ocr_cancelado": ("Reconocimiento cancelado.", "Reconeixement cancel·lat.", "Recognition cancelled."),
    "ocr_tiempo": ("{segundos} s transcurridos", "{segundos} s transcorreguts", "{segundos} s elapsed"),
    "ocr_idioma_distinto": (
        "El texto recono­cido parece estar en {medido} (confianza {confianza} %), pero se ha usado el modelo de {usado}. Puedes volver a reconocerlo con el modelo correcto.",
        "El text reconegut sembla estar en {medido} (confiança {confianza} %), però s'ha usat el model de {usado}. Pots tornar a reconèixer-lo amb el model correcte.",
        "The recognised text appears to be in {medido} (confidence {confianza} %), but the {usado} model was used. You can recognise it again with the correct model."
    ),
    "ocr_reconocer_con": ("Reconocer con {idioma}", "Reconèixer amb {idioma}", "Recognise with {idioma}"),
    "ocr_dejar_asi": ("Dejarlo así", "Deixar-ho així", "Leave it as is"),
    "ocr_aviso_heic": (
        "Formato HEIC: se convertirá a imagen dentro de la aplicación para poder reconocerlo.",
        "Format HEIC: es convertirà en imatge dins de l'aplicació per poder reconèixer-lo.",
        "HEIC format: it will be converted to an image inside the app so it can be recognised."
    ),
    "ocr_idioma_no_interfaz": ("El idioma de reconocimiento es el del DOCUMENTO, no el de la interfaz: puedes elegirlo tú aquí abajo.", "L'idioma de reconeixement és el del DOCUMENT, no el de la interfície: pots triar-lo tu aquí baix.", "The recognition language is the DOCUMENT's language, not the interface language: you choose it below."),
    "ocr_titulo": ("Reconocimiento de texto (OCR)", "Reconeixement de text (OCR)", "Text recognition (OCR)"),
    "ocr_proceso_titulo": ("Reconociendo el documento", "Reconeguent el document", "Recognising the document"),
    "ocr_consent_explica": (
        "Este documento no tiene texto que se pueda extraer: es una imagen o un PDF escaneado.",
        "Aquest document no té text que es pugui extreure: és una imatge o un PDF escanejat.",
        "This document has no text that can be extracted: it is an image or a scanned PDF."
    ),
    "ocr_consent_local": (
        "El reconocimiento se ejecuta EN TU DISPOSITIVO, con los recursos de tu equipo.",
        "El reconeixement s'executa AL TEU DISPOSITIU, amb els recursos del teu equip.",
        "Recognition runs ON YOUR DEVICE, using your own machine's resources."
    ),
    "ocr_consent_privado": (
        "El documento NO se envía a ningún servicio externo: nada sale de tu navegador.",
        "El document NO s'envia a cap servei extern: res surt del teu navegador.",
        "The document is NOT sent to any external service: nothing leaves your browser."
    ),
    "ocr_consent_recursos": (
        "Puede consumir memoria y procesador, sobre todo en teléfonos móviles.",
        "Pot consumir memòria i processador, sobretot en telèfons mòbils.",
        "It may use memory and processor, especially on mobile phones."
    ),
    "ocr_consent_descarga": (
        "Se descargará el motor OCR y los datos del idioma elegido ({peso}). El navegador los guarda para no repetir la descarga.",
        "Es descarregarà el motor OCR i les dades de l'idioma escollit ({peso}). El navegador els guarda per no repetir la descàrrega.",
        "The OCR engine and the data for the chosen language ({peso}) will be downloaded. Your browser keeps them so it is not downloaded again."
    ),
    "ocr_consent_rechazo": (
        "Puedes rechazarlo y seguir trabajando con documentos que tengan texto extraíble.",
        "Pots rebutjar-ho i continuar treballant amb documents que tinguin text extraïble.",
        "You can decline and keep working with documents that have extractable text."
    ),
    "ocr_idioma_lbl": ("Idioma del documento:", "Idioma del document:", "Document language:"),
    "ocr_aceptar": ("Reconocer texto", "Reconèixer text", "Recognise text"),
    "ocr_rechazar": ("No, gracias", "No, gràcies", "No, thanks"),
    "ocr_cancelar": ("Cancelar", "Cancel·lar", "Cancel"),
    "ocr_cerrar": ("Cerrar", "Tancar", "Close"),
    "ocr_reintentar": ("Reintentar", "Reintentar", "Retry"),
    "ocr_preparando": ("Preparando el documento…", "Preparant el document…", "Preparing the document…"),
    "ocr_cargando_motor": ("Cargando el motor de reconocimiento…", "Carregant el motor de reconeixement…", "Loading the recognition engine…"),
    "ocr_iniciando": ("Preparando el idioma {idioma}…", "Preparant l'idioma {idioma}…", "Preparing the {idioma} language…"),
    "ocr_cargando_idioma": ("Descargando los datos del idioma…", "Descarregant les dades de l'idioma…", "Downloading the language data…"),
    "ocr_reconociendo": ("Reconociendo página {pagina} de {total}…", "Reconeguent la pàgina {pagina} de {total}…", "Recognising page {pagina} of {total}…"),
    "ocr_pagina_lista": ("Página {pagina} de {total} lista", "Pàgina {pagina} de {total} llesta", "Page {pagina} of {total} done"),
    "ocr_sin_texto": (
        "No se ha reconocido ningún texto útil. Puede que la imagen esté borrosa, que el escaneo sea de muy baja calidad o que el idioma no sea el adecuado.",
        "No s'ha reconegut cap text útil. Pot ser que la imatge estigui borrosa, que l'escaneig sigui de molt baixa qualitat o que l'idioma no sigui l'adequat.",
        "No useful text was recognised. The image may be blurred, the scan may be very low quality, or the language may not be the right one."
    ),
    "ocr_error_pdf": ("No se ha podido preparar el PDF para reconocerlo. Vuelve a pulsar «Preparar análisis»; si persiste, prueba con otro navegador.", "No s'ha pogut preparar el PDF per reconèixer-lo. Torna a prèmer «Preparar anàlisi»; si persisteix, prova amb un altre navegador.", "The PDF could not be prepared for recognition. Press “Prepare analysis” again; if it persists, try another browser."),
    "ocr_alternativa_imagen": ("También puedes abrir el PDF en cualquier visor, exportar sus páginas como imágenes (PNG o JPG) y cargarlas aquí: el reconocimiento de imágenes funciona igual.", "També pots obrir el PDF en qualsevol visor, exportar-ne les pàgines com a imatges (PNG o JPG) i carregar-les aquí: el reconeixement d'imatges funciona igual.", "You can also open the PDF in any viewer, export its pages as images (PNG or JPG) and load them here: image recognition works the same way."),
    "ocr_error": ("El reconocimiento no ha podido completarse.", "El reconeixement no s'ha pogut completar.", "Recognition could not be completed."),
    "ocr_error_guardar": (
        "El texto se reconoció, pero no se pudo guardar en el documento. Vuelve a intentarlo.",
        "El text es va reconèixer, però no s'ha pogut guardar al document. Torna-ho a intentar.",
        "The text was recognised but could not be saved to the document. Please try again."
    ),
    "ocr_rechazado": (
        "De acuerdo: no se ha descargado ni ejecutado nada. Puedes seguir trabajando con documentos que tengan texto extraíble.",
        "D'acord: no s'ha descarregat ni executat res. Pots continuar treballant amb documentos que tinguin text extraïble.",
        "Understood: nothing was downloaded or run. You can keep working with documents that have extractable text."
    ),
    "ocr_listo": (
        "Reconocimiento terminado: {paginas} página(s), {palabras} palabras. Ya puedes corregir, traducir y analizar el documento.",
        "Reconeixement acabat: {paginas} pàgina/es), {palabras} paraules. Ja pots corregir, traduir i analitzar el document.",
        "Recognition finished: {paginas} page(s), {palabras} words. You can now correct, translate and analyse the document."
    ),
    "ocr_listo_contador": ("{nombre} · OCR: {palabras} palabras", "{nombre} · OCR: {palabras} paraules", "{nombre} · OCR: {palabras} words"),
    "paleta_pie": ("Esc para cerrar · Ctrl+K (o Cmd+K) desde cualquier pantalla", "Esc per tancar · Ctrl+K (o Cmd+K) des de qualsevol pantalla", "Esc to close · Ctrl+K (or Cmd+K) from any screen"),
    "ed_footer_nota": (
        "ⓘ Los indicadores se calculan sobre el manuscrito completo. Son orientativos y no sustituyen la revisión humana. La valoración global es la media de los ocho indicadores.",
        "ⓘ Els indicadors es calculen sobre el manuscrit complet. Són orientatius i no substitueixen la revisió humana. La valoració global és la mitjana dels vuit indicadors.",
        "ⓘ The indicators are computed over the whole manuscript. They are indicative and do not replace human review. The overall score is the average of the eight indicators."
    ),
    "ia_motor_local": ("Motor local LibraryDS", "Motor local LibraryDS", "Local LibraryDS engine"),
    "ia_groq_real": ("Groq (LLM real)", "Groq (LLM real)", "Groq (real LLM)"),
    "ia_traduccion": ("Traducción", "Traducció", "Translation"),
    "activo": ("activo", "actiu", "active"),
    "disponible": ("disponible", "disponible", "available"),
    "srv_no_config": ("no configurado en el servidor", "no configurat al servidor", "not configured on the server"),
    "admin_groq_nota2": (
        "Si no hay clave GROQ_API_KEY configurada, LibraryDS usa el motor estilométrico local, el asistente local y MyMemory (gratuito) para traducciones.",
        "Si no hi ha clau GROQ_API_KEY configurada, LibraryDS usa el motor estilomètric local, l'assistent local i MyMemory (gratuït) per a les traduccions.",
        "If no GROQ_API_KEY is configured, LibraryDS uses the local stylometric engine, the local assistant and MyMemory (free) for translations."
    ),
    "doc_panel_base": ("El panel Documento es la vista base y no puede desactivarse.", "El panell Document és la vista base i no es pot desactivar.", "The Document panel is the base view and cannot be disabled."),
    "srv_titulo": ("Servidor", "Servidor", "Server"),
    "srv_cargando": ("Cargando…", "Carregant…", "Loading…"),
    "srv_usuarios": ("Usuarios", "Usuaris", "Users"),
    "srv_ph_usuario": ("usuario", "usuari", "username"),
    "srv_ph_contrasena": ("contraseña (mín. 8)", "contrasenya (mín. 8)", "password (min. 8)"),
    "srv_ph_contrasena2": ("contraseña", "contrasenya", "password"),
    "srv_rol_nuevo": ("Rol del nuevo usuario", "Rol del nou usuari", "New user role"),
    "btn_crear": ("Crear", "Crear", "Create"),
    "srv_claves_pro": ("Claves Pro", "Claus Pro", "Pro keys"),
    "srv_generar_clave": ("Generar clave", "Generar clau", "Generate key"),
    "srv_sin_claves": ("Sin claves generadas.", "Sense claus generades.", "No keys generated."),
    "srv_ia_groq": ("IA (Groq)", "IA (Groq)", "AI (Groq)"),
    "srv_ph_groq": ("Clave de API de Groq", "Clau d'API de Groq", "Groq API key"),
    "btn_quitar": ("Quitar", "Treure", "Remove"),
    "srv_groq_nota": (
        "La clave se guarda solo en el servidor (0600) y nunca se muestra.",
        "La clau es guarda només al servidor (0600) i mai es mostra.",
        "The key is stored only on the server (0600) and is never shown."
    ),
    "srv_groq": ("Groq", "Groq", "Groq"),
    "srv_clave_admin": ("(clave del administrador)", "(clau de l'administrador)", "(administrator key)"),
    "srv_clave_entorno": ("(clave del entorno)", "(clau de l'entorn)", "(environment key)"),
    "srv_sin_clave_groq": (
        "sin clave — las funciones de IA de segunda opinión quedarán inactivas",
        "sense clau — les funcions d'IA de segona opinió quedaran inactives",
        "no key — second-opinion AI features stay idle"
    ),
    "srv_oauth_titulo": ("Acceso con Google/Apple", "Accés amb Google/Apple", "Google/Apple sign-in"),
    "srv_google": ("Google", "Google", "Google"),
    "srv_apple": ("Apple", "Apple", "Apple"),
    "srv_ph_client_id": ("Client ID (público)", "Client ID (públicic)", "Client ID (public)"),
    "srv_ph_secret": ("Client Secret (se guarda en el servidor)", "Client Secret (es guarda al servidor)", "Client Secret (stored on the server)"),
    "srv_guardar_google": ("Guardar Google", "Guardar Google", "Save Google"),
    "srv_google_guardadas": ("credenciales de Google guardadas en el servidor.", "credencials de Google guardades al servidor.", "Google credentials stored on the server."),
    "srv_apple_guardadas": ("Credenciales de Apple guardadas en el servidor.", "Credencials d'Apple guardades al servidor.", "Apple credentials stored on the server."),
    "srv_ph_services_id": ("Services ID (público)", "Services ID (públicic)", "Services ID (public)"),
    "srv_ph_team_id": ("Team ID", "Team ID", "Team ID"),
    "srv_ph_key_id": ("Key ID", "Key ID", "Key ID"),
    "srv_ph_p8": ("Contenido del fichero .p8 (AuthKey_XXXXXXXX.p8)", "Contingut del fitxer .p8 (AuthKey_XXXXXXXX.p8)", "Contents of the .p8 file (AuthKey_XXXXXXXX.p8)"),
    "srv_guardar_apple": ("Guardar Apple", "Guardar Apple", "Save Apple"),
    "srv_google_consola": (
        "Consola: console.cloud.google.com → Credenciales → ID de cliente OAuth 2.0 (aplicación web). URI de redirección:",
        "Consola: console.cloud.google.com → Credencials → ID de client OAuth 2.0 (aplicació web). URI de redirecció:",
        "Console: console.cloud.google.com → Credentials → OAuth 2.0 Client ID (web application). Redirect URI:"
    ),
    "srv_apple_portal": (
        "Portal de Apple: developer.apple.com → Identifiers → Services ID (con «Sign In with Apple») y clave .p8 (Sign in with Apple). URI de redirección y vuelta:",
        "Portal d'Apple: developer.apple.com → Identifiers → Services ID (amb «Sign In with Apple») i clau .p8 (Sign in with Apple). URI de redirecció i tornada:",
        "Apple portal: developer.apple.com → Identifiers → Services ID (with “Sign In with Apple”) and a .p8 key (Sign in with Apple). Redirect URI:"
    ),
    "srv_sin_credenciales": ("sin credenciales", "sense credencials", "no credentials"),
    "srv_sin_credenciales_nota": ("Sin credenciales, los botones de acceso aparecen desactivados.", "Sense credencials, els botons d'accés apareixen desactivats.", "Without credentials, the sign-in buttons appear disabled."),
    "srv_smtp_titulo": ("Correo (SMTP)", "Correu (SMTP)", "Email (SMTP)"),
    "srv_ph_smtp_host": ("servidor SMTP (p. ej. smtp.gmail.com)", "servidor SMTP (p. ex. smtp.gmail.com)", "SMTP server (e.g. smtp.gmail.com)"),
    "srv_ph_remitente": ("remitente (De:)", "remitent (De:)", "sender (From:)"),
    "srv_starttls": ("STARTTLS", "STARTTLS", "STARTTLS"),
    "srv_envio_activo": ("Envío activo", "Enviament actiu", "Sending enabled"),
    "srv_guardar_correo": ("Guardar correo", "Guardar correu", "Save email settings"),
    "srv_smtp_nota": (
        "Mientras el envío esté inactivo, los enlaces de recuperación se guardan en el buzón local del servidor: no se simula ningún correo enviado.",
        "Mentre l'enviament estigui inactiu, els enllaços de recuperació es guarden a la bústia local del servidor: no es simula cap correu enviat.",
        "While sending is disabled, recovery links are kept in the server's local mailbox: no sent email is simulated."
    ),
    "srv_correo_activo": ("Envío de correo: activo.", "Enviament de correu: actiu.", "Email sending: enabled."),
    "srv_correo_inactivo": (
        "Envío de correo: INACTIVO (los enlaces quedan en el buzón local).",
        "Enviament de correu: INACTIU (els enllaços queden a la bústia local).",
        "Email sending: DISABLED (links stay in the local mailbox)."
    ),
    "srv_sin_correos": ("Sin correos pendientes.", "Sense correus pendents.", "No pending emails."),
    "srv_enlaces_pendientes": ("Enlaces de recuperación pendientes de enviar:", "Enllaços de recuperació pendents d'enviar:", "Recovery links pending delivery:"),
    "srv_abrir_enlace": ("abrir enlace", "obrir enllaç", "open link"),
    "srv_registro_titulo": ("Registro de seguridad", "Registre de seguretat", "Security log"),
    "srv_registro_nota": (
        "Cambios de contraseña, recuperaciones, vínculos y cierres remotos de sesiones.",
        "Canvis de contrasenya, recuperacions, vincles i tancaments remots de sessions.",
        "Password changes, recoveries, links and remote session sign-outs."
    ),
    "srv_sin_eventos": ("Sin eventos registrados.", "Sense esdeveniments registrats.", "No events recorded."),
    "srv_estado": ("{usuarios} usuarios · {sesiones} sesiones activas", "{usuarios} usuaris · {sesiones} sessions actives", "{usuarios} users · {sesiones} active sessions"),
    "srv_col_usuario": ("Usuario", "Usuari", "User"),
    "srv_col_rol": ("Rol", "Rol", "Role"),
    "srv_col_creado": ("Creado", "Creat", "Created"),
    "srv_col_correo": ("Correo", "Correu", "Email"),
    "srv_col_acciones": ("Acciones", "Accions", "Actions"),
    "srv_ph_correo_recuperacion": ("correo (para recuperación)", "correu (per a la recuperació)", "email (for recovery)"),
    "srv_bloquear": ("Bloquear", "Bloquejar", "Block"),
    "srv_activar": ("Activar", "Activar", "Unblock"),
    "srv_tabla_nota": (
        "El correo se guarda al cambiar de casilla. Es imprescindible para poder recuperar la contraseña.",
        "El correu es guarda en canviar de casella. És imprescindible per poder recuperar la contrasenya.",
        "The email is saved when you leave the field. It is required to recover the password."
    ),
    "srv_no_guardo_correo": ("no se pudo guardar el correo", "no s'ha pogut guardar el correu", "the email could not be saved"),
    "no_se_pudo": ("No se pudo guardar", "No s'ha pogut guardar", "Could not save"),
    "admin_stirling_nota": (
        "Servicio autoalojado para fusión y OCR de PDF. Desactivado: mientras no se configure una URL, LibraryDS lee los PDF con su motor local (pypdf) y no se envía nada a ningún servicio. Al activarlo, el archivo de la operación que se pida viajará a la URL indicada.",
        "Servei autoallotjat per a fusió i OCR de PDF. Desactivat: mentre no es configuri una URL, LibraryDS llegeix els PDF amb el seu motor local (pypdf) i no s'envia res a cap servei. En activar-lo, el fitxer de l'operació que es demani viatjarà a la URL indicada.",
        "Self-hosted service for PDF merging and OCR. Disabled: until a URL is configured, LibraryDS reads PDFs with its local engine (pypdf) and nothing is sent to any service. When enabled, the file of the requested operation will travel to the given URL."
    ),
    "admin_stirling_vacio": ("vacío = sin Stirling", "buit = sense Stirling", "empty = no Stirling"),
}


def main():
    os.makedirs(RUTA, exist_ok=True)
    for codigo, indice in (("es", 1), ("ca", 2), ("en", 3)):
        datos = {clave: valor[indice - 1] for clave, valor in T.items()}
        ruta = os.path.join(RUTA, f"{codigo}.json")
        with open(ruta, "w", encoding="utf-8") as f:
            json.dump(datos, f, ensure_ascii=False, indent=2)
            f.write("\n")
        vacias = [k for k, v in datos.items() if not str(v).strip()]
        print(f"  {codigo}.json · {len(datos)} claves · vacías: {len(vacias)}")


if __name__ == "__main__":
    main()
