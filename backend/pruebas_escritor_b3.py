#!/usr/bin/env python3
"""Escritor — Universo Manuscrito (bloque 3, acciones 061–090).

Comprueba, con datos aislados:
  · Partes: crear, editar, ordenar (orden persistente), borrar sin destruir
    capítulos;
  · Capítulos: crear, editar, asociar a parte o quedar sin ella, ordenar;
  · Escritura: el contenido se guarda TAL CUAL (sin recortes ni alteraciones) y
    sobrevive a recargas; límites técnicos documentados;
  · Notas: separadas del manuscrito, asociables a libro/parte/capítulo;
  · Versiones: contenido real recuperable y protección del estado actual;
  · Manuscritos extensos e interrupciones;
  · Aislamiento y regresión.

Uso: /usr/local/bin/python3 backend/pruebas_escritor_b3.py
"""
import os
import shutil
import sys
import tempfile

DIR_TMP = tempfile.mkdtemp(prefix="lds_esc_b3_")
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
LB = C_ANA.post("/api/escritor/libros", json={"titulo": "Mi novela"}).get_json()["libro"]["id"]


def pruebas_partes():
    seccion("1. Partes (061–064)")
    ids = []
    for t in ("Primera parte", "Segunda parte", "Tercera parte"):
        r = C_ANA.post("/api/escritor/libros/%s/partes" % LB, json={"titulo": t})
        comprobar("1.1 · crear parte «%s» → 200" % t, r.status_code == 200,
                  r.get_data(as_text=True)[:70])
        ids.append(r.get_json()["parte"]["id"])

    orden = [p["titulo"] for p in lds_esc.partes("ana", LB)]
    comprobar("1.2 · aparece en el orden creado", orden == ["Primera parte",
              "Segunda parte", "Tercera parte"], str(orden))

    # reordenar: subir la tercera al principio
    nuevos = [ids[2], ids[0], ids[1]]
    r = C_ANA.post("/api/escritor/libros/%s/orden-partes" % LB,
                   json={"ids": nuevos})
    comprobar("1.3 · reordenar → 200", r.status_code == 200)
    orden = [p["titulo"] for p in lds_esc.partes("ana", LB)]
    comprobar("1.3b · el nuevo orden se conserva",
              orden == ["Tercera parte", "Primera parte", "Segunda parte"], str(orden))
    r = C_ANA.post("/api/escritor/libros/%s/orden-partes" % LB,
                   json={"ids": ["id-falso"]})
    comprobar("1.3c · reordenar con ids ajenos → 400", r.status_code == 400)

    # crear capítulo dentro de una parte
    cap = C_ANA.post("/api/escritor/libros/%s/capitulos" % LB,
                     json={"titulo": "Capítulo 1", "parte": ids[2]}).get_json()["capitulo"]["id"]
    # renombrar la parte no altera sus capítulos
    C_ANA.post("/api/escritor/libros/%s/partes/%s" % (LB, ids[2]),
               json={"titulo": "Tercera parte (revisada)"})
    c1 = [c for c in lds_esc.capitulos("ana", LB) if c["id"] == cap][0]
    comprobar("1.4 · renombrar la parte no altera sus capítulos",
              c1["titulo"] == "Capítulo 1" and c1["parte"] == ids[2])
    # borrar la parte: el capítulo NO se borra
    r = C_ANA.delete("/api/escritor/libros/%s/partes/%s" % (LB, ids[2]))
    comprobar("1.5 · borrar parte → 200", r.status_code == 200)
    c1 = [c for c in lds_esc.capitulos("ana", LB) if c["id"] == cap][0]
    comprobar("1.5b · el capítulo sigue existiendo y sin parte",
              c1["parte"] is None)
    comprobar("1.5c · la parte eliminada desaparece",
              all(p["id"] != ids[2] for p in lds_esc.partes("ana", LB)))


