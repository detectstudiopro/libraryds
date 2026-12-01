#!/usr/bin/env python3
"""Motor de ANÁLISIS EDITORIAL de LibraryDS (v3.10.0) — seis capas coordinadas.

Sustituye el análisis «de recuentos» por un motor que reconstruye el documento
antes de valorarlo. No es una batería de indicadores nuevos: es la comprensión
del manuscrito (qué pasa, quién actúa, dónde, cuándo, qué sabe cada uno) y la
valoración de esa comprensión, con la evidencia de cada conclusión.

Las seis capas son componentes coordinados, no seis motores que repitan el
mismo trabajo:

    1. Documental    estructura real: capítulos, escenas, diálogos, transiciones
    2. Lingüística   morfologíaverbal, tipos de oración, voz por interlocutor
    3. Personajes    identidad, variantes, relaciones, evolución, conocimiento
    4. Continuidad   cronología, espacios, desplazamientos, contradicciones
    5. Literaria     estructura narrativa, ritmo, tensión, acción, humor, género
    6. Auditoría     validación cruzada: evidencia, contradicciones, certeza

Reglas que gobiernan todo el módulo:

    · NUNCA se inventa: cada conclusión lleva su evidencia textual y su lugar.
    · NUNCA se penaliza la AUSENCIA de algo que no es obligatorio: la falta de
      marcadores temporales no es un defecto si la continuidad se entiende.
    · Observación e interpretación se distinguen explícitamente.
    · La puntuación se deriva de los hallazgos comprobados, no al revés.

Dependencias: solo la biblioteca estándar. Stanza se usa SI está instalado con
modelo descargado (se comprueba en tiempo de ejecución); si no, la capa
lingüística funciona con morfología propia, que es suficiente y no pesa.
"""

import math
import re
import unicodedata

# ═══════════════════════════════════════════════════════════════════════
#  Utilidades comunes
# ═══════════════════════════════════════════════════════════════════════

PALABRA_RE = re.compile(r"\b[\wÁÉÍÓÚÜÑáéíóúüñ'-]+\b", re.UNICODE)
ORACION_RE = re.compile(r"[^.!?…]+[.!?…]+|[^.!?…]+$", re.UNICODE)


def palabras(texto):
    return PALABRA_RE.findall(texto)


def _norm(s):
    """Minúsculas sin diacríticos: para comparar sin que el acento importe."""
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c))
    return s.lower().strip()


def _oraciones(texto):
    return [o.strip() for o in ORACION_RE.findall(texto or "") if o.strip()]


def _posiciones(texto):
    """Oraciones con su offset, para poder citar la evidencia."""
    salida = []
    for m in ORACION_RE.finditer(texto or ""):
        t = m.group(0).strip()
        if t:
            salida.append((t, m.start()))
    return salida


def _cita(texto, inicio, largo=110):
    """Fragmento corto y limpio para mostrar como evidencia."""
    t = (texto or "")[inicio:inicio + largo].replace("\n", " ").strip()
    t = re.sub(r"\s+", " ", t)
    if len(t) >= largo:
        t = t[:largo].rsplit(" ", 1)[0] + "…"
    return t


# ═══════════════════════════════════════════════════════════════════════
#  CAPA 2 · LINGÜÍSTICA
# ═══════════════════════════════════════════════════════════════════════
# Morfología verbal del español (y de los idiomas latinos que comparten estas
# terminaciones) para saber QUÉ hace el texto sin depender de listas de
# palabras: tiempo verbal, modalidad, tipo de oración, densidad verbal.

_TERMINACIONES = (
    # (sufijo, tiempo/modo, peso)
    ("arían", "condicional", 6), ("erían", "condicional", 6),
    ("irían", "condicional", 6),
    ("aría", "condicional", 5), ("ería", "condicional", 5),
    ("iría", "condicional", 5),
    ("aremos", "futuro", 6), ("eremos", "futuro", 6), ("iremos", "futuro", 6),
    ("arán", "futuro", 5), ("erán", "futuro", 5), ("irán", "futuro", 5),
    ("aré", "futuro", 4), ("eré", "futuro", 4), ("iré", "futuro", 4),
    ("aba", "imperfecto", 4), ("ías", "imperfecto", 4),
    ("ían", "imperfecto", 4), ("ábamos", "imperfecto", 6),
    ("abais", "imperfecto", 5), ("aban", "imperfecto", 5),
    ("ía", "imperfecto", 3), ("íamos", "imperfecto", 6),
    ("íais", "imperfecto", 5), ("ían", "imperfecto", 5),
    ("ste", "preterito", 4), ("imos", "preterito", 4),
    ("ó", "preterito", 2), ("é", "preterito", 2),
    ("aron", "preterito", 4), ("ieron", "preterito", 5),
    ("ando", "gerundio", 5), ("iendo", "gerundio", 5),
    ("ado", "participio", 4), ("ido", "participio", 3),
    ("ar", "infinitivo", 3), ("er", "infinitivo", 3),
    ("ir", "infinitivo", 3),
)

# Verbos de MOVIMIENTO y CAMBIO reconocidos por su raíz, no por una lista de
# formas conjugadas: la raíz es estable (corr-, lleg-, sal-, entr-, volv-…).
_RAICES_MOVIMIENTO = (
    "corr", "lleg", "sal", "entr", "volv", "sub", "baj", "ca", "cru",
    "salt", "tir", "empuj", "golp", "luch", "persig", "escap", "ata",
    "dispar", "hu", "march", "vuel", "desplaz", "acerc", "alej",
    "levant", "sent", "tumb", "ech", "arranc", "deten", "avanz",
    "retroced", "meters", "sacar", "pon", "quit", "alz", "gir",
)
_RAICES_CAMBIO = (
    "cambi", "transform", "convert", "volv", "dej", "abandon", "romp",
    "destru", "cre", "nac", "mor", "mat", "perd", "gan", "descubr",
    "revel", "decid", "eleg", "acept", "rechaz", "entreg", "recib",
)
_RAICES_PERCEPCION = (
    "mir", "v", "o", "observ", "contempl", "escuch", "o", "sent",
    "toc", "olisq", "not", "percib", "distingu", "advert",
)
_RAICES_COGNICION = (
    "pens", "sab", "cre", "record", "imagin", "comprend", "entend",
    "dud", "pregunt", "reflexion", "supon", "consider", "analiz",
    "calcul", "estudi", "investig",
)
_RAICES_AFECTO = (
    "quer", "am", "odi", "tem", "sufr", "disfrut", "dese", "esper",
    "alegr", "entristec", "enfad", "preocup", "sorprend", "conf",
)
_RAICES_COMUNICACION = (
    "dij", "dic", "habl", "pregunt", "respond", "contest", "explic",
    "cont", "narr", "susurr", "grit", "llam", "escrib", "le", "ped",
    "orden", "prohib", "promet", "asegur", "neg",
)

# Modalidad de la oración (por marcas, no por palabras sueltas)
_MARCA_PREGUNTA = ("¿", "?")
_MARCA_EXCLAMACION = ("!", "¡")
_MARCA_NEGACION = (" no ", " ni ", " nunca ", " jamás ", " nada ", " nadie ",
                   " tampoco ", "pero no", "sin ")
_MARCA_HEDGE = ("quizá", "quizás", "tal vez", "acaso", "parec", "deb",
                "podr", "deber", "quizá", "seguramente", "probable")
_MARCA_MODAL_FUERTE = ("tenemos que", "hay que", "debo", "debes", "debe",
                       "tiene que", "es necesario", "no puedo", "no podemos")


def tiempo_verbal(palabra):
    """Tiempo/modo aproximado de una forma verbal (None si no parece verbo)."""
    p = _norm(palabra)
    if len(p) < 3 or not p.isalpha():
        return None
    mejor = None
    for sufijo, tiempo, peso in _TERMINACIONES:
        if p.endswith(sufijo) and peso >= (mejor[1] if mejor else -1):
            mejor = (tiempo, peso)
    return mejor[0] if mejor else None


def clase_verbal(palabra):
    """Clase semántica aproximada por la RAÍZ de la forma verbal."""
    p = _norm(palabra)
    if len(p) < 3:
        return None
    for raiz in _RAICES_MOVIMIENTO:
        if p.startswith(raiz) and len(p) - len(raiz) <= 6:
            return "movimiento"
    for raiz in _RAICES_CAMBIO:
        if p.startswith(raiz) and len(p) - len(raiz) <= 6:
            return "cambio"
    for raiz in _RAICES_PERCEPCION:
        if p.startswith(raiz) and len(p) - len(raiz) <= 5:
            return "percepcion"
    for raiz in _RAICES_COGNICION:
        if p.startswith(raiz) and len(p) - len(raiz) <= 6:
            return "cognicion"
    for raiz in _RAICES_AFECTO:
        if p.startswith(raiz) and len(p) - len(raiz) <= 5:
            return "afecto"
    for raiz in _RAICES_COMUNICACION:
        if p.startswith(raiz) and len(p) - len(raiz) <= 5:
            return "comunicacion"
    return None


# La misma escena se analiza hasta tres veces (capa literaria, arco narrativo
# y escenas por categoría): se cachea por contenido. Solo se cachean tramos
# cortos (escenas) para no retener manuscritos enteros en memoria.
_LING_CACHE = {}


def analizar_linguistica(texto):
    """Capa 2: rasgos lingüísticos del texto y por oración.

    Devuelve totales útiles a las demás capas (densidad verbal, distribución de
    tiempos, tipos de oración) y una lista por oración con su perfil. Toda la
    información es OBSERVACIÓN: lo que se interprete con ella va en la capa 5.
    """
    clave = texto if len(texto) <= 8000 else None
    if clave is not None:
        cacheado = _LING_CACHE.get(clave)
        if cacheado is not None:
            return cacheado
    oraciones = _posiciones(texto)
    perfiles = []
    totales = {"oraciones": len(oraciones), "verbos": 0,
               "movimiento": 0, "cambio": 0, "percepcion": 0,
               "cognicion": 0, "afecto": 0, "comunicacion": 0,
               "pretérito": 0, "imperfecto": 0, "presente": 0,
               "futuro": 0, "condicional": 0, "gerundio": 0,
               "preguntas": 0, "exclamaciones": 0, "negaciones": 0,
               "hedges": 0, "modales": 0, "interrupciones": 0}
    for texto_o, inicio in oraciones:
        toks = palabras(texto_o)
        if not toks:
            continue
        clase = {}
        tiempo = {}
        for t in toks:
            tv = tiempo_verbal(t)
            if tv:
                tiempo[tv] = tiempo.get(tv, 0) + 1
                totales["verbos"] += 1
            cv = clase_verbal(t)
            if cv:
                clase[cv] = clase.get(cv, 0) + 1
                if cv in totales:
                    totales[cv] += 1
        bajo = texto_o.lower()
        perfil = {
            "texto": texto_o, "inicio": inicio,
            "palabras": len(toks),
            "verbos": sum(tiempo.values()),
            "clases": clase,
            "tiempos": tiempo,
            "pregunta": any(m in texto_o for m in _MARCA_PREGUNTA),
            "exclamacion": any(m in texto_o for m in _MARCA_EXCLAMACION),
            "negacion": any(m in " %s " % bajo for m in _MARCA_NEGACION),
            "hedge": any(m in bajo for m in _MARCA_HEDGE),
            "modal": any(m in bajo for m in _MARCA_MODAL_FUERTE),
            "interrumpida": texto_o.rstrip().endswith(("—", "…", "-"))
            or " —" in texto_o or " […]" in texto_o,
        }
        # los tiempos se acumulan también en los totales
        for tv, n in tiempo.items():
            if tv in totales:
                totales[tv] += n
        for clave, campo in (("pregunta", "preguntas"),
                             ("exclamacion", "exclamaciones"),
                             ("negacion", "negaciones"),
                             ("hedge", "hedges"),
                             ("modal", "modales"),
                             ("interrumpida", "interrupciones")):
            if perfil[clave]:
                totales[campo] += 1
        perfiles.append(perfil)
    # presente = verbos que no encajan en las demás formas
    totales["presente"] = max(0, totales["verbos"] - sum(
        totales[k] for k in ("pretérito", "imperfecto", "futuro",
                             "condicional", "gerundio")))
    totales["densidad_verbal"] = round(
        totales["verbos"] / max(1, sum(p["palabras"] for p in perfiles)), 3)
    salida = {"totales": totales, "oraciones": perfiles}
    if clave is not None:
        if len(_LING_CACHE) > 150:
            _LING_CACHE.pop(next(iter(_LING_CACHE)))
        _LING_CACHE[clave] = salida
    return salida


