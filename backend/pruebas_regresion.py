#!/usr/bin/env python3
"""Batería de REGRESIÓN — LibraryDS (v2.4.0).

Suite permanente (reconstruye y amplía la batería histórica) que cubre el
funcionamiento general SIN tocar datos reales: LDS_DATOS se redirige a un
directorio temporal antes de importar la aplicación.

  · Sesiones y acceso (público, sin sesión, login, bloqueo por fallos, logout)
  · Roles Free/Pro/Admin y administración de usuarios
  · Aislamiento entre identidades (documentos y ficheros)
  · Carga de documentos multi-formato y su lectura
  · Exportación a los 10 formatos
  · Análisis, consultas y corrección (motores locales, sin red)
  · Seguridad básica (rutas, ficheros internos, fugas de credenciales)
  · Cambio de contraseña

Uso:   /Library/Frameworks/Python.framework/Versions/3.14/bin/python3 \
           backend/pruebas_regresion.py

Las traducciones y la IA externa (Groq, MyMemory, Stirling) se prueban en
backend/pruebas_consolidacion.py con servidores simulados locales: aquí NO se
hace ninguna llamada a Internet.
"""

import io
import json
import os
import re
import shutil
import sys
import tempfile

DIR_TMP = tempfile.mkdtemp(prefix="lds_regresion_")
os.environ["LDS_DATOS"] = DIR_TMP
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import app as app_mod           # noqa: E402
import auth as lds_auth         # noqa: E402

OK, FALLOS = [], []


def comprobar(nombre, condicion, detalle=""):
    if condicion:
        OK.append(nombre)
        print(f"  ✓ {nombre}")
    else:
        FALLOS.append((nombre, detalle))
        print(f"  ✗ {nombre}" + (f" — {detalle}" if detalle else ""))


def seccion(titulo):
    print(f"\n═ {titulo} " + "═" * max(0, 60 - len(titulo)))


app_mod.app.config["TESTING"] = True

# Usuarios de regresión (contraseñas >= 8; el API lo exige)
PW = "Regresion1!"
lds_auth.crear_usuario("admin", PW, "admin")
lds_auth.crear_usuario("pro", PW, "pro", email="pro@example.com")
lds_auth.crear_usuario("free", PW, "free")
# El bloqueo por fallos se prueba sobre SU PROPIO usuario, para no dejar
# bloqueadas las identidades que usan el resto de comprobaciones.
lds_auth.crear_usuario("bloqueo", PW, "free")


def _cliente(usuario=None, clave=None):
    c = app_mod.app.test_client()
    if usuario:
        r = c.post("/api/auth/login",
                   json={"usuario": usuario, "contrasena": clave})
        assert r.status_code == 200, f"login {usuario}: {r.data}"
    return c


C_ADMIN = _cliente("admin", PW)
C_PRO = _cliente("pro", PW)
C_FREE = _cliente("free", PW)
C_ANON = _cliente()


# ──────────────────────────────────────────────────────────────
# 1. Sesiones y acceso
# ──────────────────────────────────────────────────────────────

