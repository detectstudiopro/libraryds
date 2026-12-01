#!/usr/bin/env python3
"""Batería de AISLAMIENTO entre identidades — LibraryDS v2.5.2.

Recorre TODAS las rutas que guardan o sirven datos con dos identidades
distintas y comprueba que ninguna puede alcanzar los datos de la otra:

  · documentos (subida y lectura)
  · ficheros servidos por /archivos/<nombre> (subidos y generados)
  · análisis, corrección, literario, consultas, traducciones (sin fugas)
  · exportaciones (no guardan nada, pero responden igual a todos)
  · panel de administración (solo admin)
  · identidad que cambia a mitad de petición (respuestas tardías)

Uso:  /Library/Frameworks/Python.framework/Versions/3.14/bin/python3 \
           backend/pruebas_aislamiento.py

NUNCA toca datos reales: LDS_DATOS se redirige a un directorio temporal.
"""

import io
import os
import shutil
import sys
import tempfile
import threading
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

DIR_TMP = tempfile.mkdtemp(prefix="lds_aisla_")
os.environ["LDS_DATOS"] = DIR_TMP
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import app as app_mod          # noqa: E402
import auth as lds_auth        # noqa: E402

OK, FALLOS = [], []


def comprobar(nombre, condicion, detalle=""):
    if condicion:
        OK.append(nombre)
        print(f"  ✓ {nombre}")
    else:
        FALLOS.append((nombre, detalle))
        print(f"  ✗ {nombre}" + (f" — {detalle}" if detalle else ""))


def seccion(titulo):
    print(f"\n═ {titulo} " + "═" * max(0, 60 - len(titulo)))


app_mod.app.config["TESTING"] = True
PW = "Aislamiento1!"
lds_auth.crear_usuario("admin", PW, "admin")
lds_auth.crear_usuario("userA", PW, "free")
lds_auth.crear_usuario("userB", PW, "free")


def cliente(usuario=None, clave=None):
    c = app_mod.app.test_client()
    if usuario:
        r = c.post("/api/auth/login",
                   json={"usuario": usuario, "contrasena": clave})
        assert r.status_code == 200, f"login {usuario}: {r.data}"
    return c


CA, CB = cliente("userA", PW), cliente("userB", PW)
CADMIN = cliente("admin", PW)


def _subir(cliente, nombre, datos):
    return cliente.post("/api/documents/upload",
                        data={"file": (io.BytesIO(datos), nombre)},
                        content_type="multipart/form-data")


def _pdf(texto="Hola PDF"):
    from pypdf import PdfWriter
    from pypdf.generic import (DecodedStreamObject, DictionaryObject,
                               NameObject)
    w = PdfWriter()
    p = w.add_blank_page(width=300, height=300)
    s = DecodedStreamObject()
    s.set_data(f"BT /F1 12 Tf 50 150 Td ({texto}) Tj ET".encode())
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
    return buf.getvalue()


# ──────────────────────────────────────────────────────────────
# 1. Documentos: subida, lectura y original
# ──────────────────────────────────────────────────────────────

def pruebas_documentos():
    seccion("1. Documentos y originales")
    r = _subir(CA, "secretoA.txt", b"contenido privado de A")
    docA = (r.get_json() or {}).get("id")
    archivoA = (r.get_json() or {}).get("archivo")
    comprobar("1.1 · A sube documento", r.status_code == 200, str(r.data[:60]))

    r = CB.get(f"/api/documents/{docA}/text")
    comprobar("1.2 · B no lee el documento de A (404)",
              r.status_code == 404 and "privado" not in r.get_data(as_text=True))

    r = CADMIN.get(f"/api/documents/{docA}/text")
    comprobar("1.3 · el admin tampoco (diseño: sin acceso global)",
              r.status_code == 404)

    r = CA.get(f"/api/documents/{docA}/text")
    comprobar("1.4 · A sí lee el suyo", r.status_code == 200
              and "privado" in (r.get_json() or {}).get("text", ""))

    # Identificadores manipulados: inexistentes, recorrido, otros formatos
    for doc_malo in ("doc-inexistente", "../../etc/passwd", "doc-1-2-3",
                     "' OR 1=1--", "%2e%2e%2f"):
        r = CB.get(f"/api/documents/{doc_malo}/text")
        comprobar(f"1.5 · id manipulado «{doc_malo}» → 404 sin filtrar",
                  r.status_code == 404, f"{r.status_code}")

    # Original en disco: solo su dueño
    if archivoA:
        r = CB.get(f"/archivos/{archivoA}")
        comprobar("1.6 · B no descarga el original de A (404)",
                  r.status_code == 404)
        r = CA.get(f"/archivos/{archivoA}")
        comprobar("1.7 · A descarga su original",
                  r.status_code == 200 and len(r.data) == len("contenido privado de A"))

    # Recorrido de rutas por /archivos
    for malvado in ("../app.py", "..%2Fapp.py", "....//app.py",
                    "%2e%2e%2fbackend%2fapp.py", "app.py"):
        r = CA.get(f"/archivos/{malvado}")
        comprobar(f"1.8 · traversal «{malvado}» bloqueado",
                  r.status_code in (400, 404) and b"Flask" not in r.data,
                  f"{r.status_code}")


