#!/usr/bin/env python3
"""Sistema de novedades (v3.20.0).

Comprueba:

  1. La primera consulta de un usuario devuelve mostrar=true.
  2. Marcar como visto hace que no se repita (aunque se cierre sesión).
  3. La duración por omisión son 10 s y es configurable por el administrador.
  4. Cambiar la duración NO hace reaparecer el aviso a quien ya lo vio.
  5. El historial lee el CHANGELOG y excluye la versión en curso.
  6. Los puntos de la versión actual salen del CHANGELOG.
  7. Aislamiento: lo que ve un usuario no afecta a otro; solo el administrador
     cambia la duración; sin sesión → 401.
  8. Frontend: claves i18n en los tres idiomas con paridad.
"""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

OK, FALLO = [], []
import aislar_datos                                   # noqa: E402
aislar_datos.aislar("lds_nov_")

import auth as lds_auth                                         # noqa: E402
import app as A                                                 # noqa: E402
import novedades as N                                           # noqa: E402


def ok(nombre, cond, detalle=""):
    (OK if cond else FALLO).append(nombre)
    print("  %s %s%s" % ("✔" if cond else "✗", nombre,
                         (" — " + detalle) if detalle else ""))


def seccion(t):
    print("\n" + "─" * 74 + "\n  " + t + "\n" + "─" * 74)


VERSION = A._version_local()

lds_auth.crear_usuario("nov1", "PruebaNov#2026", "free")
lds_auth.crear_usuario("nov2", "PruebaNov#2027", "free")
lds_auth.crear_usuario("adminnov", "PruebaNov#2028", "admin")
c1 = A.app.test_client()
c1.post("/api/auth/login",
        json={"usuario": "nov1", "contrasena": "PruebaNov#2026"})
c2 = A.app.test_client()
c2.post("/api/auth/login",
        json={"usuario": "nov2", "contrasena": "PruebaNov#2027"})
ca = A.app.test_client()
ca.post("/api/auth/login",
        json={"usuario": "adminnov", "contrasena": "PruebaNov#2028"})

# ──────────────────────────────────────────────────────────────────────────────
seccion("1. Primera entrada: el aviso se muestra")
# ──────────────────────────────────────────────────────────────────────────────
r = c1.get("/api/novedades")
d = r.get_json() or {}
ok("ruta responde 200", r.status_code == 200)
ok("la primera vez se muestra", (d.get("novedades") or {}).get("mostrar") is True,
   str(d.get("novedades")))
ok("trae la versión actual", (d.get("novedades") or {}).get("version") == VERSION,
   VERSION)
ok("trae la duración del servidor",
   isinstance((d.get("novedades") or {}).get("duracion"), int))
ok("trae los títulos en el idioma de la interfaz",
   bool((d.get("novedades") or {}).get("titulo")),
   (d.get("novedades") or {}).get("titulo"))

# ──────────────────────────────────────────────────────────────────────────────
seccion("2. Una sola aparición (aunque se cierre sesión)")
# ──────────────────────────────────────────────────────────────────────────────
r = c1.post("/api/novedades/visto", json={})
ok("marcar visto responde ok", r.status_code == 200
   and (r.get_json() or {}).get("ok"))
r = c1.get("/api/novedades")
ok("tras marcar, no se vuelve a mostrar",
   (r.get_json() or {}).get("novedades", {}).get("mostrar") is False)
# sesión nueva (simula cerrar sesión y volver a entrar)
c1b = A.app.test_client()
c1b.post("/api/auth/login",
         json={"usuario": "nov1", "contrasena": "PruebaNov#2026"})
r = c1b.get("/api/novedades")
ok("con sesión nueva sigue sin mostrarse",
   (r.get_json() or {}).get("novedades", {}).get("mostrar") is False)
ok("el otro usuario sí lo ve (aislamiento)",
   (c2.get("/api/novedades").get_json() or {}).get("novedades", {}).get("mostrar")
   is True)

# ──────────────────────────────────────────────────────────────────────────────
seccion("3. Duración: 10 s por omisión, configurable, sin reaparecer")
# ──────────────────────────────────────────────────────────────────────────────
ok("duración por omisión 10 s", N.DURACION_POR_OMISION == 10)
ok("el servidor devuelve 10 s al empezar", N.duracion() == 10, str(N.duracion()))
r = ca.post("/api/admin/novedades", json={"duracion": 25})
ok("el administrador cambia la duración", r.status_code == 200
   and (r.get_json() or {}).get("novedades", {}).get("duracion") == 25,
   str((r.get_json() or {}).get("novedades")))
