# -*- coding: utf-8 -*-
"""Detector de gènere del document + pla d'anàlisi segons gènere.

LibraryDS, nit del 22 al 23 de desembre de 2026. Mòdul **local i de
regles**, sense IA externa, sense xarxa, sense tocar producció ni els
mòduls existents. Serveix perquè el coordinador triï el flux d'anàlisi
correcte per a cada document pujat i **no forci mai un esquema de
novel·la** (personatges/escenes) sobre poesia, autoajuda, teatre, etc.

Gèneres: ``novela``, ``relato``, ``poesia``, ``prosa_poetica``,
``ensayo``, ``autoayuda``, ``teatro``, ``memorias_diario``,
``infantil``, ``tecnico_manual`` i ``otro`` (dubtós).

Regles de veritat (les de la casa):

* Cada senyal porta evidència exacta ``texto[inicio:fin] == fragmento``
  o, si és una mesura global (p. ex. % de línies curtes), el recompte
  del qual surt. Cap senyal sense base comprovable.
* La confiança mai és certesa: sostre 0,92, i si els senyals són
  febles o dos gèneres competeixen, el resultat ho diu
  (``dudoso=True``, ``segunda_opcion``) en lloc d'inventar-se un gènere.
* Els documents híbrids existeixen: un llibre com *Consumo del pensar*
  (poesia contemporània + prosa poètica + reflexions + autoajuda) ha de
  sortir com a híbrid poesia/prosa poètica + autoajuda, no com a
  novel·la. Per això el resultat porta ``generos`` ordenats amb
  puntuació i ``es_mixto`` quan el segon gènere té pes real.

API pública (docs/2026-12-23-GENERE-I-GANXO.md):

    detectar_genero(texto, idioma=None) -> dict
    plan_analisis(genero_o_resultado, idioma=None) -> dict
    etiqueta_genero(genero, idioma) -> str

Tot JSON-serialitzable. Català, castellà i anglès.
"""

import re
import unicodedata

try:  # mateix directori; si no hi és, detecció pròpia mínima
    import idiomas as _idiomas
except Exception:  # pragma: no cover
    _idiomas = None

MOTOR = "local_reglas_genero"
IDIOMAS = ("ca", "es", "en")
GENEROS = ("novela", "relato", "poesia", "prosa_poetica", "ensayo",
           "autoayuda", "teatro", "memorias_diario", "infantil",
           "tecnico_manual", "otro")

_ETIQUETAS = {
    "novela": {"ca": "novel·la", "es": "novela", "en": "novel"},
    "relato": {"ca": "relat", "es": "relato", "en": "short story"},
    "poesia": {"ca": "poesia", "es": "poesía", "en": "poetry"},
    "prosa_poetica": {"ca": "prosa poètica / reflexions",
                      "es": "prosa poética / reflexiones",
                      "en": "poetic prose / reflections"},
    "ensayo": {"ca": "assaig", "es": "ensayo", "en": "essay"},
    "autoayuda": {"ca": "autoajuda / creixement personal",
                  "es": "autoayuda / crecimiento personal",
                  "en": "self-help / personal growth"},
    "teatro": {"ca": "teatre", "es": "teatro", "en": "theatre / play"},
    "memorias_diario": {"ca": "memòries / diari",
                        "es": "memorias / diario",
                        "en": "memoir / diary"},
    "infantil": {"ca": "infantil", "es": "infantil",
                 "en": "children's"},
    "tecnico_manual": {"ca": "tècnic / manual",
                       "es": "técnico / manual",
                       "en": "technical / manual"},
    "otro": {"ca": "altre / dubtós", "es": "otro / dudoso",
             "en": "other / uncertain"},
}

_PALABRA = re.compile(r"[A-Za-zÀ-ÖØ-öø-ÿĀ-ž']+")
_FRASE = re.compile(r"[^.!?…\n]+(?:[.!?…]+|$)")


_TABLA_PLEGAR = {}
for _codigo in range(0xC0, 0x250):
    _c = chr(_codigo)
    _base = [d for d in unicodedata.normalize("NFKD", _c)
             if not unicodedata.combining(d)]
    if _base and _base[0].lower() != _c.lower():
        _TABLA_PLEGAR[_codigo] = _base[0].lower()
        if len(_c.lower()) == 1:
            _TABLA_PLEGAR[ord(_c.lower())] = _base[0].lower()


def _plegar(texto):
    """Minúscules sense accents **conservant la longitud**: les
    posicions del text plegat han de ser les del text original o
    l'evidència deixaria de ser exacta.

    Prova real 2026-12-23: el bucle caràcter a caràcter, repetit per
    a cada lèxic, feia trigar el gènere 22 s en una novel·la de
    80.000 paraules. translate conserva la longitud igual.
    """
    return str(texto or "").lower().translate(_TABLA_PLEGAR)


def etiqueta_genero(genero, idioma="es"):
    idioma = idioma if idioma in IDIOMAS else "es"
    return _ETIQUETAS.get(genero, _ETIQUETAS["otro"])[idioma]


def _detectar_idioma(texto):
    if _idiomas is not None:
        try:
            principal = _idiomas.detectar(texto).get("principal")
            if principal in IDIOMAS:
                return principal
        except Exception:
            pass
    bajo = " %s " % _plegar(texto)
    marcas = {
        "ca": (" que ", " amb ", " perque ", " tambe ", " aixo ",
               " molt ", " quan ", " les ", " els ", " una "),
        "es": (" que ", " con ", " porque ", " tambien ", " esto ",
               " muy ", " cuando ", " las ", " los ", " una "),
        "en": (" the ", " and ", " with ", " because ", " this ",
               " very ", " when ", " you ", " your "),
    }
    conteos = {k: sum(bajo.count(m) for m in v) for k, v in marcas.items()}
    mejor = max(conteos, key=conteos.get)
    return mejor if conteos[mejor] else "es"


# ─────────────────────────────────────────────────────────────────────
# Lèxics de senyal (ca/es/en junts: el document sol ser d'un idioma i
# les formes dels altres gairebé no hi apareixen; on una forma és
# ambigua entre llengües —«por»— s'exclou a propòsit).
# ─────────────────────────────────────────────────────────────────────

