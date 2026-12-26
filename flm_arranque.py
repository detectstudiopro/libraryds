# -*- coding: utf-8 -*-
"""Lanzador de FreeLLMAPI **propio de LibraryDS** en su servidor de producción.

Decisión D-031 (v3.20.0): SkateDS y LibraryDS disponen de instalaciones
INDEPENDIENTES de FreeLLMAPI en sus respectivos servidores de OuiHeberg.
Esta es la de LibraryDS: vive en el MISMO contenedor que LibraryDS
(gm59-mrs.ouiheberg.com), nunca comparte proceso, datos ni puerto con
SkateDS (que está en gm08-dc04.ouiheberg.com).

Procedimiento (idéntico en forma al que funcionó en SkateDS, reproducido
aquí con ficheros propios):

  1. `bin/node` (Node 24 oficial linux-x64, subido por SFTP) ejecuta
     `freellmapi/arrancar.mjs`, que arranca el router `server.mjs`.
  2. El router abre `127.0.0.1:31415` (SOLO loopback; jamás sale a Internet).
  3. Su base de datos vive en `<LDS_DATOS>/freellmapi/` (0700).
  4. Primera vez: `POST /api/auth/setup` crea la cuenta propia; después la
     clave unificada se copia a `<LDS_DATOS>/freellmapi.token` (0600).
  5. Un hilo vigiante cada 60 s relanza el router si muere (LibraryDS sigue
     funcionando aunque el router caiga: TODO está en try/except).

Regla de oro: **un fallo de FreeLLMAPI nunca impide arrancar LibraryDS.**
Todo lo que hace este módulo es optativo y degradable. Coste: 0 €.
"""

import importlib.util
import json
import os
import secrets
import sqlite3
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request

BASE = os.path.dirname(os.path.abspath(__file__))
BACKEND = os.path.join(BASE, "backend")
if BACKEND not in sys.path:
    sys.path.insert(0, BACKEND)

DIR_NODE = os.path.join(BASE, "bin")
RUTA_NODE = os.path.join(DIR_NODE, "node")
DIR_FLM = os.path.join(BASE, "freellmapi")
RUTA_ARRANCAR = os.path.join(DIR_FLM, "arrancar.mjs")
PUERTO = 31415

_dir_datos_cache = None
_lock_lanzamiento = threading.Lock()
_proceso = None
_intentos = 0
_ultima_lanzada = 0.0


def _datos():
    global _dir_datos_cache
    if _dir_datos_cache is None:
        _dir_datos_cache = (os.environ.get("LDS_DATOS")
                            or os.path.join(BASE, "..", "datos"))
        _dir_datos_cache = os.path.abspath(_dir_datos_cache)
    return _dir_datos_cache


def _dir_flm_datos():
    return os.path.join(_datos(), "freellmapi")


def _log(mensaje):
    """Registro sin secretos en `<LDS_DATOS>/freellmapi.log`."""
    try:
        ruta = os.path.join(_datos(), "freellmapi.log")
        marca = time.strftime("%Y-%m-%d %H:%M:%S")
        with open(ruta, "a", encoding="utf-8") as f:
            f.write("[%s] %s\n" % (marca, mensaje))
    except Exception:
        pass


def _importar_flm_admin():
    """Importa `backend/flm_admin.py` sin depeder del resto de la app."""
    ruta = os.path.join(BACKEND, "flm_admin.py")
    if not os.path.isfile(ruta):
        return None
    try:
        spec = importlib.util.spec_from_file_location("lds_flm_admin", ruta)
        modulo = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(modulo)
        return modulo
    except Exception as e:
        _log("flm_admin ilegible: %s" % type(e).__name__)
        return None


def _endurecer_permisos():
    """0700 en los directorios propios, 0600 en los ficheros sensibles."""
    try:
        os.makedirs(_dir_flm_datos(), exist_ok=True)
        os.chmod(_dir_flm_datos(), 0o700)
    except Exception:
        pass
    for ruta in ("freellmapi.token", "freellmapi_admin.json"):
        p = os.path.join(_datos(), ruta)
        if os.path.isfile(p):
            try:
                os.chmod(p, 0o600)
            except Exception:
                pass
    p = os.path.join(_dir_flm_datos(), "bootstrap.json")
    if os.path.isfile(p):
        try:
            os.chmod(p, 0o600)
        except Exception:
            pass


def _ruta_bd():
    return os.path.join(_dir_flm_datos(), "freeapi.db")