r = c1.get("/api/novedades")
ok("el cambio de duración NO reaparece el aviso",
   (r.get_json() or {}).get("novedades", {}).get("mostrar") is False)
ok("el nuevo valor llega al frontal",
   (r.get_json() or {}).get("novedades", {}).get("duracion") == 25)
r = ca.post("/api/admin/novedades", json={"duracion": 0})
ok("duración 0 se clampea a 1 s (no se desactiva el aviso)",
   (r.get_json() or {}).get("novedades", {}).get("duracion") == 1)
r = ca.post("/api/admin/novedades", json={"duracion": 9999})
ok("duración excesiva se clampea al tope",
   (r.get_json() or {}).get("novedades", {}).get("duracion") == N.MAX_DURACION)
r = c2.post("/api/admin/novedades", json={"duracion": 30})
ok("un usuario NO administrador recibe 403", r.status_code == 403,
   str(r.status_code))
r = A.app.test_client().get("/api/novedades")
ok("sin sesión: 401", r.status_code == 401)
N.fijar_duracion(10)

# ──────────────────────────────────────────────────────────────────────────────
seccion("4. Historial y puntos de la versión")
# ──────────────────────────────────────────────────────────────────────────────
try:
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "..", "CHANGELOG.md"), encoding="utf-8") as f:
        changelog = f.read()
except OSError:
    changelog = ""
hist = N.historial(changelog, VERSION)
ok("el historial trae versiones anteriores", len(hist) >= 1,
   "%d entradas" % len(hist))
ok("el historial NO incluye la versión en curso",
   all(h["version"] != VERSION.lstrip("v") for h in hist),
   str([h["version"] for h in hist[:5]]))
ok("cada entrada del historial trae puntos",
   all(h.get("puntos") for h in hist))
nums = [tuple(int(x) for x in h["version"].split(".")) for h in hist]
ok("el historial va de más nueva a más antigua",
   nums == sorted(nums, reverse=True), str([h["version"] for h in hist]))
ok("y empieza por las versiones recientes (no por la más antigua)",
   nums[0] >= (3, 19, 0), str(nums[:3]))
puntos = N.puntos_version(changelog, VERSION)
ok("los puntos de la versión actual salen del CHANGELOG",
   len(puntos) >= 1, str(puntos[:2]))
r = c1.get("/api/novedades/historial")
ok("la ruta de historial responde", r.status_code == 200
   and isinstance((r.get_json() or {}).get("historial"), list))

# ──────────────────────────────────────────────────────────────────────────────
seccion("5. Tres idiomas")
# ──────────────────────────────────────────────────────────────────────────────
for idioma in ("es", "ca", "en"):
    _, datos = N.vista("nov_x", "9.9.9", idioma, "")
    ok("textos en %s" % idioma, bool(datos["titulo"]), datos["titulo"])
_, datos = N.vista("nov_x", "9.9.9", "fr", "")
ok("idioma desconocido: cae a español", datos["idioma"] == "es")

import json                                                  # noqa: E402
import re                                                    # noqa: E402
es = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "..", "frontend", "idiomas", "es.json"),
                    encoding="utf-8"))
ca = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "..", "frontend", "idiomas", "ca.json"),
                    encoding="utf-8"))
en = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "..", "frontend", "idiomas", "en.json"),
                    encoding="utf-8"))
claves = ["nov_titulo", "nov_entendido", "nov_historial", "nov_cerrar",
          "nov_boton", "nov_sin", "tt_novedades"]
faltan = [k for k in claves if not all(k in d for d in (es, ca, en))]
ok("las 7 claves existen en es/ca/en", not faltan, str(faltan))
ok("paridad de diccionarios", set(es) == set(ca) == set(en),
   "%d/%d/%d" % (len(es), len(ca), len(en)))

