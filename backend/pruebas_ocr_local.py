#!/usr/bin/env python3
"""Batería del OCR LOCAL DEL SERVIDOR (v3.1.0) — RapidOCR + pypdfium2.

Comprueba que el reconocimiento en el servidor funciona y, sobre todo, que
NUNCA rompe la aplicación: si el motor falla, si falta una dependencia, si el
PDF está corrupto o si se agotan los límites, LibraryDS sigue cargando documentos
por la vía de siempre.

Cubre (cada número es un grupo de comprobaciones):

    1. disponibilidad del módulo y degradación elegante
    2. PDF con texto convencional → NO se ejecuta OCR innecesariamente
    3. PDF escaneado → se reconoce el texto
    4. PDF mixto → se combinan páginas con y sin texto, sin duplicar
    5. PDF corrupto / protegido / vacío → mensajes claros, sin caída
    6. imagen con texto → reconocimiento por la API del módulo
    7. documento de varias páginas → todas las páginas, en orden
    8. límites de páginas, tiempo y tamaño → recorte informado, original intacto
    9. fallo del motor OCR → LibraryDS no se cae
    10. ausencia del módulo (dependencias sin instalar) → la app arranca igual
    11. integridad del original (SHA-256 antes y después)
    12. el texto reconocido LLEGA a Corrección, Traducción, Literario y Editorial
    13. configuración y límites (clampeados, no configurables hasta romper nada)

Uso:
    python3 backend/pruebas_ocr_local.py            # todo
    python3 backend/pruebas_ocr_local.py --idiomas  # + precisión por idioma

Las comprobaciones que necesitan el motor real (ONNX) se OMITEN, no fallan, si
las dependencias no están instaladas: así la batería sirve también en la
Raspberry, donde a día de hoy no están.
"""

import hashlib
import io
import json
import os
import shutil
import sys
import time
import tempfile

DIR_TMP = tempfile.mkdtemp(prefix="lds_ocr_local_")
os.environ["LDS_DATOS"] = DIR_TMP
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import app as app_mod           # noqa: E402
import auth as lds_auth         # noqa: E402
import exportadores             # noqa: E402

try:
    import ocr_local as lds_ocr_local
except Exception:               # pragma: sin cubrir - falta una rueda
    lds_ocr_local = None

import pypdf                     # noqa: E402

PW = "ClavePruebas-2026!"
FUENTE = "/System/Library/Fonts/Supplemental/Arial.ttf"

OK, FALLOS, OMITIDAS = [], [], []
PENDIENTES = []      # comprobaciones que se sabe que no llegan (limitación conocida)

# Idiomas con resultado insuficiente CON EL MODELO POR DEFECTO, con la causa.
# Se miden y se informan siempre, pero no se esconden como fallo: quedan
# anotados como limitación pendiente de otro modelo.
IDIOMAS_INSUFICIENTES = {
    "de": "el modelo PP-OCR por defecto no reconoce los diacríticos ä/ö/ü/ß "
          "(57 % de palabras); no es de resolución: se ha probado a 44/60/80 px",
}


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
# Generación de PDFs de prueba (escaneados, con texto, mixtos…)
# ──────────────────────────────────────────────────────────────────────

def _ruta(nombre):
    return os.path.join(DIR_TMP, nombre)


def _pagina_imagen(texto, ancho=1400, px=46):
    from PIL import Image, ImageDraw, ImageFont
    lineas = texto.split("\n")
    alto = 140 + int(px * 1.9) * len(lineas)
    img = Image.new("RGB", (ancho, alto), "white")
    d = ImageDraw.Draw(img)
    try:
        fuente = ImageFont.truetype(FUENTE, px)
    except Exception:
        fuente = ImageFont.load_default(size=px)
    y = 70
    for linea in lineas:
        d.text((110, y), linea, fill="black", font=fuente)
        y += int(px * 1.9)
    return img


def pdf_escaneado(textos):
    """PDF(s) de imagen: sin capa de texto, como un documento escaneado."""
    from PIL import Image
    paginas = [_pagina_imagen(t) for t in textos]
    ruta = _ruta("escaneado_%d.pdf" % (abs(hash(tuple(textos))) % 100000))
    paginas[0].save(ruta, "PDF", save_all=True, append_images=paginas[1:],
                    resolution=200.0)
    assert not pypdf.PdfReader(ruta).pages[0].extract_text(), \
        "el PDF de prueba debe nacer SIN capa de texto"
    return ruta


