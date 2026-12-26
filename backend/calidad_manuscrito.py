# -*- coding: utf-8 -*-
"""Calidad del manuscrito de Escritor — segunda capa «No AI Slop» (v3.19.0).

Analiza el TEXTO DEL MANUSCRITO (capítulos) y propone mejoras, **sin modificar
nada automáticamente**: cada hallazgo lleva su contexto y posición, y aplicar una
sugerencia es siempre una acción explícita del usuario (que además guarda antes
una versión del capítulo).

No es un detector de palabras prohibidas: cada patrón se evalúa en su contexto y
solo se señala cuando **no aporta información concreta** o cuando rompe la
naturalidad. Las repeticiones deliberadas, la voz del autor y los recursos
estilísticos legítimos se conservan.

Reutiliza el núcleo común (`calidad_ia`) y los criterios literarios de
`calidad_escritor`: no hay un tercer motor duplicado.

Uso:

    import calidad_manuscrito
    informe = calidad_manuscrito.analizar(capitulos, "es")
"""

import re

import calidad_ia as _nucleo
import calidad_escritor as _literario

# Marcas de registro para la coherencia de tono (las mismas señales que usa el
# traductor para elegir registro; aquí sirven para detectar saltos).
_MARCAS = {
    "coloquial": ("vale", "tío", "chévere", "oye", "buf", "vaya", "jo",
                  "bueno", "claro que", "ni de broma", "para nada", "en plan",
                  "ostia", "joder", "mola", "guay", "chaval", "nena"),
    "formal": ("señor", "señora", "usted", "atentamente", "mediante",
               "conforme", "asimismo", "por la presente", "en virtud de"),
    "juridico": ("contrato", "cláusula", "artículo", "obligación",
                 "jurídico", "decreto", "acuerdo"),
    "poetico": ("susurro", "susurra", "mirada", "recuerdo", "silencio",
                "sombra", "luz", "viento", "ojos", "mano", "alma",
                "corazón", "sueño"),
}

# Palabras que no cuentan como repetición de contenido.
# Incluye las clases cerradas ca/en: sin «va/van/els/per» un texto catalán
# limpio salía con «repetición cercana» por el pasado perifrástico, y sin
# «was/she/her» pasaba igual en inglés (medido 22/12/2026).
_STOP = {"de", "la", "el", "y", "en", "los", "las", "un", "una", "que", "the",
         "and", "of", "to", "in", "is", "it", "a", "for", "on", "i", "és",
         "para", "con", "por", "su", "sus", "al", "del", "lo", "se", "le",
         "les", "es", "son", "fue", "era", "han", "hay", "with",
         # català
         "va", "van", "vaig", "vas", "vam", "vau", "els", "per", "amb",
         "no", "si", "com", "quan", "què", "qui", "on", "hi", "ho", "en",
         "ne", "em", "et", "ens", "us", "li", "són", "era", "eren",
         "està", "estan", "ha", "he", "has", "hem", "heu", "molt",
         "però", "també", "ja", "més", "tot", "tota", "tots", "totes",
         # english
         "was", "were", "she", "her", "he", "his", "they", "them",
         "their", "at", "by", "not", "but", "had", "have", "has",
         "will", "would", "could", "should", "an", "as", "be", "been",
         "are", "am", "you", "we", "my", "me", "him", "us", "our",
         "your", "this", "that", "there", "here", "when", "where",
         "which", "who", "what", "how", "all", "any", "some", "into",
         "from", "over", "under", "about", "after", "before"}

_MIN_ADJETIVOS = 4        # adjetivos en una frase antes de señalar
_VENTANA_REPETICION = 25  # palabras entre dos apariciones de la misma palabra
_MIN_RITMO = 4            # frases seguidas de longitud casi idéntica
_MAX_EXCLAMACIONES = 3    # signos de exclamación por párrafo
_MAX_DIJOS = 4            # «dijo» por párrafo


def _frases_con_pos(texto):
    """[(frase, posicion)] igual que _nucleo._frases pero con posición."""
    salida = []
    for m in re.finditer(r"[^.\n]+(?:[.;]|$)", texto):
        f = m.group(0).strip()
        if f:
            salida.append((f, m.start()))
    return salida


def _palabras_con_pos(texto):
    return [(m.group(0), m.start()) for m in
            re.finditer(r"[\wáéíóúüñàèéëïòóúç']+", texto, re.I)]


def _parrafos(texto):
    """[(parrafo, posicion)] sin vacíos."""
    salida = []
    for m in re.finditer(r"[^\n]+", texto):
        p = m.group(0).strip()
        if p:
            salida.append((p, m.start()))
    return salida


def _marcas_registro(texto):
    bajas = texto.lower()
    return {k: sum(bajas.count(m) for m in v) for k, v in _MARCAS.items()}


