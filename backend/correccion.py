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

import gzip
import os
import re
import threading

import morfologia as lds_morfologia      # noqa: E402  (conjugación generada)
import sintaxis as lds_sintaxis          # noqa: E402  (oraciones y sujetos)
import capa_linguistica as lds_capa      # noqa: E402  (capa previa, v3.5.0)

_RUTA_DATOS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "datos")
_IDIOMAS_LEXICO = ("es", "ca")
_UMBRAL_FRECUENTE = 3.0

_LEXICO = {}
_INDICE_DEL = {}
_BLOQUEO = threading.Lock()
_LISTO = set()


def _cargar(idioma):
    if idioma in _LISTO:
        return
    with _BLOQUEO:
        if idioma in _LISTO:
            return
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


def _aceptado(palabra, idioma):
    p = palabra.lower()
    if p in lexico(idioma):
        return True
    if "-" in p:
        return all(t in lexico(idioma) or len(t) <= 1 for t in p.split("-"))
    return False


# ── Recorrido del texto ───────────────────────────────────────────────────
def _palabras(texto):
    return [(m.start(), m.end(), m.group(0))
            for m in re.finditer(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ]+", texto)]


def _inicio_frase(texto, pos):
    previo = texto[max(0, pos - 2):pos]
    return not re.search(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ0-9]", previo)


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
    for ini, fin, pal in _palabras(texto):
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
            anteriores = [p.lower().strip(",") for p in texto[:ini].split()][-2:]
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
                previo = [p.lower() for p in texto[:ini].split()][-1:]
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
            previo = [p.lower() for p in texto[:ini].split()][-1:]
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


# ══════════════════════════════════════════════════════════════════════════
# 2. TILDES CONTEXTUALES
# ══════════════════════════════════════════════════════════════════════════
def tildes(texto, idioma="es", _carga=True):
    errores = []
    if _carga:
        _cargar(idioma)
    pal = _palabras(texto)

    def antes(k, n=1):
        return pal[k - n][2].lower() if k - n >= 0 else None

    def despues(k, n=1):
        return pal[k + n][2].lower() if k + n < len(pal) else None

    _gatillas = {"no", "sé", "sabes", "sabe", "sabemos", "entiende",
                 "entiendes", "comprendo", "comprendes", "dime", "dígame",
                 "preguntó", "pregunta", "explica", "explícame", "ignoro",
                 "desconozco", "se"}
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
        # se → sé
        if wl == "se" and despues(k) in {"que", "quien", "como", "cuando",
                                         "donde", "cuanto", "cual",
                                         "porque"} \
                and antes(k) in {"no", "nunca", "jamás", "ya"}:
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
        # ¿como…? → ¿Cómo…?
        if wl == "como" and texto[max(0, ini - 2):ini].endswith("¿"):
            anadir(errores, texto, "gramática", "interrogativa_directa",
                   ini, fin - ini, w,
                   "Interrogativa directa: «¿Cómo…?».",
                   "La oración es una pregunta y el interrogativo lleva tilde.",
                   reemplazo="Cómo", sugerencias=["Cómo"])
        # estas → estás tras interrogativo
        _pregunta = texto[max(0, ini - 2):ini].endswith("¿") \
            or antes(k) in {"como", "qué", "cuándo", "dónde", "cuánto", "quién"}
        if wl == "estas" and _pregunta:
            anadir(errores, texto, "gramática", "estas_estas", ini, fin - ini, w,
                   "Interrogativa: el verbo es «estás».",
                   "Detrás de un interrogativo, «estas» solo puede ser el "
                   "verbo «estar», que lleva tilde.",
                   reemplazo="estás", sugerencias=["estás"])
        # porqué → por qué
        if wl == "porqué" and antes(k) in {"entiendo", "comprendo", "sé",
                                           "ignoro", "desconozco",
                                           "pregunto", "no"}:
            anadir(errores, texto, "gramática", "porque_por_que", ini,
                   fin - ini, w,
                   "Interrogativo indirecto: «por qué».",
                   "La oración depende de un verbo de entendimiento; la "
                   "conjunción se escribe separada y con tilde.",
                   reemplazo="por qué", sugerencias=["por qué"])
        # Interrogativas indirectas: qué, quién, cómo…
        if wl in {"que", "quien", "como", "cuando", "donde", "cuanto",
                  "cual", "porque"} \
                and (antes(k) in _gatillas or antes(k, 2) in _gatillas):
            acento = {"que": "qué", "quien": "quién", "como": "cómo",
                      "cuando": "cuándo", "donde": "dónde",
                      "cuanto": "cuánto", "cual": "cuál"}.get(wl)
            if acento:
                anadir(errores, texto, "gramática", "interrogativa_indirecta",
                       ini, fin - ini, w,
                       "Interrogativo indirecto: «%s»." % acento,
                       "La oración depende de un verbo de entendimiento o de "
                       "pregunta, que exige el interrogativo con tilde.",
                       reemplazo=acento, sugerencias=[acento])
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

    def _misma_oracion(p1, p2):
        if not _limites:
            return True
        o1 = next((b for a, b in _limites if a <= p1 < b), None)
        o2 = next((b for a, b in _limites if a <= p2 < b), None)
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
        if (wl in _PRONOMBRES_PLURAL or wl in _DET_PLURAL) \
                and w3l in _VERB_SING_A_PLURAL:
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
        tercera = any(p in _DET_SING or p in ("él", "ella", "usted")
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
            if (texto[idx - 1] not in " \t"
                    and texto[idx + 1:idx + 2] not in (" ", "\n", "")):
                anadir(errores, texto, "tipografía", "raya_inciso",
                       idx, 0, "—",
                       "La raya de inciso va pegada a la palabra que sigue.",
                       "Tipografía del diálogo: espacio antes de la raya y unida "
                       "a la acotación narrativa.",
                       reemplazo=" ", sugerencias=[" "])
            continue
        sobra_antes = texto[idx - 1] in " \t"
        falta_despues = ch in ",;:" and (idx + 1 >= len(texto)
                                          or not texto[idx + 1].isspace())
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
    for signo, apertura, nombre in (("?", "¿", "interrogacion"),
                                    ("!", "¡", "exclamacion")):
        for m in re.finditer(r"(?<![%s%s])%s"
                             % (re.escape(apertura), re.escape(signo),
                                re.escape(signo)), texto):
            idx = m.start()
            if apertura in texto[max(0, idx - 120):idx]:
                continue
            principio = 0
            for m2 in re.finditer(r"[.!?…]+[\s\n]*", texto[:idx]):
                principio = m2.end()
            while principio < idx and (texto[principio].isspace()
                                       or texto[principio] in "«“\"-–—"):
                principio += 1
            anadir(errores, texto, "puntuación", "apertura_" + nombre,
                   principio, 0, signo,
                   "Falta el signo de %s de apertura («%s»)."
                   % (nombre, apertura),
                   "El español exige abrir la pregunta o la exclamación.",
                   reemplazo=apertura, sugerencias=[apertura])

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
        ini, fin = m.end(1), m.start(2)
        anadir(errores, texto, "puntuación", "vocativo", ini, fin - ini,
               m.group(2),
               "Falta la coma del vocativo: «%s, %s»." % (m.group(1), m.group(2)),
               "El nombre que llama a alguien se separa con coma del resto.",
               reemplazo=", ", sugerencias=[", "])

    # ── coma ilegal entre sujeto y verbo ──
    for m in re.finditer(r"([A-Za-zÁÉÍÓÚÜÑáéíóúüñ]+(?:\s+[a-záéíóúüñ]+){0,3})"
                         r"(,)\s+(se\s+)?([a-záéíóúüñ]+)\b", texto):
        if m.group(4).lower() not in _VERB_PLURAL_A_SING \
                and m.group(4).lower() not in _VERB_SING_A_PLURAL:
            continue
        if set(x.lower() for x in m.group(1).split()) & _ENLACE:
            continue
        anadir(errores, texto, "puntuación", "coma_ilegal_sujeto",
               m.start(2), 1, ",",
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
    for m in re.finditer(r"\b(([a-záéíóúüñ]{3,}\s+){3,})y\s+([a-záéíóúüñ]{3,})",
                         texto):
        palabras = m.group(1).split() + [m.group(3)]
        comunes = sum(1 for p in palabras if frecuencia(p, idioma) >= 2.5)
        previo = texto[:m.start()].split()
        delante = previo[-1].lower().strip(",") if previo else ""
        if comunes >= 4 and len(palabras) >= 4 \
                and delante in {"quiero", "quiere", "necesito", "necesita",
                                "compra", "compré", "trae", "lleva", "busca",
                                "necesitamos", "pedí", "encargué", "tengo",
                                "hay"}:
            union = ", ".join(palabras[:-1]) + " y " + palabras[-1]
            anadir(errores, texto, "puntuación", "enumeracion", m.start(),
                   m.end() - m.start(), " ".join(palabras),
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
    for m in re.finditer(r"«([^«»]{2,200}?)[,.]", texto):
        if "»" not in texto[m.end() - 1:m.end() + 40]:
            anadir(errores, texto, "puntuación", "comilla_sin_cierre",
                   m.end(1), 0, "»", "Faltan las comillas de cierre («»).",
                   "El fragmento entre comillas nunca se cerró.",
                   reemplazo="»", sugerencias=["»"])

    # ── exclamativa sin signos («Cuanto tiempo sin verte» → «¡Cuánto…») ──
    for m in re.finditer(r"(?:^|[.!?…]\s+|\n)\s*((cuanto|cuánto|cómo|como|"
                         r"qué|que)\b[^.?!]{4,60})", texto, re.IGNORECASE):
        if "!" in texto[m.start(1):m.end(1) + 3] \
                or "?" in texto[m.start(1):m.end(1) + 3]:
            continue
        grupo = m.group(1)
        primera = grupo.split()[0]
        acentuada = {"cuanto": "cuánto", "cuánto": "cuánto",
                     "como": "cómo", "cómo": "cómo", "que": "qué",
                     "qué": "qué"}[primera.lower()]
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
    for m in re.finditer(r"\b(muy|bastante|demasiado|tan|más|menos|"
                         r"[a-záéíóúüñ]+mente)\s*,\s*([a-záéíóúüñ]{3,})\b",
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

    def _oracion_de(pos):
        for a, b in limites:
            if a <= pos < b:
                return (a, b)
        return None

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
_PRIORIDAD_REGLA = {"suspensivos": 3, "comilla_sin_cierre": 3,
                    "tilde_verbal_tercera": 3}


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
    _lang = idioma or (contexto.idioma if contexto else None) or "es"
    _cob = (contexto.cobertura if (contexto and contexto.idioma)
            else "completa")
    _propias = (_lang == "es" and _cob == "completa")
    por_modulo = {"puntuacion": (puntuacion, {}),
                  "repeticiones": (repeticiones, {"contexto": contexto})}
    if _propias:
        por_modulo["ortografia"] = (ortografia, {"contexto": contexto})
        por_modulo["tildes"] = (tildes, {})
        por_modulo["gramatica"] = (gramatica, {})
        por_modulo["morfologia"] = (tildes_faltantes, {})
    elif _lang in ("ca", "gl"):
        por_modulo["ortografia"] = (ortografia, {"contexto": contexto})
    errores = []
    for nombre, (fn, kw) in por_modulo.items():
        if nombre in modos:
            try:
                errores.extend(fn(texto, _lang, **kw))
            except Exception:
                continue
    _PRIORIDAD = {"gramática": 2, "tildes": 2, "puntuación": 1,
                  "tipografía": 1, "lenguaje": 1, "ortografía": 0}
    _PRIORIDAD_REGLA = {"suspensivos": 3, "comilla_sin_cierre": 3,
                        "tilde_verbal_tercera": 3}

    def _clave(e):
        return (e["offset"], -max(_PRIORIDAD.get(e["tipo"], 0),
                                  _PRIORIDAD_REGLA.get(e["regla"], 0)))
    errores.sort(key=_clave)
    limpios = []
    ocupado = -1
    for e in errores:
        if e["offset"] < ocupado:
            continue
        limpios.append(e)
        ocupado = e["offset"] + max(1, e["length"])
    return limpios


def aplicar(texto, errores):
    """Devuelve el texto corregido y el número de cambios aplicados."""
    piezas, pos, cambios = [], 0, 0
    for e in errores:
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


def revisar(texto, idioma=None, profunda=False):
    """Informe completo para la interfaz.

    Dos pasadas a propósito: primero las CONVERSIONES (puntos suspensivos,
    comillas de cierre) y después el ESPACIADO sobre el texto ya convertido. Si
    se hicieran a la vez, una regla tapaba la otra: «pensando … y» se quedaba
    sin convertir y «pronto»,dijo» se quedaba sin su espacio.
    """
    try:
        ctx = lds_capa.analizar(texto)
    except Exception:
        ctx = None
    errores = corregir(texto, idioma, contexto=ctx)
    corregido, cambios = aplicar(texto, errores)
    if corregido != texto:
        errores2 = [e for e in corregir(corregido, idioma, contexto=ctx)
                    if e["regla"] in ("espaciado_signos",
                                      "coma_ilegal_adverbio")]
        if errores2:
            corregido, cambios2 = aplicar(corregido, errores2)
            cambios += cambios2
            errores = errores + errores2
    _lang = idioma or (ctx.idioma if ctx else None) or "es"
    _cob = ctx.cobertura if (ctx and ctx.idioma) else "completa"
    _propias = (_lang == "es" and _cob == "completa")
    return {
        "errores": errores,
        "texto_corregido": corregido,
        "cambios": cambios,
        "idioma": _lang,
        "confianza_idioma": (ctx.confianza_idioma if ctx else None),
        "cobertura": _cob,
        "aviso_cobertura": (None if _propias else
                            "Idioma «%s» sin reglas propias: se aplican solo "
                            "las comprobaciones universales (puntuación, "
                            "espacios y repeticiones)." % _lang),
        "motores": (["universales"] if not _propias else
                    ["lexico_%s" % _lang, "ortografia", "tildes", "morfologia",
                     "gramatica", "puntuacion", "repeticiones"]),
    }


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
    }


if __name__ == "__main__":        # pragma: sin cobertura
    import time
    t0 = time.time()
    _cargar("es")
    print("léxico es: %d palabras · índice: %d claves (%.1fs)"
          % (len(_LEXICO["es"]), len(_INDICE_DEL["es"]), time.time() - t0))
    for grupo, lista in reglas().items():
        print("  %-12s %d reglas" % (grupo, len(lista)))
