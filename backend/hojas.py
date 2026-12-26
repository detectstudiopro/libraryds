# -*- coding: utf-8 -*-
"""Lectura de hojas de cálculo como texto y cuadrícula (CSV, XLSX, ODS).

Sin dependencias externas. Forense 2026-12-23: se respeta la posición real
de cada celda (referencia XLSX / covered-cell ODS), el orden y nombre de
hojas del workbook, fechas/booleanos/porcentajes por formato, fórmulas sin
valor cacheado marcadas, y CSV UTF-16/cp1252. Nunca modifica el original.
"""
import csv
import datetime
import io
import posixpath
import re
import zipfile
import xml.etree.ElementTree as ET

_SEP = "\t"
_MAX_CELDAS = 200000
_MAX_FILAS_TEXTO = 20000
_MAX_XML = 64 * 1024 * 1024
_CELDAS_VISTA = 50000
_FILAS_VISTA = 5000

def _limpiar(valor):
    return re.sub(r"[\t\r\n]+", " ", str(valor or "")).strip()

def _leer_miembro(z, nombre):
    info = z.getinfo(nombre)
    if info.file_size > _MAX_XML:
        raise ValueError("El archivo contiene una parte demasiado grande (%s)." % nombre)
    return z.read(nombre)

def _xml(z, nombre):
    return ET.fromstring(_leer_miembro(z, nombre))

def _local(tag):
    return str(tag).rsplit("}", 1)[-1].lower()

def _attr(el, nombre, defecto=""):
    if el is None: return defecto
    for k, v in el.attrib.items():
        if _local(k) == nombre.lower() and v not in (None, ""):
            return v
    return defecto

# ── CSV ─────────────────────────────────────────────────────────────────────
def _decodificar_csv(bruto):
    if bruto.startswith((b"\xff\xfe", b"\xfe\xff")):
        return bruto.decode("utf-16")
    if bruto.startswith(b"\xef\xbb\xbf"):
        return bruto.decode("utf-8-sig")
    # UTF-16 sin BOM: muchos NUL en posiciones pares/impares.
    if len(bruto) >= 4:
        pares = bruto[0:2000:2].count(0); impares = bruto[1:2000:2].count(0)
        if impares > 20 and pares == 0:
            return bruto.decode("utf-16-le", errors="replace")
        if pares > 20 and impares == 0:
            return bruto.decode("utf-16-be", errors="replace")
    try:
        return bruto.decode("utf-8")
    except UnicodeDecodeError:
        # Excel Windows en ca/es suele guardar cp1252: 0x93/94 comillas, 0x80 €.
        return bruto.decode("cp1252", errors="replace")

def _delimitador(contenido):
    muestra = [l for l in contenido.splitlines() if l.strip()][:20]
    mejor, mejor_puntos = ",", -1
    for delim in (";", "\t", ",", "|"):
        conteos = []
        for linea in muestra:
            try:
                fila = next(csv.reader([linea], delimiter=delim))
            except Exception:
                fila = [linea]
            conteos.append(len(fila) - 1)
        if not conteos or max(conteos) == 0:
            puntos = -1
        else:
            # Premia presencia en muchas líneas y consistencia; ; gana en
            # CSV es/ca con decimales 1.234,56 aunque haya comas internas.
            puntos = sum(1 for c in conteos if c > 0) * 10 + min(conteos)
            if delim == ";": puntos += 2
        if puntos > mejor_puntos:
            mejor, mejor_puntos = delim, puntos
    return mejor

def _filas_csv(ruta, max_filas):
    with open(ruta, "rb") as f:
        contenido = _decodificar_csv(f.read())
    contenido = contenido.replace("\x00", "")
    lector = csv.reader(io.StringIO(contenido), delimiter=_delimitador(contenido))
    filas, truncado = [], False
    for fila in lector:
        if not any(str(c).strip() for c in fila):
            continue
        filas.append([_limpiar(c) for c in fila])
        if len(filas) >= max_filas:
            truncado = True
            break
    if not filas:
        raise ValueError("El archivo CSV no contiene datos.")
    return filas, truncado

