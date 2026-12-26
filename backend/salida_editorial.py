#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Salida editorial (Fase 6, diseño 2026-12-22 §10.1–10.3). API pura, local.

Tres piezas, todo generado en local, sin red ni imágenes externas:

1. Vista de lectura: HTML limpio en modo papel (tamaño, márgenes, sangría,
   cabeceras y numeración simulados con CSS) y en modo EPUB/KDP (flujo,
   índice navegable con anclas). Cada vista declara qué es fiel y qué es
   aproximación; no se promete que KDP lo deje idéntico sin comprobarlo
   con su herramienta. Incluye avisos de maquetación y un EPUB real
   (zip con mimetype, container, OPF, nav y capítulos XHTML).
2. Portada tipográfica/minimalista con PIL: título/autor/subtítulo
   editables, tamaños EPUB (1600×2560) y papel 6×9" a 300 dpi
   (1800×2700, sin sangrado: se avisa), zona segura, prueba en miniatura
   y contraste WCAG medido (si la paleta no llega, se corrige el color
   del texto y se avisa). Derechos registrados: todo local.
3. Piezas del libro: plantillas guiadas editables (prólogo del autor,
   carta a los lectores, nota, dedicatoria, agradecimientos, biografía,
   epílogo) y sinopsis corta/larga EXTRACTIVA: frases literales del
   texto con su evidencia (capítulo y posición), nunca reescritura
   disfrazada. Cada pieza marca si es plantilla, extractiva o mixta.

Formato de libro de entrada (lo pone el coordinador):
    {"titulo": str, "autor": str, "idioma": "ca"|"es"|"en",
     "capitulos": [{"titulo": str, "texto": str}, ...]}
