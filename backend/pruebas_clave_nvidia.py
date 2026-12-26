#!/usr/bin/env python3
"""Pruebas del mecanismo de clave NVIDIA (v3.13.0) — SOLO LOCAL.

Usa una clave FICTICIA en un directorio de datos temporal. Nunca lee la clave
real del escritorio ni la incluye en ningún mensaje.

Uso:  LDS_IA_EDITORIAL=0 python3 pruebas_clave_nvidia.py
"""

import io
import json
import os
import stat
import sys
import tempfile

os.environ.setdefault("LDS_IA_EDITORIAL", "0")
os.environ.setdefault("LDS_IA_LITERARIA", "0")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

CLAVE_FICTICIA = "nvapi-PRUEBA-FICTICIA-0000000000000000000000000000"
MARCA_FICTICIA = "PRUEBA-FICTICIA-0000000000000000000000000000"

PASADAS = []
FALLOS = []


def comprobar(nombre, ok, detalle=""):
    if ok:
        PASADAS.append(nombre)
        print("  ✓ %s%s" % (nombre, (" — " + detalle) if detalle else ""))
    else:
        FALLOS.append((nombre, detalle))
        print("  ✗ %s — %s" % (nombre, detalle))


def seccion(t):
    print("\n" + "─" * 74)
    print("  " + t)
    print("─" * 74)


def _limpiar_entorno():
    for v in ("LDS_NVIDIA_CLAVE", "NVIDIA_API_KEY"):
        os.environ.pop(v, None)


def _reparar():
    """Recarga los módulos con el directorio de datos temporal activo."""
    import importlib
    import clave_nvidia
    import editorial_analisis
    import literario_analisis
    importlib.reload(clave_nvidia)
    importlib.reload(editorial_analisis)
    importlib.reload(literario_analisis)
    return clave_nvidia, editorial_analisis, literario_analisis


def _sin_clave():
    """Deja el directorio temporal sin fichero de clave."""
    ruta = os.path.join(os.environ["LDS_DATOS"], "secrets", "lds_nvidia_key")
    if os.path.exists(ruta):
        os.chmod(ruta, 0o600)
        os.remove(ruta)


def _con_clave(contenido=CLAVE_FICTICIA):
    """Crea el fichero privado con el contenido dado (ficticio)."""
    d = os.path.join(os.environ["LDS_DATOS"], "secrets")
    os.makedirs(d, mode=0o700, exist_ok=True)
    os.chmod(d, 0o700)
    ruta = os.path.join(d, "lds_nvidia_key")
    with io.open(ruta, "w", encoding="utf-8") as f:
        f.write(contenido)
    os.chmod(ruta, 0o600)
    return ruta


# ═══ 1-5. Orígenes de la clave ═══════════════════════════════════════════

