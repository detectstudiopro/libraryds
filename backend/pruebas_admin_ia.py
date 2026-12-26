#!/usr/bin/env python3
"""Administración de IA + cadena de failover (v3.20.0).

Comprueba con certezas REALES lo que se puede comprobar en local, y marca
como SIMULADO lo que depende de un router FreeLLMAPI que en producción vive
solo dentro del contenedor:

  1. Roles: /api/admin/ia/* es de administración (401 sin sesión, 403 free).
  2. «IA en tiempo real» (/estado): 200 con todas las secciones; si el router
     propio no responde, degrada sin romperse (la caja sigue llegando).
  3. «Control de IA» (/control): guarda interruptores y orden; la URL ajena
     se rechaza (independencia D-031); «local» no puede salir de la cadena;
     un orden con basura se filtra sin dejar la app sin proveedores.
  4. «Gestión de IA» (/catalogo, /claves, DELETE clave, /probar): catálogo y
     claves enmascaradas; añadir clave usa las claves PROPIOS de LibraryDS
     (nvidia/groq) sin pedir credenciales nuevas; plataforma desconocida → 400;
     la prueba de chat itera candidatos cuando el catálogo trae modelos
     caducados (SIMULADO: respuestas 410/404 encadenadas).
  5. /consultar con failover (D-032): el primer proveedor que responde gana y
     los intentos quedan registrados; si el router propio falla (HTTP 0), la
     consulta NUNCA queda sin respuesta (suelo local).
  6. Real (solo con LDS_FLM_REAL_URL definido): ping, catálogo y chat reales
     contra la instancia propia; sin ese entorno, se omite y se dice.

Uso:  LDS_DATOS=/tmp/x python3 backend/pruebas_admin_ia.py
"""

import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

OK, FALLO = [], []
import aislar_datos  # noqa: E402

aislar_datos.aislar("lds_ia_")

import auth as lds_auth  # noqa: E402
import app as A  # noqa: E402
import cadena_ia as CAD  # noqa: E402
import flm_admin as FLM  # noqa: E402
import clave_nvidia as CNV  # noqa: E402


def ok(nombre, cond, detalle=""):
    (OK if cond else FALLO).append(nombre)
    print(
        "  %s %s%s"
        % ("✔" if cond else "✗", nombre, (" — " + detalle) if detalle else "")
    )


def seccion(t):
    print("\n" + "─" * 74 + "\n  " + t + "\n" + "─" * 74)


PW = "AdmIA#2026!"
lds_auth.crear_usuario("freeia", PW, "free")
lds_auth.crear_usuario("proia", PW, "pro")
lds_auth.crear_usuario("adminia", PW, "admin")
cf = A.app.test_client()
cf.post("/api/auth/login", json={"usuario": "freeia", "contrasena": PW})
cp = A.app.test_client()
cp.post("/api/auth/login", json={"usuario": "proia", "contrasena": PW})
ca = A.app.test_client()
ca.post("/api/auth/login", json={"usuario": "adminia", "contrasena": PW})
c0 = A.app.test_client()  # sin sesión

RUTAS = [
    "/api/admin/ia/estado",
    "/api/admin/ia/control",
    "/api/admin/ia/catalogo",
    "/api/admin/ia/claves",
    "/api/admin/ia/probar",
]
for r in RUTAS:
    r0, rf, rp = (c0.get(r).status_code, cf.get(r).status_code, cp.get(r).status_code)
    ok("sin sesión → 401 en %s" % r, r0 == 401, "HTTP %s" % r0)
    ok("free/pro → 403 en %s" % r, rf == 403 and rp == 403, "free=%s pro=%s" % (rf, rp))

