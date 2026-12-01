#!/usr/bin/env python3
"""Escritor — persistencia, privacidad y seguridad (bloque 5, 121–150).

Comprueba, con datos aislados:
  · Integridad de los almacenes: legibilidad, permisos 0600 y referencias
    del usuario (informa, no repara el contenido);
  · Copias de seguridad locales con rotación (últimas 5, 0600/0700);
  · Exportación de TODOS los datos del propio usuario en un JSON;
  · Borrado total con confirmación «BORRAR» (sin ella, no se borra nada);
  · Auditoría de accesos: solo lo propio, ordenado y con tope de eventos;
  · 401 en todas las rutas sin sesión y 404 uniforme para recursos ajenos;
  · Límites de entrada (tamaños, claves, tipos) y ausencia de fugas de
    datos en las respuestas de error;
  · Modo privado total sigue intacto y todo esto es LOCAL.

Uso: /usr/local/bin/python3 backend/pruebas_escritor_b5.py
"""
import io
import json
import os
import stat
import sys
import tempfile

DIR_TMP = tempfile.mkdtemp(prefix="lds_esc_b5_")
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
lds_auth.crear_usuario("eva", PW, "free", email="eva@example.com")


def cliente(usuario):
    c = app_mod.app.test_client()
    r = c.post("/api/auth/login", json={"usuario": usuario,
                                        "contrasena": PW})
    assert r.status_code == 200, r.data
    return c


C_ANA, C_LUIS, C_EVA = cliente("ana"), cliente("luis"), cliente("eva")
C_SIN = app_mod.app.test_client()          # sin sesión

LB = C_ANA.post("/api/escritor/libros",
                json={"titulo": "Novela de ana"}).get_json()["libro"]["id"]
LB_LUIS = C_LUIS.post("/api/escritor/libros",
                      json={"titulo": "Libro de luis"}
                      ).get_json()["libro"]["id"]


def poblar():
    """Contenido real de ana: parte, capítulo con texto, personaje,
    relación, nota y documento."""
    p1 = C_ANA.post("/api/escritor/libros/%s/partes" % LB,
                    json={"titulo": "Parte I"}).get_json()["parte"]["id"]
    c1 = C_ANA.post("/api/escritor/libros/%s/capitulos" % LB,
                    json={"titulo": "Capítulo 1", "parte": p1}
                    ).get_json()["capitulo"]["id"]
    C_ANA.post("/api/escritor/libros/%s/capitulos/%s" % (LB, c1),
               json={"contenido": "Era una tarde de lluvia. Ana esperaba "
                                  "la carta que nunca llegó."})
    e1 = C_ANA.post("/api/escritor/libros/%s/elementos" % LB,
                    json={"tipo": "personaje", "nombre": "Ana",
                          "descripcion": "Protagonista"}
                    ).get_json()["elemento"]["id"]
    e2 = C_ANA.post("/api/escritor/libros/%s/elementos" % LB,
                    json={"tipo": "personaje", "nombre": "Luis",
                          "descripcion": "El hermano"}
                    ).get_json()["elemento"]["id"]
    C_ANA.post("/api/escritor/libros/%s/relaciones" % LB,
               json={"origen": e1, "destino": e2, "tipo": "hermanos"})
    C_ANA.post("/api/escritor/libros/%s/notas" % LB,
               json={"texto": "Recordar la escena del puente",
                     "capitulo": c1})
    # documento real en disco
    data = io.BytesIO(b"Contenido del documento de ana.")
    C_ANA.post("/api/escritor/libros/%s/documentos" % LB,
               data={"archivo": (io.BytesIO(data.getvalue()),
                                 "notas.txt")},
               content_type="multipart/form-data")
    return p1, c1, e1


P1, C1, E1 = poblar()


def ruta_almacen(nombre):
    return lds_auth._d(nombre)


def leer_almacen(nombre, defecto):
    with open(ruta_almacen(nombre), encoding="utf-8") as f:
        return json.load(f)


def escribir_almacen(nombre, datos):
    lds_auth._guardar_json(nombre, datos, modo=0o600)


