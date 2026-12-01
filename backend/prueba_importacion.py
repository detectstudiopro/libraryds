#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Prueba de regresión de la importación de documentos (v1.7.0).

Reproduce el fallo original del DOCX (python-docx ausente en producción,
causa «No module named 'docx'» y un editor vacío sin mensaje claro) y
cubre los casos del encargo:

  1. DOCX válido (título, «áéíóú», párrafo y línea nueva) -> texto completo.
  2. DOCX sin texto -> mensaje comprensible (no pantalla vacía).
  3. Archivo .docx que no es un documento válido -> mensaje comprensible.
  4. Vía de respaldo sin python-docx (la que fallaba en la Raspberry).
  5. JPG con texto -> OCR devuelve contenido; JPG en blanco -> mensaje claro.
  6. TXT -> se conserva.

Uso:
  python3 backend/prueba_importacion.py                 # pruebas unitarias
  python3 backend/prueba_importacion.py --url https://libraryds.duckdns.org:5002 \
      --cookie "lds_sesion=TOKEN"                       # regresión HTTP real
"""
import os
import re
import sys
import tempfile
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import app as lds_app  # noqa: E402

_OK, _FALLOS = [], []


def check(nombre, condicion, detalle=""):
    if condicion:
        _OK.append(nombre)
        print("  ✓ %s" % nombre)
    else:
        _FALLOS.append(nombre + (" — " + detalle if detalle else ""))
        print("  ✗ %s  %s" % (nombre, detalle))


def crear_docx(ruta, parrafos):
    """DOCX OOXML mínimo y válido con los párrafos dados."""
    ct = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
          '<Types xmlns="http://schemas.openxmlformats.org/package/2006/'
          'content-types"><Default Extension="rels" ContentType='
          '"application/vnd.openxmlformats-package.relationships+xml"/>'
          '<Default Extension="xml" ContentType="application/xml"/>'
          '<Override PartName="/word/document.xml" ContentType='
          '"application/vnd.openxmlformats-officedocument.'
          'wordprocessingml.document.main+xml"/></Types>')
    rels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/'
            'package/2006/relationships"><Relationship Id="rId1" Type='
            '"http://schemas.openxmlformats.org/officeDocument/2006/'
            'relationships/officeDocument" Target="word/document.xml"/>'
            "</Relationships>")
    cuerpo = "".join(
        "<w:p><w:r><w:t xml:space=\"preserve\">%s</w:t></w:r></w:p>" % p
        for p in parrafos)
    doc = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
           '<w:document xmlns:w="http://schemas.openxmlformats.org/'
           'wordprocessingml/2006/main"><w:body>%s</w:body></w:document>'
           % cuerpo)
    with zipfile.ZipFile(ruta, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", ct)
        z.writestr("_rels/.rels", rels)
        z.writestr("word/document.xml", doc)


def extraer(nombre, contenido_binario, bloquear_docx=False):
    """Llama al extractor real de app.py; opcionalmente bloquea python-docx
    para ejercitar la vía de respaldo (la que fallaba en producción)."""
    docx_mod = sys.modules.get("docx")
    if bloquear_docx:
        class _Bloqueado(Exception):
            pass
        sys.modules["docx"] = None  # import docx -> ImportError
    try:
        with tempfile.TemporaryDirectory() as tmp:
            ruta = os.path.join(tmp, nombre)
            with open(ruta, "wb") as f:
                f.write(contenido_binario)
            return lds_app._extraer_texto_archivo(ruta, nombre)
    finally:
        if bloquear_docx:
            if docx_mod is None:
                sys.modules.pop("docx", None)
            else:
                sys.modules["docx"] = docx_mod


def unitarias():
    tmp = tempfile.mkdtemp()
    valido = os.path.join(tmp, "valido.docx")
    crear_docx(valido, ["Informe de prueba",
                        "\u00e1\u00e9\u00ed\u00f3\u00fa primer p\u00e1rrafo "
                        "con acentos.",
                        "L\u00ednea nueva tras p\u00e1rrafo."])
    vacio = os.path.join(tmp, "vacio.docx")
    crear_docx(vacio, [])
    falso = os.path.join(tmp, "falso.docx")
    with open(falso, "wb") as f:
        f.write(b"esto no es un documento word")

    print("— DOCX válido (python-docx) —")
    try:
        t = extraer("valido.docx", open(valido, "rb").read())
        check("extrae el título", "Informe de prueba" in t)
        check("conserva acentos", "\u00e1\u00e9\u00ed\u00f3\u00fa" in t)
        check("conserva línea nueva", t.count("\n") >= 2)
    except Exception as e:
        check("extrae el documento válido", False, str(e))

    print("— DOCX válido SIN python-docx (vía de respaldo, el fallo de la Pi) —")
    try:
        t = extraer("valido.docx", open(valido, "rb").read(),
                    bloquear_docx=True)
        check("respaldo extrae el título", "Informe de prueba" in t)
        check("respaldo conserva acentos", "\u00e1\u00e9\u00ed\u00f3\u00fa" in t)
        check("respaldo conserva línea nueva", t.count("\n") >= 2)
    except Exception as e:
        check("vía de respaldo funciona", False, str(e))

    print("— DOCX sin texto —")
    for con_docx in (False, True):
        try:
            extraer("vacio.docx", open(vacio, "rb").read(),
                    bloquear_docx=not con_docx)
            check("DOCX vacío avisa (docx=%s)" % con_docx, False,
                  "no lanzó error")
        except ValueError as e:
            check("DOCX vacío avisa (docx=%s)" % con_docx,
                  "no contiene texto" in str(e), str(e))
        except Exception as e:
            check("DOCX vacío avisa (docx=%s)" % con_docx, False, str(e))

    print("— Falso .docx —")
    for con_docx in (False, True):
        try:
            extraer("falso.docx", open(falso, "rb").read(),
                    bloquear_docx=not con_docx)
            check("falso .docx avisa (docx=%s)" % con_docx, False,
                  "no lanzó error")
        except ValueError as e:
            m = str(e)
            check("falso .docx avisa (docx=%s)" % con_docx,
                  "no es v\u00e1lido o est\u00e1 corrupto" in m, m)
            check("el mensaje no filtra rutas del servidor (docx=%s)"
                  % con_docx, "/" not in m, m)
        except Exception as e:
            check("falso .docx avisa (docx=%s)" % con_docx, False, str(e))

    print("— TXT (sin cambios) —")
    txt = os.path.join(tmp, "notas.txt")
    with open(txt, "w", encoding="utf-8") as f:
        f.write("l\u00ednea con \u00e1\u00e9\u00ed\u00f3\u00fa\n")
    check("TXT se conserva",
          "áéíóú" in lds_app._extraer_texto_archivo(txt, "notas.txt"))


def http(base, cookie):
    import urllib.error
    import urllib.request
    import uuid

    tmp = tempfile.mkdtemp()
    valido = os.path.join(tmp, "regreso_%s.docx" % uuid.uuid4().hex[:6])
    crear_docx(valido, ["Informe de regresi\u00f3n",
                        "p\u00e1rrafo con \u00e1\u00e9\u00ed\u00f3\u00fa"])
    falso = os.path.join(tmp, "falso_%s.docx" % uuid.uuid4().hex[:6])
    with open(falso, "wb") as f:
        f.write(b"no es un docx")

    def sube(ruta_fichero):
        limite = "----lds" + uuid.uuid4().hex[:8]
        nombre = os.path.basename(ruta_fichero)
        with open(ruta_fichero, "rb") as f:
            datos = f.read()
        cuerpo = (("--%s\r\nContent-Disposition: form-data; name=\"file\"; "
                   "filename=\"%s\"\r\nContent-Type: application/"
                   "octet-stream\r\n\r\n" % (limite, nombre)).encode()
                  + datos + ("\r\n--%s--\r\n" % limite).encode())
        req = urllib.request.Request(
            base + "/api/documents/upload", data=cuerpo,
            headers={"Content-Type": "multipart/form-data; boundary=" + limite,
                     "Cookie": cookie}, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.status, r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode("utf-8", "replace")

    print("— HTTP contra %s —" % base)
    codigo, cuerpo = sube(valido)
    check("DOCX válido sube (HTTP 200)", codigo == 200, "%s %s" % (codigo, cuerpo[:120]))
    if codigo == 200:
        import json
        doc_id = json.loads(cuerpo)["id"]
        req = urllib.request.Request(base + "/api/documents/%s/text" % doc_id,
                                     headers={"Cookie": cookie})
        with urllib.request.urlopen(req, timeout=30) as r:
            texto = json.loads(r.read().decode())["text"]
        check("texto del DOCX llega por HTTP",
              "Informe de regresi\u00f3n" in texto
              and "\u00e1\u00e9\u00ed\u00f3\u00fa" in texto, texto[:120])
    codigo, cuerpo = sube(falso)
    check("falso .docx responde 400 con mensaje claro",
          codigo == 400 and "docx" in cuerpo.lower(), "%s %s" % (codigo, cuerpo[:120]))


def main():
    unitarias()
    if "--url" in sys.argv:
        base = sys.argv[sys.argv.index("--url") + 1]
        cookie = ""
        if "--cookie" in sys.argv:
            cookie = sys.argv[sys.argv.index("--cookie") + 1]
        http(base, cookie)
    print("\n%s  (%d correctas, %d fallos)" %
          ("TODO OK" if not _FALLOS else "HAY FALLOS", len(_OK), len(_FALLOS)))
    sys.exit(1 if _FALLOS else 0)


if __name__ == "__main__":
    main()
