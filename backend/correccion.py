#!/usr/bin/env python3
"""Motores lingüísticos de la pestaña Corrección (v3.2.0).

Regla de oro: **PRECISIÓN**. Ante la duda, no se marca. Cada hallazgo nace con
su explicación, su propuesta concreta y el motivo contextual, y apunta al trozo
exacto de texto que le corresponde.

Estructura
----------
    léxico        diccionario con frecuencias (Zipf) por idioma: es la AUTORIDAD
                  para decidir si una palabra existe. Nunca se inventan palabras.
    ortografía    solo marca palabras inexistentes con un vecino claro y mucho
                  más frecuente (más los lusismos/catalanismos medidos). NO marca
                  «palabra desconocida»: una palabra rara no es un error.
    tildes        tu/tú, mi/mí, el/él, si/sí, se/sé, mas/más, esta/está,
                  sólo, infinitivos con tilde, interrogativas… siempre por contexto
    gramática     haber impersonal, concordancia (determinante-número, género,
                  sujeto-verbo, pronombre-verbo), dequeísmo, sino/si no,
                  conmigo, van a + infinitivo, tercera persona sin acentuar
    puntuación    espaciado, ¿/¡ de apertura, puntos suspensivos, vocativo, coma
                  ilegal, enumeración, subordinada inicial, conector adversativo,
                  comillas sin cierre, exclamativa sin signos, coma adverbio-
                  adjetivo, inciso coordinado
    repeticiones  palabra repetida sin más que palabras funcionales en medio,
                  protegiendo la anáfora literaria y el diálogo

Nada de listas de «palabras permitidas» para tapar falsos positivos: si una regla
yerra, se corrige la regla.
"""

import bisect
import copy
import gzip
import hashlib
import os
import re
import threading

import morfologia as lds_morfologia      # noqa: E402  (conjugación generada)
import sintaxis as lds_sintaxis          # noqa: E402  (oraciones y sujetos)
import capa_linguistica as lds_capa      # noqa: E402  (capa previa, v3.5.0)
try:
    import gramatica_ca as lds_gramatica_ca  # noqa: E402  (gramàtica ca)
except Exception:                        # pragma: sin cobertura
    lds_gramatica_ca = None
try:
    import gramatica_ar as lds_gramatica_ar  # noqa: E402  (àrab fuṣḥā)
except Exception:                        # pragma: sin cobertura
    lds_gramatica_ar = None

# Idiomas de alfabeto no latino sin reglas propias: aviso honesto,
# nunca falso limpio cayendo a castellano (26/12/2026).
_NO_LATINOS = {"he": "hebreo", "el": "griego", "cyr": "cirílico",
               "hy": "armenio", "ka": "georgiano", "hi": "devanagari",
               "th": "tailandés", "ko": "coreano", "ja": "japonés",
               "zh": "chino", "fa": "persa", "ur": "urdu"}


def _idioma_efectivo(texto, idioma, contexto):
    """Idioma que de verdad se revisa. Si el alfabeto dominante es
    árabe y el idioma pedido es latino (o automático), manda el
    texto: aplicar reglas del castellano a un texto árabe daba
    0 errores sin aviso. Igual con cualquier alfabeto no latino
    en automático."""
    alfabeto = getattr(contexto, "alfabeto", None)
    if alfabeto is None and contexto is None:
        try:
            alfabeto = lds_capa.alfabeto_dominante(texto)[0]
        except Exception:
            alfabeto = None
    if alfabeto == "ar" and idioma in (None, "es", "ca", "en", "gl"):
        return "ar"
    if alfabeto and idioma is None:
        return alfabeto
    if idioma is None and contexto is not None \
            and not contexto.idioma:
        # Automático sin señal (groenlandés, finés…): desconocido,
        # nunca castellano por defecto (26/12/2026).
        return "desconocido"
    return idioma or (contexto.idioma if contexto else None) or "es"

_RUTA_DATOS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "datos")
_IDIOMAS_LEXICO = ("es", "ca")
_UMBRAL_FRECUENTE = 3.0
# Un léxico real tiene decenas de miles de palabras. Por debajo de este
# umbral el archivo está ausente, vacío o truncado y la ortografía de
# palabras desconocidas NO se puede comprobar: hay que avisar, no callar
# (degradación silenciosa detectada con el epub real, 2026-12-22).
_LEXICO_MINIMO = 1000

_LEXICO = {}
_INDICE_DEL = {}
_LEXICO_MOTIVO = {}      # idioma -> None | "ausente" | "vacio"
_BLOQUEO = threading.Lock()
_LISTO = set()


def _cargar(idioma):
    if idioma in _LISTO:
        return
    with _BLOQUEO:
        if idioma in _LISTO:
            return
        palabras = {}
        motivo = None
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
            motivo = "ausente"
        if not palabras and motivo is None:
            motivo = "vacio"
        _LEXICO_MOTIVO[idioma] = motivo
        indice = {}
        for p, z in palabras.items():
            if z < _UMBRAL_FRECUENTE:
                continue
            indice.setdefault(p, []).append(p)
            for i in range(len(p)):
                indice.setdefault(p[:i] + p[i + 1:], []).append(p)
        _LEXICO[idioma] = palabras
        _INDICE_DEL[idioma] = indice
        _LISTO.add(idioma)


def lexico(idioma="es"):
    idioma = idioma if idioma in _IDIOMAS_LEXICO else "es"
    _cargar(idioma)
    return _LEXICO[idioma]


def frecuencia(palabra, idioma="es"):
    return lexico(idioma).get(palabra.lower(), 0.0)


def existe(palabra, idioma="es"):
    return palabra.lower() in lexico(idioma)


def estado_lexico(idioma="es"):
    """Estado real del léxico, para que la interfaz pueda avisar.

    Devuelve siempre el mismo contrato:
        {"idioma": "es", "disponible": bool, "palabras": int,
         "motivo": None | "ausente" | "vacio" | "insuficiente"}
    `disponible` es False si el archivo falta, está vacío o tiene tan
    pocas palabras que no puede ser el léxico de verdad.
    """
    idioma = idioma if idioma in _IDIOMAS_LEXICO else "es"
    _cargar(idioma)
    n = len(_LEXICO.get(idioma) or {})
    if n >= _LEXICO_MINIMO:
        motivo = None
    elif n == 0:
        motivo = _LEXICO_MOTIVO.get(idioma) or "vacio"
    else:
        motivo = "insuficiente"
    return {"idioma": idioma, "disponible": motivo is None,
            "palabras": n, "motivo": motivo}


def _aceptado(palabra, idioma):
    p = palabra.lower()
    if p in lexico(idioma):
        return True
    if "-" in p:
        return all(t in lexico(idioma) or len(t) <= 1 for t in p.split("-"))
    return False


# ── Recorrido del texto ───────────────────────────────────────────────────
def _palabras(texto):
    # À-ÖØ-öø-ÿ cubre también catalán (à è ï ò ç), francés e italiano:
    # sin eso «demà» se partía en «dem» y «gràcies» en «gr»+«cies», y
    # cualquier regla por palabras veía fragmentos, no palabras.
    return [(m.start(), m.end(), m.group(0))
            for m in re.finditer(r"[A-Za-zÀ-ÖØ-öø-ÿ]+", texto)]


def _inicio_frase(texto, pos):
    previo = texto[max(0, pos - 2):pos]
    return not re.search(r"[A-Za-zÀ-ÖØ-öø-ÿ0-9]", previo)


def _distancia(a, b, limite):
    if abs(len(a) - len(b)) > limite:
        return None
    previo = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        actual = [i]
        mejor = i
        for j, cb in enumerate(b, 1):
            coste = 0 if ca == cb else 1
            v = min(previo[j] + 1, actual[j - 1] + 1, previo[j - 1] + coste)
            actual.append(v)
            if v < mejor:
                mejor = v
        if mejor > limite:
            return None
        previo = actual
    return previo[-1] if previo[-1] <= limite else None


def _cercanos(palabra, idioma, distancia_max=1):
    indice = _INDICE_DEL.get(idioma) or {}
    clave = palabra.lower()
    posibles = set(indice.get(clave, ()))
    for i in range(len(clave)):
        posibles.update(indice.get(clave[:i] + clave[i + 1:], ()))
    return posibles


def _plural(palabra):
    if not palabra or palabra.endswith(("s", "x")):
        return None
    if palabra[-1] in "aeiouáéíóú":
        return palabra + "s"
    return palabra + "es"


def anadir(errores, texto, tipo, regla, offset, length, palabra, mensaje,
           motivo, reemplazo=None, sugerencias=None):
    errores.append({
        "tipo": tipo, "regla": regla,
        "offset": offset, "length": length, "palabra": palabra,
        "mensaje": mensaje, "motivo": motivo,
        "sugerencias": sugerencias if sugerencias is not None else [reemplazo],
        "reemplazo": reemplazo,
        "contexto": texto[max(0, offset - 45):offset + length + 45],
    })


_VERB_PLURAL_A_SING = {
    "son": "es", "tienen": "tiene", "empiezan": "empieza", "hacen": "hace",
    "dicen": "dice", "vienen": "viene", "pueden": "puede", "quieren": "quiere",
    "van": "va", "saben": "sabe", "fueron": "fue", "serán": "será",
    "estarán": "estará", "podrán": "podrá", "vendrán": "vendrá",
    "habrán": "habrá", "tendrán": "tendrá", "harán": "hará",
    "llegaron": "llegó", "dieron": "dio", "vieron": "vio", "supieron": "supo",
    "trajeron": "trajo", "creyeron": "creyó", "perdieron": "perdió",
    "salieron": "salió", "volvieron": "volvió", "comieron": "comió",
    "bebieron": "bebió", "cayeron": "cayó", "abrieron": "abrió",
}
_VERB_SING_A_PLURAL = {
    "es": "son", "está": "están", "tiene": "tienen", "empieza": "empiezan",
    "hace": "hacen", "dice": "dicen", "viene": "vienen", "puede": "pueden",
    "quiere": "quieren", "va": "van", "sabe": "saben", "fue": "fueron",
    "será": "serán", "dio": "dieron", "podrá": "podrán", "vendrá": "vendrán",
    "habrá": "habrán", "hará": "harán", "llegó": "llegaron", "dio": "dieron",
}
_NOSOTROS = {
    "va": "vamos", "van": "vamos", "es": "somos", "son": "somos",
    "está": "estamos", "están": "estamos", "tiene": "tenemos",
    "tienen": "tenemos", "puede": "podemos", "pueden": "podemos",
    "quiere": "queremos", "quieren": "queremos", "hace": "hacemos",
    "hacen": "hacemos", "dice": "decimos", "dicen": "decimos",
    "viene": "venimos", "vienen": "venimos", "sabe": "sabemos",
    "saben": "sabemos",
}
_PRIMERAS = {
    "tiene": "tengo", "quiere": "quiero", "sabe": "sé", "puede": "puedo",
    "va": "voy", "hace": "hago", "dice": "digo", "viene": "vengo",
    "está": "estoy", "es": "soy", "será": "seré", "tendrá": "tendré",
    "hará": "haré", "podrá": "podré", "vendrá": "vendré",
}
_DET_SING = ("el", "la", "un", "una", "mi", "tu", "su", "este", "esta",
             "ese", "esa", "aquel", "aquella", "alguna", "algún", "cada")
_DET_PLURAL = ("los", "las", "unos", "unas", "mis", "tus", "sus", "estos",
               "estas", "esos", "esas", "algunos", "algunas", "varios",
               "varias", "ambos", "ambas")
_DET_A_PLURAL = {
    "el": "los", "la": "las", "un": "unos", "una": "unas", "mi": "mis",
    "tu": "tus", "su": "sus", "este": "estos", "esta": "estas",
    "ese": "esos", "esa": "esas", "aquel": "aquellos", "aquella": "aquellas",
    "algún": "algunos", "alguna": "algunas",
}
# Formas verbales frecuentes: si lo que va DESPUÉS del candidato es otro verbo,
# el candidato no lo es («El equipo entero estaba»: «entero» es adjetivo).
_VERBOS_FRECUENTES = {
    "estaba", "estaban", "eran", "era", "había", "habían", "sería", "serían",
    "podría", "podrían", "tenía", "tenían", "hacía", "hacían", "decía",
    "decían", "iba", "iban", "venía", "venían", "quería", "querían", "sabía",
    "sabían", "dijo", "dijeron", "dije", "hizo", "hicieron", "puso",
    "pusieron", "vio", "vieron", "dio", "dieron", "fue", "fueron", "estuvo",
    "estuvieron", "hubo", "será", "serán", "estará", "estarán", "tendrá",
    "tendrán", "vendrá", "vendrán", "habrá", "habrán", "podrá", "podrán",
    "querrá", "querrán", "sabrá", "sabrán", "hará", "harán", "dirá", "dirán",
}

_PRONOMBRES_PLURAL = ("nosotros", "nosotras", "vosotros", "vosotras",
                      "ellos", "ellas", "ustedes")
_PRONOMBRES_SING = ("yo", "tú", "usted", "él", "ella")
_ENLACE = {"que", "quien", "quienes", "cuyo", "cuya", "de", "del", "en", "a",
           "al", "y", "o", "ni", "pero", "por", "para", "con", "sin", "sobre",
           "entre", "desde", "hasta", "como", "cuando", "donde", "si",
           "aunque", "no", "sí", "ya", "nunca", "también", "tampoco"}
_FUNCIONES = {"de", "y", "o", "a", "en", "la", "el", "lo", "los", "las", "se",
              "su", "un", "una", "mi", "tu", "que", "es", "al", "con",
              "por", "para", "ni", "le", "les", "me", "te", "nos", "os",
              "lo", "la", "los", "las", "del"}
_AUXILIARES = {"ha", "había", "han", "hemos", "habrá", "habiendo"}
_ACENTUADAS_VALIDAS = {
    "está", "están", "estás", "dé", "sé", "él", "mí", "tú", "sí", "aquí",
    "allí", "ahí", "así", "qué", "quién", "cuál", "cómo", "cuándo", "dónde",
    "cuánto", "jamás", "ánimo", "área", "árbol", "héroe", "máximo", "mínimo",
    "próximo", "último", "demás", "sólo", "más",
}


# ══════════════════════════════════════════════════════════════════════════
# 1. ORTOGRAFÍA
# ══════════════════════════════════════════════════════════════════════════
def ortografia(texto, idioma="es", contexto=None):
    errores = []
    _cargar(idioma)
    if not lexico(idioma):
        return errores
    vistas = set()
    _toks = _palabras(texto)
    for _k, (ini, fin, pal) in enumerate(_toks):
        clave = pal.lower()
        if clave in vistas or len(clave) < 4 or not clave.isalpha():
            continue
        vistas.add(clave)
        # Capa morfológica general: si la palabra es una forma flexionada
        # válida («olía», «abras», «llevarlo»), NUNCA se propone otra por
        # parecido ortográfico. Eso es lo que hacía «olía» → «hola»; ahora se
        # evita por morfología, no por una excepción.
        if contexto is not None and contexto.forma_valida(pal):
            continue
        aceptada = _aceptado(clave, idioma)
        mayus = pal[:1].isupper()
        # Forma verbal de 1.ª/2.ª persona («Yo cavo»): correcta, no se toca.
        if clave.endswith(("o", "io", "as", "aste", "iste")):
            anteriores = [t[2].lower() for t in _toks[max(0, _k - 2):_k]]
            if any(p in ("yo", "me", "te", "nos", "os", "tú") for p in anteriores):
                continue
        # Lusismo o catalanismo: la palabra EXISTE (arrastrada por otra lengua
        # romance) pero con poca frecuencia, y al lado hay una forma española
        # mucho más habitual que difiere en UNA letra.
        if aceptada and frecuencia(clave, idioma) < 3.5 \
                and not (mayus and not _inicio_frase(texto, ini)):
            vecinos = [(frecuencia(c, idioma), c)
                       for c in _cercanos(clave, idioma, 1)
                       if frecuencia(c, idioma) >= 3.0]
            if vecinos:
                previo = [_toks[_k - 1][2].lower()] if _k else []
                if previo and previo[0] in _AUXILIARES:
                    part = [v for v in vecinos
                            if v[1].endswith(("ado", "ido", "cho", "to", "so"))]
                    if part:
                        vecinos = part
                if lds_morfologia is not None:
                    acentuadas = set(
                        lds_morfologia.candidatas_acentuadas(clave))
                    con_tilde = [v for v in vecinos if v[1] in acentuadas]
                    if con_tilde:
                        vecinos = con_tilde
                mejor_frec, mejor = max(vecinos)
                if mejor_frec >= 2.0 * max(frecuencia(clave, idioma), 0.5):
                    anadir(errores, texto, "ortografía", "lusismo", ini,
                           fin - ini, pal,
                           "«%s» existe, pero la forma española habitual es "
                           "«%s»." % (pal, mejor),
                           "Es una forma tomada de otra lengua romance; en "
                           "castellano se escribe «%s»." % mejor,
                           reemplazo=mejor, sugerencias=[mejor])
                    continue
        if aceptada:
            continue
        if mayus and not _inicio_frase(texto, ini):
            continue                       # nombre propio: no se toca
        cands = []
        for cand in _cercanos(clave, idioma, 1):
            f = frecuencia(cand, idioma)
            if f >= (3.0 if mayus else 2.0):
                cands.append((f, cand))
        if mayus or True:
            previo = [_toks[_k - 1][2].lower()] if _k else []
            if previo and previo[0] in _AUXILIARES:
                part = [c for c in cands
                        if c[1].endswith(("ado", "ido", "cho", "to", "so"))]
                if part:
                    cands = part
        if not cands:
            continue                       # sin vecino claro: no es un error
        # Si alguna candidata es la misma palabra con una tilde («lexico» →
        # «léxico»), esa es la corrección: jamás otra palabra más frecuente que
        # no tenga que ver («mexico»).
        if lds_morfologia is not None:
            acentuadas = set(lds_morfologia.candidatas_acentuadas(clave))
            con_tilde = [c for c in cands if c[1] in acentuadas]
            if con_tilde:
                cands = con_tilde
        mejor_frec, mejor = max(cands)
        if mejor_frec < frecuencia(clave, idioma) + 1.0:
            continue
        forma = mejor[:1].upper() + mejor[1:] if mayus else mejor
        anadir(errores, texto, "ortografía", "ortografia", ini, fin - ini, pal,
               "«%s» no existe en español; la forma correcta es «%s»."
               % (pal, forma),
               "Difiere de «%s» en una sola letra y «%s» es mucho más "
               "frecuente en el uso real del idioma." % (pal, mejor),
               reemplazo=forma,
               sugerencias=[forma] + [c[1] for c in sorted(cands,
                                                           reverse=True)[1:3]])
    return errores