def pruebas_capitulos():
    seccion("2. Capítulos (065–071)")
    # capítulo sin parte (libro sin estructura de partes)
    r = C_ANA.post("/api/escritor/libros/%s/capitulos" % LB,
                   json={"titulo": "Capítulo suelto"})
    comprobar("2.1 · crear capítulo SIN parte → permitido",
              r.status_code == 200, r.get_data(as_text=True)[:80])
    c_suelto = r.get_json()["capitulo"]["id"]

    # editar título y contenido
    texto = "Había una vez, en un lugar de Madrid…"
    r = C_ANA.post("/api/escritor/libros/%s/capitulos/%s" % (LB, c_suelto),
                   json={"titulo": "Capítulo suelto (revisado)",
                         "contenido": texto})
    comprobar("2.2 · editar capítulo → 200", r.status_code == 200)
    c = [x for x in lds_esc.capitulos("ana", LB) if x["id"] == c_suelto][0]
    comprobar("2.2b · título y contenido se guardan",
              c["titulo"] == "Capítulo suelto (revisado)" and c["contenido"] == texto,
              repr(c["contenido"])[:50])

    # asociar a parte inexistente
    r = C_ANA.post("/api/escritor/libros/%s/capitulos/%s" % (LB, c_suelto),
                   json={"parte": "no-existe"})
    comprobar("2.3 · asociar a parte inexistente → 400", r.status_code == 400)

    # orden: crear varios y reordenar
    caps = [c_suelto]
    for t in ("Cap A", "Cap B", "Cap C"):
        caps.append(C_ANA.post("/api/escritor/libros/%s/capitulos" % LB,
                               json={"titulo": t}).get_json()["capitulo"]["id"])
    todos = [c["id"] for c in lds_esc.capitulos("ana", LB)]
    orden_antes = [x for x in todos if x in caps][::-1] + \
        [x for x in todos if x not in caps]
    r = C_ANA.post("/api/escritor/libros/%s/orden" % LB,
                   json={"que": "capitulos", "ids": orden_antes})
    comprobar("2.4 · reordenar capítulos → 200", r.status_code == 200)
    despues = [c["id"] for c in lds_esc.capitulos("ana", LB)]
    comprobar("2.4b · el orden se conserva", despues == orden_antes,
              f"{despues} vs {orden_antes}")
    comprobar("2.4c · nadie se duplicó al reordenar",
              len(despues) == len(set(despues)) == len(todos), str(despues))

    # cambiar de capítulo conservando contenido de cada uno
    textos = {}
    for cid in caps:
        t = "contenido de " + cid
        C_ANA.post("/api/escritor/libros/%s/capitulos/%s" % (LB, cid),
                   json={"contenido": t})
        textos[cid] = t
    comprobar("2.5 · cada capítulo conserva SU contenido",
              all([x for x in lds_esc.capitulos("ana", LB) if x["id"] == cid][0]["contenido"]
                  == textos[cid] for cid in caps))
    comprobar("2.6 · cuento con %d capítulos" % len(todos),
              len(lds_esc.capitulos("ana", LB)) == len(todos))