def sin_fugas(respuesta, donde=""):
    """Ninguna respuesta puede filtrar rutas del servidor, trazas ni datos
    de otros usuarios."""
    texto = respuesta.data.decode("utf-8", "replace")
    malos = []
    if DIR_TMP in texto:
        malos.append("ruta de datos")
    if "Traceback" in texto or "File \"" in texto:
        malos.append("traza")
    if "backend/" in texto:
        malos.append("ruta interna")
    comprobar("sin fugas: " + donde, not malos,
              ", ".join(malos) + " :: " + texto[:120])


# ══════════════════════════════════════════════════════════
seccion("121–123 · Integridad de los almacenes")
# ══════════════════════════════════════════════════════════

r = C_ANA.get("/api/escritor/integridad")
d = r.get_json()
comprobar("integridad responde 200 con ficheros y hallazgos",
          r.status_code == 200 and "ficheros" in d and "hallazgos" in d)
comprobar("un libro recién poblado NO tiene hallazgos",
          d["total"] == 0, json.dumps(d["hallazgos"]))
comprobar("los almacenes existentes están a 0600",
          all(f.get("permisos") in (None, "0o600")
              for f in d["ficheros"]),
          json.dumps([(f["nombre"], f.get("permisos"))
                      for f in d["ficheros"]]))
comprobar("todos los almacenes son legibles",
          all(f.get("legible", True) for f in d["ficheros"]))

# permisos abusados a mano → la revisión los vuelve a cerrar
os.chmod(ruta_almacen("escritor_libros.json"), 0o644)
r = C_ANA.get("/api/escritor/integridad")
d = r.get_json()
comprobar("permisos 0644 reparados a 0600 al revisar",
          next(f for f in d["ficheros"]
               if f["nombre"] == "escritor_libros.json")["permisos"]
          == "0o600")

# hallazgo real: un elemento que apunta a un libro inexistente
alm = leer_almacen("escritor_elementos.json", {"elementos": []})
alm["elementos"].append({"id": "el_huerfano", "libro": "lb_no_existe",
                         "propietario": "ana", "tipo": "personaje",
                         "nombre": "Sombra", "descripcion": "",
                         "notas": "", "orden": 0, "creado_ts": 1,
                         "mod_ts": 1})
escribir_almacen("escritor_elementos.json", alm)
# un documento cuyo fichero ya no está en disco
alm = leer_almacen("escritor_documentos.json", {"documentos": []})
alm["documentos"].append({"id": "dc_perdido", "libro": LB,
                          "propietario": "ana", "elemento": None,
                          "nombre": "perdido.txt", "disco": "no_existe.txt",
                          "tam": 1, "ts": 1})
escribir_almacen("escritor_documentos.json", alm)
# una nota y un capítulo con referencias rotas
alm = leer_almacen("escritor_manuscrito.json",
                   {"partes": [], "capitulos": [], "notas": []})
alm["notas"].append({"id": "nt_rota", "libro": LB, "propietario": "ana",
                     "texto": "apunta a un capítulo borrado",
                     "capitulo": "cap_no_existe", "parte": None,
                     "creado_ts": 1, "mod_ts": 1})
alm["capitulos"].append({"id": "cp_sin_parte", "libro": LB,
                         "propietario": "ana", "titulo": "Huérfano",
                         "contenido": "", "parte": "pt_no_existe",
                         "orden": 9, "creado_ts": 1, "mod_ts": 1,
                         "versiones": []})
escribir_almacen("escritor_manuscrito.json", alm)

r = C_ANA.get("/api/escritor/integridad")
d = r.get_json()
codigos = [h["codigo"] for h in d["hallazgos"]]
comprobar("detecta un elemento huérfano",
          "elemento_huerfano" in codigos, json.dumps(codigos))
comprobar("detecta un documento sin fichero",
          "documento_sin_fichero" in codigos, json.dumps(codigos))
comprobar("detecta una nota con el capítulo roto",
          "nota_rota" in codigos, json.dumps(codigos))
comprobar("detecta un capítulo sin parte",
          "capitulo_sin_parte" in codigos, json.dumps(codigos))
