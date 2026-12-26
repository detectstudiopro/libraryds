#!/usr/bin/env python3
"""Motor OCR orquestado (v3.9.0): preproceso, regiones, dos motores, fusión.

Arquitectura:
  1. Preproceso con OpenCV/Leptonica (enderezado, contraste) sobre copias:
     el original nunca se modifica.
  2. Segmentación en regiones por los cuadros del motor principal.
  3. Reconocimiento por región: RapidOCR + Tesseract (cuando esté) con
     contraste y voto por confianza.
  4. Reconstrucción del orden de lectura por coordenadas (columnas, bloques).
  5. Idioma por región (no global) con confianza.
  6. Formato de salida estructurado, con marcas de texto dudoso.
"""

import io
import json
import os
import re
import shutil
import subprocess
import unicodedata

# ── Configuración ──────────────────────────────────────────────────────────
TAM_LADO_MAX = 2400  # techo de píxeles por región para RapidOCR
TAM_MIN_REGION = 10  # alto mínimo; 24 dejaba texto pequeño en 0 regiones (forense)
SOLAPE_COLUMNAS = 0.35  # solape horizontal para detectar columnas
UMBRAL_IDIOMA = 0.62  # confianza mínima para fijar idioma de región


def _tesseract_bin():
    for ruta in (
        "/usr/local/bin/tesseract",
        "/opt/homebrew/bin/tesseract",
        "/usr/bin/tesseract",
    ):
        if os.path.isfile(ruta) and os.access(ruta, os.X_OK):
            return ruta
    return shutil.which("tesseract")


def tesseract_disponible():
    return _tesseract_bin() is not None


def tesseract_idiomas():
    binario = _tesseract_bin()
    if not binario:
        return []
    try:
        r = subprocess.run(
            [binario, "--list-langs"], capture_output=True, text=True, timeout=60
        )
        return [l.strip() for l in r.stdout.split("\n")[1:] if l.strip()]
    except Exception:
        return []


# ── 1. Preproceso (sobre copias, nunca sobre el original) ─────────────────
def _enderezar(imagen):
    """Corrige inclinación leve con Leptonica (divide and conquer)."""
    try:
        import cv2  # noqa

        return _enderezar_cv2(imagen)
    except ImportError:
        return _enderezar_pil(imagen)


