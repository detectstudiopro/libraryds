#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Enviament setmanal de recomanacions de LibraryDS (2026-12-23).

Ordre d'Albert: activar les recomanacions setmanals NOMÉS per a
usuaris que s'hi apuntin dins l'app.

Regles fixes (no configurables a la baixa):
  · **Opt-in explícit i desactivat per defecte**: només rep correu qui
    té `activo: True` I `correo_consentimiento: True` desats per ell
    mateix des de la UI. `activo: None` (no preguntat) i `False`
    (ha dit que no) no reben res, mai.
  · **Un correu per setmana ISO i usuari**: `ultimo_envio_semana` es
    desa només quan l'enviament es confirma; repetir el cicle la
    mateixa setmana no reenvia.
  · **Baixa fàcil**: botó de baixa a l'app (apaga opt-in i
    consentiment) i enllaç de baixa d'un clic al correu
    (`correo_envio`, List-Unsubscribe). Qui és de baixa global de
    correu no rep res (fail-closed si no es pot llegir la llista).
  · **Compte activa amb correu**: sense correu confirmat a la compte
    no hi ha destinatari.
  · L'enviament passa per `correo_envio.enviar_a` (CCO, logo, baixa,
    resum honest). Sense SMTP configurat no es confirma cap enviament
    i no es marca la setmana com a enviada: es reintenta més tard.
  · **Mode prova** (`modo_prueba=True` o `LDS_RECO_PRUEBA=1`): el
    cicle sencer s'executa i retorna a qui s'enviaria i què, però no
    surt cap correu real ni es marca cap setmana.