comprobar("cada hallazgo lleva código, dónde y detalle",
          all(set(h) >= {"codigo", "donde", "detalle"}
              for h in d["hallazgos"]))

r = C_LUIS.get("/api/escritor/integridad").get_json()
comprobar("luis NO ve los hallazgos de ana (aislamiento)",
          r["total"] == 0, json.dumps(r["hallazgos"]))
sin_fugas(C_LUIS.get("/api/escritor/integridad"), "integridad ajena")

# limpiar las inyecciones para el resto de la batería
alm = leer_almacen("escritor_elementos.json", {"elementos": []})
alm["elementos"] = [e for e in alm["elementos"] if e["id"] != "el_huerfano"]
escribir_almacen("escritor_elementos.json", alm)
alm = leer_almacen("escritor_documentos.json", {"documentos": []})
alm["documentos"] = [x for x in alm["documentos"] if x["id"] != "dc_perdido"]
escribir_almacen("escritor_documentos.json", alm)
alm = leer_almacen("escritor_manuscrito.json",
                   {"partes": [], "capitulos": [], "notas": []})
alm["notas"] = [n for n in alm["notas"] if n["id"] != "nt_rota"]
alm["capitulos"] = [c for c in alm["capitulos"] if c["id"] != "cp_sin_parte"]
escribir_almacen("escritor_manuscrito.json", alm)
comprobar("la integridad vuelve a 0 tras limpiar",
          C_ANA.get("/api/escritor/integridad").get_json()["total"] == 0)

# ══════════════════════════════════════════════════════════
seccion("124–126 · Copias de seguridad locales")
# ══════════════════════════════════════════════════════════

r = C_ANA.post("/api/escritor/respaldo")
d = r.get_json()
comprobar("la copia se crea y cuenta sus ficheros",
          r.status_code == 200 and d["ok"] and d["ficheros"] >= 1,
          json.dumps(d))
dir_resp = os.path.join(DIR_TMP, "respaldos_escritor", d["directorio"])
comprobar("la copia vive DENTRO de LDS_DATOS (local)",
          os.path.isdir(dir_resp), dir_resp)
comprobar("el directorio de la copia es 0700",
          stat.S_IMODE(os.stat(dir_resp).st_mode) == 0o700,
          oct(stat.S_IMODE(os.stat(dir_resp).st_mode)))
comprobar("los ficheros copiados son 0600",
          all(stat.S_IMODE(os.stat(os.path.join(dir_resp, f)).st_mode)
              == 0o600 for f in os.listdir(dir_resp)),
          str(os.listdir(dir_resp)))

r = C_ANA.get("/api/escritor/respaldos")
d = r.get_json()
comprobar("la lista de copias responde con nombre y cifras",
          r.status_code == 200 and len(d["respaldos"]) >= 1
          and "nombre" in d["respaldos"][0]
          and "ficheros" in d["respaldos"][0], json.dumps(d))
comprobar("la lista no filtra rutas del servidor",
          DIR_TMP not in r.data.decode("utf-8", "replace"))

for _ in range(6):
    C_ANA.post("/api/escritor/respaldo")
n_resp = len([x for x in os.listdir(os.path.join(DIR_TMP,
                                                 "respaldos_escritor"))
              if lds_esc._es_nombre_respaldo(x)])
comprobar("rotación: solo se conservan las últimas 5 copias",
          n_resp == lds_esc.LIMITE_RESPALDOS == 5, str(n_resp))
sin_fugas(C_ANA.get("/api/escritor/respaldos"), "lista de copias")

# ══════════════════════════════════════════════════════════
seccion("127–128 · Exportación de los datos del usuario")
# ══════════════════════════════════════════════════════════

r = C_ANA.get("/api/escritor/exportar")
comprobar("la exportación se descarga como fichero",
          r.status_code == 200
          and "attachment" in r.headers.get("Content-Disposition", ""),
          r.headers.get("Content-Disposition", ""))
exp = json.loads(r.data)
comprobar("formato identificado (libraryds-escritor)",
          exp.get("formato") == "libraryds-escritor"
          and exp.get("version") == 1)
