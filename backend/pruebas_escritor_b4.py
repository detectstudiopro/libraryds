#!/usr/bin/env python3
"""Escritor — Asistente e IA (bloque 4, acciones 091–120).

Comprueba, con datos aislados:
  · Análisis LOCAL: números reales que cuadran con los datos del libro;
  · Continuidad LOCAL: cada hallazgo corresponde a un problema real creado
    en la prueba, y sin problemas devuelve lista vacía (nada inventado);
  · Punto ÚNICO de IA: `/api/escritor/ia/<funcion>` valida función, libro,
    entrada y modo privado ANTES de tocar ningún motor;
  · Modo privado total: bloqueado en backend (403) aunque se llame directo;
  · Sin motor configurado: respuesta honesta 503, nunca simulada;
  · Aislamiento entre cuentas y regresión.

Uso: /usr/local/bin/python3 backend/pruebas_escritor_b4.py
"""
import os
import shutil
import sys
import tempfile

DIR_TMP = tempfile.mkdtemp(prefix="lds_esc_b4_")
os.environ["LDS_DATOS"] = DIR_TMP
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import app as app_mod            # noqa: E402
import auth as lds_auth          # noqa: E402
import escritor as lds_esc       # noqa: E402

OK, FALLOS = [], []
PW = "Autenticacion1!"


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
lds_auth.crear_usuario("ana", PW, "free", email="ana@example.com")
lds_auth.crear_usuario("luis", PW, "free", email="luis@example.com")


def cliente(usuario):
    c = app_mod.app.test_client()
    r = c.post("/api/auth/login", json={"usuario": usuario, "contrasena": PW})
    assert r.status_code == 200, r.data
    return c


C_ANA, C_LUIS = cliente("ana"), cliente("luis")
LB = C_ANA.post("/api/escritor/libros",
                json={"titulo": "Novela de ana"}).get_json()["libro"]["id"]


def poblar():
    """Libro con contenido real: 2 capítulos (uno vacío), personajes,
    acontecimientos (dos en la misma posición y uno sin posición) y una nota
    apuntando a un capítulo que luego se borrará."""
    p1 = C_ANA.post("/api/escritor/libros/%s/partes" % LB,
                    json={"titulo": "Parte I"}).get_json()["parte"]["id"]
    c1 = C_ANA.post("/api/escritor/libros/%s/capitulos" % LB,
                    json={"titulo": "Capítulo 1", "parte": p1}
                    ).get_json()["capitulo"]["id"]
    # el texto se fija en la edición (crear_capitulo deja el contenido vacío)
    C_ANA.post("/api/escritor/libros/%s/capitulos/%s" % (LB, c1),
               json={"contenido": "Era una tarde de lluvia en Madrid. Ana "
                                  "esperaba la carta que nunca llegó."})
    C_ANA.post("/api/escritor/libros/%s/capitulos" % LB,
               json={"titulo": "Capítulo 2", "parte": p1})   # vacío a propósito
    C_ANA.post("/api/escritor/libros/%s/elementos" % LB,
               json={"tipo": "personaje", "nombre": "Ana",
                     "descripcion": "Protagonista"})
    C_ANA.post("/api/escritor/libros/%s/elementos" % LB,
               json={"tipo": "personaje", "nombre": "Luis",
                     "descripcion": "Antagonista"})
    # La unicidad del CRUD impide crear «Ana» dos veces por API: el duplicado
    # se introduce a mano en el fichero, como si viniera de datos antiguos.
    import json as _json
    ruta = os.path.join(DIR_TMP, "escritor_elementos.json")
    datos = _json.load(open(ruta, encoding="utf-8"))
    datos["elementos"].append(dict(datos["elementos"][0],
                                   id="el_duplicado",
                                   descripcion="Duplicado antiguo"))
    _json.dump(datos, open(ruta, "w", encoding="utf-8"), ensure_ascii=False)
    C_ANA.post("/api/escritor/libros/%s/elementos" % LB,
               json={"tipo": "evento", "nombre": "La carta", "cuando": "aquella noche"})
    C_ANA.post("/api/escritor/libros/%s/elementos" % LB,
               json={"tipo": "evento", "nombre": "El viaje", "t": 2})
    C_ANA.post("/api/escritor/libros/%s/elementos" % LB,
               json={"tipo": "evento", "nombre": "La espera", "t": 2})
    # nota apuntando a un capítulo que luego se borrará (para el hallazgo)
    C_ANA.post("/api/escritor/libros/%s/notas" % LB,
               json={"texto": "revisar el ritmo", "capitulo": c1})
    return c1