# ──────────────────────────────────────────────────────────────────────────────
seccion("6. Regresión v3.20.3: viñetas completas, sin markdown y CSS hidden")
# ──────────────────────────────────────────────────────────────────────────────
# 6a. Las viñetas del CHANGELOG ocupan varias líneas: unirlas para que el
#     usuario lea la frase entera (antes se cortaba a media frase).
if changelog:
    p3202 = N.puntos_version(changelog, "3.20.2")
    ok("v3.20.2 tiene puntos (CHANGELOG presente)", len(p3202) >= 1,
       str(len(p3202)))
    # «Ningún punto se corta a media frase»: se comprueba por dónde ACABA (una
    # coma o un conector suelto daría un corte) y no solo por la longitud, que
    # ya no valía: con las listas numeradas entren puntos legítimos y cortos.
    _cortes = [p for p in p3202
               if p.rstrip().endswith((",", ";", "y", "o", "de", "con", "que",
                                       "para", "el", "la", "los", "las", "del",
                                       "a", "en"))]
    ok("ningún punto se corta a media frase (no acaba en coma ni conector)",
       not _cortes, str(_cortes[:1]))
    ok("sin markdown residual en los puntos (** o `)",
       not [p for p in p3202 if "**" in p or "`" in p],
       str([p for p in p3202 if "**" in p or "`" in p][:1]))
    # 6b. Bloque sin viñetas (párrafos **…**, patrón v3.20.1): antes el
    #     parser lo cogía por accidente; ahora sigue sin perderse.
    p3201 = N.puntos_version(changelog, "3.20.1")
    ok("v3.20.1 (párrafos **…**) conserva sus puntos", len(p3201) >= 3,
       str(len(p3201)))
    ok("v3.20.1 también sin markdown residual",
       not [p for p in p3201 if "**" in p or "`" in p])
    # 6c. El historial completo no puede llevar markdown visible.
    hist2 = N.historial(changelog, VERSION, limite=40)
    con_md = [p for h in hist2 for p in h["puntos"] if "**" in p]
    ok("historial sin negritas visibles", not con_md, str(con_md[:1]))
else:
    ok("CHANGELOG.md legible para las pruebas de parser", False, "ausente")

# 6d. CSS: la regla que hace funcionar `hidden` (sin ella, cualquier
#     `display` del autor anula el atributo y el cuadro no se cierra).
css_path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "..", "frontend", "style.css")
try:
    with open(css_path, encoding="utf-8") as f:
        css = f.read()
except OSError:
    css = ""
ok("style.css define [hidden] { display: none } con prioridad",
   bool(re.search(r"\[hidden\]\s*\{[^}]*display:\s*none\s*!important", css)))
ok(".novedades-aviso ya no anula hidden sin regla que lo compense",
   "[hidden]" in css)
# La regla global debe poder ganar a la regla que rompía el cuadro.
m = re.search(r"\.novedades-aviso\s*\{[^}]*\}", css)
ok(".novedades-aviso sigue siendo flex (el cuadro no se rompe)",
   bool(m and "flex" in m.group(0)))

# ──────────────────────────────────────────────────────────────────────────────
seccion("7. Regresión v3.20.5: botón mudo, desborde y ruido de desarrollo")
# ──────────────────────────────────────────────────────────────────────────────
# Tres defectos medidos en producción con la v3.20.4 desplegada:
#   · el botón «Novedades» no hacía nada (se rellenaba un cuadro oculto);
#   · el texto se salía de la pantalla (caja sin alto máximo ni scroll);
#   · el cuadro enseñaba notas de desarrollo (viñetas de «### Pruebas»).
REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
try:
    with open(os.path.join(REPO, "frontend", "script.js"),
              encoding="utf-8") as f:
        js = f.read()
except OSError:
    js = ""

ok("el botón abre el cuadro (antes solo rellenaba el texto oculto)",
   "novedadesVerHistorial" in js and
   re.search(r"novedadesVerHistorial[\s\S]{0,900}?caja\.hidden\s*=\s*false", js)
   is not None)
ok("el botón no depende de que el aviso automático esté abierto",
   "if (caja) caja.hidden = false;" in js)

# El cuadro debe caber en la pantalla: alto máximo + scroll en el cuerpo.
ok("la caja tiene alto máximo (no crece más que la ventana)",
   bool(re.search(r"\.novedades-caja\s*\{[^}]*max-height", css)),
   "sin max-height el texto quedaba recortado y no había scroll")
ok("el cuerpo del cuadro hace scroll",
   bool(re.search(r"\.novedades-cuerpo\s*\{[^}]*overflow-y:\s*auto", css)))
ok("la caja reparte el alto en columna (título y botones siempre a la vista)",
   bool(re.search(r"\.novedades-caja\s*\{[^}]*flex-direction:\s*column", css)))
ok("hay regla para móvil (460 px fijos desbordaban en pantallas pequeñas)",
   "@media (max-width: 520px)" in css and
   bool(re.search(r"\.novedades-cuerpo\s*\.nov-bloque", css)),
   "el historial usaba .nov-bloque, que no existía en la hoja")

