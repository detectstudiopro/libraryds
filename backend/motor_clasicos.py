#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Motores de lenguas clásicas RECUPERADOS de DetectStudio (v3.15.1).

Antecedente recuperado (investigado, no inventado):
  · `~/DetectStudio/motores/motor_clasicos.py` — motor de análisis morfológico
    para latín y griego usado por el detector de palabras de DetectStudio.
  · `~/DetectStudio/motores/morpheus_src/` — Morpheus Perseids (análisis
    morfológico de griego antiguo y latín, proyecto Perseus/Alpheios) con el
    binario compilado para macOS y las fuentes para Linux.
  · `open_words` — analizador morfológico de latín en Python puro (diccionario
    de Whitaker), usado por el mismo motor.

QUÉ ES ESTE MOTOR (y qué no es):
  · ES un analizador morfológico: dada una palabra, devuelve sus análisis
    posibles (lema, categoría, caso, tiempo…).
  · NO es un traductor automático: no produce texto en lengua moderna.
  · En LibraryDS se usa como EVIDENCIA: el análisis morfológico se pasa al
    motor contextual (LLM) para que traduzca con la gramática delante, y se
    muestra en la interfaz para que el usuario vea qué se ha analizado.

Disponibilidad (honesta, comprobada en código):
  · Latín (open_words): Python puro, 64 MB de diccionario. Si está instalado
    (LDS_OPEN_WORDS o <LDS_DATOS>/recursos/open_words), funciona también en
    OuiHeberg.
  · Griego (Morpheus): binario compilado + stemlib. El binario recuperado es
    de macOS; para Linux hay que compilar las fuentes (makefile incluido). Sin
    binario para la plataforma, el módulo lo indica y degrada.
  · `betacode` (conversión Unicode↔beta code para Morpheus): Python puro,
    viable en OuiHeberg.
