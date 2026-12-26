#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Maquetar documentos: del fichero original a HTML CON su formato (v3.26.0).

Objetivo honesto: que la vista «Original» muestre el documento **como es** —con
sus fuentes, tamaños, colores, sangrías, alineaciones, tablas, imágenes y
saltos de página—, no una aproximación en texto plano.

Camino elegido, y por qué:

* **Sin dependencias nuevas y sin instalar nada en el servidor** (regla de la
  casa). Los formatos objetivo (ODT, ODP, PPTX, XLSX, ODS) ya se leen con la
  biblioteca estándar en `formatos_texto.py` / `hojas.py`; aquí se REUTILIZA
  ese recorrido y se emite HTML con el estilo del documento.
* El trabajo se hace una vez por documento y se cachea mientras vive la sesión:
  cuesta como leer el fichero, que ya se lee.
* El mismo HTML sirve para **exportar** (el navegador lo imprime a PDF con su
  propia maquetación), así que no hay dos caminos que se desincronicen.

Qué se respeta hoy (ODT y ODP):

* estilo de párrafo y de carácter: familia, tamaño, peso, cursiva, color,
  subrayado, tachado, fondo, versalitas;
* alineación, sangrías, sangría de primera línea, interlineado y espacio
  antes/después;
* encabezados con su nivel de esquema (h1…h6);
* tablas: anchos de columna, bordes, fondo de celda y alineación;
* imágenes incrustadas (se leen del ZIP y van como data URL);
* saltos de página (`<text:page-break/>`, `soft-page-break`,
  `style:page-break-before/after`);
* tamaño de página y márgenes, para que el HTML se comporte como el papel.