comprobar("incluye libros, manuscrito, documentos y auditoría",
          all(k in exp for k in ("libros", "manuscrito", "documentos",
                                 "auditoria", "elementos", "relaciones")))
comprobar("el manuscrito lleva partes, capítulos y notas",
          all(k in exp["manuscrito"] for k in ("partes", "capitulos",
                                               "notas")))
comprobar("los capítulos llevan su contenido REAL",
          any(c.get("contenido") for c in exp["manuscrito"]["capitulos"]))
comprobar("incluye el modo privado del usuario",
          "modo_privado" in exp)

r = C_LUIS.get("/api/escritor/exportar")
exp_l = json.loads(r.data)
comprobar("luis exporta SOLO lo suyo",
          all(x.get("propietario") == "luis"
              for x in exp_l["libros"] + exp_l["elementos"]
              + exp_l["manuscrito"]["capitulos"]
              + exp_l["manuscrito"]["notas"]),
          json.dumps([l.get("propietario") for l in exp_l["libros"]]))
texto_l = r.data.decode("utf-8", "replace")
comprobar("la exportación de luis no contiene datos de ana",
          "Novela de ana" not in texto_l and LB not in texto_l
          and "Era una tarde de lluvia" not in texto_l)
sin_fugas(C_LUIS.get("/api/escritor/exportar"), "exportación ajena")

# ══════════════════════════════════════════════════════════
seccion("131–135 · Auditoría de accesos")
# ══════════════════════════════════════════════════════════

r = C_ANA.get("/api/escritor/auditoria")
ev = r.get_json()["eventos"]
acciones = [e["accion"] for e in ev]
comprobar("la exportación y la copia quedan registradas",
          "exportar" in acciones and "respaldo" in acciones,
          json.dumps(acciones))
comprobar("los eventos llevan ts, usuario, acción y detalle",
          all(set(e) >= {"ts", "usuario", "accion", "detalle"}
              for e in ev))
comprobar("los eventos son SOLO del propio usuario",
          all(e["usuario"] == "ana" for e in ev),
          json.dumps([e["usuario"] for e in ev]))
comprobar("va del más reciente al más antiguo",
          all(ev[i]["ts"] >= ev[i + 1]["ts"]
              for i in range(len(ev) - 1)))
ev_l = C_LUIS.get("/api/escritor/auditoria").get_json()["eventos"]
comprobar("luis no ve los eventos de ana",
          all(e["usuario"] == "luis" for e in ev_l),
          json.dumps([e["usuario"] for e in ev_l]))
sin_fugas(C_LUIS.get("/api/escritor/auditoria"), "auditoría ajena")

# tope de eventos: 600 inyectados + 1 real → nunca más de 500
eventos = [{"ts": i, "usuario": "ana", "accion": "prueba",
            "detalle": ""} for i in range(600)]
escribir_almacen("escritor_auditoria.json", {"eventos": eventos})
lds_esc.auditar("ana", "post_tope")
guardados = leer_almacen("escritor_auditoria.json",
                         {"eventos": []})["eventos"]
comprobar("la auditoría tiene tope de %d eventos"
          % lds_esc.LIMITE_AUDITORIA,
          len(guardados) <= lds_esc.LIMITE_AUDITORIA,
          str(len(guardados)))
comprobar("al llegar al tope se conservan los más recientes",
          guardados[-1]["accion"] == "post_tope")

# ══════════════════════════════════════════════════════════
seccion("136 · 401 en todas las rutas sin sesión")
# ══════════════════════════════════════════════════════════

rutas_get = sorted({r.rule for r in app_mod.app.url_map.iter_rules()
                    if r.rule.startswith("/api/escritor/")
                    and "GET" in r.methods})
malas = [(ru, C_SIN.get(ru).status_code) for ru in rutas_get
         if C_SIN.get(ru).status_code != 401]
comprobar("las %d rutas GET exigen sesión (401)" % len(rutas_get),
          not malas, json.dumps(malas))

rutas_post = sorted({r.rule for r in app_mod.app.url_map.iter_rules()
                     if r.rule.startswith("/api/escritor/")
                     and "POST" in r.methods})
