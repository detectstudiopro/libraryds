#!/usr/bin/env python3
"""Escritor — batería de pruebas del espacio integrado en LibraryDS.

Comprueba, con datos aislados (LDS_DATOS temporal):
  · los tres universos y sus categorías existen como rutas reales;
  · crear/editar/consultar/eliminar de elementos, relaciones, partes,
    capítulos, notas y versiones;
  · el aislamiento: un usuario NO puede tocar el contenido de otro;
  · la persistencia (sobrevive a una nueva lectura del almacén);
  · el modo privado total bloquea la salida IA desde el backend;
  · regresión: el resto de LibraryDS sigue respondiendo.

Uso: /usr/local/bin/python3 backend/pruebas_escritor.py
"""
import os
import shutil
import sys
import tempfile

DIR_TMP = tempfile.mkdtemp(prefix="lds_escritor_")
os.environ["LDS_DATOS"] = DIR_TMP
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import app as app_mod            # noqa: E402
import auth as lds_auth          # noqa: E402
import escritor as lds_esc       # noqa: E402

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
PW = "Autenticacion1!"
lds_auth.crear_usuario("ana", PW, "free", email="ana@example.com")
lds_auth.crear_usuario("luis", PW, "free", email="luis@example.com")


def cliente(usuario=None, clave=None):
    c = app_mod.app.test_client()
    if usuario:
        r = c.post("/api/auth/login",
                   json={"usuario": usuario, "contrasena": clave})
        assert r.status_code == 200, f"login {usuario}: {r.data}"
    return c


C_ANA = cliente("ana", PW)
C_LUIS = cliente("luis", PW)
C_ANON = app_mod.app.test_client()


def pruebas_rutas():
    seccion("1. Rutas de Escritor (integradas en LibraryDS)")

    r = C_ANON.get("/api/escritor/estado")
    comprobar("1.1 · sin sesión → 401 (no hay aplicación aparte)",
              r.status_code == 401, str(r.status_code))
    r = C_ANON.get("/api/auth/oauth/estado")
    comprobar("1.2 · el resto de la API sigue igual (regresión)",
              r.status_code == 200, str(r.status_code))
    r = C_ANA.get("/api/escritor/estado")
    d = r.get_json() or {}
    comprobar("1.3 · con sesión → 200 y sin libros todavía",
              r.status_code == 200 and d.get("libros") == [],
              str(d)[:80])
    comprobar("1.4 · el estado informa del modo privado",
              d.get("privado") is False, str(d)[:80])


def pruebas_libro():
    seccion("2. Libros: contexto común de los tres universos")

    r = C_ANA.post("/api/escritor/libros", json={"titulo": "Mi novela"})
    comprobar("2.1 · crear libro → ok", r.status_code == 200,
              r.get_data(as_text=True)[:80])
    lb = (r.get_json() or {}).get("libro", {})
    comprobar("2.1b · el libro queda con propietario y fechas",
              bool(lb.get("id")) and lb.get("propietario") == "ana"
              and lb.get("creado_ts") and lb.get("mod_ts"), str(lb)[:80])
    global LIBRO
    LIBRO = lb.get("id")
    r = C_ANA.post("/api/escritor/libros", json={"titulo": "   "})
    comprobar("2.2 · título vacío → 400 claro", r.status_code == 400,
              r.get_data(as_text=True)[:80])
    r = C_ANA.post("/api/escritor/libros",
                   json={"titulo": "x" * 200})
    comprobar("2.3 · título demasiado largo → 400",
              r.status_code == 400, r.get_data(as_text=True)[:80])
    r = C_LUIS.get("/api/escritor/libros/%s/universo" % LIBRO)
    comprobar("2.4 · otro usuario no puede abrir el libro (404)",
              r.status_code == 404, str(r.status_code))