El texto de capítulo es texto plano; los párrafos se separan por línea en
blanco. Marcas de imagen reconocidas: [imatge: ...] / [imagen: ...] /
[image: ...] y ![alt](ruta).
"""
import datetime
import hashlib
import html as _html
import io
import re
import zipfile

_IDIOMAS = ("ca", "es", "en")
_MARCA_IMAGEN = re.compile(
    r"\[(?:imatge|imagen|image)\s*:[^\]]*\]|!\[[^\]]*\]\([^)]*\)",
    re.IGNORECASE)


def _idioma(libro):
    i = str((libro or {}).get("idioma") or "ca").lower()
    return i if i in _IDIOMAS else "ca"


def _capitulos(libro):
    caps = []
    for c in (libro or {}).get("capitulos") or []:
        if isinstance(c, dict):
            caps.append({"titulo": str(c.get("titulo") or "").strip(),
                         "texto": str(c.get("texto") or "")})
        else:
            caps.append({"titulo": "", "texto": str(c or "")})
    return caps


def _parrafos(texto):
    return [p.strip() for p in re.split(r"\n\s*\n", texto or "") if p.strip()]


def _palabras(texto):
    return re.findall(r"[\wÀ-ÿ']+", texto or "", flags=re.UNICODE)


def _esc(t):
    return _html.escape(str(t or ""), quote=True)


def _css_cadena(t):
    """Cadena CSS entre comillas: sin romper el bloque <style>.

    Forense 2026-12-23: un título con comillas salía como &quot; dentro de
    CSS (visible literal) y uno con </style> podía cerrar el bloque."""
    texto = str(t or "").replace("\\", "\\\\").replace('"', '\\"')
    texto = texto.replace("\n", " ").replace("\r", " ").replace("<", "\\3c ")
    return texto


# ── Avisos de maquetación ───────────────────────────────────────────────────

def avisos_maquetacion(libro, indice=None):
    """Avisos honestos: lo medible se mide; lo estimado se marca estimado.

    `indice`: lista opcional de títulos tal como figuran en el índice del
    manuscrito, para detectar desajuste con los capítulos reales.
    """
    avisos = []
    caps = _capitulos(libro)
    titulos = [c["titulo"] for c in caps]
    for i, c in enumerate(caps):
        n = len(_palabras(c["texto"]))
        if not c["titulo"]:
            avisos.append({"tipo": "capitulo_sin_titulo", "capitulo": i + 1,
                           "detalle": "Capítulo %d sin título: en el índice "
                                      "navegable quedará genérico." % (i + 1)})
        if n == 0:
            avisos.append({"tipo": "capitulo_vacio", "capitulo": i + 1,
                           "detalle": "«%s» no tiene texto." % c["titulo"]})
        elif n < 40:
            avisos.append({"tipo": "titulo_huerfano_probable",
                           "capitulo": i + 1,
                           "detalle": "«%s» tiene solo %d palabras: el título "
                                      "puede quedar huérfano al pie de "
                                      "página (estimación)." % (c["titulo"], n)})
        for p in _parrafos(c["texto"]):
            for m in _MARCA_IMAGEN.finditer(p):
                antes = p[:m.start()].strip()
                despues = p[m.end():].strip()
                if antes and despues and antes[-1] not in ".!?…:»\"”":
                    avisos.append({
                        "tipo": "imagen_parte_frase", "capitulo": i + 1,
                        "detalle": "Marca de imagen en mitad de una frase "
                                   "en «%s»: «…%s %s…»"
                                   % (c["titulo"], antes[-40:], despues[:40])})
                if re.search(r"(?:imatge|imagen|image)\s*:\s*(?:text|texto)\b",
                             m.group(0), re.IGNORECASE):
                    avisos.append({
                        "tipo": "texto_solo_en_imagen", "capitulo": i + 1,
                        "detalle": "Texto que solo existe dentro de una "
                                   "imagen (%s): no será buscable ni "
                                   "accesible." % m.group(0)[:60]})
        ultimo = _parrafos(c["texto"])
        if ultimo and 0 < len(_palabras(ultimo[-1])) <= 3 and n >= 40:
            avisos.append({"tipo": "viuda_probable", "capitulo": i + 1,
                           "detalle": "«%s» cierra con un párrafo de %d "
                                      "palabra(s): riesgo de línea viuda "
                                      "(estimación; depende del lector)."
                                      % (c["titulo"],
                                         len(_palabras(ultimo[-1])))})
        if "�" in c["texto"] or re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f]",
                                          c["texto"]):
            avisos.append({"tipo": "caracteres_riesgo", "capitulo": i + 1,
                           "detalle": "«%s» contiene caracteres de control o "
                                      "de reemplazo (�) que pueden fallar "
                                      "en KDP." % c["titulo"]})
        largas = [p for p in _palabras(c["texto"]) if len(p) > 30]
        if largas:
            avisos.append({"tipo": "palabra_muy_larga", "capitulo": i + 1,
                           "detalle": "Palabra de %d caracteres en «%s» "
                                      "(«%s…»): puede desbordar en pantalla "
                                      "pequeña." % (len(largas[0]), c["titulo"],
                                                    largas[0][:30])})
    vistos = {}
    for i, t in enumerate(titulos):
        if t and t in vistos:
            avisos.append({"tipo": "titulo_duplicado", "capitulo": i + 1,
                           "detalle": "Título repetido «%s» (capítulos %d y "
                                      "%d): el índice navegable confundirá."
                                      % (t, vistos[t] + 1, i + 1)})
        vistos.setdefault(t, i)
    if indice is not None:
        indice = [str(t).strip() for t in indice]
        if indice != titulos:
            avisos.append({"tipo": "indice_desajustado", "capitulo": None,
                           "detalle": "El índice del manuscrito (%d entradas) "
                                      "no coincide con los capítulos (%d): "
                                      "revisa títulos y orden."
                                      % (len(indice), len(titulos))})
    return avisos


# ── Vista de lectura HTML (papel / EPUB) ────────────────────────────────────

_TAMANOS_PAPEL = {   # nombre: (ancho, alto) CSS
    "6x9": ("6in", "9in"),        # KDP habitual
    "a5": ("148mm", "210mm"),
    "a4": ("210mm", "297mm"),
}


def vista_lectura_html(libro, formato="papel", tamano="6x9",
                       pagina_blanca_entre_capitulos=False):
    """HTML de lectura limpio. Devuelve html + avisos + fidelidad declarada."""
    idioma = _idioma(libro)
    caps = _capitulos(libro)
    titulo = str(libro.get("titulo") or "Sense títol")
    autor = str(libro.get("autor") or "")
    avisos = avisos_maquetacion(libro)

    cuerpo = []
    if formato == "epub":
        enlaces = "\n".join(
            '<li><a href="#cap-%d">%s</a></li>'
            % (i + 1, _esc(c["titulo"] or ("Capítol %d" % (i + 1))))
            for i, c in enumerate(caps))
        cuerpo.append('<nav epub:type="toc" aria-label="Índex">'
                      "<h2>Índex</h2><ol>%s</ol></nav>" % enlaces)
    for i, c in enumerate(caps):
        if pagina_blanca_entre_capitulos and i > 0 and formato == "papel":
            cuerpo.append('<div class="pagina-blanca" aria-hidden="true">'
                          "</div>")
        def _par_html(p):
            if _MARCA_IMAGEN.fullmatch(p.strip()):
                return '<p class="marca-imagen">%s</p>' % _esc(p.strip())
            return "<p>%s</p>" % _esc(p).replace("\n", "<br>")
        pars = "\n".join(_par_html(p) for p in _parrafos(c["texto"]))
        cuerpo.append(
            '<section class="capitulo" id="cap-%d">'
            '<h2 class="titulo-capitulo">%s</h2>%s</section>'
            % (i + 1, _esc(c["titulo"] or ("Capítol %d" % (i + 1))), pars))

    if formato == "papel":
        ancho, alto = _TAMANOS_PAPEL.get(tamano, _TAMANOS_PAPEL["6x9"])
        css = """
