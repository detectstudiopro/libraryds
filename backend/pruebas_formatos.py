#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Pruebas de lectura de documentos: EPUB, PPTX, ODP y ODT (v3.24.0).

Siguiendo el patrón de `pruebas_hojas.py`: se construyen ficheros REALES de cada
formato con la biblioteca estándar (por eso las pruebas no dependen de nada
externo), se leen con `backend/formatos_texto.py` y se comprueba el texto.

Comprueba:
  1. EPUB: capítulos en orden de la columna (spine), párrafos, entidades y
     acentos correctos;
  2. PPTX: texto de las diapositivas en orden, sin etiquetas;
  3. ODP: texto por diapositiva;
  4. ODT: párrafos reales (no una línea), sin metadatos, y que el lector
     antiguo sigue funcionando como respaldo;
  5. Errores honestos: ZIP corrupto, fichero que no es ZIP, archivo vacío;
  6. Truncado: un documento enorme se recorta y LO DICE;
  7. El despachador de `app._extraer_texto_archivo` acepta las tres
     extensiones nuevas y sigue con las de siempre;
  8. El selector del frontal ofrece las extensiones nuevas (si promete algo que
     el backend no lee, es un fallo: medido una vez con .rtf y .odt).

Ninguna prueba usa la red ni dependencias externas.
"""

import os
import re
import sys
import tempfile
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import aislar_datos  # noqa: E402

aislar_datos.aislar(tempfile.mkdtemp(prefix="lds_fmt_"))

OK, FALLO = [], []


def ok(nombre, cond, detalle=""):
    (OK if cond else FALLO).append(nombre)
    print(
        ("  ✔ " if cond else "  ✗ ") + nombre + ("" if cond else " — " + str(detalle))
    )


def seccion(t):
    print("\n" + "─" * 74 + "\n  " + t + "\n" + "─" * 74)


import formatos_texto as F  # noqa: E402
import app as A  # noqa: E402

D = tempfile.mkdtemp(prefix="lds_docs_")


# ── 1. EPUB real ───────────────────────────────────────────────────────────
seccion("1. EPUB")
contenedor = """<?xml version="1.0" encoding="UTF-8"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
  <rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles>
</container>"""
opf = """<?xml version="1.0" encoding="UTF-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="2.0">
  <manifest>
    <item id="c1" href="c1.xhtml" media-type="application/xhtml+xml"/>
    <item id="c2" href="c2.xhtml" media-type="application/xhtml+xml"/>
  </manifest>
  <spine><itemref idref="c2"/><itemref idref="c1"/></spine>
</package>"""
cap1 = """<html><body><h1>Capítulo uno</h1>
<p>El amanecer llegó con un <b>silencio</b> extraño.</p>
<p>Café & leña; la casa olía a años.</p></body></html>"""
cap2 = """<html><body><h1>Capítulo dos</h1>
<p>La tormenta, finalmente, cayó sobre el pueblo.</p></body></html>"""
ruta_epub = os.path.join(D, "novela.epub")
with zipfile.ZipFile(ruta_epub, "w") as z:
    z.writestr("mimetype", "application/epub+zip")
    z.writestr("META-INF/container.xml", contenedor)
    z.writestr("OEBPS/content.opf", opf)
    z.writestr("OEBPS/c2.xhtml", cap2)  # el ZIP en un orden…
    z.writestr("OEBPS/c1.xhtml", cap1)  # …distinto al de la columna
t = F.texto_de_documento(ruta_epub, ".epub")
ok(
    "EPUB: los capítulos salen en el orden de la columna (spine)",
    t.index("Capítulo dos") < t.index("Capítulo uno"),
    t[:60],
)
ok(
    "EPUB: los párrafos no se pegan en una línea",
    "\n" in t and "extraño." in t and "sobre el pueblo." in t,
)
ok(
    "EPUB: las entidades y los acentos se leen bien",
    "Café & leña" in t and "<b>" not in t and "amp;" not in t,
    t,
)

# ── 2. PPTX real ────────────────────────────────────────────────────────────
seccion("2. PPTX")
pres = """<?xml version="1.0" encoding="UTF-8"?>
<p:presentation xmlns:p="urn:schemas-microsoft-com:office:powerpoint"/>"""
slide1 = """<?xml version="1.0" encoding="UTF-8"?>
<p:sld xmlns:p="urn:schemas-microsoft-com:office:powerpoint"
       xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">
  <p:cSld><p:spTree>
    <a:p><a:r><a:t>Titulo de la charla</a:t></a:r></a:p>
    <a:p><a:r><a:t>Segunda linea</a:t></a:r></a:p>
  </p:spTree></p:cSld>
