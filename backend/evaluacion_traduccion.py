#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Avaluació honesta de traducció (segona onada, 2026-12-23).

La qualitat de traducció de LibraryDS continua NO verificada sense un
motor real executat i jutjat (docs/2026-12-23-REPASSADA-ANALISIS.md
§8). Aquest mòdul no fingeix el contrari: dóna eines de mesura perquè,
quan hi hagi una traducció real (Argos local, LLM o MyMemory), es
pugui puntuar contra una referència humana i contra la
retrotraducció (back-translation), amb criteris declarats:

  · chrF (F1 de n-grames de caràcter 1..6, beta=2 com l'original):
    similitud amb la referència; robust per a llengües properes.
  · F1 de tokens (multiconjunt): quant vocabulari de la referència
    hi és, sense premiar repeticions.
  · Conservació de números i noms propis: el que no es pot perdre.
  · Ràtio de longitud: traduccions escurçades o inflades sospitoses.
  · Retrotraducció: traduir de tornada i comparar amb l'original
    (chrF); mesura adequació, no fluïdesa, i es declara així.

Cap puntuació d'aquí és «qualitat verificada»: és evidència per al
judici d'Albert, amb la mostra i la referència a la vista
(docs/2026-12-23-LLENGUA-RECOMANACIONS.md). Sense dependències ni xarxa.
"""

import re
from collections import Counter

_RE_TOKEN = re.compile(r"[A-Za-zÀ-ÖØ-öø-ÿ0-9]+(?:['’][A-Za-zÀ-ÖØ-öø-ÿ]+)?")
_RE_NUMERO = re.compile(r"\d+(?:[.,]\d+)?")
_RE_NOM = re.compile(r"(?<![A-Za-zÀ-ÖØ-öø-ÿ])[A-ZÀ-Ö][a-zà-öø-ÿ]+")


def _tokens(texto):
    return [t.lower() for t in _RE_TOKEN.findall(texto or "")]


def _f1(precision, recall, beta=1.0):
    if precision <= 0 or recall <= 0:
        return 0.0
    b2 = beta * beta
    return (1 + b2) * precision * recall / (b2 * precision + recall)


def chrf(hipotesis, referencia, max_n=6, beta=2.0):
    """chrF entre 0 i 1 (mitjana de F-beta per n=1..6, espais fora)."""
    h = re.sub(r"\s+", "", (hipotesis or "").lower())
    r = re.sub(r"\s+", "", (referencia or "").lower())
    if not h or not r:
        return 0.0
    puntuaciones = []
    for n in range(1, max_n + 1):
        ng_h = Counter(h[i:i + n] for i in range(len(h) - n + 1))
        ng_r = Counter(r[i:i + n] for i in range(len(r) - n + 1))
        if not ng_h or not ng_r:
            continue
        coincidencias = sum((ng_h & ng_r).values())
        precision = coincidencias / sum(ng_h.values())
        recall = coincidencias / sum(ng_r.values())
        puntuaciones.append(_f1(precision, recall, beta))
    return round(sum(puntuaciones) / len(puntuaciones), 4) \
        if puntuaciones else 0.0


def f1_tokens(hipotesis, referencia):
    """F1 de tokens (multiconjunt, minúscules) entre 0 i 1."""
    h, r = Counter(_tokens(hipotesis)), Counter(_tokens(referencia))
    if not h or not r:
        return 0.0
    coincidencias = sum((h & r).values())
    return round(_f1(coincidencias / sum(h.values()),
                     coincidencias / sum(r.values())), 4)


def conservacion(original, traduccion):
    """Números i noms propis de l'original presents a la traducció."""
    numeros = _RE_NUMERO.findall(original or "")
    # Noms propis: majúscula no inicial de frase (aproximació declarada).
    nombres = []
    for m in _RE_NOM.finditer(original or ""):
        previo = (original or "")[:m.start()].rstrip()
        if previo and previo[-1] not in ".!?…\n":
            nombres.append(m.group(0))
    def _presentes(lista):
        if not lista:
            return {"total": 0, "presentes": 0, "faltan": []}
        faltan = [x for x in lista if x not in (traduccion or "")]
        return {"total": len(lista),
                "presentes": len(lista) - len(faltan), "faltan": faltan}
    return {"numeros": _presentes(numeros),
            "nombres_propios": _presentes(nombres)}


def evaluar(original, traduccion, referencia=None, retrotraduccion=None):
    """Informe d'evidència d'una traducció; mai un veredicte sol.

    Amb referència humana: chrF + F1 de tokens contra ella.
    Amb retrotraducció: chrF contra l'original (adequació).
    Sense cap de les dues: només conservació i longitud, i es diu.
    """
    informe = {
        "palabras_original": len(_tokens(original)),
        "palabras_traduccion": len(_tokens(traduccion)),
        "ratio_longitud": (round(len(_tokens(traduccion))
                                 / len(_tokens(original)), 3)
                           if _tokens(original) else None),
        "conservacion": conservacion(original, traduccion),
        "identica_al_original": bool(
            traduccion and original
            and traduccion.strip().lower() == original.strip().lower()),
        "chrf_referencia": None, "f1_tokens_referencia": None,
        "chrf_retrotraduccion": None,
        "criterio": ("chrF/F1 contra referència humana i/o chrF de "
                     "retrotraducció contra l'original; cap de les "
                     "dues coses és, sola, qualitat verificada: cal "
                     "el judici humà sobre la mostra"),
    }
    if referencia:
        informe["chrf_referencia"] = chrf(traduccion, referencia)
        informe["f1_tokens_referencia"] = f1_tokens(traduccion,
                                                    referencia)
    if retrotraduccion:
        informe["chrf_retrotraduccion"] = chrf(retrotraduccion, original)
    return informe
