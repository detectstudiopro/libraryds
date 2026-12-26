# -*- coding: utf-8 -*-
"""Llesca 1 de l’ou de LibraryDS: importació local d’un capítol.

Aquest mòdul és deliberadament extractiu i local:

* no crida cap proveïdor extern;
* no descriu personatges amb dades que el text no digui;
* cada proposta porta fragments exactes i posicions verificables;
* les entitats són candidats per revisar, no fets tancats.

La interfície `validar_propuestas` és la mateixa porta que haurà de passar
qualsevol extractor semàntic futur: esquema tancat, tipus coneguts i proves
que existeixin literalment al manuscrit.
"""

import hashlib
import re
import unicodedata

import idiomas

IDIOMAS_SOPORTADOS = ("ca", "es", "en")
MAX_CARACTERES = 60000
MIN_CARACTERES = 200
MAX_PROPUESTAS = 120

_SEPARADOR_ESCENA = re.compile(
    r"^\s*(?:\*\s*\*\s*\*|#{3,}|-{3,}|·{3,}|•{3,}|—{2,})\s*$"
)
_PALABRA = re.compile(r"[A-Za-zÀ-ÖØ-öø-ÿĀ-ž']+")
_NOMBRE = re.compile(
    r"(?<![\wÀ-ÿ])"
    r"([A-ZÀ-ÖØ-Þ][a-zà-öø-ÿ']+"
    r"(?:\s+(?:de|del|la|las|los|van|von|di)\s+"
    r"[A-ZÀ-ÖØ-Þ][a-zà-öø-ÿ']+"
    r"|\s+[A-ZÀ-ÖØ-Þ][a-zà-öø-ÿ']+){0,2})"
    r"(?![\wÀ-ÿ])"
)

# Paraules que sovint comencen frase o són calendari/estructura. No són una
# llista d’entitats: només eviten candidats evidents sense valor.
_NO_NOMBRES = {
    "capítulo", "capitulo", "capítol", "chapter", "parte", "part",
    "prólogo", "prologo", "pròleg", "prologue", "epílogo", "epilogo",
    "epíleg", "epilogue", "lunes", "martes", "miércoles", "miercoles",
    "jueves", "viernes", "sábado", "sabado", "domingo", "dilluns",
    "dimarts", "dimecres", "dijous", "divendres", "dissabte", "diumenge",
    "monday", "tuesday", "wednesday", "thursday", "friday", "saturday",
    "sunday", "enero", "febrero", "marzo", "abril", "mayo", "junio",
    "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre",
    "gener", "febrer", "març", "maig", "juny", "juliol", "agost",
    "setembre", "octubre", "novembre", "desembre", "january", "february",
    "march", "april", "may", "june", "july", "august", "september",
    "october", "november", "december", "pero", "però", "but", "cuando",
    "quan", "when", "entonces", "llavors", "then", "después", "despres",
    "després", "after", "antes", "abans", "before", "aquí", "aqui",
    "here", "allí", "alli", "allà", "there", "esto", "això", "this",
    "eso", "allò", "that", "una", "uno", "one", "the", "la", "el",
    "los", "las", "els", "les", "un", "una", "a", "an", "en", "in",
    "de", "del", "dels", "al", "als", "y", "i", "and", "o", "or",
    "no", "sí", "si", "yes", "qué", "que", "què", "what", "cómo",
    "com", "how", "dónde", "on", "where", "quién", "qui", "who",
}