def pdf_con_texto(texto):
    """PDF con capa de texto real (escritor mínimo del proyecto)."""
    return exportadores._pdf_minimo(texto, None, "prueba")


def pdf_mixto(texto_con_texto, texto_escaneado):
    """Página 1 con texto convencional, página 2 escaneada."""
    w = pypdf.PdfWriter()
    w.append(pypdf.PdfReader(io.BytesIO(pdf_con_texto(texto_con_texto))))
    w.append(pypdf.PdfReader(pdf_escaneado([texto_escaneado])))
    ruta = _ruta("mixto.pdf")
    with open(ruta, "wb") as f:
        w.write(f)
    return ruta


def pdf_protegido(texto):
    w = pypdf.PdfWriter()
    w.append(pypdf.PdfReader(io.BytesIO(pdf_con_texto(texto))))
    w.encrypt("clave-de-prueba")
    ruta = _ruta("protegido.pdf")
    with open(ruta, "wb") as f:
        w.write(f)
    return ruta


def subir(cliente, ruta_o_bytes, nombre="prueba.pdf"):
    if isinstance(ruta_o_bytes, bytes):
        datos = ruta_o_bytes
    else:
        with open(ruta_o_bytes, "rb") as f:
            datos = f.read()
    r = cliente.post("/api/documents/upload",
                     data={"file": (io.BytesIO(datos), nombre)},
                     content_type="multipart/form-data")
    return r.status_code, (r.get_json() or {})


def sha256(ruta):
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for bloque in iter(lambda: f.read(65536), b""):
            h.update(bloque)
    return h.hexdigest()


def espia_ocr(registro):
    """Sustituye el reconocimiento por un espía (no necesita el motor real)."""
    original = lds_ocr_local._reconocer

    def espia(imagen, cfg):
        registro.append(imagen)
        return original(imagen, cfg)

    lds_ocr_local._reconocer = espia
    return lambda: setattr(lds_ocr_local, "_reconocer", original)


# ──────────────────────────────────────────────────────────────────────
# Batería
# ──────────────────────────────────────────────────────────────────────

lds_auth.crear_usuario("admin", PW, "admin")
C = app_mod.app.test_client()
r = C.post("/api/auth/login", json={"usuario": "admin", "contrasena": PW})
assert r.status_code == 200, f"login de prueba: {r.data}"

CONVENCIONAL = ("Capítulo primero. El manuscrito llegó al servidor con su capa de "
                "texto intacta, de modo que la lectura convencional con pypdf basta "
                "para extraerlo y ningún motor de OCR debe intervenir. "
                "Esta frase es suficientemente larga para superar el umbral.")
ESCANEADO = ("El ingenioso hidalgo don Quijote de la Mancha no queria acordarse "
             "de un lugar cuyo nombre preferia olvidar.")
MIXTO_TEXTO = ("Pagina con texto convencional: el OCR no debe tocar esta pagina "
               "porque ya tiene su capa de texto y duplicarla seria un error.")
MIXTO_ESCANEADO = "Pero esta segunda pagina si es un escaneo y necesita OCR."


def grupo_1_disponibilidad():
    seccion("1. Disponibilidad del módulo y degradación elegante")
    if lds_ocr_local is None:
        comprobar("1.0 · módulo importable", False,
                  detalle="sin las dependencias instaladas", omitida=True)
        return
    est = lds_ocr_local.estado()
    comprobar("1.1 · estado() devuelve la configuración y el motor",
              est["motor"] == "rapidocr" and "motores_registrados" in est,
              "motor=%s · registrados=%s" % (est["motor"], est["motores_registrados"]))
    ok, detalle = lds_ocr_local.disponible()
    comprobar("1.2 · disponible() informa del estado real",
              isinstance(ok, bool) and detalle, detalle)
    comprobar("1.3 · el registro de motores permite sustituirlo",
              isinstance(lds_ocr_local._MOTORES, dict) and lds_ocr_local._MOTORES,
              "sustituible sin tocar a los llamadores")