# ──────────────────────────────────────────────────────────────────────────────
seccion("1. IA en tiempo real sin router propio (degradación real)")
# ──────────────────────────────────────────────────────────────────────────────
# Sin node ni router en local, /estado debe responder 200 con la sección
# marcada como no disponible (así funcionará en producción si FLM cae).
FLM_base = FLM.base_url
FLM.base_url = lambda: "http://127.0.0.1:32999"  # puerto cerrado
r = ca.get("/api/admin/ia/estado")
d = r.get_json() or {}
ok("/estado responde 200 aunque el router no exista", r.status_code == 200)
ok(
    "marca FreeLLMAPI como no disponible",
    d.get("freellmapi", {}).get("disponible") is False,
)
ok(
    "quinta sección presente: cadena, groq, nvidia, locales, imagen, ocr",
    all(
        k in d
        for k in ("cadena", "groq", "nvidia", "locales", "imagen", "ocr", "stirling")
    ),
)
ok(
    "nunca expone claves ni tokens en /estado",
    "clave" not in str(d.get("nvidia", {})).lower()
    or "ruta_esperada" in str(d.get("nvidia", {})),
)
FLM.base_url = FLM_base

# ──────────────────────────────────────────────────────────────────────────────
seccion("2. Control de IA: interruptores, orden y límites")
# ──────────────────────────────────────────────────────────────────────────────
r = ca.get("/api/admin/ia/control")
c = (r.get_json() or {}).get("control") or {}
ok("GET control 200 con orden válido", r.status_code == 200 and bool(c.get("orden")))
ok(
    "el orden es la cadena por omisión o la guardada",
    c.get("orden") in (list(CAD.CADENA_POR_OMISION), ["freellmapi", "groq", "local"]),
    str(c.get("orden")),
)
ok(
    "la cadena por omisión incluye a runcomputer (coste 0)",
    "runcomputer" in list(CAD.CADENA_POR_OMISION),
    str(list(CAD.CADENA_POR_OMISION)),
)
ok("trae la URL del router propio", "url" in c.get("freellmapi", {}))

r = ca.post(
    "/api/admin/ia/control",
    json={
        "groq_activo": False,
        "flm_activo": True,
        "flm_modelo": "  meta/llama-3.2-90b-vision-instruct  ",
        "ia_cadena": ["groq", "freellmapi", "inventado"],
    },
)
d = (r.get_json() or {}).get("control") or {}
ok("POST control 200", r.status_code == 200)
ok("interruptor groq apagado guardado", d.get("groq", {}).get("activo") is False)
ok(
    "orden guardado y filtrado (basura fuera, local añadido)",
    d.get("orden") == ["groq", "freellmapi", "local"],
    str(d.get("orden")),
)
ok(
    "modelo recortado (sin espacios)",
    d.get("freellmapi", {}).get("modelo") == "meta/llama-3.2-90b-vision-instruct",
    str(d.get("freellmapi", {})),
)

r = ca.post("/api/admin/ia/control", json={"ia_cadena": []})
d = (r.get_json() or {}).get("control") or {}
ok(
    "orden vacío → cadena por omisión (nunca sin proveedores)",
    d.get("orden") == list(CAD.CADENA_POR_OMISION),
    str(d.get("orden")),
)

r = ca.post("/api/admin/ia/control", json={"ia_cadena": ["local", "freellmapi"]})
d = (r.get_json() or {}).get("control") or {}
ok(
    "«local» primero se respeta (el administrador decide)",
    d.get("orden") == ["local", "freellmapi"],
    str(d.get("orden")),
)

r = ca.post(
    "/api/admin/ia/control", json={"freellmapi_url": "http://servidor-ajeno:9999"}
)
ok(
    "URL ajena rechazada (independencia D-031)",
    r.status_code == 400,
    (r.get_json() or {}).get("error", ""),
)
r = ca.post("/api/admin/ia/control", json={"freellmapi_url": "http://localhost:31415"})
ok("URL loopback aceptada", r.status_code == 200)

# restaurar estado por omisión
ca.post(
    "/api/admin/ia/control",
    json={
        "groq_activo": True,
        "flm_activo": True,
        "flm_modelo": "",
        "ia_cadena": ["freellmapi", "groq", "local"],
    },
)

# ──────────────────────────────────────────────────────────────────────────────
seccion("3. cadena_ia: qué se intenta en cada petición")
# ──────────────────────────────────────────────────────────────────────────────
fij = CAD.fijar_cadena(["freellmapi", "groq", "local"])
ok("fijar_cadena normaliza", fij == ["freellmapi", "groq", "local"], str(fij))
ok("la cadena siempre contiene local", "local" in CAD.cadena_configurada())

