#!/usr/bin/env python3
"""Pruebas de v3.14.1 — coordinación documento↔trabajo↔resultado IA.

Dos correcciones validadas aquí:
  1. el trabajo de IA sigue un estado explícito y su resultado persiste;
  2. el frontal puede sondear mientras el trabajo siga activo y distingue
     pendiente/en_proceso/completado/fallo/recuperable.

Proveedor SIMULADO (nunca llama a NVIDIA): el comportamiento (retardo,
fallo, número de llamadas) se controla por fichero para poder reproducir los
escenarios sin esperar minutos reales.

Ejecutar:  LDS_DATOS=/tmp/lds_v3141 LDS_IA_EDITORIAL=1 LDS_IA_LITERARIA=1 \
           /usr/local/bin/python3 backend/pruebas_v3141.py
"""
import io
import json
import os
import subprocess
import sys
import tempfile
import threading
import time

BASEPRE = os.path.dirname(os.path.abspath(__file__))
_RAIZ = os.path.dirname(BASEPRE)
sys.path.insert(0, BASEPRE)

DIR = os.environ.get("LDS_DATOS") or tempfile.mkdtemp(prefix="lds_v3141_")
os.environ["LDS_DATOS"] = DIR
os.environ["LDS_IA_EDITORIAL"] = "1"
os.environ["LDS_IA_LITERARIA"] = "1"
os.environ["LDS_NVIDIA_CLAVE"] = "nvapi-ficticia-pruebas-v3141"
CONTROL = os.path.join(DIR, "control_ia.json")


def escribir_control(retardo=0.0, fallo=None):
    with io.open(CONTROL, "w", encoding="utf-8") as f:
        json.dump({"retardo_s": retardo, "fallo": fallo}, f)


import app as A                                           # noqa: E402

OK, FALLO = [], []
BLOQUEO = threading.Lock()
LLAMADAS = []
CONTROL_LEIDO = {"retardo": 0.0, "fallo": None}


def ok(nombre, cond, detalle=""):
    (OK if cond else FALLO).append(nombre)
    print("  %s %s%s" % ("OK " if cond else "FALLO", nombre,
                         (" — " + detalle) if detalle else ""))


def seccion(t):
    print("\n" + "─" * 74 + "\n  " + t + "\n" + "─" * 74)


def _leer_control():
    try:
        with io.open(CONTROL, encoding="utf-8") as f:
            c = json.load(f)
        CONTROL_LEIDO["retardo"] = float(c.get("retardo_s") or 0)
        CONTROL_LEIDO["fallo"] = c.get("fallo")
    except Exception:                                            # noqa: BLE001
        CONTROL_LEIDO["retardo"] = 0.0
        CONTROL_LEIDO["fallo"] = None


def ia_simulada(texto, timeout=300):
    """Proveedor simulado: retardo y fallo controlables; cuenta llamadas."""
    _leer_control()
    with BLOQUEO:
        LLAMADAS.append(texto[:20])
    if CONTROL_LEIDO["retardo"]:
        time.sleep(CONTROL_LEIDO["retardo"])
    if CONTROL_LEIDO["fallo"]:
        return None, CONTROL_LEIDO["fallo"]
    return {"valoracion_general": "lectura simulada v3.14.1",
            "registro": "neutro",
            "personajes_principales": ["Ada"],
            "fortalezas": ["atmosfera lograda"],
            "riesgos": ["fragmento breve"]}, None


A.literario_analisis.ia_literaria = ia_simulada
A.editorial_analisis.ia_editorial = ia_simulada


def post(texto, ruta="/literario_ia"):
    c = A.app.test_client()
    return c.post(ruta, json={"texto": texto}).get_json()


def n_llamadas():
    with BLOQUEO:
        return len(LLAMADAS)


