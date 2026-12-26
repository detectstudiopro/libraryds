#!/usr/bin/env python3
"""Batería de la fase de consolidación (v2.4.0) — LibraryDS.

Cubre las correcciones hechas en esta fase:

  A) Navegación de Admin: verificación estática del parche de
     actualizarPestanas (la validación visual completa se hizo en navegador
     real y queda recogida en la guía de pruebas manuales).
  B) Lectura de PDF: mensajes distintos según la causa (pypdf ausente,
     corrupto, protegido, sin capa de texto), conservación del original,
     descarga del original y aislamiento de /archivos/<nombre>.
  C) Stirling PDF: desactivado por defecto (cero llamadas de red), sonda,
     fusión y OCR contra un servidor simulado LOCAL, y endpoints admin
     (incluido aislamiento por roles).
  D) RTF: \\uNNNN de Word (positivo y negativo), carácter de reserva,
     ansicpg65001, pares de sustitución UTF-16 (emoji) e ida y vuelta
     exportar→importar.
  E) Traducción: límite gratuito avisado (nunca en silencio), cortes en
     fronteras de palabra y motivo de fallo concreto (servidor MyMemory
     simulado en local; SIN llamadas a Internet).

Uso:   /Library/Frameworks/Python.framework/Versions/3.14/bin/python3 \
           backend/pruebas_consolidacion.py

NUNCA toca datos reales: LDS_DATOS se redirige a un directorio temporal
ANTES de importar la aplicación.
"""

import io
import time
import json
import os
import shutil
import sys
import tempfile
import threading
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# ── Aislamiento total: datos en directorio temporal, jamás los reales ──
DIR_TMP = tempfile.mkdtemp(prefix="lds_consolidacion_")
os.environ["LDS_DATOS"] = DIR_TMP
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import app as app_mod            # noqa: E402
import auth as lds_auth          # noqa: E402
import stirling as lds_stirling  # noqa: E402
from exportadores import _rtf_escape, exportar_rtf   # noqa: E402
from pypdf import PdfReader, PdfWriter               # noqa: E402
from pypdf.generic import (DecodedStreamObject, DictionaryObject,  # noqa: E402
                           NameObject)

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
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


# ──────────────────────────────────────────────────────────────
# PDFs de prueba generados con pypdf (sin ficheros externos)
# ──────────────────────────────────────────────────────────────

def _pdf_con_texto(texto="Hola LibraryDS"):
    w = PdfWriter()
    _pagina_con_texto(w, texto)
    buf = io.BytesIO()
    w.write(buf)
    return buf.getvalue()


def _pagina_con_texto(w, texto):
    pagina = w.add_blank_page(width=300, height=300)
    stream = DecodedStreamObject()
    stream.set_data(f"BT /F1 12 Tf 50 150 Td ({texto}) Tj ET".encode())
    recursos = DictionaryObject({
        NameObject("/Font"): DictionaryObject({
            NameObject("/F1"): DictionaryObject({
                NameObject("/Type"): NameObject("/Font"),
                NameObject("/Subtype"): NameObject("/Type1"),
                NameObject("/BaseFont"): NameObject("/Helvetica")})})})
    pagina[NameObject("/Resources")] = recursos
    pagina[NameObject("/Contents")] = w._add_object(stream)


def _pdf_en_blanco():
    w = PdfWriter()
    w.add_blank_page(width=200, height=200)
    buf = io.BytesIO()
    w.write(buf)
    return buf.getvalue()


def _pdf_vacio():
    w = PdfWriter()            # sin páginas
    buf = io.BytesIO()
    w.write(buf)
    return buf.getvalue()


def _pdf_protegido(clave, texto=None):
    w = PdfWriter()
    if texto:
        _pagina_con_texto(w, texto)
    else:
        w.add_blank_page(width=200, height=200)
    w.encrypt(clave)
    buf = io.BytesIO()
    w.write(buf)
    return buf.getvalue()


SUBIDAS = []   # nombres de disco creados por esta batería (para limpiarlos)


# ──────────────────────────────────────────────────────────────
# Servidor SIMULADO de Stirling PDF (solo localhost, sin Internet)
# ──────────────────────────────────────────────────────────────

class _StirlingFalso(BaseHTTPRequestHandler):
    """Implementa /health, /api/v1/ocr y /api/v1/merge con pypdf real:
    el mock PARSEA el multipart que envía el cliente, así que la prueba
    comprueba el formato real de la petición, no un trozo pegado."""
    pdf_texto = b""            # bytes del PDF con capa de texto (para OCR)
    hits = []                  # registro de peticiones recibidas

    def log_message(self, *args):
        pass                   # silencioso

    def do_GET(self):
        _StirlingFalso.hits.append(("GET", self.path))
        if self.path in ("/health", "/api/v1/info"):
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(b'{"status":"OK"}')
        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        _StirlingFalso.hits.append(("POST", self.path))
        largo = int(self.headers.get("Content-Length") or 0)
        cuerpo = self.rfile.read(largo)
        if "ocr" in self.path:
            self.send_response(200)
            self.end_headers()
            self.wfile.write(_StirlingFalso.pdf_texto)
            return
        if "merge" in self.path:
            frontera = (self.headers.get("Content-Type") or "") \
                .split("boundary=")[-1].encode()
            entradas = []
            for parte in cuerpo.split(b"--" + frontera):
                if b"fileInput" not in parte:
                    continue
                _, _, resto = parte.partition(b"\r\n\r\n")
                if resto.endswith(b"\r\n"):
                    resto = resto[:-2]
                if resto.startswith(b"%PDF"):
                    entradas.append(io.BytesIO(resto))
            escritor = PdfWriter()
            for e in entradas:
                escritor.append(e)
            buf = io.BytesIO()
            escritor.write(buf)
            self.send_response(200)
            self.end_headers()
            self.wfile.write(buf.getvalue())
            return
        self.send_response(404)
        self.end_headers()


def _servidor_falso(handler):
    servidor = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    hilo = threading.Thread(target=servidor.serve_forever, daemon=True)
    hilo.start()
    return servidor


# ──────────────────────────────────────────────────────────────
# Preparación: usuarios y clientes de prueba
# ──────────────────────────────────────────────────────────────

app_mod.app.config["TESTING"] = True
for _usuario, _clave, _rol in (("admint", "AdmPass1!", "admin"),
                               ("prot", "ProPass1!", "pro"),
                               ("freet", "FreePass1!", "free")):
    reg, motivo = lds_auth.crear_usuario(_usuario, _clave, _rol)
    assert reg, f"no se pudo crear {_usuario}: {motivo}"


def _cliente(usuario, clave):
    c = app_mod.app.test_client()
    r = c.post("/api/auth/login",
               json={"usuario": usuario, "contrasena": clave})
    assert r.status_code == 200, f"login fallido de {usuario}: {r.data}"
    return c


CLI_ADMIN = _cliente("admint", "AdmPass1!")
CLI_PRO = _cliente("prot", "ProPass1!")
CLI_FREE = _cliente("freet", "FreePass1!")


def _subir(cliente, nombre, datos):
    return cliente.post("/api/documents/upload",
                        data={"file": (io.BytesIO(datos), nombre)},
                        content_type="multipart/form-data")


def _normalizar(t):
    return " ".join((t or "").split())


def _ruta_temporal(nombre, datos):
    ruta = os.path.join(DIR_TMP, nombre)
    with open(ruta, "wb") as f:
        f.write(datos)
    return ruta


# ══════════════════════════════════════════════════════════════
# A) Navegación de Admin (verificación estática del parche)
# ══════════════════════════════════════════════════════════════

def pruebas_navegacion_admin():
    seccion("A · Navegación de Admin")
    with open(os.path.join(RAIZ, "frontend", "script.js"), encoding="utf-8") as f:
        js = f.read()
    # El defecto reproducido en navegador: al desactivar una pestaña estando
    # dentro, el panel conservaba «active»; al reactivarlo se mostraban DOS
    # paneles y DOS botones a la vez. La corrección debe limpiar ambas cosas
    # y persistir el cambio de vista (o la recarga abriría el panel apagado).
    comprobar("A1 · actualizarPestanas limpia «active» del panel desactivado",
              "panelElement.classList.remove('active')" in js)
    comprobar("A2 · …y del botón de navegación correspondiente",
              "navBtn?.classList.remove('active')" in js)
    comprobar("A3 · la vista vuelve a Documento en la config persistida",
              "estadoApp.config.panelActual = 'documento';\n"
              "                guardarConfig();" in js)
    # El modal de Admin es la ÚNICA pantalla de configuración (decisión de
    # sustituir pantallas por el modal superpuesto): no debe existir ninguna
    # otra zona de configuración duplicada.
    with open(os.path.join(RAIZ, "frontend", "index.html"), encoding="utf-8") as f:
        html = f.read()
    comprobar("A4 · existe un único panel de configuración (panel-admin)",
              html.count('id="panel-admin"') == 1
              and 'id="config-modal"' not in html)
    # Fase C: las pestañas desactivadas se aplican TAMBIÉN al arrancar (antes
    # solo al guardar en el modal: tras recargar reaparecían los botones y los
    # paneles que el admin había apagado).
    comprobar("A5 · las pestañas guardadas se aplican al arrancar",
              "actualizarPestanas();\n}" in js)
    comprobar("A6 · una config que apunte a pestaña apagada se corrige a Documento",
              "else if (estadoApp.config.panelActual === clave)" in js)


# ══════════════════════════════════════════════════════════════
# B) Lectura de PDF
# ══════════════════════════════════════════════════════════════

def _espera_valorerror(ruta, nombre_archivo):
    try:
        app_mod._extraer_texto_archivo(ruta, nombre_archivo)
        return None
    except ValueError as e:
        return str(e)


def _espera_sin_texto(ruta, nombre_archivo):
    """Escaneado o imagen: documento ADMITIDO pero sin texto (v3.0.0)."""
    try:
        app_mod._extraer_texto_archivo(ruta, nombre_archivo)
        return None
    except app_mod.DocumentoSinTexto as e:
        return e.motivo


