#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Formatos de documento como texto: EPUB, PPTX, ODP y ODT (v3.24.0).

Objetivo: que un taller de escritura pueda subir lo que tenga en el disco
—un EPUB, una presentación, un Writer o un Impress— y que el texto alimente
los mismos análisis que ya leen `.txt`, `.md`, `.pdf`, `.docx`, `.csv`,
`.xlsx` y `.ods` (Corrección, Traducción, Análisis Literario, Análisis
Editorial, Escritor).

**Sin dependencias nuevas**: los cuatro formatos son ZIP + XML, así que se leen
con la biblioteca estándar (`zipfile` + `xml.etree.ElementTree`), igual que
`backend/hojas.py` hace con XLSX y ODS. Nada que instalar, nada que descargar,
mismo comportamiento en local, en la Raspberry Pi y en OuiHeberg.

Reglas, heredadas de hojas.py y del resto de la casa:

- **El archivo original no se modifica**: solo se lee.
- **Truncado honesto**: si el documento es enorme, se recorta y se DEJA DICHO
  («… (documento truncado por tamaño)») en lugar de fingir que se leyó todo.
- **Mensajes claros**: un archivo corrupto dice que está corrupto; uno vacío
  dice que no tiene texto. Nunca un «no se pudo» sin causa.
- Si algo falta (no es un ZIP, no trae `content.xml`…), es un error del
  archivo, no del entorno: no hay dependencias que puedan faltar.

Uso:

    import formatos_texto
    texto = formatos_texto.texto_de_documento("/tmp/novela.epub", ".epub")