_MOTIVOS = {
    "cliche": {
        "es": "Expresión hecha: sirve para cualquier texto, no para este.",
        "ca": "Expressió feta: serveix per a qualsevol text, no per a aquest.",
        "en": "Cliche: it would fit any text, not this one."},
    "frase_vacia": {
        "es": "Frase sin contenido concreto: ni dato ni imagen.",
        "ca": "Frase sense contingut concret: ni dada ni imatge.",
        "en": "Sentence with no concrete content: no fact, no image."},
    "adverbios_cadena": {
        "es": "Encadenamiento de adverbios en -mente: pesa y cansa.",
        "ca": "Encadenament d'adverbis en -ment: pesa i cansa.",
        "en": "Chained -ly adverbs: heavy and tiring."},
    "repeticion_cercana": {
        "es": "Misma palabra muy seguida: busca un sinónimo o córtala.",
        "ca": "Mateixa paraula molt seguida: busca un sinònim o retalla-la.",
        "en": "Same word very close together: use a synonym or cut it."},
    "adjetivos_acumulados": {
        "es": "Descripción con adjetivos apilados: elige el que importa.",
        "ca": "Descripció amb adjectius apilats: tria el que importa.",
        "en": "Description with piled-up adjectives: pick the one that matters."},
    "ritmo_artificial": {
        "es": "Varias frases seguidas con la misma longitud: suena mecánico.",
        "ca": "Diverses frases seguides amb la mateixa llargada: sona mecànic.",
        "en": "Several sentences in a row with the same length: sounds mechanical."},
    "exclamaciones_excesivas": {
        "es": "Demasiados signos de exclamación en un párrafo: baja la voz.",
        "ca": "Massa signes d'exclamació en un paràgraf: baixa la veu.",
        "en": "Too many exclamation marks in one paragraph: lower the voice."},
    "dijo_repetido": {
        "es": "«dijo» muy repetido en un párrafo: varía la etiqueta.",
        "ca": "«digué» molt repetit en un paràgraf: varia l'etiqueta.",
        "en": "Very repeated 'said' in one paragraph: vary the tag."},
    "salto_tono": {
        "es": "Cambio brusco de registro respecto al párrafo anterior.",
        "ca": "Canvi brusc de registre respecte al paràgraf anterior.",
        "en": "Abrupt register change from the previous paragraph."},
}


def _motivo(codigo, idioma):
    return _MOTIVOS.get(codigo, {}).get(idioma,
                                        _MOTIVOS.get(codigo, {}).get("es", ""))


def _contexto(texto, pos, largo=70):
    ini = max(0, pos - 30)
    fin = min(len(texto), pos + largo)
    return _nucleo._limpiar_espacios(texto[ini:fin])


def analizar(capitulos, idioma="es"):
    """Analiza los capítulos y devuelve el informe de calidad.

    `capitulos`: lista de {id, titulo, contenido}. No modifica nada.
    Devuelve {resumen: {...}, hallazgos: [...]}.
    """
    idioma = idioma if idioma in ("es", "ca", "en") else "es"
    hallazgos = []
    por_capitulo = []
    for cap in capitulos or []:
        cid = cap.get("id", "")
        titulo = cap.get("titulo", "")
        texto = str(cap.get("contenido") or "")
        if not texto.strip():
            continue
        n_antes = len(hallazgos)
        _analizar_capitulo(texto, cid, titulo, idioma, hallazgos)
        nuevos = len(hallazgos) - n_antes
        if nuevos:
            por_capitulo.append({"capitulo": titulo, "id": cid,
                                 "hallazgos": nuevos})

    con_texto = [c for c in (capitulos or [])
                 if str(c.get("contenido") or "").strip()]
    resumen = {
        "capitulos_analizados": len(con_texto),
        "palabras": sum(len(str(c.get("contenido") or "").split())
                        for c in con_texto),
        "hallazgos": len(hallazgos),
        "por_capitulo": por_capitulo[:20],
        "por_codigo": _contar(hallazgos),
        "idioma": idioma,
        "perfil": "literario",
    }
    return {"resumen": resumen, "hallazgos": hallazgos[:200]}


def _contar(hallazgos):
    out = {}
    for h in hallazgos:
        out[h["codigo"]] = out.get(h["codigo"], 0) + 1
    return out


def _nuevo(codigo, capitulo_id, capitulo_titulo, texto, pos, idioma,
           tipo="revisar", gravedad="media"):
    return {"codigo": codigo, "capitulo_id": capitulo_id,
            "capitulo_titulo": capitulo_titulo,
            "posicion": pos, "fragmento": _contexto(texto, pos, 70),
            "tipo": tipo, "gravedad": gravedad,
            "motivo": _motivo(codigo, idioma)}


_ADJETIVOS = re.compile(
    r"\b(?:\w+(?:oso|osa|osos|oses|ivo|iva|ble|bles|ante|entes|ento|enta|"
    r"ado|ada|ados|adas|ido|ida|_ids|idas|il|iles|iento|ienta|udo|uda|eo|ea)\b|"
    r"gran|pequeño|nuevo|viejo|buen|mal|hermos[oa]|triste|feliz|"
    r"oscuro|clara|frío|caliente|suave|duro|rápido|lento)\b", re.I)


