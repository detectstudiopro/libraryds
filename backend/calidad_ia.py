# -*- coding: utf-8 -*-
"""Capa de calidad «No AI Slop» para los informes de la pestaña Análisis IA.

Adapta los principios del proyecto No AI Slop (petergyang/no-ai-slop) a la
arquitectura de LibraryDS, **sin crear otro motor ni duplicar nada**:

  · Es una segunda capa LOCAL: revisa el informe que ya generó el motor
    (heurística de autoría + segunda opinión LLM) antes de presentarlo.
  · No llama a ningún proveedor IA: coste cero y degradación segura (si
    falla, el informe original se presenta tal cual).
  · No usa listas rígidas de palabras prohibidas: cada patrón se evalúa
    en su contexto y solo se corta cuando la frase no aporta contenido
    (prueba de portabilidad: si la frase valdría para cualquier otro
    documento, es relleno).
  · Cambios mínimos: conserva la voz, los matices y toda conclusión
    válida; no reescribe por reescribir.
  · Si una conclusión no está fundamentada en el documento, la MATIZA o
    la señala como limitación: nunca la convierte en afirmación más
    contundente y nunca inventa datos, citas ni evidencias.
  - Respeta el idioma del informe (es / ca / en).

Uso:

    import calidad_ia
    informe, calidad = calidad_ia.revisar_informe(resultado, documento, "es")
"""

import re

# ── Conceptos por idioma ────────────────────────────────────────────────────
# «relleno»: muletillas de apertura y cierres de resumen que no aportan nada.
# Solo se cortan cuando el resto de la frase tampoco es concreto (números,
# nombres propios, fragmentos citados): si lo es, se conserva la frase entera.
RELLENO = {
    "es": ("cabe destacar que", "cabe señalar que", "es importante señalar que",
           "es importante mencionar que", "en definitiva", "en resumen",
           "como se ha mencionado", "como se mencionó", "tal y como se ha dicho",
           "conviene recordar que", "no cabe duda de que",
           "a continuación se presenta", "en el presente análisis",
           "a lo largo de este análisis"),
    "ca": ("cal destacar que", "cal assenyalar que", "és important assenyalar que",
           "és important mencionar que", "en definitiva", "en resum",
           "com s'ha mencionat", "com es va mencionar", "cal recordar que",
           "no hi ha cap dubte que", "a continuació es presenta",
           "al llarg d'aquest anàlisi"),
    "en": ("it's important to note that", "it's worth noting that",
           "it is important to note that", "it is worth noting that",
           "it should be noted that", "in conclusion", "in summary",
           "as mentioned earlier", "as previously noted",
           "throughout this analysis", "in this analysis"),
}

# «grandilocuencia»: importancia hinchada sin hecho concreto.
GRANDILOCUENCIA = {
    "es": ("desempeña un papel fundamental", "desempeñan un papel fundamental",
           "constituye un testimonio", "marca un momento pivotal",
           "juega un papel vital", "desempeña un rol crucial",
           "de vital importancia", "sumamente relevante",
           "resulta paradigmático", "sin precedentes", "revolucionario",
           "un antes y un después"),
    "ca": ("desempenya un paper fonamental", "desempenyen un paper fonamental",
           "constitueix un testimoni", "marca un moment pivotal",
           "juga un paper vital", "de vital importància", "sumament rellevant",
           "sense precedents", "revolucionari"),
    "en": ("plays a vital role", "plays a fundamental role",
           "stands as a testament", "marks a pivotal moment",
           "of vital importance", "highly relevant",
           "unprecedented", "revolutionary", "a game changer"),
}

# «metadiscurso»: frases que le dicen al lector qué pensar o qué mirar.
METADISCURSO = {
    "es": ("como se puede ver", "como se puede observar", "esto demuestra que",
           "esto revela que", "lo que revela", "es decir que", "dicho de otro modo",
           "en otras palabras", "la clave está en", "el punto clave es",
           "esto subraya la importancia", "lo que destaca es"),
    "ca": ("com es pot veure", "com es pot observar", "això demostra que",
           "això revela que", "el que revela", "és a dir que",
           "dit d'una altra manera", "en altres paraules", "la clau està en",
           "el punt clau és"),
    "en": ("as you can see", "this demonstrates that", "this reveals that",
           "which reveals", "in other words", "the key point is",
           "this underscores the importance", "which highlights"),
}