"""

import html as _html
import io
import os
import re
import zipfile
import xml.etree.ElementTree as ET

# ── Límites de seguridad (documentos enormes no deben tumbar la petición) ──
_MAX_CARACTERES = 2_000_000  # ~2 M de caracteres: un libro entero
_MAX_PAGINAS = 5000  # slides/diapositivas o capítulos
_TRUNCADO = "\n… (documento truncado por tamaño)"

# Etiquetas que abren párrafo en los XML de documento (por nombre local).
_BLOQUES = {
    "p",
    "h",
    "h1",
    "h2",
    "h3",
    "h4",
    "h5",
    "h6",
    "li",
    "blockquote",
    "td",
    "th",
    "caption",
    "dt",
    "dd",
}


def _local(tag):
    """Nombre local de una etiqueta con espacio de nombres."""
    if not isinstance(tag, str):
        return ""
    return tag.rsplit("}", 1)[-1].lower()


def _es_zip(ruta):
    """¿Es un ZIP válido? (No se confía en la extensión: se mira el fichero.)"""
    try:
        with zipfile.ZipFile(ruta):
            return True
    except Exception:
        return False


_MAX_MIEMBRO = 64 * 1024 * 1024  # zip-bomb: XML descomprimido acotado


def _leer_miembro(z, nombre):
    info = z.getinfo(nombre)
    if info.file_size > _MAX_MIEMBRO:
        raise ValueError("El documento contiene una parte demasiado grande.")
    return z.read(nombre)


def _leer_xml(ruta, interno):
    """Lee y parsea un XML dentro del ZIP. Devuelve la raíz o None."""
    try:
        with zipfile.ZipFile(ruta) as z:
            xml = _leer_miembro(z, interno)
    except Exception:
        return None
    try:
        return ET.fromstring(xml)
    except Exception:
        return None


_OMITIR = {"tracked-changes", "annotation", "note-citation", "bookmark",
           "bookmark-start", "bookmark-end", "reference-mark",
           "sequence-decls", "user-field-decls", "forms"}


def _texto_elemento(el, dentro_nota=False):
    """Texto d'un element ODF respectant text:s/tab/line-break i notes.

    Forense 2026-12-23: abans el text esborrat (tracked-changes) i els
    comentaris entraven com a contingut, la nota al peu sortia dues vegades
    (inline i com a paràgraf) i «amb<text:s/>espais» sortia enganxat."""
    partes = []
    if el.text:
        partes.append(el.text)
    for hijo in el:
        nombre = _local(hijo.tag)
        if nombre in _OMITIR:
            pass
        elif nombre == "s":
            try:
                n = int(hijo.get(
                    "{urn:oasis:names:tc:opendocument:xmlns:text:1.0}c") or
                    next((v for k, v in hijo.attrib.items()
                          if _local(k) == "c"), 1))
            except (TypeError, ValueError):
                n = 1
            partes.append(" " * max(1, min(n, 50)))
        elif nombre == "tab":
            partes.append("\t")
        elif nombre == "line-break":
            partes.append("\n")
        elif nombre == "note":
            cuerpo = next((h for h in hijo if _local(h.tag) == "note-body"),
                          None)
            if cuerpo is not None:
                nota = re.sub(r"\s+", " ",
                              _texto_elemento(cuerpo, True)).strip()
                if nota:
                    partes.append(" [Nota: %s]" % nota)
        elif nombre == "image":
            alt = ""
            partes.append("[imagen]" if not alt else "[imagen: %s]" % alt)
        else:
            partes.append(_texto_elemento(hijo, dentro_nota))
        if hijo.tail:
            partes.append(hijo.tail)
    return "".join(partes)


def _es_fulla_bloc(el):
    """Bloc sense blocs fills (evita duplicar li>p, td>p, blockquote>p).
    Els blocs dins d'una nota/comentari no compten: el paràgraf que porta
    una nota al peu és fulla i la nota va marcada inline."""
    def busca(node):
        for hijo in node:
            nombre = _local(hijo.tag)
            if nombre in _OMITIR or nombre in ("note", "annotation"):
                continue
            if nombre in _BLOQUES:
                return True
            if busca(hijo):
                return True
        return False
    return not busca(el)


def _unir_parrafos(root):
    return list(_unir_parrafos_iter(root))


def _unir_parrafos_iter(root):
    """Paràgrafs reals: files de taula com una línia amb tabuladors,
    sense text esborrat/comentaris, notes una sola vegada marcades."""
    def recorre(el):
        nombre = _local(el.tag)
        if nombre in _OMITIR:
            return
        if nombre in ("table-row", "tr"):
            celdas = []
            for celda in el:
                if _local(celda.tag) in ("table-cell", "covered-table-cell",
                                         "td", "th"):
                    txt = re.sub(r"[ \t]+", " ",
                                 _texto_elemento(celda)).strip()
                    celdas.append(txt)
            if any(celdas):
                yield "\t".join(celdas)
            return
        if nombre in _BLOQUES and _es_fulla_bloc(el):
            txt = _texto_elemento(el)
            txt = "\n".join(re.sub(r"[ \t]+", " ", l).strip()
                            for l in txt.split("\n"))
            txt = "\n".join(l for l in txt.split("\n") if l)
            if txt:
                yield txt
            return
        for hijo in el:
            yield from recorre(hijo)
    yield from recorre(root)


def _a_texto_plano(xml_texto):
    """Quita etiquetas de un fragmento XHTML (EPUB) conservando párrafos.

    Las entidades se traducen con `chr(38)` (el «&») para que este fichero no
    dependa de cómo se hayan escrito: si el propio conversor tuviera un «&»
    a medias, el texto saldría roto.
    """
    txt = re.sub(r"(?is)<(script|style).*?</\1\s*>", " ", xml_texto)
    # Metadatos del documento, no contenido: cada XHTML de un EPUB lleva el
    # título del libro en <head><title>…</title></head> y eso entraba en el
    # análisis una vez por fichero (medido 22/12/2026: el título aparecía
    # 31 veces y contaminaba frecuencias y evidencias). Fuera <head>
    # entero y cualquier <title> suelto; el cuerpo queda intacto.
    txt = re.sub(r"(?is)<head\b[^>]*>.*?</head\s*>", " ", txt)
    txt = re.sub(r"(?is)<title\b[^>]*>.*?</title\s*>", " ", txt)
    # Navegación EPUB (índice/landmarks/lista de páginas) incrustada en un
    # documento de contenido: es andamiaje, no texto del libro.
    txt = re.sub(
        r"(?is)<nav\b[^>]*(?:epub:type|role)\s*=\s*[\"'][^\"']*"
        r"(?:\btoc\b|landmarks|page-list|doc-toc)[^\"']*[\"'][^>]*>"
        r".*?</nav\s*>",
        " ",
        txt,
    )
    txt = re.sub(r"(?s)<!--.*?-->", " ", txt)  # comentarios
    # Imágenes: el alt es contenido (antes desaparecía en silencio)
    def _alt_img(m):
        alt = re.search(r'alt\s*=\s*["\']([^"\']*)["\']', m.group(0), re.I)
        if alt and alt.group(1).strip():
            return " [imagen: %s] " % alt.group(1).strip()
        return " [imagen] "
    txt = re.sub(r"(?is)<img\b[^>]*>", _alt_img, txt)
    # Filas de tabla como una línea con tabuladores (antes celda por línea)
    txt = re.sub(r"(?is)</t[dh]\s*>\s*<t[dh]\b[^>]*>", "\t", txt)
    txt = re.sub(r"<[!?][^>]*>", " ", txt)  # <?xml ?>, <!DOCTYPE>
    txt = re.sub(r"<(/?)([a-zA-Z][a-zA-Z0-9]*)[^>]*>", _etiqueta_a_salto, txt)
    # Entidades completas (nombradas y numéricas: &#8212;, &mdash;…), ya sin
    # etiquetas: un &lt; del texto no puede resucitar como etiqueta.
    txt = _html.unescape(txt)
    txt = txt.replace("\u00ad", "").replace("\u200b", "").replace("\ufeff", "")
    # Una línea por párrafo. Se tiran las líneas vacías (un `<div>` dentro de
    # otro `<div>` no debe dejar huecos) y se recortan los espacios de cada
    # línea, que es lo que necesitan los análisis.
    lineas = []
    for linea in txt.split("\n"):
        linea = re.sub(r" {2,}", " ", linea).strip()
        linea = re.sub(r" *\t *", "\t", linea)
        # Espacio espurio ante signo de cierre / tras apertura (quedan de
        # spans con el signo fuera: «hola <i>mundo</i> .» → «hola mundo.»).
        linea = re.sub(r"\s+([,.;:!?…»”’%)\]])", r"\1", linea)
        linea = re.sub(r"([«“¿¡(\[])\s+", r"\1", linea)
        lineas.append(linea)
    return "\n".join(linea for linea in lineas if linea)


# Etiquetas de BLOQUE en XHTML: abrir o cerrar una de ellas es un salto de
# línea. Las inline (i, b, span, a, em, strong…) se convierten en espacio.
# Antaño aquí solo se trataban `<br>` y `</p>`, así que un EPUB que marca los
# párrafos con `<div>` —muy común, y así era un libro real medido en producción
# el 08/12/2026— salía TODO EN UNA LÍNEA, sin un solo salto.
_BLOQUES_XHTML = {
    "p",
    "div",
    "h1",
    "h2",
    "h3",
    "h4",
    "h5",
    "h6",
    "li",
    "ul",
    "ol",
    "blockquote",
    "section",
    "article",
    "header",
    "footer",
    "aside",
    "nav",
    "figure",
    "figcaption",
    "table",
    "tr",
    "td",
    "th",
    "dl",
    "dt",
    "dd",
    "br",
    "hr",
    "pre",
    "address",
    "main",
    "body",
    "html",
}


def _etiqueta_a_salto(m):
    """Reemplazo de cada etiqueta XHTML: salto de línea si es de bloque."""
    return "\n" if m.group(2).lower() in _BLOQUES_XHTML else ""


# ── EPUB ────────────────────────────────────────────────────────────────────
def _epub_url_decode(nombre):
    """Los href del OPF van codificados como URL; el ZIP espera el nombre real."""
    import urllib.parse

    return urllib.parse.unquote(nombre)


# Tipos EPUB de front matter que NO es contenido analizable. El prólogo,
# prefacio, dedicatoria o epígrafe SÍ son contenido y se conservan.
_EPUB_TIPOS_NO_CONTENIDO = (
    "toc",
    "landmarks",
    "page-list",
    "cover",
    "titlepage",
    "copyright-page",
    "doc-toc",
    "doc-cover",
    "doc-titlepage",
    "doc-copyright",
)
_RE_INDICE_TITULO = re.compile(
    r"^\s*(?:índice|indice|índex|index|contenido|contingut|contents|"
    r"tabla de contenidos|taula de continguts|table of contents)\s*[:.]?\s*$",
    re.I,
)
_RE_ENTRADA_INDICE = re.compile(
    r"(?:(?:p[áa]g(?:ina)?\.?|p\.|page)\s*\.?\s*\d+\s*$)"  # «… pág. 154»
    r"|(?:\.{3,}\s*\d+\s*$)"  # puntos guía «… 154»
    r"|^\s*(?:cap[íi]tulo|cap[íi]tol|chapter)\s+[\dIVXLCDM]+\b.*\d+\s*$",
    re.I,
)


def _epub_es_no_contenido(bruto, txt):
    """¿Este documento del EPUB es índice/portada y no contenido?

    Dos vías, generales para cualquier EPUB:
    1. Marcadores semánticos del propio libro (`epub:type`, `role`,
       `class`/`id` con toc/cover/titlepage/copyright).
    2. Heurística de índice sin marcadores: cabecera «Índice/Contents…» o
       una lista donde casi todas las líneas son entradas con página.
       Un capítulo real no cumple eso: sus líneas son prosa.
    El prólogo no se descarta por ninguna vía: es contenido.
    """
    cabecera = bruto[:4000].lower()
    # Tokens exactos: un capítulo con <div class="cover-image"> no es la
    # portada; solo cuentan valores completos (epub:type="toc",
    # class="titlepage"…), no subcadenas.
    for m in re.finditer(
        r"(?:epub:type|role|class|id)\s*=\s*[\"']([^\"']*)[\"']", cabecera
    ):
        if set(m.group(1).split()) & set(_EPUB_TIPOS_NO_CONTENIDO):
            return True
    lineas = [l.strip() for l in txt.split("\n") if l.strip()]
    if len(lineas) < 3:
        return False
    entradas = sum(1 for l in lineas if _RE_ENTRADA_INDICE.search(l))
    if _RE_INDICE_TITULO.match(lineas[0]) and entradas >= 2:
        return True
    # Sin cabecera: lista de entradas con página y líneas cortas.
    if entradas >= 5 and entradas >= 0.7 * len(lineas):
        return True
    return False


def _texto_de_epub(ruta):
    if not _es_zip(ruta):
        raise ValueError(
            "El .epub no es un archivo ZIP válido (¿está corrupto o no es un EPUB?)."
        )
    # 1) contenedor → OPF (el manifiesto del libro)
    cont = _leer_xml(ruta, "META-INF/container.xml")
    opf = None
    if cont is not None:
        for el in cont.iter():
            if _local(el.tag) == "rootfile":
                opf = el.get("full-path")
                break
    if not opf:
        # Sin contenedor: se busca el OPF en la raíz (algunos EPUB viejos).
        with zipfile.ZipFile(ruta) as z:
            for n in z.namelist():
                if n.lower().endswith(".opf"):
                    opf = n
                    break
    if not opf:
        raise ValueError(
            "El .epub no declara su manifiesto (falta "
            "META-INF/container.xml o el .opf)."
        )

    raiz_opf = _leer_xml(ruta, opf)
    if raiz_opf is None:
        raise ValueError("El manifiesto del .epub no se puede leer.")

    # 2) orden de lectura: la columna (spine), no el orden del ZIP
    manifiesto = {}
    no_contenido = set()  # hrefs que el propio libro marca como andamiaje
    for el in raiz_opf.iter():
        if _local(el.tag) in ("item", "manifest") and el.get("href"):
            manifiesto[el.get("id")] = el.get("href")
            propiedades = (el.get("properties") or "").lower()
            tipo_medio = (el.get("media-type") or "").lower()
            # Documento de navegación EPUB3 y NCX de EPUB2: son el índice.
            if "nav" in propiedades.split() or "dtbncx" in tipo_medio:
                no_contenido.add(el.get("href"))
    # Guía OPF (EPUB2): referencias toc/cover/title-page/copyright.
    for el in raiz_opf.iter():
        if _local(el.tag) == "reference" and el.get("href"):
            tipo_ref = (el.get("type") or "").lower()
            # Solo si apunta a un documento entero: un fragmento
            # («cap1.xhtml#toc») no debe tirar el capítulo completo.
            if tipo_ref in ("toc", "cover", "title-page",
                            "copyright-page") and "#" not in el.get("href"):
                no_contenido.add(el.get("href"))
    orden = []
    for el in raiz_opf.iter():
        if _local(el.tag) == "itemref":
            if (el.get("linear") or "").lower() == "no":
                continue    # portada/auxiliar: no és ordre de lectura
            idref = el.get("idref")
            if idref and idref in manifiesto:
                orden.append(manifiesto[idref])
    if not orden:  # sin spine: se lee el manifiesto completo
        orden = [
            h
            for h in manifiesto.values()
            if h.lower().endswith((".xhtml", ".html", ".htm"))
        ]

    base = os.path.dirname(opf)
    trozos = []
    total = 0
    truncado = False
    for href in orden:
        if len(trozos) >= _MAX_PAGINAS:
            truncado = True
            break
        # Índice/nav/portada marcados por el propio libro: fuera del
        # análisis (el prólogo y los capítulos no llevan esas marcas).
        if href.split("#")[0] in no_contenido or href.lower().endswith(
            ".ncx"
        ):
            continue
        # href pot portar fragment (#cap1) i .. : normalitzar com a ruta
        # POSIX del ZIP (antes el capítol es perdia en silenci)
        import posixpath
        href_limpio = _epub_url_decode(href.split("#")[0])
        interno = posixpath.normpath(
            posixpath.join(base, href_limpio) if base else href_limpio)
        interno = interno.lstrip("/")
        try:
            with zipfile.ZipFile(ruta) as z:
                bruto = _leer_miembro(z, interno).decode("utf-8", errors="replace")
        except Exception:
            continue  # un capítulo ilegible no tumba el libro
        txt = _a_texto_plano(bruto)
        # Índice/front matter sin marcar en el OPF (Kindle Create y
        # similares): se detecta por marcadores semánticos o por forma
        # de lista de entradas; el prólogo pasa siempre.
        if txt and _epub_es_no_contenido(bruto, txt):
            continue
        if txt:
            trozos.append(txt)
            total += len(txt)
            if total > _MAX_CARACTERES:
                truncado = True
                break
    if not trozos:
        raise ValueError("El .epub no contiene texto extraíble.")
    salida = "\n\n".join(trozos)
    return salida + _TRUNCADO if truncado else salida


# ── PPTX (PowerPoint) ───────────────────────────────────────────────────────
def _texto_de_pptx(ruta):
    """PPTX en l'ordre REAL de presentació (presentation.xml + rels), no
    pel nom de fitxer (forense: reordenar diapositives invertia el text).
    Les notes del presentador s'afegeixen marcades."""
    if not _es_zip(ruta):
        raise ValueError(
            "El .pptx no es un archivo ZIP válido (¿está corrupto o no es un .pptx?)."
        )
    with zipfile.ZipFile(ruta) as z:
        nombres_zip = set(z.namelist())
        orden = []
        try:
            pres = ET.fromstring(_leer_miembro(z, "ppt/presentation.xml"))
            rels = ET.fromstring(_leer_miembro(z, "ppt/_rels/presentation.xml.rels"))
            destino = {}
            for rel in rels.iter():
                if _local(rel.tag) == "relationship":
                    destino[rel.get("Id")] = rel.get("Target") or ""
            for el in pres.iter():
                if _local(el.tag) == "sldid":
                    rid = next((v for k, v in el.attrib.items()
                                if _local(k) == "id" and k != "id"), None) \
                        or el.get("{http://schemas.openxmlformats.org/"
                                  "officeDocument/2006/relationships}id")
                    target = destino.get(rid, "")
                    if target:
                        import posixpath
                        ruta_slide = posixpath.normpath(
                            posixpath.join("ppt", target)).lstrip("/")
                        if ruta_slide in nombres_zip:
                            orden.append(ruta_slide)
        except Exception:
            orden = []
        if not orden:
            orden = [n for n in z.namelist()
                     if re.match(r"ppt/slides/slide\d+\.xml$", n)]
            orden.sort(key=lambda n: int(re.search(r"(\d+)", n.split("/")[-1]).group(1)))
        if not orden:
            raise ValueError("El .pptx no tiene diapositivas legibles.")

        def texto_slide(nombre):
            try:
                raiz = ET.fromstring(_leer_miembro(z, nombre))
            except Exception:
                return []
            partes = []
            for el in raiz.iter():
                if _local(el.tag) == "p":
                    linea = "".join(
                        t.text or "" for t in el.iter() if _local(t.tag) == "t")
                    linea = re.sub(r"\s+", " ", linea).strip()
                    if linea:
                        partes.append(linea)
            return partes

        slides = []
        total = 0
        truncado = False
        for nombre in orden[:_MAX_PAGINAS]:
            partes = texto_slide(nombre)
            # Notes associades: ppt/slides/_rels/slideN.xml.rels -> notesSlide
            base = nombre.rsplit("/", 1)[-1]
            rels_nombre = "ppt/slides/_rels/%s.rels" % base
            if rels_nombre in nombres_zip:
                try:
                    rels = ET.fromstring(_leer_miembro(z, rels_nombre))
                    for rel in rels.iter():
                        target = rel.get("Target") or ""
                        if "notesSlide" in target:
                            import posixpath
                            ruta_nota = posixpath.normpath(posixpath.join(
                                "ppt/slides", target)).lstrip("/")
                            notas = texto_slide(ruta_nota)
                            # La nota repeteix sovint el número de diapositiva
                            notas = [n for n in notas
                                     if not re.fullmatch(r"\d+", n)]
                            if notas:
                                partes.append("[Notas: %s]" % " ".join(notas))
                except Exception:
                    pass
            if partes:
                slides.append("\n".join(partes))
                total += sum(len(p) for p in partes)
                if total > _MAX_CARACTERES:
                    truncado = True
                    break
        if not slides:
            raise ValueError("Las diapositivas no contienen texto.")
        salida = "\n\n".join(slides)
        return salida + _TRUNCADO if truncado else salida


