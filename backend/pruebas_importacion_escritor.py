#!/usr/bin/env python3
"""Proves de la llesca 1: importació local d’un capítol amb proves.

No fa servir cap proveïdor extern. Comprova català, castellà i anglès,
proves exactes, acceptació/rebuig, aïllament, mode privat, duplicats,
exportació i esborrat.
"""
import os
import sys
import tempfile

DIR_TMP = tempfile.mkdtemp(prefix="lds_importacion_")
os.environ["LDS_DATOS"] = DIR_TMP
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import app as app_mod  # noqa: E402
import auth as lds_auth  # noqa: E402
import escritor as lds_esc  # noqa: E402
import importacion_escritor as imp  # noqa: E402

OK, FALLOS = [], []


def comprobar(nombre, condicion, detalle=""):
    if condicion:
        OK.append(nombre)
        print("  ✓ %s" % nombre)
    else:
        FALLOS.append((nombre, detalle))
        print("  ✗ %s%s" % (nombre, " — " + detalle if detalle else ""))


TEXTOS = {
    "ca": (
        "L'Andrea, de 19 anys, va arribar a Girona quan encara era fosc. "
        "Andrea va mirar el riu i va pensar que Clara l'esperava a Girona. "
        "La Clara va dir que no tenia por, però Andrea sabia que Clara "
        "mentia. Van caminar juntes mentre Girona despertava i el mercat "
        "obria amb olor de pa calent.\n\n***\n"
        "A la tarda, Andrea va tornar a Girona amb Clara. Clara va riure "
        "i Andrea va guardar la carta perquè Girona ja no semblava la "
        "mateixa ciutat de sempre."
    ),
    "es": (
        "Andrea, de 19 años, llegó a Girona cuando todavía era de noche. "
        "Andrea miró el río y pensó que Clara la esperaba en Girona. "
        "Clara dijo que no tenía miedo, pero Andrea sabía que Clara "
        "mentía. Caminaron juntas mientras Girona despertaba y el mercado "
        "abría con olor a pan caliente.\n\n***\n"
        "Por la tarde, Andrea volvió a Girona con Clara. Clara se rio y "
        "Andrea guardó la carta porque Girona ya no parecía la misma "
        "ciudad de siempre."
    ),
    "en": (
        "Andrea, 19 years old, arrived in Girona while it was still dark. "
        "Andrea looked at the river and thought that Clara was waiting "
        "for her in Girona. Clara said she was not afraid, but Andrea "
        "knew that Clara was lying. They walked together while Girona "
        "woke and the market opened with warm bread.\n\n***\n"
        "In the afternoon, Andrea returned to Girona with Clara. Clara "
        "laughed and Andrea kept the letter because Girona no longer "
        "seemed like the same city."
    ),
}


def pruebas_motor():
    print("\n═ Motor local ca/es/en")
    for idioma, texto in TEXTOS.items():
        r, error = imp.analizar_capitulo(texto)
        propuestas = r["propuestas"] if r else []
        por_tipo = {}
        for p in propuestas:
            nombre = p["datos"].get("nombre")
            if nombre:
                por_tipo[nombre] = p["tipo"]
        comprobar(
            "%s: detecta idioma" % idioma,
            not error and r["idioma"] == idioma,
            str(error or r["idioma"]),
        )
        comprobar(
            "%s: Andrea i Clara són personatges" % idioma,
            por_tipo.get("Andrea") == "personaje"
            and por_tipo.get("Clara") == "personaje",
            str(por_tipo),
        )
        comprobar(
            "%s: Girona és lloc" % idioma,
            por_tipo.get("Girona") == "lugar",
            str(por_tipo),
        )
        comprobar(
            "%s: dues escenes pel separador" % idioma,
            len([p for p in propuestas if p["tipo"] == "escena"]) == 2,
            str([(p["tipo"], p["datos"]) for p in propuestas]),
        )
        comprobar(
            "%s: totes les proves són exactes" % idioma,
            all(texto[pr["inicio"]:pr["fin"]] == pr["fragmento"]
                for p in propuestas for pr in p["pruebas"]),
        )
        andrea = next(p for p in propuestas
                      if p["datos"].get("nombre") == "Andrea")
        comprobar(
            "%s: edat explícita detectada" % idioma,
            andrea["datos"].get("edad") == 19,
            str(andrea["datos"]),
        )

    falsas, rechazadas = imp.validar_propuestas([{
        "tipo": "personaje",
        "datos": {"nombre": "Inventada"},
        "confianza": 0.99,
        "pruebas": [{
            "inicio": 0, "fin": 9, "fragmento": "Inventada",
        }],
    }], TEXTOS["ca"])
    comprobar(
        "porta de veritat: prova falsa rebutjada",
        not falsas and rechazadas == 1,
        "%s %s" % (falsas, rechazadas),
    )