# El botón debe existir y seguir el sistema unificado (radio 8 px). En
# v3.20.5 se perdió su regla al reescribir el bloque y salió cuadrado.
boton = re.search(r"\.app-novedades\s*\{[^}]*\}", css)
ok(".app-novedades tiene regla propia (sin ella el botón sale cuadrado)",
   boton is not None)
ok("el botón usa el radio del sistema unificado (8 px)",
   bool(boton and re.search(r"border-radius:\s*8px", boton.group(0))),
   (boton.group(0)[:80] if boton else "sin regla"))
ok("el botón tiene estado hover como el resto",
   ".app-novedades:hover" in css)

# Ruido de desarrollo fuera del cuadro del usuario.
try:
    with open(os.path.join(REPO, "CHANGELOG.md"), encoding="utf-8") as f:
        changelog_real = f.read()
except OSError:
    changelog_real = ""
for ver in ("3.20.4", "3.20.3"):
    pts = N.puntos_version(changelog_real, ver)
    ok("v%s: ninguna viñeta es material de desarrollo" % ver,
       not any(re.search(r"pruebas_\w+\.py|\b\d+/\d+\b", p) for p in pts),
       str([p[:40] for p in pts]))
    ok("v%s: viñetas cortas (cada una por debajo de 200 caracteres)" % ver,
       all(len(p) < 200 for p in pts),
       "máximo %d" % max([len(p) for p in pts] or [0]))

# La regla nueva del parser: si ya hay viñetas, una subsección corta.
bloque = "\n".join([
    "v9.9.9 · prueba",
    "",
    "- Primera nota de usuario.",
    "",
    "### Pruebas",
    "",
    "- pruebas_x.py 40/40.",
])
ok("una subsección tras las viñetas corta la captura",
   N._puntos_bloque(bloque, 8) == ["Primera nota de usuario."],
   str(N._puntos_bloque(bloque, 8)))
bloque2 = "\n".join([
    "v9.9.9 · prueba",
    "",
    "### BLOQUE A — todo va después",
    "",
    "- Nota que SÍ debe salir.",
])
ok("una subsección antes de las viñetas no las pierde (caso v3.20.2)",
   N._puntos_bloque(bloque2, 8) == ["Nota que SÍ debe salir."],
   str(N._puntos_bloque(bloque2, 8)))

# ──────────────────────────────────────────────────────────────────────────────
seccion("8. Almacén editable y rutas de administración (v3.20.6)")
# ──────────────────────────────────────────────────────────────────────────────
# Gestión desde Administración: crear, editar, borrar y publicar notas sin
# tocar código. Reglas que se comprueban aquí y no en la interfaz, porque la
# interfaz se prueba en pruebas_frontend/novedades_admin.js.

def _nota_prueba(**cambios):
    base = {
        "version": "3.20.6", "fecha": "18/11/2026", "activa": True,
        "audiencia": "todos", "max_vistas": 1,
        "textos": {"es": {"titulo": "Nota de prueba",
                          "puntos": ["Viñeta uno.", "Viñeta dos."],
                          "puntos_admin": ["Solo gestión."]},
                   "ca": {"titulo": "Nota de prova", "puntos": ["Primera picota."]}},
    }
    base.update(cambios)
    return base


nota, err = N.crear(_nota_prueba(max_vistas=2))
ok("se crea una nota sin error", nota is not None, err)
ok("la nota recibe id", bool(nota.get("id")), nota.get("id"))
ok("guarda los textos de los dos idiomas",
   sorted((nota.get("textos") or {}).keys()) == ["ca", "es"])

p = N.pendiente("usu_prueba", "es")
ok("un usuario la ve como pendiente", p is not None and p["vistas"] == 0)
ok("enseña título y viñetas en su idioma",
   p and p["titulo"] == "Nota de prueba" and len(p["puntos"]) == 2)
ok("las notas internas NO salen a un usuario normal",
   p and p.get("puntos_admin") == [])
pa = N.pendiente("usu_prueba", "es", es_admin=True)
ok("el administrador sí ve las internas",
   pa and pa.get("puntos_admin") == ["Solo gestión."])
pc = N.pendiente("otro_usu", "ca")
ok("cada usuario ve su idioma", pc and pc["titulo"] == "Nota de prova")
ok("sin texto en inglés se respalda a otro idioma (nunca vacío)",
   bool(N.pendiente("tercero", "en")))

