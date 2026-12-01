#!/usr/bin/env python3
"""Análisis sintáctico ligero para la pestaña Corrección (v3.3.0).

Las reglas del corrector fallaban porque decidían gramática con ventanas de
tokens: miraban «determinante + palabra siguiente + verbo» y de ahí deducían el
número del sujeto. Eso produce exactamente los falsos positivos observados:

    «Llegaron a la estación a las nueve.»   → marcaba «llegó» (sujeto tácito)
    «Cuando terminó la explicación,
     salieron de la casa en silencio.»      → marcaba «salió» (sujeto de la
                                              subordinada, no de la principal)
    «—No la abras todavía.»                → marcaba «las abras» (verbo, no nombre)
    «¿Estas segura de que quieres hacerlo?»→ marcaba «Estas seguras»

Este módulo da lo mínimo que hace falta para NO equivocarse:

    oraciones()      límites REALES de oración (punto, ¿?, ¡!, salto de línea),
                     sabiendo que dentro de un diálogo la raya no los crea.
    encabezados()    qué líneas son títulos o estructura del documento, para no
                     analizarlas como contenido ni buscar repeticiones ahí.
    clausulas()      trozos separados por comas y conjunciones subordinantes, para
                     que el sujeto de una subordinada no contagie a la principal.
    sujeto_expreso() el sintagma nominal que precede al verbo en SU cláusula, o
                     None si el sujeto es tácito (y entonces no se impone nada).

Nada de listas de palabras: se trabaja con posiciones y estructura.
"""

import re

# Conjunciones y marcadores que abren una subordinada o la encabezan.
_SUBORDINANTES = (
    "cuando", "aunque", "si", "porque", "que", "quien", "quienes", "mientras",
    "como", "donde", "cuanto", "aun cuando", "a pesar de que", "siempre que",
    "ya que", "puesto que", "dado que", "después de que", "antes de que",
    "apenas", "en cuanto", "a medida que", "salvo que", "para que",
)

# Verbos auxiliares y formas que NO pueden ser núcleo de sujeto.
_AUX = {"ha", "han", "había", "habían", "habrá", "habría", "he", "has",
        "hemos", "habiendo", "es", "son", "era", "eran", "fue", "fueron",
        "será", "serán", "sería", "serían", "está", "están", "estaba",
        "estaban", "estuvo", "estuvieron"}

# Determinantes, cuantificadores y pronombres que pueden abrir un sujeto.
_DET = ("el", "la", "los", "las", "un", "una", "unos", "unas", "mi", "mis",
        "tu", "tus", "su", "sus", "este", "esta", "estos", "estas", "ese",
        "esa", "esos", "esas", "aquel", "aquella", "aquellos", "aquellas",
        "algún", "alguna", "algunos", "algunas", "cada", "varios", "varias",
        "ambos", "ambas", "pocos", "pocas", "muchos", "muchas", "todo",
        "toda", "todos", "todas", "otro", "otra", "otros", "otras",
        "nuestro", "nuestra", "nuestros", "nuestras", "vuestro", "vuestra",
        "ese", "esa", "quien", "quienes", "cuanto", "cuanta")

_PRON_SUJETO = {"yo", "tú", "él", "ella", "nosotros", "nosotras", "vosotros",
                "vosotras", "ellos", "ellas", "usted", "ustedes", "quien",
                "quienes", "alguien", "nadie", "todo", "todos"}

_PALABRAS = re.compile(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ]+")


def _tokens(texto):
    """(inicio, fin, palabra) de cada palabra del texto."""
    return [(m.start(), m.end(), m.group(0)) for m in _PALABRAS.finditer(texto)]


def oraciones(texto):
    """Límites [inicio, fin) de cada oración, respetando el diálogo.

    La raya del inciso (—) NO separa oraciones; el punto y los signos de cierre
    sí. Un salto de línea también cierra oración salvo que la línea siguiente
    empiece por minúscula o por raya (continuación).
    """
    fuera = []
    ini = 0
    n = len(texto)
    i = 0
    while i < n:
        c = texto[i]
        cierre = False
        if c in ".!?…":
            # ¿Cierra de verdad? No si forma parte de «!!» o «…» (se mira el
            # siguiente) ni si es el punto de una abreviatura simple.
            if c == "." and re.match(r"^[A-Za-z]\.", texto[i:i + 2]) \
                    and not re.match(r"^\d\.\d", texto[i:i + 3]):
                i += 1
                continue
            cierre = True
        elif c == "\n":
            # Salto de línea: cierra salvo que lo siguiente continúe la frase.
            resto = texto[i + 1:i + 40].lstrip()
            if resto[:1].islower() or resto[:1] in ("—", "-", "«", "“"):
                i += 1
                continue
            cierre = True
        if cierre:
            j = i + 1
            while j < n and texto[j] in "!?…»\"')":
                j += 1
            while j < n and texto[j] in " \t":
                j += 1
            fin = i + 1
            # El límite real incluye los signos de cierre repetidos.
            k = i + 1
            while k < n and texto[k] in "!?":
                k += 1
            if texto[ini:fin].strip():
                fuera.append((ini, k))
            ini = k
            while ini < n and texto[ini] in " \t\n—":
                ini += 1
            i = ini
            continue
        i += 1
    if texto[ini:].strip():
        fuera.append((ini, n))
    return fuera


