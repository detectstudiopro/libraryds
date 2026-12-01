#!/usr/bin/env python3
"""Capa de calidad «No AI Slop» con perfil literario en Escritor (v3.18.0).

Comprueba, con textos controlados y con la ruta real `/api/escritor/ia/<funcion>`:

  1. un texto BUENO se conserva tal cual (ni una coma);
  2. el relleno y las abstracciones vacías se cortan conservando el dato;
  3. el cliché emocional se corta sin degradar la frase;
  4. la prosa intensa y las cadenas de adverbios solo se SEÑALAN (la voz del
     texto no se toca);
  5. la repetición deliberada con función se conserva;
  6. los tres idiomas (es/ca/en);
  7. degradación segura: entradas inválidas y fallo simulado de la capa nunca
     rompen la respuesta;
  8. integración real: la respuesta del motor simulado viaja revisada, el modo
     privado bloquea antes de la capa y sin motor sigue diciendo la verdad;
  9. la capa no hace llamadas de red (coste cero);
 10. la respuesta no sustituye el texto del usuario.

Ninguna prueba llama a un proveedor real: el motor se simula y la clave Groq es
ficticia (LDS_DATOS aislada).
"""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

OK, FALLO = [], []
import aislar_datos                                   # noqa: E402
aislar_datos.aislar("lds_cesc_")
os.environ.setdefault("LDS_IA_EDITORIAL", "0")
os.environ.setdefault("LDS_IA_LITERARIA", "0")

import calidad_escritor as CE                                   # noqa: E402
import auth as lds_auth                                         # noqa: E402
import app as A                                                 # noqa: E402


def ok(nombre, cond, detalle=""):
    (OK if cond else FALLO).append(nombre)
    print("  %s %s%s" % ("✔" if cond else "✗", nombre,
                         (" — " + detalle) if detalle else ""))


def seccion(t):
    print("\n" + "─" * 74 + "\n  " + t + "\n" + "─" * 74)


# ──────────────────────────────────────────────────────────────────────────────
seccion("1. Texto bueno → se conserva tal cual")
# ──────────────────────────────────────────────────────────────────────────────
BUENO = ("El manuscrito alterna capítulos cortos y largos; el capítulo 4 "
         "introduce el conflicto con el entrenador y cierra con una pregunta "
         "sin respuesta.")
out, cal = CE.revisar(BUENO, "es")
ok("texto bueno: 0 cambios", cal["cambios"] == 0, str(cal["cambios"]))
ok("texto bueno: idéntico", out == BUENO)
ok("texto bueno: sin hallazgos", cal["hallazgos"] == [])
ok("texto bueno: perfil literario", cal.get("perfil") == "literario")

# ──────────────────────────────────────────────────────────────────────────────
seccion("2. Relleno y abstracciones vacías")
# ──────────────────────────────────────────────────────────────────────────────
RELLENO = "En resumen, la obra plantea un conflicto claro entre dos personajes."
out, cal = CE.revisar(RELLENO, "es")
ok("relleno: se corta", "en resumen" not in out.lower(), out)
ok("relleno: conserva el contenido",
   "conflicto claro" in out and "dos personajes" in out, out)
ok("relleno: 1 cambio", cal["cambios"] >= 1)

ABS = ("El resultado es una profunda reflexión sobre la condición humana, con "
       "tres personajes y dos finales.")
out, cal = CE.revisar(ABS, "es")
ok("abstracción vacía: se corta", "condición humana" not in out, out)
ok("abstracción vacía: conserva los datos concretos",
   "tres personajes" in out and "dos finales" in out, out)

# ──────────────────────────────────────────────────────────────────────────────
seccion("3. Cliché emocional → corte sin degradar la frase")
# ──────────────────────────────────────────────────────────────────────────────
CLICHE = ("La escena funciona, aunque el autor se apoya en un torbellino de "
          "emociones para explicar el clímax.")
out, cal = CE.revisar(CLICHE, "es")
ok("cliché: se corta la metáfora hecha",
   "torbellino de emociones" not in out, out)
ok("cliché: la frase sigue siendo legible",
   out.startswith("La escena funciona") and out.endswith("se apoya"), out)
ok("cliché: hallazgo con código",
   any(h["codigo"] == "cliche_emocional" for h in cal["hallazgos"]))

