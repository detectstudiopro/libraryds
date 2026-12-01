#!/usr/bin/env python3
"""Medición de FIABILIDAD del Análisis Editorial (v3.10.0) con metodología FP/FN.

La fiabilidad NO se mide con «porcentaje de tests pasados»: se mide contra la
VERDAD DE CAMPO de cada manuscrito —contada con inspección independiente
(grep/lectura), no con el motor— y clasificando cada predicción del motor como:

    CIERTO  → el motor afirma lo que la verdad de campo confirma (TP o TN)
    FP      → el motor afirma algo que la verdad de campo desmiente
    FN      → la verdad de campo tiene algo que el motor no detecta

Fiabilidad = CIERTOS / TOTAL de predicciones (por manuscrito y global).

Manuscritos (verdad de campo verificada antes de esta ejecución):
  A · «Los cuatro vértices del corazón: El salto» (~80.000 palabras)
      28 encabezados reales (Prólogo + Capítulo 1..27), personajes reales
      Andrea/Clara/Marc/Laura/Pep/Marina/Xuan Lee, «Spain» NO es personaje
      (es un país en comentarios deportivos), 1.040 líneas de diálogo con raya,
      frases repetidas «—Lo sé.» ×4 y «—No.» ×3.
  B · DetectStudio_documento_prueba_errores_20_paginas
      20 capítulos, Andrea y Clara como personajes, 60 líneas de diálogo,
      varias frases repetidas ×10 (prueba deliberada de repeticiones).
  C · documento.docx (manuscrito Vega/Iker)
      6 capítulos, Iker y Vega como personajes, 34 líneas de diálogo,
      ninguna frase repetida 3 veces o más (máximo ×2).

Uso:  LDS_IA_EDITORIAL=0 python3 medir_fiabilidad_editorial.py
"""

import os
import re
import sys
import tempfile

import aislar_datos                                              # noqa: E402
DIR_TMP = aislar_datos.aislar("lds_fiab_")
os.environ.setdefault("LDS_IA_EDITORIAL", "0")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import app as A                      # noqa: E402

NOVELA = "/tmp/lds_doc_4_vertices_KDP.txt"
DIEZ = "/tmp/lds_doc20.txt"
VEGA = "/tmp/lds_doc_documento.txt"

# ── verdad de campo (inspección independiente, NO el motor) ──────────────
VERDAD = {
    "A": {
        "ruta": NOVELA,
        "capitulos": 28,                 # Prólogo + 27 capítulos (grep)
        "personajes_reales": ["Andrea", "Clara", "Marc", "Laura", "Pep",
                              "Marina"],
        "no_personajes": ["Spain"],      # país en comentarios deportivos
        "lineas_dialogo_min": 1000,      # 1.040 líneas que empiezan con raya
        "frases_repetidas_min": 2,       # «—Lo sé.» ×4, «—No.» ×3
        "frases_repetidas_max": 6,       # margen: *** y rótulos no cuentan
        "capitulos_con_indice": True,    # el libro incluye índice con pág. N
    },
    "B": {
        "ruta": DIEZ,
        "capitulos": 20,
        "personajes_reales": ["Andrea", "Clara"],
        "no_personajes": [],
        "lineas_dialogo_min": 50,        # 60 líneas con raya
        "frases_repetidas_min": 4,       # 4 frases distintas ×10
        "frases_repetidas_max": 20,
        "capitulos_con_indice": False,
    },
    "C": {
        "ruta": VEGA,
        "capitulos": 6,
        "personajes_reales": ["Iker", "Vega"],
        "no_personajes": [],
        "lineas_dialogo_min": 30,        # 34 líneas con raya
        "frases_repetidas_min": 0,
        "frases_repetidas_max": 0,       # máximo ×2: ninguna llega a 3
        "capitulos_con_indice": False,
    },
}