def _enderezar_cv2(imagen):
    import cv2
    import numpy as np

    arr = cv2.cvtColor(np.array(imagen), cv2.COLOR_RGB2BGR)
    gris = cv2.cvtColor(arr, cv2.COLOR_BGR2GRAY)
    gris = cv2.threshold(gris, 0, 255, cv2.THRESH_BINARY_INV | cv2.THRESH_OTSU)[1]
    coords = cv2.findNonZero(gris)
    if coords is None:
        return imagen
    angulo = cv2.minAreaRect(coords)[-1]
    if angulo < -45:
        angulo = 90 + angulo
    if abs(angulo) < 0.15:
        return imagen
    (h, w) = arr.shape[:2]
    centro = (w // 2, h // 2)
    m = cv2.getRotationMatrix2D(centro, angulo, 1.0)
    rot = cv2.warpAffine(
        arr, m, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE
    )
    from PIL import Image

    return Image.fromarray(cv2.cvtColor(rot, cv2.COLOR_BGR2RGB))


def _enderezar_pil(imagen):
    return imagen


# ── 2. Segmentación por regiones ─────────────────────────────────────────
def _cuadros_motor(imagen):
    """Regiones de texto de la imagen.

    Estrategia mixta, sin depender de un único motor:
      1. Si RapidOCR está disponible, se usan sus cuadros (los más precisos).
      2. Si no, se usan los bloques de Tesseract (TSV): el propio motor dice
         dónde está cada palabra y con qué confianza, lo que es mucho más
         fiable que recortar por contornos de imagen.
    """
    cajas = _cuadros_rapidocr(imagen)
    if cajas:
        return cajas
    return _cuadros_tesseract(imagen)


def _cuadros_rapidocr(imagen):
    try:
        import numpy as np

        motor = __import__("ocr_local").motor_activo()
        escala = 1.0
        trabajo = imagen
        try:
            if max(imagen.size) < 1400:
                # Texto pequeño (20px): sin ampliar salía pegado (medido).
                escala = min(2.0, 2200 / float(max(imagen.size)))
                from PIL import Image as _PILImage
                trabajo = imagen.resize(
                    (int(imagen.size[0] * escala), int(imagen.size[1] * escala)),
                    _PILImage.LANCZOS)
        except Exception:
            escala, trabajo = 1.0, imagen
        res, _ = motor(np.asarray(trabajo))
        cajas = []
        for caja in res or []:
            if len(caja) < 3:
                continue
            pts, texto, conf = caja[0], str(caja[1]), float(caja[2] or 0)
            xs = [p[0] / escala for p in pts]
            ys = [p[1] / escala for p in pts]
            cajas.append(
                {
                    "x0": min(xs),
                    "y0": min(ys),
                    "x1": max(xs),
                    "y1": max(ys),
                    "texto": texto,
                    "conf": conf,
                    "pts": pts,
                }
            )
        return [
            c
            for c in cajas
            if (c["x1"] - c["x0"]) >= 12
            and (c["y1"] - c["y0"]) >= TAM_MIN_REGION
            and c.get("conf", 1) >= 0.30
        ]
    except Exception:
        return []


def _cuadros_tesseract(imagen, idioma="cat+spa+eng"):
    """Bloques de texto con coordenadas, vía Tesseract en modo TSV (`psm 3`).

    Tesseract analiza la imagen COMPLETA con disposición automática y devuelve
    cada palabra con su caja y su confianza. Agrupar esas palabras en bloques
    da regiones reales de texto, no recortes de gráficos.
    """
    binario = _tesseract_bin()
    if not binario:
        return []
    import csv
    import tempfile

    fd, tmp = tempfile.mkstemp(prefix="lds_tess_", suffix=".png")
    os.close(fd)
    try:
        rec = imagen
        esc = 1.0
        if max(rec.size) > 4000:
            # Tesseract no gana nada con imágenes enormes y tarda mucho más.
            escala = 4000 / float(max(rec.size))
            from PIL import Image as _P

            rec = rec.resize(
                (int(rec.size[0] * escala), int(rec.size[1] * escala)), _P.LANCZOS
            )
            esc = escala
        # El fichero temporal es ÚNICO por llamada: con una ruta fija, dos
        # procesos simultáneos (dos subidas a la vez) se pisan la imagen y el
        # motor acaba leyendo la del otro. El original nunca se toca.
        rec.save(tmp, dpi=(300, 300))
        # Sin text=True: la salida TSV puede traer bytes no UTF-8 y el
        # decodificado automático de Python falla. Se leen bytes y se
        # decodifican a mano.
        r = subprocess.run(
            [binario, tmp, "stdout", "-l", idioma, "--psm", "3", "tsv"],
            capture_output=True,
            timeout=1200,
        )
        crudo = r.stdout.decode("utf-8", "replace") if r.stdout else ""
        filas = list(csv.DictReader(io.StringIO(crudo), delimiter="\t"))
        palabras = []
        for f in filas:
            # El TSV trae cinco niveles (1 pagina, 2 bloque, 3 parrafo,
            # 4 linea, 5 palabra). Solo el nivel 5 trae texto real: los
            # niveles superiores salen con confianza inventada y texto vacío.
            if (f.get("level") or "").strip() != "5":
                continue
            word = (f.get("word_num") or "0").strip()
            if not word.lstrip("-").isdigit() or int(word) <= 0:
                continue
            try:
                conf = float(f.get("conf", -1))
            except (TypeError, ValueError):
                continue
            txt = (f.get("text") or "").strip()
            if conf < 0 or not txt:
                continue
            # Filas fantasma del TSV: cuando una palabra trae un salto de
            # línea dentro, la fila se parte y el trozo sobrante se parsea
            # como una palabra con coordenadas inventadas. Se reconocen porque
            # su texto conserva el tabulador o el salto de la fila original.
            # NO se descartan las palabras numéricas: «12,00», «2026» o los
            # códigos de sender son texto real que hay que conservar.
            if "\t" in txt or "\n" in txt:
                continue
            try:
                izquierda = float(f["left"])
                superior = float(f["top"])
                ancho = float(f["width"])
                alto = float(f["height"])
            except (KeyError, TypeError, ValueError):
                continue
            palabras.append(
                {
                    "x0": izquierda / esc,
                    "y0": superior / esc,
                    "x1": (izquierda + ancho) / esc,
                    "y1": (superior + alto) / esc,
                    "texto": txt,
                    "conf": round(conf / 100.0, 2),
                    "pts": None,
                    "origen": "tesseract",
                }
            )
        if not palabras:
            return []
        return _agrupar_en_bloques(palabras)
    finally:
        try:
            os.remove(tmp)
        except OSError:
            pass


def _agrupar_en_bloques(palabras):
    """Agrupa palabras sueltas en bloques coherentes: líneas y luego párrafos.

    Una linea con un hueco horizontal grande son dos columnas distintas: se
    parte para no fundir en una sola caja bloques que el documento separa.
    """
    # 1. líneas: palabras cuyo eje vertical se solapa
    lineas = []
    for p in sorted(palabras, key=lambda c: (c["y0"], c["x0"])):
        colocada = False
        for linea in lineas:
            if p["y0"] <= linea["y1"] + 5 and p["y1"] >= linea["y0"] - 5:
                linea["items"].append(p)
                linea["y0"] = min(linea["y0"], p["y0"])
                linea["y1"] = max(linea["y1"], p["y1"])
                colocada = True
                break
        if not colocada:
            lineas.append({"y0": p["y0"], "y1": p["y1"], "items": [p]})

    # 2. la linea se parte en trozos por huecos grandes (columnas)
    trozos = []
    for linea in lineas:
        items = sorted(linea["items"], key=lambda c: c["x0"])
        actual = [items[0]]
        for caja in items[1:]:
            if caja["x0"] - actual[-1]["x1"] > 90:
                trozos.append({"y0": linea["y0"], "y1": linea["y1"], "items": actual})
                actual = [caja]
            else:
                actual.append(caja)
        trozos.append({"y0": linea["y0"], "y1": linea["y1"], "items": actual})

    # 3. los trozos se unen en párrafos si son vecinos
    bloques = []
    for t in trozos:
        b = {
            "items": list(t["items"]),
            "y0": t["y0"],
            "y1": t["y1"],
            "x0": t["items"][0]["x0"],
            "x1": t["items"][-1]["x1"],
        }
        if bloques:
            prev = bloques[-1]
            cerca = (b["y0"] - prev["y1"]) < 50
            solapa = not (b["x0"] > prev["x1"] + 60 or b["x1"] < prev["x0"] - 60)
            if cerca and solapa:
                # solo se unen si el trozo nuevo empieza dentro del anterior
                # (columna continuada), no si es otra columna a la derecha
                if b["x0"] > prev["x1"] + 40:
                    bloques.append(b)
                    continue
                prev["items"].extend(b["items"])
                prev["y1"] = max(prev["y1"], b["y1"])
                prev["x0"] = min(prev["x0"], b["x0"])
                prev["x1"] = max(prev["x1"], b["x1"])
                continue
        bloques.append(b)

    salida = []
    for bl in bloques:
        items = sorted(bl["items"], key=lambda c: (round(c["y0"] / 10), c["x0"]))
        texto = " ".join(c["texto"] for c in items)
        if not texto.strip():
            continue
        conf = sum(c["conf"] for c in items) / max(1, len(items))
        xs = [c["x0"] for c in items]
        ys = [c["y0"] for c in items]
        x1s = [c["x1"] for c in items]
        y1s = [c["y1"] for c in items]
        if (max(x1s) - min(xs)) < 30 or (max(y1s) - min(ys)) < 10:
            continue
        salida.append(
            {
                "x0": min(xs),
                "y0": min(ys),
                "x1": max(x1s),
                "y1": max(y1s),
                "texto": texto,
                "conf": round(conf, 2),
                "pts": None,
                "origen": "tesseract",
            }
        )
    return salida


# ── 3. Idioma por región ──────────────────────────────────────────────────
_PESOS = {
    "es": {"el", "la", "los", "las", "un", "una", "que", "de", "del", "al",
           "para", "con", "por", "está", "también", "muy", "pero", "como",
           "cuando", "donde", "hasta", "desde", "sobre", "entre", "después",
           "antes", "porque", "aunque", "siempre", "nunca", "y", "su", "sus"},
    "ca": {"el", "la", "els", "les", "un", "una", "que", "de", "del", "al",
           "amb", "per", "més", "tot", "tota", "però", "com", "quan", "on",
           "fins", "des", "sobre", "entre", "després", "abans", "perquè",
           "encara", "sempre", "mai", "aquest", "aquesta", "aquell", "seva",
           "seu", "seus", "nostre", "vostre", "també", "molt", "poc", "ja",
           "hi", "ho", "i", "sense", "cap", "secció", "territori"},
    "en": {"the", "of", "and", "to", "in", "is", "for", "with", "that", "this"},
    "fr": {"le", "la", "de", "et", "les", "des", "une", "dans", "pour",
           "avec", "sur", "tout", "son", "sa", "ses", "est", "qui", "que"},
}


def _idioma_region(texto):
    """Idioma probable de un fragmento corto, por palabras funcionales."""
    bajo = texto.lower()
    palabras = [p for p in re.findall(r"[a-zà-ÿ]+", bajo) if len(p) > 1 or p in ("i", "y", "a", "e")]
    if not palabras:
        return "desconocido", 0.0
    puntos = {}
    total = 0
    for idioma, claves in _PESOS.items():
        n = sum(1 for p in palabras if p in claves)
        puntos[idioma] = n
        total += n
    # Señales ortográficas casi inequívocas ca/es.
    if "ñ" in bajo or "¿" in texto or "¡" in texto:
        puntos["es"] += 3; total += 3
    if "ç" in bajo or "l·l" in bajo or "·l" in bajo or "à" in bajo or "è" in bajo or "ò" in bajo:
        puntos["ca"] += 3; total += 3
    if not total:
        return "desconocido", 0.0
    mejor = max(puntos, key=puntos.get)
    return mejor, round(puntos[mejor] / total, 2)


# ── 4. Reconstrucción espacial (columnas y orden de lectura) ──────────────
def _columnas(cajas):
    """Grupos en orden de lectura: canal vertical ancho = columnas.

    Forense: el algoritmo anterior partía facturas/tablas en regiones y
    desordenaba columnas. Un canal >120px sin cajas que lo crucen, con
    >=2 cajas a cada lado y solape vertical, separa columnas de verdad;
    si no, todo es un grupo y manda el orden por filas (_lineas)."""
    if not cajas:
        return []
    mejor = None
    cortes = sorted({round(c["x0"]) for c in cajas} | {round(c["x1"]) for c in cajas})
    for corte in cortes:
        izq = [c for c in cajas if c["x1"] <= corte]
        der = [c for c in cajas if c["x0"] >= corte]
        if len(izq) < 2 or len(der) < 2 or len(izq) + len(der) != len(cajas):
            continue
        hueco = min(c["x0"] for c in der) - max(c["x1"] for c in izq)
        solape_y = (min(max(c["y1"] for c in izq), max(c["y1"] for c in der))
                    - max(min(c["y0"] for c in izq), min(c["y0"] for c in der)))
        if hueco > 120 and solape_y > 40 and (mejor is None or hueco > mejor[0]):
            mejor = (hueco, izq, der)
    if mejor:
        return _columnas(mejor[1]) + _columnas(mejor[2])
    # Bloques separados por un hueco vertical grande (multilingüe, secciones):
    # sin esto todo el documento era una región con un solo idioma.
    ordenadas = sorted(cajas, key=lambda c: (c["y0"], c["x0"]))
    altos = sorted(c["y1"] - c["y0"] for c in cajas)
    mediana = altos[len(altos) // 2] if altos else 20
    umbral = max(90.0, 2.2 * mediana)
    mejor_corte = None
    for i in range(len(ordenadas) - 1):
        arriba = ordenadas[:i + 1]; abajo = ordenadas[i + 1:]
        hueco = min(c["y0"] for c in abajo) - max(c["y1"] for c in arriba)
        if hueco > umbral and (mejor_corte is None or hueco > mejor_corte[0]):
            mejor_corte = (hueco, arriba, abajo)
    if mejor_corte:
        return _columnas(mejor_corte[1]) + _columnas(mejor_corte[2])
    return [list(cajas)]

def _lineas(columna):
    """Ordena una columna en líneas y devuelve texto con posición y confianza.

    Se conserva la marca de «dudoso» de cada caja: sin ella, un bloque lleno de
    manchas gráficas saldría en la transcripción como si fuera texto bueno y el
    informe de cobertura no podría avisar.
    """
    # Filas por solape vertical real (round(y/12) mezclaba líneas vecinas).
    filas = []
    for caja in sorted(columna, key=lambda c: (c["y0"], c["x0"])):
        for fila in filas:
            y0 = min(c["y0"] for c in fila); y1 = max(c["y1"] for c in fila)
            solape = min(y1, caja["y1"]) - max(y0, caja["y0"])
            if solape > 0.45 * min(y1 - y0, caja["y1"] - caja["y0"]):
                fila.append(caja); break
        else:
            filas.append([caja])
    filas.sort(key=lambda f: min(c["y0"] for c in f))
    items = [c for fila in filas for c in sorted(fila, key=lambda c: c["x0"])]
    salida = []
    for c in items:
        salida.append(
            {
                "texto": c.get("texto", ""),
                "conf": c.get("conf", 0),
                "x": round(c["x0"]),
                "y": round(c["y0"]),
                "ancho": round(c["x1"] - c["x0"]),
                "alto": round(c["y1"] - c["y0"]),
                "dudoso": bool(c.get("dudoso")),
                "motor": c.get("motor", c.get("origen", "rapidocr")),
            }
        )
    return salida


# ── 5. Contraste entre motores ────────────────────────────────────────────
def _similitud(a, b):
    """Similitud 0..1 entre dos textos (Jaccard sobre palabras)."""
    pa = set(re.findall(r"[a-zà-ÿ0-9]+", a.lower()))
    pb = set(re.findall(r"[a-zà-ÿ0-9]+", b.lower()))
    if not pa or not pb:
        return 0.0
    return len(pa & pb) / float(len(pa | pb))


def _normalizar(t):
    return re.sub(r"\s+", "", (t or "").lower())


def tesseract_region(imagen, caja, idioma="cat+spa+eng"):
    """Reconoce una región concreta con Tesseract (recortada, sin tocar el original)."""
    binario = _tesseract_bin()
    if not binario:
        return None
    import tempfile

    fd, tmp = tempfile.mkstemp(prefix="lds_tessr_", suffix=".png")
    os.close(fd)
    try:
        x0, y0, x1, y1 = caja["x0"], caja["y0"], caja["x1"], caja["y1"]
        if x1 - x0 < 8 or y1 - y0 < 8:
            return None
        recorte = imagen.crop((int(x0) - 4, int(y0) - 4, int(x1) + 4, int(y1) + 4))
        recorte.save(tmp, dpi=(300, 300))
        r = subprocess.run(
            [binario, tmp, "stdout", "-l", idioma, "--psm", "7"],
            capture_output=True,
            timeout=90,
        )
        texto = r.stdout.decode("utf-8", "replace").strip()
        return _limpiar(texto) if texto else None
    except Exception:
        return None
    finally:
        try:
            os.remove(tmp)
        except OSError:
            pass


def _limpiar(t):
    t = re.sub(r"[ \t]+", " ", t)
    t = re.sub(r"\n{2,}", "\n", t)
    return t.strip()


# ── 6b. Corrección post-OCR y segunda pasada (v4.5.1) ─────────────────────
# Prueba real 26/12/2026 (foto gótica): 54 % de palabras exactas, confusiones
# sistemáticas v→b, c→t/r, acentos perdidos y líneas enteras sin detectar.
# Mejora a coste 0 €, sin cargar la VPS:
#   1. Segunda pasada sobre copia en gris con autocontraste y ampliación:
#      recupera líneas que la primera pasada no detecta y da una lectura
#      alternativa por línea; se fusiona por posición quedándose con la
#      línea de mejor calidad léxica.
#   2. Corrección catalana/castellana con los léxicos que ya trae la app
#      (datos/ca_lexico.txt.gz, es_lexico.txt.gz): solo se toca una palabra
#      si no está en el léxico (o es rarísima) y existe una candidata clara
#      alcanzable por confusiones típicas de OCR (b/v, t/c, r/c, f/i, j/i…)
#      o una edición simple. Nunca se inventa texto: sin candidata clara,
#      la palabra queda tal cual. También sirve para letra a mano, donde
#      las confusiones son parecidas; si la confianza sigue baja, el OCR
#      profundo con visión (/ocr/profundo) es la vía recomendada.
_LEXICO_OCR = None
_CONFUSIONES_OCR = {
    "b": "v", "v": "b", "t": "c", "r": "cp", "f": "is", "j": "i",
    "i": "jlf", "l": "i", "o": "a", "a": "o", "e": "c", "c": "etr",
    "s": "f", "g": "q", "q": "g", "u": "n", "n": "u", "d": "b",
    "p": "r", "y": "v", "6": "o", "8": "s", "3": "i", "0": "o",
}


def _sin_acentos(t):
    return "".join(c for c in unicodedata.normalize("NFKD", t)
                   if not unicodedata.combining(c))


def _lexico_ocr():
    """(léxico {palabra: zipf}, índice sin acentos -> forma con acentos)."""
    global _LEXICO_OCR
    if _LEXICO_OCR is not None:
        return _LEXICO_OCR
    import gzip

    lex = {}
    base = os.path.join(os.path.dirname(os.path.abspath(__file__)), "datos")
    for idioma in ("es", "ca"):
        try:
            with gzip.open(os.path.join(base, "%s_lexico.txt.gz" % idioma),
                           "rt", encoding="utf-8") as f:
                for linea in f:
                    palabra, _, zipf = linea.partition("\t")
                    palabra = palabra.strip()
                    if not palabra:
                        continue
                    try:
                        z = float(zipf)
                    except ValueError:
                        z = 0.0
                    if idioma == "ca":
                        z += 0.7  # la app és ca/es; ante dubte, català
                    if z > lex.get(palabra, 0.0):
                        lex[palabra] = z
        except Exception:
            continue
    indice = {}
    for palabra, z in lex.items():
        clave = _sin_acentos(palabra).replace("·", ".")
        if clave not in indice or z > lex[indice[clave]]:
            indice[clave] = palabra
    _LEXICO_OCR = (lex, indice)
    return _LEXICO_OCR


def _candidatas_ocr(base):
    """Formas del léxico alcanzables desde `base` por confusiones OCR.

    Devuelve {candidata: coste}. Coste 1 = una confusión típica;
    1.5 = inserción/borrado/transposición; 2 = dos confusiones.
    """
    lex, indice = _lexico_ocr()
    if not lex:
        return {}
    variantes = {base: 0.0}
    for i, ch in enumerate(base):
        for r in _CONFUSIONES_OCR.get(ch, ""):
            variantes.setdefault(base[:i] + r + base[i + 1:], 1.0)
    # Ediciones simples (letra comida o de más: «aceptar»→«acceptar»).
    for i in range(len(base) + 1):
        for r in "aeioustcrnl·":
            variantes.setdefault(base[:i] + r + base[i:], 1.5)
    for i in range(len(base)):
        variantes.setdefault(base[:i] + base[i + 1:], 1.5)
        if i + 1 < len(base):
            variantes.setdefault(base[:i] + base[i + 1] + base[i] + base[i + 2:], 1.5)
    # Dos confusiones solo sobre las variantes de coste 1 (bint→vinc).
    for v, coste in list(variantes.items()):
        if coste != 1.0:
            continue
        for i, ch in enumerate(v):
            for r in _CONFUSIONES_OCR.get(ch, ""):
                variantes.setdefault(v[:i] + r + v[i + 1:], 2.0)
    fuera = {}
    for v, coste in variantes.items():
        if v in lex:
            fuera[v] = min(fuera.get(v, 9.0), coste)
        forma = indice.get(v.replace("·", "."))
        if forma:
            fuera[forma] = min(fuera.get(forma, 9.0), coste)
    return fuera


def _corregir_palabra_ocr(palabra, agresivo=False):
    lex, indice = _lexico_ocr()
    if not lex:
        return palabra
    minuscula = palabra.lower()
    # Palabra corriente del léxico: no se toca. En modo agresivo (línea
    # con confianza baja: gótica o letra a mano) sí se puede corregir una
    # palabra rara si la candidata es mucho más probable («bas»→«vas»).
    if lex.get(minuscula, 0.0) >= 2.0 and not agresivo:
        return palabra
    base = _sin_acentos(minuscula)
    # Solo acentos perdidos («concepcio»→«concepció», «illusio»→«il·lusió»).
    forma = indice.get(base) or indice.get(base.replace(".", "·"))
    candidatas = _candidatas_ocr(base)
    if forma:
        candidatas[forma] = min(candidatas.get(forma, 9.0), 0.5)
    if not candidatas:
        return palabra
    mejor = max(candidatas, key=lambda k: lex.get(k, 0.0) - candidatas[k] * 1.8)
    nota = lex.get(mejor, 0.0) - candidatas[mejor] * 1.8
    # Sin candidata clara no se inventa; y nunca se empeora una palabra
    # que ya estaba en el léxico aunque fuera rara.
    if nota < 1.2:
        return palabra
    if lex.get(minuscula, 0.0) >= nota:
        return palabra
    if agresivo and lex.get(minuscula, 0.0) >= 4.5:
        return palabra
    if agresivo and lex.get(minuscula, 0.0) >= 2.0 and nota < lex[minuscula] + 0.8:
        return palabra
    if len(minuscula) <= 2 and candidatas[mejor] > 1.0:
        return palabra
    if palabra[:1].isupper():
        mejor = mejor.capitalize()
    if palabra.isupper() and len(palabra) > 2:
        mejor = mejor.upper()
    return mejor


def corregir_texto_ocr(texto, agresivo=False):
    """Corrección post-OCR palabra a palabra (conserva puntuación)."""
    if not texto:
        return texto
    return re.sub(r"[A-Za-zÀ-ÿ·']+",
                  lambda m: _corregir_palabra_ocr(m.group(0), agresivo), texto)


def _calidad_lexica(texto):
    """Fracción de palabras que existen en el léxico (0..1)."""
    lex, indice = _lexico_ocr()
    palabras = re.findall(r"[a-zà-ÿ·']+", (texto or "").lower())
    if not palabras or not lex:
        return 0.0
    buenas = sum(1 for w in palabras
                 if w in lex or _sin_acentos(w).replace("·", ".") in indice)
    return buenas / len(palabras)


def _segunda_pasada(imagen, cajas):
    """Segunda lectura (gris+autocontraste+ampliación) fusionada por línea.

    Recupera líneas no detectadas en la primera pasada y sustituye una
    línea solo si la alternativa tiene mejor calidad léxica. Si algo
    falla, devuelve las cajas originales: nunca empeora el resultado.
    """
    try:
        from PIL import Image, ImageFilter, ImageOps

        gris = ImageOps.autocontrast(ImageOps.grayscale(imagen)).convert("RGB")
        escala = min(2.0, 2400 / float(max(gris.size))) if max(gris.size) else 1.0
        if escala > 1.05:
            gris = gris.resize((int(gris.size[0] * escala),
                                int(gris.size[1] * escala)), Image.LANCZOS)
            gris = gris.filter(ImageFilter.UnsharpMask(2, 180, 3))
        nuevas = _cuadros_rapidocr(gris)
        if not nuevas:
            return cajas
        for c in nuevas:  # coordenadas de vuelta a la imagen original
            for k in ("x0", "x1"):
                c[k] = c[k] / escala
            for k in ("y0", "y1"):
                c[k] = c[k] / escala
            c["origen"] = "rapidocr-2a"
        alto = max(1.0, float(imagen.size[1]))
        for nueva in nuevas:
            yc = (nueva["y0"] + nueva["y1"]) / 2.0
            pareja = None
            for c in cajas:
                if abs((c["y0"] + c["y1"]) / 2.0 - yc) < 0.012 * alto:
                    pareja = c
                    break
            if pareja is None:
                # Línea que la primera pasada no vio: se recupera si tiene
                # algo de sentido léxico (no ruido del fondo).
                if _calidad_lexica(corregir_texto_ocr(nueva.get("texto", ""))) >= 0.4:
                    cajas.append(nueva)
            elif (_calidad_lexica(corregir_texto_ocr(nueva.get("texto", "")))
                  > _calidad_lexica(corregir_texto_ocr(pareja.get("texto", "")))):
                pareja["texto"] = nueva["texto"]
                pareja["conf"] = max(pareja.get("conf", 0), nueva.get("conf", 0))
                pareja["origen"] = "rapidocr-2a"
        cajas.sort(key=lambda c: (c["y0"], c["x0"]))
        return cajas
    except Exception:
        return cajas


def contrastar(imagen, cajas, idioma="cat+spa+eng", max_regiones=60):
    """Contraste y ampliación: segundas lecturas solo donde hacen falta.

    Reglas:
      - Las regiones que ya traen texto del motor principal NO se releen: su
        texto es bueno y releerlo cuesta minutos.
      - Las regiones sin texto se marcan como dudosas (nunca se inventa).
      - Se limita el número de segundas lecturas para no convertir un cartel
        grande en un proceso de diez minutos.
    """
    dudosas = [c for c in cajas if not c.get("texto", "").strip()
               or c.get("conf", 1) < 0.55]
    leidas = 0
    for caja in dudosas[:max_regiones]:
        # Segunda lectura REAL si Tesseract está; si no, se marca dudosa.
        texto_t = None
        if tesseract_disponible():
            texto_t = tesseract_region(imagen, caja, idioma)
        if texto_t and texto_t.strip():
            if caja.get("texto", "").strip() and _similitud(caja["texto"], texto_t) < 0.35:
                caja["texto_alternativo"] = texto_t
                caja["dudoso"] = True
            else:
                caja["texto"] = texto_t
                caja["motor"] = "tesseract"
                leidas += 1
        elif not caja.get("texto", "").strip():
            caja["texto"] = "[texto dudoso: región sin leer]"
            caja["dudoso"] = True
            caja["motor"] = "ninguno"
    # marcado de confianza para el informe de cobertura
    for caja in cajas:
        if "motor" not in caja:
            caja["motor"] = caja.get("origen", "rapidocr")
        if not caja.get("dudoso") and caja.get("conf", 0) < 0.5:
            caja["dudoso"] = True
    return cajas


# ── 7. Capa de IA multimodal (NVIDIA) ─────────────────────────────────────
# v3.18.1: el modelo ya NO está fijo aquí: lo decide el catálogo de
# `backend/modelos_ia.py` (selección del administrador, catálogo verificado
# contra /v1/models). Se conserva el nombre para compatibilidad.
def _modelo_vision():
    try:
        import modelos_ia

        return modelos_ia.modelo_vision()
    except Exception:
        return "stepfun-ai/step-5-preview"


NVIDIA_MODELO = _modelo_vision()
NVIDIA_ENDPOINT = "https://integrate.api.nvidia.com/v1/chat/completions"
NVIDIA_LLAVE_SERVICIO = "ia_nvidia"
# Step 5 Preview es un modelo de RAZONAMIENTO: si el presupuesto se agota
# razonando, devuelve content vacío (medido: 15.663 tokens de razonamiento y 0
# de salida). Hace falta presupuesto amplio para que llegue a transcribir.
NVIDIA_MAX_TOKENS = 24576
# Límites de envío medidos contra el endpoint:
#   · lado máximo 2600 px (por encima rechaza la imagen);
#   · peso máximo ~1,3 MB en base64 (por encima, el proxy devuelve 504);
#   · por debajo de 2000 px de lado funcionó siempre (medido en cartel).
NVIDIA_LADO_MAX = 2000
NVIDIA_PESO_MAX = 1_300_000
NVIDIA_FRANJAS = 6  # división de una región ancha en franjas horizontales
NVIDIA_REINTENTOS = 2  # segundo intento más estrecho si el primero falla

# Tope TOTAL del análisis pictórico: con más de 150 s de espera el usuario
# veía una pantalla quieta y decía «no hace nada» (medido con la foto de
# ejemplo). Cada motor tiene su plazo y el total no pasa de aquí.
# v3.26.5 · el gateway de OuiHeberg corta la petición a los 90 s (medido:
# HTTP 504 a los 90,5 s). PRESUPUESTO_VISION es el límite ABSOLUTO de la
# función: antes de empezar cada intento se comprueba que `transcurrido +
# plazo del intento` cabe dentro de él, de modo que NINGÚN intento puede
# arrancar si no va a terminar antes del corte. El usuario siempre recibe
# el motivo real en vez de un 504.
PRESUPUESTO_VISION = 85
# 75 s por intento (medido dic 2026: el modelo step-5 razona y tarda ~57 s
# cuando responde bien; con 50 s se cortaban respuestas válidas). La regla
# `transcurrido + plazo ≤ PRESUPUESTO_VISION` garantiza que el intento
# termina antes del corte del gateway a los 90 s pase lo que pase.
_PLAZO_INTENTO_VISION = 75
# Runcomputer (v3.26.6, 0 $): medido 5-10 s por imagen. Plazo propio y CORTO:
# NVIDIA se cuelga con frecuencia y con 75 s de intento se comía todo el
# presupuesto, así que el respaldo gratuito no llegaba a intentarse nunca.
_PLAZO_RC_VISION = 45

_PROMPT_BASE = (
    "Transcribe EXACTAMENTE el texto visible de esta imagen, en su idioma "
    "original, sin corregir, sin traducir, sin resumir y sin añadir nada que no "
    "aparezca. Conserva los saltos de línea y el orden de lectura. Devuelve "
    "solo la transcripción, sin comentarios."
)

_nvidia_cache = {"clave": None}


def _llave_nvidia():
    """Clave de NVIDIA, resuelta donde la aplicación se esté ejecutando.

    v3.20.4: antes solo se leía el Llavero de macOS (`security`), que **no
    existe en el servidor** (OuiHeberg, Linux): medido, `nvidia_disponible()`
    devolvía False en producción y toda la capa de visión (OCR profundo y
    análisis pictórico) quedaba muda sin ningún mensaje de error. Ahora se pide
    primero a `clave_nvidia` (variable de entorno o fichero privado
    `<datos>/secrets/lds_nvidia_key`), que funciona en los dos sistemas, y el
    Llavero queda como reserva del Mac de desarrollo.
    """
    if _nvidia_cache["clave"]:
        return _nvidia_cache["clave"]
    try:
        import clave_nvidia

        clave = clave_nvidia.clave_nvidia()
        if clave:
            _nvidia_cache["clave"] = clave
            return clave
    except Exception:
        pass
    try:
        import subprocess as sp

        clave = sp.run(
            [
                "security",
                "find-generic-password",
                "-s",
                NVIDIA_LLAVE_SERVICIO,
                "-a",
                NVIDIA_LLAVE_SERVICIO,
                "-w",
            ],
            capture_output=True,
            text=True,
        ).stdout.strip()
        if clave:
            _nvidia_cache["clave"] = clave
    except Exception:
        pass
    return _nvidia_cache["clave"]


def nvidia_disponible():
    """¿Hay clave de NVIDIA utilizable? (nunca se muestra ni se guarda)."""
    return bool(_llave_nvidia())


def _nvidia_llamar(b64, pista="", lado_max=NVIDIA_LADO_MAX, prompt=None, timeout=900):
    """Una llamada al endpoint. Devuelve (texto, segundos) o (None, motivo).

    `prompt` sustituye por completo a la transcripción (`_PROMPT_BASE`): lo usa
    el análisis pictórico, que no transcribe sino que describe.
    """
    import json
    import time
    import urllib.error
    import urllib.request

    prompt = prompt if prompt else (_PROMPT_BASE + ((" " + pista) if pista else ""))
    cuerpo = {
        "model": _modelo_vision(),
        "max_tokens": NVIDIA_MAX_TOKENS,
        "temperature": 0.1,
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {
                        "type": "image_url",
                        "image_url": {"url": "data:image/png;base64," + b64},
                    },
                ],
            }
        ],
    }
    req = urllib.request.Request(
        NVIDIA_ENDPOINT,
        data=json.dumps(cuerpo).encode(),
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Authorization": "Bearer " + (_llave_nvidia() or ""),
        },
    )
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            d = json.loads(r.read().decode())
        m = d["choices"][0]["message"]
        txt = (m.get("content") or "").strip()
        return (txt or None), round(time.time() - t0, 1)
    except urllib.error.HTTPError as e:
        try:
            detalle = e.read().decode()[:150]
        except Exception:
            detalle = ""
        return None, "HTTP %s: %s" % (e.code, detalle)
    except Exception as e:
        return None, str(e)[:150]


