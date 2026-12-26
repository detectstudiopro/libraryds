# LibraryDS — Autenticación, roles y administración (réplica del patrón de SkateDS).
#
# Diseño copiado deliberadamente de `servidor.py` de SkateDS (PBKDF2-SHA256
# con 200.000 iteraciones, sesiones por cookie con caducidad, roles
# free/pro/admin, bloqueo por fallos de login), pero con almacenes PROPIOS:
# aquí no se comparte NADA con SkateDS — ni ficheros, ni cookie, ni usuarios.
#
#   Cookie:   lds_sesion   (SkateDS usa mds_sesion)
#   Usuarios: backend/usuarios.json    (SkateDS: usuarios.json en su DATOS)
#   Sesiones: backend/sesiones.json
#   Claves Pro: backend/claves_pro.json
#   Clave IA:  backend/config_ia.json  (0600, nunca se sirve al cliente)
#
# El directorio de datos se puede redirigir con LDS_DATOS (lo usa el add-on
# de Home Assistant: /share/libraryds) y las pruebas (LDS_DATOS temporal).

import hashlib
import hmac
import json
import os
import re
import secrets
import threading
import time

# Iteraciones idénticas a SkateDS: mismo coste, mismo criterio.
SAL_ITER = 200_000
SES_DIAS = 30
COOKIE = "lds_sesion"
BLOQUEO_FALLOS = 10
BLOQUEO_SEGUNDOS = 120
ROLES = ("admin", "pro", "free")

_lock = threading.Lock()

# Bloqueos de login en memoria (como SkateDS): usuario -> {fallos, hasta}
_fallos = {}


def _d(nombre):
    """Ruta de un fichero de datos dentro del directorio de datos."""
    datos = os.environ.get("LDS_DATOS") or os.path.dirname(os.path.abspath(__file__))
    return os.path.join(datos, nombre)


def _leer_json(nombre, defecto):
    try:
        with open(_d(nombre), "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return defecto


def _guardar_json(nombre, datos, modo=0o600):
    """Escritura atómica (temporal + rename): nunca queda un fichero a medias."""
    ruta = _d(nombre)
    tmp = ruta + ".tmp"
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False, indent=1)
    os.chmod(tmp, modo)
    os.replace(tmp, ruta)


# ──────────────────────────────────────────────────────────────
# Contraseñas (PBKDF2, igual que SkateDS)
# ──────────────────────────────────────────────────────────────

def _hash(sal_hex, contrasena):
    return hashlib.pbkdf2_hmac(
        "sha256", contrasena.encode("utf-8"), bytes.fromhex(sal_hex), SAL_ITER
    ).hex()


def crear_usuario(usuario, contrasena, rol="free", email=""):
    usuario = str(usuario).strip()
    # Auditoria admin 2026-12-23: mateixa validació que el canvi de nom.
    # Sense això l'admin podia crear «x/y<script>» (trenca rutes i
    # confon la identitat) i un duplicat amb majúscules («VICTIMA» admin
    # al costat de «victima»).
    usuario, _motivo_nombre = nombre_valido(usuario)
    if _motivo_nombre:
        return None, _motivo_nombre
    if rol not in ROLES:
        return None, "rol no válido"
    if usuario.lower() == "invitado":
        # Reserva: las sesiones anónimas usan ese nombre. Sin esta reserva, una
        # cuenta real llamada «Invitado» recibiría las operaciones de cuenta
        # (métodos, vincular proveedor) de cualquier sesión de acceso Free.
        return None, "nombre de usuario reservado"
    if len(contrasena) < 8:
        return None, "la contraseña debe tener al menos 8 caracteres"
    correo = str(email or "").strip().lower()
    if correo and not email_valido(correo):
        return None, "correo no válido"
    with _lock:
        datos = _leer_json("usuarios.json", {"usuarios": []})
        if any(str(u.get("usuario") or "").lower() == usuario.lower()
               for u in datos["usuarios"]):
            return None, "ya existe ese usuario"
        if correo and any(str(u.get("email") or "").strip().lower() == correo
                          for u in datos["usuarios"]):
            # Un correo por cuenta: con dos cuentas compartiendo dirección, la
            # recuperación de contraseña acabaría reseteando la cuenta equivocada.
            return None, "ya existe una cuenta con ese correo"
        sal = secrets.token_hex(16)
        registro = {
            "id": "u_" + secrets.token_hex(8),
            "usuario": usuario,
            "email": correo,
            "sal": sal,
            "hash": _hash(sal, contrasena),
            "rol": rol,
            "estado": "activo",
            "creado": time.strftime("%Y-%m-%d"),
            "creado_ts": time.time(),
            # Pro creat per l'admin: 365 dies com la resta de vies Pro.
            # Abans pro_hasta=None = Pro permanent en rol_real però
            # «caducat» en pro_estado (incoherent).
            "pro_hasta": (time.time() + 365 * 86400) if rol == "pro" else None,
        }
        datos["usuarios"].append(registro)
        _guardar_json("usuarios.json", datos)
        return registro, None


def verificar(usuario, contrasena):
    """Devuelve el registro si el login es correcto, o (None, motivo)."""
    ahora = time.time()
    with _lock:
        bloqueo = _fallos.get(usuario)
        if bloqueo and bloqueo["hasta"] > ahora:
            return None, "bloqueado temporalmente por fallos de acceso"
        datos = _leer_json("usuarios.json", {"usuarios": []})
        u = next((x for x in datos["usuarios"]
                  if x.get("usuario") == usuario), None)
        if not u or u.get("estado") != "activo" \
                or not u.get("hash") or not u.get("sal"):
            # Coste PBKDF2 también cuando la cuenta no existe / no tiene
            # contraseña: sin esto, el tiempo de respuesta delata qué
            # nombres existen (enumeración). Comparación en tiempo constante.
            _hash("00" * 16, contrasena)
            _anotar_fallo(usuario, ahora)
            return None, "usuario o contraseña incorrectos"
        if not hmac.compare_digest(_hash(u["sal"], contrasena), u["hash"]):
            _anotar_fallo(usuario, ahora)
            return None, "usuario o contraseña incorrectos"
        _fallos.pop(usuario, None)
        reg = dict(u)
    # El Pro caducado baja a free en la práctica (el rol real se calcula al volar)
    return reg, None


def _anotar_fallo(usuario, ahora):
    b = _fallos.setdefault(usuario, {"fallos": 0, "hasta": 0.0})
    b["fallos"] += 1
    if b["fallos"] >= BLOQUEO_FALLOS:
        b["hasta"] = ahora + BLOQUEO_SEGUNDOS
        b["fallos"] = 0


# ──────────────────────────────────────────────────────────────
# Sesiones (cookie lds_sesion; persisten en sesiones.json)
# ──────────────────────────────────────────────────────────────

def nueva_sesion(usuario):
    token = secrets.token_hex(32)
    with _lock:
        sesiones = _leer_json("sesiones.json", {})
        ahora = time.time()
        # limpieza de caducadas
        sesiones = {t: s for t, s in sesiones.items()
                    if s.get("caduca", 0) > ahora}
        reg = {
            "caduca": ahora + SES_DIAS * 86400,
            "usuario": usuario["usuario"],
            "usuario_id": usuario["id"],
            "rol": rol_real(usuario),
        }
        # Prueba gratuita (v2.5.13): la sesión free lleva la fecha en la que
        # la prueba deja de servir, para poder avisar y cerrar las funciones
        # sin borrarle la sesión (puede activar una clave Pro).
        if reg["rol"] == "free":
            creado = usuario.get("creado_ts")
            if creado:
                try:
                    reg["prueba_caduca"] = float(creado) + PRUEBA_DIAS * 86400
                except (TypeError, ValueError):
                    pass
        sesiones[token] = reg
        _guardar_json("sesiones.json", sesiones)
    return token


