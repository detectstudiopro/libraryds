#!/usr/bin/env python3
"""OCR local en el servidor: RapidOCR (ONNX Runtime) + pypdfium2 (v3.1.0).

¿Por qué existe este módulo?
----------------------------
Tesseract **no se puede instalar en OuiHeberg**: el alojamiento Python no da SSH
ni apt, solo pip, y en el contenedor no hay binario de OCR (comprobado: el
reconocimiento de la app devolvía texto vacío). Este módulo aporta un motor que
sí es instalable y permanente por pip:

    pypdfium2              PDF → imagen. PDFium va compilado dentro de la
                           rueda: no hace falta poppler ni ningún binario del
                           sistema (era el freno en la Raspberry).
    rapidocr-onnxruntime   Reconocimiento con modelos ONNX **incluidos en la
                           propia rueda** (13 MB): no descarga nada de Internet
                           durante la ejecución y no depende de ningún servicio
                           externo.

Reglas de diseño (las mismas que `stirling.py`, el módulo opcional hermano):

    · Degradación elegante: si falta una dependencia, si el motor falla o si se
      agota un límite, NUNCA se lanza una excepción que rompa la carga de un
      documento. Se devuelve un resultado estructurado con el error y quien
      llama decide qué hacer.
    · Nada sale del servidor: ni red, ni servicios externos, ni claves.
    · Carga diferida y en caché: la primera llamada paga la carga de los modelos
      (unos segundos); las siguientes reutilizan la instancia.
    · Concurrencia acotada: el OCR consume RAM y CPU, así que un semáforo limita
      cuántas llamadas pueden trabajar a la vez (por defecto 1).
    · Sustituible: los motores viven en un registro (`_MOTORES`). Añadir otro
      motor —tesseract, si algún día existiera el binario— es añadir una entrada
      al registro, sin tocar a quienes llaman.

Qué NO hace este módulo
-----------------------
    · No decide CUÁNDO reconocer: eso es de `app.py`, que solo llama cuando la
      extracción convencional (pypdf) no ha sacado texto suficiente. El OCR
      complementa, nunca sustituye.
    · No modifica el fichero original: renderiza en memoria y trabaja sobre la
      copia.
    · No envía documentos a ningún sitio.

Límites y consumo: ver `estado()` y las constantes de configuración.
"""

import os
import threading
import time

import auth as lds_auth   # noqa: E402  (ruta backend/; configuración persistida)

# ── Configuración persistida en config_ia.json (fichero 0600, como Stirling) ──
_CFG_ACTIVO = "ocr_local_activo"
_CFG_MOTOR = "ocr_local_motor"
_CFG_PAGINAS = "ocr_local_paginas_max"
_CFG_PPP = "ocr_local_ppp"
_CFG_TIEMPO = "ocr_local_tiempo_max"
_CFG_MB = "ocr_local_tamano_max_mb"
_CFG_SIMULTANEOS = "ocr_local_simultaneos"
# v3.8.0: lado mayor máximo (px) de la imagen que se entrega al motor.
_CFG_LADO_MAX = "ocr_local_lado_max_px"
# v3.8.0: reconocimiento por teselas en imágenes muy grandes.
_CFG_EXHAUSTIVO = "ocr_local_exhaustivo"
# v3.8.0: reconocimiento por teselas en imágenes muy grandes.
_CFG_EXHAUSTIVO = "ocr_local_exhaustivo"

MOTOR_DEFECTO = "rapidocr"

# Porcentaje/umbral de «texto insuficiente»: por debajo de esto, una página se
# considera sin capa de texto útil y es candidata a OCR. Evita reconocer páginas
# que solo traen un número de página o un pie de foto.
UMBRAL_CARACTERES = 40


