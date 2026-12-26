# -*- coding: utf-8 -*-
"""Anàlisi de text estil examen d'institut (LibraryDS, local).

Comentari de text complet i estructurat en l'idioma del text (ca/es/en):
tema i subtemes, intenció de l'autor, estructura, narrador i veu,
personatges, espai i temps, estil i recursos retòrics, to i registre,
context, interpretació desenvolupada i conclusió — redactat com un
examen («Desenvolupa el tema»), no com una llista de recomptes.

Regles de veritat (les de l'ou, docs/2026-12-22-DISSENY-OU-LIBRARYDS.md):

* Motor local extractiu/regles. Cap crida externa en aquest mòdul.
* Cada afirmació porta ``tipo``: ``evidencia`` (amb cites exactes),
  ``interpretacion`` (lectura raonada, marcada com a tal),
  ``candidato`` (possible recurs, per confirmar) o ``no_encontrado``
  (s'hi ha buscat i no hi és; no s'inventa).
* Cada cita és verificable: ``texto[inicio:fin] == fragmento``.
* El context (època, autor, moviment) només s'afirma si el text el dona
  explícitament; si no, es diu que no és determinable des del text.
* No duplica ``literario_analisis`` (recomptes/capes de tot el llibre) ni
  ``editorial_analisis`` (lingüística/continuïtat): això és el comentari
  d'un text concret, com el que es fa a classe.

Contracte opcional d'IA externa (preparat, sense enviar res):
``preparar_peticion_ia`` exigeix proveïdor, cost estimat, sostre i
confirmació, i queda bloquejat en mode privat; ``validar_respuesta_ia``
només accepta afirmacions amb cites que existeixin literalment.
"""

import re
import unicodedata
from collections import Counter

import idiomas

IDIOMAS_SOPORTADOS = ("ca", "es", "en")
MIN_CARACTERES = 120
MAX_CARACTERES = 120000

_PALABRA = re.compile(r"[A-Za-zÀ-ÖØ-öø-ÿĀ-ž']+")
_FRASE = re.compile(r"[^.!?…\n]+(?:[.!?…]+[»\"”’)]?|$)", re.M)


def _norm(s):
    s = unicodedata.normalize("NFKD", (s or "").lower())
    return "".join(c for c in s if not unicodedata.combining(c))


def _evidencia(texto, inicio, fin):
    inicio = max(0, inicio)
    fin = min(len(texto), fin)
    while inicio < fin and texto[inicio].isspace():
        inicio += 1
    while fin > inicio and texto[fin - 1].isspace():
        fin -= 1
    return {"fragmento": texto[inicio:fin], "inicio": inicio, "fin": fin}


def _afirmacion(texto_afirmacion, tipo, evidencias=(), confianza=None):
    return {
        "texto": texto_afirmacion,
        "tipo": tipo,  # evidencia | interpretacion | candidato | no_encontrado
        "evidencias": list(evidencias),
        "confianza": confianza,
    }


def _frases(texto):
    """Frases amb posicions exactes: [(inicio, fin, fragmento), ...]."""
    out = []
    for m in _FRASE.finditer(texto):
        frag = m.group(0)
        if len(_PALABRA.findall(frag)) < 2:
            continue
        ev = _evidencia(texto, m.start(), m.end())
        if ev["fragmento"]:
            out.append((ev["inicio"], ev["fin"], ev["fragmento"]))
    return out


def _parrafos(texto):
    out, pos = [], 0
    for bloque in re.split(r"\n\s*\n", texto):
        ini = texto.find(bloque, pos) if bloque.strip() else pos
        if bloque.strip():
            out.append(_evidencia(texto, ini, ini + len(bloque)))
            pos = ini + len(bloque)
    return out


def _palabras(texto):
    return [(m.group(0), m.start(), m.end()) for m in _PALABRA.finditer(texto)]


# ---------------------------------------------------------------- lèxics
# Arrels (sense accents) per tema. Conservadors: paraules de contingut que
# un alumne reconeixeria com a camp semàntic, no qualsevol coincidència.
_TEMAS = {
    "ca": {
        "l'amor": ["amor", "estima", "enamora", "besa", "abraça", "cor"],
        "la mort i la pèrdua": ["mort", "morir", "moria", "dol", "pèrdua",
                                "absència", "enterr", "cementiri"],
        "el temps i la memòria": ["temps", "memòria", "record", "passat",
                                  "infantesa", "oblid"],
        "la llibertat": ["llibertat", "lliure", "presó", "cadena", "fugir",
                         "escapar", "tancat"],
        # «sol» és el sol, no solitud (Maragall); «espera» és esperar.
        "la solitud": ["solitud", "sola", "sols", "buit", "silenci", "ningú"],
        "la por": ["por", "temor", "espant", "terror", "tremol"],
        "l'esperança": ["esperança", "demà", "llum", "futur",
                        "somni"],
        "el poder i la injustícia": ["el poder", "poderós", "injust", "rei", "guerra",
                                     "violència", "opress", "amo"],
        "la natura": ["mar", "riu", "bosc", "arbre", "vent", "pluja",
                      "muntanya", "cel"],
        "la identitat": ["identitat", "qui sóc", "mirall", "rostre",
                         "jo mateix"],
        "el pensament i la ment": ["pensament", "ment", "consciència",
                                   "raó", "pensar", "reflexió"],
    },
    "es": {
        "el amor": ["amor", "ama", "enamora", "besa", "abraza", "corazón"],
        "la muerte y la pérdida": ["muerte", "morir", "moría", "duelo",
                                   "pérdida", "ausencia", "enterr",
                                   "cementerio"],
        "el tiempo y la memoria": ["tiempo", "memoria", "recuerdo",
                                   "pasado", "infancia", "olvido"],
        "la libertad": ["libertad", "libre", "prisión", "cadena", "huir",
                        "escapar", "encerrado"],
        # «solo» sol ser «solamente»; «espera» és esperar; «poder» és verb.
        "la soledad": ["soledad", "sola", "solos", "vacío", "silencio",
                       "nadie"],
        "el miedo": ["miedo", "temor", "espanto", "terror", "tembl"],
        "la esperanza": ["esperanza", "mañana", "luz", "futuro",
                         "sueño"],
        "el poder y la injusticia": ["el poder", "poderoso", "injust", "rey", "guerra",
                                     "violencia", "opres", "amo"],
        "la naturaleza": ["mar", "río", "bosque", "árbol", "viento",
                          "lluvia", "montaña", "cielo"],
        "la identidad": ["identidad", "quién soy", "espejo",
                         "rostro", "yo mismo"],
        "el pensamiento y la mente": ["pensamiento", "mente",
                                      "conciencia", "razón", "pensar",
                                      "reflexión"],
    },
    "en": {
        "love": ["love", "loved", "kiss", "embrace", "heart", "beloved"],
        "death and loss": ["death", "die", "died", "grief", "loss",
                           "absence", "buried", "grave"],
        "time and memory": ["time", "memory", "remember", "past",
                            "childhood", "forget"],
        "freedom": ["freedom", "free", "prison", "chain", "flee",
                    "escape", "locked"],
        "loneliness": ["loneliness", "alone", "empty", "silence",
                       "nobody", "solitude"],
        "fear": ["fear", "afraid", "terror", "trembl", "dread"],
        "hope": ["hope", "tomorrow", "light", "future", "dream"],
        "power and injustice": ["power", "injustice", "king", "war",
                                "violence", "oppress", "master"],
        "nature": ["sea", "river", "forest", "tree", "wind", "rain",
                   "mountain", "sky"],
        "identity": ["identity", "who i am", "mirror", "face",
                     "myself"],
        "mind and thought": ["thought", "mind", "consciousness",
                             "reason", "thinking", "reflection"],
    },
}

# Vehicles metafòrics freqüents: «X és un mar / una ombra / un mirall...»
_VEHICULOS = {
    "ca": ["mar", "foc", "llum", "ombra", "mirall", "laberint", "riu",
           "pedra", "ocell", "tempesta", "desert", "pont", "porta",
           "ferida", "cendra", "arrel", "estrella", "abisme", "camí",
           "presó", "jardí", "vent", "onada", "flama", "nit"],
    "es": ["mar", "fuego", "luz", "sombra", "espejo", "laberinto", "río",
           "piedra", "pájaro", "tormenta", "desierto", "puente", "puerta",
           "herida", "ceniza", "raíz", "estrella", "abismo", "camino",
           "prisión", "jardín", "viento", "ola", "llama", "noche"],
    "en": ["sea", "fire", "light", "shadow", "mirror", "labyrinth",
           "river", "stone", "bird", "storm", "desert", "bridge", "door",
           "wound", "ash", "root", "star", "abyss", "road", "prison",
           "garden", "wind", "wave", "flame", "night"],
}