# ── Interrogativas indirectas (precisión ante todo) ──────────────────────
# La regla antigua disparaba con «no/se/sabe…» a 1-2 palabras de
# que/como/cuando/donde: en una novela real eso son 136 sugerencias falsas
# («No dijo que vendría» → «qué», «se coló como un ladrón» → «cómo»,
# «cuando estás con nosotros» → «cuándo»). Aceptarlas empeora el texto.
#
# Ahora solo se marca cuando hay un GOBERNANTE interrogativo real pegado
# al candidato (solo espacios entre medias, misma oración):
#   · preguntar / dime / cuéntame / explícame / averiguar / ignorar /
#     desconocer  → gobiernan todos los interrogativos;
#   · saber / entender / comprender / recordar / acordarse (de)
#     → gobiernan cómo/cuándo/dónde/quién/cuánto/cuál con guardas
#       (cuando tras entender/recordar afirmativo es temporal, no
#       interrogativo; «lo sabe cuando lo ve» tampoco);
#   · «que» es el caso peligroso (completivo «dijo que vendría»,
#     «quien sabe que vendrá»): solo se acentúa tras gobernante fuerte
#     o «no sé/sabes…» y solo ante infinitivo, sustantivo o verbo de
#     2.ª persona («No sé qué quieres», «Dime qué hora es»,
#     «Preguntó qué pasó»). Ante la duda, no se marca: se pierde
#     cobertura («Ignoro que pasó» no se toca si el contexto no es
#     inequívoco), nunca se propone un acento falso.
_ACENTO_INTERR = {"que": "qué", "quien": "quién", "como": "cómo",
                  "cuando": "cuándo", "donde": "dónde",
                  "cuanto": "cuánto", "cual": "cuál"}
_GOB_PREGUNTA = {
    # preguntar (sin «pregunta(s)» tras determinante: eso es sustantivo)
    "pregunto", "preguntas", "pregunta", "preguntamos", "preguntáis",
    "preguntan", "pregunté", "preguntaste", "preguntó", "preguntasteis",
    "preguntaron", "preguntaba", "preguntabas", "preguntábamos",
    "preguntaban", "preguntaré", "preguntarás", "preguntará",
    "preguntaremos", "preguntarán", "preguntaría", "preguntarías",
    "preguntaríamos", "preguntarían", "preguntando", "preguntado",
    "preguntada", "preguntar", "pregúntame", "pregúntale", "pregúntales",
    "preguntarme", "preguntarle", "preguntarles", "preguntadme",
    # imperativo de decir/contar/explicar: pedir que te lo digan
    "dime", "dígame", "decidme", "cuéntame", "cuénteme", "contadme",
    "explícame", "explíqueme", "explicadme",
    # averiguar / ignorar / desconocer: la subordinada solo puede ser
    # interrogativa («averigua dónde vive», «ignoro qué pasó»)
    "averiguo", "averiguas", "averigua", "averiguamos", "averiguáis",
    "averiguan", "averigüé", "averiguaste", "averiguó", "averiguaron",
    "averiguaba", "averiguaban", "averiguaré", "averiguará",
    "averiguando", "averiguado", "averiguar", "averíguame",
    "ignoro", "ignoras", "ignora", "ignoramos", "ignoráis", "ignoran",
    "ignoraba", "ignoraban", "ignoré", "ignoraste", "ignoró", "ignoraron",
    "ignorando", "ignorado", "ignorar",
    "desconozco", "desconoces", "desconoce", "desconocemos",
    "desconocéis", "desconocen", "desconocía", "desconocían", "desconocí",
    "desconociste", "desconoció", "desconocieron", "desconociendo",
    "desconocido", "desconocer",
}
_GOB_SABER = {
    "sé", "sabes", "sabe", "sabemos", "sabéis", "saben", "sabía",
    "sabías", "sabíamos", "sabían", "supe", "supiste", "supo",
    "supimos", "supisteis", "supieron", "sabré", "sabrás", "sabrá",
    "sabremos", "sabréis", "sabrán", "sabría", "sabrías", "sabríamos",
    "sabrían", "saber",
}
_GOB_ENTENDER = {
    "entiendo", "entiendes", "entiende", "entendemos", "entendéis",
    "entienden", "entendía", "entendías", "entendíamos", "entendían",
    "entendí", "entendiste", "entendió", "entendieron", "entenderé",
    "entenderá", "entendería", "entendiendo", "entendido", "entender",
    "comprendo", "comprendes", "comprende", "comprendemos",
    "comprendéis", "comprenden", "comprendía", "comprendían",
    "comprendí", "comprendiste", "comprendió", "comprendieron",
    "comprendiendo", "comprendido", "comprender",
    "recuerdo", "recuerdas", "recuerda", "recordamos", "recordáis",
    "recuerdan", "recordaba", "recordaban", "recordé", "recordaste",
    "recordó", "recordaron", "recordando", "recordado", "recordar",
    # acordarse (de): «no me acuerdo de dónde…»
    "acuerdo", "acuerdas", "acuerda", "acordamos", "acordáis",
    "acuerdan", "acordaba", "acordaban", "acordé", "acordaste",
    "acordó", "acordaron", "acordando", "acordado", "acordar",
    "acordarse",
}
_GOB_IMPERATIVO = {"dime", "dígame", "decidme", "cuéntame", "cuénteme",
                   "contadme", "explícame", "explíqueme", "explicadme",
                   "pregunta", "pregúntame", "pregúntale", "pregúntales",
                   "averigua", "averíguame"}
_GOB_DEPENDE = {"depende", "dependen", "dependía", "dependían",
                "dependió", "dependieron", "según"}
# Tras imperativo, subjuntivo = subordinada temporal/relativa, no
# interrogativa: «Dime cuando llegues», «Hazlo como quieras»,
# «Dime quien venga» no llevan tilde.
_SUBJUNTIVO = {
    "quiera", "quieras", "quieran", "pueda", "puedas", "puedan",
    "llegue", "llegues", "lleguen", "venga", "vengas", "vengan",
    "sea", "seas", "sean", "esté", "estés", "estén", "haya", "hayas",
    "hayan", "tenga", "tengas", "tengan", "diga", "digas", "digan",
    "haga", "hagas", "hagan", "salga", "salgas", "salgan", "termine",
    "termines", "terminen", "acabe", "acabes", "acaben", "empiece",
    "empieces", "empiecen", "vuelva", "vuelvas", "vuelvan", "vaya",
    "vayas", "vayan", "sepa", "sepas", "sepan", "vea", "veas", "vean",
    "dé", "des", "den", "esté", "quede", "quedes", "queden", "pase",
    "pases", "pasen", "ocurra", "suceda", "cueste", "valga", "sirva",
    "guste", "apetezca", "convenga", "toque", "caiga", "traiga",
    "ponga", "oiga", "conozca", "parezca", "merezca", "nazca",
}
# «como» comparativo: «como un ladrón», «como siempre», «como yo».
_COMO_COMPARATIVO = {
    "un", "una", "unos", "unas", "el", "este", "esta", "estos", "estas",
    "ese", "esa", "esos", "esas", "aquel", "aquella", "aquellos",
    "aquellas", "su", "mi", "tu", "mis", "tus", "sus", "siempre",
    "antes", "nunca", "ahora", "ayer", "hoy", "mañana", "bien", "mal",
    "mejor", "peor", "más", "menos", "tal", "si", "yo", "tú", "él",
    "ella", "usted", "nosotros", "nosotras", "vosotros", "vosotras",
    "ellos", "ellas", "ustedes", "después", "entonces", "allí", "aquí",
    "ahí", "nadie", "nada", "ninguno", "ninguna", "todo", "toda",
}
_CLITICOS = {"lo", "la", "los", "las", "le", "les", "me", "te", "se",
             "nos", "os"}
# Verbos finitos frecuentes: para distinguir «qué libro quieres»
# (sustantivo + verbo) de «que vendrá» (completivo) sin depender del
# léxico, que puede no estar cargado.
_VERBOS_FINITOS = {
    "es", "era", "fue", "son", "eran", "fueron", "está", "estaba",
    "están", "estaban", "hay", "había", "hubo", "tiene", "tenía",
    "tienen", "quiere", "quería", "quieren", "puede", "podía",
    "pueden", "hace", "hacía", "hacen", "dice", "decía", "dicen",
    "va", "iba", "van", "viene", "venía", "vienen", "vendrá",
    "llega", "llegó", "llegaba", "pasa", "pasó", "pasaba", "ocurre",
    "ocurrió", "sucede", "sucedió", "cuesta", "costó", "costaba",
    "vale", "valía", "significa", "significaba", "quiere", "busca",
    "buscaba", "necesita", "necesitaba", "espera", "esperaba",
    "mira", "miraba", "come", "comía", "bebe", "vive", "vivía",
    "sabe", "sabía", "conoce", "conocía", "trae", "trajo", "ve",
    "vio", "oye", "oyó", "da", "dio", "pone", "puso", "sale",
    "salió", "queda", "quedó", "parece", "parecía", "resulta",
    "importa", "gusta", "gustaba", "falta", "faltaba", "sobra",
    "empieza", "empezó", "termina", "terminó", "acaba", "acabó",
    "sigue", "seguía", "vuelve", "volvió", "entra", "entró",
    "habla", "habló", "piensa", "pensaba", "cree", "creía",
    "siente", "sentía", "lleva", "llevaba", "deja", "dejó",
    "toma", "tomó", "llama", "llamó", "sirve", "servía",
}
_VERBOS_2A = {
    "quieres", "tienes", "puedes", "haces", "dices", "vas", "eres",
    "estás", "piensas", "buscas", "necesitas", "esperas", "miras",
    "comes", "bebes", "vives", "sabes", "conoces", "traes", "ves",
    "oyes", "das", "pones", "sales", "vienes", "quieres", "prefieres",
    "sientes", "llevas", "dejas", "tomas", "llamas", "hablas",
    "llegas", "pasas", "quedas", "pareces", "empiezas", "terminas",
    "vuelves", "entras", "crees", "amas", "odias", "temes", "deseas",
}
_NO_VERBO_2A = {"mes", "tres", "interés", "francés", "inglés",
                "después", "además", "atrás", "quizás", "compás",
                "país", "raíz", "maíz", "lápiz", "nariz", "feliz",
                "capaz", "verdad", "ciudad", "edad", "mitad"}
_EVENTO_QUE = {"pasó", "ocurrió", "sucedió", "era", "fue", "es", "hay",
               "significa", "cuesta", "vale", "pasa", "ocurre", "sucede"}


def _como_comparativo(siguiente, siguiente2):
    """«como un ladrón / como siempre / como yo» no lleva tilde.

    Excepción: «como estas» al final o ante adverbio es el verbo
    («¿Cómo estás?»), no el demostrativo («como estas casas»).
    """
    if siguiente == "estas" and (siguiente2 is None or siguiente2 in (
            "después", "ahora", "hoy", "bien", "mal", "muy", "ya",
            "tan", "aquí", "allí", "ahí")):
        return False
    return siguiente in _COMO_COMPARATIVO


def _es_infinitivo(palabra):
    if not palabra or len(palabra) < 4:
        return False
    base = palabra
    for clitico in ("los", "las", "les", "lo", "la", "le", "me", "te",
                    "se", "nos", "os"):
        if base.endswith(clitico) and len(base) > len(clitico) + 3:
            base = base[:-len(clitico)]
            break
    return base.endswith(("ar", "er", "ir")) and len(base) >= 4


def _que_interrogativo(siguiente, siguiente2, gobernante_fuerte):
    """¿«que» + lo que sigue solo puede leerse como «qué»?

    Infinitivo («qué hacer»), sustantivo + verbo («qué hora es»,
    «qué libro quieres») y verbo de 2.ª persona en presente
    («qué quieres») sí. Verbo finito de 3.ª persona («que vendrá»,
    «que pasó» tras saber) es completivo o ambiguo: no se toca,
    salvo tras gobernante fuerte de pregunta («Preguntó qué pasó»).
    """
    if not siguiente or siguiente in ("si", "no"):
        return False
    if _es_infinitivo(siguiente):
        return True
    if siguiente in _VERBOS_2A:
        return True
    if (len(siguiente) >= 4 and siguiente.endswith(("as", "es"))
            and siguiente not in _NO_VERBO_2A
            and not siguiente.endswith(("rás", "réis"))):
        return True
    if gobernante_fuerte and siguiente in _EVENTO_QUE:
        return True
    # sustantivo + verbo: «qué hora es», «qué tren llega»
    if (len(siguiente) >= 3 and siguiente not in _VERBOS_FINITOS
            and siguiente not in _CLITICOS
            and siguiente not in _COMO_COMPARATIVO
            and siguiente not in ("que", "como", "cuando", "donde",
                                  "quien", "cuanto", "cual", "porque",
                                  "pero", "y", "o", "de", "en", "a",
                                  "con", "por", "para", "sin", "muy",
                                  "más", "menos", "tan", "ya", "no")
            and siguiente2 is not None
            and (siguiente2 in _VERBOS_FINITOS
                 or siguiente2 in _VERBOS_2A
                 or _es_infinitivo(siguiente2))):
        return True
    return False


