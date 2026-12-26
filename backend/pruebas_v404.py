#!/usr/bin/env python3
"""Pruebas v4.0.4: manual idioma, corrección rápida/cache, traducción trozos."""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
fallos = []
def ok(nombre, cond, detalle=""):
    print(("  ✓ " if cond else "  ✗ ") + nombre + ("" if cond else " " + str(detalle)))
    if not cond: fallos.append(nombre)

html = open(os.path.join(BASE, "frontend/manual/index.html"), encoding="utf-8").read()
ok("manual lee ls_idioma de la app", "ls_idioma" in html)
ok("manual acepta ?idioma=", 'q.get("idioma")' in html)
ok("figuras por idioma (data-fig)", "data-fig" in html)
for fig in ("esquema-flujo", "esquema-interfaz", "esquema-login",
            "esquema-roles", "esquema-lectura", "esquema-paleta",
            "captura-pendiente"):
    for lang in ("ca", "en"):
        ruta = os.path.join(BASE, "frontend/manual/img", f"{fig}-{lang}.svg")
        ok(f"figura {fig}-{lang}.svg existe", os.path.exists(ruta))
ca = open(os.path.join(BASE, "frontend/manual/img/esquema-flujo-ca.svg"), encoding="utf-8").read()
ok("figura ca en catalán", "Preparar anàlisi" in ca and "Preparar análisis" not in ca)

import correccion as c
c._LEXICO["es"] = {w: 4.0 for w in "pan huevos leche fruta quiero alumnos llegaron tarde".split()}
c._LISTO.add("es")
ok("enumeración sigue detectándose",
   any(e["regla"] == "enumeracion" for e in c.puntuacion("Quiero pan huevos leche y fruta.")))
ok("coma ilegal sigue detectándose",
   any(e["regla"] == "coma_ilegal_sujeto" for e in c.puntuacion("Los alumnos, llegaron tarde.")))
texto = "Quiero pan huevos leche y fruta. " * 50
t0 = time.time(); r1 = c.revisar(texto, "es", modos=("puntuacion",)); t1 = time.time() - t0
t0 = time.time(); r2 = c.revisar(texto, "es", modos=("puntuacion",)); t2 = time.time() - t0
ok("revisar puntuación encuentra errores", len(r1["errores"]) > 0)
ok("segunda revisión sale de caché", t2 < max(0.05, t1 / 3), f"{t1:.3f}s -> {t2:.3f}s")
ok("caché devuelve copia (no muta)", r1["errores"] is not r2["errores"])

# Traducción por trozos con motor simulado: progreso, reintento y caché
import traductor as tr
llamadas = {"n": 0}
def falso_llm(mensajes, timeout=300):
    llamadas["n"] += 1
    assert timeout <= 55, timeout
    if llamadas["n"] == 2:
        return None, "fallo transitorio simulado"
    return {"traduccion": "TRADUCIDO", "expresiones": [], "notas": []}, None
tr.llm_disponible = lambda: True
tr._llamar_llm = falso_llm
tr._CACHE_TROZOS.clear()
progreso = []
doc = "\n".join("Párrafo %d con texto suficiente para llenar el trozo. " % i * 8 for i in range(60))
r, motivo = tr.traducir_llm(doc, "es", "ca", progreso=lambda h, t, p="": progreso.append((h, t)))
ok("traducción trozos completa pese a fallo transitorio", r is not None, motivo)
ok("progreso llega al total", progreso and progreso[-1][0] == progreso[-1][1] and progreso[-1][1] > 1, progreso[-3:])
n_antes = llamadas["n"]
r2, _ = tr.traducir_llm(doc, "es", "ca")
ok("reintento reusa trozos en caché (0 llamadas)", llamadas["n"] == n_antes)

# Detección: castellano largo NO es latín; latín de verdad sí
es_largo = ("El calor de las cosas por empezar. No era una metáfora poética ni un recurso "
  "literario barato: el amor no sigue las reglas que nos han enseñado, donde el deseo se "
  "desnuda sin pudor. Ella tiene una casa porque viene de lejos y aunque pone la mesa, "
  "nadie dice que sea latín. Los personajes que habitan estas páginas no son héroes ni "
  "villanos, son personas que se enfrentan a sus propios límites cada día. ") * 40
ok("castellano largo se detecta es (no la)", tr.detectar_idioma(es_largo) == "es",
   tr.detectar_idioma(es_largo))
la = ("Gallia est omnis divisa in partes tres, quarum unam incolunt Belgae, aliam "
      "Aquitani, tertiam qui ipsorum lingua Celtae, nostra Galli appellantur. "
      "Hi omnes lingua, institutis, legibus inter se differunt.")
ok("latín de verdad se detecta la", tr.detectar_idioma(la) == "la", tr.detectar_idioma(la))
ok_par, motivo_par = tr.validar_par("la", "ca", "gratuito")
ok("validación previa la→ca gratuito falla al instante", not ok_par and bool(motivo_par), motivo_par)
ok_par2, _ = tr.validar_par("es", "ca", "gratuito")
ok("validación previa es→ca gratuito ok", ok_par2)

print("\n%d fallos" % len(fallos))
sys.exit(1 if fallos else 0)