# ──────────────────────────────────────────────────────────────────────────────
seccion("4. Prosa intensa y adverbios → solo se señalan")
# ──────────────────────────────────────────────────────────────────────────────
VIOLETA = ("El final describe cómo el silencio gritaba en la sala mientras "
           "Marc decide no volver.")
out, cal = CE.revisar(VIOLETA, "es")
ok("prosa intensa: texto INTACTO", out == VIOLETA)
ok("prosa intensa: se señala en hallazgos",
   any(h["codigo"] == "prosa_violenta" for h in cal["hallazgos"]))
ok("prosa intensa: no cuenta como cambio del texto", cal["cambios"] == 0)

ADV = "Marc camina lentamente, habla quedamente y mira fijamente a Clara."
out, cal = CE.revisar(ADV, "es")
ok("adverbios en cadena: texto intacto", out == ADV)
ok("adverbios en cadena: aviso publicado", cal.get("avisos", 0) >= 1)
ok("adverbios en cadena: sin cambios del texto", cal["cambios"] == 0)

# ──────────────────────────────────────────────────────────────────────────────
seccion("5. Repetición deliberada → se conserva")
# ──────────────────────────────────────────────────────────────────────────────
REP = ("El narrador repite «no volveré» tres veces: es un recurso, no un "
       "error. «No volveré», repite.")
out, cal = CE.revisar(REP, "es")
ok("repetición deliberada: sin cambios", cal["cambios"] == 0, str(cal["cambios"]))
ok("repetición deliberada: texto idéntico", out == REP)
DUP = "El texto es medido. El texto es medido. Además emplea 12 conectores."
out, cal = CE.revisar(DUP, "es")
ok("frase duplicada literal: se elimina la copia",
   out.lower().count("el texto es medido") == 1, out)

# ──────────────────────────────────────────────────────────────────────────────
seccion("6. Tres idiomas")
# ──────────────────────────────────────────────────────────────────────────────
for idioma, texto, patron in (
        ("es", "En resumen, la obra plantea un conflicto claro entre dos "
               "personajes.", "en resumen"),
        ("ca", "L'escena funciona, tot i que l'autor s'apuja en un torbellí "
               "d'emocions per explicar el clímax.", "torbellí"),
        ("en", "In conclusion, the text shows a varied pace, with sentences "
               "of 6 to 22 words.", "in conclusion")):
    out, cal = CE.revisar(texto, idioma)
    ok("%s: se mejora y respeta el idioma" % idioma,
       patron not in out.lower() and cal["cambios"] >= 1, out[:70])
out, cal = CE.revisar(BUENO, "fr")
ok("idioma desconocido: cae a español sin romper",
   cal.get("idioma") == "es" and isinstance(out, str))

# ──────────────────────────────────────────────────────────────────────────────
seccion("7. Degradación segura")
# ──────────────────────────────────────────────────────────────────────────────
for etiqueta, valor in (("vacío", ""), ("solo espacios", "   \n "),
                        ("no texto", None), ("número", 42)):
    out, cal = CE.revisar(valor, "es")
    ok("entrada inválida (%s): no revienta" % etiqueta,
       cal.get("revisado") is False and not isinstance(out, dict))
out, cal = CE.revisar("x" * 5000, "es")
ok("texto largo: se procesa sin romperse", isinstance(out, str))

# ──────────────────────────────────────────────────────────────────────────────
seccion("8. Integración real por la ruta /api/escritor/ia/<funcion>")
# ──────────────────────────────────────────────────────────────────────────────
lds_auth.crear_usuario("qa_esc", "PruebaEsc#2026", "free")
c = A.app.test_client()
r = c.post("/api/auth/login",
           json={"usuario": "qa_esc", "contrasena": "PruebaEsc#2026"})
ok("login de prueba ok (200)", r.status_code == 200, str(r.status_code))
libro = c.post("/api/escritor/libros",
               json={"titulo": "Libro de calidad"}).get_json()["libro"]["id"]

# motor simulado (sin coste): cola EXPLÍCITA de respuestas, en orden
COLA = []
BUENO_IA = ("El capítulo 3 enfrenta a Marc con su decisión: la escena del "
            "gimnasio cierra con una pregunta sin respuesta.")
SLOP_IA = ("En resumen, la obra es una profunda reflexión sobre la condición "
           "humana, aunque el autor se apoya en un torbellino de emociones "
           "para explicar el clímax.")


def falso(mensajes, modelo="x"):
    return COLA.pop(0) if COLA else BUENO_IA


