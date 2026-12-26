# -*- coding: utf-8 -*-
"""Envío de correos a los usuarios desde Administración (v3.20.9).

Nace del encargo del propietario (`CORREO-ADMIN-001`, texto íntegro en
`COLA-TRABAJO-ESPECIFICACIONES/correo-admin.md`): un botón en Administración
que abra un cuadro flotante para enviar correos a los usuarios con tres
plantillas (Novedades · Errores o caídas · Reinicios programados) y una cuarta
vía de asunto libre.

Decisiones que aquí se cumplen, todas del encargo o pedidas por el propietario:

  · **En CCO.** Cada mensaje se envía con el destinatario en `Bcc` y `To` en el
    propio remitente (patrón «destinatarios ocultos»): nadie ve quién más lo
    recibe. Se envía uno por usuario porque el enlace de baja es personal.
  · **El nombre del destinatario es FIJO**, sale de los datos de la cuenta
    (`usuario`): nunca es un campo editable. Si la cuenta no tiene nombre
    utilizable, se usa un saludo neutro («Hola,»): ningún hueco a la vista.
  · **Las horas del reinicio SÍ son editables** (`{hora_inicio}`, `{hora_fin}`,
    `{zona}`): son del aviso concreto, no del usuario.
  · **Logo por URL pública**, nunca en base64: `<img src="https://…/img/icono-192.png">`.
  · **Baja reversible**: enlace personal e intransferible por usuario; quien se
    da de baja queda excluido automáticamente de los envíos siguientes y puede
    reactivarse desde el propio correo o desde Administración.
  · **Nunca se inventa un envío.** Si SMTP falla o está desactivado, se devuelve
    el motivo y la cuenta real de enviados.

Coste 0: usa el SMTP que el propietario ya tiene configurado
(`detect.studio.pro@gmail.com`), sin servicios de pago.
"""

import hmac
import os
import re
import secrets
import smtplib
import ssl
import time
from email import policy as _policy_email
from email.message import EmailMessage

# ──────────────────────────────────────────────────────────────────────────────
#  Plantillas
#
#  Texto del propietario, con dos Normalizaciones MÍNIMAS y declaradas:
#    · «afectan a el funcionamiento» → «afectan al funcionamiento» (el resto,
#      palabra por palabra como lo dictó);
#    · `[Nombre de la App]` → LibraryDS (era una variable de la plantilla).
#  Las horas y el nombre de usuario quedan como variables; el nombre NUNCA se
#  puede editar a mano (lo resuelve el servidor con los datos de la cuenta).
# ──────────────────────────────────────────────────────────────────────────────
IDIOMAS = ("es", "ca", "en")

CATEGORIAS = ("novedades", "fallo", "reinicio")

ASUNTOS = {
    "es": {"novedades": "📖 LibraryDS se actualiza: novedades para vuestro taller de escritura",
           "fallo": "⚠️ Aviso importante: estamos trabajando en un problema en LibraryDS",
           "reinicio": "⏰ Aviso: pequeño mantenimiento programado hoy (10-15 min)"},
    "ca": {"novedades": "📖 LibraryDS s'actualitza: novetats per al vostre taller d'escriptura",
           "fallo": "⚠️ Avís important: estem treballant en un problema de LibraryDS",
           "reinicio": "⏰ Avís: petit manteniment programat avui (10-15 min)"},
    "en": {"novedades": "📖 LibraryDS is updated: what's new for your writing workshop",
           "fallo": "⚠️ Important notice: we are working on a LibraryDS problem",
           "reinicio": "⏰ Notice: short scheduled maintenance today (10-15 min)"},
}

# Los asuntos del desplegable libre los escribe quien redacta.

