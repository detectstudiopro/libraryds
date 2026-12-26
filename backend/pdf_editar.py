# -*- coding: utf-8 -*-
"""Edición PDF local ligera con pypdf (ya en requirements; 0 €, sin red).

Forense 2026-12-23: la app NO editaba PDF de verdad (solo descargar el
original, regenerar desde el editor y fusión admin vía Stirling). Este
módulo aporta las operaciones estructurales seguras sin tocar el original:
fusionar, extraer/dividir, rotar, borrar/reordenar páginas, metadades,
cifrar/descifrar con contraseña y compresión de flujos.

NO hace (declarado): editar texto dentro de la página, anotar/resaltar,
redactar, firmar criptográficamente ni rellenar formularios. Eso exige
otro motor y no se finge aquí.

Todas las funciones reciben rutas/bytes y devuelven bytes nuevos; el
fichero de entrada nunca se modifica. Errores claros en español.
"""
import io
import os

_MAX_MB = 128


def _lector(origen, contrasena=None):
    from pypdf import PdfReader
    if isinstance(origen, (bytes, bytearray)):
        datos = bytes(origen)
        if len(datos) > _MAX_MB * 1024 * 1024:
            raise ValueError("El PDF supera el límite de %d MB." % _MAX_MB)
        lector = PdfReader(io.BytesIO(datos))
    else:
        if os.path.getsize(origen) > _MAX_MB * 1024 * 1024:
            raise ValueError("El PDF supera el límite de %d MB." % _MAX_MB)
        lector = PdfReader(origen)
    if getattr(lector, "is_encrypted", False):
        resultado = 0
        try:
            resultado = lector.decrypt(contrasena or "")
        except Exception:
            resultado = 0
        if not resultado:
            raise ValueError(
                "El PDF está protegido con contraseña: hace falta la "
                "contraseña correcta para editarlo.")
    return lector


def _escribir(escritor):
    buf = io.BytesIO()
    escritor.write(buf)
    return buf.getvalue()


def _paginas_validas(total, paginas):
    if paginas is None:
        return list(range(total))
    salida = []
    for p in paginas:
        idx = int(p)
        if idx < 0:
            idx += total
        if idx < 0 or idx >= total:
            raise ValueError("Página fuera de rango: %s (el PDF tiene %d)."
                             % (p, total))
        salida.append(idx)
    if not salida:
        raise ValueError("No se ha seleccionado ninguna página.")
    return salida


def info(origen, contrasena=None):
    lector = _lector(origen, contrasena)
    meta = lector.metadata or {}
    return {
        "paginas": len(lector.pages),
        "cifrado": bool(getattr(lector, "is_encrypted", False)),
        "titulo": getattr(meta, "title", None),
        "autor": getattr(meta, "author", None),
        "asunto": getattr(meta, "subject", None),
        "palabras_clave": getattr(meta, "keywords", None),
        "creador": getattr(meta, "creator", None),
        "productor": getattr(meta, "producer", None),
    }


def fusionar(origenes, contrasenas=None):
    """Fusiona varios PDF en orden. Un solo PDF = copia reescrita válida."""
    from pypdf import PdfWriter
    if not origenes:
        raise ValueError("No hay PDF que fusionar.")
    escritor = PdfWriter()
    for i, origen in enumerate(origenes):
        clave = None
        if contrasenas:
            clave = contrasenas[i] if i < len(contrasenas) else None
        lector = _lector(origen, clave)
        for pagina in lector.pages:
            escritor.add_page(pagina)
    return _escribir(escritor)


def extraer_paginas(origen, paginas, contrasena=None):
    """Nuevo PDF solo con las páginas indicadas (base 0, negativos desde el final)."""
    from pypdf import PdfWriter
    lector = _lector(origen, contrasena)
    escritor = PdfWriter()
    for idx in _paginas_validas(len(lector.pages), paginas):
        escritor.add_page(lector.pages[idx])
    return _escribir(escritor)


def dividir(origen, contrasena=None):
    """Lista de bytes: un PDF por página."""
    lector = _lector(origen, contrasena)
    return [extraer_paginas(origen, [i], contrasena)
            for i in range(len(lector.pages))]


def rotar(origen, grados=90, paginas=None, contrasena=None):
    """Rota páginas (múltiplo de 90). Devuelve bytes nuevos."""
    from pypdf import PdfWriter
    if int(grados) % 90 != 0:
        raise ValueError("La rotación debe ser múltiplo de 90 grados.")
    lector = _lector(origen, contrasena)
    elegidas = set(_paginas_validas(len(lector.pages), paginas))
    escritor = PdfWriter()
    for i, pagina in enumerate(lector.pages):
        if i in elegidas:
            pagina.rotate(int(grados) % 360)
        escritor.add_page(pagina)
    return _escribir(escritor)


def borrar_paginas(origen, paginas, contrasena=None):
    lector = _lector(origen, contrasena)
    borrar = set(_paginas_validas(len(lector.pages), paginas))
    quedan = [i for i in range(len(lector.pages)) if i not in borrar]
    if not quedan:
        raise ValueError("No se pueden borrar todas las páginas.")
    return extraer_paginas(origen, quedan, contrasena)


def reordenar(origen, orden, contrasena=None):
    """Reordena según lista de índices base 0 (puede repetir/omitir)."""
    return extraer_paginas(origen, orden, contrasena)


def metadatos(origen, titulo=None, autor=None, asunto=None,
              palabras_clave=None, contrasena=None):
    from pypdf import PdfWriter
    lector = _lector(origen, contrasena)
    escritor = PdfWriter()
    for pagina in lector.pages:
        escritor.add_page(pagina)
    meta = {}
    if titulo is not None:
        meta["/Title"] = str(titulo)
    if autor is not None:
        meta["/Author"] = str(autor)
    if asunto is not None:
        meta["/Subject"] = str(asunto)
    if palabras_clave is not None:
        meta["/Keywords"] = str(palabras_clave)
    if meta:
        escritor.add_metadata(meta)
    return _escribir(escritor)


def cifrar(origen, contrasena_usuario, contrasena_propietario=None,
           contrasena_actual=None):
    """Cifra con contraseña de apertura. Sin contraseña no se cifra."""
    from pypdf import PdfWriter
    if not contrasena_usuario:
        raise ValueError("Hace falta una contraseña para cifrar el PDF.")
    lector = _lector(origen, contrasena_actual)
    escritor = PdfWriter()
    for pagina in lector.pages:
        escritor.add_page(pagina)
    escritor.encrypt(user_password=str(contrasena_usuario),
                     owner_password=str(contrasena_propietario
                                        or contrasena_usuario))
    return _escribir(escritor)


def descifrar(origen, contrasena):
    """Quita la contraseña si es correcta; si no, error claro."""
    return extraer_paginas(origen, None, contrasena)


def comprimir(origen, contrasena=None):
    """Comprime flujos de contenido sin recomprimir imágenes.

    Honesto: en PDF ya optimizados puede no reducir (o crecer unos bytes);
    se devuelve el menor entre original reescrito y comprimido cuando la
    entrada son bytes comparables."""
    from pypdf import PdfWriter
    lector = _lector(origen, contrasena)
    escritor = PdfWriter()
    for pagina in lector.pages:
        try:
            pagina.compress_content_streams()
        except Exception:
            pass
        escritor.add_page(pagina)
    datos = _escribir(escritor)
    if isinstance(origen, (bytes, bytearray)) and len(datos) > len(origen):
        # No entregar un «comprimido» más grande que el original.
        try:
            _lector(bytes(origen), contrasena)
            return bytes(origen)
        except Exception:
            return datos
    return datos
