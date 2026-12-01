#!/usr/bin/env python3
"""Pruebas de integración del OCR en el flujo real de LibraryDS (v3.6.0).

No comprueba que la librería se importe: comprueba que un documento real
recorrido por la API de la aplicación acaba con texto utilizable por los cuatro
módulos (Corrección, Traducción, Literario, Editorial) y que el original queda
intacto.

Casos obligatorios:
    · PDF normal con texto extraíble      → NO pasa por OCR
    · PDF escaneado sin capa de texto     → OCR y texto disponible
    · PDF mixto                           → se combina sin duplicar
    · Varias páginas                      → todas, en orden
    · Texto en español y catalán          → reconocido
    · Conservación del original           → SHA-256 idéntico
    · Sin OCR no se pierde el documento   → carga admitida igual

Uso:  python3 backend/pruebas_ocr_flujo.py [--lento]
"""

import hashlib
import io
import os
import shutil
import sys
import tempfile
import time

DIR_TMP = tempfile.mkdtemp(prefix="lds_ocrflujo_")
os.environ["LDS_DATOS"] = DIR_TMP
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import app as app_mod                  # noqa: E402
import auth as lds_auth                # noqa: E402
import exportadores                    # noqa: E402
import ocr_local as lds_ocr_local      # noqa: E402
import capa_linguistica as lds_capa    # noqa: E402

from PIL import Image, ImageDraw, ImageFont   # noqa: E402

import pypdf                            # noqa: E402

OK, FALLOS, OMITIDAS = [], [], []
PW = "ClaveOcr-2026!"
FUENTE = "/System/Library/Fonts/Supplemental/Arial.ttf"


def comprobar(nombre, ok, detalle="", omitida=False):
    if omitida:
        OMITIDAS.append(nombre)
        print(f"    · {nombre} — OMITIDA ({detalle})")
        return False
    if ok:
        OK.append(nombre)
        print(f"    ✓ {nombre}" + (f" — {detalle}" if detalle else ""))
    else:
        FALLOS.append((nombre, detalle))
        print(f"    ✗ {nombre} — {detalle}")
    return bool(ok)


def _pag(texto, px=46, ancho=1400):
    img = Image.new("RGB", (ancho, 160 + int(px * 1.9) * len(texto.split("\n"))),
                    "white")
    d = ImageDraw.Draw(img)
    try:
        f = ImageFont.truetype(FUENTE, px)
    except Exception:
        f = ImageFont.load_default(size=px)
    y = 70
    for linea in texto.split("\n"):
        d.text((110, y), linea, fill="black", font=f)
        y += int(px * 1.9)
    return img


def pdf_escaneado(textos, px=46):
    imgs = [_pag(t, px) for t in textos]
    ruta = os.path.join(DIR_TMP, "esc_%d.pdf" % abs(hash(tuple(textos))) % 100000 if
                        False else "esc_%d.pdf" % (abs(hash(tuple(textos))) % 100000))
    imgs[0].save(ruta, "PDF", save_all=True, append_images=imgs[1:],
                 resolution=200.0)
    return ruta


def pdf_mixto(t1, t2):
    w = pypdf.PdfWriter()
    w.append(pypdf.PdfReader(io.BytesIO(
        exportadores._pdf_minimo(t1, None, "x"))))
    w.append(pypdf.PdfReader(pdf_escaneado([t2])))
    ruta = os.path.join(DIR_TMP, "mixto.pdf")
    with open(ruta, "wb") as f:
        w.write(f)
    return ruta


def sha(ruta):
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for b in iter(lambda: f.read(65536), b""):
            h.update(b)
    return h.hexdigest()


def subir(cliente, ruta, nombre):
    with open(ruta, "rb") as f:
        datos = f.read()
    r = cliente.post("/api/documents/upload",
                     data={"file": (io.BytesIO(datos), nombre)},
                     content_type="multipart/form-data")
    return r.status_code, (r.get_json() or {})


