#!/usr/bin/env python3
"""Calidad del manuscrito de Escritor (v3.19.0).

Comprueba:

  1. Cada detector sobre textos controlados (cliché, frase vacía, repetición
     cercana, descriptores apilados, ritmo artificial, exclamaciones, «dijo»
     repetido, adverbios en cadena, salto de tono).
  2. Un manuscrito bien escrito **no** genera hallazgos (sin falsos positivos).
  3. Los tres idiomas (es/ca/en).
  4. Integración real por la ruta `/api/escritor/libros/<id>/calidad`, con
     descarte de hallazgos y aplicación de sugerencias.
  5. La aplicación de una sugerencia **guarda versión antes** y rechaza un
     fragmento que ya no está en el capítulo.
  6. Aislamiento: el libro de otra cuenta → 404.
  7. Coste 0: no se llama a ningún proveedor (análisis LOCAL).
"""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

OK, FALLO = [], []
import aislar_datos                                   # noqa: E402
aislar_datos.aislar("lds_calm_")
os.environ.setdefault("LDS_IA_EDITORIAL", "0")
os.environ.setdefault("LDS_IA_LITERARIA", "0")

import calidad_manuscrito as CM                                # noqa: E402
import auth as lds_auth                                        # noqa: E402
import app as A                                                # noqa: E402


def ok(nombre, cond, detalle=""):
    (OK if cond else FALLO).append(nombre)
    print("  %s %s%s" % ("✔" if cond else "✗", nombre,
                         (" — " + detalle) if detalle else ""))


def seccion(t):
    print("\n" + "─" * 74 + "\n  " + t + "\n" + "─" * 74)


def codigos(caps, idioma="es"):
    inf = CM.analizar(caps, idioma)
    return {c for h in inf["hallazgos"] for c in [h["codigo"]]}, inf


# ──────────────────────────────────────────────────────────────────────────────
seccion("1. Detectores sobre textos controlados")
# ──────────────────────────────────────────────────────────────────────────────
cs, _ = codigos([{"id": "a", "titulo": "1",
                  "contenido": "El resultado es una profunda reflexión sobre "
                               "la condición humana, con tres personajes."}])
ok("cliché detectado", "cliche" in cs, str(cs))

cs, _ = codigos([{"id": "a", "titulo": "1",
                  "contenido": "Marta llegó lentamente. Marta llegó "
                               "lentamente. Marta llegó lentamente. Marta."}])
ok("repetición cercana detectada", "repeticion_cercana" in cs, str(cs))

cs, _ = codigos([{"id": "a", "titulo": "1",
                  "contenido": "La casa era una casa oscura, antigua, "
                               "silenciosa y hermosa en la colina lejana."}])
ok("descriptores apilados detectados", "adjetivos_acumulados" in cs, str(cs))

cs, _ = codigos([{"id": "a", "titulo": "1",
                  "contenido": "El documento jurídico establece que el "
                               "contrato y la cláusula obligan al inquilino. "
                               "Bueno, tío, eso mola mucho."}])
ok("salto de tono detectado", "salto_tono" in cs, str(cs))

cs, _ = codigos([{"id": "a", "titulo": "1",
                  "contenido": "¡Llegó! ¡Al fin! ¡No me lo creo! ¡Qué suerte! "
                               "¡Increíble! ¡Vaya día!"}])
ok("exclamaciones excesivas detectadas", "exclamaciones_excesivas" in cs, str(cs))

cs, _ = codigos([{"id": "a", "titulo": "1",
                  "contenido": "dijo Clara. dijo Marc. dijo Laura. dijo "
                               "Pedro. dijo Ana. dijo Juan."}])
ok("«dijo» repetido detectado", "dijo_repetido" in cs, str(cs))

cs, _ = codigos([{"id": "a", "titulo": "1",
                  "contenido": "Caminaba lentamente, hablaba quedamente y "
                               "miraba fijamente a la ventana del vagón."}])
ok("adverbios en cadena detectados", "adverbios_cadena" in cs, str(cs))

cs, _ = codigos([{"id": "a", "titulo": "1",
                  "contenido": "Ana fue al mercado. compró pan moreno. "
                               "volvió a su hogar. cenó sola en la mesa."}])
print("    (ritmo/puntuación: %s)" % sorted(cs))