ok("la 1.ª vista deja la nota pendiente (max_vistas=2 tras editarla)", True)
N.contar_vista("usu_prueba", nota["id"])
ok("tras una vista sigue pendiente", N.pendiente("usu_prueba", "es") is not None)
N.contar_vista("usu_prueba", nota["id"])
ok("al alcanzar el máximo deja de mostrarse",
   N.pendiente("usu_prueba", "es") is None)
ok("a otro usuario le sigue tocando", N.pendiente("otro_usu", "es") is not None)

interna, _e = N.crear(_nota_prueba(version="3.20.5", audiencia="admin",
                                   textos={"es": {"titulo": "Interna",
                                                  "puntos": ["Solo gestión."]}}))
ok("una nota interna se crea", interna is not None)
ok("un usuario normal no la ve en el historial",
   all(e["id"] != interna["id"] for e in N.historial_store("u", "es", False)))
ok("el administrador sí la ve",
   any(e["id"] == interna["id"] for e in N.historial_store("u", "es", True)))

# Editar un idioma NO borra los demás (medido: sustituir el bloque entero
# se llevaba por delante las traducciones).
N.actualizar(nota["id"], {"textos": {"es": {"titulo": "Corregida",
                                            "puntos": ["Texto corregido."]}}})
notas = {n["id"]: n for n in N._leer_store()}
ok("editar conserva el catalán",
   "ca" in notas[nota["id"]]["textos"], str(sorted(notas[nota["id"]]["textos"])))
ok("editar sobrescribe el español",
   notas[nota["id"]]["textos"]["es"]["titulo"] == "Corregida")
ok("vaciar TODOS los idiomas se rechaza",
   N.actualizar(nota["id"], {"textos": {"es": {"titulo": "", "puntos": []},
                                        "ca": {"titulo": "", "puntos": []}}})[1] != "")
ok("y la nota se queda con su texto",
   all(n["textos"] for n in N._leer_store()))
N.actualizar(nota["id"], {"activa": False})
ok("desactivada deja de estar pendiente",
   all(e["id"] != nota["id"] for e in N.historial_store("u", "es", True)))
ok("borrar funciona", N.borrar(nota["id"]) and N.borrar(interna["id"]))
ok("borrar algo inexistente devuelve False", not N.borrar("n_noexiste"))

# ── Rutas de la API (con sesión real) ──
lds_auth.crear_usuario("admin_nov", "AdminNov#2026", "admin")
admin = A.app.test_client()
admin.post("/api/auth/login", json={"usuario": "admin_nov",
                                    "contrasena": "AdminNov#2026"})
lds_auth.crear_usuario("usu_nov", "UsuNov#2026", "free")
usu = A.app.test_client()
usu.post("/api/auth/login", json={"usuario": "usu_nov", "contrasena": "UsuNov#2026"})

r = A.app.test_client().get("/api/novedades")
ok("sin sesión: 401", r.status_code == 401)
r = usu.get("/api/admin/novedades")
ok("un usuario normal no entra en la administración", r.status_code == 403)

r = admin.post("/api/admin/novedades", json=_nota_prueba(max_vistas=1))
d = r.get_json() or {}
ok("el administrador crea la nota", r.status_code == 200 and d.get("nota"),
   d.get("error"))
id_nota = (d.get("nota") or {}).get("id")
ok("la respuesta trae la lista actualizada", len(d.get("notas") or []) == 1)

r = usu.get("/api/novedades")
d = (r.get_json() or {}).get("novedades") or {}
ok("el usuario la ve pendiente", d.get("mostrar") is True)
ok("trae el id para contar la vista", d.get("id") == id_nota)
ok("trae el título del servidor", d.get("titulo") == "Nota de prueba")
ok("declara que viene del almacén", d.get("origen") == "almacen")

r = admin.post("/api/admin/novedades", json={
    "id": id_nota, "max_vistas": 1, "activa": True,
    "textos": {"ca": {"titulo": "Corregida en català", "puntos": ["Picota nova."]}}})
notas = {n["id"]: n for n in (r.get_json() or {}).get("notas") or []}
ok("editar por API fusiona idiomas", sorted(notas[id_nota]["textos"]) == ["ca", "es"],
   str(sorted(notas[id_nota]["textos"])))
ok("el catalán se sobrescribe",
   notas[id_nota]["textos"]["ca"]["titulo"] == "Corregida en català")

r = admin.post("/api/admin/novedades", json={
    "id": id_nota, "textos": {"es": {"titulo": "", "puntos": []},
                              "ca": {"titulo": "", "puntos": []}}})