# Prova real 2026-12-23 (El salto publicat, Consumo): pronoms,
# interrogatius, interjeccions, adverbis i formes verbals molt comuns
# capitalitzades a inici de frase/diàleg es convertien en «personatges»
# (Ya, Tú, Ah, Joder, Todos, Pienso…) i en variants de nom falses.
# Són paraules comunes ca/es/en, mai noms propis d'un manuscrit.
_PALABRAS_COMUNES = {
    "ah", "oh", "eh", "mierda", "pues", "coño", "hostia", "òstia", "ya", "ja", "tú", "tu", "vosotros", "vosotras",
    "ella", "ellas", "ellos", "nadie", "alguien", "ningú", "algú",
    "todos", "todas", "todo", "toda", "tots", "totes", "tot", "tota",
    "otra", "otro", "otros", "otras", "altra", "altre", "altres",
    "muy", "molt", "más", "més", "menos", "menys", "también", "també",
    "tampoco", "tampoc", "todavía", "encara", "aún", "aunque", "encara",
    "porque", "perquè", "gracias", "gràcies", "joder", "basta", "vale",
    "bueno", "buenos", "buenas", "bien", "bé", "mal", "mis", "tus",
    "sus", "nuestro", "nuestra", "nuestros", "nuestras", "nostre",
    "nostra", "cuánto", "cuánta", "cuántos", "cuántas", "quant",
    "quanta", "quants", "quantes", "cuál", "cuáles", "quin", "quina",
    "quins", "quines", "estoy", "estás", "está", "estamos", "estáis",
    "están", "estaba", "estabas", "estábamos", "estaban", "estaré",
    "estará", "estarán", "estic", "estàs", "està", "estem", "esteu",
    "estan", "estava", "estaven", "soy", "eres", "es", "somos", "son",
    "era", "eras", "éramos", "eran", "fue", "fueron", "sóc", "ets",
    "és", "som", "sou", "són", "eren", "fou", "foren", "voy", "vas",
    "va", "vamos", "van", "iba", "ibas", "íbamos", "iban", "vaig",
    "anava", "anaven", "había", "habían", "hubo", "hay", "habrá",
    "hi", "havia", "havien", "vio", "ve", "ves", "veo", "veig", "veu",
    "sigues", "sigue", "siguen", "segueix", "segueixen", "llevo",
    "llevas", "lleva", "llevamos", "llevan", "llego", "llega", "llegan",
    "lleno", "llena", "pienso", "piensa", "piensan", "penso", "pensa",
    "pensan", "quiero", "quieres", "quiere", "quería", "vull", "vol",
    "puedo", "puedes", "puede", "podía", "puc", "pot", "podia", "sé",
    "sabes", "sabe", "sabía", "saben", "sabia", "tenía", "tenían",
    "tengo", "tienes", "tiene", "tenia", "tenien", "hacia", "hacía",
    "feia", "tres", "tras", "solo", "sólo", "para",
    "pasa", "pasó", "pasaron", "pase", "primero", "primera", "primer",
    "primera", "segundo", "segunda", "segon", "segona", "aquella",
    "aquellas", "aquello", "aquellos", "aquell", "aquella", "este",
    "esta", "estos", "estas", "aquest", "aquesta", "ese", "esa",
    "esos", "esas", "aquel", "aquella", "dime", "dice", "dije",
    "diu", "digues", "ahora", "ara", "hoy", "avui", "ayer", "ahir",
    "mañana", "demà", "noche", "nit", "día", "dia", "casa", "vida",
    "papá", "mamá", "pare", "mare", "señor", "señora", "senyor",
    "senyora", "dios", "déu", "caminaron", "llevamos", "permanecieron",
    "sonrió", "apoyó", "escribía", "parecía", "sintiendo", "sonriendo",
    "gracias", "perdón", "perdó", "hola", "adiós", "adéu", "vamos",
    "venga", "vinga", "mira", "mireu", "oye", "escolta", "claro",
    "clar", "seguro", "segur", "quizá", "quizás", "potser", "acaso",
    "vez", "vegada", "siempre", "sempre", "nunca", "mai",
    "jamás", "luego", "després", "pronto", "aviat", "tarde", "tard",
    "temprano", "d'hora", "cerca", "prop", "lejos", "lluny", "dentro",
    "dins", "fuera", "fora", "arriba", "dalt", "abajo", "baix",
    "delante", "davant", "detrás", "darrere", "encima", "sobre",
    "debajo", "sota", "entre", "contra", "desde", "des", "hasta",
    "fins", "hacia", "cap", "según", "segons", "sin", "sense", "con",
    "amb", "por", "per", "para", "per", "the", "and", "but", "when",
    "then", "after", "before", "here", "there", "this", "that",
    "what", "how", "where", "who", "why", "all", "every", "each",
    "some", "any", "no", "yes", "well", "now", "today", "tonight",
    "please", "thanks", "sorry", "hello", "goodbye", "mr", "mrs",
}

