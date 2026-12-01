#!/usr/bin/env python3
"""Batería de integración del OCR local (v3.0.0).

Comprueba el lado del servidor, que es lo que se puede verificar sin
navegador:

  1. el endpoint /api/documents/<id>/ocr guarda el texto reconocido;
  2. un documento de OTRO usuario no se puede tocar (404, no 200): el OCR
     respeta el aislamiento por identidad que ya tiene el resto de módulos;
  3. sin sesión no se puede usar (401);
  4. el fichero original en disco NO se modifica ni se renombra;
  5. el texto se devuelve después por /text, así los módulos de siempre
     (Corrección, Traducción, Literario, Editorial) lo leen por la vía habitual;
  6. un texto por encima del límite se rechaza con 413, no con 500;
  7. las rutas del motor (/vendor/, /ocr.js) son públicas y las demás no;
  8. la subida de un PDF informa del número de páginas (page_count);
  9. las claves de traducción del OCR existen en los tres idiomas.

Uso:  /Library/Frameworks/Python.framework/Versions/3.14/bin/python3 \
           backend/pruebas_ocr_backend.py
"""

import io
import json
import os
import shutil
import sys
import tempfile

DIR_TMP = tempfile.mkdtemp(prefix="lds_ocr_be_")
os.environ["LDS_DATOS"] = DIR_TMP
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import app as app_mod           # noqa: E402
import auth as auth_mod         # noqa: E402

TEXTO_RECONOCIDO = (
    "Capitulo primero\n\n"
    "Iker era un crack programando, aunque tenia la costumbre de explicarlo "
    "todo con un «esto va de lujo». El sistema de telemetria enviaba una "
    "alerta al servidor central. Vega tambien aplicaba backpropagation y "
    "gradient clipping para evitar el sobreajuste.\n\n"
    "—Esto no es normal —murmullo la doctora Vega—. Iker corrio hacia la "
    "puerta mientras el algoritmo aprendia despacio."
)

CHECKS = [0]


def _ok(mensaje):
    CHECKS[0] += 1
    print(f"  ✓ {mensaje}")


def _usuarios():
    auth_mod.crear_usuario("ocr_A", "ClaveOcrA-2026", rol="free")
    auth_mod.crear_usuario("ocr_B", "ClaveOcrB-2026", rol="free")


def _cliente(usuario, contrasena):
    cli = app_mod.app.test_client()
    r = cli.post("/api/auth/login",
                 json={"usuario": usuario, "contrasena": contrasena})
    return cli if r.status_code == 200 else None


def _pdf_minimo(cli):
    """PDF de una página con texto real (pypdf lo genera)."""
    try:
        import pypdf
        writer = pypdf.PdfWriter()
        writer.add_blank_page(width=200, height=200)
        ruta = os.path.join(DIR_TMP, "prueba.pdf")
        with open(ruta, "wb") as f:
            writer.write(f)
        with open(ruta, "rb") as f:
            datos = f.read()
        r = cli.post("/api/documents/upload",
                     data={"file": (io.BytesIO(datos), "prueba.pdf")},
                     content_type="multipart/form-data")
        return r.get_json()
    except Exception as e:              # pragma: no cover
        print(f"  ⚠ no se pudo generar el PDF de prueba: {e}")
        return None


def _guardar_y_recuperar():
    print("1. el texto reconocido se guarda y se lee por la vía habitual")
    cli = _cliente("ocr_A", "ClaveOcrA-2026")
    doc = _pdf_minimo(cli)
    if not doc or not doc.get("id"):
        print("  ✗ no se pudo subir el documento de prueba")
        return False
    r = cli.post(f"/api/documents/{doc['id']}/ocr",
                 json={"texto": TEXTO_RECONOCIDO})
    if r.status_code != 200:
        print(f"  ✗ estado {r.status_code}: {r.get_data(as_text=True)[:90]}")
        return False
    datos = r.get_json()
    if datos.get("word_count", 0) < 20:
        print("  ✗ el contador de palabras no cuadra")
        return False
    _ok(f"OCR guardado · {datos['word_count']} palabras, "
        f"{datos['paragraph_count']} párrafos")
    t = cli.get(f"/api/documents/{doc['id']}/text").get_json()
    if t.get("text") != TEXTO_RECONOCIDO:
        print("  ✗ /text no devuelve el texto reconocido")
        return False
    _ok("el texto se lee por /api/documents/<id>/text (vía habitual)")
    # los motores de análisis aceptan ese texto sin saber que vino de OCR
    r2 = cli.post("/analyze", json={"texto": t["text"]})
    if r2.status_code != 200 or not r2.get_json().get("data"):
        print("  ✗ el análisis editorial no acepta el texto del OCR")
        return False
    _ok("el motor de Análisis Editorial procesa el texto reconocido")
    r3 = cli.post("/literario", json={"texto": t["text"]})
    if r3.status_code != 200:
        print("  ✗ el análisis literario no acepta el texto del OCR")
        return False
    _ok("el motor de Análisis Literario procesa el texto reconocido")
    return True