# Segona persona + consell/imperatiu típic d'autoajuda.
_CONSEJO = (
    "debes", "tienes que", "has de", "aprende a", "atrévete", "atreveix-te",
    "recuerda que", "no olvides", "deja de", "empieza por", "permítete",
    "permet-te", "has de saber", "cal que", "has d'aprendre",
    "recorda que", "no oblidis", "deixa de", "comença per",
    "you should", "you can", "you need to", "remember that",
    "don't forget", "do not forget", "learn to", "allow yourself",
    "start by", "stop ", "let yourself",
)
# Temes d'autoajuda / creixement personal.
_TEMAS_AUTOAYUDA = (
    "autoestima", "crecimiento personal", "creixement personal",
    "personal growth", "hábitos", "habits", "hàbits", "sanar",
    "guarir", "healing", "emociones", "emocions", "emotions",
    "ansiedad", "ansietat", "anxiety", "miedo", "por interior",
    "fear", "seguir adelante", "seguir endavant", "keep going",
    "move forward", "ruido exterior", "soroll exterior",
    "mirar hacia dentro", "mirar cap endins", "look inside",
    "look within", "tu interior", "el teu interior", "your inner",
    "amor propio", "amor propi", "self-love", "self love",
    "familia", "amistades", "amistats", "friendships",
    "superarte", "superar-te", "overcome", "bienestar", "benestar",
    "well-being", "wellbeing", "mindfulness", "respira", "breathe",
    "suelta", "deixa anar", "let go", "tu valor", "el teu valor",
    "your worth", "eres suficiente", "ets suficient", "you are enough",
    "confía en ti", "confia en tu", "believe in yourself",
)
# Connectors i lèxic d'assaig.
_ENSAYO = (
    "sin embargo", "no obstant", "tanmateix", "however",
    "por tanto", "per tant", "therefore", "en conclusión",
    "en conclusió", "in conclusion", "en primer lugar",
    "en primer lloc", "firstly", "en segundo lugar",
    "en segon lloc", "secondly", "cabe destacar", "cal destacar",
    "it should be noted", "desde mi punto de vista",
    "des del meu punt de vista", "in my view", "la sociedad",
    "la societat", "society", "la historia", "la història",
    "history", "argumento", "argument", "tesis", "tesi", "thesis",
    "en cambio", "en canvi", "on the other hand", "por el contrario",
    "per contra", "en definitiva", "en definitiva", "ultimately",
    "es decir", "és a dir", "that is to say", "por ejemplo",
    "per exemple", "for example", "en este ensayo", "en aquest assaig",
    "in this essay", "reflexionemos", "reflexionem", "let us consider",
)
# Tècnic / manual.
_TECNICO = (
    "instalación", "instal·lació", "installation", "configuración",
    "configuració", "configuration", "settings", "haga clic",
    "feu clic", "fes clic", "click", "pulse", "premeu", "press the",
    "paso 1", "pas 1", "step 1", "siga los pasos", "seguiu els passos",
    "follow the steps", "requisitos", "requisits", "requirements",
    "versión", "versió", "version", "usuario", "usuari", "user",
    "pantalla", "screen", "menú", "menu", "botón", "botó", "button",
    "archivo", "arxiu", "file", "carpeta", "folder", "contraseña",
    "contrasenya", "password", "servidor", "server", "manual de",
    "guía de uso", "guia d'ús", "user guide", "solución de problemas",
    "solució de problemes", "troubleshooting", "actualización",
    "actualització", "update", "descargar", "descarregar", "download",
)
# Memòries / diari.
_MEMORIAS = (
    "querido diario", "estimat diari", "dear diary",
    "recuerdo cuando", "recordo quan", "i remember when",
    "cuando era niño", "cuando era niña", "quan era petit",
    "quan era petita", "when i was a child", "when i was young",
    "mi infancia", "la meva infantesa", "my childhood",
    "en aquellos años", "en aquells anys", "in those years",
    "mi madre solía", "la meva mare solia", "my mother used to",
    "estas memorias", "aquestes memòries", "these memoirs",
    "aquel verano", "aquell estiu", "that summer",
)
# Infantil.
_INFANTIL = (
    "había una vez", "érase una vez", "hi havia una vegada",
    "vet aquí una vegada", "once upon a time", "colorín colorado",
    "vet aquí un gos", "y vivieron felices", "i van viure feliços",
    "happily ever after", "el zorro", "la guineu", "the fox",
    "el conejo", "el conill", "the rabbit", "la tortuga",
    "the turtle", "el dragón", "el drac", "the dragon",
    "la princesa", "the princess", "el osito", "l'osset",
    "the little bear",
)
# Imatgeria lírica (senyal feble, només suma amb forma curta).
_IMAGENES = (
    "corazón", "cor", "heart", "alma", "ànima", "soul", "silencio",
    "silenci", "silence", "luz", "llum", "light", "sombra", "ombra",
    "shadow", "mar", "sea", "luna", "moon", "viento", "vent", "wind",
    "lluvia", "pluja", "rain", "herida", "ferida", "wound",
    "cicatriz", "cicatriu", "scar", "espejo", "mirall", "mirror",
    "raíz", "arrel", "root", "vuelo", "vol", "flight", "ceniza",
    "cendra", "ash", "amanecer", "albada", "dawn",
)

_MESES = ("enero|febrero|marzo|abril|mayo|junio|julio|agosto|"
          "septiembre|setiembre|octubre|noviembre|diciembre|"
          "gener|febrer|març|abril|maig|juny|juliol|agost|setembre|"
          "octubre|novembre|desembre|"
          "january|february|march|april|may|june|july|august|"
          "september|october|november|december")
_RE_FECHA_DIARIO = re.compile(
    r"^\s*(?:\d{1,2}\s+(?:de\s+)?(?:%s)(?:\s+de\s+\d{4})?|"
    r"(?:%s)\s+\d{1,2}(?:,?\s+\d{4})?)\s*$" % (_MESES, _MESES),
    re.IGNORECASE)
_RE_CAPITULO = re.compile(
    r"^\s*(?:cap[íi]tulo|cap[íi]tol|chapter)\s+"
    r"(?:\d+|[ivxlc]+|primer[oa]?|segund[oa]|tercer[oa]|one|two|three|"
    r"first|second|third)\b.*$|^\s*(?:parte|part)\s+(?:\d+|[ivxlc]+)\b.*$",
    re.IGNORECASE)
_RE_ACTO_ESCENA = re.compile(
    r"^\s*(?:acto|acte|act|escena|scene|cuadro|quadre)\s+"
    r"(?:\d+|[ivxlc]+|primer[oa]?|segund[oa]|segon[ao]?|tercer[oa]?|"
    r"quart[ao]?|cuart[oa]|one|two|three|four|first|second|third|"
    r"fourth)\b.*$",
    re.IGNORECASE)
# Parlant de teatre en TitleCase amb dos punts: «Comte d'Orlof: ...»,
# «Carlot, _per l'aucellot_: ...» (Guimerà, corpus 23/12/2026). Sense
# repetició de noms no compta: «Nota:» sol no és teatre.
_RE_HABLANTE_TITULO = re.compile(
    r"^\s*([A-ZÀ-Þ][a-zà-öø-ÿ']+(?:\s+(?:de|del|la|el|d')\s*"
    r"[A-ZÀ-Þ][a-zà-öø-ÿ']+|\s+[A-ZÀ-Þ][a-zà-öø-ÿ']+){0,2})"
    r"(?:\s*,\s*_[^_]{1,40}_)?\s*:\s+\S")
# Títol de peça d'un recull: «#Verano#» (Quiroga) o línia en majúscules
# envoltada de blanc (Dubliners). No capítols numerats.
_RE_TITULO_PIEZA = re.compile(
    r"^\s*#[^#\n]{2,60}#\s*$|^\s*[A-ZÀ-Þ][A-ZÀ-Þ '\-]{2,50}\s*$")
_RE_HABLANTE = re.compile(
    r"^\s*([A-ZÀ-Þ][A-ZÀ-Þ'’.-]*(?:\s+[A-ZÀ-Þ][A-ZÀ-Þ'’.-]*){0,2})"
    r"\s*(?:\([^)]{0,60}\))?\s*[:.]?\s*$")
_RE_ACOTACION = re.compile(r"^\s*[\(\[][^\)\]]{3,}\)\s*$|"
                           r"^\s*[\(\[][^\)\]]{3,}\]\s*$")
_RE_PASO = re.compile(
    r"^\s*(?:paso|pas|step)\s+\d+\b|^\s*\d{1,2}[.)]\s+\S", re.IGNORECASE)
_RE_LISTA = re.compile(r"^\s*(?:[-*•·]|\d{1,2}[.)])\s+\S")
_RE_DIALOGO = re.compile(r"^\s*(?:—|–|--(?=\S)|-\s|«|\"|“|')")


def _lineas(texto):
    """[(inicio, fin, linea_sin_salto)] amb posicions exactes."""
    salida, pos = [], 0
    for trozo in texto.split("\n"):
        salida.append((pos, pos + len(trozo), trozo))
        pos += len(trozo) + 1
    return salida


def _buscar(texto, frases_lexico, maximo=3, plegado=None):
    """Ocurrències exactes d'un lèxic (plegat per comparar, evidència
    literal del text original)."""
    if plegado is None:
        plegado = _plegar(texto)
    halladas = []
    conteo = 0
    terminos = set()
    for termino in frases_lexico:
        patron = re.compile(r"(?<![a-z0-9])%s(?![a-z0-9])"
                            % re.escape(_plegar(termino).strip()))
        for m in patron.finditer(plegado):
            conteo += 1
            terminos.add(termino)
            if len(halladas) < maximo:
                halladas.append((m.start(), m.end()))
    halladas.sort()
    return conteo, len(terminos), halladas


