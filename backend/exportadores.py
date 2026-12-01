# -*- coding: utf-8 -*-
"""
LibraryDS — Exportación del documento activo: DOCX, PDF, TXT y RTF.

Diseño:
  · El editor (DSWORD) entrega DOS representaciones del mismo documento:
      texto  -> párrafos con \\n (docGetText), fiel a lo que se ve en texto.
      html   -> el HTML enriquecido del contenteditable (negritas, cursivas,
                subrayados, tachados, títulos, listas, alineación, fuente).
  · La exportación usa el HTML cuando existe para conservar el formato y
    SIEMPRE garantiza el texto: si el HTML no se puede interpretar, se cae
    al texto plano sin perder contenido.

Degradación por máquina (misma función, distinto motor):
  · DOCX: python-docx si está; si no, escritor OOXML mínimo (stdlib).
  · PDF : weasyprint si está (tipografía real); si no, PDF mínimo (stdlib,
          WinAnsi, multipágina). En la Pi, sin python-docx ni weasyprint,
          funcionan las dos vías de respaldo.
  · RTF/TXT: stdlib siempre.

Punto de entrada: exportar(formato, texto, html, titulo) -> (bytes, mime, ext)
"""

import base64
import io
import os
import re
import zipfile
from html.parser import HTMLParser

# ======================================================
# Utilidades de texto
# ======================================================

def _parrafos_de_texto(texto):
    """Líneas del texto del editor (docGetText separa bloques con \\n)."""
    return [linea.rstrip() for linea in (texto or "").split("\n")]


def _limpiar_nombre(titulo):
    base = re.sub(r'[\\/:*?"<>|\r\n]+', " ", str(titulo or "documento")).strip()
    return (base or "documento")[:120]


# ======================================================
# 1) TXT
# ======================================================

def exportar_txt(texto, html=None, titulo=None):
    """TXT: texto plano legible. Con HTML enriquecido se parte de la misma
    estructura (títulos, listas y tablas como filas) en lugar de ignorarla."""
    if html and html.strip():
        lineas = []
        for b in _bloques_de_documento(texto, html):
            if b.tabla:
                for fila in b.tabla:
                    celdas = [c for c in fila if c]
                    if celdas:
                        lineas.append(" | ".join(celdas))
                lineas.append("")
                continue
            contenido = "".join(r.texto for r in b.runs).strip()
            if contenido:
                marcador = ""
                if b.lista == "ul":
                    marcador = "• "
                elif b.lista == "ol":
                    marcador = "- "
                lineas.append(marcador + contenido)
        return ("\n".join(lineas).strip() + "\n").encode("utf-8")
    return (texto or "").replace("\r\n", "\n").encode("utf-8")


# ======================================================
# 2) HTML del editor -> bloques con runs
# ======================================================

class _Run:
    __slots__ = ("texto", "bold", "italic", "underline", "strike",
                 "fuente", "tamano")

    def __init__(self, texto, bold=False, italic=False, underline=False,
                 strike=False, fuente=None, tamano=None):
        self.texto = texto
        self.bold = bold
        self.italic = italic
        self.underline = underline
        self.strike = strike
        self.fuente = fuente
        self.tamano = tamano


class _Bloque:
    __slots__ = ("clase", "nivel", "align", "runs", "lista", "tabla")

    def __init__(self, clase="p", nivel=0, align=None, lista=None):
        self.clase = clase      # 'p' | 'h' | 'li' | 'tabla'
        self.nivel = nivel      # 1..6 para títulos
        self.align = align      # None|'left'|'center'|'right'|'justify'
        self.runs = []
        self.lista = lista      # None | 'ul' | 'ol'
        self.tabla = None       #None | [[celda, …], …] (clase 'tabla'; fila 0 = cabecera)


_FORMATO_PESO = ("bold", "bolder", "700", "800", "900")


def _estilos_de(attrs):
    estilo = {}
    for parte in (attrs.get("style") or "").split(";"):
        if ":" in parte:
            clave, valor = parte.split(":", 1)
            estilo[clave.strip().lower()] = valor.strip().lower()
    return estilo


