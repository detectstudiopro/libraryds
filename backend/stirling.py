"""Stirling PDF — cliente OPCIONAL (fase C, v2.4.0).

Stirling PDF (https://stirlingpdf.com) es un servicio autoalojado —normalmente
un contenedor Docker en la propia red— para operaciones con PDF: fusión,
división, OCR, compresión, conversión… LibraryDS lo usa como COMPLEMENTO:

- Desactivado por defecto: si el admin no configura la URL, NO se realiza
  ninguna petición de red y todo sigue funcionando como antes (pypdf local).
- Solo se envía el archivo de la operación que el usuario pidió explícitamente
  (nunca documentos de otros usuarios ni datos agregados).
- Timeouts cortos y límite de tamaño: un Stirling caído o lento no puede
  colgar la carga de un documento.
- Al habilitarlo, el admin acepta que ese archivo salga de LibraryDS hacia la
  URL configurada (se le avisa en el panel de Admin).

Lo que falta para producción (decisión de infraestructura, NO implementable
aquí): desplegar Stirling PDF (p. ej. add-on/contenedor en la Pi), decidir su
URL interna y si lleva clave de seguridad. Este módulo está preparado para
cualquiera de esos escenarios sin tocar su código.

Contrato de API usado (verificado contra Stirling-PDF actual 2026-12-23;
los endpoints /api/v1/merge, /api/v1/ocr y /health NO existen allí):
- Salud:      GET  {base}/api/v1/info/status (fallback /health, /api/v1/info)
- Fusionar:   POST {base}/api/v1/general/merge-pdfs  campo «fileInput»
- OCR:        POST {base}/api/v1/misc/ocr-pdf  campos fileInput, languages,
              ocrType=force-ocr
              → devuelve un PDF con capa de texto; aquí se extrae el texto
              con pypdf (local) para no depender de más parseos.
"""

import os
import re
import shutil
import tempfile
import urllib.error
import urllib.request

# Límites: el propio Flask acepta hasta 48 MB por subida; no se envía nada
# mayor a Stirling para no saturarlo ni colgar la petición.
LIMITE_MB = 48
_TIMEOUT_CONEXION = 5      # segundos para la sonda de disponibilidad
_TIMEOUT_OPERACION = 60    # segundos para fusión/OCR (PDF grandes)

import auth as lds_auth   # noqa: E402  (ruta backend/)

_CONFIG_URL = "stirling_url"
_CONFIG_ACTIVO = "stirling_activo"


def _config():
    """Configuración persistida en config_ia.json (fichero 0600)."""
    cfg = lds_auth._leer_json("config_ia.json", {})
    url = str(cfg.get(_CONFIG_URL) or "").strip()
    activo = bool(cfg.get(_CONFIG_ACTIVO, False)) and bool(url)
    return url, activo


def fijar_config(url, activo):
    """Guarda URL y interruptor (solo el admin, vía endpoint /api/admin/*).

    Devuelve (ok, motivo): una URL que no sea http/https con host se
    rechaza al guardar, no se descubre al usarla (auditoria 2026-12-23)."""
    url = str(url or "").strip().rstrip("/")
    if url and not _url_base_valida(url):
        return False, "URL no válida (solo http:// o https:// con host)"
    cfg = lds_auth._leer_json("config_ia.json", {})
    if url:
        cfg[_CONFIG_URL] = url
    else:
        cfg.pop(_CONFIG_URL, None)
        activo = False
    cfg[_CONFIG_ACTIVO] = bool(activo)
    lds_auth._guardar_json("config_ia.json", cfg, modo=0o600)
    return True, None


def estado():
    """Estado para el panel de Admin. Nunca expone nada más que la URL."""
    url, activo = _config()
    return {"configurado": bool(url), "activo": activo, "url": url}


def _url_base_valida(url):
    """Solo http/https con host y sin credenciales en la URL."""
    import urllib.parse
    try:
        u = urllib.parse.urlparse(str(url or ""))
    except Exception:
        return False
    return (u.scheme in ("http", "https") and bool(u.hostname)
            and not u.username and not u.password)


