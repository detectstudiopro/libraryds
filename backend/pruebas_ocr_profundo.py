#!/usr/bin/env python3
"""Batería del OCR PROFUNDO (IA multimodal) integrado en la API (v3.9.0).

Comprueba el recorrido REAL: subir una imagen por la API, lanzar la pasada con
visión, seguir su progreso en segundo plano (%, fase, segundos, regiones,
motores) y comprobar que el texto del documento mejora y que Corrección,
Traducción, Literario y Editorial lo aceptan.

Tarda unos 8 minutos (la pasada de visión es real), así que se ejecuta solo
con --lento.

Uso: python3 backend/pruebas_ocr_profundo.py [--lento]

Sube una imagen por la API, lanza la pasada con visión, sigue su progreso real
(%, fase, segundos, regiones) y comprueba que el texto del documento mejora.
"""
import io
import json
import os
import sys
import tempfile
import time

DIR_TMP = tempfile.mkdtemp(prefix="lds_orqprof_")
os.environ["LDS_DATOS"] = DIR_TMP
import os as _os
sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))

import app as app_mod                  # noqa: E402
import auth as lds_auth                # noqa: E402
import ocr_orquestador as orq          # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

OK, FALLOS = [], []


def comprobar(n, ok, d=""):
    (OK if ok else FALLOS).append(n)
    print(("    ✓ " if ok else "    ✗ ") + n + ((" — " + str(d)) if d else ""))


# imagen de prueba: varias columnas e idiomas, bastante grande para que la IA
# tenga trabajo real
def imagen_prueba(ruta):
    img = Image.new("RGB", (1700, 1200), "white")
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 40)
    f2 = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 30)
    bloques = [
        (60, 60, ["PRIMERA COLUMNA · CATALA",
                  "El Garraf ofreceix una amplia xarxa de senders",
                  "i rutes que comuniquen tot el seu territori,",
                  "des de la muntanya fins a la costa marinera."]),
        (900, 60, ["SEGUNDA COLUMNA · CASTELLANO",
                   "La comarca ofrece numerosos paisajes con una",
                   "naturaleza singular y muy variada; unas vistas",
                   "espectaculares y unos rincones de gran belleza."]),
        (60, 700, ["TERCERA COLUMNA · ENGLISH",
                   "These paths can usually be followed either on",
                   "foot or by mountain bike, and many stretches",
                   "are ideally suited to horseriding."]),
        (900, 700, ["CUARTA COLUMNA · FRANCES",
                    "Le Garraf offre un vaste reseau de sentiers",
                    "et de routes desservant tout son territoire,",
                    "de la montagne jusqu'a la cote."]),
    ]
    for x, y, lineas in bloques:
        d.text((x, y), lineas[0], fill="black", font=f)
        for i, l in enumerate(lineas[1:]):
            d.text((x, y + 70 + i * 44), l, fill="black", font=f2)
    img.save(ruta, dpi=(300, 300))


if "--lento" not in sys.argv:
    print("  ═══ OCR PROFUNDO POR LA API ═══")
    print("    · OMITIDA: hace falta --lento (la pasada de visión tarda ~8 min)")
    sys.exit(0)

print("  ═══ OCR PROFUNDO POR LA API (extremo a extremo) ═══")
ruta = os.path.join(DIR_TMP, "prueba.png")
imagen_prueba(ruta)
print("    imagen: 1700x1200 · 4 columnas · 4 idiomas")

lds_auth.crear_usuario("admin", "ClaveProf-2026!", "admin")
C = app_mod.app.test_client()
r = C.post("/api/auth/login", json={"usuario": "admin",
                                    "contrasena": "ClaveProf-2026!"})
comprobar("sesión abierta", r.status_code == 200, r.status_code)

t0 = time.time()
with open(ruta, "rb") as f:
    resp = C.post("/api/documents/upload",
                  data={"file": (io.BytesIO(f.read()), "prueba.png")},
                  content_type="multipart/form-data")
print("    subida: %.1f s · HTTP %s" % (time.time() - t0, resp.status_code))
datos = resp.get_json() or {}
comprobar("subida aceptada", resp.status_code == 200, datos.get("detail"))
comprobar("el motor universal leyó la imagen",
          "orquestador" in str(datos.get("motor")), datos.get("motor"))
comprobar("se ofreció el OCR profundo", datos.get("ocr_profundo") is True,
          json.dumps({k: v for k, v in datos.items()
                      if k.startswith("ocr")}, ensure_ascii=False))
doc_id = datos.get("id")
texto_local = ((app_mod.DOCUMENTOS.get(doc_id) or {}).get("texto") or "")
print("    lectura local: %d caracteres · regiones=%s idiomas=%s"
      % (len(texto_local), datos.get("ocr_regiones"), datos.get("ocr_idiomas")))