Token_orig, Cat_orig, Pet_orig = (
    FLM.token_unificado,
    FLM.modelos_con_clave,
    FLM.peticion,
)
Sesion_orig = FLM._sesion_admin
ModelosPC_orig = FLM.modelos_para_chat
FLM._sesion_admin_real = SES_REAL = FLM._sesion_admin
FLM.token_unificado = lambda: None
ok(
    "sin token del router, FreeLLMAPI no se intenta (groq sigue)",
    CAD.a_intentar(usar_groq=True) == ["groq", "local"],
    str(CAD.a_intentar(usar_groq=True)),
)
FLM.token_unificado = lambda: "freellmapi-ficticia-para-prueba"
cfg = lds_auth._leer_json("config_ia.json", {}) or {}
ok(
    "con token y groq activo: la cadena completa",
    CAD.a_intentar(usar_groq=True) == ["freellmapi", "groq", "local"],
    str(CAD.a_intentar(usar_groq=True)),
)
cfg["groq_activo"] = True  # ya lo está tras restaurar
lds_auth._guardar_json("config_ia.json", cfg)
ok(
    "sin usar_groq el cliente NO activa Groq (compatibilidad previa)",
    CAD.a_intentar(usar_groq=False) == ["freellmapi", "local"],
    str(CAD.a_intentar(usar_groq=False)),
)
cfg["groq_activo"] = False
lds_auth._guardar_json("config_ia.json", cfg)
ok(
    "groq apagado no se intenta ni pidiéndolo",
    CAD.a_intentar(usar_groq=True) == ["freellmapi", "local"],
    str(CAD.a_intentar(usar_groq=True)),
)
cfg["groq_activo"] = True
lds_auth._guardar_json("config_ia.json", cfg)

# ──────────────────────────────────────────────────────────────────────────────
seccion("4. Gestión de IA: catálogo, claves y prueba (SIMULADO)")
# ──────────────────────────────────────────────────────────────────────────────
FLM._sesion_admin = lambda force=False: "tok-ficticio"


def _catalogo_falso(ok_=True, modelos=None, claves=None):
    def _p(ruta, datos=None, token=None, metodo=None, timeout=20):
        if "/api/models" in ruta:
            return (
                200,
                (
                    modelos
                    if modelos is not None
                    else [{"modelId": "m/ok", "platform": "nvidia", "enabled": True}]
                ),
                3,
            )
        if "/api/keys/" in ruta and metodo == "DELETE":
            return 200, {}, 2
        if "/api/keys" in ruta and datos is not None:
            return 201, {"maskedKey": "nvap...fict"}, 3
        if "/api/keys" in ruta:
            return 200, claves, 3
        return 404, {}, 1

    return _p


FLM.peticion = _catalogo_falso(
    claves=[
        {
            "id": "k1",
            "platform": "nvidia",
            "maskedKey": "nvap...fict",
            "status": "ok",
            "enabled": True,
        }
    ]
)

r = ca.get("/api/admin/ia/catalogo")
d = r.get_json() or {}
ok(
    "catálogo 200 con modelos",
    r.status_code == 200 and d.get("ok") is True,
    str(d)[:120],
)
ok(
    "marca plataforma con clave",
    any(p.get("con_clave") for p in d.get("plataformas", [])),
)

r = ca.get("/api/admin/ia/claves")
claves = (r.get_json() or {}).get("claves") or []
ok(
    "claves 200 y enmascaradas",
    r.status_code == 200 and len(claves) == 1 and claves[0]["mascara"] == "nvap...fict",
    str(claves),
)
ok("la clave completa no viaja al cliente", "ficticia-para-prueba" not in str(claves))

FLM.token_unificado = lambda: None
r = ca.post("/api/admin/ia/claves", json={"plataforma": "arxiv"})
ok("plataforma desconocida → 400", r.status_code == 400, str(r.status_code))
FLM.token_unificado = lambda: "freellmapi-ficticia-para-prueba"

