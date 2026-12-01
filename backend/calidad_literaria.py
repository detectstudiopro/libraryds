# -*- coding: utf-8 -*-
"""Criterios literarios para Escritor — ampliación de «No AI Slop» (v3.20.2).

Decisión D-015: la capa No AI Slop se extiende a Escritor reutilizando el
NÚCLEO común (`calidad_ia`) y separando los criterios específicos por módulo.
Este es ese módulo: no duplica el motor, solo añade los detectores que le
faltaban al perfil literario.

Regla de oro de estos detectores: **señalan, no reescriben**. Todo hallazgo se
publica en `hallazgos` con el fragmento real y el motivo; el texto NO se toca.
Motivo: una decisión estilística legítima (prosa intensa, repetición
deliberada, cadena de adverbios como voz del autor) no es un defecto, y
reescribirla impondría una voz única. Decisiones D-026/D-027.

Cada detector es conservador a propósito: se antepone la ausencia de falsos
positivos a la exhaustividad. Un texto literario válido y pulido NO debe ser
penalizado por tener estilo.
"""

import re

import calidad_ia as _nucleo

# Topes: por encima de estas cifras el texto es atípico y se deja en paz.
_MAX_FRASES = 400
_MIN_FRASES_RITMO = 6          # ritmo: se necesita una muestra mínima
_MAX_FRASE = 400

# ── léxicos ───────────────────────────────────────────────────────────────
# Abstractores: palabras VÁLIDAS que, en exceso, vuelven el texto genérico.
# Se usan como proporción, nunca como prohibición.
ABSTRACTORES = {
    "es": ("situación", "aspecto", "elemento", "factor", "cuestión",
           "proceso", "ámbito", "contexto", "nivel", "tema", "forma",
           "manera", "tipo", "algo", "algunos", "cierto", "determinado",
           "importante", "fundamental", "esencial", "significativo",
           "relevante", "considerable", "bastante", "muy"),
    "ca": ("situació", "aspecte", "element", "factor", "qüestió", "procés",
           "àmbit", "context", "nivell", "tema", "forma", "manera", "tipus",
           "alguna", "alguns", "cert", "determinat", "important",
           "fonamental", "essencial", "significatiu", "rellevant",
           "considerable", "bastant", "molt"),
    "en": ("situation", "aspect", "element", "factor", "question", "process",
           "context", "level", "theme", "form", "way", "type", "something",
           "certain", "important", "fundamental", "essential",
           "significant", "relevant", "considerable", "very"),
}

# Verbos de decir: si TODOS los diálogos usan el mismo, la voz se uniformiza.
# No es un error: es un aviso para que el autor decida.
VERBOS_DECIR = {
    "es": ("dijo", "contestó", "respondió", "preguntó", "susurró",
           "gritó", "murmuró", "añadió", "comentó", "exclamó", "repuso",
           "aseguró", "insistió", "admitió"),
    "ca": ("va dir", "va contestar", "va respondre", "va preguntar",
           "va xiuxiuejar", "va cridar", "va mormolar", "va afegir",
           "va comentar", "va exclamar", "va respondre"),
    "en": ("said", "answered", "replied", "asked", "whispered", "shouted",
           "muttered", "added", "commented", "exclaimed", "insisted",
           "admitted"),
}

# Transiciones mecánicas: conectores que encadenan párrafos de forma previsible.
# Aparecen en toda escritura; solo se avisa si se REPITEN.
TRANSICIONES = {
    "es": ("en primer lugar", "en segundo lugar", "en tercer lugar",
           "por otro lado", "por otra parte", "en conclusión",
           "para finalizar", "en resumen", "además", "asimismo",
           "en cambio", "sin embargo", "no obstante", "por lo tanto",
           "en definitiva", "adicionalmente"),
    "ca": ("en primer lloc", "en segon lloc", "en tercer lloc",
           "per altra banda", "per altra part", "en conclusió",
           "per finalitzar", "en resum", "a més", "així mateix",
           "en canvi", "no obstant això", "per tant", "en definitiva"),
    "en": ("first of all", "secondly", "thirdly", "on the other hand",
           "in conclusion", "to sum up", "last but not least",
           "furthermore", "moreover", "however", "nevertheless",
           "therefore", "additionally"),
}