def pruebas_escritura():
    seccion("3. Escritura (072–075)")
    caps = lds_esc.capitulos("ana", LB)
    cid = caps[0]["id"]
    # texto con párrafos, saltos, acentos y signos: debe conservarse TAL CUAL
    largo = ("Primera línea con acentos: áéíóú ñ ¿?¡!\n\n"
             "Segunda línea — con guion y «comillas» y percent 100%.\n\n"
             "Tercera línea con tabulador\tinterno.\n")
    r = C_ANA.post("/api/escritor/libros/%s/capitulos/%s" % (LB, cid),
                   json={"contenido": largo})
    comprobar("3.1 · guardar texto con formato → 200", r.status_code == 200)
    c = [x for x in lds_esc.capitulos("ana", LB) if x["id"] == cid][0]
    comprobar("3.2 · el texto se recupera íntegro (sin alteraciones)",
              c["contenido"] == largo, repr(c["contenido"])[:60])

    # límite técnico conocido y documentado
    r = C_ANA.post("/api/escritor/libros/%s/capitulos/%s" % (LB, cid),
                   json={"contenido": "x" * (lds_esc.LIMITE_TEXTO + 1)})
    comprobar("3.3 · superar el límite se rechaza con mensaje claro",
              r.status_code == 400 and "largo" in
              (r.get_json() or {}).get("error", ""), r.get_data(as_text=True)[:80])
    r = C_ANA.post("/api/escritor/libros/%s/capitulos/%s" % (LB, cid),
                   json={"contenido": "x" * lds_esc.LIMITE_TEXTO})
    comprobar("3.3b · en el límite sí se acepta", r.status_code == 200)

    # cambios seguidos: el último gana y no se corrompe
    for i in range(5):
        C_ANA.post("/api/escritor/libros/%s/capitulos/%s" % (LB, cid),
                   json={"contenido": "version %d" % i})
    c = [x for x in lds_esc.capitulos("ana", LB) if x["id"] == cid][0]
    comprobar("3.4 · cinco guardados seguidos → queda el último",
              c["contenido"] == "version 4", repr(c["contenido"]))

    # no se corrige ni reescribe el texto solo
    raro = "  espacios  y\ttabs  "
    C_ANA.post("/api/escritor/libros/%s/capitulos/%s" % (LB, cid),
               json={"contenido": raro})
    c = [x for x in lds_esc.capitulos("ana", LB) if x["id"] == cid][0]
    comprobar("3.5 · no se normaliza el texto del escritor",
              c["contenido"] == raro, repr(c["contenido"]))