class _LectorHTML(HTMLParser):
    """Convierte el HTML del editor en bloques con runs de formato."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.bloques = []
        self._actual = _Bloque()
        self._pila = []          # estados de formato heredados
        self._lista = None
        self._fin_linea = False  # un <br> parte el párrafo en dos líneas
        self._tabla = None       # estado de la tabla en construcción

    # -- helpers --------------------------------------

    def _estado(self):
        bold = italic = underline = strike = False
        fuente = tamano = None
        for estado in self._pila:
            bold = bold or estado["bold"]
            italic = italic or estado["italic"]
            underline = underline or estado["underline"]
            strike = strike or estado["strike"]
            fuente = fuente or estado["fuente"]
            tamano = tamano or estado["tamano"]
        return bold, italic, underline, strike, fuente, tamano

    def _nuevo_bloque(self, clase="p", nivel=0):
        if self._actual.runs or self._actual.clase != "p":
            self.bloques.append(self._actual)
        align = self._actual.align
        self._actual = _Bloque(clase, nivel, align, self._lista)

    def _texto(self, dato):
        if not dato:
            return
        if self._fin_linea:
            # El <br> ya partió el bloque: el resto va a uno nuevo del mismo nivel.
            self._fin_linea = False
            self._nuevo_bloque(self._actual.clase, self._actual.nivel)
        bold, italic, underline, strike, fuente, tamano = self._estado()
        self._actual.runs.append(_Run(
            dato, bold, italic, underline, strike, fuente, tamano))

    # -- parser ---------------------------------------

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        atributos = {k.lower(): (v or "") for k, v in attrs}
        estilo = _estilos_de(atributos)

        if tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self._nuevo_bloque("h", int(tag[1]))
            if estilo.get("text-align"):
                self._actual.align = estilo["text-align"]
            return

        if tag in ("p", "div"):
            self._nuevo_bloque("p")
            if estilo.get("text-align"):
                self._actual.align = estilo["text-align"]
            return

        if tag in ("ul", "ol"):
            self._lista = "ul" if tag == "ul" else "ol"
            return

        if tag == "li":
            self._nuevo_bloque("li")
            return

        if tag == "br":
            self._fin_linea = True
            return

        # ── tablas: se acumulan como filas de celdas (clase 'tabla') ──
        if tag == "table":
            self._nuevo_bloque("p")
            self._tabla = {"filas": [], "fila": None, "celda": None}
            return
        if tag in ("thead", "tbody", "tfoot"):
            return
        if tag == "tr":
            if self._tabla is not None:
                self._tabla["fila"] = []
            return
        if tag in ("td", "th"):
            if self._tabla is not None:
                self._tabla["celda"] = []
                if tag == "th":
                    self._pila.append({"bold": True, "italic": False,
                                       "underline": False, "strike": False,
                                       "fuente": None, "tamano": None})
            return

        if tag == "hr":
            self._nuevo_bloque("p")
            self._actual.runs.append(_Run("―" * 20))
            self._nuevo_bloque("p")
            return

        if tag == "img":
            # Las imágenes no viajan en el texto del editor: se registra
            # un marcador para no perder silenciosamente el lugar.
            self._texto("[imagen]")
            return

        estado = {
            "bold": (tag in ("b", "strong")
                     or estilo.get("font-weight") in _FORMATO_PESO),
            "italic": (tag in ("i", "em", "cite", "var")
                       or estilo.get("font-style") == "italic"),
            "underline": (tag == "u"
                          or "underline" in (estilo.get("text-decoration") or "")),
            "strike": (tag in ("s", "strike", "del")
                       or "line-through" in (estilo.get("text-decoration") or "")),
            "fuente": (atributos.get("face")
                       or estilo.get("font-family") or None),
            "tamano": estilo.get("font-size") or None,
        }
        self._pila.append(estado)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        self.handle_endtag(tag)

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag in ("b", "strong", "i", "em", "cite", "var", "u", "s",
                   "strike", "del", "span", "font"):
            if self._pila:
                self._pila.pop()
            return
        # cierre de celdas/filas/tabla
        if tag in ("td", "th") and self._tabla is not None:
            if tag == "th" and self._pila:
                self._pila.pop()
            if self._tabla["celda"] is not None:
                self._tabla["fila"].append("".join(self._tabla["celda"]).strip())
                self._tabla["celda"] = None
            return
        if tag == "tr" and self._tabla is not None:
            if self._tabla["fila"]:
                self._tabla["filas"].append(self._tabla["fila"])
            self._tabla["fila"] = None
            return
        if tag == "table" and self._tabla is not None:
            filas = [f for f in self._tabla["filas"] if any(c for c in f)]
            if filas:
                self._nuevo_bloque("tabla")
                self._actual.tabla = filas
                self._nuevo_bloque("p")
            self._tabla = None
            return
        if tag in ("h1", "h2", "h3", "h4", "h5", "h6", "p", "div", "li"):
            self._nuevo_bloque("p")
            return
        if tag in ("ul", "ol"):
            self._lista = None
            return

    def handle_data(self, data):
        if self._tabla is not None and self._tabla["celda"] is not None:
            self._tabla["celda"].append(data)
            return
        self._texto(data)

    def cerrar(self):
        self.close()
        if self._actual.runs:
            self.bloques.append(self._actual)
        # Purga de bloques vacíos al final (una tabla no tiene runs: su texto
        # vive en `tabla`, así que NO se considera vacía).
        while self.bloques and not "".join(
                r.texto for r in self.bloques[-1].runs).strip() \
                and not self.bloques[-1].tabla:
            self.bloques.pop()


def _bloques_de_html(html):
    lector = _LectorHTML()
    try:
        lector.feed(html or "")
        lector.cerrar()
        if lector.bloques:
            return lector.bloques
    except Exception:
        pass
    # Respaldo: bloques desde el texto plano.
    return [_Bloque_para_texto(linea) for linea in _parrafos_de_texto(html or "")]


def _Bloque_para_texto(linea):
    bloque = _Bloque()
    if linea.strip():
        bloque.runs.append(_Run(linea))
    return bloque


def _bloques_de_documento(texto, html):
    """HTML enriquecido si llega; si no, texto plano. Nunca vacío si hay texto."""
    if html and html.strip():
        bloques = _bloques_de_html(html)
        texto_html = "".join(r.texto for b in bloques for r in b.runs)
        # Las tablas no tienen runs: su texto vive en `tabla`. Sin contararlo,
        # un informe hecho solo de tablas caía al texto plano (defecto real).
        texto_html += "".join(c for b in bloques if b.tabla
                              for fila in b.tabla for c in fila)
        if texto_html.strip():
            return bloques
    return [_Bloque_para_texto(l) for l in _parrafos_de_texto(texto or "")]


# ======================================================
# 3) RTF
# ======================================================

def _rtf_escape(texto):
    """Texto -> RTF seguro (ASCII 7 bits con \\uN para Unicode)."""
    trozos = []
    for caracter in texto or "":
        codigo = ord(caracter)
        if caracter in "\\{}":
            trozos.append("\\" + caracter)
        elif 32 <= codigo < 127:
            trozos.append(caracter)
        elif codigo <= 0xFFFF:
            # \uN con signo de 16 bits + '?' (carácter de sustitución legacy)
            firmado = codigo - 0x10000 if codigo > 0x7FFF else codigo
            trozos.append(f"\\u{firmado}?")
        else:
            # Fase C (v2.4.0): caracteres astrales (emoji…) escritos como par
            # de sustitución UTF-16 (\uN\uN, con signo), que Word y los
            # lectores modernos recombina. Antes se perdían en «?».
            cp = codigo - 0x10000
            alto = 0xD800 + (cp >> 10)
            bajo = 0xDC00 + (cp & 0x3FF)
            trozos.append(f"\\u{alto - 0x10000}\\u{bajo - 0x10000}?")
    return "".join(trozos)


_RTF_TAMANOS = {1: 36, 2: 32, 3: 28, 4: 26, 5: 24, 6: 22}   # medio-puntos


def exportar_rtf(texto, html=None, titulo=None):
    bloques = _bloques_de_documento(texto, html)
    cuerpo = []
    for bloque in bloques:
        if bloque.tabla:
            for fila in bloque.tabla:
                celdas = [c for c in fila if c]
                if celdas:
                    cuerpo.append("\\pard\\ql " + _rtf_escape(" | ".join(celdas)))
            continue
        texto_bloque = "".join(r.texto for r in bloque.runs).strip()
        if not texto_bloque and bloque.clase != "p":
            continue
        align = {"center": "\\qc", "right": "\\qr",
                 "justify": "\\qj"}.get(bloque.align, "\\ql")
        prefijo = ""
        if bloque.clase == "h":
            prefijo = f"\\b\\fs{_RTF_TAMANOS.get(bloque.nivel, 24)} "
        # Marcador de lista: en RTF sin hoja de numeración se usa el
        # carácter literal (fidelidad > maquetación).
        marcador = ""
        if bloque.lista == "ul":
            marcador = "• "
        elif bloque.lista == "ol":
            marcador = "- "
        # IMPORTANTE: espacio tras cada control word de párrafo; si no,
        # RTF lo interpreta como un único control word largo
        # (\qlElemento -> control «qlElemento») y se come el texto.
        trozos = [f"\\pard{align} {prefijo}"]
        if marcador:
            trozos.append(_rtf_escape(marcador))
        for run in bloque.runs:
            marcas = ""
            if run.bold:
                marcas += "\\b"
            if run.italic:
                marcas += "\\i"
            if run.underline:
                marcas += "\\ul"
            if run.strike:
                marcas += "\\strike"
            if marcas:
                trozos.append(marcas + " " + _rtf_escape(run.texto) + "\\plain")
            else:
                trozos.append(_rtf_escape(run.texto))
        trozos.append("\\par\n")
        cuerpo.append("".join(trozos))

    fuente = "Georgia"
    rtf = (
        "{\\rtf1\\ansi\\ansicpg1252\\deff0\\deflang3082\n"
        "{\\fonttbl{\\f0\\fswiss " + fuente + ";}}\n"
        "\\fs24\n"
        + "".join(cuerpo)
        + "}"
    )
    return rtf.encode("ascii", errors="replace")


# ======================================================
# 4) DOCX
# ======================================================

def exportar_docx(texto, html=None, titulo=None):
    try:
        import docx  # python-docx
        return _docx_python_docx(texto, html, titulo)
    except Exception:
        return _docx_minimo(texto, html, titulo)


def _docx_python_docx(texto, html, titulo):
    import docx
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.shared import Pt

    documento = docx.Document()
    if titulo:
        try:
            documento.core_properties.title = titulo
        except Exception:
            pass

    alineaciones = {
        "center": WD_ALIGN_PARAGRAPH.CENTER,
        "right": WD_ALIGN_PARAGRAPH.RIGHT,
        "justify": WD_ALIGN_PARAGRAPH.JUSTIFY,
    }
    fuentes = {"ul": "List Bullet", "ol": "List Number"}

    for bloque in _bloques_de_documento(texto, html):
        # Tablas: estilo nativo de Word (no texto simulado)
        if bloque.tabla:
            filas = [f for f in bloque.tabla if any(c for c in f)]
            if filas:
                n_cols = max(len(f) for f in filas)
                tabla = documento.add_table(rows=len(filas), cols=n_cols)
                try:
                    tabla.style = "Table Grid"
                except Exception:
                    pass
                for i, fila in enumerate(filas):
                    for j in range(n_cols):
                        celda = tabla.cell(i, j)
                        valor = fila[j] if j < len(fila) else ""
                        run = celda.paragraphs[0].add_run(valor)
                        if i == 0:
                            run.bold = True
                documento.add_paragraph("")
            continue
        contenido = "".join(r.texto for r in bloque.runs)
        if bloque.clase == "li":
            parrafo = documento.add_paragraph(
                style=fuentes.get(bloque.lista, "List Bullet"))
        elif bloque.clase == "h":
            parrafo = documento.add_heading("", level=min(bloque.nivel, 6))
        else:
            parrafo = documento.add_paragraph()
            if bloque.align in alineaciones:
                parrafo.alignment = alineaciones[bloque.align]
        for run in bloque.runs:
            pieza = parrafo.add_run(run.texto)
            pieza.bold = bool(run.bold)
            pieza.italic = bool(run.italic)
            if run.underline:
                pieza.underline = True
            if run.strike:
                pieza.font.strike = True
            if run.fuente:
                try:
                    pieza.font.name = run.fuente.strip("'\" ")
                except Exception:
                    pass
            if run.tamano:
                m = re.match(r"([\d.]+)\s*(px|pt)?", run.tamano)
                if m:
                    puntos = float(m.group(1)) * (0.75 if m.group(2) == "px" else 1)
                    try:
                        pieza.font.size = Pt(puntos)
                    except Exception:
                        pass

    bufer = io.BytesIO()
    documento.save(bufer)
    return bufer.getvalue()


def _docx_minimo(texto, html, titulo):
    """
    DOCX mínimo válido (stdlib): suficiente para Word/LibreOffice/QuickLook
    cuando python-docx no está instalada (p. ej. la imagen de la Pi).
    """
    W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"

    def _esc(t):
        import xml.sax.saxutils as su
        return su.escape(t or "")

    def _parrafo(bloque):
        contenido = "".join(r.texto for r in bloque.runs)
        align_xml = ""
        if bloque.align in ("center", "right", "justify"):
            align_xml = (f'<w:jc w:val="'
                         f"{bloque.align if bloque.align != 'justify' else 'both'}"
                         '"/>')
        if bloque.clase == "li":
            sangria = ('<w:ind w:left="720"/>'
                       f'<w:numPr><w:ilvl w:val="0"/><w:numId w:val="'
                       f"{1 if bloque.lista == 'ol' else 2}"
                       '"/></w:numPr>')
        else:
            sangria = ""
        if bloque.clase == "h":
            tamano = 28 + (6 - min(bloque.nivel, 6)) * 4
            prefijo = f'<w:rPr><w:b/><w:sz w:val="{tamano}"/></w:rPr>'
            estilo_p = ('<w:pPr><w:outlineLvl w:val="'
                        f"{min(bloque.nivel, 6) - 1}"
                        f'"/>{align_xml}</w:pPr>')
        else:
            prefijo = ""
            estilo_p = f"<w:pPr>{sangria}{align_xml}</w:pPr>" if (sangria or align_xml) else ""
        piezas = []
        for run in bloque.runs:
            propiedades = ""
            marcas = ""
            if run.bold:
                marcas += "<w:b/>"
            if run.italic:
                marcas += "<w:i/>"
            if run.underline:
                marcas += '<w:u w:val="single"/>'
            if run.strike:
                marcas += "<w:strike/>"
            if run.fuente:
                fuentes = "".join(
                    f'<w:rFonts w:ascii="{_esc(run.fuente)}" '
                    f'w:hAnsi="{_esc(run.fuente)}"/>')
                marcas += fuentes
            if run.tamano:
                m = re.match(r"([\d.]+)\s*(px|pt)?", run.tamano)
                if m:
                    puntos = float(m.group(1)) * (0.75 if m.group(2) == "px" else 1)
                    marcas += f'<w:sz w:val="{int(round(puntos * 2))}"/>'
            if marcas:
                propiedades = f"<w:rPr>{marcas}</w:rPr>"
            piezas.append(
                f"<w:r>{propiedades}"
                f'<w:t xml:space="preserve">{_esc(run.texto)}</w:t></w:r>'
            )
        return f"<w:p>{estilo_p}{prefijo}{''.join(piezas)}</w:p>"

    parrafos_xml = []
    for bloque in _bloques_de_documento(texto, html):
        # Tablas (respaldo stdlib): rejilla con w:tbl y cabecera en negrita.
        if bloque.tabla:
            filas = [f for f in bloque.tabla if any(c for c in f)]
            if filas:
                n_cols = max(len(f) for f in filas)
                anchos = max(1, 9360 // n_cols)
                rejilla = "".join(f'<w:gridCol w:w="{anchos}"/>'
                                  for _ in range(n_cols))
                filas_xml = []
                for i, fila in enumerate(filas):
                    celdas = []
                    for j in range(n_cols):
                        valor = _esc(fila[j]) if j < len(fila) else ""
                        negrita = "<w:rPr><w:b/></w:rPr>" if i == 0 else ""
                        celdas.append(
                            "<w:tc><w:tcPr><w:tcW "
                            f'w:w="{anchos}" w:type="dxa"/>'
                            "<w:tcBorders>"
                            '<w:top w:val="single" w:sz="4"/>'
                            '<w:left w:val="single" w:sz="4"/>'
                            '<w:bottom w:val="single" w:sz="4"/>'
                            '<w:right w:val="single" w:sz="4"/>'
                            "</w:tcBorders></w:tcPr>"
                            f"<w:p><w:r>{negrita}"
                            f'<w:t xml:space="preserve">{valor}</w:t>'
                            "</w:r></w:p></w:tc>")
                    filas_xml.append("<w:tr>" + "".join(celdas) + "</w:tr>")
                parrafos_xml.append(
                    "<w:tbl><w:tblPr><w:tblBorders>"
                    '<w:top w:val="single" w:sz="4"/>'
                    '<w:left w:val="single" w:sz="4"/>'
                    '<w:bottom w:val="single" w:sz="4"/>'
                    '<w:right w:val="single" w:sz="4"/>'
                    '<w:insideH w:val="single" w:sz="4"/>'
                    '<w:insideV w:val="single" w:sz="4"/>'
                    "</w:tblBorders></w:tblPr>"
                    f"<w:tblGrid>{rejilla}</w:tblGrid>"
                    + "".join(filas_xml) + "</w:tbl>")
            continue
        parrafos_xml.append(_parrafo(bloque))
    if not parrafos_xml:
        parrafos_xml = ["<w:p/>"]

    documento = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        f'<w:document xmlns:w="{W}"><w:body>'
        + "".join(parrafos_xml)
        + '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/>'
          '<w:pgMar w:top="1417" w:right="1417" w:bottom="1417" '
          'w:left="1417"/></w:sectPr>'
        "</w:body></w:document>"
    )

    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
        "</Types>"
    )
    rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
        "</Relationships>"
    )

    bufer = io.BytesIO()
    with zipfile.ZipFile(bufer, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", content_types)
        z.writestr("_rels/.rels", rels)
        z.writestr("word/document.xml", documento)
    return bufer.getvalue()


# ======================================================
# 5) PDF
# ======================================================

def exportar_pdf(texto, html=None, titulo=None):
    """PDF. Motor predeterminado: el escritor MÍNIMO (stdlib), que es el que
    usa producción en la Raspberry (allí no está WeasyPrint).

    Antes se prefería WeasyPrint si estaba instalado: en local eso daba
    exportaciones de 38 s para un manuscrito grande (miedo en la Pi si algún
    día se instalara) y un resultado DISTINTO al de producción. El motor
    pesado se mantiene, pero hay que elegirlo a propósito con
    LDS_PDF_MOTOR=weasyprint.
    """
    if os.environ.get("LDS_PDF_MOTOR", "minimo").lower() == "weasyprint":
        try:
            import weasyprint  # noqa: F401
            return _pdf_weasyprint(texto, html, titulo)
        except Exception:
            return _pdf_minimo(texto, html, titulo)
    return _pdf_minimo(texto, html, titulo)


def _pdf_weasyprint(texto, html, titulo):
    import weasyprint

    cuerpo = html if (html and html.strip()) else (
        "".join(f"<p>{_escapar(l)}</p>" for l in _parrafos_de_texto(texto or ""))
    )
    documento = f"""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8" />
