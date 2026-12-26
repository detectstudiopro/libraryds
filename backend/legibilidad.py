#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Llegibilitat per idioma (segona onada, 2026-12-23).

Abans s'aplicava Fernández-Huerta (fórmula castellana) a textos en
català i anglès sense avís, amb un comptador de síl·labes per grup
vocàlic que subestimava els hiats: clàssics a 95-100 «muy fácil»
(docs/2026-12-23-REPASSADA-ANALISIS.md §4.2). Ara:

  · castellà -> Fernández-Huerta: 206,84 - 0,60·P - 1,02·F
    (P = síl·labes per 100 paraules, F = frases per 100 paraules)
  · català   -> Szigriszt-Pazos: 206,835 - 62,3·(síl·labes/paraula)
    - (paraules/frase), amb sil·labificació catalana. ADAPTACIÓ
    DECLARADA: la fórmula va néixer per al castellà; no hi ha una
    fórmula de llegibilitat validada específicament per al català en
    aquest projecte, i dir-ho és part de la dada.
  · anglès   -> Flesch Reading Ease: 206,835 - 1,015·(paraules/frase)
    - 84,6·(síl·labes/paraula)

Cada resultat porta `formula` i `formula_etiqueta` (en ca/es/en) perquè
la interfície mostri QUINA fórmula s'ha usat, mai un número sol.
Idioma no determinat o no suportat: índex None i avís; no s'inventa.
Text curt (<30 paraules): índex calculat però amb avís d'orientatiu.

Sil·labificació: regles de diftong/hiat per idioma, no grups vocàlics
a cegues (río/día/teatro/poeta/caos ja no compten 1/1/2/2/1).
És una aproximació declarada: els hiats sense accent gràfic i les
excepcions lèxiques poden desviar una síl·laba en paraules concretes.
Sense dependències, sense xarxa, cost negligible a la VPS.
"""

import re

_IDIOMAS = ("ca", "es", "en")
_MIN_PALABRAS_FIABLE = 30

_FORMULAS = {
    "es": {
        "formula": "fernandez_huerta",
        "etiqueta": {
            "ca": "Fernández-Huerta (castellà)",
            "es": "Fernández-Huerta (español)",
            "en": "Fernández-Huerta (Spanish)",
        },
    },
    "ca": {
        "formula": "szigriszt_pazos_adaptada_ca",
        "etiqueta": {
            "ca": "Szigriszt-Pazos amb sil·labificació catalana "
                  "(adaptació declarada; fórmula nascuda per al castellà)",
            "es": "Szigriszt-Pazos con silabificación catalana "
                  "(adaptación declarada; fórmula nacida para el español)",
            "en": "Szigriszt-Pazos with Catalan syllabification "
                  "(declared adaptation; formula created for Spanish)",
        },
    },
    "en": {
        "formula": "flesch_reading_ease",
        "etiqueta": {
            "ca": "Flesch Reading Ease (anglès)",
            "es": "Flesch Reading Ease (inglés)",
            "en": "Flesch Reading Ease (English)",
        },
    },
}

# ── sil·labificació ca/es ────────────────────────────────────────────────
# Vocals fortes a/e/o (i accentuades), febles i/u. Hiat: forta+forta,
# feble accentuada (í/ú/ï) amb qualsevol, i en català ï/ü sempre trenquen.
_FORTES = set("aeoàèéòóáéó")
_FEBLES = set("iu")
_FEBLES_ACC = set("íúï")          # trenquen diftong sempre
_VOCALS = _FORTES | _FEBLES | _FEBLES_ACC | set("ü")


def _silabas_romance(palabra, idioma):
    p = palabra.lower().strip("'’·-")
    if not p:
        return 0
    # «y» castellana com a vocal final (rey, muy) i conjunció «y».
    if idioma == "es" and p == "y":
        return 1
    silabas = 0
    i = 0
    n = len(p)
    while i < n:
        c = p[i]
        if c not in _VOCALS:
            # «u» muda de que/qui/gue/gui en es/ca no és vocal: es tracta
            # abans, en mirar el grup; aquí només saltem consonants.
            i += 1
            continue
        # Grup vocàlic que comença a i (amb u muda exclosa).
        grup = []
        j = i
        while j < n and p[j] in _VOCALS:
            if p[j] == "u" and j > 0 and p[j - 1] in "qg" \
                    and j + 1 < n and p[j + 1] in "eiéíè":
                j += 1          # u muda: que, guerra, guitarra
                continue
            grup.append(p[j])
            j += 1
        if not grup:
            i = j if j > i else i + 1
            continue
        silabas += _nucleos(grup, idioma, p, i)
        i = j
    return max(1, silabas)


def _nucleos(grup, idioma, palabra, inicio):
    """Nuclis sil·làbics d'un grup vocàlic seguit (diftongs i hiats)."""
    nucleos = 1
    for k in range(1, len(grup)):
        a, b = grup[k - 1], grup[k]
        if a in _FEBLES_ACC or b in _FEBLES_ACC or b == "ü" or a == "ü":
            nucleos += 1                       # día, río, raïm, diürn
        elif a in _FORTES and b in _FORTES:
            nucleos += 1                       # teatro, poeta, caos
        elif idioma == "ca" and a in _FEBLES and b in _FORTES:
            # En català, i/u + vocal sol ser hiat (història, família,
            # diari) excepte darrere de g/q (aigua, quatre, guant) i
            # en diftongs creixents inicials (iogurt, iode).
            previo = palabra[inicio + k - 2] if inicio + k >= 2 else ""
            if previo in "gq" or inicio + k - 1 == 0:
                pass                           # diftong creixent
            else:
                nucleos += 1
        # feble+forta (es), forta+feble i feble+feble: diftong, 1 nucli
    return nucleos