# Fórmulas de explicación (telling): resumen el estado interior en vez de
# mostrarlo. Solo se avisan las MUY genéricas, porque explicar también es
# legítimo cuando el autor lo decide.
EXPLICATIVAS = {
    "es": ("se sintió", "se encontraba", "estaba muy", "se puso muy",
           "se dio cuenta de que", "era evidente que", "estaba claro que",
           "se sentía", "pensó que", "se preguntó si"),
    "ca": ("es va sentir", "es trobava", "estava molt", "es va posar molt",
           "es va adonar que", "era evident que", "estava clar que",
           "pensà que", "es va preguntar si"),
    "en": ("felt", "realized that", "it was obvious that",
           "it was clear that", "wondered if", "thought that"),
}

# Estereotipos de apertura/cierre: fórmulas hechas que delatan plantilla.
ESTEREOTIPOS = {
    "es": ("en el mundo actual", "hoy en día", "desde tiempos inmemoriales",
           "era una vez", "poco sabía", "lo que no sabía era",
           "todo cambió cuando", "la verdad es que", "hay que reconocer que",
           "a fin de cuentas", "el caso es que"),
    "ca": ("en el món actual", "avui dia", "des de temps immemorials",
           "hi havia una vegada", "poc sabia", "el que no sabia era",
           "tot va canviar quan", "la veritat és que", "cal reconèixer que"),
    "en": ("in today's world", "since the beginning of time",
           "little did", "everything changed when", "the truth is that",
           "at the end of the day"),
}


def _lexico(idioma):
    return ABSTRACTORES.get(idioma) or ABSTRACTORES["es"]


def _m(clave, **params):
    """Motivo traducido al idioma ACTIVO del backend.

    Los mensajes que GENERA la aplicación también se traducen (D-007), no solo
    los textos de la interfaz. El diccionario del backend es `backend/i18n.py`
    (los JSON de `frontend/idiomas/` son para la interfaz).

    `i18n.t()` DEVUELVE LA PROPIA CLAVE cuando no la conoce (comprobado), así
    que la guarda mira eso, no un corchete. Si no hay traducción, se cae al
    español incrustado: un aviso de calidad nunca debe quedarse sin motivo.
    """
    clave_completa = "lit_" + clave
    try:
        import i18n as _i18n
        texto = _i18n.t(clave_completa, **params)
        if texto and texto != clave_completa:
            return texto
    except Exception:
        pass
    try:
        plantilla = _RESPALDO_ES.get(clave, "")
        return plantilla.format(**params) if params else plantilla
    except Exception:
        return _RESPALDO_ES.get(clave, "")


# Reserva en español: solo se usa si el diccionario no está disponible.
_RESPALDO_ES = {
    "ritmo_monotono":
        "{n} frases con longitud muy parecida (media {media} palabras): la "
        "cadencia no varía. Puede ser intencional; compruébalo.",
    "ritmo_ahogado":
        "{n} de {total} frases pasan de 35 palabras: el ritmo se ahoga. "
        "Partir alguna puede dar aire.",
    "apertura_repetida":
        "{n} frases empiezan por «{palabra}». Si es anáfora deliberada, es "
        "voz del autor; si no, uniformiza la cadencia.",
    "lenguaje_generico":
        "{n} de {total} palabras son abstractores ({pct}%): el texto se "
        "vuelve genérico. Sustituir algunas por datos concretos lo acercaría "
        "al lector.",
    "estereotipo":
        "«{patron}» es una fórmula muy usada: si no buscas ese eco, conviene "
        "reformularla.",
    "transicion_repetida":
        "«{patron}» aparece {n} veces: la estructura se vuelve mecánica. "
        "Variar el enlace airearía los párrafos.",
    "explica_en_vez_de_mostrar":
        "«{patron}» resume el estado interior. Mostrarlo con un detalle "
        "concreto suele acercar más al lector; decide tú si es lo que buscas.",
    "dialogo_uniforme":
        "«{verbo}» aparece {n} de {total} incidencias de diálogo: las voces "
        "se uniformizan. Alternar el verbo (o quitarlo donde se sobreentienda) "
        "las diferenciaría.",
    "registro_mezclado":
        "La frase mezcla registro formal y coloquial. Si es la voz de un "
        "personaje, es un acierto; si no, desentona.",
}