# ══════════════════════════════════════════════════════════════════════════
# 2. TILDES CONTEXTUALES
# ══════════════════════════════════════════════════════════════════════════
def tildes(texto, idioma="es", _carga=True):
    errores = []
    # Estas reglas son del castellano. En catalán «com/quan/on/qui» no
    # llevan tilde en la interrogativa indirecta («No sé com ho va fer»)
    # y en inglés no hay nada que acentuar: aplicarlas sería inventar
    # errores en otra lengua.
    if idioma not in (None, "es"):
        return errores
    if _carga:
        _cargar(idioma or "es")
    pal = _palabras(texto)

    def antes(k, n=1):
        return pal[k - n][2].lower() if k - n >= 0 else None

    def despues(k, n=1):
        return pal[k + n][2].lower() if k + n < len(pal) else None

    def pegado(k1, k2):
        """Solo espacios entre el token k1 y el k2: nada de comas ni de
        puntos. Sin esto, «No. Que venga» o «—Dime. Como quieras»
        disparaban la regla a través del límite de oración."""
        if k1 < 0 or k2 >= len(pal) or k1 >= k2:
            return False
        return texto[pal[k1][1]:pal[k2][0]].strip(" \t") == ""

    def limites_oracion(pos):
        ini = max(texto.rfind(c, 0, pos) for c in ".!?…\n;") + 1
        fines = [texto.find(c, pos) for c in ".!?…\n;"]
        fines = [f for f in fines if f >= 0]
        return ini, (min(fines) if fines else len(texto))

    def contexto_pregunta(k):
        ini, fin = limites_oracion(pal[k][0])
        trozo = texto[ini:fin + 1]
        return "¿" in trozo or "?" in trozo

    def negado_antes(k_gob):
        for j in range(max(0, k_gob - 3), k_gob):
            if pal[j][2].lower() in ("no", "nunca", "jamás", "tampoco",
                                     "nadie", "ninguno", "ninguna", "ni") \
                    and pegado(j, k_gob) or (
                        pal[j][2].lower() in ("no", "nunca", "jamás",
                                              "tampoco", "nadie",
                                              "ninguno", "ninguna", "ni")
                        and j == k_gob - 1 and pegado(j, k_gob)):
                return True
            # «no lo sabe…», «nadie lo sabe…»: negación + clítico
            if pal[j][2].lower() in ("no", "nunca", "jamás", "tampoco",
                                     "nadie", "ninguno", "ninguna") \
                    and j == k_gob - 2 \
                    and pal[j + 1][2].lower() in _CLITICOS \
                    and pegado(j, j + 1) and pegado(j + 1, k_gob):
                return True
        return False

    def tipo_gobernante(k_gob):
        """'pregunta' | 'saber' | 'entender' | 'depende' | None."""
        if k_gob < 0:
            return None
        g = pal[k_gob][2].lower()
        # «la pregunta cuando…», «su cuenta como…»: sustantivo, no verbo.
        if g in ("pregunta", "preguntas", "saber") \
                and antes(k_gob) in ("el", "la", "los", "las", "un",
                                     "una", "este", "esta", "ese", "esa",
                                     "su", "mi", "tu"):
            return None
        if g in _GOB_PREGUNTA:
            return "pregunta"
        if g in _GOB_SABER:
            return "saber"
        if g == "se" and antes(k_gob) in ("no", "nunca", "jamás", "ya") \
                and pegado(k_gob - 1, k_gob):
            return "saber"          # «No se como…» = «No sé cómo…»
        if g in _GOB_ENTENDER:
            return "entender"
        if g in _GOB_DEPENDE:
            return "depende"
        return None

    def gobernante_de(k):
        """(tipo, índice del gobernante, con_preposicion) o (None, -1, False).

        Solo tres formas, todas pegadas al candidato:
          gobernante + candidato          «Dime como…», «No sé que…»
          gobernante + adverbio + cand.   «No sé muy bien como…»
          gobernante + preposición + cand «No sé con quien…»,
                                          «Depende de cuando…»
        """
        # gobernante + candidato
        if k >= 1 and pegado(k - 1, k):
            tipo = tipo_gobernante(k - 1)
            if tipo:
                return tipo, k - 1, False
        if k >= 2 and pegado(k - 2, k - 1) and pegado(k - 1, k):
            medio = pal[k - 1][2].lower()
            tipo = tipo_gobernante(k - 2)
            if tipo and medio in ("muy", "bien", "exactamente",
                                  "realmente", "todavía", "aún"):
                return tipo, k - 2, False
            if tipo and medio in ("con", "de", "a", "por", "para",
                                  "desde", "hasta", "en"):
                return tipo, k - 2, True
        return None, -1, False

    def interrogativa_indirecta(k, wl):
        tipo, k_gob, con_prep = gobernante_de(k)
        if not tipo:
            return False
        siguiente, siguiente2 = despues(k), despues(k, 2)
        if not siguiente:
            return False
        gob = pal[k_gob][2].lower()
        # «quiero saber que…» sí; «es importante saber que vendrá» no.
        quiero_saber = gob == "saber" and antes(k_gob) in (
            "quiero", "quieres", "quiere", "queremos", "queréis",
            "quieren", "necesito", "necesitas", "necesita",
            "necesitamos", "deseo", "desearía", "gustaría", "gustaria")
        fuerte = tipo == "pregunta" or quiero_saber
        negado = negado_antes(k_gob) or contexto_pregunta(k)
        # Tras imperativo, subjuntivo = temporal/relativa sin tilde.
        if gob in _GOB_IMPERATIVO and siguiente in _SUBJUNTIVO:
            return False
        if wl == "que":
            if tipo == "depende" or gob.startswith("acord") \
                    or gob in ("acuerdo", "acuerdas", "acuerda",
                               "acordamos", "acordáis", "acuerdan",
                               "acordaba", "acordaban", "acordé",
                               "acordaste", "acordó", "acordaron",
                               "acordando", "acordado"):
                return False        # «depende de que venga», completivo
            if con_prep:
                # «No sé de qué hablas», «Dime para qué sirve»:
                # con preposición el completivo es imposible.
                return siguiente not in ("si", "no")
            if fuerte:
                return _que_interrogativo(siguiente, siguiente2, True)
            if tipo == "saber" and negado:
                return _que_interrogativo(siguiente, siguiente2, False)
            return False            # «quien sabe que…», «Sé que vendrá»
        # cómo / cuándo / dónde / quién / cuánto / cuál
        if wl == "como" and _como_comparativo(siguiente, siguiente2):
            return False            # «como un ladrón», «como siempre»
        if wl in ("cuando", "cuanto") and siguiente in ("más", "menos"):
            return False            # «cuando más…», «cuanto más…»
        if wl == "quien" and siguiente in _COMO_COMPARATIVO:
            return False
        if tipo in ("pregunta", "depende"):
            return True
        if tipo == "saber":
            # «Él lo sabe cuando lo ve» (temporal) y «Lo sabe como lo
            # sabe todo» (comparativo): objeto clítico + afirmativo.
            if wl in ("cuando", "como") and not negado \
                    and antes(k_gob) in ("lo", "la", "los", "las"):
                return False
            return True
        # entender / comprender / recordar / acordarse
        if wl == "cuando" and not negado:
            return False            # «Recuerdo cuando era niño» temporal
        return True
    for k, (ini, fin, w) in enumerate(pal):
        wl = w.lower()
        # tu → tú
        if wl == "tu" and (despues(k) in set(_PRONOMBRES_SING) | {"no", "sí"}
                           or despues(k) in {"mismo", "misma", "mismos",
                                             "mismas"}):
            anadir(errores, texto, "gramática", "tu_tu", ini, fin - ini, w,
                   "«tu» es posesivo; aquí hace de pronombre personal: «tú».",
                   "Va junto a un sujeto o delante de una oración, función que "
                   "«tu» no puede desempeñar.",
                   reemplazo="tú", sugerencias=["tú"])
        # el → él
        if wl == "el" and antes(k) in {"y", "pero", "aunque", "que", "pues",
                                       "porque", "si", "o"} \
                and despues(k) in {"llegó", "llegaba", "vino", "dijo", "fue",
                                   "es", "está", "tiene", "hizo", "pudo",
                                   "quiso", "supo", "vio", "oyó", "trajo",
                                   "dio", "era", "había", "podía", "sabía",
                                   "quería", "hacía", "venía"}:
            anadir(errores, texto, "gramática", "el_el", ini, fin - ini, w,
                   "«el» es artículo; aquí hace de pronombre personal: «él».",
                   "Va entre una conjunción y un verbo en 3.ª persona: "
                   "posición de sujeto, donde «el» no tiene valor.",
                   reemplazo="él", sugerencias=["él"])
        # mi → mí
        if wl == "mi" and antes(k) in {"para", "a", "de", "por", "entre",
                                       "hasta", "según", "sin"} \
                and (despues(k) in set(_PRONOMBRES_SING)
                     or despues(k) in {"que", "no", "sí"}):
            anadir(errores, texto, "gramática", "mi_mi", ini, fin - ini, w,
                   "«mi» es posesivo; con valor de pronombre se escribe «mí».",
                   "Va detrás de preposición y delante de una oración: "
                   "función de complemento, que exige «mí».",
                   reemplazo="mí", sugerencias=["mí"])
        # se → sé (pegado por los dos lados: «No, se que…» entre comas
        # puede ser otra cosa y no se toca)
        if wl == "se" and despues(k) in {"que", "quien", "como", "cuando",
                                         "donde", "cuanto", "cual",
                                         "porque", "de", "con", "por",
                                         "para", "a", "desde", "hasta"} \
                and antes(k) in {"no", "nunca", "jamás", "ya"} \
                and pegado(k - 1, k) and pegado(k, k + 1):
            anadir(errores, texto, "gramática", "se_se", ini, fin - ini, w,
                   "«No sé» es el verbo saber: lleva tilde («sé»).",
                   "Detrás de una negación y ante un interrogativo indirecto, "
                   "la forma es el verbo «saber».",
                   reemplazo="sé", sugerencias=["sé"])
        # mas → más
        if wl == "mas" and any(antes(k, i) in {"no", "ni", "nunca", "jamás"}
                               for i in range(1, 4)):
            anadir(errores, texto, "gramática", "mas_mas", ini, fin - ini, w,
                   "«mas» es conjunción culta equivalente a «pero»; aquí "
                   "indica cantidad: «más».",
                   "Cierra una cláusula negativa con sentido de cantidad.",
                   reemplazo="más", sugerencias=["más"])
        # esta → está
        if wl == "esta" and despues(k) in {"bastante", "muy", "todo", "toda",
                                           "ya", "aún", "aquí", "allí", "ahí",
                                           "bien", "mal", "listo", "lista",
                                           "claro", "clara", "seguro", "segura",
                                           "hecho", "hecha", "rotundo",
                                           "roto", "lleno", "llena", "vacío",
                                           "vacía"}:
            anadir(errores, texto, "gramática", "esta_esta", ini, fin - ini, w,
                   "«esta» es demostrativo; el verbo es «está».",
                   "Va seguida de adverbio o participio: posición que ocupa el "
                   "verbo «estar», no el demostrativo.",
                   reemplazo="Está" if w[:1].isupper() else "está",
                   sugerencias=["está"])
        # has → haz
        if wl == "has" and despues(k) in {"lo", "la", "los", "las", "como"} \
                and (despues(k, 2) in {"que", "y"} or despues(k) == "lo"):
            anadir(errores, texto, "gramática", "has_haz", ini, fin - ini, w,
                   "«has» es el verbo haber; aquí corresponde el imperativo "
                   "«haz».",
                   "La construcción «has lo que…» exige el imperativo de "
                   "«hacer», no el presente de «haber».",
                   reemplazo="Haz" if w[:1].isupper() else "haz",
                   sugerencias=["haz"])
        # sólo → solo
        if wl == "sólo":
            anadir(errores, texto, "ortografía", "solo", ini, fin - ini, w,
                   "La RAE eliminó la tilde de «solo» también con el sentido "
                   "de «solamente» (2010).",
                   "Norma ortográfica vigente de la RAE.",
                   reemplazo="solo" if not w[:1].isupper() else "Solo",
                   sugerencias=["solo"])
        # dió → dio
        if wl == "dió":
            anadir(errores, texto, "ortografía", "dio", ini, fin - ini, w,
                   "El verbo «dar» en pasado es «dio», sin tilde.",
                   "Forma verbal que no lleva tilde diacrítica.",
                   reemplazo="dio", sugerencias=["dio"])
        # Infinitivo con tilde (tomá → tomar), sin tocar las acentuadas válidas
        if re.fullmatch(r"[a-záéíóúñ]+[áéó]", wl) and len(wl) >= 4 \
                and wl not in _ACENTUADAS_VALIDAS \
                and frecuencia(wl, idioma) <= 3.5:
            base = wl[:-1] + {"á": "ar", "é": "er", "ó": "ir"}[wl[-1]]
            if existe(base, idioma) and frecuencia(base, idioma) >= 3.0:
                anadir(errores, texto, "ortografía", "infinitivo_tilde",
                       ini, fin - ini, w,
                       "«%s» no es un infinitivo: acaban en -ar, -er o -ir "
                       "(«%s»)." % (w, base),
                       "Se ha puesto tilde sobre la vocal final de un "
                       "infinitivo, que no la lleva.",
                       reemplazo=base, sugerencias=[base])
        # ¿como…? → ¿Cómo…? (y sin «¿»: «Como estas?» — la apertura la
        # propone puntuación y ambas correcciones se aplican juntas).
        # Solo al principio de la pregunta y con las mismas guardas que
        # la indirecta: «¿Como un niño?», «¿Cuando llegues?» y
        # «¿Que venga yo?» no llevan tilde.
        if wl in _ACENTO_INTERR:
            previo = texto[:ini].rstrip(" \t")
            ini_or, fin_or = limites_oracion(ini)
            trozo = texto[ini_or:fin_or + 1]
            abre = previo.endswith(("¿", "¡")) or (
                (not previo or previo[-1] in ".!?…\n—–-«“\"(:;")
                and ("?" in trozo or "!" in trozo))
            if abre:
                siguiente, siguiente2 = despues(k), despues(k, 2)
                vale = bool(siguiente) and siguiente not in _SUBJUNTIVO
                if wl == "como" and _como_comparativo(siguiente, siguiente2):
                    vale = False
                if wl in ("cuando", "cuanto") \
                        and siguiente in ("más", "menos"):
                    vale = False
                if wl == "que":
                    vale = _que_interrogativo(siguiente, siguiente2, True)
                if vale:
                    acento = _ACENTO_INTERR[wl]
                    forma = (acento[:1].upper() + acento[1:]
                             if w[:1].isupper() else acento)
                    anadir(errores, texto, "gramática",
                           "interrogativa_directa", ini, fin - ini, w,
                           "Interrogativa o exclamativa directa: "
                           "«%s» lleva tilde." % forma,
                           "La oración es una pregunta o una exclamación "
                           "y el interrogativo lleva tilde.",
                           reemplazo=forma, sugerencias=[forma])
        # estas → estás tras interrogativo
        _pregunta = texto[max(0, ini - 2):ini].endswith("¿") \
            or antes(k) in {"como", "qué", "cuándo", "dónde", "cuánto", "quién"}
        if wl == "estas" and _pregunta:
            anadir(errores, texto, "gramática", "estas_estas", ini, fin - ini, w,
                   "Interrogativa: el verbo es «estás».",
                   "Detrás de un interrogativo, «estas» solo puede ser el "
                   "verbo «estar», que lleva tilde.",
                   reemplazo="estás", sugerencias=["estás"])
        # porqué → por qué (sin el gatillo «no» a secas: «dijo que no,
        # porqué…» no es un interrogativo indirecto)
        if wl == "porqué" and pegado(k - 1, k) and (
                tipo_gobernante(k - 1) in ("pregunta", "saber", "entender")
                or antes(k) in {"entiendo", "comprendo"}):
            anadir(errores, texto, "gramática", "porque_por_que", ini,
                   fin - ini, w,
                   "Interrogativo indirecto: «por qué».",
                   "La oración depende de un verbo de entendimiento; la "
                   "conjunción se escribe separada y con tilde.",
                   reemplazo="por qué", sugerencias=["por qué"])
        # quien dentro de pregunta directa, no inicial:
        # «¿Y tú quien eres?» → «quién» (26/12/2026).
        if wl == "quien" and contexto_pregunta(k) \
                and despues(k) in ("eres", "es", "era", "fue", "viene",
                                   "vino", "llega", "llegó", "habla",
                                   "habló", "dijo", "quiere", "puede"):
            anadir(errores, texto, "gramática", "interrogativa_directa",
                   ini, fin - ini, w,
                   "Pregunta directa: «quién» lleva tilde.",
                   "Dentro de una interrogación, «quien» es "
                   "interrogativo y se acentúa.",
                   reemplazo="quién", sugerencias=["quién"])
        # Interrogativas indirectas: qué, quién, cómo… Solo con
        # gobernante interrogativo real pegado al candidato (ver
        # interrogativa_indirecta arriba). «porque» no entra: su caso
        # es «por qué», dos palabras, y lo cubre porque_por_que.
        if wl in _ACENTO_INTERR and interrogativa_indirecta(k, wl):
            acento = _ACENTO_INTERR[wl]
            forma = (acento[:1].upper() + acento[1:]
                     if w[:1].isupper() else acento)
            anadir(errores, texto, "gramática", "interrogativa_indirecta",
                   ini, fin - ini, w,
                   "Interrogativo indirecto: «%s»." % forma,
                   "La oración depende de un verbo de pregunta o de "
                   "entendimiento pegado al interrogativo, que exige la "
                   "tilde.",
                   reemplazo=forma, sugerencias=[forma])
    return errores


# ══════════════════════════════════════════════════════════════════════════
# 2bis. MORFOLOGÍA: tildes que faltan
# ══════════════════════════════════════════════════════════════════════════
def tildes_faltantes(texto, idioma="es"):
    """Tildes ausentes resueltas por MORFOLOGÍA, no por frecuencia.

    «actua» → «actúa» porque «actua» no es ninguna forma válida del verbo
    «actuar» (la 3.ª persona es «actúa»); «practica» no se toca porque SÍ es
    forma válida de «practicar». Ver backend/morfologia.py.
    """
    errores = []
    vistos = set()
    for ini, fin, w in _palabras(texto):
        p = w.lower()
        if p in vistos or len(p) < 4 or not p.isalpha() or w.isupper():
            continue
        vistos.add(p)
        # Nombre propio (mayúscula que no abre oración) o inicio de frase: no
        # se toca salvo que la forma sea claramente errónea.
        if w[:1].isupper() and not _inicio_frase(texto, ini):
            continue
        corr = lds_morfologia.tilde_faltante(p, idioma)
        if not corr:
            continue
        forma = corr[:1].upper() + corr[1:] if w[:1].isupper() else corr
        anadir(errores, texto, "ortografía", "tilde_faltante", ini, fin - ini, w,
               "Falta la tilde: «%s» debe escribirse «%s»." % (w, forma),
               "«%s» no es una forma válida del español (se ha comprobado "
               "contra la conjugación verbal y el léxico); la forma correcta "
               "lleva tilde." % p,
               reemplazo=forma, sugerencias=[forma])
    return errores