# ── lanzar el trabajo en segundo plano ──
t0 = time.time()
r = C.post(f"/api/documents/{doc_id}/ocr/profundo")
job = r.get_json() or {}
comprobar("el trabajo se acepta", r.status_code == 200, job.get("detail"))
comprobar("el trabajo arranca en curso", job.get("en_curso") is True)
print("    lanzado en %.2f s (no bloquea)" % (time.time() - t0))

# ── seguir el progreso real ──
# v3.17.1: el horizonte fijo de 90 sondeos (900 s) se quedaba corto. La fase
# de visión con NVIDIA tarda ~2–4 min por región (medido: 5 regiones de un
# cartel 1700x1200 → 618 s sin carga, más de 900 s con el sistema cargado), y
# la batería abortaba a los 900 s con el trabajo VIVO al 87,7 %. El horizonte
# se calcula ahora sobre las regiones reales del documento (120 s por región
# + 15 min de holgura), con un mínimo de 40 min: es una prueba «--lento» por
# diseño, no una prueba de velocidad.
regiones_previstas = 5
vueltas = 0
vistos = []
limite_vueltas = max(240, regiones_previstas * 12)
while vueltas < limite_vueltas:
    r = C.get(f"/api/documents/{doc_id}/ocr/profundo")
    st = r.get_json() or {}
    e = st.get("estado") or {}
    if e:
        vistos.append(e)
        if e.get("regiones_total"):
            regiones_previstas = int(e["regiones_total"])
            limite_vueltas = max(limite_vueltas,
                                 regiones_previstas * 12)
        if vueltas % 8 == 0 or e.get("fin"):
            print("    %5.1f%% · fase %s · %s · %ss · regiones %s/%s · motores %s"
                  % (e.get("porcentaje", 0), e.get("fase"),
                     e.get("texto_fase"), e.get("segundos"),
                     e.get("regiones_hechas"), e.get("regiones_total"),
                     ",".join(e.get("motores") or []) or "—"))
    if not st.get("en_curso") or e.get("fin"):
        break
    time.sleep(10)
    vueltas += 1

comprobar("el progreso llegó al 100 % y terminó",
          bool(e.get("fin")) and e.get("porcentaje") == 100.0,
          "%s%% · fin=%s · %s s"
          % (e.get("porcentaje"), e.get("fin"), e.get("segundos")))
comprobar("el progreso informó de fase y segundos",
          any(x.get("fase") and x.get("segundos") is not None for x in vistos))
comprobar("el progreso informó de regiones",
          any(x.get("regiones_total") for x in vistos),
          "regiones totales vistas: %s"
          % [x.get("regiones_total") for x in vistos if x.get("regiones_total")][:1])
comprobar("el progreso nunca dio 100 % antes de terminar",
          all(not (x.get("porcentaje") == 100.0 and not x.get("fin"))
              for x in vistos[:-1]),
          "%d mediciones" % len(vistos))

# ── el texto del documento se actualizó con la transcripción con visión ──
r = C.get(f"/api/documents/{doc_id}/text")
texto_final = (r.get_json() or {}).get("text", "")
info = app_mod.DOCUMENTOS.get(doc_id) or {}
print("    texto local: %d → con visión: %d caracteres"
      % (len(texto_local), len(texto_final)))
comprobar("la transcripción con visión se aplicó al documento",
          len(texto_final) >= len(texto_local),
          "%d vs %d" % (len(texto_final), len(texto_local)))
comprobar("se conserva la lectura local como respaldo",
          bool(info.get("texto_local")) or not texto_local,
          "%d caracteres de respaldo" % len(info.get("texto_local") or ""))
comprobar("el documento declara OCR profundo aplicado",
          info.get("ocr_profundo") is True)
comprobar("el documento guarda las regiones del motor",
          bool(info.get("ocr_doc", {}).get("bloques")),
          "%d regiones" % len(info.get("ocr_doc", {}).get("bloques", [])))

# ── los módulos de siempre aceptan el texto ──
for nombre, ruta_api in [("Corrección", "/correccion"),
                         ("Editorial", "/analyze"),
                         ("Literario", "/literario")]:
    r = C.post(ruta_api, json={"texto": texto_final})
    comprobar(f"{nombre} acepta el texto reconocido", r.status_code == 200,
              "HTTP %s" % r.status_code)

# ── aplicar de forma explícita también funciona ──
r = C.post(f"/api/documents/{doc_id}/ocr/profundo/aplicar")
comprobar("«aplicar» devuelve el documento actualizado", r.status_code == 200,
          r.status_code)

print()
print("  Pasadas: %d · Fallidas: %d" % (len(OK), len(FALLOS)))
for f in FALLOS:
    print("    ✗ %s" % f)

# limpieza
import shutil
shutil.rmtree(DIR_TMP, ignore_errors=True)
sys.exit(1 if FALLOS else 0)
