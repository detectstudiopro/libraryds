# -*- coding: utf-8 -*-
"""Runner de las baterías FRONTALES de LibraryDS (jsdom, coste 0).

Las baterías de `pruebas_frontend/*.js` trabajan sobre el DOM real y necesitan
jsdom. jsdom se instala FUERA del repositorio (no debe entrar en el paquete de
despliegue): por omisión se busca en /tmp/lds_jsdom/node_modules/jsdom y se
puede indicar otro sitio con LDS_JSDOM.

Uso:
    python3 herramientas/bateria_frontal.py [--solo NOMBRE]
"""
import os
import subprocess
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PRUEBAS = os.path.join(RAIZ, "pruebas_frontend")
JSDOM_POR_DEFECTO = "/tmp/lds_jsdom/node_modules/jsdom"


def ruta_jsdom():
    cand = os.environ.get("LDS_JSDOM") or JSDOM_POR_DEFECTO
    if os.path.isdir(cand):
        return cand
    return None


def baterias():
    return sorted(f[:-3] for f in os.listdir(PRUEBAS) if f.endswith(".js"))


# Baterías que NECESITAN un servidor vivo (árbol real + sesión). Sin eso no
# se pueden verificar: no las marques como fallo del producto.
REQUIEREN_SERVIDOR = {
    "dom_traduccion": "servidor vivo + LDS_ARBOL/LDS_COOKIE/LDS_PUERTO",
}


def ejecutar(nombre):
    ruta = os.path.join(PRUEBAS, nombre + ".js")
    entorno = dict(os.environ, LDS_REPO=RAIZ, LDS_JSDOM=ruta_jsdom())
    if nombre in REQUIEREN_SERVIDOR:
        faltan = [v for v in ("LDS_ARBOL", "LDS_COOKIE") if not entorno.get(v)]
        if faltan:
            return {"ok": None, "correctas": 0, "fallidas": 0,
                    "detalle": "NO VERIFICABLE sin " + ", ".join(faltan)}
    try:
        p = subprocess.run(["node", ruta], capture_output=True, text=True,
                           timeout=600, cwd=RAIZ, env=entorno)
    except subprocess.TimeoutExpired:
        return {"ok": False, "correctas": 0, "fallidas": 0,
                "detalle": "TIMEOUT (>600s)"}
    salida = (p.stdout or "") + (p.stderr or "")
    buenas = sum(1 for l in salida.splitlines() if "✔" in l)
    malas = sum(1 for l in salida.splitlines() if "✗" in l)
    if not salida.strip():
        buenas, malas = 0, 1
    if p.returncode != 0 and not malas:
        malas = 1
    return {"ok": p.returncode == 0 and malas == 0,
            "correctas": buenas, "fallidas": malas,
            "detalle": (salida.strip().splitlines() or [""])[-1][:150]}


def main():
    args = sys.argv[1:]
    solo = None
    if "--solo" in args:
        solo = args[args.index("--solo") + 1]
    if ruta_jsdom() is None:
        print("  ✗ jsdom no encontrado (LDS_JSDOM o %s)." % JSDOM_POR_DEFECTO)
        print("    Instálalo fuera del repo:  mkdir -p /tmp/lds_jsdom && "
              "cd /tmp/lds_jsdom && npm install jsdom")
        return 2
    lista = [solo] if solo else baterias()
    print("═" * 74)
    print("  BATERÍAS FRONTALES LibraryDS (jsdom en %s)" % ruta_jsdom())
    print("═" * 74)
    tot_b = tot_m = 0
    fallos = []
    no_verificables = []
    for n in lista:
        r = ejecutar(n)
        if r["ok"] is None:
            estado = "N/V"
        else:
            estado = "OK " if r["ok"] else "FALLA"
        print("  %-26s %-6s %4d correctas  %3d fallidas   %s"
              % (n, estado, r["correctas"], r["fallidas"], r["detalle"]))
        tot_b += r["correctas"]
        tot_m += r["fallidas"]
        if r["ok"] is False:
            fallos.append((n, r["detalle"]))
        elif r["ok"] is None:
            no_verificables.append((n, r["detalle"]))
    print("─" * 74)
    print("  TOTAL: %d correctas, %d fallidas, %d baterías ejecutadas"
          % (tot_b, tot_m, len(lista)))
    if fallos:
        for n, d in fallos:
            print("    · %s → %s" % (n, d))
    if no_verificables:
        print("    NO VERIFICABLES (requieren servidor vivo):")
        for n, d in no_verificables:
            print("      · %s → %s" % (n, d))
    print("═" * 74)
    return 1 if tot_m else 0


if __name__ == "__main__":
    sys.exit(main())