def _analizar_capitulo(texto, cid, titulo, idioma, hallazgos):
    frases = _frases_con_pos(texto)

    # 1) clichés y abstracciones vacías (criterios literarios compartidos)
    for f, pos in frases:
        low = f.lower()
        for patron in (_literario.CLICHE_EMOCIONAL.get(idioma, ())
                       + _literario.ABSTRACCION_VACIA.get(idioma, ())):
            if patron in low:
                hallazgos.append(_nuevo("cliche", cid, titulo, texto, pos,
                                        idioma, tipo="revisar",
                                        gravedad="media"))
                break

    # 2) frases vacías:sin número ni nombre propio y muy poca carga de contenido
    for f, pos in frases:
        if (len(_nucleo._palabras_clave(f)) <= 2 and len(f.split()) >= 5
                and not re.search(r"\d", f)
                and not re.search(r"\s[A-ZÁÉÍÓÚÜÑ][a-záéíóúüñ]+", f)):
            hallazgos.append(_nuevo("frase_vacia", cid, titulo, texto, pos,
                                    idioma, tipo="revisar", gravedad="baja"))

    # 3) adverbios en -mente encadenados
    for f, pos in frases:
        if len(re.findall(r"\b\w+mente\b", f, re.I)) >= 3:
            hallazgos.append(_nuevo("adverbios_cadena", cid, titulo, texto, pos,
                                    idioma, tipo="revisar", gravedad="baja"))

    # 4) repetición cercana de la misma palabra de contenido
    palabras = _palabras_con_pos(texto)
    vistas = {}
    for i, (p, pos) in enumerate(palabras):
        clave = p.lower()
        if clave in _STOP:
            continue
        if clave in vistas and i - vistas[clave][0] < _VENTANA_REPETICION:
            visto, pos_v = vistas[clave]
            if visto == 1:               # solo la primera repetición
                hallazgos.append(_nuevo("repeticion_cercana", cid, titulo,
                                        texto, pos, idioma, tipo="revisar",
                                        gravedad="baja"))
            vistas[clave] = (visto + 1, pos_v)
        else:
            vistas[clave] = (1, pos)

    # 5) descriptores apilados: 4+ palabras con sufijo adjetival, o una cadena
    #    de 3+ palabras separadas por comas (señal estructural, no una lista
    #    de palabras prohibidas: se marca para que el autor decida).
    for f, pos in frases:
        cadena = re.findall(r"\b\w[\wáéíóúüñ]*,(?:\s+\w[\wáéíóúüñ]*,){1,}\s*\w[\wáéíóúüñ]+\b", f)
        if len(_ADJETIVOS.findall(f)) >= _MIN_ADJETIVOS or cadena:
            hallazgos.append(_nuevo("adjetivos_acumulados", cid, titulo,
                                    texto, pos, idioma, tipo="revisar",
                                    gravedad="baja"))

    # 6) ritmo artificial: frases seguidas de longitud casi idéntica
    largos = [len(f.split()) for f, _ in frases]
    corrida = 1
    for i in range(1, len(largos) + 1):
        if i < len(largos) and abs(largos[i] - largos[i - 1]) <= 1:
            corrida += 1
        else:
            if corrida >= _MIN_RITMO:
                pos = frases[i - corrida][1]
                hallazgos.append(_nuevo("ritmo_artificial", cid, titulo,
                                        texto, pos, idioma, tipo="revisar",
                                        gravedad="baja"))
            corrida = 1

    # 7) exclamaciones excesivas por párrafo
    for p, pos in _parrafos(texto):
        if p.count("!") + p.count("¡") >= _MAX_EXCLAMACIONES:
            hallazgos.append(_nuevo("exclamaciones_excesivas", cid, titulo,
                                    texto, pos, idioma, tipo="revisar",
                                    gravedad="media"))

    # 8) «dijo» muy repetido en un párrafo (ca: «va dir»; en: «said»)
    for p, pos in _parrafos(texto):
        if len(re.findall(r"\b(?:dijo|digué|deía|said)\b|\bva dir\b",
                          p, re.I)) >= _MAX_DIJOS:
            hallazgos.append(_nuevo("dijo_repetido", cid, titulo, texto, pos,
                                    idioma, tipo="revisar", gravedad="baja"))

    # 9) salto de tono: el registro dominante de un fragmento desaparece en el
    #    siguiente (entre párrafos y también dentro del mismo párrafo).
    unidades = _parrafos(texto)
    # añade las frases de cada párrafo como unidades más finas
    finas = []
    for p, pos_p in unidades:
        fs = _frases_con_pos(p)
        if len(fs) <= 1:
            finas.append((p, pos_p))
        else:
            for f, pos_f in fs:
                finas.append((f, pos_p + pos_f))
    for i in range(1, len(finas)):
        ant, _ = finas[i - 1]
        act, pos_act = finas[i]
        m_ant = _marcas_registro(ant)
        m_act = _marcas_registro(act)
        if not sum(m_ant.values()) or not sum(m_act.values()):
            continue
        dominante = max(m_ant, key=lambda k: m_ant[k])
        if (m_ant[dominante] >= 2 and m_act[dominante] == 0
                and max(m_act.values()) >= 2
                and dominante != "poetico"):
            hallazgos.append(_nuevo("salto_tono", cid, titulo, texto,
                                    pos_act, idioma, tipo="revisar",
                                    gravedad="media"))