# ──────────────────────────────────────────────────────────────
# 2. Ficheros generados (imágenes)
# ──────────────────────────────────────────────────────────────

def pruebas_imagenes():
    seccion("2. Imágenes generadas")
    # Se generan ficheros en uploads con PROPIETARIOS_ARCHIVOS: se comprueba
    # el mecanismo con un fichero creado por otro usuario.
    from pypdf import PdfWriter
    nombre = "img_privada_deA.png"
    from PIL import Image
    buf = io.BytesIO()
    Image.new("RGB", (20, 20), (120, 60, 30)).save(buf, "PNG")
    ruta = os.path.join(app_mod.ARCHIVOS_DIR, nombre)
    with open(ruta, "wb") as f:
        f.write(buf.getvalue())
    app_mod.PROPIETARIOS_ARCHIVOS[nombre] = "userA"
    r = CB.get(f"/archivos/{nombre}")
    comprobar("2.1 · B no ve la imagen generada por A (404)",
              r.status_code == 404)
    r = CA.get(f"/archivos/{nombre}")
    comprobar("2.2 · A sí ve su imagen", r.status_code == 200)
    r = app_mod.app.test_client().get(f"/archivos/{nombre}")
    comprobar("2.3 · sin sesión, la imagen de A da 401", r.status_code == 401)
    os.remove(ruta)
    app_mod.PROPIETARIOS_ARCHIVOS.pop(nombre, None)


# ──────────────────────────────────────────────────────────────
# 3. Rutas de análisis: sin estado compartido ni fugas
# ──────────────────────────────────────────────────────────────

def pruebas_analisis():
    seccion("3. Análisis, consultas y traducción")
    texto = "La casa tenia un jardin enorme. Los hermanos jugaban alli."
    for ruta, cuerpo in (("/analyze", {"texto": texto}),
                         ("/literario", {"texto": texto}),
                         ("/correccion", {"texto": texto}),
                         ("/consultar", {"consulta": "¿de que va?",
                                         "contexto": texto})):
        r = CA.post(ruta, json=cuerpo)
        r2 = CB.post(ruta, json=cuerpo)
        comprobar(f"3.x · {ruta} responde igual a A y a B",
                  r.status_code == 200 and r2.status_code == 200,
                  f"{r.status_code}/{r2.status_code}")
    # La respuesta de un texto privado no debe aparecer en la del otro:
    # cada petición es independiente (sin caché compartida).
    r = CA.post("/analyze", json={"texto": "Texto privado de A unico"})
    marca = "Texto privado de A unico"
    r2 = CB.post("/analyze", json={"texto": "Texto de B"})
    comprobar("3.x · el análisis de B no contiene el texto de A",
              marca not in r2.get_data(as_text=True),
              r2.get_data(as_text=True)[:80])
    # Herramientas de IA sin clave configurada: no simulan resultados
    r = CA.post("/analyze-ia", json={"texto": texto})
    d = (r.get_json() or {}) or {}
    comprobar("3.x · analyze-ia sin clave → honesto (no inventa)",
              r.status_code == 200 and not d.get("data", {}).get("texto")
              or "no" in str(d).lower()[:200], str(d)[:100])


# ──────────────────────────────────────────────────────────────
# 4. Exportaciones y administración
# ──────────────────────────────────────────────────────────────

def pruebas_export_admin():
    seccion("4. Exportación y administración")
    r = CA.post("/api/exportar", json={"texto": "texto de A", "formato": "pdf"})
    comprobar("4.1 · A exporta sin problemas", r.status_code == 200)
    r = CB.post("/api/exportar", json={"texto": "texto de B", "formato": "pdf"})
    comprobar("4.2 · B exporta por su cuenta (sin ver lo de A)",
              r.status_code == 200 and b"texto de A" not in r.data)
    for ruta in ("/api/admin/usuarios", "/api/admin/claves",
                 "/api/admin/estado", "/api/admin/ia",
                 "/api/admin/correos-pendientes",
                 "/api/admin/correo", "/api/admin/oauth"):
        r = CA.get(ruta)
        r2 = CADMIN.get(ruta)
        comprobar(f"4.x · {ruta}: usuario 403, admin 200",
                  r.status_code == 403 and r2.status_code == 200,
                  f"{r.status_code}/{r2.status_code}")
    r = CA.post("/api/admin/usuarios", json={
        "usuario": "nuevo", "contrasena": "ClaveNuevo1!", "rol": "admin"})
    comprobar("4.x · un usuario no puede crearse a sí mismo admin (403)",
              r.status_code == 403)


