#!/usr/bin/env python3
"""Proves de les recomanacions setmanals (local, sense xarxa, res s'envia).

Es verifica: catàleg vàlid (domini públic, ganxo ca/es/en, sense cites),
determinisme setmanal (mateixa setmana ISO = mateix llibre, dies
diferents de la mateixa setmana inclosos), rotació sense repetició fins
a exhaurir el catàleg (amb i sense historial), perfil que filtra per
gènere/tema/idioma original, opt-in/opt-out, recomanació en ca/es/en i
contracte d'enviament que no envia res.
"""
import json
import os
import sys
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import recomendaciones as rec  # noqa: E402

OK, FALLOS = [], []


def comprobar(nombre, condicion, detalle=""):
    if condicion:
        OK.append(nombre)
        print("  ✓ %s" % nombre)
    else:
        FALLOS.append((nombre, detalle))
        print("  ✗ %s%s" % (nombre, " — " + detalle if detalle else ""))


def lunes_desde(inicio, semanas):
    return [inicio + timedelta(weeks=i) for i in range(semanas)]


print("== Catàleg ==")
errores = rec.validar_catalogo()
comprobar("catàleg vàlid", not errores, "; ".join(errores))
catalogo = rec.catalogo()
comprobar("almenys 18 llibres", len(catalogo) >= 18, str(len(catalogo)))
for idioma in ("ca", "es", "en"):
    n = sum(1 for l in catalogo if l["idioma_original"] == idioma)
    comprobar("llibres en %s (>=5)" % idioma, n >= 5, str(n))
comprobar("tots domini públic amb on cercar-los",
          all(l["fuente_legal"]["tipo"] == "dominio_publico"
              and l["fuente_legal"]["donde_buscar"]
              and l["fuente_legal"]["enlace"] is None
              for l in catalogo))
comprobar("cap text complet, només metadades i ganxo",
          all(set(l) == {"id", "titulo", "autor", "idioma_original",
                         "ano_publicacion", "generos", "temas",
                         "extension_aprox", "fuente_legal", "gancho"}
              for l in catalogo))
comprobar("extensió marcada com a aproximada",
          all(l["extension_aprox"]["aproximada"] for l in catalogo))
# La còpia no toca l'original.
catalogo[0]["titulo"] = "TOCAT"
comprobar("catalogo() retorna còpia", rec.CATALOGO[0]["titulo"] != "TOCAT")

print("== Determinisme setmanal ==")
# 2026-12-21 és dilluns; tota la setmana ISO ha de donar el mateix.
semana = [date(2026, 12, 21) + timedelta(days=i) for i in range(7)]
ids = {rec.recomendacion_semanal(fecha=d)["recomendacion"]["id"]
       for d in semana}
comprobar("mateixa setmana ISO, mateix llibre (7 dies)", len(ids) == 1,
          str(ids))
a = rec.recomendacion_semanal(fecha="2026-12-23", perfil={"idioma": "es"})
b = rec.recomendacion_semanal(fecha="2026-12-23", perfil={"idioma": "es"})
comprobar("mateixa entrada, mateixa sortida sencera", a == b)
comprobar("etiqueta de setmana ISO correcta",
          a["semana"]["etiqueta"] == "2026-W52", a["semana"]["etiqueta"])
comprobar("resultat serialitzable en JSON",
          bool(json.dumps(a, ensure_ascii=False)))
comprobar("sense cites inventades (cita sempre None)",
          a["recomendacion"]["cita"] is None
          and bool(a["recomendacion"]["nota_citas"]))