def texto_de_csv(ruta):
    filas, truncado = _filas_csv(ruta, _MAX_FILAS_TEXTO)
    salida = [_SEP.join(f) for f in filas]
    if truncado:
        salida.append("… (hoja truncada por tamaño)")
    return "\n".join(salida)

def _filas_de_csv(ruta):
    filas, _ = _filas_csv(ruta, _FILAS_VISTA)
    return [{"nombre": "Hoja 1", "filas": filas}]

# ── XLSX ────────────────────────────────────────────────────────────────────
_FORMATOS_FECHA_BUILTIN = set(range(14, 23)) | set(range(27, 37)) | {45,46,47,50,57}
def _formatos_xlsx(z, nombres):
    """style index -> código numFmt (para fecha/hora/porcentaje)."""
    if "xl/styles.xml" not in nombres:
        return {}
    try:
        raiz = _xml(z, "xl/styles.xml")
    except Exception:
        return {}
    personalizados = {}
    for el in raiz.iter():
        if _local(el.tag) == "numfmt":
            try: personalizados[int(_attr(el, "numfmtid"))] = _attr(el, "formatcode")
            except ValueError: pass
    formatos = {}
    for el in raiz.iter():
        if _local(el.tag) != "cellxfs":
            continue
        for i, xf in enumerate([h for h in el if _local(h.tag) == "xf"]):
            try: fid = int(_attr(xf, "numfmtid", "0"))
            except ValueError: fid = 0
            formatos[i] = (fid, personalizados.get(fid, ""))
    return formatos

def _es_fecha(fid, codigo):
    if fid in _FORMATOS_FECHA_BUILTIN:
        return True
    c = re.sub(r'"[^"]*"|\[[^\]]*\]', "", codigo or "").lower()
    return bool(re.search(r"(^|[^a-z])(yyyy|yy|dd|d|mmmm|mmm|hh|ss)([^a-z]|$)", c)) and \
        bool(re.search(r"[/\-: ]", c))

def _valor_xlsx(c, compartidas, formatos):
    tipo = _attr(c, "t")
    formula = next((h for h in c if _local(h.tag) == "f"), None)
    v = next((h for h in c if _local(h.tag) == "v"), None)
    crudo = (v.text or "") if v is not None else ""
    if tipo == "s":
        try: idx = int(crudo)
        except ValueError: idx = -1
        return compartidas[idx] if 0 <= idx < len(compartidas) else ""
    if tipo == "inlineStr":
        return "".join(t.text or "" for t in c.iter() if _local(t.tag) == "t")
    if tipo == "str":
        return crudo
    if tipo == "b":
        return "VERDADERO" if crudo in ("1", "true", "TRUE") else "FALSO"
    if tipo == "e":
        return crudo or "#ERROR"
    if crudo == "":
        if formula is not None:
            texto_f = "".join(formula.itertext()).strip()
            return "[fórmula sin valor calculado: =%s]" % texto_f if texto_f else "[fórmula sin valor calculado]"
        return ""
    # Numérico: formato manda (fecha, porcentaje, hora).
    try:
        estilo = int(_attr(c, "s", "-1"))
    except ValueError:
        estilo = -1
    fid, codigo = formatos.get(estilo, (0, ""))
    try:
        numero = float(crudo)
    except ValueError:
        return crudo
    if _es_fecha(fid, codigo):
        base = datetime.datetime(1899, 12, 30)
        try:
            fecha = base + datetime.timedelta(days=numero)
        except OverflowError:
            return crudo
        if numero < 1:
            return fecha.strftime("%H:%M:%S")
        if abs(numero - int(numero)) < 1e-9:
            return fecha.strftime("%d/%m/%Y")
        return fecha.strftime("%d/%m/%Y %H:%M")
    if "%" in (codigo or "") or fid in (9, 10):
        valor = numero * 100
        return ("%g" % valor).replace(".", ",") + "%"
    if numero == int(numero) and abs(numero) < 1e15:
        return str(int(numero))
    return ("%r" % numero)

def _columna_de_ref(ref):
    m = re.match(r"([A-Za-z]+)", ref or "")
    if not m: return None
    col = 0
    for ch in m.group(1).upper():
        col = col * 26 + (ord(ch) - 64)
    return col - 1