def pruebas_pdf():
    seccion("B · Lectura de PDF")
    extraer = app_mod._extraer_texto_archivo

    # 1) PDF normal con capa de texto
    ruta = _ruta_temporal("normal.pdf", _pdf_con_texto("Buenos dias LibraryDS"))
    texto = extraer(ruta, "normal.pdf")
    comprobar("B1 · PDF normal con texto se lee correctamente",
              "Buenos dias LibraryDS" in texto, repr(texto[:60]))

    # 2) Protegido con contraseña vacía (solo restricciones): legible
    ruta = _ruta_temporal("permisos.pdf",
                          _pdf_protegido("", "solo permisos de lectura"))
    try:
        texto = extraer(ruta, "permisos.pdf")
        comprobar("B2 · PDF con solo restricciones de permisos es legible",
                  "solo permisos de lectura" in texto, repr(texto[:60]))
    except ValueError as e:
        comprobar("B2 · PDF con solo restricciones de permisos es legible",
                  False, str(e))

    # 3) Protegido con contraseña real: mensaje claro, no «corrupto»
    ruta = _ruta_temporal("secreto.pdf",
                          _pdf_protegido("clave-secreta", "contenido oculto"))
    mensaje = _espera_valorerror(ruta, "secreto.pdf")
    comprobar("B3 · PDF protegido con contraseña → mensaje específico",
              bool(mensaje) and "protegido con contraseña" in mensaje,
              repr(mensaje))

    # 4) Corrupto: mensaje que lo dice
    ruta = _ruta_temporal("corrupto.pdf", b"esto no es un pdf vallarta")
    mensaje = _espera_valorerror(ruta, "corrupto.pdf")
    comprobar("B4 · PDF corrupto → «¿está corrupto o incompleto?»",
              bool(mensaje) and "corrupto" in mensaje, repr(mensaje))

    # 5) Sin páginas
    ruta = _ruta_temporal("vacio.pdf", _pdf_vacio())
    mensaje = _espera_valorerror(ruta, "vacio.pdf")
    comprobar("B5 · PDF sin páginas → mensaje específico",
              bool(mensaje) and "no tiene páginas" in mensaje, repr(mensaje))

    # 6) Escaneado (sin capa de texto) y Stirling apagado: desde v3.0.0 NO es
    #    un error: se admite y se marca para el OCR local del navegador.
    lds_stirling.fijar_config("", False)
    ruta = _ruta_temporal("escaneado.pdf", _pdf_en_blanco())
    motivo = _espera_sin_texto(ruta, "escaneado.pdf")
    comprobar("B6 · PDF escaneado → admitido, marcado para OCR local",
              bool(motivo) and "no contiene texto extraíble" in motivo,
              repr(motivo))

    # 7) Falta pypdf (problema del entorno, no del archivo): mensaje claro
    ruta = _ruta_temporal("normal2.pdf", _pdf_con_texto("hola"))
    sys.modules["pypdf"] = None          # simula la dependencia ausente
    sys.modules["pypdfium2"] = None      # (también el motor principal)
    try:
        mensaje = _espera_valorerror(ruta, "normal2.pdf")
    finally:
        del sys.modules["pypdf"]
        del sys.modules["pypdfium2"]
    comprobar("B7 · pypdf ausente → «falta la dependencia», no culpa del archivo",
              bool(mensaje) and "pypdf" in mensaje
              and "instala" in mensaje, repr(mensaje))

    # 8) Conservación del original en subidas correctas + enlace en la respuesta
    pdf_subido = _pdf_con_texto("original conservado")
    r = _subir(CLI_ADMIN, "original_admin.pdf", pdf_subido)
    datos = r.get_json() or {}
    if datos.get("archivo"):
        SUBIDAS.append(datos["archivo"])
    comprobar("B8 · subida correcta → 200 y conserva el original en disco",
              r.status_code == 200
              and datos.get("archivo")
              and os.path.exists(os.path.join(
                  app_mod.app.config["UPLOAD_FOLDER"], datos["archivo"])),
              f"{r.status_code} {datos}")

    # 9) Subida con fallo de lectura → 400 y sin ficheros huérfanos
    antes = set(os.listdir(app_mod.app.config["UPLOAD_FOLDER"]))
    r = _subir(CLI_ADMIN, "corrupto_subida.pdf", b"basura")
    despues = set(os.listdir(app_mod.app.config["UPLOAD_FOLDER"]))
    comprobar("B9 · subida corrupta → 400 y el temporal no queda en disco",
              r.status_code == 400 and antes == despues,
              f"{r.status_code} nuevos={despues - antes}")

    # 10) Aislamiento de /archivos/<nombre>: el original solo para su dueño
    if datos.get("archivo"):
        ruta_url = "/archivos/" + datos["archivo"]
        r_admin = CLI_ADMIN.get(ruta_url)
        r_pro = CLI_PRO.get(ruta_url)
        r_free = CLI_FREE.get(ruta_url)
        comprobar("B10 · el dueño descarga su original; otros roles → 404",
                  r_admin.status_code == 200
                  and r_pro.status_code == 404
                  and r_free.status_code == 404,
                  f"admin={r_admin.status_code} pro={r_pro.status_code} "
                  f"free={r_free.status_code}")

    # 11) El original que se descarga es idéntico al subido (byte a byte)
    if datos.get("archivo"):
        comprobar("B11 · bytes del original descargados == bytes subidos",
                  r_admin.data == pdf_subido, f"{len(r_admin.data)} bytes")


# ══════════════════════════════════════════════════════════════
# C) Stirling PDF (servidor simulado local)
# ══════════════════════════════════════════════════════════════

def pruebas_stirling():
    seccion("C · Stirling PDF")
    lds_stirling.fijar_config("", False)
    _StirlingFalso.hits.clear()
    _StirlingFalso.pdf_texto = _pdf_con_texto("Texto devuelto por el OCR")

    # 1) Por defecto: ni estado activo ni una sola petición de red
    estado = lds_stirling.estado()
    comprobar("C1 · por defecto está desactivado (sin URL configurada)",
              not estado["configurado"] and not estado["activo"], str(estado))
    resultado = lds_stirling.ocr_si_disponible(
        _ruta_temporal("x.pdf", _pdf_en_blanco()))
    comprobar("C2 · desactivado: ocr_si_disponible devuelve None sin tocar red",
              resultado is None and _StirlingFalso.hits == [],
              f"hits={_StirlingFalso.hits}")

    # 2) Servidor simulado arriba y activado
    servidor = _servidor_falso(_StirlingFalso)
    url = f"http://127.0.0.1:{servidor.server_address[1]}"
    lds_stirling.fijar_config(url + "/", True)     # la barra final se limpia
    ok, detalle = lds_stirling.disponible()
    comprobar("C3 · sonda /health contra el simulador → disponible",
              ok, detalle)
    comprobar("C4 · la URL guardada no conserva barra final",
              lds_stirling.estado()["url"] == url,
              lds_stirling.estado()["url"])

    # 3) Fusión real de dos PDF a través del cliente
    salida = os.path.join(DIR_TMP, "fusionado.pdf")
    lds_stirling.fusionar_pdfs([
        _ruta_temporal("f1.pdf", _pdf_con_texto("Pagina uno")),
        _ruta_temporal("f2.pdf", _pdf_con_texto("Pagina dos"))], salida)
    with open(salida, "rb") as f:
        lector = PdfReader(io.BytesIO(f.read()))
    comprobar("C5 · fusión vía simulador → PDF válido con 2 páginas",
              len(lector.pages) == 2, f"{len(lector.pages)} páginas")

    # 4) OCR: el PDF escaneado produce texto a través del simulador
    texto = lds_stirling.ocr_a_texto(
        _ruta_temporal("scan.pdf", _pdf_en_blanco()))
    comprobar("C6 · OCR vía simulador → texto extraído localmente",
              "Texto devuelto por el OCR" in texto, repr(texto[:50]))
    comprobar("C7 · ocr_si_disponible devuelve el texto (camino de la carga)",
              "Texto devuelto por el OCR" in (lds_stirling.ocr_si_disponible(
                  _ruta_temporal("scan2.pdf", _pdf_en_blanco())) or ""))

    # 5) Un PDF normal con Stirling activo NO lo usa (cero peticiones)
    antes_hits = len(_StirlingFalso.hits)
    texto = app_mod._extraer_texto_archivo(
        _ruta_temporal("normal3.pdf", _pdf_con_texto("sin ocr necesario")),
        "normal3.pdf")
    comprobar("C8 · con texto local no se llama a Stirling (perezoso)",
              "sin ocr necesario" in texto
              and len(_StirlingFalso.hits) == antes_hits,
              f"hits nuevos={len(_StirlingFalso.hits) - antes_hits}")

    # 6) Un PDF escaneado con Stirling activo SÍ pasa por OCR (alta)
    r = _subir(CLI_ADMIN, "escaneado_ocr.pdf", _pdf_en_blanco())
    datos = r.get_json() or {}
    if datos.get("archivo"):
        SUBIDAS.append(datos["archivo"])
    texto = ""
    if r.status_code == 200:
        t = CLI_ADMIN.get(f"/api/documents/{datos['id']}/text")
        texto = (t.get_json() or {}).get("text", "")
    comprobar("C9 · carga de PDF escaneado con Stirling → texto por OCR",
              r.status_code == 200
              and "Texto devuelto por el OCR" in texto,
              f"{r.status_code} {texto[:60]!r}")

    # 7) Límite de tamaño (con dos PDF, para que la petición salga a Stirling)
    lds_stirling.fijar_config(url, True)
    limite_previo = lds_stirling.LIMITE_MB
    lds_stirling.LIMITE_MB = 0
    try:
        lds_stirling.fusionar_pdfs([_ruta_temporal("f1.pdf", _pdf_con_texto("a")),
                                   _ruta_temporal("f2.pdf", _pdf_con_texto("b"))],
                                   salida)
        comprobar("C10 · archivo que supera el límite → rechazo", False,
                  "no lanzó")
    except RuntimeError as e:
        comprobar("C10 · archivo que supera el límite → rechazo",
                  "MB" in str(e), str(e))
    finally:
        lds_stirling.LIMITE_MB = limite_previo

    # 8) URL inválida (no http/https) → nunca se usa
    ok_cfg, detalle = lds_stirling.fijar_config("file:///etc", True)
    comprobar("C11 · URL no http/https → rechazada como inválida",
              not ok_cfg and "no válida" in detalle, detalle)
    lds_stirling.fijar_config("", False)
    comprobar("C12 · URL inválida: ocr_si_disponible sigue sin lanzar",
              lds_stirling.ocr_si_disponible(
                  _ruta_temporal("y.pdf", _pdf_en_blanco())) is None)

    # 9) Servidor caído: errores claros, sin excepciones fuera de control
    servidor.shutdown()
    servidor.server_close()     # cierra el socket: rechazo inmediato
    lds_stirling.fijar_config(url, True)
    ok, detalle = lds_stirling.disponible()
    comprobar("C13 · simulador caído → «sin respuesta», no disponible",
              not ok, detalle)
    comprobar("C14 · simulador caído: ocr_si_disponible → None (sin crash)",
              lds_stirling.ocr_si_disponible(
                  _ruta_temporal("z.pdf", _pdf_en_blanco())) is None)
    try:
        lds_stirling.fusionar_pdfs([_ruta_temporal("f1.pdf", _pdf_con_texto("a")),
                                   _ruta_temporal("f2.pdf", _pdf_con_texto("b"))],
                                   salida)
        comprobar("C15 · simulador caído: fusión lanza error claro", False)
    except RuntimeError as e:
        comprobar("C15 · simulador caído: fusión lanza error claro",
                  bool(str(e)) and "Traceback" not in str(e), str(e))

    # 10) Configurado pero desactivado
    lds_stirling.fijar_config(url, False)
    ok, detalle = lds_stirling.disponible()
    comprobar("C16 · con URL pero desactivado → «desactivado en Admin»",
              not ok and "desactivado" in detalle, detalle)

    # 11) Endpoints admin: roles y operativa
    lds_stirling.fijar_config("", False)
    r = CLI_ADMIN.get("/api/admin/stirling")
    comprobar("C17 · GET /api/admin/stirling como admin → 200 con estado",
              r.status_code == 200 and r.get_json()["data"]["configurado"] is False)
    comprobar("C18 · GET /api/admin/stirling como pro → 403",
              CLI_PRO.get("/api/admin/stirling").status_code == 403)
    comprobar("C19 · GET /api/admin/stirling como free → 403",
              CLI_FREE.get("/api/admin/stirling").status_code == 403)
    r = CLI_PRO.post("/api/admin/stirling",
                     json={"url": url, "activo": True})
    comprobar("C20 · POST /api/admin/stirling como pro → 403 (no guarda)",
              r.status_code == 403
              and lds_stirling.estado()["url"] == "")

    # 12) Fusionar por endpoint (con el simulador apagado → error claro)
    r = CLI_ADMIN.post("/api/admin/stirling/fusionar", data={
        "fileInput": [(io.BytesIO(_pdf_con_texto("a")), "a.pdf"),
                      (io.BytesIO(_pdf_con_texto("b")), "b.pdf")]},
        content_type="multipart/form-data")
    comprobar("C21 · fusión con Stirling inactivo → 400 con motivo",
              r.status_code == 400
              and "no está activo" in (r.get_json() or {}).get("error", ""),
              f"{r.status_code} {r.data[:80]}")
    r = CLI_ADMIN.post("/api/admin/stirling/fusionar", data={
        "fileInput": [(io.BytesIO(_pdf_con_texto("a")), "solo.pdf")]},
        content_type="multipart/form-data")
    comprobar("C22 · fusión con un solo PDF → 400 («al menos dos»)",
              r.status_code == 400
              and "al menos dos" in (r.get_json() or {}).get("error", ""))
    r = CLI_FREE.post("/api/admin/stirling/fusionar", data={
        "fileInput": [(io.BytesIO(_pdf_con_texto("a")), "a.pdf"),
                      (io.BytesIO(_pdf_con_texto("b")), "b.pdf")]},
        content_type="multipart/form-data")
    comprobar("C23 · fusión como free → 403", r.status_code == 403)

    # 13) Estado del panel de Admin incluye Stirling
    r = CLI_ADMIN.get("/api/admin/ia")
    comprobar("C24 · /api/admin/ia informa del estado de Stirling",
              "stirling_pdf" in (r.get_json() or {}).get("proveedores", {}))

    # deja el entorno como estaba (desactivado)
    lds_stirling.fijar_config("", False)