# nvidia: usa la clave PROPIA (fichero 0600), nunca pide una nueva
# (LDS_DATOS ya es un directorio temporal: nada toca los datos reales)
CNV.instalar("nvapi-clave-propia-de-libraryds-0123456789")
r = ca.post("/api/admin/ia/claves", json={"plataforma": "nvidia"})
d = r.get_json() or {}
ok(
    "POST nvidia: usa la clave propia y devuelve máscara",
    r.status_code == 200 and d.get("mascara") == "nvap...fict",
    str(d)[:100],
)

# groq sin clave propia → 404 (no se inventa credencial)
RUTA_GROQ = os.path.join(CNV.dir_datos(), "secrets", "lds_groq_key")
os.makedirs(os.path.dirname(RUTA_GROQ), exist_ok=True)
if os.path.isfile(RUTA_GROQ):
    os.remove(RUTA_GROQ)
os.environ.pop("GROQ_API_KEY", None)
r = ca.post("/api/admin/ia/claves", json={"plataforma": "groq"})
ok("POST groq sin clave propia → 404 honesto", r.status_code == 404, str(r.status_code))
FLM._sesion_admin = lambda force=False: "tok-ficticio"

# DELETE de una clave
r = ca.delete("/api/admin/ia/claves/k1")
ok("DELETE clave 200", r.status_code == 200)

# probar chat: candidatos iterados cuando el catálogo caduca (SIMULADO)
LLAMADAS = []


def _probar_caducado(ruta, datos=None, token=None, metodo=None, timeout=20):
    if "/api/models" in ruta:
        return (
            200,
            [
                {"modelId": "m/caduco", "platform": "nvidia", "enabled": True},
                {"modelId": "m/vivo", "platform": "nvidia", "enabled": True},
            ],
            2,
        )
    if "/api/keys" in ruta:
        return (
            200,
            [
                {
                    "id": "k1",
                    "platform": "nvidia",
                    "maskedKey": "nvap...fict",
                    "status": "ok",
                    "enabled": True,
                }
            ],
            2,
        )
    LLAMADAS.append((datos or {}).get("model"))
    if (datos or {}).get("model") == "m/caduco":
        return 410, {"error": {"message": "end of life"}}, 5
    return 200, {"choices": [{"message": {"content": " ok "}}]}, 50


FLM.peticion = _probar_caducado
r = ca.post("/api/admin/ia/probar", json={})
d = r.get_json() or {}
ok(
    "probar 200 con el candidato vivo",
    r.status_code == 200 and d.get("ok") is True,
    str(d)[:120],
)
ok(
    "iteró: primero el caducado, luego el vivo",
    LLAMADAS == ["m/caduco", "m/vivo"],
    str(LLAMADAS),
)
ok("el texto se recorta", d.get("texto") == "ok", repr(d.get("texto")))

# 429: no insiste con todos los candidatos (error de otro tipo)
LLAMADAS2 = []


def _probar_429(ruta, datos=None, token=None, metodo=None, timeout=20):
    if "/api/models" in ruta:
        return (
            200,
            [
                {"modelId": "m/a", "platform": "nvidia", "enabled": True},
                {"modelId": "m/b", "platform": "nvidia", "enabled": True},
                {"modelId": "m/c", "platform": "nvidia", "enabled": True},
            ],
            2,
        )
    if "/api/keys" in ruta:
        return (
            200,
            [
                {
                    "id": "k1",
                    "platform": "nvidia",
                    "maskedKey": "nvap...f",
                    "status": "ok",
                    "enabled": True,
                }
            ],
            2,
        )
    LLAMADAS2.append((datos or {}).get("model"))
    return 429, {"error": {"message": "cooldown"}}, 5


FLM.peticion = _probar_429
r = ca.post("/api/admin/ia/probar", json={})
d = r.get_json() or {}
ok(
    "429 → falla sin agotar todos los candidatos",
    r.status_code == 502 and d.get("ok") is False and len(LLAMADAS2) == 1,
    "llamadas=%s" % LLAMADAS2,
)
ok(
    "el error real llega al cliente",
    "cooldown" in str(d.get("error")),
    str(d.get("error"))[:80],
)