def _evidencia(texto, inicio, fin):
    inicio = max(0, inicio)
    fin = min(len(texto), fin)
    return {"inicio": inicio, "fin": fin, "fragmento": texto[inicio:fin]}


def _metricas(texto, idioma=None):
    lineas = _lineas(texto)
    no_vacias = [(i, f, l) for i, f, l in lineas if l.strip()]
    palabras = _PALABRA.findall(texto)
    n_pal = len(palabras)
    # Línies de vers: curtes, sense puntuació final de frase llarga.
    versos = []
    for ini, fin, linea in no_vacias:
        n = len(_PALABRA.findall(linea))
        if 1 <= n <= 10 and len(linea.strip()) <= 70:
            versos.append((ini, fin, linea))
    # Paràgrafs (blocs separats per línia en blanc).
    parrafos = []
    for m in re.finditer(r"[^\n]+(?:\n[^\n]+)*", texto):
        if m.group(0).strip():
            parrafos.append((m.start(), m.end(), m.group(0)))
    pal_parrafo = [len(_PALABRA.findall(p[2])) for p in parrafos]
    frases = [m.group(0).strip() for m in _FRASE.finditer(texto)
              if len(_PALABRA.findall(m.group(0))) >= 2]
    pal_frase = [len(_PALABRA.findall(f)) for f in frases]
    dialogos = [(i, f, l) for i, f, l in no_vacias if _RE_DIALOGO.match(l)]
    hablantes = []
    hablantes_titulo = []
    for ini, fin, linea in no_vacias:
        # Markdown d'encapçalament («## Acte primer», Oller/Guimerà a
        # Gutenberg): els # no són part del títol.
        limpia = linea.strip().lstrip("#").strip()
        m = _RE_HABLANTE.match(limpia)
        if m and len(limpia) <= 40 and \
                not _RE_CAPITULO.match(limpia) and \
                not _RE_ACTO_ESCENA.match(limpia):
            hablantes.append((ini, fin, m.group(1).strip()))
        mt = _RE_HABLANTE_TITULO.match(linea)
        if mt and not _RE_CAPITULO.match(limpia) and \
                not _RE_ACTO_ESCENA.match(limpia):
            hablantes_titulo.append((ini, fin, mt.group(1).strip()))
    actos = [(i, f, l) for i, f, l in no_vacias
             if _RE_ACTO_ESCENA.match(l.strip().lstrip("#").strip())]
    acotaciones = [(i, f, l) for i, f, l in no_vacias
                   if _RE_ACOTACION.match(l)]
    capitulos = [(i, f, l) for i, f, l in no_vacias
                 if _RE_CAPITULO.match(l.strip().lstrip("#").strip())]
    # Títols de peça: línia pròpia envoltada de blanc (o #...#).
    titulos_pieza = []
    for idx, (ini, fin, linea) in enumerate(lineas):
        if not _RE_TITULO_PIEZA.match(linea):
            continue
        antes = lineas[idx - 1][2].strip() if idx else ""
        despues = (lineas[idx + 1][2].strip()
                   if idx + 1 < len(lineas) else "")
        if not antes and not despues:
            titulos_pieza.append((ini, fin, linea.strip()))
    fechas_diario = [(i, f, l) for i, f, l in no_vacias
                     if _RE_FECHA_DIARIO.match(l.strip())]
    pasos = [(i, f, l) for i, f, l in no_vacias if _RE_PASO.match(l)]
    listas = [(i, f, l) for i, f, l in no_vacias if _RE_LISTA.match(l)]
    # Estrofes: blocs de >=3 línies curtes seguides.
    estrofas, racha = 0, 0
    for ini, fin, linea in lineas:
        n = len(_PALABRA.findall(linea))
        if linea.strip() and 1 <= n <= 10 and len(linea.strip()) <= 70:
            racha += 1
        else:
            if racha >= 3:
                estrofas += 1
            racha = 0
    if racha >= 3:
        estrofas += 1
    bajo = _plegar(texto)
    # Primera persona PER IDIOMA: la «i» catalana és la conjunció «i»,
    # no l'anglès «I» (La Mare-Balena: 978 «i» comptaven com a jo).
    _primera = {
        "ca": r"(?<![a-z])(jo|em|meu|meva|meus|meves|nosaltres|ens)"
              r"(?![a-z])",
        "es": r"(?<![a-z])(yo|me|mi|mis|mio|mia|nosotros|nosotras|nos)"
              r"(?![a-z])",
        "en": r"(?<![a-z])(i|me|my|mine|we|us|our)(?![a-z])",
    }.get(idioma, r"(?<![a-z])(yo|jo|me|em|mi|meu|meva|mio|mia|my|mine)"
          r"(?![a-z])")
    primera = len(re.findall(_primera, bajo))
    segunda = len(re.findall(
        r"(?<![a-z])(tu|tú|usted|vostè|you|your|te|et|ti|teu|teva|"
        r"tuyo|tuya)(?![a-z])", bajo))
    # Passat narratiu (sufixos segurs es/ca + -ed en + pretèrit en -ó
    # sobre el text original, perquè plegat «miró» i «miro» es confonen).
    pasado = len(re.findall(
        r"(?<![a-z])[a-z]{3,}(?:aba|aban|aron|ado|ada|ava|aven|aren|"
        r"ed)(?![a-z])", bajo))
    pasado += len(re.findall(r"[a-zà-ÿ]{3,}ó(?![a-zà-ÿ])",
                             texto.lower()))
    pasado += len(re.findall(
        r"(?<![a-z])(fue|era|estaba|habia|dijo|va anar|va dir|"
        r"was|were|had|said)(?![a-z])", bajo))
    return {
        "caracteres": len(texto), "palabras": n_pal,
        "lineas": len(no_vacias), "parrafos": len(parrafos),
        "palabras_por_parrafo": round(
            sum(pal_parrafo) / len(pal_parrafo), 1) if pal_parrafo else 0,
        "palabras_por_frase": round(
            sum(pal_frase) / len(pal_frase), 1) if pal_frase else 0,
        "lineas_cortas": len(versos),
        "ratio_lineas_cortas": round(len(versos) / len(no_vacias), 3)
        if no_vacias else 0,
        "estrofas": estrofas,
        "lineas_dialogo": len(dialogos),
        "ratio_dialogo": round(len(dialogos) / len(no_vacias), 3)
        if no_vacias else 0,
        "hablantes_teatro": len(hablantes),
        "hablantes_distintos": sorted({h[2] for h in hablantes}),
        "hablantes_titulo": len(hablantes_titulo),
        "hablantes_titulo_distintos": sorted(
            {h[2] for h in hablantes_titulo}),
        "titulos_pieza": len(titulos_pieza),
        "actos_escenas": len(actos), "acotaciones": len(acotaciones),
        "capitulos": len(capitulos),
        "fechas_diario": len(fechas_diario),
        "pasos_numerados": len(pasos), "lineas_lista": len(listas),
        "marcas_primera_persona": primera,
        "marcas_segunda_persona": segunda,
        "marcas_pasado": pasado,
        "_versos": versos, "_dialogos": dialogos,
        "_hablantes": hablantes, "_hablantes_titulo": hablantes_titulo,
        "_titulos_pieza": titulos_pieza, "_actos": actos,
        "_acotaciones": acotaciones, "_capitulos": capitulos,
        "_fechas": fechas_diario, "_pasos": pasos, "_listas": listas,
        "_parrafos": parrafos,
    }