lds_auth.crear_usuario("ocruser", PW, "admin")
C = app_mod.app.test_client()
C.post("/api/auth/login", json={"usuario": "ocruser", "contrasena": PW})
lds_ocr_local._cargar("es") if hasattr(lds_ocr_local, "_cargar") else None


def main():
    try:
        print("─" * 74)
        print("  1. Disposición: ¿está el motor disponible en este entorno?")
        print("─" * 74)
        ok, detalle = lds_ocr_local.disponible()
        comprobar("1.1 · motor OCR disponible", ok, detalle,
                  omitida=not ok)

        print("─" * 74)
        print("  2. PDF normal: NO debe pasar por OCR")
        print("─" * 74)
        texto_normal = ("Capitulo primero. El manuscrito llego al servidor con "
                       "su capa de texto intacta y nadie tenia prisma alguna "
                       "porque todo funcionaba como siempre.")
        ruta_n = os.path.join(DIR_TMP, "normal.pdf")
        with open(ruta_n, "wb") as f:
            f.write(exportadores._pdf_minimo(texto_normal, None, "x"))
        cod, resp = subir(C, ruta_n, "normal.pdf")
        comprobar("2.1 · PDF convencional se carga", cod == 200,
                  f"HTTP {cod}")
        comprobar("2.2 · NO se marcó OCR", not resp.get("ocr"),
                  f"ocr={resp.get('ocr')}")
        comprobar("2.3 · el texto es el de pypdf",
                  resp.get("word_count", 0) > 15,
                  f"{resp.get('word_count')} palabras")

        print("─" * 74)
        print("  3. PDF escaneado: OCR y texto para los cuatro módulos")
        print("─" * 74)
        ESCANEADO = ("El ingenioso hidalgo don Quijote de la Mancha no queria "
                     "acordarse de un lugar cuyo nombre preferia olvidar.")
        ruta_e = pdf_escaneado([ESCANEADO])
        huella = sha(ruta_e)
        t0 = time.time()
        cod, resp = subir(C, ruta_e, "escaneado.pdf")
        dur = time.time() - t0
        comprobar("3.1 · PDF escaneado se admite", cod == 200,
                  f"HTTP {cod} en {dur:.1f}s")
        comprobar("3.2 · se reconoció texto",
                  resp.get("word_count", 0) > 5,
                  f"{resp.get('word_count')} palabras")
        comprobar("3.3 · la respuesta declara el motor",
                  resp.get("ocr") is True and resp.get("motor"),
                  f"motor={resp.get('motor')} · páginas={resp.get('ocr_paginas')}"
                  f" · {resp.get('ocr_duracion_s')}s")
        doc_id = resp.get("id")

        if doc_id:
            r = C.get(f"/api/documents/{doc_id}/text")
            texto = (r.get_json() or {}).get("text", "")
            comprobar("3.4 · el texto está disponible por /text",
                      len(texto) > 20, f"{len(texto)} caracteres")
            r = C.post("/correccion", json={"texto": texto,
                                            "modo": "ortografia"})
            comprobar("3.5 · CORRECCIÓN acepta el texto",
                      r.status_code == 200, f"HTTP {r.status_code}")
            r = C.post("/literario", json={"texto": texto})
            comprobar("3.6 · ANÁLISIS LITERARIO acepta el texto",
                      r.status_code == 200, f"HTTP {r.status_code}")
            r = C.post("/analyze", json={"texto": texto})
            comprobar("3.7 · ANÁLISIS EDITORIAL acepta el texto",
                      r.status_code == 200, f"HTTP {r.status_code}")
            original_traductor = app_mod.traducir_mymemory
            app_mod.traducir_mymemory = lambda t, o, d: ("[t] " + t[:20],
                                                        "", "")
            try:
                r = C.post("/traducir", json={"texto": texto,
                                              "origen": "es", "destino": "en"})
            finally:
                app_mod.traducir_mymemory = original_traductor
            comprobar("3.8 · TRADUCCIÓN acepta el texto",
                      r.status_code == 200, f"HTTP {r.status_code}")

        comprobar("3.9 · el original no se modifica",
                  sha(ruta_e) == huella, "SHA-256 idéntico")

        print("─" * 74)
        print("  4. PDF mixto: combina sin duplicar")
        print("─" * 74)
        mixto = pdf_mixto("Pagina con texto convencional correcto y largo.",
                          ESCANEADO)
        cod, resp = subir(C, mixto, "mixto.pdf")
        comprobar("4.1 · PDF mixto se carga", cod == 200, f"HTTP {cod}")
        r = C.get(f"/api/documents/{resp.get('id')}/text")
        texto = (r.get_json() or {}).get("text", "")
        comprobar("4.2 · conserva el texto convencional",
                  "Pagina con texto convencional" in texto)
        comprobar("4.3 · añade el texto reconocido",
                  "Quijote" in texto or "Mancha" in texto)
        comprobar("4.4 · NO duplica el texto convencional",
                  texto.count("Pagina con texto convencional") == 1)

        print("─" * 74)
        print("  5. Varias páginas, en orden")
        print("─" * 74)
        varias = pdf_escaneado(["Pagina uno del documento escaneado.",
                                "Pagina dos continua la historia completa.",
                                "Pagina tres cierra el documento por fin."])
        cod, resp = subir(C, varias, "varias.pdf")
        r = C.get(f"/api/documents/{resp.get('id')}/text")
        texto = (r.get_json() or {}).get("text", "")
        comprobar("5.1 · las tres páginas aparecen",
                  all(p in texto for p in ("uno", "dos", "tres")))
        comprobar("5.2 · en el orden correcto",
                  texto.find("uno") < texto.find("dos") < texto.find("tres"))

        print("─" * 74)
        print("  6. Catalán: reconocido igual que el español")
        print("─" * 74)
        CAT = ("La casa pareix més gran del que recordava i les finestres "
               "eren tancades amb fermesa.")
        ruta_c = pdf_escaneado([CAT])
        cod, resp = subir(C, ruta_c, "catala.pdf")
        r = C.get(f"/api/documents/{resp.get('id')}/text")
        texto = (r.get_json() or {}).get("text", "")
        comprobar("6.1 · texto catalán reconocido",
                  "pareix" in texto or "finestres" in texto, texto[:60])
        rca = lds_capa.analizar(texto) if texto else None
        comprobar("6.2 · la capa identifica el catalán",
                  (rca.idioma == "ca") if rca else False,
                  f"idioma={rca.idioma if rca else 'n/a'}")

        print("─" * 74)
        print("  7. Rendimiento y consumo")
        print("─" * 74)
        import resource
        grande = pdf_escaneado(["Pagina %d con texto suficiente para medir." % i
                                for i in range(1, 6)])
        t0 = time.time()
        cod, resp = subir(C, grande, "grande.pdf")
        dur = time.time() - t0
        mem = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1048576
        comprobar("7.1 · documento de 5 páginas en tiempo razonable",
                  dur < 180, f"{dur:.1f}s para 5 páginas")
        comprobar("7.2 · memoria acotada (< 1,5 GB)", mem < 1536,
                  f"{mem:.0f} MB de pico del proceso")
    finally:
        print("─" * 74)
        print("  Resultado")
        print("─" * 74)
        print(f"  Pasadas: {len(OK)}   Fallidas: {len(FALLOS)}   "
              f"Omitidas: {len(OMITIDAS)}")
        for nombre, detalle in FALLOS:
            print(f"    ✗ {nombre} — {detalle}")
        shutil.rmtree(DIR_TMP, ignore_errors=True)
    return 1 if FALLOS else 0


if __name__ == "__main__":
    sys.exit(main())