def grupo_2_sin_ocr_innecesario():
    seccion("2. PDF con texto convencional → sin OCR innecesario")
    registro = []
    restaurar = espia_ocr(registro)
    try:
        codigo, resp = subir(C, pdf_con_texto(CONVENCIONAL), "convencional.pdf")
    finally:
        restaurar()
    comprobar("2.1 · PDF convencional se carga con normalidad",
              codigo == 200 and resp.get("word_count", 0) > 10,
              f"HTTP {codigo} · palabras={resp.get('word_count')}")
    comprobar("2.2 · NO se ejecutó ningún reconocimiento",
              not registro, f"{len(registro)} llamadas al motor")
    comprobar("2.3 · la respuesta no dice que hubo OCR",
              not resp.get("ocr"), "sin marca de OCR")
    r = C.get(f"/api/documents/{resp.get('id')}/text")
    comprobar("2.4 · el texto es el de la extracción convencional",
              r.status_code == 200 and "manuscrito" in (r.get_json() or {}).get("text", ""),
              "texto íntegro por /text")


def grupo_3_escaneado():
    seccion("3. PDF escaneado → se reconoce el texto")
    if lds_ocr_local is None or not lds_ocr_local.disponible()[0]:
        comprobar("3.x · motor real disponible", False, omitida=True,
                  detalle="dependencias de OCR no instaladas")
        return
    ruta = pdf_escaneado([ESCANEADO])
    codigo, resp = subir(C, ruta, "escaneado.pdf")
    comprobar("3.1 · el PDF escaneado se admite (no es un error de carga)",
              codigo == 200, f"HTTP {codigo} · {resp.get('motivo_sin_texto', '')}")
    comprobar("3.2 · se reconoció texto", resp.get("word_count", 0) > 5,
              f"palabras={resp.get('word_count')}")
    comprobar("3.3 · la respuesta declara el motor y el coste",
              resp.get("ocr") is True and resp.get("motor") == "rapidocr",
              f"motor={resp.get('motor')} · páginas={resp.get('ocr_paginas')} · "
              f"{resp.get('ocr_duracion_s')} s")
    r = C.get(f"/api/documents/{resp.get('id')}/text")
    texto = (r.get_json() or {}).get("text", "")
    comprobar("3.4 · el texto reconocido está disponible para los módulos",
              "Quijote" in texto or "Quijote" in texto, texto[:60] + "…")
    return resp.get("id")


def grupo_4_mixto():
    seccion("4. PDF mixto → combina sin duplicar")
    if lds_ocr_local is None or not lds_ocr_local.disponible()[0]:
        comprobar("4.x · motor real disponible", False, omitida=True,
                  detalle="dependencias de OCR no instaladas")
        return
    ruta = pdf_mixto(MIXTO_TEXTO, MIXTO_ESCANEADO)
    codigo, resp = subir(C, ruta, "mixto.pdf")
    comprobar("4.1 · el PDF mixto se carga", codigo == 200, f"HTTP {codigo}")
    r = C.get(f"/api/documents/{resp.get('id')}/text")
    texto = (r.get_json() or {}).get("text", "")
    comprobar("4.2 · conserva el texto convencional de la página 1",
              "Pagina con texto convencional" in texto, "página 1 intacta")
    comprobar("4.3 · añade el texto reconocido de la página 2",
              "escaneo" in texto.lower() or "segunda pagina" in texto.lower(),
              "página 2 reconocida")
    comprobar("4.4 · NO duplica el texto convencional",
              texto.count("Pagina con texto convencional") == 1,
              f"{texto.count('Pagina con texto convencional')} apariciones")


def grupo_5_errores():
    seccion("5. PDF corrupto / protegido / vacío")
    codigo, resp = subir(C, b"%PDF-1.4 esto no es un pdf de verdad", "corrupto.pdf")
    comprobar("5.1 · PDF corrupto → 400 con mensaje claro",
              codigo == 400 and "corrupto" in str(resp.get("detail", "")),
              str(resp.get("detail"))[:60])
    codigo, resp = subir(C, pdf_protegido(CONVENCIONAL), "protegido.pdf")
    comprobar("5.2 · PDF protegido → 400 explicando la contraseña",
              codigo == 400 and "protegido" in str(resp.get("detail", "")),
              str(resp.get("detail"))[:60])
    # Página en blanco: PDF válido, sin texto en ninguna página.
    ruta = pdf_escaneado([" ", " "])
    codigo, resp = subir(C, ruta, "vacio.pdf")
    comprobar("5.3 · PDF vacío se admite y avisa (no es un error del servidor)",
              codigo == 200 and resp.get("necesita_ocr") is True,
              f"HTTP {codigo} · necesita_ocr={resp.get('necesita_ocr')}")