def nueva_sesion_invitada(dispositivo="", ip="", prueba=None):
    """Acceso Free sin cuenta: sesión de rol «free» para el usuario «Invitado».
    No crea ni modifica ningún usuario: sirve el mismo tier que una cuenta
    free (nunca admin/pro) y caduca como las demás sesiones.

    Cada sesión anónima recibe su propio identificador (`invitado_id`): al
    caducar una cookie sin cierre explícito, la siguiente sesión anónima es una
    identidad DISTINTA y no debe heredar los datos de la anterior (v2.2.0).

    v2.5.13: la prueba se ata al DISPOSITIVO (`prueba`), con la misma caducidad
    de 7 días que una cuenta verificada. El acceso Free deja de ser entrada
    libre; si la prueba ya caducó, la sesión se abre igual para poder avisar y
    ofrecer la clave Pro."""
    token = secrets.token_hex(32)
    with _lock:
        sesiones = _leer_json("sesiones.json", {})
        ahora = time.time()
        sesiones = {t: s for t, s in sesiones.items()
                    if s.get("caduca", 0) > ahora}
        reg = {
            "caduca": ahora + SES_DIAS * 86400,
            "usuario": "Invitado",
            "usuario_id": None,
            "rol": "free",
            "invitada": True,
            "invitado_id": (prueba or {}).get("id")
                           or ("inv_" + secrets.token_hex(8)),
        }
        if prueba and prueba.get("inicio_ts"):
            try:
                reg["prueba_caduca"] = float(prueba["inicio_ts"]) \
                    + PRUEBA_DIAS * 86400
            except (TypeError, ValueError):
                pass
        sesiones[token] = reg
        _guardar_json("sesiones.json", sesiones)
    return token


def cerrar_sesion(token):
    if not token:
        return
    with _lock:
        sesiones = _leer_json("sesiones.json", {})
        sesiones.pop(token, None)
        _guardar_json("sesiones.json", sesiones)


def sesion_valida(token):
    """Devuelve la sesión (dict) si el token es válido, o None.

    El ROL se deriva de la cuenta en cada validación (patrón SkateDS): la
    sesión guarda el rol con el que se abrió, pero un ascenso, un descenso o
    un bloqueo deben aplicarse sin depender de haber revocado la sesión a
    tiempo. La revocación sigue existiendo como segunda defensa; esto cubre
    cualquier camino que cambie el rol sin ella (restauración de datos, edición
    directa del fichero, un endpoint futuro).

    Un fallo de lectura puntual NUNCA cierra la sesión: si no se puede demostrar
    el estado de la cuenta, se conserva el rol guardado."""
    if not token:
        return None
    sesiones = _leer_json("sesiones.json", {})
    s = sesiones.get(token)
    if not s or s.get("caduca", 0) < time.time():
        return None
    rol, vigente = _rol_efectivo(s)
    if not vigente:
        return None                      # cuenta bloqueada: sesión muerta
    if rol is not None:
        s["rol"] = rol
    # Prueba gratuita (v2.5.13): la sesión NO se destruye al caducar, se marca,
    # para que la aplicación pueda avisar y ofrecer la clave Pro (patrón
    # SkateDS). El cierre real de funciones lo aplica app.py.
    if s.get("rol") == "free" and s.get("prueba_caduca") \
            and time.time() > s["prueba_caduca"]:
        s["prueba_caducada"] = True
    return s


def _rol_efectivo(ses):
    """(rol_vigente, sesion_vigente) derivados de la cuenta de la sesión.

    · sesión anónima («Invitado»): rol «free» guardado, que nunca asciende.
    · cuenta: se busca por usuario_id. Bloqueada -> sesión inválida.
    · fichero ilegible o cuenta no encontrada: se conserva lo guardado (un
      fallo de lectura no debe expulsar a todos los usuarios a la vez)."""
    uid = ses.get("usuario_id")
    if not uid or ses.get("invitada"):
        return ses.get("rol", "free"), True
    u = usuario_por_id(uid)
    if u is None:
        # Auditoria 2026-12-23: si el fichero de cuentas SÍ se puede leer
        # y la cuenta no está, la cuenta fue borrada: la sesión muere.
        # Antes conservaba el rol guardado (una sesión admin de una
        # cuenta borrada por una vía sin revocación seguía siendo admin).
        # Solo un fichero ilegible conserva el rol (disponibilidad).
        datos = _leer_json("usuarios.json", None)
        if isinstance(datos, dict) and isinstance(datos.get("usuarios"), list):
            return None, False
        return ses.get("rol", "free"), True
    if u.get("estado") == "bloqueado":
        return None, False
    return rol_real(u), True


def sesion_de_token(token):
    """Sesión asociada a un token RECIÉN emitido: sirve para devolver en la
    respuesta de inicio de sesión la identidad que el servidor le ha asignado
    (la cookie aún no ha viajado, así que no se puede leer de la petición)."""
    if not token:
        return None
    with _lock:
        sesiones = _leer_json("sesiones.json", {})
    return sesiones.get(token)


def rol_real(usuario):
    """El rol efectivo: el Pro caducado se ve como free (patrón SkateDS)."""
    rol = usuario.get("rol", "free")
    if rol == "pro" and usuario.get("pro_hasta"):
        try:
            if time.time() > float(usuario["pro_hasta"]):
                return "free"
        except (TypeError, ValueError):
            pass
    return rol


def usuario_por_nombre(usuario):
    datos = _leer_json("usuarios.json", {"usuarios": []})
    u = next((x for x in datos["usuarios"] if x.get("usuario") == usuario), None)
    return dict(u) if u else None


def usuario_por_id(uid):
    """Cuenta por identificadorinterno (sirve para derivar el rol y el estado
    de una sesión sin fiarse de lo que la sesión guardó)."""
    if not uid:
        return None
    datos = _leer_json("usuarios.json", None)
    if not isinstance(datos, dict) or "usuarios" not in datos:
        return None
    u = next((x for x in datos["usuarios"] if x.get("id") == uid), None)
    return dict(u) if u else None


def nueva_sesion_prueba(reg):
    """Sesión de prueba gratuita verificada por correo (v2.5.13).

    Igual que la anónima: rol «free», nunca admin/pro, con la fecha de caduca
    de la prueba en la sesión."""
    token = secrets.token_hex(32)
    with _lock:
        sesiones = _leer_json("sesiones.json", {})
        ahora = time.time()
        sesiones = {t: s for t, s in sesiones.items()
                    if s.get("caduca", 0) > ahora}
        inicio = reg.get("inicio_ts") or ahora
        try:
            caduca = float(inicio) + PRUEBA_DIAS * 86400
        except (TypeError, ValueError):
            caduca = ahora + PRUEBA_DIAS * 86400
        sesiones[token] = {
            "caduca": ahora + SES_DIAS * 86400,
            "usuario": "Free",
            "usuario_id": None,
            "rol": "free",
            "invitada": True,
            "invitado_id": reg.get("id"),
            "prueba_caduca": caduca,
        }
        _guardar_json("sesiones.json", sesiones)
    return token


# ──────────────────────────────────────────────────────────────
# Prueba gratuita Free (v2.5.13) — patrón SkateDS, registro PROPIO
#
# LibraryDS mantiene su propio registro (`free_prueba.json`): la política de
# trial compartido entre aplicaciones sigue SIN autorizar (documento
# FREE-LIBRARYDS-COORDINACION.md de SkateDS), así que aquí no se copia ni se
# comparte ningún dato con el otro proyecto.
#
# Mecanismo reutilizado de SkateDS, probado allí:
#   · código por correo tecleado a mano (nunca enlace con token en la URL);
#   · código HASHEADO (PBKDF2) y de un solo uso;
#   · token de acceso de un solo uso que abre la sesión: el usuario_id jamás
#     es credencial;
#   · fechas de inicio y caduca en el SERVIDOR (7 días, configurables);
#   · límites antiasco: reenvío, envíos por hora, intentos por código, una
#     prueba por dispositivo y máximo de cuentas por red resumida;
#   · mismo mensaje de error falte el correo, falte el código o esté mal.
#
# La sesión anónima («Invitado») comparte el MISMO control: la prueba se ata
# al dispositivo, no hace falta correo para probar, y caduca igual. Así el
# acceso Free deja de ser entrada libre.
# ──────────────────────────────────────────────────────────────
PRUEBA_DIAS = 7
FREE_CODIGO_MINUTOS = 15
FREE_CODIGO_INTENTOS = 5
FREE_REENVIO_SEG = 60
FREE_ENVIOS_HORA = 5


def _free_leer():
    return _leer_json("free_prueba.json",
                      {"ip_sal": secrets.token_hex(16), "usuarios": {},
                       "codigos": {}, "accesos": {}})


def _free_guardar(d):
    _guardar_json("free_prueba.json", d)


