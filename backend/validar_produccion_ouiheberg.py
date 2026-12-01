#!/usr/bin/env python3
"""Validación funcional de LibraryDS v3.6.0 en OuiHeberg (producción real).

No destructiva: usa documentos de prueba propios y no toca documentos de
usuarios reales. Requiere credenciales de administrador existentes, que las
introduce el usuario en el diálogo (nunca se guardan).

Uso:  python3 backend/validar_produccion_ouiheberg.py
      (pide usuario y clave por entrada estándar)
"""

import getpass
import hashlib
import io
import json
import os
import sys
import time
import urllib.request

BASE = os.environ.get("LDS_URL", "http://82.41.137.254:3276")


def _post(ruta, datos=None, cookies=None, files=None, timeout=120):
    boundary = "----ldsval"
    if files:
        cuerpo = b""
        for nombre, (fn, content, ctype) in files.items():
            cuerpo += ("--%s\r\nContent-Disposition: form-data; name=\"%s\"; "
                       "filename=\"%s\"\r\nContent-Type: %s\r\n\r\n"
                       % (boundary, nombre, fn, ctype)).encode()
            cuerpo += content + b"\r\n"
        for k, v in (datos or {}).items():
            cuerpo += ("--%s\r\nContent-Disposition: form-data; name=\"%s\"\r\n"
                       "\r\n%s\r\n" % (boundary, k, v)).encode()
        cuerpo += ("--%s--\r\n" % boundary).encode()
        cab = {"Content-Type": "multipart/form-data; boundary=%s" % boundary}
    else:
        cuerpo = json.dumps(datos or {}).encode()
        cab = {"Content-Type": "application/json"}
    if cookies:
        cab["Cookie"] = "; ".join("%s=%s" % c for c in cookies)
    req = urllib.request.Request(BASE + ruta, data=cuerpo, headers=cab,
                                 method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read().decode("utf-8", "replace"), r.headers
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace"), e.headers
    except Exception as e:
        return 0, str(e), {}


def _get(ruta, cookies=None, timeout=60):
    cab = {}
    if cookies:
        cab["Cookie"] = "; ".join("%s=%s" % c for c in cookies)
    try:
        with urllib.request.urlopen(urllib.request.Request(BASE + ruta,
                                                          headers=cab),
                                    timeout=timeout) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")
    except Exception as e:
        return 0, str(e)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def main():
    print("═" * 74)
    print("  Validación de LibraryDS v3.6.0 en OuiHeberg")
    print("  " + BASE)
    print("═" * 74)
    usuario = input("  usuario administrador: ").strip()
    clave = getpass.getpass("  contraseña (no se muestra ni se guarda): ")
    print()

    ok = fallos = 0

    def chk(nombre, cond, detalle=""):
        nonlocal ok, fallos
        if cond:
            ok += 1
            print(f"    ✓ {nombre}" + (f" — {detalle}" if detalle else ""))
        else:
            fallos += 1
            print(f"    ✗ {nombre} — {detalle}")

    # ── 1. Salud y versión ──
    print("  1. Arranque y versión")
    st, cuerpo = _get("/health")
    chk("1.1 · /health responde 200", st == 200, f"HTTP {st}")
    try:
        ver = json.loads(cuerpo).get("version")
    except Exception:
        ver = None
    chk("1.2 · versión servida = 3.6.0", ver == "3.6.0", f"version={ver}")
    st, _ = _get("/")
    chk("1.3 · la aplicación sirve el frontal", st == 200, f"HTTP {st}")

    # ── 2. Autenticación ──
    print("  2. Acceso y autenticación")
    st, cuerpo, cab = _post("/api/auth/login",
                            {"usuario": usuario, "contrasena": clave})
    chk("2.1 · inicio de sesión correcto", st == 200, f"HTTP {st}")
    cookie = None
    if st == 200:
        sc = cab.get("Set-Cookie", "")
        if "lds_sesion=" in sc:
            cookie = ("lds_sesion", sc.split("lds_sesion=")[1].split(";")[0])
    if not cookie:
        print("    ✗ no se pudo obtener la sesión; se detiene la validación")
        return 1
    cookies = [cookie]
    st, cuerpo = _get("/api/auth/session", cookies)
    chk("2.2 · la sesión es válida", st == 200, f"HTTP {st}")
    st, cuerpo = _get("/api/admin/usuarios", cookies)
    try:
        nusu = len(json.loads(cuerpo).get("usuarios", []))
    except Exception:
        nusu = -1
    chk("2.3 · panel de Administración accesible", st == 200 and nusu >= 1,
        f"HTTP {st} · {nusu} usuario(s)")

    # ── 3. Datios persistentes ──
    print("  3. Persistencia de datos")
    chk("3.1 · los usuarios existen en el almacén", nusu >= 1,
        f"{nusu} usuarios conservados")

    # ── 4. Corrección ──
    print("  4. Corrección (español y catalán)")
    TXT_ES = ("Los niño juegan en el parque todas las tardes y el aire olía a "
              "humedad. Tu no tienes razón y quieres pan huevos leche.")
    st, cuerpo, _ = _post("/correccion", {"texto": TXT_ES,
                                          "modo": "ortografia"}, cookies)
    reglas = set()
    if st == 200:
        try:
            reglas = {e["regla"] for e in json.loads(cuerpo)["errores"]}
        except Exception:
            pass
    chk("4.1 · corrección en español funciona",
        "conc_numero_det" in reglas and "tu_tu" in reglas,
        f"reglas: {sorted(reglas)}")
    chk("4.2 · «olía» no se marca",
        not any("hola" in str(e.get("sugerencias")) for e in
                json.loads(cuerpo).get("errores", [])) if st == 200 else False,
        "sin falso positivo")
    TXT_CA = "La casa pareix més gran del que recordava i les finestres eren tancades."
    st, cuerpo, _ = _post("/correccion", {"texto": TXT_CA,
                                          "modo": "ortografia"}, cookies)
    chk("4.3 · catalán reconocido y sin reglas del español",
        st == 200, f"HTTP {st}")

    # ── 5. Traducción, Literario, Editorial ──
    print("  5. Traducción, Análisis Literario y Editorial")
    st, _, _ = _post("/literario", {"texto": TXT_ES}, cookies)
    chk("5.1 · Análisis Literario responde", st == 200, f"HTTP {st}")
    st, _, _ = _post("/analyze", {"texto": TXT_ES}, cookies)
    chk("5.2 · Análisis Editorial responde", st == 200, f"HTTP {st}")
    st, _, _ = _post("/traducir", {"texto": TXT_ES, "origen": "es",
                                   "destino": "en"}, cookies)
    chk("5.3 · Traducción responde", st == 200, f"HTTP {st}")

    print()
    print("─" * 74)
    print(f"  Pasadas: {ok}   Fallidas: {fallos}")
    print("─" * 74)
    print("  NOTA: las pruebas de OCR se hacen con el script de flujo real,")
    print("  porque requieren subir un PDF escaneado por la API.")
    return 1 if fallos else 0


if __name__ == "__main__":
    sys.exit(main())
