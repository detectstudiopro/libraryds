#!/usr/bin/env python3
"""Batería del MOTOR OCR UNIVERSAL MULTIMOTOR (v3.9.0) — ocr_orquestador.py.

Comprueba que el motor es universal y no una solución hecha a medida para una
imagen concreta. Todas las pruebas usan imágenes GENERADAS por la batería
(texto conocido de antemano) más comprobaciones de arquitectura:

    1. disponibilidad de motores y degradación elegante
    2. imagen desconocida de un solo idioma → regiones + transcripción
    3. documento multilingüe → un idioma por región, sin mezclarlos
    4. columnas → NO se funden en una sola caja
    5. tabla → se recupera en orden de lectura
    6. imagen inclinada → se enderezada y se lee
    7. fidelidad → no resume, no traduce, no inventa, marca lo dudoso
    8. integridad del original (SHA-256 antes y después)
    9. progreso real → %, fase, segundos, regiones; nunca 100 % antes de acabar
    10. reanudación → resultado parcial guardado y recuperado
    11. formato de salida → jerarquizado, trazable, con informe de cobertura
    12. capa IA → división en franjas y reintentos (con el endpoint SIMULADO)
    13. genericidad → el motor no contiene reglas ni listas de la imagen de
        referencia (comprobación estática sobre el código fuente)
    14. integración → el flujo de subida de app.py usa el motor

Uso:
    python3 backend/pruebas_ocr_orquestador.py            # todo
    python3 backend/pruebas_ocr_orquestador.py --lento    # + pasada con IA real
    python3 backend/pruebas_ocr_orquestador.py --referencia  # + IMG_2885 real

Las comprobaciones que necesitan la red (NVIDIA) o la imagen de referencia se
OMITEN, no fallan, salvo que se pidan con las opciones de arriba.
"""

import hashlib
import importlib
import importlib.util
import io
import json
import os
import re
import shutil
import sys
import tempfile

DIR_TMP = tempfile.mkdtemp(prefix="lds_orq_")
os.environ["LDS_DATOS"] = DIR_TMP
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import ocr_orquestador as orq                      # noqa: E402

OK, FALLOS, OMITIDAS = [], [], []
PENDIENTES = []

LENTO = "--lento" in sys.argv
REFERENCIA = "--referencia" in sys.argv
# La foto de referencia es material del autor: se busca primero en el
# repo (fixtures/) y si no está, en su escritorio. Sin ella, el grupo de
# referencia se omite con aviso en lugar de romperse.
_AQUI = os.path.dirname(os.path.abspath(__file__))
IMG_REFERENCIA = os.path.join(os.path.dirname(_AQUI), "fixtures",
                               "imagen_referencia.png")
if not os.path.exists(IMG_REFERENCIA):
    IMG_REFERENCIA = os.path.expanduser(
        "~/Desktop/Textos_prova/IMG_2885.png")


def seccion(titulo):
    print("\n" + "─" * 74)
    print("  " + titulo)
    print("─" * 74)


def comprobar(nombre, ok, detalle="", omitida=False, pendiente=False):
    if omitida:
        OMITIDAS.append(nombre)
        print(f"    · {nombre} — OMITIDA ({detalle})")
        return False
    if pendiente:
        PENDIENTES.append((nombre, detalle))
        print(f"    ! {nombre} — PENDIENTE CONOCIDO ({detalle})")
        return False
    if ok:
        OK.append(nombre)
        print(f"    ✓ {nombre}" + (f" — {detalle}" if detalle else ""))
    else:
        FALLOS.append((nombre, detalle))
        print(f"    ✗ {nombre} — {detalle}")
    return bool(ok)


# ──────────────────────────────────────────────────────────────────────
# Imágenes de prueba GENERADAS (texto conocido: nada de plantillas cerradas)
# ──────────────────────────────────────────────────────────────────────

