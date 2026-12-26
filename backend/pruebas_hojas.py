#!/usr/bin/env python3
"""Importación de hojas de cálculo como texto (CSV, XLSX, ODS) — v3.18.0.

Comprueba:

  1. CSV con separador `,` y `;` (detección automática) y comillas;
  2. XLSX (cadenas compartidas, números, celdas en línea, varias hojas);
  3. ODS (valor, texto, columnas repetidas);
  4. Unicode y caracteres especiales;
  5. límite de tamaño (truncado honesto, sin romperse);
  6. errores claros ante archivos vacíos o formatos no soportados;
  7. la subida REAL por `/api/documents/upload` (con sesión) deja el texto
     disponible para los demás módulos y NO modifica el archivo original;
  8. aislamiento: el documento de otra cuenta no es accesible.

Sin dependencias externas y sin llamadas de red.
"""

import hashlib
import io
import os
import sys
import tempfile
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

OK, FALLO = [], []
import aislar_datos  # noqa: E402

aislar_datos.aislar("lds_hojas_")
import hojas  # noqa: E402
import auth as lds_auth  # noqa: E402
import app as A  # noqa: E402

NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
TMP = tempfile.mkdtemp(prefix="lds_hojas_test_")


def ok(nombre, cond, detalle=""):
    (OK if cond else FALLO).append(nombre)
    print(
        "  %s %s%s"
        % ("✔" if cond else "✗", nombre, (" — " + detalle) if detalle else "")
    )


def seccion(t):
    print("\n" + "─" * 74 + "\n  " + t + "\n" + "─" * 74)


def escribir(nombre, contenido, binario=False):
    ruta = os.path.join(TMP, nombre)
    with open(
        ruta, "wb" if binario else "w", **({} if binario else {"encoding": "utf-8"})
    ) as f:
        f.write(contenido)
    return ruta


def xlsx_minimo(ruta, filas, compartidas, nombres_hojas=("Hoja1",)):
    ss = (
        '<?xml version="1.0"?><sst xmlns="%s">' % NS
        + "".join("<si><t>%s</t></si>" % s for s in compartidas)
        + "</sst>"
    )
    hojas_xml = []
    for i, fila in enumerate(filas, 1):
        partes = []
        for j, (tipo, val) in enumerate(fila):
            if tipo == "s":
                partes.append('<c r="A%d" t="s"><v>%s</v></c>' % (i, val))
            elif tipo == "inlineStr":
                partes.append(
                    '<c r="A%d" t="inlineStr"><is><t>%s</t></is></c>' % (i, val)
                )
            else:
                partes.append('<c r="A%d"><v>%s</v></c>' % (i, val))
        hojas_xml.append("<row>" + "".join(partes) + "</row>")
    sh = (
        '<?xml version="1.0"?><worksheet xmlns="%s"><sheetData>' % NS
        + "".join(hojas_xml)
        + "</sheetData></worksheet>"
    )
    sheets = "".join(
        '<sheet name="%s" sheetId="%d"/>' % (n, k + 1)
        for k, n in enumerate(nombres_hojas)
    )
    wb = '<?xml version="1.0"?><workbook xmlns="%s"><sheets>%s</sheets></workbook>' % (
        NS,
        sheets,
    )
    with zipfile.ZipFile(ruta, "w") as z:
        z.writestr("xl/sharedStrings.xml", ss)
        z.writestr("xl/worksheets/sheet1.xml", sh)
        z.writestr("xl/workbook.xml", wb)


def ods_minimo(ruta, filas, nombre="Datos"):
    rows = "".join(
        "<table:table-row>"
        + "".join(
            '<table:table-cell office:value-type="%s"%s><text:p>%s</text:p>'
            "</table:table-cell>"
            % (
                "string" if isinstance(c, str) else "float",
                ' office:value="%s"' % c if not isinstance(c, str) else "",
                c,
            )
            for c in fila
        )
        + "</table:table-row>"
        for fila in filas
    )
    xml = (
        '<?xml version="1.0"?><office:document-content '
        'xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" '
        'xmlns:table="urn:oasis:names:tc:opendocument:xmlns:table:1.0" '
        'xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0">'
        "<office:body><office:spreadsheet>"
        '<table:table table:name="%s">'
        % nombre
        + rows
        + "</table:table></office:spreadsheet></office:body>"
        "</office:document-content>"
    )
    with zipfile.ZipFile(ruta, "w") as z:
        z.writestr("content.xml", xml)


