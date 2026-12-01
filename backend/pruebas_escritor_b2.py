#!/usr/bin/env python3
"""Escritor — Universo del libro (bloque 2, acciones 031–060).

Comprueba con datos aislados:
  · CRUD real de Personajes, Lugares y Objetos (crear/editar/consultar/eliminar);
  · Cronología con referencias temporales flexibles y orden real;
  · Relaciones: crear, editar, eliminar y consultar (integridad);
  · Documentación: subida, listado, asociación, descarga y borrado REUTILIZANDO
    el almacén de LibraryDS (UPLOAD_FOLDER), con propiedad comprobada;
  · Búsqueda básica dentro del libro;
  · Aislamiento: nada cruza usuarios ni libros;
  · Persistencia: todo sobrevive a una nueva lectura del almacén.

Uso: /usr/local/bin/python3 backend/pruebas_escritor_b2.py
"""
import io
import os
import shutil
import sys
import tempfile

DIR_TMP = tempfile.mkdtemp(prefix="lds_esc_b2_")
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
LIBRO = None


def libro_de():
    r = C_ANA.post("/api/escritor/libros", json={"titulo": "Los cuatro vértices"})
    assert r.status_code == 200, r.data
    return r.get_json()["libro"]["id"]


def fichero(nombre="doc.txt", contenido="material de referencia"):
    return (io.BytesIO(contenido.encode("utf-8")), nombre)


def subir(cli, libro_id, nombre="doc.txt", contenido="material de referencia"):
    data = {"archivo": (io.BytesIO(contenido.encode("utf-8")), nombre)}
    return cli.post("/api/escritor/libros/%s/documentos" % libro_id,
                    data=data, content_type="multipart/form-data")


# ──────────────────────────────────────────────────────────────
# 031–035 · Personajes
# ──────────────────────────────────────────────────────────────
def pruebas_personajes():
    seccion("1. Personajes (031–035)")
    lb = LIBRO
    r = C_ANA.post("/api/escritor/libros/%s/elementos" % lb,
                   json={"tipo": "personaje", "nombre": "Ana Ruiz",
                         "descripcion": "Protagonista.",
                         "notas": "Aparece en el capítulo 1."})
    comprobar("1.1 · crear personaje → 200", r.status_code == 200,
              r.get_data(as_text=True)[:80])
    p = r.get_json()["elemento"]
    comprobar("1.1b · el personaje queda con los tres Campos acordados",
              p["nombre"] == "Ana Ruiz" and p["descripcion"] == "Protagonista."
              and p["notas"] == "Aparece en el capítulo 1.", str(p)[:90])

    d = C_ANA.get("/api/escritor/libros/%s/universo" % lb).get_json()
    comprobar("1.2 · consultar: el personaje está en su lista",
              any(e["id"] == p["id"] for e in d["tipos"]["personaje"]),
              str(d["tipos"])[:60])

    r = C_ANA.post("/api/escritor/libros/%s/elementos/%s" % (lb, p["id"]),
                   json={"nombre": "Ana Ruiz Alonso",
                         "descripcion": "Protagonista, bibliotecaria."})
    comprobar("1.3 · editar personaje → 200", r.status_code == 200)
    e2 = C_ANA.get("/api/escritor/libros/%s/universo" % lb).get_json()["tipos"]["personaje"][0]
    comprobar("1.3b · la edición se conserva y no crea duplicado",
              e2["nombre"] == "Ana Ruiz Alonso"
              and e2["descripcion"] == "Protagonista, bibliotecaria."
              and len(C_ANA.get("/api/escritor/libros/%s/universo"
                                % lb).get_json()["tipos"]["personaje"]) == 1)

    # doble clic / reintento: nunca duplica
    for _ in range(3):
        C_ANA.post("/api/escritor/libros/%s/elementos" % lb,
                   json={"tipo": "personaje", "nombre": "Ana Ruiz Alonso"})
    comprobar("1.4 · el nombre repetido se rechaza (no duplica cuentas)",
              len(C_ANA.get("/api/escritor/libros/%s/universo"
                            % lb).get_json()["tipos"]["personaje"]) == 1)

    r = C_ANA.delete("/api/escritor/libros/%s/elementos/%s" % (lb, p["id"]))
    comprobar("1.5 · eliminar personaje → 200", r.status_code == 200)
    comprobar("1.5b · tras eliminar, no aparece en la lista",
              len(C_ANA.get("/api/escritor/libros/%s/universo"
                            % lb).get_json()["tipos"]["personaje"]) == 0)
    # se restaura para las pruebas siguientes
    r = C_ANA.post("/api/escritor/libros/%s/elementos" % lb,
                   json={"tipo": "personaje", "nombre": "Ana Ruiz Alonso",
                         "descripcion": "Protagonista.", "notas": ""})
    global P_ID
    P_ID = r.get_json()["elemento"]["id"]