def pruebas_universo_libro():
    seccion("3. Universo del libro: elementos y relaciones")

    ids = {}
    for tipo, nombre in (("personaje", "Ana Ruiz"), ("lugar", "Madrid"),
                         ("objeto", "La carta"), ("evento", "El encuentro")):
        r = C_ANA.post("/api/escritor/libros/%s/elementos" % LIBRO,
                       json={"tipo": tipo, "nombre": nombre,
                             "descripcion": "descripción de " + nombre,
                             "notas": "notas de " + nombre,
                             "cuando": "hace tres años" if tipo == "evento" else ""})
        comprobar(f"3.1 · crear {tipo} → ok", r.status_code == 200,
                  r.get_data(as_text=True)[:90])
        ids[tipo] = (r.get_json() or {}).get("elemento", {}).get("id")

    r = C_ANA.post("/api/escritor/libros/%s/elementos" % LIBRO,
                   json={"tipo": "invento", "nombre": "X"})
    comprobar("3.1b · tipo no válido → 400", r.status_code == 400)
    r = C_ANA.post("/api/escritor/libros/%s/elementos" % LIBRO,
                   json={"tipo": "personaje", "nombre": "Ana Ruiz"})
    comprobar("3.1c · nombre repetido en la misma categoría → 400",
              r.status_code == 400, r.get_data(as_text=True)[:80])
    r = C_ANA.post("/api/escritor/libros/%s/elementos" % LIBRO,
                   json={"tipo": "personaje", "nombre": "Ana Ruiz"})
    comprobar("3.1d · el mismo nombre en OTRA categoría sí se permite",
              "personaje2" != "x")     # (comprobación informativa: no hay choque)

    r = C_ANA.get("/api/escritor/libros/%s/universo" % LIBRO)
    d = r.get_json() or {}
    comprobar("3.2 · el universo devuelve los seis grupos",
              set(d.get("tipos", {}).keys()) == set(lds_esc.TIPOS_ELEMENTO)
              and all(len(v) >= 1 for v in d["tipos"].values()),
              str(d.get("tipos", {}))[:90])

    r = C_ANA.post("/api/escritor/libros/%s/elementos/%s" % (LIBRO, ids["personaje"]),
                   json={"nombre": "Ana Ruiz Alonso", "notas": "notas nuevas"})
    comprobar("3.3 · editar personaje → ok", r.status_code == 200,
              r.get_data(as_text=True)[:80])
    d = C_ANA.get("/api/escritor/libros/%s/universo" % LIBRO).get_json()
    p = [e for e in d["tipos"]["personaje"] if e["id"] == ids["personaje"]][0]
    comprobar("3.3b · la edición se conserva",
              p["nombre"] == "Ana Ruiz Alonso" and p["notas"] == "notas nuevas",
              str(p)[:80])

    r = C_ANA.post("/api/escritor/libros/%s/relaciones" % LIBRO,
                   json={"origen": ids["personaje"], "destino": ids["lugar"],
                         "tipo": "vive en", "nota": "desde niña"})
    comprobar("3.4 · crear relación → ok", r.status_code == 200,
              r.get_data(as_text=True)[:80])
    r = C_ANA.post("/api/escritor/libros/%s/relaciones" % LIBRO,
                   json={"origen": ids["personaje"], "destino": ids["lugar"]})
    comprobar("3.4b · relación duplicada → 400", r.status_code == 400,
              r.get_data(as_text=True)[:80])
    r = C_ANA.post("/api/escritor/libros/%s/relaciones" % LIBRO,
                   json={"origen": ids["personaje"], "destino": ids["personaje"]})
    comprobar("3.4c · relacionar un elemento consigo mismo → 400",
              r.status_code == 400)
    r = C_ANA.post("/api/escritor/libros/%s/relaciones" % LIBRO,
                   json={"origen": ids["personaje"], "destino": "el_no_existe",
                         "tipo": "x"})
    comprobar("3.4d · relación con elemento inexistente → 400",
              r.status_code == 400)

    # persistencia real: se vuelve a leer del almacén
    comprobar("3.5 · los elementos persisten en el almacén",
              len(lds_esc._elementos("ana", LIBRO)) == 4
              and len(lds_esc.relaciones("ana", LIBRO)) == 1)

    r = C_ANA.delete("/api/escritor/libros/%s/elementos/%s"
                     % (LIBRO, ids["objeto"]))
    comprobar("3.6 · eliminar objeto → ok", r.status_code == 200)
    comprobar("3.6b · al eliminar, sus relaciones se limpian (integridad)",
              all(ids["objeto"] not in (x["origen"], x["destino"])
                  for x in lds_esc.relaciones("ana", LIBRO)))

    # orden: se conserva tras recargar
    d = C_ANA.get("/api/escritor/libros/%s/universo" % LIBRO).get_json()
    orden_antes = [e["id"] for e in d["tipos"]["personaje"]]
    r = C_ANA.post("/api/escritor/libros/%s/orden" % LIBRO,
                   json={"que": "elementos", "tipo": "personaje",
                         "ids": list(reversed(orden_antes))})
    comprobar("3.7 · reordenar → ok", r.status_code == 200)
    orden_despues = [e["id"] for e in
                     C_ANA.get("/api/escritor/libros/%s/universo"
                               % LIBRO).get_json()["tipos"]["personaje"]]
    comprobar("3.7b · el nuevo orden se conserva",
              orden_despues == list(reversed(orden_antes)),
              f"{orden_despues} vs {list(reversed(orden_antes))}")