def _free_ip_resumida(d, ip):
    """IP resumida con sal por instalación: sirve para contar pruebas por red
    sin guardar direcciones."""
    sal = (d.get("ip_sal") or "").encode("utf-8")
    return hashlib.sha256(sal + str(ip or "").encode("utf-8")).hexdigest()[:16]


def _free_dispositivo_id(dispositivo):
    """Identificador de dispositivo validado (como SkateDS): aleatorio,
    persistente en el navegador, sin datos personales."""
    d = str(dispositivo or "").strip()
    if not d or len(d) > 120 or not re.fullmatch(r"[A-Za-z0-9_:\-]+", d):
        return None
    return d


def _free_codigo_hash(uid, codigo):
    sal = ("lds-free-codigo:" + str(uid or "")).encode("utf-8")
    return hashlib.pbkdf2_hmac("sha256", str(codigo or "").encode("utf-8"),
                               sal, 120000).hex()


def _free_cfg():
    """Configuración de la prueba (valores por defecto del producto)."""
    return {"dias": PRUEBA_DIAS,
            "minutos": FREE_CODIGO_MINUTOS,
            "intentos": FREE_CODIGO_INTENTOS,
            "reenvio_seg": FREE_REENVIO_SEG,
            "envios_hora": FREE_ENVIOS_HORA}


def _free_evento(u, tipo, detalle=""):
    u.setdefault("eventos", []).append(
        {"t": round(time.time()), "tipo": tipo, "d": str(detalle)[:80]})


def _free_limpiar(d):
    """Caducados fuera: códigos y accesos usados o vencidos no se acumulan."""
    ahora = time.time()
    d["codigos"] = {k: v for k, v in d.get("codigos", {}).items()
                    if v.get("expira", 0) > ahora}
    d["accesos"] = {k: v for k, v in d.get("accesos", {}).items()
                    if v.get("expira", 0) > ahora}
    for u in d.get("usuarios", {}).values():
        u["eventos"] = u.get("eventos", [])[-20:]


def _free_por_dispositivo(d, dispositivo):
    return d["usuarios"].get(dispositivo)


def _free_por_email(d, email):
    email = str(email or "").strip().lower()
    if not email:
        return None
    return next((u for u in d["usuarios"].values()
                 if str(u.get("email") or "").lower() == email), None)


def _free_cuentas_por_ip(d, ip):
    ipr = _free_ip_resumida(d, ip)
    return sum(1 for u in d.get("usuarios", {}).values()
               if ipr in (u.get("ips") or {}))


def trial_restante(u, dias=None):
    """Segundos de prueba que le quedan a una cuenta Free."""
    if not u:
        return 0.0
    dias = PRUEBA_DIAS if dias is None else dias
    inicio = u.get("inicio_ts")
    if not inicio:
        return dias * 86400.0
    return max(0.0, dias * 86400 - (time.time() - float(inicio)))


def free_estado_publico(u, dias=None):
    """Estado de la prueba SIN exponer correo ni identificadores."""
    if not u:
        return {"estado": "pendiente", "verificada": False, "activa": False,
                "dias": PRUEBA_DIAS, "restante_s": 0}
    inicio = float(u.get("inicio_ts") or 0)
    verificada = bool(u.get("verificada"))
    restante = trial_restante(u, dias)
    if not verificada:
        estado = "pendiente"
    elif inicio and restante <= 0:
        estado = "expirada"
    else:
        estado = "activa"
    return {"estado": estado, "verificada": verificada,
            "activa": estado == "activa", "dias": PRUEBA_DIAS,
            "restante_s": round(restante)}


def free_solicitar(email, ip, dispositivo):
    """Pide un código por correo para la prueba (como SkateDS).

    Devuelve un dict con ok/estado/detalle. NO revela si el correo existe."""
    cfg = _free_cfg()
    email = str(email or "").strip().lower()
    if not email or "@" not in email or "." not in email.split("@")[-1]:
        return {"ok": False, "error": "correo no válido"}
    if len(email) > 200:
        return {"ok": False, "error": "correo no válido"}
    disp = _free_dispositivo_id(dispositivo)
    if not disp:
        return {"ok": False, "error": "dispositivo no reconocido"}
    ahora = time.time()
    with _lock:
        d = _free_leer()
        _free_limpiar(d)
        u = _free_por_email(d, email)
        if u:
            # límite de reenvío y envíos por hora
            envios = u.get("envios") or []
            if envios and ahora - max(envios) < cfg["reenvio_seg"]:
                return {"ok": False, "error": "ya se ha enviado un código hace "
                                              "poco; espera un minuto"}
            if len([e for e in envios if ahora - e < 3600]) >= cfg["envios_hora"]:
                return {"ok": False, "error": "demasiados códigos para este "
                                              "correo en la última hora"}
            if u.get("verificada"):
                # cuenta ya verificada: dispositivo conocido recupera la
                # prueba sin correo nuevo; uno nuevo exige código.
                if disp in (u.get("dispositivos") or {}):
                    token = secrets.token_hex(24)
                    d.setdefault("accesos", {})[token] = {
                        "uid": u["id"], "expira": ahora + 3600}
                    _free_guardar(d)
                    return {"ok": True, "estado": "activa",
                            "access_token": token,
                            "detalle": "prueba recuperada en este dispositivo"}
        else:
            # una prueba por dispositivo
            if _free_por_dispositivo(d, disp):
                return {"ok": False, "error": "este dispositivo ya ha utilizado "
                                              "una prueba gratuita"}
            if _free_cuentas_por_ip(d, ip) >= 5:
                return {"ok": False, "error": "hay demasiadas pruebas gratuitas "
                                              "asociadas a esta red"}
            u = {"id": "free_" + secrets.token_hex(8), "email": email,
                 "verificada": False, "inicio_ts": None,
                 "dispositivos": {}, "ips": {}, "eventos": [], "envios": []}
            d["usuarios"][disp] = u
            d["usuarios"][u["id"]] = u      # acceso también por id
        uid = u["id"]
        codigo = "".join(secrets.choice("0123456789")
                         for _ in range(6))
        d.setdefault("codigos", {})[uid] = {
            "hash": _free_codigo_hash(uid, codigo),
            "expira": ahora + cfg["minutos"] * 60,
            "intentos": 0}
        u["envios"] = ([e for e in (u.get("envios") or [])
                        if ahora - e < 3600] + [ahora])[-10:]
        ipr = _free_ip_resumida(d, ip)
        u.setdefault("ips", {})[ipr] = ahora
        u.setdefault("dispositivos", {})[disp] = ahora
        _free_evento(u, "codigo_enviado", "correo")
        _free_guardar(d)
    return {"ok": True, "estado": "pendiente", "codigo": codigo,
            "detalle": "código preparado"}


def free_verificar(email, codigo, ip, dispositivo):
    """Comprueba el código tecleado y abre la prueba (token de un solo uso).

    El mensaje de error es el MISMO falte el correo, falte el código o esté
    mal: nadie puede usar esta pantalla para descubrir qué correos existen."""
    cfg = _free_cfg()
    email = str(email or "").strip().lower()
    codigo = re.sub(r"\D", "", str(codigo or ""))
    disp = _free_dispositivo_id(dispositivo)
    if not email or not codigo or not disp:
        return {"ok": False, "error": "código no válido o caducado"}
    ahora = time.time()
    with _lock:
        d = _free_leer()
        u = _free_por_email(d, email)
        if not u:
            return {"ok": False, "error": "código no válido o caducado"}
        reg = (d.get("codigos") or {}).get(u["id"])
        if not reg:
            return {"ok": False, "error": "código no válido o caducado"}
        if reg.get("expira", 0) < ahora:
            d["codigos"].pop(u["id"], None)
            _free_guardar(d)
            return {"ok": False, "error": "código caducado; pide otro"}
        if int(reg.get("intentos", 0)) >= cfg["intentos"]:
            return {"ok": False, "error": "demasiados intentos; pide otro código"}
        if not hmac.compare_digest(reg.get("hash", ""),
                                   _free_codigo_hash(u["id"], codigo)):
            reg["intentos"] = int(reg.get("intentos", 0)) + 1
            _free_guardar(d)
            return {"ok": False, "error": "código no válido o caducado"}
        # Correcto: el código se gasta (no se puede reutilizar).
        d["codigos"].pop(u["id"], None)
        u["verificada"] = True
        if not u.get("inicio_ts"):
            u["inicio_ts"] = ahora
        u.setdefault("dispositivos", {})[disp] = ahora
        ipr = _free_ip_resumida(d, ip)
        u.setdefault("ips", {})[ipr] = ahora
        _free_evento(u, "verificada", "correo verificado con código")
        token = secrets.token_hex(24)
        d.setdefault("accesos", {})[token] = {"uid": u["id"],
                                              "expira": ahora + 3600}
        _free_guardar(d)
    return {"ok": True, "estado": "activa", "access_token": token,
            "free": free_estado_publico(u)}


