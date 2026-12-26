#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Proves del flux complet d'opt-in de recomanacions setmanals.

Mode prova sempre: cap correu real surt d'aquí (enviar_fn injectat).
Dades temporals a LDS_DATOS; res no toca les dades reals.
Execució: python3 backend/pruebas_recomendaciones_optin.py
"""
import datetime
import json
import os
import sys
import tempfile

TMP = tempfile.mkdtemp(prefix="lds-reco-optin-")
os.environ["LDS_DATOS"] = TMP
os.environ["LDS_SIN_HILOS"] = "1"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import recomendaciones as reco          # noqa: E402
import recomendaciones_envio as envio   # noqa: E402

N = [0]


def ok(cond, nombre):
    N[0] += 1
    if not cond:
        raise AssertionError("FALLA: " + nombre)
    print("  ok", nombre)


def desar(nom, dades):
    with open(os.path.join(TMP, nom), "w", encoding="utf-8") as f:
        json.dump(dades, f)


# Usuaris: apuntada, no preguntat, ha dit que no, opt-in sense correu,
# de baixa global, compte inactiva, sense correu.
desar("usuarios.json", {"usuarios": [
    {"usuario": "apuntada", "email": "a@exemple.cat", "estado": "activo"},
    {"usuario": "nopreguntat", "email": "b@exemple.cat", "estado": "activo"},
    {"usuario": "haditno", "email": "c@exemple.cat", "estado": "activo"},
    {"usuario": "senseconsent", "email": "d@exemple.cat", "estado": "activo"},
    {"usuario": "debaixa", "email": "e@exemple.cat", "estado": "activo"},
    {"usuario": "inactiva", "email": "f@exemple.cat", "estado": "suspendido"},
    {"usuario": "sensecorreu", "email": "", "estado": "activo"},
]})
estats = {
    "apuntada": reco.actualizar_preferencias(
        None, {"activo": True, "correo_consentimiento": True,
               "idioma": "ca"}),
    "haditno": reco.actualizar_preferencias(None, {"activo": False}),
    "senseconsent": reco.actualizar_preferencias(
        None, {"activo": True, "correo_consentimiento": False}),
    "debaixa": reco.actualizar_preferencias(
        None, {"activo": True, "correo_consentimiento": True}),
    "inactiva": reco.actualizar_preferencias(
        None, {"activo": True, "correo_consentimiento": True}),
    "sensecorreu": reco.actualizar_preferencias(
        None, {"activo": True, "correo_consentimiento": True}),
}
desar("recomendaciones_usuarios.json", estats)
desar("correo_bajas.json", {"debaixa": {"token": "x", "baja": True}})

FECHA = datetime.date(2026, 12, 21)      # dilluns
enviats = []


def fake_enviar(dest, asunto, cuerpo, idioma, base):
    enviats.append((dest, asunto, cuerpo, idioma))
    return {"enviados": 1, "fallidos": [], "omitidos": []}


# 1. Només l'apuntada és candidata.
dest = envio.destinatarios(FECHA)
ok([d["usuario"] for d in dest] == ["apuntada"],
   "nomes opt-in explicit complet es candidat")

# 2. Mode prova: prepara, no envia, no marca setmana.
r = envio.ciclo(FECHA, modo_prueba=True, enviar_fn=fake_enviar)
ok(r["candidatos"] == 1 and r["enviados"] == 0 and enviats == [],
   "mode prova no envia cap correu real")
ok(len(r["preparados"]) == 1 and r["preparados"][0]["idioma"] == "ca",
   "mode prova prepara llibre i idioma de l'apuntada")
est = json.load(open(os.path.join(TMP, "recomendaciones_usuarios.json")))
ok(not est["apuntada"].get("ultimo_envio_semana"),
   "mode prova no marca la setmana com a enviada")

# 3. Enviament (injectat): un correu, setmana marcada, idempotent.
r = envio.ciclo(FECHA, enviar_fn=fake_enviar)
ok(r["enviados"] == 1 and len(enviats) == 1, "un enviament confirmat")
ok(enviats[0][0][0]["email"] == "a@exemple.cat",
   "destinatari nomes l'apuntada")
ok("desactiva" in enviats[0][2].lower() or "baixa" in enviats[0][2].lower()
   or "no vols" in enviats[0][2].lower(),
   "el cos porta la baixa")
r2 = envio.ciclo(FECHA, enviar_fn=fake_enviar)
ok(r2["candidatos"] == 0 and len(enviats) == 1,
   "mateixa setmana no reenvia")

# 4. Setmana següent torna a tocar, amb llibre diferent.
r3 = envio.ciclo(FECHA + datetime.timedelta(days=7),
                 enviar_fn=fake_enviar)
ok(r3["enviados"] == 1 and len(enviats) == 2,
   "setmana seguent envia de nou")
ok(enviats[0][1] != enviats[1][1], "llibre diferent la setmana seguent")

# 5. Baixa des de l'app: apaga opt-in i consentiment, fora del cicle.
est = json.load(open(os.path.join(TMP, "recomendaciones_usuarios.json")))
est["apuntada"] = reco.actualizar_preferencias(
    est["apuntada"], {"activo": False, "correo_consentimiento": False})
desar("recomendaciones_usuarios.json", est)
ok(est["apuntada"]["activo"] is False
   and est["apuntada"]["correo_consentimiento"] is False,
   "baixa apaga opt-in i consentiment")
r4 = envio.ciclo(FECHA + datetime.timedelta(days=14),
                 enviar_fn=fake_enviar)
ok(r4["candidatos"] == 0 and len(enviats) == 2,
   "despres de la baixa, cap correu")

# 6. Sense confirmació (SMTP absent) no es marca la setmana.
est["apuntada"] = reco.actualizar_preferencias(
    est["apuntada"], {"activo": True, "correo_consentimiento": True})
desar("recomendaciones_usuarios.json", est)


def fake_sense_smtp(dest, asunto, cuerpo, idioma, base):
    return {"enviados": 0, "fallidos": [], "omitidos": [],
            "motivo": "SMTP no configurado"}


r5 = envio.ciclo(FECHA + datetime.timedelta(days=14),
                 enviar_fn=fake_sense_smtp)
ok(r5["enviados"] == 0 and r5["fallidos"], "sense SMTP, resum honest")
est = json.load(open(os.path.join(TMP, "recomendaciones_usuarios.json")))
ok(est["apuntada"].get("ultimo_envio_semana") != r5["semana"],
   "sense confirmacio no es marca la setmana")

# 7. Programació: dilluns abans de les 9 no, dilluns 9 sí, dimecres sí.
ok(envio.toca(datetime.datetime(2026, 12, 21, 8, 59)) is False,
   "dilluns abans de les 9 no toca")
ok(envio.toca(datetime.datetime(2026, 12, 21, 9, 0)) is True,
   "dilluns a les 9 toca")
ok(envio.toca(datetime.datetime(2026, 12, 23, 12, 0)) is True,
   "recuperacio entre setmana")

print("pruebas_recomendaciones_optin: %d/%d" % (N[0], N[0]))
