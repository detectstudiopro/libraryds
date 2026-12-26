# -*- coding: utf-8 -*-
"""Cliente de la instancia FreeLLMAPI **propia** de LibraryDS (v3.20.0).

SkateDS y LibraryDS disponen de instalaciones independientes de FreeLLMAPI en
sus respectivos servidores de producción (decisión D-031). Este módulo habla
con la de LibraryDS, que corre en su propio contenedor de OuiHeberg:

    http://127.0.0.1:31415   (solo loopback, nunca expuesta a Internet)

Funciones:

  · `ping()`        — ¿responde el router? (`GET /api/ping`)
  · `estado()`      — resumen para «IA en tiempo real» (sin secretos).
  · `catalogo()`    — proveedores y modelos de «Gestión de IA».
  · `claves()`      — claves de proveedor configuradas (enmascaradas).
  · `annadir_clave(plataforma, clave)` / `quitar_clave(id)`.
  · `probar_chat()` — prueba real gratuita (máx. pocas decenas de tokens).
  · `token_unificado()` — clave unificada `freellmapi-…` (0600, nunca en log).

Coste 0: el router solo agrega proveedores gratuitos; las claves son del propio
LibraryDS (NVIDIA/Groq ya existentes), nunca nuevas credenciales.
"""

import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request

PUERTO = 31415
URL_POR_OMISION = "http://127.0.0.1:%d" % PUERTO
ARCHIVO_TOKEN = "freellmapi.token"
ARCHIVO_ADMIN = "freellmapi_admin.json"   # credenciales de la cuenta propia
DIR_FLM_DATOS = "freellmapi"              # base de datos del router

_cache_admin = {"token": None, "caduca": 0.0}


# ── rutas ────────────────────────────────────────────────────────────────
def dir_datos():
    """Directorio de datos: `LDS_DATOS`, o `backend/` si no está definida."""
    return os.environ.get("LDS_DATOS") or os.path.dirname(
        os.path.abspath(__file__))


def url_local_valida(url):
    """True solo si la URL apunta de verdad a loopback.

    Auditoria 2026-12-23: la validación anterior era por subcadena
    («127.0.0.1» dentro del texto), así que
    http://127.0.0.1.evil.cat o http://evil.cat/127.0.0.1 pasaban y las
    credenciales del router y las claves de proveedor habrían viajado
    a un servidor ajeno."""
    try:
        u = urllib.parse.urlparse(str(url or "").strip())
    except Exception:
        return False
    return (u.scheme in ("http", "https")
            and (u.hostname or "").lower() in ("127.0.0.1", "localhost", "::1")
            and not u.username and not u.password)


def base_url():
    """URL base del router propio (configurada en `config_ia.json`)."""
    try:
        import auth as lds_auth
        cfg = lds_auth._leer_json("config_ia.json", {}) or {}
        url = str(cfg.get("freellmapi_url") or "").strip().rstrip("/")
        if url:
            # admite tanto la URL base como la del endpoint de chat
            if url.endswith("/v1/chat/completions"):
                url = url[: -len("/v1/chat/completions")]
            if url_local_valida(url):
                return url
            # Config corrupta/manipulada: nunca se habla con un host ajeno.
            return URL_POR_OMISION
    except Exception:
        pass
    return URL_POR_OMISION


def ruta_token():
    return os.path.join(dir_datos(), ARCHIVO_TOKEN)


def ruta_admin():
    return os.path.join(dir_datos(), ARCHIVO_ADMIN)


def token_unificado():
    """Clave unificada del router (0600). `None` si aún no existe."""
    try:
        with open(ruta_token(), "r", encoding="utf-8") as f:
            t = f.read().strip()
        return t or None
    except OSError:
        return None


def _escribe_token(texto):
    ruta = ruta_token()
    tmp = ruta + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(texto.strip())
    os.chmod(tmp, 0o600)
    os.replace(tmp, ruta)


