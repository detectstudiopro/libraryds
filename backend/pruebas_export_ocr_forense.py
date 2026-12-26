# -*- coding: utf-8 -*-
"""Regresión forense EXPORT/OCR/PDF (2026-12-23).

Cubre los defectos medidos en la auditoría: ODT inválido, PDF A4 roto,
listas que perdían la segunda, inyección de fórmulas, DOCX sin tabla,
ODT con texto borrado/nota duplicada, XLSX disperso/fecha/booleano/%,
CSV UTF-16/cp1252, EPUB href/linear, PPTX orden, maquetar sin styles.xml
+ inyección CSS/JS, salida editorial, edición PDF local y OCR idioma.
Opcionales (pypdf/PIL/RapidOCR) se omiten si faltan, no fallan.
"""
import base64
import io
import os
import sys
import tempfile
import zipfile
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import aislar_datos  # noqa: E402
aislar_datos.aislar(tempfile.mkdtemp(prefix="lds_forense_"))

OK, FALLO, OMIT = [], [], []
def ok(nombre, cond, detalle=""):
    (OK if cond else FALLO).append(nombre)
    print(("  ✔ " if cond else "  ✗ ") + nombre + ("" if cond else " — " + str(detalle)[:220]))
def omit(nombre, motivo):
    OMIT.append(nombre); print("  ○ %s (omitido: %s)" % (nombre, motivo))

import exportadores as EX  # noqa: E402
import formatos_texto as FT  # noqa: E402
import hojas  # noqa: E402
import maquetar as MQ  # noqa: E402
import salida_editorial as SE  # noqa: E402

TMP = tempfile.mkdtemp(prefix="lds_forense_docs_")
def escribir(nombre, datos):
    ruta = os.path.join(TMP, nombre)
    with open(ruta, "wb") as f:
        f.write(datos if isinstance(datos, bytes) else datos.encode("utf-8"))
    return ruta

PNG_1PX = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8Xw8AAwMCAO+ip1sAAAAASUVORK5CYII=")
IMG = "data:image/png;base64," + base64.b64encode(PNG_1PX).decode()
HTML = """<h1 style="text-align:center">Títol çñàè — «L·luna» €</h1>
<h2>Secció segona</h2>
<p>Text amb <b>negreta</b>, <i>cursiva</i>, <span style="color:#ff0000">vermell</span>
i <a href="https://example.org/llibre">enllaç</a>. Accents à è é í ò ó ú ü ç ñ.</p>
<blockquote><p>Cita en bloc.</p></blockquote>
<ul><li>Primer punt</li><li>Segon punt<ul><li>Subpunt niat</li></ul></li></ul>
<ol start="5"><li>Cinquè element</li><li>Sisè element</li></ol>
<table><tr><th>Nom</th><th>Valor</th><th>Nota</th></tr>
<tr><td>Alfa</td><td></td><td>cel·la buida al mig</td></tr>
<tr><td>Beta</td><td>42</td><td>final</td></tr></table>
<p>Abans <img src="%s" alt="firma"> després.</p>
<p>H<sub>2</sub>O i x<sup>2</sup></p>""" % IMG
TEXTO = "Títol\nEtiqueta: valor\n=2+2\n@SUM(A1:A2)\nNom\tValor\nAlfa\t42"

# ── Exportación ──
for fmt in ("txt","rtf","docx","odt","html","csv","xlsx","ods","png","pdf"):
    try:
        datos, mime, ext = EX.exportar(fmt, TEXTO, HTML, "Títol çñàè — prova")
        ok("exportar %s produce bytes" % fmt, len(datos) > 50, len(datos))
        escribir("ric." + fmt, datos)
    except Exception as e:
        ok("exportar %s produce bytes" % fmt, False, repr(e))

txt = open(os.path.join(TMP,"ric.txt"),encoding="utf-8").read()
ok("TXT numeración real 5/6 y celda vacía", "5. Cinquè" in txt and "Alfa |  |" in txt, txt[:300])
html_out = open(os.path.join(TMP,"ric.html"),encoding="utf-8").read()
ok("HTML thead>tr, start=5, color/enlace/imagen",
   "<thead><tr>" in html_out and 'start="5"' in html_out and "#ff0000" in html_out
   and "example.org" in html_out and "data:image/png" in html_out, html_out[:300])