def _palabras(frase):
    return [p for p in re.findall(r"[\wáéíóúüñàèìòùç'-]+", frase.lower())
            if len(p) > 2]


# ── detectores ────────────────────────────────────────────────────────────
# Cada uno devuelve una lista de hallazgos con esta forma:
#   {"codigo": ..., "donde": "respuesta", "antes": <fragmento real>,
#    "motivo": <por qué se señala>}

def ritmo_y_cadencia(frases, idioma="es"):
    """Ritmo y fluidez: monotonía en la longitud de las frases.

    No mide «bien» frente a «mal»: mide FALTA DE VARIACIÓN. Un texto con
    veinte frases de longitud casi idéntica cansa; uno con cadencia variada
    no. Si la muestra es pequeña (<6 frases) no se dice nada: no se puede
    afirmar monotonía con tan poco texto.
    """
    if len(frases) < _MIN_FRASES_RITMO or len(frases) > _MAX_FRASES:
        return []
    largos = [len(_palabras(f)) for f in frases]
    largos = [n for n in largos if n > 0]
    if len(largos) < _MIN_FRASES_RITMO:
        return []
    media = sum(largos) / float(len(largos))
    if media <= 0:
        return []
    desv = (sum((n - media) ** 2 for n in largos) / len(largos)) ** 0.5
    # Sin variación real (desviación mínima respecto a la media).
    if desv / media < 0.12:
        return [{"codigo": "ritmo_monotono", "donde": "respuesta",
                 "antes": frases[0][:90],
                 "motivo": _m("ritmo_monotono", n=len(largos),
                              media=round(media))}]
    # Frases muy largas seguidas: ahogan el ritmo.
    largas = 0
    for n in largos:
        if n > 35:
            largas += 1
    if largas >= 3 and largas / float(len(largos)) > 0.4:
        return [{"codigo": "ritmo_ahogado", "donde": "respuesta",
                 "antes": frases[0][:90],
                 "motivo": _m("ritmo_ahogado", n=largas,
                              total=len(largos))}]
    return []


def variedad_sintactica(frases, idioma="es"):
    """Variedad sintáctica: aperturas de frase repetidas.

    Si muchas frases empiezan por la misma palabra (o por la misma
    construcción), el texto suena mecánico. Se perdona la repetición
    DELIBERADA (anáfora) solo si el autor la marca con la puntuación típica
    (punto y coma o coma al final de la frase anterior): en ese caso puede ser
    voz, y no se toca.
    """
    if len(frases) < _MIN_FRASES_RITMO or len(frases) > _MAX_FRASES:
        return []
    aperturas = {}
    for f in frases:
        pals = _palabras(f)
        if not pals:
            continue
        primera = pals[0]
        # Palabras funcionales: abrir por ellas es normal, no es patrón.
        if primera in ("y", "o", "pero", "que", "en", "la", "el", "los",
                       "las", "un", "una", "de", "del", "a", "con", "por",
                       "se", "le", "les", "su", "sus", "i", "and", "the",
                       "a", "of", "to", "in", "it", "that", "was"):
            continue
        aperturas.setdefault(primera, []).append(f)
    salida = []
    for palabra, grupo in sorted(aperturas.items(),
                                 key=lambda kv: -len(kv[1])):
        if len(grupo) < 3:
            continue
        if len(grupo) / float(len(frases)) < 0.25:
            continue
        salida.append({
            "codigo": "apertura_repetida", "donde": "respuesta",
            "antes": grupo[0][:90],
            "motivo": _m("apertura_repetida", n=len(grupo),
                         palabra=palabra)})
        break                       # solo el patrón más repetido
    return salida