# ══════════════════════════════════════════════════════════════
# D) RTF
# ══════════════════════════════════════════════════════════════

def pruebas_rtf():
    seccion("D · RTF")
    from app import _rtf_a_texto

    # 1) \uNNNN de Word (positivo) — antes perdido: «café» salía «caf?»
    rtf = r"{\rtf1\ansi\deff0 caf\u233? m\u225?s, euro \u8364?}"
    texto = _rtf_a_texto(rtf)
    comprobar("D1 · \\uNNNN positivo se convierte (Word con acentos y €)",
              "café" in texto and "más" in texto and "€" in texto,
              repr(texto))

    # 2) Forma negativa (\u-65303 = 233 = é en 16 bits con signo)
    texto = _rtf_a_texto(r"{\rtf1\ansi caf\u-65303?}")
    comprobar("D2 · \\uNNNN negativo (16 bits con signo) también se convierte",
              "café" in texto, repr(texto))

    # 3) Carácter de reserva \'3f en vez de ?
    texto = _rtf_a_texto(r"{\rtf1\ansi caf\u233\'3f}")
    comprobar("D3 · el carácter de reserva \'3f se descarta (RTF 1.9.1)",
              "café" in texto and "?" not in texto, repr(texto))

    # 4) ansicpg65001: \'hh consecutivos = UTF-8
    texto = _rtf_a_texto("{\\rtf1\\ansi\\ansicpg65001 caf\\'c3\\'a9 ni\\'c3\\'b1o}")
    comprobar("D4 · ansicpg65001: los \'hh se leen como UTF-8 (é, ñ)",
              "café" in texto and "niño" in texto, repr(texto))

    # 5) Compatibilidad con lo que ya funcionaba (cp1252, \par, \~)
    texto = _rtf_a_texto(
        r"{\rtf1\ansi\ansicpg1252 l\'ednea uno\par l\'ednea dos caf\'e9 m\~s}")
    comprobar("D5 · cp1252, \\par y \\~ siguen intactos",
              "línea uno" in texto and "línea dos" in texto
              and "café" in texto and "m s" in texto,
              repr(texto))

    # 6) Exportación: pares de sustitución para astrales (emoji)
    escapado = _rtf_escape("fiesta 🎉")
    cp = ord("🎉") - 0x10000
    alto = 0xD800 + (cp >> 10)
    bajo = 0xDC00 + (cp & 0x3FF)
    esperado = f"\\u{alto - 0x10000}?\\u{bajo - 0x10000}?"
    comprobar("D6 · la exportación escribe par de sustitución para emoji",
              esperado in escapado, f"{escapado!r} (esperado {esperado!r})")

    # 7) Ida y vuelta completa: exportar → importar conserva todo
    original = "Adiós señor Muñoz — café, añoranza y €5. 🎉 Fin."
    rtf_bytes = exportar_rtf(original)
    vuelta = _rtf_a_texto(rtf_bytes.decode("ascii"))
    comprobar("D7 · ida y vuelta exportar→importar sin pérdida de contenido",
              all(c in vuelta for c in ("Adiós", "Muñoz", "café", "añoranza",
                                        "€", "🎉", "Fin")),
              repr(vuelta[:120]))

    # 8) Subida de un .rtf real de Word con \uN: llega con acentos
    rtf_word = ("{\\rtf1\\ansi\\ansicpg1252\\deff0{\\fonttbl{\\f0 Arial;}}\n"
                "\\f0\\fs24 Caf\\u233? electr\\u243?nico\\par\n}")
    r = _subir(CLI_ADMIN, "word_acentos.rtf", rtf_word.encode("ascii"))
    texto = ""
    if r.status_code == 200:
        d = r.get_json()
        if d.get("archivo"):
            SUBIDAS.append(d["archivo"])
        t = CLI_ADMIN.get(f"/api/documents/{d['id']}/text")
        texto = (t.get_json() or {}).get("text", "")
    comprobar("B12/D8 · subida de RTF estilo Word → acentos conservados",
              r.status_code == 200 and "Café" in texto
              and "electrónico" in texto,
              f"{r.status_code} {texto!r}")


# ══════════════════════════════════════════════════════════════
# E) Traducción (servidor MyMemory simulado en local)
# ══════════════════════════════════════════════════════════════

class _RespuestaFake:
    def __init__(self, datos):
        self._datos = json.dumps(datos).encode("utf-8")

    def read(self):
        return self._datos

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def pruebas_traduccion():
    seccion("E · Traducción")
    original_urlopen = urllib.request.urlopen
    consultas, modo = [], {"m": "ok"}

    def fake_urlopen(req, timeout=None, context=None, **kwargs):
        url = req.full_url if hasattr(req, "full_url") else str(req)
        consulta = urllib.parse.parse_qs(
            urllib.parse.urlparse(url).query).get("q", [""])[0]
        consultas.append(consulta)
        if modo["m"] == "red":
            raise urllib.error.URLError("red caída (simulada)")
        if modo["m"] == "cuota":
            return _RespuestaFake({"responseStatus": 200, "responseData": {
                "translatedText": "MYMEMORY WARNING: YOU USED UP ALL YOUR "
                                  "TRANSLATIONS FOR TODAY"}})
        # traducción «identidad»: devuelve el mismo texto (permite comprobar
        # el troceado y la unión sin depender de un motor real)
        return _RespuestaFake({"responseStatus": 200, "responseData": {
            "translatedText": consulta}})

    urllib.request.urlopen = fake_urlopen
    # El motor gratuito (MyMemory) solo se usa si NO hay motor contextual: se
    # desactiva la clave para que esta sección pruebe el motor de reserva.
    import app as _app
    import traductor as _traductor
    _clave_original = os.environ.get("LDS_NVIDIA_CLAVE")
    os.environ["LDS_NVIDIA_CLAVE"] = ""
    try:
        import clave_nvidia as _cn
        _cn.olvidar()
    except Exception:
        pass
    _traductor.llm_disponible = lambda: False
    try:
        def traducir(texto, origen="es", destino="en"):
            cuerpo = {"texto": texto, "origen": origen, "destino": destino,
                      "motor": "gratuito"}
            d = (CLI_FREE.post("/traducir", json=cuerpo).get_json()) or {}
            estado = d.get("estado")
            if estado == "en_proceso":      # v3.15.0: trabajo asíncrono
                import time as _t
                for _ in range(40):
                    _t.sleep(0.3)
                    d = (CLI_FREE.post("/traducir",
                                       json=cuerpo).get_json()) or {}
                    estado = d.get("estado")
                    if estado in ("completado", "fallo", "aviso"):
                        break
            return d

        # 1) Texto corto: completado con el motor gratuito, sin nota
        if os.environ.get("LDS_DEBUG_E"):
            import sys as _sys
            _r = CLI_FREE.post("/traducir", json={"texto": "Hola mundo feliz",
                                                  "origen": "es", "destino": "en",
                                                  "motor": "gratuito"})
            print("    DEBUG respuesta cruda:", _r.status_code,
                  repr(_r.get_data()[:200]), file=_sys.stderr)
        d = traducir("Hola mundo feliz")
        comprobar("E1 · traducción satisfactoria → motor gratuito declarado",
                  d.get("estado") == "completado"
                  and d.get("motor") == "gratuito"
                  and "MyMemory" in (d.get("proveedor") or ""),
                  str(d)[:110])
        comprobar("E2 · texto corto: sin nota de truncamiento",
                  not d.get("nota_truncamiento"),
                  str(d.get("nota_truncamiento")))

        # 2) Unión en fronteras de palabra (antes: palabras partidas con espacio)
        palabras = " ".join(f"palabra{i}" for i in range(220))   # ~1530 car.
        consultas.clear()
        d = traducir(palabras)
        salida = d.get("traduccion") or d.get("texto_traducido") or ""
        comprobar("E3 · troceado en fronteras de palabra: sin espacios raros",
                  _normalizar(salida) == _normalizar(palabras)
                  and "palabr a" not in salida,
                  repr(salida[:80]))
        comprobar("E4 · cada trozo enviado ≤ 450 caracteres",
                  all(len(c) <= 450 for c in consultas),
                  f"máx={max((len(c) for c in consultas), default=0)}")

        # 3) Texto largo: el límite gratuito se AVISA (nunca en silencio)
        largo = "palabra larga de prueba " * 220      # ~5500 caracteres
        consultas.clear()
        d = traducir(largo)
        nota = d.get("nota_truncamiento") or ""
        comprobar("E5 · texto largo → nota de truncamiento visible",
                  d.get("estado") == "completado" and "4000" in nota
                  and "sin traducir" in nota, repr(nota))
        total_enviado = sum(len(c) for c in consultas)
        comprobar("E6 · solo viajan los primeros 4000 caracteres al motor",
                  total_enviado <= 4000,
                  f"enviados={total_enviado}")
        comprobar("E7 · la traducción no mezcla palabras del corte",
                  (d.get("traduccion") or "").startswith("palabra larga"),
                  repr((d.get("traduccion") or "")[:40]))

        # 4) Cuota agotada: motivo concreto, no genérico
        modo["m"] = "cuota"
        d = traducir("Texto de prueba para la cuota")
        comprobar("E8 · cuota agotada → fallo con motivo concreto",
                  d.get("estado") == "fallo"
                  and "rechazó" in (d.get("motivo") or ""),
                  str(d)[:140])

        # 5) Sin red: motivo concreto
        modo["m"] = "red"
        d = traducir("Texto de prueba sin red")
        comprobar("E9 · sin red → motivo «Sin conexión», no un genérico",
                  d.get("estado") == "fallo"
                  and "Sin conexión" in (d.get("motivo") or ""),
                  str(d)[:140])
        modo["m"] = "ok"

        # 6) Interfaz del resultado: la nota se muestra en el frontend
        with open(os.path.join(RAIZ, "frontend", "script.js"),
                  encoding="utf-8") as f:
            js = f.read()
        comprobar("E10 · el frontend muestra la nota de truncamiento",
                  "nota_truncamiento" in js)
        comprobar("E11 · el frontend sondea mientras el trabajo siga activo",
                  "en_proceso" in js and "IA_CONFIG" in js)
    finally:
        urllib.request.urlopen = original_urlopen
        if _clave_original is not None:
            os.environ["LDS_NVIDIA_CLAVE"] = _clave_original
        try:
            import clave_nvidia as _cn
            _cn.olvidar()
        except Exception:
            pass


