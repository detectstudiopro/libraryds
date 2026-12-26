#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gramàtica catalana lleugera i local (segona onada, 2026-12-23).

Fins ara la correcció en català era pràcticament només lèxic: 0/6 errors
gramaticals plantats detectats (docs/2026-12-23-REPASSADA-ANALISIS.md).
Aquest mòdul afegeix regles locals, sense dependències ni xarxa, amb la
mateixa regla d'or que `correccion.py`: **precisió abans que cobertura**.
Cada regla és estreta, amb llistes tancades i controls nets a
`pruebas_gramatica_ca.py` (textos variats ca/es/en, falsos positius
comptats). El que no es pot decidir sense anàlisi sintàctica real no es
marca: per a això hi ha el client LanguageTool opcional de
`correccion.py` (servei local de la VPS; si no respon, degradació
declarada, mai silenciosa).

Cobertura:
  · apostrofació (el/la/de + vocal a/e/o o h+a/e/o; l'/d' + consonant)
  · concordança determinant–nom (nombre i gènere per sufixos segurs)
  · concordança subjecte–verb (ell/ella/ells/elles/jo/nosaltres/vosaltres)
  · haver-hi impersonal (hi havien/han/hauran/hagin + quantificador)
  · pronoms febles bàsics (infinitiu + lo/ho/hi/li/me/te/se sense guió,
    se'n mal escrit, li ho -> l'hi)
  · preposicions (de que amb verbs de dir/pensar, per a que, des de que,
    abans/després de que, amb/per/a/de + jo -> mi)
  · tenir que -> haver de; hi ha que -> cal; lo que/més -> el que/més
  · dos/dues i un altre/una altra amb noms coneguts
  · és/es, són/son, més/mes, què/que en contextos tancats
  · ser/estar amb adjectius tancats (és cansat -> està cansat)

Límits declarats (no es fingeix el contrari):
  · No hi ha analitzador sintàctic: concordances llunyanes, pronoms
    febles complexos i ordre de paraules queden per a LanguageTool.
  · L'apostrofació davant i/u no es marca (depèn de si la vocal és
    tònica: «la universitat» però «l'illa»); sense accent gràfic no es
    pot decidir amb precisió.
  · Les llistes són tancades a propòsit: un error fora de llista no es
    detecta, però un text correcte no es marca.

