# -*- coding: utf-8 -*-
"""
LibraryDS — Exportación del documento activo a todos los formatos de la app.

Auditoría forense 2026-12-23: reescrito tras medir la fidelidad real con
documentos ricos (títulos, formato, color, enlaces, listas anidadas, tablas
con celdas vacías/largas, imágenes de firma, símbolos ca/es/en) y juzgar la
salida con LibreOffice/pdftotext, no con la propia lectura.

Diseño:
  · El editor entrega texto (párrafos con \\n) y html enriquecido. La
    exportación usa el HTML cuando existe y garantiza el texto: si el HTML
    no se interpreta, se cae al texto plano sin perder contenido.
  · Cada formato conserva TODO lo que su formato puede conservar: negrita,
    cursiva, subrayado, tachado, color, fuente, tamaño, alineación, títulos,
    listas (con nivel y numeración real), citas, preformateado, enlaces,
    tablas (celdas vacías incluidas) e imágenes incrustadas (data URL, p. ej.
    la firma dibujada). Lo que un formato no puede (color en TXT, imagen en
    CSV) se degrada a texto explícito, nunca a silencio.
  · Sin dependencias nuevas: DOCX usa python-docx si está y si no un
    escritor OOXML propio completo (numeración, enlaces e imágenes);
    PDF es un escritor propio con anchos reales de Helvetica (AFM), tablas
    que se parten entre páginas, enlaces, imágenes y metadatos; ODT/ODS/
    XLSX/RTF/HTML/TXT/CSV son stdlib. PNG usa PIL (ya dependencia).

Punto de entrada: exportar(formato, texto, html, titulo) -> (bytes, mime, ext)
Formatos: txt, rtf, docx, odt, html, csv, xlsx, ods, png, pdf.
"""

import base64
import io
import os
import re
import zipfile
from html.parser import HTMLParser

_COLORES_NOMBRE = {
    "black": "000000", "white": "ffffff", "red": "ff0000", "green": "008000",
    "blue": "0000ff", "gray": "808080", "grey": "808080", "orange": "ffa500",
    "purple": "800080", "brown": "a52a2a", "pink": "ffc0cb", "yellow": "ffff00",
    "cyan": "00ffff", "magenta": "ff00ff", "navy": "000080", "teal": "008080",
    "maroon": "800000", "olive": "808000", "lime": "00ff00", "aqua": "00ffff",
    "fuchsia": "ff00ff", "silver": "c0c0c0", "gold": "ffd700",
}


def _color_hex(valor):
    """Color CSS -> 'rrggbb' o None. Solo formas seguras y conocidas."""
    if not valor:
        return None
    v = str(valor).strip().lower()
    if v in _COLORES_NOMBRE:
        return _COLORES_NOMBRE[v]
    m = re.fullmatch(r"#([0-9a-f]{3}|[0-9a-f]{6})", v)
    if m:
        h = m.group(1)
        return "".join(c * 2 for c in h) if len(h) == 3 else h
    m = re.fullmatch(r"rgba?\(\s*(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*(\d{1,3})"
                     r"(?:\s*,\s*[\d.]+)?\s*\)", v)
    if m:
        return "".join("%02x" % min(255, int(x)) for x in m.groups())
    return None


def _fuente_limpia(valor):
    if not valor:
        return None
    primera = str(valor).split(",")[0].strip().strip("'\"").strip()
    if not primera or len(primera) > 60 or re.search(r"[;{}()<>\\]", primera):
        return None
    return primera


def _tamano_pt(valor, base=11.0):
    if not valor:
        return None
    m = re.fullmatch(r"([\d.]+)\s*(px|pt|em|rem|%)?", str(valor).strip().lower())
    if not m:
        return None
    n = float(m.group(1))
    unidad = m.group(2) or "px"
    pt = {"px": n * 0.75, "pt": n, "em": n * base, "rem": n * base,
          "%": n * base / 100.0}[unidad]
    return max(6.0, min(72.0, pt)) if pt else None


def _enlace_seguro(href):
    if not href:
        return None
    h = str(href).strip()
    if not h or len(h) > 2000 or re.search(r"[\s\"'<>]", h):
        return None
    bajo = h.lower()
    if bajo.startswith(("http://", "https://", "mailto:", "tel:", "#", "/")):
        return h
    if re.match(r"^[a-z][a-z0-9+.-]*:", bajo):
        return None
    return h


class _Run:
    __slots__ = ("texto", "bold", "italic", "underline", "strike",
                 "fuente", "tamano", "color", "enlace", "vertical", "codigo")

    def __init__(self, texto, bold=False, italic=False, underline=False,
                 strike=False, fuente=None, tamano=None, color=None,
                 enlace=None, vertical=None, codigo=False):
        self.texto = texto
        self.bold = bold
        self.italic = italic
        self.underline = underline
        self.strike = strike
        self.fuente = fuente
        self.tamano = tamano
        self.color = color
        self.enlace = enlace
        self.vertical = vertical
        self.codigo = codigo

    def clave(self):
        return (self.bold, self.italic, self.underline, self.strike,
                self.fuente, self.tamano, self.color, self.enlace,
                self.vertical, self.codigo)


class _Bloque:
    __slots__ = ("clase", "nivel", "align", "runs", "lista", "tabla",
                 "nivel_lista", "numero", "imagen")

    def __init__(self, clase="p", nivel=0, align=None, lista=None):
        self.clase = clase      # p|h|li|tabla|blockquote|pre|hr|imagen
        self.nivel = nivel
        self.align = align
        self.runs = []
        self.lista = lista      # None|'ul'|'ol'
        self.tabla = None       # [[[_Run,…],…],…] fila 0 = cabecera
        self.nivel_lista = 0
        self.numero = None
        self.imagen = None      # {src, alt}

    def texto(self):
        if self.tabla:
            return " ".join(_celda_texto(c) for f in self.tabla for c in f)
        if self.imagen:
            return self.imagen.get("alt") or ""
        return "".join(r.texto for r in self.runs)


def _celda_texto(celda):
    if isinstance(celda, str):
        return celda
    return "".join(r.texto for r in celda)


def _parrafos_de_texto(texto):
    return [linea.rstrip() for linea in (texto or "").split("\n")]


def _limpiar_nombre(titulo):
    base = re.sub(r'[\\/:*?"<>|\r\n]+', " ", str(titulo or "documento")).strip()
    return (base or "documento")[:120]


def _escapar(t):
    import xml.sax.saxutils as su
    return su.escape(str(t or ""), {'"': "&quot;"})


_FORMATO_PESO = ("bold", "bolder", "700", "800", "900")
_BLOQUES_HTML = {"p", "div", "h1", "h2", "h3", "h4", "h5", "h6", "li",
                 "blockquote", "pre", "section", "article", "header",
                 "footer", "main", "figure", "figcaption"}


def _estilos_de(attrs):
    estilo = {}
    for parte in (attrs.get("style") or "").split(";"):
        if ":" in parte:
            clave, valor = parte.split(":", 1)
            estilo[clave.strip().lower()] = valor.strip().lower()
    return estilo


def _align_de(attrs, estilo):
    alin = estilo.get("text-align") or (attrs.get("align") or "").lower()
    return alin if alin in ("left", "center", "right", "justify") else None