# ══════════════════════════════════════════════════════════════════════════
# 3. GRAMÁTICA Y CONCORDANCIA
# ══════════════════════════════════════════════════════════════════════════
def gramatica(texto, idioma="es"):
    errores = []
    _cargar(idioma)
    toks = _palabras(texto)

    # ── haber impersonal ──
    for m in re.finditer(r"\b(hubieron|habían|habrán|habrían|hayan)\s+"
                         r"(muchas|muchos|varias|varios|pocos|pocas|dos|tres|"
                         r"cuatro|cinco|seis|diez|veinte|cien|cientos|miles|"
                         r"decenas|montones|ambas|ambos)\b", texto,
                         re.IGNORECASE):
        forma = m.group(1).lower()
        correcta = {"hubieron": "hubo", "habían": "había", "habrán": "habrá",
                    "habrían": "habría", "hayan": "haya"}[forma]
        anadir(errores, texto, "gramática", "haber_impersonal", m.start(),
               m.end() - m.start(), m.group(1),
               "«%s» es impersonal: se usa en singular («%s %s»)."
               % (m.group(1), correcta, m.group(2)),
               "El verbo «haber» con valor de existencia no tiene sujeto, así "
               "que no concuerda en plural con lo que viene detrás.",
               reemplazo=correcta + " " + m.group(2),
               sugerencias=[correcta + " " + m.group(2)])

    # ── Haber impersonal en perfecto: «han habido» → «ha habido» ──
    for m in re.finditer(r"\b(han|habemos)\s+(habido)\b", texto,
                         re.IGNORECASE):
        anadir(errores, texto, "gramática", "haber_impersonal_perfecto",
               m.start(), m.end() - m.start(), m.group(0),
               "«%s habido» es impersonal: «ha habido»." % m.group(1),
               "El verbo «haber» con valor de existencia no tiene sujeto, así "
               "que se usa en singular también en las formas compuestas.",
               reemplazo="ha habido", sugerencias=["ha habido"])

    # ── Número + nombre en singular («512 token» → «512 tokens») ──
    for m in re.finditer(r"\b(\d{2,})\s+([a-záéíóúüñ]{3,})\b", texto):
        numero, nombre = m.group(1), m.group(2)
        nl = nombre.lower()
        if nl.endswith(("s", "x")) or not nl.isalpha():
            continue
        candidatas = [p for p in (_plural(nl), nl + "s") if p and existe(p, idioma)]
        if not candidatas:
            continue
        plural = max(candidatas, key=lambda p: frecuencia(p, idioma))
        cand = plural if nombre.islower() else plural.capitalize()
        anadir(errores, texto, "gramática", "numero_nombre_plural",
               m.start(2), len(nombre), nombre,
               "Concordancia: «%s %s» → «%s %s»."
               % (numero, nombre, numero, cand),
               "Un número mayor que uno pide el nombre en plural.",
               reemplazo=cand, sugerencias=[cand])

    # ── concordancia determinante + nombre ──
    for k, (ini, fin, det) in enumerate(toks):
        dl = det.lower()
        if dl not in _DET_PLURAL + _DET_SING:
            continue
        if k + 1 >= len(toks):
            continue
        ini2, fin2, sus = toks[k + 1]
        sl = sus.lower()
        if sl in _ENLACE or not sl.isalpha() or len(sl) < 3:
            continue
        # Determinante PLURAL + nombre singular («Las casa» → «Las casas»).
        # Aquí NO se excluyen las formas verbales: «casa» también es verbo
        # («él casa») y sin embargo «Las casa» es incorrecto. El filtro de
        # verbos solo tenía sentido con determinante SINGULAR («No la abras»:
        # «abras» es verbo, no un nombre al que faltase la s).
        if dl in _DET_PLURAL and not sl.endswith(("s", "x")):
            plural = _plural(sl)
            if plural and existe(plural, idioma) \
                    and frecuencia(plural, idioma) >= frecuencia(sl, idioma) - 1.0:
                cand = plural if sus.islower() else plural.capitalize()
                anadir(errores, texto, "gramática", "conc_numero_det",
                       ini, fin2 - ini, det + " " + sus,
                       "Concordancia: «%s %s» → «%s %s»." % (det, sus, det, cand),
                       "El determinante está en plural y el nombre en "
                       "singular; la forma plural existe y es habitual.",
                       reemplazo=det + " " + cand, sugerencias=[det + " " + cand])
        if dl in _DET_SING and sl.endswith(("es", "s")) \
                and sl not in (lds_morfologia.formas_verbales(idioma)
                               if lds_morfologia else ()):
            raiz = (sl[:-3] + "z") if sl.endswith("ces") else \
                (sl[:-2] if sl.endswith("es") else sl[:-1])
            if len(raiz) >= 3 and existe(raiz, idioma) \
                    and frecuencia(raiz, idioma) >= 2.5 \
                    and frecuencia(raiz, idioma) >= frecuencia(sl, idioma) - 0.3:
                det_plural = _DET_A_PLURAL.get(dl)
                if det_plural:
                    reemp = det_plural + " " + sus
                    razon = ("El nombre está en plural, así que el determinante "
                             "también: «%s»." % det_plural)
                else:
                    cand = raiz if sus.islower() else raiz.capitalize()
                    reemp = det + " " + cand
                    razon = ("El determinante está en singular y el nombre en "
                             "plural; la forma singular «%s» es la habitual."
                             % raiz)
                anadir(errores, texto, "gramática", "conc_numero_sing",
                       ini, fin2 - ini, det + " " + sus,
                       "Concordancia: «%s %s» → «%s»." % (det, sus, reemp),
                       razon, reemplazo=reemp, sugerencias=[reemp])
    # ── concordancia sujeto-verbo ──
    # Límites de oración calculados UNA vez: comparar posiciones contra ellos
    # es O(1), mientras que llamar a oraciones() por token era O(n²).
    _limites = lds_sintaxis.oraciones(texto) if lds_sintaxis else []

    _inicios = [a for a, _b in _limites]

    def _oracion_en(pos):
        i = bisect.bisect_right(_inicios, pos) - 1
        if i < 0:
            return None
        a, b = _limites[i]
        return (a, b) if a <= pos < b else None

    def _misma_oracion(p1, p2):
        if not _limites:
            return True
        o1, o2 = _oracion_en(p1), _oracion_en(p2)
        return o1 is not None and o1 == o2

    # El sujeto debe ir en la MISMA cláusula que el verbo: si hay una coma
    # entre medias, lo que precede es un complemento o el sujeto de una
    # subordinada, y no se puede imponer el número ("Llegaron a la estación").
    for k in range(len(toks) - 2):
        ini, fin, w = toks[k]
        wl = w.lower()
        w2, w3 = toks[k + 1][2], toks[k + 2][2]
        w2l, w3l = w2.lower(), w3.lower()
        ini3, fin3 = toks[k + 2][0], toks[k + 2][1]
        if w2l in ("no", "sí", "ya", "nunca", "también", "tampoco") \
                and k + 3 < len(toks):
            w2l = toks[k + 2][2].lower()
            w3l = toks[k + 3][2].lower()
            ini3, fin3 = toks[k + 3][0], toks[k + 3][1]
        if wl not in _DET_PLURAL + _DET_SING + _PRONOMBRES_SING \
                + _PRONOMBRES_PLURAL:
            continue
        # Un sintagma preposicional no és el subjecte: «Por la tarde
        # pueden aparecer nubes» (subjecte posverbal «nubes») no és
        # «la tarde pueden». Fals positiu mesurat 23/12/2026.
        if k > 0 and toks[k - 1][2].lower() in (
                "por", "en", "a", "de", "con", "sin", "para", "hasta",
                "desde", "entre", "sobre", "tras", "ante", "bajo",
                "hacia", "según", "durante", "mediante"):
            continue
        if w2l in _ENLACE:
            continue
        # Sin coma entre el sujeto y el verbo: si la hay, lo que precede es un
        # complemento o el sujeto de la subordinada («Cuando terminó la
        # explicación, salieron…»: el sujeto de «salieron» es tácito).
        if lds_sintaxis and texto.find(",", ini, ini3) >= 0:
            continue
        # Y en la MISMA ORACIÓN: si el «sujeto» está en la línea de arriba (un
        # título, un encabezado), no es el sujeto de este verbo.
        if lds_sintaxis and not _misma_oracion(ini, ini3):
            continue
        _pred_plural = False
        if w3l in ("es", "era", "fue"):
            _sig = [t[2].lower() for t in toks[k + 3:k + 6]]
            _pred_plural = bool(_sig) and (
                _sig[0].endswith("s") and len(_sig[0]) > 3
                or (_sig[0] in ("muy", "más", "tan")
                    and len(_sig) > 1 and _sig[1].endswith("s")))
        if (wl in _PRONOMBRES_PLURAL or wl in _DET_PLURAL) \
                and w3l in _VERB_SING_A_PLURAL \
                and (w3l not in ("es", "era", "fue") or _pred_plural):
            suger = _VERB_SING_A_PLURAL[w3l]
            anadir(errores, texto, "gramática", "conc_sujeto_verbo", ini3,
                   fin3 - ini3, w3,
                   "Concordancia: el sujeto es plural y el verbo va en "
                   "singular («%s»)." % suger,
                   "«%s %s» pide verbo en plural; «%s» está en singular."
                   % (w, w2, w3), reemplazo=suger, sugerencias=[suger])
        if lds_sintaxis and texto.find(",", ini, ini3) >= 0:
            continue
        if lds_sintaxis and not _misma_oracion(ini, ini3):
            continue
        if wl in _DET_SING + _PRONOMBRES_SING and w3l in _VERB_PLURAL_A_SING:
            suger = _VERB_PLURAL_A_SING[w3l]
            if suger in ("es", "fue"):
                continue
            anadir(errores, texto, "gramática", "conc_sujeto_verbo", ini3,
                   fin3 - ini3, w3,
                   "Concordancia: el sujeto es singular y el verbo va en "
                   "plural («%s»)." % suger,
                   "«%s %s» pide verbo en singular; «%s» está en plural."
                   % (w, w2, w3), reemplazo=suger, sugerencias=[suger])

    # ── concordancia con «nosotros» y primera persona ──
    for k in range(len(toks) - 1):
        ini, fin, w = toks[k]
        ini2, fin2, w2 = toks[k + 1]
        wl, w2l = w.lower(), w2.lower()
        if w2l in ("no", "sí", "ya", "nunca", "también", "tampoco") \
                and k + 2 < len(toks):
            ini2, fin2, w2 = toks[k + 2]
            w2l = w2.lower()
        if wl in ("nosotros", "nosotras") and w2l in _NOSOTROS:
            suger = _NOSOTROS[w2l]
            anadir(errores, texto, "gramática", "conc_pronombre_verbo",
                   ini2, fin2 - ini2, w2,
                   "Concordancia: con «%s» el verbo va en primera persona del "
                   "plural («%s»)." % (w, suger),
                   "El sujeto es «%s», que exige la primera persona del plural."
                   % w, reemplazo=suger, sugerencias=[suger])
        if wl == "yo" and w2l in _PRIMERAS:
            suger = _PRIMERAS[w2l]
            anadir(errores, texto, "gramática", "conc_pronombre_verbo",
                   ini2, fin2 - ini2, w2,
                   "Concordancia: con «yo» el verbo va en primera persona del "
                   "singular («%s»)." % suger,
                   "El sujeto es «yo», así que la forma verbal debe ser la "
                   "primera del singular.", reemplazo=suger, sugerencias=[suger])

    # ── tercera persona sin acentuar («Mi hermana cavo» → «cavó») ──
    for k in range(1, len(toks)):
        ini, fin, w = toks[k]
        wl = w.lower()
        if not (wl.endswith("o") or wl.endswith("io")) or len(wl) < 4:
            continue
        if wl.endswith(("como", "todo", "modo", "loco", "poco", "fuego",
                        "luego", "sitio", "marco", "puerto", "campo")):
            continue
        previos = [x[2] for x in toks[max(0, k - 3):k]]
        bajas = [p.lower() for p in previos]
        if any(p in ("yo", "me", "te", "nos", "os", "nosotros", "nosotras")
               for p in bajas):
            continue
        if bajas and bajas[-1] in _DET_SING + _DET_PLURAL \
                and bajas[-1] not in ("la", "lo"):
            continue  # «algún registro antiguo»: sustantivo, no verbo
        tercera = any(p in _DET_SING or p in ("él", "ella", "usted",
                                              "le", "les", "lo", "la",
                                              "se")
                      for p in bajas)
        propio = any(x[2][:1].isupper() and not _inicio_frase(texto, x[0])
                     for x in toks[max(0, k - 3):k])
        if not (tercera or propio):
            continue
        candido = (wl[:-2] + "ió") if wl.endswith("io") else (wl[:-1] + "ó")
        # Después debe venir un COMPLEMENTO (determinante o nombre), no otro
        # verbo: «Mi hermana cavo un hoyo» (sí) frente a «El equipo entero
        # estaba» (no: «entero» es adjetivo y «estaba», verbo).
        bruto = toks[k + 1][2] if k + 1 < len(toks) else ""
        siguiente = bruto.lower()
        if siguiente in _VERB_SING_A_PLURAL or siguiente in _VERB_PLURAL_A_SING \
                or siguiente in _VERBOS_FRECUENTES:
            continue
        # El complemento es un determinante o un nombre EN MINÚSCULA: si viene
        # en mayúscula es un nombre propio y la oración ya ha Cambiado de sujeto.
        if not (siguiente in _DET_SING + _DET_PLURAL + ("al", "del")
                or (bruto.isalpha() and bruto.islower()
                    and siguiente not in _ENLACE
                    and frecuencia(siguiente, idioma) >= 2.5)):
            continue
        if existe(candido, idioma) \
                and frecuencia(candido, idioma) >= frecuencia(wl, idioma) - 1.0:
            anadir(errores, texto, "gramática", "tilde_verbal_tercera", ini,
                   fin - ini, w,
                   "El verbo es de tercera persona y lleva tilde: «%s»."
                   % candido,
                   "El sujeto que viene antes es tercera persona del singular; "
                   "la forma verbal correcta se acentúa en la última vocal.",
                   reemplazo=candido, sugerencias=[candido])

    # ── dequeísmo ──
    for m in re.finditer(r"\b(dije|dijo|dijeron|dijimos|creo|crees|cree|"
                         r"creemos|creen|creí|pensé|pienso|piensa|piensan|"
                         r"opino|opina|supongo|supone|comprendo|entiendo|"
                         r"entiende|aseguró|afirmó|declaró|considero)\s+"
                         r"(de\s+que)\b", texto, re.IGNORECASE):
        anadir(errores, texto, "gramática", "dequeismo", m.start(2),
               len("de que"), "de que",
               "Dequeísmo: se escribe «%s que», sin preposición." % m.group(1),
               "«%s» es un verbo de entendimiento o de lengua: su subordinada "
               "va introducida directamente por «que»." % m.group(1).lower(),
               reemplazo="que", sugerencias=["que"])

    # ── sino / si no ──
    for m in re.finditer(r",\s*si\s+no\s+que\b", texto, re.IGNORECASE):
        anadir(errores, texto, "gramática", "sino_si_no", m.start() + 1,
               m.end() - m.start() - 1, "si no",
               "Adversativa: se escribe junto, «sino que».",
               "Tras una negación y coma, la conjunción correcta es «sino».",
               reemplazo=" sino que", sugerencias=["sino que"])

    # ── conmigo ──
    for m in re.finditer(r"\bcon\s+migo\b", texto, re.IGNORECASE):
        anadir(errores, texto, "gramática", "conmigo", m.start(),
               m.end() - m.start(), m.group(0),
               "Forma pronominal: «conmigo», en una sola palabra.",
               "La preposición «con» y el pronombre «migo» se escriben unidos.",
               reemplazo="conmigo", sugerencias=["conmigo"])

    # ── «el publico» sustantivo → «público» (verbo sería «yo publico») ──
    for m in re.finditer(r"\b(el|la|un|una|del|al)\s+(publico)\b",
                         texto, re.IGNORECASE):
        anadir(errores, texto, "ortografía", "tilde_faltante",
               m.start(2), len(m.group(2)), m.group(2),
               "Sustantivo: «público» lleva tilde.",
               "Tras artículo es sustantivo/adjetivo esdrújulo, no la "
               "forma verbal «publico».",
               reemplazo="público", sugerencias=["público"])
    # ── «aver si» → «a ver si» ──
    for m in re.finditer(r"\b(aver)\s+(si)\b", texto, re.IGNORECASE):
        anadir(errores, texto, "ortografía", "a_ver",
               m.start(1), len(m.group(1)), m.group(1),
               "«A ver si…»: preposición y verbo separados.",
               "«Aver» no existe; la locución es «a ver».",
               reemplazo="a ver", sugerencias=["a ver"])

    # ── debía de + infinitivo (obligación: «debía hacer») ──
    for m in re.finditer(r"\b(debía|debías|debíamos|debían)\s+(de)\s+"
                         r"([a-záéíóúüñ]+(?:ar|er|ir))\b",
                         texto, re.IGNORECASE):
        anadir(errores, texto, "gramática", "deber_de", m.start(2),
               len("de") + 1, "de",
               "Obligación: «%s %s», sin «de» («deber de» es "
               "probabilidad)." % (m.group(1), m.group(3)),
               "«Deber de» expresa probabilidad; la obligación en "
               "pasado va sin preposición.",
               reemplazo="", sugerencias=["(suprimir «de»)"])
    # ── se acercó + determinante: falta la «a» de acercarse ──
    for m in re.finditer(r"\b(se\s+acercó|se\s+acerca|se\s+acercaron|"
                         r"se\s+acercaba)\s+(la|el|los|las|una|un)\b",
                         texto, re.IGNORECASE):
        anadir(errores, texto, "gramática", "acercarse_a",
               m.start(2), 0, m.group(2),
               "«Acercarse» rige «a»: «%s a %s…»."
               % (m.group(1), m.group(2)),
               "El pronominal «acercarse» pide preposición «a» ante "
               "el destino; sin ella se lee como transitivo.",
               reemplazo=None, sugerencias=["a " + m.group(2)])
    # ── explicarme/decirme… que ocurrió: interrogativa indirecta ──
    for m in re.finditer(r"\b(explicarme|decirme|contarme|preguntarme|"
                         r"explicarnos|decirnos)\b[^.?!]{0,30}?\b(que)\s+"
                         r"(ocurrió|pasó|sucedió|era|fue|hay)\b",
                         texto, re.IGNORECASE):
        anadir(errores, texto, "gramática", "interrogativa_indirecta",
               m.start(2), 3, "que",
               "Interrogativo indirecto: «qué %s»." % m.group(3),
               "Depende de un verbo de pregunta («%s»): el "
               "interrogativo lleva tilde." % m.group(1),
               reemplazo="qué", sugerencias=["qué"])
    # ── fragmentos: subordinada suelta ante pregunta / «Y sobre
    # todo, quién…» sin oración principal (solo aviso) ──
    for m in re.finditer(r"(?:^|\n|(?<=[.!?]\s))\s*(Porque\b[^.?!\n]{10,120}?,)\s*¿",
                         texto):
        anadir(errores, texto, "sintaxis", "fragmento", m.start(1),
               len(m.group(1)), m.group(1)[:40],
               "Fragmento: la subordinada con «porque» queda suelta "
               "ante la pregunta; intégrala o reformúlala.",
               "Una subordinada causal separada de su principal no "
               "forma oración completa.",
               reemplazo=None, sugerencias=["(integrar en la oración)"])
    for m in re.finditer(r"(?:^|\n|(?<=[.!?]\s))\s*(Y sobre todo,\s+"
                         r"(?:quién|qué|cómo|cuándo|dónde)\b[^.\n]*)\.",
                         texto):
        anadir(errores, texto, "sintaxis", "fragmento", m.start(1),
               len(m.group(1)), m.group(1)[:40],
               "Fragmento: interrogativa indirecta sin oración "
               "principal que la sostenga.",
               "Falta el verbo principal («se preguntaba…»): tal cual "
               "es un fragmento sintáctico.",
               reemplazo=None, sugerencias=["(añadir oración principal)"])

    # ── van a + infinitivo ──
    for m in re.finditer(r"\b(van|va|vamos)\s+(haber|hacer|decir|comer|beber|"
                         r"salir|venir|partir|volver|llegar)\b", texto,
                         re.IGNORECASE):
        anadir(errores, texto, "gramática", "van_a_infinitivo", m.start(),
               m.end() - m.start(), m.group(0),
               "Perífrasis de futuro: «%s a %s» (falta la preposición «a»)."
               % (m.group(1), m.group(2)),
               "La perífrasis de futuro inmediato se forma con IR A + infinitivo.",
               reemplazo="%s a %s" % (m.group(1), m.group(2)),
               sugerencias=["%s a %s" % (m.group(1), m.group(2))])
    return errores


