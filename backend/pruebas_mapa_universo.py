#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Proves de la vista visual de l'univers (2026-12-23).

Llibre sintètic multi-capítol: mapa de relacions amb fletxes
etiquetades (explícita sòlida, inferida discontínua), arcs pas a pas,
cronologia, estructura, conflictes de l'assessor, temes només amb
evidència, llavors amb criteri declarat, semàfor d'escriptura amb
criteri, edicions de l'autor protegides de reanàlisis, estat buit
honest, i18n ca/es/en amb paritat, render real amb node i integració
Flask (sessió, aïllament, edició persistent). Tot local.
"""
import json
import os
import re
import subprocess
import sys
import tempfile

os.environ["LDS_DATOS"] = tempfile.mkdtemp(prefix="lds_mapa_")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRONT = os.path.join(RAIZ, "frontend")

import mapa_universo as mu  # noqa: E402

OK, FALLOS = [], []


def comprobar(nombre, condicion, detalle=""):
    (OK if condicion else FALLOS).append(nombre)
    print(("  ✓ " if condicion else "  ✗ ") + nombre +
          ("" if condicion else " — " + str(detalle)[:220]))


CAP1 = ("Andrea, de 19 años, llegó a Girona el 12 de mayo de 1998 cuando "
        "todavía era de noche. Andrea era alta y pelirroja, y llevaba una "
        "llave de latón en el bolsillo. Clara esperaba a Andrea en Girona "
        "porque Clara era la hermana de Andrea. Clara guardó la llave en "
        "una caja y Andrea miró la llave sin decir nada. Girona era una "
        "ciudad pequeña y silenciosa aquella mañana.\n\n***\n"
        "Por la tarde, Andrea volvió a Girona con Clara. Clara se rio y "
        "Andrea guardó la carta que Clara le había dado en Girona. Andrea "
        "leyó la carta dos veces y Clara esperó junto al río de Girona. "
        "La fecha 03/04/1998 quedó escrita en la carta de Clara para Andrea.")
CAP2 = ("Tres años después, Andrea tenía 22 años y vivía lejos de Girona. "
        "Andrea volvió a Girona con la llave en el bolsillo y buscó a "
        "Clara por todas partes. Clara ya no estaba en Girona, pero "
        "Andrea encontró la carta sobre la mesa. Andrea leyó la carta y "
        "lloró porque Clara se había marchado hacía dos meses.")
CAPS = [{"id": "c1", "titulo": "La llegada", "contenido": CAP1},
        {"id": "c2", "titulo": "El regreso", "contenido": CAP2}]

print("\n═ 1. Mapa des del llibre sintètic ═══════════════════════════")
mapa = mu.analizar_y_construir(CAPS)
nodos = {n["clave"]: n for n in mapa["nodos"]}
comprobar("no buit i amb fonts reals declarades",
          not mapa["vacio"] and "libro_completo" in mapa["fuentes"]
          and "asesor" in mapa["fuentes"], mapa["fuentes"])
comprobar("Andrea i Clara són personatges, Girona lloc",
          nodos.get("personaje:andrea", {}).get("tipo") == "personaje"
          and nodos.get("personaje:clara", {}).get("tipo") == "personaje"
          and nodos.get("lugar:girona", {}).get("tipo") == "lugar",
          list(nodos))
rel = mapa["aristas"][0] if mapa["aristas"] else {}
comprobar("relació explícita de germanes, etiquetada i verda",
          rel.get("etiqueta") == "hermana" and rel.get("certeza") == "explicita"
          and rel["semafor"]["nivel"] == "ok" and rel.get("pruebas"),
          rel)
comprobar("personatge inferit sense confirmar = taronja amb motiu",
          nodos["personaje:andrea"]["semafor"]["nivel"] == "alerta"
          and any(m["codigo"] == "inferida_sin_confirmar"
                  for m in nodos["personaje:andrea"]["semafor"]["motivos"]))
arco = [a for a in mapa["arcos"] if a["nombre"] == "Andrea"][0]
edades = [e for p in arco["pasos"] for e in p["edades"]]
comprobar("arc pas a pas amb edats explícites 19 → 22",
          edades == [19, 22] and len(arco["pasos"]) >= 2, arco["pasos"])
crono = {(c["nombre"], c["certeza"]) for c in mapa["cronologia"]}
comprobar("cronologia: data ISO explícita i numèrica dubtosa sense ISO",
          any(c["valor_normalizado"] == "1998-05-12"
              for c in mapa["cronologia"])
          and any(c["nombre"] == "03/04/1998" and c["certeza"] == "dudosa"
                  and not c["valor_normalizado"]
                  for c in mapa["cronologia"]), crono)
comprobar("estructura: 2 capítols amb escenes i personatges presents",
          len(mapa["estructura"]) == 2
          and all(e["escenas"] >= 1 for e in mapa["estructura"])
          and "Andrea" in mapa["estructura"][0]["personajes"],
          mapa["estructura"])
comprobar("sense conflictes inventats i sense temes sense evidència",
          mapa["conflictos"] == [] and mapa["temas"] == [],
          (mapa["conflictos"], mapa["temas"]))
criterios = {s["criterio"] for s in mapa["semillas"]}
comprobar("llavors candidates amb criteri declarat",
          "objeto_recurrente" in criterios
          and all(s["estado"] == "candidata" for s in mapa["semillas"]),
          criterios)

print("\n═ 2. Conflicte de l'assessor i tema amb evidència ═══════════")
caps_conf = [
    {"id": "1", "titulo": "Uno",
     "contenido": "Andrea, de 22 años, llegó a Girona con Clara. "
                  "Clara era la hermana de Andrea. Andrea guardó la llave "
                  "y Clara miró la llave en Girona. El amor y el amor "
                  "volvían: amor en cada carta, amor en cada mirada de "
                  "Andrea hacia Clara, y el amor les dolía mucho."},
    {"id": "2", "titulo": "Dos",
     "contenido": "Andrea, de 19 años, volvió a Girona. Clara esperaba "
                  "a Andrea en Girona y Clara sonrió a Andrea. Andrea "
                  "abrió la puerta con la llave y Clara guardó la llave. "
                  "El amor seguía allí, amor antiguo, amor que no se "
                  "apaga, amor de hermanas para siempre."},
]
m2 = mu.analizar_y_construir(caps_conf)
comprobar("conflicte crític d'edat amb proves i correcció",
          len(m2["conflictos"]) == 1
          and m2["conflictos"][0]["severidad"] == "critica"
          and m2["conflictos"][0]["pruebas"]
          and m2["conflictos"][0]["correccion"], m2["conflictos"])
andrea2 = [n for n in m2["nodos"] if n["nombre"] == "Andrea"][0]
clara2 = [n for n in m2["nodos"] if n["nombre"] == "Clara"][0]
comprobar("semàfor vermell només per a qui l'avís anomena",
          andrea2["semafor"]["nivel"] == "error"
          and clara2["semafor"]["nivel"] != "error",
          (andrea2["semafor"], clara2["semafor"]))
comprobar("tema «el amor» només amb mencions i evidència",
          m2["temas"] and m2["temas"][0]["menciones"] >= mu.MIN_MENCIONES_TEMA
          and m2["temas"][0]["pruebas"], m2["temas"])

print("\n═ 3. El manual mana i les edicions queden protegides ════════")
elementos = [
    {"id": "el_a", "tipo": "personaje", "nombre": "Andrea",
     "descripcion": "La protagonista.", "origen": "manual",
     "ficha": {"motivaciones": "Trobar la seva germana."}},
    {"id": "el_c", "tipo": "personaje", "nombre": "Clara",
     "descripcion": "", "origen": "manual", "ficha": {}},
    {"id": "el_m", "tipo": "personaje", "nombre": "Marc",
     "descripcion": "Encara no surt al text.", "origen": "manual",
     "ficha": {}},
]
relaciones = [{"id": "rl_1", "origen": "el_a", "destino": "el_c",
               "tipo": "germanes de sang", "nota": "Nucli del llibre."}]
m3 = mu.analizar_y_construir(CAPS, elementos=elementos,
                             relaciones=relaciones)
n3 = {n["clave"]: n for n in m3["nodos"]}
comprobar("element manual fusionat sense duplicar, fitxa conservada",
          n3["personaje:andrea"]["elemento_id"] == "el_a"
          and n3["personaje:andrea"]["ficha"].get("motivaciones")
          and n3["personaje:andrea"]["semafor"]["nivel"] == "ok",
          n3["personaje:andrea"])
comprobar("etiqueta de relació de l'autor mana sobre l'extreta",
          m3["aristas"][0]["etiqueta"] == "germanes de sang"
          and m3["aristas"][0]["certeza"] == "manual"
          and m3["aristas"][0]["certeza_extraida"] == "explicita",
          m3["aristas"][0])
comprobar("personatge només de fitxa: arc sense passos inventats",
          any(a["nombre"] == "Marc" and a["pasos"] == []
              for a in m3["arcos"]))
ediciones = {
    "personaje:clara": {"etiqueta": "Clara, la que marxa",
                        "nota": "No precipitar el seu retorn.",
                        "semafor": "error"},
    "objeto:carta": {"oculto": True},
}
semilla_clave = m3["semillas"][0]["clave"]
ediciones[semilla_clave] = {"semilla": "marcada"}
m4 = mu.analizar_y_construir(CAPS, elementos=elementos,
                             relaciones=relaciones, ediciones=ediciones)
n4 = {n["clave"]: n for n in m4["nodos"]}
comprobar("edicions aplicades: etiqueta, nota i semàfor manual",
          n4["personaje:clara"]["etiqueta"] == "Clara, la que marxa"
          and n4["personaje:clara"]["nota_autor"]
          and n4["personaje:clara"]["semafor"] ==
          {"nivel": "error", "motivos": [{"codigo": "manual_autor"}],
           "manual": True}, n4["personaje:clara"])
comprobar("capítols comptats des d'1 i arc amb l'edició de l'autor",
          [p["capitulo"] for p in arco["pasos"]] == [1, 2]
          and arco["primera_capitulo"] == 1
          and [a for a in m4["arcos"] if a["nombre"] == "Clara"][0]
          ["semafor"]["nivel"] == "error"
          and [a for a in m4["arcos"] if a["nombre"] == "Clara"][0]
          ["etiqueta"] == "Clara, la que marxa",
          arco["pasos"])
comprobar("ocult i llavor marcada respectats",
          n4["objeto:carta"]["oculto"]
          and m4["semillas"][0]["clave"] == semilla_clave
          and m4["semillas"][0]["estado"] == "marcada")
m5 = mu.analizar_y_construir(CAPS, elementos=elementos,
                             relaciones=relaciones, ediciones=ediciones)
comprobar("reanàlisi no trepitja les edicions de l'autor",
          {n["clave"]: n for n in m5["nodos"]}["personaje:clara"]["etiqueta"]
          == "Clara, la que marxa")
comprobar("edició no vàlida rebutjada amb motiu",
          mu.limpiar_edicion({"clave": "x", "semafor": "lila"})[1] is not None
          and mu.limpiar_edicion({"semafor": "ok"})[1] is not None
          and mu.limpiar_edicion({"clave": "x"})[1] is not None)

print("\n═ 4. Criteri del semàfor i estat buit honest ════════════════")
nivel, _ = mu.semafor_elemento(
    {"tipo": "personaje", "certeza": "dudosa", "confianza": 0.3,
     "origen": "local_extractivo", "ficha": {}, "descripcion": "x",
     "capitulos_presente": [1]}, [], 2)
comprobar("dubtós amb confiança baixa = vermell", nivel == "error")
nivel, _ = mu.semafor_elemento(
    {"tipo": "personaje", "certeza": "explicita", "confianza": 0.9,
     "origen": "local_extractivo",
     "ficha": {"motivaciones": "x"}, "descripcion": "x",
     "capitulos_presente": [1, 2]}, [], 2)
comprobar("explícit sense avisos = verd", nivel == "ok")
vacio = mu.construir_mapa()
comprobar("sense dades: buit honest, res inventat",
          vacio["vacio"] and vacio["nodos"] == [] and vacio["temas"] == []
          and vacio["semillas"] == [] and vacio["conflictos"] == [])

print("\n═ 5. i18n ca/es/en: paritat i camps ═════════════════════════")
dic = {}
for cod in ("ca", "es", "en"):
    with open(os.path.join(FRONT, "idiomas", cod + ".json"),
              encoding="utf-8") as f:
        dic[cod] = json.load(f)
claves = {c: [k for k in dic[c] if k.startswith("mapa_")
              or k == "esc_cat_mapa"] for c in dic}
comprobar("claus mapa_* presents i mateix ordre als tres idiomes",
          len(claves["ca"]) >= 100
          and claves["ca"] == claves["es"] == claves["en"],
          {c: len(v) for c, v in claves.items()})
comprobar("paritat total dels diccionaris",
          list(dic["ca"]) == list(dic["es"]) == list(dic["en"]))
mal = [k for k in claves["ca"]
       if not all(str(dic[c][k]).strip() for c in dic)
       or len({tuple(sorted(re.findall(r"\{(\w+)\}", dic[c][k])))
               for c in dic}) != 1]
comprobar("cap valor buit i camps {…} iguals", not mal, mal[:5])

print("\n═ 6. Render real amb node en ca/es/en ═══════════════════════")
with open("/tmp/mapa_sintetic.json", "w", encoding="utf-8") as f:
    json.dump(m4, f, ensure_ascii=False)
JS = r"""
const fs = require('fs');
const cod = process.argv[1];
const dict = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const mapa = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
global.window = { i18n: { t: (k, c) => {
  let s = dict[k] || k;
  if (c) s = s.replace(/\{(\w+)\}/g, (m, x) => (x in c ? c[x] : m));
  return s;
} } };
const S = require(process.argv[4]);
global.window.LDSemafor = S;
const M = require(process.argv[5]);
const html = M.render(mapa);
const vacio = M.render({ vacio: true, nodos: [], aristas: [] });
console.log(JSON.stringify({
  html, vacio,
  iconos: Object.keys(M.iconos).length,
  iconosDistintos: new Set(Object.values(M.iconos)).size,
  chip: M.chipSemafor({ nivel: 'error' })
}));
"""
for cod in ("ca", "es", "en"):
    r = subprocess.run(
        ["node", "-e", JS, cod,
         os.path.join(FRONT, "idiomas", cod + ".json"),
         "/tmp/mapa_sintetic.json",
         os.path.join(FRONT, "semafor.js"),
         os.path.join(FRONT, "mapa-universo.js")],
        capture_output=True, text=True)
    comprobar("%s: node executa mapa-universo.js" % cod,
              r.returncode == 0, r.stderr[:300])
    if r.returncode != 0:
        continue
    d = json.loads(r.stdout)
    h = d["html"]
    comprobar("%s: SVG amb fletxes, etiqueta i noms" % cod,
              'marker-end="url(#mapa-flecha)"' in h
              and "germanes de sang" in h and "Andrea" in h
              and "Clara, la que marxa" in h)
    comprobar("%s: semàfor d'escriptura amb icona + text" % cod,
              dic[cod]["mapa_sem_ok"] in h
              and dic[cod]["mapa_sem_alerta"] in h
              and dic[cod]["mapa_sem_error"] in h
              and 'data-semafor="error"' in d["chip"]
              and "<svg" in d["chip"])
    comprobar("%s: seccions senceres (arcs, cronologia, estructura, "
              "conflictes, temes, llavors)" % cod,
              all(dic[cod][k] in h for k in (
                  "mapa_arcos_titulo", "mapa_cronologia_titulo",
                  "mapa_estructura_titulo", "mapa_conflictos_titulo",
                  "mapa_temas_titulo", "mapa_semillas_titulo")))
    comprobar("%s: estat buit honest traduït" % cod,
              dic[cod]["mapa_vacio_titulo"] in d["vacio"]
              and "<svg" not in d["vacio"].split("mapa-vacio-grande")[1])
    comprobar("%s: icones pròpies diferents, sense emoji" % cod,
              d["iconos"] >= 12 and d["iconosDistintos"] == d["iconos"])

# Relació inferida: coaparició sense parentiu dit → línia discontínua.
caps_co = [
    {"id": "1", "titulo": "Uno",
     "contenido": "Andrea y Clara caminaban por Girona aquella mañana "
                  "tranquila y luminosa. Andrea sonreía y Clara reía "
                  "mientras Girona despertaba despacio. Clara llevaba "
                  "una carta en la mano y Andrea llevaba la llave en el "
                  "bolsillo. Andrea hablaba de la carta y Clara "
                  "escuchaba en silencio durante todo el camino largo."},
    {"id": "2", "titulo": "Dos",
     "contenido": "Andrea y Clara volvieron a Girona al caer la tarde "
                  "sobre la ciudad vieja. Clara hablaba y Andrea "
                  "escuchaba mientras Girona se llenaba de sombras. "
                  "Andrea guardó la llave y Clara guardó la carta antes "
                  "de la despedida. Clara sonrió y Andrea prometió "
                  "volver pronto a Girona con la carta leída."},
]
m_co = mu.analizar_y_construir(caps_co)
inferidas = [a for a in m_co["aristas"] if a["certeza"] == "inferida"]
comprobar("coaparició = relació inferida marcada, mai parentiu inventat",
          bool(inferidas) and all(a["es_coaparicion"] for a in inferidas),
          m_co["aristas"])
with open("/tmp/mapa_co.json", "w", encoding="utf-8") as f:
    json.dump(m_co, f, ensure_ascii=False)
r = subprocess.run(
    ["node", "-e", JS, "ca", os.path.join(FRONT, "idiomas", "ca.json"),
     "/tmp/mapa_co.json", os.path.join(FRONT, "semafor.js"),
     os.path.join(FRONT, "mapa-universo.js")],
    capture_output=True, text=True)
comprobar("inferida es dibuixa discontínua i etiquetada com a coaparició",
          r.returncode == 0
          and 'stroke-dasharray="6 5"' in json.loads(r.stdout)["html"]
          and "coapareixen" in json.loads(r.stdout)["html"],
          r.stderr[:200])

print("\n═ 7. Cablejat ══════════════════════════════════════════════")


def leer(*partes):
    with open(os.path.join(*partes), encoding="utf-8") as f:
        return f.read()


index = leer(FRONT, "index.html")
pos = {n: index.find(n) for n in
       ("i18n.js", "semafor.js", "mapa-universo.js", "escritor.js")}
comprobar("index carrega mapa-universo després de semafor i abans d'escritor",
          0 < pos["i18n.js"] < pos["semafor.js"] < pos["mapa-universo.js"]
          < pos["escritor.js"], pos)
escritor_js = leer(FRONT, "escritor.js")
comprobar("escritor: categoria mapa + vista + editor cablejats",
          "id: 'mapa'" in escritor_js and "vistaMapa" in escritor_js
          and "/mapa-universo/ediciones" in escritor_js
          and "data-mapa-semilla" in escritor_js)
app_py = leer(RAIZ, "backend", "app.py")
comprobar("app: rutes del mapa i estàtics permesos",
          "/mapa-universo" in app_py
          and app_py.count('"/mapa-universo.js"') >= 2
          and app_py.count('"/semafor.js"') >= 2)
css = leer(FRONT, "style.css")
comprobar("CSS del mapa present",
          all(c in css for c in (".mapa-svg", ".mapa-tarjeta",
                                 ".mapa-linea-tiempo", ".mapa-editor")))
js_mapa = leer(FRONT, "mapa-universo.js")
comprobar("sense emoji al mòdul del mapa (icona pròpia o tipografia)",
          not re.search(r"[\U0001F000-\U0001FAFF⛸⚽-⛿]", js_mapa))

print("\n═ 8. Integració Flask: sessió, aïllament, persistència ══════")
import app as app_mod  # noqa: E402
import auth as lds_auth  # noqa: E402
import escritor as lds_esc  # noqa: E402

app_mod.app.config["TESTING"] = True
pw = "Autenticacion1!"
lds_auth.crear_usuario("ana_mapa", pw, "free", email="ana.mapa@example.com")
lds_auth.crear_usuario("luis_mapa", pw, "free", email="luis.mapa@example.com")


def cliente(u):
    c = app_mod.app.test_client()
    r = c.post("/api/auth/login", json={"usuario": u, "contrasena": pw})
    assert r.status_code == 200, r.data
    return c


ana, luis, anon = cliente("ana_mapa"), cliente("luis_mapa"), \
    app_mod.app.test_client()
libro = ana.post("/api/escritor/libros",
                 json={"titulo": "Llibre mapa"}).get_json()["libro"]["id"]
base = "/api/escritor/libros/" + libro
for i, cap in enumerate(CAPS):
    reg, _ = lds_esc.crear_capitulo("ana_mapa", libro, cap["titulo"])
    lds_esc.editar_capitulo("ana_mapa", libro, reg["id"],
                            contenido=cap["contenido"])
r = anon.get(base + "/mapa-universo")
comprobar("sense sessió 401", r.status_code == 401)
r = luis.get(base + "/mapa-universo")
comprobar("llibre d'un altre 404", r.status_code == 404)
r = ana.get(base + "/mapa-universo")
d = r.get_json() or {}
comprobar("mapa per API amb nodes i relació explícita",
          r.status_code == 200 and d.get("ok")
          and d["mapa"]["resumen"]["personajes"] == 2
          and d["mapa"]["aristas"][0]["etiqueta"] == "hermana",
          str(d)[:220])
r = ana.post(base + "/mapa-universo/ediciones",
             json={"clave": "personaje:clara",
                   "etiqueta": "Clara, la que marxa", "semafor": "error"})
d = r.get_json() or {}
comprobar("edició de l'autor desada i aplicada",
          d.get("ok") and any(
              n["etiqueta"] == "Clara, la que marxa"
              and n["semafor"]["manual"]
              for n in d["mapa"]["nodos"]), str(d)[:220])
r = ana.get(base + "/mapa-universo")
d = r.get_json() or {}
comprobar("edició persistent en reobrir (reanàlisi no la trepitja)",
          any(n["etiqueta"] == "Clara, la que marxa"
              for n in d["mapa"]["nodos"]))
r = luis.post(base + "/mapa-universo/ediciones",
              json={"clave": "personaje:clara", "etiqueta": "Robada"})
comprobar("altre usuari no pot editar el mapa aliè",
          r.status_code == 404)
r = ana.post(base + "/mapa-universo/ediciones",
             json={"clave": "personaje:clara", "semafor": "lila"})
comprobar("semàfor no vàlid rebutjat", r.status_code == 400)
r = ana.get("/mapa-universo.js")
comprobar("mapa-universo.js se serveix (no 401/404)",
          r.status_code == 200 and b"LDMapaUniverso" in r.data)
r = ana.get("/semafor.js")
comprobar("semafor.js se serveix (no 401/404)",
          r.status_code == 200 and b"LDSemafor" in r.data)

print("\n%d passades, %d fallades" % (len(OK), len(FALLOS)))
if FALLOS:
    print("FALLADES:", FALLOS)
sys.exit(1 if FALLOS else 0)