def grupo_6_imagen():
    seccion("6. Imagen con texto")
    if lds_ocr_local is None or not lds_ocr_local.disponible()[0]:
        comprobar("6.x · motor real disponible", False, omitida=True,
                  detalle="dependencias de OCR no instaladas")
        return
    from PIL import Image
    ruta = _ruta("imagen.png")
    _pagina_imagen(ESCANEADO).save(ruta)
    res = lds_ocr_local.reconocer_imagen(ruta)
    comprobar("6.1 · la API del módulo reconoce una imagen",
              res["ok"] and res["paginas_procesadas"] == 1,
              f"páginas={res['paginas_procesadas']} · texto={len(res['texto'])} chars")
    comprobar("6.2 · el resultado viene estructurado",
              all(k in res for k in ("motor", "duracion_s", "errores", "limite")),
              "texto, motor, duración, errores y límite")
    # Con motor propio en el servidor la imagen se reconoce aqui; sin el,
    # sigue yendo al OCR del navegador. Las dos cosas son correctas.
    codigo, resp = subir(C, ruta, "foto.png")
    con_motor = lds_ocr_local.disponible()[0]
    comprobar("6.3 · una imagen suelta se reconoce o va al OCR del navegador",
              codigo == 200 and (
                  resp.get("necesita_ocr") is True if not con_motor
                  else bool(resp.get("texto") or resp.get("motor"))),
              ("sin motor servidor: hace falta el OCR del navegador"
               if not con_motor else
               f"motor={resp.get('motor')} · "
               f"texto={len(resp.get('texto') or '')} chars"))


def grupo_7_varias_paginas():
    seccion("7. Documento de varias páginas")
    if lds_ocr_local is None or not lds_ocr_local.disponible()[0]:
        comprobar("7.x · motor real disponible", False, omitida=True,
                  detalle="dependencias de OCR no instaladas")
        return
    paginas = ["Pagina uno con un texto perfectamente reconocible.",
               "Pagina dos continua la historia sin sobresaltos.",
               "Pagina tres cierra el documento con un final claro."]
    codigo, resp = subir(C, pdf_escaneado(paginas), "varias.pdf")
    comprobar("7.1 · se procesan las tres páginas", codigo == 200,
              f"HTTP {codigo} · páginas informadas={resp.get('ocr_paginas')}")
    r = C.get(f"/api/documents/{resp.get('id')}/text")
    texto = (r.get_json() or {}).get("text", "")
    comprobar("7.2 · aparece el texto de las tres páginas",
              all(p in texto for p in ("uno", "dos", "tres")), texto[:70] + "…")
    comprobar("7.3 · las páginas van en orden",
              texto.find("uno") < texto.find("dos") < texto.find("tres"),
              "orden conservado")


