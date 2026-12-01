# -*- coding: utf-8 -*-
"""Construye el paquete de despliegue de LibraryDS DESDE CERO (v3.20.1).

No reutiliza ningún paquete anterior: copia del árbol vivo, aplica las
exclusiones, verifica lo copiado y genera manifiesto + hash global.

QUÉ EXCLUYE (y por qué):
  · `backend/*.json`          → TODOS son almacenes de DATOS, no código:
                                 `config_ia.json` lleva credenciales,
                                 `usuarios.json`/`sesiones.json` son cuentas.
                                 En producción viven en `/datos/`, propios.
  · `backend/secrets/`        → credenciales (nunca viajan).
  · `backend/uploads/` 445 MB y `backend/uploads.cuarentena/` 48 MB
                               → documentos de prueba y BASURA de prueba
                                 (`g50.bin.basura_de_prueba_50MB`). El paquete
                                 anterior los arrastraba: aquí no.
  · `__pycache__/`, `*.pyc`   → cachés.
  · `*.bak*`, `*.tmp`, `*.log`, `.DS_Store` → copias y temporales del árbol.
  · `versiones/`, `.backups/`, `.git` → no son aplicación.

Uso:  python3 herramientas/construir_paquete.py [--seco]
"""
import fnmatch
import hashlib
import os
import shutil
import sys
import time

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DESTINO_BASE = os.path.join(RAIZ, "versiones")

# Árbol que se copia tal cual (dir, destino relativo).
COPIAS_DIRECTAS = [
    ("frontend", "frontend"),
    ("backend/datos", "backend/datos"),
    ("backend/terceros", "backend/terceros"),
    ("backend/pruebas_documentos", "backend/pruebas_documentos"),
    ("pruebas_frontend", "pruebas_frontend"),
    ("COLA-TRABAJO-ESPECIFICACIONES", "COLA-TRABAJO-ESPECIFICACIONES"),
    # Runtime propio de FreeLLMAPI (v3.20.2): sin esto el router no arranca.
    ("bin", "bin"),
    ("freellmapi/client-dist", "freellmapi/client-dist"),
    ("freellmapi/node_modules", "freellmapi/node_modules"),
]

# Ficheros sueltos (raíz del repo → raíz del paquete).
FICHEROS_RAIZ = [
    "version.txt", "requirements.txt", "flm_arranque.py",
    "wsgi.py", "app.py",                       # si existen: entrada WSGI
    "CHANGELOG.md", "PROGRESO.md", "DOCUMENTACION-TECNICA.md",
    "ESCRITOR-SEGUIMIENTO.md", "COLA-TRABAJO.md", "OCR-LOCAL.md",
    "REVERSION.md", "Registro-de-continuidad-y-decisiones.md",
    "02-LibraryDS-Estado-y-continuidad.md",
    "PROCEDIMIENTO-DESPLIEGUE-SFTP-OUIPANEL.md",
    "VERIFICACION-AUDITORIA-v3.20.1.md",
    "DESPLIEGUE-v3.20.1.md", "DESPLIEGUE-v3.20.2.md",
    "freellmapi/server.mjs", "freellmapi/arrancar.mjs",
]

# Exclusiones sobre la ruta relativa del fichero.
EXCLUIR = [
    "*/uploads/*", "*/uploads.cuarentena/*",
    "__pycache__/*", "*.pyc", "*.pyo",
    "*.bak", "*.bak*", "*.tmp", "*.log", "*.bak_*",
    ".DS_Store", "*/.DS_Store",
    "*/secrets/*",
    "versiones/*", ".backups/*", ".git/*",
    # TODO fichero .json de backend es un almacén de datos.
    "backend/*.json",
    # Basura de prueba conocida.
    "*.basura_de_prueba*",
    # ── Estado en TIEMPO DE EJECUCIÓN del router FreeLLMAPI ──────────────
    # La base de datos, la clave de cifrado, el token unificado y el puerto
    # descubierto los crea el router YA EN EL SERVIDOR. Enviarlos desde aquí
    # haría que la instancia heredara la identidad de otra instalación.
    "freellmapi/*.db", "freellmapi/*.db-*", "freellmapi/backups/*",
    "freellmapi/.encryption-key*", "freellmapi/puerto-real.txt",
    "freellmapi/*.token", "freellmapi/router.out", "freellmapi/router.pid",
    "freellmapi/arranque.lock",
]


def excluido(rel):
    for pat in EXCLUIR:
        if fnmatch.fnmatch(rel, pat):
            return True
    return False


def sha256_y_tamano(ruta):
    h = hashlib.sha256()
    total = 0
    with open(ruta, "rb") as f:
        for bloque in iter(lambda: f.read(1024 * 1024), b""):
            total += len(bloque)
            h.update(bloque)
    return h.hexdigest(), total