class _LectorHTML(HTMLParser):
    """HTML enriquecido -> bloques. La alineación NO se hereda entre bloques
    (antes un título centrado centraba todo el documento), la pila de
    formato se cierra por etiqueta (antes <a>/<code> filtraban su estilo al
    resto) y el blanco entre bloques no crea párrafos fantasma."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.bloques = []
        self._actual = _Bloque()
        self._pila = []
        self._listas = []
        self._tabla = None
        self._pre = 0
        self._cita = 0

    def _estado(self):
        e = {"bold": False, "italic": False, "underline": False,
             "strike": False, "fuente": None, "tamano": None, "color": None,
             "enlace": None, "vertical": None, "codigo": False}
        for nivel in self._pila:
            for k in ("bold", "italic", "underline", "strike", "codigo"):
                e[k] = e[k] or nivel[k]
            for k in ("fuente", "tamano", "color", "enlace", "vertical"):
                if nivel[k]:
                    e[k] = nivel[k]
        return e

    def _cerrar_actual(self):
        if self._actual.runs or self._actual.clase in ("tabla", "imagen", "hr"):
            if self._actual.clase == "p" and not self._actual.texto().strip():
                self._actual = _Bloque()
                return
            self.bloques.append(self._actual)
        self._actual = _Bloque()

    def _nuevo_bloque(self, clase="p", nivel=0, align=None, lista=None):
        self._cerrar_actual()
        self._actual = _Bloque(clase, nivel, align, lista)
        if clase == "li":
            self._actual.nivel_lista = max(0, len(self._listas) - 1)
            if self._listas and self._listas[-1]["tipo"] == "ol":
                self._listas[-1]["contador"] += 1
                self._actual.numero = self._listas[-1]["contador"]
        elif self._cita and clase == "p":
            self._actual.clase = "blockquote"

    def _run(self, dato):
        e = self._estado()
        return _Run(dato, e["bold"], e["italic"], e["underline"], e["strike"],
                    e["fuente"], e["tamano"], e["color"], e["enlace"],
                    e["vertical"], e["codigo"])

    def _texto(self, dato):
        if not dato:
            return
        if self._tabla is not None and self._tabla["celda"] is not None:
            if not self._pre:
                dato = re.sub(r"\s+", " ", dato)
            self._tabla["celda"].append(self._run(dato))
            return
        if not self._pre:
            dato = dato.replace("\r\n", " ").replace("\n", " ").replace("\t", " ")
            if not dato.strip() and not self._actual.runs:
                return
        self._actual.runs.append(self._run(dato))

    def _imagen(self, attrs):
        src = (attrs.get("src") or "").strip()
        alt = (attrs.get("alt") or "").strip()
        if not src:
            if alt:
                self._texto("[imagen: %s]" % alt)
            return
        if self._tabla is not None and self._tabla["celda"] is not None:
            self._tabla["celda"].append(
                _Run("[imagen: %s]" % alt if alt else "[imagen]"))
            return
        self._cerrar_actual()
        bloque = _Bloque("imagen")
        bloque.imagen = {"src": src, "alt": alt}
        self.bloques.append(bloque)
        self._actual = _Bloque()

    def _estado_inline(self, tag, atributos, estilo, forzar_bold=False):
        decor = (estilo.get("text-decoration") or
                 estilo.get("text-decoration-line") or "")
        return {
            "tag": tag, "oculto": False,
            "bold": forzar_bold or tag in ("b", "strong") or
                    estilo.get("font-weight") in _FORMATO_PESO,
            "italic": tag in ("i", "em", "cite", "var", "dfn") or
                      estilo.get("font-style") in ("italic", "oblique"),
            "underline": tag in ("u", "ins") or "underline" in decor,
            "strike": tag in ("s", "strike", "del") or "line-through" in decor,
            "fuente": _fuente_limpia(atributos.get("face") or
                                     estilo.get("font-family")),
            "tamano": estilo.get("font-size") or None,
            "color": _color_hex(estilo.get("color") or atributos.get("color")),
            "enlace": _enlace_seguro(atributos.get("href")) if tag == "a" else None,
            "vertical": ("sub" if tag == "sub" else
                         "sup" if tag == "sup" else None),
            "codigo": tag in ("code", "kbd", "samp", "tt"),
        }

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        atributos = {k.lower(): (v or "") for k, v in attrs}
        estilo = _estilos_de(atributos)
        align = _align_de(atributos, estilo)
        if tag in ("script", "style", "head", "title", "meta", "link"):
            e = self._estado_inline(tag, atributos, {})
            e["oculto"] = True
            self._pila.append(e)
            return
        if tag == "table":
            self._cerrar_actual()
            self._tabla = {"filas": [], "fila": None, "celda": None}
            return
        if self._tabla is not None:
            if tag in ("thead", "tbody", "tfoot", "caption", "colgroup", "col"):
                return
            if tag == "tr":
                self._tabla["fila"] = []
                return
            if tag in ("td", "th"):
                self._tabla["celda"] = []
                if tag == "th":
                    self._pila.append(self._estado_inline(
                        tag, atributos, estilo, forzar_bold=True))
                return
        if tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self._nuevo_bloque("h", int(tag[1]), align)
            return
        if tag == "blockquote":
            self._cita += 1
            self._nuevo_bloque("blockquote", 0, align)
            return
        if tag == "pre":
            self._pre += 1
            self._nuevo_bloque("pre", 0, align)
            return
        if tag in ("ul", "ol"):
            inicio = 1
            if tag == "ol":
                try:
                    inicio = int(atributos.get("start") or 1)
                except ValueError:
                    inicio = 1
            self._listas.append({"tipo": tag, "contador": inicio - 1})
            return
        if tag == "li":
            tipo = self._listas[-1]["tipo"] if self._listas else "ul"
            if atributos.get("value") and self._listas:
                try:
                    self._listas[-1]["contador"] = int(atributos["value"]) - 1
                except ValueError:
                    pass
            self._nuevo_bloque("li", 0, align, tipo)
            return
        if tag in ("p", "div", "section", "article", "header", "footer",
                   "main", "figure", "figcaption"):
            if self._actual.runs or self._actual.clase != "p":
                self._nuevo_bloque("p", 0, align)
            elif align:
                self._actual.align = align
            return
        if tag == "br":
            if self._pre:
                self._texto("\n")
            else:
                clase, nivel, alin, lista = (self._actual.clase,
                                             self._actual.nivel,
                                             self._actual.align,
                                             self._actual.lista)
                numero, nl = self._actual.numero, self._actual.nivel_lista
                self._cerrar_actual()
                self._actual = _Bloque(clase, nivel, alin, lista)
                self._actual.numero, self._actual.nivel_lista = numero, nl
            return
        if tag == "hr":
            self._cerrar_actual()
            self.bloques.append(_Bloque("hr"))
            self._actual = _Bloque()
            return
        if tag == "img":
            self._imagen(atributos)
            return
        self._pila.append(self._estado_inline(tag, atributos, estilo))

    def handle_startendtag(self, tag, attrs):
        if tag.lower() in ("br", "hr", "img"):
            self.handle_starttag(tag, attrs)
            return
        self.handle_starttag(tag, attrs)
        self.handle_endtag(tag)

    def handle_endtag(self, tag):
        tag = tag.lower()
        if self._tabla is not None:
            if tag in ("td", "th") and self._tabla["celda"] is not None:
                if tag == "th":
                    self._pop_tag("th")
                celda = _fusionar_runs(self._tabla["celda"])
                if celda:
                    celda[0].texto = celda[0].texto.lstrip()
                    celda[-1].texto = celda[-1].texto.rstrip()
                    celda = [r for r in celda if r.texto]
                if self._tabla["fila"] is None:
                    self._tabla["fila"] = []
                self._tabla["fila"].append(celda)
                self._tabla["celda"] = None
                return
            if tag == "tr" and self._tabla["fila"] is not None:
                if self._tabla["fila"]:
                    self._tabla["filas"].append(self._tabla["fila"])
                self._tabla["fila"] = None
                return
            if tag == "table":
                filas = self._tabla["filas"]
                self._tabla = None
                if filas:
                    bloque = _Bloque("tabla")
                    bloque.tabla = filas
                    self.bloques.append(bloque)
                self._actual = _Bloque()
                return
            if tag in ("thead", "tbody", "tfoot"):
                return
        if tag in ("ul", "ol"):
            self._cerrar_actual()
            for i in range(len(self._listas) - 1, -1, -1):
                if self._listas[i]["tipo"] == tag:
                    del self._listas[i]
                    break
            return
        if tag == "blockquote":
            self._cerrar_actual()
            self._cita = max(0, self._cita - 1)
            return
        if tag == "pre":
            self._cerrar_actual()
            self._pre = max(0, self._pre - 1)
            return
        if tag in _BLOQUES_HTML:
            self._cerrar_actual()
            return
        self._pop_tag(tag)

    def _pop_tag(self, tag):
        for i in range(len(self._pila) - 1, -1, -1):
            if self._pila[i]["tag"] == tag:
                del self._pila[i:]
                return

    def handle_data(self, data):
        if any(n.get("oculto") for n in self._pila):
            return
        self._texto(data)

    def cerrar(self):
        self.close()
        self._cerrar_actual()
        for b in self.bloques:
            b.runs = _fusionar_runs(b.runs)


def _fusionar_runs(runs):
    salida = []
    for r in runs:
        if not r.texto:
            continue
        if salida and salida[-1].clave() == r.clave():
            salida[-1].texto += r.texto
        else:
            salida.append(_Run(r.texto, r.bold, r.italic, r.underline,
                               r.strike, r.fuente, r.tamano, r.color,
                               r.enlace, r.vertical, r.codigo))
    return salida


def _bloques_de_html(html):
    lector = _LectorHTML()
    try:
        lector.feed(html or "")
        lector.cerrar()
        if lector.bloques:
            return lector.bloques
    except Exception:
        pass
    return [_Bloque_para_texto(l) for l in _parrafos_de_texto(html or "")]


def _Bloque_para_texto(linea):
    bloque = _Bloque()
    if linea.strip():
        bloque.runs.append(_Run(linea))
    return bloque


def _bloques_de_documento(texto, html):
    """HTML enriquecido si llega; si no, texto plano. Nunca vacío si hay texto."""
    if html and html.strip():
        bloques = _bloques_de_html(html)
        if "".join(b.texto() for b in bloques).strip() or \
                any(b.clase == "imagen" for b in bloques):
            return bloques
    return [_Bloque_para_texto(l) for l in _parrafos_de_texto(texto or "")]


def _imagen_bytes(src):
    """data URL -> (bytes, mime) o None. Solo png/jpeg/gif/webp, máx. 12 MB."""
    if not src or not src.startswith("data:"):
        return None
    m = re.match(r"data:(image/(?:png|jpeg|jpg|gif|webp));base64,(.+)$",
                 src, re.S)
    if not m:
        return None
    try:
        datos = base64.b64decode(m.group(2), validate=False)
    except Exception:
        return None
    if not datos or len(datos) > 12 * 1024 * 1024:
        return None
    return datos, m.group(1).replace("jpg", "jpeg")


# ======================================================
# 1) TXT
# ======================================================

def _runs_a_texto(runs):
    partes = []
    for r in runs:
        partes.append(r.texto)
        if r.enlace and r.enlace not in r.texto:
            partes.append(" (%s)" % r.enlace)
    return "".join(partes)


def exportar_txt(texto, html=None, titulo=None):
    """TXT legible con la estructura: numeración real, sangría de listas
    anidadas, cita con >, tabla con TODAS las celdas (vacías incluidas, para
    no desplazar columnas) y enlaces con su URL."""
    if not (html and html.strip()):
        return (texto or "").replace("\r\n", "\n").encode("utf-8")
    lineas = []
    for b in _bloques_de_documento(texto, html):
        if b.clase == "tabla":
            for fila in b.tabla:
                lineas.append(" | ".join(_celda_texto(c) for c in fila))
            lineas.append("")
            continue
        if b.clase == "hr":
            lineas.append("—" * 20)
            continue
        if b.clase == "imagen":
            alt = b.imagen.get("alt") or ""
            src = b.imagen.get("src") or ""
            if src.startswith("data:"):
                lineas.append("[imagen: %s]" % alt if alt else "[imagen]")
            else:
                lineas.append("[imagen: %s (%s)]" % (alt, src) if alt
                              else "[imagen: %s]" % src)
            continue
        contenido = _runs_a_texto(b.runs)
        if b.clase == "pre":
            lineas.extend(contenido.strip("\n").split("\n"))
            continue
        contenido = contenido.strip()
        if not contenido:
            continue
        if b.clase == "li":
            marcador = ("%d. " % b.numero) if b.lista == "ol" and b.numero \
                else "• "
            lineas.append("  " * b.nivel_lista + marcador + contenido)
        elif b.clase == "blockquote":
            lineas.append("> " + contenido)
        else:
            lineas.append(contenido)
    return ("\n".join(lineas).strip() + "\n").encode("utf-8")


# ======================================================
# 2) RTF (tabla real, color, enlace, imagen)
# ======================================================

def _rtf_escape(texto):
    """Texto -> RTF seguro (ASCII 7 bits con \\uN para Unicode)."""
    trozos = []
    for caracter in texto or "":
        codigo = ord(caracter)
        if caracter in "\\{}":
            trozos.append("\\" + caracter)
        elif caracter == "\t":
            trozos.append("\\tab ")
        elif caracter == "\n":
            trozos.append("\\line ")
        elif 32 <= codigo < 127:
            trozos.append(caracter)
        elif codigo <= 0xFFFF:
            firmado = codigo - 0x10000 if codigo > 0x7FFF else codigo
            trozos.append("\\u%d?" % firmado)
        else:
            cp = codigo - 0x10000
            alto = 0xD800 + (cp >> 10)
            bajo = 0xDC00 + (cp & 0x3FF)
            trozos.append("\\u%d?\\u%d?" % (alto - 0x10000, bajo - 0x10000))
    return "".join(trozos)


_RTF_TAMANOS = {1: 36, 2: 32, 3: 28, 4: 26, 5: 24, 6: 22}


def exportar_rtf(texto, html=None, titulo=None):
    bloques = _bloques_de_documento(texto, html)
    # Tabla de colores: índice 0 = automático
    colores = []
    for b in bloques:
        for r in list(b.runs) + [r for f in (b.tabla or []) for c in f
                                 for r in c]:
            if r.color and r.color not in colores:
                colores.append(r.color)

    def run_rtf(r, base_bold=False, base_fs=None):
        marcas = []
        marcas.append("\\b" if (r.bold or base_bold) else "\\b0")
        marcas.append("\\i" if r.italic else "\\i0")
        marcas.append("\\ul" if r.underline else "\\ulnone")
        marcas.append("\\strike" if r.strike else "\\strike0")
        if r.color:
            marcas.append("\\cf%d" % (colores.index(r.color) + 1))
        else:
            marcas.append("\\cf0")
        pt = _tamano_pt(r.tamano)
        if pt:
            marcas.append("\\fs%d" % int(round(pt * 2)))
        elif base_fs:
            marcas.append("\\fs%d" % base_fs)
        else:
            marcas.append("\\fs24")
        if r.vertical == "sup":
            marcas.append("\\super")
        elif r.vertical == "sub":
            marcas.append("\\sub")
        else:
            marcas.append("\\nosupersub")
        cuerpo = "".join(marcas) + " " + _rtf_escape(r.texto)
        if r.enlace and r.enlace.startswith(("http://", "https://", "mailto:")):
            cuerpo = ('{\\field{\\*\\fldinst HYPERLINK "%s"}'
                      '{\\fldrslt %s}}' % (_rtf_escape(r.enlace), cuerpo))
        return cuerpo

    cuerpo = []
    for b in bloques:
        if b.clase == "tabla":
            n_cols = max(len(f) for f in b.tabla)
            ancho = 9360 // max(1, n_cols)
            for i, fila in enumerate(b.tabla):
                celdas = []
                for j in range(n_cols):
                    runs = fila[j] if j < len(fila) else []
                    contenido = "".join(run_rtf(r, base_bold=(i == 0))
                                        for r in runs)
                    celdas.append("\\pard\\intbl " + contenido + "\\cell")
                bordes = "".join("\\cellx%d" % (ancho * (j + 1))
                                 for j in range(n_cols))
                cuerpo.append("\\trowd\\trgaph108" + bordes +
                              "".join(celdas) + "\\row\n")
            cuerpo.append("\\pard\\par\n")
            continue
        if b.clase == "hr":
            cuerpo.append("\\pard\\qc " + _rtf_escape("—" * 20) + "\\par\n")
            continue
        if b.clase == "imagen":
            datos = _imagen_bytes(b.imagen.get("src"))
            if datos and datos[1] in ("image/png", "image/jpeg"):
                tipo = "pngblip" if datos[1] == "image/png" else "jpegblip"
                cuerpo.append("\\pard\\qc {\\pict\\%s %s}\\par\n"
                              % (tipo, datos[0].hex()))
            else:
                alt = b.imagen.get("alt") or ""
                cuerpo.append("\\pard " + _rtf_escape(
                    "[imagen: %s]" % alt if alt else "[imagen]") + "\\par\n")
            continue
        if not b.texto().strip() and b.clase != "pre":
            continue
        align = {"center": "\\qc", "right": "\\qr",
                 "justify": "\\qj"}.get(b.align, "\\ql")
        sangria = ""
        if b.clase == "li":
            sangria = "\\li%d\\fi-360 " % (720 + 360 * b.nivel_lista)
        elif b.clase == "blockquote":
            sangria = "\\li720\\ri720 "
        base_fs = _RTF_TAMANOS.get(b.nivel) if b.clase == "h" else None
        trozos = ["\\pard%s %s" % (align, sangria)]
        if b.clase == "li":
            marcador = ("%d.\\tab " % b.numero) if b.lista == "ol" and b.numero \
                else _rtf_escape("•") + "\\tab "
            trozos.append(marcador)
        for r in b.runs:
            trozos.append(run_rtf(r, base_bold=(b.clase == "h"),
                                  base_fs=base_fs))
        trozos.append("\\par\n")
        cuerpo.append("".join(trozos))

    colortbl = "{\\colortbl;" + "".join(
        "\\red%d\\green%d\\blue%d;" % (int(c[0:2], 16), int(c[2:4], 16),
                                       int(c[4:6], 16)) for c in colores) + "}"
    rtf = ("{\\rtf1\\ansi\\ansicpg1252\\deff0\\deflang3082\n"
           "{\\fonttbl{\\f0\\froman Georgia;}{\\f1\\fmodern Courier New;}}\n"
           + colortbl + "\n\\fs24\n" + "".join(cuerpo) + "}")
    return rtf.encode("ascii", errors="replace")


# ======================================================
# 3) HTML autocontenido
# ======================================================

def _run_html(r):
    estilo = []
    if r.color:
        estilo.append("color:#" + r.color)
    if r.fuente:
        estilo.append("font-family:'%s',serif" % r.fuente)
    pt = _tamano_pt(r.tamano)
    if pt:
        estilo.append("font-size:%.1fpt" % pt)
    contenido = _escapar(r.texto)
    if r.codigo:
        contenido = "<code>%s</code>" % contenido
    if r.vertical == "sub":
        contenido = "<sub>%s</sub>" % contenido
    elif r.vertical == "sup":
        contenido = "<sup>%s</sup>" % contenido
    if r.strike:
        contenido = "<s>%s</s>" % contenido
    if r.underline:
        contenido = "<u>%s</u>" % contenido
    if r.italic:
        contenido = "<i>%s</i>" % contenido
    if r.bold:
        contenido = "<b>%s</b>" % contenido
    if estilo:
        contenido = '<span style="%s">%s</span>' % (";".join(estilo), contenido)
    if r.enlace:
        contenido = '<a href="%s">%s</a>' % (_escapar(r.enlace), contenido)
    return contenido


def exportar_html(texto, html=None, titulo=None):
    """HTML independiente con TODO el formato del documento: color, fuente,
    tamaño, enlaces, imágenes, listas anidadas con numeración, cita, pre."""
    bloques = _bloques_de_documento(texto, html)
    partes = []
    i = 0
    while i < len(bloques):
        b = bloques[i]
        if b.clase == "li":
            # Grupo de lista completo -> árbol anidado real
            grupo = []
            while i < len(bloques) and bloques[i].clase == "li":
                grupo.append(bloques[i])
                i += 1
            idx = 0
            while idx < len(grupo):
                html_lista, idx = _lista_html(grupo, idx, grupo[idx].nivel_lista)
                partes.append(html_lista)
            continue
        i += 1
        if b.clase == "tabla":
            n_cols = max(len(f) for f in b.tabla)
            filas = []
            for fi, fila in enumerate(b.tabla):
                celdas = "".join(
                    "<%s>%s</%s>" % ("th" if fi == 0 else "td",
                                     "".join(_run_html(r) for r in
                                             (fila[j] if j < len(fila) else [])),
                                     "th" if fi == 0 else "td")
                    for j in range(n_cols))
                filas.append("<tr>%s</tr>" % celdas)
            if filas:
                partes.append("<table><thead>%s</thead><tbody>%s</tbody></table>"
                              % (filas[0], "".join(filas[1:])))
            else:
                partes.append("<table></table>")
            continue
        if b.clase == "hr":
            partes.append("<hr>")
            continue
        if b.clase == "imagen":
            src = b.imagen.get("src") or ""
            if src.startswith("data:image/") or _enlace_seguro(src):
                partes.append('<p class="img"><img src="%s" alt="%s"></p>'
                              % (_escapar(src), _escapar(b.imagen.get("alt"))))
            else:
                partes.append("<p>[imagen: %s]</p>"
                              % _escapar(b.imagen.get("alt") or ""))
            continue
        contenido = "".join(_run_html(r) for r in b.runs)
        if b.clase != "pre" and not contenido.strip():
            continue
        alin = ' style="text-align:%s"' % b.align if b.align in (
            "center", "right", "justify") else ""
        if b.clase == "h":
            nivel = "h%d" % min(max(b.nivel, 1), 6)
            partes.append("<%s%s>%s</%s>" % (nivel, alin, contenido, nivel))
        elif b.clase == "blockquote":
            partes.append("<blockquote%s>%s</blockquote>" % (alin, contenido))
        elif b.clase == "pre":
            partes.append("<pre>%s</pre>" % _escapar(b.texto().strip("\n")))
        else:
            partes.append("<p%s>%s</p>" % (alin, contenido))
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
           'p{margin:0 0 10px}ul,ol{margin:0 0 12px;padding-left:26px}'
           'li{margin:0 0 5px}blockquote{margin:0 0 12px;padding:4px 16px;'
           'border-left:3px solid #b59244;color:#4e342e}'
           'pre{background:#f5efe3;padding:12px;overflow-x:auto;'
           'font-family:ui-monospace,Menlo,Consolas,monospace;font-size:14px}'
           'table{border-collapse:collapse;width:100%;margin:12px 0 18px;'
           'font-size:14.5px}th{background:#f5efe3;text-align:left}'
           'th,td{border:1px solid #d7ccc8;padding:6px 9px;vertical-align:top}'
           '.img{text-align:center}.img img{max-width:100%}'
           '.pie{margin-top:26px;padding-top:10px;border-top:1px solid #e0d5c3;'
           'font-size:13px;color:#6d4c41}'
           '</style></head><body>' + "".join(partes) +
           '<p class="pie">Generado por LibraryDS.</p></body></html>')
    return doc.encode("utf-8")


def _lista_html(grupo, indice, nivel):
    """Devuelve (html, siguiente_indice) para el nivel dado."""
    tipo = grupo[indice].lista or "ul"
    inicio = grupo[indice].numero if tipo == "ol" else None
    apertura = "<%s%s>" % (tipo, ' start="%d"' % inicio
                           if inicio and inicio != 1 else "")
    partes = [apertura]
    i = indice
    while i < len(grupo):
        b = grupo[i]
        if b.nivel_lista < nivel:
            break
        if b.nivel_lista > nivel:
            sub, i = _lista_html(grupo, i, b.nivel_lista)
            # La sublista va dentro del último <li>
            if partes[-1].endswith("</li>"):
                partes[-1] = partes[-1][:-5] + sub + "</li>"
            else:
                partes.append("<li>%s</li>" % sub)
            continue
        if (b.lista or "ul") != tipo:
            break
        contenido = "".join(_run_html(r) for r in b.runs)
        alin = ' style="text-align:%s"' % b.align if b.align in (
            "center", "right", "justify") else ""
        partes.append("<li%s>%s</li>" % (alin, contenido))
        i += 1
    partes.append("</%s>" % tipo)
    return "".join(partes), i


# ======================================================
# 4) DOCX (python-docx si está; si no, OOXML propio completo)
# ======================================================

def exportar_docx(texto, html=None, titulo=None):
    try:
        import docx  # noqa: F401
        return _docx_python_docx(texto, html, titulo)
    except Exception:
        return _docx_minimo(texto, html, titulo)


def _docx_python_docx(texto, html, titulo):
    import docx
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.shared import Inches, Pt, RGBColor

    documento = docx.Document()
    if titulo:
        try:
            documento.core_properties.title = _limpiar_nombre(titulo)
        except Exception:
            pass
    alineaciones = {"left": WD_ALIGN_PARAGRAPH.LEFT,
                    "center": WD_ALIGN_PARAGRAPH.CENTER,
                    "right": WD_ALIGN_PARAGRAPH.RIGHT,
                    "justify": WD_ALIGN_PARAGRAPH.JUSTIFY}

    def anadir_run(parrafo, r, base_bold=False):
        if r.enlace and r.enlace.startswith(("http://", "https://", "mailto:")):
            parte = parrafo.part
            r_id = parte.relate_to(
                r.enlace,
                "http://schemas.openxmlformats.org/officeDocument/2006/"
                "relationships/hyperlink", is_external=True)
            from docx.oxml.ns import qn
            from docx.oxml import OxmlElement
            enlace_el = OxmlElement("w:hyperlink")
            enlace_el.set(qn("r:id"), r_id)
            run_el = OxmlElement("w:r")
            enlace_el.append(run_el)
            parrafo._p.append(enlace_el)
            from docx.text.run import Run
            pieza = Run(run_el, parrafo)
            pieza.text = r.texto
        else:
            pieza = parrafo.add_run(r.texto)
        pieza.bold = bool(r.bold or base_bold)
        pieza.italic = bool(r.italic)
        if r.underline or r.enlace:
            pieza.underline = True
        if r.strike:
            pieza.font.strike = True
        if r.color:
            pieza.font.color.rgb = RGBColor.from_string(r.color.upper())
        elif r.enlace:
            pieza.font.color.rgb = RGBColor(0x1A, 0x4C, 0x8B)
        fuente = r.fuente or ("Consolas" if r.codigo else None)
        if fuente:
            pieza.font.name = fuente
        pt = _tamano_pt(r.tamano)
        if pt:
            pieza.font.size = Pt(pt)
        if r.vertical == "sub":
            pieza.font.subscript = True
        elif r.vertical == "sup":
            pieza.font.superscript = True
        return pieza

    # Numeración ordenada con inicio real: una instancia nueva por lista
    estado_ol = {"actual": None}

    def reiniciar_ol(parrafo, inicio):
        try:
            from docx.oxml.ns import qn
            from docx.oxml import OxmlElement
            numeracion = documento.part.numbering_part.numbering_definitions
            # abstractNum del estilo «List Number»: estilo -> numId -> abstract
            abstract_id = None
            try:
                estilo_el = documento.styles["List Number"].element
                num_id_estilo = estilo_el.find(
                    ".//" + qn("w:numId")).get(qn("w:val"))
                for num_el in numeracion._numbering.findall(qn("w:num")):
                    if num_el.get(qn("w:numId")) == num_id_estilo:
                        abstract_id = num_el.find(
                            qn("w:abstractNumId")).get(qn("w:val"))
            except Exception:
                abstract_id = None
            if abstract_id is None:
                for abstracto in numeracion._numbering.findall(
                        qn("w:abstractNum")):
                    for nombre_el in abstracto.findall(qn("w:name")):
                        if "List Number" in (nombre_el.get(qn("w:val")) or ""):
                            abstract_id = abstracto.get(
                                qn("w:abstractNumId"))
            if abstract_id is None:
                return
            ids = [int(n.get(qn("w:numId"))) for n in
                   numeracion._numbering.findall(qn("w:num"))]
            nuevo_id = (max(ids) + 1) if ids else 1
            num = OxmlElement("w:num")
            num.set(qn("w:numId"), str(nuevo_id))
            ref = OxmlElement("w:abstractNumId")
            ref.set(qn("w:val"), str(abstract_id))
            num.append(ref)
            override = OxmlElement("w:lvlOverride")
            override.set(qn("w:ilvl"), "0")
            start = OxmlElement("w:startOverride")
            start.set(qn("w:val"), str(inicio or 1))
            override.append(start)
            num.append(override)
            numeracion._numbering.append(num)
            p_pr = parrafo._p.get_or_add_pPr()
            num_pr = OxmlElement("w:numPr")
            ilvl = OxmlElement("w:ilvl"); ilvl.set(qn("w:val"), "0")
            num_id = OxmlElement("w:numId"); num_id.set(qn("w:val"), str(nuevo_id))
            num_pr.append(ilvl); num_pr.append(num_id)
            p_pr.append(num_pr)
            estado_ol["actual"] = nuevo_id
        except Exception:
            pass

    anterior_ol = False
    for bloque in _bloques_de_documento(texto, html):
        if bloque.clase == "tabla":
            anterior_ol = False
            filas = bloque.tabla
            n_cols = max(len(f) for f in filas)
            tabla = documento.add_table(rows=len(filas), cols=n_cols)
            try:
                tabla.style = "Table Grid"
            except Exception:
                pass
            for i, fila in enumerate(filas):
                for j in range(n_cols):
                    celda = tabla.cell(i, j)
                    runs = fila[j] if j < len(fila) else []
                    for r in runs:
                        anadir_run(celda.paragraphs[0], r, base_bold=(i == 0))
            documento.add_paragraph("")
            continue
        if bloque.clase == "hr":
            anterior_ol = False
            p = documento.add_paragraph("—" * 20)
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            continue
        if bloque.clase == "imagen":
            anterior_ol = False
            datos = _imagen_bytes(bloque.imagen.get("src"))
            if datos:
                try:
                    from PIL import Image
                    with Image.open(io.BytesIO(datos[0])) as im:
                        ancho_px = im.width
                    ancho = min(6.0, max(0.5, ancho_px / 150.0))
                except Exception:
                    ancho = 3.0
                p = documento.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p.add_run().add_picture(io.BytesIO(datos[0]),
                                        width=Inches(ancho))
            else:
                alt = bloque.imagen.get("alt") or ""
                documento.add_paragraph(
                    "[imagen: %s]" % alt if alt else "[imagen]")
            continue
        if bloque.clase == "li":
            nivel = min(bloque.nivel_lista, 2)
            if bloque.lista == "ol":
                estilo = "List Number" if nivel == 0 else "List Number %d" % (nivel + 1)
            else:
                estilo = "List Bullet" if nivel == 0 else "List Bullet %d" % (nivel + 1)
            try:
                parrafo = documento.add_paragraph(style=estilo)
            except Exception:
                parrafo = documento.add_paragraph()
            if bloque.lista == "ol" and not anterior_ol and nivel == 0:
                reiniciar_ol(parrafo, bloque.numero or 1)
            anterior_ol = bloque.lista == "ol"
        elif bloque.clase == "h":
            anterior_ol = False
            parrafo = documento.add_heading("", level=min(bloque.nivel, 6))
        else:
            anterior_ol = False
            parrafo = documento.add_paragraph()
            if bloque.clase == "blockquote":
                parrafo.paragraph_format.left_indent = Inches(0.5)
                parrafo.paragraph_format.right_indent = Inches(0.5)
        if bloque.align in alineaciones:
            parrafo.alignment = alineaciones[bloque.align]
        for run in bloque.runs:
            anadir_run(parrafo, run, base_bold=(bloque.clase == "h"))

    bufer = io.BytesIO()
    documento.save(bufer)
    return bufer.getvalue()


def _docx_minimo(texto, html, titulo):
    """DOCX propio completo (stdlib): numeración real, enlaces, imágenes,
    color, tablas y títulos válidos para Word/LibreOffice sin python-docx."""
    W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
    R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    bloques = _bloques_de_documento(texto, html)
    # Cada grupo <ol> con su startOverride: sin esto, start=5 salía como 1.
    bloque_num = {}
    num_overrides = []  # (numId, nivel, inicio)
    _prev_li = None
    _num_actual = None
    for _b in bloques:
        if _b.clase == "li" and _b.lista == "ol":
            continua = (_prev_li is not None and _prev_li.lista == "ol"
                        and _b.nivel_lista == _prev_li.nivel_lista
                        and _b.numero == (_prev_li.numero or 0) + 1)
            if not continua:
                _num_actual = 2 + len(num_overrides)
                num_overrides.append((_num_actual, min(_b.nivel_lista, 8),
                                      _b.numero or 1))
            bloque_num[id(_b)] = _num_actual
            _prev_li = _b
        elif _b.clase == "li":
            _prev_li = _b
        else:
            _prev_li = None
    rels = []          # (id, tipo, target, externo)
    medios = []        # (nombre, bytes)
    contador_rel = [2]  # rId1 = documento, rId2 = numeración

    def nueva_rel(tipo, target, externo=False):
        contador_rel[0] += 1
        rid = "rId%d" % contador_rel[0]
        rels.append((rid, tipo, target, externo))
        return rid

    def run_xml(r, base_bold=False, base_sz=None):
        marcas = []
        if r.bold or base_bold:
            marcas.append("<w:b/>")
        if r.italic:
            marcas.append("<w:i/>")
        if r.underline or r.enlace:
            marcas.append('<w:u w:val="single"/>')
        if r.strike:
            marcas.append("<w:strike/>")
        color = r.color or ("1a4c8b" if r.enlace else None)
        if color:
            marcas.append('<w:color w:val="%s"/>' % color.upper())
        fuente = r.fuente or ("Consolas" if r.codigo else None)
        if fuente:
            f = _escapar(fuente)
            marcas.append('<w:rFonts w:ascii="%s" w:hAnsi="%s" w:cs="%s"/>'
                          % (f, f, f))
        pt = _tamano_pt(r.tamano)
        if pt:
            marcas.append('<w:sz w:val="%d"/>' % int(round(pt * 2)))
        elif base_sz:
            marcas.append('<w:sz w:val="%d"/>' % base_sz)
        if r.vertical in ("sub", "sup"):
            marcas.append('<w:vertAlign w:val="%s"/>'
                          % ("subscript" if r.vertical == "sub" else "superscript"))
        rpr = "<w:rPr>%s</w:rPr>" % "".join(marcas) if marcas else ""
        pieza = ('<w:r>%s<w:t xml:space="preserve">%s</w:t></w:r>'
                 % (rpr, _escapar(r.texto)))
        if r.enlace and r.enlace.startswith(("http://", "https://", "mailto:")):
            rid = nueva_rel(R + "/hyperlink", r.enlace, externo=True)
            return '<w:hyperlink r:id="%s">%s</w:hyperlink>' % (rid, pieza)
        return pieza

    def parrafo_xml(bloque):
        align_xml = ""
        if bloque.align in ("center", "right", "justify", "left"):
            align_xml = '<w:jc w:val="%s"/>' % (
                "both" if bloque.align == "justify" else bloque.align)
        sangria = ""
        if bloque.clase == "li":
            sangria = ('<w:numPr><w:ilvl w:val="%d"/><w:numId w:val="%d"/>'
                       '</w:numPr>' % (min(bloque.nivel_lista, 8),
                                       bloque_num.get(id(bloque), 2)
                                       if bloque.lista == "ol" else 1))
        elif bloque.clase == "blockquote":
            sangria = '<w:ind w:left="720" w:right="720"/>'
        estilo_p = ""
        if bloque.clase == "h":
            estilo_p = ('<w:pStyle w:val="Heading%d"/>'
                        '<w:outlineLvl w:val="%d"/>'
                        % (min(bloque.nivel, 6), min(bloque.nivel, 6) - 1))
        ppr = ""
        if estilo_p or sangria or align_xml:
            ppr = "<w:pPr>%s%s%s</w:pPr>" % (estilo_p, sangria, align_xml)
        base_sz = None
        if bloque.clase == "h":
            base_sz = 28 + (6 - min(bloque.nivel, 6)) * 4
        piezas = "".join(run_xml(r, base_bold=(bloque.clase == "h"),
                                 base_sz=base_sz) for r in bloque.runs)
        return "<w:p>%s%s</w:p>" % (ppr, piezas)

    parrafos_xml = []
    for bloque in bloques:
        if bloque.clase == "tabla":
            filas = bloque.tabla
            n_cols = max(len(f) for f in filas)
            anchos = max(1, 9360 // n_cols)
            rejilla = "".join('<w:gridCol w:w="%d"/>' % anchos
                              for _ in range(n_cols))
            filas_xml = []
            for i, fila in enumerate(filas):
                celdas = []
                for j in range(n_cols):
                    runs = fila[j] if j < len(fila) else []
                    contenido = "".join(run_xml(r, base_bold=(i == 0))
                                        for r in runs)
                    celdas.append(
                        '<w:tc><w:tcPr><w:tcW w:w="%d" w:type="dxa"/>'
                        '<w:tcBorders>'
                        '<w:top w:val="single" w:sz="4"/>'
                        '<w:left w:val="single" w:sz="4"/>'
                        '<w:bottom w:val="single" w:sz="4"/>'
                        '<w:right w:val="single" w:sz="4"/>'
                        '</w:tcBorders></w:tcPr><w:p>%s</w:p></w:tc>'
                        % (anchos, contenido))
                filas_xml.append("<w:tr>%s</w:tr>" % "".join(celdas))
            parrafos_xml.append(
                '<w:tbl><w:tblPr><w:tblW w:w="9360" w:type="dxa"/>'
                '<w:tblBorders>'
                '<w:top w:val="single" w:sz="4"/>'
                '<w:left w:val="single" w:sz="4"/>'
                '<w:bottom w:val="single" w:sz="4"/>'
                '<w:right w:val="single" w:sz="4"/>'
                '<w:insideH w:val="single" w:sz="4"/>'
                '<w:insideV w:val="single" w:sz="4"/>'
                '</w:tblBorders></w:tblPr><w:tblGrid>%s</w:tblGrid>%s</w:tbl>'
                % (rejilla, "".join(filas_xml)))
            continue
        if bloque.clase == "hr":
            parrafos_xml.append(
                '<w:p><w:pPr><w:jc w:val="center"/></w:pPr>'
                '<w:r><w:t>%s</w:t></w:r></w:p>' % _escapar("—" * 20))
            continue
        if bloque.clase == "imagen":
            datos = _imagen_bytes(bloque.imagen.get("src"))
            if datos and datos[1] in ("image/png", "image/jpeg", "image/gif"):
                ext = {"image/png": "png", "image/jpeg": "jpeg",
                       "image/gif": "gif"}[datos[1]]
                nombre = "media/imagen%d.%s" % (len(medios) + 1, ext)
                medios.append((nombre, datos[0]))
                rid = nueva_rel(R + "/image", nombre)
                try:
                    from PIL import Image
                    with Image.open(io.BytesIO(datos[0])) as im:
                        ancho_px, alto_px = im.size
                except Exception:
                    ancho_px, alto_px = 300, 200
                cx = int(min(6.0, max(0.5, ancho_px / 150.0)) * 914400)
                cy = int(cx * alto_px / max(1, ancho_px))
                parrafos_xml.append(
                    '<w:p><w:pPr><w:jc w:val="center"/></w:pPr><w:r>'
                    '<w:drawing><wp:inline '
                    'xmlns:wp="http://schemas.openxmlformats.org/drawingml/'
                    '2006/wordprocessingDrawing">'
                    '<wp:extent cx="%d" cy="%d"/><wp:docPr id="%d" name="Imagen"/>'
                    '<a:graphic xmlns:a="http://schemas.openxmlformats.org/'
                    'drawingml/2006/main"><a:graphicData uri="http://schemas.'
                    'openxmlformats.org/drawingml/2006/picture">'
                    '<pic:pic xmlns:pic="http://schemas.openxmlformats.org/'
                    'drawingml/2006/picture"><pic:nvPicPr><pic:cNvPr id="0" '
                    'name="imagen"/><pic:cNvPicPr/></pic:nvPicPr>'
                    '<pic:blipFill><a:blip r:embed="%s"/><a:stretch>'
                    '<a:fillRect/></a:stretch></pic:blipFill>'
                    '<pic:spPr><a:xfrm><a:off x="0" y="0"/>'
                    '<a:ext cx="%d" cy="%d"/></a:xfrm>'
                    '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom>'
                    '</pic:spPr></pic:pic></a:graphicData></a:graphic>'
                    '</wp:inline></w:drawing></w:r></w:p>'
                    % (cx, cy, len(medios), rid, cx, cy))
            else:
                alt = bloque.imagen.get("alt") or ""
                parrafos_xml.append("<w:p><w:r><w:t>%s</w:t></w:r></w:p>"
                                    % _escapar("[imagen: %s]" % alt if alt
                                               else "[imagen]"))
            continue
        parrafos_xml.append(parrafo_xml(bloque))
    if not parrafos_xml:
        parrafos_xml = ["<w:p/>"]

    documento = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<w:document xmlns:w="%s" xmlns:r="%s"><w:body>' % (W, R)
        + "".join(parrafos_xml)
        + '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/>'
          '<w:pgMar w:top="1417" w:right="1417" w:bottom="1417" '
          'w:left="1417"/></w:sectPr></w:body></w:document>')

    niveles_bullet = "".join(
        '<w:lvl w:ilvl="%d"><w:start w:val="1"/><w:numFmt w:val="bullet"/>'
        '<w:lvlText w:val="•"/><w:lvlJc w:val="left"/>'
        '<w:pPr><w:ind w:left="%d" w:hanging="360"/></w:pPr></w:lvl>'
        % (i, 720 + 360 * i) for i in range(9))
    niveles_decimal = "".join(
        '<w:lvl w:ilvl="%d"><w:start w:val="1"/><w:numFmt w:val="decimal"/>'
        '<w:lvlText w:val="%%%d."/><w:lvlJc w:val="left"/>'
        '<w:pPr><w:ind w:left="%d" w:hanging="360"/></w:pPr></w:lvl>'
        % (i, i + 1, 720 + 360 * i) for i in range(9))
    numeracion = ((
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<w:numbering xmlns:w="%s">'
        '<w:abstractNum w:abstractNumId="0">%s</w:abstractNum>'
        '<w:abstractNum w:abstractNumId="1">%s</w:abstractNum>'
        '<w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num>'
        % (W, niveles_bullet, niveles_decimal))
        + "".join(
            '<w:num w:numId="%d"><w:abstractNumId w:val="1"/>'
            '<w:lvlOverride w:ilvl="%d"><w:startOverride w:val="%d"/>'
            '</w:lvlOverride></w:num>' % (nid, niv, ini)
            for nid, niv, ini in (num_overrides or [(2, 0, 1)]))
        + '</w:numbering>')

    estilos = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<w:styles xmlns:w="%s">'
        '<w:docDefaults><w:rPrDefault><w:rPr>'
        '<w:rFonts w:ascii="Georgia" w:hAnsi="Georgia"/>'
        '<w:sz w:val="22"/></w:rPr></w:rPrDefault></w:docDefaults>'
        % W + "".join(
            '<w:style w:type="paragraph" w:styleId="Heading%d">'
            '<w:name w:val="heading %d"/><w:basedOn w:val="Normal"/>'
            '<w:pPr><w:outlineLvl w:val="%d"/></w:pPr>'
            '<w:rPr><w:b/><w:sz w:val="%d"/></w:rPr></w:style>'
            % (i, i, i - 1, 28 + (6 - i) * 4) for i in range(1, 7))
        + '<w:style w:type="paragraph" w:default="1" w:styleId="Normal">'
          '<w:name w:val="Normal"/></w:style></w:styles>')

    overrides = [
        ('/word/document.xml',
         'application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml'),
        ('/word/numbering.xml',
         'application/vnd.openxmlformats-officedocument.wordprocessingml.numbering+xml'),
        ('/word/styles.xml',
         'application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml'),
        ('/docProps/core.xml',
         'application/vnd.openxmlformats-package.core-properties+xml'),
    ]
    defaults = [('rels', 'application/vnd.openxmlformats-package.relationships+xml'),
                ('xml', 'application/xml'), ('png', 'image/png'),
                ('jpeg', 'image/jpeg'), ('gif', 'image/gif')]
    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        + "".join('<Default Extension="%s" ContentType="%s"/>' % d
                  for d in defaults)
        + "".join('<Override PartName="%s" ContentType="%s"/>' % o
                  for o in overrides) + '</Types>')
    rels_raiz = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="%s/officeDocument" Target="word/document.xml"/>'
        '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>'
        '</Relationships>' % R)
    rels_doc = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId2" Type="%s/numbering" Target="numbering.xml"/>'
        '<Relationship Id="rId3" Type="%s/styles" Target="styles.xml"/>'
        % (R, R)
        + "".join('<Relationship Id="%s" Type="%s" Target="%s"%s/>'
                  % (rid, tipo, _escapar(target),
                     ' TargetMode="External"' if externo else "")
                  for rid, tipo, target, externo in rels)
        + '</Relationships>')
    core = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/'
        'package/2006/metadata/core-properties" '
        'xmlns:dc="http://purl.org/dc/elements/1.1/">'
        '<dc:title>%s</dc:title></cp:coreProperties>'
        % _escapar(_limpiar_nombre(titulo)))

    bufer = io.BytesIO()
    with zipfile.ZipFile(bufer, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", content_types)
        z.writestr("_rels/.rels", rels_raiz)
        z.writestr("word/document.xml", documento)
        z.writestr("word/numbering.xml", numeracion)
        z.writestr("word/styles.xml", estilos)
        z.writestr("word/_rels/document.xml.rels", rels_doc)
        z.writestr("docProps/core.xml", core)
        for nombre, datos in medios:
            z.writestr("word/" + nombre, datos)
    return bufer.getvalue()


# ======================================================
# 5) ODT (namespaces completos, estilos por run, imagen, enlace)
# ======================================================

def exportar_odt(texto, html=None, titulo=None):
    bloques = _bloques_de_documento(texto, html)
    estilos = {}       # firma -> (nombre, xml)
    medios = []

    def estilo_texto(r, base_bold=False, base_pt=None):
        props = []
        if r.bold or base_bold:
            props.append('fo:font-weight="bold"')
        if r.italic:
            props.append('fo:font-style="italic"')
        if r.underline or r.enlace:
            props.append('style:text-underline-style="solid"')
        if r.strike:
            props.append('style:text-line-through-style="solid"')
        color = r.color or ("1a4c8b" if r.enlace else None)
        if color:
            props.append('fo:color="#%s"' % color)
        fuente = r.fuente or ("Consolas" if r.codigo else None)
        if fuente:
            props.append("style:font-name=\"%s\"" % _escapar(fuente))
        pt = _tamano_pt(r.tamano) or base_pt
        if pt:
            props.append('fo:font-size="%.1fpt"' % pt)
        if r.vertical == "sup":
            props.append('style:text-position="super 58%"')
        elif r.vertical == "sub":
            props.append('style:text-position="sub 58%"')
        if not props:
            return ""
        firma = " ".join(props)
        if firma not in estilos:
            nombre = "T%d" % (len(estilos) + 1)
            estilos[firma] = (nombre,
                              '<style:style style:name="%s" style:family="text">'
                              '<style:text-properties %s/></style:style>'
                              % (nombre, firma))
        return estilos[firma][0]

    def estilo_parrafo(b):
        props = []
        if b.align:
            props.append('fo:text-align="%s"'
                         % ("justify" if b.align == "justify" else b.align))
        if b.clase == "blockquote":
            props.append('fo:margin-left="1.27cm" fo:margin-right="1.27cm"')
        if b.clase == "pre":
            props.append('fo:font-family="Consolas"')
        if not props:
            return ""
        firma = "P:" + " ".join(props)
        if firma not in estilos:
            nombre = "P%d" % (len(estilos) + 1)
            estilos[firma] = (nombre,
                              '<style:style style:name="%s" '
                              'style:family="paragraph">'
                              '<style:paragraph-properties %s/>'
                              '</style:style>' % (nombre, " ".join(props)))
        return estilos[firma][0]

    def run_odt(r, base_bold=False, base_pt=None):
        nombre = estilo_texto(r, base_bold, base_pt)
        contenido = _escapar(r.texto).replace("\t", "<text:tab/>") \
                                     .replace("\n", "<text:line-break/>")
        # Espacios múltiples/iniciales: ODF los colapsa sin text:s
        contenido = re.sub(r"  +", lambda m: " " + "<text:s/>" * (len(m.group(0)) - 1),
                           contenido)
        if nombre:
            contenido = '<text:span text:style-name="%s">%s</text:span>' \
                        % (nombre, contenido)
        if r.enlace and r.enlace.startswith(("http://", "https://", "mailto:")):
            contenido = ('<text:a xlink:href="%s" xlink:type="simple">%s</text:a>'
                         % (_escapar(r.enlace), contenido))
        return contenido

    cuerpo = []
    i = 0
    while i < len(bloques):
        b = bloques[i]
        i += 1
        if b.clase == "li":
            grupo = [b]
            while i < len(bloques) and bloques[i].clase == "li":
                grupo.append(bloques[i])
                i += 1
            idx = 0
            while idx < len(grupo):
                xml_lista, idx = _lista_odt(grupo, idx, grupo[idx].nivel_lista,
                                            run_odt, estilo_parrafo)
                cuerpo.append(xml_lista)
            continue
        if b.clase == "tabla":
            n_cols = max(len(f) for f in b.tabla)
            filas_xml = []
            for fi, fila in enumerate(b.tabla):
                celdas = []
                for j in range(n_cols):
                    runs = fila[j] if j < len(fila) else []
                    contenido = "".join(run_odt(r, base_bold=(fi == 0))
                                        for r in runs)
                    celdas.append(
                        '<table:table-cell table:style-name="Celda" '
                        'office:value-type="string"><text:p>%s</text:p>'
                        '</table:table-cell>' % contenido)
                filas_xml.append("<table:table-row>%s</table:table-row>"
                                 % "".join(celdas))
            cuerpo.append(
                '<table:table table:name="Tabla" table:style-name="Tabla">'
                '<table:table-column table:number-columns-repeated="%d"/>'
                '%s</table:table>' % (n_cols, "".join(filas_xml)))
            continue
        if b.clase == "hr":
            cuerpo.append('<text:p text:style-name="Centrado">%s</text:p>'
                          % _escapar("—" * 20))
            continue
        if b.clase == "imagen":
            datos = _imagen_bytes(b.imagen.get("src"))
            if datos and datos[1] in ("image/png", "image/jpeg", "image/gif"):
                ext = {"image/png": "png", "image/jpeg": "jpg",
                       "image/gif": "gif"}[datos[1]]
                nombre = "Pictures/imagen%d.%s" % (len(medios) + 1, ext)
                medios.append((nombre, datos[0], datos[1]))
                try:
                    from PIL import Image
                    with Image.open(io.BytesIO(datos[0])) as im:
                        ancho_px, alto_px = im.size
                except Exception:
                    ancho_px, alto_px = 300, 200
                ancho_cm = min(15.0, max(1.0, ancho_px / 59.0))
                alto_cm = ancho_cm * alto_px / max(1, ancho_px)
                cuerpo.append(
                    '<text:p text:style-name="Centrado"><draw:frame '
                    'draw:name="Imagen%d" text:anchor-type="as-char" '
                    'svg:width="%.2fcm" svg:height="%.2fcm">'
                    '<draw:image xlink:href="%s" xlink:type="simple" '
                    'xlink:show="embed" xlink:actuate="onLoad"/>'
                    '</draw:frame></text:p>'
                    % (len(medios), ancho_cm, alto_cm, nombre))
            else:
                alt = b.imagen.get("alt") or ""
                cuerpo.append("<text:p>%s</text:p>" % _escapar(
                    "[imagen: %s]" % alt if alt else "[imagen]"))
            continue
        if not b.texto().strip() and b.clase != "pre":
            continue
        nombre_p = estilo_parrafo(b)
        attr_p = ' text:style-name="%s"' % nombre_p if nombre_p else ""
        if b.clase == "h":
            nivel = min(max(b.nivel, 1), 6)
            base_pt = {1: 18, 2: 15.5, 3: 13, 4: 12, 5: 11, 6: 10.5}[nivel]
            contenido = "".join(run_odt(r, base_bold=True, base_pt=base_pt)
                                for r in b.runs)
            cuerpo.append('<text:h text:outline-level="%d"%s>%s</text:h>'
                          % (nivel, attr_p, contenido))
        else:
            contenido = "".join(run_odt(r) for r in b.runs)
            cuerpo.append("<text:p%s>%s</text:p>" % (attr_p, contenido))

    estilos_fijos = (
        '<style:style style:name="Centrado" style:family="paragraph">'
        '<style:paragraph-properties fo:text-align="center"/></style:style>'
        '<style:style style:name="Tabla" style:family="table">'
        '<style:table-properties style:width="17cm" table:align="margins"/>'
        '</style:style>'
        '<style:style style:name="Celda" style:family="table-cell">'
        '<style:table-cell-properties fo:border="0.5pt solid #000000" '
        'fo:padding="0.1cm"/></style:style>'
        '<text:list-style style:name="ListaVineta">'
        + "".join('<text:list-level-style-bullet text:level="%d" '
                  'text:bullet-char="•"><style:list-level-properties '
                  'text:min-label-width="0.6cm"/></text:list-level-style-bullet>'
                  % n for n in range(1, 10))
        + '</text:list-style>'
        '<text:list-style style:name="ListaNumero">'
        + "".join('<text:list-level-style-number text:level="%d" '
                  'style:num-format="1" style:num-suffix=".">'
                  '<style:list-level-properties '
                  'text:min-label-width="0.6cm"/></text:list-level-style-number>'
                  % n for n in range(1, 10))
        + '</text:list-style>')
    content = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<office:document-content '
        'xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" '
        'xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0" '
        'xmlns:table="urn:oasis:names:tc:opendocument:xmlns:table:1.0" '
        'xmlns:style="urn:oasis:names:tc:opendocument:xmlns:style:1.0" '
        'xmlns:fo="urn:oasis:names:tc:opendocument:xmlns:xsl-fo-compatible:1.0" '
        'xmlns:draw="urn:oasis:names:tc:opendocument:xmlns:drawing:1.0" '
        'xmlns:svg="urn:oasis:names:tc:opendocument:xmlns:svg-compatible:1.0" '
        'xmlns:xlink="http://www.w3.org/1999/xlink" office:version="1.2">'
        '<office:automatic-styles>' + estilos_fijos
        + "".join(xml for _n, xml in estilos.values())
        + '</office:automatic-styles>'
        '<office:body><office:text>'
        '<text:sequence-decls>'
        '<text:sequence-decl text:display-outline-level="0" text:name="Illustration"/>'
        '<text:sequence-decl text:display-outline-level="0" text:name="Table"/>'
        '</text:sequence-decls>'
        + "".join(cuerpo) + '</office:text></office:body>'
        '</office:document-content>')
    manifest = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<manifest:manifest '
        'xmlns:manifest="urn:oasis:names:tc:opendocument:xmlns:manifest:1.0" '
        'manifest:version="1.2">'
        '<manifest:file-entry manifest:full-path="/" manifest:version="1.2" '
        'manifest:media-type="application/vnd.oasis.opendocument.text"/>'
        '<manifest:file-entry manifest:full-path="content.xml" '
        'manifest:media-type="text/xml"/>'
        + "".join('<manifest:file-entry manifest:full-path="%s" '
                  'manifest:media-type="%s"/>' % (n, mime)
                  for n, _d, mime in medios)
        + '</manifest:manifest>')
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(zipfile.ZipInfo("mimetype"),
                   "application/vnd.oasis.opendocument.text", zipfile.ZIP_STORED)
        z.writestr("META-INF/manifest.xml", manifest)
        z.writestr("content.xml", content)
        for nombre, datos, _mime in medios:
            z.writestr(nombre, datos)
    return buf.getvalue()


def _lista_odt(grupo, indice, nivel, run_odt, estilo_parrafo):
    tipo = grupo[indice].lista or "ul"
    estilo = "ListaNumero" if tipo == "ol" else "ListaVineta"
    partes = ['<text:list text:style-name="%s">' % estilo]
    i = indice
    while i < len(grupo):
        b = grupo[i]
        if b.nivel_lista < nivel:
            break
        if b.nivel_lista > nivel:
            sub, i = _lista_odt(grupo, i, b.nivel_lista, run_odt, estilo_parrafo)
            if partes[-1].endswith("</text:list-item>"):
                partes[-1] = partes[-1][:-len("</text:list-item>")] + sub \
                    + "</text:list-item>"
            else:
                partes.append("<text:list-item>%s</text:list-item>" % sub)
            continue
        if (b.lista or "ul") != tipo:
            break
        nombre_p = estilo_parrafo(b)
        attr_p = ' text:style-name="%s"' % nombre_p if nombre_p else ""
        contenido = "".join(run_odt(r) for r in b.runs)
        inicio = (' text:start-value="%d"' % b.numero
                  if tipo == "ol" and b.numero and
                  (i == indice or grupo[i - 1].numero != b.numero - 1) else "")
        partes.append("<text:list-item%s><text:p%s>%s</text:p></text:list-item>"
                      % (inicio, attr_p, contenido))
        i += 1
    partes.append("</text:list>")
    return "".join(partes), i


# ======================================================
# 6) Datos: CSV / XLSX / ODS
# ======================================================

def _filas_de(texto, html=None):
    """Filas tabulares: si el HTML trae tabla(s), ESA es la fuente (antes
    CSV/XLSX/ODS ignoraban la tabla visible y troceaban el texto). Si no,
    líneas del texto divididas por tabulador o « · »; «Etiqueta: valor» solo
    si la etiqueta es corta y sin espacios de frase (no partir prosa)."""
    if html and html.strip():
        tablas = [b for b in _bloques_de_html(html) if b.clase == "tabla"]
        if tablas:
            filas = []
            for ti, tabla in enumerate(tablas):
                if ti:
                    filas.append([])
                for fila in tabla.tabla:
                    filas.append([_celda_texto(c) for c in fila])
            return filas
    filas = []
    for linea in (texto or "").split("\n"):
        linea = linea.strip()
        if not linea:
            continue
        if "\t" in linea:
            filas.append([c.strip() for c in linea.split("\t")])
        elif " · " in linea:
            filas.append([c.strip() for c in linea.split(" · ")])
        elif ":" in linea:
            clave, valor = linea.split(":", 1)
            if 0 < len(clave) <= 40 and len(clave.split()) <= 4 and \
                    not clave.strip().endswith((".", "?", "!")):
                filas.append([clave.strip(), valor.strip()])
            else:
                filas.append([linea])
        else:
            filas.append([linea])
    return filas or [[texto or ""]]


def _celda_segura(valor):
    """Anti inyección de fórmulas al abrir en Excel/LibreOffice: una celda
    que empieza por = + @ (o - seguido de letra) se marca como texto."""
    v = "" if valor is None else str(valor)
    if re.match(r"^\s*[=+@]", v) or re.match(r"^\s*-[A-Za-z(]", v):
        return "'" + v
    return v


def _numero_de(valor):
    """Número inequívoco (1234, 1234.56, 1.234,56, -5, 15%) -> float o None.
    Lo ambiguo (fechas, códigos con ceros a la izquierda) queda como texto."""
    v = str(valor or "").strip()
    if not v or re.match(r"^-?0\d", v):
        return None
    if re.fullmatch(r"-?\d+", v):
        return float(v)
    if re.fullmatch(r"-?\d+\.\d+", v):
        return float(v)
    if re.fullmatch(r"-?\d{1,3}(\.\d{3})+(,\d+)?", v):
        return float(v.replace(".", "").replace(",", "."))
    if re.fullmatch(r"-?\d+,\d+", v):
        return float(v.replace(",", "."))
    return None


def exportar_csv(texto, html=None, titulo=None):
    import csv
    filas = _filas_de(texto, html)
    buf = io.StringIO()
    w = csv.writer(buf)
    if titulo:
        w.writerow([_limpiar_nombre(titulo)])
    for fila in filas:
        w.writerow([_celda_segura(c) for c in fila])
    return buf.getvalue().encode("utf-8-sig")


def _columna_letra(j):
    letras = ""
    j += 1
    while j:
        j, resto = divmod(j - 1, 26)
        letras = chr(65 + resto) + letras
    return letras


def exportar_xlsx(texto, html=None, titulo=None):
    """XLSX stdlib: referencias AA… correctas, números como números,
    cabecera en negrita, anchos de columna y fila de título solo si hay."""
    filas = _filas_de(texto, html)
    todas = ([[_limpiar_nombre(titulo)]] if titulo else []) + filas
    n_cols = max((len(f) for f in todas), default=1)
    anchos = []
    for j in range(n_cols):
        largo = max((len(str(f[j])) for f in todas if j < len(f)), default=8)
        anchos.append(min(42, max(10, largo + 2)))
    cols_xml = "".join(
        '<col min="%d" max="%d" width="%d" customWidth="1"/>'
        % (j + 1, j + 1, anchos[j]) for j in range(n_cols))
    hoja = []
    for i, fila in enumerate(todas, 1):
        celdas = []
        for j, v in enumerate(fila):
            ref = "%s%d" % (_columna_letra(j), i)
            estilo = ' s="1"' if i == 1 else ""
            numero = _numero_de(v) if i > 1 or not titulo else None
            if numero is not None:
                celdas.append('<c r="%s"%s><v>%s</v></c>'
                              % (ref, estilo, repr(numero)))
            else:
                celdas.append(
                    '<c r="%s" t="inlineStr"%s><is><t xml:space="preserve">'
                    '%s</t></is></c>'
                    % (ref, estilo, _escapar(_celda_segura(v))))
        hoja.append('<row r="%d">%s</row>' % (i, "".join(celdas)))
    sheet = ('<?xml version="1.0" encoding="UTF-8"?>'
             '<worksheet xmlns="http://schemas.openxmlformats.org/'
             'spreadsheetml/2006/main"><sheetViews><sheetView '
             'workbookViewId="0"><pane ySplit="1" topLeftCell="A2" '
             'activePane="bottomLeft" state="frozen"/></sheetView>'
             '</sheetViews><cols>%s</cols><sheetData>%s</sheetData>'
             '</worksheet>' % (cols_xml, "".join(hoja)))
    estilos = ('<?xml version="1.0" encoding="UTF-8"?>'
               '<styleSheet xmlns="http://schemas.openxmlformats.org/'
               'spreadsheetml/2006/main"><fonts count="2">'
               '<font><sz val="11"/><name val="Calibri"/></font>'
               '<font><b/><sz val="11"/><name val="Calibri"/></font></fonts>'
               '<fills count="2"><fill><patternFill patternType="none"/></fill>'
               '<fill><patternFill patternType="gray125"/></fill></fills>'
               '<borders count="1"><border/></borders>'
               '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" '
               'fillId="0" borderId="0"/></cellStyleXfs>'
               '<cellXfs count="2"><xf numFmtId="0" fontId="0" fillId="0" '
               'borderId="0" xfId="0"/><xf numFmtId="0" fontId="1" fillId="0" '
               'borderId="0" xfId="0" applyFont="1"/></cellXfs></styleSheet>')
    content_types = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
        '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
        '</Types>')
    rels = ('<?xml version="1.0" encoding="UTF-8"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>')
    workbook = ('<?xml version="1.0" encoding="UTF-8"?>'
                '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
                'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
                '<sheets><sheet name="Datos" sheetId="1" r:id="rId1"/></sheets></workbook>')
    wb_rels = ('<?xml version="1.0" encoding="UTF-8"?>'
               '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
               '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>'
               '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>')
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", content_types)
        z.writestr("_rels/.rels", rels)
        z.writestr("xl/workbook.xml", workbook)
        z.writestr("xl/_rels/workbook.xml.rels", wb_rels)
        z.writestr("xl/worksheets/sheet1.xml", sheet)
        z.writestr("xl/styles.xml", estilos)
    return buf.getvalue()


def exportar_ods(texto, html=None, titulo=None):
    """ODS stdlib: números como números y cabecera en negrita."""
    filas = _filas_de(texto, html)
    todas = ([[_limpiar_nombre(titulo)]] if titulo else []) + filas
    filas_xml = []
    for i, fila in enumerate(todas):
        celdas = []
        for v in fila:
            numero = _numero_de(v) if i > 0 or not titulo else None
            estilo = ' table:style-name="Cabecera"' if i == 0 else ""
            if numero is not None:
                celdas.append(
                    '<table:table-cell%s office:value-type="float" '
                    'office:value="%s"><text:p>%s</text:p></table:table-cell>'
                    % (estilo, repr(numero), _escapar(v)))
            else:
                celdas.append(
                    '<table:table-cell%s office:value-type="string">'
                    '<text:p>%s</text:p></table:table-cell>'
                    % (estilo, _escapar(_celda_segura(v))))
        filas_xml.append("<table:table-row>%s</table:table-row>"
                         % "".join(celdas))
    content = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<office:document-content '
        'xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" '
        'xmlns:table="urn:oasis:names:tc:opendocument:xmlns:table:1.0" '
        'xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0" '
        'xmlns:style="urn:oasis:names:tc:opendocument:xmlns:style:1.0" '
        'xmlns:fo="urn:oasis:names:tc:opendocument:xmlns:xsl-fo-compatible:1.0" '
        'office:version="1.2">'
        '<office:automatic-styles>'
        '<style:style style:name="Cabecera" style:family="table-cell">'
        '<style:text-properties fo:font-weight="bold"/></style:style>'
        '</office:automatic-styles>'
        '<office:body><office:spreadsheet>'
        '<table:table table:name="Datos">' + "".join(filas_xml) +
        '</table:table></office:spreadsheet></office:body>'
        '</office:document-content>')
    manifest = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<manifest:manifest '
        'xmlns:manifest="urn:oasis:names:tc:opendocument:xmlns:manifest:1.0" '
        'manifest:version="1.2">'
        '<manifest:file-entry manifest:full-path="/" manifest:version="1.2" '
        'manifest:media-type="application/vnd.oasis.opendocument.spreadsheet"/>'
        '<manifest:file-entry manifest:full-path="content.xml" '
        'manifest:media-type="text/xml"/></manifest:manifest>')
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(zipfile.ZipInfo("mimetype"),
                   "application/vnd.oasis.opendocument.spreadsheet",
                   zipfile.ZIP_STORED)
        z.writestr("META-INF/manifest.xml", manifest)
        z.writestr("content.xml", content)
    return buf.getvalue()


# ======================================================
# 7) PNG (tarjeta del informe, texto envuelto sin truncar líneas)
# ======================================================

def exportar_png(texto, html=None, titulo=None):
    """PNG del informe: título y líneas envueltas (antes cada línea se
    cortaba a 34/52 caracteres y las tablas desaparecían). Límite de
    píxeles declarado en la propia imagen si el documento es enorme."""
    from PIL import Image, ImageDraw, ImageFont
    bloques = _bloques_de_documento(texto, html)
    lineas = []
    for b in bloques:
        if b.clase == "tabla":
            for fila in b.tabla:
                lineas.append(" | ".join(_celda_texto(c) for c in fila))
        elif b.clase == "imagen":
            lineas.append("[imagen: %s]" % (b.imagen.get("alt") or ""))
        elif b.texto().strip():
            prefijo = ""
            if b.clase == "li":
                prefijo = "  " * b.nivel_lista + (
                    "%d. " % b.numero if b.lista == "ol" and b.numero else "• ")
            lineas.append(prefijo + b.texto().strip())
    if titulo and (not lineas or _limpiar_nombre(titulo) not in lineas[0]):
        lineas.insert(0, _limpiar_nombre(titulo))

    def fuente(tamano, negrita=False):
        rutas = ["/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf"
                 % ("-Bold" if negrita else ""),
                 "/usr/share/fonts/truetype/liberation/LiberationSans%s.ttf"
                 % ("-Bold" if negrita else "")]
        for ruta in rutas:
            try:
                return ImageFont.truetype(ruta, tamano)
            except Exception:
                continue
        return ImageFont.load_default()

    ancho = 1200
    margen = 48
    f_titulo, f_texto = fuente(40, True), fuente(28)
    # Envolver midiendo de verdad
    envueltas = []   # (texto, es_titulo)
    medidor = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    for i, linea in enumerate(lineas):
        f = f_titulo if i == 0 else f_texto
        actual = ""
        for palabra in linea.split():
            prueba = (actual + " " + palabra).strip()
            if medidor.textlength(prueba, font=f) <= ancho - 2 * margen \
                    or not actual:
                actual = prueba
            else:
                envueltas.append((actual, i == 0))
                actual = palabra
        if actual:
            envueltas.append((actual, i == 0))
    MAX_LINEAS = 220
    omitidas = max(0, len(envueltas) - MAX_LINEAS)
    envueltas = envueltas[:MAX_LINEAS]
    alto = margen * 2 + sum(56 if t else 42 for _l, t in envueltas) \
        + (44 if omitidas else 0)
    img = Image.new("RGB", (ancho, max(320, alto)), (250, 246, 233))
    d = ImageDraw.Draw(img)
    marron, gris = (62, 39, 35), (110, 85, 75)
    y = margen
    for linea, es_titulo in envueltas:
        d.text((margen, y), linea, font=f_titulo if es_titulo else f_texto,
               fill=marron)
        y += 56 if es_titulo else 42
        if es_titulo:
            d.line([(margen, y - 8), (ancho - margen, y - 8)],
                   fill=(224, 213, 195), width=2)
    if omitidas:
        d.text((margen, y), "… y %d líneas más (imagen recortada para no "
                            "agotar la memoria; el texto completo está en "
                            "los demás formatos)" % omitidas,
               font=f_texto, fill=gris)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


# ======================================================
# 8) PDF propio (anchos AFM reales, tablas partidas, enlaces, imagen)
# ======================================================

def exportar_pdf(texto, html=None, titulo=None):
    """PDF. Motor predeterminado: el escritor propio (stdlib), el de
    producción. WeasyPrint solo si se elige con LDS_PDF_MOTOR=weasyprint."""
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
        "".join("<p>%s</p>" % _escapar(l) for l in _parrafos_de_texto(texto or "")))
    documento = """<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8" />
