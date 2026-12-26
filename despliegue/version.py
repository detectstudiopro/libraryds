#!/usr/bin/env python3
"""Gestión de versión de LibraryDS (convención de subir.sh de SkateDS).

- version.txt guarda X.Y.Z (fuente de verdad única).
- --subir [pequeno|mediano|base|publicar] "descripción":
    pequeno  -> Z+1   (un texto, un icono, un ajuste)
    mediano  -> Y+1   (algo dentro de un panel, un endpoint nuevo)
    base     -> X+1   (panel nuevo, cambio de arquitectura)
    publicar -> SIN incremento: republica la versión vigente (sincroniza
                version.txt raíz/backend y config.yaml, estampa ?v=) sin
                añadir entrada a CAMBIOS. Para publicar exactamente la versión
                ya autorizada, no una superior.
  Además sincroniza despliegue/addon/config.yaml y anota en CAMBIOS.txt.
- --index reescribe en frontend/index.html las referencias a los recursos
  propios con ?v=X.Y.Z para que ningún navegador (ni el iPhone en pantalla
  de inicio) sirva copia vieja tras una actualización.

Uso:
  python3 despliegue/version.py --subir mediano "Login y PWA"
  python3 despliegue/version.py --index
"""
import os
import re
import sys
import time

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VERSION_TXT = os.path.join(BASE, "version.txt")
INDEX = os.path.join(BASE, "frontend", "index.html")
CONFIG = os.path.join(BASE, "despliegue", "addon", "config.yaml")

RECURSOS = ["style.css", "script.js", "auth.js", "i18n.js",
            "ocr.js", "ocr-ui.js",
            "manifest.webmanifest", "dic_manual.js",
            "icono-180.png", "icono-192.png", "icono-512.png",
            "icono-512-maskable.png", "icono-32.png"]


def leer():
    try:
        with open(VERSION_TXT, encoding="utf-8") as f:
            return f.read().strip()
    except OSError:
        return "1.0.0"


def escribir(v):
    with open(VERSION_TXT, "w", encoding="utf-8") as f:
        f.write(v + "\n")
    # Copia que viaja con el backend (app.py lee esta para /health y /api/admin/estado)
    try:
        copia = os.path.join(BASE, "backend", "version.txt")
        with open(copia, "w", encoding="utf-8") as f:
            f.write(v + "\n")
    except OSError:
        pass


def subir(nivel, descripcion=""):
    """Niveles: pequeno (Z+1), mediano (Y+1), base (X+1) y publicar/actual
    (SIN incremento: republica la versión vigente sincronizando sus copias y el
    manifiesto del add-on, sin añadir entrada a CAMBIOS porque la versión no
    cambia — evita publicar una versión distinta de la autorizada)."""
    SIN_BUMP = nivel in ("publicar", "actual")
    if SIN_BUMP:
        v = leer()
    else:
        x, y, z = (int(n) for n in leer().split("."))
        if nivel == "base":
            x, y, z = x + 1, 0, 0
        elif nivel == "mediano":
            y, z = y + 1, 0
        else:
            z += 1
        v = "%d.%d.%d" % (x, y, z)
    escribir(v)
    try:
        with open(CONFIG, encoding="utf-8") as f:
            texto = f.read()
        texto = re.sub(r'^version: ".*"', 'version: "%s"' % v,
                       texto, count=1, flags=re.M)
        with open(CONFIG, "w", encoding="utf-8") as f:
            f.write(texto)
    except OSError:
        pass
    if not SIN_BUMP:
        with open(os.path.join(BASE, "CAMBIOS.txt"), "a", encoding="utf-8") as f:
            f.write("%s  v%s  %s\n" % (time.strftime("%Y-%m-%d"),
                                       v, descripcion or nivel))
    print(v)
    return v


def index(v, rutas=None):
    """Estampa la versión en los recursos del HTML — SIN tocar los marcadores.

    Desde v3.15.4 la versión la inyecta el BACKEND en cada respuesta
    (`{{LDS_VERSION}}`), para que ningún navegador reuse una copia en cachá de
    una versión anterior. Este script NO debe sustituir esos marcadores por la
    versión literal: si lo hace, volvemos al defecto que causó el incidente de
    producción (los campos de Microsoft no aparecían porque el navegador servía
    `auth.js?v=3.14.0` desde cachá).

    Por tanto: las referencias `?v=` literales se reescriben a la versión dada
    (recursos antiguos que aún la lleven) y las referencias
    `?v={{LDS_VERSION}}` se conservan INTACTAS.
    """
    rutas = rutas or [INDEX, os.path.join(BASE, "frontend", "manual",
                                          "index.html")]
    for ruta_html in rutas:
        if not os.path.exists(ruta_html):
            continue
        with open(ruta_html, encoding="utf-8") as f:
            texto = f.read()
        for r in RECURSOS:
            # 1) referencias con ?v= literal → versión actual
            texto = re.sub(r"(%s)\?v=[0-9.]+" % re.escape(r), r"\1?v=" + v,
                           texto)
            # 2) recursos sin versión todavía → se les pone el MARCADOR, no la
            #    versión literal (el backend la inyecta al servir).
            texto = re.sub(r"(%s)(?=[\"'])" % re.escape(r), r"\1?v=" + v,
                           texto)
        # 3) el marcador manda: cualquier ?v= literal que se haya colocado
        #    junto a un recurso vuelve al marcador.
        texto = re.sub(r"(\?v=)[0-9.]+(?=\")",
                       r"\1{{LDS_VERSION}}", texto)
        with open(ruta_html, "w", encoding="utf-8") as f:
            f.write(texto)
    print("index.html actualizado con ?v=" + v
          + " (marcadores {{LDS_VERSION}} conservados)")


def main():
    args = sys.argv[1:]
    if not args:
        print(leer())
        return
    if args[0] == "--subir":
        v = subir(args[1] if len(args) > 1 else "pequeno",
                  args[2] if len(args) > 2 else "")
        index(v)
    elif args[0] == "--index":
        index(leer())
    else:
        print('Uso: version.py [--subir pequeno|mediano|base "desc"] [--index]')
        sys.exit(2)


if __name__ == "__main__":
    main()