def _contar_usuarios():
    """Nº de cuentas del router, leyendo SU BD en solo lectura.

    Es la única forma fiable de saber si la cuenta propia existe: medido, una
    petición a un puerto que NO es el nuestro devuelve 409 («ya reclamada») y
    parecía éxito sin que nuestra instalación tuviera ninguna cuenta.
    None si no se puede saber (sin BD, a medio de migrar, sin tabla).
    """
    if not os.path.isfile(_ruta_bd()):
        return None
    try:
        con = sqlite3.connect("file:%s?mode=ro" % _ruta_bd(), uri=True,
                              timeout=5)
        try:
            con.execute("PRAGMA busy_timeout=5000")
            hay = con.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' "
                "AND name='users'").fetchone()
            if not hay:
                return None
            fila = con.execute("SELECT COUNT(*) FROM users").fetchone()
            return int(fila[0]) if fila else None
        finally:
            con.close()
    except Exception:
        return None


def _fijar_url_router(puerto):
    """Apunta `config_ia.json` al puerto REAL del router propio.

    Sin esto, `flm_admin.base_url()` lee la URL guardada o el puerto por
    omisión (31415) —que en el Mac ocupa la aplicación de escritorio—, y las
    operaciones de administración (bootstrap, token, catálogo) van a parar al
    router AJENO. Medido: `/api/auth/setup` devolvía 409 del proceso ajeno y la
    cuenta propia nunca se creaba.
    """
    if not puerto:
        return False
    try:
        import auth as lds_auth
        cfg = lds_auth._leer_json("config_ia.json", {}) or {}
        url = "http://127.0.0.1:%d" % puerto
        if str(cfg.get("freellmapi_url") or "").rstrip("/") == url:
            return True
        cfg["freellmapi_url"] = url
        lds_auth._guardar_json("config_ia.json", cfg)
        _log("freellmapi_url fijada en el puerto real del router propio")
        return True
    except Exception as e:
        _log("no se pudo fijar freellmapi_url: %s" % type(e).__name__)
        return False


def _ruta_pid():
    return os.path.join(_dir_flm_datos(), "router.pid")


def _pid_guardado():
    """PID del router que lanzó ESTE módulo, o None.

    Existe para no confundir «algo responde en el puerto» con «nuestro router
    está vivo». Medido en el Mac: la aplicación de escritorio FreeLLMAPI ocupa
    31415, así que `_disponible()` daba OK y `_preparar()` daba el arranque por
    bueno SIN haber lanzado nada. Con el PID propio se exige que el proceso sea
    el nuestro.
    """
    try:
        with open(_ruta_pid(), "r", encoding="utf-8") as f:
            pid = int((f.read() or "0").strip() or 0)
        return pid if pid > 0 else None
    except (OSError, ValueError):
        return None


def _pid_vivo(pid):
    if not pid:
        return False
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def _ruta_puerto_real():
    return os.path.join(DIR_FLM, "puerto-real.txt")


def _puerto_real():
    """Puerto que el router abrió de verdad (puede no ser el pedido).

    `listenWithScan` sube de puerto si el preferido está ocupado, así que el
    puerto real se lee de lo que escribió `arrancar.mjs`; nunca se supone.
    """
    try:
        with open(_ruta_puerto_real(), "r", encoding="utf-8") as f:
            return int((f.read() or "0").strip() or 0)
    except (OSError, ValueError):
        return 0


def _ruta_clave_cifrado():
    return os.path.join(_dir_flm_datos(), ".encryption-key")


def _clave_valida(clave):
    """El router exige EXACTAMENTE 64 caracteres hexadecimales (32 bytes).

    Lo comprobó el propio router al arrancar: con una clave de otra longitud
    aborta con «Invalid ENCRYPTION_KEY (env)». Por eso se valida aquí antes de
    pasarla, en vez de descubrirlo por el registro.
    """
    if not clave:
        return False
    if len(clave) != 64:
        return False
    try:
        int(clave, 16)
    except ValueError:
        return False
    return True


def _leer_clave_cifrado():
    """Clave de cifrado del router, leída de su fichero. Nunca se registra.

    El router la exige en producción; si no se le pasa, genera una clave de
    desarrollo local y lo advierte en su registro, lo que inutilizaría el
    cifrado entre reinicios si algún día guarda credenciales. Si el fichero
    tiene una clave inválida se devuelve "" para que se regenere, y se deja
    constancia: pasar una clave mala aborta el router.
    """
    try:
        with open(_ruta_clave_cifrado(), "r", encoding="utf-8") as f:
            clave = f.read().strip()
    except OSError:
        return ""
    if not _clave_valida(clave):
        _log("clave de cifrado inválida en .encryption-key: se regenerará")
        return ""
    return clave