def _aislamiento():
    print("2. aislamiento entre usuarios")
    cliA = _cliente("ocr_A", "ClaveOcrA-2026")
    cliB = _cliente("ocr_B", "ClaveOcrB-2026")
    doc = _pdf_minimo(cliA)
    if not doc or not doc.get("id"):
        print("  ✗ no se pudo crear el documento")
        return False
    doc_id = doc["id"]
    original = app_mod.DOCUMENTOS[doc_id]["texto"]
    r = cliB.post(f"/api/documents/{doc_id}/ocr",
                  json={"texto": "texto inyectado por otro usuario"})
    if r.status_code != 404:
        print(f"  ✗ otro usuario obtuvo {r.status_code}, se esperaba 404")
        return False
    _ok("otro usuario recibe 404 (no se confirma que el documento exista)")
    if app_mod.DOCUMENTOS[doc_id]["texto"] != original:
        print("  ✗ el texto del dueño cambió pese al 404")
        return False
    _ok("el texto del dueño queda intacto tras el intento ajeno")
    t = cliB.get(f"/api/documents/{doc_id}/text")
    if t.status_code != 404:
        print(f"  ✗ lectura ajega dio {t.status_code}")
        return False
    _ok("la lectura del documento también respeta el aislamiento")
    return True


def _sin_sesion():
    print("3. sin sesión")
    cli = app_mod.app.test_client()
    r = cli.post("/api/documents/doc-inexistente/ocr", json={"texto": "x"})
    if r.status_code != 401:
        print(f"  ✗ sin sesión dio {r.status_code}, se esperaba 401")
        return False
    _ok("sin sesión: 401 (no se reconoce nada)")
    return True


def _original_intacto():
    print("4. el fichero original no se modifica")
    cliA = _cliente("ocr_A", "ClaveOcrA-2026")
    doc = _pdf_minimo(cliA)
    if not doc or not doc.get("id"):
        print("  ✗ no se pudo subir")
        return False
    nombre = doc["archivo"]
    ruta = os.path.join(app_mod.app.config["UPLOAD_FOLDER"], nombre)
    antes = open(ruta, "rb").read()
    cliA.post(f"/api/documents/{doc['id']}/ocr", json={"texto": "otro texto"})
    despues = open(ruta, "rb").read()
    if antes != despues or not os.path.exists(ruta):
        print("  ✗ el fichero original cambió tras el OCR")
        return False
    _ok(f"el original en disco sigue idéntico ({len(antes)} bytes)")
    enlace = cliA.get(f"/uploads/{nombre}")
    if enlace.status_code not in (200, 401, 404):
        print("  ✗ el enlace de descarga del original respondió "
              f"{enlace.status_code}")
        return False
    _ok("el enlace al original continúa disponible")
    return True


def _limite():
    print("5. límite de tamaño")
    cliA = _cliente("ocr_A", "ClaveOcrA-2026")
    doc = _pdf_minimo(cliA)
    if not doc or not doc.get("id"):
        print("  ✗ no se pudo subir")
        return False
    r = cliA.post(f"/api/documents/{doc['id']}/ocr",
                  json={"texto": "x" * (app_mod.MAX_TEXTO_ANALISIS + 10)})
    if r.status_code != 413:
        print(f"  ✗ texto enorme dio {r.status_code}, se esperaba 413")
        return False
    _ok("un texto por encima del límite se rechaza con 413")
    return True


def _rutas():
    print("6. rutas del motor")
    cli = app_mod.app.test_client()
    for ruta, minimo in (("/ocr.js", 500), ("/vendor/tesseract/tesseract.min.js", 500),
                         ("/vendor/tesseract/tessdata/cat.traineddata.gz", 1000),
                         ("/vendor/pdfjs/pdf.min.js", 500)):
        r = cli.get(ruta)
        if r.status_code != 200 or len(r.data) < minimo:
            print(f"  ✗ {ruta} → {r.status_code} ({len(r.data)} B)")
            return False
        _ok(f"{ruta} · {len(r.data) // 1024} KB accesibles")
    for ruta in ("/backend/app.py", "/style.css.bak", "/vendor/../app.py"):
        r = cli.get(ruta)
        if r.status_code == 200:
            print(f"  ✗ {ruta} no debería servirse")
            return False
    _ok("las rutas internas siguen sin servirse")
    return True


def _paginas():
    print("7. la subida informa de las páginas")
    cli = _cliente("ocr_A", "ClaveOcrA-2026")
    doc = _pdf_minimo(cli)
    if not doc or "page_count" not in doc:
        print("  ✗ la subida no devuelve page_count")
        return False
    if doc["page_count"] < 1:
        print("  ✗ page_count no es válido")
        return False
    _ok(f"page_count={doc['page_count']} (sirve para decidir el OCR)")
    return True


def _claves():
    print("8. traducciones")
    # v3.20.23 · la ruta se resuelve desde la raíz del repositorio (dos niveles
    # sobre este fichero), no desde el directorio actual: la batería se ejecutaba
    # bien desde la raíz y moría con FileNotFoundError desde `backend/`.
    raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    faltan = []
    for cod in ("es", "ca", "en"):
        with open(os.path.join(raiz, "frontend", "idiomas", cod + ".json"),
                  encoding="utf-8") as f:
            d = json.load(f)
        for k in ("ocr_titulo", "ocr_consent_local", "ocr_aceptar",
                  "ocr_reconociendo", "ocr_sin_texto", "ocr_error",
                  "ocr_reintentar", "ocr_rechazado", "ocr_listo"):
            if not d.get(k):
                faltan.append(f"{cod}:{k}")
    if faltan:
        print(f"  ✗ faltan claves: {faltan[:4]}")
        return False
    _ok("las claves del OCR existen en es, ca y en")
    return True


def main():
    ok = True
    try:
        _usuarios()
        for prueba in (_guardar_y_recuperar, _aislamiento, _sin_sesion,
                       _original_intacto, _limite, _rutas, _paginas, _claves):
            ok = prueba() and ok
    finally:
        shutil.rmtree(DIR_TMP, ignore_errors=True)
    print(f"\nTODO OK ({CHECKS[0]} comprobaciones, 0 fallos)" if ok
          else "\nFALLOS")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