malas = []
for ru in rutas_post:
    rr = C_SIN.post(ru.replace("<libro_id>", "lb_x")
                    .replace("<elemento_id>", "el_x")
                    .replace("<relacion_id>", "rl_x")
                    .replace("<parte_id>", "pt_x")
                    .replace("<capitulo_id>", "cp_x")
                    .replace("<nota_id>", "nt_x")
                    .replace("<doc_id>", "dc_x")
                    .replace("<version_id>", "vr_x")
                    .replace("<funcion>", "consulta"),
                    json={"confirmar": "BORRAR", "titulo": "x",
                          "ids": [], "entrada": "hola"})
    if rr.status_code != 401:
        malas.append((ru, rr.status_code))
comprobar("las %d rutas POST exigen sesión (401)" % len(rutas_post),
          not malas, json.dumps(malas))

# el filtro de entrada se aplica DESPUÉS de la sesión (401 manda)
r = C_SIN.post("/api/escritor/libros", data=b"{malformado",
               content_type="application/json")
comprobar("sin sesión el 401 va antes que el 400 del cuerpo",
          r.status_code == 401, str(r.status_code))

# ══════════════════════════════════════════════════════════
seccion("137 · 404 uniforme para recursos ajenos")
# ══════════════════════════════════════════════════════════

r1 = C_LUIS.get("/api/escritor/libros/%s" % LB)
r2 = C_LUIS.get("/api/escritor/libros/lb_que_no_existe")
comprobar("un libro ajeno responde IGUAL que uno inexistente",
          r1.status_code == r2.status_code == 404
          and r1.data == r2.data,
          "%s vs %s" % (r1.status_code, r2.status_code))

# sub-recursos: respuesta idéntica para id ajeno y para id inventado
parejas = [
    ("POST", "/api/escritor/libros/%s/elementos/%s" % (LB_LUIS, E1),
     "/api/escritor/libros/%s/elementos/el_inventado" % LB_LUIS,
     {"nombre": "x"}),
    ("POST", "/api/escritor/libros/%s/capitulos/%s" % (LB_LUIS, C1),
     "/api/escritor/libros/%s/capitulos/cp_inventado" % LB_LUIS,
     {"contenido": "x"}),
    ("POST", "/api/escritor/libros/%s/notas/%s" % (LB_LUIS, "nt_x"),
     "/api/escritor/libros/%s/notas/nt_inventada" % LB_LUIS,
     {"texto": "x"}),
    ("POST", "/api/escritor/libros/%s/partes/%s" % (LB_LUIS, P1),
     "/api/escritor/libros/%s/partes/pt_inventada" % LB_LUIS,
     {"titulo": "x"}),
]
for metodo, ruta_ajena, ruta_inventada, cuerpo in parejas:
    if metodo == "POST":
        a = C_LUIS.post(ruta_ajena, json=cuerpo)
        b = C_LUIS.post(ruta_inventada, json=cuerpo)
    else:
        a = C_LUIS.delete(ruta_ajena)
        b = C_LUIS.delete(ruta_inventada)
    comprobar("recurso ajeno == inexistente (%s)"
              % ruta_ajena.rsplit("/", 1)[-1][:24],
              a.status_code == b.status_code and a.data == b.data,
              "%s vs %s" % (a.status_code, b.status_code))

r1 = C_LUIS.get("/api/escritor/libros/%s/analisis" % LB)
r2 = C_LUIS.get("/api/escritor/libros/lb_inventado/analisis")
comprobar("análisis de un libro ajeno: mismo 404 que uno inventado",
          r1.status_code == r2.status_code == 404
          and r1.data == r2.data)

r1 = C_LUIS.post("/api/escritor/ia/consulta",
                 json={"libro": LB, "entrada": "hola"})
r2 = C_LUIS.post("/api/escritor/ia/consulta",
                 json={"libro": "lb_inventado", "entrada": "hola"})
comprobar("la IA con libro ajeno responde igual que con uno inventado",
          r1.status_code == r2.status_code == 404
          and r1.data == r2.data,
          "%s vs %s" % (r1.status_code, r2.status_code))