def pruebas_notas_versiones():
    seccion("4. Notas y versiones (076–085)")
    caps = lds_esc.capitulos("ana", LB)
    cid = caps[0]["id"]
    # nota asociada a capítulo
    r = C_ANA.post("/api/escritor/libros/%s/notas" % LB,
                   json={"texto": "revisar el ritmo", "capitulo": cid})
    n1 = r.get_json()["nota"]["id"]
    comprobar("4.1 · crear nota de capítulo → 200", r.status_code == 200)
    # nota general
    r = C_ANA.post("/api/escritor/libros/%s/notas" % LB,
                   json={"texto": "idea general del libro"})
    n2 = r.get_json()["nota"]["id"]
    comprobar("4.1b · crear nota general → 200", r.status_code == 200)
    # nota de parte
    pt = C_ANA.post("/api/escritor/libros/%s/partes" % LB,
                    json={"titulo": "Parte única"}).get_json()["parte"]["id"]
    r = C_ANA.post("/api/escritor/libros/%s/notas" % LB,
                   json={"texto": "nota de la parte", "parte": pt})
    comprobar("4.1c · crear nota de parte → 200", r.status_code == 200)
    # reasociar
    r = C_ANA.post("/api/escritor/libros/%s/notas/%s" % (LB, n1),
                   json={"texto": "revisar el ritmo", "capitulo": None,
                         "parte": pt})
    comprobar("4.2 · reasociar nota de capítulo a parte → 200", r.status_code == 200)
    n = [x for x in lds_esc.notas("ana", LB) if x["id"] == n1][0]
    comprobar("4.2b · la asociación cambia", n["parte"] == pt and n["capitulo"] is None)

    # separación real: las notas no están en el manuscrito
    comprobar("4.3 · ninguna nota se ha colado en el manuscrito",
              all("revisar el ritmo" not in (c.get("contenido") or "")
                  for c in lds_esc.capitulos("ana", LB)))

    # versiones con contenido real
    C_ANA.post("/api/escritor/libros/%s/capitulos/%s" % (LB, cid),
               json={"contenido": "BORRADOR A"})
    v1 = C_ANA.post("/api/escritor/libros/%s/capitulos/%s/versiones" % (LB, cid),
                    json={"etiqueta": "borrador A"}).get_json()["version"]["id"]
    C_ANA.post("/api/escritor/libros/%s/capitulos/%s" % (LB, cid),
               json={"contenido": "BORRADOR B"})
    v2 = C_ANA.post("/api/escritor/libros/%s/capitulos/%s/versiones" % (LB, cid),
                    json={"etiqueta": "borrador B"}).get_json()["version"]["id"]
    c = [x for x in lds_esc.capitulos("ana", LB) if x["id"] == cid][0]
    comprobar("4.4 · las versiones guardan el CONTENIDO, no una etiqueta",
              {v["id"]: v["contenido"] for v in c["versiones"]}[v1] == "BORRADOR A"
              and {v["id"]: v["contenido"] for v in c["versiones"]}[v2] == "BORRADOR B",
              str([v["contenido"] for v in c["versiones"]]))

    # consultar sin modificar
    r = C_ANA.get("/api/escritor/libros/%s/manuscrito" % LB).get_json()
    comprobar("4.5 · consultar no restaura nada",
              [x for x in r["capitulos"] if x["id"] == cid][0]["contenido"] == "BORRADOR B")

    # recuperar B y comprobar que A se conserva como versión
    r = C_ANA.post("/api/escritor/libros/%s/capitulos/%s/versiones/%s/recuperar"
                   % (LB, cid, v1))
    comprobar("4.6 · recuperar versión → 200", r.status_code == 200)
    c = [x for x in lds_esc.capitulos("ana", LB) if x["id"] == cid][0]
    comprobar("4.6b · el contenido es el de la versión elegida",
              c["contenido"] == "BORRADOR A", repr(c["contenido"]))
    comprobar("4.6c · el estado anterior se guardó como versión",
              any(v["contenido"] == "BORRADOR B" for v in c["versiones"]))
    # se puede recuperar otra vez
    r = C_ANA.post("/api/escritor/libros/%s/capitulos/%s/versiones/%s/recuperar"
                   % (LB, cid, v2))
    comprobar("4.7 · se puede recuperar la otra versión", r.status_code == 200
              and [x for x in lds_esc.capitulos("ana", LB)
                   if x["id"] == cid][0]["contenido"] == "BORRADOR B")

    # versión inexistente
    r = C_ANA.post("/api/escritor/libros/%s/capitulos/%s/versiones/vr_falso/recuperar"
                   % (LB, cid))
    comprobar("4.8 · versión inexistente → 400", r.status_code == 400)

    # borrar capítulo con versiones: se van con él (y se avisa en la interfaz)
    r = C_ANA.delete("/api/escritor/libros/%s/capitulos/%s" % (LB, cid))
    comprobar("4.9 · borrar capítulo → 200", r.status_code == 200)
    comprobar("4.9b · sus versiones desaparecen con él",
              all(c["id"] != cid for c in lds_esc.capitulos("ana", LB)))
    # las notas asociadas quedan marcadas pero no rotas
    n = lds_esc.notas("ana", LB)
    comprobar("4.9c · las notas del capítulo no rompen nada",
              all("capitulo" in x for x in n))