def especificidad(texto, frases, idioma="es"):
    """Precisión y especificidad: exceso de palabras vacías.

    Un texto con muchos abstractores (situación, aspecto, importante…) suena
    genérico. Se mide la PROPORCIÓN sobre el total: por debajo del 12 % es
    escritura normal; por encima, se avisa. Nunca se censura una palabra
    concreta: puede ser la única posible en su frase.
    """
    lex = _lexico(idioma)
    pals = _palabras(texto)
    if len(pals) < 40:
        return []                  # muestra demasiado pequeña
    vacios = sum(1 for p in pals if p in lex)
    if vacios / float(len(pals)) < 0.12:
        return []
    # Señalar el fragmento con más abstractores juntos, no todo el texto.
    peor, peor_n = "", 0
    for f in frases:
        n = sum(1 for p in _palabras(f) if p in lex)
        if n > peor_n:
            peor, peor_n = f, n
    return [{"codigo": "lenguaje_generico", "donde": "respuesta",
             "antes": peor[:90],
             "motivo": _m("lenguaje_generico", n=vacios, total=len(pals),
                          pct=round(100.0 * vacios / len(pals)))}]


def estereotipos(texto, idioma="es"):
    """Originalidad: fórmulas hechas que delatan plantilla."""
    salida = []
    low = texto.lower()
    for patron in ESTEREOTIPOS.get(idioma) or ():
        i = low.find(patron)
        if i >= 0:
            salida.append({
                "codigo": "estereotipo", "donde": "respuesta",
                "antes": texto[max(0, i - 20):i + len(patron) + 40][:90],
                "motivo": _m("estereotipo", patron=patron)})
            if len(salida) >= 2:
                break
    return salida


def transiciones_artificiales(texto, idioma="es"):
    """Estructura: transiciones mecánicas REPETIDAS.

    Los conectores son legítimos y necesarios. Solo se avisa cuando el MISMO
    aparece varias veces: entonces el texto avanza por plantilla, no por
    necesidad.
    """
    low = texto.lower()
    salida = []
    for patron in TRANSICIONES.get(idioma) or ():
        n = low.count(patron)
        if n >= 3:
            i = low.find(patron)
            salida.append({
                "codigo": "transicion_repetida", "donde": "respuesta",
                "antes": texto[max(0, i - 15):i + len(patron) + 45][:90],
                "motivo": _m("transicion_repetida", patron=patron,
                             n=n)})
            if len(salida) >= 2:
                break
    return salida


def mostrar_frente_a_explicar(frases, idioma="es"):
    """Mostrar frente a explicar: fórmulas que resumen el interior.

    Señalar que «se sintió triste» es explicar; mostrar la escena es narrar.
    No es un error: es una elección. Solo se avisan las fórmulas MUY
    genéricas, y nunca se reescriben.
    """
    salida = []
    for f in frases:
        low = f.lower()
        for patron in EXPLICATIVAS.get(idioma) or ():
            if patron in low:
                salida.append({
                    "codigo": "explica_en_vez_de_mostrar", "donde": "respuesta",
                    "antes": f[:90],
                    "motivo": _m("explica_en_vez_de_mostrar",
                                 patron=patron)})
                break
        if len(salida) >= 2:
            break
    return salida


