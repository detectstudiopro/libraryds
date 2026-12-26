#!/usr/bin/env python3
"""Motor de ANÁLISIS EDITORIAL de LibraryDS (v3.10.0) — seis capas coordinadas.

Sustituye el análisis «de recuentos» por un motor que reconstruye el documento
antes de valorarlo. No es una batería de indicadores nuevos: es la comprensión
del manuscrito (qué pasa, quién actúa, dónde, cuándo, qué sabe cada uno) y la
valoración de esa comprensión, con la evidencia de cada conclusión.

Las seis capas son componentes coordinados, no seis motores que repitan el
mismo trabajo:

    1. Documental    estructura real: capítulos, escenas, diálogos, transiciones
    2. Lingüística   morfologíaverbal, tipos de oración, voz por interlocutor
    3. Personajes    identidad, variantes, relaciones, evolución, conocimiento
    4. Continuidad   cronología, espacios, desplazamientos, contradicciones
    5. Literaria     estructura narrativa, ritmo, tensión, acción, humor, género
    6. Auditoría     validación cruzada: evidencia, contradicciones, certeza

Reglas que gobiernan todo el módulo:

    · NUNCA se inventa: cada conclusión lleva su evidencia textual y su lugar.
    · NUNCA se penaliza la AUSENCIA de algo que no es obligatorio: la falta de
      marcadores temporales no es un defecto si la continuidad se entiende.
    · Observación e interpretación se distinguen explícitamente.
    · La puntuación se deriva de los hallazgos comprobados, no al revés.

Dependencias: solo la biblioteca estándar. Stanza se usa SI está instalado con
modelo descargado (se comprueba en tiempo de ejecución); si no, la capa
lingüística funciona con morfología propia, que es suficiente y no pesa.
"""

import math
import re
import unicodedata

# ═══════════════════════════════════════════════════════════════════════
#  Utilidades comunes
# ═══════════════════════════════════════════════════════════════════════

PALABRA_RE = re.compile(r"\b[\wÁÉÍÓÚÜÑáéíóúüñ'-]+\b", re.UNICODE)
ORACION_RE = re.compile(r"[^.!?…]+[.!?…]+|[^.!?…]+$", re.UNICODE)


def palabras(texto):
    return PALABRA_RE.findall(texto)


def _norm(s):
    """Minúsculas sin diacríticos: para comparar sin que el acento importe."""
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c))
    return s.lower().strip()


def _oraciones(texto):
    return [o.strip() for o in ORACION_RE.findall(texto or "") if o.strip()]


def _posiciones(texto):
    """Oraciones con su offset, para poder citar la evidencia."""
    salida = []
    for m in ORACION_RE.finditer(texto or ""):
        t = m.group(0).strip()
        if t:
            salida.append((t, m.start()))
    return salida


def _cita(texto, inicio, largo=110):
    """Fragmento corto y limpio para mostrar como evidencia."""
    t = (texto or "")[inicio:inicio + largo].replace("\n", " ").strip()
    t = re.sub(r"\s+", " ", t)
    if len(t) >= largo:
        t = t[:largo].rsplit(" ", 1)[0] + "…"
    return t


# ═══════════════════════════════════════════════════════════════════════
#  CAPA 2 · LINGÜÍSTICA
# ═══════════════════════════════════════════════════════════════════════
# Morfología verbal es/ca/en SIN listas de formas conjugadas exhaustivas:
# raíz verbal conocida + desinencia válida para su conjugación. La comparación
# CONSERVA los acentos (miró ≠ miro, cantà ≠ canta, cantaría ≠ cantaria):
# normalizar sin acentos antes de buscar sufijos acentuados dejaba el
# pretérito y el condicional a 0 en una novela en pasado (medido 22/12/2026).
# Una raíz corta solo cuenta si lo que sigue es una desinencia verbal real:
# «ca-» en cae/cayó sí, en casa/calle no; «v-» en vio/veía sí, en valor no;
# «le-» en lee/leía sí, en letra/lejos no. Así se eliminan las raíces de
# 1-2 letras que inflaban percepción/cognición/comunicación.
#
# Criterio de tiempos (honesto y declarado en los totales): solo se cuentan
# formas IDENTIFICABLES (raíz+desinencia o forma irregular del lexicon).
# El presente NO es el residual de los demás tiempos (antes participios e
# infinitivos se publicaban como presente). Las desinencias ambiguas
# es -amos/-imos (presente o pretérito: «hablamos», «vivimos») no se cuentan
# en ningún tiempo. Un sustantivo acabado en -ó/-é/-í (dominó, café, maní)
# no es un pretérito: exclusiones explícitas abajo.

def _raices(conj, texto):
    return {r: conj for r in texto.split()}


# Raíces por clase semántica y conjugación (es: ar/er/ir · ca: ar/er/ir,
# donde er cubre -er/-re: perdre, respondre, beure, escriure…).
_RAICES_POR_CLASE = {
    "movimiento": {
        **_raices("ar", "camin lleg entr baj salt tir empuj escap atac "
                        "dispar march acerc alej levant tumb ech arranc "
                        "avanz sac alz gir regres arrib sort camin acost "
                        "baix salt tir empent escap atac dispar marx "
                        "acost alluny aixec tomb llanç arrenc avanç "
                        "gir torn qued pass creu travess puj"),
        **_raices("er", "volv corr mov cog met romp"),  # volv-: vuelve/volvía
        **_raices("ir", "sub sal segu persig escap fug sort"),
    },
    "cambio": {
        **_raices("ar", "cambi transform abandon dej quit tom llev port "
                        "agaf deix tanc començ acab continu torn qued trenc canvi guany "
                        "pass sembl falt import agrad gener caus provoc "
                        "determin form constitu"),
        **_raices("er", "volv perd gan nac romp destru convert"),
        **_raices("ir", "convert destru mor decid eleg accept rebutj "
                        "entreg recib sort"),
    },
    "percepcion": {
        **_raices("ar", "mir observ contempl escolt toc not advert "
                        "assenyal indic mostr"),
        **_raices("er", "percib distingu advert"),
        **_raices("ir", "sent percib distingu advert"),
    },
    "cognicion": {
        **_raices("ar", "pens imagin dud pregunt reflexion consider "
                        "analiz calcul estudi investig record oblid "
                        "somi argument plante present interpret represent "
                        "signific destac subratll subray observ"),
        **_raices("er", "sab comprend entend supon conoc coneix"),
        **_raices("ir", "sent decid"),
    },
    "afecto": {
        **_raices("ar", "am odi disfrut dese esper alegr entristec "
                        "enfad preocup estim desitj agrad dol"),
        **_raices("er", "quer tem"),
        **_raices("ir", "sent sufr"),
    },
    "comunicacion": {
        **_raices("ar", "habl pregunt contest explic cont narr susurr "
                        "grit llam orden promet asegur neg afirm anunci "
                        "parl contest explic cont narr xiuxiuej crid "
                        "deman orden promet assegur neg afirm anunci "
                        "confess"),
        **_raices("er", "respond promet"),
        **_raices("ir", "escrib ped"),
    },
}
# Correcciones de conjugación que el agrupamiento anterior simplifica:
# la raíz compartida es/ca no siempre conjuga igual; se guarda por idioma
# cuando difiere (sort- es ir en ca «sortir» y no existe en es, etc.).
_RAICES_POR_CLASE["movimiento"].update(
    {"volv": "er", "corr": "er", "sub": "ir", "sal": "ir", "segu": "ir",
     "persig": "ir", "cog": "er", "met": "er", "romp": "er"})
_RAICES_POR_CLASE["cambio"].update(
    {"perd": "er", "gan": "ar", "nac": "er", "romp": "er",
     "destru": "ir", "convert": "ir", "mor": "ir", "decid": "ir",
     "eleg": "ir", "recib": "ir", "entreg": "ar", "accept": "ar",
     "rebutj": "ar", "abandon": "ar", "dej": "ar", "quit": "ar",
     "tom": "ar", "llev": "ar", "port": "ar", "agaf": "ar",
     "deix": "ar", "tanc": "ar", "comenc": "ar", "acab": "ar",
     "continu": "ar", "torn": "ar", "qued": "ar", "pass": "ar",
     "sembl": "ar", "falt": "ar", "import": "ar", "agrad": "ar"})
_RAICES_POR_CLASE["percepcion"].update(
    {"sent": "ir", "percib": "ir", "distingu": "ir", "advert": "ir",
     "escolt": "ar", "toc": "ar", "not": "ar"})
_RAICES_POR_CLASE["cognicion"].update(
    {"sab": "er", "comprend": "er", "entend": "er", "supon": "er",
     "conoc": "er", "sent": "ir", "decid": "ir"})
_RAICES_POR_CLASE["afecto"].update(
    {"quer": "er", "tem": "er", "sent": "ir", "sufr": "ir",
     "estim": "ar", "desitj": "ar"})
_RAICES_POR_CLASE["comunicacion"].update(
    {"respond": "er", "promet": "er", "escrib": "ir", "ped": "ir",
     "escriv": "ir",
     "compt": "ar", "confes": "ar", "confies": "ar", "truc": "ar"})
_RAICES_POR_CLASE["movimiento"].update(
    {"acost": "ar", "despert": "ar", "persigu": "ir", "atravess": "ar",
     "travess": "ar", "llanç": "ar", "avanç": "ar"})
_RAICES_POR_CLASE["cambio"].update(
    {"cerr": "ar", "trenc": "ar", "canvi": "ar", "guany": "ar",
     "naix": "ir", "pren": "er", "reb": "er", "tri": "ar",
     "acept": "ar", "rechaz": "ar", "pas": "ar", "començ": "ar"})
_RAICES_POR_CLASE["percepcion"].update(
    {"escuch": "ar", "señal": "ar", "perceb": "er", "disting": "ir",
     "sient": "ir",
     "adviert": "ir"})
_RAICES_POR_CLASE["cognicion"].update(
    {"dubt": "ar", "analitz": "ar", "olvid": "ar", "soñ": "ar",
     "sosten": "ir",
     "plantej": "ar", "compren": "er", "supos": "ar"})
_RAICES_POR_CLASE["afecto"].update(
    {"bes": "ar", "abraz": "ar", "acarici": "ar", "gaud": "ir",
     "sonrí": "ir",
     "entrist": "ir", "sonre": "ir", "re": "ir", "dol": "er"})

# Raíces generales (sin clase semántica) para reconocer tiempos: verbos
# frecuentes de narración y de ensayo en es/ca. Sin esto, el presente de
# «analiza/sostiene/muestra» o de «treballa/menja» quedaría a 0.
_RAICES_GENERALES = {
    **_raices("ar", "trabaj estudi busc encontr esper record olvid "
                    "imagin llor bes abraz toc dej tom llev quit cerr "
                    "empez termin continu regres qued pas result "
                    "necesit intent trat logr permit evit acept rechaz "
                    "entreg señal indic mostr enseñ aprend bail cant "
                    "jug compr vend mir camin habl pens sent llev "
                    "treball estudi busc trob esper record oblid "
                    "imagin plor abraç toc agaf deix port pos tanc "
                    "començ acab continu torn qued pass sembl falt "
                    "import agrad necessit intent aconsegu evit "
                    "accept rebutj entreg assenyal indic mostr enseny "
                    "menj llev busc trob esper somi tri crid deman "
                    "argument plante present demostr prov destac "
                    "subratll subray observ interpret represent "
                    "signific implic facilit dificult gener caus "
                    "provoc afect determin defin caracteriz consist "
                    "form proporcion aport compr ven ball cant jug "
                    "mir parl pens sent port"),
    **_raices("er", "com beb ten ven pon tra hac dec pod quer sab "
                    "conoc parec exist sosten propon ofrec conten "
                    "depend pertenec volv corr cog met romp perd "
                    "comprend entend supon respond promet"),
    **_raices("ir", "viv escrib dorm sent sal ven segu ped serv vest "
                    "re sonre o le recib decid eleg descubr convert "
                    "destru mor exist influ constitu contribu sort "
                    "lleg segu decid advert aconsegu serv vest repet "
                    "prefer ofer pat"),
}
_RAICES_GENERALES.update(
    {"encontr": "ar", "cerr": "ar", "empez": "ar", "señal": "ar",
     "enseñ": "ar", "aprend": "er", "vend": "er", "com": "er",
     "beb": "er", "ten": "er", "ven": "ir", "pon": "er", "tra": "er",
     "hac": "er", "dec": "ir", "pod": "er", "quer": "er", "sab": "er",
     "conoc": "er", "parec": "er", "exist": "ir", "sosten": "er",
     "propon": "er", "ofrec": "er", "conten": "er", "depend": "er",
     "pertenec": "er", "viv": "ir", "escrib": "ir", "dorm": "ir",
     "sent": "ir", "sal": "ir", "segu": "ir", "ped": "ir",
     "serv": "ir", "vest": "ir", "recib": "ir", "decid": "ir",
     "eleg": "ir", "descubr": "ir", "convert": "ir", "destru": "ir",
     "mor": "ir", "influ": "ir", "constitu": "ir", "contribu": "ir",
     "lleg": "ir", "advert": "ir", "aconsegu": "ir", "repet": "ir",
     "prefer": "ir", "ofer": "ir", "pat": "ir", "sort": "ir",
     "menj": "ar", "abraç": "ar", "agaf": "ar", "deix": "ar",
     "pos": "ar", "tanc": "ar", "comenc": "ar", "necessit": "ar",
     "rebutj": "ar", "assenyal": "ar", "enseny": "ar", "somi": "ar",
     "tri": "ar", "crid": "ar", "deman": "ar", "subratll": "ar",
     "caracteriz": "ar", "proporcion": "ar", "compr": "ar",
     "ven": "ir", "ball": "ar", "cant": "ar", "jug": "ar"})

# Todas las raíces conocidas: raíz -> conjugación. Las de clase mandan.
_RAICES_TODAS = dict(_RAICES_GENERALES)
for _clase, _d in _RAICES_POR_CLASE.items():
    _RAICES_TODAS.update(_d)
# Raíces con cambio vocálico (piensa, vuelve, duerme, quiere…): la raíz
# de presente no es la de infinitivo, pero la desinencia sí es regular.
_RAICES_TODAS.update({
    "piens": "ar", "cuent": "ar", "encuentr": "ar", "recuerd": "ar",
    "sueñ": "ar", "cier": "ar", "cierr": "ar", "empiez": "ar",
    "despiert": "ar", "acuest": "ar", "sient": "ar", "vuelv": "er",
    "pued": "er", "quier": "er", "tien": "er", "vien": "ir",
    "duerm": "ir", "sigu": "ir", "pid": "ir", "elig": "ir",
    "sirv": "ir", "vist": "ir", "repit": "ir", "prefier": "ir",
    "sostien": "er", "propon": "er", "contien": "er", "detien": "er",
    "permit": "ir", "defin": "ir", "consist": "ir", "sient": "ir",
    "mur": "ir", "adviert": "ir", "caracteritz": "ar", "descobr": "ir",
    "persigu": "ir", "consigu": "ir", "distingu": "ir",
    "conviert": "ir", "muer": "ir", "pierd": "er", "entiend": "er",
    "nieg": "ar", "jueg": "ar", "muestr": "ar", "demuestr": "ar",
    "prueb": "ar", "comprueb": "ar", "suel": "er", "muev": "er",
    "duele": "er", "duel": "er", "sonrí": "ir", "rí": "ir",
    "confí": "ar", "continu": "ar", "enví": "ar", "varí": "ar",
    "golpe": "ar", "dese": "ar", "emple": "ar", "pase": "ar",
    "cre": "ar", "le": "er", "ve": "er", "ca": "er", "tra": "er",
    "o": "ir", "hu": "ir", "am": "ar", "bes": "ar", "cont": "ar",
    "pens": "ar", "mir": "ar", "habl": "ar", "camin": "ar",
    "lleg": "ar", "entr": "ar", "parl": "ar", "arrib": "ar",
    "treball": "ar", "menj": "ar", "estim": "ar", "lleg": "ir",
})
# «lleg-» es ar en es (llega) e ir en ca (llegeix): se resuelve por la
# desinencia (-a/-aba/-ó es · -eix/-ia/-í ca) en _tiempo_por_raiz.

# Desinencia -> tiempo, por idioma y conjugación. Solo desinencias que
# identifican el tiempo sin ambigüedad grave.
_DESINENCIAS = {
    ("es", "ar"): {
        "o": "presente", "as": "presente", "a": "presente",
        "áis": "presente", "an": "presente",
        "é": "preterito", "aste": "preterito", "ó": "preterito",
        "asteis": "preterito", "aron": "preterito",
        "aba": "imperfecto", "abas": "imperfecto",
        "ábamos": "imperfecto", "abais": "imperfecto",
        "aban": "imperfecto",
        "aré": "futuro", "arás": "futuro", "ará": "futuro",
        "aremos": "futuro", "aréis": "futuro", "arán": "futuro",
        "aría": "condicional", "arías": "condicional",
        "aríamos": "condicional", "aríais": "condicional",
        "arían": "condicional",
        "ando": "gerundio", "ado": "participio", "ada": "participio",
        "ados": "participio", "adas": "participio", "ar": "infinitivo",
        "e": "subjuntivo", "es": "subjuntivo", "emos": "subjuntivo",
        "éis": "subjuntivo", "en": "subjuntivo",
        "ara": "subjuntivo", "aras": "subjuntivo",
        "áramos": "subjuntivo", "arais": "subjuntivo",
        "aran": "subjuntivo", "ase": "subjuntivo",
        "ases": "subjuntivo", "ásemos": "subjuntivo",
        "aseis": "subjuntivo", "asen": "subjuntivo",
    },
    ("es", "er"): {
        "o": "presente", "es": "presente", "e": "presente",
        "emos": "presente", "éis": "presente", "en": "presente",
        "í": "preterito", "iste": "preterito", "ió": "preterito",
        "isteis": "preterito", "ieron": "preterito",
        "ía": "imperfecto", "ías": "imperfecto",
        "íamos": "imperfecto", "íais": "imperfecto",
        "ían": "imperfecto",
        "eré": "futuro", "erás": "futuro", "erá": "futuro",
        "eremos": "futuro", "eréis": "futuro", "erán": "futuro",
        "ería": "condicional", "erías": "condicional",
        "eríamos": "condicional", "eríais": "condicional",
        "erían": "condicional",
        "iendo": "gerundio", "ido": "participio", "ida": "participio",
        "idos": "participio", "idas": "participio", "er": "infinitivo",
        "a": "subjuntivo", "as": "subjuntivo", "amos": "subjuntivo",
        "áis": "subjuntivo", "an": "subjuntivo",
        "iera": "subjuntivo", "ieras": "subjuntivo",
        "iéramos": "subjuntivo", "ierais": "subjuntivo",
        "ieran": "subjuntivo", "iese": "subjuntivo",
        "ieses": "subjuntivo", "iésemos": "subjuntivo",
        "ieseis": "subjuntivo", "iesen": "subjuntivo",
    },
    ("es", "ir"): {
        "o": "presente", "es": "presente", "e": "presente",
        "ís": "presente", "en": "presente",
        "í": "preterito", "iste": "preterito", "ió": "preterito",
        "isteis": "preterito", "ieron": "preterito",
        "ía": "imperfecto", "ías": "imperfecto",
        "íamos": "imperfecto", "íais": "imperfecto",
        "ían": "imperfecto",
        "iré": "futuro", "irás": "futuro", "irá": "futuro",
        "iremos": "futuro", "iréis": "futuro", "irán": "futuro",
        "iría": "condicional", "irías": "condicional",
        "iríamos": "condicional", "iríais": "condicional",
        "irían": "condicional",
        "iendo": "gerundio", "ido": "participio", "ida": "participio",
        "idos": "participio", "idas": "participio", "ir": "infinitivo",
        "a": "subjuntivo", "as": "subjuntivo", "amos": "subjuntivo",
        "áis": "subjuntivo", "an": "subjuntivo",
        "iera": "subjuntivo", "ieras": "subjuntivo",
        "iéramos": "subjuntivo", "ierais": "subjuntivo",
        "ieran": "subjuntivo", "iese": "subjuntivo",
        "ieses": "subjuntivo", "iésemos": "subjuntivo",
        "ieseis": "subjuntivo", "iesen": "subjuntivo",
    },
    ("ca", "ar"): {
        "o": "presente", "es": "presente", "a": "presente",
        "em": "presente", "eu": "presente", "en": "presente",
        "í": "preterito", "ares": "preterito", "à": "preterito",
        "àrem": "preterito", "àreu": "preterito",
        "aren": "preterito",
        "ava": "imperfecto", "aves": "imperfecto",
        "àvem": "imperfecto", "àveu": "imperfecto",
        "aven": "imperfecto",
        "aré": "futuro", "aràs": "futuro", "arà": "futuro",
        "arem": "futuro", "areu": "futuro", "aran": "futuro",
        "aria": "condicional", "aries": "condicional",
        "aríem": "condicional", "aríeu": "condicional",
        "arien": "condicional",
        "ant": "gerundio", "at": "participio", "ada": "participio",
        "ats": "participio", "ades": "participio", "ar": "infinitivo",
        "i": "subjuntivo", "is": "subjuntivo", "in": "subjuntivo",
        "és": "subjuntivo", "essis": "subjuntivo",
        "éssim": "subjuntivo", "éssiu": "subjuntivo",
        "essin": "subjuntivo",
    },
    ("ca", "er"): {
        "o": "presente", "s": "presente", "em": "presente",
        "eu": "presente", "en": "presente",
        "í": "preterito", "eres": "preterito", "é": "preterito",
        "érem": "preterito", "éreu": "preterito",
        "eren": "preterito",
        "ia": "imperfecto", "ies": "imperfecto",
        "íem": "imperfecto", "íeu": "imperfecto",
        "ien": "imperfecto",
        "ré": "futuro", "ràs": "futuro", "rà": "futuro",
        "rem": "futuro", "reu": "futuro", "ran": "futuro",
        "ria": "condicional", "ries": "condicional",
        "ríem": "condicional", "ríeu": "condicional",
        "rien": "condicional",
        "ent": "gerundio", "ut": "participio", "uda": "participio",
        "uts": "participio", "udes": "participio", "re": "infinitivo",
        "i": "subjuntivo", "is": "subjuntivo", "in": "subjuntivo",
        "és": "subjuntivo", "essis": "subjuntivo",
        "éssim": "subjuntivo", "éssiu": "subjuntivo",
        "essin": "subjuntivo",
    },
    ("ca", "ir"): {
        "o": "presente", "es": "presente", "e": "presente",
        "im": "presente", "iu": "presente", "en": "presente",
        "eixo": "presente", "eixes": "presente", "eix": "presente",
        "eixem": "presente", "eixeu": "presente",
        "eixen": "presente",
        "í": "preterito", "ires": "preterito",
        "írem": "preterito", "íreu": "preterito",
        "iren": "preterito",
        "ia": "imperfecto", "ies": "imperfecto",
        "íem": "imperfecto", "íeu": "imperfecto",
        "ien": "imperfecto",
        "iré": "futuro", "iràs": "futuro", "irà": "futuro",
        "irem": "futuro", "ireu": "futuro", "iran": "futuro",
        "iria": "condicional", "iries": "condicional",
        "iríem": "condicional", "iríeu": "condicional",
        "irien": "condicional",
        "int": "gerundio", "it": "participio", "ida": "participio",
        "its": "participio", "ides": "participio", "ir": "infinitivo",
        "i": "subjuntivo", "is": "subjuntivo", "in": "subjuntivo",
        "ís": "subjuntivo", "issis": "subjuntivo",
        "íssim": "subjuntivo", "íssiu": "subjuntivo",
        "issin": "subjuntivo",
    },
}
# Desinencias válidas para reconocer la CLASE verbal (incluye ambiguas
# -amos/-imos y subjuntivo): raíz + una de estas = forma verbal de esa raíz.
_DESINENCIAS_CLASE = {}
for (_idi, _conj), _mapa in _DESINENCIAS.items():
    _DESINENCIAS_CLASE.setdefault((_idi, _conj), set()).update(_mapa)
