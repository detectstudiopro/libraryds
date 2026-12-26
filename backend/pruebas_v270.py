#!/usr/bin/env python3
"""Batería v2.7.0 — LibraryDS (bloques A–G del plan integral).

Verifica con hechos reales (ficheros, JSON, fuentes y, si el servidor
aislado responde, HTTP) las mejoras de la versión 2.7.0:

  A. Tipografía autoalojada (Libre Baskerville, OFL) + /fonts/ público.
  A. Tokens de contraste nuevos (--borde-campo, --exito-texto, --aviso-texto).
  A. Escala de espaciado (--esp-*) y contenedores migrados.
  B. Estados vacíos por panel + progreso por etapas reales.
  C. Foco visible global, aria-current, <form> real en el acceso.
  D. Paleta de acciones (Cmd/Ctrl+K) con permisos.
  E. Corrección categorizada (chip + recuento por regla).
  F. Glosario por identidad (localStorage) + i18n es/ca/en.
  G. @media print + modo lectura sin distracciones.

Uso:  python3 pruebas_v270.py
Opcional: LDS_PRUEBA_URL=http://127.0.0.1:5110 LDS_PRUEBA_USUARIO=...
          LDS_PRUEBA_CLAVE=...  para las comprobaciones HTTP en vivo.
"""
import json
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PASADAS = 0
FALLIDAS = []
FRONT = os.path.join(RAIZ, "frontend")


def ok(nombre, cond, detalle=""):
    global PASADAS
    if cond:
        PASADAS += 1
        print(f"  ✓ {nombre}")
    else:
        FALLIDAS.append(nombre)
        print(f"  ✗ {nombre}  {detalle}")


def seccion(titulo):
    print(f"\n── {titulo} " + "─" * max(0, 56 - len(titulo)))


def leer(ruta):
    with open(os.path.join(RAIZ, ruta), encoding="utf-8") as f:
        return f.read()


css = leer("frontend/style.css")
js = leer("frontend/script.js")
html = leer("frontend/index.html")
auth = leer("frontend/auth.js")
app_py = leer("backend/app.py")

# ══════════════════════════════════════════════════════════════
seccion("A · Tipografía autoalojada")
ok("A.1 · @font-face declarado", css.count("@font-face") == 4,
   f"hay {css.count('@font-face')}")
ok("A.2 · font-display: swap (nunca bloquea)", css.count("font-display: swap") == 4)
ok("A.3 · sin dependencias externas (todo local)",
   "fonts.googleapis.com" not in css and "fonts.gstatic.com" not in css)
for f in ("libre-baskerville-400-latin.woff2",
          "libre-baskerville-400-latin-ext.woff2",
          "libre-baskerville-400-italic-latin.woff2",
          "libre-baskerville-400-italic-latin-ext.woff2"):
    ruta = os.path.join(FRONT, "fonts", f)
    ok(f"A.4 · fuente presente: {f}", os.path.isfile(ruta) and os.path.getsize(ruta) > 5000)
ok("A.5 · /fonts/ servible sin sesión (reglas del backend)",
   'ruta.startswith("/fonts/")' in app_py and app_py.count('ruta.startswith("/fonts/")') >= 2)
ok("A.6 · la pila tipográfica usa la fuente",
   "'Libre Baskerville', Georgia, serif" in css)

seccion("A · Contraste y espaciado")
ok("A.7 · token --borde-campo", "--borde-campo: #8f7a52" in css)
ok("A.8 · token --exito-texto (4,7:1)", "--exito-texto: #527a1c" in css)
ok("A.9 · token --aviso-texto (4,7:1)", "--aviso-texto: #8a6a1f" in css)
ok("A.10 · verde claro ya no se usa como texto de porcentaje",
   ".ia-humano .ia-cat-pct { color: var(--exito-texto); }" in css)
ok("A.11 · borde antiguo 1,34:1 fuera de los campos de formulario",
   css.count("var(--borde-campo)") > 0 and
   "border: 1px solid var(--border-suave)" not in
   css[css.find("textarea {"):css.find("textarea {") + 400])
ok("A.12 · escala de espaciado definida", "--esp-1: 4px" in css and "--esp-7: 48px" in css)
ok("A.13 · cabecera y nav sobre la escala",
   "padding: var(--esp-5) var(--esp-6);" in css and "padding: var(--esp-3) var(--esp-6);" in css)
ok("A.14 · panel y main sobre la escala",
   "padding: var(--esp-5);" in css and "padding: var(--esp-4) var(--esp-5);" in css)

seccion("B · Estados vacíos y progreso")
ok("B.1 · sistema de estados en JS", "const ESTADOS_VACIOS" in js and "function estadoVacio(" in js)
_i_est = js.find("const ESTADOS_VACIOS")
_obj_est = js[_i_est:js.find("};", _i_est)]
for p in ("editorial", "literario", "correccion", "traducciones", "ia", "consultas"):
    ok(f"B.2 · estado propio para {p}", f"\n    {p}: {{" in _obj_est)