# ── HTTP ─────────────────────────────────────────────────────────────────
def peticion(ruta, datos=None, token=None, metodo=None, timeout=20):
    """Petición al router. Devuelve (estado_http, json_o_None, ms)."""
    cuerpo = json.dumps(datos).encode("utf-8") if datos is not None else None
    req = urllib.request.Request(
        base_url() + ruta, data=cuerpo,
        method=metodo or ("POST" if cuerpo is not None else "GET"))
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            bruto = resp.read().decode("utf-8", "replace")
            return resp.status, (json.loads(bruto) if bruto else {}), \
                (time.time() - t0) * 1000
    except urllib.error.HTTPError as e:
        try:
            bruto = e.read().decode("utf-8", "replace")
            return e.code, (json.loads(bruto) if bruto else {}), \
                (time.time() - t0) * 1000
        except Exception:
            return e.code, None, (time.time() - t0) * 1000
    except Exception:
        return 0, None, (time.time() - t0) * 1000


def ping(timeout=4):
    """(ok, detalle). `GET /api/ping` es público y no consume cuota."""
    estado, datos, ms = peticion("/api/ping", timeout=timeout)
    if estado == 200:
        return True, {"ok": True, "ms": round(ms),
                      "version": str((datos or {}).get("status") or "ok")}
    return False, {"ok": False, "ms": round(ms),
                   "error": "HTTP %s" % estado if estado else "sin respuesta"}


# ── sesión de administración (cuenta propia del router) ──────────────────
def credenciales_admin():
    try:
        with open(ruta_admin(), "r", encoding="utf-8") as f:
            d = json.load(f)
        if isinstance(d, dict) and d.get("email") and d.get("password"):
            return d
    except Exception:
        pass
    return None


def _sesion_admin(force=False):
    """Token de sesión de la cuenta propia (cacheado 8 min)."""
    ahora = time.time()
    if not force and _cache_admin["token"] and ahora < _cache_admin["caduca"]:
        return _cache_admin["token"]
    cred = credenciales_admin()
    if not cred:
        return None
    estado, datos, _ = peticion("/api/auth/login",
                                {"email": cred["email"],
                                 "password": cred["password"]}, timeout=15)
    token = str((datos or {}).get("token") or "")
    if estado == 200 and token:
        _cache_admin["token"] = token
        _cache_admin["caduca"] = ahora + 480
        return token
    return None


# ── estado / catálogo / claves ───────────────────────────────────────────
def estado():
    """Resumen para «IA en tiempo real» (nunca expone claves ni tokens)."""
    ok, det = ping()
    salida = {
        "disponible": bool(ok),
        "url": base_url(),
        "loopback": base_url().startswith("http://127.0.0.1"),
        "ping": det,
        "token_presente": bool(token_unificado()),
        "admin": credenciales_admin() is not None,
    }
    if ok:
        tok = _sesion_admin()
        salida["admin_conectado"] = bool(tok)
        if tok:
            est, modelos, _ = peticion("/api/models", token=tok, timeout=30)
            if est == 200 and isinstance(modelos, list):
                plataformas = sorted({m.get("platform") for m in modelos
                                      if m.get("platform")})
                salida["modelos"] = len(modelos)
                salida["plataformas"] = len(plataformas)
    return salida


def catalogo():
    """Catálogo completo de «Gestión de IA»: plataformas + modelos + claves."""
    tok = _sesion_admin()
    if not tok:
        return {"ok": False, "error": "sin sesión de administración del router"}
    est, modelos, _ = peticion("/api/models", token=tok, timeout=40)
    if est != 200 or not isinstance(modelos, list):
        return {"ok": False, "error": "HTTP %s al pedir el catálogo" % est}
    est2, claves, _ = peticion("/api/keys", token=tok, timeout=30)
    claves_lista = claves if isinstance(claves, list) else (
        (claves or {}).get("data") if isinstance(claves, dict) else [])
    con_clave = {c.get("platform") for c in (claves_lista or [])
                 if isinstance(c, dict) and c.get("platform")
                 and c.get("enabled", True)}
    por_plataforma = {}
    for m in modelos:
        p = m.get("platform") or "?"
        fila = por_plataforma.setdefault(p, {"plataforma": p, "modelos": 0,
                                             "habilitados": 0,
                                             "con_clave": p in con_clave})
        fila["modelos"] += 1
        if m.get("enabled"):
            fila["habilitados"] += 1
    return {"ok": True,
            "modelos_total": len(modelos),
            "plataformas": sorted(por_plataforma.values(),
                                  key=lambda x: (-x["habilitados"],
                                                 x["plataforma"])),
            "plataformas_con_clave": sorted(con_clave)}