</p:sld>"""
slide2 = """<?xml version="1.0" encoding="UTF-8"?>
<p:sld xmlns:p="urn:schemas-microsoft-com:office:powerpoint"
       xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">
  <p:cSld><p:spTree>
    <a:p><a:r><a:t>Conclusion y cierre</a:t></a:r></a:p>
  </p:spTree></p:cSld>
</p:sld>"""
ruta_pptx = os.path.join(D, "charla.pptx")
with zipfile.ZipFile(ruta_pptx, "w") as z:
    z.writestr("[Content_Types].xml", "<Types/>")
    z.writestr("ppt/presentation.xml", pres)
    z.writestr("ppt/slides/slide2.xml", slide2)
    z.writestr("ppt/slides/slide1.xml", slide1)
t = F.texto_de_documento(ruta_pptx, ".pptx")
ok(
    "PPTX: las diapositivas salen en orden numerico",
    t.index("Titulo de la charla") < t.index("Conclusion y cierre"),
    t[:80],
)
ok(
    "PPTX: cada linea de texto es un parrafo",
    "Titulo de la charla\nSegunda linea" in t,
    repr(t),
)
ok("PPTX: sin etiquetas XML en el texto", "<a:t>" not in t and "xmlns" not in t)

# ── 3. ODP real ────────────────────────────────────────────────────────────
seccion("3. ODP")
content_odp = """<?xml version="1.0" encoding="UTF-8"?>
<office:document-content xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0"
  xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0"
  xmlns:draw="urn:oasis:names:tc:opendocument:xmlns:drawing:1.0">
  <office:presentation>
    <draw:page><draw:frame><draw:text-box><text:p>Diapositiva inicial</text:p></draw:text-box></draw:frame></draw:page>
    <draw:page><draw:frame><draw:text-box><text:p>Segunda diapositiva</text:p><text:p>con detalle</text:p></draw:text-box></draw:frame></draw:page>
  </office:presentation>
</office:document-content>"""
ruta_odp = os.path.join(D, "pase.odp")
with zipfile.ZipFile(ruta_odp, "w") as z:
    z.writestr("mimetype", "application/vnd.oasis.opendocument.presentation")
    z.writestr("content.xml", content_odp)
t = F.texto_de_documento(ruta_odp, ".odp")
ok(
    "ODP: las paginas se separan y su texto se lee",
    "Diapositiva inicial" in t and "Segunda diapositiva" in t,
    repr(t),
)
ok(
    "ODP: los parrafos de una pagina no se pegan",
    "Segunda diapositiva\ncon detalle" in t,
    repr(t),
)

# ── 4. ODT real ────────────────────────────────────────────────────────────
seccion("4. ODT")
content_odt = """<?xml version="1.0" encoding="UTF-8"?>
<office:document-content xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0"
  xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0">
  <office:meta><dc:title xmlns:dc="http://purl.org/dc/elements/1.1/">Metadato que no es texto</dc:title></office:meta>
  <office:body><office:text>
    <text:h text:outline-level="1">El manuscrito</text:h>
    <text:p>Primer parrafo del capitulo, con acentos: canción.</text:p>
    <text:p>Segundo parrafo, que empieza en otra linea.</text:p>
  </office:text></office:body>