_VERBOS_DIALOGO = {
    "dijo", "dice", "preguntó", "pregunta", "respondió", "responde",
    "gritó", "susurró", "murmuró", "añadió", "va", "diu", "digué",
    "preguntà", "pregunta", "respongué", "respon", "cridà", "xiuxiuejà",
    "murmurà", "afegí", "said", "says", "asked", "asks", "replied",
    "replies", "shouted", "whispered", "murmured", "added",
}

_PREPOSICIONES_LUGAR = {
    "en", "a", "al", "hacia", "desde", "hasta", "cap", "des", "fins",
    "in", "at", "to", "from", "near", "inside", "outside",
}

_ARTICULOS_PERSONA = {"el", "la", "en", "na", "l"}

_PATRONES_EDAD = (
    re.compile(
        r"(?:\b[Ll]'|\b(?:el|la|en|na)\s+)?"
        r"(?P<nombre>[A-ZÀ-ÖØ-Þ][\wÀ-ÿ']+)"
        r"(?:\s*,\s*(?:de\s+)?|\s+tenía\s+|\s+té\s+|\s+tenia\s+"
        r"|\s+era\s+de\s+|\s+was\s+|\s+is\s+)"
        r"(?P<edad>\d{1,3})\s+(?:años|anys|years?\s+old)\b",
        re.I,
    ),
    re.compile(
        r"\b(?P<edad>\d{1,3})\s+(?:años|anys|years?\s+old)\b"
        r"[^.!?]{0,35}\b(?P<nombre>[A-ZÀ-ÖØ-Þ][\wÀ-ÿ']+)\b",
        re.I,
    ),
)


def _plegar(texto):
    """Clau de comparació sense accents ni majúscules."""
    texto = unicodedata.normalize("NFKD", str(texto or ""))
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", texto).strip().lower()

# Bug prova real 2026-12-23: el conjunt tenia accents («cómo») però es
# comparava amb la forma plegada («como»): mai no casava. Es normalitza
# tot a plegat i s'hi afegeixen les paraules comunes.
_NO_NOMBRES = {_plegar(x) for x in _NO_NOMBRES | _PALABRAS_COMUNES}


def _frase_en(texto, inicio, fin):
    """Frase que conté [inicio, fin), amb posicions exactes."""
    ini = max(
        texto.rfind(".", 0, inicio),
        texto.rfind("!", 0, inicio),
        texto.rfind("?", 0, inicio),
        texto.rfind("\n", 0, inicio),
    ) + 1
    candidatos = [
        p for p in (
            texto.find(".", fin),
            texto.find("!", fin),
            texto.find("?", fin),
            texto.find("\n", fin),
        ) if p >= 0
    ]
    fi = min(candidatos) + 1 if candidatos else len(texto)
    while ini < len(texto) and texto[ini].isspace():
        ini += 1
    while fi > ini and texto[fi - 1].isspace():
        fi -= 1
    if fi - ini > 420:
        # Prova llegible sense perdre exactitud: finestra exacta al voltant
        # de l’entitat, mai una paràfrasi.
        ini = max(0, inicio - 160)
        fi = min(len(texto), fin + 220)
        while ini < inicio and not texto[ini].isspace():
            ini += 1
        while fi > fin and not texto[fi - 1].isspace():
            fi -= 1
    return ini, fi, texto[ini:fi]


def _prueba(texto, inicio, fin):
    ini, fi, fragmento = _frase_en(texto, inicio, fin)
    return {
        "inicio": ini,
        "fin": fi,
        "fragmento": fragmento,
        "huella": hashlib.sha256(fragmento.encode("utf-8")).hexdigest()[:16],
    }