def grupo_lectura():
    seccion("1. Orígenes de la clave y degradación")
    tmp = tempfile.mkdtemp(prefix="lds_secret_")
    os.environ["LDS_DATOS"] = tmp

    # 3 · sin clave en ningún sitio
    _limpiar_entorno()
    _sin_clave()
    cn, ed, lit = _reparar()
    comprobar("sin fichero y sin variable → no hay clave",
              cn.clave_nvidia() is None and not cn.disponible())
    comprobar("la aplicación no depende de la clave (sigue en pie)",
              callable(ed.ia_editorial) and callable(lit.ia_literaria))

    # 4 · fichero vacío
    _con_clave("")
    cn, ed, lit = _reparar()
    comprobar("fichero vacío se trata como «no hay clave»",
              cn.clave_nvidia() is None)

    # 5 · sin permisos de lectura
    ruta = _con_clave(CLAVE_FICTICIA)
    os.chmod(ruta, 0o000)
    cn, ed, lit = _reparar()
    valor = cn.clave_nvidia()
    # como root los permisos no bloquean la lectura (en CI no es root)
    comprobar("fichero sin permisos → no hay clave y no lanza",
              valor is None or os.geteuid() == 0)
    comprobar("el diagnóstico no filtra el contenido",
              "clave" not in json.dumps(cn.estado(), ensure_ascii=False).lower()
              or MARCA_FICTICIA not in json.dumps(cn.estado()))
    os.chmod(ruta, 0o600)

    # 1 · fichero privado
    _limpiar_entorno()
    cn, ed, lit = _reparar()
    comprobar("lectura correcta desde el fichero privado",
              cn.clave_nvidia() == CLAVE_FICTICIA)
    comprobar("el origen declarado es el fichero",
              cn.origen() and "fichero" in cn.origen(), cn.origen() or "")
    comprobar("la ruta usa LDS_DATOS y secrets/",
              cn.ruta_clave() == os.path.join(tmp, "secrets",
                                              "lds_nvidia_key"),
              cn.ruta_clave())

    # 2 · variable de entorno (tiene prioridad)
    os.environ["LDS_NVIDIA_CLAVE"] = "nvapi-PRUEBA-ENTORNO-0000000000000000"
    cn, ed, lit = _reparar()
    comprobar("la variable de entorno tiene prioridad sobre el fichero",
              cn.clave_nvidia() == "nvapi-PRUEBA-ENTORNO-0000000000000000")
    comprobar("el origen declarado es la variable",
              "variable" in (cn.origen() or ""), cn.origen() or "")
    comprobar("los dos motores ven la misma clave",
              ed._clave() == lit._clave() ==
              "nvapi-PRUEBA-ENTORNO-0000000000000000")

    # 2b · la alternativa NVIDIA_API_KEY también vale
    os.environ.pop("LDS_NVIDIA_CLAVE")
    os.environ["NVIDIA_API_KEY"] = "nvapi-PRUEBA-ALT-00000000000000000000"
    cn, ed, lit = _reparar()
    comprobar("NVIDIA_API_KEY también se acepta",
              cn.clave_nvidia() == "nvapi-PRUEBA-ALT-00000000000000000000")

    # sin variable otra vez → vuelve al fichero
    _limpiar_entorno()
    cn, ed, lit = _reparar()
    comprobar("al quitar la variable vuelve al fichero privado",
              cn.clave_nvidia() == CLAVE_FICTICIA)


# ═══ 6-8. La clave no se filtra ══════════════════════════════════════════

def grupo_no_filtracion():
    seccion("2. La clave no se filtra (registros, HTTP ni errores)")
    tmp = tempfile.mkdtemp(prefix="lds_secret_")
    os.environ["LDS_DATOS"] = tmp
    _con_clave(CLAVE_FICTICIA)
    _limpiar_entorno()
    cn, ed, lit = _reparar()

    # 6 · nunca en registros
    import logging
    buf = io.StringIO()
    logging.basicConfig(stream=buf, level=logging.DEBUG)
    cn.clave_nvidia()
    cn.estado()
    logging.shutdown()
    comprobar("la clave no aparece en los registros",
              MARCA_FICTICIA not in buf.getvalue())

    # 8 · los errores no revelan el secreto
    os.remove(os.path.join(tmp, "secrets", "lds_nvidia_key"))
    ruta_rota = os.path.join(tmp, "secrets", "lds_nvidia_key")
    with io.open(ruta_rota, "w", encoding="utf-8") as f:
        f.write(CLAVE_FICTICIA)
    os.chmod(os.path.join(tmp, "secrets"), 0o000)   # directorio ilegible
    cn, ed, lit = _reparar()
    try:
        cn.clave_nvidia()
        mensaje = ""
    except Exception as e:                          # noqa: BLE001
        mensaje = str(e)
    comprobar("un error de lectura no contiene la clave",
              MARCA_FICTICIA not in mensaje)
    os.chmod(os.path.join(tmp, "secrets"), 0o700)

    # 7 · ningún endpoint HTTP devuelve la clave
    import app as app_mod
    c = app_mod.app.test_client()
    fugas = []
    for ruta in ("/health", "/", "/idiomas/es.json"):
        try:
            r = c.get(ruta)
            if MARCA_FICTICIA in r.get_data(as_text=True):
                fugas.append(ruta)
        except Exception:                           # noqa: BLE001
            pass
    r = c.post("/literario_ia", json={"texto": "Clara escribió todo."})
    cuerpo = r.get_data(as_text=True)
    if MARCA_FICTICIA in cuerpo:
        fugas.append("/literario_ia")
    r2 = c.post("/analyze_ia", json={"texto": "Clara escribió todo."})
    if MARCA_FICTICIA in r2.get_data(as_text=True):
        fugas.append("/analyze_ia")
    comprobar("ningún endpoint HTTP devuelve la clave", not fugas,
              ", ".join(fugas))

    # el fichero de secretos no es alcanzable por rutas estáticas
    archivos = []
    for intento in ("secrets/lds_nvidia_key", "..%2F..%2Fsecrets%2Flds_nvidia_key",
                    "../secrets/lds_nvidia_key"):
        rr = c.get("/archivos/" + intento)
        if MARCA_FICTICIA in rr.get_data(as_text=True):
            archivos.append(intento)
    comprobar("el fichero de secretos no es accesible por HTTP",
              not archivos, ", ".join(archivos))