def pruebas_api():
    print("\n═ API, aïllament i acceptació")
    app_mod.app.config["TESTING"] = True
    pw = "Autenticacion1!"
    lds_auth.crear_usuario("ana", pw, "free", email="ana@example.com")
    lds_auth.crear_usuario("luis", pw, "free", email="luis@example.com")

    def cliente(usuario):
        c = app_mod.app.test_client()
        r = c.post("/api/auth/login",
                   json={"usuario": usuario, "contrasena": pw})
        assert r.status_code == 200, r.data
        return c

    ana, luis = cliente("ana"), cliente("luis")
    anon = app_mod.app.test_client()
    libro = ana.post(
        "/api/escritor/libros", json={"titulo": "Llibre de prova"}
    ).get_json()["libro"]["id"]

    r = anon.get("/api/escritor/libros/%s/importaciones" % libro)
    comprobar("sense sessió → 401", r.status_code == 401, str(r.status_code))
    r = luis.get("/api/escritor/libros/%s/importaciones" % libro)
    comprobar("llibre d’un altre → 404", r.status_code == 404, str(r.status_code))

    # Mode privat: la importació local ha de continuar funcionant.
    lds_esc.fijar_modo_privado("ana", True)
    r = ana.post(
        "/api/escritor/libros/%s/importaciones" % libro,
        json={"titulo": "Capítol 1", "texto": TEXTOS["ca"], "idioma": ""},
    )
    datos = r.get_json() or {}
    comprobar(
        "mode privat permet importació local",
        r.status_code == 200 and datos.get("ok"),
        r.get_data(as_text=True)[:200],
    )
    propuestas = datos.get("propuestas") or []
    comprobar(
        "propostes pendents amb proves",
        len(propuestas) == 5
        and all(p["estado"] == "pendiente" and p["pruebas"]
                for p in propuestas),
        str(propuestas)[:300],
    )
    comprobar(
        "res no s’ha creat abans d’acceptar",
        not lds_esc._elementos("ana", libro),
    )

    r = ana.post(
        "/api/escritor/libros/%s/importaciones" % libro,
        json={"titulo": "Capítol 1", "texto": TEXTOS["ca"], "idioma": "ca"},
    )
    comprobar("duplicat rebutjat", r.status_code == 400, str(r.status_code))

    por_nombre = {
        p["datos"].get("nombre"): p for p in propuestas if p["datos"].get("nombre")
    }
    escenas = [p for p in propuestas if p["tipo"] == "escena"]

    r = luis.post(
        "/api/escritor/libros/%s/propuestas/%s/aceptar"
        % (libro, por_nombre["Andrea"]["id"]),
        json={},
    )
    comprobar("un altre no pot acceptar", r.status_code == 404, str(r.status_code))

    r = ana.post(
        "/api/escritor/libros/%s/propuestas/%s/aceptar"
        % (libro, por_nombre["Andrea"]["id"]),
        json={"nombre": "Andrea Ruiz"},
    )
    comprobar(
        "acceptar amb edició",
        r.status_code == 200
        and r.get_json()["propuesta"]["editada"] is True,
        r.get_data(as_text=True)[:200],
    )
    elementos = lds_esc._elementos("ana", libro, "personaje")
    comprobar(
        "personatge creat amb origen i proves",
        len(elementos) == 1
        and elementos[0]["nombre"] == "Andrea Ruiz"
        and elementos[0]["origen"] == "importado_aceptado"
        and elementos[0]["pruebas"],
        str(elementos)[:300],
    )

    r = ana.post(
        "/api/escritor/libros/%s/propuestas/%s/rechazar"
        % (libro, por_nombre["Clara"]["id"]),
        json={},
    )
    comprobar("rebutjar proposta", r.status_code == 200, str(r.status_code))
    comprobar(
        "rebutjada no crea personatge",
        len(lds_esc._elementos("ana", libro, "personaje")) == 1,
    )

    r = ana.post(
        "/api/escritor/libros/%s/propuestas/%s/aceptar"
        % (libro, por_nombre["Girona"]["id"]),
        json={},
    )
    comprobar(
        "acceptar lloc",
        r.status_code == 200
        and len(lds_esc._elementos("ana", libro, "lugar")) == 1,
        r.get_data(as_text=True)[:200],
    )

    r = ana.post(
        "/api/escritor/libros/%s/propuestas/%s/aceptar"
        % (libro, escenas[0]["id"]),
        json={"titulo": "Arribada a Girona", "resumen": "Andrea arriba."},
    )
    capitulos = lds_esc.capitulos("ana", libro)
    comprobar(
        "acceptar escena sense tocar el text",
        r.status_code == 200
        and capitulos[0]["contenido"] == TEXTOS["ca"]
        and capitulos[0]["escenas"][0]["titulo"] == "Arribada a Girona"
        and capitulos[0]["escenas"][0]["pruebas"],
        str(capitulos)[:300],
    )

    comprobar(
        "acceptar escena no fa reaparèixer Clara rebutjada",
        [e["nombre"] for e in lds_esc._elementos("ana", libro, "personaje")]
        == ["Andrea Ruiz"],
        str(lds_esc._elementos("ana", libro, "personaje")),
    )

    exportado = lds_esc.exportar_usuario("ana")
    comprobar(
        "exportació inclou importacions i propostes",
        len(exportado["importaciones"]) == 1
        and len(exportado["propuestas"]) == 5,
    )
    integridad = lds_esc.integridad("ana")
    comprobar(
        "integritat sense orfes d’importació",
        not [h for h in integridad["hallazgos"]
             if "importacion" in h["codigo"] or "propuesta" in h["codigo"]],
        str(integridad["hallazgos"]),
    )

    resumen = lds_esc.borrar_todo_usuario("ana")
    comprobar(
        "esborrat complet inclou importacions i propostes",
        resumen["importaciones"] == 1 and resumen["propuestas"] == 5,
        str(resumen),
    )


if __name__ == "__main__":
    pruebas_motor()
    pruebas_api()
    print("\n%d OK · %d fallades" % (len(OK), len(FALLOS)))
    if FALLOS:
        for nombre, detalle in FALLOS:
            print("  ✗ %s — %s" % (nombre, detalle))
        raise SystemExit(1)