Contracte de sortida: el mateix dict d'error que `correccion.anadir`
(tipo/regla/offset/length/palabra/mensaje/motivo/sugerencias/reemplazo/
contexto), perquè la interfície no necessiti cap canvi.
"""

import re

# ── utilitats ────────────────────────────────────────────────────────────

_RE_PARAULA = re.compile(r"[A-Za-zÀ-ÖØ-öø-ÿ]+(?:['’][A-Za-zÀ-ÖØ-öø-ÿ]+)?")


def _tokens(texto):
    return [(m.start(), m.end(), m.group(0))
            for m in _RE_PARAULA.finditer(texto)]


def _afegir(errores, texto, regla, offset, length, palabra, mensaje,
            motivo, reemplazo=None, sugerencias=None):
    errores.append({
        "tipo": "gramática", "regla": regla,
        "offset": offset, "length": length, "palabra": palabra,
        "mensaje": mensaje, "motivo": motivo,
        "sugerencias": sugerencias if sugerencias is not None
        else ([reemplazo] if reemplazo else []),
        "reemplazo": reemplazo,
        "contexto": texto[max(0, offset - 45):offset + length + 45],
    })


def _majuscula(original, reemplazo):
    if reemplazo and original[:1].isupper():
        return reemplazo[:1].upper() + reemplazo[1:]
    return reemplazo


# Paraules funcionals que mai no són el nom d'un determinant plural
# («les va veure», «els que venen», «tots dos»...).
_FUNCIONALS = {
    "que", "va", "van", "ha", "han", "és", "són", "té", "tenen", "fa",
    "fan", "diu", "diuen", "ve", "venen", "pot", "poden", "vol", "volen",
    "sap", "saben", "cal", "hi", "ho", "en", "ne", "se", "es", "em",
    "et", "el", "la", "els", "les", "un", "una", "uns", "unes", "de",
    "a", "per", "amb", "sense", "més", "menys", "molt", "molta", "molts",
    "moltes", "poc", "poca", "pocs", "poques", "tot", "tota", "tots",
    "totes", "altre", "altra", "altres", "mateix", "mateixa", "mateixos",
    "mateixes", "seu", "seva", "seus", "seves", "meu", "meva", "meus",
    "meves", "teu", "teva", "teus", "teves", "nostre", "nostra",
    "nostres", "vostre", "vostra", "vostres", "dos", "dues", "tres",
    "quatre", "cinc", "sis", "set", "vuit", "nou", "deu", "cent",
    "mil", "primer", "primera", "segon", "segona", "tercer", "tercera",
    "llavors", "després", "abans", "només", "també", "sempre", "mai",
    "ara", "avui", "demà", "ahir", "aquí", "allà", "així", "com", "quan",
    "on", "qui", "què", "perquè", "però", "i", "o", "ni", "si", "no",
    "sí", "ja", "encara", "gaire", "gens", "res", "ningú", "algú",
    "cadascú", "qualsevol", "qualsevols", "algun", "alguna", "alguns",
    "algunes", "cap", "cada", "tal", "tals", "quin", "quina", "quins",
    "quines", "aquest", "aquesta", "aquests", "aquestes", "aquell",
    "aquella", "aquells", "aquelles", "era", "eren", "fou", "foren",
    "serà", "seran", "està", "estan", "estava", "estaven", "havia",
    "havien", "haurà", "hauran", "sigui", "siguin", "fos", "fossin",
}

# Plurals invariables o singulars que acaben en -s: no tocar.
_INVARIABLES = {
    "temps", "cos", "país", "interès", "francès", "anglès", "català",
    "catalans", "dilluns", "dimarts", "dimecres", "dijous", "divendres",
    "llapis", "cactus", "virus", "atlas", "oasis", "crisi", "anàlisi",
    "tesi", "hipòtesi", "síntesi", "parèntesi", "èmfasi", "gènesi",
    "dosi", "base", "fase", "frase", "classe", "cosa", "casa",
}


def _plural_ca(palabra):
    """Plural català de les terminacions segures; None si no és segur."""
    p = palabra.lower()
    especials = {"mà": "mans", "camí": "camins", "veí": "veïns",
                 "pa": "pans", "vi": "vins", "gra": "grans",
                 "pla": "plans", "jove": "joves", "home": "homes",
                 "dona": "dones", "nen": "nens", "nena": "nenes"}
    if p in especials:
        return especials[p]
    if p.endswith(("s", "x", "ç")):
        return None
    if p.endswith("ca"):
        return p[:-2] + "ques"
    if p.endswith("ga"):
        return p[:-2] + "gues"
    if p.endswith("ça"):
        return p[:-2] + "ces"
    if p.endswith("ja"):
        return p[:-2] + "ges"
    if p.endswith("a"):
        return p[:-1] + "es"
    if p.endswith(("e", "o")):
        return p + "s"
    if p[-1] in "àèéíïòóúü":
        return p + "ns" if p.endswith("í") else None
    # consonant: ciutat->ciutats, paper->papers, color->colors
    return p + "s"


# ── 1. apostrofació ──────────────────────────────────────────────────────

def _apostrofacio(texto, errores):
    # el/la/de + a/e/o o h+a/e/o: sempre s'apostrofa.
    # («la idea»/«la universitat» amb i/u àtones NO es marquen: límit
    # declarat; «l'illa» tampoc no es pot exigir sense saber l'accent.)
    for m in re.finditer(
            r"\b(el|la|de)\s+([aeoAEOàèéòóÀÈÉÒÓ][A-Za-zÀ-ÖØ-öø-ÿ]*)"
            r"|\b(el|la|de)\s+(h[aeoAEOàèéòó][A-Za-zÀ-ÖØ-öø-ÿ]*)",
            texto, re.IGNORECASE):
        art = (m.group(1) or m.group(3)).lower()
        mot = m.group(2) or m.group(4)
        # «de a» en enumeracions de lletres («de a a zeta») i noms de
        # lletra sols no es marquen.
        if len(mot) == 1:
            continue
        prefix = "d'" if art == "de" else "l'"
        reemplazo = prefix + mot
        _afegir(errores, texto, "ca_apostrofacio", m.start(),
                m.end() - m.start(), m.group(0),
                "Apostrofació: «%s» s'escriu «%s»."
                % (m.group(0), reemplazo),
                "Davant de vocal (o h + vocal), «el», «la» i «de» "
                "s'apostrofen en català.",
                reemplazo=_majuscula(m.group(0), reemplazo))
    # l' / d' + consonant (que no sigui h): no s'apostrofa.
    for m in re.finditer(
            r"\b([ldLD])['’]([bcdfgjlmnprstvxzBCDFGJLMNPRSTVXZ]"
            r"[A-Za-zÀ-ÖØ-öø-ÿ]*)", texto):
        letra, mot = m.group(1).lower(), m.group(2)
        if mot.lower() in ("hi", "ho"):
            continue
        if letra == "d":
            reemplazo = "de " + mot
            sugerencias = [reemplazo]
        else:
            reemplazo = None
            sugerencias = ["el " + mot, "la " + mot]
        _afegir(errores, texto, "ca_apostrofacio_indeguda", m.start(),
                m.end() - m.start(), m.group(0),
                "Apostrofació indeguda: «%s» va davant de consonant."
                % m.group(0),
                "L'apòstrof només s'usa davant de vocal o h + vocal.",
                reemplazo=_majuscula(m.group(0), reemplazo),
                sugerencias=[_majuscula(m.group(0), s)
                             for s in sugerencias])


# ── 2. concordança determinant–nom ───────────────────────────────────────

_DET_PLURAL = {"els", "les", "uns", "unes", "aquests", "aquestes",
               "aquells", "aquelles", "molts", "moltes", "pocs",
               "poques", "tots", "totes", "alguns", "algunes",
               "quins", "quines", "meus", "meves", "teus", "teves",
               "seus", "seves", "nostres", "vostres"}
_DET_SING = {"el", "la", "un", "una", "aquest", "aquesta", "aquell",
             "aquella", "algun", "alguna", "quin", "quina", "meu",
             "meva", "teu", "teva", "seu", "seva", "nostre", "nostra",
             "vostre", "vostra", "cada", "cap"}
_DET_A_PLURAL = {"el": "els", "la": "les", "un": "uns", "una": "unes",
                 "aquest": "aquests", "aquesta": "aquestes",
                 "aquell": "aquells", "aquella": "aquelles",
                 "algun": "alguns", "alguna": "algunes",
                 "quin": "quins", "quina": "quines", "meu": "meus",
                 "meva": "meves", "teu": "teus", "teva": "teves",
                 "seu": "seus", "seva": "seves", "nostre": "nostres",
                 "nostra": "nostres", "vostre": "vostres",
                 "vostra": "vostres"}

# Sufixos femenins segurs amb article masculí («el ciutat» -> «la ciutat»).
_FEM_SUFFIX = ("ció", "sió", "tat", "tud", "esa", "essa", "itis")
_FEM_EXCEPCIONS = {"estat", "resultat", "mercat", "comtat", "debat",
                   "format", "tractat", "contracte", "retrat", "candidat",
                   "diputat", "senat", "principat", "ducat", "papat"}
# Sufixos masculins segurs amb article femení («la moment» -> «el moment»).
_MASC_SUFFIX = ("ment", "isme", "atge", "ori")
# Femenins que acaben com els masculins de dalt: «la ment», «la imatge».
_MASC_EXCEPCIONS = {"ment", "imatge", "corrent"}


def _concordanca_det_nom(texto, errores, toks=None):
    toks = toks if toks is not None else _tokens(texto)
    for k in range(len(toks) - 1):
        ini, fin, det = toks[k]
        ini2, fin2, mot = toks[k + 1]
        # Només adjacents de veritat (un espai, sense puntuació enmig).
        if not texto[fin:ini2].isspace():
            continue
        dl, ml = det.lower(), mot.lower()
        if ml in _FUNCIONALS or len(ml) < 2 or "'" in mot or "’" in mot:
            continue
        if mot[:1].isupper() and not _es_inici(texto, ini):
            continue  # nom propi: «els Pirineus», «la Marta»
        # determinant plural + nom singular
        if dl in _DET_PLURAL and not ml.endswith(("s", "x")):
            plural = _plural_ca(ml)
            if plural:
                cand = plural if mot.islower() else plural.capitalize()
                _afegir(errores, texto, "ca_conc_det_plural", ini,
                        fin2 - ini, det + " " + mot,
                        "Concordança: «%s %s» -> «%s %s»."
                        % (det, mot, det, cand),
                        "El determinant és plural i el nom, singular.",
                        reemplazo=det + " " + cand)
            continue
        # determinant singular + nom plural clar (-es / -s llarg)
        if dl in _DET_SING and ml.endswith("es") and len(ml) >= 5 \
                and ml not in _INVARIABLES:
            det_plural = _DET_A_PLURAL.get(dl)
            if det_plural:
                reemplazo = _majuscula(det, det_plural) + " " + mot
                _afegir(errores, texto, "ca_conc_det_singular", ini,
                        fin2 - ini, det + " " + mot,
                        "Concordança: «%s %s» -> «%s»."
                        % (det, mot, reemplazo),
                        "El nom és plural; el determinant també ho "
                        "ha de ser (o el nom, singular).",
                        reemplazo=reemplazo)
            continue
        # gènere per sufix segur
        if dl in ("el", "un", "aquest", "aquell") \
                and ml.endswith(_FEM_SUFFIX) \
                and ml not in _FEM_EXCEPCIONS:
            fem = {"el": "la", "un": "una", "aquest": "aquesta",
                   "aquell": "aquella"}[dl]
            reemplazo = _majuscula(det, fem) + " " + mot
            _afegir(errores, texto, "ca_conc_genere", ini, fin2 - ini,
                    det + " " + mot,
                    "Concordança de gènere: «%s» -> «%s»."
                    % (det + " " + mot, reemplazo),
                    "Els noms acabats en -ció/-tat/-tud són femenins.",
                    reemplazo=reemplazo)
        elif dl in ("la", "una", "aquesta", "aquella") \
                and ml.endswith(_MASC_SUFFIX) \
                and ml not in _MASC_EXCEPCIONS \
                and not ml.endswith(("tat", "ció")):
            masc = {"la": "el", "una": "un", "aquesta": "aquest",
                    "aquella": "aquell"}[dl]
            reemplazo = _majuscula(det, masc) + " " + mot
            _afegir(errores, texto, "ca_conc_genere", ini, fin2 - ini,
                    det + " " + mot,
                    "Concordança de gènere: «%s» -> «%s»."
                    % (det + " " + mot, reemplazo),
                    "Els noms acabats en -ment/-isme/-atge són "
                    "masculins.",
                    reemplazo=reemplazo)


def _es_inici(texto, pos):
    previo = texto[max(0, pos - 2):pos]
    return not re.search(r"[A-Za-zÀ-ÖØ-öø-ÿ0-9]", previo)


# ── 3. concordança subjecte–verb ─────────────────────────────────────────

_VERB_3PL_A_3SG = {
    "són": "és", "estan": "està", "tenen": "té", "fan": "fa",
    "diuen": "diu", "van": "va", "venen": "ve", "poden": "pot",
    "volen": "vol", "saben": "sap", "eren": "era", "foren": "fou",
    "seran": "serà", "estaran": "estarà", "tindran": "tindrà",
    "faran": "farà", "diran": "dirà", "vindran": "vindrà",
    "podran": "podrà", "hauran": "haurà", "estaven": "estava",
    "tenien": "tenia", "feien": "feia", "deien": "deia",
    "anaven": "anava", "venien": "venia", "podien": "podia",
    "volien": "volia", "sabien": "sabia",
}
_VERB_3SG_A_3PL = {v: k for k, v in _VERB_3PL_A_3SG.items()}
_VERB_1SG = {"tinc": "té", "faig": "fa", "dic": "diu", "vaig": "va",
             "vinc": "ve", "puc": "pot", "vull": "vol", "sé": "sap",
             "sóc": "és", "estic": "està", "he": "ha"}
_VERB_1PL_A_3PL = {"som": "són", "estem": "estan", "tenim": "tenen",
                   "fem": "fan", "diem": "diuen", "anem": "van",
                   "venim": "venen", "podem": "poden", "volem": "volen",
                   "sabem": "saben", "érem": "eren"}
_VERB_2PL_A_3PL = {"sou": "són", "esteu": "estan", "teniu": "tenen",
                   "feu": "fan", "dieu": "diuen", "aneu": "van",
                   "veniu": "venen", "podeu": "poden", "voleu": "volen",
                   "sabeu": "saben", "éreu": "eren"}


def _concordanca_subjecte_verb(texto, errores, toks=None):
    toks = toks if toks is not None else _tokens(texto)
    regles = []
    for subj in ("ell", "ella"):
        regles.append((subj, _VERB_3PL_A_3SG))
    for subj in ("ells", "elles"):
        regles.append((subj, _VERB_3SG_A_3PL))
    regles.append(("jo", {v: k for k, v in _VERB_1SG.items()}))
    regles.append(("nosaltres",
                   {v: k for k, v in _VERB_1PL_A_3PL.items()}))
    regles.append(("vosaltres",
                   {v: k for k, v in _VERB_2PL_A_3PL.items()}))
    mapa = {}
    for subj, verbs in regles:
        mapa.setdefault(subj, {}).update(verbs)
    for k in range(len(toks) - 1):
        ini, fin, subj = toks[k]
        ini2, fin2, verb = toks[k + 1]
        if not texto[fin:ini2].isspace():
            continue  # «Ell, com els altres, van...» no es toca
        verbs = mapa.get(subj.lower())
        if not verbs:
            continue
        vl = verb.lower()
        # «jo ha» no existeix com a error típic amb auxiliar? «jo ha
        # vingut» sí que és error; es manté.
        if vl in verbs:
            cand = _majuscula(verb, verbs[vl])
            _afegir(errores, texto, "ca_conc_subjecte_verb", ini2,
                    fin2 - ini2, verb,
                    "Concordança: amb «%s» el verb és «%s», no «%s»."
                    % (subj, cand, verb),
                    "El subjecte i el verb han de concordar en persona "
                    "i nombre.",
                    reemplazo=cand)
    # «la gent» + verb plural (col·lectiu singular, adjacent)
    for m in re.finditer(r"\b(la\s+gent)\s+(són|estan|eren|estaven)\b",
                         texto, re.IGNORECASE):
        cand = _VERB_3PL_A_3SG[m.group(2).lower()]
        _afegir(errores, texto, "ca_conc_gent", m.start(2),
                m.end(2) - m.start(2), m.group(2),
                "Concordança: «la gent» és singular: «la gent %s»." % cand,
                "«Gent» és un col·lectiu en singular i demana verb en "
                "singular.",
                reemplazo=cand)


# ── 4. haver-hi impersonal ───────────────────────────────────────────────

_QUANTIFICADORS = (
    "moltes|molts|moltes|dues|dos|tres|quatre|cinc|sis|set|vuit|nou|"
    "deu|vint|cent|mil|unes|uns|diverses|diversos|varies|varis|"
    "poques|pocs|algunes|alguns|bastantes|bastants|masses|prou")


def _haver_hi(texto, errores):
    # hi havien/han/hauran/hagin + quantificador -> singular.
    # Amb participi («hi han anat», «hi havien anat») és correcte i no
    # es marca: el quantificador és la condició.
    formes = {"havien": "havia", "han": "ha", "hauran": "haurà",
              "hagin": "hagi", "haurien": "hauria"}
    for m in re.finditer(r"\bhi\s+(havien|han|hauran|hagin|haurien)\s+"
                         r"(" + _QUANTIFICADORS + r")\b",
                         texto, re.IGNORECASE):
        cand = "hi " + formes[m.group(1).lower()] + " " + m.group(2)
        _afegir(errores, texto, "ca_haver_hi", m.start(),
                m.end() - m.start(), m.group(0),
                "Haver-hi impersonal: «%s» -> «%s»." % (m.group(0), cand),
                "«Haver-hi» amb valor d'existència va sempre en "
                "singular, encara que el que hi ha sigui plural.",
                reemplazo=_majuscula(m.group(0), cand))


# ── 5. pronoms febles ────────────────────────────────────────────────────

def _pronoms_febles(texto, errores):
    # infinitiu + pronom feble sense guió: «comprar lo», «fer ho»,
    # «anar hi», «dir li», «mirar me». No la/les/els: poden ser article
    # («comprar els llibres») i marcar-los seria fals positiu.
    for m in re.finditer(
            r"\b([A-Za-zÀ-ÖØ-öø-ÿ]+(?:ar|er|ir|re))\s+"
            r"(lo|ho|hi|li|me|te|se|nos|vos)\b(?![\'’]n\b)", texto, re.IGNORECASE):
        inf, pron = m.group(1), m.group(2).lower()
        if inf.lower() in ("per", "ser", "fer") and pron == "se":
            continue
        cand = inf + "-" + pron
        _afegir(errores, texto, "ca_pronom_sense_guio", m.start(),
                m.end() - m.start(), m.group(0),
                "Pronom feble: «%s» s'escriu «%s»." % (m.group(0), cand),
                "Darrere d'infinitiu, el pronom feble s'hi uneix amb "
                "guió.",
                reemplazo=cand)
    # se'n mal escrit
    for m in re.finditer(r"\b(sen|s['’]en)\s+(va|van|anava|anaven|"
                         r"anar|vindrà|vindran)\b", texto, re.IGNORECASE):
        cand = "se'n " + m.group(2)
        _afegir(errores, texto, "ca_sen", m.start(), m.end() - m.start(),
                m.group(0),
                "Pronoms febles: «%s» s'escriu «%s»." % (m.group(0), cand),
                "La combinació és «se'n» (se + en apostrofat).",
                reemplazo=_majuscula(m.group(0), cand))
    # li ho -> l'hi (combinació normativa)
    for m in re.finditer(r"\bli\s+ho\b", texto, re.IGNORECASE):
        _afegir(errores, texto, "ca_li_ho", m.start(),
                m.end() - m.start(), m.group(0),
                "Combinació de pronoms: «li ho» és «l'hi».",
                "Quan «li» es combina amb «ho», la forma normativa és "
                "«l'hi».",
                reemplazo=_majuscula(m.group(0), "l'hi"))


# ── 6. preposicions ──────────────────────────────────────────────────────

_VERBS_DEQUEISME = (
    "diu|diuen|deia|deien|dir|pensar|pensa|pensen|pensava|creure|"
    "creu|creuen|creia|saber|sap|saben|sabia|opinar|opina|considerar|"
    "considera|afirmar|afirma|assegurar|assegura|reconèixer|reconeix|"
    "admetre|admet|sospitar|sospita|imaginar|imagina|suposar|suposa|"
    "recordar|recorda|oblidar|oblida|notar|nota|veure|veu|veuen")


def _preposicions(texto, errores):
    # dequeisme: verb de dir/pensar + de que -> que
    for m in re.finditer(r"\b(" + _VERBS_DEQUEISME + r")\s+de\s+que\b",
                         texto, re.IGNORECASE):
        cand = m.group(1) + " que"
        _afegir(errores, texto, "ca_dequeisme", m.start(),
                m.end() - m.start(), m.group(0),
                "Dequeisme: «%s» -> «%s»." % (m.group(0), cand),
                "Darrere d'aquests verbs, la subordinada comença amb "
                "«que», sense «de».",
                reemplazo=cand)
    for patron, cand, regla, motiu in (
            (r"\bper\s+a\s+que\b", "perquè", "ca_per_a_que",
             "La conjunció és «perquè», en una sola paraula."),
            (r"\bdes\s+de\s+que\b", "des que", "ca_des_de_que",
             "La locució temporal és «des que»."),
            (r"\babans\s+de\s+que\b", "abans que", "ca_abans_de_que",
             "Davant de verb conjugat és «abans que»; «abans de» va "
             "amb infinitiu."),
            (r"\bdesprés\s+de\s+que\b", "després que", "ca_despres_de_que",
             "Davant de verb conjugat és «després que»; «després de» "
             "va amb infinitiu.")):
        for m in re.finditer(patron, texto, re.IGNORECASE):
            _afegir(errores, texto, regla, m.start(),
                    m.end() - m.start(), m.group(0),
                    "Preposició: «%s» -> «%s»." % (m.group(0), cand),
                    motiu, reemplazo=_majuscula(m.group(0), cand))
    # amb/per/a/de/sense/contra + jo -> mi
    for m in re.finditer(r"\b(amb|per|a|de|sense|contra)\s+jo\b",
                         texto, re.IGNORECASE):
        cand = m.group(1) + " mi"
        if m.group(1).lower() == "de":
            cand = "de mi"
        _afegir(errores, texto, "ca_pronom_tonic", m.start(),
                m.end() - m.start(), m.group(0),
                "Pronom tònic: «%s» -> «%s»." % (m.group(0), cand),
                "Darrere de preposició, el pronom de primera persona "
                "és «mi», no «jo».",
                reemplazo=_majuscula(m.group(0), cand))


# ── 7. castellanismes gramaticals i altres ───────────────────────────────

_TENIR_QUE = {"tinc": "he de", "tens": "has de", "té": "ha de",
              "tenim": "hem de", "teniu": "heu de", "tenen": "han de",
              "tenia": "havia de", "tenien": "havien de"}


def _altres(texto, errores):
    for m in re.finditer(r"\b(tinc|tens|té|tenim|teniu|tenen|tenia|"
                         r"tenien)\s+que\s+([A-Za-zÀ-ÖØ-öø-ÿ]+"
                         r"(?:ar|er|ir|re))\b", texto, re.IGNORECASE):
        base = _TENIR_QUE[m.group(1).lower()]
        # «he de anar» -> «he d'anar»: la preposició també s'apostrofa.
        if re.match(r"[aeoàèéòó]|h[aeoàèéòó]", m.group(2), re.IGNORECASE):
            base = base[:-2] + "d'"
            cand = base + m.group(2)
        else:
            cand = base + " " + m.group(2)
        _afegir(errores, texto, "ca_tenir_que", m.start(),
                m.end() - m.start(), m.group(0),
                "«Tenir que» no és català: «%s» -> «%s»."
                % (m.group(0), cand),
                "L'obligació s'expressa amb «haver de» + infinitiu "
                "(o «caldre»).",
                reemplazo=_majuscula(m.group(0), cand))
    for m in re.finditer(r"\bhi\s+ha\s+que\s+([A-Za-zÀ-ÖØ-öø-ÿ]+"
                         r"(?:ar|er|ir|re)(?:-[a-zà-ÿ]+)?)\b",
                         texto, re.IGNORECASE):
        cand = "cal " + m.group(1)
        _afegir(errores, texto, "ca_hi_ha_que", m.start(),
                m.end() - m.start(), m.group(0),
                "«Hi ha que» no és català: «%s» -> «%s»."
                % (m.group(0), cand),
                "L'obligació impersonal és «cal» + infinitiu.",
                reemplazo=_majuscula(m.group(0), cand))
    # lo neutre castellà
    for m in re.finditer(r"\blo\s+(que|més|millor|pitjor|important|"
                         r"mateix|primer|últim|necessari|possible)\b",
                         texto, re.IGNORECASE):
        cand = "el " + m.group(1)
        _afegir(errores, texto, "ca_lo_neutre", m.start(),
                m.end() - m.start(), m.group(0),
                "Article neutre: «%s» -> «%s» (o «allò %s» si és "
                "demostratiu)." % (m.group(0), cand, m.group(1)),
                "En català no hi ha article neutre «lo»; s'usa «el» "
                "o «allò».",
                reemplazo=_majuscula(m.group(0), cand),
                sugerencias=[_majuscula(m.group(0), cand),
                             _majuscula(m.group(0),
                                        "allò " + m.group(1))])
    # dos/dues amb noms coneguts
    fem = {"persones", "cases", "ciutats", "dones", "nenes", "hores",
           "vegades", "setmanes", "nits", "portes", "finestres",
           "taules", "cadires", "pàgines", "paraules", "preguntes",
           "respostes", "històries", "cartes", "flors", "arbres",
           "illes", "muntanyes", "platges", "escoles", "botigues",
           "cuines", "habitacions", "famílies", "amigues", "germanes",
           "filles", "mares", "àvies", "noies", "senyores", "raons",
           "idees", "maneres", "parts", "mans", "cames", "orelles"}
    masc = {"llibres", "homes", "nens", "dies", "anys", "mesos",
            "cotxes", "gossos", "gats", "arbres", "papers", "colors",
            "carrers", "pobles", "rius", "mars", "cels", "ulls",
            "peus", "braços", "dits", "amics", "germans", "fills",
            "pares", "avis", "nois", "senyors", "problemes", "temes",
            "sistemes", "moments", "llocs", "casos", "fets", "punts"}
    fem.discard("arbres")  # «els arbres»: masculí
    for m in re.finditer(r"\bdos\s+([A-Za-zÀ-ÖØ-öø-ÿ]+)\b", texto,
                         re.IGNORECASE):
        if m.group(1).lower() in fem:
            cand = "dues " + m.group(1)
            _afegir(errores, texto, "ca_dos_dues", m.start(),
                    m.end() - m.start(), m.group(0),
                    "Concordança: «%s» -> «%s»." % (m.group(0), cand),
                    "«Dos» és masculí; amb nom femení és «dues».",
                    reemplazo=_majuscula(m.group(0), cand))
    for m in re.finditer(r"\bdues\s+([A-Za-zÀ-ÖØ-öø-ÿ]+)\b", texto,
                         re.IGNORECASE):
        if m.group(1).lower() in masc:
            cand = "dos " + m.group(1)
            _afegir(errores, texto, "ca_dos_dues", m.start(),
                    m.end() - m.start(), m.group(0),
                    "Concordança: «%s» -> «%s»." % (m.group(0), cand),
                    "«Dues» és femení; amb nom masculí és «dos».",
                    reemplazo=_majuscula(m.group(0), cand))
    # un altre + nom femení en -a / una altra + nom masculí conegut
    masc_a = {"problema", "tema", "sistema", "clima", "programa",
              "poema", "dia", "mapa", "planeta", "idioma", "cinema"}
    for m in re.finditer(r"\bun\s+altre\s+([A-Za-zÀ-ÖØ-öø-ÿ]+a)\b",
                         texto, re.IGNORECASE):
        if m.group(1).lower() not in masc_a \
                and not m.group(1).lower().endswith("ista"):
            cand = "una altra " + m.group(1)
            _afegir(errores, texto, "ca_altre_altra", m.start(),
                    m.end() - m.start(), m.group(0),
                    "Concordança: «%s» -> «%s»." % (m.group(0), cand),
                    "Amb nom femení és «una altra».",
                    reemplazo=_majuscula(m.group(0), cand))
    for m in re.finditer(r"\buna\s+altra\s+([A-Za-zÀ-ÖØ-öø-ÿ]+)\b",
                         texto, re.IGNORECASE):
        if m.group(1).lower() in masc or m.group(1).lower() in masc_a \
                or m.group(1).lower() in ("llibre", "cotxe", "gos",
                                          "gat", "home", "nen", "dia",
                                          "any", "mes", "paper",
                                          "carrer", "poble", "riu",
                                          "ull", "peu", "amic",
                                          "germà", "fill", "pare",
                                          "avi", "noi", "senyor",
                                          "moment", "lloc", "cas",
                                          "fet", "punt", "problema"):
            cand = "un altre " + m.group(1)
            _afegir(errores, texto, "ca_altre_altra", m.start(),
                    m.end() - m.start(), m.group(0),
                    "Concordança: «%s» -> «%s»." % (m.group(0), cand),
                    "Amb nom masculí és «un altre».",
                    reemplazo=_majuscula(m.group(0), cand))


# ── 8. accents gramaticals i ser/estar ───────────────────────────────────

_ADJ_ES = {"alt", "alta", "gran", "petit", "petita", "important",
           "possible", "impossible", "necessari", "necessària",
           "veritat", "mentida", "cert", "certa", "clar", "clara",
           "evident", "normal", "estrany", "estranya", "difícil",
           "fàcil", "bo", "bona", "dolent", "dolenta", "nou", "nova",
           "vell", "vella", "jove", "mort", "morta", "viu", "viva"}
_TEMPORALS = {"cansat", "cansada", "cansats", "cansades", "content",
              "contenta", "contents", "contentes", "preocupat",
              "preocupada", "enfadat", "enfada", "enfadada", "ple", "plena",
              "buit", "buida", "assegut",
              "asseguda", "dret", "dreta", "ajagut", "ajaguda"}
_PERMANENTS = {"mort", "morta", "morts", "mortes", "viu", "viva",
               "vius", "vives"}


def _accents_i_ser_estar(texto, errores):
    # ell/ella/això/aquest/aquesta/tot + es + adjectiu -> és
    for m in re.finditer(
            r"\b(ell|ella|això|aquest|aquesta|tot|tota)\s+es\s+"
            r"([A-Za-zÀ-ÖØ-öø-ÿ]+)\b", texto, re.IGNORECASE):
        if m.group(2).lower() in _ADJ_ES:
            cand = m.group(1) + " és " + m.group(2)
            _afegir(errores, texto, "ca_es_verb", m.start(),
                    m.end() - m.start(), m.group(0),
                    "Accent diacrític: «%s» -> «%s»."
                    % (m.group(0), cand),
                    "«És» és el verb ser; «es» és pronom feble.",
                    reemplazo=cand)
    # ells/elles + son -> són
    for m in re.finditer(r"\b(ells|elles)\s+son\b", texto, re.IGNORECASE):
        cand = m.group(1) + " són"
        _afegir(errores, texto, "ca_son_verb", m.start(),
                m.end() - m.start(), m.group(0),
                "Accent diacrític: «%s» -> «%s»." % (m.group(0), cand),
                "«Són» és el verb ser en plural; «son» és possessiu "
                "o el nom del dormir.",
                reemplazo=cand)
    # més/mes en contextos tancats
    for m in re.finditer(
            r"\b(vull|vol|volen|volem|necessito|necessita|necessiten|"
            r"hi\s+ha|hi\s+havia|molt|molta|molts|moltes|una\s+mica|"
            r"gens|gaire)\s+mes\b", texto, re.IGNORECASE):
        cand = m.group(1) + " més"
        _afegir(errores, texto, "ca_mes", m.start(),
                m.end() - m.start(), m.group(0),
                "Accent diacrític: «%s» -> «%s»." % (m.group(0), cand),
                "«Més» és quantitat; «mes» és el mes de l'any.",
                reemplazo=cand)
    # què: no sé/saps/sabem + que + infinitiu
    for m in re.finditer(
            r"\b(no\s+sé|no\s+saps|no\s+sabem|no\s+saben|sé|saps)\s+que\s+"
            r"([A-Za-zÀ-ÖØ-öø-ÿ]+(?:ar|er|ir|re))\b",
            texto, re.IGNORECASE):
        cand = m.group(1) + " què " + m.group(2)
        _afegir(errores, texto, "ca_que_interrogatiu", m.start(),
                m.end() - m.start(), m.group(0),
                "Accent diacrític: «%s» -> «%s»." % (m.group(0), cand),
                "En interrogativa indirecta és «què».",
                reemplazo=cand)
    # «per que» en una frase que acaba en ? -> per què
    for m in re.finditer(r"(per\s+que)\b([^.!?…]*\?)",
                         texto, re.IGNORECASE):
        ini = m.start(1)
        _afegir(errores, texto, "ca_per_que", ini,
                m.end(1) - ini, m.group(1),
                "Accent diacrític: «per que» interrogatiu és «per què».",
                "«Per què» pregunta la causa; «perquè» respon.",
                reemplazo=_majuscula(m.group(1), "per què"))
    # és + adjectiu temporal -> està; està + permanent -> és
    for m in re.finditer(r"\b(és|son|són|era|eren)\s+"
                         r"([A-Za-zÀ-ÖØ-öø-ÿ]+)\b", texto, re.IGNORECASE):
        if m.group(2).lower() in _TEMPORALS:
            estar = {"és": "està", "són": "estan", "son": "estan",
                     "era": "estava", "eren": "estaven"}[
                         m.group(1).lower()]
            cand = _majuscula(m.group(1), estar) + " " + m.group(2)
            _afegir(errores, texto, "ca_ser_estar", m.start(),
                    m.end() - m.start(), m.group(0),
                    "Ser/estar: «%s» -> «%s»." % (m.group(0), cand),
                    "Els estats temporals van amb «estar».",
                    reemplazo=cand)
    for m in re.finditer(r"\b(està|estan|estava|estaven)\s+"
                         r"([A-Za-zÀ-ÖØ-öø-ÿ]+)\b", texto, re.IGNORECASE):
        if m.group(2).lower() in _PERMANENTS:
            ser = {"està": "és", "estan": "són", "estava": "era",
                   "estaven": "eren"}[m.group(1).lower()]
            cand = _majuscula(m.group(1), ser) + " " + m.group(2)
            _afegir(errores, texto, "ca_ser_estar", m.start(),
                    m.end() - m.start(), m.group(0),
                    "Ser/estar: «%s» -> «%s»." % (m.group(0), cand),
                    "«Mort» i «viu» van amb «ser».",
                    reemplazo=cand)


_REGLAS = ("ca_apostrofacio", "ca_apostrofacio_indeguda",
           "ca_conc_det_plural", "ca_conc_det_singular",
           "ca_conc_genere", "ca_conc_subjecte_verb", "ca_conc_gent",
           "ca_haver_hi", "ca_pronom_sense_guio", "ca_sen", "ca_li_ho",
           "ca_dequeisme", "ca_per_a_que", "ca_des_de_que",
           "ca_abans_de_que", "ca_despres_de_que", "ca_pronom_tonic",
           "ca_tenir_que", "ca_hi_ha_que", "ca_lo_neutre",
           "ca_dos_dues", "ca_altre_altra", "ca_es_verb",
           "ca_son_verb", "ca_mes", "ca_que_interrogatiu",
           "ca_per_que", "ca_ser_estar")


def reglas():
    return list(_REGLAS)


def gramatica_ca(texto, idioma="ca"):
    """Errors gramaticals catalans detectats per regles locals.

    Només actua si `idioma` és «ca»: aplicar regles catalanes a un text
    castellà o anglès seria fabricar falsos positius.
    """
    if idioma != "ca" or not texto or not texto.strip():
        return []
    errores = []
    toks = _tokens(texto)  # una sola tokenització per a les dues regles
    for fn in (_apostrofacio, _haver_hi, _pronoms_febles,
               _preposicions, _altres, _accents_i_ser_estar):
        try:
            fn(texto, errores)
        except Exception:
            continue  # una regla que peta no tomba la correcció sencera
    for fn in (_concordanca_det_nom, _concordanca_subjecte_verb):
        try:
            fn(texto, errores, toks)
        except Exception:
            continue
    errores.sort(key=lambda e: (e["offset"], -e["length"]))
    return errores