@page { size: %(ancho)s %(alto)s; margin: 2cm 1.8cm 2.2cm 1.8cm;
  @top-center { content: "%(titulo_css)s"; font-size: 9pt; color: #555; }
  @bottom-center { content: counter(page); font-size: 10pt; } }
body { font-family: Georgia, 'Times New Roman', serif; font-size: 11pt;
  line-height: 1.5; color: #111; max-width: %(ancho)s; margin: 0 auto;
  padding: 2cm 1.8cm; box-sizing: border-box; }
.capitulo { page-break-before: always; }
.capitulo:first-of-type { page-break-before: avoid; }
.titulo-capitulo { font-size: 16pt; text-align: center; margin: 18%% 0 2em;
  page-break-after: avoid; }
p { margin: 0; text-align: justify; text-indent: 1.2em;
  orphans: 2; widows: 2; }
.titulo-capitulo + p { text-indent: 0; }
.pagina-blanca { page-break-after: always; height: 1px; }
.portada-lectura { text-align: center; margin-top: 30%%; }
""" % {"ancho": ancho, "alto": alto, "titulo_css": _css_cadena(titulo)}
        fidelidad = {
            "fiel": ["Texto y orden de capítulos y párrafos",
                     "Títulos de capítulo", "Sangría de primera línea "
                     "(sin sangría tras título)"],
            "aproximado": [
                "Tamaño de página (%s) y márgenes: simulados con CSS; el "
                "navegador puede paginar distinto que la imprenta" % tamano,
                "Cabecera con el título y numeración: contadores CSS "
                "simulados, visibles al imprimir/exportar según navegador",
                "Saltos de página y páginas en blanco: aproximación, no "
                "la maqueta final de KDP",
                "Tipografía Georgia del sistema, no la fuente final"],
        }
    else:
        formato = "epub"
        css = """
body { font-family: Georgia, serif; font-size: 1.05em; line-height: 1.55;
  color: #111; max-width: 38em; margin: 0 auto; padding: 1em; }
nav ol { line-height: 1.9; }
.capitulo { margin-top: 3em; }
.titulo-capitulo { font-size: 1.4em; text-align: center; margin: 1.5em 0; }
p { margin: 0 0 0.6em; text-align: justify; text-indent: 1.2em; }
.titulo-capitulo + p { text-indent: 0; }
@media (max-width: 480px) { body { font-size: 1em; padding: 0.7em; } }
"""
        fidelidad = {
            "fiel": ["Flujo de texto adaptable (reflow) como en un lector "
                     "EPUB", "Índice navegable con anclas a cada capítulo",
                     "Texto y orden de capítulos y párrafos"],
            "aproximado": [
                "Tamaño de letra y márgenes reales: los decide el lector/"
                "KDP, aquí solo se simula un ancho cómodo",
                "Comportamiento en pantalla pequeña: media query de "
                "ejemplo, no el lector concreto del comprador",
                "No se promete identidad con KDP sin comprobar el EPUB "
                "generado con su herramienta"],
        }

    doc = ("<!DOCTYPE html>\n<html lang=\"%s\"><head><meta charset=\"utf-8\">"
           "<meta name=\"viewport\" content=\"width=device-width, "
           "initial-scale=1\"><title>%s</title><style>%s</style></head>"
           "<body><div class=\"portada-lectura\"><h1>%s</h1>"
           "<p class=\"autor\">%s</p></div>%s</body></html>"
           % (idioma, _esc(titulo), css, _esc(titulo), _esc(autor),
              "\n".join(cuerpo)))
    return {"formato": formato, "html": doc, "avisos": avisos,
            "fidelidad": fidelidad,
            "capitulos": len(caps),
            "palabras": sum(len(_palabras(c["texto"])) for c in caps)}


# ── EPUB real (para KDP/lectores) ───────────────────────────────────────────

def generar_epub(libro, portada_png=None):
    """EPUB 3 válido construido con zipfile: mimetype primero sin comprimir,
    container.xml, OPF con manifest/spine, nav navegable y un XHTML por
    capítulo. Portada opcional (bytes PNG de generar_portada)."""
    idioma = _idioma(libro)
    caps = _capitulos(libro)
    titulo = str(libro.get("titulo") or "Sense títol")
    autor = str(libro.get("autor") or "")
    base_uid = re.sub(r"[^a-z0-9]+", "-", titulo.lower()).strip("-") or "libro"
    huella = hashlib.sha256((titulo + "\0" + autor).encode("utf-8")).hexdigest()[:12]
    uid = "urn:libraryds:%s-%s" % (base_uid, huella)

    def xhtml(tit, cuerpo):
        return ('<?xml version="1.0" encoding="utf-8"?>\n'
                '<html xmlns="http://www.w3.org/1999/xhtml" '
                'xmlns:epub="http://www.idpf.org/2007/ops" lang="%s">'
                "<head><title>%s</title>"
                '<link rel="stylesheet" type="text/css" href="estilo.css"/>'
                "</head><body>%s</body></html>"
                % (idioma, _esc(tit), cuerpo))

    items, spine, nav_items = [], [], []
    ficheros = {}
    if portada_png:
        ficheros["OEBPS/portada.png"] = portada_png
        items.append('<item id="portada-img" href="portada.png" '
                     'media-type="image/png" properties="cover-image"/>')
        ficheros["OEBPS/portada.xhtml"] = xhtml(
            titulo, '<div style="text-align:center">'
                    '<img src="portada.png" alt="%s" '
                    'style="max-width:100%%"/></div>' % _esc(titulo))
        items.append('<item id="portada" href="portada.xhtml" '
                     'media-type="application/xhtml+xml"/>')
        spine.append('<itemref idref="portada"/>')
    for i, c in enumerate(caps):
        nombre = "cap-%03d.xhtml" % (i + 1)
        def _par_epub(p):
            marca = _MARCA_IMAGEN.fullmatch(p.strip())
            if marca:
                # No fingir imagen: párrafo explícito de hueco pendiente.
                return '<p class="marca-imagen">%s</p>' % _esc(p.strip())
            return "<p>%s</p>" % _esc(p).replace("\n", "<br/>")
        pars = "".join(_par_epub(p) for p in _parrafos(c["texto"]))
        tit = c["titulo"] or ("Capítol %d" % (i + 1))
        ficheros["OEBPS/" + nombre] = xhtml(
            tit, "<h2>%s</h2>%s" % (_esc(tit), pars))
        items.append('<item id="cap%d" href="%s" '
                     'media-type="application/xhtml+xml"/>' % (i + 1, nombre))
        spine.append('<itemref idref="cap%d"/>' % (i + 1))
        nav_items.append('<li><a href="%s">%s</a></li>' % (nombre, _esc(tit)))
    ficheros["OEBPS/nav.xhtml"] = xhtml(
        "Índex", '<nav epub:type="toc"><h2>Índex</h2><ol>%s</ol></nav>'
        % "".join(nav_items))
    items.append('<item id="nav" href="nav.xhtml" '
                 'media-type="application/xhtml+xml" properties="nav"/>')
    ficheros["OEBPS/estilo.css"] = (
        "body{font-family:Georgia,serif;line-height:1.55}"
        "h2{text-align:center;margin:1.5em 0}"
        "p{margin:0;text-align:justify;text-indent:1.2em}"
        "h2+p{text-indent:0}")
    items.append('<item id="css" href="estilo.css" media-type="text/css"/>')
    opf = ('<?xml version="1.0" encoding="utf-8"?>\n'
           '<package xmlns="http://www.idpf.org/2007/opf" version="3.0" '
           'unique-identifier="uid"><metadata '
           'xmlns:dc="http://purl.org/dc/elements/1.1/">'
           '<dc:identifier id="uid">%s</dc:identifier>'
           "<dc:title>%s</dc:title>%s"
           "<dc:language>%s</dc:language>"
           '<meta property="dcterms:modified">%s</meta>'
           "</metadata><manifest>%s</manifest><spine>%s</spine></package>"
           % (uid, _esc(titulo),
              ("<dc:creator>%s</dc:creator>" % _esc(autor)) if autor else "",
              idioma,
              datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
              "".join(items), "".join(spine)))
    container = ('<?xml version="1.0" encoding="utf-8"?>\n'
                 '<container version="1.0" '
                 'xmlns="urn:oasis:names:tc:opendocument:xmlns:container">'
                 "<rootfiles><rootfile full-path=\"OEBPS/content.opf\" "
                 'media-type="application/oebps-package+xml"/>'
                 "</rootfiles></container>")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr(zipfile.ZipInfo("mimetype"),
                   "application/epub+zip", compress_type=zipfile.ZIP_STORED)
        z.writestr("META-INF/container.xml", container,
                   compress_type=zipfile.ZIP_DEFLATED)
        z.writestr("OEBPS/content.opf", opf,
                   compress_type=zipfile.ZIP_DEFLATED)
        for nombre, contenido in ficheros.items():
            z.writestr(nombre, contenido,
                       compress_type=zipfile.ZIP_DEFLATED)
    return {"epub_bytes": buf.getvalue(), "avisos": avisos_maquetacion(libro),
            "capitulos": len(caps), "con_portada": bool(portada_png),
            "nota": "EPUB 3 generado en local; antes de publicar en KDP, "
                    "compruébalo con su previsualizador: este módulo no "
                    "garantiza identidad de render."}


# ── Portada tipográfica/minimalista con PIL ─────────────────────────────────

_PALETAS = {
    "nit":     {"fondo": (18, 24, 38), "texto": (245, 240, 230),
                "acento": (212, 175, 55)},
    "paper":   {"fondo": (247, 243, 234), "texto": (30, 30, 30),
                "acento": (150, 40, 40)},
    "mar":     {"fondo": (14, 74, 92), "texto": (240, 248, 250),
                "acento": (240, 200, 90)},
    "bosc":    {"fondo": (28, 52, 36), "texto": (242, 245, 238),
                "acento": (200, 220, 160)},
    "minimal": {"fondo": (255, 255, 255), "texto": (17, 17, 17),
                "acento": (17, 17, 17)},
}
_TAMANOS_PORTADA = {"epub": (1600, 2560), "papel": (1800, 2700)}  # 6×9" 300dpi
_FUENTES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]
_FUENTES_TEXTO = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
]


def _luminancia(rgb):
    def canal(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = rgb
    return 0.2126 * canal(r) + 0.7152 * canal(g) + 0.0722 * canal(b)


def contraste_wcag(color_a, color_b):
    la, lb = _luminancia(color_a), _luminancia(color_b)
    mayor, menor = max(la, lb), min(la, lb)
    return round((mayor + 0.05) / (menor + 0.05), 2)


def _fuente(rutas, tamano):
    from PIL import ImageFont
    for ruta in rutas:
        try:
            return ImageFont.truetype(ruta, tamano), ruta
        except Exception:
            continue
    return ImageFont.load_default(), "PIL load_default (sin TTF del sistema)"


def _envolver(draw, texto, fuente, ancho_max):
    lineas, actual = [], ""
    for palabra in str(texto).split():
        prueba = (actual + " " + palabra).strip()
        if draw.textlength(prueba, font=fuente) <= ancho_max or not actual:
            actual = prueba
        else:
            lineas.append(actual)
            actual = palabra
    if actual:
        lineas.append(actual)
    return lineas


def generar_portada(titulo, autor, subtitulo=None, estilo="tipografica",
                    paleta="nit", destino="epub", paleta_personalizada=None):
    """Portada local con PIL. Devuelve PNG + miniatura + medidas + contraste
    + registro de derechos. Sin imágenes externas: fondo, formas y texto."""
    from PIL import Image, ImageDraw
    ancho, alto = _TAMANOS_PORTADA.get(destino, _TAMANOS_PORTADA["epub"])
    colores = dict(paleta_personalizada or _PALETAS.get(paleta,
                                                        _PALETAS["nit"]))
    # Paleta personalizada inválida: no petar ni pintar basura.
    for clave, defecto in _PALETAS["nit"].items():
        valor = colores.get(clave, defecto)
        try:
            rgb = tuple(max(0, min(255, int(c))) for c in valor)
            if len(rgb) != 3:
                raise ValueError
        except Exception:
            rgb = defecto
        colores[clave] = rgb
    avisos = []
    ratio = contraste_wcag(colores["texto"], colores["fondo"])
    if ratio < 4.5:
        # Corrección honesta: negro o blanco, el que más contraste dé.
        mejor = max([(0, 0, 0), (255, 255, 255)],
                    key=lambda c: contraste_wcag(c, colores["fondo"]))
        avisos.append("Contraste texto/fondo %.2f < 4.5 (WCAG AA): color "
                      "del texto corregido a %s." % (ratio, mejor))
        colores["texto"] = mejor
        ratio = contraste_wcag(colores["texto"], colores["fondo"])
    if destino == "papel":
        avisos.append("Papel 6×9\" a 300 dpi sin sangrado ni lomo/"
                      "contraportada: KDP pide sangrado (0.125\") y el "
                      "ancho del lomo según páginas; añadir antes de "
                      "imprimir.")

    img = Image.new("RGB", (ancho, alto), colores["fondo"])
    d = ImageDraw.Draw(img)
    margen = int(ancho * 0.09)          # zona segura
    util = ancho - 2 * margen
    acento = colores["acento"]

    if estilo == "minimalista":
        d.rectangle([margen, int(alto * 0.14), margen + int(ancho * 0.16),
                     int(alto * 0.14) + 10], fill=acento)
        y_titulo = int(alto * 0.20)
    else:  # tipografica: marco fino + círculo de acento, todo vector local
        d.rectangle([margen // 2, margen // 2, ancho - margen // 2,
                     alto - margen // 2], outline=acento, width=4)
        r = int(ancho * 0.055)
        cx, cy = ancho // 2, int(alto * 0.16)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=acento, width=6)
        y_titulo = int(alto * 0.27)

    # Título: mayor tamaño que quepa en la zona segura (máx. 4 líneas).
    fuente_titulo = ruta_fuente = None
    lineas = []
    for tamano in range(int(ancho * 0.115), 40, -8):
        f, ruta = _fuente(_FUENTES, tamano)
        lineas = _envolver(d, titulo, f, util)
        if len(lineas) <= 4 and all(
                d.textlength(l, font=f) <= util for l in lineas):
            fuente_titulo, ruta_fuente = f, ruta
            break
    if fuente_titulo is None:
        fuente_titulo, ruta_fuente = _fuente(_FUENTES, 48)
        lineas = _envolver(d, titulo, fuente_titulo, util)
        avisos.append("Título muy largo: reducido al mínimo; valora "
                      "acortarlo o usar subtítulo.")
    alto_linea = int(fuente_titulo.size * 1.18)
    y = y_titulo
    for linea in lineas:
        w = d.textlength(linea, font=fuente_titulo)
        d.text(((ancho - w) / 2, y), linea, font=fuente_titulo,
               fill=colores["texto"])
        y += alto_linea
    if subtitulo:
        tam_sub = int(ancho * 0.034)
        while tam_sub > 24:
            f_sub, _ = _fuente(_FUENTES_TEXTO, tam_sub)
            if len(_envolver(d, subtitulo, f_sub, util)) <= 3:
                break
            tam_sub -= 6
        f_sub, _ = _fuente(_FUENTES_TEXTO, tam_sub)
        y += int(alto * 0.02)
        for linea in _envolver(d, subtitulo, f_sub, util):
            w = d.textlength(linea, font=f_sub)
            d.text(((ancho - w) / 2, y), linea, font=f_sub,
                   fill=colores["texto"])
            y += int(f_sub.size * 1.3)
    # Autor abajo, dentro de la zona segura.
    autor_txt = str(autor or "").upper()
    tam_autor = int(ancho * 0.042)
    while tam_autor > 22:
        f_autor, _ = _fuente(_FUENTES_TEXTO, tam_autor)
        if d.textlength(autor_txt, font=f_autor) <= util:
            break
        tam_autor -= 6
    f_autor, _ = _fuente(_FUENTES_TEXTO, tam_autor)
    w = d.textlength(autor_txt, font=f_autor)
    if w > util:
        # Último recurso: envolver en dos líneas centradas, no recortar.
        lineas_autor = _envolver(d, autor_txt, f_autor, util)
        y_autor = alto - margen - int(f_autor.size * 1.35) * len(lineas_autor)
        for linea in lineas_autor:
            wl = d.textlength(linea, font=f_autor)
            d.text(((ancho - wl) / 2, y_autor), linea, font=f_autor,
                   fill=colores["texto"])
            y_autor += int(f_autor.size * 1.35)
        autor_txt = ""
    if autor_txt:
        d.text(((ancho - w) / 2, alto - margen - int(f_autor.size * 1.6)),
               autor_txt, font=f_autor, fill=colores["texto"])

    buf = io.BytesIO()
    img.save(buf, format="PNG", dpi=(300, 300))
    mini = img.resize((120, int(120 * alto / ancho)))
    buf_mini = io.BytesIO()
    mini.save(buf_mini, format="PNG")
    # Prueba de miniatura: altura estimada de la línea de título a 120 px.
    titulo_mini_px = round(alto_linea * 120 / ancho, 1)
    if titulo_mini_px < 7:
        avisos.append("En miniatura (120 px) la línea de título mide "
                      "≈%.1f px: puede no leerse en listados; acorta el "
                      "título." % titulo_mini_px)
    return {
        "png_bytes": buf.getvalue(),
        "miniatura_png_bytes": buf_mini.getvalue(),
        "medidas": {"ancho": ancho, "alto": alto, "destino": destino,
                    "zona_segura_px": margen,
                    "miniatura": [mini.width, mini.height],
                    "titulo_en_miniatura_px": titulo_mini_px},
        "contraste_texto_fondo": ratio,
        "paleta": {k: list(v) for k, v in colores.items()},
        "avisos": avisos,
        "registro_derechos": {
            "origen": "generada_localmente_con_PIL",
            "imagenes_externas": [],
            "fuente_tipografica": ruta_fuente,
            "nota": "Sin recursos de terceros: fondo, formas y texto "
                    "generados en local. La fuente es del sistema "
                    "(DejaVu/Liberation, licencias libres) si consta ruta.",
        },
    }


# ── Piezas del libro ────────────────────────────────────────────────────────

_PLANTILLAS = {
    "ca": {
        "prologo_autor": ("Pròleg de l'autor",
            "[Per què vas escriure aquest llibre? Una escena, una pregunta "
            "o una obsessió concreta, en 2-4 paràgrafs.]\n\n[Què hi trobarà "
            "el lector i què no: sense revelar el final.]\n\n[Agraïment "
            "breu o comiat, si vols.]"),
        "carta_lectores": ("Carta als lectors",
            "Benvolgut lector, benvolguda lectora:\n\n[Què vols dir-li ara "
            "que ha acabat —o està a punt de començar— el llibre?]\n\n"
            "Gràcies per llegir-me.\n\n[El teu nom]"),
        "nota_autor": ("Nota de l'autor",
            "[Fets reals en què es basa, llicències que t'has pres, o què "
            "és ficció. Breu i clar.]"),
        "dedicatoria": ("Dedicatòria", "[Per a …, per …]"),
        "agradecimientos": ("Agraïments",
            "[Persones que t'han ajudat, en l'ordre que vulguis. Una "
            "frase per persona val més que una llista.]"),
        "biografia": ("Sobre l'autor",
            "[Nom] [viu a … / treballa de …]. [Obres anteriors, si n'hi "
            "ha.] [Una dada humana, no només currículum.]"),
        "epilogo": ("Epíleg",
            "[Només si el llibre el demana: què passa després, o nota "
            "sobre la continuació. Si no cal, esborra aquesta peça.]"),
    },
    "es": {
        "prologo_autor": ("Prólogo del autor",
            "[¿Por qué escribiste este libro? Una escena, una pregunta o "
            "una obsesión concreta, en 2-4 párrafos.]\n\n[Qué encontrará "
            "el lector y qué no: sin revelar el final.]\n\n[Agradecimiento "
            "breve o despedida, si quieres.]"),
        "carta_lectores": ("Carta a los lectores",
            "Querido lector, querida lectora:\n\n[¿Qué quieres decirle "
            "ahora que ha acabado —o está a punto de empezar— el "
            "libro?]\n\nGracias por leerme.\n\n[Tu nombre]"),
        "nota_autor": ("Nota del autor",
            "[Hechos reales en que se basa, licencias que te has tomado, "
            "o qué es ficción. Breve y claro.]"),
        "dedicatoria": ("Dedicatoria", "[Para …, por …]"),
        "agradecimientos": ("Agradecimientos",
            "[Personas que te han ayudado, en el orden que quieras. Una "
            "frase por persona vale más que una lista.]"),
        "biografia": ("Sobre el autor",
            "[Nombre] [vive en … / trabaja de …]. [Obras anteriores, si "
            "las hay.] [Un dato humano, no solo currículum.]"),
        "epilogo": ("Epílogo",
            "[Solo si el libro lo pide: qué pasa después, o nota sobre la "
            "continuación. Si no hace falta, borra esta pieza.]"),
    },
    "en": {
        "prologo_autor": ("Author's prologue",
            "[Why did you write this book? A scene, a question or a "
            "concrete obsession, in 2-4 paragraphs.]\n\n[What the reader "
            "will and will not find: without revealing the ending.]\n\n"
            "[A brief thanks or farewell, if you like.]"),
        "carta_lectores": ("Letter to readers",
            "Dear reader:\n\n[What do you want to tell them now that they "
            "have finished —or are about to start— the book?]\n\nThank "
            "you for reading me.\n\n[Your name]"),
        "nota_autor": ("Author's note",
            "[Real facts behind it, licences you took, or what is "
            "fiction. Brief and clear.]"),
        "dedicatoria": ("Dedication", "[For …, for …]"),
        "agradecimientos": ("Acknowledgements",
            "[People who helped you, in any order you like. One sentence "
            "per person beats a list.]"),
        "biografia": ("About the author",
            "[Name] [lives in … / works as …]. [Previous works, if any.] "
            "[One human detail, not just a CV.]"),
        "epilogo": ("Epilogue",
            "[Only if the book asks for it: what happens next, or a note "
            "on the sequel. If not needed, delete this piece.]"),
    },
}

_VACIAS = {"el", "la", "els", "les", "de", "del", "i", "que", "un", "una",
           "en", "a", "amb", "per", "es", "los", "las", "y", "con", "por",
           "the", "of", "and", "in", "to", "was", "with", "for", "se",
           "no", "al", "lo", "su", "le", "li", "hi", "ho"}


def _sinopsis_extractiva(libro, max_frases, max_palabras):
    """Frases literales del texto, puntuadas por frecuencia de palabras
    clave y posición temprana. Cada frase lleva su evidencia."""
    caps = _capitulos(libro)
    frases = []          # (capitulo, posicion, frase)
    frecuencia = {}
    for i, c in enumerate(caps):
        texto = _MARCA_IMAGEN.sub(" ", c["texto"])
        for j, f in enumerate(re.split(r"(?<=[.!?…])\s+", texto)):
            f = " ".join(f.split()).strip()
            if 5 <= len(_palabras(f)) <= 40:
                frases.append((i + 1, j, f))
                for p in set(_palabras(f.lower())):
                    if p not in _VACIAS and len(p) > 3:
                        frecuencia[p] = frecuencia.get(p, 0) + 1
    if not frases:
        return {"texto": "", "evidencia": [],
                "aviso": "No hay frases aprovechables (5-40 palabras) en "
                         "el texto: sinopsis no generada, no inventada."}
    puntuadas = []
    for cap, pos, f in frases:
        clave = sum(frecuencia.get(p, 0) for p in set(_palabras(f.lower()))
                    if p not in _VACIAS) / max(1, len(_palabras(f)))
        bonus = 1.5 if pos < 3 else 1.0     # arranque del capítulo
        puntuadas.append((clave * bonus, cap, pos, f))
    puntuadas.sort(key=lambda x: -x[0])
    elegidas, total = [], 0
    for _, cap, pos, f in puntuadas:
        if len(elegidas) >= max_frases or \
                total + len(_palabras(f)) > max_palabras:
            continue
        elegidas.append((cap, pos, f))
        total += len(_palabras(f))
    elegidas.sort()      # orden del libro, no de puntuación
    return {
        "texto": " ".join(f for _, _, f in elegidas),
        "evidencia": [{"frase": f, "capitulo": cap, "posicion_en_capitulo": pos}
                      for cap, pos, f in elegidas],
        "aviso": None,
    }


def piezas_libro(libro):
    """Todas las piezas editables, marcando plantilla vs. extractiva."""
    idioma = _idioma(libro)
    piezas = []
    for tipo, (titulo, texto) in _PLANTILLAS[idioma].items():
        piezas.append({
            "tipo": tipo, "titulo": titulo, "texto": texto,
            "origen": "plantilla_guiada", "editable": True,
            "tono": "personal, del autor",
            "extension_objetivo": "breve (ver guía entre corchetes)",
            "revela": "solo lo que el autor escriba; la plantilla no "
                      "afirma nada sobre el libro",
        })
    corta = _sinopsis_extractiva(libro, max_frases=3, max_palabras=70)
    larga = _sinopsis_extractiva(libro, max_frases=8, max_palabras=220)
    for tipo, titulo, sin in (
            ("sinopsis_corta", "Sinopsi curta" if idioma == "ca" else
             "Sinopsis corta" if idioma == "es" else "Short synopsis", corta),
            ("sinopsis_larga", "Sinopsi llarga" if idioma == "ca" else
             "Sinopsis larga" if idioma == "es" else "Long synopsis", larga)):
        piezas.append({
            "tipo": tipo, "titulo": titulo, "texto": sin["texto"],
            "origen": "extractiva_del_texto", "editable": True,
            "evidencia": sin["evidencia"], "aviso": sin["aviso"],
            "tono": "frases literales del manuscrito, sin reescribir",
            "extension_objetivo": "≈50 palabras" if tipo == "sinopsis_corta"
                                  else "≈150-200 palabras",
            "revela": "puede revelar de más si una frase elegida es clave: "
                      "revisar antes de publicar",
        })
    gancho = {"ca": "[Frase ganxo: la pregunta que el llibre respon.]",
              "es": "[Frase gancho: la pregunta que el libro responde.]",
              "en": "[Hook line: the question the book answers.]"}[idioma]
    piezas.append({
        "tipo": "contraportada",
        "titulo": {"ca": "Contraportada", "es": "Contraportada",
                   "en": "Back cover"}[idioma],
        "texto": (gancho + "\n\n" + corta["texto"]).strip(),
        "origen": "plantilla+extractiva", "editable": True,
        "evidencia": corta["evidencia"],
        "tono": "gancho del autor + sinopsis extractiva",
        "extension_objetivo": "≈80-120 palabras",
        "revela": "igual que la sinopsis corta: revisar",
    })
    return {"idioma": idioma, "piezas": piezas,
            "avisos": avisos_maquetacion(libro)}