# «revelación por dos puntos»: montaje de falsa profundidad.
REVELACION = {
    "es": ("aquí está lo que la mayoría omite", "lo que la mayoría pasa por alto",
           "el detalle que marca la diferencia", "la parte que pocos ven",
           "esto es lo que nadie te cuenta"),
    "ca": ("aquí està el que la majoria omet", "el detalle que marca la diferència",
           "la part que pocs veuen", "això és el que ningú et conta"),
    "en": ("here is what most people miss", "the part everyone misses",
           "the detail that makes the difference", "what nobody tells you"),
}

# «atribución difusa»: fuentes sin nombre.
ATRIBUCION = {
    "es": ("los expertos coinciden", "los expertos consideran",
           "estudios demuestran", "la literatura especializada sugiere",
           "se considera ampliamente", "es ampliamente reconocido",
           "muchos autores afirman"),
    "ca": ("els experts coincideixen", "els experts consideren",
           "estudis demostren", "la literatura especialitzada suggereix",
           "es considera àmpliament", "és àmpliament reconegut"),
    "en": ("experts agree", "experts believe", "studies show",
           "the literature suggests", "it is widely recognized",
           "many authors claim"),
}

# «análisis superficial»: cláusulas colgantes en gerundio que fingen explicar
# el significado («…, mostrando el compromiso del equipo»). Se cortan cuando no
# añaden un dato concreto.
SUPERFICIAL = {
    "es": ("mostrando", "subrayando", "reflejando", "poniendo de relieve",
           "lo que pone de manifiesto", "evidenciando"),
    "ca": ("mostrant", "subratllant", "reflectint", "posant de relleu",
           "evidenciant"),
    "en": ("showcasing", "underscoring", "reflecting", "highlighting",
           "demonstrating", "which shows that", "which underscores"),
}

# Intensificadores vacíos (se cortan solos o con el patrón que acompañan).
INTENSIFICADORES = {
    "es": ("realmente", "literalmente", "simplemente", "verdaderamente",
           "básicamente", "fundamentalmente", "en cierta medida"),
    "ca": ("realment", "literalment", "simplement", "veritablement",
           "bàsicament", "fonamentalment"),
    "en": ("really", "literally", "simply", "truly", "basically",
           "fundamentally", "essentially"),
}

# Comparaciones binarias «no es X, es Y».
BINARIA = {
    "es": ("no se trata de", "no es", "no son"),
    "ca": ("no es tracta de", "no és", "no són"),
    "en": ("it is not about", "it is not", "these are not"),
}

# Tope de seguridad: nunca tocar frases más largas que esto (textos de
# informe son cortos; una frase enorme sugiere que algo fue mal).
_MAX_FRASE = 600


def _frases(texto):
    """Divide un texto en frases (punto, ; y saltos). Devuelve lista."""
    partes = re.split(r"(?<=[.;])\s+|\n+", str(texto or ""))
    return [p.strip() for p in partes if p and p.strip()]


def _palabras_clave(frase):
    """Palabras con contenido (sin stopwords) de una frase, normalizadas."""
    stop = {"de", "la", "el", "y", "en", "los", "las", "un", "una", "que",
            "the", "and", "of", "to", "in", "is", "it", "a", "for", "on",
            "i", "la", "el", "és", "la", "que", "i", "de"}
    return {p for p in re.findall(r"[\wáéíóúüñàèéëïòóúç']+", frase.lower())
            if len(p) > 3 and p not in stop}


def _concreto(frase):
    """¿La frase contiene contenido concreto (números, nombres, longitudes)?"""
    if re.search(r"\d", frase):
        return True
    if len(frase) > 90:                     # frase larga con sustancia
        return True
    return False


def _documento_apoya(frase, palabras_doc):
    """¿Las palabras clave de la frase están en el documento? (fundamentación)"""
    claves = _palabras_clave(frase)
    if not claves:
        return True                          # nada que fundamentar
    apoyo = sum(1 for p in claves if p in palabras_doc)
    return apoyo >= max(1, len(claves) - 1)  # casi todas presentes


def _contiene_patron(frase, patrones):
    low = frase.lower()
    return any(p in low for p in patrones)


def _limpiar_espacios(t):
    return re.sub(r"\s{2,}", " ", t).strip()