def free_consumir_acceso(token):
    """Canjea el token de acceso de un solo uso y devuelve el registro."""
    with _lock:
        d = _free_leer()
        reg = (d.get("accesos") or {}).pop(str(token or ""), None)
        if not reg or reg.get("expira", 0) < time.time():
            _free_guardar(d)
            return None
        _free_guardar(d)
        return d["usuarios"].get(reg["uid"]) or \
            d["usuarios"].get(reg["uid"].replace("free_", ""))


def free_invitado_entrar(dispositivo, ip):
    """Prueba anónima atada al dispositivo («Invitado»).

    Comparte el control de 7 días: el primer uso abre la prueba y caduca como
    una cuenta verificada. No hace falta correo para probar, pero la prueba
    ya no es entrada libre."""
    disp = _free_dispositivo_id(dispositivo)
    if not disp:
        return None, "dispositivo no reconocido"
    ahora = time.time()
    with _lock:
        d = _free_leer()
        _free_limpiar(d)
        u = _free_por_dispositivo(d, disp)
        if u is None:
            u = {"id": "inv_" + secrets.token_hex(8), "email": "",
                 "verificada": True, "inicio_ts": ahora,
                 "dispositivos": {}, "ips": {}, "eventos": [], "envios": [],
                 "anonima": True}
            d["usuarios"][disp] = u
            d["usuarios"][u["id"]] = u
            _free_evento(u, "iniciada", "prueba anónima por dispositivo")
        u.setdefault("dispositivos", {})[disp] = ahora
        ipr = _free_ip_resumida(d, ip)
        u.setdefault("ips", {})[ipr] = ahora
        _free_guardar(d)
    return u, None


def cambiar_contrasena(usuario, actual, nueva, excepto_token=None,
                       sin_actual=False):
    """Cambia (o DEFINE) la contraseña de una cuenta.

    `sin_actual=True` solo se admite para cuentas sin contraseña (creadas por
    Google/Apple): les permite añadir un método de acceso alternativo sin
    conocer una contraseña previa que no existe.
    """
    reg = usuario_por_nombre(usuario)
    if not reg:
        return "la cuenta ya no existe"
    if reg.get("hash"):
        verificada, motivo = verificar(usuario, actual)
        if not verificada:
            return motivo or "contraseña actual incorrecta"
    elif not sin_actual:
        return ("esta cuenta no tiene contraseña: usa «Definir contraseña» "
                "para crear una")
    if len(nueva) < 8:
        return "la nueva contraseña debe tener al menos 8 caracteres"
    with _lock:
        datos = _leer_json("usuarios.json", {"usuarios": []})
        for u in datos["usuarios"]:
            if u.get("usuario") == usuario:
                u["sal"] = secrets.token_hex(16)
                u["hash"] = _hash(u["sal"], nueva)
                break
        _guardar_json("usuarios.json", datos)
    # Medida obligatoria tras cambio de contraseña: las sesiones antiguas
    # dejan de valer (se conserva solo la que está haciendo el cambio).
    revocar_sesiones(usuario, excepto_token)
    _evento("cambio_contrasena", usuario)
    return None


# ──────────────────────────────────────────────────────────────
# Recuperación de contraseña (v2.5.0)
#
# Token aleatorio (256 bits) enviado por correo; en disco solo se guarda su
# HASH SHA-256, un solo uso y caducidad corta (15 min). Si SMTP no está
# configurado (hoy no lo está), el enlace queda en un buzón local para el
# administrador y la respuesta al usuario NUNCA revela si el correo existe.
# ──────────────────────────────────────────────────────────────

RECUP_MINUTOS = 15
RECUP_MAX_PETICIONES = 3          # por ventana, por correo
RECUP_VENTANA = 15 * 60           # segundos
_limite_recup = {}                # correo -> [inicio_ventana, peticiones]
# Código de 6 cifras: misma validez que el enlace, un solo uso y un número
# limitado de intentos (fuerza bruta). En disco solo se guarda su HASH.
RECUP_CODIGO_INTENTOS = 5
_limite_codigo = {}               # usuario -> [inicio_ventana, intentos]

EVENTOS_MAX = 500


def _hash_token(token):
    return hashlib.sha256(str(token).encode("utf-8")).hexdigest()


def _evento(tipo, usuario):
    """Registro de auditoría local (sin secretos): qué pasó y cuándo."""
    try:
        with _lock:
            eventos = _leer_json("eventos_seguridad.json", [])
            eventos.append({"ts": time.strftime("%Y-%m-%d %H:%M:%S"),
                            "tipo": tipo, "usuario": usuario})
            _guardar_json("eventos_seguridad.json",
                          eventos[-EVENTOS_MAX:])
    except Exception:
        pass


def _recuperaciones():
    rec = _leer_json("recuperaciones.json", {})
    if not isinstance(rec, dict):
        rec = {}
    return rec


def _guardar_recuperaciones(rec):
    _guardar_json("recuperaciones.json", rec)


def _codigo_recup():
    """Código de 6 cifras (100000-999999), sin ceros a la izquierda."""
    return str(secrets.randbelow(900000) + 100000)


def _recup_clave_reg(reg):
    """Clave estable del registro de recuperación (la usan código y enlace)."""
    return reg.get("clave") or reg.get("email", "")


def solicitar_recuperacion(email, minutos=RECUP_MINUTOS):
    """Prepara la recuperación para `email`: enlace Y código de 6 cifras.

    Devuelve (datos, motivo). `datos` es None si no debe enviarse nada (límite
    de peticiones superado o correo inexistente): quien llama responde SIEMPRE
    igual, para no revelar si la dirección existe.

    El registro guarda el HASH del enlace y el HASH del código; ninguno de los
    dos valores viaja en claro. Un único registro activo por cuenta: al pedir
    uno nuevo, los anteriores caducan.
    """
    correo = str(email or "").strip().lower()
    if not correo:
        return None, "correo vacío"
    ahora = time.time()
    # Límite de peticiones (por correo): 3 por ventana de 15 minutos.
    marca = _limite_recup.setdefault(correo, [ahora, 0])
    if ahora - marca[0] > RECUP_VENTANA:
        marca[0], marca[1] = ahora, 0
    marca[1] += 1
    if marca[1] > RECUP_MAX_PETICIONES:
        return None, "límite de peticiones superado; inténtalo más tarde"
    # Limpieza de registros caducados: no acumulan restos viejos en disco.
    with _lock:
        rec = _recuperaciones()
        vivos = {h: v for h, v in rec.items() if v.get("caduca", 0) > ahora}
        if len(vivos) != len(rec):
            _guardar_recuperaciones(vivos)
    u = usuario_por_email(correo)
    if not u:
        return None, "sin cuenta con ese correo"   # respuesta externa: igual
    token = secrets.token_hex(32)
    codigo = _codigo_recup()
    con_proveedor = bool(metodos_acceso(u)["google"]
                         or metodos_acceso(u)["microsoft"]
                         or metodos_acceso(u)["apple"])
    with _lock:
        rec = _recuperaciones()
        # Un único registro activo por cuenta: los anteriores se invalidan.
        rec = {h: v for h, v in rec.items() if v.get("usuario") != u["usuario"]}
        clave = secrets.token_hex(8)
        reg = {
            "clave": clave,
            "usuario": u["usuario"], "email": correo,
            "token_hash": _hash_token(token),
            "codigo_hash": _hash_token(codigo),
            "codigo_intentos": 0,
            "caduca": ahora + minutos * 60,
            "creado": ahora,
            # Sin contraseña: la recuperación NO fija una (sería secuestrar la
            # cuenta con solo saber el correo). Se avisa por correo de que el
            # acceso es el proveedor; la respuesta HTTP no distingue nada.
            "sin_contrasena": not u.get("hash"),
            "proveedores": ("google" if metodos_acceso(u)["google"] else
                            "microsoft" if metodos_acceso(u)["microsoft"] else
                            "apple" if metodos_acceso(u)["apple"] else
                            None) if con_proveedor else None,
        }
        rec[_hash_token(token)] = reg
        _guardar_recuperaciones(rec)
    _evento("recuperacion_solicitada", u["usuario"])
    return {"token": token, "codigo": codigo, "caduca": reg["caduca"],
            "sin_contrasena": reg["sin_contrasena"],
            "proveedor": reg["proveedores"]}, None