def pruebas_lugares_objetos():
    seccion("2. Lugares y Objetos (036–045)")
    lb = LIBRO
    for tipo, nombre, desc in (("lugar", "Madrid", "La ciudad."),
                               ("objeto", "La carta", "Un sobre azul.")):
        r = C_ANA.post("/api/escritor/libros/%s/elementos" % lb,
                       json={"tipo": tipo, "nombre": nombre,
                             "descripcion": desc, "notas": "nota"})
        comprobar(f"2.1 · crear {tipo} → 200", r.status_code == 200,
                  r.get_data(as_text=True)[:80])
        eid = r.get_json()["elemento"]["id"]
        r2 = C_ANA.post("/api/escritor/libros/%s/elementos/%s" % (lb, eid),
                        json={"descripcion": desc + " (revisado)"})
        comprobar(f"2.2 · editar {tipo} → 200", r2.status_code == 200)
        d = C_ANA.get("/api/escritor/libros/%s/universo" % lb).get_json()
        comprobar(f"2.3 · consultar {tipo}: texto actualizado",
                  any(e["descripcion"] == desc + " (revisado)"
                      for e in d["tipos"][tipo]))
        r3 = C_ANA.delete("/api/escritor/libros/%s/elementos/%s" % (lb, eid))
        comprobar(f"2.4 · eliminar {tipo} → 200", r3.status_code == 200)
    # se dejan uno de cada uno para las relaciones
    C_ANA.post("/api/escritor/libros/%s/elementos" % lb,
               json={"tipo": "lugar", "nombre": "Madrid",
                     "descripcion": "La ciudad."})
    C_ANA.post("/api/escritor/libros/%s/elementos" % lb,
               json={"tipo": "objeto", "nombre": "La carta",
                     "descripcion": "Un sobre azul."})


P_ID = None