PLANTILLAS = {
    # v3.20.14 · El tono que pidió el propietario: biblioteca universitaria
    # (Oxford) con un punto fresco y cercano (Howards). Tratamiento «vosotros»
    # en español, su equivalente natural en catalán y «you» en inglés. El lema
    # de la firma es el de ESLOGAN.md. Las horas del reinicio siguen siendo
    # editables y el nombre del destinatario lo pone el servidor.
    "es": {
        "novedades": (
            "Hola {usuario}:\n\n"
            "Nos complace anunciar el lanzamiento de una nueva actualización de "
            "LibraryDS, concebida para enriquecer vuestra experiencia en el "
            "taller de escritura y la gestión literaria.\n\n"
            "¿Qué hay de nuevo?\n"
            "Hemos trabajado con esmero en las siguientes mejoras:\n"
            "• [Nombre de la función]: [explicación breve en una línea de qué "
            "hace y cómo ayuda].\n"
            "• [Mejora adicional]: [detalle corto, por ejemplo: hemos "
            "rediseñado la pantalla de inicio para que sea más rápida].\n\n"
            "¿Cómo probarlo?\n"
            "Solo tenéis que entrar aquí: https://libraryds.duckdns.org\n"
            "Si aún no veis la actualización, os rogamos esperar unos minutos y "
            "volver a intentarlo: se aplica sola.\n\n"
            "Vuestra opinión nos importa\n"
            "Probadlo y compartid vuestra impresión respondiendo a este correo. "
            "Leemos todas vuestras sugerencias con atención.\n\n"
            "Gracias por formar parte de LibraryDS.\n\n"
            "Un cordial saludo,\nEl equipo de LibraryDS\n"
            "Tu taller de escritura. Tu servidor. Tus reglas."),
        "fallo": (
            "Hola {usuario}:\n\n"
            "Os escribimos para informaros de que, en estos momentos, LibraryDS "
            "está experimentando problemas técnicos que afectan al funcionamiento "
            "de la aplicación.\n\n"
            "Sabemos que esto puede afectar a vuestro trabajo literario y "
            "académico, así que os lo contamos con claridad.\n\n"
            "¿Qué estamos haciendo?\n"
            "Nuestro equipo técnico ya ha identificado el origen del fallo y "
            "trabaja con máxima prioridad para restablecer el servicio cuanto "
            "antes.\n"
            "• Estado actual: en proceso de reparación. (Queda menos.)\n"
            "• Vuestros datos: vuestra cuenta y toda vuestra información "
            "—manuscritos, correcciones, materiales de taller— están "
            "completamente a salvo. Podéis estar tranquilos.\n\n"
            "¿Y ahora qué?\n"
            "No es necesario que hagáis nada. Os volveremos a escribir en cuanto "
            "todo vuelva a funcionar con normalidad.\n\n"
            "Lamentamos las molestias y os agradecemos la paciencia.\n\n"
            "Gracias por confiar en LibraryDS,\nEl equipo técnico de LibraryDS\n"
            "Tu taller de escritura. Tu servidor. Tus reglas."),
        "reinicio": (
            "Hola {usuario}:\n\n"
            "Os informamos de que hoy realizaremos un reinicio rutinario en "
            "nuestros servidores para aplicar mejoras de rendimiento y estabilidad "
            "en LibraryDS.\n\n"
            "Para que podáis organizaros con tiempo, aquí tenéis los detalles:\n\n"
            "¿Cómo os afectará?\n"
            "• Horario previsto: hoy, de {hora_inicio} a {hora_fin} ({zona}).\n"
            "• Duración estimada: unos 10-15 minutos (el tiempo justo para una "
            "lectura breve o un café).\n"
            "• Impacto: es posible que notéis una breve desconexión o que la "
            "aplicación tarde unos segundos más en cargar durante ese intervalo.\n\n"
            "Un consejo rápido\n"
            "Si estáis trabajando en algo importante (manuscritos, correcciones, "
            "materiales de taller…), guardad cualquier cambio unos minutos antes "
            "de la hora indicada. Pasado ese tiempo, todo volverá a funcionar con "
            "normalidad de forma automática.\n\n"
            "Gracias por vuestra comprensión,\nEl equipo técnico de LibraryDS\n"
            "Tu taller de escritura. Tu servidor. Tus reglas."),
    },
    "ca": {
        "novedades": (
            "Hola {usuario}:\n\n"
            "Ens complau anunciar el llançament d'una nova actualització de "
            "LibraryDS, pensada per enriquir la vostra experiència al taller "
            "d'escriptura i la gestió literària.\n\n"
            "Què hi ha de nou?\n"
            "Hem treballat amb cura en les millores següents:\n"
            "• [Nom de la funció]: [explicació breu en una línia de què fa i "
            "com ajuda].\n"
            "• [Millora addicional]: [detall curt, per exemple: hem redissenyat "
            "la pantalla d'inici perquè sigui més ràpida].\n\n"
            "Com provar-ho?\n"
            "Només heu d'entrar aquí: https://libraryds.duckdns.org\n"
            "Si encara no veieu l'actualització, us preguem esperar uns minuts i "
            "tornar-ho a provar: s'aplica sola.\n\n"
            "La vostra opinió ens importa\n"
            "Proveu-ho i compartiu la vostra impressió responent a aquest correu. "
            "Llegim tots els vostres suggeriments amb atenció.\n\n"
            "Gràcies per formar part de LibraryDS.\n\n"
            "Una salutació cordial,\nL'equip de LibraryDS\n"
            "El teu taller d'escriptura. El teu servidor. Les teves regles."),
        "fallo": (
            "Hola {usuario}:\n\n"
            "Us escrivim per informar-vos que, en aquests moments, LibraryDS està "
            "experimentant problemes tècnics que afecten el funcionament de "
            "l'aplicació.\n\n"
            "Sabem que això pot afectar el vostre treball literari i acadèmic, així "
            "que us ho expliquem amb claredat.\n\n"
            "Què estem fent?\n"
            "El nostre equip tècnic ja ha identificat l'origen de la fallada i "
            "treballa amb màxima prioritat per restablir el servei com més aviat "
            "millor.\n"
            "• Estat actual: en procés de reparació. (Queda menys.)\n"
            "• Les vostres dades: el vostre compte i tota la vostra informació "
            "—manuscrits, correccions, materials de taller— estan completament "
            "fora de perill. Podeu estar tranquils.\n\n"
            "I ara què?\n"
            "No cal que feu res. Tornarem a escriure-us quan tot torni a funcionar "
            "amb normalitat.\n\n"
            "Lamentem les molèsties i us agraïm la paciència.\n\n"
            "Gràcies per confiar en LibraryDS,\nL'equip tècnic de LibraryDS\n"
            "El teu taller d'escriptura. El teu servidor. Les teves regles."),
        "reinicio": (
            "Hola {usuario}:\n\n"
            "Us informem que avui farem un reinici rutinari dels nostres servidors "
            "per aplicar millores de rendiment i estabilitat a LibraryDS.\n\n"
            "Perquè pugueu organitzar-vos amb temps, aquí teniu els detalls:\n\n"
            "Com us afectarà?\n"
            "• Horari previst: avui, de {hora_inicio} a {hora_fin} ({zona}).\n"
            "• Durada estimada: uns 10-15 minuts (el temps just per a una lectura "
            "breu o un cafè).\n"
            "• Impacte: és possible que noteu una breu desconnexió o que "
            "l'aplicació trigui uns segons més a carregar durant aquest interval.\n\n"
            "Un consell ràpid\n"
            "Si esteu treballant en una cosa important (manuscrits, correccions, "
            "materials de taller…), deseu qualsevol canvi uns minuts abans de "
            "l'hora indicada. Passat aquest temps, tot tornarà a funcionar amb "
            "normalitat de forma automàtica.\n\n"
            "Gràcies per la vostra comprensió,\nL'equip tècnic de LibraryDS\n"
            "El teu taller d'escriptura. El teu servidor. Les teves regles."),
    },
    "en": {
        "novedades": (
            "Hi {usuario}:\n\n"
            "We are pleased to announce the release of a new LibraryDS update, "
            "designed to enrich your experience in the writing workshop and your "
            "literary work.\n\n"
            "What's new?\n"
            "We have put careful work into the following improvements:\n"
            "• [Feature name]: [one-line explanation of what it does and how it "
            "helps you].\n"
            "• [Additional improvement]: [short detail, for example: we have "
            "redesigned the home screen to make it faster].\n\n"
            "How to try it?\n"
            "Just head here: https://libraryds.duckdns.org\n"
            "If you don't see the update yet, please wait a few minutes and try "
            "again: it rolls out on its own.\n\n"
            "Your opinion matters to us\n"
            "Give it a try and share what you think by replying to this email. We "
            "read every suggestion with care.\n\n"
            "Thank you for being part of LibraryDS.\n\n"
            "Warm regards,\nThe LibraryDS team\n"
            "Your writing workshop. Your server. Your rules."),
        "fallo": (
            "Hi {usuario}:\n\n"
            "We are writing to let you know that LibraryDS is currently "
            "experiencing technical problems that affect how the app works.\n\n"
            "We know this can affect your literary and academic work, so we are "
            "telling you everything clearly.\n\n"
            "What are we doing?\n"
            "Our technical team has already identified the cause and is working "
            "with the highest priority to restore the service as soon as possible.\n"
            "• Current status: under repair. (Not long now.)\n"
            "• Your data: your account and all your information —manuscripts, "
            "corrections, workshop materials— are completely safe. You can rest "
            "easy.\n\n"
            "And now what?\n"
            "You don't need to do anything. We will write to you again as soon as "
            "everything is back to normal.\n\n"
            "We are sorry for the inconvenience and thank you for your patience.\n\n"
            "Thank you for trusting LibraryDS,\nThe LibraryDS technical team\n"
            "Your writing workshop. Your server. Your rules."),
        "reinicio": (
            "Hi {usuario}:\n\n"
            "We are letting you know that today we will carry out a routine "
            "restart of our servers to apply performance and stability improvements "
            "to LibraryDS.\n\n"
            "So that you can plan ahead, here are the details:\n\n"
            "How will it affect you?\n"
            "• Scheduled time: today, from {hora_inicio} to {hora_fin} ({zona}).\n"
            "• Estimated duration: about 10-15 minutes (just enough time for a "
            "short read or a coffee).\n"
            "• Impact: you may notice a brief disconnection or the app may take a "
            "few seconds longer to load during that interval.\n\n"
            "A quick tip\n"
            "If you are working on something important (manuscripts, corrections, "
            "workshop materials…), save any changes a few minutes before the time "
            "above. After that, everything will be back to normal automatically.\n\n"
            "Thank you for your understanding,\nThe LibraryDS technical team\n"
            "Your writing workshop. Your server. Your rules."),
    },
}

