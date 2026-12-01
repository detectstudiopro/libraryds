#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Pre-renderiza el texto del manual en el HTML (SEO-MANUAL-PUBLICO-001, v3.20.22).

## Problema que resuelve

`frontend/manual/index.html` es la página pública del manual, pero **todo su texto
vivo** estaba en `dic_manual.js` y lo escribía en el navegador la función `aplicar()`
de JavaScript. Sin JavaScript el visitante —y también Google en una lectura simple
del HTML— solo veía 31 caracteres («LibraryDS — Manual 📚 · ES CA EN»).

## Qué hace

1. Lee el diccionario español de `dic_manual.js` (el idioma por defecto que ya se
   sirve a los rastreadores, igual que hace la portada).
2. Escribe ese texto en el propio `index.html`:
   - cada `<etiqueta ... data-mk="clave">` recibe el texto correspondiente;
   - cada `<input ... data-mk-ph="clave">` recibe su `placeholder`;
   - el índice `<ol id="indice-lista">` se rellena con los 20 capítulos, con sus
     enlaces internos (`#cap-…`).
3. Reescribe el `<title>` y añade un `<meta name="description">` con texto real.
4. Completa los `alt` de las figuras del manual, que estaban vacíos.

El JavaScript **no se toca**: `dic_manual.js` sigue siendo la fuente de verdad y
`aplicar()` sigue cambiando de idioma (es/ca/en), buscando e imprimiendo. El texto
pre-renderizado es el mismo, así que el resultado es idéntico con y sin JavaScript.

El script es idempotente: ejecutarlo dos veces deja el fichero byte a byte igual.

## Uso

    python3 herramientas/manual_pre_render.py            # aplica
    python3 herramientas/manual_pre_render.py --check    # solo comprueba
    python3 herramientas/manual_pre_render.py --check --verbose

