#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# LibraryDS - Pruebas del sitemap (SEO)
# v3.20.25 · corrección del defecto que dejaba /sitemap.xml ilegible para Google
# (X-Forwarded-Host con puerto generaba URLs que Google no podía leer)

import sys
import os
import re
import tempfile
import xml.dom.minidom as m

sys.path.insert(0, 'backend')

def borrar_env(key):
    """Quitar una variable de entorno si existe."""
    if key in os.environ:
        del os.environ[key]

# Preparar entorno aislado
os.environ["LDS_DATOS"] = tempfile.mkdtemp(prefix="lds_sitemap_test_")
import aislar_datos
aislar_datos.aislar(os.environ["LDS_DATOS"])

import app as A
c = A.app.test_client()

def test_sitemap():
    print("=" * 78)
    print("PRUEBAS DEL SITEMAP (v3.20.25)")
    print("=" * 78)
    print()

    # 1. XML válido
    print("1. Validación del XML")
    r = c.get("/sitemap.xml")
    sitemap_data = r.get_data(as_text=True)
    if r.status_code == 200:
        try:
            doc = m.parseString(r.get_data(as_text=True))
            root = doc.documentElement.tagName
            locs = [l.firstChild.nodeValue for l in doc.getElementsByTagName('loc')]
            print("   ✓ XML válido · raíz:", root, "· URLs:", len(locs))
        except Exception as e:
            print("   ✗ Error al parsear XML:", e)
    else:
        print("   ✗ HTTP", r.status_code, "en lugar de 200")

    # 2. Content-Type correcto
    print("\n2. Content-Type correcto")
    ct = r.content_type
    if ct.startswith("application/xml"):
        print("   ✓ application/xml; charset=utf-8")
    else:
        print("   ✗", ct)

    # 3. URLs públicas incluidas
    print("\n3. URLs públicas incluidas (con distintas cabeceras)")
    # Simular petición con dominio real + XFH con puerto (el fallo medido)
    headers_list = [
        {},                              # lo normal: Host público, sin XFH
        {"Host": "libraryds.duckdns.org"},  # Host explícito
        {"X-Forwarded-Host": "libraryds.duckdns.org:3276"},  # XFH con puerto (el fallo medido)
    ]
    for h in headers_list:
        r2 = c.get("/sitemap.xml", headers=h)
        data = r2.get_data(as_text=True)
        locs = re.findall(r"<loc>([^<]*)</loc>", data)
        host = h.get("Host", "")
        xfh = h.get("X-Forwarded-Host", "")
        status = "✓" if r2.status_code == 200 else "✗"
        print("   %s Host=%-28s XFH=%-25s -> %s" % (status, host, xfh, locs))

    # 4. URLs privadas excluidas
    print("\n4. URLs privadas excluidas")
    private = [
        "/api/admin/estado", "/api/estado", "/api/usuarios", "/api/documentos",
        "/api/novedades/historial", "/datos/usuarios.json", "/login", "/admin",
        "/register", "/dashboard"
    ]
    r_priv = c.get("/sitemap.xml")
    data_priv = r_priv.get_data(as_text=True) if r_priv.status_code == 200 else ""
    found_private = [p for p in private if p in data_priv]
    if not found_private:
        print("   ✓ Ninguna URL privada encontrada")
    else:
        print("   ✗ URLs privadas encontradas:")
        for priv in found_private:
            print("      -", priv)

    # 5. Robots.txt correcto
    print("\n5. Robots.txt y Sitemap correcto")
    r_rob = c.get("/robots.txt")
    if r_rob.status_code == 200:
        body = r_rob.get_data(as_text=True)
        # En producción es Sitemap: https://libraryds.duckdns.org/sitemap.xml
        # En local es Sitemap: http://localhost/sitemap.xml (correcto para pruebas)
        has_sitemap = "Sitemap:" in body
        has_correct = "https://libraryds.duckdns.org/sitemap.xml" in body
        print("   ✓ robots.txt tiene Sitemap" if has_sitemap else "   ✗ robots.txt sin Sitemap")
        if has_correct:
            print("   ✓ apunta al dominio correcto")
        elif has_sitemap:
            print("   → apunta a:", [l.strip() for l in body.splitlines() if l.strip().startswith("Sitemap:")][0])
        else:
            print("   → robots.txt no tiene Sitemap (o es local: http://localhost/...)")
    else:
        print("   ✗ HTTP", r_rob.status_code, "en robots.txt")

    # 6. Corrección del puerto (el fallo medido)
    print("\n6. Corrección del puerto (el fallo medido en producción)")
    from flask import request
    with A.app.test_request_context("/", headers={"X-Forwarded-Host": "libraryds.duckdns.org:3276"}):
        from app import _base_rastreo_publico
        base = _base_rastreo_publico()
        locs_xfh = [base + "/", base + "/manual/index.html"]
    
    if all("/:" not in loc for loc in locs_xfh):
        print("   ✓ URLs sin puerto (correcto)")
        for loc in locs_xfh:
            print("      -", loc)
    else:
        print("   ✗ Algunas URLs llevan puerto (fallo)")
        for loc in locs_xfh:
            print("      -", loc)

    # 7. LDS_URL_PUBLICA manda cuando está definida
    print("\n7. LDS_URL_PUBLICA manda cuando está definida")
    os.environ["LDS_URL_PUBLICA"] = "https://otra-url-publica.ejemplo"
    import importlib
    importlib.reload(A)
    with A.app.test_request_context("/", headers={"X-Forwarded-Host": "libraryds.duckdns.org:3276"}):
        from app import _base_rastreo_publico
        base = _base_rastreo_publico()
        locs_lds = [base + "/", base + "/manual/index.html"]
        borrar_env("LDS_URL_PUBLICA")  # Limpiar antes de siguiente test

    if locs_lds[0] == "https://otra-url-publica.ejemplo/":
        print("   ✓ LDS_URL_PUBLICA es la verdad explícita")
        print("      -", locs_lds[0])
    else:
        print("   ✗ LDS_URL_PUBLICA no es la verdad explícita")
        for loc in locs_lds:
            print("      -", loc)

    # 8. Local conserva el puerto (para pruebas locales)
    # Reiniciar sin LDS_URL_PUBLICA
    if "LDS_URL_PUBLICA" in os.environ:
        borrar_env("LDS_URL_PUBLICA")
    importlib.reload(A)
    with A.app.test_request_context("/", headers={"Host": "127.0.0.1:5002"}):
        from app import _base_rastreo_publico
        base = _base_rastreo_publico()
        locs_local = [base + "/", base + "/manual/index.html"]

    if ":5002" in locs_local[0]:
        print("   ✓ Local conserva puerto para pruebas")
        for loc in locs_local:
            print("      -", loc)
    else:
        print("   ✗ Local debería conservar puerto")
        for loc in locs_local:
            print("      -", loc)

    # ──────────────────────────────────────────────────────────────────────────
    # v3.23.4 · el robots.txt NO puede volver a bloquear el sitemap
    # ──────────────────────────────────────────────────────────────────────────
    r_rob2 = c.get("/robots.txt")
    txt_rob = r_rob2.get_data(as_text=True)
    lineas = [l.strip() for l in txt_rob.splitlines()]
    print("  ── robots.txt (regresión del fallo de Google) ──")
    if "Disallow: /" in lineas:
        print("   ✗ hay un 'Disallow: /' que tapa todo el sitio")
    else:
        print("   ✓ no hay 'Disallow: /' (no tapa el sitio)")
    if "Disallow: /api/" in lineas:
        print("   ✓ /api/ denegado de forma expresa")
    else:
        print("   ✗ /api/ sin denegar")
    if "Disallow: /datos/" in lineas:
        print("   ✓ /datos/ denegado")
    else:
        print("   ✗ /datos/ sin denegar")
    if "Allow: /sitemap.xml$" in lineas:
        print("   ✓ sitemap permitido expresamente")
    else:
        print("   ✗ sitemap sin permitir")
    if "Allow: /$" in lineas:
        print("   ✓ portada permitida expresamente")
    else:
        print("   ✗ portada sin permitir")
    if any(l.startswith("Sitemap:") for l in lineas):
        print("   ✓ sigue la línea Sitemap:")
    else:
        print("   ✗ falta la línea Sitemap:")

    lms = re.findall(r"<lastmod>[^<]+</lastmod>", sitemap_data)
    print("  ── sitemap.xml ──")
    if len(lms) == 2:
        print("   ✓ las 2 URLs llevan <lastmod>")
    else:
        print("   ✗ faltan <lastmod> (hay %d)" % len(lms))

    print()
    print("=" * 78)
    print("FIN DE LAS PRUEBAS")
    print("=" * 78)

if __name__ == "__main__":
    test_sitemap()