# ══════════════════════════════════════════════════════════════
# A) Navegación de Admin (verificación estática del parche)
# ══════════════════════════════════════════════════════════════

def pruebas_navegacion_admin():
    seccion("A · Navegación de Admin")
    with open(os.path.join(RAIZ, "frontend", "script.js"), encoding="utf-8") as f:
        js = f.read()
    # El defecto reproducido en navegador: al desactivar una pestaña estando
    # dentro, el panel conservaba «active»; al reactivarlo se mostraban DOS
    # paneles y DOS botones a la vez. La corrección debe limpiar ambas cosas
    # y persistir el cambio de vista (o la recarga abriría el panel apagado).
    comprobar("A1 · actualizarPestanas limpia «active» del panel desactivado",
              "panelElement.classList.remove('active')" in js)
    comprobar("A2 · …y del botón de navegación correspondiente",
              "navBtn?.classList.remove('active')" in js)
    comprobar("A3 · la vista vuelve a Documento en la config persistida",
              "estadoApp.config.panelActual = 'documento';\n"
              "                guardarConfig();" in js)
    # El modal de Admin es la ÚNICA pantalla de configuración (decisión de
    # sustituir pantallas por el modal superpuesto): no debe existir ninguna
    # otra zona de configuración duplicada.
    with open(os.path.join(RAIZ, "frontend", "index.html"), encoding="utf-8") as f:
        html = f.read()
    comprobar("A4 · existe un único panel de configuración (panel-admin)",
              html.count('id="panel-admin"') == 1
              and 'id="config-modal"' not in html)
    # Fase C: las pestañas desactivadas se aplican TAMBIÉN al arrancar (antes
    # solo al guardar en el modal: tras recargar reaparecían los botones y los
    # paneles que el admin había apagado).
    comprobar("A5 · las pestañas guardadas se aplican al arrancar",
              "actualizarPestanas();\n}" in js)
    comprobar("A6 · una config que apunte a pestaña apagada se corrige a Documento",
              "else if (estadoApp.config.panelActual === clave)" in js)


# ══════════════════════════════════════════════════════════════
# B) Lectura de PDF
# ══════════════════════════════════════════════════════════════

def _espera_valorerror(ruta, nombre_archivo):
    try:
        app_mod._extraer_texto_archivo(ruta, nombre_archivo)
        return None
    except ValueError as e:
        return str(e)


def _espera_sin_texto(ruta, nombre_archivo):
    """Escaneado o imagen: documento ADMITIDO pero sin texto (v3.0.0)."""
    try:
        app_mod._extraer_texto_archivo(ruta, nombre_archivo)
        return None
    except app_mod.DocumentoSinTexto as e:
        return e.motivo


def pruebas_pdf():
    seccion("B · Lectura de PDF")
    extraer = app_mod._extraer_texto_archivo

    # 1) PDF normal con capa de texto
    ruta = _ruta_temporal("normal.pdf", _pdf_con_texto("Buenos dias LibraryDS"))
    texto = extraer(ruta, "normal.pdf")
    comprobar("B1 · PDF normal con texto se lee correctamente",
              "Buenos dias LibraryDS" in texto, repr(texto[:60]))

    # 2) Protegido con contraseña vacía (solo restricciones): legible
    ruta = _ruta_temporal("permisos.pdf",
                          _pdf_protegido("", "solo permisos de lectura"))
    try:
        texto = extraer(ruta, "permisos.pdf")
        comprobar("B2 · PDF con solo restricciones de permisos es legible",
                  "solo permisos de lectura" in texto, repr(texto[:60]))
    except ValueError as e:
        comprobar("B2 · PDF con solo restricciones de permisos es legible",
                  False, str(e))

    # 3) Protegido con contraseña real: mensaje claro, no «corrupto»
    ruta = _ruta_temporal("secreto.pdf",
                          _pdf_protegido("clave-secreta", "contenido oculto"))
    mensaje = _espera_valorerror(ruta, "secreto.pdf")
    comprobar("B3 · PDF protegido con contraseña → mensaje específico",
              bool(mensaje) and "protegido con contraseña" in mensaje,
              repr(mensaje))

    # 4) Corrupto: mensaje que lo dice
    ruta = _ruta_temporal("corrupto.pdf", b"esto no es un pdf vallarta")
    mensaje = _espera_valorerror(ruta, "corrupto.pdf")
    comprobar("B4 · PDF corrupto → «¿está corrupto o incompleto?»",
              bool(mensaje) and "corrupto" in mensaje, repr(mensaje))

    # 5) Sin páginas
    ruta = _ruta_temporal("vacio.pdf", _pdf_vacio())
    mensaje = _espera_valorerror(ruta, "vacio.pdf")
    comprobar("B5 · PDF sin páginas → mensaje específico",
              bool(mensaje) and "no tiene páginas" in mensaje, repr(mensaje))

    # 6) Escaneado (sin capa de texto) y Stirling apagado: desde v3.0.0 NO es
    #    un error: se admite y se marca para el OCR local del navegador.
    lds_stirling.fijar_config("", False)
    ruta = _ruta_temporal("escaneado.pdf", _pdf_en_blanco())
    motivo = _espera_sin_texto(ruta, "escaneado.pdf")
    comprobar("B6 · PDF escaneado → admitido, marcado para OCR local",
              bool(motivo) and "no contiene texto extraíble" in motivo,
              repr(motivo))

    # 7) Falta pypdf (problema del entorno, no del archivo): mensaje claro
    ruta = _ruta_temporal("normal2.pdf", _pdf_con_texto("hola"))
    sys.modules["pypdf"] = None          # simula la dependencia ausente
    sys.modules["pypdfium2"] = None      # (también el motor principal)
    try:
        mensaje = _espera_valorerror(ruta, "normal2.pdf")
    finally:
        del sys.modules["pypdf"]
        del sys.modules["pypdfium2"]
    comprobar("B7 · pypdf ausente → «falta la dependencia», no culpa del archivo",
              bool(mensaje) and "pypdf" in mensaje
              and "instala" in mensaje, repr(mensaje))

    # 8) Conservación del original en subidas correctas + enlace en la respuesta
    pdf_subido = _pdf_con_texto("original conservado")
    r = _subir(CLI_ADMIN, "original_admin.pdf", pdf_subido)
    datos = r.get_json() or {}
    if datos.get("archivo"):
        SUBIDAS.append(datos["archivo"])
    comprobar("B8 · subida correcta → 200 y conserva el original en disco",
              r.status_code == 200
              and datos.get("archivo")
              and os.path.exists(os.path.join(
                  app_mod.app.config["UPLOAD_FOLDER"], datos["archivo"])),
              f"{r.status_code} {datos}")

    # 9) Subida con fallo de lectura → 400 y sin ficheros huérfanos
    antes = set(os.listdir(app_mod.app.config["UPLOAD_FOLDER"]))
    r = _subir(CLI_ADMIN, "corrupto_subida.pdf", b"basura")
    despues = set(os.listdir(app_mod.app.config["UPLOAD_FOLDER"]))
    comprobar("B9 · subida corrupta → 400 y el temporal no queda en disco",
              r.status_code == 400 and antes == despues,
              f"{r.status_code} nuevos={despues - antes}")

    # 10) Aislamiento de /archivos/<nombre>: el original solo para su dueño
    if datos.get("archivo"):
        ruta_url = "/archivos/" + datos["archivo"]
        r_admin = CLI_ADMIN.get(ruta_url)
        r_pro = CLI_PRO.get(ruta_url)
        r_free = CLI_FREE.get(ruta_url)
        comprobar("B10 · el dueño descarga su original; otros roles → 404",
                  r_admin.status_code == 200
                  and r_pro.status_code == 404
                  and r_free.status_code == 404,
                  f"admin={r_admin.status_code} pro={r_pro.status_code} "
                  f"free={r_free.status_code}")

    # 11) El original que se descarga es idéntico al subido (byte a byte)
    if datos.get("archivo"):
        comprobar("B11 · bytes del original descargados == bytes subidos",
                  r_admin.data == pdf_subido, f"{len(r_admin.data)} bytes")


# ══════════════════════════════════════════════════════════════
# C) Stirling PDF (servidor simulado local)
# ══════════════════════════════════════════════════════════════

