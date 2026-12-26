# -*- coding: utf-8 -*-
"""Fase 2 + Fase 3 de l'ou de LibraryDS: llibre sencer i univers complet.

Motor **local i extractiu**, sense cap proveïdor extern i sense tocar
producció. Aquest mòdul és deliberadament pur: funcions sobre diccionaris
JSON-serialitzables. No llegeix ni escriu cap magatzem d'Escriptor, no
coneix usuaris ni llibres i no crea elements: produeix un *estat*
d'importació i, a partir d'ell, un *univers* de propostes amb proves que
el coordinador pot connectar a `escritor.py`/`app.py`/frontend.

Porta de veritat (la mateixa de la llesca 1, ampliada):

* cap afirmació explícita sense prova localitzable;
* tota prova compleix ``texto[inicio_global:fin_global] == fragmento`` i
  ``texto_del_capitulo[inicio:fin] == fragmento`` (verificat per codi a
  `aplicar_validacion`/`validar_pruebas`);
* si no hi ha evidència, no s'afirma: el que és inferència va marcat
  ``inferida`` i el que és feble, ``dudosa``, sempre amb confiança;
* les dates relatives («fa tres anys») es guarden com a relació temporal,
  mai com una data absoluta inventada;
* els àlies possibles (Andrea / Andrea Ruiz) es marquen, **no** es
  fusionen sense prova ni confirmació de l'autor.

API pública (vegeu docs/2026-12-23-FASE2-3-LLIBRE-UNIVERS.md):

    extraer_texto(origen, nombre=None)          -> dict (o ValueError)
    dividir_en_secciones(texto)                 -> [secció, ...]
    crear_estado(texto, idioma=None, ...)       -> (estat, error)
    crear_estado_desde_archivo(origen, ...)     -> (estat, error)
    procesar(estado, max_capitulos=None)        -> estat nou (no muta)
    progreso(estado)                            -> dict de progrés real
    consolidar(estado)                          -> univers (parcial o sencer)
    validar_pruebas(universo, estado)           -> (vàlides, rebutjades)
    aplicar_validacion(universo, estado)        -> (univers net, rebutjades)
    serializar_estado(estado) / deserializar_estado(dades)
    analizar_libro(texto, idioma=None)          -> (univers, estat, error)

Vocabulari de certesa: ``explicita`` (el text ho diu), ``inferida``
(coaparició, selecció extractiva, gènere per lèxic), ``dudosa`` (senyal
feble o ambigu). Per compatibilitat amb la llesca 1, les propostes de
personatge/lloc/escena porten ``certeza="candidato"`` i el matís a
``certeza_dato``.
"""

import copy
import hashlib
import io
import json
import os
import re
import unicodedata
import zipfile
import xml.etree.ElementTree as ET

import formatos_texto
import idiomas
import importacion_escritor

VERSION_ESTADO = 1
MOTOR = "local_extractivo_libro"
IDIOMAS_SOPORTADOS = ("ca", "es", "en")
MAX_CARACTERES_LIBRO = 2_000_000
# analizar_capitulo (llesca 1) admet 60.000 caràcters; els capítols llargs
# es parteixen en blocs per paràgrafs sense tallar mai una frase a mitges
# si es pot evitar.
_MAX_BLOQUE = 45_000
_MIN_CAPITULO = importacion_escritor.MIN_CARACTERES

_PALABRA = re.compile(r"[A-Za-zÀ-ÖØ-öø-ÿĀ-ž']+")


def _plegar(texto):
    """Clau de comparació sense accents ni majúscules (com la llesca 1)."""
    texto = unicodedata.normalize("NFKD", str(texto or ""))
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", texto).strip().lower()


def _huella(texto):
    return hashlib.sha256(str(texto).encode("utf-8")).hexdigest()


def _prueba(estado, seccion, inicio, fin):
    """Prova exacta: posicions al capítol i globals, fragment i empremta."""
    texto = estado["texto"]
    ini_g = seccion["inicio"] + inicio
    fin_g = seccion["inicio"] + fin
    fragmento = texto[ini_g:fin_g]
    return {
        "capitulo": seccion["indice"],
        "inicio": inicio,
        "fin": fin,
        "inicio_global": ini_g,
        "fin_global": fin_g,
        "fragmento": fragmento,
        "huella": _huella(fragmento)[:16],
    }


# ─────────────────────────────────────────────────────────────────────
# Números en paraules (ca/es/en) per a edats i durades explícites
# ─────────────────────────────────────────────────────────────────────
_NUMEROS = {}
for _tabla in (
    # català
    {"un": 1, "una": 1, "dos": 2, "dues": 2, "tres": 3, "quatre": 4,
     "cinc": 5, "sis": 6, "set": 7, "vuit": 8, "nou": 9, "deu": 10,
     "onze": 11, "dotze": 12, "tretze": 13, "catorze": 14, "quinze": 15,
     "setze": 16, "disset": 17, "divuit": 18, "dinou": 19, "vint": 20,
     "trenta": 30, "quaranta": 40, "cinquanta": 50, "seixanta": 60,
     "setanta": 70, "vuitanta": 80, "noranta": 90, "cent": 100},
    # castellà
    {"uno": 1, "una": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5,
     "seis": 6, "siete": 7, "ocho": 8, "nueve": 9, "diez": 10,
     "once": 11, "doce": 12, "trece": 13, "catorce": 14, "quince": 15,
     "dieciséis": 16, "diecisiete": 17, "dieciocho": 18, "diecinueve": 19,
     "veinte": 20, "veintiuno": 21, "veintidós": 22, "veintitrés": 23,
     "veinticuatro": 24, "veinticinco": 25, "veintiséis": 26,
     "veintisiete": 27, "veintiocho": 28, "veintinueve": 29, "treinta": 30,
     "cuarenta": 40, "cincuenta": 50, "sesenta": 60, "setenta": 70,
     "ochenta": 80, "noventa": 90, "cien": 100},
    # anglès
    {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
     "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11,
     "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15,
     "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19,
     "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60,
     "seventy": 70, "eighty": 80, "ninety": 90, "hundred": 100},
):
    _NUMEROS.update(_tabla)

# «vint-i-un», «treinta y dos», «thirty-two», «vint i un»…
_RE_NUMERO_PALABRA = (
    r"(?:\d{1,3}|"
    + "|".join(sorted((re.escape(k) for k in _NUMEROS),
                      key=len, reverse=True))
    + r"(?:\s*(?:-|i|y|and)\s*"
    + "|".join(sorted((re.escape(k) for k in _NUMEROS
                       if _NUMEROS[k] < 10), key=len, reverse=True))
    + r")?)"
)


def _valor_numero(texto):
    """Valor d'un número en dígits o paraules, o None si no és clar."""
    t = str(texto or "").strip().lower()
    if t.isdigit():
        return int(t)
    partes = [p for p in re.split(r"[\s\-]+", t)
              if p and p not in ("i", "y", "and")]
    if not partes or any(p not in _NUMEROS for p in partes):
        return None
    if len(partes) == 1:
        return _NUMEROS[partes[0]]
    if len(partes) == 2 and _NUMEROS[partes[0]] >= 20 \
            and _NUMEROS[partes[1]] < 10:
        return _NUMEROS[partes[0]] + _NUMEROS[partes[1]]
    return None


_MESES = {}
for _i, _nombres in enumerate((
        ("gener", "enero", "january"), ("febrer", "febrero", "february"),
        ("març", "marzo", "march"), ("abril", "abril", "april"),
        ("maig", "mayo", "may"), ("juny", "junio", "june"),
        ("juliol", "julio", "july"), ("agost", "agosto", "august"),
        ("setembre", "septiembre", "september"),
        ("octubre", "octubre", "october"),
        ("novembre", "noviembre", "november"),
        ("desembre", "diciembre", "december")), start=1):
    for _n in _nombres:
        _MESES[_n] = _i
_RE_MES = "|".join(sorted(_MESES, key=len, reverse=True))


# ─────────────────────────────────────────────────────────────────────
# Extracció de text: DOCX / EPUB / TXT (i MD com a text pla)
# ─────────────────────────────────────────────────────────────────────
def _local(tag):
    return tag.rsplit("}", 1)[-1].lower() if isinstance(tag, str) else ""


def _texto_docx(datos):
    """DOCX amb stdlib: paràgrafs de word/document.xml (també taules).

    `formatos_texto` no cobreix DOCX (viu a app.py amb python-docx);
    aquí es fa la mateixa via ZIP+XML de la casa, sense dependències.
    """
    try:
        with zipfile.ZipFile(io.BytesIO(datos)) as z:
            xml = z.read("word/document.xml")
            titulo = None
            try:
                core = ET.fromstring(z.read("docProps/core.xml"))
                for el in core.iter():
                    if _local(el.tag) == "title" and (el.text or "").strip():
                        titulo = el.text.strip()
                        break
            except Exception:
                pass
    except Exception:
        raise ValueError(
            "El archivo .docx no es válido o está corrupto.")
    try:
        raiz = ET.fromstring(xml)
    except Exception:
        raise ValueError("El contenido del .docx no se puede leer.")
    parrafos = []
    for p in raiz.iter():
        if _local(p.tag) != "p":
            continue
        trozos = []
        for el in p.iter():
            nombre = _local(el.tag)
            if nombre == "t":
                trozos.append(el.text or "")
            elif nombre == "tab":
                trozos.append("\t")
            elif nombre in ("br", "cr"):
                trozos.append("\n")
        texto_p = "".join(trozos).strip()
        if texto_p:
            parrafos.append(texto_p)
    if not parrafos:
        raise ValueError(
            "El documento .docx no contiene texto extraíble "
            "(¿archivo vacío?).")
    return "\n\n".join(parrafos), titulo


def _titulo_epub(datos):
    """Títol dc:title de l'OPF, si el llibre el declara. Si no, None."""
    try:
        with zipfile.ZipFile(io.BytesIO(datos)) as z:
            nombres = z.namelist()
            opf = next((n for n in nombres
                        if n.lower().endswith(".opf")), None)
            if not opf:
                return None
            raiz = ET.fromstring(z.read(opf))
            for el in raiz.iter():
                if _local(el.tag) == "title" and (el.text or "").strip():
                    return el.text.strip()
    except Exception:
        return None
    return None


def _texto_pdf(datos):
    """PDF amb el motor de la casa (pypdfium2, si no pypdf), com app.py.

    Sense motor instal·lat o sense capa de text (escanejat), error clar:
    mai un text buit fingit. L'OCR és feina d'app.py, no d'aquí.
    """
    paginas = None
    try:
        import pypdfium2 as _pdfium
        doc = _pdfium.PdfDocument(io.BytesIO(datos))
        try:
            paginas = []
            for pagina in doc:
                tp = pagina.get_textpage()
                try:
                    paginas.append(tp.get_text_bounded() or "")
                except Exception:
                    paginas.append("")
                finally:
                    tp.close()
        finally:
            doc.close()
    except Exception:
        paginas = None
    if paginas is None:
        try:
            from pypdf import PdfReader
            lector = PdfReader(io.BytesIO(datos))
            if getattr(lector, "is_encrypted", False):
                try:
                    lector.decrypt("")
                except Exception:
                    pass
            paginas = []
            for pagina in lector.pages:
                try:
                    paginas.append(pagina.extract_text() or "")
                except Exception:
                    paginas.append("")
        except ImportError:
            raise ValueError(
                "No se puede leer el .pdf en este entorno: falta el "
                "motor de PDF (pypdfium2 o pypdf, en requirements.txt).")
        except Exception:
            raise ValueError(
                "No se pudo leer el .pdf (¿está corrupto, incompleto o "
                "protegido con contraseña?).")
    texto = "\n".join(paginas).strip()
    if len(texto) < 200:
        raise ValueError(
            "El .pdf no contiene texto extraíble suficiente: parece un "
            "PDF escaneado; súbelo por la carga normal de documentos "
            "para que lo lea el OCR.")
    return texto


