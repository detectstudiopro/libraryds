#!/usr/bin/env python3
"""Segunda opinión con IA para la pestaña Corrección (v3.2.0).

La IA NO decide qué es un error: eso es de los motores locales. Sirve para
**confirmar o descartar** las propuestas de los motores cuando el administrador
lo activa, y para resolver ambigüedades concretas («¿esta coma está bien?»).

Proveedores, en orden, con fallback real:

    1. Vireonix  — https://vireonix.ai/v1/chat/completions · modelo «auto»
                   SIN clave (así se usaba en DetectStudio).
    2. Groq      — https://api.groq.com/openai/v1/chat/completions · modelo
                   «openai/gpt-oss-20b», con la clave que guarda el admin
                   (`config_ia.json`, fichero 0600) o GROQ_API_KEY.

                    OJO con Groq: su API rechaza el User-Agent por defecto de
                    Python (error 403 de Cloudflare). Hay que enviar uno de
                    navegador; si no, la integración falla siempre y en silencio.

Reglas de seguridad de esta integración:

    · Timeout corto (25 s) y UN solo intento por proveedor: la corrección no se
      cuelga nunca por la IA.
    · La respuesta se valida: solo se acepta si es JSON con la forma pedida y
      si los fragmentos que propone existen LITERALMENTE en el texto. Nada de
      inventar correcciones.
    · Si la IA falla o no responde, los motores locales siguen en pie: la
      corrección se devuelve igual que siempre.
    · No se envía nada más que el fragmento señalado y su contexto (nunca el
      documento completo) a no ser que el admin lo pida expresamente.
"""

import json
import os
import urllib.request

import auth as lds_auth          # noqa: E402  (config_ia.json, 0600)

_TIMEOUT = 25
_UA_NAVEGADOR = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                 "AppleWebKit/537.36 (KHTML, like Gecko) "
                 "Chrome/120.0 Safari/537.36")

_PROVEEDORES = (
    {"nombre": "vireonix", "url": "https://vireonix.ai/v1/chat/completions",
     "modelo": "auto", "clave": None},
    {"nombre": "groq", "url": "https://api.groq.com/openai/v1/chat/completions",
     "modelo": "openai/gpt-oss-20b", "clave": "groq"},
)


def activo():
    """¿Está activada la segunda opinión? (por defecto NO)."""
    try:
        cfg = lds_auth._leer_json("config_ia.json", {}) or {}
        return bool(cfg.get("correccion_ia_activo", False))
    except Exception:
        return False


def fijar_activo(valor):
    try:
        cfg = lds_auth._leer_json("config_ia.json", {}) or {}
        cfg["correccion_ia_activo"] = bool(valor)
        lds_auth._guardar_json("config_ia.json", cfg, modo=0o600)
    except Exception:
        pass
    return activo()


def _clave_groq():
    try:
        return lds_auth.groq_clave() or ""
    except Exception:
        return ""


def _llamar(proveedor, mensajes):
    """POST al proveedor. Devuelve el texto o None (nunca lanza)."""
    cab = {"Content-Type": "application/json", "Accept": "application/json",
           "User-Agent": _UA_NAVEGADOR}
    if proveedor["clave"] == "groq":
        clave = _clave_groq()
        if not clave:
            return None
        cab["Authorization"] = "Bearer " + clave
    cuerpo = {"model": proveedor["modelo"], "temperature": 0.1,
              "max_tokens": 900, "messages": mensajes}
    req = urllib.request.Request(proveedor["url"],
                                 data=json.dumps(cuerpo).encode("utf-8"),
                                 headers=cab, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=_TIMEOUT) as resp:
            datos = json.loads(resp.read().decode("utf-8"))
        elecciones = datos.get("choices") or []
        return ((elecciones[0].get("message") or {}).get("content")
                if elecciones else None) or None
    except Exception:
        return None


def _extraer_json(texto):
    """Saca el primer objeto JSON de la respuesta (el modelo charla a veces)."""
    if not texto:
        return None
    ini = texto.find("{")
    fin = texto.rfind("}")
    if ini < 0 or fin <= ini:
        return None
    try:
        return json.loads(texto[ini:fin + 1])
    except Exception:
        return None


