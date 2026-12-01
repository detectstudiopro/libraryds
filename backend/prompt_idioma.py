#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""¿Un prompt del generador de imágenes ya está en inglés? (v3.20.23)

Módulo **hoja**: no importa nada de LibraryDS, solo la biblioteca estándar. Así
pueden usarlo `app.py` y `traductor.py` sin que ninguno dependa del otro
(`app` importa `traductor`, nunca al revés).

## Por qué existe este fichero

La heurística nació en `app.py` como `_es_ingles` (v3.20.3): los generadores
gratuitos de imágenes ignoran los prompts en catalán o español y devuelven una
imagen de catálogo. `traductor.traducir_prompt_generador()` la necesitaba para
decidir si un prompt ya estaba en inglés, pero la llamaba sin importarla, así que
`NameError: name '_es_ingles' is not defined` dejaba `POST /imagen/generar` en
**HTTP 500** en cuanto el prompt llegaba en inglés o la nota de traducción
quedaba vacía (auditoría v3.20.21, fallo real único, crítico).

La corrección no es copiar la función en otro sitio (duplicar una heurística que
luego se puede desincronizar) ni importar `app` desde `traductor` (dependencia
circular, porque `app` ya importa `traductor`), sino sacarla a un módulo propio
que ambos usen.

Uso:
    import prompt_idioma
    prompt_idioma.es_ingles("a boy with an ice pop")   # True
"""


def es_ingles(texto):
    """Heurística barata: ¿el texto parece inglés?

    Devuelve True solo cuando las pistas inglesas superan a las románicas; con
    empate o sin señal devuelve False, porque lo contrario trataría como
    «ya traducido» un texto que no lo está. No es un detector de idioma
    completo: solo separa «inglés» de «español/catalán», que es lo que el
    generador de imágenes necesita.
    """
    if not texto:
        return False
    bajo = texto.lower()
    pistas_no_ingles = (' amb ', ' i ', ' el ', ' la ', ' de ', ' que ', ' un ',
                        ' una ', ' els ', ' les ', ' per ', ' amb', ' nen', 'nena',
                        ' niño', 'niña', 'con ', 'para ', 'los ', 'las ')
    pistas_ingles = (' the ', ' a ', ' with ', ' and ', ' of ', 'boy', 'girl',
                     ' child', ' holding', ' wearing')
    no_ingles = sum(1 for p in pistas_no_ingles if p in bajo)
    ingles = sum(1 for p in pistas_ingles if p in bajo)
    return ingles > no_ingles