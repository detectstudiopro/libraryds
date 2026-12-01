#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Pruebas del manual de LibraryDS (v2.8.0).

Comprueba, sin servidor:
  1. Las claves data-mk del HTML existen en los tres diccionarios (es/ca/en)
     y los tres diccionarios tienen exactamente las mismas claves.
  2. Todos los capítulos del índice existen como secciones en el HTML.
  3. Todas las imágenes referenciadas existen en disco.
  4. No hay rutas internas (/Users/, /share/, /private/var) ni recursos
     externos (http://, https:// ajenos) ni patrones de secretos.
  5. El HTML referencia el diccionario con su sello de versión.

Uso:
  python3 backend/pruebas_manual.py
  python3 backend/pruebas_manual.py --url http://127.0.0.1:5110   # + HTTP
"""
import json
import os
import re
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MANUAL = os.path.join(BASE, "frontend", "manual")

_OK, _FALLOS = [], []


def check(nombre, condicion, detalle=""):
    if condicion:
        _OK.append(nombre)
        print("  ✓ %s" % nombre)
    else:
        _FALLOS.append("%s %s" % (nombre, detalle))
        print("  ✗ %s  %s" % (nombre, detalle))


def claves_dic(ruta):
    src = open(ruta, encoding="utf-8").read()
    m = re.search(r"%s:\s*\{(.*?)\n\},?" % "es", src, re.S)
    es = set(re.findall(r"^\s{2}([a-z_0-9]+):", m.group(1), re.M)) if m else set()
    total = []
    for lang in ("es", "ca", "en"):
        mm = re.search(lang + r":\s*\{(.*?)\n\}(?:,|\s*\})", src, re.S)
        if mm:
            total.append(set(re.findall(r"^\s{2}([a-z_0-9]+):",
                                        mm.group(1), re.M)))
    return es, total


def main():
    html = open(os.path.join(MANUAL, "index.html"), encoding="utf-8").read()
    dic_path = os.path.join(MANUAL, "dic_manual.js")

    print("— 1. Paridad de claves (HTML ↔ es/ca/en) —")
    usadas = set(re.findall(r'data-mk(?:-ph)?="([a-z_0-9]+)"', html))
    es, total = claves_dic(dic_path)
    check("el HTML referencia %d claves" % len(usadas), len(usadas) > 100,
          "encontradas %d" % len(usadas))
    check("todas las claves del HTML existen en es",
          usadas <= es, "faltan: %s" % sorted(usadas - es)[:5])
    if len(total) == 3:
        check("ca tiene las mismas claves que es", total[0] == total[1],
              "faltan: %s" % sorted(total[0] - total[1])[:5])
        check("en tiene las mismas claves que es", total[0] == total[2],
              "faltan: %s" % sorted(total[0] - total[2])[:5])
    else:
        check("los tres diccionarios están completos", False,
              "solo %d bloques" % len(total))

    print("— 2. Capítulos —")
    caps_html = set(re.findall(r'<section class="cap" id="([a-z-]+)"', html))
    caps_js = set(re.findall(r'\["([a-z-]+)", "[a-z_0-9]+"\]', html))
    check("hay %d secciones de capítulo" % len(caps_html),
          len(caps_html) >= 19, "encontradas %d" % len(caps_html))
    check("el índice JS cubre todas las secciones",
          caps_js and caps_js <= caps_html,
          "faltan: %s" % sorted(caps_html - caps_js)[:5])

    print("— 3. Imágenes y recursos —")
    faltan = []
    for src in re.findall(r'(?:src|href)="(img/[^"]+)"', html):
        if not os.path.exists(os.path.join(MANUAL, src)):
            faltan.append(src)
    check("todas las imágenes referenciadas existen", not faltan,
          "faltan: %s" % faltan)
    check("el diccionario se referencia con sello de versión",
          "dic_manual.js?v=" in html)

    print("— 4. Sin fugas de información —")
    fugas = []
    for patron in ("/Users/", "/share/", "/private/var", "ia_groq",
                   "lds_sesion=", "Bearer ", "gsk_", "LDS-[A-F0-9]{10}"):
        if re.search(patron, html):
            fugas.append(patron)
    dic = open(dic_path, encoding="utf-8").read()
    for patron in ("/Users/", "/share/", "/private/var", "gsk_",
                   "Bearer "):
        if re.search(patron, dic):
            fugas.append(patron + " (dic)")
    check("ni rutas internas ni secretos en el manual", not fugas,
          "fugan: %s" % fugas)
    externos = re.findall(r'(?:src|href)="(https?://[^"]+)"', html)
    check("no depende de recursos externos", not externos,
          "externos: %s" % externos[:3])

    print("— 5. El texto está en el HTML, no solo en el JS (SEO-MANUAL-PUBLICO-001) —")
    def visible(contenido_html):
        """Caracteres que ve un visitante con el JavaScript desactivado.

        Es la medida real para los buscadores: antes de v3.20.22 daba 31.
        """
        import html as _h
        import io as _io
        # quitar guiones, hojas y scripts como un lector simple
        plano = re.sub(r"<script.*?</script>|<style.*?</style>|<title>.*?</title>",
                       "", contenido_html, flags=re.S)
        txt = _h.unescape(re.sub(r"<[^>]+>", " ", plano))
        return " ".join(txt.split())

    vis = visible(html)
    check("el manual sirve texto real sin JavaScript (%d caract.)" % len(vis),
          len(vis) > 6000, "encontrados %d" % len(vis))
    for clave in ("cap_bienvenida_titulo", "cap_traduccion_titulo",
                  "cap_ia_titulo", "cap_escritor_titulo"):
        valor = re.search(r'^\s{2}%s:\s*"([^"]*)"' % clave, dic, re.M)
        if valor:
            check("el HTML contiene «%s»" % valor.group(1)[:34],
                  valor.group(1) in vis)
    check("el índice de capítulos está en el HTML",
          html.count('href="#cap-') >= 20,
          "encontrados %d" % html.count('href="#cap-'))
    check("el diccionario SIGUE siendo la fuente del JS (data-mk intacto)",
          'data-mk="cap_bienvenida_titulo"' in html)

    # el enlace desde la portada tiene que ser una URL real, no un window.open
    portada = open(os.path.join(BASE, "frontend", "index.html"),
                   encoding="utf-8").read()
    print("— 6. La portada enlaza el manual —")
    check("hay un <a href=\"manual/index.html\"> en la portada",
          bool(re.search(r'<a\b[^>]*href="manual/index\.html"', portada)))
    check("el manual no se abre solo con window.open",
          "window.open('manual/index.html'" not in portada)
    check("el enlace del ribbon lleva rel=\"noopener\" al abrir fuera",
          bool(re.search(r'<a\b[^>]*href="manual/index\.html"[^>]*rel="noopener"',
                         portada)))
    check("el pie de la portada también enlaza el manual (visible sin sesión)",
          bool(re.search(r'<div class="app-pie">.*?href="manual/index\.html"',
                         portada, re.S)))

    if "--url" in sys.argv:
        base = sys.argv[sys.argv.index("--url") + 1]
        import urllib.request
        import urllib.error
        print("— 5. HTTP contra %s —" % base)
        for ruta in ("manual/index.html", "manual/dic_manual.js",
                     "manual/img/esquema-login.svg",
                     "manual/img/esquema-interfaz.svg",
                     "manual/img/esquema-roles.svg"):
            try:
                with urllib.request.urlopen(base + "/" + ruta,
                                            timeout=20) as r:
                    check("GET /%s → 200" % ruta, r.status == 200)
            except Exception as e:
                check("GET /%s → 200" % ruta, False, str(e))
        # el manual es público: sin sesión debe servirse
        try:
            with urllib.request.urlopen(base + "/manual/index.html",
                                        timeout=20) as r:
                cuerpo = r.read().decode("utf-8", "replace")
            check("el manual se sirve SIN sesión", "Manual de" in cuerpo
                  or "User Manual" in cuerpo)
        except Exception as e:
            check("el manual se sirve SIN sesión", False, str(e))

    print("\n%s  (%d correctas, %d fallos)" %
          ("TODO OK" if not _FALLOS else "HAY FALLOS", len(_OK), len(_FALLOS)))
    sys.exit(1 if _FALLOS else 0)


if __name__ == "__main__":
    main()
