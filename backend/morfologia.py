#!/usr/bin/env python3
"""Morfología del español para la pestaña Corrección (v3.3.0).

Para distinguir «practica» (forma verbal VÁLIDA) de «actua» (error: debe ser
«actúa») hace falta saber si una palabra sin tilde puede ser una forma verbal.
La frecuencia no sirve: el léxico contiene los propios errores («actua» tiene
frecuencia 3,1 porque mucha gente la escribe mal). Lo que sirve es GENERAR la
conjugación regular desde los infinitivos: si la forma no sale de ahí, no es un
verbo bien escrito.

Con eso se resuelve el problema general de las tildes que faltan:

    «practica»  → «practicar» genera practico, practicas, PRACTICA…  ✓ válida
    «actua»     → «actuar» genera actúo, actúas, ACTÚA… «actua» no aparece ✗
    «tenia»     → no hay infinitivo «teniar» → «tenía»
    «dificil»   → no hay verbo «dificilar» → «difícil»
    «despues»   → no hay verbo «despuesar» → «después»
    «creo»      → «creer» genera «creo» ✓ no se toca
    «hacia»     → preposición válida sin tilde ✓ no se toca

Nada de listas de excepciones por palabra: la decisión sale de la conjugación.
"""

import gzip
import os

_RUTA_DATOS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "datos")

# Conjugación regular, por grupo de infinitivo.
_PRESENTE = {"ar": ("o", "as", "a", "amos", "áis", "an"),
             "er": ("o", "es", "e", "emos", "éis", "en"),
             "ir": ("o", "es", "e", "imos", "ís", "en")}
_PRETERITO = {"ar": ("é", "aste", "ó", "amos", "asteis", "aron"),
              "er": ("í", "iste", "ió", "imos", "isteis", "ieron"),
              "ir": ("í", "iste", "ió", "imos", "isteis", "ieron")}
_IMPERFECTO = {"ar": ("aba", "abas", "aba", "ábamos", "abais", "aban"),
               "er": ("ía", "ías", "ía", "íamos", "íais", "ían"),
               "ir": ("ía", "ías", "ía", "íamos", "íais", "ían")}
_FUTURO = ("é", "ás", "á", "emos", "éis", "án")
_CONDICIONAL = ("ía", "ías", "ía", "íamos", "íais", "ían")
_SUBJ_PRESENTE = {"ar": ("e", "es", "e", "emos", "éis", "en"),
                  "er": ("a", "as", "a", "amos", "áis", "an"),
                  "ir": ("a", "as", "a", "amos", "áis", "an")}
_SUBJ_IMPERFECTO = {"ar": ("ara", "aras", "ara", "áramos", "arais", "aran"),
                    "er": ("iera", "ieras", "iera", "iéramos", "ierais",
                           "ieran"),
                    "ir": ("iera", "ieras", "iera", "iéramos", "ierais",
                           "ieran")}
_TABLAS = (_PRESENTE, _PRETERITO, _IMPERFECTO, _CONDICIONAL, _FUTURO,
           _SUBJ_PRESENTE, _SUBJ_IMPERFECTO)

_ACENTO = {"a": "á", "e": "é", "i": "í", "o": "ó", "u": "ú"}
_VOCALES = "aeiouáéíóúü"