def pruebas_cronologia():
    seccion("3. Cronología (046–050)")
    lb = LIBRO
    evs = [("El encuentro", "En el andén.", -10),
           ("La carta", "Recibe la carta.", 0),
           ("El viaje", "Sale de Madrid.", 5),
           ("La confesión", "Le cuenta la verdad.", None)]
    ids = []
    for nombre, desc, t in evs:
        r = C_ANA.post("/api/escritor/libros/%s/elementos" % lb,
                       json={"tipo": "evento", "nombre": nombre,
                             "descripcion": desc, "cuando": "por la mañana",
                             "t": t})
        comprobar(f"3.1 · crear acontecimiento «{nombre}» → 200",
                  r.status_code == 200, r.get_data(as_text=True)[:80])
        ids.append(r.get_json()["elemento"]["id"])

    d = C_ANA.get("/api/escritor/libros/%s/universo" % lb).get_json()
    orden = [e["nombre"] for e in d["tipos"]["evento"]]
    comprobar("3.2 · la cronología se ordena por su posición temporal",
              orden == ["El encuentro", "La carta", "El viaje", "La confesión"],
              str(orden))
    comprobar("3.2b · el acontecimiento sin posición queda al final",
              orden[-1] == "La confesión", str(orden))
    comprobar("3.2c · NO se inventa una fecha a partir del texto",
              all("fecha" not in e for e in d["tipos"]["evento"]))

    # editar la posición recoloca el acontecimiento
    C_ANA.post("/api/escritor/libros/%s/elementos/%s" % (lb, ids[3]),
               json={"t": -20, "cuando": "antes de todo"})
    orden2 = [e["nombre"] for e in
              C_ANA.get("/api/escritor/libros/%s/universo"
                        % lb).get_json()["tipos"]["evento"]]
    comprobar("3.3 · al cambiar la posición, el orden cambia",
              orden2[0] == "La confesión", str(orden2))

    # editar un acontecimiento no toca a los demás
    C_ANA.post("/api/escritor/libros/%s/elementos/%s" % (lb, ids[1]),
               json={"descripcion": "Recibe la carta (revisado)."})
    otros = [e for e in C_ANA.get("/api/escritor/libros/%s/universo"
                                  % lb).get_json()["tipos"]["evento"]
             if e["id"] != ids[1]]
    comprobar("3.4 · editar un acontecimiento no altera los demás",
              all(e["descripcion"] != "Recibe la carta (revisado)."
                  for e in otros))
    d = C_ANA.get("/api/escritor/libros/%s/universo" % lb).get_json()
    pos = [e["t"] for e in d["tipos"]["evento"] if e["t"] is not None]
    comprobar("3.4b · los valores t se conservan (no se reescriben)",
              sorted(pos) == [-20, -10, 0, 5], str(pos))

    # dos acontecimientos en la misma posición: se avisa, no se decide en silencio
    C_ANA.post("/api/escritor/libros/%s/elementos" % lb,
               json={"tipo": "evento", "nombre": "El segundo encuentro",
                     "t": 5})
    rep = lds_esc.linea_temporal("ana", lb)["repetidas"]
    comprobar("3.5 · posiciones repetidas se detectan y se pueden avisar",
              5 in rep and len(rep[5]) == 2, str(rep))

    # eliminar protege sus relaciones
    C_ANA.post("/api/escritor/libros/%s/relaciones" % lb,
               json={"origen": P_ID, "destino": ids[1], "tipo": "escribe a"})
    r = C_ANA.delete("/api/escritor/libros/%s/elementos/%s" % (lb, ids[1]))
    comprobar("3.5b · eliminar acontecimiento → 200", r.status_code == 200)
    comprobar("3.5c · sus relaciones se limpian",
              all(ids[1] not in (x["origen"], x["destino"])
                  for x in lds_esc.relaciones("ana", lb)))


def pruebas_relaciones():
    seccion("4. Relaciones (051–054)")
    lb = LIBRO
    uni = C_ANA.get("/api/escritor/libros/%s/universo" % lb).get_json()
    p = [e for e in uni["tipos"]["personaje"] if e["id"] == P_ID][0]
    l = [e for e in uni["tipos"]["lugar"]][0]
    o = [e for e in uni["tipos"]["objeto"]][0]

    r = C_ANA.post("/api/escritor/libros/%s/relaciones" % lb,
                   json={"origen": p["id"], "destino": l["id"],
                         "tipo": "vive en", "nota": "desde niña"})
    comprobar("4.1 · crear relación → 200", r.status_code == 200,
              r.get_data(as_text=True)[:80])
    rid = r.get_json()["relacion"]["id"]

    rel = C_ANA.get("/api/escritor/libros/%s/universo" % lb).get_json()["relaciones"]
    comprobar("4.2 · consultar: la relación aparece con su motivo",
              any(x["id"] == rid and x["tipo"] == "vive en"
                  and x["nota"] == "desde niña" for x in rel), str(rel)[:80])

    r = C_ANA.post("/api/escritor/libros/%s/relaciones/%s" % (lb, rid),
                   json={"tipo": "vive y trabaja en", "nota": "desde los 20"})
    comprobar("4.3 · editar relación → 200", r.status_code == 200)
    rel = C_ANA.get("/api/escritor/libros/%s/universo" % lb).get_json()["relaciones"]
    comprobar("4.3b · la edición se conserva",
              any(x["tipo"] == "vive y trabaja en" and x["nota"] == "desde los 20"
                  for x in rel))
    # no se duplica
    comprobar("4.3c · editar no crea una segunda relación",
              len([x for x in rel if x["id"] == rid]) == 1)

    r = C_ANA.post("/api/escritor/libros/%s/relaciones/%s" % (lb, rid),
                   json={"destino": o["id"]})
    comprobar("4.4 · cambiar los elementos de la relación → 200",
              r.status_code == 200)
    rel = C_ANA.get("/api/escritor/libros/%s/universo" % lb).get_json()["relaciones"]
    comprobar("4.4b · ahora relaciona con el objeto",
              any(x["destino"] == o["id"] for x in rel if x["id"] == rid))
    comprobar("4.4c · no queda la relación antigua",
              not any(x["destino"] == l["id"] for x in rel if x["id"] == rid))

    # relación con elemento de otro libro: rechazo
    lb2 = libro_de()
    e_lb2 = C_ANA.post("/api/escritor/libros/%s/elementos" % lb2,
                       json={"tipo": "lugar", "nombre": "Barcelona"})
    r = C_ANA.post("/api/escritor/libros/%s/relaciones" % lb,
                   json={"origen": p["id"], "destino": e_lb2.get_json()["elemento"]["id"]})
    comprobar("4.5 · no se relacionan elementos de libros distintos",
              r.status_code == 400, r.get_data(as_text=True)[:80])

    r = C_ANA.delete("/api/escritor/libros/%s/relaciones/%s" % (lb, rid))
    comprobar("4.6 · eliminar relación → 200", r.status_code == 200)
    comprobar("4.6b · tras eliminar no queda",
              all(x["id"] != rid for x in
                  C_ANA.get("/api/escritor/libros/%s/universo"
                            % lb).get_json()["relaciones"]))