def _nvidia_imagen(trozo, lado_max=NVIDIA_LADO_MAX):
    """Escala y codifica un trozo de imagen; devuelve (b64, peso_bytes)."""
    import base64
    import io

    rec = trozo
    if max(rec.size) > lado_max:
        escala = lado_max / float(max(rec.size))
        rec = rec.resize(
            (int(rec.size[0] * escala), int(rec.size[1] * escala)), _LANCZOS
        )
    buf = io.BytesIO()
    rec.convert("RGB").save(buf, format="PNG", optimize=True)
    datos = buf.getvalue()
    return base64.b64encode(datos).decode(), len(datos)


try:
    from PIL import Image as _PILImagen

    _LANCZOS = _PILImagen.LANCZOS
except Exception:  # pragma: no cover
    _LANCZOS = 1


def _motor_vision():
    """Motor de visión elegido por el administrador (v3.18.1).

    'nvidia' (por omición, el de siempre) o 'ahm7x' (VisionChat, heredado de
    DetectStudio, gratis y sin clave pero sin endpoint de límites conocido:
    por eso no es el predeterminado).
    """
    try:
        import auth as lds_auth

        cfg = lds_auth._leer_json("config_ia.json", {}) or {}
        if cfg.get("ocr_profundo_motor") == "ahm7x" and cfg.get("ahm7x_activo"):
            return "ahm7x"
    except Exception:
        pass
    return "nvidia"