def claves():
    """Claves configuradas (SIEMPRE enmascaradas por el router)."""
    tok = _sesion_admin()
    if not tok:
        return {"ok": False, "error": "sin sesión de administración del router"}
    est, datos, _ = peticion("/api/keys", token=tok, timeout=30)
    lista = datos if isinstance(datos, list) else (
        (datos or {}).get("data") if isinstance(datos, dict) else [])
    if est != 200:
        return {"ok": False, "error": "HTTP %s" % est}
    salida = []
    for k in lista or []:
        if not isinstance(k, dict):
            continue
        salida.append({"id": k.get("id"), "platform": k.get("platform"),
                       "mascara": k.get("maskedKey") or "",
                       "estado": k.get("status") or "desconocido",
                       "habilitada": bool(k.get("enabled", True))})
    return {"ok": True, "claves": salida}


def annadir_clave(plataforma, clave):
    """Añade una clave de proveedor YA existente de LibraryDS (nada nuevo)."""
    plataforma = str(plataforma or "").strip().lower()
    clave = str(clave or "").strip()
    if not plataforma or not clave:
        return {"ok": False, "error": "faltan plataforma o clave"}
    tok = _sesion_admin(force=True)
    if not tok:
        return {"ok": False, "error": "sin sesión de administración del router"}
    est, datos, _ = peticion("/api/keys",
                             {"platform": plataforma, "key": clave},
                             token=tok, timeout=30)
    ok = est in (200, 201)
    return {"ok": ok, "http": est,
            "mascara": str((datos or {}).get("maskedKey") or "") if ok else "",
            "error": None if ok else str((datos or {}).get("error")
                                         or datos or "HTTP %s" % est)}


def quitar_clave(id_clave):
    try:
        id_clave = int(id_clave)
    except (TypeError, ValueError):
        return {"ok": False, "error": "id de clave no válido"}
    tok = _sesion_admin(force=True)
    if not tok:
        return {"ok": False, "error": "sin sesión de administración del router"}
    est, datos, _ = peticion("/api/keys/%s" % id_clave, token=tok,
                             metodo="DELETE", timeout=20)
    return {"ok": est in (200, 204), "http": est}


def modelos_con_clave():
    """Modelos de las plataformas con clave: los que puede enrutar el router."""
    cat = catalogo()
    if not cat.get("ok"):
        return cat
    return {"ok": True,
            "plataformas": [p for p in cat["plataformas"] if p["con_clave"]]}


def _modelo_asignado(funcion=None):
    """Modelo explícito para una función, si el administrador lo asignó.

    Vive en `config_ia.json` → `flm_asignacion` = {funcion: "plataforma/modelo"}.
    Devuelve el identificador TAL CUAL lo introdujo el administrador (que puede
    ser «plataforma/modelo» o solo «modelo»): quien llama decide cómo usarlo.
    """
    if not funcion:
        return ""
    try:
        import auth as lds_auth
        cfg = lds_auth._leer_json("config_ia.json", {}) or {}
        asig = cfg.get("flm_asignacion") or {}
        return str(asig.get(funcion) or "").strip()
    except Exception:
        return ""