FLM._sesion_admin = lambda force=False: "tok-ficticio"

# ──────────────────────────────────────────────────────────────────────────────
seccion("5. /consultar con failover real (D-032)")
# ──────────────────────────────────────────────────────────────────────────────
# 5a) el router propio responde: gana FreeLLMAPI
FLM.modelos_para_chat = lambda limite=6, funcion=None: ["m/vivo"]
FLM.token_unificado = lambda: "freellmapi-ficticia-para-prueba"


def _chat_ok(ruta, datos=None, token=None, metodo=None, timeout=20):
    if "/v1/chat/completions" in ruta:
        return 200, {"choices": [{"message": {"content": "Hola."}}]}, 700
    return 404, {}, 1


FLM.peticion = _chat_ok
r = ca.post(
    "/consultar", json={"consulta": "Saluda en dos palabras", "usar_groq": False}
)
d = (r.get_json() or {}).get("data") or {}
ok(
    "con router vivo la respuesta es del router propio",
    d.get("proveedor") == "FreeLLMAPI (propio)" and d.get("respuesta") == "Hola.",
    str(d)[:120],
)
ok(
    "los intentos quedan registrados (transparencia)",
    len(d.get("intentos") or []) == 1 and d["intentos"][0]["ok"] is True,
    str(d.get("intentos")),
)

# 5b) el router propio falla (HTTP 0: caído): el suelo local responde
FLM.peticion = lambda ruta, datos=None, token=None, metodo=None, timeout=20: (
    0,
    None,
    40000,
)  # exactly lo observado con el cuelgue
r = ca.post("/consultar", json={"consulta": "¿Qué es un haiku?", "usar_groq": False})
d = (r.get_json() or {}).get("data") or {}
ok(
    "con el router caído, la consulta NUNCA queda sin respuesta",
    r.status_code == 200 and d.get("respuesta"),
    str(d)[:120],
)
ok(
    "cae al asistente local (suelo garantizado)",
    d.get("proveedor") == "LibraryDS local",
    str(d.get("proveedor")),
)
ok(
    "el intento fallido se registra con su motivo",
    len(d.get("intentos") or []) == 2 and d["intentos"][0]["ok"] is False,
    str(d.get("intentos")),
)

# 5c) router desactivado en Control: no se intenta
cfg = lds_auth._leer_json("config_ia.json", {}) or {}
cfg["flm_activo"] = False
lds_auth._guardar_json("config_ia.json", cfg)
r = ca.post("/consultar", json={"consulta": "hola", "usar_groq": False})
d = (r.get_json() or {}).get("data") or {}
ok(
    "con FreeLLMAPI desactivado, la cadena salta a local",
    d.get("proveedor") == "LibraryDS local" and len(d.get("intentos") or []) == 1,
    str(d.get("intentos")),
)
cfg["flm_activo"] = True
lds_auth._guardar_json("config_ia.json", cfg)

FLM.peticion, FLM.token_unificado, FLM.modelos_con_clave = (
    Pet_orig,
    Token_orig,
    Cat_orig,
)
FLM.modelos_para_chat = ModelosPC_orig
import inspect

FLM._sesion_admin = Sesion_orig  # la sección 6 usa la sesión REAL

# ──────────────────────────────────────────────────────────────────────────────
seccion("6. REAL contra la instancia propia (solo si se pide)")
# ──────────────────────────────────────────────────────────────────────────────
url_real = os.environ.get("LDS_FLM_REAL_URL")
if not url_real:
    ok(
        "real omitido: define LDS_FLM_REAL_URL para ejecutarlo",
        True,
        "SIMULADO/NINGUNO — sin router en local",
    )