_TEXTOS_SENAL = {
    "verso": {"ca": "línies curtes en estrofes (forma de vers)",
              "es": "líneas cortas en estrofas (forma de verso)",
              "en": "short lines in stanzas (verse form)"},
    "dialogo": {"ca": "diàleg narratiu amb guió/cometes",
                "es": "diálogo narrativo con raya/comillas",
                "en": "narrative dialogue with dashes/quotes"},
    "capitulos": {"ca": "estructura de capítols numerats",
                  "es": "estructura de capítulos numerados",
                  "en": "numbered chapter structure"},
    "hablante": {"ca": "noms de personatge en majúscula que parlen",
                 "es": "nombres de personaje en mayúscula que hablan",
                 "en": "character names in capitals who speak"},
    "acto": {"ca": "encapçalaments d'acte/escena",
             "es": "encabezados de acto/escena",
             "en": "act/scene headings"},
    "acotacion": {"ca": "acotacions escèniques entre parèntesis",
                  "es": "acotaciones escénicas entre paréntesis",
                  "en": "stage directions in parentheses"},
    "consejo": {"ca": "consells en segona persona / imperatiu",
                "es": "consejos en segunda persona / imperativo",
                "en": "second-person / imperative advice"},
    "temas_autoayuda": {"ca": "temes de creixement personal",
                        "es": "temas de crecimiento personal",
                        "en": "personal-growth themes"},
    "ensayo": {"ca": "connectors i lèxic argumentatiu",
               "es": "conectores y léxico argumentativo",
               "en": "argumentative connectors and lexicon"},
    "tecnico": {"ca": "lèxic tècnic / de manual",
                "es": "léxico técnico / de manual",
                "en": "technical / manual lexicon"},
    "pasos": {"ca": "passos numerats o llistes d'instruccions",
              "es": "pasos numerados o listas de instrucciones",
              "en": "numbered steps or instruction lists"},
    "memorias": {"ca": "lèxic de memòria / infantesa / diari",
                 "es": "léxico de memoria / infancia / diario",
                 "en": "memory / childhood / diary lexicon"},
    "fecha_diario": {"ca": "dates com a encapçalament d'entrada",
                     "es": "fechas como encabezado de entrada",
                     "en": "dates as entry headings"},
    "infantil": {"ca": "fórmules i personatges de conte infantil",
                 "es": "fórmulas y personajes de cuento infantil",
                 "en": "children's tale formulas and characters"},
    "imagenes": {"ca": "imatgeria lírica recurrent",
                 "es": "imaginería lírica recurrente",
                 "en": "recurring lyrical imagery"},
    "primera": {"ca": "veu en primera persona",
                "es": "voz en primera persona",
                "en": "first-person voice"},
    "pasado": {"ca": "narració en passat",
               "es": "narración en pasado",
               "en": "past-tense narration"},
    "extension": {"ca": "extensió del document",
                  "es": "extensión del documento",
                  "en": "document length"},
    "frases_cortas": {"ca": "frases molt curtes i senzilles",
                      "es": "frases muy cortas y sencillas",
                      "en": "very short, simple sentences"},
    "parrafos_breves": {"ca": "paràgrafs breus de reflexió",
                        "es": "párrafos breves de reflexión",
                        "en": "short reflective paragraphs"},
}