def _arreglar_comas(t):
    """Quita comas/colones huérfanos que deja un corte: «, .» → «.»"""
    t = re.sub(r"\s*,\s*([.;:])", r"\1", t)
    t = re.sub(r"^\s*[,;:]\s*", "", t)
    return _limpiar_espacios(t)


def _limpiar_bordes(t, conservar_coma=True):
    """Quita conjunciones y signos huérfanos tras un corte («… pivotal y .»).

    `conservar_coma=False` (perfil literario, v3.18.0) mantiene el fragmento
    anterior a la coma: en prosa literaria «L'escena funciona, tot i que…» es
    información válida, no un fragmento mínimo que sobre tras un corte.
    """
    t = _limpiar_espacios(t)
    t = re.sub(r"[\s,;:]+\b(?:y|e|i|and|but|però|pero)\s*([.;:]|$)", r"\1", t)
    t = re.sub(r"[\s,;:]+([.;:])", r"\1", t)
    t = re.sub(r"^\s*(?:y|e|i|and)\b\s*", "", t)
    t = re.sub(r"^\s*[,;:]\s*", "", t)
    if conservar_coma:
        # fragmento mínimo antes de una coma («Esta obra , con frases…»): si no
        # tiene cifra ni sustancia, sobra.
        m = re.match(r"^([^,;:]{1,45}),\s*(.*)$", t)
        if m and not re.search(r"\d", m.group(1)) and \
                len(_palabras_clave(m.group(1))) <= 2:
            t = m.group(2)
    return _limpiar_espacios(t)


def _cortar_patron(frase, patron):
    """Corta el patrón y lo que le sigue hasta el primer signo: la muletilla
    de apertura se lleva la cláusula completa SOLO si no queda nada concreto."""
    low = frase.lower()
    i = low.find(patron)
    if i < 0:
        return frase, False
    resto = frase[i + len(patron):].strip(" ,;:")
    if not resto or not _concreto(frase[:i] + " " + resto):
        # la frase ENTERA es la muletilla envuelta en algo genérico: se corta
        if i == 0 and not _concreto(resto):
            return "", True                  # frase entera era relleno
    # corte mínimo: quitar solo la muletilla, conservar el resto
    nueva = _limpiar_bordes(frase[:i] + " " + resto)
    if nueva and nueva != frase and _sustancial(nueva):
        return nueva, True
    if not nueva.strip() and not _sustancial(frase):
        return "", True              # la frase entera era relleno
    return frase, False


def _sustancial(t):
    """¿El texto conserva sustancia tras el corte? (cifras o >=5 palabras clave)"""
    if re.search(r"\d", t):
        return True
    return len(_palabras_clave(t)) >= 5