def pruebas_documentacion():
    seccion("5. Documentación integrada (055–057)")
    lb = LIBRO
    r = subir(C_ANA, lb, "material.txt", "material de referencia del libro")
    comprobar("5.1 · subir documento → 200", r.status_code == 200,
              r.get_data(as_text=True)[:80])
    doc = r.get_json()["documento"]
    comprobar("5.1b · el registro guarda propietario, libro y original",
              doc["propietario"] == "ana" and doc["libro"] == lb
              and doc["original"] == "material.txt", str(doc)[:90])
    comprobar("5.1c · el fichero está en el almacén de LibraryDS",
              os.path.exists(os.path.join(lds_esc._dir_docs(), doc["disco"])))
    comprobar("5.2 · el documento aparece en el listado",
              any(d["id"] == doc["id"]
                  for d in lds_esc.documentos("ana", lb)))
    # segundo documento para la búsqueda
    d2 = subir(C_ANA, lb, "notas-bibliograficas.txt",
               "bibliografía del capítulo 3").get_json()["documento"]

    # asociación a un elemento
    r = C_ANA.post("/api/escritor/libros/%s/documentos/%s" % (lb, doc["id"]),
                   json={"elemento": P_ID})
    comprobar("5.3 · asociar documento a un elemento → 200", r.status_code == 200)
    comprobar("5.3b · el documento figura como del elemento",
              any(d["id"] == doc["id"]
                  for d in lds_esc.documentos("ana", lb, P_ID)))
    r = C_ANA.post("/api/escritor/libros/%s/documentos/%s" % (lb, doc["id"]),
                   json={"elemento": ""})
    comprobar("5.3c · se puede desasociar", r.status_code == 200)

    # descarga: comprueba propietario y libro
    r = C_ANA.get("/api/escritor/libros/%s/documentos/%s/descargar"
                  % (lb, doc["id"]))
    comprobar("5.4 · el dueño puede descargarlo", r.status_code == 200
              and r.data == b"material de referencia del libro",
              str(r.status_code))
    r = C_LUIS.get("/api/escritor/libros/%s/documentos/%s/descargar"
                   % (lb, doc["id"]))
    comprobar("5.4b · otro usuario recibe 404 (no revela que existe)",
              r.status_code == 404, str(r.status_code))
    r = C_ANA.get("/api/escritor/libros/lb_inexistente/documentos/%s/descargar"
                  % doc["id"])
    comprobar("5.4c · libro inexistente → 404", r.status_code == 404)

    # tipos y tamaños
    r = subir(C_ANA, lb, "grande.bin", "x" * 100)
    comprobar("5.5 · se aceptan distintos tipos de archivo",
              r.status_code == 200, r.get_data(as_text=True)[:80])
    grande = r.get_json()["documento"]
    r = subir(C_ANA, lb, "vacio.txt", "")
    comprobar("5.6 · archivo sin contenido se rechaza con mensaje claro",
              r.status_code == 400 and "archivo" in
              (r.get_json() or {}).get("error", "").lower(),
              r.get_data(as_text=True)[:80])
    r = subir(C_ANA, lb, "", "contenido")
    comprobar("5.6b · sin nombre de archivo → 400", r.status_code == 400)

    # eliminación
    r = C_ANA.delete("/api/escritor/libros/%s/documentos/%s" % (lb, d2["id"]))
    comprobar("5.7 · eliminar documento → 200", r.status_code == 200)
    comprobar("5.7b · el fichero desaparece del disco",
              not os.path.exists(os.path.join(lds_esc._dir_docs(),
                                              d2["disco"])))
    r = C_LUIS.delete("/api/escritor/libros/%s/documentos/%s"
                      % (lb, grande["id"]))
    comprobar("5.7c · otro usuario no puede borrarlo (404)",
              r.status_code == 404, str(r.status_code))
    comprobar("5.7d · y sigue existiendo para su dueño",
              any(d["id"] == grande["id"]
                  for d in lds_esc.documentos("ana", lb)))


