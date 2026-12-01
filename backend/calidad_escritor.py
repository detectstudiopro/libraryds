# -*- coding: utf-8 -*-
"""Capa de calidad «No AI Slop» para los textos que genera la pestaña Escritor.

Segunda pasada **local** sobre la respuesta que devuelve el motor IA de Escritor
(`/api/escritor/ia/<funcion>`: consultas, resumen y mejora de texto). No llama a
ningún proveedor: coste cero y degradación segura (si falla, la respuesta original
se presenta tal cual).

**No duplica el motor de calidad:** reutiliza el núcleo común de
`backend/calidad_ia.py` (división en frases, palabras clave, limpieza de
bordes, guardas de sustancia, relleno, grandilocuencia, atribución) y añade un
**perfil literario** con criterios propios:

- `cliche_emocional`: metáforas hechas («un torbellino de emociones»).
- `prosa_violenta`: intensidad sin hecho («el silencio gritaba»).
- `abstraccion_vacia`: reflexiones que valdrían para cualquier texto.
- `adverbios_cadena`: tres o más adverbios en «-mente» en la misma frase.

Reglas literarias obligatorias:

- **No corta la repetición deliberada** ni la voz del texto: solo elimina una
  frase literalmente duplicada, que sí es relleno.
- **No toca el diálogo ni las citas** con contenido concreto.
- Cambios mínimos: si la revisión no mejora nada, el texto se conserva intacto
  y sin contar cambios.
- Respeta el idioma (es/ca/en) y nunca inventa contenido.
- **Nunca modifica el texto del usuario**: solo la respuesta que la aplicación
  genera a partir de su petición, y el usuario siempre ve el resultado final.

Uso:

    import calidad_escritor
    texto, calidad = calidad_escritor.revisar(respuesta, "es", "consulta")
"""

import calidad_ia as _nucleo

# ── Patrones literarios por idioma ──────────────────────────────────────────

# Metáforas hechas que todo texto puede repetir sin decir nada.
CLICHE_EMOCIONAL = {
    "es": ("un torbellino de emociones", "una sinfonía de emociones",
           "un mar de dudas", "un torrente de sentimientos",
           "el eco de un susurro", "un baile de sensaciones",
           "un cúmulo de emociones", "una cascada de sentimientos",
           "el tejido de la vida", "un abanico de posibilidades"),
    "ca": ("un torbellí d'emocions", "una simfonia d'emocions",
           "un mar de dubtes", "un torrent de sentiments",
           "l'eco d'un murmuri", "una pluja de sensacions",
           "un cúmul d'emocions", "un ventall de possibilitats"),
    "en": ("a whirlwind of emotions", "a symphony of emotions",
           "a sea of doubts", "a torrent of feelings",
           "the echo of a whisper", "a cascade of feelings",
           "a myriad of possibilities"),
}

# Prosa intensa que no aporta hechos: emoción declarada, no mostrada.
PROSA_VIOLENTA = {
    "es": ("el silencio gritaba", "el tiempo se detuvo",
           "el corazón latía con fuerza", "las palabras flotaban en el aire",
           "la tensión se palpaba", "el aire se cargó de electricidad",
           "sus ojos hablaban", "el destino estaba escrito"),
    "ca": ("el silenci cridava", "el temps es va aturar",
           "el cor bategava amb força", "les paraules suraven en l'aire",
           "la tensió es palpava", "l'aire es carregà d'electricitat",
           "els seus ulls parlaven", "el destí estava escrit"),
    "en": ("the silence screamed", "time stood still",
           "her heart pounded", "the words hung in the air",
           "the tension was palpable", "the air crackled",
           "her eyes spoke", "fate was written"),
}

# Abstracciones que valdrían para cualquier documento.
ABSTRACCION_VACIA = {
    "es": ("una profunda reflexión sobre la condición humana",
           "una mirada profunda al alma humana",
           "un viaje interior fascinante",
           "una exploración de las emociones más profundas",
           "una reflexión sobre el sentido de la vida",
           "un retrato vibrante de la existencia"),
    "ca": ("una reflexió profunda sobre la condició humana",
           "una mirada profunda a l'ànima humana",
           "un viatge interior fascinant",
           "una exploració de les emocions més profundes",
           "una reflexió sobre el sentit de la vida"),
    "en": ("a deep reflection on the human condition",
           "a profound look into the human soul",
           "a fascinating inner journey",
           "an exploration of the deepest emotions",
           "a reflection on the meaning of life"),
}