def _por_defecto():
    return {
        "activo": True,
        "motor": MOTOR_DEFECTO,
        "paginas_max": 10,      # páginas reconocidas por documento
        "ppp": 200,             # resolución de renderizado (200 = buena calidad)
        # v3.8.1: 150 → 45 s. En producción el PROXY de OuiHeberg corta la
        # petición antes que Gunicorn (medido: HTTP 504 a los 91 s con la foto
        # real de 32 MB). A los 45 s de reconocimiento hay que sumar la subida
        # del fichero, así que este es el techo que cabe con margen real.
        # Resultado medido con la foto del usuario (5712x4284): pasada única
        # (~20 s, 4.011 caracteres) + teselas hasta el plazo → ~8.500-9.250
        # caracteres, que ya incluyen la letra pequeña del cartel y del mapa.
        "tiempo_max": 45,       # segundos de trabajo por documento
        # v3.8.0: acorde con MAX_CONTENT_LENGTH de Flask (128 MB).
        "tamano_max_mb": 128,   # techo del propio Flask (128 MB por subida)
        "simultaneos": 1,       # OCR simultáneos (RAM: ~0,3–0,9 GB por motor)
        # v3.8.0: techo del lado mayor de la imagen que se reconoce.
        # 2200 px cubre una página A4 a 200 ppp (1654x2339) y sobra para
        # fotos de cartel. Por encima, RapidOCR tarda minutos sin ganar
        # precisión y la petición se pasa del tiempo de Gunicorn (180 s).
        "lado_max_px": 2200,
            # v3.8.0: SÍ = imágenes muy grandes por teselas (lee también la
            # letra pequeña; más lento, más completo). NO = una pasada.
            "exhaustivo": True,
    }


def _clampear(cfg):
    """Evita que una configuración absurda (o maliciosa) agote el servidor."""
    cfg["paginas_max"] = max(1, min(int(cfg["paginas_max"]), 100))
    cfg["ppp"] = max(100, min(int(cfg["ppp"]), 400))
    cfg["tiempo_max"] = max(10, min(int(cfg["tiempo_max"]), 300))
    cfg["tamano_max_mb"] = max(1, min(int(cfg["tamano_max_mb"]), 256))
    cfg["simultaneos"] = max(1, min(int(cfg["simultaneos"]), 4))
    cfg["lado_max_px"] = max(600, min(int(cfg["lado_max_px"]), 6000))
    cfg["exhaustivo"] = bool(cfg["exhaustivo"])
    return cfg


def config():
    """Configuración vigente (valores por defecto si el admin no ha tocado nada)."""
    cfg = _por_defecto()
    try:
        crudo = lds_auth._leer_json("config_ia.json", {}) or {}
        for clave, destino in ((_CFG_ACTIVO, "activo"), (_CFG_MOTOR, "motor"),
                               (_CFG_PAGINAS, "paginas_max"), (_CFG_PPP, "ppp"),
                               (_CFG_TIEMPO, "tiempo_max"),
                               (_CFG_MB, "tamano_max_mb"),
                               (_CFG_SIMULTANEOS, "simultaneos"),
                               (_CFG_LADO_MAX, "lado_max_px"),
                                (_CFG_EXHAUSTIVO, "exhaustivo")):
            if crudo.get(clave) is not None:
                cfg[destino] = crudo[clave]
    except Exception:
        pass
    return _clampear(cfg)


def fijar_config(activo=None, motor=None, paginas_max=None, ppp=None,
                 tiempo_max=None, tamano_max_mb=None, simultaneos=None,
                 lado_max_px=None, exhaustivo=None):
    """Guarda la configuración (solo el administrador, vía endpoint).

    Devuelve la configuración resultante. No lanza: un error de disco no puede
    tumbar la petición que la cambió.
    """
    try:
        cfg = lds_auth._leer_json("config_ia.json", {}) or {}
        pares = ((_CFG_ACTIVO, activo), (_CFG_MOTOR, motor),
                 (_CFG_PAGINAS, paginas_max), (_CFG_PPP, ppp),
                 (_CFG_TIEMPO, tiempo_max), (_CFG_MB, tamano_max_mb),
                 (_CFG_SIMULTANEOS, simultaneos),
                 (_CFG_LADO_MAX, lado_max_px),
                  (_CFG_EXHAUSTIVO, exhaustivo))
        for clave, valor in pares:
            if valor is not None:
                cfg[clave] = valor
        lds_auth._guardar_json("config_ia.json", cfg, modo=0o600)
    except Exception:
        pass
    return config()