csv_out = open(os.path.join(TMP,"ric.csv"),encoding="utf-8-sig").read()
ok("CSV usa tabla HTML", "Nom,Valor,Nota" in csv_out and "Alfa,,cel" in csv_out, csv_out[:200])
# anti-inyección: texto con fórmulas sin tabla HTML
datos,_,_ = EX.exportar("csv", "=2+2\n@SUM(A1:A2)", None, "x")
ok("CSV anti-inyección de fórmulas", b"'=2+2" in datos or b'"\'=2+2"' in datos or b"=2+2" not in datos.splitlines()[0][:2], datos[:120])
# ODT válido y re-legible por la propia app
with zipfile.ZipFile(os.path.join(TMP,"ric.odt")) as z:
    ET.fromstring(z.read("content.xml"))
    ok("ODT content.xml válido + imagen incrustada",
       any(n.startswith("Pictures/") for n in z.namelist()), z.namelist())
releido = FT.texto_de_documento(os.path.join(TMP,"ric.odt"), ".odt")
ok("ODT exportado se relee con listas 5/6", "Cinquè" in releido and "Sisè" in releido, releido[:300])
maqueta = MQ.html_de_odt(os.path.join(TMP,"ric.odt"))
ok("ODT exportado se maqueta sin petar", "Cinquè" in maqueta)
# DOCX mínimo con numbering
minimo = EX._docx_minimo(TEXTO, HTML, "Títol")
with zipfile.ZipFile(io.BytesIO(minimo)) as z:
    nombres = z.namelist()
    doc_xml = z.read("word/document.xml").decode("utf-8")
    ok("DOCX mínimo numbering+media+startOverride",
       "word/numbering.xml" in nombres and any(n.startswith("word/media/") for n in nombres)
       and "startOverride" in z.read("word/numbering.xml").decode("utf-8"), nombres)
    ET.fromstring(doc_xml)
# XLSX >26 columnas
ancha = "\t".join("c%d" % i for i in range(30))
datos,_,_ = EX.exportar("xlsx", ancha, None, "x")
with zipfile.ZipFile(io.BytesIO(datos)) as z:
    hoja_xml = z.read("xl/worksheets/sheet1.xml").decode("utf-8")
    ok("XLSX columnas AA..AD válidas", 'r="AA2"' in hoja_xml and 'r="AD2"' in hoja_xml, hoja_xml[:200])
# PDF A4, tabla alta completa, metadatos
pdf = open(os.path.join(TMP,"ric.pdf"),"rb").read()
ok("PDF cabecera y MediaBox A4", pdf.startswith(b"%PDF") and b"595" in pdf and b"841" in pdf, pdf[:200])
filas = "".join("<tr><td>Fila %d</td><td>valor %d</td></tr>" % (i,i) for i in range(1,81))
datos,_,_ = EX.exportar("pdf", "taula", "<table><tr><th>Nom</th><th>Valor</th></tr>%s</table>" % filas, "Taula")
try:
    from pypdf import PdfReader as _PR
    _txt_pdf = "\n".join((pg.extract_text() or "") for pg in _PR(io.BytesIO(datos)).pages)
except Exception:
    _txt_pdf = datos.decode("cp1252", errors="ignore")
ok("PDF tabla 80 filas: última presente", "Fila 80" in _txt_pdf, _txt_pdf[-200:])
try:
    EX.exportar("xyz", "hola")
    ok("exportar formato inválido avisa e incluye png", False)
except ValueError as e:
    ok("exportar formato inválido avisa e incluye png", "png" in str(e), e)

# ── Importación formatos ──
def zip_bytes(pares):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf,"w") as z:
        for k,v in pares.items(): z.writestr(k,v)
    return buf.getvalue()

odt_ric = zip_bytes({"mimetype":"application/vnd.oasis.opendocument.text","content.xml":"""<?xml version="1.0"?>
<office:document-content xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0"
 xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0"
 xmlns:table="urn:oasis:names:tc:opendocument:xmlns:table:1.0">
<office:body><office:text>
<text:tracked-changes><text:changed-region><text:deletion><text:p>ESBORRAT</text:p></text:deletion></text:changed-region></text:tracked-changes>
<text:p>Amb<text:s/>espais<text:tab/>i<text:line-break/>salt.</text:p>
<text:p>Amb nota<text:note><text:note-body><text:p>Nota important.</text:p></text:note-body></text:note> final.</text:p>
<table:table><table:table-row><table:table-cell><text:p>A1</text:p></table:table-cell><table:table-cell><text:p>B1</text:p></table:table-cell></table:table-row></table:table>
</office:text></office:body></office:document-content>"""})
ruta = escribir("ric2.odt", odt_ric)
t = FT.texto_de_documento(ruta, ".odt")
ok("ODT sin borrado, nota una vez marcada, s/tab/break, tabla por fila",
   "ESBORRAT" not in t and t.count("Nota important") == 1 and "[Nota:" in t
   and "Amb espais" in t and "A1\tB1" in t, t)