def pruebas_stirling():
    seccion("C · Stirling PDF")
    lds_stirling.fijar_config("", False)
    _StirlingFalso.hits.clear()
    _StirlingFalso.pdf_texto = _pdf_con_texto("Texto devuelto por el OCR")

    # 1) Por defecto: ni estado activo ni una sola petición de red
    estado = lds_stirling.estado()
    comprobar("C1 · por defecto está desactivado (sin URL configurada)",
              not estado["configurado"] and not estado["activo"], str(estado))
    resultado = lds_stirling.ocr_si_disponible(
        _ruta_temporal("x.pdf", _pdf_en_blanco()))
    comprobar("C2 · desactivado: ocr_si_disponible devuelve None sin tocar red",
              resultado is None and _StirlingFalso.hits == [],
              f"hits={_StirlingFalso.hits}")

    # 2) Servidor simulado arriba y activado
    servidor = _servidor_falso(_StirlingFalso)
    url = f"http://127.0.0.1:{servidor.server_address[1]}"
    lds_stirling.fijar_config(url + "/", True)     # la barra final se limpia
    ok, detalle = lds_stirling.disponible()
    comprobar("C3 · sonda /health contra el simulador → disponible",
              ok, detalle)
    comprobar("C4 · la URL guardada no conserva barra final",
              lds_stirling.estado()["url"] == url,
              lds_stirling.estado()["url"])

    # 3) Fusión real de dos PDF a través del cliente
    salida = os.path.join(DIR_TMP, "fusionado.pdf")
    lds_stirling.fusionar_pdfs([
        _ruta_temporal("f1.pdf", _pdf_con_texto("Pagina uno")),
        _ruta_temporal("f2.pdf", _pdf_con_texto("Pagina dos"))], salida)
    with open(salida, "rb") as f:
        lector = PdfReader(io.BytesIO(f.read()))
    comprobar("C5 · fusión vía simulador → PDF válido con 2 páginas",
              len(lector.pages) == 2, f"{len(lector.pages)} páginas")

    # 4) OCR: el PDF escaneado produce texto a través del simulador
    texto = lds_stirling.ocr_a_texto(
        _ruta_temporal("scan.pdf", _pdf_en_blanco()))
    comprobar("C6 · OCR vía simulador → texto extraído localmente",
              "Texto devuelto por el OCR" in texto, repr(texto[:50]))
    comprobar("C7 · ocr_si_disponible devuelve el texto (camino de la carga)",
              "Texto devuelto por el OCR" in (lds_stirling.ocr_si_disponible(
                  _ruta_temporal("scan2.pdf", _pdf_en_blanco())) or ""))

    # 5) Un PDF normal con Stirling activo NO lo usa (cero peticiones)
    antes_hits = len(_StirlingFalso.hits)
    texto = app_mod._extraer_texto_archivo(
        _ruta_temporal("normal3.pdf", _pdf_con_texto("sin ocr necesario")),
        "normal3.pdf")
    comprobar("C8 · con texto local no se llama a Stirling (perezoso)",
              "sin ocr necesario" in texto
              and len(_StirlingFalso.hits) == antes_hits,
              f"hits nuevos={len(_StirlingFalso.hits) - antes_hits}")

    # 6) Un PDF escaneado con Stirling activo SÍ pasa por OCR (alta)
    r = _subir(CLI_ADMIN, "escaneado_ocr.pdf", _pdf_en_blanco())
    datos = r.get_json() or {}
    if datos.get("archivo"):
        SUBIDAS.append(datos["archivo"])
    texto = ""
    if r.status_code == 200:
        t = CLI_ADMIN.get(f"/api/documents/{datos['id']}/text")
        texto = (t.get_json() or {}).get("text", "")
    comprobar("C9 · carga de PDF escaneado con Stirling → texto por OCR",
              r.status_code == 200
              and "Texto devuelto por el OCR" in texto,
              f"{r.status_code} {texto[:60]!r}")

    # 7) Límite de tamaño (con dos PDF, para que la petición salga a Stirling)
    lds_stirling.fijar_config(url, True)
    limite_previo = lds_stirling.LIMITE_MB
    lds_stirling.LIMITE_MB = 0
    try:
        lds_stirling.fusionar_pdfs([_ruta_temporal("f1.pdf", _pdf_con_texto("a")),
                                   _ruta_temporal("f2.pdf", _pdf_con_texto("b"))],
                                   salida)
        comprobar("C10 · archivo que supera el límite → rechazo", False,
                  "no lanzó")
    except RuntimeError as e:
        comprobar("C10 · archivo que supera el límite → rechazo",
                  "MB" in str(e), str(e))
    finally:
        lds_stirling.LIMITE_MB = limite_previo

    # 8) URL inválida (no http/https) → nunca se usa
    ok_cfg, detalle = lds_stirling.fijar_config("file:///etc", True)
    comprobar("C11 · URL no http/https → rechazada como inválida",
              not ok_cfg and "no válida" in detalle, detalle)
    lds_stirling.fijar_config("", False)
    comprobar("C12 · URL inválida: ocr_si_disponible sigue sin lanzar",
              lds_stirling.ocr_si_disponible(
                  _ruta_temporal("y.pdf", _pdf_en_blanco())) is None)

    # 9) Servidor caído: errores claros, sin excepciones fuera de control
    servidor.shutdown()
    servidor.server_close()     # cierra el socket: rechazo inmediato
    lds_stirling.fijar_config(url, True)
    ok, detalle = lds_stirling.disponible()
    comprobar("C13 · simulador caído → «sin respuesta», no disponible",
              not ok, detalle)
    comprobar("C14 · simulador caído: ocr_si_disponible → None (sin crash)",
              lds_stirling.ocr_si_disponible(
                  _ruta_temporal("z.pdf", _pdf_en_blanco())) is None)
    try:
        lds_stirling.fusionar_pdfs([_ruta_temporal("f1.pdf", _pdf_con_texto("a")),
                                   _ruta_temporal("f2.pdf", _pdf_con_texto("b"))],
                                   salida)
        comprobar("C15 · simulador caído: fusión lanza error claro", False)
    except RuntimeError as e:
        comprobar("C15 · simulador caído: fusión lanza error claro",
                  bool(str(e)) and "Traceback" not in str(e), str(e))

    # 10) Configurado pero desactivado
    lds_stirling.fijar_config(url, False)
    ok, detalle = lds_stirling.disponible()
    comprobar("C16 · con URL pero desactivado → «desactivado en Admin»",
              not ok and "desactivado" in detalle, detalle)

    # 11) Endpoints admin: roles y operativa
    lds_stirling.fijar_config("", False)
    r = CLI_ADMIN.get("/api/admin/stirling")
    comprobar("C17 · GET /api/admin/stirling como admin → 200 con estado",
              r.status_code == 200 and r.get_json()["data"]["configurado"] is False)
    comprobar("C18 · GET /api/admin/stirling como pro → 403",
              CLI_PRO.get("/api/admin/stirling").status_code == 403)
    comprobar("C19 · GET /api/admin/stirling como free → 403",
              CLI_FREE.get("/api/admin/stirling").status_code == 403)
    r = CLI_PRO.post("/api/admin/stirling",
                     json={"url": url, "activo": True})
    comprobar("C20 · POST /api/admin/stirling como pro → 403 (no guarda)",
              r.status_code == 403
              and lds_stirling.estado()["url"] == "")

    # 12) Fusionar por endpoint (con el simulador apagado → error claro)
    r = CLI_ADMIN.post("/api/admin/stirling/fusionar", data={
        "fileInput": [(io.BytesIO(_pdf_con_texto("a")), "a.pdf"),
                      (io.BytesIO(_pdf_con_texto("b")), "b.pdf")]},
        content_type="multipart/form-data")
    comprobar("C21 · fusión con Stirling inactivo → 400 con motivo",
              r.status_code == 400
              and "no está activo" in (r.get_json() or {}).get("error", ""),
              f"{r.status_code} {r.data[:80]}")
    r = CLI_ADMIN.post("/api/admin/stirling/fusionar", data={
        "fileInput": [(io.BytesIO(_pdf_con_texto("a")), "solo.pdf")]},
        content_type="multipart/form-data")
    comprobar("C22 · fusión con un solo PDF → 400 («al menos dos»)",
              r.status_code == 400
              and "al menos dos" in (r.get_json() or {}).get("error", ""))
    r = CLI_FREE.post("/api/admin/stirling/fusionar", data={
        "fileInput": [(io.BytesIO(_pdf_con_texto("a")), "a.pdf"),
                      (io.BytesIO(_pdf_con_texto("b")), "b.pdf")]},
        content_type="multipart/form-data")
    comprobar("C23 · fusión como free → 403", r.status_code == 403)

    # 13) Estado del panel de Admin incluye Stirling
    r = CLI_ADMIN.get("/api/admin/ia")
    comprobar("C24 · /api/admin/ia informa del estado de Stirling",
              "stirling_pdf" in (r.get_json() or {}).get("proveedores", {}))

    # deja el entorno como estaba (desactivado)
    lds_stirling.fijar_config("", False)


# ══════════════════════════════════════════════════════════════
# D) RTF
# ══════════════════════════════════════════════════════════════

def pruebas_rtf():
    seccion("D · RTF")
    from app import _rtf_a_texto

    # 1) \uNNNN de Word (positivo) — antes perdido: «café» salía «caf?»
    rtf = r"{\rtf1\ansi\deff0 caf\u233? m\u225?s, euro \u8364?}"
    texto = _rtf_a_texto(rtf)
    comprobar("D1 · \\uNNNN positivo se convierte (Word con acentos y €)",
              "café" in texto and "más" in texto and "€" in texto,
              repr(texto))

    # 2) Forma negativa (\u-65303 = 233 = é en 16 bits con signo)
    texto = _rtf_a_texto(r"{\rtf1\ansi caf\u-65303?}")
    comprobar("D2 · \\uNNNN negativo (16 bits con signo) también se convierte",
              "café" in texto, repr(texto))

    # 3) Carácter de reserva \'3f en vez de ?
    texto = _rtf_a_texto(r"{\rtf1\ansi caf\u233\'3f}")
    comprobar("D3 · el carácter de reserva \'3f se descarta (RTF 1.9.1)",
              "café" in texto and "?" not in texto, repr(texto))

    # 4) ansicpg65001: \'hh consecutivos = UTF-8
    texto = _rtf_a_texto("{\\rtf1\\ansi\\ansicpg65001 caf\\'c3\\'a9 ni\\'c3\\'b1o}")
    comprobar("D4 · ansicpg65001: los \'hh se leen como UTF-8 (é, ñ)",
              "café" in texto and "niño" in texto, repr(texto))

    # 5) Compatibilidad con lo que ya funcionaba (cp1252, \par, \~)
    texto = _rtf_a_texto(
        r"{\rtf1\ansi\ansicpg1252 l\'ednea uno\par l\'ednea dos caf\'e9 m\~s}")
    comprobar("D5 · cp1252, \\par y \\~ siguen intactos",
              "línea uno" in texto and "línea dos" in texto
              and "café" in texto and "m s" in texto,
              repr(texto))

    # 6) Exportación: pares de sustitución para astrales (emoji)
    escapado = _rtf_escape("fiesta 🎉")
    cp = ord("🎉") - 0x10000
    alto = 0xD800 + (cp >> 10)
    bajo = 0xDC00 + (cp & 0x3FF)
    esperado = f"\\u{alto - 0x10000}?\\u{bajo - 0x10000}?"
    comprobar("D6 · la exportación escribe par de sustitución para emoji",
              esperado in escapado, f"{escapado!r} (esperado {esperado!r})")

    # 7) Ida y vuelta completa: exportar → importar conserva todo
    original = "Adiós señor Muñoz — café, añoranza y €5. 🎉 Fin."
    rtf_bytes = exportar_rtf(original)
    vuelta = _rtf_a_texto(rtf_bytes.decode("ascii"))
    comprobar("D7 · ida y vuelta exportar→importar sin pérdida de contenido",
              all(c in vuelta for c in ("Adiós", "Muñoz", "café", "añoranza",
                                        "€", "🎉", "Fin")),
              repr(vuelta[:120]))

    # 8) Subida de un .rtf real de Word con \uN: llega con acentos
    rtf_word = ("{\\rtf1\\ansi\\ansicpg1252\\deff0{\\fonttbl{\\f0 Arial;}}\n"
                "\\f0\\fs24 Caf\\u233? electr\\u243?nico\\par\n}")
    r = _subir(CLI_ADMIN, "word_acentos.rtf", rtf_word.encode("ascii"))
    texto = ""
    if r.status_code == 200:
        d = r.get_json()
        if d.get("archivo"):
            SUBIDAS.append(d["archivo"])
        t = CLI_ADMIN.get(f"/api/documents/{d['id']}/text")
        texto = (t.get_json() or {}).get("text", "")
    comprobar("B12/D8 · subida de RTF estilo Word → acentos conservados",
              r.status_code == 200 and "Café" in texto
              and "electrónico" in texto,
              f"{r.status_code} {texto!r}")


