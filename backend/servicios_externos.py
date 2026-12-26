# -*- coding: utf-8 -*-
"""Servicios externos heredados de DetectStudio (v3.18.1).

Inventario verificado el 15/11/2026 leyendo el código de DetectStudio
(`/Users/albertruiz/DetectStudio`, solo lectura) y comprobando sus endpoints de
metadatos. **Ninguno requiere clave ni tarjeta**; todos degradan de forma
honesta: si el servicio no responde, LibraryDS sigue con su motor local.

| Servicio | Función en DetectStudio | Endpoint | Coste |
|---|---|---|---|
| Vireonix | análisis literario contextual, consultas IA, traducciones | `https://vireonix.ai/v1/chat/completions` (modelo «auto») | endpoint gratuito; `/api/limits` → 20 M tokens/h de entrada y 200 k/h de salida, ventana horaria, `temporary: false` |
| PixelSter | texto→imagen (Flux Dev) e imagen→imagen (Flux Kontext Dev) | `https://ahm7xmakki.com/api/tti` y `/api/pti` | gratuito, sin clave; **sin endpoint de límites conocido** |
| AHM7xMakki VisionChat | análisis visual de imágenes | `https://ahm7xmakki.com/api/imgchat` | gratuito, sin clave; sin endpoint de límites |
| ClipSnap | restauración fotográfica | `https://api-img.clipsnap.com/image/generate-workflow` (multipart) | gratuito, sin clave; sin endpoint de límites |

Límites y cuotas tenidos en cuenta:

- **Vireonix**: cuota horaria confirmada por su endpoint de límites
  (`GET /api/limits`, sin enviar contenido). DetectStudio lo usaba como
  *fallback* cuando Groq agotaba sus **5 peticiones por análisis** o devolvía
  HTTP 429: aquí se replica exactamente ese patrón.
- **PixelSter / AHM7xMakki / ClipSnap**: no publican límites. Por eso **no se
  usan por defecto**: el motor por omisión sigue siendo el local/gratuito ya
  integrado (Pollinations para imágenes, PIL para mejora, NVIDIA para visión).
  Activable uno a uno desde `config_ia.json` (0600).
- **Peticiones por bloques**: los textos largos se reparten en trozos acotados
  (`_MAX_CARACTERES_BLOQUE`) y cada bloque es una petición independiente, para
  no acercarse a los límites de entrada de los servicios.
- Ninguna credencial se guarda en el código ni se muestra en informes.
"""

import json
import urllib.error
import urllib.request

_TIMEOUT = 120
_UA_NAVEGADOR = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/605.1.15 (KHTML, like Gecko) "
    "Version/17.0 Safari/605.1.15"
)

# Tope por bloque de texto (límite de entrada prudente, medido en uso real).
_MAX_CARACTERES_BLOQUE = 6000

# ── Vireonix ────────────────────────────────────────────────────────────────
VIREONIX_URL = "https://vireonix.ai/v1/chat/completions"
VIREONIX_MODELO = "auto"
VIREONIX_LIMITES_URL = "https://vireonix.ai/api/limits"

# ── PixelSter (mismo host que VisionChat) ───────────────────────────────────
# v3.20.6 · PixelSter se mudó: AHM7xMakki responde ahora «We have moved to
# FreeAPI — freeapi.pro» y rechaza los POST con HTTP 405 (medido el 18/11/2026:
# texto→imagen e imagen→imagen devolvían siempre «no disponible»). Los mismos
# endpoints en freeapi.pro funcionan y son gratuitos.
#   IMPORTANTE: la respuesta ya NO son los bytes de la imagen, sino
#   {"success": true, "imageUrl": "https://access.vheer.com/..."}: hay que
#   descargar la URL. `_pixelster_bytes()` lo resuelve y sigue aceptando una
#   respuesta de bytes por compatibilidad.
PIXELSTER_TTI = "https://freeapi.pro/api/tti"
PIXELSTER_PTI = "https://freeapi.pro/api/pti"
PIXELSTER_IMAGEN_HOST = "access.vheer.com"
PIXELSTER_MODELO_TTI = "Flux Dev"
PIXELSTER_MODELO_PTI = "Flux Kontext Dev"