def _parrafos(texto):
    """Paràgrafs i separadors d’escena amb posicions al text original."""
    salida = []
    actual = []

    def cerrar():
        if not actual:
            return
        ini = actual[0][0] + (len(actual[0][1]) - len(actual[0][1].lstrip()))
        ultima_pos, ultima = actual[-1]
        fi = ultima_pos + len(ultima.rstrip())
        if fi > ini:
            salida.append({"separador": False, "inicio": ini, "fin": fi,
                           "texto": texto[ini:fi]})
        actual.clear()

    pos = 0
    for linea in texto.splitlines(True):
        sin_salto = linea.rstrip("\r\n")
        if _SEPARADOR_ESCENA.match(sin_salto):
            cerrar()
            ini = pos + (len(sin_salto) - len(sin_salto.lstrip()))
            fi = pos + len(sin_salto.rstrip())
            salida.append({"separador": True, "inicio": ini, "fin": fi,
                           "texto": texto[ini:fi]})
        elif not sin_salto.strip():
            cerrar()
        else:
            actual.append((pos, sin_salto))
        pos += len(linea)
    cerrar()
    return salida


def _escenas(texto, parrafos):
    grupos = []
    actual = []
    for p in parrafos:
        if p["separador"]:
            if actual:
                grupos.append(actual)
                actual = []
            continue
        actual.append(p)
        largo = actual[-1]["fin"] - actual[0]["inicio"]
        if largo >= 9000:
            grupos.append(actual)
            actual = []
    if actual:
        grupos.append(actual)

    escenas = []
    for grupo in grupos:
        ini, fin = grupo[0]["inicio"], grupo[-1]["fin"]
        fragmento = texto[ini:fin]
        primera = re.split(r"(?<=[.!?…])\s+", fragmento.strip(), maxsplit=1)[0]
        primera = re.sub(r"\s+", " ", primera).strip()
        palabras = _PALABRA.findall(primera)
        titulo = " ".join(palabras[:7]).strip(" ,;:—-")
        if titulo:
            titulo = titulo[0].upper() + titulo[1:]
        escenas.append({
            "inicio": ini,
            "fin": fin,
            "titulo": titulo or "Escena",
            "resumen": primera[:280],
            "pruebas": [_prueba(texto, ini, min(fin, ini + max(1, len(primera))))],
        })
    return escenas


def _es_inicio_frase(texto, inicio):
    antes = texto[:inicio].rstrip()
    return not antes or antes[-1] in ".!?…\n:;—-«\"“(¡¿"


def _contexto(texto, inicio, fin):
    antes = _PALABRA.findall(texto[max(0, inicio - 90):inicio].lower())
    despues = _PALABRA.findall(texto[fin:fin + 90].lower())
    return antes[-5:], despues[:5]