ok("B.3 · estados iniciales al arrancar", "estadosVaciosIniciales();" in js)
ok("B.4 · al borrar se restauran", "Object.keys(ESTADOS_VACIOS).forEach(p => estadoVacio(p));" in js)
ok("B.5 · progreso con aria-live", 'aria-live", "polite"' in js or "aria-live" in js)
ok("B.6 · progreso por etapas REALES en preparar",
   js.count("progreso(_t(") >= 3 and "finally {\n        progreso(null)" in js)
ok("B.7 · animación indeterminada con prefers-reduced-motion",
   "@keyframes lds-indeterminado" in css and
   css[css.find("@media (prefers-reduced-motion"):].find("#lds-progreso-barra::after") >= 0)
ok("B.8 · CSS del estado vacío", ".estado-vacio {" in css and ".estado-vacio-titulo" in css)

seccion("C · Accesibilidad")
ok("C.1 · :focus-visible global", ":focus-visible {\n    outline: 2px solid var(--terracota);" in css)
ok("C.2 · aria-current en la navegación",
   "btn.setAttribute('aria-current', 'page');" in js and "removeAttribute('aria-current')" in js)
ok("C.3 · <form> real en el acceso", '<form id="lds-login-form"' in auth)
ok("C.4 · labels asociadas (for=)", 'for="lds-login-user"' in auth and 'for="lds-login-pass"' in auth)
ok("C.5 · botón de acceso es submit", '<button id="lds-login-btn" type="submit"' in auth)
ok("C.6 · Enter accede (submit handler)", 'forma.addEventListener("submit"' in auth)
ok("C.7 · resto de contraseñas en formularios",
   auth.count('onsubmit="return false"') >= 6)
ok("C.8 · autocomplete en contraseñas",
   auth.count('autocomplete="current-password"') >= 1 and
   auth.count('autocomplete="new-password"') >= 3)
# v3.17.0 (saneamiento): el formulario de acceso se reescribió en v2.7.0
# (bloque C). Las aserciones antiguas buscaban el cierre con comillas
# simples ('</div>' +), pero el código actual usa comillas dobles
# ("</div>" +), así que fallaban aunque el HTML estuviera bien formado.
# Se comprueba la estructura REAL: dentro del <form> de acceso, el
# contenedor de campos se cierra y después se cierra el form, y el enlace
# de recuperación queda DENTRO del contenedor.
_login = auth[auth.find("lds-login-form"):]
_login = _login[:_login.find("lds-rec-vista")] if "lds-rec-vista" in _login else _login
_cierre_campos = _login.rfind('"</div>" +')
_cierre_form = _login.find('"</form>" +')
_olvide = _login.find("He olvidado mi contrase")
ok("C.9 · div de campos bien cerrado antes del cierre del form",
   _cierre_campos > 0 and _cierre_form > _cierre_campos,
   "campos en %d, form en %d" % (_cierre_campos, _cierre_form))
ok("C.10 · contenedor de acceso cerrado (parser correcto)",
   _olvide > 0 and _cierre_campos > _olvide,
   "enlace en %d, cierre en %d" % (_olvide, _cierre_campos))

seccion("D · Paleta de acciones")
ok("D.1 · lista de acciones definida", "ACCIONES_PALETA = [" in js)
ok("D.2 · atajo Ctrl/Cmd+K", 'e.key === "k" || e.key === "K"' in js)
ok("D.3 · botón visible (alternativa táctil)", 'id="btn-paleta"' in html)
ok("D.4 · diálogo accesible", 'role="dialog"' in js and "aria-modal" in js)
ok("D.5 · navegación con teclado", "ArrowDown" in js and "ArrowUp" in js and "Escape" in js)
ok("D.6 · respeta permisos de administrador", "a.soloAdmin && rolActivo !== \"admin\"" in js)
ok("D.7 · no duplica funciones (pulsa controles reales)",
   "destino.click()" in js and "inicializarPaleta" in js)

seccion("E · Corrección categorizada")
ok("E.1 · mapa de categorías", "const CATEGORIAS_CORRECCION" in js)
ok("E.2 · usa la regla del motor (precisa)", "e.regla || e.tipo" in js)
ok("E.3 · chip visible con color accesible", ".corr-chip {" in css and "corr-cat-ortografia" in css)
ok("E.4 · recuento con desglose por categoría", "function correccionContador(" in js)
ok("E.5 · aplicar sugerencia conservado", "corr-btn-aplicar" in js and "cambiarPalabra(" in js)

seccion("F · Glosario")
ok("F.1 · clave por identidad (aislamiento)", "get glosario() { return ldsPrefijo() + 'glosario'; }" in js)
ok("F.2 · CRUD completo", all(f in js for f in ("function glosarioLeer(", "function glosarioGuardar(",
                                                 "function glosarioRender(", "function glosarioAnadir(")))