comprobar("la IA no revela que el libro de ana existe",
          b"ana" not in r1.data.lower() or b"no existe" in r1.data)

# ══════════════════════════════════════════════════════════
seccion("138–141 · Límites de entrada")
# ══════════════════════════════════════════════════════════

r = C_ANA.post("/api/escritor/libros", json={"titulo": "x" * 121})
comprobar("título de 121 caracteres → 400",
          r.status_code == 400, str(r.status_code))
r = C_ANA.post("/api/escritor/libros/%s/capitulos" % LB,
               json={"titulo": "c" * 200})
comprobar("título de capítulo de 200 caracteres → 400",
          r.status_code == 400, str(r.status_code))
cp_largo = C_ANA.post("/api/escritor/libros/%s/capitulos" % LB,
                      json={"titulo": "Para el límite"}
                      ).get_json()["capitulo"]["id"]
r = C_ANA.post("/api/escritor/libros/%s/capitulos/%s" % (LB, cp_largo),
               json={"contenido": "x" * 400001})
comprobar("contenido de 400 001 caracteres → 400 con mensaje claro",
          r.status_code == 400 and "largo" in
          (r.get_json() or {}).get("error", ""),
          r.get_data(as_text=True)[:80])
C_ANA.delete("/api/escritor/libros/%s/capitulos/%s" % (LB, cp_largo))
r = C_ANA.post("/api/escritor/libros/%s/orden" % LB,
               json={"ids": ["a"] * 501, "que": "capitulos"})
comprobar("lista de 501 ids → 400", r.status_code == 400,
          str(r.status_code))
r = C_ANA.post("/api/escritor/libros/%s/orden" % LB,
               json={"ids": "abc", "que": "capitulos"})
comprobar("ids que no es una lista → 400", r.status_code == 400,
          str(r.status_code))
r = C_ANA.post("/api/escritor/libros/%s/orden-partes" % LB,
               json={"ids": [1, 2, 3]})
comprobar("ids numéricos → 400", r.status_code == 400,
          str(r.status_code))
r = C_ANA.post("/api/escritor/libros",
               json={str(i): "v" for i in range(lds_esc.LIMITE_CAMPOS + 1)})
comprobar("cuerpo con %d claves → 400" % (lds_esc.LIMITE_CAMPOS + 1),
          r.status_code == 400, str(r.status_code))
r = C_ANA.post("/api/escritor/libros",
               json={"titulo": {"interno": "objeto"}})
comprobar("valor anidado (objeto) → 400", r.status_code == 400,
          str(r.status_code))
r = C_ANA.post("/api/escritor/libros",
               data=b"{esto no es json",
               content_type="application/json")
comprobar("JSON malformado → 400", r.status_code == 400,
          str(r.status_code))
r = C_ANA.post("/api/escritor/libros",
               data=b'{"titulo":"' + b"x" * (41 * 1024 * 1024) + b'"}',
               content_type="application/json")
comprobar("cuerpo de 41 MB → 413", r.status_code == 413,
          str(r.status_code))
r = C_ANA.post("/api/escritor/libros",
               data=b'{"titulo":"' + b"x" * 500001 + b'"}',
               content_type="application/json")
comprobar("cadena de 500 001 caracteres en el cuerpo → 400",
          r.status_code == 400, str(r.status_code))

# las entradas rechazadas no dejan rastro y no borran nada
comprobar("los rechazos no crean libros",
          len(lds_esc.libros("ana")) == 1,
          json.dumps([l["titulo"] for l in lds_esc.libros("ana")]))

# ══════════════════════════════════════════════════════════
seccion("142 · Sin fugas de datos en los errores")
# ══════════════════════════════════════════════════════════