_DESINENCIAS_CLASE[("es", "ar")].add("amos")
_DESINENCIAS_CLASE[("es", "ir")].add("imos")
_DESINENCIAS_CLASE[("es", "er")].add("imos")
# Formas con yod / cambio de raíz que la desinencia regular no cubre:
# cayó, leyó, oyó, huyó, construyó, incluyó, cayó… (raíz + yó/yendo/ye).
for _idi in ("es",):
    for _conj in ("ar", "er", "ir"):
        _DESINENCIAS_CLASE[(_idi, _conj)].update(
            {"yó", "yeron", "yendo", "ye", "yen", "yera", "yeran"})

# Palabras que parecen verbos por la terminación y no lo son (o no en ese
# tiempo): sustantivos en -ó/-é/-í/-á/-ú, -ía, participios sustantivados.
_NO_VERBO = {
    "café", "canapé", "puré", "bebé", "corsé", "paté", "quinqué", "té",
    "dominó", "buró", "maní", "colibrí", "rubí", "bisturí", "frenesí",
    "ají", "esquí", "sofá", "papá", "mamá", "champú", "menú", "corazón",
    "canción", "camión", "avión", "inglés", "interés", "después",
    "también", "además", "quizás", "jamás", "maría", "policía",
    "alegría", "compañía", "filosofía", "panadería", "librería",
    "galería", "joyería", "carnicería", "zapatería", "enfermería",
    "ingeniería", "secretaría", "notaría", "entrada", "salida",
    "mirada", "llegada", "llamada", "jornada", "temporada", "casa",
    "calle", "cama", "campo", "sala", "tema", "amor", "amigo",
    "valor", "ojo", "oreja", "puerta", "ventana", "verdad", "verano",
    "vez", "deseo", "sueño", "trabajo", "estudio", "cambio", "paso",
    "caso", "punto", "momento", "tiempo", "cuerpo", "mano", "cara",
    "piel", "miedo", "dolor", "color", "calor", "honor", "error",
    "terror", "horror", "favor", "mayor", "menor", "mejor", "peor",
    "señor", "doctor", "autor", "lector", "director", "actor",
    "motor", "sector", "factor", "historia", "memoria", "familia",
    "persona", "semana", "mañana", "tarde", "noche", "mesa", "silla",
    "venta", "carta", "cosa", "vida", "feina", "taula", "porta",
    "ciutat", "veritat", "universitat", "societat", "activitat",
    "important", "durant", "mitjançant", "interessant", "presente",
    "present", "thing",
    "king", "ring", "spring", "morning", "evening", "ceiling",
    "red", "bed", "this", "his", "yes", "always", "books",
}


def _formas(texto, tiempo):
    return {f: tiempo for f in texto.split()}


# Formas irregulares frecuentes (lexicon cerrado, no listas de conjugadas
# regulares): ser/estar/haber/ir/tener/hacer/decir/poder/querer/saber…
_FORMAS_ES = {}
_FORMAS_ES.update(_formas(
    "soy eres es somos sois son estoy estás está estamos estáis están "
    "hay tengo tienes tiene tenemos tenéis tienen voy vas va vamos "
    "vais van doy das da damos dais dan veo ves ve vemos veis ven "
    "digo dices dice decimos decís dicen hago haces hace hacemos "
    "hacéis hacen puedo puedes puede podemos podéis pueden quiero "
    "quieres quiere queremos queréis quieren sé sabes sabe sabemos "
    "sabéis saben vengo vienes viene venimos venís vienen salgo "
    "sales sale salimos salís salen pongo pones pone ponemos ponéis "
    "ponen traigo traes trae traemos traéis traen oigo oyes oye "
    "oímos oís oyen conozco parezco ofrezco merezco pertenezco "
    "he has ha hemos habéis han creo crees cree creemos creéis "
    "creen siento sientes siente sentimos sentís sienten sienta "
    "sientas sienten río ríes ríe reímos reís ríen sonrío sonríes "
    "sonríe sonreímos sonreís sonríen continúo continúas continúa "
    "continuamos continuáis continúan", "presente"))
_FORMAS_ES.update(_formas(
    "fui fuiste fue fuimos fuisteis fueron estuve estuviste estuvo "
    "estuvimos estuvisteis estuvieron tuve tuviste tuvo tuvimos "
    "tuvisteis tuvieron hice hiciste hizo hicimos hicisteis hicieron "
    "dije dijiste dijo dijimos dijisteis dijeron vi viste vio vimos "
    "visteis vieron di diste dio dimos disteis dieron vine viniste "
    "vino vinimos vinisteis vinieron pude pudiste pudo pudimos "
    "pudisteis pudieron quise quisiste quiso quisimos quisisteis "
    "quisieron supe supiste supo supimos supisteis supieron puse "
    "pusiste puso pusimos pusisteis pusieron traje trajiste trajo "
    "trajimos trajisteis trajeron anduve anduviste anduvo anduvimos "
    "anduvisteis anduvieron hubo cupo leí leíste leyó leímos "
    "leísteis leyeron oí oíste oyó oímos oísteis oyeron caí caíste "
    "cayó caímos caísteis cayeron reí reíste rió reímos reísteis "
    "rieron sonreí sonreíste sonrió sonreímos sonreísteis sonrieron "
    "durmió durmieron murió murieron pidió pidieron siguió "
    "siguieron sintió sintieron prefirió prefirieron repitió "
    "repitieron sirvió sirvieron vistió vistieron eligió eligieron "
    "construyó construyeron incluyó incluyeron huyó huyeron supuso "
    "senté sentaste sentó sentasteis sentaron persiguió persiguieron",
    "preterito"))
_FORMAS_ES.update(_formas(
    "estaba estabas estábamos estabais estaban sentaba sentabas "
    "sentábamos sentabais sentaban creía creías creíamos creíais "
    "creían era eras éramos erais eran iba ibas íbamos ibais iban veía veías "
    "veíamos veíais veían había habías habíamos habíais habían",
    "imperfecto"))
_FORMAS_ES.update(_formas(
    "haré harás hará haremos haréis harán diré dirás dirá diremos "
    "diréis dirán podré podrás podrá podremos podréis podrán querré "
    "querrás querrá querremos querréis querrán sabré sabrás sabrá "
    "sabremos sabréis sabrán vendré vendrás vendrá vendremos vendréis "
    "vendrán tendré tendrás tendrá tendremos tendréis tendrán saldré "
    "saldrás saldrá saldremos saldréis saldrán pondré pondrás pondrá "
    "pondremos pondréis pondrán valdré valdrás valdrá valdremos "
    "valdréis valdrán cabré cabrás cabrá cabremos cabréis cabrán "
    "habré habrás habrá habremos habréis habrán seré serás será "
    "seremos seréis serán estaré estarás estará estaremos estaréis "
    "estarán iré irás irá iremos iréis irán", "futuro"))
_FORMAS_ES.update(_formas(
    "haría harías haríamos haríais harían diría dirías diríamos "
    "diríais dirían podría podrías podríamos podríais podrían "
    "querría querrías querríamos querríais querrían sabría sabrías "
    "sabríamos sabríais sabrían vendría vendrías vendríamos "
    "vendríais vendrían tendría tendrías tendríamos tendríais "
    "tendrían saldría saldrías saldríamos saldríais saldrían "
    "pondría pondrías pondríamos pondríais pondrían valdría "
    "valdrías valdríamos valdríais valdrían cabría cabrías "
    "cabríamos cabríais cabrían habría habrías habríamos habríais "
    "habrían sería serías seríamos seríais serían estaría estarías "
    "estaríamos estaríais estarían iría irías iríamos iríais irían",
    "condicional"))
_FORMAS_ES.update(_formas(
    "siendo estando habiendo yendo viendo diciendo haciendo pudiendo "
    "queriendo sabiendo viniendo saliendo poniendo trayendo oyendo "
    "leyendo cayendo riendo sonriendo durmiendo muriendo pidiendo "
    "sentando creyendo persiguiendo "
    "siguiendo sintiendo", "gerundio"))
_FORMAS_ES.update(_formas(
    "sido estado habido ido visto dicho hecho puesto vuelto abierto "
    "escrito roto muerto resuelto cubierto descubierto frito "
    "impreso satisfecho sentado creído perseguido supuesto venido",
    "participio"))
_FORMAS_ES.update(_formas("ser estar haber ir ver dar oír leer caer "
                          "reír sonreír huir construir incluir creer "
                          "sentarse perseguir",
                          "infinitivo"))

_FORMAS_CA = {}
_FORMAS_CA.update(_formas(
    "sóc ets és som sou són estic estàs està estem esteu estan tinc "
    "tens té tenim teniu tenen vaig vas va anem aneu van faig fas fa "
    "fem feu fan dic dius diu diem dieu diuen puc pots pot podem "
    "podeu poden vull vols vol volem voleu volen sé saps sap sabem "
    "sabeu saben vinc véns ve venim veniu vénen surto surts surt "
    "sortim sortiu surten poso poses posa posem poseu posen porto "
    "portes porta portem porteu porten sento sents sent sentim "
    "sentiu senten veig veus veu veiem veieu veuen dormo dorms dorm "
    "dormim dormiu dormen escric escrius escriu escrivim escriviu "
    "escriuen visc vius viu vivim viviu viuen conec coneixes coneix "
    "coneixem coneixeu coneixen moc mous mou movem moveu mouen "
    "responc respons respon responem responeu responen aprenc "
    "aprens aprèn aprenem apreneu aprenen entenc entens entén "
    "entenem enteneu entenen prometo promets promet prometem "
    "prometeu prometen perdo perds perd perdem perdeu perden bec "
    "beus beu bevem beveu beuen ric rius riu riem rieu riuen "
    "somric somrius somriu somriem somrieu somriuen trec treus treu "
    "treiem treieu treuen llegeixo llegeixes llegeix llegim llegiu "
    "llegeixen segueixo segueixes segueix seguim seguiu segueixen "
    "existeixo existeixes existeix existim existiu existeixen "
    "decideixo decideixes decideix decidim decidiu decideixen "
    "adverteixo adverteixes adverteix advertim advertiu "
    "adverteixen aconsegueixo aconsegueixes aconsegueix aconseguim "
    "aconseguiu aconsegueixen serveixo serveixes serveix servim "
    "serviu serveixen vesteixo vesteixes vesteix vestim vestiu "
    "vesteixen repeteixo repeteixes repeteix repetim repetiu "
    "repeteixen prefereixo prefereixes prefereix preferim preferiu "
    "prefereixen ofereixo ofereixes ofereix oferim oferiu "
    "ofereixen pateixo pateixes pateix patim patiu pateixen "
    "he has ha hem heu han crec creus creu creiem creieu creuen "
    "temo tems tem temem temeu temen moro mors mor morim moriu "
    "moren fujo fuges fuig fugim fugiu fugen prenc prens pren "
    "prenem preneu prenen corro corres corre correm correu corren "
    "neixo neixes neix neixem neixeu neixen percebo percebs percep "
    "percebem percebeu perceben comprenc comprens comprèn comprenem "
    "compreneu comprenen rebo rebs reb rebem rebeu reben dol "
    "sostinc sostens sosté sostenim sosteniu sostenen",
    "presente"))
_FORMAS_CA.update(_formas(
    "fou foren féu feren digué digueren tingué tingueren pogué "
    "pogueren volgué volgueren vingué vingueren viu veren hagué "
    "hagueren estigué estigueren sabé saberen tragué tragueren "
    "respongué respongueren aprengué aprengueren entengué "
    "entengueren prometé prometeren perdé perderen begué begueren "
    "rigué rigueren somrigué somrigueren visqué visqueren escriví "
    "escriviren conegué conegueren mogué mogueren cregué cregueren "
    "dolgué dolgueren prengué prengueren corregué corregueren "
    "nasqué nasqueren percebé perceberen comprengué comprengueren "
    "rebé reberen sostingué sostingueren", "preterito"))
_FORMAS_CA.update(_formas(
    "era eres érem éreu eren anava anaves anàvem anàveu anaven veia "
    "veies vèiem vèieu veien deia deies dèiem dèieu deien feia feies "
    "fèiem fèieu feien havia havies havíem havíeu havien estava "
    "estaves estàvem estàveu estaven", "imperfecto"))
_FORMAS_CA.update(_formas(
    "faré faràs farà farem fareu faran diré diràs dirà direm direu "
    "diran podré podràs podrà podrem podreu podran voldré voldràs "
    "voldrà voldrem voldreu voldran sabré sabràs sabrà sabrem "
    "sabreu sabran vindré vindràs vindrà vindrem vindreu vindran "
    "tindré tindràs tindrà tindrem tindreu tindran hauré hauràs "
    "haurà haurem haureu hauran seré seràs serà serem sereu seran "
    "estaré estaràs estarà estarem estareu estaran aniré aniràs "
    "anirà anirem anireu aniran escriuré escriuràs escriurà "
    "escriurem escriureu escriuran viuré viuràs viurà viurem viureu "
    "viuran coneixeré coneixeràs coneixerà coneixerem coneixereu "
    "coneixeran mouré mouràs mourà mourem moureu mouran respondré "
    "respondràs respondrà respondrem respondreu respondran "
    "aprendré aprendràs aprendrà aprendrem aprendreu aprendran "
    "entendré entendràs entendrà entendrem entendreu entendran "
    "prometré prometràs prometrà prometrem prometreu prometran "
    "perdré perdràs perdrà perdrem perdreu perdran beuré beuràs "
    "beurà beurem beureu beuran veuré veuràs veurà veurem veureu "
    "veuran riuré riuràs riurà riurem riureu riuran trauré trauràs "
    "traurà traurem traureu trauran sortiré sortiràs sortirà "
    "sortirem sortireu sortiran creuré creuràs creurà creurem "
    "creureu creuran temeré temeràs temerà temerem temereu temeran "
    "doldré doldràs doldrà doldrem doldreu doldran prendré "
    "prendràs prendrà prendrem prendreu prendran correré correràs "
    "correrà correrem correreu correran naixeré naixeràs naixerà "
    "naixerem naixereu naixeran percebré percebràs percebrà "
    "percebrem percebreu percebran comprendré comprendràs "
    "comprendrà comprendrem comprendreu comprendran rebré rebràs "
    "rebrà rebrem rebreu rebran", "futuro"))
_FORMAS_CA.update(_formas(
    "faria faries faríem faríeu farien diria diries diríem diríeu "
    "dirien podria podries podríem podríeu podrien voldria voldries "
    "voldríem voldríeu voldrien sabria sabries sabríem sabríeu "
    "sabrien vindria vindries vindríem vindríeu vindrien tindria "
    "tindries tindríem tindríeu tindrien hauria hauries hauríem "
    "hauríeu haurien seria series seríem seríeu serien estaria "
    "estaries estaríem estaríeu estarien aniria aniries aniríem "
    "aniríeu anirien escriuria escriuries escriuríem escriuríeu "
    "escriurien viuria viuries viuríem viuríeu viurien coneixeria "
    "coneixeries coneixeríem coneixeríeu coneixerien mouria "
    "mouries mouríem mouríeu mourien respondria respondries "
    "respondríem respondríeu respondrien aprendria aprendries "
    "aprendríem aprendríeu aprendrien entendria entendries "
    "entendríem entendríeu entendrien prometria prometries "
    "prometríem prometríeu prometrien perdria perdries perdríem "
    "perdríeu perdrien beuria beuries beuríem beuríeu beurien "
    "veuria veuries veuríem veuríeu veurien riuria riuries riuríem "
    "riuríeu riurien trauria trauries trauríem trauríeu traurien "
    "sortiria sortiries sortiríem sortiríeu sortirien creuria "
    "creuries creuríem creuríeu creurien temeria temeries temeríem "
    "temeríeu temerien doldria doldries doldríem doldríeu doldrien "
    "prendria prendries prendríem prendríeu prendrien correria "
    "correries correríem correríeu correrien naixeria naixeries "
    "naixeríem naixeríeu naixerien percebria percebries percebríem "
    "percebríeu percebrien comprendria comprendries comprendríem "
    "comprendríeu comprendrien rebria rebries rebríem rebríeu "
    "rebrien", "condicional"))
_FORMAS_CA.update(_formas(
    "essent estant havent anant veient dient fent podent volent "
    "sabent venint sortint posant portant sentint dormint escrivint "
    "vivint coneixent movent responent aprenent entenent prometent "
    "perdent bevent rient somrient traient llegint seguint "
    "existint decidint advertint aconseguint servint vestint "
    "repetint preferint oferint patint creient tement dolent "
    "morint fugint prenent corrent naixent percebent comprenent "
    "rebent sostenint", "gerundio"))
_FORMAS_CA.update(_formas(
    "estat hagut anat vist dit fet pogut volgut sabut vingut sortit "
    "posat portat sentit dormit escrit viscut conegut mogut respost "
    "après entès promès perdut begut rigut somrigut tret llegit "
    "seguit existit decidit advertit aconseguit servit vestit "
    "repetit preferit ofert patit obert cobert descobert resolt "
    "mort cregut temut dolgut pres corregut nascut percebut comprès "
    "rebut influït destruït constituït sostingut", "participio"))
_FORMAS_CA.update(_formas(
    "ser estar haver anar veure dir fer poder voler saber venir "
    "tenir sortir posar portar sentir dormir escriure viure "
    "conèixer moure respondre aprendre entendre prometre perdre "
    "beure riure somriure treure llegir seguir existir decidir "
    "advertir aconseguir servir vestir repetir preferir oferir "
    "patir creure témer doldre morir fugir prendre córrer néixer "
    "percebre comprendre rebre sostenir", "infinitivo"))

_FORMAS_EN = {}
_FORMAS_EN.update(_formas(
    "am is are has have does do goes will shall", "presente"))
_FORMAS_EN["will"] = "futuro"
_FORMAS_EN["shall"] = "futuro"
_FORMAS_EN["would"] = "condicional"
_FORMAS_EN.update(_formas(
    "was were had did went saw said took came gave thought felt knew "
    "spoke wrote ran sat stood found told became left brought began "
    "drank sang swam drove rode broke chose forgot grew wore tore "
    "bore woke slept kept met paid sent built spent lost won heard "
    "held understood ate fell grew threw caught taught bought "
    "fought sought drew flew hid bit blew shook stole swore",
    "preterito"))
_RAICES_EN = {
    "movimiento": "walk run arrive leave enter cross climb fall jump "
                  "push pull escape march approach lift sit stand "
                  "go come get put".split(),
    "cambio": "change become break destroy leave abandon take bring "
              "make build open close start finish begin".split(),
    "percepcion": "look watch listen hear see feel touch notice "
                  "observe".split(),
    "cognicion": "think know remember imagine understand decide "
                 "choose consider analyse analyze study read".split(),
    "afecto": "love hate fear suffer enjoy desire hope worry "
              "surprise want".split(),
    "comunicacion": "speak talk ask answer explain tell shout "
                    "whisper call order promise deny affirm admit "
                    "confess announce warn show teach write say".split(),
}
_RAICES_EN_TODAS = {r for v in _RAICES_EN.values() for r in v} | {
    "work", "live", "wait", "need", "try", "help", "eat", "drink",
    "sleep", "wake", "find", "keep", "feel", "know", "think",
    "speak", "write", "read", "study", "watch", "listen", "look",
}