def detectar_genero(texto, idioma=None):
    """Detecta el gènere d'un document ca/es/en.

    Retorna dict JSON amb ``genero_principal``, ``generos`` (ordenats,
    amb puntuació i confiança), ``confianza``, ``dudoso``,
    ``segunda_opcion``, ``es_mixto``, ``senales`` (amb evidència
    exacta), ``metricas`` i ``plan_analisis``. Text buit o massa curt:
    ``otro`` amb confiança baixa i el motiu dit, mai un gènere inventat.
    """
    texto = str(texto or "")
    idioma = idioma if idioma in IDIOMAS else _detectar_idioma(texto)
    m = _metricas(texto, idioma)
    _plegado = _plegar(texto)
    # Porta de densitat lèxica (prova real 2026-12-23): en una novel·la
    # de 88.000 paraules (El vuelo), 48 mencions tècniques o 54 de
    # consell són soroll de fons, però sumaven com si fos un manual /
    # autoajuda i el pla sortia híbrid tècnic. En documents llargs el
    # lèxic ha de tenir densitat; en curts, el recompte absolut mana.
    def _densidad_ok(n):
        return m["palabras"] < 3000 or por_mil(n) >= 0.8
    senales = []

    def senal(tipo, generos, peso, conteo, evidencias):
        if conteo <= 0 or peso <= 0:
            return
        senales.append({
            "tipo": tipo,
            "descripcion": _TEXTOS_SENAL[tipo][idioma],
            "apoya": list(generos), "peso": round(peso, 2),
            "conteo": conteo,
            "evidencias": [_evidencia(texto, i, f)
                           for i, f in evidencias[:3]],
        })

    def ev_lineas(lista):
        return [(i, f) for i, f, _ in lista[:3]]

    puntos = {g: 0.0 for g in GENEROS}
    pal = max(m["palabras"], 1)
    por_mil = lambda n: 1000.0 * n / pal  # noqa: E731

    # ── Forma: vers / estrofes ──────────────────────────────────────
    if m["estrofas"] >= 2 and m["ratio_lineas_cortas"] >= 0.45:
        peso = 3.0 + 3.0 * m["ratio_lineas_cortas"]
        # PDF de novel·la: els salts de línia de maquetació semblen vers.
        # Amb capítols i diàleg narratiu, la forma de vers pesa molt menys.
        if m["capitulos"] >= 3 and m["ratio_dialogo"] >= 0.08:
            peso *= 0.35
        puntos["poesia"] += peso
        senal("verso", ("poesia",), peso, m["lineas_cortas"],
              ev_lineas(m["_versos"]))
    elif m["ratio_lineas_cortas"] >= 0.6 and m["lineas"] >= 8:
        puntos["poesia"] += 2.0
        senal("verso", ("poesia",), 2.0, m["lineas_cortas"],
              ev_lineas(m["_versos"]))

    # ── Teatre: parlants en majúscula, actes, acotacions ────────────
    # Un parlant de teatre es repeteix; els títols de poema en majúscula
    # surten una sola vegada cadascun (Consumo del pensar: 50 títols,
    # cap parlant). Sense repetició ni actes, no és teatre.
    from collections import Counter as _Counter
    _rep = _Counter(h[2] for h in m["_hablantes"])
    _parlants_reals = sum(1 for n in _rep.values() if n >= 3)
    # Densitat: en teatre de debò els parlants són una fracció gran de
    # les línies (Earnest 30 %, Calderón 13 %); els títols en
    # majúscules d'un recull de poesia/contes són el 2-5 % (Darío,
    # Maragall, corpus 23/12/2026) i no fan teatre sense actes.
    _ratio_habl = m["hablantes_teatro"] / max(m["lineas"], 1)
    if m["hablantes_teatro"] >= 4 and len(m["hablantes_distintos"]) >= 2 \
            and (_parlants_reals >= 2 or m["actos_escenas"] >= 1) \
            and (_ratio_habl >= 0.08 or m["actos_escenas"] >= 1):
        peso = 4.0 + min(3.0, m["hablantes_teatro"] / 4.0)
        puntos["teatro"] += peso
        senal("hablante", ("teatro",), peso, m["hablantes_teatro"],
              ev_lineas(m["_hablantes"]))
    # Parlants TitleCase amb dos punts (Guimerà: 1.153 línies, 38 %).
    _rep_t = _Counter(h[2] for h in m["_hablantes_titulo"])
    _reals_t = sum(1 for n in _rep_t.values() if n >= 3)
    _ratio_t = m["hablantes_titulo"] / max(m["lineas"], 1)
    if m["hablantes_titulo"] >= 8 and _reals_t >= 2 \
            and (_ratio_t >= 0.05 or m["actos_escenas"] >= 1):
        peso = 4.0 + min(3.0, m["hablantes_titulo"] / 40.0)
        puntos["teatro"] += peso
        senal("hablante", ("teatro",), peso, m["hablantes_titulo"],
              ev_lineas(m["_hablantes_titulo"]))
    if m["actos_escenas"] >= 1:
        peso = 2.0 + min(2.0, m["actos_escenas"] * 0.7)
        puntos["teatro"] += peso
        senal("acto", ("teatro",), peso, m["actos_escenas"],
              ev_lineas(m["_actos"]))
    if m["acotaciones"] >= 2:
        puntos["teatro"] += 1.5
        senal("acotacion", ("teatro",), 1.5, m["acotaciones"],
              ev_lineas(m["_acotaciones"]))

    # ── Narrativa: diàleg, capítols, passat, extensió ───────────────
    if m["ratio_dialogo"] >= 0.08 and m["lineas_dialogo"] >= 1 \
            and m["palabras"] >= 80:
        peso = 1.5 + 3.0 * min(1.0, m["ratio_dialogo"] * 2.5)
        puntos["novela"] += peso
        puntos["relato"] += peso * 0.9
        senal("dialogo", ("novela", "relato"), peso,
              m["lineas_dialogo"], ev_lineas(m["_dialogos"]))
    if m["capitulos"] >= 2:
        peso = 2.0 + min(2.5, m["capitulos"] * 0.5)
        puntos["novela"] += peso
        puntos["autoayuda"] += peso * 0.35
        puntos["ensayo"] += peso * 0.35
        puntos["tecnico_manual"] += peso * 0.3
        senal("capitulos", ("novela",), peso, m["capitulos"],
              ev_lineas(m["_capitulos"]))
    _dens_pasado = por_mil(m["marcas_pasado"])
    if _dens_pasado >= 10 and m["palabras_por_parrafo"] >= 25:
        # Escala amb la densitat: un assaig amb participis (Meditations
        # 30/mil) no és el mateix que narrativa en passat (Quiroga
        # 69/mil, Valera 40/mil; corpus 23/12/2026).
        peso_pasado = 1.6 + min(1.6, max(0.0, (_dens_pasado - 20) / 15.0))
        puntos["novela"] += peso_pasado
        puntos["relato"] += peso_pasado
        puntos["memorias_diario"] += 0.8
        senal("pasado", ("novela", "relato"), peso_pasado,
              m["marcas_pasado"], [])
    # Recull de peces: molts títols independents sense capítols
    # numerats i narrativa clara (Dubliners, Quiroga) = relat, encara
    # que el volum sencer sigui llarg com una novel·la.
    _es_recull = (
        m["titulos_pieza"] >= 8 and m["capitulos"] < 3
        and 800 <= m["palabras"] / max(m["titulos_pieza"], 1) <= 9000
        and (m["ratio_dialogo"] >= 0.03 or _dens_pasado >= 35))
    if _es_recull:
        puntos["relato"] += 2.5
        senal("extension", ("relato",), 2.5, m["titulos_pieza"],
              ev_lineas(m["_titulos_pieza"]))
    # Extensió: només separa novel·la de relat si ja hi ha narrativa.
    # El passat sol no basta en textos llargs d'assaig/reflexió
    # (Meditations/Ariel sortien novel·la per extensió): cal diàleg,
    # capítols o densitat de passat narrativa (>=35/mil).
    narrativa = puntos["novela"] + puntos["relato"]
    _narrativa_clara = (m["ratio_dialogo"] >= 0.03
                        or m["capitulos"] >= 2 or _dens_pasado >= 35)
    if narrativa >= 2.0 and not _es_recull:
        if (m["palabras"] >= 15000 or m["capitulos"] >= 3) \
                and _narrativa_clara:
            puntos["novela"] += 2.2
            senal("extension", ("novela",), 2.2, m["palabras"], [])
        elif m["palabras"] <= 12000 and _dens_pasado >= 25:
            puntos["relato"] += 2.0
            senal("extension", ("relato",), 2.0, m["palabras"], [])

    # ── Autoajuda: consell en 2a persona + temes ────────────────────
    n_consejo, t_consejo, ev_consejo = _buscar(texto, _CONSEJO, plegado=_plegado)
    if n_consejo >= 2 and _densidad_ok(n_consejo):
        peso = 1.5 + min(3.5, por_mil(n_consejo) * 0.55)
        puntos["autoayuda"] += peso
        senal("consejo", ("autoayuda",), peso, n_consejo, ev_consejo)
    n_temas, t_temas, ev_temas = _buscar(texto, _TEMAS_AUTOAYUDA, plegado=_plegado)
    if n_temas >= 2 and t_temas >= 2 and _densidad_ok(n_temas):
        peso = 1.2 + min(3.0, por_mil(n_temas) * 0.45)
        puntos["autoayuda"] += peso
        puntos["prosa_poetica"] += peso * 0.45
        senal("temas_autoayuda", ("autoayuda", "prosa_poetica"), peso,
              n_temas, ev_temas)
    if por_mil(m["marcas_segunda_persona"]) >= 18 and n_consejo >= 1:
        puntos["autoayuda"] += 1.2

    # ── Assaig ──────────────────────────────────────────────────────
    n_ens, t_ens, ev_ens = _buscar(texto, _ENSAYO, plegado=_plegado)
    if n_ens >= 3 and t_ens >= 3 and _densidad_ok(n_ens):
        peso = 1.5 + min(3.5, por_mil(n_ens) * 0.6)
        puntos["ensayo"] += peso
        senal("ensayo", ("ensayo",), peso, n_ens, ev_ens)
    if m["palabras_por_parrafo"] >= 70 and m["ratio_dialogo"] < 0.05 \
            and m["ratio_lineas_cortas"] < 0.4:
        puntos["ensayo"] += 1.0
        puntos["tecnico_manual"] += 0.5

    # ── Tècnic / manual ─────────────────────────────────────────────
    n_tec, t_tec, ev_tec = _buscar(texto, _TECNICO, plegado=_plegado)
    if n_tec >= 3 and t_tec >= 3 and _densidad_ok(n_tec):
        peso = 1.5 + min(3.5, por_mil(n_tec) * 0.55)
        puntos["tecnico_manual"] += peso
        senal("tecnico", ("tecnico_manual",), peso, n_tec, ev_tec)
    # 60 línies numerades en 5.994 (índex d'El vuelo) no són passos
    # d'un manual: cal densitat de línies o document curt.
    _pos_pasos = [ini for ini, _fin, _l in m.get("_pasos", [])]
    _pasos_en_indice = bool(_pos_pasos) and all(
        ini < 0.1 * max(len(texto), 1) for ini in _pos_pasos)
    _pasos_ok = (m["palabras"] < 3000
                 or (m["pasos_numerados"] / max(m["lineas"], 1) >= 0.02
                     and not _pasos_en_indice))
    if _pasos_ok and (m["pasos_numerados"] >= 3 or (m["lineas_lista"] >= 5
                                     and m["lineas"] >= 10
                                     and m["lineas_lista"]
                                     / max(m["lineas"], 1) >= 0.3)):
        peso = 2.0 + min(2.0, m["pasos_numerados"] * 0.3)
        puntos["tecnico_manual"] += peso
        puntos["autoayuda"] += peso * 0.25
        senal("pasos", ("tecnico_manual",), peso,
              m["pasos_numerados"] + m["lineas_lista"],
              ev_lineas(m["_pasos"] or m["_listas"]))

    # ── Memòries / diari ────────────────────────────────────────────
    n_mem, t_mem, ev_mem = _buscar(texto, _MEMORIAS, plegado=_plegado)
    if n_mem >= 2 and t_mem >= 2:
        peso = 1.5 + min(3.0, n_mem * 0.7)
        puntos["memorias_diario"] += peso
        senal("memorias", ("memorias_diario",), peso, n_mem, ev_mem)
    if m["fechas_diario"] >= 2:
        peso = 2.5 + min(2.0, m["fechas_diario"] * 0.5)
        puntos["memorias_diario"] += peso
        senal("fecha_diario", ("memorias_diario",), peso,
              m["fechas_diario"], ev_lineas(m["_fechas"]))
    if por_mil(m["marcas_primera_persona"]) >= 15 \
            and por_mil(m["marcas_pasado"]) >= 10:
        puntos["memorias_diario"] += 1.0

    # ── Infantil ────────────────────────────────────────────────────
    n_inf, t_inf, ev_inf = _buscar(texto, _INFANTIL, plegado=_plegado)
    # «El dragón/la princesa» dos cops en contes d'adults (Darío) no
    # fa infantil: calen termes diferents i repetició.
    if n_inf >= 3 and t_inf >= 2:
        peso = 2.0 + min(3.0, n_inf * 0.8)
        puntos["infantil"] += peso
        senal("infantil", ("infantil",), peso, n_inf, ev_inf)
        if n_inf >= 4:
            # Fórmula de conte + personatges animals: és infantil
            # encara que tingui diàleg i passat com un relat.
            puntos["relato"] *= 0.55
            puntos["novela"] *= 0.55
    if 0 < m["palabras_por_frase"] <= 9 and m["palabras"] >= 80 \
            and m["ratio_lineas_cortas"] < 0.5 \
            and m["palabras_por_parrafo"] <= 35 \
            and por_mil(m["marcas_pasado"]) < 10:
        puntos["infantil"] += 1.2
        senal("frases_cortas", ("infantil",), 1.2,
              int(m["palabras_por_frase"] * 10), [])

    # ── Prosa poètica / reflexions ──────────────────────────────────
    # Paràgrafs breus, primera persona, imatgeria, poc diàleg narratiu
    # i sense estructura de capítols de novel·la.
    n_img, t_img, ev_img = _buscar(texto, _IMAGENES, plegado=_plegado)
    if n_img >= 3 and t_img >= 3:
        peso = 1.0 + min(2.0, por_mil(n_img) * 0.35)
        puntos["prosa_poetica"] += peso
        puntos["poesia"] += peso * 0.6
        senal("imagenes", ("prosa_poetica", "poesia"), peso, n_img,
              ev_img)
    if 12 <= m["palabras_por_parrafo"] <= 60 and m["parrafos"] >= 4 \
            and m["ratio_dialogo"] < 0.06 \
            and por_mil(m["marcas_primera_persona"]) >= 8:
        peso = 1.8
        puntos["prosa_poetica"] += peso
        senal("parrafos_breves", ("prosa_poetica",), peso,
              m["parrafos"], [])
    if por_mil(m["marcas_primera_persona"]) >= 15:
        senal("primera", ("prosa_poetica", "memorias_diario"), 0.8,
              m["marcas_primera_persona"], [])
        puntos["prosa_poetica"] += 0.8

    # Penalitzacions creuades suaus: la forma mana.
    if puntos["teatro"] >= 5:
        puntos["novela"] *= 0.4
        puntos["relato"] *= 0.4
        # El diàleg teatral contamina consell/primera persona/imatgeria
        # (Guimerà sortia poesia+prosa poètica; Earnest, autoajuda).
        puntos["poesia"] *= 0.6
        puntos["prosa_poetica"] *= 0.6
        puntos["autoayuda"] *= 0.6
    if m["estrofas"] >= 2 and m["ratio_lineas_cortas"] >= 0.45:
        puntos["novela"] *= 0.5
        puntos["ensayo"] *= 0.6
        puntos["tecnico_manual"] *= 0.5

    ordenados = sorted(((g, round(p, 2)) for g, p in puntos.items()
                        if g != "otro" and p > 0),
                       key=lambda x: -x[1])
    total = sum(p for _, p in ordenados)
    generos = []
    for genero, puntos_g in ordenados:
        generos.append({
            "genero": genero,
            "etiqueta": etiqueta_genero(genero, idioma),
            "puntos": puntos_g,
            "peso_relativo": round(puntos_g / total, 3) if total else 0,
        })

    if not ordenados or ordenados[0][1] < 2.0 or m["palabras"] < 40:
        principal, confianza, dudoso = "otro", 0.25, True
        segunda = ordenados[0][0] if ordenados else None
        nota = {
            "ca": "Senyals insuficients per afirmar un gènere; "
                  "es deixa com a altre/dubtós perquè ho confirmi "
                  "l'autor.",
            "es": "Señales insuficientes para afirmar un género; "
                  "se deja como otro/dudoso para que lo confirme "
                  "el autor.",
            "en": "Not enough signals to assert a genre; left as "
                  "other/uncertain for the author to confirm.",
        }[idioma]
        es_mixto = False
    else:
        principal = ordenados[0][0]
        segundo_puntos = ordenados[1][1] if len(ordenados) > 1 else 0.0
        segunda = ordenados[1][0] if len(ordenados) > 1 else None
        margen = (ordenados[0][1] - segundo_puntos) / ordenados[0][1]
        fuerza = min(1.0, ordenados[0][1] / 9.0)
        confianza = round(min(0.92, 0.35 + 0.35 * fuerza
                              + 0.3 * margen), 2)
        # Híbrid real: el segon té pes propi, no és soroll. Però
        # novel·la+relat o poesia+prosa poètica són la mateixa
        # família (prova real: El salto i Esa página final sortien
        # «híbrids novel·la+relat» i el pla afegia un univers lleuger
        # absurd): segona opció sí, híbrid no.
        _familias = ({"novela", "relato"}, {"poesia", "prosa_poetica"})
        _misma_familia = any(principal in f and segunda in f
                             for f in _familias)
        es_mixto = bool(segunda and not _misma_familia
                        and segundo_puntos >= 3.0
                        and segundo_puntos >= 0.45 * ordenados[0][1])
        dudoso = bool(confianza < 0.55
                      or (segunda and not es_mixto and not _misma_familia
                          and segundo_puntos >= 0.8 * ordenados[0][1]))
        nota = {
            "ca": "Gènere inferit de senyals de forma i lèxic; "
                  "l'autor el pot corregir.",
            "es": "Género inferido de señales de forma y léxico; "
                  "el autor lo puede corregir.",
            "en": "Genre inferred from form and lexicon signals; "
                  "the author can correct it.",
        }[idioma]
        if es_mixto:
            nota += " " + {
                "ca": "Document híbrid: %s + %s."
                      % (etiqueta_genero(principal, idioma),
                         etiqueta_genero(segunda, idioma)),
                "es": "Documento híbrido: %s + %s."
                      % (etiqueta_genero(principal, idioma),
                         etiqueta_genero(segunda, idioma)),
                "en": "Hybrid document: %s + %s."
                      % (etiqueta_genero(principal, idioma),
                         etiqueta_genero(segunda, idioma)),
            }[idioma]

    metricas = {k: v for k, v in m.items() if not k.startswith("_")}
    resultado = {
        "motor": MOTOR,
        "idioma": idioma,
        "genero_principal": principal,
        "etiqueta": etiqueta_genero(principal, idioma),
        "confianza": confianza,
        "certeza": "dudosa" if dudoso else "inferida",
        "dudoso": dudoso,
        "es_mixto": es_mixto,
        "segunda_opcion": segunda,
        "etiqueta_segunda": etiqueta_genero(segunda, idioma)
        if segunda else None,
        "generos": generos,
        "senales": senales,
        "metricas": metricas,
        "nota": nota,
    }
    resultado["plan_analisis"] = plan_analisis(resultado, idioma)
    return resultado