class Medidor:
    def __init__(self):
        self.filas = []

    def caso(self, manuscrito, nombre, esperado, obtenido, ok, detalle=""):
        estado = "CIERTO" if ok else None
        self.filas.append({
            "manuscrito": manuscrito, "caso": nombre,
            "esperado": str(esperado), "obtenido": str(obtenido),
            "resultado": estado or "?", "detalle": str(detalle)[:90],
            "_ok": bool(ok),
        })

    def fp(self, manuscrito, nombre, esperado, obtenido, detalle=""):
        """Predicción positiva de algo que la verdad de campo desmiente."""
        self.filas.append({
            "manuscrito": manuscrito, "caso": nombre,
            "esperado": str(esperado), "obtenido": str(obtenido),
            "resultado": "FP", "detalle": str(detalle)[:90],
            "_ok": False, "_fp": True,
        })

    def fn(self, manuscrito, nombre, esperado, obtenido, detalle=""):
        """Algo real que el motor no detecta."""
        self.filas.append({
            "manuscrito": manuscrito, "caso": nombre,
            "esperado": str(esperado), "obtenido": str(obtenido),
            "resultado": "FN", "detalle": str(detalle)[:90],
            "_ok": False, "_fn": True,
        })


def medir():
    m = Medidor()
    resultados = {}
    for clave, verdad in VERDAD.items():
        texto = open(verdad["ruta"], encoding="utf-8").read()
        r = A.analizar_editorial(texto)
        ed = r["editorial"]
        resultados[clave] = (texto, r)

        # 1 · capítulos
        caps = ed["capas"]["documento"]["capitulos"]
        if caps == verdad["capitulos"]:
            m.caso(clave, "capítulos detectados", verdad["capitulos"], caps,
                   True, "encabezados reales contados con grep")
        elif caps > verdad["capitulos"]:
            m.fp(clave, "capítulos detectados", verdad["capitulos"], caps,
                 "sobre-cuenta: falsos encabezados")
        else:
            m.fn(clave, "capítulos detectados", verdad["capitulos"], caps,
                 "no ve todos los encabezados reales")

        # 2 · personajes reales presentes (FN si falta alguno)
        top = [p["nombre"] for p in ed["personajes"].get("principales", [])]
        for nombre in verdad["personajes_reales"]:
            if nombre in top:
                m.caso(clave, f"personaje real «{nombre}»", "detectado",
                       "detectado", True)
            else:
                m.fn(clave, f"personaje real «{nombre}»", "detectado",
                     "no detectado", "personaje real ausente del reparto")

        # 3 · no-personajes (FP si el motor lo publica como personaje)
        for nombre in verdad["no_personajes"]:
            if nombre in top:
                m.fp(clave, f"«{nombre}» no es personaje", "ausente",
                     "publicado como personaje",
                     "aparece en texto como país/institución")
            else:
                m.caso(clave, f"«{nombre}» no es personaje", "ausente",
                       "ausente", True)

        # 4 · diálogo: líneas detectadas frente a las reales con raya
        lineas = ed["capas"]["documento"]["lineas_dialogo"]
        real_min = verdad["lineas_dialogo_min"]
        if lineas >= real_min:
            m.caso(clave, "líneas de diálogo", f"≥{real_min}", lineas, True,
                   "grep ^[—–] como referencia")
        else:
            m.fn(clave, "líneas de diálogo", f"≥{real_min}", lineas,
                 "subestima el diálogo real")

        # 5 · frases repetidas (3+): rango coherente con la verdad de campo
        rep = len(r.get("repeticiones_frases") or [])
        rmin, rmax = verdad["frases_repetidas_min"], verdad["frases_repetidas_max"]
        if rmin <= rep <= rmax:
            m.caso(clave, "frases repetidas (3+)", f"{rmin}..{rmax}", rep, True,
                   "repetición real verificada con sort|uniq")
        elif rep < rmin:
            m.fn(clave, "frases repetidas (3+)", f"{rmin}..{rmax}", rep,
                 "hay repeticiones reales y no las ve")
        else:
            m.fp(clave, "frases repetidas (3+)", f"{rmin}..{rmax}", rep,
                 "infla el recuento de repeticiones")

        # 6 · categorías de escena: al menos diálogo con intervenciones
        dlg = r["escenas"].get("dialogo", {})
        if (dlg.get("intervenciones", 0) > 0
                and dlg.get("numero_escenas", 0) >= 1):
            m.caso(clave, "escenas de diálogo con intervenciones", "≥1",
                   dlg.get("numero_escenas"), True,
                   f"{dlg.get('intervenciones')} intervenciones")
        else:
            m.fn(clave, "escenas de diálogo con intervenciones", "≥1",
                 dlg.get("numero_escenas"), "hay diálogo real y no lo segmenta")

        # 7 · auditoría sin falsas alarmas (la verdad de campo: sin alertas)
        alertas = ed["capas"]["auditoria"]["alertas"]
        if alertas == 0:
            m.caso(clave, "alertas de auditoría (sin falsas alarmas)", 0, 0,
                   True)
        else:
            m.fp(clave, "alertas de auditoría (sin falsas alarmas)", 0,
                 alertas, "alarma sin respaldo en la verdad de campo")

        # 8 · checklist completo (4 temas base + auditoría)
        if len(r["checklist"]) >= 5:
            m.caso(clave, "checklist de coherencia", "≥5 ítems",
                   len(r["checklist"]), True)
        else:
            m.fn(clave, "checklist de coherencia", "≥5 ítems",
                 len(r["checklist"]), "faltan temas de revisión")

        # 9 · evidencia o «sin muestras» en toda dimensión literaria
        lit = ed["capas"]["literaria"]
        sin = [k for k, v in lit.items()
               if isinstance(v, dict) and not v.get("evidencia")
               and v not in ("sin muestras",) and v.get("nivel") != "sin muestras"
               and not isinstance(v, str)]
        # capas.literaria publica solo niveles (str); la evidencia se comprueba
        # en el motor directamente
        import editorial_analisis as E
        mem = E.memoria_narrativa(texto)
        lit_real = E.capa_literaria(texto, memoria=mem)
        sin_ev = [k for k, v in lit_real.items()
                  if isinstance(v, dict) and not v.get("evidencia")
                  and v.get("nivel") != "sin muestras"]
        if not sin_ev:
            m.caso(clave, "evidencia en toda dimensión literaria",
                   "todas con evidencia o «sin muestras»", "cumple", True)
        else:
            m.fn(clave, "evidencia en toda dimensión literaria",
                 "todas con evidencia", f"sin evidencia: {sin_ev}",
                 "dimensión sin respaldo publicado")

        # 10 · puntuaciones: rango 0-10 con mensaje en los 8 indicadores
        claves = ("ritmo", "dialogo", "estructura", "coherencia_temporal",
                  "coherencia_espacial", "personajes", "repeticiones",
                  "descripcion")
        malos = [k for k in claves
                 if not (0 <= (ed[k].get("puntuacion") or -1) <= 10)
                 or not ed[k].get("mensaje")]
        if not malos:
            m.caso(clave, "8 puntuaciones 0-10 con mensaje", "8/8", "8/8",
                   True)
        else:
            m.fn(clave, "8 puntuaciones 0-10 con mensaje", "8/8",
                 f"malas: {malos}", "indicador sin nota o sin mensaje")

    return m, resultados