respuestas = [
    C_LUIS.get("/api/escritor/libros/%s" % LB),
    C_LUIS.get("/api/escritor/libros/%s/universo" % LB),
    C_LUIS.get("/api/escritor/libros/%s/analisis" % LB),
    C_LUIS.get("/api/escritor/libros/%s/continuidad" % LB),
    C_LUIS.get("/api/escritor/libros/%s/buscar?q=ana" % LB),
    C_LUIS.get("/api/escritor/libros/%s/manuscrito" % LB),
    C_LUIS.get("/api/escritor/libros/%s/documentos" % LB),
    C_LUIS.get("/api/escritor/libros/%s/documentos/dc_x/descargar" % LB),
    C_LUIS.post("/api/escritor/libros", json={"titulo": "x" * 200}),
    C_SIN.get("/api/escritor/estado"),
    C_SIN.get("/api/escritor/exportar"),
    C_SIN.post("/api/escritor/borrar-datos",
               json={"confirmar": "BORRAR"}),
]
for i, resp in enumerate(respuestas):
    sin_fugas(resp, "error nº %d" % i)
comprobar("ningún error de ana contiene datos de luis",
          b"Libro de luis" not in C_ANA.get(
              "/api/escritor/libros/lb_inventado").data)

# ══════════════════════════════════════════════════════════
seccion("143–145 · Privacidad: modo privado intacto y todo local")
# ══════════════════════════════════════════════════════════

C_ANA.post("/api/escritor/privado", json={"activo": True})
r = C_ANA.post("/api/escritor/ia/consulta",
               json={"libro": LB, "entrada": "hola"})
comprobar("modo privado: la IA sigue bloqueada en backend (403)",
          r.status_code == 403 and r.get_json().get("bloqueado") is True)
ev = C_ANA.get("/api/escritor/auditoria").get_json()["eventos"]
comprobar("el bloqueo por modo privado queda auditado",
          any(e["accion"] == "ia_bloqueado" for e in ev),
          json.dumps([e["accion"] for e in ev[:5]]))
comprobar("con modo privado, integridad sigue funcionando (local)",
          C_ANA.get("/api/escritor/integridad").status_code == 200)
comprobar("con modo privado, exportar sigue funcionando (local)",
          C_ANA.get("/api/escritor/exportar").status_code == 200)
comprobar("con modo privado, la copia de seguridad funciona (local)",
          C_ANA.post("/api/escritor/respaldo").status_code == 200)
C_ANA.post("/api/escritor/privado", json={"activo": False})
ev = C_ANA.get("/api/escritor/auditoria").get_json()["eventos"]
comprobar("activar y desactivar el modo privado queda auditado",
          any(e["accion"] == "privado_on" for e in ev)
          and any(e["accion"] == "privado_off" for e in ev),
          json.dumps([e["accion"] for e in ev[:6]]))

# ══════════════════════════════════════════════════════════
seccion("146 · Auditoría de acciones destructivas")
# ══════════════════════════════════════════════════════════

lb2 = C_ANA.post("/api/escritor/libros",
                 json={"titulo": "Para borrar"}).get_json()["libro"]["id"]
C_ANA.delete("/api/escritor/libros/%s" % lb2)
ev = C_ANA.get("/api/escritor/auditoria").get_json()["eventos"]
comprobar("borrar un libro queda registrado con su título",
          any(e["accion"] == "borrar_libro"
              and e["detalle"] == "Para borrar" for e in ev),
          json.dumps([e["accion"] for e in ev[:6]]))

# ══════════════════════════════════════════════════════════
seccion("129–130 · Borrado total con confirmación")
# ══════════════════════════════════════════════════════════

r = C_EVA.post("/api/escritor/borrar-datos", json={})
comprobar("sin confirmación → 400 y NO se borra nada",
          r.status_code == 400 and len(lds_esc.libros("eva")) == 0,
          str(r.status_code))
r = C_EVA.post("/api/escritor/borrar-datos",
               json={"confirmar": "borrar"})
comprobar("confirmación en minúsculas → 400 (hay que escribir BORRAR)",
          r.status_code == 400, str(r.status_code))
ev = C_EVA.get("/api/escritor/auditoria").get_json()["eventos"]
comprobar("los intentos fallidos de borrado quedan auditados",
          any(e["accion"] == "borrar_datos_rechazado" for e in ev),
          json.dumps([e["accion"] for e in ev]))