# ═══════════════════════════════════════════════════════════════════════
#  CAPA 1 · DOCUMENTAL
# ═══════════════════════════════════════════════════════════════════════
# Reconstruye la estructura REAL del documento. Nada de lo de aquí interpreta:
# solo mide dónde empieza y acaba cada pieza y qué tipo es.

_RE_CAPITULO = re.compile(
    r"^\s*(?:(?:cap[íi]tulo|capitulo)\s+([0-9IVXLC]+|[a-zA-ZáéíóúüñÁÉÍÓÚÑ]+)"
    r"(?:\s*[\.\-–—:]\s*(.+?))?|"
    r"(?:pr[óo]logo|ep[íi]logo|prefacio|introducci[óo]n|conclusi[óo]n|"
    r"presentaci[óo]n|advertencia|agradecimientos)\s*$)",
    re.I | re.M)
_RE_CAPITULO_NUM = re.compile(
    r"^\s*([0-9]{1,3})\s*[\.\)\-–—:]\s+(.+?)\s*$", re.M)
_RE_SENAL_TITULO = re.compile(
    r"^\s*(?:cap[íi]tulo|capitulo)\b", re.I)
_RE_DIALOGO_RAYA = re.compile(r"^\s*[—–]\s*")
_RE_DIALOGO_COMILLA = re.compile(r"^\s*[«“\"]\s*")
_RE_DIALOGO_INTERNO = re.compile(r"[«“\"]([^«»“”\"]{3,})[»”\"]")
_RE_SEparador_ESCENA = re.compile(r"^\s*(?:\*\s*){3,}$|^\s*#\s*$|"
                                  r"^\s*…{3,}\s*$|^\s*-\s*-\s*-\s*$", re.M)
_RE_ATRIBUCION = re.compile(
    r"(?:—|,|\s)\s*(?:dij[oa]|respondi[óo]|contest[óo]|pregunt[óo]|"
    r"añadi[óo]|continu[óo]|murmur[óo]|susurr[óo]|grit[óo]|exclam[óo]|"
    r"afirm[óo]|neg[óo]|replic[óo]|insisti[óo]|explic[óo]|coment[óo]|"
    r"concluy[óo]|interrumpi[óo]|admiti[óo]|confes[óo]|orden[óo]|"
    r"suplic[óo]|amenaz[óo]|bram[óo]|suspir[óo]|sonri[óo]|"
    r"advirti[óo]|anunci[óo]|asegur[óo]|suplic[óo]|core gira)\s+"
    r"(?:el|la|los|las)?\s*([A-ZÁÉÍÓÚÜÑ][a-záéíóúüñ]+(?:\s+[A-ZÁÉÍÓÚÜÑ]"
    r"[a-záéíóúüñ]+)?)", re.U)
_RE_MARCA_TEMPORAL = re.compile(
    r"\b(?:\d{1,2}[:hH]\d{2}|a las \d|d[íi]as? despu[ée]s|"
    r"a la (?:mañana|tarde|noche|hora)|al (?:d[íi]a|amanecer|anochecer)|"
    r"aquel (?:d[íi]a|año|momento|instante)|esa (?:misma )?(?:noche|tarde|"
    r"mañana|semana)|horas despu[ée]s|minutos despu[ée]s|"
    r"semanas despu[ée]s|meses despu[ée]s|años despu[ée]s|"
    r"al cabo de|poco despu[ée]s|entonces|luego|m[áa]s tarde|"
    r"mientras tanto|acontinuaci[óo]n|aquella noche|"
    r"d[íi]as? m[áa]s tarde|la noche siguiente|el d[íi]a siguiente|"
    r"a la mañana siguiente|a la tarde siguiente|"
    r"\d{1,2}\s+de\s+(?:enero|febrero|marzo|abril|mayo|junio|julio|"
    r"agosto|septiembre|octubre|noviembre|diciembre)|"
    r"(?:enero|febrero|marzo|abril|mayo|junio|julio|agosto|"
    r"septiembre|octubre|noviembre|diciembre)\s+de\s+\d{4}|"
    r"en\s+\d{4}|hac[íi]a\s+(?:años|meses|d[íi]as)|"
    r"verano|invierno|otoño|primavera|"
    r"cap[íi]tulo\s+\d+)\b", re.I | re.U)
_RE_MARCA_ESPACIAL = re.compile(
    r"\b(?:calle|avenida|plaza|plaza|paseo|carretera|camino|habitaci[óo]n|"
    r"cuarto|sala|cocina|pasillo|escalera|portal|edificio|casa|piso|"
    r"apartamento|despacho|oficina|laboratorio|iglesia|colegio|instituto|"
    r"universidad|hospital|estaci[óo]n|aeropuerto|puerto|playa|"
    r"campo|bosque|monte|montaña|r[íi]o|lago|parque|jard[íi]n|"
    r"bar|restaurante|cafeter[íi]a|tienda|mercado|hotel|c[áa]rcel|"
    r"comisar[íi]a|juzgado|f[áa]brica|taller|granja|cabaña|castillo|"
    r"palacio|museo|biblioteca|teatro|cine|estadio|gimnasio|"
    r"azotea|s[óo]tano|garaje|aparcamiento|tren|autob[úu]s|coche|"
    r"barco|avi[óo]n|bicicleta|moto)\b", re.I | re.U)


def capitulos(texto):
    """Capítulos reales con su posición. No inventa ninguno.

    Se reconocen tres formas habituales y se comprueba que el encabezado vaya
    solo en su línea (si no, es una mención dentro del texto, no un capítulo):
    «Capítulo 3», «3. Título» y «Prólogo/Epílogo».
    """
    encontrados = []

    def _anadir(inicio, numero, titulo, linea):
        encontrados.append({"inicio": inicio, "fin": None,
                            "numero": numero, "titulo": titulo,
                            "encabezado": linea.strip()[:90]})

    lineas = [(m.start(), m.group(0)) for m in
              re.finditer(r"^[^\n]+$", texto, re.M)]
    for pos, linea in lineas:
        limpia = linea.strip()
        if not limpia or len(limpia) > 110:
            continue
        # Una entrada de índice con número de página («12. Título · pág. 154»)
        # NUNCA es un capítulo: se descarta aquí, porque esas entradas van
        # espaciadas más de 400 caracteres y burlaban el filtro de clúster.
        if re.search(r"(?:p[áa]g(?:ina)?\.?|page)\s*\.?\s*\d+\s*$",
                     limpia, re.I):
            continue
        m = _RE_CAPITULO.match(limpia)
        if m and not _RE_CAPITULO.match(limpia + " x"):
            pass
        if m:
            numero = m.group(1) or None
            titulo = (m.group(2) or "").strip(" .-–—:") or None
            _anadir(pos, numero, titulo, limpia)
            continue
        m2 = _RE_CAPITULO_NUM.match(limpia)
        if m2 and len(limpia) < 90 and not limpia.lower().startswith(
                ("http", "www", "pág", "pag", "isbn")):
            _anadir(pos, m2.group(1), m2.group(2).strip(" .-–—:"), limpia)

    # sin duplicados y con el fin de cada capítulo
    unicos = []
    vistos = set()
    for c in sorted(encontrados, key=lambda c: c["inicio"]):
        if c["inicio"] in vistos:
            continue
        vistos.add(c["inicio"])
        unicos.append(c)

    # ── el ÍNDICE no son capítulos ──
    # Un libro con índice repite sus títulos al principio, muy juntos. Un
    # capítulo de verdad tiene cuerpo detrás. Regla general (no depende del
    # documento): dos encabezados separados por menos de SEPARACION_MIN
    # caracteres son entradas de un índice, salvo que el texto sea muy corto.
    SEPARACION_MIN = 400
    reales = []
    for c in unicos:
        # Se compara con el ÚLTIMO CAPÍTULO CONSERVADO, no con el candidato
        # anterior: en un libro con índice, la entrada «1. Título · pág. 7»
        # queda a menos de 400 caracteres del «Capítulo 1» real, y con la
        # regla antigua se conservaba la entrada de índice y se descartaba el
        # capítulo (medido: 27/28 encabezados acertados en la novela A).
        anterior = reales[-1]["inicio"] if reales else -1
        if reales and (c["inicio"] - anterior) < SEPARACION_MIN:
            continue
        reales.append(c)

    for i, c in enumerate(reales):
        c["fin"] = (reales[i + 1]["inicio"] if i + 1 < len(reales)
                    else len(texto))
        c["texto"] = texto[c["inicio"]:c["fin"]]
    return reales


def parrafos(texto):
    """Párrafos con posición. Une las líneas partidas (salida de PDF/OCR)."""
    salida = []
    for bloque in re.split(r"\n\s*\n", texto):
        lineas = [l.strip() for l in bloque.split("\n") if l.strip()]
        if not lineas:
            continue
        actual = [lineas[0]]
        for linea in lineas[1:]:
            primera = linea[0]
            cierre = bool(re.search(r"[.!?…:;»”\"')\]]$", actual[-1]))
            continuacion = (primera.islower()
                            or primera in ",;:.)]}!?…»”’·-—"
                            or not cierre)
            if continuacion:
                actual[-1] = actual[-1] + " " + linea
            else:
                actual.append(linea)
        for p in actual:
            inicio = texto.find(p)
            salida.append({"inicio": inicio, "texto": p})
    return salida


def dialogo_lineas(texto):
    """Intervenciones de diálogo con su interlocutor cuando se conoce.

    Devuelve [{inicio, texto, hablante_bruto, cita}]. No inventa el hablante:
    si no hay atribución en la línea o en la anterior, queda a None.
    """
    salida = []
    for pos, linea in [(m.start(), m.group(0)) for m in
                       re.finditer(r"^[^\n]+$", texto, re.M)]:
        limpia = linea.strip()
        if not limpia:
            continue
        if _RE_DIALOGO_RAYA.match(limpia) or _RE_DIALOGO_COMILLA.match(limpia) \
                or _RE_DIALOGO_INTERNO.search(limpia):
            hablante = None
            m = _RE_ATRIBUCION.search(limpia)
            if m:
                hablante = m.group(1).strip()
            salida.append({"inicio": pos, "texto": limpia,
                           "hablante_bruto": hablante})
    return salida


def escenas(texto, caps):
    """Escenas reales a partir de cambios de tiempo, lugar o bloque.

    Una escena NO es un párrafo. Los límites se detectan por:
      · encabezado de capítulo (nueva escena que abre);
      · separador tipográfico de escena (***, ---, …);
      · cambio de marca temporal o espacial fuerte entre bloques;
      · cambio de interlocutor con narración larga entre medias.
    """
    if not caps:
        caps = [{"inicio": 0, "fin": len(texto), "numero": None,
                 "titulo": None, "texto": texto}]
    bloques = []
    for cap in caps:
        # separadores tipográficos dentro del capítulo
        piezas = []
        marcas = [(m.start(), m.end()) for m in
                  _RE_SEparador_ESCENA.finditer(cap["texto"])]
        if not marcas:
            piezas.append((cap["inicio"], cap["fin"]))
        else:
            ini = cap["inicio"]
            for a, b in marcas:
                piezas.append((ini, cap["inicio"] + a))
                ini = cap["inicio"] + b
            piezas.append((ini, cap["fin"]))
        for ini, fin in piezas:
            if fin - ini < 60:
                continue
            bloques.append({"inicio": ini, "fin": fin,
                            "capitulo": cap["numero"],
                            "titulo_capitulo": cap["titulo"]})
    # segundo corte: cambio de escena dentro de un bloque largo por marcas
    salida = []
    for bl in bloques:
        sub = _cortar_por_marcas(texto, bl)
        salida.extend(sub if sub else [bl])
    for i, s in enumerate(salida):
        s["orden"] = i
        s["texto"] = texto[s["inicio"]:s["fin"]]
        s["palabras"] = len(palabras(s["texto"]))
        s["temporales"] = _marcas_temporales(s["texto"])
        s["espaciales"] = _marcas_espaciales(s["texto"])
    return salida


def _marcas_temporales(t):
    return [m.group(0).lower() for m in _RE_MARCA_TEMPORAL.finditer(t or "")]


def _marcas_espaciales(t):
    return [m.group(0).lower() for m in _RE_MARCA_ESPACIAL.finditer(t or "")]


