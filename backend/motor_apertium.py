#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Motor Apertium local para LibraryDS (v4.5.6) — es↔ca directo, 0 €.

Apertium (`apertium-spa-cat`, paquete de Debian) traduce castellano↔catalán
EN EL SERVIDOR: sin clave, sin cuota y sin red. Es el par que Argos no cubre
(no publica es→ca y su es→en es formato antiguo sin sentencepiece, así que
el pivote es→en→ca no existe) y que hasta ahora caía a MyMemory externo.

Disponibilidad comprobada, nunca supuesta: binario `apertium` en PATH y la
dirección (`spa-cat` / `cat-spa`) en `apertium -l`. Si falta, se declara.

Normalización arcaica (solo es→ca): el castellano medieval (non, nin, ca,
aquestas, luenga…) no está en el diccionario de Apertium y salía sin traducir
o mal («non» → «senar»). Cuando el texto trae marcadores arcaicos claros se
aplica un léxico cerrado de formas medievales frecuentes a su equivalente
moderno ANTES de traducir, y se declara en `info['arcaico_normalizado']`.
Sin marcadores no se toca nada: el castellano moderno pasa intacto.

Palabras desconocidas: Apertium las marca con `*`. Se cuentan, se retira la
marca del resultado (la palabra queda como estaba) y el orquestador avisa
con el número: nunca se finge que se tradujo todo.
"""

import re
import shutil
import subprocess
import time

DIRECCIONES = {('es', 'ca'): 'spa-cat', ('ca', 'es'): 'cat-spa'}

_DIRECCIONES_OK = None


def _direcciones_instaladas():
    global _DIRECCIONES_OK
    if _DIRECCIONES_OK is not None:
        return _DIRECCIONES_OK
    _DIRECCIONES_OK = set()
    binario = shutil.which('apertium')
    if binario:
        try:
            r = subprocess.run([binario, '-l'], capture_output=True,
                               text=True, timeout=15)
            for linea in r.stdout.splitlines():
                _DIRECCIONES_OK.add(linea.strip())
        except Exception:                                       # noqa: BLE001
            pass
    return _DIRECCIONES_OK


def operativo():
    return bool(_direcciones_instaladas() & set(DIRECCIONES.values()))


def cubre(origen, destino):
    direccion = DIRECCIONES.get((origen, destino))
    return bool(direccion) and direccion in _direcciones_instaladas()


def resumen():
    return {'operativo': operativo(),
            'direcciones': sorted(_direcciones_instaladas()
                                  & set(DIRECCIONES.values())),
            'motor': 'Apertium spa-cat (local, sin cuota)'}


# ── normalización de castellano arcaico (léxico cerrado) ──────────────────
# Solo se aplica si el texto trae marcadores medievales inequívocos; un texto
# moderno no se toca. Formas frecuentes en textos de los siglos XIII–XV.
_ARCAICO = {
    'non': 'no', 'nin': 'ni', 'ca': 'porque',
    'aqueste': 'este', 'aquesta': 'esta', 'aquestos': 'estos',
    'aquestas': 'estas', 'aquesto': 'esto',
    'luenga': 'larga', 'luengo': 'largo', 'luengas': 'largas',
    'luengos': 'largos',
    'home': 'hombre', 'homes': 'hombres',
    'acaesció': 'aconteció', 'acaeció': 'aconteció',
    'falló': 'halló', 'fallaron': 'hallaron',
    'fizo': 'hizo', 'fizieron': 'hicieron', 'fecho': 'hecho',
    'dixo': 'dijo', 'dixeron': 'dijeron',
    'ovo': 'hubo', 'oviese': 'hubiese',
    'maguer': 'aunque', 'otrosí': 'además', 'ansí': 'así',
    'agora': 'ahora', 'estonce': 'entonces', 'entonce': 'entonces',
    'desque': 'desde que', 'fasta': 'hasta', 'suso': 'arriba',
    'yuso': 'abajo',
}
# Marcadores que delatan texto arcaico (ninguno es castellano moderno normal).
_MARCADORES_ARCAICOS = ('non', 'nin', 'aqueste', 'aquesta', 'aquestos',
                        'aquestas', 'luenga', 'luengo', 'acaesció', 'fizo',
                        'dixo', 'maguer', 'otrosí', 'ansí', 'agora', 'fasta')
_RE_MARCADOR = re.compile(r'\b(?:%s)\b' % '|'.join(_MARCADORES_ARCAICOS),
                          re.IGNORECASE)
_RE_PALABRA = re.compile(r"[A-Za-zÀ-ÿ']+")
# Pronombre enclítico arcaico tras verbo acentuado: Respondióle → Le respondió.
_RE_ENCLITICO = re.compile(
    r'\b([A-Za-zÀ-ÿ]+(?:ó|é|í))(le|la|lo|les|las|los)\b')


def _conservar_caja(original, nuevo):
    if original[:1].isupper():
        return nuevo[:1].upper() + nuevo[1:]
    return nuevo


def normalizar_arcaico(texto):
    """(texto, aplicado): castellano medieval → moderno, léxico cerrado."""
    if not _RE_MARCADOR.search(texto):
        return texto, False

    def _enclitico(m):
        verbo, pron = m.group(1), m.group(2)
        return _conservar_caja(verbo, pron) + ' ' + verbo.lower()

    texto = _RE_ENCLITICO.sub(_enclitico, texto)

    def _sustituir(m):
        palabra = m.group(0)
        nuevo = _ARCAICO.get(palabra.lower())
        if nuevo is None:
            return palabra
        return _conservar_caja(palabra, nuevo)

    texto = _RE_PALABRA.sub(_sustituir, texto)
    # «e» copulativa arcaica entre palabras → «y» (solo con marcadores).
    texto = re.sub(r'(?<=[\w,;:]) e (?=\w)', ' y ', texto)
    texto = re.sub(r'(^|[.!?]\s+)E (?=\w)', r'\1Y ', texto, flags=re.MULTILINE)
    return texto, True



# ── normalización de anglicismos (glosario cerrado) ──────────────────────
# Apertium no conoce los anglicismos de oficina: quedan sin traducir o, peor,
# se analizan como otra palabra («call» → «callo», «quick fix» → «quick
# fijo», medido 26/12/2026). Se sustituyen por su equivalente en la lengua de
# ORIGEN antes de traducir, con artículo y género ajustados en las frases.
# Solo formas inequívocas; se declara en info['anglicismos_normalizados'].
_ANGLICISMOS = {
    ('ca', 'es'): [
        (r"un meeting", "una reunió"), (r"meeting", "reunió"),
        (r"un update", "una actualització"), (r"update", "actualització"),
        (r"del deadline", "de la data límit"), (r"deadline", "data límit"),
        (r"really", "realment"), (r"own", "propi"),
        (r"la manager", "la gerent"), (r"manager", "gerent"),
        (r"un brainstorming", "una pluja d'idees"),
        (r"brainstorming", "pluja d'idees"),
        (r"un feedback session", "una sessió de retroalimentació"),
        (r"feedback", "retroalimentació"),
        (r"els issues", "els problemes"), (r"issues", "problemes"),
        (r"pending", "pendents"), (r"overthink", "pensar massa"),
        (r"fer un push", "donar una empenta"), (r"push", "empenta"),
        (r"happy", "content"),
        (r"del lunch", "del dinar"), (r"lunch", "dinar"),
        (r"un call", "una trucada"), (r"call", "trucada"),
        (r"developers", "desenvolupadors"), (r"developer", "desenvolupador"),
        (r"working properly", "funcionant correctament"),
        (r"alguns features", "algunes funcionalitats"),
        (r"features", "funcionalitats"), (r"feature", "funcionalitat"),
        (r"deployats", "desplegades"), (r"deployat", "desplegat"),
        (r"broken", "trencats"), (r"funny", "divertit"),
        (r"under control", "sota control"),
        (r"was going on", "estava passant"),
        (r"un follow-up", "un seguiment"), (r"follow-up", "seguiment"),
        (r"un report", "un informe"), (r"report", "informe"),
        (r"user-friendly", "fàcil d'usar"),
        (r"un workaround", "una solució provisional"),
        (r"workaround", "solució provisional"),
        (r"un quick fix", "una solució ràpida"),
        (r"quick fix", "solució ràpida"),
        (r"posar-nos les piles", "espavilar-nos"),
        (r"posar-vos les piles", "espavilar-vos"),
        (r"posar-se les piles", "espavilar-se"),
    ],
    ('es', 'ca'): [
        (r"un meeting", "una reunión"), (r"meeting", "reunión"),
        (r"un update", "una actualización"), (r"update", "actualización"),
        (r"del deadline", "de la fecha límite"), (r"deadline", "fecha límite"),
        (r"really", "realmente"), (r"own", "propio"),
        (r"la manager", "la gerente"), (r"manager", "gerente"),
        (r"un brainstorming", "una lluvia de ideas"),
        (r"brainstorming", "lluvia de ideas"),
        (r"un feedback session", "una sesión de retroalimentación"),
        (r"feedback", "retroalimentación"),
        (r"los issues", "los problemas"), (r"issues", "problemas"),
        (r"pending", "pendientes"), (r"overthink", "pensar demasiado"),
        (r"hacer un push", "dar un empujón"), (r"push", "empujón"),
        (r"happy", "contento"),
        (r"del lunch", "de la comida"), (r"lunch", "comida"),
        (r"un call", "una llamada"), (r"call", "llamada"),
        (r"developers", "desarrolladores"), (r"developer", "desarrollador"),
        (r"working properly", "funcionando correctamente"),
        (r"algunos features", "algunas funcionalidades"),
        (r"features", "funcionalidades"), (r"feature", "funcionalidad"),
        (r"deployados", "desplegadas"), (r"deployado", "desplegado"),
        (r"broken", "rotos"), (r"funny", "divertido"),
        (r"under control", "bajo control"),
        (r"was going on", "estaba pasando"),
        (r"un follow-up", "un seguimiento"), (r"follow-up", "seguimiento"),
        (r"un report", "un informe"), (r"report", "informe"),
        (r"user-friendly", "fácil de usar"),
        (r"un workaround", "una solución provisional"),
        (r"workaround", "solución provisional"),
        (r"un quick fix", "una solución rápida"),
        (r"quick fix", "solución rápida"),
    ],
}


def normalizar_anglicismos(texto, origen, destino):
    """(texto, n): anglicismos de oficina → equivalente en origen."""
    reglas = _ANGLICISMOS.get((origen, destino)) or []
    n = 0
    for patron, reemplazo in reglas:
        def _sust(m, reemplazo=reemplazo):
            return _conservar_caja(m.group(0), reemplazo)
        texto, hechos = re.subn(r'\b(?:%s)\b' % patron, _sust, texto,
                                flags=re.IGNORECASE)
        n += hechos
    return texto, n

_RE_DESCONOCIDA = re.compile(r'\*([A-Za-zÀ-ÿ][\wÀ-ÿ\'-]*)')


def traducir(texto, origen, destino):
    """Traduce con Apertium local. Devuelve (traduccion, motivo, info)."""
    direccion = DIRECCIONES.get((origen, destino))
    if not direccion:
        return None, ('Apertium local solo cubre es↔ca, no %s→%s'
                      % (origen, destino)), {}
    if not cubre(origen, destino):
        return None, ('Apertium no está operativo en el servidor '
                      '(falta el binario o el par spa-cat)'), {}
    arcaico = False
    entrada = texto
    if (origen, destino) == ('es', 'ca'):
        entrada, arcaico = normalizar_arcaico(texto)
    entrada, anglicismos = normalizar_anglicismos(entrada, origen, destino)
    t0 = time.time()
    # Timeout acotado por tamaño: un libro entero no debe colgar el worker,
    # pero Apertium es rápido (~0,25 s por página en la VPS).
    timeout = min(240, 30 + len(texto) // 2000)
    try:
        r = subprocess.run(['apertium', direccion], input=entrada,
                           capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return None, 'Apertium local agotó el tiempo de espera', {}
    except Exception as e:                                      # noqa: BLE001
        return None, '%s: %s' % (type(e).__name__, e), {}
    if r.returncode != 0 or not r.stdout.strip():
        detalle = (r.stderr or '').strip().splitlines()
        return None, ('Apertium local falló: %s'
                      % (detalle[0][:120] if detalle else 'sin salida')), {}
    salida = r.stdout
    desconocidas = _RE_DESCONOCIDA.findall(salida)
    salida = _RE_DESCONOCIDA.sub(r'\1', salida).strip()
    if not salida:
        return None, 'Apertium local devolvió una traducción vacía', {}
    return salida, '', {'camino': 'directo',
                        'segundos': round(time.time() - t0, 2),
                        'desconocidas': len(desconocidas),
                        'ejemplos_desconocidas': desconocidas[:8],
                        'arcaico_normalizado': arcaico,
                        'anglicismos_normalizados': anglicismos}


if __name__ == '__main__':
    import json
    print(json.dumps(resumen(), ensure_ascii=False, indent=2))
