#!/usr/bin/env python3
"""Pruebas v4.0.5: guardar elementos de Escritor (bug «Tipo de elemento
no válido» al crear desde la interfaz).

Causa: `formularioElemento` (frontend/escritor.js) no enviaba `tipo` en el
cuerpo y el servidor lo exige al crear. Editar sí funcionaba.

Comprueba, con datos aislados (LDS_DATOS temporal):
  · el frontal envía `tipo` al guardar;
  · crear un elemento de cada tipo (personaje, lugar, objeto, evento) con
    su ficha, como lo manda el formulario, y recuperarlo del almacén;
  · editarlo y que el cambio se conserve;
  · alias en catalán/plural se guardan con el tipo canónico;
  · un tipo inventado sigue rechazándose.
"""
import os
import sys
import tempfile

os.environ["LDS_DATOS"] = tempfile.mkdtemp(prefix="lds_v405_")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

fallos = []


def ok(nombre, cond, detalle=""):
    print(("  ✓ " if cond else "  ✗ ") + nombre
          + ("" if cond else " — " + str(detalle)))
    if not cond:
        fallos.append(nombre)


js = open(os.path.join(BASE, "frontend/escritor.js"), encoding="utf-8").read()
ok("el formulario envía tipo al guardar", "tipo: tipo" in js)

import json  # noqa: E402
ca = json.load(open(os.path.join(BASE, "frontend/idiomas/ca.json"),
                    encoding="utf-8"))
ok("etiqueta ca «Objectiu narratiu» (no «narrative»)",
   ca.get("esc_escena_objetivo") == "Objectiu narratiu",
   ca.get("esc_escena_objetivo"))
ok("sin etiquetas esc_* medio traducidas en ca",
   not any(w in v for k, v in ca.items() if k.startswith("esc_")
           for w in ("narrative", "descubriment", "guardà")))
css = open(os.path.join(BASE, "frontend/style.css"), encoding="utf-8").read()
ok("campos de escena a ancho completo como el resto del formulario",
   ".esc-escena input, .esc-escena select { display: block; width: 100%;"
   in css)

import escritor as esc  # noqa: E402

libro, motivo = esc.crear_libro("albert", "Novela de prueba v405")
ok("crear libro", libro is not None, motivo)
lid = libro["id"]

# Como lo manda formularioElemento tras el arreglo: tipo + nombre +
# descripcion + notas + ficha (y cuando/t en eventos).
casos = [
    ("personaje", "Clara", {"objetivos": "yyyy", "evolucion": "uuuu",
                            "primera_aparicion": "llll"}),
    ("lugar", "El delta", {"historia": "h", "relevancia": "r"}),
    ("objeto", "La carta", {"rasgos": "vieja", "relevancia": "clave"}),
    ("evento", "El encuentro", {"detalle": "d", "consecuencias": "c"}),
]
ids = {}
for tipo, nombre, ficha in casos:
    reg, motivo = esc.crear_elemento(
        "albert", lid, tipo, nombre, descripcion="desc " + nombre,
        notas="notas", cuando="julio" if tipo == "evento" else "",
        t=1 if tipo == "evento" else None, ficha=ficha)
    ok(f"crear {tipo} → guardado", reg is not None, motivo)
    if reg:
        ids[tipo] = reg["id"]
        ok(f"crear {tipo} → tipo canónico y ficha conservada",
           reg["tipo"] == tipo and reg["ficha"] == ficha, reg)

for tipo, nombre, ficha in casos:
    lista = esc._elementos("albert", lid, tipo)
    ok(f"recuperar {tipo} del almacén",
       len(lista) == 1 and lista[0]["nombre"] == nombre
       and lista[0]["ficha"] == ficha, lista)

# Editar (lo que Albert hacía en la captura) y recuperar el cambio.
ok_ed, motivo = esc.editar_elemento(
    "albert", lid, ids["personaje"],
    ficha={"objetivos": "yyyy2", "evolucion": "uuuu",
           "primera_aparicion": "llll"})
ok("editar personaje → ok", ok_ed, motivo)
p = esc.elemento("albert", lid, ids["personaje"])
ok("la edición se conserva",
   p["ficha"].get("objetivos") == "yyyy2", p["ficha"])

# Alias tal como se ven en la interfaz catalana / en plural.
for alias, canonico in (("personatges", "personaje"), ("llocs", "lugar"),
                        ("objectes", "objeto"), ("cronologia", "evento"),
                        ("personajes", "personaje")):
    reg, motivo = esc.crear_elemento("albert", lid, alias,
                                     "Alias " + alias)
    ok(f"alias {alias} → {canonico}",
       reg is not None and reg["tipo"] == canonico, motivo)

reg, motivo = esc.crear_elemento("albert", lid, "invento", "X")
ok("tipo inventado sigue rechazado",
   reg is None and "no válido" in (motivo or ""), motivo)
reg, motivo = esc.crear_elemento("albert", lid, "", "Sin tipo")
ok("sin tipo sigue rechazado (el bug era no enviarlo)",
   reg is None and "no válido" in (motivo or ""), motivo)

print()
if fallos:
    print(f"FALLOS ({len(fallos)}): " + ", ".join(fallos))
    sys.exit(1)
print("TODO EN VERDE")