<title>%s</title>
<style>
  @page { size: A4; margin: 2.2cm 2.5cm; @bottom-right {
      content: counter(page) " / " counter(pages); font-size: 9pt; color: #777; } }
  body { font-family: Georgia, 'Times New Roman', serif; font-size: 11.5pt;
         line-height: 1.55; color: #1c1c1c; }
  h1 { font-size: 19pt; margin: 0.4em 0 0.5em; }
  h2 { font-size: 16pt; margin: 0.5em 0 0.4em; }
  h3, h4, h5, h6 { font-size: 13pt; margin: 0.5em 0 0.3em; }
  p { margin: 0.35em 0; }
  ul, ol { margin: 0.35em 0 0.35em 1.4em; padding: 0; }
  table { border-collapse: collapse; width: 100%%; }
  th, td { border: 1px solid #999; padding: 4px 6px; }
  img { max-width: 100%%; }
</style></head><body>%s</body></html>""" % (_escapar(titulo or "Documento"), cuerpo)
    return weasyprint.HTML(string=documento).write_pdf()


# Anchos AFM de Helvetica (unidades/1000 em) para WinAnsi. Medir con la
# media (0,50 em) pegaba palabras («ambnegreta») y recortaba líneas.
_PDF_ANCHOS = {}
for _c, _w in zip(
        " !\"#$%&'()*+,-./0123456789:;<=>?@"
        "ABCDEFGHIJKLMNOPQRSTUVWXYZ[\\]^_`"
        "abcdefghijklmnopqrstuvwxyz{|}~",
        [278, 278, 355, 556, 556, 889, 667, 222, 333, 333, 389, 584, 278, 333,
         278, 278] + [556] * 10 +
        [278, 278, 584, 584, 584, 556, 1015, 667, 667, 722, 722, 667, 611,
         778, 722, 278, 500, 667, 556, 833, 722, 778, 667, 778, 722, 667, 611,
         722, 667, 944, 667, 667, 611, 278, 278, 278, 469, 556, 333, 556, 556,
         500, 556, 556, 278, 556, 556, 222, 222, 500, 222, 833, 556, 556, 556,
         556, 333, 500, 278, 556, 500, 722, 500, 500, 500, 334, 260, 334, 584]):
    _PDF_ANCHOS[_c] = _w
for _c, _w in {
        "¡": 333, "¢": 556, "£": 556, "¤": 556, "¥": 556, "¦": 260, "§": 556,
        "¨": 333, "©": 737, "ª": 370, "«": 556, "¬": 556, "®": 737, "¯": 333,
        "°": 400, "±": 584, "²": 333, "³": 333, "´": 333, "µ": 556, "¶": 537,
        "·": 278, "¸": 333, "¹": 333, "º": 365, "»": 556, "¼": 834, "½": 834,
        "¾": 834, "¿": 611, "À": 667, "Á": 667, "Â": 667, "Ã": 667, "Ä": 667,
        "Å": 667, "Æ": 1000, "Ç": 722, "È": 667, "É": 667, "Ê": 667, "Ë": 667,
        "Ì": 278, "Í": 278, "Î": 278, "Ï": 278, "Ð": 722, "Ñ": 722, "Ò": 778,
        "Ó": 778, "Ô": 778, "Õ": 778, "Ö": 778, "×": 584, "Ø": 778, "Ù": 722,
        "Ú": 722, "Û": 722, "Ü": 722, "Ý": 667, "Þ": 667, "ß": 611,
        "à": 556, "á": 556, "â": 556, "ã": 556, "ä": 556, "å": 556, "æ": 889,
        "ç": 500, "è": 556, "é": 556, "ê": 556, "ë": 556, "ì": 278, "í": 278,
        "î": 278, "ï": 278, "ð": 556, "ñ": 556, "ò": 556, "ó": 556, "ô": 556,
        "õ": 556, "ö": 556, "÷": 584, "ø": 611, "ù": 556, "ú": 556, "û": 556,
        "ü": 556, "ý": 500, "þ": 556, "ÿ": 500, "€": 556, "‚": 222, "ƒ": 556,
        "„": 333, "…": 1000, "†": 556, "‡": 556, "ˆ": 469, "‰": 889, "Š": 667,
        "‹": 333, "Œ": 1000, "Ž": 611, "‘": 222, "’": 222, "“": 333, "”": 333,
        "•": 350, "–": 556, "—": 1000, "˜": 333, "™": 1000, "š": 500,
        "›": 333, "œ": 944, "ž": 500, "Ÿ": 667}.items():
    _PDF_ANCHOS[_c] = _w

# Fuera de WinAnsi: transliteración explícita, nunca «?» silencioso en masa.
_PDF_TRANSLIT = {
    "→": "->", "←": "<-", "↔": "<->", "⇒": "=>", "✓": "[ok]", "✔": "[ok]",
    "✗": "[x]", "✘": "[x]", "★": "*", "☆": "*", "―": "—", "−": "-",
    "≤": "<=", "≥": ">=", "≠": "!=", "≈": "~", "∞": "inf", "α": "alfa ",
    "β": "beta ", "γ": "gamma ", "δ": "delta ", "ε": "epsilon", "θ": "theta",
    "λ": "lambda", "μ": "mu", "π": "pi", "σ": "sigma", "φ": "phi",
    "ω": "omega", "Α": "Alfa", "Β": "Beta", "Γ": "Gamma", "Δ": "Delta",
    "Θ": "Theta", "Λ": "Lambda", "Π": "Pi", "Σ": "Sigma", "Φ": "Phi",
    "Ω": "Omega", "’": "’", "‘": "‘", "\u00a0": " ", "\u200b": "",
    "\u00ad": "",
}


def _pdf_texto_seguro(t):
    salida = []
    for c in t or "":
        if c in _PDF_TRANSLIT:
            salida.append(_PDF_TRANSLIT[c])
        elif c == "\t":
            salida.append("    ")
        else:
            try:
                c.encode("cp1252")
                salida.append(c)
            except UnicodeEncodeError:
                salida.append("[emoji]" if ord(c) > 0xFFFF else "?")
    return "".join(salida)


def _pdf_ancho(texto, tamano, bold=False, mono=False):
    if mono:
        return len(texto) * tamano * 0.6
    factor = 1.04 if bold else 1.0
    return sum(_PDF_ANCHOS.get(c, 556) for c in texto) / 1000.0 * tamano * factor


def _pdf_escapar(t):
    return t.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _pdf_bytes_texto(t):
    return _pdf_escapar(_pdf_texto_seguro(t)).encode("cp1252", "replace") \
        .decode("latin-1")


_PDF_A4 = (595.28, 841.89)
_PDF_MARGEN = 56.7
_PDF_TAMANOS = {"h": {1: 19, 2: 15.5, 3: 13, 4: 12, 5: 11, 6: 10.5},
                "p": 10.5, "li": 10.5, "blockquote": 10.5, "pre": 9.5,
                "tabla": 9.5}
_PDF_INTERLINEADO = 1.35


def _pdf_palabras_bloque(bloque, tamano_base):
    """[(palabra, run, tamano)] con el tamaño propio de cada run."""
    palabras = []
    for r in bloque.runs:
        tamano = _tamano_pt(r.tamano, tamano_base) or tamano_base
        if r.vertical:
            tamano *= 0.75
        for palabra in re.split(r"(\s+)", _pdf_texto_seguro(r.texto)):
            if palabra and not palabra.isspace():
                palabras.append((palabra, r, tamano))
    return palabras


def _pdf_partir_palabra(palabra, run, tamano, ancho_max):
    """Palabra más ancha que la línea: se parte por caracteres (antes se
    salía de la página y se perdía)."""
    trozos, actual = [], ""
    for c in palabra:
        if actual and _pdf_ancho(actual + c, tamano, run.bold, run.codigo) > ancho_max:
            trozos.append(actual)
            actual = c
        else:
            actual += c
    if actual:
        trozos.append(actual)
    return [(t, run, tamano) for t in trozos]


def _pdf_lineas(bloque, ancho_util, tamano_base):
    """Líneas de palabras que caben, con ancho real. [(palabras, ancho)]"""
    palabras = []
    for palabra, run, tamano in _pdf_palabras_bloque(bloque, tamano_base):
        if _pdf_ancho(palabra, tamano, run.bold, run.codigo) > ancho_util:
            palabras.extend(_pdf_partir_palabra(palabra, run, tamano, ancho_util))
        else:
            palabras.append((palabra, run, tamano))
    lineas, actual, ancho_actual = [], [], 0.0
    for palabra, run, tamano in palabras:
        w = _pdf_ancho(palabra, tamano, run.bold, run.codigo)
        espacio = _pdf_ancho(" ", tamano, run.bold, run.codigo) if actual else 0
        if actual and (palabra[0] in ",.;:!?%)»”’" or
                       actual[-1][0][-1] in "«(“¿¡"):
            espacio = 0
        if actual and ancho_actual + espacio + w > ancho_util:
            lineas.append((actual, ancho_actual))
            actual, ancho_actual, espacio = [], 0.0, 0
        actual.append((palabra, run, tamano, w, espacio))
        ancho_actual += espacio + w
    if actual:
        lineas.append((actual, ancho_actual))
    return lineas


def _pdf_minimo(texto, html=None, titulo=None):
    bloques = _bloques_de_documento(texto, html)
    ancho_pag, alto_pag = _PDF_A4
    margen = _PDF_MARGEN
    ancho_util = ancho_pag - 2 * margen
    titulo = _limpiar_nombre(titulo or "")

    # ── Layout: páginas de operaciones ──
    paginas = [[]]
    y = [alto_pag - margen]

    def nueva_pagina():
        paginas.append([])
        y[0] = alto_pag - margen

    def asegurar(alto_necesario):
        if y[0] - alto_necesario < margen + 18:   # sitio para el pie
            nueva_pagina()

    def dibujar_linea(linea, ancho_linea, x0, tamano_base, align,
                      es_ultima=False):
        alto_linea = tamano_base * _PDF_INTERLINEADO
        asegurar(alto_linea)
        x = x0
        extra = 0.0
        if align == "center":
            x = x0 + max(0, (ancho_util - (x0 - margen) - ancho_linea) / 2)
        elif align == "right":
            x = margen + ancho_util - ancho_linea
        elif align == "justify" and not es_ultima and len(linea) > 1:
            extra = max(0.0, (margen + ancho_util - x0 - ancho_linea)
                        / (len(linea) - 1))
        cursor = x
        for palabra, run, tamano, w, espacio in linea:
            cursor += espacio + (extra if espacio else 0)
            desfase = (tamano * 0.35 if run.vertical == "sup" else
                       -tamano * 0.15 if run.vertical == "sub" else 0)
            paginas[-1].append(("texto", palabra, run, tamano, cursor,
                                y[0] + desfase))
            if run.underline:
                paginas[-1].append(("linea", cursor, y[0] - 2,
                                    cursor + w, y[0] - 2, run.color))
            if run.strike:
                paginas[-1].append(("linea", cursor, y[0] + tamano * 0.3,
                                    cursor + w, y[0] + tamano * 0.3, run.color))
            if run.enlace and run.enlace.startswith(
                    ("http://", "https://", "mailto:")):
                paginas[-1].append(("enlace", run.enlace, cursor, y[0] - 2,
                                    cursor + w, y[0] + tamano))
            cursor += w
        y[0] -= alto_linea

    def dibujar_bloque(b):
        if b.clase == "hr":
            asegurar(20)
            y[0] -= 8
            paginas[-1].append(("linea", margen, y[0], margen + ancho_util,
                                y[0], None))
            y[0] -= 12
            return
        if b.clase == "imagen":
            datos = _imagen_bytes(b.imagen.get("src"))
            jpeg = None
            if datos:
                try:
                    from PIL import Image
                    with Image.open(io.BytesIO(datos[0])) as im:
                        im = im.convert("RGB")
                        ancho_px, alto_px = im.size
                        buf = io.BytesIO()
                        im.save(buf, format="JPEG", quality=88)
                        jpeg = buf.getvalue()
                except Exception:
                    jpeg = None
            if jpeg:
                ancho_img = min(ancho_util, max(80.0, ancho_px * 0.55))
                alto_img = ancho_img * alto_px / max(1, ancho_px)
                alto_max = alto_pag - 2 * margen - 24
                if alto_img > alto_max:
                    alto_img = alto_max
                    ancho_img = alto_img * ancho_px / max(1, alto_px)
                asegurar(alto_img + 8)
                x = margen + (ancho_util - ancho_img) / 2
                paginas[-1].append(("imagen", jpeg, ancho_px, alto_px,
                                    x, y[0] - alto_img, ancho_img, alto_img))
                y[0] -= alto_img + 18
            else:
                alt = b.imagen.get("alt") or ""
                falso = _Bloque()
                falso.runs = [_Run("[imagen: %s]" % alt if alt else "[imagen]")]
                dibujar_bloque(falso)
            return
        if b.clase == "tabla":
            dibujar_tabla(b)
            return
        tamano_base = (_PDF_TAMANOS["h"].get(b.nivel, 10.5) if b.clase == "h"
                       else _PDF_TAMANOS.get(b.clase, 10.5))
        sangria = 0.0
        if b.clase == "li":
            sangria = 18 + 18 * b.nivel_lista
        elif b.clase == "blockquote":
            sangria = 28
        if b.clase == "h":
            y[0] -= 8
            asegurar(tamano_base * _PDF_INTERLINEADO * 2)
        if b.clase == "pre":
            for linea_txt in b.texto().strip("\n").split("\n"):
                # Pre: se conserva el espaciado, partiendo si no cabe
                resto = _pdf_texto_seguro(linea_txt) or " "
                while resto:
                    max_chars = max(8, int(ancho_util / (tamano_base * 0.6)))
                    trozo, resto = resto[:max_chars], resto[max_chars:]
                    run = _Run(trozo, codigo=True)
                    w = _pdf_ancho(trozo, tamano_base, mono=True)
                    dibujar_linea([(trozo, run, tamano_base, w, 0)], w,
                                  margen, tamano_base, "left", True)
            y[0] -= 6
            return
        if not b.texto().strip():
            return
        marcador = None
        if b.clase == "li":
            marcador = ("%d." % b.numero) if b.lista == "ol" and b.numero \
                else "•"
        lineas = _pdf_lineas(b, ancho_util - sangria, tamano_base)
        for idx, (linea, ancho_linea) in enumerate(lineas):
            if marcador and idx == 0:
                asegurar(tamano_base * _PDF_INTERLINEADO)
                run_m = _Run(marcador)
                paginas[-1].append(("texto", marcador, run_m, tamano_base,
                                    margen + sangria - 16, y[0]))
            dibujar_linea(linea, ancho_linea, margen + sangria, tamano_base,
                          b.align, es_ultima=(idx == len(lineas) - 1))
        y[0] -= 7 if b.clase == "h" else 5

    def dibujar_tabla(b):
        filas = b.tabla
        n_cols = max(len(f) for f in filas)
        tamano = _PDF_TAMANOS["tabla"]
        # Anchos proporcionales a la raíz del contenido (ni aplastar ni dar
        # toda la página a una celda larga)
        pesos = []
        for c in range(n_cols):
            largo = max((len(_celda_texto(f[c])) for f in filas if c < len(f)),
                        default=4)
            pesos.append(max(3.0, min(30.0, largo ** 0.5 * 3)))
        total = sum(pesos)
        anchos = [ancho_util * p / total for p in pesos]
        xs = [margen]
        for a in anchos:
            xs.append(xs[-1] + a)

        def lineas_celda(celda, ancho_celda, cabecera):
            falso = _Bloque()
            falso.runs = celda
            if not falso.texto().strip():
                return [([], 0)]
            return _pdf_lineas(falso, ancho_celda - 8, tamano)

        def dibujar_fila(fila, cabecera):
            celdas_lineas = [lineas_celda(fila[j] if j < len(fila) else [],
                                          anchos[j], cabecera)
                             for j in range(n_cols)]
            n_lineas = max(len(l) for l in celdas_lineas)
            alto_fila = n_lineas * tamano * _PDF_INTERLINEADO + 6
            if y[0] - alto_fila < margen + 18:
                nueva_pagina()
                if not cabecera and filas:
                    dibujar_fila(filas[0], True)   # repetir cabecera
            y_top = y[0]
            for j, lineas in enumerate(celdas_lineas):
                cy = y_top - 4 - tamano
                for linea, _ancho_l in lineas:
                    cursor = xs[j] + 4
                    for palabra, run, tam, w, espacio in linea:
                        cursor += espacio
                        run2 = _Run(palabra, run.bold or cabecera, run.italic,
                                    run.underline, run.strike, run.fuente,
                                    run.tamano, run.color, run.enlace,
                                    run.vertical, run.codigo)
                        paginas[-1].append(("texto", palabra, run2, tam,
                                            cursor, cy))
                        cursor += w
                    cy -= tamano * _PDF_INTERLINEADO
            y[0] = y_top - alto_fila
            paginas[-1].append(("linea", xs[0], y[0], xs[-1], y[0], None))
            paginas[-1].append(("linea", xs[0], y_top, xs[-1], y_top, None))
            for x in xs:
                paginas[-1].append(("linea", x, y[0], x, y_top, None))

        y[0] -= 4
        for i, fila in enumerate(filas):
            dibujar_fila(fila, i == 0)
        y[0] -= 18

    if titulo:
        falso = _Bloque("h", 1)
        falso.runs = [_Run(titulo, bold=True)]
        for linea, ancho_linea in _pdf_lineas(falso, ancho_util, 19):
            dibujar_linea(linea, ancho_linea, margen, 19, "left", True)
        y[0] -= 10
    for bloque in bloques:
        dibujar_bloque(bloque)
    paginas = [p for p in paginas if p] or [[]]

    # ── Serialización ──
    objetos = {}
    siguiente = [7]

    def nuevo_objeto(cuerpo):
        num = siguiente[0]
        siguiente[0] += 1
        objetos[num] = cuerpo
        return num

    referencias = []
    total_paginas = len(paginas)
    for indice_pag, ops in enumerate(paginas):
        trozos = []
        anotaciones = []
        xobjects = {}
        for op in ops:
            if op[0] == "texto":
                _t, palabra, run, tamano, x, yy = op
                if run.codigo:
                    fuente = "/F5"
                elif run.bold and run.italic:
                    fuente = "/F4"
                elif run.bold:
                    fuente = "/F2"
                elif run.italic:
                    fuente = "/F3"
                else:
                    fuente = "/F1"
                color = run.color or ("1a4c8b" if run.enlace else None)
                if color:
                    r_, g_, b_ = (int(color[i:i + 2], 16) / 255
                                  for i in (0, 2, 4))
                    trozos.append("%.3f %.3f %.3f rg" % (r_, g_, b_))
                else:
                    trozos.append("0 0 0 rg")
                trozos.append("BT %s %.2f Tf 1 0 0 1 %.2f %.2f Tm (%s) Tj ET"
                              % (fuente, tamano, x, yy,
                                 _pdf_bytes_texto(palabra)))
            elif op[0] == "linea":
                _t, x1, y1, x2, y2, color = op
                if color:
                    r_, g_, b_ = (int(color[i:i + 2], 16) / 255
                                  for i in (0, 2, 4))
                    trozos.append("%.3f %.3f %.3f RG" % (r_, g_, b_))
                else:
                    trozos.append("0.4 0.4 0.4 RG")
                trozos.append("0.6 w %.2f %.2f m %.2f %.2f l S"
                              % (x1, y1, x2, y2))
            elif op[0] == "enlace":
                _t, url, x1, y1, x2, y2 = op
                anotaciones.append(
                    '<< /Type /Annot /Subtype /Link /Rect [%.2f %.2f %.2f %.2f] '
                    '/Border [0 0 0] /A << /S /URI /URI (%s) >> >>'
                    % (x1, y1, x2, y2, _pdf_escapar(url)))
            elif op[0] == "imagen":
                _t, jpeg, ancho_px, alto_px, x, yy, ancho_img, alto_img = op
                nombre = "Im%d" % (len(xobjects) + 1)
                num_img = nuevo_objeto(
                    ("<< /Type /XObject /Subtype /Image /Width %d /Height %d "
                     "/ColorSpace /DeviceRGB /BitsPerComponent 8 "
                     "/Filter /DCTDecode /Length %d >>\nstream\n"
                     % (ancho_px, alto_px, len(jpeg))).encode("latin-1")
                    + jpeg + b"\nendstream")
                xobjects[nombre] = num_img
                trozos.append("q %.2f 0 0 %.2f %.2f %.2f cm /%s Do Q"
                              % (ancho_img, alto_img, x, yy, nombre))
        # Pie con número de página
        pie = "%d / %d" % (indice_pag + 1, total_paginas)
        ancho_pie = _pdf_ancho(pie, 9)
        trozos.append("0.45 0.45 0.45 rg BT /F1 9 Tf 1 0 0 1 %.2f %.2f Tm "
                      "(%s) Tj ET" % (ancho_pag - margen - ancho_pie,
                                      margen - 24, pie))
        stream = "\n".join(trozos)
        num_stream = nuevo_objeto(
            "<< /Length %d >>\nstream\n%s\nendstream"
            % (len(stream.encode("latin-1")), stream))
        xobj_txt = ""
        if xobjects:
            xobj_txt = " /XObject << %s >>" % " ".join(
                "/%s %d 0 R" % (n, num) for n, num in xobjects.items())
        anot_txt = ""
        if anotaciones:
            nums = [nuevo_objeto(a) for a in anotaciones]
            anot_txt = " /Annots [%s]" % " ".join("%d 0 R" % n for n in nums)
        num_pagina = nuevo_objeto(("PAGINA", num_stream, xobj_txt, anot_txt))
        referencias.append(num_pagina)

    num_fuente_mono = nuevo_objeto(
        "<< /Type /Font /Subtype /Type1 /BaseFont /Courier "
        "/Encoding /WinAnsiEncoding >>")
    # Corregir la referencia a Courier en cada página
    for num in referencias:
        _marca, num_stream, xobj_txt, anot_txt = objetos[num]
        objetos[num] = (
            "<< /Type /Page /Parent 2 0 R /Resources << "
            "/Font << /F1 3 0 R /F2 4 0 R /F3 5 0 R /F4 6 0 R /F5 %d 0 R >>"
            "%s >> /MediaBox [0 0 %.2f %.2f] /Contents %d 0 R%s >>"
            % (num_fuente_mono, xobj_txt, ancho_pag, alto_pag,
               num_stream, anot_txt))
    objetos[1] = "<< /Type /Catalog /Pages 2 0 R >>"
    objetos[2] = ("<< /Type /Pages /Kids [%s] /Count %d >>"
                  % (" ".join("%d 0 R" % n for n in referencias),
                     len(referencias)))
    objetos[3] = ("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica "
                  "/Encoding /WinAnsiEncoding >>")
    objetos[4] = ("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold "
                  "/Encoding /WinAnsiEncoding >>")
    objetos[5] = ("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Oblique "
                  "/Encoding /WinAnsiEncoding >>")
    objetos[6] = ("<< /Type /Font /Subtype /Type1 /BaseFont "
                  "/Helvetica-BoldOblique /Encoding /WinAnsiEncoding >>")
    titulo_hex = (b"\xfe\xff" + (titulo or "Documento")
                  .encode("utf-16-be")).hex()
    num_info = nuevo_objeto(
        "<< /Title <%s> /Creator (LibraryDS) /Producer (LibraryDS) >>"
        % titulo_hex)

    salida = io.BytesIO()
    desplazamientos = {}
    salida.write(b"%PDF-1.4\n%\xc7\xec\x8f\xa2\n")
    for num in sorted(objetos):
        desplazamientos[num] = salida.tell()
        cuerpo = objetos[num]
        if isinstance(cuerpo, str):
            cuerpo = cuerpo.encode("latin-1")
        salida.write(("%d 0 obj\n" % num).encode("ascii"))
        salida.write(cuerpo)
        salida.write(b"\nendobj\n")
    xref_pos = salida.tell()
    total = max(objetos) + 1
    salida.write(("xref\n0 %d\n" % total).encode("ascii"))
    salida.write(b"0000000000 65535 f \n")
    for i in range(1, total):
        pos = desplazamientos.get(i)
        salida.write(("%010d 00000 n \n" % pos).encode("ascii")
                     if pos is not None else b"0000000000 65535 f \n")
    salida.write(("trailer\n<< /Size %d /Root 1 0 R /Info %d 0 R >>\n"
                  "startxref\n%d\n%%%%EOF\n" % (total, num_info, xref_pos))
                 .encode("ascii"))
    return salida.getvalue()


# ======================================================
# Punto de entrada
# ======================================================

_MIMES = {
    "txt": ("text/plain", "txt"),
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

_EXPORTADORES = {
    "txt": exportar_txt, "rtf": exportar_rtf, "docx": exportar_docx,
    "odt": exportar_odt, "html": exportar_html, "csv": exportar_csv,
    "xlsx": exportar_xlsx, "ods": exportar_ods, "png": exportar_png,
    "pdf": exportar_pdf,
}


def _limpiar_control(texto):
    if not texto:
        return texto
    return re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", texto)


def exportar(formato, texto, html=None, titulo=None):
    """Devuelve (bytes, mime, extension) para el formato pedido."""
    formato = (formato or "").lower().lstrip(".")
    if formato not in _MIMES:
        raise ValueError(
            "Formato no soportado: %s. Usa txt, rtf, docx, odt, html, csv, "
            "xlsx, ods, png o pdf." % formato)
    texto = _limpiar_control(texto or "")
    html = _limpiar_control(html or "")
    if not texto.strip() and not html.strip():
        raise ValueError("No hay contenido que exportar")
    datos = _EXPORTADORES[formato](texto, html, titulo)
    mime, extension = _MIMES[formato]
    return datos, mime, extension