def modelo_para_chat(funcion=None):
    """Modelo que enrutará el router para una función concreta.

    Orden: 1) el asignado a ESA función desde Administración; 2) `flm_modelo`
    (modelo general); 3) el primer modelo habilitado de una plataforma con
    clave. Así la asignación por función se aplica de verdad y no es un selector
    decorativo.
    """
    asignado = _modelo_asignado(funcion)
    if asignado:
        return asignado
    try:
        import auth as lds_auth
        cfg = lds_auth._leer_json("config_ia.json", {}) or {}
        elegido = str(cfg.get("flm_modelo") or "").strip()
        if elegido:
            return elegido
    except Exception:
        pass
    cat = modelos_con_clave()
    lista = cat.get("plataformas") or []
    if not lista:
        return None
    est, modelos, _ = peticion("/api/models",
                               token=_sesion_admin() or token_unificado(),
                               timeout=30)
    if est == 200 and isinstance(modelos, list):
        plataformas_ok = {p["plataforma"] for p in lista}
        for m in modelos:
            if m.get("platform") in plataformas_ok and m.get("enabled"):
                return m.get("modelId")
    return None


def modelos_para_chat(limite=6, funcion=None):
    """Candidatos en orden: el asignado a la función, `flm_modelo` y luego los
    habilitados de plataformas CON clave.

    El catálogo sincronizado puede traer modelos caducados arriba (medido:
    NVIDIA devuelve 410 «end of life» para entradas viejas), por eso se
    devuelve una LISTA y quien llama itera hasta que uno viva responda."""
    candidatos = []
    asignado = _modelo_asignado(funcion)
    if asignado and asignado not in candidatos:
        candidatos.append(asignado)
    try:
        import auth as lds_auth
        cfg = lds_auth._leer_json("config_ia.json", {}) or {}
        elegido = str(cfg.get("flm_modelo") or "").strip()
        if elegido and elegido not in candidatos:
            candidatos.append(elegido)
    except Exception:
        pass
    cat = modelos_con_clave()
    lista = cat.get("plataformas") or []
    if lista:
        est, modelos, _ = peticion("/api/models",
                                   token=_sesion_admin() or token_unificado(),
                                   timeout=30)
        if est == 200 and isinstance(modelos, list):
            plataformas_ok = {p["plataforma"] for p in lista}
            for m in modelos:
                mid = m.get("modelId")
                if (m.get("platform") in plataformas_ok and m.get("enabled")
                        and mid and mid not in candidatos):
                    candidatos.append(mid)
                if len(candidatos) >= limite:
                    break
    return candidatos


def probar_chat(modelo=None, mensaje="Responde solo: ok", max_tokens=12,
                timeout=60, max_candidatos=4, funcion=None):
    """Prueba REAL y gratuita contra el router (pocos tokens, sin coste).

    Si el modelo elegido está caducado en el catálogo (410/404 upstream),
    se itera por el resto de candidatos: nunca se rinde con el primero."""
    token = token_unificado()
    if not token:
        return {"ok": False, "error": "sin clave unificada (token)"}
    if modelo:
        candidatos = [modelo]
    else:
        candidatos = modelos_para_chat(limite=max_candidatos, funcion=funcion)
        if not candidatos:
            return {"ok": False,
                    "error": "ninguna plataforma con clave configurada"}
    ultimo_error = None
    for intento, cand in enumerate(candidatos[:max_candidatos], 1):
        estado, datos, ms = peticion(
            "/v1/chat/completions",
            {"model": cand, "max_tokens": max_tokens,
             "messages": [{"role": "user", "content": mensaje}]},
            token=token, timeout=timeout)
        if estado == 200:
            try:
                texto = datos["choices"][0]["message"]["content"]
            except Exception:
                texto = ""
            if texto is None:
                texto = ""
            return {"ok": True, "modelo": cand, "texto": texto.strip(),
                    "ms": round(ms), "candidato": intento}
        try:
            ultimo_error = datos["error"]["message"]
        except Exception:
            ultimo_error = str(datos)[:160] if datos else "HTTP %s" % estado
        if estado not in (404, 410, 503):
            break            # error no relacionado con el modelo: no insistir
    return {"ok": False, "modelo": candidatos[0],
            "error": ultimo_error or "sin respuesta"}