PIE = {
    "es": ("Has recibido este correo porque tienes una cuenta en LibraryDS "
           "(https://libraryds.duckdns.org).\nSi no quieres recibir más estos "
           "avisos, puedes darte de baja aquí: {enlace}"),
    "ca": ("Has rebut aquest correu perquè tens un compte a LibraryDS "
           "(https://libraryds.duckdns.org).\nSi no vols rebre més aquests "
           "avisos, pots donar-te de baixa aquí: {enlace}"),
    "en": ("You have received this email because you have a LibraryDS account "
           "(https://libraryds.duckdns.org).\nIf you do not want to receive "
           "these notices any more, you can unsubscribe here: {enlace}"),
}

PAGINAS = {
    "es": {"baja": "Te has dado de baja de los avisos de LibraryDS. "
                   "No volverás a recibirlos. Si cambias de opinión, puedes "
                   "volver a activarlos ahora mismo con el enlace de abajo, o "
                   "pidiéndoselo al administrador.",
           "reactivar": "Volver a activar los avisos",
           "alta": "Has vuelto a activar los avisos de LibraryDS. "
                   "Seguirás recibiéndolos.",
           "invalido": "Este enlace no es válido o ya ha sido utilizado. "
                       "Si quieres dejar de recibir estos avisos, escríbenos "
                       "respondiendo a uno de nuestros correos."},
    "ca": {"baja": "T'has donat de baixa dels avisos de LibraryDS. No els "
                   "tornaràs a rebre. Si canviaves d'opinió, els pots tornar "
                   "a activar ara mateix amb l'enllaç de sota, o demanant-ho "
                   "a l'administrador.",
           "reactivar": "Tornar a activar els avisos",
           "alta": "Has tornat a activar els avisos de LibraryDS. "
                   "Seguiràs rebent-los.",
           "invalido": "Aquest enllaç no és vàlid o ja s'ha utilitzat. Si "
                       "vols deixar de rebre aquests avisos, escriu-nos "
                       "respont a un dels nostres correus."},
    "en": {"baja": "You have been unsubscribed from LibraryDS notices. "
                   "You will not receive them again. If you change your mind, "
                   "you can switch them back on right now with the link "
                   "below, or by asking the administrator.",
           "reactivar": "Switch notices back on",
           "alta": "You have switched LibraryDS notices back on. "
                   "You will keep receiving them.",
           "invalido": "This link is not valid or has already been used. If "
                       "you want to stop receiving these notices, write to us "
                       "by replying to one of our emails."},
}