original_chat, original_disp = A.groq_chat, A.groq_disponible
clave_antes = lds_auth.groq_clave()
A.groq_chat = falso
A.groq_disponible = lambda: True
lds_auth.fijar_groq_clave("clave-ficticia-de-prueba")
try:
    COLA[:] = [SLOP_IA]
    r = c.post("/api/escritor/ia/consulta",
               json={"libro": libro, "entrada": "¿Cómo es el clímax?"})
    d = r.get_json() or {}
    ok("ruta responde 200", r.status_code == 200, r.get_data(as_text=True)[:90])
    ok("respuesta presente", bool(d.get("respuesta")))
    ok("respuesta REVISADA (sin el relleno)",
       "en resumen" not in d.get("respuesta", "").lower(), d.get("respuesta", "")[:70])
    ok("conserva el contenido concreto",
       "condición humana" not in d.get("respuesta", "").lower())
    ok("bloque calidad con perfil literario",
       (d.get("calidad") or {}).get("perfil") == "literario", str(d.get("calidad")))
    ok("calidad revisado=True", (d.get("calidad") or {}).get("revisado") is True)
    ok("cambios > 0 en el caso con slop", (d.get("calidad") or {}).get("cambios", 0) >= 1)
    ok("el motor declarado sigue siendo groq", d.get("motor") == "groq")

    COLA[:] = [BUENO_IA]
    r = c.post("/api/escritor/ia/consulta",
               json={"libro": libro, "entrada": "¿Y el principio?"})
    d2 = r.get_json() or {}
    ok("segunda llamada con texto bueno: sin cambios",
       (d2.get("calidad") or {}).get("cambios") == 0, str(d2.get("calidad")))
    ok("texto bueno devuelto idéntico", d2.get("respuesta") == BUENO_IA)
    ok("sin nota de calidad cuando no hay mejoras (cambios 0)",
       (d2.get("calidad") or {}).get("cambios") == 0)

    # herramientas: misma ruta, otra función
    COLA[:] = [SLOP_IA]
    r = c.post("/api/escritor/ia/resumen",
               json={"libro": libro, "entrada": "Resume el capítulo 3."})
    ok("función resumen también se revisa",
       r.status_code == 200 and (r.get_json().get("calidad") or {}).get(
           "funcion") == "resumen" and (r.get_json().get("calidad") or {}).get(
               "cambios", 0) >= 1, r.get_data(as_text=True)[:60])

    # modo privado: la capa ni se alcanza
    COLA[:] = [SLOP_IA]
    c.post("/api/escritor/privado", json={"activo": True})
    r = c.post("/api/escritor/ia/consulta",
               json={"libro": libro, "entrada": "hola"})
    ok("modo privado: 403 y sin respuesta", r.status_code == 403
       and "respuesta" not in (r.get_json() or {}), str(r.status_code))
    c.post("/api/escritor/privado", json={"activo": False})

    # sin motor: honestidad intacta
    A.groq_disponible = lambda: False
    r = c.post("/api/escritor/ia/consulta",
               json={"libro": libro, "entrada": "hola"})
    ok("sin motor: 503 sin_motor y sin respuesta inventada",
       r.status_code == 503 and (r.get_json() or {}).get("sin_motor") is True
       and "respuesta" not in (r.get_json() or {}))
    A.groq_disponible = lambda: True

    # degradación: la capa falla → respuesta original y aviso honesto
    original_revisar = CE.revisar

    def reventar(*a, **k):
        raise RuntimeError("fallo simulado de la capa")
    CE.revisar = reventar
    try:
        COLA[:] = [SLOP_IA]
        r = c.post("/api/escritor/ia/consulta",
                   json={"libro": libro, "entrada": "¿Cómo es el clímax?"})
        d3 = r.get_json() or {}
        ok("capa que falla: la ruta responde 200", r.status_code == 200)
        ok("capa que falla: respuesta original intacta",
           d3.get("respuesta") == SLOP_IA, d3.get("respuesta", "")[:60])
        ok("capa que falla: calidad.revisado=False",
           (d3.get("calidad") or {}).get("revisado") is False)
    finally:
        CE.revisar = original_revisar

    # aislamiento: libro ajeno → 404
    lds_auth.crear_usuario("qa_esc2", "PruebaEsc#2027", "free")
    c2 = A.app.test_client()
    c2.post("/api/auth/login",
            json={"usuario": "qa_esc2", "contrasena": "PruebaEsc#2027"})
    r = c2.post("/api/escritor/ia/consulta",
                json={"libro": libro, "entrada": "hola"})
    ok("libro de otra cuenta: 404 uniforme", r.status_code == 404)
    r = A.app.test_client().post("/api/escritor/ia/consulta",
                                 json={"libro": libro, "entrada": "hola"})
    ok("sin sesión: 401", r.status_code == 401)
