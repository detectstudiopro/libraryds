# -*- coding: utf-8 -*-
"""Fichas de la biblia del libro (v3.19.0).

Campos estructurados por tipo de elemento, para que la información fundamental
de cada libro quede organizada y vinculada a él. No inventa nada: guarda lo que
el escritor escribe, con límites de tamaño y número de campos.
"""

# Campos por tipo. El orden es el de la ficha en la interfaz.
CAMPOS = {
    "personaje": ("rasgos", "personalidad", "motivaciones", "objetivos",
                  "evolucion", "primera_aparicion"),
    "lugar": ("rasgos", "historia", "relevancia"),
    "objeto": ("rasgos", "historia", "relevancia"),
    "evento": ("detalle", "consecuencias"),
    "documentacion": ("resumen", "detalle"),
}

LIMITE_CAMPO = 2000        # caracteres por campo
LIMITE_CAMPOS = 12         # número máximo de campos por ficha
TIPOS = tuple(CAMPOS)


def campos_de(tipo):
    return CAMPOS.get(tipo, ())


def limpiar(ficha, tipo=None):
    """Valida y normaliza una ficha. Devuelve (ficha, error).

    Solo acepta cadenas (o listas de cadenas, que se guardan como texto con
    saltos de línea) y los campos definidos para el tipo cuando se conoce.
    """
    if ficha is None:
        return None, None
    if not isinstance(ficha, dict):
        return None, "La ficha debe ser un objeto de campos."
    permitidos = set(CAMPOS.get(tipo, ())) if tipo else None
    salida = {}
    for k, v in ficha.items():
        if permitidos is not None and k not in permitidos:
            continue                     # campo no definido: se ignora
        if not isinstance(k, str) or len(k) > 40:
            continue
        if isinstance(v, (list, tuple)):
            v = "\n".join(str(x).strip() for x in v if str(x).strip())
        if not isinstance(v, str):
            v = str(v)
        v = v.strip()[:LIMITE_CAMPO]
        if v:
            salida[k] = v
    if len(salida) > LIMITE_CAMPOS:
        return None, "La ficha tiene demasiados campos."
    return salida, None


def resumen(ficha, tipo=None):
    """Resumen legible de la ficha (para informes y exportación)."""
    if not isinstance(ficha, dict) or not ficha:
        return []
    salida = []
    for campo in campos_de(tipo) or sorted(ficha):
        if campo in ficha:
            salida.append((campo, ficha[campo]))
    return salida