# ══════════════════════════════════════════════════════════════════════════
# GESTIÓN DE IA (v3.20.2) — paridad de funciones con el panel que SkateDS
# tiene sobre su propio FreeLLMAPI. Nada está simulado: cada método habla con
# la API de administración que expone el router.
#
# Formas de respuesta COMPROBADAS contra el router real (FreeLLMAPI 0.16.3),
# no supuestas:
#   GET  /api/keys/providers → {"providers": [...], "summary": {...}}
#   GET  /api/keys           → LISTA de claves (vacía si no hay ninguna)
#   GET  /api/models         → LISTA de modelos (con capacidades y límites)
#   POST /api/auth/setup     → 201 {token, email} (solo la primera cuenta)
#   POST /api/models/:id/test→ 200 incluso cuando el modelo FALLA; el veredicto
#                              va en el cuerpo (`success: false` + motivo)
# ══════════════════════════════════════════════════════════════════════════

def credenciales_guardar(email, password):
    """Guarda las credenciales de administración del router (0600, atómico).

    Son las de la cuenta propia del router (`freellmapi_admin.json`), no una
    credencial de proveedor. La contraseña nunca se registra ni viaja al
    navegador.
    """
    email = str(email or "").strip()
    password = str(password or "")
    if not email or not password:
        return {"ok": False, "error": "faltan el usuario o la contraseña"}
    if len(password) < 8:
        return {"ok": False, "error": "la contraseña necesita 8+ caracteres"}
    ruta = ruta_admin()
    tmp = ruta + ".tmp"
    try:
        os.makedirs(os.path.dirname(ruta), exist_ok=True)
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({"email": email, "password": password}, f,
                      ensure_ascii=False, indent=1)
        os.chmod(tmp, 0o600)
        os.replace(tmp, ruta)
        os.chmod(ruta, 0o600)
    except OSError as e:
        return {"ok": False, "error": "no se pudo guardar (%s)" % type(e).__name__}
    _cache_admin["token"] = None
    _cache_admin["caduca"] = 0.0
    return {"ok": True, "email": email}


def proveedores():
    """Proveedores del router con su estado de configuración.

    Cada uno trae `platform`, `name`, `kind`, `keyless`, `configured`,
    `keyCount` y `enabledKeyCount`: lo justo para saber si puede usarse, sin
    acercarse al valor de ninguna clave.
    """
    tok = _sesion_admin()
    if not tok:
        return {"ok": False, "error":
                "sin sesión de administración del router"}
    est, datos, _ = peticion("/api/keys/providers", token=tok, timeout=30)
    if est != 200:
        return {"ok": False, "error": str((datos or {}).get("error")
                                          or "HTTP %s" % est)}
    provs = datos.get("providers") if isinstance(datos, dict) else datos
    # Lista blanca: si el router devolviera un secreto, no llega al panel.
    campos = ("platform", "name", "kind", "keyless", "configured",
              "keyCount", "enabledKeyCount")
    provs = [{k: pr.get(k) for k in campos}
             for pr in (provs or []) if isinstance(pr, dict)]
    return {"ok": True,
            "proveedores": provs,
            "resumen": (datos.get("summary") or {}) if isinstance(datos, dict)
                       else {}}


def modelos():
    """Catálogo GESTIONADO completo, con capacidades y límites.

    A diferencia de `catalogo()` (que es el catálogo de chat, `GET /v1/models`),
    aquí viene todo lo que necesita el panel: estado, prioridad, origen,
    ventana de contexto, visión/herramientas, rangos de inteligencia y
    velocidad, y los límites que publique el proveedor. Nunca el valor de las
    claves.
    """
    tok = _sesion_admin()
    if not tok:
        return {"ok": False, "error":
                "sin sesión de administración del router"}
    est, datos, _ = peticion("/api/models", token=tok, timeout=30)
    if est != 200:
        return {"ok": False, "error": str((datos or {}).get("error")
                                          or "HTTP %s" % est)}
    ms = datos if isinstance(datos, list) else (
        datos.get("models") or [] if isinstance(datos, dict) else [])
    salida = []
    for m in ms:
        if not isinstance(m, dict):
            continue
        salida.append({
            "id": m.get("id"),
            "platform": m.get("platform"),
            "modelId": m.get("modelId"),
            "displayName": m.get("displayName") or m.get("modelId"),
            "enabled": bool(m.get("enabled")),
            "priority": m.get("priority"),
            "source": m.get("source"),
            "contextWindow": m.get("contextWindow"),
            "supportsVision": m.get("supportsVision"),
            "supportsTools": m.get("supportsTools"),
            "endpointScope": m.get("endpointScope"),
            "fallbackEnabled": m.get("fallbackEnabled"),
            "intelligenceRank": m.get("intelligenceRank"),
            "speedRank": m.get("speedRank"),
            "sizeLabel": m.get("sizeLabel"),
            "keyCount": m.get("keyCount"),
            "keyLabel": m.get("keyLabel"),
            "hasProvider": m.get("hasProvider"),
            # Límites: solo si el proveedor los publica; si no, null.
            "limites": {
                "rpm": m.get("rpmLimit"),
                "rpd": m.get("rpdLimit"),
                "tpm": m.get("tpmLimit"),
                "tpd": m.get("tpdLimit"),
                "mensual": m.get("monthlyTokenBudget"),
            },
        })
    return {"ok": True, "modelos": salida,
            "plataformas": sorted({m.get("platform") for m in salida
                                   if m.get("platform")})}