# Subjectes inanimats + verbs humans = personificació candidata.
_INANIMADOS = {
    "ca": ["vent", "mar", "nit", "lluna", "casa", "ciutat", "silenci",
           "temps", "pluja", "riu", "arbre", "porta", "ombra", "mort",
           "memòria", "cel", "terra", "foc"],
    "es": ["viento", "mar", "noche", "luna", "casa", "ciudad", "silencio",
           "tiempo", "lluvia", "río", "árbol", "puerta", "sombra",
           "muerte", "memoria", "cielo", "tierra", "fuego"],
    "en": ["wind", "sea", "night", "moon", "house", "city", "silence",
           "time", "rain", "river", "tree", "door", "shadow", "death",
           "memory", "sky", "earth", "fire"],
}
_VERBOS_HUMANOS = {
    "ca": ["plor", "riu", "riure", "crid", "xiuxiuej", "dorm", "despert",
           "mir", "parl", "cant", "gemeg", "sospir", "esper", "abraç",
           "besa", "respir", "somri"],
    "es": ["llor", "ríe", "reír", "grit", "susurr", "duerme", "despiert",
           "mira", "habla", "canta", "gime", "suspir", "espera", "abraza",
           "besa", "respira", "sonrí"],
    "en": ["weep", "cries", "laugh", "shout", "whisper", "sleeps",
           "wakes", "watches", "speaks", "sings", "moans", "sighs",
           "waits", "embraces", "kisses", "breathes", "smiles"],
}

_HIPERBOLES = {
    "ca": ["mil vegades", "milers de vegades", "tot el món", "mai de la "
           "vida", "un milió de", "fins a l'infinit", "per sempre més",
           "no s'acaba mai"],
    "es": ["mil veces", "miles de veces", "todo el mundo", "nunca en la "
           "vida", "un millón de", "hasta el infinito", "para siempre",
           "no se acaba nunca"],
    "en": ["a thousand times", "thousands of times", "the whole world",
           "never in my life", "a million", "forever and ever",
           "never ends", "endless"],
}

_IRONIA = {
    "ca": ["quina sort", "és clar", "per descomptat", "genial", "fantàstic",
           "meravellós", "bravo"],
    "es": ["qué suerte", "claro", "por supuesto", "genial", "fantástico",
           "maravilloso", "bravo"],
    "en": ["how lucky", "of course", "brilliant", "fantastic",
           "wonderful", "great, just great"],
}
_NEGATIVO = {
    "ca": ["mort", "por", "dolor", "plora", "trist", "perdut", "ruïna",
           "desastre", "pitjor", "malament", "fracàs"],
    "es": ["muerte", "miedo", "dolor", "llora", "triste", "perdido",
           "ruina", "desastre", "peor", "mal", "fracaso"],
    "en": ["death", "fear", "pain", "cries", "sad", "lost", "ruin",
           "disaster", "worse", "wrong", "failure"],
}

_ANTITESIS = {
    "ca": [("llum", "foscor"), ("vida", "mort"), ("dia", "nit"),
           ("amor", "odi"), ("cel", "infern"), ("principi", "final")],
    "es": [("luz", "oscuridad"), ("vida", "muerte"), ("día", "noche"),
           ("amor", "odio"), ("cielo", "infierno"), ("principio", "fin")],
    "en": [("light", "darkness"), ("life", "death"), ("day", "night"),
           ("love", "hate"), ("heaven", "hell"), ("beginning", "end")],
}

_FUNCIONALES = {
    "ca": set("el la els les un una uns unes de del dels a al als en amb "
              "per que i o però com més molt ja no sí es se li hi ho "
              "aquest aquesta aquell aquella meu seva seu seu seu era "
              "eren va van ser està estan tenia havia quan on qui què "
              "també només encara sempre mai tot tota tots totes havia havien era eren estava estaven sigut".split()),
    "es": set("el la los las un una unos unas de del a al en con por para "
              "que y o pero como más muy ya no sí se le lo este esta ese "
              "esa era eran fue fueron está están tenía había cuando "
              "donde quien qué también solo todavía siempre nunca todo "
              "toda todos todas su sus mi mis había habían estaba estaban sido".split()),
    "en": set("the a an of to in on at with for that and or but as more "
              "very already not yes it its this that these those was were "
              "is are had has when where who what also only still always "
              "never all his her their my your he she they we you i like would could there here been being".split()),
}

_PRONOMBRES_1 = {
    "ca": {"jo", "em", "me", "meu", "meva", "nosaltres", "ens"},
    "es": {"yo", "me", "mí", "mi", "mis", "nosotros", "nosotras", "nos"},
    "en": {"i", "me", "my", "mine", "we", "us", "our"},
}
_PRONOMBRES_3 = {
    "ca": {"ell", "ella", "ells", "elles", "seu", "seva"},
    "es": {"él", "ella", "ellos", "ellas", "su", "sus"},
    "en": {"he", "she", "they", "him", "them", "his", "hers"},
}
_INTERIORIDAD = {  # accés a la ment d'altri: possible omnisciència
    "ca": ["sabia que", "pensava que", "sentia que", "en el fons",
           "sense que ho sabés"],
    "es": ["sabía que", "pensaba que", "sentía que", "en el fondo",
           "sin que lo supiera"],
    "en": ["knew that", "thought that", "felt that", "deep down",
           "without knowing"],
}

_LUGARES = {
    "ca": ["casa", "carrer", "ciutat", "poble", "habitació", "cuina",
           "jardí", "mar", "muntanya", "bosc", "escola", "hospital",
           "estació", "plaça", "riu", "platja", "camp", "oficina"],
    "es": ["casa", "calle", "ciudad", "pueblo", "habitación", "cocina",
           "jardín", "mar", "montaña", "bosque", "escuela", "hospital",
           "estación", "plaza", "río", "playa", "campo", "oficina"],
    "en": ["house", "street", "city", "village", "room", "kitchen",
           "garden", "sea", "mountain", "forest", "school", "hospital",
           "station", "square", "river", "beach", "field", "office"],
}
_TIEMPO_RE = [
    r"\b(?:fa|hace)\s+\w+\s+(?:anys|años|mesos|meses|dies|días)\b",
    r"\b\w+\s+(?:years?|months?|days?)\s+ago\b",
    r"\b(?:el|en|de)\s+(?:1[0-9]{3}|20[0-9]{2})\b",
    r"\b(?:1[0-9]{3}|20[0-9]{2})\b",
    r"\b(?:aquella nit|aquella noche|that night|al matí|por la mañana|"
    r"in the morning|a la tarda|por la tarde|in the afternoon|"
    r"l'endemà|al día siguiente|the next day|ahir|ayer|yesterday|"
    r"demà|mañana|tomorrow|quan era petit|cuando era niño|"
    r"when (?:he|she|i) was (?:a child|young))\b",
]

_FORMAL = {
    "ca": ["vostè", "senyor", "senyora", "permeti", "si us plau"],
    "es": ["usted", "señor", "señora", "permítame", "por favor"],
    "en": ["sir", "madam", "please allow", "mr.", "mrs."],
}
_COLOQUIAL = {
    "ca": ["ostres", "vaja", "eh", "buf", "carai", "home", "mira tu"],
    "es": ["ostras", "vaya", "eh", "uf", "caramba", "hombre", "mira tú",
           "joder"],
    "en": ["wow", "hey", "well", "gosh", "damn", "you know"],
}


# ------------------------------------------------------------ detecció
def _palabra_coincide(palabra_norm, raiz_norm):
    # Arrels curtes (mar, sol, cor, por): paraula sencera o plural,
    # mai prefix («Marta» no és «mar», «sobre» no és «sol»).
    if len(raiz_norm) <= 3:
        return palabra_norm in (raiz_norm, raiz_norm + "s",
                                raiz_norm + "es")
    return palabra_norm.startswith(raiz_norm)


def _contiene_raiz(fragmento_norm, raiz):
    raiz = _norm(raiz)
    if " " in raiz or "'" in raiz:
        return raiz in fragmento_norm
    return any(_palabra_coincide(p, raiz)
               for p in _PALABRA.findall(fragmento_norm))


