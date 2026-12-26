#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Pruebas de MAQUETACIÓN: del fichero original a HTML con su formato.

v3.26.0 · backend/maquetar.py — la vista «Original» no muestra el texto
plano, muestra el DOCUMENTO: fuentes, tamaños, colores, sangrías, alineaciones,
tablas, imágenes y saltos de página.

Los ficheros se construyen AQUÍ (con la biblioteca estándar, y un ODT real
hecho con odfpy cuando está disponible) para que la prueba no dependa de nada
externo, igual que pruebas_formatos.py.
"""

import os
import re
import sys
import tempfile
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import aislar_datos  # noqa: E402

aislar_datos.aislar(tempfile.mkdtemp(prefix="lds_maq_"))

OK, FALLO = [], []


def ok(nombre, cond, detalle=""):
    (OK if cond else FALLO).append(nombre)
    print(
        ("  ✔ " if cond else "  ✗ ") + nombre + ("" if cond else " — " + str(detalle))
    )


def seccion(t):
    print("\n" + "─" * 74 + "\n  " + t + "\n" + "─" * 74)


import maquetar as M                                   # noqa: E402

# Las entidades se construyen con chr(38) para que este fichero no dependa de
# como las escriba el editor.
_A = chr(38)

D = tempfile.mkdtemp(prefix="lds_maq_docs_")


def _escribir(nombre, pares):
    p = os.path.join(D, nombre)
    with zipfile.ZipFile(p, "w") as z:
        for interno, texto in pares.items():
            z.writestr(interno, texto)
    return p


STYLES = """<?xml version="1.0" encoding="UTF-8"?>
<office:document-styles xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0"
  xmlns:style="urn:oasis:names:tc:opendocument:xmlns:style:1.0"
  xmlns:fo="urn:oasis:names:tc:opendocument:xmlns:xsl-fo">
 <office:styles>
  <style:default-style style:family="paragraph">
    <style:text-properties fo:font-size="12pt" fo:color="#334455"/>
  </style:default-style>
  <style:style style:name="Titulo" style:family="paragraph">
    <style:paragraph-properties fo:text-align="center" fo:margin-bottom="18pt"/>
    <style:text-properties fo:font-size="26pt" fo:font-family="Georgia" fo:color="#a04000" fo:font-weight="bold"/>
  </style:style>
  <style:style style:name="Capitulo" style:family="paragraph">
    <style:paragraph-properties fo:text-align="center" fo:margin-top="24pt" fo:font-size="17pt"/>
    <style:text-properties fo:font-family="Georgia" fo:font-weight="bold" fo:color="#2c1810"/>
  </style:style>
  <style:style style:name="Cuerpo" style:family="paragraph">
    <style:paragraph-properties fo:margin-left="2cm" fo:margin-right="2cm"
      fo:text-indent="1cm" fo:text-align="justify"/>
    <style:text-properties fo:font-size="11.5pt" fo:font-family="Times New Roman"/>
  </style:style>
  <style:style style:name="Rojo" style:family="text">
    <style:text-properties fo:color="#cc0000" fo:font-weight="bold" fo:font-style="italic"/>
  </style:style>
  <style:style style:name="Sub" style:family="text">
    <style:text-properties style:text-underline-style="solid"/>
  </style:style>
  <style:style style:name="Fondo" style:family="text">
    <style:text-properties fo:background-color="#fff3c4"/>
  </style:style>
 </office:styles>
</office:document-styles>"""


def _content(cuerpo):
    return (
        """<?xml version="1.0" encoding="UTF-8"?>
<office:document-content xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0"
  xmlns:style="urn:oasis:names:tc:opendocument:xmlns:style:1.0"
  xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0"
  xmlns:table="urn:oasis:names:tc:opendocument:xmlns:table:1.0"
  xmlns:draw="urn:oasis:names:tc:opendocument:xmlns:drawing:1.0"
  xmlns:fo="urn:oasis:names:tc:opendocument:xmlns:xsl-fo"
  xmlns:xlink="http://www.w3.org/1999/xlink"
  xmlns:svg="urn:oasis:names:tc:opendocument:xmlns:svg-compatible:1.0">
 <office:automatic-styles>
  <style:page-layout style:name="pm1">
    <style:page-layout-properties fo:page-width="15cm" fo:page-height="21cm"
      fo:margin-top="2.5cm" fo:margin-left="2.5cm" fo:margin-right="2.5cm"/>
  </style:page-layout>
  <style:style style:name="Aviso" style:family="paragraph">
    <style:paragraph-properties fo:background-color="#fff3c4" fo:padding="0.4cm"/>
    <style:text-properties fo:font-size="10pt"/>
  </style:style>
  <style:style style:name="Tabla1" style:family="table">
    <style:table-properties style:width="14cm" style:align="center"/>
  </style:style>
  <style:style style:name="Ancha" style:family="table-column">
    <style:table-column-properties style:column-width="9cm"/>
  </style:style>
  <style:style style:name="Estrecha" style:family="table-column">
    <style:table-column-properties style:column-width="5cm"/>
  </style:style>
  <style:style style:name="Celda" style:family="table-cell">
    <style:table-cell-properties fo:border="0.5pt solid #888" fo:background-color="#f4f0e6"/>
  </style:style>
 </office:automatic-styles>
 <office:body><office:text style:use-master-page-name="pm1">%s</office:text></office:body>