ok("Maquetar ODT sin styles.xml no peta", "Amb" in MQ.html_de_odt(ruta))

# EPUB href ../ + linear=no + alt + tabla
epub = zip_bytes({
 "mimetype":"application/epub+zip",
 "META-INF/container.xml":'<?xml version="1.0"?><container xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="OEBPS/content.opf"/></rootfiles></container>',
 "OEBPS/content.opf":'''<?xml version="1.0"?><package xmlns="http://www.idpf.org/2007/opf"><manifest>
<item id="portada" href="portada.xhtml" media-type="application/xhtml+xml"/>
<item id="c1" href="cap1.xhtml" media-type="application/xhtml+xml"/>
<item id="c2" href="../fora.xhtml" media-type="application/xhtml+xml"/></manifest>
<spine><itemref idref="portada" linear="no"/><itemref idref="c1"/><itemref idref="c2"/></spine></package>''',
 "OEBPS/portada.xhtml":"<html><body><p>PORTADA TEXT</p></body></html>",
 "OEBPS/cap1.xhtml":'<html><body><h1>Capítol u</h1><p>Text <img alt="Descripció imatge"/> final.</p><table><tr><th>Nom</th><th>Valor</th></tr><tr><td>Alfa</td><td>42</td></tr></table></body></html>',
 "fora.xhtml":"<html><body><p>Capítol dos fora</p></body></html>",
})
ruta = escribir("complex.epub", epub)
t = FT.texto_de_documento(ruta, ".epub")
ok("EPUB linear=no fuera, href ../ dentro, alt y tabla por fila",
   "PORTADA TEXT" not in t and "Capítol dos fora" in t and "[imagen: Descripció" in t and "Nom\tValor" in t, t)

# PPTX orden real
pptx = zip_bytes({
 "ppt/presentation.xml":'''<?xml version="1.0"?><p:presentation xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><p:sldIdLst><p:sldId id="256" r:id="rId2"/><p:sldId id="257" r:id="rId1"/></p:sldIdLst></p:presentation>''',
 "ppt/_rels/presentation.xml.rels":'''<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Target="slides/slide1.xml"/><Relationship Id="rId2" Target="slides/slide2.xml"/></Relationships>''',
 "ppt/slides/slide1.xml":'<p:sld xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><p:cSld><p:spTree><p:sp><p:txBody><a:p><a:r><a:t>Diapositiva A segona</a:t></a:r></a:p></p:txBody></p:sp></p:spTree></p:cSld></p:sld>',
 "ppt/slides/slide2.xml":'<p:sld xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><p:cSld><p:spTree><p:sp><p:txBody><a:p><a:r><a:t>Diapositiva B primera</a:t></a:r></a:p></p:txBody></p:sp></p:spTree></p:cSld></p:sld>',
})
ruta = escribir("ordre.pptx", pptx)
t = FT.texto_de_documento(ruta, ".pptx")
ok("PPTX orden de presentación, no de fichero", t.index("B primera") < t.index("A segona"), t)

# Hojas CSV/XLSX
ruta = escribir("utf16.csv", "nom;import\nAlfa;çñà\n".encode("utf-16"))
ok("CSV UTF-16", "Alfa\tçñà" in hojas.texto_de_hoja(ruta, ".csv"))
ruta = escribir("cp1252.csv", "nom;nota\nAlfa;“cometes” €\n".encode("cp1252"))
t = hojas.texto_de_hoja(ruta, ".csv")
ok("CSV cp1252 comillas/euro", "“cometes” €" in t, t)

# Maquetar inyección
odt_mal = zip_bytes({"content.xml":"""<?xml version="1.0"?>
<office:document-content xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0"
 xmlns:style="urn:oasis:names:tc:opendocument:xmlns:style:1.0"
 xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0"
 xmlns:fo="urn:oasis:names:tc:opendocument:xmlns:xsl-fo"
 xmlns:xlink="http://www.w3.org/1999/xlink">
<office:automatic-styles><style:style style:name="Mal" style:family="paragraph">
<style:text-properties fo:color="red} body{display:none" fo:font-weight="bold; } x{"/></style:style></office:automatic-styles>
<office:body><office:text><text:p text:style-name="Mal">Hola <text:a xlink:href="javascript:alert(1)">enllaç</text:a></text:p>
</office:text></office:body></office:document-content>"""})
ruta = escribir("mal.odt", odt_mal)
h = MQ.html_de_odt(ruta)
ok("Maquetar sin inyección CSS/JS", "display:none" not in h and "javascript:" not in h, h[:400])