def _buscar_raices(texto, frases, raices, maximo=3):
    """Frases que contenen alguna arrel; evidència = la frase exacta.
    L'arrel ha de començar una paraula: «mar» no compta dins «Marta»."""
    palabras_norm = [_norm(p[0]) for p in _palabras(texto)]
    total = 0
    for raiz in raices:
        rn = _norm(raiz)
        if " " in rn or "'" in rn:
            total += _norm(texto).count(rn)
        else:
            total += sum(1 for p in palabras_norm
                         if _palabra_coincide(p, rn))
    hits = []
    for ini, fin, frag in frases:
        if any(_contiene_raiz(_norm(frag), r) for r in raices):
            hits.append(_evidencia(texto, ini, fin))
            if len(hits) >= maximo:
                break
    return total, hits


def _temas(texto, frases, idioma):
    puntuados = []
    for tema, raices in _TEMAS[idioma].items():
        total, evs = _buscar_raices(texto, frases, raices)
        if total:
            puntuados.append({"tema": tema, "menciones": total,
                              "evidencias": evs})
    puntuados.sort(key=lambda t: -t["menciones"])
    return puntuados


_NOMBRE = re.compile(
    r"(?<![\wÀ-ÿ])([A-ZÀ-ÖØ-Þ][a-zà-öø-ÿ']{1,}"
    r"(?:\s+[A-ZÀ-ÖØ-Þ][a-zà-öø-ÿ']+)?)(?![\wÀ-ÿ])")
_NO_NOMBRES = set(_norm(x) for x in (
    "Capítulo Capítol Chapter Parte Part Prólogo Pròleg Prologue Epílogo "
    "Illustration Ilustración Il·lustració Contents Índice Índex Index "
    "Epíleg Epilogue Pero Però But Cuando Quan When Entonces Llavors "
    "Then Después Després After Antes Abans Before Aquí Here Allí Allà "
    "There Esto Això This Eso Allò That Una Uno One The Monday Tuesday "
    "Wednesday Thursday Friday Saturday Sunday Dilluns Dimarts Dimecres "
    "Dijous Divendres Dissabte Diumenge Lunes Martes Miércoles Jueves "
    "Viernes Sábado Domingo January February March April May June July "
    "August September October November December Gener Febrer Març Abril "
    "Maig Juny Juliol Agost Setembre Octubre Novembre Desembre Enero "
    "Marzo Mayo Junio Julio Agosto Septiembre Noviembre Diciembre "
    # Pronoms/interrogatius/preposicions en majúscula a principi de
    # frase o de vers (corpus 23/12: Què, Més, Per, Ella, Ell, Qué).
    "Què Que Qué Quién Qui Cómo Com Cuál Quin Quina Cuánto Quant "
    "Ella Ell Él Ellos Ellas Ells Elles Ello Este Esta Esto Estos "
    "Estas Aquest Aquesta Aquell Aquella Ese Esa Eso Més Más Menos "
    "Menys Per Por Para Con Amb Sense Sin Sobre Entre Desde Hasta "
    "Fins Tot Tota Tots Todas Todo Toda Todos Muy Molt Bien Bé Mal "
    "Así Així Pues Doncs Bueno Vaja Ostres Hombre Home Mujer Dona "
    "Padre Madre Pare Mare Señor Señora Senyor Senyora Don Doña "
    "Donya Rey Rei Reina Príncipe Príncep Conde Comte Dios Déu "
    "Santo Santa Sant Cada Otro Otra Altre Altra Mismo Misma "
    "Mateix Mateixa Siempre Sempre Nunca Mai También També "
    "Tampoco Tampoc Ahora Ara Luego Después Després Antes Abans "
    "Allí Allá Allà Aquí Acá Donde On Cuando Quan").split())


def _personajes(texto, frases):
    """Noms propis recurrents; un nom només a principi de frase no compta
    com a prova (podria ser qualsevol paraula)."""
    inicios_frase = {ini for ini, _f, _t in frases}
    conteo, pruebas, no_inicial = Counter(), {}, Counter()
    # Paraula comuna: si surt sovint en minúscula («ella», «per»,
    # «què»), la majúscula és principi de frase/vers, no un nom.
    minusculas = Counter(_norm(p[0]) for p in _palabras(texto)
                         if p[0].islower())
    for m in _NOMBRE.finditer(texto):
        nombre = m.group(1).strip()
        if _norm(nombre) in _NO_NOMBRES or len(nombre) < 3:
            continue
        conteo[nombre] += 1
        if m.start() not in inicios_frase:
            no_inicial[nombre] += 1
            pruebas.setdefault(nombre, _evidencia(texto, m.start(), m.end()))
    personajes = []
    for nombre, n in conteo.most_common(12):
        primera = _norm(nombre.split()[0])
        if minusculas.get(primera, 0) >= max(3, n):
            continue
        if n >= 2 and no_inicial[nombre] >= 1:
            personajes.append({
                "nombre": nombre, "menciones": n,
                "evidencias": [pruebas[nombre]]})
    return personajes