# ── Registro de motores (sustituible sin tocar a los llamadores) ──

def _cargar_rapidocr():
    """Instancia de RapidOCR con los modelos que trae la rueda (sin descargar)."""
    from rapidocr_onnxruntime import RapidOCR
    return RapidOCR()


_MOTORES = {
    "rapidocr": _cargar_rapidocr,
}

_CACHE = {}                      # motor -> instancia ya cargada
_BLOQUEO = threading.Lock()      # protege _CACHE
_SEMAFOROS = {}                  # nº de simultáneos -> semáforo correspondiente
_ULTIMO_ERROR_MOTOR = None       # último fallo del motor (para diagnósticos)


def _semaforo(n):
    with _BLOQUEO:
        if n not in _SEMAFOROS:
            _SEMAFOROS[n] = threading.BoundedSemaphore(n)
        return _SEMAFOROS[n]


def motor_activo():
    """Instancia del motor, cargándola una sola vez (carga diferida + caché)."""
    nombre = config()["motor"]
    with _BLOQUEO:
        if nombre in _CACHE:
            return _CACHE[nombre]
    cargador = _MOTORES.get(nombre)
    if cargador is None:
        raise RuntimeError("motor de OCR desconocido: %s" % nombre)
    instancia = cargador()          # aquí se pagan los ~2-3 s de los modelos
    with _BLOQUEO:
        _CACHE[nombre] = instancia
    return instancia


def disponible():
    """(bool, detalle): ¿se puede usar el OCR local? No carga los modelos."""
    cfg = config()
    if not cfg["activo"]:
        return False, "desactivado en la configuración"
    try:
        import pypdfium2  # noqa: F401
    except Exception as e:
        return False, "falta pypdfium2 (pip install pypdfium2): %s" % e
    nombre = cfg["motor"]
    cargador = _MOTORES.get(nombre)
    if cargador is None:
        return False, ("motor «%s» desconocido (disponibles: %s)"
                       % (nombre, ", ".join(sorted(_MOTORES))))
    if nombre == "rapidocr":
        try:
            import onnxruntime  # noqa: F401
        except Exception as e:
            return False, "falta onnxruntime (pip install rapidocr-onnxruntime): %s" % e
    return True, "listo (motor %s, modelos incluidos en la rueda)" % nombre


def estado():
    """Estado para el panel de Administración y para los informes."""
    cfg = config()
    ok, detalle = disponible()
    return {
        "disponible": ok,
        "detalle": detalle,
        "activo": cfg["activo"],
        "motor": cfg["motor"],
        "motores_registrados": sorted(_MOTORES),
        "paginas_max": cfg["paginas_max"],
        "ppp": cfg["ppp"],
        "tiempo_max": cfg["tiempo_max"],
        "tamano_max_mb": cfg["tamano_max_mb"],
        "simultaneos": cfg["simultaneos"],
        "umbral_caracteres": UMBRAL_CARACTERES,
        "motor_en_cache": sorted(_CACHE),
        "ultimo_error_motor": _ULTIMO_ERROR_MOTOR,
    }


def resumen_para_informe():
    """Texto breve y honesto del estado de la integración."""
    cfg = config()
    ok, detalle = disponible()
    if not ok:
        return ("OCR local del servidor: %s. Los PDF escaneados se pueden "
                "reconocer en el navegador (OCR local de siempre)." % detalle)
    return ("OCR local del servidor: %s · límites %d páginas, %d ppp, %d s, "
            "%d MB · %d a la vez."
            % (detalle, cfg["paginas_max"], cfg["ppp"], cfg["tiempo_max"],
               cfg["tamano_max_mb"], cfg["simultaneos"]))


def _resultado_vacio(motivo=None, limite=None):
    return {
        "ok": False,
        "texto": "",
        "texto_por_pagina": {},
        "motor": None,
        "paginas_procesadas": 0,
        "paginas_sin_texto": 0,
        "duracion_s": 0.0,
        "errores": [],
        "limite": limite,
        "omitido": motivo,
    }


