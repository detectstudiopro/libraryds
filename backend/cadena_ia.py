# -*- coding: utf-8 -*-
"""Cadena de proveedores de IA con failover automático (v3.20.0).

Objetivo (misión v3.20.0): que un proveedor agotado o caído **nunca** bloquee
la aplicación. La consulta se intenta en orden; el primero que responde gana
y los intentos quedan registrados en la respuesta (transparencia real, sin
botones de pega).

Orden por omisión: `freellmapi → groq → local`.

  · `freellmapi` — la instancia PROPIA de LibraryDS (127.0.0.1:31415,
    instalación independiente de la de SkateDS, decisión D-031). Solo se
    intenta si está habilitada y tiene clave unificada.
  · `groq` — solo si hay clave, está activo en la configuración y el cliente
    pidió usarla (`usar_groq`), tal y como funcionaba hasta ahora.
  · `local` — asistente estilométrico local: SIEMPRE disponible, sin red,
    coste 0. Es el suelo: la consulta nunca queda sin respuesta.

El orden es configurable en `config_ia.json` (`ia_cadena`). La configuración
solo admite los tres nombres conocidos: nada de listas libres que puedan
dejar la aplicación sin ningún proveedor.

Este módulo NO hace peticiones de red: resuelve qué intentar y en qué orden.
La ejecución vive en `/consultar` (app.py), que ya conoce a sus motores.
"""

import os

PROVEEDORES_CONOCIDOS = (
    "freeinference",
    "runcomputer",
    "freellmapi",
    "groq",
    "local",
)
CADENA_POR_OMISION = (
    "freeinference",
    "runcomputer",
    "freellmapi",
    "groq",
    "local",
)


def _cfg():
    try:
        import auth as lds_auth

        return lds_auth._leer_json("config_ia.json", {}) or {}
    except Exception:
        return {}


def _clave_freeinference():
    """Clave de FreeInference: fichero de secretos del servidor (0600) o la
    guardada en config_ia.json. Ruta configurable con `freeinference_key_path`."""
    cfg = _cfg()
    ruta = str(cfg.get("freeinference_key_path") or "secrets/freeinference-api-key")
    try:
        import flm_admin

        base = flm_admin.dir_datos()
        with open(os.path.join(base, ruta), "r", encoding="utf-8") as f:
            k = f.read().strip()
            if k:
                return k
    except Exception:
        pass
    return str(cfg.get("freeinference_api_key") or "") or None


def _url_freeinference():
    cfg = _cfg()
    return (
        str(cfg.get("freeinference_url") or "") or "https://freeinference.org/v1"
    ).rstrip("/")


def _modelo_freeinference():
    cfg = _cfg()
    return str(cfg.get("freeinference_modelo") or "").strip() or "glm-5.3-flash"


def _clave_runcomputer():
    """Clave de Runcomputer: fichero de secretos del servidor (0600) o la
    guardada en config_ia.json. Ruta configurable con `runcomputer_key_path`."""
    cfg = _cfg()
    ruta = str(cfg.get("runcomputer_key_path") or "secrets/runcomputer-api-key")
    try:
        import flm_admin

        base = flm_admin.dir_datos()
        with open(os.path.join(base, ruta), "r", encoding="utf-8") as f:
            k = f.read().strip()
            if k:
                return k
    except Exception:
        pass
    return str(cfg.get("runcomputer_api_key") or "") or None


def _url_runcomputer():
    cfg = _cfg()
    return (
        str(cfg.get("runcomputer_url") or "") or "https://api.runcomputer.id/v1"
    ).rstrip("/")


def _modelo_runcomputer():
    """Modelo gratuito por omisión (medido: 0 $, visión y tools)."""
    cfg = _cfg()
    return (
        str(cfg.get("runcomputer_modelo") or "").strip() or "deepseek-v4.1-flash-1017"
    )


def _modelo_runcomputer_largo():
    """Modelo para contextos enormes: SubQ Savant (4M de tokens, 0 $)."""
    cfg = _cfg()
    return (
        str(cfg.get("runcomputer_modelo_largo") or "").strip() or "subq-savant-1.4-free"
    )