PROMPT_TRANSCRIPCION = (
    "Transcriu literalment tot el text de la imatge, línia a línia, "
    "respectant l'idioma original (pot ser manuscrit o lletra decorativa). "
    "Només la transcripció, sense inventar res: si una paraula no es "
    "llegeix, posa [il·legible]."
)


def _visionchat_transcribir(imagen, pista=""):
    """v4.5.2 · VisionChat (AHM7x, gratuït, sense clau) com a reserva.

    Mesurat 26/12/2026 amb manuscrita real («Vacances», dates): NVIDIA
    responia HTTP 403 (autorització) i l'OCR local només llegia «Del Del»;
    VisionChat va transcriure les 7 línies exactes en ~73 s. Per això el
    profund ja no depèn d'un sol motor: si el configurat falla, es prova
    aquest abans de rendir-se. Cost 0 €, sense secrets nous.
    """
    import time as _t

    import servicios_externos as _serv

    b64, _peso = _nvidia_imagen(imagen)
    t0 = _t.time()
    txt = _serv.ahm7x_vision(b64, prompt=pista or PROMPT_TRANSCRIPCION)
    if txt:
        return txt, round(_t.time() - t0, 1)
    return None, "VisionChat no devolvió texto"


def ia_transcribir(imagen, pista="", callback=None):
    """Transcribe una región con el motor de visión configurado.

    La región se adapta al endpoint, sin tocar el original:
      · Si entra de una vez (lado y peso dentro de límites), se envía entera.
      · Si es ancha o pesada, se divide en franjas horizontales solapadas y se
        transcribe cada una; el resultado se une conservando el orden.
      · Si una franja falla (504 del proxy, timeout), se reintenta más estrecha.

    `callback(franja, total, texto)` permite informar del progreso real.
    Devuelve (texto, segundos) o (None, motivo).
    """
    motor = _motor_vision()
    if motor == "ahm7x":
        txt, dur = _visionchat_transcribir(imagen, pista)
        if txt and callback:
            callback(1, 1, txt)
        return txt, dur

    if not nvidia_disponible():
        return _visionchat_transcribir(imagen, pista)

    b64, peso = _nvidia_imagen(imagen)
    if peso <= NVIDIA_PESO_MAX:
        txt, dur = _nvidia_llamar(b64, pista)
        if txt:
            if callback:
                callback(1, 1, txt)
            return txt, dur
        # v4.5.2: NVIDIA pot fallar (403 mesurat) — reserva gratuïta abans
        # de rendir-se, sobretot amb manuscrita.
        txt_vc, dur_vc = _visionchat_transcribir(imagen, pista)
        if txt_vc:
            if callback:
                callback(1, 1, txt_vc)
            return txt_vc, dur_vc
        return None, "%s · %s" % (dur or "sin respuesta", dur_vc)

    # Región demasiado grande: franjas horizontales solapadas
    ancho, alto = imagen.size
    textos = []
    t_total = 0.0
    trozos = []
    for i in range(NVIDIA_FRANJAS):
        porcion = alto // NVIDIA_FRANJAS + 40
        y0 = max(0, i * porcion - 20)
        y1 = min(alto, (i + 1) * porcion)
        if y1 - y0 < 40:
            continue
        trozos.append(imagen.crop((0, y0, ancho, y1)))

    for i, trozo in enumerate(trozos):
        lado = NVIDIA_LADO_MAX
        texto = None
        motivo = ""
        for intento in range(1, NVIDIA_REINTENTOS + 1):
            b64, peso = _nvidia_imagen(trozo, lado_max=lado)
            txt, dur = _nvidia_llamar(b64, pista)
            t_total += dur if isinstance(dur, float) else 0.0
            if txt:
                texto = txt
                break
            motivo = dur or "sin respuesta"
            lado = int(lado * 0.75)  # reintento más estrecho
        if texto:
            textos.append(texto)
            if callback:
                callback(i + 1, len(trozos), texto)
        else:
            textos.append(
                "[texto dudoso: franja %d sin transcripción (%s)]" % (i + 1, motivo)
            )
    return "\n".join(textos), round(t_total, 1)