def reconocer_imagen(ruta):
    """OCR de un fichero de imagen suelto (PNG/JPG/TIFF…). Nunca lanza."""
    t0 = time.time()
    fuera = _resultado_vacio()
    cfg = config()
    if not cfg["activo"]:
        fuera["omitido"] = "desactivado en la configuración"
        return fuera
    ok, detalle = disponible()
    if not ok:
        fuera["omitido"] = detalle
        return fuera
    try:
        with _semaforo(cfg["simultaneos"]):
            from PIL import Image
            with Image.open(ruta) as im:
                im = im.convert("RGB")
                fuera["texto"] = _reconocer(im, cfg, t0 + cfg["tiempo_max"])
            fuera["motor"] = cfg["motor"]
            fuera["paginas_procesadas"] = 1
            fuera["ok"] = bool(fuera["texto"].strip())
            if not fuera["ok"]:
                fuera["paginas_sin_texto"] = 1
    except Exception as e:
        fuera["errores"].append("%s: %s" % (type(e).__name__, e))
    fuera["duracion_s"] = round(time.time() - t0, 2)
    return fuera


def reconocer_paginas(ruta, paginas):
    """Reconoce SOLO las páginas indicadas de un PDF. Nunca lanza.

    `paginas` es la lista de índices (base 0) sin capa de texto suficiente: así
    el OCR complementa a pypdf y nunca duplica el texto que ya existía.

    Devuelve el resultado estructurado con `texto_por_pagina` {índice: texto}.
    """
    t0 = time.time()
    fuera = _resultado_vacio()
    cfg = config()
    if not cfg["activo"]:
        fuera["omitido"] = "desactivado en la configuración"
        return fuera
    if not paginas:
        fuera["omitido"] = "no hay páginas pendientes de reconocer"
        return fuera
    ok, detalle = disponible()
    if not ok:
        fuera["omitido"] = detalle
        return fuera
    try:
        if os.path.getsize(ruta) > cfg["tamano_max_mb"] * 1024 * 1024:
            fuera["limite"] = "tamano"
            fuera["omitido"] = ("el PDF pesa más del límite de %d MB"
                                % cfg["tamano_max_mb"])
            return fuera
    except OSError as e:
        fuera["errores"].append("tamaño: %s" % e)
        return fuera

    pendientes = list(paginas)[:cfg["paginas_max"]]
    limite_paginas = len(paginas) > len(pendientes)
    # Plazo TOTAL del documento (v3.8.0): se comprueba ANTES y DESPUÉS de
    # cada página. Antes solo se comprobaba entre páginas, así que una sola
    # página lenta agotaba el tiempo sin que el bucle lo notase.
    plazo = t0 + cfg["tiempo_max"]
    try:
        # El semáforo se suelta al terminar: mientras se espera, el servidor
        # sigue atendiendo al resto de peticiones.
        with _semaforo(cfg["simultaneos"]):
            import pypdfium2 as pdfium
            doc = pdfium.PdfDocument(ruta)
            total = len(doc)
            motor = None
            for idx in pendientes:
                if idx < 0 or idx >= total:
                    continue
                if time.time() > plazo:
                    fuera["limite"] = "tiempo"
                    break
                pagina = doc[idx]
                try:
                    imagen = pagina.render(scale=cfg["ppp"] / 72).to_pil()
                except Exception as e:
                    # Una página que no se puede renderizar no debe tumbar el
                    # documento: se anota y se sigue con las demás.
                    fuera["errores"].append("página %d: %s" % (idx, e))
                    fuera["paginas_procesadas"] += 1
                    fuera["paginas_sin_texto"] += 1
                    continue
                texto = _reconocer(imagen, cfg, plazo)
                if motor is None:
                    motor = cfg["motor"]
                fuera["paginas_procesadas"] += 1
                if texto.strip():
                    fuera["texto_por_pagina"][idx] = texto.strip()
                else:
                    fuera["paginas_sin_texto"] += 1
                if time.time() > plazo:
                    # El plazo se agotó procesando esta página: se entrega lo que
                    # haya en lugar de seguir gastando tiempo de la petición.
                    fuera["limite"] = "tiempo"
                    break
            fuera["motor"] = motor or cfg["motor"]
            fuera["texto"] = "\n".join(
                fuera["texto_por_pagina"][i] for i in sorted(fuera["texto_por_pagina"]))
            fuera["ok"] = bool(fuera["texto"].strip())
            if limite_paginas and not fuera["limite"]:
                fuera["limite"] = "paginas"
    except Exception as e:
        fuera["errores"].append("%s: %s" % (type(e).__name__, e))
    fuera["duracion_s"] = round(time.time() - t0, 2)
    return fuera


