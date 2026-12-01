#!/usr/bin/env python3
"""Planificación de capítulos y escenas (v3.19.0).

Comprueba:

  1. Crear un capítulo con estado y escenas (la ruta real).
  2. Editar estado y escenas por separado (el backend solo toca lo enviado).
  3. Validación: estado no válido, escenas que no son lista, demasiadas
     escenas, escena que no es objeto.
  4. Las escenas reciben id y conservan sus asociaciones.
  5. Aislamiento (404), sesión (401) y que comparar/analizar no las altera.
  6. La ficha de la biblia del libro (crear, editar, validar, ignorar campos
     no definidos) y que un capítulo conserva su texto al planificar.
"""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

OK, FALLO = [], []
import aislar_datos                                   # noqa: E402
aislar_datos.aislar("lds_plan_")

import auth as lds_auth                                         # noqa: E402
import app as A                                                 # noqa: E402
import escritor as E                                            # noqa: E402


def ok(nombre, cond, detalle=""):
    (OK if cond else FALLO).append(nombre)
    print("  %s %s%s" % ("✔" if cond else "✗", nombre,
                         (" — " + detalle) if detalle else ""))


def seccion(t):
    print("\n" + "─" * 74 + "\n  " + t + "\n" + "─" * 74)


lds_auth.crear_usuario("qa_plan", "PruebaPlan#2026", "free")
c = A.app.test_client()
c.post("/api/auth/login",
       json={"usuario": "qa_plan", "contrasena": "PruebaPlan#2026"})
libro = c.post("/api/escritor/libros",
               json={"titulo": "Novela planificada"}).get_json()["libro"]["id"]

# ──────────────────────────────────────────────────────────────────────────────
seccion("1. Crear capítulo con estado y escenas")
# ──────────────────────────────────────────────────────────────────────────────
ESCENAS = [
    {"titulo": "El tren", "objetivo": "presentar a Clara",
     "personajes": ["el_1"], "lugares": ["el_2"]},
    {"titulo": "La carta", "objetivo": "el giro",
     "resumen": "Marta recibe la carta que cambia todo"},
]
r = c.post("/api/escritor/libros/%s/capitulos" % libro,
           json={"titulo": "Uno", "estado": "en_desarrollo",
                 "escenas": ESCENAS})
cap = (r.get_json() or {}).get("capitulo") or {}
ok("capítulo creado con estado", r.status_code == 200
   and cap.get("estado") == "en_desarrollo",
   str(cap.get("estado")))
ok("capítulo con sus escenas", len(cap.get("escenas") or []) == 2,
   str(len(cap.get("escenas") or [])))
ok("las escenas reciben id", all(e.get("id") for e in cap.get("escenas", [])))
ok("las asociaciones se conservan",
   cap.get("escenas", [{}])[0].get("personajes") == ["el_1"])
cid = cap.get("id")

# ──────────────────────────────────────────────────────────────────────────────
seccion("2. Editar por separado (solo lo enviado)")
# ──────────────────────────────────────────────────────────────────────────────
r = c.post("/api/escritor/libros/%s/capitulos/%s" % (libro, cid),
           json={"estado": "revisado"})
man = c.get("/api/escritor/libros/%s/manuscrito" % libro).get_json()
cap2 = [x for x in man.get("capitulos", []) if x.get("id") == cid][0]
ok("estado actualizado", cap2.get("estado") == "revisado")
ok("las escenas no se tocan al editar el estado",
   len(cap2.get("escenas", [])) == 2)

r = c.post("/api/escritor/libros/%s/capitulos/%s" % (libro, cid),
           json={"escenas": [{"titulo": "Solo una"}]})
man = c.get("/api/escritor/libros/%s/manuscrito" % libro).get_json()
cap3 = [x for x in man.get("capitulos", []) if x.get("id") == cid][0]
ok("escenas reemplazadas", [e.get("titulo") for e in cap3.get("escenas", [])]
   == ["Solo una"], str([e.get("titulo") for e in cap3.get("escenas", [])]))
ok("el estado no se toca al editar escenas", cap3.get("estado") == "revisado")

# el texto del capítulo se conserva al planificar
c.post("/api/escritor/libros/%s/capitulos/%s" % (libro, cid),
       json={"contenido": "Había una vez..."})
c.post("/api/escritor/libros/%s/capitulos/%s" % (libro, cid),
       json={"estado": "terminado"})
man = c.get("/api/escritor/libros/%s/manuscrito" % libro).get_json()
cap4 = [x for x in man.get("capitulos", []) if x.get("id") == cid][0]
ok("planificar no borra el texto", cap4.get("contenido") == "Había una vez...",
   str(cap4.get("contenido")))

# ──────────────────────────────────────────────────────────────────────────────
seccion("3. Validación")
# ──────────────────────────────────────────────────────────────────────────────
r = c.post("/api/escritor/libros/%s/capitulos/%s" % (libro, cid),
           json={"estado": "inventado"})
ok("estado no válido: 400 claro", r.status_code == 400
   and "válido" in (r.get_json() or {}).get("error", "").lower(),
   (r.get_json() or {}).get("error", ""))
r = c.post("/api/escritor/libros/%s/capitulos/%s" % (libro, cid),
           json={"escenas": "no lista"})