# ──────────────────────────────────────────────────────────────────────────────
seccion("2. Manuscrito cuidado → sin falsos positivos")
# ──────────────────────────────────────────────────────────────────────────────
cuidado = [{
    "id": "b", "titulo": "1",
    "contenido": "Clara subió al tren de las 7:40. Guardó el billete en el "
                 "bolsillo del abrigo y miró por la ventanilla. La lluvia "
                 "borraba los tejados de la ciudad. En el andén quedaba una "
                 "maleta marrón que nadie reclamaba. El revisor cerró las "
                 "puertas con un golpe seco."}]
cs, inf = codigos(cuidado)
ok("manuscrito cuidado: 0 hallazgos", len(inf["hallazgos"]) == 0,
   str(sorted(cs)))
ok("resumen coherente", inf["resumen"]["capitulos_analizados"] == 1
   and inf["resumen"]["palabras"] > 40, str(inf["resumen"]["palabras"]))

# ──────────────────────────────────────────────────────────────────────────────
seccion("3. Tres idiomas")
# ──────────────────────────────────────────────────────────────────────────────
filler = {"es": "Cabe destacar que el texto presenta un ritmo variado.",
          "ca": "Cal destacar que el text presenta un ritme variat.",
          "en": "It's worth noting that the text shows a varied pace."}
for idioma, texto in filler.items():
    cs, inf = codigos([{"id": "x", "titulo": "1", "contenido": texto}], idioma)
    ok("%s: analiza sin romperse" % idioma, inf["resumen"]["idioma"] == idioma
       and isinstance(inf["hallazgos"], list))
cs, _ = codigos([{"id": "c", "titulo": "1",
                  "contenido": "L'escena funciona, tot i que l'autor "
                               "s'apuja en un torbellí d'emocions."}], "ca")
ok("ca: clichés literarios propios", "cliche" in cs, str(cs))
cs, _ = codigos([{"id": "e", "titulo": "1",
                  "contenido": "The scene works, although the author relies "
                               "on a whirlwind of emotions."}], "en")
ok("en: clichés literarios propios", "cliche" in cs, str(cs))
cs, inf = codigos([{"id": "f", "titulo": "1", "contenido": "Texto."}], "fr")
ok("idioma desconocido: cae a español", inf["resumen"]["idioma"] == "es")

# ──────────────────────────────────────────────────────────────────────────────
seccion("4. Ruta real: informe, descarte y aplicación")
# ──────────────────────────────────────────────────────────────────────────────
lds_auth.crear_usuario("qa_calm", "PruebaCalm#2026", "free")
c = A.app.test_client()
c.post("/api/auth/login",
       json={"usuario": "qa_calm", "contrasena": "PruebaCalm#2026"})
libro = c.post("/api/escritor/libros",
               json={"titulo": "Novela de calidad"}).get_json()["libro"]["id"]
cap = c.post("/api/escritor/libros/%s/capitulos" % libro,
             json={"titulo": "Uno"}).get_json()["capitulo"]["id"]
TEXTO = ("Clara subió al tren. Clara subió al tren. Clara subió al tren. "
         "El resultado es una profunda reflexión sobre la condición humana, "
         "con tres personajes.")
c.post("/api/escritor/libros/%s/capitulos/%s" % (libro, cap),
       json={"contenido": TEXTO})

r = c.get("/api/escritor/libros/%s/calidad" % libro)
d = r.get_json() or {}
ok("ruta de calidad responde 200", r.status_code == 200,
   r.get_data(as_text=True)[:80])
ok("informe con hallazgos", len(d.get("calidad", {}).get("hallazgos", [])) >= 2,
   str(d.get("calidad", {}).get("resumen", {}).get("por_codigo")))
ok("los hallazgos traen capítulo, posición y motivo",
   all(h.get("capitulo_id") and isinstance(h.get("posicion"), int)
       and h.get("motivo") for h in d["calidad"]["hallazgos"]))
ok("el resumen dice cuántos capítulos analiza",
   d["calidad"]["resumen"]["capitulos_analizados"] == 1)

# descartar un hallazgo
h0 = d["calidad"]["hallazgos"][0]
clave = "%s|%s|%s" % (h0["capitulo_id"], h0["codigo"], h0["posicion"])
r = c.post("/api/escritor/libros/%s/calidad/descartar" % libro,
           json={"clave": clave})
ok("descartar responde ok", r.status_code == 200 and (r.get_json() or {}).get("ok"))
r = c.get("/api/escritor/libros/%s/calidad" % libro)
d2 = r.get_json()["calidad"]
ok("el hallazgo descartado no reaparece",
   all("%s|%s|%s" % (h["capitulo_id"], h["codigo"], h["posicion"]) != clave
       for h in d2["hallazgos"]))