NOMBRE_REMITENTE = "LibraryDS"
LOGO_RUTA = "/img/icono-192.png"          # 54 KB, público, sin base64

_SSL_CTX = None

# Los enlaces (sobre todo el de baja, que lleva el token) NO deben partirse con
# el envoltorio de 76 caracteres del quoted-printable: algún cliente los
# muestra rottos. Sin envoltorio, la línea llega entera (medido).
_POLITICA_SIN_ENVOLTORIO = _policy_email.SMTP.clone(max_line_length=999999)

# Huecos que NUNCA deben llegar al correo (el nombre lo pone el servidor).
_HUECOS = re.compile(r"\[[^\]]{0,40}\]")


# ──────────────────────────────────────────────────────────────────────────────
#  Bajas (unsubscribe) — token personal y reversible
# ──────────────────────────────────────────────────────────────────────────────
def _leer_bajas():
    import auth as lds_auth
    return lds_auth._leer_json("correo_bajas.json", {}) or {}


def _guardar_bajas(datos):
    import auth as lds_auth
    lds_auth._guardar_json("correo_bajas.json", datos)


def token_de(usuario):
    """Token de baja de este usuario (se crea la primera vez, no cambia."""
    usuario = str(usuario or "")
    if not usuario:
        return ""
    import auth as lds_auth
    with lds_auth._lock:
        datos = _leer_bajas()
        entrada = datos.get(usuario) or {}
        if not entrada.get("token"):
            entrada["token"] = secrets.token_urlsafe(24)
            entrada["baja"] = bool(entrada.get("baja"))
            datos[usuario] = entrada
            _guardar_bajas(datos)
        return entrada["token"]


def esta_en_baja(usuario):
    return bool((_leer_bajas().get(str(usuario or "")) or {}).get("baja"))


