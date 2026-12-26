#!/usr/bin/env python3
"""Genera TODOS los iconos de LibraryDS a partir del icns maestro.

El diseño aprobado es el icono de DetectStudio (libro en crema/burdeos/azul
sobre tarjeta redondeada con fondo oscuro). Este script NO dibuja: deriva.

Fuente:  despliegue/icono_maestro.icns  (1024x1024, copiado del app de macOS)
Sale:    frontend/img/icono-{180,192,32,512,512-maskable}.png  (PWA / iPhone)
         despliegue/addon/icon.png (128) y addon/logo.png (512)  (Home Assistant)

Uso:  python3 despliegue/icono.py
"""
import os

from PIL import Image

BASE = os.path.dirname(os.path.abspath(__file__))
MAESTRO = os.path.join(BASE, "icono_maestro.icns")
IMG_DIR = os.path.join(BASE, "..", "frontend", "img")
ADDON_DIR = os.path.join(BASE, "addon")


def maestro():
    im = Image.open(MAESTRO).convert("RGBA")
    if im.size != (1024, 1024):
        im = im.resize((1024, 1024), Image.LANCZOS)
    return im


def main():
    os.makedirs(IMG_DIR, exist_ok=True)
    os.makedirs(ADDON_DIR, exist_ok=True)
    m = maestro()

    # PWA / iPhone (el icns ya es opaco y full-bleed: sirve también maskable)
    m.resize((512, 512), Image.LANCZOS).save(
        os.path.join(IMG_DIR, "icono-512.png"))
    m.resize((512, 512), Image.LANCZOS).save(
        os.path.join(IMG_DIR, "icono-512-maskable.png"))
    m.resize((192, 192), Image.LANCZOS).save(
        os.path.join(IMG_DIR, "icono-192.png"))
    m.resize((180, 180), Image.LANCZOS).save(
        os.path.join(IMG_DIR, "icono-180.png"))
    m.resize((32, 32), Image.LANCZOS).save(
        os.path.join(IMG_DIR, "icono-32.png"))

    # Home Assistant (convención del add-on de SkateDS: icon.png + logo.png)
    m.resize((128, 128), Image.LANCZOS).save(
        os.path.join(ADDON_DIR, "icon.png"))
    m.resize((512, 512), Image.LANCZOS).save(
        os.path.join(ADDON_DIR, "logo.png"))

    for f in sorted(os.listdir(IMG_DIR)):
        print("frontend/img/" + f)
    print("despliegue/addon/icon.png")
    print("despliegue/addon/logo.png")


if __name__ == "__main__":
    main()
