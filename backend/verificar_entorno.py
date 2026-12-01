#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
LibraryDS — Verificación de entorno para despliegue.

Comprueba, SIN ARRANCAR NADA por defecto, que la máquina donde va a
correr LibraryDS cumple los requisitos:

  1. Python >= 3.10
  2. Dependencias: flask, flask_cors, certifi (obligatorias);
     pyspellchecker, pypdf, PIL, docx (degradación elegante,
     se avisan si faltan)
  3. tesseract + idioma spa (OCR de imágenes; opcional)
  4. LDS_DATOS: escribible (por defecto, la propia carpeta backend/)
  5. FRONTEND: index.html presente
  6. Sintaxis de app.py y auth.py
  7. Puerto configurado libre (LIBRARYDS_PORT, por defecto 5002)
  8. Con --arrancar: prueba real aislada (LDS_DATOS temporal y puerto
     libre efímero) que levanta app.py, llama a /health y comprueba que
     la ruta de autenticación responde. Es la misma técnica de las
     pruebas de integración (puerto propio, datos propios).

Uso:
    python3 verificar_entorno.py
    python3 verificar_entorno.py --arrancar
    python3 verificar_entorno.py --json

Salida: 0 si todo lo obligatorio pasa; 1 si falla algo obligatorio.
"""

import argparse
import json
import os
import shutil
import socket
import subprocess
import sys
import sysconfig
import tempfile
from pathlib import Path

AQUI = Path(__file__).resolve().parent

OBLIGATORIAS = ("flask", "flask_cors", "certifi")
OPCIONALES = ("spellchecker", "pypdf", "PIL", "docx")


def _modulo_disponible(nombre):
    try:
        __import__(nombre)
        return True, ""
    except Exception as exc:
        return False, str(exc)


def comprobar_python():
    version = sys.version_info
    ok = version >= (3, 10)
    return ok, f"Python {version.major}.{version.minor}.{version.micro}"


def comprobar_dependencias():
    resultado = {"obligatorias": {}, "opcionales": {}}
    todo_ok = True
    for modulo in OBLIGATORIAS:
        ok, detalle = _modulo_disponible(modulo)
        resultado["obligatorias"][modulo] = {"ok": ok, "detalle": detalle}
        todo_ok = todo_ok and ok
    for modulo in OPCIONALES:
        ok, detalle = _modulo_disponible(modulo)
        resultado["opcionales"][modulo] = {"ok": ok, "detalle": detalle}
    return todo_ok, resultado


def comprobar_tesseract():
    ruta = shutil.which("tesseract")
    if not ruta:
        return False, "tesseract no encontrado (OCR de imágenes no disponible)"
    try:
        salida = subprocess.run(
            [ruta, "--list-langs"], capture_output=True, text=True, timeout=15
        )
        idiomas = salida.stdout.splitlines()
        spa = any(l.strip() == "spa" for l in idiomas)
        return True, (
            f"tesseract en {ruta}; spa {'OK' if spa else 'NO instalado'}"
        )
    except Exception as exc:
        return False, f"tesseract presente pero falló: {exc}"


def comprobar_datos():
    datos = Path(os.environ.get("LDS_DATOS") or AQUI)
    try:
        datos.mkdir(parents=True, exist_ok=True)
        prueba = datos / ".prueba_escritura"
        prueba.write_text("ok", encoding="utf-8")
        prueba.unlink()
        return True, f"LDS_DATOS={datos} escribible"
    except Exception as exc:
        return False, f"LDS_DATOS={datos} NO escribible: {exc}"


def comprobar_frontend():
    frontend = Path(os.environ.get("LDS_FRONTEND") or (AQUI.parent / "frontend"))
    indice = frontend / "index.html"
    if indice.is_file():
        return True, f"frontend OK: {indice}"
    return False, f"falta {indice}"


def comprobar_sintaxis():
    fallos = []
    for nombre in ("app.py", "auth.py"):
        ruta = AQUI / nombre
        if not ruta.is_file():
            fallos.append(f"{nombre}: no existe")
            continue
        proc = subprocess.run(
            [sys.executable, "-m", "py_compile", str(ruta)],
            capture_output=True, text=True, timeout=30,
        )
        if proc.returncode != 0:
            fallos.append(f"{nombre}: {proc.stderr.strip()[:200]}")
    if fallos:
        return False, "; ".join(fallos)
    return True, "app.py y auth.py compilan"


def _puerto_libre(puerto):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(1.0)
        return s.connect_ex(("127.0.0.1", puerto)) != 0


def comprobar_puerto():
    puerto = int(os.environ.get("LIBRARYDS_PORT", "5002"))
    if _puerto_libre(puerto):
        return True, f"puerto {puerto} libre"
    return False, f"puerto {puerto} OCUPADO (¿ya hay una instancia?)"


def prueba_arranque_aislada():
    """Levanta app.py con datos temporales y puerto efímero; prueba /health."""
    import time
    import urllib.request

    with tempfile.TemporaryDirectory(prefix="lds_verif_") as temporal:
        datos = Path(temporal) / "datos"
        datos.mkdir()
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            puerto = s.getsockname()[1]

        env = dict(os.environ)
        env.update({
            "LDS_DATOS": str(datos),
            "LIBRARYDS_PORT": str(puerto),
            "LIBRARYDS_HOST": "127.0.0.1",
        })
        proc = subprocess.Popen(
            [sys.executable, str(AQUI / "app.py")],
            env=env, cwd=str(AQUI),
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        try:
            base = f"http://127.0.0.1:{puerto}"
            estado_salud = None
            for _ in range(25):
                time.sleep(0.4)
                try:
                    with urllib.request.urlopen(
                        base + "/health", timeout=2
                    ) as respuesta:
                        estado_salud = respuesta.read().decode()[:120]
                    break
                except Exception:
                    continue
            if estado_salud is None:
                return False, "la app no respondió a /health en el arranque aislado"
            peticion = urllib.request.Request(
                base + "/api/auth/login",
                data=b"{}",
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            try:
                with urllib.request.urlopen(peticion, timeout=3) as r:
                    codigo_login = r.status
            except urllib.error.HTTPError as exc:
                codigo_login = exc.code
            if codigo_login not in (400, 401):
                return False, (
                    f"/api/auth/login respondió {codigo_login}; "
                    "se esperaba 400/401 con credenciales vacías"
                )
            return True, (
                f"arranque aislado OK: /health={estado_salud}, "
                f"login sin credenciales={codigo_login}"
            )
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except Exception:
                proc.kill()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--arrancar", action="store_true",
                        help="ejecuta además la prueba de arranque aislado")
    parser.add_argument("--json", action="store_true",
                        help="salida en JSON (para scripts)")
    argumentos = parser.parse_args()

    comprobaciones = []
    ok, detalle = comprobar_python()
    comprobaciones.append(("python", ok, detalle))
    ok_deps, detalle_deps = comprobar_dependencias()
    comprobaciones.append(("dependencias", ok_deps, detalle_deps))
    ok, detalle = comprobar_tesseract()
    comprobaciones.append(("tesseract", ok, detalle))
    ok, detalle = comprobar_datos()
    comprobaciones.append(("datos", ok, detalle))
    ok, detalle = comprobar_frontend()
    comprobaciones.append(("frontend", ok, detalle))
    ok, detalle = comprobar_sintaxis()
    comprobaciones.append(("sintaxis", ok, detalle))
    ok, detalle = comprobar_puerto()
    comprobaciones.append(("puerto", ok, detalle))
    if argumentos.arrancar:
        ok, detalle = prueba_arranque_aislada()
        comprobaciones.append(("arranque_aislado", ok, detalle))

    obligatorias_fallidas = [
        nombre for nombre, ok, _ in comprobaciones
        if not ok and nombre in ("python", "dependencias", "datos",
                                 "frontend", "sintaxis")
    ]
    global_ok = not obligatorias_fallidas

    if argumentos.json:
        print(json.dumps({
            "ok": global_ok,
            "fallan_obligatorias": obligatorias_fallidas,
            "comprobaciones": [
                {"nombre": n, "ok": o, "detalle": d}
                for n, o, d in comprobaciones
            ],
        }, ensure_ascii=False, indent=2))
    else:
        print("LibraryDS — verificación de entorno")
        print("=" * 46)
        for nombre, ok, detalle in comprobaciones:
            marca = "✅" if ok else ("⚠️ " if nombre in ("tesseract", "puerto")
                                     else "❌")
            print(f"{marca} {nombre:18} {detalle}")
            if nombre == "dependencias" and isinstance(detalle, dict):
                for grupo in ("obligatorias", "opcionales"):
                    for modulo, info in detalle[grupo].items():
                        estado = "OK" if info["ok"] else "FALTA"
                        print(f"     · {modulo:16} {estado}")
        print("=" * 46)
        if global_ok:
            print("RESULTADO: apto para LibraryDS")
        else:
            print(f"RESULTADO: NO apto — fallan: {obligatorias_fallidas}")

    return 0 if global_ok else 1


if __name__ == "__main__":
    sys.exit(main())