def _recursos(texto, frases, idioma):
    """Recursos retòrics amb patrons conservadors. Cada troballa porta
    evidència exacta; metàfora/ironia/símbol neixen com a candidats."""
    recursos = []

    def add(tipo, ini, fin, estado="evidencia", nota=""):
        recursos.append({"tipo": tipo, "estado": estado, "nota": nota,
                         "evidencias": [_evidencia(texto, ini, fin)]})

    # Comparacions: com/como/like + sintagma; semblava/parecía/seemed;
    # tan...com / tan...como / as...as.
    patrones_comp = {
        "ca": [r"\bcom\s+(?:un|una|el|la|els|les|si)\b[^,.;:!?]{2,60}",
               r"\bcom\s+(?!qui\b|s')\w+\s+(?:de|del|d')\b[^,.;:!?]{2,50}",
               r"\bsembl\w+\s+(?:un|una|com)\b[^,.;:!?]{2,60}",
               r"\btan\s+\w+\s+com\b[^,.;:!?]{2,50}"],
        "es": [r"\bcomo\s+(?:un|una|el|la|los|las|si)\b[^,.;:!?]{2,60}",
               r"\bcomo\s+(?!quien\b|se\b)\w+\s+(?:de|del)\b[^,.;:!?]{2,50}",
               r"\bparec\w+\s+(?:un|una|como)\b[^,.;:!?]{2,60}",
               r"\btan\s+\w+\s+como\b[^,.;:!?]{2,50}"],
        "en": [r"\blike\s+(?:a|an|the)\b[^,.;:!?]{2,60}",
               r"\bseemed\s+(?:like|as)\b[^,.;:!?]{2,60}",
               r"\bas\s+\w+\s+as\b[^,.;:!?]{2,50}"],
    }[idioma]
    for patron in patrones_comp:
        for m in re.finditer(patron, texto, re.I):
            add("comparacion", m.start(), m.end())

    # Metàfores candidates: còpula + vehicle metafòric («és un mar»).
    veh = "|".join(re.escape(v) for v in _VEHICULOS[idioma])
    copula = {"ca": r"(?:és|era|serà|fou|són|eren)\s+(?:un|una|el|la)",
              "es": r"(?:es|era|será|fue|son|eran)\s+(?:un|una|el|la)",
              "en": r"(?:is|was|were|became)\s+(?:a|an|the)"}[idioma]
    for m in re.finditer(copula + r"\s+(?:\w+\s+)?(?:" + veh + r")\b[^,.;:!?]{0,40}",
                         texto, re.I):
        add("metafora", m.start(), m.end(), estado="candidato")

    # Personificacions: subjecte inanimat + verb humà a la mateixa frase.
    for ini, fin, frag in frases:
        palabras_f = [_norm(p) for p in _PALABRA.findall(frag)]
        for j, palabra in enumerate(palabras_f):
            if palabra in _INANIMADOS[idioma]:
                siguientes = palabras_f[j + 1:j + 5]
                verbo = next((v for v in _VERBOS_HUMANOS[idioma]
                              if any(p.startswith(_norm(v))
                                     for p in siguientes)), None)
                if verbo:
                    add("personificacion", ini, fin, estado="candidato",
                        nota="%s + %s" % (palabra, verbo))
                    break

    # Hipèrboles: fórmules d'exageració conegudes.
    for formula in _HIPERBOLES[idioma]:
        for m in re.finditer(re.escape(formula), texto, re.I):
            add("hiperbole", m.start(), m.end())

    # Ironia candidata: marcador positiu + context negatiu a la frase.
    for ini, fin, frag in frases:
        fn = _norm(frag)
        if (any(_norm(m) in fn for m in _IRONIA[idioma])
                and any(_norm(n) in fn for n in _NEGATIVO[idioma])):
            add("ironia", ini, fin, estado="candidato")

    # Antítesi: parell d'oposats a la mateixa frase.
    for ini, fin, frag in frases:
        fn = _norm(frag)
        for a, b in _ANTITESIS[idioma]:
            if re.search(r"\b" + _norm(a), fn) and re.search(
                    r"\b" + _norm(b), fn):
                add("antitesis", ini, fin, nota="%s / %s" % (a, b))
                break

    # Preguntes (possibles retòriques) i exclamacions.
    for ini, fin, frag in frases:
        if "?" in frag:
            add("pregunta", ini, fin, estado="candidato")
        if "!" in frag or "¡" in frag:
            add("exclamacion", ini, fin)

    # Al·literació: tres paraules seguides amb la mateixa inicial.
    pals = _palabras(texto)
    i = 0
    while i + 2 < len(pals):
        trio = pals[i:i + 3]
        iniciales = [_norm(p[0])[:1] for p in trio]
        if (iniciales[0] == iniciales[1] == iniciales[2]
                and iniciales[0] not in "aeiou"
                and all(len(p[0]) > 2 for p in trio)):
            add("aliteracion", trio[0][1], trio[2][2])
            i += 3
        else:
            i += 1

    # Repeticions reals comptades: paraules de contingut i anàfores.
    funcionales = _FUNCIONALES[idioma]
    nombres = {_norm(p["nombre"].split()[0])
               for p in _personajes(texto, frases)}
    conteo = Counter(_norm(p[0]) for p in pals
                     if _norm(p[0]) not in funcionales
                     and _norm(p[0]) not in nombres and len(p[0]) > 3)
    umbral = 3 if len(pals) < 600 else 5
    for palabra, n in conteo.most_common(4):
        if n >= umbral:
            m = next(p for p in pals if _norm(p[0]) == palabra)
            recursos.append({
                "tipo": "repeticion", "estado": "evidencia",
                "nota": "%s ×%d" % (palabra, n),
                "evidencias": [_evidencia(texto, m[1], m[2])]})
    inicios = Counter()
    for _ini, _fin, frag in frases:
        palabras_frase = _PALABRA.findall(frag)
        if len(palabras_frase) >= 3:
            inicios[_norm(" ".join(palabras_frase[:2]))] += 1
    for arranque, n in inicios.most_common(3):
        if n >= 3:
            ini, fin, _f = next(
                f for f in frases
                if _norm(" ".join(_PALABRA.findall(f[2])[:2])) == arranque)
            recursos.append({
                "tipo": "anafora", "estado": "evidencia",
                "nota": "«%s…» ×%d" % (arranque, n),
                "evidencias": [_evidencia(texto, ini, fin)]})

    # Símbols candidats: objecte concret recurrent en paràgrafs diferents.
    parrafos = _parrafos(texto)
    for vehiculo in _VEHICULOS[idioma]:
        patron = re.compile(r"\b" + re.escape(vehiculo) + r"\b", re.I)
        apariciones = [m for m in patron.finditer(texto)]
        if len(apariciones) >= 3:
            en_parrafos = {next((j for j, p in enumerate(parrafos)
                                 if p["inicio"] <= m.start() < p["fin"]),
                                -1) for m in apariciones}
            if len(en_parrafos - {-1}) >= 2:
                m = apariciones[0]
                recursos.append({
                    "tipo": "simbolo", "estado": "candidato",
                    "nota": "%s ×%d" % (vehiculo, len(apariciones)),
                    "evidencias": [_evidencia(texto, m.start(), m.end())]})

    # Deduplica per (tipus, inici) i ordena per posició.
    vistos, unicos = set(), []
    for r in sorted(recursos,
                    key=lambda r: r["evidencias"][0]["inicio"]):
        clave = (r["tipo"], r["evidencias"][0]["inicio"])
        if clave not in vistos:
            vistos.add(clave)
            unicos.append(r)
    return unicos


def _espacio_tiempo(texto, frases, idioma):
    lugares = []
    for lugar in _LUGARES[idioma]:
        patron = re.compile(r"\b" + re.escape(lugar) + r"\b", re.I)
        apariciones = list(patron.finditer(texto))
        if apariciones:
            m = apariciones[0]
            lugares.append({"nombre": lugar,
                            "menciones": len(apariciones),
                            "evidencias": [_evidencia(
                                texto, m.start(), m.end())]})
    lugares.sort(key=lambda l: -l["menciones"])
    marcas = []
    for patron in _TIEMPO_RE:
        for m in re.finditer(patron, texto, re.I):
            marcas.append({"marca": m.group(0),
                           "evidencias": [_evidencia(
                               texto, m.start(), m.end())]})
    marcas.sort(key=lambda m: m["evidencias"][0]["inicio"])
    return lugares[:8], marcas[:10]


def _narrador(texto, idioma):
    # Sense diàleg: el «jo» dels personatges que parlen no és el
    # narrador (Oller/Guimerà sortien primera persona, corpus 23/12).
    sin_dialogo = re.sub(r"«[^»]*»", " ", texto)
    sin_dialogo = re.sub(r"“[^”]*”", " ", sin_dialogo)
    sin_dialogo = re.sub(r'"[^"\n]*"', " ", sin_dialogo)
    lineas = []
    for linea in sin_dialogo.splitlines():
        desnuda = linea.lstrip()
        if desnuda.startswith(("—", "–", "- ", "--")):
            continue
        if len(desnuda) <= 100 and re.match(
                r"^[A-ZÀ-Þ][\wÀ-ÿ']+(?:\s+(?:de|del|la|el)\s+"
                r"[A-ZÀ-Þ][\wÀ-ÿ']+|\s+[dl]['’][A-ZÀ-Þ][\wÀ-ÿ']+"
                r"|\s+[A-ZÀ-Þ][\wÀ-ÿ']+){0,2}"
                r"(?:\s*,\s*_[^_]{1,40}_)?\s*:\s+\S", desnuda):
            continue
        lineas.append(linea)
    pals = [_norm(p[0]) for p in _palabras("\n".join(lineas))]
    conteo = Counter(pals)
    p1 = sum(conteo[p] for p in _PRONOMBRES_1[idioma])
    p3 = sum(conteo[p] for p in _PRONOMBRES_3[idioma])
    dialogo = len(re.findall(r"[—«\"“]", texto))
    interior = []
    for marca in _INTERIORIDAD[idioma]:
        m = re.search(re.escape(marca), texto, re.I)
        if m:
            interior.append(_evidencia(texto, m.start(), m.end()))
    # Teatre: els personatges parlen, no hi ha narrador (Guimerà i
    # Earnest sortien primera persona pels diàlegs, corpus 23/12).
    _tot = [l.strip() for l in texto.splitlines() if l.strip()]
    _parlants = sum(1 for l in _tot if len(l) <= 100 and (
        re.match(r"^[A-ZÀ-Þ][\wÀ-ÿ']+(?:\s+(?:de|del|la|el)\s+"
                 r"[A-ZÀ-Þ][\wÀ-ÿ']+|\s+[dl]['’][A-ZÀ-Þ][\wÀ-ÿ']+"
                 r"|\s+[A-ZÀ-Þ][\wÀ-ÿ']+){0,2}"
                 r"(?:\s*,\s*_[^_]{1,40}_)?\s*:\s+\S", l)
        or re.fullmatch(r"[A-ZÀ-Þ][A-ZÀ-Þ']{2,}"
                        r"(?:\s+[A-ZÀ-Þ][A-ZÀ-Þ']+){0,2}\.?", l)))
    if _parlants >= 20 and _tot and _parlants / len(_tot) >= 0.15:
        persona = "no_determinada"
    elif p1 >= 3 and p1 > p3:
        persona = "primera"
    elif p3 >= 3:
        persona = "tercera"
    elif p1 >= 1:
        persona = "primera_debil"
    else:
        persona = "no_determinada"
    return {"persona": persona, "pronombres_primera": p1,
            "pronombres_tercera": p3, "marcas_dialogo": dialogo,
            "acceso_interioridad": interior}