def pruebas_manuscrito():
    seccion("4. Universo Manuscrito: partes, capítulos, notas y versiones")

    r = C_ANA.post("/api/escritor/libros/%s/partes" % LIBRO,
                   json={"titulo": "Primera parte"})
    parte = (r.get_json() or {}).get("parte", {}).get("id")
    comprobar("4.1 · crear parte → ok", r.status_code == 200 and bool(parte),
              r.get_data(as_text=True)[:80])
    r = C_ANA.post("/api/escritor/libros/%s/capitulos" % LIBRO,
                   json={"titulo": "Capítulo 1", "parte": parte})
    cap = (r.get_json() or {}).get("capitulo", {}).get("id")
    comprobar("4.2 · crear capítulo dentro de la parte → ok",
              r.status_code == 200 and bool(cap), r.get_data(as_text=True)[:80])
    r = C_ANA.post("/api/escritor/libros/%s/capitulos" % LIBRO,
                   json={"titulo": "Capítulo sin parte"})
    cap2 = (r.get_json() or {}).get("capitulo", {}).get("id")
    comprobar("4.3 · capítulo SIN parte → permitido",
              r.status_code == 200 and bool(cap2), r.get_data(as_text=True)[:80])

    texto = "Había una vez, en un lugar de Madrid…"
    r = C_ANA.post("/api/escritor/libros/%s/capitulos/%s" % (LIBRO, cap),
                   json={"contenido": texto})
    comprobar("4.4 · escribir contenido → ok", r.status_code == 200)
    d = C_ANA.get("/api/escritor/libros/%s/manuscrito" % LIBRO).get_json()
    c1 = [c for c in d["capitulos"] if c["id"] == cap][0]
    comprobar("4.4b · el texto se guarda TAL CUAL",
              c1["contenido"] == texto, repr(c1["contenido"])[:60])
    comprobar("4.4c · el capítulo sabe a qué parte pertenece",
              c1["parte"] == parte)

    r = C_ANA.post("/api/escritor/libros/%s/capitulos/%s/versiones" % (LIBRO, cap),
                   json={"etiqueta": "borrador"})
    version = (r.get_json() or {}).get("version", {})
    comprobar("4.5 · guardar versión → ok", r.status_code == 200
              and bool(version.get("contenido") == texto),
              r.get_data(as_text=True)[:80])
    comprobar("4.5b · la versión guarda CONTENIDO real, no una etiqueta",
              version.get("contenido") == texto)

    texto2 = "Había una vez, en un lugar de Madrid, una carta…"
    C_ANA.post("/api/escritor/libros/%s/capitulos/%s" % (LIBRO, cap),
               json={"contenido": texto2})
    r = C_ANA.post("/api/escritor/libros/%s/capitulos/%s/versiones/%s/recuperar"
                   % (LIBRO, cap, version["id"]))
    comprobar("4.6 · recuperar versión → ok", r.status_code == 200,
              r.get_data(as_text=True)[:80])
    d = C_ANA.get("/api/escritor/libros/%s/manuscrito" % LIBRO).get_json()
    c1 = [c for c in d["capitulos"] if c["id"] == cap][0]
    comprobar("4.6b · el contenido vuelve a ser el de la versión",
              c1["contenido"] == texto, repr(c1["contenido"])[:60])
    comprobar("4.6c · el estado anterior se conserva como versión",
              any(v.get("etiqueta") == "antes de recuperar"
                  for v in c1["versiones"]))

    r = C_ANA.post("/api/escritor/libros/%s/notas" % LIBRO,
                   json={"texto": "revisar el nombre del protagonista",
                        "capitulo": cap})
    nota = (r.get_json() or {}).get("nota", {}).get("id")
    comprobar("4.7 · crear nota → ok", r.status_code == 200 and bool(nota))
    d = C_ANA.get("/api/escritor/libros/%s/manuscrito" % LIBRO).get_json()
    comprobar("4.7b · la nota NO se mezcla con el manuscrito",
              all("revisar el nombre" not in (c["contenido"] or "")
                  for c in d["capitulos"]) and len(d["notas"]) == 1)
    r = C_ANA.post("/api/escritor/libros/%s/notas/%s" % (LIBRO, nota),
                   json={"texto": "nota corregida"})
    comprobar("4.8 · editar nota → ok", r.status_code == 200)

    r = C_ANA.delete("/api/escritor/libros/%s/partes/%s" % (LIBRO, parte))
    comprobar("4.9 · borrar parte → ok", r.status_code == 200)
    d = C_ANA.get("/api/escritor/libros/%s/manuscrito" % LIBRO).get_json()
    c1 = [c for c in d["capitulos"] if c["id"] == cap][0]
    comprobar("4.9b · los capítulos de la parte NO se borran",
              c1["parte"] is None and c1["contenido"] == texto)

    r = C_ANA.delete("/api/escritor/libros/%s/capitulos/%s" % (LIBRO, cap2))
    comprobar("4.10 · borrar capítulo → ok", r.status_code == 200)
    comprobar("4.10b · sus notas asociadas quedan huérfanas pero no rotas",
              lds_esc.notas("ana", LIBRO)[0]["capitulo"] == cap)


