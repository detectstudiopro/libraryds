#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Auditoría UI 2026-12-23: regresiones de interfaz sin servidor.

Comprueba los defectos encontrados y corregidos en la auditoría forense
de UI (ver docs/2026-12-23-AUDITORIA-UI.md):

  1. i18n.js arranca con la preferencia guardada (no con 'es'): la carrera
     con auth.js dejaba la interfaz en castellano en la mayoría de
     arranques ca/en y reescribía la preferencia.
  2. aplicarDOM no copia el tooltip sobre la etiqueta del botón (el
     ribbon mostraba «Poner tu firma en el documento» en vez de «Firma»),
     traduce también el nodo raíz y el atributo aria-label.
  3. Iconografía propia: ribbon, navegación y cabecera usan los SVG de
     frontend/img/iconos-ui/ (sin emoji de estoc) y todos existen.
  4. Firma/Dibujo traducen con window.i18n y tienen lienzo propio si
     /vendor/ no trae signature_pad/atrament.
  5. Los diccionarios ca/es/en tienen las mismas claves y las claves
     herr_*/exp_* usadas por la UI existen en los tres.

Uso:  python3 backend/pruebas_ui.py
"""
import json
import os
import re
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRONT = os.path.join(RAIZ, "frontend")

OK, FALLOS = [], []


def check(nombre, condicion, detalle=""):
    if condicion:
        OK.append(nombre)
        print("  ✓ %s" % nombre)
    else:
        FALLOS.append(nombre)
        print("  ✗ %s %s" % (nombre, detalle))


def leer(ruta):
    with open(os.path.join(FRONT, ruta), encoding="utf-8") as f:
        return f.read()


def main():
    i18n = leer("i18n.js")
    html = leer("index.html")
    firma = leer("firma-dibujo.js")
    script = leer("script.js")

    print("— 1. Arranque de idioma sin carrera —")
    check("actual arranca desde localStorage",
          "localStorage.getItem(CLAVE_STORAGE)" in i18n.split("var listo")[0])
    check("último cambio de idioma gana (secuencia)",
          "_secuenciaCambio" in i18n)

    print("— 2. aplicarDOM —")
    check("no copia el tooltip sobre el span etiqueta",
          "span.textContent = texto" not in i18n)
    check("traduce el nodo raíz (option dinámica)",
          "raiz.matches(selector)" in i18n)
    check("traduce data-i18n-aria", "data-i18n-aria" in i18n)

    print("— 3. Iconografía propia —")
    ribbon = html[html.index('id="ribbon"'):html.index("</nav>")]
    check("ribbon+nav sin emoji de estoc",
          not re.search(r"[✂📋📌↩↪🅰🖍⬅↔➡🔊🌐🗣💬🔢✍✏🖼📖❓📄📊✨🔤🤖]", ribbon))
    iconos = set(re.findall(r'img/iconos-ui/([a-z\-]+)\.svg', html))
    check("hay iconos propios referenciados (%d)" % len(iconos), len(iconos) >= 30)
    faltan = [n for n in iconos
              if not os.path.exists(os.path.join(FRONT, "img", "iconos-ui", n + ".svg"))]
    check("todos los iconos referenciados existen", not faltan, str(faltan))

    print("— 4. Firma/Dibujo —")
    check("traduce con window.i18n", "window.i18n.t(clave)" in firma)
    check("lienzo propio sin vendor", "lienzoPropio" in firma)

    print("— 5. Diccionarios —")
    dics = {}
    for lang in ("ca", "es", "en"):
        with open(os.path.join(FRONT, "idiomas", lang + ".json"),
                  encoding="utf-8") as f:
            dics[lang] = json.load(f)
    check("mismas claves ca/es/en",
          set(dics["ca"]) == set(dics["es"]) == set(dics["en"]))
    for prefijo in ("herr_", "exp_"):
        usadas = set(re.findall(r"['\"](%s[a-z_]+)['\"]" % prefijo,
                                 firma + script))
        check("claves %s* existen en los tres" % prefijo,
              all(k in dics[l] for k in usadas for l in dics),
              str([k for k in usadas if k not in dics["es"]]))
    check("adm_error_generico existe (antes salía en crudo)",
          all("adm_error_generico" in dics[l] for l in dics))

    print("\n%d correctas, %d fallos" % (len(OK), len(FALLOS)))
    return 1 if FALLOS else 0


if __name__ == "__main__":
    sys.exit(main())