# ── AHM7xMakki VisionChat ───────────────────────────────────────────────────
# Medido el 18/11/2026: /api/imgchat en freeapi.pro responde 502/504 incluso
# con el payload correcto ({userPrompt, image|url}). La visión externa está
# caída: el análisis pictórico usa el motor NVIDIA y degrada con aviso honesto.
AHM7X_IMGCHAT = "https://freeapi.pro/api/imgchat"

# ── ClipSnap ────────────────────────────────────────────────────────────────
CLIPSNAP_URL = "https://api-img.clipsnap.com/image/generate-workflow"
CLIPSNAP_WORKFLOW = "photo_restoration_default"
CLIPSNAP_PROMPT = (
    "Restore this old photo into a professional DSLR-quality portrait while "
    "preserving its original appearance. Repair scratches, dust, fading and "
    "noise while keeping the subject's exact features, expression and identity. "
    "Enhance sharpness and tonal range without adding artificial detail."
)
CLIPSNAP_PROMPT_COLOR = (
    "Colorize this already-restored black and white photograph. Add natural, "
    "realistic 1960s colors only — soft skin tones, cream cardigans, a light skirt "
    "with fine lines, white socks, brown sandals, warm sunlit wall. CRITICAL: this is "
    "a family portrait; keep every facial feature, expression and proportion EXACTLY "
    "as in the source image. Apply color without altering lines, shapes or identity — "
    "like a hand-tinted photograph, not a repaint."
)


def _config():
    import auth as lds_auth

    c = lds_auth._leer_json("config_ia.json", {}) or {}
    return c if isinstance(c, dict) else {}


def _activo(clave):
    """Un servicio heredado solo se usa si el administrador lo activa."""
    return bool(_config().get(clave, False))


def disponible_vireonix():
    """¿Está activado Vireonix? (por defecto NO: Groq es el proveedor)."""
    return _activo("vireonix_activo")


def disponible_pixelster():
    return _activo("pixelster_activo")


def disponible_ahm7x():
    return _activo("ahm7x_activo")


def disponible_clipsnap():
    return _activo("clipsnap_activo")