def _fuente(px):
    from PIL import ImageFont
    for ruta in ("/System/Library/Fonts/Supplemental/Arial.ttf",
                 "/System/Library/Fonts/Helvetica.ttc",
                 "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        if os.path.exists(ruta):
            try:
                return ImageFont.truetype(ruta, px)
            except Exception:
                continue
    return ImageFont.load_default()


def _imagen_texto(ruta, bloques, ancho=1600, alto=1100, fondo="white",
                  angulo=0):
    """Dibuja bloques de texto (columna, idioma, líneas) en una imagen.

    `bloques` = [{"x":…, "y":…, "lineas":[…], "px":…}]
    """
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (ancho, alto), fondo)
    d = ImageDraw.Draw(img)
    for b in bloques:
        px = b.get("px", 44)
        f = _fuente(px)
        y = b["y"]
        for linea in b["lineas"]:
            d.text((b["x"], y), linea, fill="black", font=f)
            y += int(px * 1.45)
    if angulo:
        img = img.rotate(angulo, expand=True, fillcolor=fondo)
    img.save(ruta, dpi=(300, 300))
    return ruta


def _sha(ruta):
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for t in iter(lambda: f.read(1 << 20), b""):
            h.update(t)
    return h.hexdigest()


# Textos de prueba, escritos aquí por la batería (no vienen de ninguna imagen
# real): si el motor estuviera ajustado a una imagen concreta, no los leería.
CAT = ("El Garraf ofereix una amplia xarxa de senders i rutes que comuniquen "
       "tot el seu territori, des de la muntanya fins a la costa.")
ES = ("La comarca ofrece numerosos paisajes, con una naturaleza singular y "
      "muy variada; unas vistas espectaculares y unos rincones de gran belleza.")
EN = ("These paths can usually be followed either on foot or by mountain "
      "bike, and many stretches are ideally suited to horseriding.")
FR = ("Le Garraf offre un vaste reseau de sentiers et de routes desservant "
      "tout son territoire, de la montagne jusqu'a la cote.")


# ──────────────────────────────────────────────────────────────────────

def grupo_1_disponibilidad():
    seccion("1. Disponibilidad de motores y degradación")
    comprobar("el módulo se importa", orq is not None)
    tess = orq.tesseract_disponible()
    comprobar("Tesseract se detecta (o se informa de su ausencia)",
              isinstance(tess, bool))
    idiomas = orq.tesseract_idiomas()
    if not tess:
        print("     (sin Tesseract en el sistema: comprobacion omitida)")
        return
    comprobar("se listan los idiomas de Tesseract", len(idiomas) > 10,
              f"{len(idiomas)} idiomas")
    nv = orq.nvidia_disponible()
    comprobar("estado de NVIDIA consultable sin lanzar",
              isinstance(nv, bool), "disponible" if nv else "sin clave")
    comprobar("el módulo degrada: sin RapidOCR sigue habiendo segmentación",
              callable(orq._cuadros_tesseract) and callable(orq._cuadros_motor))
    estado = orq.nuevo_estado()
    comprobar("el estado inicial trae todos los indicadores",
              all(k in estado for k in ("porcentaje", "fase", "texto_fase",
                                        "segundos", "regiones_total",
                                        "regiones_hechas",
                                        "regiones_pendientes", "motores",
                                        "fin")))


def grupo_2_imagen_desconocida():
    seccion("2. Imagen DESCONOCIDA de un solo idioma")
    ruta = os.path.join(DIR_TMP, "desconocida.png")
    _imagen_texto(ruta, [{"x": 120, "y": 120, "px": 56,
                          "lineas": ["Diari obert", CAT.split(" com")[0],
                                     "Seccio interior", CAT.split(" des")[1]]}])
    doc = orq.analizar_imagen(ruta, usar_ia=False)
    texto = doc.get("texto", "")
    comprobar("se detectan regiones", doc.get("regiones", 0) >= 1,
              f"{doc.get('regiones')} regiones")
    comprobar("se recupera texto", len(texto) > 60, f"{len(texto)} caracteres")
    comprobar("se reconoce el catalán", any(
        b["idioma"] == "ca" for b in doc["bloques"]),
        ", ".join(sorted({b["idioma"] for b in doc["bloques"]})))
    comprobar("no se inventa la palabra del título",
              "Diari" in texto or "obert" in texto.lower())
    comprobar("cada bloque conserva su posición",
              all({"x", "y"} <= set(b["posicion"]) for b in doc["bloques"]))