# ------------------------------------------------------------ redacció
_T = {
    "ca": {
        "titulo": "Comentari de text",
        "tema": "1. Tema i subtemes",
        "intencion": "2. Intenció de l'autor",
        "estructura": "3. Estructura",
        "narrador": "4. Narrador i veu",
        "personajes": "5. Personatges",
        "espacio_tiempo": "6. Espai i temps",
        "estilo": "7. Estil i recursos",
        "tono": "8. To i registre",
        "contexto": "9. Context",
        "interpretacion": "10. Interpretació i conclusió",
        "tema_principal": "El tema central del text és {tema}: el camp "
            "semàntic hi apareix {n} vegades i travessa el fragment, "
            "com es veu a «{cita}».",
        "subtemas": "Al voltant d'aquest nucli giren subtemes que el "
            "matisen: {lista}. No són decorats: cadascun afegeix una "
            "capa al tema principal i ajuda a entendre'n l'abast.",
        "sin_tema": "No s'ha trobat un camp semàntic dominant prou clar "
            "per afirmar un tema central amb evidència; caldria llegir "
            "el text sencer abans de pronunciar-se.",
        "intencion_txt": "Interpretació: l'autor vol dir que {tema} no "
            "és una idea abstracta sinó una experiència que es viu des "
            "de dins. Ho fa per això: obre amb «{obertura}», que situa "
            "el lector en el conflicte, i per això: tanca amb "
            "«{tancament}», on el tema retorna transformat. Entre "
            "l'obertura i el tancament, les imatges recurrents fan la "
            "feina que un assaig faria amb arguments.",
        "estructura_txt": "El text s'organitza en {parrafos} paràgrafs "
            "({palabras} paraules). L'obertura («{obertura}») presenta "
            "la situació; el desenvolupament fa avançar el conflicte "
            "amb {dialogo} marques de diàleg i frases d'una mitjana de "
            "{media} paraules; el tancament («{tancament}») reprèn "
            "l'inici i el resignifica, de manera que l'estructura no "
            "és lineal sinó de retorn.",
        "narrador_primera": "Narra una veu en primera persona "
            "({p1} marques de jo/nosaltres): el lector rep els fets "
            "filtrats per la subjectivitat de qui els viu, i això "
            "converteix el relat en confessió tant com en història.",
        "narrador_tercera": "Narra una veu en tercera persona "
            "({p3} marques d'ell/ella): la distància permet mirar els "
            "personatges des de fora, tot i que l'accés als seus "
            "pensaments pot acostar-la a l'omnisciència.",
        "narrador_nd": "La persona narrativa no es pot determinar amb "
            "seguretat només amb aquest fragment: no hi ha prou "
            "marques pronominals clares.",
        "interioridad": "Hi ha accés a la interioritat («{cita}»), "
            "senyal d'un narrador que sap més del que veu.",
        "personajes_txt": "Els personatges amb presència mesurable són "
            "{lista}. Les mencions comptades indiquen qui sosté "
            "l'acció; els que apareixen poc però en moments clau "
            "solen funcionar com a catalitzadors.",
        "sin_personajes": "No s'han trobat noms propis recurrents: o bé "
            "el text treballa amb veus sense nom, o bé el fragment és "
            "massa curt per identificar personatges amb evidència.",
        "espacio_txt": "L'espai es construeix amb {lugares}.",
        "tiempo_txt": "El temps es marca amb expressions com {marcas}, "
            "que situen l'acció i creen la sensació de durada o de "
            "retorn al passat.",
        "sin_espacio_tiempo": "Ni l'espai ni el temps queden fixats amb "
            "marques explícites en aquest fragment; aquesta "
            "indeterminació també és una decisió d'estil.",
        "estilo_intro": "Pel que fa a l'estil, el text treballa amb "
            "imatges concretes més que amb idees abstractes.",
        "recurso": "Hi ha {tipo}: «{cita}»{nota}.",
        "candidato": " (candidat, a confirmar en una lectura atenta)",
        "sin_recursos": "No s'han detectat recursos retòrics amb els "
            "patrons conservadors d'aquest motor; això no vol dir que "
            "no n'hi hagi, sinó que no s'afirma res sense evidència.",
        "tono_txt": "El to és {tono} i el registre, {registro}: ho "
            "indiquen el lèxic dominant, la llargada de les frases "
            "(mitjana de {media} paraules) i l'ús de la puntuació "
            "expressiva ({excl} exclamacions, {preg} preguntes).",
        "contexto_si": "El text dona pistes de context explícites: "
            "{pistas}. Només d'aquí es pot parlar d'època o d'ambient; "
            "la resta seria especulació.",
        "contexto_no": "El context (època, autor, moviment) no és "
            "determinable des d'aquest fragment: el text no dona "
            "dates, llocs històrics ni referències que ho permetin, "
            "i inventar-lo seria fer trampa a l'examen.",
        "interpretacion_txt": "Interpretació desenvolupada: llegit en "
            "conjunt, el text fa servir {tema} per parlar d'una "
            "experiència reconeixible més enllà del cas concret. "
            "L'obertura planteja una mancança o una tensió, el "
            "desenvolupament la fa créixer amb imatges que retornen "
            "i el tancament no la resol del tot: la deixa oberta, i "
            "en aquesta obertura hi ha el sentit. El lector no surt "
            "amb una lliçó tancada sinó amb una pregunta millor "
            "formulada que la inicial.",
        "conclusion_txt": "En conclusió, és un text que diu més del "
            "que sembla: sota una superfície {registro} hi treballa "
            "una estructura de retorn, una veu que filtra el món i "
            "un sistema d'imatges al servei de {tema}. Qui el "
            "llegeixi només per la trama en perdrà la meitat; qui "
            "hi busqui com està fet, hi trobarà la intenció.",
        "tipos": {"comparacion": "una comparació", "metafora": "una "
                  "metàfora", "personificacion": "una personificació",
                  "hiperbole": "una hipèrbole", "ironia": "una ironia",
                  "antitesis": "una antítesi", "pregunta": "una "
                  "pregunta (possible retòrica)", "exclamacion": "una "
                  "exclamació", "aliteracion": "una al·literació",
                  "repeticion": "una repetició", "anafora": "una "
                  "anàfora", "simbolo": "un possible símbol"},
    },
    "es": {
        "titulo": "Comentario de texto",
        "tema": "1. Tema y subtemas",
        "intencion": "2. Intención del autor",
        "estructura": "3. Estructura",
        "narrador": "4. Narrador y voz",
        "personajes": "5. Personajes",
        "espacio_tiempo": "6. Espacio y tiempo",
        "estilo": "7. Estilo y recursos",
        "tono": "8. Tono y registro",
        "contexto": "9. Contexto",
        "interpretacion": "10. Interpretación y conclusión",
        "tema_principal": "El tema central del texto es {tema}: el campo "
            "semántico aparece {n} veces y atraviesa el fragmento, "
            "como se ve en «{cita}».",
        "subtemas": "Alrededor de ese núcleo giran subtemas que lo "
            "matizan: {lista}. No son adornos: cada uno añade una capa "
            "al tema principal y ayuda a entender su alcance.",
        "sin_tema": "No se ha encontrado un campo semántico dominante "
            "suficientemente claro para afirmar un tema central con "
            "evidencia; habría que leer el texto entero antes de "
            "pronunciarse.",
        "intencion_txt": "Interpretación: el autor quiere decir que "
            "{tema} no es una idea abstracta sino una experiencia que "
            "se vive desde dentro. Lo hace por esto: abre con "
            "«{obertura}», que sitúa al lector en el conflicto, y por "
            "esto: cierra con «{tancament}», donde el tema regresa "
            "transformado. Entre la apertura y el cierre, las imágenes "
            "recurrentes hacen el trabajo que un ensayo haría con "
            "argumentos.",
        "estructura_txt": "El texto se organiza en {parrafos} párrafos "
            "({palabras} palabras). La apertura («{obertura}») "
            "presenta la situación; el desarrollo hace avanzar el "
            "conflicto con {dialogo} marcas de diálogo y frases de una "
            "media de {media} palabras; el cierre («{tancament}») "
            "retoma el inicio y lo resignifica, de modo que la "
            "estructura no es lineal sino de retorno.",
        "narrador_primera": "Narra una voz en primera persona "
            "({p1} marcas de yo/nosotros): el lector recibe los hechos "
            "filtrados por la subjetividad de quien los vive, y eso "
            "convierte el relato en confesión tanto como en historia.",
        "narrador_tercera": "Narra una voz en tercera persona "
            "({p3} marcas de él/ella): la distancia permite mirar a "
            "los personajes desde fuera, aunque el acceso a sus "
            "pensamientos puede acercarla a la omnisciencia.",
        "narrador_nd": "La persona narrativa no puede determinarse con "
            "seguridad solo con este fragmento: no hay suficientes "
            "marcas pronominales claras.",
        "interioridad": "Hay acceso a la interioridad («{cita}»), señal "
            "de un narrador que sabe más de lo que ve.",
        "personajes_txt": "Los personajes con presencia medible son "
            "{lista}. Las menciones contadas indican quién sostiene la "
            "acción; los que aparecen poco pero en momentos clave "
            "suelen funcionar como catalizadores.",
        "sin_personajes": "No se han encontrado nombres propios "
            "recurrentes: o el texto trabaja con voces sin nombre, o "
            "el fragmento es demasiado corto para identificar "
            "personajes con evidencia.",
        "espacio_txt": "El espacio se construye con {lugares}.",
        "tiempo_txt": "El tiempo se marca con expresiones como "
            "{marcas}, que sitúan la acción y crean la sensación de "
            "duración o de retorno al pasado.",
        "sin_espacio_tiempo": "Ni el espacio ni el tiempo quedan "
            "fijados con marcas explícitas en este fragmento; esa "
            "indeterminación también es una decisión de estilo.",
        "estilo_intro": "En cuanto al estilo, el texto trabaja con "
            "imágenes concretas más que con ideas abstractas.",
        "recurso": "Hay {tipo}: «{cita}»{nota}.",
        "candidato": " (candidato, a confirmar en una lectura atenta)",
        "sin_recursos": "No se han detectado recursos retóricos con "
            "los patrones conservadores de este motor; eso no quiere "
            "decir que no los haya, sino que no se afirma nada sin "
            "evidencia.",
        "tono_txt": "El tono es {tono} y el registro, {registro}: lo "
            "indican el léxico dominante, la longitud de las frases "
            "(media de {media} palabras) y el uso de la puntuación "
            "expresiva ({excl} exclamaciones, {preg} preguntas).",
        "contexto_si": "El texto da pistas de contexto explícitas: "
            "{pistas}. Solo desde ahí se puede hablar de época o de "
            "ambiente; el resto sería especulación.",
        "contexto_no": "El contexto (época, autor, movimiento) no es "
            "determinable desde este fragmento: el texto no da fechas, "
            "lugares históricos ni referencias que lo permitan, e "
            "inventarlo sería hacer trampa en el examen.",
        "interpretacion_txt": "Interpretación desarrollada: leído en "
            "conjunto, el texto usa {tema} para hablar de una "
            "experiencia reconocible más allá del caso concreto. La "
            "apertura plantea una carencia o una tensión, el desarrollo "
            "la hace crecer con imágenes que regresan y el cierre no "
            "la resuelve del todo: la deja abierta, y en esa apertura "
            "está el sentido. El lector no sale con una lección cerrada "
            "sino con una pregunta mejor formulada que la inicial.",
        "conclusion_txt": "En conclusión, es un texto que dice más de "
            "lo que parece: bajo una superficie {registro} trabaja una "
            "estructura de retorno, una voz que filtra el mundo y un "
            "sistema de imágenes al servicio de {tema}. Quien lo lea "
            "solo por la trama perderá la mitad; quien busque cómo "
            "está hecho encontrará la intención.",
        "tipos": {"comparacion": "una comparación", "metafora": "una "
                  "metáfora", "personificacion": "una personificación",
                  "hiperbole": "una hipérbole", "ironia": "una ironía",
                  "antitesis": "una antítesis", "pregunta": "una "
                  "pregunta (posible retórica)", "exclamacion": "una "
                  "exclamación", "aliteracion": "una aliteración",
                  "repeticion": "una repetición", "anafora": "una "
                  "anáfora", "simbolo": "un posible símbolo"},
    },
    "en": {
        "titulo": "Text commentary",
        "tema": "1. Theme and subthemes",
        "intencion": "2. The author's intention",
        "estructura": "3. Structure",
        "narrador": "4. Narrator and voice",
        "personajes": "5. Characters",
        "espacio_tiempo": "6. Space and time",
        "estilo": "7. Style and devices",
        "tono": "8. Tone and register",
        "contexto": "9. Context",
        "interpretacion": "10. Interpretation and conclusion",
        "tema_principal": "The central theme of the text is {tema}: the "
            "semantic field appears {n} times and runs through the "
            "passage, as can be seen in “{cita}”.",
        "subtemas": "Around that core turn subthemes that qualify it: "
            "{lista}. They are not decoration: each one adds a layer "
            "to the main theme and helps to grasp its scope.",
        "sin_tema": "No dominant semantic field clear enough has been "
            "found to state a central theme with evidence; the whole "
            "text would need to be read before pronouncing on it.",
        "intencion_txt": "Interpretation: the author means that {tema} "
            "is not an abstract idea but an experience lived from "
            "inside. He or she does it for this reason: the text opens "
            "with “{obertura}”, which places the reader inside the "
            "conflict, and for this reason: it closes with "
            "“{tancament}”, where the theme returns transformed. "
            "Between opening and close, the recurring images do the "
            "work an essay would do with arguments.",
        "estructura_txt": "The text is organised in {parrafos} "
            "paragraphs ({palabras} words). The opening (“{obertura}”) "
            "presents the situation; the development moves the "
            "conflict forward with {dialogo} dialogue marks and "
            "sentences averaging {media} words; the close "
            "(“{tancament}”) takes up the beginning and gives it new "
            "meaning, so the structure is not linear but one of "
            "return.",
        "narrador_primera": "A first-person voice narrates ({p1} "
            "I/we marks): the reader receives the facts filtered "
            "through the subjectivity of the one who lives them, which "
            "turns the tale into confession as much as story.",
        "narrador_tercera": "A third-person voice narrates ({p3} "
            "he/she marks): the distance lets us watch the characters "
            "from outside, although access to their thoughts may bring "
            "it close to omniscience.",
        "narrador_nd": "The narrative person cannot be determined with "
            "confidence from this fragment alone: there are not enough "
            "clear pronominal marks.",
        "interioridad": "There is access to inner life (“{cita}”), the "
            "sign of a narrator who knows more than he sees.",
        "personajes_txt": "The characters with a measurable presence "
            "are {lista}. The counted mentions show who carries the "
            "action; those who appear rarely but at key moments "
            "usually work as catalysts.",
        "sin_personajes": "No recurring proper names have been found: "
            "either the text works with unnamed voices, or the "
            "fragment is too short to identify characters with "
            "evidence.",
        "espacio_txt": "Space is built with {lugares}.",
        "tiempo_txt": "Time is marked with expressions such as "
            "{marcas}, which situate the action and create the feeling "
            "of duration or of a return to the past.",
        "sin_espacio_tiempo": "Neither space nor time is fixed with "
            "explicit marks in this fragment; that indeterminacy is "
            "also a stylistic choice.",
        "estilo_intro": "As for style, the text works with concrete "
            "images rather than abstract ideas.",
        "recurso": "There is {tipo}: “{cita}”{nota}.",
        "candidato": " (candidate, to be confirmed on a close reading)",
        "sin_recursos": "No rhetorical devices have been detected with "
            "this engine's conservative patterns; that does not mean "
            "there are none, only that nothing is claimed without "
            "evidence.",
        "tono_txt": "The tone is {tono} and the register {registro}: "
            "this is shown by the dominant vocabulary, the sentence "
            "length (an average of {media} words) and the use of "
            "expressive punctuation ({excl} exclamations, {preg} "
            "questions).",
        "contexto_si": "The text gives explicit context clues: "
            "{pistas}. Only from there can one speak of period or "
            "setting; the rest would be speculation.",
        "contexto_no": "The context (period, author, movement) cannot "
            "be determined from this fragment: the text gives no "
            "dates, historical places or references that would allow "
            "it, and inventing it would be cheating in the exam.",
        "interpretacion_txt": "Developed interpretation: read as a "
            "whole, the text uses {tema} to speak of a recognisable "
            "experience beyond the particular case. The opening poses "
            "a lack or a tension, the development makes it grow with "
            "returning images and the close does not fully resolve it: "
            "it leaves it open, and in that openness lies the meaning. "
            "The reader leaves not with a closed lesson but with a "
            "better-formulated question than the initial one.",
        "conclusion_txt": "In conclusion, it is a text that says more "
            "than it seems: beneath a {registro} surface there works a "
            "structure of return, a voice that filters the world and a "
            "system of images in the service of {tema}. Whoever reads "
            "it only for the plot will lose half of it; whoever looks "
            "at how it is made will find the intention.",
        "tipos": {"comparacion": "a comparison", "metafora": "a "
                  "metaphor", "personificacion": "a personification",
                  "hiperbole": "a hyperbole", "ironia": "an irony",
                  "antitesis": "an antithesis", "pregunta": "a "
                  "question (possibly rhetorical)", "exclamacion": "an "
                  "exclamation", "aliteracion": "an alliteration",
                  "repeticion": "a repetition", "anafora": "an "
                  "anaphora", "simbolo": "a possible symbol"},
    },
}