def _candidatos(texto):
    ocurrencias = {}
    minusculas = {
        p.lower() for p in _PALABRA.findall(texto) if p[:1].islower()
    }
    for m in _NOMBRE.finditer(texto):
        nombre = re.sub(r"\s+", " ", m.group(1)).strip(" ,;:—-")
        clave = _plegar(nombre)
        if not clave or clave in _NO_NOMBRES:
            continue
        partes = nombre.split()
        if any(_plegar(p) in _NO_NOMBRES for p in partes):
            continue
        if len(partes) == 1 and nombre.lower() in minusculas:
            continue
        antes, despues = _contexto(texto, m.start(1), m.end(1))
        puntos_personaje = 0
        puntos_lugar = 0
        if antes and antes[-1] in _ARTICULOS_PERSONA:
            puntos_personaje += 1
        dialogo_antes = bool(antes and antes[-1] in _VERBOS_DIALOGO)
        dialogo_despues = bool(
            despues and (
                despues[0] in _VERBOS_DIALOGO
                or despues[:2] in (["va", "dir"], ["va", "digué"])
            )
        )
        if dialogo_antes or dialogo_despues:
            puntos_personaje += 3
        es_lugar_antes = bool(antes and antes[-1] in _PREPOSICIONES_LUGAR)
        if (despues and not es_lugar_antes
                and despues[0] not in _PREPOSICIONES_LUGAR
                and despues[0] not in {
                    "quan", "cuando", "when", "mentre", "mientras", "while",
                    "i", "y", "and", "però", "pero", "but",
                }):
            # Nom seguit d’una paraula verbal/comuna: pista feble de subjecte.
            puntos_personaje += 1
        if es_lugar_antes:
            puntos_lugar += 4
        if len(antes) >= 2 and " ".join(antes[-2:]) in {
            "cap a", "des de", "fins a", "a la", "en la", "en el",
            "in the", "at the", "to the", "from the",
        }:
            puntos_lugar += 2
        if antes and antes[-1] in {
            "de", "lago", "llac", "ciudad", "ciutat", "city", "calle",
            "carrer", "street", "academia", "acadèmia", "academy",
        }:
            puntos_lugar += 2
        if antes and antes[-1] in {"herr", "frau", "señor", "senyor", "mr", "mrs"}:
            puntos_personaje += 3
        reg = ocurrencias.setdefault(clave, {
            "nombre": nombre,
            "ocurrencias": [],
            "personaje": 0,
            "lugar": 0,
            "mitad_frase": 0,
            "contexto_extranjero": 0,
        })
        if any(p in {
            "ich", "die", "der", "das", "den", "dem", "und", "mein",
            "bitte", "ist", "nicht", "je", "tu", "vous", "les", "des",
        } for p in antes[-3:] + despues[:3]):
            reg["contexto_extranjero"] += 1
        if len(nombre) > len(reg["nombre"]):
            reg["nombre"] = nombre
        reg["ocurrencias"].append((m.start(1), m.end(1)))
        reg["personaje"] += puntos_personaje
        reg["lugar"] += puntos_lugar
        if not _es_inicio_frase(texto, m.start(1)):
            reg["mitad_frase"] += 1

    # Suprimeix subnoms quan el nom llarg explica les mateixes aparicions.
    claves = sorted(ocurrencias, key=lambda c: -len(c))
    suprimidas = set()
    for larga in claves:
        for corta in claves:
            if larga == corta or corta in suprimidas:
                continue
            if corta in larga.split():
                inicios_larga = {i for i, _ in ocurrencias[larga]["ocurrencias"]}
                inicios_corta = {i for i, _ in ocurrencias[corta]["ocurrencias"]}
                if inicios_corta and inicios_corta <= inicios_larga:
                    suprimidas.add(corta)

    edades = {}
    for patron in _PATRONES_EDAD:
        for m in patron.finditer(texto):
            edades[_plegar(m.group("nombre"))] = int(m.group("edad"))

    salida = []
    for clave, reg in ocurrencias.items():
        if clave in suprimidas:
            continue
        n = len(reg["ocurrencias"])
        fuerte = max(reg["personaje"], reg["lugar"]) >= 3
        if n < 2 and not fuerte:
            continue
        # Si només apareix capitalitzat per posició inicial, no hi ha prova
        # que sigui nom propi: «—Vale —dijo» no crea un personatge.
        if not reg["mitad_frase"]:
            continue
        # Noms comuns d’una llengua estrangera citada (alemany/francès)
        # sovint van en majúscula; sense senyal de persona/lloc, fora.
        if (reg["contexto_extranjero"] >= max(1, n - 1)
                and max(reg["personaje"], reg["lugar"]) < 6):
            continue
        tipo = "lugar" if reg["lugar"] > reg["personaje"] else "personaje"
        diferencia = abs(reg["lugar"] - reg["personaje"])
        confianza = 0.52 + min(0.24, 0.05 * n) + min(0.16, 0.04 * diferencia)
        if reg["mitad_frase"]:
            confianza += 0.05
        confianza = round(min(0.88, confianza), 2)
        pruebas = []
        vistos = set()
        for ini, fin in reg["ocurrencias"]:
            p = _prueba(texto, ini, fin)
            if p["inicio"] in vistos:
                continue
            vistos.add(p["inicio"])
            pruebas.append(p)
            if len(pruebas) >= 3:
                break
        datos = {
            "nombre": reg["nombre"],
            "apariciones": n,
            "descripcion": "",
            "ficha": {},
        }
        if pruebas:
            datos["ficha"]["primera_aparicion"] = pruebas[0]["fragmento"][:500]
        if clave in edades and tipo == "personaje":
            datos["edad"] = edades[clave]
        salida.append({
            "tipo": tipo,
            "datos": datos,
            "confianza": confianza,
            "origen": "local_extractivo",
            "certeza": "candidato",
            "pruebas": pruebas,
            "_ocurrencias": reg["ocurrencias"],
        })
    salida.sort(key=lambda x: (-x["datos"]["apariciones"], x["datos"]["nombre"]))
    return salida[:60]