print("== Rotació sense repetició ==")
n = len(rec.CATALOGO)
# Sense historial: dins d'un bloc de cicle alineat no es repeteix res i
# mai no hi ha el mateix llibre dues setmanes seguides (ni creuant de
# cicle). La garantia completa fins a exhaurir és amb historial (sota).
inicio_bloque = date(2027, 1, 4)
while (inicio_bloque.toordinal() // 7) % n != 0:
    inicio_bloque += timedelta(weeks=1)
secuencia = [rec.recomendacion_semanal(fecha=d)["recomendacion"]["id"]
             for d in lunes_desde(inicio_bloque, n)]
comprobar("sense historial: bloc de cicle de %d setmanes sense repetir"
          % n, len(set(secuencia)) == n, str(secuencia))
larga = [rec.recomendacion_semanal(fecha=d)["recomendacion"]["id"]
         for d in lunes_desde(date(2027, 1, 4), 3 * n)]
comprobar("sense historial: mai el mateix llibre dues setmanes seguides",
          all(a != b for a, b in zip(larga, larga[1:])))
# Amb historial encadenat: igual, i el cicle nou no repeteix l'últim.
historial, vistos, nuevo_ciclo_en = None, [], None
for i, d in enumerate(lunes_desde(date(2027, 1, 4), n + 1)):
    r = rec.recomendacion_semanal(fecha=d, historial=historial)
    if r["nuevo_ciclo"]:
        nuevo_ciclo_en = i
    vistos.append(r["recomendacion"]["id"])
    historial = r["historial"]
comprobar("amb historial: %d setmanes sense repetir" % n,
          len(set(vistos[:n])) == n, str(vistos))
comprobar("cicle nou només en exhaurir el catàleg",
          nuevo_ciclo_en == n, str(nuevo_ciclo_en))
comprobar("el cicle nou no repeteix l'últim llibre",
          vistos[n] != vistos[n - 1])
comprobar("historial serialitzable i amb la setmana",
          bool(json.dumps(historial)) and "ultima_semana" in historial)
# Historial com a llista simple d'ids també funciona i s'esquiva.
todos_menos_uno = [l["id"] for l in rec.CATALOGO][:-1]
r = rec.recomendacion_semanal(fecha="2027-01-04",
                              historial=todos_menos_uno)
comprobar("historial parcial: tria l'únic no vist",
          r["recomendacion"]["id"] == rec.CATALOGO[-1]["id"],
          r["recomendacion"]["id"])

print("== Perfil de gustos ==")
terror = rec.filtrar_catalogo({"generos": ["terror"]})
comprobar("filtra per gènere (terror)",
          terror and all("terror" in l["generos"] for l in terror),
          str([l["id"] for l in terror]))
# El nom del gènere/tema en qualsevol idioma val.
terror_ca = rec.filtrar_catalogo({"generes": ["terror"]})
poesia_en = rec.filtrar_catalogo({"genres": ["poetry"]})
comprobar("gènere acceptat en ca/en",
          [l["id"] for l in terror] == [l["id"] for l in terror_ca]
          and poesia_en
          and all("poesia" in l["generos"] for l in poesia_en))
amor = rec.filtrar_catalogo({"temas": ["amor"]})
comprobar("filtra per tema (amor)",
          amor and all("amor" in l["temas"] for l in amor))
solo_ca = rec.filtrar_catalogo({"idiomas": ["ca"]})
comprobar("filtra per idioma original (ca)",
          solo_ca and all(l["idioma_original"] == "ca" for l in solo_ca))
combo = rec.recomendacion_semanal(
    fecha="2027-01-04",
    perfil={"generos": ["terror"], "idiomas": ["en"], "idioma": "ca"})
comprobar("perfil combinat: terror en anglès, recomanat en català",
          combo["estado"] == "ok"
          and combo["recomendacion"]["idioma_original"] == "en"
          and combo["recomendacion"]["idioma_recomendacion"] == "ca")
# Rotació dins el filtre: sense repetir fins a exhaurir-lo.
perfil_terror = {"generos": ["terror"]}
vistos_terror, historial = [], None
for d in lunes_desde(date(2027, 1, 4), len(terror)):
    r = rec.recomendacion_semanal(fecha=d, perfil=perfil_terror,
                                  historial=historial)
    vistos_terror.append(r["recomendacion"]["id"])
    historial = r["historial"]
comprobar("rotació sense repetir dins el filtre",
          len(set(vistos_terror)) == len(terror), str(vistos_terror))
# Sense resultats: es diu, no s'inventa un llibre fora del perfil.
vacio = rec.recomendacion_semanal(
    fecha="2027-01-04",
    perfil={"generos": ["poesia"], "idiomas": ["en"],
            "temas": ["dinero"]})
comprobar("filtre sense resultats: estado sin_resultados",
          vacio["estado"] == "sin_resultados"
          and vacio["recomendacion"] is None)
# El no reconegut s'avisa i no filtra en silenci.
raro = rec.recomendacion_semanal(fecha="2027-01-04",
                                 perfil={"generos": ["western-espacial"]})
comprobar("gènere no reconegut: avís, no filtre silenciós",
          raro["estado"] == "ok" and bool(raro["avisos"]))

print("== Opt-in / opt-out ==")
fuera = rec.recomendacion_semanal(fecha="2027-01-04",
                                  perfil={"opt_out": True})
comprobar("opt-out: sense recomanació",
          fuera["estado"] == "opt_out" and fuera["recomendacion"] is None)
fuera2 = rec.recomendacion_semanal(fecha="2027-01-04",
                                   perfil={"activo": False})
comprobar("activo=False equival a opt-out", fuera2["estado"] == "opt_out")
dentro = rec.recomendacion_semanal(fecha="2027-01-04",
                                   perfil={"opt_in": True})
comprobar("opt-in: amb recomanació", dentro["estado"] == "ok")

print("== Idiomes de la recomanació ==")
# Mateix llibre, ganxo i etiquetes en cada idioma.
libro = rec.CATALOGO[0]
textos = {}
for idioma in ("ca", "es", "en"):
    r = rec.construir_recomendacion(libro, idioma, "2027-01-04")
    textos[idioma] = r["gancho"]["por_que_captiva"]
    comprobar("ganxo complet en %s" % idioma,
              all(r["gancho"][c] for c in
                  ("por_que_captiva", "tema", "recurso_o_idea_clave",
                   "pregunta_para_pensar")))
comprobar("el ganxo canvia amb l'idioma",
          len(set(textos.values())) == 3)
try:
    rec.recomendacion_semanal(fecha="2027-01-04", idioma="fr")
    comprobar("idioma no suportat: error explícit", False)
except ValueError:
    comprobar("idioma no suportat: error explícit", True)

print("== Contracte d'enviament (no s'envia res) ==")
for canal in ("correo", "notificacion"):
    envio = rec.preparar_envio(dentro, canal=canal)
    comprobar("preparat per %s, no enviat, sense destinatari" % canal,
              envio["estado"] == "no_enviado"
              and envio["destinatario"] is None
              and envio["requiere_decision_albert"] is True
              and dentro["recomendacion"]["titulo"] in envio["cuerpo"])
envio_fuera = rec.preparar_envio(fuera, canal="correo")
comprobar("opt-out: cap cos preparat",
          envio_fuera["estado"] == "no_enviado"
          and envio_fuera["cuerpo"] is None
          and envio_fuera["motivo"] == "opt_out")
try:
    rec.preparar_envio(dentro, canal="paloma")
    comprobar("canal desconegut: error explícit", False)
except ValueError:
    comprobar("canal desconegut: error explícit", True)
# Cap import de xarxa/correu al mòdul: l'enviament és només contracte.
fuente = open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "recomendaciones.py"), encoding="utf-8").read()
comprobar("sense imports de xarxa ni correu",
          not any(m in fuente for m in
                  ("import smtplib", "import socket", "urllib",
                   "import requests", "http.client")))

print()
print("OK: %d  FALLOS: %d" % (len(OK), len(FALLOS)))
for nombre, detalle in FALLOS:
    print("  ✗ %s — %s" % (nombre, detalle))
sys.exit(1 if FALLOS else 0)