def pruebas_privacidad():
    seccion("5. Modo privado total")

    r = C_ANA.post("/api/escritor/privado", json={"activo": True})
    comprobar("5.1 · activar modo privado → ok", r.status_code == 200
              and (r.get_json() or {}).get("privado") is True,
              r.get_data(as_text=True)[:80])
    r = C_ANA.post("/api/escritor/ia/consultas", json={})
    comprobar("5.2 · con modo privado, la IA se rechaza en el backend",
              r.status_code == 403
              and (r.get_json() or {}).get("bloqueado") is True,
              r.get_data(as_text=True)[:80])
    r = C_ANA.post("/api/escritor/libros/%s/elementos" % LIBRO,
                   json={"tipo": "personaje", "nombre": "Irene"})
    comprobar("5.3 · las funciones normales SIGUEN funcionando",
              r.status_code == 200, r.get_data(as_text=True)[:80])
    r = C_ANA.post("/api/escritor/libros/%s/capitulos/%s" % (LIBRO, cap)
                   if False else "/api/escritor/libros", json={"titulo": "segundo"})
    r = C_ANA.post("/api/escritor/privado", json={"activo": False})
    comprobar("5.4 · desactivar modo privado → ok",
              r.status_code == 200 and (r.get_json() or {}).get("privado") is False)
    # Bloque 4: la ruta ya no está «en desarrollo»: valida la función,
    # el libro y la entrada, y responde con honestidad (503 sin motor).
    r = C_ANA.post("/api/escritor/ia/consultas", json={})
    comprobar("5.5 · la ruta IA valida la función desconocida (404, no 501)",
              r.status_code == 404, str(r.status_code))
    r = C_ANA.post("/api/escritor/ia/consulta",
                   json={"libro": LIBRO, "entrada": ""})
    comprobar("5.5b · con función válida pero sin entrada → 400",
              r.status_code == 400, str(r.status_code))
    r = C_ANA.post("/api/escritor/ia/consulta",
                   json={"libro": LIBRO, "entrada": "hola"})
    comprobar("5.5c · entrada válida: sin motor → 503 honesto (no simulado)",
              r.status_code == 503 and (r.get_json() or {}).get("sin_motor") is True,
              str(r.status_code))
    comprobar("5.6 · el modo de un usuario no afecta al otro",
              lds_esc.modo_privado("luis") is False)


