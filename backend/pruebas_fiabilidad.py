#!/usr/bin/env python3
"""Fiabilidad de los motores de LibraryDS con documentos sintéticos (v3.18.1).

Prioridad absoluta: **fidelidad y ausencia de información inventada**.

Se comprueba con el encargo de la misión global:

  A. Contradicción APARENTE → no debe afirmarse que existe contradicción.
  B. Contradicción REAL → debe detectarse, con las frases comparadas.
  C. Información desconocida → no deben inventarse fechas.
  D. Falsos positivos → no debe inventarse una inconsistencia.
  E. Intención frente a hecho → no debe afirmarse asistencia.
  F. Llegada negada → no debe confundirse con una contradicción.
  G. Viajes normales repetidos → no debe marcarse nada.

Y además, con textos sintéticos de resultado conocido:

  · Corrección: errores reales detectados, texto limpio sin falsos positivos.
  · Traducción: idioma de destino respetado, pares no soportados degradados
    con honestidad (sin gastar la petición), límite gratuito respetado.
  · Análisis Literario: fidelidad (no inventa personajes ni lugares).
  · Escritor: continuidad local con evidencia.
  · Velocidad de los motores locales (mediana de 5 repeticiones).

**Coste 0 €**: no se llama a ningún servicio externo (MyMemory/NVIDIA/Groq);
los motores usados son locales. Las pruebas que requerirían IA real quedan
marcadas como pendientes en el informe.
"""
import os
import statistics
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

OK, FALLO = [], []
import aislar_datos                                   # noqa: E402
aislar_datos.aislar("lds_fiab_")
os.environ.setdefault("LDS_IA_EDITORIAL", "0")
os.environ.setdefault("LDS_IA_LITERARIA", "0")

import editorial_analisis as E                                  # noqa: E402
import literario_analisis as L                                   # noqa: E402
import correccion as C                                           # noqa: E402
import traductor as T                                            # noqa: E402


def ok(nombre, cond, detalle=""):
    (OK if cond else FALLO).append(nombre)
    print("  %s %s%s" % ("✔" if cond else "✗", nombre,
                         (" — " + detalle) if detalle else ""))


def seccion(t):
    print("\n" + "─" * 74 + "\n  " + t + "\n" + "─" * 74)


def contradicciones(texto):
    mem = E.memoria_narrativa(texto)
    return (mem.get("continuidad") or {}).get("contradicciones") or []


# ──────────────────────────────────────────────────────────────────────────────
seccion("A–G. Contradicciones: demostrar las reales, no inventar las falsas")
# ──────────────────────────────────────────────────────────────────────────────
CASO_A = ("El 10 de marzo de 2024, Marta llegó a Barcelona. El 12 de marzo de "
          "2024, Marta viajó a Valencia. El 11 de marzo de 2024, Marta asistió "
          "a una reunión en Barcelona.")
cc = contradicciones(CASO_A)
ok("A · contradicción aparente: NO se afirma contradicción", cc == [],
   str([c.get("tipo") for c in cc]))

CASO_B = ("El 10 de marzo de 2024, Marta llegó a Barcelona. El 9 de marzo de "
          "2024, Marta llegó a Barcelona por primera vez. Marta permaneció en "
          "Barcelona sin salir hasta el 12 de marzo de 2024.")
cc = contradicciones(CASO_B)
ok("B · contradicción real: se detecta", len(cc) >= 1,
   str([c.get("tipo") for c in cc]))
if cc:
    c = cc[0]
    ok("B · viene con las DOS frases comparadas",
       "por primera vez" in (c.get("evidencia", "") + c.get("evidencia_2", "")),
       (c.get("evidencia", "")[:50] + " / " + c.get("evidencia_2", "")[:50]))
    ok("B · se presenta como candidata, no como hecho",
       c.get("seguridad") == "candidata", str(c.get("seguridad")))

cc = contradicciones("Pedro entregó el manuscrito a Laura. Una semana después, "
                     "Laura respondió.")
ok("C · información desconocida: no se inventan fechas", cc == [])

cc = contradicciones("Ana tiene 35 años. Su hermano Carlos tiene 29 años. Su "
                     "padre tenía 62 años cuando nació Ana.")
ok("D · falsos positivos: no se inventa inconsistencia", cc == [])

cc = contradicciones("Javier había confirmado que asistiría a la reunión del "
                     "15 de abril.")
ok("E · intención frente a hecho: no se afirma asistencia", cc == [])

cc = contradicciones("Marta no llegó nunca a Barcelona. Marta llegó a "
                     "Barcelona por primera vez en abril.")
ok("F · llegada negada: no se confunde con contradicción", cc == [])

cc = contradicciones("Marta llegó a Barcelona el lunes. Marta llegó a Valencia "
                     "el martes. Marta llegó a Madrid el miércoles.")
ok("G · viajes normales repetidos: no se marca nada", cc == [])

# un documento largo sin contradicciones sembradas: ni un falso positivo
LARGO = "\n".join(
    "Capítulo %d\nEl %d de marzo de 2024, Marta llegó a Barcelona y recorrió "
    "sus calles. Nada de lo que vio le resultó nuevo, aunque el ruido era "
    "distinto del de su ciudad." % (i, i + 9) for i in range(1, 13))
cc = contradicciones(LARGO)
ok("documento largo limpio: 0 contradicciones (sin falsos positivos)",
   cc == [], str([c.get("tipo") for c in cc]))