def pruebas_analisis():
    seccion("1. Análisis local (091–097)")
    id_cap1 = poblar()
    r = C_ANA.get("/api/escritor/libros/%s/analisis" % LB)
    comprobar("1.1 · la ruta responde 200", r.status_code == 200,
              r.get_data(as_text=True)[:80])
    a = r.get_json()["analisis"]
    comprobar("1.2 · hay 2 capítulos", a["capitulos"] == 2, str(a["capitulos"]))
    comprobar("1.3 · 1 capítulo vacío detectado",
              a["capitulos_vacios"] == ["Capítulo 2"], str(a["capitulos_vacios"]))
    # la suma de palabras debe cuadrar con el texto real enviado
    texto = ("Era una tarde de lluvia en Madrid. Ana esperaba la carta "
             "que nunca llegó.")
    comprobar("1.4 · las palabras cuadran con el texto enviado",
              a["palabras"] == len(texto.split()),
              "%s vs %d" % (a["palabras"], len(texto.split())))
    comprobar("1.5 · caracteres correctos", a["caracteres"] == len(texto),
              str(a["caracteres"]))
    comprobar("1.6 · el capítulo más largo es el 1",
              a["capitulo_mas_largo"] == "Capítulo 1", str(a["capitulo_mas_largo"]))
    comprobar("1.7 · 6 elementos contados (Ana, Luis, su duplicado y 3 eventos)",
              sum(a["elementos"].values()) == 6, str(a["elementos"]))
    comprobar("1.7b · el duplicado antiguo cuenta como personaje",
              a["elementos"].get("personaje") == 3, str(a["elementos"]))
    comprobar("1.8 · 1 parte, 1 nota", a["partes"] == 1 and a["notas"] == 1)
    comprobar("1.9 · 3 acontecimientos (uno sin posición)",
              a["eventos"] == 3, str(a["eventos"]))
    comprobar("1.10 · media por capítulo calculada",
              a["media_palabras"] == round(len(texto.split()) / 2, 1),
              str(a["media_palabras"]))
    # un libro sin capítulos no debe dar error de división
    LB2 = C_ANA.post("/api/escritor/libros",
                     json={"titulo": "Libro vacío"}).get_json()["libro"]["id"]
    a2 = C_ANA.get("/api/escritor/libros/%s/analisis" % LB2).get_json()["analisis"]
    comprobar("1.11 · libro sin capítulos no provoca error",
              a2["capitulos"] == 0 and a2["media_palabras"] == 0)
    # libro ajeno → 404
    r = C_LUIS.get("/api/escritor/libros/%s/analisis" % LB)
    comprobar("1.12 · análisis de libro ajeno → 404", r.status_code == 404)
    return id_cap1