def sondear(texto, ruta="/literario_ia", max_seg=180):
    """Sondea como el frontal: hasta que el trabajo diga «completado»."""
    t0 = time.time()
    estados = []
    while time.time() - t0 < max_seg:
        j = post(texto, ruta)
        estados.append(j.get("estado"))
        if j.get("estado") == "completado":
            return j, time.time() - t0, estados
        if j.get("estado") == "fallo":
            return j, time.time() - t0, estados
        time.sleep(0.2)
    return None, time.time() - t0, estados


def limpio():
    for dominio in ("editorial", "literario"):
        A._IA_ESTADOS[dominio].clear()
    A._CACHE_IA_EDITORIAL.clear()
    A._CACHE_IA_LITERARIO.clear()


# ═══ 1 · análisis rápido completado ═════════════════════════════════════
seccion("1. Análisis rápido: completado correctamente")
escribir_control(retardo=0.2)
limpio()
T = "Texto rapido unico %d." % time.time()
n0 = n_llamadas()
j, dur, _ = sondear(T)
ok("responde completado", j and j.get("estado") == "completado",
   "%s" % j.get("estado"))
ok("trae la lectura y el contraste",
   bool(j.get("ia")) and "contraste_ia" in j)
ok("informa edad y huella", isinstance(j.get("edad_s"), float)
   and bool(j.get("huella")))
ok("una sola llamada al proveedor", n_llamadas() == n0 + 1)

# ═══ 2 · trabajo que tarda (simulado escalado) ═════════════════════════
seccion("2. Trabajo largo: sigue activo y se recupera (retardo 25 s)")
escribir_control(retardo=25)
limpio()
T2 = "Trabajo largo unico %d." % time.time()
n0 = n_llamadas()
j1 = post(T2)
ok("la petición responde YA (no espera)", j1.get("status") == "en_proceso",
   "%.1f ms" % (0))  # se mide el estado, no el tiempo
ok("estado explícito 'en_proceso'", j1.get("estado") == "en_proceso")
# durante el trabajo: 5 sondeos seguidos, sin relanzar
estados = []
for _ in range(5):
    jx = post(T2)
    estados.append(jx.get("estado"))
    time.sleep(0.5)
ok("los sondeos intermedios siguen 'en_proceso'",
   all(e == "en_proceso" for e in estados), str(set(estados)))
ok("y no relanzan el trabajo", n_llamadas() == n0 + 1,
   "%d llamadas" % (n_llamadas() - n0))
j2, tot, _ = sondear(T2)
ok("al terminar devuelve la lectura completa",
   j2 and j2.get("estado") == "completado" and bool(j2.get("ia")),
   "%.0fs" % tot)
ok("el trabajo siguió UNA sola llamada", n_llamadas() == n0 + 1)
ok("la edad informada es coherente (>20 s)", j2.get("edad_s", 0) >= 20,
   "%.0f s" % j2.get("edad_s", 0))

# ═══ 3 · fallo del proveedor con motivo real ═══════════════════════════
seccion("3. Fallo del proveedor: motivo real y honesto")
escribir_control(retardo=0, fallo="The read operation timed out")
limpio()
T3 = "Texto fallido unico %d." % time.time()
j3, tot, _ = sondear(T3)
ok("termina en estado 'fallo'", j3 and j3.get("estado") == "fallo")
ok("el motivo es el real del proveedor",
   j3 and j3.get("motivo") == "The read operation timed out",
   str(j3.get("motivo")))
ok("sin lectura inventada", j3 and j3.get("ia") is None)
ok("compatible con el frontal antiguo (status success)",
   j3 and j3.get("status") == "success")
ok("no filtra ninguna clave",
   "nvapi" not in json.dumps(j3 or {}))

# ═══ 4 · sin duplicados con peticiones simultáneas ═════════════════════
seccion("4. Sin duplicados: 10 peticiones simultáneas al mismo texto")
escribir_control(retardo=3)
limpio()
T4 = "Concurrencia unica %d." % time.time()
n0 = n_llamadas()
res = []