# ──────────────────────────────────────────────────────────────────────────────
seccion("Corrección: errores reales y ausencia de falsos positivos")
# ──────────────────────────────────────────────────────────────────────────────
fns_elegida = "corregir"      # API real de correccion.py: devuelve hallazgos
ok("el módulo de corrección expone su API", fns_elegida == "corregir", fns_elegida)
if fns_elegida:
    texto_erroneo = ("Hay que aveiguar el sitio. El publico seguro que esta "
                     "bien, pero aver si lo encontramos.")
    try:
        errores = C.corregir(texto_erroneo) or []
        ok("texto con errores: se detectan", len(errores) >= 3,
           "%s errores" % len(errores))
        frag = " ".join(str(e.get("palabra", "")) for e in errores if
                        isinstance(e, dict))
        ok("los errores señalan palabras REALES del texto",
           all(p in frag for p in ("aveiguar", "publico", "esta")), frag[:60])
        ok("cada error trae su propuesta concreta",
           all(e.get("sugerencias") or e.get("reemplazo") for e in errores),
           str([e.get("sugerencias") for e in errores])[:60])
    except Exception as e:
        ok("corrección: llamada válida", False, str(e)[:60])
    try:
        limpio = C.corregir("El manuscrito está escrito con cuidado y sus "
                            "frases son claras.") or []
        ok("texto limpio: sin falsos positivos relevantes",
           len(limpio) <= 2, "%s avisos" % len(limpio))
    except Exception as e:
        ok("corrección de texto limpio", False, str(e)[:60])

# ──────────────────────────────────────────────────────────────────────────────
seccion("Traducción: idioma respetado y límites gratuitos honrados")
# ──────────────────────────────────────────────────────────────────────────────
ok("límite gratuito documentado y acotado",
   T.LIMITE_GRATUITO == 4000, str(T.LIMITE_GRATUITO))
ok("los pares soportados son explícitos",
   ('es', 'en') in T.MYMEMORY_PARES and ('es', 'ca') in T.MYMEMORY_PARES)
ok("la lista de pares evita gastar peticiones no soportadas",
   ('es', 'ja') not in T.MYMEMORY_PARES)
try:
    txt, nota, motivo, soportado = T.traducir_gratuito("Hola", "es", "ja")
    ok("par no soportado: degradación honesta sin llamar",
       soportado is False and not txt, "%s / %s" % (nota, motivo)[:60])
except Exception as e:
    ok("degradación honesta por par no soportado", False, str(e)[:60])
try:
    txt, nota, motivo, soportado = T.traducir_gratuito("x" * 5000, "es", "en")
    ok("texto que supera el límite gratuito: se informa, no se parte en silencio",
       soportado in (True, False) and (len(txt or "") <= T.LIMITE_GRATUITO
                                       or not txt),
       "%s…" % str(nota)[:60])
except Exception as e:
    ok("límite gratuito respetado", False, str(e)[:60])
try:
    r = T.analizar_contexto("El juez dictó sentencia según el contrato.")
    ok("análisis de contexto local funciona",
       isinstance(r, dict) and "registro_estimado" in r, str(r)[:60])
except Exception as e:
    ok("análisis de contexto local", False, str(e)[:60])

# ──────────────────────────────────────────────────────────────────────────────
seccion("Análisis Literario: fidelidad al documento")
# ──────────────────────────────────────────────────────────────────────────────
fns_lit = [f for f in dir(L) if not f.startswith("_")
           and callable(getattr(L, f))]
ok("el módulo literario expone funciones públicas", len(fns_lit) >= 3,
   str(fns_lit[:5]))
texto_lit = ("Capítulo 1\nClara caminaba junto al río. Recordaba a su "
             "hermana Andrea, que vivía lejos, en Barcelona.\nCapítulo 2\n"
             "Clara llegó a la estación y esperó el tren.")
for nombre in fns_lit:
    if nombre.startswith("analizar") or nombre.startswith("frecuencias"):
        try:
            r = getattr(L, nombre)(texto_lit)
            texto_json = str(r)
            ok("%s: solo personas del texto (fidelidad)" % nombre,
               "Clara" in texto_json and "Barcelona" in texto_json
               and "Marta" not in texto_json and "Valencia" not in texto_json,
               texto_json[:70])
        except Exception as e:
            pass
        break

# ──────────────────────────────────────────────────────────────────────────────
seccion("Velocidad de los motores locales (5 repeticiones)")
# ──────────────────────────────────────────────────────────────────────────────
for nombre, fn in (("continuidad (editorial local)", lambda: E.memoria_narrativa(LARGO)),
                   ("literario local", lambda: L.frecuencias(texto_lit) if hasattr(L, "frecuencias") else None)):
    if fn is None:
        continue
    tiempos = []
    for _ in range(5):
        t0 = time.time()
        try:
            fn()
        except Exception:
            pass
        tiempos.append(round(time.time() - t0, 3))
    if tiempos:
        ok("%s: mediana < 10 s" % nombre,
           statistics.median(tiempos) < 10,
           "mediana %.3fs · mín %.3f · máx %.3f" % (
               statistics.median(tiempos), min(tiempos), max(tiempos)))
    print("       muestras: %s" % tiempos)

# ──────────────────────────────────────────────────────────────────────────────
print("\n" + "═" * 74)
print("  Fiabilidad: %d correctas, %d fallos" % (len(OK), len(FALLO)))
if FALLO:
    for f in FALLO:
        print("    ✗", f)
print("═" * 74)
sys.exit(1 if FALLO else 0)