# Formas exactas con clase (raíces ambiguas: sal-, ve-, o-, ca-, hu-, le-,
# am-, sent-, cont-…): solo estas formas cuentan, no cualquier palabra que
# empiece igual («sala», «valor», «ojo», «casa», «humano», «letra», «amor»).
_FORMAS_CLASE = {}
for _clase, _texto in (
        ("movimiento",
         "sentaba sentó sentando sentado sentarse sienta sientan "
         "sale salen salía salió saliendo salir salido salimos salís "
         "salgo sales sube suben subía subió subiendo subir caí caíste "
         "cayó caímos caísteis cayeron cae caen caía cayendo caer "
         "huye huyen huía huyó huyendo huir surt surten sortia sortí "
         "sortint sortir vaig vas va anem aneu van anava anà anant "
         "anar vinc véns ve venim veniu vénen venia vingué venint "
         "venir"),
        ("percepcion",
         "veo ves ve vemos veis ven veía veías veíamos veíais veían "
         "vi viste vio vimos visteis vieron viendo ver oigo oyes oye "
         "oímos oís oyen oía oí oíste oyó oyeron oyendo oír veig "
         "veus veu veiem veieu veuen veia veies vèiem vèieu veien "
         "viu veren veient veure sento sents sent sentim sentiu "
         "senten sentia sentí sentint sentir"),
        ("cognicion",
         "sé sabes sabe sabemos sabéis saben sabía supo saber sé "
         "saps sap sabem sabeu saben sabia sabé sabent saber creo "
         "crees cree creemos creéis creen creía creyó creer crea "
         "creas crean creaba creó crear crec creus creu creiem creieu "
         "creuen creia cregué creient creure"),
        ("afecto",
         "amo amas ama amamos amáis aman amaba amó amando amado amar "
         "estimo estimes estima estimem estimeu estimen estimava "
         "estimà estimant estimat estimar quiero quieres quiere "
         "queremos queréis quieren quería quiso querer vull vols vol "
         "volem voleu volen volia volgué volent voler"),
        ("comunicacion",
         "leo lees lee leemos leéis leen leía leí leíste leyó leyeron "
         "leyendo leer digo dices dice decimos decís dicen decía "
         "dije dijiste dijo dijeron diciendo decir llegeixo "
         "llegeixes llegeix llegim llegiu llegeixen llegia llegí "
         "llegint llegir dic dius diu diem dieu diuen deia digué "
         "dient dir cuento cuentas cuenta contamos contáis cuentan "
         "contaba contó contando contado contar conto contes conta "
         "contem conteu conten contava contà contant contat contar "
         "compto compta comptem compteu compten comptava comptà "
         "comptant comptat comptar")):
    for _f in _texto.split():
        _FORMAS_CLASE[_f] = _clase

_MARCA_PREGUNTA = ("¿", "?")
_MARCA_EXCLAMACION = ("!", "¡")
_MARCA_NEGACION = (" no ", " ni ", " nunca ", " jamás ", " nada ", " nadie ",
                   " tampoco ", "pero no", "sin ", " mai ", " res ",
                   " ningú ", " tampoc ", " not ", " never ", " nothing ",
                   " nobody ")
_MARCA_HEDGE = ("quizá", "quizás", "tal vez", "acaso", "parec", "deb",
                "podr", "deber", "seguramente", "probable", "potser",
                "tal vegada", "sembl", "maybe", "perhaps", "probably",
                "seem")
_MARCA_MODAL_FUERTE = ("tenemos que", "hay que", "debo", "debes", "debe",
                       "tiene que", "es necesario", "no puedo",
                       "no podemos", "hem de", "cal que", "haig de",
                       "has de", "ha de", "és necessari", "no puc",
                       "no podem", "have to", "has to", "must",
                       "need to", "cannot", "can't")

# Palabras funcionales distintivas para detectar el idioma del texto.
_FUNCIONALES = {
    "es": {"los", "las", "unos", "unas", "y", "por", "para", "con",
           "sin", "también", "muy", "más", "este", "esta", "estos",
           "estas", "ese", "esa", "eso", "su", "sus", "yo", "tú",
           "él", "ella", "nosotros", "vosotros", "ellos", "ellas",
           "cuando", "donde", "como", "porque", "pero", "también",
           "había", "estaba", "era", "fue", "dijo", "hacia", "desde",
           "hasta", "entre", "sobre", "también", "ya", "muy"},
    "ca": {"els", "les", "uns", "unes", "i", "per", "amb", "sense",
           "també", "molt", "més", "aquest", "aquesta", "aquests",
           "aquestes", "aquell", "aquella", "això", "seu", "seva",
           "seus", "seves", "meu", "meva", "teu", "teva", "jo", "tu",
           "ell", "ella", "nosaltres", "vosaltres", "ells", "elles",
           "quan", "on", "com", "perquè", "però", "és", "hi", "havia",
           "estava", "era", "fou", "digué", "cap", "des", "fins",
           "entre", "sobre", "ja", "molt", "també"},
    "en": {"the", "a", "an", "and", "or", "but", "if", "when",
           "where", "how", "because", "also", "very", "more",
           "already", "this", "that", "these", "those", "his", "her",
           "its", "their", "my", "your", "our", "him", "them", "me",
           "you", "us", "is", "are", "was", "were", "be", "been",
           "have", "has", "had", "do", "does", "did", "will", "would",
           "can", "could", "should", "not", "in", "on", "at", "to",
           "from", "with", "without", "about", "between", "until",
           "since", "he", "she", "it", "we", "they", "i"},
}


def _detectar_idioma(texto):
    """es/ca/en por palabras funcionales distintivas (None si no se sabe)."""
    puntos = {"es": 0, "ca": 0, "en": 0}
    for tok in palabras(texto or "")[:4000]:
        t = tok.lower()
        for idi in puntos:
            if t in _FUNCIONALES[idi]:
                puntos[idi] += 1
    mejor = max(puntos, key=lambda k: puntos[k])
    if puntos[mejor] < 3:
        return None
    # empate es/ca: los acentos graves y la ç deciden a favor del catalán
    if puntos["es"] == puntos["ca"] and re.search(r"[àèòïç]", texto or ""):
        return "ca"
    return mejor


def _limpiar_forma(palabra):
    """Forma comparable: minúsculas, acentos CONSERVADOS, sin clíticos."""
    p = (palabra or "").strip().lower().strip("«»“”\"'’‘()[]{}.,;:!?¿¡—–-")
    # elisión catalana: l'aire, d'una, s'hi… (la forma verbal va detrás)
    p = re.sub(r"^(?:l|d|s|m|t|n|hi)'", "", p)
    p = p.replace("’", "'")
    if p.endswith("'s"):
        p = p[:-2]
    # enclíticos es/ca: míralo, dímelo, anar-se'n, dir-li, mirar-ho…
    for _ in range(2):
        m = re.search(
            r"-(?:me|te|se|nos|os|lo|la|le|los|las|les|em|et|es|ens|"
            r"us|hi|ho|ne|en|li|els|n|se'n)$", p)
        if m and len(p[:m.start()]) >= 3:
            p = p[:m.start()]
        else:
            break
    return p


_RAICES_ORDENADAS = sorted(_RAICES_TODAS, key=len, reverse=True)
_RAICES_EN_ORDENADAS = sorted(_RAICES_EN_TODAS, key=len, reverse=True)
_CLASE_RAICES_ORDENADAS = {
    clase: sorted(raices.items(), key=lambda kv: -len(kv[0]))
    for clase, raices in _RAICES_POR_CLASE.items()}
_TIEMPO_CACHE = {}
_CLASE_CACHE = {}


def _tiempo_por_raiz(p, idioma):
    """Raíz conocida + desinencia del idioma/conjugación -> tiempo."""
    idiomas = [idioma] if idioma in ("es", "ca", "en") else []
    if not idiomas:
        # orden por marcas gráficas: à/è/ò/ï/ç -> ca; ñ -> es
        if re.search(r"[àèòïç]", p):
            idiomas = ["ca", "es", "en"]
        elif "ñ" in p:
            idiomas = ["es", "ca", "en"]
        else:
            idiomas = ["es", "ca", "en"]
    for idi in idiomas:
        if idi == "en":
            t = _tiempo_en(p)
            if t:
                return t
            continue
        for raiz in _RAICES_ORDENADAS:
            if not p.startswith(raiz) or len(p) == len(raiz):
                continue
            resto = p[len(raiz):]
            conj = _RAICES_TODAS[raiz]
            # lleg-: es ar (llega/llegaba/llegó) · ca ir (llegeix/llegia)
            conjs = [conj]
            if raiz == "lleg":
                conjs = ["ar", "ir"] if idi == "es" else ["ir", "ar"]
            if raiz == "sent":
                conjs = ["ir"]
            for c in conjs:
                t = _DESINENCIAS.get((idi, c), {}).get(resto)
                if t:
                    return t
            # formas con yod: cayó/leyó/oyó/huyó/construyó (raíz + yó)
            if idi == "es" and resto in ("yó", "yeron"):
                return "preterito"
            if idi == "es" and resto == "yendo":
                return "gerundio"
            if idi == "es" and resto in ("ye", "yen"):
                return "presente"
    return None


def _tiempo_en(p):
    if p in _FORMAS_EN:
        return _FORMAS_EN[p]
    if p in _NO_VERBO or len(p) < 3:
        return None
    for raiz in _RAICES_EN_ORDENADAS:
        if p == raiz:
            return "presente"
        if p.startswith(raiz):
            resto = p[len(raiz):]
            if resto in ("s", "es"):
                return "presente"
            if resto in ("ed", "d"):
                return "preterito"
            if resto == "ing":
                return "gerundio"
            if raiz.endswith("y") and resto in ("ies", "ied"):
                return "presente" if resto == "ies" else "preterito"
            if raiz.endswith("e") and resto == "d":
                return "preterito"
    # -ed/-ing con raíz no listada: walked/looked ya están; «opened»,
    # «smiled»… se acepta con tallo >= 3 y fuera de exclusiones.
    if p.endswith("ed") and len(p) >= 5:
        return "preterito"
    if p.endswith("ing") and len(p) >= 6:
        return "gerundio"
    return None


def tiempo_verbal(palabra, idioma=None):
    """Tiempo/modo identificable de una forma verbal (None si no consta).

    idioma: "es" | "ca" | "en" | None (unión, con desambiguación por
    acentos). Devuelve presente/preterito/imperfecto/futuro/condicional/
    gerundio/participio/infinitivo/subjuntivo. Nunca inventa: una palabra
    acabada en -ó/-é/-í que no es raíz verbal conocida (dominó, café,
    maní) devuelve None, igual que casa/calle/valor/ojo.
    """
    p = _limpiar_forma(palabra)
    clave_cache = (p, idioma)
    if clave_cache in _TIEMPO_CACHE:
        return _TIEMPO_CACHE[clave_cache]
    resultado = _tiempo_verbal_sin_cache(p, idioma)
    if len(_TIEMPO_CACHE) > 30000:
        _TIEMPO_CACHE.clear()
    _TIEMPO_CACHE[clave_cache] = resultado
    return resultado


def _tiempo_verbal_sin_cache(p, idioma):
    if len(p) < 2 or not any(c.isalpha() for c in p):
        return None
    if p in _NO_VERBO:
        return None
    lexicones = {"es": _FORMAS_ES, "ca": _FORMAS_CA, "en": _FORMAS_EN}
    orden = [idioma] if idioma in lexicones else (
        ["ca", "es", "en"] if re.search(r"[àèòïç]", p)
        else ["es", "ca", "en"])
    for idi in orden:
        if p in lexicones[idi]:
            return lexicones[idi][p]
    return _tiempo_por_raiz(p, idioma)


def clase_verbal(palabra, idioma=None):
    """Clase semántica por la raíz, con desinencia verbal válida.

    Una raíz corta no basta: «ca-» solo cuenta en cae/cayó/caía, no en
    casa/calle/cama/campo; «v-» en vio/veía, no en valor/ventana;
    «o-» en oyó/oía, no en ojo/oreja/olor; «le-» en lee/leía, no en
    letra/lejos/lento; «am-» en ama/amaba, no en amor/amigo/amable.
    """
    p = _limpiar_forma(palabra)
    clave_cache = (p, idioma)
    if clave_cache in _CLASE_CACHE:
        return _CLASE_CACHE[clave_cache]
    resultado = _clase_verbal_sin_cache(p, idioma)
    if len(_CLASE_CACHE) > 30000:
        _CLASE_CACHE.clear()
    _CLASE_CACHE[clave_cache] = resultado
    return resultado


def _clase_verbal_sin_cache(p, idioma):
    if len(p) < 2 or p in _NO_VERBO:
        return None
    if p in _FORMAS_CLASE:
        return _FORMAS_CLASE[p]
    idiomas = [idioma] if idioma in ("es", "ca", "en") else ["es", "ca", "en"]
    for idi in idiomas:
        if idi == "en":
            for clase, raices in _RAICES_EN.items():
                for raiz in raices:
                    if p == raiz or (p.startswith(raiz) and p[len(raiz):]
                                     in ("s", "es", "ed", "d", "ing",
                                         "ies", "ied")):
                        return clase
            continue
        for clase, raices in _RAICES_POR_CLASE.items():
            for raiz, conj in _CLASE_RAICES_ORDENADAS[clase]:
                if not p.startswith(raiz) or len(p) == len(raiz):
                    continue
                resto = p[len(raiz):]
                conjs = [conj]
                if raiz == "lleg":
                    conjs = ["ar", "ir"] if idi == "es" else ["ir", "ar"]
                for c in conjs:
                    if resto in _DESINENCIAS_CLASE.get((idi, c), set()):
                        return clase
    return None


# La misma escena se analiza hasta tres veces (capa literaria, arco narrativo
# y escenas por categoría): se cachea por contenido. Solo se cachean tramos
# cortos (escenas) para no retener manuscritos enteros en memoria.
_LING_CACHE = {}


def analizar_linguistica(texto, idioma=None):
    """Capa 2: rasgos lingüísticos del texto y por oración.

    Devuelve totales útiles a las demás capas (densidad verbal, distribución de
    tiempos, tipos de oración) y una lista por oración con su perfil. Toda la
    información es OBSERVACIÓN: lo que se interprete con ella va en la capa 5.

    Tiempos: solo formas identificables (raíz+desinencia, lexicon irregular
    y perífrasis: ca «va cantar» pretérito, es/ca «va a cantar» futuro,
    «ha cantado/ha cantat/has walked» perfecto, «está cantando» presente,
    en «will/would + verbo» futuro/condicional). El presente NO es el
    residual: participios e infinitivos tienen su propio contador y las
    desinencias ambiguas es -amos/-imos no se cuentan en ningún tiempo.
    """
    if idioma not in ("es", "ca", "en"):
        idioma = _detectar_idioma(texto)
    clave = (texto, idioma) if len(texto) <= 8000 else None
    if clave is not None:
        cacheado = _LING_CACHE.get(clave)
        if cacheado is not None:
            return cacheado
    oraciones = _posiciones(texto)
    perfiles = []
    totales = {"oraciones": len(oraciones), "verbos": 0,
               "movimiento": 0, "cambio": 0, "percepcion": 0,
               "cognicion": 0, "afecto": 0, "comunicacion": 0,
               "pretérito": 0, "preterito": 0, "imperfecto": 0,
               "presente": 0, "futuro": 0, "condicional": 0,
               "gerundio": 0, "participio": 0, "infinitivo": 0,
               "subjuntivo": 0, "perfecto": 0,
               "preguntas": 0, "exclamaciones": 0, "negaciones": 0,
               "hedges": 0, "modales": 0, "interrupciones": 0,
               "idioma": idioma,
               "criterio_tiempos": (
                   "formas verbales identificables por raíz+desinencia, "
                   "lexicon irregular y perífrasis; presente no residual; "
                   "participio/infinitivo/subjuntivo aparte; es "
                   "-amos/-imos ambiguos no contados")}
    _PRON_SUJETO = {
        "yo", "tú", "él", "ella", "usted", "nosotros", "nosotras",
        "vosotros", "vosotras", "ellos", "ellas", "ustedes",
        "jo", "tu", "ell", "vostè", "nosaltres", "vosaltres", "ells",
        "elles", "i", "you", "he", "she", "it", "we", "they"}
    _AUX_PERFECTO = {"he", "has", "ha", "hemos", "habéis", "han",
                     "hem", "heu", "have", "had"}
    _AUX_ESTAR_PRES = {"estoy", "estás", "está", "estamos", "estáis",
                       "están", "estic", "estàs", "està", "estem",
                       "esteu", "estan", "am", "is", "are"}
    _AUX_ESTAR_PAS = {"estaba", "estabas", "estábamos", "estabais",
                      "estaban", "estava", "estaves", "estàvem",
                      "estàveu", "estaven", "was", "were"}
    _IR_PRESENTE = {"voy", "vas", "va", "vamos", "vais", "van",
                    "vaig", "anem", "aneu"}
    for texto_o, inicio in oraciones:
        toks = palabras(texto_o)
        if not toks:
            continue
        clase = {}
        tiempo = {}
        bajos = [_limpiar_forma(t) for t in toks]
        saltar = set()

        def _contar(tv, tok=None):
            if tv:
                tiempo[tv] = tiempo.get(tv, 0) + 1
                totales["verbos"] += 1
            if tok is not None:
                cv = clase_verbal(tok, idioma)
                if cv:
                    clase[cv] = clase.get(cv, 0) + 1
                    if cv in totales:
                        totales[cv] += 1

        for i, t in enumerate(toks):
            if i in saltar:
                continue
            bajo = bajos[i]
            siguiente = bajos[i + 1] if i + 1 < len(toks) else ""
            tv_sig = tiempo_verbal(siguiente, idioma) if siguiente else None
            # ── perífrasis (se cuenta una vez, no auxiliar + forma) ──
            # ca pretérito perifrástico: vaig/vas/va/vam/vau/van + infinitivo
            if idioma == "ca" and bajo in ("vaig", "vas", "va", "vam",
                                           "vau", "van") \
                    and tv_sig == "infinitivo":
                _contar("preterito", siguiente)
                saltar.add(i + 1)
                continue
            # es/ca futuro perifrástico: ir a + infinitivo
            if bajo in _IR_PRESENTE and siguiente == "a" \
                    and i + 2 < len(toks) \
                    and tiempo_verbal(bajos[i + 2], idioma) == "infinitivo":
                _contar("futuro", bajos[i + 2])
                saltar.update((i + 1, i + 2))
                continue
            # perfecto: ha cantado / ha cantat / has walked
            if bajo in _AUX_PERFECTO and tv_sig in ("participio",
                                                    "preterito"):
                _contar("perfecto", siguiente)
                saltar.add(i + 1)
                continue
            # continuo: está cantando / està cantant / is walking
            if bajo in _AUX_ESTAR_PRES and tv_sig == "gerundio":
                _contar("presente", siguiente)
                saltar.add(i + 1)
                continue
            if bajo in _AUX_ESTAR_PAS and tv_sig == "gerundio":
                _contar("imperfecto", siguiente)
                saltar.add(i + 1)
                continue
            # en will/would + verbo base
            if idioma == "en" and bajo in ("will", "shall", "would") \
                    and siguiente and siguiente not in _NO_VERBO:
                _contar("futuro" if bajo != "would" else "condicional",
                        siguiente)
                saltar.add(i + 1)
                continue
            tv = tiempo_verbal(t, idioma)
            if not tv and i > 0 and bajos[i - 1] in _PRON_SUJETO \
                    and bajo not in _NO_VERBO:
                # presente por contexto: pronombre sujeto + desinencia de
                # presente de un verbo no listado («ella zapatea»,
                # «she walks», «ells ballen»). Sin pronombre no se inventa.
                if idioma == "en":
                    if bajos[i - 1] in ("he", "she", "it") \
                            and re.search(r"(?:s|es)$", bajo) \
                            and len(bajo) >= 4:
                        tv = "presente"
                    elif bajos[i - 1] in ("i", "you", "we", "they") \
                            and bajo in _RAICES_EN_TODAS:
                        tv = "presente"
                elif re.search(
                        r"(?:o|as|a|áis|an|es|e|emos|éis|en|ís|em|eu|"
                        r"eix|eixen)$", bajo) and len(bajo) >= 4:
                    tv = "presente"
            if not tv and i > 0 and bajos[i - 1] in ("se", "es") \
                    and idioma in ("es", "ca") \
                    and re.search(r"(?:a|e|an|en|em|eu)$", bajo) \
                    and len(bajo) >= 4 and bajo not in _NO_VERBO:
                tv = "presente"
            _contar(tv, t)
        bajo_o = texto_o.lower()
        perfil = {
            "texto": texto_o, "inicio": inicio,
            "palabras": len(toks),
            "verbos": sum(tiempo.values()),
            "clases": clase,
            "tiempos": tiempo,
            "pregunta": any(m in texto_o for m in _MARCA_PREGUNTA),
            "exclamacion": any(m in texto_o for m in _MARCA_EXCLAMACION),
            "negacion": any(m in " %s " % bajo_o for m in _MARCA_NEGACION),
            "hedge": any(m in bajo_o for m in _MARCA_HEDGE),
            "modal": any(m in bajo_o for m in _MARCA_MODAL_FUERTE),
            "interrumpida": texto_o.rstrip().endswith(("—", "…", "-"))
            or " —" in texto_o or " […]" in texto_o,
        }
        for tv, n in tiempo.items():
            if tv in totales:
                totales[tv] += n
            if tv == "preterito":
                totales["pretérito"] += n
        for campo_perfil, campo in (("pregunta", "preguntas"),
                                    ("exclamacion", "exclamaciones"),
                                    ("negacion", "negaciones"),
                                    ("hedge", "hedges"),
                                    ("modal", "modales"),
                                    ("interrumpida", "interrupciones")):
            if perfil[campo_perfil]:
                totales[campo] += 1
        perfiles.append(perfil)
    totales["densidad_verbal"] = round(
        totales["verbos"] / max(1, sum(p["palabras"] for p in perfiles)), 3)
    salida = {"totales": totales, "oraciones": perfiles}
    if clave is not None:
        if len(_LING_CACHE) > 150:
            _LING_CACHE.pop(next(iter(_LING_CACHE)))
        _LING_CACHE[clave] = salida
    return salida


# ═══════════════════════════════════════════════════════════════════════
#  CAPA 1 · DOCUMENTAL
# ═══════════════════════════════════════════════════════════════════════
# Reconstruye la estructura REAL del documento. Nada de lo de aquí interpreta:
# solo mide dónde empieza y acaba cada pieza y qué tipo es.

# Criterio general de capítulo (es/ca/en): es capítulo SOLO un encabezado
# «Capítulo/Capítol/Chapter N» o un título numerado «N. Título» con cuerpo
# detrás. Prólogo/pròleg, índice/índex, prefacio, introducción, epílogo,
# agradecimientos, dedicatoria, apéndice, bibliografía, glosario,
# presentación, advertencia, conclusión y nota del autor son SECCIONES,
# no capítulos: se devuelven en secciones() con es_capitulo=False y nunca
# cuentan en total_capitulos (27 capítulos + prólogo + índice = 27, no 28).
_RE_CAPITULO = re.compile(
    r"^\s*(?:cap[íi]tulo|cap[íi]tol|chapter)\s+"
    r"([0-9]+|[IVXLCDM]+|primero|segundo|tercero|cuarto|quinto|sexto|"
    r"séptimo|septimo|octavo|noveno|décimo|decimo|primer|segon|tercer|"
    r"quart|cinquè|sisè|setè|vuitè|novè|desè|one|two|three|four|"
    r"five|six|seven|eight|nine|ten|final|último|ultimo|últim|"
    r"ultim|last)"
    r"(?:\s*[\.\-–—:]\s*(.+?))?\s*$", re.I)