def extraer_texto(origen, nombre=None):
    """Text d'un DOCX/EPUB/PDF/TXT/MD des d'una ruta o des de bytes.

    Retorna {texto, formato, titulo_detectado, caracteres, truncado,
    huella}. Llança ValueError amb el motiu concret si el fitxer és
    corrupte, buit o d'un format no suportat. L'EPUB reutilitza
    `formatos_texto` (índex/portada fora, pròleg conservat).
    """
    if isinstance(origen, (bytes, bytearray)):
        datos = bytes(origen)
        nombre = nombre or ""
    else:
        ruta = str(origen)
        nombre = nombre or os.path.basename(ruta)
        with open(ruta, "rb") as f:
            datos = f.read()
    ext = os.path.splitext(str(nombre))[1].lower()
    titulo = None
    if ext in (".txt", ".md", ".markdown"):
        try:
            texto = datos.decode("utf-8-sig")
        except UnicodeDecodeError:
            # Manuscrits vells en cp1252/latin-1: es llegeixen igual,
            # però queda dit a `codificacion`, no es fingeix UTF-8.
            texto = datos.decode("cp1252", errors="replace")
            codificacion = "cp1252"
        else:
            codificacion = "utf-8"
        formato = "txt" if ext == ".txt" else "md"
    elif ext == ".docx":
        texto, titulo = _texto_docx(datos)
        formato, codificacion = "docx", None
    elif ext == ".pdf":
        # Prova real 2026-12-23: Consumo/Esa página final són PDF i el
        # llibre sencer els rebutjava; la ruta d'app.py els acceptava
        # per altres vies. Mateix motor que app.py, sense xarxa.
        texto = _texto_pdf(datos)
        formato, codificacion = "pdf", None
    elif ext == ".epub":
        # formatos_texto accepta un file-like: el mateix lector de la
        # casa, sense escriure cap temporal.
        texto = formatos_texto.texto_de_documento(io.BytesIO(datos), ".epub")
        titulo = _titulo_epub(datos)
        formato, codificacion = "epub", None
    else:
        raise ValueError(
            "Formato no soportado para el libro completo: %s "
            "(se admite .docx, .epub, .pdf, .txt y .md)." % (ext or nombre))
    truncado = False
    marca = "… (documento truncado por tamaño)"
    if texto.rstrip().endswith(marca):
        truncado = True
        texto = texto.rstrip()[: -len(marca)].rstrip()
    if len(texto) > MAX_CARACTERES_LIBRO:
        texto = texto[:MAX_CARACTERES_LIBRO]
        truncado = True
    if not texto.strip():
        raise ValueError("El documento no contiene texto extraíble.")
    return {
        "texto": texto,
        "formato": formato,
        "titulo_detectado": titulo,
        "caracteres": len(texto),
        "truncado": truncado,
        "codificacion": codificacion,
        "huella": _huella(texto),
    }


# ─────────────────────────────────────────────────────────────────────
# Divisió en seccions: índex/pròleg separats del cos, capítols numerats
# ─────────────────────────────────────────────────────────────────────
_ORDINALES = {}
for _tabla in (
    {"primer": 1, "primera": 1, "segon": 2, "segona": 2, "tercer": 3,
     "tercera": 3, "quart": 4, "quarta": 4, "cinquè": 5, "cinquena": 5,
     "sisè": 6, "sisena": 6, "setè": 7, "setena": 7, "vuitè": 8,
     "vuitena": 8, "novè": 9, "novena": 9, "desè": 10, "desena": 10,
     "onzè": 11, "dotzè": 12},
    {"primero": 1, "primera": 1, "segundo": 2, "segunda": 2,
     "tercero": 3, "tercera": 3, "cuarto": 4, "cuarta": 4, "quinto": 5,
     "quinta": 5, "sexto": 6, "sexta": 6, "séptimo": 7, "séptima": 7,
     "octavo": 8, "octava": 8, "noveno": 9, "novena": 9, "décimo": 10,
     "décima": 10, "undécimo": 11, "duodécimo": 12},
    {"first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5,
     "sixth": 6, "seventh": 7, "eighth": 8, "ninth": 9, "tenth": 10,
     "eleventh": 11, "twelfth": 12},
):
    _ORDINALES.update(_tabla)
_RE_ORDINAL = "|".join(sorted((re.escape(k) for k in _ORDINALES),
                              key=len, reverse=True))
_RE_ROMANO = r"[IVXLCDM]{1,7}"
_RE_CARDINAL = "|".join(sorted(
    (re.escape(k) for k in _NUMEROS if _NUMEROS[k] <= 31),
    key=len, reverse=True))
_RE_NUM_CAP = r"(?:\d{1,3}|%s|%s|%s)" % (
    _RE_ROMANO, _RE_ORDINAL, _RE_CARDINAL)

_RE_CAPITULO = re.compile(
    r"^(?i:cap[íi]tulo|cap[íi]tol|chapter|cap\.)\s+"
    r"(?P<num>\d{1,3}|%s|(?i:%s|%s))\b\s*(?:[:.\-—–]\s*)?(?P<titulo>.*)$"
    % (_RE_ROMANO, _RE_ORDINAL, _RE_CARDINAL))
# Acte de teatre com a secció (Guimerà: «## Acte primer»): l'acte és
# la unitat natural per a l'assessor; les escenes no fragmenten.
_RE_ACTO = re.compile(
    r"^(?i:acto|acte|act)\s+"
    r"(?P<num>\d{1,2}|%s|(?i:%s))\b\s*(?:[:.\-—–]\s*)?(?P<titulo>.*)$"
    % (_RE_ROMANO, _RE_ORDINAL))
_RE_PARTE = re.compile(
    r"^(?i:parte|part)\s+"
    r"(?P<num>\d{1,3}|%s|(?i:%s))\b\s*(?:[:.\-—–]\s*)?(?P<titulo>.*)$"
    % (_RE_ROMANO, _RE_ORDINAL))
_RE_SECCION_NOMBRADA = re.compile(
    r"^(?P<nombre>índice|indice|índex|index|contenido|contingut|contents|"
    r"tabla de contenidos|taula de continguts|table of contents|"
    r"prólogo|prologo|pròleg|prologue|prefacio|prefaci|preface|"
    r"introducción|introducció|introduction|"
    r"epílogo|epilogo|epíleg|epilogue|"
    r"dedicatoria|dedicatòria|dedication|"
    r"agradecimientos|agraïments|acknowledgements|acknowledgments|"
    r"nota del autor|nota de l'autor|author'?s note|"
    r"apéndice|apèndix|appendix|"
    r"sobre el autor|sobre l'autor|about the author|"
    r"biografía del autor|biografia de l'autor|"
    r"bibliografía|bibliografia|bibliography|"
    r"referencias|referències|references)\b\s*(?:[:.\-—–]\s*)?(?P<titulo>.*)$",
    re.I)
_TIPO_NOMBRADA = {
    "índice": "indice", "indice": "indice", "índex": "indice",
    "index": "indice", "contenido": "indice", "contingut": "indice",
    "contents": "indice", "tabla de contenidos": "indice",
    "taula de continguts": "indice", "table of contents": "indice",
    "prólogo": "prologo", "prologo": "prologo", "pròleg": "prologo",
    "prologue": "prologo", "prefacio": "prologo", "prefaci": "prologo",
    "preface": "prologo", "introducción": "prologo",
    "introducció": "prologo", "introduction": "prologo",
    "epílogo": "epilogo", "epilogo": "epilogo", "epíleg": "epilogo",
    "epilogue": "epilogo",
    "dedicatoria": "preliminar", "dedicatòria": "preliminar",
    "dedication": "preliminar", "agradecimientos": "preliminar",
    "agraïments": "preliminar", "acknowledgements": "preliminar",
    "acknowledgments": "preliminar", "nota del autor": "preliminar",
    "nota de l'autor": "preliminar", "author's note": "preliminar",
    "authors note": "preliminar", "apéndice": "preliminar",
    "apèndix": "preliminar", "appendix": "preliminar",
    # Material final (bio/bibliografia): no és cos; Esa página final
    # el duia dins l'últim capítol i disparava un avís de veu fals
    # (passat narratiu -> present de la bio) i el cognom de l'autor
    # com a variant d'un personatge.
    "sobre el autor": "preliminar", "sobre l'autor": "preliminar",
    "about the author": "preliminar",
    "biografía del autor": "preliminar",
    "biografia de l'autor": "preliminar",
    "bibliografía": "preliminar", "bibliografia": "preliminar",
    "bibliography": "preliminar", "referencias": "preliminar",
    "referències": "preliminar", "references": "preliminar",
}
# Entrada d'índex: «Capítulo 3 .... 45» / «Capítulo 3 45». No és un
# encapçalament del cos encara que s'hi assembli.
# Amb punts de guia repetits («Capítulo 17 — Todo o nada ………. 192»,
# Esa página final): un sol «…» no bastava i l'entrada es convertia
# en un capítol espuri de 14 paraules abans del capítol 1.
_RE_ENTRADA_INDICE = re.compile(r"(?:[.…·]{2,}|\s{2,})\s*\d{1,4}\s*$")
# Numeració sola: «3», «III», «3. La casa», «3 — La casa» en línia pròpia.
_RE_NUMERO_SOLO = re.compile(
    r"^(?P<num>\d{1,3}|%s)(?:\s*[.\-—–:]\s*(?P<titulo>.+?))?\s*[.]?$"
    % _RE_ROMANO)

_ROMANOS = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100, "D": 500, "M": 1000}


def _valor_romano(texto):
    total, previo = 0, 0
    for c in reversed(str(texto).upper()):
        if c not in _ROMANOS:
            return None
        v = _ROMANOS[c]
        total = total - v if v < previo else total + v
        previo = max(previo, v)
    return total or None


def _numero_capitulo(texto):
    t = str(texto or "").strip().lower()
    if t.isdigit():
        return int(t)
    if t in _ORDINALES:
        return _ORDINALES[t]
    if t in _NUMEROS:
        return _NUMEROS[t]
    return _valor_romano(t)


def _lineas(texto):
    """Línies amb posicions: (inicio, fin_sense_salt, contingut)."""
    salida, pos = [], 0
    for linea in texto.splitlines(True):
        sin_salto = linea.rstrip("\r\n")
        salida.append((pos, pos + len(sin_salto), sin_salto))
        pos += len(linea)
    return salida


def _es_encabezado_nombrado(limpia, m):
    """«Índice», «Contents», «Prólogo: ...» sí; una frase de prosa que
    comença «contenido era...» no. El títol extra ha de ser curt i no
    començar en minúscula com una continuació de frase, llevat que la
    línia sencera sigui curta i sense puntuació de frase."""
    titulo = (m.group("titulo") or "").strip()
    if not titulo:
        return True
    if len(limpia) <= 45 and not limpia.endswith((",", ";")):
        return True
    # Amb separador explícit («Prólogo: la casa») i títol breu.
    resto = limpia[m.end("nombre"):]
    if resto[:1] in (":", ".", "-", "—", "–") and len(titulo) <= 60 \
            and not titulo.endswith((",", ";")):
        return True
    return False