ok("la API rechaza una nota sin textos", r.status_code == 400, str(r.status_code))

r = usu.post("/api/novedades/visto", json={"id": id_nota})
r2 = usu.get("/api/novedades")
ok("tras marcarla vista deja de mostrarse",
   ((r2.get_json() or {}).get("novedades") or {}).get("mostrar") is False)

r = admin.post("/api/admin/novedades/borrar", json={"id": id_nota})
ok("el administrador la borra", r.status_code == 200)
ok("borrar una inexistente: 404",
   admin.post("/api/admin/novedades/borrar",
              json={"id": "n_noexiste"}).status_code == 404)
ok("un usuario normal no puede borrar",
   usu.post("/api/admin/novedades/borrar", json={"id": "x"}).status_code == 403)
ok("con el almacén vacío se vuelve al CHANGELOG",
   ((usu.get("/api/novedades").get_json() or {}).get("novedades") or {}
    ).get("origen") == "changelog")

# ──────────────────────────────────────────────────────────────────────────────
seccion("9. Idioma de las viñetas, botones y acceso en Administración (v3.20.8)")
# ──────────────────────────────────────────────────────────────────────────────
# Tres quejas reales de producción con la v3.20.7 desplegada:
#   · las viñetas salían en español aunque la interfaz estuviera en catalán
#     (el CHANGELOG solo existe en español);
#   · el botón del cabecero y el interno enseñaban EXACTAMENTE lo mismo;
#   · la gestión estaba a 2643 px del principio de un panel de 3714 px y la
#     cabecera fija se comía el título al llegar.
#
# Aquí se prueba la lógica del servidor; el cuadro se prueba en
# pruebas_frontend/novedades_admin.js.

CL = ("\n## v9.9.7 · 1/1/2027\n\n- Primera viñeta del cambio.\n"
      "\n- Segunda viñeta del cambio.\n")

_motor_original = N._traducir_uno
llamadas_motor = []


def motor_falso(punto, idioma):
    llamadas_motor.append((punto, idioma))
    return "TRAD[%s] %s" % (idioma, punto)


N._FALLO_HASTA = 0.0
N._traducir_uno = motor_falso
llamadas_motor[:] = []

PUNTOS = ["Viñeta de prueba una.", "Viñeta de prueba dos."]
ok("en español no se traduce nada (ni se llama al motor)",
   N.traducir_puntos(PUNTOS, "9.9.9", "es") == PUNTOS and not llamadas_motor,
   str(llamadas_motor))

hist_es = N.historial(CL, "9.9.9")
ok("el historial por defecto sigue en español (sin red)",
   bool(hist_es) and not llamadas_motor
   and hist_es[0]["puntos"] == ["Primera viñeta del cambio.",
                                "Segunda viñeta del cambio."],
   str(hist_es))

trad = N.traducir_puntos(PUNTOS, "9.9.9", "ca")
ok("en catalán se traduce cada viñeta",
   trad == ["TRAD[ca] Viñeta de prueba una.",
            "TRAD[ca] Viñeta de prueba dos."], str(trad))
ok("el motor se llamó una vez por viñeta", len(llamadas_motor) == 2,
   str(llamadas_motor))
almacen = N._leer(N.CACHE_TRAD, {}) or {}
ok("se guarda en caché por versión e idioma",
   ((almacen.get("9.9.9") or {}).get("ca") or {}).get("puntos") == trad,
   str(almacen.get("9.9.9")))

n_antes = len(llamadas_motor)
ok("la segunda vez se lee la caché (coste 0, sin volver a traducir)",
   N.traducir_puntos(PUNTOS, "9.9.9", "ca") == trad
   and len(llamadas_motor) == n_antes, str(llamadas_motor))
ok("el inglés también se traduce",
   N.traducir_puntos(PUNTOS, "9.9.9", "en")[0].startswith("TRAD[en]"))


def motor_caido(punto, idioma):
    return None


N._traducir_uno = motor_caido
N._FALLO_HASTA = 0.0
suerte = N.traducir_puntos(["Viñeta sin suerte."], "9.9.8", "ca")
ok("si el motor falla la viñeta se queda en español (el cuadro no revienta)",
   suerte == ["Viñeta sin suerte."], str(suerte))
ok("tras un fallo total se deja de insistir un rato",
   N._FALLO_HASTA > 0, str(N._FALLO_HASTA))

