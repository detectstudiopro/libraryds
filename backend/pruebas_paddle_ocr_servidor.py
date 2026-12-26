#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Evaluación de PaddleOCR frente a Tesseract en el servidor de LibraryDS.

Misión `PADDLE-OCR-EVAL-001`. Este script es SEGURO por diseño:

  · NO sustituye Tesseract, NO toca el flujo OCR de la app, NO cambia el
    arranque ni Gunicorn, NO reinicia ni detiene nada y NO escribe en /datos.
  · Trabaja en un entorno virtual propio bajo el HOME del usuario
    (`~/lds_paddle_eval`), con temporales que se borran al terminar.
  · Se niega a seguir si el disco libre baja de 2 GB: para y lo dice.
  · Todo lo que no se pueda comprobar se declara como NO COMPROBADO.

Uso:
    python3 evaluar_paddle_servidor.py            # evaluación completa
    python3 evaluar_paddle_servidor.py --sin-paddle   # solo Tesseract (para probar)
    python3 evaluar_paddle_servidor.py --conservar    # no borra el entorno virtual

Salida: informe en pantalla y en ~/lds_paddle_eval/INFORME.txt

Códigos de salida: 0 = evaluación hecha · 1 = fallo real · 2 = NO EJECUTADA por
limitación del entorno (disco libre < 2 GB), que no es un defecto del código.
"""
import argparse
import json
import os
import re
import resource
import shutil
import subprocess
import sys
import tempfile
import time

UMBRAL_DISCO_GB = 2.0          # por debajo de esto, no se instala nada
RUTA = os.path.join(os.path.expanduser("~"), "lds_paddle_eval")
PREGUNTAS = ("¿Mejora PaddleOCR a Tesseract?")   #solo marcador de informe

# Referencias EXACTAS: el texto que se dibuja en las imágenes de prueba, para
# poder medir CER/WER sin inventar porcentajes.
TEXTOS = [
    "El senyor Ramon puja al tren de mitja tarda.",
    "Van arribar tard a l'estacio i encara van poder comprar el bitllet.",
]


def md(titulo):
    print("\n" + "=" * 70 + "\n" + titulo + "\n" + "=" * 70)


def info(t):
    print("  · " + t)


def fallo(t):
    print("  ✗ " + t)


def ok(t):
    print("  ✔ " + t)


def gigas_libres(ruta):
    u = shutil.disk_usage(ruta)
    return u.free / 1e9


def cmd(comando, tiempo=900):
    """Ejecuta un comando y devuelve (codigo, salida, error), SIN mezclar.

    Mezclarlos fue un defecto real de la primera versión: los avisos de
    Tesseract («Estimating resolution…») se colaban en el texto y el CER salía
    del 67 % siendo 0. Para MEDIR solo vale la salida limpia.
    """
    try:
        p = subprocess.run(comando, shell=isinstance(comando, str),
                           capture_output=True, text=True, timeout=tiempo)
        return p.returncode, (p.stdout or ""), (p.stderr or "")
    except Exception as e:                                  # noqa: BLE001
        return 99, "", str(e)


# ──────────────────────────────────────────────────────────────────────────────
# 0. Entorno y seguridad
# ──────────────────────────────────────────────────────────────────────────────
def entorno(informe):
    md("0. Entorno del servidor (nada se instala todavía)")
    filas = [
        ("sistema", lambda: " ".join(os.uname())),
        ("python", lambda: sys.version.split()[0]),
        ("pip", lambda: (cmd("python3 -m pip --version")[1] or "no disponible").strip().split()[1] if cmd("python3 -m pip --version")[0] == 0 else "no disponible"),
        ("cpu", lambda: "%d núcleos" % (os.cpu_count() or 0)),
        ("ram", lambda: "%.1f GB" % (int(re.search(r"(\d+)", open("/proc/meminfo").readline() or "0").group(1)) / 1e6) if os.path.exists("/proc/meminfo") else "desconocida"),
        ("disco libre", lambda: "%.2f GB en %s" % (gigas_libres(os.path.expanduser("~")), os.path.expanduser("~"))),
        ("tesseract", lambda: (cmd("tesseract --version")[1] or "no disponible").strip().splitlines()[0] if cmd("tesseract --version")[1] else "no disponible"),
        ("tesseract idiomas", lambda: (cmd("tesseract --list-langs")[1] or "").replace("\n", " ").strip()[:80]),
        ("app intacta", lambda: "versión %s" % (open("/LibraryDS-OuiHeberg/version.txt").read().strip()
                                                if os.path.exists("/LibraryDS-OuiHeberg/version.txt") else "desconocida")),
    ]
    for nombre, fn in filas:
        try:
            valor = fn()
        except Exception as e:                              # noqa: BLE001
            valor = "no comprobado (%s)" % e
        informe.append(("entorno." + nombre, valor))
        info("%-18s %s" % (nombre, valor))
    if gigas_libres(os.path.expanduser("~")) < UMBRAL_DISCO_GB:
        # v3.20.23 · no es un defecto del código: es una limitación del entorno.
        # Se dice con las palabras y el código de salida que le corresponden para
        # que nadie lo confunda con un fallo de la aplicación.
        libres = gigas_libres(os.path.expanduser("~"))
        info("LIMITACIÓN DEL ENTORNO: disco libre %.2f GB, por debajo de los "
             "%.0f GB que exige la evaluación." % (libres, UMBRAL_DISCO_GB))
        info("NO se instala nada y NO se evalúa PaddleOCR: no es un defecto del "
             "código de LibraryDS, es falta de espacio en este disco.")
        informe.append(("limitacion",
                        "disco libre %.2f GB < %.0f GB requeridos; "
                        "evaluación no ejecutada (no es un fallo del código)"
                        % (libres, UMBRAL_DISCO_GB)))
        return "disco"
    ok("disco suficiente para trabajar (se parará si baja de %.0f GB)" % UMBRAL_DISCO_GB)
    return True


# ──────────────────────────────────────────────────────────────────────────────
# 1. Imágenes de prueba sintéticas (con texto de referencia conocido)
# ──────────────────────────────────────────────────────────────────────────────
def crear_imagenes(destino):
    """Tres páginas sintéticas: limpia, ruido/gris y torcida.

    Se dibuja con Pillow con la fuente de mapa de bits incluida (no hace falta
    ninguna tipografía del sistema). El texto de referencia es el que se dibuja.
    """
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
    import random
    # Fuente incrustada de Pillow a tamaño real de documento (30 px). Con el
    # tamaño por defecto (~11 px) ni un humano lo lee: las métricas saldrían
    # falsas. Si esta Pillow es antigua y no admite tamaño, se busca una TTF.
    try:
        fuentes = [ImageFont.load_default(size=30)]
    except TypeError:                                   # noqa: E722
        fuentes = []
        for ruta in ("/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
                     "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf"):
            if os.path.exists(ruta):
                fuentes.append(ImageFont.truetype(ruta, 30))
                break
        if not fuentes:
            fuentes = [ImageFont.load_default()]
    imagenes = []
    for i, texto in enumerate(TEXTOS):
        base = Image.new("L", (1240, 420), 255)          # A4 aprox. a 150 ppp
        d = ImageDraw.Draw(base)
        y = 40
        for linea in [texto]:
            d.text((40, y), linea, fill=20, font=fuentes[0])
            y += 60
        variantes = []
        # 1. limpia
        variantes.append(("limpia", base))
        # 2. baja calidad: gris atenuado + ruido + desenfoque (escaneo mediocre)
        mala = base.copy()
        if True:
            px = mala.load()
            rnd = random.Random(7)
            for _ in range(9000):
                x = rnd.randrange(mala.width); yy = rnd.randrange(mala.height)
                px[x, yy] = rnd.choice([0, 255])
            mala = mala.filter(ImageFilter.GaussianBlur(0.6))
        variantes.append(("ruido", mala))
        # 3. torcida (escaneo inclinado)
        torcida = base.rotate(1.6, resample=Image.BICUBIC, fillcolor=255)
        variantes.append(("torcida", torcida))
        for etiqueta, img in variantes:
            ruta = os.path.join(destino, "p%d_%s.png" % (i, etiqueta))
            img.save(ruta)
            imagenes.append({"ruta": ruta, "texto": texto, "caso": etiqueta})
    return imagenes


# ──────────────────────────────────────────────────────────────────────────────
# 2. Métricas: CER y WER sobre el texto de referencia
# ──────────────────────────────────────────────────────────────────────────────
def cer(ref, hip):
    """Caracteres mal puestos por cada 100 (distancia de Levenshteín)."""
    ref, hip = ref, hip
    if not ref:
        return 0.0
    prev = list(range(len(hip) + 1))
    for i, r in enumerate(ref, 1):
        act = [i]
        for j, h in enumerate(hip, 1):
            act.append(min(prev[j] + 1, act[j - 1] + 1,
                           prev[j - 1] + (r != h)))
        prev = act
    return 100.0 * prev[-1] / len(ref)


def wer(ref, hip):
    """Palabras mal puestas por cada 100."""
    a, b = ref.split(), hip.split()
    if not a:
        return 0.0
    prev = list(range(len(b) + 1))
    for i, w in enumerate(a, 1):
        act = [i]
        for j, v in enumerate(b, 1):
            act.append(min(prev[j] + 1, act[j - 1] + 1,
                           prev[j - 1] + (w != v)))
        prev = act
    return 100.0 * prev[-1] / len(a)


def limpiar(t):
    t = t.lower()
    t = re.sub(r"[^a-zà-ÿ0-9 ]+", " ", t)
    return re.sub(r"\s+", " ", t).strip()


# ──────────────────────────────────────────────────────────────────────────────
# 3. Motores
# ──────────────────────────────────────────────────────────────────────────────
def tesseract(imagenes):
    md("3. Tesseract (el motor actual de producción)")
    resultados = []
    for img in imagenes:
        t0 = time.time()
        cod, sal, _err = cmd("tesseract %s stdout -l spa" % img["ruta"],
                             tiempo=300)
        dt = time.time() - t0
        texto = limpiar(sal)
        resultados.append({"motor": "tesseract", "caso": img["caso"],
                           "segundos": round(dt, 2), "cer": round(cer(limpiar(img["texto"]), texto), 1),
                           "wer": round(wer(limpiar(img["texto"]), texto), 1),
                           "texto": texto[:120]})
        info("tesseract  %-8s %5.2f s  CER %5.1f  WER %5.1f"
             % (img["caso"], dt, resultados[-1]["cer"], resultados[-1]["wer"]))
    return resultados


def paddle(imagenes, orden):
    md("4. PaddleOCR (PP-OCR, CPU) en el entorno aislado")
    script = os.path.join(RUTA, "_paddle.py")
    with open(script, "w", encoding="utf-8") as f:
        f.write(
            "import json, sys, time\n"
            "from paddleocr import PaddleOCR\n"
            "ocr = PaddleOCR(lang='es')\n"
            "salida = []\n"
            "for ruta in sys.argv[1:]:\n"
            "    t0 = time.time()\n"
            "    res = ocr.ocr(ruta)\n"
            "    dt = time.time() - t0\n"
            "    textos = []\n"
            "    for pagina in (res or []):\n"
            "        if isinstance(pagina, dict):\n"
            "            for t in (pagina.get('rec_texts') or []): textos.append(str(t))\n"
            "            continue\n"
            "        for linea in (pagina or []):\n"
            "            if not linea or len(linea) < 2: continue\n"
            "            caja = linea[1]\n"
            "            if isinstance(caja, (list, tuple)) and caja: textos.append(str(caja[0]))\n"
            "            elif isinstance(caja, str): textos.append(caja)\n"
            "    salida.append({'ruta': ruta, 'segundos': round(dt, 2),\n"
            "                  'texto': ' '.join(textos)})\n"
            "print('@@' + json.dumps(salida))\n")
    rutas = " ".join('"%s"' % i["ruta"] for i in imagenes)
    ram0 = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    t0 = time.time()
    cod, sal, _e = cmd(" ".join(orden + [script]) + " " + rutas, tiempo=1800)
    dt = time.time() - t0
    resultados = []
    if cod != 0:
        fallo("PaddleOCR no se pudo ejecutar: %s" % sal.strip()[-400:])
        return resultados, {"segundos_totales": round(dt, 2), "instalado": False}
    partes = sal.split("@@", 1)
    if len(partes) < 2:
        fallo("salida ilegible del motor")
        return resultados, {"segundos_totales": round(dt, 2), "instalado": True}
    datos = json.loads(partes[1].strip().splitlines()[0])
    ram = (resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss) / 1e6
    for d in datos:
        img = next(i for i in imagenes if i["ruta"] == d["ruta"])
        texto = limpiar(d["texto"])
        resultados.append({"motor": "paddleocr", "caso": img["caso"],
                           "segundos": d["segundos"],
                           "cer": round(cer(limpiar(img["texto"]), texto), 1),
                           "wer": round(wer(limpiar(img["texto"]), texto), 1),
                           "texto": texto[:120]})
        info("paddleocr %-8s %5.2f s  CER %5.1f  WER %5.1f"
             % (img["caso"], d["segundos"], resultados[-1]["cer"],
                resultados[-1]["wer"]))
    return resultados, {"segundos_totales": round(dt, 2), "instalado": True,
                        "ram_max_gb": round(max(ram, ram0 / 1e6), 2)}


# ──────────────────────────────────────────────────────────────────────────────
def instalar(venv):
    """Prepara un intérprete con PaddleOCR sin tocar el del sistema.

    Primero un entorno virtual (lo más limpio). Si el hosting no deja crearlo
    (falta `python3-venv` o está bloqueado), cae a `pip install --target` en una
    carpeta propia y se ejecuta con `PYTHONPATH`: también aísla y también se
    borra al terminar. Devuelve la orden de ejecución, o None si no se pudo.
    """
    md("2. Entorno aislado e instalación (bajo %s)" % venv)
    orden = None
    cod, sal, _e = cmd("python3 -m venv %s" % venv)
    if cod == 0:
        orden = [os.path.join(venv, "bin", "python")]
    else:
        destino = os.path.join(venv, "paquetes")
        cod2, sal2, _e2 = cmd("python3 -m pip install --quiet --no-cache-dir "
                              "--target %s paddlepaddle paddleocr" % destino,
                              tiempo=2400)
        if cod2 == 0:
            orden = ["env", "PYTHONPATH=" + destino, "python3"]
            info("sin entorno virtual: se instala con --target (igualmente aislado)")
        else:
            fallo("ni entorno virtual ni --target: %s || %s"
                  % (sal.strip()[-160:], sal2.strip()[-160:]))
            return None
    disco0 = gigas_libres(os.path.expanduser("~"))
    t0 = time.time()
    cod, sal, _e = cmd(" ".join(orden + ["-m", "pip", "install", "--quiet",
                                         "paddlepaddle", "paddleocr"]),
                       tiempo=2400)
    dt = time.time() - t0
    disco1 = gigas_libres(os.path.expanduser("~"))
    if cod != 0:
        fallo("la instalación falló (%s)" % sal.strip()[-400:])
        return False
    ok("instalado en %.0f s · disco usado %.2f GB (queda %.2f GB)"
       % (dt, disco0 - disco1, disco1))
    if disco1 < UMBRAL_DISCO_GB:
        fallo("el disco quedó por debajo de %.0f GB: se borra el entorno" % UMBRAL_DISCO_GB)
        shutil.rmtree(venv, ignore_errors=True)
        return False
    cod, sal, _e = cmd(" ".join(orden + ["-c",
        "'import paddle, paddleocr; print(paddle.__version__)'"]))
    versiones = sal.strip().splitlines()[-1] if cod == 0 else "?"
    ok("paddle %s" % versiones)
    return orden


def main():
    if os.environ.get("CI"):
        # Evaluación manual (crea venv e instala PaddleOCR): no es una
        # prueba de CI. Se declara omitida, como visión/OCR orquestador.
        print("OMITIDA en CI: evaluación manual de PaddleOCR")
        return 0
    global RUTA
    ap = argparse.ArgumentParser()
    ap.add_argument("--sin-paddle", action="store_true")
    ap.add_argument("--conservar", action="store_true")
    o = ap.parse_args()

    informe = []
    estado = entorno(informe)
    if estado is not True:
        resumir(informe, [])
        if estado == "disco":
            # Código 2 = «no ejecutada por limitación del entorno», distinto de
            # 1 (fallo real). Queda documentado aquí y en la ayuda del script.
            return 2
        return 1
    os.makedirs(RUTA, exist_ok=True)
    imagenes = crear_imagenes(RUTA)
    ok("%d imágenes de prueba creadas en %s" % (len(imagenes), RUTA))

    resultados = tesseract(imagenes)
    if not o.sin_paddle:
        venv = os.path.join(RUTA, "venv")
        orden = instalar(venv)
        if orden:
            res, met = paddle(imagenes, orden)
            resultados += res
            informe.append(("paddle", met))
            if not o.conservar:
                shutil.rmtree(venv, ignore_errors=True)
                info("entorno virtual borrado (la app y Tesseract ni se han tocado)")
        else:
            informe.append(("paddle", {"instalado": False,
                                       "motivo": "instalación no viable aquí"}))
    resumir(informe, resultados)
    return 0


def resumir(informe, resultados):
    md("RESULTADO (para copiar y pegar tal cual)")
    lineas = ["", "INFORME — evaluación PaddleOCR frente a Tesseract",
              "fecha: %s" % time.strftime("%Y-%m-%d %H:%M:%S"), ""]
    for k, v in informe:
        lineas.append("  %-22s %s" % (k, v if not isinstance(v, dict)
                                      else json.dumps(v, ensure_ascii=False)))
    if resultados:
        lineas.append("")
        lineas.append("  %-10s %-9s %7s %6s %6s" % ("motor", "caso", "tiempo",
                                                    "CER", "WER"))
        for r in resultados:
            lineas.append("  %-10s %-9s %6.2fs %5.1f %5.1f"
                          % (r["motor"], r["caso"], r["segundos"],
                             r["cer"], r["wer"]))
    texto = "\n".join(lineas)
    print(texto)
    try:
        os.makedirs(RUTA, exist_ok=True)
        with open(os.path.join(RUTA, "INFORME.txt"), "w",
                  encoding="utf-8") as f:
            f.write(texto + "\n")
        info("informe guardado en %s"
             % os.path.join(RUTA, "INFORME.txt"))
    except OSError:
        pass


if __name__ == "__main__":
    sys.exit(main())