# ─────────────────────────────────────────────────────────────────────
# Pla d'anàlisi segons gènere: què aplicar, què evitar i quin flux.
# ─────────────────────────────────────────────────────────────────────

_PLANES = {
    "novela": {
        "flujo": "libro_completo+asesor",
        "aplicar": ("universo_personajes_lugares_escenas",
                    "continuidad_asesor", "cronologia",
                    "analisis_texto_tema_recursos", "correccion",
                    "gancho_coautores"),
        "evitar": ("metrica_versos", "tesis_argumentos"),
        "extraer_entidades": True,
    },
    "relato": {
        "flujo": "analisis_texto+universo_ligero",
        "aplicar": ("analisis_texto_tema_recursos", "personajes_lugares",
                    "estructura_apertura_cierre", "correccion"),
        "evitar": ("metrica_versos", "cronologia_larga"),
        "extraer_entidades": True,
    },
    "poesia": {
        "flujo": "analisis_texto_poetico",
        "aplicar": ("metrica_ritmo_estrofas", "recursos_literarios",
                    "tema_imagenes", "tono_registro", "correccion_suave"),
        "evitar": ("personajes_escenas_novela", "continuidad_asesor",
                   "cronologia"),
        "extraer_entidades": False,
    },
    "prosa_poetica": {
        "flujo": "analisis_texto_poetico",
        "aplicar": ("tema_imagenes", "recursos_literarios",
                    "tono_registro", "estructura_reflexiones",
                    "correccion_suave"),
        "evitar": ("personajes_escenas_novela", "continuidad_asesor",
                   "metrica_versos_estricta"),
        "extraer_entidades": False,
    },
    "ensayo": {
        "flujo": "analisis_argumentativo",
        "aplicar": ("tesis_argumentos", "estructura_argumentativa",
                    "tema", "tono_registro", "correccion",
                    "gancho_coautores"),
        "evitar": ("personajes_escenas_novela", "metrica_versos",
                   "continuidad_asesor"),
        "extraer_entidades": False,
    },
    "autoayuda": {
        "flujo": "analisis_temas_consejos",
        "aplicar": ("temas_crecimiento", "estructura_consejos",
                    "tono_cercano_segunda_persona", "tema_imagenes",
                    "correccion", "gancho_coautores"),
        "evitar": ("personajes_escenas_novela", "continuidad_asesor",
                   "cronologia"),
        "extraer_entidades": False,
    },
    "teatro": {
        "flujo": "analisis_teatral",
        "aplicar": ("actos_escenas", "personajes_que_hablan",
                    "dialogo_acotaciones", "tema", "correccion",
                    "gancho_coautores"),
        "evitar": ("narrador_voz_novela", "metrica_versos"),
        "extraer_entidades": True,
    },
    "memorias_diario": {
        "flujo": "analisis_memoria",
        "aplicar": ("cronologia_personal", "temas_vivencias",
                    "personas_mencionadas_con_cautela", "tono_registro",
                    "correccion", "gancho_coautores"),
        "evitar": ("personajes_ficcion", "continuidad_ficcion"),
        "extraer_entidades": False,
    },
    "infantil": {
        "flujo": "analisis_infantil",
        "aplicar": ("legibilidad_edad", "personajes_cuento",
                    "repeticiones_ritmo", "tema_valores",
                    "correccion_suave"),
        "evitar": ("tesis_argumentos", "cronologia_larga",
                   "continuidad_asesor"),
        "extraer_entidades": True,
    },
    "tecnico_manual": {
        "flujo": "analisis_tecnico",
        "aplicar": ("estructura_pasos", "claridad_instrucciones",
                    "terminologia_consistente", "correccion"),
        "evitar": ("personajes_escenas_novela", "recursos_literarios",
                   "tema_literario"),
        "extraer_entidades": False,
    },
    "otro": {
        "flujo": "preguntar_autor",
        "aplicar": ("correccion", "analisis_texto_general"),
        "evitar": ("personajes_escenas_novela",),
        "extraer_entidades": False,
    },
}

