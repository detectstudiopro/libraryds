# -*- coding: utf-8 -*-
"""Clave de API de NVIDIA: fichero privado externo al código (o variable de
entorno). LibraryDS v3.13.0.

## Problema que resuelve

La clave de Step 5 se leía del Llavero de macOS (`security`). Eso funciona en
el Mac de desarrollo, pero **no existe en el servidor** (OuiHeberg, Linux), así
que la capa de IA no podía autenticarse en producción y el motor degradaba sin
ella.

## Mecanismo

La clave se busca en dos sitios, por este orden:

1. **Variable de entorno** `LDS_NVIDIA_CLAVE` (o `NVIDIA_API_KEY`): override
   explícito del operario. Sigue existiendo por compatibilidad.
2. **Fichero privado** `<LDS_DATOS>/secrets/lds_nvidia_key`
   (en producción `/home/container/datos/secrets/lds_nvidia_key`): mecanismo
   recomendado, porque la clave vive fuera del código y fuera del repositorio.

Si no hay clave en ningún sitio, la función devuelve `None` y el motor publica
el análisis local con un aviso claro: **nunca se cae la aplicación**.

## Reglas de seguridad que cumple este módulo

- La clave **nunca** se escribe en el repositorio ni en los paquetes de
  despliegue: solo existe en el fichero privado (0600) o en el entorno.
- Ninguna función devuelve la clave en un mensaje de error ni en un registro;
  los diagnósticos dan el **origen** (variable o fichero), nunca el valor.
- El fichero vive en `secrets/` (directorio 0700), que **no es servido por
  HTTP**: el frontal se sirve de `LDS_FRONTEND` y los archivos subidos de
  `<LDS_DATOS>/uploads`; ninguna ruta estática alcanza `secrets/`.
- Un fichero vacío, sin permisos o ilegible se trata como «no hay clave»: se
  devuelve `None` sin lanzar y sin filtrar nada.
"""

import os

VARIABLE_ENTORNO = "LDS_NVIDIA_CLAVE"
VARIABLE_ENTORNO_ALT = "NVIDIA_API_KEY"
DIRECTORIO_SECRETOS = "secrets"
NOMBRE_CLAVE = "lds_nvidia_key"

_cache = {"clave": None, "origen": None}


def dir_datos():
    """Directorio de datos: `LDS_DATOS`, o `backend/` si no está definida."""
    return os.environ.get("LDS_DATOS") or os.path.dirname(
        os.path.abspath(__file__))


def ruta_clave():
    """Ruta del fichero privado (no se lee al calcularla)."""
    return os.path.join(dir_datos(), DIRECTORIO_SECRETOS, NOMBRE_CLAVE)


def _clave_entorno():
    return (os.environ.get(VARIABLE_ENTORNO)
            or os.environ.get(VARIABLE_ENTORNO_ALT) or "").strip()


def _clave_fichero():
    """Lee el fichero privado. Devuelve None ante cualquier problema.

    No lanza nunca y no incluye contenido en ningún mensaje: un error de
    lectura solo puede nombrar la ruta, jamás el valor.
    """
    try:
        with open(ruta_clave(), "r", encoding="utf-8") as f:
            return f.read().strip() or None
    except OSError:
        return None


def clave_nvidia():
    """Clave efectiva, o None si no hay ninguna disponible."""
    if _cache["clave"] is not None:
        return _cache["clave"]
    for origen, leer in (("variable de entorno " + VARIABLE_ENTORNO,
                          _clave_entorno),
                         ("fichero privado " + DIRECTORIO_SECRETOS + "/"
                          + NOMBRE_CLAVE, _clave_fichero)):
        try:
            valor = leer()
        except Exception:               # noqa: BLE001 — nunca debe escalar
            valor = None
        if valor:
            _cache["clave"] = valor
            _cache["origen"] = origen
            return valor
    return None


def disponible():
    """¿Hay clave utilizable? (para decidir si se llama a la IA)."""
    return clave_nvidia() is not None


def origen():
    """Origen de la clave en uso, o None. **Nunca contiene el valor.**
    Sirve para diagnosticar en producción sin exponer el secreto."""
    clave_nvidia()
    return _cache["origen"]


def estado():
    """Diagnóstico seguro: solo dice si hay clave y de dónde salió."""
    return {"disponible": disponible(), "origen": origen(),
            "ruta_esperada": ruta_clave()}


def olvidar():
    """ Vacía la caché (pruebas y rotación de credenciales)."""
    _cache["clave"] = None
    _cache["origen"] = None


def instalar(clave, modo=0o600):
    """Crea el fichero privado con permisos restrictivos.

    Existe **solo** para el procedimiento de instalación autorizado por el
    propietario: no lo llama la aplicación en ningún flujo normal y no hay
    ninguna ruta HTTP que llegue a él. Fuerza directorio 0700 y fichero 0600.
    """
    ruta = ruta_clave()
    directorio = os.path.dirname(ruta)
    os.makedirs(directorio, mode=0o700, exist_ok=True)
    try:
        os.chmod(directorio, 0o700)
    except OSError:
        pass
    with open(ruta, "w", encoding="utf-8") as f:
        f.write((clave or "").strip() + "\n")
    os.chmod(ruta, modo)
    return ruta