# ── 7b. Análisis pictórico (describir la imagen, no transcribirla) ──────────
# v3.20.4: «Análisis de imagen» del panel Consultes IA terminaba en OCR
# puro. Con una fotografía sin texto, la respuesta era «no se reconoció
# texto», que no es un análisis. Esta función describe la imagen con el motor
# de visión configurado y con la instrucción del usuario (o una por omisión).
def _b64_para_vision(imagen, lado_max=NVIDIA_LADO_MAX):
    """(b64, peso) de la imagen ya escalada a los límites del endpoint."""
    import base64
    import io

    rec = imagen
    if max(rec.size) > lado_max:
        escala = lado_max / float(max(rec.size))
        rec = rec.resize(
            (int(rec.size[0] * escala), int(rec.size[1] * escala)), _LANCZOS
        )
    buf = io.BytesIO()
    rec.convert("RGB").save(buf, format="PNG", optimize=True)
    datos = buf.getvalue()
    if len(datos) <= NVIDIA_PESO_MAX:
        return base64.b64encode(datos).decode(), len(datos)
    # Demasiado pesada: JPEG calidad decreciente hasta entrar (nunca se
    # modifica el original, solo la copia que se envía).
    for calidad in (75, 50, 30):
        buf = io.BytesIO()
        rec.convert("RGB").save(buf, format="JPEG", quality=calidad, optimize=True)
        datos = buf.getvalue()
        if len(datos) <= NVIDIA_PESO_MAX:
            return base64.b64encode(datos).decode(), len(datos)
    return base64.b64encode(datos).decode(), len(datos)


def _runcomputer_vision(b64, prompt, timeout=60):
    """v3.26.6 · Visión con Runcomputer (DeepSeek V4.1 Flash 1017, GRATUITO).

    Devuelve (texto, segundos) o (None, motivo). Respaldo cuando NVIDIA no
    está disponible o no responde; coste 0.
    """
    import json
    import time
    import urllib.error
    import urllib.request

    try:
        import cadena_ia as _cadena

        clave = _cadena._clave_runcomputer()
        url = _cadena._url_runcomputer()
        modelo = _cadena._modelo_runcomputer()
    except Exception as e:  # noqa: BLE001
        return None, "config: %s" % str(e)[:60]
    if not clave:
        return None, "sin clave"
    cuerpo = {
        "model": modelo,
        "max_tokens": 1200,
        "temperature": 0.1,
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {
                        "type": "image_url",
                        "image_url": {"url": "data:image/png;base64," + b64},
                    },
                ],
            }
        ],
    }
    req = urllib.request.Request(
        url + "/chat/completions",
        data=json.dumps(cuerpo).encode(),
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Authorization": "Bearer " + clave,
        },
    )
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            d = json.loads(r.read().decode())
        m = d["choices"][0]["message"]
        txt = (m.get("content") or "").strip()
        return (txt or None), round(time.time() - t0, 1)
    except urllib.error.HTTPError as e:
        try:
            det = e.read().decode("utf-8", "replace")[:120]
        except Exception:  # noqa: BLE001
            det = ""
        return None, "HTTP %s %s" % (e.code, det)
    except Exception as e:  # noqa: BLE001
        return None, str(e)[:120]


