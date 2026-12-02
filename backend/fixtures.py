#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fixtures de prueba: dónde están y qué hacer si faltan (v3.20.23).

Las baterías de LibraryDS usan **documentos del propietario** como referencia
(`lds_doc20.txt`, `lds_doc_prueba.txt`, `lds_doc_4_vertices_KDP.txt`). No son
código: **nunca** viajan en los paquetes que se despliegan, así que viven fuera
del repositorio, en `~/fixtures_lds/` (procedencia en su `LEEME.txt`, documentada
en `DOCUMENTACION-TECNICA.md` §15).

## El problema que resuelve

Las baterías los leían de `/tmp/<nombre>`, pero `/tmp` es **efímero**: al limpiarlo,
`pruebas_literario` y `pruebas_cierre_correccion` morían con `FileNotFoundError`
y una tra completa, cuando el código de la aplicación estaba perfectamente. La
auditoría v3.20.21 lo contó como fallo de infraestructura de pruebas.

## Qué hace este módulo

Busca cada fixture en los dos sitios donde puede estar, por orden:

  1. `/tmp/<nombre>` — sigue funcionando para quien ya los copia allí.
  2. `~/fixtures_lds/<nombre>` — la ubicación **estable** y documentada.

Si no aparece en ninguno, `leer()` devuelve `None` y la batería debe **omitir**
esos grupos con un mensaje claro (convención `omitida=True` de
`pruebas_editorial`), no confundir la ausencia de un documento con un defecto del
código ni inventarse un texto de mentira.

Módulo hoja: no importa nada de LibraryDS, para poder usarlo desde cualquier
batería sin arrastrar dependencias.
"""
import os


DIR_FIXTURES = os.path.join(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))), "fixtures")
# Compatibilidad: las fixtures de la máquina del autor siguen funcionando
OTRAS_FIXTURES = [os.path.join(os.path.expanduser("~"), "fixtures_lds"), "/tmp"]
DIR_VOLATIL = "/tmp"


def ruta(nombre):
    """Ruta absoluta de la fixture, o None si no está en ningún sitio."""
    for base in (DIR_VOLATIL, DIR_FIXTURES) + tuple(OTRAS_FIXTURES):
        candidata = os.path.join(base, nombre)
        if os.path.exists(candidata):
            return candidata
    return None


def leer(nombre):
    """Texto de la fixture, o None si no se encuentra (sin lanzar excepción)."""
    donde = ruta(nombre)
    if not donde:
        return None
    try:
        with open(donde, encoding="utf-8") as f:
            return f.read()
    except OSError:
        return None


def mensaje_copia(*nombres):
    """Instrucción exacta para ponerlas donde las baterías las encuentran."""
    lista = " ".join(nombres)
    return ("fixture ausente (%s): cópiala con "
            "cp ~/fixtures_lds/%s /tmp/ (procedencia en ~/fixtures_lds/LEEME.txt)"
            % (lista, lista))