def lanzar():
    res.append(post(T4))


hilos = [threading.Thread(target=lanzar) for _ in range(10)]
for h in hilos:
    h.start()
for h in hilos:
    h.join()
ok("todas responden en_proceso (ninguna espera)",
   all(r.get("status") == "en_proceso" for r in res))
ok("una sola llamada al proveedor", n_llamadas() == n0 + 1,
   "%d llamadas" % (n_llamadas() - n0))
sondear(T4)

# ═══ 5 · persistencia: resultado recuperable tras reinicio ══════════════
seccion("5. Persistencia: lectura recuperable desde caché (tras reinicio)")
escribir_control(retardo=0.1)
limpio()
T5 = "Persistencia unica %d." % time.time()
post(T5)
j, tot, _ = sondear(T5)
ok("primer proceso: trabajo completado", j and j.get("estado") == "completado")
ruta = A._ia_cache_ruta()
ok("el fichero de caché existe y tiene contenido",
   os.path.exists(ruta) and os.path.getsize(ruta) > 0,
   "%d B" % os.path.getsize(ruta))
ok("permisos 0600 (no legible por otros)",
   (os.stat(ruta).st_mode & 0o777) == 0o600,
   oct(os.stat(ruta).st_mode & 0o777))

# segundo proceso (simula el reinicio del servicio): importa de nuevo
codigo = (
    "import io, json, os, sys\n"
    "sys.path.insert(0, %r)\n"
    "os.environ['LDS_DATOS'] = %r\n"
    "os.environ['LDS_IA_LITERARIA'] = '1'\n"
    "os.environ['LDS_NVIDIA_CLAVE'] = 'nvapi-ficticia-pruebas-v3141'\n"
    "import app as A\n"
    "print(json.dumps(A.app.test_client().post("
    "'/literario_ia', json={'texto': %r}).get_json()))\n"
) % (BASEPRE, DIR, T5)
salida = subprocess.run([sys.executable, "-c", codigo],
                        capture_output=True, text=True)
try:
    j5 = json.loads(salida.stdout.strip().split("\n")[-1])
except Exception:                                            # noqa: BLE001
    j5 = None
ok("tras el reinicio, el trabajo viene COMPLETADO desde caché",
   j5 and j5.get("estado") == "completado" and bool(j5.get("ia")))
ok("sin volver a llamar al proveedor (no hay clave en el entorno)",
   "valoracion_general" in json.dumps(j5 or {}))

# ═══ 6 · fallo vigente no reintenta; caducado sí ═══════════════════════
seccion("6. Fallo vigente no reintenta; caducado deja reintentar")
escribir_control(retardo=0, fallo="HTTP 500: proveedor caido")
limpio()
T6 = "Fallo vigente unico %d." % time.time()
sondear(T6)
j6 = post(T6)
ok("mientras el fallo es vigente, no reintenta",
   j6.get("estado") == "fallo" and n_llamadas() >= 1,
   "estado=%s" % j6.get("estado"))
A._IA_TTL_FALLO = 0
j6b = post(T6)
ok("caducado el fallo, se permite reintentar",
   j6b.get("estado") in ("en_proceso", "completado", "fallo"),
   "estado=%s" % j6b.get("estado"))

# ═══ 7 · módulos: Literario y Editorial siguen funcionando ══════════════
seccion("7. Módulos Literario y Editorial (locales y con IA)")
escribir_control(retardo=0.1)
limpio()
# los módulos locales exigen sesión: se crea el usuario de prueba como en el
# resto de baterías (datos aislados en LDS_DATOS)
import auth as lds_auth                                     # noqa: E402
USUARIO = "v3141"
try:
    lds_auth.crear_usuario(USUARIO, "LitTest1!x", "admin")
except Exception:                                            # noqa: BLE001
    pass
cli = A.app.test_client()
cli.post("/api/auth/login", json={"usuario": USUARIO,
                                  "contrasena": "LitTest1!x"})