ok("escenas no lista: 400", r.status_code == 400
   and "lista" in (r.get_json() or {}).get("error", "").lower())
r = c.post("/api/escritor/libros/%s/capitulos/%s" % (libro, cid),
           json={"escenas": [{"titulo": "ok"}, "no soy objeto"]})
ok("escena no objeto: 400", r.status_code == 400
   and "objeto" in (r.get_json() or {}).get("error", "").lower())
r = c.post("/api/escritor/libros/%s/capitulos/%s" % (libro, cid),
           json={"escenas": [{"titulo": "e%d" % i} for i in range(60)]})
ok("demasiadas escenas: 400", r.status_code == 400
   and "demasiadas" in (r.get_json() or {}).get("error", "").lower())
ok("estados conocidos", E.ESTADOS_CAPITULO == ("pendiente", "en_desarrollo",
                                              "revisado", "terminado"),
   str(E.ESTADOS_CAPITULO))

# ──────────────────────────────────────────────────────────────────────────────
seccion("4. Ficha de la biblia del libro")
# ──────────────────────────────────────────────────────────────────────────────
import fichas                                                  # noqa: E402
ok("campos de personaje completos",
   fichas.campos_de("personaje") == ("rasgos", "personalidad", "motivaciones",
                                     "objetivos", "evolucion",
                                     "primera_aparicion"),
   str(fichas.campos_de("personaje")))
r = c.post("/api/escritor/libros/%s/elementos" % libro,
           json={"tipo": "personaje", "nombre": "Clara",
                 "ficha": {"rasgos": "ojos verdes", "personalidad": "obstinada"}})
el = (r.get_json() or {}).get("elemento") or {}
ok("personaje con ficha", r.status_code == 200
   and el.get("ficha", {}).get("rasgos") == "ojos verdes", str(el.get("ficha")))
eid = el.get("id")
r = c.post("/api/escritor/libros/%s/elementos/%s" % (libro, eid),
           json={"ficha": {"evolucion": "de miedosa a resuelta"}})
els = c.get("/api/escritor/libros/%s/universo" % libro).get_json()
clara = [e for e in els.get("tipos", {}).get("personaje", [])
         if e.get("id") == eid][0]
ok("ficha editada", clara.get("ficha", {}).get("evolucion")
   == "de miedosa a resuelta")
# La ficha se REEMPLAZA (el formulario es la fuente de la verdad): al enviar
# solo «evolucion», los campos anteriores dejan de estar. Es el comportamiento
# documentado, no una perdida de datos.
ok("la ficha se reemplaza por la enviada",
   "rasgos" not in clara.get("ficha", {}),
   str(clara.get("ficha")))
r = c.post("/api/escritor/libros/%s/elementos" % libro,
           json={"tipo": "personaje", "nombre": "Luis",
                 "ficha": {"campo_inventado": "x", "rasgos": "alto"}})
f = (r.get_json() or {}).get("elemento", {}).get("ficha", {})
ok("campo no definido: se ignora", "campo_inventado" not in f, str(f))
r = c.post("/api/escritor/libros/%s/elementos" % libro,
           json={"tipo": "personaje", "nombre": "Ana", "ficha": "no dict"})
ok("ficha no objeto: 400 claro", r.status_code == 400
   and "objeto" in (r.get_json() or {}).get("error", "").lower())
f2, err = fichas.limpiar({"rasgos": "x" * 5000}, "personaje")
ok("campo largo: recortado al límite, no error",
   err is None and len(f2["rasgos"]) == 2000, str(len(f2.get("rasgos", ""))))

# ──────────────────────────────────────────────────────────────────────────────
seccion("5. Aislamiento, sesión y análisis intacto")
# ──────────────────────────────────────────────────────────────────────────────
lds_auth.crear_usuario("qa_plan2", "PruebaPlan#2027", "free")
c2 = A.app.test_client()
c2.post("/api/auth/login",
        json={"usuario": "qa_plan2", "contrasena": "PruebaPlan#2027"})
ok("capítulo de otra cuenta: 404",
   c2.post("/api/escritor/libros/%s/capitulos/%s" % (libro, cid),
           json={"estado": "terminado"}).status_code == 404)
ok("plan de otra cuenta: 404",
   c2.get("/api/escritor/libros/%s/calidad" % libro).status_code == 404)
ok("sin sesión: 401",
   A.app.test_client().post("/api/escritor/libros/%s/capitulos/%s"
                            % (libro, cid),
                            json={"estado": "revisado"}).status_code == 401)
r = c.get("/api/escritor/libros/%s/analisis" % libro)
ok("análisis del libro sigue funcionando", r.status_code == 200
   and (r.get_json() or {}).get("analisis", {}).get("capitulos") == 1)
r = c.get("/api/escritor/libros/%s/continuidad" % libro)
ok("continuidad sigue funcionando", r.status_code == 200)

# ──────────────────────────────────────────────────────────────────────────────
print("\n" + "═" * 74)
print("  Planificación: %d correctas, %d fallos" % (len(OK), len(FALLO)))
if FALLO:
    for f in FALLO:
        print("    ✗", f)
print("═" * 74)
sys.exit(1 if FALLO else 0)