def _merece_teselas(imagen, lado_max, cfg=None):
    """¿Merece la pena trocear? Solo si es bastante más grande que el techo:
    si no, reconocerla de una vez es más rápido y suficiente."""
    if not (cfg or {}).get("exhaustivo", True):
        return False
    try:
        from PIL import Image
        if isinstance(imagen, Image.Image):
            ancho, alto = imagen.size
        else:
            alto, ancho = imagen.shape[:2]
        return max(ancho, alto) > lado_max * 1.4
    except Exception:
        return False


def _reconocer_teselas(imagen, cfg, plazo=None):
    """Reconoce una imagen grande por teselas con solape y las une.

    Motivo: una foto de un cartel de 5712 px tiene títulos grandes Y letra
    pequeña. Reducirla a 2200 px lee los títulos pero pierde la letra pequeña;
    las teselas la leen a resolución completa.

    Dos protecciones:
      · el solape (15 %) cruza las teselas para no cortar líneas por la mitad;
      · el texto se deduplica: sin eso la zona solapada sale dos veces y el
        módulo de corrección vería palabras repetidas que no están en el
        original.
    Devuelve el texto ("" si no reconoce nada o se acaba el plazo).
    """
    SOLAPE = 0.15
    lado = cfg["lado_max_px"]
    ancho, alto = imagen.size
    paso = max(1, int(lado * (1 - SOLAPE)))
    vistos = set()
    resultado = []
    y = 0
    while y < alto:
        x = 0
        while x < ancho:
            if plazo is not None and time.time() > plazo:
                return "\n".join(resultado)
            x2 = min(x + lado, ancho)
            y2 = min(y + lado, alto)
            x = max(0, x2 - lado)
            tesela = imagen.crop((x, y, x2, y2))
            for linea in _reconocer(tesela, cfg, plazo).split("\n"):
                limpia = "".join(linea.split()).lower()
                if limpia and limpia not in vistos:
                    vistos.add(limpia)
                    resultado.append(linea)
            if x2 >= ancho:
                break
            x += paso
        if y + lado >= alto:
            break
        y += paso
    return "\n".join(resultado)


def _normalizar_imagen(imagen, lado_max):
    """Reduce la imagen para que su lado mayor no pase de `lado_max` px.

    Motivo: un PDF puede declarar una página con un MediaBox gigante (una
    foto convertida a PDF con el tamaño en PÍXELES en vez de en puntos).
    Renderizarla da imágenes de miles de píxeles y RapidOCR tarda MINUTOS en
    una sola página: la petición se pasaba del `--timeout 180` de Gunicorn y
    el usuario veía «error de carga» sin ninguna pista. Con el techo, el
    reconocimiento es a la vez más rápido y más uniforme.
    """
    try:
        from PIL import Image
    except ImportError:
        return imagen
    try:
        if isinstance(imagen, Image.Image):
            ancho, alto = imagen.size
            if max(ancho, alto) <= lado_max:
                return imagen
            escala = lado_max / float(max(ancho, alto))
            return imagen.resize((max(1, int(ancho * escala)),
                                  max(1, int(alto * escala))),
                                 Image.LANCZOS)
        import numpy as np
        if not isinstance(imagen, np.ndarray):
            return imagen
        alto, ancho = imagen.shape[:2]
        if max(ancho, alto) <= lado_max:
            return imagen
        escala = lado_max / float(max(ancho, alto))
        return np.asarray(Image.fromarray(imagen).resize(
            (max(1, int(ancho * escala)), max(1, int(alto * escala))),
            Image.LANCZOS))
    except Exception:
        return imagen              # mejor reconocer mal que no reconocer

