# -*- coding: utf-8 -*-
"""Aislamiento del directorio de datos para las pruebas (raíz del problema).

**Por qué existe este módulo.** Las baterías hacían:

    os.environ.setdefault("LDS_DATOS", tempfile.mkdtemp(prefix="lds_..._"))

Eso parece seguro, pero no lo es: `setdefault` solo sustituye cuando la
variable **no existe**. Si `LDS_DATOS` está definida como cadena VACÍA
(`LDS_DATOS=` en un script, en un `.env` o al lanzar un runner), `setdefault`
la respeta, la variable se queda en `""` y todos los `_d()` de `auth.py` hacen:

    datos = os.environ.get("LDS_DATOS") or RUTA_POR_OMISION
              ^^^^^^^^^^^^^^^^^^^^^^^^^^^^ "" es falsy → backend/

Es decir: el aislamiento desaparece en silencio y **las pruebas leen y
escriben los DATOS REALES** (`backend/usuarios.json`,
`backend/config_ia.json`, …). No hay error ni aviso: simplemente una prueba
de aislamiento puede pasar por leer la configuración real (p. ej. «Groq sin
clave propia → 404» devuelve 200 porque la clave real existe).

**Regla que aplica este módulo:** `LDS_DATOS` vacía o sin definir significa
«no hay directorio de datos configurado» y, en una prueba, eso tiene que ser
un directorio temporal nuevo. Un valor explícito no vacío se respeta (es la
forma documentada de probar contra unos datos concretos).

Uso (sustituye al `setdefault` de siempre, en la línea justo después de
`sys.path.insert`):

    import aislar_datos
    aislar_datos.aislar("lds_mibateria_")
"""

import os
import tempfile

_PREFIJO_POR_DEFECTO = "lds_"


def aislar(prefijo=_PREFIJO_POR_DEFECTO):
    """Garantiza que las pruebas usen un directorio de datos propio.

    Devuelve la ruta efectiva. No hace nada si `LDS_DATOS` trae un valor no
    vacío (decisión explícita de probar contra unos datos concretos).
    """
    valor = os.environ.get("LDS_DATOS")
    if valor and valor.strip():
        return valor
    ruta = tempfile.mkdtemp(prefix=prefijo if prefijo.endswith("_")
                            else prefijo + "_")
    os.environ["LDS_DATOS"] = ruta
    return ruta


def datos_reales():
    """Ruta de los datos reales (`backend/`), para documentar el riesgo."""
    return os.path.join(os.path.dirname(os.path.abspath(__file__)))