_DESCRIPCIONES_ANALISIS = {
    "universo_personajes_lugares_escenas": {
        "ca": "univers: personatges, llocs, escenes, relacions (libro_completo)",
        "es": "universo: personajes, lugares, escenas, relaciones (libro_completo)",
        "en": "universe: characters, places, scenes, relations (libro_completo)"},
    "continuidad_asesor": {
        "ca": "assessor de continuïtat i coherència (asesor_libro)",
        "es": "asesor de continuidad y coherencia (asesor_libro)",
        "en": "continuity and coherence advisor (asesor_libro)"},
    "cronologia": {"ca": "cronologia del relat", "es": "cronología del relato",
                   "en": "story chronology"},
    "cronologia_larga": {"ca": "cronologia llarga de novel·la",
                         "es": "cronología larga de novela",
                         "en": "long novel chronology"},
    "analisis_texto_tema_recursos": {
        "ca": "anàlisi de text: tema, intenció, recursos (analisis_texto)",
        "es": "análisis de texto: tema, intención, recursos (analisis_texto)",
        "en": "text analysis: theme, intent, devices (analisis_texto)"},
    "analisis_texto_general": {
        "ca": "anàlisi de text general, sense esquema de gènere forçat",
        "es": "análisis de texto general, sin esquema de género forzado",
        "en": "general text analysis, no forced genre schema"},
    "correccion": {"ca": "correcció ortogràfica i gramatical",
                   "es": "corrección ortográfica y gramatical",
                   "en": "spelling and grammar correction"},
    "correccion_suave": {
        "ca": "correcció suau (respectar llicències poètiques)",
        "es": "corrección suave (respetar licencias poéticas)",
        "en": "gentle correction (respect poetic licence)"},
    "gancho_coautores": {
        "ca": "ganxo per a coautors: on som, fils oberts, com continuar",
        "es": "gancho para coautores: dónde estamos, hilos abiertos, cómo seguir",
        "en": "co-author hook: where we are, open threads, how to continue"},
    "personajes_lugares": {"ca": "personatges i llocs del relat",
                           "es": "personajes y lugares del relato",
                           "en": "story characters and places"},
    "estructura_apertura_cierre": {
        "ca": "estructura: obertura, desenvolupament, tancament",
        "es": "estructura: apertura, desarrollo, cierre",
        "en": "structure: opening, development, ending"},
    "metrica_ritmo_estrofas": {
        "ca": "mètrica, ritme i estrofes (comptats, no inventats)",
        "es": "métrica, ritmo y estrofas (contados, no inventados)",
        "en": "metre, rhythm and stanzas (counted, not invented)"},
    "metrica_versos": {"ca": "mètrica de versos", "es": "métrica de versos",
                       "en": "verse metre"},
    "metrica_versos_estricta": {
        "ca": "mètrica estricta de vers (és prosa)",
        "es": "métrica estricta de verso (es prosa)",
        "en": "strict verse metre (it is prose)"},
    "recursos_literarios": {
        "ca": "recursos literaris: metàfores, comparacions, imatges",
        "es": "recursos literarios: metáforas, comparaciones, imágenes",
        "en": "literary devices: metaphors, similes, imagery"},
    "tema_imagenes": {"ca": "tema i imatges recurrents",
                      "es": "tema e imágenes recurrentes",
                      "en": "theme and recurring imagery"},
    "tema": {"ca": "tema principal i subtemes",
             "es": "tema principal y subtemas",
             "en": "main theme and subthemes"},
    "tono_registro": {"ca": "to i registre", "es": "tono y registro",
                      "en": "tone and register"},
    "estructura_reflexiones": {
        "ca": "estructura de les reflexions (ordre, ecos, tancaments)",
        "es": "estructura de las reflexiones (orden, ecos, cierres)",
        "en": "structure of the reflections (order, echoes, closings)"},
    "personajes_escenas_novela": {
        "ca": "esquema de novel·la: personatges i escenes inventats",
        "es": "esquema de novela: personajes y escenas inventados",
        "en": "novel schema: invented characters and scenes"},
    "tesis_argumentos": {"ca": "tesi i arguments",
                         "es": "tesis y argumentos",
                         "en": "thesis and arguments"},
    "estructura_argumentativa": {
        "ca": "estructura argumentativa (introducció, cos, conclusió)",
        "es": "estructura argumentativa (introducción, cuerpo, conclusión)",
        "en": "argumentative structure (introduction, body, conclusion)"},
    "temas_crecimiento": {
        "ca": "temes de creixement personal tractats",
        "es": "temas de crecimiento personal tratados",
        "en": "personal-growth themes covered"},
    "estructura_consejos": {
        "ca": "estructura dels consells (ordre, exercicis, tancaments)",
        "es": "estructura de los consejos (orden, ejercicios, cierres)",
        "en": "advice structure (order, exercises, closings)"},
    "tono_cercano_segunda_persona": {
        "ca": "to proper i segona persona (coherència del consell)",
        "es": "tono cercano y segunda persona (coherencia del consejo)",
        "en": "close tone and second person (advice consistency)"},
    "actos_escenas": {"ca": "actes i escenes", "es": "actos y escenas",
                      "en": "acts and scenes"},
    "personajes_que_hablan": {
        "ca": "personatges que parlen (dels noms en majúscula)",
        "es": "personajes que hablan (de los nombres en mayúscula)",
        "en": "speaking characters (from the capitalised names)"},
    "dialogo_acotaciones": {
        "ca": "diàleg i acotacions escèniques",
        "es": "diálogo y acotaciones escénicas",
        "en": "dialogue and stage directions"},
    "narrador_voz_novela": {
        "ca": "narrador i veu de novel·la (no n'hi ha: parlen els personatges)",
        "es": "narrador y voz de novela (no hay: hablan los personajes)",
        "en": "novel narrator and voice (none: characters speak)"},
    "cronologia_personal": {
        "ca": "cronologia personal (dates i etapes dites al text)",
        "es": "cronología personal (fechas y etapas dichas en el texto)",
        "en": "personal chronology (dates and stages stated in the text)"},
    "temas_vivencias": {"ca": "temes i vivències recurrents",
                        "es": "temas y vivencias recurrentes",
                        "en": "recurring themes and experiences"},
    "personas_mencionadas_con_cautela": {
        "ca": "persones reals esmentades, amb cautela (no són personatges)",
        "es": "personas reales mencionadas, con cautela (no son personajes)",
        "en": "real people mentioned, with care (not characters)"},
    "personajes_ficcion": {
        "ca": "fitxes de personatge de ficció",
        "es": "fichas de personaje de ficción",
        "en": "fiction character sheets"},
    "continuidad_ficcion": {
        "ca": "continuïtat de ficció (és vida real explicada)",
        "es": "continuidad de ficción (es vida real contada)",
        "en": "fiction continuity (it is real life recounted)"},
    "legibilidad_edad": {
        "ca": "llegibilitat i edat lectora aproximada",
        "es": "legibilidad y edad lectora aproximada",
        "en": "readability and approximate reading age"},
    "personajes_cuento": {"ca": "personatges del conte",
                          "es": "personajes del cuento",
                          "en": "tale characters"},
    "repeticiones_ritmo": {
        "ca": "repeticions i ritme (clau en infantil)",
        "es": "repeticiones y ritmo (clave en infantil)",
        "en": "repetition and rhythm (key in children's writing)"},
    "tema_valores": {"ca": "tema i valors del conte",
                     "es": "tema y valores del cuento",
                     "en": "tale theme and values"},
    "estructura_pasos": {"ca": "estructura de passos i seccions",
                         "es": "estructura de pasos y secciones",
                         "en": "step and section structure"},
    "claridad_instrucciones": {
        "ca": "claredat de les instruccions",
        "es": "claridad de las instrucciones",
        "en": "instruction clarity"},
    "terminologia_consistente": {
        "ca": "terminologia consistent (mateix terme, mateix nom)",
        "es": "terminología consistente (mismo término, mismo nombre)",
        "en": "consistent terminology (same term, same name)"},
    "recursos_literarios_evitar": {
        "ca": "recursos literaris", "es": "recursos literarios",
        "en": "literary devices"},
    "tema_literario": {"ca": "tema literari", "es": "tema literario",
                       "en": "literary theme"},
}