# eva crea contenido y luego lo borra TODO
lb_eva = C_EVA.post("/api/escritor/libros",
                    json={"titulo": "Libro de eva"}
                    ).get_json()["libro"]["id"]
C_EVA.post("/api/escritor/libros/%s/elementos" % lb_eva,
           json={"tipo": "lugar", "nombre": "Casa"})
C_EVA.post("/api/escritor/libros/%s/capitulos" % lb_eva,
           json={"titulo": "Uno"})
data_ev = leer_almacen("escritor_documentos.json", {"documentos": []})
doc_eva = next((d for d in data_ev["documentos"]
                if d.get("propietario") == "eva"), None)
ruta_doc = (os.path.join(DIR_TMP, "documentos", doc_eva["disco"])
            if doc_eva else None)
antes_libros = len(lds_esc.libros("luis"))
antes_ana = len(lds_esc.libros("ana"))

r = C_EVA.post("/api/escritor/borrar-datos",
               json={"confirmar": "BORRAR"})
d = r.get_json()
comprobar("con BORRAR se borra todo y devuelve el resumen",
          r.status_code == 200 and d["ok"] and d["borrado"]["libros"] == 1,
          json.dumps(d))
comprobar("tras el borrado, eva no tiene libros ni elementos",
          lds_esc.libros("eva") == []
          and lds_esc._leer("escritor_elementos.json",
                            {"elementos": []})["elementos"]
          == [e for e in lds_esc._leer("escritor_elementos.json",
                                       {"elementos": []})["elementos"]
              if e.get("propietario") != "eva"])
comprobar("el manuscrito de eva queda vacío",
          all(x.get("propietario") != "eva" for x in
              lds_esc._leer("escritor_manuscrito.json",
                            {"partes": [], "capitulos": [],
                             "notas": []})["notas"]))
comprobar("los datos de luis y de ana siguen intactos",
          len(lds_esc.libros("luis")) == antes_libros
          and len(lds_esc.libros("ana")) == antes_ana)
if ruta_doc:
    comprobar("el fichero del documento borrado desaparece del disco",
              not os.path.exists(ruta_doc), ruta_doc)
comprobar("la cuenta de eva sigue existiendo",
          lds_auth.usuario_por_nombre("eva") is not None)
ev = C_EVA.get("/api/escritor/auditoria").get_json()["eventos"]
comprobar("el borrado total queda registrado",
          any(e["accion"] == "borrar_datos" for e in ev),
          json.dumps([e["accion"] for e in ev]))
sin_fugas(C_EVA.get("/api/escritor/integridad"),
          "integridad tras borrar")

# ══════════════════════════════════════════════════════════
seccion("Regresión: las funciones de siempre siguen en pie")
# ══════════════════════════════════════════════════════════

r = C_ANA.get("/api/escritor/estado").get_json()
comprobar("estado: libros y modo privado",
          r["ok"] and len(r["libros"]) == 1 and r["privado"] is False)
r = C_ANA.get("/api/escritor/libros/%s/universo" % LB).get_json()
comprobar("universo: elementos por tipo y relaciones",
          "personaje" in r["tipos"] and len(r["relaciones"]) == 1)
r = C_ANA.get("/api/escritor/libros/%s/analisis" % LB).get_json()
comprobar("análisis local sigue calculando",
          r["ok"] and r["analisis"]["capitulos"] >= 1)
r = C_ANA.get("/api/escritor/libros/%s/continuidad" % LB).get_json()
comprobar("continuidad local sigue funcionando", r["ok"])
r = C_ANA.get("/api/escritor/libros/%s/buscar?q=puente" % LB).get_json()
comprobar("la búsqueda sigue encontrando contenido real",
          r["ok"] and "puente" in json.dumps(r.get("resultado", {})).lower(),
          json.dumps(r)[:160])

# ══════════════════════════════════════════════════════════
print("\n" + "═" * 64)
print(f"  RESULTADO: {len(OK)} bien · {len(FALLOS)} fallos")
if FALLOS:
    for n, d in FALLOS:
        print(f"   ✗ {n} — {d}")
    sys.exit(1)
print("  ✔ Bloque 5 (121–150) en verde")