_RE_CAPITULO_NUM = re.compile(
    r"^\s*([0-9]{1,3})\s*[\.\)\-–—:]\s+(.+?)\s*$")
_RE_SECCION = re.compile(
    r"^\s*(pr[óo]logo|pr[òo]leg|prologue|prefacio|prefaci|preface|"
    r"[íi]ndice|[íi]ndex|index|contents|sumario|sumari|"
    r"introducci[óo]n|introducci[óo]|introduction|"
    r"ep[íi]logo|ep[íi]leg|epilogue|agradecimientos|agradeciments|"
    r"acknowledgements|acknowledgments|dedicatoria|dedicat[òo]ria|"
    r"dedication|ap[ée]ndice|ap[èe]ndix|appendix|bibliograf[íi]a|"
    r"bibliografia|bibliography|glosario|glossari|glossary|"
    r"presentaci[óo]n|presentaci[óo]|presentation|advertencia|"
    r"advertiment|conclusi[óo]n|conclusi[óo]|conclusion|"
    r"nota del autor|nota de la autora|nota de l'autor|"
    r"nota de l'autora|author'?s note|portada|cr[ée]ditos|"
    r"cr[èe]dits|copyright|contraportada|sinopsis|sinopsi|synopsis)"
    r"(?:\s*[\.\-–—:]\s*(.+?))?\s*$", re.I)
_RE_SENAL_TITULO = re.compile(
    r"^\s*(?:cap[íi]tulo|cap[íi]tol|chapter)\b", re.I)
# Diàleg amb guió: —/– i també -- de Gutenberg (Quiroga: 747 línies).
_RE_DIALOGO_RAYA = re.compile(r"^\s*(?:[—–]|--(?=\S)|-\s)")
# Parlant de teatre: «Comte d'Orlof: ...» (Guimerà) o nom en
# majúscules sol en una línia (Earnest: «JACK.»).
_RE_HABLANTE_TEATRO = re.compile(
    r"^([A-ZÀ-Þ][\wÀ-ÿ']+(?:\s+(?:de|del|la|el)\s+"
    r"[A-ZÀ-Þ][\wÀ-ÿ']+|\s+[dl]['’][A-ZÀ-Þ][\wÀ-ÿ']+"
    r"|\s+[A-ZÀ-Þ][\wÀ-ÿ']+){0,2})"
    r"(?:\s*,\s*_[^_]{1,40}_)?\s*:\s+\S")
_RE_HABLANTE_CAPS = re.compile(
    r"^([A-ZÀ-Þ][A-ZÀ-Þ']+(?:\s+[A-ZÀ-Þ][A-ZÀ-Þ']+){0,2})\.?$")
_RE_DIALOGO_COMILLA = re.compile(r"^\s*[«“\"]\s*")
_RE_DIALOGO_INTERNO = re.compile(r"[«“\"]([^«»“”\"]{3,})[»”\"]")
_RE_SEparador_ESCENA = re.compile(r"^\s*(?:\*\s*){3,}$|^\s*#\s*$|"
                                  r"^\s*…{3,}\s*$|^\s*-\s*-\s*-\s*$", re.M)
_NOMBRE_RE = (r"[A-ZÁÉÍÓÚÜÑÀÈÌÒÙÄËÏÖÜÇ][a-záéíóúüñàèìòùäëïöüç']+"
              r"(?:\s+[A-ZÁÉÍÓÚÜÑÀÈÌÒÙÄËÏÖÜÇ]"
              r"[a-záéíóúüñàèìòùäëïöüç']+)?")
_RE_ATRIBUCION = re.compile(
    r"(?:—|,|\s)\s*(?:dij[oa]|respondi[óo]|contest[óo]|pregunt[óo]|"
    r"añadi[óo]|continu[óo]|murmur[óo]|susurr[óo]|grit[óo]|exclam[óo]|"
    r"afirm[óo]|neg[óo]|replic[óo]|insisti[óo]|explic[óo]|coment[óo]|"
    r"concluy[óo]|interrumpi[óo]|admiti[óo]|confes[óo]|orden[óo]|"
    r"suplic[óo]|amenaz[óo]|bram[óo]|suspir[óo]|sonri[óo]|"
    r"advirti[óo]|anunci[óo]|asegur[óo]|digué|respongué|preguntà|"
    r"afegí|continuà|murmurà|xiuxiuejà|cridà|exclamà|afirmà|negà|"
    r"replicà|insistí|explicà|comentà|conclogué|interrompé|admeté|"
    r"confessà|ordenà|suplicà|amenaçà|sospirà|somrigué|advertí|"
    r"anuncià|assegurà|said|replied|asked|added|continued|murmured|"
    r"whispered|shouted|exclaimed|affirmed|denied|insisted|"
    r"explained|commented|concluded|interrupted|admitted|"
    r"confessed|ordered|begged|threatened|sighed|smiled|warned|"
    r"announced|assured)\s+"
    r"(?:el|la|los|las|els|les|the)?\s*(" + _NOMBRE_RE + r")", re.U)
_RE_MARCA_TEMPORAL = re.compile(
    r"\b(?:\d{1,2}[:hH]\d{2}|a las \d|a les \d|"
    r"d[íi]as? despu[ée]s|dies despr[ée]s|"
    r"a la (?:mañana|tarde|noche|hora)|al (?:d[íi]a|amanecer|anochecer)|"
    r"al mat[íi]|a la tarda|a la nit|al capvespre|"
    r"aquel (?:d[íi]a|año|momento|instante)|esa (?:misma )?(?:noche|tarde|"
    r"mañana|semana)|aquell (?:dia|any|moment|instant)|"
    r"aquella (?:mateixa )?(?:nit|tarda|setmana)|"
    r"horas despu[ée]s|minutos despu[ée]s|hores despr[ée]s|"
    r"minuts despr[ée]s|semanas despu[ée]s|setmanes despr[ée]s|"
    r"meses despu[ée]s|mesos despr[ée]s|años despu[ée]s|"
    r"anys despr[ée]s|al cabo de|al cap de|poco despu[ée]s|"
    r"poc despr[ée]s|entonces|llavors|then|later|luego|m[áa]s tarde|"
    r"m[ée]s tard|mientras tanto|mentrestant|meanwhile|"
    r"aquella noche|aquella nit|that night|"
    r"d[íi]as? m[áa]s tarde|dies m[ée]s tard|"
    r"la noche siguiente|la nit seg[üu]ent|el d[íi]a siguiente|"
    r"el dia seg[üu]ent|the next day|the following day|"
    r"a la mañana siguiente|a la tarde siguiente|"
    r"al mat[íi] seg[üu]ent|a la tarda seg[üu]ent|"
    r"\d{1,2}\s+de\s+(?:enero|febrero|marzo|abril|mayo|junio|julio|"
    r"agosto|septiembre|octubre|noviembre|diciembre|gener|febrer|"
    r"març|abril|maig|juny|juliol|agost|setembre|octubre|novembre|"
    r"desembre)|"
    r"(?:enero|febrero|marzo|abril|mayo|junio|julio|agosto|"
    r"septiembre|octubre|noviembre|diciembre|gener|febrer|març|"
    r"abril|maig|juny|juliol|agost|setembre|octubre|novembre|"
    r"desembre|january|february|march|april|may|june|july|august|"
    r"september|october|november|december)\s+de\s+\d{4}|"
    r"en\s+\d{4}|in\s+\d{4}|hac[íi]a\s+(?:años|meses|d[íi]as)|"
    r"feia\s+(?:anys|mesos|dies)|"
    r"verano|invierno|otoño|primavera|estiu|hivern|tardor|"
    r"summer|winter|autumn|spring|"
    r"cap[íi]tulo\s+\d+|cap[íi]tol\s+\d+|chapter\s+\d+)\b", re.I | re.U)
_RE_MARCA_ESPACIAL = re.compile(
    r"\b(?:calle|avenida|plaza|paseo|carretera|camino|habitaci[óo]n|"
    r"carrer|avinguda|plaça|passeig|carretera|cam[íi]|habitaci[óo]|"
    r"street|avenue|square|road|room|"
    r"cuarto|sala|cocina|pasillo|escalera|portal|edificio|casa|piso|"
    r"cuina|passad[íi]s|escala|edifici|casa|pis|"
    r"kitchen|hallway|stairs|building|house|flat|apartment|"
    r"apartamento|despacho|oficina|laboratorio|iglesia|colegio|instituto|"
    r"apartament|despatx|oficina|laboratori|esgl[ée]sia|col[·.]legi|"
    r"institut|office|laboratory|church|school|"
    r"universidad|hospital|estaci[óo]n|aeropuerto|puerto|playa|"
    r"universitat|hospital|estaci[óo]|aeroport|port|platja|"
    r"university|hospital|station|airport|harbour|harbor|beach|"
    r"campo|bosque|monte|montaña|r[íi]o|lago|parque|jard[íi]n|"
    r"camp|bosc|muntanya|riu|llac|parc|jard[íi]|"
    r"field|forest|mountain|river|lake|park|garden|"
    r"bar|restaurante|cafeter[íi]a|tienda|mercado|hotel|c[áa]rcel|"
    r"restaurant|cafeteria|botiga|mercat|hotel|pres[óo]|"
    r"restaurant|cafe|shop|market|hotel|prison|"
    r"comisar[íi]a|juzgado|f[áa]brica|taller|granja|cabaña|castillo|"
    r"comissaria|jutjat|f[àa]brica|taller|granja|cabana|castell|"
    r"police station|court|factory|workshop|farm|cabin|castle|"
    r"palacio|museo|biblioteca|teatro|cine|estadio|gimnasio|"
    r"palau|museu|biblioteca|teatre|cine|estadi|gimn[àa]s|"
    r"palace|museum|library|theatre|theater|cinema|stadium|gym|"
    r"azotea|s[óo]tano|garaje|aparcamiento|tren|autob[úu]s|coche|"
    r"terrat|soterrani|garatge|aparcament|tren|autob[úu]s|cotxe|"
    r"roof|basement|garage|car park|train|bus|car|"
    r"barco|avi[óo]n|bicicleta|moto|vaixell|avi[óo]|bicicleta|moto|"
    r"boat|plane|bicycle|motorbike)\b", re.I | re.U)

_SUBTIPO_SECCION = {
    "índice": "indice", "indice": "indice", "índex": "indice",
    "index": "indice", "contents": "indice", "sumario": "indice",
    "sumari": "indice",
}


def secciones(texto):
    """Secciones del documento: capítulos y secciones que NO son capítulo.

    Cada sección: {inicio, fin, numero, titulo, encabezado, tipo,
    subtipo, es_capitulo, texto}. tipo es "capitulo", "indice" o
    "seccion_no_capitulo"; subtipo conserva la palabra del encabezado
    (prólogo, epílogo, agradecimientos…).
    """
    candidatos = []
    for m in re.finditer(r"^[^\n]+$", texto, re.M):
        pos, linea = m.start(), m.group(0)
        limpia = linea.strip()
        if not limpia or len(limpia) > 110:
            continue
        # Entrada de índice con página («12. Título · pág. 154»,
        # «12. Títol · pàg. 154», «12. Title .... 154»): nunca es
        # capítulo ni sección, es una línea del índice.
        if re.search(r"(?:p[áaà]g(?:ina)?\.?|page)\s*\.?\s*\d+\s*$",
                     limpia, re.I) or re.search(r"\.{3,}\s*\d+\s*$",
                                                 limpia):
            continue
        mcap = _RE_CAPITULO.match(limpia)
        if mcap:
            candidatos.append({
                "inicio": pos, "numero": mcap.group(1),
                "titulo": (mcap.group(2) or "").strip(" .-–—:") or None,
                "encabezado": limpia[:90], "tipo": "capitulo",
                "subtipo": "capitulo", "es_capitulo": True,
                "explicito": True})
            continue
        msec = _RE_SECCION.match(limpia)
        if msec:
            palabra = msec.group(1).lower()
            subtipo = _SUBTIPO_SECCION.get(palabra, palabra)
            candidatos.append({
                "inicio": pos, "numero": None,
                "titulo": (msec.group(2) or "").strip(" .-–—:") or None,
                "encabezado": limpia[:90],
                "tipo": "indice" if subtipo == "indice"
                        else "seccion_no_capitulo",
                "subtipo": subtipo, "es_capitulo": False,
                "explicito": True})
            continue
        mnum = _RE_CAPITULO_NUM.match(limpia)
        if mnum and len(limpia) < 90 and not limpia.lower().startswith(
                ("http", "www", "pág", "pag", "pàg", "isbn")):
            candidatos.append({
                "inicio": pos, "numero": mnum.group(1),
                "titulo": mnum.group(2).strip(" .-–—:"),
                "encabezado": limpia[:90], "tipo": "capitulo",
                "subtipo": "capitulo", "es_capitulo": True,
                "explicito": False})

    candidatos.sort(key=lambda c: c["inicio"])
    # cuerpo hasta el siguiente candidato: un capítulo de verdad tiene
    # cuerpo detrás; una entrada de índice, no.
    for i, c in enumerate(candidatos):
        siguiente = (candidatos[i + 1]["inicio"]
                     if i + 1 < len(candidatos) else len(texto))
        c["cuerpo"] = siguiente - c["inicio"]

    # ── el índice no son capítulos ──
    # 1) Numerado con cuerpo diminuto y otro encabezado cerca: entrada de
    #    índice (o mención), salvo texto muy corto sin estructura.
    # 2) Mismo número repetido: si una aparición tiene cuerpo diminuto y
    #    otra cuerpo real, la diminuta es la entrada de índice. Si ambas
    #    tienen cuerpo real (partes que renumeran), se conservan las dos.
    por_numero = {}
    for c in candidatos:
        if c["es_capitulo"] and c["numero"] is not None:
            por_numero.setdefault(str(c["numero"]).lower(), []).append(c)
    descartar = set()
    for grupo in por_numero.values():
        if len(grupo) < 2:
            continue
        mayor = max(c["cuerpo"] for c in grupo)
        for c in grupo:
            if c["cuerpo"] < 400 <= mayor:
                descartar.add(id(c))
    reales = []
    for i, c in enumerate(candidatos):
        if id(c) in descartar:
            continue
        if c["es_capitulo"] and not c["explicito"] \
                and c["cuerpo"] < 200 and i + 1 < len(candidatos) \
                and len(texto) >= 2000:
            continue
        if c["es_capitulo"] and c["cuerpo"] < 120 \
                and i + 1 < len(candidatos) and len(texto) >= 2000:
            continue
        reales.append(c)

    for i, c in enumerate(reales):
        c["fin"] = (reales[i + 1]["inicio"] if i + 1 < len(reales)
                    else len(texto))
        c["texto"] = texto[c["inicio"]:c["fin"]]
        c.pop("cuerpo", None)
        c.pop("explicito", None)
    return reales


def capitulos(texto):
    """Capítulos reales con su posición. No inventa ninguno.

    SOLO capítulos: prólogo, índice, epílogo y demás secciones quedan
    fuera (ver secciones()). Un libro de 27 capítulos con prólogo e
    índice devuelve 27, no 28.
    """
    return [c for c in secciones(texto) if c["es_capitulo"]]


