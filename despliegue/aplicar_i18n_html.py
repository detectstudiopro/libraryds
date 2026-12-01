#!/usr/bin/env python3
"""Marca el HTML estático con data-i18n (Bloque D, v2.5.16) — versión segura.

Dos reglas para no romper el HTML:

1. Etiqueta con texto: <label for="x">Texto</label>  ->
                      <label for="x" data-i18n="clave">Texto</label>
   El atributo se inserta DENTRO de la etiqueta de apertura, nunca después de
   un cierre.

2. Icono + texto (nav y ribbon): <span class="nav-icon">📄</span> Documento ->
   <span class="nav-icon">📄</span><span data-i18n="nav_documento">Documento</span>
   El nodo de texto suelto se envuelve en un span: no se toca el icono.

No modifica textos: solo añade atributos y spans. Verifica con
`node --check`/`python3 -c "import html.parser"` y con un vistazo al diff.

Uso:  python3 despliegue/aplicar_i18n_html.py
"""
import json
import os
import re
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUTA_HTML = os.path.join(RAIZ, "frontend", "index.html")
RUTA_ES = os.path.join(RAIZ, "frontend", "idiomas", "es.json")

# Contenido técnico que no se traduce (tipografías, letras de formato,
# nombres de idioma en su propio idioma —práctica estándar de i18n—).
NO_TEXTO = {"Georgia", "Arial", "Helvetica", "Times New Roman",
            "Courier New", "B", "I", "U", "S", "🅰️", "&times;", "—", "→",
            "English", "Català", "Français", "Deutsch", "Italiano",
            "Português", "Español", "llama-3.1-8b-instant",
            "llama-3.3-70b-versatile"}


def main():
    es = json.load(open(RUTA_ES, encoding="utf-8"))
    val_a_clave = {}
    for clave, valor in es.items():
        val_a_clave.setdefault(valor.strip(), clave)

    html = open(RUTA_HTML, encoding="utf-8").read()
    original = html
    puestas = 0

    # ── regla 2: nodo de texto tras un <span ...>icono</span> (nav y ribbon) ──
    # El match consume el '<' del cierre siguiente: hay que devolverlo.
    def tras_span(m):
        nonlocal puestas
        etiqueta, icono, texto = m.group(1), m.group(2), m.group(3)
        t = texto.strip()
        if t in NO_TEXTO or not t:
            return m.group(0)
        clave = val_a_clave.get(t)
        if not clave:
            return m.group(0)
        puestas += 1
        return f'{etiqueta}{icono}</span><span data-i18n="{clave}">{texto}</span><'

    html = re.sub(r'(<span[^>]*>)([^<>]*)</span>([^<>{}]+)<', tras_span, html)

    # ── regla 1: atributos dentro de la etiqueta de apertura ──
    def abrir(m):
        nonlocal puestas
        inicio, attrs, texto, cierre = (m.group(1), m.group(2),
                                        m.group(3), m.group(4))
        t = texto.strip()
        if t in NO_TEXTO or not t or len(t) > 62:
            return m.group(0)
        clave = val_a_clave.get(t)
        if not clave:
            return m.group(0)
        if "data-i18n" in attrs:
            return m.group(0)
        puestas += 1
        return f'{inicio}{attrs} data-i18n="{clave}"{cierre}{texto}{cierre[0]}>'

    # Solo etiquetas que abren con <nombre ...> y cierran con </mismo>
    html = re.sub(r'(<([a-z][a-z0-9]*))((?:\s[^<>]*)?)>\s*([^<>{}]+?)\s*(</\2>)',
                  lambda m: m.group(0), html)  # marcador de posición (no-op)
    # Aplicación real: una etiqueta con texto hijo directo
    patron = re.compile(
        r'(<([a-zA-Z][a-zA-Z0-9]*))((?:\s[^<>]*?)?)(>)([^<>{}]{1,62}?)(</\2>)')
    def poner(m):
        nonlocal puestas
        ape, etiqueta, attrs, cierra, texto, fin = m.groups()
        t = texto.strip()
        if not t or t in NO_TEXTO:
            return m.group(0)
        clave = val_a_clave.get(t)
        if not clave or "data-i18n" in attrs:
            return m.group(0)
        puestas += 1
        return f'{ape}{attrs} data-i18n="{clave}"{cierra}{texto}{fin}'

    html = patron.sub(poner, html)

    # ── atributos title y placeholder ──
    def attrs(m):
        nonlocal puestas
        nombre, valor = m.group(1), m.group(2)
        clave = val_a_clave.get(valor.strip())
        if not clave:
            return m.group(0)
        marca = ("data-i18n-title" if nombre == "title"
                 else "data-i18n-placeholder")
        if marca in m.group(0):
            return m.group(0)
        puestas += 1
        return f'{marca}="{clave}" {nombre}="{valor}"'

    html = re.sub(r'\b(title|placeholder)="([^"]*)"', attrs, html)

    if html != original:
        open(RUTA_HTML, "w", encoding="utf-8").write(html)
    print(f"  marcas data-i18n colocadas: {puestas}")
    print(f"  data-i18n en el HTML: {html.count('data-i18n')}")


if __name__ == "__main__":
    main()