</office:document-content>"""
        % cuerpo
    )


CUERPO = """<text:p text:style-name="Titulo">El calor de las cosas</text:p>
<text:h text:style-name="Capitulo" text:outline-level="1">Capitulo 1 · El delta</text:h>
<text:p text:style-name="Cuerpo">Los cuatro vertices del corazon, el olor a magnesia y la <text:span text:style-name="Rojo">tension</text:span> de un verano que no acababa.</text:p>
<text:p text:style-name="Cuerpo">Segundo parrafo, con una palabra <text:span text:style-name="Sub">subrayada</text:span> y otra <text:span text:style-name="Fondo">resaltada</text:span>.</text:p>
<text:p text:style-name="Aviso">Un aviso destacado con fondo.</text:p>
<table:table table:style-name="Tabla1">
 <table:table-column table:style-name="Ancha"/><table:table-column table:style-name="Estrecha"/>
 <table:table-row>
  <table:table-cell table:style-name="Celda"><text:p>Dato</text:p></table:table-cell>
  <table:table-cell table:style-name="Celda" office:value-type="string"><text:p>Valor</text:p></table:table-cell>
 </table:table-row>
</table:table>
<text:p>Un parrafo sin estilo, con salto<text:line-break/>de linea dentro.</text:p>"""


# ── 1. ODT real (odfpy) ─────────────────────────────────────────────────────
seccion("1. ODT real construido con odfpy (lo que escribe LibreOffice/Word)")
ruta_odt = None
try:
    from odf.opendocument import OpenDocumentText
    from odf.style import Style as OStyle, TextProperties, ParagraphProperties
    from odf.text import P as OP, H as OH, Span as OSpan
    from odf.table import Table as OTable, TableRow as ORow, TableCell as OCell

    d = OpenDocumentText()
    t = OStyle(name="Titulo", family="paragraph")
    t.addElement(
        TextProperties(
            fontsize="26pt", fontfamily="Georgia", color="#a04000", fontweight="bold"
        )
    )
    t.addElement(ParagraphProperties(textalign="center", marginbottom="18pt"))
    d.styles.addElement(t)
    rojo = OStyle(name="Rojo", family="text")
    rojo.addElement(TextProperties(color="#cc0000", fontweight="bold"))
    d.styles.addElement(rojo)
    d.text.addElement(OP(text="El calor de las cosas", stylename=t))
    d.text.addElement(OH(outlinelevel=1, text="Capitulo 1 · El delta"))
    parrafo = OP(text="Los cuatro vertices del corazon, el olor a magnesia y la ")
    parrafo.addElement(OSpan(stylename=rojo, text="tension"))
    parrafo.addText(" de un verano que no acababa.")
    d.text.addElement(parrafo)
    tabla = OTable()
    fila = ORow()
    for valor in ("Dato", "Valor"):
        celda = OCell()
        celda.addElement(OP(text=valor))
        fila.addElement(celda)
    tabla.addElement(fila)
    d.text.addElement(tabla)
    ruta_odt = os.path.join(D, "odfpy.odt")
    d.save(ruta_odt)
    html = M.html_de_odt(ruta_odt)
    ok("ODT de odfpy: se convierte", bool(html) and html.startswith("<!doctype"))
    ok("conserva la familia de letra", "Georgia" in html, html[:120])
    ok("conserva el color del estilo", "#a04000" in html)
    ok("el capítulo sale como encabezado (h1)", "<h1" in html and "Capitulo 1" in html)
    ok("conserva la negrita y el color del span", "#cc0000" in html)
    ok("conserva la tabla", "<table" in html and "Dato" in html)
except ImportError:
    print("  (odfpy no está: se saltan estas comprobaciones)")
except Exception as e:  # noqa: BLE001
    ok("ODT de odfpy: se convierte", False, repr(e))

# ── 2. ODT escrito a mano con estilo completo ───────────────────────────────
seccion("2. ODT con hoja de estilos completa")
ruta = _escribir(
    "completo.odt",
    {
        "mimetype": "application/vnd.oasis.opendocument.text",
        "styles.xml": STYLES,
        "content.xml": _content(CUERPO),
    },
)
html = M.html_de_odt(ruta)
ok(
    "tamaño de página y márgenes",
    "15cm" in html and "2.5cm" in html,
    [l for l in html.split("\n") if "15cm" in l][:1],
)
ok("el título va centrado y en grande", "text-align: center" in html and "26pt" in html)
ok("el capítulo se centra", 'class="k' in html)
ok(
    "los párrafos guardan sangría y justificado",
    "text-indent: 1cm" in html and "text-align: justify" in html,
)
ok("los márgenes del párrafo se respetan", "margin-left: 2cm" in html)
ok("el subrayado se conserva", "text-decoration: underline" in html)
ok("el fondo de carácter se conserva", "#fff3c4" in html)
ok("las anchuras de columna se respetan", "9cm" in html and "5cm" in html)
ok("las celdas conservan borde y fondo", "border:" in html)
ok("el salto de línea dentro de un párrafo se conserva", "<br>" in html)
ok(
    "no quedan etiquetas ODF en la salida",
    "<text:p" not in html and "<style:" not in html,
)
ok(
    "usa clases CSS (salida compacta), no estilos en línea",
    len(re.findall(r"\.k\d+ \{", html)) >= 3,
)
ok(
    "el documento es un HTML completo",
    html.startswith("<!doctype") and "</html>" in html,
)

# ── 3. Escapado: el documento no puede inyectar ─────────────────────────────
seccion("3. Seguridad: el documento no puede inyectar HTML")
# Caso A: etiquetas que el fichero trae como ELEMENTOS. En un ODF real no
# existen, pero por si acaso: no deben llegar al HTML como etiquetas.
ruta_x = _escribir(
    "inyeccion.odt",
    {
        "mimetype": "application/vnd.oasis.opendocument.text",
        "styles.xml": STYLES,
        "content.xml": _content(
            '<text:p>Un texto con <img src="x" onerror="alert(1)"/> y '
            '<script>alert(2)</script> dentro.</text:p>'
        ),
    },
)
html_x = M.html_de_odt(ruta_x)
ok(
    "las etiquetas del fichero no salen como etiquetas",
    "<img" not in html_x and "onerror=" not in html_x and "<script>" not in html_x,
    html_x[:150],
)

# Caso B: el TEXTO del documento lleva < > y comillas. En un XML real vienen
# escapadas como entidades; aquí se escriben escapadas a propósito. Deben
# salir ESCAPADAS al HTML: es la página quien las pinta, no quien las ejecuta.
ruta_e = _escribir(
    "entidades.odt",
    {
        "mimetype": "application/vnd.oasis.opendocument.text",
        "styles.xml": STYLES,
        "content.xml": _content(
            "<text:p>Un parrafo con " + _A + "lt;b" + _A + "gt;negrita falsa"
            + _A + "lt;/b" + _A + "gt; y " + _A + "lt;img src=x onerror=alert(1)"
            + _A + "gt; como texto.</text:p>"
        ),
    },
)
html_e = M.html_de_odt(ruta_e)
cuerpo_e = html_e.split("<body>")[-1]
ok(
    "el texto con < y > sale escapado (no se interpreta)",
    "<b>" not in cuerpo_e
    and "<img" not in cuerpo_e
    and "&" + "lt;" + "b" + "&" + "gt;" in cuerpo_e,
    cuerpo_e[:160],
)

# ── 4. Imágenes incrustadas ────────────────────────────────────────────────
seccion("4. Imágenes del documento")
PNG_B64 = (
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAE"
    "hQGAhKmMIQAAAABJRU5ErkJggg=="
)
import base64                                              # noqa: E402
ruta_img = _escribir(
    "imagen.odt",
    {
        "mimetype": "application/vnd.oasis.opendocument.text",
        "styles.xml": STYLES,
        "content.xml": _content(
            '<text:p>Antes de la imagen.</text:p>'
            '<draw:frame draw:name="foto" svg:width="10cm" '
            'text:anchor-type="as-char">'
            '<draw:image xlink:href="Pictures/foto.png"/></draw:frame>'
            '<text:p>Despues.</text:p>'
        ),
        "Pictures/foto.png": base64.b64decode(PNG_B64),
    },
)
html_img = M.html_de_odt(ruta_img)
ok("la imagen se incrusta como data URL",
   "data:image/png;base64," in html_img, html_img[:200])
ok("conserva el ancho del marco", "10cm" in html_img)


seccion("5. Saltos de página")
ruta_salto = _escribir(
    "salto.odt",
    {
        "mimetype": "application/vnd.oasis.opendocument.text",
        "styles.xml": STYLES,
        "content.xml": _content(
            "<text:p>Primera parte.</text:p><text:page-break/>"
            "<text:p>Segunda parte, en otra hoja.</text:p>"
        ),
    },
)
html_s = M.html_de_odt(ruta_salto)
ok(
    "el salto de página se conserva",
    "page-break-after" in html_s.replace("break-after: page", "page-break-after"),
)

# ── 6. ODP (diapositivas) ───────────────────────────────────────────────────
seccion("6. ODP: diapositivas")
content_odp = """<?xml version="1.0" encoding="UTF-8"?>
<office:document-content xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0"
  xmlns:style="urn:oasis:names:tc:opendocument:xmlns:style:1.0"
  xmlns:draw="urn:oasis:names:tc:opendocument:xmlns:drawing:1.0"
  xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0"
  xmlns:fo="urn:oasis:names:tc:opendocument:xmlns:xsl-fo"
  xmlns:svg="urn:oasis:names:tc:opendocument:xmlns:svg-compatible:1.0">
 <office:automatic-styles>
  <style:style style:name="Tit" style:family="paragraph">
    <style:text-properties fo:font-size="30pt" fo:font-family="Verdana" fo:color="#123456"/>
  </style:style>
 </office:automatic-styles>
 <office:body><office:presentation>
  <draw:page draw:name="pagina1" draw:master-page-name="Estandar">
   <draw:frame draw:name="cuadro" svg:width="20cm" svg:height="9cm">
    <draw:text-box><text:p text:style-name="Tit">Titulo de la charla</text:p></draw:text-box>
   </draw:frame>
  </draw:page>
  <draw:page draw:name="pagina2" draw:master-page-name="Estandar">
   <draw:frame draw:name="cuadro2" svg:width="20cm" svg:height="9cm">
    <draw:text-box><text:p>Segunda diapositiva.</text:p></draw:text-box>
   </draw:frame>
  </draw:page>
 </office:presentation></office:body>