def _voz_y_tiempo(texto, idioma):
    """Pista local de persona/temps. Només afirma si el senyal és clar."""
    palabras = [p.lower() for p in _PALABRA.findall(texto)]
    total = max(1, len(palabras))
    if idioma == "ca":
        primera = sum(p in {"jo", "em", "me", "meu", "meva", "nosaltres"}
                      for p in palabras)
        tercera = sum(p in {"ell", "ella", "ells", "elles", "seu", "seva"}
                      for p in palabras)
        presente = sum(p in {"és", "són", "està", "estan", "va", "van",
                             "diu", "diuen", "fa", "fan"} for p in palabras)
        pasado = sum(p in {"era", "eren", "estava", "estaven", "vaig",
                           "vam", "digué", "feia", "feien"} or
                     p.endswith(("ava", "aven", "ia", "ien"))
                     for p in palabras)
    elif idioma == "en":
        primera = sum(p in {"i", "me", "my", "we", "our"} for p in palabras)
        tercera = sum(p in {"he", "she", "they", "his", "her", "their"}
                      for p in palabras)
        presente = sum(p in {"is", "are", "am", "says", "goes", "walks"}
                       for p in palabras)
        pasado = sum(p in {"was", "were", "said", "went", "walked", "had"}
                     or p.endswith("ed") for p in palabras)
    else:
        primera = sum(p in {"yo", "me", "mi", "mis", "nosotros", "nosotras"}
                      for p in palabras)
        tercera = sum(p in {"él", "ella", "ellos", "ellas", "su", "sus"}
                      for p in palabras)
        presente = sum(p in {"es", "son", "está", "están", "va", "van",
                             "dice", "dicen", "hace", "hacen"} for p in palabras)
        pasado = sum(p in {"era", "eran", "estaba", "estaban", "fue",
                           "fueron", "dijo", "hacía", "hacían"} or
                     p.endswith(("aba", "aban", "ía", "ían"))
                     for p in palabras)

    def decidir(a, b, etiqueta_a, etiqueta_b):
        if a + b < 4:
            return None, 0.0
        mayor, menor = max(a, b), min(a, b)
        if mayor < menor * 1.8:
            return None, round(mayor / max(1, a + b), 2)
        return (etiqueta_a if a > b else etiqueta_b), round(
            mayor / max(1, a + b), 2)

    persona, conf_persona = decidir(primera, tercera, "primera", "tercera")
    tiempo, conf_tiempo = decidir(presente, pasado, "presente", "pasado")
    return {
        "persona": persona,
        "confianza_persona": conf_persona,
        "tiempo": tiempo,
        "confianza_tiempo": conf_tiempo,
        "palabras": total,
    }