def _asegurar_clave_cifrado():
    """Deja una clave de cifrado propia (0600) si la instalación no tiene una
    válida.

    Se genera aquí (64 hex exactos), se pone a 0600 y se pasa al hijo por el
    entorno: nunca se imprime ni se registra. Si ya existe una válida, no se
    toca.

    **No se genera una clave nueva si el entorno YA trae una** (`ENCRYPTION_KEY`
    puesta por un `.env` u otro mecanismo). Medido el riesgo: si el router
    cifra sus credenciales con una clave y al rearrancar recibe OTRA, esas
    credenciales quedan ilegibles. Mejor adopta la que haya.
    """
    if _leer_clave_cifrado():
        return
    existente = str(os.environ.get("ENCRYPTION_KEY") or "").strip()
    if _clave_valida(existente):
        return                      # ya hay una en el entorno: se respeta
    try:
        os.makedirs(_dir_flm_datos(), exist_ok=True)
        ruta = _ruta_clave_cifrado()
        tmp = ruta + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(secrets.token_hex(32) + "\n")
        os.chmod(tmp, 0o600)
        os.replace(tmp, ruta)
        os.chmod(ruta, 0o600)
        _log("clave de cifrado propia generada (.encryption-key, 0600)")
    except Exception as e:
        _log("no se pudo asegurar la clave de cifrado: %s" % type(e).__name__)


def _disponible(puerto=None):
    """(ok, detalle) del router PROPIO, en su puerto REAL.

    A propósito NO se usa `flm_admin.ping()`: ese interroga la URL guardada en
    `config_ia.json`, que puede apuntar a un puerto que ocupa OTRO proceso.
    Medido en el Mac: la aplicación de escritorio FreeLLMAPI responde en
    31415, así que el ping daba OK y `_preparar()` daba el arranque por bueno
    sin haber lanzado nada. Aquí se pregunta al puerto que abrió nuestro hijo.
    """
    puerto = puerto or _puerto_real() or PUERTO
    url = "http://127.0.0.1:%d/api/ping" % puerto
    t0 = time.time()
    try:
        with urllib.request.urlopen(url, timeout=6) as r:
            bruto = r.read().decode("utf-8", "replace")
        datos = json.loads(bruto) if bruto.strip() else {}
        return True, {"ok": True, "ms": round((time.time() - t0) * 1000),
                      "puerto": puerto,
                      "version": str((datos or {}).get("status") or "ok")}
    except Exception as e:
        return False, {"ok": False, "ms": round((time.time() - t0) * 1000),
                       "puerto": puerto, "error": type(e).__name__}


def _lanzar():
    """Arranca el router como proceso hijo propio (siempre en try/except)."""
    global _proceso, _intentos, _ultima_lanzada
    with _lock_lanzamiento:
        if _proceso is not None and _proceso.poll() is None:
            return True                      # ya corre (nuestro hijo vivo)
        if not (os.path.isfile(RUTA_NODE) and os.path.isfile(RUTA_ARRANCAR)):
            _log("faltan bin/node o freellmapi/arrancar.mjs; no se lanza")
            return False
        ahora = time.time()
        if ahora - _ultima_lanzada < 45 and _intentos >= 3:
            return False                     # freno: no dar golpes al servidor
        if ahora - _ultima_lanzada > 45:
            _intentos = 0
        # Variables que el router lee DE VERDAD (comprobadas en el bundle
        # FreeLLMAPI 0.16.3 y en `freellmapi/arrancar.mjs`):
        #   FL_HOST / FL_PORT   → a qué host y puerto se ata (y escanea hacia
        #                          arriba si ese puerto está ocupado)
        #   FREEAPI_DB_PATH     → su propia base de datos (nunca la de otro)
        #   CLIENT_DIST         → el panel web; sin ella no hay interfaz
        #   FL_TOKEN_RUTA       → dónde deja la clave unificada (0600)
        #   ENCRYPTION_KEY      → clave de cifrado, desde fichero y por entorno
        #   FREEAPI_DB_DIR_HARDENING=1 → endurece el directorio de datos
        entorno = dict(os.environ)
        entorno.update({
            "NODE_ENV": "production",
            "HOST": "127.0.0.1",
            "FL_HOST": "127.0.0.1",
            "FL_PORT": str(PUERTO),
            "FREEAPI_DB_PATH": os.path.join(_dir_flm_datos(), "freeapi.db"),
            "CLIENT_DIST": os.path.join(DIR_FLM, "client-dist"),
            "FL_TOKEN_RUTA": os.path.join(_datos(), "freellmapi.token"),
            "FREEAPI_DB_DIR_HARDENING": "1",
        })
        clave = _leer_clave_cifrado()
        if clave:
            entorno["ENCRYPTION_KEY"] = clave
        try:
            log = open(os.path.join(_dir_flm_datos(), "router.out"), "a",
                       encoding="utf-8")
            _proceso = subprocess.Popen(
                [RUTA_NODE, "arrancar.mjs"],
                cwd=DIR_FLM, env=entorno,
                stdout=log, stderr=subprocess.STDOUT,
                stdin=subprocess.DEVNULL,
                start_new_session=True, close_fds=True)
            _ultima_lanzada = ahora
            _intentos += 1
            try:
                os.makedirs(_dir_flm_datos(), exist_ok=True)
                with open(_ruta_pid(), "w", encoding="utf-8") as f:
                    f.write("%d\n" % _proceso.pid)
            except OSError:
                pass
            _log("router lanzado (pid %s, intento %d)"
                 % (_proceso.pid, _intentos))
            return True
        except Exception as e:
            _log("fallo al lanzar el router: %s" % type(e).__name__)
            return False