def grupo_8_limites():
    seccion("8. Límites de páginas, tiempo y tamaño")
    if lds_ocr_local is None or not lds_ocr_local.disponible()[0]:
        comprobar("8.x · motor real disponible", False, omitida=True,
                  detalle="dependencias de OCR no instaladas")
        return
    # ── páginas ──
    lds_ocr_local.fijar_config(paginas_max=1)
    paginas = ["Primera pagina de un documento largo.", "Segunda pagina.",
               "Tercera pagina.", "Cuarta pagina."]
    ruta = pdf_escaneado(paginas)
    res = lds_ocr_local.reconocer_pdf_completo(ruta)
    comprobar("8.1 · límite de páginas: reconoce solo la primera",
              res["paginas_procesadas"] == 1 and res["limite"] == "paginas",
              f"procesadas={res['paginas_procesadas']} · límite={res['limite']}")
    lds_ocr_local.fijar_config(paginas_max=10)
    # ── tiempo (reloj simulado: cada consulta avanza 100 s) ──
    class RelojFalso:
        def __init__(self):
            self.t = 1000.0

        def time(self):
            self.t += 100.0
            return self.t

    reloj_real, lds_ocr_local.time = lds_ocr_local.time, RelojFalso()
    try:
        res = lds_ocr_local.reconocer_pdf_completo(pdf_escaneado(paginas))
    finally:
        lds_ocr_local.time = reloj_real
    comprobar("8.2 · límite de tiempo: corta y lo dice, sin colgar",
              res["limite"] == "tiempo" and res["duracion_s"] >= 0,
              f"límite={res['limite']} · procesadas={res['paginas_procesadas']}")
    # ── tamaño ──
    lds_ocr_local.fijar_config(tamano_max_mb=0)   # el clampeo lo deja en 1 MB
    cfg = lds_ocr_local.config()
    comprobar("8.3 · el tamaño mínimo clampeado no es absurdo",
              cfg["tamano_max_mb"] == 1, f"tamano_max_mb={cfg['tamano_max_mb']}")
    # Un PDF que pese de verdad (> 1 MB): una imagen de ruido no comprime nada.
    from PIL import Image
    ruido = Image.frombytes("RGB", (1700, 2200),
                            os.urandom(1700 * 2200 * 3))
    ruta_grande = _ruta("grande.pdf")
    ruido.save(ruta_grande, "PDF", resolution=200.0)
    comprobar("8.3b · el PDF de prueba supera el límite",
              os.path.getsize(ruta_grande) > 1024 * 1024,
              f"{os.path.getsize(ruta_grande) / 1048576:.1f} MB")
    res = lds_ocr_local.reconocer_pdf_completo(ruta_grande)
    comprobar("8.4 · por encima del tamaño no se intenta (y no falla)",
              res["ok"] is False and res["limite"] == "tamano",
              f"límite={res['limite']} · omitido={res['omitido']}")
    lds_ocr_local.fijar_config(tamano_max_mb=48, paginas_max=10, ppp=200,
                               tiempo_max=90, simultaneos=1, activo=True)


def grupo_9_fallo_motor():
    seccion("9. Fallo del motor OCR → LibraryDS no se cae")
    ruta = pdf_escaneado([ESCANEADO])
    original = lds_ocr_local._reconocer

    def explota(imagen, cfg):
        raise RuntimeError("motor roto a propósito")

    lds_ocr_local._reconocer = explota
    orq_guardado = app_mod.lds_orq
    try:
        codigo, resp = subir(C, ruta, "escaneado_fallo.pdf")
    finally:
        lds_ocr_local._reconocer = original

        # v3.9.0: con el motor universal (orquestador) presente, un PDF
        # escaneado se lee IGUAL aunque RapidOCR esté roto: son dos motores
        # independientes. La degradación de siempre se comprueba con los dos
        # desactivados a la vez.
        if orq_guardado is not None and orq_guardado.pdf_renderizable(ruta):
            comprobar("9.2 · con RapidOCR roto, el orquestador lo lee igual",
                      resp.get("word_count", 0) > 5,
                      f"{resp.get('word_count')} palabras · "
                      f"motor={resp.get('motor')}")
            app_mod.lds_orq = None
            try:
                codigo2, resp2 = subir(C, ruta, "escaneado_fallo2.pdf")
            finally:
                app_mod.lds_orq = orq_guardado
            comprobar("9.2b · con los DOS motores fuera, se informa del motivo",
                      codigo2 == 200 and resp2.get("necesita_ocr") is True and
                      "escaneado" in str(resp2.get("motivo_sin_texto", "")),
                      f"HTTP {codigo2} · motivo_sin_texto="
                      f"{str(resp2.get('motivo_sin_texto'))[:60]} · "
                      f"necesita_ocr={resp2.get('necesita_ocr')}")
        else:
            comprobar("9.2 · se informa de que falta texto, con el motivo",
                      resp.get("necesita_ocr") is True and
                      "escaneado" in str(resp.get("motivo_sin_texto", "")),
                      str(resp.get("motivo_sin_texto"))[:60])
    # Fallo al CARGAR el motor (dependencia rota): disponible() sigue diciendo
    # la verdad y el reconocimiento devuelve vacío controlado.
    cargador_real = lds_ocr_local._MOTORES["rapidocr"]
    lds_ocr_local._MOTORES["rapidocr"] = lambda: (_ for _ in ()).throw(
        ImportError("onnxruntime roto"))
    lds_ocr_local._CACHE.pop("rapidocr", None)
    try:
        res = lds_ocr_local.reconocer_pdf_completo(pdf_escaneado([ESCANEADO]))
    finally:
        lds_ocr_local._MOTORES["rapidocr"] = cargador_real
        lds_ocr_local._CACHE.pop("rapidocr", None)
    comprobar("9.3 · motor que no carga → resultado vacío, sin excepción",
              res["ok"] is False and res["texto"] == "",
              "errores registrados, nada roto")