def editar_clave(kid, **campos):
    """Cambia una clave existente: activar/desactivar, etiqueta o valor."""
    try:
        kid = int(kid)
    except (TypeError, ValueError):
        return {"ok": False, "error": "id de clave no válido"}
    tok = _sesion_admin()
    if not tok:
        return {"ok": False, "error": "sin sesión de administración"}
    permitidos = ("enabled", "label", "key", "modelScope", "proxyUrl")
    cuerpo = {k: v for k, v in campos.items() if k in permitidos}
    if not cuerpo:
        return {"ok": False, "error": "nada que cambiar"}
    est, datos, _ = peticion("/api/keys/%s" % kid, cuerpo,
                             token=tok, metodo="PATCH", timeout=30)
    if est != 200:
        return {"ok": False, "error": str((datos or {}).get("error")
                                          or "no se pudo guardar")}
    return {"ok": True, "id": kid}


def alta_modelo(platform, model_id, display_name="", **extra):
    """Alta manual de un modelo (cuando la sincronización no lo trae)."""
    tok = _sesion_admin()
    if not tok:
        return {"ok": False, "error": "sin sesión de administración"}
    cuerpo = {"platform": str(platform or "").strip(),
              "modelId": str(model_id or "").strip()}
    if not cuerpo["platform"] or not cuerpo["modelId"]:
        return {"ok": False, "error": "faltan la plataforma o el modelo"}
    if display_name:
        cuerpo["displayName"] = str(display_name)[:120]
    for k in ("contextWindow", "supportsVision", "supportsTools",
              "priority", "enabled"):
        if k in extra:
            cuerpo[k] = extra[k]
    est, datos, _ = peticion("/api/models", cuerpo, token=tok,
                             metodo="POST", timeout=30)
    if est not in (200, 201):
        return {"ok": False, "error": str((datos or {}).get("error")
                                          or "no se pudo crear")}
    return {"ok": True, "modelo": cuerpo["modelId"]}


def editar_modelo(mid, **campos):
    """Activa/desactiva un modelo o cambia su prioridad y atributos."""
    tok = _sesion_admin()
    if not tok:
        return {"ok": False, "error": "sin sesión de administración"}
    permitidos = ("enabled", "priority", "displayName", "contextWindow",
                  "supportsVision", "supportsTools")
    cuerpo = {k: v for k, v in campos.items() if k in permitidos}
    if not cuerpo:
        return {"ok": False, "error": "nada que cambiar"}
    est, datos, _ = peticion("/api/models/%s" % mid, cuerpo,
                             token=tok, metodo="PATCH", timeout=30)
    if est != 200:
        return {"ok": False, "error": str((datos or {}).get("error")
                                          or "no se pudo guardar")}
    return {"ok": True, "id": mid}


