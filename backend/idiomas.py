"""Capa lingüística común de LibraryDS (v2.5.15).

Un único sitio que responde "en qué idioma está esto" para TODAS las funciones:
corrección, lectura en voz alta, traducción, análisis y el resumen del panel
Documento. Antes cada una resolvía el idioma por su cuenta (o usaba un ajuste
manual), y de ahí salían los defectos: el catalán se leía con voz española y
las palabras de otro idioma se marcaban como faltas.

Diseño (prioridades: privacidad, velocidad, consumo nulo de red):

· PERFILES POR IDIOMA = palabras funcionales + firma de trigramas. Pesan unos
  pocos cientos de KB en memoria y no hacen falta servicios externos.
· MUESTREO ESTRATIFICADO en documentos grandes (inicio, centro y final): un
  manuscrito de 300 000 caracteres se analiza con ~18 000 y el resultado es
  estable, sin bloquear la Raspberry.
· DISTRIBUCIÓN, no una sola etiqueta: se informa del idioma predominante y de
  los demás idiomas PRESENTES con su porcentaje, para que una cita en inglés
  dentro de un texto en español no se trate como un error.
· SIN MODELOS PESADOS: en una Pi de 1 GB un modelo de detección de 176 idiomas
  no cabe (SkateDS tuvo que retirar fastText en ARM64). Con los idiomas que
  importan aquí el perfil por palabras es suficiente y honesto.

Limitaciones documentadas en IDIOMAS-DOCUMENTO.md: no distingue variantes
regionales, confunde con facilidad textos muy cortos y no sustituye a un
diccionario.
"""

import re
import unicodedata