def pruebas_continuidad(id_cap1):
    seccion("2. Continuidad local (098–104)")
    r = C_ANA.get("/api/escritor/libros/%s/continuidad" % LB)
    comprobar("2.1 · la ruta responde 200", r.status_code == 200)
    c = r.get_json()["continuidad"]
    codigos = {h["codigo"] for h in c["hallazgos"]}
    comprobar("2.2 · detecta el capítulo vacío",
              "capitulo_vacio" in codigos, str(codigos))
    comprobar("2.3 · detecta posiciones repetidas (t=2 dos veces)",
              "posicion_repetida" in codigos, str(codigos))
    comprobar("2.4 · detecta acontecimiento sin posición",
              "sin_posicion" in codigos, str(codigos))
    comprobar("2.5 · detecta nombre repetido de personaje",
              "nombre_repetido" in codigos, str(codigos))
    comprobar("2.6 · el total cuadra con los hallazgos",
              c["total"] == len(c["hallazgos"]),
              "%s vs %s" % (c["total"], len(c["hallazgos"])))
    for h in c["hallazgos"]:
        if not (h.get("codigo") and h.get("mensaje") and h.get("donde")):
            comprobar("2.7 · todos los hallazgos llevan mensaje y dónde",
                      False, str(h))
            break
    else:
        comprobar("2.7 · todos los hallazgos llevan mensaje y dónde", True)

    # nota rota: borrar el capítulo al que apunta la nota
    C_ANA.delete("/api/escritor/libros/%s/capitulos/%s" % (LB, id_cap1))
    c2 = C_ANA.get("/api/escritor/libros/%s/continuidad" % LB).get_json()["continuidad"]
    comprobar("2.8 · nota rota detectada tras borrar su capítulo",
              any(h["codigo"] == "nota_rota" for h in c2["hallazgos"]),
              str([h["codigo"] for h in c2["hallazgos"]]))

    # libro limpio → sin hallazgos (lista vacía, no un mensaje inventado)
    LB3 = C_ANA.post("/api/escritor/libros",
                     json={"titulo": "Libro limpio"}).get_json()["libro"]["id"]
    cap3 = C_ANA.post("/api/escritor/libros/%s/capitulos" % LB3,
                      json={"titulo": "Único"}).get_json()["capitulo"]["id"]
    C_ANA.post("/api/escritor/libros/%s/capitulos/%s" % (LB3, cap3),
               json={"contenido": "Texto completo aquí."})
    c3 = C_ANA.get("/api/escritor/libros/%s/continuidad" % LB3).get_json()["continuidad"]
    comprobar("2.9 · libro limpio → 0 hallazgos",
              c3["total"] == 0 and c3["hallazgos"] == [], str(c3))
    r = C_LUIS.get("/api/escritor/libros/%s/continuidad" % LB)
    comprobar("2.10 · continuidad de libro ajeno → 404", r.status_code == 404)