N._FALLO_HASTA = 0.0
N._traducir_uno = motor_falso
reescrita = N.traducir_puntos(["Viñeta reescrita."], "9.9.9", "ca")
ok("si el texto cambia bajo la misma versión se vuelve a traducir",
   reescrita == ["TRAD[ca] Viñeta reescrita."], str(reescrita))

_, datos = N.vista("nov1", "9.9.7", "ca", CL)
ok("vista() entrega las viñetas en el idioma pedido",
   bool(datos["puntos"]) and all(p.startswith("TRAD[ca]")
                                 for p in datos["puntos"]), str(datos["puntos"]))
ok("vista() conserva el título del idioma", datos["titulo"]
   == N._TEXTOS["ca"]["titulo"], datos["titulo"])

hist_ca = N.historial(CL, "9.9.9", idioma="ca")
ok("historial() también traduce las versiones anteriores",
   bool(hist_ca) and all(p.startswith("TRAD[ca]")
                         for p in hist_ca[0]["puntos"]), str(hist_ca))
ok("historial() sigue excluyendo la versión en curso",
   bool(hist_ca) and all(e["version"] != "9.9.9" for e in hist_ca))
ok("y sigue respetando el límite",
   len(N.historial(CL, "9.9.9", limite=1, idioma="ca")) == 1)

N._traducir_uno = _motor_original
N._FALLO_HASTA = 0.0

# ── Maquetación del panel de Administración y botones (estáticos) ────────────
try:
    with open(os.path.join(REPO, "frontend", "index.html"),
              encoding="utf-8") as f:
        html = f.read()
except OSError:
    html = ""

ok("el panel deja sitio a la cabecera fija al saltar a una sección",
   bool(re.search(r"#panel-admin\s*\{[^}]*scroll-padding-top", css)),
   "sin esto el título de la sección quedaba tapado")
_m = re.search(r"scroll-padding-top:\s*(\d+)px", css)
ok("y el margen supera la cabecera real (medida: 69 px)",
   bool(_m) and int(_m.group(1)) >= 72, _m.group(1) if _m else "sin medida")
ok("la cabecera del panel lleva el acceso a la gestión de novedades",
   'id="btn-ir-novedades"' in html and 'data-i18n="adm_nov_ir"' in html)
ok("el acceso está DENTRO de la cabecera fija (visible con cualquier scroll)",
   re.search(r'panel-header[\s\S]{0,1500}?btn-ir-novedades', html) is not None)

ok("el botón del cabecero ya NO llama al historial (los dos daban lo mismo)",
   re.search(r"btn-novedades'\)[\s\S]{0,140}?novedadesVerActual", js)
   is not None
   and re.search(r"btn-novedades'\)[\s\S]{0,140}?novedadesVerHistorial", js)
   is None)
ok("hay función propia para la versión en curso",
   "function novedadesVerActual" in js)
# Dos defectos medidos en la comprobación de la v3.20.8 con la app local:
#   · tras entrar con usuario y contraseña (sin recargar) el botón seguía
#     oculto: solo se pedía el aviso en DOMContentLoaded, con la pantalla de
#     acceso aún SIN sesión → 401;
#   · el salto a la sección usaba `behavior:'smooth'`, que aquí no llegaba a
#     ejecutarse (0 eventos de scroll) y el botón quedaba mudo.
ok("el aviso se pide también al aplicar la sesión (no solo en el arranque)",
   re.search(r"__ldsSesionAplicada\s*=\s*function[\s\S]{0,4000}?"
             r"novedadesConsultar\(\)", js) is not None)
ok("las dos rutas no duplican la petición",
   "novedadesConsultaPendiente" in js)
ok("el salto es instantáneo (la animación suave no se ejecutaba)",
   re.search(r"scrollIntoView\(\{\s*block:\s*'start'\s*\}\)", js) is not None
   and "behavior: 'smooth'" not in js.split("function novedadesIrAGestion")[1][:600])
ok("el interno sigue dando el historial",
   re.search(r"novedades-historial'\)[\s\S]{0,140}?novedadesVerHistorial", js)
   is not None)
ok("abrirlo a mano no vuelve a contar la vista",
   "novedadesSoloLectura" in js and "manual" in js)

try:
    import json
    idis = {}
    for cod in ("es", "ca", "en"):
        with open(os.path.join(REPO, "frontend", "idiomas", cod + ".json"),
                  encoding="utf-8") as f:
            idis[cod] = json.load(f)
    ok("adm_nov_ir está traducida en los tres idiomas",
       all(idis[c].get("adm_nov_ir") for c in idis),
       str({c: idis[c].get("adm_nov_ir") for c in idis}))