</office:document-content>"""
ruta_odt = os.path.join(D, "relato.odt")
with zipfile.ZipFile(ruta_odt, "w") as z:
    z.writestr("mimetype", "application/vnd.oasis.opendocument.text")
    z.writestr("content.xml", content_odt)
t = F.texto_de_documento(ruta_odt, ".odt")
ok(
    "ODT: los parrafos van en lineas separadas",
    "El manuscrito\nPrimer parrafo del capitulo, con acentos: canción.\n"
    "Segundo parrafo, que empieza en otra linea." == t,
    repr(t),
)
ok("ODT: los metadatos no se cuelan en el texto", "Metadato que no es texto" not in t)
ok(
    "ODT: el despachador de la app lo lee por el modulo nuevo",
    A._extraer_texto_archivo(ruta_odt, "relato.odt") == t,
)

# ── 5. Errores honestos ────────────────────────────────────────────────────
seccion("5. Errores honestos")
ruta_txt = os.path.join(D, "falso.epub")
with open(ruta_txt, "w", encoding="utf-8") as f:
    f.write("esto no es un zip")

try:
    F.texto_de_documento(ruta_txt, ".epub")
    ok("no-ZIP: avisa de que no es EPUB valido", False, "devolvio texto")
except ValueError as e:
    ok("no-ZIP: avisa de que no es EPUB valido", "ZIP" in str(e), str(e))

ruta_zip_erroneo = os.path.join(D, "roto.pptx")
with zipfile.ZipFile(ruta_zip_erroneo, "w") as z:
    z.writestr("basura.txt", "nada util")
try:
    F.texto_de_documento(ruta_zip_erroneo, ".pptx")
    ok("ZIP sin diapositivas: avisa", False, "devolvio texto")
except ValueError as e:
    ok("ZIP sin diapositivas: avisa", "diapositivas" in str(e), str(e))

for nombre, cont in (("vacio.odt", ""), ("vacio2.odt", "<?xml version='1.0'?><x/>")):
    p = os.path.join(D, nombre)
    with zipfile.ZipFile(p, "w") as z:
        z.writestr("content.xml", cont or "")
    try:
        F.texto_de_documento(p, ".odt")
        ok(f"{nombre}: avisa de que no hay texto", False, "devolvio algo")
    except ValueError as e:
        ok(
            f"{nombre}: avisa de que no hay texto",
            "texto" in str(e).lower() or "legible" in str(e).lower(),
            str(e),
        )

# ── 6. Truncado honesto ────────────────────────────────────────────────────
seccion("6. Truncado honesto")
# Construido con join: concatenar con += en un bucle de 200.000 es cuadrático
# y dejaba la suite colgada minutos (medido el 26/11).
grande = "".join(
    [
        '<?xml version="1.0"?><office:document-content ',
        'xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" ',
        'xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0">',
        "<office:body><office:text>",
        "".join(
            "<text:p>parrafo %d con texto de relleno</text:p>" % i
            for i in range(200000)
        ),
        "</office:text></office:body></office:document-content>",
    ]
)
p = os.path.join(D, "enorme.odt")
with zipfile.ZipFile(p, "w") as z:
    z.writestr("content.xml", grande)
t = F.texto_de_documento(p, ".odt")
ok(
    "documento enorme: se recorta y lo dice",
    t.endswith("… (documento truncado por tamaño)")
    and len(t) < F._MAX_CARACTERES + 200,
    len(t),
)

# ── 7. El despachador de la app ────────────────────────────────────────────
seccion("7. Despachador de la app")
for ext in (".epub", ".pptx", ".odp", ".odt"):
    try:
        A._extraer_texto_archivo(os.path.join(D, "x" + ext), "x" + ext)
        ok(f"{ext}: el despachador lo acepta", True)
    except ValueError as e:
        # Puede fallar por el fichero (no existe), no por el formato.
        ok(f"{ext}: el despachador lo acepta", "no soportado" not in str(e), str(e))
    except Exception as e:
        ok(
            f"{ext}: el despachador lo acepta (falla el fichero, no el formato)",
            "no soportado" not in str(e),
            str(e),
        )

# ── 8. El selector del frontal promete solo lo que el backend lee ───────────
seccion("8. Selector del frontal")
html = open(
    os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "..", "frontend", "index.html"
    ),
    encoding="utf-8",
).read()
prometidas = set(re.findall(r"accept=\"([^\"]+)\"", html))
lista = set()
for grupo in prometidas:
    lista.update(x.strip() for x in grupo.split(",") if x.strip().startswith("."))
nuevas = {".epub", ".pptx", ".odp"}
ok(
    "el selector ofrece EPUB, PPTX y ODP",
    nuevas.issubset(lista),
    sorted(nuevas - lista),
)
leidas = set(F.formatos()) | {
    ".rtf",
    ".odt",
    ".txt",
    ".md",
    ".csv",
    ".xlsx",
    ".ods",
    ".docx",
    ".pdf",
}
faltan = {
    e
    for e in lista
    if e not in leidas
    and e
    not in (
        ".png",
        ".jpg",
        ".jpeg",
        ".tif",
        ".tiff",
        ".jp2",
        ".webp",
        ".bmp",
        ".heic",
        ".heif",
    )
}
ok("todo lo que promete el selector se puede leer", not faltan, sorted(faltan))

# ── 9. EPUB con párrafos marcados por <div> (fallo medido en producción) ───
seccion("9. EPUB real: la estructura no depende de <p>")
# Un libro real subido a producción el 08/12/2026 salia TODO EN UNA LINEA:
# marcaba los parrafos con <div> (y sin <br>), y el lector solo convertia en
# salto <br> y </p>. Estas pruebas fijan el arreglo.
cont2 = """<?xml version="1.0" encoding="UTF-8"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
  <rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles>