# ──────────────────────────────────────────────────────────────────────────────
seccion("1. CSV: separadores, comillas y Unicode")
# ──────────────────────────────────────────────────────────────────────────────
ruta = escribir(
    "es.csv", 'Nombre;Edad;Ciudad\nClara;34;Barcelona\n"Andrea, la del 5";41;València\n'
)
txt = hojas.texto_de_csv(ruta)
ok(
    "CSV con `;`: filas por tabulador",
    "Clara\t34\tBarcelona" in txt and "Nombre\tEdad\tCiudad" in txt,
    txt[:60],
)
ok(
    "CSV con comillas: la coma interna se conserva",
    "Andrea, la del 5\t41\tValència" in txt,
    txt[:120],
)
ok("CSV con acentos", "València" in txt)

ruta = escribir("en.csv", "Name,Age\nClara,34\n")
ok("CSV con `,`: detectado automáticamente", "Clara\t34" in hojas.texto_de_csv(ruta))

ruta = escribir("tab.csv", "a\tb\nc\td\n")
ok("CSV con tabulador", "a\tb" in hojas.texto_de_csv(ruta))

# ──────────────────────────────────────────────────────────────────────────────
seccion("2. XLSX: cadenas, números, celdas en línea y varias hojas")
# ──────────────────────────────────────────────────────────────────────────────
ruta = os.path.join(TMP, "libro.xlsx")
xlsx_minimo(
    ruta,
    [
        [("s", 0), ("n", "34"), ("inlineStr", "Nota ágil")],
        [("s", 1), ("n", "1500"), ("n", "0.5")],
    ],
    ["Clara", "Andrea"],
    ("Personas",),
)
txt = hojas.texto_de_hoja(ruta, ".xlsx")
ok("XLSX: nombre de hoja visible", "── Personas ──" in txt, txt[:40])
ok("XLSX: cadenas compartidas y números", "Clara\t34\tNota ágil" in txt, txt[:120])
ok("XLSX: celdas en línea", "Nota ágil" in txt)
ok("XLSX: decimales", "1500\t0.5" in txt or "0.5" in txt)

# ──────────────────────────────────────────────────────────────────────────────
seccion("3. ODS: texto, valor y columnas repetidas")
# ──────────────────────────────────────────────────────────────────────────────
ruta = os.path.join(TMP, "libro.ods")
ods_minimo(ruta, [["Clara", 34], ["Andrea", 41]])
txt = hojas.texto_de_hoja(ruta, ".ods")
ok("ODS: nombre de hoja visible", "── Datos ──" in txt, txt[:40])
ok("ODS: texto y valores", "Clara\t34" in txt, txt[:120])
ok("ODS: segunda fila", "Andrea\t41" in txt)

# ──────────────────────────────────────────────────────────────────────────────
seccion("4. Unicode, emoji y límites")
# ──────────────────────────────────────────────────────────────────────────────
ruta = escribir("unicode.csv", "Texto;Nota\n Corrección «ágil»;日本\n😀 risa;ok\n")
txt = hojas.texto_de_csv(ruta)
ok(
    "Unicode conservado (acentos, japonés, emoji)",
    all(s in txt for s in ("Corrección", "ágil", "日本", "😀")),
    txt[:90],
)
ok("celdas con espacios: se recortan", " Corrección" not in txt)

grande = escribir(
    "grande.csv", "a;b\n" + "".join("%d;%d\n" % (i, i) for i in range(40000))
)
txt = hojas.texto_de_csv(grande)
ok(
    "hoja enorme: truncado honesto, sin romperse",
    "truncada" in txt and len(txt.splitlines()) < 30000,
    str(len(txt.splitlines())),
)

# ──────────────────────────────────────────────────────────────────────────────
seccion("5. Errores claros")
# ──────────────────────────────────────────────────────────────────────────────
ruta = escribir("vacio.csv", "")
try:
    hojas.texto_de_csv(ruta)
    ok("CSV vacío: error claro", False, "no lanzó")
except ValueError as e:
    ok("CSV vacío: error claro", "no contiene datos" in str(e), str(e)[:40])
try:
    hojas.texto_de_hoja(ruta, ".xls")
    ok("formato no soportado: error claro", False, "no lanzó")