def main():
    print("  ═══ FIABILIDAD DEL ANÁLISIS EDITORIAL · metodología FP/FN ═══")
    print("  (verdad de campo: inspección independiente; no el motor)")
    m, _ = medir()
    print()
    print("  %-4s %-46s %-24s %-24s %s"
          % ("Man", "Caso", "Esperado", "Obtenido", "Resultado"))
    print("  " + "─" * 118)
    for f in m.filas:
        print("  %-4s %-46s %-24s %-24s %s"
              % (f["manuscrito"], f["caso"][:46], f["esperado"][:24],
                 f["obtenido"][:24], f["resultado"]))
    total = len(m.filas)
    ciertos = sum(1 for f in m.filas if f["_ok"])
    fps = sum(1 for f in m.filas if f.get("_fp"))
    fns = sum(1 for f in m.filas if f.get("_fn"))
    print("  " + "─" * 118)
    for clave in VERDAD:
        sub = [f for f in m.filas if f["manuscrito"] == clave]
        c = sum(1 for f in sub if f["_ok"])
        print("    %-4s %2d/%2d ciertos · FP=%d FN=%d · %.1f%%"
              % (clave, c, len(sub),
                 sum(1 for f in sub if f.get("_fp")),
                 sum(1 for f in sub if f.get("_fn")),
                 100.0 * c / len(sub)))
    print()
    print("    GLOBAL: %d/%d ciertos · FP=%d · FN=%d · FIABILIDAD = %.1f%%"
          % (ciertos, total, fps, fns, 100.0 * ciertos / total))
    if fps or fns:
        print()
        print("    Desviaciones:")
        for f in m.filas:
            if f["resultado"] in ("FP", "FN"):
                print("      [%s] %s · %s → %s (%s)"
                      % (f["resultado"], f["manuscrito"], f["caso"],
                         f["obtenido"], f["detalle"]))
    return 0 if (fps + fns) == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