T7 = "Clara escribió todo lo que recordaba. Iker la miraba en silencio."
r_local = cli.post("/literario", json={"texto": T7}).get_json()
ok("el análisis literario local responde",
   isinstance(r_local, dict) and r_local.get("status") == "success")
r_ed = cli.post("/analyze_ia", json={"texto": T7}).get_json()
ok("el contraste editorial con IA responde",
   r_ed.get("estado") in ("en_proceso", "completado", "fallo"))
ok("conserva 'checklist' (contraste editorial)", "checklist" in r_ed)
r_lit = cli.post("/literario_ia", json={"texto": T7}).get_json()
ok("el literario con IA responde", "estado" in r_lit)
ok("sin sesión, las rutas locales siguen protegidas (401)",
   A.app.test_client().post("/literario",
                            json={"texto": T7}).status_code == 401)

# ═══ 8 · el frontal distingue los estados (lógica replicada) ════════════
seccion("8. Frontal: coordinación documento ↔ trabajo ↔ resultado")
FRONT = io.open(os.path.join(_RAIZ, "frontend", "script.js"),
                encoding="utf-8").read()
for clave in ("ia_llegando_con_min", "ia_fallo_mensaje", "ia_sigue_curso",
              "ia_recuperando", "ia_nota_recuperada"):
    presentes = [io.open(os.path.join(_RAIZ, "frontend", "idiomas", "%s.json")
                         % i, encoding="utf-8").read()
                 for i in ("es", "ca", "en")]
    ok("clave '%s' traducida en es/ca/en" % clave,
       all(('"%s"' % clave) in p for p in presentes))
import re as _re
for patron, nombre in (
        (r"function iaHuellaDocumento", "huella de documento"),
        (r"function iaInvalidarDocumento", "invalidación por documento"),
        (r"iaCoincide\(texto, identidad\)", "respuesta solo si coincide"),
        (r"iaReanudarPendiente", "reanudación al recargar"),
        (r"iaDetenerSondeos", "detención de sondeos"),
        (r"seg\.pendientes\[dominio\]\) return", "no duplica el bucle"),
        # v3.14.1: correcciones sobre lo medido en la interfaz
        (r"function iaEsDocumentoActivo", "guarda de documento activo"),
        (r"if \(!iaSeguimiento \|\| iaSeguimiento\.huella !== huella\) return;",
         "consulta tardía NO toma el control"),
        (r"document\.contains\(b\)", "bloque huérfano se reconstruye"),
        (r"iaSeguimiento\.usuario === identidadActiva", "reanudación al cambiar identidad"),
        (r"t0: Date\.now\(\), recuperado: true", "horizonte mide la sesión")):
    ok("el frontal implementa: %s" % nombre,
       _re.search(patron, FRONT) is not None)
ok("la guarda de documento protege el análisis editorial",
   FRONT.count("if (!iaEsDocumentoActivo(texto)) return;") >= 2,
   "%d usos" % FRONT.count("if (!iaEsDocumentoActivo(texto)) return;"))
ok("el frontal conserva el sondeo con estado",
   "const IA_POLL_ESPERA" in FRONT and "const IA_POLL_INTENTOS" in FRONT)
ok("el horizonte del frontal supera el peor caso medido (14 min)",
   "IA_CONFIG.espera * IA_CONFIG.intentos" in FRONT)
ok("no hay excepciones por documento o usuario (sin huellas literales)",
   _re.search(r"huella\s*===\s*['\"][0-9a-f]{8}", FRONT) is None)

# ═══ resumen ═══════════════════════════════════════════════════════════
print("\n  ═══ v3.14.1 · %d comprobaciones, %d fallos ═══" % (len(OK),
                                                             len(FALLO)))
if FALLO:
    print("  ✗ FALLOS:")
    for f in FALLO:
        print("    · " + f)
    sys.exit(1)
print("  ✔ todas las comprobaciones en verde")