# ══════════════════════════════════════════════════════════════
# E) Traducción (servidor MyMemory simulado en local)
# ══════════════════════════════════════════════════════════════

class _RespuestaFake:
    def __init__(self, datos):
        self._datos = json.dumps(datos).encode("utf-8")

    def read(self):
        return self._datos

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def pruebas_traduccion():
    seccion("E · Traducción")
    original_urlopen = urllib.request.urlopen
    consultas, modo = [], {"m": "ok"}

    def fake_urlopen(req, timeout=None, context=None, **kwargs):
        url = req.full_url if hasattr(req, "full_url") else str(req)
        consulta = urllib.parse.parse_qs(
            urllib.parse.urlparse(url).query).get("q", [""])[0]
        consultas.append(consulta)
        if modo["m"] == "red":
            raise urllib.error.URLError("red caída (simulada)")
        if modo["m"] == "cuota":
            return _RespuestaFake({"responseStatus": 200, "responseData": {
                "translatedText": "MYMEMORY WARNING: YOU USED UP ALL YOUR "
                                  "TRANSLATIONS FOR TODAY"}})
        # traducción «identidad»: devuelve el mismo texto (permite comprobar
        # el troceado y la unión sin depender de un motor real)
        return _RespuestaFake({"responseStatus": 200, "responseData": {
            "translatedText": consulta}})

    urllib.request.urlopen = fake_urlopen
    # El motor gratuito (MyMemory) solo se usa si NO hay motor contextual: se
    # desactiva la clave para que esta sección pruebe el motor de reserva.
    import app as _app
    import traductor as _traductor
    _clave_original = os.environ.get("LDS_NVIDIA_CLAVE")
    os.environ["LDS_NVIDIA_CLAVE"] = ""
    try:
        import clave_nvidia as _cn
        _cn.olvidar()
    except Exception:
        pass
    _traductor.llm_disponible = lambda: False
    try:
        def traducir(texto, origen="es", destino="en"):
            cuerpo = {"texto": texto, "origen": origen, "destino": destino,
                      "motor": "gratuito"}
            d = (CLI_FREE.post("/traducir", json=cuerpo).get_json()) or {}
            estado = d.get("estado")
            if estado == "en_proceso":      # v3.15.0: trabajo asíncrono
                import time as _t
                for _ in range(40):
                    _t.sleep(0.3)
                    d = (CLI_FREE.post("/traducir",
                                       json=cuerpo).get_json()) or {}
                    estado = d.get("estado")
                    if estado in ("completado", "fallo", "aviso"):
                        break
            return d

        # 1) Texto corto: completado con el motor gratuito, sin nota
        d = traducir("Hola mundo feliz")
        comprobar("E1 · traducción satisfactoria → motor gratuito declarado",
                  d.get("estado") == "completado"
                  and d.get("motor") == "gratuito"
                  and "MyMemory" in (d.get("proveedor") or ""),
                  str(d)[:110])
        comprobar("E2 · texto corto: sin nota de truncamiento",
                  not d.get("nota_truncamiento"),
                  str(d.get("nota_truncamiento")))

        # 2) Unión en fronteras de palabra (antes: palabras partidas con espacio)
        palabras = " ".join(f"palabra{i}" for i in range(220))   # ~1530 car.
        consultas.clear()
        d = traducir(palabras)
        salida = d.get("traduccion") or d.get("texto_traducido") or ""
        comprobar("E3 · troceado en fronteras de palabra: sin espacios raros",
                  _normalizar(salida) == _normalizar(palabras)
                  and "palabr a" not in salida,
                  repr(salida[:80]))
        comprobar("E4 · cada trozo enviado ≤ 450 caracteres",
                  all(len(c) <= 450 for c in consultas),
                  f"máx={max((len(c) for c in consultas), default=0)}")

        # 3) Texto largo: el límite gratuito se AVISA (nunca en silencio)
        largo = "palabra larga de prueba " * 220      # ~5500 caracteres
        consultas.clear()
        d = traducir(largo)
        nota = d.get("nota_truncamiento") or ""
        comprobar("E5 · texto largo → nota de truncamiento visible",
                  d.get("estado") == "completado" and "4000" in nota
                  and "sin traducir" in nota, repr(nota))
        total_enviado = sum(len(c) for c in consultas)
        comprobar("E6 · solo viajan los primeros 4000 caracteres al motor",
                  total_enviado <= 4000,
                  f"enviados={total_enviado}")
        comprobar("E7 · la traducción no mezcla palabras del corte",
                  (d.get("traduccion") or "").startswith("palabra larga"),
                  repr((d.get("traduccion") or "")[:40]))

        # 4) Cuota agotada: motivo concreto, no genérico
        modo["m"] = "cuota"
        d = traducir("Texto de prueba para la cuota")
        comprobar("E8 · cuota agotada → fallo con motivo concreto",
                  d.get("estado") == "fallo"
                  and "rechazó" in (d.get("motivo") or ""),
                  str(d)[:140])

        # 5) Sin red: motivo concreto
        modo["m"] = "red"
        d = traducir("Texto de prueba sin red")
        comprobar("E9 · sin red → motivo «Sin conexión», no un genérico",
                  d.get("estado") == "fallo"
                  and "Sin conexión" in (d.get("motivo") or ""),
                  str(d)[:140])
        modo["m"] = "ok"

        # 6) Interfaz del resultado: la nota se muestra en el frontend
        with open(os.path.join(RAIZ, "frontend", "script.js"),
                  encoding="utf-8") as f:
            js = f.read()
        comprobar("E10 · el frontend muestra la nota de truncamiento",
                  "nota_truncamiento" in js)
        comprobar("E11 · el frontend sondea mientras el trabajo siga activo",
                  "en_proceso" in js and "IA_CONFIG" in js)
    finally:
        urllib.request.urlopen = original_urlopen
        if _clave_original is not None:
            os.environ["LDS_NVIDIA_CLAVE"] = _clave_original
        try:
            import clave_nvidia as _cn
            _cn.olvidar()
        except Exception:
            pass


# ══════════════════════════════════════════════════════════════
# A) Navegación de Admin (verificación estática del parche)
# ══════════════════════════════════════════════════════════════

def pruebas_navegacion_admin():
    seccion("A · Navegación de Admin")
    with open(os.path.join(RAIZ, "frontend", "script.js"), encoding="utf-8") as f:
        js = f.read()
    # El defecto reproducido en navegador: al desactivar una pestaña estando
    # dentro, el panel conservaba «active»; al reactivarlo se mostraban DOS
    # paneles y DOS botones a la vez. La corrección debe limpiar ambas cosas
    # y persistir el cambio de vista (o la recarga abriría el panel apagado).
    comprobar("A1 · actualizarPestanas limpia «active» del panel desactivado",
              "panelElement.classList.remove('active')" in js)
    comprobar("A2 · …y del botón de navegación correspondiente",
              "navBtn?.classList.remove('active')" in js)
    comprobar("A3 · la vista vuelve a Documento en la config persistida",
              "estadoApp.config.panelActual = 'documento';\n"
              "                guardarConfig();" in js)
    # El modal de Admin es la ÚNICA pantalla de configuración (decisión de
    # sustituir pantallas por el modal superpuesto): no debe existir ninguna
    # otra zona de configuración duplicada.
    with open(os.path.join(RAIZ, "frontend", "index.html"), encoding="utf-8") as f:
        html = f.read()
    comprobar("A4 · existe un único panel de configuración (panel-admin)",
              html.count('id="panel-admin"') == 1
              and 'id="config-modal"' not in html)
    # Fase C: las pestañas desactivadas se aplican TAMBIÉN al arrancar (antes
    # solo al guardar en el modal: tras recargar reaparecían los botones y los
    # paneles que el admin había apagado).
    comprobar("A5 · las pestañas guardadas se aplican al arrancar",
              "actualizarPestanas();\n}" in js)
    comprobar("A6 · una config que apunte a pestaña apagada se corrige a Documento",
              "else if (estadoApp.config.panelActual === clave)" in js)


# ══════════════════════════════════════════════════════════════
# B) Lectura de PDF
# ══════════════════════════════════════════════════════════════

def _espera_valorerror(ruta, nombre_archivo):
    try:
        app_mod._extraer_texto_archivo(ruta, nombre_archivo)
        return None
    except ValueError as e:
        return str(e)


def _espera_sin_texto(ruta, nombre_archivo):
    """Escaneado o imagen: documento ADMITIDO pero sin texto (v3.0.0)."""
    try:
        app_mod._extraer_texto_archivo(ruta, nombre_archivo)
        return None
    except app_mod.DocumentoSinTexto as e:
        return e.motivo