ok("F.3 · panel en Traducciones", 'id="glosario-form"' in html and 'id="glosario-lista"' in html)
ok("F.4 · uso opcional en traducción", "glosarioTextoParaTraduccion()" in js and
   "instruccionesCompletas" in js)
ok("F.5 · tipos pedidos (término, personaje, lugar, variante, definición, nota)",
   all(t in js for t in ("'Término'", "'Personaje'", "'Lugar'", "'Variante'", "'Definición'", "'Nota'")))
for idioma in ("es", "ca", "en"):
    d = json.load(open(os.path.join(FRONT, "idiomas", f"{idioma}.json"), encoding="utf-8"))
    ok(f"F.6 · i18n {idioma}: 8 claves del glosario",
       all(k in d for k in ("glossary_title", "glossary_term", "glossary_type",
                            "glossary_def", "glossary_add", "glossary_use")))

seccion("G · Impresión y modo lectura")
ok("G.1 · @media print con @page", "@media print" in css and "@page { margin: 18mm 16mm; }" in css)
ok("G.2 · sin ribbon ni estados vacíos al imprimir",
   css[css.find("@media print"):].find(".estado-vacio") >= 0 and
   css[css.find("@media print"):].find(".ribbon") >= 0)
ok("G.3 · solo el panel activo", ".panel.active {\n        display: block !important;" in css)
ok("G.4 · control de paginación (no cortar títulos)",
   "page-break-after: avoid" in css and "orphans: 3" in css)
ok("G.5 · botón de modo lectura", 'id="rb-lectura"' in html)
ok("G.6 · alternador sin tocar el documento", "function alternarModoLectura(" in js and
   "body.classList.toggle('modo-lectura'" in js)
ok("G.7 · Escape sale del modo lectura", "Escape" in js[js.find("inicializarModoLectura"):js.find("inicializarModoLectura") + 900])
ok("G.8 · CSS del modo lectura", "body.modo-lectura .ribbon" in css and "#lds-salir-lectura" in css)

# ══════════════════════════════════════════════════════════════
# Comprobaciones en vivo (opcionales): si hay servidor aislado
# ══════════════════════════════════════════════════════════════
URL = os.environ.get("LDS_PRUEBA_URL")
if URL:
    import urllib.request

    def get(ruta, cookie=None):
        req = urllib.request.Request(URL + ruta)
        if cookie:
            req.add_header("Cookie", cookie)
        try:
            with urllib.request.urlopen(req, timeout=8) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            return e.code, b""

    seccion("Vivo · servidor aislado")
    st, _ = get("/health")
    ok("V.1 · /health responde", st == 200, str(st))
    st, cuerpo = get("/fonts/libre-baskerville-400-latin.woff2")
    ok("V.2 · fuente pública sin sesión", st == 200 and len(cuerpo) > 5000, str(st))
    st, _ = get("/style.css.bak_version_1502")
    ok("V.3 · copias de seguridad siguen bloqueadas", st in (401, 404), str(st))

    usuario = os.environ.get("LDS_PRUEBA_USUARIO", "testadmin")
    clave = os.environ.get("LDS_PRUEBA_CLAVE", "ClaveTest-2026")
    req = urllib.request.Request(
        URL + "/api/auth/login", method="POST",
        data=json.dumps({"usuario": usuario, "contrasena": clave}).encode(),
        headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=8) as r:
            sesion = r.headers.get("Set-Cookie", "")
    except Exception as e:  # noqa: BLE001
        sesion = ""
        ok("V.4 · login", False, str(e))
    galleta = sesion.split("lds_sesion=")[1].split(";")[0] if "lds_sesion=" in sesion else None
    ok("V.4 · login obtiene sesión", bool(galleta))
    if galleta:
        req = urllib.request.Request(
            URL + "/correccion", method="POST",
            data=json.dumps({"texto": "Que paso ayuda ayuda? anos.",
                             "modo": "ortografia"}).encode(),
            headers={"Content-Type": "application/json",
                     "Cookie": f"lds_sesion={galleta}"})
        with urllib.request.urlopen(req, timeout=30) as r:
            d = json.loads(r.read())["data"]
        tipos = {e.get("tipo") for e in d.get("errores", [])}
        reglas = {e.get("regla") for e in d.get("errores", [])}
        ok("V.5 · corrección devuelve tipo y regla",
           bool(tipos) and bool(reglas), f"{tipos} / {reglas}")

# ══════════════════════════════════════════════════════════════
print("\n" + "═" * 60)
print(f"  Pasadas: {PASADAS}   Fallidas: {len(FALLIDAS)}")
for f in FALLIDAS:
    print(f"    ✗ {f}")
sys.exit(1 if FALLIDAS else 0)