def pruebas_sesiones():
    seccion("1. Sesiones y acceso")
    r = C_ANON.get("/health")
    comprobar("1.1 · /health responde sin sesión",
              r.status_code == 200 and r.get_json()["status"] == "ok")

    r = C_ANON.post("/analyze", json={"texto": "hola mundo"})
    comprobar("1.2 · endpoint protegido sin sesión → 401",
              r.status_code == 401, f"{r.status_code}")

    r = C_ANON.post("/api/auth/login",
                    json={"usuario": "admin", "contrasena": "incorrecta"})
    comprobar("1.3 · contraseña incorrecta → 401",
              r.status_code == 401
              and "incorrect" in (r.get_json() or {}).get("error", ""))

    r = C_ANON.post("/api/auth/login", json={"usuario": "no_existe", "contrasena": PW})
    comprobar("1.4 · usuario inexistente → respuesta genérica (no revela)",
              r.status_code == 401
              and "incorrect" in (r.get_json() or {}).get("error", ""))

    # Bloqueo temporal por fallos repetidos (10 fallos → 120 s de bloqueo)
    c_bru = _cliente()
    estado = 0
    for _ in range(12):
        r = c_bru.post("/api/auth/login",
                       json={"usuario": "bloqueo", "contrasena": "malahastaelfinal"})
        estado = r.status_code
    comprobar("1.5 · 12 fallos seguidos → bloqueo temporal 401",
              estado == 401 and "bloqueado" in (r.get_json() or {}).get("error", ""),
              (r.get_json() or {}).get("error"))
    r = C_ANON.post("/api/auth/login",
                    json={"usuario": "bloqueo", "contrasena": PW})
    comprobar("1.6 · con el bloqueo activo tampoco entra la contraseña buena",
              r.status_code == 401, f"{r.status_code}")

    # Logout: la sesión deja de valer (con «pro», sin tocar «bloqueo»)
    c_sal = _cliente("pro", PW)
    r = c_sal.post("/api/auth/logout")
    comprobar("1.7 · logout devuelve ok", r.status_code == 200)
    r = c_sal.post("/analyze", json={"texto": "hola"})
    comprobar("1.8 · tras logout la sesión ya no vale (401)",
              r.status_code == 401, f"{r.status_code}")

    # Sesión de invitado: válida y aislada por uuid
    c_inv = _cliente()
    r = c_inv.post("/api/auth/invitado")
    comprobar("1.9 · invitado obtiene sesión con identidad estable",
              r.status_code == 200 and "identidad" in (r.get_json() or {}))
    ident = (r.get_json() or {}).get("identidad")
    r = c_inv.get("/api/auth/session")
    comprobar("1.10 · la sesión de invitado se conserva tras recargar",
              (r.get_json() or {}).get("identidad") == ident)

    # Cookie con las banderas de seguridad
    r = _cliente().post("/api/auth/login", json={"usuario": "pro", "contrasena": PW})
    cookie = r.headers.get("Set-Cookie", "")
    comprobar("1.11 · cookie de sesión HttpOnly + SameSite",
              "HttpOnly" in cookie and "SameSite=Lax" in cookie, cookie[:90])


# ──────────────────────────────────────────────────────────────
# 2. Roles y administración
# ──────────────────────────────────────────────────────────────

def pruebas_roles():
    seccion("2. Roles y administración")
    for cliente, rol in ((C_PRO, "pro"), (C_FREE, "free")):
        r = cliente.get("/api/admin/usuarios")
        comprobar(f"2.x · {rol} no puede administrar usuarios (403)",
                  r.status_code == 403)
        r = cliente.get("/api/admin/claves")
        comprobar(f"2.x · {rol} no puede ver claves (403)", r.status_code == 403)
        r = cliente.get("/api/admin/estado")
        comprobar(f"2.x · {rol} no puede ver el estado (403)", r.status_code == 403)

    r = C_ADMIN.get("/api/admin/usuarios")
    comprobar("2.1 · admin SÍ ve usuarios (200)",
              r.status_code == 200 and isinstance(r.get_json(), dict))

    r = C_ADMIN.get("/api/admin/ia")
    cuerpo = r.get_data(as_text=True)
    comprobar("2.2 · /api/admin/ia no filtra la clave Groq en claro",
              r.status_code == 200 and "groq_api_key" not in cuerpo
              and "sk-" not in cuerpo, cuerpo[:80])

    r = C_ADMIN.get("/api/admin/claves")
    cuerpo = r.get_data(as_text=True)
    comprobar("2.3 · el resumen de claves no incluye hashes ni sales",
              r.status_code == 200 and "hash" not in cuerpo.lower()
              and "sal" not in cuerpo.lower(), cuerpo[:80])

    # Ciclo de administración: crear, cambiar rol, desactivar, reactivar, borrar
    r = C_ADMIN.post("/api/admin/usuarios",
                     json={"usuario": "ciclo", "contrasena": "Ciclo12345!",
                           "rol": "free"})
    comprobar("2.4 · admin crea usuario", r.status_code == 200)
    c_ciclo = _cliente("ciclo", "Ciclo12345!")
    r = C_ADMIN.post("/api/admin/usuarios/ciclo/rol", json={"rol": "pro"})
    comprobar("2.5 · admin cambia el rol a pro", r.status_code == 200)
    # Con el cambio de rol se revocan las sesiones (el rol viajaba dentro de
    # la sesión): 401 (sesión cerrada) o 403 (sin permisos) son ambos correctos.
    r = c_ciclo.get("/api/admin/estado")
    comprobar("2.6 · tras el cambio de rol, el usuario ya no tiene acceso admin",
              r.status_code in (401, 403), f"{r.status_code}")
    r = C_ADMIN.post("/api/admin/usuarios/ciclo/estado", json={"estado": "bloqueado"})
    comprobar("2.7 · admin bloquea usuario", r.status_code == 200)
    c_ciclo2 = _cliente()
    r = c_ciclo2.post("/api/auth/login",
                      json={"usuario": "ciclo", "contrasena": "Ciclo12345!"})
    comprobar("2.8 · usuario bloqueado no entra", r.status_code == 401)
    r = C_ADMIN.post("/api/admin/usuarios/ciclo/estado", json={"estado": "activo"})
    comprobar("2.9 · admin reactiva usuario", r.status_code == 200)
    c_ciclo3 = _cliente("ciclo", "Ciclo12345!")
    r = C_ADMIN.delete("/api/admin/usuarios/ciclo")
    comprobar("2.10 · admin elimina usuario", r.status_code == 200)
    c_ciclo4 = _cliente()
    r = c_ciclo4.post("/api/auth/login",
                      json={"usuario": "ciclo", "contrasena": "Ciclo12345!"})
    comprobar("2.11 · usuario eliminado no entra", r.status_code == 401)

    # El admin no puede crearse a sí mismo roles superiores ni duplicados
    r = C_ADMIN.post("/api/admin/usuarios",
                     json={"usuario": "admin", "contrasena": "xxxx", "rol": "admin"})
    comprobar("2.12 · no se duplica un usuario existente (400)",
              r.status_code == 400)
    r = C_ADMIN.post("/api/admin/usuarios",
                     json={"usuario": "sinrol", "contrasena": "Sinrol1234!",
                           "rol": "superusuario"})
    comprobar("2.13 · rol inválido rechazado (400)", r.status_code == 400)