def analizar_visual(imagen, prompt=""):
    """Describe una imagen (análisis pictórico). Devuelve (texto, motor).

    v3.20.13 · «En Análisis de imagen no hace nada» y «no llega a conectar».
    MEDIDO con la foto de ejemplo del propietario: el motor NVIDIA podía tardar
    más de 150 s (reintentaba tres tamaños con 180 s cada uno) y el gratuito
    VisionChat fallaba tras 68 s. En el navegador eso se veía como «no hace
    nada», y el cuadro ni se enteraba de que estuviera trabajando.

    Ahora es una CADENA con tiempo acotado, el patrón que ya usa la app
    (FreeLLMAPI → Groq → MyMemory), con motores gratuitos:

      1. VisionChat (freeapi.pro): sin clave, si el admin lo activó.
      2. Runcomputer (DeepSeek V4.1 Flash 1017): 0 $ y rápido (5-10 s).
      3. NVIDIA (clave del propietario): gratis, más lento y a veces cuelga.
      4. Si ninguno responde, se devuelve el motivo REAL: quien llama lo enseña.

    Cada motor tiene su propio plazo y el total no pasa de `PRESUPUESTO_VISION`
    segundos: nadie se queda mirando una pantalla quieta.
    """
    if not prompt:
        try:
            import i18n as lds_i18n

            prompt = lds_i18n.t("img_analisis_pictorico")
        except Exception:
            prompt = (
                "Describe esta imagen con un análisis pictórico: qué se "
                "ve, composición, colores y texto visible si lo hubiera."
            )
    import time as _tiempo

    arranque = _tiempo.time()
    motivos = []

    # 1) VisionChat: gratis y sin cuota que se agote (si el admin lo activó).
    if _motor_vision() == "ahm7x":
        import servicios_externos as _serv

        b64, _peso = _nvidia_imagen(imagen)
        try:
            txt = _serv.ahm7x_vision(b64, prompt=prompt)
        except Exception as e:  # noqa: BLE001
            txt = None
            motivos.append("VisionChat: %s" % str(e)[:80])
        if txt:
            return txt, "AHM7x VisionChat"
        motivos.append("VisionChat no devolvió texto")

    # 2) Runcomputer (v3.26.6): DeepSeek V4.1 Flash 1017, GRATUITO y rápido
    #    (medido 5-10 s). Va ANTES que NVIDIA a propósito: NVIDIA se cuelga
    #    con frecuencia (medido: 75 s sin respuesta) y, si va primero, se come
    #    el presupuesto y el análisis termina sin texto. Aquí el usuario recibe
    #    un análisis real en segundos y NVIDIA queda como respaldo.
    try:
        import cadena_ia as _cadena

        hay_rc = bool(_cadena._clave_runcomputer())
        nombre_rc = _cadena._modelo_runcomputer()
    except Exception:  # noqa: BLE001
        hay_rc = False
        nombre_rc = "deepseek"
    if hay_rc:
        transcurrido = _tiempo.time() - arranque
        if transcurrido + _PLAZO_RC_VISION > PRESUPUESTO_VISION:
            motivos.append("Runcomputer: se agotó el tiempo de espera")
        else:
            b64, _peso = _b64_para_vision(imagen, lado_max=NVIDIA_LADO_MAX)
            txt_rc, det_rc = _runcomputer_vision(b64, prompt, timeout=_PLAZO_RC_VISION)
            if txt_rc:
                return txt_rc, "Runcomputer (%s)" % nombre_rc
            motivos.append("Runcomputer: %s" % (det_rc or "sin respuesta"))

    # 3) NVIDIA: la clave del propietario, con un intento por tamaño y un
    #    plazo CORTO por intento (medido: 180 s por tamaño dejaba al usuario
    #    más de dos minutos y medio mirando una pantalla vacía). Se ejecuta
    #    con el presupuesto que quede (si Runcomputer ya se ha gastado el
    #    suyo, esta regla lo salta: nunca se arranca un intento que no cabe).
    if nvidia_disponible():
        ultimo = ""
        for lado in (NVIDIA_LADO_MAX, 1500, 1000):
            transcurrido = _tiempo.time() - arranque
            if transcurrido + _PLAZO_INTENTO_VISION > PRESUPUESTO_VISION:
                motivos.append("NVIDIA: se agotó el tiempo de espera")
                break
            b64, _peso = _b64_para_vision(imagen, lado_max=lado)
            # v3.26.5 · 50 s por intento (antes 90): un intento que se cuelga
            # no puede comerse el plazo ni empujar la petición más allá del
            # corte del gateway.
            txt, dur = _nvidia_llamar(b64, prompt=prompt, timeout=_PLAZO_INTENTO_VISION)
            if txt:
                return txt, "NVIDIA (%s)" % _modelo_vision()
            # Se conserva el motivo del último intento (HTTP 403, respuesta
            # vacía…): «no se pudo» sin decir por qué no ayuda a nadie.
            if isinstance(dur, str) and dur:
                ultimo = dur
        motivos.append("NVIDIA: %s" % (ultimo or "sin respuesta"))

    return None, " · ".join(motivos) or "sin motor de visión disponible"


# ── 8. Proceso completo con progreso y reanudación ────────────────────────
_DIR_PROGRESO = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "datos", "ocr_progreso"
)


def _clave_archivo(ruta):
    """Identificador estable del fichero (md5), para reanudar procesos."""
    import hashlib

    h = hashlib.md5()
    try:
        with open(ruta, "rb") as f:
            for trozo in iter(lambda: f.read(1 << 20), b""):
                h.update(trozo)
    except OSError:
        h.update(ruta.encode("utf-8", "replace"))
    # se incluye el tamaño: dos ficheros con el mismo contenido pero distinta
    # forma de procesarse no deben compartir estado
    try:
        h.update(str(os.path.getsize(ruta)).encode())
    except OSError:
        pass
    return h.hexdigest()


def guardar_progreso(ruta, estado, doc=None):
    """Guarda el estado y los resultados parciales (reanudación)."""
    try:
        os.makedirs(_DIR_PROGRESO, exist_ok=True)
        destino = os.path.join(_DIR_PROGRESO, _clave_archivo(ruta) + ".json")
        with open(destino, "w", encoding="utf-8") as f:
            json.dump(
                {"estado": estado, "doc": doc, "archivo": os.path.basename(ruta)},
                f,
                ensure_ascii=False,
                default=_serializar,
            )
        return destino
    except Exception:
        return None


def _serializar(o):
    if isinstance(o, tuple):
        return list(o)
    return str(o)


