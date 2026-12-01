# -*- coding: utf-8 -*-
"""Comparación de textos (v3.19.0).

Diferencia real línea a línea usando `difflib` de la biblioteca estándar: no es
una comparación de ficheros binarios ni un resumen inventado. Devuelve las
líneas iguales, añadidas y quitadas, con su posición, para poder mostrarlas.

Se usa para comparar versiones de un capítulo y para el comparador de
documentos. No modifica nada.
"""

import difflib


def comparar(antes, despues, agrupar=True):
    """Devuelve el diff entre dos textos.

    `agrupar=True` une líneas contiguas del mismo tipo en un solo bloque, para
    que la interfaz no pinte cientos de filas de un cambio largo.
    """
    lineas_a = str(antes or "").splitlines()
    lineas_b = str(despues or "").splitlines()
    salida = []
    añadidas = quitadas = iguales = 0
    for etiqueta, i1, i2, j1, j2 in difflib.SequenceMatcher(
            a=lineas_a, b=lineas_b, autojunk=False).get_opcodes():
        if etiqueta == "equal":
            for k in range(i1, i2):
                salida.append({"tipo": "igual", "texto": lineas_a[k],
                               "pos_antes": i1 + k, "pos_despues": j1 + k})
                iguales += 1
        elif etiqueta == "delete":
            for k in range(i1, i2):
                salida.append({"tipo": "quitado", "texto": lineas_a[k],
                               "pos_antes": i1 + k, "pos_despues": None})
                quitadas += 1
        elif etiqueta == "insert":
            for k in range(j1, j2):
                salida.append({"tipo": "añadido", "texto": lineas_b[k],
                               "pos_antes": None, "pos_despues": j1 + k})
                añadidas += 1
        else:  # replace
            for k in range(i1, i2):
                salida.append({"tipo": "quitado", "texto": lineas_a[k],
                               "pos_antes": i1 + k, "pos_despues": None})
                quitadas += 1
            for k in range(j1, j2):
                salida.append({"tipo": "añadido", "texto": lineas_b[k],
                               "pos_antes": None, "pos_despues": j1 + k})
                añadidas += 1
    if agrupar:
        salida = _agrupar(salida)
    return {
        "bloques": salida[:400],
        "resumen": {"añadidas": añadidas, "quitadas": quitadas,
                    "iguales": iguales,
                    "cambio": (añadidas + quitadas) > 0},
    }


def _agrupar(lineas):
    """Une líneas contiguas del mismo tipo en un bloque con varias líneas."""
    salida = []
    for l in lineas:
        if salida and salida[-1]["tipo"] == l["tipo"]:
            salida[-1]["texto"] += "\n" + l["texto"]
            continue
        salida.append({"tipo": l["tipo"], "texto": l["texto"]})
    # una línea igual repetida no aporta: se colapsa
    return salida


def resumen_textual(diff):
    """Resumen legible del diff, para el informe de exportación."""
    r = diff["resumen"]
    return ("%d línea(s) añadida(s), %d quitada(s), %d sin cambios"
            % (r["añadidas"], r["quitadas"], r["iguales"]))