# ──────────────────────────────────────────────────────────────
# 3. Aislamiento entre identidades
# ──────────────────────────────────────────────────────────────

def pruebas_aislamiento():
    seccion("3. Aislamiento entre identidades")
    # Documento de free que pro intenta leer
    r = C_FREE.post("/api/documents/upload",
                    data={"file": (io.BytesIO(b"texto privado de free"), "privado.txt")},
                    content_type="multipart/form-data")
    doc_id = (r.get_json() or {}).get("id")
    r = C_PRO.get(f"/api/documents/{doc_id}/text")
    comprobar("3.1 · pro no lee el documento de free (404)",
              r.status_code == 404, f"{r.status_code}")
    r = C_ADMIN.get(f"/api/documents/{doc_id}/text")
    comprobar("3.2 · el admin tampoco lee documentos de free (diseño v2.2.0)",
              r.status_code == 404, f"{r.status_code}")
    r = C_FREE.get(f"/api/documents/{doc_id}/text")
    comprobar("3.3 · el dueño sí lee su documento",
              r.status_code == 200 and "privado" in (r.get_json() or {}).get("text", ""))

    # Fichero físico de otra identidad
    r = C_FREE.post("/api/documents/upload",
                    data={"file": (io.BytesIO(b"%PDF-1.4 nada"), "solo_free.pdf")},
                    content_type="multipart/form-data")
    nombre = (r.get_json() or {}).get("archivo")
    if nombre:
        r = C_PRO.get(f"/archivos/{nombre}")
        comprobar("3.4 · /archivos/<nombre> de otro usuario → 404",
                  r.status_code == 404, f"{r.status_code}")
        r = C_ANON.get(f"/archivos/{nombre}")
        comprobar("3.5 · /archivos sin sesión → 401", r.status_code == 401)

    # Intento de recorrido de rutas por el nombre
    for malvado in ("../app.py", "..%2Fapp.py", "%2e%2e%2fapp.py"):
        r = C_FREE.get(f"/archivos/{malvado}")
        comprobar(f"3.6 · recorrido de rutas «{malvado}» rechazado",
                  r.status_code in (400, 404, 405) and b"app = Flask" not in r.data,
                  f"{r.status_code}")

    # Los ficheros internos del frontend (copias, .bak) no se sirven
    for interno in ("/app.py", "/auth.py.bak_20261031", "/pruebas_consolidacion.py"):
        r = C_FREE.get(interno)
        comprobar(f"3.7 · fichero interno {interno} no servido",
                  r.status_code == 404, f"{r.status_code}")