def _hojas_xlsx(ruta):
    with zipfile.ZipFile(ruta) as z:
        nombres = z.namelist(); conjunto = set(nombres)
        compartidas = []
        if "xl/sharedStrings.xml" in conjunto:
            raiz = _xml(z, "xl/sharedStrings.xml")
            for si in raiz:
                if _local(si.tag) == "si":
                    compartidas.append("".join(t.text or "" for t in si.iter() if _local(t.tag) == "t"))
        formatos = _formatos_xlsx(z, conjunto)
        # Orden/nombre/destino reales: workbook.xml + rels (no nombre de fichero).
        orden = []
        try:
            wb = _xml(z, "xl/workbook.xml")
            rels = {}
            if "xl/_rels/workbook.xml.rels" in conjunto:
                for rel in _xml(z, "xl/_rels/workbook.xml.rels").iter():
                    if _local(rel.tag) == "relationship":
                        rels[_attr(rel, "id")] = _attr(rel, "target")
            for hoja in wb.iter():
                if _local(hoja.tag) != "sheet":
                    continue
                rid = next((v for k, v in hoja.attrib.items() if _local(k) == "id" and ":" in k or k.endswith("}id")), "")
                target = rels.get(rid, "")
                if target:
                    destino = posixpath.normpath(posixpath.join("xl", target)).lstrip("/")
                else:
                    destino = ""
                orden.append((_attr(hoja, "name") or "Hoja", destino))
        except Exception:
            orden = []
        if not orden or not any(d in conjunto for _, d in orden):
            ficheros = sorted([n for n in nombres if re.match(r"xl/worksheets/sheet\d+\.xml$", n)],
                              key=lambda n: int(re.search(r"(\d+)", n.rsplit("/",1)[-1]).group(1)))
            titulos = [n for n, _ in orden]
            orden = [(titulos[i] if i < len(titulos) else "Hoja %d" % (i+1), f)
                     for i, f in enumerate(ficheros)]
        salida = []
        for titulo, destino in orden:
            if destino not in conjunto:
                continue
            raiz = _xml(z, destino)
            filas = []
            for fila_el in raiz.iter():
                if _local(fila_el.tag) != "row":
                    continue
                celdas = {}
                siguiente = 0
                for c in fila_el:
                    if _local(c.tag) != "c":
                        continue
                    col = _columna_de_ref(_attr(c, "r"))
                    if col is None or col in celdas:
                        col = siguiente
                        while col in celdas: col += 1
                    celdas[col] = _limpiar(_valor_xlsx(c, compartidas, formatos))
                    siguiente = max(siguiente, col + 1)
                if celdas and any(celdas.values()):
                    ancho = max(celdas) + 1
                    filas.append([celdas.get(i, "") for i in range(ancho)])
            salida.append({"nombre": _limpiar(titulo) or "Hoja", "filas": filas})
    if not salida or not any(h["filas"] for h in salida):
        raise ValueError("El archivo XLSX no contiene datos.")
    return salida

# ── ODS ─────────────────────────────────────────────────────────────────────
def _texto_celda_ods(celda):
    tipo = _attr(celda, "value-type")
    # Texto visible de los párrafos (respeta text:s/tab/line-break).
    partes = []
    def recorre(el):
        if el.text: partes.append(el.text)
        for h in el:
            n = _local(h.tag)
            if n == "s":
                try: partes.append(" " * max(1, min(50, int(_attr(h, "c", "1")))))
                except ValueError: partes.append(" ")
            elif n == "tab": partes.append(" ")
            elif n == "line-break": partes.append(" ")
            elif n in ("annotation", "note"): pass
            else: recorre(h)
            if h.tail: partes.append(h.tail)
    for p in celda:
        if _local(p.tag) in ("p", "h"):
            recorre(p); partes.append(" ")
    visible = _limpiar(" ".join(partes))
    if tipo == "boolean":
        return "VERDADERO" if _attr(celda, "boolean-value") == "true" else "FALSO"
    if tipo == "date":
        fecha = _attr(celda, "date-value")
        if fecha:
            try:
                return datetime.date.fromisoformat(fecha[:10]).strftime("%d/%m/%Y")
            except ValueError:
                return fecha
    if tipo == "time":
        dur = _attr(celda, "time-value")
        m = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:([\d.]+)S)?", dur or "")
        if m:
            return "%02d:%02d:%02d" % (int(m.group(1) or 0), int(m.group(2) or 0), int(float(m.group(3) or 0)))
        return visible or dur
    if visible:
        return visible
    valor = _attr(celda, "value")
    if valor:
        try:
            numero = float(valor)
            return str(int(numero)) if numero == int(numero) else ("%r" % numero)
        except ValueError:
            return valor
    return ""