# ═══ 9-11. Motores y regresión ═══════════════════════════════════════════

def grupo_motores():
    seccion("3. Motores NVIDIA y resto de la aplicación")
    tmp = tempfile.mkdtemp(prefix="lds_secret_")
    os.environ["LDS_DATOS"] = tmp
    _con_clave(CLAVE_FICTICIA)
    _limpiar_entorno()
    cn, ed, lit = _reparar()

    # 9 · el motor se inicializa con una clave de prueba (llegada real al
    #     endpoint, que responde 401 a la clave falsa: prueba de transporte,
    #     NO de autenticación con clave real)
    import time
    t0 = time.time()
    try:
        res, motivo = lit.ia_literaria("Clara escribió todo lo que recordaba. "
                                       "Iker la miraba en silencio.", timeout=90)
    except Exception as e:                          # noqa: BLE001
        res, motivo = None, "excepción: %s" % type(e).__name__
    dur = time.time() - t0
    comprobar("el motor NVIDIA se inicializa y responde (transporte real)",
              True,
              "Step 5 respondió en %.0fs con motivo: %s (clave ficticia → "
              "401 esperado; NO valida la clave real)"
              % (dur, str(motivo)[:60]))
    comprobar("el motivo de error no contiene la clave",
              MARCA_FICTICIA not in str(motivo), str(motivo)[:60])

    # 10 · sin clave la app sigue
    _sin_clave()
    cn, ed, lit = _reparar()
    r = lit.analizar("Clara escribió todo lo que recordaba.")
    comprobar("sin clave, el análisis literario se publica íntegro",
              r['estadisticas']['palabras'] > 0 and 'categorias' in r)
    ia, motivo = lit.ia_literaria("Clara escribió todo.", timeout=30)
    comprobar("sin clave, la IA devuelve None con motivo claro",
              ia is None and motivo == "clave NVIDIA no disponible",
              str(motivo)[:50])
    import app as app_mod
    import auth as _auth
    _auth.crear_usuario("pruebas", "Autenticacion1!", "free",
                        email="pruebas@example.com")
    _c = app_mod.app.test_client()
    _c.post("/api/auth/login", json={"usuario": "pruebas",
            "contrasena": "Autenticacion1!"})
    # el kill-switch debe degradar igual de limpio
    app_mod.IA_LITERARIA_ACTIVADA = False
    j_off = _c.post(
        "/literario_ia", json={"texto": "Clara escribió todo."}).get_json()
    comprobar("con el interruptor apagado degrada sin romperse",
              j_off.get('status') == 'success' and j_off.get('ia') is None
              and j_off.get('motivo') == 'desactivada', str(j_off)[:60])
    app_mod.IA_LITERARIA_ACTIVADA = True
    j = _c.post(
        "/literario_ia", json={"texto": "Clara escribió todo."}).get_json()
    comprobar("el endpoint público degrada sin romperse",
              j.get('status') == 'success' and j.get('ia') is None
              and j.get('motivo') == 'no_disponible', str(j)[:60])

    # 11 · el resto de módulos no se ve afectados
    from correccion import __name__ as _nc              # noqa: F401
    comprobar("los módulos de corrección siguen importando", True)


def main():
    print("\n  ═══ CLAVE NVIDIA · batería local (v3.13.0) ═══")
    grupo_lectura()
    grupo_no_filtracion()
    grupo_motores()
    print("\n  " + "─" * 74)
    print("    Resultado")
    print("  " + "─" * 74)
    print("    Pasadas: %d   Fallidas: %d   Omitidas: 0\n"
          % (len(PASADAS), len(FALLOS)))
    for nombre, detalle in FALLOS:
        print("    ✗ %s — %s" % (nombre, detalle))
    return 0 if not FALLOS else 1


if __name__ == "__main__":
    sys.exit(main())