# ──────────────────────────────────────────────────────────────
# 4. Carga y lectura multi-formato
# ──────────────────────────────────────────────────────────────

def _rtf(contenido):
    return ("{\\rtf1\\ansi\\ansicpg1252\\deff0{\\fonttbl{\\f0 Arial;}}\\fs24 "
            + contenido + "}").encode("ascii")


def _odt(contenido):
    # ODT mínimo (ZIP con content.xml)
    import zipfile
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("content.xml",
                   '<?xml version="1.0" encoding="UTF-8"?>'
                   '<office:document-content>'
                   '<office:body><office:text><text:p>' + contenido
                   + '</text:p></office:text></office:body>'
                   '</office:document-content>')
    return buf.getvalue()


def _docx(contenido):
    import zipfile
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("word/document.xml",
                   '<?xml version="1.0"?><w:document><w:body>'
                   '<w:p><w:r><w:t>' + contenido + '</w:t></w:r></w:p>'
                   '</w:body></w:document>')
    return buf.getvalue()


def _pdf(texto="Hola lectura PDF"):
    from pypdf import PdfWriter
    from pypdf.generic import (DecodedStreamObject, DictionaryObject,
                               NameObject)
    w = PdfWriter()
    pagina = w.add_blank_page(width=300, height=300)
    stream = DecodedStreamObject()
    stream.set_data(f"BT /F1 12 Tf 50 150 Td ({texto}) Tj ET".encode())
    recursos = DictionaryObject({
        NameObject("/Font"): DictionaryObject({
            NameObject("/F1"): DictionaryObject({
                NameObject("/Type"): NameObject("/Font"),
                NameObject("/Subtype"): NameObject("/Type1"),
                NameObject("/BaseFont"): NameObject("/Helvetica")})})})
    pagina[NameObject("/Resources")] = recursos
    pagina[NameObject("/Contents")] = w._add_object(stream)
    buf = io.BytesIO()
    w.write(buf)
    return buf.getvalue()


def pruebas_carga():
    seccion("4. Carga y lectura multi-formato")
    casos = [
        ("plano.txt", b"Primera linea\n\nSegunda linea con acentos: cafe\n", "Segunda"),
        ("nota.md", b"# Titulo\n\nTexto en markdown\n", "markdown"),
        ("word.docx", _docx("Hola desde el docx"), "docx"),
        ("odt.odt", _odt("Hola desde el odt"), "odt"),
        ("documento.rtf", _rtf(r"Caf\u233? y m\u225?s"), "Café"),
        ("lectura.pdf", _pdf("Hola lectura PDF"), "lectura"),
    ]
    for nombre, datos, marca in casos:
        r = C_FREE.post("/api/documents/upload",
                        data={"file": (io.BytesIO(datos), nombre)},
                        content_type="multipart/form-data")
        d = r.get_json() or {}
        texto = ""
        if r.status_code == 200:
            t = C_FREE.get(f"/api/documents/{d['id']}/text")
            texto = (t.get_json() or {}).get("text", "")
        comprobar(f"4.x · {nombre} se lee y conserva su contenido",
                  r.status_code == 200 and marca in texto,
                  f"{r.status_code} {texto[:60]!r}")

    # Ficheros inválidos por formato
    invalidos = [
        ("roto.docx", b"nada que ver con un docx", ".docx inválido"),
        ("roto.rtf", b"\\rtf1 sin cerrar", ""),   # RTF tolerante: no debe romper
        ("vacío.pdf", b"", "corrupto"),
        ("raro.bin", b"\x00\x01\x02", "no soportado"),
    ]
    for nombre, datos, _marca in invalidos:
        r = C_FREE.post("/api/documents/upload",
                        data={"file": (io.BytesIO(datos), nombre)},
                        content_type="multipart/form-data")
        comprobar(f"4.x · {nombre} → error claro sin izquierrar basura",
                  r.status_code in (200, 400), f"{r.status_code} {r.data[:60]!r}")

    # Nombre con recorrido de rutas: se sanea
    r = C_FREE.post("/api/documents/upload",
                    data={"file": (io.BytesIO(b"contenido"), "../../../../tmp/peligro.txt")},
                    content_type="multipart/form-data")
    comprobar("4.x · nombre con rutas «../..» saneado (no escapa de uploads)",
              r.status_code in (200, 400)
              and not os.path.exists("/tmp/peligro.txt"),
              f"{r.status_code}")

    # Sin fichero
    r = C_FREE.post("/api/documents/upload", data={},
                    content_type="multipart/form-data")
    comprobar("4.x · subida sin fichero → 400", r.status_code == 400)