Programació: fil demoníac com el de Novedades (correcte amb
`--workers 1`); comprova cada 10 minuts i envia el dilluns a partir
de les 09:00 hora de Barcelona, amb recuperació la resta de la
setmana si el servidor estava apagat el dilluns (una sola vegada per
setmana ISO gràcies a `ultimo_envio_semana`).
"""

import datetime
import os
import threading
import time

import auth as lds_auth
import recomendaciones as reco

FICHERO_ESTADOS = "recomendaciones_usuarios.json"
BASE_POR_DEFECTO = "https://libraryds.duckdns.org"
HORA_ENVIO = 9                # dilluns 09:00 Barcelona
TICK = 600                    # comprovació cada 10 minuts


# ── Estat per usuari ─────────────────────────────────────────────────
def _leer_estados():
    try:
        datos = lds_auth._leer_json(FICHERO_ESTADOS, {}) or {}
    except Exception:
        return {}
    return datos if isinstance(datos, dict) else {}


def _guardar_estados(datos):
    lds_auth._guardar_json(FICHERO_ESTADOS, datos)


def _cuentas():
    try:
        datos = lds_auth._leer_json("usuarios.json", {"usuarios": []})
    except Exception:
        return []
    return datos.get("usuarios") or []


# ── Qui pot rebre correu aquesta setmana ─────────────────────────────
def destinatarios(fecha=None):
    """[(usuario, email, estado)] només opt-in explícit complet.

    Fail-closed: qualsevol dubte (sense estat, sense consentiment,
    compte no activa, sense correu, de baixa, ja enviat aquesta
    setmana) deixa l'usuari fora.
    """
    import correo_envio as ce
    ano, semana, _lunes = reco.semana_iso(fecha)
    etiqueta = "%04d-W%02d" % (ano, semana)
    estados = _leer_estados()
    salida, vistos = [], set()
    for u in _cuentas():
        if u.get("estado") != "activo":
            continue
        usuario = str(u.get("usuario") or "").strip()
        correo = str(u.get("email") or "").strip().lower()
        if not usuario or not correo or correo in vistos:
            continue
        estado = reco.normalizar_estado(estados.get(usuario))
        if estado["activo"] is not True:
            continue                      # None (no preguntat) o False
        if not estado["correo_consentimiento"]:
            continue                      # opt-in sense correu: no
        if estado.get("ultimo_envio_semana") == etiqueta:
            continue                      # ja enviat aquesta setmana
        try:
            if ce.esta_en_baja(usuario):
                continue
        except Exception:
            continue                      # fail-closed
        vistos.add(correo)
        salida.append({"usuario": usuario, "email": correo,
                       "estado": estado})
    return salida


# ── Cicle setmanal ───────────────────────────────────────────────────
def ciclo(fecha=None, modo_prueba=False, enviar_fn=None, base=None):
    """Una ronda. Retorna sempre un resum honest.

    `enviar_fn(dest, asunto, cuerpo, idioma, base)` injectable per a
    proves; per defecte `correo_envio.enviar_a`. En mode prova no
    s'envia res ni es marca cap setmana.
    """
    if os.environ.get("LDS_RECO_PRUEBA") == "1":
        modo_prueba = True
    ano, semana, _lunes = reco.semana_iso(fecha)
    etiqueta = "%04d-W%02d" % (ano, semana)
    base = base or BASE_POR_DEFECTO
    if enviar_fn is None:
        import correo_envio as ce
        enviar_fn = ce.enviar_a
    dest = destinatarios(fecha)
    resumen = {"semana": etiqueta, "modo_prueba": bool(modo_prueba),
               "candidatos": len(dest), "enviados": 0, "fallidos": [],
               "preparados": []}
    if not dest:
        resumen["motivo"] = "ningun usuario con opt-in de correo"
        return resumen
    estados = _leer_estados()
    for d in dest:
        usuario, estado = d["usuario"], d["estado"]
        resultado, nuevo = reco.recomendacion_para_usuario(
            estado, fecha=fecha)
        if resultado.get("estado") != "ok" \
                or not resultado.get("recomendacion"):
            resumen["fallidos"].append(
                {"usuario": usuario,
                 "motivo": resultado.get("estado") or "sin recomendacion"})
            continue
        envio = reco.preparar_envio_correo(
            resultado, consentimiento=True,
            destinatario_confirmado=True, activado_global=True)
        if envio.get("estado") != "listo_para_enviar" \
                or not envio.get("cuerpo"):
            resumen["fallidos"].append(
                {"usuario": usuario, "motivo": "envio no listo"})
            continue
        if modo_prueba:
            resumen["preparados"].append(
                {"usuario": usuario,
                 "libro": resultado["recomendacion"]["titulo"],
                 "idioma": estado["idioma"],
                 "asunto": envio["asunto"]})
            continue
        r = enviar_fn([{"usuario": usuario, "email": d["email"]}],
                      envio["asunto"], envio["cuerpo"],
                      estado["idioma"], base)
        if r.get("enviados"):
            nuevo = reco.normalizar_estado(nuevo)
            nuevo["ultimo_envio_semana"] = etiqueta
            nuevo["ultimo_envio_ts"] = time.time()
            estados[usuario] = nuevo
            _guardar_estados(estados)
            resumen["enviados"] += 1
        else:
            # Sense confirmació no es marca la setmana: reintent després.
            resumen["fallidos"].append(
                {"usuario": usuario,
                 "motivo": r.get("motivo") or "sin confirmacion"})
    try:
        lds_auth._evento(
            "recomendacion_semanal_envio",
            "%s · %d candidatos · %d enviados%s"
            % (etiqueta, resumen["candidatos"], resumen["enviados"],
               " · prueba" if modo_prueba else ""))
    except Exception:
        pass
    return resumen


# ── Programació (dilluns 09:00 Barcelona, amb recuperació) ──────────
def _ahora_barcelona(ahora_utc=None):
    """Hora local de Barcelona sense tzdata (norma UE, com Novedades)."""
    import correo_novedades_auto as cna
    u = ahora_utc or datetime.datetime.now(datetime.timezone.utc)
    return cna._local_de_utc(u)


def toca(fecha_local=None):
    """True des del dilluns 09:00 fins a final de setmana ISO.

    La idempotència per setmana (`ultimo_envio_semana`) fa que la
    finestra ampla no reenviï: serveix de recuperació si el servidor
    estava apagat el dilluns al matí.
    """
    f = fecha_local or _ahora_barcelona()
    if f.weekday() == 0 and f.hour < HORA_ENVIO:
        return False
    return True


def _bucle():
    while True:
        time.sleep(TICK)
        try:
            if toca():
                ciclo()
        except Exception as e:              # noqa: BLE001
            try:
                lds_auth._evento("recomendacion_semanal_fallo",
                                 str(e)[:120])
            except Exception:
                pass


def arrancar():
    """Arranca el fil una sola vegada. Sense fils si LDS_SIN_HILOS=1."""
    if os.environ.get("LDS_SIN_HILOS") == "1":
        return False
    if getattr(arrancar, "_activo", False):
        return False
    arrancar._activo = True
    try:
        threading.Thread(target=_bucle, name="recomendacion-semanal",
                         daemon=True).start()
        return True
    except Exception:
        arrancar._activo = False
        return False