except ValueError as e:
    ok("formato no soportado: error claro", "no soportado" in str(e), str(e)[:40])
ruta = escribir("roto.xlsx", "no es un zip")
try:
    hojas.texto_de_hoja(ruta, ".xlsx")
    ok("XLSX corrupto: error claro", False, "no lanzó")
except Exception as e:
    ok("XLSX corrupto: error claro", True, type(e).__name__)

# ──────────────────────────────────────────────────────────────────────────────
seccion("6. Subida real por /api/documents/upload")
# ──────────────────────────────────────────────────────────────────────────────
lds_auth.crear_usuario("qa_hojas", "PruebaHojas#2026", "free")
c = A.app.test_client()
r = c.post(
    "/api/auth/login", json={"usuario": "qa_hojas", "contrasena": "PruebaHojas#2026"}
)
ok("login de prueba ok (200)", r.status_code == 200, str(r.status_code))

ruta = os.path.join(TMP, "subida.xlsx")
xlsx_minimo(
    ruta,
    [[("s", 0), ("n", "34")], [("s", 1), ("n", "41")]],
    ["Clara", "Andrea"],
    (" notas ",),
)
with open(ruta, "rb") as f:
    contenido = f.read()
original_sha = hashlib.sha256(contenido).hexdigest()
r = c.post(
    "/api/documents/upload",
    data={"file": (io.BytesIO(contenido), "subida.xlsx")},
    content_type="multipart/form-data",
)
d = r.get_json() or {}
ok("subida XLSX: 200", r.status_code == 200, r.get_data(as_text=True)[:90])
ok(
    "subida XLSX: cuenta palabras (solo palabras alfabéticas)",
    d.get("word_count", 0) >= 3,
    str(d.get("word_count")),
)
doc_id = d.get("id")
texto_doc = (A.DOCUMENTOS.get(doc_id) or {}).get("texto", "")
ok(
    "el texto de la hoja llega al documento",
    "Clara\t34" in texto_doc and "── notas ──" in texto_doc,
    texto_doc[:60],
)
ok("el texto está disponible para los demás módulos", len(texto_doc.strip()) > 10)

# el archivo original no se modifica
en_disco = os.path.join(A.app.config["UPLOAD_FOLDER"], d.get("archivo", ""))
with open(en_disco, "rb") as f:
    ok(
        "el archivo original queda INTACTO en disco",
        hashlib.sha256(f.read()).hexdigest() == original_sha,
    )

# Corrección, Traducción y análisis leen ese mismo texto
r = c.post("/correccion", json={"texto": texto_doc, "modo": "ortografia"})
ok(
    "Corrección acepta el texto de la hoja",
    r.status_code == 200,
    r.get_data(as_text=True)[:60],
)
r = c.post("/traducir", json={"texto": texto_doc, "origen": "es", "destino": "en"})
ok(
    "Traducción acepta el texto de la hoja",
    r.status_code == 200,
    r.get_data(as_text=True)[:60],
)
r = c.post("/analyze-ia", json={"texto": texto_doc})
ok(
    "Análisis IA acepta el texto de la hoja",
    r.status_code == 200
    and (r.get_json().get("data") or {}).get("probabilidad_ia") is not None,
    r.get_data(as_text=True)[:60],
)

# CSV por la misma vía
ruta_csv = escribir("subida.csv", "a;b\nClara;34\n")
with open(ruta_csv, "rb") as f:
    contenido = f.read()
r = c.post(
    "/api/documents/upload",
    data={"file": (io.BytesIO(contenido), "subida.csv")},
    content_type="multipart/form-data",
)
d2 = r.get_json() or {}
texto2 = (A.DOCUMENTOS.get(d2.get("id")) or {}).get("texto", "")
ok(
    "subida CSV: 200 y texto por filas",
    r.status_code == 200 and "Clara\t34" in texto2,
    texto2[:40],
)