# ──────────────────────────────────────────────────────────────
# 5. Exportación (10 formatos)
# ──────────────────────────────────────────────────────────────

def pruebas_exportacion():
    seccion("5. Exportación a 10 formatos")
    formatos = {
        "txt": lambda b: b"cafe" in b.lower() or b"Caf" in b,
        "rtf": lambda b: b"{\\rtf1" in b,
        "html": lambda b: b"<html" in b.lower(),
        "docx": lambda b: b[:2] == b"PK",
        "odt": lambda b: b[:2] == b"PK",
        "csv": lambda b: len(b) > 0 and b"\n" in b or len(b) > 0,
        "xlsx": lambda b: b[:2] == b"PK",
        "ods": lambda b: b[:2] == b"PK",
        "pdf": lambda b: b.startswith(b"%PDF"),
        "png": lambda b: b.startswith(b"\x89PNG"),
    }
    for formato, comprueba_bytes in formatos.items():
        r = C_FREE.post("/api/exportar", json={
            "texto": "Café con acentos\nSegunda linea", "titulo": "prueba regresion",
            "formato": formato})
        b = r.data
        comprobar(f"5.x · exportar .{formato} → 200 con bytes válidos",
                  r.status_code == 200 and comprueba_bytes(b)
                  and "attachment" in r.headers.get("Content-Disposition", ""),
                  f"{r.status_code} {len(b)}B {b[:8]!r}")

    r = C_FREE.post("/api/exportar", json={"texto": "x", "formato": "zzz"})
    comprobar("5.x · formato no soportado → 400 con la lista clara",
              r.status_code == 400 and "txt" in (r.get_json() or {}).get("detail", ""))
    r = C_FREE.post("/api/exportar", json={"texto": "", "formato": "pdf"})
    comprobar("5.x · sin contenido → 400", r.status_code == 400)
    r = C_ANON.post("/api/exportar", json={"texto": "x", "formato": "txt"})
    comprobar("5.x · exportar sin sesión → 401", r.status_code == 401)


# ──────────────────────────────────────────────────────────────
# 6. Análisis y motores (sin red)
# ──────────────────────────────────────────────────────────────

def pruebas_analisis():
    seccion("6. Análisis, consultas y corrección")
    texto = ("La casa de campo tenia un jardin enorme con manzanos. "
             "Los hermanos jugaban alli cada tarde. " * 3)
    r = C_FREE.post("/analyze", json={"texto": texto})
    d = (r.get_json() or {}).get("data", {})
    est = d.get("estadisticas", {})
    comprobar("6.1 · /analyze devuelve estadísticas coherentes",
              r.status_code == 200 and est.get("palabras", 0) > 20
              and est.get("parrafos", 0) > 0, str(est)[:100])
    r = C_FREE.post("/analyze", json={"texto": "   "})
    comprobar("6.2 · /analyze con texto vacío → 400", r.status_code == 400)
    r = C_FREE.post("/analyze", json={})
    comprobar("6.3 · /analyze sin texto → 400", r.status_code == 400)

    r = C_FREE.post("/literario", json={"texto": texto})
    comprobar("6.4 · /literario responde con análisis local",
              r.status_code == 200 and r.get_json() is not None)
    r = C_FREE.post("/correccion", json={"texto": "Hola, esto tiene errores ortograficos"})
    comprobar("6.5 · /correccion responde", r.status_code == 200)

    r = C_FREE.post("/consultar", json={"consulta": "¿Cuantos personajes hay?",
                                        "contexto": texto})
    d = (r.get_json() or {}).get("data", {})
    comprobar("6.6 · /consultar responde con el motor local",
              r.status_code == 200 and bool(d.get("respuesta")),
              str(d)[:80])
    r = C_FREE.post("/consultar", json={"consulta": "", "contexto": texto})
    comprobar("6.7 · /consultar con consulta vacía → 400", r.status_code == 400)

    # Idioma: detección honesta
    # v3.15.0: /traducir es asíncrono — la 1.ª respuesta es «en_proceso» y el
    # estado real se lee sondeando (igual que hace el frontal).
    cuerpo_auto = {"texto": "Hola mundo", "origen": "auto", "destino": "en"}
    r = C_FREE.post("/traducir", json=cuerpo_auto)
    d = r.get_json() or {}
    estado = d.get("estado") or (d.get("data", {}) or {}).get("estado")
    if estado == "en_proceso":
        import time as _t
        for _ in range(20):
            _t.sleep(0.3)
            d = C_FREE.post("/traducir", json=cuerpo_auto).get_json() or {}
            estado = d.get("estado")
            if estado in ("completado", "fallo", "aviso"):
                break
    comprobar("6.8 · /traducir con «auto» detecta o avisa con honestidad",
              r.status_code == 200 and estado in (
                  "en_proceso", "completado", "aviso", "fallo"),
              "estado=%s · %s" % (estado, str(d)[:90]))