# ── ODP (Impress de LibreOffice) ───────────────────────────────────────────
def _texto_de_odp(ruta):
    if not _es_zip(ruta):
        raise ValueError(
            "El .odp no es un archivo ZIP válido (¿está corrupto o no es un .odp?)."
        )
    raiz = _leer_xml(ruta, "content.xml")
    if raiz is None:
        raise ValueError("El .odp no trae content.xml legible.")
    paginas = []
    actual = None
    for el in raiz.iter():
        nombre = _local(el.tag)
        if nombre == "page":
            if actual:
                paginas.append(actual)
            actual = []
        elif nombre == "notes":
            # Notes del presentador: marcades, no com a text de la diapositiva
            notas = [t for t in _unir_parrafos(el)]
            if notas and actual is not None:
                actual.append("[Notas: %s]" % " ".join(notas))
            # iter() seguirà pels fills: es marquen per no duplicar
            for sub in el.iter():
                sub.set("_lds_nota", "1")
        elif nombre in _BLOQUES and el.get("_lds_nota") is None \
                and _es_fulla_bloc(el):
            txt = re.sub(r"[ \t]+", " ", _texto_elemento(el)).strip()
            if txt:
                if actual is None:
                    actual = []
                actual.append(txt)
    if actual:
        paginas.append(actual)
    textos = []
    for p in paginas:
        if p:
            textos.append("\n".join(p))
    if not textos:
        raise ValueError("El .odp no contiene texto.")
    salida = "\n\n".join(textos)
    if len(salida) > _MAX_CARACTERES:
        return salida[:_MAX_CARACTERES] + _TRUNCADO
    return salida