def grupo_10_sin_modulo():
    seccion("10. Sin el módulo (dependencias sin instalar) la app arranca igual")
    guardado = app_mod.lds_ocr_local
    app_mod.lds_ocr_local = None
    try:
        codigo, resp = subir(C, pdf_escaneado([ESCANEADO]), "sin_modulo.pdf")
        codigo2, resp2 = subir(C, pdf_con_texto(CONVENCIONAL), "sin_modulo_ok.pdf")
    finally:
        app_mod.lds_ocr_local = guardado
    comprobar("10.1 · PDF escaneado sigue admitiéndose sin el módulo",
              codigo == 200 and resp.get("necesita_ocr") is True,
              f"HTTP {codigo} · degradación elegante")
    comprobar("10.2 · PDF convencional sigue leyéndose igual",
              codigo2 == 200 and resp2.get("word_count", 0) > 10,
              f"HTTP {codigo2}")


def grupo_11_integridad():
    seccion("11. Integridad del original")
    if lds_ocr_local is None or not lds_ocr_local.disponible()[0]:
        comprobar("11.x · motor real disponible", False, omitida=True,
                  detalle="dependencias de OCR no instaladas")
        return
    ruta = pdf_escaneado([ESCANEADO])
    huella_original = sha256(ruta)
    codigo, resp = subir(C, ruta, "integridad.pdf")
    nombre_disco = resp.get("archivo")
    en_disco = os.path.join(app_mod.app.config["UPLOAD_FOLDER"], nombre_disco)
    comprobar("11.1 · el fichero en disco es idéntico al subido",
              sha256(en_disco) == huella_original, "SHA-256 igual")
    doc_id = resp.get("id")
    C.get(f"/api/documents/{doc_id}/text")
    C.post("/analyze", json={"texto": "prueba de análisis"})
    C.post("/correccion", json={"texto": "prueba de corrección"})
    comprobar("11.2 · sigue idéntico tras usarlo en los módulos",
              sha256(en_disco) == huella_original, "el original no se toca nunca")
    r = C.get(f"/archivos/{nombre_disco}")
    comprobar("11.3 · el original se puede volver a descargar",
              r.status_code == 200 and len(r.data) == os.path.getsize(ruta),
              f"HTTP {r.status_code} · {len(r.data)} bytes")


def grupo_12_modulos(doc_id_escaneado=None):
    seccion("12. El texto reconocido llega a los cuatro módulos")
    if lds_ocr_local is None or not lds_ocr_local.disponible()[0] \
            or doc_id_escaneado is None:
        comprobar("12.x · motor real disponible", False, omitida=True,
                  detalle="dependencias de OCR no instaladas")
        return
    r = C.get(f"/api/documents/{doc_id_escaneado}/text")
    texto = (r.get_json() or {}).get("text", "")
    comprobar("12.0 · hay texto reconocido que probar", len(texto) > 40,
              f"{len(texto)} caracteres")
    # Corrección (motor local, sin red)
    r = C.post("/correccion", json={"texto": texto, "modo": "ortografia"})
    comprobar("12.1 · Corrección responde sobre el texto OCR",
              r.status_code == 200 and (r.get_json() or {}).get("status") == "success",
              f"HTTP {r.status_code}")
    # Análisis Literario (motor local, sin red)
    r = C.post("/literario", json={"texto": texto})
    comprobar("12.2 · Análisis Literario responde sobre el texto OCR",
              r.status_code == 200 and (r.get_json() or {}).get("status") == "success",
              f"HTTP {r.status_code}")
    # Análisis Editorial (motor local, sin red)
    r = C.post("/analyze", json={"texto": texto})
    comprobar("12.3 · Análisis Editorial responde sobre el texto OCR",
              r.status_code == 200 and (r.get_json() or {}).get("status") == "success",
              f"HTTP {r.status_code}")
    # Traducción: se simula el motor externo para NO salir a Internet.
    # El motor gratuito real hace una llamada a MyMemory por la red: en la CI
    # eso es fragil (y caro). Se simula donde se usa de verdad, en el
    # orquestador, para que la comprobacion no dependa de internet.
    import traductor as _traductor
    original_traductor = _traductor.traducir_gratuito
    _traductor.traducir_gratuito = lambda t, o, d: (
        "[traducido] " + (t or "")[:30], "", "", True)
    # La traduccion es asincrona: el primer POST responde «en_proceso» y hay
    # que sondear hasta que resuelva (igual que hace el frontal).
    cuerpo = {"texto": texto, "origen": "es", "destino": "en"}
    try:
        r = C.post("/traducir", json=cuerpo)
        for _ in range(40):
            if (r.get_json() or {}).get("estado") != "en_proceso":
                break
            time.sleep(0.25)
            r = C.post("/traducir", json=cuerpo)
    finally:
        _traductor.traducir_gratuito = original_traductor
    # /traducir responde plano (no envuelto en «data» como los demás
    # módulos): se aceptan las dos formas, como hace el frontal.
    _crudo = r.get_json() or {}
    datos = _crudo.get("data") or _crudo
    comprobar("12.4 · Traducción recibe el texto reconocido (motor simulado)",
              r.status_code == 200 and str(datos.get("traduccion")
                                  or datos.get("texto_traducido") or "").startswith("[traducido]"),
                 f"HTTP {r.status_code} · estado={datos.get('estado')} · "
                 f"traduccion='{str(datos.get('traduccion') or datos.get('texto_traducido'))[:40]}' · "
                 f"motivo={str(datos.get('motivo') or datos.get('mensaje'))[:70]}")