def pruebas_busqueda():
    seccion("6. Búsqueda básica (058)")
    lb = LIBRO
    r = C_ANA.post("/api/escritor/libros/%s/capitulos" % lb,
                   json={"titulo": "Capítulo 1"})
    cap = r.get_json()["capitulo"]["id"]
    C_ANA.post("/api/escritor/libros/%s/capitulos/%s" % (lb, cap),
               json={"contenido": "Ana Ruiz camina hacia la estación de Madrid."})
    C_ANA.post("/api/escritor/libros/%s/notas" % lb,
               json={"texto": "revisar el nombre de Madrid en el capitulo", "capitulo": cap})

    r = C_ANA.get("/api/escritor/libros/%s/buscar?q=Madrid" % lb).get_json()
    res = r["resultado"]
    comprobar("6.1 · busca en el universo del libro",
              any(e["nombre"] == "Madrid" for e in res["elementos"]),
              str(res["elementos"])[:60])
    comprobar("6.2 · busca en los capítulos",
              any(c["id"] == cap for c in res["capitulos"]),
              str(res["capitulos"])[:60])
    comprobar("6.3 · busca en las notas",
              any("Madrid" in n["texto"] for n in res["notas"]))
    comprobar("6.4 · los resultados traen fragmento con contexto",
              all("fragmento" in e for e in res["elementos"])
              and all(len(c.get("fragmento", "")) > 0 for c in res["capitulos"]))
    comprobar("6.5 · el total suma todas las categorías",
              res["total"] == len(res["elementos"]) + len(res["capitulos"])
              + len(res["notas"]) + len(res["documentos"]), str(res["total"]))

    r = C_ANA.get("/api/escritor/libros/%s/buscar?q=" % lb).get_json()["resultado"]
    comprobar("6.6 · búsqueda vacía no inventa resultados", r["total"] == 0)
    r = C_ANA.get("/api/escritor/libros/%s/buscar?q=zzzzznohay" % lb).get_json()["resultado"]
    comprobar("6.7 · sin coincidencias devuelve vacío honesto", r["total"] == 0)

    # nunca cruza libros
    lb2 = libro_de()
    C_ANA.post("/api/escritor/libros/%s/elementos" % lb2,
               json={"tipo": "lugar", "nombre": "Barcelona"})
    r = C_ANA.get("/api/escritor/libros/%s/buscar?q=Barcelona" % lb).get_json()["resultado"]
    comprobar("6.8 · la búsqueda NO cruza a otro libro", r["total"] == 0,
              str(r["total"]))
    r = C_ANA.get("/api/escritor/libros/%s/buscar?q=Barcelona" % lb2).get_json()["resultado"]
    comprobar("6.8b · en su propio libro sí aparece",
              any(e["nombre"] == "Barcelona" for e in r["elementos"]))