# ══════════════════════════════════════════════════════════════════════════
# 4. PUNTUACIÓN
# ══════════════════════════════════════════════════════════════════════════
# Apertura ¿/¡: la regla antigua miraba si había un «¿» en los 120
# caracteres anteriores. En una novela, donde casi cada pregunta bien
# escrita va seguida de otra, eso suprimía casi todas las detecciones
# (0 errores en un libro con 9 preguntas y ~42 exclamaciones sin
# apertura) y, cuando marcaba, insertaba el signo al principio de la
# oración anterior si había dos puntos, comillas o diálogo con raya.
#
# Ahora se delimita el SEGMENTO real de la pregunta/exclamación (desde
# el último límite: . ! ? … párrafo, ; : « “ () y solo se marca si en
# ese segmento no hay apertura y el segmento es castellano o catalán.
# Un segmento mayoritariamente en otra lengua (anuncio en inglés,
# cita en francés o italiano dentro de la novela) no se marca: esas
# lenguas no abren con ¿/¡ y marcarlo sería un falso positivo.
_PALABRAS_ES = {
    "el", "la", "los", "las", "un", "una", "unos", "unas", "de", "del",
    "al", "en", "con", "por", "para", "sin", "sobre", "entre", "hasta",
    "desde", "que", "y", "o", "pero", "si", "no", "sí", "ya", "muy",
    "más", "menos", "tan", "como", "cuando", "donde", "quien", "qué",
    "cómo", "cuándo", "dónde", "quién", "cuál", "cuánto", "es", "son",
    "era", "eran", "está", "están", "estoy", "estás", "hay", "había",
    "tiene", "tienen", "quiero", "quieres", "quiere", "te", "me", "se",
    "lo", "le", "les", "nos", "os", "mi", "tu", "su", "mis", "tus",
    "sus", "este", "esta", "esto", "ese", "esa", "eso", "aquel",
    "aquella", "él", "ella", "ellos", "ellas", "nosotros", "vosotros",
    "usted", "ustedes", "yo", "tú", "gracias", "hola", "porque",
    "pues", "entonces", "ahora", "antes", "después", "aquí", "allí",
    "ahí", "bien", "mal", "todo", "toda", "todos", "todas", "nada",
    "algo", "nadie", "alguien", "verdad", "claro", "vale", "vamos",
    "ven", "venga", "oye", "mira", "seguro", "quiero", "puedo",
    "puedes", "puede", "hace", "haces", "dice", "dime", "ver", "venir",
    "vienes", "viene", "vamos", "quiero", "quieres", "quiero",
}
_PALABRAS_CA = {
    "el", "la", "els", "les", "un", "una", "uns", "unes", "de", "del",
    "al", "als", "en", "amb", "per", "perquè", "que", "i", "o",
    "però", "si", "no", "sí", "ja", "molt", "més", "menys", "tan",
    "com", "quan", "on", "qui", "què", "quin", "quina", "quants",
    "quant", "és", "són", "era", "eren", "està", "estan", "estic",
    "estàs", "hi", "ha", "han", "té", "tenen", "vull", "vols", "vol",
    "em", "et", "es", "se", "ho", "li", "ens", "us", "meu", "meva",
    "teu", "teva", "seu", "seva", "aquest", "aquesta", "això",
    "aquell", "aquella", "ell", "ella", "ells", "elles", "nosaltres",
    "vosaltres", "vostè", "vostès", "jo", "tu", "gràcies", "hola",
    "doncs", "llavors", "ara", "abans", "després", "aquí", "allí",
    "allà", "bé", "malament", "tot", "tota", "tots", "totes", "res",
    "alguna", "ningú", "algú", "veritat", "clar", "segur", "demà",
    "avui", "ahir", "fer", "venir", "anar", "vols", "voleu", "pots",
    "puc", "diu", "digues", "mira", "vine", "veniu", "escolta",
}
_PALABRAS_OTRAS = {
    "en": {"the", "a", "an", "and", "or", "but", "if", "when",
           "where", "what", "who", "why", "how", "which", "whose",
           "whom", "is", "are", "was", "were", "be", "been", "being",
           "am", "do", "does", "did", "have", "has", "had", "will",
           "would", "can", "could", "should", "may", "might", "must",
           "you", "your", "yours", "he", "she", "it", "we", "they",
           "i", "me", "him", "her", "us", "them", "my", "his", "its",
           "our", "their", "this", "that", "these", "those", "here",
           "there", "now", "then", "please", "thanks", "thank",
           "hello", "hi", "welcome", "yes", "not", "very", "well",
           "good", "great", "come", "go", "look", "listen", "wait",
           "stop", "let", "of", "to", "in", "on", "at", "for", "with",
           "without", "from", "by", "about", "into", "over", "after",
           "before", "doing", "going", "show", "crowd", "wild"},
    "fr": {"le", "les", "une", "des", "du", "au", "aux", "dans",
           "sur", "sous", "avec", "sans", "pour", "par", "chez", "et",
           "ou", "mais", "quand", "où", "comment", "qui", "quoi",
           "pourquoi", "quel", "quelle", "est", "sont", "était",
           "étaient", "je", "tu", "il", "elle", "nous", "vous", "ils",
           "elles", "mon", "ma", "mes", "ton", "ta", "tes", "son",
           "sa", "ses", "ce", "cette", "ces", "ici", "là",
           "maintenant", "merci", "bonjour", "oui", "non", "très",
           "bien", "venez", "allez", "regardez", "écoutez",
           "attendez", "tout", "toute", "tous", "monde", "faites",
           "avez", "suis", "es", "sommes", "êtes", "bonsoir", "mesdames",
           "messieurs", "bienvenue", "championnats", "première",
           "au", "revoir", "s'il", "plaît"},
    "it": {"il", "lo", "gli", "uno", "di", "del", "della", "nel",
           "nella", "con", "senza", "per", "da", "al", "alla", "e",
           "o", "ma", "quando", "dove", "come", "chi", "che", "cosa",
           "perché", "quale", "quanto", "è", "sono", "era", "erano",
           "io", "tu", "lui", "lei", "noi", "voi", "loro", "mio",
           "mia", "tuo", "tua", "suo", "sua", "questo", "questa",
           "quello", "quella", "qui", "lì", "ora", "grazie", "ciao",
           "buongiorno", "sì", "molto", "bene", "vieni", "guarda",
           "ascolta", "aspetta", "tutto", "tutti", "arrivederci",
           "prego", "scusa", "andiamo", "fai", "stai", "signore",
           "signorine", "quali", "gusti", "desiderano", "certo",
           "suite", "nuziale"},
    "pt": {"o", "os", "as", "um", "uma", "do", "da", "em", "no",
           "na", "com", "sem", "para", "por", "e", "ou", "mas",
           "quando", "onde", "como", "quem", "que", "porque", "qual",
           "quanto", "é", "são", "era", "eu", "você", "ele", "ela",
           "nós", "eles", "obrigado", "obrigada", "olá", "sim", "não",
           "muito", "bem", "vem", "olha", "escuta", "espera", "está",
           "estão", "tem", "quero", "queres", "vamos"},
    "de": {"der", "die", "das", "ein", "eine", "und", "oder", "aber",
           "wenn", "wo", "was", "wer", "warum", "wie", "ist", "sind",
           "war", "ich", "du", "er", "sie", "wir", "ihr", "mein",
           "dein", "sein", "hier", "da", "jetzt", "danke", "hallo",
           "ja", "nein", "sehr", "gut", "komm", "schau", "hör",
           "warte", "mit", "ohne", "für", "von", "zu", "auf", "bei",
           "nach", "vor", "geht", "mach", "machst", "hast", "haben"},
}
_SALUDOS_OTRAS = {
    "merci", "bonjour", "bonsoir", "grazie", "ciao", "arrivederci",
    "buongiorno", "hello", "welcome", "thanks", "please", "sorry",
    "oui", "yes", "obrigado", "obrigada", "olá", "danke", "hallo",
    "stop", "wait", "look", "listen", "what", "why", "how", "when",
    "where", "who", "comment", "pourquoi", "perché", "cosa", "dove",
    "quando", "prego", "scusa", "andiamo",
}
_ABREVIATURAS = {"sr", "sra", "srta", "dr", "dra", "etc", "pág", "pag",
                 "cap", "vol", "núm", "num", "aprox", "ud", "uds",
                 "ee", "uu", "fig", "ed", "trad", "coord", "dir"}


def _inicio_segmento(texto, idx):
    """Inicio del segmento pregunta/exclamación que cierra en `idx`.

    Retrocede hasta el último límite real. La raya de diálogo NO es
    límite («—Claro —dijo— que sí!»: la exclamación es toda la
    intervención); los dos puntos, el punto y coma y la comilla o el
    paréntesis de apertura sí («Le gritó: ven aquí!»,
    "Dijo: «ven aquí!»").
    """
    i = idx - 1
    while i >= 0:
        ch = texto[i]
        if ch in "!?…":
            return i + 1
        if ch == ".":
            # abreviatura («Sr. Pérez»), inicial («J. R.») o decimal
            j = i - 1
            while j >= 0 and texto[j].isalpha():
                j -= 1
            palabra = texto[j + 1:i].lower()
            if palabra in _ABREVIATURAS or len(palabra) == 1:
                i = j
                continue
            if i > 0 and texto[i - 1].isdigit() \
                    and i + 1 < len(texto) and texto[i + 1].isdigit():
                i -= 1
                continue
            return i + 1
        if ch == "\n":
            # párrafo, o línea que empieza intervención/cita; una línea
            # partida a media frase (minúscula) no corta el segmento
            resto = texto[i + 1:idx].lstrip(" \t")
            if texto[max(0, i - 1):i] == "\n" or not resto \
                    or resto[0].isupper() or resto[0] in "—–-«“\"¿¡":
                return i + 1
            i -= 1
            continue
        if ch in ";:":
            if ch == ":" and i > 0 and texto[i - 1].isdigit() \
                    and i + 1 < len(texto) and texto[i + 1].isdigit():
                i -= 1
                continue                    # hora «12:30»
            return i + 1
        if ch in "«“(":
            return i + 1
        if ch == '"':
            # comilla recta de apertura: tras espacio/dos puntos/inicio
            if i == 0 or texto[i - 1] in " \t\n:;—(":
                return i + 1
            i -= 1
            continue
        i -= 1
    return 0


def _segmento_apertura(texto, idx):
    """(posición de inserción, texto del segmento) para un cierre en idx."""
    principio = _inicio_segmento(texto, idx)
    p = principio
    while p < idx and texto[p] in " \t\n—–-«“\"(*>#":
        p += 1
    return p, texto[p:idx]


def _puntuacion_otro_idioma(segmento):
    """True si el segmento es mayoritariamente de otra lengua.

    Comparación de palabras funcionales es/ca contra en/fr/it/pt/de.
    Con empate o segmento corto ambiguo se devuelve False (se marca):
    solo se perdona lo evidentemente extranjero.
    """
    palabras = [p.lower() for _i, _f, p in _palabras(segmento)]
    if not palabras:
        return False
    if len(palabras) == 1:
        return palabras[0] in _SALUDOS_OTRAS
    # Puntuación fraccionada: una palabra compartida («le» es
    # castellano, francés e italiano; «en» castellano y catalán) vale
    # menos que una exclusiva («bonjour», «quiero»). Sin esto, el
    # marco castellano de una cita («y debajo, en francés, Bonjour
    # tout le monde!») empataba con la cita y se marcaba un «¡» en
    # el sitio equivocado.
    conjuntos = {"es": _PALABRAS_ES, "ca": _PALABRAS_CA}
    conjuntos.update(_PALABRAS_OTRAS)
    puntos = {lengua: 0.0 for lengua in conjuntos}
    for palabra in palabras:
        lenguas = [lengua for lengua, conjunto in conjuntos.items()
                   if palabra in conjunto]
        for lengua in lenguas:
            puntos[lengua] += 1.0 / len(lenguas)
    if "ñ" in segmento:
        puntos["es"] += 1
    if any(c in segmento for c in "áéíóú"):
        puntos["es"] += 0.5
        puntos["ca"] += 0.5
    if any(c in segmento for c in "èòàïç") or "l·l" in segmento.lower():
        puntos["ca"] += 1
    if any(c in segmento for c in "êëîôû"):
        puntos["fr"] += 1
    if any(c in segmento for c in "äöüß"):
        puntos["de"] += 1
    if any(c in segmento for c in "ãõ"):
        puntos["pt"] += 1
    es_ca = max(puntos["es"], puntos["ca"])
    otra = max(puntos[lengua] for lengua in _PALABRAS_OTRAS)
    if otra >= 2 and otra > es_ca:
        return True
    if otra >= 1 and es_ca == 0 and otra / len(palabras) >= 0.34:
        return True
    return False