def validar_propuestas(propuestas, texto):
    """Porta de veritat per a extractors locals o semàntics futurs.

    Retorna (válidas, rechazadas). Una prova només val si el fragment és
    exactament `texto[inicio:fin]`.
    """
    validas, rechazadas = [], 0
    if not isinstance(propuestas, list):
        return [], 1
    for p in propuestas[:MAX_PROPUESTAS]:
        if not isinstance(p, dict) or p.get("tipo") not in {
            "personaje", "lugar", "escena"
        }:
            rechazadas += 1
            continue
        pruebas = p.get("pruebas")
        if not isinstance(pruebas, list) or not pruebas:
            rechazadas += 1
            continue
        pruebas_ok = []
        for prueba in pruebas[:5]:
            if not isinstance(prueba, dict):
                continue
            ini, fin = prueba.get("inicio"), prueba.get("fin")
            fragmento = prueba.get("fragmento")
            if (isinstance(ini, int) and isinstance(fin, int)
                    and 0 <= ini < fin <= len(texto)
                    and texto[ini:fin] == fragmento):
                pruebas_ok.append({
                    "inicio": ini,
                    "fin": fin,
                    "fragmento": fragmento,
                    "huella": hashlib.sha256(
                        fragmento.encode("utf-8")).hexdigest()[:16],
                })
        if not pruebas_ok:
            rechazadas += 1
            continue
        datos = p.get("datos") if isinstance(p.get("datos"), dict) else {}
        if p["tipo"] in {"personaje", "lugar"}:
            nombre = str(datos.get("nombre") or "").strip()
            if not nombre or not any(
                nombre.lower() in prueba["fragmento"].lower()
                for prueba in pruebas_ok
            ):
                rechazadas += 1
                continue
        limpia = dict(p)
        limpia["datos"] = datos
        limpia["pruebas"] = pruebas_ok
        try:
            limpia["confianza"] = round(
                max(0.0, min(1.0, float(p.get("confianza", 0.5)))), 2)
        except (TypeError, ValueError):
            limpia["confianza"] = 0.5
        limpia.pop("_ocurrencias", None)
        validas.append(limpia)
    return validas, rechazadas


def analizar_capitulo(texto, idioma=None):
    """Analitza un capítol localment. Retorna (resultado, error)."""
    texto = str(texto or "")
    if len(texto.strip()) < MIN_CARACTERES:
        return None, "El capítulo es demasiado corto para analizarlo."
    if len(texto) > MAX_CARACTERES:
        return None, (
            "La primera versión local admite un capítulo de hasta %d "
            "caracteres." % MAX_CARACTERES
        )
    idioma = str(idioma or "").strip().lower() or None
    if idioma and idioma not in IDIOMAS_SOPORTADOS:
        return None, "Idioma no soportado en esta primera versión."
    deteccion = idiomas.detectar(texto)
    detectado = deteccion.get("principal")
    if not idioma:
        if detectado not in IDIOMAS_SOPORTADOS:
            return None, (
                "No he podido determinar si el capítulo está en catalán, "
                "castellano o inglés. Elige el idioma y vuelve a intentarlo."
            )
        idioma = detectado

    parrafos = _parrafos(texto)
    escenas = _escenas(texto, parrafos)
    candidatos = _candidatos(texto)
    propuestas = []
    for c in candidatos:
        propuestas.append({k: v for k, v in c.items() if k != "_ocurrencias"})
    for escena in escenas:
        nombres_personajes = []
        nombres_lugares = []
        for c in candidatos:
            if any(escena["inicio"] <= ini < escena["fin"]
                   for ini, _ in c["_ocurrencias"]):
                if c["tipo"] == "personaje":
                    nombres_personajes.append(c["datos"]["nombre"])
                else:
                    nombres_lugares.append(c["datos"]["nombre"])
        propuestas.append({
            "tipo": "escena",
            "datos": {
                "titulo": escena["titulo"],
                "objetivo": "",
                "resumen": escena["resumen"],
                "personajes_nombres": nombres_personajes,
                "lugares_nombres": nombres_lugares,
                "inicio": escena["inicio"],
                "fin": escena["fin"],
            },
            "confianza": 0.65,
            "origen": "local_extractivo",
            "certeza": "candidato",
            "pruebas": escena["pruebas"],
        })

    propuestas, rechazadas = validar_propuestas(propuestas, texto)
    return {
        "idioma": idioma,
        "idioma_detectado": detectado,
        "confianza_idioma": deteccion.get("confianza", 0.0),
        "palabras": len(_PALABRA.findall(texto)),
        "caracteres": len(texto),
        "huella": hashlib.sha256(texto.encode("utf-8")).hexdigest(),
        "parrafos": len([p for p in parrafos if not p["separador"]]),
        "voz_tiempo": _voz_y_tiempo(texto, idioma),
        "propuestas": propuestas,
        "rechazadas_sin_prueba": rechazadas,
        "motor": "local_extractivo",
    }, None