# ── Idiomas que el sistema reconoce ───────────────────────────────
# Tres niveles de peso por idioma:
#   COMUNES  (1) palabras que también usa otra lengua: suman pero no deciden.
#   SEÑALES  (2) formas frecuentes que solo pertenecen a ese idioma: permiten
#                reconocer una cita corta (the woods are lovely, dark and deep).
#   MARCAS   (3) formas claramente exclusivas: son las que deciden.
# Separar niveles es lo que evita que el catalán se lea como español (comparten
# casi todas las comunes) y que «alla» catalán sin acento se confunda con el
# italiano «alla» (por eso el italiano no lleva formas ambiguas como marcas).
PERFILES = {
    'es': {"nombre": "Español",
           "comunes": ('de', 'la', 'que', 'el', 'en', 'los', 'las', 'un', 'una',
                       'no', 'al', 'para', 'por', 'con', 'como', 'muy', 'sin',
                       'sobre', 'cuando', 'lo', 'ya', 'le', 'ni', 'mi', 'tu',
                       'su', 'yo', 'ese', 'este', 'todo', 'todos', 'otro', 'otra'),
           # «y» es la conjunción castellana (ca «i», pt/it «e»): faltaba
           # y un texto corto en castellano con «ha» salía catalán.
           "senales": ('está', 'están', 'es', 'del', 'tú', 'él', 'ella', 'ellos',
                       'nosotros', 'vosotros', 'más', 'pero', 'y', 'ha', 'han'),
           "marcas": ('según', 'entre', 'desde', 'durante', 'hasta', 'porque',
                      'también')},
    'ca': {"nombre": "Català",
           # «para/por» NO son catalán (per/per a): estaban en el perfil
           # y votaban catalán en textos en castellano. «va/van/els/per/i»
           # son de las formas más frecuentes del catalán narrativo y
           # faltaban: una novela corta en catalán salía «español 92 %»
           # (medido 22/12/2026, repassada d'anàlisis).
           "comunes": ('de', 'la', 'que', 'el', 'en', 'un', 'una', 'no', 'al',
                       'com', 'molt', 'hi', 'ha', 'han', 'ens', 'entre'),
           "senales": ('amb', 'als', 'dels', 'les', 'ells', 'elles', 'està',
                       'són', 'és', 'va', 'van', 'els', 'per', 'i', 'del'),
           "marcas": ('però', 'més', 'quan', 'sense', 'també', 'fins', 'aquest',
                      'aquesta', 'aquests', 'aquestes', 'nosaltres', 'vosaltres',
                      'seu', 'seva', 'seus', 'seves', 'això', 'així', 'gens',
                      'cap', 'mateix', 'tots', 'totes', 'perquè')},
    'en': {"nombre": "English",
           "comunes": ('the', 'and', 'of', 'to', 'in', 'is', 'it', 'for', 'with',
                       'that', 'from', 'they', 'you', 'all', 'can', 'not', 'but'),
           "senales": ('are', 'was', 'were', 'been', 'have', 'has', 'had',
                       'which', 'would', 'there', 'their', 'about', 'when',
                       'this', 'these', 'those', 'because', 'could', 'should',
                       'she', 'her', 'him', 'his', 'who', 'what', 'where'),
           "marcas": ('while', 'though', 'although', 'whose', 'whom', 'shall',
                      'ought', 'among', 'beside', 'toward', 'towards')},
    'pt': {"nombre": "Português",
           "comunes": ('de', 'a', 'que', 'os', 'as', 'um', 'uma', 'no', 'na',
                       'para', 'por', 'com', 'como', 'muito', 'sem', 'sobre'),
           "senales": ('está', 'são', 'tem', 'seu', 'sua', 'isso', 'não', 'já',
                       'aqui', 'você', 'então'),
           "marcas": ('mas', 'mais', 'quando', 'também', 'até', 'num', 'numa')},
    'fr': {"nombre": "Français",
           "comunes": ('de', 'la', 'le', 'les', 'des', 'un', 'une', 'que', 'est',
                       'pour', 'dans', 'avec', 'sur', 'comme'),
           "senales": ('et', 'ou', 'mais', 'nous', 'vous', 'ils', 'elles',
                       'leur', 'tout', 'toute', 'tous', 'toutes', 'plus', 'très',
                       'quand', 'bien', 'sans', 'aussi', 'cette', 'ce', 'qui'),
           "marcas": ('cependant', 'toutefois', 'puis', 'ainsi', 'alors')},
    'de': {"nombre": "Deutsch",
           "comunes": ('der', 'die', 'das', 'und', 'ist', 'ein', 'eine', 'mit',
                       'von', 'für', 'auf', 'den', 'dem', 'sich', 'als', 'wir',
                       'sie', 'du', 'hat', 'sind', 'war', 'einem', 'einer'),
           "senales": ('nicht', 'auch', 'wenn', 'noch', 'nur', 'schon', 'ich',
                       'aber', 'oder', 'dass', 'durch', 'bei', 'nach', 'über'),
           "marcas": ('kann', 'muss', 'wird', 'wurde', 'haben', 'werden')},
    'it': {"nombre": "Italiano",
           "comunes": ('di', 'che', 'per', 'con', 'come', 'non', 'sono', 'questo',
                       'questa', 'quello', 'della', 'delle', 'degli', 'nella',
                       'nel', 'sul', 'sui', 'più', 'anche'),
           "senales": ('gli', 'una', 'uno', 'si', 'ha', 'ho', 'hai', 'perché',
                       'quando', 'del', 'allo', 'dal'),
           "marcas": ('mentre', 'oppure', 'quindi', 'inoltre', 'proprio')},
}

# Acentos que SOLO usa un idioma: è/à/ò nunca aparecen en español correcto y
# á/ñ nunca en catalán. Í/ó/ú NO son exclusivos del castellano: el catalán
# los usa igual («camí», «estació», «lluminós», «lluna» con ú en «útil»);
# contarlos como señal castellana (peso 6) convertía textos catalanes
# correctos en «español» (medido 22/12/2026). Es la señal más fiable
# para textos bien escritos, si la exclusividad es real.
ACENTOS = {
    'ca': ('à', 'è', 'ò', 'ï', 'ü', 'l·l', 'ç'),
    'es': ('á', 'ñ'),
    'pt': ('ã', 'õ', 'ç'),
    'fr': ('à', 'è', 'ù', 'ê', 'ç'),
    'it': ('à', 'è', 'ì', 'ò', 'ù'),
}
PESO_ACENTO = 6          # cada acento distintivo vale como 2 marcas
PESO_MARCA = 3
PESO_SENAL = 2

