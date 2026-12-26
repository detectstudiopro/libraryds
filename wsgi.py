# -*- coding: utf-8 -*-
"""Punto de entrada WSGI de LibraryDS (para gunicorn en OuiHeberg).

¿Por qué este fichero y no `app.py`?
`app.py` arranca el servidor de desarrollo de Flask, que la propia Flask
documenta como «no apto para producción». En un alojamiento expuesto a
Internet hace falta un servidor WSGI de verdad: **gunicorn**.

Este módulo no arranca nada: solo expone la aplicación para que gunicorn la
sirva. Lo usa el comando de arranque de OuiPanel:

    gunicorn --bind 0.0.0.0:$PORT --workers 1 --threads 4 --timeout 180 wsgi:application

Detalle importante sobre `--workers 1`: LibraryDS guarda en memoria el
registro de documentos cargados (el diccionario DOCUMENTOS de backend/app.py).
Con varios workers, cada uno tendría su propia copia y un documento subido
podría responder «no encontrado» según a qué worker acertara la petición.
Un solo worker con varios hilos mantiene el estado compartido y sigue dando
concurrencia. Si algún día el registro de documentos se mueve a base de datos,
se pueden subir los workers sin tocar nada más.
"""

import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
BACKEND = os.path.join(BASE, "backend")

if BACKEND not in sys.path:
    sys.path.insert(0, BACKEND)

# ── v3.20.0 · FreeLLMAPI propio de LibraryDS (decisión D-031) ──────────────
# Arranca el router IA de LibraryDS en su MISMO contenedor (127.0.0.1:31415,
# loopback). Instalación independiente de la de SkateDS. El gancho es
# aditivo y está envuelto en try/except: si FreeLLMAPI falla o no está
# instalado, LibraryDS arranca igual que siempre. Nunca al revés.
try:
    _dir_raiz = os.path.dirname(os.path.abspath(__file__))
    if _dir_raiz not in sys.path:
        sys.path.insert(0, _dir_raiz)
    import flm_arranque as _lds_flm
    _lds_flm.asegurar()
except Exception:
    pass   # LibraryDS no depende del router: degradación silenciosa y total

# La aplicación real (no es una copia: es el mismo módulo que usa app.py).
from app import app as application  # noqa: E402

# Alias que espera gunicorn cuando se le pasa `wsgi:application`.
app = application