# ── comprobaciones sin consumo ──────────────────────────────────────────────
def estado_vireonix(timeout=10):
    """Lee el endpoint de límites de Vireonix (sin enviar contenido).

    Devuelve (ok, detalle) con la cuota restante. No consume tokens de chat.
    """
    req = urllib.request.Request(
        VIREONIX_LIMITES_URL,
        headers={"Accept": "application/json", "User-Agent": "LibraryDS/1.0"},
        method="GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            d = json.loads(r.read().decode("utf-8"))
        restante = d.get("remaining", {})
        return True, (
            "cuota restante %s%% (reinicio %s)"
            % (restante.get("overall", "?"), restante.get("resets_at", "?"))
        )
    except Exception as e:
        return False, "no se pudo comprobar: %s" % str(e)[:80]


# ── llamadas ────────────────────────────────────────────────────────────────
def vireonix_chat(mensajes, max_tokens=900):
    """Una petición a Vireonix. Devuelve el texto o None (nunca lanza)."""
    cuerpo = json.dumps(
        {
            "model": VIREONIX_MODELO,
            "messages": mensajes,
            "temperature": 0.1,
            "max_tokens": max_tokens,
        },
        ensure_ascii=False,
    ).encode()
    req = urllib.request.Request(
        VIREONIX_URL,
        data=cuerpo,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": _UA_NAVEGADOR,
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=_TIMEOUT) as r:
            d = json.loads(r.read().decode("utf-8"))
        el = d.get("choices") or []
        return ((el[0].get("message") or {}).get("content") or None) or None
    except urllib.error.HTTPError:
        return None  # 429/402/5xx: degradación honesta
    except Exception:
        return None


def _pixelster_bytes(url, datos):
    """Bytes de imagen a partir de la respuesta de FreeAPI.

    FreeAPI responde `{"success": true, "imageUrl": "..."}`: la imagen vive en
    otro host y hay que ir a buscarla. Si la respuesta YA son bytes (versión
    antigua del servicio), se devuelven tal cual.
    """
    if not datos:
        return None, "respuesta vacía"
    if datos[:1] == b"{" or datos[:1] == b"[":
        try:
            info = json.loads(datos.decode("utf-8", "replace"))
        except Exception:
            return None, "respuesta JSON ilegible"
        if not info.get("success") and not info.get("imageUrl"):
            return None, (
                info.get("message")
                or info.get("error")
                or "el servicio no devolvió imagen"
            )
        enlace = info.get("imageUrl")
        if not enlace:
            return None, "la respuesta no trae imageUrl"
        try:
            req = urllib.request.Request(
                enlace, headers={"User-Agent": "Mozilla/5.0 (LibraryDS)"}
            )
            with urllib.request.urlopen(req, timeout=_TIMEOUT) as r:
                contenido = r.read()
        except Exception as e:
            return None, "imagen no descargable: %s" % str(e)[:70]
        if not contenido or len(contenido) < 3000:
            return None, "la imagen descargada está vacía"
        return contenido, "imagen recibida (%s)" % (info.get("code") or "freeapi")
    if len(datos) < 3000:
        return None, "respuesta demasiado corta"
    return datos, "imagen recibida"


def pixelster_texto_a_imagen(prompt, ratio="16:9"):
    """Texto→imagen (Flux Dev). Devuelve (bytes_imagen, detalle) o (None, motivo)."""
    cuerpo = json.dumps(
        {"prompt": prompt[:_MAX_CARACTERES_BLOQUE], "ratio": ratio}, ensure_ascii=False
    ).encode()
    req = urllib.request.Request(
        PIXELSTER_TTI,
        data=cuerpo,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "Mozilla/5.0 (LibraryDS)",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=_TIMEOUT) as r:
            datos = r.read()
    except Exception as e:
        return None, "PixelSter no disponible: %s" % str(e)[:80]
    return _pixelster_bytes(PIXELSTER_TTI, datos)


def pixelster_imagen_a_imagen(prompt, imagen_b64, ratio="auto"):
    """Imagen→imagen (Flux Kontext Dev). Mismo contrato que texto_a_imagen.

    El payload de FreeAPI pide `imageBase64` (medido: con cualquier otro
    nombre responde 400 «'imageBase64' is required»).
    """
    if "," in imagen_b64:
        imagen_b64 = imagen_b64.split(",", 1)[1]
    cuerpo = json.dumps(
        {
            "prompt": prompt[:_MAX_CARACTERES_BLOQUE],
            "ratio": ratio,
            "imageBase64": imagen_b64,
        },
        ensure_ascii=False,
    ).encode()
    req = urllib.request.Request(
        PIXELSTER_PTI,
        data=cuerpo,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "Mozilla/5.0 (LibraryDS)",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=_TIMEOUT) as r:
            datos = r.read()
    except Exception as e:
        return None, "PixelSter no disponible: %s" % str(e)[:80]
    return _pixelster_bytes(PIXELSTER_PTI, datos)


PROMPT_VISION = (
    "Analiza la imagen con enfoque de análisis visual. Responde en el idioma "
    "del usuario y di SOLO lo que se ve, sin inventar datos. Si no puedes "
    "identificar algo con seguridad, indícalo."
)


def ahm7x_vision(imagen_b64, prompt=None):
    """Análisis visual de una imagen (VisionChat). Devuelve texto o None.

    v3.20.6 · FreeAPI responde `{"success": true, "response": "..."}`: se
    devuelve solo el texto de la respuesta, porque el JSON completo se le
    mostraba al usuario como si fuera el análisis. Medido el 18/11/2026:
    funcionó, pero con 502/504 intermitentes (el servicio está caído a
    ratos); en esos casos se devuelve None y quien llama degrada con aviso.
    """
    if "," in imagen_b64:
        imagen_b64 = imagen_b64.split(",", 1)[1]
    cuerpo = json.dumps(
        {
            "userPrompt": prompt or PROMPT_VISION,
            "image": "data:image/png;base64," + imagen_b64,
        },
        ensure_ascii=False,
    ).encode()
    req = urllib.request.Request(
        AHM7X_IMGCHAT,
        data=cuerpo,
        method="POST",
        headers={"Content-Type": "application/json", "User-Agent": _UA_NAVEGADOR},
    )
    try:
        with urllib.request.urlopen(req, timeout=_TIMEOUT) as r:
            bruto = r.read().decode("utf-8", errors="replace")
    except Exception:
        return None
    if not bruto or not bruto.strip():
        return None
    texto = bruto.strip()
    if texto[:1] in "{[":
        try:
            info = json.loads(texto)
        except Exception:
            return texto
        # Un fallo declarado por el servicio NO es un análisis: si se
        # devolviera su mensaje, el usuario leería «servicio caído» como si
        # fuera la descripción de la imagen.
        if info.get("success") is False:
            return None
        respuesta = info.get("response") or info.get("message") or ""
        return respuesta.strip() or None
    return texto


def clipsnap_restaurar(imagen_bytes, nombre="imagen.png", modelo=None, prompt=None):
    """Restauración fotográfica (multipart, como en DetectStudio).

    Devuelve (bytes_imagen, detalle) o (None, motivo). Preservado íntegro:
    mismo endpoint, mismos campos (`image`, `prompt`, `workflow_key`, `model`).
    """
    cfg = _config()
    modelo = modelo or cfg.get("clipsnap_model", "") or "auto"
    boundary = "----LibraryDSClipSnapBoundary"

    def campo(n, v):
        return (
            f'--{boundary}\r\nContent-Disposition: form-data; name="{n}"\r\n\r\n{v}\r\n'
        ).encode("utf-8")

    partes = [
        campo("prompt", prompt or CLIPSNAP_PROMPT),
        campo("workflow_key", CLIPSNAP_WORKFLOW),
        campo("model", modelo),
        (
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="image"; '
            f'filename="{nombre}"\r\n'
            f"Content-Type: image/png\r\n\r\n"
        ).encode("utf-8")
        + imagen_bytes
        + b"\r\n",
        f"--{boundary}--\r\n".encode("utf-8"),
    ]
    req = urllib.request.Request(
        CLIPSNAP_URL,
        data=b"".join(partes),
        method="POST",
        headers={
            "Accept": "*/*",
            "Content-Type": f"multipart/form-data; boundary={boundary}",
            "Origin": "https://www.clipsnap.com",
            "Referer": "https://www.clipsnap.com/",
            "User-Agent": _UA_NAVEGADOR,
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=_TIMEOUT) as r:
            datos = r.read()
        # v3.26.4 · ClipSnap ya no devuelve la imagen: devuelve un JSON con la
        # URL del resultado (medido dic 2026: {"url": "..."} , 99 bytes). Hay
        # que descargarla. Si el servicio volviera a servir bytes directos, el
        # flujo antiguo sigue funcionando (len > 3000).
        if datos and len(datos) > 3000:
            return datos, "imagen recibida"
        _url = None
        try:
            _url = (json.loads(datos.decode("utf-8", "replace")) or {}).get("url")
        except Exception:
            _url = None
        if _url:
            r2 = urllib.request.Request(_url, headers={"User-Agent": _UA_NAVEGADOR})
            with urllib.request.urlopen(r2, timeout=_TIMEOUT) as r2_resp:
                _img = r2_resp.read()
            if _img and len(_img) > 3000:
                return _img, "imagen recibida (descargada del resultado)"
        return None, "respuesta vacía o sin imagen descargable"
    except Exception as e:
        return None, "ClipSnap no disponible: %s" % str(e)[:80]


def estado():
    """Resumen para el panel de administración (sin secretos)."""
    ok_v, detalle_v = estado_vireonix()
    return {
        "vireonix": {
            "activo": disponible_vireonix(),
            "cuota_verificada": ok_v,
            "detalle": detalle_v,
        },
        "pixelster": {"activo": disponible_pixelster()},
        "ahm7x": {"activo": disponible_ahm7x()},
        "clipsnap": {
            "activo": disponible_clipsnap(),
            "modelo": _config().get("clipsnap_model", ""),
        },
    }