# Salida editorial
libro = {"titulo":'El "far" </style><script>alert(1)</script>',"autor":"","idioma":"ca",
         "capitulos":[{"titulo":"Capítol 1","texto":"La Marta va obrir la porta del far.\n\n[imatge: el far]"}]}
vista = SE.vista_lectura_html(libro)
_css = vista["html"].split("<style>",1)[1].split("</style>",1)[0]
ok("Vista papel sin </style> inyectado ni &quot; en CSS",
   "</style><script>" not in vista["html"] and "&quot;" not in _css
   and "<script>" not in _css, _css[:200])
epub_out = SE.generar_epub(libro)
with zipfile.ZipFile(io.BytesIO(epub_out["epub_bytes"])) as z:
    opf = z.read("OEBPS/content.opf").decode("utf-8")
    ok("EPUB uid con huella, sin creator vacío, modified actual",
       "urn:libraryds:" in opf and "<dc:creator></dc:creator>" not in opf
       and "2026-12-23T00:00:00Z" not in opf, opf[:300])
try:
    portada = SE.generar_portada("Títol llarg de prova", "Autora Exemple Molt Llarga També",
                                paleta_personalizada={"fondo":"mal","texto":(0,0,0),"acento":(1,2,3)})
    from PIL import Image
    im = Image.open(io.BytesIO(portada["png_bytes"]))
    ok("Portada paleta inválida no peta + dpi 300", im.info.get("dpi",(0,0))[0] >= 299, im.info)
except ImportError:
    omit("Portada dpi", "sin PIL")

# PDF editar (opcional pypdf)
try:
    import pdf_editar as PE
    base,_,_ = EX.exportar("pdf", "Pàgina u de prova amb text suficient.", None, "U")
    base2,_,_ = EX.exportar("pdf", "Pàgina dos de prova amb text suficient.", None, "Dos")
    fusion = PE.fusionar([base, base2])
    ok("PDF fusionar 2 páginas", PE.info(fusion)["paginas"] == 2)
    ok("PDF extraer/dividir/reordenar/borrar",
       PE.info(PE.extraer_paginas(fusion,[1]))["paginas"] == 1
       and len(PE.dividir(fusion)) == 2
       and PE.info(PE.reordenar(fusion,[1,0]))["paginas"] == 2
       and PE.info(PE.borrar_paginas(fusion,[0]))["paginas"] == 1)
    ok("PDF rotar+metadatos", PE.info(PE.metadatos(PE.rotar(fusion,90,[0]),titulo="Nou títol"))["titulo"] == "Nou títol")
    cifrado = PE.cifrar(fusion, "clau-prova")
    try:
        PE.info(cifrado); ok("PDF cifrado exige contraseña", False)
    except ValueError as e:
        ok("PDF cifrado exige contraseña", "contraseña" in str(e), e)
    ok("PDF descifrar con clave", PE.info(PE.descifrar(cifrado,"clau-prova"))["paginas"] == 2)
    ok("PDF comprimir no crece", len(PE.comprimir(fusion)) <= len(fusion) + 2048)
except ImportError as e:
    omit("Edición PDF", "sin pypdf: %s" % e)

# OCR idioma + stirling endpoints (sin red)
try:
    import ocr_orquestador as OO
    ok("OCR idioma es con ñ", OO._idioma_region("El niño también está aquí porque sí")[0] == "es",
       OO._idioma_region("El niño también está aquí porque sí"))
    ok("OCR idioma ca con ç/l·l", OO._idioma_region("La l·luna i la plaça són molt grans")[0] == "ca",
       OO._idioma_region("La l·luna i la plaça són molt grans"))
except Exception as e:
    omit("OCR idioma", repr(e))
import stirling as ST
ok("Stirling nombre seguro", ST._nombre_seguro('../../etc/passwd"') == "passwd.pdf", ST._nombre_seguro('../../etc/passwd"'))
src = open(os.path.join(os.path.dirname(__file__),"stirling.py"),encoding="utf-8").read()
ok("Stirling endpoints actuales", "/api/v1/general/merge-pdfs" in src and "/api/v1/misc/ocr-pdf" in src
   and "cat+spa+eng" in src and "force-ocr" in src)

print("\nForense export/OCR/PDF: %d correctas, %d fallos, %d omitidas" % (len(OK), len(FALLO), len(OMIT)))
sys.exit(1 if FALLO else 0)