"""
import os
import shutil
import sys
import subprocess
import time
from pathlib import Path

# ── localización de recursos ──────────────────────────────────────────────
_DIR_DATOS = os.environ.get('LDS_DATOS') or os.path.dirname(
    os.path.abspath(__file__))
_DIR_PAQ = os.path.dirname(os.path.abspath(__file__))

_CANDIDATOS_OPEN_WORDS = [
    os.environ.get('LDS_OPEN_WORDS', ''),
    os.path.join(_DIR_DATOS, 'recursos', 'open_words'),
    os.path.join(_DIR_PAQ, 'terceros', 'open_words'),
    str(Path.home() / 'DetectStudio' / 'open_words'),
]
_CANDIDATOS_MORPHEUS = [
    os.environ.get('LDS_MORPHEUS', ''),
    os.path.join(_DIR_DATOS, 'recursos', 'morpheus'),
    os.path.join(_DIR_PAQ, 'terceros', 'morpheus'),
    str(Path.home() / 'DetectStudio' / 'motores' / 'morpheus_src'),
]

_ESTADO = {}


def _ruta_valida(candidatos, prueba):
    for ruta in candidatos:
        if ruta and os.path.isdir(ruta) and prueba(ruta):
            return ruta
    return None


def _prueba_open_words(ruta):
    return os.path.isfile(os.path.join(ruta, 'parse.py')) and \
        os.path.isdir(os.path.join(ruta, 'data'))


def _prueba_morpheus(ruta):
    # binario ya compilado (macOS o Linux) o fuentes para compilarlo
    if os.path.isfile(os.path.join(ruta, 'src', 'anal', 'morpheus')):
        return True
    if os.path.isfile(os.path.join(ruta, 'src', 'anal', 'morpheus.c')):
        return True
    return False


def estado():
    """Disponibilidad real de cada motor (diagnóstico honesto)."""
    if not _ESTADO:
        _ESTADO['open_words'] = _ruta_valida(_CANDIDATOS_OPEN_WORDS,
                                             _prueba_open_words)
        _ESTADO['morpheus'] = _ruta_valida(_CANDIDATOS_MORPHEUS,
                                           _prueba_morpheus)
        try:
            import betacode                                          # noqa
            _ESTADO['betacode'] = True
            _ESTADO['betacode_origen'] = 'instalado'
        except Exception:
            # Respaldo: copia vendorizada en backend/terceros/betacode
            # (Python puro, 32 KB). Se carga por RUTA DE FICHERO (no por
            # nombre) para que funcione aunque el paquete no esté instalado
            # en el entorno: el análisis de griego solo depende de los
            # ficheros del proyecto.
            _ruta_terceros = os.path.join(
                os.path.dirname(os.path.abspath(__file__)), 'terceros')
            _pkg = os.path.join(_ruta_terceros, 'betacode')
            _ESTADO['betacode'] = False
            _ESTADO['betacode_origen'] = None
            if os.path.isfile(os.path.join(_pkg, '__init__.py')):
                try:
                    import importlib.util
                    _spec = importlib.util.spec_from_file_location(
                        'betacode', os.path.join(_pkg, '__init__.py'),
                        submodule_search_locations=[_pkg])
                    _mod = importlib.util.module_from_spec(_spec)
                    sys.modules['betacode'] = _mod
                    _spec.loader.exec_module(_mod)
                    _ESTADO['betacode'] = True
                    _ESTADO['betacode_origen'] = 'vendorizado'
                except Exception:
                    sys.modules.pop('betacode', None)
        _ESTADO['binario_morpheus'] = None
        if _ESTADO['morpheus']:
            binario = os.path.join(_ESTADO['morpheus'], 'src', 'anal',
                                   'morpheus')
            if os.path.isfile(binario) and os.access(binario, os.X_OK):
                _ESTADO['binario_morpheus'] = binario
    return _ESTADO


def disponible_latin():
    return bool(estado()['open_words'])


def disponible_griego():
    """Griego: hace falta el binario ejecutable EN ESTA plataforma."""
    return bool(estado()['binario_morpheus'])


# ── LATÍN ─────────────────────────────────────────────────────────────────
_parse_latino = None
_cache_latino = {}
# Presupuesto: el analizador latino (Whitaker's Words) tarda ~20 s por palabra
# en el primer análisis. Evidencia morfológica útil no necesita el documento
# entero: se analiza una MUESTRA con tope de tiempo y se cachea por palabra.
_LATIN_MAX_PALABRAS = 6
_LATIN_PRESUPUESTO_S = 20.0


def _cargar_latin():
    global _parse_latino
    if _parse_latino is not None:
        return _parse_latino
    ruta = estado()['open_words']
    if not ruta:
        return None
    try:
        import sys
        padre = os.path.dirname(ruta.rstrip('/'))
        if padre not in sys.path:
            sys.path.insert(0, padre)
        from open_words.parse import Parse                            # noqa
        _parse_latino = Parse()
    except Exception:
        _parse_latino = None
    return _parse_latino


# Categorías latinas en lenguaje legible (Whitaker's Words: códigos de 3 letras)
_POS_LATIN = {
    'N': 'nombre', 'V': 'verbo', 'ADJ': 'adjetivo', 'ADV': 'adverbio',
    'PREP': 'preposición', 'PRON': 'pronombre', 'CONJ': 'conjunción',
    'INTERJ': 'interjección', 'NUM': ' numeral', 'PACK': 'partícula',
    'TACKON': 'marca de frase', 'SUFFIX': 'sufijo', 'PREFIX': 'prefijo',
}


def analizar_latino(palabra, usar_cache=True):
    """Análisis morfológico de una palabra latina (open_words).

    Devuelve una lista de análisis legibles: [{'lema', 'categoria', 'detalle'}]
    o [] si la palabra no se reconoce. NO traduce: analiza.
    Con caché por palabra (el mismo análisis no se recalcula nunca).
    """
    parse = _cargar_latin()
    if parse is None:
        return []
    clave = (palabra or '').strip().lower()
    if usar_cache and clave in _cache_latino:
        return _cache_latino[clave]
    try:
        crudo = parse.parse_line(clave)
    except Exception:
        return []
    salida = []
    for entrada in (crudo or [])[:4]:
        if not isinstance(entrada, dict):
            continue
        for defi in (entrada.get('defs') or [])[:2]:
            lema = (defi.get('orth') or ['—'])[0]
            sentidos = (defi.get('senses') or [])[:2]
            for infl in (defi.get('infls') or [])[:3]:
                forma = infl.get('form') or {}
                partes = [str(v) for k, v in forma.items() if v]
                salida.append({
                    'lema': lema,
                    'categoria': _POS_LATIN.get(str(infl.get('pos', '')),
                                                str(infl.get('pos', '')) or '—'),
                    'detalle': ' · '.join(partes)[:90],
                    'sentido': '; '.join(sentidos)[:90]})
    if usar_cache:
        _cache_latino[clave] = salida
    return salida


# ── GRIEGO (Morpheus) ─────────────────────────────────────────────────────
def analizar_griego(palabra):
    """Análisis morfológico de una palabra griega (Morpheus, vía betacode).

    Morpheus devuelve una línea por análisis posible en su formato propio
    («lema categoria caso genero numero tiempo modo voz»). Se devuelve tal cual
    el resumen legible: el motor contextual lo usa como evidencia.
    """
    ruta = estado()['morpheus']
    binario = estado()['binario_morpheus']
    if not ruta or not binario:
        return []
    try:
        from betacode.conv import uni_to_beta
        beta = uni_to_beta((palabra or '').strip())
        beta = beta.replace('s1', 's')     # compatibilidad Morpheus clásico
    except Exception:
        return []
    stemlib = os.path.join(ruta, 'stemlib')
    try:
        resultado = subprocess.run(
            [binario, beta],
            env={**os.environ, 'MORPHLIB': stemlib},
            capture_output=True, text=True, timeout=10)
    except Exception:
        return []
    if resultado.returncode != 0 or not resultado.stdout.strip():
        return []
    if '<infl>' not in resultado.stdout:
        return []
    return [{'crudo': linea.strip()[:160]}
            for linea in resultado.stdout.strip().split('\n')
            if '<infl>' in linea][:6]


def analizar_texto(texto, codigo):
    """Análisis de un texto corto en una lengua clásica.

    Con presupuesto de tiempo y caché: el analizador latino tarda segundos por
    palabra, así que se analiza una MUESTRA representativa (palabras distintas
    más largas) y se devuelve lo obtenido. Si se agota el presupuesto, se dice
    cuántas se analizaron (honestidad, nunca una espera indefinida).

    Devuelve {'palabras': [{texto, analisis}], 'resumen': str, 'motor': str,
              'parcial': bool}.
    """
    t0 = time.time()
    if codigo == 'la':
        funcion, nombre = analizar_latino, 'open_words (latín)'
        presupuesto, maximo = _LATIN_PRESUPUESTO_S, _LATIN_MAX_PALABRAS
    elif codigo in ('el', 'grc'):
        funcion, nombre = analizar_griego, 'Morpheus (griego)'
        presupuesto, maximo = 10.0, 30
    else:
        return {'palabras': [], 'resumen': '', 'motor': '', 'parcial': False}
    # Muestra: palabras DISTINTAS ordenadas por frecuencia (las que más
    # aparecen son las que sostienen el texto) y luego por longitud.
    from collections import Counter
    limpias = [p.strip('.,;:()"\'-«»').lower() for p in (texto or '').split()]
    freq = Counter(p for p in limpias if len(p) >= 3)
    muestra = []
    for palabra, _n in sorted(freq.items(),
                              key=lambda kv: (-kv[1], -len(kv[0])))[:maximo]:
        original = next((w for w in (texto or '').split()
                         if w.strip('.,;:()"\'-«»').lower() == palabra), palabra)
        muestra.append(original)
    salida, con_analisis, parcial = [], 0, False
    for p in muestra:
        if time.time() - t0 > presupuesto:
            parcial = True
            break
        a = funcion(p)
        if a:
            con_analisis += 1
        salida.append({'texto': p, 'analisis': a})
    if not muestra:
        return {'palabras': [], 'resumen': '', 'motor': '', 'parcial': False}
    motor = nombre if (con_analisis and (disponible_latin() if codigo == 'la'
                                         else disponible_griego())) else ''
    resumen = ('%d de %d palabras con análisis morfológico (%s)%s'
               % (con_analisis, len(muestra), nombre,
                  ' — análisis parcial por presupuesto de tiempo'
                  if parcial else '')) if motor else \
              ('análisis morfológico no disponible para %s' % codigo)
    return {'palabras': salida, 'resumen': resumen, 'motor': motor,
            'parcial': parcial}


def instrucciones_desde_analisis(analisis):
    """Convierte el análisis morfológico en notas para el motor contextual.

    El LLM recibe los lemas y categorías como evidencia: así respeta la
    declinación y el tiempo verbal en lugar de traducir palabra por palabra.
    """
    if not analisis or not analisis.get('palabras'):
        return ''
    lemas, categorias = [], []
    for p in analisis['palabras']:
        for a in p.get('analisis') or []:
            if a.get('lema') and a['lema'] != '—':
                lemas.append(a['lema'])
            if a.get('categoria'):
                categorias.append(a['categoria'])
    if not lemas:
        return ''
    parte = ('Análisis morfológico del original (respétalo): lemas '
             + ', '.join(dict.fromkeys(lemas)[:12] if False else
                         list(dict.fromkeys(lemas))[:12]))
    if categorias:
        parte += '; categorías ' + ', '.join(
            list(dict.fromkeys(categorias))[:6])
    return parte + '.\n'


if __name__ == '__main__':
    print('  estado:', estado())
    for palabra in ('puella', 'puellae', 'amaverunt', 'sunt'):
        print('  la %-10s →' % palabra, analizar_latino(palabra)[:2])
    for palabra in ('ἄνθρωπος', 'λόγος'):
        print('  el %-10s →' % palabra, analizar_griego(palabra)[:1])
