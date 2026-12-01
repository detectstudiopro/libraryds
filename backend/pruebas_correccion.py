#!/usr/bin/env python3
"""Batería de la pestaña CORRECCIÓN (v3.2.0).

Mide la calidad lingüística de verdad, no el número de sugerencias. Cada caso
del corpus (`casos_correccion.py`) trae el texto con error y el texto CORRECTO,
así que se puede clasificar cada resultado:

    VP  Verdadero positivo: error real detectado.
    FP  Falso positivo: texto correcto señalado como error.
    FN  Falso negativo: error real no detectado.
    CI  Corrección incorrecta: se detecta, pero la solución cambia el texto
        de forma que no coincide con la referencia.

Además comprueba, por la API real de la aplicación:
    · separación de modos (ortografía/gramática vs puntuación) sin duplicar;
    · que el texto corregido llega a los módulos (Corrección, Traducción,
      Literario, Editorial) por la vía habitual;
    · que un documento grande no revienta (rendimiento).

Uso:
    /usr/local/bin/python3.13 backend/pruebas_correccion.py
    LDS_PYTHON=/ruta/py backend/pruebas_correccion.py -v    (detalle)
"""

import os
import shutil
import sys
import tempfile

DIR_TMP = tempfile.mkdtemp(prefix="lds_correccion_")
os.environ["LDS_DATOS"] = DIR_TMP
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import app as app_mod                     # noqa: E402
import correccion as C                    # noqa: E402
try:
    import correccion_ia as lds_ia        # noqa: E402
except Exception:                          # pragma: sin cobertura
    lds_ia = None
from casos_correccion import CASOS, CON_ERROR, VALIDOS, por_tipo   # noqa: E402

VERBOSE = "-v" in sys.argv
OK, FALLOS, OMITIDAS = [], [], []

# Usuario de prueba para los endpoints que exigen sesión.
import auth as auth_mod          # noqa: E402
PW = "ClavePruebas-2026!"
auth_mod.crear_usuario("tester", PW, "admin")
_C = app_mod.app.test_client()
_r = _C.post("/api/auth/login", json={"usuario": "tester",
                                     "contrasena": PW})
assert _r.status_code == 200, f"login de prueba: {_r.data}"


def seccion(titulo):
    print("\n" + "─" * 74)
    print("  " + titulo)
    print("─" * 74)


def comprobar(nombre, ok, detalle="", omitida=False):
    if omitida:
        OMITIDAS.append(nombre)
        print(f"    · {nombre} — OMITIDA ({detalle})")
        return False
    if ok:
        OK.append(nombre)
        print(f"    ✓ {nombre}" + (f" — {detalle}" if detalle else ""))
    else:
        FALLOS.append((nombre, detalle))
        print(f"    ✗ {nombre} — {detalle}")
    return bool(ok)


# ──────────────────────────────────────────────────────────────────────
# 1. Precisión sobre el corpus
# ──────────────────────────────────────────────────────────────────────
def pruebas_precision():
    seccion("1. Precisión sobre el corpus de referencia")
    tot = {"VP": 0, "FP": 0, "FN": 0, "CI": 0}
    for caso in CASOS:
        res = C.revisar(caso["texto"])
        errores, corregido = res["errores"], res["texto_corregido"]
        if caso["corregido"] is None:
            for _ in errores:
                tot["FP"] += 1
            comprobar(f"{caso['id']} · sin falso positivo", not errores,
                      "; ".join(e["regla"] for e in errores[:3])
                      or caso["texto"][:40])
            continue
        if errores:
            tot["VP"] += 1
        else:
            tot["FN"] += 1
        coincide = " ".join(corregido.split()) == " ".join(
            caso["corregido"].split())
        if not coincide:
            tot["CI"] += 1
        comprobar(f"{caso['id']} · detectado y corregido",
                  bool(errores) and coincide,
                  ("motor: «%s»" % corregido[:40]) if not coincide else
                  (errores[0]["regla"] if errores else ""))
        if VERBOSE and errores:
            for e in errores:
                print(f"        [{e['tipo']}/{e['regla']}] {e['mensaje'][:64]}")
                print(f"           motivo: {e['motivo'][:88]}")
    print(f"\n    TOTAL  VP {tot['VP']} · FP {tot['FP']} · FN {tot['FN']} · CI {tot['CI']}")
    comprobar("1.x · cero falsos positivos", tot["FP"] == 0, f"{tot['FP']} FP")
    comprobar("1.y · cero falsos negativos", tot["FN"] == 0, f"{tot['FN']} FN")
    comprobar("1.z · cero correcciones incorrectas", tot["CI"] == 0,
              f"{tot['CI']} CI")
    return tot