# Formas irregulares frecuentes que la generación regular no cubre: se listan
# para que NO se marquen (nunca para «corregir»).
_IRREGULARES = {
    "ver", "ves", "ve", "vemos", "veis", "ven", "ser", "eres", "es", "somos",
    "sois", "son", "era", "eras", "éramos", "eran", "fui", "fuiste", "doy",
    "das", "da", "damos", "dais", "dan", "dar", "di", "ido", "yendo",
    "fue", "fuisteis", "fueron", "dio", "dije", "dijiste", "dijo", "dijimos",
    "dijisteis", "dijeron", "trajo", "traje", "estuvo", "estuve", "tuvo",
    "tuve", "vino", "vine", "pudo", "pude", "quiso", "quise", "supo", "supe",
    "hubo", "hube", "hizo", "hice", "puso", "puse", "vio", "vi", "voy",
    "vas", "va", "vamos", "vais", "van", "soy", "estoy", "estás", "está",
    "estamos", "estáis", "están", "tengo", "tienes", "tiene", "tenemos",
    "tenéis", "tienen", "vengo", "vienes", "viene", "venimos", "venís",
    "vienen", "sé", "sabes", "sabe", "sabemos", "sabéis", "saben", "hago",
    "haces", "hace", "hacemos", "hacéis", "hacen", "digo", "dices", "dice",
    "decimos", "decís", "dicen", "pongo", "pones", "pone", "ponemos",
    "ponéis", "ponen", "salgo", "sales", "sale", "salimos", "salís", "salen",
    "sea", "seas", "seamos", "seáis", "sean", "vaya", "vayas", "vayamos",
    "vayáis", "vayan", "caigo", "caes", "cae", "caemos", "caéis", "caen",
    "oigo", "oyes", "oye", "oímos", "oís", "oyen",
}

# Palabras que en español pueden ir SIN tilde aunque tengan gemela acentuada.
# OJO: no están «aquí», «allí», «así», «después», «quizás»…, que SIEMPRE llevan
# tilde y son errores frecuentes que hay que corregir.
_SIN_TILDE_VALIDAS = {
    "hacia", "desde", "hasta", "entre", "sobre", "aunque", "casi",
    "entonces", "luego", "apenas", "incluso", "siquiera", "aun", "solo",
    "este", "esta", "esto", "estos", "estas", "ese", "esa", "eso", "esos",
    "esas", "aquel", "aquella", "aquello", "aquellos", "aquellas",
    "el", "la", "los", "las", "lo", "mi", "tu", "su", "mis", "tus", "sus",
    "se", "si", "de", "te", "me", "que", "quien", "quienes", "como",
    "cuando", "donde", "cuanto", "cuanta", "cuantos", "cuantas", "cual",
    "cuales", "porque", "por", "para", "y", "o", "u", "e", "a", "en", "con",
    "sin", "un", "una", "unos", "unas", "al", "del", "yo", "ella", "ellos",
    "ellas", "nosotros", "nosotras", "vosotros", "vosotras", "usted",
    "ustedes", "nos", "os", "le", "les",
}

_CACHE = {}


def _lexico(idioma="es"):
    if idioma in _CACHE:
        return _CACHE[idioma]
    palabras = {}
    try:
        with gzip.open(os.path.join(_RUTA_DATOS,
                                    "%s_lexico.txt.gz" % idioma),
                       "rt", encoding="utf-8") as f:
            for linea in f:
                if "\t" in linea:
                    p, z = linea.rstrip("\n").split("\t", 1)
                    try:
                        palabras[p] = float(z)
                    except ValueError:
                        pass
    except OSError:
        pass
    _CACHE[idioma] = palabras
    return palabras