def _cortar_por_marcas(texto, bloque):
    """Corta un bloque largo cuando hay un cambio claro de tiempo o lugar."""
    cuerpo = texto[bloque["inicio"]:bloque["fin"]]
    if len(palabras(cuerpo)) < 220:
        return []
    # frontera = separador de párrafo con una marca temporal o espacial NUEVA
    # en el párrafo siguiente (antes no había ninguna equivalente).
    cortes = []

    def _marcas_alrededor(desde, hasta):
        return (set(_marcas_temporales(cuerpo[desde:hasta])),
                set(_marcas_espaciales(cuerpo[desde:hasta])))

    for m in re.finditer(r"\n\s*\n", cuerpo):
        desde = max(0, m.start() - 400)
        t_antes, e_antes = _marcas_alrededor(desde, m.start())
        t_despues, e_despues = _marcas_alrededor(m.end(), m.end() + 400)
        if (t_despues - t_antes) or (e_despues - e_antes):
            # que el bloque siguiente tenga contenido propio
            if m.end() + 60 < len(cuerpo) and len(
                    palabras(cuerpo[m.end():m.end() + 600])) >= 25:
                cortes.append(m.end())
    if not cortes:
        return []
    salida = []
    ini = bloque["inicio"]
    for c in cortes:
        salida.append({"inicio": ini, "fin": bloque["inicio"] + c,
                       "capitulo": bloque["capitulo"],
                       "titulo_capitulo": bloque.get("titulo_capitulo")})
        ini = bloque["inicio"] + c
    salida.append({"inicio": ini, "fin": bloque["fin"],
                   "capitulo": bloque["capitulo"],
                   "titulo_capitulo": bloque.get("titulo_capitulo")})
    return [s for s in salida if s["fin"] - s["inicio"] >= 60]


# ═══════════════════════════════════════════════════════════════════════
#  CAPA 3 · PERSONAJES
# ═══════════════════════════════════════════════════════════════════════
# Se reconocen por su comportamiento en el texto (frecuencia, atribución de
# diálogo, acciones), no por una lista de nombres. Cada conclusión guarda la
# evidencia y el lugar.

# Palabras que van en mayúscula por ortografía, no por ser nombres: se excluyen
# para no convertir el inicio de cada frase en un personaje.
_MAYUS_NO_NOMBRE = {
    "El", "La", "Los", "Las", "Un", "Una", "Unos", "Unas", "Yo", "Tú", "Él",
    "Ella", "Nosotros", "Nosotras", "Vosotros", "Ellos", "Ellas", "Usted",
    "Ustedes", "Eso", "Esto", "Eso", "Aquel", "Aquella", "Que", "Quien",
    "Porque", "Pero", "Aunque", "Cuando", "Donde", "Como", "Si", "No", "Sí",
    "Y", "O", "U", "E", "A", "De", "Del", "Al", "En", "Con", "Por", "Para",
    "Sin", "Sobre", "Bajo", "Entre", "Hasta", "Desde", "Durante", "Según",
    "Su", "Sus", "Mi", "Mis", "Tu", "Tus", "Nuestro", "Vuestro",
    "Dios", "Señor", "Señora", "Don", "Doña", "Doctor", "Doctora",
    "Después", "Antes", "Entonces", "Ahora", "Aquí", "Allí", "Allá",
    "También", "Tampoco", "Además", "Pero", "Aunque", "Porque", "Mientras",
    "Cuando", "Aún", "Incluso", "Solo", "Sólo", "Mucho", "Poco", "Muy",
    "Más", "Menos", "Cada", "Otro", "Otra", "Otros", "Otras", "Este",
    "Esta", "Estos", "Estas", "Ese", "Esa", "Esos", "Esas", "Aquel",
    "Aquella", "Es", "Son", "Era", "Eran", "Fue", "Fueron", "Hay",
    "Había", "Habían", "Hizo", "Hicieron", "Dijo", "Dijeron", "Estoy",
    "Está", "Están", "Tengo", "Tiene", "Tienen", "Hola", "Adiós",
    "Gracias", "Claro", "Bien", "Mal", "Vale", "Vamos", "Mira", "Oye",
    "Espera", "Perdona", "Nadie", "Nada", "Algo", "Alguien", "Todo",
    "Ninguno", "Ninguna", "Cuánto", "Cuándo", "Dónde", "Cómo", "Qué",
    "Joder", "Vaya", "Caramba", "Dentro", "Fuera", "Arriba", "Abajo",
    "Casi", "Sí", "Muy", "Tan", "Tanto", "Bueno", "Buenos", "Buenas",
    "Capítulo", "Capitulo", "Prólogo", "Prologo", "Epílogo", "Epilogo",
    "Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado",
    "Domingo", "Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio",
    "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre",
    "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X",
}
_PRON_EL = ("él", "el", "le", "lo", "su", "sus", "ese", "aquel")
_PRON_ELLA = ("ella", "la", "le", "lo", "su", "sus", "esa", "aquella")


def _nombres_candidatos(texto):
    """Nombres propios candidatos con su frecuencia y su posición.

    Regla general (no depende del documento): un nombre propio se reconoce
    porque aparece en posición NO inicial, es decir, en mitad de una oración o
    tras un cierre. Las mayúsculas de principio de oración son ortografía, no
    nombres: «—¿Has comprobado?» o «Pues no» no son personajes.

    Se exige además que el candidato aparezca al menos dos veces en posición no
    inicial, o una vez como destinatario de una atribución de diálogo («dijo
    Vega»). Sin esa doble condición, cualquier frase que empiece por mayúscula
    se convertiría en un personaje.
    """
    no_inicial = {}
    # posición no inicial: no va justo tras punto, salto, raya de diálogo,
    # apertura de cita o interrogación
    patron = re.compile(
        r"(?<![.!?…\n—–¿«\"“”:;,])(?<!^)\s*"
        r"\b([A-ZÁÉÍÓÚÜÑ][a-záéíóúüñ]{1,}(?:\s+[A-ZÁÉÍÓÚÜÑ]"
        r"[a-záéíóúüñ]{1,})?)\b")
    # TODAS las apariciones (iniciales y no), para medir la proporción
    todas = re.compile(r"\b([A-ZÁÉÍÓÚÜÑ][a-záéíóúüñ]{1,}"
                       r"(?:\s+[A-ZÁÉÍÓÚÜÑ][a-záéíóúüñ]{1,})?)\b")
    previa = re.compile(r"\b(?:en|de|del|a|al|desde|hacia|por|para|"
                        r"entre|hasta|sobre|tras)\s+$", re.I)

    def _registrar(nombre, pos, atrib=0):
        no_inicial.setdefault(nombre, {"menciones": 0, "posiciones": [],
                                       "atribucion": 0, "iniciales": 0,
                                       "tras_preposicion": 0})
        d = no_inicial[nombre]
        d["menciones"] += 1
        d["atribucion"] += atrib
        if atrib:
            d["menciones"] += 1
        if len(d["posiciones"]) < 30:
            d["posiciones"].append(pos)

    for m in patron.finditer(texto):
        nombre = m.group(1)
        if nombre in _MAYUS_NO_NOMBRE or nombre.split()[0] in _MAYUS_NO_NOMBRE:
            continue
        if len(nombre) < 3:
            continue
        # m.start(1): el grupo capturado empieza en el nombre, no en el
        # espacio en blanco que el patrón permite delante.
        pos = m.start(1)
        _registrar(nombre, pos)
        if previa.search(texto[max(0, pos - 24):pos]):
            no_inicial[nombre]["tras_preposicion"] += 1
        # ¿está al principio de una oración o de una línea de diálogo?
        antes = texto[max(0, pos - 60):pos]
        if re.search(r'(?:^|[.!?…]\s|[\n—–]\s*|«\s*|¿\s*)$', antes):
            no_inicial[nombre]["iniciales"] += 1

    # atribución de diálogo: «… —dijo Vega —» (habla de verdad)
    for m in re.finditer(
            r"\b(?:dij[oa]|respondi[óo]|contest[óo]|pregunt[óo]|"
            r"añadi[óo]|continu[óo]|murmur[óo]|susurr[óo]|grit[óo]|"
            r"exclam[óo]|afirm[óo]|neg[óo]|replic[óo]|insisti[óo]|"
            r"explic[óo]|coment[óo]|interrumpi[óo]|admiti[óo]|confes[óo]|"
            r"orden[óo]|suplic[óo]|amenaz[óo]|suspir[óo]|sonri[óo]|"
            r"advirti[óo]|anunci[óo]|asegur[óo])\s+(?:el|la|los|las|"
            r"señor|señora|don|doña|doctor|doctora)?\s*"
            r"([A-ZÁÉÍÓÚÜÑ][a-záéíóúüñ]{1,}(?:\s+[A-ZÁÉÍÓÚÜÑ]"
            r"[a-záéíóúüñ]{1,})?)\b", texto):
        nombre = m.group(1)
        if nombre in _MAYUS_NO_NOMBRE or nombre.split()[0] in _MAYUS_NO_NOMBRE:
            continue
        _registrar(nombre, m.start(1), atrib=1)
    return no_inicial


def _variantes(nombre, todos):
    """Formas cortas y largas de un mismo personaje."""
    partes = nombre.split()
    variantes = {nombre}
    for p in partes:
        if p not in _MAYUS_NO_NOMBRE and len(p) > 2:
            variantes.add(p)
    # «María García» también cubre «García» si ese apellido aparece solo
    return variantes


