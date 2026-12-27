# LibraryDS - Backend Flask v1.6 (v1.5 + PWA, iconos, versión y refuerzos)
# 7 paneles: Documento, Editorial, Literario, Corrección, Traducciones, IA, Consultas IA
# v1.6: PWA (manifest + iconos propios), límite de subida, cookie Secure
#       sobre TLS, versión desde version.txt. v1.5: autenticación por cookie
#       `lds_sesion`, roles free/pro/admin (almacenes PROPIOS en auth.py,
#       nada compartido con SkateDS), /api/admin/* solo administrador,
#       clave Groq gestionada por el admin (fichero 0600).
# Local-first: análisis real sin dependencias externas.
# Opcional: GROQ_API_KEY (LLM real), LanguageTool (si se detecta servidor local),
# pyspellchecker (sugerencias ortográficas), tesseract (OCR de imágenes).

from flask import Flask, request, jsonify, redirect, Response
from werkzeug.exceptions import RequestEntityTooLarge
from flask_cors import CORS
import os
import re
import sys
import io
import json
import math
import threading
import time
import random
import urllib.request
import urllib.parse
import subprocess
import shutil
import ssl
import zipfile
import uuid
from collections import Counter

# Autenticación/roles de LibraryDS (módulo propio; almacenes independientes).
import auth as lds_auth

# Capa lingüística común (v2.5.15): un solo detector de idioma para todas las
# funciones (corrección, lectura, traducción, análisis, resumen del documento).
import idiomas
import i18n as lds_i18n
import editorial_analisis

# Motor de traducción contextual (v3.15.0): capas de idioma, idiomática,
# expresiones explicadas y comprobaciones de integridad.
import traductor
import motor_clasicos

# Envío de correos (v3.20.9): plantillas, bajas reversibles y CCO. Todo el
# correo de LibraryDS vive aquí (`_smtp_config`/`_enviar_correo` venían de
# este fichero; se trasladaron sin cambiar su comportamiento).
import correo_envio
from correo_envio import _smtp_config, _enviar_correo

# Heurística «¿el prompt ya está en inglés?» (v3.20.23), compartida con
# `traductor` sin que ninguno de los dos importe al otro (módulo hoja).
import prompt_idioma

# Motor de Análisis Literario (v3.11.0): motor determinista con evidencia +
# capa IA de contraste. Se apoya en editorial_analisis para los capítulos.
import literario_analisis

# Stirling PDF (opcional, desactivado por defecto): fusión/OCR remotos cuando
# el admin configura la URL. Ver backend/stirling.py.
import stirling as lds_stirling

# Motores lingüísticos de la pestaña Corrección (v3.2.0): léxico con
# frecuencias + reglas de ortografía, tildes, gramática, puntuación y
# repeticiones. Ver backend/correccion.py.
try:
    import correccion as lds_correccion
except Exception:  # pragma: sin cubrir
    lds_correccion = None

# Segunda opinión con IA (Vireonix sin clave / Groq), opcional y DESACTIVADA por
# defecto: la activa el administrador. Ver backend/correccion_ia.py.
try:
    import correccion_ia as lds_correccion_ia
except Exception:  # pragma: sin cobertura
    lds_correccion_ia = None

# OCR local del servidor (v3.1.0): RapidOCR + pypdfium2, instalable con pip y
# sin ninguna llamada de red. Si falta una dependencia, el módulo se importa
# igual y degrada por su cuenta (nunca lanza): la aplicación arranca siempre.
# Ver backend/ocr_local.py.
try:
    import ocr_local as lds_ocr_local
except Exception:  # pragma: sin cubrir - falta una rueda
    lds_ocr_local = None

# Motor OCR universal multimotor (v3.9.0): Tesseract + RapidOCR + NVIDIA Step 5
# Preview (visión) + OpenCV, con orquestación, fusión, reconstrucción espacial,
# idioma por región, progreso real y reanudación. Ver backend/ocr_orquestador.py.
# Si falta una dependencia, degrada por su cuenta (nunca lanza al importar).
try:
    import ocr_orquestador as lds_orq
except Exception:  # pragma: sin cubrir - falta una rueda
    lds_orq = None

# Acceso con Google/Apple (OpenID Connect validado en el servidor).
import oauth_externo as lds_oauth

# Escritor: espacio de trabajo para escritores, INTEGRADO en LibraryDS
# (misma autenticación, mismos almacenes, ninguna aplicación aparte).
import escritor as lds_esc

# El Python de python.org en macOS no incluye certificados raíz:
# usamos certifi si está disponible, o el bundle del sistema.
# (Fase C: los dos «except» consecutivos anteriores dejaban el último fallback
# como código muerto; ahora cada opción se intenta por orden, de verdad.)
try:
    import certifi

    _SSL_CTX = ssl.create_default_context(cafile=certifi.where())
except Exception:
    try:
        _SSL_CTX = ssl.create_default_context(cafile="/etc/ssl/cert.pem")
    except Exception:
        _SSL_CTX = ssl.create_default_context()

FRONTEND_DIR = os.environ.get("LDS_FRONTEND") or os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "frontend"
)
app = Flask(__name__, static_folder=FRONTEND_DIR, static_url_path="")

# ── Proxy inverso (OuiHeberg termina TLS y reenvía en HTTP) ───────────────
# Sin esto Flask ve «http://» y construye URLs públicas con el esquema
# equivocado: medido en producción, el callback de Google se enviaba como
# http://… y Google lo rechazaba por redirect_uri_mismatch. ProxyFix hace que
# request.scheme/host/url_root respeten X-Forwarded-Proto y X-Forwarded-Host.
try:
    from werkzeug.middleware.proxy_fix import ProxyFix

    app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1, x_prefix=1)
except Exception:  # pragma: no cover
    pass


def _base_publica():
    """URL pública base (sin barra final) para enlaces y callbacks OAuth.

    Orden de autoridad:
      1. `LDS_URL_PUBLICA` si el administrador la define (verdad explícita);
      2. cabeceras del proxy (`X-Forwarded-Proto` / `X-Forwarded-Host`);
      3. el host de la petición, FORZANDO https salvo que sea local
         (una app pública nunca debe enviar http a un proveedor OAuth).
    """
    cfg = os.environ.get("LDS_URL_PUBLICA", "").strip().rstrip("/")
    if cfg:
        return cfg
    esquema = (
        request.headers.get("X-Forwarded-Proto", "").split(",")[0].strip()
        or request.scheme
        or "http"
    )
    huesped = (
        request.headers.get("X-Forwarded-Host", "").split(",")[0].strip()
        or request.host
        or ""
    )
    huesped = (
        huesped.split(":")[0]
        if huesped.startswith("localhost") or huesped.startswith("127.")
        else huesped
    )
    if huesped and not (
        huesped.startswith("localhost")
        or huesped.startswith("127.")
        or huesped.startswith("0.0.0.0")
        or huesped.endswith(".local")
    ):
        esquema = "https"  # alojamiento público: nunca http
    if not huesped:
        return request.url_root.rstrip("/")
    return esquema + "://" + huesped


@app.errorhandler(RequestEntityTooLarge)
def _archivo_demasiado_grande(e):
    """Subida por encima de MAX_CONTENT_LENGTH: mensaje claro en lugar del 500
    con el texto interno de Flask (v2.2.1).

    v3.8.0: se devuelve además `codigo` y `limite_mb` para que el frontal pueda
    mostrar el aviso TRADUCIDO (la interfaz es multilingüe) en lugar de dejar el
    mensaje en español. El límite se lee de la configuración viva, así que el
    texto nunca se desfasa del valor real.
    """
    from flask import current_app

    limite = int(current_app.config.get("MAX_CONTENT_LENGTH", 0)) // (1024 * 1024)
    return jsonify(
        {
            "ok": False,
            "codigo": "archivo_grande",
            "limite_mb": limite,
            "error": "El archivo supera el tamaño máximo permitido "
            "(%d MB). Divide el documento en partes más "
            "pequeñas y súbelas por separado." % limite,
        }
    ), 413


# CORS restringido (v2.5.2): la aplicación se sirve desde el mismo origen,
# así que no necesita orígenes comodín. Antes era `CORS(app)` → `Access-
# Control-Allow-Origin: *` en cada respuesta, innecesario y evitable.
# Se permite el origen propio (producción) y los de desarrollo local.
_ORIGENES_CORS = re.compile(
    r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$"
    r"|^https://libraryds\.duckdns\.org(:\d+)?$"
)
CORS(app, origins=_ORIGENES_CORS, supports_credentials=False)


@app.after_request
def _cabeceras_seguridad(resp):
    """Cabeceras de seguridad básicas (v2.5.2): sin coste para la app."""
    resp.headers.setdefault("X-Content-Type-Options", "nosniff")
    resp.headers.setdefault("X-Frame-Options", "DENY")
    resp.headers.setdefault("Referrer-Policy", "same-origin")
    # v4.0.3 (auditoría): HSTS solo cuando la petición llega por TLS
    # (producción tras el proxy); en local http no se anuncia.
    if request.is_secure:
        resp.headers.setdefault(
            "Strict-Transport-Security", "max-age=31536000; includeSubDomains"
        )
    # v4.0.3 (auditoría): gzip de texto (script.js 350 KB viajaba entero).
    # Solo respuestas de texto >1 KB, sin codificar ya y no directas a
    # disco; las descargas (PDF/DOCX/ZIP) no se tocan.
    try:
        if (
            "gzip" in (request.headers.get("Accept-Encoding") or "")
            and resp.status_code == 200
            and "Content-Encoding" not in resp.headers
            and (resp.content_length or 0) < 2 * 1024 * 1024
            and (resp.mimetype or "").startswith(
                ("text/", "application/json", "application/javascript")
            )
        ):
            # los estáticos van en direct_passthrough: se materializan
            # solo si son texto pequeño (JS/CSS/HTML de la cáscara)
            resp.direct_passthrough = False
            datos = resp.get_data()
            if len(datos) > 1024:
                import gzip as _gzip

                resp.set_data(_gzip.compress(datos, compresslevel=6))
                resp.headers["Content-Encoding"] = "gzip"
                resp.headers["Vary"] = "Accept-Encoding"
                resp.headers.pop("Content-Length", None)
                resp.headers.pop("Accept-Ranges", None)
                resp.headers.pop("ETag", None)
    except Exception:
        pass  # comprimir nunca debe romper la respuesta
    return resp


app.config["SECRET_KEY"] = "libraryds-dev"
# v3.0.4 (migración OuiHeberg): los documentos que los usuarios suben van al
# directorio de DATOS (LDS_DATOS), no junto al código.
#
# Motivo: en un alojamiento gestionado, desplegar código nuevo reemplaza la
# carpeta de la aplicación. Si los documentos vivieran ahí, cada
# actualización los borraría. `LDS_DATOS` ya gobierna usuarios, sesiones y
# configuración desde siempre (backend/auth.py); los documentos subidos eran la
# única excepción y por eso se han tenido pérdidas en despliegues.
# Sin LDS_DATOS el comportamiento es el de siempre: backend/uploads.
_DIR_DATOS = os.environ.get("LDS_DATOS") or os.path.dirname(os.path.abspath(__file__))
app.config["UPLOAD_FOLDER"] = os.path.join(_DIR_DATOS, "uploads")
os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
# Techo de subida (48 MB): la app sube documentos e imágenes; sin límite, una
# petición enorme agotaría la RAM/disco de la Raspberry (exposición pública).
# v3.8.0: 48 → 128 MB. Una foto de un móvil actual (24 MP) convertida a PDF
# pesa unos 50 MB, así que con 48 MB ni siquiera entraba: el usuario veía
# «error de carga» sin más. 128 MB deja margen sin poner en riesgo el servicio
# (contenedor con 15 GB de disco y 5 GB de RAM; Flask guarda la subida en disco).
app.config["MAX_CONTENT_LENGTH"] = 128 * 1024 * 1024

PALABRAS_FUNCIONALES = {
    "que",
    "de",
    "la",
    "el",
    "y",
    "en",
    "los",
    "las",
    "un",
    "una",
    "por",
    "con",
    "para",
    "del",
    "al",
    "como",
    "pero",
    "más",
    "sus",
    "le",
    "era",
    "su",
    "se",
    "no",
    "lo",
    "él",
    "ella",
    "les",
    "hasta",
    "desde",
    "sobre",
    "entre",
    "cuando",
    "esta",
    "este",
    "estas",
    "estos",
    "esa",
    "eso",
    "aquel",
    "a",
    "o",
    "u",
    "e",
    "ni",
    "si",
    "es",
    "son",
    "fue",
    "han",
    "ha",
    "hay",
    "the",
    "and",
    "of",
    "to",
    "in",
    "is",
    "it",
    "was",
    "for",
    "on",
}

INICIADORES_COMUNES = {
    "el",
    "la",
    "los",
    "las",
    "un",
    "una",
    "unos",
    "unas",
    "y",
    "pero",
    "cuando",
    "después",
    "mientras",
    "si",
    "como",
    "por",
    "a",
    "no",
    "se",
    "su",
    "mi",
    "aquella",
    "aquel",
    "esta",
    "este",
    "en",
    "todas",
    "todos",
    "sin",
    "con",
    "luego",
    "entonces",
    "ahora",
    "además",
    "quizá",
    "quizás",
    "tal",
    "todavía",
    "primero",
    "alguien",
    "nadie",
    "sería",
    "será",
    "sin embargo",
    "the",
    "and",
    "but",
    "he",
    "she",
    "it",
    "they",
    "his",
    "her",
    "their",
    "my",
    "this",
    "that",
    "aunque",
    "entonces",
    "sin",
    "tres",
    "cierta",
    "cierto",
}

# ──────────────────────────────────────────────────────────────
# Utilidades de análisis de texto
# ──────────────────────────────────────────────────────────────

_PAREJAS_ES = {
    ("v", "b"),
    ("b", "v"),
    ("y", "ll"),
    ("ll", "y"),
    ("c", "s"),
    ("s", "c"),
    ("c", "z"),
    ("z", "c"),
    ("z", "s"),
    ("s", "z"),
    ("g", "j"),
    ("j", "g"),
    ("h", ""),
    ("", "h"),
    ("m", "n"),
    ("n", "m"),
    ("\u00e1", "a"),
    ("a", "\u00e1"),
    ("\u00e9", "e"),
    ("e", "\u00e9"),
    ("\u00ed", "i"),
    ("i", "\u00ed"),
    ("\u00f3", "o"),
    ("o", "\u00f3"),
    ("\u00fa", "u"),
    ("u", "\u00fa"),
    ("\u00fc", "u"),
    ("u", "\u00fc"),
}


def _confusion_es(a, b):
    """True si `a` y `b` solo se diferencian en confusiones habituales del
    español (v/b, y/ll, c/z/s, h muda, acentos). Usado para elegir, a igual
    distancia de edición, la sugerencia que NO cambia el sentido: «estava»
    prefiere «estaba» frente a «estafa»."""
    if a == b:
        return True
    if abs(len(a) - len(b)) > 2:
        return False
    i = j = diferencias = 0
    while i < len(a) and j < len(b):
        if a[i] == b[j]:
            i += 1
            j += 1
            continue
        diferencias += 1
        if diferencias > 2:
            return False
        pareja = (a[i], b[j])
        if pareja in _PAREJAS_ES:
            i += 1
            j += 1
            continue
        # inserción/borrado de un solo carácter (p. ej. la h muda)
        if (a[i], "") in _PAREJAS_ES or ("", b[j]) in _PAREJAS_ES:
            if (a[i], "") in _PAREJAS_ES:
                i += 1
            else:
                j += 1
            continue
        # diptongos y/ll: se desplaza un carácter
        if pareja[0] == "y" or pareja[0] == "ll":
            i += 1
            continue
        if pareja[1] == "y" or pareja[1] == "ll":
            j += 1
            continue
        return False
    diferencias += abs(len(a) - i) + abs(len(b) - j)
    return diferencias <= 2


def _silabas(palabra):
    return max(1, len(_SILABAS_RE.findall(palabra.lower())))


def _oraciones(texto):
    partes = _ORACIONES_RE.split(texto)
    return [p.strip() for p in partes if len(p.strip()) > 0]


def _palabras(texto):
    return _PALABRAS_RE.findall(texto)


def _clamp(x, lo=1.0, hi=10.0):
    return round(max(lo, min(hi, x)), 1)


def _parrafos(texto):
    """Párrafos del texto.

    Un salto de línea DOBLE siempre separa párrafos. Un salto SENCILLO también
    cuando la línea siguiente empieza por mayúscula, cifra o signo de apertura;
    si empieza en minúscula o por un signo de cierre es la continuación de una
    línea partida (texto justificado, PDF con saltos de línea dilos, salida de
    OCR: allí cada renglón del documento original llega como una línea suelta).

    Sin esta regla, un .docx o un texto reconocido por OCR —donde cada párrafo
    viene en una sola línea— se contaba como UN párrafo, y el análisis de
    estructura decía «texto sin división en párrafos» sobre una novela entera.
    """
    salida = []
    for bloque in _PARRAFOS_RE.split(texto):
        lineas = [l.strip() for l in bloque.split("\n") if l.strip()]
        if not lineas:
            continue
        actual = [lineas[0]]
        # Ancho típico de renglón: en PDF/OCR las líneas partidas llenan la
        # columna; en epub/docx cada línea ES un párrafo aunque no acabe en
        # punto (diálogo «—Vale —dijo» sin cierre, separadores…). Fusionar
        # todo lo que no acaba en punto contaba 1.442 párrafos donde había
        # 2.666. Solo se fusiona sin punto si el renglón anterior llena la
        # columna (≥85% del ancho típico y columna de verdad, ≥40).
        anchos = sorted(len(l) for l in lineas)
        ancho_tipico = anchos[len(anchos) // 2] if anchos else 0
        for linea in lineas[1:]:
            primera = linea[0]
            termina = bool(re.search(r"[.!?…:;»”\"')\]]$", actual[-1]))
            llena_columna = (
                ancho_tipico >= 40 and len(actual[-1]) >= 0.85 * ancho_tipico
            )
            continuacion = (
                primera.islower()
                or primera in ",;:.)]}!?…»”’·"
                or actual[-1].endswith(("-", "—"))
                and not actual[-1].startswith("—")
                or (not termina and llena_columna)
            )
            if continuacion:
                actual[-1] = actual[-1] + " " + linea
            else:
                actual.append(linea)
        salida.extend(actual)
    return salida


def _estadisticas(texto):
    palabras = _palabras(texto)
    oraciones = _oraciones(texto)
    parrafos = _parrafos(texto)
    capitulos = detectar_capitulos(texto)
    n_pal = len(palabras)
    return {
        "palabras": n_pal,
        "caracteres": len(texto),
        "caracteres_sin_espacios": len(texto.replace(" ", "")),
        "oraciones": len(oraciones),
        "parrafos": len(parrafos),
        "palabras_unicas": len(set(w.lower() for w in palabras)),
        "longitud_media_oracion": round(n_pal / len(oraciones), 1) if oraciones else 0,
        "media_palabras_frase": round(n_pal / len(oraciones), 2) if oraciones else 0.0,
        "media_palabras_parrafo": round(n_pal / len(parrafos), 2) if parrafos else 0.0,
        "tiempo_lectura_min": round(n_pal / 200, 1) if n_pal else 0,
        "silabas": _silabas_totales(palabras),
        "capitulos": capitulos,
        "palabras_frecuentes": [
            [w, c]
            for w, c in sorted(
                Counter(w.lower() for w in palabras).items(),
                key=lambda x: -x[1],
            )[:20]
        ],
    }


def _silabas_totales(palabras):
    """(v2.5.2) suma de sílabas con memo por palabra: un manuscrito repite
    mucho vocabulario, así que se calcula una sílaba por palabra DISTINTA
    en lugar de una por aparición (resultado idéntico)."""
    vistos = {}
    total = 0
    for p in palabras:
        clave = p.lower()
        s = vistos.get(clave)
        if s is None:
            s = _silabas(clave)
            vistos[clave] = s
        total += s
    return total


def _freq(items):
    # (v2.5.2) Counter a velocidad de C, con la MISMA semántica que el conteo
    # manual original: la clave es la palabra tal cual (el .lower() lo aplica
    # quien consume el resultado, no antes: cambiar aquí alteraría las sumas).
    return Counter(items)


def detectar_capitulos(texto):
    # Sense deduplicar per número: un llibre en dues parts repeteix
    # numeració (Quixot 126 capítols, no 73). Tratado/Stave/Part també
    # són divisions reals (Lazarillo, Dickens).
    patron = re.compile(
        r"(?im)^\s*(?:cap[ií]tulo|cap[ií]tol|chapter|tratado|stave|"
        r"parte|part)\s+(\d+|[IVXLCDM]+)\b.*$")
    return [m.group(0).strip() for m in patron.finditer(texto)]


def _mapa_capitulos(texto):
    """[(posición, número)] de cada capítulo, para ubicar los hallazgos."""
    patron = re.compile(r"(?im)^\s*(?:cap[ií]tulo|cap[ií]tol|chapter)\s+(\d+|[IVXLCDM]+)\b[^\n]*")
    return [(m.start(), m.group(1).upper()) for m in patron.finditer(texto)]


def _capitulo_en(mapa, pos):
    etiqueta = None
    for inicio, num in mapa:
        if inicio <= pos:
            etiqueta = num
        else:
            break
    return etiqueta


def _donde(mapa, posiciones, maximo=3):
    """«Cap. 3, 7 y 9» para unas posiciones; vacío si no hay capítulos."""
    if not mapa:
        return ""
    vistos = []
    for p in posiciones:
        cap = _capitulo_en(mapa, p)
        if cap and cap not in vistos:
            vistos.append(cap)
    if not vistos:
        return ""
    if len(vistos) > maximo:
        return " (cap. %s y %d más)" % (
            ", ".join(vistos[:maximo]),
            len(vistos) - maximo,
        )
    return " (cap. %s)" % ", ".join(vistos)


def _oraciones_repetidas(texto, minimo=3):
    """Frases (o fragmentos) que aparecen más de una vez: candidatos a revisar
    si son involuntarios. Devuelve [(texto_normalizado, [posiciones])].

    Recorrido LINEAL (v2.2.1): se localizan los terminadores y se mide el tramo
    desde el anterior. La forma anterior (`[^.!?…\\n]{25,}[.!?…]` con
    finditer) degeneraba a coste cuadrático en una línea muy larga sin
    terminadores (un fichero de una sola línea hacía inútil la aplicación:
    ~15 s por 8.000 palabras frente a 0,000 s ahora). Resultado idéntico,
    verificado con prueba aleatoria de 4.000 textos."""
    mapa = _mapa_capitulos(texto)
    vistas = {}
    inicio = 0
    for m in re.finditer(r"[.!?…]", texto):
        pos = m.start()
        tramo = texto[inicio : pos + 1]
        # una frase no cruza un salto de línea (la clase original excluía \n)
        corte = tramo.rfind("\n")
        ini = inicio + corte + 1 if corte >= 0 else inicio
        frase = re.sub(r"\s+", " ", texto[ini : pos + 1]).strip().lower()
        if len(frase) >= 25:
            vistas.setdefault(frase, []).append(ini)
        inicio = pos + 1
    repetidas = [(f, ps) for f, ps in vistas.items() if len(ps) >= minimo]
    repetidas.sort(key=lambda x: -len(x[1]))
    salida = []
    for frase, ps in repetidas[:6]:
        cap = _donde(mapa, ps)
        salida.append({"frase": frase[:90], "veces": len(ps), "donde": cap})
    return salida


def _nombres_personajes(texto):
    """Posibles personajes (heurística, como DetectStudio): tokens capitalizados
    no comunes que aparecen al menos 2 veces y al menos una de ellas NO al inicio
    de una frase. Así se descartan palabras normales escritas con mayúscula por
    empezar frase o línea («Qué», «Bloque», «Análisis»…) y las que el propio
    texto escribe en minúscula. No es un reconocimiento de entidades: es una
    pista estadística para la revisión humana."""
    if not texto:
        return []
    comunes = INICIADORES_COMUNES | {
        "qué",
        "cómo",
        "cuándo",
        "dónde",
        "quién",
        "cuál",
        "cuánto",
        "porqué",
        # formas verbales frecuentes al abrir frase (red de seguridad: la regla
        # principal exige una aparición a mitad de frase)
        "tenía",
        "tenia",
        "tengo",
        "tienes",
        "tiene",
        "tuve",
        "tuviste",
        "tuvimos",
        "había",
        "habia",
        "has",
        "hay",
        "hemos",
        "he",
        "era",
        "eran",
        "es",
        "son",
        "fue",
        "fueron",
        "está",
        "estaba",
        "estuvo",
        "espera",
        "mira",
        "oye",
        "escucha",
        "vamos",
        "venga",
        "dime",
        "dije",
        "dijo",
        "piensa",
        "recuerda",
        "imagina",
        "supongo",
        "creo",
        "quizá",
        "quizás",
        "parece",
        "resulta",
        "debe",
        "deben",
        "podía",
        "podria",
        "quiere",
        "quiero",
        "puede",
        "puedo",
        "sabe",
        "sé",
        "ves",
        "ve",
    }
    # Preposiciones y artículos: una palabra capitalizada seguida de uno de ellos
    # al principio de frase es una palabra normal, no un nombre propio.
    preposiciones = {
        "de",
        "del",
        "la",
        "las",
        "el",
        "los",
        "un",
        "una",
        "unos",
        "unas",
        "y",
        "e",
        "ni",
        "que",
        "en",
        "a",
        "al",
        "con",
        "por",
        "para",
        "sobre",
        "sin",
        "tras",
        "hasta",
        "desde",
        "entre",
    }
    # Palabras de andamiaje del documento (encabezados de capítulo): se repiten
    # por diseño y no son repeticiones de estilo.
    # Palabras que el texto escribe en minúscula: no pueden ser nombre propio.
    minusculas = {w.lower() for w in re.findall(r"\b[a-záéíóúüñ]{2,}\b", texto)}
    cand = {}
    for m in re.finditer(r"\b([A-ZÁÉÍÚÑÜ][a-záéíóúñü]{2,})\b", texto):
        tok = m.group(1)
        baja = tok.lower()
        if baja in comunes or baja in minusculas:
            continue
        # ¿Abre frase? Se mira SOLO hacia atrás desde el token (v2.2.1). La
        # forma anterior copiaba todo el prefijo (`texto[:m.start()]`) por cada
        # coincidencia: coste cuadrático que hacía inviable un manuscrito
        # largo. Resultado idéntico, verificado con prueba aleatoria.
        if m.start() == 0:
            inicio = True
        else:
            i = m.start() - 1
            # Los signos de apertura y las rayas de diálogo también inician
            # frase: «— Tenía que verte» o «¿Qué…?» no convierten la palabra en
            # nombre.
            while i >= 0 and (texto[i].isspace() or texto[i] in "¿¡«\"“'—–"):
                i -= 1
            inicio = i < 0 or texto[i] in ".!?…" or texto[m.start() - 1] in "\n\r"
        # Un candidato solo cuenta si aparece al menos una vez A MITAD de frase.
        # Las palabras que solo abren frase suelen ser verbos en imperativo o
        # auxiliares («Espera», «Has», «Qué») y no nombres de personaje.
        d = cand.setdefault(tok, {"total": 0, "validas": 0})
        d["total"] += 1
        if not inicio:
            d["validas"] += 1
    ordenados = sorted(
        ((n, d) for n, d in cand.items() if d["total"] >= 2 and d["validas"] >= 1),
        key=lambda x: (-x[1]["total"], x[0]),
    )
    return [{"nombre": n, "menciones": d["total"]} for n, d in ordenados[:10]]


def _burstiness(oraciones):
    lados = [len(_palabras(o)) for o in oraciones]
    if len(lados) < 2:
        return 0.0
    media = sum(lados) / len(lados)
    var = sum((l - media) ** 2 for l in lados) / len(lados)
    return math.sqrt(var) / media if media else 0.0


# Palabras de andamiaje: encabezados de capítulo y términos estructurales que
# se repiten por diseño del documento, no por descuido de estilo.
PALABRAS_ANDAMIAJE = {
    "capítulo",
    "capitulo",
    "capítulo:",
    "chapter",
    "parte",
    "libro",
    "epílogo",
    "epilogo",
    "prólogo",
    "prologo",
}


def _repetidas(texto, n_top=8, umbral=3):
    """Repeticiones candidatas a revisar. Excluye lo que NO es repetición de
    estilo: nombres propios (capitalizados en el original) y palabras de
    andamiaje («capítulo»…), para no penalizar la estructura del manuscrito."""
    tokens = _palabras(texto)
    # Una sola pasada (v2.5.2): minúsculas, capitalizadas y frecuencias a la
    # vez — antes se recorr la lista de tokens tres veces con lower() cada una.
    en_minuscula, capitalizadas = set(), set()
    freq = {}
    for w in tokens:
        baja = w.lower()
        if w[:1].islower():
            en_minuscula.add(baja)
        else:
            capitalizadas.add(baja)
        if len(baja) < 4 or baja in PALABRAS_FUNCIONALES:
            continue
        if baja in PALABRAS_ANDAMIAJE or baja in capitalizadas:
            continue
        freq[baja] = freq.get(baja, 0) + 1
    nombres = capitalizadas - en_minuscula
    # (los nombres propios se descartan DESPUÉS de contar, con el mismo
    # criterio que la versión anterior: palabra que solo aparece capitalizada)
    freq = {w: c for w, c in freq.items() if w not in nombres}
    top = sorted(((w, c) for w, c in freq.items() if c >= umbral), key=lambda x: -x[1])[
        :n_top
    ]
    esperado = max(4, int(n * 0.002)) if (n := len(tokens)) else 4
    exceso = sum(max(0, c - esperado) for _, c in top)
    return top, exceso


# ──────────────────────────────────────────────────────────────
# Escenas (mismas categorías/orientación que DetectStudio)
# ──────────────────────────────────────────────────────────────

CATEGORIAS_ESCENAS = {
    "romanticas": {
        "nombre": "esc_romanticas",
        "icono": "❤️",
        "color": "#ec407a",
        "patrones": [
            r"\b(?:amor|amar|amado|amada|amante|enamorad[oa]|beso|besar|besaron|besaba|besó|acariciar|caricia|acarició|abrazo|abrazó|abrazaron|abrazaba|deseo|deseaba|deseó|corazón|ternura|romántic[oa]|te quiero|te amo|querer|pareja|novi[oa]|pasión|pasional)\b"
        ],
    },
    "explicitas": {
        "nombre": "esc_explicitas",
        "icono": "🔥",
        "color": "#ff7043",
        "patrones": [
            r"\b(?:desnud[oa]|desnudar|desnudo|desnuda|sexo|sexual|orgasmo|genital|penetración|penetrar|erección|excitación|excitado|excitada|desvestirse|desvestido|desvestida|desvestir|desnudez)\b"
        ],
    },
    "humor": {
        "nombre": "esc_humor",
        "icono": "😊",
        "color": "#fbc02d",
        "patrones": [
            r"\b(?:rió|reír|risa|risas|sonrió|sonrisa|broma|gracioso|graciosa|divertido|divertida|carcajada|ironía|irónico|irónica|sarcasmo|sarcástico|burló|burlarse|chiste|chistoso)\b"
        ],
    },
    "terror": {
        "nombre": "esc_terror",
        "icono": "👻",
        "color": "#8e24aa",
        "patrones": [
            r"\b(?:miedo|terror|pánico|temor|horror|amenaza|gritó|grito|gritar|sangre|peligro|tembló|temblaba|oscuro|oscuridad|mortal|asesinar|matar|asesino|muerte|huyó|huir|amenazó|amenazar|aterrado|aterrada)\b"
        ],
    },
    "drama": {
        "nombre": "esc_drama",
        "icono": "😣",
        "color": "#5c6bc0",
        "patrones": [
            r"\b(?:lloró|llorar|llanto|lágrimas|dolor|tristeza|culpa|pérdida|perdió|perder|sufrir|sufrimiento|desesperación|soledad|pena|duelo|angustia|desesperado|desesperada|decepción|decepcionado)\b"
        ],
    },
    "accion": {
        "nombre": "esc_accion",
        "icono": "✖",
        "color": "#ef5350",
        "patrones": [
            r"\b(?:corrió|correr|corría|saltó|saltar|saltaba|golpeó|golpear|luchó|luchar|luchaba|persiguió|perseguir|escapó|escapar|cayó|caer|atacó|atacar|disparó|disparar|empujó|empujar|gritó|gritar|forcejeó|forcejear|arremetió|arremeter|derribó|derribar|huyó|huir)\b"
        ],
    },
    "reflexion": {
        "nombre": "esc_reflexion",
        "icono": "💬",
        "color": "#42a5f5",
        "patrones": [
            r"\b(?:pensó|pensaba|pensamiento|recordó|recordaba|recuerdo|dudó|imaginó|se preguntó|quizá|tal vez|reflexionó|reflexionar)\b"
        ],
    },
}

PATRON_DESCRIPCION = re.compile(
    r"\b(?:pared|paredes|puerta|ventana|habitación|habitacion|"
    r"casa|calle|edificio|jardín|jardin|árbol|arbol|cielo|"
    r"mar|playa|montaña|montana|luz|sombra|oscuridad|"
    r"color|azul|rojo|verde|blanco|negro|gris|amarillo|"
    r"grande|pequeño|pequeno|alto|bajo|largo|corto|"
    r"brillante|oscuro|oscura|frío|fria|caliente|"
    r"silencioso|silenciosa|ruido|olor|perfume|"
    r"aspecto|rostro|cara|ojos|pelo|cabello|voz)\b",
    re.I | re.U,
)

PALABRA_RE = re.compile(r"\b[\wÁÉÍÓÚÜÑáéíóúüñ'-]+\b", re.UNICODE)
# (v2.5.2) patrones de uso frecuente compilados UNA vez: `_silabas` ejecutaba
# un `re.findall` por palabra (78.000 llamadas en un manuscrito de 460k).
_PALABRAS_RE = re.compile(r"[a-záéíóúüñàèìòùçA-ZÁÉÍÓÚÑÜÀÈÌÒÙÇ]+(?:['’][a-záéíóúüñàèìòùçA-ZÁÉÍÓÚÑÜÀÈÌÒÙÇ]+)*")
_ORACIONES_RE = re.compile(r"[.!?…]+[\"'»”’)\]]*(?:\s|$)")
_PARRAFOS_RE = re.compile(r"\n\s*\n")
_SILABAS_RE = re.compile(r"[aeiouáéíóúü]+")
_PATRON_PALABRA = {}  # palabra -> patrón \bpalabra\b (caché)


def _escenas(texto):
    """Devuelve escenas por categoría con la forma de DetectStudio."""
    # Los bloques salen de _parrafos, no de un `split` a línea en blanco: con
    # el criterio antiguo, un texto con un párrafo por línea (un .docx, una
    # salida de OCR) se contaba como UN bloque y el informe decía tener una
    # sola escena para una novela entera.
    parrafos = _parrafos(texto)
    bloques = [(n, p) for n, p in enumerate(parrafos, 1) if p.strip()]
    if not bloques:
        bloques = [(1, texto)]

    total_todas = len(PALABRA_RE.findall(texto))

    def registro(nombre, palabras, escenas_extra):
        return {
            "nombre": nombre,
            "icono": "",
            "color": "#90a4ae",
            "palabras": int(palabras),
            "numero_escenas": len(escenas_extra),
            "porcentaje": round(palabras / total_todas * 100, 2)
            if total_todas
            else 0.0,
            "capitulos": sorted({x["capitulo"] for x in escenas_extra}),
            "escenas": escenas_extra[:20],
        }

    resultado = {}
    # (v2.5.2) las palabras de cada párrafo se contaban UNA VEZ POR CATEGORÍA:
    # 7 recuentos idénticos sobre el mismo texto. Se calculan una sola vez.
    palabras_parrafos = [
        (numero, parrafo, len(PALABRA_RE.findall(parrafo)))
        for numero, parrafo in bloques
    ]
    # (v2.5.2) las señales de cada párrafo se calculan UNA vez y las reutilizan
    # «Descripción» y «Otras» (que antes volvían a escanear todos los párrafos
    # con todos los patrones).
    senales_parrafo = {}
    desc_hits = {}
    for clave, info in CATEGORIAS_ESCENAS.items():
        patrones = [re.compile(p, re.IGNORECASE | re.UNICODE) for p in info["patrones"]]
        items = []
        for indice, (numero, parrafo, n_palabras) in enumerate(palabras_parrafos):
            hits = sum(len(patron.findall(parrafo)) for patron in patrones)
            senales_parrafo[indice] = senales_parrafo.get(indice, 0) + hits
            if hits >= 1 and n_palabras >= 15:
                items.append(
                    {"capitulo": numero, "palabras": n_palabras, "senales": hits}
                )
        resultado[clave] = registro(
            lds_i18n.t(info["nombre"]), sum(x["palabras"] for x in items), items
        )
        resultado[clave]["icono"] = info["icono"]
        resultado[clave]["color"] = info["color"]
    for indice, (numero, parrafo, n_palabras) in enumerate(palabras_parrafos):
        if n_palabras >= 30:
            desc_hits[indice] = len(PATRON_DESCRIPCION.findall(parrafo))

    # Diálogo: líneas que empiezan con raya (—/–) o con comillas («…», "…", "…"),
    # más líneas mixtas (narración + cita) donde solo se cuentan las palabras
    # de la cita. Antes solo se detectaban las rayas: los manuscritos con
    # comillas daban siempre 0 % de diálogo.
    PATRON_CITA = re.compile(r'"[^"]{10,}"|"[^"]{10,}"|“[^”]{10,}”|«[^»]{10,}»')
    PATRON_RAYA = re.compile(r"[—–]\s*([^—–\n]{5,}?)\s*(?=[—–]|$)")
    dialogo_lineas = []
    for numero, linea in enumerate(texto.splitlines(), 1):
        linea = linea.strip()
        if not linea:
            continue
        if linea.startswith(("—", "–", '"', "“", "«")):
            n = len(PALABRA_RE.findall(linea))
        else:
            n = sum(len(PALABRA_RE.findall(c)) for c in PATRON_CITA.findall(linea))
            if n == 0:
                # habla entre rayas dentro de una línea con narración:
                # «Capítulo 3. — No deberías… — dijo Elena.» solo cuenta el habla
                n = sum(len(PALABRA_RE.findall(c)) for c in PATRON_RAYA.findall(linea))
        if n >= 2:
            dialogo_lineas.append({"capitulo": numero, "palabras": n})
    # Auditoría v2.5.20: una ESCENA no es una línea. Antes cada línea con
    # diálogo contaba como escena, y un documento de 21 párrafos con diálogo
    # repartido en 81 líneas informaba de «81 escenas de diálogo», confundiendo
    # líneas, intervenciones y escenas. Criterio único para todas las
    # categorías: la escena es el PÁRRAFO que contiene la señal; el número de
    # intervenciones se informa aparte.
    dialogo_items = []
    parrafos_con_dialogo = set()
    for item in dialogo_lineas:
        parrafos_con_dialogo.add(item["capitulo"])
    for numero, parrafo, n_palabras in palabras_parrafos:
        if numero not in parrafos_con_dialogo:
            continue
        palabras_dialogo = sum(
            i["palabras"] for i in dialogo_lineas if i["capitulo"] == numero
        )
        dialogo_items.append(
            {
                "capitulo": numero,
                "palabras": palabras_dialogo,
                "senales": len([i for i in dialogo_lineas if i["capitulo"] == numero]),
            }
        )
    resultado["dialogo"] = registro(
        lds_i18n.t("esc_dialogo"),
        sum(x["palabras"] for x in dialogo_items),
        dialogo_items,
    )
    resultado["dialogo"]["icono"] = "💬"
    # Cifras separadas y explícitas (auditoría v2.5.20): escenas (párrafos con
    # diálogo) e intervenciones (líneas de habla). Antes se publicaba solo el
    # número de líneas con la etiqueta «escenas».
    resultado["dialogo"]["intervenciones"] = len(dialogo_lineas)
    resultado["dialogo"]["definicion_escena"] = (
        "Una escena de diálogo es un párrafo que contiene habla; cada línea de "
        "habla es una intervención."
    )

    # Descripción: párrafos ≥30 palabras con ≥2 sustantivos/adjetivos de descripción
    desc_items = []
    for indice, (numero, parrafo, n_palabras) in enumerate(palabras_parrafos):
        if n_palabras < 30:
            continue
        if desc_hits.get(indice, 0) >= 2:
            desc_items.append({"capitulo": numero, "palabras": n_palabras})
    resultado["descripcion"] = registro(
        lds_i18n.t("esc_desc"), sum(x["palabras"] for x in desc_items), desc_items
    )
    resultado["descripcion"]["icono"] = "🖼️"

    # Otras: párrafos ≥30 palabras sin señales de las categorías ni diálogo ni descripción
    otras = []
    for indice, (numero, parrafo, n_palabras) in enumerate(palabras_parrafos):
        if n_palabras < 30 or parrafo.lstrip().startswith(("—", "–")):
            continue
        if not senales_parrafo.get(indice, 0) and desc_hits.get(indice, 0) < 1:
            otras.append({"capitulo": numero, "palabras": n_palabras})
    resultado["otras"] = registro(
        lds_i18n.t("esc_otras"), sum(x["palabras"] for x in otras), otras
    )
    resultado["otras"]["icono"] = "⋮"

    return resultado


# ──────────────────────────────────────────────────────────────
# Motor editorial
# ──────────────────────────────────────────────────────────────

MARCADORES_TEMPORALES = [
    "antes",
    "después",
    "luego",
    "entonces",
    "aquella mañana",
    "esa noche",
    "al día siguiente",
    "mientras",
    "tiempo después",
    "hace años",
    "más tarde",
    "por fin",
    "cuando amaneció",
    "cuando anocheció",
    "aquella tarde",
    "siguiente",
    "años después",
    "instantes",
    "minutos después",
    "horas después",
    "semanas",
    "primavera",
    "invierno",
    "otoño",
    "verano",
    "amanecer",
    "medianoche",
]
MARCADORES_ESPACIALES = [
    "al fondo",
    "allí",
    "allá",
    "aquí",
    "cerca de",
    "lejos de",
    "en el lugar",
    "toda la casa",
    "la habitación",
    "la calle",
    "el jardín",
    "la ciudad",
    "debajo de",
    "junto a",
    "entre las",
    "detrás de",
    "encima de",
    "más allá",
    "al otro lado",
    "en la calle",
    "en la playa",
    "en el bosque",
    "en la puerta",
    "habitación",
    "cocina",
    "ventana",
    "escalera",
    "puente",
    "bosque",
]

ADJETIVOS_COMUNES = {
    "grande",
    "pequeño",
    "pequeña",
    "viejo",
    "vieja",
    "nuevo",
    "nueva",
    "frío",
    "fría",
    "caliente",
    "blanco",
    "blanca",
    "negro",
    "negra",
    "rojo",
    "roja",
    "azul",
    "verde",
    "gris",
    "claro",
    "clara",
    "oscuro",
    "oscura",
    "bueno",
    "buena",
    "malo",
    "mala",
    "hermoso",
    "hermosa",
    "extraño",
    "extraña",
    "tranquilo",
    "tranquila",
    "silencioso",
    "silenciosa",
    "antiguo",
    "antigua",
    "largo",
    "larga",
    "corto",
    "corta",
    "delgado",
    "delgada",
}

# ── cachés del análisis editorial (por contenido, no por sesión) ──
import hashlib as _hashlib

_CACHE_EDITORIAL = {}
_CACHE_IA_EDITORIAL = {}
# kill-switch para baterías de regresión: LDS_IA_EDITORIAL=0
# ── IA en SEGUNDO PLANO (v3.14.0, coordinación reforzada v3.14.1) ──────────
# Defecto real medido en producción: el proxy inverso de OuiHeberg corta la
# petición HTTP a ~90 s (openresty → 504) y la lectura de NVIDIA Step 5 tarda
# 80-300 s (hasta ~14 min con el reintento). La petición NUNCA espera a la IA:
# lanza el trabajo en un hilo, responde al instante y el frontal sondea.
#
# v3.14.1 — correcciones sobre ese diseño, ambas medidas en producción:
#   · el trabajo sigue un estado explícito: pendiente → en_proceso →
#     completado | fallo, con la edad real del trabajo, para que el frontal
#     distinga «sigue trabajando» de «ya terminó» y de «recuperable»;
#   · el resultado (lectura o motivo) se PERSISTE en disco
#     (<LDS_DATOS>/cache_ia.json) y sobrevive a recargas de página y a
#     reinicios del servicio, así un trabajo largo nunca se pierde: el usuario
#     puede cerrar la pestaña y recuperarlo al volver;
#   · el trabajo es único por contenido (SHA-256) y por dominio: mientras hay
#     uno válido en curso nadie lanza otro, y un resultado válido en caché no
#     se recalcula. Un FALLO caduca a los _IA_TTL_FALLO segundos: durante ese
#     margen se devuelve el motivo sin reintentar (sin duplicados ni consumo
#     inútil del proveedor) y después se permite reintentar.
#
# El fichero persistido contiene únicamente huellas, lecturas y motivos:
# NUNCA claves ni datos de usuario.
_IA_DOMINIOS = ("editorial", "literario", "traduccion")
_IA_CANDADO = threading.Lock()
# dominio -> huella -> {'estado': 'pendiente'|'en_proceso'|'completado'|'fallo',
#                       'inicio': ts, 'ts': ts|None,
#                       'motivo': str|None, 'ia': dict|None}
_IA_ESTADOS = {"editorial": {}, "literario": {}, "traduccion": {}}
_IA_MAX_MEMORIA = 40  # trabajos recordados por dominio en memoria
_IA_MAX_PERSISTIDOS = 200  # entradas persistidas por dominio
_IA_MAX_BYTES_DOMINIO = 60000  # tope de tamaño persistido por dominio
_IA_TTL_FALLO = 300  # s: margen de validez de un fallo guardado
_IA_PERSISTIR = os.environ.get("LDS_IA_PERSISTIR", "1") != "0"


def _ia_cache_ruta():
    """Ruta de la persistencia: junto a los datos del servicio (nunca junto
    al código, que las actualizaciones borrarían)."""
    return os.path.join(_DIR_DATOS, "cache_ia.json")


def _ia_cargar_cache():
    """Lee los trabajos persistidos. Tolera que no exista o esté corrupto."""
    try:
        with io.open(_ia_cache_ruta(), encoding="utf-8") as f:
            datos = json.load(f)
        trabajos = (datos.get("trabajos") if isinstance(datos, dict) else None) or {}
        with _IA_CANDADO:
            for dominio in _IA_DOMINIOS:
                entradas = trabajos.get(dominio) or {}
                if not isinstance(entradas, dict):
                    continue
                for huella, e in list(entradas.items())[:_IA_MAX_MEMORIA]:
                    if (
                        isinstance(e, dict)
                        and e.get("estado") in ("completado", "fallo")
                        and e.get("ia") is not None
                        or (
                            isinstance(e, dict)
                            and e.get("estado") == "fallo"
                            and e.get("motivo")
                        )
                    ):
                        _IA_ESTADOS[dominio][huella] = {
                            "estado": e.get("estado"),
                            "inicio": e.get("ts") or 0,
                            "ts": e.get("ts"),
                            "motivo": e.get("motivo"),
                            "ia": e.get("ia"),
                        }
    except Exception:
        pass  # primer arranque, fichero ausente o corrupto: se ignora


def _ia_guardar_cache():
    """Persiste los trabajos resueltos (escritura atómica, 0600)."""
    if not _IA_PERSISTIR:
        return
    try:
        with _IA_CANDADO:
            payload = {"version": 1, "trabajos": {}}
            for dominio in _IA_DOMINIOS:
                resueltos = [
                    (h, e)
                    for h, e in _IA_ESTADOS[dominio].items()
                    if e.get("estado") in ("completado", "fallo")
                ]
                resueltos.sort(key=lambda kv: kv[1].get("ts") or 0, reverse=True)
                elegidos, peso = [], 0
                for h, e in resueltos[:_IA_MAX_PERSISTIDOS]:
                    try:
                        tam = len(json.dumps(e, ensure_ascii=False))
                    except Exception:
                        continue
                    if peso + tam > _IA_MAX_BYTES_DOMINIO:
                        continue  # resultado enorme: mejor recalcular
                    elegidos.append((h, e))
                    peso += tam
                payload["trabajos"][dominio] = dict(elegidos)
        ruta = _ia_cache_ruta()
        tmp = ruta + ".tmp"
        with io.open(tmp, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False)
        os.chmod(tmp, 0o600)
        os.replace(tmp, ruta)
    except Exception:
        pass  # sin disco o sin permiso: la memoria sigue atendiendo


def _ia_publico(dominio, huella):
    """Copia pública del estado de un trabajo (o None si no hay ninguno)."""
    with _IA_CANDADO:
        e = _IA_ESTADOS[dominio].get(huella)
        if not e:
            return None
        ahora = time.time()
        return {
            "estado": e.get("estado"),
            "motivo": e.get("motivo"),
            "ia": e.get("ia"),
            "edad_s": round(ahora - (e.get("inicio") or ahora), 1),
            "ts": e.get("ts"),
            "progreso": e.get("progreso"),
        }


def _ia_fallo_vigente(dominio, huella):
    """True si hay un fallo guardado que aún no ha caducado."""
    with _IA_CANDADO:
        e = _IA_ESTADOS[dominio].get(huella)
        if not e or e.get("estado") != "fallo":
            return False
        return (time.time() - (e.get("ts") or 0)) <= _IA_TTL_FALLO


def _ia_lanzar(dominio, huella, trabajo):
    """Registra y lanza el trabajo UNA sola vez (idempotente). Devuelve True
    si esta llamada lo lanzó; False si ya había uno válido (en curso, con
    resultado o con fallo vigente): quien llama debe leer el estado."""
    with _IA_CANDADO:
        e = _IA_ESTADOS[dominio].get(huella)
        if e:
            if e.get("estado") in ("pendiente", "en_proceso", "completado"):
                return False
            if e.get("estado") == "fallo":
                # el candado ya está tomado: se comprueba la caducidad aquí
                # (nunca llamar a otra función que lo vuelva a tomar)
                if (time.time() - (e.get("ts") or 0)) <= _IA_TTL_FALLO:
                    return False
                _IA_ESTADOS[dominio].pop(huella, None)  # fallo caducado
        _IA_ESTADOS[dominio][huella] = {
            "estado": "pendiente",
            "inicio": time.time(),
            "ts": None,
            "motivo": None,
            "ia": None,
        }
        _ia_acotar(dominio)

    def _envoltorio():
        with _IA_CANDADO:
            e = _IA_ESTADOS[dominio].get(huella)
            if e is not None and e.get("estado") == "pendiente":
                e["estado"] = "en_proceso"
        try:
            trabajo()
        except Exception as e:  # noqa: BLE001
            # un fallo inesperado se anota como motivo: el sondeo nunca se
            # queda esperando sin explicación
            _ia_resolver(
                dominio, huella, "fallo", motivo=(str(e)[:160] or "error_del_trabajo")
            )
        finally:
            _ia_guardar_cache()

    hilo = threading.Thread(target=_envoltorio, daemon=True)
    hilo.start()
    return True


def _ia_acotar(dominio):
    """Memoria acotada: si hay demasiados trabajos, se olvidan los más
    antiguos YA resueltos (nunca uno en curso: su resultado debe llegar)."""
    entradas = _IA_ESTADOS[dominio]
    if len(entradas) <= _IA_MAX_MEMORIA:
        return
    antiguos = sorted(
        (
            (h, e)
            for h, e in entradas.items()
            if e.get("estado") in ("completado", "fallo")
        ),
        key=lambda kv: kv[1].get("ts") or 0,
    )
    for h, _e in antiguos[: len(entradas) - _IA_MAX_MEMORIA]:
        entradas.pop(h, None)


def _ia_resolver(dominio, huella, estado, ia=None, motivo=None):
    """Cierra el trabajo con su resultado real. Persiste solo al cerrar."""
    with _IA_CANDADO:
        e = _IA_ESTADOS[dominio].setdefault(huella, {"inicio": time.time(), "ts": None})
        e["estado"] = estado
        e["ts"] = time.time()
        e["motivo"] = motivo
        if ia is not None:
            e["ia"] = ia
    _ia_guardar_cache()


def _ia_progreso(dominio, huella, hechos, total, parcial=""):
    """Progreso real de un trabajo largo (v4.0.4): trozos hechos/total y
    traducción parcial, para que el cliente pinte barra y texto en vez de
    un «está llegando…» sin fin."""
    with _IA_CANDADO:
        e = _IA_ESTADOS[dominio].get(huella)
        if e is not None:
            e["progreso"] = {
                "hechos": hechos,
                "total": total,
                "porcentaje": round(100 * hechos / total) if total else 0,
                "parcial": parcial[-200000:] if parcial else "",
            }


def _ia_en_curso(dominio, huella):
    e = _ia_publico(dominio, huella)
    return bool(e and e["estado"] in ("pendiente", "en_proceso"))


def _ia_atender(dominio, huella, texto, funcion_ia):
    """Atiende una petición de IA en segundo plano (compartido por
    /literario_ia y /analyze_ia):

      · trabajo inexistente (o fallo caducado) → lo lanza y responde YA;
      · trabajo en curso → responde «en_proceso» sin relanzar nada;
      · completado → resultado cacheado (nunca se recalcula);
      · fallo vigente → motivo real, sin reintentar.

    Devuelve el diccionario listo para jsonify. `status` se mantiene por
    compatibilidad con el frontal anterior (success/en_proceso).
    """
    e = _ia_publico(dominio, huella)
    if (
        e is not None
        and e["estado"] == "fallo"
        and not _ia_fallo_vigente(dominio, huella)
    ):
        e = None  # fallo caducado: se permite reintentar
    if e is None:

        def _trabajo():
            ia, motivo = funcion_ia(texto, timeout=300)
            if ia is None:
                _ia_resolver(
                    dominio, huella, "fallo", motivo=(motivo or "ia_no_disponible")
                )
            else:
                _ia_resolver(dominio, huella, "completado", ia=ia)

        if _ia_lanzar(dominio, huella, _trabajo):
            return {
                "status": "en_proceso",
                "estado": "en_proceso",
                "motivo": None,
                "huella": huella,
                "edad_s": 0.0,
                "ia": None,
            }
        e = _ia_publico(dominio, huella)  # lo lanzó otra petición

    if e["estado"] in ("pendiente", "en_proceso"):
        return {
            "status": "en_proceso",
            "estado": e["estado"],
            "motivo": None,
            "huella": huella,
            "edad_s": e["edad_s"],
            "ia": None,
            "progreso": e.get("progreso"),
        }
    if e["estado"] == "fallo":
        return {
            "status": "success",
            "estado": "fallo",
            "huella": huella,
            "motivo": e.get("motivo"),
            "ia": None,
            "progreso": e.get("progreso"),
        }
    return {
        "status": "success",
        "estado": "completado",
        "huella": huella,
        "ia": e.get("ia"),
        "motivo": None,
        "edad_s": e["edad_s"],
        "desde_cache": True,
    }


_ia_cargar_cache()


IA_EDITORIAL_ACTIVADA = os.environ.get("LDS_IA_EDITORIAL", "1") != "0"

_CLAVES_EDITORIALES = (
    "ritmo",
    "dialogo",
    "estructura",
    "coherencia_temporal",
    "coherencia_espacial",
    "personajes",
    "repeticiones",
    "descripcion",
)

# ── cachés del análisis literario (por contenido, no por sesión) ──
_CACHE_LITERARIO = {}
_CACHE_IA_LITERARIO = {}
# kill-switch para baterías de regresión: LDS_IA_LITERARIA=0
IA_LITERARIA_ACTIVADA = os.environ.get("LDS_IA_LITERARIA", "1") != "0"
_ETIQUETA_CLAVE = {
    "ritmo": "ed_clave_ritmo",
    "dialogo": "ed_clave_dialogo",
    "estructura": "ed_clave_estructura",
    "coherencia_temporal": "ed_clave_temp",
    "coherencia_espacial": "ed_clave_esp",
    "personajes": "ed_clave_pers",
    "repeticiones": "ed_clave_rep",
    "descripcion": "ed_clave_desc",
}
_COLOR_ESCENA = {
    "romanticas": "#ec407a",
    "explicitas": "#ff7043",
    "humor": "#fbc02d",
    "terror": "#8e24aa",
    "drama": "#5c6bc0",
    "accion": "#ef5350",
    "reflexion": "#42a5f5",
    "dialogo": "#26a69a",
    "descripcion": "#8d6e63",
    "otras": "#90a4ae",
}
_TIPO_AUDITORIA = {
    "analisis_sin_evidencia": "ed_audt_sin_evidencia",
    "presencia_concentrada": "ed_audt_concentrada",
    "posible_fragmentacion": "ed_audt_fragmentacion",
}


def _item_checklist_ia(ia, motivo_ia, contraste):
    """Ítem de checklist del contraste con IA (o None si no se pidió)."""
    if motivo_ia is None and ia is None and contraste is None:
        return None
    if ia is None:
        if motivo_ia == "no_disponible":
            det_ia = lds_i18n.t("ed_ia_no_disponible")
        else:
            det_ia = lds_i18n.t("ed_ia_error", motivo=str(motivo_ia or "")[:80])
        estado_ia = True
    else:
        puntos_c = contraste.get("puntos", []) if contraste else []
        coinciden = sum(1 for p in puntos_c if p.get("contraste") == "coincide")
        if contraste and contraste.get("discrepancias"):
            det_ia = lds_i18n.t("ed_ia_discrepa", n=len(contraste["discrepancias"]))
        else:
            det_ia = lds_i18n.t(
                "ed_ia_contraste", coinciden=coinciden, total=len(puntos_c)
            )
        estado_ia = False
    return {"tema": lds_i18n.t("ed_tema_ia"), "estado": estado_ia, "detalle": det_ia}


def analizar_editorial(texto, con_ia=False):
    """Análisis editorial de 6 capas (motor `editorial_analisis`) + IA Step 5.

    Conserva el contrato JSON de la interfaz — `editorial.{dim:{puntuacion,
    mensaje, recomendacion}}`, `diagnostico_global`, `escenas`, `checklist`,
    `estadisticas` — y lo enriquece con hallazgo y evidencia por indicador,
    resumen de capas, auditoría y, cuando se pide, contraste con NVIDIA Step 5.

    `con_ia` solo lo activa quien lo solicita (la interfaz lo manda en la
    petición; las baterías de prueba no llaman a la API). Si la IA falla o no
    está disponible, el análisis local se publica igual.
    """
    ext = _estadisticas(texto)
    palabras_n = max(1, ext["palabras"])

    # ── motor local de 6 capas (cacheado por contenido) ──
    huella = _hashlib.sha256(texto.encode("utf-8")).hexdigest()
    local = _CACHE_EDITORIAL.get(huella)
    if local is None:
        mem = editorial_analisis.memoria_narrativa(texto)
        lit = editorial_analisis.capa_literaria(texto, memoria=mem)
        local = {
            "mem": mem,
            "lit": lit,
            "aud": editorial_analisis.capa_auditoria(mem, lit),
            "cats": editorial_analisis.escenas_por_categoria(texto),
        }
        if len(_CACHE_EDITORIAL) > 4:
            _CACHE_EDITORIAL.pop(next(iter(_CACHE_EDITORIAL)))
        _CACHE_EDITORIAL[huella] = local
    mem, lit, aud, cats = (local["mem"], local["lit"], local["aud"], local["cats"])

    # ── repeticiones (capa propia: excluye nombres y andamiaje) ──
    top_rep, exceso = _repetidas(texto)
    repetidas_frases = _oraciones_repetidas(texto)
    punt = editorial_analisis.puntuaciones(
        mem,
        lit,
        {
            "frases_repetidas": len(repetidas_frases),
            "exceso": exceso / palabras_n,
            "top": top_rep,
        },
    )
    D = punt["dimensiones"]

    # ── IA Step 5: contraste; nunca bloquea ni sustituye al motor local ──
    ia = None
    motivo_ia = None
    contraste = None
    if con_ia and IA_EDITORIAL_ACTIVADA:
        if not editorial_analisis.ia_editorial_disponible():
            motivo_ia = "no_disponible"
        else:
            ia = _CACHE_IA_EDITORIAL.get(huella)
            if ia is None:
                ia, motivo_ia = editorial_analisis.ia_editorial(texto)
                if ia is not None:
                    if len(_CACHE_IA_EDITORIAL) > 4:
                        _CACHE_IA_EDITORIAL.pop(next(iter(_CACHE_IA_EDITORIAL)))
                    _CACHE_IA_EDITORIAL[huella] = ia
            if ia is not None:
                contraste = editorial_analisis.contrastar_con_ia(
                    {"literaria": lit, "memoria": mem}, ia
                )

    # ── evidencia adjunta a un mensaje (cita real del manuscrito) ──
    def _cita(evid):
        if isinstance(evid, list) and evid and evid[0]:
            return " «%s»" % str(evid[0])[:100]
        return ""

    pers = mem["personajes"]["personajes"]
    lista_pers = ", ".join(
        "%s (%d)" % (p["nombre"], p.get("menciones_total", 0)) for p in pers[:4]
    )

    # ── ritmo ──
    h = D["ritmo"]["hallazgo"]
    nivel = h.get("nivel")
    if nivel == "vivo":
        msg_ritmo = lds_i18n.t(
            "ed_ritmo_vivo", var=h.get("variabilidad"), media=h.get("media_palabras")
        )
    elif nivel == "regular":
        msg_ritmo = lds_i18n.t(
            "ed_ritmo_regular", var=h.get("variabilidad"), media=h.get("media_palabras")
        )
    else:
        msg_ritmo = lds_i18n.t(
            "ed_ritmo_monotono",
            var=h.get("variabilidad"),
            media=h.get("media_palabras"),
        )
    rec_ritmo = (
        lds_i18n.t("ed_rec_ritmo_bajo", media=h.get("media_palabras"))
        if D["ritmo"]["puntuacion"] < 6.5
        else lds_i18n.t("ed_rec_ritmo")
    )

    # ── diálogo ──
    h = D["dialogo"]["hallazgo"]
    pct_d = h.get("porcentaje_palabras") or 0
    if pct_d < 12:
        msg_dlg = lds_i18n.t(
            "ed_dialogo_poco", n=round(pct_d), lineas=h.get("lineas", 0)
        )
        rec_dlg = lds_i18n.t("ed_rec_dialogo_poco", n=round(pct_d))
    elif pct_d > 45:
        msg_dlg = lds_i18n.t(
            "ed_dialogo_excesivo", n=round(pct_d), lineas=h.get("lineas", 0)
        )
        rec_dlg = lds_i18n.t("ed_rec_dialogo_excesivo", n=round(pct_d))
    else:
        msg_dlg = lds_i18n.t(
            "ed_dialogo_bien", n=round(pct_d), lineas=h.get("lineas", 0)
        )
        rec_dlg = lds_i18n.t("ed_rec_dialogo")

    # ── estructura ──
    h = D["estructura"]["hallazgo"]
    if h.get("capitulos", 0) >= 3:
        msg_est = lds_i18n.t(
            "ed_estructura_caps",
            caps=h.get("capitulos", 0),
            escenas=h.get("escenas", 0),
        )
    elif h.get("capitulos", 0) >= 1:
        msg_est = lds_i18n.t(
            "ed_estructura_pocos",
            caps=h.get("capitulos", 0),
            escenas=h.get("escenas", 0),
        )
    else:
        msg_est = lds_i18n.t("ed_estructura_sin_caps", escenas=h.get("escenas", 0))
    if "posible_fragmentacion" in (h.get("avisos") or []):
        msg_est += lds_i18n.t(
            "ed_estructura_frag",
            caps=h.get("capitulos", 0),
            escenas=h.get("escenas", 0),
        )
    rec_est = (
        lds_i18n.t("ed_rec_estructura_caps")
        if D["estructura"]["puntuacion"] < 6.5
        else lds_i18n.t("ed_rec_estructura")
    )

    # ── coherencia temporal ──
    h = D["coherencia_temporal"]["hallazgo"]
    if D["coherencia_temporal"]["estado"] == "sin_datos":
        msg_tmp = lds_i18n.t("ed_temp_sin_dato")
        rec_tmp = lds_i18n.t("ed_rec_temp_dato")
    elif h.get("contradicciones_candidatas", 0):
        n_con = h["contradicciones_candidatas"]
        msg_tmp = lds_i18n.t("ed_temp_contrad", n=n_con)
        rec_tmp = lds_i18n.t("ed_rec_temp_contrad", n=n_con)
    else:
        msg_tmp = lds_i18n.t(
            "ed_temp_hitos", n=h.get("hitos", 0), saltos=h.get("saltos", 0)
        )
        rec_tmp = lds_i18n.t("ed_rec_temp")
    msg_tmp += _cita(D["coherencia_temporal"]["evidencia"])

    # ── coherencia espacial ──
    h = D["coherencia_espacial"]["hallazgo"]
    if D["coherencia_espacial"]["estado"] == "sin_datos":
        msg_esp = lds_i18n.t("ed_esp_sin_dato")
        rec_esp = lds_i18n.t("ed_rec_esp_dato")
    elif h.get("contradicciones_candidatas", 0):
        n_con = h["contradicciones_candidatas"]
        msg_esp = lds_i18n.t("ed_esp_contrad", n=n_con)
        rec_esp = lds_i18n.t("ed_rec_esp_contrad", n=n_con)
    else:
        msg_esp = lds_i18n.t(
            "ed_esp_lugares", n=h.get("lugares", 0), despl=h.get("desplazamientos", 0)
        )
        rec_esp = lds_i18n.t("ed_rec_esp")
    msg_esp += _cita(D["coherencia_espacial"]["evidencia"])

    # ── personajes ──
    h = D["personajes"]["hallazgo"]
    if not h.get("personajes"):
        msg_pers = lds_i18n.t("ed_pers_cero")
        rec_pers = lds_i18n.t("ed_rec_pers_cero")
    elif h["personajes"] == 1:
        p0 = pers[0] if pers else {"nombre": "?", "menciones_total": 0}
        msg_pers = lds_i18n.t(
            "ed_pers_uno", nombre=p0["nombre"], menciones=p0.get("menciones_total", 0)
        )
        rec_pers = lds_i18n.t("ed_rec_pers")
    else:
        msg_pers = lds_i18n.t("ed_pers_varios", n=h["personajes"], lista=lista_pers)
        rec_pers = lds_i18n.t("ed_rec_pers")
    conc = h.get("concentracion")
    if conc:
        msg_pers += lds_i18n.t("ed_pers_concentr", nombre=conc["nombre"])
        rec_pers = lds_i18n.t("ed_rec_pers_concentr", nombre=conc["nombre"])
    if h.get("sin_evidencia"):
        msg_pers += lds_i18n.t("ed_pers_sin_ev", lista=", ".join(h["sin_evidencia"]))
    if h.get("personajes"):
        msg_pers += lds_i18n.t("ed_pers_nota")

    # ── repeticiones ──
    h = D["repeticiones"]["hallazgo"]
    if D["repeticiones"]["puntuacion"] >= 7 or not top_rep:
        msg_rep = lds_i18n.t("ed_rep_ok")
        rec_rep = lds_i18n.t("ed_rec_rep")
    else:
        msg_rep = lds_i18n.t(
            "ed_rep_frec", lista=", ".join("%s (%d)" % (w, c) for w, c in top_rep[:4])
        )
        rec_rep = lds_i18n.t("ed_rec_rep")
    n_fr = h.get("frases_repetidas", 0)
    if n_fr:
        msg_rep += lds_i18n.t("ed_rep_frases", n=n_fr)
        if D["repeticiones"]["puntuacion"] < 6.5:
            rec_rep = lds_i18n.t("ed_rec_rep_frases", n=n_fr)

    # ── descripción ──
    h = D["descripcion"]["hallazgo"]
    msg_desc = lds_i18n.t(
        "ed_desc_orac", pct=h.get("porcentaje", 0), n=h.get("oraciones_sensoriales", 0)
    )
    msg_desc += _cita(D["descripcion"]["evidencia"])
    rec_desc = (
        lds_i18n.t("ed_rec_desc_baja", pct=h.get("porcentaje", 0))
        if D["descripcion"]["puntuacion"] < 6.5
        else lds_i18n.t("ed_rec_desc")
    )

    mensajes = {
        "ritmo": (msg_ritmo, rec_ritmo),
        "dialogo": (msg_dlg, rec_dlg),
        "estructura": (msg_est, rec_est),
        "coherencia_temporal": (msg_tmp, rec_tmp),
        "coherencia_espacial": (msg_esp, rec_esp),
        "personajes": (msg_pers, rec_pers),
        "repeticiones": (msg_rep, rec_rep),
        "descripcion": (msg_desc, rec_desc),
    }
    resultado = {}
    for k in _CLAVES_EDITORIALES:
        resultado[k] = {
            "puntuacion": D[k]["puntuacion"],
            "mensaje": mensajes[k][0],
            "recomendacion": mensajes[k][1],
            "estado": D[k]["estado"],
            "hallazgo": D[k]["hallazgo"],
            "evidencia": D[k]["evidencia"],
        }
    # contrato histórico de la interfaz y del informe: la lista de
    # personajes principales con su recuento
    resultado["personajes"]["principales"] = [
        {"nombre": p["nombre"], "menciones": p.get("menciones_total", 0)}
        for p in pers[:8]
    ]

    # ── diagnóstico global (media de los ocho indicadores) ──
    media_global = punt["global"]
    bajas = [k for k in _CLAVES_EDITORIALES if D[k]["puntuacion"] < 6.5]
    recomendaciones = [
        lds_i18n.t(
            "ed_conviene",
            clave=lds_i18n.t(_ETIQUETA_CLAVE[k]),
            texto=resultado[k]["recomendacion"],
        )
        for k in bajas
    ] or [lds_i18n.t("ed_diag_ok")]
    resultado["diagnostico_global"] = {
        "puntuacion": media_global,
        "interpretacion": lds_i18n.t("ed_diag_global", n="%.1f" % media_global),
        "recomendaciones": recomendaciones,
    }
    resultado["recomendaciones"] = recomendaciones

    # ── checklist: coherencia + auditoría + contraste IA ──
    msg_frases = (
        lds_i18n.t("ed_frases_ok")
        if not repetidas_frases
        else lds_i18n.t(
            "ed_frases_rep",
            lista="; ".join(
                "«%s…» ×%d%s" % (r["frase"][:60], r["veces"], r.get("donde", ""))
                for r in repetidas_frases[:3]
            ),
        )
    )
    checklist = [
        {
            "tema": lds_i18n.t("ed_tema_temp"),
            "estado": D["coherencia_temporal"]["estado"] == "revisar",
            "detalle": msg_tmp,
        },
        {
            "tema": lds_i18n.t("ed_tema_esp"),
            "estado": D["coherencia_espacial"]["estado"] == "revisar",
            "detalle": msg_esp,
        },
        {
            "tema": lds_i18n.t("ed_tema_pers"),
            "estado": D["personajes"]["estado"] == "revisar",
            "detalle": msg_pers,
        },
        {
            "tema": lds_i18n.t("ed_tema_frases"),
            "estado": bool(repetidas_frases),
            "detalle": msg_frases,
        },
    ]
    alertas = aud.get("alertas", [])
    if alertas:
        tipos = ", ".join(
            sorted(
                {
                    lds_i18n.t(_TIPO_AUDITORIA.get(a["tipo"], "ed_audt_otro"))
                    for a in alertas
                }
            )
        )
        det_aud = lds_i18n.t("ed_aud_alertas", n=len(alertas), tipos=tipos)
    else:
        det_aud = lds_i18n.t("ed_aud_ok")
    checklist.append(
        {"tema": lds_i18n.t("ed_tema_aud"), "estado": bool(alertas), "detalle": det_aud}
    )
    item_ia = _item_checklist_ia(ia, motivo_ia, contraste)
    if item_ia is not None:
        checklist.append(item_ia)

    # ── escenas por categoría (nombres ya traducidos) ──
    escenas_out = {}
    for clave, v in cats.items():
        reg = {
            "nombre": lds_i18n.t(v["nombre"]),
            "icono": v.get("icono", ""),
            "color": _COLOR_ESCENA.get(clave, "#90a4ae"),
            "palabras": v.get("palabras", 0),
            "numero_escenas": v.get("numero_escenas", 0),
            "porcentaje": v.get("porcentaje", 0.0),
            "capitulos": v.get("capitulos") or [],
            "evidencia": v.get("evidencia", ""),
            "metodo": v.get("metodo", ""),
            "determinada": v.get("determinada", False),
        }
        for campo in ("intervenciones", "escenas_con_marca",
                      "palabras_con_marca", "porcentaje_con_marca",
                      "capitulos_con_marca", "marcas_evidencia",
                      "capitulo_evidencia", "evidencia_es_principal",
                      "definicion", "solapamiento", "numero_escenas_principal",
                      "palabras_principal", "porcentaje_principal"):
            if campo in v:
                reg[campo] = v[campo]
        if "definicion_escena" in v:
            reg["definicion_escena"] = v["definicion_escena"]
        escenas_out[clave] = reg

    # ── resumen de capas (solo valores: los textos van por i18n) ──
    capas = {
        "documento": {
            "capitulos": mem["documento"]["total_capitulos"],
            "escenas": mem["documento"]["escenas"],
            "lineas_dialogo": mem["documento"]["lineas_dialogo"],
        },
        "linguistica": mem["linguistica"]["totales"],
        "personajes": {
            "total": len(pers),
            "principales": [
                {"nombre": p["nombre"], "menciones": p.get("menciones_total", 0)}
                for p in pers[:6]
            ],
        },
        "continuidad": {
            "hitos": len(mem["continuidad"]["hitos_temporales"]),
            "lugares": len(mem["continuidad"]["lugares"]),
            "contradicciones": len(mem["continuidad"]["contradicciones"]),
        },
        "literaria": {k: v.get("nivel") for k, v in lit.items() if isinstance(v, dict)},
        "auditoria": {
            "comprobaciones": len(aud.get("comprobaciones", [])),
            "alertas": len(alertas),
            "observaciones": aud.get("certezas", {}).get("observaciones", 0),
            "interpretaciones": aud.get("certezas", {}).get("interpretaciones", 0),
            "candidatas": aud.get("certezas", {}).get("candidatas", 0),
        },
    }
    if con_ia and IA_EDITORIAL_ACTIVADA:
        capas["ia"] = {
            "disponible": motivo_ia != "no_disponible",
            "utilizada": ia is not None,
            "puntos_contrastados": (
                len(contraste.get("puntos", [])) if contraste else 0
            ),
        }
        resultado["ia"] = ia
        resultado["contraste_ia"] = contraste
    resultado["capas"] = capas

    return {
        "estadisticas": ext,
        "editorial": resultado,
        "escenas": escenas_out,
        "repeticiones_frases": repetidas_frases,
        "checklist": checklist,
    }


# ──────────────────────────────────────────────────────────────
# Análisis literario
# ──────────────────────────────────────────────────────────────


def _legibilidad_fernandez(texto):
    """Compatibilitat: (índex, nivell traduït) amb la fórmula de
    l'idioma del text (`legibilidad.py`). El nom històric es manté
    perquè altres mòduls el criden; la fórmula ja no és sempre
    Fernández-Huerta: ca = Szigriszt-Pazos adaptada declarada,
    en = Flesch. Sense idioma determinable: (None, nivell sense dades).
    """
    try:
        import legibilidad as _leg
        r = _leg.legibilidad(texto)
    except Exception:
        return None, lds_i18n.t("niv_muy_dificil")
    nivel = r["nivel"]
    clave = {"muy_facil": "niv_muy_facil", "facil": "niv_facil",
             "algo_facil": "niv_algo_facil", "normal": "niv_normal",
             "dificil": "niv_dificil",
             "muy_dificil": "niv_muy_dificil"}.get(nivel, "niv_normal")
    return r["indice"], lds_i18n.t(clave)


def _ttr(texto):
    palabras = [w.lower() for w in _palabras(texto)]
    if not palabras:
        return 0.0
    ttr = len(set(palabras)) / len(palabras)
    if len(palabras) > 100:
        ventanas = []
        for i in range(0, len(palabras) - 100 + 1, 50):
            v = palabras[i : i + 100]
            ventanas.append(len(set(v)) / 100)
        ttr = sum(ventanas) / len(ventanas)
    return round(ttr, 3)


CATEGORIAS_LITERARIAS = {
    "Coloquialismos": (
        [
            "vale",
            "venga",
            "oye",
            "uf",
            "bah",
            "guay",
            "flipar",
            "currar",
            "tío",
            "madre mía",
        ],
        "def_coloquialismos",
    ),
    "Términos técnicos": (
        [
            "algoritmo",
            "ciberseguridad",
            "entropía",
            "neurotransmisor",
            "sinapsis",
            "latencia",
            "compilador",
            "gradiente",
        ],
        "def_tecnicismos",
    ),
    "Latinismos": (
        [
            "ad hoc",
            "a priori",
            "a posteriori",
            "carpe diem",
            "de facto",
            "in extremis",
            "in situ",
            "ipso facto",
            "mea culpa",
            "sine qua non",
            "status quo",
            "per se",
        ],
        "def_latinismos",
    ),
    "Voces cultas": (
        [
            "arcano",
            "diáfano",
            "ignoto",
            "incólume",
            "inefable",
            "inexorable",
            "lóbrego",
            "proceloso",
            "perenne",
            "subrepticio",
        ],
        "def_cultismos",
    ),
    "Expresiones idiomáticas": (
        [
            "tirar la toalla",
            "entre la espada y la pared",
            "romper el hielo",
            "dar en el clavo",
            "meter la pata",
            "estar en las nubes",
            "no pegar ojo",
            "quedarse de piedra",
            "salir por la tangente",
            "ver las estrellas",
        ],
        "def_modismos",
    ),
    "Léxico contemporáneo": (
        [
            "selfi",
            "selfie",
            "app",
            "hashtag",
            "streaming",
            "viral",
            "meme",
            "post",
            "wifi",
            "smartphone",
        ],
        "def_terminos_recientes",
    ),
}


def _duplicados_consecutivos(texto):
    """Palabras repetidas seguidas («extraño extraño», «Nada nada») y pleonasmos
    frecuentes («muy mucho», «subir arriba»): candidatos a revisar casi siempre.
    Devuelve [{texto, inicio, fin}] por aparición."""
    salida = []
    for m in re.finditer(
        r"\b([A-Za-zÁÉÍÓÚÜÑáéíóúüñ]{2,})(\s+)\1\b", texto, re.IGNORECASE
    ):
        palabra = m.group(1)
        salida.append(
            {"texto": f"{palabra} {palabra}", "inicio": m.start(), "fin": m.end()}
        )
    low = texto.lower()
    for pleo in (
        "muy mucho",
        "muy mucho menos",
        "subir arriba",
        "bajar abajo",
        "salir afuera",
        "entrar adentro",
        "el día de hoy",
        "años de edad",
        "muy bien",
        "lo único que",
    ):
        inicio = low.find(pleo)
        while inicio != -1:
            salida.append({"texto": pleo, "inicio": inicio, "fin": inicio + len(pleo)})
            inicio = low.find(pleo, inicio + 1)
    salida.sort(key=lambda d: d["inicio"])
    return salida


def _frecuentes_claras(texto, n_top=10):
    """Palabras frecuentes CLASIFICADAS, para no confundir una voz narrativa
    con un error: nombres propios (normales), palabras de andamiaje y las
    candidatas a revisar (vocabulario común repetido)."""
    tokens = _palabras(texto)
    # Una sola pasada (v2.5.2): minúsculas, capitalizadas y frecuencias.
    en_minuscula, capitalizadas = set(), set()
    freq = {}
    for w in tokens:
        baja = w.lower()
        if w[:1].islower():
            en_minuscula.add(baja)
        else:
            capitalizadas.add(baja)
        if len(baja) >= 4 and baja not in PALABRAS_FUNCIONALES:
            freq[baja] = freq.get(baja, 0) + 1
    nombres = capitalizadas - en_minuscula - PALABRAS_ANDAMIAJE

    def lista(excluir):
        return sorted(
            ((w, c) for w, c in freq.items() if c >= 3 and w not in excluir),
            key=lambda x: -x[1],
        )[:n_top]

    return {
        "candidatas": [
            {"palabra": w, "veces": c} for w, c in lista(nombres | PALABRAS_ANDAMIAJE)
        ],
        "nombres_propios": [
            {"palabra": w, "veces": c} for w, c in lista(set()) if w in nombres
        ],
    }


def analizar_literario(texto):
    """Análisis literario (v3.11.0) con motor propio y evidencia.

    Delega en `literario_analisis` (motor determinista + capa IA de
    contraste) y conserva el contrato JSON que consume la interfaz:
    `texto`, `idioma_detectado`, `categorias`, `resumen_detalle_html`,
    `leyenda_html`, `analisis_final_html`, `resumen`, `legibilidad`,
    `riqueza_lexica`, `duplicados`, `frases_repetidas`, `frecuentes`,
    `estadisticas`, `nombres_detectados` y `elementos`, más la estructura
    enriquecida que pide el rediseño (`detalle`, `indicadores`,
    `capitulos`).
    """
    res = literario_analisis.analizar(texto)
    huella = _hashlib.sha256(texto.encode("utf-8")).hexdigest()
    if len(_CACHE_LITERARIO) > 4:
        _CACHE_LITERARIO.pop(next(iter(_CACHE_LITERARIO)))
    _CACHE_LITERARIO[huella] = res
    return res


# ──────────────────────────────────────────────────────────────
# Corrección ortográfica real (pyspellchecker + reglas) con forma DetectStudio
# ──────────────────────────────────────────────────────────────

# Formas muy frecuentes que el diccionario español de pyspellchecker no incluye
EXTRA_DICCIONARIO = {
    "fue",
    "fui",
    "fuiste",
    "fuisteis",
    "fueron",
    "fueras",
    "fuéramos",
    "fuere",
    "fueren",
    "está",
    "están",
    "estás",
    "estemos",
    "esté",
    "estés",
    "estaba",
    "estabas",
    "estaban",
    "estábamos",
    "estuve",
    "estuvieron",
    "estuviéramos",
    "podemos",
    "podéis",
    "podía",
    "podías",
    "podían",
    "podíamos",
    "pueda",
    "puedas",
    "pueden",
    "puede",
    "pude",
    "pudiste",
    "pudieron",
    "había",
    "habías",
    "habían",
    "habíamos",
    "hubo",
    "hubiera",
    "hubieran",
    "hubiese",
    "hicimos",
    "hiciste",
    "hicieron",
    "hizo",
    "hacen",
    "haces",
    "hacemos",
    "dijo",
    "dijeron",
    "dijimos",
    "dijiste",
    "diga",
    "digan",
    "iré",
    "irás",
    "irá",
    "iremos",
    "irán",
    "iba",
    "ibas",
    "iban",
    "íbamos",
    "voy",
    "vas",
    "vamos",
    "van",
    "vi",
    "vio",
    "vimos",
    "vieron",
    "veía",
    "veían",
    "veíamos",
    "sé",
    "sabía",
    "sabías",
    "sabían",
    "sabemos",
    "supe",
    "supo",
    "supieron",
    "quería",
    "querías",
    "querían",
    "queremos",
    "quiso",
    "quisieron",
    "quisimos",
    "era",
    "eras",
    "eran",
    "éramos",
    "somos",
    "soy",
    "sea",
    "sean",
    "seamos",
    "seré",
    "será",
    "serán",
    "sería",
    "serían",
    "serías",
    "tengo",
    "tienes",
    "tiene",
    "tenemos",
    "tenéis",
    "tienen",
    "tenía",
    "tenías",
    "tenían",
    "teníamos",
    "tuve",
    "tuviste",
    "tuvieron",
    "tuvimos",
    "trajo",
    "trajeron",
    "trajimos",
    "traer",
    "traes",
    "trae",
    # Formas verbales que el diccionario de pyspellchecker no incluye y que
    # el corrector marcaba como faltas (cambiando el sentido del texto:
    # «Yo no save nada» ~ «Yo no nave nada»). v2.5.4.
    "save",
    "sepa",
    "sepamos",
    "sepan",
    "venga",
    "vengas",
    "vengan",
    "vengo",
    "cabe",
    "quepa",
    "cabemos",
    "halla",
    "halle",
    "hallo",
    "hayáis",
    "hayamos",
    "sabe",
    "sabes",
    "sabemos",
    "sabéis",
    "supiste",
    "cabía",
    "caiga",
    "caigas",
    "tú",
    "él",
    "mío",
    "mía",
    "suyo",
    "suya",
    "nuestro",
    "nuestra",
    "vuestro",
    "vuestra",
    "aquello",
    "cuánto",
    "cuánta",
    "cuántos",
    "cuántas",
    "quién",
    "quiénes",
    "cuál",
    "cuáles",
    "dónde",
    "acullá",
    "acá",
}

_ACENTOS = str.maketrans("áéíóúüñ", "aeiouun")


def _sin_acentos(p):
    return p.lower().translate(_ACENTOS)


def _levenshtein(a, b, limite=None):
    """Distancia con corte temprano opcional: si todas las celdas de una fila
    superan `limite`, devuelve limite+1 (quien compara solo usa <= limite, así
    que el resultado es idéntico al cálculo completo)."""
    la, lb = len(a), len(b)
    if limite is not None and abs(la - lb) > limite:
        return limite + 1
    if abs(la - lb) > 2:
        return 3
    if la == 0:
        return lb
    if lb == 0:
        return la
    prev = list(range(lb + 1))
    rango = range(1, lb + 1)
    for i in range(1, la + 1):
        ca = a[i - 1]
        cur0 = i
        cur = [cur0]
        minimo = cur0
        append = cur.append
        anterior = prev[0]
        for j in rango:
            valor = prev[j] + 1
            otra = cur[j - 1] + 1
            if otra < valor:
                valor = otra
            diag = anterior + (ca != b[j - 1])
            if diag < valor:
                valor = diag
            append(valor)
            if valor < minimo:
                minimo = valor
            anterior = prev[j]
        if limite is not None and minimo > limite:
            return limite + 1
        prev = cur
    return prev[-1]


_CACHE_SPELL = {}


def _precalentar_corrector():
    """Construye el diccionario y el índice de eliminaciones en un hilo aparte
    al arrancar: la aplicación sirve enseguida y la primera corrección espera
    (si hace falta) a que el índice esté listo, en lugar de pagar ~5 s de
    preparación delante del usuario (más en la Raspberry Pi)."""
    import threading

    listo = threading.Event()

    def _construir():
        try:
            _obtener_corrector()
        except Exception:
            pass
        finally:
            listo.set()

    threading.Thread(target=_construir, daemon=True).start()
    return listo


_INDICE_LISTO = _precalentar_corrector()


def _obtener_corrector():
    if _CACHE_SPELL:
        return _CACHE_SPELL
    try:
        from spellchecker import SpellChecker

        sp = SpellChecker(language="es")
        dic = dict(sp.word_frequency.dictionary)
    except Exception:
        dic = {}
    for w in EXTRA_DICCIONARIO:
        dic.setdefault(w, 1)
    _CACHE_SPELL["dic"] = dic
    _CACHE_SPELL["by_len"] = {}
    # (v2.5.2) cada palabra del diccionario se normaliza UNA vez: antes se
    # recalculaba _sin_acentos(c) por cada palabra analizada del texto.
    _CACHE_SPELL["by_len_norm"] = {}
    # (v2.5.7) ÍNDICE DE ELIMINACIONES: para cada palabra del diccionario se
    # guardan sus formas con un carácter borrado. Si dos palabras distan como
    # mucho 2, sus formas con una eliminación SIEMPRE coinciden (propiedad de
    # SymSpell): buscar por estas claves encuentra TODOS los candidatos
    # posibles y descarta el resto (de ~4.300 comparaciones por palabra a
    # unas pocas, con el mismo resultado final).
    del1 = {}
    for w in dic:
        clave = _sin_acentos(w)
        del1.setdefault(clave, []).append(w)
        for i in range(len(clave)):
            del1.setdefault(clave[:i] + clave[i + 1 :], []).append(w)
    _CACHE_SPELL["del1"] = del1
    for w in dic:
        _CACHE_SPELL["by_len"].setdefault(len(w), []).append(w)
        _CACHE_SPELL["by_len_norm"].setdefault(len(w), []).append((_sin_acentos(w), w))
    return _CACHE_SPELL


def corregir_ortografia(texto, idioma="es"):
    """Errores de ortografía, tildes, gramática, puntuación y repeticiones.

    v3.2.0: el criterio lingüístico vive en backend/correccion.py (léxico con
    frecuencias + reglas contextuales). Esta función queda como envoltura para
    no romper a quienes la llaman. Si el módulo no está, se degrada a una lista
    vacía: la aplicación arranca igual.
    """
    if lds_correccion is None:
        return []
    return lds_correccion.corregir(texto, idioma)


def corregir_texto(texto, modo="ortografia"):
    """Corrección automática: detecta, propone y devuelve el texto corregido.

    modo='ortografia' → ortografía, tildes, gramática, puntuación y repeticiones.
    modo='puntuacion' → SOLO puntuación (regla del proyecto: los dos análisis
    van separados, nunca mezclados ni duplicados).
    """
    if lds_correccion is None:
        return {
            "texto_corregido": texto,
            "errores": [],
            "conteo": {"errores": 0, "sugerencias": 0},
            "modo": modo,
            "estadisticas": _estadisticas(texto),
            "idioma_analizado": "es",
            "avisos": [{"codigo": "motor_ausente", "nivel": "error",
                        "mensaje": "Corrección no disponible: falta el motor de corrección; no se ha comprobado el texto."}],
            "aviso_lexico": "Corrección no disponible: falta el motor de corrección; no se ha comprobado el texto.",
            "lexico_disponible": False, "lexico_palabras": 0, "lexico_idioma": "es",
            "backend_usado": "LibraryDS (motor no disponible)",
        }
    modos = (
        ("puntuacion",)
        if modo == "puntuacion"
        else ("ortografia", "tildes", "gramatica", "puntuacion", "repeticiones")
    )
    # v4.0.4: puntuación ejecuta SOLO puntuación (antes corría todos los
    # motores y filtraba: recorrer el libro entero otra vez).
    res = lds_correccion.revisar(
        texto, "es", modos=("puntuacion",) if modo == "puntuacion" else None)
    if modo == "puntuacion":
        errores = [
            e
            for e in res["errores"]
            if e["regla"] in lds_correccion.reglas()["puntuación"]
        ]
        corregido, cambios = lds_correccion.aplicar(texto, errores)
        res = {"errores": errores, "texto_corregido": corregido, "cambios": cambios,
               "avisos": res.get("avisos", []), "aviso_lexico": res.get("aviso_lexico"),
               "lexico_disponible": res.get("lexico_disponible"),
               "lexico_palabras": res.get("lexico_palabras"),
               "lexico_idioma": res.get("lexico_idioma")}
    errores = res["errores"]
    if (
        lds_correccion_ia is not None
        and lds_correccion_ia.activo()
        and modo != "puntuacion"
    ):
        # Segunda opinión: confirma o descarta cada propuesta. Si la IA no
        # responde, los motores locales quedan intactos.
        errores, inf = lds_correccion_ia.segunda_opinion(texto, errores)
        res["texto_corregido"], res["cambios"] = lds_correccion.aplicar(texto, errores)
    return {
        "texto_corregido": res["texto_corregido"],
        "errores": errores,
        "conteo": {
            "errores": len(errores),
            "sugerencias": sum(1 for e in errores if e.get("sugerencias")),
        },
        "modo": modo,
        "estadisticas": _estadisticas(texto),
        "idioma_analizado": "es",
        "avisos": res.get("avisos", []),
        "aviso_lexico": res.get("aviso_lexico"),
        "lexico_disponible": res.get("lexico_disponible"),
        "lexico_palabras": res.get("lexico_palabras"),
        "lexico_idioma": res.get("lexico_idioma"),
        "backend_usado": "LibraryDS (léxico %s palabras + %d reglas contextuales)"
        % (
            res.get("lexico_palabras") or 0,
            sum(len(v) for v in lds_correccion.reglas().values()),
        ),
    }


# ──────────────────────────────────────────────────────────────
# Estilometría de autoría IA
# ──────────────────────────────────────────────────────────────

CONECTORES = [
    "y",
    "pero",
    "además",
    "sin embargo",
    "por lo tanto",
    "asimismo",
    "no obstante",
    "en resumen",
    "por consiguiente",
    "así que",
    "porque",
]


_CONECTORES_RE = re.compile(
    r"\b(?:" + "|".join(re.escape(c) for c in CONECTORES) + r")\b")


def _contar_conectores(texto):
    """Connectors per paraula sencera: «y» dins d'una paraula anglesa
    no és un connector castellà (Dickens: 2.307 falsos -> 0)."""
    return len(_CONECTORES_RE.findall(texto.lower()))


def _segmentar_narrativo(texto):
    """Separa narración, diálogo y estructura (auditoría v2.5.20).

    El panel de autoría contaba como «inicio de frase» elementos que no son
    narración: los 20 encabezados «Capítulo N — …» del documento de referencia
    aportaban 20 inicios repetidos, y las intervenciones de diálogo («—Sí…») se
    mezclaban con la narración. Los tres conjuntos son útiles, pero por
    separado: un encabezado no es un arranque de frase narrativa.
    Devuelve (narracion, dialogo, estructura) como listas de oraciones."""
    narracion, dialogo, estructura = [], [], []
    # Cabecera del documento: título y metadatos (antes del primer capítulo o
    # de los primeros 3 párrafos si no hay capítulos).
    lineas = (texto or "").split("\n")
    inicio_narrativo = 0
    for i, l in enumerate(lineas):
        if re.match(r"^\s*cap[íi]tulo\s+\d", l, re.I):
            inicio_narrativo = i
            break
    else:
        inicio_narrativo = min(3, len(lineas))
    for i, l in enumerate(lineas):
        if i < inicio_narrativo and l.strip():
            estructura.append(l.strip())
            continue
        if re.match(r"^\s*cap[íi]tulo\s+(\d+|[IVXLCDM]+)\b", l, re.I):
            estructura.append(l.strip())  # encabezado estructural
            continue
        for oracion in _oraciones(l):
            if not oracion.strip():
                continue
            if re.match(r"^\s*(—|–|-|\u00ab|\"|\u201c)", oracion.strip()):
                dialogo.append(oracion.strip())
            else:
                narracion.append(oracion.strip())
    return narracion, dialogo, estructura


def _dividir_bloques_texto(texto, objetivo=300, max_bloques=8):
    """Divide el texto en bloques de ~`objetivo` palabras (auditoría v2.5.20).

    Antes se dividía por CARACTERES (límite fijo de 10 000), así que un
    documento de 20 capítulos y 11 909 caracteres quedaba en 2 bloques: uno
    enorme y un resto. El criterio ahora es el número de PALABRAS y la unidad
    narrativa:
      · si el documento tiene capítulos, se agrupan capítulos consecutivos
        hasta acercarse al objetivo (nunca se parte un capítulo ni un
        párrafo por la mitad);
      · si no, se agrupan párrafos con el mismo objetivo.
    Devuelve como máximo `max_bloques` bloques."""
    texto = texto or ""
    if not texto.strip():
        return [texto]
    capitulos = _mapa_capitulos(texto)
    tramos = []
    if len(capitulos) >= 4:
        cortes = [p for p, _ in capitulos] + [len(texto)]
        tramos = [texto[a:b] for a, b in zip(cortes, cortes[1:]) if texto[a:b].strip()]
    else:
        tramos = [p for p in texto.split("\n\n") if p.strip()]
    if not tramos:
        return [texto]
    bloques, actual, palabras_actual = [], "", 0
    for tramo in tramos:
        if actual and palabras_actual + len(_palabras(tramo)) > objetivo:
            bloques.append(actual)
            actual, palabras_actual = "", 0
        actual = (actual + "\n\n" + tramo) if actual else tramo
        palabras_actual += len(_palabras(tramo))
    if actual:
        bloques.append(actual)
    if len(bloques) > max_bloques:
        # Se unen los bloques más pequeños hasta respetar el máximo, sin
        # reordenar el documento (se unen al último bloque).
        bloques.sort(key=len, reverse=True)
        grandes, pequenos = bloques[:max_bloques], bloques[max_bloques:]
        juntos = grandes[:-1] + ["\n\n".join([grandes[-1]] + pequenos)]
        bloques = [b for b in juntos if b.strip()]
    return bloques[:max_bloques] or [texto]


def _referencia_global_texto(textos):
    """Estadísticas del documento completo para que cada bloque se compare con
    el conjunto, no consigo mismo (patrón MotorAutoriaIA._referencia_global del
    antiguo DetectStudio)."""
    todas = [o for t in textos for o in _oraciones(t)]
    largos = [len(_palabras(o)) for o in todas] or [0]
    media = sum(largos) / max(1, len(largos))
    var = sum((l - media) ** 2 for l in largos) / max(1, len(largos))
    return {
        "palabras": sum(len(_palabras(t)) for t in textos),
        "oraciones": len(todas),
        "media_palabras_frase": round(media, 2),
        "desviacion_frase": round(math.sqrt(var), 2),
        "conectores": sum(_contar_conectores(t) for t in textos),
        "ttr": _ttr("\n\n".join(textos)),
    }


def analysar_autoria(texto):
    ext = _estadisticas(texto)
    oraciones = _oraciones(texto)
    burst = _burstiness(oraciones)
    low = texto.lower()
    palabras = [w.lower() for w in _palabras(texto)]
    n = max(1, len(palabras))

    # Auditoría v2.5.20: los inicios de frase se miden SOLO sobre la narración.
    # Los encabezados de capítulo y los diálogos se informan por separado (son
    # datos útiles, pero no prueban monotonía narrativa).
    narracion, dialogo, estructura = _segmentar_narrativo(texto)
    inicios = [o.split()[0].lower() for o in narracion if o.split()]
    inicios_todos = [o.split()[0].lower() for o in oraciones if o.split()]
    burst_norm = min(1.0, burst / 0.8)
    rep = 0
    for w in set(inicios):
        c = inicios.count(w)
        if c > 1 and w not in INICIADORES_COMUNES:
            rep += c
    rep_norm = min(1.0, rep / max(1, len(inicios)))
    conns = _contar_conectores(texto)
    conn_norm = min(1.0, conns / n * 12)
    ttr = _ttr(texto)
    ttr_norm = min(1.0, max(0.0, (ttr - 0.4) / 0.4))

    ia_raw = 22 + rep_norm * 34 + conn_norm * 22 - burst_norm * 26 + ttr_norm * 8
    ia_prob = int(max(4, min(94, round(ia_raw))))
    amb = int(max(0, round(32 - abs(ia_prob - 50) * 0.75)))
    hum = max(0, 100 - ia_prob - amb)
    if hum + ia_prob + amb > 100:
        hum = max(0, 100 - ia_prob - amb)

    categoria = "ia" if ia_prob >= 60 else "ambiguo" if ia_prob >= 35 else "humano"
    confianza = int(min(95, abs(ia_prob - 50) + 40))
    indicadores = {
        "variabilidad_frases": round(burst, 3),
        "riqueza_lexica_ttr": ttr,
        "inicios_repetidos": rep,
        "densidad_conectores": round(conns / n * 100, 1),
    }
    motivo = {
        "humano": lds_i18n.t("ia_motivo_humano"),
        "ia": lds_i18n.t("ia_motivo_ia"),
        "ambiguo": lds_i18n.t("ia_motivo_amb"),
    }[categoria]

    bloques = [{"categoria": k, "valor": v} for k, v in indicadores.items()]

    # ─── Explicación honesta de cada indicador ───
    explicacion = {
        "variabilidad_frases": lds_i18n.t("ia_exp_variabilidad"),
        "riqueza_lexica_ttr": lds_i18n.t("ia_exp_ttr"),
        "inicios_repetidos": lds_i18n.t("ia_exp_inicios"),
        "densidad_conectores": lds_i18n.t("ia_exp_conectores"),
    }
    limitaciones = [
        lds_i18n.t("ia_lim_1"),
        lds_i18n.t("ia_lim_2"),
        lds_i18n.t("ia_lim_3"),
        lds_i18n.t("ia_lim_4"),
    ]

    # ─── Evidencias textuales (respaldan cada indicador) ───
    evidencias = []
    inicios_agrupados = {}
    for o in narracion:
        partes = o.split()
        if not partes:
            continue
        w = partes[0].lower()
        if w not in INICIADORES_COMUNES and inicios.count(w) > 1:
            inicios_agrupados.setdefault(w, []).append(o.strip())
    for w, frases in list(inicios_agrupados.items())[:3]:
        evidencias.append(
            {
                "indicador": "inicios_repetidos",
                "texto": lds_i18n.t("ia_ev_inicios", n=len(frases), palabra=w),
                "fragmento": frases[0][:140],
            }
        )
    # Estructura y diálogo se informan aparte: son datos, no indicadores de
    # monotonía narrativa (auditoría v2.5.20).
    n_caps = sum(1 for l in estructura if re.match(r"^\s*cap[íi]tulo\s+\d", l, re.I))
    if n_caps:
        evidencias.append(
            {
                "indicador": "estructura",
                "texto": lds_i18n.t("ia_ev_caps", n=n_caps),
                "fragmento": next(
                    (
                        l
                        for l in estructura
                        if re.match(r"^\s*cap[íi]tulo\s+\d", l, re.I)
                    ),
                    "",
                ),
            }
        )
    if dialogo:
        evidencias.append(
            {
                "indicador": "dialogo",
                "texto": lds_i18n.t("ia_ev_dialogo", n=len(dialogo)),
                "fragmento": dialogo[0][:140],
            }
        )
    if evidencias:
        evidencias.append(
            {
                "indicador": "inicios_repetidos",
                "texto": lds_i18n.t("ia_ev_revisar"),
                "fragmento": None,
            }
        )
    if conns > 0:
        frase_con_conector = next(
            (
                o.strip()[:140]
                for o in oraciones
                if any(c in o.lower() for c in CONECTORES)
            ),
            None,
        )
        if frase_con_conector:
            evidencias.append(
                {
                    "indicador": "densidad_conectores",
                    "texto": lds_i18n.t("ia_ev_conectores", n=conns, m=n),
                    "fragmento": frase_con_conector,
                }
            )
    largos_frases = sorted((len(_palabras(o)) for o in oraciones), reverse=True)
    if largos_frases:
        evidencias.append(
            {
                "indicador": "variabilidad_frases",
                "texto": lds_i18n.t(
                    "ia_ev_frases",
                    a=largos_frases[-1],
                    b=largos_frases[0],
                    m=indicadores["variabilidad_frases"],
                ),
                "fragmento": None,
            }
        )

    # ─── Análisis por bloques con referencia global (documentos largos) ───
    bloques_txt = _dividir_bloques_texto(texto)
    analisis_bloques = []
    heterogeneo = False
    if len(bloques_txt) > 1:
        ref = _referencia_global_texto(bloques_txt)
        valores = []
        for i, bloque in enumerate(bloques_txt[:8], 1):
            o_b = _oraciones(bloque)
            burst_b = _burstiness(o_b)
            conn_b = sum(bloque.lower().count(c) for c in CONECTORES)
            nb = max(1, len(_palabras(bloque)))
            inicios_b = [o.split()[0].lower() for o in o_b if o.split()]
            rep_b = sum(
                inicios_b.count(w)
                for w in set(inicios_b)
                if inicios_b.count(w) > 1 and w not in INICIADORES_COMUNES
            )
            ia_b = (
                22
                + min(1.0, rep_b / max(1, len(inicios_b))) * 34
                + min(1.0, conn_b / nb * 12) * 22
                - min(1.0, burst_b / 0.8) * 26
                + min(1.0, max(0.0, (_ttr(bloque) - 0.4) / 0.4)) * 8
            )
            ia_b = int(max(4, min(94, round(ia_b))))
            valores.append(ia_b)
            analisis_bloques.append(
                {
                    "bloque": i,
                    "palabras": nb,
                    "inicio": bloque[:60].replace("\n", " "),
                    "probabilidad_ia": ia_b,
                }
            )
        if valores:
            media_b = sum(valores) / len(valores)
            disp = max(valores) - min(valores)
            if disp >= 25:
                heterogeneo = True
            analisis_bloques_resumen = {
                "bloques": len(valores),
                "media_ia": round(media_b, 1),
                "dispersion": disp,
                "referencia_global": ref,
                "heterogeneo": heterogeneo,
            }
        else:
            analisis_bloques_resumen = None
    else:
        analisis_bloques_resumen = None

    return {
        "categoria": categoria,
        "probabilidad_humano": hum,
        "probabilidad_ia": ia_prob,
        "probabilidad_ambiguo": amb,
        # Compatibilidad con la UI de LibraryDS (3 barras en el mismo orden)
        "barras": {"humano": hum, "ambiguo": amb, "ia": ia_prob},
        "confianza": confianza,
        "motivo": motivo,
        "indicadores": indicadores,
        "explicacion_indicadores": explicacion,
        "evidencias": evidencias,
        "limitaciones": limitaciones,
        "bloques": bloques,
        "analisis_bloques": analisis_bloques,
        "resumen_bloques": analisis_bloques_resumen,
        "documento_largo": len(_palabras(texto)) > 2000,
        "proveedor": lds_i18n.t("ia_proveedor"),
        "modelo_usado": "heuristica-local-v1",
        "simulado": False,
    }


# ──────────────────────────────────────────────────────────────
# Proveedor LLM opcional (Groq) para segunda opinión / consultas / traducciones
# ──────────────────────────────────────────────────────────────


def _version_local():
    """Versión real: la RAÍZ del proyecto (mismo archivo que la documentación).

    `backend/version.txt` está obsoleta (medido: 3.16.0 con la raíz en 3.19.0),
    así que se usa `ARCHIVO_VERSION`, la única fuente de verdad."""
    try:
        with open(ARCHIVO_VERSION, encoding="utf-8") as f:
            return f.read().strip() or "0.0.0"
    except Exception:
        return "0.0.0"


def groq_disponible():
    # v1.5: la clave la configura el administrador (fichero 0600) o el entorno.
    return bool(lds_auth.groq_clave())


def groq_chat(mensajes, modelo="llama-3.1-8b-instruct"):
    """Una peticion a Groq (Escritor IA, segunda opinion de autoria, consultas).

    v3.18.1, recuperando la experiencia de DetectStudio (`core/motor_ia.py`):

    - **User-Agent de navegador**: la API de Groq rechaza el de Python con 403
      de Cloudflare (documentado en `correccion_ia.py`); sin esto la
      integracion falla en silencio.
    - **`reasoning_effort` / `reasoning_format`** desactivados: no se gastan
      tokens en razonamiento oculto. Si el modelo no acepta esos campos
      (HTTP 400), se reintenta sin ellos: la respuesta correcta manda.
    - Sin chunking: las llamadas de LibraryDS son de un solo turno y con
      entrada acotada (4000 en Escritor, 6000 de contexto en consultas).
    """
    clave = lds_auth.groq_clave()
    if not clave:
        return None
    # v3.26.5 · `llama-3.1-8b-instruct` fue retirado de Groq (medido dic 2026:
    # 404 model_not_found con clave válida). Si el modelo pedido no existe, se
    # reintenta con `openai/gpt-oss-20b` (el asignado a corrección IA).
    cuerpo_base = {
        "model": modelo,
        "messages": mensajes,
        "temperature": 0.3,
        "max_tokens": 700,
        "reasoning_effort": "none",
        "reasoning_format": "hidden",
    }
    cab = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {clave}",
        "User-Agent": (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/605.1.15 (KHTML, like Gecko) "
            "Version/17.0 Safari/605.1.15"
        ),
    }
    for cuerpo in (
        cuerpo_base,
        {
            k: v
            for k, v in cuerpo_base.items()
            if k not in ("reasoning_effort", "reasoning_format")
        },
        # variante de reserva por modelo retirado (404)
        {**cuerpo_base, "model": "openai/gpt-oss-20b"},
        {
            k: v
            for k, v in {
                **cuerpo_base,
                "model": "openai/gpt-oss-20b",
            }.items()
            if k not in ("reasoning_effort", "reasoning_format")
        },
    ):
        try:
            req = urllib.request.Request(
                "https://api.groq.com/openai/v1/chat/completions",
                data=json.dumps(cuerpo).encode("utf-8"),
                headers=cab,
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=20, context=_SSL_CTX) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            return data["choices"][0]["message"]["content"]
        except urllib.error.HTTPError as e:
            if e.code == 400 and "reasoning_effort" in cuerpo:
                continue  # el modelo no acepta esos campos: sin ellos
            if e.code == 404 and cuerpo.get("model") != "openai/gpt-oss-20b":
                continue  # modelo retirado: siguiente variante
            return None
        except Exception:
            return None
    return None


# ──────────────────────────────────────────────────────────────
# Traducción (MyMemory gratuito + Groq opcional) con forma DetectStudio
# ──────────────────────────────────────────────────────────────


# Detección de idioma: capa lingüística común (backend/idiomas.py, v2.5.15).
# Si no hay señal clara devuelve None: la app pide elegir el idioma
# manualmente en lugar de inventarlo.
def _detectar_idioma(texto):
    """Idioma predominante del texto, o None (capa lingüística común, v2.5.15).

    Antes cada panel resolvía el idioma por su cuenta; ahora todos usan
    `idiomas.detectar`."""
    return idiomas.detectar(texto)["principal"]


@app.route("/api/idiomas", methods=["POST", "GET"])
def api_idiomas():
    """Análisis lingüístico del texto: idioma predominante, idiomas presentes y
    reparto por fragmentos (capa común v2.5.15).

    Lo usan Documento (resumen), Corrección (no marcar otro idioma como falta),
    Traducción (origen) y Lectura en voz alta (idioma real de cada fragmento)."""
    p = request.get_json(silent=True) or request.args
    texto = str(p.get("texto", "") or "")
    if not texto.strip():
        return jsonify(
            {"ok": False, "error": lds_i18n.t("err_no_hay_texto_analizar")}
        ), 400
    # `base` permite FIJAR el idioma predominante (elección manual del usuario
    # desde el Ribbon). Sin él, o con «auto», la capa lo detecta sola.
    base = str(p.get("base", "") or "").strip().lower() or None
    if base not in (None, "auto"):
        if base not in idiomas.PERFILES:
            base = None
    else:
        base = None
    doc = idiomas.detectar(texto)
    if base:
        doc["principal"] = base
        doc["nombre"] = lds_i18n.t("lang_" + base)
    frags = idiomas.detectar_fragmentos(texto, base)
    # v2.8.2: los nombres de idioma se muestran en el idioma de la interfaz,
    # no en el idioma detectado (el usuario debe reconocer el suyo).
    for entrada in doc.get("idiomas", []):
        codigo = entrada.get("codigo")
        if codigo:
            entrada["nombre"] = lds_i18n.t("lang_" + codigo) or entrada["nombre"]
    nombre_detectado = doc.get("nombre")
    return jsonify(
        {
            "status": "success",
            "data": {
                "ok": True,
                "principal": doc["principal"],
                "nombre": (
                    lds_i18n.t("lang_" + doc["principal"]) if nombre_detectado else None
                ),
                "idiomas": doc["idiomas"],
                "confianza": doc["confianza"],
                "muestreo": doc["muestreo"],
                "palabras": doc["palabras"],
                "reparto": idiomas.distribucion_fragmentos(texto),
                "fragmentos": [
                    {"texto": f["texto"], "codigo": f["codigo"]} for f in frags
                ],
            },
        }
    )


# Errores que MyMemory devuelve DENTRO de translatedText con estado 200:
# si se muestran al usuario parecen una traducción. Se tratan como fallo.
ERRORES_MYMEMORY = (
    "MYMEMORY WARNING",
    "IS AN INVALID",
    "INVALID SOURCE LANGUAGE",
    "QUERY LENGTH",
    "NOT A VALID",
    "NO MATCH",
)

# Límite del motor gratuito (MyMemory): antes se recortaba en silencio.
LIMITE_GRATUITO = 4000


def traducir_mymemory(texto, origen, destino):
    """Traduce con MyMemory (gratuito, sin clave).

    Devuelve (traduccion, nota_truncamiento, motivo_fallo):
    - traduccion: str si fue posible; None si no.
    - nota_truncamiento: aviso cuando el texto supera el límite gratuito
      (fase C: nunca se corta en silencio).
    - motivo_fallo: causa concreta del fallo (fase C: antes todo quedaba en
      un «None» sin explicación y el usuario solo veía un genérico).
    """
    nota = ""
    if len(texto) > LIMITE_GRATUITO:
        nota = (
            f"El texto supera los {LIMITE_GRATUITO} caracteres del motor "
            f"gratuito: se han traducido solo los primeros "
            f"{LIMITE_GRATUITO}; el resto queda sin traducir."
        )
    try:
        # Troceado en fronteras de palabra (no a mitad de una): así al unir
        # no se introducen espacios erróneos dentro de palabras.
        resto = texto[:LIMITE_GRATUITO]
        trozos, cortes_suaves = [], []
        while len(resto) > 450:
            corte = resto.rfind(" ", 0, 450)
            if corte >= 100:
                trozos.append(resto[:corte].rstrip())
                resto = resto[corte:].lstrip()
                cortes_suaves.append(True)
            else:
                trozos.append(resto[:450])
                resto = resto[450:]
                cortes_suaves.append(False)
        if resto.strip():
            trozos.append(resto)
        # Cuota ampliada OPCIONAL: MyMemory sube el límite diario si se pasa un
        # correo en &de=. No se guarda ni se inventa ningún dato: solo se usa si
        # el administador define LDS_MYMEMORY_DE en el entorno del add-on.
        de = os.environ.get("LDS_MYMEMORY_DE", "").strip()
        extra_de = f"&de={urllib.parse.quote(de)}" if ("@" in de and "." in de) else ""
        salida = []
        for trozo in trozos:
            url = (
                "https://api.mymemory.translated.net/get?q="
                + urllib.parse.quote(trozo)
                + f"&langpair={origen}|{destino}"
                + extra_de
            )
            req = urllib.request.Request(url, headers={"User-Agent": "LibraryDS/1.4"})
            try:
                with urllib.request.urlopen(req, timeout=10, context=_SSL_CTX) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
            except urllib.error.HTTPError as e:
                return None, nota, f"MyMemory respondió con error HTTP {e.code}"
            except urllib.error.URLError:
                return (
                    None,
                    nota,
                    (
                        "Sin conexión con MyMemory (red caída o "
                        "tiempo de espera agotado)"
                    ),
                )
            except Exception as e:
                return None, nota, f"Respuesta ilegible de MyMemory ({e})"
            trad = data.get("responseData", {}).get("translatedText") or ""
            estado = str(data.get("responseStatus", ""))
            if estado not in ("200", "") or any(
                e in trad.upper() for e in ERRORES_MYMEMORY
            ):
                return (
                    None,
                    nota,
                    (
                        "MyMemory rechazó la consulta (límite diario "
                        "de uso o texto no permitido)"
                    ),
                )
            salida.append(trad)
        # Unión respetando cómo se cortó: espacio solo si el corte fue en uno.
        traduccion = ""
        for i, trozo in enumerate(salida):
            if i == 0:
                traduccion = trozo
            else:
                traduccion += (" " if cortes_suaves[i - 1] else "") + trozo
        traduccion = traduccion.strip()
        return (
            (traduccion, nota, "")
            if traduccion
            else (None, nota, "MyMemory devolvió una traducción vacía")
        )
    except Exception as e:
        return None, nota, f"Error inesperado al traducir ({e})"


def analisis_traducibilidad(texto):
    low = texto.lower()
    idiomaticas = [
        f for f in CATEGORIAS_LITERARIAS["Expresiones idiomáticas"][0] if f in low
    ]
    palabras = _palabras(texto)
    media = sum(len(p) for p in palabras) / max(1, len(palabras))
    dificultad = min(
        100, int(len(idiomaticas) * 15 + media * 4 + (20 if len(palabras) > 300 else 5))
    )
    return {
        "dificultad": dificultad,
        "expresiones_idiomaticas": idiomaticas,
        "palabras": len(palabras),
        "longitud_media_palabra": round(media, 2),
        "notas": "Las expresiones idiomáticas requieren adaptación cultural."
        if idiomaticas
        else "",
    }


# ──────────────────────────────────────────────────────────────
# Asistente local de consultas
# ──────────────────────────────────────────────────────────────


def responder_consulta_local(consulta, contexto_texto):
    low = consulta.lower()
    anal = analizar_editorial(contexto_texto) if contexto_texto else None
    liter = analizar_literario(contexto_texto) if contexto_texto else None

    if any(
        k in low
        for k in [
            "resumen",
            "estadística",
            "estadistica",
            "cuántas",
            "cuantas",
            "cuenta",
        ]
    ):
        if not anal:
            return "Carga primero un documento en el panel Documento para poder analizarlo."
        e = anal["estadisticas"]
        return (
            f"Tu texto tiene {e['palabras']} palabras, {e['oraciones']} oraciones, "
            f"{e['parrafos']} párrafos y {e['palabras_unicas']} palabras únicas. "
            f"Tiempo de lectura estimado: {e['tiempo_lectura_min']} min. "
            f"Longitud media por oración: {e['longitud_media_oracion']} palabras. "
            f"Capítulos detectados: {len(e['capitulos'])}."
        )

    if "personaje" in low:
        pers = anal["editorial"]["personajes"]["principales"] if anal else []
        if not pers:
            return "No detecté nombres propios recurrentes. Si tus personajes usan apodos o solo un pronombre, pruébalo con el texto completo."
        lista = ", ".join(
            f"{p['nombre']} ({p['menciones']} menciones)" for p in pers[:5]
        )
        return f"Personajes detectados por frecuencia de aparición: {lista}."

    if "ritmo" in low or "pacing" in low:
        rit = anal["editorial"]["ritmo"] if anal else None
        if not rit:
            return "Carga un documento para evaluar el ritmo."
        consejo = (
            "El ritmo es variable y dinámico. ¡Bien!"
            if rit["puntuacion"] >= 7
            else "El ritmo es bastante uniforme. Prueba a mezclar oraciones cortas y largas para crear tensión."
        )
        return f"Ritmo: {rit['puntuacion']}/10. {rit['mensaje']} {consejo}"

    if "repet" in low:
        if not anal:
            return "Carga un documento y te diré si hay repeticiones excesivas."
        msg = anal["editorial"]["repeticiones"]["mensaje"]
        if anal["editorial"]["repeticiones"]["puntuacion"] >= 7:
            return "No detecté exceso de repeticiones significativo."
        return f"Atención a las repeticiones: {msg} Sustitúyelas por sinónimos o reorganiza las frases."

    if "legibil" in low or "difícil" in low or "facil" in low:
        if liter:
            _leg = liter["legibilidad"]
            _formula = (_leg.get("formula_etiqueta") or {}).get(
                lds_i18n.actual()) or _leg.get("formula") or ""
            return (
                f"Legibilidad: índice {_leg['indice']}/100 "
                f"({_leg['nivel']}"
                + (f", {_formula}" if _formula else "")
                + f"). Riqueza léxica: {liter['riqueza_lexica']} "
                "(0-1, más alto = más variado)."
            )
        return "Carga un documento para evaluar su legibilidad."

    if "título" in low or "titulo" in low:
        top, _ = _repetidas(contexto_texto, 6, 2) if contexto_texto else ([], 0)
        nombres = [
            p["nombre"]
            for p in (anal["editorial"]["personajes"]["principales"] if anal else [])
        ][:2]
        sugerencias = [
            f"El Jardín de {nombres[0]}" if nombres else None,
            " y ".join(w.capitalize() for w in top[:2]) if len(top) >= 2 else None,
            f"Memorias de {nombres[0]}" if len(nombres) > 1 else None,
        ]
        ids = [s for s in sugerencias if s]
        return (
            (
                "Sugerencias de título basadas en la frecuencia y los personajes: "
                + "; ".join(f'"{s}"' for s in ids[:3])
            )
            if ids
            else "Necesito más texto (palabras recurrentes o personajes) para sugerir tículos válidos."
        )

    if "dejar" in low or "sugerencia" in low or "mejorar" in low or "consejo" in low:
        if not anal:
            return "Carga un documento y podré darte recomendaciones personalizadas."
        debiles = sorted(
            (
                (k, v["puntuacion"], v["mensaje"])
                for k, v in anal["editorial"].items()
                if isinstance(v, dict) and "puntuacion" in v
            ),
            key=lambda x: x[1],
        )[:2]
        return (
            "Concentra tus esfuerzos primero en: "
            + "; ".join(f"{k.replace('_', ' ')} ({v}/10 — {d})" for k, v, d in debiles)
            + "."
        )

    if "corre" in low or "ortograf" in low:
        if not contexto_texto:
            return "Especifica el texto en el documento y ejecuta el panel Corrección; después pregúntame qué errores encontró."
        errs = corregir_ortografia(contexto_texto)
        if not errs:
            return "El análisis ortográfico no encontró errores con los criterios actuales."
        return (
            "Aspectos a revisar: "
            + "; ".join(f"{e['mensaje']}" for e in errs[:5])
            + f" ({len(errs)} hallazgos en total)."
        )

    if anal:
        debil = min(
            (
                (k, v)
                for k, v in anal["editorial"].items()
                if isinstance(v, dict) and "puntuacion" in v
            ),
            key=lambda kv: kv[1]["puntuacion"],
        )
        return (
            f"Soy el asistente local de LibraryDS. Tu texto puntúa más bajo en "
            f'"{debil[0].replace("_", " ")}" ({debil[1]["puntuacion"]}/10). '
            "Puedo darte más detalles sobre personajes, ritmo, repetición, legibilidad, "
            "títulos sugeridos o estadísticas." + f" ({debil[1]['mensaje']})"
        )
    return (
        "Escribe o carga un documento para que pueda analizarlo. Puedo responder sobre "
        "personajes, ritmo, repeticiones, legibilidad, títulos y estadísticas."
    )


# ──────────────────────────────────────────────────────────────
# Carga de documentos multi-formato
# ──────────────────────────────────────────────────────────────


def _rtf_a_texto(rtf):
    """RTF → texto sin dependencias externas: quita los grupos de encabezado
    (fonttbl, colortbl, stylesheet…), los destinos opcionales {\\*…}, las
    palabras de control y conserva los saltos de párrafo y el texto literal."""
    t = rtf
    # Grupos binarios/de nota ANTES de quitar controles: el hex de \pict
    # salía como texto y la nota quedaba inline sin marcar (forense).
    t = re.sub(r"\{\\pict\b(?:[^{}]|\{[^{}]*\})*\}", " [imagen] ", t, flags=re.I|re.S)
    t = re.sub(r"\{\\footnote\b\s*(?:\\pard\b)?", " [Nota: ", t, flags=re.I)
    # \ucN: caracteres de reserva tras \uN (0 = ninguno; antes se comía uno real)
    _uc = [1]
    m_uc = re.search(r"\\uc(\d+)", t)
    if m_uc:
        _uc[0] = max(0, min(4, int(m_uc.group(1))))
    for grupo in (
        "fonttbl",
        "colortbl",
        "stylesheet",
        "info",
        "listtable",
        "listoverridetable",
        "pntext",
        "themedata",
        "colorschememapping",
        "latentstyles",
        "datastore",
        "generatortable",
        "xmlnstbl",
        "rsidtbl",
        "mmathPr",
    ):
        t = re.sub(
            r"\{\s*\\" + grupo + r"\b(?:[^{}]|\{[^{}]*\})*\}", " ", t, flags=re.I | re.S
        )
    t = re.sub(r"\{\\\*[^{}]*(?:\{[^{}]*\}[^{}]*)*\}", " ", t, flags=re.S)
    # saltos de párrafo/tabulación (\\b para no romper \\pard, \\linea…)
    t = re.sub(r"\\par\b", "\n", t)
    t = re.sub(r"\\line\b", "\n", t)
    t = re.sub(r"\\tab\b", "\t", t)
    t = re.sub(r"\\cell\b", "\t", t)   # celda de tabla RTF
    t = re.sub(r"\\row\b", "\n", t)    # fin de fila de tabla RTF
    t = t.replace("\\~", " ").replace("\\-", "")

    # Fase C (v2.4.0): \uNNNN — entero con signo de 16 bits (RTF es UTF-16),
    # tal y como lo escribe Word para acentos y €. Antes esta palabra de
    # control se borraba con el resto y el documento PERDÍA contenido
    # («café» salía como «caf?»). El carácter que sigue a \uN es la
    # representación de reserva y se descarta (RTF 1.9.1).
    def _u_a_caracter(m):
        n = int(m.group(1))
        if n < 0:
            n += 0x10000
        return chr(n)

    if _uc[0] == 0:
        t = re.sub(r"\\u(-?\d+)", _u_a_caracter, t)
    else:
        t = re.sub(r"\\u(-?\d+)(?:\\'[0-9a-fA-F]{2}|[^\\{}\n\r ])?", _u_a_caracter, t)
    # Pares de sustitución UTF-16 (\uN\uN) → carácter astral: necesario para
    # que un RTF exportado por LibraryDS con emoji se pueda volver a leer.
    t = re.sub(
        r"[\ud800-\udbff][\udc00-\udfff]",
        lambda m: m.group(0).encode("utf-16-le", "surrogatepass").decode("utf-16-le"),
        t,
    )
    # \ansicpg65001: los \'hh consecutivos son bytes UTF-8, no cp1252
    # (decodificarlos uno a uno como cp1252 produciría «Ã©» en vez de «é»).
    if re.search(r"\\ansicpg65001\b", t, flags=re.I):

        def _hex_utf8(m):
            hexes = re.findall(r"'([0-9a-fA-F]{2})", m.group(0))
            return bytes(int(h, 16) for h in hexes).decode("utf-8", errors="replace")

        t = re.sub(r"(?:\\'[0-9a-fA-F]{2})+", _hex_utf8, t)
    t = re.sub(r"\\[a-zA-Z]+-?\d* ?", "", t)  # palabras de control
    # \'hh es cp1252 (ansi), no el carácter de control latin-1.
    t = re.sub(r"\\'([0-9a-fA-F]{2})",
               lambda m: bytes([int(m.group(1), 16)]).decode("cp1252", errors="replace"), t)
    # llaves y barras escapadas: se protegen antes de quitar las llaves RTF
    t = t.replace("\\{", "\x01").replace("\\}", "\x02").replace("\\\\", "\x03")
    t = re.sub(r"[{}]", " ", t)
    t = t.replace("\x01", "{").replace("\x02", "}").replace("\x03", "\\")
    t = re.sub(r"[ ]+", " ", t)
    t = re.sub(r" *\t *", "\t", t)
    t = re.sub(r"\n\s*\n+", "\n\n", t)
    return t.strip()


def paginas_archivo(filepath):
    """Número de páginas de un PDF, o 1 para el resto (v3.0.0).

    Lo usa la interfaz para decidir si un PDF con poco texto está escaneado.
    No modifica el fichero y no depende de ningún servicio externo."""
    if os.path.splitext(filepath)[1].lower() != ".pdf":
        return 1
    # v3.27.0: se prefiere pypdfium2 (nativo) y se cae a pypdf.
    try:
        import pypdfium2 as _pdfium

        return len(_pdfium.PdfDocument(filepath))
    except Exception:
        pass
    try:
        import pypdf

        with open(filepath, "rb") as f:
            return len(pypdf.PdfReader(f).pages)
    except Exception:
        return 1


# ── PDF: letras que el extractor separa ────────────────────────────────────
# pypdf mide la posición de cada glifo: cuando el kerning de la fuente deja un
# hueco, inserta un espacio donde no lo hay. En un manuscrito real de 1062
# páginas (medido el 09/12/2026) «No» salía como «N o», «El» como «E l»… Se
# cose UNA letra mayúscula seguida de UNA minúscula, que como palabras
# separadas casi no existe en español ni en catalán. El texto pegado a mano
# (.txt, .md) NO pasa por aquí: no se toca nunca lo que escribe el usuario.
_RE_LETRA_SUELTA = re.compile(
    r"\b([A-Z\u00c1\u00c9\u00cd\u00d3\u00da\u00dc\u00d1\u00c0\u00c8\u00cc\u00d2\u00c7])"
    r"\s+([a-z\u00e1\u00e9\u00ed\u00f3\u00fa\u00fc\u00f1\u00e0\u00e8\u00ec\u00f2\u00e7])\b"
)


def _coser_letras(texto):
    """«N o era» → «No era» (artefacto del extractor de PDF)."""
    return _RE_LETRA_SUELTA.sub(r"\1\2", texto)


class DocumentoSinTexto(Exception):
    """Documento valido y admitido, pero SIN capa de texto (v3.0.0).

    Separa dos situaciones que antes se confundian en un error:
      - el fichero esta corrupto o no se soporta -> ValueError (400 y se
        descarta el fichero);
      - el fichero es un escaneado o una imagen -> SI se admite, se guarda y
        la interfaz OFRECE el reconocimiento local en el navegador, que es el
        que sabe hacerlo sin servicios externos.
    """

    def __init__(self, motivo):
        super().__init__(motivo)
        self.motivo = motivo


# Marca de la última extracción con OCR (del hilo actual). La usa la subida para
# informar de que el texto vino del reconocimiento y no de la extracción
# convencional: sin ella el usuario no sabría qué ha pasado con su archivo.
_TL = threading.local()


def _marcar_ocr(info):
    """Registra que esta extracción usó OCR (solo afecta a este hilo)."""
    _TL.ultimo_ocr = info


def _ultimo_ocr():
    return getattr(_TL, "ultimo_ocr", None)


# Fallos del motor universal registrados para poder informarlos (nunca se
# tragan en silencio: si el orquestador no puede leer una imagen, se sabe por
# qué y se degrada al motor anterior).
_orq_error = []


# ── OCR profundo con IA multimodal (v3.9.0) ──────────────────────────────
# La lectura local es inmediata pero limitada. La capa de visión (NVIDIA Step 5
# Preview) tarda minutos en un cartel grande, así que funciona en SEGUNDO PLANO
# con progreso real visible y reanudación: la subida nunca se bloquea y el
# documento se mejora solo cuando el proceso termina.
_ORQ_JOBS = {}  # doc_id → {"estado", "doc", "listo", "hilo"}
_ORQ_CANDADO = threading.Lock()


def _orq_estado_publico(estado):
    """Copia visible del estado para la interfaz (sin datos internos)."""
    if not estado:
        return None
    return {
        k: estado.get(k)
        for k in (
            "porcentaje",
            "fase",
            "texto_fase",
            "segundos",
            "regiones_total",
            "regiones_hechas",
            "regiones_pendientes",
            "motores",
            "fin",
            "error",
            "mensaje",
            "franja",
        )
    }


def _orq_trabajo(doc_id, filepath, regiones_ia=7):
    """Proceso en segundo plano: OCR con IA multimodal sobre la imagen."""
    estado = lds_orq.nuevo_estado()
    with _ORQ_CANDADO:
        _ORQ_JOBS[doc_id]["estado"] = estado
    texto_inicial = (_doc_cargar(doc_id) or {}).get("texto") or ""
    try:
        doc = lds_orq.analizar_imagen(
            filepath, usar_ia=True, regiones_ia=regiones_ia, estado=estado
        )
        info = _doc_cargar(doc_id)
        # Solo se aplica si el texto no ha cambiado desde que se lanzó el
        # proceso: una corrección del usuario manda más que una mejora tardía.
        if (
            info is not None
            and (info.get("texto") or "") == texto_inicial
            and doc.get("texto", "").strip()
            and len(doc["texto"].strip()) > len(texto_inicial)
        ):
            # La lectura con visión es más completa: se aplica al documento y se
            # conserva la local como respaldo (trazabilidad, nunca se pierde).
            info.setdefault("texto_local", texto_inicial)
            info["texto"] = doc["texto"].strip()
            info["ocr"] = True
            info["ocr_profundo"] = True
            info["ocr_doc"] = doc
            with _ORQ_CANDADO:
                _ORQ_JOBS[doc_id]["doc"] = doc
                _ORQ_JOBS[doc_id]["listo"] = True
    except Exception as e:
        estado["error"] = "%s: %s" % (type(e).__name__, e)
        estado["fin"] = True


@app.route("/api/documents/<doc_id>/ocr/profundo", methods=["POST"])
def documento_ocr_profundo_iniciar(doc_id):
    """Arranca (o informa de) el OCR con IA multimodal de una imagen.

    Reglas, las mismas que el resto de rutas de documento:
      · el documento existe y pertenece a la sesión;
      · el fichero original en disco NO se toca;
      · si ya hay un proceso en marcha, se devuelve su estado en lugar de
        lanzar otro (nunca dos trabajos sobre el mismo fichero).
    """
    doc = _doc_cargar(doc_id)
    identidad = _identidad_sesion(_sesion_actual())
    if not doc or doc.get("usuario") != identidad:
        return jsonify({"detail": "Documento no encontrado"}), 404
    with _ORQ_CANDADO:
        ya = _ORQ_JOBS.get(doc_id)
    if ya and ya.get("estado") and not ya["estado"].get("fin"):
        return jsonify(
            {"ok": True, "en_curso": True, "estado": _orq_estado_publico(ya["estado"])}
        )
    if lds_orq is None:
        return jsonify(
            {"detail": "Motor OCR universal no disponible en este servidor"}
        ), 503
    filepath = os.path.join(app.config["UPLOAD_FOLDER"], doc.get("nombre", ""))
    if not os.path.isfile(filepath):
        return jsonify({"detail": "Archivo original no encontrado"}), 404
    with _ORQ_CANDADO:
        _ORQ_JOBS[doc_id] = {
            "estado": lds_orq.nuevo_estado(),
            "doc": None,
            "listo": False,
            "hilo": None,
        }
        hilo = threading.Thread(
            target=_orq_trabajo, args=(doc_id, filepath), daemon=True
        )
        _ORQ_JOBS[doc_id]["hilo"] = hilo
    hilo.start()
    return jsonify(
        {
            "ok": True,
            "en_curso": True,
            "estado": _orq_estado_publico(_ORQ_JOBS[doc_id]["estado"]),
        }
    )


@app.route("/api/documents/<doc_id>/ocr/profundo", methods=["GET"])
def documento_ocr_profundo_estado(doc_id):
    """Progreso real del OCR con IA: %, fase, segundos, regiones y motores."""
    doc = _doc_cargar(doc_id)
    identidad = _identidad_sesion(_sesion_actual())
    if not doc or doc.get("usuario") != identidad:
        return jsonify({"detail": "Documento no encontrado"}), 404
    with _ORQ_CANDADO:
        job = _ORQ_JOBS.get(doc_id)
    if not job:
        return jsonify(
            {
                "ok": True,
                "en_curso": False,
                "estado": None,
                "aplicado": bool(doc.get("ocr_profundo")),
            }
        )
    return jsonify(
        {
            "ok": True,
            "en_curso": not job["estado"].get("fin", True),
            "estado": _orq_estado_publico(job["estado"]),
            "aplicado": bool(doc.get("ocr_profundo")),
            "listo": bool(job.get("listo")),
        }
    )


@app.route("/api/documents/<doc_id>/ocr/profundo/aplicar", methods=["POST"])
def documento_ocr_profundo_aplicar(doc_id):
    """Aplica al documento la transcripción con IA ya terminada."""
    doc = _doc_cargar(doc_id)
    identidad = _identidad_sesion(_sesion_actual())
    if not doc or doc.get("usuario") != identidad:
        return jsonify({"detail": "Documento no encontrado"}), 404
    with _ORQ_CANDADO:
        job = _ORQ_JOBS.get(doc_id)
    if not job or not job.get("doc"):
        return jsonify(
            {
                "detail": "Todavía no hay transcripción profunda "
                "terminada para este documento"
            }
        ), 409
    doc.setdefault("texto_local", doc.get("texto", ""))
    doc["texto"] = job["doc"]["texto"].strip()
    doc["ocr"] = True
    doc["ocr_profundo"] = True
    doc["ocr_doc"] = job["doc"]
    # v4.0.3 (auditoría): la transcripción aplicada también se persiste.
    _doc_guardar(doc_id, doc)
    ext = _estadisticas(doc["texto"])
    return jsonify(
        {
            "ok": True,
            "id": doc_id,
            "word_count": ext["palabras"],
            "paragraph_count": ext["parrafos"],
            "motor": "orquestador (nvidia)",
            "regiones": job["doc"].get("regiones"),
        }
    )


def _extraer_texto_archivo(filepath, filename):
    ext = os.path.splitext(filename)[1].lower()
    if ext in (".txt", ".md"):
        with open(filepath, encoding="utf-8", errors="replace") as f:
            return f.read()
    if ext in (".csv", ".xlsx", ".ods"):
        # v3.18.0: hojas de cálculo como texto (stdlib, sin dependencias).
        # No sustituye al archivo: el original queda intacto en disco.
        import hojas

        return hojas.texto_de_hoja(filepath, ext)
    if ext == ".docx":
        # 1) python-docx si está (fidelidad de párrafos y estilos).
        texto = None
        try:
            import docx

            try:
                doc = docx.Document(filepath)
                # Orden real del cuerpo: párrafos Y tablas intercalados.
                # Antes la tabla desaparecía entera (solo doc.paragraphs).
                from docx.table import Table as _DocxTable
                from docx.text.paragraph import Paragraph as _DocxPara
                lineas = []
                for hijo in doc.element.body.iterchildren():
                    if hijo.tag.endswith("}p"):
                        txt_p = _DocxPara(hijo, doc).text
                        if txt_p.strip():
                            lineas.append(txt_p)
                    elif hijo.tag.endswith("}tbl"):
                        tabla = _DocxTable(hijo, doc)
                        for fila in tabla.rows:
                            celdas = [" ".join(p.text for p in c.paragraphs).strip()
                                      for c in fila.cells]
                            if any(celdas):
                                lineas.append("\t".join(celdas))
                for seccion in doc.sections:
                    for parte, etiqueta in ((seccion.header, "Encabezado"),
                                            (seccion.footer, "Pie")):
                        txt_parte = " ".join(p.text for p in parte.paragraphs).strip()
                        if txt_parte:
                            lineas.append("[%s: %s]" % (etiqueta, txt_parte))
                texto = "\n".join(lineas)
            except Exception:
                texto = None  # corrupto o no es un ZIP: prueba el respaldo
        except ImportError:
            pass  # sin python-docx: se usa el extractor propio (stdlib)
        if texto is not None and texto.strip():
            return texto
        # 2) Respaldo con stdlib: un .docx es un ZIP con word/document.xml.
        #    También cuando python-docx no ve texto (p. ej. solo tablas).
        #    No depende de paquetes externos.
        try:
            with zipfile.ZipFile(filepath) as z:
                info_doc = z.getinfo("word/document.xml")
                if info_doc.file_size > 64 * 1024 * 1024:
                    raise ValueError("El documento .docx contiene una parte demasiado grande.")
                xml = z.read("word/document.xml").decode("utf-8", errors="replace")
                notas_xml = ""
                if "word/footnotes.xml" in z.namelist():
                    notas_xml = z.read("word/footnotes.xml").decode("utf-8", errors="replace")
        except Exception as e:
            raise ValueError("El archivo .docx no es v\u00e1lido o est\u00e1 corrupto.")
        # Filas de tabla como línea con tabuladores antes de partir párrafos.
        xml = re.sub(r"</w:tc>\s*<w:tc\b[^>]*>", "\t", xml)
        parrafos = []
        for p in re.split(r"</w:p>|</w:tr>", xml):
            texto_p = re.sub(r"<[^>]+>", "", p)
            texto_p = (
                texto_p.replace("\u0026amp;", "\u0026")
                .replace("\u0026lt;", "<")
                .replace("\u0026gt;", ">")
                .replace("\u0026quot;", '"')
                .replace("\u0026apos;", "'")
            )
            texto_p = re.sub(r"[ ]+", " ", texto_p).strip()
            texto_p = re.sub(r" *\t *", "\t", texto_p)
            if texto_p:
                parrafos.append(texto_p)
        if notas_xml:
            for nota in re.findall(r"<w:footnote\b[^>]*>(.*?)</w:footnote>", notas_xml, flags=re.S):
                txt_nota = re.sub(r"<[^>]+>", " ", nota)
                txt_nota = re.sub(r"\s+", " ", txt_nota).strip()
                if txt_nota:
                    parrafos.append("[Nota: %s]" % txt_nota)
        if not parrafos:
            raise ValueError(
                "El documento .docx no contiene texto extraíble (¿archivo vacío?)"
            )
        return "\n".join(parrafos)
    if ext == ".pdf":
        # ── Fase C (v2.4.0): lectura con mensajes distintos según la causa.
        # Antes un único «except» convertía CUALQUIER fallo en «No se pudo
        # leer el .pdf: …», mezclando problemas del entorno (falta pypdf),
        # del archivo (corrupto) y del contenido (protegido o sin texto).
        #
        # v3.27.0 · MOTOR DE EXTRACCIÓN: se prefiere pypdfium2 (nativo, el
        # mismo que ya usa el OCR para PDF→imagen) frente a pypdf (Python
        # puro). Medido con un PDF de 300 páginas: pypdf 24,5 s frente a
        # pypdfium2 13,9 s (≈1,76× más rápido), con el mismo texto. Se
        # conserva la página-a-página en `texto_paginas`, que es lo que el
        # OCR y `_coser_letras` necesitan; si pypdfium2 no está instalado o
        # falla, se cae a pypdf (degradación elegante). Ninguno toca el
        # archivo original.
        def _leer_paginas_por_engine(engine):
            """Devuelve lista[str] con el texto de cada página, o None si no
            se pudo abrir el documento con ese engine."""
            if engine == "pdfium":
                try:
                    import pypdfium2 as _pdfium
                except ImportError:
                    return None
                try:
                    doc = _pdfium.PdfDocument(filepath)
                except Exception:
                    return None  # no se pudo abrir: se prueba pypdf
                try:
                    paginas = []
                    for pagina in doc:
                        tp = pagina.get_textpage()
                        try:
                            paginas.append(tp.get_text_bounded() or "")
                        except Exception:
                            paginas.append("")  # página ilegible → OCR
                        finally:
                            tp.close()
                    return paginas
                finally:
                    doc.close()
            # pypdf — respaldo
            try:
                from pypdf import PdfReader
            except ImportError:
                return None
            try:
                lector = PdfReader(filepath)
            except Exception:
                return None
            if getattr(lector, "is_encrypted", False):
                try:
                    abierto = lector.decrypt("")
                except Exception:
                    abierto = 0
                if not abierto:
                    return None  # protegido: mensaje claro abajo
            paginas = []
            for pagina in lector.pages:
                try:
                    paginas.append(pagina.extract_text() or "")
                except Exception:
                    paginas.append("")  # página ilegible → OCR
            return paginas

        # Motor principal: pypdfium2. Si no da páginas (no instalado, corrupto
        # o protegido), sigue pypdf; si ningún motor lee, se lanza el error.
        texto_paginas = _leer_paginas_por_engine("pdfium")
        if texto_paginas is None:
            texto_paginas = _leer_paginas_por_engine("pypdf")
        if texto_paginas == []:
            # Un motor lo abrió y contó cero páginas: no es corrupto.
            raise ValueError(
                "El PDF no tiene páginas: no hay nada que analizar. "
                "Sube una copia con contenido.")
        if not texto_paginas:
            # Distinguir protegido de corrupto si pypdf puede decirlo.
            protegido = False
            try:
                from pypdf import PdfReader as _PR
                _lec = _PR(filepath)
                protegido = bool(getattr(_lec, "is_encrypted", False))
            except Exception:
                protegido = False
            if protegido:
                raise ValueError(
                    "El PDF está protegido con contraseña: quítale la "
                    "contraseña o sube una copia sin proteger para poder "
                    "analizarlo. El archivo original no se ha modificado.")
            raise ValueError(
                "No se pudo leer el .pdf (¿está corrupto o incompleto?). "
                "Si falta el motor, instala pypdfium2 o pypdf con "
                "«pip install -r requirements.txt».")
        texto_pdf = _coser_letras("\n".join(texto_paginas))
        # Páginas sin capa de texto útil: ahí, y SOLO ahí, hace falta OCR. El
        # umbral evita reconocer páginas que solo traen un número o un pie de foto
        # (no son escaneos).
        pendientes = (
            [
                i
                for i, t in enumerate(texto_paginas)
                if len(t.strip()) < lds_ocr_local.UMBRAL_CARACTERES
            ]
            if lds_ocr_local
            else []
        )
        if pendientes:
            # PDF escaneado o MIXTO (algunas páginas con texto, otras no).
            # v3.1.0: primero el OCR local del servidor (RapidOCR + pypdfium2, todo
            # por pip y sin red). COMPLEMENTA a pypdf: las páginas que ya tenían
            # texto se quedan como están, así el texto reconocido nunca se duplica.
            res = lds_ocr_local.reconocer_paginas(filepath, pendientes)
            if res["ok"] and res["texto_por_pagina"]:
                for idx, texto_rec in res["texto_por_pagina"].items():
                    texto_paginas[idx] = texto_rec
                texto_pdf = "\n".join(texto_paginas).strip()
                _marcar_ocr(
                    {
                        "motor": res["motor"],
                        "paginas": res["paginas_procesadas"],
                        "duracion_s": res["duracion_s"],
                    }
                )
            elif (
                lds_orq is not None
                and lds_orq.pdf_renderizable(filepath)
                and not res["paginas_procesadas"]
            ):
                # v3.27.2: solo si RapidOCR NO llegó a procesar nada (no
                # instalado, sin configurar…). Si PROCESÓ las páginas
                # pendientes y no encontró texto (p. ej. una portada que es
                # solo imagen), no hay nada que recuperar: caer aquí re-leería
                # el PDF ENTERO con Tesseract (129 s medidos con un libro de
                # 389 páginas y una sola portada sin texto) para devolver
                # texto que luego se descarta. Las páginas que RapidOCR
                # vio y dejó vacías son texto vacío de verdad.
                # v3.9.0 (histórico): RapidOCR no ha podido. El motor
                # universal renderiza cada página y la lee
                # con Tesseract y su reconstrucción de regiones y columnas: el
                # mismo pipeline que con una foto, porque una página escaneada
                # ES una imagen.
                try:
                    r_pdf = lds_orq.analizar_pdf(filepath)
                except Exception as e:
                    r_pdf = {"ok": False}
                    _orq_error.append("analizar_pdf: %s" % e)
                if r_pdf.get("ok") and r_pdf.get("texto_por_pagina"):
                    for idx, texto_rec in r_pdf["texto_por_pagina"].items():
                        # Solo se rellena lo que estaba VACÍO: una página con
                        # texto corto pero real (un pie de foto, un número) ya
                        # lo leyó pypdf, y el reconocido nunca debe sustituirlo.
                        if (
                            idx < len(texto_paginas)
                            and idx in pendientes
                            and not texto_paginas[idx].strip()
                        ):
                            texto_paginas[idx] = texto_rec
                    texto_pdf = "\n".join(texto_paginas).strip()
                    _marcar_ocr(
                        {
                            "motor": "orquestador (tesseract, PDF)",
                            "paginas": r_pdf.get("paginas"),
                            "duracion_s": r_pdf.get("segundos"),
                            "regiones": r_pdf.get("regiones"),
                        }
                    )
        if not texto_pdf.strip():
            # No hay texto en NINGUNA página: escaneado total, o el OCR no pudo o
            # no está disponible. Se intenta Stirling PDF, como estaba, y si
            # tampoco, el documento se admite sin texto para el OCR del navegador.
            texto_ocr = lds_stirling.ocr_si_disponible(filepath)
            if texto_ocr and texto_ocr.strip():
                _marcar_ocr(
                    {
                        "motor": "stirling",
                        "paginas": len(pendientes),
                        "duracion_s": None,
                    }
                )
                return texto_ocr
            raise DocumentoSinTexto(
                "El .pdf no contiene texto extraíble: parece un PDF escaneado "
                "sin capa de texto. Con el OCR local del navegador (v3.0.0) se "
                "puede reconocer aquí mismo, sin enviar el archivo a ningún "
                "servidor."
            )
        return texto_pdf
    if ext in IMAGEN_EXT or ext in HEIC_EXT:
        return _texto_de_imagen(filepath, filename)
    if ext == ".rtf":
        with open(filepath, encoding="utf-8", errors="replace") as f:
            raw = f.read()
        return _rtf_a_texto(raw)
    if ext == ".odt":
        # v3.24.0: por párrafos reales (antes se leía tirando etiquetas: una
        # sola línea y con metadatos). Si el módulo nuevo falla, se vuelve al
        # lector antiguo: nunca se pierde la capacidad de leer un ODT.
        import formatos_texto

        try:
            return formatos_texto.texto_de_documento(filepath, ext)
        except Exception:
            with zipfile.ZipFile(filepath) as z:
                xml = z.read("content.xml").decode("utf-8", errors="replace")
            texto = re.sub(r"<[^>]+>", " ", xml)
            return re.sub(r"\s+", " ", texto).strip()
    if ext in (".epub", ".pptx", ".odp"):
        # v3.24.0: EPUB (libros), PPTX y ODP (presentaciones) como texto,
        # con biblioteca estándar: el mismo camino que hojas.py para las hojas
        # de cálculo. El archivo original no se modifica.
        import formatos_texto

        return formatos_texto.texto_de_documento(filepath, ext)
    if ext in (".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".webp", ".heic"):
        # v3.0.4: el reconocimiento de imágenes lo hace SIEMPRE el navegador.
        # Antes se intentaba aquí con un tesseract del sistema y ese camino
        # provocaba dos defectos reales: (a) donde no existía tesseract la
        # carga fallaba con «OCR no disponible: instala tesseract», y (b) donde
        # sí existía, la subida se quedaba 30-90 s procesando en el servidor.
        # Ninguna de las dos es la experiencia prometida (local, inmediata y
        # sin dependencias), así que el servidor se limita a guardar el
        # original y a devolver necesita_ocr.
        raise DocumentoSinTexto(
            "La imagen no tiene texto incrustado: se reconocerá en el "
            "navegador con el OCR local (v3.0.4)."
        )
    raise ValueError(f"Formato no soportado: {ext}")


def _texto_de_imagen(filepath, filename):
    """Imagen suelta: OCR directo (v3.8.0).

    No se intenta ninguna extracción convencional porque una foto no lleva texto
    incrustado: se va directo al motor. El original se conserva intacto en el
    servidor, la misma regla que con los PDF.

    v3.9.0: el motor universal (`ocr_orquestador`) se intenta PRIMERO: detecta
    las regiones de texto, las agrupa en columnas, reconoce el idioma de cada
    una y las transcribe, en lugar de devolver una cadena plana de palabras
    sueltas. Devuelve el texto y deja el documento estructurado en
    `_ultimo_ocr()['doc']` para que los módulos posteriores conserven la
    organización y la información espacial.
    """
    ext = os.path.splitext(filename)[1].lower()

    # 1. HEIC/HEIF: solo si el servidor trae el complemento.
    if ext in HEIC_EXT and not _heic_disponible():
        raise ValueError(
            "Este servidor no puede abrir fotos en formato HEIC/HEIF (el de las "
            "fotos del iPhone). Convier la foto a JPG o PNG, o pide al "
            "administrador que instale el componente «pillow-heif»."
        )

    # 2. Comprobar que la imagen se puede abrir, con mensaje concreto si no.
    try:
        from PIL import Image

        with Image.open(filepath) as im:
            im.load()
    except Exception as e:
        raise ValueError(
            "No se pudo abrir la imagen %s (¿está corrupta o en una variante que "
            "este servidor no lee?): %s" % (ext, e)
        )

    # 3. Motor OCR universal (multimotor, local primero). Sin IA: es la lectura
    #    inmediata y fiable; la capa de visión se puede pedir después con
    #    /ocr/profundo, que progresa en segundo plano sin bloquear la subida.
    if lds_orq is not None:
        doc = None
        try:
            doc = lds_orq.analizar_imagen(filepath, usar_ia=False)
        except Exception as e:
            doc = None
            _orq_error.append("%s: %s" % (type(e).__name__, e))
        if doc and doc.get("texto", "").strip():
            _marcar_ocr(
                {
                    "motor": "orquestador (%s)"
                    % ", ".join(doc.get("motores") or ["local"]),
                    "paginas": 1,
                    "duracion_s": doc.get("segundos"),
                    "doc": doc,
                    "regiones": doc.get("regiones", 0),
                    "idiomas": sorted({b["idioma"] for b in doc["bloques"]}),
                }
            )
            return doc["texto"].strip()

    # 4. OCR del servidor (RapidOCR). Degrada solo si el motor no está.
    if lds_ocr_local:
        res = lds_ocr_local.reconocer_imagen(filepath)
        if res.get("ok") and res.get("texto", "").strip():
            _marcar_ocr(
                {
                    "motor": res.get("motor"),
                    "paginas": res.get("paginas_procesadas"),
                    "duracion_s": res.get("duracion_s"),
                }
            )
            return res["texto"].strip()
        if res.get("omitido") or res.get("errores"):
            texto = lds_stirling.ocr_si_disponible(filepath)
            if texto and texto.strip():
                _marcar_ocr({"motor": "stirling", "paginas": 1, "duracion_s": None})
                return texto.strip()

    # 5. Sin texto reconocible: el documento se admite para el OCR del navegador.
    raise DocumentoSinTexto(
        "La imagen no contiene texto reconocible (o el OCR del servidor no está "
        "disponible). Puedes reconocerla con el OCR local del navegador, que "
        "funciona sin enviar el archivo a ningún servicio."
    )


def _buscar_tesseract():
    """Localiza tesseract incluso bajo launchd (PATH mínimo)."""
    for ruta in (
        "/usr/local/bin/tesseract",
        "/opt/homebrew/bin/tesseract",
        "/usr/bin/tesseract",
    ):
        if os.path.isfile(ruta) and os.access(ruta, os.X_OK):
            return ruta
    path_completo = os.environ.get("PATH", "") + ":/usr/local/bin:/opt/homebrew/bin"
    return shutil.which("tesseract", path=path_completo)


# ── Imágenes sueltas (v3.8.0) ────────────────────────────────────────────
# Una foto de un cartel o una captura de pantalla no tienen «capa de texto» que
# extraer: la imagen ES el documento, así que van directas al OCR del servidor.
IMAGEN_EXT = (
    ".png",
    ".jpg",
    ".jpeg",
    ".tif",
    ".tiff",
    ".jp2",
    ".j2k",
    ".j2c",
    ".webp",
    ".bmp",
    ".gif",
    ".ppm",
    ".pgm",
)

# HEIC/HEIF (el formato de las fotos del iPhone) necesita `pillow_heif`: si no
# está instalado se avisa con el motivo concreto en lugar de un error genérico.
HEIC_EXT = (".heic", ".heif")


def _heic_disponible():
    """¿Se puede leer HEIC en este servidor? No lanza."""
    try:
        import pillow_heif  # noqa: F401

        return True
    except Exception:
        return False


DOCUMENTOS = {}
DOCUMENTOS = {}  # memoria: id → {texto, nombre, usuario}  (usuario = dueño)

# ── v3.27.3 · PERSISTENCIA DE DOCUMENTOS EN DISCO ──────────────────────
# Los documentos ya no viven SOLO en memoria del worker (antes: un libro de
# 480 KB se quedaba en RAM para siempre, y con pocos usuarios gordos el
# worker llegaba a 1,3 GB que nunca se liberaban). Ahora el TEXTO se guarda
# en disco junto al original (uploads/<nombre>.texto.json) y la memoria es
# solo una caché de lectura.
#
# Reglas:
#   · Cada escritura va a disco Y a la caché; cada lectura primera va a disco.
#   · CADUCIDAD: los documentos con más de DOC_CADUCIDAD_DIAS sin tocarse se
#     purgan al arrancar. El borrador del usuario vive en su dispositivo
#     (localStorage); esto es la copia de servidor para multi-dispositivo.
#   · LÍMITE por usuario: DOC_MAX_POR_USUARIO documentos; al pasarse se
#     borran primero los más viejos (solo los propios, nunca los de otro).
import json as _json_docs
import glob as _glob_docs

DOC_CADUCIDAD_DIAS = 30
DOC_MAX_POR_USUARIO = 40


def _ruta_texto_doc(nombre_disco):
    """Ruta del JSON de texto asociado a un archivo subido."""
    return os.path.join(
        app.config["UPLOAD_FOLDER"], (nombre_disco or "") + ".texto.json"
    )


def _doc_guardar(doc_id, doc):
    """Guarda el documento en disco y lo deja cacheado. Nunca lanza."""
    try:
        with _ORQ_CANDADO:
            DOCUMENTOS[doc_id] = doc
        if doc.get("nombre"):
            datos = {
                "id": doc_id,
                "texto": doc.get("texto") or "",
                "nombre": doc.get("nombre") or "",
                "original": doc.get("original") or "",
                "usuario": doc.get("usuario") or "",
                "cuando": time.strftime("%Y-%m-%d %H:%M:%S"),
                # v4.0.3 (auditoría): el texto OCR y su estructura también
                # se persisten; antes vivían solo en la caché y un reinicio
                # devolvía el documento sin el reconocimiento.
                "ocr": bool(doc.get("ocr")),
                "ocr_profundo": bool(doc.get("ocr_profundo")),
                "ocr_doc": doc.get("ocr_doc"),
                "texto_local": doc.get("texto_local") or "",
            }
            _tmp = _ruta_texto_doc(doc["nombre"]) + ".tmp"
            with open(_tmp, "w", encoding="utf-8") as f:
                _json_docs.dump(datos, f, ensure_ascii=False)
            os.chmod(_tmp, 0o600)
            os.replace(_tmp, _ruta_texto_doc(doc["nombre"]))
            _doc_purgar_usuario(doc.get("usuario") or "")
    except Exception:
        pass  # sin persistencia la sesión sigue en memoria


def _doc_cargar(doc_id):
    """Devuelve el documento desde caché o disco, o None si no existe."""
    with _ORQ_CANDADO:
        doc = DOCUMENTOS.get(doc_id)
    if doc is not None:
        return doc
    doc = _doc_cargar_sin_cache(doc_id)
    if doc is not None:
        with _ORQ_CANDADO:
            DOCUMENTOS[doc_id] = doc
    return doc


def _doc_cargar_sin_cache(doc_id):
    """Busca el documento en disco sin reanimar la caché."""
    try:
        for ruta in _glob_docs.glob(
            os.path.join(app.config["UPLOAD_FOLDER"], "*.texto.json")
        ):
            try:
                with open(ruta, encoding="utf-8") as f:
                    datos = _json_docs.load(f)
            except Exception:
                continue
            if datos.get("id") == doc_id:
                return {
                    "texto": datos.get("texto") or "",
                    "nombre": datos.get("nombre") or "",
                    "original": datos.get("original") or "",
                    "usuario": datos.get("usuario") or "",
                    "ocr": bool(datos.get("ocr")),
                    "ocr_profundo": bool(datos.get("ocr_profundo")),
                    "ocr_doc": datos.get("ocr_doc"),
                    "texto_local": datos.get("texto_local") or "",
                }
    except Exception:
        pass
    return None


def _doc_borrar_archivos(nombre_disco):
    """Borra el JSON de texto Y el fichero original (v4.0.3, auditoría).

    Antes la purga solo retiraba el .texto.json y el original quedaba
    huérfano en disco para siempre (79 MB acumulados en producción).
    Solo nombres base dentro de la carpeta de subidas, nunca rutas."""
    base = os.path.basename(nombre_disco or "")
    if not base:
        return
    for ruta in (
        _ruta_texto_doc(base),
        os.path.join(app.config["UPLOAD_FOLDER"], base),
    ):
        try:
            os.remove(ruta)
        except OSError:
            pass
    _reg = globals().get("PROPIETARIOS_ARCHIVOS")
    if isinstance(_reg, dict):
        _reg.pop(base, None)  # en la purga de arranque aún puede no existir


def _doc_borrar(doc_id):
    """Borra de memoria y disco (texto y original). True si existía."""
    with _ORQ_CANDADO:
        doc = DOCUMENTOS.pop(doc_id, None)
    if not doc:
        doc = _doc_cargar_sin_cache(doc_id)
    if doc and doc.get("nombre"):
        _doc_borrar_archivos(doc["nombre"])
    return doc is not None


def _doc_purgar_usuario(usuario):
    """Límite de documentos por usuario: borra los más viejos del dueño."""
    if not usuario:
        return
    try:
        propios = []
        for ruta in _glob_docs.glob(
            os.path.join(app.config["UPLOAD_FOLDER"], "*.texto.json")
        ):
            try:
                with open(ruta, encoding="utf-8") as f:
                    datos = _json_docs.load(f)
            except Exception:
                continue
            if datos.get("usuario") == usuario:
                propios.append((ruta, datos.get("cuando") or "", datos))
        if len(propios) <= DOC_MAX_POR_USUARIO:
            return
        propios.sort(key=lambda x: x[1])  # más viejos primero
        exceso = len(propios) - DOC_MAX_POR_USUARIO
        for ruta, _cuando, datos in propios[:exceso]:
            # v4.0.3: fuera también el original, no solo el texto.
            _doc_borrar_archivos(datos.get("nombre") or os.path.basename(ruta)[: -len(".texto.json")])
            with _ORQ_CANDADO:
                DOCUMENTOS.pop(datos.get("id") or "", None)
    except Exception:
        pass


def _doc_purgar_caducados():
    """Purga documentos con más de DOC_CADUCIDAD_DIAS sin escribirse."""
    limite = time.time() - DOC_CADUCIDAD_DIAS * 86400
    try:
        for ruta in _glob_docs.glob(
            os.path.join(app.config["UPLOAD_FOLDER"], "*.texto.json")
        ):
            try:
                if os.path.getmtime(ruta) < limite:
                    try:
                        with open(ruta, encoding="utf-8") as f:
                            datos = _json_docs.load(f)
                        with _ORQ_CANDADO:
                            DOCUMENTOS.pop(datos.get("id") or "", None)
                    except Exception:
                        pass
                    # v4.0.3: la caducidad borra texto Y original.
                    _doc_borrar_archivos(
                        os.path.basename(ruta)[: -len(".texto.json")]
                    )
            except OSError:
                continue
    except Exception:
        pass


# Purga inicial al arrancar el módulo.
try:
    _doc_purgar_caducados()
except Exception:
    pass

# ── fin persistencia de documentos ────────────────────────────────────

# v3.26.0: HTML maquetado por documento (vista Original), cacheado en memoria
# mientras vive el proceso: se regenera si el fichero cambia y se pierde al
# reiniciar sin coste real (un libro se maqueta una vez, no en cada flechazo).
_MAQUETAS = {}

# Propietario de cada fichero servido por /archivos/<nombre>: los documentos
# subidos y las imágenes generadas/analizadas pertenecen a la identidad que los
# creó. Sin este registro, cualquier sesión podría leer ficheros de otra
# identidad conociendo el nombre de disco (aislamiento, v2.2.0).
PROPIETARIOS_ARCHIVOS = {}  # nombre de disco -> usuario propietario

# v4.0.3 (auditoría): el registro de propietarios se persiste en disco
# (antes solo en memoria: tras un reinicio, cualquier sesión que conociera
# el nombre podía descargar el fichero de otra identidad). Fichero oculto
# dentro de la carpeta de datos; /archivos/ nunca lo sirve (ver abajo).
_RUTA_PROPIETARIOS = os.path.join(
    app.config["UPLOAD_FOLDER"], ".propietarios.json"
)


def _propietarios_cargar():
    try:
        with open(_RUTA_PROPIETARIOS, encoding="utf-8") as f:
            datos = _json_docs.load(f)
        if isinstance(datos, dict):
            PROPIETARIOS_ARCHIVOS.update(
                {str(k): str(v) for k, v in datos.items() if v}
            )
    except Exception:
        pass  # sin registro previo: se parte de cero, como antes


_PROP_CANDADO = threading.Lock()


def _registrar_propietario(nombre, dueno):
    if not nombre or not dueno:
        return
    with _PROP_CANDADO:
        PROPIETARIOS_ARCHIVOS[nombre] = dueno
        try:
            _tmp = _RUTA_PROPIETARIOS + ".tmp"
            with open(_tmp, "w", encoding="utf-8") as f:
                _json_docs.dump(PROPIETARIOS_ARCHIVOS, f, ensure_ascii=False)
            os.chmod(_tmp, 0o600)
            os.replace(_tmp, _RUTA_PROPIETARIOS)
        except Exception:
            pass  # en memoria sigue registrado para esta sesión


def _propietarios_guardar():
    with _PROP_CANDADO:
        try:
            _tmp = _RUTA_PROPIETARIOS + ".tmp"
            with open(_tmp, "w", encoding="utf-8") as f:
                _json_docs.dump(PROPIETARIOS_ARCHIVOS, f, ensure_ascii=False)
            os.chmod(_tmp, 0o600)
            os.replace(_tmp, _RUTA_PROPIETARIOS)
        except Exception:
            pass


_propietarios_cargar()


def _nombre_unico(nombre_original):
    """Nombre de disco único (uuid + nombre saneado): dos usuarios pueden
    subir ficheros con el mismo nombre sin sobrescribirse."""
    import uuid
    from werkzeug.utils import secure_filename

    base = secure_filename(nombre_original or "archivo") or "archivo"
    return f"{uuid.uuid4().hex[:12]}_{base}"


@app.route("/api/documents/upload", methods=["POST"])
def upload():
    try:
        if "file" not in request.files:
            return jsonify({"detail": "No se encontró archivo"}), 400
        file = request.files["file"]
        if file.filename == "":
            return jsonify({"detail": "No se seleccionó archivo"}), 400
        ses = _sesion_actual()
        dueno = _identidad_sesion(ses) or "anonimo"
        nombre_disco = _nombre_unico(file.filename)
        filepath = os.path.join(app.config["UPLOAD_FOLDER"], nombre_disco)
        file.save(filepath)
        sin_texto = None
        _TL.ultimo_ocr = None
        try:
            texto = _extraer_texto_archivo(filepath, nombre_disco)
        except DocumentoSinTexto as e:
            # v3.0.0: el fichero es válido pero no trae texto (escaneado o
            # imagen). Se ADMITE y se guarda con texto vacío: la interfaz
            # ofrecerá el OCR local en el navegador, que no envía el archivo
            # a ningún servicio. El original queda intacto para poder
            # reconocerlo cuando el usuario acepte.
            texto = ""
            sin_texto = e.motivo
        except Exception:
            # el fichero temporal se retira para no dejar basura en disco
            try:
                os.remove(filepath)
            except OSError:
                pass
            raise
        doc_id = f"doc-{int(time.time())}-{random.randint(1000, 9999)}-{uuid.uuid4().hex[:6]}"
        info_ocr = _ultimo_ocr()
        _doc_guardar(doc_id, {
            "texto": texto,
            "nombre": nombre_disco,
            "original": file.filename,
            "usuario": dueno,
            "ocr": bool(info_ocr),
        })
        _registrar_propietario(nombre_disco, dueno)
        ext = _estadisticas(texto)
        respuesta = {
            "id": doc_id,
            "original_filename": file.filename,
            "archivo": nombre_disco,
            "word_count": ext["palabras"],
            "paragraph_count": ext["parrafos"],
            "page_count": paginas_archivo(filepath),
        }
        if info_ocr:
            # El texto viene (en parte) del reconocimiento: se dice con qué motor y
            # cuánto tardó, para que el usuario sepa qué ha pasado con su archivo.
            respuesta["ocr"] = True
            respuesta["motor"] = info_ocr.get("motor")
            respuesta["ocr_paginas"] = info_ocr.get("paginas")
            respuesta["ocr_duracion_s"] = info_ocr.get("duracion_s")
            # v3.9.0: el motor universal devuelve el documento reconstruido
            # (regiones, idiomas, posición). Se guarda con el documento para que
            # los módulos posteriores conserven la organización del original.
            if info_ocr.get("doc"):
                _doc_cargar(doc_id)["ocr_doc"] = info_ocr["doc"]
                _doc_guardar(doc_id, _doc_cargar(doc_id))
                respuesta["ocr_regiones"] = info_ocr.get("regiones", 0)
                respuesta["ocr_idiomas"] = info_ocr.get("idiomas", [])
                if len(info_ocr["doc"].get("bloques", [])) > 1:
                    # Vale la pena ofrecer la pasada con IA multimodal (visión):
                    # hay estructura que la lectura local no puede resolver.
                    if lds_orq is not None and lds_orq.nvidia_disponible():
                        respuesta["ocr_profundo"] = True
        if sin_texto:
            # La interfaz necesita saber por qué no hay texto para ofrecer el
            # OCR con el mensaje adecuado (y NO es un fallo de carga).
            respuesta["necesita_ocr"] = True
            respuesta["motivo_sin_texto"] = sin_texto
        return jsonify(respuesta)
    except RequestEntityTooLarge:
        # Se relanza: la maneja el gestor global con mensaje claro y 413.
        raise
    except ValueError as e:
        return jsonify({"detail": str(e)}), 400
    except Exception as e:
        return jsonify({"detail": str(e)}), 500


@app.route("/api/documents/<doc_id>/ocr", methods=["POST"])
def documento_ocr(doc_id):
    """Guarda el texto reconocido por OCR EN EL NAVEGADOR (v3.0.0).

    El reconocimiento se hace en el dispositivo del usuario (tesseract.js):
    el documento NO viaja a ningún servicio. Aquí solo se deposita el texto
    resultante en el documento que esa misma identidad subió, para que los
    módulos de siempre (Corrección, Traducción, Literario, Editorial) trabajen
    con él por la vía habitual.

    Reglas:
      · el documento tiene que existir y pertenecer a la sesión (misma regla
        que /text: nunca se confirma la existencia de un documento ajeno);
      · el fichero original en disco NO se toca: se sustituye únicamente el
        texto asociado al documento;
      · se guarda el número de palabras para que el contador coincida.
    """
    doc = _doc_cargar(doc_id)
    identidad = _identidad_sesion(_sesion_actual())
    if not doc or doc.get("usuario") != identidad:
        return jsonify({"detail": "Documento no encontrado"}), 404
    try:
        data = request.get_json(silent=True) or {}
    except Exception:
        return jsonify({"detail": "Cuerpo no válido"}), 400
    texto = str(data.get("texto", "") or "")
    if len(texto) > MAX_TEXTO_ANALISIS:
        return jsonify(
            {
                "detail": lds_i18n.t(
                    "err_texto_demasiado_largo",
                    limite=f"{MAX_TEXTO_ANALISIS:,}".replace(",", "."),
                )
            }
        ), 413
    doc["texto"] = texto
    doc["ocr"] = True
    # v4.0.3 (auditoría): persistir en disco, no solo en la caché.
    _doc_guardar(doc_id, doc)
    ext = _estadisticas(texto)
    return jsonify(
        {
            "ok": True,
            "id": doc_id,
            "word_count": ext["palabras"],
            "paragraph_count": ext["parrafos"],
            "ocr": True,
        }
    )


@app.route("/api/documents/<doc_id>/maqueta")
def documento_maqueta(doc_id):
    """El documento TAL COMO ES: HTML con su formato (v3.26.0).

    No sustituye a la lectura en texto: es la vista «Original». El HTML se
    genera con `maquetar` (biblioteca estándar, sin dependencias) a partir del
    fichero guardado, y se cachea por documento mientras vive la sesión: un
    libro se maqueta una vez, no en cada flechazo.
    """
    doc = _doc_cargar(doc_id)
    identidad = _identidad_sesion(_sesion_actual())
    if not doc or doc.get("usuario") != identidad:
        return jsonify({"detail": "Documento no encontrado"}), 404
    nombre = doc.get("nombre") or ""
    ruta = os.path.join(app.config["UPLOAD_FOLDER"], nombre)
    if not os.path.isfile(ruta):
        return jsonify({"detail": "Archivo original no encontrado"}), 404
    ext = os.path.splitext(nombre)[1].lower()
    cache = _MAQUETAS.get(doc_id)
    if cache and cache[0] == ext and cache[1] == os.path.getmtime(ruta):
        return Response(cache[2], mimetype="text/html; charset=utf-8")
    try:
        import maquetar

        html = maquetar.html_de_documento(ruta, ext)
    except ValueError as e:
        # Formato sin maquetador todavía: se dice cuál, no un «no se pudo».
        return jsonify({"detail": str(e), "formato": ext}), 415
    except Exception as e:
        return jsonify({"detail": f"No se pudo maquetar: {e}"}), 500
    _MAQUETAS[doc_id] = (ext, os.path.getmtime(ruta), html)
    return Response(html, mimetype="text/html; charset=utf-8")


@app.route("/api/documents/<doc_id>/tabla")
def documento_tabla(doc_id):
    """Las hojas de cálculo TAL COMO SON: cuadrícula con sus celdas (v3.27.0).

    Inspirado en «Mceld» de MSoft. Para `.xlsx`, `.ods` y `.csv` devuelve cada
    hoja como una tabla (lista de filas de celdas) en lugar de texto plano:
    la vista «Original» de estos formatos se pinta como cuadrícula.
    Misma lectura y límites que `hojas.texto_de_hoja` (stdlib, sin
    dependencias, nunca toca el fichero original).
    """
    doc = _doc_cargar(doc_id)
    identidad = _identidad_sesion(_sesion_actual())
    if not doc or doc.get("usuario") != identidad:
        return jsonify({"detail": "Documento no encontrado"}), 404
    nombre = doc.get("nombre") or ""
    ext = os.path.splitext(nombre)[1].lower()
    if ext not in (".csv", ".xlsx", ".ods"):
        return jsonify(
            {"detail": f"Este formato no se ve como tabla: {ext}", "formato": ext}
        ), 415
    ruta = os.path.join(app.config["UPLOAD_FOLDER"], nombre)
    if not os.path.isfile(ruta):
        return jsonify({"detail": "Archivo original no encontrado"}), 404
    try:
        import hojas

        hojas_vista = hojas.filas_de_hoja(ruta, ext)
    except ValueError as e:
        return jsonify({"detail": str(e), "formato": ext}), 422
    except Exception as e:
        return jsonify({"detail": f"No se pudo leer la tabla: {e}"}), 500
    return jsonify({"hojas": hojas_vista, "formato": ext})


@app.route("/api/documents/<doc_id>/text")
def document_text(doc_id):
    doc = _doc_cargar(doc_id)
    identidad = _identidad_sesion(_sesion_actual())
    # Propiedad comprobada en el BACKEND sin excepciones de rol: cada
    # documento pertenece a la identidad que lo subió y un documento de otro
    # usuario responde como inexistente (404) para no confirmar que existe ni
    # revelar su contenido. El administrador NO tiene acceso global: ninguna
    # función administrativa (usuarios, claves, proveedores IA, estado) lee
    # contenido de documentos, por lo que el acceso total era una excepción
    # innecesaria (v2.2.0). La administración de usuarios sigue intacta.
    if not doc or doc.get("usuario") != identidad:
        return jsonify({"detail": "Documento no encontrado"}), 404
    return jsonify({"text": doc["texto"], "id": doc_id, "filename": doc["nombre"]})


# ──────────────────────────────────────────────────────────────
# Exportación del documento activo: DOCX, PDF, TXT y RTF
# (motores y degradación en backend/exportadores.py)
# ──────────────────────────────────────────────────────────────


@app.route("/api/exportar", methods=["POST"])
def api_exportar():
    p = request.get_json(silent=True) or {}
    formato = str(p.get("formato", "")).lower().lstrip(".")
    texto = str(p.get("texto", "") or "")
    html = p.get("html") or None
    titulo = _limpiar_titulo(p.get("titulo") or "documento")
    doc_id = str(p.get("doc_id") or "")

    # v3.26.0 · EXPORTACIÓN EXACTA: si se pide el mismo formato que el fichero
    # original, se entrega el original byte a byte. Convertir un DOCX a DOCX
    # solo puede perder formato; el original es la única versión sin pérdida.
    if doc_id and formato in (
        "original",
        "docx",
        "odt",
        "pdf",
        "epub",
        "pptx",
        "odp",
        "xlsx",
        "ods",
        "rtf",
        "txt",
        "md",
        "csv",
        "png",
        "jpg",
        "jpeg",
    ):
        doc = _doc_cargar(doc_id)
        identidad = _identidad_sesion(_sesion_actual())
        if doc and doc.get("usuario") == identidad:
            nombre = doc.get("nombre") or ""
            ext_original = os.path.splitext(nombre)[1].lower().lstrip(".")
            pide_original = formato == "original" or formato == ext_original
            if pide_original:
                ruta = os.path.join(app.config["UPLOAD_FOLDER"], nombre)
                if os.path.isfile(ruta):
                    with open(ruta, "rb") as f:
                        datos = f.read()
                    extension = ext_original or formato
                    base = _limpiar_titulo(
                        p.get("titulo") or doc.get("original") or "documento"
                    )
                    respuesta = app.response_class(
                        datos, mimetype=_mime_de(extension), direct_passthrough=True
                    )
                    respuesta.headers["Content-Disposition"] = (
                        f'attachment; filename="{_nombre_ascii(base, extension)}"; '
                        f"filename*=UTF-8''{urllib.parse.quote(base)}.{extension}"
                    )
                    respuesta.headers["Content-Length"] = str(len(datos))
                    # Que el navegador no lo saque de una caché vieja.
                    respuesta.headers["Cache-Control"] = "no-store"
                    return respuesta

    if formato not in (
        "txt",
        "rtf",
        "docx",
        "odt",
        "html",
        "csv",
        "xlsx",
        "ods",
        "png",
        "pdf",
    ):
        return jsonify(
            {
                "detail": f"Formato no soportado: {formato}. "
                "Usa txt, rtf, docx, odt, html, csv, xlsx, "
                "ods, png o pdf."
            }
        ), 400
    if not texto.strip() and not str(html or "").strip():
        return jsonify({"detail": "No hay contenido que exportar"}), 400

    try:
        import exportadores

        datos, mime, extension = exportadores.exportar(formato, texto, html, titulo)
    except ValueError as e:
        return jsonify({"detail": str(e)}), 400
    except Exception as e:
        return jsonify({"detail": f"No se pudo exportar: {e}"}), 500

    # Nombre de descarga: ASCII seguro + RFC 5987 para acentos.
    base = re.sub(r'[\\/:*?"<>|\r\n]+', " ", titulo).strip() or "documento"
    ascii_base = (
        base.encode("ascii", "replace").decode("ascii").replace(" ", "_")
    ) or "documento"
    respuesta = app.response_class(datos, mimetype=mime)
    respuesta.headers["Content-Disposition"] = (
        f'attachment; filename="{ascii_base}.{extension}"; '
        f"filename*=UTF-8''{urllib.parse.quote(base)}.{extension}"
    )
    respuesta.headers["Content-Length"] = str(len(datos))
    return respuesta


def _mime_de(extension):
    """Tipo MIME para la descarga (el original en su formato)."""
    return {
        "pdf": "application/pdf",
        "docx": "application/vnd.openxmlformats-"
        "officedocument.wordprocessingml.document",
        "odt": "application/vnd.oasis.opendocument.text",
        "epub": "application/epub+zip",
        "pptx": "application/vnd.openxmlformats-officedocument.presentationml."
        "presentation",
        "odp": "application/vnd.oasis.opendocument.presentation",
        "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "ods": "application/vnd.oasis.opendocument.spreadsheet",
        "rtf": "application/rtf",
        "txt": "text/plain; charset=utf-8",
        "md": "text/markdown; charset=utf-8",
        "csv": "text/csv; charset=utf-8",
        "png": "image/png",
        "jpg": "image/jpeg",
        "jpeg": "image/jpeg",
    }.get(extension, "application/octet-stream")


def _nombre_ascii(base, extension):
    """Nombre de descarga en ASCII seguro (el nombre real va en filename*)."""
    seguros = re.sub(r'[\\/:*?"<>|\r\n]+', " ", base).strip() or "documento"
    ascii_base = seguros.encode("ascii", "replace").decode("ascii").replace(" ", "_")
    return "%s.%s" % (ascii_base or "documento", extension)


def _limpiar_titulo(titulo):
    base = re.sub(r"[\x00-\x1f\x7f]", " ", str(titulo or ""))
    base = re.sub(r"\s+", " ", base).strip()
    return (base or "documento")[:120]


# ──────────────────────────────────────────────────────────────
# Validación de entradas de los motores de análisis (v2.2.1)
# ──────────────────────────────────────────────────────────────

# Un manuscrito largo (novela de ~300.000 palabras, 1,8 MB) entra con holgura.
# Por encima, el coste de los motores deja de ser razonable para una petición
# web: se responde con un mensaje claro en lugar de dejar la petición colgada
# (y el servidor ocupado) durante minutos.
MAX_TEXTO_ANALISIS = 2_000_000


def _texto_peticion(datos, campo="texto", limite=MAX_TEXTO_ANALISIS):
    """Valida el texto de una petición de análisis.

    Devuelve (texto, error):
      · texto  -> cadena comprobada (vacía si no hay texto que procesar).
      · error  -> mensaje claro si el tipo no es cadena o se pasa del límite.

    Antes, un valor que no era cadena (dict, lista, número) llegaba a los
    motores y provocaba un 500 con un mensaje interno de Python; ahora se
    responde 400 con un mensaje comprensible (v2.2.1)."""
    valor = datos.get(campo)
    if valor is None:
        return "", None
    if not isinstance(valor, str):
        return "", "El texto debe ser una cadena de caracteres"
    if len(valor) > limite:
        return "", (
            "El texto es demasiado largo para analizarlo de una vez "
            f"(límite {limite // 1000} mil caracteres, unas 300 000 "
            "palabras). Divídelo en partes y analiza cada parte por "
            "separado."
        )
    return valor, None


# ──────────────────────────────────────────────────────────────
# Rutas de análisis (compatibles LibraryDS + claves tipo DetectStudio)
# ──────────────────────────────────────────────────────────────


@app.route("/health")
def health():
    return jsonify({"status": "ok", "version": _version()})


@app.route("/languages")
def languages():
    return jsonify(
        {
            "status": "success",
            "data": {
                "idiomas": [
                    {"codigo": c, "nombre": n}
                    for c, n in [
                        ("es", "Español"),
                        ("en", "English"),
                        ("ca", "Català"),
                        ("eu", "Euskera"),
                        ("gl", "Galego"),
                        ("pt", "Português"),
                        ("fr", "Français"),
                        ("de", "Deutsch"),
                        ("it", "Italiano"),
                        ("ja", "日本語"),
                        ("zh", "中文"),
                        ("ar", "العربية"),
                        ("ru", "Русский"),
                        ("ko", "한국어"),
                        ("hi", "Hindi"),
                        ("nl", "Nederlands"),
                        ("sv", "Svenska"),
                        ("tr", "Türkçe"),
                        ("pl", "Polski"),
                        ("vi", "Tiếng Việt"),
                        ("id", "Indonesian"),
                        ("th", "ไทย"),
                        ("fi", "Suomi"),
                        ("da", "Dansk"),
                        ("cs", "Čeština"),
                        ("he", "עברית"),
                    ]
                ]
            },
        }
    )


@app.route("/analyze", methods=["POST"])
def analyze():
    try:
        data = request.get_json(silent=True) or {}
        texto, error = _texto_peticion(data)
        if error:
            return jsonify({"error": error}), 400
        if not texto.strip():
            return jsonify({"error": lds_i18n.t("err_no_hay_texto_analizar")}), 400
        # la interfaz pide el contraste con IA; las baterías no lo piden
        con_ia = bool(data.get("ia")) and IA_EDITORIAL_ACTIVADA
        return jsonify(
            {"status": "success", "data": analizar_editorial(texto, con_ia=con_ia)}
        )
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/analyze_ia", methods=["POST"])
def analyze_editorial_ia():
    """Contraste editorial con NVIDIA Step 5, en segundo plano.

    El análisis local ya está publicado cuando la interfaz llama aquí; este
    endpoint devuelve solo el resultado de la IA (cacheado por contenido) para
    añadirlo al panel sin bloquear. Si la IA falla, se devuelve el motivo y el
    análisis local sigue intacto.
    """
    try:
        data = request.get_json(silent=True) or {}
        texto, error = _texto_peticion(data)
        if error or not texto.strip():
            return jsonify(
                {"error": error or lds_i18n.t("err_no_hay_texto_analizar")}
            ), 400
        if not IA_EDITORIAL_ACTIVADA:
            return jsonify(
                {
                    "status": "success",
                    "ia": None,
                    "motivo": "desactivada",
                    "checklist": None,
                }
            )
        if not editorial_analisis.ia_editorial_disponible():
            return jsonify(
                {
                    "status": "success",
                    "ia": None,
                    "motivo": "no_disponible",
                    "checklist": _item_checklist_ia(None, "no_disponible", None),
                }
            )
        huella = _hashlib.sha256(texto.encode("utf-8")).hexdigest()
        # v3.14.1: lanza si hace falta, responde ya, y sigue el estado del
        # trabajo (pendiente → en_proceso → completado | fallo).
        datos = _ia_atender("editorial", huella, texto, editorial_analisis.ia_editorial)
        if datos["estado"] == "en_proceso":
            return jsonify(dict(datos, checklist=None, contraste_ia=None))
        if datos["estado"] == "fallo":
            return jsonify(
                dict(
                    datos,
                    contraste_ia=None,
                    checklist=_item_checklist_ia(None, datos.get("motivo"), None),
                )
            )
        contraste = None
        cacheado = datos.get("ia")
        if cacheado is not None:
            # el motor local puede no estar en caché: se calcula (con su caché)
            local = _CACHE_EDITORIAL.get(huella)
            if local is None:
                analizar_editorial(texto)
                local = _CACHE_EDITORIAL.get(huella)
            if local is not None:
                contraste = editorial_analisis.contrastar_con_ia(
                    {"literaria": local["lit"], "memoria": local["mem"]}, cacheado
                )
        return jsonify(
            dict(
                datos,
                contraste_ia=contraste,
                checklist=_item_checklist_ia(cacheado, None, contraste),
            )
        )
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/literario", methods=["POST"])
def literario():
    try:
        data = request.get_json(silent=True) or {}
        texto, error = _texto_peticion(data)
        if error:
            return jsonify({"error": error}), 400
        if not texto.strip():
            return jsonify({"error": lds_i18n.t("err_no_hay_texto_literario")}), 400
        return jsonify({"status": "success", "data": analizar_literario(texto)})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/literario_ia", methods=["POST"])
def analizar_literario_ia():
    """Contraste literario con NVIDIA Step 5, en segundo plano (v3.11.0).

    Misma arquitectura que `/analyze_ia`: el analisis local ya esta publicado
    y este endpoint solo anade la lectura de la IA (cacheada por contenido).
    Si la IA falla o no esta, el analisis local sigue intacto.
    """
    try:
        data = request.get_json(silent=True) or {}
        texto, error = _texto_peticion(data)
        if error or not texto.strip():
            return jsonify(
                {"error": error or lds_i18n.t("err_no_hay_texto_analizar")}
            ), 400
        if not IA_LITERARIA_ACTIVADA:
            return jsonify({"status": "success", "ia": None, "motivo": "desactivada"})
        if not literario_analisis.ia_literaria_disponible():
            return jsonify({"status": "success", "ia": None, "motivo": "no_disponible"})
        huella = _hashlib.sha256(texto.encode("utf-8")).hexdigest()
        # v3.14.1: lanza si hace falta, responde ya y sigue el estado del
        # trabajo (pendiente -> en_proceso -> completado | fallo).
        datos = _ia_atender("literario", huella, texto, literario_analisis.ia_literaria)
        if datos["estado"] == "en_proceso":
            return jsonify(dict(datos, contraste_ia=None))
        if datos["estado"] == "fallo":
            return jsonify(dict(datos, contraste_ia=None))
        contraste = None
        cacheado = datos.get("ia")
        if cacheado is not None:
            local = _CACHE_LITERARIO.get(huella)
            if local is None:
                local = literario_analisis.analizar(texto)
            contraste = literario_analisis.contrastar_con_ia(local, cacheado)
        return jsonify(dict(datos, contraste_ia=contraste))
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/correccion", methods=["POST"])
def correccion():
    try:
        data = request.get_json(silent=True) or {}
        texto, error = _texto_peticion(data)
        if error:
            return jsonify({"error": error}), 400
        modo = data.get("modo", "ortografia")
        if not isinstance(modo, str):
            modo = "ortografia"
        if not texto.strip():
            return jsonify({"error": lds_i18n.t("err_no_hay_texto_corregir")}), 400
        return jsonify({"status": "success", "data": corregir_texto(texto, modo)})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/analyze-ia", methods=["POST"])
def analyze_ia():
    try:
        data = request.get_json(silent=True) or {}
        texto, error = _texto_peticion(data)
        if error:
            return jsonify({"error": error}), 400
        if not texto.strip():
            return jsonify({"error": lds_i18n.t("err_no_hay_texto_ia")}), 400
        resultado = analysar_autoria(texto)

        if groq_disponible() and data.get("usar_groq"):
            prompt = (
                "Evalúa si el siguiente texto parece escrito por IA o humano. "
                'Responde SOLO JSON: {"categoria":"humano|ambiguo|ia",'
                '"ia":0-100,"comentario":"..."}\n\n' + texto[:3000]
            )
            resp = groq_chat([{"role": "user", "content": prompt}])
            if resp:
                try:
                    m = re.search(r"\{[^}]+\}", resp, re.S)
                    j = json.loads(m.group(0))
                    resultado["segunda_opinion_groq"] = {
                        "categoria": j.get("categoria", ""),
                        "ia": int(j.get("ia", 0)),
                        "comentario": j.get("comentario", ""),
                    }
                    resultado["modelo_usado"] = (
                        "llama-3.1-8b-instant (Groq) + heurística"
                    )
                except Exception:
                    pass
        # ── Capa de calidad «No AI Slop» (v3.17.0) ──────────────────────
        # Segunda pasada LOCAL sobre los textos del informe: corta relleno,
        # puntualiza atribuciones y cifras no fundamentadas en el documento y
        # conserva todo lo válido. No llama a ningún motor IA (coste cero) y
        # si falla, el informe original se presenta tal cual.
        try:
            import calidad_ia as _calidad

            resultado, calidad = _calidad.revisar_informe(
                resultado, texto, lds_i18n.actual()
            )
            resultado["calidad"] = calidad
        except Exception:
            resultado["calidad"] = {"revisado": False, "cambios": 0, "hallazgos": []}
        return jsonify({"status": "success", "data": resultado})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/traducir", methods=["POST"])
def traducir():
    """Traducción contextual en segundo plano (v3.15.0).

    Motor por capas (backend/traductor.py): LLM contextual (idiamática,
    registro, lenguas clásicas) con reserva gratuita honesta (MyMemory).
    El trabajo sigue la máquina de estados de v3.14.1: la petición responde
    YA («en_proceso») y el frontal sondea mientras el servidor diga que el
    trabajo sigue activo. El resultado se cachea por
    (texto, origen, destino, instrucciones, glosario).
    """
    try:
        data = request.get_json(silent=True) or {}
        texto, error = _texto_peticion(data)
        if error:
            return jsonify({"error": error}), 400
        texto_original = (texto or "").strip()
        origen = str(data.get("origen", "auto") or "auto")[:12]
        destino = str(data.get("destino", "en") or "en")[:12]
        instrucciones = str(data.get("instrucciones", "") or "")[:2000].strip()
        glosario = str(data.get("glosario", "") or "")[:4000].strip()
        motor = str(data.get("motor", "auto") or "auto")[:16].lower()
        if motor not in ("auto", "apertium", "argos", "llm", "gratuito"):
            motor = "auto"
        if not texto:
            return jsonify({"error": "No hay texto para traducir"}), 400
        if destino not in traductor.IDIOMAS:
            return jsonify(
                {"error": "Idioma de destino no soportado: %s" % destino}
            ), 400
        if origen != "auto" and origen not in traductor.IDIOMAS:
            return jsonify({"error": "Idioma de origen no soportado: %s" % origen}), 400

        # v4.0.4: detección y validación PREVIAS, antes de lanzar nada.
        # Un castellano detectado como latín (o un par sin motor) se avisa
        # al instante y se muestra el idioma detectado para poder corregirlo
        # en el selector «De», sin esperar minutos a un error.
        detectado = None
        if origen == "auto":
            detectado = traductor.detectar_idioma(texto_original)
            if not detectado:
                return jsonify({
                    "status": "success", "estado": "aviso",
                    "motivo": "No se ha podido detectar el idioma de origen: elígelo en el selector «De» y vuelve a traducir.",
                    "mensaje": "No se ha podido detectar el idioma de origen: elígelo en el selector «De» y vuelve a traducir.",
                })
            origen = detectado
        if origen == destino:
            return jsonify({
                "status": "success", "estado": "aviso",
                "idioma_origen": origen, "idioma_detectado": bool(detectado),
                "motivo": "El idioma de origen (%s) y el de destino son el mismo: cambia uno de los dos selectores." % origen,
                "mensaje": "El idioma de origen (%s) y el de destino son el mismo: cambia uno de los dos selectores." % origen,
            })
        _ok_par, _motivo_par = traductor.validar_par(origen, destino, motor)
        if not _ok_par:
            return jsonify({
                "status": "success", "estado": "fallo",
                "idioma_origen": origen, "idioma_detectado": bool(detectado),
                "motivo": _motivo_par, "mensaje": _motivo_par,
            })

        # Clave de trabajo: el contenido Y la configuración. Un mismo texto a
        # destinos distintos (o con otras instrucciones) son trabajos distintos.
        huella = _hashlib.sha256(
            json.dumps(
                [texto, origen, destino, instrucciones, glosario], ensure_ascii=False
            ).encode("utf-8")
        ).hexdigest()

        def _trabajo(texto=None, timeout=300):
            r = traductor.traducir(
                texto_original,
                origen,
                destino,
                instrucciones=instrucciones,
                glosario=glosario,
                motor_forzado=motor,
                timeout=timeout,
                progreso=lambda h, t, parcial="": _ia_progreso(
                    "traduccion", huella, h, t, parcial
                ),
            )
            return r, None

        datos = _ia_atender("traduccion", huella, texto, _trabajo)
        estado = datos.get("estado")
        if estado == "en_proceso":
            return jsonify(dict(datos, idioma_origen=origen,
                                idioma_destino=destino,
                                idioma_detectado=bool(detectado)))
        if estado == "fallo":
            return jsonify(dict(datos, mensaje=datos.get("motivo")))
        r = datos.get("ia") or {}
        # las claves internas del orquestador (_fallo_*) no viajan al cliente
        limpio = {k: v for k, v in r.items() if not k.startswith("_")}
        if r.get("estado") == "aviso":
            return jsonify(dict(datos, **limpio))
        if r.get("estado") != "completado":
            motivo = (
                limpio.get("motivo") or datos.get("motivo") or "no se pudo traducir"
            )
            fusion = dict(datos)
            fusion.update({k: v for k, v in limpio.items() if k not in fusion})
            fusion["estado"] = "fallo"
            fusion["motivo"] = motivo
            fusion["mensaje"] = motivo
            return jsonify(fusion)
        # Respuesta completada: la traducción y sus explicaciones al descubierto.
        return jsonify(dict(datos, **r))
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/traducir/motores", methods=["GET", "POST"])
def traducir_motores():
    """Qué motor se usaría y qué idiomas hay (para la interfaz)."""
    p = request.get_json(silent=True) or request.args
    origen = str(p.get("origen", "auto") or "auto")[:12]
    destino = str(p.get("destino", "en") or "en")[:12]
    instrucciones = str(p.get("instrucciones", "") or "")[:2000].strip()
    try:
        resumen = traductor.resumen_motor(origen, destino, instrucciones)
        try:
            import motor_argos

            resumen["argos"] = motor_argos.resumen()
            resumen["clasicos"] = motor_clasicos.estado()
        except Exception as e:  # noqa
            resumen["argos"] = {"operativo": False, "detalle": str(e)[:80]}
            resumen["clasicos"] = {}
        return jsonify({"status": "success", "data": resumen})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/consultar", methods=["POST"])
def consultar():
    try:
        data = request.get_json(silent=True) or {}
        consulta = data.get("consulta", "")
        contexto = data.get("contexto", "")
        if not isinstance(consulta, str):
            consulta = ""
        if not isinstance(contexto, str):
            contexto = ""
        consulta = consulta.strip()
        contexto = contexto.strip()
        _, error_contexto = _texto_peticion(
            {"texto": contexto}, limite=MAX_TEXTO_ANALISIS
        )
        if error_contexto:
            return jsonify({"error": error_contexto}), 400
        if not consulta:
            return jsonify({"error": "Consulta vacía"}), 400

        # v3.20.0: failover automático (decisión D-032). Se intenta la cadena
        # configurada en `cadena_ia` — FreeLLMAPI propio → Groq → local — y el
        # primero que responde gana. Un proveedor caído o sin cuota nunca
        # bloquea la consulta: el asistente local es el suelo garantizado.
        import cadena_ia
        import flm_admin

        msgs = [
            {
                "role": "system",
                "content": "Eres el asistente literario de LibraryDS. Respondes en español, "
                "de forma concisa y práctica sobre el texto del usuario.",
            }
        ]
        if contexto:
            msgs.append(
                {"role": "system", "content": "Texto del usuario:\n" + contexto[:6000]}
            )
        msgs.append({"role": "user", "content": consulta})

        intentos = []
        for nombre in cadena_ia.a_intentar(usar_groq=bool(data.get("usar_groq"))):
            t0 = time.time()
            if nombre == "freeinference":
                # v3.26.5 · FreeInference (GLM 5.3 Flash, 1M ctx, gratuito):
                # primera opción de la cadena. Lee el contexto COMPLETO del
                # documento (1M tokens), algo que Groq/FreeLLMAPI no garantizan.
                try:
                    clave_fi = cadena_ia._clave_freeinference()
                    url_fi = cadena_ia._url_freeinference()
                    modelo_fi = cadena_ia._modelo_freeinference()
                    cuerpo_fi = {
                        "model": modelo_fi,
                        "messages": msgs,
                        "max_tokens": 1400,
                        "temperature": 0.3,
                        # GLM-5.3 razona (reasoning_content) y a veces dejaba
                        # el content VACIO con max_tokens bajos: el endpoint
                        # lo tomaba por fallo y saltaba al router, que sin
                        # claves de proveedor respondia «451 models skipped»
                        # (18/12/2026). Con estos dos campos responde texto
                        # normal, igual que hace SkateDS.
                        "reasoning_effort": "none",
                        "reasoning_format": "hidden",
                    }
                    req_fi = urllib.request.Request(
                        url_fi + "/chat/completions",
                        data=json.dumps(cuerpo_fi).encode("utf-8"),
                        headers={
                            "Content-Type": "application/json",
                            "Authorization": "Bearer " + clave_fi,
                            # Cloudflare rechaza el UA de Python-urllib con
                            # HTTP 403 (error 1010, medido): se usa el de un
                            # navegador, igual que ya se hace con Groq.
                            "User-Agent": (
                                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                                "AppleWebKit/605.1.15 (KHTML, like Gecko) "
                                "Version/17.0 Safari/605.1.15"
                            ),
                        },
                        method="POST",
                    )
                    with urllib.request.urlopen(
                        req_fi, timeout=60, context=_SSL_CTX
                    ) as r_fi:
                        datos_fi = json.loads(r_fi.read().decode("utf-8"))
                    resp = (datos_fi.get("choices") or [{}])[0].get("message", {}).get(
                        "content"
                    ) or None
                    modelo = modelo_fi
                except urllib.error.HTTPError as e_fi:
                    resp = None
                    modelo = None
                    ultimo_http = e_fi.code
                except Exception:
                    resp = None
                    modelo = None
                    ultimo_http = 0
                intentos.append(
                    {
                        "proveedor": "FreeInference (%s)" % modelo_fi,
                        "ok": bool(resp),
                        "ms": int((time.time() - t0) * 1000),
                        "detalle": None
                        if resp
                        else (
                            "HTTP %s" % ultimo_http if ultimo_http else "sin respuesta"
                        ),
                    }
                )
                if resp:
                    return jsonify(
                        {
                            "status": "success",
                            "data": {
                                "respuesta": resp,
                                "modelo_usado": modelo,
                                "proveedor": "FreeInference (primera opción)",
                                "intentos": intentos,
                            },
                        }
                    )
            elif nombre == "runcomputer":
                # v3.26.6 · Runcomputer (DeepSeek V4.1 Flash 1017, GRATUITO):
                # segunda opción de la cadena. Visión + tools incluidos,
                # coste 0; respaldo cuando FreeInference se queda sin cuota.
                resp = None
                modelo = None
                ultimo_http = 0
                try:
                    clave_rc = cadena_ia._clave_runcomputer()
                    url_rc = cadena_ia._url_runcomputer()
                    modelo_rc = cadena_ia._modelo_runcomputer()
                    if not clave_rc:
                        raise RuntimeError("sin clave")
                    cuerpo_rc = {
                        "model": modelo_rc,
                        "messages": msgs,
                        "max_tokens": 1400,
                        "temperature": 0.3,
                    }
                    req_rc = urllib.request.Request(
                        url_rc + "/chat/completions",
                        data=json.dumps(cuerpo_rc).encode("utf-8"),
                        headers={
                            "Content-Type": "application/json",
                            "Authorization": "Bearer " + clave_rc,
                            "User-Agent": (
                                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                                "AppleWebKit/605.1.15 (KHTML, like Gecko) "
                                "Version/17.0 Safari/605.1.15"
                            ),
                        },
                        method="POST",
                    )
                    with urllib.request.urlopen(
                        req_rc, timeout=60, context=_SSL_CTX
                    ) as r_rc:
                        datos_rc = json.loads(r_rc.read().decode("utf-8"))
                    resp = (datos_rc.get("choices") or [{}])[0].get("message", {}).get(
                        "content"
                    ) or None
                    modelo = modelo_rc
                except urllib.error.HTTPError as e_rc:
                    resp = None
                    modelo = None
                    ultimo_http = e_rc.code
                except Exception:
                    resp = None
                    modelo = None
                    ultimo_http = 0
                intentos.append(
                    {
                        "proveedor": "Runcomputer (%s)" % modelo_rc,
                        "ok": bool(resp),
                        "ms": int((time.time() - t0) * 1000),
                        "detalle": None
                        if resp
                        else (
                            "HTTP %s" % ultimo_http if ultimo_http else "sin respuesta"
                        ),
                    }
                )
                if resp:
                    return jsonify(
                        {
                            "status": "success",
                            "data": {
                                "respuesta": resp,
                                "modelo_usado": modelo,
                                "proveedor": "Runcomputer (gratuito)",
                                "intentos": intentos,
                            },
                        }
                    )
            elif nombre == "freellmapi":
                # candidatos: el catálogo puede traer modelos caducados
                # (medido: 410 upstream); se itera hasta que uno viva.
                resp = None
                modelo = None
                ultimo_http = None
                candidatos = flm_admin.modelos_para_chat(
                    limite=4, funcion="consultas_imagen"
                )
                for cand in candidatos:
                    estado, datos_flm, _ = flm_admin.peticion(
                        "/v1/chat/completions",
                        {"model": cand, "messages": msgs, "max_tokens": 700},
                        token=flm_admin.token_unificado(),
                        timeout=35,
                    )
                    ultimo_http = estado
                    if estado == 200:
                        try:
                            resp = datos_flm["choices"][0]["message"]["content"]
                        except Exception:
                            resp = None
                    if resp:
                        modelo = cand
                        break
                    if estado not in (404, 410, 503):
                        break
                intentos.append(
                    {
                        "proveedor": "FreeLLMAPI (propio)",
                        "ok": bool(resp),
                        "ms": int((time.time() - t0) * 1000),
                        "detalle": None if resp else ("HTTP %s" % ultimo_http),
                    }
                )
                if resp:
                    return jsonify(
                        {
                            "status": "success",
                            "data": {
                                "respuesta": resp,
                                "modelo_usado": modelo,
                                "proveedor": "FreeLLMAPI (propio)",
                                "intentos": intentos,
                            },
                        }
                    )
            elif nombre == "groq":
                if groq_disponible():
                    resp = groq_chat(msgs)
                    intentos.append(
                        {
                            "proveedor": "Groq",
                            "ok": bool(resp),
                            "ms": int((time.time() - t0) * 1000),
                            "detalle": None if resp else "sin respuesta",
                        }
                    )
                    if resp:
                        return jsonify(
                            {
                                "status": "success",
                                "data": {
                                    "respuesta": resp,
                                    "modelo_usado": "llama-3.1-8b-instant",
                                    "proveedor": "Groq",
                                    "intentos": intentos,
                                },
                            }
                        )
                else:
                    intentos.append(
                        {
                            "proveedor": "Groq",
                            "ok": False,
                            "ms": 0,
                            "detalle": "sin clave",
                        }
                    )
            else:  # local: el suelo, jamás falla
                respuesta = responder_consulta_local(consulta, contexto)
                intentos.append(
                    {
                        "proveedor": "LibraryDS local",
                        "ok": True,
                        "ms": int((time.time() - t0) * 1000),
                        "detalle": None,
                    }
                )
                return jsonify(
                    {
                        "status": "success",
                        "data": {
                            "respuesta": respuesta,
                            "modelo_usado": "asistente-local-1",
                            "proveedor": "LibraryDS local"
                            + (" (con documento)" if contexto else ""),
                            "intentos": intentos,
                        },
                    }
                )

        # salvaguarda: jamás se devuelve una consulta sin respuesta
        respuesta = responder_consulta_local(consulta, contexto)
        return jsonify(
            {
                "status": "success",
                "data": {
                    "respuesta": respuesta,
                    "modelo_usado": "asistente-local-1",
                    "proveedor": "LibraryDS local"
                    + (" (con documento)" if contexto else ""),
                    "intentos": intentos,
                },
            }
        )
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/novedades")
def api_novedades():
    """¿Debe mostrarse el aviso de novedades a este usuario y versión?

    v3.20.6: si el almacén editable (`novedades.json`) tiene notas activas,
    manda él; si está vacío se sigue leyendo el CHANGELOG, para que un
    despliegue antiguo no se quede en blanco.
    """
    ses = _sesion_actual()
    if not ses:
        return jsonify({"ok": False, "error": "acceso sin autenticar"}), 401
    import novedades

    usuario = ses.get("usuario")
    idioma = lds_i18n.actual()
    es_admin = ses.get("rol") == "admin"
    if request.args.get("todas") == "1":
        return jsonify(
            {
                "ok": True,
                "historial": _novedades_historial(novedades, usuario, idioma, es_admin),
            }
        )
    if novedades.hay_activas():
        p = novedades.pendiente(usuario, idioma, es_admin)
        if p:
            datos = {
                "mostrar": p["vistas"] == 0,
                "version": p.get("version") or _version_local(),
                "duracion": novedades.duracion(),
                "idioma": idioma,
                "id": p.get("id"),
                "titulo": p.get("titulo"),
                "puntos": p.get("puntos", []),
                "puntos_admin": p.get("puntos_admin", []),
                "origen": "almacen",
            }
            return jsonify({"ok": True, "novedades": datos})
        # Con el almacén activo pero nada pendiente no se cae al CHANGELOG:
        # la nota ya se vio las veces que tocaba.
        return jsonify(
            {
                "ok": True,
                "novedades": {
                    "mostrar": False,
                    "version": _version_local(),
                    "duracion": novedades.duracion(),
                    "idioma": idioma,
                    "puntos": [],
                    "origen": "almacen",
                },
            }
        )
    version = _version_local()
    try:
        with open(
            os.path.join(
                os.path.dirname(os.path.abspath(__file__)), "..", "CHANGELOG.md"
            ),
            encoding="utf-8",
        ) as f:
            changelog = f.read()
    except OSError:
        changelog = ""
    mostrar, datos = novedades.vista(
        usuario, version, idioma, changelog, solo_usuario=not es_admin
    )
    datos["origen"] = "changelog"
    return jsonify({"ok": True, "novedades": datos})


def _novedades_historial(novedades, usuario, idioma, es_admin):
    """Historial completo: almacén editable + versiones anteriores del CHANGELOG.

    Combina ambas fuentes para que el botón «Novedades anteriores» siempre
    recupere entradas históricas reales, incluso cuando el almacén tiene
    notas activas (antes solo devolvía una de las dos fuentes).
    """
    salida = []
    versiones_vistas = set()

    def _entrada(e):
        """Entrada del historial tal cual la consume la interfaz.

        v3.20.23 · conserva `aviso_traduccion` cuando alguna viñeta no se pudo
        traducir: si se descartara aquí, el frontal no podría avisar y el texto
        saldría en español como si fuera la traducción pedida.
        """
        fila = {
            "version": e.get("version"),
            "fecha": e.get("fecha") or "",
            "puntos": e.get("puntos", []),
            "puntos_admin": e.get("puntos_admin", []),
        }
        if e.get("aviso_traduccion"):
            fila["aviso_traduccion"] = e["aviso_traduccion"]
        return fila

    # 1) Notas del almacén editable (ya filtradas por audiencia y idioma).
    for e in novedades.historial_store(usuario, idioma, es_admin):
        v = e.get("version")
        if v and v not in versiones_vistas:
            salida.append(_entrada(e))
            versiones_vistas.add(v)

    # 2) Versiones anteriores del CHANGELOG (excluye la versión en curso y
    #    lo que ya viene del almacén; filtra internas salvo admin).
    try:
        with open(
            os.path.join(
                os.path.dirname(os.path.abspath(__file__)), "..", "CHANGELOG.md"
            ),
            encoding="utf-8",
        ) as f:
            changelog = f.read()
    except OSError:
        changelog = ""
    for e in novedades.historial(
        changelog, _version_local(), idioma=idioma, solo_usuario=not es_admin
    ):
        v = e.get("version")
        if v and v not in versiones_vistas:
            salida.append(_entrada(e))
            versiones_vistas.add(v)

    salida.sort(key=lambda e: novedades._version_num(e.get("version")), reverse=True)
    return salida


@app.route("/api/novedades/visto", methods=["POST"])
def api_novedades_visto():
    """Marca las novedades como vistas.

    Con `id` concreto suma una vista a esa nota del almacén (respeta
    `max_vistas`); sin id, marca la versión en curso del CHANGELOG, que es
    el comportamiento de siempre.
    """
    ses = _sesion_actual()
    if not ses:
        return jsonify({"ok": False, "error": "acceso sin autenticar"}), 401
    import novedades

    p = request.get_json(silent=True) or {}
    id_nota = str(p.get("id") or "").strip()
    if id_nota:
        novedades.contar_vista(ses.get("usuario"), id_nota)
        return jsonify({"ok": True})
    novedades.marcar_vista(ses.get("usuario"), _version_local())
    return jsonify({"ok": True})


@app.route("/api/novedades/historial")
def api_novedades_historial():
    """Novedades anteriores (para el botón permanente)."""
    ses = _sesion_actual()
    if not ses:
        return jsonify({"ok": False, "error": "acceso sin autenticar"}), 401
    import novedades

    return jsonify(
        {
            "ok": True,
            "historial": _novedades_historial(
                novedades,
                ses.get("usuario"),
                lds_i18n.actual(),
                ses.get("rol") == "admin",
            ),
        }
    )


@app.route("/api/admin/novedades", methods=["GET", "POST"])
def api_admin_novedades():
    """Administración de novedades: duración del aviso y almacén editable.

    GET  → duración + lista completa de notas (para la tabla).
    POST → `duracion` (como antes) o una nota completa: `id` presente
           actualiza, ausente crea. Lo escribe el administrador, sin tocar
           código ni ficheros del repositorio.
    """
    ses = _sesion_actual()
    if not ses:
        return jsonify({"ok": False, "error": "acceso sin autenticar"}), 401
    if ses.get("rol") != "admin":
        return jsonify({"ok": False, "error": "Solo el administrador."}), 403
    import novedades

    if request.method == "POST":
        p = request.get_json(silent=True) or {}
        if "duracion" in p and "textos" not in p:
            try:
                segundos = int(p.get("duracion", novedades.duracion()))
            except (TypeError, ValueError):
                return jsonify({"ok": False, "error": "Duración no válida."}), 400
            novedades.fijar_duracion(segundos)
            return jsonify({"ok": True, "novedades": novedades.estado()})
        id_nota = str(p.get("id") or "").strip()
        if id_nota:
            nota, error = novedades.actualizar(id_nota, p)
        else:
            nota, error = novedades.crear(p)
        if error:
            return jsonify({"ok": False, "error": error}), 400
        return jsonify({"ok": True, "nota": nota, "notas": novedades._leer_store()})
    est = novedades.estado()
    est["notas"] = novedades._leer_store()
    return jsonify({"ok": True, "novedades": est})


@app.route("/api/admin/novedades/borrar", methods=["POST"])
def api_admin_novedades_borrar():
    """Borra una nota del almacén (solo administrador)."""
    ses = _sesion_actual()
    if not ses:
        return jsonify({"ok": False, "error": "acceso sin autenticar"}), 401
    if ses.get("rol") != "admin":
        return jsonify({"ok": False, "error": "Solo el administrador."}), 403
    import novedades

    p = request.get_json(silent=True) or {}
    if not novedades.borrar(str(p.get("id") or "").strip()):
        return jsonify({"ok": False, "error": "la nota no existe"}), 404
    return jsonify({"ok": True, "notas": novedades._leer_store()})


@app.route("/config-ia")
def config_ia():
    return jsonify(
        {
            "status": "ok",
            "data": {
                "groq_disponible": groq_disponible(),
                "proveedores": {
                    "groq": {
                        "activo": groq_disponible(),
                        "modelo": "llama-3.1-8b-instant",
                    },
                    "estilometria_local": {
                        "activo": True,
                        "modelo": "heuristica-local-v1",
                    },
                    "traduccion": {"activo": True, "modelo": "MyMemory (gratuito)"},
                },
            },
        }
    )


# ──────────────────────────────────────────────────────────────
# IMÁGENES: análisis (OCR real), generación (Pollinations),
# imagen→imagen y mejora (PIL local). 100% funcional, sin simulación.
# ──────────────────────────────────────────────────────────────

ARCHIVOS_DIR = app.config["UPLOAD_FOLDER"]


def _guardar_imagen(data, prefijo):
    import uuid

    nombre = f"{prefijo}_{uuid.uuid4().hex[:10]}.png"
    ruta = os.path.join(ARCHIVOS_DIR, nombre)
    with open(ruta, "wb") as f:
        f.write(data)
    # la imagen generada pertenece a la identidad que la pidió
    dueno = _identidad_sesion(_sesion_actual())
    if dueno:
        _registrar_propietario(nombre, dueno)
    return nombre


def _pollinations(prompt, imagen_b64=None, width=768, height=768):
    cfg = lds_auth._leer_json("config_ia.json", {}) or {}
    modelo = str(cfg.get("pollinations_modelo") or "flux").strip() or "flux"
    url = (
        "https://image.pollinations.ai/prompt/"
        + urllib.parse.quote(prompt[:800])
        + f"?width={width}&height={height}&nologo=true&model={modelo}"
    )
    if imagen_b64:
        url += "&image=" + urllib.parse.quote("data:image/png;base64," + imagen_b64)
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (LibraryDS)"})
    with urllib.request.urlopen(req, timeout=90, context=_SSL_CTX) as r:
        return r.read()


def _es_ingles(texto):
    """Heurística barata: ¿el texto parece inglés? Los generadores gratuitos
    (flux) ignoran los prompts en catalán o español y devuelven una imagen
    genérica (medido: «un nen amb un gelat…» → retrato de una mujer adulta).

    v3.20.23 · la heurística vive en `prompt_idioma` (módulo hoja, sin
    dependencias): `traductor.traducir_prompt_generador` la llamaba sin tenerla
    definida y dejaba `/imagen/generar` en HTTP 500. Este envoltorio conserva el
    nombre y el comportamiento exactos: una sola implementación, sin duplicarla y
    sin que `app` y `traductor` dependan el uno del otro.
    """
    return prompt_idioma.es_ingles(texto)


def _prompt_para_generador(prompt):
    """Prompt en inglés para el generador, traducido por la cadena de IA.

    Los generadores gratuitos no entienden catalán ni español: con un prompt
    en otro idioma devuelven una imagen por defecto que no tiene nada que ver
    (medido en v3.20.3). Se traduce con el primer proveedor vivo de la cadena
    (FreeLLMAPI propio → Groq); si ninguno responde, se envía el original con
    una instrucción en inglés que obliga a interpretarlo, mejor que nada.
    """
    if not prompt or _es_ingles(prompt):
        return prompt, ""
    orden = (
        "Translate the following text to English. Output ONLY the "
        "translation, nothing else.\n\n"
    )
    try:
        import cadena_ia
        import flm_admin

        msgs = [{"role": "user", "content": orden + prompt[:600]}]
        for nombre in cadena_ia.a_intentar(usar_groq=True):
            if nombre == "freellmapi":
                for cand in flm_admin.modelos_para_chat(
                    limite=2, funcion="consultas_texto_imagen"
                ):
                    estado, datos, _ = flm_admin.peticion(
                        "/v1/chat/completions",
                        {"model": cand, "messages": msgs, "max_tokens": 220},
                        token=flm_admin.token_unificado(),
                        timeout=25,
                    )
                    if estado == 200:
                        try:
                            tr = (
                                datos["choices"][0]["message"]["content"] or ""
                            ).strip()
                        except Exception:
                            tr = ""
                        if tr and len(tr) < len(prompt) * 4:
                            return tr, "traducido por FreeLLMAPI"
            elif nombre == "groq" and groq_disponible():
                tr = (groq_chat(msgs) or "").strip()
                if tr:
                    return tr, "traducido por Groq"
    except Exception:
        pass
    return (
        "Illustrate exactly this scene (the description is not in "
        "English; translate it in your head first): " + prompt
    ), "sin traducir"


@app.route("/archivos/<nombre>")
def servir_archivo(nombre):
    from flask import send_from_directory

    # Autenticación: ya la exige _proteger (no es ruta pública). Propiedad: un
    # fichero subido o generado por otra identidad responde como inexistente
    # (404) para no confirmar que existe ni revelar su contenido.
    # v4.0.3 (auditoría): los ficheros internos de la carpeta de subidas
    # (texto persistido, registro de propietarios, temporales) no se
    # sirven nunca por esta ruta.
    if (
        nombre.startswith(".")
        or nombre.endswith(".texto.json")
        or nombre.endswith(".tmp")
    ):
        return jsonify({"error": "Archivo no encontrado"}), 404
    ses = _sesion_actual()
    dueno = PROPIETARIOS_ARCHIVOS.get(nombre)
    if dueno is None:
        # Documento subido antes del registro persistente: el dueño consta
        # en su .texto.json; se aprende y queda registrado.
        try:
            with open(_ruta_texto_doc(nombre), encoding="utf-8") as f:
                dueno = (_json_docs.load(f) or {}).get("usuario") or None
            if dueno:
                _registrar_propietario(nombre, dueno)
        except Exception:
            dueno = None
    if dueno is None:
        # Documentos de Escritor: el dueño consta en su registro.
        try:
            docs = lds_auth._leer_json("escritor_documentos.json",
                                       {"documentos": []})
            for d in docs.get("documentos", []):
                if d.get("disco") == nombre and d.get("propietario"):
                    dueno = d["propietario"]
                    _registrar_propietario(nombre, dueno)
                    break
        except Exception:
            dueno = None
    # Fail-closed (auditoria 2026-12-23): un fichero sin dueño conocido
    # NO se sirve a cualquier sesión que adivine el nombre.
    if dueno is None or dueno != _identidad_sesion(ses):
        return jsonify({"error": "Archivo no encontrado"}), 404
    return send_from_directory(ARCHIVOS_DIR, nombre)


@app.route("/imagen/analizar", methods=["POST"])
def imagen_analizar():
    """Análisis real de imagen: OCR (tesseract) + metadatos (PIL) + respuesta del asistente."""
    try:
        if "file" not in request.files:
            return jsonify({"error": "No se recibió ninguna imagen"}), 400
        file = request.files["file"]
        instruccion = request.form.get("instruccion", "").strip()
        if file.filename == "":
            return jsonify({"error": "Nombre de archivo vacío"}), 400
        filename = _nombre_unico(file.filename)
        filepath = os.path.join(ARCHIVOS_DIR, filename)
        file.save(filepath)
        _dueno = _identidad_sesion(_sesion_actual())
        if _dueno:
            _registrar_propietario(filename, _dueno)

        texto_ocr = None
        tess = _buscar_tesseract()
        if tess:
            try:
                # v3.26.5 · 30 s (antes 120): la imagen ya viene reducida a
                # 1024 px y el gateway corta a 90 s; el OCR no puede comerse
                # el plazo del análisis visual.
                out = subprocess.run(
                    [tess, filepath_analisis, "stdout", "-l", "spa+cat+eng"],
                    capture_output=True,
                    text=True,
                    timeout=30,
                )
                texto_ocr = out.stdout
            except Exception:
                texto_ocr = None

        metadatos = {}
        try:
            from PIL import Image

            with Image.open(filepath) as im:
                metadatos = {
                    "ancho": im.width,
                    "alto": im.height,
                    "modo": im.mode,
                    "formato": im.format or "",
                }
                # Color medio (muestreo)
                pequena = im.convert("RGB").resize((1, 1))
                metadatos["color_medio"] = pequena.getpixel((0, 0))

            # v3.26.5 · evitar el 504 del gateway (medido: una foto completa
            # tarda >60 s en el motor de visión y OuiHeberg corta a 90 s).
            # 2048 px en el lado mayor: el OCR sigue leyendo textos pequeños
            # (con 1024 px se perdían) y el motor de visión recibe una imagen
            # acotada igual que antes (NVIDIA_LADO_MAX = 2000).
            lado_mayor = max(metadatos.get("ancho", 0), metadatos.get("alto", 0))
            if lado_mayor > 2048:
                esc = 2048 / lado_mayor
                nueva_dim = (
                    max(1, round(metadatos["ancho"] * esc)),
                    max(1, round(metadatos["alto"] * esc)),
                )
                ruta_peque = filepath + ".an.jpg"
                with Image.open(filepath) as _im:
                    _peq = _im.convert("RGB")
                    _peq.thumbnail(nueva_dim, Image.LANCZOS)
                    _peq.save(ruta_peque, format="JPEG", quality=92)
                filepath_analisis = ruta_peque
            else:
                filepath_analisis = filepath
        except Exception:
            filepath_analisis = filepath

        # Análisis textual real sobre lo reconocido
        consulta = (
            instruccion
            or "Describe el contenido de esta imagen a partir del texto reconocido."
        )
        contexto = (texto_ocr or "").strip()
        if contexto:
            respuesta = responder_consulta_local(consulta, contexto)
        else:
            respuesta = ""

        # v3.20.4: ANÁLISIS PICTOGRÁFICO real. Antes una fotografía sin texto
        # se quedaba en «no se reconoció texto», que no es un análisis: el
        # usuario pedía describir la imagen y recibía un informe de motor.
        # Se usa el mismo motor de visión que el OCR profundo (NVIDIA, o
        # AHM7x si el administrador lo activa), con la instrucción del usuario
        # como prompt. Si no hay motor, se degrada a lo local sin inventar.
        analisis_visual = ""
        motor_analisis = ""
        aviso_vision = ""
        try:
            if lds_orq is not None:
                from PIL import Image as _Img

                with _Img.open(filepath_analisis) as _im:
                    _imagen = _im.convert("RGB")
                    _txt, _motor = lds_orq.analizar_visual(_imagen, instruccion)
                if _txt:
                    analisis_visual = _txt
                    motor_analisis = _motor or ""
                    respuesta = _txt
                else:
                    # Motivo REAL (sin motor, respuesta vacía del modelo...):
                    # mejor que el usuario sepa por qué no hay análisis a que se
                    # quede con un hueco.
                    aviso_vision = lds_i18n.t(
                        "img_aviso_vision", motivo=_motor or "desconocido"
                    )
        except Exception:
            analisis_visual = ""
        if not analisis_visual and not contexto:
            respuesta = lds_i18n.t("img_respuesta_ocr")
        elif not analisis_visual:
            respuesta = respuesta or lds_i18n.t("img_sin_motor")

        return jsonify(
            {
                "status": "success",
                "data": {
                    "imagen": filename,
                    "texto_ocr": contexto,
                    "metadatos": metadatos,
                    "tiene_texto": bool(contexto),
                    "motor_ocr": "tesseract (spa+cat+eng)",
                    "respuesta": respuesta,
                    "instruccion_usada": bool(instruccion),
                    "analisis_visual": analisis_visual,
                    "motor_analisis": motor_analisis,
                    "aviso_vision": aviso_vision,
                },
            }
        )
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        # v3.26.5 · la copia reducida para el análisis es temporal: no se
        # acumula en /datos/uploads
        try:
            if (
                filepath_analisis
                and filepath_analisis != filepath
                and os.path.isfile(filepath_analisis)
            ):
                os.remove(filepath_analisis)
        except Exception:
            pass


@app.route("/imagen/generar", methods=["POST"])
def imagen_generar():
    """Generación real: texto→imagen o imagen→imagen.

    Motor por omisión: Pollinations (gratis, sin clave). Alternativa heredada
    de DetectStudio: PixelSter (Flux Dev / Flux Kontext Dev), también gratis y
    sin clave; se activa con `pixelster_activo` y `imagen_motor` =
    «pixelster» en `config_ia.json`. Si el motor elegido falla, se degrada al
    otro sin perder la función.
    """
    try:
        data = request.get_json(silent=True) or {}
        prompt = data.get("prompt", "").strip()
        imagen_b64 = data.get("imagen_b64")
        ancho = int(data.get("ancho", 768))
        alto = int(data.get("alto", 768))
        if not prompt and not imagen_b64:
            return jsonify({"error": "Falta el prompt o la imagen"}), 400
        cfg = lds_auth._leer_json("config_ia.json", {}) or {}
        motor = "pollinations"
        data_img = None
        nota_prompt = ""
        if prompt:
            prompt, nota_prompt = _prompt_para_generador(prompt)
            # v3.20.17 · «Texto → Imatge no hace nada de lo que le pido»
            # (medido: el aviso salía «sin traducer» y la imagen no tenía que
            # ver). La cadena propia es la primera opción; si está caída, se
            # traduce con MyMemory (gratis, sin clave, cuota amplia). Antes se
            # enviaba el prompt original y el generador devolvía cualquier
            # cosa.
            if "no se pudo" in (nota_prompt or "") or nota_prompt == "":
                import traductor as _trad

                prompt2, nota2 = _trad.traducir_prompt_generador(
                    request.json.get("prompt") or prompt
                )
                # prompt original tal como llegó (sin la orden en inglés)
                original = (request.get_json(silent=True) or {}).get("prompt") or prompt
                if _es_ingles(original):
                    prompt, nota_prompt = original, nota_prompt
                else:
                    prompt, nota_prompt = prompt2, nota2
        if imagen_b64:
            # v3.20.13 · «Imagen → Imagen no obedece la instrucción» (medido en
            # producción: pedí «convertir la imagen en personajes del futuro» y
            # devolvió un callejón con niebla que no tenía nada que ver).
            # CAUSA: con imagen cargada se seguía usando Pollinations, que
            # recibe la imagen por la URL (`&image=data:…`) y la ignora si no es
            # minúscula: generaba una imagen NUEVA solo con el prompt.
            # PixelSter (Flux Kontext Dev, gratuito y sin clave, el mismo motor
            # que usaba DetectStudio para esto) es el que de verdad admite
            # imagen de entrada (POST con `imageBase64`), así que con imagen
            # cargada es el PRIMERO y único camino. Si no está activo, SE DICE:
            # nunca se devuelve una imagen que no es la del usuario.
            import servicios_externos as _serv

            if cfg.get("pixelster_activo"):
                data_img, motivo = _serv.pixelster_imagen_a_imagen(prompt, imagen_b64)
                if data_img:
                    motor = "PixelSter (Flux Kontext Dev)"
                else:
                    return jsonify(
                        {"error": "No se pudo transformar la imagen: %s" % motivo}
                    ), 503
            else:
                return jsonify(
                    {
                        "error": "Imagen → imagen usa PixelSter (Flux Kontext Dev), gratuito "
                        "y sin clave: actívalo en Administración → Proveedores de IA "
                        "para poder transformar tus imágenes."
                    }
                ), 400
        elif cfg.get("imagen_motor") == "pixelster" and cfg.get("pixelster_activo"):
            import servicios_externos as _serv

            data_img, _d = _serv.pixelster_texto_a_imagen(prompt)
            motor = "PixelSter (Flux Dev)" if data_img else motor
        if not data_img or len(data_img) < 3000:
            try:
                data_img = _pollinations(
                    prompt or "high quality image", imagen_b64, ancho, alto
                )
                motor = "pollinations"
            except urllib.error.HTTPError as e:
                if e.code == 402:
                    return jsonify(
                        {
                            "error": "El generador gratuito (Pollinations) ha agotado su cuota "
                            "de peticiones (HTTP 402). Es gratuito pero limitado: "
                            "reintenta en unos minutos, o activa PixelSter en "
                            "config_ia.json («pixelster_activo»: true) como motor "
                            "alternativo sin clave."
                        }
                    ), 503
                raise
        if not data_img or len(data_img) < 3000:
            return jsonify(
                {
                    "error": "El generador no devolvió una imagen válida. Inténtalo de nuevo."
                }
            ), 503
        nombre = _guardar_imagen(data_img, "generada")
        return jsonify(
            {
                "status": "success",
                "data": {
                    "imagen": nombre,
                    "url": f"/archivos/{nombre}",
                    "tipo": "imagen_a_imagen" if imagen_b64 else "texto_a_imagen",
                    "modelo": motor
                    if motor.startswith("PixelSter")
                    else "Pollinations (flux)",
                    "prompt_usado": bool(prompt),
                    "nota_prompt": nota_prompt,
                },
            }
        )
    except urllib.error.HTTPError as e:
        if e.code == 503:
            return jsonify(
                {
                    "error": "El generador está saturado momentáneamente (503). Reintenta en unos segundos."
                }
            ), 503
        return jsonify({"error": f"Error del generador: {e.code}"}), 502
    except urllib.error.URLError as e:
        return jsonify({"error": f"Sin conexión con el generador: {e.reason}"}), 503
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/imagen/mejorar", methods=["POST"])
def imagen_mejorar():
    """Mejora real de imagen con PIL: ruido/nitidez, restauración, color o resolución."""
    try:
        if "file" not in request.files:
            return jsonify({"error": "No se recibió ninguna imagen"}), 400
        file = request.files["file"]
        resultado = request.form.get("resultado", "ruido_nitidez")
        restauracion = request.form.get("restauracion", "normal")
        personas = request.form.get("personas", "maxima")
        if file.filename == "":
            return jsonify({"error": "Nombre de archivo vacío"}), 400
        # Nombre de disco único: dos identidades no deben sobrescribirse la
        # imagen de la otra ni compartir su ruta de descarga (v2.2.0).
        filename = _nombre_unico(file.filename)
        filepath = os.path.join(ARCHIVOS_DIR, filename)
        file.save(filepath)
        _dueno = _identidad_sesion(_sesion_actual())
        if _dueno:
            _registrar_propietario(filename, _dueno)

        try:
            from PIL import Image, ImageFilter, ImageEnhance, ImageOps
        except Exception:
            return jsonify({"error": "PIL no disponible para procesar imágenes"}), 500

        # v3.18.1: restauración con IA (ClipSnap, heredado de DetectStudio) como
        # alternativa OPCIONAL al procesado local. Gratis y sin clave, pero sin
        # endpoint de límites conocido: hace falta activarla expresamente
        # (`clipsnap_activo`). Si falla, se degrada al PIL de siempre.
        cfg = lds_auth._leer_json("config_ia.json", {}) or {}
        if resultado in ("restaurar", "restaurar_color") and cfg.get("clipsnap_activo"):
            import servicios_externos as _serv

            with open(filepath, "rb") as _f:
                _original = _f.read()

            # v3.26.4 · flujo de 2 pasos validado con la propietaria (dic 2026):
            #   1) restaurar en B/N (conserva identidad — «es perfecta»)
            #   2) colorear sobre la restaurada con prompt «hand-tinted»
            #      (colorear a la vez modificaba la cara, medido)
            #   3) mezcla LAB local: luminancia del paso 1 + color del paso 2
            _prompt = (
                _serv.CLIPSNAP_PROMPT
                if resultado == "restaurar"
                else _serv.CLIPSNAP_PROMPT_COLOR
            )
            _img, _detalle = _serv.clipsnap_restaurar(
                _original, filename, prompt=_prompt
            )
            if _img and resultado == "restaurar":
                _nom = _guardar_imagen(_img, "restaurada")
                return jsonify(
                    {
                        "status": "success",
                        "data": {
                            "imagen": _nom,
                            "url": f"/archivos/{_nom}",
                            "resultado": resultado,
                            "restauracion": restauracion,
                            "personas": personas,
                            "motor": "ClipSnap (restauración IA)",
                            "nota": _detalle[:120],
                        },
                    }
                )
            if _img and resultado == "restaurar_color":
                # paso 2 + mezcla LAB (L del restaurado, a/b del coloreado).
                # Si el paso 2 o la mezcla fallan, se degrada con gracia a la
                # restaurada B/N del paso 1 (mejor que un 500).
                import io as _io
                from PIL import Image as _Image

                try:
                    _bn = _Image.open(_io.BytesIO(_img)).convert("RGB")
                    _color, _detalle2 = _serv.clipsnap_restaurar(
                        _img, filename, prompt=_serv.CLIPSNAP_PROMPT_COLOR
                    )
                    if _color:
                        _col = (
                            _Image.open(_io.BytesIO(_color))
                            .convert("RGB")
                            .resize(_bn.size, _Image.LANCZOS)
                        )
                        _lab_bn = _bn.convert("LAB")
                        _lab_col = _col.convert("LAB")
                        _l, _a2, _b2 = _lab_bn.split()
                        _, _a1, _b1 = _lab_col.split()
                        _final = _Image.merge("LAB", (_l, _a1, _b1)).convert("RGB")
                        _buf = _io.BytesIO()
                        _final.save(_buf, format="PNG")
                        _nueva = _buf.getvalue()
                        if len(_nueva) >= 3000:
                            _img = _nueva
                            _detalle = (
                                "restaurada + color (mezcla LAB, identidad preservada)"
                            )
                        else:
                            _detalle = "mezcla LAB fallida; se sirve la restaurada B/N"
                    else:
                        _detalle = (
                            "coloreado no disponible (%s); se sirve la restaurada B/N"
                            % (_detalle2 or "")[:80]
                        )
                except Exception as _e:
                    _detalle = (
                        "paso de color fallido (%s); se sirve la restaurada B/N"
                        % (str(_e)[:80])
                    )
            if not _img:
                # diagnóstico visible: sin esto, el motivo de la degradación a
                # PIL es invisible y no se puede corregir (v3.26.4)
                _detalle = (
                    "ClipSnap no disponible desde el servidor: %s"
                    % (_detalle or "")[:150]
                )
            if _img:
                _nom = _guardar_imagen(_img, "restaurada")
                return jsonify(
                    {
                        "status": "success",
                        "data": {
                            "imagen": _nom,
                            "url": f"/archivos/{_nom}",
                            "resultado": resultado,
                            "restauracion": restauracion,
                            "personas": personas,
                            "motor": "ClipSnap (restauración IA, 2 pasos + LAB)",
                            "nota": _detalle[:120],
                        },
                    }
                )
            # degradación honesta: se continúa con el motor local, pero el
            # motivo de la degradación viaja en la respuesta (diagnóstico v3.26.4)
            _motivo_degradacion = (_detalle or "")[:150]
        else:
            _motivo_degradacion = ""

        # v3.20.13 · «Restaurar + color no colorea la imagen» (medido por el
        # propietario). CAUSA: en el motor local «colorear» era subir la
        # saturación, y una foto en blanco y negro no tiene saturación que
        # subir: devolvía la misma imagen en gris. Colorear de verdad lo hace
        # el motor de IA (ClipSnap, gratuito y sin clave, el mismo que usaba
        # DetectStudio para restaurar). Si no está activo, SE DICE con la ruta
        # exacta para activarlo, en lugar de devolver una foto sin color
        # haciendo como que sí.
        if resultado == "restaurar_color" and not cfg.get("clipsnap_activo"):
            # v3.20.17 · el aviso de CONFIGURACIÓN es solo para el administrador
            # (lo vio el propietario: «al usuario no le debe salir este mensaje»).
            # Un usuario normal recibe uno claro y en su idioma, sin rutas de
            # administración que no le sirven de nada.
            ses = _sesion_actual()
            if ses and ses.get("rol") == "admin":
                return jsonify(
                    {
                        "error": "Colorear una foto en blanco y negro lo hace la restauración "
                        "con IA (gratuita y sin clave). Actívala en Administración → "
                        "Proveedores de IA → «Restauración con IA» y vuelve a "
                        "probarlo."
                    }
                ), 400
            return jsonify(
                {"ok": True, "aviso": lds_i18n.t("img_color_no_disponible")}
            ), 200

        fuerza = {"suave": 0.6, "normal": 1.0, "alta": 1.5}.get(restauracion, 1.0)
        # Protección de personas: sin detección facial disponible, usamos
        # procesamiento conservador documentado (sin dependencias externas).
        conservador = personas in ("maxima", "alta")
        if conservador:
            fuerza = min(fuerza, 0.6)

        with Image.open(filepath) as im:
            im = im.convert("RGB")
            original_size = (im.width, im.height)

            if resultado == "ruido_nitidez":
                im = im.filter(ImageFilter.MedianFilter(3))
                im = im.filter(
                    ImageFilter.UnsharpMask(
                        radius=2, percent=int(110 * fuerza), threshold=3
                    )
                )
            elif resultado == "restaurar":
                im = ImageOps.autocontrast(im, cutoff=1)
                im = im.filter(
                    ImageFilter.UnsharpMask(
                        radius=2, percent=int(80 * fuerza), threshold=3
                    )
                )
            elif resultado == "restaurar_color":
                im = ImageOps.autocontrast(im, cutoff=1)
                im = ImageEnhance.Color(im).enhance(1.0 + 0.3 * fuerza)
                im = ImageEnhance.Contrast(im).enhance(1.0 + 0.15 * fuerza)
            elif resultado == "resolucion":
                im = im.resize((im.width * 2, im.height * 2), Image.LANCZOS)
                im = im.filter(
                    ImageFilter.UnsharpMask(radius=2, percent=90, threshold=3)
                )
            else:
                return jsonify({"error": f"Resultado no soportado: {resultado}"}), 400

            import io as _io

            buf = _io.BytesIO()
            im.save(buf, format="PNG")
            contenido = buf.getvalue()

        nombre = _guardar_imagen(contenido, "mejorada")
        return jsonify(
            {
                "status": "success",
                "data": {
                    "imagen": nombre,
                    "url": f"/archivos/{nombre}",
                    "resultado": resultado,
                    "restauracion": restauracion,
                    "personas": personas,
                    "nota_personas": (
                        "Sin detección facial disponible (requeriría dependencias externas): "
                        "se aplicó un procesamiento conservador global."
                    ),
                    "nota_motor": _motivo_degradacion or "",
                    "dimensiones_original": original_size,
                    "dimensiones_final": [im.width, im.height],
                    "motor": "PIL (local)",
                },
            }
        )
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ──────────────────────────────────────────────────────────────
# AUTENTICACIÓN, ROLES Y ADMINISTRACIÓN (v1.5) — patrón SkateDS,
# almacenes PROPIOS (módulo auth.py). Regla por LISTA DE PERMITIDOS:
#   · Públicos: la cáscara SPA (/, index.html, script.js, auth.js,
#     style.css, favicon), /health y /api/auth/*.
#   · /api/admin/* → SOLO rol admin (403 para free/pro autenticados).
#   · TODO lo demás (análisis, documentos, archivos, imágenes…) exige
#     sesión — incluye las rutas SIN prefijo /api/ de este backend.
# ──────────────────────────────────────────────────────────────

# Auditoría 21/12/2026 (v4.0.3): /analyze_ia y /literario_ia YA NO son
# públicas. La interfaz las llama tras publicar el análisis local, ya con
# sesión; dejarlas abiertas permitía a cualquiera gastar la cuota de IA
# sin cuenta. Exigen la misma sesión que el resto de rutas de análisis.
PUBLICAS = (
    "/",
    "/index.html",
    "/script.js",
    "/auth.js",
    "/i18n.js",
    "/style.css",
    "/favicon.ico",
    "/health",
    "/manifest.webmanifest",
    "/robots.txt",
    "/sitemap.xml",
    # JavaScript de secciones que carga la propia pantalla (v3.9.0 y
    # v3.16.0): sin entrar aquí, el navegador recibe 401 y la sección
    # se abre VACÍA, sin aviso. La sesión la exige cada /api/…
    "/ocr-profundo.js",
    "/escritor.js",
    "/semafor.js",
    "/mapa-universo.js",
    "/pdf-editar.js",
    # v4.0.3 (auditoría): firma/dibujo y visor exacto estaban en
    # ESTATICOS_PERMITIDOS pero NO aquí: el navegador los pedía antes del
    # login, recibía 401 y las herramientas quedaban rotas tras entrar
    # sin recargar. Son JS de la cáscara, como el resto de esta lista.
    "/visor-exacto.js",
    "/firma-dibujo.js",
)


def _es_activo_i18n(ruta):
    """Activos de internacionalización (v2.5.16): públicos, porque la pantalla
    de acceso necesita traducirse antes de tener sesión."""
    return (
        ruta == "/i18n.js"
        or ruta == "/ocr.js"
        or ruta == "/ocr-ui.js"
        or (ruta.startswith("/idiomas/") and ruta.endswith(".json"))
    )


# Con la prueba gratuita caducada el usuario sigue consultando su estado,
# saliendo y activando una clave Pro: es la única salida que tiene
# (v2.5.13, mismas cuatro rutas que SkateDS).
LIBERADAS_SIN_PRO = {
    "/api/auth/session",
    "/api/auth/estado",
    "/api/auth/logout",
    "/api/auth/cambiar-contrasena",
    "/api/auth/activar-pro",
    "/api/auth/free/estado",
}

# Estáticos que la aplicación sirve tal cual (v2.2.1): el frontend contiene
# decenas de copias de seguridad y temporales de desarrollo y, con
# `static_url_path=''`, cualquier sesión válida podía descargarlos por URL.
ESTATICOS_PERMITIDOS = {
    "/",
    "/index.html",
    "/script.js",
    "/auth.js",
    "/i18n.js",
    "/style.css",
    "/manifest.webmanifest",
    "/favicon.ico",
    "/ocr.js",
    "/ocr-ui.js",
    # Ficheros que la propia interfaz carga (v3.16.0): si faltan aquí, la
    # sección no recibe su JavaScript y abre vacía, sin avisar de nada.
    "/ocr-profundo.js",
    "/escritor.js",
    "/semafor.js",
    "/mapa-universo.js",
    "/pdf-editar.js",
    # v3.26.0: vista Original (PDF/docx/odt tal cual) y herramientas de firma,
    # dibujo e imagen. Si faltan aquí dan 404 y la vista no pinta NADA.
    "/visor-exacto.js",
    "/firma-dibujo.js",
}


def _estatico_no_permitido(ruta):
    """True si la petición apunta a un fichero del frontend que no debe
    servirse (copias, temporales, ficheros de trabajo) o intenta salir del
    directorio del frontend."""
    if (
        ruta in ESTATICOS_PERMITIDOS
        or ruta.startswith("/img/")
        or ruta.startswith("/fonts/")
        or ruta.startswith("/manual/")
        or ruta.startswith("/vendor/")
        or ruta == "/ocr.js"
    ):
        # v2.8.0: /manual/ es público a propósito — el manual de usuario se
        # abre desde el botón 📖 del ribbon sin pasar por la sesión.
        return False
    # v2.7.0: /fonts/ es público a propósito — la pantalla de acceso (sin
    # sesión) compone con la misma tipografía autoalojada que la app.
    # Diccionarios de interfaz (v2.5.16): se sirven como cualquier otro activo,
    # pero solo los tres idiomas reales (nada de recorrer el directorio).
    if ruta.startswith("/idiomas/") and ruta.endswith(".json"):
        return os.path.basename(ruta) not in IDIOMAS_UI_DISPONIBLES
    if ruta.startswith("/api/") or ruta in ("/health", "/languages"):
        return False
    destino = os.path.normpath(os.path.join(FRONTEND_DIR, ruta.lstrip("/")))
    raiz = os.path.abspath(FRONTEND_DIR) + os.sep
    if not destino.startswith(raiz):
        return True  # intento de recorrido de directorios
    return os.path.isfile(destino)


# Una sola fuente de verdad para la versión: la RAÍZ del proyecto (la
# misma que leen `cola_trabajo.py` y la documentación). Antes se leía
# `backend/version.txt`, que se quedaba desactualizada y el badge de la
# interfaz mostraba una versión distinta de la real (medido: badge
# v3.9.0 con version.txt en 3.11.0).
ARCHIVO_VERSION = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "version.txt"
)

# Idiomas de interfaz (v2.5.16, Bloque D). El de RESPALDO es el que se usa si
# la preferencia guardada no es válida o si un diccionario no carga.
IDIOMAS_UI_DISPONIBLES = {"es.json", "ca.json", "en.json"}
IDIOMA_UI_RESPALDO = "es"


@app.route("/idiomas/<codigo>.json")
def idioma_ui(codigo):
    """Diccionario de interfaz de un idioma (ES/CA/EN).

    Se sirve desde el frontend con la MISMA validación que el resto de activos:
    si el código no está en la lista, no existe (404)."""
    if f"{codigo}.json" not in IDIOMAS_UI_DISPONIBLES:
        return jsonify(
            {"detail": f"Idioma de interfaz no disponible: {codigo}. Usa es, ca o en."}
        ), 404
    return app.send_static_file(f"idiomas/{codigo}.json")


def _version():
    try:
        with open(ARCHIVO_VERSION, encoding="utf-8") as f:
            return f.read().strip() or "1.6.0"
    except OSError:
        return "1.6.0"


def _sesion_actual():
    return lds_auth.sesion_valida(request.cookies.get(lds_auth.COOKIE))


def _identidad_sesion(ses):
    """Identidad estable y única de la sesión, determinada SIEMPRE por el
    servidor (cookie lds_sesion), nunca por un identificador que envíe el
    cliente:
      · cuenta  -> su nombre de usuario (espacio propio, fijo).
      · anónima -> identificador único de ESA sesión anónima, de modo que una
        sesión anónima nueva no herede los datos de otra caducada (v2.2.0).
    """
    if not ses:
        return None
    if ses.get("invitada") and ses.get("invitado_id"):
        return ses["invitado_id"]
    return ses.get("usuario")


@app.before_request
def _idioma_de_la_peticion():
    """Idioma de los textos que GENERA el backend (informes de analisis).

    Lo manda el frontend en la cabecera X-LDS-Idioma con el valor actual del
    selector de idioma de la interfaz; sin ella se usa Accept-Language. Un
    idioma desconocido NO se inventa: cae a espanol (backend/i18n.py).
    """
    lds_i18n.fijar(lds_i18n.de_cabeceras(request.headers))


def _origen_ajeno():
    """True si un método que muta trae un Origin de otro sitio (v4.0.3).

    Defensa CSRF en profundidad: la cookie ya es SameSite=Lax, pero un
    POST cross-site con la cookie (navegadores viejos, subdominios) no
    debe ejecutar nada. Sin cabecera Origin (curl, clientes no navegador)
    no se bloquea: la sesión sigue siendo obligatoria donde toca.
    Se acepta el propio Host, el X-Forwarded-Host del proxy y los
    orígenes CORS ya declarados (producción y desarrollo local)."""
    if request.method not in ("POST", "PUT", "PATCH", "DELETE"):
        return False
    origen = (request.headers.get("Origin") or "").strip()
    if not origen:
        return False
    if _ORIGENES_CORS.match(origen):
        return False
    from urllib.parse import urlparse

    host_origen = urlparse(origen).netloc.lower()
    propios = {
        (request.host or "").lower(),
        (request.headers.get("X-Forwarded-Host") or "").split(",")[0].strip().lower(),
    }
    return bool(host_origen) and host_origen not in propios


@app.before_request
def _proteger():
    ruta = request.path
    if _origen_ajeno():
        return jsonify({"ok": False, "error": "origen no permitido"}), 403
    # Ficheros internos del frontend (copias de seguridad, temporales): nunca
    # se sirven, ni con sesión válida (v2.2.1).
    if _estatico_no_permitido(ruta):
        return jsonify({"ok": False, "error": "no encontrado"}), 404
    if (
        ruta in PUBLICAS
        or ruta.startswith("/api/auth/")
        or ruta.startswith("/api/correo/baja/")
        or ruta.startswith("/api/correo/alta/")
        or ruta.startswith("/img/")
        or ruta.startswith("/fonts/")
        or ruta.startswith("/manual/")
        or ruta.startswith("/vendor/")
        or _es_activo_i18n(ruta)
    ):
        return None
    ses = _sesion_actual()
    if not ses:
        return jsonify({"ok": False, "error": "acceso sin autenticar"}), 401
    if ruta.startswith("/api/admin/") and ses.get("rol") != "admin":
        return jsonify({"ok": False, "error": "solo el administrador"}), 403
    # Prueba gratuita caducada (v2.5.13, patrón SkateDS): entra, consulta su
    # estado y puede activar una clave Pro, pero el resto de funciones se
    # cierra. Sin esto la prueba de 7 días no significaba nada.
    if ses.get("prueba_caducada") and ruta not in LIBERADAS_SIN_PRO:
        return jsonify(
            {
                "ok": False,
                "prueba_caducada": True,
                "error": "Tu prueba gratuita ha caducado. Activa una "
                "clave Pro para seguir usando LibraryDS.",
            }
        ), 403
    return None


def _cookie_sesion(resp, token):
    # Secure cuando la petición llega por TLS (add-on del Pi): la cookie no
    # viaja nunca por HTTP plano. En local (http://127.0.0.1) se queda sin
    # Secure para no romper el desarrollo.
    resp.set_cookie(
        lds_auth.COOKIE,
        token,
        max_age=30 * 86400,
        httponly=True,
        samesite="Lax",
        path="/",
        secure=request.is_secure,
    )
    return resp


@app.route("/api/auth/session")
def auth_session():
    ses = _sesion_actual()
    if not ses:
        return jsonify({"ok": True, "autenticado": False})
    cuenta = None
    if not (ses.get("invitada") or ses.get("usuario") == "Invitado"):
        cuenta = lds_auth.usuario_por_nombre(ses.get("usuario") or "")
    return jsonify(
        {
            "ok": True,
            "autenticado": True,
            "usuario": ses.get("usuario"),
            "rol": ses.get("rol"),
            "identidad": _identidad_sesion(ses),
            "invitada": bool(ses.get("invitada")),
            "prueba_caducada": bool(ses.get("prueba_caducada")),
            "prueba": _prueba_de_sesion(ses),
            "pro": _pro_de_cuenta(cuenta),
            "pago": _pago_pro(cuenta),
        }
    )


# LibraryDS Pro: 15 € / 365 dies (decisió d'Albert, 27/12/2026, com
# SoundDS i SkateDS). Payment Link del compte DETECTSTUDIO; a l'app només
# hi diu «Pagar»/«Pay» i a la pàgina de pagament es tria targeta/PayPal.
# Activació Pro manual fins que el webhook acrediti automàticament.
PAYMENT_LINK_PRO = "https://buy.stripe.com/28EdRa80O3k0aax7xta3u0c"


def _pago_pro(reg):
    """Dades del botó «Pagar» per a aquesta sessió (link + referència)."""
    reg = reg or {}
    return {
        "payment_link": PAYMENT_LINK_PRO,
        "referencia": reg.get("email") or reg.get("usuario") or "",
        "email": reg.get("email") or "",
    }


def _pro_de_cuenta(cuenta):
    """Vigencia Pro real de la cuenta (no de la sesión) y si toca avisar.

    El aviso de los 7 días se envía UNA sola vez por ciclo de vigencia: el
    registro queda en disco, así que un reinicio del servidor no lo repite.
    """
    if not cuenta:
        return None
    est = lds_auth.pro_estado(cuenta["usuario"])
    avisar = False
    if est["pro"] and lds_auth.pro_aviso_pendiente(cuenta["usuario"]):
        avisar = True
        reg = lds_auth.usuario_por_nombre(cuenta["usuario"])
        if reg and reg.get("email"):
            enviado, _ = _enviar_correo(
                reg["email"],
                "LibraryDS · tu cuenta Pro caduca en %d días" % est["dias"],
                "Hola %s:\n\nTu cuenta Pro de LibraryDS caduca en %d días.\n"
                "Para continuar sin interrupción, pide la renovación desde «Mi "
                "cuenta» → «Solicitar cuenta Pro» (el administrador la aprueba).\n"
                "Tus documentos y análisis guardados no se pierden.\n"
                % (cuenta["usuario"], est["dias"]),
            )
            # Solo se anota si el correo SALIÓ de verdad: si falló, se reintenta.
            if enviado:
                lds_auth.pro_aviso_registrar(cuenta["usuario"], True)
            else:
                avisar = False
    return {
        "pro": est["pro"],
        "dias": est["dias"],
        "desde": est["desde"],
        "hasta": est["hasta"],
        "aviso_7_dias": avisar,
    }


def _prueba_de_sesion(ses):
    """Resumen de la prueba gratuita de la sesión, para avisos y banner."""
    if not ses:
        return None
    if ses.get("rol") != "free":
        return {
            "estado": "cuenta",
            "rol": ses.get("rol"),
            "activa": True,
            "restante_s": 0,
            "dias": lds_auth.PRUEBA_DIAS,
        }
    caduca = ses.get("prueba_caduca")
    if not caduca:
        return {
            "estado": "pendiente",
            "activa": False,
            "restante_s": 0,
            "dias": lds_auth.PRUEBA_DIAS,
        }
    restante = max(0.0, float(caduca) - time.time())
    return {
        "estado": "expirada" if restante <= 0 else "activa",
        "activa": restante > 0,
        "restante_s": round(restante),
        "dias": lds_auth.PRUEBA_DIAS,
    }


@app.route("/api/auth/login", methods=["POST"])
def auth_login():
    p = request.get_json(silent=True) or {}
    reg, motivo = lds_auth.verificar(
        str(p.get("usuario", "")), str(p.get("contrasena", ""))
    )
    if not reg:
        return jsonify({"ok": False, "error": motivo}), 401
    token = lds_auth.nueva_sesion(reg)
    return _cookie_sesion(
        jsonify(
            {
                "ok": True,
                "usuario": reg["usuario"],
                "rol": lds_auth.rol_real(reg),
                "identidad": _identidad_sesion(lds_auth.sesion_de_token(token)),
                "prueba": _prueba_de_sesion(lds_auth.sesion_de_token(token)),
                "pro": _pro_de_cuenta(reg),
                "pago": _pago_pro(reg),
            }
        ),
        token,
    )


@app.route("/api/auth/invitado", methods=["POST"])
def auth_invitado():
    """Acceso Free (tier gratuito) sin cuenta: sesión de rol «free».
    No crea usuarios ni otorga derechos de pro/admin. Cada sesión anónima es
    una identidad propia (identidad única): la siguiente no hereda sus datos.

    v2.5.13: la prueba se ata al dispositivo y caduca a los 7 días, igual que
    una cuenta verificada (patrón SkateDS)."""
    p = request.get_json(silent=True) or {}
    dispositivo = str(p.get("dispositivo", "")).strip()
    # Sin identificador de dispositivo (clientes antiguos, pruebas del contrato
    # original) se mantiene el comportamiento de siempre: sesión anónima sin
    # prueba atada. El frontend siempre lo envía, así que quien usa la
    # aplicación sí tiene el control de 7 días.
    prueba = None
    if lds_auth._free_dispositivo_id(dispositivo):
        prueba, error = lds_auth.free_invitado_entrar(dispositivo, request.remote_addr)
        if error:
            return jsonify({"ok": False, "error": error}), 400
    token = lds_auth.nueva_sesion_invitada(dispositivo, request.remote_addr, prueba)
    ses = lds_auth.sesion_de_token(token)
    return _cookie_sesion(
        jsonify(
            {
                "ok": True,
                "usuario": "Invitado",
                "rol": "free",
                "identidad": _identidad_sesion(ses),
                "prueba": lds_auth.free_estado_publico(prueba),
            }
        ),
        token,
    )


@app.route("/api/auth/free/solicitar", methods=["POST"])
def auth_free_solicitar():
    """Pide el código de correo para la prueba gratuita (patrón SkateDS).

    La respuesta no revela si el correo existe: el mismo mensaje en todos los
    caminos. El código viaja en `codigo` SOLO cuando el envío real no está
    disponible (SMTP desactivado), y entonces se avisa con `pendiente_correo`
    para que el usuario sepa que nadie se lo ha mandado todavía."""
    p = request.get_json(silent=True) or {}
    email = str(p.get("email", "")).strip()
    dispositivo = str(p.get("dispositivo", "")).strip()
    if not email:
        return jsonify(
            {"ok": False, "error": "Introduce el correo para la prueba."}
        ), 400
    res = lds_auth.free_solicitar(email, request.remote_addr, dispositivo)
    if not res.get("ok"):
        return jsonify(res), 400
    if res.get("codigo"):
        _enviar_correo(
            email.lower(),
            "LibraryDS · prueba gratuita",
            f"Hola:\n\nTu código para abrir la prueba gratuita de "
            f"LibraryDS es:\n\n    {res['codigo']}\n\n"
            f"Caduca en {lds_auth.FREE_CODIGO_MINUTOS} minutos y sirve una "
            f"sola vez. Si no lo has pedido, ignora este mensaje.\n",
        )
    respuesta = {
        "ok": True,
        "estado": res.get("estado", "pendiente"),
        "mensaje": "Si el correo es válido, recibirás un código de "
        "6 cifras para abrir la prueba.",
        "pendiente_correo": not _smtp_config()["activo"],
    }
    if res.get("access_token"):
        respuesta["access_token"] = res["access_token"]
        respuesta["mensaje"] = "Prueba recuperada en este dispositivo."
    return jsonify(respuesta)


@app.route("/api/auth/free/verificar", methods=["POST"])
def auth_free_verificar():
    """Comprueba el código tecleado y abre la sesión de prueba (7 días)."""
    p = request.get_json(silent=True) or {}
    email = str(p.get("email", "")).strip()
    codigo = str(p.get("codigo", "")).strip()
    dispositivo = str(p.get("dispositivo", "")).strip()
    if not email or not codigo:
        return jsonify(
            {"ok": False, "error": "Escribe el correo y el código recibido."}
        ), 400
    res = lds_auth.free_verificar(email, codigo, request.remote_addr, dispositivo)
    if not res.get("ok"):
        return jsonify(res), 400
    if res.get("access_token"):
        # Canje en el servidor: el token abre la sesión, el usuario_id nunca
        # viaja desde el navegador (mismo diseño que SkateDS).
        reg = lds_auth.free_consumir_acceso(res["access_token"])
        if reg is None:
            return jsonify({"ok": False, "error": "el código caducó; pide otro"}), 400
        token = lds_auth.nueva_sesion_prueba(reg)
        ses = lds_auth.sesion_de_token(token)
        return _cookie_sesion(
            jsonify(
                {
                    "ok": True,
                    "usuario": "Free",
                    "rol": "free",
                    "identidad": "free_" + reg["id"],
                    "prueba": lds_auth.free_estado_publico(reg),
                    "pago": _pago_pro(reg),
                }
            ),
            token,
        )
    return jsonify(res)


@app.route("/api/auth/free/entrar", methods=["POST"])
def auth_free_entrar():
    """Canje del token de acceso de un solo uso (prueba ya verificada que se
    recupera desde un dispositivo conocido, sin correo nuevo)."""
    p = request.get_json(silent=True) or {}
    token = str(p.get("access_token", "")).strip()
    dispositivo = str(p.get("dispositivo", "")).strip()
    disp = lds_auth._free_dispositivo_id(dispositivo)
    if not token or not disp:
        return jsonify(
            {"ok": False, "error": "la prueba requiere un token de acceso válido"}
        ), 403
    reg = lds_auth.free_consumir_acceso(token)
    if reg is None:
        return jsonify(
            {"ok": False, "error": "token de acceso no válido o caducado"}
        ), 403
    if disp not in (reg.get("dispositivos") or {}):
        return jsonify(
            {"ok": False, "error": "este dispositivo no tiene la prueba asociada"}
        ), 403
    tok = lds_auth.nueva_sesion_prueba(reg)
    ses = lds_auth.sesion_de_token(tok)
    return _cookie_sesion(
        jsonify(
            {
                "ok": True,
                "usuario": "Free",
                "rol": "free",
                "identidad": "free_" + reg["id"],
                "prueba": lds_auth.free_estado_publico(reg),
                "pago": _pago_pro(reg),
            }
        ),
        tok,
    )


@app.route("/api/auth/free/estado", methods=["GET", "POST"])
def auth_free_estado():
    """Estado de la prueba de la sesión activa (para el aviso y el banner)."""
    ses = _sesion_actual()
    if not ses:
        return jsonify({"ok": False, "error": "acceso sin autenticar"}), 401
    if ses.get("invitada"):
        with lds_auth._lock:
            d = lds_auth._free_leer()
        u = d["usuarios"].get(ses.get("invitado_id")) or d["usuarios"].get(
            ses.get("invitado_id", "").replace("inv_", "")
        )
        return jsonify({"ok": True, "prueba": lds_auth.free_estado_publico(u)})
    if ses.get("usuario_id"):
        u = lds_auth.usuario_por_id(ses["usuario_id"])
        if not u:
            return jsonify({"ok": False, "error": "sesión no válida"}), 401
        return jsonify(
            {
                "ok": True,
                "prueba": {
                    "estado": "cuenta",
                    "rol": u.get("rol"),
                    "activa": True,
                    "restante_s": 0,
                    "dias": lds_auth.PRUEBA_DIAS,
                },
            }
        )
    return jsonify(
        {
            "ok": True,
            "prueba": {
                "estado": "pendiente",
                "activa": False,
                "restante_s": 0,
                "dias": lds_auth.PRUEBA_DIAS,
            },
        }
    )


@app.route("/api/auth/logout", methods=["POST"])
def auth_logout():
    lds_auth.cerrar_sesion(request.cookies.get(lds_auth.COOKIE))
    resp = jsonify({"ok": True})
    resp.delete_cookie(lds_auth.COOKIE, path="/")
    return resp


@app.route("/api/auth/cambiar-contrasena", methods=["POST"])
def auth_cambiar_contrasena():
    """Cambia la contraseña (o la define si la cuenta no tenía: cuentas
    creadas por Google/Apple). Revoca las demás sesiones de la cuenta."""
    ses = _sesion_actual()
    if not ses:
        return jsonify({"ok": False, "error": "acceso sin autenticar"}), 401
    if ses.get("invitada"):
        return jsonify(
            {
                "ok": False,
                "error": "El acceso Free anónimo no tiene cuenta: "
                "crea una para poder cambiar la contraseña.",
            }
        ), 403
    p = request.get_json(silent=True) or {}
    reg = lds_auth.usuario_por_nombre(ses["usuario"])
    if not reg:
        return jsonify({"ok": False, "error": "sesión sin cuenta"}), 400
    motivo = lds_auth.cambiar_contrasena(
        ses["usuario"],
        str(p.get("actual", "")),
        str(p.get("nueva", "")),
        excepto_token=request.cookies.get(lds_auth.COOKIE),
        sin_actual=not reg.get("hash"),
    )
    if motivo:
        return jsonify({"ok": False, "error": motivo}), 400
    return jsonify({"ok": True})


@app.route("/api/auth/activar-pro", methods=["POST"])
def auth_activar_pro():
    ses = _sesion_actual()
    if not ses:
        return jsonify({"ok": False, "error": "acceso sin autenticar"}), 401
    if ses.get("invitada") or not ses.get("usuario_id"):
        return jsonify({"ok": False, "error": "crea una cuenta para "
                        "activar Pro"}), 400
    if ses.get("rol") == "admin":
        return jsonify({"ok": False, "error": "la cuenta administradora "
                        "no necesita Pro"}), 400
    p = request.get_json(silent=True) or {}
    motivo = lds_auth.activar_pro(ses["usuario"], str(p.get("clave", "")).strip())
    if motivo:
        return jsonify({"ok": False, "error": motivo}), 400
    # La sesión vieja guardaba el rol anterior: se renueva.
    lds_auth.cerrar_sesion(request.cookies.get(lds_auth.COOKIE))
    reg = lds_auth.usuario_por_nombre(ses["usuario"])
    if not reg:
        return jsonify({"ok": False, "error": "la cuenta ya no existe"}), 400
    token = lds_auth.nueva_sesion(reg)
    return _cookie_sesion(jsonify({"ok": True, "rol": lds_auth.rol_real(reg)}), token)


# ── Recuperación de contraseña (v2.5.0) ───────────────────────────
# Respuesta SIEMPRE idéntica: no revela si el correo está registrado.
# El enlace se genera y guarda con hash; si SMTP no está configurado (hoy no
# lo está) queda en el buzón local para el administrador y el usuario recibe
# un aviso honesto de que el envío no está activo.

_RECUP_MENSAJE = (
    "Si ese correo pertenece a una cuenta, recibirás un código "
    "de recuperación de 6 cifras (válido 15 minutos)."
)


@app.route("/api/auth/recuperar/solicitar", methods=["POST"])
def auth_recuperar_solicitar():
    """Pide la recuperación: envía un CÓDIGO de 6 cifras (y un enlace).

    La respuesta es SIEMPRE la misma exista o no el correo: nunca revela si una
    dirección está registrada. Si el envío falla, se dice (sin detallar por qué)
    para que el usuario no espere un correo que no va a llegar.
    """
    p = request.get_json(silent=True) or {}
    email = str(p.get("email", "")).strip()
    if not email:
        return jsonify({"ok": False, "error": "Introduce el correo de tu cuenta."}), 400
    datos, motivo = lds_auth.solicitar_recuperacion(email)
    # La respuesta es SIEMPRE la misma: si el envío falla, el cliente NO puede
    # distinguir «no existe esa cuenta» de «existe pero no se pudo enviar»
    # (esa diferencia sería enumeración de cuentas). El fallo queda registrado
    # para el administrador (evento + buzón local), nunca en la respuesta.
    respuesta = {"ok": True, "mensaje": _RECUP_MENSAJE}
    enviado = True
    asunto_correo = cuerpo = ""
    if datos:
        base = _base_publica()
        enlace = f"{base}/?recuperar={datos['token']}"
        if datos.get("sin_contrasena"):
            # Cuenta creada con Google/Microsoft: el acceso es el proveedor.
            # Se avisa por correo (quien recibe el mensaje es el dueño del
            # buzón) pero NUNCA se fija una contraseña desde aquí.
            prov = datos.get("proveedor") or "el proveedor"
            asunto_correo = "LibraryDS · acceso a tu cuenta"
            cuerpo = (
                f"Hola:\n\nTu cuenta de LibraryDS se abre con {prov} "
                f"y no tiene contraseña propia. Entra con {prov} y, si "
                f"quieres, define una contraseña en «Mi cuenta».\n\n"
                f"Si no lo has pedido, ignora este mensaje.\n"
            )
            enviado, _error = _enviar_correo(email.lower(), asunto_correo, cuerpo)
        else:
            asunto_correo = "LibraryDS · código para cambiar la contraseña"
            cuerpo = (
                f"Hola:\n\nPara poner una contraseña nueva en LibraryDS "
                f"usa este código de 6 cifras (válido 15 minutos y un solo "
                f"uso):\n\n    {datos['codigo']}\n\n"
                f"También puedes abrir este enlace, que hace lo mismo:\n\n"
                f"{enlace}\n\nSi no lo has pedido, ignora este mensaje: "
                f"tu contraseña actual sigue funcionando.\n"
            )
            enviado, error = _enviar_correo(email.lower(), asunto_correo, cuerpo)
        if not enviado:
            # Honestidad: no se inventa un envío que no ha ocurrido. Se registra
            # para el administrador y se guarda en el buzón local, pero la
            # respuesta al usuario no cambia (no revela si la cuenta existe).
            lds_auth._evento("correo_fallido", email.lower())
            try:
                pend = lds_auth._leer_json("correos_pendientes.json", [])
                pend.append(
                    {
                        "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
                        "para": email.lower(),
                        "asunto": asunto_correo,
                        "cuerpo": cuerpo,
                        "enviado": False,
                    }
                )
                lds_auth._guardar_json("correos_pendientes.json", pend[-50:])
            except Exception:
                pass
    else:
        # Límite de peticiones: se avisa sin detallar el motivo real.
        if motivo and "límite" in motivo:
            respuesta["mensaje"] = (
                "Has pedido demasiados códigos en poco "
                "tiempo. Espera unos minutos antes de volver "
                "a intentarlo."
            )
            respuesta["limite"] = True
    # El estado del envío se comunica SIEMPRE igual (haya cuenta o no): si
    # SMTP no está activo el usuario debe saberlo, pero la respuesta no
    # puede distinguir entre correos existentes y no existentes.
    respuesta["pendiente_correo"] = not _smtp_config()["activo"]
    return jsonify(respuesta)


@app.route("/api/auth/recuperar/verificar", methods=["POST"])
def auth_recuperar_verificar():
    """Comprueba el código de 6 cifras SIN consumirlo.

    Responde igual para un código incorrecto y para un correo sin solicitud:
    no da pistas de qué direcciones existen. Si el código es correcto, el
    cliente pasa a la pantalla de la contraseña nueva.
    """
    p = request.get_json(silent=True) or {}
    email = str(p.get("email", "")).strip()
    codigo = str(p.get("codigo", "")).strip()
    if not email or not codigo:
        return jsonify({"ok": False, "error": "Falta el correo o el código."}), 400
    ok, motivo = lds_auth.validar_codigo_recuperacion(email, codigo)
    if not ok:
        return jsonify(
            {"ok": False, "error": motivo or "Código no válido o caducado."}
        ), 400
    return jsonify(
        {"ok": True, "mensaje": "Código correcto. Escribe la contraseña nueva."}
    )


@app.route("/api/auth/recuperar/confirmar", methods=["POST"])
def auth_recuperar_confirmar():
    """Fija la contraseña nueva con el código de 6 cifras o con el enlace."""
    p = request.get_json(silent=True) or {}
    token = str(p.get("token", "")).strip()
    nueva = str(p.get("nueva", ""))
    repetir = str(p.get("repetir", nueva))
    if not token:
        return jsonify({"ok": False, "error": "Falta el código recibido."}), 400
    if len(nueva) < 8:
        return jsonify(
            {"ok": False, "error": "La contraseña debe tener al menos 8 caracteres."}
        ), 400
    if nueva != repetir:
        return jsonify(
            {"ok": False, "error": "Las contraseñas nuevas no coinciden."}
        ), 400
    # `consumir_recuperacion` distingue solo: código de 6 cifras (con el correo)
    # o token del enlace en claro. No hace falta resolver nada antes.
    ok, motivo = lds_auth.consumir_recuperacion(
        token, nueva, email=str(p.get("email", "") or "")
    )
    if not ok:
        return jsonify({"ok": False, "error": motivo or "El código no es válido."}), 400
    return jsonify(
        {
            "ok": True,
            "mensaje": "Contraseña cambiada. Ya puedes iniciar sesión con la nueva.",
        }
    )


# ── Acceso con Google / Apple (v2.5.0) ────────────────────────────
# Flujo OpenID Connect completo: state + nonce + PKCE, canje y validación
# del id_token en el servidor. Sin credenciales: proveedor desactivado.


@app.route("/api/auth/oauth/estado")
def auth_oauth_estado():
    return jsonify(
        {
            "ok": True,
            "proveedores": lds_oauth.estado(),
            "smtp": _smtp_config()["activo"],
        }
    )


def _cookie_oauth(resp, nombre, valor, segundos=300):
    resp.set_cookie(
        nombre,
        valor,
        max_age=segundos,
        httponly=True,
        samesite="Lax",
        path="/",
        secure=request.is_secure,
    )
    return resp


@app.route("/api/auth/oauth/<proveedor>/inicio")
def auth_oauth_inicio(proveedor):
    if not lds_oauth.estado().get(proveedor):
        return jsonify(
            {
                "ok": False,
                "error": f"{proveedor} no está configurado "
                "(pídeselo al administrador).",
            }
        ), 400
    reto = lds_oauth.nuevo_reto()
    base = _base_publica()
    url = lds_oauth.url_autorizacion(
        proveedor,
        f"{base}/api/auth/oauth/{proveedor}/callback",
        reto["state"],
        reto["nonce"],
        reto["challenge"],
    )
    resp = redirect(url)
    _cookie_oauth(resp, "lds_oauth_state", reto["state"])
    _cookie_oauth(resp, "lds_oauth_nonce", reto["nonce"])
    _cookie_oauth(resp, "lds_oauth_verifier", reto["verifier"])
    return resp


@app.route("/api/auth/oauth/<proveedor>/callback", methods=["GET", "POST"])
def auth_oauth_callback(proveedor):
    """Google responde por query; Apple por form_post: se leen las dos."""
    params = {**request.args.to_dict(), **request.form.to_dict()}
    state = request.cookies.get("lds_oauth_state", "")
    nonce = request.cookies.get("lds_oauth_nonce", "")
    verifier = request.cookies.get("lds_oauth_verifier", "")
    base = _base_publica()
    try:
        identidad = lds_oauth.callback(proveedor, params, state, nonce, verifier, base)
    except ValueError as e:
        return redirect(f"/#auth=error&motivo={urllib.parse.quote(str(e))}")

    def _limpiar(r):
        for n in ("lds_oauth_state", "lds_oauth_nonce", "lds_oauth_verifier"):
            r.delete_cookie(n, path="/")
        return r

    reg = lds_auth.usuario_por_sub(proveedor, identidad["sub"])
    if reg:
        token = lds_auth.nueva_sesion(reg)
        r = _limpiar(redirect("/#auth=vale"))
        return _cookie_sesion(r, token)

    # Con sesión activa: la identidad se VINCULA a la cuenta en uso (la
    # persona está autenticada en la sesión Y autentica con el proveedor:
    # demuestra controlar las dos identidades; no basta con un correo).
    ses = _sesion_actual()
    usuario_ses = ses.get("usuario") if ses else None
    if usuario_ses and usuario_ses != "Invitado":
        reg = lds_auth.usuario_por_nombre(usuario_ses)
        ok, motivo = lds_auth.vincular_externo(reg, proveedor, identidad["sub"])
        if ok:
            r = _limpiar(redirect("/#auth=vinculado"))
            return r
        return _limpiar(
            redirect(
                "/#auth=error&motivo="
                + urllib.parse.quote(motivo or "no se pudo vincular")
            )
        )

    # Identidad nueva sin sesión.
    correo = identidad["email"] if identidad["email_verificado"] else None
    if correo:
        # El PROVEEDOR ha verificado el correo: la cuenta que ya lo tiene es de
        # la misma persona. Se vincula (no se crea una cuenta duplicada ni se
        # pierden documentos ni historial). Sin verificación (Microsoft no
        # siempre la envía) no se vincula nada: se pide entrar con contraseña.
        reg, motivo = lds_auth.vincular_por_email_verificado(
            proveedor, identidad["sub"], correo
        )
        if reg:
            token = lds_auth.nueva_sesion(reg)
            r = _limpiar(redirect("/#auth=vale"))
            return _cookie_sesion(r, token)
        if motivo:
            return _limpiar(
                redirect("/#auth=error&motivo=" + urllib.parse.quote(motivo))
            )
    # Sin cuenta previa (o sin correo verificable): se crea con el nombre del
    # PERFIL del proveedor, nunca con un identificador opaco si se puede evitar.
    reg, motivo = lds_auth.crear_usuario_externo(
        correo, proveedor, identidad["sub"], nombre=identidad.get("nombre")
    )
    if not reg:
        return _limpiar(
            redirect(
                "/#auth=error&motivo="
                + urllib.parse.quote(motivo or "no se pudo crear la cuenta")
            )
        )
    token = lds_auth.nueva_sesion(reg)
    r = _limpiar(redirect("/#auth=vale"))
    return _cookie_sesion(r, token)


def _cuenta_sesion():
    """(ses, registro) de la cuenta de la sesión, o (None, motivo) si la
    sesión es anónima (acceso Free) o ya no tiene cuenta.

    Defensa obligatoria: las sesiones anónimas se llaman «Invitado»; sin esta
    comprobación podrían operar sobre una cuenta real con ese nombre.

    v3.20.24 · si el nombre guardado en la sesión ya no existe porque otra
    pestaña acaba de cambiar el nombre de la cuenta, se resuelve por
    `usuario_id` (identificador estable que `nueva_sesion` guarda desde siempre):
    así una pestaña abierta no se queda sin cuenta por un cambio de nombre.
    """
    ses = _sesion_actual()
    if not ses:
        return None, (jsonify({"ok": False, "error": "acceso sin autenticar"}), 401)
    if ses.get("invitada") or ses.get("usuario") == "Invitado":
        return None, (
            jsonify(
                {"ok": False, "error": "El acceso Free anónimo no tiene cuenta propia."}
            ),
            403,
        )
    reg = lds_auth.usuario_por_nombre(ses.get("usuario") or "")
    if not reg and ses.get("usuario_id"):
        reg = lds_auth.usuario_por_id(ses["usuario_id"])
    if not reg:
        return None, (jsonify({"ok": False, "error": "sesión sin cuenta"}), 400)
    return (ses, reg), None


@app.route("/api/auth/sesiones/cerrar-todas", methods=["POST"])
def auth_cerrar_sesiones():
    """Cierra TODAS las sesiones de la cuenta salvo la que hace la petición:
    util cuando alguien entró desde un dispositivo que ya no controla."""
    cuenta, error = _cuenta_sesion()
    if error:
        return error
    ses, reg = cuenta
    token_actual = request.cookies.get(lds_auth.COOKIE)
    sesiones = lds_auth._leer_json("sesiones.json", {})
    cerradas = sum(
        1
        for t, s in sesiones.items()
        if s.get("usuario") == reg["usuario"] and t != token_actual
    )
    lds_auth.revocar_sesiones(reg["usuario"], excepto=token_actual)
    lds_auth._evento("cierre_sesiones_remotas", reg["usuario"])
    return jsonify({"ok": True, "sesiones_cerradas": cerradas})


@app.route("/api/auth/metodos")
def auth_metodos():
    cuenta, error = _cuenta_sesion()
    if error:
        return error
    _, reg = cuenta
    return jsonify(
        {
            "ok": True,
            "usuario": reg["usuario"],
            "email": str(reg.get("email") or ""),
            "metodos": lds_auth.metodos_acceso(reg),
            "proveedores": lds_oauth.estado(),
        }
    )


@app.route("/api/auth/nombre", methods=["POST"])
def auth_cambiar_nombre():
    """Cambia el nombre visible de la cuenta (control de unicidad real)."""
    cuenta, error = _cuenta_sesion()
    if error:
        return error
    _ses, reg = cuenta
    p = request.get_json(silent=True) or {}
    nuevo = str(p.get("nombre", ""))
    # v3.20.24 · se pasa el id de la cuenta: la identidad es estable, el nombre
    # no. Sin esto, dos peticiones simultáneas de la misma cuenta se respondían
    # con un falso «Nombre de usuario ya en uso».
    ok, motivo = lds_auth.renombrar_usuario(
        reg["usuario"], nuevo, id_cuenta=reg.get("id")
    )
    if not ok:
        # Mensaje EXACTO cuando el nombre está ocupado (lo exige la interfaz).
        return jsonify({"ok": False, "error": motivo}), 400
    nombre_nuevo = lds_auth.nombre_valido(nuevo)[0]
    if nombre_nuevo != reg["usuario"]:
        _migrar_identidad_nombre(reg["usuario"], nombre_nuevo)
    return jsonify(
        {
            "ok": True,
            "usuario": nombre_nuevo,
            "mensaje": "Nombre de usuario actualizado.",
        }
    )


@app.route("/api/auth/nombre/disponible")
def auth_nombre_disponible():
    """¿Está libre ese nombre? (la comprobación final es siempre la del
    servidor al guardar: esto solo informa mientras se escribe)."""
    cuenta, error = _cuenta_sesion()
    if error:
        return error
    _ses, reg = cuenta
    nombre = str(request.args.get("nombre", ""))
    valido, motivo = lds_auth.nombre_valido(nombre)
    if not valido:
        return jsonify({"ok": True, "disponible": False, "motivo": motivo})
    propio = nombre.strip().lower() == reg["usuario"].strip().lower()
    if propio or lds_auth.nombre_disponible(nombre):
        return jsonify({"ok": True, "motivo": None, "disponible": True})
    # Mismo mensaje que al guardar: el usuario ve lo mismo mientras escribe y
    # al confirmar (la decisión final es siempre la del servidor).
    return jsonify(
        {
            "ok": True,
            "disponible": False,
            "motivo": "Nombre de usuario ya en uso, prueba otro",
        }
    )


@app.route("/api/auth/pro", methods=["GET"])
def auth_pro_estado():
    """Vigencia Pro, días restantes y estado de la solicitud de la cuenta."""
    cuenta, error = _cuenta_sesion()
    if error:
        return error
    _ses, reg = cuenta
    est = lds_auth.pro_estado(reg["usuario"])
    pendiente = next(
        (
            s2
            for s2 in lds_auth.pro_solicitudes(reg["usuario"])
            if s2.get("estado") == "pendiente"
        ),
        None,
    )
    return jsonify(
        {
            "ok": True,
            "usuario": reg["usuario"],
            "rol": lds_auth.rol_real(reg),
            "pro": est,
            "solicitud_pendiente": bool(pendiente),
            "ultima_solicitud": (lds_auth.pro_solicitudes(reg["usuario"]) or [{}])[
                -1
            ].get("estado"),
        }
    )


@app.route("/api/auth/pro/solicitar", methods=["POST"])
def auth_pro_solicitar():
    """Pide una cuenta Pro (nunca se la concede a sí mismo)."""
    cuenta, error = _cuenta_sesion()
    if error:
        return error
    _ses, reg = cuenta
    ok, motivo = lds_auth.pro_solicitar(reg["usuario"])
    if not ok:
        return jsonify({"ok": False, "error": motivo}), 400
    # El administrador recibe el aviso por correo si el envío está activo.
    try:
        admins = [
            u
            for u in lds_auth._leer_json("usuarios.json", {"usuarios": []})["usuarios"]
            if u.get("rol") == "admin" and u.get("email")
        ]
        for a in admins[:3]:
            _enviar_correo(
                a["email"],
                "LibraryDS · solicitud de cuenta Pro",
                "El usuario %s ha solicitado una cuenta Pro.\n"
                "Revísala en Administración → Solicitudes Pro.\n" % reg["usuario"],
            )
    except Exception:
        pass
    return jsonify(
        {
            "ok": True,
            "mensaje": "Solicitud enviada. El administrador la revisará y te avisará.",
        }
    )


@app.route("/api/auth/vinculos", methods=["POST"])
def auth_vincular():
    cuenta, error = _cuenta_sesion()
    if error:
        return error
    _ses, reg = cuenta
    p = request.get_json(silent=True) or {}
    proveedor = str(p.get("proveedor", ""))
    id_token = str(p.get("id_token", ""))
    if not id_token:
        return jsonify({"ok": False, "error": "Falta la identidad del proveedor."}), 400
    try:
        identidad = lds_oauth.validar_id_token(proveedor, id_token, None)
    except ValueError as e:
        return jsonify({"ok": False, "error": str(e)}), 400
    ok, motivo = lds_auth.vincular_externo(reg, proveedor, identidad["sub"])
    if not ok:
        return jsonify({"ok": False, "error": motivo}), 400
    return jsonify({"ok": True, "metodos": lds_auth.metodos_acceso(reg)})


@app.route("/api/auth/vinculos/<proveedor>", methods=["DELETE"])
def auth_desvincular(proveedor):
    cuenta, error = _cuenta_sesion()
    if error:
        return error
    _ses, reg = cuenta
    ok, motivo = lds_auth.desvincular_externo(reg, proveedor)
    if not ok:
        return jsonify({"ok": False, "error": motivo}), 400
    return jsonify({"ok": True, "metodos": lds_auth.metodos_acceso(reg)})


# (El cambio de contraseña vive SOLO en /api/auth/cambiar-contrasena: se
# eliminó el endpoint duplicado /api/auth/contrasena para no mantener dos
# rutas con la misma función.)


# ── Administración: acceso con Google/Apple y correo (solo admin) ──


@app.route("/api/admin/oauth")
def admin_oauth_estado():
    return jsonify(
        {"ok": True, "config": lds_oauth.resumen_config(), "activo": lds_oauth.estado()}
    )


@app.route("/api/admin/oauth", methods=["POST"])
def admin_oauth_guardar():
    p = request.get_json(silent=True) or {}
    proveedor = str(p.get("proveedor", ""))
    if proveedor not in ("google", "microsoft", "apple"):
        return jsonify({"ok": False, "error": "proveedor no válido"}), 400
    valores = p.get("valores", {})
    if valores is None:
        valores = {}
    if not isinstance(valores, dict):
        return jsonify({"ok": False, "error": "valores no válidos"}), 400
    lds_oauth.fijar_config(proveedor, valores)
    return jsonify({"ok": True, "activo": lds_oauth.estado()})


@app.route("/api/admin/correo")
def admin_correo_estado():
    cfg = _smtp_config()
    cfg.pop("contrasena", None)
    pend = lds_auth._leer_json("correos_pendientes.json", [])
    return jsonify(
        {
            "ok": True,
            "smtp": cfg,
            "pendientes": len([c for c in pend if not c.get("enviado")]),
        }
    )


@app.route("/api/admin/correo", methods=["POST"])
def admin_correo_guardar():
    p = request.get_json(silent=True) or {}
    # Validación antes de tocar nada (auditoria 2026-12-23: un puerto
    # «abc» guardado tumbaba con 500 todas las rutas de correo).
    puerto = str(p.get("smtp_puerto", "") or "").strip()
    if puerto:
        try:
            puerto_n = int(puerto)
        except ValueError:
            return jsonify({"ok": False, "error": "puerto SMTP no válido"}), 400
        if not 1 <= puerto_n <= 65535:
            return jsonify({"ok": False, "error": "puerto SMTP no válido"}), 400
    for campo in ("smtp_desde",):
        valor = str(p.get(campo, "") or "").strip()
        if valor and not lds_auth.email_valido(valor):
            return jsonify({"ok": False, "error": "correo remitente no válido"}), 400
    host = str(p.get("smtp_host", "") or "").strip()
    if host and (any(ch.isspace() for ch in host) or "/" in host):
        return jsonify({"ok": False, "error": "host SMTP no válido"}), 400
    c = lds_auth._leer_json("config_ia.json", {})
    for campo in (
        "smtp_host",
        "smtp_puerto",
        "smtp_usuario",
        "smtp_desde",
    ):
        valor = str(p.get(campo, "") or "").strip()
        if valor:
            c[campo] = valor
        else:
            c.pop(campo, None)
    # La contraseña vacía CONSERVA la guardada (el panel nunca la rellena;
    # antes guardar cualquier cambio la borraba y desactivaba el envío).
    # Para borrarla de verdad: smtp_contrasena_borrar=true.
    nueva_clave = str(p.get("smtp_contrasena", "") or "")
    if p.get("smtp_contrasena_borrar"):
        c.pop("smtp_contrasena", None)
    elif nueva_clave.strip():
        c["smtp_contrasena"] = nueva_clave.strip()
    c["smtp_starttls"] = bool(p.get("smtp_starttls", True))
    c["smtp_activo"] = bool(p.get("smtp_activo", False)) and bool(
        c.get("smtp_host") and c.get("smtp_contrasena")
    )
    lds_auth._guardar_json("config_ia.json", c, modo=0o600)
    cfg = _smtp_config()
    cfg.pop("contrasena", None)
    return jsonify({"ok": True, "smtp": cfg})


@app.route("/api/admin/pro/solicitudes")
def admin_pro_solicitudes():
    """Solicitudes de cuenta Pro recibidas (solo admin)."""
    sol = lds_auth.pro_solicitudes()
    sol.sort(key=lambda x: x.get("pedida", 0), reverse=True)
    return jsonify({"ok": True, "solicitudes": sol})


@app.route("/api/admin/pro/resolver", methods=["POST"])
def admin_pro_resolver():
    """Aprueba o rechaza una solicitud (solo admin).

    Aprobar convierte la cuenta en Pro con 365 días de vigencia real.
    """
    p = request.get_json(silent=True) or {}
    usuario = str(p.get("usuario", "") or "").strip()
    aprobar = bool(p.get("aprobar"))
    motivo = str(p.get("motivo", "") or "").strip()
    if not usuario:
        return jsonify({"ok": False, "error": "Falta el usuario."}), 400
    admin_nombre = (_sesion_actual() or {}).get("usuario") or "admin"
    ok, msg = lds_auth.pro_resolver(usuario, aprobar, admin_nombre, motivo)
    if not ok:
        return jsonify({"ok": False, "error": msg}), 400
    if aprobar:
        # Se avisa al usuario por correo (si el envío está activo).
        reg = lds_auth.usuario_por_nombre(usuario)
        if reg and reg.get("email"):
            est = lds_auth.pro_estado(usuario)
            _enviar_correo(
                reg["email"],
                "LibraryDS · tu cuenta Pro está activa",
                "¡Hola! Tu cuenta Pro de LibraryDS está aprobada.\n"
                "Vigencia: %d días (hasta %s).\n"
                "Ya puedes usar todas las funciones Pro.\n"
                % (
                    est["dias"],
                    time.strftime("%d/%m/%Y", time.localtime(est["hasta"])),
                ),
            )
    return jsonify(
        {
            "ok": True,
            "mensaje": "Solicitud aprobada." if aprobar else "Solicitud rechazada.",
        }
    )


@app.route("/api/admin/correo/prueba", methods=["POST"])
def admin_correo_prueba():
    """Envía un correo REAL de prueba y dice si el servidor lo aceptó.

    No inventa un envío: devuelve el resultado verdadero de la operación.
    """
    p = request.get_json(silent=True) or {}
    para = str(p.get("para", "") or "").strip()
    if not para:
        cfg = _smtp_config()
        para = str(cfg.get("usuario") or cfg.get("desde") or "").strip()
    if not para:
        return jsonify({"ok": False, "error": "Indica una dirección de destino."}), 400
    if "@" not in para:
        return jsonify(
            {"ok": False, "error": "La dirección no tiene formato de correo."}
        ), 400
    if not (
        _smtp_config()["activo"]
        and _smtp_config()["host"]
        and _smtp_config()["contrasena"]
    ):
        return jsonify(
            {
                "ok": False,
                "error": "El envío está inactivo: guarda primero la "
                "configuración SMTP.",
            }
        ), 400
    enviado, motivo = _enviar_correo(
        para,
        "LibraryDS · correo de prueba",
        "Este es un correo de prueba enviado desde la administración de "
        "LibraryDS.\n\nSi lo estás leyendo, el envío SMTP funciona "
        "correctamente.\n",
    )
    if not enviado:
        return jsonify(
            {"ok": False, "error": "No se pudo enviar: %s" % (motivo or "error")}
        ), 400
    return jsonify(
        {"ok": True, "para": para, "mensaje": "Correo de prueba enviado a %s." % para}
    )


@app.route("/api/admin/eventos")
def admin_eventos():
    """Registro de eventos de seguridad (sin secretos): solo lectura."""
    eventos = lds_auth._leer_json("eventos_seguridad.json", [])
    if not isinstance(eventos, list):
        eventos = []
    return jsonify({"ok": True, "eventos": eventos[-25:][::-1]})


@app.route("/api/admin/correos-pendientes")
def admin_correos_pendientes():
    """Buzón local: enlaces generados que aún no se han podido enviar
    (SMTP sin configurar). Solo para el administrador; sin secretos."""
    pend = lds_auth._leer_json("correos_pendientes.json", [])
    return jsonify(
        {"ok": True, "pendientes": [c for c in pend if not c.get("enviado")][-10:]}
    )


# ──────────────────────────────────────────────────────────────────────────────
#  Correo a los usuarios (v3.20.9, encargo CORREO-ADMIN-001)
#
#  Las páginas de baja/alta son PÚBLICAS: el enlace llega en el correo y quien
#  lo pulsa no tiene por qué haber entrado en la app. Van con token personal e
#  intransferible, y solo cambian una bandera: nada de sesiones ni de datos.
# ──────────────────────────────────────────────────────────────────────────────
@app.route("/api/correo/baja/<token>", methods=["GET", "POST"])
def api_correo_baja(token):
    """Baja de los avisos: reversible, y el administrador la respeta.

    v3.23.0 · acepta también POST: los botones de «cancelar suscripción» de
    Gmail, Yahoo y Outlook exigen que la URL del `List-Unsubscribe` responda a
    POST (RFC 8058). GET sigue funcionando igual para quien abre el enlace.
    """
    import correo_envio

    idioma = str(request.args.get("i") or request.form.get("i") or "es")
    if idioma not in correo_envio.IDIOMAS:
        idioma = "es"
    ok, _ = correo_envio.baja_por_token(token, idioma)
    textos = correo_envio.PAGINAS[idioma]
    texto = textos["baja" if ok else "invalido"]
    # v3.20.10: la pagina de baja ofrece VOLVER a activarlos (reversible sin
    # depender del administrador).
    acciones = (
        [
            (
                textos["reactivar"],
                "%s/api/correo/alta/%s?i=%s"
                % (_base_publica().rstrip("/"), token, idioma),
            )
        ]
        if ok
        else []
    )
    return Response(
        _pagina_correo(texto, idioma, "baja", acciones), mimetype="text/html"
    )


@app.route("/api/correo/alta/<token>")
def api_correo_alta(token):
    """Reactivación desde el propio correo."""
    import correo_envio

    idioma = str(request.args.get("i") or "es")
    if idioma not in correo_envio.IDIOMAS:
        idioma = "es"
    ok, _ = correo_envio.alta_por_token(token, idioma)
    texto = correo_envio.PAGINAS[idioma]["alta" if ok else "invalido"]
    return Response(
        _pagina_correo(texto, idioma, "alta" if ok else "baja", []),
        mimetype="text/html",
    )


def _pagina_correo(texto, idioma, accion, acciones=()):
    """Página sencilla y legible: qué ha pasado, cómo volver atrás y —desde
    v3.20.10— el enlace para reactivar los avisos sin depender de nadie."""
    import correo_envio

    volver = {
        "es": "Volver a LibraryDS",
        "ca": "Tornar a LibraryDS",
        "en": "Back to LibraryDS",
    }[idioma]
    titulo = {
        "es": "Avisos de LibraryDS",
        "ca": "Avisos de LibraryDS",
        "en": "LibraryDS notices",
    }[idioma]
    base = _base_publica()
    # Bloque de acciones suelto (con .format, no con %): si se mezclara con el
    # formateo de la plantilla, los %s se contarían mal y la página reventaría.
    acciones_html = "".join(
        '<p style="text-align:center;margin-top:12px">'
        '<a href="{}" style="color:#a4552d;font-weight:600">{}</a></p>'.format(
            correo_envio._escapar(url), correo_envio._escapar(etiqueta)
        )
        for etiqueta, url in (acciones or [])
        if url
    )
    plantilla = (
        '<!DOCTYPE html><html lang="%s"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        "<title>%s</title></head>"
        '<body style="margin:0;padding:32px;background:#f6efe6;'
        "font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,"
        'Helvetica,Arial,sans-serif;color:#3d3129">'
        '<div style="max-width:520px;margin:0 auto;background:#fff;'
        'border:1px solid #e6dbc9;border-radius:14px;padding:26px">'
        '<div style="text-align:center;margin-bottom:16px">'
        '<img src="%s/img/icono-192.png" width="64" height="64" '
        'alt="LibraryDS" style="border-radius:14px">'
        '<div style="font-family:Georgia,serif;font-size:20px;'
        'font-weight:700;margin-top:8px">LibraryDS</div></div>'
        '<p style="font-size:15px;line-height:1.6">%s</p>'
        + acciones_html
        + '<p style="text-align:center;margin-top:22px">'
        '<a href="%s/" style="color:#a4552d">%s</a></p>'
        "</div></body></html>"
    )
    # El formateo va DESPUÉS de concatenar: % une más que +, así que sin
    # estos paréntesis se formatearía solo el último trozo (TypeError medido).
    return plantilla % (
        idioma,
        titulo,
        base,
        correo_envio._escapar(texto),
        base,
        volver,
    )


@app.route("/api/admin/correo/redaccion")
def api_admin_correo_redaccion():
    """Lo que necesita el cuadro flotante: plantillas, usuarios y bajas.

    v3.20.14 · además las novedades REALES de la versión en curso, en el idioma
    de la interfaz, para que la plantilla de «Novetats» se rellene con ellas en
    lugar de quedarse con los huecos.

    Nunca viaja la contraseña SMTP: solo si está activo y quién es el
    remitente visible.
    """
    import correo_envio

    cfg = correo_envio._smtp_config()
    usuarios = [
        {
            "usuario": u.get("usuario") or "",
            "email": u.get("email") or "",
            "rol": u.get("rol") or "",
        }
        for u in lds_auth._leer_json("usuarios.json", {"usuarios": []})["usuarios"]
    ]
    # Las novedades reales de la versión en curso, en el idioma de la interfaz:
    # vienen cacheadas por novedades.py.
    try:
        with open(
            os.path.join(
                os.path.dirname(os.path.abspath(__file__)), "..", "CHANGELOG.md"
            ),
            encoding="utf-8",
        ) as f:
            changelog = f.read()
    except OSError:
        changelog = ""
    import novedades as _nov

    idioma = lds_i18n.actual()
    puntos = _nov.traducir_puntos(
        _nov.puntos_version(changelog, _version_local(), solo_usuario=True),
        _version_local(), idioma
    )
    return jsonify(
        {
            "ok": True,
            "smtp": {
                "activo": bool(cfg["activo"]),
                "remitente": correo_envio._remitente_visible(cfg),
            },
            "idiomas": list(correo_envio.IDIOMAS),
            "categorias": list(correo_envio.CATEGORIAS),
            "asuntos": correo_envio.ASUNTOS,
            "plantillas": correo_envio.PLANTILLAS,
            "usuarios": usuarios,
            "bajas": correo_envio.listar_bajas(),
            "novedades": {"version": _version_local(), "puntos": puntos},
            "base": _base_publica(),
        }
    )


@app.route("/api/admin/correo/reactivar", methods=["POST"])
def api_admin_correo_reactivar():
    """El administrador vuelve a activar los avisos de una cuenta (reversible)."""
    import correo_envio

    p = request.get_json(silent=True) or {}
    usuario = str(p.get("usuario") or "").strip()
    if not usuario:
        return jsonify({"ok": False, "error": "falta el usuario"}), 400
    if not correo_envio.reactivar(usuario):
        return jsonify({"ok": False, "error": "esa cuenta no estaba de baja"}), 400
    return jsonify({"ok": True, "usuario": usuario})


@app.route("/api/admin/correo/previa", methods=["POST"])
def api_admin_correo_previa():
    """Vista previa REAL del correo: el HTML que verá el destinatario.

    v3.20.19 · el propietario lo pidió expreso: «debería mostrarme un panel
    flotante con el formato, estilo y color, tal cual se ve el correo que va a
    recibir el usuario, con los datos correctos». Se renderiza con el mismo
    `html_correo` que se usa al enviar, así que lo que se ve es lo que se
    manda. Si se cambia algo, se vuelve a pedir y se ve reflejado.
    """
    import correo_envio

    p = request.get_json(silent=True) or {}
    idioma = str(p.get("idioma") or "es")
    if idioma not in correo_envio.IDIOMAS:
        idioma = "es"
    asunto = str(p.get("asunto") or "").strip()
    cuerpo = str(p.get("cuerpo") or "")
    # El nombre se resuelve como en el envío real: con la cuenta elegida si
    # solo hay una, o con un saludo neutro.
    usuarios = lds_auth._leer_json("usuarios.json", {"usuarios": []})["usuarios"]
    pedidos = [str(u).strip() for u in (p.get("destinatarios") or []) if str(u).strip()]
    nombre = ""
    if len(pedidos) == 1:
        for u in usuarios:
            if u.get("usuario") == pedidos[0]:
                nombre = u.get("usuario") or ""
                break
    else:
        for u in pedidos:
            if any(x.get("usuario") == u and x.get("email") for x in usuarios):
                nombre = u
                break
    cuerpo_final = correo_envio.construir_texto(
        cuerpo,
        nombre,
        str(p.get("hora_inicio") or ""),
        str(p.get("hora_fin") or ""),
        str(p.get("zona") or ""),
    )
    # Prèvia REAL: logo y enlace de baja como en el envío (antes la
    # prèvia salía sin logo ni baja, y aceptaba URLs del cliente).
    base = _base_publica()
    enlace_baja = ""
    if nombre:
        enlace_baja, _alta = correo_envio.enlaces_baja(base, nombre, idioma)
    html = correo_envio.html_correo(
        cuerpo_final,
        idioma,
        enlace_baja,
        base.rstrip("/") + correo_envio.LOGO_RUTA if base else "",
        asunto[:200],
    )
    return jsonify(
        {
            "ok": True,
            "html": html,
            "asunto": asunto,
            "para": nombre or correo_envio.nombre_amable(""),
            "idioma": idioma,
        }
    )


@app.route("/api/admin/correo/enviar", methods=["POST"])
def api_admin_correo_enviar():
    """Envía el correo redactado. Honesto: ni un envío que no ha ocurrido."""
    import correo_envio

    p = request.get_json(silent=True) or {}
    idioma = str(p.get("idioma") or "es")
    if idioma not in correo_envio.IDIOMAS:
        return jsonify({"ok": False, "error": "idioma no válido"}), 400
    asunto = str(p.get("asunto") or "").strip()
    cuerpo = str(p.get("cuerpo") or "")
    if not asunto or not cuerpo.strip():
        return jsonify({"ok": False, "error": "falta el asunto o el cuerpo"}), 400
    if len(asunto) > 200 or len(cuerpo) > 20000:
        return jsonify({"ok": False, "error": "asunto o cuerpo demasiado largo"}), 400
    pedidos_raw = p.get("destinatarios") or []
    if not isinstance(pedidos_raw, list):
        return jsonify({"ok": False, "error": "destinatarios no válidos"}), 400
    # Sin duplicados: repetir un nombre no envía dos correos.
    pedidos = list(dict.fromkeys(
        str(u).strip() for u in pedidos_raw if str(u).strip()))
    if not pedidos:
        return jsonify({"ok": False, "error": "no hay destinatarios"}), 400
    todos = {
        u.get("usuario") or "": u
        for u in lds_auth._leer_json("usuarios.json", {"usuarios": []})["usuarios"]
    }
    # Solo cuentas con correo: las demás no tienen a dónde enviar.
    destinatarios = [
        {"usuario": u, "email": (todos.get(u) or {}).get("email") or ""}
        for u in pedidos
        if u in todos
    ]
    con_correo = [d for d in destinatarios if d["email"]]
    sin_correo = [d["usuario"] for d in destinatarios if not d["email"]]
    sin_correo += [u for u in pedidos if u not in todos]
    if not con_correo:
        return jsonify({"ok": False, "error": "ningún destinatario tiene correo"}), 400
    resumen = correo_envio.enviar_a(
        con_correo,
        asunto,
        cuerpo,
        idioma,
        base=_base_publica(),
        hora_inicio=str(p.get("hora_inicio") or ""),
        hora_fin=str(p.get("hora_fin") or ""),
        zona=str(p.get("zona") or ""),
    )
    if not resumen["enviados"]:
        # Nada enviado: se dice por qué y no se confirma nada.
        return jsonify(
            {
                "ok": False,
                "error": resumen.get("motivo") or "no se ha podido enviar",
                "sin_correo": sin_correo,
                "omitidos": resumen["omitidos"],
                "fallidos": resumen["fallidos"],
            }
        ), 400
    lds_auth._evento(
        "correo_admin", "%d destinatarios · %s" % (resumen["enviados"], asunto[:60])
    )
    return jsonify(
        {
            "ok": True,
            "enviados": resumen["enviados"],
            "omitidos": resumen["omitidos"],
            "fallidos": resumen["fallidos"],
            "sin_correo": sin_correo,
        }
    )


# ── Correo automático de Novedades (v3.22.0, solo admin) ───────────────────
@app.route("/api/admin/correo/automatico")
def api_admin_correo_automatico_estado():
    """Estado del envío automático: configuración, próximo y último envío."""
    import correo_novedades_auto as _cna

    return jsonify(_cna.estado())


@app.route("/api/admin/correo/automatico", methods=["POST"])
def api_admin_correo_automatico_guardar():
    """Guarda la configuración (activo, hora:minuto, modo y cada cuánto)."""
    import correo_novedades_auto as _cna

    p = request.get_json(silent=True) or {}
    cfg, errores = _cna.validar(p)
    if errores:
        return jsonify({"ok": False, "errores": errores}), 400
    _cna.guardar(cfg)
    lds_auth._evento(
        "correo_automatico_cfg",
        "%s · %s cada %s %s"
        % (
            "activo" if cfg["activo"] else "inactivo",
            cfg["hora"],
            cfg["cada"],
            cfg["modo"],
        ),
    )
    return jsonify(_cna.estado())


@app.route("/api/admin/correo/automatico/probar", methods=["POST"])
def api_admin_correo_automatico_probar():
    """Envía UN correo real de prueba al correo del administrador.

    Honesto: devuelve el resultado verdadero del envío, no una simulación.
    """
    import correo_novedades_auto as _cna

    ses = _sesion_actual()
    admin = (ses or {}).get("usuario") or ""
    destino = ""
    for u in lds_auth._leer_json("usuarios.json", {"usuarios": []})["usuarios"]:
        if u.get("usuario") == admin and u.get("email"):
            destino = str(u["email"]).strip()
            break
    if not destino:
        return jsonify(
            {
                "ok": False,
                "error": "tu cuenta de administrador no tiene correo "
                "guardado: añádelo para poder probar.",
            }
        ), 400
    cfg = _cna.leer()
    idioma = cfg.get("idioma", "es")
    puntos = _cna._puntos_actuales(idioma)
    if not puntos:
        return jsonify(
            {"ok": False, "error": "la versión en curso no tiene novedades que enviar."}
        ), 400
    version = _cna._version_actual()
    # v3.23.1 · la prueba envía el MISMO correo que saldrá solo: HTML, logo,
    # enlace de baja y las cabeceras de entregabilidad (medido: la ruta usaba
    # el envío simple, sin nada de eso, así que la prueba no representaba el
    # correo real).
    import correo_envio as _ce_prueba

    cuerpo_txt = _cna.cuerpo(idioma, puntos, version)
    baja, _alta = _ce_prueba.enlaces_baja(cfg.get("base"), admin, idioma)
    html = _ce_prueba.html_correo(
        cuerpo_txt,
        idioma,
        baja,
        (cfg.get("base") or "").rstrip("/") + _ce_prueba.LOGO_RUTA,
        _cna.asunto(idioma, version),
    )
    enviado, motivo = _enviar_correo(
        destino, _cna.asunto(idioma, version), cuerpo_txt, enlace_baja=baja, html=html
    )
    if not enviado:
        return jsonify(
            {"ok": False, "error": "No se pudo enviar: %s" % (motivo or "error")}
        ), 400
    lds_auth._evento("correo_automatico_prueba", destino)
    return jsonify(
        {
            "ok": True,
            "para": destino,
            "mensaje": "Correo de prueba enviado a %s." % destino,
        }
    )


@app.route("/api/admin/correo/automatico/ejecutar", methods=["POST"])
def api_admin_correo_automatico_ejecutar():
    """Ejecuta una ronda AHORA (mismo camino que el programador automático)."""
    import correo_novedades_auto as _cna

    resumen = _cna.ciclo(forzar=True)
    if not resumen.get("envio"):
        return jsonify(
            {
                "ok": False,
                "motivo": resumen.get("motivo"),
                "destinatarios": resumen.get("destinatarios", 0),
            }
        ), 400
    return jsonify(
        {
            "ok": True,
            "enviados": resumen["enviados"],
            "fallidos": resumen["fallidos"],
            "omitidos": resumen["omitidos"],
            "version": resumen["version"],
            "motivo": resumen.get("motivo"),
        }
    )


# ── Administración (solo rol admin; protegido en el gancho de arriba) ──


def _ultimo_admin(usuario_actual=None):
    datos = lds_auth._leer_json("usuarios.json", {"usuarios": []})
    admins = [
        u
        for u in datos["usuarios"]
        if u.get("rol") == "admin" and u.get("estado") == "activo"
    ]
    if usuario_actual is None:
        return len(admins) <= 1
    return len(admins) <= 1 and any(u.get("usuario") == usuario_actual for u in admins)


def _migrar_identidad_nombre(viejo, nuevo):
    """Los datos que van por nombre siguen a la cuenta renombrada
    (auditoria 2026-12-23: antes renombrar dejaba libros/documentos
    huérfanos y el nombre liberado los heredaba al recrearse)."""
    try:
        lds_esc.migrar_usuario(viejo, nuevo)
    except Exception:
        pass
    try:
        correo_envio.migrar_usuario(viejo, nuevo)
    except Exception:
        pass
    try:
        import novedades as _nov
        _nov.migrar_usuario(viejo, nuevo)
    except Exception:
        pass
    lds_auth.migrar_nombre_datos(viejo, nuevo)
    with _ORQ_CANDADO:
        for doc in DOCUMENTOS.values():
            if doc.get("usuario") == viejo:
                doc["usuario"] = nuevo
    for nombre in list(PROPIETARIOS_ARCHIVOS):
        if PROPIETARIOS_ARCHIVOS[nombre] == viejo:
            PROPIETARIOS_ARCHIVOS[nombre] = nuevo
    _propietarios_guardar()
    # .texto.json persistidos
    try:
        for ruta in _glob_docs.glob(os.path.join(
                app.config["UPLOAD_FOLDER"], "*.texto.json")):
            try:
                with open(ruta, encoding="utf-8") as f:
                    d = _json_docs.load(f)
                if isinstance(d, dict) and d.get("usuario") == viejo:
                    d["usuario"] = nuevo
                    with open(ruta, "w", encoding="utf-8") as f:
                        _json_docs.dump(d, f, ensure_ascii=False)
                    os.chmod(ruta, 0o600)
            except Exception:
                continue
    except Exception:
        pass


def _purgar_datos_usuario(usuario):
    """Borra los datos del usuario borrado para que recrear el mismo
    nombre no herede nada (auditoria 2026-12-23)."""
    resumen = {}
    try:
        resumen["escritor"] = lds_esc.borrar_todo_usuario(usuario)
    except Exception:
        resumen["escritor"] = {}
    try:
        correo_envio.quitar_usuario(usuario)
    except Exception:
        pass
    try:
        import novedades as _nov
        _nov.quitar_usuario(usuario)
    except Exception:
        pass
    lds_auth.purgar_datos_cuenta(usuario)
    # Documentos subidos: memoria, fichero, texto persistido y registro.
    borrados = 0
    with _ORQ_CANDADO:
        ids = [i for i, d in DOCUMENTOS.items()
               if d.get("usuario") == usuario]
        nombres = [DOCUMENTOS[i].get("nombre") for i in ids]
        for i in ids:
            DOCUMENTOS.pop(i, None)
    for nombre in [n for n in nombres if n]:
        for ruta in (os.path.join(app.config["UPLOAD_FOLDER"], nombre),
                     _ruta_texto_doc(nombre)):
            try:
                os.remove(ruta)
                borrados += 1
            except OSError:
                pass
    for nombre in list(PROPIETARIOS_ARCHIVOS):
        if PROPIETARIOS_ARCHIVOS[nombre] == usuario:
            PROPIETARIOS_ARCHIVOS.pop(nombre, None)
            ruta = os.path.join(app.config["UPLOAD_FOLDER"], nombre)
            try:
                os.remove(ruta)
            except OSError:
                pass
            try:
                os.remove(_ruta_texto_doc(nombre))
            except OSError:
                pass
    _propietarios_guardar()
    resumen["documentos"] = borrados
    return resumen


@app.route("/api/admin/usuarios")
def admin_usuarios():
    return jsonify({"ok": True, "usuarios": lds_auth.resumen_usuarios()})


@app.route("/api/admin/usuarios", methods=["POST"])
def admin_crear_usuario():
    p = request.get_json(silent=True) or {}
    reg, motivo = lds_auth.crear_usuario(
        str(p.get("usuario", "")),
        str(p.get("contrasena", "")),
        str(p.get("rol", "free")).lower(),
        str(p.get("email", "")),
    )
    if motivo:
        return jsonify({"ok": False, "error": motivo}), 400
    return jsonify(
        {"ok": True, "usuario": {"usuario": reg["usuario"], "rol": reg["rol"]}}
    )


@app.route("/api/admin/usuarios/<usuario>/rol", methods=["POST"])
def admin_cambiar_rol(usuario):
    p = request.get_json(silent=True) or {}
    rol = str(p.get("rol", "")).lower()
    if rol not in lds_auth.ROLES:
        return jsonify({"ok": False, "error": "rol no válido"}), 400
    ses = _sesion_actual()
    datos = lds_auth._leer_json("usuarios.json", {"usuarios": []})
    for u in datos["usuarios"]:
        if u.get("usuario") == usuario:
            if (u.get("rol") == "admin" and rol != "admin"
                    and _ultimo_admin(usuario)):
                return jsonify(
                    {"ok": False,
                     "error": "no puedes quitar el último administrador"}
                ), 400
            u["rol"] = rol
            if rol == "pro":
                try:
                    hasta = float(u.get("pro_hasta") or 0)
                except (TypeError, ValueError):
                    hasta = 0.0
                if hasta < time.time():
                    u["pro_hasta"] = time.time() + 365 * 86400
                    u["pro_desde"] = time.time()
            else:
                u["pro_hasta"] = None
            lds_auth._guardar_json("usuarios.json", datos)
            # La sesión lleva el rol con el que se abrió: sin revocarla,
            # un administrador degradado seguiría administrando hasta 30 días.
            lds_auth.revocar_sesiones(
                usuario,
                excepto=None
                if usuario != ses["usuario"]
                else request.cookies.get(lds_auth.COOKIE),
            )
            lds_auth._evento("cambio_rol", usuario)
            return jsonify(
                {"ok": True, "usuario": usuario, "rol": rol, "sesiones_cerradas": True}
            )
    return jsonify({"ok": False, "error": "usuario no encontrado"}), 404


@app.route("/api/admin/usuarios/<usuario>/estado", methods=["POST"])
def admin_cambiar_estado(usuario):
    p = request.get_json(silent=True) or {}
    estado = str(p.get("estado", "")).lower()
    if estado not in ("activo", "bloqueado"):
        return jsonify({"ok": False, "error": "estado no válido"}), 400
    ses = _sesion_actual()
    if usuario == ses["usuario"]:
        return jsonify({"ok": False, "error": "no puedes bloquearte a ti mismo"}), 400
    datos = lds_auth._leer_json("usuarios.json", {"usuarios": []})
    for u in datos["usuarios"]:
        if u.get("usuario") == usuario:
            if (
                u.get("rol") == "admin"
                and estado == "bloqueado"
                and _ultimo_admin(usuario)
            ):
                return jsonify(
                    {"ok": False, "error": "no puedes bloquear al último administrador"}
                ), 400
            u["estado"] = estado
            lds_auth._guardar_json("usuarios.json", datos)
            # Bloquear sin cerrar sesiones dejaría al usuario dentro hasta
            # la caducidad: se revocan (reactivar no las recupera: re-login).
            if estado == "bloqueado":
                lds_auth.revocar_sesiones(usuario)
            lds_auth._evento("cambio_estado", usuario)
            return jsonify(
                {
                    "ok": True,
                    "usuario": usuario,
                    "estado": estado,
                    "sesiones_cerradas": estado == "bloqueado",
                }
            )
    return jsonify({"ok": False, "error": "usuario no encontrado"}), 404


@app.route("/api/admin/usuarios/<usuario>/correo", methods=["POST"])
def admin_fijar_correo(usuario):
    """Fija el correo de una cuenta (necesario para la recuperación)."""
    p = request.get_json(silent=True) or {}
    correo = str(p.get("email", "")).strip().lower()
    if correo and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]{2,}", correo):
        return jsonify({"ok": False, "error": "correo no válido"}), 400
    datos = lds_auth._leer_json("usuarios.json", {"usuarios": []})
    for u in datos["usuarios"]:
        if u.get("usuario") == usuario:
            if correo and any(
                str(x.get("email") or "").lower() == correo
                and x.get("usuario") != usuario
                for x in datos["usuarios"]
            ):
                return jsonify(
                    {"ok": False, "error": "ese correo ya está en otra cuenta"}
                ), 400
            u["email"] = correo
            lds_auth._guardar_json("usuarios.json", datos)
            return jsonify({"ok": True, "usuario": usuario, "email": correo})
    return jsonify({"ok": False, "error": "usuario no encontrado"}), 404


@app.route("/api/admin/usuarios/<usuario>/contrasena", methods=["POST"])
def admin_reset_contrasena(usuario):
    p = request.get_json(silent=True) or {}
    nueva = str(p.get("contrasena", ""))
    if len(nueva) < 8:
        return jsonify(
            {"ok": False, "error": "la contraseña debe tener al menos 8 caracteres"}
        ), 400
    datos = lds_auth._leer_json("usuarios.json", {"usuarios": []})
    for u in datos["usuarios"]:
        if u.get("usuario") == usuario:
            u["sal"] = lds_auth.secrets.token_hex(16)
            u["hash"] = lds_auth._hash(u["sal"], nueva)
            uid = u.get("id")
            lds_auth._guardar_json("usuarios.json", datos)
            # Reset admin = sesiones muertas (auditoria 2026-12-23: antes
            # una sesión comprometida sobrevivía al reset).
            lds_auth.revocar_sesiones(usuario, usuario_id=uid)
            lds_auth._evento("admin_reset_contrasena", usuario)
            return jsonify({"ok": True, "usuario": usuario,
                            "sesiones_cerradas": True})
    return jsonify({"ok": False, "error": "usuario no encontrado"}), 404


@app.route("/api/admin/usuarios/<usuario>", methods=["DELETE"])
def admin_borrar_usuario(usuario):
    ses = _sesion_actual()
    if usuario == ses["usuario"]:
        return jsonify({"ok": False, "error": "no puedes borrar tu propia cuenta"}), 400
    if _ultimo_admin(usuario):
        return jsonify(
            {"ok": False, "error": "no puedes borrar al último administrador"}
        ), 400
    datos = lds_auth._leer_json("usuarios.json", {"usuarios": []})
    objetivo = next((u for u in datos["usuarios"]
                     if u.get("usuario") == usuario), None)
    if objetivo is None:
        return jsonify({"ok": False, "error": "usuario no encontrado"}), 404
    datos["usuarios"] = [u for u in datos["usuarios"] if u.get("usuario") != usuario]
    lds_auth._guardar_json("usuarios.json", datos)
    # Sin sesiones vivas: una cuenta borrada no debe conservar acceso.
    lds_auth.revocar_sesiones(usuario, usuario_id=objetivo.get("id"))
    purgado = _purgar_datos_usuario(usuario)
    lds_auth._evento("usuario_borrado", usuario)
    return jsonify({"ok": True, "borrado": usuario,
                    "sesiones_cerradas": True, "purgado": purgado})


def _clave_enmascarada(clave):
    return clave[:8] + "…" + clave[-4:] if len(clave) > 14 else clave[:4] + "…"


@app.route("/api/admin/claves")
def admin_claves():
    claves = lds_auth._leer_json("claves_pro.json", {"claves": []})
    lista = [
        {
            "clave": _clave_enmascarada(c["clave"]),
            "creada": c.get("creada"),
            "usada_por": c.get("usada_por"),
            "activa": c.get("activa"),
            "dias": c.get("dias", 365),
        }
        for c in claves["claves"]
    ]
    return jsonify({"ok": True, "claves": lista})


@app.route("/api/admin/claves", methods=["POST"])
def admin_generar_claves():
    p = request.get_json(silent=True) or {}
    try:
        n = int(p.get("n", 1))
    except (TypeError, ValueError):
        n = 1
    nuevas = lds_auth.generar_claves_pro(n)
    return jsonify({"ok": True, "claves": nuevas})


@app.route("/api/admin/claves/revocar", methods=["POST"])
def admin_revocar_clave():
    p = request.get_json(silent=True) or {}
    clave = str(p.get("clave", ""))
    with lds_auth._lock:
        claves = lds_auth._leer_json("claves_pro.json", {"claves": []})
        # El panel solo conoce la clave ENMASCARADA (la completa nunca
        # vuelve al navegador): se resuelve por la máscara si es única.
        # Antes revocar desde el panel daba siempre 404.
        candidatas = [c for c in claves["claves"]
                      if c.get("clave") == clave
                      or _clave_enmascarada(str(c.get("clave") or "")) == clave]
        if not candidatas:
            return jsonify({"ok": False, "error": "clave no encontrada"}), 404
        if len(candidatas) > 1:
            return jsonify({"ok": False, "error": "máscara ambigua"}), 409
        candidatas[0]["activa"] = False
        lds_auth._guardar_json("claves_pro.json", claves)
    lds_auth._evento("clave_pro_revocada", clave)
    return jsonify({"ok": True})


# Funciones asignables, con el tipo de modelo que vale para cada una
# (v3.20.18): el desplegable de Administración solo ofrece los modelos que
# funcionan para la tarea elegida.
FUNCIONES_IA = [
    ("consultas_imagen", "ia_f_consultas_imagen", "vision"),
    ("consultas_texto_imagen", "ia_f_consultas_texto_imagen", "generacion"),
    ("consultas_imagen_imagen", "ia_f_consultas_imagen_imagen", "generacion"),
    ("consultas_mejorar", "ia_f_consultas_mejorar", "imagen"),
    ("consultas", "ia_f_consultas", "texto"),
    ("literario", "ia_f_literario", "texto"),
    ("editorial", "ia_f_editorial", "texto"),
    ("correccion", "ia_f_correccion", "texto"),
    ("traduccion", "ia_f_traduccion", "texto"),
]


@app.route("/api/admin/ia")
def admin_ia():
    con_fichero = bool(lds_auth._leer_json("config_ia.json", {}).get("groq_api_key"))
    # v3.20.18 · el panel necesita la lista de funciones asignables para
    # ofrecer solo los modelos que valen para cada tarea.
    import flm_admin as _flm

    try:
        catalogo = _flm.modelos() or {}
    except Exception:
        catalogo = {}
    return jsonify(
        {
            "ok": True,
            "proveedores": {
                "groq": {
                    "activo": bool(lds_auth.groq_clave()),
                    "configurada_por_admin": con_fichero,
                    "modelo": "llama-3.1-8b-instant",
                },
                "estilometria_local": {"activo": True, "modelo": "heuristica-local-v1"},
                "traduccion": {"activo": True, "modelo": "MyMemory (gratuito)"},
                "stirling_pdf": lds_stirling.estado(),
            },
            "funciones": [
                {"id": f[0], "etiqueta": f[1], "tipo": f[2]} for f in FUNCIONES_IA
            ],
            "modelos_vision": [
                m.get("modelId")
                for m in (catalogo.get("modelos") or [])
                if m.get("enabled") and m.get("supportsVision")
            ],
        }
    )


@app.route("/api/admin/ia/groq/clave", methods=["POST"])
def admin_groq_clave():
    p = request.get_json(silent=True) or {}
    lds_auth.fijar_groq_clave(str(p.get("clave", "")))
    return jsonify({"ok": True, "activo": bool(lds_auth.groq_clave())})


# ── Stirling PDF (fase C, v2.4.0): integración OPCIONAL ──────────────
# El servicio solo se usa si el admin configura la URL y lo activa. Mientras
# tanto, cero peticiones de red y la lectura de PDF sigue con pypdf local.


@app.route("/api/admin/stirling")
def admin_stirling_estado():
    est = lds_stirling.estado()
    est["conexion"] = None
    if est["activo"]:
        ok, detalle = lds_stirling.disponible()
        est["conexion"] = {"ok": ok, "detalle": detalle}
    return jsonify({"ok": True, "data": est})


@app.route("/api/admin/stirling", methods=["POST"])
def admin_stirling_guardar():
    p = request.get_json(silent=True) or {}
    ok_cfg, motivo_cfg = lds_stirling.fijar_config(
        p.get("url", ""), bool(p.get("activo", False)))
    if not ok_cfg:
        return jsonify({"ok": False, "error": motivo_cfg}), 400
    est = lds_stirling.estado()
    est["conexion"] = None
    return jsonify({"ok": True, "data": est})


# ── Administración de IA (v3.20.0): tres apartados reales ────────────────
# 1) IA en tiempo real · 2) Control de IA · 3) Gestión de IA.
# Todo ejecuta acciones de verdad sobre la infraestructura propia: el router
# FreeLLMAPI de LibraryDS (loopback), Groq, NVIDIA y los motores locales.
# Ningún botón es decorativo. Coste: 0 € (solo proveedores gratuitos).


@app.route("/api/admin/ia/estado")
def admin_ia_estado():
    """1) IA EN TIEMPO REAL: estado y latencias de cada servicio."""
    import cadena_ia
    import flm_admin

    salida = {"ok": True}

    # Router propio (FreeLLMAPI de LibraryDS, independiente del de SkateDS)
    try:
        salida["freellmapi"] = flm_admin.estado()
    except Exception as e:
        salida["freellmapi"] = {"disponible": False, "error": type(e).__name__}

    # Cadena de failover
    try:
        salida["cadena"] = cadena_ia.resumen()
    except Exception as e:
        salida["cadena"] = {"error": type(e).__name__}

    # Groq (integración existente, conservada)
    try:
        cfg = lds_auth._leer_json("config_ia.json", {}) or {}
        salida["groq"] = {
            "clave": bool(lds_auth.groq_clave()),
            "activo": bool(cfg.get("groq_activo", True)),
            "disponible": groq_disponible(),
        }
    except Exception as e:
        salida["groq"] = {"disponible": False, "error": type(e).__name__}

    # NVIDIA (integración existente, conservada)
    try:
        import clave_nvidia

        salida["nvidia"] = clave_nvidia.estado()
    except Exception as e:
        salida["nvidia"] = {"disponible": False, "error": type(e).__name__}

    # Motores locales: siempre ahí, sin red y sin coste
    salida["locales"] = {
        "asistente": True,  # responder_consulta_local (sin red)
        "estilometrico": True,  # motor_clasicos (stdlib)
        "traduccion": {"mymemory": True},
    }

    # Imagen: Pollinations (gratuito) — solo se declara el proveedor activo
    salida["imagen"] = {"texto_a_imagen": "Pollinations (flux, gratuito)", "coste": 0}

    # OCR local + Stirling (si está activo)
    try:
        salida["ocr"] = {"tesseract": bool(_buscar_tesseract())}
    except Exception:
        salida["ocr"] = {"tesseract": False}
    try:
        salida["stirling"] = lds_stirling.estado()
    except Exception:
        salida["stirling"] = {"activo": False}
    return jsonify(salida)


@app.route("/api/admin/ia/control", methods=["GET", "POST"])
def admin_ia_control():
    """2) CONTROL DE IA: activar/desactivar y ordenar la cadena real."""
    import cadena_ia

    if request.method == "POST":
        p = request.get_json(silent=True) or {}
        cfg = lds_auth._leer_json("config_ia.json", {}) or {}
        if "groq_activo" in p:
            cfg["groq_activo"] = bool(p.get("groq_activo"))
        if "flm_activo" in p:
            cfg["flm_activo"] = bool(p.get("flm_activo"))
        if isinstance(p.get("flm_modelo"), str):
            cfg["flm_modelo"] = p.get("flm_modelo").strip()[:120]
        # Asignación por función: qué modelo usa cada función de LibraryDS.
        # Se guarda en `flm_asignacion` y la aplican de verdad
        # `flm_admin.modelo_para_chat(funcion)` / `modelos_para_chat(funcion)`,
        # que son las que usan las rutas de IA. No es un selector decorativo.
        if isinstance(p.get("asignar"), dict):
            funcion = str(p["asignar"].get("funcion") or "").strip()[:40]
            if funcion and funcion not in [f[0] for f in FUNCIONES_IA]:
                return jsonify({"ok": False,
                                "error": "función no válida"}), 400
            modelo = str(p["asignar"].get("modelo") or "").strip()[:160]
            if funcion:
                asig = cfg.get("flm_asignacion")
                asig = dict(asig) if isinstance(asig, dict) else {}
                if modelo:
                    asig[funcion] = modelo
                else:
                    asig.pop(funcion, None)  # vacío = volver al general
                cfg["flm_asignacion"] = asig
        if isinstance(p.get("flm_asignacion"), dict):
            validas = [f[0] for f in FUNCIONES_IA]
            cfg["flm_asignacion"] = {
                str(k)[:40]: str(v)[:160]
                for k, v in p["flm_asignacion"].items()
                if str(v or "").strip() and str(k) in validas
            }
        if isinstance(p.get("freellmapi_url"), str) and p.get("freellmapi_url").strip():
            url = p.get("freellmapi_url").strip()
            import flm_admin as _flm_url
            if not _flm_url.url_local_valida(url):
                # la instancia propia es loopback: no se permite apuntar a
                # otra infraestructura (independencia D-031)
                return jsonify(
                    {
                        "ok": False,
                        "error": "LibraryDS solo se conecta a su propia "
                        "instancia (loopback).",
                    }
                ), 400
            cfg["freellmapi_url"] = url.rstrip("/")
        lds_auth._guardar_json("config_ia.json", cfg)
        if isinstance(p.get("ia_cadena"), list):
            cadena_ia.fijar_cadena(p.get("ia_cadena"))
    return jsonify({"ok": True, "control": cadena_ia.resumen()})


@app.route("/api/admin/ia/catalogo")
def admin_ia_catalogo():
    """3) GESTIÓN DE IA: catálogo de proveedores y modelos del router propio."""
    import flm_admin

    cat = flm_admin.catalogo()
    if not cat.get("ok"):
        return jsonify(cat), 503 if "sin sesión" in str(cat.get("error")) else 502
    return jsonify(cat)


@app.route("/api/admin/ia/claves", methods=["GET", "POST"])
def admin_ia_claves():
    """Gestión de IA: claves de proveedor (siempre enmascaradas).

    POST admite `plataforma` propia de LibraryDS: `nvidia` y `groq` usan las
    claves YA existentes (0600/entorno), sin credenciales nuevas. También
    `personalizada` con `{plataforma, clave}` a elección del administrador.
    """
    import flm_admin

    if request.method == "GET":
        r = flm_admin.claves()
        return jsonify(r), 200 if r.get("ok") else 502
    p = request.get_json(silent=True) or {}
    plataforma = str(p.get("plataforma") or "").strip().lower()
    clave = None
    if plataforma == "nvidia":
        try:
            import clave_nvidia

            clave = clave_nvidia.clave_nvidia()
        except Exception:
            clave = None
        if not clave:
            return jsonify(
                {
                    "ok": False,
                    "error": "LibraryDS no tiene clave NVIDIA propia "
                    "(fichero/entorno).",
                }
            ), 404
    elif plataforma == "groq":
        clave = lds_auth.groq_clave()
        if not clave:
            return jsonify(
                {"ok": False, "error": "LibraryDS no tiene clave Groq propia."}
            ), 404
    elif plataforma == "personalizada":
        plataforma = str(p.get("proveedor") or "").strip().lower()
        clave = str(p.get("clave") or "").strip()
    else:
        return jsonify(
            {
                "ok": False,
                "error": "Plataforma no reconocida (usa nvidia, groq o personalizada).",
            }
        ), 400
    if not plataforma or not clave:
        return jsonify({"ok": False, "error": "Faltan plataforma o clave."}), 400
    r = flm_admin.annadir_clave(plataforma, clave)
    return jsonify(r), 200 if r.get("ok") else 502


@app.route("/api/admin/ia/claves/<int:id_clave>", methods=["DELETE"])
def admin_ia_clave_quitar(id_clave):
    """Gestión de IA: quitar una clave del router propio."""
    import flm_admin

    r = flm_admin.quitar_clave(id_clave)
    return jsonify(r), 200 if r.get("ok") else 502


@app.route("/api/admin/ia/probar", methods=["POST"])
def admin_ia_probar():
    """Prueba REAL (gratuita, pocos tokens) contra el router propio."""
    import flm_admin

    p = request.get_json(silent=True) or {}
    r = flm_admin.probar_chat(modelo=str(p.get("modelo") or "") or None)
    return jsonify(r), 200 if r.get("ok") else 502


# ── Gestión de IA: proveedores, modelos, claves y pruebas ────────────────
# Todas estas rutas hablan con la API de administración del router PROPIO de
# LibraryDS. Ninguna expone el valor de una clave: solo metadatos y salud.


@app.route("/api/admin/ia/proveedores")
def admin_ia_proveedores():
    """Proveedores del router: configuración y salud real de sus claves."""
    import flm_admin

    salida = {}
    prov = flm_admin.proveedores()
    if prov.get("ok"):
        salida["proveedores"] = prov["proveedores"]
        salida["resumen"] = prov.get("resumen") or {}
    salud = flm_admin.proveedores_estado()
    if salud.get("ok"):
        salida["estado"] = salud["proveedores"]
    if not salida:
        return jsonify(
            {
                "ok": False,
                "error": prov.get("error") or salud.get("error") or "sin respuesta",
            }
        ), 502
    salida["ok"] = True
    return jsonify(salida)


@app.route("/api/admin/ia/modelos")
def admin_ia_modelos():
    """Catálogo gestionado: capacidades, límites y estado de cada modelo."""
    import flm_admin

    r = flm_admin.modelos()
    return jsonify(r), 200 if r.get("ok") else 502


@app.route("/api/admin/ia/modelos", methods=["POST"])
def admin_ia_modelo_alta():
    """Alta manual de un modelo (la sincronización no siempre lo trae)."""
    import flm_admin

    p = request.get_json(silent=True) or {}
    r = flm_admin.alta_modelo(
        p.get("platform"),
        p.get("modelId") or p.get("modelo"),
        p.get("displayName") or "",
        contextWindow=p.get("contextWindow"),
        supportsVision=p.get("supportsVision"),
        supportsTools=p.get("supportsTools"),
        priority=p.get("priority"),
        enabled=p.get("enabled"),
    )
    return jsonify(r), 201 if r.get("ok") else 400


@app.route("/api/admin/ia/modelos/<int:mid>", methods=["PATCH"])
def admin_ia_modelo_editar(mid):
    """Activa/desactiva un modelo o cambia su prioridad y atributos."""
    import flm_admin

    p = request.get_json(silent=True) or {}
    r = flm_admin.editar_modelo(
        mid,
        **{
            k: v
            for k, v in p.items()
            if k
            in (
                "enabled",
                "priority",
                "displayName",
                "contextWindow",
                "supportsVision",
                "supportsTools",
            )
        },
    )
    return jsonify(r), 200 if r.get("ok") else 400


@app.route("/api/admin/ia/modelos/<int:mid>", methods=["DELETE"])
def admin_ia_modelo_baja(mid):
    """Elimina un modelo del catálogo gestionado."""
    import flm_admin

    r = flm_admin.baja_modelo(mid)
    return jsonify(r), 200 if r.get("ok") else 502


@app.route("/api/admin/ia/modelos/<int:mid>/probar", methods=["POST"])
def admin_ia_modelo_probar(mid):
    """Prueba REAL de un modelo concreto (la ejecuta el router).

    El veredicto lo da el router, no el HTTP: contesta 200 incluso cuando el
    modelo falla, y el motivo viene en el cuerpo. Por eso aquí se mira `ok`,
    no el código HTTP.
    """
    import flm_admin

    r = flm_admin.probar_modelo(mid)
    return jsonify(r), 200 if r.get("ok") else 502


@app.route("/api/admin/ia/sincronizar", methods=["POST"])
def admin_ia_sincronizar():
    """Fuerza la resincronización del catálogo con los proveedores."""
    import flm_admin

    r = flm_admin.refrescar_catalogo()
    return jsonify(r), 200 if r.get("ok") else 502


@app.route("/api/admin/ia/probar-modelos", methods=["POST"])
def admin_ia_probar_modelos():
    """Prueba todos los modelos activos, con concurrencia limitada.

    Concurrencia 3 a propósito: el router es un proceso solo y cientos de
    peticiones simultáneas lo ahogarían (y a los gratuitos, su cuota).
    """
    import flm_admin

    p = request.get_json(silent=True) or {}
    try:
        concurrencia = int(p.get("concurrencia") or 3)
    except (TypeError, ValueError):
        return jsonify({"ok": False, "error": "concurrencia no válida"}), 400
    concurrencia = max(1, min(5, concurrencia))
    r = flm_admin.probar_modelos(
        solo_proveedor=p.get("proveedor"), concurrencia=concurrencia
    )
    return jsonify(r), 200 if r.get("ok") else 502


@app.route("/api/admin/ia/claves/<int:id_clave>", methods=["PATCH"])
def admin_ia_clave_editar(id_clave):
    """Edita una clave: activar/desactivar, etiqueta o valor nuevo."""
    import flm_admin

    p = request.get_json(silent=True) or {}
    r = flm_admin.editar_clave(
        id_clave,
        **{
            k: v
            for k, v in p.items()
            if k in ("enabled", "label", "key", "modelScope", "proxyUrl")
        },
    )
    return jsonify(r), 200 if r.get("ok") else 400


@app.route("/api/admin/ia/credenciales", methods=["POST"])
def admin_ia_credenciales():
    """Guarda las credenciales de administración del router (0600).

    Son la cuenta propia del router, no una credencial de proveedor. La
    contraseña no viaja nunca de vuelta al navegador.
    """
    import flm_admin

    p = request.get_json(silent=True) or {}
    r = flm_admin.credenciales_guardar(p.get("email"), p.get("password"))
    if r.get("ok"):
        r.pop("email", None)
    return jsonify(r), 200 if r.get("ok") else 400


@app.route("/api/admin/stirling/probar", methods=["POST"])
def admin_stirling_probar():
    ok, detalle = lds_stirling.disponible()
    return jsonify({"ok": True, "conexion": {"ok": ok, "detalle": detalle}})


@app.route("/api/admin/stirling/fusionar", methods=["POST"])
def admin_stirling_fusionar():
    """Fusiona los PDF enviados (campo «fileInput») con Stirling.

    Solo admin, y solo los archivos que él mismo envía en la petición: no se
    leen documentos de otras identidades. Si Stirling no está activo, error
    claro (sin simulación).
    """
    import tempfile

    archivos = request.files.getlist("fileInput")
    pdfs = [a for a in archivos if a and a.filename.lower().endswith(".pdf")]
    if len(pdfs) < 2:
        return jsonify(
            {"ok": False, "error": "Envía al menos dos PDF en el campo «fileInput»."}
        ), 400
    if not lds_stirling.estado()["activo"]:
        return jsonify(
            {"ok": False, "error": "Stirling PDF no está activo en Admin."}
        ), 400
    tmpdir = tempfile.mkdtemp(prefix="lds_fusion_")
    try:
        rutas = []
        for a in pdfs:
            nombre = _nombre_unico(a.filename)
            ruta = os.path.join(tmpdir, nombre)
            a.save(ruta)
            rutas.append(ruta)
        salida = os.path.join(tmpdir, "fusionado.pdf")
        lds_stirling.fusionar_pdfs(rutas, salida)
        with open(salida, "rb") as f:
            datos = f.read()
        return app.response_class(
            datos,
            mimetype="application/pdf",
            headers={"Content-Disposition": "attachment; filename=fusionado.pdf"},
        )
    except Exception as e:
        return jsonify({"ok": False, "error": f"Fusión fallida: {e}"}), 502
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)


@app.route("/api/admin/estado")
def admin_estado():
    import time as _t

    usuarios = lds_auth.resumen_usuarios()
    sesiones = lds_auth._leer_json("sesiones.json", {})
    activas = sum(1 for s in sesiones.values() if s.get("caduca", 0) > _t.time())
    ahora = _t.time()
    por_rol = {}
    for u in usuarios:
        por_rol[u.get("rol") or "free"] = por_rol.get(u.get("rol") or "free", 0) + 1
    pro_vigentes = sum(
        1 for u in usuarios
        if u.get("rol") == "pro" and float(u.get("pro_hasta") or 0) > ahora)
    solicitudes = lds_auth.pro_solicitudes()
    import correo_envio as _ce_est
    return jsonify(
        {
            "ok": True,
            "version": _version(),
            "usuarios": len(usuarios),
            "por_rol": por_rol,
            "bloqueados": sum(1 for u in usuarios
                              if u.get("estado") == "bloqueado"),
            "pro_vigentes": pro_vigentes,
            "con_correo": sum(1 for u in usuarios if u.get("email")),
            "sesiones_activas": activas,
            "solicitudes_pro_pendientes": sum(
                1 for s in solicitudes if s.get("estado") == "pendiente"),
            "bajas_correo": len(_ce_est.listar_bajas()),
            "sin_usuarios": len(usuarios) == 0,
        }
    )


def _leer_portada():
    """Lee `frontend/index.html` del disco.

    No se usa `send_static_file` porque su respuesta va en modo passthrough
    (Werkzeug reciente) y no se puede leer el cuerpo para inyectar la versión.
    La ruta es la MISMA que usa Flask para los estáticos (FRONTEND_DIR), para
    que la portada y los recursos salgan siempre del mismo sitio aunque alguien
    defina LDS_FRONTEND. Si el fichero faltara, Flask serviría el suyo.
    """
    ruta = os.path.join(FRONTEND_DIR, "index.html")
    try:
        with io.open(ruta, encoding="utf-8") as f:
            return f.read()
    except OSError:
        return ""


def _base_rastreo_publico():
    """Base canónica para robots/sitemap: las URLs que ven los buscadores.

    v3.20.25 · **corregido el defecto que dejaba `/sitemap.xml` ilegible para
    Google**. La base salía tal cual de la cabecera `X-Forwarded-Host`, así que
    un puerto en ella llegaba al sitemap: medido en producción,
    `X-Forwarded-Host: libraryds.duckdns.org:3276` generaba
    `<loc>https://libraryds.duckdns.org:3276/</loc>` y el `Sitemap:` del robots
    apuntaba al puerto 3276. Google no puede leer esas URLs: se quedaba con
    «No se ha podido leer el sitemap» y 0 páginas descubiertas.

    Orden de autoridad (para que X-Forwarded-Host sea una señal, no un inyector):
      1. `LDS_URL_PUBLICA` si el administrador la define (verdad explícita);
      2. `X-Forwarded-Host`, que es como el proxy dice a la app por qué dominio
         público entró la petición; pero solo si coincide con el Host real,
         para inyecciones desde clientes remotos no afecten al sitemap;
      3. el `Host` de la petición.

    Normalización: en público SIEMPRE `https` y **sin puerto** (una URL canónica
    pública nunca lo lleva); en local se conserva el puerto porque las pruebas
    locales viven en `:5002` y sin él el sitemap no llevaría de vuelta al
    servidor de prueba.

    Limitación conocida y documentada: si un cliente inyecta un
    `X-Forwarded-Host` con OTRO dominio distinto al Host real, el sitemap lo
    reflejará. La defensa real es definir `LDS_URL_PUBLICA` (decisión del
    propietario: cambia el comando de arranque en OuiPanel); con ella, este
    problema desaparece completamente.
    """
    cfg = os.environ.get("LDS_URL_PUBLICA", "").strip().rstrip("/")
    if cfg:
        return cfg
    huesped_host = (request.host or "").strip()
    huesped_xfh = request.headers.get("X-Forwarded-Host", "").split(",")[0].strip()
    # La cabecera X-Forwarded-Host la reenvía el proxy, pero el cliente puede
    # inyectarla: solo la aceptamos si coincide con el Host real de la petición.
    if huesped_xfh:
        mismo_sitio = (
            huesped_xfh.split(":")[0].lower() == huesped_host.split(":")[0].lower()
        )
        if mismo_sitio or not huesped_host:
            huesped = huesped_xfh
        else:
            huesped = huesped_host
    else:
        huesped = huesped_host
    nombre = huesped.split(":", 1)[0].lower()
    local = (
        nombre in ("localhost", "0.0.0.0")
        or nombre.startswith("127.")
        or nombre.endswith(".local")
    )
    if local:
        # Local: se conserva el puerto y el esquema reales (pruebas en :5002).
        return request.url_root.rstrip("/")
    # Público: https y sin puerto, pase lo que pase en las cabeceras.
    return "https://" + nombre if nombre else _base_publica()


@app.route("/robots.txt")
def robots_txt():
    """Reglas de rastreo: se abre lo público y se cierra solo lo privado.

    v3.23.4 · **corregido el defecto que impedía que Google leyera el
    sitemap.** Había un `Disallow: /` (denegar todo) con `Allow` para unas
    pocas rutas. Google Search Console decía «No se ha podido obtener» el
    sitemap desde el 21/11, incluso con `Allow: /sitemap.xml$`: el rastreador
    de sitemaps de Google trata el `Disallow: /` como bloqueo y no se fía de
    las excepciones para esa URL (comportamiento documentado y reproducido por
    muchos propietarios). Mientras eso ocurría, el sitemap se veía perfecto en
    el navegador y desde cualquier red: el fallo era solo de Google.

    Ahora se deniega lo que de verdad es privado (APIs, datos, ficheros
    internos —que además devuelven 401—) y se permite el resto, en lugar de
    denegar el sitio entero y rezar para que las excepciones funcionen. Es
    también la práctica recomendada: no se desperdicia presupuesto de
    rastreo y no se depende de la longitud de las reglas.
    """
    base = _base_rastreo_publico()
    cuerpo = (
        "User-agent: *\n"
        "# Lo privado, denegado de forma expresa (además devuelven 401):\n"
        "Disallow: /api/\n"
        "Disallow: /datos/\n"
        "Disallow: /backend/\n"
        "Disallow: /uploads/\n"
        "Disallow: /secrets/\n"
        "Disallow: /config/\n"
        "Disallow: /freellmapi/\n"
        "Disallow: /herramientas/\n"
        "Disallow: /versiones/\n"
        "Disallow: /despliegue/\n"
        "Disallow: /resultados-ocr/\n"
        "Disallow: /__pycache__/\n"
        "# Lo público, permitido de forma expresa:\n"
        "Allow: /$\n"
        "Allow: /manual/index.html$\n"
        "Allow: /manual/dic_manual.js$\n"
        "Allow: /manual/$\n"
        "Allow: /img/\n"
        "Allow: /fonts/\n"
        "Allow: /vendor/\n"
        "Allow: /idiomas/\n"
        "Allow: /style.css$\n"
        "Allow: /script.js$\n"
        "Allow: /auth.js$\n"
        "Allow: /i18n.js$\n"
        "Allow: /ocr.js$\n"
        "Allow: /ocr-ui.js$\n"
        "Allow: /ocr-profundo.js$\n"
        "Allow: /escritor.js$\n"
        "Allow: /manifest.webmanifest$\n"
        "Allow: /favicon.ico$\n"
        "Allow: /robots.txt$\n"
        "Allow: /sitemap.xml$\n"
        "Sitemap: %s/sitemap.xml\n"
    ) % base
    return app.response_class(cuerpo, mimetype="text/plain")


@app.route("/sitemap.xml")
def sitemap_xml():
    """Mapa XML de las únicas rutas HTML públicas de LibraryDS.

    No lista activos, endpoints, documentos, perfiles ni ninguna ruta que
    requiera sesión. La interfaz no tiene URL por idioma, así que no se
    inventan alternates hreflang para ES/CA/EN.

    v3.23.4 · cada URL lleva `<lastmod>` (fecha del despliegue actual): Google
    lo usa para saber si merece volver a pasearse. Sin esa pista, un rastreador
    puede tardar semanas en replantearse una URL que ha cambiado.
    """
    from xml.sax.saxutils import escape

    base = escape(_base_rastreo_publico())
    hoy = time.strftime("%Y-%m-%d")
    cuerpo = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        "  <url><loc>%s/</loc><lastmod>%s</lastmod></url>\n"
        "  <url><loc>%s/manual/index.html</loc><lastmod>%s</lastmod></url>\n"
        "</urlset>\n"
    ) % (base, hoy, base, hoy)
    return app.response_class(cuerpo, mimetype="application/xml")


@app.route("/")
def index():
    """Portada con la versión inyectada en los `?v=` de los recursos.

    Antes los `?v=` estaban fijos en el HTML: aunque se desplegaba una versión
    nueva, el navegador seguía usando su copia en cachá de `auth.js`,
    `script.js`, etc. (defecto real medido en producción: la sección OAuth de
    administración no mostraba los campos nuevos). Ahora el backend sustituye
    `{{LDS_VERSION}}` por la versión real en cada respuesta, así que cada
    versión sirve URLs distintas y el navegador descarga lo nuevo.
    """
    html = _leer_portada()
    version = _version()
    respuesta = app.response_class(
        html.replace("{{LDS_VERSION}}", version), mimetype="text/html"
    )
    # La portada no debe quedarse en caché: es quien apunta a los recursos.
    respuesta.headers["Cache-Control"] = "no-cache, must-revalidate"
    return respuesta


# ──────────────────────────────────────────────────────────────
# ESCRITOR — espacio de trabajo para escritores (v3.16.0)
# Reutiliza la autenticación (_proteger → 401 sin sesión), el almacén JSON y el
# bloqueo de auth.py. Nada de esto es una aplicación independiente.
# ──────────────────────────────────────────────────────────────


@app.before_request
def _escritor_entrada_limitada():
    """Límites de entrada de TODAS las rutas de Escritor (bloque 5).

    Se registra después de `_proteger`, así que sin sesión manda el 401:
    el filtro de entrada no se usa para sondear rutas. Rechaza cuerpos
    demasiado grandes, con claves de más o con valores de tipos que ninguna
    ruta sabe manejar (objetos anidados, cadenas interminables)."""
    ruta = request.path
    if not ruta.startswith("/api/escritor/"):
        return None
    if request.method in ("GET", "HEAD", "OPTIONS", "DELETE"):
        return None
    if request.content_length and request.content_length > lds_esc.LIMITE_CUERPO:
        return jsonify({"ok": False, "error": "La petición es demasiado grande."}), 413
    if (request.content_type or "").startswith("application/json"):
        p = request.get_json(silent=True)
        if p is None:
            if request.data:
                return jsonify(
                    {"ok": False, "error": "Formato de petición no válido."}
                ), 400
            return None  # cuerpo vacío: lo decide la ruta
        if not lds_esc.cuerpo_valido(p):
            return jsonify(
                {"ok": False, "error": "Formato de petición no válido."}
            ), 400
    return None


def _escritor_libro_o_404(usuario, libro_id):
    """Libro del usuario o respuesta 404 (nunca confirma que existe uno ajeno)."""
    if not libro_id:
        return None, (jsonify({"ok": False, "error": "Falta el libro."}), 400)
    lb = lds_esc.libro(usuario, libro_id)
    if not lb:
        return None, (
            jsonify({"ok": False, "error": "Ese libro no existe o no es tuyo."}),
            404,
        )
    return lb, None


@app.route("/api/escritor/estado")
def escritor_estado():
    """Estado general: libros del usuario y modo privado total."""
    ses = _sesion_actual()
    if not ses:
        return jsonify({"ok": False, "error": "acceso sin autenticar"}), 401
    usuario = ses.get("usuario")
    return jsonify(
        {
            "ok": True,
            "usuario": usuario,
            "rol": ses.get("rol"),
            "libros": lds_esc.libros(usuario),
            "privado": lds_esc.modo_privado(usuario),
        }
    )


@app.route("/api/escritor/libros", methods=["POST"])
def escritor_crear_libro():
    ses = _sesion_actual()
    if not ses:
        return jsonify({"ok": False, "error": "acceso sin autenticar"}), 401
    p = request.get_json(silent=True) or {}
    reg, motivo = lds_esc.crear_libro(ses.get("usuario"), p.get("titulo", ""))
    if not reg:
        return jsonify({"ok": False, "error": motivo}), 400
    return jsonify({"ok": True, "libro": reg})


@app.route("/api/escritor/libros/<libro_id>", methods=["POST", "DELETE"])
def escritor_libro(libro_id):
    """POST = renombrar · DELETE = eliminar (con su contenido)."""
    ses = _sesion_actual()
    if not ses:
        return jsonify({"ok": False, "error": "acceso sin autenticar"}), 401
    usuario = ses.get("usuario")
    lb, error = _escritor_libro_o_404(usuario, libro_id)
    if error:
        return error
    p = request.get_json(silent=True) or {}
    if request.method == "DELETE":
        ok, motivo = lds_esc.borrar_libro(usuario, libro_id)
        if ok:
            # Auditoría: un libro entero se puede perder; queda registrado
            # quién lo borró y cuándo (solo local, solo lo propio).
            lds_esc.auditar(
                usuario, "borrar_libro", str((lb or {}).get("titulo", ""))[:120]
            )
    else:
        ok, motivo = lds_esc.renombrar_libro(usuario, libro_id, p.get("titulo", ""))
    if not ok:
        return jsonify({"ok": False, "error": motivo}), 400
    return jsonify({"ok": True})


@app.route("/api/escritor/libros/<libro_id>/universo")
def escritor_universo(libro_id):
    """Universo del libro: elementos por tipo y relaciones."""
    ses = _sesion_actual()
    if not ses:
        return jsonify({"ok": False, "error": "acceso sin autenticar"}), 401
    usuario = ses.get("usuario")
    _, error = _escritor_libro_o_404(usuario, libro_id)
    if error:
        return error
    tipos = {}
    for t in lds_esc.TIPOS_ELEMENTO:
        tipos[t] = lds_esc._elementos(usuario, libro_id, t)
    return jsonify(
        {
            "ok": True,
            "tipos": tipos,
            "relaciones": lds_esc.relaciones(usuario, libro_id),
        }
    )


@app.route("/api/escritor/libros/<libro_id>/elementos", methods=["POST"])
def escritor_crear_elemento(libro_id):
    ses = _sesion_actual()
    if not ses:
        return jsonify({"ok": False, "error": "acceso sin autenticar"}), 401
    usuario = ses.get("usuario")
    _, error = _escritor_libro_o_404(usuario, libro_id)
    if error:
        return error
    p = request.get_json(silent=True) or {}
    reg, motivo = lds_esc.crear_elemento(
        usuario,
        libro_id,
        str(p.get("tipo", "")),
        p.get("nombre", ""),
        p.get("descripcion", ""),
        p.get("notas", ""),
        p.get("cuando", ""),
        p.get("t"),
        p.get("ficha"),
    )
    if not reg:
        return jsonify({"ok": False, "error": motivo}), 400
    return jsonify({"ok": True, "elemento": reg})


@app.route(
    "/api/escritor/libros/<libro_id>/elementos/<elemento_id>",
    methods=["POST", "DELETE"],
)
def escritor_elemento(libro_id, elemento_id):
    """POST = editar · DELETE = eliminar."""
    ses = _sesion_actual()
    if not ses:
        return jsonify({"ok": False, "error": "acceso sin autenticar"}), 401
    usuario = ses.get("usuario")
    _, error = _escritor_libro_o_404(usuario, libro_id)
    if error:
        return error
    p = request.get_json(silent=True) or {}
    if request.method == "DELETE":
        ok, motivo = lds_esc.borrar_elemento(usuario, libro_id, elemento_id)
    else:
        ok, motivo = lds_esc.editar_elemento(
            usuario,
            libro_id,
            elemento_id,
            **{
                k: p[k]
                for k in ("nombre", "descripcion", "notas", "cuando", "t", "ficha")
                if k in p
            },
        )
    if not ok:
        return jsonify({"ok": False, "error": motivo}), 400
    return jsonify({"ok": True})


@app.route("/api/escritor/libros/<libro_id>/orden", methods=["POST"])
def escritor_orden(libro_id):
    """Reordena elementos o capítulos: el orden se conserva tras recargar."""
    ses = _sesion_actual()
    if not ses:
        return jsonify({"ok": False, "error": "acceso sin autenticar"}), 401
    usuario = ses.get("usuario")
    _, error = _escritor_libro_o_404(usuario, libro_id)
    if error:
        return error
    p = request.get_json(silent=True) or {}
    ids = p.get("ids", [])
    if not lds_esc.limite_ids(ids):
        return jsonify({"ok": False, "error": "Lista de orden no válida."}), 400
    if p.get("que") == "capitulos":
        ok, motivo = lds_esc.ordenar_capitulos(usuario, libro_id, ids)
    else:
        ok, motivo = lds_esc.ordenar_elementos(
            usuario, libro_id, str(p.get("tipo", "")), ids
        )
    if not ok:
        return jsonify({"ok": False, "error": motivo}), 400
    return jsonify({"ok": True})


@app.route("/api/escritor/libros/<libro_id>/relaciones", methods=["POST"])
def escritor_crear_relacion(libro_id):
    ses = _sesion_actual()
    if not ses:
        return jsonify({"ok": False, "error": "acceso sin autenticar"}), 401
    usuario = ses.get("usuario")
    _, error = _escritor_libro_o_404(usuario, libro_id)
    if error:
        return error
    p = request.get_json(silent=True) or {}
    reg, motivo = lds_esc.crear_relacion(
        usuario,
        libro_id,
        str(p.get("origen", "")),
        str(p.get("destino", "")),
        p.get("tipo", ""),
        p.get("nota", ""),
    )
    if not reg:
        return jsonify({"ok": False, "error": motivo}), 400
    return jsonify({"ok": True, "relacion": reg})


@app.route(
    "/api/escritor/libros/<libro_id>/relaciones/<relacion_id>", methods=["DELETE"]
)
def escritor_relacion(libro_id, relacion_id):
    ses = _sesion_actual()
    if not ses:
        return jsonify({"ok": False, "error": "acceso sin autenticar"}), 401
    ok, motivo = lds_esc.borrar_relacion(ses.get("usuario"), libro_id, relacion_id)
    if not ok:
        return jsonify({"ok": False, "error": motivo}), 400
    return jsonify({"ok": True})


@app.route("/api/escritor/libros/<libro_id>/relaciones/<relacion_id>", methods=["POST"])
def escritor_relacion_editar(libro_id, relacion_id):
    """Edita una relación existente (elementos, tipo o nota)."""
    ses = _sesion_actual()
    if not ses:
        return jsonify({"ok": False, "error": "acceso sin autenticar"}), 401
    usuario = ses.get("usuario")
    _, error = _escritor_libro_o_404(usuario, libro_id)
    if error:
        return error
    p = request.get_json(silent=True) or {}
    ok, motivo = lds_esc.editar_relacion(
        usuario,
        libro_id,
        relacion_id,
        p.get("tipo"),
        p.get("nota"),
        p.get("origen"),
        p.get("destino"),
    )
    if not ok:
        return jsonify({"ok": False, "error": motivo}), 400
    return jsonify({"ok": True})


@app.route("/api/escritor/libros/<libro_id>/analisis", methods=["GET"])
def escritor_analisis(libro_id):
    """Análisis LOCAL del libro (números reales, sin motores IA)."""
    ses = _sesion_actual()
    if not ses:
        return jsonify({"ok": False, "error": "acceso sin autenticar"}), 401
    usuario = ses.get("usuario")
    _, error = _escritor_libro_o_404(usuario, libro_id)
    if error:
        return error
    return jsonify({"ok": True, "analisis": lds_esc.analisis_local(usuario, libro_id)})


@app.route("/api/escritor/libros/<libro_id>/continuidad", methods=["GET"])
def escritor_continuidad(libro_id):
    """Continuidad LOCAL del libro (comprobaciones sin motores IA)."""
    ses = _sesion_actual()
    if not ses:
        return jsonify({"ok": False, "error": "acceso sin autenticar"}), 401
    usuario = ses.get("usuario")
    _, error = _escritor_libro_o_404(usuario, libro_id)
    if error:
        return error
    return jsonify(
        {"ok": True, "continuidad": lds_esc.continuidad_local(usuario, libro_id)}
    )


@app.route(
    "/api/escritor/libros/<libro_id>/importaciones",
    methods=["GET", "POST"],
)
def escritor_importaciones(libro_id):
    """Importación local de un capítulo y propuestas con pruebas.

    La llesca 1 no usa motores externos: funciona también con el modo
    privado total activo y nunca crea elementos/escenas sin aceptación.
    """
    ses = _sesion_actual()
    if not ses:
        return jsonify({"ok": False, "error": "acceso sin autenticar"}), 401
    usuario = ses.get("usuario")
    _, error = _escritor_libro_o_404(usuario, libro_id)
    if error:
        return error
    if request.method == "GET":
        return jsonify({"ok": True, **lds_esc.importaciones(usuario, libro_id)})
    p = request.get_json(silent=True) or {}
    resultado, motivo = lds_esc.crear_importacion_capitulo(
        usuario,
        libro_id,
        p.get("titulo", ""),
        p.get("texto", ""),
        p.get("idioma") or None,
    )
    if not resultado:
        return jsonify({"ok": False, "error": motivo}), 400
    lds_esc.auditar(
        usuario,
        "importacion_capitulo",
        "propuestas=%d" % len(resultado["propuestas"]),
    )
    return jsonify({"ok": True, **resultado})


@app.route(
    "/api/escritor/libros/<libro_id>/propuestas/<propuesta_id>/aceptar",
    methods=["POST"],
)
def escritor_aceptar_propuesta(libro_id, propuesta_id):
    ses = _sesion_actual()
    if not ses:
        return jsonify({"ok": False, "error": "acceso sin autenticar"}), 401
    usuario = ses.get("usuario")
    _, error = _escritor_libro_o_404(usuario, libro_id)
    if error:
        return error
    p = request.get_json(silent=True) or {}
    propuesta, motivo = lds_esc.aceptar_propuesta(
        usuario, libro_id, propuesta_id, p)
    if not propuesta:
        return jsonify({"ok": False, "error": motivo}), 400
    lds_esc.auditar(usuario, "propuesta_aceptada", propuesta["tipo"])
    return jsonify({"ok": True, "propuesta": propuesta})


@app.route(
    "/api/escritor/libros/<libro_id>/propuestas/<propuesta_id>/rechazar",
    methods=["POST"],
)
def escritor_rechazar_propuesta(libro_id, propuesta_id):
    ses = _sesion_actual()
    if not ses:
        return jsonify({"ok": False, "error": "acceso sin autenticar"}), 401
    usuario = ses.get("usuario")
    _, error = _escritor_libro_o_404(usuario, libro_id)
    if error:
        return error
    propuesta, motivo = lds_esc.rechazar_propuesta(
        usuario, libro_id, propuesta_id)
    if not propuesta:
        return jsonify({"ok": False, "error": motivo}), 400
    lds_esc.auditar(usuario, "propuesta_rechazada", propuesta["tipo"])
    return jsonify({"ok": True, "propuesta": propuesta})



# ──────────────────────────────────────────────────────────────
# Nit 22-23/12/2026: fases 2-6 + anàlisi de text + gènere/ganxo
# Tot local; res no surt fora ni en mode privat ni sense ell.
# ──────────────────────────────────────────────────────────────

def _nit_sesion_libro(libro_id):
    ses = _sesion_actual()
    if not ses:
        return None, (jsonify({"ok": False,
                                "error": "acceso sin autenticar"}), 401)
    usuario = ses.get("usuario")
    _, error = _escritor_libro_o_404(usuario, libro_id)
    if error:
        return None, error
    return usuario, None


def _nit_capitulos(usuario, libro_id):
    return [{"id": c.get("id"), "titulo": c.get("titulo", ""),
             "texto": c.get("contenido", "")}
            for c in lds_esc.capitulos(usuario, libro_id)]


def _nit_texto_libro(usuario, libro_id):
    return "\n\n".join(c["texto"] for c in _nit_capitulos(usuario, libro_id)
                       if c["texto"].strip())


@app.route("/api/escritor/libros/<libro_id>/libro-completo",
           methods=["POST"])
def escritor_libro_completo(libro_id):
    """Fase 2+3: importa el llibre sencer (fitxer o text) en local.

    Retorna progrés real i univers consolidat amb proves. No crea
    elements: les propostes les accepta l'autor. L'estat complet
    (amb el text) no s'envia al navegador.
    """
    usuario, error = _nit_sesion_libro(libro_id)
    if error:
        return error
    import libro_completo
    idioma = request.values.get("idioma") or None
    archivo = request.files.get("archivo")
    if archivo is not None and archivo.filename:
        datos = archivo.read()
        if len(datos) > 32 * 1024 * 1024:
            return jsonify({"ok": False,
                            "error": "archivo demasiado grande"}), 400
        estado, motivo = libro_completo.crear_estado_desde_archivo(
            datos, nombre=archivo.filename, idioma=idioma)
    else:
        p = request.get_json(silent=True) or {}
        estado, motivo = libro_completo.crear_estado(
            p.get("texto", ""), idioma=p.get("idioma") or idioma,
            titulo=p.get("titulo") or None)
    if not estado:
        return jsonify({"ok": False, "error": motivo}), 400
    max_caps = request.values.get("max_capitulos")
    try:
        max_caps = int(max_caps) if max_caps else None
    except ValueError:
        max_caps = None
    estado = libro_completo.procesar(estado, max_capitulos=max_caps)
    universo = libro_completo.consolidar(estado)
    lds_esc.auditar(usuario, "libro_completo",
                    "capitulos=%s" % universo.get("resumen", {}))
    return jsonify({"ok": True,
                    "progreso": libro_completo.progreso(estado),
                    "universo": universo})


@app.route("/api/escritor/libros/<libro_id>/asesor", methods=["GET"])
def escritor_asesor(libro_id):
    """Fase 4: incoherències i veu/temps dels capítols del llibre."""
    usuario, error = _nit_sesion_libro(libro_id)
    if error:
        return error
    import asesor_libro
    caps = _nit_capitulos(usuario, libro_id)
    entidades = {"personajes": [], "lugares": [], "objetos": []}
    for tipo, clave in (("personaje", "personajes"), ("lugar", "lugares"),
                        ("objeto", "objetos")):
        try:
            entidades[clave] = [
                e.get("nombre") for e in
                lds_esc._elementos(usuario, libro_id, tipo)]
        except Exception:
            pass
    # Prova real 2026-12-23: en poesia/autoajuda l'assessor de
    # continuïtat donava avisos falsos; el gènere detectat mana.
    genero = None
    try:
        import genero_documento
        texto_libro = _nit_texto_libro(usuario, libro_id)
        if texto_libro.strip():
            genero = genero_documento.detectar_genero(
                texto_libro).get("genero_principal")
    except Exception:
        genero = None
    return jsonify({"ok": True, "asesor": asesor_libro.analizar_libro(
        caps, entidades=entidades, genero=genero)})


@app.route("/api/escritor/libros/<libro_id>/mapa-universo",
           methods=["GET"])
def escritor_mapa_universo(libro_id):
    """Vista visual de l'univers: mapa des de les dades reals.

    Tot local: extracció dels capítols (libro_completo), elements i
    relacions de l'autor, conflictes de l'assessor i temes de
    l'anàlisi de text. Les edicions de l'autor (etiqueta, nota,
    semàfor, llavors) viuen a part i cap reanàlisi les toca.
    """
    usuario, error = _nit_sesion_libro(libro_id)
    if error:
        return error
    import mapa_universo
    capitulos = lds_esc.capitulos(usuario, libro_id)
    elementos = lds_esc._elementos(usuario, libro_id)
    relaciones = lds_esc.relaciones(usuario, libro_id)
    mapa = mapa_universo.analizar_y_construir(
        capitulos, elementos=elementos, relaciones=relaciones,
        ediciones=mapa_universo.ediciones(usuario, libro_id))
    return jsonify({"ok": True, "mapa": mapa})


@app.route("/api/escritor/libros/<libro_id>/mapa-universo/ediciones",
           methods=["POST"])
def escritor_mapa_universo_ediciones(libro_id):
    """Correcció de l'autor sobre el mapa (protegida de reanàlisis)."""
    usuario, error = _nit_sesion_libro(libro_id)
    if error:
        return error
    import mapa_universo
    p = request.get_json(silent=True) or {}
    ediciones, motivo = mapa_universo.guardar_edicion(usuario, libro_id, p)
    if ediciones is None:
        return jsonify({"ok": False, "error": motivo}), 400
    lds_esc.auditar(usuario, "mapa_universo_edicion",
                    str(p.get("clave", ""))[:120])
    mapa = mapa_universo.analizar_y_construir(
        lds_esc.capitulos(usuario, libro_id),
        elementos=lds_esc._elementos(usuario, libro_id),
        relaciones=lds_esc.relaciones(usuario, libro_id),
        ediciones=ediciones)
    return jsonify({"ok": True, "mapa": mapa, "ediciones": ediciones})


@app.route("/api/escritor/libros/<libro_id>/analisis-texto",
           methods=["POST"])
def escritor_analisis_texto(libro_id):
    """Anàlisi de text estil examen + gènere del document."""
    usuario, error = _nit_sesion_libro(libro_id)
    if error:
        return error
    p = request.get_json(silent=True) or {}
    texto = str(p.get("texto") or "") or _nit_texto_libro(usuario, libro_id)
    if not texto.strip():
        return jsonify({"ok": False, "error": "sin texto"}), 400
    import analisis_texto
    import genero_documento
    genero = genero_documento.detectar_genero(texto, p.get("idioma"))
    resultado, motivo = analisis_texto.analizar_texto(
        texto, idioma=p.get("idioma") or None)
    if not resultado:
        return jsonify({"ok": False, "error": motivo}), 400
    return jsonify({"ok": True, "genero": genero,
                    "plan": genero_documento.plan_analisis(genero),
                    "analisis": resultado})


@app.route("/api/escritor/libros/<libro_id>/gancho", methods=["GET"])
def escritor_gancho(libro_id):
    """Ganxo per a coautors: on som, què ha passat, fils, com seguir."""
    usuario, error = _nit_sesion_libro(libro_id)
    if error:
        return error
    import gancho_coautores
    import genero_documento
    caps = _nit_capitulos(usuario, libro_id)
    texto = _nit_texto_libro(usuario, libro_id)
    genero = genero_documento.detectar_genero(texto) if texto else None
    return jsonify({"ok": True, "genero": genero,
                    "gancho": gancho_coautores.generar_gancho(
                        capitulos=caps, genero=genero)})


@app.route("/api/escritor/libros/<libro_id>/creativa", methods=["POST"])
def escritor_creativa(libro_id):
    """Fase 5: proposta local amb diff; res no s'insereix sol."""
    usuario, error = _nit_sesion_libro(libro_id)
    if error:
        return error
    p = request.get_json(silent=True) or {}
    import ayuda_creativa
    solicitud = ayuda_creativa.crear_solicitud(
        str(p.get("texto") or ""), str(p.get("tipo") or ""),
        idioma=p.get("idioma") or "ca", opciones=p.get("opciones"),
        modo_privado=lds_esc.modo_privado(usuario))
    if solicitud.get("estado") == "error":
        return jsonify({"ok": False, "error": solicitud.get("error")}), 400
    return jsonify({"ok": True, "solicitud": solicitud,
                    "propuesta": ayuda_creativa.propuesta_local(solicitud)})


@app.route("/api/escritor/libros/<libro_id>/motor-semantico",
           methods=["GET", "POST"])
def escritor_motor_semantico(libro_id):
    """Motor semàntic (segona onada, local): descripcions, evolució,
    relacions i reescriptura curta amb la cadena IA gratuïta.

    GET: estat de la cadena (sense secrets). POST: una crida només si
    NO hi ha mode privat total (ho mana el servidor, no el client) i
    amb confirmació explícita de proveïdor + sostre de cost + sostre
    de caràcters. Torna propostes amb evidència exacta; res s'aplica.
    """
    usuario, error = _nit_sesion_libro(libro_id)
    if error:
        return error
    import motor_semantico
    if request.method == "GET":
        return jsonify({"ok": True,
                        "modo_privado": lds_esc.modo_privado(usuario),
                        "cadena": motor_semantico.estado_cadena()})
    p = request.get_json(silent=True) or {}
    solicitud = motor_semantico.crear_solicitud(
        str(p.get("tipo") or ""), texto=p.get("texto"),
        fragmentos=p.get("fragmentos"), objetivo=p.get("objetivo"),
        idioma=p.get("idioma") or "ca",
        modo_privado=lds_esc.modo_privado(usuario))
    if solicitud.get("estado") == "error":
        return jsonify({"ok": False, "error": solicitud.get("error")}), 400
    resultado = motor_semantico.ejecutar(
        solicitud, confirmacion=p.get("confirmacion"))
    # Auditoria sense text: tipus, proveïdor i estat, res més.
    lds_esc.auditar(usuario, "motor_semantico",
                    "%s %s %s" % (solicitud["tipo"],
                                  resultado.get("proveedor") or "-",
                                  resultado.get("estado")))
    return jsonify({"ok": True, "resultado": resultado})


@app.route("/api/escritor/libros/<libro_id>/salida-editorial",
           methods=["GET"])
def escritor_salida_editorial(libro_id):
    """Fase 6: avisos de maquetació i peces de llibre (plantilles)."""
    usuario, error = _nit_sesion_libro(libro_id)
    if error:
        return error
    import salida_editorial
    lb = lds_esc.libro(usuario, libro_id) or {}
    libro = {"titulo": lb.get("titulo", ""),
             "autor": lb.get("autor", ""),
             "capitulos": _nit_capitulos(usuario, libro_id)}
    return jsonify({"ok": True,
                    "avisos": salida_editorial.avisos_maquetacion(libro),
                    "piezas": salida_editorial.piezas_libro(libro)})


def _reco_estado_usuario(usuario):
    datos = lds_auth._leer_json("recomendaciones_usuarios.json", {}) or {}
    return datos.get(usuario) if isinstance(datos, dict) else None


def _reco_guardar_estado(usuario, estado):
    datos = lds_auth._leer_json("recomendaciones_usuarios.json", {}) or {}
    if not isinstance(datos, dict):
        datos = {}
    datos[usuario] = estado
    lds_auth._guardar_json("recomendaciones_usuarios.json", datos)


@app.route("/api/recomendacion-semanal", methods=["GET"])
def recomendacion_semanal():
    """Llibre de la setmana dins l'app, amb opt-in persistent.

    Correu setmanal activat per Albert (2026-12-23) NOMÉS per a qui
    s'hi apunti dins l'app: sense opt-in explícit i consentiment de
    correu desats, cap enviament (recomendaciones_envio.py).
    L'historial de rotació es desa per usuari i recarregar la mateixa
    setmana torna el mateix llibre sense avançar la rotació.
    """
    ses = _sesion_actual()
    if not ses:
        return jsonify({"ok": False, "error": "acceso sin autenticar"}), 401
    usuario = ses.get("usuario")
    import recomendaciones
    resultado, estado = recomendaciones.recomendacion_para_usuario(
        _reco_estado_usuario(usuario),
        idioma=request.values.get("idioma") or None)
    _reco_guardar_estado(usuario, estado)
    return jsonify({"ok": True, "recomendacion": resultado,
                    "preferencias": {
                        "activo": estado.get("activo"),
                        "idioma": estado.get("idioma"),
                        "correo_consentimiento": estado.get(
                            "correo_consentimiento"),
                        "correo_activado": True}})


@app.route("/api/recomendacion-semanal/preferencias", methods=["POST"])
def recomendacion_semanal_preferencias():
    """Opt-in/opt-out i gustos de la recomanació setmanal.

    Apuntar-se desa opt-in + consentiment de correu; donar-se de
    baixa ho apaga tot. Desactivat per defecte per a tothom.
    """
    ses = _sesion_actual()
    if not ses:
        return jsonify({"ok": False, "error": "acceso sin autenticar"}), 401
    usuario = ses.get("usuario")
    p = request.get_json(silent=True) or {}
    import recomendaciones
    try:
        estado = recomendaciones.actualizar_preferencias(
            _reco_estado_usuario(usuario), p)
    except ValueError as e:
        return jsonify({"ok": False, "error": str(e)}), 400
    _reco_guardar_estado(usuario, estado)
    return jsonify({"ok": True, "preferencias": {
        "activo": estado.get("activo"),
        "idioma": estado.get("idioma"),
        "generos": estado.get("generos"),
        "temas": estado.get("temas"),
        "idiomas": estado.get("idiomas"),
        "correo_consentimiento": estado.get("correo_consentimiento"),
        "correo_activado": True}})


@app.route("/api/escritor/libros/<libro_id>/calidad")
def escritor_calidad_manuscrito(libro_id):
    """Calidad del manuscrito (No AI Slop literario, LOCAL y sin coste).

    Analiza el texto de los capítulos y devuelve hallazgos con contexto y
    posición. **No modifica el manuscrito**: las sugerencias las aplica el
    usuario desde el frontal, que guarda antes una versión.
    """
    ses = _sesion_actual()
    if not ses:
        return jsonify({"ok": False, "error": "acceso sin autenticar"}), 401
    usuario = ses.get("usuario")
    _, error = _escritor_libro_o_404(usuario, libro_id)
    if error:
        return error
    caps = lds_esc.capitulos(usuario, libro_id)
    import calidad_manuscrito

    informe = calidad_manuscrito.analizar(caps, lds_i18n.actual())
    # los hallazgos ya revisados por el usuario no se repiten
    descartados = _calidad_descartados(usuario, libro_id)
    informe["hallazgos"] = [
        h for h in informe["hallazgos"] if _clave_hallazgo(h) not in descartados
    ]
    informe["resumen"]["hallazgos"] = len(informe["hallazgos"])
    return jsonify({"ok": True, "calidad": informe})


def _clave_hallazgo(h):
    return "%s|%s|%s" % (
        h.get("capitulo_id", ""),
        h.get("codigo", ""),
        h.get("posicion", 0),
    )


def _calidad_descartados(usuario, libro_id):
    try:
        datos = lds_auth._leer_json("escritor_calidad.json", {}) or {}
        return set(datos.get(usuario, {}).get(libro_id, []))
    except Exception:
        return set()


@app.route("/api/escritor/libros/<libro_id>/calidad/descartar", methods=["POST"])
def escritor_calidad_descartar(libro_id):
    """Marca un hallazgo como revisado (no vuelve a aparecer)."""
    ses = _sesion_actual()
    if not ses:
        return jsonify({"ok": False, "error": "acceso sin autenticar"}), 401
    usuario = ses.get("usuario")
    _, error = _escritor_libro_o_404(usuario, libro_id)
    if error:
        return error
    p = request.get_json(silent=True) or {}
    clave = str(p.get("clave") or "")[:120]
    if not clave:
        return jsonify({"ok": False, "error": "Falta el hallazgo."}), 400
    with lds_auth._lock:
        datos = lds_auth._leer_json("escritor_calidad.json", {}) or {}
        por_usuario = datos.setdefault(usuario, {})
        lista = por_usuario.setdefault(libro_id, [])
        if clave not in lista:
            lista.append(clave)
            del lista[:-200]  # límite conservador
        lds_auth._guardar_json("escritor_calidad.json", datos)
    return jsonify({"ok": True})


@app.route(
    "/api/escritor/libros/<libro_id>/capitulos/<capitulo_id>/aplicar", methods=["POST"]
)
def escritor_aplicar_sugerencia(libro_id, capitulo_id):
    """Aplica en el capítulo el texto que el usuario escribió para un hallazgo.

    Seguridad: comprueba que el fragmento original sigue donde se detectó,
    guarda ANTES una versión del capítulo y solo entonces sustituye. Si algo no
    encaja, no toca el manuscrito.
    """
    ses = _sesion_actual()
    if not ses:
        return jsonify({"ok": False, "error": "acceso sin autenticar"}), 401
    usuario = ses.get("usuario")
    _, error = _escritor_libro_o_404(usuario, libro_id)
    if error:
        return error
    p = request.get_json(silent=True) or {}
    original = str(p.get("original") or "")
    nuevo = str(p.get("nuevo") or "")
    if not original.strip() or not nuevo.strip():
        return jsonify({"ok": False, "error": "Falta el texto a sustituir."}), 400
    if len(nuevo) > lds_esc.LIMITE_TEXTO:
        return jsonify({"ok": False, "error": "El texto es demasiado largo."}), 400
    caps = lds_esc.capitulos(usuario, libro_id)
    cap = next((c for c in caps if c.get("id") == capitulo_id), None)
    if cap is None:
        return jsonify({"ok": False, "error": "Ese capítulo no existe."}), 404
    contenido = str(cap.get("contenido") or "")
    if contenido.count(original) != 1:
        # el texto cambió desde que se detectó: no se arriesga
        return jsonify(
            {
                "ok": False,
                "error": "El fragmento original ya no está en el "
                "capítulo (o aparece más de una vez). "
                "Vuelve a analizar.",
            }
        ), 409
    lds_esc.crear_version(
        usuario, libro_id, capitulo_id, "antes de aplicar una sugerencia de calidad"
    )
    contenido_nuevo = contenido.replace(original, nuevo, 1)
    ok, motivo = lds_esc.editar_capitulo(
        usuario, libro_id, capitulo_id, None, contenido_nuevo, None
    )
    if not ok:
        return jsonify({"ok": False, "error": motivo}), 400
    lds_esc.auditar(usuario, "calidad_sugerencia", capitulo_id[:40])
    return jsonify({"ok": True, "contenido": contenido_nuevo})


@app.route("/api/escritor/libros/<libro_id>/buscar")
def escritor_buscar(libro_id):
    """Búsqueda básica DENTRO del libro (nunca entre libros ni usuarios)."""
    ses = _sesion_actual()
    if not ses:
        return jsonify({"ok": False, "error": "acceso sin autenticar"}), 401
    usuario = ses.get("usuario")
    _, error = _escritor_libro_o_404(usuario, libro_id)
    if error:
        return error
    q = str(request.args.get("q", ""))
    return jsonify({"ok": True, "resultado": lds_esc.buscar(usuario, libro_id, q)})


@app.route("/api/escritor/libros/<libro_id>/documentos", methods=["GET", "POST"])
def escritor_documentos(libro_id):
    """GET = listar · POST = subir (reutiliza el almacén de LibraryDS)."""
    ses = _sesion_actual()
    if not ses:
        return jsonify({"ok": False, "error": "acceso sin autenticar"}), 401
    usuario = ses.get("usuario")
    _, error = _escritor_libro_o_404(usuario, libro_id)
    if error:
        return error
    if request.method == "POST":
        archivo = request.files.get("archivo")
        reg, motivo = lds_esc.guardar_documento(
            usuario,
            libro_id,
            archivo,
            str(request.form.get("elemento", "") or "") or None,
        )
        if not reg:
            return jsonify({"ok": False, "error": motivo}), 400
        return jsonify({"ok": True, "documento": reg})
    elemento_id = str(request.args.get("elemento", "") or "") or None
    return jsonify(
        {"ok": True, "documentos": lds_esc.documentos(usuario, libro_id, elemento_id)}
    )


@app.route(
    "/api/escritor/libros/<libro_id>/documentos/<doc_id>", methods=["DELETE", "POST"]
)
def escritor_documento(libro_id, doc_id):
    """DELETE = eliminar · POST = asociar a un elemento."""
    ses = _sesion_actual()
    if not ses:
        return jsonify({"ok": False, "error": "acceso sin autenticar"}), 401
    usuario = ses.get("usuario")
    _, error = _escritor_libro_o_404(usuario, libro_id)
    if error:
        return error
    if request.method == "DELETE":
        ok, motivo = lds_esc.borrar_documento(usuario, libro_id, doc_id)
    else:
        p = request.get_json(silent=True) or {}
        ok, motivo = lds_esc.asociar_documento(
            usuario, libro_id, doc_id, str(p.get("elemento", "") or "")
        )
    if not ok:
        return jsonify({"ok": False, "error": motivo}), 400
    return jsonify({"ok": True})


@app.route("/api/escritor/libros/<libro_id>/documentos/<doc_id>/descargar")
def escritor_documento_descargar(libro_id, doc_id):
    """Descarga comprobando propietario Y libro: un documento de otro usuario
    responde 404 (no confirma que exista ni revela su contenido)."""
    from flask import send_from_directory

    ses = _sesion_actual()
    if not ses:
        return jsonify({"ok": False, "error": "acceso sin autenticar"}), 401
    usuario = ses.get("usuario")
    ruta = lds_esc.ruta_documento(usuario, libro_id, doc_id)
    if not ruta or not os.path.exists(ruta):
        return jsonify({"ok": False, "error": "Documento no encontrado"}), 404
    return send_from_directory(os.path.dirname(ruta), os.path.basename(ruta))


@app.route("/api/escritor/libros/<libro_id>/manuscrito")
def escritor_manuscrito(libro_id):
    """Universo Manuscrito: partes, capítulos (con versiones) y notas."""
    ses = _sesion_actual()
    if not ses:
        return jsonify({"ok": False, "error": "acceso sin autenticar"}), 401
    usuario = ses.get("usuario")
    _, error = _escritor_libro_o_404(usuario, libro_id)
    if error:
        return error
    return jsonify(
        {
            "ok": True,
            "partes": lds_esc.partes(usuario, libro_id),
            "capitulos": lds_esc.capitulos(usuario, libro_id),
            "notas": lds_esc.notas(usuario, libro_id),
        }
    )


@app.route("/api/escritor/libros/<libro_id>/partes", methods=["POST"])
def escritor_crear_parte(libro_id):
    ses = _sesion_actual()
    if not ses:
        return jsonify({"ok": False, "error": "acceso sin autenticar"}), 401
    usuario = ses.get("usuario")
    _, error = _escritor_libro_o_404(usuario, libro_id)
    if error:
        return error
    p = request.get_json(silent=True) or {}
    reg, motivo = lds_esc.crear_parte(usuario, libro_id, p.get("titulo", ""))
    if not reg:
        return jsonify({"ok": False, "error": motivo}), 400
    return jsonify({"ok": True, "parte": reg})


@app.route(
    "/api/escritor/libros/<libro_id>/partes/<parte_id>", methods=["POST", "DELETE"]
)
def escritor_parte(libro_id, parte_id):
    ses = _sesion_actual()
    if not ses:
        return jsonify({"ok": False, "error": "acceso sin autenticar"}), 401
    usuario = ses.get("usuario")
    _, error = _escritor_libro_o_404(usuario, libro_id)
    if error:
        return error
    p = request.get_json(silent=True) or {}
    if request.method == "DELETE":
        # Los capítulos NO se borran: pasan a quedarse sin parte.
        ok, motivo = lds_esc.borrar_parte(
            usuario, libro_id, parte_id, mover_capitulos=True
        )
    else:
        ok, motivo = lds_esc.editar_parte(usuario, libro_id, parte_id, p.get("titulo"))
    if not ok:
        return jsonify({"ok": False, "error": motivo}), 400
    return jsonify({"ok": True})


@app.route("/api/escritor/libros/<libro_id>/orden-partes", methods=["POST"])
def escritor_orden_partes(libro_id):
    """Reordena las partes (el orden se conserva tras recargar)."""
    ses = _sesion_actual()
    if not ses:
        return jsonify({"ok": False, "error": "acceso sin autenticar"}), 401
    usuario = ses.get("usuario")
    _, error = _escritor_libro_o_404(usuario, libro_id)
    if error:
        return error
    p = request.get_json(silent=True) or {}
    ids = p.get("ids", [])
    if not lds_esc.limite_ids(ids):
        return jsonify({"ok": False, "error": "Lista de orden no válida."}), 400
    ok, motivo = lds_esc.ordenar_partes(usuario, libro_id, ids)
    if not ok:
        return jsonify({"ok": False, "error": motivo}), 400
    return jsonify({"ok": True})


@app.route("/api/escritor/libros/<libro_id>/capitulos", methods=["POST"])
def escritor_crear_capitulo(libro_id):
    ses = _sesion_actual()
    if not ses:
        return jsonify({"ok": False, "error": "acceso sin autenticar"}), 401
    usuario = ses.get("usuario")
    _, error = _escritor_libro_o_404(usuario, libro_id)
    if error:
        return error
    p = request.get_json(silent=True) or {}
    reg, motivo = lds_esc.crear_capitulo(
        usuario,
        libro_id,
        p.get("titulo", ""),
        p.get("parte") or None,
        p.get("estado"),
        p.get("escenas"),
    )
    if not reg:
        return jsonify({"ok": False, "error": motivo}), 400
    return jsonify({"ok": True, "capitulo": reg})


@app.route(
    "/api/escritor/libros/<libro_id>/capitulos/<capitulo_id>",
    methods=["POST", "DELETE"],
)
def escritor_capitulo(libro_id, capitulo_id):
    """POST = editar (título, contenido o parte) · DELETE = eliminar."""
    ses = _sesion_actual()
    if not ses:
        return jsonify({"ok": False, "error": "acceso sin autenticar"}), 401
    usuario = ses.get("usuario")
    _, error = _escritor_libro_o_404(usuario, libro_id)
    if error:
        return error
    p = request.get_json(silent=True) or {}
    if request.method == "DELETE":
        ok, motivo = lds_esc.borrar_capitulo(usuario, libro_id, capitulo_id)
    else:
        ok, motivo = lds_esc.editar_capitulo(
            usuario,
            libro_id,
            capitulo_id,
            p.get("titulo"),
            p.get("contenido"),
            p.get("parte"),
            p.get("estado"),
            p.get("escenas"),
        )
    if not ok:
        return jsonify({"ok": False, "error": motivo}), 400
    return jsonify({"ok": True})


@app.route("/api/escritor/libros/<libro_id>/notas", methods=["POST"])
def escritor_crear_nota(libro_id):
    ses = _sesion_actual()
    if not ses:
        return jsonify({"ok": False, "error": "acceso sin autenticar"}), 401
    usuario = ses.get("usuario")
    p = request.get_json(silent=True) or {}
    reg, motivo = lds_esc.crear_nota(
        usuario,
        libro_id,
        p.get("texto", ""),
        p.get("capitulo") or None,
        p.get("parte") or None,
    )
    if not reg:
        return jsonify({"ok": False, "error": motivo}), 400
    return jsonify({"ok": True, "nota": reg})


@app.route(
    "/api/escritor/libros/<libro_id>/notas/<nota_id>", methods=["POST", "DELETE"]
)
def escritor_nota(libro_id, nota_id):
    ses = _sesion_actual()
    if not ses:
        return jsonify({"ok": False, "error": "acceso sin autenticar"}), 401
    usuario = ses.get("usuario")
    _, error = _escritor_libro_o_404(usuario, libro_id)
    if error:
        return error
    if request.method == "DELETE":
        ok, motivo = lds_esc.borrar_nota(usuario, libro_id, nota_id)
    else:
        p = request.get_json(silent=True) or {}
        ok, motivo = lds_esc.editar_nota(
            usuario,
            libro_id,
            nota_id,
            p.get("texto", ""),
            p.get("capitulo", lds_esc.AUSENTE),
            p.get("parte", lds_esc.AUSENTE),
        )
    if not ok:
        return jsonify({"ok": False, "error": motivo}), 400
    return jsonify({"ok": True})


@app.route(
    "/api/escritor/libros/<libro_id>/capitulos/<capitulo_id>/versiones",
    methods=["POST"],
)
def escritor_crear_version(libro_id, capitulo_id):
    """Guarda una copia REAL del contenido actual del capítulo."""
    ses = _sesion_actual()
    if not ses:
        return jsonify({"ok": False, "error": "acceso sin autenticar"}), 401
    _, error = _escritor_libro_o_404(ses.get("usuario"), libro_id)
    if error:
        return error
    p = request.get_json(silent=True) or {}
    reg, motivo = lds_esc.crear_version(
        ses.get("usuario"), libro_id, capitulo_id, p.get("etiqueta", "")
    )
    if not reg:
        return jsonify({"ok": False, "error": motivo}), 400
    return jsonify({"ok": True, "version": reg})


@app.route("/api/escritor/libros/<libro_id>/capitulos/<capitulo_id>/comparar")
def escritor_comparar_versiones(libro_id, capitulo_id):
    """Diff real entre dos versiones del capítulo (o contra el contenido actual).

    `?desde=<id>&hasta=<id|actual>`. Devuelve líneas iguales, añadidas y
    quitadas. No modifica nada.
    """
    ses = _sesion_actual()
    if not ses:
        return jsonify({"ok": False, "error": "acceso sin autenticar"}), 401
    usuario = ses.get("usuario")
    _, error = _escritor_libro_o_404(usuario, libro_id)
    if error:
        return error
    cap = lds_esc.capitulo(usuario, libro_id, capitulo_id)
    if not cap:
        return jsonify({"ok": False, "error": "Ese capítulo no existe."}), 404
    desde = request.args.get("desde", "")
    hasta = request.args.get("hasta", "actual")
    versiones = {v.get("id"): v for v in cap.get("versiones", [])}
    if desde not in versiones:
        return jsonify({"ok": False, "error": "Versión de origen no válida."}), 400
    if hasta == "actual":
        texto_hasta = cap.get("contenido", "")
    elif hasta in versiones:
        texto_hasta = versiones[hasta].get("contenido", "")
    else:
        return jsonify({"ok": False, "error": "Versión de destino no válida."}), 400
    import diferencias

    diff = diferencias.comparar(versiones[desde].get("contenido", ""), texto_hasta)
    return jsonify(
        {
            "ok": True,
            "comparacion": diff,
            "desde": {
                "id": desde,
                "etiqueta": versiones[desde].get("etiqueta", ""),
                "ts": versiones[desde].get("ts", ""),
            },
            "hasta": (
                {"id": "actual", "etiqueta": "contenido actual", "ts": ""}
                if hasta == "actual"
                else {
                    "id": hasta,
                    "etiqueta": versiones[hasta].get("etiqueta", ""),
                    "ts": versiones[hasta].get("ts", ""),
                }
            ),
        }
    )


@app.route(
    "/api/escritor/libros/<libro_id>/capitulos/<capitulo_id>"
    "/versiones/<version_id>/recuperar",
    methods=["POST"],
)
def escritor_recuperar_version(libro_id, capitulo_id, version_id):
    """Restaura una versión guardando antes el estado actual."""
    ses = _sesion_actual()
    if not ses:
        return jsonify({"ok": False, "error": "acceso sin autenticar"}), 401
    _, error = _escritor_libro_o_404(ses.get("usuario"), libro_id)
    if error:
        return error
    ok, motivo = lds_esc.recuperar_version(
        ses.get("usuario"), libro_id, capitulo_id, version_id
    )
    if not ok:
        return jsonify({"ok": False, "error": motivo}), 400
    return jsonify({"ok": True})


@app.route("/api/escritor/privado", methods=["POST"])
def escritor_privado():
    """Activa o desactiva el MODO PRIVADO TOTAL.

    Con el modo activo, ninguna función IA de Escritor puede ejecutarse: el
    bloqueo se aplica en el backend (lds_esc.ia_permitida), no en el navegador.
    """
    ses = _sesion_actual()
    if not ses:
        return jsonify({"ok": False, "error": "acceso sin autenticar"}), 401
    p = request.get_json(silent=True) or {}
    estado = lds_esc.fijar_modo_privado(ses.get("usuario"), bool(p.get("activo")))
    lds_esc.auditar(ses.get("usuario"), "privado_on" if estado else "privado_off")
    return jsonify({"ok": True, "privado": estado})


@app.route("/api/escritor/ia/<funcion>", methods=["POST"])
def escritor_ia(funcion):
    """Punto ÚNICO de salida hacia IA desde Escritor.

    Si el modo privado total está activo, se rechaza aquí: la petición nunca
    llega a ningún proveedor, aunque se llame directamente a esta ruta.
    """
    ses = _sesion_actual()
    if not ses:
        return jsonify({"ok": False, "error": "acceso sin autenticar"}), 401
    usuario = ses.get("usuario")
    if not lds_esc.ia_permitida(usuario):
        lds_esc.auditar(usuario, "ia_bloqueado", funcion)
        return jsonify(
            {
                "ok": False,
                "bloqueado": True,
                "error": "Modo privado total activo: los motores IA "
                "están desactivados.",
            }
        ), 403
    p = request.get_json(silent=True) or {}
    libro_id = str(p.get("libro", "") or "")
    ok, motivo, mensajes = lds_esc.preparar_ia(
        usuario, libro_id, funcion, p.get("entrada", "")
    )
    if not ok:
        if motivo == "privado":
            lds_esc.auditar(usuario, "ia_bloqueado", funcion)
            return jsonify(
                {
                    "ok": False,
                    "bloqueado": True,
                    "error": "Modo privado total activo: los motores IA "
                    "están desactivados.",
                }
            ), 403
        if motivo == "libro":
            # 404 uniforme: un libro ajeno no se distingue de uno inexistente.
            return jsonify({"ok": False, "error": "Ese libro no existe."}), 404
        if motivo == "funcion":
            return jsonify({"ok": False, "error": "Función IA desconocida."}), 404
        lds_esc.auditar(usuario, "ia_rechazado", "%s/%s" % (funcion, motivo))
        if motivo == "vacio":
            return jsonify({"ok": False, "error": "Escribe algo para continuar."}), 400
        return jsonify(
            {"ok": False, "error": "El texto es demasiado largo (máx. 4000)."}
        ), 400
    # Cadena de IA (D-032) con el modelo ASIGNADO a esta función concreta
    # desde Administración → Gestión de IA. El asignado manda: si el
    # administrador fijó uno para «consulta»/«resumen»/«mejorar», es ESE el que
    # se usa, no el general. Si falla, se itera por el resto de candidatos y
    # luego por el resto de proveedores de la cadena.
    t0_ia = time.time()
    respuesta = None
    motor = None
    import cadena_ia as _cadena
    import flm_admin as _flm

    for nombre in _cadena.a_intentar(usar_groq=True):
        if nombre == "freellmapi":
            for cand in _flm.modelos_para_chat(limite=4, funcion=funcion):
                _est, _dat, _ = _flm.peticion(
                    "/v1/chat/completions",
                    {"model": cand, "messages": mensajes, "max_tokens": 700},
                    token=_flm.token_unificado(),
                    timeout=35,
                )
                if _est == 200:
                    try:
                        respuesta = _dat["choices"][0]["message"]["content"]
                    except Exception:
                        respuesta = None
                if respuesta:
                    motor = "freellmapi"
                    break
                if _est not in (404, 410, 503):
                    break  # error del transporte: no insistir
        elif nombre == "groq":
            if groq_disponible():
                _r = groq_chat(mensajes)
                if _r:
                    respuesta, motor = _r, "groq"
        if respuesta:
            break
    if not respuesta:
        # v3.18.1: alternativa heredada de DetectStudio. DetectStudio usaba
        # Vireonix cuando Groq agotaba sus peticiones o devolvía HTTP 429;
        # aquí se replica el patrón. Solo si el administrador lo activa
        # (`vireonix_activo` en config_ia.json): su cuota es gratuita y está
        # verificada en `/api/limits`, pero no se usa por omisión.
        import servicios_externos as _serv

        if _serv.disponible_vireonix():
            alt = _serv.vireonix_chat(mensajes)
            if alt:
                respuesta, motor = alt, "vireonix"
    if not respuesta:
        # Honestidad: no se simula ninguna respuesta.
        if not groq_disponible() and not _flm.token_unificado():
            return jsonify(
                {
                    "ok": False,
                    "sin_motor": True,
                    "error": "No hay ningún motor IA configurado en "
                    "este entorno. Pide la clave Pro o "
                    "configura la clave del proveedor en el "
                    "panel de administración.",
                }
            ), 503
        return jsonify(
            {
                "ok": False,
                "error": "El motor IA no ha respondido. Inténtalo de "
                "nuevo en unos segundos.",
            }
        ), 502
    # ── Capa de calidad «No AI Slop», perfil literario (v3.18.0) ──────────
    # Segunda pasada LOCAL sobre la respuesta del motor: quita relleno,
    # clichés emocionales y abstracciones vacías, y señala (sin cortar) la
    # prosa intensa o las cadenas de adverbios, que pueden ser voz del autor.
    # No llama a ningún proveedor (coste cero) y si falla, la respuesta
    # original se presenta tal cual. El texto del usuario nunca se modifica.
    t_ia = time.time() - t0_ia
    try:
        import calidad_escritor as _cal_esc

        respuesta, calidad = _cal_esc.revisar(respuesta, lds_i18n.actual(), funcion)
        # Criterios literarios ampliados (v3.20.2): señalan sin reescribir.
        # Se mezclan en los hallazgos del perfil para que el panel los muestre
        # junto a los demás, sin duplicar el motor ni tocar el texto.
        try:
            extra = _cal_esc.revisar_literario(respuesta, lds_i18n.actual(), funcion)
            if extra.get("hallazgos"):
                base = calidad.get("hallazgos") or []
                vistos = {(h.get("codigo"), (h.get("antes") or "")[:40]) for h in base}
                for h in extra["hallazgos"]:
                    clave = (h.get("codigo"), (h.get("antes") or "")[:40])
                    if clave not in vistos:
                        base.append(h)
                calidad["hallazgos"] = base[:20]
                calidad["avisos"] = len(calidad["hallazgos"])
        except Exception:
            pass  # los avisos literarios nunca rompen
    except Exception:
        calidad = {
            "revisado": False,
            "cambios": 0,
            "hallazgos": [],
            "perfil": "literario",
        }
    # Auditoría con proveedor, modelo y duración (patrón de medición de
    # DetectStudio): nunca con contenido del usuario ni con la clave.
    lds_esc.auditar(
        usuario,
        "ia:" + funcion,
        "motor=%s · %.1fs%s" % (motor, t_ia, " · libro=" + libro_id[:40]),
    )
    return jsonify(
        {
            "ok": True,
            "funcion": funcion,
            "respuesta": respuesta,
            "calidad": calidad,
            "motor": motor,
        }
    )


# ── Bloque 5: persistencia, privacidad y seguridad (121–150) ──


@app.route("/api/escritor/integridad")
def escritor_integridad():
    """Revisión de los almacenes: legibilidad, permisos 0600 y
    referencias del usuario. Informa; no repara el contenido."""
    ses = _sesion_actual()
    if not ses:
        return jsonify({"ok": False, "error": "acceso sin autenticar"}), 401
    info = lds_esc.integridad(ses.get("usuario"))
    return jsonify(
        {
            "ok": True,
            "ficheros": info["ficheros"],
            "hallazgos": info["hallazgos"],
            "total": len(info["hallazgos"]),
        }
    )


@app.route("/api/escritor/respaldo", methods=["POST"])
def escritor_respaldo():
    """Copia de seguridad local de los almacenes (LDS_DATOS, 0600)."""
    ses = _sesion_actual()
    if not ses:
        return jsonify({"ok": False, "error": "acceso sin autenticar"}), 401
    usuario = ses.get("usuario")
    nombre, copiados = lds_esc.respaldo()
    if not nombre:
        lds_esc.auditar(usuario, "respaldo_fallido", str(copiados))
        return jsonify({"ok": False, "error": copiados}), 500
    lds_esc.auditar(usuario, "respaldo", "%d ficheros" % len(copiados))
    return jsonify({"ok": True, "directorio": nombre, "ficheros": len(copiados)})


@app.route("/api/escritor/respaldos")
def escritor_respaldos():
    """Lista de copias existentes (nombres y cifras, nunca rutas)."""
    ses = _sesion_actual()
    if not ses:
        return jsonify({"ok": False, "error": "acceso sin autenticar"}), 401
    return jsonify({"ok": True, "respaldos": lds_esc.lista_respaldos()})


@app.route("/api/escritor/exportar")
def escritor_exportar():
    """Descarga TODO el contenido del usuario en un solo JSON.

    Solo datos propios, solo local: la respuesta no incluye nada de otros
    usuarios ni rutas del servidor."""
    ses = _sesion_actual()
    if not ses:
        return jsonify({"ok": False, "error": "acceso sin autenticar"}), 401
    usuario = ses.get("usuario")
    datos = lds_esc.exportar_usuario(usuario)
    lds_esc.auditar(usuario, "exportar", "%d libros" % len(datos.get("libros", [])))
    cuerpo = json.dumps(datos, ensure_ascii=False, indent=1)
    return Response(
        cuerpo,
        mimetype="application/json",
        headers={
            "Content-Disposition": "attachment; filename=escritor-datos.json",
            "X-Content-Type-Options": "nosniff",
        },
    )


@app.route("/api/escritor/borrar-datos", methods=["POST"])
def escritor_borrar_datos():
    """Borrado total de los datos del usuario. Exige escribir BORRAR:
    sin esa confirmación NO se borra nada (y el intento queda auditado)."""
    ses = _sesion_actual()
    if not ses:
        return jsonify({"ok": False, "error": "acceso sin autenticar"}), 401
    usuario = ses.get("usuario")
    p = request.get_json(silent=True) or {}
    if str(p.get("confirmar", "") or "") != "BORRAR":
        lds_esc.auditar(usuario, "borrar_datos_rechazado")
        return jsonify(
            {"ok": False, "error": "Confirmación incorrecta: no se ha borrado nada."}
        ), 400
    resumen = lds_esc.borrar_todo_usuario(usuario)
    lds_esc.auditar(
        usuario,
        "borrar_datos",
        "%d libros, %d documentos" % (resumen["libros"], resumen["documentos"]),
    )
    return jsonify({"ok": True, "borrado": resumen})


@app.route("/api/escritor/auditoria")
def escritor_auditoria_eventos():
    """Accesos y acciones sensibles de ESTE usuario (máx. 100)."""
    ses = _sesion_actual()
    if not ses:
        return jsonify({"ok": False, "error": "acceso sin autenticar"}), 401
    return jsonify(
        {"ok": True, "eventos": lds_esc.eventos_auditoria(ses.get("usuario"))}
    )


# ── FreeLLMAPI propio (v3.20.0, D-031) ────────────────────────────────────
# El lanzador vive en la RAÍZ del árbol (`flm_arranque.py`). Se engancha AQUÍ,
# en el módulo que carga gunicorn (`wsgi.py` hace `from app import app`), y no
# en `wsgi.py`, porque `wsgi.py` no viaja en ningún paquete de despliegue: este
# hook tenía que estar donde sí viaja para no volver a quedar huérfano.
#
# Regla de oro (documentada en flm_arranque.py): un fallo de FreeLLMAPI NUNCA
# impide arrancar LibraryDS. Todo va en try/except y en un hilo daemon.
def _arrancar_freellmapi_propio():
    """Arranca el router propio si procede. Silencioso y no bloqueante.

    Se carga `flm_arranque.py` por su RUTA exacta (nunca añadiendo la raíz del
    árbol a `sys.path`): añadirla podría ensombrecer módulos de terceros o
    futuros ficheros de la raíz. Si no existe, no se hace nada.
    """
    try:
        raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        ruta_lanzador = os.path.join(raiz, "flm_arranque.py")
        if not os.path.isfile(ruta_lanzador):
            return
        import importlib.util as _ilu

        spec = _ilu.spec_from_file_location("lds_flm_arranque", ruta_lanzador)
        if spec is None or spec.loader is None:
            return
        modulo = _ilu.module_from_spec(spec)
        spec.loader.exec_module(modulo)
        modulo.asegurar()
    except Exception:
        # Sin router, LibraryDS funciona igual: la cadena de IA degrada a
        # Groq/local (D-032) y «Administración IA» lo dice con honestidad.
        pass


# ──────────────────────────────────────────────────────────────
# Edició de PDF connectada a la UI (2026-12-23, ordre d'Albert).
# Motor local backend/pdf_editar.py (pypdf, 0 €, sense xarxa).
# Sense estat: el fitxer puja, s'edita en memòria i torna com a
# descàrrega; res no es desa al servidor ni es barreja entre
# usuaris. Sessió obligatòria. Operacions estructurals honestes:
# extreure, esborrar, rotar, reordenar, dividir, fusionar,
# metadades, xifrar, desxifrar i comprimir. NO edita el text
# intern de la pàgina: això no es fingeix.
# ──────────────────────────────────────────────────────────────

def _pdf_paginas_ui(texto):
    """«1,3-5» (base 1, com ho veu l'autor) -> [0,2,3,4]."""
    salida = []
    for trozo in str(texto or "").replace(";", ",").split(","):
        trozo = trozo.strip()
        if not trozo:
            continue
        if "-" in trozo[1:]:
            ini, fin = trozo.split("-", 1)
            a, b = int(ini), int(fin)
            paso = 1 if b >= a else -1
            salida.extend(range(a - 1, b - 1 + paso, paso))
        else:
            salida.append(int(trozo) - 1)
    return salida


def _pdf_nombre_seguro(nombre, sufijo):
    base = os.path.splitext(os.path.basename(str(nombre or "documento")))[0]
    base = re.sub(r"[^A-Za-z0-9._-]+", "-", base).strip("-.") or "documento"
    return "%s-%s.pdf" % (base[:80], sufijo)


@app.route("/api/pdf/info", methods=["POST"])
def pdf_info():
    """Informació del PDF pujat (pàgines, xifrat, metadades)."""
    if not _sesion_actual():
        return jsonify({"ok": False, "error": "acceso sin autenticar"}), 401
    f = request.files.get("archivo")
    if not f:
        return jsonify({"ok": False, "error": "sin archivo"}), 400
    import pdf_editar
    try:
        datos = f.read()
        info = pdf_editar.info(datos, request.form.get("contrasena") or None)
    except ValueError as e:
        return jsonify({"ok": False, "error": str(e)}), 400
    except Exception:
        return jsonify({"ok": False,
                        "error": "No se ha podido leer el PDF."}), 400
    info["bytes"] = len(datos)
    return jsonify({"ok": True, "info": info})


@app.route("/api/pdf/editar", methods=["POST"])
def pdf_editar_ui():
    """Una operació d'edició; torna el PDF nou com a descàrrega.

    L'original mai no es toca i res no queda desat: aïllament per
    usuari per construcció (cada petició porta el seu fitxer).
    Dividir torna un ZIP amb un PDF per pàgina.
    """
    ses = _sesion_actual()
    if not ses:
        return jsonify({"ok": False, "error": "acceso sin autenticar"}), 401
    import pdf_editar
    op = str(request.form.get("operacion") or "").strip()
    clave = request.form.get("contrasena") or None
    archivos = [a for a in request.files.getlist("archivos") if a and a.filename]
    if not archivos:
        f = request.files.get("archivo")
        archivos = [f] if f and f.filename else []
    if not archivos:
        return jsonify({"ok": False, "error": "sin archivo"}), 400
    try:
        datos = [a.read() for a in archivos]
        paginas = _pdf_paginas_ui(request.form.get("paginas"))
        if op == "fusionar":
            resultado = pdf_editar.fusionar(datos)
            nombre = _pdf_nombre_seguro(archivos[0].filename, "fusionado")
        elif op == "extraer":
            resultado = pdf_editar.extraer_paginas(datos[0], paginas, clave)
            nombre = _pdf_nombre_seguro(archivos[0].filename, "paginas")
        elif op == "borrar":
            resultado = pdf_editar.borrar_paginas(datos[0], paginas, clave)
            nombre = _pdf_nombre_seguro(archivos[0].filename, "sin-paginas")
        elif op == "rotar":
            grados = int(request.form.get("grados") or 90)
            resultado = pdf_editar.rotar(
                datos[0], grados, paginas or None, clave)
            nombre = _pdf_nombre_seguro(archivos[0].filename, "rotado")
        elif op == "reordenar":
            resultado = pdf_editar.reordenar(datos[0], paginas, clave)
            nombre = _pdf_nombre_seguro(archivos[0].filename, "reordenado")
        elif op == "metadatos":
            resultado = pdf_editar.metadatos(
                datos[0],
                titulo=request.form.get("titulo") or None,
                autor=request.form.get("autor") or None,
                asunto=request.form.get("asunto") or None,
                palabras_clave=request.form.get("palabras_clave") or None,
                contrasena=clave)
            nombre = _pdf_nombre_seguro(archivos[0].filename, "metadatos")
        elif op == "cifrar":
            resultado = pdf_editar.cifrar(
                datos[0], request.form.get("contrasena_nueva") or "",
                contrasena_actual=clave)
            nombre = _pdf_nombre_seguro(archivos[0].filename, "protegido")
        elif op == "descifrar":
            resultado = pdf_editar.descifrar(datos[0], clave or "")
            nombre = _pdf_nombre_seguro(archivos[0].filename, "sin-clave")
        elif op == "comprimir":
            resultado = pdf_editar.comprimir(datos[0], clave)
            nombre = _pdf_nombre_seguro(archivos[0].filename, "comprimido")
        elif op == "dividir":
            partes = pdf_editar.dividir(datos[0], clave)
            buf = io.BytesIO()
            base = os.path.splitext(
                _pdf_nombre_seguro(archivos[0].filename, "pagina"))[0]
            with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
                for i, parte in enumerate(partes, 1):
                    z.writestr("%s-%03d.pdf" % (base, i), parte)
            return Response(
                buf.getvalue(), mimetype="application/zip",
                headers={"Content-Disposition":
                         'attachment; filename="%s.zip"' % base})
        else:
            return jsonify({"ok": False,
                            "error": "operación no válida"}), 400
    except ValueError as e:
        return jsonify({"ok": False, "error": str(e)}), 400
    except Exception:
        return jsonify({"ok": False,
                        "error": "No se ha podido editar el PDF."}), 400
    # Auditoria sense contingut: operació i mida, res més.
    try:
        lds_esc.auditar(_identidad_sesion(ses), "pdf_editar",
                        "%s %d" % (op, len(resultado)))
    except Exception:
        pass
    return Response(
        resultado, mimetype="application/pdf",
        headers={"Content-Disposition":
                 'attachment; filename="%s"' % nombre,
                 "X-LibraryDS-Paginas": str(
                     pdf_editar.info(resultado,
                                     request.form.get(
                                         "contrasena_nueva")
                                     if op == "cifrar" else None
                                     )["paginas"])})


_arrancar_freellmapi_propio()

# Correo automático de Novedades (v3.22.0): el hilo programador arranca con el
# proceso. Correcto para el arranque actual (`--workers 1`); con más de un
# worker habría que moverlo a un cron externo (documentado en el módulo).
# Si algo falla aquí, LibraryDS arranca igual: la capa nunca rompe el servicio.
try:
    import correo_novedades_auto as _correo_auto

    _correo_auto.arrancar()
except Exception:
    pass

# Recomanació setmanal per correu (2026-12-23, ordre d'Albert): fil
# programador com el de Novedades. Només envia a usuaris amb opt-in
# explícit + consentiment de correu desats des de l'app; per defecte,
# ningú rep res. Mode prova amb LDS_RECO_PRUEBA=1 (cap correu real).
try:
    import recomendaciones_envio as _reco_envio

    _reco_envio.arrancar()
except Exception:
    pass


if __name__ == "__main__":
    port = int(os.environ.get("LIBRARYDS_PORT", 5002))
    # El host es local por defecto; el add-on del Pi arranca con
    # LIBRARYDS_HOST=0.0.0.0 (dentro de su contenedor) para que el mapeo de
    # puertos de Home Assistant pueda alcanzarlo.
    host = os.environ.get("LIBRARYDS_HOST", "127.0.0.1")
    # TLS opcional (add-on del Pi): si run.sh deja cert + clave, se sirve
    # HTTPS como hace SkateDS en el 8642. Sin ellos, HTTP normal.
    _cert = os.environ.get("LDS_SSL_CERT")
    _key = os.environ.get("LDS_SSL_KEY")
    _ctx = None
    if _cert and _key and os.path.exists(_cert) and os.path.exists(_key):
        _ctx = (_cert, _key)
    app.run(host=host, port=port, debug=False, use_reloader=False, ssl_context=_ctx)