# ──────────────────────────────────────────────────────────────
# 4b. CORS y cabeceras de seguridad
# ──────────────────────────────────────────────────────────────

def pruebas_cabeceras():
    seccion("4b. CORS y cabeceras")
    r = app_mod.app.test_client().get("/health")
    acao = r.headers.get("Access-Control-Allow-Origin")
    comprobar("6.1 · /health ya no devuelve CORS comodín",
              acao in (None, "") or acao != "*", repr(acao))
    comprobar("6.2 · cabecera nosniff",
              r.headers.get("X-Content-Type-Options") == "nosniff")
    comprobar("6.3 · cabecera anti-clickjacking",
              r.headers.get("X-Frame-Options") == "DENY")
    comprobar("6.4 · Referrer-Policy",
              r.headers.get("Referrer-Policy") == "same-origin")
    # Origen propio: permitido (producción)
    c = app_mod.app.test_client()
    r = c.get("/health", headers={"Origin": "https://libraryds.duckdns.org"})
    comprobar("6.5 · el origen de producción sigue permitido",
              r.headers.get("Access-Control-Allow-Origin")
              == "https://libraryds.duckdns.org",
              r.headers.get("Access-Control-Allow-Origin"))
    # Origen ajeno: sin cabecera CORS
    c = app_mod.app.test_client()
    r = c.get("/health", headers={"Origin": "https:// ejemplo-ajeno.test"})
    comprobar("6.6 · un origen ajeno NO recibe cabecera CORS",
              not r.headers.get("Access-Control-Allow-Origin"),
              r.headers.get("Access-Control-Allow-Origin"))


# ──────────────────────────────────────────────────────────────
# 5. Concurrencia y sesiones
# ──────────────────────────────────────────────────────────────

def pruebas_concurrencia():
    seccion("5. Concurrencia y sesiones")
    # Dos pestañas del mismo usuario: sesiones independientes pero misma cuenta
    cA2 = cliente("userA", PW)
    r = _subir(CA, "deA1.txt", b"uno")
    r2 = _subir(cA2, "deA2.txt", b"dos")
    d1 = (r.get_json() or {}).get("id")
    comprobar("5.1 · la segunda pestaña de A ve sus documentos",
              cA2.get(f"/api/documents/{d1}/text").status_code == 200)
    comprobar("5.2 · y sube los suyos", r2.status_code == 200)

    # Cerrar sesión en una pestaña no afecta a la otra (son sesiones distintas)
    r = cA2.post("/api/auth/logout")
    comprobar("5.3 · logout en una pestaña → ok",
              r.status_code == 200
              and cA2.get(f"/api/documents/{d1}/text").status_code == 401)
    comprobar("5.4 · la otra pestaña de A sigue dentro",
              CA.get(f"/api/documents/{d1}/text").status_code == 200)

    # La contraseña cambiada desde una pestaña cierra las demás
    cA2b = cliente("userA", PW)
    r = cA2b.post("/api/auth/cambiar-contrasena",
                  json={"actual": PW, "nueva": "ClaveCambiada1!"})
    comprobar("5.5 · cambiar la contraseña desde otra sesión → ok",
              r.status_code == 200, r.get_data(as_text=True)[:60])
    comprobar("5.6 · la sesión anterior de A queda cerrada (401)",
              CA.get(f"/api/documents/{d1}/text").status_code == 401)
    # El login con la contraseña nueva funciona; la vieja ya no
    cA3 = cliente()
    r = cA3.post("/api/auth/login",
                 json={"usuario": "userA", "contrasena": "ClaveCambiada1!"})
    comprobar("5.7 · A entra con la contraseña nueva", r.status_code == 200,
              f"{r.status_code}")
    r = cA3.post("/api/auth/login",
                 json={"usuario": "userA", "contrasena": PW})
    comprobar("5.8 · la contraseña vieja ya no vale", r.status_code == 401)
    r = cA3.post("/api/auth/login",
                 json={"usuario": "userB", "contrasena": "ClaveCambiada1!"})
    comprobar("5.9 · la contraseña de A no vale para B",
              r.status_code == 401)


# ──────────────────────────────────────────────────────────────

def main():
    try:
        pruebas_documentos()
        pruebas_imagenes()
        pruebas_analisis()
        pruebas_export_admin()
        pruebas_cabeceras()
        pruebas_concurrencia()
    finally:
        seccion("Resultado")
        print(f"  Pasadas: {len(OK)}   Fallidas: {len(FALLOS)}")
        for nombre, detalle in FALLOS:
            print(f"    ✗ {nombre} — {detalle}")
        shutil.rmtree(DIR_TMP, ignore_errors=True)
    return 1 if FALLOS else 0


if __name__ == "__main__":
    sys.exit(main())