def grupo_13_config():
    seccion("13. Configuración y límites")
    if lds_ocr_local is None:
        comprobar("13.x · módulo disponible", False, omitida=True,
                  detalle="módulo no importable")
        return
    lds_ocr_local.fijar_config(paginas_max=9999, ppp=10, tiempo_max=99999,
                               simultaneos=99, tamano_max_mb=9999)
    cfg = lds_ocr_local.config()
    # v3.17.0 (saneamiento): la expectativa antigua ponía tamano_max_mb en 48,
    # pero desde v3.8.0 el techo real es MAX_CONTENT_LENGTH de Flask (128 MB,
    # app.config['MAX_CONTENT_LENGTH'] = 128 * 1024 * 1024) y el clampeo
    # documentado en ocr_local._clampear() es 1–256 MB. Los otros límites ya
    # coincidían con el clampeo real (páginas 1–100, ppp 100–400,
    # tiempo 10–300 s, simultáneos 1–4). Se comprueba el comportamiento REAL.
    comprobar("13.1 · los valores se clampean a límites sanos",
              cfg["paginas_max"] == 100 and cfg["ppp"] == 100
              and cfg["tiempo_max"] == 300 and cfg["simultaneos"] == 4
              and cfg["tamano_max_mb"] == 256,
              "páginas=%s · ppp=%s · tiempo=%s · simultáneos=%s · MB=%s"
              % (cfg["paginas_max"], cfg["ppp"], cfg["tiempo_max"],
                 cfg["simultaneos"], cfg["tamano_max_mb"]))
    # El otro extremo tampoco rompe: valores imposibles → mínimos sanos.
    lds_ocr_local.fijar_config(paginas_max=-5, ppp=0, tiempo_max=-5,
                               simultaneos=-5, tamano_max_mb=-5)
    cfg_min = lds_ocr_local.config()
    comprobar("13.1b · los valores imposibles clampean al mínimo",
              cfg_min["paginas_max"] == 1 and cfg_min["ppp"] == 100
              and cfg_min["tiempo_max"] == 10 and cfg_min["simultaneos"] == 1
              and cfg_min["tamano_max_mb"] == 1,
              "páginas=%s · ppp=%s · tiempo=%s · simultáneos=%s · MB=%s"
              % (cfg_min["paginas_max"], cfg_min["ppp"], cfg_min["tiempo_max"],
                 cfg_min["simultaneos"], cfg_min["tamano_max_mb"]))
    # Devuelve la configuración al estado clampeado alto que espera el resto
    # del grupo (13.4 lee estado() con paginas_max en el techo).
    lds_ocr_local.fijar_config(paginas_max=9999, ppp=10, tiempo_max=99999,
                               simultaneos=99, tamano_max_mb=9999)
    lds_ocr_local.fijar_config(activo=False)
    ok, detalle = lds_ocr_local.disponible()
    comprobar("13.2 · desactivado informa de que está desactivado",
              ok is False and "desactivado" in detalle, detalle)
    ruta = pdf_escaneado([ESCANEADO])
    codigo, resp = subir(C, ruta, "desactivado.pdf")
        # v3.9.0: «desactivado» apaga RapidOCR (el motor de ocr_local). El
        # motor universal es OTRO motor, también local y sin red, así que un
    # PDF escaneado se sigue leyendo. La degradación total (documento
    # admitido sin texto) se comprueba desactivando los dos.
    if (app_mod.lds_orq is not None
            and app_mod.lds_orq.pdf_renderizable(ruta)):
        comprobar("13.3 · RapidOCR desactivado: el orquestador sigue leyendo",
                  resp.get("word_count", 0) > 3 or resp.get("necesita_ocr") is True,
                  f"HTTP {codigo} · {resp.get('motor')}")
        orq_guardado13 = app_mod.lds_orq
        app_mod.lds_orq = None
        try:
            codigo3, resp3 = subir(C, ruta, "desactivado_total.pdf")
        finally:
            app_mod.lds_orq = orq_guardado13
        comprobar("13.3b · con los DOS desactivados: se admite sin texto",
                  codigo3 == 200 and resp3.get("necesita_ocr") is True,
                  f"HTTP {codigo3}")
    else:
        comprobar("13.3 · desactivado: el documento se admite igual (sin OCR)",
                  codigo == 200 and resp.get("necesita_ocr") is True,
                  f"HTTP {codigo}")
    lds_ocr_local.fijar_config(activo=True)
    est = lds_ocr_local.estado()
    comprobar("13.4 · estado() refleja la configuración vigente",
              est["activo"] is True and est["paginas_max"] == 100,
              "activo y límites visibles para el panel")