def enlaces_baja(base, usuario, idioma="es"):
    """(enlace de baja, enlace de alta) de este usuario."""
    tok = token_de(usuario)
    if not tok or not base:
        return "", ""
    return ("%s/api/correo/baja/%s?i=%s" % (base.rstrip("/"), tok, idioma),
            "%s/api/correo/alta/%s?i=%s" % (base.rstrip("/"), tok, idioma))


def baja_por_token(token, idioma_pagina="es"):
    """Marca la baja. Devuelve (ok, idioma_a_mostrar)."""
    token = str(token or "")
    if not token:
        return False, idioma_pagina
    import auth as lds_auth
    marcado = None
    with lds_auth._lock:
        datos = _leer_bajas()
        for usuario, entrada in datos.items():
            if entrada.get("token") and hmac.compare_digest(str(entrada["token"]), str(token)):
                entrada["baja"] = True
                _guardar_bajas(datos)
                marcado = usuario
                break
    if marcado:
        lds_auth._evento("correo_baja", marcado)      # fuera del candado
        return True, "es"
    return False, idioma_pagina


def alta_por_token(token, idioma_pagina="es"):
    """Reactivación desde el propio correo (reversible)."""
    token = str(token or "")
    if not token:
        return False, idioma_pagina
    import auth as lds_auth
    marcado = None
    with lds_auth._lock:
        datos = _leer_bajas()
        for usuario, entrada in datos.items():
            if entrada.get("token") and hmac.compare_digest(str(entrada["token"]), str(token)):
                entrada["baja"] = False
                _guardar_bajas(datos)
                marcado = usuario
                break
    if marcado:
        lds_auth._evento("correo_alta", marcado)      # fuera del candado
        return True, "es"
    return False, idioma_pagina


def reactivar(usuario):
    """El administrador vuelve a activar los avisos de una cuenta."""
    import auth as lds_auth
    hecho = False
    with lds_auth._lock:
        datos = _leer_bajas()
        if usuario in datos and datos[usuario].get("baja"):
            datos[usuario]["baja"] = False
            _guardar_bajas(datos)
            hecho = True
    if hecho:
        lds_auth._evento("correo_alta_admin", usuario)   # fuera del candado
        return True
    return False


def quitar_usuario(usuario):
    """Borra la entrada de baja (cuenta eliminada: el nombre recreado no
    debe heredar ni la baja ni el token del anterior)."""
    import auth as lds_auth
    with lds_auth._lock:
        datos = _leer_bajas()
        if datos.pop(str(usuario or ""), None) is not None:
            _guardar_bajas(datos)


def migrar_usuario(viejo, nuevo):
    """La baja y su token siguen a la cuenta renombrada."""
    import auth as lds_auth
    with lds_auth._lock:
        datos = _leer_bajas()
        if viejo in datos and nuevo not in datos:
            datos[nuevo] = datos.pop(viejo)
            _guardar_bajas(datos)


def listar_bajas():
    """Usuarios que han pedido no recibir avisos."""
    return sorted(u for u, e in _leer_bajas().items() if e.get("baja"))


def usuario_por_token(token):
    for usuario, entrada in _leer_bajas().items():
        if entrada.get("token") and hmac.compare_digest(str(entrada["token"]), str(token or "")):
            return usuario
    return None


# ──────────────────────────────────────────────────────────────────────────────
#  Cuerpo: variables y HTML
# ──────────────────────────────────────────────────────────────────────────────
def nombre_amable(usuario):
    """El nombre es FIJO y sale de los datos de la cuenta (nunca editable)."""
    u = str(usuario or "").strip()
    return u or ""


def construir_texto(plantilla, usuario, hora_inicio="", hora_fin="", zona=""):
    """Rellena la plantilla. Lo que quede sin rellenar SE VE como hueco a
    propósito: el administrador debe terminarlo antes de enviar (mejor un
    correo honestamente incompleto que un envío con dato inventado)."""
    valores = {
        "usuario": nombre_amable(usuario),
        "hora_inicio": (hora_inicio or "").strip(),
        "hora_fin": (hora_fin or "").strip(),
        "zona": (zona or "").strip(),
    }
    texto = plantilla
    for clave, valor in valores.items():
        texto = texto.replace("{" + clave + "}", valor)
    return texto


def huecos_pendientes(texto):
    """Variables `{…}` escritas a mano en el cuerpo y sin resolver."""
    return sorted(set(_HUECOS.findall(texto or "")))


def pendientes(plantilla, usuario="", hora_inicio="", hora_fin="", zona=""):
    """Variables de la plantilla que quedarían VACÍAS con estos datos.

    El nombre del usuario nunca aparece aquí: lo resuelve el servidor con los
    datos de la cuenta. Las horas sí: quien redacta debe terminarlas.
    """
    valores = {"usuario": nombre_amable(usuario),
               "hora_inicio": (hora_inicio or "").strip(),
               "hora_fin": (hora_fin or "").strip(),
               "zona": (zona or "").strip()}
    return [k for k, v in valores.items()
            if not v and ("{" + k + "}") in (plantilla or "")]


