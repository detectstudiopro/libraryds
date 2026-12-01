#!/usr/bin/env python3
"""Comparación de versiones y diff de textos (v3.19.0).

Comprueba:

  1. El módulo `diferencias` (difflib, stdlib): iguales, añadidos, quitados,
     agrupado y resumen.
  2. La ruta real `/api/escritor/libros/<id>/capitulos/<id>/comparar` entre dos
     versiones y contra el contenido actual.
  3. Aislamiento (404), sesión (401) y versiones no válidas (400).
  4. Que comparar **no modifica** nada.
"""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

OK, FALLO = [], []
import aislar_datos                                   # noqa: E402
aislar_datos.aislar("lds_dif_")

import diferencias                                             # noqa: E402
import auth as lds_auth                                        # noqa: E402
import app as A                                                # noqa: E402


def ok(nombre, cond, detalle=""):
    (OK if cond else FALLO).append(nombre)
    print("  %s %s%s" % ("✔" if cond else "✗", nombre,
                         (" — " + detalle) if detalle else ""))


def seccion(t):
    print("\n" + "─" * 74 + "\n  " + t + "\n" + "─" * 74)


# ──────────────────────────────────────────────────────────────────────────────
seccion("1. Módulo de diferencias (stdlib)")
# ──────────────────────────────────────────────────────────────────────────────
A1 = "Línea uno\nLínea dos\nLínea tres\n"
B1 = "Línea uno\nLínea dos\nLínea tres\nLínea cuatro\n"
d = diferencias.comparar(A1, B1)
tipos = {b["tipo"] for b in d["bloques"]}
ok("detecta iguales y añadidos",
   tipos == {"igual", "añadido"}, str(tipos))
ok("resumen con recuentos", d["resumen"]["añadidas"] == 1
   and d["resumen"]["quitadas"] == 0
   and d["resumen"]["cambio"] is True, str(d["resumen"]))

# una línea sustituida cuenta como quitada + añadida (replace de difflib)
C1 = "Línea uno\nLínea dos\nLínea tres\n"
D1 = "Línea uno\nLínea dos modificada\nLínea tres\n"
d2 = diferencias.comparar(C1, D1)
ok("una línea modificada: quitada y añadida",
   d2["resumen"]["quitadas"] == 1 and d2["resumen"]["añadidas"] == 1,
   str(d2["resumen"]))

d2 = diferencias.comparar(A1, A1)
ok("textos idénticos: sin cambio y sin bloques distintos",
   d2["resumen"]["cambio"] is False and d2["resumen"]["añadidas"] == 0
   and d2["resumen"]["quitadas"] == 0)

d3 = diferencias.comparar("", "algo\n")
ok("desde vacío: todo añadido", d3["resumen"]["añadidas"] == 1
   and d3["resumen"]["quitadas"] == 0)

d4 = diferencias.comparar("uno\ndos\ntres\n", "uno\ntres\n")
ok("línea eliminada detectada", d4["resumen"]["quitadas"] == 1,
   str(d4["resumen"]))

# bloques agrupados: un cambio largo no genera cientos de filas
largo_a = "\n".join("línea %d" % i for i in range(50))
largo_b = "\n".join("línea %d" % i for i in range(25)) + "\nNUEVO BLOQUE\n" + \
    "\n".join("línea %d" % i for i in range(25, 50))
d5 = diferencias.comparar(largo_a, largo_b)
ok("el diff largo se agrupa en pocos bloques",
   len(d5["bloques"]) <= 6, "%d bloques" % len(d5["bloques"]))

ok("resumen textual legible",
   "línea" in diferencias.resumen_textual(d).lower()
   or "añadida" in diferencias.resumen_textual(d).lower(),
   diferencias.resumen_textual(d)[:60])

# ──────────────────────────────────────────────────────────────────────────────
seccion("2. Ruta real: comparar versiones")
# ──────────────────────────────────────────────────────────────────────────────
lds_auth.crear_usuario("qa_dif", "PruebaDif#2026", "free")
c = A.app.test_client()
c.post("/api/auth/login",
       json={"usuario": "qa_dif", "contrasena": "PruebaDif#2026"})
libro = c.post("/api/escritor/libros",
               json={"titulo": "Libro de versiones"}).get_json()["libro"]["id"]