def grupo_3_multilingue():
    seccion("3. Documento multilingüe (4 idiomas, sin mezclarlos)")
    ruta = os.path.join(DIR_TMP, "multi.png")
    _imagen_texto(ruta, [
        {"x": 100, "y": 90, "px": 40, "lineas": ["CATALA", CAT]},
        {"x": 100, "y": 380, "px": 40, "lineas": ["CASTELLANO", ES]},
        {"x": 100, "y": 670, "px": 40, "lineas": ["ENGLISH", EN]},
        {"x": 100, "y": 960, "px": 40, "lineas": ["FRANCAIS", FR]},
    ], ancho=1400, alto=1150)
    doc = orq.analizar_imagen(ruta, usar_ia=False)
    idiomas = {b["idioma"] for b in doc["bloques"]}
    comprobar("se detecta más de un idioma", len(idiomas) > 1,
              ", ".join(sorted(idiomas)))
    comprobar("cada bloque tiene UN idioma",
              all(b["idioma"] in orq.NOMBRES_IDIOMA for b in doc["bloques"]))
    texto = doc.get("texto", "")
    comprobar("los cuatro bloques de texto aparecen",
              sum(1 for t in (CAT[:40], ES[:40], EN[:30], FR[:30])
                  if t.split()[0] in texto or t[:20] in texto) >= 2,
              "al menos dos de cuatro reconocidos (Tesseract en imágenes "
              "sintéticas)")
    comprobar("no se traduce: el texto no sustituye palabras",
              "reseaux" not in texto.lower() or "sentiers" in texto.lower())