def _bootstrap(flm_admin):
    """Primera vez: crea la cuenta propia y sincroniza la clave unificada."""
    ruta_boot = os.path.join(_dir_flm_datos(), "bootstrap.json")
    cred = None
    try:
        with open(ruta_boot, "r", encoding="utf-8") as f:
            cred = json.load(f)
    except Exception:
        cred = None
    if not isinstance(cred, dict) or not cred.get("email"):
        return False
    estado, datos, _ = flm_admin.peticion(
        "/api/auth/setup",
        {"email": cred["email"], "password": cred["password"]},
        timeout=30)
    # El HTTP no basta: un 409 puede venir de un proceso AJENO que ocupa el
    # puerto. La única prueba de que la cuenta propia existe es la BASE DE
    # DATOS del router (medido: daba 409 del proceso ajeno y la cuenta propia
    # nunca se creaba, pero el bootstrap se consumía igual).
    usuarios = _contar_usuarios()
    if usuarios is not None and usuarios > 0:
        _log("cuenta propia verificada en la base de datos (%d usuario(s))"
             % usuarios)
    elif estado in (200, 201) and usuarios == 0:
        _log("setup devolvió %s pero la BD sigue sin cuentas: no se consume "
             "el bootstrap" % estado)
        return False
    elif estado not in (200, 201, 409):
        _log("setup del router: HTTP %s (se reintentará)" % estado)
        return False
    # credenciales propias de LibraryDS para «Gestión de IA» (0600)
    destino = os.path.join(_datos(), "freellmapi_admin.json")
    with open(destino, "w", encoding="utf-8") as f:
        json.dump({"email": cred["email"], "password": cred["password"]},
                  f)
    os.chmod(destino, 0o600)
    try:
        os.rename(ruta_boot, ruta_boot + ".consumido")
        _log("bootstrap consumido; cuenta propia creada")
    except Exception:
        pass
    return True


def _sincronizar_token(flm_admin):
    """Copia la clave unificada de la BD a `<LDS_DATOS>/freellmapi.token`."""
    try:
        tok = flm_admin._sesion_admin(force=True)
        if not tok:
            return False
        estado, datos, _ = flm_admin.peticion("/api/settings/api-key",
                                              token=tok, timeout=20)
        clave = str((datos or {}).get("apiKey") or "") if estado == 200 else ""
        if not clave.startswith("freellmapi-"):
            return False
        if clave != flm_admin.token_unificado():
            flm_admin._escribe_token(clave)
            _log("clave unificada sincronizada en freellmapi.token (0600)")
        return True
    except Exception as e:
        _log("sincronización de token fallida: %s" % type(e).__name__)
        return False


def _operativo():
    """¿Está operativo el router PROPIO? (no vale que otro ocupe el puerto).

    Devuelve (ok, detalle). Exige las dos cosas: que algo responda en el
    puerto Y que ese algo sea el proceso que lanzó este módulo (hijo vivo o
    PID guardado vivo). Sin la segunda condición, «responde el puerto» se
    confunde con «nuestro router funciona», que es lo que ocurría cuando la
    aplicación de escritorio FreeLLMAPI ya ocupaba el 31415 en el Mac.
    """
    propio = (_proceso is not None and _proceso.poll() is None)
    if not propio:
        pid = _pid_guardado()
        propio = _pid_vivo(pid)
    if not propio:
        return False, {"motivo": "sin proceso propio"}
    puerto = _puerto_real()
    if not puerto:
        # Sin puerto publicado, el hijo aún está migrando/cargando catálogo.
        # No se mira el puerto por omisión: lo puede ocupar otro proceso.
        return False, {"motivo": "el router aun no abrio su puerto"}
    ok, det = _disponible(puerto)
    if not ok:
        return False, det
    return True, det