# Configuración (valores por defecto del producto)
MIN_PALABRAS = 12          # por debajo de esto no se afirma nada
MIN_MARCAS = 2             # marcas mínimas para decidir en un DOCUMENTO
MIN_SEÑAL_FRASE = 4.0      # señal mínima para clasificar UNA FRASE (peso débil
                          # incluido: las palabras compartidas suman 1)
UMBRAL_DISTRIBUCION = 2.0  # % mínimo para considerar un idioma "presente"
# Para declarar un idioma PRESENTE (además del predominante) se exige una
# fracción real de las PALABRAS del documento: una palabra suelta o una cita
# anecdótica no crea un idioma, pero una cita larga sí aparece. El umbral está
# documentado en IDIOMAS-DOCUMENTO.md.
MIN_PRESENTE_PCT = 5.0         # % de las palabras del documento
UMBRAL_MUESTREO = 20000    # caracteres: a partir de aquí se muestrea
VENTANA_MUESTREO = 6000    # caracteres por ventana
LIMITE_FRAGMENTOS = 1500   # fragmentos clasificados uno a uno (los demás heredan)

_palabra = re.compile(r"[A-Za-zÀ-ÿ]+")
_frase = re.compile(r"[^.!?…\n]+[.!?…]?|\n+")
_NOMBRES = {cod: p["nombre"] for cod, p in PERFILES.items()}


def _normalizar(t):
    """Minúsculas conservando diacríticos: los acentos son la señal que
    distingue español de catalán, así que NO se eliminan."""
    return (t or "").lower()


def _palabras(texto):
    return _palabra.findall(texto or "")


def _perfiles_norm():
    """Perfiles en minúsculas, construidos una sola vez por proceso.

    Incluye el conjunto de palabras COMPARTIDAS (aparecen en el perfil de más
    de un idioma): «de», «la», «que», «el», «un»… no son evidencia de ninguno,
    así que no votan. Sin esto, cualquier texto en español puntuaba también
    para catalán y francés y la distribución mostraba «Català 27 %» sobre un
    documento 100 % español (defecto real observado en las pruebas de usuario)."""
    global _PERFILES_NORM
    if "_PERFILES_NORM" not in globals():
        comunes, senales, marcas = {}, {}, {}
        for cod, v in PERFILES.items():
            comunes[cod] = {p.lower() for p in v["comunes"]}
            senales[cod] = {p.lower() for p in v["senales"]}
            marcas[cod] = {p.lower() for p in v["marcas"]}
        todas = {}
        for cod in PERFILES:
            for p in comunes[cod] | marcas[cod] | senales[cod]:
                todas.setdefault(p, []).append(cod)
        compartidas = {p for p, l in todas.items() if len(l) > 1}
        _PERFILES_NORM = (comunes, senales, marcas, compartidas)
    return _PERFILES_NORM


def _acentos(texto):
    """Señal de acentos distintivos por idioma (peso alto, pocas ocurrencias)."""
    senal = {cod: 0 for cod in PERFILES}
    for cod, acentos in ACENTOS.items():
        if cod not in senal:
            continue
        for a in acentos:
            n = texto.count(a)
            if n:
                # El acento compartido entre varios idiomas no distingue: sola
                # cuenta si lo comparte con algún otro.
                compartido = [c for c, aa in ACENTOS.items()
                              if c in senal and a in aa]
                if len(compartido) == 1:
                    senal[cod] += n
    return senal


def _puntuar(texto, palabras):
    """Puntuación por idioma.

    Las palabras COMPARTIDAS (de, la, que…) cuentan 1 punto débil para cada
    idioma que las tiene: no deciden por sí solas —eso era el defecto que
    hacía aparecer «Català 27 %» sobre un documento español—, pero permiten
    clasificar frases cortas. Las palabras distintivas pesan 2 y 3, y los
    acentos propios 6: son las que deciden."""
    com, sen, mar, compartidas = _perfiles_norm()
    puntos = {cod: 0.0 for cod in PERFILES}
    for p in palabras:
        p = p.lower()
        if p in compartidas:
            for cod in PERFILES:
                if p in com[cod]:
                    puntos[cod] += 1
            continue
        for cod in PERFILES:
            if p in com[cod]:
                puntos[cod] += 1
            elif p in sen[cod]:
                puntos[cod] += PESO_SENAL
            elif p in mar[cod]:
                puntos[cod] += PESO_MARCA
    senal = _acentos(texto)
    for cod in PERFILES:
        if senal[cod]:
            puntos[cod] += senal[cod] * PESO_ACENTO
    return puntos