def _rec_vivo(pid):
    """Registro de recuperación vivo por su hash, o None."""
    rec = _recuperaciones().get(pid)
    if not rec or rec.get("caduca", 0) < time.time():
        return None
    return rec


def _rec_por_token(token):
    if not token:
        return None
    return _rec_vivo(_hash_token(str(token).strip()))


def validar_codigo_recuperacion(email, codigo):
    """Comprueba el código de 6 cifras SIN consumirlo. (ok, motivo)

    Sirve para la pantalla «introduce el código»: solo cuando el código es
    correcto se muestra el formulario de la contraseña nueva. Los intentos
    fallidos se cuentan (5 como máximo): superado ese número, el código se
    invalida y hay que pedir otro.
    """
    correo = str(email or "").strip().lower()
    cifras = re.sub(r"\D", "", str(codigo or ""))
    if not correo or len(cifras) != 6:
        return False, "codigo no valido"
    ahora = time.time()
    with _lock:
        rec = _recuperaciones()
        cand = [r for r in rec.values()
                if r.get("usuario") and r.get("email") == correo
                and r.get("caduca", 0) > ahora]
        if not cand:
            return False, "codigo no valido"
        reg = cand[0]
        pid = next(h for h, v in rec.items() if v is reg)
        if hmac.compare_digest(reg.get("codigo_hash", ""),
                               _hash_token(cifras)):
            # Código correcto: se consume el intento fallido acumulado.
            reg["codigo_intentos"] = 0
            _guardar_recuperaciones(rec)
            return True, None
        reg["codigo_intentos"] = int(reg.get("codigo_intentos", 0)) + 1
        if reg["codigo_intentos"] >= RECUP_CODIGO_INTENTOS:
            rec.pop(pid, None)            # fuerza bruta: se invalida el código
            _guardar_recuperaciones(rec)
            return False, ("has fallado demasiadas veces: pide un código nuevo")
        _guardar_recuperaciones(rec)
        return False, "codigo no valido"


def _pid_por_codigo(email, codigo):
    """Clave del registro vivo asociado a (correo, código), o None."""
    correo = str(email or "").strip().lower()
    cifras = re.sub(r"\D", "", str(codigo or ""))
    if not correo or len(cifras) != 6:
        return None
    with _lock:
        rec = _recuperaciones()
        cand = [r for r in rec.values()
                if r.get("usuario") and r.get("email") == correo
                and r.get("caduca", 0) > time.time()]
        if not cand:
            return None
        reg = cand[0]
        if not hmac.compare_digest(reg.get("codigo_hash", ""),
                                   _hash_token(cifras)):
            return None
        return next(h for h, v in rec.items() if v is reg)


def validar_token_recuperacion(token):
    """Usuario asociado al token, o None si no vale (raso o caducado)."""
    reg = _rec_por_token(token)
    return reg.get("usuario") if reg else None


def consumir_recuperacion(token, nueva, email=None):
    """Consume el enlace o el código (un solo uso) y fija la contraseña nueva.

    Acepta tanto el token del enlace como el código de 6 cifras: los dos
    apuntan al mismo registro. Devuelve (ok, motivo). Invalida el registro
    usado, caduca las demás sesiones de la cuenta y registra el evento.
    """
    # ¿Qué nos han mandado? Un código de 6 cifras (con el correo) o el TOKEN
    # del enlace en claro. En disco solo hay HACES: el del token y el del código.
    if email and re.fullmatch(r"\d{6}", str(token).strip()):
        pid = _pid_por_codigo(email, token)
    elif token:
        pid = _hash_token(str(token).strip())
    else:
        pid = None
    if not pid:
        return False, "código o enlace no válido"
    if len(nueva or "") < 8:
        return False, "la contraseña debe tener al menos 8 caracteres"
    with _lock:
        rec = _recuperaciones()
        datos = rec.get(pid)
        if not datos:
            return False, "código o enlace no válido o ya utilizado"
        if datos.get("caduca", 0) < time.time():
            rec.pop(pid, None)
            _guardar_recuperaciones(rec)
            return False, "el código ha caducado; pide uno nuevo"
        if datos.get("sin_contrasena"):
            # Cuenta creada por Google/Microsoft: no se convierte el correo en
            # una credencial paralela (sería secuestrar la cuenta).
            rec.pop(pid, None)
            _guardar_recuperaciones(rec)
            return False, ("esta cuenta entró con un proveedor externo: entra "
                           "con él y define la contraseña en «Mi cuenta»")
        usuario = datos.get("usuario")
        rec.pop(pid, None)                    # un solo uso: se invalida ya
        _guardar_recuperaciones(rec)
        # se escribe el fichero COMPLETO ({"usuarios": [...]}), no la lista
        datos_usuarios = _leer_json("usuarios.json", {"usuarios": []})
        encontrado = False
        for u in datos_usuarios["usuarios"]:
            if u.get("usuario") == usuario:
                u["sal"] = secrets.token_hex(16)
                u["hash"] = _hash(u["sal"], nueva)
                encontrado = True
                break
        _guardar_json("usuarios.json", datos_usuarios)
        if not encontrado:
            return False, "la cuenta ya no existe"
    # FUERA del bloque con candado: revocar_sesiones y _evento también lo
    # toman (_lock NO es reentrante: llamarlos dentro colgaría la petición).
    revocar_sesiones(usuario)
    _evento("recuperacion_completada", usuario)
    return True, None


# ──────────────────────────────────────────────────────────────
# Nombre de usuario: perfil del proveedor y cambio con unicidad REAL
# ──────────────────────────────────────────────────────────────

NOMBRE_MIN = 3
NOMBRE_MAX = 40


def nombre_valido(nombre):
    """Normaliza y valida un nombre de usuario. Devuelve (nombre, motivo)."""
    n = re.sub(r"\s+", " ", str(nombre or "")).strip()
    if len(n) < NOMBRE_MIN:
        return None, "el nombre debe tener al menos %d caracteres" % NOMBRE_MIN
    if len(n) > NOMBRE_MAX:
        return None, "el nombre no puede pasar de %d caracteres" % NOMBRE_MAX
    if n.lower() == "invitado":
        return None, "nombre de usuario reservado"
    if not re.fullmatch(r"[A-Za-z0-9áéíóúüñÁÉÍÓÚÜÑ ._\-]+", n):
        return None, "el nombre tiene caracteres no permitidos"
    return n, None


def email_valido(correo):
    """Formato básico de correo (sin espacios ni saltos: también protege
    las cabeceras de los correos que se construyen con él)."""
    c = str(correo or "").strip()
    return bool(re.fullmatch(r"[^@\s<>\"']+@[^@\s<>\"']+\.[^@\s<>\"']+", c)) \
        and len(c) <= 254


def nombre_disponible(nombre):
    """True si ninguna cuenta usa ese nombre (insensible a mayúsculas)."""
    n = str(nombre or "").strip().lower()
    if not n:
        return False
    return not any(str(u.get("usuario", "")).strip().lower() == n
                   for u in _leer_json("usuarios.json", {"usuarios": []})["usuarios"])