def _nombre_seguro(ruta):
    nombre=os.path.basename(str(ruta or 'documento.pdf'))
    nombre=re.sub(r'[^A-Za-z0-9._-]+','_',nombre).strip('._') or 'documento.pdf'
    if not nombre.lower().endswith('.pdf'):
        nombre += '.pdf'
    return nombre[:120]

def _leer_respuesta_pdf(resp):
    limite=(LIMITE_MB+16)*1024*1024
    datos=resp.read(limite+1)
    if len(datos)>limite:
        raise RuntimeError('Respuesta de Stirling demasiado grande')
    if not datos.startswith(b'%PDF'):
        raise RuntimeError('Stirling no devolvió un PDF válido')
    return datos

def disponible(timeout=_TIMEOUT_CONEXION):
    """Sonda de disponibilidad. Devuelve (bool, detalle).

    Nunca lanza: se usa también para mostrar el estado en Admin sin romper la
    interfaz si Stirling está caído.
    """
    url, activo = _config()
    if not url:
        return False, "sin configurar (desactivado)"
    if not activo:
        return False, "configurado pero desactivado en Admin"
    if not _url_base_valida(url):
        return False, "URL inválida (solo http:// o https://)"
    for ruta in ("/api/v1/info/status", "/health", "/api/v1/info"):
        try:
            req = urllib.request.Request(url + ruta, method="GET",
                                         headers={"User-Agent": "LibraryDS"})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                if 200 <= resp.status < 300:
                    return True, f"disponible ({url}{ruta})"
        except Exception:
            continue
    return False, f"sin respuesta en {url} (¿caído o red inaccesible?)"


def _enviar_archivo(operacion, ruta, timeout=_TIMEOUT_OPERACION):
    """POST multipart de UN archivo a Stirling. Devuelve los bytes o lanza.

    `operacion` es «merge» u «ocr». Endpoint actual primero; fallback
    antiguo solo ante 404. Solo se envía el archivo indicado.
    """
    url, activo = _config()
    if not activo or not _url_base_valida(url):
        raise RuntimeError("Stirling PDF no está disponible")
    tamano = os.path.getsize(ruta)
    if tamano > LIMITE_MB * 1024 * 1024:
        raise RuntimeError(f"Archivo mayor de {LIMITE_MB} MB: no se envía")
    nombre = _nombre_seguro(ruta)
    with open(ruta, "rb") as f:
        datos = f.read()
    limite = "----LibraryDS" + os.urandom(8).hex()
    cuerpo = bytearray()
    cuerpo += f"--{limite}\r\n".encode()
    cuerpo += (f'Content-Disposition: form-data; name="fileInput"; '
               f'filename="{nombre}"\r\n').encode()
    cuerpo += b"Content-Type: application/pdf\r\n\r\n"
    cuerpo += datos + b"\r\n"
    if operacion == "ocr":
        for campo, valor in (("languages", "cat+spa+eng"), ("ocrType", "force-ocr")):
            cuerpo += f"--{limite}\r\n".encode()
            cuerpo += f'Content-Disposition: form-data; name="{campo}"\r\n\r\n{valor}\r\n'.encode()
    cuerpo += f"--{limite}--\r\n".encode()
    rutas = {
        "merge": ("/api/v1/general/merge-pdfs", "/api/v1/merge", "/merge"),
        "ocr": ("/api/v1/misc/ocr-pdf", "/api/v1/ocr", "/ocr"),
    }.get(operacion, ("/api/v1/" + operacion,))
    ultimo_error = None
    for ruta_api in rutas:
        base = url + ruta_api
        req = urllib.request.Request(
            base, data=bytes(cuerpo), method="POST",
            headers={"Content-Type": f"multipart/form-data; boundary={limite}",
                     "User-Agent": "LibraryDS"})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                if 200 <= resp.status < 300:
                    return _leer_respuesta_pdf(resp)
                ultimo_error = f"HTTP {resp.status} en {base}"
        except urllib.error.HTTPError as e:
            if e.code == 404:
                ultimo_error = f"404 en {base}"
                continue   # probar la ruta antigua
            ultimo_error = f"HTTP {e.code} en {base}"
            break
        except Exception as e:
            ultimo_error = f"{base}: {e}"
            break
    raise RuntimeError(ultimo_error or "sin respuesta de Stirling")