def _hojas_ods(ruta):
    with zipfile.ZipFile(ruta) as z:
        raiz = _xml(z, "content.xml")
    # Solo tablas de primer nivel en spreadsheet (las anidadas no son hojas).
    tablas = []
    for el in raiz.iter():
        if _local(el.tag) == "spreadsheet":
            tablas = [h for h in el if _local(h.tag) == "table"]
            break
    if not tablas:
        tablas = [el for el in raiz.iter() if _local(el.tag) == "table"]
    salida = []
    for tabla in tablas:
        filas = []
        for fila_el in tabla:
            if _local(fila_el.tag) not in ("table-row", "table-header-rows"):
                continue
            filas_el = [fila_el] if _local(fila_el.tag) == "table-row" else \
                [h for h in fila_el if _local(h.tag) == "table-row"]
            for fe in filas_el:
                try: rep_fila = int(_attr(fe, "number-rows-repeated", "1"))
                except ValueError: rep_fila = 1
                celdas = []
                for celda in fe:
                    if _local(celda.tag) not in ("table-cell", "covered-table-cell"):
                        continue
                    try: rep = int(_attr(celda, "number-columns-repeated", "1"))
                    except ValueError: rep = 1
                    rep = max(1, min(rep, 1024))
                    valor = "" if _local(celda.tag) == "covered-table-cell" else _texto_celda_ods(celda)
                    celdas.extend([valor] * rep)
                while celdas and not celdas[-1]:
                    celdas.pop()
                if any(celdas):
                    for _ in range(max(1, min(rep_fila, 1000))):
                        filas.append(list(celdas))
                        if len(filas) >= _MAX_FILAS_TEXTO: break
        salida.append({"nombre": _limpiar(_attr(tabla, "name")) or "Hoja", "filas": filas})
    if not salida or not any(h["filas"] for h in salida):
        raise ValueError("El archivo ODS no contiene datos.")
    return salida

def _hojas(ruta, extension):
    ext = extension.lower()
    if ext == ".csv": return _filas_de_csv(ruta)
    if ext == ".xlsx": return _hojas_xlsx(ruta)
    if ext == ".ods": return _hojas_ods(ruta)
    raise ValueError("Formato de hoja no soportado: %s" % extension)

def texto_de_hoja(ruta, extension):
    ext = extension.lower()
    if ext == ".csv": return texto_de_csv(ruta)
    hojas = _hojas(ruta, ext)
    salida, celdas, truncado = [], 0, False
    for hoja in hojas:
        salida.append("── %s ──" % hoja["nombre"])
        for fila in hoja["filas"]:
            salida.append(_SEP.join(fila)); celdas += max(1, len(fila))
            if celdas > _MAX_CELDAS or len(salida) > _MAX_FILAS_TEXTO:
                truncado = True; break
        if truncado: break
    if truncado:
        salida.append("… (hoja truncada por tamaño)")
    if not any(s.strip() and not s.startswith("──") for s in salida):
        raise ValueError("El archivo %s no contiene datos." % ext[1:].upper())
    return "\n".join(salida)

def filas_de_hoja(ruta, extension):
    hojas = _hojas(ruta, extension)
    salida, celdas = [], 0
    for hoja in hojas:
        filas = []
        for fila in hoja["filas"][:_FILAS_VISTA]:
            filas.append(list(fila)); celdas += max(1, len(fila))
            if celdas > _CELDAS_VISTA:
                filas.append(["… (hoja truncada por tamaño)"]); break
        if filas:
            salida.append({"nombre": hoja["nombre"], "filas": filas})
        if celdas > _CELDAS_VISTA: break
    if not salida:
        raise ValueError("El archivo no contiene datos.")
    return salida