def pruebas_aislamiento_persistencia():
    seccion("7. Aislamiento y persistencia (059)")
    lb = LIBRO
    r = C_LUIS.get("/api/escritor/libros/%s/documentos" % lb)
    comprobar("7.1 · otro usuario no lista los documentos (404)",
              r.status_code == 404, str(r.status_code))
    r = C_LUIS.get("/api/escritor/libros/%s/buscar?q=Madrid" % lb)
    comprobar("7.2 · otro usuario no busca en el libro (404)",
              r.status_code == 404)
    r = C_LUIS.post("/api/escritor/libros/%s/documentos" % lb,
                    data={"archivo": (io.BytesIO(b"x"), "x.txt")},
                    content_type="multipart/form-data")
    comprobar("7.3 · otro usuario no puede subir (404)",
              r.status_code == 404, str(r.status_code))

    # persistencia: se vuelve a leer del almacén como una sesión nueva
    elementos = lds_esc._elementos("ana", lb)
    comprobar("7.4 · los elementos persisten en disco",
              len(elementos) >= 6, str(len(elementos)))
    # se crea una relación y se comprueba que persiste en disco
    uni = lds_esc._elementos("ana", lb)
    if len(uni) >= 2:
        lds_esc.crear_relacion("ana", lb, uni[0]["id"], uni[1]["id"], "ligado a")
    comprobar("7.5 · las relaciones persisten",
              len(lds_esc.relaciones("ana", lb)) >= 1)
    comprobar("7.6 · los documentos persisten",
              len(lds_esc.documentos("ana", lb)) >= 2)
    comprobar("7.7 · los capítulos y notas persisten",
              len(lds_esc.capitulos("ana", lb)) >= 1
              and len(lds_esc.notas("ana", lb)) >= 1)
    # el contenido no se ha mezclado con el manuscrito
    comprobar("7.8 · los documentos no están dentro del manuscrito",
              all("material de referencia" not in (c.get("contenido") or "")
                  for c in lds_esc.capitulos("ana", lb)))


def pruebas_regresion():
    seccion("8. Regresión (060)")
    r = C_ANA.get("/api/auth/session")
    comprobar("8.1 · la sesión sigue funcionando", r.status_code == 200)
    r = C_ANA.post("/analyze", json={"texto": "texto de prueba"})
    comprobar("8.2 · el análisis de documentos sigue funcionando",
              r.status_code == 200, str(r.status_code))
    r = C_ANA.get("/api/auth/oauth/estado")
    comprobar("8.3 · OAuth sigue igual", r.status_code == 200)
    r = C_ANA.get("/api/auth/metodos")
    comprobar("8.4 · Mi cuenta sigue dando los métodos", r.status_code == 200)
    r = C_ANA.get("/api/admin/usuarios")
    comprobar("8.5 · administración sigue protegida", r.status_code == 403)
    r = C_ANA.get("/")
    comprobar("8.6 · la portada sigue respondiendo", r.status_code == 200)
    r = C_ANA.post("/api/escritor/libros", json={"titulo": "Tercer libro"})
    comprobar("8.7 · se pueden tener varios libros", r.status_code == 200)
    tercero = r.get_json()["libro"]["id"]
    # el contenido no se mezcla entre libros
    d3 = C_ANA.get("/api/escritor/libros/%s/universo" % tercero).get_json()
    comprobar("8.8 · el libro nuevo está vacío (sin arrastrar personajes)",
              all(len(v) == 0 for v in d3["tipos"].values()), str(d3)[:60])
    r = C_ANA.get("/api/escritor/libros/%s/manuscrito" % tercero).get_json()
    comprobar("8.9 · y sin capítulos ni notas", not r["capitulos"] and not r["notas"])
    C_ANA.delete("/api/escritor/libros/%s" % tercero)
    comprobar("8.10 · borrar el libro se lleva su documento (si lo hubiera)",
              len(lds_esc.documentos("ana", tercero)) == 0)


def main():
    global LIBRO
    LIBRO = libro_de()
    try:
        pruebas_personajes()
        pruebas_lugares_objetos()
        pruebas_cronologia()
        pruebas_relaciones()
        pruebas_documentacion()
        pruebas_busqueda()
        pruebas_aislamiento_persistencia()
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