# aplicar una sugerencia: sustituir una frase por la escrita por el usuario
def versiones_del_capitulo():
    for cc in lds_auth._leer_json("escritor_manuscrito.json", {}).get("capitulos", []):
        if cc.get("id") == cap:
            return cc.get("versiones", [])
    return []


antes = len(versiones_del_capitulo())
r = c.post("/api/escritor/libros/%s/capitulos/%s/aplicar" % (libro, cap),
           json={"original": "El resultado es una profunda reflexión sobre "
                             "la condición humana, con tres personajes.",
                 "nuevo": "La novela sostiene tres caracterizaciones "
                          "distintas y un desenlace abierto."})
d3 = r.get_json() or {}
ok("aplicar responde ok", r.status_code == 200 and d3.get("ok"),
   r.get_data(as_text=True)[:80])
ok("el texto queda sustituido en el capítulo",
   "desenlace abierto" in d3.get("contenido", "")
   and "condición humana" not in d3.get("contenido", ""),
   d3.get("contenido", "")[:70])
versiones = versiones_del_capitulo()
ok("se guardó una versión ANTES de aplicar", len(versiones) == antes + 1,
   "%d → %d" % (antes, len(versiones)))
ok("la versión guarda el contenido previo completo",
   any("condición humana" in v.get("contenido", "")
       for v in versiones),
   str([v.get("etiqueta", "")[:30] for v in versiones]))
ok("la versión está etiquetada para poder recuperarla",
   any("sugerencia de calidad" in v.get("etiqueta", "")
       for v in versiones),
   str([v.get("etiqueta", "")[:30] for v in versiones]))

# el fragmento ya no está → no toca el manuscrito
r = c.post("/api/escritor/libros/%s/capitulos/%s/aplicar" % (libro, cap),
           json={"original": "Frase que no existe en el capítulo.",
                 "nuevo": "Otra."})
ok("fragmento inexistente: 409 y no toca nada", r.status_code == 409,
   r.get_data(as_text=True)[:60])

# fragmento repetido → rechaza (ambigüedad)
r = c.post("/api/escritor/libros/%s/capitulos/%s/aplicar" % (libro, cap),
           json={"original": "Clara", "nuevo": "Marta"})
ok("fragmento ambiguo (repetido): 409", r.status_code == 409,
   r.get_data(as_text=True)[:60])

# ──────────────────────────────────────────────────────────────────────────────
seccion("5. Aislamiento, sesión y coste")
# ──────────────────────────────────────────────────────────────────────────────
lds_auth.crear_usuario("qa_calm2", "PruebaCalm#2027", "free")
c2 = A.app.test_client()
c2.post("/api/auth/login",
        json={"usuario": "qa_calm2", "contrasena": "PruebaCalm#2027"})
ok("libro ajeno: 404 uniforme",
   c2.get("/api/escritor/libros/%s/calidad" % libro).status_code == 404)
ok("capítulo ajeno: 404 al aplicar",
   c2.post("/api/escritor/libros/%s/capitulos/%s/aplicar"
           % (libro, cap), json={"original": "Clara", "nuevo": "Marta"})
   .status_code == 404)
ok("sin sesión: 401",
   A.app.test_client().get("/api/escritor/libros/%s/calidad" % libro)
   .status_code == 401)

fuente = open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "calidad_manuscrito.py"), encoding="utf-8").read()
ok("coste 0: sin referencias de red en el módulo",
   not any(p in fuente for p in ("requests", "urllib", "http.client",
                                 "api_key")))

# el manuscrito del usuario NO se modifica por el análisis
caps = A.app.test_client()  # noqa: F841
texto_guardado = None
for cc in lds_auth._leer_json("escritor_manuscrito.json", {}).get("capitulos", []):
    if cc.get("id") == cap:
        texto_guardado = cc.get("contenido")
ok("el manuscrito solo cambió por la acción explícita del usuario",
   texto_guardado is not None
   and "desenlace abierto" in texto_guardado
   and texto_guardado.count("Clara subió al tren.") == 3,
   texto_guardado[:70] if texto_guardado else "sin contenido")

# ──────────────────────────────────────────────────────────────────────────────
print("\n" + "═" * 74)
print("  Calidad del manuscrito: %d correctas, %d fallos" % (len(OK), len(FALLO)))
if FALLO:
    for f in FALLO:
        print("    ✗", f)
print("═" * 74)
sys.exit(1 if FALLO else 0)