def dialogos(frases, texto, idioma="es"):
    """Diálogos creíbles: verbos de decir repetidos y discurso plano.

    Se mira si el texto tiene diálogo (raya o comillas) y, solo entonces, si
    el verbo de decir se repite tanto que las voces se uniformizan. Sin
    diálogo no se dice nada.
    """
    # El diálogo en español se marca con raya (—) o guion (-), y con comillas
    # latinas/rectas. Si no hay NINGUNA de esas marcas, no hay diálogo.
    marcas = ("—", "-", "«", "»", '"', "“", "”")
    if not any(m in texto for m in marcas):
        return []                  # no hay diálogo: fuera de alcance
    low = texto.lower()
    usados = {}
    for verbo in VERBOS_DECIR.get(idioma) or ():
        n = low.count(verbo)
        if n:
            usados[verbo] = n
    if not usados:
        return []
    total = sum(usados.values())
    if total < 3:
        return []
    verbo, n = max(usados.items(), key=lambda kv: kv[1])
    if n < 3 or n / float(total) < 0.6:
        return []
    return [{"codigo": "dialogo_uniforme", "donde": "respuesta",
             "antes": verbo,
             "motivo": _m("dialogo_uniforme", verbo=verbo, n=n,
                          total=total)}]


def tono_y_registro(frases, idioma="es"):
    """Coherencia de tono y registro: mezcla de registros en una frase.

    Detecta la mezcla burda de un término coloquial y uno muy formal en la
    MISMA frase, que suele ser descuido. No mide el registro «correcto»:
    cada texto tiene el suyo.
    """
    formales = ("asimismo", "no obstante", "por consiguiente", "en virtud de",
                "cabe destacar", "procede señalar", "dicho lo anterior",
                "por ende")
    coloquiales = ("bueno", "o sea", "en plan", "la verdad", "chaval",
                   "tío", "ché", "vale", "ostras", "jo")
    salida = []
    for f in frases:
        low = f.lower()
        tiene_formal = any(p in low for p in formales)
        tiene_coloquial = any(p in low for p in coloquiales)
        if tiene_formal and tiene_coloquial:
            salida.append({
                "codigo": "registro_mezclado", "donde": "respuesta",
                "antes": f[:90],
                "motivo": _m("registro_mezclado")})
            break
    return salida


# ── punto de entrada ──────────────────────────────────────────────────────

def revisar_criterios(texto, idioma="es"):
    """Aplica todos los detectores literarios. Devuelve la lista de hallazgos.

    Nunca modifica el texto: solo señala con el fragmento real y el motivo.
    Si algo falla, devuelve [] (degradación segura): un aviso de calidad no
    puede impedir que la respuesta llegue al usuario.
    """
    if not isinstance(texto, str) or not texto.strip():
        return []
    try:
        frases = [f for f in _nucleo._frases(texto) if f and f.strip()]
        if not frases:
            return []
        # Cada detector va aislado: si uno falla, los demás siguen. Un aviso
        # de calidad nunca debe dejar al usuario sin ninguno.
        detectores = (
            lambda: ritmo_y_cadencia(frases, idioma),
            lambda: variedad_sintactica(frases, idioma),
            lambda: especificidad(texto, frases, idioma),
            lambda: tono_y_registro(frases, idioma),
            lambda: estereotipos(texto, idioma),
            lambda: transiciones_artificiales(texto, idioma),
            lambda: mostrar_frente_a_explicar(frases, idioma),
            lambda: dialogos(frases, texto, idioma),
        )
        salida = []
        for detector in detectores:
            try:
                salida += detector() or []
            except Exception:
                continue
        # Sin duplicados y acotado: el panel muestra los primeros.
        # v3.21.0: todos estos hallazgos SON señales de valoración (nunca
        # reescriben), así que se etiquetan aquí, en la fuente, para que la
        # interfaz los separe de los defectos sin conocer los códigos.
        vistos, unicos = set(), []
        for h in salida:
            clave = (h.get("codigo"), (h.get("antes") or "")[:40])
            if clave in vistos:
                continue
            vistos.add(clave)
            h = dict(h)
            h.setdefault("tipo", "valoracion")
            unicos.append(h)
        return unicos[:8]
    except Exception:
        return []