Límites declarados (no se finge lo que no hay): las listas se pintan como listas
normales (ODF guarda el tipo de viñeta en estilos numerados), las notas al pie y
al final se omiten, y los formatos sin convertidor se anuncian como tales en la
interfaz en lugar de salir a medias.
"""

import base64
import io
import re
import zipfile
import xml.etree.ElementTree as ET

# Las entidades se construyen con chr(38) a propósito: este fichero se escribe y
# se lee con herramientas distintas y así el escapado no depende de ninguna.
_AMP = chr(38)


def _amp(*partes):
    return _AMP.join(partes)


def escape_html(texto):
    """Escapa texto para HTML (no para atributos con comillas dobles)."""
    return (
        str(texto if texto is not None else "")
        .replace(_AMP, _amp("", "amp;"))
        .replace("<", _amp("", "lt;"))
        .replace(">", _amp("", "gt;"))
    )


def escape_attr(texto):
    return escape_html(texto).replace('"', _amp("", "quot;"))


# ── recorrido de XML por nombre local ───────────────────────────────────────
def _local(tag):
    if not isinstance(tag, str):
        return ""
    return tag.rsplit("}", 1)[-1].lower()


def _l(raiz, nombre):
    if raiz is None:
        return []
    return [el for el in raiz.iter() if _local(el.tag) == nombre]


def _uno(raiz, nombre):
    encontrados = _l(raiz, nombre)
    return encontrados[0] if encontrados else None


def _attr(el, nombre, por_defecto=""):
    """Atributo por nombre local: los ficheros reales cambian de prefijo."""
    if el is None:
        return por_defecto
    quiero = nombre.lower()
    for k, v in el.attrib.items():
        if _local(k) == quiero and v not in (None, ""):
            return v
    return por_defecto


def _medida_a_css(valor):
    """«1.5cm» / «12.5pt» / «0.75in» → unidad CSS admitida (si no, ‘’)."""
    if not valor:
        return ""
    m = re.match(r"^(-?[\d.]+)\s*(cm|mm|in|pt|px|pc|%)?$", str(valor).strip())
    if not m:
        return ""
    numero, unidad = m.group(1), m.group(2) or "px"
    return "%.4g%s" % (float(numero), unidad)


def _color_seguro(valor):
    """Solo #rgb/#rrggbb/#rrggbbaa o nombre CSS simple.

    Forense 2026-12-23: un color de documento como
    «red} body{display:none» se inyectaba tal cual en el <style> servido
    en el mismo origen. El documento es dato, nunca CSS ejecutable."""
    v=str(valor or '').strip().lower()
    if re.fullmatch(r'#(?:[0-9a-f]{3}|[0-9a-f]{6}|[0-9a-f]{8})', v):
        return v
    if re.fullmatch(r'[a-z]{3,20}', v) and v not in ('auto','transparent','inherit','initial','unset'):
        return v
    return ''

def _href_seguro(href):
    h=str(href or '').strip()
    if h.startswith('#'):
        return h
    if re.match(r'(?i)^(https?|mailto):', h):
        return h
    return '#'

# ── estilos ODF → CSS ───────────────────────────────────────────────────────
_PROPS_TEXTO = (
    "font-family",
    "font-size",
    "font-weight",
    "font-style",
    "color",
    "background-color",
    "text-underline-style",
    "text-line-through-style",
    "text-transform",
    "text-position",
    "letter-spacing",
)


def _propiedades_texto(el):
    if el is None:
        return {}
    css = {}
    fam = _attr(el, "font-family")
    if fam:
        fam = fam.replace("'", "").replace('"', "").split(",")[0].strip()
        # Sin ; { } ( ) ni url(): la familia es un nombre, no CSS libre.
        if fam and re.fullmatch(r"[\w .\-]{1,60}", fam, flags=re.UNICODE):
            css["font-family"] = fam
    for odf in ("font-size",):
        v = _medida_a_css(_attr(el, odf))
        if v:
            css[odf] = v
    peso = str(_attr(el, "font-weight") or '').strip().lower()
    if peso in ("bold", "bolder", "lighter") or re.fullmatch(r'[1-9]00', peso):
        css["font-weight"] = peso
    estilo = _attr(el, "font-style")
    if estilo in ("italic", "oblique"):
        css["font-style"] = estilo
    color = _color_seguro(_attr(el, "color"))
    if color:
        css["color"] = color
    fondo = _color_seguro(_attr(el, "background-color"))
    if fondo:
        css["background-color"] = fondo
    decoracion = []
    if _attr(el, "text-underline-style") not in ("", "none"):
        decoracion.append("underline")
    if _attr(el, "text-line-through-style") not in ("", "none"):
        decoracion.append("line-through")
    if decoracion:
        css["text-decoration"] = " ".join(decoracion)
    mayus = _attr(el, "text-transform")
    if mayus in ("uppercase", "lowercase", "capitalize"):
        css["text-transform"] = mayus
    pos = _attr(el, "text-position")
    if pos and "%" in pos:
        try:
            pct = float(pos.split("%")[0].replace(" ", ""))
            if pct:
                css["vertical-align"] = "super" if pct > 0 else "sub"
        except ValueError:
            pass
    esp = _attr(el, "letter-spacing")
    v = _medida_a_css(esp)
    if v:
        css["letter-spacing"] = v
    return css


def _propiedades_parrafo(el):
    if el is None:
        return {}
    css = {}
    alin = str(_attr(el, "text-align") or '').strip().lower()
    alin = {"start": "left", "end": "right"}.get(alin, alin)
    if alin in ("left", "right", "center", "justify"):
        css["text-align"] = alin
    for odf in (
        "margin-left",
        "margin-right",
        "margin-top",
        "margin-bottom",
        "text-indent",
    ):
        v = _medida_a_css(_attr(el, odf))
        if v:
            css[odf] = v
    ent = _attr(el, "line-height")
    if ent:
        if ent.endswith("%"):
            try:
                css["line-height"] = "%.4g" % (float(ent.rstrip("%")) / 100.0)
            except ValueError:
                pass
        else:
            v = _medida_a_css(ent)
            if v:
                css["line-height"] = v
    if _attr(el, "break-before") in ("page", "any"):
        css["break-before"] = "page"
    if _attr(el, "break-after") in ("page", "any"):
        css["break-after"] = "page"
    if _attr(el, "keep-together", "false") == "true":
        css["break-inside"] = "avoid"
    if _attr(el, "text-align-last") == "justify":
        css["text-align"] = "justify"
    fondo = _color_seguro(_attr(el, "background-color"))
    if fondo:
        css["background-color"] = fondo
    for odf in ("padding", "padding-left", "padding-right", "padding-top", "padding-bottom"):
        v = _medida_a_css(_attr(el, odf))
        if v:
            css[odf] = v
    return css


_ORDEN_CSS = (
    "font-family", "font-size", "font-weight", "font-style", "color",
    "background-color", "text-decoration", "vertical-align",
    "text-transform", "letter-spacing", "text-align", "text-indent",
    "margin-left", "margin-right", "margin-top", "margin-bottom",
    "line-height", "break-before", "break-after", "break-inside", "width",
    "min-height", "padding-top", "padding-bottom", "padding-left",
    "padding-right", "padding", "border", "float"
)


def _css_a_texto(css):
    return "; ".join("%s: %s" % (k, css[k]) for k in _ORDEN_CSS if css.get(k))


def _estilos_de(raiz):
    """{nombre de estilo: css} a partir de una hoja de estilos o de contenido.

    Resuelve parent-style-name (con guarda de ciclos): sin eso, un estilo
    hijo perdía tamaño/color del padre (medido en la auditoría). También
    registra si un list-style es numerado para pintar <ol> cuando toca."""
    estilos = {}
    padres = {}
    if raiz is None:
        return estilos
    for st in _l(raiz, "list-style"):
        nombre = _attr(st, "name")
        if not nombre:
            continue
        numerada = any(_local(h.tag) == "list-level-style-number" for h in st.iter())
        estilos[nombre] = {"_lista_numerada": "1"} if numerada else {}
    for st in _l(raiz, "style"):
        nombre = _attr(st, "name")
        if not nombre:
            continue
        padre = _attr(st, "parent-style-name")
        if padre:
            padres[nombre] = padre
        css = {}
        for hijo in st:
            nom = _local(hijo.tag)
            if nom == "text-properties":
                css.update(_propiedades_texto(hijo))
            elif nom == "paragraph-properties":
                css.update(_propiedades_parrafo(hijo))
            elif nom == "table-properties":
                v = _medida_a_css(_attr(hijo, "width"))
                if v:
                    css["width"] = v
            elif nom == "table-column-properties":
                v = _medida_a_css(_attr(hijo, "column-width"))
                if v:
                    css["width"] = v
            elif nom == "table-cell-properties":
                if _attr(hijo, "border") not in ("", "none"):
                    css["border"] = "0.5pt solid #888"
                fo = _color_seguro(_attr(hijo, "background-color"))
                if fo:
                    css["background-color"] = fo
                css.update(_propiedades_texto(hijo))
        # herencia: los automáticos completan a los nombrados
        previo = estilos.get(nombre, {})
        previo.update(css)
        estilos[nombre] = previo
    # parent-style-name: el hijo hereda lo que no redefine.
    def resuelve(nombre, vistos):
        if nombre in vistos or nombre not in padres:
            return dict(estilos.get(nombre, {}))
        vistos = vistos | {nombre}
        base = resuelve(padres[nombre], vistos)
        base.update(estilos.get(nombre, {}))
        return base
    for nombre in list(padres):
        estilos[nombre] = resuelve(nombre, set())
    return estilos


def _pagina_de(layout):
    if layout is None:
        return {}
    # Las medidas viven en el hijo style:page-layout-properties, no en el
    # propio page-layout (así lo escriben LibreOffice y Word).
    props = None
    for hijo in layout:
        if _local(hijo.tag) == "page-layout-properties":
            props = hijo
            break
    if props is None:
        props = layout
    layout = props
    css = {}
    v = _medida_a_css(_attr(layout, "page-width"))
    if v:
        css["width"] = v
    v = _medida_a_css(_attr(layout, "page-height"))
    if v:
        css["min-height"] = v
    for odf, ccs in (
        ("margin-top", "padding-top"),
        ("margin-bottom", "padding-bottom"),
        ("margin-left", "padding-left"),
        ("margin-right", "padding-right"),
    ):
        v = _medida_a_css(_attr(layout, odf))
        if v:
            css[ccs] = v
    fondo = _color_seguro(_attr(layout, "background-color"))
    if fondo:
        css["background-color"] = fondo
    return css


class _Maquetador:
    """Recorre el cuerpo de un documento ODF y escribe HTML con su estilo."""

    def __init__(self, z, estilos):
        self.z = z
        self.estilos = estilos  # nombre de estilo → css
        self.por_firma = {}  # css firmado → nombre de clase
        self.hoja_css = {}  # nombre de clase → css firmado
        self.imagenes = []

    # ── clases CSS (una por combinación de propiedades) ──
    def _clase(self, css):
        if not css:
            return ""
        firma = _css_a_texto(css)
        if not firma:
            return ""
        if firma not in self.por_firma:
            nombre = "k%d" % (len(self.por_firma) + 1)
            self.por_firma[firma] = nombre
            self.hoja_css[nombre] = firma
        return self.por_firma[firma]

    # ── imágenes dentro del ZIP ──
    def _img_data_url(self, ruta):
        ruta = (ruta or "").lstrip("./")
        if not ruta:
            return ""
        para_intentar = [ruta, "Pictures/" + ruta, ruta.replace("Thumbnails/", "")]
        for intento in para_intentar:
            try:
                info = self.z.getinfo(intento)
                if info.file_size > 12 * 1024 * 1024:
                    continue
                with self.z.open(intento) as f:
                    datos = f.read(12 * 1024 * 1024 + 1)
                if len(datos) > 12 * 1024 * 1024:
                    continue
            except Exception:
                continue
            ext = intento.rsplit(".", 1)[-1].lower()
            mime = {
                "png": "image/png",
                "jpg": "image/jpeg",
                "jpeg": "image/jpeg",
                "gif": "image/gif",
                "svg": "image/svg+xml",
                "bmp": "image/bmp",
                "tif": "image/tiff",
                "tiff": "image/tiff",
                "webp": "image/webp",
            }.get(ext, "image/png")
            self.imagenes.append(intento)
            return "data:%s;base64,%s" % (mime, base64.b64encode(datos).decode("ascii"))
        return ""

    def _estilo_de(self, nombre):
        return dict(self.estilos.get(nombre) or {})

    # ── recorrido ──
    def texto_de_hijos(self, el, css_actual):
        salida = []
        if el.text:
            salida.append(escape_html(el.text))
        for hijo in el:
            nom = _local(hijo.tag)
            if nom == "span":
                css = dict(css_actual)
                css.update(self._estilo_de(_attr(hijo, "style-name")))
                cls = self._clase(css)
                apertura = ('<span class="%s">' % cls) if cls else "<span>"
                salida.append(apertura + self.texto_de_hijos(hijo, css) + "</span>")
            elif nom == "s":
                try:
                    n = int(_attr(hijo, "c", "1") or 1)
                except ValueError:
                    n = 1
                salida.append(" " * max(1, min(n, 50)))
            elif nom in ("tab",):
                salida.append("&#9;")
            elif nom == "line-break":
                salida.append("<br>")
            elif nom == "soft-page-break":
                salida.append('<div class="doc-salto"></div>')
            elif nom == "a":
                css = dict(css_actual)
                css.setdefault("text-decoration", "underline")
                css.setdefault("color", "#1a4c8b")
                cls = self._clase(css)
                href = _href_seguro(_attr(hijo, "href"))
                salida.append(
                    '<a class="%s" href="%s" target="_blank" rel="noopener">%s</a>'
                    % (cls, escape_attr(href), self.texto_de_hijos(hijo, css))
                )
            elif nom == "note":
                cuerpo = _uno(hijo, "note-body")
                if cuerpo is not None:
                    nota = self.texto_de_hijos(cuerpo, css_actual).strip()
                    if nota:
                        salida.append(' <span class="doc-nota">[Nota: %s]</span>' % nota)
            elif nom in ("custom-shape", "shape", "g", "group"):
                salida.append(self.forma_html(hijo))
            elif nom in (
                "note-citation",
                "note-body",
                "bookmark",
                "bookmark-start",
                "bookmark-ref",
                "reference-mark",
                "sequence",
                "dde",
                "line-break-internal",
                "annotation",
                "tracked-changes",
            ):
                continue  # marcas/comentarios: no son contenido visible
            elif nom == "frame":
                salida.append(self.frame_html(hijo))
            elif nom in ("p", "h"):
                # Párrafos DENTRO de un cuadro de texto (ODT/ODP los usan
                # mucho): pasan por bloque_html para heredar su estilo.
                salida.append(self.bloque_html(hijo))
            else:
                salida.append(self.texto_de_hijos(hijo, css_actual))
            if hijo.tail:
                salida.append(escape_html(hijo.tail))
        return "".join(salida)

    def frame_html(self, frame):
        img = _uno(frame, "image")
        if img is not None:
            href = _attr(img, "href")
            url = self._img_data_url(href)
            if not url:
                return ""
            ancho = _medida_a_css(_attr(frame, "width"))
            if ancho and ancho != "auto":
                estilo = "width: %s; max-width: 100%%; height: auto" % ancho
            else:
                estilo = "max-width: 100%; height: auto"
            return '<img class="doc-img" src="%s" style="%s" alt="%s">' % (
                url,
                estilo,
                escape_attr(_attr(img, "name", "imagen")),
            )
        caja = _uno(frame, "text-box")
        if caja is not None:
            css = self._estilo_de(_attr(frame, "style-name"))
            cls = self._clase(css)
            trozos = []
            for sub in caja:
                h = self.bloque_html(sub)
                if h:
                    trozos.append(h)
            if not trozos:
                trozos.append(self.texto_de_hijos(caja, {}))
            return '<div class="%s">%s</div>' % (cls, "".join(trozos))
        return ""

    def forma_html(self, el):
        """Formas/grupos ODP: el texto vive en draw:custom-shape/g, no solo
        en frame/text-box (antes se perdía en la vista Original)."""
        trozos = []
        for sub in el:
            nom = _local(sub.tag)
            if nom in ("p", "h", "list", "table", "frame"):
                h = self.bloque_html(sub)
            elif nom in ("custom-shape", "shape", "g", "group"):
                h = self.forma_html(sub)
            elif nom == "text-box":
                h = "".join(self.bloque_html(x) for x in sub) or self.texto_de_hijos(sub, {})
            else:
                h = ""
            if h:
                trozos.append(h)
        if not trozos and el.text and el.text.strip():
            trozos.append("<p>%s</p>" % escape_html(el.text.strip()))
        return "".join(trozos)

    def bloque_html(self, el):
        nom = _local(el.tag)
        nombre_estilo = _attr(el, "style-name")
        if nom in ("p", "h"):
            css = self._estilo_de(nombre_estilo)
            if nom == "h":
                css.setdefault("font-weight", "bold")
            cls = self._clase(css)
            cuerpo = self.texto_de_hijos(el, {})
            if nom == "h":
                try:
                    nivel = max(1, min(6, int(_attr(el, "outline-level", "1") or 1)))
                except ValueError:
                    nivel = 1
                etiqueta = "h%d" % nivel
                apertura = (
                    ('<%s class="%s">' % (etiqueta, cls)) if cls else "<%s>" % etiqueta
                )
                return apertura + cuerpo + "</%s>" % etiqueta
            apertura = ('<p class="%s">' % cls) if cls else "<p>"
            return apertura + cuerpo + "</p>"
        if nom == "page-break":
            return '<div class="doc-salto"></div>'
        if nom == "frame":
            return self.frame_html(el)
        if nom == "table":
            return self.tabla_html(el)
        if nom == "list":
            return self.lista_html(el)
        if nom in ("custom-shape", "shape", "g", "group"):
            return self.forma_html(el)
        if nom == "notes":
            trozos = []
            for sub in el.iter():
                if _local(sub.tag) in ("p", "h"):
                    h = self.bloque_html(sub)
                    if h:
                        trozos.append(h)
            if trozos:
                return '<aside class="doc-notas"><p>[Notas: %s]</p></aside>' % "".join(trozos)
            return ""
        if nom in ("section", "text-box"):
            return "".join(self.bloque_html(sub) for sub in el)
        if nom in (
            "sequence-decls",
            "user-field-decls",
            "page-break-internal",
            "annotation",
            "tracked-changes",
            "forms",
        ):
            return ""
        # Contenedor desconocido con bloques dentro: no perder el texto.
        trozos = [self.bloque_html(sub) for sub in el]
        trozos = [t for t in trozos if t]
        return "".join(trozos)

    def lista_html(self, lista):
        """Lista ODF → HTML; <ol> si el list-style es numerado."""
        estilo = self._estilo_de(_attr(lista, "style-name"))
        etiqueta = "ol" if estilo.get("_lista_numerada") else "ul"
        salida = ["<%s>" % etiqueta]
        for hijo in lista:
            if _local(hijo.tag) == "list-item":
                trozos = []
                for sub in hijo:
                    h = self.bloque_html(sub)
                    if h:
                        trozos.append(h)
                inicio = _attr(hijo, "start-value")
                attr = ' value="%s"' % escape_attr(inicio) if inicio.isdigit() else ""
                salida.append("<li%s>%s</li>" % (attr, "".join(trozos)))
        salida.append("</%s>" % etiqueta)
        return "".join(salida)

    def tabla_html(self, tabla):
        cls = self._clase(self._estilo_de(_attr(tabla, "style-name")))
        salida = ['<table class="%s">' % cls] if cls else ["<table>"]
        anchos = []
        for col in [e for e in tabla if _local(e.tag) == "table-column"]:
            try:
                rep = max(1, min(64, int(_attr(col, "number-columns-repeated", "1") or 1)))
            except ValueError:
                rep = 1
            w = self._estilo_de(_attr(col, "style-name")).get("width", "")
            anchos.extend([w] * rep)
        def filas_de(contenedor):
            for tr in contenedor:
                if _local(tr.tag) != "table-row":
                    continue
                try:
                    rep = max(1, min(200, int(_attr(tr, "number-rows-repeated", "1") or 1)))
                except ValueError:
                    rep = 1
                html_fila = self.fila_html(tr, anchos)
                # Fila vacía repetida miles de veces: no inflar la vista.
                if rep > 1 and "&#160;" in html_fila and not re.search(r">[^<\s][^<]*<", html_fila):
                    rep = 1
                for _ in range(rep):
                    salida.append(html_fila)
        for hijo in tabla:
            nom = _local(hijo.tag)
            if nom == "table-column":
                continue
            if nom == "table-header-rows":
                salida.append("<thead>"); filas_de(hijo); salida.append("</thead>")
            elif nom in ("table-rows", "table-body"):
                filas_de(hijo)
            elif nom == "table-row":
                filas_de([hijo])
        salida.append("</table>")
        return "".join(salida)

    def fila_html(self, fila, anchos):
        salida = ["<tr>"]
        celdas = [e for e in fila if _local(e.tag) in ("table-cell", "covered-table-cell")]
        i = 0
        for celda in celdas:
            if _local(celda.tag) == "covered-table-cell":
                i += 1
                continue  # hueco cubierto por colspan/rowspan, no celda visible
            css = self._estilo_de(_attr(celda, "style-name"))
            if i < len(anchos):
                css.setdefault("width", anchos[i])
            cls = self._clase(
                {
                    k: v
                    for k, v in css.items()
                    if k
                    in ("width", "border", "background-color", "text-align", "padding")
                }
            )
            cuerpo = []
            for sub in celda:
                h = self.bloque_html(sub)
                if h:
                    cuerpo.append(h)
            if not cuerpo:
                cuerpo.append("&#160;")
            attrs = ""
            for nombre_attr, html_attr in (("number-columns-spanned", "colspan"),
                                           ("number-rows-spanned", "rowspan")):
                valor = _attr(celda, nombre_attr)
                if valor.isdigit() and int(valor) > 1:
                    attrs += ' %s="%d"' % (html_attr, min(int(valor), 64))
            if cls:
                salida.append('<td class="%s"%s>%s</td>' % (cls, attrs, "".join(cuerpo)))
            else:
                salida.append("<td%s>%s</td>" % (attrs, "".join(cuerpo)))
            try:
                rep = max(1, min(64, int(_attr(celda, "number-columns-repeated", "1") or 1)))
            except ValueError:
                rep = 1
            for _ in range(rep - 1):
                salida.append('<td%s>%s</td>' % (attrs, "".join(cuerpo)))
            i += rep
        salida.append("</tr>")
        return "".join(salida)


def _documento_html(piezas, hoja_css, css_pagina, extra_css=""):
    css = []
    papel = _css_a_texto(css_pagina)
    for nombre in sorted(hoja_css):
        css.append(".%s { %s; }" % (nombre, hoja_css[nombre]))
    css.append(".doc-img { display: block; margin: 0.6em auto; }")
    css.append(".doc-nota { font-size: 0.85em; color: #555; }")
    css.append(".doc-notas { border-top: 1px solid #bbb; color: #444; }")
    css.append(".doc-salto { break-after: page; page-break-after: always; height: 0; }")
    if extra_css:
        css.append(extra_css)
    cuerpo = "\n".join(piezas)
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>Documento</title><style>\n"
        "body { margin: 0; padding: 12px; background: #f4f1ea; }\n"
        ".doc-papel { %s; background: #fff; box-shadow: 0 2px 14px "
        "rgba(0,0,0,.18); }\n"
        "%s\n</style></head><body><div class='doc-papel'>%s</div>"
        "</body></html>"
    ) % (papel, "\n".join(css), cuerpo)


def _leer_raiz(z, interno):
    info = z.getinfo(interno)
    if info.file_size > 64 * 1024 * 1024:
        raise ValueError("El documento contiene una parte demasiado grande.")
    with z.open(interno) as f:
        return ET.fromstring(f.read())


def _maquetar_odf(ruta, pagina):
    """Núcleo común de ODT (documento) y ODP (diapositivas)."""
    if not zipfile.is_zipfile(ruta):
        raise ValueError("El fichero no es un documento OpenDocument válido.")
    with zipfile.ZipFile(ruta) as z:
        nombres = set(z.namelist())
        hojas = _leer_raiz(z, "styles.xml") if "styles.xml" in nombres else None
        contenido = _leer_raiz(z, "content.xml")

        estilos = _estilos_de(hojas)
        estilos.update(_estilos_de(contenido))  # los automáticos completan

        cuerpo = _uno(contenido, "body")
        destino = None
        if cuerpo is not None:
            destino = _uno(cuerpo, "text") if pagina else _uno(cuerpo, "presentation")
        if destino is None:
            raise ValueError("El documento no trae contenido de texto.")

        css_pagina = {}
        extra_css = ""
        if pagina:
            # El papel: master-page (styles.xml o content.xml) -> page-layout.
            masters = _l(contenido, "master-page") + _l(hojas, "master-page")
            usado = _attr(destino, "use-master-page-name")
            if not usado and masters:
                usado = _attr(masters[0], "name")
            nombre_layout = ""
            for mp in masters:
                if _attr(mp, "name") == usado:
                    nombre_layout = _attr(mp, "page-layout-name") or usado
                    break
            if not nombre_layout and masters:
                nombre_layout = _attr(masters[0], "page-layout-name")
            layouts = _l(contenido, "page-layout") + (
                [] if hojas is None else _l(hojas, "page-layout")
            )
            if nombre_layout:
                for cand in layouts:
                    if _attr(cand, "name") == nombre_layout:
                        css_pagina = _pagina_de(cand)
                        break
            elif layouts:
                # Sin master-page declarado (ficheros mínimos): el primero.
                css_pagina = _pagina_de(layouts[0])
        else:
            # Diapositivas: caja 16:9 con el fondo del documento.
            css_pagina = {"min-height": "13.5cm", "width": "24cm"}
            extra_css = (
                ".doc-diapo { break-after: page; page-break-after: "
                "always; }\n"
                "body { background: #555; }\n"
                ".doc-papel { background: #000; }"
            )

        mq = _Maquetador(z, estilos)
        piezas = []
        if pagina:
            for el in destino:
                h = mq.bloque_html(el)
                if h:
                    piezas.append(h)
        else:
            # Cada diapositiva se maqueta con su propio recorrido, pero TODAS
            # comparten la misma hoja de estilos: si no, las clases de una
            # página se pierden (medido: el título salía sin su color).
            hoja_comun = {}
            for page in [e for e in destino if _local(e.tag) == "page"]:
                mp = _Maquetador(z, estilos)
                trozos = []
                for el in page:
                    h = mp.bloque_html(el)
                    if h:
                        trozos.append(h)
                hoja_comun.update(mp.hoja_css)
                piezas.append(
                    '<section class="doc-diapo">%s</section>' % "".join(trozos)
                )
            mq.hoja_css = hoja_comun
        if not piezas:
            raise ValueError("El documento no tiene texto que maquetar.")
        return _documento_html(piezas, mq.hoja_css, css_pagina, extra_css)


def html_de_odt(ruta):
    """ODT → HTML con el formato del documento."""
    return _maquetar_odf(ruta, pagina=True)


def html_de_odp(ruta):
    """ODP → HTML: una diapositiva por sección."""
    return _maquetar_odf(ruta, pagina=False)


def html_de_documento(ruta, extension):
    """Despachador: ¿este formato tiene maquetador propio?"""
    ext = str(extension or "").lower()
    if ext == ".odt":
        return html_de_odt(ruta)
    if ext == ".odp":
        return html_de_odp(ruta)
    raise ValueError("Todavía no hay maquetador para %s." % (ext or "ese formato"))