def renombrar_usuario(usuario_actual, nuevo_nombre, id_cuenta=None):
    """Cambia el nombre visible de la cuenta. (ok, motivo)

    La unicidad se comprueba DENTRO del candado de escritura: dos peticiones
    simultáneas con el mismo nombre no pueden crear dos cuentas iguales. Las
    sesiones y los documentos van por identificador interno, así que el cambio
    no las afecta; las vinculaciones OAuth se apuntan al nombre nuevo.

    v3.20.24 · **carrera de concurrencia resuelta**. La identidad de la cuenta es
    su `id` (no cambia nunca), no su nombre (que es una etiqueta mutable). Antes,
    dos peticiones simultáneas de la MISMA cuenta —dos pestañas, un doble clic—
    se resolvían con un falso «Nombre de usuario ya en uso» para una de ellas:
    la petición lenta tenía guardada una copia obsoleta del nombre y, dentro ya
    del candado, veía el nombre que su propia cuenta acababa de ocupar como si
    fuera de otra persona. Ahora:
      · si el nombre pedido lo tiene la propia cuenta (comparado por `id`), no
        es un cambio: se acepta sin duplicar nada;
      · si el nombre de la cuenta ya no existe (otra pestaña la renombró hace un
        instante), se la busca por `id` en lugar de darla por perdida;
      · las sesiones y las vinculaciones se actualizan por identificador estable,
        no por el nombre que la petición traiga.
    """
    nombre, motivo = nombre_valido(nuevo_nombre)
    if motivo:
        return False, motivo
    with _lock:
        datos = _leer_json("usuarios.json", {"usuarios": []})
        # ¿Quién tiene ya ese nombre? Si es la propia cuenta, no es un cambio.
        ocupante = next((u for u in datos["usuarios"]
                         if str(u.get("usuario", "")).strip().lower()
                         == nombre.lower()), None)
        if ocupante is not None:
            misma_cuenta = ((id_cuenta and ocupante.get("id") == id_cuenta)
                            or ocupante.get("usuario") == usuario_actual)
            if misma_cuenta:
                return True, None            # ya es el suyo: no es un cambio
            return False, "Nombre de usuario ya en uso, prueba otro"
        # La cuenta se busca por id (estable); el nombre puede estar obsoleto.
        if id_cuenta:
            destino = next((u for u in datos["usuarios"]
                            if u.get("id") == id_cuenta), None)
        else:
            destino = next((u for u in datos["usuarios"]
                            if u.get("usuario") == usuario_actual), None)
        if destino is None:
            destino = next((u for u in datos["usuarios"]
                            if u.get("usuario") == usuario_actual), None)
        if destino is None:
            return False, "la cuenta ya no existe"
        nombre_anterior = destino.get("usuario") or usuario_actual
        destino["usuario"] = nombre
        _guardar_json("usuarios.json", datos)
        # Las sesiones guardan el nombre: se refrescan para no expulsarle. Se
        # actualizan por `usuario_id` (identificador estable de la sesión), así
        # que también se corrigen las que llegaron con el nombre anterior.
        sesiones = _leer_json("sesiones.json", {})
        cambia = False
        for t, s2 in sesiones.items():
            if s2.get("usuario_id") == destino.get("id"):
                s2["usuario"] = nombre
                cambia = True
        if cambia:
            _guardar_json("sesiones.json", sesiones)
        # Las vinculaciones OAuth apuntan al nombre de la cuenta (no guardan
        # id): se mueven tanto del nombre anterior real como del que traiga la
        # petición, por si una pestaña lo tenía obsoleto).
        v = _vinculaciones()
        mov = False
        for prov in v:
            for sub, n in list(v[prov].items()):
                if n in (nombre_anterior, usuario_actual):
                    v[prov][sub] = nombre
                    mov = True
        if mov:
            _guardar_json("vinculaciones.json", v)
    _evento("cambio_nombre", nombre)
    return True, None


# ──────────────────────────────────────────────────────────────
# Solicitudes de cuenta Pro (petición y aprobación administrativa)
# ──────────────────────────────────────────────────────────────

PRO_DIAS = 365
PRO_AVISO_DIAS = 7


def _solicitudes():
    d = _leer_json("solicitudes_pro.json", {"solicitudes": []})
    if not isinstance(d, dict) or not isinstance(d.get("solicitudes"), list):
        d = {"solicitudes": []}
    return d


def _guardar_solicitudes(d):
    _guardar_json("solicitudes_pro.json", d)


def pro_solicitar(usuario):
    """Crea una solicitud de cuenta Pro. (ok, motivo)

    Sin duplicados: si ya hay una pendiente para la cuenta, se devuelve tal
    cual. Un usuario NUNCA puede concederse Pro a sí mismo: solo el admin
    aprueba.
    """
    u = usuario_por_nombre(usuario)
    if not u:
        return False, "la cuenta ya no existe"
    if u.get("rol") == "admin":
        # Aprobarla degradaría al admin a pro (auditoria 2026-12-23:
        # si era el único, lockout administrativo total).
        return False, "la cuenta administradora no necesita Pro"
    # Un Pro vigente SÍ puede pedir renovación anticipada (la aprobación
    # suma 365 días a la vigencia que quede).
    with _lock:
        d = _solicitudes()
        if any(s.get("usuario") == usuario and s.get("estado") == "pendiente"
               for s in d["solicitudes"]):
            return False, "ya tienes una solicitud pendiente"
        d["solicitudes"].append({
            "usuario": usuario, "email": str(u.get("email") or ""),
            "estado": "pendiente", "pedida": time.time(),
            "resuelta": None, "admin": None, "motivo": None,
        })
        _guardar_solicitudes(d)
    _evento("pro_solicitada", usuario)
    return True, None


def pro_solicitudes(usuario=None):
    """Solicitudes (todas, o solo las de una cuenta)."""
    d = _solicitudes()["solicitudes"]
    if usuario is None:
        return list(d)
    return [s for s in d if s.get("usuario") == usuario]


def pro_resolver(usuario, aprobar, admin, motivo=""):
    """Aprueba o rechaza una solicitud. (ok, motivo)

    Aprobar fija el rol Pro y la vigencia real: 365 días desde hoy, o desde la
    fecha de fin anterior si la cuenta todavía estaba dentro (así la renovación
    no pierde los días ya pagados y tampoco se alarga sin aprobación).
    """
    if aprobar not in (True, False):
        return False, "decisión no válida"
    rechazada = False
    falta_cuenta = None
    with _lock:
        d = _solicitudes()
        sol = next((s for s in d["solicitudes"]
                    if s.get("usuario") == usuario
                    and s.get("estado") == "pendiente"), None)
        if not sol:
            return False, "no hay una solicitud pendiente para esa cuenta"
        if aprobar:
            # Comprobar la cuenta ANTES de marcar aprobada: antes una
            # cuenta borrada quedaba «aprobada» sin Pro, y un admin
            # quedaba degradado a pro.
            datos_prev = _leer_json("usuarios.json", {"usuarios": []})
            reg_prev = next((u for u in datos_prev["usuarios"]
                             if u.get("usuario") == usuario), None)
            if not reg_prev:
                falta_cuenta = True
            elif reg_prev.get("rol") == "admin":
                return False, "la cuenta administradora no se degrada a Pro"
            if falta_cuenta:
                return False, "la cuenta ya no existe"
        sol["estado"] = "aprobada" if aprobar else "rechazada"
        sol["resuelta"] = time.time()
        sol["admin"] = admin
        sol["motivo"] = motivo if not aprobar else None
        _guardar_solicitudes(d)
        if not aprobar:
            rechazada = True
        else:
            datos = _leer_json("usuarios.json", {"usuarios": []})
            reg = next((u for u in datos["usuarios"]
                       if u.get("usuario") == usuario), None)
            if not reg:
                falta_cuenta = True
            else:
                ahora = time.time()
                try:
                    hasta = float(reg.get("pro_hasta") or 0)
                except (TypeError, ValueError):
                    hasta = 0.0
                if hasta < ahora:
                    hasta = ahora
                    reg["pro_desde"] = ahora
                reg["pro_hasta"] = hasta + PRO_DIAS * 86400
                reg["rol"] = "pro"
                _guardar_json("usuarios.json", datos)
    # FUERA del bloque con candado: _evento también lo toma (_lock NO es
    # reentrante: llamarlo dentro colgaría la petición).
    if falta_cuenta:
        _evento("pro_solicitud_sin_cuenta", usuario)
        return False, "la cuenta ya no existe"
    _evento("pro_rechazada" if rechazada else "pro_aprobada", usuario)
    return True, None