def puntuacion(texto, idioma="es"):
    errores = []
    toks = _palabras(texto)

    # ── espaciado de los signos (una sola regla, las dos caras) ──
    for idx, ch in enumerate(texto):
        if ch not in ",;:.!?…)]}—" or idx == 0:
            continue
        if texto[idx - 1] in "«“":
            continue
        if texto[idx:idx + 3] == "...":
            continue                      # los tres puntos: otra regla
        # La raya de inciso (—) es la excepción: espacio DELANTE y pegada a la
        # palabra que sigue («volver —dijo»). Las comas y los puntos se pegan.
        if ch == "—":
            # En español la raya de inciso lleva espacio delante y va pegada a la
            # palabra que sigue: «volver —dijo».
            if (texto[idx - 1].isalpha()
                    and texto[idx + 1:idx + 2].isalpha()):
                anadir(errores, texto, "tipografía", "raya_inciso",
                       idx, 0, "—",
                       "La raya de inciso va pegada a la palabra que sigue.",
                       "Tipografía del diálogo: espacio antes de la raya y unida "
                       "a la acotación narrativa.",
                       reemplazo=" ", sugerencias=[" "])
            continue
        sobra_antes = texto[idx - 1] in " \t"
        # En francés el espacio antes de ?/! es la norma («Comment
        # allez-vous ?»): una cita francesa no es un error de espaciado.
        if sobra_antes and ch in "?!":
            _p, _seg = _segmento_apertura(texto, idx)
            if _puntuacion_otro_idioma(_seg):
                continue
        # Tras «,;:» no falta espacio si lo siguiente cierra la cita o el
        # inciso: «"I do," said Scrooge», «(vale;)», «dijo:» con raya.
        # Marcarlo proponía «, "» y generaba 196 falsos en Dickens
        # (medido 22/12/2026, repassada d'anàlisis).
        falta_despues = ch in ",;:" and (idx + 1 >= len(texto)
                                          or not texto[idx + 1].isspace()) \
            and texto[idx + 1:idx + 2] not in ('"', "”", "»", ")", "]",
                                               "}", "—", "–") \
            and not (ch == ":" and idx > 0 and texto[idx - 1].isdigit()
                     and texto[idx + 1:idx + 2].isdigit())
        if not sobra_antes and not falta_despues:
            continue
        ini = idx - 1 if sobra_antes else idx
        lon = 2 if sobra_antes else 1
        reemp = ch + " " if falta_despues else ch
        partes = []
        if sobra_antes:
            partes.append("sobra el espacio antes")
        if falta_despues:
            partes.append("falta un espacio después")
        anadir(errores, texto, "tipografía", "espaciado_signos", ini, lon, ch,
               "Puntuación: %s de «%s»." % (" y ".join(partes), ch),
               "Tipografía: los signos se pegan a la palabra anterior y se "
               "separan de la siguiente con un espacio.",
               reemplazo=reemp, sugerencias=[reemp])

    # ── ¿/¡ de apertura ──
    # Solo el castellano abre así de forma obligatoria. En catalán el
    # signo de apertura es OPCIONAL (la normativa aconseja solo el de
    # cierre; el de apertura, como mucho, en frases largas o ambiguas):
    # marcar cada «?»/«!» catalán como error era un falso positivo
    # sistemático (medido 22/12/2026). Si el documento es de otra
    # lengua no se marca nada; si es es pero el segmento concreto
    # es una cita o un anuncio en otra lengua, tampoco (ver
    # _puntuacion_otro_idioma).
    if idioma in (None, "es"):
        for m in re.finditer(r"[!?]+", texto):
            idx, fin_signo = m.start(), m.end()
            signo = texto[idx]
            apertura = "¿" if signo == "?" else "¡"
            nombre = "interrogacion" if signo == "?" else "exclamacion"
            # cierre pegado a un dígito o dentro de URL/código: no es
            # una pregunta («…?id=3», «2+2=?»)
            if fin_signo < len(texto) and texto[fin_signo].isdigit():
                continue
            principio, segmento = _segmento_apertura(texto, idx)
            if "¿" in segmento or "¡" in segmento:
                continue                # ya abre (también ¿…! y ¡…?)
            if not segmento.strip() or "://" in segmento \
                    or ("=" in segmento and " " not in segmento.strip()):
                continue                # URL o código, no una pregunta
            palabras_seg = _palabras(segmento)
            if not palabras_seg or (len(palabras_seg) == 1
                                    and len(palabras_seg[0][2]) < 2):
                continue
            # espacio antes del cierre = tipografía francesa, salvo
            # segmento claramente es/ca («Vienes ?» sí se marca)
            if idx > 0 and texto[idx - 1] in " \t" \
                    and _puntuacion_otro_idioma(segmento):
                continue
            if _puntuacion_otro_idioma(segmento):
                continue
            antes = texto[max(0, principio - 4):principio]
            if "¿" in antes or "¡" in antes:
                continue
            ini_linea = texto.rfind("\n", 0, principio) + 1
            tramo = texto[ini_linea:principio]
            if ("¿" in tramo or "¡" in tramo) and ("..." in tramo or "…" in tramo):
                continue  # misma apertura, suspensivos en medio
            if len(palabras_seg) >= 2 and all(w[2][:1].isupper() for w in palabras_seg):
                continue
            anadir(errores, texto, "puntuación", "apertura_" + nombre,
                   principio, 0, signo,
                   "Falta el signo de %s de apertura («%s»)."
                   % (nombre, apertura),
                   "En castellano la pregunta y la "
                   "exclamación se abren con «¿»/«¡» y se cierran con "
                   "«?»/«!»; aquí solo está el cierre.",
                   reemplazo=apertura, sugerencias=[apertura])

    # ── punto tras ?/! («¿…estado?.» sobra el punto) ──
    for m in re.finditer(r"([?!])\.(?=[ \t\n]|$)", texto):
        anadir(errores, texto, "puntuación", "signo_duplicado",
               m.start() + 1, 1, "?.",
               "Tras «%s» no va punto: sobra." % m.group(1),
               "El signo de cierre ya termina la oración; el punto "
               "añadido es duplicación.",
               reemplazo="", sugerencias=["(suprimir el punto)"])

    # ── puntos suspensivos ──
    for m in re.finditer(r"\.{3,}", texto):
        anadir(errores, texto, "tipografía", "suspensivos", m.start(),
               len(m.group(0)), "…",
               "Los puntos suspensivos se escriben en un solo carácter («…»).",
               "Tipografía: los tres puntos se sustituyen por el carácter "
               "único de puntos suspensivos.",
               reemplazo="…", sugerencias=["…"])

    # ── signos duplicados (!!, ??, …!?) ──
    for m in re.finditer(r"([!?])\1{1,}", texto):
        anadir(errores, texto, "puntuación", "signo_duplicado", m.start(),
               len(m.group(0)), m.group(0)[0],
               "Signos repetidos: basta uno («%s»)." % m.group(0)[0],
               "Con un signo basta; repetirlo no añade énfasis, solo ruido.",
               reemplazo=m.group(0)[0], sugerencias=[m.group(0)[0]])

    # ── vocativo ──
    for m in re.finditer(r"(?:^|[.!?]\s+|\n)\s*([A-ZÁÉÍÓÚÑ][a-záéíóúñ]{2,})\s+"
                         r"(ven|venga|vengan|venid|espera|esperen|mira|miren|"
                         r"oye|oiga|escucha|escuchen|haz|hagan|vamos|vámonos|"
                         r"buenos)\b", texto):
        # «Que venga yo», «Nos vamos»: la primera palabra es función
        # gramatical, no un nombre al que se llama.
        if m.group(1).lower() in ("que", "como", "cuando", "donde",
                                  "quien", "cuanto", "cual", "qué",
                                  "cómo", "cuándo", "dónde", "quién",
                                  "cuánto", "cuál", "nos", "me", "te",
                                  "se", "lo", "la", "el", "ella", "él",
                                  "yo", "tú", "esto", "eso", "ahora",
                                  "entonces", "después", "luego", "pero",
                                  "si", "no", "sí", "ya", "también",
                                  "todos", "todas", "nadie", "alguien"):
            continue
        ini, fin = m.end(1), m.start(2)
        anadir(errores, texto, "puntuación", "vocativo", ini, fin - ini,
               m.group(2),
               "Falta la coma del vocativo: «%s, %s»." % (m.group(1), m.group(2)),
               "El nombre que llama a alguien se separa con coma del resto.",
               reemplazo=", ", sugerencias=[", "])

    # ── coma ilegal entre sujeto y verbo ──
    # v4.0.4: anclado en la coma. El regex anterior probaba cada posición del
    # texto (1,4 s en un libro de 80.000 palabras); este solo mira tras cada
    # coma y retrocede unas palabras.
    for m in re.finditer(r",\s+(se\s+)?([a-záéíóúüñ]+)\b", texto):
        if m.group(2).lower() not in _VERB_PLURAL_A_SING \
                and m.group(2).lower() not in _VERB_SING_A_PLURAL:
            continue
        antes = texto[max(0, m.start() - 80):m.start()]
        palabras = re.findall(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ]+", antes)[-4:]
        if not palabras or set(x.lower() for x in palabras) & _ENLACE:
            continue
        anadir(errores, texto, "puntuación", "coma_ilegal_sujeto",
               m.start(), 1, ",",
               "La coma separa el sujeto del verbo: no debe ir.",
               "Lo que hay antes de la coma es el sujeto y el verbo va justo "
               "después; separarlos rompe la oración.",
               reemplazo="", sugerencias=[""])

    # ── coma ilegal tras adverbio temporal ──
    for m in re.finditer(r"\b(tarde|temprano|luego|después|antes|ayer|hoy|"
                         r"mañana|entonces|pronto|al final)\s*,\s+se\s+"
                         r"([a-záéíóúüñ]+)\b", texto):
        pos_coma = texto.index(",", m.end(1))
        anadir(errores, texto, "puntuación", "coma_ilegal_adverbio",
               pos_coma, 1, ",",
               "La coma separa el sujeto del verbo: no debe ir.",
               "«%s» cierra el sujeto y el verbo («se %s») va justo detrás; "
               "separarlos rompe la oración." % (m.group(1), m.group(2)),
               reemplazo="", sugerencias=[""])

    # ── enumeración sin comas (tras verbo de compra o de deseo) ──
    # v4.0.4: escaneo por tokens anclado en «y» (el regex con {3,} retrocedía
    # en cada palabra: 0,6 s en un libro). Misma regla: verbo disparador +
    # 3 o más nombres comunes + «y» + nombre.
    _DISPARO_ENUM = {"quiero", "quiere", "necesito", "necesita", "compra",
                     "compré", "trae", "lleva", "busca", "necesitamos",
                     "pedí", "encargué", "tengo", "hay"}
    for k in range(4, len(toks)):
        if toks[k][2].lower() != "y" or k + 1 >= len(toks):
            continue
        # hacia atrás: nombres de 3+ letras seguidos (sin signos entre ellos)
        j = k - 1
        nombres = []
        while j >= 0 and len(toks[j][2]) >= 3 and toks[j][2].islower() \
                and texto[toks[j][1]:toks[j + 1][0]].strip() == "":
            nombres.append(toks[j][2])
            j -= 1
        nombres.reverse()
        if len(nombres) < 3 or j < 0:
            continue
        if toks[j][2].lower() not in _DISPARO_ENUM:
            continue
        if texto[toks[j][1]:toks[j + 1][0]].strip() != "":
            continue
        ultima = toks[k + 1][2]
        if len(ultima) < 3 or not ultima.islower():
            continue
        palabras = nombres + [ultima]
        comunes = sum(1 for p_ in palabras if frecuencia(p_, idioma) >= 2.5)
        if comunes < 4:
            continue
        union = ", ".join(palabras[:-1]) + " y " + palabras[-1]
        anadir(errores, texto, "puntuación", "enumeracion", toks[j + 1][0],
               toks[k + 1][1] - toks[j + 1][0], " ".join(palabras),
               "Enumeración sin comas: «%s»." % union,
               "Varias palabras seguidas del mismo tipo forman una lista y "
               "se separan con comas.",
               reemplazo=union, sugerencias=[union])

    # ── subordinada inicial larga sin coma ──
    for m in re.finditer(r"(?:^|\n)\s*(Aunque|Si|Cuando|Como|Mientras|"
                         r"Después de que|Antes de que|A pesar de que|"
                         r"Aun cuando|Por mucho que|Puesto que|Dado que)\s+"
                         r"([a-záéíóúüñ]+\s+){2,6}?(al final|entonces|luego|"
                         r"después|yo|tú|él|ella|nosotros|ellos|ellas)\b",
                         texto):
        # «Cuando estás con nosotros, todo cambia»: el pronombre va
        # tras preposición, dentro de la subordinada; no es el sujeto
        # de la principal y la coma ya está donde debe.
        palabras_sub = m.group(2).split()
        if palabras_sub and palabras_sub[-1].lower() in (
                "con", "de", "a", "para", "por", "sin", "entre",
                "hacia", "desde", "hasta", "sobre", "tras"):
            continue
        if "," in texto[m.start():m.end(2)]:
            continue
        ini = m.end(2)
        while ini > m.start() and texto[ini - 1].isspace():
            ini -= 1
        anadir(errores, texto, "puntuación", "subordinada_inicial", ini, 0,
               "", "Conviene una coma al cerrar la subordinada inicial.",
               "La frase abre con una subordinada de más de dos palabras; la "
               "coma marca dónde acaba y empieza la oración principal.",
               reemplazo=", ", sugerencias=[", "])

    # ── conector adversativo: punto y coma ──
    for m in re.finditer(r",\s*(sin embargo|no obstante|ahora bien|con todo|"
                         r"por el contrario|en cambio|antes bien)\s*,", texto):
        # Solo si antes hay una CLÁUSULA con verbo: «No vino, sin embargo, …».
        # Si lo anterior es solo un sujeto («los viejos, en cambio, …»), la coma
        # del inciso es correcta y no se toca.
        principio = max(0, m.start() - 60)
        antes = [p.lower().strip(",;:.") for p in texto[principio:m.start()].split()]
        if not any(p in _VERB_SING_A_PLURAL or p in _VERB_PLURAL_A_SING
                   or p in ("vino", "dijo", "pasó", "avisó", "llegó", "fue",
                            "era", "había", "tiene", "hizo", "dio", "vio")
                   for p in antes[-8:]):
            continue
        anadir(errores, texto, "puntuación", "conector_adversativo",
               m.start(), m.end() - m.start(), m.group(1),
               "Con el conector «%s» corresponde punto y coma: «…; %s, …»."
               % (m.group(1), m.group(1)),
               "Los conectores adversativos de una oración independiente se "
               "unen con punto y coma, no con coma.",
               reemplazo="; " + m.group(1) + ",",
               sugerencias=["; " + m.group(1) + ","])

    # ── comillas latinas sin cierre ──
    # Balance real por párrafo: cada « debe tener su ». La regex
    # anterior paraba en el primer punto dentro de la cita y exigía
    # el cierre a menos de 40 caracteres: marcaba como sin cerrar
    # citas largas correctas e insertaba «»» absurdos (26/12/2026).
    for parrafo in re.finditer(r"[^\n]+", texto):
        pila = []
        for m in re.finditer(r"[«»]", parrafo.group(0)):
            if m.group(0) == "«":
                pila.append(parrafo.start() + m.start())
            elif pila:
                pila.pop()
        for apertura in pila:
            # «Vuelvo pronto,dijo…»: el cierre va antes de la coma
            # de atribución, no al final del párrafo.
            m_atr = re.search(
                r",\s*(dijo|preguntó|respondió|contestó|añadió|"
                r"exclamó|murmuró|gritó)\b",
                texto[apertura:parrafo.end()])
            if m_atr:
                pos = apertura + m_atr.start()
                anadir(errores, texto, "puntuación",
                       "comilla_sin_cierre", pos, 1, ",",
                       "Faltan las comillas de cierre («») antes de "
                       "la atribución.",
                       "El fragmento entre comillas nunca se cerró.",
                       reemplazo="», ", sugerencias=["», "])
                continue
            fin = parrafo.end()
            while fin > apertura and texto[fin - 1] in " \t":
                fin -= 1
            anadir(errores, texto, "puntuación", "comilla_sin_cierre",
                   fin, 0, "»", "Faltan las comillas de cierre («»).",
                   "El fragmento entre comillas nunca se cerró.",
                   reemplazo="»", sugerencias=["»"])

    # ── exclamativa sin signos («Cuanto tiempo sin verte» → «¡Cuánto…») ──
    # Solo castellano y solo con lectura exclamativa inequívoca:
    # «Como quieras, lo hacemos» y «Que venga quien quiera» son
    # subordinadas declarativas, no exclamaciones sin signos.
    for m in re.finditer(r"(?:^|[.!?…]\s+|\n)\s*((cuanto|cuánto|cómo|como|"
                         r"qué|que)\b[^.?!]{4,60})", texto, re.IGNORECASE):
        if idioma not in (None, "es"):
            break
        if "!" in texto[m.start(1):m.end(1) + 3] \
                or "?" in texto[m.start(1):m.end(1) + 3]:
            continue
        grupo = m.group(1)
        partes = grupo.split()
        primera = partes[0]
        segunda = partes[1].lower().strip(",;:") if len(partes) > 1 else ""
        tercera = partes[2].lower().strip(",;:") if len(partes) > 2 else None
        if segunda in _SUBJUNTIVO or segunda in _CLITICOS \
                and primera.lower() == "que":
            continue
        if primera.lower() == "como" \
                and _como_comparativo(segunda, tercera):
            continue
        if primera.lower() == "cuanto" and segunda in ("más", "menos"):
            continue
        if primera.lower() == "que" and segunda in _VERBOS_FINITOS:
            continue
        if _puntuacion_otro_idioma(grupo):
            continue
        clave_primera = primera.lower().strip(",;:«»\"“”")
        if clave_primera in ("que", "como") or (
                clave_primera == "cuanto" and segunda != "tiempo"):
            continue  # subordinada declarativa, no exclamación
        if clave_primera == "cómo" and segunda in (
                "el", "la", "los", "las", "su", "sus", "mi", "tu", "un",
                "una", "este", "esta", "ese", "esa"):
            continue  # «Cómo el silencio…» fragmento subordinado
        if clave_primera not in ("cuanto", "cuánto", "como", "cómo",
                                 "que", "qué"):
            continue
        acentuada = {"cuanto": "cuánto", "cuánto": "cuánto",
                     "como": "cómo", "cómo": "cómo", "que": "qué",
                     "qué": "qué"}[clave_primera]
        # Se sustituye la primera palabra (signo + tilde); el resto de la
        # frase quedaba igual. Si se insertaba sin sustituir, la palabra se
        # duplicaba («¡CuántoCuanto tiempo…»).
        reemp = "¡" + acentuada
        anadir(errores, texto, "puntuación", "exclamativa_sin_signos",
               m.start(1), len(primera), grupo,
               "Frase exclamativa sin signos: «¡%s…»." % primera,
               "«%s» abre una exclamación y debe ir entre signos de "
               "exclamación." % primera,
               reemplazo=reemp, sugerencias=[reemp])

    # ── coma entre adverbio y adjetivo («muy, inteligente») ──
    for m in re.finditer(r"\b(muy|bastante|tan)"
                         r"\s*,\s*([a-záéíóúüñ]{3,})\b",
                         texto):
        anadir(errores, texto, "puntuación", "coma_adverbio_adjetivo",
               m.start(), m.end() - m.start(), m.group(0),
               "La coma sobra entre el adverbio y el adjetivo: «%s %s»."
               % (m.group(1), m.group(2)),
               "El adverbio de grado se une directamente al adjetivo que "
               "modifica; la coma los separa sin motivo.",
               reemplazo=m.group(1) + " " + m.group(2),
               sugerencias=[m.group(1) + " " + m.group(2)])

    # ── «Vino Juan vino Pedro»: dos oraciones seguidas sin coma ──
    # Las dos oraciones repiten el MISMO verbo («Vino Juan vino Pedro»): si no,
    # la regla saltaba con cualquier «Nombre Verbo Nombre».
    for m in re.finditer(r"(?:^|\n)\s*([A-Za-zÁÉÍÓÚÜÑáéíóúüñ]+)\s+"
                         r"([A-ZÁÉÍÓÚÑ][a-záéíóúüñ]+)\s+([a-záéíóúüñ]+)\s+"
                         r"([A-ZÁÉÍÓÚÑ][a-záéóúüñ]+)", texto):
        if m.group(1).lower() != m.group(3).lower():
            continue
        ini = fin = m.end(2)
        anadir(errores, texto, "puntuación", "inciso_coordinado", ini, 0,
               m.group(0),
               "Dos oraciones seguidas sin separación: falta una coma.",
               "El sujeto se repite con verbos distintos; la coma marca el "
               "límite entre las dos oraciones.",
               reemplazo=",", sugerencias=[","])
    return errores