# Marcas de relleno exclusivas de Escritor (además de las compartidas).
RELLENO_LITERARIO = {
    "es": ("en resumen,", "para resumir,", "en definitiva,",
           "como se ha comentado,", "en conclusión,"),
    "ca": ("en resum,", "per resumir,", "en definitiva,",
           "com s'ha comentat,", "en conclusió,"),
    "en": ("in summary,", "to summarize,", "in conclusion,",
           "as discussed,", "to conclude,"),
}

# Límite de seguridad: nunca tocar frases más largas que esto.
_MAX_FRASE = _nucleo._MAX_FRASE


def _n_adverbios(frase):
    """Cuántos adverbios en «-mente/-ment» tiene la frase."""
    import re
    return len(re.findall(r"\b\w+(?:mente|ment)\b", frase, re.I))


def _adverbios_cadena(frase):
    """¿Tres o más adverbios en «-mente/-ment» en la misma frase?"""
    return _n_adverbios(frase) >= 3


# ── Motivos de las señales propias (v3.21.0) ────────────────────────────────
# Los mensajes que GENERA la aplicación también se traducen (D-007): el
# diccionario del backend es `i18n.py` (claves `lit_*`). Si la traducción no
# está, se cae al español incrustado: un aviso nunca se queda sin motivo.
_RESPALDO_ES = {
    "prosa_violenta":
        "«{patron}»: intensidad sin hecho. Si es la voz del texto, déjala; si "
        "no, mostrar el hecho concreto acerca más al lector.",
    "adverbios_cadena":
        "{n} adverbios en «-mente» en la misma frase: la cadena pesa. Puede "
        "ser intencional; compruébalo.",
}


def _m(clave, **params):
    """Motivo traducido al idioma ACTIVO del backend (patrón de D-007)."""
    clave_completa = "lit_" + clave
    try:
        import i18n as _i18n
        texto = _i18n.t(clave_completa, **params)
        if texto and texto != clave_completa:
            return texto
    except Exception:
        pass
    plantilla = _RESPALDO_ES.get(clave, "")
    return plantilla.format(**params) if params else plantilla


# Palabras que quedan «colgando» tras un corte: se suprimen para no dejar
# frases rotas («…se apoya en », «…aunque »).
_COLGANTES = ("en", "con", "de", "a", "por", "para", "sobre", "entre", "y",
              "e", "que", "como", "cómo", "mientras", "aunque", "del", "al",
              "amb", "amb", "per", "que", "com", "mentre", "tot i que",
              "with", "for", "and", "that", "while", "although", "from", "into")


def _sin_colgante(t):
    """Quita la última palabra si es una preposición/conjunción huérfana."""
    import re
    t = t.strip()
    m = re.match(r"^(.*?)[\s,;:]+(\S+)$", t)
    if m and m.group(2).lower().strip(",.;:") in _COLGANTES:
        return _nucleo._limpiar_bordes(m.group(1),
                                       conservar_coma=False).rstrip(",;:") or t
    return t


def _sustancial_lit(t):
    """Umbral literario: cifras o tres palabras clave con contenido."""
    import re
    if re.search(r"\d", t):
        return True
    return len(_nucleo._palabras_clave(t)) >= 3


def _cortar_clausula(frase, patron, conservar_coma=False):
    """Corta el patrón (y lo que arrastra) sin dejar la frase rota.

    Devuelve (frase, cortado). Solo corta si lo que queda sigue teniendo
    sustancia y no acaba en una palabra colgante.

    `conservar_coma=True` (abstracciones vacías) descarta además el fragmento
    mínimo que precede a la coma, cuando es solo una cópula («El resultado es
    , con tres personajes» → «con tres personajes»).
    """
    import re
    low = frase.lower()
    i = low.find(patron)
    if i < 0:
        return frase, False
    m = re.search(re.escape(frase[i:i + len(patron)]) + r"[^.;:,]*",
                  frase[i:], re.I)
    trozo = m.group(0) if m else patron
    resto = _nucleo._limpiar_bordes(frase[:i] + " " + frase[i + len(trozo):],
                                    conservar_coma=conservar_coma)
    if not resto or resto == frase:
        return frase, False
    if not _sustancial_lit(resto):
        return frase, False
    resto = _sin_colgante(resto) if not conservar_coma else resto
    if not _sustancial_lit(resto):
        return frase, False
    return resto, True