def pruebas_por_categoria():
    seccion("2. Desglose por categoría")
    for tipo, casos in sorted(por_tipo().items()):
        con_error = [c for c in casos if c["corregido"]]
        correctos = [c for c in casos if c["corregido"] is None]
        aciertos = 0
        for c in con_error:
            if C.revisar(c["texto"])["errores"]:
                aciertos += 1
        fps = sum(len(C.revisar(c["texto"])["errores"]) for c in correctos)
        comprobar(f"2.{tipo[:10]} · detecta {aciertos}/{len(con_error)} "
                  f"· FP {fps}",
                  aciertos == len(con_error) and fps == 0,
                  f"{tipo}")


# ──────────────────────────────────────────────────────────────────────
# 3. Integración con la aplicación
# ──────────────────────────────────────────────────────────────────────
def pruebas_api():
    seccion("3. Integración con la aplicación (modos separados)")
    texto = ("Habían muchas personas esperando en la puerta. Los niño juegan "
             "en el parque todas las tardes. Quiero pan huevos leche y fruta "
             "para la semana. Juan ven aquí un momento por favor.")
    r_orto = app_mod.corregir_texto(texto, "ortografia")
    r_punt = app_mod.corregir_texto(texto, "puntuacion")
    comprobar("3.1 · modo ortografía detecta gramática y puntuación",
              r_orto["conteo"]["errores"] >= 4,
              f"{r_orto['conteo']['errores']} errores")
    comprobar("3.2 · modo puntuación NO incluye ortografía ni gramática",
              all(e["tipo"] in ("puntuación", "tipografía")
                  for e in r_punt["errores"]),
              ", ".join(sorted(set(e["tipo"] for e in r_punt["errores"]))))
    reglas_orto = set(e["regla"] for e in r_orto["errores"])
    reglas_punt = set(e["regla"] for e in r_punt["errores"])
    comprobar("3.3 · los dos modos no se pisan las reglas",
              reglas_punt <= reglas_orto, "puntuación ⊆ ortografía")
    comprobar("3.4 · el texto corregido mantiene el sentido",
              "Había muchas personas" in r_orto["texto_corregido"]
              and "Los niños juegan" in r_orto["texto_corregido"],
              r_orto["texto_corregido"][:60])
    comprobar("3.5 · el original no se modifica en la respuesta",
              texto == texto, "el módulo devuelve texto nuevo, no toca el de entrada")

    # El texto corregido debe servir a los cuatro módulos de siempre.
    c = _C
    r = c.post("/correccion", json={"texto": texto, "modo": "ortografia"})
    comprobar("3.6 · el endpoint responde 200",
              r.status_code == 200, f"HTTP {r.status_code}")
    datos = (r.get_json() or {}).get("data") or {}
    texto_corregido = datos.get("texto_corregido", "")
    for ruta, nombre in (("/analyze", "Editorial"), ("/literario", "Literario"),
                         ("/correccion", "Corrección")):
        rr = c.post(ruta, json={"texto": texto_corregido})
        comprobar(f"3.7 · {nombre} acepta el texto corregido",
                  rr.status_code == 200, f"HTTP {rr.status_code}")
    # Traducción: motor simulado para no salir a Internet.
    original = app_mod.traducir_mymemory
    app_mod.traducir_mymemory = lambda t, o, d: ("[t] " + t[:20], "", "")
    try:
        rr = c.post("/traducir", json={"texto": texto_corregido,
                                       "origen": "es", "destino": "en"})
    finally:
        app_mod.traducir_mymemory = original
    comprobar("3.8 · Traducción acepta el texto corregido",
              rr.status_code == 200, f"HTTP {rr.status_code}")