def _encabezado(linea):
    """Classifica una línia com a encapçalament, o None.

    Retorna (tipo, numero, titulo_extra, confianza). Un encapçalament
    és una línia curta; una frase de prosa que comença «Capítulo 3 era…»
    no ho és (massa llarga o amb puntuació de frase).
    """
    limpia = linea.strip().lstrip("#").strip()
    if not limpia or len(limpia) > 110:
        return None
    if _RE_ENTRADA_INDICE.search(limpia):
        return None
    m = _RE_CAPITULO.match(limpia)
    if m:
        return ("capitulo", _numero_capitulo(m.group("num")),
                (m.group("titulo") or "").strip(" .:-—–"), 0.95)
    m = _RE_PARTE.match(limpia)
    if m and len(limpia) <= 70 and not limpia.endswith((",", ";")):
        return ("parte", _numero_capitulo(m.group("num")),
                (m.group("titulo") or "").strip(" .:-—–"), 0.9)
    m = _RE_ACTO.match(limpia)
    if m and len(limpia) <= 60:
        return ("capitulo", _numero_capitulo(m.group("num")),
                limpia, 0.9)
    m = _RE_SECCION_NOMBRADA.match(limpia)
    if m and len(limpia) <= 80 and _es_encabezado_nombrado(limpia, m):
        tipo = _TIPO_NOMBRADA.get(m.group("nombre").lower())
        if tipo:
            return (tipo, None,
                    (m.group("titulo") or "").strip(" .:-—–"), 0.9)
    return None