def parrafos(texto):
    """Párrafos con posición. Une las líneas partidas (salida de PDF/OCR)."""
    salida = []
    for bloque in re.split(r"\n\s*\n", texto):
        lineas = [l.strip() for l in bloque.split("\n") if l.strip()]
        if not lineas:
            continue
        actual = [lineas[0]]
        anchos = sorted(len(l) for l in lineas)
        ancho_tipico = anchos[len(anchos) // 2] if anchos else 0
        for linea in lineas[1:]:
            primera = linea[0]
            cierre = bool(re.search(r"[.!?…:;»”\"')\]]$", actual[-1]))
            llena = ancho_tipico >= 40 and len(actual[-1]) >= 0.85 * ancho_tipico
            continuacion = (primera.islower()
                            or primera in ",;:.)]}!?…»”’·"
                            or (actual[-1].endswith(("-", "—"))
                                and not actual[-1].startswith("—"))
                            or (not cierre and llena))
            if continuacion:
                actual[-1] = actual[-1] + " " + linea
            else:
                actual.append(linea)
        for p in actual:
            inicio = texto.find(p)
            salida.append({"inicio": inicio, "texto": p})
    return salida


def dialogo_lineas(texto):
    """Intervenciones de diálogo con su interlocutor cuando se conoce.

    Devuelve [{inicio, texto, hablante_bruto, cita}]. No inventa el hablante:
    si no hay atribución en la línea o en la anterior, queda a None.
    """
    salida = []
    lineas = [(m.start(), m.group(0)) for m in
              re.finditer(r"^[^\n]+$", texto, re.M)]
    # Parlants en majúscules: només si el nom es repeteix com a
    # parlant (un títol en majúscules sol no és diàleg).
    from collections import Counter as _Counter
    _caps = _Counter()
    for _pos, _lin in lineas:
        _m = _RE_HABLANTE_CAPS.match(_lin.strip())
        if _m and len(_lin.strip()) <= 40:
            _caps[_m.group(1)] += 1
    for pos, linea in lineas:
        limpia = linea.strip()
        if not limpia:
            continue
        mh = _RE_HABLANTE_TEATRO.match(limpia) if len(limpia) <= 110 \
            else None
        mc = _RE_HABLANTE_CAPS.match(limpia) if len(limpia) <= 40 \
            else None
        if mh or (mc and _caps[mc.group(1)] >= 3
                  and not re.fullmatch(r"[IVXLCDM]+", mc.group(1))):
            salida.append({"inicio": pos, "texto": limpia,
                           "hablante_bruto": (mh or mc).group(1).strip()})
            continue
        if _RE_DIALOGO_RAYA.match(limpia) or _RE_DIALOGO_COMILLA.match(limpia) \
                or _RE_DIALOGO_INTERNO.search(limpia):
            hablante = None
            m = _RE_ATRIBUCION.search(limpia)
            if m:
                hablante = m.group(1).strip()
            salida.append({"inicio": pos, "texto": limpia,
                           "hablante_bruto": hablante})
    return salida


def escenas(texto, caps):
    """Escenas reales a partir de cambios de tiempo, lugar o bloque.

    Una escena NO es un párrafo. Los límites se detectan por:
      · encabezado de capítulo (nueva escena que abre);
      · separador tipográfico de escena (***, ---, …);
      · cambio de marca temporal o espacial fuerte entre bloques;
      · cambio de interlocutor con narración larga entre medias.
    """
    # Solo capítulos: prólogo/índice/epílogo no son escenas de la obra
    # (antes el prólogo salía como evidencia de escenas explícitas).
    if caps:
        caps = [c for c in caps if c.get("es_capitulo", True)]
        if not caps:
            return []
    else:
        caps = [{"inicio": 0, "fin": len(texto), "numero": None,
                 "titulo": None, "texto": texto}]
    bloques = []
    for cap in caps:
        # separadores tipográficos dentro del capítulo
        piezas = []
        marcas = [(m.start(), m.end()) for m in
                  _RE_SEparador_ESCENA.finditer(cap["texto"])]
        if not marcas:
            piezas.append((cap["inicio"], cap["fin"]))
        else:
            ini = cap["inicio"]
            for a, b in marcas:
                piezas.append((ini, cap["inicio"] + a))
                ini = cap["inicio"] + b
            piezas.append((ini, cap["fin"]))
        for ini, fin in piezas:
            if fin - ini < 60:
                continue
            bloques.append({"inicio": ini, "fin": fin,
                            "capitulo": cap["numero"],
                            "titulo_capitulo": cap["titulo"]})
    # segundo corte: cambio de escena dentro de un bloque largo por marcas
    salida = []
    for bl in bloques:
        sub = _cortar_por_marcas(texto, bl)
        salida.extend(sub if sub else [bl])
    for i, s in enumerate(salida):
        s["orden"] = i
        s["texto"] = texto[s["inicio"]:s["fin"]]
        s["palabras"] = len(palabras(s["texto"]))
        s["temporales"] = _marcas_temporales(s["texto"])
        s["espaciales"] = _marcas_espaciales(s["texto"])
    return salida


def _marcas_temporales(t):
    return [m.group(0).lower() for m in _RE_MARCA_TEMPORAL.finditer(t or "")]


def _marcas_espaciales(t):
    return [m.group(0).lower() for m in _RE_MARCA_ESPACIAL.finditer(t or "")]


def _cortar_por_marcas(texto, bloque):
    """Corta un bloque largo cuando hay un cambio claro de tiempo o lugar."""
    cuerpo = texto[bloque["inicio"]:bloque["fin"]]
    if len(palabras(cuerpo)) < 220:
        return []
    # frontera = separador de párrafo con una marca temporal o espacial NUEVA
    # en el párrafo siguiente (antes no había ninguna equivalente).
    cortes = []

    def _marcas_alrededor(desde, hasta):
        return (set(_marcas_temporales(cuerpo[desde:hasta])),
                set(_marcas_espaciales(cuerpo[desde:hasta])))

    ultimo_corte_palabras = 0
    for m in re.finditer(r"\n\s*\n", cuerpo):
        # La marca ha d'obrir el paràgraf (primeres ~12 paraules):
        # «casa/calle/noche» en qualsevol punt dels 400 caràcters
        # següents tallava una escena per paràgraf (Quiroga: 554
        # escenes en 50.000 paraules, corpus 23/12/2026).
        apertura = cuerpo[m.end():m.end() + 140]
        t_despues = set(_marcas_temporales(apertura))
        e_despues = set(_marcas_espaciales(apertura))
        if not (t_despues or e_despues):
            continue
        desde = max(0, m.start() - 400)
        t_antes, e_antes = _marcas_alrededor(desde, m.start())
        if (t_despues - t_antes) or (e_despues - e_antes):
            # Escena amb cos mínim: 200 paraules des de l'últim tall.
            palabras_hasta = len(palabras(cuerpo[:m.end()]))
            if palabras_hasta - ultimo_corte_palabras < 200:
                continue
            if m.end() + 60 < len(cuerpo) and len(
                    palabras(cuerpo[m.end():m.end() + 600])) >= 25:
                cortes.append(m.end())
                ultimo_corte_palabras = palabras_hasta
    if not cortes:
        return []
    salida = []
    ini = bloque["inicio"]
    for c in cortes:
        salida.append({"inicio": ini, "fin": bloque["inicio"] + c,
                       "capitulo": bloque["capitulo"],
                       "titulo_capitulo": bloque.get("titulo_capitulo")})
        ini = bloque["inicio"] + c
    salida.append({"inicio": ini, "fin": bloque["fin"],
                   "capitulo": bloque["capitulo"],
                   "titulo_capitulo": bloque.get("titulo_capitulo")})
    return [s for s in salida if s["fin"] - s["inicio"] >= 60]


# ═══════════════════════════════════════════════════════════════════════
#  CAPA 3 · PERSONAJES
# ═══════════════════════════════════════════════════════════════════════
# Se reconocen por su comportamiento en el texto (frecuencia, atribución de
# diálogo, acciones), no por una lista de nombres. Cada conclusión guarda la
# evidencia y el lugar.

# Palabras que van en mayúscula por ortografía, no por ser nombres: se excluyen
# para no convertir el inicio de cada frase en un personaje.
_MAYUS_NO_NOMBRE = {
    "El", "La", "Los", "Las", "Un", "Una", "Unos", "Unas", "Yo", "Tú", "Él",
    "Ella", "Nosotros", "Nosotras", "Vosotros", "Ellos", "Ellas", "Usted",
    "Ustedes", "Eso", "Esto", "Eso", "Aquel", "Aquella", "Que", "Quien",
    "Porque", "Pero", "Aunque", "Cuando", "Donde", "Como", "Si", "No", "Sí",
    "Y", "O", "U", "E", "A", "De", "Del", "Al", "En", "Con", "Por", "Para",
    "Sin", "Sobre", "Bajo", "Entre", "Hasta", "Desde", "Durante", "Según",
    "Su", "Sus", "Mi", "Mis", "Tu", "Tus", "Nuestro", "Vuestro",
    "Dios", "Señor", "Señora", "Don", "Doña", "Doctor", "Doctora",
    "Después", "Antes", "Entonces", "Ahora", "Aquí", "Allí", "Allá",
    "También", "Tampoco", "Además", "Pero", "Aunque", "Porque", "Mientras",
    "Cuando", "Aún", "Incluso", "Solo", "Sólo", "Mucho", "Poco", "Muy",
    "Más", "Menos", "Cada", "Otro", "Otra", "Otros", "Otras", "Este",
    "Esta", "Estos", "Estas", "Ese", "Esa", "Esos", "Esas", "Aquel",
    "Aquella", "Es", "Son", "Era", "Eran", "Fue", "Fueron", "Hay",
    "Había", "Habían", "Hizo", "Hicieron", "Dijo", "Dijeron", "Estoy",
    "Está", "Están", "Tengo", "Tiene", "Tienen", "Hola", "Adiós",
    "Gracias", "Claro", "Bien", "Mal", "Vale", "Vamos", "Mira", "Oye",
    "Espera", "Perdona", "Nadie", "Nada", "Algo", "Alguien", "Todo",
    "Ninguno", "Ninguna", "Cuánto", "Cuándo", "Dónde", "Cómo", "Qué",
    "Joder", "Vaya", "Caramba", "Dentro", "Fuera", "Arriba", "Abajo",
    "Casi", "Sí", "Muy", "Tan", "Tanto", "Bueno", "Buenos", "Buenas",
    "Capítulo", "Capitulo", "Prólogo", "Prologo", "Epílogo", "Epilogo",
    "Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado",
    "Domingo", "Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio",
    "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre",
    "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X",
    # català
    "Els", "Les", "Uns", "Unes", "Jo", "Tu", "Ell", "Nosaltres",
    "Vosaltres", "Ells", "Elles", "Vostè", "Això", "Allò", "Però",
    "Perquè", "Quan", "On", "Com", "Amb", "Per", "Sense", "Fins",
    "Des", "Durant", "Segons", "Seu", "Seva", "Seus", "Seves", "Meu",
    "Meva", "Teu", "Teva", "Nostre", "Vostre", "Déu", "Senyor",
    "Senyora", "Després", "Abans", "Llavors", "Ara", "Aquí", "Allà",
    "També", "Tampoc", "Mentre", "Encara", "Només", "Molt", "Poc",
    "Més", "Menys", "Altre", "Altra", "Altres", "Aquest", "Aquesta",
    "Aquests", "Aquestes", "Aquell", "Aquella", "És", "Són", "Era",
    "Eren", "Fou", "Foren", "Havia", "Havien", "Feu", "Digué",
    "Estic", "Està", "Estan", "Tinc", "Té", "Tenen", "Hola", "Adéu",
    "Gràcies", "Clar", "Bé", "Mal", "Val", "Anem", "Mira", "Escolta",
    "Espera", "Perdona", "Ningú", "Res", "Algú", "Tot", "Cap",
    "Quant", "Què", "Capítol", "Capitol", "Pròleg", "Proleg",
    "Epíleg", "Epileg", "Índex", "Index", "Dilluns", "Dimarts",
    "Dimecres", "Dijous", "Divendres", "Dissabte", "Diumenge",
    "Gener", "Febrer", "Març", "Abril", "Maig", "Juny", "Juliol",
    "Agost", "Setembre", "Octubre", "Novembre", "Desembre",
    # english
    "The", "An", "And", "But", "When", "Where", "How", "Because",
    "After", "Before", "Then", "Now", "Here", "There", "Also",
    "Very", "More", "Each", "Other", "This", "That", "These",
    "Those", "It", "He", "She", "We", "They", "You", "Chapter",
    "Prologue", "Epilogue", "Contents", "Monday", "Tuesday",
    "Wednesday", "Thursday", "Friday", "Saturday", "Sunday",
    "January", "February", "March", "April", "May", "June", "July",
    "August", "September", "October", "November", "December",
    # Corpus 23/12/2026: Pues (Valera/Calderón), Illustration
    # (Darío, marques [Illustration]), Vanse (acotació «vanse»),
    # Yes/Well/Such (diàleg anglès a principi de frase).
    "Pues", "Doncs", "Illustration", "Ilustración", "Il·lustració",
    "Vanse", "Vase", "Sale", "Entra", "Yes", "Well", "Such", "Oh",
    "Ah", "Eh", "Master", "Power", "Love",
}
_PRON_EL = ("él", "el", "le", "lo", "su", "sus", "ese", "aquel")
_PRON_ELLA = ("ella", "la", "le", "lo", "su", "sus", "esa", "aquella")


def _nombres_candidatos(texto):
    """Nombres propios candidatos con su frecuencia y su posición.

    Regla general (no depende del documento): un nombre propio se reconoce
    porque aparece en posición NO inicial, es decir, en mitad de una oración o
    tras un cierre. Las mayúsculas de principio de oración son ortografía, no
    nombres: «—¿Has comprobado?» o «Pues no» no son personajes.

    Se exige además que el candidato aparezca al menos dos veces en posición no
    inicial, o una vez como destinatario de una atribución de diálogo («dijo
    Vega»). Sin esa doble condición, cualquier frase que empiece por mayúscula
    se convertiría en un personaje.
    """
    no_inicial = {}
    # posición no inicial: no va justo tras punto, salto, raya de diálogo,
    # apertura de cita o interrogación
    patron = re.compile(
        r"(?<![.!?…\n—–¿«\"“”:;,])(?<!^)\s*"
        r"\b(" + _NOMBRE_RE + r")\b")
    previa = re.compile(
        r"\b(?:en|de|del|a|al|desde|hacia|por|para|entre|hasta|"
        r"sobre|tras|des|fins|cap|amb|per|in|at|to|from|with|"
        r"between|until|since)\s+$", re.I)

    def _registrar(nombre, pos, atrib=0):
        # Una aparición cuenta UNA vez: antes la atribución de diálogo
        # sumaba otra mención sobre la ya registrada en esa posición y
        # las menciones salían infladas (Andrea 30 por 20 reales).
        no_inicial.setdefault(nombre, {"menciones": 0, "posiciones": [],
                                       "atribucion": 0, "iniciales": 0,
                                       "tras_preposicion": 0,
                                       "_posiciones_set": set()})
        d = no_inicial[nombre]
        if pos not in d["_posiciones_set"]:
            d["_posiciones_set"].add(pos)
            d["menciones"] += 1
            if len(d["posiciones"]) < 30:
                d["posiciones"].append(pos)
        d["atribucion"] += atrib

    for m in patron.finditer(texto):
        nombre = m.group(1)
        if nombre in _MAYUS_NO_NOMBRE or nombre.split()[0] in _MAYUS_NO_NOMBRE:
            continue
        if len(nombre) < 3:
            continue
        # m.start(1): el grupo capturado empieza en el nombre, no en el
        # espacio en blanco que el patrón permite delante.
        pos = m.start(1)
        _registrar(nombre, pos)
        if previa.search(texto[max(0, pos - 24):pos]):
            no_inicial[nombre]["tras_preposicion"] += 1
        # ¿está al principio de una oración o de una línea de diálogo?
        antes = texto[max(0, pos - 60):pos]
        if re.search(r'(?:^|[.!?…]\s|[\n—–]\s*|«\s*|¿\s*)$', antes):
            no_inicial[nombre]["iniciales"] += 1

    # atribución de diálogo: «… —dijo Vega —» (habla de verdad)
    for m in _RE_ATRIBUCION.finditer(texto):
        nombre = m.group(1)
        if nombre in _MAYUS_NO_NOMBRE or nombre.split()[0] in _MAYUS_NO_NOMBRE:
            continue
        _registrar(nombre, m.start(1), atrib=1)
    for d in no_inicial.values():
        d.pop("_posiciones_set", None)
    return no_inicial


def _variantes(nombre, todos):
    """Formas cortas y largas de un mismo personaje."""
    partes = nombre.split()
    variantes = {nombre}
    for p in partes:
        if p not in _MAYUS_NO_NOMBRE and len(p) > 2:
            variantes.add(p)
    # «María García» también cubre «García» si ese apellido aparece solo
    return variantes


_CRITERIO_MENCIONES = (
    "apariciones exactas (con su mayúscula) del nombre o de sus "
    "variantes en todo el texto, sin doble conteo cuando una variante "
    "contiene a otra («Andrea Valls» cuenta una vez); por_capitulo "
    "solo suma capítulos, menciones_fuera_capitulos recoge prólogo, "
    "índice y demás secciones")


def _contar_menciones(texto, variantes):
    """Apariciones exactas de las variantes, sin solapar («Andrea Valls»
    no cuenta como Andrea + Valls: la variante larga manda)."""
    if not variantes:
        return 0
    patron = "|".join(re.escape(v) for v in
                      sorted(variantes, key=len, reverse=True))
    return len(re.findall(r"(?<!\w)(?:%s)(?!\w)" % patron, texto))


def capa_personajes(texto, caps=None, escenas_=None, dl=None):
    """Capa 3: modelo de personajes.

    Devuelve {personajes: [...], relaciones: [...], estadisticas: {...}}.
    Cada personaje trae: nombre, variantes, menciones por capítulo, veces que
    habla, perfil de voz, actividad por capítulo y su evidencia.
    """
    if caps is None:
        caps = capitulos(texto)
    caps_reales = [c for c in caps if c.get("es_capitulo", True)]
    if not caps_reales:
        caps_reales = [{"inicio": 0, "fin": len(texto), "numero": None,
                        "titulo": None, "texto": texto}]
    if escenas_ is None:
        escenas_ = escenas(texto, caps_reales)
    if dl is None:
        dl = dialogo_lineas(texto)

    cand = _nombres_candidatos(texto)
    n_palabras = max(1, len(palabras(texto)))

    # ¿Quién es personaje? Por RELEVANCIA RELATIVA, no por umbral absoluto:
    # en una novela de 80.000 palabras un secundario puede tener 30 menciones y
    # en un relato de 1.000 el protagondea 22. Un umbral fijo se perdería a los
    # secundarios del texto largo o inventaría personajes en el corto.
    #
    # Criterio: al menos 2 apariciones en posición no inicial, o una como
    # hablante atribuido; y entre los más relevantes del documento.
    # Paraula comuna en minúscula: no és personatge (Master/Power/
    # Love d'Allen, Pues de Valera; corpus 23/12/2026).
    from collections import Counter as _Counter
    _minusculas = _Counter(p.lower() for p in palabras(texto)
                           if p.islower())
    puntuacion = {}
    for nombre, datos in cand.items():
        if datos["menciones"] < 2 and datos["atribucion"] < 1:
            continue
        if datos["atribucion"] == 0 and _minusculas.get(
                nombre.split()[0].lower(), 0) >= max(
                5, datos["menciones"]):
            continue
        # 1. Si es una forma verbal conjugada (preterito/imperfecto/
        #    condicional), es un verbo que empezaba una oración, no un nombre.
        if tiempo_verbal(nombre) in ("preterito", "imperfecto", "condicional"):
            continue
        # 2. Si todas o casi todas sus apariciones van tras preposición, es un
        #    lugar («en Londres», «desde Valdemora»), no un personaje.
        total = max(1, datos["menciones"])
        if datos["tras_preposicion"] / total >= 0.7:
            continue
        # 3. Si nunca habla y casi siempre empieza oración, es una mayúscula
        #    ortográfica, no un nombre.
        if (datos["atribucion"] == 0
                and datos["iniciales"] / total >= 0.75):
            continue
        # 4. Un personaje HACE algo: en alguna de sus apariciones tiene cerca
        #    un verbo de acción, comunicación o afecto. Un topónimo («Londres»,
        #    «Amposta») solo aparece como lugar, no actúa ni habla. Esta regla
        #    separa lugares de personas sin listas de nombres propios.
        actuaciones = 0
        for pos in datos["posiciones"][:25]:
            # Solo lo que va DESPUÉS del nombre: en español el sujeto precede al
            # verbo, así que «Vega murmuró» es actuación y «llegó a Amposta» no
            # (Amposta es destino, no actúa). La ventana se DETIENE en el fin de
            # la frase («.», «!», «?», «…» o salto): si no, verbos de la frase
            # siguiente se atribuían al nombre (medido: «representing Spain…»
            # tomaba «Saliendo» de la frase contigua y publicaba «Spain» como
            # personaje en la novela A). La raya de diálogo también corta: la
            # atribución «…—dijo X—» se registra aparte, en su propio bucle.
            despues = texto[pos + len(nombre):pos + len(nombre) + 45]
            fin_frase = re.search(r"[.!?…\n—–]", despues)
            if fin_frase:
                despues = despues[:fin_frase.start()]
            for mm in re.finditer(r"\b([A-Za-záéíóúüñÁÉÍÓÚÜÑ]{3,})\b",
                                  despues):
                clase = clase_verbal(mm.group(1))
                if clase in ("movimiento", "cambio", "comunicacion",
                             "afecto", "cognicion"):
                    actuaciones += 1
                    break
            if actuaciones:
                break
        if not actuaciones and datos["atribucion"] == 0:
            continue
        puntuacion[nombre] = datos["menciones"] + datos["atribucion"] * 3
    ordenados = sorted(puntuacion.items(), key=lambda kv: -kv[1])
    MAX_PERSONAJES = 14
    personajes = []
    usados = set()
    for nombre, _ in ordenados[:MAX_PERSONAJES]:
        datos = cand[nombre]
        variantes = _variantes(nombre, cand)
        corto = min(variantes, key=len)
        if corto in usados:
            continue
        usados.add(corto)
        # si el nombre contiene a otro personaje ya detectado, se fusiona:
        # «Clara Valls» es la misma Clara que ya está.
        if any(v != nombre and v in nombre for p2 in personajes
               for v in p2["variantes"]):
            continue
        personajes.append({
            "nombre": nombre,
            "variantes": sorted(variantes),
            # Recuento REAL en todo el texto (antes: solo posiciones no
            # iniciales + atribución doble; Andrea 895 por 985 reales y
            # Laura 306 por 275 en la novela probada).
            "menciones_total": _contar_menciones(texto, variantes),
            "criterio_menciones": _CRITERIO_MENCIONES,
            "veces_hablante": datos["atribucion"],
            "evidencia_pos": datos["posiciones"][:3],
        })
    personajes.sort(key=lambda p: -p["menciones_total"])

    # ── menciones por capítulo, diálogo y actividad ──
    for p in personajes:
        p["por_capitulo"] = {}
        p["dialogos"] = 0
        p["acciones"] = 0
        p["reflexiones"] = 0
        p["afecto"] = 0
        p["primera_aparicion"] = None
        for i, cap in enumerate(caps_reales):
            n = _contar_menciones(cap["texto"], p["variantes"])
            if n:
                clave = cap["numero"] or str(i + 1)
                p["por_capitulo"][str(clave)] = n
                if p["primera_aparicion"] is None:
                    p["primera_aparicion"] = {"capitulo": str(clave),
                                              "posicion": cap["inicio"]}
        p["menciones_en_capitulos"] = sum(p["por_capitulo"].values())
        p["menciones_fuera_capitulos"] = max(
            0, p["menciones_total"] - p["menciones_en_capitulos"])
        # en las líneas de diálogo: ¿habla este personaje?
        for linea in dl:
            t = linea["texto"]
            if linea.get("hablante_bruto") and any(
                    re.search(r"\b%s\b" % re.escape(v),
                              linea["hablante_bruto"], re.I)
                    for v in p["variantes"]):
                p["dialogos"] += 1
            elif any(re.search(r"\b%s\b" % re.escape(v), t, re.I)
                     for v in p["variantes"]):
                p["dialogos"] += 0.2      # se menciona en la línea, no habla
        # actividad por clases verbales: UNA pasada por personaje sobre el
        # texto (antes se recorría cada palabra del libro por cada personaje:
        # 12 × 80.000). Se mira solo lo que va DESPUÉS del nombre, que es
        # donde en español actúa el sujeto.
        patron_p = "|".join(re.escape(v) for v in
                            sorted(p["variantes"], key=len, reverse=True))
        for m in re.finditer(r"(?<!\w)(?:%s)(?!\w)" % patron_p, texto):
            vm = re.search(r"\b([A-Za-záéíóúüñÁÉÍÓÚÜÑ]{3,})\b",
                           texto[m.end():m.end() + 48])
            if not vm:
                continue
            clase = clase_verbal(vm.group(1))
            if clase == "comunicacion":
                continue
            elif clase in ("movimiento", "cambio"):
                p["acciones"] += 1
            elif clase == "cognicion":
                p["reflexiones"] += 1
            elif clase == "afecto":
                p["afecto"] += 1
        p["acciones"] = int(p["acciones"])
        p["reflexiones"] = int(p["reflexiones"])
        p["afecto"] = int(p["afecto"])
        p["dialogos"] = round(p["dialogos"], 1)

    # ── relaciones: coaparición en la misma escena o línea de diálogo ──
    relaciones = []
    # presencia por escena: ANTES se hacían 2 regex por variante por par por
    # escena (66 pares × 123 escenas × ~6 regex ≈ 24.000 búsquedas). Ahora una
    # sola regex combinada por escena mapea todas las variantes a la vez.
    indice_variante = {}
    for i, p in enumerate(personajes):
        for v in p["variantes"]:
            indice_variante.setdefault(_norm(v).lower(), i)
    presencia = []
    for s in escenas_:
        presentes = set()
        for mm in re.finditer(r"\b([A-Za-záéíóúüñÁÉÍÓÚÜÑ][A-Za-záéíóúüñÁÉÍÓÚÜÑ'-]{1,})\b",
                              s["texto"], re.I):
            idx = indice_variante.get(_norm(mm.group(1)).lower())
            if idx is not None:
                presentes.add(idx)
        presencia.append(presentes)
    for i, a in enumerate(personajes):
        for j in range(i + 1, len(personajes)):
            b = personajes[j]
            juntas = sum(1 for pres in presencia if i in pres and j in pres)
            if juntas >= max(1, len(escenas_) // 12):
                # direccionalidad: ¿uno habla DIRECTO al otro?
                dirigido = len(re.findall(
                    r"(?:%s)[^.\n]{0,50}\b(?:dij[oa]|pregunt[óo]|"
                    r"respondi[óo]|contest[óo]|mir[óo]|habl[óo])\b[^.\n]"
                    r"{0,60}\b(?:%s)\b" % (
                        "|".join(re.escape(v) for v in a["variantes"]),
                        "|".join(re.escape(v) for v in b["variantes"])),
                    texto, re.I))
                relaciones.append({
                    "entre": [a["nombre"], b["nombre"]],
                    "escenas_compartidas": juntas,
                    "interacciones_dirigidas": dirigido,
                    "evidencia_pos": s["inicio"] if juntas else None,
                })
    relaciones.sort(key=lambda r: -r["escenas_compartidas"])

    return {
        "personajes": personajes,
        "relaciones": relaciones[:14],
        "total": len(personajes),
        "criterio_menciones": _CRITERIO_MENCIONES,
        "evidencia": "menciones, atribución de diálogo y coaparición en escenas",
    }


# ═══════════════════════════════════════════════════════════════════════
#  CAPA 4 · CONTINUIDAD
# ═══════════════════════════════════════════════════════════════════════
# Reconstruye cronología, espacios y secuencia de acontecimientos, y busca
# CONTRADICCIONES REALES. La regla que gobierna esta capa: la ausencia de
# marcadores temporales NUNCA es un defecto. Solo se informa de una
# contradicción cuando hay dos hechos que no pueden ser ciertos a la vez.

_RE_ORDEN_TIEMPO = re.compile(
    r"\b(antes|despu[ée]s|luego|m[áa]s tarde|primero|al final|"
    r"entonces|a continuaci[óo]n|acto seguido|horas despu[ée]s|"
    r"d[íi]as? despu[ée]s|semanas despu[ée]s|meses despu[ée]s|"
    r"años despu[ée]s|poco despu[ée]s|aquel d[íi]a|esa misma|"
    r"por [úu]ltimo|finalmente)\b", re.I)


def _ordenar_escenas(escenas_):
    """Ordena las escenas por su posición en el documento."""
    return sorted(escenas_, key=lambda s: s.get("orden", s["inicio"]))


def capa_continuidad(texto, caps=None, escenas_=None, personajes=None):
    """Capa 4: cronología, espacios, desplazamientos y contradicciones.

    Devuelve también el «mapa de conocimiento» por personaje, que la capa de
    auditoría usa para detectar contradicciones reales: alguien no puede saber
    algo que sucede cuando no está presente.
    """
    if caps is None:
        caps = capitulos(texto)
    if escenas_ is None:
        escenas_ = escenas(texto, caps)
    escenas_ = _ordenar_escenas(escenas_)

    # ── cronología narrativa: marcadores por escena, en orden ──
    hitos = []
    for s in escenas_:
        marcas = s.get("temporales") or []
        if marcas:
            hitos.append({"escena": s["orden"], "marcas": marcas[:4],
                          "capitulo": s.get("capitulo"),
                          "posicion": s["inicio"],
                          "evidencia": _cita(texto, s["inicio"], 90)})
    saltos_temporales = sum(
        1 for i, s in enumerate(escenas_)
        if s.get("temporales") and i and not escenas_[i - 1].get("temporales"))

    # ── espacios: lugares por escena y desplazamientos ──
    lugares = {}
    desplazamientos = 0
    escena_anterior_lugares = set()
    for s in escenas_:
        esp = s.get("espaciales") or []
        for e in esp:
            lugares[e] = lugares.get(e, 0) + 1
        if esp and escena_anterior_lugares:
            nuevos = set(esp) - escena_anterior_lugares
            if nuevos:
                desplazamientos += 1
        if esp:
            escena_anterior_lugares = set(esp)

    # ── conocimiento por personaje: en qué escenas está presente ──
    conocimiento = {}
    if personajes:
        for p in personajes:
            patron = "|".join(re.escape(v) for v in p["variantes"])
            presentes = []
            for s in escenas_:
                if re.search(r"\b(?:%s)\b" % patron, s["texto"], re.I):
                    presentes.append(s["orden"])
            # lo que SABE = lo que ocurre en las escenas donde está
            conocimiento[p["nombre"]] = {
                "escenas_presente": presentes,
                "eventos_presenciados": len(presentes),
            }

    # ── contradicciones REALES (solo si hay evidencia de las dos partes) ──
    contradicciones = _contradicciones(texto, escenas_, personajes or [],
                                       conocimiento)

    return {
        "hitos_temporales": hitos[:40],
        "saltos_temporales": saltos_temporales,
        "lugares": sorted(lugares.items(), key=lambda kv: -kv[1])[:20],
        "desplazamientos": desplazamientos,
        "conocimiento": conocimiento,
        "contradicciones": contradicciones,
    }


def _contradicciones(texto, escenas_, personajes, conocimiento):
    """Contradicciones que se pueden DEMOSTRAR, no sospechas.

    Tres tipos, todos con evidencia:
      1. Conocimiento imposible: un personaje se refiere a un suceso en una
         escena ANTERIOR a la primera en la que está presente.
      2. Presencia incompatible: dos personajes interactúan en la misma escena
         pero uno de ellos está descrito físicamente en un lugar distinto en la
         escena inmediatamente anterior (salto de escena).
      3. Llegada duplicada (v3.18.1): el mismo personaje «llega» al mismo lugar
         dos veces y una de las llegadas dice expresamente «por primera vez».
         Es demostrable porque las dos frases son literales; si una es negada o
         interrogada, no se propone (evita falsos positivos).

    Se devuelven como «candidatas» con su evidencia: presentarlas como hechos
    sería falso positivo.
    """
    candidatas = []

    # 1. conocimiento imposible
    for nombre, datos in (conocimiento or {}).items():
        presentes = datos.get("escenas_presente") or []
        if not presentes:
            continue
        primera = min(presentes)
        # busca escenas anteriores donde se mencione al personaje hablando del
        # suceso (verbos de saber/conocer/filiation)
        for s in escenas_:
            if s["orden"] >= primera:
                continue
            cuerpo = s["texto"]
            if not re.search(r"\b(?:sab[íi]a|supo|se enter[óo]|conoc[íi]a|"
                             r"le hab[íi]an contado|recordaba|"
                             r"se dio cuenta|comprendi[óo])\b", cuerpo, re.I):
                continue
            for p in personajes:
                if p["nombre"] != nombre:
                    continue
                patron = "|".join(re.escape(v) for v in p["variantes"])
                if re.search(r"\b(?:%s)\b" % patron, cuerpo, re.I):
                    candidatas.append({
                        "tipo": "conocimiento_previo",
                        "personaje": nombre,
                        "descripcion": (
                            "El personaje muestra conocimiento de un hecho en "
                            "una escena anterior a la primera en la que "
                            "aparece."),
                        "evidencia": _cita(texto, s["inicio"], 110),
                        "posicion": s["inicio"],
                        "escena": s["orden"],
                        "seguridad": "candidata",
                    })
                    break

    # 2. dos personajes interactúan pero uno no estaba en la escena anterior.
    # Los patrones se compilen UNA vez: dentro del triple bucle eran 8.000
    # compilaciones en una novela de 123 escenas.
    interaccion = re.compile(
        r"\b(?:%s)\b[^.\n]{0,80}\b(?:mir[óo]|dij[oa]|pregunt[óo]|"
        r"respondi[óo]|tom[óo]|abraz[óo]|sigui[óo]|acompañ[óo]|"
        r"habl[óo] con|se acerc[óo] a)\b[^.\n]{0,80}\b(?:%s)\b", re.I)
    patron_nombre = {p["nombre"]: re.compile(
        r"\b(?:%s)\b" % "|".join(re.escape(v) for v in p["variantes"]),
        re.I) for p in personajes}
    nombres = [p["nombre"] for p in personajes]
    for i, s in enumerate(escenas_):
        if not i:
            continue
        anterior = escenas_[i - 1]["texto"]
        # preselección: solo los personajes que están en la escena y en la
        # anterior (la mayora no interactúa con nadie nuevo)
        en_escena = [n for n in nombres if patron_nombre[n].search(s["texto"])]
        en_anterior = [n for n in nombres
                      if patron_nombre[n].search(anterior)]
        nuevos = [n for n in en_escena if n not in en_anterior]
        if not nuevos or len(en_escena) < 2:
            continue
        if not interaccion.search(s["texto"]):
            continue
        for nb in nuevos:
            na = next((n for n in en_escena if n != nb), None)
            if not na:
                continue
            candidatas.append({
                "tipo": "entrada_sin_transicion",
                "personaje": nb,
                "descripcion": (
                    "Un personaje entra en escena e interactúa sin "
                    "transición documentada desde la escena anterior."),
                "evidencia": _cita(texto, s["inicio"], 110),
                "posicion": s["inicio"],
                "escena": s["orden"],
                "seguridad": "observacion",
             })

    # 3. llegada duplicada (v3.18.1): misma persona, mismo lugar, dos llegadas,
    #    una de ellas «por primera vez». Solo si las dos frases son afirmativas:
    #    una negada o interrogada no demuestra nada.
    if personajes:
        _llegada = re.compile(
            r"\b(?:lleg[óo]|llegaba|llegar[íí]a|arrib[ó]|"
            r"volvi[ó] a llegar|regres[ó] a)\b", re.I)
        _por_primera_vez = re.compile(
            r"\bpor\s+primera\s+vez\b|\bprimera\s+vez\s+que\b", re.I)
        _negacion = re.compile(
            r"\b(?:no|nunca|jam[áa]s|ni)\b[^.\n]{0,30}"
            r"\b(?:lleg[ó]|llegaba|arrib[ó])", re.I)
        llegadas = []
        for p in personajes:
            patron = "|".join(re.escape(v) for v in p["variantes"])
            for m in re.finditer(r"[^.\n]+", texto):
                frase = m.group(0)
                if not _llegada.search(frase):
                    continue
                if not re.search(r"\b(?:%s)\b" % patron, frase, re.I):
                    continue
                if _negacion.search(frase) or "?" in frase or "¿" in frase:
                    continue
                lugar = re.search(
                    r"\b(?:a|al|en|hacia|hasta)\s+([A-ZÁÉÍÓÚÜÑ][\wáéíóúüñ]+"
                    r"(?:\s+[a-záéíóúüñ]+){0,2})",
                    frase)
                # El destino se compara por su nombre propio (primera palabra):
                # «Barcelona por primera vez» y «Barcelona» son el mismo sitio.
                sitio = (lugar.group(1).split()[0].lower() if lugar else "")
                llegadas.append((p["nombre"], sitio,
                                 frase.strip()[:110], m.start()))
        vistos_par = set()
        for i, (nom_i, lug_i, frase_i, pos_i) in enumerate(llegadas):
            for nom_j, lug_j, frase_j, pos_j in llegadas[i + 1:]:
                if nom_i != nom_j or not lug_i or lug_i != lug_j:
                    continue
                if (nom_i, lug_i) in vistos_par:
                    continue
                if not (_por_primera_vez.search(frase_i)
                        or _por_primera_vez.search(frase_j)):
                    continue
                vistos_par.add((nom_i, lug_i))
                candidatas.append({
                    "tipo": "llegada_duplicada",
                    "personaje": nom_i,
                    "descripcion": (
                        "El personaje llega al mismo lugar en dos frases y una "
                        "de ellas dice «por primera vez»: las dos no "
                        "pueden ser ciertas."),
                    "evidencia": _cita(texto, min(pos_i, pos_j), 110),
                    "evidencia_2": (frase_i if _por_primera_vez.search(frase_i)
                                    else frase_j),
                    "posicion": min(pos_i, pos_j),
                    "escena": None,
                    "seguridad": "candidata",
                })

    # sin duplicados
    vistas = set()
    salida = []
    for c in candidatas:
        k = (c["tipo"], c["personaje"], c["escena"])
        if k in vistas:
            continue
        vistas.add(k)
        salida.append(c)
    return salida[:12]


def memoria_narrativa(texto, caps=None):
    """Memoria estructurada del documento (la usa el análisis y la auditoría)."""
    if caps is None:
        caps = capitulos(texto)
    escenas_ = escenas(texto, caps)
    dl = dialogo_lineas(texto)
    pers = capa_personajes(texto, caps, escenas_, dl)
    cont = capa_continuidad(texto, caps, escenas_, pers["personajes"])
    ling = analizar_linguistica(texto)
    secs = secciones(texto)
    no_caps = [c for c in secs if not c["es_capitulo"]]
    return {
        "documento": {
            "capitulos": [{"numero": c["numero"], "titulo": c["titulo"],
                           "posicion": c["inicio"],
                           "palabras": len(palabras(c["texto"]))}
                          for c in caps],
            # SOLO capítulos: prólogo/índice/epílogo no cuentan aquí.
            "total_capitulos": len(caps),
            "secciones_no_capitulo": [
                {"tipo": c["tipo"], "subtipo": c["subtipo"],
                 "titulo": c["titulo"], "posicion": c["inicio"],
                 "palabras": len(palabras(c["texto"]))}
                for c in no_caps],
            "total_secciones_no_capitulo": len(no_caps),
            "escenas": len(escenas_),
            "lineas_dialogo": len(dl),
        },
        "personajes": pers,
        "continuidad": cont,
        "linguistica": {"totales": ling["totales"]},
    }


# ═══════════════════════════════════════════════════════════════════════
#  CAPA 5 · LITERARIA
# ═══════════════════════════════════════════════════════════════════════
# Lo que antes se medía con listas de palabras clave («corrió», «gritó»,
# «besó») aquí se mide con EVIDENCIA LINGÜÍSTICA: densidad de verbos de
# movimiento y cambio, longitud y variabilidad de las oraciones, modalidad,
# polaridad, carga afectiva, interrupciones. Una escena de acción se reconoce
# porque el texto SE MUEVE (muchos verbos de cambio, oraciones cortas,
# exclamaciones), no porque contenga la palabra «saltar».
#
# Cada valor viene acompañado de su evidencia: las oraciones que lo justifican.

_CLASES_ACCION = ("movimiento", "cambio")
_CLASES_TENSION = ("movimiento", "cambio", "percepcion")


def _polaridad_simple(texto_o):
    """Polaridad aproximada por la forma de la oración (sin listas de palabras).

    Combina: modalidad fuerte (obligación, imposibilidad), negación, verbos de
    afecto y verbos de cognición. No pretende un análisis de sentimientos finos:
    quiere distinguir «algo se complica» de «algo se resuelve».
    """
    puntos = 0.0
    if texto_o["modal"]:
        puntos += 1.0
    if texto_o["negacion"]:
        puntos -= 0.8
    if texto_o["pregunta"]:
        puntos += 0.3
    if texto_o["exclamacion"]:
        puntos += 0.9
    clases = texto_o["clases"]
    if clases.get("movimiento", 0) or clases.get("cambio", 0):
        puntos += 0.7
    if clases.get("afecto", 0):
        puntos += 0.4
    if clases.get("cognicion", 0):
        puntos -= 0.3
    return puntos


def _evidencia_oraciones(perfiles, clases=(), limite=3, minimo_palabras=5):
    """Oraciones que cont alguna de esas clases verbales (evidencia).

    Se descartan las oraciones de menos de cinco palabras y las que van
    enteras en mayúsculas: son encabezados, no escenas.
    """
    sel = []
    for p in perfiles:
        if len(sel) >= limite:
            break
        if p["palabras"] < minimo_palabras:
            continue
        t = p["texto"]
        if t.upper() == t and len(t) < 90:
            continue
        if clases and not any(p["clases"].get(c, 0) for c in clases):
            continue
        sel.append(p)
    return sel



def capa_literaria(texto, caps=None, escenas_=None, memoria=None):
    """Capa 5: evaluación literaria con evidencia.

    Para cada dimensión devuelve {valor_bruto, nivel, evidencia:[…]} donde
    «valor_bruto» es lo medido y «nivel» la lectura editorial. Ninguna
    dimensión penaliza la ausencia de algo que no es obligatorio.
    """
    if memoria is None:
        memoria = memoria_narrativa(texto, caps)
    if escenas_ is None:
        caps = capitulos(texto) if caps is None else caps
        escenas_ = escenas(texto, caps)
    ling = analizar_linguistica(texto)
    tot = ling["totales"]
    # La portada, el índice y los agradecimientos NO son evidencia narrativa:
    # se descarta todo lo anterior al primer capítulo. Regla general (antes se
    # citaba «DOCUMENTO DE PRUEBA — …» como prueba de que la obra tenía
    # acción).
    ini_narrativo = caps[0]["inicio"] if caps else 0
    perfiles = [p for p in ling["oraciones"] if p["inicio"] >= ini_narrativo]
    tot = {k: v for k, v in tot.items()}
    tot["oraciones"] = len(perfiles)

    # ── acción: cuánto se mueve el texto ──
    # La MISMA medida que usa la capa de escenas: si las dos capas midieran la
    # acción de forma distinta, la auditoría encontraría una contradicción
    # inventada por el propio motor.
    clases_accion = (tot.get("movimiento", 0) + tot.get("cambio", 0))
    oraciones_accion = sum(
        1 for p in perfiles
        if any(_es_accion(w) for w in palabras(p["texto"])))
    proporcion_accion = densidad_accion(texto[ini_narrativo:] or texto)
    cortas = [p for p in perfiles if p["palabras"] <= 9]
    exclam = [p for p in perfiles if p["exclamacion"]]
    # Umbrales calibrados con la medida REAL: en prosa narrativa la proporción
    # de oraciones con verbos de movimiento oscila entre el 1,7 % y el 4,3 %
    # (medido en los tres manuscritos de prueba). Con los umbrales antiguos
    # (30 %/12 %) ninguna novela alcanzaba nunca «alta».
    accion = {
        "valor_bruto": round(proporcion_accion * 100, 1),
        "nivel": ("alta" if proporcion_accion >= 0.035 else
                  "media" if proporcion_accion >= 0.015 else "baja"),
        "evidencia": [p["texto"] for p in _evidencia_oraciones(
            perfiles, _CLASES_ACCION, 3)],
        "oraciones_en_movimiento": oraciones_accion,
        "oraciones_cortas": len(cortas),
        "exclamaciones": len(exclam),
        "definicion": "proporción de oraciones con un verbo de movimiento o "
                      "cambio fuerte sobre el total de oraciones",
    }
    # Las oraciones cortas explican el RITMO, no la acción: se registran como
    # nota, sin subir el nivel de acción (antes esto inflaba el nivel en todo
    # documento, porque el 55–72 % de las oraciones de prosa tienen ≤9 palabras)
    if cortas and proporcion_accion < 0.015:
        accion["nota"] = ("el movimiento es escaso (%.1f%%), pero el %.0f%% "
                          "de las oraciones tiene 9 palabras o menos: el "
                          "ritmo no procede de la acción"
                          % (proporcion_accion * 100,
                             100.0 * len(cortas) / max(1, len(perfiles))))

    # ── tensión: variabilidad + modalidad + preguntas sin resolver ──
    largos = [p["palabras"] for p in perfiles] or [0]
    media = sum(largos) / len(largos)
    var = (sum((l - media) ** 2 for l in largos) / len(largos)) ** 0.5
    preguntas = [p for p in perfiles if p["pregunta"]]
    interr = [p for p in perfiles if p["interrumpida"]]
    hedges = [p for p in perfiles if p["hedge"]]
    tension = {
        "valor_bruto": round(var, 1),
        "nivel": ("alta" if var >= 8 else "media" if var >= 4 else "baja"),
        "evidencia": [p["texto"] for p in _evidencia_oraciones(
            list(interr) + list(hedges) + list(preguntas), (), 3)],
        "preguntas": len(preguntas),
        "interrupciones": len(interr),
        "mediadoras": len(hedges),
    }

    # ── drama: afecto + confrontación (modal + negación) ──
    afecto = [p for p in perfiles if p["clases"].get("afecto", 0)]
    confrontacion = [p for p in perfiles
                     if p["modal"] and (p["negacion"] or p["exclamacion"])]
    densidad_drama = (len(afecto) + len(confrontacion)) / max(1, len(perfiles))
    drama = {
        "valor_bruto": round(densidad_drama * 100, 1),
        # calibrado con la medida real: 5,5–9,9 % en los manuscritos de prueba
        "nivel": ("alta" if densidad_drama >= 0.20 else
                  "media" if densidad_drama >= 0.07 else "baja"),
        "evidencia": [p["texto"] for p in _evidencia_oraciones(
            list(afecto) + list(confrontacion), ("afecto",), 3)],
        "oraciones_con_afecto": len(afecto),
        "momentos_de_confrontacion": len(confrontacion),
    }

    # ── humor: incongruencia (exclamación/pregunta con polaridad positiva y
    #    verbos de cognición), no chistes declarados ──
    incongruencia = [p for p in perfiles
                     if (p["exclamacion"] or p["pregunta"])
                     and p["clases"].get("cognicion", 0)]
    densidad_humor = len(incongruencia) / max(1, len(perfiles))
    humor = {
        "valor_bruto": round(densidad_humor * 100, 1),
        "nivel": ("presente" if densidad_humor >= 0.05 else
                  "latente" if incongruencia else "ausente"),
        "evidencia": [p["texto"] for p in _evidencia_oraciones(
            incongruencia, ("cognicion",), 3)],
        "muestras": len(incongruencia),
        "nota": "se detecta incongruencia, no intención: el humor se valora "
                "por su forma, no por una lista de gracias",
    }

    # ── descripción: densidad de percepción y nombres concretos ──
    descrip = [p for p in perfiles if p["clases"].get("percepcion", 0)
               or p["clases"].get("afecto", 0)]
    densidad_desc = len(descrip) / max(1, len(perfiles))
    descripcion = {
        "valor_bruto": round(densidad_desc * 100, 1),
        "nivel": ("alta" if densidad_desc >= 0.30 else
                  "media" if densidad_desc >= 0.12 else "baja"),
        "evidencia": [p["texto"] for p in _evidencia_oraciones(
            descrip, ("percepcion", "afecto"), 3)],
        "oraciones_sensoriales": len(descrip),
    }

    # ── ritmo: variabilidad de la longitud de oración ──
    ritmo = {
        "valor_bruto": round(var, 2),
        "media_palabras": round(media, 1),
        "nivel": ("vivo" if var >= 7 and media <= 22 else
                  "regular" if var >= 3 else "monotono"),
        "evidencia": (
            "oraciones de %d a %d palabras; %.0f%% por debajo de 10 palabras"
            % (min(largos), max(largos), 100.0 * len(cortas) /
               max(1, len(largos)))),
    }

    # ── equilibrio narración / diálogo / descripción ──
    dialogo_palabras = sum(len(palabras(l["texto"]))
                           for l in dialogo_lineas(texto))
    total_palabras = max(1, len(palabras(texto)))
    pct_dialogo = round(100.0 * dialogo_palabras / total_palabras, 1)
    equilibrio = {
        "valor_bruto": pct_dialogo,
        "dialogo": pct_dialogo,
        "descripcion": descripcion["valor_bruto"],
        "accion": accion["valor_bruto"],
        "nivel": "équilibrado" if 12 <= (100.0 * dialogo_palabras /
                                         total_palabras) <= 45 else
                 "desequilibrado",
        "evidencia": ("diálogo: %.1f%% de las palabras; descripción: %.1f%% de "
                      "las oraciones; movimiento: %.1f%% de las oraciones"
                      % (100.0 * dialogo_palabras / total_palabras,
                         descripcion["valor_bruto"], accion["valor_bruto"])),
    }

    # ── estructura narrativa: arco por escenas ──
    arco = _arco_narrativo(escenas_, perfiles)
    salida = {
        "accion": accion, "tension": tension, "drama": drama,
        "humor": humor, "descripcion": descripcion, "ritmo": ritmo,
        "equilibrio": equilibrio, "arco": arco,
    }
    # Una dimensión sin muestras NO es un hallazgo negativo: se declara
    # «sin muestras» para que la auditoría no la señale como análisis sin
    # evidencia (el texto puede ser simplemente plano en drama u humor).
    for clave, dim in salida.items():
        if isinstance(dim, dict) and not dim.get("evidencia") \
                and "sin muestras" not in dim:
            dim["nivel"] = "sin muestras"
            dim["nota"] = ("sin oraciones que aporten muestra de esta "
                           "dimensión en el manuscrito: no se determina")
    return salida


def _arco_narrativo(escenas_, perfiles):
    """Arco narrativo por escenas: planteamiento, desarrollo, clímax, desenlace.

    Se mide la INTENSIDAD de cada escena (verbos de cambio, exclamaciones,
    confrontación) y se busca el punto máximo. El reparto en cuatro tramos es
    una lectura del arco, no una cuadrícula fija: si el máximo está en el 20 %
    del texto, se dice.
    """
    if not escenas_:
        return {"tramos": [], "nota": "sin escenas identificables"}
    intensidades = []
    for s in escenas_:
        ling = analizar_linguistica(s["texto"][:6000])
        tot = ling["totales"]
        mov = tot.get("movimiento", 0) + tot.get("cambio", 0)
        inten = (mov * 1.0 + tot.get("exclamaciones", 0) * 1.5
                 + tot.get("modales", 0) * 1.2
                 + tot.get("interrupciones", 0) * 0.8) / max(
                     1, tot["oraciones"])
        intensidades.append((s["orden"], round(inten, 2)))
    if not intensidades:
        return {"tramos": [], "nota": "sin escenas identificables"}
    max_orden, max_valor = max(intensidades, key=lambda t: t[1])
    pos_rel = (max_orden / max(1, len(escenas_) - 1)) * 100 if len(
        escenas_) > 1 else 50.0
    if pos_rel <= 25:
        fase = "clímax temprano"
    elif pos_rel >= 85:
        fase = "clímax tardío"
    else:
        fase = "clímax en el desarrollo"
    escena_max = next((s for s in escenas_ if s["orden"] == max_orden), None)
    return {
        "intensidad_por_escena": intensidades[:60],
        "escena_de_maxima_intensidad": max_orden,
        "intensidad_maxima": max_valor,
        "posicion_relativa_climax": round(pos_rel, 1),
        "lectura": fase,
        # la evidencia del arco es la propia escena de máxima intensidad: sin
        # ella la auditoría marca la dimensión como «sin evidencia»
        "evidencia": ([re.sub(r"\s+", " ", escena_max["texto"])[:160]]
                      if escena_max else []),
        "nota": "la intensidad mide verbos de cambio, exclamaciones, obligación "
                "e interrupciones; no el contenido semántico de la escena",
    }


# ═══════════════════════════════════════════════════════════════════════
#  CAPA 6 · AUDITORÍA Y VALIDACIÓN CRUZADA
# ═══════════════════════════════════════════════════════════════════════
# Contrasta lo que han dicho las demás capas y pone a cada conclusión su
# etiqueta honesta: OBSERVACIÓN (medida del texto), INTERPRETACIÓN (lectura
# editorial) o CANDIDATA (podría serlo, falta evidencia). Ninguna hipótesis se
# presenta como hecho y ninguna puntuación se emite sin su hallazgo.

def capa_auditoria(memoria, literaria):
    """Validación cruzada de las cinco capas anteriores.

    Devuelve:
      · comprobaciones: qué se ha contrastado y con qué resultado;
      · alertas: contradicciones entre capas, análisis sin evidencia,
                 duplicidades y puntuaciones sin respaldo;
      · certezas: reparto observación / interpretación / candidata.
    """
    comprobaciones = []
    alertas = []
    obs = interp = cand = 0

    pers = memoria["personajes"]["personajes"]
    cont = memoria["continuidad"]
    doc = memoria["documento"]

    # 1. TODO personaje con conclusiones tiene evidencia textual
    sin_evidencia = [p["nombre"] for p in pers
                     if not p.get("evidencia_pos") and not p.get("por_capitulo")]
    comprobaciones.append({
        "comprobacion": "personajes_con_evidencia",
        "resultado": "correcto" if not sin_evidencia else "revisar",
        "detalle": ("los %d personajes tienen evidencia textual"
                    % len(pers)) if not sin_evidencia else
        "sin evidencia: %s" % ", ".join(sin_evidencia),
    })
    if sin_evidencia:
        alertas.append({
            "tipo": "analisis_sin_evidencia",
            "detalle": "personajes sin evidencia: %s" % ", ".join(sin_evidencia),
        })

    # 2. Las contradicciones se presentan como candidatas, no como hechos
    contradicciones = cont.get("contradicciones", [])
    seguras = [c for c in contradicciones if c.get("seguridad") == "candidata"]
    comprobaciones.append({
        "comprobacion": "contradicciones_con_nivel_de_certeza",
        "resultado": "correcto" if all(c.get("seguridad") for c in
                                       contradicciones) else "revisar",
        "detalle": ("%d contradicciones candidatas, todas marcadas como tales"
                    % len(seguras)) if seguras else
        "no se afirman contradicciones sin evidencia",
    })
    cand += len(seguras)

    # 3. Las dimensiones literarias tienen evidencia
    dims_sin_evidencia = [k for k, v in literaria.items()
                          if isinstance(v, dict) and not v.get("evidencia")
                          and v.get("nivel") != "sin muestras"]
    comprobaciones.append({
        "comprobacion": "dimensiones_con_evidencia",
        "resultado": "correcto" if not dims_sin_evidencia else "revisar",
        "detalle": ("todas las dimensiones traen su evidencia"
                    if not dims_sin_evidencia else
                    "sin evidencia: %s" % ", ".join(dims_sin_evidencia)),
    })
    if dims_sin_evidencia:
        alertas.append({
            "tipo": "analisis_sin_evidencia",
            "detalle": "dimensiones sin evidencia: %s"
                       % ", ".join(dims_sin_evidencia),
        })

    # 4. La actuación de los personajes no contradice su equilibrio
    for p in pers:
        caps_p = p.get("por_capitulo") or {}
        if caps_p and len(caps_p) == 1 and p["menciones_total"] > 12:
            alertas.append({
                "tipo": "presencia_concentrada",
                "detalle": "%s aparece %d veces pero en un solo capítulo"
                           % (p["nombre"], p["menciones_total"]),
            })

    # 5. ¿El número de escenas tiene sentido frente a los capítulos?
    n_caps = doc.get("total_capitulos", 0)
    n_escenas = doc.get("escenas", 0)
    if n_escenas and n_caps and n_escenas / n_caps > 12:
        alertas.append({
            "tipo": "posible_fragmentacion",
            "detalle": ("%d escenas para %d capítulos: puede que la detección "
                        "de escenas esté partiendo en exceso"
                        % (n_escenas, n_caps)),
        })

    # 6. Reparto honesto de certezas
    obs = (len(comprobaciones) + len(literaria.get("accion", {}).get(
        "evidencia", [])) + sum(len(v.get("evidencia", []))
                                for v in literaria.values()
                                if isinstance(v, dict)))
    interp = sum(1 for v in literaria.values() if isinstance(v, dict)
                 and v.get("nivel"))
    return {
        "comprobaciones": comprobaciones,
        "alertas": alertas,
        "certezas": {"observaciones": obs, "interpretaciones": interp,
                     "candidatas": cand},
        "resumen": ("%d comprobaciones, %d alertas; %d observaciones, "
                    "%d interpretaciones y %d candidatas"
                    % (len(comprobaciones), len(alertas), obs, interp, cand)),
    }


# ═══════════════════════════════════════════════════════════════════════
#  PUNTUACIONES · cada nota nace de un hallazgo, no de una tabla
# ═══════════════════════════════════════════════════════════════════════
# Reglas (ED-08 y ED-28):
#   · ninguna puntuación existe sin hallazgo que la justifique;
#   · la ausencia de algo no obligatorio no se penaliza (sin capítulos no es
#     un defecto: se marca «sin_datos»);
#   · las contradicciones son CANDIDATAS: restan poco y nunca son cero;
#   · los umbrales están calibrados con la medida real de los manuscritos.

def puntuaciones(memoria, literaria, repeticiones=None):
    """Puntuación 0-10 por dimensión, derivada de los hallazgos de las capas.

    `repeticiones` es un dict opcional con {'frases_repetidas': n, 'exceso': r}
    que aporta la capa de repeticiones de la aplicación.
    Cada dimensión devuelve: puntuacion, estado ('correcto' | 'revisar' |
    'sin_datos'), hallazgo (valores medidos) y evidencia (citas reales).
    """
    doc = memoria["documento"]
    pers = memoria["personajes"]["personajes"]
    cont = memoria["continuidad"]
    caps_n = doc.get("total_capitulos", 0)
    esc_n = doc.get("escenas", 0)
    contrad = cont.get("contradicciones", [])
    conoc = [c for c in contrad if c.get("tipo") == "conocimiento_previo"]
    transi = [c for c in contrad if c.get("tipo") == "entrada_sin_transicion"]
    P = {}

    def _ev(*fuentes, limite=3):
        """Reúne evidencias reales (citas) de varias fuentes, sin duplicar."""
        salida = []
        for f in fuentes:
            if not f:
                continue
            if isinstance(f, str):
                f = [f]
            for e in f:
                if e and e not in salida:
                    salida.append(e)
                if len(salida) >= limite:
                    return salida
        return salida

    # ── ritmo ──
    ritmo = lit_ritmo = literaria.get("ritmo", {})
    nivel = ritmo.get("nivel")
    puntos = {"vivo": 8.5, "regular": 6.5, "monotono": 4.0}.get(nivel, 6.0)
    if (ritmo.get("media_palabras") or 0) > 25:
        puntos -= 0.5
    P["ritmo"] = {
        "puntuacion": round(max(0.0, min(10.0, puntos)), 1),
        "estado": "correcto" if puntos >= 6 else "revisar",
        "hallazgo": {"variabilidad": ritmo.get("valor_bruto"),
                     "media_palabras": ritmo.get("media_palabras"),
                     "nivel": nivel},
        "evidencia": _ev(ritmo.get("evidencia")),
    }

    # ── diálogo ──
    eq = literaria.get("equilibrio", {})
    pct_dlg = eq.get("dialogo") or 0.0
    if 12 <= pct_dlg <= 45:
        puntos, estado = 8.0, "correcto"
    elif 6 <= pct_dlg < 12 or 45 < pct_dlg <= 65:
        puntos, estado = 6.0, "correcto"
    else:
        puntos, estado = 4.0, "revisar"
    P["dialogo"] = {
        "puntuacion": puntos,
        "estado": estado,
        "hallazgo": {"porcentaje_palabras": pct_dlg,
                     "lineas": doc.get("lineas_dialogo", 0),
                     "escenas_con_dialogo": esc_n},
        "evidencia": _ev(eq.get("evidencia")),
    }

    # ── estructura ──
    if caps_n >= 3:
        puntos = 8.0
    elif caps_n >= 1:
        puntos = 6.5
    else:
        # sin capítulos marcados NO es un defecto: se marca sin_datos
        puntos = 6.0
    estado = "correcto" if caps_n >= 3 else "sin_datos"
    notas = []
    if caps_n and esc_n and esc_n / caps_n > 12:
        puntos -= 1.5
        estado = "revisar"
        notas.append("posible_fragmentacion")
    if esc_n == 0:
        puntos -= 1.0
        estado = "revisar"
        notas.append("sin_escenas")
    P["estructura"] = {
        "puntuacion": round(max(0.0, puntos), 1),
        "estado": estado,
        "hallazgo": {"capitulos": caps_n, "escenas": esc_n, "avisos": notas},
        "evidencia": ["%d capítulos, %d escenas" % (caps_n, esc_n)],
    }

    # ── coherencia temporal ──
    if not cont.get("hitos_temporales"):
        puntos, estado = 6.0, "sin_datos"
    else:
        puntos = 8.0 - 1.0 * len(conoc)
        estado = "correcto" if not conoc else "revisar"
    P["coherencia_temporal"] = {
        "puntuacion": round(max(0.0, puntos), 1),
        "estado": estado,
        "hallazgo": {"hitos": len(cont.get("hitos_temporales", [])),
                     "saltos": cont.get("saltos_temporales", 0),
                     "contradicciones_candidatas": len(conoc)},
        "evidencia": _ev([h.get("evidencia") for h in
                          cont.get("hitos_temporales", [])[:5]]
                         + [c.get("evidencia") for c in conoc]),
    }

    # ── coherencia espacial ──
    lugares = cont.get("lugares", [])
    if not lugares:
        puntos, estado = 6.0, "sin_datos"
    else:
        puntos = 8.0 - 1.0 * len(transi)
        estado = "correcto" if not transi else "revisar"
    P["coherencia_espacial"] = {
        "puntuacion": round(max(0.0, puntos), 1),
        "estado": estado,
        "hallazgo": {"lugares": len(lugares),
                     "desplazamientos": cont.get("desplazamientos", 0),
                     "contradicciones_candidatas": len(transi)},
        "evidencia": _ev(["%s ×%d" % (n, c) for n, c in lugares[:5]]
                         + [c.get("evidencia") for c in transi]),
    }

    # ── personajes ──
    n_pers = len(pers)
    sin_ev = [p["nombre"] for p in pers
              if not p.get("evidencia_pos") and not p.get("por_capitulo")]
    if n_pers == 0:
        puntos, estado = 5.0, "sin_datos"
    elif n_pers == 1:
        puntos, estado = 6.5, "correcto"
    else:
        puntos, estado = 8.0, "correcto"
        total_m = sum(p.get("menciones_total", 0) for p in pers) or 1
        top = max(pers, key=lambda p: p.get("menciones_total", 0))
        cuota = top.get("menciones_total", 0) / total_m
        if n_pers >= 3 and cuota > 0.6:
            puntos -= 1.0
            P_conc = top.get("nombre")
        else:
            P_conc = None
        puntos -= 1.0 * len(sin_ev)
        if sin_ev:
            estado = "revisar"
        hall_p = {"personajes": n_pers, "sin_evidencia": sin_ev,
                  "concentracion": ({"nombre": P_conc} if P_conc else None)}
    if n_pers <= 1:
        hall_p = {"personajes": n_pers, "sin_evidencia": sin_ev,
                  "concentracion": None}
    P["personajes"] = {
        "puntuacion": round(max(0.0, puntos), 1),
        "estado": estado,
        "hallazgo": hall_p,
        "evidencia": _ev(["%s ×%d" % (p["nombre"], p.get("menciones_total", 0))
                          for p in pers[:5]]),
    }

    # ── repeticiones ──
    if repeticiones is None:
        puntos, estado = 6.0, "sin_datos"
        hall_r = {}
        ev_r = []
    else:
        frases = repeticiones.get("frases_repetidas", 0)
        exceso = repeticiones.get("exceso", 0.0)
        # Las frases repetidas son la señal seria (posible copia); la
        # frecuencia de palabras comunes («dijo», «casa») es débil y no puede
        # hundir la nota: con «dijo» ×22 un documento de prueba llegaba a 0,7.
        puntos = 9.0 - 0.4 * frases - min(2.0, exceso * 300)
        puntos = round(max(2.0, puntos), 1)
        estado = "correcto" if puntos >= 6 else "revisar"
        hall_r = {"frases_repetidas": frases, "exceso_relativo": round(exceso, 4),
                  "top": repeticiones.get("top", [])[:4]}
        ev_r = ["«%s» ×%d" % (w, c) for w, c in repeticiones.get("top", [])[:4]]
    P["repeticiones"] = {
        "puntuacion": puntos, "estado": estado,
        "hallazgo": hall_r, "evidencia": ev_r,
    }

    # ── descripción ──
    desc = literaria.get("descripcion", {})
    nivel_d = desc.get("nivel")
    # una densidad baja de descripción NO es un defecto por sí misma (puede
    # ser coherente con el género): solo se premia cuando está presente
    puntos = {"alta": 8.0, "media": 7.0}.get(nivel_d, 6.0)
    P["descripcion"] = {
        "puntuacion": puntos,
        "estado": "correcto",
        "hallazgo": {"oraciones_sensoriales": desc.get("oraciones_sensoriales", 0),
                     "porcentaje": desc.get("valor_bruto"), "nivel": nivel_d},
        "evidencia": _ev(desc.get("evidencia")),
    }

    # ── global: media de los ocho indicadores ──
    claves = ["ritmo", "dialogo", "estructura", "coherencia_temporal",
              "coherencia_espacial", "personajes", "repeticiones",
              "descripcion"]
    media = sum(P[k]["puntuacion"] for k in claves) / len(claves)
    return {"dimensiones": P, "global": round(media, 1), "claves": claves}


# ═══════════════════════════════════════════════════════════════════════
#  CAPA SEMÁNTICA · NVIDIA Step 5 Preview (visión y lenguaje)
# ═══════════════════════════════════════════════════════════════════════
# En Editorial la IA no sustituye a las capas locales: las PUESTE A PRUEBA. Se
# le manda el resumen de lo que el motor ha medido y se le pide su lectura
# editorial del mismo texto; después se contrastan las dos. Si la IA no está
# disponible, el análisis local se publica igual (nunca se depende de ella).

# v3.18.1: el modelo lo decide el catálogo (backend/modelos_ia.py).
def _modelo_texto():
    try:
        import modelos_ia
        return modelos_ia.modelo_texto()
    except Exception:
        return "stepfun-ai/step-5-preview"


NVIDIA_MODELO = _modelo_texto()
NVIDIA_ENDPOINT = "https://integrate.api.nvidia.com/v1/chat/completions"
NVIDIA_LLAVE_SERVICIO = "ia_nvidia"   # (histórico: Llavero de macOS)
# La respuesta editorial es un JSON de ~2.400 tokens (medido: 1.697 chars en
# 158,9 s). Con 24.576 el endpoint tardaba más de 240 s; con 4096 responde en
# ~160 s. El motor OCR usa SU constante en ocr_orquestador.py (no se toca).
NVIDIA_MAX_TOKENS = 4096
_PROMPT_EDITORIAL = (
    "Eres un editor profesional de narrativa. Lee el manuscrito que te envío y "
    "devuelve SOLO un objeto JSON con esta forma exacta:\n"
    '{"valoracion_general": "texto de 2 a 4 frases",'
    '"puntuacion_sugerida": numero del 1 al 10,'
    '"fortalezas": ["hasta 4, cada una con su motivo"],'
    '"riesgos": ["hasta 4, cada una con su motivo"],'
    '"accion_detectada": "alta|media|baja",'
    '"tension_detectada": "alta|media|baja",'
    '"personajes_principales": ["nombres"],'
    '"capitulo_clave": "número o título del capítulo donde cambia la historia"}\n'
    "Reglas: no inventes personajes ni hechos que no estén en el texto; si algo "
    "no se puede saber, dilo; no corrijas la ortografía del original; no "
    "resumas la trama.")


def _clave():
    """Clave vigente (fuente única: clave_nvidia)."""
    try:
        import clave_nvidia

        return clave_nvidia.clave_nvidia()
    except Exception:
        return None  # sin módulo de clave: IA no disponible, no un 500


def ia_editorial_disponible():
    """¿Hay clave de NVIDIA disponible?

    Fuente única de verdad: `clave_nvidia` (variable de entorno o fichero
    privado `secrets/lds_nvidia_key`, con `secrets/` en 0700). El Llacero de
    macOS sigue funcionando donde existe. La clave nunca se muestra ni se
    registra.
    """
    try:
        import clave_nvidia

        return clave_nvidia.disponible()
    except Exception:
        return False


def ia_editorial(texto, max_caracteres=26000, timeout=300):
    """Lectura editorial de NVIDIA Step 5 sobre el manuscrito.

    Se envía el texto (recortado si es muy largo, con aviso) y se devuelve el
    dict de la IA o None con el motivo. No lanza nunca.
    """
    if not ia_editorial_disponible():
        return None, "clave NVIDIA no disponible"
    import json as _json
    import time
    import urllib.error
    import urllib.request

    recortado = False
    if len(texto) > max_caracteres:
        texto = texto[:max_caracteres]
        recortado = True
    # reasoning_effort=low: medido, baja la latencia de 260-300 s (corte del
    # gateway) a ~141 s sin perder calidad del JSON (aceptado por el endpoint;
    # si algún día lo rechazara, se ignora y se reintenta sin él).
    cuerpo = {"model": _modelo_texto(), "max_tokens": NVIDIA_MAX_TOKENS,
              "temperature": 0.1, "reasoning_effort": "low",
              "messages": [
                  {"role": "system", "content": _PROMPT_EDITORIAL},
                  {"role": "user", "content": texto}]}
    req = urllib.request.Request(
        NVIDIA_ENDPOINT, data=_json.dumps(cuerpo).encode(), method="POST",
        headers={"Content-Type": "application/json",
                 "Authorization": "Bearer " + _clave()})
    t0 = time.time()
    # La latencia de Step 5 varía 160-300 s según la carga (medido): ante un
    # timeout se reintenta UNA vez; si vuelve a fallar, se devuelve el motivo y
    # el análisis local se publica igual.
    ultimo_motivo = None
    for intento in range(2):
        try:
            req2 = urllib.request.Request(
                NVIDIA_ENDPOINT, data=_json.dumps(cuerpo).encode(),
                method="POST",
                headers={"Content-Type": "application/json",
                         "Authorization": "Bearer " + _clave()})
            with urllib.request.urlopen(req2, timeout=timeout) as r:
                d = _json.loads(r.read().decode())
            m = d["choices"][0]["message"]
            bruto = (m.get("content") or "").strip()
            respuesta = _extraer_json(bruto)
            if respuesta is None:
                return None, "la IA no devolvió un JSON válido"
            respuesta["_recortado"] = recortado
            respuesta["_duracion"] = round(time.time() - t0, 1)
            respuesta["_intentos"] = intento + 1
            return respuesta, None
        except urllib.error.HTTPError as e:
            try:
                detalle = e.read().decode()[:160]
            except Exception:
                detalle = ""
            # 4xx no se reintenta (petición rechazada, no latencia)
            if 400 <= e.code < 500:
                return None, "HTTP %s: %s" % (e.code, detalle)
            ultimo_motivo = "HTTP %s: %s" % (e.code, detalle)
        except Exception as e:
            ultimo_motivo = str(e)[:160]
        if intento == 0:
            time.sleep(2)
    return None, ultimo_motivo or "timeout"


def _extraer_json(texto):
    """Saca el primer objeto JSON de la respuesta de la IA."""
    import json as _json
    if not texto:
        return None
    try:
        return _json.loads(texto)
    except Exception:
        pass
    inicio = texto.find("{")
    fin = texto.rfind("}")
    if inicio >= 0 and fin > inicio:
        try:
            return _json.loads(texto[inicio:fin + 1])
        except Exception:
            return None
    return None


def contrastar_con_ia(local, ia):
    """Capa 6 sobre la IA: ¿coincide con lo medido? ¿Inventa algo?

    Devuelve el contraste con tres etiquetas por punto: coincide, discrepa o
   lo que la IA añade.
    """
    if not ia:
        return None
    puntos = []
    literaria = local.get("literaria", {})
    # acción
    accion_local = (literaria.get("accion", {}) or {}).get("nivel")
    accion_ia = ia.get("accion_detectada")
    if accion_ia and accion_local:
        puntos.append({
            "punto": "acción",
            "local": accion_local,
            "ia": accion_ia,
            "contraste": ("coincide" if accion_local == accion_ia
                          else "discrepa"),
        })
    tension_local = (literaria.get("tension", {}) or {}).get("nivel")
    tension_ia = ia.get("tension_detectada")
    if tension_ia and tension_local:
        puntos.append({
            "punto": "tensión",
            "local": tension_local,
            "ia": tension_ia,
            "contraste": ("coincide" if tension_local == tension_ia
                          else "discrepa"),
        })
    # personajes: ¿la IA nombra alguno que el motor no ha detectado?
    pers_locales = local.get("memoria", {}).get("personajes", {}) \
        .get("personajes", [])
    locales = {p["nombre"].lower() for p in pers_locales}
    # se suman las VARIANTES de cada personaje (nombre completo, apellidos,
    # formas cortas): así la IA que cita «Mendoza» no aparece como desconocida
    nombres = set(locales)
    for p in pers_locales:
        nombres.update(str(v).lower() for v in p.get("variantes", []))
    for n in ia.get("personajes_principales", []) or []:
        if n and n.lower() not in nombres:
            nuevos = [x for x in locales if n.lower() in x or x in n.lower()]
            puntos.append({
                "punto": "personaje citado por la IA",
                "ia": n,
                "local": "no detectado localmente" if not nuevos else
                "coincide con %s" % nuevos[0],
                "contraste": "complementa" if not nuevos else "coincide",
            })
    coinciden = sum(1 for p in puntos if p["contraste"] == "coincide")
    discrepan = [p for p in puntos if p["contraste"] == "discrepa"]
    return {
        "puntos": puntos[:8],
        "resumen": ("%d de %d aspectos medidos coinciden con la lectura local"
                    % (coinciden, len(puntos))),
        "discrepancias": discrepan,
        "nota": ("la IA aporta lectura semántica; donde discrepa del motor "
                 "local se muestran las dos, no se elige una en silencio"),
    }


# ═══════════════════════════════════════════════════════════════════════
#  ESCENAS POR CATEGORÍA · categoría principal + marcas solapadas
# ═══════════════════════════════════════════════════════════════════════
# Diseño honesto (22/12/2026, tras medir >500 % sumando categorías):
#
#   · Cada escena tiene UNA categoría principal (la de mayor puntuación
#     normalizada entre las que superan su umbral; si ninguna, «otras»).
#     numero_escenas / palabras / porcentaje se refieren a esa categoría
#     principal y SUMAN ~100 % entre categorías.
#   · Aparte, escenas_con_marca / palabras_con_marca /
#     porcentaje_con_marca cuentan las escenas CON MARCA de cada
#     categoría (multi-etiqueta, solapadas): una escena romántica con
#     diálogo cuenta en las dos marcas y esos porcentajes NO suman 100.
#     El campo solapamiento=True y la definicion de cada categoría lo
#     declaran; la interfaz debe etiquetarlos «escenas con marca de X
#     (solapadas)», no como reparto del libro.
#   · Solo escenas de CAPÍTULOS: prólogo/índice/epílogo no aportan
#     escenas ni evidencias (antes el prólogo era la evidencia de
#     «explícitas» y el capítulo 1 la de «terror»).
#   · Marcas débiles no bastan: una sola mención de «sexo», «miedo»,
#     «oscuridad», «corazón» o «quiero» no convierte una escena en
#     explícita/de terror/romántica. Se exigen ≥2 marcas con densidad
#     mínima y, en románticas/terror/humor, al menos una marca fuerte
#     (beso/abrazo, terror/sangre/amenaza, risa/broma…) o ≥3 marcas.
#   · La evidencia es la oración que CONTIENE las marcas (con las marcas
#     listadas en marcas_evidencia), no el principio de la escena.
#   · Sin raíces de 1-2 letras: «v/o/ca/cre/le» ya no inflan
#     descripción/reflexión (ver clase_verbal).

# Cambios «fuertes»: transforman la situación, no la describen. Son la base de
# la medida de ACCIÓN que usan la capa literaria y la de escenas (la MISMA
# función para las dos: si midieran distinto, la auditoría acusaría una
# contradicción inventada por el propio motor). Raíz + desinencia válida:
# «ca-» en cayó sí, en casa no; «hu-» en huyó sí, en humano no.
_CAMBIOS_FUERTES = ("romp", "destru", "atac", "dispar", "luch",
                    "persig", "persigu", "escap", "tir", "empuj", "golp",
                    "derrib", "arranc", "met", "salt", "abandon",
                    "trenc", "llanç", "empent")

# Raíces de categoría (es/ca, sin acentos: se comparan normalizadas pero
# exigiendo que lo que sigue a la raíz sea una terminación real de
# nombre/verbo/adjetivo: «bes-» en beso/besa/besó sí, en bestia no;
# «sex-» en sexo/sexual sí, en sexto no; «quer-» en quiero/quería sí,
# en querella no).
_RAICES_CATEGORIA = {
    "romanticas": ("amor", "amar", "amad", "bes", "abraz", "abraç",
                   "acarici", "enamor", "corazon", "cor", "quer",
                   "parej", "parell", "pasion", "passio", "ternur",
                   "tendres", "estim", "peton"),
    "explicitas": ("desnud", "despull", "sex", "orgasm", "penetr",
                   "excit", "desvest", "erot", "carnal", "genital",
                   "ereccion", "ereccio", "eyacul", "ejacul",
                   "masturb", "pornogr", "lujuri", "luxuri", "lasciv",
                   "obscen", "impudic"),
    "humor": ("reir", "riure", "risa", "rialla", "sonre", "sonris",
              "somri", "broma", "chist", "acudit", "ironi", "sarcas",
              "burl", "divert", "gracios", "carcajad", "riallada"),
    "terror": ("mied", "terror", "panic", "temb", "oscur", "foscor",
               "fosc", "sangr", "sang", "amenaz", "amenaç", "grit",
               "crid", "huy", "fug", "muer", "mort", "peligr",
               "perill", "horror", "aterr", "escalofri", "calfred",
               "esglai", "espant", "poruc"),
}
# Marcas FUERTES: prueban la categoría. Las demás son débiles (corazón,
# quiero, miedo, oscuridad, ironía…): solas o en pareja débil no bastan.
_RAICES_FUERTES = {
    "romanticas": {"amor", "amar", "amad", "bes", "abraz", "abraç",
                   "acarici", "enamor", "estim", "peton"},
    "explicitas": set(_RAICES_CATEGORIA["explicitas"]),
    "humor": {"reir", "riure", "risa", "rialla", "sonre", "sonris",
              "somri", "broma", "chist", "acudit", "carcajad",
              "riallada"},
    "terror": {"terror", "panic", "sangr", "sang", "amenaz", "amenaç",
               "horror", "aterr", "escalofri", "calfred", "esglai",
               "espant", "muer", "mort"},
}
# Terminaciones admisibles tras la raíz de categoría.
_TERMINACIONES_CATEGORIA = {
    "", "a", "as", "o", "os", "e", "es", "ó", "aba", "abas", "aban",
    "ando", "ado", "ada", "ados", "adas", "ía", "ió", "iendo", "ido",
    "ida", "ar", "er", "ir", "ant", "ent", "int", "at", "ats", "ut",
    "uts", "it", "its", "ava", "aves", "aven", "ia", "ies", "ien",
    "à", "aren", "é", "eren", "í", "iren", "aria", "arien", "ería",
    "iría", "oso", "osa", "osos", "osas", "idad", "idades", "itat",
    "ez", "ante", "antes", "ación", "aciones", "acio", "acions",
    "ico", "ica", "icos", "icas", "ic", "isme", "ismo", "ista",
    "or", "ores", "iento", "ienta", "ador", "adora", "ual", "uales",
    "ualidad", "y", "s", "te", "to", "tos", "ada", "ades", "udes",
    "ides", "eix", "eixen", "ava", "àvem", "àveu",
}


def _marcas_raiz(texto, raices):
    """Palabras del texto que son marca de esas raíces (con terminación
    válida). Devuelve la lista de palabras tal como aparecen."""
    salida = []
    for m in re.finditer(r"\b([A-Za-záéíóúüñàèìòùçÁÉÍÓÚÜÑÀÈÌÒÙÇ']{3,})\b",
                         texto or ""):
        p = _norm(m.group(1))
        for r in raices:
            if p.startswith(r) and p[len(r):] in _TERMINACIONES_CATEGORIA:
                salida.append(m.group(1))
                break
    return salida


def _raices_en(texto, raices):
    """Veces que aparece alguna de esas raíces (nombres y verbos)."""
    return len(_marcas_raiz(texto, raices))


def _es_accion(palabra, idioma=None):
    """¿Es una forma verbal de movimiento o cambio fuerte?

    Se exige que la palabra SEA verbo (tiempo identificable) y que la
    raíz lleve desinencia válida: «casa» no es acción por empezar por
    «ca-», «humano» no por «hu-», «calle» no por «ca-».
    """
    if not tiempo_verbal(palabra, idioma):
        return False
    if clase_verbal(palabra, idioma) == "movimiento":
        return True
    p = _limpiar_forma(palabra)
    for r in _CAMBIOS_FUERTES:
        if p.startswith(r):
            resto = p[len(r):]
            for idi in ((idioma,) if idioma in ("es", "ca")
                        else ("es", "ca")):
                for conj in ("ar", "er", "ir"):
                    if resto in _DESINENCIAS_CLASE.get((idi, conj), set()):
                        return True
    return False


def densidad_accion(texto, max_caracteres=6000, idioma=None):
    """Proporción de formas verbales de acción sobre el total de oraciones.

    Se mide sobre el MISMO tramo de texto (antes se contaban las oraciones de
    los primeros 6.000 caracteres y los verbos de todo el libro: de ahí salían
    proporciones imposibles, del 548 %).
    """
    tramo = texto[:max_caracteres]
    if idioma not in ("es", "ca", "en"):
        idioma = _detectar_idioma(tramo)
    ling = analizar_linguistica(tramo, idioma)
    n_orac = max(1, ling["totales"].get("oraciones", 1))
    n = sum(1 for m in re.finditer(
        r"\b([A-Za-záéíóúüñàèìòùçÁÉÍÓÚÜÑÀÈÌÒÙÇ']{3,})\b", tramo)
        if _es_accion(m.group(1), idioma))
    return n / n_orac


_DEFINICION_CATEGORIA = (
    "numero_escenas/palabras/porcentaje = escenas cuya categoría "
    "principal es esta; suman ~100 % entre categorías. "
    "escenas_con_marca/palabras_con_marca/porcentaje_con_marca = "
    "escenas con marca de esta categoría (multi-etiqueta, solapadas "
    "con otras): no suman 100 % y deben etiquetarse «escenas con "
    "marca de X (solapadas)».")


def escenas_por_categoria(texto, caps=None, escenas_=None):
    """Escenas por categoría principal, con marcas solapadas declaradas.

    API (ver _DEFINICION_CATEGORIA): los campos históricos
    nombre/icono/numero_escenas/palabras/porcentaje/capitulos/evidencia/
    metodo/determinada se conservan, pero numero_escenas/palabras/
    porcentaje ahora son de la categoría PRINCIPAL de cada escena y
    suman ~100 %. Campos nuevos por categoría:
    numero_escenas_principal, palabras_principal, porcentaje_principal
    (alias explícitos), escenas_con_marca, palabras_con_marca,
    porcentaje_con_marca, capitulos_con_marca, solapamiento (True),
    definicion, marcas_evidencia, capitulo_evidencia,
    evidencia_es_principal, determinada_principal.
    La interfaz/app debe pasar estos campos y etiquetar las marcas
    como solapadas; el porcentaje principal ya puede mostrarse como
    reparto del libro.
    """
    if caps is None:
        caps = capitulos(texto)
    if escenas_ is None:
        escenas_ = escenas(texto, caps)
    idioma = _detectar_idioma(texto)
    nombres = {
        "romanticas": "esc_romanticas", "explicitas": "esc_explicitas",
        "humor": "esc_humor", "terror": "esc_terror",
        "drama": "esc_drama", "accion": "esc_accion",
        "reflexion": "esc_reflexion", "dialogo": "esc_dialogo",
        "descripcion": "esc_desc", "otras": "esc_otras",
    }
    iconos = {
        "romanticas": "❤️", "explicitas": "🔥", "humor": "😊",
        "terror": "👻", "drama": "😣", "accion": "✖", "reflexion": "💬",
        "dialogo": "💬", "descripcion": "🖼️", "otras": "📄",
    }
    claves = list(nombres)
    total_palabras = max(1, sum(s["palabras"] for s in escenas_))
    dialogo_todo = dialogo_lineas(texto)

    # ── puntuación por escena y categoría ──
    # score >= 1 = la escena tiene marca de la categoría; la principal
    # es la de mayor score (desempate: la más específica primero).
    _PRIORIDAD = ("explicitas", "terror", "romanticas", "humor",
                  "dialogo", "accion", "drama", "reflexion",
                  "descripcion", "otras")
    # score 1.0 = umbral de marca; >1, marca más densa. Así «con
    # marca» (score>=1) y «principal» (mayor score) son coherentes.
    _UMBRAL_DENSIDAD = {"romanticas": 0.3, "explicitas": 0.3,
                        "humor": 0.3, "terror": 0.3}
    def _sin_encabezado(texto_escena):
        lineas = texto_escena.split("\n", 1)
        if len(lineas) == 2 and (_RE_CAPITULO.match(lineas[0].strip())
                                 or _RE_CAPITULO_NUM.match(
                                     lineas[0].strip())
                                 or _RE_SECCION.match(lineas[0].strip())):
            return lineas[1]
        return texto_escena

    por_escena = []          # [{escena, scores, marcas, evidencia...}]
    for s in escenas_:
        cuerpo = _sin_encabezado(s["texto"])
        ling = analizar_linguistica(cuerpo[:6000], idioma)
        tot = ling["totales"]
        n_orac = max(1, tot.get("oraciones", 1))
        scores = {}
        marcas = {}
        # categorías por raíces con marca fuerte/débil
        for clave in ("romanticas", "explicitas", "humor", "terror"):
            encontradas = _marcas_raiz(cuerpo,
                                       _RAICES_CATEGORIA[clave])
            fuertes = [w for w in encontradas
                       if any(_norm(w).startswith(r)
                              for r in _RAICES_FUERTES[clave])]
            densidad = len(encontradas) / max(1, s["palabras"]) * 100
            marcas[clave] = encontradas
            if len(encontradas) >= 2 and densidad >= 0.3 \
                    and (fuertes or len(encontradas) >= 3):
                scores[clave] = min(
                    3.0, densidad / _UMBRAL_DENSIDAD[clave])
        # categorías lingüísticas por densidad de clase verbal
        def _score_clase(clase, umbral, minimo=2):
            n = tot.get(clase, 0)
            if n >= minimo and n / n_orac >= umbral:
                return min(3.0, (n / n_orac) / umbral)
            return None

        for clave, clase, umbral in (
                ("drama", "afecto", 0.06),
                ("reflexion", "cognicion", 0.075),
                ("descripcion", "percepcion", 0.10)):
            sc = _score_clase(clase, umbral)
            if sc is not None:
                scores[clave] = sc
        # acción: verbos de movimiento/cambio fuerte por oración
        dens_acc = densidad_accion(cuerpo, idioma=idioma)
        n_acc = round(dens_acc * n_orac)
        if n_acc >= 2 and dens_acc >= 0.04:
            scores["accion"] = min(3.0, dens_acc / 0.04)
        # diálogo: parte de palabras en intervenciones de la escena
        lineas = [l for l in dialogo_todo
                  if s["inicio"] <= l["inicio"] < s["fin"]]
        palabras_dlg = sum(len(palabras(l["texto"])) for l in lineas)
        parte_dlg = palabras_dlg / max(1, s["palabras"])
        if lineas and (parte_dlg >= 0.20
                       or (len(lineas) >= 3 and parte_dlg >= 0.12)):
            scores["dialogo"] = min(3.0, parte_dlg / 0.20)
        # principal: mayor score >= 1; si ninguna llega, «otras»
        candidatas = [c for c in _PRIORIDAD
                      if scores.get(c, 0) >= 1.0]
        principal = (max(candidatas,
                         key=lambda c: (scores[c],
                                        -_PRIORIDAD.index(c)))
                     if candidatas else "otras")
        por_escena.append({
            "escena": s, "cuerpo": cuerpo, "ling": ling, "scores": scores,
            "marcas": marcas, "principal": principal,
            "lineas_dialogo": lineas, "palabras_dialogo": palabras_dlg,
        })

    def _evidencia(clave):
        """Oración que prueba la marca, de la escena con mayor score."""
        con_marca = [d for d in por_escena if d["scores"].get(clave, 0) >= 1]
        if not con_marca:
            return "", [], None, False
        mejor = max(con_marca, key=lambda d: d["scores"][clave])
        s = mejor["escena"]
        if clave in _RAICES_CATEGORIA:
            # oración con más marcas de la categoría
            mejor_oracion, mejor_marcas = "", []
            for oracion, _ini in _posiciones(mejor["cuerpo"]):
                ms = _marcas_raiz(oracion, _RAICES_CATEGORIA[clave])
                if len(ms) > len(mejor_marcas):
                    mejor_oracion, mejor_marcas = oracion, ms
            evidencia = re.sub(r"\s+", " ", mejor_oracion).strip()[:160]
            return (evidencia, mejor_marcas[:6], s.get("capitulo"),
                    mejor["principal"] == clave)
        if clave == "dialogo":
            linea = mejor["lineas_dialogo"][0]["texto"] \
                if mejor["lineas_dialogo"] else ""
            return (re.sub(r"\s+", " ", linea).strip()[:160],
                    ["intervención de diálogo"], s.get("capitulo"),
                    mejor["principal"] == clave)
        clase = {"accion": ("movimiento", "cambio"),
                 "drama": ("afecto",), "reflexion": ("cognicion",),
                 "descripcion": ("percepcion",)}[clave]
        perfiles = [p for p in mejor["ling"]["oraciones"]
                    if p["palabras"] >= 5
                    and any(p["clases"].get(c, 0) for c in clase)]
        if not perfiles:
            return "", [], s.get("capitulo"), mejor["principal"] == clave
        perfil = max(perfiles,
                     key=lambda p: sum(p["clases"].get(c, 0) for c in clase))
        marcas_ev = [w for w in palabras(perfil["texto"])
                     if clase_verbal(w, idioma) in clase][:6]
        return (re.sub(r"\s+", " ", perfil["texto"]).strip()[:160],
                marcas_ev, s.get("capitulo"),
                mejor["principal"] == clave)

    _METODOS = {
        "romanticas": "marcas románticas fuertes (beso/abrazo/amor…) "
                      "con densidad por escena; marcas débiles solas "
                      "(corazón/quiero) no bastan",
        "explicitas": "marcas explícitas fuertes, ≥2 con densidad "
                      "mínima; una mención suelta no basta",
        "humor": "marcas de humor fuertes (risa/broma…) con densidad "
                 "por escena",
        "terror": "marcas de terror fuertes (terror/sangre/amenaza…) "
                  "con densidad por escena; miedo/oscuridad solos "
                  "no bastan",
        "accion": "verbos de movimiento y cambio fuerte por oración "
                  "(capa lingüística)",
        "drama": "verbos de afecto por oración (capa lingüística)",
        "reflexion": "verbos de cognición por oración (capa lingüística)",
        "descripcion": "verbos de percepción por oración (capa "
                       "lingüística, sin raíces de 1-2 letras)",
        "dialogo": "parte de palabras en intervenciones de diálogo "
                   "de la escena",
        "otras": "escenas sin marca suficiente de ninguna categoría",
    }

    categorias = {}
    for clave in claves:
        principales = [d for d in por_escena if d["principal"] == clave]
        con_marca = [d for d in por_escena
                     if d["scores"].get(clave, 0) >= 1] \
            if clave != "otras" else principales
        palabras_p = sum(d["escena"]["palabras"] for d in principales)
        palabras_m = sum(d["escena"]["palabras"] for d in con_marca)
        evidencia, marcas_ev, cap_ev, ev_principal = _evidencia(clave) \
            if clave != "otras" else ("", [], None, False)
        reg = {
            "nombre": nombres[clave], "icono": iconos[clave],
            # categoría principal (suma ~100 % entre categorías)
            "numero_escenas": len(principales),
            "palabras": palabras_p,
            "porcentaje": round(100.0 * palabras_p / total_palabras, 2),
            "numero_escenas_principal": len(principales),
            "palabras_principal": palabras_p,
            "porcentaje_principal": round(
                100.0 * palabras_p / total_palabras, 2),
            "capitulos": sorted(
                {d["escena"].get("capitulo") for d in principales},
                key=lambda x: (x is None, x)),
            # marcas multi-etiqueta (solapadas, no suman 100 %)
            "escenas_con_marca": len(con_marca),
            "palabras_con_marca": palabras_m,
            "porcentaje_con_marca": round(
                100.0 * palabras_m / total_palabras, 2),
            "capitulos_con_marca": sorted(
                {d["escena"].get("capitulo") for d in con_marca},
                key=lambda x: (x is None, x)),
            "solapamiento": True,
            "definicion": _DEFINICION_CATEGORIA,
            "evidencia": evidencia,
            "marcas_evidencia": marcas_ev,
            "capitulo_evidencia": cap_ev,
            "evidencia_es_principal": ev_principal,
            "metodo": _METODOS[clave],
            "determinada": bool(con_marca),
            "determinada_principal": bool(principales),
        }
        if clave == "dialogo":
            reg["intervenciones"] = len(dialogo_todo)
            reg["definicion_escena"] = (
                "Una escena de diálogo es la escena cuya categoría "
                "principal es el diálogo; escenas_con_marca cuenta las "
                "que contienen intervenciones suficientes, solapadas "
                "con otras categorías. Cada intervención es una línea "
                "de habla.")
        categorias[clave] = reg
    return categorias
