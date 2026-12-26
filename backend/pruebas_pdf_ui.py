# -*- coding: utf-8 -*-
"""Proves de l'edició de PDF connectada a la UI (2026-12-23).

Rutes reals /api/pdf/info i /api/pdf/editar amb PDFs de prova
generats aquí mateix: 401 sense sessió, informació, extreure,
esborrar, rotar, reordenar, dividir (ZIP), fusionar, metadades,
xifrar/desxifrar, comprimir i errors clars. Res no es desa.
"""
import io
import os
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

OK, FALLO = [], []


def ok(nombre, cond, detalle=""):
    (OK if cond else FALLO).append(nombre)
    print(("OK  " if cond else "MAL ") + nombre,
          "" if cond else repr(detalle)[:200])


def pdf_prueba(paginas, titulo="Prova"):
    from pypdf import PdfWriter
    w = PdfWriter()
    for i in range(paginas):
        w.add_blank_page(width=595, height=842)
    w.add_metadata({"/Title": titulo, "/Author": "LibraryDS"})
    buf = io.BytesIO()
    w.write(buf)
    return buf.getvalue()


def subir(datos, nombre="prova.pdf", **form):
    form.setdefault("archivos", (io.BytesIO(datos), nombre))
    return form


import app as A  # noqa: E402
import pdf_editar as PE  # noqa: E402

cliente = A.app.test_client()
base = pdf_prueba(4)
base2 = pdf_prueba(2, "Segon")

# Sense sessió: 401 a les dues rutes
r = cliente.post("/api/pdf/info", data=subir(base),
                 content_type="multipart/form-data")
ok("info sense sessió 401", r.status_code == 401, r.status_code)
r = cliente.post("/api/pdf/editar", data=subir(base, operacion="extraer",
                                                paginas="1"),
                 content_type="multipart/form-data")
ok("editar sense sessió 401", r.status_code == 401, r.status_code)

# Sessió de prova (només en aquest procés de proves)
A._sesion_actual = lambda: {"usuario": "prova-pdf"}

r = cliente.post("/api/pdf/info",
                 data={"archivo": (io.BytesIO(base), "prova.pdf")},
                 content_type="multipart/form-data")
d = r.get_json() or {}
ok("info 4 pàgines i títol", d.get("ok") and d["info"]["paginas"] == 4
   and d["info"]["titulo"] == "Prova", d)


def editar(datos_lista, **form):
    form["archivos"] = [(io.BytesIO(x), "prova%d.pdf" % i)
                        for i, x in enumerate(datos_lista)]
    return cliente.post("/api/pdf/editar", data=form,
                        content_type="multipart/form-data")


r = editar([base], operacion="extraer", paginas="1,3-4")
ok("extreure 1,3-4 = 3 pàgines", r.status_code == 200
   and PE.info(r.data)["paginas"] == 3
   and r.headers.get("X-LibraryDS-Paginas") == "3", r.status_code)
r = editar([base], operacion="borrar", paginas="2")
ok("esborrar pàgina 2 = 3 pàgines", PE.info(r.data)["paginas"] == 3)
r = editar([base], operacion="borrar", paginas="1-4")
ok("esborrar totes = error clar", r.status_code == 400
   and "todas" in (r.get_json() or {}).get("error", ""), r.get_json())
r = editar([base], operacion="rotar", paginas="1", grados="90")
from pypdf import PdfReader  # noqa: E402
lector = PdfReader(io.BytesIO(r.data))
ok("rotar pàgina 1 = 90°", int(lector.pages[0].rotation) == 90
   and int(lector.pages[1].rotation) == 0)
r = editar([base], operacion="reordenar", paginas="4,3,2,1")
ok("reordenar 4,3,2,1 = 4 pàgines", PE.info(r.data)["paginas"] == 4)
r = editar([base], operacion="dividir")
with zipfile.ZipFile(io.BytesIO(r.data)) as z:
    nombres = z.namelist()
ok("dividir = ZIP amb 4 PDF", r.mimetype == "application/zip"
   and len(nombres) == 4, nombres)
r = editar([base, base2], operacion="fusionar")
ok("fusionar 4+2 = 6 pàgines", PE.info(r.data)["paginas"] == 6)
r = editar([base], operacion="metadatos", titulo="Nou títol",
           autor="Nova autora")
info = PE.info(r.data)
ok("metadades noves", info["titulo"] == "Nou títol"
   and info["autor"] == "Nova autora", info)
r = editar([base], operacion="cifrar", contrasena_nueva="clau-prova")
cifrado = r.data
try:
    PE.info(cifrado)
    ok("xifrat exigeix contrasenya", False)
except ValueError:
    ok("xifrat exigeix contrasenya", True)
r = editar([cifrado], operacion="descifrar", contrasena="clau-prova")
ok("desxifrar amb la clau = 4 pàgines", PE.info(r.data)["paginas"] == 4)
r = editar([cifrado], operacion="descifrar", contrasena="dolenta")
ok("desxifrar amb clau dolenta = error", r.status_code == 400, r.status_code)
r = editar([base], operacion="comprimir")
ok("comprimir no creix", PE.info(r.data)["paginas"] == 4
   and len(r.data) <= len(base) + 2048, len(r.data))
r = editar([base], operacion="inventada")
ok("operació inventada = 400", r.status_code == 400)
r = editar([b"no soc un pdf"], operacion="extraer", paginas="1")
ok("fitxer no PDF = error clar", r.status_code == 400, r.status_code)
r = cliente.post("/api/pdf/editar", data={"operacion": "extraer"},
                 content_type="multipart/form-data")
ok("sense fitxer = 400", r.status_code == 400)
ok("original intacte", PE.info(base)["paginas"] == 4)

print("\nPDF UI: %d correctes, %d fallades" % (len(OK), len(FALLO)))
sys.exit(1 if FALLO else 0)