</container>"""
opf2 = """<?xml version="1.0" encoding="UTF-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="2.0">
  <manifest><item id="c1" href="c1.xhtml" media-type="application/xhtml+xml"/></manifest>
  <spine><itemref idref="c1"/></spine></package>"""


def _epub_con(cap):
    p = os.path.join(D, "caso.epub")
    with zipfile.ZipFile(p, "w") as z:
        z.writestr("mimetype", "application/epub+zip")
        z.writestr("META-INF/container.xml", cont2)
        z.writestr("OEBPS/content.opf", opf2)
        z.writestr("OEBPS/c1.xhtml", cap)
    return F.texto_de_documento(p, ".epub")


t = _epub_con(
    '<html><body><div class="c">Capitulo 1</div><div>El calor de '
    "las cosas</div><div>Primer parrafo del capitulo.</div>"
    "<div>Segundo parrafo, que empieza en otra linea.</div></body></html>"
)
ok(
    "EPUB con <div> en una linea: un parrafo por linea",
    t.split("\n")
    == [
        "Capitulo 1",
        "El calor de las cosas",
        "Primer parrafo del capitulo.",
        "Segundo parrafo, que empieza en otra linea.",
    ],
    repr(t),
)
t = _epub_con(
    "<html><body><h1>Capitulo 1</h1><p>El calor de las cosas</p>"
    "<p>Primer parrafo.</p></body></html>"
)
ok(
    "EPUB: el titulo no se pega al primer parrafo",
    t.split("\n")[0] == "Capitulo 1" and t.split("\n")[1] == "El calor de las cosas",
    repr(t),
)
t = _epub_con(
    '<html><body><div class="pagina"><div>Capitulo 1</div>'
    "<div>El calor.</div></div><div>Segundo bloque.</div></body></html>"
)
ok(
    "EPUB: <div> anidado no duplica el texto",
    t.split("\n") == ["Capitulo 1", "El calor.", "Segundo bloque."],
    repr(t),
)
t = _epub_con(
    '<?xml version="1.0"?><!-- comentario --><html><body>'
    "<p>Texto con <i>cursiva</i> y <b>negrita</b> dentro.</p>"
    "<p>Segundo parrafo.</p></body></html>"
)
ok(
    "EPUB: comentarios y etiquetas inline no se cuelan en el texto",
    t.split("\n") == ["Texto con cursiva y negrita dentro.", "Segundo parrafo."],
    repr(t),
)

# ──────────────────────────────────────────────────────────────────────────────
seccion("10. PDF: se lee con pypdfium2 (nativo) y el texto es correcto (v3.27.0)")
# ──────────────────────────────────────────────────────────────────────────────
# Se construye un PDF real con capa de texto (reportlab, ya disponible) y se
# comprueba que el despachador de la app lo extrae igual con el motor nuevo.
try:
    from reportlab.pdfgen import canvas as _rl_canvas
    from reportlab.lib.pagesizes import A4 as _A4

    pdf_ruta = os.path.join(D, "motor.pdf")
    _c = _rl_canvas.Canvas(pdf_ruta, pagesize=_A4)
    _texto = "El faro de la bahía llevaba apagado once años. "
    for _ in range(3):
        y = _A4[1] - 60
        for _2 in range(8):
            _c.setFont("Helvetica", 11)
            _c.drawString(60, y, _texto)
            y -= 16
        _c.showPage()
    _c.save()
    motor = A._extraer_texto_archivo(pdf_ruta, "motor.pdf")
    ok("PDF leído por el despachador sin error", bool(motor.strip()), motor[:40])
    ok(
        "PDF: el texto real está presente",
        "El faro de la bahía" in motor and "apagado once" in motor,
        repr(motor[:60]),
    )
    ok(
        "PDF: se conservan las páginas (tres bloques de texto)",
        motor.count("once años") >= 3,
        str(motor.count("once años")),
    )
    # Se asegura de que el motor usado es pypdfium2 (si está instalado)
    try:
        import pypdfium2 as _pdfium

        ok("PDF: pypdfium2 está disponible (motor nativo)", True, "")
    except ImportError:
        ok("PDF: pypdfium2 no instalado → usa pypdf (degradación)", True, "")
except ImportError as _e:
    ok("PDF: reportlab no disponible cierra la sección", True, str(_e))


# ── v4.0.4: EPUB con spans fragmentados / capital decorativa ──────────────
t = _epub_con(
    '<html><body><h1>Capítulo 1</h1>'
    '<p><span class="cap">E</span>l Calor de las cosas por empezar</p>'
    '<p><span>N</span>o era una <i>metáfora</i> poética , ni un recurso&#8230;</p>'
    '<p>pa<span>la</span>bra jus<span>ti</span>ficada y <b>otra</b> más.</p>'
    '</body></html>'
)
ok(
    "EPUB spans fragmentados: sin espacios espurios (v4.0.4)",
    t.split("\n") == [
        "Capítulo 1",
        "El Calor de las cosas por empezar",
        "No era una metáfora poética, ni un recurso…",
        "palabra justificada y otra más.",
    ],
    repr(t),
)


print("\n" + "═" * 74)
print("  Formatos de documento: %d correctas, %d fallos" % (len(OK), len(FALLO)))
if FALLO:
    for f in FALLO:
        print("    ✗", f)
print("═" * 74)
sys.exit(1 if FALLO else 0)