_TONO = {
    "ca": {"melancolico": "melancòlic", "luminoso": "lluminós",
           "tenso": "tens", "neutro": "contingut",
           "formal": "formal", "coloquial": "col·loquial",
           "literario": "literari, cuidat"},
    "es": {"melancolico": "melancólico", "luminoso": "luminoso",
           "tenso": "tenso", "neutro": "contenido",
           "formal": "formal", "coloquial": "coloquial",
           "literario": "literario, cuidado"},
    "en": {"melancolico": "melancholic", "luminoso": "luminous",
           "tenso": "tense", "neutro": "restrained",
           "formal": "formal", "coloquial": "colloquial",
           "literario": "literary, polished"},
}


def _tono_registro(texto, idioma, frases):
    norm = _norm(texto)
    negativos = sum(1 for n in _NEGATIVO[idioma]
                    if _contiene_raiz(norm, n))
    positivos = sum(1 for p in
                    {"ca": ["llum", "riu", "alegria", "esperança", "amor"],
                     "es": ["luz", "ríe", "alegría", "esperanza", "amor"],
                     "en": ["light", "laugh", "joy", "hope", "love"]}[idioma]
                    if _contiene_raiz(norm, p))
    excl = texto.count("!") + texto.count("¡")
    preg = texto.count("?")
    if negativos > positivos + 2:
        tono = "melancolico"
    elif positivos > negativos + 2:
        tono = "luminoso"
    elif excl + preg >= 4:
        tono = "tenso"
    else:
        tono = "neutro"
    palabras_norm = set(_PALABRA.findall(norm))
    formal = sum(1 for f in _FORMAL[idioma]
                 if _norm(f) in norm and (" " in f
                                          or _norm(f) in palabras_norm))
    coloquial = sum(1 for c in _COLOQUIAL[idioma]
                    if _norm(c) in norm and (" " in c
                                             or _norm(c) in palabras_norm))
    registro = ("formal" if formal > coloquial else
                "coloquial" if coloquial > formal else "literario")
    media = round(sum(len(_PALABRA.findall(f[2])) for f in frases)
                  / max(1, len(frases)), 1)
    return {"tono": tono, "registro": registro, "exclamaciones": excl,
            "preguntas": preg, "palabras_por_frase": media}