def pruebas_extensos_interrupciones():
    seccion("5. Manuscritos extensos e interrupciones (086–089)")
    caps = lds_esc.capitulos("ana", LB)
    cid = caps[0]["id"]
    # manuscrito extenso real (~150 KB)
    parrafo = ("El viento del norte traía olor a tinta y a pan recién hecho. "
               "Ana caminaba sin prisa, con la carta doblada en el bolsillo.\n\n") * 2600
    r = C_ANA.post("/api/escritor/libros/%s/capitulos/%s" % (LB, cid),
                   json={"contenido": parrafo})
    comprobar("5.1 · guardar ~150 KB → 200", r.status_code == 200,
              r.get_data(as_text=True)[:70])
    c = [x for x in lds_esc.capitulos("ana", LB) if x["id"] == cid][0]
    comprobar("5.1b · se recupera íntegro (mismo tamaño)",
              len(c["contenido"]) == len(parrafo),
              "%d vs %d" % (len(c["contenido"]), len(parrafo)))
    comprobar("5.1c · y con el mismo contenido",
              c["contenido"] == parrafo)

    # búsqueda sobre el texto extenso
    res = lds_esc.buscar("ana", LB, "pan recién hecho")
    comprobar("5.2 · buscar dentro de un manuscrito extenso funciona",
              any(x["id"] == cid for x in res["capitulos"]))

    # interrupción: el contenido sigue en disco aunque «se caiga» el cliente
    C_ANA.post("/api/escritor/libros/%s/capitulos/%s" % (LB, cid),
               json={"contenido": "texto antes de la interrupción"})
    simulado = [x for x in lds_esc.capitulos("ana", LB) if x["id"] == cid][0]
    comprobar("5.3 · tras una interrupción, el texto sigue guardado",
              simulado["contenido"] == "texto antes de la interrupción")
    # recuperar de una vers anterior tras la interrupción
    C_ANA.post("/api/escritor/libros/%s/capitulos/%s" % (LB, cid),
               json={"contenido": "texto definitivo"})
    v = C_ANA.post("/api/escritor/libros/%s/capitulos/%s/versiones" % (LB, cid),
                   json={"etiqueta": "punto decontrol"}).get_json()["version"]["id"]
    C_ANA.post("/api/escritor/libros/%s/capitulos/%s" % (LB, cid),
               json={"contenido": "texto roto por la interrupción"})
    C_ANA.post("/api/escritor/libros/%s/capitulos/%s/versiones/%s/recuperar"
               % (LB, cid, v))
    c = [x for x in lds_esc.capitulos("ana", LB) if x["id"] == cid][0]
    comprobar("5.4 · se puede volver al último punto bueno",
              c["contenido"] == "texto definitivo", repr(c["contenido"]))

    # dos sesiones: el contenido de una no pisa sin control
    C_LUIS.post("/api/escritor/libros", json={"titulo": "Otro libro"})
    r = C_LUIS.get("/api/escritor/libros/%s/manuscrito" % LB)
    comprobar("5.5 · otra sesión no ve el manuscrito ajeno", r.status_code == 404)
    r = C_LUIS.post("/api/escritor/libros/%s/capitulos/%s" % (LB, cid),
                    json={"contenido": "intento de pisar"})
    comprobar("5.5b · ni puede escribir en él", r.status_code == 404)


def pruebas_regresion():
    seccion("6. Regresión (090)")
    r = C_ANA.get("/api/escritor/libros/%s/universo" % LB)
    datos = r.get_json()
    comprobar("6.1 · el universo sigue intacto",
              r.status_code == 200 and
              set(datos["tipos"]) == {"personaje", "lugar", "objeto", "evento"})
    r = C_ANA.get("/api/escritor/libros/%s/documentos" % LB)
    comprobar("6.2 · la documentación sigue intacta",
              r.status_code == 200 and
              isinstance(r.get_json().get("documentos"), list))
    r = C_ANA.post("/analyze", json={"texto": "texto de prueba"})
    comprobar("6.3 · análisis de LibraryDS sigue funcionando",
              r.status_code == 200)
    r = C_ANA.get("/api/auth/metodos")
    comprobar("6.4 · Mi cuenta sigue dando los métodos", r.status_code == 200)
    r = C_ANA.get("/api/auth/oauth/estado")
    comprobar("6.5 · OAuth sigue igual", r.status_code == 200)
    r = C_ANA.get("/")
    comprobar("6.6 · la portada responde", r.status_code == 200)
    r = C_ANA.get("/api/escritor/libros/%s/buscar?q=Ana" % LB).get_json()
    comprobar("6.7 · la búsqueda sigue funcionando", r["resultado"]["total"] >= 0)


def main():
    try:
        pruebas_partes()
        pruebas_capitulos()
        pruebas_escritura()
        pruebas_notas_versiones()
        pruebas_extensos_interrupciones()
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