def pruebas_ia_punto_unico():
    seccion("3. Punto único de IA (105–112)")
    # función desconocida
    r = C_ANA.post("/api/escritor/ia/funcion_rara",
                   json={"libro": LB, "entrada": "hola"})
    comprobar("3.1 · función desconocida → 404", r.status_code == 404,
              r.get_data(as_text=True)[:80])
    # entrada vacía
    r = C_ANA.post("/api/escritor/ia/consulta", json={"libro": LB, "entrada": ""})
    comprobar("3.2 · entrada vacía → 400", r.status_code == 400)
    # entrada demasiado larga
    r = C_ANA.post("/api/escritor/ia/consulta",
                   json={"libro": LB, "entrada": "x" * 4001})
    comprobar("3.3 · entrada de 4001 caracteres → 400", r.status_code == 400)
    # libro inexistente/ajeno → 404 uniforme
    r = C_ANA.post("/api/escritor/ia/consulta",
                   json={"libro": "lb_no_existe", "entrada": "hola"})
    comprobar("3.4 · libro inexistente → 404", r.status_code == 404)
    r = C_LUIS.post("/api/escritor/ia/consulta",
                    json={"libro": LB, "entrada": "hola"})
    comprobar("3.5 · libro de otra cuenta → 404 (mismo código)",
              r.status_code == 404)
    # sin sesión → 401
    sin = app_mod.app.test_client()
    r = sin.post("/api/escritor/ia/consulta",
                 json={"libro": LB, "entrada": "hola"})
    comprobar("3.6 · sin sesión → 401", r.status_code == 401)

    # el contexto SOLO incluye libros del usuario
    ctx = lds_esc.contexto_libro("ana", LB, 100000)
    ctx_luis = lds_esc.contexto_libro("luis", LB, 100000)
    comprobar("3.7 · contexto de libro propio contiene sus elementos",
              "Ana" in ctx or "Parte I" in ctx, ctx[:60])
    comprobar("3.8 · contexto de libro ajeno está vacío", ctx_luis == "")
    otro = C_LUIS.post("/api/escritor/libros",
                       json={"titulo": "Libro de luis"}).get_json()["libro"]["id"]
    C_LUIS.post("/api/escritor/libros/%s/elementos" % otro,
                json={"tipo": "personaje", "nombre": "SECRETO_DE_LUIS"})
    ctx2 = lds_esc.contexto_libro("luis", otro, 100000)
    comprobar("3.9 · el contexto no mezcla libros",
              "SECRETO_DE_LUIS" in ctx2 and "SECRETO_DE_LUIS" not in ctx)
    # el contexto respeta el límite
    ctx3 = lds_esc.contexto_libro("ana", LB, 50)
    comprobar("3.10 · el contexto respeta el límite", len(ctx3) <= 50,
              str(len(ctx3)))

    # preparar_ia devuelve mensajes bien formados
    ok, motivo, msgs = lds_esc.preparar_ia("ana", LB, "consulta", "¿Quién es Ana?")
    comprobar("3.11 · preparar_ia acepta una consulta válida",
              ok and motivo is None and len(msgs) == 2, str(motivo))
    comprobar("3.12 · el mensaje de sistema lleva el contexto del libro",
              "CONTEXTO DEL LIBRO" in msgs[0]["content"], msgs[0]["content"][:50])
    ok, motivo, _ = lds_esc.preparar_ia("ana", LB, "no_existe", "hola")
    comprobar("3.13 · preparar_ia rechaza función desconocida",
              not ok and motivo == "funcion")
    ok, motivo, _ = lds_esc.preparar_ia("luis", LB, "consulta", "hola")
    comprobar("3.14 · preparar_ia rechaza libro ajeno",
              not ok and motivo == "libro")


def pruebas_modo_privado():
    seccion("4. Modo privado total (113–116)")
    r = C_ANA.post("/api/escritor/privado", json={"activo": True})
    comprobar("4.1 · activar modo privado → 200", r.status_code == 200
              and r.get_json()["privado"] is True)
    r = C_ANA.post("/api/escritor/ia/consulta",
                   json={"libro": LB, "entrada": "¿Quién es Ana?"})
    comprobar("4.2 · con modo privado la IA responde 403", r.status_code == 403,
              r.get_data(as_text=True)[:90])
    comprobar("4.3 · y avisa de que está bloqueado",
              r.get_json().get("bloqueado") is True, str(r.get_json()))
    # TODAS las funciones, no solo una
    for fn in lds_esc.FUNCIONES_IA:
        r = C_ANA.post("/api/escritor/ia/%s" % fn,
                       json={"libro": LB, "entrada": "prueba"})
        if r.status_code != 403:
            comprobar("4.4 · la función %s también está bloqueada" % fn,
                      False, str(r.status_code))
            break
    else:
        comprobar("4.4 · TODAS las funciones IA están bloqueadas", True)
    # comprobar que el bloqueo ocurre ANTES de preparar nada
    ok, motivo, _ = lds_esc.preparar_ia("ana", LB, "consulta", "hola")
    comprobar("4.5 · preparar_ia también rechaza con modo privado",
              not ok and motivo == "privado")
    # el análisis y la continuidad LOCALES siguen funcionando (no son IA)
    r = C_ANA.get("/api/escritor/libros/%s/analisis" % LB)
    comprobar("4.6 · el análisis local sigue funcionando en privado",
              r.status_code == 200)
    r = C_ANA.get("/api/escritor/libros/%s/continuidad" % LB)
    comprobar("4.7 · la continuidad local sigue funcionando en privado",
              r.status_code == 200)
    # el resto de Escritor sigue operativo
    r = C_ANA.get("/api/escritor/libros/%s/manuscrito" % LB)
    comprobar("4.8 · el manuscrito sigue accesible en privado",
              r.status_code == 200)
    # desactivar
    r = C_ANA.post("/api/escritor/privado", json={"activo": False})
    comprobar("4.9 · desactivar modo privado → 200",
              r.status_code == 200 and r.get_json()["privado"] is False)
    # el mensaje exacto del modo privado debe estar en el HTML de reserva
    ruta_html = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                             "..", "frontend", "index.html")
    html = open(ruta_html, encoding="utf-8").read()
    comprobar("4.10 · mensaje EXACTO del modo privado en el HTML",
              "Esta opción desactiva todos los motores IA para que los datos "
              "no salgan de este entorno" in html)