def cadena_configurada():
    """Orden efectivo: el guardado en `config_ia.json` (validado)."""
    cfg = _cfg()
    guardada = cfg.get("ia_cadena")
    if not isinstance(guardada, list) or not guardada:
        return list(CADENA_POR_OMISION)
    orden = [p for p in guardada if p in PROVEEDORES_CONOCIDOS]
    # «local» nunca puede faltar: es el suelo sin red ni coste.
    if "local" not in orden:
        orden.append("local")
    if not orden:
        return list(CADENA_POR_OMISION)
    return orden


def fijar_cadena(orden):
    """Guarda un orden nuevo. Devuelve el orden efectivo tras validar."""
    if not isinstance(orden, list) or not orden:
        # lista vacía (o basura): es un error de cliente, no una decisión de
        # administración; se vuelve a la cadena por omisión.
        import auth as lds_auth

        cfg = lds_auth._leer_json("config_ia.json", {}) or {}
        cfg["ia_cadena"] = list(CADENA_POR_OMISION)
        lds_auth._guardar_json("config_ia.json", cfg)
        return list(CADENA_POR_OMISION)
    limpio = [p for p in orden if p in PROVEEDORES_CONOCIDOS]
    # sin duplicados, conservando el primer orden
    visto, sin_duplicados = set(), []
    for p in limpio:
        if p not in visto:
            visto.add(p)
            sin_duplicados.append(p)
    if "local" not in sin_duplicados:
        sin_duplicados.append("local")
    import auth as lds_auth

    cfg = lds_auth._leer_json("config_ia.json", {}) or {}
    cfg["ia_cadena"] = sin_duplicados
    lds_auth._guardar_json("config_ia.json", cfg)
    return sin_duplicados


def activos():
    """Qué miembros de la cadena pueden intentarse HOY (sin hacer red)."""
    cfg = _cfg()
    import flm_admin

    flm_habilitado = bool(cfg.get("flm_activo", True))
    fi_activo = bool(cfg.get("freeinference_activo", True)) and bool(
        _clave_freeinference()
    )
    rc_activo = bool(cfg.get("runcomputer_activo", True)) and bool(_clave_runcomputer())
    return {
        "freeinference": fi_activo,
        "runcomputer": rc_activo,
        "freellmapi": flm_habilitado and bool(flm_admin.token_unificado()),
        "groq": bool(cfg.get("groq_activo", True)),
        "local": True,
    }


def a_intentar(usar_groq=False):
    """Lista final de intentos para ESTA petición, en orden."""
    nombres = cadena_configurada()
    act = activos()
    salida = []
    for nombre in nombres:
        if nombre == "groq":
            # compatibilidad exacta con el comportamiento previo: Groq solo
            # se intenta si el cliente lo pidió además de estar activo.
            if not (usar_groq and act["groq"]):
                continue
        elif not act.get(nombre):
            continue
        salida.append(nombre)
    if not salida or salida[-1] != "local":
        salida.append("local")
    return salida


def resumen():
    """Estado de la cadena para «Control de IA» (sin secretos)."""
    cfg = _cfg()
    import flm_admin

    asig = cfg.get("flm_asignacion")
    return {
        "orden": cadena_configurada(),
        "intenta": a_intentar(usar_groq=True),
        "freeinference": {
            "activo": bool(cfg.get("freeinference_activo", True)),
            "clave": bool(_clave_freeinference()),
            "url": _url_freeinference(),
            "modelo": _modelo_freeinference(),
        },
        "runcomputer": {
            "activo": bool(cfg.get("runcomputer_activo", True)),
            "clave": bool(_clave_runcomputer()),
            "url": _url_runcomputer(),
            "modelo": _modelo_runcomputer(),
            "modelo_largo": _modelo_runcomputer_largo(),
            "coste": 0,
        },
        "freellmapi": {
            "activo": bool(cfg.get("flm_activo", True)),
            "url": flm_admin.base_url(),
            "token": bool(flm_admin.token_unificado()),
            "modelo": str(cfg.get("flm_modelo") or ""),
        },
        "groq": {
            "activo": bool(cfg.get("groq_activo", True)),
            "clave": bool(_groq_clave()),
        },
        "local": {"activo": True},
        # Asignación por función (v3.20.2): la usa el backend de verdad.
        "modelo_general": str(cfg.get("flm_modelo") or ""),
        "asignacion": dict(asig) if isinstance(asig, dict) else {},
    }


def _groq_clave():
    try:
        import auth as lds_auth

        return lds_auth.groq_clave()
    except Exception:
        return None