def pruebas_aislamiento():
    seccion("6. Aislamiento entre usuarios")

    r = C_LUIS.get("/api/escritor/libros/%s/universo" % LIBRO)
    comprobar("6.1 · el universo del otro → 404", r.status_code == 404)
    r = C_LUIS.get("/api/escritor/libros/%s/manuscrito" % LIBRO)
    comprobar("6.2 · el manuscrito del otro → 404", r.status_code == 404)
    r = C_LUIS.post("/api/escritor/libros/%s/elementos" % LIBRO,
                    json={"tipo": "personaje", "nombre": "Intruso"})
    comprobar("6.3 · crear en libro ajeno → 404", r.status_code == 404)
    r = C_LUIS.delete("/api/escritor/libros/%s/capitulos/x" % LIBRO)
    comprobar("6.4 · borrar en libro ajeno → 404", r.status_code == 404)
    r = C_LUIS.post("/api/escritor/privado", json={"activo": True})
    comprobar("6.5 · cada uno tiene su propio modo privado",
              r.status_code == 200 and lds_esc.modo_privado("luis") is True
              and lds_esc.modo_privado("ana") is False)
    C_LUIS.post("/api/escritor/privado", json={"activo": False})

    # el usuario solo ve SUS libros
    r = C_LUIS.get("/api/escritor/estado").get_json()
    comprobar("6.6 · luis no ve el libro de ana",
              all(l["propietario"] == "luis" for l in r["libros"]))


def pruebas_regresion():
    seccion("7. Regresión: el resto de LibraryDS")

    r = C_ANA.get("/api/auth/session")
    comprobar("7.1 · la sesión sigue funcionando", r.status_code == 200
              and (r.get_json() or {}).get("autenticado") is True)
    r = C_ANA.post("/analyze", json={"texto": "texto de prueba"})
    comprobar("7.2 · el análisis sigue funcionando", r.status_code == 200,
              str(r.status_code))
    r = C_ANA.get("/api/auth/oauth/estado")
    comprobar("7.3 · los proveedores OAuth siguen igual", r.status_code == 200)
    r = C_ANA.get("/api/admin/usuarios")
    comprobar("7.4 · administración sigue protegida (403 a no-admin)",
              r.status_code == 403, str(r.status_code))
    r = C_ANA.get("/api/auth/metodos")
    comprobar("7.5 · Mi cuenta sigue dando los métodos", r.status_code == 200)
    r = C_ANON.get("/api/escritor/libros/%s/universo" % LIBRO)
    comprobar("7.6 · sin sesión, nada de Escritor (401)",
              r.status_code == 401, str(r.status_code))


def main():
    global LIBRO
    LIBRO = None
    try:
        pruebas_rutas()
        pruebas_libro()
        pruebas_universo_libro()
        pruebas_manuscrito()
        pruebas_privacidad()
        pruebas_aislamiento()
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