def probar_modelo(mid):
    """Prueba REAL de un modelo: la ejecuta el propio router.

    Detalle importante y medido: la ruta contesta 200 incluso cuando la prueba
    falla; el veredicto va en el cuerpo (`success: false` + motivo). Contar el
    200 como acierto haría que el panel dijera «correcto» para modelos que no
    pueden servir una respuesta.
    """
    tok = _sesion_admin()
    if not tok:
        return {"ok": False, "error": "sin sesión de administración"}
    est, datos, _ = peticion("/api/models/%s/test" % mid, {},
                             token=tok, metodo="POST", timeout=120)
    if est != 200:
        return {"ok": False, "error": str((datos or {}).get("error")
                                          or "falló la prueba")}
    if datos.get("success") is False:
        return {"ok": False,
                "error": (datos.get("error")
                          or "el router no pudo probar el modelo")}
    return {"ok": True, "resultado": datos}


def baja_modelo(mid):
    """Elimina un modelo del catálogo gestionado."""
    tok = _sesion_admin()
    if not tok:
        return {"ok": False, "error": "sin sesión de administración"}
    est, datos, _ = peticion("/api/models/%s" % mid, token=tok,
                             metodo="DELETE", timeout=30)
    if est not in (200, 204):
        return {"ok": False, "error": str((datos or {}).get("error")
                                          or "no se pudo eliminar")}
    return {"ok": True, "id": mid}


def refrescar_catalogo():
    """Fuerza la resincronización del catálogo con los proveedores.

    Si el router no expone la ruta, se dice claro en lugar de fingir que se
    sincronizó: el catálogo se refresca solo cada 12 h.
    """
    tok = _sesion_admin()
    if not tok:
        return {"ok": False, "error": "sin sesión de administración"}
    est, datos, _ = peticion("/api/models/sync", {}, token=tok,
                             metodo="POST", timeout=180)
    if est not in (200, 201, 202):
        return {"ok": False,
                "error": str((datos or {}).get("error")
                             or "el router sincroniza solo cada 12 h")}
    return {"ok": True, "resultado": datos}


# ── salud REAL de proveedores y claves ───────────────────────────────────
# «Hay clave guardada» ya no basta: el router mantiene, para cada clave, una
# salud COMPROBADA (status, última comprobación, última vez que funcionó y el
# motivo del fallo). Solo se leen metadatos; nunca el valor de la clave.

def _estado_de_clave(k):
    """Traduce la salud del router a verde / amarillo / rojo.

    Reglas (del dato real del router):
      verde   → status healthy (el router la vio funcionar de verdad)
      rojo    → el router dictaminó la credencial: invalid / revoked /
                expired, o unhealthy con motivo de autenticación
      amarillo→ cualquier otra cosa: sin comprobar aún, en enfriamiento,
                desactivada, o unhealthy por un fallo que NO es de la clave
                (timeout, cuota puntual…)

    Un corte puntual del proveedor no es rojo: el motivo manda sobre el
    estado, y un fallo de transporte es «ahora no se sabe», no «la clave está
    mal».
    """
    st = str(k.get("status") or "").lower()
    err = str(k.get("lastHealthError") or "").lower()
    if not k.get("enabled"):
        return "amarillo", "clave desactivada"
    if st == "healthy":
        return "verde", ""
    if st in ("invalid", "revoked", "expired"):
        return "rojo", k.get("lastHealthError") or "clave rechazada"
    if st == "unhealthy":
        if any(c in err for c in ("401", "403", "auth", "invalid",
                                  "revoked", "expired", "permission")):
            return "rojo", k.get("lastHealthError") or "clave rechazada"
        return "amarillo", k.get("lastHealthError") or "fallo del proveedor"
    if any(c in err for c in ("401", "403", "auth", "invalid")):
        return "rojo", k.get("lastHealthError") or "clave rechazada"
    return "amarillo", "sin comprobar todavía"