Salida: `TODO OK` (código 0) o `HAY FALLOS` (código 1), como las demás baterías.
"""
import html
import os
import re
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MANUAL = os.path.join(BASE, "frontend", "manual")
HTML = os.path.join(MANUAL, "index.html")
DICC = os.path.join(MANUAL, "dic_manual.js")

MIN_TEXTO = 6000  # el manual tiene mucho más texto que estos 31 caracteres

_claves = []
_fallos = []


def _ok(mensaje):
    _claves.append(mensaje)
    print("  ✓ %s" % mensaje)


def _fallo(mensaje):
    _fallos.append(mensaje)
    print("  ✗ %s" % mensaje)


def leer_diccionario(ruta, idioma="es"):
    """Devuelve {clave: texto} del bloque `idioma` de dic_manual.js.

    El fichero es un `var MANUAL = { es: {...}, ca: {...}, en: {...} }` con las
    claves a dos espacios de sangría; no contiene secuencias de escape.
    """
    src = open(ruta, encoding="utf-8").read()
    m = re.search(idioma + r":\s*\{(.*?)\n\}(?:,|\s*\})", src, re.S)
    if not m:
        return {}
    pares = re.findall(r'^\s{2}([a-z_0-9]+):\s*"([^"]*)"\s*,?\s*$', m.group(1), re.M)
    return dict(pares)


def texto_visible(contenido_html):
    """Caracteres que vería un visitante (y un rastreador) sin JavaScript."""
    sin = re.sub(r"<script.*?</script>|<style.*?</style>|<title>.*?</title>",
                 "", contenido_html, flags=re.S)
    txt = html.unescape(re.sub(r"<[^>]+>", " ", sin))
    return " ".join(txt.split())


def pre_renderizar(contenido, dic, capitulos):
    """Devuelve el HTML con el texto ya dentro. No depende de JavaScript."""
    contador = {"texto": 0, "ph": 0, "indice": 0, "alt": 0}

    def _texto(m):
        apertura, clave, _interior, cierre = m.groups()
        if clave not in dic:
            return m.group(0)
        contador["texto"] += 1
        return apertura + html.escape(dic[clave], quote=False) + cierre

    contenido = re.sub(
        r'(<[a-zA-Z][^>]*\bdata-mk="([^"]+)"[^>]*>)(.*?)(</[a-zA-Z][^>]*>)',
        _texto, contenido, flags=re.S)

    def _placeholder(m):
        clave = m.group(2)
        if clave not in dic:
            return m.group(0)
        etiqueta = re.sub(r'\splaceholder="[^"]*"', "", m.group(1)).rstrip(">").rstrip("/")
        contador["ph"] += 1
        return '%s placeholder="%s">' % (etiqueta, html.escape(dic[clave]))

    contenido = re.sub(r"(<input\b[^>]*\bdata-mk-ph=\"([^\"]+)\"[^>]*>)",
                       _placeholder, contenido)

    def _indice(m):
        etiqueta = m.group(1)
        lineas = []
        for id_cap, clave in capitulos:
            titulo = html.escape(dic.get(clave, id_cap))
            lineas.append('        <li><a href="#%s" data-cap="%s">%s</a></li>'
                          % (id_cap, id_cap, titulo))
            contador["indice"] += 1
        return etiqueta + "\n" + "\n".join(lineas) + "\n    </ol>"

    contenido = re.sub(r"(<ol id=\"indice-lista\">)(.*?)(</ol>)",
                       _indice, contenido, flags=re.S)

    titulo = ("Manual de LibraryDS · cómo usar el detector de IA, el traductor, "
              "el análisis literario, el corrector y el escritor")
    contenido = re.sub(r"<title>.*?</title>", "<title>%s</title>" % titulo,
                       contenido, count=1, flags=re.S)
    descripcion = dic.get("man_intro", "")[:300]
    if descripcion and '<meta name="description"' not in contenido:
        contenido = contenido.replace(
            "<title>",
            '<meta name="description" content="%s">\n<title>'
            % html.escape(descripcion), 1)

    def _alt(m):
        etiqueta = m.group(0)
        if "alt=" in etiqueta:
            return etiqueta
        contador["alt"] += 1
        return etiqueta[:-1] + ' alt="%s">' % html.escape(
            dic.get("man_titulo", "Manual de LibraryDS"))

    contenido = re.sub(r'<img\b[^>]*src="img/[^"]*"[^>]*>/', _alt, contenido)
    return contenido, contador


def comprobaciones(contenido, dic, capitulos):
    """El fichero servido ya no debe depender del JS para leerse."""
    vis = texto_visible(contenido)
    print("— texto visible sin JavaScript —")
    if len(vis) >= MIN_TEXTO:
        _ok("el HTML lleva %d caracteres de texto" % len(vis))
    else:
        _fallo("solo %d caracteres de texto" % len(vis))
    for clave in ("cap_bienvenida_titulo", "cap_traduccion_titulo",
                  "cap_ia_titulo", "cap_escritor_titulo", "cap_problemas_titulo"):
        valor = dic.get(clave, "")
        if valor and html.unescape(valor) not in vis:
            _fallo("falta el texto de %s (%s)" % (clave, valor))

    print("— índice, claves y recursos —")
    enlaces = re.findall(r'<a href="(#[a-z-]+)"', contenido)
    if len(enlaces) == len(capitulos) and enlaces:
        _ok("el índice trae %d enlaces internos" % len(enlaces))
    else:
        _fallo("el índice trae %d enlaces, se esperaban %d"
               % (len(enlaces), len(capitulos)))
    if not set(enlaces) - set("#" + c[0] for c in capitulos):
        _ok("los capítulos enlazados existen")
    else:
        _fallo("hay enlaces a capítulos inexistentes")

    claves_html = set(re.findall(r'data-mk(?:-ph)?="([^"]+)"', contenido))
    if len(claves_html) > 100:
        _ok("las claves data-mk se conservan (%d)" % len(claves_html))
    else:
        _fallo("solo %d claves data-mk" % len(claves_html))
    if not claves_html - set(dic):
        _ok("todas las claves del HTML están en el diccionario")
    else:
        _fallo("claves sin diccionario: %s" % sorted(claves_html - set(dic))[:5])

    for patron in ("/Users/", "/share/", "/private/var", "gsk_", "Bearer "):
        if patron in contenido:
            _fallo("fuga de información: %s" % patron)


def main():
    solo_comprobar = "--check" in sys.argv
    verbose = "--verbose" in sys.argv

    print("— pre-render del manual (es) en %s —" % os.path.relpath(HTML, BASE))
    dic = leer_diccionario(DICC, "es")
    if dic:
        _ok("diccionario español: %d claves" % len(dic))
    else:
        _fallo("no se pudo leer el diccionario español")

    contenido = open(HTML, encoding="utf-8").read()
    capitulos = re.findall(r'\["([a-z-]+)", "([a-z_0-9]+)"\]', contenido)
    if capitulos:
        _ok("capítulos encontrados: %d" % len(capitulos))
    else:
        _fallo("no se encontró la lista de capítulos")

    nuevo, contador = pre_renderizar(contenido, dic, capitulos)
    if verbose:
        print("    textos: %d · placeholders: %d · índice: %d · alt: %d"
              % (contador["texto"], contador["ph"], contador["indice"],
                 contador["alt"]))

    if solo_comprobar:
        comprobaciones(nuevo, dic, capitulos)
    else:
        if nuevo == contenido:
            _ok("el fichero ya estaba pre-renderizado")
        else:
            with open(HTML, "w", encoding="utf-8") as f:
                f.write(nuevo)
            _ok("escrito index.html (%d → %d bytes)"
                % (len(contenido.encode()), len(nuevo.encode())))
        # segunda pasada: tiene que quedar byte a byte igual
        con_disco = open(HTML, encoding="utf-8").read()
        if pre_renderizar(con_disco, dic, capitulos)[0] == con_disco:
            _ok("idempotente: una segunda ejecución no cambia nada")
        else:
            _fallo("no es idempotente")
        comprobaciones(con_disco, dic, capitulos)

    print("\n%s  (%d correctas, %d fallos)"
          % ("TODO OK" if not _fallos else "HAY FALLOS", len(_claves), len(_fallos)))
    sys.exit(1 if _fallos else 0)


if __name__ == "__main__":
    main()