def _revisar_frase_literaria(frase, idioma, donde, hallazgos):
    """Revisa UNA frase con el perfil literario. Devuelve (frase, cambios)."""
    original = frase
    cambios = 0
    if len(frase) > _MAX_FRASE:
        return frase, 0

    # 1) relleno (compartido + literario): corte mínimo, nunca frase vacía
    for patron in (_nucleo.RELLENO.get(idioma, ())
                   + RELLENO_LITERARIO.get(idioma, ())):
        if _nucleo._contiene_patron(frase, (patron,)):
            low = frase.lower()
            i = low.find(patron)
            resto = _nucleo._limpiar_bordes(frase[:i] + " "
                                            + frase[i + len(patron):],
                                            conservar_coma=False)
            resto = _sin_colgante(resto) if resto else resto
            if resto and resto != frase and _sustancial_lit(resto):
                frase = resto
                cambios += 1
                hallazgos.append({"codigo": "relleno", "donde": donde,
                                  "antes": original[:90],
                                  "despues": frase[:90]})
            break

    # 2) cliché emocional: se corta la metáfora hecha, no el hecho
    for patron in CLICHE_EMOCIONAL.get(idioma, ()):
        if _nucleo._contiene_patron(frase, (patron,)):
            nueva, cortado = _cortar_clausula(frase, patron)
            if cortado:
                frase = nueva
                cambios += 1
                hallazgos.append({"codigo": "cliche_emocional",
                                  "donde": donde,
                                  "antes": original[:90],
                                  "despues": frase[:90]})
            break

    # 3) prosa intensa sin hecho: se SEÑALA, no se corta. Cortar una metáfora
    #    en medio de la frase deja prosa rota; el aviso es honesto y el texto
    #    del autor no se degrada.
    for patron in PROSA_VIOLENTA.get(idioma, ()):
        if _nucleo._contiene_patron(frase, (patron,)):
            hallazgos.append({"codigo": "prosa_violenta", "donde": donde,
                              "antes": original[:90], "despues": "",
                              "motivo": _m("prosa_violenta", patron=patron)})
            break

    # 4) abstracción vacía: se corta si lo que queda es concreto o sostiene
    for patron in ABSTRACCION_VACIA.get(idioma, ()):
        if _nucleo._contiene_patron(frase, (patron,)):
            nueva, cortado = _cortar_clausula(frase, patron,
                                              conservar_coma=True)
            if cortado:
                frase = nueva
                cambios += 1
                hallazgos.append({"codigo": "abstraccion_vacia",
                                  "donde": donde,
                                  "antes": original[:90],
                                  "despues": frase[:90]})
            break

    # 5) cadena de adverbios: se marca, NO se corta (puede ser voz del autor)
    if _adverbios_cadena(frase):
        n_adv = _n_adverbios(frase)
        hallazgos.append({"codigo": "adverbios_cadena", "donde": donde,
                          "antes": frase[:90], "despues": "",
                          "motivo": _m("adverbios_cadena", n=n_adv)})
        # Señal sin edición: NO cuenta en `cambios` (v3.21.2). El contrato dice
        # «cambios = SOLO cambios reales del texto»; antes sumaba 1 aquí y la
        # nota del panel decía «2 mejoras» cuando solo se aplicó una (medido:
        # relleno + cadena de adverbios = 1 edición real, cambios informado 2).

    # 6) grandilocuencia compartida (mismo criterio que Análisis IA)
    for patron in _nucleo.GRANDILOCUENCIA.get(idioma, ()):
        if _nucleo._contiene_patron(frase, (patron,)):
            nueva, cortado = _cortar_clausula(frase, patron)
            if cortado:
                frase = nueva
                cambios += 1
                hallazgos.append({"codigo": "grandilocuencia",
                                  "donde": donde,
                                  "antes": original[:90],
                                  "despues": frase[:90]})
            break

    # 7) atribución sin fundamento: se matiza, nunca se endurece
    if _nucleo._contiene_patron(frase, _nucleo.ATRIBUCION.get(idioma, ())):
        claves = _nucleo._palabras_clave(frase)
        if len(claves) < 4:
            if idioma == "es":
                cola = " (atribución no verificable en el texto)"
            elif idioma == "ca":
                cola = " (atribució no verificable al text)"
            else:
                cola = " (attribution not verifiable in the text)"
            frase = _nucleo._limpiar_espacios(frase + cola)
            cambios += 1
            hallazgos.append({"codigo": "atribucion", "donde": donde,
                              "antes": original[:90], "despues": frase[:110]})

    return frase, cambios