def copiar(origen, destino):
    shutil.copy2(origen, destino)
    os.chmod(destino, 0o644)


def main():
    seco = "--seco" in sys.argv
    version = open(os.path.join(RAIZ, "version.txt"),
                   encoding="utf-8").read().strip()
    sello = time.strftime("%Y%m%d_%H%M%S")
    destino = os.path.join(DESTINO_BASE,
                           "paquete_v%s_despliegue_%s" % (version, sello))
    print("  Paquete destino: %s" % destino)
    print("  Versión: %s" % version)
    if not seco:
        os.makedirs(destino, exist_ok=True)
    archivos = []          # (ruta_relativa, destino_absoluta, origen)

    # 1. directorios
    for src, dst in COPIAS_DIRECTAS:
        raiz_src = os.path.join(RAIZ, src)
        if not os.path.isdir(raiz_src):
            print("  (no existe %s: se omite)" % src)
            continue
        for base, _dirs, fichs in os.walk(raiz_src):
            for f in sorted(fichs):
                ruta = os.path.join(base, f)
                rel = os.path.relpath(ruta, RAIZ)
                if excluido(rel):
                    continue
                archivos.append((rel, os.path.join(destino, rel), ruta))

    # 2. backend/*.py y ficheros permitidos (NO .json)
    for f in sorted(os.listdir(os.path.join(RAIZ, "backend"))):
        ruta = os.path.join(RAIZ, "backend", f)
        if not os.path.isfile(ruta):
            continue
        rel = "backend/" + f
        if excluido(rel):
            continue
        if f.endswith(".json"):        # defensa extra: nada de datos
            continue
        archivos.append((rel, os.path.join(destino, rel), ruta))

    # 3. raíz
    for f in FICHEROS_RAIZ:
        ruta = os.path.join(RAIZ, f)
        if not os.path.isfile(ruta):
            continue
        if excluido(f):
            continue
        archivos.append((f, os.path.join(destino, f), ruta))

    # 4. copia
    print("  Copiando %d ficheros..." % len(archivos))
    for rel, dst, src in archivos:
        if seco:
            continue
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        copiar(src, dst)

    # 5. manifiesto + verificación
    lineas, bytes_totales, fallos = [], 0, 0
    for rel, dst, src in archivos:
        if seco:
            h, tam = sha256_y_tamano(src)
            bytes_totales += tam
            lineas.append((rel, tam, h))
            continue
        if not os.path.isfile(dst):
            print("  !! no copiado: %s" % rel)
            fallos += 1
            continue
        h_dst, tam_dst = sha256_y_tamano(dst)
        h_src, _ = sha256_y_tamano(src)
        if h_dst != h_src:
            print("  !! SHA distinto: %s" % rel)
            fallos += 1
        bytes_totales += tam_dst
        lineas.append((rel, tam_dst, h_dst))

    print("  %d ficheros, %.1f MB, %d fallos de verificación"
          % (len(lineas), bytes_totales / 1048576.0, fallos))

    if seco:
        return 0 if not fallos else 1

    # 6. MANIFIESTO
    ruta_man = os.path.join(destino, "MANIFIESTO-SHA256.txt")
    with open(ruta_man, "w", encoding="utf-8") as f:
        f.write("# Manifiesto del paquete de despliegue LibraryDS v%s\n"
                % version)
        f.write("# Generado: %s\n" % sello)
        f.write("# Formato: <sha256>  <bytes>  <ruta relativa>\n")
        f.write("# Verificar: shasum -a 256 -c MANIFIESTO-SHA256.txt\n")
        f.write("# (shasum espera '<sha256>  <ruta>': usar la columna 1 y 3)\n")
        for rel, tam, h in sorted(lineas):
            f.write("%s  %d  %s\n" % (h, tam, rel))

    # 7. hash global del paquete (del manifiesto ordenado)
    man = hashlib.sha256()
    for rel, tam, h in sorted(lineas):
        man.update(("%s  %d  %s\n" % (h, tam, rel)).encode("utf-8"))
    global_hash = man.hexdigest()
    with open(os.path.join(destino, "HASH-GLOBAL.txt"), "w",
              encoding="utf-8") as f:
        f.write("paquete: paquete_v%s_despliegue_%s\n" % (version, sello))
        f.write("ficheros: %d\n" % len(lineas))
        f.write("bytes: %d\n" % bytes_totales)
        f.write("sha256_global: %s\n" % global_hash)
    print("  Manifiesto: %s" % os.path.relpath(ruta_man, RAIZ))
    print("  SHA-256 global del paquete: %s" % global_hash)
    print("  Destino: %s" % destino)
    return 0 if not fallos else 1


if __name__ == "__main__":
    sys.exit(main())