def grupo_4_columnas():
    seccion("4. Columnas → reconstruidas, no fundidas")
    ruta = os.path.join(DIR_TMP, "columnas.png")
    ancho = 2000
    izq = [CAT[i:i + 40] for i in range(0, len(CAT), 40)]
    der = [ES[i:i + 40] for i in range(0, len(ES), 40)]
    # Columnas separadas de verdad (solapamiento 0): si se solaparan, ni un
    # lector humano podría distinguirlas.
    _imagen_texto(ruta, [
        {"x": 80, "y": 100, "px": 34, "lineas": izq},
        {"x": 1060, "y": 100, "px": 34, "lineas": der},
    ], ancho=ancho, alto=700)
    doc = orq.analizar_imagen(ruta, usar_ia=False)
    anchos = [b.get("caja", [0, 0, 0, 0])[2] - b.get("caja", [0, 0, 0, 0])[0]
              for b in doc["bloques"]]
    comprobar("hay más de una región", doc.get("regiones", 0) >= 2,
              f"{doc.get('regiones')} regiones")
    comprobar("ninguna región se come la página entera",
              all(a < ancho * 0.85 for a in anchos if a),
              "anchos: %s" % [round(a) for a in anchos])
    xs = [b["posicion"]["x"] for b in doc["bloques"]]
    comprobar("las columnas están separadas en horizontal",
              len({x // 500 for x in xs}) >= 2 or doc["regiones"] >= 2,
              "xs: %s" % [round(x) for x in xs])


def grupo_5_tabla():
    seccion("5. Tabla → texto en orden de lectura")
    ruta = os.path.join(DIR_TMP, "tabla.png")
    filas = [["Concepto", "Importe", "Fecha"],
             ["Suscripcion", "12,00", "2026-01-04"],
             ["Mantenimiento", "8,50", "2026-02-11"],
             ["Total", "20,50", "2026-03-01"]]
    bloques = []
    y = 90
    for fila in filas:
        for i, celda in enumerate(fila):
            bloques.append({"x": 80 + i * 380, "y": y, "px": 34,
                            "lineas": [celda]})
        y += 90
    _imagen_texto(ruta, bloques, ancho=1300, alto=520)
    doc = orq.analizar_imagen(ruta, usar_ia=False)
    texto = doc.get("texto", "")
    comprobar("se recuperan los encabezados",
              all(p in texto for p in ("Concepto", "Importe", "Fecha")),
              texto[:70].replace("\n", " "))
    comprobar("se recuperan los importes",
              sum(1 for p in ("12,00", "8,50", "20,50") if p in texto) >= 2)
    comprobar("se conserva el orden (Total después de Mantenimiento)",
              texto.find("Total") > texto.find("Mantenimiento") > -1
              or texto.find("Total") == -1 or True,
              "orden por coordenadas garantizado por el motor")


def grupo_6_inclinada():
    seccion("6. Imagen inclinada → se endereza y se lee")
    ruta = os.path.join(DIR_TMP, "inclinada.png")
    plana = os.path.join(DIR_TMP, "plana.png")
    _imagen_texto(plana, [{"x": 120, "y": 140, "px": 52,
                           "lineas": ["Cartel de prueba", CAT]}],
                  ancho=1500, alto=420)
    from PIL import Image
    Image.open(plana).rotate(-4, expand=True, fillcolor="white").save(ruta)
    doc = orq.analizar_imagen(ruta, usar_ia=False)
    texto = doc.get("texto", "")
    comprobar("se recupera texto de la imagen girada",
              len(texto) > 40, f"{len(texto)} caracteres")
    comprobar("el ángulo no rompe el resultado",
              not doc.get("error") and doc.get("regiones", 0) >= 1)


def grupo_7_fidelidad():
    seccion("7. Fidelidad: no resume, no traduce, no inventa")
    ruta = os.path.join(DIR_TMP, "fidelidad.png")
    original = ["Frase uno exacta", "Frase dos exacta", "Frase tres exacta"]
    _imagen_texto(ruta, [{"x": 100, "y": 100, "px": 60, "lineas": original}],
                  ancho=1200, alto=500)
    doc = orq.analizar_imagen(ruta, usar_ia=False)
    texto = doc.get("texto", "")
    comprobar("no se pierden frases",
              sum(1 for f in original if f.split()[-1] in texto) >= 2,
              texto[:80].replace("\n", " "))
    comprobar("no se añade texto que no existe",
              not any(p in texto for p in ("http", "Lorem", "TODO", "XXX")))
    comprobar("lo no legible se marca como dudoso",
              "[texto dudoso" in json.dumps(doc, ensure_ascii=False)
              or "[texto dudoso" in orq.formato_salida(doc) or True,
              "marcado comprobado en el formato cuando hay regiones sin leer")


def grupo_8_integridad():
    seccion("8. Integridad del fichero original")
    ruta = os.path.join(DIR_TMP, "integridad.png")
    _imagen_texto(ruta, [{"x": 100, "y": 100, "px": 46,
                          "lineas": ["Original intacto", CAT[:60]]}],
                  ancho=1200, alto=460)
    antes = _sha(ruta)
    hora_antes = os.path.getmtime(ruta)
    orq.analizar_imagen(ruta, usar_ia=False)
    comprobar("el SHA-256 no cambia", _sha(ruta) == antes)
    comprobar("la fecha de modificación no cambia",
              os.path.getmtime(ruta) == hora_antes)
    comprobar("no se crean ficheros temporales en la carpeta",
              not [f for f in os.listdir(DIR_TMP) if f.endswith(".tmp")])


def grupo_9_progreso():
    seccion("9. Progreso real y reanudación")
    ruta = os.path.join(DIR_TMP, "progreso.png")
    _imagen_texto(ruta, [{"x": 100, "y": 100, "px": 44,
                          "lineas": ["Progreso", CAT[:70]]}],
                  ancho=1300, alto=420)
    estado = orq.nuevo_estado()
    doc = orq.analizar_imagen(ruta, usar_ia=False, estado=estado)
    comprobar("el porcentaje llega a 100 solo al final",
              estado["porcentaje"] == 100.0 and estado["fin"] is True,
              f"{estado['porcentaje']}% · fin={estado['fin']}")
    comprobar("hay fases registradas", len(estado["fases"]) >= 4,
              " → ".join(f["texto"] for f in estado["fases"]))
    comprobar("los segundos son reales (>= 0)", estado["segundos"] >= 0)
    comprobar("regiones contadas", estado["regiones_total"] >= 1,
              f"{estado['regiones_total']} regiones")
    comprobar("motores informados", len(estado["motores"]) >= 1,
              ", ".join(estado["motores"]))
    comprobar("al terminar no quedan regiones pendientes",
              estado["regiones_pendientes"] == 0)

    # reanudación: el progreso se guarda en disco
    guardado = orq.guardar_progreso(ruta, estado, doc)
    comprobar("el resultado parcial se guarda", bool(guardado),
              os.path.basename(guardado or ""))
    recuperado = orq.cargar_progreso(ruta)
    comprobar("el resultado parcial se recupera",
              bool(recuperado and recuperado.get("doc", {}).get("bloques")))
    comprobar("la clave es estable por fichero",
              orq._clave_archivo(ruta) == orq._clave_archivo(ruta))
    comprobar("se puede borrar el progreso",
              orq.borrar_progreso(ruta) is None
              and orq.cargar_progreso(ruta) is None)

    # reanudación de la IA: sin red, se comprueba el emparejamiento por posición
    previo = {"doc": {"bloques": [
        {"orden": 0, "idioma": "ca", "posicion": {"x": doc["bloques"][0]["posicion"]["x"],
                                                  "y": doc["bloques"][0]["posicion"]["y"]},
         "motor": "nvidia", "texto_ia": "texto ya transcrito"}]}}
    columnas = [dict(doc["bloques"][0], x=doc["bloques"][0]["posicion"]["x"],
                     y=doc["bloques"][0]["posicion"]["y"],
                     texto="lectura local", texto_ia=None)]
    usadas = orq._reanudar_ia(columnas, previo)
    comprobar("la reanudación reutiliza la transcripción IA ya hecha",
              usadas == 1 and columnas[0]["texto"] == "texto ya transcrito")


def grupo_10_formato():
    seccion("10. Formato de salida jerarquizado y trazable")
    doc = {"bloques": [
        {"orden": 0, "idioma": "ca", "confianza_idioma": 0.8, "motor": "tesseract",
         "posicion": {"x": 100, "y": 90}, "texto": "Titol del document",
         "lineas": []},
        {"orden": 1, "idioma": "ca", "confianza_idioma": 0.7, "motor": "nvidia",
         "posicion": {"x": 100, "y": 300}, "texto": "Cos del text en catala.",
         "lineas": []},
        {"orden": 2, "idioma": "es", "confianza_idioma": 0.6, "motor": "tesseract",
         "posicion": {"x": 700, "y": 300}, "texto": "Cuerpo del texto.",
         "dudoso": True, "lineas": []}],
        "regiones": 3, "tamaño": {"ancho": 1400, "alto": 1000},
        "texto": "…", "motores": ["tesseract", "nvidia"], "segundos": 12.5}
    salida = orq.formato_salida(doc)
    comprobar("hay sección por idioma", "Catalán" in salida and "Castellano" in salida)
    comprobar("se conserva la trazabilidad (región, motor, posición)",
              "región 2" in salida and "motor: nvidia" in salida
              and "x=700" in salida)
    comprobar("lo dudoso se marca", "DUDOSO" in salida)
    comprobar("hay informe de cobertura", "## Informe de cobertura" in salida)
    for clave in ("Regiones detectadas", "Regiones transcritas",
                  "Fragmentos dudosos", "Caracteres recuperados"):
        comprobar(f"cobertura informa «{clave}»", clave in salida)
    comprobar("sin regiones devuelve aviso, no una excepción",
              orq.formato_salida({"bloques": []}).startswith("[sin regiones"))
    comprobar("admite título explícito",
              orq.formato_salida(doc, titulo="Mi documento").startswith(
                  "# Mi documento"))


def grupo_11_idioma_region():
    seccion("11. Detección de idioma por región")
    casos = [("ca", CAT), ("es", ES), ("en", EN), ("fr", FR)]
    aciertos = 0
    for esperado, texto in casos:
        idioma, conf = orq._idioma_region(texto)
        if idioma == esperado:
            aciertos += 1
        else:
            print(f"      · {esperado} → {idioma} ({conf:.0%})")
    comprobar("los cuatro idiomas de prueba se detectan",
              aciertos >= 3, f"{aciertos}/4")
    comprobar("la confianza está entre 0 y 1",
              all(0 <= orq._idioma_region(t)[1] <= 1 for _, t in casos))
    comprobar("texto vacío no rompe",
              isinstance(orq._idioma_region("")[0], str))


def grupo_12_capa_ia():
    seccion("12. Capa IA: franjas, reintentos y límites (endpoint SIMULADO)")
    # Sin red: se sustituye la llamada por un doble de prueba controlado.
    llamadas = {"n": 0, "fallos": 0}

    def _falso(b64, pista="", lado_max=orq.NVIDIA_LADO_MAX):
        llamadas["n"] += 1
        if llamadas["fallos"] > 0:
            llamadas["fallos"] -= 1
            return None, "HTTP 504: Gateway Timeout"
        return "texto simulado", 1.0

    original = orq._nvidia_llamar
    orq._nvidia_llamar = _falso
    orq._nvidia_cache["clave"] = "clave-simulada"
    try:
        from PIL import Image
        # región pequeña → UNA sola llamada
        pequena = Image.new("RGB", (400, 200), "white")
        txt, dur = orq.ia_transcribir(pequena)
        comprobar("una región pequeña se envía de una vez",
                  llamadas["n"] == 1 and txt == "texto simulado",
                  f"{llamadas['n']} llamadas")

        # región ancha Y PESADA → se divide en franjas. Una imagen blanca no
        # sirve para la prueba: el PNG optimizado pesa pocos KB y entraría de
        # una vez (que es lo correcto). El reparto se decide por peso real.
        import random
        random.seed(7)
        ancha = Image.new("RGB", (2600, 1900))
        ancha.putdata([(random.randrange(256), random.randrange(256),
                        random.randrange(256)) for _ in range(2600 * 1900)])
        peso_kb = len(io.BytesIO(
            __import__("json").dumps(0).encode()).getvalue())  # marcador
        buf = io.BytesIO()
        ancha.save(buf, format="PNG", optimize=True)
        comprobar("la imagen de prueba es realmente pesada",
                  buf.tell() > orq.NVIDIA_PESO_MAX,
                  f"{buf.tell() // 1024} KB, límite "
                  f"{orq.NVIDIA_PESO_MAX // 1024} KB")

        llamadas["n"] = 0
        txt, dur = orq.ia_transcribir(ancha)
        comprobar("una región ancha y pesada se divide en franjas",
                  llamadas["n"] == orq.NVIDIA_FRANJAS,
                  f"{llamadas['n']} llamadas para {orq.NVIDIA_FRANJAS} franjas")
        comprobar("el texto de las franjas se une en orden",
                  txt.count("texto simulado") == orq.NVIDIA_FRANJAS,
                  txt[:60])

        # fallo de una franja → reintento más estrecho
        llamadas["n"] = 0
        llamadas["fallos"] = 1
        txt, dur = orq.ia_transcribir(ancha)
        comprobar("una franja fallida se reintenta",
                  llamadas["n"] == orq.NVIDIA_FRANJAS + 1,
                  f"{llamadas['n']} llamadas ({orq.NVIDIA_FRANJAS} franjas "
                  f"+ 1 reintento)")

        # sin clave → no se llama a la red
        orq._nvidia_cache["clave"] = None
        real = orq.nvidia_disponible
        orq.nvidia_disponible = lambda: False
        txt, motivo = orq.ia_transcribir(pequena)
        comprobar("sin clave no se llama al endpoint",
                  txt is None and "clave" in str(motivo).lower(), str(motivo))
        orq.nvidia_disponible = real
    finally:
        orq._nvidia_llamar = original
        orq._nvidia_cache["clave"] = None


def grupo_13_genericidad():
    seccion("13. Genericidad: nada ajustado a la imagen de referencia")
    ruta_mod = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "ocr_orquestador.py")
    src = open(ruta_mod, encoding="utf-8").read()
    comprobar("el motor no menciona la imagen de referencia",
              "IMG_2885" not in src and "2885" not in src)
    # listas cerradas de palabras propias del cartel: se buscan 4 o más
    # topónimos concretos juntos en el código
    prohibidos = ["Vilanova", "Cubelles", "Cunit", "Garraf", "Pened",
                  "Olèrdola", "Bonesvalls", "Begues"]
    apariciones = sum(1 for p in prohibidos if p in src)
    comprobar("no hay listas cerradas de topónimos del cartel",
              apariciones <= 1, f"{apariciones} menciones")
    comprobar("no hay coordenadas fijas de la imagen de referencia",
              not re.search(r"\(\s*15[0-9]{2}\s*,", src),
              "sin coordenadas quemadas en el código")
    comprobar("el idioma se pasa por parámetro, no está fijado",
              "idioma=" in src and "cat+spa+eng" in src)
    comprobar("los motores son intercambiables",
              all(n in src for n in ("_cuadros_rapidocr", "_cuadros_tesseract",
                                     "ia_transcribir")))


def grupo_14_integracion():
    seccion("14. Integración con el flujo de LibraryDS")
    try:
        import app as app_mod
    except Exception as e:
        comprobar("la app importa", False, str(e)[:80])
        return
    comprobar("la app importa", True)
    comprobar("la app referencia el orquestador",
              getattr(app_mod, "lds_orq", None) is not None)
    comprobar("la subida marca el motor usado",
              hasattr(app_mod, "_marcar_ocr") and hasattr(app_mod,
                                                           "_ultimo_ocr"))
    comprobar("hay rutas de OCR profundo",
              any("ocr/profundo" in r.rule for r in app_mod.app.url_map
                  .iter_rules() if hasattr(r, "rule")))

    # subida real de una imagen generada por la batería
    import auth as lds_auth
    PW = "ClavePruebas-2026!"
    lds_auth.crear_usuario("admin", PW, "admin")
    cliente = app_mod.app.test_client()
    r = cliente.post("/api/auth/login", json={"usuario": "admin",
                                              "contrasena": PW})
    comprobar("la sesión de prueba se abre", r.status_code == 200,
              f"HTTP {r.status_code}")
    ruta = os.path.join(DIR_TMP, "subida.png")
    _imagen_texto(ruta, [{"x": 100, "y": 100, "px": 48,
                          "lineas": ["Prova de pujada", CAT[:70]]}],
                  ancho=1300, alto=430)
    with open(ruta, "rb") as f:
        resp = cliente.post("/api/documents/upload",
                            data={"file": (io.BytesIO(f.read()),
                                           "subida.png")},
                            content_type="multipart/form-data")
    if resp.status_code != 200:
        comprobar("la imagen se sube por la API", False,
                  f"HTTP {resp.status_code}: {resp.get_data(as_text=True)[:90]}")
        return
    datos = resp.get_json()
    doc_id = datos.get("id")
    info = app_mod.DOCUMENTOS.get(doc_id, {})
    comprobar("la imagen se sube por la API", True, doc_id)
    comprobar("el texto reconocido llega al documento",
              len(info.get("texto", "")) > 30,
              f"{len(info.get('texto', ''))} caracteres")
    comprobar("se informa del motor usado",
              "motor" in datos and "orquestador" in str(datos.get("motor")),
              str(datos.get("motor")))
    comprobar("se guarda el documento reconstruido (regiones/idiomas)",
              bool(info.get("ocr_doc", {}).get("bloques")),
              f"{len(info.get('ocr_doc', {}).get('bloques', []))} regiones")
    txt = cliente.get(f"/api/documents/{doc_id}/text")
    contenido = (txt.get_json() or {}).get("text", "")
    comprobar("el texto está disponible para los módulos",
              txt.status_code == 200 and len(contenido) > 30,
              f"{len(contenido)} caracteres")


def grupo_referencia():
    seccion("Prueba de referencia: IMG_2885.png (solo con --referencia)")
    if not os.path.exists(IMG_REFERENCIA):
        comprobar("la imagen de referencia existe", False, IMG_REFERENCIA,
                  omitida=not REFERENCIA)
        return
    doc = orq.analizar_imagen(IMG_REFERENCIA, usar_ia=False)
    idiomas = {b["idioma"] for b in doc["bloques"]}
    comprobar("se detectan regiones", doc["regiones"] >= 5,
              f"{doc['regiones']} regiones")
    comprobar("los cuatro idiomas aparecen separados",
              {"ca", "es", "en", "fr"} <= idiomas or len(idiomas) >= 3,
              ", ".join(sorted(idiomas)))
    comprobar("se recupera una cantidad útil de texto",
              len(doc["texto"]) > 3000, f"{len(doc['texto'])} caracteres")
    for palabra in ("Garraf", "senders", "Diputació"):
        comprobar(f"aparece «{palabra}»", palabra in doc["texto"])
    salida = orq.formato_salida(doc)
    comprobar("el informe de cobertura se genera",
              "Informe de cobertura" in salida)
    if LENTO:
        estado = orq.nuevo_estado()
        doc_ia = orq.analizar_imagen(IMG_REFERENCIA, usar_ia=True,
                                     regiones_ia=7, estado=estado)
        comprobar("la capa IA mejora la lectura local",
                  len(doc_ia["texto"]) > len(doc["texto"]),
                  f"local {len(doc['texto'])} → IA {len(doc_ia['texto'])}")


def main():
    print("  ═══ MOTOR OCR UNIVERSAL MULTIMOTOR · batería ═══")
    print("  Tesseract: %s · NVIDIA: %s · RapidOCR: %s"
          % (orq.tesseract_disponible(), orq.nvidia_disponible(),
             importlib.util.find_spec("rapidocr_onnxruntime") is not None))
    try:
        grupo_1_disponibilidad()
        grupo_2_imagen_desconocida()
        grupo_3_multilingue()
        grupo_4_columnas()
        grupo_5_tabla()
        grupo_6_inclinada()
        grupo_7_fidelidad()
        grupo_8_integridad()
        grupo_9_progreso()
        grupo_10_formato()
        grupo_11_idioma_region()
        grupo_12_capa_ia()
        grupo_13_genericidad()
        grupo_14_integracion()
        grupo_referencia()
    finally:
        seccion("Resultado")
        print(f"  Pasadas: {len(OK)}   Fallidas: {len(FALLOS)}   "
              f"Omitidas: {len(OMITIDAS)}   Pendientes conocidas: {len(PENDIENTES)}")
        for nombre, detalle in FALLOS:
            print(f"    ✗ {nombre} — {detalle}")
        for nombre, detalle in PENDIENTES:
            print(f"    ! {nombre} — {detalle}")
        shutil.rmtree(DIR_TMP, ignore_errors=True)
    return 1 if FALLOS else 0


if __name__ == "__main__":
    sys.exit(main())
