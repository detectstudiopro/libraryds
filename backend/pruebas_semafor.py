#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Proves del semàfor visual de LibraryDS (2026-12-23).

Verd = correcte, taronja = alerta/revisar, vermell = malament.
Comprova, sense servidor:
  1. Claus sem_* en ca/es/en: paritat exacta, mateix ordre, sense
     buits i amb els mateixos {camps}.
  2. Render real de frontend/semafor.js (node) en els tres idiomes:
     cada badge porta icona pròpia SVG + etiqueta traduïda + classe
     del nivell (mai només color), i la llegenda surt sencera.
  3. Criteris de nivell: confiança, severitat de l'assessor,
     gravetat, recompte de correcció, puntuació i estat de funció.
  4. Contrast WCAG del text i de la vora de cada nivell (style.css
     i manual, que duplica els colors).
  5. Cablejat: index.html carrega semafor.js abans de script.js i
     escritor.js i té la llegenda; script.js/escritor.js fan servir
     el badge als resultats; el manual explica el semàfor en ca/es/en.

Ús:  python3 backend/pruebas_semafor.py
"""
import json
import os
import re
import subprocess
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRONT = os.path.join(RAIZ, "frontend")

PASADAS = 0
FALLIDAS = []


def ok(nombre, cond, detalle=""):
    global PASADAS
    if cond:
        PASADAS += 1
        print("  ✓ %s" % nombre)
    else:
        FALLIDAS.append(nombre)
        print("  ✗ %s — %s" % (nombre, detalle))


def leer(*partes):
    with open(os.path.join(*partes), encoding="utf-8") as f:
        return f.read()


def cargar(cod):
    return json.loads(leer(FRONT, "idiomas", cod + ".json"))


print("\n═ 1. Claus sem_* (ca/es/en) ═════════════════════════════════")
dic = {c: cargar(c) for c in ("ca", "es", "en")}
sem = {c: [k for k in dic[c] if k.startswith("sem_")] for c in dic}
ok("hi ha claus sem_*", len(sem["ca"]) >= 15, str(sem["ca"]))
ok("mateixes claus i mateix ordre als tres idiomes",
   sem["ca"] == sem["es"] == sem["en"],
   "%s / %s / %s" % (sem["ca"], sem["es"], sem["en"]))
ok("paritat total dels diccionaris (claus i ordre)",
   list(dic["ca"]) == list(dic["es"]) == list(dic["en"]))
for cod in ("ca", "es", "en"):
    ok("%s: cap valor sem_* buit" % cod,
       all(str(dic[cod][k]).strip() for k in sem[cod]))
    ok("%s: etiquetes dels tres nivells diferents" % cod,
       len({dic[cod]["sem_ok"], dic[cod]["sem_alerta"],
            dic[cod]["sem_error"]}) == 3)
for k in sem["ca"]:
    camps = {c: sorted(re.findall(r"\{(\w+)\}", dic[c][k])) for c in dic}
    ok("camps {…} iguals a %s" % k,
       camps["ca"] == camps["es"] == camps["en"], str(camps))

print("\n═ 2. Render en ca/es/en (node, semafor.js real) ════════════")
JS = r"""
const fs = require('fs');
const cod = process.argv[1];
const dict = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
global.window = { i18n: { t: (k, c) => {
  let s = dict[k] || k;
  if (c) s = s.replace(/\{(\w+)\}/g, (m, x) => (x in c ? c[x] : m));
  return s;
} } };
const S = require(process.argv[3]);
const out = {
  ok: S.badge('ok'), alerta: S.badge('alerta', '3'),
  error: S.badge('error'), desconocido: S.badge('inventado'),
  leyenda: S.leyenda(),
  conf: [0.92, 0.7, 0.69, 0.45, 0.44, 82, null].map(v => S.nivelConfianza(v)),
  confDudoso: S.nivelConfianza(0.9, true),
  sev: ['critica', 'moderada', 'menor'].map(S.nivelSeveridad),
  grav: ['alta', 'media', 'baja'].map(S.nivelGravedad),
  conteo: [[0,0],[0,2],[3,2]].map(a => S.nivelConteo(a[0], a[1])),
  punt: [9, 7, 6.9, 5, 4.9].map(S.nivelPuntuacion),
  func: [true, 'activo', false, 'error'].map(S.nivelFuncion),
  iconos: Object.values(S.iconos).map(i => i.includes('<svg')),
  iconosDistintos: new Set(Object.values(S.iconos)).size
};
console.log(JSON.stringify(out));
"""
for cod in ("ca", "es", "en"):
    r = subprocess.run(
        ["node", "-e", JS, cod,
         os.path.join(FRONT, "idiomas", cod + ".json"),
         os.path.join(FRONT, "semafor.js")],
        capture_output=True, text=True)
    ok("%s: node executa semafor.js" % cod, r.returncode == 0, r.stderr[:300])
    if r.returncode != 0:
        continue
    d = json.loads(r.stdout)
    for nivel in ("ok", "alerta", "error"):
        html = d[nivel]
        ok("%s/%s: classe + icona SVG + etiqueta «%s»" % (
            cod, nivel, dic[cod]["sem_" + nivel]),
           ("lds-sem--" + nivel) in html and "<svg" in html
           and dic[cod]["sem_" + nivel] in html
           and 'aria-label="' in html, html[:200])
    ok("%s: nivell desconegut cau a alerta (mai verd)" % cod,
       "lds-sem--alerta" in d["desconocido"])
    ok("%s: llegenda amb títol, 3 badges i 3 descripcions" % cod,
       dic[cod]["sem_titulo"] in d["leyenda"]
       and d["leyenda"].count("lds-sem--") == 3
       and all(dic[cod]["sem_%s_desc" % n] in d["leyenda"]
               for n in ("ok", "alerta", "error")))
    if cod == "ca":
        ok("confiança: ≥70 verd, 45–69 taronja, <45 vermell, % i nul",
           d["conf"] == ["ok", "ok", "alerta", "alerta", "error",
                         "ok", "alerta"], str(d["conf"]))
        ok("confiança dubtosa mai verda", d["confDudoso"] == "alerta")
        ok("severitat assessor: crítica vermell, resta taronja",
           d["sev"] == ["error", "alerta", "alerta"], str(d["sev"]))
        ok("gravetat: alta vermell, resta taronja",
           d["grav"] == ["error", "alerta", "alerta"], str(d["grav"]))
        ok("recompte correcció: 0 verd, suggeriments taronja, errors vermell",
           d["conteo"] == ["ok", "alerta", "error"], str(d["conteo"]))
        ok("puntuació 0–10: ≥7 verd, 5–6,9 taronja, <5 vermell",
           d["punt"] == ["ok", "ok", "alerta", "alerta", "error"],
           str(d["punt"]))
        ok("estat de funció: actiu verd, desactivat taronja, fallada vermell",
           d["func"] == ["ok", "ok", "alerta", "error"], str(d["func"]))
        ok("tres icones pròpies SVG, totes diferents",
           d["iconos"] == [True, True, True] and d["iconosDistintos"] == 3)
        # Acabat editorial professional (correcció d'Albert 23/12):
        # línia fina 1,6 sobre graella de 24 i llum suau, res de traç
        # gruixut infantil.
        sem_js = leer(FRONT, "semafor.js")
        ok("icones: línia fina 1,6 i ompliment de llum suau",
           sem_js.count('stroke-width="1.6"') == 3
           and "fill-opacity" in sem_js
           and 'stroke-width="2.4"' not in sem_js)

print("\n═ 3. Contrast WCAG ═════════════════════════════════════════")


def luminancia(hexcolor):
    rgb = [int(hexcolor[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    rgb = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
           for c in rgb]
    return 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]


def contraste(a, b):
    la, lb = luminancia(a), luminancia(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


css = leer(FRONT, "style.css")
manual = leer(FRONT, "manual", "index.html")
for nivel in ("ok", "alerta", "error"):
    vars_ = {}
    for parte in ("fondo", "texto", "borde"):
        m = re.search(r"--sem-%s-%s:\s*(#[0-9a-f]{6})" % (nivel, parte), css)
        vars_[parte] = m.group(1) if m else None
    ok("%s: variables de color definides" % nivel, all(vars_.values()),
       str(vars_))
    if all(vars_.values()):
        c_texto = contraste(vars_["texto"], vars_["fondo"])
        c_borde = contraste(vars_["borde"], vars_["fondo"])
        ok("%s: text/fons %.2f:1 ≥ 4,5:1" % (nivel, c_texto), c_texto >= 4.5)
        ok("%s: vora/fons %.2f:1 ≥ 3:1" % (nivel, c_borde), c_borde >= 3.0)
        ok("%s: el manual duplica els mateixos colors" % nivel,
           all(v in manual for v in vars_.values()))

print("\n═ 4. Cablejat a les pantalles ══════════════════════════════")
index = leer(FRONT, "index.html")
ok("index: llegenda del semàfor present",
   'id="lds-semafor-leyenda"' in index)
pos = {n: index.find(n) for n in
       ("i18n.js", "semafor.js", "script.js", "escritor.js")}
ok("index: semafor.js després d'i18n.js i abans de script/escritor",
   0 < pos["i18n.js"] < pos["semafor.js"] < pos["script.js"]
   and pos["semafor.js"] < pos["escritor.js"], str(pos))

script = leer(FRONT, "script.js")
for nom, marca in [
        ("correcció (recompte)", "nivelConteo"),
        ("checklist editorial", "semBadge(c.estado ? 'alerta' : 'ok')"),
        ("indicadors/diagnòstic", "nivelPuntuacion"),
        ("confiança IA i idioma", "nivelConfianza"),
        ("progrés en curs", "sem_en_curso"),
        ("estat de funcions/proveïdors", "nivelFuncion")]:
    ok("script.js: semàfor a %s" % nom, marca in script, marca)
ok("script.js: ja no hi ha punt de color sol (■) als proveïdors",
   "punto.textContent = '■'" not in script)

escritor = leer(FRONT, "escritor.js")
for nom, marca in [
        ("assessor per severitat", "nivelSeveridad"),
        ("gènere/confiança", "nitGenero"),
        ("sense avisos = verd", "sem_sin_avisos"),
        ("propostes amb confiança", "nivelConfianza', p.confianza"),
        ("continuïtat", "esc_continuidad_ok"),
        ("qualitat per gravetat", "nivelGravedad"),
        ("estat guardat/error", "sem(nivel, texto)")]:
    ok("escritor.js: semàfor a %s" % nom, marca in escritor, marca)

print("\n═ 5. Manual (ca/es/en) ═════════════════════════════════════")
dicm = leer(FRONT, "manual", "dic_manual.js")
claves_manual = ["cap_semafor_titulo", "cap_semafor_intro",
                 "cap_semafor_ok", "cap_semafor_ok_desc",
                 "cap_semafor_alerta", "cap_semafor_alerta_desc",
                 "cap_semafor_error", "cap_semafor_error_desc"]
for k in claves_manual:
    ok("manual: %s als tres idiomes i a l'HTML" % k,
       dicm.count(k + ":") == 3 and ('data-mk="%s"' % k) in manual,
       "dic=%d html=%s" % (dicm.count(k + ":"),
                           ('data-mk="%s"' % k) in manual))
ok("manual: els tres badges amb icona pròpia",
   all(('lds-sem--%s' % n) in manual for n in ("ok", "alerta", "error"))
   and manual.count("<svg") >= 3)
# Les icones del manual són EXACTAMENT les de semafor.js (no una
# còpia antiga): es comparen els tres SVG sencers.
import subprocess as _sp
_iconos = json.loads(_sp.check_output(
    ["node", "-e",
     "const s=require(process.argv[1]);"
     "console.log(JSON.stringify(s.iconos))",
     os.path.join(FRONT, "semafor.js")], text=True))
ok("manual: icones idèntiques a les de semafor.js",
   all(_iconos[n] in manual for n in ("ok", "alerta", "error")))

print("\n═ Resultat: %d passades, %d fallades ═══════════════════════"
      % (PASADAS, len(FALLIDAS)))
if FALLIDAS:
    print("Fallades:", "; ".join(FALLIDAS))
    sys.exit(1)