def _escapar(t):
    """HTML escapado: el cuerpo lo escribe el administrador, pero un correo
    con una etiqueta colada no debe ejecutarse en el cliente de nadie."""
    # Cometes incloses: el text va també dins d'atributs href/src
    # (auditoria 2026-12-23: sense escapar-les, un enllaç amb cometes
    # injectava onclick/onerror a la prèvia de l'admin).
    return (str(t or "").replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;")
            .replace("'", "&#39;"))
def html_correo(cuerpo, idioma="es", enlace_baja="", logo_url="", asunto=""):
    """HTML del correo: formato profesional con los colores de la app.

    v3.20.15 · encargo del propietario: «colores de la app (papel envejecido)
    con tipografía serif para los títulos y sans-serif para el cuerpo».

    · Superficie crema (papel envejecido), no blanco puro.
    · Títulos (nombre y asunto) en serif: Georgia, que está en todos los
      clientes de correo (las webfonts no se cargan de forma fiable).
    · Cuerpo en sans-serif, a 15 px y 1,6 de interlineado.
    · Una franja superior con el color de la marca y el logo, que es por URL
      pública (nunca base64).
    """
    idioma = idioma if idioma in IDIOMAS else "es"
    pie = PIE.get(idioma, PIE["es"]).format(enlace=enlace_baja or "")
    cuerpo_html = _escapar(cuerpo).replace("\n", "<br>")
    bloque_logo = (
        '<div style="text-align:center;margin:0 0 20px">'
        '<img src="%s" width="76" height="76" alt="LibraryDS" '
        'style="display:block;margin:0 auto;border-radius:16px">'
        '<div style="font-family:Georgia,\'Times New Roman\',serif;'
        'font-size:24px;color:#2c1810;font-weight:700;letter-spacing:.02em;'
        'margin-top:10px">LibraryDS</div>'
        '<div style="font-size:11px;color:#8a7a68;letter-spacing:.14em;'
        'margin-top:4px">TALLER DE ESCRITURA</div></div>' % _escapar(logo_url)
        if logo_url else
        '<div style="text-align:center;font-family:Georgia,serif;'
        'font-size:24px;color:#2c1810;font-weight:700;margin-bottom:20px">'
        'LibraryDS</div>')
    etiqueta_asunto = {"es": "ASUNTO", "ca": "ASSUMPTE", "en": "SUBJECT"}
    pie_html = _escapar(pie).replace("\n", "<br>")
    enlace_html = ""
    if enlace_baja:
        enlace_html = ('<a href="%s" style="color:#a04000;font-weight:600">%s</a>'
                       % (_escapar(enlace_baja), _escapar(enlace_baja)))
        pie_html = pie_html.replace(_escapar(enlace_baja), enlace_html)
    return (
        '<!DOCTYPE html><html lang="' + _escapar(idioma)
        + '"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        '<title>LibraryDS</title></head>'
        '<body style="margin:0;padding:24px 16px;background:#f0e7da;'
        'font-family:-apple-system,BlinkMacSystemFont,\'Segoe UI\',Roboto,'
        'Helvetica,Arial,sans-serif">'
        '<div style="max-width:560px;margin:0 auto;background:#faf6e9;'
        'border-radius:14px;border:1px solid #e0d5c5;overflow:hidden;'
        'box-shadow:0 6px 24px rgba(44,24,16,.08)">'
        # franja superior con el color de la marca
        + '<div style="height:6px;background:#a04000"></div>'
        + '<div style="padding:28px 26px 24px">'
        + bloque_logo
        + (('<div style="font-family:Georgia,serif;font-size:13px;'
            'color:#5d4037;letter-spacing:.1em;margin:0 0 6px">%s</div>'
            '<div style="font-size:16.5px;color:#2c1810;font-weight:600;'
            'line-height:1.4;margin:0 0 20px">%s</div>')
           % (etiqueta_asunto[idioma], _escapar(asunto)) if asunto else "")
        + '<div style="border-top:1px solid #e0d5c5;padding-top:18px;'
          'font-size:15px;line-height:1.62;color:#3e2723">'
        + cuerpo_html
        + '</div>'
        + '<div style="margin-top:24px;border-top:1px solid #e0d5c5;'
          'padding-top:14px;font-size:12px;line-height:1.6;color:#8a7a68">'
        + pie_html + '</div>'
        + '</div></div></body></html>')


# ──────────────────────────────────────────────────────────────────────────────
#  Envío (SMTP del propietario; nunca se inventa un envío)
# ──────────────────────────────────────────────────────────────────────────────
def _puerto_seguro(valor):
    """Puerto SMTP o 587: un valor corrupto en disco no debe tumbar con
    500 todas las rutas que leen la config (auditoria 2026-12-23)."""
    try:
        p = int(valor)
    except (TypeError, ValueError):
        return 587
    return p if 1 <= p <= 65535 else 587