def _preparar():
    """Orden completo: permisos → clave → lanzar → bootstrap → token."""
    _endurecer_permisos()
    _asegurar_clave_cifrado()
    ok, det = _operativo()
    if not ok:
        _lanzar()
        # El router tarda (migraciones + catálogo de cientos de modelos):
        # se le dan hasta 90 s antes de darlo por perdido.
        for _ in range(45):
            time.sleep(2)
            ok, det = _operativo()
            if ok:
                break
    if not ok:
        _log("el router no responde aún (%s)" % str(det)[:80])
        return False
    puerto = _puerto_real() or PUERTO
    _log("router respondiendo en 127.0.0.1:%d (%s)"
         % (puerto, str(det)[:80]))
    # ANTES de tocar la API de administración: apuntar la configuración al
    # puerto REAL. Si no, todo va al puerto por omisión, que puede ocuparlo
    # otro proceso (medido con la app de escritorio FreeLLMAPI en el 31415).
    _fijar_url_router(puerto)
    flm_admin = _importar_flm_admin()
    if flm_admin is None:
        return True
    # La cuenta se crea si faltan credenciales O si la base de datos propia
    # no tiene ningún usuario: en los dos casos la instalación no puede
    # administrarse. (Medido: con credenciales escritas pero BD vacía, la
    # cuenta no existía y «Gestión de IA» no podía entrar.)
    usuarios = _contar_usuarios()
    if flm_admin.credenciales_admin() is None or usuarios == 0:
        _bootstrap(flm_admin)
    _sincronizar_token(flm_admin)
    _modelo_por_defecto()
    return True


def _modelo_por_defecto():
    """Fija `flm_modelo` en `config_ia.json` SOLO si no existe.

    Raíz medida en el rehearsal: el catálogo sincronizado trae modelos
    caducados (NVIDIA 410 «end of life») y el primer candidato al azar
    dispara el cooldown del router. Elegir el modelo a conciencia — y no
    borrarlo jamás si el administrador lo cambia — evita el problema sin
    listas de palabras ni parches: es la selección normal de modelo."""
    try:
        import auth as lds_auth
        cfg = lds_auth._leer_json("config_ia.json", {}) or {}
        if str(cfg.get("flm_modelo") or "").strip():
            return
        cfg["flm_modelo"] = "meta/llama-3.2-90b-vision-instruct"
        lds_auth._guardar_json("config_ia.json", cfg)
        _log("flm_modelo por omisión fijado en config_ia.json")
    except Exception as e:
        _log("no se pudo fijar flm_modelo: %s" % type(e).__name__)


def _vigilar():
    """Hilo: cada 60 s comprueba el router; si muere, lo relanza."""
    while True:
        time.sleep(60)
        try:
            global _proceso
            ok, _ = _operativo()
            if ok:
                continue
            vivo = _proceso is not None and _proceso.poll() is None
            if vivo:
                continue                      # proceso nuestro pero aún sin HTTP
            _log("router caído; reintento de relanzado")
            _lanzar()
            time.sleep(8)
            ok2, _ = _operativo()
            if ok2:
                flm_admin = _importar_flm_admin()
                if flm_admin and flm_admin.credenciales_admin():
                    _sincronizar_token(flm_admin)
        except Exception:
            pass                              # la vigilia jamás se cae


def asegurar():
    """Punto de entrada llamado desde `wsgi.py`. Nunca lanza excepciones."""
    if sys.platform != "linux":
        return False                          # solo en el servidor (producción)
    if not os.path.isfile(RUTA_NODE):
        return False                          # sin instalación: LibraryDS igual
    try:
        threading.Thread(target=_arranque_seguro, daemon=True,
                         name="lds-flm").start()
        return True
    except Exception:
        return False


def _arranque_seguro():
    try:
        _preparar()
        threading.Thread(target=_vigilar, daemon=True,
                         name="lds-flm-vigia").start()
    except Exception as e:
        _log("arranque seguro abortado: %s" % type(e).__name__)