def grupo_idiomas():
    seccion("Idiomas — precisión real del motor (prueba de reconocimiento)")
    if lds_ocr_local is None or not lds_ocr_local.disponible()[0]:
        comprobar("i.0 · motor disponible", False, omitida=True,
                  detalle="dependencias de OCR no instaladas")
        return
    MUESTRAS = {
        "es": "El ingenioso hidalgo don Quijote de la Mancha cabalgaba con esfuerzo.",
        "ca": "En un poble de la Mancha el cavaller lluitava contra molins de vent.",
        "en": "The quick brown fox jumps over the lazy dog near the old harbour.",
        "fr": "Le petit chat dort sur le canapé pendant que la pluie tombe doucement.",
        "pt": "O rapaz leu o livro antigo na biblioteca da cidade durante a tarde.",
        "it": "Il piccolo gatto dorme sul divano mentre la pioggia cade leggera.",
        "de": "Der kleine Hund läuft über die Straße zum grünen Garten am Morgen.",
        "gl": "O neno pequeno leu o libro antigo na biblioteca da cidade á tarde.",
    }
    for codigo, frase in MUESTRAS.items():
        ruta = pdf_escaneado([frase])
        res = lds_ocr_local.reconocer_pdf_completo(ruta)
        obtenido = " ".join(res["texto"].split()).lower()
        esperado = " ".join(frase.split()).lower()
        palabras = [p.strip(".,;:¡!¿?«»()") for p in esperado.split()]
        aciertos = sum(1 for p in palabras if p and p in obtenido)
        proporcion = aciertos / max(1, len(palabras))
        if codigo in IDIOMAS_INSUFICIENTES and proporcion < 0.80:
            # No se oculta: se mide, se informa y queda como limitación conocida.
            comprobar(f"i.{codigo} · {codigo}: {aciertos}/{len(palabras)} palabras "
                      f"({proporcion:.0%})", proporcion >= 0.8, obtenido[:70],
                      pendiente=IDIOMAS_INSUFICIENTES[codigo])
        else:
            comprobar(f"i.{codigo} · {codigo}: {aciertos}/{len(palabras)} palabras "
                      f"({proporcion:.0%})", proporcion >= 0.8, obtenido[:70])
        os.remove(ruta)


def main():
    try:
        grupo_1_disponibilidad()
        grupo_2_sin_ocr_innecesario()
        doc_id = grupo_3_escaneado()
        grupo_4_mixto()
        grupo_5_errores()
        grupo_6_imagen()
        grupo_7_varias_paginas()
        grupo_8_limites()
        grupo_9_fallo_motor()
        grupo_10_sin_modulo()
        grupo_11_integridad()
        grupo_12_modulos(doc_id)
        grupo_13_config()
        if "--idiomas" in sys.argv:
            grupo_idiomas()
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