else:
    cfg = lds_auth._leer_json("config_ia.json", {}) or {}
    cfg["freellmapi_url"] = url_real
    lds_auth._guardar_json("config_ia.json", cfg)
    FLM.base_url = lambda: url_real
    okv, det = FLM.ping()
    ok("REAL: el router propio responde", okv, str(det))
    # El lanzador (flm_arranque._sincronizar_token) siembra la clave
    # unificada en <LDS_DATOS>/freellmapi.token; aquí se hace igual, REAL.
    if not FLM.token_unificado():
        tok = FLM._sesion_admin(force=True)
        est, datos, _ = FLM.peticion("/api/settings/api-key", token=tok, timeout=20)
        clave = str((datos or {}).get("apiKey") or "") if est == 200 else ""
        if clave.startswith("freellmapi-"):
            FLM._escribe_token(clave)
            ok(
                "REAL: clave unificada sembrada (0600) como en producción",
                True,
                "freellmapi-…",
            )
        else:
            ok("REAL: el router no entregó clave unificada", False, "HTTP %s" % est)
    r = ca.get("/api/admin/ia/catalogo")
    ok(
        "REAL: catálogo legible por la API de Administración",
        r.status_code == 200,
        str((r.get_json() or {}).get("error"))[:80],
    )
    r = ca.post("/api/admin/ia/probar", json={})
    ok(
        "REAL: chat gratuito de pocos tokens por /api/admin/ia/probar",
        r.status_code == 200,
        str((r.get_json() or {}).get("error"))[:120],
    )

print("\n" + "═" * 74)
seccion("x. Asignación por ACCIÓN de Consultas IA (v3.20.18)")

# El panel ofrece una función por acción de Consultas IA y el servidor solo
# enseña los modelos que valen para cada tarea.
r = ca.get("/api/admin/ia")  # sesión de administrador
funciones = {f["id"]: f for f in (r.get_json() or {}).get("funciones", [])}
ok(
    "hay una función para el análisis de imagen",
    "consultas_imagen" in funciones,
    str(sorted(funciones)),
)
ok(
    "y otra para texto → imagen",
    "consultas_texto_imagen" in funciones,
    str(sorted(funciones)),
)
ok(
    "y para imagen → imagen",
    "consultas_imagen_imagen" in funciones,
    str(sorted(funciones)),
)
ok("y para mejorar imagen", "consultas_mejorar" in funciones, str(sorted(funciones)))
ok(
    "cada una declara qué tipo de modelo admite",
    funciones.get("consultas_imagen", {}).get("tipo") == "vision"
    and funciones.get("consultas_texto_imagen", {}).get("tipo")
    in ("generacion", "imagen"),
    str(funciones.get("consultas_imagen")),
)
ok(
    "las de texto siguen existiendo (no se rompe lo de siempre)",
    all(
        k in funciones
        for k in ("consultas", "literario", "editorial", "correccion", "traduccion")
    ),
    str(sorted(funciones)),
)

# La asignación es GLOBAL: vive en config_ia.json y la leen TODOS los usuarios.
import flm_admin as _F

lds_auth._guardar_json(
    "config_ia.json",
    {"flm_asignacion": {"consultas_imagen": "nvidia/modelo-vision"}},
    modo=0o600,
)
lds_auth.crear_usuario("otro_user", "ClaveOtro#2026", "free")
c2 = A.app.test_client()
c2.post(
    "/api/auth/login", json={"usuario": "otro_user", "contrasena": "ClaveOtro#2026"}
)
ok(
    "la asignación la ve un usuario distinto (es global)",
    _F._modelo_asignado("consultas_imagen") == "nvidia/modelo-vision"
    and _F.modelo_para_chat("consultas_imagen") == "nvidia/modelo-vision",
    _F._modelo_asignado("consultas_imagen"),
)

# El endpoint de asignación acepta las funciones nuevas.
r = ca.post(
    "/api/admin/ia/control",
    json={
        "asignar": {
            "funcion": "consultas_imagen_imagen",
            "modelo": "pixelster/flux-kontext",
        }
    },
)
ok(
    "se puede asignar un motor a imagen → imagen",
    r.status_code == 200
    and _F._modelo_asignado("consultas_imagen_imagen") == "pixelster/flux-kontext",
    r.get_data(as_text=True)[:120],
)

print("  Admin IA: %d correctas, %d fallos" % (len(OK), len(FALLO)))
print("═" * 74)
sys.exit(1 if FALLO else 0)
