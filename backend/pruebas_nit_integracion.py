#!/usr/bin/env python3
"""Integració nit 22-23/12: rutes fases 2-6, anàlisi de text, gènere,
ganxo i recomanació. Tot local, aïllament i mode privat."""
import io
import os
import sys
import tempfile

os.environ["LDS_DATOS"] = tempfile.mkdtemp(prefix="lds_nit_")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import app as app_mod  # noqa: E402
import auth as lds_auth  # noqa: E402
import escritor as lds_esc  # noqa: E402

OK, FALLOS = [], []


def comprobar(nombre, condicion, detalle=""):
    (OK if condicion else FALLOS).append(nombre)
    print(("  ✓ " if condicion else "  ✗ ") + nombre +
          ("" if condicion else " — " + str(detalle)[:200]))


app_mod.app.config["TESTING"] = True
pw = "Autenticacion1!"
lds_auth.crear_usuario("ana", pw, "free", email="ana@example.com")
lds_auth.crear_usuario("luis", pw, "free", email="luis@example.com")


def cliente(u):
    c = app_mod.app.test_client()
    r = c.post("/api/auth/login", json={"usuario": u, "contrasena": pw})
    assert r.status_code == 200, r.data
    return c


ana, luis, anon = cliente("ana"), cliente("luis"), app_mod.app.test_client()
libro = ana.post("/api/escritor/libros",
                 json={"titulo": "Llibre nit"}).get_json()["libro"]["id"]
base = "/api/escritor/libros/" + libro
lds_esc.fijar_modo_privado("ana", True)

cap = ("L'Andrea, de 19 anys, va arribar a Girona. Andrea va mirar el "
       "riu com un mirall trencat i va pensar que Clara l'esperava. "
       "La Clara va dir que el silenci era una casa sense finestres. "
       "Van caminar juntes mentre Girona despertava amb olor de pa. ") * 3
r = ana.post(base + "/importaciones",
             json={"titulo": "Capítol 1", "texto": cap, "idioma": "ca"})
comprobar("llesca 1 segueix viva en mode privat",
          r.status_code == 200 and r.get_json().get("ok"), r.data[:200])

for ruta in ("/asesor", "/gancho", "/salida-editorial"):
    r = anon.get(base + ruta)
    comprobar("sense sessió 401 " + ruta, r.status_code == 401)
    r = luis.get(base + ruta)
    comprobar("llibre d'un altre 404 " + ruta, r.status_code == 404)
    r = ana.get(base + ruta)
    comprobar("ok " + ruta, r.status_code == 200 and r.get_json().get("ok"),
              r.data[:200])

r = ana.post(base + "/analisis-texto", json={})
d = r.get_json() or {}
comprobar("anàlisi de text amb gènere i comentari",
          d.get("ok") and d.get("genero") and
          d["analisis"].get("comentario_redactado"), str(d)[:200])

txt = ("Capítol 1\n" + cap + "\n\nCapítol 2\n" +
       cap.replace("19 anys", "19 anys") + "\n")
r = ana.post(base + "/libro-completo",
             data={"archivo": (io.BytesIO(txt.encode()), "llibre.txt")},
             content_type="multipart/form-data")
d = r.get_json() or {}
comprobar("llibre sencer TXT amb progrés i univers",
          d.get("ok") and d.get("progreso") and d.get("universo"),
          str(d)[:300])
comprobar("estat amb text no viatja al navegador",
          "estado" not in d and txt[:80] not in str(d.get("progreso")))

r = ana.post(base + "/creativa",
             json={"texto": "Jo caminava pel carrer i mirava el mar.",
                   "tipo": "tiempo", "idioma": "ca"})
d = r.get_json() or {}
comprobar("creativa local amb proposta", d.get("ok") and d.get("propuesta"),
          str(d)[:200])

r = ana.get("/api/recomendacion-semanal?idioma=ca")
d = r.get_json() or {}
comprobar("recomanació setmanal sense enviar",
          d.get("ok") and d.get("recomendacion"), str(d)[:200])
r = anon.get("/api/recomendacion-semanal")
comprobar("recomanació sense sessió 401", r.status_code == 401)

# Correccions repassada a app.py
comprobar("connectors per paraula sencera (Dickens fals 0)",
          app_mod._contar_conectores("yesterday by the way") == 0)
comprobar("connectors reals comptats",
          app_mod._contar_conectores("vino y vio, pero no venció") == 2)
caps = app_mod.detectar_capitulos(
    "Capítulo 1\nx\nCapítulo 1\ny\nTratado 2\nz\nStave 3\nw\n")
comprobar("capítols sense dedupe + Tratado/Stave", len(caps) == 4, caps)
est = app_mod._estadisticas("Casa casa CASA. L'Andrea va a Girona.")
comprobar("freqüents fusionades en minúscula",
          est["palabras_frecuentes"][0] == ["casa", 3], est)
comprobar("paraules ca amb apòstrof i greves",
          app_mod._palabras("l'ànima d'en Pere") ==
          ["l'ànima", "d'en", "Pere"], app_mod._palabras("l'ànima d'en Pere"))

print("\n%d OK · %d fallades" % (len(OK), len(FALLOS)))
sys.exit(1 if FALLOS else 0)