def pruebas_sin_motor():
    seccion("5. Sin motor configurado: respuesta honesta (117–118)")
    clave_antes = lds_auth.groq_clave()
    lds_auth.fijar_groq_clave("")          # sin clave a propósito
    try:
        r = C_ANA.post("/api/escritor/ia/consulta",
                       json={"libro": LB, "entrada": "¿Quién es Ana?"})
        comprobar("5.1 · sin motor → 503", r.status_code == 503,
                  r.get_data(as_text=True)[:80])
        datos = r.get_json()
        comprobar("5.2 · lo dice con claridad (sin_motor)",
                  datos.get("sin_motor") is True, str(datos))
        comprobar("5.3 · no inventa ninguna respuesta",
                  "respuesta" not in datos, str(datos))
        comprobar("5.4 · el mensaje explica qué hacer",
                  "clave" in datos.get("error", "").lower()
                  or "configura" in datos.get("error", "").lower(),
                  datos.get("error", ""))
    finally:
        lds_auth.fijar_groq_clave(clave_antes)


def pruebas_regresion():
    seccion("6. Regresión (119–120)")
    r = C_ANA.get("/api/escritor/estado")
    comprobar("6.1 · estado de Escritor", r.status_code == 200)
    r = C_ANA.get("/api/escritor/libros/%s/universo" % LB)
    comprobar("6.2 · universo del libro", r.status_code == 200)
    r = C_ANA.get("/api/escritor/libros/%s/manuscrito" % LB)
    comprobar("6.3 · manuscrito", r.status_code == 200)
    r = C_ANA.post("/analyze", json={"texto": "texto de prueba"})
    comprobar("6.4 · análisis de LibraryDS sigue funcionando",
              r.status_code == 200)
    r = C_ANA.get("/api/auth/metodos")
    comprobar("6.5 · Mi cuenta sigue dando los métodos", r.status_code == 200)
    r = C_ANA.get("/api/auth/oauth/estado")
    comprobar("6.6 · OAuth sigue igual", r.status_code == 200)
    r = C_ANA.get("/")
    comprobar("6.7 · la portada responde", r.status_code == 200)
    r = C_ANA.get("/api/escritor/libros/%s/buscar?q=Ana" % LB).get_json()
    comprobar("6.8 · la búsqueda sigue funcionando",
              r["resultado"]["total"] >= 0)


def main():
    try:
        id_cap1 = pruebas_analisis()
        pruebas_continuidad(id_cap1)
        pruebas_ia_punto_unico()
        pruebas_modo_privado()
        pruebas_sin_motor()
        pruebas_regresion()
    finally:
        seccion("Resultado")
        print(f"  Pasadas: {len(OK)}   Fallidas: {len(FALLOS)}")
        for nombre, detalle in FALLOS:
            print(f"    ✗ {nombre} — {detalle}")
        shutil.rmtree(DIR_TMP, ignore_errors=True)
    return 1 if FALLOS else 0


if __name__ == "__main__":
    sys.exit(main())