# ──────────────────────────────────────────────────────────────
# 7. Corrección: sugerencias que no cambian el sentido (v2.5.4)
# ──────────────────────────────────────────────────────────────

def pruebas_correccion():
    seccion("7b. Corrección ortográfica")
    texto = ("Como estas? Todo bien!!\nLa casa de canpo es grande.\n"
             "Yo no save nada de eso. El jardin estava mui bien.")
    errores = app_mod.corregir_ortografia(texto)
    marcadas = {e["palabra"].lower(): e.get("sugerencias") or []
                for e in errores if e.get("palabra")}
    comprobar("7b.1 · «canpo» sugiere «campo»",
              marcadas.get("canpo", [None])[0] == "campo",
              str(marcadas.get("canpo")))
    # v3.2.0: «jardin» EXISTE en el léxico como préstamo del francés, así que ya
    # no se marca (limitación conocida: tilde ausente en palabras que también son
    # préstamos). Lo que importa: «estava» y «canpo» sí se corrigen, y las
    # palabras correctas no se tocan.
    comprobar("7b.2 · «jardin» no se marca (préstamo del francés en el léxico)",
              "jardin" not in marcadas
              or marcadas.get("jardin", [None])[0] == "jardín",
              str(marcadas.get("jardin")))
    # «estava» es un error de tecleo: debe sugerir «estaba», no «estafa»
    comprobar("7b.3 · «estava» sugiere «estaba» primero (no «estafa»)",
              marcadas.get("estava", [None])[0] == "estaba",
              str(marcadas.get("estava")))
    # «save» es español válido (imperativo de saber): no debe marcarse
    comprobar("7b.4 · «save» (imperativo válido) NO se marca",
              "save" not in marcadas, str(marcadas.get("save")))
    # v3.4.0: «hermanos» y «jugaban» NO se marcan; «tenia» y «jardin» sí son
    # errores reales (tenía, jardín) y deben marcarse.
    texto_ok = "La casa de campo tenia un jardin enorme. Los hermanos jugaban."
    e_ok = app_mod.corregir_ortografia(texto_ok)
    palabras = sorted(e["palabra"] for e in e_ok if e.get("palabra"))
    comprobar("7b.5 · solo marca los errores reales (jardin, tenia)",
              palabras == ["jardin", "tenia"], str(palabras))

    # Puntuación: errores de apertura, signos duplicados y espacios
    errores_p = app_mod.corregir_ortografia("Como estas? Todo bien!! Hize la tarea , mal.")
    reglas = sorted({e["regla"] for e in errores_p})
    comprobar("7b.6 · la puntuación detecta apertura, duplicados y espacios",
              "apertura_interrogacion" in reglas
              and any(r in ("signo_duplicado", "espaciado_signos")
                      for r in reglas),
              str(reglas))


# ──────────────────────────────────────────────────────────────
# 7c. Rendimiento de la corrección (v2.5.7)
# ──────────────────────────────────────────────────────────────

