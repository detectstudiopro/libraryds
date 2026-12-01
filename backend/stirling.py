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

Contrato de API usado (compatible con versiones recientes y antiguas):
- Salud:      GET  {base}/health  (si 404, GET {base}/api/v1/info)
- Fusionar:   POST {base}/api/v1/merge   campo «fileInput» (fallback /api/merge)
- OCR:        POST {base}/api/v1/ocr     campo «fileInput» (fallback /api/ocr)
              → devuelve un PDF con capa de texto; aquí se extrae el texto
              con pypdf (local) para no depender de más parseos.
"""

import os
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
    """Guarda URL y interruptor (solo el admin, vía endpoint /api/admin/*)."""
    url = str(url or "").strip().rstrip("/")
    cfg = lds_auth._leer_json("config_ia.json", {})
    if url:
        cfg[_CONFIG_URL] = url
    else:
        cfg.pop(_CONFIG_URL, None)
        activo = False
    cfg[_CONFIG_ACTIVO] = bool(activo)
    lds_auth._guardar_json("config_ia.json", cfg, modo=0o600)


def estado():
    """Estado para el panel de Admin. Nunca expone nada más que la URL."""
    url, activo = _config()
    return {"configurado": bool(url), "activo": activo, "url": url}


def _url_base_valida(url):
    """Solo http/https: una URL maliciosa (file://, etc.) se rechaza."""
    return url.startswith("http://") or url.startswith("https://")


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
    for ruta in ("/health", "/api/v1/info"):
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

    `operacion` es «merge» u «ocr». Prueba la ruta versionada
    (/api/v1/…) y, si responde 404, la antigua (/…): compatible con
    versiones antiguas de Stirling. Solo se envía el archivo indicado.
    """
    url, activo = _config()
    if not activo or not _url_base_valida(url):
        raise RuntimeError("Stirling PDF no está disponible")
    tamano = os.path.getsize(ruta)
    if tamano > LIMITE_MB * 1024 * 1024:
        raise RuntimeError(f"Archivo mayor de {LIMITE_MB} MB: no se envía")
    nombre = os.path.basename(ruta)
    with open(ruta, "rb") as f:
        datos = f.read()
    # Cuerpo multipart a mano (stdlib): campo «fileInput» es el que usa
    # Stirling para todos los endpoints de archivo.
    limite = "----LibraryDS" + os.urandom(8).hex()
    cuerpo = bytearray()
    cuerpo += f"--{limite}\r\n".encode()
    cuerpo += (f'Content-Disposition: form-data; name="fileInput"; '
               f'filename="{nombre}"\r\n').encode()
    cuerpo += b"Content-Type: application/pdf\r\n\r\n"
    cuerpo += datos + b"\r\n"
    cuerpo += f"--{limite}--\r\n".encode()
    ultimo_error = None
    for base in (url + "/api/v1/" + operacion, url + "/" + operacion):
        req = urllib.request.Request(
            base, data=bytes(cuerpo), method="POST",
            headers={"Content-Type": f"multipart/form-data; boundary={limite}",
                     "User-Agent": "LibraryDS"})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                if 200 <= resp.status < 300:
                    return resp.read()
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
        nombre = os.path.basename(ruta)
        cuerpo += f"--{limite}\r\n".encode()
        cuerpo += (f'Content-Disposition: form-data; name="fileInput"; '
                   f'filename="{nombre}"\r\n').encode()
        cuerpo += b"Content-Type: application/pdf\r\n\r\n"
        cuerpo += datos + b"\r\n"
    cuerpo += f"--{limite}--\r\n".encode()
    ultimo_error = None
    for base in (url + "/api/v1/merge", url + "/merge"):
        req = urllib.request.Request(
            base, data=bytes(cuerpo), method="POST",
            headers={"Content-Type": f"multipart/form-data; boundary={limite}",
                     "User-Agent": "LibraryDS"})
        try:
            with urllib.request.urlopen(req, timeout=_TIMEOUT_OPERACION) as resp:
                if 200 <= resp.status < 300:
                    with open(salida, "wb") as f:
                        f.write(resp.read())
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