def revisar(texto, idioma="es", funcion="consulta"):
    """Revisa la respuesta IA de Escritor. Devuelve (texto, calidad).

    - Si no hay nada que mejorar, el texto se devuelve **igual** y
      `cambios` es 0.
    - Un campo nunca queda vacío: si todo el texto era relleno, se conserva el
      original.
    - `cambios` cuenta SOLO los cambios reales del texto; las señales sin
      cambio (p. ej. prosa intensa, cadena de adverbios, que pueden ser voz
      del autor) se publican en `hallazgos` sin tocar el texto.
    - Cada hallazgo va etiquetado `tipo: "defecto"` (se corrigió) o
      `tipo: "valoracion"` (solo se señala), y `avisos` es el número de
      hallazgos publicados (v3.21.0).
    - `revisado` es `False` ante entradas no válidas (degradación segura).
    """
    if not isinstance(texto, str) or not texto.strip():
        return texto, {"revisado": False, "cambios": 0, "hallazgos": [],
                       "avisos": 0, "perfil": "literario"}
    idioma = idioma if idioma in ("es", "ca", "en") else "es"
    frases = _nucleo._frases(texto)
    vistas = set()
    salida = []
    mios = []
    cambios = 0
    for f in frases:
        norm = "".join(ch for ch in f.lower() if ch.isalnum())
        if norm and norm in vistas:          # frase duplicada literal: relleno
            cambios += 1
            mios.append({"codigo": "repeticion", "donde": "respuesta",
                         "antes": f[:90], "despues": ""})
            continue
        if norm:
            vistas.add(norm)
        nueva, n = _revisar_frase_literaria(f, idioma, "respuesta", mios)
        cambios += n
        if nueva and nueva.strip():
            salida.append(nueva)
    if not salida:
        return texto, _calidad(0, mios, idioma, funcion)
    nuevo = _nucleo._limpiar_bordes(" ".join(salida), conservar_coma=False)
    if not nuevo or nuevo == texto:
        return texto, _calidad(0, mios, idioma, funcion)
    return nuevo, _calidad(cambios, mios, idioma, funcion)


def revisar_literario(texto, idioma="es", funcion="consulta"):
    """Criterios literarios ampliados (v3.20.2): solo señala, no reescribe.

    Se ejecuta DESPUÉS de `revisar()` y sus hallazgos se añaden a los del
    perfil, sin tocar el texto que `revisar()` ya dejó listo. Los detectores
    vivían en `calidad_literaria.py`, que reutiliza el núcleo común
    (`calidad_ia`) sin duplicarlo (decisión D-015).
    """
    try:
        import calidad_literaria as _lit
        extra = _lit.revisar_criterios(texto, idioma=idioma)
    except Exception:
        return {"revisado": False, "cambios": 0, "hallazgos": [],
                "avisos": 0, "perfil": "literario"}
    return {"revisado": True, "cambios": 0, "hallazgos": extra,
            "perfil": "literario", "idioma": idioma, "funcion": funcion}


# ── Clasificación de los hallazgos (v3.21.0) ────────────────────────────────
# El backend ETIQUETA cada hallazgo para que la interfaz pueda separar lo que
# se corrigió de lo que solo se señala, sin que el frontal tenga que conocer
# los códigos (fuente única aquí). «defecto» = se aplicó una mejora real;
# «valoracion» = puede ser voz del autor: se muestra, nunca se reescribe.
#
# Los códigos incluyen los de `calidad_literaria.py` (se fusionan después en
# `app.py`), que llegan ya etiquetados desde `revisar_criterios()`.
SENIALES = {"prosa_violenta", "adverbios_cadena",
            "ritmo_monotono", "ritmo_ahogado", "apertura_repetida",
            "lenguaje_generico", "estereotipo", "transicion_repetida",
            "explica_en_vez_de_mostrar", "dialogo_uniforme",
            "registro_mezclado"}


def _tipo(codigo):
    return "valoracion" if codigo in SENIALES else "defecto"


def _calidad(cambios, hallazgos, idioma, funcion):
    etiquetados = []
    publicados = set()
    for h in hallazgos:
        # Sin duplicados: un hallazgo con el mismo código y el mismo fragmento
        # no informa de nada nuevo. Con N frases literalmente repetidas salía
        # N veces el mismo aviso (medido: 300 frases → 299 idénticos; el panel
        # las habría mostrado 20 veces). El cambio REAL se sigue contando en
        # `cambios`; aquí solo se filtra lo que se publica.
        clave = (h.get("codigo"), "".join(
            ch for ch in (h.get("antes") or "").lower() if ch.isalnum()))
        if clave in publicados:
            continue
        publicados.add(clave)
        h = dict(h)
        h["tipo"] = h.get("tipo") or _tipo(h.get("codigo"))
        etiquetados.append(h)
    return {"revisado": True, "cambios": cambios,
            "hallazgos": etiquetados[:20], "perfil": "literario",
            "idioma": idioma, "funcion": funcion,
            # `avisos` = hallazgos PUBLICADOS (lo que ve la lista del panel).
            # Antes contaba solo «adverbios_cadena», que era la única señal de
            # v3.18.0; con el catálogo ampliado esa cuenta ya no significaba
            # nada y quedaba por debajo de la lista mostrada (medido).
            "avisos": len(etiquetados[:20])}