# ══════════════════════════════════════════════════════════════════════════
# 5. REPETICIONES
# ══════════════════════════════════════════════════════════════════════════
def repeticiones(texto, idioma="es", contexto=None):
    """Repetición accidental, protegiendo los recursos literarios.

    Solo se marca cuando la misma palabra aparece dos veces con, como máximo,
    palabras funcionales en medio. «Lo hizo lo hizo» es un error; «Vino Juan
    vino Pedro» son dos oraciones distintas, y «No, no, no» es anáfora.
    """
    errores = []
    toks = _palabras(texto)
    # Límites reales de oración: una repetición NUNCA cruza de oración (ni de
    # párrafo). «Clara sonrió. Sonrió mucho…» NO es un error; «lo hizo lo hizo»
    # sí. Y lo que está en un título tampoco cuenta.
    _ctx = contexto
    limites = lds_sintaxis.oraciones(texto) if lds_sintaxis else []
    titulares = set(lds_sintaxis.encabezados(texto)) if lds_sintaxis else set()

    _inicios_r = [a for a, _b in limites]

    def _oracion_de(pos):
        i = bisect.bisect_right(_inicios_r, pos) - 1
        if i < 0:
            return None
        a, b = limites[i]
        return (a, b) if a <= pos < b else None

    for k in range(len(toks) - 1):
        ini, fin, w = toks[k]
        wl = w.lower()
        if len(wl) < 2 or wl in _FUNCIONES:
            continue
        if any(a <= ini < b for a, b in titulares):
            continue                      # título: no es contenido
        if (k + 2 < len(toks) and toks[k + 1][2].lower() == wl
                and toks[k + 2][2].lower() == wl):
            continue                      # anáfora: tres o más seguidas
        if k >= 2 and toks[k - 1][2].lower() == wl \
                and toks[k - 2][2].lower() == wl:
            continue                      # anáfora por detrás
        if ini > 0 and (_inicio_frase(texto, ini)
                        or texto[max(0, ini - 1):ini] == "\n"):
            continue                      # inicio de oración: anáfora
        for j in range(k + 1, min(k + 4, len(toks))):
            if toks[j][2].lower() != wl:
                continue
            o1, o2 = _oracion_de(ini), _oracion_de(toks[j][0])
            if o1 != o2 or o1 is None:
                continue                  # otra oración: repetición legitima
            if any(x[2].lower() not in _FUNCIONES for x in toks[k + 1:j]):
                continue                  # hay contenido entre las dos
            if "," in texto[fin:toks[j][0]]:
                continue  # «era mentira, una mentira enorme»: aposición
                          # literaria deliberada, no descuido (26/12/2026)
            anadir(errores, texto, "lenguaje", "repeticion", ini,
                   toks[j][1] - ini, w,
                   "«%s» aparece dos veces por descuido." % w,
                   "La misma palabra repetida a menos de tres tokens, sin más "
                   "que palabras funcionales en medio, suele ser un error de "
                   "tecleo; la anáfora (tres o más) no se toca.",
                   reemplazo=w, sugerencias=["(suprimir una)"])
            break
    return errores


# ══════════════════════════════════════════════════════════════════════════
# 6. API DEL MÓDULO
# ══════════════════════════════════════════════════════════════════════════
_PRIORIDAD = {"gramática": 2, "tildes": 2, "puntuación": 1, "tipografía": 1,
              "lenguaje": 1, "ortografía": 0}
# exclamativa_sin_signos ya inserta el «¡» en su reemplazo: gana a la
# apertura suelta en el mismo offset para no duplicar el signo.
_PRIORIDAD_REGLA = {"suspensivos": 3, "comilla_sin_cierre": 3,
                    "tilde_verbal_tercera": 3,
                    "exclamativa_sin_signos": 3}


def corregir(texto, idioma=None, modos=("ortografia", "tildes", "gramatica",
                                        "puntuacion", "repeticiones",
                                        "morfologia"), contexto=None):
    """Todos los hallazgos, ordenados por posición y sin solapamientos.

    `contexto` es la capa lingüística previa (v3.5.0). Si no se pasa, se crea
    UNA vez aquí y se pasa a los motores que la aceptan: sin eso las reglas que
    la usaban quedaban inertes (código muerto), que es justo lo que dejaba
    pasar los dos falsos positivos que resistían.
    """
    if contexto is None:
        try:
            contexto = lds_capa.analizar(texto)
        except Exception:
            contexto = None
    _lang = _idioma_efectivo(texto, idioma, contexto)
    _cob = (contexto.cobertura if (contexto and contexto.idioma)
            else "completa")
    if _lang == "ar":
        _cob = "parcial"
    elif _lang in _NO_LATINOS:
        _cob = "ninguna"
    elif _lang == "desconocido":
        _cob = "desconocido"
    _propias = (_lang == "es" and _cob == "completa")
    if _lang == "ar" and lds_gramatica_ar is not None:
        # Solo reglas árabes: las universales latinas (¿, comillas,
        # repeticiones) no tienen sentido sobre alfabeto árabe.
        por_modulo = {"gramatica": (lds_gramatica_ar.gramatica_ar, {}),
                      "puntuacion": (lds_gramatica_ar.gramatica_ar, {})}
    elif _lang in _NO_LATINOS:
        por_modulo = {}
    else:
        por_modulo = {"puntuacion": (puntuacion, {}),
                      "repeticiones": (repeticiones,
                                       {"contexto": contexto})}
    if _propias:
        por_modulo["ortografia"] = (ortografia, {"contexto": contexto})
        por_modulo["tildes"] = (tildes, {})
        por_modulo["gramatica"] = (gramatica, {})
        por_modulo["morfologia"] = (tildes_faltantes, {})
    elif _lang in ("ca", "gl"):
        por_modulo["ortografia"] = (ortografia, {"contexto": contexto})
        if _lang == "ca" and lds_gramatica_ca is not None:
            # Gramàtica catalana local (regles estretes, precisió primer):
            # abans el català era només lèxic (0/6 plantats, 22/12/2026).
            por_modulo["gramatica"] = (
                lds_gramatica_ca.gramatica_ca, {})
    errores = []
    for nombre, (fn, kw) in por_modulo.items():
        if nombre in modos:
            try:
                errores.extend(fn(texto, _lang, **kw))
            except Exception:
                continue
    def _clave(e):
        return (e["offset"], -max(_PRIORIDAD.get(e["tipo"], 0),
                                  _PRIORIDAD_REGLA.get(e["regla"], 0)))
    errores.sort(key=_clave)
    if _lang == "desconocido":
        # Solo universales seguras y como sugerencia: ningún
        # cambio se aplica sobre un idioma no identificado.
        for e in errores:
            e["reemplazo"] = None
    limpios = []
    ocupado = -1
    for e in errores:
        if e["offset"] < ocupado:
            # Inserción sin longitud en el MISMO offset que un
            # reemplazo ya aceptado: no se pisan. «Como estas?» pide
            # insertar «¿» y cambiar «Como»→«Cómo» en el offset 0;
            # antes la deduplicación tiraba una de las dos. Se coloca
            # la inserción antes del reemplazo para que aplicar()
            # pueda hacer ambas. Si el reemplazo ya empieza por el
            # signo («¡Cuánto» de exclamativa_sin_signos), la
            # inserción sobra y se descarta.
            if e["length"] == 0 and limpios \
                    and e["offset"] == limpios[-1]["offset"] \
                    and not (limpios[-1].get("reemplazo") or "").startswith(
                        ("¿", "¡")):
                limpios.insert(len(limpios) - 1, e)
            continue
        limpios.append(e)
        ocupado = e["offset"] + max(1, e["length"])
    return limpios


def aplicar(texto, errores):
    """Devuelve el texto corregido y el número de cambios aplicados."""
    piezas, pos, cambios = [], 0, 0
    for e in errores:
        if e.get("reemplazo") is None:
            continue  # solo sugerencia: nunca borrar el fragmento
        if e["offset"] < pos or e["offset"] < 0:
            continue
        piezas.append(texto[pos:e["offset"]])
        cambio = e.get("reemplazo") or ""
        if cambio:
            original = texto[e["offset"]:e["offset"] + max(1, e["length"])]
            if original[:1].isupper():
                # El reemplazo puede empezar por un signo («¡cuánto…»): se
                # busca la primera LETRA para conservar la mayúscula.
                for pos_letra, car in enumerate(cambio):
                    if car.isalpha():
                        if car.islower():
                            cambio = (cambio[:pos_letra] + car.upper()
                                      + cambio[pos_letra + 1:])
                        break
        piezas.append(cambio)
        pos = e["offset"] + e["length"]
        cambios += 1
    piezas.append(texto[pos:])
    return "".join(piezas), cambios



# ── LanguageTool: motor OPCIONAL, degradació declarada ──────────────────
# A la VPS de producció hi ha un servidor LanguageTool local; en local
# pot no ser-hi. Client lleuger (urllib, sense dependències):
#   · URL configurable: LDS_LANGUAGETOOL_URL (defecte
#     http://127.0.0.1:8081/v2/check). Només s'accepten URL http(s);
#     el text del manuscrit només viatja a l'adreça configurada per
#     l'operador (a producció, localhost: res no surt de la VPS).
#   · LDS_LANGUAGETOOL=0 el desactiva explícitament.
#   · Timeout curt per fragment (LDS_LANGUAGETOOL_TIMEOUT, defecte 2 s,
#     sostre 10 s) i sostre de caràcters per revisió
#     (LDS_LANGUAGETOOL_MAX_CHARS, defecte 100.000): un llibre sencer
#     no bloqueja la correcció; si es supera, es declara parcial.
#   · Si no respon, la correcció local continua i `revisar` ho declara
#     amb un avís visible (codi languagetool_no_disponible) i el camp
#     `languagetool` amb l'estat real. Mai degradació silenciosa.
#   · Els seus avisos es barregen deduplicant contra els propis: si les
#     regles locals ja ho han marcat, mana l'avís propi.

_LT_IDIOMAS = {"es": "es-ES", "ca": "ca-ES", "en": "en-US", "gl": "gl-ES",
               "ar": "ar"}  # LanguageTool local sí té àrab (verificat)
_LT_ESTADO_CACHE = {"cuando": 0.0, "estado": None}


def _lt_config():
    url = (os.environ.get("LDS_LANGUAGETOOL_URL")
           or "http://127.0.0.1:8081/v2/check").strip()
    activado = os.environ.get("LDS_LANGUAGETOOL", "1") != "0"
    try:
        timeout = float(os.environ.get("LDS_LANGUAGETOOL_TIMEOUT", "8"))
    except ValueError:
        timeout = 8.0
    timeout = max(0.2, min(30.0, timeout))
    try:
        max_chars = int(os.environ.get("LDS_LANGUAGETOOL_MAX_CHARS",
                                       "100000"))
    except ValueError:
        max_chars = 100000
    max_chars = max(1000, max_chars)
    if not url.startswith(("http://", "https://")):
        activado = False
    return {"url": url, "activado": activado, "timeout": timeout,
            "max_chars": max_chars}


def estado_languagetool(forzar=False):
    """Estat real del servei, amb sonda curta i caché de 60 s.

    {activado, disponible, url, motivo} — la URL es mostra perquè
    l'operador sàpiga on aniria el text; mai no hi va cap clau.
    """
    import time as _time
    cfg = _lt_config()
    if not cfg["activado"]:
        return {"activado": False, "disponible": False,
                "url": cfg["url"], "motivo": "desactivado"}
    ahora = _time.time()
    cache = _LT_ESTADO_CACHE
    if not forzar and cache["estado"] is not None \
            and ahora - cache["cuando"] < 60 \
            and cache["estado"].get("url") == cfg["url"]:
        return dict(cache["estado"])
    # Sonda: GET /v2/languages (barata, sense enviar cap text).
    base = cfg["url"].rsplit("/v2/", 1)[0]
    estado = {"activado": True, "disponible": False, "url": cfg["url"],
              "motivo": "sin_respuesta"}
    try:
        import urllib.request
        peticion = urllib.request.Request(base + "/v2/languages")
        with urllib.request.urlopen(peticion,
                                    timeout=min(2.0, cfg["timeout"])) as r:
            if r.status == 200:
                estado.update({"disponible": True, "motivo": None})
    except Exception as e:  # noqa: BLE001 - l'estat és la dada
        estado["motivo"] = type(e).__name__
    cache.update({"cuando": ahora, "estado": dict(estado)})
    return estado


def _lt_fragmentos(texto, max_chars):
    """Fragments <=20.000 caràcters tallats per paràgraf/frase, amb
    el seu offset. Retorna (fragmentos, parcial): si el text supera
    `max_chars`, només es revisa fins al sostre i es declara parcial
    (abans es truncava a 40.000 en silenci)."""
    parcial = len(texto) > max_chars
    objetivo = texto[:max_chars]
    fragmentos = []
    pos = 0
    while pos < len(objetivo):
        fin = min(len(objetivo), pos + 20000)
        if fin < len(objetivo):
            corte = max(objetivo.rfind("\n\n", pos, fin),
                        objetivo.rfind(". ", pos, fin),
                        objetivo.rfind("\n", pos, fin))
            if corte > pos + 1000:
                fin = corte + 1
        fragmentos.append((pos, objetivo[pos:fin]))
        pos = fin
    return fragmentos, parcial


def _errores_languagetool(texto, idioma, errores_propios):
    """(avisos, estado) de LanguageTool en el format de la casa.

    `estado`: {activado, disponible, usado, parcial, motivo, avisos}.
    Mai no llança: qualsevol fallada és degradació declarada a l'estat.
    """
    cfg = _lt_config()
    estado = {"activado": cfg["activado"], "disponible": False,
              "usado": False, "parcial": False, "motivo": None,
              "avisos": 0}
    lang = _LT_IDIOMAS.get(idioma)
    if not cfg["activado"]:
        estado["motivo"] = "desactivado"
        return [], estado
    if not lang or not texto.strip():
        estado["motivo"] = "idioma_no_soportado" if not lang else "sin_texto"
        return [], estado
    # Tras reiniciar el servicio, la sonda puede fallar unos
    # segundos hasta que la JVM escucha: reintentar antes de
    # declarar no disponible (26/12/2026, prueba en frío).
    import time as _time
    # Solo se espera/reintenta si la última sonda es vieja (>300 s) o
    # no hay ninguna: si acabamos de comprobar que no responde, cada
    # revisar() no debe pagar otros 10 s (en CI, sin LanguageTool,
    # eso convertía la suite en >1 h: 26/12/2026).
    _cache_vieja = (_LT_ESTADO_CACHE["estado"] is None
                    or _time.time() - _LT_ESTADO_CACHE["cuando"] >= 300)
    sonda = estado_languagetool()
    if _cache_vieja:
        for _ in range(5):
            if sonda.get("disponible"):
                break
            _time.sleep(2)
            sonda = estado_languagetool(forzar=True)
    estado["disponible"] = bool(sonda.get("disponible"))
    if not estado["disponible"]:
        estado["motivo"] = sonda.get("motivo") or "sin_respuesta"
        return [], estado
    try:
        import urllib.request
        import urllib.parse
        import json as _json
        fragmentos, parcial = _lt_fragmentos(texto, cfg["max_chars"])
        estado["parcial"] = parcial
        avisos = []
        # Solo ocupan los que se aplican: un aviso sin reemplazo
        # (fragmento) no debe tapar correcciones reales dentro de
        # su tramo («habia vivido» dentro del fragmento).
        propios = [(e.get("offset", 0),
                    e.get("offset", 0) + max(1, e.get("length", 0)))
                   for e in errores_propios
                   if e.get("reemplazo") is not None]
        for base_off, fragmento in fragmentos:
            datos = urllib.parse.urlencode(
                {"text": fragmento, "language": lang,
                 "enabledOnly": "false"}).encode()
            # En frío la JVM tarda >2 s en el primer fragmento y se
            # perdía LanguageTool entero (26/12/2026: 9/33). Un
            # reintento: el segundo ya va en caliente.
            for intento in (1, 2):
                try:
                    peticion = urllib.request.Request(cfg["url"],
                                                      data=datos)
                    with urllib.request.urlopen(
                            peticion, timeout=cfg["timeout"]) as r:
                        resultado = _json.loads(
                            r.read().decode("utf-8"))
                    break
                except Exception:
                    if intento == 2:
                        raise
            estado["usado"] = True
            for m in resultado.get("matches", []):
                if idioma == "ar" and m.get("rule", {}).get("id") \
                        == "typo_000_tanwin_nasb":
                    continue  # només on va el signe: estil, no error
                off = base_off + int(m.get("offset", 0))
                lon = int(m.get("length", 0))
                if any(off < fin_p and ini_p < off + max(1, lon)
                       for ini_p, fin_p in propios):
                    continue  # solapa con uno propio: mana el propi
                              # («habían varias» local vs «habían» LT)
                ctx = m.get("context", {})
                trozo = ctx.get("text", "")[
                    ctx.get("offset", 0):ctx.get("offset", 0) + lon]
                if not trozo:
                    trozo = texto[off:off + lon]
                sugerencias = [r.get("value") for r in
                               (m.get("replacements") or [])[:3]
                               if r.get("value")]
                # v3.27.2: prioritzar la suggerència accentuada quan
                # l'original no porta accent (lei->leí, tube->tuve).
                if sugerencias and len(sugerencias) > 1:
                    sin_acento = (trozo == trozo.translate(
                        str.maketrans("áéíóúàèòÁÉÍÓÚÀÈÒ",
                                      "aeiouaeoAEIOUAEO")))
                    if sin_acento:
                        con_tilde = [s for s in sugerencias
                                     if s != s.translate(str.maketrans(
                                         "áéíóúàèò", "aeiouaeo"))]
                        if con_tilde:
                            sin_tilde = [s for s in sugerencias
                                         if s not in con_tilde]
                            sugerencias = con_tilde + sin_tilde
                cat = m.get("rule", {}).get("category", {}).get(
                    "id", "OTROS")
                avisos.append({
                    "tipo": "languagetool",
                    "regla": m.get("rule", {}).get("id", "LT"),
                    "offset": off, "length": lon,
                    "palabra": trozo,
                    "mensaje": (m.get("message") or "")[:180],
                    "motivo": "LanguageTool (%s)" % cat,
                    "sugerencias": sugerencias,
                    # Àrab: només s'apliquen soles les regles LT
                    # inequívoques (grammar_*, AR_SIMPLE_REPLACE).
                    # Hunspell suggereix brossa («احمد» -> «احمدا ن»),
                    # syntax_ reordena, tanwīn/diacrítics és
                    # vocalització: suggeriment, mai aplicat sol
                    # (criteri estricte d'Albert, 26/12/2026).
                    "reemplazo": (None if m.get("rule", {}).get("id")
                                  in ("COMMA_ADVERB",)
                                  or (idioma == "ar" and not (
                                      m.get("rule", {}).get("id", "")
                                      .startswith(("grammar_",
                                                   "AR_SIMPLE_REPLACE"))
                                      and sugerencias
                                      and (" " in sugerencias[0])
                                      == (" " in trozo)))
                                  else sugerencias[0]
                                  if sugerencias else None),
                    "contexto": texto[max(0, off - 45):off + lon + 45],
                })
        estado["avisos"] = len(avisos)
        return avisos, estado
    except Exception as e:  # noqa: BLE001 - degradació declarada
        estado.update({"usado": False, "motivo": type(e).__name__})
        _LT_ESTADO_CACHE.update({"cuando": 0.0, "estado": None})
        return [], estado