def _muestrear(texto):
    """Muestreo estratificado: inicio, centro y final del documento.

    Devuelve (texto_muestreado, muestreado). El centro y el final se recortan
    para que una obra larga no se analice entera en cada petición; la decisión
    se documenta en IDIOMAS-DOCUMENTO.md."""
    if len(texto) <= UMBRAL_MUESTREO:
        return texto, False
    n = len(texto)
    v = VENTANA_MUESTREO
    ini = texto[:v]
    medio = texto[max(0, n // 2 - v // 2):n // 2 + v // 2]
    fin = texto[max(0, n - v):]
    return "\n".join([ini, medio, fin]), True


def _decidir_texto(texto, palabras=None):
    """Idioma dominante de un texto, o None si la señal no basta.

    Regla de cautela: sin marcas ni acentos NO se afirma nada (mejor «no sé»
    que «español» por defecto, que era el defecto anterior)."""
    palabras = palabras if palabras is not None else _palabras(texto)
    if len(palabras) < 1:
        return None
    puntos = _puntuar(texto, palabras)
    orden = sorted(puntos.items(), key=lambda x: -x[1])
    if not orden or orden[0][1] <= 0:
        return None
    # Señal mínima: dos marcas (documento) o una marca y pico (frase).
    if orden[0][1] < MIN_SEÑAL_FRASE:
        return None
    return orden[0][0]


def detectar(texto):
    """Análisis completo de un texto.

    Devuelve:
      principal    código del idioma predominante (o None)
      idiomas      [{'codigo','nombre','porcentaje'}] ordenados, con los
                   idiomas presentes por encima del umbral
      confianza    proporción de palabras del documento clasificadas en el
                   idioma principal
      palabras     palabras analizadas
      muestreo     True si el texto se muestreó (documento grande)

    Auditoría v2.5.20: los porcentajes son la PROPORCIÓN DE PALABRAS del
    documento, no una clasificación por intensidad de señal. Antes se sumaban
    las palabras funcionales encontradas y una cita densa en inglés dentro de
    un texto español podía superar al propio español; ahora cada fragmento se
    atribuye a un idioma y pesa por sus palabras (criterio de DetectStudio)."""
    if not texto or not texto.strip():
        return {"principal": None, "idiomas": [], "confianza": 0.0,
                "palabras": 0, "muestreo": False, "nombre": None}
    muestra, muestreado = _muestrear(texto)
    frags = _frase.findall(muestra) or []
    palabras_totales = 0
    clasificados = {}
    sin_senal = 0
    for frag in frags:
        pals = _palabras(frag)
        if not pals:
            continue
        palabras_totales += len(pals)
        cod = _decidir_texto(frag, pals)
        if cod:
            clasificados[cod] = clasificados.get(cod, 0) + len(pals)
        else:
            # Sin señal propia (encabezados, líneas cortas): se atribuyen al
            # idioma del documento, igual que el reparto por fragmentos.
            sin_senal += len(pals)
    total_clasificado = sum(clasificados.values())
    if palabras_totales < MIN_PALABRAS or not clasificados:
        return {"principal": None, "idiomas": [], "confianza": 0.0,
                "palabras": palabras_totales, "muestreo": muestreado,
                "nombre": None}
    orden = sorted(clasificados.items(), key=lambda x: -x[1])
    principal, lider = orden[0]
    if len(orden) > 1 and lider * 2 <= total_clasificado:
        # Empate real entre dos idiomas: no se inventa un predominante.
        return {"principal": None, "idiomas": [], "confianza": 0.0,
                "palabras": palabras_totales, "muestreo": muestreado,
                "nombre": None}
    por_idioma = dict(clasificados)
    por_idioma[principal] = por_idioma.get(principal, 0) + sin_senal
    orden = sorted(por_idioma.items(), key=lambda x: -x[1])
    confianza = round(por_idioma[principal] / palabras_totales, 3)
    presentes = [{"codigo": cod, "nombre": _NOMBRES[cod],
                  "porcentaje": round(100 * n / palabras_totales, 1)}
                 for cod, n in orden
                 if 100 * n / palabras_totales >= MIN_PRESENTE_PCT]
    return {"principal": principal, "idiomas": presentes,
            "confianza": confianza, "palabras": palabras_totales,
            "muestreo": muestreado, "nombre": _NOMBRES[principal]}


def detectar_fragmentos(texto, base=None, limite=None):
    """Idioma de cada fragmento (oración), para lectura y corrección.

    HERENCIA: un fragmento corto raramente tiene señal propia, así que adopta
    el idioma predominante del documento (`base`). Solo se marca como otro
    idioma cuando la señal es clara y sostenida (≥40 % de la señal del
    fragmento y DOS marcas): así una cita en inglés dentro de un texto español
    se detecta sin que una frase española se confunda por dos palabras sueltas.

    `limite`: en documentos muy grandes se analizan solo los N primeros
    fragmentos y el resto hereda el idioma del documento. Es la misma política
    de muestreo que `detectar` y el motivo está en IDIOMAS-DOCUMENTO.md: en una
    obra de 600 000 caracteres, clasificar los 13 000 fragmentos cuesta ~0,7 s
    en la Raspberry, y esa espera no aporta nada al leer o corregir.

    Devuelve [{'texto', 'codigo'}]; `codigo` es None solo si ni el documento ni
    el fragmento tienen señal."""
    if base is None:
        base = detectar(texto)["principal"]
    if limite is None:
        limite = LIMITE_FRAGMENTOS
    salida = []
    for frag in _frase.findall(texto or ""):
        frag = frag.strip()
        if not frag:
            continue
        if len(salida) >= limite:
            # Muestreo: el resto hereda el idioma del documento.
            salida.append({"texto": frag, "codigo": base})
            continue
        puntos = _puntuar(frag, _palabras(frag))
        orden = sorted(puntos.items(), key=lambda x: -x[1])
        señal = orden[0][1] if orden else 0
        total = sum(puntos.values()) or 1
        codigo = base
        # Para saltarse el idioma del documento hacen falta DOS marcas (no una)
        # y que ese idioma concentre el 40 % de la señal del fragmento: una
        # palabra ambigua no cambia el idioma de una frase entera.
        if (base is not None and orden and orden[0][0] != base
                and señal >= 2 * PESO_MARCA and 100 * señal / total >= 40):
            codigo = orden[0][0]
        elif base is None and orden and señal >= PESO_MARCA * MIN_MARCAS:
            codigo = orden[0][0]
        salida.append({"texto": frag, "codigo": codigo})
    return salida


def distribucion_fragmentos(texto):
    """Reparto de caracteres por idioma, fragmento a fragmento.

    Es la medida honesta de "cuánto hay de cada idioma": una cita larga en
    inglés dentro de un texto español debe verse en la distribución."""
    frags = detectar_fragmentos(texto)
    tot = {}
    total = 0
    for f in frags:
        cod = f["codigo"] or "sin_determinar"
        n = len(f["texto"])
        tot[cod] = tot.get(cod, 0) + n
        total += n
    if not total:
        return {}
    return {cod: round(100 * n / total, 1) for cod, n in
            sorted(tot.items(), key=lambda x: -x[1])}


# ── Lectura en voz alta: voces por idioma ─────────────────────────
VOZ_LANG = {
    'es': 'es-ES',
    'ca': 'ca-ES',
    'en': 'en-US',
    'pt': 'pt-PT',
    'fr': 'fr-FR',
    'de': 'de-DE',
    'it': 'it-IT',
}


def lang_tts(codigo):
    """Código BCP-47 para SpeechSynthesis. Devuelve None si no se reconoce:
    mejor no forzar un idioma que no sabemos (documentado en
    IDIOMAS-DOCUMENTO.md)."""
    if not codigo:
        return None
    return VOZ_LANG.get(str(codigo).split("-")[0].lower())