def _revisar_frase(frase, idioma, palabras_doc, donde, hallazgos):
    """Revisa UNA frase. Devuelve (frase_mejorada, n_cambios)."""
    original = frase
    cambios = 0
    if len(frase) > _MAX_FRASE:
        return frase, 0

    # 1) relleno de apertura/cierre (corte mínimo, conserva lo concreto)
    for patron in RELLENO.get(idioma, ()):
        if _contiene_patron(frase, (patron,)):
            frase, cortado = _cortar_patron(frase, patron)
            if cortado:
                cambios += 1
                hallazgos.append({"codigo": "relleno", "donde": donde,
                                  "antes": original[:90], "despues": frase[:90]})
            break

    # 2) importancia hinchada → se corta la cláusua, no se inventa sustituto
    for patron in GRANDILOCUENCIA.get(idioma, ()):
        if _contiene_patron(frase, (patron,)):
            low = frase.lower()
            i = low.find(patron)
            # corta desde el patrón hasta el final de la cláusula
            m = re.search(re.escape(patron) + r"[^.;:,]*",
                          frase[i:], re.I)
            if m:
                trozo = m.group(0)
                resto = _limpiar_bordes(frase[:i] + " " + frase[i + len(trozo):])
                if (resto and resto != frase and _sustancial(resto)):
                    frase = resto
                    cambios += 1
                    hallazgos.append({"codigo": "grandilocuencia", "donde": donde,
                                      "antes": original[:90],
                                      "despues": frase[:90]})
                if _contiene_patron(frase, GRANDILOCUENCIA.get(idioma, ())):
                    continue          # puede haber más de una en la misma frase
            break

    # 3) metadiscurso interpretativo → corte mínimo
    for patron in METADISCURSO.get(idioma, ()):
        if _contiene_patron(frase, (patron,)):
            low = frase.lower()
            i = low.find(patron)
            resto = _limpiar_bordes(frase[:i] + " " + frase[i + len(patron):])
            if resto and resto != frase and _sustancial(resto):
                frase = resto
                cambios += 1
                hallazgos.append({"codigo": "metadiscurso", "donde": donde,
                                  "antes": original[:90], "despues": frase[:90]})
            break

    # 4) montaje de revelación → se corta el montaje, la afirmación se mantiene
    for patron in REVELACION.get(idioma, ()):
        if _contiene_patron(frase, (patron,)):
            low = frase.lower()
            i = low.find(patron)
            resto = _limpiar_bordes(frase[:i] + " " + frase[i + len(patron):])
            if resto and resto != frase and _sustancial(resto):
                frase = resto
                cambios += 1
                hallazgos.append({"codigo": "revelacion", "donde": donde,
                                  "antes": original[:90], "despues": frase[:90]})
            break

    # 5) atribución difusa → se señala la limitación, NUNCA se inventa fuente
    if _contiene_patron(frase, ATRIBUCION.get(idioma, ())):
        claves = _palabras_clave(frase)
        apoyadas = [p for p in claves if p in palabras_doc]
        if len(apoyadas) < max(1, len(claves) // 2):
            # la atribución no se puede comprobar en el documento: se matiza
            if idioma == "es":
                cola = " (atribución no verificable en el documento)"
            elif idioma == "ca":
                cola = " (atribució no verificable al document)"
            else:
                cola = " (attribution not verifiable in the document)"
            frase = _limpiar_espacios(frase + cola)
            cambios += 1
            hallazgos.append({"codigo": "atribucion", "donde": donde,
                              "antes": original[:90], "despues": frase[:110]})

    # 6) afirmación con cifras CITADAS (% o año) que el documento no respalda
    #    → matizar. Las mediciones del propio análisis (rangos, medias) NO se
    #    tocan: son el resultado de medir el documento, no claims externas.
    if _concreto(frase) and not _documento_apoya(frase, palabras_doc):
        citas = re.findall(r"\d+(?:[.,]\d+)?\s?%|\b(?:19|20)\d{2}\b", frase)
        if citas and not any(
                n.split()[0] in " ".join(sorted(palabras_doc)) for n in citas):
            if idioma == "es":
                cola = " (cifra no localizada en el documento; revísala)"
            elif idioma == "ca":
                cola = " (xifra no localitzada al document; revisa-la)"
            else:
                cola = " (figure not found in the document; check it)"
            frase = _limpiar_espacios(frase + cola)
            cambios += 1
            hallazgos.append({"codigo": "no_fundamentada", "donde": donde,
                              "antes": original[:90], "despues": frase[:110]})

    # 7) comparación binaria «no es X, es Y» → dejar la Y
    for patron in BINARIA.get(idioma, ()):
        low = frase.lower()
        i = low.find(patron)
        if i == 0:
            m = re.search(r"[,;]?\s*(?:sino|sinó|but)\s+", frase, re.I)
            if m:
                resto = _limpiar_bordes(frase[m.end():])
                if resto and resto != frase:
                    frase = resto[0].upper() + resto[1:]
                    cambios += 1
                    hallazgos.append({"codigo": "binaria", "donde": donde,
                                      "antes": original[:90],
                                      "despues": frase[:90]})
            break

    # 7b) cláusula superficial en gerundio: se corta si no aporta datos
    for patron in SUPERFICIAL.get(idioma, ()):
        low = frase.lower()
        i = low.find(patron)
        if i >= 0:
            m = re.search(re.escape(patron) + r"[^.;:,]*", frase[i:], re.I)
            if m:
                resto = _limpiar_bordes(frase[:i] + " " + frase[i + len(m.group(0)):])
                if resto and resto != frase and not re.search(r"\d", m.group(0)):
                    frase = resto
                    cambios += 1
                    hallazgos.append({"codigo": "superficial", "donde": donde,
                                      "antes": original[:90], "despues": frase[:90]})
            break

    # 8) intensificadores vacíos al principio de frase
    for pat in INTENSIFICADORES.get(idioma, ()):
        if frase.lower().startswith(pat + " "):
            resto = _arreglar_comas(frase[len(pat):].strip())
            if resto and _concreto(resto):
                frase = resto
                cambios += 1
                hallazgos.append({"codigo": "intensificador", "donde": donde,
                                  "antes": original[:90], "despues": frase[:90]})
            break

    # 9) repetición literal dentro del mismo campo: la quita el llamador
    return frase, cambios


def _revisar_texto(texto, idioma, palabras_doc, donde, hallazgos):
    """Revisa un texto (campo del informe). Devuelve (texto, n_cambios).

    Regla de seguridad: un campo NUNCA queda vacío. Si todo el texto era
    relleno, se conserva el original (con el hallazgo registrado) en vez de
    presentar un campo en blanco.
    """
    if not texto or not isinstance(texto, str):
        return texto, 0
    frases = _frases(texto)
    vistas = set()
    salida = []
    cambios = 0
    mios = []                     # hallazgos de ESTE campo (solo si mejora)
    for f in frases:
        norm = re.sub(r"\W+", "", f.lower())
        if norm and norm in vistas:            # repetición literal: se corta
            cambios += 1
            mios.append({"codigo": "repeticion", "donde": donde,
                         "antes": f[:90], "despues": ""})
            continue
        if norm:
            vistas.add(norm)
        nueva, n = _revisar_frase(f, idioma, palabras_doc, donde, mios)
        cambios += n
        if nueva and nueva.strip():
            salida.append(nueva)
    if not salida:
        return texto, 0              # la revisión vaciaría el campo: original
    nuevo = _limpiar_bordes(" ".join(salida))
    if not nuevo or nuevo == texto:
        return texto, 0              # la revisión no mejora nada: original
    hallazgos.extend(mios)
    return nuevo, cambios


def revisar_informe(informe, documento, idioma="es"):
    """Revisa el informe de la pestaña Análisis IA antes de presentarlo.

    No modifica el documento del usuario ni los datos del análisis (cifras,
    probabilidades): solo los TEXTOS que el usuario lee. Si todo está bien,
    no cambia nada. Devuelve (informe, calidad).
    """
    if not isinstance(informe, dict) or not str(documento or "").strip():
        return informe, {"revisado": False, "cambios": 0, "hallazgos": []}
    idioma = idioma if idioma in ("es", "ca", "en") else "es"
    palabras_doc = _palabras_clave(str(documento))
    hallazgos = []
    cambios = 0

    def revisar_campo(clave):
        nonlocal cambios
        valor = informe.get(clave)
        if isinstance(valor, str) and valor.strip():
            nuevo, n = _revisar_texto(valor, idioma, palabras_doc, clave,
                                      hallazgos)
            if n:
                informe[clave] = nuevo
                cambios += n

    # textos en prosa del informe de autoría
    for clave in ("motivo",):
        revisar_campo(clave)

    evs = informe.get("evidencias")
    if isinstance(evs, list):
        for i, ev in enumerate(evs):
            if isinstance(ev, dict) and isinstance(ev.get("texto"), str):
                nuevo, n = _revisar_texto(ev["texto"], idioma, palabras_doc,
                                          "evidencia %d" % (i + 1), hallazgos)
                if n:
                    ev["texto"] = nuevo
                    cambios += n

    expl = informe.get("explicacion_indicadores")
    if isinstance(expl, dict):
        for k, v in list(expl.items()):
            if isinstance(v, str):
                nuevo, n = _revisar_texto(v, idioma, palabras_doc,
                                          "indicador %s" % k, hallazgos)
                if n:
                    expl[k] = nuevo
                    cambios += n

    lims = informe.get("limitaciones")
    if isinstance(lims, list):
        for i, v in enumerate(lims):
            if isinstance(v, str):
                nuevo, n = _revisar_texto(v, idioma, palabras_doc,
                                          "limitación %d" % (i + 1), hallazgos)
                if n:
                    lims[i] = nuevo
                    cambios += n

    # segunda opinión LLM: texto libre, el más expuesto a slop
    groq = informe.get("segunda_opinion_groq")
    if isinstance(groq, dict) and isinstance(groq.get("comentario"), str):
        nuevo, n = _revisar_texto(groq["comentario"], idioma, palabras_doc,
                                  "segunda opinión", hallazgos)
        if n:
            groq["comentario"] = nuevo
            cambios += n

    calidad = {
        "revisado": True,
        "cambios": cambios,
        "hallazgos": hallazgos[:20],
        "idioma": idioma,
    }
    return informe, calidad