def _contexto(texto, idioma, personajes, marcas_tiempo):
    """Context només si el text el dona: anys explícits o referències
    històriques escrites. Mai època/autor inferits de l'estil."""
    pistas = []
    for m in re.finditer(r"\b(?:1[0-9]{3}|20[0-9]{2})\b", texto):
        pistas.append({"pista": m.group(0),
                       "evidencias": [_evidencia(texto, m.start(),
                                                 m.end())]})
    if pistas:
        return {"determinable": True, "pistas": pistas[:6]}
    return {"determinable": False, "pistas": []}


def analizar_texto(texto, idioma=None, extension=None):
    """Comentari de text complet. Retorna (resultat, error).

    ``extension``: 'breve' | 'estandar' | 'extensa' (per defecte segons
    la llargada del text). El resultat porta l'estructura de dades per
    seccions (cada afirmació amb tipus i evidències exactes) i
    ``comentario_redactado``: el text d'examen en paràgrafs, en
    l'idioma del text.
    """
    if not texto or len(texto.strip()) < MIN_CARACTERES:
        return None, "texto_demasiado_corto"
    if len(texto) > MAX_CARACTERES:
        return None, "texto_demasiado_largo"
    if idioma is None:
        idioma = idiomas.detectar(texto).get("principal")
    if idioma not in IDIOMAS_SOPORTADOS:
        return None, "idioma_no_soportado"
    t = _T[idioma]
    frases = _frases(texto)
    parrafos = _parrafos(texto)
    n_palabras = len(_palabras(texto))
    if extension not in ("breve", "estandar", "extensa"):
        extension = ("breve" if n_palabras < 250 else
                     "estandar" if n_palabras < 1200 else "extensa")
    max_recursos = {"breve": 6, "estandar": 12, "extensa": 20}[extension]

    temas = _temas(texto, frases, idioma)
    principal = temas[0] if temas else None
    subtemas = temas[1:4]
    personajes = _personajes(texto, frases)
    recursos = _recursos(texto, frases, idioma)
    lugares, marcas = _espacio_tiempo(texto, frases, idioma)
    narrador = _narrador(texto, idioma)
    tono = _tono_registro(texto, idioma, frases)
    contexto = _contexto(texto, idioma, personajes, marcas)
    obertura = frases[0][2] if frases else ""
    tancament = frases[-1][2] if frases else ""
    tema_nombre = principal["tema"] if principal else "—"

    # --- afirmacions per secció (dades) ---
    sec_tema = []
    if principal:
        sec_tema.append(_afirmacion(
            t["tema_principal"].format(
                tema=principal["tema"], n=principal["menciones"],
                cita=principal["evidencias"][0]["fragmento"]
                if principal["evidencias"] else ""),
            "evidencia", principal["evidencias"], 0.8))
        if subtemas:
            sec_tema.append(_afirmacion(
                t["subtemas"].format(lista=", ".join(
                    "%s (%d)" % (s["tema"], s["menciones"])
                    for s in subtemas)),
                "evidencia",
                [e for s in subtemas for e in s["evidencias"][:1]], 0.7))
    else:
        sec_tema.append(_afirmacion(t["sin_tema"], "no_encontrado"))

    sec_intencion = [_afirmacion(
        t["intencion_txt"].format(tema=tema_nombre, obertura=obertura,
                                  tancament=tancament),
        "interpretacion",
        [_evidencia(texto, frases[0][0], frases[0][1]),
         _evidencia(texto, frases[-1][0], frases[-1][1])] if frases
        else [], 0.6)] if principal else [
        _afirmacion(t["sin_tema"], "no_encontrado")]

    sec_estructura = [_afirmacion(
        t["estructura_txt"].format(
            parrafos=len(parrafos), palabras=n_palabras,
            obertura=obertura, dialogo=narrador["marcas_dialogo"],
            media=tono["palabras_por_frase"], tancament=tancament),
        "interpretacion",
        [_evidencia(texto, frases[0][0], frases[0][1]),
         _evidencia(texto, frases[-1][0], frases[-1][1])] if frases
        else [], 0.65)]

    clave_narrador = {"primera": "narrador_primera",
                      "primera_debil": "narrador_primera",
                      "tercera": "narrador_tercera"}.get(
                          narrador["persona"], "narrador_nd")
    sec_narrador = [_afirmacion(
        t[clave_narrador].format(p1=narrador["pronombres_primera"],
                                 p3=narrador["pronombres_tercera"]),
        "evidencia" if clave_narrador != "narrador_nd"
        else "no_encontrado", [], 0.75)]
    if narrador["acceso_interioridad"]:
        sec_narrador.append(_afirmacion(
            t["interioridad"].format(
                cita=narrador["acceso_interioridad"][0]["fragmento"]),
            "candidato", narrador["acceso_interioridad"], 0.6))

    if personajes:
        sec_personajes = [_afirmacion(
            t["personajes_txt"].format(lista=", ".join(
                "%s (%d)" % (p["nombre"], p["menciones"])
                for p in personajes)),
            "evidencia",
            [e for p in personajes for e in p["evidencias"]], 0.8)]
    else:
        sec_personajes = [_afirmacion(t["sin_personajes"],
                                      "no_encontrado")]

    sec_espacio = []
    if lugares:
        sec_espacio.append(_afirmacion(
            t["espacio_txt"].format(lugares=", ".join(
                "%s (%d)" % (l["nombre"], l["menciones"])
                for l in lugares[:5])),
            "evidencia",
            [e for l in lugares[:5] for e in l["evidencias"]], 0.8))
    if marcas:
        sec_espacio.append(_afirmacion(
            t["tiempo_txt"].format(marcas=", ".join(
                "«%s»" % m["marca"] for m in marcas[:4])),
            "evidencia",
            [e for m in marcas[:4] for e in m["evidencias"]], 0.8))
    if not sec_espacio:
        sec_espacio.append(_afirmacion(t["sin_espacio_tiempo"],
                                       "no_encontrado"))

    sec_estilo = []
    seleccion, por_tipo = [], Counter()
    for r in recursos:  # primera passada: màxim 2 per tipus
        if por_tipo[r["tipo"]] < 2 and len(seleccion) < max_recursos:
            seleccion.append(r)
            por_tipo[r["tipo"]] += 1
    for r in seleccion:
        nota = (" — " + r["nota"]) if r["nota"] else ""
        if r["estado"] == "candidato":
            nota += t["candidato"]
        sec_estilo.append(_afirmacion(
            t["recurso"].format(
                tipo=t["tipos"].get(r["tipo"], r["tipo"]),
                cita=r["evidencias"][0]["fragmento"], nota=nota),
            r["estado"], r["evidencias"],
            0.85 if r["estado"] == "evidencia" else 0.55))
    if not sec_estilo:
        sec_estilo.append(_afirmacion(t["sin_recursos"], "no_encontrado"))

    sec_tono = [_afirmacion(
        t["tono_txt"].format(
            tono=_TONO[idioma][tono["tono"]],
            registro=_TONO[idioma][tono["registro"]],
            media=tono["palabras_por_frase"],
            excl=tono["exclamaciones"], preg=tono["preguntas"]),
        "interpretacion", [], 0.6)]

    if contexto["determinable"]:
        sec_contexto = [_afirmacion(
            t["contexto_si"].format(pistas=", ".join(
                p["pista"] for p in contexto["pistas"])),
            "evidencia",
            [e for p in contexto["pistas"] for e in p["evidencias"]],
            0.9)]
    else:
        sec_contexto = [_afirmacion(t["contexto_no"], "no_encontrado")]

    sec_interpretacion = [
        _afirmacion(t["interpretacion_txt"].format(tema=tema_nombre),
                    "interpretacion", [], 0.6),
        _afirmacion(t["conclusion_txt"].format(
            registro=_TONO[idioma][tono["registro"]], tema=tema_nombre),
            "interpretacion", [], 0.6),
    ] if principal else [_afirmacion(t["sin_tema"], "no_encontrado")]

    secciones = {
        "tema": sec_tema, "intencion_autor": sec_intencion,
        "estructura": sec_estructura, "narrador": sec_narrador,
        "personajes": sec_personajes, "espacio_tiempo": sec_espacio,
        "estilo_recursos": sec_estilo, "tono_registro": sec_tono,
        "contexto": sec_contexto, "interpretacion": sec_interpretacion,
    }

    # --- comentari redactat com un examen ---
    orden = [("tema", t["tema"]), ("intencion_autor", t["intencion"]),
             ("estructura", t["estructura"]), ("narrador", t["narrador"]),
             ("personajes", t["personajes"]),
             ("espacio_tiempo", t["espacio_tiempo"]),
             ("estilo_recursos", t["estilo"]),
             ("tono_registro", t["tono"]), ("contexto", t["contexto"]),
             ("interpretacion", t["interpretacion"])]
    partes = ["# " + t["titulo"], ""]
    for clave, titulo in orden:
        partes.append("## " + titulo)
        partes.append("")
        if clave == "estilo_recursos" and recursos:
            partes.append(t["estilo_intro"] + " " + " ".join(
                a["texto"] for a in secciones[clave]))
        else:
            partes.append(" ".join(a["texto"]
                                   for a in secciones[clave]))
        partes.append("")
    comentario = "\n".join(partes).strip() + "\n"

    return {
        "idioma": idioma,
        "extension": extension,
        "palabras": n_palabras,
        "parrafos": len(parrafos),
        "tema_principal": principal,
        "subtemas": subtemas,
        "personajes": personajes,
        "lugares": lugares,
        "marcas_temporales": marcas,
        "narrador": narrador,
        "recursos": recursos,
        "tono_registro": tono,
        "contexto": contexto,
        "secciones": secciones,
        "comentario_redactado": comentario,
        "motor": "local_extractivo",
    }, None


