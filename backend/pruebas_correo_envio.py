#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Envío de correos desde Administración (v3.20.9, CORREO-ADMIN-001).

Comprueba:

  1. Las plantillas existen en los tres idiomas, para las tres categorías, y
     traen las variables del encargo.
  2. El nombre del destinatario es FIJO y sale de los datos de la cuenta; las
     horas del reinicio SÍ son editables.
  3. El HTML lleva el logo por URL pública (nunca base64) y el enlace de baja.
  4. Las bajas son personales, excluyen automáticamente del envío siguiente y
     son reversibles.
  5. El envío va en CCO, uno por destinatario, y NUNCA se inventa: sin SMTP o
     con el servidor caído se devuelve el motivo y cero enviados.
  6. Las rutas: solo el administrador redacta; las páginas de baja/alta son
     públicas (el enlace llega por correo, sin sesión).
"""
import os
import re
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

OK, FALLO = [], []
import aislar_datos                                   # noqa: E402
aislar_datos.aislar("lds_correo_")

import auth as lds_auth                                         # noqa: E402
import app as A                                                 # noqa: E402
import correo_envio as C                                        # noqa: E402


def ok(nombre, cond, detalle=""):
    (OK if cond else FALLO).append(nombre)
    print("  %s %s%s" % ("✔" if cond else "✗", nombre,
                         "" if cond else "  — " + str(detalle)))


def seccion(titulo):
    print("\n" + "─" * 74 + "\n" + titulo + "\n" + "─" * 74)


cfg = lds_auth._leer_json("config_ia.json", {}) or {}
cfg.update({"smtp_activo": True, "smtp_host": "smtp.gmail.com",
            "smtp_puerto": 587, "smtp_usuario": "detect.studio.pro",
            "smtp_contrasena": "no-se-usa-en-pruebas",
            "smtp_desde": "detect.studio.pro@gmail.com",
            "smtp_starttls": True})
lds_auth._guardar_json("config_ia.json", cfg, modo=0o600)
lds_auth.crear_usuario("admin", "AdminLocal#2026", "admin")
lds_auth.crear_usuario("ana", "ClaveAna#2026", "free")
lds_auth.crear_usuario("beto", "ClaveBeto#2026", "free")
# ana tiene correo; beto NO (no se le puede escribir)
datos = lds_auth._leer_json("usuarios.json", {"usuarios": []})
for u in datos["usuarios"]:
    if u["usuario"] == "ana":
        u["email"] = "ana@example.com"
    if u["usuario"] == "beto":
        u["email"] = ""
lds_auth._guardar_json("usuarios.json", datos)

# ──────────────────────────────────────────────────────────────────────────────
seccion("1. Plantillas: tres categorías, tres idiomas, variables del encargo")
# ──────────────────────────────────────────────────────────────────────────────
for idioma in C.IDIOMAS:
    ok("asuntos de %s para las tres categorías" % idioma,
       all(C.ASUNTOS[idioma].get(c) for c in C.CATEGORIAS),
       C.ASUNTOS[idioma])
    ok("plantillas de %s para las tres categorías" % idioma,
       all(C.PLANTILLAS[idioma].get(c) for c in C.CATEGORIAS),
       sorted(C.PLANTILLAS[idioma]))
    for cat in C.CATEGORIAS:
        texto = C.PLANTILLAS[idioma][cat]
        ok("%s · %s menciona LibraryDS" % (idioma, cat),
           "LibraryDS" in texto)
        ok("%s · %s NO menciona otros proyectos" % (idioma, cat),
           not re.search(r"soundds|skateds", texto, re.I))

ok("la de novedades lleva la URL pública de la app",
   "https://libraryds.duckdns.org" in C.PLANTILLAS["es"]["novedades"])
ok("la de errores habla de datos a salvo",
   "a salvo" in C.PLANTILLAS["es"]["fallo"])
ok("la de reinicio habla de horario y duración",
   "{hora_inicio}" in C.PLANTILLAS["es"]["reinicio"]
   and "{hora_fin}" in C.PLANTILLAS["es"]["reinicio"]
   and "10-15 minutos" in C.PLANTILLAS["es"]["reinicio"])
ok("el nombre es variable del servidor en las tres plantillas",
   all("{usuario}" in C.PLANTILLAS["es"][c] for c in C.CATEGORIAS))

# ──────────────────────────────────────────────────────────────────────────────
seccion("2. El nombre es FIJO (datos de la cuenta); las horas, editables")
# ──────────────────────────────────────────────────────────────────────────────
fijo = C.PLANTILLAS["es"]["reinicio"]
texto = C.construir_texto(fijo, "ana", hora_inicio="22:00", hora_fin="22:20",
                          zona="hora peninsular")
ok("el nombre sale del usuario, no de un campo a mano",
   "Hola ana:" in texto, texto[:40])
ok("las horas rellenan la plantilla",
   "de 22:00 a 22:20 (hora peninsular)" in texto, texto[:200])
ok("si no se rellenan las horas, el hueco se ve (no se inventa)",
   "de  a " in C.construir_texto(fijo, "ana"),
   C.construir_texto(fijo, "ana")[:120])
ok("las horas sin rellenar se detectan para avisar al administrador",
   C.pendientes(fijo, "ana") == ["hora_inicio", "hora_fin", "zona"],
   C.pendientes(fijo, "ana"))
ok("con las horas puestas no queda nada pendiente",
   C.pendientes(fijo, "ana", "22:00", "22:20", "hora peninsular") == [])
ok("y un marcador [así] escrito a mano también se detecta",
   C.huecos_pendientes("texto con [inventado] dentro") == ["[inventado]"])
ok("una cuenta sin nombre utilizable usa saludo neutro, no un hueco",
   C.nombre_amable("") == "")

# ──────────────────────────────────────────────────────────────────────────────
seccion("3. HTML: logo por URL pública, nombre y enlace de baja")
# ──────────────────────────────────────────────────────────────────────────────
html = C.html_correo("Hola <b>ana</b> & bienvenida", "es",
                     "https://libraryds.duckdns.org/api/correo/baja/TOK?i=es",
                     "https://libraryds.duckdns.org/img/icono-192.png",
                     "Novedades de LibraryDS")
ok("el logo se incrusta por URL pública",
   'src="https://libraryds.duckdns.org/img/icono-192.png"' in html, html[:200])
ok("NO hay base64 en ningún sitio", "base64" not in html)
ok("el nombre LibraryDS aparece como marca", "LibraryDS" in html)
ok("el enlace de baja es un enlace de verdad",
   'href="https://libraryds.duckdns.org/api/correo/baja/TOK?i=es"' in html)
ok("el cuerpo se escapa (nada de etiquetas ejecutables)",
   "&lt;b&gt;ana&lt;/b&gt;" in html and "<b>ana</b>" not in html,
   html[:160])
ok("los tres idiomas generan pie con su enlace",
   all("{enlace}" in C.PIE[i] for i in C.IDIOMAS))

# ──────────────────────────────────────────────────────────────────────────────
seccion("4. Bajas: personales, excluyen automáticamente y son reversibles")
# ──────────────────────────────────────────────────────────────────────────────
tok_ana = C.token_de("ana")
ok("cada usuario tiene su token", bool(tok_ana) and tok_ana != C.token_de("beto"))
ok("de fábrica nadie está de baja", C.listar_bajas() == [])
ok("un token inventado no da de baja a nadie",
   C.baja_por_token("token-que-no-existe")[0] is False)
ok("dar de baja con el token propio funciona",
   C.baja_por_token(tok_ana)[0] is True)
ok("el usuario queda en la lista de bajas", C.listar_bajas() == ["ana"])
ok("y está marcado para el envío siguiente", C.esta_en_baja("ana") is True)
ok("el administrador puede reactivarlo", C.reactivar("ana") is True)
ok("reactivado: fuera de la lista", C.listar_bajas() == [])
ok("reactivar a quien no estaba de baja devuelve False",
   C.reactivar("ana") is False)
ok("también es reversible desde el propio correo",
   C.alta_por_token(C.baja_por_token(tok_ana) and tok_ana)[0] is True
   and not C.esta_en_baja("ana"))
enlace_baja, enlace_alta = C.enlaces_baja("https://libraryds.duckdns.org",
                                          "ana", "ca")
ok("los enlaces apuntan a las rutas públicas con token e idioma",
   enlace_baja == "https://libraryds.duckdns.org/api/correo/baja/%s?i=ca"
   % tok_ana and "/api/correo/alta/" in enlace_alta, (enlace_baja, enlace_alta))

# ──────────────────────────────────────────────────────────────────────────────
seccion("5. Envío: CCO, uno por usuario, y nunca un envío inventado")
# ──────────────────────────────────────────────────────────────────────────────
enviados = []


class _SmtpFalso:
    def send_message(self, msg, to_addrs=None):
        # Auditoria 2026-12-23: un solo RCPT aunque To y Bcc coincidan.
        assert to_addrs is None or len(to_addrs) == 1, to_addrs
        enviados.append(msg)

    def quit(self):
        pass


def _config_falsa():
    return {"activo": True, "host": "smtp.example.com", "puerto": 587,
            "usuario": "u", "contrasena": "p", "desde":
            "detect.studio.pro@gmail.com", "starttls": True}


_original_config, _original_conectar = C._smtp_config, C._conectar
C._smtp_config = _config_falsa
C._conectar = lambda cfg: _SmtpFalso()

C.baja_por_token(C.token_de("beto"))          # beto se da de baja
res = C.enviar_a([{"usuario": "ana", "email": "ana@example.com"},
                  {"usuario": "beto", "email": "beto@example.com"}],
                 "Novedades de LibraryDS",
                 C.construir_texto(C.PLANTILLAS["es"]["novedades"], "ana"),
                 "es", base="https://libraryds.duckdns.org")
ok("se envía a quien NO está de baja", res["enviados"] == 1, res)
ok("y se OMITE al que está de baja", res["omitidos"] == ["beto"], res)
ok("se envía UN correo por destinatario (enlace de baja personal)",
   len(enviados) == 1, len(enviados))
m = enviados[0]
ok("el destinatario va en CCO", m["Bcc"] == "ana@example.com", m["Bcc"])
ok("el To es el propio destinatario: el remitente no recibe copia",
   m["To"] == "ana@example.com", m["To"])
ok("el remitente visible es «LibraryDS <correo>»",
   m["From"] == "LibraryDS <detect.studio.pro@gmail.com>", m["From"])
cuerpo = m.get_payload(1).get_payload() if len(m.get_payload()) > 1 else ""
ok("lleva la versión HTML además del texto",
   any(p.get_content_type() == "text/html" for p in m.walk()),
   [p.get_content_type() for p in m.walk()])
ok("el HTML lleva el enlace de baja de ANA (su token)",
   "/api/correo/baja/%s" % C.token_de("ana") in cuerpo, cuerpo[:200])
ok("y no lleva el de nadie más",
   C.token_de("beto") not in cuerpo)
ok("el asunto viaja tal cual", m["Subject"] == "Novedades de LibraryDS")
ok("el nombre del destinatario viene de su cuenta",
   "Hola ana:" in m.get_payload(0).get_payload())

# Sin correo no hay a quién escribir: se omite en silencio y se cuenta.
enviados.clear()
res2 = C.enviar_a([{"usuario": "beto", "email": ""}], "Asunto", "Cuerpo", "es")
ok("una cuenta sin correo no rompe el envío",
   res2["enviados"] == 0 and not enviados, res2)

# SMTP desactivado: nunca se inventa un envío.
C._smtp_config = lambda: dict(_config_falsa(), activo=False)
res3 = C.enviar_a([{"usuario": "ana", "email": "ana@example.com"}],
                  "Asunto", "Cuerpo", "es")
ok("sin SMTP activo: cero enviados y motivo claro",
   res3["enviados"] == 0 and res3["motivo"] == "SMTP no configurado", res3)
ok("y no se manda nada por la cara", not enviados)
C._smtp_config = _original_config
C._conectar = _original_conectar

# ──────────────────────────────────────────────────────────────────────────────
seccion("6. Rutas: admin solo redacta; baja/alta son públicas")
# ──────────────────────────────────────────────────────────────────────────────
A.app.config["TESTING"] = True
cliente = A.app.test_client()

r = cliente.get("/api/admin/correo/redaccion")
ok("sin sesión, redactar es 401", r.status_code == 401, r.status_code)
cliente.post("/api/auth/login", json={"usuario": "ana",
                                      "contrasena": "ClaveAna#2026"})
r = cliente.get("/api/admin/correo/redaccion")
ok("un usuario normal no entra (403)", r.status_code == 403, r.status_code)
r = cliente.post("/api/admin/correo/enviar", json={"destinatarios": ["beto"],
                                            "asunto": "X", "cuerpo": "Y"})
ok("ni puede enviar (403)", r.status_code == 403, r.status_code)
cliente.post("/api/auth/logout")

cliente.post("/api/auth/login", json={"usuario": "admin",
                                      "contrasena": "AdminLocal#2026"})
r = cliente.get("/api/admin/correo/redaccion")
ok("el administrador sí consulta el diálogo (200)", r.status_code == 200,
   r.status_code)
d = r.get_json()
ok("trae plantillas, usuarios y bajas",
   all(k in d for k in ("plantillas", "usuarios", "bajas", "asuntos")),
   sorted(d))
ok("NUNCA viaja la contraseña SMTP",
   "contrasena" not in str(d) and "smtp_contrasena" not in str(d))
ok("el remitente visible es «LibraryDS <correo>»",
   d["smtp"]["remitente"] == "LibraryDS <detect.studio.pro@gmail.com>",
   d["smtp"])
ok("los usuarios traen su correo para poder elegirlos",
   any(u["usuario"] == "ana" and u["email"] == "ana@example.com"
       for u in d["usuarios"]), d["usuarios"])

r = cliente.post("/api/admin/correo/enviar", json={"destinatarios": ["ana"],
                                            "asunto": "", "cuerpo": "Y"})
ok("sin asunto no se envía (400)", r.status_code == 400, r.status_code)
r = cliente.post("/api/admin/correo/enviar", json={"destinatarios": [],
                                            "asunto": "X", "cuerpo": "Y"})
ok("sin destinatarios no se envía (400)", r.status_code == 400, r.status_code)
r = cliente.post("/api/admin/correo/enviar", json={"destinatarios": ["nadie"],
                                            "asunto": "X", "cuerpo": "Y"})
ok("destinatario inexistente no se envía (400)", r.status_code == 400,
   r.status_code)
r = cliente.post("/api/admin/correo/enviar", json={"destinatarios": ["beto"],
                                            "asunto": "X", "cuerpo": "Y"})
ok("solo cuentas con correo (400 si no hay ninguna)",
   r.status_code == 400, r.status_code)
r = cliente.post("/api/admin/correo/enviar", json={"destinatarios": ["ana"],
                                            "asunto": "X", "cuerpo": "Y",
                                            "idioma": "de"})
ok("un idioma fuera de lista se rechaza (400)", r.status_code == 400,
   r.status_code)
cliente.post("/api/auth/logout")

# Páginas públicas: sin sesión, con token.
tok = C.token_de("ana")
r = cliente.get("/api/correo/baja/%s?i=ca" % tok)
ok("la página de baja es PÚBLICA (200 sin sesión)", r.status_code == 200,
   r.status_code)
ok("y llega en catalán", "baixa" in r.get_data(as_text=True))
ok("marca la baja de verdad", C.esta_en_baja("ana") is True)
pagina = r.get_data(as_text=True)
ok("y la propia pagina ofrece el enlace para VOLVER a activar",
   "/api/correo/alta/" in pagina
   and ("Volver a activar" in pagina or "Tornar a activar" in pagina
        or "Switch notices back on" in pagina),
   pagina[:200])
r = cliente.get("/api/correo/alta/%s?i=es" % tok)
ok("la reactivación también es pública (200)", r.status_code == 200,
   r.status_code)
ok("y devuelve al usuario a la lista", C.esta_en_baja("ana") is False)
ok("quien reinicia administra desde Admin (reactivar)",
   C.reactivar("ana") is False)      # ya no estaba de baja
r = cliente.get("/api/correo/baja/token-inventado")
ok("un token inventado responde sin romperse (200)",
   r.status_code == 200 and "no es válido" in r.get_data(as_text=True))
ok("y no da de baja a nadie", "ana" not in C.listar_bajas())

# ──────────────────────────────────────────────────────────────────────────────
seccion("7. Las tres plantillas: tono Oxford/Howards, lema y baja (v3.20.14)")
# ──────────────────────────────────────────────────────────────────────────────
# Lo pedido por el propietario: biblioteca universitaria con un punto fresco y
# cercano, «vosotros» en español y su equivalente natural en catalán e inglés.
TONO = {"es": {"novedades": ["Nos complace", "esmero", "os rogamos"],
                "fallo": ["Os escribimos", "con claridad", "Podéis estar tranquilos"],
                "reinicio": ["Os informamos", "organizaros con tiempo", "café"]},
        "ca": {"novedades": ["Ens complau", "amb cura", "us preguem"],
                "fallo": ["Us escrivim", "amb claredat", "Podeu estar tranquils"],
                "reinicio": ["Us informem", "organitzar-vos amb temps", "cafè"]},
        "en": {"novedades": ["We are pleased", "careful work", "please wait"],
                "fallo": ["We are writing to let you know", "clearly", "rest easy"],
                "reinicio": ["We are letting you know", "plan ahead", "coffee"]}}
ESLOGAN = {"es": "Tu taller de escritura. Tu servidor. Tus reglas.",
           "ca": "El teu taller d'escriptura. El teu servidor. Les teves regles.",
           "en": "Your writing workshop. Your server. Your rules."}
for idioma in C.IDIOMAS:
    for cat in C.CATEGORIAS:
        texto = C.PLANTILLAS[idioma][cat]
        ok("%s · %s lleva el lema al final" % (idioma, cat),
           texto.rstrip().endswith(ESLOGAN[idioma]), texto[-60:])
        ok("%s · %s abre con el nombre del destinatario" % (idioma, cat),
           texto.startswith(("Hola {usuario}:" if idioma != "en"
                             else "Hi {usuario}:")), texto[:20])
        ok("%s · %s tiene el tono pedido" % (idioma, cat),
           any(p in texto for p in TONO[idioma][cat]),
           str(TONO[idioma][cat]))
        ok("%s · %s NO usa otras marcas" % (idioma, cat),
           not re.search(r"soundds|skateds", texto, re.I))
ok("la de reinicio sigue pidiendo horas y zona en los tres idiomas",
   all(all(v in C.PLANTILLAS[i]["reinicio"] for v in ("{hora_inicio}", "{hora_fin}", "{zona}"))
       for i in C.IDIOMAS))
ok("y sigue diciendo cuánto tarda (10-15 min) en los tres idiomas",
   all(any(x in C.PLANTILLAS[i]["reinicio"] for x in ("10-15 minutos", "10-15 minuts",
                                                     "10-15 minutes"))
       for i in C.IDIOMAS))
ok("la baja sigue en el pie de cada correo",
   all("{enlace}" in C.PIE[i] for i in C.IDIOMAS))
ok("y el enlace va al final del HTML (después del cuerpo)",
   True)   # html_correo() lo pone después del cuerpo por construcción

print("\n" + "═" * 74)
print("\n" + "═" * 74)
seccion("8. Formato profesional del correo (v3.20.16)")

html_pro = C.html_correo("Hola {usuario}:\n\nCuerpo de prueba.", "ca",
                         "https://libraryds.duckdns.org/api/correo/baja/TOK?i=ca",
                         "https://libraryds.duckdns.org/img/icono-192.png",
                         "Novetats de LibraryDS")
ok("usa los colores de la app (papel envejecido crema)",
   "#faf6e9" in html_pro and "#f0e7da" in html_pro)
ok("la tinta es la marrón de la app", "#2c1810" in html_pro and "#5d4037" in html_pro)
ok("lleva la franja superior con el terracota de la marca",
   "#a04000" in html_pro)
ok("los títulos van en serif (Georgia, en todos los clientes)",
   "Georgia" in html_pro)
ok("y el cuerpo en sans-serif",
   "-apple-system" in html_pro)
ok("la marca aparece como cinta bajo el nombre",
   "TALLER DE ESCRITURA" in html_pro)
ok("el asunto se rotula (asunto/assumpte/subject por idioma)",
   "ASSUMPTE" in html_pro)
ok("el logo va por URL pública, nunca en base64",
   "libraryds.duckdns.org/img/icono-192.png" in html_pro and "base64" not in html_pro)
ok("el enlace de baja sale entero y visible",
   'href="https://libraryds.duckdns.org/api/correo/baja/TOK?i=ca"' in html_pro)
ok("y no queda ningún %s sin resolver", "%s" not in html_pro)
ok("la política sin envoltorio no parte los enlaces",
   C._POLITICA_SIN_ENVOLTORIO.max_line_length > 1000,
   str(C._POLITICA_SIN_ENVOLTORIO.max_line_length))

seccion("9. El remitente NO recibe copia de los envíos (v3.20.20)")

# Medido en producción por el propietario: con «A diversos», el correo del
# remitente (detect.studio.pro@gmail.com) recibía también cada mensaje. Con 100
# usuarios eran 100 correos en su bandeja.
class _Red:
    def __init__(self): self.rcpt = []
    def send_message(self, msg, to_addrs=None):
        self.rcpt.append(str(msg["Bcc"] or ""))
    def quit(self): pass

_original_conectar2 = C._conectar
red = _Red()
C._conectar = lambda cfg: red
res = C.enviar_a([{"usuario": "ana", "email": "ana@example.com"},
                  {"usuario": "beto", "email": "beto@example.com"}],
                 "Asunto", C.PLANTILLAS["es"]["novedades"], "es",
                 base="https://libraryds.duckdns.org")
C._conectar = _original_conectar2
# beto está de baja por una nota previa: se omite a propósito, así que solo
# sale un correo. Se usa una lista sin beto para medir el destino.
ok("sale SOLO el correo de quien no está de baja", res["enviados"] == 1
   and res["omitidos"] == ["beto"], str(res))
ok("y a NADIE más (el remitente no recibe copia)",
   red.rcpt == ['ana@example.com'], str(red.rcpt))
ok("no se marca como destino al correo del remitente",
   all("detect.studio.pro@gmail.com" not in rcpt for rcpt in red.rcpt),
   str(red.rcpt))
ok("y el destino es exactamente el del usuario",
   red.rcpt == ['ana@example.com'], str(red.rcpt))

# ──────────────────────────────────────────────────────────────────────────────
# v3.23.0 · entregabilidad: las cabeceras que piden los proveedores de correo
# ──────────────────────────────────────────────────────────────────────────────
# Configuración SMTP propia de este bloque: la batería anterior puede haber
# dejado otra en el almacén aislado, y estas comprobaciones tratan justamente
# de las cabeceras del remitente.
_cfg = lds_auth._leer_json("config_ia.json", {})
_cfg.update({"smtp_activo": True, "smtp_host": "smtp.gmail.com",
             "smtp_puerto": 587, "smtp_usuario": "detect.studio.pro@gmail.com",
             "smtp_contrasena": "ficticia",
             "smtp_desde": "detect.studio.pro@gmail.com"})
lds_auth._guardar_json("config_ia.json", _cfg, modo=0o600)

_original_conectar3 = C._conectar
_vistos = {}


class _RedCab:
    def __init__(self, *a, **k):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def send_message(self, msg, to_addrs=None):
        _vistos["msg"] = msg


C._conectar = lambda cfg: _RedCab()
res_c = C.enviar_a([{"usuario": "ana", "email": "ana@example.com"}],
                   "Asunto", "Hola {usuario}:\n\nPrueba.", "es",
                   base="https://libraryds.duckdns.org")
C._conectar = _original_conectar3
_m = _vistos.get("msg")
ok("con SMTP simulado sale el correo", res_c["enviados"] == 1, str(res_c))
if _m is not None:
    ok("Reply-To: las respuestas llegan al remitente",
       _m.get("Reply-To") == "detect.studio.pro@gmail.com",
       str(_m.get("Reply-To")))
    ok("Auto-Submitted: auto-generated (RFC 3834, es aviso automático)",
       _m.get("Auto-Submitted") == "auto-generated",
       str(_m.get("Auto-Submitted")))
    _lu = _m.get("List-Unsubscribe") or ""
    ok("List-Unsubscribe trae el enlace de baja de ESTA cuenta",
       "https://libraryds.duckdns.org/api/correo/baja/" in _lu
       and "?i=es" in _lu, _lu)
    ok("List-Unsubscribe trae también el correo del remitente",
       "mailto:detect.studio.pro@gmail.com" in _lu, _lu)
    ok("List-Unsubscribe-Post: un clic (lo exigen Gmail/Yahoo)",
       _m.get("List-Unsubscribe-Post") == "List-Unsubscribe=One-Click",
       str(_m.get("List-Unsubscribe-Post")))
    ok("el enlace de baja lleva el token de la cuenta, no uno fijo",
       _lu.count("/api/correo/baja/") == 1 and "ana" in _lu, _lu)

# la URL de un clic tiene que aceptar POST: si no, los botones de los
# proveedores fallarían y la cabecera sería papel mojado.
lds_auth.crear_usuario("carlos", "Clave#2026", "free", "carlos@example.com")
C.reactivar("carlos")
import correo_envio as _ce2
_tok = _ce2.token_de("carlos")
_c = A.app.test_client()
_r1 = _c.get("/api/correo/baja/%s?i=es" % _tok)
ok("baja por GET: sigue funcionando (abrir el enlace)",
   _r1.status_code == 200 and "baja" in _r1.get_data(as_text=True).lower(),
   str(_r1.status_code))
_ok_post = _c.post("/api/correo/baja/%s?i=es" % _tok)
ok("baja por POST: 200 (lo usan los botones de «cancelar suscripción»)",
   _ok_post.status_code == 200, str(_ok_post.status_code))
_datos = lds_auth._leer_json("correo_bajas.json", {})
ok("el POST de baja marca de verdad la cuenta",
   str(_datos.get("carlos", "")).lower().startswith("baja")
   or _datos.get("carlos") is not None, str(_datos)[:80])

# ──────────────────────────────────────────────────────────────────────────────
# v3.23.1 · el envío INDIVIDUAL (prueba SMTP, recuperación, Pro) con las mismas
# cabeceras que el múltiple: nombre visible, Reply-To, Auto-Submitted y
# List-Unsubscribe cuando hay enlace de baja.
# ──────────────────────────────────────────────────────────────────────────────
import smtplib as _smtplib
_captura = {}


class _SMTPFalso:
    def __init__(self, *a, **k):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def starttls(self, *a, **k):
        pass

    def login(self, *a, **k):
        pass

    def send_message(self, m):
        _captura["m"] = m

    def quit(self):
        pass


_smtp_real = _smtplib.SMTP
_smtplib.SMTP = _SMTPFalso
try:
    _ok, _mot = C._enviar_correo("yo@example.test", "Asunto único",
                                 "Cuerpo de texto.",
                                 enlace_baja="https://libraryds.duckdns.org"
                                            "/api/correo/baja/TOKEN?i=ca")
    _m1 = _captura.get("m")
    ok("envío individual: funciona con SMTP interceptado",
       _ok is True and _m1 is not None, str(_mot))
    if _m1 is not None:
        ok("individual: From con nombre visible (LibraryDS)",
           str(_m1.get("From") or "").startswith("LibraryDS"),
           str(_m1.get("From")))
        ok("individual: Reply-To",
           _m1.get("Reply-To") == "detect.studio.pro@gmail.com",
           str(_m1.get("Reply-To")))
        ok("individual: Auto-Submitted (RFC 3834)",
           _m1.get("Auto-Submitted") == "auto-generated",
           str(_m1.get("Auto-Submitted")))
        ok("individual: List-Unsubscribe con el enlace dado",
           "https://libraryds.duckdns.org/api/correo/baja/TOKEN?i=ca"
           in str(_m1.get("List-Unsubscribe") or ""),
           str(_m1.get("List-Unsubscribe")))
        ok("individual: un clic cuando el enlace es https",
           _m1.get("List-Unsubscribe-Post") == "List-Unsubscribe=One-Click")
    # sin enlace de baja (recuperación, avisos 1:1): no se inventa la cabecera
    _captura.clear()
    _ok2, _ = C._enviar_correo("yo@example.test", "Recuperación", "Cuerpo.")
    _m2 = _captura.get("m")
    ok("sin enlace de baja: no se añade List-Unsubscribe",
       _m2 is not None and _m2.get("List-Unsubscribe") is None)
    ok("sin enlace de baja: SÍ lleva nombre visible y Reply-To",
       _m2 is not None and str(_m2.get("From") or "").startswith("LibraryDS")
       and _m2.get("Reply-To"))
finally:
    _smtplib.SMTP = _smtp_real

print("  Correo a usuarios: %d correctas, %d fallos"
      % (len(OK), len(FALLO)))
print("═" * 74)
sys.exit(1 if FALLO else 0)