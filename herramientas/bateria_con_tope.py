#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Ejecuta cada batería con un TOPE de tiempo propio.

La batería completa original daba 900 s por batería, que es demasiado: si un
cambio deja una ruta esperando a un proveedor inexistente, el run entero se
cuelga y no se ve cuál falla. Aquí cada batería tiene su límite y las que se
pasan se listan aparte.

Uso: python3 herramientas/bateria_con_tope.py [--solo NOMBRE] [--tope SEG]
"""
import os
import re
import subprocess
import sys
import time

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BACKEND = os.path.join(RAIZ, "backend")
TOPE_POR_DEFECTO = 120


def baterias():
    return sorted(f[:-3] for f in os.listdir(BACKEND)
                  if f.startswith("pruebas_") and f.endswith(".py"))


def ejecutar(nombre, tope):
    ruta = os.path.join(BACKEND, nombre + ".py")
    entorno = dict(os.environ)
    if not entorno.get("LDS_DATOS", "").strip():
        entorno.pop("LDS_DATOS", None)
    t0 = time.time()
    try:
        p = subprocess.run([sys.executable, ruta], capture_output=True,
                           text=True, timeout=tope, cwd=RAIZ, env=entorno)
        salida = (p.stdout or "") + (p.stderr or "")
        codigo = p.returncode
    except subprocess.TimeoutExpired as e:
        salida = (e.stdout or b"").decode("utf-8", "replace") if e.stdout else ""
        return {"ok": False, "timeout": True, "correctas": 0, "fallidas": 0,
                "detalle": "TOPE %ds SUPERADO (colgada)" % tope,
                "s": time.time() - t0}
    m = re.search(r"Pasadas:\s*(\d+)\s+Fallidas:\s*(\d+)", salida)
    if not m:
        m = re.search(r"(\d+)\s+correctas?,\s*(\d+)\s+fallos?", salida)
    if m:
        buenas, malas = int(m.group(1)), int(m.group(2))
    elif "OK" in salida or "✓" in salida:
        buenas, malas = 1, 0
    else:
        buenas, malas = 0, 1
    return {"ok": codigo == 0 and malas == 0, "timeout": False,
            "correctas": buenas, "fallidas": malas,
            "detalle": (salida.strip().splitlines() or [""])[-1][:150],
            "s": time.time() - t0}


def main():
    args = sys.argv[1:]
    solo = None
    tope = TOPE_POR_DEFECTO
    if "--solo" in args:
        solo = args[args.index("--solo") + 1]
    if "--tope" in args:
        tope = int(args[args.index("--tope") + 1])
    lista = [solo] if solo else baterias()
    print("═" * 74)
    print("  BATERÍA CON TOPE (%ds por batería)" % tope)
    print("═" * 74)
    tb = tm = 0
    colgadas, fallidas = [], []
    for n in lista:
        r = ejecutar(n, tope)
        estado = "TOPE" if r["timeout"] else ("OK " if r["ok"] else "FALLA")
        print("  %-28s %-5s %4d ok %3d fallos  %5.0fs  %s"
              % (n, estado, r["correctas"], r["fallidas"], r["s"],
                 r["detalle"]))
        tb += r["correctas"]
        tm += r["fallidas"]
        if r["timeout"]:
            colgadas.append(n)
        elif not r["ok"]:
            fallidas.append(n)
    print("─" * 74)
    print("  TOTAL: %d correctas, %d fallos, %d baterías" % (tb, tm, len(lista)))
    if colgadas:
        print("  COLGADAS (tope superado): %s" % ", ".join(colgadas))
    if fallidas:
        print("  CON FALLOS: %s" % ", ".join(fallidas))
    print("═" * 74)
    return 1 if (colgadas or fallidas or tm) else 0


if __name__ == "__main__":
    sys.exit(main())