def _smtp_config():
    import auth as lds_auth
    c = lds_auth._leer_json("config_ia.json", {})
    return {
        "activo": bool(c.get("smtp_activo")),
        "host": str(c.get("smtp_host") or ""),
        "puerto": _puerto_seguro(c.get("smtp_puerto")),
        "usuario": str(c.get("smtp_usuario") or ""),
        "contrasena": str(c.get("smtp_contrasena") or ""),
        "desde": str(c.get("smtp_desde") or ""),
        "starttls": bool(c.get("smtp_starttls", True)),
    }


def _contexto_ssl():
    global _SSL_CTX
    if _SSL_CTX is None:
        _SSL_CTX = ssl.create_default_context()
    return _SSL_CTX


def _correo_remitente(cfg):
    """Dirección real del remitente (para Reply-To y el mailto de baja)."""
    return (str(cfg.get("usuario") or "").strip()
            or str(cfg.get("desde") or "").strip())


def _destinatario_visible(cfg, msg):
    """Reply-To visible: las respuestas llegan a una persona, no al vacío."""
    reply = _correo_remitente(cfg)
    if reply:
        msg["Reply-To"] = reply


def _remitente_visible(cfg):
    """«LibraryDS <correo>»: nombre de marca y correo configurado."""
    correo = cfg["desde"] or cfg["usuario"]
    return "%s <%s>" % (NOMBRE_REMITENTE, correo) if correo else NOMBRE_REMITENTE


def _conectar(cfg):
    import smtplib
    s = smtplib.SMTP(cfg["host"], cfg["puerto"], timeout=20)
    if cfg["starttls"]:
        s.starttls(context=_contexto_ssl())
    if cfg["usuario"] and cfg["contrasena"]:
        try:
            s.login(cfg["usuario"], cfg["contrasena"])
        except smtplib.SMTPNotSupportedError:
            pass                      # servidor sin AUTH: se envía sin login
    return s


def enviar_a(destinatarios, asunto, cuerpo, idioma="es", base="",
             logo_url="", hora_inicio="", hora_fin="", zona=""):
    """Envía un correo por destinatario, siempre con su dirección en CCO.

    `destinatarios`: [{usuario, email}] con los datos de la cuenta.
    Devuelve un resumen honesto: {enviados, fallidos:[{usuario, motivo}],
    omitidos:[usuario]}.
    """
    idioma = idioma if idioma in IDIOMAS else "es"
    resumen = {"enviados": 0, "fallidos": [], "omitidos": []}
    cfg = _smtp_config()
    if not (cfg["activo"] and cfg["host"] and cfg["contrasena"]):
        resumen["motivo"] = "SMTP no configurado"
        return resumen
    if not (asunto or "").strip() or not (cuerpo or "").strip():
        resumen["motivo"] = "asunto o cuerpo vacíos"
        return resumen
    if not logo_url:
        logo_url = (base or "").rstrip("/") + LOGO_RUTA
    conex = None
    try:
        conex = _conectar(cfg)
        for d in destinatarios:
            usuario = str(d.get("usuario") or "")
            correo = str(d.get("email") or "").strip()
            if not correo:
                continue                       # sin correo no hay a quién
            if esta_en_baja(usuario):
                resumen["omitidos"].append(usuario)
                continue
            enlace, _alta = enlaces_baja(base, usuario, idioma)
            texto = construir_texto(cuerpo, usuario, hora_inicio, hora_fin,
                                    zona)
            html = html_correo(texto, idioma, enlace, logo_url, asunto)
            msg = EmailMessage(policy=_POLITICA_SIN_ENVOLTORIO)
            msg["From"] = _remitente_visible(cfg)
            # v3.20.20 · el remitente NO debe recibir copia (medido: el RCPT TO
            # entregaba también a detect.studio.pro@gmail.com, así que con 100
            # usuarios esa cuenta recibía 100 correos). Se manda SOLO al
            # destinatario, en CCO; el «Para» que ve el lector es su propia
            # dirección, no la de nadie más.
            msg["To"] = correo
            msg["Bcc"] = correo                     # CCO, por si el cliente lo muestra
            msg["Subject"] = asunto
            # v3.23.0 · entregabilidad: las cabeceras que usan Gmail, Yahoo y
            # Outlook para NO clasificar un aviso periódico como spam. Sin
            # List-Unsubscribe muchos filtros ven «correo promocional sin
            # forma de darse de baja» y lo mandan a spam aunque el contenido
            # sea limpio.
            _destinatario_visible(cfg, msg)
            msg["Auto-Submitted"] = "auto-generated"      # RFC 3834: es automático
            if enlace:
                # Las dos formas: el enlace directo (un clic, con POST) y el
                # correo al remitente, para quien no pueda abrir el enlace.
                msg["List-Unsubscribe"] = "<%s>, <%s>" % (
                    enlace,
                    "mailto:%s?subject=%s" % (
                        _correo_remitente(cfg),
                        "unsubscribe (%s)" % usuario))
                if enlace.startswith("https://"):
                    # Un clic: Gmail/Yahoo exigen que la URL acepte POST.
                    msg["List-Unsubscribe-Post"] = "List-Unsubscribe=One-Click"
            msg.set_content(texto)
            msg.add_alternative(html, subtype="html")
            try:
                # to_addrs explícito: To+Bcc a la misma dirección generaba
                # dos RCPT TO (entrega duplicada según servidor).
                conex.send_message(msg, to_addrs=[correo])
                resumen["enviados"] += 1
                import auth as lds_auth
                lds_auth._evento("correo_admin_enviado", usuario)
            except Exception as e:                  # noqa: BLE001
                resumen["fallidos"].append({"usuario": usuario,
                                            "motivo": str(e)})
    except Exception as e:                          # noqa: BLE001
        resumen["motivo"] = "no se pudo enviar (%s)" % e
    finally:
        if conex:
            try:
                conex.quit()
            except Exception:                       # noqa: BLE001
                pass
    return resumen