# ── ODT (Writer de LibreOffice) ────────────────────────────────────────────
def _texto_de_odt(ruta):
    """ODT por párrafos reales (antes se leía tirando etiquetas: una sola
    línea y con metadatos). Se conserva la estructura de párrafos y títulos,
    que es lo que necesitan los análisis, y se ignoran `office:meta` y los
    estilos (`automatic-styles` no cuelgan del `office:text` de todas formas)."""
    if not _es_zip(ruta):
        raise ValueError(
            "El .odt no es un archivo ZIP válido (¿está corrupto o no es un .odt?)."
        )
    raiz = _leer_xml(ruta, "content.xml")
    if raiz is None:
        raise ValueError("El .odt no trae content.xml legible.")
    cuerpo = None
    for el in raiz.iter():
        if _local(el.tag) == "text":
            cuerpo = el
            break
    if cuerpo is None:
        raise ValueError("El .odt no tiene cuerpo de texto.")
    # Truncado EN VUELO: medido el 26/11, comprobarlo al final dejaba pasar
    # un documento de 7 MB (se cargaba entero antes de recortar).
    parrafos = []
    total = 0
    truncado = False
    for txt in _unir_parrafos_iter(cuerpo):
        parrafos.append(txt)
        total += len(txt) + 1
        if total > _MAX_CARACTERES:
            truncado = True
            break
    if not parrafos:
        raise ValueError("El .odt no contiene texto extraíble.")
    salida = "\n".join(parrafos)
    return salida + _TRUNCADO if truncado else salida


# ── Despachador ────────────────────────────────────────────────────────────
_FORMATOS = {
    ".epub": _texto_de_epub,
    ".pptx": _texto_de_pptx,
    ".odp": _texto_de_odp,
    ".odt": _texto_de_odt,
}


def formatos():
    """Extensiones que este módulo sabe leer (para el selector del frontal)."""
    return sorted(_FORMATOS)


def texto_de_documento(ruta, extension):
    """Texto de un documento según su extensión.

    Devuelve el texto (posiblemente truncado, y entonces lo dice) o lanza
    ValueError con el motivo concreto.
    """
    ext = (extension or "").lower()
    fn = _FORMATOS.get(ext)
    if fn is None:
        raise ValueError("Formato de documento no soportado: %s" % extension)
    return fn(ruta)