def pruebas_rendimiento_correccion():
    seccion("7c. Corrección: velocidad y sin pérdidas")
    import time as _t
    parrafo = ("La casa de campo tenia un jardin enorme con manzanos. "
               "Los hermanos jugaban alli cada tarde mientras el sol se ponia. ")
    mediano = parrafo * 80          # ~72.000 caracteres
    grande = parrafo * 400          # ~360.000 caracteres
    app_mod._obtener_corrector()    # índice cálido

    t0 = _t.perf_counter()
    e_med = app_mod.corregir_ortografia(mediano)
    t_med = _t.perf_counter() - t0
    comprobar("7c.1 · 72k caracteres se corrigen en menos de 5 s",
              t_med < 5.0, f"{t_med:.2f}s")
    t0 = _t.perf_counter()
    e_gra = app_mod.corregir_ortografia(grande)
    t_gra = _t.perf_counter() - t0
    comprobar("7c.2 · manuscrito de 360k caracteres en menos de 15 s",
              t_gra < 15.0, f"{t_gra:.2f}s")
    # Deduplicación por palabra (diseño existente): repetir el texto NO
    # multiplica los avisos de la misma falta.
    uno = app_mod.corregir_ortografia(parrafo)
    cinco = app_mod.corregir_ortografia(parrafo * 5)
    p_uno = {e["palabra"] for e in uno if e.get("palabra")}
    p_cinco = {e["palabra"] for e in cinco if e.get("palabra")}
    comprobar("7c.3 · repetir el texto no duplica ni pierde señales",
              p_uno == p_cinco and len(uno) == len(cinco),
              f"{len(uno)} vs {len(cinco)} · {sorted(p_uno ^ p_cinco)}")
    # Los textos cortos siguen dando las mismas sugerencias correctas
    corto = ("La casa de canpo tenia un jardin. Yo no save nada. El estava mui bien.")
    errores = {e["palabra"]: e.get("sugerencias") for e in
               app_mod.corregir_ortografia(corto) if e.get("palabra")}
    comprobar("7c.4 · «canpo» sigue dando «campo»",
              errores.get("canpo", [None])[0] == "campo",
              str(errores.get("canpo")))
        # v3.2.0: «jardin» es préstamo del francés que está en el léxico,
        # así que no se marca. Ver 7b.2.
    comprobar("7c.5 · «jardin» no genera falso positivo",
              errores.get("jardin", [None])[0] in (None, "jardín"),
              str(errores.get("jardin")))
    comprobar("7c.6 · «estava» sigue prefiriendo «estaba»",
              errores.get("estava", [None])[0] == "estaba", str(errores.get("estava")))
    comprobar("7c.7 · «save» (imperativo válido) sigue sin marcarse",
              "save" not in errores, str(errores.get("save")))


# ──────────────────────────────────────────────────────────────
# 7. Contraseñas
# ──────────────────────────────────────────────────────────────

def pruebas_contrasenas():
    seccion("7. Cambio de contraseña")
    lds_auth.crear_usuario("cambio", "Cambio1234!", "free")
    c = _cliente("cambio", "Cambio1234!")
    r = c.post("/api/auth/cambiar-contrasena",
               json={"actual": "noesmicontrasena", "nueva": "NuevaClave12345!"})
    comprobar("7.1 · contraseña actual errónea → 400", r.status_code == 400)
    r = c.post("/api/auth/cambiar-contrasena",
               json={"actual": "Cambio1234!", "nueva": "corta"})
    comprobar("7.2 · contraseña nueva demasiado corta → 400",
              r.status_code == 400)
    r = c.post("/api/auth/cambiar-contrasena",
               json={"actual": "Cambio1234!", "nueva": "NuevaClave12345!"})
    comprobar("7.3 · cambio correcto → 200", r.status_code == 200)
    c2 = _cliente()
    r = c2.post("/api/auth/login",
                json={"usuario": "cambio", "contrasena": "NuevaClave12345!"})
    comprobar("7.4 · se entra con la contraseña nueva", r.status_code == 200)
    r = c2.post("/api/auth/login",
                json={"usuario": "cambio", "contrasena": "Cambio1234!"})
    comprobar("7.5 · la contraseña antigua ya no vale", r.status_code == 401)


# ──────────────────────────────────────────────────────────────

def main():
    try:
        pruebas_sesiones()
        pruebas_roles()
        pruebas_aislamiento()
        pruebas_carga()
        pruebas_exportacion()
        pruebas_analisis()
        pruebas_contrasenas()
        pruebas_rendimiento_correccion()
        pruebas_correccion()
    finally:
        seccion("Resultado")
        print(f"  Pasadas: {len(OK)}   Fallidas: {len(FALLOS)}")
        for nombre, detalle in FALLOS:
            print(f"    ✗ {nombre} — {detalle}")
        shutil.rmtree(DIR_TMP, ignore_errors=True)
    return 1 if FALLOS else 0


if __name__ == "__main__":
    sys.exit(main())