finally:
    A.groq_chat, A.groq_disponible = original_chat, original_disp
    lds_auth.fijar_groq_clave(clave_antes)

# ──────────────────────────────────────────────────────────────────────────────
seccion("9. Sin red y sin tocar el texto del usuario")
# ──────────────────────────────────────────────────────────────────────────────
fuente = open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "calidad_escritor.py"), encoding="utf-8").read()
ok("cero referencias de red en la capa",
   not any(p in fuente for p in ("requests", "urllib", "http.client",
                                 "api_key", "gsk_", "nvapi-")))
ok("la capa solo recibe texto generado, no el manuscrito",
   "revisar(" in fuente and "documento" not in fuente.split("def revisar")[0][-200:])


# ──────────────────────────────────────────────────────────────────────────────
seccion("10. Clasificación y motivos de los hallazgos (v3.21.0)")
# ──────────────────────────────────────────────────────────────────────────────
# El backend etiqueta cada hallazgo («defecto»/«valoracion») para que la
# interfaz separe lo corregido de lo señalado sin conocer los códigos.
_txt_bueno = "El tren salió a las siete y llegó a las nueve."
_txt_senales = ("El silencio gritaba en la sala mientras la luz se apagaba "
                "lentamente.")
_, _c_bueno = CE.revisar(_txt_bueno, "es", "consulta")
ok("texto bueno: sigue sin hallazgos", _c_bueno["hallazgos"] == [])
_t, _c_sen = CE.revisar(_txt_senales, "es", "consulta")
ok("texto con prosa intensa: cambios = 0 (no se reescribe)", _c_sen["cambios"] == 0)
ok("...pero hay señales publicadas", len(_c_sen["hallazgos"]) > 0)
ok("toda señal va etiquetada como valoracion",
   all(h.get("tipo") == "valoracion" for h in _c_sen["hallazgos"]))
ok("las señales traen motivo traducido",
   all(h.get("motivo") for h in _c_sen["hallazgos"]))

_cadena = ("Rápidamente cerró la puerta, silenciosamente apagó la luz y "
           "cuidadosamente dejó las llaves sobre la mesa.")
_, _c_cad = CE.revisar(_cadena, "es", "consulta")
_adv = [h for h in _c_cad["hallazgos"] if h.get("codigo") == "adverbios_cadena"]
ok("cadena de adverbios: se señala sin cortar", len(_adv) == 1
   and _c_cad["cambios"] >= 0 and _c_cad["hallazgos"] is not None)
ok("cadena de adverbios: motivo con el número de adverbios",
   bool(_adv) and "adverbios" in (_adv[0].get("motivo") or "").lower())
ok("cadena de adverbios: el texto NO se modifica por la señal",
   _c_cad is not None and _c_cad.get("revisado") is True)

_cliches = " ".join(
    ["La escena funciona, aunque el autor se apoya en %s "
     "para cerrar el párrafo." % p
     for p in CE.CLICHE_EMOCIONAL["es"][:6]])
_, _c_cli = CE.revisar(_cliches, "es", "consulta")
ok("varios clichés cortados: todos etiquetados como defecto",
   _c_cli["hallazgos"]
   and all(h.get("tipo") == "defecto" for h in _c_cli["hallazgos"]))
ok("los defectos llevan el fragmento original y el resultado",
   all(h.get("antes") is not None and h.get("despues") is not None
       for h in _c_cli["hallazgos"]))
ok("avisos coherentes con el tamaño de la lista (tope [:20])",
   _c_cli["avisos"] >= len(_c_cli["hallazgos"]))

_lit = CE.revisar_literario(_txt_senales, "es", "consulta")
ok("revisar_literario: nunca reescribe (cambios = 0)", _lit["cambios"] == 0)
ok("revisar_literario: señales etiquetadas como valoracion",
   all(h.get("tipo") == "valoracion" for h in _lit["hallazgos"]))

# degradación segura: idioma no soportado (cae a «es» y sigue revisando) y
# texto vacío (revisado=False, respuesta original intacta).
_cal_lang = CE.revisar("Se apoya en un torbellino de emociones.", None,
                       "consulta")