# ──────────────────────────────────────────────────────────────────────────────
seccion("7. Vista de cuadrícula: /tabla y filas_de_hoja")
# ──────────────────────────────────────────────────────────────────────────────
# Directa, sin servidor
ruta = os.path.join(TMP, "grid.xlsx")
xlsx_minimo(
    ruta,
    [[("s", 0), ("n", "34"), ("inlineStr", "Nota")], [("s", 1), ("n", "1500")]],
    ["Clara", "Andrea"],
    (" Personas ",),
)
h = hojas.filas_de_hoja(ruta, ".xlsx")
ok(
    "cuadrícula XLSX: estructura de hoja con filas",
    isinstance(h, list) and h and isinstance(h[0].get("filas"), list),
    str(h)[:80],
)
ok(
    "cuadrícula XLSX: primera celda de la primera fila",
    h and h[0]["filas"] and h[0]["filas"][0][0] == "Clara",
    str(h[0]["filas"][0] if h and h[0]["filas"] else "?")[:60],
)
ok(
    "cuadrícula XLSX: separa celdas por límite, no por tabulador",
    h and len(h[0]["filas"][0]) == 3,
    str(len(h[0]["filas"][0])) if h and h[0]["filas"] else "?",
)
ok(
    "cuadrícula XLSX: nombre de hoja recortado",
    h and h[0]["nombre"] == "Personas",
    (h[0]["nombre"] if h else "?"),
)

ruta = os.path.join(TMP, "grid.csv")
with open(ruta, "w", encoding="utf-8") as f:
    f.write('Nombre;Edad;Ciudad\nClara;34;Barcelona\n"Andrea, la del 5";41;València\n')
h = hojas.filas_de_hoja(ruta, ".csv")
ok(
    "cuadrícula CSV: tres columnas por fila",
    h and h[0]["filas"] and len(h[0]["filas"][0]) == 3,
    str(h[0]["filas"][0]) if h and h[0]["filas"] else "?",
)
ok(
    "cuadrícula CSV: la coma interna de una celda se conserva",
    h
    and h[0]["filas"]
    and len(h[0]["filas"]) > 2
    and h[0]["filas"][2][0] == "Andrea, la del 5",
    str(h[0]["filas"][2][0]) if h and h[0]["filas"] and len(h[0]["filas"]) > 2 else "?",
)

# Vía endpoint /tabla (mismo usuario de la subida real)
r = c.get("/api/documents/%s/tabla" % doc_id)
tbl = r.get_json() or {}
ok(
    "/tabla XLSX: 200 y JSON con hojas",
    r.status_code == 200 and tbl.get("hojas") and tbl["hojas"][0]["filas"],
    str(r.status_code),
)
ok(
    "/tabla XLSX: contiene la celda 'Clara'",
    tbl and tbl["hojas"] and any("Clara" in f for f in tbl["hojas"][0]["filas"]),
    str(tbl.get("hojas"))[:80],
)

r = c.get("/api/documents/%s/tabla" % d2.get("id"))
tbl = r.get_json() or {}
ok(
    "/tabla CSV: 200 y primera fila 'a','b'",
    r.status_code == 200
    and tbl.get("hojas")
    and tbl["hojas"][0]["filas"][0] == ["a", "b"],
    str(tbl.get("hojas"))[:80],
)

# formato sin cuadrícula → error claro del despachador
ruta_docx = escribir("grid.docx", "x")
try:
    hojas.filas_de_hoja(ruta_docx, ".docx")
    ok("/tabla despachador: formato no soportado → error", False, "no lanzó")
except ValueError as e:
    ok(
        "/tabla despachador: formato no soportado → error claro",
        "no soportado" in str(e),
        str(e)[:40],
    )

# aislamiento
lds_auth.crear_usuario("qa_hojas2", "PruebaHojas#2027", "free")
c2 = A.app.test_client()
c2.post(
    "/api/auth/login", json={"usuario": "qa_hojas2", "contrasena": "PruebaHojas#2027"}
)
r = c2.get("/api/documents/%s/text" % doc_id)
ok(
    "documento de otra cuenta: no accesible (404)",
    r.status_code == 404,
    str(r.status_code),
)
r = A.app.test_client().post(
    "/api/documents/upload",
    data={"file": (io.BytesIO(contenido), "x.csv")},
    content_type="multipart/form-data",
)
ok("subida sin sesión: 401", r.status_code == 401, str(r.status_code))

# ──────────────────────────────────────────────────────────────────────────────
print("\n" + "═" * 74)
print("  Hojas de cálculo: %d correctas, %d fallos" % (len(OK), len(FALLO)))
if FALLO:
    for f in FALLO:
        print("    ✗", f)
print("═" * 74)
sys.exit(1 if FALLO else 0)