# ──────────────────────────────────────────────────────────────────────────────
#  Envío en texto plano (recuperación de contraseña y avisos de cuenta)
#
#  Trasladado tal cual desde `app.py` (mismo comportamiento, mismas
#  devoluciones) para que TODO el correo de LibraryDS viva en este módulo.
# ──────────────────────────────────────────────────────────────────────────────
def _enviar_correo(para, asunto, cuerpo, enlace_baja="", html=None):
    """Envía el correo o lo deja en el buzón local (SMTP sin configurar).

    Devuelve (enviado, motivo). Nunca inventa un envío que no ha ocurrido.

    v3.23.1 · mismas cabeceras de entregabilidad que `enviar_a`: nombre de
    remitente visible, `Reply-To`, `Auto-Submitted` y, si se pasa el enlace,
    `List-Unsubscribe`. El buzón local guarda también el enlace de baja.
    """
    cfg = _smtp_config()
    if not (cfg["activo"] and cfg["host"] and cfg["contrasena"]):
        # Sin SMTP: el mensaje queda custodiado localmente para el admin.
        try:
            import auth as lds_auth
            pend = lds_auth._leer_json("correos_pendientes.json", [])
            pend.append({"ts": time.strftime("%Y-%m-%d %H:%M:%S"),
                         "para": para, "asunto": asunto, "cuerpo": cuerpo,
                         "baja": enlace_baja, "enviado": False})
            lds_auth._guardar_json("correos_pendientes.json", pend[-50:])
        except Exception:
            pass
        return False, "SMTP no configurado"
    try:
        import smtplib
        from email.message import EmailMessage
        msg = EmailMessage(policy=_POLITICA_SIN_ENVOLTORIO)
        msg["From"] = _remitente_visible(cfg)
        msg["To"] = para
        msg["Subject"] = asunto
        # Entregabilidad (v3.23.0/3.23.1): igual que el envío múltiple.
        _destinatario_visible(cfg, msg)
        msg["Auto-Submitted"] = "auto-generated"      # RFC 3834
        if enlace_baja:
            msg["List-Unsubscribe"] = "<%s>, <%s>" % (
                enlace_baja,
                "mailto:%s?subject=%s" % (
                    _correo_remitente(cfg),
                    "unsubscribe (%s)" % para))
            if enlace_baja.startswith("https://"):
                msg["List-Unsubscribe-Post"] = "List-Unsubscribe=One-Click"
        msg.set_content(cuerpo)
        if html:
            msg.add_alternative(html, subtype="html")
        with smtplib.SMTP(cfg["host"], cfg["puerto"], timeout=20) as s:
            if cfg["starttls"]:
                s.starttls(context=_contexto_ssl())
            if cfg["usuario"] and cfg["contrasena"]:
                try:
                    s.login(cfg["usuario"], cfg["contrasena"])
                except smtplib.SMTPNotSupportedError:
                    # Servidor sin AUTH (relés locales, algunos MTA): se envía
                    # sin autenticar. Si las credenciales son incorrectas el
                    # error es otro (SMTPAuthenticationError) y SÍ se propaga:
                    # nunca se da por enviado un correo que no ha salido.
                    pass
            s.send_message(msg)
        import auth as lds_auth
        lds_auth._evento("correo_enviado", para)
        return True, None
    except Exception as e:
        return False, "no se pudo enviar (%s)" % e
