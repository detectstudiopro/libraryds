#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Correo AUTOMÁTICO de Novedades de LibraryDS (v3.22.0).

El administrador decide:
  · si está activo (interruptor general);
  · a qué **hora** del día sale (hora:minuto del servidor);
  · **cada cuánto**: cada N días o cada N versiones acumuladas;
  · en qué idioma (es/ca/en; el español es el origen del CHANGELOG y el
    catalán/inglés se traducen con el motor local, con degradación honesta).

Reglas fijas (anti-spam, no configurables a la baja):
  · **mínimo un día entre envíos** en cualquier modo: dos versiones el mismo
    día no producen dos correos;
  · si la versión en curso no tiene novedades que contar, no se envía nada
    (nada que decir = nada que mandar);
  · solo cuentas activas con correo y que no estén de baja (respeta el
    enlace de cancelación del propio correo);
  · el envío pasa por `correo_envio.enviar_a` (el mismo camino que el correo
    manual: CCO, logo, enlace de baja, resumen honesto).

Degradación: si algo falla, el hilo lo anota como evento y sigue: la capa
nunca impide que LibraryDS funcione. Sin SMTP configurado, `enviar_a` lo dice
y no se confirma ningún envío.

Arquitectura: un hilo demonio dentro del proceso (correcto para el arranque
actual `--workers 1 --threads 4`, igual que el candado de `auth.py`). Si algún
día se sube el número de workers, el programador debe pasar a un cron externo:
con N workers este hilo correría N veces. El ciclo se protege además con un
fichero de bloqueo (`correo_auto.lock`), que también evita que dos procesos
ejecuten la misma ronda.

Uso:
    import correo_novedades_auto as cna
    cna.arrancar()          # hilo demonio (lo llama app.py al importar)
    cna.ciclo()             # ronda única (el botón «enviar ahora» y las pruebas)