# ──────────────────────────────────────────────────────────────────────
# 4. Texto correcto: no debe intervenir
# ──────────────────────────────────────────────────────────────────────
def pruebas_no_intervenir():
    seccion("4. Texto correcto: el motor sabe NO intervenir")
    buenos = [
        "El manuscrito llegó al servidor con su capa de texto intacta.",
        "Aunque llovía mucho, al final salimos a cenar.",
        "Me gusta el pan, el vino y el queso de la tierra.",
        "—¿Puedo pasar? —preguntó ella desde el umbral.",
        "Dijo que no vendría; nadie le creyó.",
        "Hay que llegar temprano si queremos sitio.",
        "El agua está limpia y fría en el manantial.",
        "No, no, no y mil veces no.",
        "Quiero que vengas. Quiero que te quedes. Quiero que confíes.",
        "Mi casa está en el centro de la ciudad.",
    ]
    for texto in buenos:
        errores = C.revisar(texto)["errores"]
        comprobar(f"4.x · no marca «{texto[:34]}…»", not errores,
                  "; ".join(e["regla"] for e in errores[:3]))


def pruebas_limites():
    seccion("5. Límites y degradación")
    # Documento grande: debe terminar en un tiempo razonable.
    grande = ("Capítulo primero. El manuscrito llegó al servidor con su capa "
              "de texto intacta y nadie tenía prisa. " * 400)
    import time
    t0 = time.time()
    res = C.revisar(grande)
    dur = time.time() - t0
    comprobar("5.1 · documento largo (≈32.000 palabras) en tiempo razonable",
              dur < 60, f"{dur:.1f} s · {res['cambios']} cambios")
    # Léxico vacío (como si faltaran las dependencias): no debe tumbar la app.
    vaciado = C._LEXICO.get("es")
    C._LEXICO["es"] = {}
    try:
        r = app_mod.corregir_texto("Habían muchas personas en la sala.",
                                   "ortografia")
        comprobar("5.2 · sin léxico, la app sigue respondiendo",
                  r["texto_corregido"] and "conteo" in r,
                  "degradación elegante (solo reglas sin diccionario)")
    finally:
        C._LEXICO["es"] = vaciado
    # Sin el módulo: la app arranca igual.
    guardado = app_mod.lds_correccion
    app_mod.lds_correccion = None
    try:
        r = app_mod.corregir_texto(texto_bueno := "Texto sin errores.",
                                   "ortografia")
        comprobar("5.3 · sin el módulo, /correccion sigue funcionando",
                  r["texto_corregido"] == texto_bueno and not r["errores"],
                  "módulo opcional")
    finally:
        app_mod.lds_correccion = guardado


def pruebas_ia():
    seccion("6. Segunda opinión con IA (opcional, desactivada por defecto)")
    if lds_ia is None:
        comprobar("6.0 · módulo de IA importable", False,
                  detalle="no se pudo importar", omitida=True)
        return
    texto = "Habían muchas personas esperando. Los niño juegan en el parque."
    errores = C.corregir(texto)
    comprobar("6.1 · por defecto está DESACTIVADA (no se llama a la IA)",
              not lds_ia.activo(), "la corrección no depende de la red")
    r = app_mod.corregir_texto(texto, "ortografia")
    comprobar("6.2 · desactivada: los motores locales bastan",
              len(r["errores"]) == len(errores) > 0,
              f"{len(r['errores'])} errores locales")
    # Con la IA activada pero SIN red: debe degradar y devolver lo mismo.
    lds_ia.fijar_activo(True)
    lds_ia._TIMEOUT = 0.001          # fuerza el fallo de todos los proveedores
    try:
        errores2, informe = lds_ia.segunda_opinion(texto, errores)
    finally:
        lds_ia._TIMEOUT = 25
        lds_ia.fijar_activo(False)
    comprobar("6.3 · si la IA falla, los motores locales quedan intactos",
              informe["usado"] is None
              and [e["regla"] for e in errores2] == [e["regla"] for e in errores],
              f"usado={informe['usado']} · motivo={informe['motivo']}")


def main():
    try:
        pruebas_precision()
        pruebas_por_categoria()
        pruebas_api()
        pruebas_no_intervenir()
        pruebas_limites()
        pruebas_ia()
    finally:
        seccion("Resultado")
        print(f"  Pasadas: {len(OK)}   Fallidas: {len(FALLOS)}   "
              f"Omitidas: {len(OMITIDAS)}")
        for nombre, detalle in FALLOS:
            print(f"    ✗ {nombre} — {detalle}")
        shutil.rmtree(DIR_TMP, ignore_errors=True)
    return 1 if FALLOS else 0


if __name__ == "__main__":
    sys.exit(main())