def _unir_texto(base, extra):
    """Une dos reconocimientos de la misma imagen sin repetir líneas.

    La pasada única y las teselas leen lo mismo con distinto detalle: sin
    deduplicar, el módulo de corrección vería palabras repetidas que no están
    en el original.
    """
    vistos = set()
    salida = []
    for bloque in (base, extra):
        for linea in (bloque or "").split("\n"):
            limpia = "".join(linea.split()).lower()
            if limpia and limpia not in vistos:
                vistos.add(limpia)
                salida.append(linea)
    return "\n".join(salida)


def _reconocer(imagen, cfg, plazo=None):
    """Reconoce una imagen (PIL o array) y devuelve el texto ("" si no hay nada).

    Aísla el fallo del motor: una excepción aquí nunca sube a quien llama. El
    último error queda en `_ULTIMO_ERROR_MOTOR` para poder diagnosticarlo.

    v3.8.1 (orden corregido por un fallo real en producción, HTTP 504):
      1. pasada ÚNICA sobre la imagen reducida: ~20 s y siempre da texto;
      2. solo si la imagen es mucho más grande que el techo y QUEDA plazo, se
         reconocen teselas a resolución completa y se une el resultado.
    Antes las teselas sustituían a la pasada única: si el plazo se agotaba a
    mitad, el usuario se quedaba con MENOS texto que con la pasada rápida.
    """
    global _ULTIMO_ERROR_MOTOR
    try:
        if plazo is not None and time.time() > plazo:
            _ULTIMO_ERROR_MOTOR = ("plazo agotado antes de reconocer "
                                   "(límite de %.0f s)" % cfg["tiempo_max"])
            return ""
        import numpy as np

        def _motor(im):
            motor = motor_activo()
            if not isinstance(im, np.ndarray):
                im = np.asarray(im)
            resultado, _ = motor(im)
            _ULTIMO_ERROR_MOTOR = None
            if not resultado:
                return ""
            # Cada elemento es [caja, texto, confianza]; se toma el texto.
            return "\n".join(str(caja[1]) for caja in resultado
                             if len(caja) > 1 and caja[1])

        # 1) pasada única sobre la imagen reducida (siempre, aunque sea grande).
        texto = _motor(_normalizar_imagen(imagen, cfg["lado_max_px"]))
        if not texto.strip() or not _merece_teselas(imagen, cfg["lado_max_px"], cfg):
            return texto

        # 2) teselas a resolución completa, si queda plazo.
        if plazo is not None and time.time() >= plazo:
            return texto
        extra = _reconocer_teselas(imagen, cfg, plazo)
        if extra.strip():
            texto = _unir_texto(texto, extra)
        return texto
    except Exception as e:
        _ULTIMO_ERROR_MOTOR = "%s: %s" % (type(e).__name__, e)
        return ""


def texto_si_disponible(ruta, paginas=None):
    """Igual que `stirling.ocr_si_disponible`: texto o None, y NUNCA lanza.

    Es la vía que usa `app.py` cuando un PDF no tiene capa de texto. `paginas`
    permite reconocer solo las páginas que faltan (PDF mixto).
    """
    try:
        res = (reconocer_paginas(ruta, paginas) if paginas is not None
               else reconocer_pdf_completo(ruta))
        return res["texto"] if res.get("ok") and res.get("texto", "").strip() else None
    except Exception:
        return None


def reconocer_pdf_completo(ruta):
    """Reconoce el PDF entero (para las pruebas y para usos futuros).

    Devuelve el resultado estructurado; nunca lanza.
    """
    try:
        import pypdfium2 as pdfium
        total = len(pdfium.PdfDocument(ruta))
    except Exception as e:
        fuera = _resultado_vacio(motivo="no se pudo abrir el PDF: %s" % e)
        return fuera
    return reconocer_paginas(ruta, list(range(total)))