def fusionar_pdfs(rutas, salida):
    """Fusiona varios PDF en `salida`. Devuelve la ruta escrita.

    Solo recibe rutas que el llamante ya verificó como propias (el endpoint
    comprueba la identidad antes de llamar aquí).
    """
    if not rutas:
        raise RuntimeError("No hay PDF que fusionar")
    if len(rutas) == 1:
        shutil.copyfile(rutas[0], salida)
        return salida
    # Stirling fusiona varios archivos en UNA llamada: se construye el
    # multipart con todos los campos «fileInput».
    url, activo = _config()
    if not activo or not _url_base_valida(url):
        raise RuntimeError("Stirling PDF no está disponible")
    limite = "----LibraryDS" + os.urandom(8).hex()
    cuerpo = bytearray()
    total = 0
    for ruta in rutas:
        total += os.path.getsize(ruta)
        if total > LIMITE_MB * 1024 * 1024:
            raise RuntimeError(f"Los PDF superan {LIMITE_MB} MB en total")
        with open(ruta, "rb") as f:
            datos = f.read()
        nombre = _nombre_seguro(ruta)
        cuerpo += f"--{limite}\r\n".encode()
        cuerpo += (f'Content-Disposition: form-data; name="fileInput"; '
                   f'filename="{nombre}"\r\n').encode()
        cuerpo += b"Content-Type: application/pdf\r\n\r\n"
        cuerpo += datos + b"\r\n"
    cuerpo += f"--{limite}--\r\n".encode()
    ultimo_error = None
    for base in (url + "/api/v1/general/merge-pdfs", url + "/api/v1/merge", url + "/merge"):
        req = urllib.request.Request(
            base, data=bytes(cuerpo), method="POST",
            headers={"Content-Type": f"multipart/form-data; boundary={limite}",
                     "User-Agent": "LibraryDS"})
        try:
            with urllib.request.urlopen(req, timeout=_TIMEOUT_OPERACION) as resp:
                if 200 <= resp.status < 300:
                    datos = _leer_respuesta_pdf(resp)
                    with open(salida, "wb") as f:
                        f.write(datos)
                    return salida
                ultimo_error = f"HTTP {resp.status}"
        except urllib.error.HTTPError as e:
            if e.code == 404:
                continue
            ultimo_error = f"HTTP {e.code}"
            break
        except Exception as e:
            ultimo_error = str(e)
            break
    raise RuntimeError(ultimo_error or "sin respuesta de Stirling")


def ocr_a_texto(ruta):
    """OCR de un PDF escaneado → texto. Devuelve str o lanza.

    Stirling devuelve un PDF con capa de texto; el texto se extrae aquí con
    pypdf (local) para no añadir dependencias de parseo al cliente.
    """
    from pypdf import PdfReader
    pdf_ocr = _enviar_archivo("ocr", ruta)
    temporal = tempfile.NamedTemporaryFile(suffix=".pdf", delete=False)
    try:
        temporal.write(pdf_ocr)
        temporal.close()
        lector = PdfReader(temporal.name)
        return "\n".join((p.extract_text() or "") for p in lector.pages)
    finally:
        try:
            os.unlink(temporal.name)
        except OSError:
            pass


def ocr_si_disponible(ruta):
    """Respaldable para la carga de PDF: texto OCR o None. NUNCA lanza.

    Se invoca cuando un PDF no tiene capa de texto. Si Stirling no está
    configurado, está caído o el OCR no produce texto, devuelve None y la
    carga muestra su mensaje claro (sin Stirling, sin milagros).
    """
    try:
        url, activo = _config()
        if not activo or not _url_base_valida(url):
            return None
        texto = ocr_a_texto(ruta)
        return texto if texto and texto.strip() else None
    except Exception:
        return None


def resumen_para_informe():
    """Texto breve para los informes (estado honesto de la integración)."""
    url, activo = _config()
    if not url:
        return ("Stirling PDF: no configurado. La lectura y el análisis de "
                "PDF funcionan con pypdf local.")
    ok, detalle = disponible()
    return f"Stirling PDF: {detalle}." if ok else f"Stirling PDF: {detalle}."