</office:document-content>"""
ruta_odp = _escribir(
    "charla.odp",
    {
        "mimetype": "application/vnd.oasis.opendocument.presentation",
        "styles.xml": STYLES,
        "content.xml": content_odp,
    },
)
html_odp = M.html_de_odp(ruta_odp)
ok(
    "cada diapositiva es una sección",
    html_odp.count('class="doc-diapo"') == 2,
    html_odp.count('class="doc-diapo"'),
)
ok(
    "conserva la fuente y el color del título",
    "#123456" in html_odp and "Verdana" in html_odp,
)
ok(
    "el texto de las diapositivas está",
    "Titulo de la charla" in html_odp and "Segunda diapositiva." in html_odp,
)

# ── 7. Errores honestos y despachador ──────────────────────────────────────
seccion("7. Errores honestos")
no_zip = os.path.join(D, "falso.odt")
with open(no_zip, "w", encoding="utf-8") as f:
    f.write("esto no es un zip")
try:
    M.html_de_odt(no_zip)
    ok("no-ZIP: avisa", False, "devolvio HTML")
except ValueError as e:
    ok("no-ZIP: avisa de que no es OpenDocument", "OpenDocument" in str(e), str(e))

vacio = _escribir("vacio.odt", {"content.xml": "<?xml version='1.0'?><x/>"})
try:
    M.html_de_odt(vacio)
    ok("sin contenido: avisa", False, "devolvio HTML")
except ValueError as e:
    ok("sin contenido: avisa de que no trae texto", "contenido" in str(e), str(e))

try:
    M.html_de_documento(ruta, ".pdf")
    ok("formato sin maquetador: se dice cuál falta", False, "devolvio HTML")
except ValueError as e:
    ok("formato sin maquetador: se dice cuál falta", ".pdf" in str(e), str(e))

print("\n" + "═" * 74)
print("  Maquetación: %d correctas, %d fallos" % (len(OK), len(FALLO)))
if FALLO:
    for f in FALLO:
        print("    ✗", f)
print("═" * 74)
sys.exit(1 if FALLO else 0)