def _descripcion(clave, idioma):
    datos = _DESCRIPCIONES_ANALISIS.get(clave)
    if datos:
        return datos[idioma]
    return clave.replace("_", " ")


def plan_analisis(genero_o_resultado, idioma=None):
    """Pla d'anàlisi per a un gènere (o per al resultat de
    ``detectar_genero``, incloent-hi híbrids).

    Retorna ``{generos, flujo_sugerido, aplicar:[{analisis,
    descripcion}], evitar:[...], extraer_entidades, nota}``.
    En un híbrid s'uneixen els ``aplicar`` dels dos gèneres i només
    s'evita el que eviten tots dos: poesia+autoajuda aplica mètrica/
    recursos **i** temes/consells, i continua evitant l'esquema de
    novel·la. Si el gènere és dubtós, el flux és preguntar a l'autor.
    """
    if isinstance(genero_o_resultado, dict):
        resultado = genero_o_resultado
        idioma = idioma or resultado.get("idioma") or "es"
        generos = [resultado.get("genero_principal") or "otro"]
        if resultado.get("es_mixto") and resultado.get("segunda_opcion"):
            generos.append(resultado["segunda_opcion"])
        dudoso = bool(resultado.get("dudoso"))
    else:
        generos = [genero_o_resultado if genero_o_resultado in GENEROS
                   else "otro"]
        idioma = idioma or "es"
        dudoso = generos == ["otro"]
    idioma = idioma if idioma in IDIOMAS else "es"

    aplicar, evitar = [], []
    for genero in generos:
        for clave in _PLANES[genero]["aplicar"]:
            if clave not in aplicar:
                aplicar.append(clave)
    conjuntos_evitar = [set(_PLANES[g]["evitar"]) for g in generos]
    comunes = set.intersection(*conjuntos_evitar) if conjuntos_evitar \
        else set()
    # El que un gènere aplica mai no s'evita per l'altre.
    evitar = [c for c in _PLANES[generos[0]]["evitar"]
              if c in comunes and c not in aplicar]
    # Salvaguarda de la casa: sense narrativa no hi ha esquema novel·la.
    if not any(g in ("novela", "relato", "teatro", "infantil")
               for g in generos) and \
            "personajes_escenas_novela" not in evitar:
        evitar.append("personajes_escenas_novela")

    flujo = "+".join(_PLANES[g]["flujo"] for g in generos)
    if dudoso and generos[0] != "otro":
        flujo = "confirmar_con_autor+" + flujo
    nota = {
        "ca": "Pla segons el gènere detectat (%s); si l'autor el "
              "corregeix, es recalcula el pla."
              % " + ".join(etiqueta_genero(g, idioma) for g in generos),
        "es": "Plan según el género detectado (%s); si el autor lo "
              "corrige, se recalcula el plan."
              % " + ".join(etiqueta_genero(g, idioma) for g in generos),
        "en": "Plan for the detected genre (%s); if the author "
              "corrects it, recompute the plan."
              % " + ".join(etiqueta_genero(g, idioma) for g in generos),
    }[idioma]
    return {
        "generos": generos,
        "etiquetas": [etiqueta_genero(g, idioma) for g in generos],
        "flujo_sugerido": flujo,
        "aplicar": [{"analisis": c, "descripcion": _descripcion(c, idioma)}
                    for c in aplicar],
        "evitar": [{"analisis": c, "descripcion": _descripcion(c, idioma)}
                   for c in evitar],
        "extraer_entidades": any(_PLANES[g]["extraer_entidades"]
                                 for g in generos),
        "preguntar_al_autor": dudoso,
        "nota": nota,
    }
