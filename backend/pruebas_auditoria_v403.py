#!/usr/bin/env python3
"""Batería de la auditoría v4.0.3 (21/12/2026) — LOCAL, datos temporales.

Cubre los arreglos de la auditoría botón a botón:
  · /analyze_ia y /literario_ia exigen sesión (antes públicas: gasto IA)
  · firma-dibujo.js y visor-exacto.js accesibles antes del login
  · Origin ajeno en POST rechazado (CSRF)
  · texto OCR persistido en disco (sobrevive a perder la caché)
  · purga por caducidad borra texto Y original
  · propietarios de /archivos/ persistentes + internos nunca servidos
  · gzip de texto y HSTS bajo TLS
  · sin módulo clave_nvidia, literario local no da 500

Uso: python3 backend/pruebas_auditoria_v403.py
"""
import io
import json
import os
import sys
import tempfile
import time

DIR_TMP = tempfile.mkdtemp(prefix="lds_v403_")
os.environ["LDS_DATOS"] = DIR_TMP
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import app as A  # noqa: E402
import auth as lds_auth  # noqa: E402

OK, FALLOS = [], []


def comprobar(nombre, cond, detalle=""):
    (OK if cond else FALLOS).append(nombre)
    print(("  ✓ " if cond else "  ✗ ") + nombre + (f" — {detalle}" if detalle and not cond else ""))


A.app.config["TESTING"] = True
lds_auth.crear_usuario("aud_a", "Auditoria1!", "pro")
lds_auth.crear_usuario("aud_b", "Auditoria1!", "free")
anon = A.app.test_client()
a = A.app.test_client()
a.post("/api/auth/login", json={"usuario": "aud_a", "contrasena": "Auditoria1!"})
b = A.app.test_client()
b.post("/api/auth/login", json={"usuario": "aud_b", "contrasena": "Auditoria1!"})

TEXTO = "La casa era grande y el jardín estaba lleno de flores. " * 20
for ruta in ("/analyze_ia", "/literario_ia"):
    r = anon.post(ruta, json={"texto": TEXTO})
    comprobar(f"sin sesión {ruta} -> 401", r.status_code == 401, str(r.status_code))
    r = a.post(ruta, json={"texto": TEXTO})
    comprobar(f"con sesión {ruta} -> 200 (sin clave: no_disponible)",
              r.status_code == 200, str(r.status_code))
for ruta in ("/firma-dibujo.js", "/visor-exacto.js"):
    r = anon.get(ruta)
    comprobar(f"{ruta} accesible pre-login", r.status_code == 200, str(r.status_code))

r = a.post("/api/auth/cambiar-contrasena",
           json={"actual": "Auditoria1!", "nueva": "Auditoria1!"},
           headers={"Origin": "https://evil.example"})
comprobar("POST con Origin ajeno -> 403", r.status_code == 403, str(r.status_code))
r = a.post("/correccion", json={"texto": "ola mundo"},
           headers={"Origin": "http://localhost"})
comprobar("POST con Origin propio/local -> no 403", r.status_code != 403, str(r.status_code))

# subida + OCR persistente + propietarios
r = a.post("/api/documents/upload",
           data={"file": (io.BytesIO(TEXTO.encode()), "novela.txt")},
           content_type="multipart/form-data")
doc = r.get_json()
comprobar("subida txt", r.status_code == 200 and doc.get("id"), str(r.status_code))
r = a.post(f"/api/documents/{doc['id']}/ocr",
           json={"texto": "Texto OCR persistente de prueba. " * 5})
comprobar("guardar OCR", r.status_code == 200, str(r.status_code))
A.DOCUMENTOS.clear()  # simula reinicio: solo queda el disco
r = a.get(f"/api/documents/{doc['id']}/text")
comprobar("texto OCR sobrevive sin caché",
          r.status_code == 200 and b"Texto OCR persistente" in r.data)
A.PROPIETARIOS_ARCHIVOS.clear()  # simula reinicio sin registro en memoria
A._propietarios_cargar()
r = b.get(f"/archivos/{doc['archivo']}")
comprobar("otro usuario no descarga el original tras reinicio",
          r.status_code == 404, str(r.status_code))
r = a.get(f"/archivos/{doc['archivo']}")
comprobar("el dueño sí descarga su original", r.status_code == 200, str(r.status_code))
for interno in (doc["archivo"] + ".texto.json", ".propietarios.json"):
    r = a.get(f"/archivos/{interno}")
    comprobar(f"interno {interno} nunca servido", r.status_code == 404, str(r.status_code))

# purga caducados: texto y original
subidas = A.app.config["UPLOAD_FOLDER"]
viejo = os.path.join(subidas, "viejo999_novela.txt")
with open(viejo, "w", encoding="utf-8") as f:
    f.write("original viejo")
with open(viejo + ".texto.json", "w", encoding="utf-8") as f:
    json.dump({"id": "doc-viejo", "texto": "x", "nombre": "viejo999_novela.txt",
               "usuario": "aud_a"}, f)
antiguo = time.time() - 40 * 86400
os.utime(viejo + ".texto.json", (antiguo, antiguo))
A._doc_purgar_caducados()
comprobar("purga caducados borra el texto", not os.path.exists(viejo + ".texto.json"))
comprobar("purga caducados borra el original", not os.path.exists(viejo))

# gzip + HSTS
r = anon.get("/script.js", headers={"Accept-Encoding": "gzip"})
comprobar("script.js con gzip", r.headers.get("Content-Encoding") == "gzip"
          and len(r.data) < 150000, f"{len(r.data)}B")
r = anon.get("/health", headers={"X-Forwarded-Proto": "https",
                                 "X-Forwarded-Host": "libraryds.duckdns.org"})
comprobar("HSTS bajo TLS", bool(r.headers.get("Strict-Transport-Security")))
r = anon.get("/health")
comprobar("sin HSTS en http local", not r.headers.get("Strict-Transport-Security"))

# literario local sin clave_nvidia (en este entorno no existe el módulo)
r = a.post("/literario", json={"texto": TEXTO})
comprobar("/literario local -> 200 sin clave IA", r.status_code == 200, str(r.status_code))

print(f"\nTOTAL {len(OK) + len(FALLOS)} · PASA {len(OK)} · FALLA {len(FALLOS)}")
sys.exit(1 if FALLOS else 0)
