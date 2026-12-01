# -*- coding: utf-8 -*-
"""Catálogo y selección de modelos de IA (v3.18.1).

Centraliza **qué modelos existen** y **cuál se usa para cada función**, para no
tener identificadores repartidos por el código ni integraciones duplicadas.
No es un motor: solo decide y delega en la integración NVIDIA que ya existe.

Comprobación de disponibilidad: el 15/11/2026 se consultó el catálogo público
`GET https://integrate.api.nvidia.com/v1/models` con la credencial existente
(metadatos, sin consumir cuota de chat) y los tres identificadores de abajo
aparecen EXACTOS. Cualquier modelo que no esté aquí no se usa.

La selección se guarda en `config_ia.json` (0600) y la cambia el administrador:

    nvidia_modelo_texto    modelo para texto (análisis, consultas)
    nvidia_modelo_vision   modelo para visión (OCR profundo)

 coste: 0 €. No se llama a ningún endpoint nuevo: son los mismos que usa la
aplicación desde v3.9.0.
"""

# Catálogo verificado contra /v1/models el 15/11/2026 (metadatos).
CATALOGO = {
    "stepfun-ai/step-5-preview": {
        "nombre": "Step 5 Preview",
        "vision": True,          # multimodal: acepta imagen (medido en OCR profundo)
        "texto": True,
        "nota": "Modelo de razonamiento: necesita presupuesto amplio de tokens "
                "para transcribir (medido: 15 663 tokens de razonamiento).",
        "verificado": "catálogo público + uso real documentado en OCR profundo",
    },
    "nvidia/nemotron-3.5-super-vl-120b-a12b": {
        "nombre": "Nemotron 3.5 Super VL 120B",
        "vision": True,          # VL en el identificable: visión-lenguaje
        "texto": True,
        "nota": "Visión-lenguaje explícita; alternativa natural para OCR "
                "profundo. Sin prueba real (coste 0 €).",
        "verificado": "catálogo público",
    },
    "deepseek-ai/deepseek-v4.1-flash": {
        "nombre": "DeepSeek V4.1 Flash",
        "vision": False,         # sin VL en el identificable: texto
        "texto": True,
        "nota": "Orientado a texto y velocidad. Sin prueba real (coste 0 €).",
        "verificado": "catálogo público",
    },
}

MODELO_TEXTO_DEFECTO = "stepfun-ai/step-5-preview"
MODELO_VISION_DEFECTO = "stepfun-ai/step-5-preview"
CLAVE_TEXTO = "nvidia_modelo_texto"
CLAVE_VISION = "nvidia_modelo_vision"


def _config():
    import auth as lds_auth
    c = lds_auth._leer_json("config_ia.json", {}) or {}
    return c if isinstance(c, dict) else {}


def modelo_texto():
    """Modelo de texto seleccionado (siempre del catálogo verificado)."""
    m = str(_config().get(CLAVE_TEXTO) or "").strip()
    return m if m in CATALOGO else MODELO_TEXTO_DEFECTO


def modelo_vision():
    """Modelo de visión seleccionado (siempre del catálogo verificado)."""
    m = str(_config().get(CLAVE_VISION) or "").strip()
    if m in CATALOGO and CATALOGO[m]["vision"]:
        return m
    return MODELO_VISION_DEFECTO


def fijar(modelo, tipo):
    """Guarda la selección (solo administrador, vía endpoint).

    `tipo` es 'texto' o 'vision'. Devuelve el modelo efectivo. Rechaza
    identificadores que no estén en el catálogo.
    """
    if tipo not in ("texto", "vision"):
        raise ValueError("tipo debe ser 'texto' o 'vision'")
    if modelo not in CATALOGO:
        raise ValueError("modelo no está en el catálogo verificado")
    if tipo == "vision" and not CATALOGO[modelo]["vision"]:
        raise ValueError("el modelo no tiene capacidad de visión")
    import auth as lds_auth
    c = _config()
    c[CLAVE_TEXTO if tipo == "texto" else CLAVE_VISION] = modelo
    lds_auth._guardar_json("config_ia.json", c)
    return modelo


def estado():
    """Resumen para el panel de administración (sin secretos)."""
    return {
        "texto": modelo_texto(),
        "vision": modelo_vision(),
        "catalogo": [{"id": k,
                      "nombre": v["nombre"],
                      "vision": v["vision"],
                      "texto": v["texto"],
                      "nota": v["nota"],
                      "verificado": v["verificado"]}
                     for k, v in CATALOGO.items()],
    }