cap = c.post("/api/escritor/libros/%s/capitulos" % libro,
             json={"titulo": "Uno"}).get_json()["capitulo"]["id"]
c.post("/api/escritor/libros/%s/capitulos/%s" % (libro, cap),
       json={"contenido": "Primera versión del capítulo."})
v1 = c.post("/api/escritor/libros/%s/capitulos/%s/versiones" % (libro, cap),
            json={"etiqueta": "v1"}).get_json()["version"]
c.post("/api/escritor/libros/%s/capitulos/%s" % (libro, cap),
       json={"contenido": "Segunda versión del capítulo, ampliada."})
v2 = c.post("/api/escritor/libros/%s/capitulos/%s/versiones" % (libro, cap),
            json={"etiqueta": "v2"}).get_json()["version"]

r = c.get("/api/escritor/libros/%s/capitulos/%s/comparar?desde=%s&hasta=%s"
          % (libro, cap, v1["id"], v2["id"]))
d = r.get_json() or {}
ok("comparar dos versiones: 200", r.status_code == 200,
   r.get_data(as_text=True)[:80])
cmp_ = d.get("comparacion", {})
ok("el diff trae bloques", isinstance(cmp_.get("bloques"), list)
   and len(cmp_["bloques"]) >= 1)
ok("el diff marca la línea nueva",
   any(b["tipo"] == "añadido" and "Segunda versión" in b["texto"]
       for b in cmp_["bloques"]), str(cmp_["bloques"])[:80])
ok("el resumen indica cambio", cmp_.get("resumen", {}).get("cambio") is True)
ok("identifica las dos versiones comparadas",
   d.get("desde", {}).get("etiqueta") == "v1"
   and d.get("hasta", {}).get("etiqueta") == "v2",
   "%s → %s" % (d.get("desde", {}).get("etiqueta"),
                d.get("hasta", {}).get("etiqueta")))

r = c.get("/api/escritor/libros/%s/capitulos/%s/comparar?desde=%s&hasta=actual"
          % (libro, cap, v1["id"]))
ok("comparar contra el contenido actual: 200", r.status_code == 200)
ok("identifica «contenido actual» como destino",
   (r.get_json() or {}).get("hasta", {}).get("id") == "actual")

ok("versión inexistente: 400",
   c.get("/api/escritor/libros/%s/capitulos/%s/comparar?desde=vr_no&hasta=actual"
         % (libro, cap)).status_code == 400)
ok("destino inexistente: 400",
   c.get("/api/escritor/libros/%s/capitulos/%s/comparar?desde=%s&hasta=vr_no"
         % (libro, cap, v1["id"])).status_code == 400)

# ──────────────────────────────────────────────────────────────────────────────
seccion("3. Aislamiento, sesión y no-modificación")
# ──────────────────────────────────────────────────────────────────────────────
lds_auth.crear_usuario("qa_dif2", "PruebaDif#2027", "free")
c2 = A.app.test_client()
c2.post("/api/auth/login",
        json={"usuario": "qa_dif2", "contrasena": "PruebaDif#2027"})
ok("capítulo de otra cuenta: 404",
   c2.get("/api/escritor/libros/%s/capitulos/%s/comparar?desde=%s&hasta=actual"
          % (libro, cap, v1["id"])).status_code == 404)
ok("sin sesión: 401",
   A.app.test_client()
   .get("/api/escritor/libros/%s/capitulos/%s/comparar?desde=%s&hasta=actual"
        % (libro, cap, v1["id"])).status_code == 401)

guardado = None
for cc in lds_auth._leer_json("escritor_manuscrito.json", {}).get("capitulos", []):
    if cc.get("id") == cap:
        guardado = cc
ok("comparar no modificó el capítulo",
   guardado is not None
   and guardado.get("contenido") == "Segunda versión del capítulo, ampliada.",
   str(guardado.get("contenido"))[:50])
ok("las versiones siguen intactas (2)",
   len(guardado.get("versiones", [])) == 2)

# ──────────────────────────────────────────────────────────────────────────────
print("\n" + "═" * 74)
print("  Diferencias: %d correctas, %d fallos" % (len(OK), len(FALLO)))
if FALLO:
    for f in FALLO:
        print("    ✗", f)
print("═" * 74)
sys.exit(1 if FALLO else 0)