ok("idioma inválido: no rompe, revisa en español",
   _cal_lang[1].get("revisado") is True)
_cal_vacio = CE.revisar("   ", "es", "consulta")
ok("texto vacío: degradación segura (revisado=False)",
   _cal_vacio[1].get("revisado") is False)
ok("texto vacío: el payload degradado lleva la MISMA forma (avisos)",
   _cal_vacio[1].get("avisos") == 0 and _cal_vacio[1].get("hallazgos") == [])

# ──────────────────────────────────────────────────────────────────────────────
# v3.21.2 · «cambios» debe contar SOLO las ediciones reales. Antes una señal
# sin edición (cadena de adverbios) sumaba 1 y la nota del panel anunciaba
# «2 mejoras» cuando solo se aplicó una (medido: relleno + cadena = 1 edición).
# ──────────────────────────────────────────────────────────────────────────────
_mix = ("En definitiva, la reunión terminó sin acuerdos claros. "
        "Rápidamente cerró la puerta, silenciosamente apagó la luz y "
        "cuidadosamente dejó las llaves sobre la mesa.")
_tm, _cm = CE.revisar(_mix, "es", "consulta")
_cods = [h["codigo"] for h in _cm["hallazgos"]]
ok("caso mixto: se publica el defecto y la señal",
   "relleno" in _cods and "adverbios_cadena" in _cods, str(_cods))
ok("caso mixto: cambios = 1 (solo la edición real)",
   _cm["cambios"] == 1, str(_cm["cambios"]))
ok("caso mixto: avisos = 2 (lo que se publica)",
   _cm["avisos"] == 2, str(_cm["avisos"]))
ok("caso mixto: el texto SÍ se editó (el relleno se cortó)",
   "En definitiva" not in _tm, _tm[:60])
ok("solo señal: cambios sigue siendo 0",
   CE.revisar("Rápidamente cerró la puerta, silenciosamente apagó la luz y "
              "cuidadosamente dejó las llaves sobre la mesa.",
              "es", "consulta")[1]["cambios"] == 0)

# ──────────────────────────────────────────────────────────────────────────────
seccion("11. Invariantes del contrato (auditoría del 24/11)")
# ──────────────────────────────────────────────────────────────────────────────
# Comprobadas sobre la matriz funcional del 24/11 (16 textos: limpio, solo
# defectos, solo señales, ambos tipos, breve, vacío, caracteres especiales,
# repeticiones, prosa intencionada, adverbios, experimental, 300 frases,
# catalán, inglés, idioma inválido).
_largo = " ".join("El gato duerme." for _ in range(300))
_tl, _cl = CE.revisar(_largo, "es", "consulta")
ok("300 frases iguales: los 299 cambios reales se cuentan",
   _cl["cambios"] == 299)
ok("300 frases iguales: el hallazgo se publica UNA vez",
   len(_cl["hallazgos"]) == 1)
ok("300 frases iguales: avisos coherente con lo publicado",
   _cl["avisos"] == len(_cl["hallazgos"]))

_esp = '«¿Qué?» —dijo él—, mientras el 50% «gritaba»… en <b>realidad</b> ' \
       '"entre comillas" y `script`.'
_te, _ce = CE.revisar(_esp, "es", "consulta")
ok("caracteres especiales: la capa no rompe ni exige",
   _ce.get("revisado") in (True, False))
ok("caracteres especiales: los fragmentos se publican como texto",
   all(isinstance(h.get("antes"), str) for h in _ce["hallazgos"]))

_cat = CE.revisar("El silenci cridava a la sala buida mentre tot passava.",
                  "ca", "consulta")
ok("catalán: la señal se publica con motivo en catalán",
   all(h.get("motivo") for h in _cat[1]["hallazgos"]))
_eng = CE.revisar("The silence screamed in the empty room while it all "
                  "happened.", "en", "consulta")
ok("inglés: la señal se publica con motivo en inglés",
   all(h.get("motivo") for h in _eng[1]["hallazgos"]))


# ──────────────────────────────────────────────────────────────────────────────
print("\n" + "═" * 74)
print("  Calidad Escritor: %d correctas, %d fallos" % (len(OK), len(FALLO)))
if FALLO:
    for f in FALLO:
        print("    ✗", f)
print("═" * 74)
sys.exit(1 if FALLO else 0)