def formas_verbales(idioma="es"):
    """Formas verbales regulares derivadas de los infinitivos del léxico."""
    clave = "verbos_%s" % idioma
    if clave in _CACHE:
        return _CACHE[clave]
    lex = _lexico(idioma)
    formas = set(_IRREGULARES)
    for palabra, frec in lex.items():
        if frec < 2.5 or len(palabra) < 4 or not palabra.isalpha():
            continue
        if not palabra.endswith(("ar", "er", "ir")):
            continue
        raiz, grupo = palabra[:-2], palabra[-2:]
        if not raiz or not raiz.isalpha():
            continue
        # Verbos en -uar/-guar (actuar, averiguar): las formas tónicas acentúan
        # la vocal de enlace, así que «actua» NO es válida y «actúa» sí.
        # Verbos en -iar (cambiar): la RAE admite las dos (cambia / cambía).
        sustituir = {}
        if palabra.endswith("uar"):
            sustituir = {"o": "úo", "as": "úas", "a": "úa", "an": "úan",
                         "á": "úe", "án": "úen"}
        elif palabra.endswith("iar"):
            sustituir = {"o": "ío", "as": "ías", "a": "ía", "an": "ían"}
        for tabla in _TABLAS:
            sufijos = (tabla if isinstance(tabla, tuple)
                       else tabla.get(grupo, ()))
            # El futuro y el condicional de -er/-ir llevan el infinitivo
            # completo («comer» + «é» = «comeré»); con la raíz saldría «comé».
            completo = tabla in (_FUTURO, _CONDICIONAL)
            for s in sufijos:
                if s in sustituir:
                    formas.add(raiz + sustituir[s])
                elif completo and grupo != "ar":
                    formas.add(palabra + s)
                else:
                    formas.add(raiz + s)
            if palabra.endswith("iar"):
                # También la forma sin acento, que la RAE acepta.
                for s in sufijos:
                    formas.add(raiz + s)
    _CACHE[clave] = formas
    return formas


def candidatas_acentuadas(palabra):
    """Gemelas acentuadas plausibles: la tilde en CUALQUIERA vocal.

    «dificil» → «díficil», «difícil», «dificíl»; «actua» → «áctua», «actúa»…
    El filtro lo pone el léxico (solo existe la que es palabra real) y la
    morfología verbal (las formas válidas sin tilde ya se han excluido).
    """
    if not palabra.isalpha() or palabra.isupper() or len(palabra) > 12:
        return []
    return [palabra[:i] + _ACENTO[ch] + palabra[i + 1:]
            for i, ch in enumerate(palabra) if ch in _ACENTO]


def tilde_faltante(palabra, idioma="es"):
    """Si la palabra necesita tilde devuelve la forma correcta; si no, None.

    Criterio (morfológico, no de frecuencia):
      1. no es una palabra funcional válida sin tilde;
      2. no es forma verbal válida (conjugación generada);
      3. existe una gemela acentuadaen el léxico y habitual.
    """
    if not palabra or palabra.isupper() or len(palabra) < 3:
        return None
    p = palabra.lower()
    if p in _SIN_TILDE_VALIDAS:
        return None
    if p in formas_verbales(idioma):
        return None
    lex = _lexico(idioma)
    # La gemela acentuada debe ser MÁS frecuente que la forma sin tilde: si es
    # menos frecuente («bién» frente a «bien», «exámen» frente a «examen»),
    # significa que la forma SIN tilde es la correcta y el léxico contiene la
    # acentuada solo por errores de tecleo ajenos.
    frec_original = lex.get(p, 0.0)
    mejores = [(lex[c], c) for c in candidatas_acentuadas(p)
               if c != p and c in lex
               and lex[c] >= 3.2
               and lex[c] >= frec_original * 1.10 + 0.1]
    if mejores:
        mejores.sort(reverse=True)
        return mejores[0][1]
    return None


if __name__ == "__main__":        # pragma: sin cobertura
    import time
    t0 = time.time()
    v = formas_verbales("es")
    print("formas verbales generadas: %d (%.1fs)" % (len(v), time.time() - t0))
    validas = ["creeré", "olía", "comeré", "temería", "paso", "entero",
               "practica", "valido", "creo", "hacia", "solo", "aun", "este"]
    erroneas = ["actua", "continua", "tenia", "jardin", "dificil", "facil",
                "rapido", "maximo", "minimo", "ultimo", "comodo", "proximo",
                "tipico", "basico", "ningun", "algun", "tambien", "despues",
                "aqui", "alli", "asi", "quizas", "espontanea"]
    print("── no debe tocarse:")
    for p in validas:
        print("    %-12s → %s" % (p, tilde_faltante(p, "es") or "no se toca"))
    print("── debe corregirse:")
    for p in erroneas:
        print("    %-12s → %s" % (p, tilde_faltante(p, "es") or "¡SIN CORRECCIÓN!"))
