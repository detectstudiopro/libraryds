# -*- coding: utf-8 -*-
"""Lectura de hojas de cálculo como texto (CSV, XLSX, ODS) — v3.18.0.

Sin dependencias externas: XLSX y ODS son ZIP con XML y se leen con `zipfile`
y `xml.etree` de la biblioteca estándar. Devuelve texto plano por filas
(celdas separadas por tabulador), con el nombre de cada hoja, para que los
motores de corrección, traducción y análisis trabajen sobre él como con
cualquier otro documento.

Nunca modifica el fichero original: trabaja sobre una copia en memoria.
"""

import csv
import io
import re
import zipfile
import xml.etree.ElementTree as ET

# Separador de celdas: tabulador (los análisis ya cuentan palabras).
_SEP = "\t"

# Límite de seguridad: hojas enormes no deben tumbar la petición.
_MAX_CELDAS = 200000


def _limpiar(valor):
    return re.sub(r"[\t\r\n]+", " ", str(valor or "")).strip()


def texto_de_csv(ruta):
    """CSV a texto por filas. Detecta separador (`,` `;` tabulador)."""
    with open(ruta, "rb") as f:
        bruto = f.read()
    for encoding in ("utf-8-sig", "utf-8", "latin-1"):
        try:
            contenido = bruto.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    else:                                     # pragma: no cover
        contenido = bruto.decode("utf-8", errors="replace")
    muestra = contenido[:4096]
    try:
        dialecto = csv.Sniffer().sniff(muestra, delimiters=",;\t|")
    except csv.Error:
        dialecto = csv.excel
    filas = []
    lector = csv.reader(io.StringIO(contenido), dialecto)
    for fila in lector:
        if not fila:
            continue
        filas.append(_SEP.join(_limpiar(c) for c in fila))
        if len(filas) * 10 > _MAX_CELDAS:
            filas.append("… (hoja truncada por tamaño)")
            break
    if not any(f.strip() for f in filas):
        raise ValueError("El archivo CSV no contiene datos.")
    return "\n".join(filas)


def _vocal_local(tag):
    """Quita el espacio de nombres de una etiqueta XML."""
    return tag.rsplit("}", 1)[-1]


def _texto_de_xlsx(ruta):
    """XLSX (Office Open XML) a texto: hoja por hoja, fila por fila."""
    with zipfile.ZipFile(ruta) as z:
        nombres = z.namelist()
        # cadenas compartidas
        compartidas = []
        if "xl/sharedStrings.xml" in nombres:
            raiz = ET.fromstring(z.read("xl/sharedStrings.xml"))
            for si in raiz:
                texto = "".join(t.text or "" for t in si.iter()
                                if _vocal_local(t.tag) == "t")
                compartidas.append(texto)
        # nombres de hoja en orden
        libros = ET.fromstring(z.read("xl/workbook.xml"))
        titulos = []
        for hoja in libros.iter():
            if _vocal_local(hoja.tag) == "sheet":
                titulos.append(hoja.attrib.get("name") or "")
        hojas = [n for n in nombres
                 if re.match(r"xl/worksheets/sheet\d+\.xml$", n)]
        hojas.sort(key=lambda n: int(re.search(r"(\d+)", n.split("/")[-1]).group(1)))
        salida = []
        celdas = 0
        for i, nombre in enumerate(hojas):
            titulo = titulos[i] if i < len(titulos) else "Hoja %d" % (i + 1)
            salida.append("── %s ──" % _limpiar(titulo or "Hoja %d" % (i + 1)))
            raiz = ET.fromstring(z.read(nombre))
            for fila in raiz.iter():
                if _vocal_local(fila.tag) != "row":
                    continue
                celdas_fila = []
                for c in fila:
                    if _vocal_local(c.tag) != "c":
                        continue
                    tipo = c.attrib.get("t")
                    if tipo == "s":
                        try:
                            idx = int(c.find("{*}v").text or 0)
                        except (AttributeError, TypeError, ValueError):
                            idx = 0
                        valor = compartidas[idx] if 0 <= idx < len(compartidas) else ""
                    elif tipo == "inlineStr":
                        valor = "".join(t.text or "" for t in c.iter()
                                        if _vocal_local(t.tag) == "t")
                    else:
                        v = c.find("{*}v")
                        valor = (v.text or "") if v is not None else ""
                    celdas_fila.append(_limpiar(valor))
                    celdas += 1
                if any(celdas_fila):
                    salida.append(_SEP.join(celdas_fila))
                if celdas > _MAX_CELDAS:
                    salida.append("… (hoja truncada por tamaño)")
                    break
    if not salida or not any(s.strip() for s in salida[1:]):
        raise ValueError("El archivo XLSX no contiene datos.")
    return "\n".join(salida)


def _texto_de_ods(ruta):
    """ODS (OpenDocument) a texto: hoja por hoja, fila por fila."""
    ns = {
        "table": "urn:oasis:names:tc:opendocument:xmlns:table:1.0",
        "office": "urn:oasis:names:tc:opendocument:xmlns:office:1.0",
        "text": "urn:oasis:names:tc:opendocument:xmlns:text:1.0",
    }
    with zipfile.ZipFile(ruta) as z:
        raiz = ET.fromstring(z.read("content.xml"))
    salida = []
    celdas = 0
    rep_fila = 1
    for tabla in raiz.iter("{%s}table" % ns["table"]):
        nombre = tabla.attrib.get("{%s}name" % ns["table"]) or "Hoja"
        salida.append("── %s ──" % _limpiar(nombre))
        for fila in tabla.iter("{%s}table-row" % ns["table"]):
            # filas repetidas declaradas (ODS compacta celdas vacías)
            rep_fila = int(fila.attrib.get(
                "{%s}number-rows-repeated" % ns["table"], "1"))
            celdas_fila = []
            for celda in fila.iter("{%s}table-cell" % ns["table"]):
                repeticiones = int(celda.attrib.get(
                    "{%s}number-columns-repeated" % ns["table"], "1"))
                if repeticiones > 1000:
                    repeticiones = 1000
                partes = []
                for p in celda.iter("{%s}p" % ns["text"]):
                    partes.append(_limpiar("".join(p.itertext())))
                valor = " ".join(x for x in partes if x).strip()
                if not valor:
                    valor = _limpiar(celda.attrib.get(
                        "{%s}value" % ns["office"]))
                for _ in range(repeticiones):
                    celdas_fila.append(valor)
                    celdas += 1
                if celdas > _MAX_CELDAS:
                    break
            while celdas_fila and not celdas_fila[-1]:
                celdas_fila.pop()
            if celdas_fila:
                salida.append(_SEP.join(celdas_fila))
            if celdas > _MAX_CELDAS:
                salida.append("… (hoja truncada por tamaño)")
                break
        if rep_fila > 1:
            # fila repetida: se repite el contenido (ODS la declara una vez)
            continue
    if not salida or not any(s.strip() for s in salida[1:]):
        raise ValueError("El archivo ODS no contiene datos.")
    return "\n".join(salida)


def texto_de_hoja(ruta, extension):
    """Despachador según extensión (`.csv`, `.xlsx`, `.ods`)."""
    ext = extension.lower()
    if ext == ".csv":
        return texto_de_csv(ruta)
    if ext == ".xlsx":
        return _texto_de_xlsx(ruta)
    if ext == ".ods":
        return _texto_de_ods(ruta)
    raise ValueError("Formato de hoja no soportado: %s" % extension)