# ── sil·labificació anglesa (heurística Flesch clàssica) ─────────────────

def _silabas_en(palabra):
    p = re.sub(r"[^a-z]", "", palabra.lower())
    if not p:
        return 0
    if len(p) <= 3:
        return 1
    # -e muda final, excepte -le darrere de consonant (table, people)
    if p.endswith("e") and not (p.endswith("le") and p[-3] not in "aeiouy"):
        p = p[:-1]
    grups = re.findall(r"[aeiouy]+", p)
    return max(1, len(grups))


def silabas(palabra, idioma="es"):
    if idioma == "en":
        return _silabas_en(palabra)
    return _silabas_romance(palabra, idioma if idioma in ("ca", "es")
                            else "es")


# ── recompte ─────────────────────────────────────────────────────────────

_RE_PALABRA = re.compile(r"[A-Za-zÀ-ÖØ-öø-ÿ]+(?:['’][A-Za-zÀ-ÖØ-öø-ÿ]+)?")


def palabras(texto):
    return _RE_PALABRA.findall(texto or "")


def oraciones(texto):
    """Frases: segments amb lletres separats per . ! ? … (amb cometes)."""
    partes = re.split(r"[.!?…]+[\"'»”’)]*\s+", (texto or "").strip())
    return [p for p in partes if re.search(r"[A-Za-zÀ-ÖØ-öø-ÿ]", p)]


def _nivel(indice):
    if indice is None:
        return "sin_datos"
    if indice >= 90:
        return "muy_facil"
    if indice >= 70:
        return "facil"
    if indice >= 60:
        return "algo_facil"
    if indice >= 50:
        return "normal"
    if indice >= 30:
        return "dificil"
    return "muy_dificil"


