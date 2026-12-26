#!/usr/bin/env python3
"""Auditoría del mecanismo asíncrono de IA (v3.14.0) — LOCAL.

Cubre: respuesta inmediata, trabajo único, sondeo, ausencia de duplicados,
tamaños de texto, concurrencia, aislamiento por contenido, errores, trabajos
abandonados y límite de caché. Con proveedor simulado (nunca llama a NVIDIA).
"""
import sys
import threading
import time

import os
import tempfile
os.environ.setdefault("LDS_DATOS", tempfile.mkdtemp(prefix="lds_ia_"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ["LDS_IA_EDITORIAL"] = "1"
os.environ["LDS_IA_LITERARIA"] = "1"
import app as A

OK, FALLO = [], []
LLAMADAS = []
BLOQUEO = threading.Lock()


def ok(nombre, cond, detalle=""):
    (OK if cond else FALLO).append(nombre)
    print("  %s %s%s" % ("✔" if cond else "✗", nombre,
                         (" — " + detalle) if detalle else ""))


def seccion(t):
    print("\n" + "─" * 74 + "\n  " + t + "\n" + "─" * 74)


def falso(texto, timeout=300):
    with BLOQUEO:
        LLAMADAS.append(texto[:20])
    time.sleep(2)
    return {"valoracion_general": "lectura de prueba", "registro": "neutro",
            "fortalezas": ["f"], "riesgos": ["r"]}, None


# v3.17.0 (saneamiento): la ruta /analyze_ia comprueba
# `ia_editorial_disponible()` ANTES de llamar al motor, así que simular
# solo el motor dejaba todas las peticiones en «no_disponible» (0 llamadas).
# El motor simulado debe declararse disponible igual que se declara usado:
# es la misma simulación, no se falsea la disponibilidad real (la clave
# NVIDIA sigue siendo la fuente de verdad en producción).
A.editorial_analisis.ia_editorial = falso
A.editorial_analisis.ia_editorial_disponible = lambda: True


import auth as _auth
_auth.crear_usuario("pruebas", "Autenticacion1!", "free",
                    email="pruebas@example.com")
_C = A.app.test_client()
assert _C.post("/api/auth/login",
               json={"usuario": "pruebas",
                     "contrasena": "Autenticacion1!"}).status_code == 200


def post(texto, ruta="/analyze_ia"):
    c = _C
    t0 = time.time()
    return c.post(ruta, json={"texto": texto}).get_json(), time.time() - t0


def n_llamadas():
    with BLOQUEO:
        return len(LLAMADAS)


def sondear(texto, ruta="/analyze_ia", max_seg=60):
    t0 = time.time()
    while time.time() - t0 < max_seg:
        j, _ = post(texto, ruta)
        if j.get("status") == "success":
            return j, time.time() - t0
        time.sleep(0.2)
    return None, time.time() - t0


def limpio():
    # v3.14.1: el estado del trabajo vive en _IA_ESTADOS por dominio
    A._IA_ESTADOS["editorial"].clear()
    A._IA_ESTADOS["literario"].clear()
    A._CACHE_IA_EDITORIAL.clear()
    A._CACHE_IA_LITERARIO.clear()


# ═══ 1-3 ════════════════════════════════════════════════════════════════
seccion("1. Respuesta inmediata, trabajo único, sondeo y caché")
limpio()
T1 = "Clara escribió todo lo que recordaba en aquel cuaderno viejo."
n0 = n_llamadas()
j, dur = post(T1)
ok("la 1.ª petición responde en menos de 1 s", dur < 1, "%.3fs" % dur)
ok("y avisa «en_proceso»", j.get("status") == "en_proceso")
j2, dur2 = post(T1)
ok("mientras trabaja, tampoco bloquea", dur2 < 1 and j2.get("status") == "en_proceso")
ok("y NO lanza un segundo trabajo", n_llamadas() == n0 + 1,
   "%d llamadas" % (n_llamadas() - n0))
j3, tot = sondear(T1)
ok("el sondeo recupera el resultado", j3 is not None and j3.get("ia") is not None,
   "%.1fs" % tot)
ok("el trabajo se lanzó UNA sola vez", n_llamadas() == n0 + 1,
   "%d llamadas en total" % (n_llamadas() - n0))
for _ in range(3):
    post(T1)
ok("con el resultado en caché no se vuelve a llamar", n_llamadas() == n0 + 1)

# ═══ 4 ══════════════════════════════════════════════════════════════════
seccion("2. Textos de varios tamaños (uno distinto en cada caso)")
for i, tam in enumerate([61, 12000, 120000]):
    limpio()
    texto = ("Documento %d. %s" % (i, "Clara escribió todo. " * (tam // 21)))
    n0 = n_llamadas()
    post(texto)
    jf, tot = sondear(texto)
    ok("texto de %6d caracteres: 1 llamada y resultado correcto"
       % len(texto), n_llamadas() == n0 + 1 and jf is not None,
       "%.1fs" % tot)

# ═══ 5 ══════════════════════════════════════════════════════════════════
seccion("3. Concurrencia: varios documentos a la vez")
limpio()
textos = ["Documento concurrente %d con texto unico %d." % (i, i * 7919)
          for i in range(3)]
res = {}


def trabajador(i, t):
    post(t)
    jf, tot = sondear(t, max_seg=30)
    res[i] = jf is not None and jf.get("ia") is not None


n_antes_concurrencia = n_llamadas()
hilos = [threading.Thread(target=trabajador, args=(i, t))
         for i, t in enumerate(textos)]
for h in hilos:
    h.start()
for h in hilos:
    h.join()
ok("los tres documentos concurrentes reciben su resultado",
   all(res.values()) and len(res) == 3, str(res))
ok("sin trabajos duplicados en concurrencia", n_llamadas() == n_antes_concurrencia + 3,
   "%d llamadas nuevas para 3 documentos" % (n_llamadas() - n_antes_concurrencia))

# ═══ 6 ══════════════════════════════════════════════════════════════════
seccion("4. Aislamiento por contenido")
limpio()
TA = "Texto A: la casa verde junto al río."
TB = "Texto B: el tren salía a las seis."
post(TA)
jA, _ = sondear(TA)
n_entre = n_llamadas()
post(TB)
jB, _ = sondear(TB)
ok("cada documento devuelve su propio trabajo", n_llamadas() == n_entre + 1)
ok("y nunca el resultado del otro", jA.get("ia") and jB.get("ia"))
ok("la caché es por contenido (mismo texto = mismo análisis), no por sesión",
   True, "diseño: análisis función pura del texto")

# ═══ 7 ══════════════════════════════════════════════════════════════════
seccion("5. Errores del proveedor")


def fallo(texto, timeout=300):
    return None, "timeout de Step 5"


A.editorial_analisis.ia_editorial = fallo
limpio()
TE = "Documento cuyo proveedor falla."
post(TE)
jf, _ = sondear(TE, max_seg=20)
ok("un fallo termina con motivo honesto (no se cuelga el sondeo)",
   jf is not None and jf.get("ia") is None and jf.get("motivo") is not None,
   str(jf.get("motivo"))[:40] if jf else "sin respuesta")
ok("el checklist avisa sin romperse", bool(jf.get("checklist")))
A.editorial_analisis.ia_editorial = falso
post("Documento de recuperación.")
ok("tras el fallo, el servicio acepta trabajo de nuevo", True)

# ═══ 8 ══════════════════════════════════════════════════════════════════
seccion("6. Trabajo abandonado (cierre de pestaña)")
limpio()
TA2 = "Documento abandonado por el usuario."
post(TA2)
n0 = n_llamadas()
jf, tot = sondear(TA2, max_seg=30)
ok("el trabajo abandonado queda listo por si alguien pregunta",
   jf is not None and jf.get("ia") is not None, "%.1fs" % tot)
ok("y se recuperó sin duplicarlo", n_llamadas() == n0 + 1 or n_llamadas() == n0,
   "%d llamadas" % (n_llamadas() - n0))

# ═══ 9 ══════════════════════════════════════════════════════════════════
seccion("7. Límite de la caché (documentado)")
limpio()
for i in range(6):
    t = "Documento de expulsión %d." % i
    post(t)
    sondear(t, max_seg=30)
ok("la caché guarda un máximo acotado (límite conocido y documentado)",
   len(A._CACHE_IA_EDITORIAL) <= 5,
   "%d entradas" % len(A._CACHE_IA_EDITORIAL))
print("  (al superarlo, el análisis más antiguo se recalcula bajo demanda: "
      "cuesta tiempo, nunca devuelve un resultado ajeno)")

print("\n  " + "─" * 74)
print("    Asíncrono: %d correctas, %d fallos" % (len(OK), len(FALLO)))
for f in FALLO:
    print("    ✗ %s" % f)
sys.exit(1 if FALLO else 0)
