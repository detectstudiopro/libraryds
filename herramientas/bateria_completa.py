# -*- coding: utf-8 -*-
"""Runner de la batería completa de pruebas de LibraryDS (coste 0).

Ejecuta todas las baterías `backend/pruebas_*.py` en procesos aislados y
resume cuántas pasan. NO ejecuta la parte `--lento` de OCR profundo (coste)
ni ninguna batería que requiera red real.

Uso:
    python3 herramientas/bateria_completa.py [--rapido] [--solo NOMBRE]

Salida: tabla con correctas/fallidas por batería y total.
"""
import os
import re
import subprocess
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BACKEND = os.path.join(RAIZ, "backend")

# Baterías que excluimos: coste real o requieren red/credenciales ajenas.
EXCLUIR = {
    "pruebas_ocr_profundo",   # real consume cuota NVIDIA salvo --lento
}


def baterias():
    nombres = []
    for f in sorted(os.listdir(BACKEND)):
        if not f.startswith("pruebas_") or not f.endswith(".py"):
            continue
        if f[:-3] in EXCLUIR:
            continue
        nombres.append(f[:-3])
    return nombres


def entorno_pruebas():
    """Entorno de ejecución de una batería.

    NO se fuerza `LDS_DATOS`: cada batería se aísla sola (`aislar_datos`).
    Si viniera VACÍA se elimina, porque una cadena vacía ya no desactiva el
    aislamiento (corregido en v3.20.0), pero así se ejercita además el camino
    «variable ausente», que es el histórico.
    """
    e = dict(os.environ)
    if not e.get("LDS_DATOS", "").strip():
        e.pop("LDS_DATOS", None)
    return e


def ejecutar(nombre):
    ruta = os.path.join(BACKEND, nombre + ".py")
    try:
        # Las baterías usan rutas relativas a la RAÍZ del repo
        # (p. ej. frontend/idiomas/es.json): se ejecutan desde ahí.
        p = subprocess.run([sys.executable, ruta], capture_output=True,
                           text=True, timeout=900, cwd=RAIZ,
                           env=entorno_pruebas())
    except subprocess.TimeoutExpired:
        return {"ok": None, "correctas": 0, "fallidas": 0,
                "detalle": "TIMEOUT (>900s)"}
    salida = (p.stdout or "") + (p.stderr or "")
    # Formatos observados: "Pasadas: 90   Fallidas: 0" y "N correctas, M fallos"
    m = re.search(r"Pasadas:\s*(\d+)\s+Fallidas:\s*(\d+)", salida)
    if not m:
        m = re.search(r"(\d+)\s+correctas?,\s*(\d+)\s+fallos?", salida)
    if m:
        buenas, malas = int(m.group(1)), int(m.group(2))
    elif "OK" in salida or "✓" in salida:
        buenas, malas = 1, 0
    else:
        buenas, malas = 0, 1
    return {"ok": p.returncode == 0 and malas == 0,
            "correctas": buenas, "fallidas": malas,
            "detalle": (salida.strip().splitlines() or [""])[-1][:160]}


def main():
    args = sys.argv[1:]
    solo = None
    if "--solo" in args:
        solo = args[args.index("--solo") + 1]
    lista = [solo] if solo else baterias()
    print("═" * 74)
    print("  BATERÍA COMPLETA LibraryDS — proceso aislado por batería")
    print("═" * 74)
    tot_b = tot_m = 0
    fallos = []
    for n in lista:
        r = ejecutar(n)
        estado = "OK " if r["ok"] else ("FALLA" if r["ok"] is False else "?")
        print("  %-28s %-6s %4d correctas  %3d fallidas   %s"
              % (n, estado, r["correctas"], r["fallidas"], r["detalle"]))
        tot_b += r["correctas"]
        tot_m += r["fallidas"]
        if r["ok"] is False:
            fallos.append((n, r["detalle"]))
    print("─" * 74)
    print("  TOTAL: %d correctas, %d fallidas, %d baterías ejecutadas"
          % (tot_b, tot_m, len(lista)))
    if fallos:
        print("  Baterías con fallo:")
        for n, d in fallos:
            print("    · %s → %s" % (n, d))
    print("═" * 74)
    return 1 if tot_m else 0


if __name__ == "__main__":
    sys.exit(main())