def _detectar(texto):
    try:
        import idiomas as _idiomas
        det = _idiomas.detectar(texto)
        principal = det.get("principal")
        if principal in _IDIOMAS:
            return principal
    except Exception:
        pass
    # Reserva estreta: textos administratius/tècnics ca/es comparteixen
    # cognats i el detector general pot no decidir. Només decideixen
    # marcadors propis i amb marge clar; si no, None (no s'inventa).
    low = " " + (texto or "").lower() + " "
    punts = {
        # Sense «les/del/al»: són també francès/castellà i feien
        # passar un text francès per català (mesurat 23/12/2026).
        "ca": sum(low.count(m) for m in
                  (" els ", " amb ", " però ", " també ",
                   " és ", " aquest", " aquesta", " l'", " d'",
                   " teva ", " meva ", " seva ", " nostra ",
                   " vostra ", " benvolgud", " doncs ", " llavors ",
                   " abans ", " encara ", " gaire ", " gens ",
                   " ningú ", " algú ", " avui ", " ahir ",
                   " perquè ", " sinó ", " molt ", " dues "))
        + 2 * sum(low.count(c) for c in "àèòç")
        + 2 * (low.count("ció") + low.count("cions"))
        + 3 * low.count("l·l"),
        "es": sum(low.count(m) for m in
                  (" los ", " las ", " con ", " también ", " este ",
                   " esta ", " para ", " una ", " unos "))
        + 2 * (low.count("ción") + low.count("ciones"))
        + 3 * low.count("ñ"),
        "en": sum(low.count(m) for m in
                  (" the ", " and ", " of ", " to ", " in ", " is ",
                   " are ", " with ", " for ", " this ")),
    }
    orden = sorted(punts.items(), key=lambda x: -x[1])
    if orden[0][1] >= 3 and orden[0][1] > orden[1][1]:
        return orden[0][0]
    return None


def legibilidad(texto, idioma=None):
    """Índex de llegibilitat amb la fórmula de l'idioma del text.

    Retorna sempre el mateix contracte:
      {indice, nivel, formula, formula_etiqueta{ca,es,en}, idioma,
       palabras, oraciones, silabas, silabas_por_palabra,
       palabras_por_oracion, aviso}
    `indice` és None si no hi ha text o l'idioma no és ca/es/en: millor
    cap dada que una dada amb la fórmula d'un altre idioma.
    """
    pals = palabras(texto)
    n_pal = len(pals)
    base = {"indice": None, "nivel": "sin_datos", "formula": None,
            "formula_etiqueta": None, "idioma": idioma,
            "palabras": n_pal, "oraciones": 0, "silabas": 0,
            "silabas_por_palabra": None, "palabras_por_oracion": None,
            "aviso": None}
    if n_pal == 0:
        base["aviso"] = "sin_texto"
        return base
    lang = idioma if idioma in _IDIOMAS else _detectar(texto)
    if lang not in _IDIOMAS:
        base["aviso"] = "idioma_no_soportado"
        return base
    n_ora = max(1, len(oraciones(texto)))
    n_sil = sum(silabas(p, lang) for p in pals)
    sil_pal = n_sil / n_pal
    pal_ora = n_pal / n_ora
    if lang == "es":
        indice = 206.84 - 0.60 * (sil_pal * 100) - 1.02 * (n_ora / n_pal * 100)
    elif lang == "ca":
        indice = 206.835 - 62.3 * sil_pal - pal_ora
    else:
        indice = 206.835 - 1.015 * pal_ora - 84.6 * sil_pal
    indice = round(max(0.0, min(100.0, indice)), 1)
    info = _FORMULAS[lang]
    return {
        "indice": indice,
        "nivel": _nivel(indice),
        "formula": info["formula"],
        "formula_etiqueta": dict(info["etiqueta"]),
        "idioma": lang,
        "palabras": n_pal,
        "oraciones": n_ora,
        "silabas": n_sil,
        "silabas_por_palabra": round(sil_pal, 3),
        "palabras_por_oracion": round(pal_ora, 2),
        "aviso": ("texto_corto" if n_pal < _MIN_PALABRAS_FIABLE
                  else None),
        "comparable_entre_idiomas": False,
        # compatibilitat amb el contracte antic de literario_analisis
        "medida": info["formula"],
        "origen": "legibilidad_por_idioma",
    }