<title>{_escapar(titulo or "Documento")}</title>
<style>
  @page {{ size: A4; margin: 2.2cm 2.5cm; @bottom-right {{
      content: counter(page) " / " counter(pages); font-size: 9pt; color: #777; }} }}
  body {{ font-family: Georgia, 'Times New Roman', serif; font-size: 11.5pt;
         line-height: 1.55; color: #1c1c1c; }}
  h1 {{ font-size: 19pt; margin: 0.4em 0 0.5em; }}
  h2 {{ font-size: 16pt; margin: 0.5em 0 0.4em; }}
  h3, h4, h5, h6 {{ font-size: 13pt; margin: 0.5em 0 0.3em; }}
  p {{ margin: 0.35em 0; }}
  ul, ol {{ margin: 0.35em 0 0.35em 1.4em; padding: 0; }}
</style></head><body>{cuerpo}</body></html>"""
    return weasyprint.HTML(string=documento).write_pdf()


def _escapar(t):
    import xml.sax.saxutils as su
    return su.escape(t or "")


# --- PDF mínimo (stdlib; cubre la Pi y cualquier máquina sin weasyprint) ---

_PDF_A4 = (595.28, 841.89)
_PDF_MARGEN = 56.7          # 2 cm
_PDF_LINEA = 15.5
_PDF_TAMANO = 10.5


def _pdf_winansi(texto):
    """Unicode -> bytes cp1252 con sustitución segura."""
    return (texto or "").encode("cp1252", errors="replace")


def _pdf_escape(texto):
    return texto.replace("\\", r"\\").replace("(", r"\(").replace(")", r"\)")


# ── Escritor PDF con estructura (stdlib; motor de producción) ──
# v2.5.7: la versión anterior partía todo el documento en líneas de un mismo
# tamaño, así que la exportación perdía títulos, negritas, listas y tablas.
# Esta versión conserva la jerarquía visual usando solo las 14 fuentes base
# de PDF (Helvetica y variantes), sin dependencias externas.

_PDF_FUENTES = {                     # (recurso, ancho medio de carácter em)
    "n": ("/F1", 0.50),              # Helvetica
    "b": ("/F2", 0.56),              # Helvetica-Bold
    "i": ("/F3", 0.50),              # Helvetica-Oblique
    "bi": ("/F4", 0.56),             # Helvetica-BoldOblique
}
_PDF_SIZES = {"h": {1: 19, 2: 15.5, 3: 13, 4: 12, 5: 11, 6: 10.5},
              "p": 10.5, "li": 10.5, "tabla": 10.0}
_PDF_ESPACIADO = {"h": (11, 5), "p": (0, 6), "li": (0, 3), "tabla": (6, 6)}
_PDF_INTERLINEADO = 1.32


def _estilo_run(run, base_bold=False):
    if run.bold or base_bold:
        return "bi" if run.italic else "b"
    return "i" if run.italic else "n"


def _pdf_texto(bloque):
    """Texto plano de un bloque (para medir y para los respaldos)."""
    if bloque.tabla:
        return " ".join(c for fila in bloque.tabla for c in fila if c)
    return "".join(r.texto for r in bloque.runs)


def _pdf_palabras(bloque):
    """Palabras con su estilo: [(palabra, estilo)] (los títulos van en negrita)."""
    if bloque.tabla:
        return []
    base_bold = bloque.clase == "h"
    palabras = []
    for run in bloque.runs:
        estilo = _estilo_run(run, base_bold)
        for palabra in (run.texto or "").split(" "):
            if palabra == "":
                continue
            palabras.append((palabra, estilo))
    return palabras


def _pdf_lineas_bloque(bloque, ancho_util):
    """Parte un bloque en líneas de palabras con estilo que caben en el ancho."""
    tamano = (_PDF_SIZES["h"].get(bloque.nivel, _PDF_SIZES["h"][6])
              if bloque.clase == "h" else
              _PDF_SIZES.get(bloque.clase, _PDF_SIZES["p"]))
    sangria = 14 if bloque.clase == "li" else 0
    disponible = ancho_util - sangria
    palabras = _pdf_palabras(bloque)
    if bloque.clase == "li":
        marcador = ("• " if bloque.lista != "ol" else "– ")
        # el marcador comparte línea con la primera palabra
        palabras = [(marcador, "n")] + palabras
    lineas = []
    actual = []
    ancho_actual = 0.0
    for palabra, estilo in palabras:
        ancho_palabra = len(palabra) * tamano * _PDF_FUENTES[estilo][1]
        ancho_espacio = tamano * 0.28
        if actual and ancho_actual + ancho_espacio + ancho_palabra > disponible:
            lineas.append(actual)
            actual = []
            ancho_actual = 0.0
        if actual:
            ancho_actual += ancho_espacio
        actual.append((palabra, estilo, ancho_actual, ancho_palabra))
        ancho_actual += ancho_palabra
    if actual:
        lineas.append(actual)
    return lineas, tamano, sangria


def _pdf_espacios_antes(bloque):
    return _PDF_ESPACIADO.get(bloque.clase, (0, 6))[0]


def _pdf_espacios_despues(bloque):
    return _PDF_ESPACIADO.get(bloque.clase, (0, 6))[1]


def _pdf_layout(bloques, titulo, ancho, alto):
    """Coloca los bloques en páginas. Devuelve [(ancho_linea, [ops])]."""
    util = alto - 2 * _PDF_MARGEN
    x0 = _PDF_MARGEN
    paginas = []
    pagina = []
    y = alto - _PDF_MARGEN

    def nueva_pagina():
        nonlocal pagina, y
        if pagina:
            paginas.append(pagina)
        pagina = []
        y = alto - _PDF_MARGEN

    # Título del documento
    if titulo:
        tam = 19
        linea = [(_pdf_seguro(titulo), "b", x0, len(titulo) * tam * 0.56)]
        alto_titulo = tam * _PDF_INTERLINEADO + 14
        if y - alto_titulo < _PDF_MARGEN:
            nueva_pagina()
        pagina.append(("titulo", tam, x0, y, linea))
        y -= alto_titulo

    indice = 0
    while indice < len(bloques):
        bloque = bloques[indice]
        if not _pdf_texto(bloque).strip() and not bloque.tabla:
            indice += 1
            continue
        if bloque.tabla:
            ops, alto_tabla = _pdf_tabla(bloque, x0, y, ancho - 2 * _PDF_MARGEN)
            if y - alto_tabla < _PDF_MARGEN:
                nueva_pagina()
                ops, alto_tabla = _pdf_tabla(bloque, x0, y,
                                             ancho - 2 * _PDF_MARGEN)
            pagina.append(("tabla", x0, y, ops))
            y -= alto_tabla + _PDF_ESPACIADO["tabla"][1]
            indice += 1
            continue

        lineas, tamano, sangria = _pdf_lineas_bloque(bloque, ancho - 2 * _PDF_MARGEN)
        # control de viudedad: un título no se queda solo al final de página
        necesidad = (_pdf_espacios_antes(bloque)
                     + len(lineas) * tamano * _PDF_INTERLINEADO
                     + _pdf_espacios_despues(bloque))
        if bloque.clase == "h":
            siguiente = (bloques[indice + 1] if indice + 1 < len(bloques) else None)
            if siguiente and not _pdf_texto(siguiente).strip() and not siguiente.tabla:
                siguiente = None
            if siguiente and not siguiente.tabla:
                l2, t2, _s2 = _pdf_lineas_bloque(siguiente, ancho - 2 * _PDF_MARGEN)
                necesidad += _PDF_ESPACIADO.get(siguiente.clase, (0, 6))[0] \
                    + t2 * _PDF_INTERLINEADO
        if y - necesidad < _PDF_MARGEN:
            nueva_pagina()

        y -= _pdf_espacios_antes(bloque)
        for linea in lineas:
            alto_linea = tamano * _PDF_INTERLINEADO
            if y - alto_linea < _PDF_MARGEN:
                nueva_pagina()
            ops = []
            x = x0 + sangria
            for palabra, estilo, dx, ancho_palabra in linea:
                ops.append((_pdf_seguro(palabra), estilo, x + dx,
                        ancho_palabra, tamano))
            pagina.append(("texto", tamano, x, y, ops))
            y -= alto_linea
        y -= _pdf_espacios_despues(bloque)
        indice += 1

    if pagina:
        paginas.append(pagina)
    return paginas


def _pdf_escapar(t):
    return (t or "").replace("\\", r"\\").replace("(", r"\(").replace(")", r"\)")


def _pdf_seguro(t):
    """Texto -> cp1252 (WinAnsi) legible como latin-1: el stream del PDF solo
    admite latin-1, y así los acentos, «•» y las comillas tipográficas
    sobreviven (sustitución segura para lo que no exista en cp1252)."""
    return _pdf_winansi(_pdf_escapar(t)).decode("latin-1")


def _pdf_tabla(bloque, x0, y, ancho_disponible):
    """Dibuja la tabla como rejilla: devuelve (ops, alto_total)."""
    filas = bloque.tabla or []
    if not filas:
        return [], 0
    n_cols = max(len(f) for f in filas)
    # anchos proporcionales al contenido medio de cada columna
    pesos = []
    for c in range(n_cols):
        largo = max((len(f[c]) for f in filas if c < len(f)), default=1)
        pesos.append(max(4, min(largo, 40)))
    total = sum(pesos)
    anchos = [ancho_disponible * p / total for p in pesos]
    xs = [x0]
    for a in anchos:
        xs.append(xs[-1] + a)
    tam = _PDF_SIZES["tabla"]
    alto_fila = tam * _PDF_INTERLINEADO + 4
    alto_total = alto_fila * len(filas)
    ops = []
    for indice_f, fila in enumerate(filas):
        y_fila = y - (indice_f + 1) * alto_fila
        for c, celda in enumerate(fila):
            if not celda:
                continue
            texto = _pdf_seguro(celda)
            # recorte simple a lo que cabe en la celda
            ancho_celda = anchos[c] - 6
            max_chars = max(4, int(ancho_celda / (tam * 0.5)))
            if len(celda) > max_chars:
                # 0x85 es «…» en cp1252/WinAnsi y además es latin-1 válido
                texto = _pdf_seguro(celda[:max_chars - 1]) + "\x85"
            estilo = "b" if indice_f == 0 else "n"
            ops.append(("texto", tam, xs[c] + 3, y_fila + 3,
                        [(texto, estilo, 0, ancho_celda)]))
        # rejilla: línea superior e inferior de la fila y separadores verticales
        ops.append(("linea", xs[0], y_fila, xs[-1], y_fila))
    ops.append(("linea", xs[0], y, xs[-1], y))
    for x in xs:
        ops.append(("linea", x, y - alto_total, x, y))
    return ops, alto_total


def _pdf_minimo(texto, html=None, titulo=None):
    bloques = _bloques_de_documento(texto, html)
    ancho, alto = _PDF_A4
    titulo = _limpiar_nombre(titulo or "")
    paginas = _pdf_layout(bloques[:], titulo, ancho, alto)

    objetos = []          # (número, cuerpo)
    referencias_paginas = []
    numero = 7            # 1 catálogo · 2 páginas · 3-6 fuentes · 7+ contenido
    for ops_pagina in paginas:
        trozos = []
        for op in ops_pagina:
            if op[0] == "titulo":
                _, tam, x, y, linea = op
                trozos.append("BT " + _PDF_FUENTES["b"][0] + f" {tam} Tf "
                              + f"1 0 0 1 {x:.2f} {y:.2f} Tm")
                for palabra, estilo, dx, ancho_palabra in linea:
                    trozos.append("(" + palabra + ") Tj")
                trozos.append("ET")
            elif op[0] == "texto":
                _, tam, x, y, ops = op
                grupo = {}
                for pieza in ops:
                    palabra, estilo, dx = pieza[0], pieza[1], pieza[2]
                    grupo.setdefault(estilo, []).append((palabra, dx))
                for estilo, piezas in grupo.items():
                    recurso = _PDF_FUENTES[estilo][0]
                    trozos.append("BT " + recurso + f" {tam} Tf "
                                  + f"1 0 0 1 {x:.2f} {y:.2f} Tm")
                    for palabra, dx in piezas:
                        trozos.append(f"{dx:.2f} 0 Td (" + palabra + ") Tj "
                                      f"{-dx:.2f} 0 Td")
                    trozos.append("ET")
            elif op[0] == "linea":
                _, x1, y1, x2, y2 = op
                trozos.append(f"0.6 w {x1:.2f} {y1:.2f} m {x2:.2f} {y2:.2f} l S")
            elif op[0] == "tabla":
                _, x, y, ops = op
                for sub in ops:
                    if sub[0] == "texto":
                        _, tam, sx, sy, piezas = sub
                        for palabra, estilo, dx, ancho in piezas:
                            trozos.append("BT " + _PDF_FUENTES[estilo][0]
                                          + f" {tam} Tf 1 0 0 1 "
                                          + f"{sx + dx:.2f} {sy:.2f} Tm ("
                                          + palabra + ") Tj ET")
                    elif sub[0] == "linea":
                        _, x1, y1, x2, y2 = sub
                        trozos.append(
                            f"0.4 w {x1:.2f} {y1:.2f} m {x2:.2f} {y2:.2f} l S")
        stream = "\n".join(trozos)
        objetos.append((numero, f"<< /Length {len(stream.encode('latin-1'))} >>\nstream\n{stream}\nendstream"))
        contenido_pagina = (
            f"<< /Type /Page /Parent 2 0 R "
            f"/Resources << /Font << /F1 3 0 R /F2 4 0 R /F3 5 0 R /F4 6 0 R >> >> "
            f"/MediaBox [0 0 {ancho:.2f} {alto:.2f}] "
            f"/Contents {numero} 0 R >>")
        objetos.append((numero + 1, contenido_pagina))
        referencias_paginas.append(f"{numero + 1} 0 R")
        numero += 2

    kids = " ".join(referencias_paginas)
    paginas_obj = (f"<< /Type /Pages /Kids [{kids}] "
                   f"/Count {len(referencias_paginas)} >>")
    catalogo = "<< /Type /Catalog /Pages 2 0 R >>"
    fuentes = [
        (3, "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>"),
        (4, "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>"),
        (5, "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Oblique /Encoding /WinAnsiEncoding >>"),
        (6, "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-BoldOblique /Encoding /WinAnsiEncoding >>"),
    ]
    todos = [(1, catalogo), (2, paginas_obj)] + fuentes + objetos

    salida = io.BytesIO()
    desplazamientos = {}
    salida.write(b"%PDF-1.4\n%\xc7\xec\x8f\xa2\n")
    for numero_objeto, cuerpo in sorted(todos):
        desplazamientos[numero_objeto] = salida.tell()
        salida.write(f"{numero_objeto} 0 obj\n{cuerpo}\nendobj\n".encode("latin-1"))
    xref_pos = salida.tell()
    total = max(n for n, _ in todos) + 1
    salida.write(f"xref\n0 {total}\n".encode("ascii"))
    salida.write(b"0000000000 65535 f \n")
    for i in range(1, total):
        pos = desplazamientos.get(i)
        salida.write(f"{pos:010d} 00000 n \n".encode("ascii") if pos is not None
                     else b"0000000000 65535 f \n")
    salida.write(f"trailer\n<< /Size {total} /Root 1 0 R >>\n"
                 f"startxref\n{xref_pos}\n%%EOF\n".encode("ascii"))
    return salida.getvalue()


# ======================================================
# Punto de entrada
# ======================================================

_MIMES = {
    "txt": ("text/plain", "txt"),   # Flask añade charset=utf-8 a text/*
    "rtf": ("application/rtf", "rtf"),
    "docx": ("application/vnd.openxmlformats-officedocument.wordprocessingml.document",
             "docx"),
    "odt": ("application/vnd.oasis.opendocument.text", "odt"),
    "html": ("text/html", "html"),
    "csv": ("text/csv", "csv"),
    "xlsx": ("application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
             "xlsx"),
    "ods": ("application/vnd.oasis.opendocument.spreadsheet", "ods"),
    "png": ("image/png", "png"),
    "pdf": ("application/pdf", "pdf"),
}


# ======================================================
# OpenDocument / hojas de cálculo (stdlib, sin dependencias)
# ======================================================

def _odt_escape(texto):
    return (texto or "").replace("&", "&amp;").replace("<", "&lt;") \
        .replace(">", "&gt;").replace('"', "&quot;")


def exportar_odt(texto, html=None, titulo=None):
    """ODT (OpenDocument Text) mínimo pero válido: se abre en LibreOffice y
    Word. Conserva párrafos, títulos y el texto completo."""
    nombre = _limpiar_nombre(titulo)
    bloques = _bloques_de_documento(texto, html)
    cuerpo = []
    for b in bloques:
        # Tablas como rejilla OpenDocument
        if b.tabla:
            filas = [f for f in b.tabla if any(c for c in f)]
            if filas:
                n_cols = max(len(f) for f in filas)
                anchos = max(1, 17000 // n_cols)
                filas_xml = []
                for fila in filas:
                    celdas = "".join(
                        '<table:table-cell table:style-name="Tabla_celdas" '
                        'office:value-type="string">'
                        '<text:p>' + _odt_escape(fila[j] if j < len(fila) else "")
                        + '</text:p></table:table-cell>'
                        for j in range(n_cols))
                    filas_xml.append("<table:table-row>" + celdas
                                     + "</table:table-row>")
                cuerpo.append(
                    '<table:table table:name="Tabla_datos" '
                    'table:style-name="Tabla_rejilla">'
                    + "".join(f'<table:table-column '
                              f'table:number-columns-repeated="{n_cols}"/>')
                    + "".join(filas_xml) + "</table:table>")
            continue
        texto_bloque = "".join(r.texto for r in b.runs).strip()
        if not texto_bloque:
            continue
        marcador = ""
        if b.lista == "ul":
            marcador = "• "
        elif b.lista == "ol":
            marcador = "- "
        if b.clase == "h":
            nivel = min(max(b.nivel, 1), 6)
            cuerpo.append(f'<text:h text:style-name="Heading_20_{nivel}" '
                          f'text:outline-level="{nivel}">'
                          + _odt_escape(texto_bloque) + '</text:h>')
        else:
            cuerpo.append('<text:p text:style-name="Standard">'
                          + _odt_escape(marcador + texto_bloque) + '</text:p>')
    content = ('<?xml version="1.0" encoding="UTF-8"?>'
               '<office:document-content '
               'xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" '
               'xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0" '
               'office:version="1.2">'
               '<office:automatic-styles>'
               '<style:style style:name="Tabla_rejilla" '
               'style:family="table">'
               '<style:table-properties '
               'style:width="17000" table:align="left" '
               'fo:border="0.5pt solid #000000"/>'
               '</style:style>'
               '<style:style style:name="Tabla_celdas" '
               'style:family="table-cell">'
               '<style:table-cell-properties '
               'fo:border="0.5pt solid #000000" '
               'fo:padding="0.06in"/>'
               '</style:style>'
               '</office:automatic-styles>'
               '<office:body><office:text>'
               '<text:sequence-decls>'
               '<text:sequence-decl text:display-outline-level="0" '
               'text:name="Illustration"/>'
               '<text:sequence-decl text:display-outline-level="0" '
               'text:name="Table"/></text:sequence-decls>'
               + ''.join(cuerpo) + '</office:text></office:body>'
               '</office:document-content>')
    manifest = ('<?xml version="1.0" encoding="UTF-8"?>'
                '<manifest:manifest '
                'xmlns:manifest="urn:oasis:names:tc:opendocument:xmlns:manifest:1.0" '
                'manifest:version="1.2">'
                '<manifest:file-entry manifest:full-path="/" '
                'manifest:version="1.2" manifest:media-type="application/vnd.oasis.opendocument.text"/>'
                '<manifest:file-entry manifest:full-path="content.xml" '
                'manifest:media-type="text/xml"/></manifest:manifest>')
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as z:
        # 'mimetype' sin comprimir y primero: requisito del formato ODF
        z.writestr(zipfile.ZipInfo('mimetype'),
                   'application/vnd.oasis.opendocument.text', zipfile.ZIP_STORED)
        z.writestr('META-INF/manifest.xml', manifest)
        z.writestr('content.xml', content)
    return buf.getvalue()


def _celda(v):
    return (str(v) if v is not None else '').replace('&', '&amp;') \
        .replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;')


def _filas_de(texto):
    """Convierte el texto del documento en filas tabulares (una fila por línea
    con contenido; divide por tabulador o « · » cuando exista)."""
    filas = []
    for linea in (texto or '').split('\n'):
        linea = linea.strip()
        if not linea:
            continue
        if '\t' in linea:
            filas.append([c.strip() for c in linea.split('\t')])
        elif ' · ' in linea:
            partes = [c.strip() for c in linea.split(' · ')]
            if len(partes) > 1:
                filas.append(partes)
            else:
                filas.append([linea])
        elif ':' in linea and len(linea.split(':', 1)[0]) <= 40:
            k, v = linea.split(':', 1)
            filas.append([k.strip(), v.strip()])
        else:
            filas.append([linea])
    return filas or [[texto or '']]


def exportar_csv(texto, html=None, titulo=None):
    import csv
    filas = _filas_de(texto)
    buf = io.StringIO()
    w = csv.writer(buf)
    if titulo:
        w.writerow([_limpiar_nombre(titulo)])
    w.writerows(filas)
    return buf.getvalue().encode('utf-8-sig')


def exportar_xlsx(texto, html=None, titulo=None):
    """XLSX mínimo válido (stdlib). Abre en Excel y LibreOffice."""
    filas = _filas_de(texto)
    hoja = []
    if titulo:
        hoja.append('<row><c r="A1" t="inlineStr"><is><t>'
                    + _celda(_limpiar_nombre(titulo)) + '</t></is></c></row>')
    for i, fila in enumerate(filas, 2):
        celdas = []
        for j, v in enumerate(fila):
            ref = chr(ord('A') + j) + str(i)
            celdas.append('<c r="' + ref + '" t="inlineStr"><is><t xml:space="preserve">'
                          + _celda(v) + '</t></is></c>')
        hoja.append('<row>' + ''.join(celdas) + '</row>')
    sheet = ('<?xml version="1.0" encoding="UTF-8"?>'
             '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
             '<sheetData>' + ''.join(hoja) + '</sheetData></worksheet>')
    content_types = ('<?xml version="1.0" encoding="UTF-8"?>'
                     '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                     '<Default Extension="rels" '
                     'ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                     '<Default Extension="xml" ContentType="application/xml"/>'
                     '<Override PartName="/xl/workbook.xml" '
                     'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
                     '<Override PartName="/xl/worksheets/sheet1.xml" '
                     'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
                     '</Types>')
    rels = ('<?xml version="1.0" encoding="UTF-8"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" '
            'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
            'Target="xl/workbook.xml"/></Relationships>')
    workbook = ('<?xml version="1.0" encoding="UTF-8"?>'
                '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
                'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
                '<sheets><sheet name="Datos" sheetId="1" r:id="rId1"/></sheets></workbook>')
    wb_rels = ('<?xml version="1.0" encoding="UTF-8"?>'
               '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
               '<Relationship Id="rId1" '
               'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" '
               'Target="worksheets/sheet1.xml"/></Relationships>')
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml', content_types)
        z.writestr('_rels/.rels', rels)
        z.writestr('xl/workbook.xml', workbook)
        z.writestr('xl/_rels/workbook.xml.rels', wb_rels)
        z.writestr('xl/worksheets/sheet1.xml', sheet)
    return buf.getvalue()


def exportar_ods(texto, html=None, titulo=None):
    """ODS (OpenDocument Spreadsheet) mínimo válido: abre en LibreOffice."""
    filas = _filas_de(texto)
    filas_xml = []
    rep = 0
    if titulo:
        rep += 1
        filas_xml.append('<table:table-row><table:table-cell office:value-type="string">'
                         '<text:p>' + _celda(_limpiar_nombre(titulo)) + '</text:p>'
                         '</table:table-cell></table:table-row>')
    for fila in filas:
        rep += 1
        celdas = ''.join('<table:table-cell office:value-type="string">'
                         '<text:p>' + _celda(v) + '</text:p></table:table-cell>'
                         for v in fila)
        filas_xml.append('<table:table-row>' + celdas + '</table:table-row>')
    content = ('<?xml version="1.0" encoding="UTF-8"?>'
               '<office:document-content '
               'xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" '
               'xmlns:table="urn:oasis:names:tc:opendocument:xmlns:table:1.0" '
               'xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0" '
               'office:version="1.2">'
               '<office:body><office:spreadsheet>'
               '<table:table table:name="Datos">'
               + ''.join(filas_xml) + '</table:table>'
               '</office:spreadsheet></office:body></office:document-content>')
    manifest = ('<?xml version="1.0" encoding="UTF-8"?>'
                '<manifest:manifest '
                'xmlns:manifest="urn:oasis:names:tc:opendocument:xmlns:manifest:1.0" '
                'manifest:version="1.2">'
                '<manifest:file-entry manifest:full-path="/" manifest:version="1.2" '
                'manifest:media-type="application/vnd.oasis.opendocument.spreadsheet"/>'
                '<manifest:file-entry manifest:full-path="content.xml" '
                'manifest:media-type="text/xml"/></manifest:manifest>')
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr(zipfile.ZipInfo('mimetype'),
                   'application/vnd.oasis.opendocument.spreadsheet',
                   zipfile.ZIP_STORED)
        z.writestr('META-INF/manifest.xml', manifest)
        z.writestr('content.xml', content)
    return buf.getvalue()


def exportar_html(texto, html=None, titulo=None):
    """HTML autocontenido con la presentación del informe: encabezados por
    nivel, párrafos con su formato (negrita/cursiva/subrayado), listas,
    tablas con rejilla y una hoja de estilos incluida (documento
    independiente: no depende de tener la aplicación abierta)."""
    bloques = _bloques_de_documento(texto, html)
    partes = []
    for b in bloques:
        if b.tabla:
            filas = [f for f in b.tabla if any(c for c in f)]
            if not filas:
                continue
            n_cols = max(len(f) for f in filas)
            cuerpo = []
            for i, fila in enumerate(filas):
                celdas = "".join(
                    ("<th>" if i == 0 else "<td>")
                    + _escapar(fila[j] if j < len(fila) else "")
                    + ("</th>" if i == 0 else "</td>")
                    for j in range(n_cols))
                cuerpo.append(("<thead>" if i == 0 else "<tr>") + celdas
                              + ("</thead>" if i == 0 else "</tr>"))
            partes.append("<table>" + "".join(cuerpo) + "</table>")
            continue
        contenido = "".join(
            ("<b>" if r.bold else "") + ("<i>" if r.italic else "")
            + ("<u>" if r.underline else "") + ("<s>" if r.strike else "")
            + _escapar(r.texto)
            + ("</s>" if r.strike else "") + ("</u>" if r.underline else "")
            + ("</i>" if r.italic else "") + ("</b>" if r.bold else "")
            for r in b.runs).strip()
        if not contenido:
            continue
        alineacion = f' style="text-align:{b.align}"' if b.align in (
            "center", "right", "justify") else ""
        if b.clase == "h":
            nivel = f"h{min(max(b.nivel, 1), 6)}"
            partes.append(f"<{nivel}{alineacion}>{contenido}</{nivel}>")
        elif b.clase == "li":
            etiqueta = "ul" if b.lista != "ol" else "ol"
            if not partes or not partes[-1].startswith(f"<{etiqueta}"):
                partes.append(f"<{etiqueta}>")
            partes[-1] += f"<li{alineacion}>{contenido}</li>"
            # cerrar la lista si el siguiente bloque no es otro <li>
            idx = bloques.index(b)
            siguiente = bloques[idx + 1] if idx + 1 < len(bloques) else None
            if not (siguiente and siguiente.clase == "li"
                    and (siguiente.lista or "ul") == (b.lista or "ul")):
                partes[-1] += f"</{etiqueta}>"
        else:
            partes.append(f"<p{alineacion}>{contenido}</p>")
    doc = ('<!DOCTYPE html>\n<html lang="es"><head><meta charset="utf-8">'
           '<meta name="viewport" content="width=device-width, initial-scale=1">'
           '<title>' + _escapar(_limpiar_nombre(titulo)) + '</title><style>'
           'body{font-family:Georgia,"Times New Roman",serif;max-width:860px;'
           'margin:24px auto;padding:0 18px;color:#2c1810;line-height:1.62;'
           'font-size:16px}'
           'h1{font-size:26px;color:#3e2723;margin:0 0 10px}'
           'h2{font-size:21px;color:#3e2723;border-bottom:2px solid #b59244;'
           'padding-bottom:5px;margin:26px 0 10px}'
           'h3{font-size:18px;color:#5d4037;margin:20px 0 8px}'
           'h4,h5,h6{font-size:16px;color:#5d4037;margin:16px 0 6px}'
           'p{margin:0 0 10px}'
           'ul,ol{margin:0 0 12px;padding-left:26px}'
           'li{margin:0 0 5px}'
           'table{border-collapse:collapse;width:100%;margin:12px 0 18px;'
           'font-size:14.5px}'
           'th{background:#f5efe3;text-align:left}'
           'th,td{border:1px solid #d7ccc8;padding:6px 9px;vertical-align:top}'
           '.pie{margin-top:26px;padding-top:10px;border-top:1px solid #e0d5c3;'
           'font-size:13px;color:#6d4c41}'
           '</style></head><body>'
           + ''.join(partes) +
           '<p class="pie">Generado por LibraryDS desde el análisis visible.</p>'
           '</body></html>')
    return doc.encode('utf-8')


def exportar_png(texto, html=None, titulo=None):
    """PNG del informe: tarjeta con título y barras de los indicadores
    «Etiqueta: valor» (PIL, disponible en local y en la imagen del add-on).

    Límite de líneas (v2.5.2): un manuscrito grande producía una tarjeta de
    cientos de miles de píxeles de alto (~1,2 GB de RAM en la Raspberry) para
    un PNG que nadie puede leer. Se muestran las primeras líneas y el resto
    se indica como resumen."""
    from PIL import Image, ImageDraw
    LIMITE_LINEAS = 150
    bloques = _bloques_de_documento(texto, html)
    lineas = []
    for b in bloques:
        t = "".join(r.texto for r in b.runs).strip()
        if t:
            lineas.append(t)
    omitidas = max(0, len(lineas) - LIMITE_LINEAS)
    lineas = lineas[:LIMITE_LINEAS]
    ancho = 1000
    alto = 120 + sum(64 if i == 0 else 54 for i in range(len(lineas))) \
        + (40 if omitidas else 0)
    img = Image.new("RGB", (ancho, max(300, alto)), (250, 246, 233))
    d = ImageDraw.Draw(img)
    marron = (62, 39, 35)
    gris = (141, 110, 99)
    y = 28
    for i, linea in enumerate(lineas):
        if i == 0:
            d.text((32, y), linea[:46], fill=marron)
            y += 52
            d.line([(32, y), (ancho - 32, y)], fill=(224, 213, 195), width=2)
            y += 24
            continue
        etiqueta, _, resto = linea.partition(':')
        etiqueta = etiqueta.strip()[:34]
        resto = resto.strip()[:52]
        num = None
        m = re.search(r'(\d+(?:[.,]\d+)?)\s*(?:%|/10)?', resto)
        if m:
            try:
                num = float(m.group(1).replace(',', '.'))
                if '/' in resto or '%' not in resto and num <= 10:
                    num = num * 10
            except ValueError:
                num = None
        d.text((40, y), etiqueta, fill=marron)
        if num is not None:
            ancho_barra = int(min(100, max(0, num)) / 100 * (ancho - 260))
            d.rectangle([230, y + 4, 230 + ancho_barra, y + 20],
                        fill=(122, 158, 126))
            d.rectangle([230, y + 4, ancho - 110, y + 20],
                        outline=(224, 213, 195))
        d.text((ancho - 100, y), resto.split('·')[0].strip()[:14], fill=gris)
        y += 54
    if omitidas:
        d.text((40, y), f"… y {omitidas} líneas más (imagen recortada para "
                        "no agotar la memoria)", fill=gris)
        y += 40
    import io as _io
    buf = _io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _limpiar_control(texto):
    """Quita caracteres de control C0 (salvo tabulador y saltos de línea) y DEL.

    Un documento pegado desde otra aplicación puede arrastrarlos; se
    exportaban tal cual y salían corruptos en el PDF (y ensuciaban RTF, XML y
    CSV). Se filtran una sola vez, en el punto de entrada, para los diez
    formatos (v2.2.1)."""
    if not texto:
        return texto
    return re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', '', texto)


def exportar(formato, texto, html=None, titulo=None):
    """Devuelve (bytes, mime, extension) para el formato pedido."""
    formato = (formato or "").lower().lstrip(".")
    if formato not in _MIMES:
        raise ValueError(f"Formato no soportado: {formato}. "
                         "Usa txt, rtf, docx, odt, html, csv, xlsx, ods o pdf.")
    texto = _limpiar_control(texto or "")
    html = _limpiar_control(html or "")
    if not texto.strip() and not html.strip():
        raise ValueError("No hay contenido que exportar")

    datos = None
    if formato == "txt":
        datos = exportar_txt(texto, html, titulo)
    elif formato == "rtf":
        datos = exportar_rtf(texto, html, titulo)
    elif formato == "docx":
        datos = exportar_docx(texto, html, titulo)
    elif formato == "odt":
        datos = exportar_odt(texto, html, titulo)
    elif formato == "html":
        datos = exportar_html(texto, html, titulo)
    elif formato == "csv":
        datos = exportar_csv(texto, html, titulo)
    elif formato == "xlsx":
        datos = exportar_xlsx(texto, html, titulo)
    elif formato == "ods":
        datos = exportar_ods(texto, html, titulo)
    elif formato == "png":
        datos = exportar_png(texto, html, titulo)
    else:
        datos = exportar_pdf(texto, html, titulo)

    mime, extension = _MIMES[formato]
    return datos, mime, extension
