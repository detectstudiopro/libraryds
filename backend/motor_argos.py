#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Motor Argos Translate para LibraryDS (v3.15.2) — propio, gratuito, local.

Argos Translate ejecuta la traducción EN EL SERVIDOR con modelos descargados:
sin clave, sin cuota por petición y sin depender del Mac. Es el motor propio
que la arquitectura prioriza cuando está operativo.

### Por qué esta implementación no usa stanza ni torch (v3.15.2)

La biblioteca `argostranslate` (comprobado en su código fuente) construye
**siempre** una `stanza.Pipeline` parasegmentar el texto, y `stanza` depende de
`torch` (varios GB): inviable en un alojamiento Python compartido. Los modelos
de Argos, en cambio, son de **CTranslate2 + SentencePiece**, ambos ligeros y con
ruedas publicadas para Linux x86_64 / Python 3.13.

Esta implementación usa directamente `ctranslate2` + `sentencepiece` con los
mismos ficheros del paquete Argos (`model/`, `sentencepiece.model`) y segmenta
las frases con la capa lingüística del proyecto (`idiomas`), que es la misma que
usan Corrección y Traducción. Resultado: **motor propio real, sin torch, sin
stanza y sin cuota**.

Disponibilidad (comprobada, nunca supuesta):
  · `ctranslate2` y `sentencepiece` instalados (ruedas ligeras).
  · al menos un par de idiomas instalado en `<LDS_DATOS>/modelos_argos/`.