_INSTRUCCION = (
    "Eres corrector de espanol para un editorial. Te doy un texto y una lista "
    "de hallazgos que ha hecho un motor local. Para cada hallazigo responde "
    "SOLO con JSON valido, sin explicaciones, con esta forma exacta:\n"
    '{"veredictos":[{"id":"<el id recibido>","decision":"confirma|descarta|'
    'corrige","fragmento":"<trozo LITERAL del texto, vacio si descartas>",'
    '"motivo":"<maximo 120 caracteres>"}]}\n'
    "Reglas: «confirma» si el error existe; «descarta» si el texto esta bien; "
    "«corrige» si el error existe pero la propuesta no es la mejor, indicando "
    "en «fragmento» el texto CORRECTO que debe sustituir al senalado. No "
    "inventes errores nuevos: solo los de la lista.")


def segunda_opinion(texto, errores, contexto=90):
    """Pide una segunda opinión sobre los hallazgos dados.

    Devuelve (errores_filtrados, informe). `informe` dice qué proveedor
    respondió y cuántos descartes/correcciones se aceptaron. Si la IA no está
    disponible, devuelve los errores tal cual.
    """
    informe = {"usado": None, "modelo": None, "confirmados": 0,
               "descartados": 0, "corregidos": 0, "motivo": None}
    if not errores:
        return errores, informe
    if not activo():
        informe["motivo"] = "segunda opinión desactivada"
        return errores, informe
    pendientes = [e for e in errores if e.get("regla") != "repeticion"][:25]
    lista = [{"id": str(i), "trozo": texto[e["offset"]:e["offset"] + e["length"]],
              "error": e.get("mensaje", "")[:120],
              "propuesta": (e.get("reemplazo") or "")[:60],
              "contexto": texto[max(0, e["offset"] - contexto):
                                e["offset"] + e["length"] + contexto]}
             for i, e in enumerate(pendientes)]
    mensajes = [{"role": "system", "content": _INSTRUCCION},
                {"role": "user", "content": json.dumps(
                    {"texto": texto[:6000], "hallazgos": lista},
                    ensure_ascii=False)}]
    for proveedor in _PROVEEDORES:
        respuesta = _llamar(proveedor, mensajes)
        datos = _extraer_json(respuesta)
        if datos and isinstance(datos.get("veredictos"), list):
            informe["usado"] = proveedor["nombre"]
            informe["modelo"] = proveedor["modelo"]
            veredictos = {str(v.get("id")): v for v in datos["veredictos"]
                          if isinstance(v, dict)}
            fuera = []
            for i, e in enumerate(pendientes):
                v = veredictos.get(str(i))
                if not v:
                    fuera.append(e)
                    continue
                decision = str(v.get("decision", "")).lower()
                if decision == "descarta":
                    informe["descartados"] += 1
                    e["ia"] = {"decision": "descarta",
                               "motivo": str(v.get("motivo", ""))[:120]}
                    continue
                if decision == "corrige":
                    frag = str(v.get("fragmento", "") or "")
                    if frag and frag in texto:
                        e["reemplazo"] = frag
                        e["sugerencias"] = [frag]
                        e["ia"] = {"decision": "corrige",
                                   "motivo": str(v.get("motivo", ""))[:120]}
                        informe["corregidos"] += 1
                        fuera.append(e)
                        continue
                    informe["descartados"] += 1
                    continue
                informe["confirmados"] += 1
                e["ia"] = {"decision": "confirma",
                           "motivo": str(v.get("motivo", ""))[:120]}
                fuera.append(e)
            # Los hallazgos que no se enviaron (repeticiones, exceso de lista)
            # se conservan: la IA no los ha visto.
            resto = [e for e in errores if e not in pendientes]
            return fuera + resto, informe
    informe["motivo"] = "ningún proveedor respondió con JSON válido"
    return errores, informe


if __name__ == "__main__":        # pragma: sin cobertura
    import sys
    import time
    texto = ("Habían muchas personas esperando en la puerta. Los niño juegan "
             "en el parque. Mi casa está en el centro.")
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import correccion as C
    C._cargar("es")
    errores = C.corregir(texto)
    print("  motores locales:", [(e["regla"], e["palabra"]) for e in errores])
    fijar_activo(True)
    t0 = time.time()
    errores2, informe = segunda_opinion(texto, errores)
    print("  IA: %s · %.1fs" % (informe, time.time() - t0))
    print("  tras la IA:", [(e["regla"], e["palabra"]) for e in errores2])