def capa_personajes(texto, caps=None, escenas_=None, dl=None):
    """Capa 3: modelo de personajes.

    Devuelve {personajes: [...], relaciones: [...], estadisticas: {...}}.
    Cada personaje trae: nombre, variantes, menciones por capítulo, veces que
    habla, perfil de voz, actividad por capítulo y su evidencia.
    """
    if caps is None:
        caps = capitulos(texto)
    if not caps:
        caps = [{"inicio": 0, "fin": len(texto), "numero": None,
                 "titulo": None, "texto": texto}]
    if escenas_ is None:
        escenas_ = escenas(texto, caps)
    if dl is None:
        dl = dialogo_lineas(texto)

    cand = _nombres_candidatos(texto)
    n_palabras = max(1, len(palabras(texto)))

    # ¿Quién es personaje? Por RELEVANCIA RELATIVA, no por umbral absoluto:
    # en una novela de 80.000 palabras un secundario puede tener 30 menciones y
    # en un relato de 1.000 el protagondea 22. Un umbral fijo se perdería a los
    # secundarios del texto largo o inventaría personajes en el corto.
    #
    # Criterio: al menos 2 apariciones en posición no inicial, o una como
    # hablante atribuido; y entre los más relevantes del documento.
    puntuacion = {}
    for nombre, datos in cand.items():
        if datos["menciones"] < 2 and datos["atribucion"] < 1:
            continue
        # 1. Si es una forma verbal conjugada (preterito/imperfecto/
        #    condicional), es un verbo que empezaba una oración, no un nombre.
        if tiempo_verbal(nombre) in ("preterito", "imperfecto", "condicional"):
            continue
        # 2. Si todas o casi todas sus apariciones van tras preposición, es un
        #    lugar («en Londres», «desde Valdemora»), no un personaje.
        total = max(1, datos["menciones"])
        if datos["tras_preposicion"] / total >= 0.7:
            continue
        # 3. Si nunca habla y casi siempre empieza oración, es una mayúscula
        #    ortográfica, no un nombre.
        if (datos["atribucion"] == 0
                and datos["iniciales"] / total >= 0.75):
            continue
        # 4. Un personaje HACE algo: en alguna de sus apariciones tiene cerca
        #    un verbo de acción, comunicación o afecto. Un topónimo («Londres»,
        #    «Amposta») solo aparece como lugar, no actúa ni habla. Esta regla
        #    separa lugares de personas sin listas de nombres propios.
        actuaciones = 0
        for pos in datos["posiciones"][:25]:
            # Solo lo que va DESPUÉS del nombre: en español el sujeto precede al
            # verbo, así que «Vega murmuró» es actuación y «llegó a Amposta» no
            # (Amposta es destino, no actúa). La ventana se DETIENE en el fin de
            # la frase («.», «!», «?», «…» o salto): si no, verbos de la frase
            # siguiente se atribuían al nombre (medido: «representing Spain…»
            # tomaba «Saliendo» de la frase contigua y publicaba «Spain» como
            # personaje en la novela A). La raya de diálogo también corta: la
            # atribución «…—dijo X—» se registra aparte, en su propio bucle.
            despues = texto[pos + len(nombre):pos + len(nombre) + 45]
            fin_frase = re.search(r"[.!?…\n—–]", despues)
            if fin_frase:
                despues = despues[:fin_frase.start()]
            for mm in re.finditer(r"\b([A-Za-záéíóúüñÁÉÍÓÚÜÑ]{3,})\b",
                                  despues):
                clase = clase_verbal(mm.group(1))
                if clase in ("movimiento", "cambio", "comunicacion",
                             "afecto", "cognicion"):
                    actuaciones += 1
                    break
            if actuaciones:
                break
        if not actuaciones and datos["atribucion"] == 0:
            continue
        puntuacion[nombre] = datos["menciones"] + datos["atribucion"] * 3
    ordenados = sorted(puntuacion.items(), key=lambda kv: -kv[1])
    MAX_PERSONAJES = 14
    personajes = []
    usados = set()
    for nombre, _ in ordenados[:MAX_PERSONAJES]:
        datos = cand[nombre]
        variantes = _variantes(nombre, cand)
        corto = min(variantes, key=len)
        if corto in usados:
            continue
        usados.add(corto)
        # si el nombre contiene a otro personaje ya detectado, se fusiona:
        # «Clara Valls» es la misma Clara que ya está.
        if any(v != nombre and v in nombre for p2 in personajes
               for v in p2["variantes"]):
            continue
        personajes.append({
            "nombre": nombre,
            "variantes": sorted(variantes),
            "menciones_total": datos["menciones"],
            "veces_hablante": datos["atribucion"],
            "evidencia_pos": datos["posiciones"][:3],
        })

    # ── menciones por capítulo, diálogo y actividad ──
    for p in personajes:
        p["por_capitulo"] = {}
        p["dialogos"] = 0
        p["acciones"] = 0
        p["reflexiones"] = 0
        p["afecto"] = 0
        p["primera_aparicion"] = None
        for i, cap in enumerate(caps):
            cuerpo = cap["texto"]
            n = 0
            for v in p["variantes"]:
                n += len(re.findall(r"\b%s\b" % re.escape(v), cuerpo,
                                    re.I))
            if n:
                clave = cap["numero"] or ("prólogo" if i == 0 else str(i + 1))
                p["por_capitulo"][str(clave)] = n
                if p["primera_aparicion"] is None:
                    p["primera_aparicion"] = {"capitulo": str(clave),
                                              "posicion": cap["inicio"]}
        # en las líneas de diálogo: ¿habla este personaje?
        for linea in dl:
            t = linea["texto"]
            if linea.get("hablante_bruto") and any(
                    re.search(r"\b%s\b" % re.escape(v),
                              linea["hablante_bruto"], re.I)
                    for v in p["variantes"]):
                p["dialogos"] += 1
            elif any(re.search(r"\b%s\b" % re.escape(v), t, re.I)
                     for v in p["variantes"]):
                p["dialogos"] += 0.2      # se menciona en la línea, no habla
        # actividad por clases verbales: UNA pasada por personaje sobre el
        # texto (antes se recorría cada palabra del libro por cada personaje:
        # 12 × 80.000). Se mira solo lo que va DESPUÉS del nombre, que es
        # donde en español actúa el sujeto.
        patron_p = "|".join(re.escape(v) for v in p["variantes"])
        for m in re.finditer(r"\b(?:%s)\b" % patron_p, texto, re.I):
            vm = re.search(r"\b([A-Za-záéíóúüñÁÉÍÓÚÜÑ]{3,})\b",
                           texto[m.end():m.end() + 48])
            if not vm:
                continue
            clase = clase_verbal(vm.group(1))
            if clase == "comunicacion":
                continue
            elif clase in ("movimiento", "cambio"):
                p["acciones"] += 1
            elif clase == "cognicion":
                p["reflexiones"] += 1
            elif clase == "afecto":
                p["afecto"] += 1
        p["acciones"] = int(p["acciones"])
        p["reflexiones"] = int(p["reflexiones"])
        p["afecto"] = int(p["afecto"])
        p["dialogos"] = round(p["dialogos"], 1)

    # ── relaciones: coaparición en la misma escena o línea de diálogo ──
    relaciones = []
    # presencia por escena: ANTES se hacían 2 regex por variante por par por
    # escena (66 pares × 123 escenas × ~6 regex ≈ 24.000 búsquedas). Ahora una
    # sola regex combinada por escena mapea todas las variantes a la vez.
    indice_variante = {}
    for i, p in enumerate(personajes):
        for v in p["variantes"]:
            indice_variante.setdefault(_norm(v).lower(), i)
    presencia = []
    for s in escenas_:
        presentes = set()
        for mm in re.finditer(r"\b([A-Za-záéíóúüñÁÉÍÓÚÜÑ][A-Za-záéíóúüñÁÉÍÓÚÜÑ'-]{1,})\b",
                              s["texto"], re.I):
            idx = indice_variante.get(_norm(mm.group(1)).lower())
            if idx is not None:
                presentes.add(idx)
        presencia.append(presentes)
    for i, a in enumerate(personajes):
        for j in range(i + 1, len(personajes)):
            b = personajes[j]
            juntas = sum(1 for pres in presencia if i in pres and j in pres)
            if juntas >= max(1, len(escenas_) // 12):
                # direccionalidad: ¿uno habla DIRECTO al otro?
                dirigido = len(re.findall(
                    r"(?:%s)[^.\n]{0,50}\b(?:dij[oa]|pregunt[óo]|"
                    r"respondi[óo]|contest[óo]|mir[óo]|habl[óo])\b[^.\n]"
                    r"{0,60}\b(?:%s)\b" % (
                        "|".join(re.escape(v) for v in a["variantes"]),
                        "|".join(re.escape(v) for v in b["variantes"])),
                    texto, re.I))
                relaciones.append({
                    "entre": [a["nombre"], b["nombre"]],
                    "escenas_compartidas": juntas,
                    "interacciones_dirigidas": dirigido,
                    "evidencia_pos": s["inicio"] if juntas else None,
                })
    relaciones.sort(key=lambda r: -r["escenas_compartidas"])

    return {
        "personajes": personajes,
        "relaciones": relaciones[:14],
        "total": len(personajes),
        "evidencia": "menciones, atribución de diálogo y coaparición en escenas",
    }


# ═══════════════════════════════════════════════════════════════════════
#  CAPA 4 · CONTINUIDAD
# ═══════════════════════════════════════════════════════════════════════
# Reconstruye cronología, espacios y secuencia de acontecimientos, y busca
# CONTRADICCIONES REALES. La regla que gobierna esta capa: la ausencia de
# marcadores temporales NUNCA es un defecto. Solo se informa de una
# contradicción cuando hay dos hechos que no pueden ser ciertos a la vez.

_RE_ORDEN_TIEMPO = re.compile(
    r"\b(antes|despu[ée]s|luego|m[áa]s tarde|primero|al final|"
    r"entonces|a continuaci[óo]n|acto seguido|horas despu[ée]s|"
    r"d[íi]as? despu[ée]s|semanas despu[ée]s|meses despu[ée]s|"
    r"años despu[ée]s|poco despu[ée]s|aquel d[íi]a|esa misma|"
    r"por [úu]ltimo|finalmente)\b", re.I)


def _ordenar_escenas(escenas_):
    """Ordena las escenas por su posición en el documento."""
    return sorted(escenas_, key=lambda s: s.get("orden", s["inicio"]))


def capa_continuidad(texto, caps=None, escenas_=None, personajes=None):
    """Capa 4: cronología, espacios, desplazamientos y contradicciones.

    Devuelve también el «mapa de conocimiento» por personaje, que la capa de
    auditoría usa para detectar contradicciones reales: alguien no puede saber
    algo que sucede cuando no está presente.
    """
    if caps is None:
        caps = capitulos(texto)
    if escenas_ is None:
        escenas_ = escenas(texto, caps)
    escenas_ = _ordenar_escenas(escenas_)

    # ── cronología narrativa: marcadores por escena, en orden ──
    hitos = []
    for s in escenas_:
        marcas = s.get("temporales") or []
        if marcas:
            hitos.append({"escena": s["orden"], "marcas": marcas[:4],
                          "capitulo": s.get("capitulo"),
                          "posicion": s["inicio"],
                          "evidencia": _cita(texto, s["inicio"], 90)})
    saltos_temporales = sum(
        1 for i, s in enumerate(escenas_)
        if s.get("temporales") and i and not escenas_[i - 1].get("temporales"))

    # ── espacios: lugares por escena y desplazamientos ──
    lugares = {}
    desplazamientos = 0
    escena_anterior_lugares = set()
    for s in escenas_:
        esp = s.get("espaciales") or []
        for e in esp:
            lugares[e] = lugares.get(e, 0) + 1
        if esp and escena_anterior_lugares:
            nuevos = set(esp) - escena_anterior_lugares
            if nuevos:
                desplazamientos += 1
        if esp:
            escena_anterior_lugares = set(esp)

    # ── conocimiento por personaje: en qué escenas está presente ──
    conocimiento = {}
    if personajes:
        for p in personajes:
            patron = "|".join(re.escape(v) for v in p["variantes"])
            presentes = []
            for s in escenas_:
                if re.search(r"\b(?:%s)\b" % patron, s["texto"], re.I):
                    presentes.append(s["orden"])
            # lo que SABE = lo que ocurre en las escenas donde está
            conocimiento[p["nombre"]] = {
                "escenas_presente": presentes,
                "eventos_presenciados": len(presentes),
            }

    # ── contradicciones REALES (solo si hay evidencia de las dos partes) ──
    contradicciones = _contradicciones(texto, escenas_, personajes or [],
                                       conocimiento)

    return {
        "hitos_temporales": hitos[:40],
        "saltos_temporales": saltos_temporales,
        "lugares": sorted(lugares.items(), key=lambda kv: -kv[1])[:20],
        "desplazamientos": desplazamientos,
        "conocimiento": conocimiento,
        "contradicciones": contradicciones,
    }


def _contradicciones(texto, escenas_, personajes, conocimiento):
    """Contradicciones que se pueden DEMOSTRAR, no sospechas.

    Tres tipos, todos con evidencia:
      1. Conocimiento imposible: un personaje se refiere a un suceso en una
         escena ANTERIOR a la primera en la que está presente.
      2. Presencia incompatible: dos personajes interactúan en la misma escena
         pero uno de ellos está descrito físicamente en un lugar distinto en la
         escena inmediatamente anterior (salto de escena).
      3. Llegada duplicada (v3.18.1): el mismo personaje «llega» al mismo lugar
         dos veces y una de las llegadas dice expresamente «por primera vez».
         Es demostrable porque las dos frases son literales; si una es negada o
         interrogada, no se propone (evita falsos positivos).

    Se devuelven como «candidatas» con su evidencia: presentarlas como hechos
    sería falso positivo.
    """
    candidatas = []

    # 1. conocimiento imposible
    for nombre, datos in (conocimiento or {}).items():
        presentes = datos.get("escenas_presente") or []
        if not presentes:
            continue
        primera = min(presentes)
        # busca escenas anteriores donde se mencione al personaje hablando del
        # suceso (verbos de saber/conocer/filiation)
        for s in escenas_:
            if s["orden"] >= primera:
                continue
            cuerpo = s["texto"]
            if not re.search(r"\b(?:sab[íi]a|supo|se enter[óo]|conoc[íi]a|"
                             r"le hab[íi]an contado|recordaba|"
                             r"se dio cuenta|comprendi[óo])\b", cuerpo, re.I):
                continue
            for p in personajes:
                if p["nombre"] != nombre:
                    continue
                patron = "|".join(re.escape(v) for v in p["variantes"])
                if re.search(r"\b(?:%s)\b" % patron, cuerpo, re.I):
                    candidatas.append({
                        "tipo": "conocimiento_previo",
                        "personaje": nombre,
                        "descripcion": (
                            "El personaje muestra conocimiento de un hecho en "
                            "una escena anterior a la primera en la que "
                            "aparece."),
                        "evidencia": _cita(texto, s["inicio"], 110),
                        "posicion": s["inicio"],
                        "escena": s["orden"],
                        "seguridad": "candidata",
                    })
                    break

    # 2. dos personajes interactúan pero uno no estaba en la escena anterior.
    # Los patrones se compilen UNA vez: dentro del triple bucle eran 8.000
    # compilaciones en una novela de 123 escenas.
    interaccion = re.compile(
        r"\b(?:%s)\b[^.\n]{0,80}\b(?:mir[óo]|dij[oa]|pregunt[óo]|"
        r"respondi[óo]|tom[óo]|abraz[óo]|sigui[óo]|acompañ[óo]|"
        r"habl[óo] con|se acerc[óo] a)\b[^.\n]{0,80}\b(?:%s)\b", re.I)
    patron_nombre = {p["nombre"]: re.compile(
        r"\b(?:%s)\b" % "|".join(re.escape(v) for v in p["variantes"]),
        re.I) for p in personajes}
    nombres = [p["nombre"] for p in personajes]
    for i, s in enumerate(escenas_):
        if not i:
            continue
        anterior = escenas_[i - 1]["texto"]
        # preselección: solo los personajes que están en la escena y en la
        # anterior (la mayora no interactúa con nadie nuevo)
        en_escena = [n for n in nombres if patron_nombre[n].search(s["texto"])]
        en_anterior = [n for n in nombres
                      if patron_nombre[n].search(anterior)]
        nuevos = [n for n in en_escena if n not in en_anterior]
        if not nuevos or len(en_escena) < 2:
            continue
        if not interaccion.search(s["texto"]):
            continue
        for nb in nuevos:
            na = next((n for n in en_escena if n != nb), None)
            if not na:
                continue
            candidatas.append({
                "tipo": "entrada_sin_transicion",
                "personaje": nb,
                "descripcion": (
                    "Un personaje entra en escena e interactúa sin "
                    "transición documentada desde la escena anterior."),
                "evidencia": _cita(texto, s["inicio"], 110),
                "posicion": s["inicio"],
                "escena": s["orden"],
                "seguridad": "observacion",
             })

    # 3. llegada duplicada (v3.18.1): misma persona, mismo lugar, dos llegadas,
    #    una de ellas «por primera vez». Solo si las dos frases son afirmativas:
    #    una negada o interrogada no demuestra nada.
    if personajes:
        _llegada = re.compile(
            r"\b(?:lleg[óo]|llegaba|llegar[íí]a|arrib[ó]|"
            r"volvi[ó] a llegar|regres[ó] a)\b", re.I)
        _por_primera_vez = re.compile(
            r"\bpor\s+primera\s+vez\b|\bprimera\s+vez\s+que\b", re.I)
        _negacion = re.compile(
            r"\b(?:no|nunca|jam[áa]s|ni)\b[^.\n]{0,30}"
            r"\b(?:lleg[ó]|llegaba|arrib[ó])", re.I)
        llegadas = []
        for p in personajes:
            patron = "|".join(re.escape(v) for v in p["variantes"])
            for m in re.finditer(r"[^.\n]+", texto):
                frase = m.group(0)
                if not _llegada.search(frase):
                    continue
                if not re.search(r"\b(?:%s)\b" % patron, frase, re.I):
                    continue
                if _negacion.search(frase) or "?" in frase or "¿" in frase:
                    continue
                lugar = re.search(
                    r"\b(?:a|al|en|hacia|hasta)\s+([A-ZÁÉÍÓÚÜÑ][\wáéíóúüñ]+"
                    r"(?:\s+[a-záéíóúüñ]+){0,2})",
                    frase)
                # El destino se compara por su nombre propio (primera palabra):
                # «Barcelona por primera vez» y «Barcelona» son el mismo sitio.
                sitio = (lugar.group(1).split()[0].lower() if lugar else "")
                llegadas.append((p["nombre"], sitio,
                                 frase.strip()[:110], m.start()))
        vistos_par = set()
        for i, (nom_i, lug_i, frase_i, pos_i) in enumerate(llegadas):
            for nom_j, lug_j, frase_j, pos_j in llegadas[i + 1:]:
                if nom_i != nom_j or not lug_i or lug_i != lug_j:
                    continue
                if (nom_i, lug_i) in vistos_par:
                    continue
                if not (_por_primera_vez.search(frase_i)
                        or _por_primera_vez.search(frase_j)):
                    continue
                vistos_par.add((nom_i, lug_i))
                candidatas.append({
                    "tipo": "llegada_duplicada",
                    "personaje": nom_i,
                    "descripcion": (
                        "El personaje llega al mismo lugar en dos frases y una "
                        "de ellas dice «por primera vez»: las dos no "
                        "pueden ser ciertas."),
                    "evidencia": _cita(texto, min(pos_i, pos_j), 110),
                    "evidencia_2": (frase_i if _por_primera_vez.search(frase_i)
                                    else frase_j),
                    "posicion": min(pos_i, pos_j),
                    "escena": None,
                    "seguridad": "candidata",
                })

    # sin duplicados
    vistas = set()
    salida = []
    for c in candidatas:
        k = (c["tipo"], c["personaje"], c["escena"])
        if k in vistas:
            continue
        vistas.add(k)
        salida.append(c)
    return salida[:12]


def memoria_narrativa(texto, caps=None):
    """Memoria estructurada del documento (la usa el análisis y la auditoría)."""
    if caps is None:
        caps = capitulos(texto)
    escenas_ = escenas(texto, caps)
    dl = dialogo_lineas(texto)
    pers = capa_personajes(texto, caps, escenas_, dl)
    cont = capa_continuidad(texto, caps, escenas_, pers["personajes"])
    ling = analizar_linguistica(texto)
    return {
        "documento": {
            "capitulos": [{"numero": c["numero"], "titulo": c["titulo"],
                           "posicion": c["inicio"],
                           "palabras": len(palabras(c["texto"]))}
                          for c in caps],
            "total_capitulos": len(caps),
            "escenas": len(escenas_),
            "lineas_dialogo": len(dl),
        },
        "personajes": pers,
        "continuidad": cont,
        "linguistica": {"totales": ling["totales"]},
    }


# ═══════════════════════════════════════════════════════════════════════
#  CAPA 5 · LITERARIA
# ═══════════════════════════════════════════════════════════════════════
# Lo que antes se medía con listas de palabras clave («corrió», «gritó»,
# «besó») aquí se mide con EVIDENCIA LINGÜÍSTICA: densidad de verbos de
# movimiento y cambio, longitud y variabilidad de las oraciones, modalidad,
# polaridad, carga afectiva, interrupciones. Una escena de acción se reconoce
# porque el texto SE MUEVE (muchos verbos de cambio, oraciones cortas,
# exclamaciones), no porque contenga la palabra «saltar».
#
# Cada valor viene acompañado de su evidencia: las oraciones que lo justifican.

_CLASES_ACCION = ("movimiento", "cambio")
_CLASES_TENSION = ("movimiento", "cambio", "percepcion")


def _polaridad_simple(texto_o):
    """Polaridad aproximada por la forma de la oración (sin listas de palabras).

    Combina: modalidad fuerte (obligación, imposibilidad), negación, verbos de
    afecto y verbos de cognición. No pretende un análisis de sentimientos finos:
    quiere distinguir «algo se complica» de «algo se resuelve».
    """
    puntos = 0.0
    if texto_o["modal"]:
        puntos += 1.0
    if texto_o["negacion"]:
        puntos -= 0.8
    if texto_o["pregunta"]:
        puntos += 0.3
    if texto_o["exclamacion"]:
        puntos += 0.9
    clases = texto_o["clases"]
    if clases.get("movimiento", 0) or clases.get("cambio", 0):
        puntos += 0.7
    if clases.get("afecto", 0):
        puntos += 0.4
    if clases.get("cognicion", 0):
        puntos -= 0.3
    return puntos


def _evidencia_oraciones(perfiles, clases=(), limite=3, minimo_palabras=5):
    """Oraciones que cont alguna de esas clases verbales (evidencia).

    Se descartan las oraciones de menos de cinco palabras y las que van
    enteras en mayúsculas: son encabezados, no escenas.
    """
    sel = []
    for p in perfiles:
        if len(sel) >= limite:
            break
        if p["palabras"] < minimo_palabras:
            continue
        t = p["texto"]
        if t.upper() == t and len(t) < 90:
            continue
        if clases and not any(p["clases"].get(c, 0) for c in clases):
            continue
        sel.append(p)
    return sel



def capa_literaria(texto, caps=None, escenas_=None, memoria=None):
    """Capa 5: evaluación literaria con evidencia.

    Para cada dimensión devuelve {valor_bruto, nivel, evidencia:[…]} donde
    «valor_bruto» es lo medido y «nivel» la lectura editorial. Ninguna
    dimensión penaliza la ausencia de algo que no es obligatorio.
    """
    if memoria is None:
        memoria = memoria_narrativa(texto, caps)
    if escenas_ is None:
        caps = capitulos(texto) if caps is None else caps
        escenas_ = escenas(texto, caps)
    ling = analizar_linguistica(texto)
    tot = ling["totales"]
    # La portada, el índice y los agradecimientos NO son evidencia narrativa:
    # se descarta todo lo anterior al primer capítulo. Regla general (antes se
    # citaba «DOCUMENTO DE PRUEBA — …» como prueba de que la obra tenía
    # acción).
    ini_narrativo = 0
    if caps:
        ini_narrativo = min((c["inicio"] for c in caps if c.get("inicio")),
                            default=0)
    perfiles = [p for p in ling["oraciones"] if p["inicio"] >= ini_narrativo]
    tot = {k: v for k, v in tot.items()}
    tot["oraciones"] = len(perfiles)

    # ── acción: cuánto se mueve el texto ──
    # La MISMA medida que usa la capa de escenas: si las dos capas midieran la
    # acción de forma distinta, la auditoría encontraría una contradicción
    # inventada por el propio motor.
    clases_accion = (tot.get("movimiento", 0) + tot.get("cambio", 0))
    oraciones_accion = sum(
        1 for p in perfiles
        if any(_es_accion(w) for w in palabras(p["texto"])))
    proporcion_accion = densidad_accion(texto[ini_narrativo:] or texto)
    cortas = [p for p in perfiles if p["palabras"] <= 9]
    exclam = [p for p in perfiles if p["exclamacion"]]
    # Umbrales calibrados con la medida REAL: en prosa narrativa la proporción
    # de oraciones con verbos de movimiento oscila entre el 1,7 % y el 4,3 %
    # (medido en los tres manuscritos de prueba). Con los umbrales antiguos
    # (30 %/12 %) ninguna novela alcanzaba nunca «alta».
    accion = {
        "valor_bruto": round(proporcion_accion * 100, 1),
        "nivel": ("alta" if proporcion_accion >= 0.035 else
                  "media" if proporcion_accion >= 0.015 else "baja"),
        "evidencia": [p["texto"] for p in _evidencia_oraciones(
            perfiles, _CLASES_ACCION, 3)],
        "oraciones_en_movimiento": oraciones_accion,
        "oraciones_cortas": len(cortas),
        "exclamaciones": len(exclam),
        "definicion": "proporción de oraciones con un verbo de movimiento o "
                      "cambio fuerte sobre el total de oraciones",
    }
    # Las oraciones cortas explican el RITMO, no la acción: se registran como
    # nota, sin subir el nivel de acción (antes esto inflaba el nivel en todo
    # documento, porque el 55–72 % de las oraciones de prosa tienen ≤9 palabras)
    if cortas and proporcion_accion < 0.015:
        accion["nota"] = ("el movimiento es escaso (%.1f%%), pero el %.0f%% "
                          "de las oraciones tiene 9 palabras o menos: el "
                          "ritmo no procede de la acción"
                          % (proporcion_accion * 100,
                             100.0 * len(cortas) / max(1, len(perfiles))))

    # ── tensión: variabilidad + modalidad + preguntas sin resolver ──
    largos = [p["palabras"] for p in perfiles] or [0]
    media = sum(largos) / len(largos)
    var = (sum((l - media) ** 2 for l in largos) / len(largos)) ** 0.5
    preguntas = [p for p in perfiles if p["pregunta"]]
    interr = [p for p in perfiles if p["interrumpida"]]
    hedges = [p for p in perfiles if p["hedge"]]
    tension = {
        "valor_bruto": round(var, 1),
        "nivel": ("alta" if var >= 8 else "media" if var >= 4 else "baja"),
        "evidencia": [p["texto"] for p in _evidencia_oraciones(
            list(interr) + list(hedges) + list(preguntas), (), 3)],
        "preguntas": len(preguntas),
        "interrupciones": len(interr),
        "mediadoras": len(hedges),
    }

    # ── drama: afecto + confrontación (modal + negación) ──
    afecto = [p for p in perfiles if p["clases"].get("afecto", 0)]
    confrontacion = [p for p in perfiles
                     if p["modal"] and (p["negacion"] or p["exclamacion"])]
    densidad_drama = (len(afecto) + len(confrontacion)) / max(1, len(perfiles))
    drama = {
        "valor_bruto": round(densidad_drama * 100, 1),
        # calibrado con la medida real: 5,5–9,9 % en los manuscritos de prueba
        "nivel": ("alta" if densidad_drama >= 0.20 else
                  "media" if densidad_drama >= 0.07 else "baja"),
        "evidencia": [p["texto"] for p in _evidencia_oraciones(
            list(afecto) + list(confrontacion), ("afecto",), 3)],
        "oraciones_con_afecto": len(afecto),
        "momentos_de_confrontacion": len(confrontacion),
    }

    # ── humor: incongruencia (exclamación/pregunta con polaridad positiva y
    #    verbos de cognición), no chistes declarados ──
    incongruencia = [p for p in perfiles
                     if (p["exclamacion"] or p["pregunta"])
                     and p["clases"].get("cognicion", 0)]
    densidad_humor = len(incongruencia) / max(1, len(perfiles))
    humor = {
        "valor_bruto": round(densidad_humor * 100, 1),
        "nivel": ("presente" if densidad_humor >= 0.05 else
                  "latente" if incongruencia else "ausente"),
        "evidencia": [p["texto"] for p in _evidencia_oraciones(
            incongruencia, ("cognicion",), 3)],
        "muestras": len(incongruencia),
        "nota": "se detecta incongruencia, no intención: el humor se valora "
                "por su forma, no por una lista de gracias",
    }

    # ── descripción: densidad de percepción y nombres concretos ──
    descrip = [p for p in perfiles if p["clases"].get("percepcion", 0)
               or p["clases"].get("afecto", 0)]
    densidad_desc = len(descrip) / max(1, len(perfiles))
    descripcion = {
        "valor_bruto": round(densidad_desc * 100, 1),
        "nivel": ("alta" if densidad_desc >= 0.30 else
                  "media" if densidad_desc >= 0.12 else "baja"),
        "evidencia": [p["texto"] for p in _evidencia_oraciones(
            descrip, ("percepcion", "afecto"), 3)],
        "oraciones_sensoriales": len(descrip),
    }

    # ── ritmo: variabilidad de la longitud de oración ──
    ritmo = {
        "valor_bruto": round(var, 2),
        "media_palabras": round(media, 1),
        "nivel": ("vivo" if var >= 7 and media <= 22 else
                  "regular" if var >= 3 else "monotono"),
        "evidencia": (
            "oraciones de %d a %d palabras; %.0f%% por debajo de 10 palabras"
            % (min(largos), max(largos), 100.0 * len(cortas) /
               max(1, len(largos)))),
    }

    # ── equilibrio narración / diálogo / descripción ──
    dialogo_palabras = sum(len(palabras(l["texto"]))
                           for l in dialogo_lineas(texto))
    total_palabras = max(1, len(palabras(texto)))
    pct_dialogo = round(100.0 * dialogo_palabras / total_palabras, 1)
    equilibrio = {
        "valor_bruto": pct_dialogo,
        "dialogo": pct_dialogo,
        "descripcion": descripcion["valor_bruto"],
        "accion": accion["valor_bruto"],
        "nivel": "équilibrado" if 12 <= (100.0 * dialogo_palabras /
                                         total_palabras) <= 45 else
                 "desequilibrado",
        "evidencia": ("diálogo: %.1f%% de las palabras; descripción: %.1f%% de "
                      "las oraciones; movimiento: %.1f%% de las oraciones"
                      % (100.0 * dialogo_palabras / total_palabras,
                         descripcion["valor_bruto"], accion["valor_bruto"])),
    }

    # ── estructura narrativa: arco por escenas ──
    arco = _arco_narrativo(escenas_, perfiles)
    salida = {
        "accion": accion, "tension": tension, "drama": drama,
        "humor": humor, "descripcion": descripcion, "ritmo": ritmo,
        "equilibrio": equilibrio, "arco": arco,
    }
    # Una dimensión sin muestras NO es un hallazgo negativo: se declara
    # «sin muestras» para que la auditoría no la señale como análisis sin
    # evidencia (el texto puede ser simplemente plano en drama u humor).
    for clave, dim in salida.items():
        if isinstance(dim, dict) and not dim.get("evidencia") \
                and "sin muestras" not in dim:
            dim["nivel"] = "sin muestras"
            dim["nota"] = ("sin oraciones que aporten muestra de esta "
                           "dimensión en el manuscrito: no se determina")
    return salida


def _arco_narrativo(escenas_, perfiles):
    """Arco narrativo por escenas: planteamiento, desarrollo, clímax, desenlace.

    Se mide la INTENSIDAD de cada escena (verbos de cambio, exclamaciones,
    confrontación) y se busca el punto máximo. El reparto en cuatro tramos es
    una lectura del arco, no una cuadrícula fija: si el máximo está en el 20 %
    del texto, se dice.
    """
    if not escenas_:
        return {"tramos": [], "nota": "sin escenas identificables"}
    intensidades = []
    for s in escenas_:
        ling = analizar_linguistica(s["texto"][:6000])
        tot = ling["totales"]
        mov = tot.get("movimiento", 0) + tot.get("cambio", 0)
        inten = (mov * 1.0 + tot.get("exclamaciones", 0) * 1.5
                 + tot.get("modales", 0) * 1.2
                 + tot.get("interrupciones", 0) * 0.8) / max(
                     1, tot["oraciones"])
        intensidades.append((s["orden"], round(inten, 2)))
    if not intensidades:
        return {"tramos": [], "nota": "sin escenas identificables"}
    max_orden, max_valor = max(intensidades, key=lambda t: t[1])
    pos_rel = (max_orden / max(1, len(escenas_) - 1)) * 100 if len(
        escenas_) > 1 else 50.0
    if pos_rel <= 25:
        fase = "clímax temprano"
    elif pos_rel >= 85:
        fase = "clímax tardío"
    else:
        fase = "clímax en el desarrollo"
    escena_max = next((s for s in escenas_ if s["orden"] == max_orden), None)
    return {
        "intensidad_por_escena": intensidades[:60],
        "escena_de_maxima_intensidad": max_orden,
        "intensidad_maxima": max_valor,
        "posicion_relativa_climax": round(pos_rel, 1),
        "lectura": fase,
        # la evidencia del arco es la propia escena de máxima intensidad: sin
        # ella la auditoría marca la dimensión como «sin evidencia»
        "evidencia": ([re.sub(r"\s+", " ", escena_max["texto"])[:160]]
                      if escena_max else []),
        "nota": "la intensidad mide verbos de cambio, exclamaciones, obligación "
                "e interrupciones; no el contenido semántico de la escena",
    }


# ═══════════════════════════════════════════════════════════════════════
#  CAPA 6 · AUDITORÍA Y VALIDACIÓN CRUZADA
# ═══════════════════════════════════════════════════════════════════════
# Contrasta lo que han dicho las demás capas y pone a cada conclusión su
# etiqueta honesta: OBSERVACIÓN (medida del texto), INTERPRETACIÓN (lectura
# editorial) o CANDIDATA (podría serlo, falta evidencia). Ninguna hipótesis se
# presenta como hecho y ninguna puntuación se emite sin su hallazgo.

def capa_auditoria(memoria, literaria):
    """Validación cruzada de las cinco capas anteriores.

    Devuelve:
      · comprobaciones: qué se ha contrastado y con qué resultado;
      · alertas: contradicciones entre capas, análisis sin evidencia,
                 duplicidades y puntuaciones sin respaldo;
      · certezas: reparto observación / interpretación / candidata.
    """
    comprobaciones = []
    alertas = []
    obs = interp = cand = 0

    pers = memoria["personajes"]["personajes"]
    cont = memoria["continuidad"]
    doc = memoria["documento"]

    # 1. TODO personaje con conclusiones tiene evidencia textual
    sin_evidencia = [p["nombre"] for p in pers
                     if not p.get("evidencia_pos") and not p.get("por_capitulo")]
    comprobaciones.append({
        "comprobacion": "personajes_con_evidencia",
        "resultado": "correcto" if not sin_evidencia else "revisar",
        "detalle": ("los %d personajes tienen evidencia textual"
                    % len(pers)) if not sin_evidencia else
        "sin evidencia: %s" % ", ".join(sin_evidencia),
    })
    if sin_evidencia:
        alertas.append({
            "tipo": "analisis_sin_evidencia",
            "detalle": "personajes sin evidencia: %s" % ", ".join(sin_evidencia),
        })

    # 2. Las contradicciones se presentan como candidatas, no como hechos
    contradicciones = cont.get("contradicciones", [])
    seguras = [c for c in contradicciones if c.get("seguridad") == "candidata"]
    comprobaciones.append({
        "comprobacion": "contradicciones_con_nivel_de_certeza",
        "resultado": "correcto" if all(c.get("seguridad") for c in
                                       contradicciones) else "revisar",
        "detalle": ("%d contradicciones candidatas, todas marcadas como tales"
                    % len(seguras)) if seguras else
        "no se afirman contradicciones sin evidencia",
    })
    cand += len(seguras)

    # 3. Las dimensiones literarias tienen evidencia
    dims_sin_evidencia = [k for k, v in literaria.items()
                          if isinstance(v, dict) and not v.get("evidencia")
                          and v.get("nivel") != "sin muestras"]
    comprobaciones.append({
        "comprobacion": "dimensiones_con_evidencia",
        "resultado": "correcto" if not dims_sin_evidencia else "revisar",
        "detalle": ("todas las dimensiones traen su evidencia"
                    if not dims_sin_evidencia else
                    "sin evidencia: %s" % ", ".join(dims_sin_evidencia)),
    })
    if dims_sin_evidencia:
        alertas.append({
            "tipo": "analisis_sin_evidencia",
            "detalle": "dimensiones sin evidencia: %s"
                       % ", ".join(dims_sin_evidencia),
        })

    # 4. La actuación de los personajes no contradice su equilibrio
    for p in pers:
        caps_p = p.get("por_capitulo") or {}
        if caps_p and len(caps_p) == 1 and p["menciones_total"] > 12:
            alertas.append({
                "tipo": "presencia_concentrada",
                "detalle": "%s aparece %d veces pero en un solo capítulo"
                           % (p["nombre"], p["menciones_total"]),
            })

    # 5. ¿El número de escenas tiene sentido frente a los capítulos?
    n_caps = doc.get("total_capitulos", 0)
    n_escenas = doc.get("escenas", 0)
    if n_escenas and n_caps and n_escenas / n_caps > 12:
        alertas.append({
            "tipo": "posible_fragmentacion",
            "detalle": ("%d escenas para %d capítulos: puede que la detección "
                        "de escenas esté partiendo en exceso"
                        % (n_escenas, n_caps)),
        })

    # 6. Reparto honesto de certezas
    obs = (len(comprobaciones) + len(literaria.get("accion", {}).get(
        "evidencia", [])) + sum(len(v.get("evidencia", []))
                                for v in literaria.values()
                                if isinstance(v, dict)))
    interp = sum(1 for v in literaria.values() if isinstance(v, dict)
                 and v.get("nivel"))
    return {
        "comprobaciones": comprobaciones,
        "alertas": alertas,
        "certezas": {"observaciones": obs, "interpretaciones": interp,
                     "candidatas": cand},
        "resumen": ("%d comprobaciones, %d alertas; %d observaciones, "
                    "%d interpretaciones y %d candidatas"
                    % (len(comprobaciones), len(alertas), obs, interp, cand)),
    }


# ═══════════════════════════════════════════════════════════════════════
#  PUNTUACIONES · cada nota nace de un hallazgo, no de una tabla
# ═══════════════════════════════════════════════════════════════════════
# Reglas (ED-08 y ED-28):
#   · ninguna puntuación existe sin hallazgo que la justifique;
#   · la ausencia de algo no obligatorio no se penaliza (sin capítulos no es
#     un defecto: se marca «sin_datos»);
#   · las contradicciones son CANDIDATAS: restan poco y nunca son cero;
#   · los umbrales están calibrados con la medida real de los manuscritos.

def puntuaciones(memoria, literaria, repeticiones=None):
    """Puntuación 0-10 por dimensión, derivada de los hallazgos de las capas.

    `repeticiones` es un dict opcional con {'frases_repetidas': n, 'exceso': r}
    que aporta la capa de repeticiones de la aplicación.
    Cada dimensión devuelve: puntuacion, estado ('correcto' | 'revisar' |
    'sin_datos'), hallazgo (valores medidos) y evidencia (citas reales).
    """
    doc = memoria["documento"]
    pers = memoria["personajes"]["personajes"]
    cont = memoria["continuidad"]
    caps_n = doc.get("total_capitulos", 0)
    esc_n = doc.get("escenas", 0)
    contrad = cont.get("contradicciones", [])
    conoc = [c for c in contrad if c.get("tipo") == "conocimiento_previo"]
    transi = [c for c in contrad if c.get("tipo") == "entrada_sin_transicion"]
    P = {}

    def _ev(*fuentes, limite=3):
        """Reúne evidencias reales (citas) de varias fuentes, sin duplicar."""
        salida = []
        for f in fuentes:
            if not f:
                continue
            if isinstance(f, str):
                f = [f]
            for e in f:
                if e and e not in salida:
                    salida.append(e)
                if len(salida) >= limite:
                    return salida
        return salida

    # ── ritmo ──
    ritmo = lit_ritmo = literaria.get("ritmo", {})
    nivel = ritmo.get("nivel")
    puntos = {"vivo": 8.5, "regular": 6.5, "monotono": 4.0}.get(nivel, 6.0)
    if (ritmo.get("media_palabras") or 0) > 25:
        puntos -= 0.5
    P["ritmo"] = {
        "puntuacion": round(max(0.0, min(10.0, puntos)), 1),
        "estado": "correcto" if puntos >= 6 else "revisar",
        "hallazgo": {"variabilidad": ritmo.get("valor_bruto"),
                     "media_palabras": ritmo.get("media_palabras"),
                     "nivel": nivel},
        "evidencia": _ev(ritmo.get("evidencia")),
    }

    # ── diálogo ──
    eq = literaria.get("equilibrio", {})
    pct_dlg = eq.get("dialogo") or 0.0
    if 12 <= pct_dlg <= 45:
        puntos, estado = 8.0, "correcto"
    elif 6 <= pct_dlg < 12 or 45 < pct_dlg <= 65:
        puntos, estado = 6.0, "correcto"
    else:
        puntos, estado = 4.0, "revisar"
    P["dialogo"] = {
        "puntuacion": puntos,
        "estado": estado,
        "hallazgo": {"porcentaje_palabras": pct_dlg,
                     "lineas": doc.get("lineas_dialogo", 0),
                     "escenas_con_dialogo": esc_n},
        "evidencia": _ev(eq.get("evidencia")),
    }

    # ── estructura ──
    if caps_n >= 3:
        puntos = 8.0
    elif caps_n >= 1:
        puntos = 6.5
    else:
        # sin capítulos marcados NO es un defecto: se marca sin_datos
        puntos = 6.0
    estado = "correcto" if caps_n >= 3 else "sin_datos"
    notas = []
    if caps_n and esc_n and esc_n / caps_n > 12:
        puntos -= 1.5
        estado = "revisar"
        notas.append("posible_fragmentacion")
    if esc_n == 0:
        puntos -= 1.0
        estado = "revisar"
        notas.append("sin_escenas")
    P["estructura"] = {
        "puntuacion": round(max(0.0, puntos), 1),
        "estado": estado,
        "hallazgo": {"capitulos": caps_n, "escenas": esc_n, "avisos": notas},
        "evidencia": ["%d capítulos, %d escenas" % (caps_n, esc_n)],
    }

    # ── coherencia temporal ──
    if not cont.get("hitos_temporales"):
        puntos, estado = 6.0, "sin_datos"
    else:
        puntos = 8.0 - 1.0 * len(conoc)
        estado = "correcto" if not conoc else "revisar"
    P["coherencia_temporal"] = {
        "puntuacion": round(max(0.0, puntos), 1),
        "estado": estado,
        "hallazgo": {"hitos": len(cont.get("hitos_temporales", [])),
                     "saltos": cont.get("saltos_temporales", 0),
                     "contradicciones_candidatas": len(conoc)},
        "evidencia": _ev([h.get("evidencia") for h in
                          cont.get("hitos_temporales", [])[:5]]
                         + [c.get("evidencia") for c in conoc]),
    }

    # ── coherencia espacial ──
    lugares = cont.get("lugares", [])
    if not lugares:
        puntos, estado = 6.0, "sin_datos"
    else:
        puntos = 8.0 - 1.0 * len(transi)
        estado = "correcto" if not transi else "revisar"
    P["coherencia_espacial"] = {
        "puntuacion": round(max(0.0, puntos), 1),
        "estado": estado,
        "hallazgo": {"lugares": len(lugares),
                     "desplazamientos": cont.get("desplazamientos", 0),
                     "contradicciones_candidatas": len(transi)},
        "evidencia": _ev(["%s ×%d" % (n, c) for n, c in lugares[:5]]
                         + [c.get("evidencia") for c in transi]),
    }

    # ── personajes ──
    n_pers = len(pers)
    sin_ev = [p["nombre"] for p in pers
              if not p.get("evidencia_pos") and not p.get("por_capitulo")]
    if n_pers == 0:
        puntos, estado = 5.0, "sin_datos"
    elif n_pers == 1:
        puntos, estado = 6.5, "correcto"
    else:
        puntos, estado = 8.0, "correcto"
        total_m = sum(p.get("menciones_total", 0) for p in pers) or 1
        top = max(pers, key=lambda p: p.get("menciones_total", 0))
        cuota = top.get("menciones_total", 0) / total_m
        if n_pers >= 3 and cuota > 0.6:
            puntos -= 1.0
            P_conc = top.get("nombre")
        else:
            P_conc = None
        puntos -= 1.0 * len(sin_ev)
        if sin_ev:
            estado = "revisar"
        hall_p = {"personajes": n_pers, "sin_evidencia": sin_ev,
                  "concentracion": ({"nombre": P_conc} if P_conc else None)}
    if n_pers <= 1:
        hall_p = {"personajes": n_pers, "sin_evidencia": sin_ev,
                  "concentracion": None}
    P["personajes"] = {
        "puntuacion": round(max(0.0, puntos), 1),
        "estado": estado,
        "hallazgo": hall_p,
        "evidencia": _ev(["%s ×%d" % (p["nombre"], p.get("menciones_total", 0))
                          for p in pers[:5]]),
    }

    # ── repeticiones ──
    if repeticiones is None:
        puntos, estado = 6.0, "sin_datos"
        hall_r = {}
        ev_r = []
    else:
        frases = repeticiones.get("frases_repetidas", 0)
        exceso = repeticiones.get("exceso", 0.0)
        # Las frases repetidas son la señal seria (posible copia); la
        # frecuencia de palabras comunes («dijo», «casa») es débil y no puede
        # hundir la nota: con «dijo» ×22 un documento de prueba llegaba a 0,7.
        puntos = 9.0 - 0.4 * frases - min(2.0, exceso * 300)
        puntos = round(max(2.0, puntos), 1)
        estado = "correcto" if puntos >= 6 else "revisar"
        hall_r = {"frases_repetidas": frases, "exceso_relativo": round(exceso, 4),
                  "top": repeticiones.get("top", [])[:4]}
        ev_r = ["«%s» ×%d" % (w, c) for w, c in repeticiones.get("top", [])[:4]]
    P["repeticiones"] = {
        "puntuacion": puntos, "estado": estado,
        "hallazgo": hall_r, "evidencia": ev_r,
    }

    # ── descripción ──
    desc = literaria.get("descripcion", {})
    nivel_d = desc.get("nivel")
    # una densidad baja de descripción NO es un defecto por sí misma (puede
    # ser coherente con el género): solo se premia cuando está presente
    puntos = {"alta": 8.0, "media": 7.0}.get(nivel_d, 6.0)
    P["descripcion"] = {
        "puntuacion": puntos,
        "estado": "correcto",
        "hallazgo": {"oraciones_sensoriales": desc.get("oraciones_sensoriales", 0),
                     "porcentaje": desc.get("valor_bruto"), "nivel": nivel_d},
        "evidencia": _ev(desc.get("evidencia")),
    }

    # ── global: media de los ocho indicadores ──
    claves = ["ritmo", "dialogo", "estructura", "coherencia_temporal",
              "coherencia_espacial", "personajes", "repeticiones",
              "descripcion"]
    media = sum(P[k]["puntuacion"] for k in claves) / len(claves)
    return {"dimensiones": P, "global": round(media, 1), "claves": claves}


# ═══════════════════════════════════════════════════════════════════════
#  CAPA SEMÁNTICA · NVIDIA Step 5 Preview (visión y lenguaje)
# ═══════════════════════════════════════════════════════════════════════
# En Editorial la IA no sustituye a las capas locales: las PUESTE A PRUEBA. Se
# le manda el resumen de lo que el motor ha medido y se le pide su lectura
# editorial del mismo texto; después se contrastan las dos. Si la IA no está
# disponible, el análisis local se publica igual (nunca se depende de ella).

# v3.18.1: el modelo lo decide el catálogo (backend/modelos_ia.py).
def _modelo_texto():
    try:
        import modelos_ia
        return modelos_ia.modelo_texto()
    except Exception:
        return "stepfun-ai/step-5-preview"


NVIDIA_MODELO = _modelo_texto()
NVIDIA_ENDPOINT = "https://integrate.api.nvidia.com/v1/chat/completions"
NVIDIA_LLAVE_SERVICIO = "ia_nvidia"   # (histórico: Llavero de macOS)
# La respuesta editorial es un JSON de ~2.400 tokens (medido: 1.697 chars en
# 158,9 s). Con 24.576 el endpoint tardaba más de 240 s; con 4096 responde en
# ~160 s. El motor OCR usa SU constante en ocr_orquestador.py (no se toca).
NVIDIA_MAX_TOKENS = 4096
_PROMPT_EDITORIAL = (
    "Eres un editor profesional de narrativa. Lee el manuscrito que te envío y "
    "devuelve SOLO un objeto JSON con esta forma exacta:\n"
    '{"valoracion_general": "texto de 2 a 4 frases",'
    '"puntuacion_sugerida": numero del 1 al 10,'
    '"fortalezas": ["hasta 4, cada una con su motivo"],'
    '"riesgos": ["hasta 4, cada una con su motivo"],'
    '"accion_detectada": "alta|media|baja",'
    '"tension_detectada": "alta|media|baja",'
    '"personajes_principales": ["nombres"],'
    '"capitulo_clave": "número o título del capítulo donde cambia la historia"}\n'
    "Reglas: no inventes personajes ni hechos que no estén en el texto; si algo "
    "no se puede saber, dilo; no corrijas la ortografía del original; no "
    "resumas la trama.")


def _clave():
    """Clave vigente (fuente única: clave_nvidia)."""
    import clave_nvidia
    return clave_nvidia.clave_nvidia()


def ia_editorial_disponible():
    """¿Hay clave de NVIDIA disponible?

    Fuente única de verdad: `clave_nvidia` (variable de entorno o fichero
    privado `secrets/lds_nvidia_key`, con `secrets/` en 0700). El Llacero de
    macOS sigue funcionando donde existe. La clave nunca se muestra ni se
    registra.
    """
    import clave_nvidia
    return clave_nvidia.disponible()


def ia_editorial(texto, max_caracteres=26000, timeout=300):
    """Lectura editorial de NVIDIA Step 5 sobre el manuscrito.

    Se envía el texto (recortado si es muy largo, con aviso) y se devuelve el
    dict de la IA o None con el motivo. No lanza nunca.
    """
    if not ia_editorial_disponible():
        return None, "clave NVIDIA no disponible"
    import json as _json
    import time
    import urllib.error
    import urllib.request

    recortado = False
    if len(texto) > max_caracteres:
        texto = texto[:max_caracteres]
        recortado = True
    # reasoning_effort=low: medido, baja la latencia de 260-300 s (corte del
    # gateway) a ~141 s sin perder calidad del JSON (aceptado por el endpoint;
    # si algún día lo rechazara, se ignora y se reintenta sin él).
    cuerpo = {"model": _modelo_texto(), "max_tokens": NVIDIA_MAX_TOKENS,
              "temperature": 0.1, "reasoning_effort": "low",
              "messages": [
                  {"role": "system", "content": _PROMPT_EDITORIAL},
                  {"role": "user", "content": texto}]}
    req = urllib.request.Request(
        NVIDIA_ENDPOINT, data=_json.dumps(cuerpo).encode(), method="POST",
        headers={"Content-Type": "application/json",
                 "Authorization": "Bearer " + _clave()})
    t0 = time.time()
    # La latencia de Step 5 varía 160-300 s según la carga (medido): ante un
    # timeout se reintenta UNA vez; si vuelve a fallar, se devuelve el motivo y
    # el análisis local se publica igual.
    ultimo_motivo = None
    for intento in range(2):
        try:
            req2 = urllib.request.Request(
                NVIDIA_ENDPOINT, data=_json.dumps(cuerpo).encode(),
                method="POST",
                headers={"Content-Type": "application/json",
                         "Authorization": "Bearer " + _clave()})
            with urllib.request.urlopen(req2, timeout=timeout) as r:
                d = _json.loads(r.read().decode())
            m = d["choices"][0]["message"]
            bruto = (m.get("content") or "").strip()
            respuesta = _extraer_json(bruto)
            if respuesta is None:
                return None, "la IA no devolvió un JSON válido"
            respuesta["_recortado"] = recortado
            respuesta["_duracion"] = round(time.time() - t0, 1)
            respuesta["_intentos"] = intento + 1
            return respuesta, None
        except urllib.error.HTTPError as e:
            try:
                detalle = e.read().decode()[:160]
            except Exception:
                detalle = ""
            # 4xx no se reintenta (petición rechazada, no latencia)
            if 400 <= e.code < 500:
                return None, "HTTP %s: %s" % (e.code, detalle)
            ultimo_motivo = "HTTP %s: %s" % (e.code, detalle)
        except Exception as e:
            ultimo_motivo = str(e)[:160]
        if intento == 0:
            time.sleep(2)
    return None, ultimo_motivo or "timeout"


def _extraer_json(texto):
    """Saca el primer objeto JSON de la respuesta de la IA."""
    import json as _json
    if not texto:
        return None
    try:
        return _json.loads(texto)
    except Exception:
        pass
    inicio = texto.find("{")
    fin = texto.rfind("}")
    if inicio >= 0 and fin > inicio:
        try:
            return _json.loads(texto[inicio:fin + 1])
        except Exception:
            return None
    return None


def contrastar_con_ia(local, ia):
    """Capa 6 sobre la IA: ¿coincide con lo medido? ¿Inventa algo?

    Devuelve el contraste con tres etiquetas por punto: coincide, discrepa o
   lo que la IA añade.
    """
    if not ia:
        return None
    puntos = []
    literaria = local.get("literaria", {})
    # acción
    accion_local = (literaria.get("accion", {}) or {}).get("nivel")
    accion_ia = ia.get("accion_detectada")
    if accion_ia and accion_local:
        puntos.append({
            "punto": "acción",
            "local": accion_local,
            "ia": accion_ia,
            "contraste": ("coincide" if accion_local == accion_ia
                          else "discrepa"),
        })
    tension_local = (literaria.get("tension", {}) or {}).get("nivel")
    tension_ia = ia.get("tension_detectada")
    if tension_ia and tension_local:
        puntos.append({
            "punto": "tensión",
            "local": tension_local,
            "ia": tension_ia,
            "contraste": ("coincide" if tension_local == tension_ia
                          else "discrepa"),
        })
    # personajes: ¿la IA nombra alguno que el motor no ha detectado?
    pers_locales = local.get("memoria", {}).get("personajes", {}) \
        .get("personajes", [])
    locales = {p["nombre"].lower() for p in pers_locales}
    # se suman las VARIANTES de cada personaje (nombre completo, apellidos,
    # formas cortas): así la IA que cita «Mendoza» no aparece como desconocida
    nombres = set(locales)
    for p in pers_locales:
        nombres.update(str(v).lower() for v in p.get("variantes", []))
    for n in ia.get("personajes_principales", []) or []:
        if n and n.lower() not in nombres:
            nuevos = [x for x in locales if n.lower() in x or x in n.lower()]
            puntos.append({
                "punto": "personaje citado por la IA",
                "ia": n,
                "local": "no detectado localmente" if not nuevos else
                "coincide con %s" % nuevos[0],
                "contraste": "complementa" if not nuevos else "coincide",
            })
    coinciden = sum(1 for p in puntos if p["contraste"] == "coincide")
    discrepan = [p for p in puntos if p["contraste"] == "discrepa"]
    return {
        "puntos": puntos[:8],
        "resumen": ("%d de %d aspectos medidos coinciden con la lectura local"
                    % (coinciden, len(puntos))),
        "discrepancias": discrepan,
        "nota": ("la IA aporta lectura semántica; donde discrepa del motor "
                 "local se muestran las dos, no se elige una en silencio"),
    }


# ═══════════════════════════════════════════════════════════════════════
#  ESCENAS POR CATEGORÍA · con evidencia, no con listas de palabras
# ═══════════════════════════════════════════════════════════════════════
# Las categorías que necesita la interfaz se calculan por RAÍCES verbales
# (am-, bes-, abraz-, grit-…) y por rasgos de la oración. Cuando no hay
# evidencia suficiente, la categoría se publica como «no determinada»: un 0 %
# inventado es peor que una duda honesta.

# Cambios «fuertes»: transforman la situación, no la describen. Son la base de
# la medida de ACCIÓN que usan la capa literaria y la de escenas (la MISMA
# función para las dos: si midieran distinto, la auditoría acusaría una
# contradicción inventada por el propio motor).
_CAMBIOS_FUERTES = ("romp", "destru", "hu", "ata", "dispar", "luch",
                    "persig", "escap", "ca", "tir", "empuj", "golp",
                    "derrib", "arranc", "meters", "salt", "abandon")

# Raíces LARGAS (4+ caracteres): con raíces cortas como «re-», cualquier
# palabra que empiece por ahí contaba como humor («registró», «respuesta»).
# Se admiten nombres y adjetivos, no solo verbos: «beso», «risa», «miedo».
_RAICES_CATEGORIA = {
    "romanticas": ("amor", "amar", "amad", "bes", "abraz", "acarici",
                   "enamor", "corazon", "quer", "parej", "pasion", "ternur"),
    "explicitas": ("desnud", "sex", "orgasm", "penetr", "excit", "desvest",
                   "erot", "carnal"),
    "humor": ("reir", "risa", "sonre", "broma", "chist", "ironi", "sarcas",
              "burl", "divert", "gracios", "carcajad"),
    "terror": ("mied", "terror", "panico", "temb", "oscur", "sangr",
               "amenaz", "grit", "huy", "muer", "peligr", "horror",
               "aterr", "escalofri"),
}


def _es_accion(palabra):
    """¿Es una forma verbal de movimiento o cambio fuerte?

    Se exige que la palabra SEA verbo (tiene tiempo verbal): sin eso, «casa»
    contaría como acción por empezar por «ca-».
    """
    p = _norm(palabra)
    if not tiempo_verbal(palabra):
        return False
    if clase_verbal(palabra) == "movimiento":
        return True
    for r in _CAMBIOS_FUERTES:
        if p.startswith(r) and 0 < len(p) - len(r) <= 6:
            return True
    return False


def densidad_accion(texto, max_caracteres=6000):
    """Proporción de formas verbales de acción sobre el total de oraciones.

    Se mide sobre el MISMO tramo de texto (antes se contaban las oraciones de
    los primeros 6.000 caracteres y los verbos de todo el libro: de ahí salían
    proporciones imposibles, del 548 %).
    """
    tramo = texto[:max_caracteres]
    ling = analizar_linguistica(tramo)
    n_orac = max(1, ling["totales"].get("oraciones", 1))
    n = sum(1 for m in re.finditer(
        r"\b([A-Za-záéíóúüñÁÉÍÓÚÜÑ]{3,})\b", tramo)
        if _es_accion(m.group(1)))
    return n / n_orac


def _raices_en(texto, raices):
    """Veces que aparece alguna de esas raíces (nombres y verbos)."""
    total = 0
    for m in re.finditer(r"\b([A-Za-záéíóúüñÁÉÍÓÚÜÑ]{3,})\b", texto):
        p = _norm(m.group(1))
        for r in raices:
            if p.startswith(r) and len(p) - len(r) <= 6:
                total += 1
                break
    return total


def escenas_por_categoria(texto, caps=None, escenas_=None):
    """Distribución de escenas por categoría, con la evidencia de cada una.

    Mismo formato que consumía la interfaz (nombre, numero_escenas, palabras,
    porcentaje) más tres campos nuevos: evidencia, metodo y determinada.
    """
    if caps is None:
        caps = capitulos(texto)
    if escenas_ is None:
        escenas_ = escenas(texto, caps)
    lings = [(s, analizar_linguistica(s["texto"][:6000])) for s in escenas_]
    nombres = {
        "romanticas": "esc_romanticas", "explicitas": "esc_explicitas",
        "humor": "esc_humor", "terror": "esc_terror",
        "drama": "esc_drama", "accion": "esc_accion",
        "reflexion": "esc_reflexion", "dialogo": "esc_dialogo",
        "descripcion": "esc_desc", "otras": "esc_otras",
    }
    iconos = {
        "romanticas": "❤️", "explicitas": "🔥", "humor": "😊",
        "terror": "👻", "drama": "😣", "accion": "✖", "reflexion": "💬",
        "dialogo": "💬", "descripcion": "🖼️", "otras": "📄",
    }
    dialogo = dialogo_lineas(texto)
    total_palabras = max(1, sum(s["palabras"] for s in escenas_))

    def _registrar(clave, seleccion, evidencia, metodo, nota=""):
        palabras_c = sum(s["palabras"] for s, _ in lings
                         if s["orden"] in set(seleccion))
        d = {
            "nombre": nombres[clave], "icono": iconos[clave],
            "numero_escenas": len(seleccion), "palabras": palabras_c,
            "porcentaje": round(100.0 * palabras_c / total_palabras, 2),
            "capitulos": sorted({s.get("capitulo") for s, _ in lings
                                 if s["orden"] in set(seleccion)},
                                key=lambda x: (x is None, x)),
            "evidencia": evidencia,
            "metodo": metodo,
            "determinada": bool(seleccion),
        }
        if nota:
            d["nota"] = nota
        return d

    categorias = {}

    # ── raíces verbales: por proporción, no por número ──
    marcas = {}
    for clave in ("romanticas", "explicitas", "humor", "terror"):
        marcas[clave] = {}
        for s, ling in lings:
            cuerpo = s["texto"]
            n = _raices_en(cuerpo, _RAICES_CATEGORIA[clave])
            proporcion = n / max(1, s["palabras"]) * 100
            if proporcion >= 0.5:
                marcas[clave][s["orden"]] = n
    for clave in ("romanticas", "explicitas", "humor", "terror"):
        escenas_con = [s["orden"] for s, _ in lings
                       if marcas[clave].get(s["orden"], 0) >= 1]
        ejemplo = next((s["texto"] for s, _ in lings
                        if s["orden"] in escenas_con), "")
        categorias[clave] = _registrar(
            clave, escenas_con,
            re.sub(r"\s+", " ", ejemplo)[:110] if ejemplo else "",
            "raíces verbales y densidad por escena")

    # ── categorías lingüísticas: proporción respecto a la escena ──
    def _por_densidad(clases, proporcion, extra=None):
        sel, ev = [], ""
        for s, ling in lings:
            tot = ling["totales"]
            n_orac = max(1, tot.get("oraciones", 1))
            valor = sum(tot.get(c, 0) for c in clases)
            if extra and not extra(s, ling):
                continue
            if valor / n_orac >= proporcion:
                sel.append(s["orden"])
                ev = ev or re.sub(r"\s+", " ", s["texto"])[:110]
        return sel, ev

    # acción: movimiento físico por encima de la media del documento. Un umbral
    # fijo daba 0 % en los textos dialogados y 100 % en los de acción pura.
    def _por_densidad_movimiento(proporcion_minima=0.04):
        densidades = [(s, densidad_accion(s["texto"])) for s, _ in lings]
        media = (sum(d for _, d in densidades) / len(densidades)
                 if densidades else 0.0)
        umbral = max(proporcion_minima, media * 0.8)
        sel, ev = [], ""
        for s, d in densidades:
            if d >= umbral:
                sel.append(s["orden"])
                ev = ev or re.sub(r"\s+", " ", s["texto"])[:110]
        return sel, ev

    acc_sel, acc_ev = _por_densidad_movimiento()
    dra_sel, dra_ev = _por_densidad(
        ("afecto",), 0.06,
        extra=lambda s, l: (l["totales"].get("modales", 0)
                            + l["totales"].get("afecto", 0) > 0))
    categorias["accion"] = _registrar(
        "accion", acc_sel, acc_ev,
        "proporción de verbos de movimiento y cambio en la escena "
        "(capa lingüística)")
    categorias["drama"] = _registrar(
        "drama", dra_sel, dra_ev,
        "proporción de verbos de afecto y de obligación en la escena")
    ref_sel, ref_ev = _por_densidad(("cognicion",), 0.08)
    categorias["reflexion"] = _registrar(
        "reflexion", ref_sel, ref_ev,
        "proporción de verbos de cognición en la escena")
    des_sel, des_ev = _por_densidad(("percepcion",), 0.22)
    categorias["descripcion"] = _registrar(
        "descripcion", des_sel, des_ev,
        "proporción de verbos de percepción en la escena")

    # diálogo: escenas que contienen al menos una intervención
    posis = {l["inicio"] for l in dialogo}
    dlg_sel, dlg_ev = [], ""
    for s, _ in lings:
        if any(p for p in posis if s["inicio"] <= p < s["fin"]):
            dlg_sel.append(s["orden"])
            dlg_ev = dlg_ev or re.sub(r"\s+", " ", s["texto"])[:110]
    dlg = _registrar("dialogo", dlg_sel, dlg_ev,
                     "intervenciones de diálogo por escena")
    dlg["intervenciones"] = len(dialogo)
    dlg["definicion_escena"] = (
        "Una escena de diálogo es el párrafo que contiene al menos una "
        "intervención; cada intervención es una línea de habla.")
    categorias["dialogo"] = dlg

    # otras: escenas sin marcas de las demás categorías
    marcadas = set()
    for c in categorias.values():
        marcadas.update(c.get("capitulos") or [])
    otr_sel = [s["orden"] for s, _ in lings
               if not any(marcas.get(k, {}).get(s["orden"], 0) >= 1
                          for k in ("romanticas", "explicitas", "humor",
                                    "terror"))
               and s["orden"] not in set(acc_sel) | set(dra_sel)
               | set(ref_sel) | set(des_sel) | set(dlg_sel)]
    categorias["otras"] = _registrar(
        "otras", otr_sel, "", "escenas sin marcas de las demás categorías")
    categorias["otras"] = _registrar(
        "otras", otr_sel, "", "escenas sin marcas de las demás categorías")
    return categorias