Si falta algo, `operativo()` devuelve False con el motivo exacto.
"""

import io
import json
import os
import re
import threading
import time
import urllib.request
import zipfile

# ── rutas de modelos (persistentes, fuera del código) ─────────────────────
_DIR_DATOS = os.environ.get('LDS_DATOS') or os.path.dirname(
    os.path.abspath(__file__))
DIR_MODELOS = os.environ.get(
    'LDS_ARGOS_MODELOS') or os.path.join(_DIR_DATOS, 'modelos_argos')
INDICE_ARGOS = ('https://raw.githubusercontent.com/argosopentech/'
                'argospm-index/main/index.json')
PIVOTE = 'en'          # inglés como lengua intermedia cuando no hay par directo
# Descarga bajo demanda: se puede desactivar con LDS_ARGOS_DESCARGA=0.
DESCARGA_PERMITIDA = os.environ.get('LDS_ARGOS_DESCARGA', '1') != '0'
# Tope de disco para los modelos descargados (los paquetes pesan decenas de MB).
TOPE_DISCO_MB = int(os.environ.get('LDS_ARGOS_TOPE_MB', '1200'))

_CANDADO = threading.Lock()
_ESTADO = {}
_TRADUCTORES = {}      # (origen, destino) -> traductor cargado
_LENGUAS = {}          # codigo -> {'traducciones': [...]}

# Segmentación de frases: la misma que usa el proyecto (idiomas._frase). No se
# inventa una propia: es la capa lingüística común.
_RE_FRASE = re.compile(r'[^.!?…。！？]+[.!?…。！？]*[\s\n]*', re.UNICODE)


# ── disponibilidad real ───────────────────────────────────────────────────
def _libs_disponibles():
    try:
        import ctranslate2                                          # noqa
        import sentencepiece                                       # noqa
        return True, ''
    except Exception as e:                                          # noqa
        return False, '%s: %s' % (type(e).__name__, e)


def _pares_instalados():
    """Pares utilizables y pares en formato antiguo.

    Devuelve (utilizables, antiguos):
      · utilizables: tienen `model/` + `sentencepiece.model` (formato actual,
        el que traduce este motor).
      · antiguos: tienen `model/` + `bpe.model` (formato OpenNMT antiguo, que
        requiere otro tokenizador). Se detectan y se DECLARAN: no se finge que
        traducen.
    """
    utiles, antiguos = [], []
    if not os.path.isdir(DIR_MODELOS):
        return utiles, antiguos
    for raiz, dirs, _ficheros in os.walk(DIR_MODELOS):
        for d in dirs:
            ruta = os.path.join(raiz, d)
            if not os.path.isfile(os.path.join(ruta, 'model', 'model.bin')):
                continue
            origen, destino = _codigos_de(ruta, d)
            if not (origen and destino):
                continue
            if os.path.isfile(os.path.join(ruta, 'sentencepiece.model')):
                if (origen, destino) not in utiles:
                    utiles.append((origen, destino))
            else:
                if (origen, destino) not in antiguos:
                    antiguos.append((origen, destino))
    return utiles, antiguos


def _codigos_de(ruta, nombre):
    """Códigos del par: primero metadata.json, luego el nombre de carpeta."""
    meta = os.path.join(ruta, 'metadata.json')
    if os.path.isfile(meta):
        try:
            with io.open(meta, encoding='utf-8') as f:
                m = json.load(f)
            if m.get('from_code') and m.get('to_code'):
                return m['from_code'], m['to_code']
        except Exception:
            pass
    mm = re.match(r'translate-([a-z]+)_([a-z]+)', nombre) or \
        re.match(r'([a-z]+)_([a-z]+)', nombre)
    return (mm.group(1), mm.group(2)) if mm else (None, None)


def estado():
    """Disponibilidad real del motor, comprobada (no supuesta)."""
    if _ESTADO:
        return _ESTADO
    with _CANDADO:
        if _ESTADO:
            return _ESTADO
        libs, detalle_libs = _libs_disponibles()
        utiles, antiguos = _pares_instalados()
        info = {'libs': libs, 'detalle_libs': detalle_libs,
                'pares': utiles, 'pares_antiguos': antiguos,
                'descarga_permitida': DESCARGA_PERMITIDA,
                'directorio_modelos': DIR_MODELOS,
                'motor': 'ctranslate2 + sentencepiece (sin stanza ni torch)'}
        _ESTADO.update(info)
        return _ESTADO


def operativo():
    e = estado()
    return e['libs'] and bool(e['pares'])


def disponible_par(origen, destino):
    if not operativo():
        return False
    return (origen, destino) in [tuple(p) for p in estado()['pares']]


def _refrescar():
    _ESTADO.clear()
    _TRADUCTORES.clear()
    _LENGUAS.clear()


# ── instalación bajo demanda ──────────────────────────────────────────────
def indice():
    """Índice público de paquetes de Argos (o None si no hay red)."""
    try:
        with urllib.request.urlopen(INDICE_ARGOS, timeout=25) as r:
            return json.loads(r.read().decode())
    except Exception:
        return None


def paquete_existe(origen, destino):
    """Existe paquete publicada para ese par (aunque no esté instalada)."""
    idx = indice()
    if not idx:
        return None
    return any(p.get('from_code') == origen and p.get('to_code') == destino
               for p in idx)


def _espacio_usado_mb():
    total = 0
    for raiz, _dirs, ficheros in os.walk(DIR_MODELOS):
        for f in ficheros:
            try:
                total += os.path.getsize(os.path.join(raiz, f))
            except Exception:
                pass
    return total / 1048576


def instalar_par(origen, destino, descartar_stanza=True):
    """Descarga e instala un par. Devuelve (ok, motivo).

    `descartar_stanza`: los recursos de stanza no se usan (esta implementación
    segmenta con la capa del proyecto); descartarlos ahorra disco.
    """
    if not estado()['libs']:
        return False, 'faltan ctranslate2 o sentencepiece'
    if not DESCARGA_PERMITIDA:
        return False, 'descarga desactivada (LDS_ARGOS_DESCARGA=0)'
    idx = indice()
    if not idx:
        return False, 'sin acceso al índice de Argos'
    paquete = next((p for p in idx if p.get('from_code') == origen
                    and p.get('to_code') == destino), None)
    if not paquete:
        return False, 'Argos no publica el par %s→%s' % (origen, destino)
    try:
        os.makedirs(DIR_MODELOS, exist_ok=True)
        import tempfile
        fd, tmp = tempfile.mkstemp(suffix='.argosmodel')
        os.close(fd)
        req = urllib.request.Request(paquete['links'][0],
                                     headers={'User-Agent':
                                              'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=600) as resp, \
                open(tmp, 'wb') as f:
            f.write(resp.read())
        destino_dir = os.path.join(
            DIR_MODELOS, paquete.get('code') or
            'translate-%s_%s-%s' % (origen, destino,
                                    paquete.get('package_version', '1')))
        if _espacio_usado_mb() > TOPE_DISCO_MB:
            os.unlink(tmp)
            return False, ('se alcanzó el tope de disco de modelos (%d MB); '
                           'borra alguno de %s' % (TOPE_DISCO_MB, DIR_MODELOS))
        with zipfile.ZipFile(tmp) as z:
            os.makedirs(destino_dir, exist_ok=True)
            for miembro in z.namelist():
                if descartar_stanza and miembro.startswith(
                        ('translate', destino_dir.split('/')[-1])) and \
                        '/stanza/' in miembro:
                    continue
                if descartar_stanza and '/stanza/' in miembro:
                    continue
                z.extract(miembro, destino_dir)
        os.unlink(tmp)
        _refrescar()
        return True, 'instalado %s→%s en %s' % (origen, destino, destino_dir)
    except Exception as e:                                          # noqa
        return False, '%s: %s' % (type(e).__name__, e)


# ── traducción con ctranslate2 + sentencepiece ────────────────────────────
def _cargar_traductor(origen, destino):
    clave = (origen, destino)
    if clave in _TRADUCTORES:
        return _TRADUCTORES[clave]
    import ctranslate2
    import sentencepiece
    # buscar el par con el mismo recorrido que _pares_instalados
    for raiz, dirs, _f in os.walk(DIR_MODELOS):
        for d in dirs:
            ruta = os.path.join(raiz, d)
            modelo = os.path.join(ruta, 'model', 'model.bin')
            sp = os.path.join(ruta, 'sentencepiece.model')
            if not (os.path.isfile(modelo) and os.path.isfile(sp)):
                continue
            if _codigos_de(ruta, d) != clave:
                continue
            traductor = ctranslate2.Translator(os.path.join(ruta, 'model'))
            sp_processor = sentencepiece.SentencePieceProcessor(model_file=sp)
            _TRADUCTORES[clave] = (traductor, sp_processor)
            return _TRADUCTORES[clave]
    return None


def _codigos_de(ruta, nombre):
    meta = os.path.join(ruta, 'metadata.json')
    if os.path.isfile(meta):
        try:
            with io.open(meta, encoding='utf-8') as f:
                m = json.load(f)
            if m.get('from_code') and m.get('to_code'):
                return m['from_code'], m['to_code']
        except Exception:
            pass
    mm = re.match(r'translate-([a-z]+)_([a-z]+)', nombre) or \
        re.match(r'([a-z]+)_([a-z]+)', nombre)
    return (mm.group(1), mm.group(2)) if mm else (None, None)


def _traducir_texto(texto, origen, destino):
    """Traduce con el par instalado. Devuelve (traduccion, motivo, info)."""
    cargado = _cargar_traductor(origen, destino)
    if cargado is None:
        return None, 'par %s→%s no instalado en %s' % (origen, destino,
                                                       DIR_MODELOS), {}
    traductor, sp = cargado
    t0 = time.time()
    frases = [f.strip() for f in _RE_FRASE.findall(texto) if f.strip()] or \
        [texto]
    salida = []
    try:
        for i in range(0, len(frases), 32):        # lotes: memoria acotada
            lote = frases[i:i + 32]
            tokenizado = [sp.encode(f, out_type=str) for f in lote]
            resultado = traductor.translate_batch(tokenizado)
            for hipotesis in resultado:
                tokens = hipotesis[0]['tokens']
                detok = ''.join(tokens).replace('▁', ' ').strip()
                salida.append(detok)
    except Exception as e:                                          # noqa
        return None, '%s: %s' % (type(e).__name__, e), {}
    traduccion = ' '.join(salida).strip()
    if not traduccion:
        return None, 'el motor local devolvió una traducción vacía', {}
    return traduccion, '', {'camino': 'directo',
                            'segundos': round(time.time() - t0, 2),
                            'frases': len(frases)}


def plan_para(origen, destino):
    """Cómo traduciría este motor el par: directo / pivote / no cubierto."""
    if not operativo():
        return 'no_operativo'
    if disponible_par(origen, destino):
        return 'directo'
    if origen != PIVOTE and destino != PIVOTE and \
            disponible_par(origen, PIVOTE) and disponible_par(PIVOTE, destino):
        return 'pivote'
    return 'no_cubierto'


def traducir(texto, origen, destino):
    """Traduce con el motor local. Devuelve (traduccion, motivo, info)."""
    if not operativo():
        return None, _motivo_no_operativo(), {}
    if origen == destino:
        return texto, '', {'camino': 'identidad', 'segundos': 0.0}
    if disponible_par(origen, destino):
        return _traducir_texto(texto, origen, destino)
    if origen != PIVOTE and destino != PIVOTE and \
            disponible_par(origen, PIVOTE) and \
            disponible_par(PIVOTE, destino):
        intermedio, motivo, _i = _traducir_texto(texto, origen, PIVOTE)
        if intermedio is None:
            return None, 'fallo al traducir al inglés intermedio: %s' % motivo, {}
        return _traducir_texto(intermedio, PIVOTE, destino)
    return None, ('el motor local no tiene instalado el par %s→%s '
                  '(ni el pivote por %s)' % (origen, destino, PIVOTE)), {}


def _motivo_no_operativo():
    e = estado()
    if not e['libs']:
        return ('motor local no operativo: faltan las librerías (%s). '
                'Instala ctranslate2 y sentencepiece (ruedas ligeras, sin '
                'torch).' % e['detalle_libs'])
    return ('motor local no operativo: no hay ningún par de idiomas '
            'instalado en %s' % e['directorio_modelos'])


def resumen():
    """Para la interfaz: estado, pares instalados y si puede descargar."""
    e = estado()
    return {'operativo': operativo(), 'libs': e['libs'],
            'detalle_libs': e['detalle_libs'],
            'pares_instalados': ['%s→%s' % p for p in e['pares']][:40],
            'pares_formato_antiguo': ['%s→%s' % p
                                      for p in e.get('pares_antiguos', [])][:40],
            'descarga_permitida': DESCARGA_PERMITIDA,
            'directorio_modelos': DIR_MODELOS,
            'motor': e['motor'],
            'tope_disco_mb': TOPE_DISCO_MB,
            'espacio_usado_mb': round(_espacio_usado_mb(), 1)}


if __name__ == '__main__':
    print(json.dumps(resumen(), ensure_ascii=False, indent=2))