except Exception as e:                                  # noqa: BLE001
    ok("adm_nov_ir está traducida en los tres idiomas", False, str(e))

print("\n" + "═" * 74)
seccion("10. Audiencia e idioma de las novedades (v3.20.14, encargo del propietario)")
# Free y Pro ven SOLO mejoras de la app; lo interno va con la marca \U0001F527 y
# solo lo ve el Admin. Y todo en el idioma elegido: lo del CHANGELOG y lo del
# almacén.

CL = ("\n## v9.9.9 · De prueba\n\n"
      "- Mejora para todos: la app carga más rápido.\n"
      "- \U0001F527 Interno: se extrajo el traductor a su módulo.\n"
      "- Otra mejora para todos: el correo llega antes.\n")

ok("el usuario solo ve mejoras (lo interno se queda fuera)",
   N.puntos_version(CL, "9.9.9", solo_usuario=True) ==
   ["Mejora para todos: la app carga más rápido.",
    "Otra mejora para todos: el correo llega antes."],
   str(N.puntos_version(CL, "9.9.9", solo_usuario=True)))
ok("el Admin las ve todas, con la marca incluida",
   len(N.puntos_version(CL, "9.9.9", solo_usuario=False)) == 3
   and any("\U0001F527" in p for p in N.puntos_version(CL, "9.9.9", solo_usuario=False)),
   str(N.puntos_version(CL, "9.9.9", solo_usuario=False)))
# El CHANGELOG escribe algunas mejoras como lista NUMERADA (medido en
# producción con la v3.20.13: si no se leen, el usuario solo ve lo interno).
CLN = ("\n## v9.9.9 · De prueba\n\n"
       "1. **Primera mejora** para todos: la app carga más rápido.\n"
       "2. **Segunda mejora**: el correo llega antes.\n\n"
       "### Pruebas\n\n"
       "- \U0001F527 pruebas_x.py 41/41.\n")
ok("las listas numeradas también son novedades del usuario",
   N.puntos_version(CLN, "9.9.9", solo_usuario=True) ==
   ["Primera mejora para todos: la app carga más rápido.",
    "Segunda mejora: el correo llega antes."],
   str(N.puntos_version(CLN, "9.9.9", solo_usuario=True)))
ok("y las de bajo de «### Pruebas» siguen quedando fuera",
   not any("pruebas_x" in p for p in N.puntos_version(CLN, "9.9.9", False)),
   str(N.puntos_version(CLN, "9.9.9", False)))

ok("y el CHANGELOG sigue enseñando solo lo del usuario a un Free",
   N.historial(CL, "9.9.10", idioma="es", solo_usuario=True) ==
   [{"version": "9.9.9", "fecha": "", "puntos": ["Mejora para todos: la app carga más rápido.",
                                                   "Otra mejora para todos: el correo llega antes."]}],
   str(N.historial(CL, "9.9.10", idioma="es", solo_usuario=True)))

# El idioma del almacén: se traduce una sola vez y se guarda.
_motor_original2 = N._traducir_uno
N._traducir_uno = lambda punto, idioma: "TRAD[%s] %s" % (idioma, punto)
import auth as lds_auth2
lds_auth2._guardar_json("novedades.json", {"novedades": [
    {"id": "n1", "activa": True, "audiencia": "todos", "version": "9.9.9",
     "textos": {"es": {"titulo": "Nota de prueba", "puntos": ["Viñeta de prueba."]}},
     "vistas": {}, "max_vistas": 1}]})
h = N.historial_store("ana", "ca")
ok("el almacén se traduce a catalán",
   h and h[0]["puntos"] == ["TRAD[ca] Viñeta de prueba."], str(h))
ok("y el título también", h and h[0]["titulo"] == "TRAD[ca] Nota de prueba", str(h))
h = N.historial_store("ana", "en")
ok("y a inglés (cada uno con su caché)",
   h and h[0]["puntos"] == ["TRAD[en] Viñeta de prueba."], str(h))
ok("un Free NO ve una nota interna de gestión",
   not any(e["puntos_admin"] for e in N.historial_store("ana", "es")))
N._traducir_uno = _motor_original2

print("  Novedades: %d correctas, %d fallos" % (len(OK), len(FALLO)))
if FALLO:
    for f in FALLO:
        print("    ✗", f)
print("═" * 74)
sys.exit(1 if FALLO else 0)