# Àlies en català per al coordinador.
analitzar_text = analizar_texto


# ------------------------------------------- contracte IA externa
def preparar_peticion_ia(texto, proveedor=None, modelo=None,
                         coste_estimado=None, techo=None,
                         confirmado=False, modo_privado=False):
    """Prepara (sense enviar res) una petició d'anàlisi externa.

    Bloquejos, en aquest ordre: mode privat, falta de confirmació,
    proveïdor/model sense declarar, cost sense estimar o per sobre del
    sostre aprovat. Retorna (peticio, error); la petició descriu què
    s'enviaria i l'esquema de resposta exigit.
    """
    if modo_privado:
        return None, "modo_privado_bloquea_ia_externa"
    if not confirmado:
        return None, "falta_confirmacion_autor"
    if not proveedor or not modelo:
        return None, "falta_proveedor_o_modelo"
    if coste_estimado is None or techo is None:
        return None, "falta_estimacion_o_techo"
    if coste_estimado > techo:
        return None, "coste_supera_techo"
    if not texto or len(texto.strip()) < MIN_CARACTERES:
        return None, "texto_demasiado_corto"
    return {
        "proveedor": proveedor, "modelo": modelo,
        "coste_estimado": coste_estimado, "techo": techo,
        "caracteres_a_enviar": len(texto),
        "instruccion": (
            "Analiza el texto como un comentario de examen. Devuelve "
            "JSON {\"afirmaciones\": [{\"seccion\": ..., \"texto\": ..., "
            "\"tipo\": \"evidencia|interpretacion|candidato\", "
            "\"citas\": [{\"fragmento\": ..., \"inicio\": ..., "
            "\"fin\": ...}]}]}. Cada cita debe existir literalmente en "
            "el texto con esas posiciones. No inventes época ni autor "
            "si el texto no los da."),
        "texto": texto,
    }, None


_SECCIONES_IA = {"tema", "intencion_autor", "estructura", "narrador",
                 "personajes", "espacio_tiempo", "estilo_recursos",
                 "tono_registro", "contexto", "interpretacion"}


def validar_respuesta_ia(respuesta, texto):
    """Valida una resposta d'IA contra l'evidència real.

    Accepta només afirmacions de secció coneguda i tipus conegut; les
    d'``evidencia``/``candidato`` han de portar almenys una cita exacta
    (``texto[inicio:fin] == fragmento``). La resta es rebutja amb el
    motiu, mai entra en silenci.
    """
    aceptadas, rechazadas = [], []
    if not isinstance(respuesta, dict) or not isinstance(
            respuesta.get("afirmaciones"), list):
        return {"aceptadas": [], "rechazadas": [
            {"motivo": "esquema_invalido", "afirmacion": None}]}
    for af in respuesta["afirmaciones"]:
        if not isinstance(af, dict) or af.get("seccion") not in _SECCIONES_IA:
            rechazadas.append({"motivo": "seccion_desconocida",
                               "afirmacion": af})
            continue
        if af.get("tipo") not in ("evidencia", "interpretacion",
                                  "candidato"):
            rechazadas.append({"motivo": "tipo_desconocido",
                               "afirmacion": af})
            continue
        citas = af.get("citas") or []
        validas = [c for c in citas if isinstance(c, dict)
                   and isinstance(c.get("inicio"), int)
                   and isinstance(c.get("fin"), int)
                   and 0 <= c["inicio"] < c["fin"] <= len(texto)
                   and texto[c["inicio"]:c["fin"]] == c.get("fragmento")]
        if len(validas) != len(citas):
            rechazadas.append({"motivo": "cita_inventada_o_desplazada",
                               "afirmacion": af})
            continue
        if af["tipo"] in ("evidencia", "candidato") and not validas:
            rechazadas.append({"motivo": "sin_cita_exacta",
                               "afirmacion": af})
            continue
        aceptadas.append({
            "seccion": af["seccion"], "texto": af.get("texto", ""),
            "tipo": af["tipo"],
            "evidencias": [{"fragmento": c["fragmento"],
                            "inicio": c["inicio"], "fin": c["fin"]}
                           for c in validas]})
    return {"aceptadas": aceptadas, "rechazadas": rechazadas}
