#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Motor de traducción de LibraryDS (v3.15.0) — capa lingüística completa.

Arquitectura de capas (cada una es independiente y comprobable):

  1. Registro de idiomas (14: 11 modernos + latín, griego clásico, homérico).
  2. Detección de idioma y variante (perfiles +脚本).
  3. Análisis de contexto (registro, terminología, glosario del usuario).
  4. Traducción contextual por motor:
       · LLM (NVIDIA Step 5 / Groq): calidad, idiomática, registro, clásicas.
       · MyMemory (gratuito, sin clave): reserva literal honesta.
  5. Detección de expresiones idiomáticas con explicación completa.
  6. Comprobaciones de integridad (párrafos, alfabeto, residuo sin traducir).
  7. Entrega de advertencias honestas (nunca se inventa calidad).

Nada de este módulo depende de macOS: solo HTTP + la clave NVIDIA que ya usa
el resto de LibraryDS (`clave_nvidia`), o MyMemory sin clave.
"""
import hashlib
import io
import json
import os
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import i18n as lds_i18n
# Heurística «¿el prompt ya está en inglés?» (v3.20.23): módulo hoja compartido
# con `app.py`. Antes se llamaba a `_es_ingles` sin importarla y
# `traducir_prompt_generador()` rompía con NameError (HTTP 500 en el generador
# de imágenes). No se importa de `app` porque `app` ya importa a este módulo:
# sería una dependencia circular.
from prompt_idioma import es_ingles as _es_ingles                # noqa: E402

# Motores recuperados de DetectStudio (v3.15.1):
import motor_clasicos                                            # noqa: E402
try:
    import motor_argos                                           # noqa: E402
except Exception:                                                # noqa: BLE001
    motor_argos = None
try:
    import motor_apertium                                        # noqa: E402
except Exception:                                                # noqa: BLE001
    motor_apertium = None

# ── 1. REGISTRO DE IDIOMAS ────────────────────────────────────────────────
# nombre: nombre propio (no se traduce; es el endónimo).
# grupo: 'moderno' | 'clasico'.  rtl: escritura de derecha a izquierda.
# mymemory: MyMemory acepta el par (se comprueba en tiempo de ejecución: el
#           servicio rechaza lo que no soporta con un error legible).
# llm: todas las combinaciones pasan por el LLM (es texto: no hay restricción
#      de pares), pero la calidad declarada depende del resultado real.
IDIOMAS = {
    'es':  {'nombre': 'Español',       'grupo': 'moderno', 'rtl': False},
    'ca':  {'nombre': 'Català',        'grupo': 'moderno', 'rtl': False},
    'gl':  {'nombre': 'Galego',        'grupo': 'moderno', 'rtl': False},
    'eu':  {'nombre': 'Euskara',       'grupo': 'moderno', 'rtl': False},
    'fr':  {'nombre': 'Français',      'grupo': 'moderno', 'rtl': False},
    'en':  {'nombre': 'English',       'grupo': 'moderno', 'rtl': False},
    'de':  {'nombre': 'Deutsch',       'grupo': 'moderno', 'rtl': False},
    'pt':  {'nombre': 'Português',     'grupo': 'moderno', 'rtl': False},
    'it':  {'nombre': 'Italiano',      'grupo': 'moderno', 'rtl': False},
    'ar':  {'nombre': 'العربية',        'grupo': 'moderno', 'rtl': True},
    'zh':  {'nombre': '中文',           'grupo': 'moderno', 'rtl': False},
    'la':  {'nombre': 'Lingua Latina', 'grupo': 'clasico', 'rtl': False},
    'el':  {'nombre': 'Ἑλληνική (clásica)', 'grupo': 'clasico', 'rtl': False},
    'grc': {'nombre': 'Ὁμηρική Ἑλληνική',   'grupo': 'clasico', 'rtl': False},
}
MODERNOS = [c for c, d in IDIOMAS.items() if d['grupo'] == 'moderno']
CLASICAS = [c for c, d in IDIOMAS.items() if d['grupo'] == 'clasico']

# Pares que MyMemory (motor gratuito) acepta de forma fiable. Cualquier otro
# par se marca como «no soportado por el motor gratuito» y se degrada con
# honestidad en lugar de inventar la traducción.
MYMEMORY_PARES = {
    ('es', 'en'), ('es', 'fr'), ('es', 'de'), ('es', 'it'), ('es', 'pt'),
    ('es', 'ca'), ('en', 'es'), ('en', 'fr'), ('en', 'de'), ('en', 'it'),
    ('en', 'pt'), ('en', 'ca'), ('fr', 'en'), ('fr', 'es'), ('de', 'en'),
    ('de', 'es'), ('it', 'en'), ('it', 'es'), ('pt', 'en'), ('pt', 'es'),
    ('ca', 'en'), ('ca', 'es'), ('en', 'ar'), ('ar', 'en'), ('en', 'zh'),
    ('zh', 'en'), ('en', 'zh-CN'), ('zh-CN', 'en'),
}

# Variantes que se identifican y se declaran (portugués BR/PT, chino simplificado).
VARIANTES = {
    'pt': ['pt-BR', 'pt-PT'],
    'zh': ['zh-CN', 'zh-TW'],
}

# ── 2. DETECCIÓN DE IDIOMA Y VARIANTE ─────────────────────────────────────
# Perfiles mínimos por idioma (palabras funcionales). La capa de `idiomas` del
# proyecto ya cubre es/ca/en/pt/fr/de/it; aquí se añaden gl/eu/ar/zh y las
# clásicas, y se prioriza la detección por ESCRITURA ( Greeks/árabe/chino son
# inequívocas por Unicode).
_PERFILES = {
    'ca': {"comunes": ('els', 'les', 'dels', 'als', 'sota', 'amb', 'molt',
                       'hi', 'ens', 'uns', 'unes', 'seus'),
           "senales": ('ciutat', 'boira', 'tramvia', 'despert', 'dorm',
                       'aquí', 'això', 'perquè', 'més', 'és', 'són'),
           "marcas": ('català', 'barcelona', 'girona', 'valència')},
    'gl': {"comunes": ('os', 'as', 'un', 'unha', 'o', 'a', 'dos', 'das',
                       'moi', 'todo', 'toda', 'entre', 'sobre', 'ata',
                       'cando', 'polo', 'pola', 'mentres', 'hai', 'era',
                       'está', 'son', 'fai', 'hai'),
           "senales": ('ás', 'és', 'ói', 'ùa', 'nh', 'll', 'xunt',
                       'ou', 'ais', 'amos'),
           "marcas": ('galego', 'vigo', 'coruña', 'isto', 'aquí', 'dous',
                      'duas', 'nosoutros', 'vosoutros', 'outras')},
    'eu': {"comunes": ('eta', 'da', 'ez', 'du', 'zen', 'Bat', 'gizona', 'etxe',
                       'eskola', 'daude', 'dira', 'zuen', 'ona', 'hau', 'hor',
                       'egin', ' oso', ' osoa', ' oso', ' hau', ' hor'),
           "senales": ('zaila', 'handia', 'txiki', 'gaizto', 'ederra', 'k',
                       'tz', 'tx'),
           "marcas": ('euskara', 'euskal', 'donostia', 'bilbo', 'mila',
                      'eskerrik asko')},
}
_RE_GRIGO = re.compile(r'[\u0370-\u03ff\u1f00-\u1fff]')
_RE_ARABE = re.compile(r'[\u0600-\u06ff\u0750-\u077f\ufb50-\ufdff\ufe70-\ufeff]')
_RE_CJK = re.compile(r'[\u4e00-\u9fff\uff00-\uffef]')
_RE_LATIN = re.compile(r'\b(est|sunt|erat|non|et|in|cum|qui|quae|quod|sed|ad|'
                       r'ex|iam|tum|nec|aut|vel|ut|mihi|tibi|nobis|vobis|hic|'
                       r'ille|ego|tu|nos|vos|is|ea|id|quoque|enim|nam|ergo)\b',
                       re.I)
# Léxico latín de alta frecuencia (identificación de idioma, NO traducción):
# palabras que ninguna lengua moderna de la lista escribe igual.
_RE_LATIN_LEX = re.compile(r'\b(deus|caelum|caeli|terra|terram|dominus|verbum|'
                           r'spiritus|gloria|gloriam|vita|mors|homo|manus|'
                           r'oculus|pater|mater|filius|filia|principium|'
                           r'principio|creavit|dixit|factum|erat|amen|gratia|'
                           r'pax|rex|regem|populus|annus|die|nocte)\b', re.I)
# Morfología latina que no aparece en las lenguas modernas de la lista:
# enclíticos (-que, -ve, -ne), declinaciones (-orum, -arum, -ibus) y pasivas
# (-tur, -ntur, -mini, -mus).
# v4.0.4: fuera los enclíticos -que/-ve/-ne y -mus: el castellano los tiene
# a montones (porque, aunque, tiene, viene, mueve) y una novela en castellano
# salía «latín». Quedan declinaciones y pasivas que ninguna lengua moderna usa.
_RE_LATIN_MORF = re.compile(r'\b\w+(orum|arum|ibus|ntur|mini)\b', re.I)


def _contar(texto, patron):
    return len(patron.findall(texto))


def detectar_idioma(texto):
    """Idioma más probable del texto, o None.

    Orden de decisión (de más fiable a menos):
      1. Escritura: árabe, griego, CJK son inequívocas por Unicode.
      2. Latín clásico: formas verbales/nominales propias (-nt, -que, -tur…)
         junto a vocabulario latino y SIN marcadores románicos modernos.
      3. Perfiles de palabras funcionales (gl/eu + los del proyecto).
      4. None: no se inventa.
    """
    if not texto or not texto.strip():
        return None
    muestra = texto[:4000]
    n_ar = _contar(muestra, _RE_ARABE)
    n_gr = _contar(muestra, _RE_GRIGO)
    n_cj = _contar(muestra, _RE_CJK)
    if n_ar > max(n_gr, n_cj) and n_ar >= 2:
        return 'ar'
    if n_gr > max(n_ar, n_cj) and n_gr >= 2:
        return 'grc' if _parece_homerico(muestra) else 'el'
    if n_cj > max(n_ar, n_gr) and n_cj >= 2:
        return 'zh'
    # Romaánicas/clásicas: puntuación directa por perfiles (maneja bien los
    # textos cortos, donde la capa del proyecto no llega a MIN_PALABRAS). Si
    # la señal directa es débil, se consulta la capa del proyecto, más fiable
    # en documentos largos.
    # v4.0.4: un perfil moderno FUERTE manda sobre el latín. Antes, dos
    # palabras del léxico latino (amor, noche…) o la morfología compartida
    # convertían una novela en castellano en «la», y la traducción moría
    # minutos después porque el motor gratuito no cubre la→ca.
    mejor_previo, puntos_previos = _puntuar_perfiles(muestra)
    if mejor_previo and puntos_previos >= 8:
        return mejor_previo
    if _senal_latina(muestra) and not _marcadores_romances(muestra):
        return 'la'
    # Recurso recuperado de DetectStudio: modelo fastText de 176 idiomas
    # (CC BY-SA 3.0). Si la biblioteca no está instalada (no hay rueda para
    # todas las plataformas), la detección sigue con los perfiles.
    rapido = _detectar_fasttext(texto)
    if rapido:
        return rapido
    mejor, mejor_n = _puntuar_perfiles(texto)
    if mejor_n >= 2:
        return mejor
    if _senal_italiana(texto):
        return 'it'
    try:
        import idiomas
        base = idiomas.detectar(texto).get('principal')
    except Exception:
        base = None
    if base in IDIOMAS:
        return base
    if mejor_n >= 1:
        return mejor
    return None


_RE_ACENTO_IT = re.compile(r'\b\w+[òèìù]\b')
_RE_ACENTO_ES = re.compile(r'\b\w+[óáéíú]\b')


def _senal_italiana(texto):
    """Passato remoto italiano: palabras acabadas en vocal con acento GRAVE.

    El español acenta la última vocal con acento agudo (giró) y el catalán
    también (accent obert tancat en à/è/ò). El acento grave final es italiano
    (o francés antiguo). Dos o más palabras valen como señal."""
    return len(_RE_ACENTO_IT.findall(texto)) >= 2


_MODELO_FASTTEXT = None
_FASTTEXT_INTENTADO = False


_DIR_DATOS = os.environ.get('LDS_DATOS') or os.path.dirname(
    os.path.abspath(__file__))
_DIR_MODULO = os.path.dirname(os.path.abspath(__file__))


def _detectar_fasttext(texto):
    """Idioma por el modelo fastText recuperado (176 idiomas), o None.

    El modelo (lid.176.ftz, ~1 MB) se busca en los sitios habituales. Si la
    biblioteca `fasttext` no está instalada, devuelve None sin romper nada:
    los perfiles siguen atendiendo la detección.
    """
    global _MODELO_FASTTEXT, _FASTTEXT_INTENTADO
    if _FASTTEXT_INTENTADO:
        if _MODELO_FASTTEXT is None:
            return None
    else:
        _FASTTEXT_INTENTADO = True
        candidatos = [
            os.environ.get('LDS_FASTTEXT', ''),
            os.path.join(_DIR_DATOS, 'recursos', 'fasttext', 'lid.176.ftz'),
            os.path.join(os.path.dirname(os.path.abspath(__file__)),
                         'recursos', 'fasttext', 'lid.176.ftz'),
            os.path.join(str(Path.home()), 'DetectStudio', 'recursos',
                         'modelos', 'fasttext', 'lid.176.ftz'),
        ]
        for ruta in candidatos:
            if ruta and os.path.isfile(ruta):
                try:
                    import fasttext
                    _MODELO_FASTTEXT = fasttext.FastText._FastText(
                        model_path=ruta)
                    break
                except Exception:
                    _MODELO_FASTTEXT = None
    if _MODELO_FASTTEXT is None:
        return None
    try:
        prob, etiqueta = _MODELO_FASTTEXT.f.predict(
            ' '.join(texto.split())[:2000], 1, 0.0, 'strict')[0]
        cod = etiqueta.replace('__label__', '')
        # fastText no separa latín de francés ni siempre gallego de portugués:
        # su respuesta solo se acepta si el idioma está en nuestro registro y
        # la confianza es suficiente.
        if cod in IDIOMAS and prob >= 0.70:
            return cod
    except Exception:
        return None
    return None


def _senal_latina(texto):
    """Puntuación de morfología LATINA. >=4 puntos => el texto es latín.

    Se aplica antes que los perfiles modernos porque una frase latina puede
    puntuar en ellos por coincidencias de palabras cortas ('in', 'et' no
    existen, pero 'de' sí). Los enclíticos y las declinaciones son la señal
    fiable: ninguna lengua moderna de la lista las usa.
    """
    puntos = len(_RE_LATIN.findall(texto))
    puntos += len(_RE_LATIN_LEX.findall(texto))
    puntos += 2 * len(_RE_LATIN_MORF.findall(texto))
    return puntos >= 4


def _puntuar_perfiles(texto):
    """(idioma, puntos) por palabras funcionales. 0 puntos = sin señal."""
    mejor, mejor_n = None, 0
    try:
        import idiomas as _id
        perfiles = dict(_id.PERFILES)
    except Exception:
        perfiles = {}
    # FUSIONAR, no sustituir: _PERFILES['ca'] es un perfil mínimo propio
    # y update() borraba el perfil completo de idiomas (la/el/en/va…),
    # así que el catalán puntuaba 0 y cualquier texto catalán salía
    # «español» en traducción automática (medido 22/12/2026).
    for cod, perfil in _PERFILES.items():
        if cod in perfiles:
            fusion = {}
            for nivel in ('comunes', 'senales', 'marcas'):
                fusion[nivel] = tuple(dict.fromkeys(
                    list(perfiles[cod].get(nivel, ()))
                    + list(perfil.get(nivel, ()))))
            perfiles[cod] = fusion
        else:
            perfiles[cod] = perfil
    bajas = ' ' + texto.lower() + ' '
    for cod, perfil in perfiles.items():
        if cod not in IDIOMAS:
            continue
        claves = (list(perfil.get('comunes', ()))
                  + list(perfil.get('senales', ()))
                  + list(perfil.get('marcas', ())))
        n = sum(bajas.count(' ' + c + ' ') + bajas.count(' ' + c + ',')
                + bajas.count(' ' + c + '.') for c in claves)
        if n > mejor_n:
            mejor, mejor_n = cod, n
    return mejor, mejor_n


def _parece_homerico(texto):
    """Señales de griego homérico frente al clásico ático.

    Fórmulas épicas y rasgos métricos/dialectales (εἰν, ἄρα, ἔπος, ἦ, μοῖρα,
    κλέος, formulaciones con δῖος/ἐρισθενής). No es certeza: se devuelve como
    lectura probable y la interfaz lo indica.
    """
    bajas = texto.lower()
    señales = ('εἰν', 'ἄρα', 'ἔπος', 'κλέος', 'μοῖρα', 'δῖος', 'ἐρισθεν',
               'ἦ ', 'μῆνιν', 'ἄειδε', 'πολύτροπον')
    return sum(1 for s in señales if s in bajas)


def _marcadores_romances(texto):
    return any(m in texto.lower() for m in
               ('ción', 'que ', ' los ', ' las ', ' de la', 'ción '))


def detectar_variante(texto, codigo):
    """Variante probable cuando el idioma las tiene (pt-BR/pt-PT, zh-CN/zh-TW).

    Se basa en marcadores ortográficos/graphémicos frecuentes; si no hay
    señal suficiente se devuelve None (no se inventa).
    """
    if codigo == 'pt':
        bajas = texto.lower()
        br = sum(bajas.count(m) for m in ('ção', 'nen', 'você', 'ônibus',
                                          'brasil', 'brasília', 'gente'))
        pt = sum(bajas.count(m) for m in ('ção', 'ótimo', 'miúdo',
                                          'autocarro', 'pequeno-almoço',
                                          'lisboa', 'portugal', 'garoto'))
        # margen de 1: los marcadores exclusivos mandan; los compartidos
        # (como 'ção') no deben decirlo solos.
        if br > pt + 1:
            return 'pt-BR'
        if pt > br + 1:
            return 'pt-PT'
        return None
    if codigo == 'zh':
        if any(ch in texto for ch in '臺灣灣'):
            return 'zh-TW'
        return 'zh-CN' if texto.strip() else None
    return None


# ── 3. ANÁLISIS DE CONTEXTO ───────────────────────────────────────────────
def analizar_contexto(texto, glosario=''):
    """Registro estimado, indicios de terminología y glosario a honrar.

    No es un juomo estilístico definitivo: son señales léxicas que se pasan al
    LLM para que traduzca con el registro adecuado.
    """
    bajas = texto.lower()
    literario = sum(bajas.count(m) for m in
                    ('susurr', 'mirada', 'recuerdo', 'silenci', 'sombra',
                     'luz ', 'viento', 'ojos', 'mano'))
    formal = sum(bajas.count(m) for m in
                 ('señor', 'usted', 'atentamente', 'mediante', 'conforme',
                 'asimismo', 'por la presente'))
    juridico = sum(bajas.count(m) for m in
                   ('contrato', 'cláusula', 'parte contratante', 'artículo',
                    'obligación', 'jurídico', 'ley', 'decreto'))
    coloquial = sum(bajas.count(m) for m in
                    (' bueno', ' tío', ' chaval', ' vale', ' claro', ' pues',
                     ' o sea', 'en plan'))
    if juridico >= 3:
        registro = 'jurídico'
    elif formal >= 3:
        registro = 'formal'
    elif coloquial >= 3 and coloquial > literario:
        registro = 'coloquial'
    elif literario >= 3:
        registro = 'literario'
    else:
        registro = 'neutro'
    return {'registro_estimado': registro,
            'indicios_juridicos': juridico,
            'indicios_literarios': literario,
            'indicios_coloquiales': coloquial,
            'glosario': glosario or ''}


# ── 4. MOTORES ────────────────────────────────────────────────────────────
NVIDIA_ENDPOINT = "https://integrate.api.nvidia.com/v1/chat/completions"
# v3.18.1: el modelo lo decide el catálogo (backend/modelos_ia.py), no el código.
def _modelo_texto():
    try:
        import modelos_ia
        return modelos_ia.modelo_texto()
    except Exception:
        return "stepfun-ai/step-5-preview"


NVIDIA_MODELO = _modelo_texto()

# El prompt pide JSON con la traducción Y las expresiones explicadas. El motivo
# de pedirlo así (y no traducir y luego "buscar" modismos) es que la decisión
# idiomática se toma DURANTE la traducción, con el contexto delante.
_PROMPT_BASE = (
    "Eres traductor profesional. Traduce el texto que te envío del "
    "{origen} al {destino}.\n\n"
    "REGLAS DE TRADUCCIÓN (obligatorias):\n"
    "1. Traduce el SIGNIFICADO y el REGISTRO, no las palabras. Si hay una "
    "expresión idiomática, usa el equivalente natural que usaría un hablante "
    "nativo en ese registro; NO la traduzcas literalmente.\n"
    "2. Respeta tiempos verbales, concordancia, géneros y números del destino.\n"
    "3. Conserva nombres propios, topónimos y referencias culturales; adapta "
    "solo lo que el destino no entendería sin una nota.\n"
    "4. Mantén la puntuación y convenciones tipográficas del destino (en "
    "árabe, puntuación árabe; en chino, 。，；； en griego, ερωτηματικό…).\n"
    "5. Si una palabra tiene varias acepciones según el contexto, elige la del "
    "contexto y no la más frecuente.\n"
    "6. No omitas ningún fragmento: el resultado debe tener el mismo número "
    "de párrafos que el original.\n"
    "{instrucciones}"
    "{glosario}"
    "\nDevuelve SOLO un objeto JSON con esta forma exacta:\n"
    '{{"traduccion": "texto traducido completo",'
    '"expresiones": [{{"expresion_original": "texto exacto del original",'
    '"significado_literal": "qué dirían sus palabras traducidas una a una",'
    '"significado_real": "qué significa en contexto",'
    '"traduccion_elegida": "equivalente usado en el destino",'
    '"porque_no_literal": "explicación lingüística concreta",'
    '"significado_equivalente": "qué significa la expresión del destino",'
    '"registro": "formal|coloquial|literario|jurídico|vulgar|regional",'
    '"alternativas": ["otras opciones naturales"],'
    '"justificacion": "por qué esta es la mejor para este contexto",'
    '"confianza": "seguro|probable"}}],'
    '"notas": ["avisos de ambigüedad o pérdida, si los hay"]}}\n'
    "Si no hay expresiones idiomáticas, devuelve \"expresiones\": [] — "
    "NO inventes modismos donde no los hay. Si una detección es dudosa, "
    "marca \"confianza\": \"probable\"."
)

_INSTR_EXTRA = (
    "\nINSTRUCCIONES ADICIONALES DEL USUARIO (obligatorio cumplirlas): "
    "{instrucciones}\n")
_GLOSARIO = (
    "\nGLOSARIO DEL USUARIO (úsalo como terminología fija): {glosario}\n")


def _clave_nvidia():
    try:
        import clave_nvidia

        return clave_nvidia.clave_nvidia()
    except Exception:
        return None


def llm_disponible():
    try:
        import clave_nvidia
        return clave_nvidia.disponible()
    except Exception:
        return False


def _extraer_json(t):
    if not t:
        return None
    try:
        return json.loads(t)
    except Exception:
        pass
    i = t.find('{')
    f = t.rfind('}')
    if i >= 0 and f > i:
        try:
            return json.loads(t[i:f + 1])
        except Exception:
            return None
    return None


def _llamar_llm(mensajes, timeout=300):
    """Llamada al LLM (NVIDIA Step 5) con los parámetros ya calibrados."""
    cuerpo = {"model": _modelo_texto(), "max_tokens": 8192,
              "temperature": 0.1, "reasoning_effort": "low",
              "messages": mensajes}
    t0 = time.time()
    for intento in range(2):
        try:
            req = urllib.request.Request(
                NVIDIA_ENDPOINT, data=json.dumps(cuerpo).encode(),
                method="POST",
                headers={"Content-Type": "application/json",
                         "Authorization": "Bearer " + _clave_nvidia()})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                d = json.loads(r.read().decode())
            bruto = (d["choices"][0]["message"].get("content") or "").strip()
            respuesta = _extraer_json(bruto)
            if respuesta is None:
                return None, lds_i18n.t('trad_err_llm_json')
            return respuesta, None
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504) and intento == 0:
                time.sleep(2)
                continue
            return None, lds_i18n.t('trad_err_llm_http', codigo=e.code)
        except Exception as e:                                  # noqa: BLE001
            return None, lds_i18n.t('trad_err_llm_red')
    return None, lds_i18n.t('trad_err_llm_sin_respuesta')


def _motivo_http(e):
    try:
        return e.read().decode()[:120]
    except Exception:
        return "sin detalle"


def _prompt_para(origen, destino, instrucciones, glosario):
    return _PROMPT_BASE.format(
        origen=IDIOMAS.get(origen, {}).get('nombre', origen),
        destino=IDIOMAS.get(destino, {}).get('nombre', destino),
        instrucciones=(_INSTR_EXTRA.format(instrucciones=instrucciones)
                       if instrucciones else ''),
        glosario=(_GLOSARIO.format(glosario=glosario) if glosario else ''))


# Troceo del texto para el LLM: el límite de salida (8 192 tokens) obliga a
# fragmentar la entrada. Se corta por párrafos y cada trozo lleva el anterior
# como contexto (así la voz y los tiempos verbales no cambian entre trozos).
_TROZO_LLM = 3500


def _trozos_con_contexto(texto):
    parrafos = [p for p in texto.split('\n')]
    trozos, actual, previo = [], [], ''
    for p in parrafos:
        actual.append(p)
        if sum(len(x) for x in actual) >= _TROZO_LLM:
            trozos.append((previo, '\n'.join(actual)))
            previo = actual[-1][-400:]
            actual = []
    if actual:
        trozos.append((previo, '\n'.join(actual)))
    return trozos or [('', texto)]


# Caché de trozos traducidos (v4.0.4): si un trozo falla o el trabajo se
# reintenta, los trozos ya hechos no se vuelven a pagar ni a esperar.
_CACHE_TROZOS = {}
_CACHE_TROZOS_MAX = 600
_TIMEOUT_TROZO = 55  # s por trozo: ninguna llamada larga que tumbe el worker


def traducir_llm(texto, origen, destino, instrucciones='', glosario='',
                 timeout=300, progreso=None):
    """Traduce con el LLM. Devuelve (resultado, motivo_fallo).

    resultado: {'traduccion', 'expresiones', 'notas', 'registro_origen'}
    """
    if not llm_disponible():
        return None, 'sin clave de proveedor configurada'
    trozos = _trozos_con_contexto(texto)
    traduccion, expresiones, notas = [], [], []
    if progreso:
        progreso(0, len(trozos), '')
    for _n, (previo, trozo) in enumerate(trozos):
        mensajes = [{'role': 'system',
                     'content': _prompt_para(origen, destino, instrucciones,
                                             glosario)}]
        if previo:
            mensajes.append({'role': 'user',
                             'content': 'Contexto del fragmento anterior '
                                        '(no lo traduzcas):\n' + previo})
            mensajes.append({'role': 'assistant', 'content': 'Entendido.'})
        mensajes.append({'role': 'user', 'content': trozo})
        clave = hashlib.sha256(json.dumps(
            [trozo, origen, destino, instrucciones, glosario],
            ensure_ascii=False).encode('utf-8')).hexdigest()
        r = _CACHE_TROZOS.get(clave)
        motivo = None
        if r is None:
            # Reintento del trozo (represa): un fallo transitorio no tira
            # todo el libro; el timeout es POR TROZO (<=55 s).
            for _intento in range(2):
                r, motivo = _llamar_llm(
                    mensajes, timeout=min(timeout, _TIMEOUT_TROZO))
                if r is not None:
                    break
            if r is None:
                parcial = '\n'.join(traduccion).strip()
                return None, (motivo or 'fallo') + (
                    ' [parcial:%d/%d]' % (_n, len(trozos)) if parcial else '')
            if len(_CACHE_TROZOS) >= _CACHE_TROZOS_MAX:
                _CACHE_TROZOS.pop(next(iter(_CACHE_TROZOS)), None)
            _CACHE_TROZOS[clave] = r
        trad = (r.get('traduccion') or '').strip()
        if not trad:
            return None, lds_i18n.t('trad_err_llm_vacio')
        traduccion.append(trad)
        for e in (r.get('expresiones') or []):
            if isinstance(e, dict) and e.get('expresion_original'):
                e['idioma_origen'] = IDIOMAS.get(origen, {}).get('nombre',
                                                                 origen)
                e['idioma_destino'] = IDIOMAS.get(destino, {}).get('nombre',
                                                                   destino)
                expresiones.append(e)
        for n in (r.get('notas') or []):
            if n not in notas:
                notas.append(n)
        if progreso:
            progreso(_n + 1, len(trozos), '\n'.join(traduccion))
    return {'traduccion': '\n'.join(traduccion).strip(),
            'expresiones': expresiones,
            'notas': notas,
            'trozos': len(trozos)}, None


# ── 4b. MOTOR GRATUITO (MyMemory) ─────────────────────────────────────────
ERRORES_MYMEMORY = ('MYMEMORY WARNING', 'IS AN INVALID', 'INVALID SOURCE LANGUAGE',
                    'QUERY LENGTH', 'NOT A VALID', 'NO MATCH')
LIMITE_GRATUITO = 4000
_SSL_CTX = None


def traducir_gratuito(texto, origen, destino, limite=LIMITE_GRATUITO):
    """MyMemory: motor real sin clave, LIMITA-LO a los pares que soporta.

    Devuelve (traduccion, nota, motivo_fallo, soportado). Si el par no está
    soportado se devuelve soportado=False sin llamar: no se gasta la petición
    ni se confunde al usuario con un error del servicio.
    """
    par = (origen, destino)
    variantes = {(o.replace('-CN', '').replace('-TW', ''), d.replace('-CN', '')
                  .replace('-TW', '')) for o, d in [par]}
    if not any(v in MYMEMORY_PARES for v in variantes) and \
            not any((d, o) in MYMEMORY_PARES for o, d in variantes):
        return None, '', lds_i18n.t('trad_err_gratuito_no_cubre',
                                    origen=origen, destino=destino), False
    nota = ''
    if len(texto) > limite:
        nota = lds_i18n.t('trad_nota_truncamiento', limite=limite)
    try:
        import ssl
        global _SSL_CTX
        if _SSL_CTX is None:
            _SSL_CTX = ssl.create_default_context()
        resto = texto[:limite]
        trozos, cortes_suaves = [], []
        while len(resto) > 450:
            corte = resto.rfind(' ', 0, 450)
            if corte >= 100:
                trozos.append(resto[:corte].rstrip())
                resto = resto[corte:].lstrip()
                cortes_suaves.append(True)
            else:
                trozos.append(resto[:450])
                resto = resto[450:]
                cortes_suaves.append(False)
        if resto.strip():
            trozos.append(resto)
        # Cuota ampliada OPCIONAL: MyMemory sube el límite diario anónimo
        # (5.000 → 50.000 caracteres) si se pasa un correo de contacto en el
        # parámetro oficial `de`. Se configura con la variable de entorno
        # MYMEMORY_CONTACT_EMAIL (alias antiguo: LDS_MYMEMORY_DE) y NUNCA se
        # muestra, se registra ni viaja en las respuestas: solo construye la
        # URL. Sin variable, el motor funciona igual con la cuota anónima.
        de = (os.environ.get('MYMEMORY_CONTACT_EMAIL', '')
              or os.environ.get('LDS_MYMEMORY_DE', '')).strip()
        extra_de = '&de=' + urllib.parse.quote(de) if ('@' in de and
                                                     '.' in de) else ''
        salida = []
        for trozo in trozos:
            url = ('https://api.mymemory.translated.net/get?q='
                   + urllib.parse.quote(trozo)
                   + '&langpair=%s|%s' % (origen, destino) + extra_de)
            req = urllib.request.Request(url,
                                         headers={'User-Agent':
                                                  'LibraryDS/3.15'})
            try:
                with urllib.request.urlopen(req, timeout=10,
                                            context=_SSL_CTX) as resp:
                    data = json.loads(resp.read().decode('utf-8'))
            except urllib.error.HTTPError as e:
                return None, nota, lds_i18n.t('trad_err_gratuito_http',
                                             codigo=e.code), True
            except urllib.error.URLError:
                return None, nota, lds_i18n.t('trad_err_gratuito_red'), True
            except Exception as e:                              # noqa: BLE001
                return None, nota, lds_i18n.t('trad_err_gratuito_ilegible'), True
            trad = data.get('responseData', {}).get('translatedText') or ''
            estado = str(data.get('responseStatus', ''))
            if estado not in ('200', '') or \
                    any(x in trad.upper() for x in ERRORES_MYMEMORY):
                return None, nota, lds_i18n.t('trad_err_gratuito_limite'), True
            salida.append(trad)
        traduccion = ''
        for i, trozo in enumerate(salida):
            if i == 0:
                traduccion = trozo
            else:
                traduccion += (' ' if cortes_suaves[i - 1] else '') + trozo
        traduccion = traduccion.strip()
        return ((traduccion, nota, '', True) if traduccion else
                (None, nota, lds_i18n.t('trad_err_gratuito_vacio'), True))
    except Exception as e:                                      # noqa: BLE001
        return None, nota, lds_i18n.t('trad_err_gratuito_ilegible'), True



# ── 4c. POSTPROCESO: duplicaciones de motor ───────────────────────────────
# MyMemory (medido 26/12/2026) duplica a veces la palabra con la caja
# cambiada: «els Els senyors», «serà Serà millor». Se colapsa la repetición
# inmediata cuando las dos formas difieren solo en mayúsculas, y también la
# repetición exacta de palabras funcionales. «molt molt» y demás
# intensificadores legítimos no se tocan.
_FUNCIONALES_DUP = {
    'el', 'la', 'els', 'les', 'un', 'una', 'uns', 'unes', 'de', 'del',
    'dels', 'a', 'al', 'als', 'en', 'que', 'i', 'y', 'o', 'és', 'es',
    'serà', 'será', 'ha', 'han', 'he', 'se', 's', 'lo', 'los', 'las',
}
_RE_DUP = re.compile(r"\b([A-Za-zÀ-ÿ']+)(\s+)\1\b", re.IGNORECASE)


def limpiar_duplicaciones(texto):
    """Colapsa «els Els» → «els» sin tocar repeticiones legítimas."""
    if not texto:
        return texto

    def _colapsar(m):
        primera, segunda = m.group(1), m.group(0).rsplit(None, 1)[-1]
        if primera != segunda or primera.lower() in _FUNCIONALES_DUP:
            return primera
        return m.group(0)

    anterior = None
    while anterior != texto:
        anterior = texto
        texto = _RE_DUP.sub(_colapsar, texto)
    return texto


# ── 5. SELECCIÓN DE MOTOR ─────────────────────────────────────────────────
def motor_para(origen, destino, instrucciones='', glosario=''):
    """Motor elegido para la combinación, con el motivo.

    No se elige "el más rápido": si el LLM está disponible es el motor de
    calidad (idiamática, registro, clásicas). El gratuito es la reserva
    honesta y se declara como tal en la respuesta.
    """
    clasico = (origen in CLASICAS or destino in CLASICAS)
    if llm_disponible():
        return 'llm', ('NVIDIA Step 5 (contextual, idiomática)'
                       if not clasico else
                       'NVIDIA Step 5 (contextual, idiomas clásicos)')
    if motor_apertium is not None and motor_apertium.cubre(origen, destino):
        return 'apertium', 'Apertium (local es↔ca, sin cuota)'
    trad, _, _, soportado = traducir_gratuito('', origen, destino)
    if soportado:
        return 'gratuito', 'MyMemory (gratuito, literal)'
    return 'ninguno', ('no hay motor disponible para %s→%s'
                       % (origen, destino))


# ── 6. COMPROBACIONES DE INTEGRIDAD ───────────────────────────────────────
_RE_ALF_AR = re.compile(r'[\u0600-\u06ff]')
_RE_ALF_GR = re.compile(r'[\u0370-\u03ff]')
_RE_ALF_CJK = re.compile(r'[\u4e00-\u9fff]')
_RE_ALF_LAT = re.compile(r'[A-Za-z\u00c0-\u024f]')


def comprobar_integridad(texto_original, texto_traducido, destino,
                         expresiones=()):
    """Avisos honestos sobre la traducción. Nunca modifica el texto.

    Comprueba: número de párrafos, alfabeto del destino y residuo visible del
    original (si más de la mitad de las frases del origen aparecen calcadas en
    el resultado, la traducción es sospechosa y se dice).
    """
    avisos = []
    p_orig = [p for p in texto_original.split('\n') if p.strip()]
    p_trad = [p for p in texto_traducido.split('\n') if p.strip()]
    if p_orig and len(p_trad) < len(p_orig) * 0.7:
        avisos.append(lds_i18n.t('trad_aviso_integridad_parrafos',
                                 n=len(p_trad), total=len(p_orig)))
    if destino in ('ar',) and not _RE_ALF_AR.search(texto_traducido):
        avisos.append(lds_i18n.t('trad_aviso_alfabeto', alfabeto='árabe'))
    if destino in ('el', 'grc') and not _RE_ALF_GR.search(texto_traducido):
        avisos.append(lds_i18n.t('trad_aviso_alfabeto', alfabeto='griego'))
    if destino == 'zh' and not _RE_ALF_CJK.search(texto_traducido):
        avisos.append(lds_i18n.t('trad_aviso_alfabeto', alfabeto='chino'))
    if destino in ('es', 'ca', 'gl', 'fr', 'it', 'pt', 'en', 'de') and \
            not _RE_ALF_LAT.search(texto_traducido):
        avisos.append(lds_i18n.t('trad_aviso_alfabeto', alfabeto='latino'))
    # Residuo: frases del origen calcadas en el destino (señal de no-traducción)
    frases = [f.strip() for f in re.split(r'[.!?。！？]', texto_original)
              if len(f.strip()) > 30]
    calcadas = [f for f in frases
                if f.strip()[:28].lower() in texto_traducido.lower()]
    if frases and len(calcadas) >= max(1, len(frases) // 2) and \
            destino not in ('la', 'el', 'grc'):
        avisos.append(lds_i18n.t('trad_aviso_residuo', n=len(calcadas),
                                 total=len(frases)))
    return avisos


# ── 7. ORQUESTADOR ────────────────────────────────────────────────────────
def traducir(texto, origen, destino, instrucciones='', glosario='',
             motor_forzado=None, timeout=300, progreso=None):
    """Traduce con el motor adecuado y devuelve SIEMPRE un dict honesto.

    `motor_forzado`: None|'auto' (selección), 'apertium' (local es↔ca),
    'argos' (propio, local),
    'llm' (contextual) o 'gratuito' (MyMemory, externo con cuota).

    Campos: estado ('completado'|'fallo'), traduccion, motor, proveedor,
    expresiones, notas, avisos, contexto, idioma_origen, idioma_destino,
    variante, motivo (si fallo), analisis_morfologico (clásicas), camino
    (directo|pivote) y modelo_usado.
    """
    origen = (origen or 'auto').strip() or 'auto'
    destino = (destino or 'en').strip() or 'en'
    motor_pedido = (motor_forzado or 'auto').lower()
    base = {'idioma_origen': origen, 'idioma_destino': destino,
            'motor_pedido': motor_pedido,
            'variante_origen': detectar_variante(texto, origen)
            if origen in IDIOMAS else None,
            'instrucciones_aplicadas': False}
    if origen == 'auto':
        det = detectar_idioma(texto)
        if not det:
            base.update({'estado': 'aviso',
                         'motivo': lds_i18n.t('trad_aviso_no_detectado'),
                         'expresiones': [], 'avisos': []})
            return base
        origen = det
        base['idioma_origen'] = origen
    if origen not in IDIOMAS or destino not in IDIOMAS:
        base.update({'estado': 'fallo',
                     'motivo': lds_i18n.t('trad_err_idioma_no_soportado',
                                           idioma='%s/%s' % (origen, destino)),
                     'expresiones': [], 'avisos': []})
        return base
    if origen == destino:
        base.update({'estado': 'aviso',
                     'motivo': lds_i18n.t('trad_aviso_mismo_idioma'),
                     'traduccion': texto, 'expresiones': [], 'avisos': [],
                     'motor': 'ninguno', 'proveedor': '-'})
        return base

    base['contexto'] = analizar_contexto(texto, glosario)
    clasico = origen in CLASICAS or destino in CLASICAS

    # ── evidencia morfológica para lenguas clásicas (motor recuperado) ────
    if clasico and origen in CLASICAS:
        analisis = motor_clasicos.analizar_texto(texto, origen)
        base['analisis_morfologico'] = analisis
        if analisis.get('motor'):
            evidencia = motor_clasicos.instrucciones_desde_analisis(analisis)
            if evidencia:
                instrucciones = (evidencia + instrucciones).strip()

    # ═══ ORDEN DE MOTORES (v3.15.2, corregido) ═════════════════════════════
    # AUTO: 1) LLM contextual (NVIDIA Step 5) — MOTOR PRINCIPAL por calidad
    #        (significado, registro, idiomática y lenguas clásicas);
    #       2) Apertium local es↔ca — directo y sin cuota (el par que Argos
    #          no cubre y que caía a MyMemory);
    #       3) Argos local — ALTERNATIVA propia y gratuita, solo si el
    #          principal no está disponible o falla (nunca le quita el sitio a
    #          un motor que ha funcionado: no se degrada la calidad sin causa);
    #       4) MyMemory — RESERVA externa con cuota diaria, último recurso.
    # El usuario puede forzar cualquier motor desde la interfaz.
    _motivo_principal = None

    # ── 1) motor contextual (NVIDIA Step 5) ────────────────────────────────
    if motor_pedido in ('auto', 'llm'):
        r, motivo = traducir_llm(texto, origen, destino, instrucciones,
                                 glosario, timeout=timeout, progreso=progreso)
        if r is not None:
            r['traduccion'] = limpiar_duplicaciones(r['traduccion'])
            avisos = comprobar_integridad(texto, r['traduccion'], destino,
                                          r['expresiones'])
            base.update({'estado': 'completado',
                         'traduccion': r['traduccion'],
                         'motor': 'llm', 'proveedor': 'NVIDIA Step 5',
                         'modelo_usado': _modelo_texto(),
                         'camino': 'directo',
                         'expresiones': r['expresiones'], 'notas': r['notas'],
                         'avisos': avisos, 'trozos': r.get('trozos', 1),
                         'instrucciones_aplicadas': bool(instrucciones)})
            return base
        _motivo_principal = motivo
        if motor_pedido == 'llm':
            base.update({'estado': 'fallo', 'motivo': motivo,
                         'motor': 'llm', 'proveedor': 'NVIDIA Step 5',
                         'expresiones': [], 'avisos': []})
            return base

    # ── 2) motor propio local es↔ca (Apertium): directo, sin cuota ─────────
    if motor_pedido in ('auto', 'apertium') and not clasico:
        if motor_apertium is not None and motor_apertium.cubre(origen, destino):
            trad, motivo, info = motor_apertium.traducir(texto, origen,
                                                         destino)
            if trad:
                trad = limpiar_duplicaciones(trad)
                avisos = comprobar_integridad(texto, trad, destino)
                if _motivo_principal:
                    avisos.append(lds_i18n.t(
                        'trad_nota_degradado_local',
                        motivo=_motivo_principal, motor='Apertium'))
                avisos.append(lds_i18n.t('trad_nota_literal_apertium'))
                if info.get('arcaico_normalizado'):
                    avisos.append(lds_i18n.t('trad_nota_arcaico'))
                if info.get('anglicismos_normalizados'):
                    avisos.append(lds_i18n.t(
                        'trad_nota_anglicismos',
                        n=info['anglicismos_normalizados']))
                if info.get('desconocidas'):
                    avisos.append(lds_i18n.t(
                        'trad_aviso_desconocidas',
                        n=info['desconocidas'],
                        ejemplos=', '.join(
                            info.get('ejemplos_desconocidas') or [])))
                base.update({
                    'estado': 'completado', 'traduccion': trad,
                    'motor': 'apertium',
                    'proveedor': 'Apertium (local, sin cuota)',
                    'modelo_usado': 'apertium spa-cat',
                    'camino': info.get('camino'),
                    'segundos': info.get('segundos'),
                    'expresiones': [], 'notas': [], 'avisos': avisos,
                    'instrucciones_aplicadas': False,
                    'nota_instrucciones':
                        lds_i18n.t('trad_nota_sin_instrucciones')
                        if instrucciones else ''})
                return base
            if motor_pedido == 'apertium':
                base.update({'estado': 'fallo', 'motivo': motivo,
                             'motor': 'apertium', 'expresiones': [],
                             'avisos': []})
                return base
        elif motor_pedido == 'apertium':
            base.update({'estado': 'fallo',
                         'motivo': lds_i18n.t('trad_err_apertium_no_cubre',
                                              origen=origen,
                                              destino=destino),
                         'motor': 'apertium', 'expresiones': [],
                         'avisos': []})
            return base

    # ── 3) motor propio local (Argos): alternativa sin cuota ni red ─────────
    if motor_pedido in ('auto', 'argos') and not clasico:
        argos_ok = motor_argos is not None and motor_argos.operativo()
        if motor_pedido == 'argos' and not argos_ok:
            base.update({'estado': 'fallo',
                         'motivo': lds_i18n.t('trad_err_argos_no_operativo',
                                              detalle=motor_argos._motivo_no_operativo()
                                              if motor_argos else
                                              'módulo no disponible'),
                         'motor': 'argos', 'expresiones': [], 'avisos': []})
            return base
        if argos_ok:
            camino = motor_argos.plan_para(origen, destino)
            if camino in ('directo', 'pivote'):
                trad, motivo, info = motor_argos.traducir(texto, origen,
                                                          destino)
                if trad:
                    trad = limpiar_duplicaciones(trad)
                    avisos = comprobar_integridad(texto, trad, destino)
                    if _motivo_principal:
                        avisos.append(lds_i18n.t(
                            'trad_nota_degradado_local',
                            motivo=_motivo_principal, motor='Argos'))
                    avisos.append(lds_i18n.t('trad_nota_literal_argos'))
                    if camino == 'pivote':
                        avisos.append(lds_i18n.t('trad_nota_pivote'))
                    base.update({
                        'estado': 'completado', 'traduccion': trad,
                        'motor': 'argos',
                        'proveedor': 'Argos Translate (local, sin cuota)',
                        'modelo_usado': 'argos %s' % (
                            info.get('camino') or 'directo'),
                        'camino': info.get('camino'),
                        'segundos': info.get('segundos'),
                        'expresiones': [], 'notas': [], 'avisos': avisos,
                        'instrucciones_aplicadas': False,
                        'nota_instrucciones':
                            lds_i18n.t('trad_nota_sin_instrucciones')
                            if instrucciones else ''})
                    return base
                if motor_pedido == 'argos':
                    base.update({'estado': 'fallo', 'motivo': motivo,
                                 'motor': 'argos', 'expresiones': [],
                                 'avisos': []})
                    return base
            elif motor_pedido == 'argos':
                base.update({'estado': 'fallo',
                             'motivo': lds_i18n.t(
                                 'trad_err_argos_no_cubre',
                                 origen=origen, destino=destino),
                             'motor': 'argos', 'expresiones': [], 'avisos': []})
                return base

    # ── 4) motor gratuito externo (MyMemory): reserva con cuota ────────────
    if motor_pedido in ('auto', 'gratuito'):
        trad, nota, motivo, soportado = traducir_gratuito(texto, origen,
                                                          destino)
        if trad is not None:
            trad = limpiar_duplicaciones(trad)
            avisos = comprobar_integridad(texto, trad, destino)
            if _motivo_principal:
                avisos.append(lds_i18n.t('trad_nota_degradado',
                                         motivo=_motivo_principal))
            if clasico:
                avisos.append(lds_i18n.t('trad_aviso_clasico_gratuito'))
            base.update({'estado': 'completado', 'traduccion': trad,
                         'motor': 'gratuito',
                         'proveedor': 'MyMemory (externo, con cuota diaria)',
                         'modelo_usado': 'MyMemory',
                         'expresiones': [], 'notas': [], 'avisos': avisos,
                         'nota_truncamiento': nota,
                         'instrucciones_aplicadas': False,
                         'nota_instrucciones':
                             lds_i18n.t('trad_nota_sin_instrucciones')
                             if instrucciones else ''})
            return base
        _motivo_gratuito = motivo
    else:
        _motivo_gratuito = None

    # ── ningún motor pudo: se dice la verdad ────────────────────────────
    motivos = [m for m in (_motivo_principal, locals().get(
        '_motivo_gratuito')) if m]
    base['estado'] = 'fallo'
    base['motivo'] = '; '.join(motivos) if motivos else \
        lds_i18n.t('trad_motor_ninguno')
    base['expresiones'] = []
    base['avisos'] = []
    return base


def validar_par(origen, destino, motor_pedido='auto'):
    """Validación PREVIA (v4.0.4): ¿hay motor para este par? Devuelve
    (ok, motivo). Se llama antes de lanzar el trabajo: si el par no está
    cubierto se avisa AL INSTANTE, no tras minutos de espera."""
    clasico = origen in CLASICAS or destino in CLASICAS
    if motor_pedido == 'llm':
        return (True, '') if llm_disponible() else (
            False, 'sin clave de proveedor configurada')
    if motor_pedido == 'apertium':
        if clasico or motor_apertium is None or \
                not motor_apertium.cubre(origen, destino):
            return False, lds_i18n.t('trad_err_apertium_no_cubre',
                                     origen=origen, destino=destino)
        return True, ''
    if motor_pedido == 'argos':
        if clasico or motor_argos is None or not motor_argos.operativo() \
                or motor_argos.plan_para(origen, destino) not in ('directo', 'pivote'):
            return False, lds_i18n.t('trad_err_argos_no_cubre',
                                     origen=origen, destino=destino)
        return True, ''
    if motor_pedido == 'gratuito':
        _t, _n, motivo, soportado = traducir_gratuito('', origen, destino)
        return (True, '') if soportado else (False, motivo)
    # auto: LLM, o Argos, o MyMemory; si ninguno cubre, aviso inmediato
    if llm_disponible():
        return True, ''
    if not clasico and motor_apertium is not None and \
            motor_apertium.cubre(origen, destino):
        return True, ''
    if not clasico and motor_argos is not None and motor_argos.operativo() \
            and motor_argos.plan_para(origen, destino) in ('directo', 'pivote'):
        return True, ''
    _t, _n, motivo, soportado = traducir_gratuito('', origen, destino)
    return (True, '') if soportado else (False, motivo)


def resumen_motor(origen='auto', destino='en', instrucciones=''):
    """Para la interfaz: qué motor se usaría y qué idiomas hay."""
    motor, etiqueta = motor_para(origen, destino, instrucciones)
    return {'motor': motor, 'etiqueta': etiqueta,
            'llm_disponible': llm_disponible(),
            'apertium': (motor_apertium.resumen()
                         if motor_apertium is not None
                         else {'operativo': False}),
            'modernos': sorted(MODERNOS), 'clasicas': sorted(CLASICAS),
            'idiomas': {c: d for c, d in IDIOMAS.items()},
            'variantes': VARIANTES}


def traducir_prompt_generador(prompt):
    """Traduce el prompt del generador de imágenes al inglés.

    v3.20.17 · el generador gratuito (Pollinations) no entiende catalán ni
    español: con el prompt original devuelve una imagen de catálogo que no
    tiene nada que ver (medido por el propietario: pidió «una nena menjant un
    gelat i la cara bruta» y recibió una escena genérica). La cadena de IA
    propia es la primera opción, pero depende del router local: si está caído,
    se cae a **MyMemory**, que es gratuito, sin clave y con cuota amplia.

    v3.20.23 · corregido el `NameError` de `_es_ingles` (auditoría v3.20.21): la
    heurística vive ahora en `prompt_idioma` y se importa aquí. Además, si el
    motor devuelve **el mismo texto** que se le dio, no se acepta como
    traducción: se devuelve el original con la nota de que no se pudo traducir.

    Devuelve (texto, nota) con lo que se usó. Si no se puede traducir, devuelve
    el original y la nota lo dice: nunca se inventa una traducción.
    """
    if not prompt or _es_ingles(prompt):
        return prompt, ''
    # Dos intentos, el honesto primero: es→en y, si no sirve, ca→en. Un motor
    # puede responder con el MISMO texto (MyMemory traduce un par que no tiene
    # modelos y devuelve el original): eso no es una traducción, así que se
    # compara y se descarta antes de decir «traducido al inglés».
    for origen in ('es', 'ca'):
        try:
            trad, _nota, _fallo, soportado = traducir_gratuito(prompt, origen,
                                                               'en')
        except Exception:
            trad, soportado = None, False
        if soportado and trad and trad.strip() and \
                trad.strip().lower() != prompt.strip().lower():
            return trad.strip(), 'traducido al inglés'
    return prompt, 'no se pudo traducir'