def claves_estado():
    """Claves del router con su salud real (nunca el valor)."""
    tok = _sesion_admin()
    if not tok:
        return {"ok": False, "error": "sin sesión de administración"}
    est, datos, _ = peticion("/api/keys", token=tok, timeout=30)
    if est != 200:
        return {"ok": False, "error": str((datos or {}).get("error")
                                          or "HTTP %s" % est)}
    claves = datos if isinstance(datos, list) else (datos.get("keys") or [])
    limpias = []
    for k in (claves or []):
        color, motivo = _estado_de_clave(k)
        limpias.append({
            "id": k.get("id"),
            "platform": k.get("platform"),
            "label": k.get("label") or "",
            "enabled": bool(k.get("enabled")),
            "estado": color,
            "motivo": motivo,
            "status": k.get("status") or "unknown",
            "ultimaComprobacion": k.get("lastCheckedAt") or "",
            "ultimaVezOk": k.get("lastHealthyAt") or "",
            "comprobacionAutomatica": k.get("autoHealthCheck") is not False,
            "modelosDisponibles": k.get("modelsAvailable"),
            "modelos": len(k.get("models") or []) if k.get("models") else None,
        })
    return {"ok": True, "claves": limpias}


def proveedores_estado():
    """Proveedores con el estado REAL agregado de sus claves.

    Verde si alguna clave funciona, rojo si todas fallan por autenticación,
    amarillo en cualquier otro caso (incluido «sin claves»). Nunca se inventa
    lo que el router no sabe.
    """
    cl = claves_estado()
    if not cl.get("ok"):
        return cl
    por_plataforma = {}
    for k in cl["claves"]:
        por_plataforma.setdefault(k.get("platform") or "?", []).append(k)
    salida = []
    for plataforma, claves in sorted(por_plataforma.items()):
        estados = [(k["estado"], k["motivo"]) for k in claves]
        if any(e[0] == "verde" for e in estados):
            estado, motivo = "verde", ""
        elif all(e[0] == "rojo" for e in estados):
            estado, motivo = "rojo", estados[0][1] or "clave rechazada"
        else:
            estado, motivo = "amarillo", next(
                (e[1] for e in estados if e[1]), "sin comprobar")
        salida.append({
            "platform": plataforma,
            "claves": len(claves),
            "activas": len([k for k in claves if k.get("enabled")]),
            "estado": estado,
            "motivo": motivo,
            "ultimaComprobacion": max((k.get("ultimaComprobacion") or "")
                                      for k in claves),
            "ultimaVezOk": max((k.get("ultimaVezOk") or "") for k in claves),
        })
    return {"ok": True, "proveedores": salida}


def probar_modelos(solo_proveedor=None, concurrencia=3):
    """Prueba REAL de cada modelo activo, con concurrencia limitada.

    Reutiliza `probar_modelo()` (la misma ruta que el botón individual), así
    que no hay dos mecanismos. La concurrencia por omisión es 3: el router es
    un proceso solo y cientos de peticiones simultáneas lo ahogarían (y a los
    proveedores gratuitos, su cuota).
    """
    import datetime
    from concurrent.futures import ThreadPoolExecutor

    mods = modelos()
    if not mods.get("ok"):
        return mods
    objetivos = [m for m in mods["modelos"] if m.get("enabled")]
    if solo_proveedor:
        objetivos = [m for m in objetivos
                     if m.get("platform") == solo_proveedor]
    if not objetivos:
        return {"ok": True, "total": 0, "correctos": 0, "fallos": 0,
                "resultados": []}
    if _sesion_admin() is None:
        return {"ok": False, "error": "sin sesión de administración"}
    resultados = [None] * len(objetivos)

    def _uno(i):
        m = objetivos[i]
        r = probar_modelo(m.get("id"))
        resultados[i] = {
            "id": m.get("id"),
            "platform": m.get("platform"),
            "modelId": m.get("modelId"),
            "displayName": m.get("displayName") or m.get("modelId"),
            "ok": bool(r.get("ok")),
            "error": r.get("error") or "",
            "ts": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }

    with ThreadPoolExecutor(max_workers=max(1, concurrencia)) as ex:
        list(ex.map(_uno, range(len(objetivos))))
    return {"ok": True,
            "total": len(resultados),
            "correctos": len([r for r in resultados if r and r["ok"]]),
            "fallos": len([r for r in resultados if r and not r["ok"]]),
            "resultados": [r for r in resultados if r]}
