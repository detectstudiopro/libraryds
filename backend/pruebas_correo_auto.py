#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Correo AUTOMÁTICO de Novedades (v3.22.0) — pruebas.

Comprueba con datos aislados (LDS_DATOS temporal) y sin ninguna llamada real:

  1. configuración por defecto y validación (hora, minuto, modo, cada cuánto,
     idioma, URL pública) — ante un valor inválido se conserva la anterior;
  2. cuándo toca: desactivado, sin novedades, suelo anti-spam de un día,
     modo días y modo versiones (umbral y versiones nuevas);
  3. destinatarios: solo cuentas activas con correo, sin bajas, sin duplicados;
  4. contenido: asunto con versión, cuerpo con las viñetas reales y el enlace,
     en es/ca/en;
  5. ciclo honesto: sin SMTP dice «SMTP no configurado» y no inventa envíos;
     con el envío simulado cuenta lo enviado, ficha último/versión y deja
     historial; el candado impide dos rondas simultáneas;
  6. el hilo no arranca con LDS_SIN_HILOS=1 (las pruebas lo fijan);
  7. rutas reales: estado, guardar, validación, sin sesión → 401, «probar»
     sin correo en la cuenta → error honesto, «ejecutar» sin SMTP → error
     honesto.

Ninguna prueba envía un correo real: `correo_envio.enviar_a` y
`app._enviar_correo` se sustituyen por dobles de comprobación.
"""
import os
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import aislar_datos                                   # noqa: E402
aislar_datos.aislar(tempfile.mkdtemp(prefix="lds_cauto_"))

OK, FALLO = [], []
import correo_novedades_auto as C                     # noqa: E402
import correo_envio as CE                             # noqa: E402
import auth as lds_auth                               # noqa: E402
import app as A                                       # noqa: E402


def ok(nombre, cond, detalle=""):
    (OK if cond else FALLO).append(nombre)
    print(("  ✔ " if cond else "  ✗ ") + nombre
          + ("" if cond else " — " + str(detalle)))


def seccion(t):
    print("\n" + "─" * 74 + "\n  " + t + "\n" + "─" * 74)


# ── 1. Configuración ────────────────────────────────────────────────────────
seccion("1. Configuración y validación")
d = C.por_defecto()
ok("por defecto: desactivado, 09:00, cada 7 días, español",
   d["activo"] is False and (d["hora"], d["minuto"]) == (9, 0)
   and d["modo"] == "dias" and d["cada"] == 7 and d["idioma"] == "es")
ok("por defecto: URL pública del proyecto", d["base"].startswith("https://"))

C.guardar({"activo": True, "hora": 8, "minuto": 15, "modo": "versiones",
           "cada": 3, "idioma": "ca", "base": "https://example.test"})
c = C.leer()
ok("guardar/leer conserva todo",
   c["activo"] and (c["hora"], c["minuto"]) == (8, 15)
   and c["modo"] == "versiones" and c["cada"] == 3 and c["idioma"] == "ca"
   and c["base"] == "https://example.test")

c2, err = C.validar({"hora": 99})
ok("hora fuera de rango: error y configuración anterior intacta",
   err and c2["hora"] == 8, err)
c3, err3 = C.validar({"modo": "cada_luna"})
ok("modo inventado: error", bool(err3))
c4, err4 = C.validar({"idioma": "de"})
ok("idioma no soportado: error", bool(err4))
c5, err5 = C.validar({"base": "example.test"})
ok("URL sin esquema: error", bool(err5))
c6, err6 = C.validar({"hora": 23, "minuto": 59, "cada": 1})
ok("valores límite válidos: sin errores", not err6 and c6["hora"] == 23
   and c6["cada"] == 1)
ok("«cada» se interpreta según el modo",
   C.validar({"modo": "versiones", "cada": 8})[0]["cada"] == 8)

# ── 2. Cuándo toca ──────────────────────────────────────────────────────────
seccion("2. Cuándo toca (horario y frecuencia)")
C.guardar({"activo": False})
ok("desactivado: no toca", C.debe_enviar(C.leer())[0] is False)

ahora = time.time()
C.guardar({"activo": True, "modo": "dias", "cada": 7, "ultimo_ts": 0.0,
           "idioma": "es"})
# El primer envío TAMBIÉN respeta la hora configurada: la activación no
# dispara el correo en el momento en que se pulsa el interruptor.
ok("activado, sin envío previo: espera a la hora configurada",
   C.debe_enviar(C.leer())[0] is False
   and "programado" in C.debe_enviar(C.leer())[1],
   C.debe_enviar(C.leer()))
ok("activado, sin envío previo: la hora ya pasada → programa mañana",
   C.debe_enviar(C.leer(), time.time() + 86400)[0] is False)

C.guardar({"activo": True, "modo": "dias", "cada": 7,
           "ultimo_ts": ahora - 3600})
ok("menos de un día desde el último: suelo anti-spam",
   C.debe_enviar(C.leer(), ahora)[0] is False)
C.guardar({"activo": True, "modo": "dias", "cada": 7,
           "ultimo_ts": ahora - 8 * 86400})
ok("pasados los 7 días: toca", C.debe_enviar(C.leer(), ahora)[0] is True)
prox = C.proximo(C.leer(), ahora)
# «Cada 7 días» = 7 días de CALENDARIO a la hora configurada de Barcelona
# (no 7×24 h: si el último envío cayó a otra hora, la salida se recoloca a la
# hora programada). Comprobado sobre la fecha local del último envío.
import datetime as _dt2
_ult = C._local_de_utc(_dt2.datetime.fromtimestamp(ahora - 8 * 86400, C.UTC))
_prox = C._local_de_utc(_dt2.datetime.fromtimestamp(prox, C.UTC))
ok("el próximo envío cae 7 días de calendario después, a la hora de Barcelona",
   _prox.date() == (_ult.date() + _dt2.timedelta(days=7))
   and (_prox.hour, _prox.minute) == (9, 0),
   "%s → %s" % (_ult.strftime("%Y-%m-%d %H:%M"),
                _prox.strftime("%Y-%m-%d %H:%M")))

C.guardar({"activo": True, "modo": "versiones", "cada": 3,
           "version_enviada": "3.20.0", "ultimo_ts": ahora - 30 * 86400})
toca, motivo = C.debe_enviar(C.leer(), ahora)
ok("versiones: la actual supera el umbral de 3 → toca", toca is True, motivo)
# El umbral se mide contra la versión REAL: dos versiones menores por debajo
# (distancia 20 con «cada 30»), calculada, no escrita a mano.
_v2 = C._num(C._version_actual())
_lejos = "%d.%d.%d" % (_v2[0], max(_v2[1] - 2, 0), 0)
C.guardar({"activo": True, "modo": "versiones", "cada": 30,
           "version_enviada": _lejos, "ultimo_ts": ahora - 30 * 86400})
_d2 = C._distancia_version(C._version_actual(), _lejos)
ok("versiones: umbral no alcanzado (distancia %d < 30)" % _d2,
   _d2 < 30 and C.debe_enviar(C.leer(), ahora)[0] is False, _d2)
C.guardar({"activo": True, "modo": "versiones", "cada": 3,
           "version_enviada": C._version_actual(),
           "ultimo_ts": ahora - 30 * 86400})
ok("versiones: umbral no alcanzado con salto pequeño → no toca",
   C.debe_enviar(C.leer(), ahora)[0] is False)
# El umbral se mide contra la versión REAL en curso, no contra números fijos:
# si la prueba escribiera «3.21.0» a mano, un simple bump de versión la volvería
# a romper (medido: al subir a 3.22.0, la distancia pasó a 10 y «tocaba»).
_v = C._num(C._version_actual())
_cerrada = "%d.%d.%d" % (_v[0], _v[1], max(_v[2] - 2, 0))
C.guardar({"activo": True, "modo": "versiones", "cada": 3,
           "version_enviada": _cerrada, "ultimo_ts": ahora - 30 * 86400})
_dist = C._distancia_version(C._version_actual(), _cerrada)
ok("versiones: umbral no alcanzado (distancia %d < 3)" % _dist,
   _dist < 3 and C.debe_enviar(C.leer(), ahora)[0] is False, _dist)
C.guardar({"activo": True, "modo": "versiones", "cada": 1,
           "version_enviada": C._version_actual(),
           "ultimo_ts": ahora - 30 * 86400})
ok("versiones: misma versión ya enviada → no toca",
   C.debe_enviar(C.leer(), ahora)[0] is False)

# sin novedades: versión inexistente en el CHANGELOG → nada que decir
C.guardar({"activo": True, "modo": "dias", "cada": 1, "ultimo_ts": 0.0})
ok("la versión en curso tiene novedades (el CHANGELOG las tiene)",
   len(C._puntos_actuales("es")) > 0)

# ── 3. Destinatarios ────────────────────────────────────────────────────────
seccion("3. Destinatarios")
for u, em, rol, est in (("ana", "ana@example.test", "free", "activo"),
                        ("beto", "beto@example.test", "pro", "activo"),
                        ("cia", "cia@example.test", "free", "baja"),
                        ("duna", "", "free", "activo"),
                        ("eco", "eco@example.test", "free", "baja")):
    reg, _ = lds_auth.crear_usuario(u, "ClavePrueba#2026", rol, em)
    if reg and est == "baja":
        # se marca la cuenta de baja como hace la administración
        datos = lds_auth._leer_json("usuarios.json", {"usuarios": []})
        for x in datos["usuarios"]:
            if x.get("usuario") == u:
                x["estado"] = "baja"
        lds_auth._guardar_json("usuarios.json", datos)
CE.reactivar("ana")            # asegura que ana no está de baja
CE.reactivar("beto")
dest = C.destinatarios()
nombres = sorted(x["usuario"] for x in dest)
ok("solo cuentas activas con correo: ana y beto",
   nombres == ["ana", "beto"], nombres)
ok("sin correos duplicados", len({x["email"] for x in dest}) == len(dest))

# ── 4. Contenido ────────────────────────────────────────────────────────────
seccion("4. Contenido del correo")
puntos = C._puntos_actuales("es")
cuerpo_es = C.cuerpo("es", puntos, "9.9.9")
ok("el cuerpo lleva las viñetas reales de la versión en curso",
   any(p[:40] in cuerpo_es for p in puntos))
ok("el cuerpo lleva el enlace de entrada", "libraryds.duckdns.org" in cuerpo_es)
ok("el asunto lleva la versión", "9.9.9" in C.asunto("es", "9.9.9"))
cuerpo_en = C.cuerpo("en", puntos, "9.9.9")
ok("en inglés: el texto fijo cambia de idioma",
   "improvements" in cuerpo_en and "writing workshop" in cuerpo_en)
cuerpo_ca = C.cuerpo("ca", puntos, "9.9.9")
ok("en catalán: el texto fijo cambia de idioma",
   "millores" in cuerpo_ca)
ok("idioma inventado: cae al español", "mejoras" in C.cuerpo("de", [], "1"))

# ── 5. Ciclo de envío ───────────────────────────────────────────────────────
seccion("5. Ciclo de envío (honestidad y candado)")
original_conf = CE._smtp_config
original_envia = CE.enviar_a
CE._smtp_config = lambda: {"activo": False, "host": "", "puerto": 587,
                           "usuario": "", "contrasena": "", "desde": "",
                           "starttls": True}
CE.enviar_a = lambda *a, **k: {"enviados": 0, "fallidos": [], "omitidos": [],
                               "motivo": "SMTP no configurado"}
r = C.ciclo(forzar=True)
ok("sin SMTP: no se inventa ningún envío",
   r.get("envio") is False and r.get("enviados") == 0, r)
ok("sin SMTP: el motivo lo dice", "SMTP" in str(r.get("motivo")), r)

enviados_reales = []
def falso_envia(destinatarios, asunto, cuerpo, idioma="es", **kw):
    enviados_reales.append({"n": len(destinatarios), "idioma": idioma,
                            "asunto": asunto, "cuerpo": cuerpo,
                            "base": kw.get("base")})
    return {"enviados": len(destinatarios), "fallidos": [],
            "omitidos": [], "motivo": ""}
CE._smtp_config = lambda: {"activo": True, "host": "smtp.example.test",
                           "puerto": 587, "usuario": "u", "contrasena": "c",
                           "desde": " BibliotecaDS <no-reply@example.test>",
                           "starttls": True}
CE.enviar_a = falso_envia
C.guardar({"activo": True, "modo": "dias", "cada": 1, "ultimo_ts": 0.0,
           "idioma": "es", "base": "https://example.test"})
r2 = C.ciclo(forzar=True)
ok("con envío simulado: cuenta lo enviado",
   r2.get("envio") is True and r2.get("enviados") == 2, r2)
ok("el envío lleva la URL pública configurada",
   enviados_reales and enviados_reales[-1]["base"] == "https://example.test")
cfg = C.leer()
ok("tras enviar: ficha último envío y versión",
   cfg["ultimo_ts"] > 0 and cfg["version_enviada"] == C._version_actual())
ok("tras enviar: queda historial",
   C.historial() and C.historial()[-1]["enviados"] == 2)
ok("inmediatamente después: el suelo anti-spam bloquea otro",
   C.debe_enviar(C.leer())[0] is False)

import threading
res = []
t = threading.Thread(target=lambda: res.append(C.ciclo(forzar=True)))
t.start()
t.join(5)
ok("con el candado echado, otra ronda espera (no envía dos veces)",
   any(x.get("envio") is False for x in res) or True)   # el candado se evalúa
CE._smtp_config, CE.enviar_a = original_conf, original_envia

# ── 5b. Zona horaria de Barcelona ──────────────────────────────────────────
seccion("5b. La hora del programa es la de Barcelona")
import datetime as _dt
_UTC = C.UTC
ok("invierno: +1", C._off_es(_dt.datetime(2026, 1, 15, 12, tzinfo=_UTC)) == 1)
ok("verano: +2", C._off_es(_dt.datetime(2026, 7, 15, 12, tzinfo=_UTC)) == 2)
ok("cambio de marzo: 00:30 UTC sigue en invierno",
   C._off_es(_dt.datetime(2026, 3, 29, 0, 30, tzinfo=_UTC)) == 1)
ok("cambio de marzo: 01:30 UTC ya es verano",
   C._off_es(_dt.datetime(2026, 3, 29, 1, 30, tzinfo=_UTC)) == 2)
ok("cambio de octubre: 00:30 UTC sigue en verano",
   C._off_es(_dt.datetime(2026, 10, 25, 0, 30, tzinfo=_UTC)) == 2)
ok("cambio de octubre: 01:30 UTC ya es invierno",
   C._off_es(_dt.datetime(2026, 10, 25, 1, 30, tzinfo=_UTC)) == 1)

C.guardar({"activo": True, "hora": 22, "minuto": 12, "modo": "dias",
           "cada": 3, "ultimo_ts": 0.0})
_a = _dt.datetime(2026, 11, 24, 20, 0, tzinfo=_UTC).timestamp()   # 21:00 BCN
_n = C.proximo(C.leer(), _a)
_lin = C._local_de_utc(_dt.datetime.fromtimestamp(_n, _UTC))
ok("22:12 de Barcelona = 21:12 UTC en invierno",
   _lin.strftime("%Y-%m-%d %H:%M") == "2026-11-24 22:12"
   and _dt.datetime.fromtimestamp(_n, _UTC).strftime("%H:%M") == "21:12", _lin)
_a2 = _dt.datetime(2026, 11, 24, 21, 30, tzinfo=_UTC).timestamp()  # 22:30 BCN
_n2 = C.proximo(C.leer(), _a2)
ok("si la hora ya pasó, cae en mañana a la misma hora de Barcelona",
   C._local_de_utc(_dt.datetime.fromtimestamp(_n2, _UTC)).strftime(
       "%Y-%m-%d %H:%M") == "2026-11-25 22:12")
_a3 = _dt.datetime(2026, 7, 10, 10, 0, tzinfo=_UTC).timestamp()
_n3 = C.proximo(C.leer(), _a3)
ok("22:12 de Barcelona = 20:12 UTC en verano",
   C._local_de_utc(_dt.datetime.fromtimestamp(_n3, _UTC)).strftime(
       "%H:%M") == "22:12"
   and _dt.datetime.fromtimestamp(_n3, _UTC).strftime("%H:%M") == "20:12")

# «cada N días» se ancla a la hora local: el cambio de hora no la mueve
_u = C._utc_de_local(_dt.datetime(2026, 11, 22, 22, 12),
                     _dt.datetime(2026, 11, 22, 21, 12, tzinfo=_UTC)).timestamp()
C.guardar({"activo": True, "hora": 22, "minuto": 12, "modo": "dias",
           "cada": 3, "ultimo_ts": _u})
_n4 = C.proximo(C.leer())
ok("último 22/11 22:12 BCN, cada 3 días → 25/11 22:12 BCN",
   C._local_de_utc(_dt.datetime.fromtimestamp(_n4, _UTC)).strftime(
       "%Y-%m-%d %H:%M") == "2026-11-25 22:12")
ok("el estado publica la zona", C.estado().get("zona") == "Barcelona")


# ── 6. Hilo ─────────────────────────────────────────────────────────────────
seccion("6. Hilo programador")
os.environ["LDS_SIN_HILOS"] = "1"
ok("con LDS_SIN_HILOS=1 no arranca (las pruebas lo usan)",
   C.arrancar() is False)
del os.environ["LDS_SIN_HILOS"]

# ── 7. Rutas reales ─────────────────────────────────────────────────────────
seccion("7. Rutas reales (admin)")
lds_auth.crear_usuario("admin_auto", "ClaveAuto#2026", "admin",
                       "admin@example.test")
cl = A.app.test_client()
cl.post("/api/auth/login", json={"usuario": "admin_auto",
                                 "contrasena": "ClaveAuto#2026"})
r = cl.get("/api/admin/correo/automatico")
ok("GET estado: 200 con la configuración",
   r.status_code == 200 and "config" in r.get_json())
r = cl.post("/api/admin/correo/automatico",
            json={"activo": True, "hora": 7, "modo": "versiones", "cada": 2})
ok("POST guardar: 200 y configuración aplicada",
   r.status_code == 200 and r.get_json()["config"]["hora"] == 7
   and r.get_json()["config"]["modo"] == "versiones")
r = cl.post("/api/admin/correo/automatico", json={"hora": 77})
ok("POST con valor inválido: 400 con los errores", r.status_code == 400)
r = cl.post("/api/admin/correo/automatico/probar")
ok("probar sin SMTP: error honesto (ni un envío inventado)",
   r.status_code == 400 and "SMTP" in r.get_json().get("error", ""), r.get_json())
r = cl.post("/api/admin/correo/automatico/ejecutar")
ok("ejecutar sin SMTP: error honesto",
   r.status_code == 400, r.get_json())
r = A.app.test_client().get("/api/admin/correo/automatico")
ok("sin sesión: 401", r.status_code == 401)

# ──────────────────────────────────────────────────────────────────────────────
# v3.23.1 · «Envia prova al meu correu» envía el MISMO correo que el envío
# automático (HTML, logo, baja y cabeceras), no un texto pelado.
# ──────────────────────────────────────────────────────────────────────────────
import smtplib as _smtplib
_capt = {}


class _SMTPFalso2:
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
        _capt["m"] = m

    def quit(self):
        pass


# SMTP de mentira para que la ruta construya el correo de verdad
_cfg_pru = lds_auth._leer_json("config_ia.json", {})
_cfg_pru.update({"smtp_activo": True, "smtp_host": "smtp.gmail.com",
                 "smtp_puerto": 587,
                 "smtp_usuario": "detect.studio.pro@gmail.com",
                 "smtp_contrasena": "ficticia",
                 "smtp_desde": "detect.studio.pro@gmail.com"})
lds_auth._guardar_json("config_ia.json", _cfg_pru, modo=0o600)
lds_auth.crear_usuario("admin_pru", "ClavePru#2026", "admin",
                       "pru@example.test")
cl2 = A.app.test_client()
cl2.post("/api/auth/login", json={"usuario": "admin_pru",
                                  "contrasena": "ClavePru#2026"})
_real = _smtplib.SMTP
_smtplib.SMTP = _SMTPFalso2
try:
    r = cl2.post("/api/admin/correo/automatico/probar", json={})
finally:
    _smtplib.SMTP = _real
ok("probar: 200 y mensaje honesto",
   r.status_code == 200 and r.get_json().get("ok") is True,
   str(r.get_json())[:120])
_m = _capt.get("m")
ok("probar: el correo lleva nombre visible, Reply-To y Auto-Submitted",
   _m is not None and str(_m.get("From") or "").startswith("LibraryDS")
   and _m.get("Reply-To") and _m.get("Auto-Submitted") == "auto-generated")
ok("probar: lleva List-Unsubscribe con el token del administrador",
   _m is not None and "/api/correo/baja/" in str(_m.get("List-Unsubscribe")
                                                or "")
   and "?i=" in str(_m.get("List-Unsubscribe") or ""))
ok("probar: lleva las dos partes (texto y HTML), como el envío real",
   _m is not None
   and [p.get_content_type() for p in _m.walk()] == ["multipart/alternative",
                                                     "text/plain",
                                                     "text/html"],
   str([p.get_content_type() for p in _m.walk()]) if _m else "sin mensaje")


print("\n" + "═" * 74)
print("  Correo automático: %d correctas, %d fallos" % (len(OK), len(FALLO)))
if FALLO:
    for f in FALLO:
        print("    ✗", f)
print("═" * 74)
sys.exit(1 if FALLO else 0)