def pro_estado(usuario):
    """Vigencia Pro de una cuenta: días restantes, fechas y estado."""
    u = usuario_por_nombre(usuario) or {}
    if u.get("rol") != "pro":
        return {"pro": False, "dias": 0, "desde": None, "hasta": None}
    try:
        hasta = float(u.get("pro_hasta") or 0)
    except (TypeError, ValueError):
        hasta = 0.0
    desde = u.get("pro_desde")
    if time.time() > hasta:                 # caducado: se ve como Free
        return {"pro": False, "dias": 0, "desde": desde, "hasta": hasta}
    return {"pro": True,
            "dias": max(1, int((hasta - time.time()) // 86400) + 1),
            "desde": desde, "hasta": hasta}


# ──────────────────────────────────────────────────────────────
# Aviso de expiración Pro: UN correo por ciclo, sin duplicados
# ──────────────────────────────────────────────────────────────

def _avisos_pro():
    d = _leer_json("avisos_pro.json", {"avisos": []})
    if not isinstance(d, dict) or not isinstance(d.get("avisos"), list):
        d = {"avisos": []}
    return d


def pro_aviso_pendiente(usuario):
    """True si toca avisar (quedan ≤7 días) y aún no se avisó en este ciclo.

    El «ciclo» es la fecha de fin: si el admin renueva, `pro_hasta` cambia y el
    aviso se puede volver a enviar (es una vigencia nueva). Un reinicio del
    servidor no vuelve a enviar nada porque el registro está en disco.
    """
    est = pro_estado(usuario)
    if not est["pro"] or est["dias"] > PRO_AVISO_DIAS:
        return False
    ciclo = str(int(est["hasta"] // 86400))
    d = _avisos_pro()
    ya = any(a.get("usuario") == usuario and a.get("ciclo") == ciclo
             for a in d["avisos"])
    return not ya


def pro_aviso_registrar(usuario, enviado):
    """Anota (o deshace) el envío del aviso de este ciclo."""
    est = pro_estado(usuario)
    ciclo = str(int((est["hasta"] or 0) // 86400))
    with _lock:
        d = _avisos_pro()
        if enviado:
            if not any(a.get("usuario") == usuario and a.get("ciclo") == ciclo
                       for a in d["avisos"]):
                d["avisos"].append({"usuario": usuario, "ciclo": ciclo,
                                    "ts": time.time()})
        else:
            d["avisos"] = [a for a in d["avisos"]
                           if not (a.get("usuario") == usuario
                                   and a.get("ciclo") == ciclo)]
        _guardar_json("avisos_pro.json", d)


# ──────────────────────────────────────────────────────────────
# Revocación de sesiones (v2.5.0)
# ──────────────────────────────────────────────────────────────

def revocar_sesiones(usuario, excepto=None, usuario_id=None):
    """Deja sin valor todas las sesiones de la cuenta (`excepto` se conserva).

    Casa por nombre O por id interno: tras un renombrado, una sesión con el
    nombre viejo también muere."""
    with _lock:
        sesiones = _leer_json("sesiones.json", {})
        restantes = {t: s for t, s in sesiones.items()
                     if (s.get("usuario") != usuario
                         and not (usuario_id
                                  and s.get("usuario_id") == usuario_id))
                     or t == excepto}
        if len(restantes) != len(sesiones):
            _guardar_json("sesiones.json", restantes)


# ──────────────────────────────────────────────────────────────
# Identidades externas: UNA cuenta interna, VARIOS métodos de acceso
# (v2.5.0) — Google y Apple por OpenID Connect validado en el servidor.
# No se vincula automáticamente por coincidencia de correo: requiere que la
# sesión activa lo pida (el usuario demuestra que controla ambas identidades).
# ──────────────────────────────────────────────────────────────

def _vinculaciones():
    v = _leer_json("vinculaciones.json", {})
    if not isinstance(v, dict):
        v = {}
    for proveedor in ("google", "microsoft", "apple"):
        if not isinstance(v.get(proveedor), dict):
            v[proveedor] = {}
    return v


def usuario_por_sub(proveedor, sub):
    """Usuario interno vinculado a un identificador estable del proveedor."""
    if not sub:
        return None
    sub = str(sub)
    v = _vinculaciones().get(proveedor, {})
    nombre = v.get(sub)
    return usuario_por_nombre(nombre) if nombre else None


def metodos_acceso(usuario):
    """Métodos de acceso de la cuenta: contraseña + proveedores vinculados."""
    if not usuario:
        return {"password": False, "google": None, "microsoft": None,
                "apple": None}
    v = _vinculaciones()
    return {
        "password": bool(usuario.get("hash")),
        "google": next((s for s, n in v["google"].items()
                        if n == usuario["usuario"]), None),
        "microsoft": next((s for s, n in v["microsoft"].items()
                           if n == usuario["usuario"]), None),
        "apple": next((s for s, n in v["apple"].items()
                       if n == usuario["usuario"]), None),
    }


def vincular_por_email_verificado(proveedor, sub, correo):
    """Vincula la identidad externa a la cuenta que ya tiene ESE correo.

    Solo se permite cuando el PROVEEDOR ha verificado el correo
    (`email_verified`): quien controla el buzón controla la cuenta. Sin esa
    prueba (Microsoft no siempre la envía) no se vincula nada: se pide entrar
    con la contraseña y vincular desde «Mi cuenta».

    Devuelve (registro, motivo). Si no hay cuenta con ese correo, (None, None):
    el flujo normal crea la cuenta nueva.
    """
    if not correo or "@" not in str(correo):
        return None, None
    existente = usuario_por_email(correo)
    if not existente:
        return None, None
    ok, motivo = vincular_externo(existente, proveedor, sub)
    if not ok:
        return None, motivo
    _evento(f"vinculacion_auto_{proveedor}", existente["usuario"])
    return existente, None


def vincular_externo(usuario, proveedor, sub):
    """Vincula un proveedor a la cuenta activa. (ok, motivo)"""
    if proveedor not in ("google", "microsoft", "apple"):
        return False, "proveedor no válido"
    if not sub:
        return False, "identidad del proveedor vacía"
    sub = str(sub)
    with _lock:
        v = _vinculaciones()
        dueno = v[proveedor].get(sub)
        if dueno and dueno != usuario["usuario"]:
            return False, "esa cuenta externa ya está vinculada a otro usuario"
        if any(n == usuario["usuario"] for n in v[proveedor].values()):
            return False, ("ya tienes una cuenta de este proveedor vinculada; "
                          "desvincúlala antes de vincular otra")
        v[proveedor][sub] = usuario["usuario"]
        _guardar_json("vinculaciones.json", v)
    _evento(f"vinculacion_{proveedor}", usuario["usuario"])
    return True, None


def desvincular_externo(usuario, proveedor):
    """Desvincula un proveedor. (ok, motivo)

    Impide quedarse sin NINGÚN método de acceso (cuenta inaccesible).
    La comprobación se hace con el registro LEÍDO DE DISCO dentro del candado,
    no con la copia que trae el llamador: si esa copia es vieja (la contraseña
    se acaba de definir en otra petición) el bloqueo sería falso.
    """
    if proveedor not in ("google", "microsoft", "apple"):
        return False, "proveedor no válido"
    with _lock:
        v = _vinculaciones()
        subs = [s for s, n in v[proveedor].items()
                if n == usuario["usuario"]]
        if not subs:
            return False, "no tienes ese proveedor vinculado"
        # estado REAL de la cuenta en este momento
        actual = usuario_por_nombre(usuario["usuario"])
        pendientes = _vinculaciones()
        for s in subs:
            pendientes[proveedor].pop(s, None)
        otros = [n for p in ("google", "microsoft", "apple")
                 for n in pendientes[p].values()
                 if n == usuario["usuario"]]
        if not (actual and actual.get("hash")) and not otros:
            return False, ("es tu único método de acceso: define una contraseña "
                           "antes de desvincularlo")
        _guardar_json("vinculaciones.json", pendientes)
    _evento(f"desvinculacion_{proveedor}", usuario["usuario"])
    return True, None


def usuario_por_email(email):
    """Usuario con ese correo (normalizado), o None."""
    correo = str(email or "").strip().lower()
    if not correo:
        return None
    datos = _leer_json("usuarios.json", {"usuarios": []})
    u = next((x for x in datos["usuarios"]
              if str(x.get("email") or "").strip().lower() == correo), None)
    return dict(u) if u else None


def nombre_desde_perfil(nombre, email=""):
    """Nombre visible a partir del perfil del proveedor (Google/Microsoft).

    Usa el nombre real cuando existe y es utilizable; si no, deriva uno estable
    del correo (la parte de antes de la @); como último recurso, el
    identificador `persona_…` de siempre. Nunca inventa un nombre que choque:
    la unicidad la resuelve `crear_usuario_externo`.
    """
    n = re.sub(r"\s+", " ", str(nombre or "")).strip()
    if nombre_valido(n)[0]:
        return n
    base = str(email or "").split("@")[0].strip()
    base = re.sub(r"[^A-Za-z0-9._\-]", "", base)[:24]
    if nombre_valido(base)[0]:
        return base
    return f"persona_{secrets.token_hex(6)}"


def crear_usuario_externo(email, proveedor, sub, nombre=None):
    """Cuenta interna nueva para una identidad externa ya validada.

    Nunca hereda privilegios: rol free y sin contraseña (el acceso sigue
    siendo por el proveedor hasta que la persona defina una). Devuelve
    (registro, motivo).

    El nombre se toma del PERFIL del proveedor cuando es utilizable; si está
    ocupado se añade un sufijo numérico (nunca se rechaza la entrada por ello).
    """
    if proveedor not in ("google", "microsoft", "apple") or not sub:
        return None, "identidad externa no válida"
    correo = str(email or "").strip().lower()
    base = nombre_desde_perfil(nombre, correo)
    with _lock:
        datos = _leer_json("usuarios.json", {"usuarios": []})
        usuario = base
        if any(x.get("usuario", "").lower() == usuario.lower()
               for x in datos["usuarios"]):
            for n in range(2, 100):
                candidato = "%s%d" % (base, n)
                if not any(x.get("usuario", "").lower() == candidato.lower()
                           for x in datos["usuarios"]):
                    usuario = candidato
                    break
            else:
                usuario = f"persona_{secrets.token_hex(6)}"
        registro = {
            "id": "u_" + secrets.token_hex(8),
            "usuario": usuario,
            "email": correo,
            "sal": None,            # sin contraseña: no se puede entrar con clave
            "hash": None,
            "rol": "free",          # nunca se heredan privilegios por OAuth
            "estado": "activo",
            "creado": time.strftime("%Y-%m-%d"),
            "creado_ts": time.time(),
            "pro_hasta": None,
        }
        datos["usuarios"].append(registro)
        _guardar_json("usuarios.json", datos)
        v = _vinculaciones()
        v[proveedor][str(sub)] = usuario
        _guardar_json("vinculaciones.json", v)
    _evento(f"alta_por_{proveedor}", usuario)
    return registro, None


# ──────────────────────────────────────────────────────────────
# Claves Pro (almacén propio; el admin las genera)
# ──────────────────────────────────────────────────────────────

def generar_claves_pro(n=1, dias=365):
    with _lock:
        claves = _leer_json("claves_pro.json", {"claves": []})
        nuevas = []
        for _ in range(max(1, min(50, int(n)))):
            clave = "LDS-" + secrets.token_hex(10).upper()
            registro = {"clave": clave, "creada": time.strftime("%Y-%m-%d"),
                        "usada_por": None, "usada_ts": None, "activa": True,
                        "dias": int(dias)}
            claves["claves"].append(registro)
            nuevas.append(clave)
        _guardar_json("claves_pro.json", claves)
        return nuevas


def activar_pro(usuario, clave):
    """Activa una clave Pro. Devuelve motivo de error o None.

    Auditoria 2026-12-23: todo bajo el mismo candado y la clave solo se
    consume si la cuenta existe, está activa y no es admin. Antes un
    invitado quemaba la clave y la ruta petaba con 500, y un admin que
    activaba una clave quedaba degradado a pro. La vigencia se SUMA a la
    que quede (renovar no pierde días)."""
    with _lock:
        datos = _leer_json("usuarios.json", {"usuarios": []})
        u = next((x for x in datos["usuarios"]
                  if x.get("usuario") == usuario), None)
        if not u:
            return "la cuenta ya no existe"
        if u.get("rol") == "admin":
            return "la cuenta administradora no necesita Pro"
        if u.get("estado") != "activo":
            return "la cuenta está bloqueada"
        claves = _leer_json("claves_pro.json", {"claves": []})
        reg = next((c for c in claves["claves"]
                    if hmac.compare_digest(str(c.get("clave") or ""),
                                           str(clave or ""))
                    and c.get("activa")), None)
        if not reg:
            return "clave no válida o ya usada"
        reg["activa"] = False
        reg["usada_por"] = usuario
        reg["usada_ts"] = time.time()
        _guardar_json("claves_pro.json", claves)
        ahora = time.time()
        try:
            hasta = float(u.get("pro_hasta") or 0)
        except (TypeError, ValueError):
            hasta = 0.0
        if hasta < ahora:
            hasta = ahora
            u["pro_desde"] = ahora
        u["rol"] = "pro"
        u["pro_hasta"] = hasta + 86400 * int(reg.get("dias", 365))
        _guardar_json("usuarios.json", datos)
    return None


# ──────────────────────────────────────────────────────────────
# Clave de IA (Groq) — fichero 0600, nunca se devuelve al cliente
# ──────────────────────────────────────────────────────────────

def groq_clave():
    """Clave Groq configurada por el admin, o la del entorno, o ''."""
    cfg = _leer_json("config_ia.json", {})
    return str(cfg.get("groq_api_key") or "") or os.environ.get("GROQ_API_KEY", "")


def fijar_groq_clave(clave):
    clave = str(clave or "").strip()
    cfg = _leer_json("config_ia.json", {})
    if clave:
        cfg["groq_api_key"] = clave
    else:
        cfg.pop("groq_api_key", None)
    _guardar_json("config_ia.json", cfg, modo=0o600)


def purgar_datos_cuenta(usuario):
    """Borra los datos de cuenta que van por NOMBRE (auditoria 2026-12-23).

    Sin esto, borrar una cuenta y recrear el mismo nombre heredaba
    solicitudes Pro, avisos, vinculaciones OAuth y recuperaciones del
    anterior. Los eventos de seguridad se conservan (son el registro del
    admin, no datos del usuario)."""
    with _lock:
        d = _solicitudes()
        d["solicitudes"] = [s for s in d["solicitudes"]
                            if s.get("usuario") != usuario]
        _guardar_solicitudes(d)
        a = _avisos_pro()
        a["avisos"] = [x for x in a["avisos"] if x.get("usuario") != usuario]
        _guardar_json("avisos_pro.json", a)
        v = _vinculaciones()
        for proveedor in v:
            v[proveedor] = {sub: u for sub, u in v[proveedor].items()
                            if u != usuario}
        _guardar_json("vinculaciones.json", v)
        rec = _recuperaciones()
        rec = {h: r for h, r in rec.items() if r.get("usuario") != usuario}
        _guardar_recuperaciones(rec)


def migrar_nombre_datos(viejo, nuevo):
    """Apunta al nombre nuevo los datos de cuenta que van por nombre."""
    if not viejo or viejo == nuevo:
        return
    with _lock:
        d = _solicitudes()
        for s in d["solicitudes"]:
            if s.get("usuario") == viejo:
                s["usuario"] = nuevo
        _guardar_solicitudes(d)
        a = _avisos_pro()
        for x in a["avisos"]:
            if x.get("usuario") == viejo:
                x["usuario"] = nuevo
        _guardar_json("avisos_pro.json", a)
        rec = _recuperaciones()
        for r in rec.values():
            if r.get("usuario") == viejo:
                r["usuario"] = nuevo
        _guardar_recuperaciones(rec)
        claves = _leer_json("claves_pro.json", {"claves": []})
        for c in claves.get("claves", []):
            if c.get("usada_por") == viejo:
                c["usada_por"] = nuevo
        _guardar_json("claves_pro.json", claves)


def resumen_usuarios():
    """Lista segura para el admin: sin sal ni hash."""
    datos = _leer_json("usuarios.json", {"usuarios": []})
    return [{k: u.get(k) for k in ("id", "usuario", "email", "rol", "estado",
                                   "creado", "pro_hasta")}
            for u in datos["usuarios"]]


def bootstrap_si_vacio():
    """Para el despliegue: si no hay usuarios, lo dice (no inventa claves)."""
    datos = _leer_json("usuarios.json", {"usuarios": []})
    return len(datos["usuarios"]) == 0