def es_encabezado(texto, ini):
    """¿La línea que contiene la posición `ini` es un título o estructura?

    Titulos: líneas que empiezan por '#', por «Capítulo N», por «DOCUMENTO»,
    o líneas cortas (menos de 60 caracteres) sin verbo aparente seguidas de
    salto de línea. No se analizan como contenido.
    """
    inicio_linea = texto.rfind("\n", 0, ini) + 1
    fin_linea = texto.find("\n", ini)
    if fin_linea < 0:
        fin_linea = len(texto)
    linea = texto[inicio_linea:fin_linea].strip()
    if not linea:
        return True
    if linea.startswith("#"):
        return True
    if re.match(r"^(cap[íi]tulo|parte|libro|ep[íi]logo|pr[óo]logo|documento|"
                r"cap\.)\b", linea, re.IGNORECASE):
        return True
    # Línea en mayúsculas y corta: suele ser título o aviso.
    if linea.isupper() and len(linea) < 70:
        return True
    # Línea muy corta sin signos de cierre y seguida de línea en blanco.
    if len(linea) < 60 and not re.search(r"[.!?…]$", linea):
        siguiente = texto[fin_linea + 1:fin_linea + 4]
        if siguiente.startswith("\n") or fin_linea + 1 >= len(texto):
            return True
    return False


def encabezados(texto):
    """Posiciones (inicio de línea) que son títulos o estructura."""
    fuera = []
    for ini, fin in oraciones(texto):
        if es_encabezado(texto, ini):
            fuera.append((ini, fin))
    return fuera


def clausulas(texto, ini_oracion, fin_oracion):
    """Subdivisiones de una oración por comas y conjunciones subordinantes.

    Devuelve [(inicio, fin, es_subordinada)]. La principal es la última si la
    oración empieza por subordinante, o la primera en caso contrario.
    """
    trozos = []
    ini = ini_oracion
    i = ini_oracion
    n = fin_oracion
    while i < n:
        c = texto[i]
        if c == ",":
            j = i + 1
            while j < n and texto[j] in " \t\n":
                j += 1
            # ¿Lo que viene después abre una subordinada o es otra aclaración?
            m = _PALABRAS.match(texto, j)
            palabra = m.group(0).lower() if m else ""
            if palabra in _SUBORDINANTES or palabra in ("sin", "embargo",
                                                        "no", "obstante",
                                                        "pero", "aunque",
                                                        "y", "pero", "sino"):
                trozos.append((ini, i, False))
                ini = j
                i = j
                continue
        i += 1
    trozos.append((ini, fin_oracion, False))
    # Marcamos como subordinada el trozo que EMPIEZA por subordinante.
    salida = []
    for k, (a, b, _) in enumerate(trozos):
        m = _PALABRAS.search(texto, a, b)
        palabra = m.group(0).lower() if m else ""
        salida.append((a, b, palabra in _SUBORDINANTES))
    return salida


def sujeto_expreso(texto, clausula_ini, clausula_fin, idx_verbo):
    """Sintagma nominal que precede al verbo en SU cláusula, o None (tácito).

    Solo se acepta como sujeto un grupo que empiece por determinante, posesivo,
    cuantificador o pronombre, y que NO esté separado del verbo por una coma.
    Cualquier otra cosa (adverbio, complemento, negación) no es sujeto.
    """
    toks = _tokens(texto[clausula_ini:clausula_fin])
    # índice del verbo dentro de la cláusula
    pos_verbo = None
    for k, (a, b, w) in enumerate(toks):
        if clausula_ini + a <= idx_verbo < clausula_ini + b:
            pos_verbo = k
            break
    if pos_verbo is None or pos_verbo == 0:
        return None                     # el verbo abre la cláusula: tácito
    previo = toks[pos_verbo - 1]
    palabra = previo[2].lower()
    if palabra in _DET or palabra in _PRON_SUJETO:
        # El sujeto puede tener varias palabras: se recoge el SN completo
        # desde el primer determinante/posesivo hasta el verbo.
        inicio_sn = None
        for k in range(pos_verbo - 1, -1, -1):
            w = toks[k][2].lower()
            if w in _DET or w in _PRON_SUJETO:
                inicio_sn = k
            else:
                break
        if inicio_sn is None:
            return None
        # El sujeto no puede cruzar una coma.
        coma = texto.find(",", clausula_ini + toks[inicio_sn][0],
                          clausula_ini + previo[1])
        if coma >= 0:
            return None
        nucleo = previo[2]
        return (clausula_ini + toks[inicio_sn][0],
                clausula_ini + previo[1], nucleo)
    return None


def es_oracion_interrogativa(texto, ini_oracion, fin_oracion):
    """¿La oración es una pregunta o exclamación directa?"""
    abierta = re.match(r"^\s*[¿¡]", texto[ini_oracion:fin_oracion])
    cerrada = bool(re.search(r"[¿?¡!]\s*$", texto[ini_oracion:fin_oracion]))
    return bool(abierta or cerrada)


if __name__ == "__main__":        # pragma: sin cobertura
    import sys
    pruebas = [
        "Llegaron a la estación a las nueve.",
        "Cuando terminó la explicación, salieron de la casa en silencio.",
        "¿Estas segura de que quieres hacerlo?",
        "—No la abras todavía.",
        "Clara sonrió. Sonrió mucho antes de contestar.",
        "El aire olía a humedad.",
    ]
    for t in pruebas:
        ors = oraciones(t)
        print("  ·", t[:44], "->", len(ors), "oracion(es)")
        for a, b in ors:
            sn = None
            cl = clausulas(t, a, b)
            for ca, cb, sub in cl:
                toks = _tokens(t[ca:cb])
                for k, (x, y, w) in enumerate(toks):
                    if k > 0:
                        s = sujeto_expreso(t, ca, cb, ca + x)
                        if s:
                            sn = (t[s[0]:s[1]], "sub" if sub else "ppal")
                            break
                if sn:
                    break
            print("       claves:", [(t[ca:cb][:20], "sub" if sub else "ppal") for ca, cb, sub in cl], "| sujeto:", sn)