def pruebas_pdf():
    seccion("B · Lectura de PDF")
    extraer = app_mod._extraer_texto_archivo

    # 1) PDF normal con capa de texto
    ruta = _ruta_temporal("normal.pdf", _pdf_con_texto("Buenos dias LibraryDS"))
    texto = extraer(ruta, "normal.pdf")
    comprobar("B1 · PDF normal con texto se lee correctamente",
              "Buenos dias LibraryDS" in texto, repr(texto[:60]))

    # 2) Protegido con contraseña vacía (solo restricciones): legible
    ruta = _ruta_temporal("permisos.pdf",
                          _pdf_protegido("", "solo permisos de lectura"))
    try:
        texto = extraer(ruta, "permisos.pdf")
        comprobar("B2 · PDF con solo restricciones de permisos es legible",
                  "solo permisos de lectura" in texto, repr(texto[:60]))
    except ValueError as e:
        comprobar("B2 · PDF con solo restricciones de permisos es legible",
                  False, str(e))

    # 3) Protegido con contraseña real: mensaje claro, no «corrupto»
    ruta = _ruta_temporal("secreto.pdf",
                          _pdf_protegido("clave-secreta", "contenido oculto"))
    mensaje = _espera_valorerror(ruta, "secreto.pdf")
    comprobar("B3 · PDF protegido con contraseña → mensaje específico",
              bool(mensaje) and "protegido con contraseña" in mensaje,
              repr(mensaje))

    # 4) Corrupto: mensaje que lo dice
    ruta = _ruta_temporal("corrupto.pdf", b"esto no es un pdf vallarta")
    mensaje = _espera_valorerror(ruta, "corrupto.pdf")
    comprobar("B4 · PDF corrupto → «¿está corrupto o incompleto?»",
              bool(mensaje) and "corrupto" in mensaje, repr(mensaje))

    # 5) Sin páginas
    ruta = _ruta_temporal("vacio.pdf", _pdf_vacio())
    mensaje = _espera_valorerror(ruta, "vacio.pdf")
    comprobar("B5 · PDF sin páginas → mensaje específico",
              bool(mensaje) and "no tiene páginas" in mensaje, repr(mensaje))

    # 6) Escaneado (sin capa de texto) y Stirling apagado: desde v3.0.0 NO es
    #    un error: se admite y se marca para el OCR local del navegador.
    lds_stirling.fijar_config("", False)
    ruta = _ruta_temporal("escaneado.pdf", _pdf_en_blanco())
    motivo = _espera_sin_texto(ruta, "escaneado.pdf")
    comprobar("B6 · PDF escaneado → admitido, marcado para OCR local",
              bool(motivo) and "no contiene texto extraíble" in motivo,
              repr(motivo))

    # 7) Falta pypdf (problema del entorno, no del archivo): mensaje claro
    ruta = _ruta_temporal("normal2.pdf", _pdf_con_texto("hola"))
    sys.modules["pypdf"] = None          # simula la dependencia ausente
    sys.modules["pypdfium2"] = None      # (también el motor principal)
    try:
        mensaje = _espera_valorerror(ruta, "normal2.pdf")
    finally:
        del sys.modules["pypdf"]
        del sys.modules["pypdfium2"]
    comprobar("B7 · pypdf ausente → «falta la dependencia», no culpa del archivo",
              bool(mensaje) and "pypdf" in mensaje
              and "instala" in mensaje, repr(mensaje))

    # 8) Conservación del original en subidas correctas + enlace en la respuesta
    pdf_subido = _pdf_con_texto("original conservado")
    r = _subir(CLI_ADMIN, "original_admin.pdf", pdf_subido)
    datos = r.get_json() or {}
    if datos.get("archivo"):
        SUBIDAS.append(datos["archivo"])
    comprobar("B8 · subida correcta → 200 y conserva el original en disco",
              r.status_code == 200
              and datos.get("archivo")
              and os.path.exists(os.path.join(
                  app_mod.app.config["UPLOAD_FOLDER"], datos["archivo"])),
              f"{r.status_code} {datos}")

    # 9) Subida con fallo de lectura → 400 y sin ficheros huérfanos
    antes = set(os.listdir(app_mod.app.config["UPLOAD_FOLDER"]))
    r = _subir(CLI_ADMIN, "corrupto_subida.pdf", b"basura")
    despues = set(os.listdir(app_mod.app.config["UPLOAD_FOLDER"]))
    comprobar("B9 · subida corrupta → 400 y el temporal no queda en disco",
              r.status_code == 400 and antes == despues,
              f"{r.status_code} nuevos={despues - antes}")

    # 10) Aislamiento de /archivos/<nombre>: el original solo para su dueño
    if datos.get("archivo"):
        ruta_url = "/archivos/" + datos["archivo"]
        r_admin = CLI_ADMIN.get(ruta_url)
        r_pro = CLI_PRO.get(ruta_url)
        r_free = CLI_FREE.get(ruta_url)
        comprobar("B10 · el dueño descarga su original; otros roles → 404",
                  r_admin.status_code == 200
                  and r_pro.status_code == 404
                  and r_free.status_code == 404,
                  f"admin={r_admin.status_code} pro={r_pro.status_code} "
                  f"free={r_free.status_code}")

    # 11) El original que se descarga es idéntico al subido (byte a byte)
    if datos.get("archivo"):
        comprobar("B11 · bytes del original descargados == bytes subidos",
                  r_admin.data == pdf_subido, f"{len(r_admin.data)} bytes")


# ══════════════════════════════════════════════════════════════
# C) Stirling PDF (servidor simulado local)
# ══════════════════════════════════════════════════════════════

def pruebas_stirling():
    seccion("C · Stirling PDF")
    lds_stirling.fijar_config("", False)
    _StirlingFalso.hits.clear()
    _StirlingFalso.pdf_texto = _pdf_con_texto("Texto devuelto por el OCR")

    # 1) Por defecto: ni estado activo ni una sola petición de red
    estado = lds_stirling.estado()
    comprobar("C1 · por defecto está desactivado (sin URL configurada)",
              not estado["configurado"] and not estado["activo"], str(estado))
    resultado = lds_stirling.ocr_si_disponible(
        _ruta_temporal("x.pdf", _pdf_en_blanco()))
    comprobar("C2 · desactivado: ocr_si_disponible devuelve None sin tocar red",
              resultado is None and _StirlingFalso.hits == [],
              f"hits={_StirlingFalso.hits}")

    # 2) Servidor simulado arriba y activado
    servidor = _servidor_falso(_StirlingFalso)
    url = f"http://127.0.0.1:{servidor.server_address[1]}"
    lds_stirling.fijar_config(url + "/", True)     # la barra final se limpia
    ok, detalle = lds_stirling.disponible()
    comprobar("C3 · sonda /health contra el simulador → disponible",
              ok, detalle)
    comprobar("C4 · la URL guardada no conserva barra final",
              lds_stirling.estado()["url"] == url,
              lds_stirling.estado()["url"])

    # 3) Fusión real de dos PDF a través del cliente
    salida = os.path.join(DIR_TMP, "fusionado.pdf")
    lds_stirling.fusionar_pdfs([
        _ruta_temporal("f1.pdf", _pdf_con_texto("Pagina uno")),
        _ruta_temporal("f2.pdf", _pdf_con_texto("Pagina dos"))], salida)
    with open(salida, "rb") as f:
        lector = PdfReader(io.BytesIO(f.read()))
    comprobar("C5 · fusión vía simulador → PDF válido con 2 páginas",
              len(lector.pages) == 2, f"{len(lector.pages)} páginas")

    # 4) OCR: el PDF escaneado produce texto a través del simulador
    texto = lds_stirling.ocr_a_texto(
        _ruta_temporal("scan.pdf", _pdf_en_blanco()))
    comprobar("C6 · OCR vía simulador → texto extraído localmente",
              "Texto devuelto por el OCR" in texto, repr(texto[:50]))
    comprobar("C7 · ocr_si_disponible devuelve el texto (camino de la carga)",
              "Texto devuelto por el OCR" in (lds_stirling.ocr_si_disponible(
                  _ruta_temporal("scan2.pdf", _pdf_en_blanco())) or ""))

    # 5) Un PDF normal con Stirling activo NO lo usa (cero peticiones)
    antes_hits = len(_StirlingFalso.hits)
    texto = app_mod._extraer_texto_archivo(
        _ruta_temporal("normal3.pdf", _pdf_con_texto("sin ocr necesario")),
        "normal3.pdf")
    comprobar("C8 · con texto local no se llama a Stirling (perezoso)",
              "sin ocr necesario" in texto
              and len(_StirlingFalso.hits) == antes_hits,
              f"hits nuevos={len(_StirlingFalso.hits) - antes_hits}")

    # 6) Un PDF escaneado con Stirling activo SÍ pasa por OCR (alta)
    r = _subir(CLI_ADMIN, "escaneado_ocr.pdf", _pdf_en_blanco())
    datos = r.get_json() or {}
    if datos.get("archivo"):
        SUBIDAS.append(datos["archivo"])
    texto = ""
    if r.status_code == 200:
        t = CLI_ADMIN.get(f"/api/documents/{datos['id']}/text")
        texto = (t.get_json() or {}).get("text", "")
    comprobar("C9 · carga de PDF escaneado con Stirling → texto por OCR",
              r.status_code == 200
              and "Texto devuelto por el OCR" in texto,
              f"{r.status_code} {texto[:60]!r}")

    # 7) Límite de tamaño (con dos PDF, para que la petición salga a Stirling)
    lds_stirling.fijar_config(url, True)
    limite_previo = lds_stirling.LIMITE_MB
    lds_stirling.LIMITE_MB = 0
    try:
        lds_stirling.fusionar_pdfs([_ruta_temporal("f1.pdf", _pdf_con_texto("a")),
                                   _ruta_temporal("f2.pdf", _pdf_con_texto("b"))],
                                   salida)
        comprobar("C10 · archivo que supera el límite → rechazo", False,
                  "no lanzó")
    except RuntimeError as e:
        comprobar("C10 · archivo que supera el límite → rechazo",
                  "MB" in str(e), str(e))
    finally:
        lds_stirling.LIMITE_MB = limite_previo

    # 8) URL inválida (no http/https) → nunca se usa
    ok_cfg, detalle = lds_stirling.fijar_config("file:///etc", True)
    comprobar("C11 · URL no http/https → rechazada como inválida",
              not ok_cfg and "no válida" in detalle, detalle)
    lds_stirling.fijar_config("", False)
    comprobar("C12 · URL inválida: ocr_si_disponible sigue sin lanzar",
              lds_stirling.ocr_si_disponible(
                  _ruta_temporal("y.pdf", _pdf_en_blanco())) is None)

    # 9) Servidor caído: errores claros, sin excepciones fuera de control
    servidor.shutdown()
    servidor.server_close()     # cierra el socket: rechazo inmediato
    lds_stirling.fijar_config(url, True)
    ok, detalle = lds_stirling.disponible()
    comprobar("C13 · simulador caído → «sin respuesta», no disponible",
              not ok, detalle)
    comprobar("C14 · simulador caído: ocr_si_disponible → None (sin crash)",
              lds_stirling.ocr_si_disponible(
                  _ruta_temporal("z.pdf", _pdf_en_blanco())) is None)
    try:
        lds_stirling.fusionar_pdfs([_ruta_temporal("f1.pdf", _pdf_con_texto("a")),
                                   _ruta_temporal("f2.pdf", _pdf_con_texto("b"))],
                                   salida)
        comprobar("C15 · simulador caído: fusión lanza error claro", False)
    except RuntimeError as e:
        comprobar("C15 · simulador caído: fusión lanza error claro",
                  bool(str(e)) and "Traceback" not in str(e), str(e))

    # 10) Configurado pero desactivado
    lds_stirling.fijar_config(url, False)
    ok, detalle = lds_stirling.disponible()
    comprobar("C16 · con URL pero desactivado → «desactivado en Admin»",
              not ok and "desactivado" in detalle, detalle)

    # 11) Endpoints admin: roles y operativa
    lds_stirling.fijar_config("", False)
    r = CLI_ADMIN.get("/api/admin/stirling")
    comprobar("C17 · GET /api/admin/stirling como admin → 200 con estado",
              r.status_code == 200 and r.get_json()["data"]["configurado"] is False)
    comprobar("C18 · GET /api/admin/stirling como pro → 403",
              CLI_PRO.get("/api/admin/stirling").status_code == 403)
    comprobar("C19 · GET /api/admin/stirling como free → 403",
              CLI_FREE.get("/api/admin/stirling").status_code == 403)
    r = CLI_PRO.post("/api/admin/stirling",
                     json={"url": url, "activo": True})
    comprobar("C20 · POST /api/admin/stirling como pro → 403 (no guarda)",
              r.status_code == 403
              and lds_stirling.estado()["url"] == "")

    # 12) Fusionar por endpoint (con el simulador apagado → error claro)
    r = CLI_ADMIN.post("/api/admin/stirling/fusionar", data={
        "fileInput": [(io.BytesIO(_pdf_con_texto("a")), "a.pdf"),
                      (io.BytesIO(_pdf_con_texto("b")), "b.pdf")]},
        content_type="multipart/form-data")
    comprobar("C21 · fusión con Stirling inactivo → 400 con motivo",
              r.status_code == 400
              and "no está activo" in (r.get_json() or {}).get("error", ""),
              f"{r.status_code} {r.data[:80]}")
    r = CLI_ADMIN.post("/api/admin/stirling/fusionar", data={
        "fileInput": [(io.BytesIO(_pdf_con_texto("a")), "solo.pdf")]},
        content_type="multipart/form-data")
    comprobar("C22 · fusión con un solo PDF → 400 («al menos dos»)",
              r.status_code == 400
              and "al menos dos" in (r.get_json() or {}).get("error", ""))
    r = CLI_FREE.post("/api/admin/stirling/fusionar", data={
        "fileInput": [(io.BytesIO(_pdf_con_texto("a")), "a.pdf"),
                      (io.BytesIO(_pdf_con_texto("b")), "b.pdf")]},
        content_type="multipart/form-data")
    comprobar("C23 · fusión como free → 403", r.status_code == 403)

    # 13) Estado del panel de Admin incluye Stirling
    r = CLI_ADMIN.get("/api/admin/ia")
    comprobar("C24 · /api/admin/ia informa del estado de Stirling",
              "stirling_pdf" in (r.get_json() or {}).get("proveedores", {}))

    # deja el entorno como estaba (desactivado)
    lds_stirling.fijar_config("", False)