# Caché de revisión por contenido (v4.0.4): corregir ortografía y después
# puntuación sobre el MISMO texto ya no recorre el libro dos veces; la
# segunda llamada con el mismo (texto, idioma, modos) sale de aquí.
_CACHE_REVISION = {}
_CACHE_REVISION_MAX = 6


def revisar(texto, idioma=None, profunda=False, modos=None):
    """Informe completo para la interfaz.

    Dos pasadas a propósito: primero las CONVERSIONES (puntos suspensivos,
    comillas de cierre) y después el ESPACIADO sobre el texto ya convertido. Si
    se hicieran a la vez, una regla tapaba la otra: «pensando … y» se quedaba
    sin convertir y «pronto»,dijo» se quedaba sin su espacio.

    `modos`: subconjunto de motores (p. ej. ("puntuacion",) para la pestaña
    de puntuación, que antes ejecutaba TODOS los motores y filtraba).

    Avisos (contrato para la interfaz, campos NUEVOS que no rompen los
    de siempre):
        "avisos": [{"codigo": "lexico_ausente" | "lexico_insuficiente"
                    | "cobertura_idioma" | "languagetool_no_disponible"
                    | "languagetool_parcial", "nivel": "aviso",
                    "mensaje": str, "idioma": str,
                    "lexico_palabras": int (solo léxico),
                    "motores_afectados": [str]}]
                  Lista siempre presente; vacía si todo va bien. La
                  interfaz debe mostrar cada `mensaje` de forma
                  visible junto al contador de errores.
        "aviso_lexico": str | None   (atajo: mensaje del aviso de
                  léxico, para mostrarlo sin recorrer la lista)
        "aviso_cobertura": str | None (como antes)
        "lexico_disponible": bool | None (None = no hacía falta,
                  p. ej. modo solo puntuación o idioma sin léxico)
        "lexico_palabras": int | None
        "lexico_idioma": str | None
        "languagetool": {activado, disponible, usado, parcial, motivo,
                         avisos} — estado real del motor opcional; si no
                         responde, hay aviso visible y la corrección
                         local sigue (degradación declarada).
    Sin léxico, la ortografía de palabras desconocidas no se comprueba
    y un «0 errores» NO garantiza que el texto esté correcto: por eso
    el aviso es obligatorio, no decorativo.
    """
    # La clave incluye el tamaño de los léxicos: si el léxico aparece
    # (o desaparece) entre dos revisiones del mismo texto, el resultado
    # guardado ya no vale y no debe servirse con el aviso equivocado.
    _lt_clave = ""
    if not modos:
        # Si LanguageTool apareix o cau entre dues revisions, el
        # resultat guardat no val: la clau porta el seu estat real.
        _lt = estado_languagetool()
        _lt_clave = "%s|%s|%s" % (_lt.get("activado"),
                                  _lt.get("disponible"),
                                  _lt.get("url"))
    clave = hashlib.sha256(
        (texto + "\x00" + str(idioma) + "\x00" + ",".join(modos or ())
         + "\x00" + str(len(_LEXICO.get("es") or {}))
         + "\x00" + str(len(_LEXICO.get("ca") or {}))
         + "\x00" + _lt_clave)
        .encode("utf-8", "replace")).hexdigest()
    guardado = _CACHE_REVISION.get(clave)
    if guardado is not None:
        return copy.deepcopy(guardado)
    try:
        ctx = lds_capa.analizar(texto)
    except Exception:
        ctx = None
    errores = corregir(texto, idioma, modos=modos or ("ortografia", "tildes", "gramatica", "puntuacion", "repeticiones", "morfologia"), contexto=ctx)
    _lang = _idioma_efectivo(texto, idioma, ctx)
    _cob = ctx.cobertura if (ctx and ctx.idioma) else "completa"
    if _lang == "ar":
        _cob = "parcial"
    elif _lang in _NO_LATINOS:
        _cob = "ninguna"
    elif _lang == "desconocido":
        _cob = "desconocido"
    _propias = (_lang == "es" and _cob == "completa")
    # LanguageTool local (opcional). Els seus avisos es barregen
    # deduplicant per solape ANTES de calcular el text corregit:
    # abans el corregit es calculava sense LT i els seus encerts
    # (penso→pensó, apunto→a punto…) no s'aplicaven mai, mentre els
    # falsos positius locals sí danyaven el text (26/12/2026).
    if not modos:
        errores_lt, estado_lt = _errores_languagetool(
            texto, _lang, errores)
    else:  # modos parcial: sin LT, i es diu a l'estat
        errores_lt = []
        estado_lt = {"activado": _lt_config()["activado"],
                     "disponible": False, "usado": False,
                     "parcial": False, "motivo": "modo_parcial",
                     "avisos": 0}
    if errores_lt:
        errores = errores + errores_lt
        errores.sort(key=lambda e: (e["offset"],
                                    0 if e["tipo"] != "languagetool"
                                    else 1))
        limpios, ocupado = [], -1
        for e in errores:
            if e["offset"] < ocupado and e["length"] > 0 \
                    and e.get("reemplazo") is not None:
                continue  # solape: mana el primer (propi abans que LT)
            limpios.append(e)
            if e.get("reemplazo") is not None:
                ocupado = max(ocupado,
                              e["offset"] + max(1, e["length"]))
        errores = limpios
    corregido, cambios = aplicar(texto, errores)
    if corregido != texto:
        errores2 = [e for e in corregir(corregido, idioma, modos=("puntuacion",), contexto=ctx)
                    if e["regla"] in ("espaciado_signos",
                                      "coma_ilegal_adverbio")]
        if errores2:
            corregido, cambios2 = aplicar(corregido, errores2)
            cambios += cambios2
            errores = errores + errores2
    if _propias:
        aviso_cobertura = None
    elif _lang == "ar":
        aviso_cobertura = (
            "Árabe (fuṣḥā) con reglas locales parciales: hamza, "
            "أن/إن, tanwīn adverbial, ة/ه, الذي/الذين, لم + yusivo, "
            "alif al-fāriqa, decenas tras preposición y dual. No es "
            "un análisis morfológico completo: un resultado sin "
            "errores no garantiza que el texto esté correcto. "
            "LanguageTool, si responde, añade su revisión árabe "
            "(sus sugerencias hunspell se muestran, no se aplican).")
    elif _lang in _NO_LATINOS:
        aviso_cobertura = (
            "Texto en alfabeto %s sin reglas propias: no se ha "
            "podido revisar la ortografía ni la gramática. Un "
            "resultado sin errores NO significa que el texto esté "
            "correcto." % _NO_LATINOS[_lang])
    elif _lang == "desconocido":
        aviso_cobertura = (
            "No se ha podido identificar el idioma del texto: "
            "no se ha revisado la ortografía ni la gramática y "
            "no se ha aplicado ningún cambio. Solo se muestran "
            "comprobaciones universales como sugerencia. Un "
            "resultado sin errores NO significa que el texto "
            "esté correcto; elige el idioma manualmente si lo "
            "conoces.")
    elif _lang == "ca":
        aviso_cobertura = (
            "Català amb regles pròpies parcials: ortografia per lèxic, "
            "gramàtica local (concordança, pronoms febles, "
            "preposicions, apostrofació) i comprovacions universals. "
            "No és una anàlisi sintàctica completa; LanguageTool, si "
            "respon, hi afegeix la seva revisió.")
    else:
        aviso_cobertura = (
            "Idioma «%s» sin reglas propias: se aplican solo "
            "las comprobaciones universales (puntuación, "
            "espacios y repeticiones)." % _lang)
    # ── Léxico ausente/vacío: aviso visible, nunca degradación muda ──
    modos_efectivos = modos or ("ortografia", "tildes", "gramatica",
                                "puntuacion", "repeticiones",
                                "morfologia")
    avisos = []
    if aviso_cobertura:
        avisos.append({"codigo": "cobertura_idioma", "nivel": "aviso",
                       "mensaje": aviso_cobertura, "idioma": _lang,
                       "motores_afectados": []})
    if not modos and _lang != "desconocido" \
            and estado_lt.get("activado") \
            and not estado_lt.get("usado"):
        if estado_lt.get("motivo") == "idioma_no_soportado":
            mensaje_lt = (
                "LanguageTool no revisa el idioma «%s»: se ha "
                "aplicado solo la corrección local. Un resultado "
                "sin errores no garantiza que el texto esté "
                "correcto." % _lang)
        else:
            mensaje_lt = (
                "LanguageTool no ha respondido (%s): se ha "
                "aplicado solo la corrección local. Un resultado "
                "sin errores no garantiza que el texto esté "
                "correcto."
                % (estado_lt.get("motivo") or "sin respuesta"))
        avisos.append({
            "codigo": "languagetool_no_disponible", "nivel": "aviso",
            "mensaje": mensaje_lt,
            "idioma": _lang, "motores_afectados": ["languagetool"]})
    if estado_lt.get("parcial"):
        avisos.append({
            "codigo": "languagetool_parcial", "nivel": "aviso",
            "mensaje": ("LanguageTool solo ha revisado los primeros "
                        "%d caracteres (sostre de la revisió); la "
                        "corrección local sí ha recorrido todo el "
                        "texto." % _lt_config()["max_chars"]),
            "idioma": _lang, "motores_afectados": ["languagetool"]})
    aviso_lexico = None
    lexico_disponible = None
    lexico_palabras = None
    lexico_idioma = None
    # Solo avisa si la ortografía se ha pedido y de verdad se ejecuta
    # (es con cobertura completa, o ca/gl): en modo solo puntuación el
    # léxico no interviene y avisar sería ruido falso.
    if "ortografia" in modos_efectivos and (_propias
                                            or _lang in ("ca", "gl")):
        lexico_idioma = _lang if _lang in _IDIOMAS_LEXICO else "es"
        estado = estado_lexico(lexico_idioma)
        lexico_disponible = estado["disponible"]
        lexico_palabras = estado["palabras"]
        if not lexico_disponible:
            nombre_idioma = {"es": "castellano",
                             "ca": "catalán"}[lexico_idioma]
            detalle = ("no se ha encontrado el archivo del léxico "
                       "de %s" % nombre_idioma
                       if estado["motivo"] == "ausente" else
                       "el léxico de %s está vacío" % nombre_idioma
                       if estado["motivo"] == "vacio" else
                       "el léxico de %s solo tiene %d palabras"
                       % (nombre_idioma, lexico_palabras))
            aviso_lexico = (
                "Corrección incompleta: %s, así que la ortografía de "
                "las palabras desconocidas no se ha podido comprobar. "
                "El resto de reglas sí se ha aplicado, pero un "
                "resultado sin errores no garantiza que el texto esté "
                "correcto." % detalle)
            avisos.append({
                "codigo": ("lexico_ausente" if lexico_palabras == 0
                           else "lexico_insuficiente"),
                "nivel": "aviso", "mensaje": aviso_lexico,
                "idioma": lexico_idioma,
                "lexico_palabras": lexico_palabras,
                "motores_afectados": ["ortografia"]})
    if _lang == "ar":
        motores = ["gramatica_ar"]
    elif _lang in _NO_LATINOS:
        motores = []
    elif _lang == "ca":
        motores = ["ortografia", "gramatica_ca", "puntuacion",
                   "repeticiones"]
        if lexico_disponible:
            motores.insert(0, "lexico_ca")
    elif not _propias:
        motores = ["universales"]
    elif lexico_disponible is False:
        # No se declara un léxico que no está ni una ortografía que no
        # ha podido comprobar nada.
        motores = ["tildes", "morfologia", "gramatica", "puntuacion",
                   "repeticiones"]
    else:
        motores = ["lexico_%s" % _lang, "ortografia", "tildes",
                   "morfologia", "gramatica", "puntuacion",
                   "repeticiones"]
    if estado_lt.get("usado"):
        motores.append("languagetool")
    resultado = {
        "errores": errores,
        "texto_corregido": corregido,
        "cambios": cambios,
        "idioma": _lang,
        "confianza_idioma": (ctx.confianza_idioma if ctx else None),
        "cobertura": _cob,
        "aviso_cobertura": aviso_cobertura,
        "avisos": avisos,
        "aviso_lexico": aviso_lexico,
        "lexico_disponible": lexico_disponible,
        "lexico_palabras": lexico_palabras,
        "lexico_idioma": lexico_idioma,
        "languagetool": estado_lt,
        "motores": motores,
    }
    if len(_CACHE_REVISION) >= _CACHE_REVISION_MAX:
        _CACHE_REVISION.pop(next(iter(_CACHE_REVISION)), None)
    _CACHE_REVISION[clave] = copy.deepcopy(resultado)
    return resultado


def reglas():
    """Reglas disponibles (para documentación y pruebas)."""
    return {
        "ortografía": ["ortografia", "lusismo", "tilde_faltante"],
        "tildes": ["tu_tu", "el_el", "mi_mi", "se_se", "mas_mas",
                   "esta_esta", "has_haz", "solo", "dio",
                   "infinitivo_tilde", "interrogativa_directa", "estas_estas",
                   "porque_por_que", "interrogativa_indirecta"],
        "gramática": ["haber_impersonal", "conc_numero_det",
                      "conc_numero_sing", "conc_sujeto_verbo",
                      "conc_pronombre_verbo", "tilde_verbal_tercera",
                      "dequeismo", "sino_si_no", "conmigo",
                      "van_a_infinitivo"],
        "puntuación": ["espaciado_signos", "signo_duplicado",
                       "apertura_interrogacion",
                       "apertura_exclamacion", "suspensivos", "vocativo",
                       "coma_ilegal_sujeto", "coma_ilegal_adverbio",
                       "enumeracion", "subordinada_inicial",
                       "conector_adversativo", "comilla_sin_cierre",
                       "exclamativa_sin_signos", "coma_adverbio_adjetivo",
                       "inciso_coordinado"],
        "repeticiones": ["repeticion"],
        "gramàtica_ca": (lds_gramatica_ca.reglas()
                         if lds_gramatica_ca else []),
        "gramatica_ar": (lds_gramatica_ar.reglas()
                         if lds_gramatica_ar else []),
    }


if __name__ == "__main__":        # pragma: sin cobertura
    import time
    t0 = time.time()
    _cargar("es")
    print("léxico es: %d palabras · índice: %d claves (%.1fs)"
          % (len(_LEXICO["es"]), len(_INDICE_DEL["es"]), time.time() - t0))
    for grupo, lista in reglas().items():
        print("  %-12s %d reglas" % (grupo, len(lista)))
