#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Pruebas sintéticas v4.1.0 — literario + extracción EPUB.

Cubren los arreglos 3, 4, 5, 6, 8 (extracción) y 11 del informe
`docs/2026-12-22-PROVES-EPUB-REAL.md`:

  3. «elementos marcados»: las palabras frecuentes normales no se
     resaltan en masa; funcionales es/ca/en fuera de la tabla de
     contenido; frecuencias como datos (`frecuencias_tabla`), titular
     solo con marcas revisables. El recuento sigue siendo exacto.
  4. EPUB: fuera el `<title>` repetido y el índice/front matter marcado
     o con forma de índice; prólogo y capítulos reales se conservan.
  5. `_distribucion` por capítulos reales; frases repetidas según
     capítulos reales (mismo capítulo = defecto, varios = recurso).
  6. Límites de palabra en expresiones («o sea» no dentro de «solo
     sea»); «sonar»/«circuito» ya no son arcaísmo/tecnicismo.
  8. Párrafos EPUB: cada bloque es una línea aunque no acabe en punto
     (la fusión de `_parrafos` vive en app.py/editorial, no aquí).
 11. Prólogo/índice no cuentan como capítulo numerado en el literario.

Textos sintéticos en es/ca/en: novela, ensayo y diálogo. Sin red.
Uso:  python3 pruebas_v410_literario.py
"""

import os
import sys
import tempfile
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import formatos_texto as FMT  # noqa: E402
import literario_analisis as LIT  # noqa: E402

OK, FALLO = [], []


def ok(nombre, cond, detalle=""):
    (OK if cond else FALLO).append(nombre)
    print(("  ✔ " if cond else "  ✗ ") + nombre
          + ("" if cond else " — " + str(detalle)[:300]))


def seccion(t):
    print("\n" + "─" * 74 + "\n  " + t + "\n" + "─" * 74)


def marcas(d):
    return sum(len(v) for v in d["categorias"].values())


def tabla(d):
    return {f["palabra"]: f for f in d["frecuencias_tabla"]}


# ═══ 3+5+6+11 · Novela es con prólogo, funcionales y contenido ═══════
seccion("Novela es: funcionales, tabla, capítulos, categorías")

novela_es = (
    "Índice\n"
    "1. El calor pág. 7\n2. La piscina pág. 21\n3. El regreso pág. 40\n\n"
    "Prólogo\n"
    + "Había una luz cómo cada mañana mientras todo algo solo bajo "
      "contra hacia dentro. " * 4
    + "\n\nCapítulo 1\n"
    + "Los ojos miraron el cuerpo y la piel temblaba. " * 12
    + "O sea, vale, eso era verdad. Solo sea eso o esto sea aquello, "
      "que no cuente. El circuito de gimnasia sonaba lejos y el verbo "
      "sonar no es arcaico. ¡Joder, qué calor!\n\n"
    "Capítulo 2\n"
    + "Los ojos volvieron al cuerpo cansado. " * 6
    + "La casa casa ardía en silencio.\n"
)
d = LIT.analizar(novela_es)
t = tabla(d)

ok("funcionales es fuera de la tabla de contenido",
   not any(w in t for w in ("había", "cómo", "cada", "mientras", "bajo",
                            "contra", "hacia", "todo", "algo", "solo")),
   sorted(t)[:15])
ok("contenido útil se mantiene con recuento exacto (ojos/cuerpo)",
   t.get("ojos", {}).get("veces") == 18
   and t.get("cuerpo", {}).get("veces") == 18,
   [(k, v["veces"]) for k, v in list(t.items())[:6]])
ok("frecuencias son datos, no marcas (sin 'frecuencia'/'repeticiones')",
   "frecuencia" not in d["categorias"]
   and "repeticiones" not in d["categorias"]
   and d["frecuencias_tabla"] and d["repeticiones_datos"] is not None,
   sorted(d["categorias"]))
ind = {i["clave"]: i["valor"] for i in d["indicadores"]}
ok("titular = solo marcas revisables (coloquialismos+vulgar+duplicado)",
   ind["lit_elementos"] == marcas(d) and marcas(d) <= 6,
   (ind["lit_elementos"], {k: len(v) for k, v in d["categorias"].items()}))
ok("detalle marca frecuencia/repeticiones como datos (es_marca=False)",
   all(x["es_marca"] is False for x in d["detalle"]
       if x["categoria"] in ("frecuencia", "repeticiones"))
   and any(x["categoria"] == "frecuencia" for x in d["detalle"]))
ok("resumen HTML trae la tabla «ojos ×18» sin resaltar apariciones",
   "ojos ×18" in d["resumen_detalle_html"])
ok("«o sea» solo el real, no dentro de «solo sea/esto sea»",
   [x["texto"].lower() for x in d["categorias"].get("coloquialismos", [])]
   .count("o sea") == 1,
   d["categorias"].get("coloquialismos"))
ok("«sonar» no es arcaísmo y «circuito» no es tecnicismo",
   "arcaismos" not in d["categorias"]
   and "tecnicismos" not in d["categorias"],
   sorted(d["categorias"]))
ok("prólogo e índice no cuentan como capítulo numerado (2, no 4)",
   d["estadisticas"]["capitulos"] == 2
   and d["estadisticas"]["secciones"] >= 2,
   d["estadisticas"])
ok("lista de capítulos distingue tipo capitulo/seccion",
   [c["tipo"] for c in d["capitulos"]].count("capitulo") == 2
   and all(c["numero"] is None for c in d["capitulos"]
           if c["tipo"] == "seccion"),
   d["capitulos"])
ok("distribución por capítulos reales: ojos en 1 y 2 (no 18 capítulos)",
   t["ojos"]["capitulos"] == 2 and t["ojos"]["capitulos_lista"] == ["1", "2"],
   t["ojos"])

# ═══ 5 · Frases repetidas según capítulos reales ═════════════════════
seccion("Frases repetidas: mismo capítulo = defecto, varios = recurso")

frase = "Andrea y Clara se miraron en silencio durante un largo rato."
mismo = ("Capítulo 1\n" + (frase + " ") * 4
         + "\nCapítulo 2\n" + "Otro texto sin esa frase dentro. " * 3)
varios = ("Capítulo 1\n" + frase + " Relleno del capítulo primero aquí.\n"
          "Capítulo 2\n" + frase + " Relleno del capítulo segundo aquí.\n"
          "Capítulo 3\n" + frase)
r_mismo = [r for r in LIT.analizar(mismo)["frases_repetidas"]
           if "andrea" in r["frase"]]
r_varios = [r for r in LIT.analizar(varios)["frases_repetidas"]
            if "andrea" in r["frase"]]
ok("×4 en un solo capítulo: capitulos=1 y tipo defecto",
   r_mismo and r_mismo[0]["veces"] == 4 and r_mismo[0]["capitulos"] == 1
   and r_mismo[0]["capitulos_lista"] == ["1"]
   and r_mismo[0]["tipo"] == LIT.TIPO_REPETICION_DEFECTO, r_mismo)
ok("×3 en tres capítulos: capitulos=3 y tipo recurso",
   r_varios and r_varios[0]["capitulos"] == 3
   and r_varios[0]["capitulos_lista"] == ["1", "2", "3"]
   and r_varios[0]["tipo"] == LIT.TIPO_REPETICION_RECURSO, r_varios)
caps = LIT._Capitulos(mismo)
dist = LIT._distribucion([mismo.index(frase)] * 4, caps)
ok("_distribucion no confunde veces con capítulos",
   dist["capitulos"] == 1 and dist["capitulos_lista"] == ["1"], dist)

# ═══ 3 · Català: novel·la amb diàleg ════════════════════════════════
seccion("Català: diàleg, funcionals i capítols")

cat = (
    "Pròleg\n"
    + "Hi havia una llum com cada matí mentre tot alguna cosa només "
      "sota contra cap endins. " * 4
    + "\n\nCapítol 1\n"
    + "Els ulls miraven el cos i la pell tremolava. " * 10
    + "—Ostres, quina calor! —va dir la Mercè—. Collons, no puc més.\n\n"
    "Capítol 2\n"
    + "Els ulls tornaven al cos cansat. " * 5
)
d = LIT.analizar(cat)
t = tabla(d)
ok("funcionals ca fora de la taula (havia/com/cada/mentre/tot/només)",
   not any(w in t for w in ("havia", "com", "cada", "mentre", "tot",
                            "només", "sota", "contra")),
   sorted(t)[:15])
ok("contingut ca amb recompte exacte (ulls/cos) i capítols reals",
   t.get("ulls", {}).get("veces") == 15
   and t["ulls"]["capitulos_lista"] == ["1", "2"],
   [(k, v["veces"]) for k, v in list(t.items())[:6]])
ok("pròleg ca no compta com a capítol (2 numerats)",
   d["estadisticas"]["capitulos"] == 2, d["estadisticas"])
ok("categories ca: ostres/collons detectats com a marques revisables",
   marcas(d) >= 2 and marcas(d) <= 6,
   {k: [x["texto"] for x in v] for k, v in d["categorias"].items()})
ok("idioma detectado catalán", d["idioma_detectado"] == "catalan",
   d["idioma_detectado"])

# ═══ 3 · English essay (no chapters) ═════════════════════════════════
seccion("English: essay without chapters")

en = (
    "Introduction\n"
    + "There was a light as each morning while everything something "
      "only under against toward within. " * 4
    + "\n\nThe argument about memory and memory itself returns. " * 10
    + "Yeah, the algorithm and the entropy of the system matter here. "
    + "Memory shapes the argument again and again.\n"
)
d = LIT.analizar(en)
t = tabla(d)
ok("english functionals out of the content table",
   not any(w in t for w in ("was", "each", "while", "everything",
                            "something", "only", "under", "against",
                            "toward", "within", "there")),
   sorted(t)[:15])
ok("english content kept with exact count (memory)",
   t.get("memory", {}).get("veces") == 21,
   [(k, v["veces"]) for k, v in list(t.items())[:6]])
ok("introduction is a section, not a numbered chapter (0)",
   d["estadisticas"]["capitulos"] == 0
   and d["estadisticas"]["secciones"] >= 1, d["estadisticas"])
ok("english marks stay reviewable (yeah/algorithm/entropy)",
   1 <= marcas(d) <= 6,
   {k: [x["texto"] for x in v] for k, v in d["categorias"].items()})
ok("idioma detectado inglés", d["idioma_detectado"] == "ingles",
   d["idioma_detectado"])

# ═══ 3 · Diálogo es: muchas apariciones, pocas marcas ═══════════════
seccion("Diálogo es: el titular no explota con la frecuencia")

dialogo = "\n".join(
    "—Vale, había que mirar cada ojo mientras todo seguía igual —dijo."
    for _ in range(60))
d = LIT.analizar(dialogo)
ok("60 líneas de diálogo no generan cientos de marcas",
   marcas(d) <= 70 and "frecuencia" not in d["categorias"],
   {k: len(v) for k, v in d["categorias"].items()})
ok("la frecuencia del diálogo queda como dato en la tabla",
   bool(d["frecuencias_tabla"])
   and all(f["veces"] >= 1 for f in d["frecuencias_tabla"]))

# ═══ 4+8 · EPUB sintético: title repetido, índice, prólogo ══════════
seccion("EPUB sintético: <title>, índice, front matter, párrafos")

TITULO = "Los cuatro vértices inventados"


def xhtml(cuerpo, tipo=None):
    attr = ' epub:type="%s"' % tipo if tipo else ""
    return (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<html xmlns="http://www.w3.org/1999/xhtml" '
        'xmlns:epub="http://www.idpf.org/2007/ops">'
        "<head><title>%s</title></head>"
        "<body%s>%s</body></html>" % (TITULO, attr, cuerpo))


docs = {
    "portada.xhtml": xhtml("<h1>%s</h1><p>Autora Inventada</p>" % TITULO,
                           "cover"),
    "indice.xhtml": xhtml(
        "<h1>Índice</h1><p>1. El calor pág. 7</p>"
        "<p>2. La piscina pág. 21</p><p>3. El regreso pág. 40</p>"),
    "nav.xhtml": xhtml(
        '<nav epub:type="toc"><ol><li>Capítulo 1</li>'
        "<li>Capítulo 2</li></ol></nav>"),
    "prologo.xhtml": xhtml(
        "<h1>Prólogo</h1><p>Este prólogo es contenido y se conserva "
        "entero para el análisis.</p>", "preface"),
    "cap1.xhtml": xhtml(
        "<h1>Capítulo 1</h1>"
        "<div>—Vale —dijo—</div>"
        "<div>La narración sigue sin punto final</div>"
        "<div>***</div>"
        "<p>Los ojos miraron el cuerpo con calma.</p>"),
    "cap2.xhtml": xhtml(
        '<h1>Capítulo 2</h1><div class="cover-image"></div>'
        "<p>El regreso fue tranquilo y breve.</p>"),
}
opf = (
    '<?xml version="1.0" encoding="utf-8"?>\n'
    '<package xmlns="http://www.idpf.org/2007/opf" version="3.0">'
    "<manifest>"
    + "".join(
        '<item id="%s" href="%s" media-type="application/xhtml+xml"%s/>'
        % (n[:-6], n, ' properties="nav"' if n == "nav.xhtml" else "")
        for n in docs)
    + "</manifest><spine>"
    + "".join('<itemref idref="%s"/>' % n[:-6] for n in docs)
    + "</spine></package>")
container = (
    '<?xml version="1.0"?>\n'
    '<container xmlns="urn:oasis:names:tc:opendocument:xmlns:container">'
    '<rootfiles><rootfile full-path="OEBPS/content.opf"/></rootfiles>'
    "</container>")

ruta = os.path.join(tempfile.mkdtemp(prefix="lds_v410_"), "libro.epub")
with zipfile.ZipFile(ruta, "w") as z:
    z.writestr("mimetype", "application/epub+zip")
    z.writestr("META-INF/container.xml", container)
    z.writestr("OEBPS/content.opf", opf)
    for nombre, contenido in docs.items():
        z.writestr("OEBPS/" + nombre, contenido)

texto = FMT.texto_de_documento(ruta, ".epub")
ok("el <title> repetido no entra (título 0 veces en el texto)",
   TITULO not in texto, texto[:200])
ok("el índice con «pág. N» queda fuera",
   "pág." not in texto and "La piscina" not in texto, texto[:200])
ok("el nav EPUB3 queda fuera", texto.count("Capítulo 1") == 1
   and texto.count("Capítulo 2") == 1, texto[:300])
ok("la portada marcada queda fuera", "Autora Inventada" not in texto)
ok("el prólogo (contenido) se conserva",
   "Este prólogo es contenido" in texto)
ok("los capítulos reales se conservan",
   "Los ojos miraron el cuerpo" in texto
   and "El regreso fue tranquilo" in texto)
lineas = [l for l in texto.split("\n") if l.strip()]
ok("párrafos epub sin punto final no se fusionan en la extracción",
   "—Vale —dijo—" in lineas
   and "La narración sigue sin punto final" in lineas
   and "***" in lineas, lineas)
d = LIT.analizar(texto)
ok("literario sobre el epub: 2 capítulos, prólogo sección",
   d["estadisticas"]["capitulos"] == 2, d["estadisticas"])

print("\n%d pasadas, %d fallos" % (len(OK), len(FALLO)))
if FALLO:
    print("FALLOS:", FALLO)
    sys.exit(1)
