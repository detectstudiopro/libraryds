#!/usr/bin/env python3
"""Medición de rendimiento de LibraryDS (oleada 3, v2.5.2).

Mide los caminos calientes con documentos Grandes para ver si hay mejoras
reales que hacer pensando en la Raspberry Pi. Sin tocar datos reales.

Uso:  python3 despliegue/medir_rendimiento.py
"""

import io
import os
import sys
import tempfile
import time

DIR_TMP = tempfile.mkdtemp(prefix="lds_perf_")
os.environ["LDS_DATOS"] = DIR_TMP
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "..", "backend"))

import app as app_mod    # noqa: E402
import auth as lds_auth  # noqa: E402
import exportadores      # noqa: E402

app_mod.app.config["TESTING"] = True
lds_auth.crear_usuario("perf", "Perf12345!", "free")

cliente = app_mod.app.test_client()
r = cliente.post("/api/auth/login",
                 json={"usuario": "perf", "contrasena": "Perf12345!"})
assert r.status_code == 200

# Documento grande: novela de ~200 KB (>=500.000 caracteres)
PARRAFO = ("La casa de campo tenia un jardin enorme con manzanos. "
           "Los hermanos jugaban alli cada tarde, corriendo entre las flores "
           "mientras el sol se ponia detras de las montanas lejanas.\n\n")
texto = PARRAFO * 2600
print(f"documento de prueba: {len(texto):,} caracteres "
      f"({len(texto.split()):,} palabras)\n")

RESULTADOS = []


def medir(nombre, funcion, repeticiones=3):
    tiempos = []
    resultado = None
    for _ in range(repeticiones):
        t0 = time.perf_counter()
        resultado = funcion()
        tiempos.append(time.perf_counter() - t0)
    mejor = min(tiempos)
    RESULTADOS.append((nombre, mejor))
    print(f"  {nombre:38s} {mejor*1000:8.0f} ms  (mejor de {repeticiones})")
    return resultado


print("═ caminos calientes ═")
medir("/analyze (200k)", lambda: cliente.post(
    "/analyze", json={"texto": texto}).status_code)
medir("/literario (200k)", lambda: cliente.post(
    "/literario", json={"texto": texto}).status_code)
medir("/consultar (200k de contexto)", lambda: cliente.post(
    "/consultar", json={"consulta": "¿de que va?", "contexto": texto}).status_code)
medir("/correccion (200k)", lambda: cliente.post(
    "/correccion", json={"texto": texto}).status_code)
# (la traducción se mide aparte: hace llamadas de red reales)

print("\n═ exportación (10 formatos) ═")
for fmt in ("txt", "rtf", "docx", "odt", "html", "csv", "xlsx", "ods", "pdf",
            "png"):
    medir(f"exportar .{fmt} (200k)", lambda f=fmt: cliente.post(
        "/api/exportar", json={"texto": texto, "titulo": "perf",
                               "formato": f}).status_code)

print("\n═ subida y lectura ═")
medir("subida .txt 200k + lectura", lambda: (
    cliente.post("/api/documents/upload",
                 data={"file": (io.BytesIO(texto.encode()), "grande.txt")},
                 content_type="multipart/form-data"),
    cliente.get("/api/documents/%s/text" % (
        cliente.post("/api/documents/upload",
                     data={"file": (io.BytesIO(texto.encode()), "grande2.txt")},
                     content_type="multipart/form-data").get_json()["id"]))
))
from pypdf import PdfWriter                                     # noqa: E402
from pypdf.generic import (DecodedStreamObject, DictionaryObject,  # noqa: E402
                           NameObject)
w = PdfWriter()
for _ in range(50):
    p = w.add_blank_page(width=300, height=300)
    s = DecodedStreamObject()
    s.set_data(b"BT /F1 12 Tf 50 150 Td (Pagina de prueba) Tj ET")
    res = DictionaryObject({
        NameObject("/Font"): DictionaryObject({
            NameObject("/F1"): DictionaryObject({
                NameObject("/Type"): NameObject("/Font"),
                NameObject("/Subtype"): NameObject("/Type1"),
                NameObject("/BaseFont"): NameObject("/Helvetica")})})})
    p[NameObject("/Resources")] = res
    p[NameObject("/Contents")] = w._add_object(s)
buf = io.BytesIO()
w.write(buf)
pdf50 = buf.getvalue()
medir("PDF 50 paginas: extraccion", lambda: app_mod._extraer_texto_archivo(
    os.path.join(DIR_TMP, "p50.pdf"), "p50.pdf")
    if open(os.path.join(DIR_TMP, "p50.pdf"), "wb").write(pdf50) or True else None)

print("\n═ sesiones (crecimiento del fichero) ═")
import shutil                                               # noqa: E402


def sesiones_muchas():
    t0 = time.perf_counter()
    sesiones = lds_auth._leer_json("sesiones.json", {})
    for _ in range(500):
        sesiones[f"token{_}"] = {"caduca": time.time() + 999,
                                 "usuario": "perf", "rol": "free"}
    lds_auth._guardar_json("sesiones.json", sesiones)
    return time.perf_counter() - t0


medir("guardar sesiones.json con 500", sesiones_muchas, 1)
medir("login (lee+purga sesiones.json)",
      lambda: app_mod.app.test_client().post(
          "/api/auth/login", json={"usuario": "perf",
                                   "contrasena": "Perf12345!"}).status_code)

print("\n═ resumen ═")
for nombre, t in RESULTADOS:
    print(f"  {nombre:38s} {t*1000:8.0f} ms")
shutil.rmtree(DIR_TMP, ignore_errors=True)