def dividir_en_secciones(texto):
    """Divideix el llibre en seccions amb posicions exactes al text.

    Cada secció: {indice, tipo, titulo, numero, parte, inicio, fin,
    caracteres, palabras, analizable, en_cuerpo, confianza, certeza}.
    Tipus: indice | prologo | parte | capitulo | epilogo | preliminar |
    sin_titulo. L'índex i les parts no s'analitzen (andamiatge); el
    pròleg s'analitza però queda marcat fora del cos. Si no hi ha cap
    encapçalament reconeixible, tot el llibre és una sola secció
    `sin_titulo` amb confiança baixa: no s'inventen capítols.
    """
    texto = str(texto or "")
    lineas = _lineas(texto)

    # Candidats forts (Capítol/Capítulo/Chapter, Part, seccions amb nom).
    fuertes = {}
    for i, (_, _, contenido) in enumerate(lineas):
        enc = _encabezado(contenido)
        if enc:
            fuertes[i] = enc

    # Numeració sola: només si forma una seqüència creixent (1, 2, 3…)
    # en línies pròpies envoltades de blanc. Una xifra sola enmig de la
    # prosa no obre capítol.
    def _vecina_blanca(i, paso):
        j = i + paso
        return j < 0 or j >= len(lineas) or not lineas[j][2].strip()

    solos = []
    for i, (_, _, contenido) in enumerate(lineas):
        if i in fuertes:
            continue
        limpia = contenido.strip().lstrip("#").strip()
        m = _RE_NUMERO_SOLO.match(limpia)
        if not m or len(limpia) > 80:
            continue
        if not (_vecina_blanca(i, -1) and _vecina_blanca(i, 1)):
            continue
        titulo = (m.group("titulo") or "").strip()
        if titulo and (len(titulo) > 70 or titulo.endswith((".", ",", ";"))):
            continue
        solos.append((i, _numero_capitulo(m.group("num")), titulo))
    aceptados_solos = {}
    if solos:
        numeros = [n for _, n, _ in solos if n is not None]
        # Prova real 2026-12-23 (Consumo del pensar, PDF): els números
        # de pàgina (1, 5, 7, 9, 10… amb salts i ~110 paraules entre
        # ells) es van convertir en 74 «capítols» falsos. Un capítol
        # numerat de debò és consecutiu (1, 2, 3…) i té cos: mediana
        # de paraules entre numeracions >= 100 (Consumo: ~72). Si no, no s'inventen
        # capítols: el document queda com una secció sense títol.
        pasos = [b - a for a, b in zip(numeros, numeros[1:])]
        consecutiva = bool(pasos) and sum(
            1 for paso in pasos if paso == 1) >= 0.8 * len(pasos)
        inicios = [lineas[i][0] for i, _, _ in solos]
        cuerpos = [len(_PALABRA.findall(texto[a:b]))
                   for a, b in zip(inicios, inicios[1:] + [len(texto)])]
        cuerpos_ordenados = sorted(cuerpos)
        mediana = (cuerpos_ordenados[len(cuerpos_ordenados) // 2]
                   if cuerpos_ordenados else 0)
        secuencia = (len(numeros) >= 2
                     and numeros == sorted(numeros)
                     and len(set(numeros)) == len(numeros)
                     and numeros[0] <= 2
                     and consecutiva and mediana >= 100)
        # Amb capítols forts ja detectats, la numeració sola és soroll.
        hay_capitulos = any(e[0] == "capitulo" for e in fuertes.values())
        if secuencia and not hay_capitulos:
            for i, n, titulo in solos:
                aceptados_solos[i] = ("capitulo", n, titulo, 0.75)

    candidatos = dict(fuertes)
    candidatos.update(aceptados_solos)

    # Recorregut seqüencial: dins de l'índex, les línies «Capítulo 1»
    # són entrades, no el cos. Només s'hi surt quan després de
    # l'encapçalament ve prosa de debò (línia llarga) o un pròleg/part.
    cortes = []  # (índex de línia, tipo, numero, titulo_extra, confianza)
    en_indice = False
    orden_candidatos = sorted(candidatos)
    for pos_c, i in enumerate(orden_candidatos):
        tipo, numero, titulo_extra, confianza = candidatos[i]
        if en_indice and tipo == "capitulo":
            # Prova real 2026-12-23 (El vuelo DOCX i Esa página final
            # PDF): després de «Capítulo N» hi ha títol curt i línies
            # en blanc; la finestra antiga de 3 línies no veia prosa i
            # el llibre sencer quedava dins de l'índex (88.245 paraules
            # d'«Índice provisional», 0 capítols, assessor «net» fals).
            # Ara: prosa = línia llarga (>70) que no sigui encapçalament
            # dins les 20 línies següents, o cos llarg fins al següent
            # candidat (>25 línies o >120 paraules): una entrada
            # d'índex té el següent candidat a poques línies.
            siguientes = [lineas[j][2].strip()
                          for j in range(i + 1, min(len(lineas), i + 21))
                          if lineas[j][2].strip()]
            prosa = any(len(s) > 70 and not _encabezado(s)
                        for s in siguientes)
            if not prosa and pos_c + 1 < len(orden_candidatos):
                j = orden_candidatos[pos_c + 1]
                cuerpo = texto[lineas[i][1]:lineas[j][0]]
                prosa = (j - i > 25
                         or len(_PALABRA.findall(cuerpo)) > 120)
            if not prosa and pos_c + 1 >= len(orden_candidatos):
                prosa = len(_PALABRA.findall(
                    texto[lineas[i][1]:])) > 120
            if not prosa:
                continue  # entrada d'índex, no capítol
            en_indice = False
        elif tipo == "indice":
            en_indice = True
        elif tipo in ("prologo", "parte", "preliminar"):
            en_indice = False
        cortes.append((i, tipo, numero, titulo_extra, confianza))

    secciones = []

    def _anadir(tipo, titulo, numero, parte, inicio, fin,
                confianza, certeza):
        trozo = texto[inicio:fin]
        if not trozo.strip() and secciones:
            return
        analizable = tipo in ("capitulo", "prologo", "epilogo",
                              "sin_titulo") or (
            tipo == "preliminar" and len(trozo.strip()) > 3000)
        secciones.append({
            "indice": len(secciones),
            "tipo": tipo,
            "titulo": titulo,
            "numero": numero,
            "parte": parte,
            "inicio": inicio,
            "fin": fin,
            "caracteres": fin - inicio,
            "palabras": len(_PALABRA.findall(trozo)),
            "analizable": bool(analizable and trozo.strip()),
            "en_cuerpo": tipo in ("capitulo", "epilogo", "sin_titulo"),
            "confianza": confianza,
            "certeza": certeza,
        })

    if not cortes:
        _anadir("sin_titulo", "", None, None, 0, len(texto), 0.4, "dudosa")
        return secciones

    parte_actual = None
    # Material abans del primer encapçalament.
    primer_inicio = lineas[cortes[0][0]][0]
    if texto[:primer_inicio].strip():
        largo = len(texto[:primer_inicio].strip())
        # Curt: portada/preliminar. Llarg: pot ser un pròleg o capítol
        # sense títol; s'analitza marcat dubtós, no es llença.
        _anadir("preliminar", "", None, None, 0, primer_inicio,
                0.6 if largo > 3000 else 0.8,
                "dudosa" if largo > 3000 else "inferida")

    for pos, (i, tipo, numero, titulo_extra, confianza) in enumerate(cortes):
        inicio = lineas[i][0]
        fin = (lineas[cortes[pos + 1][0]][0]
               if pos + 1 < len(cortes) else len(texto))
        titulo_linea = lineas[i][2].strip().lstrip("#").strip()
        titulo = titulo_linea
        if tipo == "capitulo" and not titulo_extra:
            # «Capítulo 1» i a la línia següent el títol curt.
            for j in range(i + 1, min(len(lineas), i + 3)):
                candidata = lineas[j][2].strip()
                if not candidata:
                    continue
                if (len(candidata) <= 70
                        and not candidata.endswith((".", ",", ";", ":", "…"))
                        and candidata[:1].isupper()):
                    titulo = "%s: %s" % (titulo_linea, candidata)
                break
        if tipo == "parte":
            parte_actual = titulo
        _anadir(tipo, titulo, numero,
                parte_actual if tipo != "parte" else None,
                inicio, fin, confianza,
                "explicita" if confianza >= 0.9 else "inferida")
    # Índex que s'empassa el llibre: «Contents/INDICE» i cap capítol
    # reconeixible després (Alice, Allen, Quiroga a Gutenberg: el cos
    # sencer quedava no analitzable i l'assessor deia «net» fals).
    # Un índex real no és el 25 % del llibre: si ho és i no hi ha
    # capítols, és cos mal etiquetat i s'analitza com a sense títol.
    if any(sec["tipo"] == "capitulo" and sec["palabras"] > 500
           for sec in secciones):
        secciones = [sec for sec in secciones
                     if not (sec["tipo"] == "capitulo"
                             and sec["palabras"] < 50)]
    total_palabras = sum(sec["palabras"] for sec in secciones) or 1
    hay_capitulos = any(sec["tipo"] == "capitulo" for sec in secciones)
    if not hay_capitulos:
        for sec in secciones:
            if sec["tipo"] == "indice" and sec["palabras"] > max(
                    1500, 0.25 * total_palabras):
                sec["tipo"] = "sin_titulo"
                sec["analizable"] = True
                sec["en_cuerpo"] = True
                sec["confianza"] = 0.4
                sec["certeza"] = "dudosa"
    for idx, seccion in enumerate(secciones):
        seccion["indice"] = idx
    return secciones


# ─────────────────────────────────────────────────────────────────────
# Estat d'importació: serialitzable, pausa/represa, parcials conservats
# ─────────────────────────────────────────────────────────────────────
def crear_estado(texto, idioma=None, titulo=None, formato=None,
                 truncado=False):
    """Crea l'estat inicial des del text sencer. Retorna (estat, error).

    L'estat conté el text complet i les seccions detectades: és tot el
    que cal per pausar, desar en JSON i reprendre sense el fitxer.
    """
    texto = str(texto or "")
    if len(texto.strip()) < _MIN_CAPITULO:
        return None, "El libro es demasiado corto para analizarlo."
    if len(texto) > MAX_CARACTERES_LIBRO:
        return None, ("El libro supera el máximo local de %d caracteres."
                      % MAX_CARACTERES_LIBRO)
    idioma = str(idioma or "").strip().lower() or None
    if idioma and idioma not in IDIOMAS_SOPORTADOS:
        return None, "Idioma no soportado: se admite ca, es o en."
    deteccion = idiomas.detectar(texto)
    detectado = deteccion.get("principal")
    if not idioma:
        if detectado not in IDIOMAS_SOPORTADOS:
            return None, (
                "No he podido determinar si el libro está en catalán, "
                "castellano o inglés. Elige el idioma y vuelve a "
                "intentarlo.")
        idioma = detectado
    secciones = dividir_en_secciones(texto)
    for seccion in secciones:
        seccion["estado"] = ("pendiente" if seccion["analizable"]
                             else "omitido")
        seccion["error"] = None
    estado = {
        "version": VERSION_ESTADO,
        "motor": MOTOR,
        "titulo": str(titulo or "").strip(),
        "formato": formato,
        "truncado": bool(truncado),
        "idioma": idioma,
        "idioma_detectado": detectado,
        "confianza_idioma": deteccion.get("confianza", 0.0),
        "huella": _huella(texto),
        "caracteres": len(texto),
        "palabras": len(_PALABRA.findall(texto)),
        "texto": texto,
        "secciones": secciones,
        "resultados": {},   # str(indice de secció) -> resultat per capítol
    }
    return estado, None


def crear_estado_desde_archivo(origen, nombre=None, idioma=None,
                               titulo=None):
    """`extraer_texto` + `crear_estado`. Retorna (estat, error)."""
    try:
        extraido = extraer_texto(origen, nombre)
    except (ValueError, OSError) as e:
        return None, str(e)
    return crear_estado(
        extraido["texto"], idioma=idioma,
        titulo=titulo or extraido["titulo_detectado"] or "",
        formato=extraido["formato"], truncado=extraido["truncado"])


def progreso(estado):
    """Progrés real: capítols fets/total, errors i parcial conservat."""
    analizables = [s for s in estado["secciones"] if s["analizable"]]
    completados = [s for s in analizables if s["estado"] == "completado"]
    errores = [s for s in analizables if s["estado"] == "error"]
    pendientes = [s for s in analizables if s["estado"] == "pendiente"]
    total = len(analizables)
    procesados = len(completados) + len(errores)
    return {
        "capitulos_total": total,
        "capitulos_completados": len(completados),
        "capitulos_procesados": procesados,
        "capitulos_pendientes": len(pendientes),
        "capitulos_con_error": len(errores),
        "porcentaje": (round(100.0 * procesados / total, 1)
                       if total else 100.0),
        "completo": not pendientes,
        "errores": [{"capitulo": s["indice"], "titulo": s["titulo"],
                     "error": s["error"]} for s in errores],
        "secciones": len(estado["secciones"]),
        "palabras": estado["palabras"],
    }


def _bloques(texto_capitulo):
    """Blocs <= _MAX_BLOQUE tallats per paràgrafs: [(inicio, texto)].

    Un paràgraf sol més llarg que el bloc es talla per frases; mai es
    retorna un bloc que `analizar_capitulo` hagi de rebutjar per llarg.
    """
    if len(texto_capitulo) <= _MAX_BLOQUE:
        return [(0, texto_capitulo)]
    unidades = []  # (inicio, fin) de paràgrafs o trossos de paràgraf
    pos = 0
    for parrafo in texto_capitulo.split("\n"):
        ini, fin = pos, pos + len(parrafo)
        while fin - ini > _MAX_BLOQUE:
            corte = texto_capitulo.rfind(". ", ini, ini + _MAX_BLOQUE)
            corte = corte + 1 if corte > ini else ini + _MAX_BLOQUE
            unidades.append((ini, corte))
            ini = corte
        if fin > ini:
            unidades.append((ini, fin))
        pos = fin + 1
    bloques, ini_bloque, fin_bloque = [], None, None
    for ini, fin in unidades:
        if ini_bloque is None:
            ini_bloque, fin_bloque = ini, fin
        elif fin - ini_bloque <= _MAX_BLOQUE:
            fin_bloque = fin
        else:
            bloques.append((ini_bloque,
                            texto_capitulo[ini_bloque:fin_bloque]))
            ini_bloque, fin_bloque = ini, fin
    if ini_bloque is not None:
        bloques.append((ini_bloque, texto_capitulo[ini_bloque:fin_bloque]))
    # Un últim bloc massa curt s'enganxa a l'anterior si hi cap a la
    # llesca 1 (60.000); si no, queda sol i l'error es diu tal qual.
    if len(bloques) > 1 and len(bloques[-1][1].strip()) < _MIN_CAPITULO \
            and len(bloques[-2][1]) + len(bloques[-1][1]) <= 59000:
        ini_prev, trozo_prev = bloques[-2]
        bloques[-2:] = [(ini_prev, trozo_prev + bloques[-1][1])]
    return bloques


def _analizar_seccion(estado, seccion):
    """Analitza una secció amb el motor de la llesca 1, bloc a bloc.

    Retorna el resultat per capítol (propostes amb proves ja en
    posicions de capítol i globals) o llança ValueError amb el motiu.
    """
    texto_cap = estado["texto"][seccion["inicio"]:seccion["fin"]]
    if len(texto_cap.strip()) < _MIN_CAPITULO:
        raise ValueError(
            "Capítulo demasiado corto para analizarlo (%d caracteres)."
            % len(texto_cap.strip()))
    entidades, escenas, rechazadas = {}, [], 0
    voz_votos = {"persona": {}, "tiempo": {}}
    palabras = 0
    for ini_bloque, bloque in _bloques(texto_cap):
        if ini_bloque == 0:
            # L'encapçalament («Capítulo 2») no és prosa: es buida
            # conservant la longitud, perquè totes les posicions i
            # proves segueixin sent exactes sobre el text original.
            primera, sep, resto = bloque.partition("\n")
            if sep and _encabezado(primera):
                bloque = " " * len(primera) + sep + resto
        analisis, error = importacion_escritor.analizar_capitulo(
            bloque, estado["idioma"])
        if error:
            raise ValueError(error)
        palabras += analisis["palabras"]
        rechazadas += analisis["rechazadas_sin_prueba"]
        for campo in ("persona", "tiempo"):
            valor = analisis["voz_tiempo"].get(campo)
            if valor:
                voz_votos[campo][valor] = (
                    voz_votos[campo].get(valor, 0) + analisis["palabras"])
        for p in analisis["propuestas"]:
            pruebas = [_prueba(estado, seccion,
                               ini_bloque + pr["inicio"],
                               ini_bloque + pr["fin"])
                       for pr in p["pruebas"]]
            if p["tipo"] == "escena":
                datos = dict(p["datos"])
                datos["inicio"] += ini_bloque
                datos["fin"] += ini_bloque
                datos["inicio_global"] = seccion["inicio"] + datos["inicio"]
                datos["fin_global"] = seccion["inicio"] + datos["fin"]
                datos["capitulo"] = seccion["indice"]
                escenas.append({
                    "tipo": "escena", "datos": datos,
                    "confianza": p["confianza"], "origen": p["origen"],
                    "certeza": "candidato", "certeza_dato": "inferida",
                    "capitulo": seccion["indice"], "pruebas": pruebas,
                })
            else:
                clave = (p["tipo"], _plegar(p["datos"]["nombre"]))
                previa = entidades.get(clave)
                if previa is None:
                    datos = dict(p["datos"])
                    datos.pop("ficha", None)
                    entidades[clave] = {
                        "tipo": p["tipo"], "datos": datos,
                        "confianza": p["confianza"], "origen": p["origen"],
                        "certeza": "candidato",
                        "capitulo": seccion["indice"], "pruebas": pruebas,
                    }
                else:
                    previa["datos"]["apariciones"] = (
                        previa["datos"].get("apariciones", 0)
                        + p["datos"].get("apariciones", 0))
                    vistos = {pr["inicio_global"]
                              for pr in previa["pruebas"]}
                    for pr in pruebas:
                        if pr["inicio_global"] not in vistos \
                                and len(previa["pruebas"]) < 5:
                            previa["pruebas"].append(pr)
                    previa["confianza"] = max(previa["confianza"],
                                              p["confianza"])
                    if "edad" in p["datos"] \
                            and "edad" not in previa["datos"]:
                        previa["datos"]["edad"] = p["datos"]["edad"]
    voz = {}
    for campo, votos in voz_votos.items():
        voz[campo] = (max(votos, key=votos.get) if votos else None)
    return {
        "capitulo": seccion["indice"],
        "titulo": seccion["titulo"],
        "tipo_seccion": seccion["tipo"],
        "palabras": palabras,
        "voz_tiempo": voz,
        "entidades": sorted(entidades.values(),
                            key=lambda e: (-e["datos"].get("apariciones", 0),
                                           e["datos"]["nombre"])),
        "escenas": escenas,
        "rechazadas_sin_prueba": rechazadas,
    }


def procesar(estado, max_capitulos=None, reintentar_errores=False):
    """Processa fins a `max_capitulos` seccions pendents (o totes).

    Funció pura: no muta l'estat d'entrada, retorna un estat nou
    JSON-serialitzable. Un capítol que falla queda marcat `error` amb
    el motiu i la resta continua; els resultats parcials es conserven
    a `resultados`. Pausa = desar l'estat; represa = tornar a cridar
    `procesar` amb l'estat desat. Amb `reintentar_errores`, els
    capítols en error tornen a la cua.
    """
    nuevo = copy.deepcopy(estado)
    if reintentar_errores:
        for seccion in nuevo["secciones"]:
            if seccion["analizable"] and seccion["estado"] == "error":
                seccion["estado"] = "pendiente"
                seccion["error"] = None
    hechos = 0
    for seccion in nuevo["secciones"]:
        if max_capitulos is not None and hechos >= max_capitulos:
            break
        if not seccion["analizable"] or seccion["estado"] != "pendiente":
            continue
        hechos += 1
        try:
            resultado = _analizar_seccion(nuevo, seccion)
        except Exception as e:  # un capítol no tomba el llibre
            seccion["estado"] = "error"
            seccion["error"] = str(e)
            nuevo["resultados"].pop(str(seccion["indice"]), None)
        else:
            seccion["estado"] = "completado"
            seccion["error"] = None
            nuevo["resultados"][str(seccion["indice"])] = resultado
    return nuevo


def serializar_estado(estado):
    """Estat -> JSON (per desar la pausa on decideixi el coordinador)."""
    return json.dumps(estado, ensure_ascii=False)


def deserializar_estado(dades):
    """JSON/dict -> estat validat. Llança ValueError si no quadra."""
    estado = json.loads(dades) if isinstance(dades, str) else dades
    if not isinstance(estado, dict) \
            or estado.get("version") != VERSION_ESTADO \
            or not isinstance(estado.get("texto"), str) \
            or not isinstance(estado.get("secciones"), list) \
            or not isinstance(estado.get("resultados"), dict):
        raise ValueError("Estado de importación no válido.")
    if estado.get("huella") != _huella(estado["texto"]):
        raise ValueError(
            "El estado no cuadra con su texto (huella distinta): "
            "no se reanuda a ciegas.")
    return estado


# ─────────────────────────────────────────────────────────────────────
# Consolidació (Fase 3): univers sense duplicats, amb evidència exacta
# ─────────────────────────────────────────────────────────────────────
_RE_FRASE = re.compile(r"[^.!?…\n]+(?:[.!?…]+[»\"”']?|$)", re.M)


def _frases(texto_cap):
    """Frases (inicio, fin, texto) d'un capítol, posicions exactes."""
    salida = []
    for m in _RE_FRASE.finditer(texto_cap):
        trozo = m.group(0)
        ini = m.start() + (len(trozo) - len(trozo.lstrip()))
        fin = m.start() + len(trozo.rstrip())
        if fin - ini >= 3 and _PALABRA.search(texto_cap[ini:fin]):
            salida.append((ini, fin, texto_cap[ini:fin]))
    return salida


_PATRONES_NOMBRE = {}


def _patron_nombre(nombre):
    patron = _PATRONES_NOMBRE.get(nombre)
    if patron is None:
        patron = re.compile(r"(?<![\wÀ-ÿ])%s(?![\wÀ-ÿ])"
                            % re.escape(nombre))
        if len(_PATRONES_NOMBRE) < 512:
            _PATRONES_NOMBRE[nombre] = patron
    return patron


def _ocurrencias(texto_cap, nombre):
    """Posicions exactes del nom (tal com s'escriu) dins del capítol."""
    if nombre not in texto_cap:
        return []
    return [(m.start(), m.end())
            for m in _patron_nombre(nombre).finditer(texto_cap)]


def _seccion(estado, indice):
    return estado["secciones"][indice]


def _texto_cap(estado, seccion):
    return estado["texto"][seccion["inicio"]:seccion["fin"]]


def _capitulos_procesados(estado):
    return [s for s in estado["secciones"]
            if str(s["indice"]) in estado["resultados"]]


# Edats explícites: «Andrea, de 19 años», «Andrea tenía diecinueve años»,
# «l'Andrea té 19 anys», «Andrea was nineteen years old», «cumplió 20 años»
# (aquesta última es marca com a aniversari, no com a edat vigent segura).
_RE_EDAD = re.compile(
    r"(?P<num>%s)\s+(?:años|anys|years?(?:\s+old)?)\b" % _RE_NUMERO_PALABRA,
    re.I)
_RE_CUMPLE = re.compile(
    r"\b(?:cumpli[oó]|compl[ií]|cumple|compleix|turned|turns)\b", re.I)


def _edades_en_frase(frase):
    """[(edad, es_aniversario, inicio, fin)] d'una frase, o buit."""
    salida = []
    for m in _RE_EDAD.finditer(frase):
        # «hace tres años» / «fa tres anys» és durada, no edat.
        antes = frase[max(0, m.start() - 14):m.start()].lower()
        if re.search(r"\b(?:hace|fa|después de|despres de|després de|"
                     r"durante|durant|for)\s*$", antes):
            continue
        if re.search(r"\b(?:después|després|later|ago|antes|abans)\b",
                     frase[m.end():m.end() + 16].lower()):
            continue
        valor = _valor_numero(m.group("num"))
        if valor is None or not (0 < valor < 130):
            continue
        salida.append((valor, bool(_RE_CUMPLE.search(frase)),
                       m.start(), m.end()))
    return salida


_COPULA = (r"(?:era|eren|és|són|fue|fueron|es|son|estaba|estava|"
           r"parecía|semblava|seemed|was|were|is|are)")
_APARIENCIA = re.compile(
    r"\b(?:tenía|tenia|té|tenen|portava|llevaba|vestía|vestia|duia|"
    r"had|wore|carried|lucía|lluïa)\b", re.I)


def _afirmaciones_entidad(estado, nombre, tipo, capitulos,
                          otros_personajes=(), frases_por_cap=None):
    """Descripcions/edats extretes: el valor és text exacte del llibre.

    No es parafraseja: `valor` és un fragment literal i la prova és la
    frase sencera que el conté. Sense frase que ho digui, no hi ha
    afirmació.
    """
    afirmaciones, vistas = [], set()
    patron_nombre = re.compile(r"(?<![\wÀ-ÿ])%s(?![\wÀ-ÿ])"
                               % re.escape(nombre))
    patron_copula = re.compile(
        r"%s\s*(?:,\s*[^,.;:]{0,40},\s*)?%s\s+(?P<desc>[^.;:!?]{3,90})"
        % (re.escape(nombre), _COPULA), re.I)
    for seccion in capitulos:
        frases = (frases_por_cap or {}).get(seccion["indice"])
        if frases is None:
            frases = _frases(_texto_cap(estado, seccion))
        for ini, fin, frase in frases:
            if nombre not in frase or not patron_nombre.search(frase):
                continue
            prueba = _prueba(estado, seccion, ini, fin)
            if prueba["inicio_global"] in vistas:
                continue
            # Edat: només si la frase nomena una sola entitat candidata
            # (aquesta); si hi ha altres noms propis, no s'atribueix.
            for edad, aniversario, _ei, _ef in _edades_en_frase(frase):
                # Només altres *personatges* coneguts fan dubtosa
                # l'atribució; un lloc o una paraula inicial no.
                otros = [p for p in otros_personajes
                         if _plegar(p) != _plegar(nombre)
                         and p in frase
                         and _patron_nombre(p).search(frase)]
                afirmaciones.append({
                    "campo": "edad",
                    "valor": edad,
                    "certeza": "dudosa" if otros else "explicita",
                    "confianza": 0.55 if otros else 0.9,
                    "nota": ("aniversario en el texto" if aniversario
                             else "otros nombres en la frase"
                             if otros else ""),
                    "capitulo": seccion["indice"],
                    "pruebas": [prueba],
                })
                vistas.add(prueba["inicio_global"])
            m = patron_copula.search(frase)
            if m and tipo in ("personaje", "lugar", "objeto"):
                desc = re.split(
                    r",\s+(?:y|i|and)\s+|\s+(?:porque|perquè|because|"
                    r"cuando|quan|when|mientras|mentre|while)\s+",
                    m.group("desc"))[0].strip(" ,")
                # Descripció útil, no la resta de l'acció: curta i sense
                # diàleg. Si és llarga, la frase sencera ja és la prova
                # de primera aparició; no s'afirma com a tret.
                if 3 <= len(desc) <= 90 and "—" not in desc:
                    afirmaciones.append({
                        "campo": "descripcion",
                        "valor": desc,
                        "certeza": "explicita",
                        "confianza": 0.8,
                        "nota": "",
                        "capitulo": seccion["indice"],
                        "pruebas": [prueba],
                    })
                    vistas.add(prueba["inicio_global"])
                    continue
            if tipo == "personaje" and _APARIENCIA.search(frase) \
                    and len(frase) <= 300 \
                    and prueba["inicio_global"] not in vistas:
                afirmaciones.append({
                    "campo": "apariencia",
                    "valor": frase,
                    "certeza": "explicita",
                    "confianza": 0.7,
                    "nota": "frase literal del texto",
                    "capitulo": seccion["indice"],
                    "pruebas": [prueba],
                })
                vistas.add(prueba["inicio_global"])
    # Edats repetides al mateix capítol amb el mateix valor: una de sola.
    unicas, claves = [], set()
    for a in afirmaciones:
        clave = (a["campo"], str(a["valor"])[:80], a["capitulo"])
        if clave not in claves:
            claves.add(clave)
            unicas.append(a)
    return unicas[:16]


def _consolidar_entidades(estado, capitulos):
    """Personatges/llocs sense duplicats entre capítols.

    La clau és el nom plegat: el mateix personatge a cinc capítols és
    una sola proposta amb aparicions acumulades i evolució per capítol.
    Si un nom surt com a personatge i com a lloc, guanya el tipus amb
    més aparicions i el conflicte queda marcat, no amagat.
    """
    grupos = {}
    for seccion in capitulos:
        resultado = estado["resultados"][str(seccion["indice"])]
        for ent in resultado["entidades"]:
            clave = _plegar(ent["datos"]["nombre"])
            grupo = grupos.setdefault(clave, {
                "nombre": ent["datos"]["nombre"], "tipos": {},
                "confianza": 0.0, "pruebas": [], "capitulos": set(),
            })
            if len(ent["datos"]["nombre"]) > len(grupo["nombre"]):
                grupo["nombre"] = ent["datos"]["nombre"]
            grupo["tipos"][ent["tipo"]] = (
                grupo["tipos"].get(ent["tipo"], 0)
                + ent["datos"].get("apariciones", 0))
            grupo["confianza"] = max(grupo["confianza"], ent["confianza"])
            grupo["capitulos"].add(seccion["indice"])
            vistos = {p["inicio_global"] for p in grupo["pruebas"]}
            for p in ent["pruebas"]:
                if p["inicio_global"] not in vistos \
                        and len(grupo["pruebas"]) < 5:
                    grupo["pruebas"].append(p)

    nombres_personajes = [g["nombre"] for g in grupos.values()
                          if max(g["tipos"], key=g["tipos"].get)
                          == "personaje"]
    # Prova real 2026-12-23 (El salto publicat): 70 entitats, amb
    # «personatges» com Ya, Cómo, Tú, Caminaron, Joder o Mis — paraules
    # comunes capitalitzades a inici de frase/diàleg en algun capítol
    # on la forma en minúscula no sortia (la llesca 1 mira capítol a
    # capítol). A nivell de llibre: una sola paraula que també surt
    # sovint en minúscula (>=3) és paraula comuna, no nom propi; i una
    # entitat amb una sola aparició en tot el llibre és soroll.
    from collections import Counter as _Counter
    minusculas_libro = _Counter()
    for seccion in capitulos:
        for palabra in _PALABRA.findall(_texto_cap(estado, seccion)):
            if palabra[:1].islower():
                minusculas_libro[palabra.lower()] += 1
    frases_por_cap = {seccion["indice"]:
                      _frases(_texto_cap(estado, seccion))
                      for seccion in capitulos}
    propuestas = []
    for clave, grupo in grupos.items():
        nombre = grupo["nombre"]
        tipo = max(grupo["tipos"], key=grupo["tipos"].get)
        total_tipos = sum(grupo["tipos"].values()) or 1
        conflicto = (len(grupo["tipos"]) > 1
                     and min(grupo["tipos"].values()) / total_tipos >= 0.4)
        evolucion, apariciones_total = [], 0
        primera = ultima = None
        for seccion in capitulos:
            ocurrencias = _ocurrencias(_texto_cap(estado, seccion), nombre)
            if not ocurrencias:
                continue
            apariciones_total += len(ocurrencias)
            ini, fin = ocurrencias[0]
            prueba_primera = _prueba(estado, seccion, ini, fin)
            if primera is None:
                primera = {"capitulo": seccion["indice"],
                           "pruebas": [prueba_primera]}
            ultima = {"capitulo": seccion["indice"],
                      "pruebas": [_prueba(estado, seccion,
                                          *ocurrencias[-1])]}
            evolucion.append({
                "capitulo": seccion["indice"],
                "apariciones": len(ocurrencias),
                "edades": [],  # s'omplen després del filtre de falsos
                "descripciones": [],
                "pruebas": [prueba_primera],
            })
        if not apariciones_total:
            apariciones_total = total_tipos
        if apariciones_total < 2:
            continue  # una sola menció en tot el llibre: soroll
        if (len(nombre.split()) == 1
                and minusculas_libro.get(nombre.lower(), 0) >= 3):
            continue  # paraula comuna capitalitzada, no nom propi
        afirmaciones = _afirmaciones_entidad(
            estado, nombre, tipo, capitulos,
            otros_personajes=nombres_personajes,
            frases_por_cap=frases_por_cap)
        edades = [a for a in afirmaciones if a["campo"] == "edad"]
        for entrada_evolucion in evolucion:
            entrada_evolucion["edades"] = [
                {"edad": a["valor"], "certeza": a["certeza"],
                 "pruebas": a["pruebas"]}
                for a in edades
                if a["capitulo"] == entrada_evolucion["capitulo"]]
            entrada_evolucion["descripciones"] = [
                a["valor"] for a in afirmaciones
                if a["campo"] == "descripcion"
                and a["capitulo"] == entrada_evolucion["capitulo"]]
        descripciones = [a["valor"] for a in afirmaciones
                         if a["campo"] == "descripcion"]
        ficha = {}
        if descripciones:
            ficha["rasgos"] = "; ".join(dict.fromkeys(descripciones))[:2000]
        if primera and grupo["pruebas"]:
            ficha["primera_aparicion"] = \
                grupo["pruebas"][0]["fragmento"][:500]
        resumen_evolucion = "Presente en los capítulos %s." % ", ".join(
            str(e["capitulo"]) for e in evolucion)
        if edades:
            resumen_evolucion += " Edad explícita: %s." % ", ".join(
                "%s (cap. %s)" % (a["valor"], a["capitulo"])
                for a in edades)
        ficha["evolucion"] = resumen_evolucion[:2000]
        datos = {
            "nombre": nombre,
            "descripcion": descripciones[0] if descripciones else "",
            "apariciones": apariciones_total,
            "capitulos_presente": [e["capitulo"] for e in evolucion],
            "primera_aparicion": primera,
            "ultima_aparicion": ultima,
            "evolucion": evolucion,
            "afirmaciones": afirmaciones,
            "ficha": ficha,
        }
        if edades:
            datos["edad"] = edades[-1]["valor"]
            datos["edades"] = [{"edad": a["valor"],
                                "capitulo": a["capitulo"],
                                "certeza": a["certeza"],
                                "pruebas": a["pruebas"]} for a in edades]
        if conflicto:
            datos["nota_tipo"] = (
                "El texto lo sugiere como %s y como %s; "
                "lo decide el autor." % tuple(sorted(grupo["tipos"])))
        propuestas.append({
            "clave": "%s:%s" % (tipo, clave),
            "tipo": tipo,
            "datos": datos,
            "confianza": round(min(grupo["confianza"],
                                   0.55 if conflicto else 0.92), 2),
            "origen": "local_extractivo",
            "certeza": "candidato",
            "certeza_dato": "dudosa" if conflicto else "inferida",
            "capitulos": sorted(grupo["capitulos"]),
            "pruebas": grupo["pruebas"],
        })

    # Àlies possibles: «Andrea» dins «Andrea Ruiz». Es marquen com a
    # dubtosos; mai es fusionen sense prova o confirmació.
    for p in propuestas:
        tokens = set(_plegar(p["datos"]["nombre"]).split())
        alias = [q["datos"]["nombre"] for q in propuestas
                 if q is not p and q["tipo"] == p["tipo"]
                 and (tokens < set(_plegar(q["datos"]["nombre"]).split())
                      or set(_plegar(q["datos"]["nombre"]).split())
                      < tokens)]
        if alias:
            p["datos"]["posibles_alias"] = sorted(alias)
            p["datos"]["nota_alias"] = (
                "Posible alias sin confirmar: no se ha fusionado.")
    propuestas.sort(key=lambda p: (-p["datos"]["apariciones"],
                                   p["datos"]["nombre"]))
    return propuestas


# Objectes: lèxic tancat multilingüe. Un objecte només es proposa si
# torna a sortir i almenys una vegada en context de possessió/ús; un
# nom comú esmentat un cop no és una peça de l'univers.
_OBJETOS = {
    "llave": "llave", "clau": "clau", "key": "key",
    "carta": "carta", "letter": "letter",
    "anillo": "anillo", "anell": "anell", "ring": "ring",
    "espada": "espada", "espasa": "espasa", "sword": "sword",
    "libro": "libro", "llibre": "llibre", "book": "book",
    "reloj": "reloj", "rellotge": "rellotge", "watch": "watch",
    "clock": "clock", "mapa": "mapa", "map": "map",
    "medallón": "medallón", "medalló": "medalló", "locket": "locket",
    "pistola": "pistola", "gun": "gun",
    "cuchillo": "cuchillo", "ganivet": "ganivet", "knife": "knife",
    "caja": "caja", "capsa": "capsa", "box": "box",
    "espejo": "espejo", "mirall": "mirall", "mirror": "mirror",
    "fotografía": "fotografía", "fotografia": "fotografia",
    "photograph": "photograph", "photo": "photo",
    "diario": "diario", "diari": "diari", "diary": "diary",
    "collar": "collar", "necklace": "necklace",
    "pulsera": "pulsera", "polsera": "polsera", "bracelet": "bracelet",
    "teléfono": "teléfono", "telèfon": "telèfon", "phone": "phone",
    "ordenador": "ordenador", "ordinador": "ordinador",
    "computer": "computer", "coche": "coche", "cotxe": "cotxe",
    "car": "car", "bicicleta": "bicicleta", "bicycle": "bicycle",
    "barco": "barco", "vaixell": "vaixell", "boat": "boat",
    "ship": "ship", "tren": "tren", "train": "train",
    "avión": "avión", "avió": "avió", "plane": "plane",
    "mochila": "mochila", "motxilla": "motxilla", "backpack": "backpack",
    "maleta": "maleta", "suitcase": "suitcase",
    "guitarra": "guitarra", "guitar": "guitar",
    "piano": "piano", "violín": "violín", "violí": "violí",
    "violin": "violin", "corona": "corona", "crown": "crown",
    "tesoro": "tesoro", "tresor": "tresor", "treasure": "treasure",
    "secreto": "secreto", "secret": "secret",
}
_RE_POSESION = re.compile(
    r"\b(?:su|seu|seva|seus|seves|mi|meu|meva|his|her|their|my|"
    r"guardó|guardava|guardà|va guardar|cogió|agafà|va agafar|"
    r"llevaba|portava|duia|carried|held|took|kept|escondió|amagà|"
    r"va amagar|hid|abrió|obrí|va obrir|opened|perdió|perdé|va perdre|"
    r"lost|encontró|trobà|va trobar|found)\b", re.I)


def _consolidar_objetos(estado, capitulos):
    hallados = {}
    for seccion in capitulos:
        texto_cap = _texto_cap(estado, seccion)
        for ini, fin, frase in _frases(texto_cap):
            for palabra in _PALABRA.findall(frase.lower()):
                if palabra not in _OBJETOS:
                    continue
                reg = hallados.setdefault(palabra, {
                    "apariciones": 0, "con_posesion": 0,
                    "capitulos": set(), "pruebas": [], "frases": []})
                reg["apariciones"] += 1
                reg["capitulos"].add(seccion["indice"])
                if _RE_POSESION.search(frase):
                    reg["con_posesion"] += 1
                prueba = _prueba(estado, seccion, ini, fin)
                if all(p["inicio_global"] != prueba["inicio_global"]
                       for p in reg["pruebas"]) \
                        and len(reg["pruebas"]) < 5:
                    reg["pruebas"].append(prueba)
                    reg["frases"].append(frase)
    propuestas = []
    for nombre, reg in hallados.items():
        if reg["apariciones"] < 2 or not reg["con_posesion"]:
            continue
        confianza = round(min(0.7, 0.45 + 0.05 * reg["apariciones"]
                              + 0.05 * reg["con_posesion"]), 2)
        propuestas.append({
            "clave": "objeto:%s" % _plegar(nombre),
            "tipo": "objeto",
            "datos": {
                "nombre": nombre,
                "descripcion": reg["frases"][0][:500] if reg["frases"]
                else "",
                "apariciones": reg["apariciones"],
                "capitulos_presente": sorted(reg["capitulos"]),
                "ficha": {
                    "rasgos": reg["frases"][0][:500] if reg["frases"]
                    else "",
                    "relevancia": "Aparece %d veces en los capítulos %s."
                    % (reg["apariciones"],
                       ", ".join(str(c) for c in sorted(reg["capitulos"]))),
                },
                "nota": ("Objeto candidato por repetición y contexto "
                         "de posesión/uso; lo confirma el autor."),
            },
            "confianza": confianza,
            "origen": "local_extractivo",
            "certeza": "inferida" if confianza >= 0.55 else "dudosa",
            "certeza_dato": "inferida" if confianza >= 0.55 else "dudosa",
            "capitulos": sorted(reg["capitulos"]),
            "pruebas": reg["pruebas"],
        })
    propuestas.sort(key=lambda p: -p["datos"]["apariciones"])
    return propuestas[:40]


_RELACIONES_EXPLICITAS = (
    "hermana", "hermano", "madre", "padre", "hija", "hijo", "esposa",
    "esposo", "marido", "mujer", "novia", "novio", "amiga", "amigo",
    "abuela", "abuelo", "tía", "tío", "prima", "primo", "jefa", "jefe",
    "germana", "germà", "mare", "pare", "filla", "fill", "esposa",
    "marit", "dona", "nòvia", "nòvio", "parella", "amiga", "amic",
    "àvia", "avi", "tia", "tiet", "cosina", "cosí", "cap",
    "sister", "brother", "mother", "father", "daughter", "son", "wife",
    "husband", "girlfriend", "boyfriend", "partner", "friend",
    "grandmother", "grandfather", "aunt", "uncle", "cousin", "boss",
)


def _consolidar_relaciones(estado, capitulos, personajes, escenas):
    """Relacions explícites («era la hermana de») + coaparició en escena.

    La coaparició només afirma que surten a la mateixa escena: tipus
    «coaparición», certesa inferida. Mai s'inventa parentiu ni amistat.
    """
    nombres = [p["datos"]["nombre"] for p in personajes]
    relaciones = {}

    def _clave_par(a, b, tipo):
        return (a, b, tipo)

    # Explícites, dirigides. Prova real 2026-12-23 (El salto): el
    # bucle frases x noms x noms compilant un regex per parella no
    # acabava (>90 s; consolidar sencer >110 s). Un sol patró amb
    # alternança de noms fa la mateixa feina en una passada.
    if nombres:
        alt_nombres = "|".join(
            re.escape(n) for n in sorted(nombres, key=len, reverse=True))
        patron_relacion = re.compile(
            r"(?<![\wÀ-ÿ])(?P<a>%s)\s+(?:era|és|es|fue|was|is)\s+"
            r"(?:la|el|una|un|the|a|an)\s+"
            r"(?P<tipo>%s)\s+(?:de|of)\s+"
            r"(?:la\s+|el\s+|l')?(?P<b>%s)(?![\wÀ-ÿ])"
            % (alt_nombres,
               "|".join(re.escape(r) for r in _RELACIONES_EXPLICITAS),
               alt_nombres), re.I)
        canonico = {_plegar(n): n for n in nombres}
        for seccion in capitulos:
            texto_cap = _texto_cap(estado, seccion)
            for ini, fin, frase in _frases(texto_cap):
                for m in patron_relacion.finditer(frase):
                    a = canonico.get(_plegar(m.group("a")))
                    b = canonico.get(_plegar(m.group("b")))
                    if not a or not b or a == b:
                        continue
                    tipo = m.group("tipo").lower()
                    clave = _clave_par(a, b, tipo)
                    reg = relaciones.setdefault(clave, {
                        "origen_nombre": a, "destino_nombre": b,
                        "tipo_relacion": tipo, "certeza": "explicita",
                        "confianza": 0.88, "capitulos": set(),
                        "coapariciones_escenas": 0, "pruebas": []})
                    reg["capitulos"].add(seccion["indice"])
                    prueba = _prueba(estado, seccion, ini, fin)
                    if all(p["inicio_global"] != prueba["inicio_global"]
                           for p in reg["pruebas"]) \
                            and len(reg["pruebas"]) < 5:
                        reg["pruebas"].append(prueba)

    # Coaparició en escena (escenes ja consolidades: personatges
    # recalculats amb el tipus guanyador de tot el llibre).
    explicitas_por_par = {}
    for reg in relaciones.values():
        if reg["certeza"] == "explicita":
            explicitas_por_par.setdefault(
                frozenset((reg["origen_nombre"],
                           reg["destino_nombre"])), []).append(reg)
    for escena in escenas:
        seccion = _seccion(estado, escena["datos"]["capitulo"])
        texto_cap = _texto_cap(estado, seccion)
        if True:
            presentes = [n for n in
                         escena["datos"].get("personajes_nombres", [])
                         if n in nombres]
            for i, a in enumerate(presentes):
                for b in presentes[i + 1:]:
                    # Si ja hi ha relació explícita entre la parella,
                    # la coaparició l'enriqueix, no en crea una altra.
                    explicitas = explicitas_por_par.get(
                        frozenset((a, b)), [])
                    if explicitas:
                        for reg in explicitas:
                            reg["coapariciones_escenas"] += 1
                            reg["capitulos"].add(seccion["indice"])
                        continue
                    clave = _clave_par(*sorted((a, b)), "coaparición")
                    reg = relaciones.setdefault(clave, {
                        "origen_nombre": clave[0],
                        "destino_nombre": clave[1],
                        "tipo_relacion": "coaparición",
                        "certeza": "inferida", "confianza": 0.5,
                        "capitulos": set(), "coapariciones_escenas": 0,
                        "pruebas": []})
                    reg["coapariciones_escenas"] += 1
                    reg["capitulos"].add(seccion["indice"])
                    if len(reg["pruebas"]) < 3:
                        # Prova que conté tots dos noms si n'hi ha una
                        # de curta; si no, dues proves de la mateixa
                        # escena, una per nom.
                        ini_e = escena["datos"]["inicio"]
                        fin_e = escena["datos"]["fin"]
                        trozo = texto_cap[ini_e:fin_e]
                        pa = _ocurrencias(trozo, a)
                        pb = _ocurrencias(trozo, b)
                        if pa and pb:
                            ini_p = ini_e + min(pa[0][0], pb[0][0])
                            fin_p = ini_e + max(pa[0][1], pb[0][1])
                            if fin_p - ini_p <= 420:
                                reg["pruebas"].append(_prueba(
                                    estado, seccion, ini_p, fin_p))
                            else:
                                reg["pruebas"].append(_prueba(
                                    estado, seccion,
                                    ini_e + pa[0][0], ini_e + pa[0][1]))
                                reg["pruebas"].append(_prueba(
                                    estado, seccion,
                                    ini_e + pb[0][0], ini_e + pb[0][1]))

    propuestas = []
    for reg in relaciones.values():
        if reg["certeza"] == "inferida":
            reg["confianza"] = round(min(
                0.8, 0.45 + 0.08 * reg["coapariciones_escenas"]), 2)
        if not reg["pruebas"]:
            continue
        propuestas.append({
            "clave": "relacion:%s|%s|%s" % (
                _plegar(reg["origen_nombre"]),
                _plegar(reg["destino_nombre"]),
                _plegar(reg["tipo_relacion"])),
            "tipo": "relacion",
            "datos": {
                "origen_nombre": reg["origen_nombre"],
                "destino_nombre": reg["destino_nombre"],
                "tipo_relacion": reg["tipo_relacion"],
                "coapariciones_escenas": reg["coapariciones_escenas"],
                "capitulos_presente": sorted(reg["capitulos"]),
                "nota": ("Relación dicha por el texto."
                         if reg["certeza"] == "explicita" else
                         "Solo consta que aparecen en la misma escena; "
                         "el tipo de relación lo decide el autor."),
            },
            "confianza": reg["confianza"],
            "origen": "local_extractivo",
            "certeza": reg["certeza"],
            "certeza_dato": reg["certeza"],
            "capitulos": sorted(reg["capitulos"]),
            "pruebas": reg["pruebas"],
        })
    propuestas.sort(key=lambda p: (
        0 if p["certeza"] == "explicita" else 1,
        -p["datos"]["coapariciones_escenas"]))
    return propuestas[:80]


_UNIDADES_TIEMPO = {
    "día": "dias", "días": "dias", "dia": "dias", "dies": "dias",
    "day": "dias", "days": "dias",
    "semana": "semanas", "semanas": "semanas", "setmana": "semanas",
    "setmanes": "semanas", "week": "semanas", "weeks": "semanas",
    "mes": "meses", "meses": "meses", "mesos": "meses",
    "month": "meses", "months": "meses",
    "año": "anos", "años": "anos", "any": "anos", "anys": "anos",
    "year": "anos", "years": "anos",
    "hora": "horas", "horas": "horas", "hores": "horas",
    "hour": "horas", "hours": "horas",
    "noche": "noches", "noches": "noches", "nit": "noches",
    "nits": "noches", "night": "noches", "nights": "noches",
}
_RE_DURACION = re.compile(
    r"\b(?P<num>%s)\s+(?P<unidad>%s)\b"
    % (_RE_NUMERO_PALABRA,
       "|".join(sorted(_UNIDADES_TIEMPO, key=len, reverse=True))), re.I)
_RE_FECHA_LARGA = re.compile(
    r"\b(?:(?P<dia1>\d{1,2})\s+(?:de\s+)?(?P<mes1>%s)\s+(?:de\s+|del\s+)?"
    r"(?P<ano1>\d{4})|(?P<mes2>%s)\s+(?P<dia2>\d{1,2})(?:st|nd|rd|th)?,?\s+"
    r"(?P<ano2>\d{4}))\b" % (_RE_MES, _RE_MES), re.I)
_RE_MES_ANO = re.compile(
    r"\b(?P<mes>%s)\s+(?:de\s+|del\s+|of\s+)?(?P<ano>\d{4})\b" % _RE_MES,
    re.I)
_RE_ANO = re.compile(
    r"\b(?:en|l'any|el año|the year|in)\s+(?P<ano>1\d{3}|20\d{2})\b", re.I)
_RE_FECHA_NUMERICA = re.compile(
    r"\b(?P<a>\d{1,2})[/.\-](?P<b>\d{1,2})[/.\-](?P<ano>\d{4})\b")


def _consolidar_cronologia(estado, capitulos, personajes):
    """Dates/edats/durades explícites. Sense inventar cap data.

    * Data amb mes en paraula -> ISO (explícita).
    * Data numèrica 03/04/1998 -> sense ISO: dia/mes ambigu, dubtosa.
    * «Fa tres anys» -> durada relativa amb direcció, mai data absoluta.
    * Edat -> vinculada a personatge només si la frase el nomena sol.
    """
    entradas, vistas = [], set()
    nombres = [p["datos"]["nombre"] for p in personajes]

    def _anadir(tipo, valor_texto, normalizado, certeza, confianza,
                seccion, ini, fin, nota="", entidad=None):
        clave = (tipo, seccion["inicio"] + ini, seccion["inicio"] + fin)
        if clave in vistas:
            return
        vistas.add(clave)
        entradas.append({
            "clave": "evento:%s:%d" % (tipo, seccion["inicio"] + ini),
            "tipo": "evento",
            "datos": {
                "nombre": valor_texto,
                "tipo_evento": tipo,
                "valor_texto": valor_texto,
                "valor_normalizado": normalizado,
                "entidad": entidad,
                "capitulo": seccion["indice"],
                "cuando": valor_texto,
                "nota": nota,
                "ficha": {"detalle": valor_texto},
            },
            "confianza": confianza,
            "origen": "local_extractivo",
            "certeza": certeza,
            "certeza_dato": certeza,
            "capitulos": [seccion["indice"]],
            "pruebas": [_prueba(estado, seccion, ini, fin)],
        })

    for seccion in capitulos:
        texto_cap = _texto_cap(estado, seccion)
        for m in _RE_FECHA_LARGA.finditer(texto_cap):
            if m.group("dia1"):
                dia, mes = int(m.group("dia1")), _MESES[m.group("mes1").lower()]
                ano = int(m.group("ano1"))
            else:
                dia, mes = int(m.group("dia2")), _MESES[m.group("mes2").lower()]
                ano = int(m.group("ano2"))
            if 1 <= dia <= 31:
                _anadir("fecha", m.group(0),
                        "%04d-%02d-%02d" % (ano, mes, dia),
                        "explicita", 0.95, seccion, m.start(), m.end())
        for m in _RE_FECHA_NUMERICA.finditer(texto_cap):
            _anadir("fecha", m.group(0), None, "dudosa", 0.5,
                    seccion, m.start(), m.end(),
                    nota="Fecha numérica: no se afirma si es día/mes "
                         "o mes/día.")
        for m in _RE_MES_ANO.finditer(texto_cap):
            # Ja cobert per una data llarga que l'inclou?
            if any(seccion["inicio"] + m.start() >=
                   e["pruebas"][0]["inicio_global"]
                   and seccion["inicio"] + m.end() <=
                   e["pruebas"][0]["fin_global"]
                   for e in entradas if e["datos"]["tipo_evento"] == "fecha"):
                continue
            mes = _MESES[m.group("mes").lower()]
            _anadir("fecha", m.group(0),
                    "%04d-%02d" % (int(m.group("ano")), mes),
                    "explicita", 0.9, seccion, m.start(), m.end())
        for m in _RE_ANO.finditer(texto_cap):
            if any(seccion["inicio"] + m.start() >=
                   e["pruebas"][0]["inicio_global"]
                   and seccion["inicio"] + m.end() <=
                   e["pruebas"][0]["fin_global"]
                   for e in entradas if e["datos"]["tipo_evento"] == "fecha"):
                continue
            _anadir("fecha", m.group(0), m.group("ano"),
                    "explicita", 0.85, seccion, m.start(), m.end())
        for ini, fin, frase in _frases(texto_cap):
            presentes = [n for n in nombres
                         if n in frase
                         and _patron_nombre(n).search(frase)]
            edades_frase = _edades_en_frase(frase)
            for edad, aniversario, ei, ef in edades_frase:
                _anadir("edad", frase[ei:ef],
                        {"edad": edad, "aniversario": aniversario},
                        "explicita" if len(presentes) == 1 else "dudosa",
                        0.9 if len(presentes) == 1 else 0.55,
                        seccion, ini, fin,
                        nota=("" if len(presentes) == 1 else
                              "La frase no permite atribuir la edad "
                              "a un solo personaje."),
                        entidad=presentes[0] if len(presentes) == 1
                        else None)
            for m in _RE_DURACION.finditer(frase):
                cantidad = _valor_numero(m.group("num"))
                if cantidad is None:
                    continue
                # L'edat ja registrada no es duplica com a durada,
                # però una durada distinta a la mateixa frase sí consta.
                if any(m.start() < ef and ei < m.end()
                       for _e, _a, ei, ef in edades_frase):
                    continue
                contexto = frase[max(0, m.start() - 30):m.end() + 30].lower()
                direccion = None
                if re.search(r"\b(?:hace|hacía|fa|feia|ago)\b", contexto):
                    direccion = "antes"
                elif re.search(r"\b(?:después|despres|després|later|"
                               r"al cabo|al cap)\b", contexto):
                    direccion = "despues"
                elif re.search(r"\b(?:durante|durant|for)\b", contexto):
                    direccion = "duracion"
                _anadir("duracion", m.group(0),
                        {"cantidad": cantidad,
                         "unidad": _UNIDADES_TIEMPO[
                             m.group("unidad").lower()],
                         "direccion": direccion},
                        "explicita", 0.85, seccion,
                        ini + m.start(), ini + m.end(),
                        nota=("Relación temporal tal como la dice el "
                              "texto; no se convierte en fecha absoluta."
                              if direccion else ""))
    entradas.sort(key=lambda e: e["pruebas"][0]["inicio_global"])
    return entradas[:300]


def _documentacion_capitulo(estado, seccion, nombres):
    """Resum extractiu: frases literals triades, en ordre del text."""
    texto_cap = _texto_cap(estado, seccion)
    frases = [(ini, fin, frase) for ini, fin, frase in _frases(texto_cap)
              if 40 <= len(frase) <= 320]
    if not frases:
        return None
    puntuadas = []
    for pos, (ini, fin, frase) in enumerate(frases):
        puntos = sum(2 for n in nombres if n in frase)
        puntos += 2 if pos == 0 else 1 if pos < 3 else 0
        puntuadas.append((puntos, pos, ini, fin, frase))
    elegidas = sorted(sorted(puntuadas, reverse=True)[:3],
                      key=lambda x: x[1])
    resumen = " ".join(f for _, _, _, _, f in elegidas)
    return {
        "clave": "documentacion:capitulo-%d" % seccion["indice"],
        "tipo": "documentacion",
        "datos": {
            "nombre": "Resumen — %s" % (seccion["titulo"]
                                        or "capítulo %d"
                                        % seccion["indice"]),
            "titulo": seccion["titulo"],
            "capitulo": seccion["indice"],
            "resumen": resumen[:1500],
            "ficha": {"resumen": resumen[:1500]},
            "nota": ("Resumen extractivo: frases literales del "
                     "capítulo, sin reescribir."),
        },
        "confianza": 0.7,
        "origen": "local_extractivo",
        "certeza": "inferida",
        "certeza_dato": "inferida",
        "capitulos": [seccion["indice"]],
        "pruebas": [_prueba(estado, seccion, ini, fin)
                    for _, _, ini, fin, _ in elegidas],
    }


_GENEROS = {
    "fantasía": ("magia", "màgia", "magic", "dragón", "drac", "dragon",
                 "hechizo", "encanteri", "spell", "bruja", "bruixa",
                 "witch", "reino", "regne", "kingdom", "elfo", "elf"),
    "ciencia ficción": ("nave espacial", "nau espacial", "spaceship",
                        "planeta", "planet", "robot", "galaxia",
                        "galàxia", "galaxy", "futuro", "futur",
                        "future", "alienígena", "alien"),
    "misterio": ("asesinato", "assassinat", "murder", "detective",
                 "detectiu", "pista", "clue", "sospechoso", "sospitós",
                 "suspect", "cadáver", "cadàver", "corpse"),
    "romance": ("enamorada", "enamorado", "enamorat",
                "in love", "beso", "petó", "kiss", "corazón",
                "heart"),
    # «por» és por en català però preposició en castellà: fora, o tot
    # llibre en castellà sortiria de terror.
    "terror": ("miedo", "temor", "espant", "fear", "fantasma", "ghost",
               "oscuridad", "foscor", "darkness", "pesadilla", "malson",
               "nightmare"),
    "histórico": ("siglo", "segle", "century", "guerra", "war",
                  "rey", "rei", "king", "reina", "queen", "imperio",
                  "imperi", "empire"),
}


def _genero_candidato(estado, capitulos):
    """Gènere per lèxic, inferit i amb proves; sense senyal, cap gènere."""
    conteos, pruebas, terminos_vistos = {}, {}, {}
    for seccion in capitulos:
        texto_cap = _texto_cap(estado, seccion)
        bajo = texto_cap.lower()
        for genero, terminos in _GENEROS.items():
            for termino in terminos:
                for m in re.finditer(r"(?<![\wÀ-ÿ])%s(?![\wÀ-ÿ])"
                                     % re.escape(termino), bajo):
                    conteos[genero] = conteos.get(genero, 0) + 1
                    terminos_vistos.setdefault(genero, set()).add(termino)
                    lista = pruebas.setdefault(genero, [])
                    if len(lista) < 3:
                        lista.append(_prueba(estado, seccion,
                                             m.start(), m.end()))
    if not conteos:
        return None
    ordenados = sorted(conteos.items(), key=lambda x: -x[1])
    genero, hits = ordenados[0]
    # Prova real 2026-12-23 (Consumo del pensar, poesia/autoajuda):
    # «terror» amb 12 mencions de miedo/temor en 8.254 paraules i
    # confiança 0,75 — dada falsa. Cal densitat (>=2 per mil paraules
    # dels capítols processats) i marge clar sobre el segon; si no,
    # cap gènere candidat (millor cap que un de fals).
    palabras = sum(len(_PALABRA.findall(_texto_cap(estado, s)))
                   for s in capitulos) or 1
    densidad = 1000.0 * hits / palabras
    segundo = ordenados[1][1] if len(ordenados) > 1 else 0
    if hits < 5 or len(terminos_vistos.get(genero, ())) < 2 \
            or densidad < 2.0 or hits < segundo * 1.5:
        return None
    certeza = "inferida" if hits >= segundo * 1.8 else "dudosa"
    return {
        "genero": genero,
        "alternativas": [g for g, _ in ordenados[1:3]],
        "certeza": certeza,
        "confianza": round(min(0.7, 0.35 + 0.08 * densidad), 2),
        "senales": hits,
        "pruebas": pruebas[genero],
        "nota": "Candidato por léxico del texto; lo confirma el autor.",
    }




def consolidar(estado):
    """Univers consolidat des dels capítols processats (parcial o sencer).

    Funciona amb resultats parcials: `completo` diu si falta algun
    capítol i `progreso` quant. Totes les proves es verifiquen contra
    el text abans de retornar (`aplicar_validacion`); el que no quadra
    cau i es compta a `rechazadas_sin_prueba`.
    """
    capitulos = _capitulos_procesados(estado)
    entidades = _consolidar_entidades(estado, capitulos)
    personajes = [p for p in entidades if p["tipo"] == "personaje"]
    lugares = [p for p in entidades if p["tipo"] == "lugar"]
    objetos = _consolidar_objetos(estado, capitulos)
    cronologia = _consolidar_cronologia(estado, capitulos, personajes)
    escenas = []
    for seccion in capitulos:
        texto_cap = _texto_cap(estado, seccion)
        for escena in estado["resultados"][str(seccion["indice"])]["escenas"]:
            # Un nom pot ser «lugar» en un capítol i personatge al
            # llibre sencer: l'escena diu el tipus consolidat.
            datos_escena = dict(escena["datos"])
            trozo = texto_cap[datos_escena["inicio"]:datos_escena["fin"]]
            datos_escena["personajes_nombres"] = [
                p["datos"]["nombre"] for p in personajes
                if _ocurrencias(trozo, p["datos"]["nombre"])]
            datos_escena["lugares_nombres"] = [
                p["datos"]["nombre"] for p in lugares
                if _ocurrencias(trozo, p["datos"]["nombre"])]
            escenas.append({
                "clave": "escena:cap%d:%d" % (
                    seccion["indice"], escena["datos"]["inicio"]),
                "tipo": "escena",
                "datos": datos_escena,
                "confianza": escena["confianza"],
                "origen": escena["origen"],
                "certeza": "candidato",
                "certeza_dato": "inferida",
                "capitulos": [seccion["indice"]],
                "pruebas": escena["pruebas"],
            })
    relaciones = _consolidar_relaciones(estado, capitulos, personajes,
                                        escenas)
    nombres = [p["datos"]["nombre"] for p in entidades]
    documentacion = [d for d in (
        _documentacion_capitulo(estado, s, nombres) for s in capitulos)
        if d]
    prog = progreso(estado)
    voces = {"persona": {}, "tiempo": {}}
    for seccion in capitulos:
        voz = estado["resultados"][str(seccion["indice"])]["voz_tiempo"]
        for campo in voces:
            if voz.get(campo):
                voces[campo][voz[campo]] = voces[campo].get(
                    voz[campo], 0) + 1
    universo = {
        "motor": MOTOR,
        "completo": prog["completo"] and not prog["errores"],
        "progreso": prog,
        "libro": {
            "titulo": estado["titulo"],
            "idioma": estado["idioma"],
            "formato": estado["formato"],
            "truncado": estado["truncado"],
            "palabras": estado["palabras"],
            "secciones": [{k: s[k] for k in (
                "indice", "tipo", "titulo", "numero", "parte",
                "palabras", "analizable", "en_cuerpo", "estado",
                "error")} for s in estado["secciones"]],
            "voz_tiempo": {
                campo: (max(v, key=v.get) if v else None)
                for campo, v in voces.items()},
            "genero_candidato": _genero_candidato(estado, capitulos),
        },
        "personajes": personajes,
        "lugares": lugares,
        "objetos": objetos,
        "escenas": escenas,
        "relaciones": relaciones,
        "cronologia": cronologia,
        "documentacion": documentacion,
        "rechazadas_sin_prueba": sum(
            estado["resultados"][str(s["indice"])]["rechazadas_sin_prueba"]
            for s in capitulos),
    }
    universo, rechazadas = aplicar_validacion(universo, estado)
    universo["rechazadas_sin_prueba"] += rechazadas
    # Les llistes per tipus i `propuestas` han de dir el mateix després
    # de netejar: es reconstrueix l'índex des de les llistes netes.
    universo["propuestas"] = (
        universo["personajes"] + universo["lugares"]
        + universo["objetos"] + universo["escenas"]
        + universo["relaciones"] + universo["cronologia"]
        + universo["documentacion"])
    return universo


# ─────────────────────────────────────────────────────────────────────
# Porta de veritat: cap prova falsa passa
# ─────────────────────────────────────────────────────────────────────
def _prueba_valida(prueba, estado):
    if not isinstance(prueba, dict):
        return False
    ini, fin = prueba.get("inicio_global"), prueba.get("fin_global")
    fragmento = prueba.get("fragmento")
    if not (isinstance(ini, int) and isinstance(fin, int)
            and isinstance(fragmento, str)
            and 0 <= ini < fin <= len(estado["texto"])
            and estado["texto"][ini:fin] == fragmento):
        return False
    capitulo = prueba.get("capitulo")
    if isinstance(capitulo, int) \
            and 0 <= capitulo < len(estado["secciones"]):
        seccion = estado["secciones"][capitulo]
        texto_cap = _texto_cap(estado, seccion)
        ini_c, fin_c = prueba.get("inicio"), prueba.get("fin")
        if not (isinstance(ini_c, int) and isinstance(fin_c, int)
                and 0 <= ini_c < fin_c <= len(texto_cap)
                and texto_cap[ini_c:fin_c] == fragmento
                and seccion["inicio"] + ini_c == ini):
            return False
    return True


def _limpiar_nodo(nodo, estado):
    """(nodo_net, rebutjades, conservar). Recursiu sobre dicts/llistes.

    Un dict amb `pruebas` no buides que es queda sense cap prova vàlida
    no es conserva (proposta o afirmació sense evidència = fora). Les
    proves invàlides individuals cauen; les vàlides es queden.
    """
    if isinstance(nodo, list):
        salida, rechazadas = [], 0
        for item in nodo:
            limpio, r, conservar = _limpiar_nodo(item, estado)
            rechazadas += r
            if conservar:
                salida.append(limpio)
        return salida, rechazadas, True
    if isinstance(nodo, dict):
        salida, rechazadas = {}, 0
        for clave, valor in nodo.items():
            if clave == "pruebas" and isinstance(valor, list) and valor:
                validas = [p for p in valor
                           if _prueba_valida(p, estado)]
                rechazadas += len(valor) - len(validas)
                if not validas:
                    return None, rechazadas, False
                salida[clave] = validas
            else:
                limpio, r, conservar = _limpiar_nodo(valor, estado)
                rechazadas += r
                salida[clave] = limpio if conservar else (
                    [] if isinstance(valor, list) else None)
        return salida, rechazadas, True
    return nodo, 0, True


def aplicar_validacion(universo, estado):
    """Univers net + nombre de proves rebutjades per no ser exactes."""
    limpio, rechazadas, _ = _limpiar_nodo(copy.deepcopy(universo), estado)
    return limpio, rechazadas


def validar_pruebas(universo, estado):
    """(vàlides, rebutjades): compta totes les proves de l'univers."""
    validas = rechazadas = 0

    def _recorrer(nodo):
        nonlocal validas, rechazadas
        if isinstance(nodo, list):
            for item in nodo:
                _recorrer(item)
        elif isinstance(nodo, dict):
            for clave, valor in nodo.items():
                if clave == "pruebas" and isinstance(valor, list):
                    for p in valor:
                        if _prueba_valida(p, estado):
                            validas += 1
                        else:
                            rechazadas += 1
                else:
                    _recorrer(valor)

    _recorrer(universo)
    return validas, rechazadas


def analizar_libro(texto, idioma=None, titulo=None, formato=None):
    """Tot d'una: crear + processar tot + consolidar.

    Retorna (univers, estat, error). L'estat es retorna igualment
    perquè el coordinador el pugui desar (represa/reanàlisi).
    """
    estado, error = crear_estado(texto, idioma=idioma, titulo=titulo,
                                 formato=formato)
    if error:
        return None, None, error
    estado = procesar(estado)
    return consolidar(estado), estado, None