def cargar_progreso(ruta):
    """Devuelve el estado guardado de un proceso anterior, o None."""
    try:
        origen = os.path.join(_DIR_PROGRESO, _clave_archivo(ruta) + ".json")
        if not os.path.exists(origen):
            return None
        with open(origen, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def borrar_progreso(ruta):
    try:
        origen = os.path.join(_DIR_PROGRESO, _clave_archivo(ruta) + ".json")
        if os.path.exists(origen):
            os.remove(origen)
    except Exception:
        pass


def nuevo_estado():
    """Estado visible del proceso (para la interfaz)."""
    return {
        "porcentaje": 0.0,
        "fase": 0,
        "fases": [],
        "texto_fase": "",
        "segundos": 0.0,
        "regiones_total": 0,
        "regiones_hechas": 0,
        "regiones_pendientes": 0,
        "motores": [],
        "fin": False,
        "error": None,
        "mensaje": "",
    }


def _reconstruir(cajas):
    """De las cajas detectadas a columnas ordenadas por orden de lectura.

    Se usa igual para una imagen suelta y para cada página de un PDF: el
    documento es el mismo, cambia solo de dónde vienen los píxeles.
    """
    grupos = _columnas(cajas)
    columnas = []
    for grupo in grupos:
        lineas = _lineas(grupo)
        if not lineas:
            continue
        texto = " ".join(l["texto"] for l in lineas)
        idioma_r, conf = _idioma_region(texto)
        xs = [l["x"] for l in lineas]
        ys = [l["y"] for l in lineas]
        x1s = [l["x"] + l["ancho"] for l in lineas]
        y1s = [l["y"] + l["alto"] for l in lineas]
        columnas.append(
            {
                "idioma": idioma_r,
                "confianza_idioma": conf,
                "x": min(xs),
                "y": min(ys),
                "caja": (min(xs), min(ys), max(x1s), max(y1s)),
                "lineas": lineas,
                "texto": texto,
                "motor": lineas[0].get("motor", "local"),
            }
        )
    # _columnas ya devuelve orden de lectura (columna izquierda primero);
    # reordenar por bandas volvía a intercalarlas (medido).
    return columnas


def analizar_imagen(
    ruta, usar_ia=True, regiones_ia=6, idioma="cat+spa+eng", estado=None, reanudar=True
):
    """Proceso completo sobre una imagen.

    - Nunca modifica el fichero original (trabaja sobre copias en memoria).
    - Orden de lectura reconstruido por bandas (arriba-abajo, izquierda-derecha).
    - Idioma por región con confianza.
    - IA aplicada a las regiones principales; las regiones anchas se dividen en
      franjas automáticamente.
    - Progreso real en `estado` y resultados parciales en disco (reanudación).
    """
    import time

    from PIL import Image

    if estado is None:
        estado = nuevo_estado()
    t0 = time.time()
    fases = []

    def _avance(porcentaje, texto_fase, **extra):
        estado["porcentaje"] = round(min(99.0, max(0.0, porcentaje)), 1)
        estado["texto_fase"] = texto_fase
        estado["fases"] = fases
        estado["segundos"] = round(time.time() - t0, 1)
        for k, v in extra.items():
            estado[k] = v

    def _fase(n, total, texto):
        fases.append({"n": n, "total": total, "texto": texto})
        estado["fase"] = n
        _avance((n - 1) * (100.0 / total), texto)

    # ── reanudación: si hay un proceso anterior para este fichero, se sigue ──
    previo = cargar_progreso(ruta) if reanudar else None
    if previo and previo.get("doc") and previo["doc"].get("bloques"):
        estado["mensaje"] = "reanudado desde resultado parcial"
        estado["regiones_hechas"] = len(previo["doc"]["bloques"])
    else:
        previo = None

    _fase(1, 5, "abriendo la imagen")
    try:
        from PIL import ImageOps
        with Image.open(ruta) as im:
            im = ImageOps.exif_transpose(im.copy())
            if im.mode in ("RGBA", "LA", "P"):
                fondo = Image.new("RGB", im.size, "white")
                alfa = im.convert("RGBA")
                fondo.paste(alfa, mask=alfa.split()[-1])
                imagen = fondo
            else:
                imagen = im.convert("RGB")
    except Exception as e:
        estado["error"] = "no se pudo abrir la imagen: %s" % e
        estado["fin"] = True
        return {
            "bloques": [],
            "texto": "",
            "regiones": 0,
            "fases": fases,
            "tamaño": {"ancho": 0, "alto": 0},
            "ia_usada": False,
        }

    _fase(2, 5, "enderezando y preprocesando")
    trabajo = _enderezar(imagen)

    _fase(3, 5, "detectando regiones")
    cajas = _cuadros_motor(trabajo)
    _avance(3 * 20, "detectando regiones", regiones_detectadas=len(cajas))

    _fase(4, 5, "contrastando motores")
    cajas = _segunda_pasada(trabajo, cajas)
    cajas = contrastar(trabajo, cajas, idioma)
    for caja in cajas:
        if caja.get("texto"):
            caja["texto"] = corregir_texto_ocr(
                caja["texto"], agresivo=(caja.get("conf", 1) < 0.92
                          or _calidad_lexica(caja["texto"]) < 0.85))
    motores = sorted({c.get("motor", c.get("origen", "?")) for c in cajas})
    _avance(4 * 20, "contrastando motores", motores=motores)

    _fase(5, 5, "reconstruyendo el documento")
    columnas = _reconstruir(cajas)

    estado["regiones_total"] = len(columnas)
    estado["regiones_pendientes"] = len(columnas)
    _avance(80, "reconstruyendo el documento", motores=motores)

    # ── IA sobre las regiones principales (orden de lectura) ──
    if usar_ia and nvidia_disponible():
        ya_hechas = _reanudar_ia(columnas, previo)
        if ya_hechas:
            estado["mensaje"] = (
                "reanudado: %d regiones ya estaban transcritas con IA" % ya_hechas
            )
        destino = _DIR_PROGRESO

        def _cb_franja(n, total, texto):
            estado["franja"] = "%d/%d" % (n, total)
            _avance(
                80
                + 18
                * (estado.get("ia_regiones", 0) * 1.0 + n / float(max(1, total)))
                / max(1, regiones_ia),
                "transcribiendo con IA",
                motores=motores + ["nvidia"],
            )

        for i, col in enumerate(columnas[:regiones_ia]):
            if col.get("texto_ia"):
                # ya estaba transcrita en un proceso anterior: no se repite
                estado["ia_regiones"] = i + 1
                estado["regiones_hechas"] = i + 1
                continue
            caja = col["caja"]
            recorte = imagen.crop(
                (
                    max(0, int(caja[0]) - 15),
                    max(0, int(caja[1]) - 15),
                    min(imagen.size[0], int(caja[2]) + 15),
                    min(imagen.size[1], int(caja[3]) + 15),
                )
            )
            txt, dur = ia_transcribir(recorte, callback=_cb_franja)
            col["texto_local"] = col["texto"]
            if txt:
                # Se conserva el resultado local para poder contrastar.
                col["texto_ia"] = txt
                col["texto"] = txt
                col["motor"] = "nvidia"
                col["ia_duracion"] = dur
            estado["ia_regiones"] = i + 1
            estado["regiones_hechas"] = i + 1
            estado["regiones_pendientes"] = len(columnas) - (i + 1)
            _avance(
                80 + 18 * (i + 1) / max(1, regiones_ia),
                "transcribiendo con IA",
                motores=motores + ["nvidia"],
                regiones_hechas=i + 1,
                regiones_pendientes=len(columnas) - (i + 1),
            )
            # resultado parcial: si el proceso se interrumpe, no se pierde
            parcial = _doc_desde(columnas, imagen, fases, usar_ia, estado)
            guardar_progreso(ruta, estado, parcial)
        estado.pop("franja", None)

    doc = _doc_desde(columnas, imagen, fases, usar_ia, estado)
    estado["porcentaje"] = 100.0
    estado["fin"] = True
    estado["texto_fase"] = "completado"
    estado["regiones_hechas"] = len(columnas)
    estado["regiones_pendientes"] = 0
    estado["segundos"] = round(time.time() - t0, 1)
    estado["motores"] = sorted({b["motor"] for b in doc["bloques"]})
    estado["caracteres"] = len(doc["texto"])
    guardar_progreso(ruta, estado, doc)
    return doc


def _reanudar_ia(columnas, previo):
    """Reutiliza las transcripciones IA ya conseguidas en un proceso anterior.

    Las regiones se emparejan por posición (la segmentación es determinista),
    con tolerancia de 30 px. Devuelve cuántas se recuperaron.
    """
    if not previo:
        return 0
    usadas = 0
    for col in columnas:
        if col.get("texto_ia"):
            continue
        for b in previo.get("doc", {}).get("bloques", []):
            if b.get("motor") != "nvidia" or not b.get("texto_ia"):
                continue
            if (
                abs(b["posicion"]["x"] - col["x"]) < 30
                and abs(b["posicion"]["y"] - col["y"]) < 30
            ):
                col["texto_ia"] = b["texto_ia"]
                col["texto_local"] = col["texto"]
                col["texto"] = b["texto_ia"]
                col["motor"] = "nvidia"
                col["ia_duracion"] = b.get("ia_duracion")
                usadas += 1
                break
    return usadas


def _doc_desde(columnas, imagen, fases, usar_ia, estado):
    """Construye el documento resultado a partir de las columnas."""
    bloques = []
    for i, c in enumerate(columnas):
        # Dudoso si alguna de sus cajas quedó sin leer o con confianza baja.
        # Si la IA la ha transcrito después, la lectura de visión manda: una
        # región que la IA lee entera no se presenta como dudosa.
        dudoso = any(l.get("dudoso") for l in c["lineas"])
        if c.get("motor") == "nvidia" and "[texto dudoso" not in c["texto"]:
            dudoso = False
        conf_media = sum(l.get("conf", 0) for l in c["lineas"]) / max(
            1, len(c["lineas"])
        )
        bloques.append(
            {
                "orden": i,
                "tipo": "columna",
                "idioma": c["idioma"],
                "confianza_idioma": c["confianza_idioma"],
                "confianza_lectura": round(conf_media, 2),
                "posicion": {"x": c["x"], "y": c["y"]},
                "caja": list(c["caja"]),
                "texto": c["texto"],
                "texto_local": c.get("texto_local", c["texto"]),
                "motor": c.get("motor", "local"),
                "ia_duracion": c.get("ia_duracion"),
                "dudoso": dudoso,
                "lineas": c["lineas"],
            }
        )
    return {
        "bloques": bloques,
        "texto": "\n\n".join(b["texto"] for b in bloques),
        "regiones": len(bloques),
        "fases": fases,
        "tamaño": {"ancho": imagen.size[0], "alto": imagen.size[1]},
        "ia_usada": bool(usar_ia and nvidia_disponible()),
        "motores": sorted({b["motor"] for b in bloques}),
        "segundos": estado.get("segundos", 0),
        # Letra a mano o decorativa: el motor local lee mal aunque la
        # corrección ayude; se avisa y se recomienda el OCR profundo.
        "aviso": ("confianza baja: puede ser letra a mano o decorativa; "
                  "se recomienda el OCR profundo con visión"
                  if bloques and sum(b["confianza_lectura"] for b in bloques)
                  / len(bloques) < 0.75 else None),
    }


# ── 8b. Documentos PDF ─────────────────────────────────────────────────
# Un PDF escaneado no tiene capa de texto: sus páginas SON imágenes. El motor
# las renderiza y las trata como las demás imágenes, con el MISMO pipeline
# (segmentación, columnas, idioma por región), así un documento de 40 páginas y
# una foto de cartel se leen con la misma lanza.
PDF_PPP = 200  # resolución de renderizado (200 ppp: legible y rápido)
PDF_PAGINAS_MAX = 60
PDF_TIEMPO_MAX = 900


def pdf_renderizable(ruta):
    """¿Se pueden renderizar las páginas de este PDF? (nunca lanza)"""
    try:
        import pypdfium2 as pdfium  # noqa: F401

        return True
    except Exception:
        return False


def _paginas_pdf(ruta, ppp=PDF_PPP, paginas_max=PDF_PAGINAS_MAX, plazo=None):
    """Renderiza las páginas del PDF a imágenes PIL (sin tocar el fichero)."""
    import time

    from PIL import Image

    try:
        import pypdfium2 as pdfium
    except Exception:
        return []
    imagenes = []
    t0 = time.time()
    try:
        pdf = pdfium.PdfDocument(ruta)
    except Exception:
        return []
    try:
        total = len(pdf)
        for i in range(min(total, paginas_max)):
            try:
                pagina = pdf[i]
                bits = pagina.render(scale=ppp / 72.0)
                imagenes.append(bits.to_pil().convert("RGB"))
            except Exception:
                # Una página ilegible no tumba el documento entero.
                imagenes.append(Image.new("RGB", (10, 10), "white"))
            if plazo and time.time() - t0 > plazo:
                break
    finally:
        try:
            pdf.close()
        except Exception:
            pass
    return imagenes


def analizar_pdf(
    ruta,
    usar_ia=False,
    paginas_max=PDF_PAGINAS_MAX,
    ppp=PDF_PPP,
    idioma="cat+spa+eng",
    estado=None,
    plazo=PDF_TIEMPO_MAX,
):
    """Lee un PDF escaneado con el motor universal.

    - Renderiza cada página con pypdfium2 (nunca modifica el original).
    - Aplica a cada página el mismo proceso que a una imagen.
    - Sin IA por defecto: en un documento de muchas páginas la pasada de visión
      se pide aparte (y el progreso indica en qué página va).
    - Devuelve texto_por_pagina {índice: texto} más el documento completo, para
      que _extraer_texto_archivo combine sin duplicar lo que ya tenía texto.
    """
    import time

    if estado is None:
        estado = nuevo_estado()
    t0 = time.time()
    fases = []

    def _avance(pct, texto, **extra):
        estado["porcentaje"] = round(min(99.0, max(0.0, pct)), 1)
        estado["texto_fase"] = texto
        estado["fases"] = fases
        estado["segundos"] = round(time.time() - t0, 1)
        for k, v in extra.items():
            estado[k] = v

    fases.append({"n": 1, "total": 3, "texto": "renderizando páginas"})
    _avance(0, "renderizando páginas")
    # Streaming página a página: antes se renderizaban TODAS a memoria
    # (60 págs. 200ppp ≈ 700 MB: peligro real en VPS pequeña).
    try:
        import pypdfium2 as _pdfium
        _doc = _pdfium.PdfDocument(ruta)
        total_paginas = len(_doc)
    except Exception:
        _doc = None
        total_paginas = 0
    if not total_paginas:
        estado["error"] = (
            "no se han podido renderizar las páginas "
            "(¿falta pypdfium2 o el PDF está dañado?)"
        )
        estado["fin"] = True
        return {
            "ok": False,
            "texto_por_pagina": {},
            "texto": "",
            "paginas": 0,
            "motores": [],
        }

    texto_por_pagina = {}
    bloques_todos = []
    motores = set()
    total = min(total_paginas, paginas_max)
    limite_paginas = total_paginas > total
    primera_size = None
    for i in range(total):
        try:
            imagen = _doc[i].render(scale=ppp / 72.0).to_pil().convert("RGB")
        except Exception:
            continue
        if primera_size is None:
            primera_size = imagen.size
        if time.time() - t0 > plazo:
            estado["mensaje"] = "plazo alcanzado en la página %d" % (i + 1)
            break
        trabajo = _enderezar(imagen)
        cajas = _cuadros_motor(trabajo)
        cajas = contrastar(trabajo, cajas, idioma)
        columnas = _reconstruir(cajas)
        motores.update(c.get("motor", c.get("origen", "local")) for c in cajas)
        texto = "\n\n".join(c["texto"] for c in columnas).strip()
        if texto:
            texto_por_pagina[i] = texto
            for j, c in enumerate(columnas):
                bloques_todos.append(
                    {
                        "orden": len(bloques_todos),
                        "pagina": i,
                        "idioma": c["idioma"],
                        "posicion": {"x": c["x"], "y": c["y"]},
                        "texto": c["texto"],
                        "motor": c.get("motor", "local"),
                    }
                )
        _avance(
            100.0 * (i + 1) / total,
            "página %d de %d" % (i + 1, total),
            regiones_total=len(bloques_todos),
            regiones_hechas=i + 1,
            regiones_pendientes=total - (i + 1),
        )

    try:
        _doc.close()
    except Exception:
        pass
    texto = "\n\n".join(texto_por_pagina[k] for k in sorted(texto_por_pagina))
    estado["porcentaje"] = 100.0
    estado["fin"] = True
    estado["motores"] = sorted(motores)
    estado["regiones_total"] = len(bloques_todos)
    estado["regiones_hechas"] = len(bloques_todos)
    estado["regiones_pendientes"] = 0
    return {
        "ok": bool(texto.strip()),
        "texto_por_pagina": texto_por_pagina,
        "texto": texto,
        "paginas": total,
        "paginas_total": total_paginas,
        "limite_paginas": limite_paginas,
        "bloques": bloques_todos,
        "motores": sorted(motores),
        "segundos": round(time.time() - t0, 1),
        "ia_usada": False,
        "regiones": len(bloques_todos),
        "tamaño": {"ancho": primera_size[0] if primera_size else 0,
                   "alto": primera_size[1] if primera_size else 0},
    }


# ── 9. Formato de salida documental ───────────────────────────────────────
NOMBRES_IDIOMA = {
    "ca": "Catalán",
    "es": "Castellano",
    "en": "Inglés",
    "fr": "Francés",
    "de": "Alemán",
    "it": "Italiano",
    "pt": "Portugués",
    "oc": "Occitano",
    "desconocido": "Idioma no determinado",
}


def formato_salida(doc, titulo=None):
    """Transcripción estructurada, legible y exportable.

    Reglas de fidelidad (obligatorias):
      - No resume, no traduce, no corrige, no inventa.
      - Marca lo dudoso como [texto dudoso: ...].
      - Conserva idioma, posición y motor de cada bloque (trazabilidad).

    La estructura se deduce del documento real: bloque dominante arriba =
    cabecera; varios idiomas = se agrupan por idioma; cada idioma conserva el
    orden de lectura original. No impone secciones a imágenes que no las tienen.
    """
    import time

    bloques = list(doc.get("bloques", []))
    if not bloques:
        return "[sin regiones de texto detectadas]"

    salida = []
    if titulo:
        salida.append("# %s" % titulo)
        salida.append("")

    # cabecera: primer bloque, arriba y corto
    alto = doc.get("tamaño", {}).get("alto", 0) or 0
    if bloques:
        primero = bloques[0]
        if (
            alto
            and primero["posicion"]["y"] < alto * 0.25
            and len(primero["texto"]) < 400
        ):
            salida.append("**%s**" % primero["texto"].strip())
            salida.append("")
            bloques = bloques[1:]

    por_idioma = {}
    for b in bloques:
        por_idioma.setdefault(b["idioma"], []).append(b)

    n = 0
    for idioma, grupo in sorted(por_idioma.items(), key=lambda kv: kv[1][0]["orden"]):
        n += 1
        salida.append("## %d. %s" % (n, NOMBRES_IDIOMA.get(idioma, idioma)))
        salida.append("")
        for b in grupo:
            etiqueta = [
                "región %d" % (b["orden"] + 1),
                "motor: %s" % b.get("motor", "?"),
            ]
            if b.get("confianza_idioma"):
                etiqueta.append("idioma al %d%%" % round(b["confianza_idioma"] * 100))
            if b.get("dudoso"):
                etiqueta.append("DUDOSO")
            salida.append(
                "<!-- %s · posición x=%d y=%d -->"
                % (" · ".join(etiqueta), b["posicion"]["x"], b["posicion"]["y"])
            )
            salida.append(b["texto"].strip())
            salida.append("")

    # informe de cobertura
    dudosos = [b for b in bloques if b.get("dudoso")]
    ia = [b for b in bloques if b.get("motor") == "nvidia"]
    salida.append("## Informe de cobertura")
    salida.append("")
    salida.append("- Regiones detectadas: %d" % doc.get("regiones", 0))
    salida.append("- Regiones transcritas: %d" % (len(bloques) - len(dudosos)))
    salida.append("- Transcritas con IA multimodal: %d" % len(ia))
    salida.append("- Fragmentos dudosos: %d" % len(dudosos))
    if dudosos:
        # Requisito de fidelidad: cada fragmento dudoso se describe con
        # ubicación, texto parcial, parte dudosa y motivo. Nunca se inventa.
        salida.append("")
        salida.append("### Fragmentos dudosos o ilegibles")
        salida.append("")
        for b in dudosos:
            parcial = (b.get("texto") or "").strip()
            conf = b.get("confianza_lectura")
            salida.append(
                "- **Región %d** · x=%d, y=%d · motor %s · "
                "confianza de lectura %.0f%%"
                % (
                    b["orden"] + 1,
                    b["posicion"]["x"],
                    b["posicion"]["y"],
                    b.get("motor", "?"),
                    (conf or 0) * 100,
                )
            )
            if parcial:
                salida.append(
                    "  - Texto parcial reconocido: %s"
                    % parcial[:160].replace("\n", " / ")
                )
            else:
                salida.append(
                    "  - Texto parcial reconocido: (ninguno; la "
                    "región no ha dado texto legible)"
                )
            salida.append("  - Parte dudosa: la región completa")
            salida.append("  - Motivo: %s" % _motivo_duda(b))
    salida.append(
        "- Idiomas reconocidos: %s"
        % ", ".join(sorted(NOMBRES_IDIOMA.get(i, i) for i in por_idioma))
    )
    salida.append("- Caracteres recuperados: %d" % len(doc.get("texto", "")))
    salida.append("- Motores utilizados: %s" % ", ".join(doc.get("motores", ["?"])))
    if doc.get("segundos"):
        salida.append("- Duración: %.1f s" % doc["segundos"])
    salida.append(
        "- Imagen: %dx%d px"
        % (doc.get("tamaño", {}).get("ancho", 0), doc.get("tamaño", {}).get("alto", 0))
    )
    return "\n".join(salida)


def _motivo_duda(bloque):
    """Explica por qué una región se considera dudosa (sin adornos)."""
    motivos = []
    conf = bloque.get("confianza_lectura") or 0
    if conf and conf < 0.5:
        motivos.append("confianza de reconocimiento baja (%.0f%%)" % (conf * 100))
    if "[texto dudoso" in (bloque.get("texto") or ""):
        motivos.append("el motor no ha podido leer la región")
    texto = (bloque.get("texto") or "").strip()
    if not texto:
        motivos.append(
            "región sin texto reconocible (puede ser un gráfico, "
            "una zona borrosa o una mancha)"
        )
    if not motivos:
        motivos.append("confianza insuficiente para darla por fiable")
    return "; ".join(motivos)