"""

import datetime
import json
import os
import threading
import time

import auth as lds_auth

UTC = datetime.timezone.utc

# ── Constantes ──────────────────────────────────────────────────────────────
FICHERO_CFG = "correo_auto.json"
FICHERO_HIST = "correo_auto_historial.json"
FICHERO_CANDADO = "correo_auto.lock"

MODOS = ("dias", "versiones")
IDIOMAS = ("es", "ca", "en")

MIN_DIAS = 1            # cada cuántos días (anti-spam mínimo)
MAX_DIAS = 30
MIN_VERSES = 1          # cada cuántas versiones (anti-spam mínimo)
MAX_VERSES = 10
MIN_ENTRE_ENVIOS = 86400        # 1 día: suelo anti-spam en CUALQUIER modo
CANDADO_STALE = 900             # 15 min: un candado más viejo se rompe
TICK = 60                       # el hilo comprueba una vez por minuto
HIST_MAX = 20

# Texto fijo del correo (las viñetas de novedades van aparte, traducidas).
# El español es el origen; el catalán y el inglés son traducción propia.
_INTRO = {
    "es": ("Nos complace anunciar una nueva actualización de LibraryDS, "
           "con estas mejoras:"),
    "ca": ("Ens complau anunciar una nova actualització de LibraryDS, "
           "amb aquestes millores:"),
    "en": ("We are pleased to announce a new LibraryDS update, with these "
           "improvements:"),
}
_EMPIESA = {
    "es": "Entra para probarlo",
    "ca": "Entra per provar-ho",
    "en": "Go in and try it",
}
_YA_SOLO = {
    "es": ("Si aún no ves la actualización, espera unos minutos y vuelve a "
           "entrar: se aplica sola."),
    "ca": ("Si encara no veus l'actualització, espera uns minuts i torna a "
           "entrar: s'aplica sola."),
    "en": ("If you do not see the update yet, wait a few minutes and come "
           "back: it applies on its own."),
}
_GRACIAS = {
    "es": ("Gracias por formar parte de LibraryDS.\nTu taller de escritura. "
           "Tu servidor. Tus reglas."),
    "ca": ("Gràcies per formar part de LibraryDS.\nEl teu taller "
           "d'escriptura. El teu servidor. Les teves regles."),
    "en": ("Thank you for being part of LibraryDS.\nYour writing workshop. "
           "Your server. Your rules."),
}


# ── Configuración ───────────────────────────────────────────────────────────
def por_defecto():
    # `base` es la URL pública que llevan los enlaces (cancelación, logo). Vive
    # en la configuración porque el hilo no tiene petición HTTP de la que
    # deducirla, y así el administrador la ve y la puede corregir.
    return {"activo": False, "hora": 9, "minuto": 0, "modo": "dias",
            "cada": 7, "idioma": "es", "base": "https://libraryds.duckdns.org",
            "ultimo_ts": 0.0, "version_enviada": ""}


def leer():
    try:
        c = lds_auth._leer_json(FICHERO_CFG, {})
    except Exception:
        c = {}
    if not isinstance(c, dict):
        c = {}
    d = por_defecto()
    d.update({k: v for k, v in c.items() if k in d})
    return d


def guardar(cfg):
    lds_auth._guardar_json(FICHERO_CFG, cfg, modo=0o600)
    return cfg


def validar(p):
    """Normaliza y valida lo que manda el administrador.

    Devuelve (cfg, [errores]). Ante error se guarda lo anterior: mejor no
    guardar que guardar una configuración que no se entiende.
    """
    errores = []
    actual = leer()

    def _int(valor, minimo, maximo, por_defecto_val):
        try:
            n = int(valor)
        except Exception:
            return por_defecto_val
        if n < minimo or n > maximo:
            errores.append("valor fuera de rango (%d-%d)" % (minimo, maximo))
            return por_defecto_val
        return n

    cfg = dict(actual)
    if "activo" in p:
        cfg["activo"] = bool(p.get("activo"))
    if "hora" in p:
        cfg["hora"] = _int(p.get("hora"), 0, 23, actual.get("hora", 9))
    if "minuto" in p:
        cfg["minuto"] = _int(p.get("minuto"), 0, 59,
                             actual.get("minuto", 0))
    if "modo" in p:
        m = str(p.get("modo") or "")
        if m not in MODOS:
            errores.append("modo no válido (dias o versiones)")
        else:
            cfg["modo"] = m
    if "cada" in p:
        m = cfg.get("modo", "dias")
        if m == "versiones":
            cfg["cada"] = _int(p.get("cada"), MIN_VERSES, MAX_VERSES,
                               actual.get("cada", 1))
        else:
            cfg["cada"] = _int(p.get("cada"), MIN_DIAS, MAX_DIAS,
                               actual.get("cada", 7))
    if "idioma" in p:
        i = str(p.get("idioma") or "")
        if i not in IDIOMAS:
            errores.append("idioma no válido")
        else:
            cfg["idioma"] = i
    if "base" in p:
        b = str(p.get("base") or "").strip().rstrip("/")
        if not (b.startswith("https://") or b.startswith("http://")):
            errores.append("la URL pública debe empezar por https:// (o http://"
                           " solo en pruebas locales)")
        else:
            cfg["base"] = b
    if errores:
        return actual, errores
    return cfg, []


# ── Versión y novedades ─────────────────────────────────────────────────────
def _version_actual():
    """La MISMA fuente que usa la app: version.txt de la raíz del proyecto."""
    try:
        ruta = os.path.join(os.path.dirname(os.path.dirname(
            os.path.abspath(__file__))), "version.txt")
        with open(ruta, encoding="utf-8") as f:
            return f.read().strip() or "0.0.0"
    except OSError:
        return "0.0.0"


def _num(v):
    try:
        return [int(x) for x in str(v).lstrip("v").split(".")[:3]]
    except Exception:
        return [0, 0, 0]


def _distancia_version(a, b):
    """Cuántas versiones han pasado de `b` a `a` (0 si igual o anterior).

    Comparar componente a componente fallaba: de 3.20.0 a 3.21.2 el «salto»
    daba [0, 1, 2] y cualquier umbral ≥ 1 lo rechazaba. La distancia ponderada
    es la que entiende el administrador cuando dice «cada 3 versiones».
    """
    x, y = _num(a), _num(b)
    return (x[0] - y[0]) * 1000 + (x[1] - y[1]) * 10 + (x[2] - y[2])


def _puntos_actuales(idioma):
    """Viñetas de la versión en curso, en el idioma pedido.

    Español: las del CHANGELOG tal cual. Catalán/inglés: motor local de
    traducción, que degrada al español sin romperse (honesto).
    """
    import novedades as _nov
    try:
        with open(os.path.join(os.path.dirname(os.path.dirname(
                os.path.abspath(__file__))), "CHANGELOG.md"),
                encoding="utf-8") as f:
            changelog = f.read()
    except OSError:
        return []
    version = _version_actual()
    # solo_usuario: los puntos internos 🔧 no salen por correo a free/pro.
    puntos = _nov.puntos_version(changelog, version, solo_usuario=True)
    if not puntos:
        return []
    if idioma in ("ca", "en"):
        try:
            puntos = _nov.traducir_puntos(puntos, version, idioma)
        except Exception:
            pass                      # sin traducción: español, nunca rotura
    return [str(p) for p in puntos if str(p).strip()]


# ── Destinatarios ───────────────────────────────────────────────────────────
def destinatarios():
    """Cuentas activas con correo y sin baja: a quién se le puede escribir."""
    try:
        datos = lds_auth._leer_json("usuarios.json", {"usuarios": []})
    except Exception:
        return []
    import correo_envio as _ce
    vistos, salida = set(), []
    for u in (datos.get("usuarios") or []):
        if u.get("estado") != "activo":
            continue
        correo = str(u.get("email") or "").strip().lower()
        usuario = str(u.get("usuario") or "").strip()
        if not correo or not usuario or correo in vistos:
            continue
        try:
            if _ce.esta_en_baja(usuario):
                continue
        except Exception:
            continue                  # fail-closed: sin leer bajas, no se escribe
        vistos.add(correo)
        salida.append({"usuario": usuario, "email": correo})
    return salida


# ── Cuándo toca ─────────────────────────────────────────────────────────────
# ── Zona horaria: Barcelona (CET/CEST), sin depender de tzdata ─────────────
# El servidor de OuiHeberg va en GMT y NO trae /usr/share/zoneinfo (comprobado
# por SFTP el 24/11), así que ZoneInfo fallaría. La norma de la UE para España
# es fija y conocida: CET (+1) en invierno, CEST (+2) en verano, con el cambio
# el último domingo de marzo y de octubre a la 01:00 UTC. Implementarla aquí
# (20 líneas, biblioteca estándar) es exacto y no añade dependencias.
_NOMBRE_ZONA = "Barcelona"


def _ultimo_domingio(anio, mes):
    """Último domingo de un mes (para los cambios de hora de la UE)."""
    d = datetime.datetime(anio, mes, 31)
    return d - datetime.timedelta(days=(d.weekday() + 1) % 7)


def _off_es(u_utc):
    """Desplazamiento de España (en horas) para un instante UTC dado."""
    anio = u_utc.year
    ini = _ultimo_domingio(anio, 3).replace(hour=1, tzinfo=UTC)
    fin = _ultimo_domingio(anio, 10).replace(hour=1, tzinfo=UTC)
    return 2 if ini <= u_utc < fin else 1


def _ahora_utc():
    return datetime.datetime.now(UTC)


def _local_de_utc(u):
    return u.astimezone(datetime.timezone(
        datetime.timedelta(hours=_off_es(u))))


def _utc_de_local(naive, aprox):
    """Instante UTC de una hora local de Barcelona (con un refinamiento).

    `aprox` es una estimación del instante UTC real (para elegir el
    desplazamiento vigente); se recalcula una vez, suficiente salvo en la hora
    exacta del cambio (documentado).
    """
    off = _off_es(aprox)
    cand = naive.replace(tzinfo=datetime.timezone(
        datetime.timedelta(hours=off))).astimezone(UTC)
    off2 = _off_es(cand)
    if off2 != off:
        cand = naive.replace(tzinfo=datetime.timezone(
            datetime.timedelta(hours=off2))).astimezone(UTC)
    return cand


def _epoch(u_utc):
    return u_utc.timestamp()


def _proxima_desde(cfg, ahora_epoch):
    """Próxima salida (epoch) a la hora configurada de Barcelona.

    Si la hora de hoy ya pasó, cae en mañana. `ahora_epoch` es el instante
    actual en epoch.
    """
    ahora = datetime.datetime.fromtimestamp(ahora_epoch, UTC)
    local = _local_de_utc(ahora)
    h = int(cfg.get("hora", 9))
    m = int(cfg.get("minuto", 0))
    cand = local.replace(hour=h, minute=m, second=0, microsecond=0)
    if cand <= local:
        cand += datetime.timedelta(days=1)
    return _epoch(_utc_de_local(cand.replace(tzinfo=None), ahora))


def proximo(cfg, ahora=None):
    """Cuándo saldrá el siguiente correo (epoch), o None si está parado."""
    ahora_e = ahora if ahora is not None else time.time()
    if not cfg.get("activo"):
        return None
    if cfg.get("modo") == "versiones":
        # El umbral de versiones puede estar ya cruzado: entonces saldrá en la
        # próxima hora configurada; si no, en cuanto se cruce (aprox).
        return _proxima_desde(cfg, ahora_e)
    ultimo = float(cfg.get("ultimo_ts") or 0)
    if not ultimo:
        return _proxima_desde(cfg, ahora_e)
    # «Cada N días» se cuenta en días de CALENDARIO de Barcelona: el último
    # envío se lleva a hora local, se le suman N días a la hora configurada y
    # se devuelve a UTC (así el cambio de hora no mueve la hora de salida).
    u = datetime.datetime.fromtimestamp(ultimo, UTC)
    local = _local_de_utc(u)
    h = int(cfg.get("hora", 9))
    m = int(cfg.get("minuto", 0))
    cand = (local + datetime.timedelta(
        days=max(int(cfg.get("cada", 7)), MIN_DIAS))).replace(
        hour=h, minute=m, second=0, microsecond=0, tzinfo=None)
    # Puede quedar en el pasado si el servidor estuvo parado: entonces
    # debe_enviar hace catch-up en la siguiente ronda (semántica de la
    # batería pruebas_correo_auto).
    return _epoch(_utc_de_local(cand, u))


def debe_enviar(cfg, ahora=None):
    """(toca, motivo). El motivo es para el panel: honesto, no un booleano."""
    ahora = ahora if ahora is not None else time.time()
    if not cfg.get("activo"):
        return False, "desactivado"
    if not _puntos_actuales(cfg.get("idioma", "es")):
        return False, "la versión en curso no tiene novedades que contar"
    # Suelo anti-spam: nunca menos de un día entre envíos.
    ultimo = float(cfg.get("ultimo_ts") or 0)
    if ultimo and (ahora - ultimo) < MIN_ENTRE_ENVIOS:
        return False, "suelo anti-spam: menos de un día desde el último envío"
    if cfg.get("modo") == "versiones":
        enviada = cfg.get("version_enviada") or ""
        if not enviada:
            return True, "primer envío"
        distancia = _distancia_version(_version_actual(), enviada)
        if distancia <= 0:
            return False, "no hay versiones nuevas desde el último envío"
        if distancia < int(cfg.get("cada", 1)):
            return False, "aún no se acumulan %s versiones" % cfg.get("cada")
        return True, "acumuladas %s versiones" % cfg.get("cada")
    nxt = proximo(cfg, ahora)
    if nxt is not None and ahora < nxt:
        return False, "próximo envío programado"
    return True, "toca"


# ── Contenido del correo ────────────────────────────────────────────────────
def asunto(idioma, version):
    import correo_envio as _ce
    base = (_ce.ASUNTOS.get(idioma) or _ce.ASUNTOS["es"]).get("novedades", "")
    return "%s (v%s)" % (base, version) if base else "LibraryDS · v%s" % version


def cuerpo(idioma, puntos, version):
    """Cuerpo en texto plano (el HTML lo pone correo_envio.html_correo)."""
    i = idioma if idioma in IDIOMAS else "es"
    lineas = [_INTRO[i], ""]
    for p in puntos:
        lineas.append("· %s" % p)
    lineas += ["",
               "%s: https://libraryds.duckdns.org" % _EMPIESA[i],
               _YA_SOLO[i], "",
               _GRACIAS[i]]
    return "\n".join(lineas)


# ── Ciclo de envío ──────────────────────────────────────────────────────────
def _candado():
    """Intenta tomar el candado de fichero. None si ya está tomado."""
    import auth as _a
    ruta = _a._d(FICHERO_CANDADO)
    try:
        fd = os.open(ruta, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError:
        try:
            if time.time() - os.path.getmtime(ruta) > CANDADO_STALE:
                os.unlink(ruta)          # candado viejo: se rompe y se reintenta
                fd = os.open(ruta, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            else:
                return None
        except Exception:
            return None
    except Exception:
        return None
    try:
        os.write(fd, str(os.getpid()).encode())
    finally:
        os.close(fd)
    return ruta


def _soltar_candado(ruta):
    if ruta:
        try:
            os.unlink(ruta)
        except OSError:
            pass


def _historial_anadir(entrada):
    try:
        h = lds_auth._leer_json(FICHERO_HIST, [])
        if not isinstance(h, list):
            h = []
        entrada = dict(entrada)
        # La hora se anota en hora de Barcelona (la que ve el propietario).
        entrada["ts"] = _local_de_utc(
            datetime.datetime.now(UTC)).strftime("%Y-%m-%d %H:%M")
        h.append(entrada)
        lds_auth._guardar_json(FICHERO_HIST, h[-HIST_MAX:], modo=0o600)
    except Exception:
        pass                      # el historial nunca rompe el envío


def historial():
    try:
        h = lds_auth._leer_json(FICHERO_HIST, [])
        return h if isinstance(h, list) else []
    except Exception:
        return []


def ciclo(forzar=False):
    """Una ronda completa. Devuelve SIEMPRE un resumen honesto.

    `forzar=True` salta la comprobación de «¿toca?» (botón «enviar ahora» y
    pruebas), pero NUNCA las otras reglas: suelo anti-spam, novedades
    existentes y destinatarios con correo y sin baja.
    """
    import correo_envio as _ce
    cfg = leer()
    ahora = time.time()
    if not forzar:
        toca, motivo = debe_enviar(cfg, ahora)
        if not toca:
            return {"envio": False, "motivo": motivo}
    else:
        motivo = "envío manual"
        if not cfg.get("activo"):
            return {"envio": False,
                    "motivo": "está desactivado: actívalo antes de enviar"}
        # «Enviar ahora» salta el calendario, NUNCA el suelo anti-spam ni
        # reenvía la misma versión (auditoria 2026-12-23: antes se podía
        # pulsar repetidamente y spamear a todos).
        ultimo = float(cfg.get("ultimo_ts") or 0)
        if ultimo and (ahora - ultimo) < MIN_ENTRE_ENVIOS:
            return {"envio": False,
                    "motivo": "suelo anti-spam: menos de un día desde el "
                              "último envío"}
        if cfg.get("version_enviada") \
                and cfg.get("version_enviada") == _version_actual():
            return {"envio": False,
                    "motivo": "esta versión ya se envió por correo"}

    cand = _candado()
    if cand is None:
        return {"envio": False, "motivo": "ya hay un envío en curso"}

    try:
        version = _version_actual()
        idioma = cfg.get("idioma", "es")
        puntos = _puntos_actuales(idioma)
        if not puntos:
            return {"envio": False,
                    "motivo": "la versión en curso no tiene novedades"}
        dest = destinatarios()
        if not dest:
            return {"envio": False,
                    "motivo": "ninguna cuenta activa con correo y sin baja"}
        resumen = _ce.enviar_a(dest, asunto(idioma, version),
                               cuerpo(idioma, puntos, version), idioma,
                               base=cfg.get("base")
                               or "https://libraryds.duckdns.org")
        salida = {"envio": bool(resumen.get("enviados")),
                  "version": version,
                  "enviados": resumen.get("enviados", 0),
                  "fallidos": resumen.get("fallidos", []),
                  "omitidos": resumen.get("omitidos", []),
                  "motivo": resumen.get("motivo") or motivo,
                  "destinatarios": len(dest)}
        if salida["envio"]:
            cfg["ultimo_ts"] = time.time()
            cfg["version_enviada"] = version
            guardar(cfg)
            _historial_anadir({"ts": time.strftime("%Y-%m-%d %H:%M"),
                               "version": version,
                               "enviados": salida["enviados"],
                               "fallidos": len(salida["fallidos"]),
                               "omitidos": len(salida["omitidos"]),
                               "motivo": "manual" if forzar else "auto"})
        try:
            lds_auth._evento("correo_novedades_auto",
                             "%s · %d enviados%s"
                             % (version, salida["enviados"],
                                " · " + str(len(salida["fallidos"]))
                                + " fallidos" if salida["fallidos"] else ""))
        except Exception:
            pass
        return salida
    finally:
        _soltar_candado(cand)


# ── Estado para el panel ────────────────────────────────────────────────────
def estado():
    cfg = leer()
    ahora = time.time()
    toca, motivo = debe_enviar(cfg, ahora)
    nxt = proximo(cfg, ahora)
    return {
        "ok": True,
        "config": {k: cfg.get(k) for k in
                   ("activo", "hora", "minuto", "modo", "cada", "idioma",
                    "base")},
        "zona": _NOMBRE_ZONA,
        "version_actual": _version_actual(),
        "version_enviada": cfg.get("version_enviada") or "",
        "ultimo": (_local_de_utc(
            datetime.datetime.fromtimestamp(cfg["ultimo_ts"], UTC))
            .strftime("%Y-%m-%d %H:%M") if cfg.get("ultimo_ts") else ""),
        "proximo": (_local_de_utc(
            datetime.datetime.fromtimestamp(nxt, UTC))
            .strftime("%Y-%m-%d %H:%M") if nxt else ""),
        "toca": toca,
        "motivo": motivo,
        "destinatarios": len(destinatarios()),
        "historial": historial()[-6:][::-1],
    }


# ── Hilo programador ────────────────────────────────────────────────────────
def _bucle():
    while True:
        time.sleep(TICK)
        try:
            ciclo()
        except Exception as e:              # noqa: BLE001
            try:
                lds_auth._evento("correo_novedades_auto_fallo", str(e)[:120])
            except Exception:
                pass


def arrancar():
    """Arranca el hilo una sola vez. Sin hilos si LDS_SIN_HILOS=1 (pruebas)."""
    if os.environ.get("LDS_SIN_HILOS") == "1":
        return False
    if getattr(arrancar, "_activo", False):
        return False
    arrancar._activo = True
    try:
        threading.Thread(target=_bucle, name="correo-novedades-auto",
                         daemon=True).start()
        return True
    except Exception:
        arrancar._activo = False
        return False