# ══════════════════════════════════════════════════════════════
# D) RTF
# ══════════════════════════════════════════════════════════════

def pruebas_rtf():
    seccion("D · RTF")
    from app import _rtf_a_texto

    # 1) \uNNNN de Word (positivo) — antes perdido: «café» salía «caf?»
    rtf = r"{\rtf1\ansi\deff0 caf\u233? m\u225?s, euro \u8364?}"
    texto = _rtf_a_texto(rtf)
    comprobar("D1 · \\uNNNN positivo se convierte (Word con acentos y €)",
              "café" in texto and "más" in texto and "€" in texto,
              repr(texto))

    # 2) Forma negativa (\u-65303 = 233 = é en 16 bits con signo)
    texto = _rtf_a_texto(r"{\rtf1\ansi caf\u-65303?}")
    comprobar("D2 · \\uNNNN negativo (16 bits con signo) también se convierte",
              "café" in texto, repr(texto))

    # 3) Carácter de reserva \'3f en vez de ?
    texto = _rtf_a_texto(r"{\rtf1\ansi caf\u233\'3f}")
    comprobar("D3 · el carácter de reserva \'3f se descarta (RTF 1.9.1)",
              "café" in texto and "?" not in texto, repr(texto))

    # 4) ansicpg65001: \'hh consecutivos = UTF-8
    texto = _rtf_a_texto("{\\rtf1\\ansi\\ansicpg65001 caf\\'c3\\'a9 ni\\'c3\\'b1o}")
    comprobar("D4 · ansicpg65001: los \'hh se leen como UTF-8 (é, ñ)",
              "café" in texto and "niño" in texto, repr(texto))

    # 5) Compatibilidad con lo que ya funcionaba (cp1252, \par, \~)
    texto = _rtf_a_texto(
        r"{\rtf1\ansi\ansicpg1252 l\'ednea uno\par l\'ednea dos caf\'e9 m\~s}")
    comprobar("D5 · cp1252, \\par y \\~ siguen intactos",
              "línea uno" in texto and "línea dos" in texto
              and "café" in texto and "m s" in texto,
              repr(texto))

    # 6) Exportación: pares de sustitución para astrales (emoji)
    escapado = _rtf_escape("fiesta 🎉")
    cp = ord("🎉") - 0x10000
    alto = 0xD800 + (cp >> 10)
    bajo = 0xDC00 + (cp & 0x3FF)
    esperado = f"\\u{alto - 0x10000}?\\u{bajo - 0x10000}?"
    comprobar("D6 · la exportación escribe par de sustitución para emoji",
              esperado in escapado, f"{escapado!r} (esperado {esperado!r})")

    # 7) Ida y vuelta completa: exportar → importar conserva todo
    original = "Adiós señor Muñoz — café, añoranza y €5. 🎉 Fin."
    rtf_bytes = exportar_rtf(original)
    vuelta = _rtf_a_texto(rtf_bytes.decode("ascii"))
    comprobar("D7 · ida y vuelta exportar→importar sin pérdida de contenido",
              all(c in vuelta for c in ("Adiós", "Muñoz", "café", "añoranza",
                                        "€", "🎉", "Fin")),
              repr(vuelta[:120]))

    # 8) Subida de un .rtf real de Word con \uN: llega con acentos
    rtf_word = ("{\\rtf1\\ansi\\ansicpg1252\\deff0{\\fonttbl{\\f0 Arial;}}\n"
                "\\f0\\fs24 Caf\\u233? electr\\u243?nico\\par\n}")
    r = _subir(CLI_ADMIN, "word_acentos.rtf", rtf_word.encode("ascii"))
    texto = ""
    if r.status_code == 200:
        d = r.get_json()
        if d.get("archivo"):
            SUBIDAS.append(d["archivo"])
        t = CLI_ADMIN.get(f"/api/documents/{d['id']}/text")
        texto = (t.get_json() or {}).get("text", "")
    comprobar("B12/D8 · subida de RTF estilo Word → acentos conservados",
              r.status_code == 200 and "Café" in texto
              and "electrónico" in texto,
              f"{r.status_code} {texto!r}")


# ══════════════════════════════════════════════════════════════
# E) Traducción (servidor MyMemory simulado en local)
# ══════════════════════════════════════════════════════════════

class _RespuestaFake:
    def __init__(self, datos):
        self._datos = json.dumps(datos).encode("utf-8")

    def read(self):
        return self._datos

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

# ══════════════════════════════════════════════════════════════
# Comprobaciones de dependencias y arranque
# ══════════════════════════════════════════════════════════════

def pruebas_dependencias():
    seccion("Dependencias declaradas (regresión del «No module named pypdf»)")
    with open(os.path.join(RAIZ, "requirements.txt"), encoding="utf-8") as f:
        req = f.read()
    comprobar("R1 · requirements.txt declara pypdf", "pypdf" in req)
    comprobar("R2 · requirements.txt declara Flask y flask-cors",
              "Flask" in req and "flask-cors" in req)
    with open(os.path.join(RAIZ, "despliegue", "addon", "Dockerfile"),
              encoding="utf-8") as f:
        docker = f.read()
    comprobar("R3 · el Dockerfile del add-on instala pypdf", "pypdf" in docker)
    import pypdf
    comprobar("R4 · pypdf instalado en el Python real de LibraryDS",
              bool(pypdf.__version__), getattr(pypdf, "__version__", "?"))


# ──────────────────────────────────────────────────────────────

# ──────────────────────────────────────────────────────────────
# F. Rendimiento y robustez de exportación (v2.5.2)
# ──────────────────────────────────────────────────────────────

def pruebas_rendimiento():
    seccion("F · Exportación: motor PDF y límite de PNG")
    import exportadores as E
    grande = ("La casa de campo tenia un jardin enorme con manzanos.\n\n") * 2000

    # PDF: motor MÍNIMO por defecto (el que usa producción en la Raspberry)
    t0 = time.time()
    datos, mime, ext = E.exportar("pdf", grande, None, "grande")
    t_pdf = time.time() - t0
    comprobar("F1 · PDF con el motor mínimo (por defecto, como en producción)",
              datos.startswith(b"%PDF"), str(datos[:8]))
    comprobar("F2 · PDF de un texto grande en menos de 5 s",
              t_pdf < 5.0, f"{t_pdf:.1f}s")

    # PNG: recortado para no agotar la memoria
    t0 = time.time()
    datos, mime, ext = E.exportar("png", grande, None, "grande")
    t_png = time.time() - t0
    from PIL import Image
    img = Image.open(io.BytesIO(datos))
    comprobar("F3 · PNG recortado: alto razonable (no millones de píxeles)",
              img.height < 20000, f"{img.height}px")
    comprobar("F4 · PNG de un texto grande en menos de 10 s",
              t_png < 10.0, f"{t_png:.1f}s")

    # Corrección: rápidas y con contexto
    t0 = time.time()
    res = app_mod.corregir_ortografia(grande[:120000])
    t_corr = time.time() - t0
    comprobar("F5 · corrección de 120k caracteres en menos de 15 s",
              t_corr < 15.0, f"{t_corr:.1f}s")
    comprobar("F6 · la corrección sigue devolviendo avisos con contexto",
              all("contexto" in e for e in res), str(len(res)))


def limpieza():
    """Borra SOLO los ficheros de prueba subidos a backend/uploads (sus
    nombres de disco vienen de las respuestas de esta batería)."""
    carpeta = app_mod.app.config["UPLOAD_FOLDER"]
    for nombre in SUBIDAS:
        try:
            os.remove(os.path.join(carpeta, nombre))
        except OSError:
            pass


def main():
    try:
        pruebas_navegacion_admin()
        pruebas_pdf()
        pruebas_stirling()
        pruebas_rtf()
        pruebas_traduccion()
        pruebas_dependencias()
        pruebas_rendimiento()
    finally:
        seccion("Resultado")
        print(f"  Pasadas: {len(OK)}   Fallidas: {len(FALLOS)}")
        for nombre, detalle in FALLOS:
            print(f"    ✗ {nombre} — {detalle}")
        limpieza()
        lds_stirling.fijar_config("", False)
        shutil.rmtree(DIR_TMP, ignore_errors=True)
    return 1 if FALLOS else 0


if __name__ == "__main__":
    sys.exit(main())
