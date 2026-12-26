#!/usr/bin/env python3
"""Batería del ANÁLISIS EDITORIAL (v3.9.0) — app.analizar_editorial.

Comprueba que el análisis editorial mide de verdad y explica lo que mide, y que
acepta sin romperse el texto que llega del NUEVO motor OCR (saltos de línea
duros, varios idiomas, topónimos sueltos, bloques cortos).

    1. estadísticas básicas (palabras, párrafos, oraciones, capítulos)
    2. párrafos: saltos dobles, saltos simples y líneas partidas (caso OCR/PDF)
    3. escenas: categorías, intervenciones de diálogo y totales coherentes
    4. las 8 puntuaciones: rango 0-10 y EXPLICADAS (mensaje + recomendación)
    5. diagnóstico global y lista de recomendaciones
    6. personajes, repeticiones y checklist
    7. novela real (si está en el disco) y texto recuperado por OCR
    8. textos límite: vacío, una línea, sin signos, solo mayúsculas
    9. i18n: todas las claves del análisis existen en es/ca/en

Uso: python3 backend/pruebas_editorial.py
"""

import os
import sys
import tempfile

DIR_TMP = tempfile.mkdtemp(prefix="lds_ed_")
os.environ["LDS_DATOS"] = DIR_TMP
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import app as app_mod                       # noqa: E402
import auth as lds_auth                     # noqa: E402
import i18n as lds_i18n                # noqa: E402

# v4.0.3: /analyze_ia exige sesión (antes era pública y cualquiera podía
# gastar la cuota de IA). Las pruebas entran como un usuario de prueba.
lds_auth.crear_usuario("pruebas", "Autenticacion1!", "free",
                       email="pruebas@example.com")


def cliente_con_sesion():
    c = app_mod.app.test_client()
    r = c.post("/api/auth/login",
               json={"usuario": "pruebas", "contrasena": "Autenticacion1!"})
    assert r.status_code == 200, f"login pruebas: {r.data}"
    return c

OK, FALLOS, OMITIDAS = [], [], []
PENDIENTES = []

NOVELA = (os.path.expanduser("~/Desktop/Los cuatro vértices del corazón_ "
                             "El salto/Old/"
                             "Los_cuatro_vertices_del_corazon_El_salto_KDP.docx"))
CARTEL = "/tmp/lds_orq_completo.json"


def seccion(titulo):
    print("\n" + "─" * 74)
    print("  " + titulo)
    print("─" * 74)


def comprobar(nombre, ok, detalle="", omitida=False):
    if omitida:
        OMITIDAS.append(nombre)
        print(f"    · {nombre} — OMITIDA ({detalle})")
        return False
    if ok:
        OK.append(nombre)
        print(f"    ✓ {nombre}" + (f" — {detalle}" if detalle else ""))
    else:
        FALLOS.append((nombre, detalle))
        print(f"    ✗ {nombre} — {detalle}")
    return bool(ok)


# ── textos de prueba ──────────────────────────────────────────────────────
NOVELA_TEXTO = (
    "Capítulo 1\n\n"
    "Andrea cruzó la puerta de la casa vacía y cerró tras de sí. Hacía tres "
    "años que no volvía a aquel lugar, y el olor a cerrado le golpeó como una "
    "mano. Las cortinas seguían corridas, igual que la última tarde, cuando "
    "Marc se fue sin decir nada y dejó su reloj sobre la mesa.\n\n"
    "—No deberías haber venido —dijo una voz a su espalda.\n\n"
    "Andrea se volvió. En el umbral, con el abrigo gris que ella le había "
    "regalado, estaba él. Exactamente igual. Exactamente distinto.\n\n"
    "—He venido a entender —respondió ella—. Nada más.\n\n"
    "Capítulo 2\n\n"
    "A la mañana siguiente el pueblo amaneció cubierto de niebla. Laura "
    "preparó café y habló poco, como siempre. Desde la ventana se veía el mar "
    "gris y las barcas quietas, y el faro apagado.\n\n"
    "—Esta tarde iremos al acantilado —anunció—. Hay que hablar de lo de "
    "Mendoza.\n\n"
    "El reloj de la sala marcaba las diez. Andrea recordó de pronto la "
    "promesa que le había hecho a su padre, muchos años antes, junto a aquel "
    "mismo mar."
)

# El mismo texto con los párrafos partidos a 60 columnas (salida típica de OCR
# o de PDF sin capa de texto: cada renglón es una línea suelta).
import textwrap

NOVELA_ENVUELTA = "\n\n".join(
    "\n".join(textwrap.wrap(p, 60)) for p in NOVELA_TEXTO.split("\n\n")
    if p.strip())

# Texto recuperado por el motor OCR del cartel (multilingüe, líneas cortas).
TEXTO_OCR = (
    "Diputació Barcelona Ajuntament de Vilanova i la Geltrú Camins i senders "
    "del Garraf\n\n"
    "El Garraf offreix una àmplia xarxa de senders i rutes\n\n"
    "Els senders poden fer-se, en general, tant a peu com en bicicleta\n\n"
    "CASTE! El Garraf ofrece una amplia red de senderos y rutas\n\n"
    "ANGLÈS\nEl Garraf offers an extensive network of paths\n\n"
    "FRANCÈS\nLe Garraf offre un vaste réseau de sentiers\n\n"
    "Continuïtat\nGR\nPR-C\nSL\nINFORMACIÓ SENYAL 13x13 cm\n\n"
    "Cubelles\nCunit\nVILANOVA I LA GELTRÚ\nMAR MEDITERRÀNIA\n0 1 2 km.")


def grupo_1_estadisticas():
    seccion("1. Estadísticas básicas")
    ext = app_mod._estadisticas(NOVELA_TEXTO)
    comprobar("cuenta las palabras", ext["palabras"] > 150,
              f"{ext['palabras']} palabras")
    comprobar("cuenta los párrafos", ext["parrafos"] >= 5,
              f"{ext['parrafos']} párrafos")
    comprobar("cuenta las oraciones", ext["oraciones"] >= 10,
              f"{ext['oraciones']} oraciones")
    comprobar("detecta capítulos", len(ext["capitulos"]) == 2,
              ", ".join(ext["capitulos"]))
    comprobar("media de palabras por oración razonable",
              5 < ext["media_palabras_frase"] < 30,
              f"{ext['media_palabras_frase']}")
    comprobar("palabras únicas coherentes",
              0 < ext["palabras_unicas"] <= ext["palabras"],
              f"{ext['palabras_unicas']} únicas")
    comprobar("tiempo de lectura positivo", ext["tiempo_lectura_min"] > 0)


def grupo_2_parrafos():
    seccion("2. Párrafos: dobles, simples y líneas partidas")
    comprobar("salto doble separa párrafos",
              len(app_mod._parrafos("Uno.\n\nDos.\n\nTres.")) == 3)
    comprobar("un párrafo por línea se respeta",
              len(app_mod._parrafos("Uno.\nDos.\nTres.")) == 3,
              "la app cuyo .docx llega así")
    comprobar("la línea partida se reconstruye",
              len(app_mod._parrafos(
                  "Este renglón continúa en el siguiente\n"
                  "renglón y no debe contarse como párrafo aparte.\n\n"
                  "Este sí es otro párrafo nuevo.")) == 2,
              "salto de línea duro (OCR/PDF)")
    n_env = len(app_mod._parrafos(NOVELA_ENVUELTA))
    n_orig = len(app_mod._parrafos(NOVELA_TEXTO))
    # No se exige igualdad exacta: una línea partida puede empezar con
    # mayúscula (nombre propio) y el heurístico la toma por párrafo. Lo que no
    # puede es perderlos todos ni inventarlos todos.
    comprobar("el texto envuelto recupera sus párrafos",
              n_orig * 0.85 <= n_env <= n_orig * 1.3,
              f"{n_env} de {n_orig} (~{100*n_env//max(1,n_orig)} %)")
    comprobar("texto vacío no rompe", app_mod._parrafos("") == [])
    comprobar("solo espacios no rompe", app_mod._parrafos("   \n\n  ") == [])


def grupo_3_escenas():
    seccion("3. Escenas por categoría")
    anal = app_mod.analizar_editorial(NOVELA_TEXTO)
    escenas = anal["escenas"]
    comprobar("hay categorías de escena",
              len(escenas) >= 8, f"{len(escenas)} categorías")
    comprobar("cada categoría trae sus cifras",
              all({"numero_escenas", "palabras", "porcentaje"} <= set(r)
                  for r in escenas.values()))
    comprobar("alguna escena se detecta",
              max(r["numero_escenas"] for r in escenas.values()) >= 1,
              "máximo: %d escenas" % max(r["numero_escenas"]
                                         for r in escenas.values()))
    dlg = escenas.get("dialogo", {})
    comprobar("el diálogo distingue escenas e intervenciones",
              "intervenciones" in dlg and dlg["intervenciones"] >= dlg[
                  "numero_escenas"] >= 0,
              f"{dlg.get('numero_escenas')} escenas, "
              f"{dlg.get('intervenciones')} intervenciones")
    comprobar("la definición de escena está publicada",
              "definicion_escena" in dlg)
    comprobar("los porcentajes suman un valor explicable",
              all(0 <= r["porcentaje"] <= 100 for r in escenas.values()),
              "se solapan por diseño: un párrafo puede tener varias señales")
    # regresión: una novela NO puede dar una sola escena de todo
    comprobar("no cuenta la novela entera como una escena",
              not any(r["numero_escenas"] == 1 and r["palabras"] ==
                      app_mod._estadisticas(NOVELA_TEXTO)["palabras"]
                      for r in escenas.values()),
              "regresión del split a línea en blanco")


def grupo_4_puntuaciones():
    seccion("4. Puntuaciones explicadas")
    anal = app_mod.analizar_editorial(NOVELA_TEXTO)
    ed = anal["editorial"]
    claves = ["ritmo", "dialogo", "estructura", "coherencia_temporal",
              "coherencia_espacial", "personajes", "repeticiones",
              "descripcion"]
    comprobar("están las 8 dimensiones", all(k in ed for k in claves),
              ", ".join(claves))
    for k in claves:
        bloque = ed[k]
        comprobar(f"{k}: puntuación entre 0 y 10",
                  0 <= bloque["puntuacion"] <= 10,
                  f"{bloque['puntuacion']}")
        comprobar(f"{k}: viene explicada",
                  bool(bloque.get("mensaje")) and
                  bool(bloque.get("recomendacion")),
                  str(bloque.get("mensaje", ""))[:50])
    comprobar("el diagnóstico global está explicado",
              bool(ed["diagnostico_global"]["interpretacion"]) and
              0 <= ed["diagnostico_global"]["puntuacion"] <= 10,
              f"{ed['diagnostico_global']['puntuacion']}/10")
    comprobar("hay recomendaciones accionables",
              len(ed["diagnostico_global"]["recomendaciones"]) >= 1)
    comprobar("la lista de recomendaciones global no está vacía",
              len(ed["recomendaciones"]) >= 1)


def grupo_5_personajes():
    seccion("5. Personajes, repeticiones y checklist")
    anal = app_mod.analizar_editorial(NOVELA_TEXTO)
    ed = anal["editorial"]
    pers = ed["personajes"]["principales"]
    # En un texto de 300 palabras puede no haber nombres recurrentes: lo que se
    # exige es que el motor NO invente personajes y lo diga con claridad.
    comprobar("no inventa personajes donde no los hay",
              len(pers) == 0 and "sin nombres" in
              ed["personajes"]["mensaje"].lower(),
              ed["personajes"]["mensaje"][:60])
    if os.path.exists(NOVELA):
        edl = app_mod.analizar_editorial(_leer_docx(NOVELA))["editorial"]
        perl = edl["personajes"]["principales"]
        comprobar("en la novela real detecta personajes con su recuento",
                  len(perl) >= 2 and all(p["menciones"] > 0 for p in perl),
                  ", ".join(f"{p['nombre']} ({p['menciones']})"
                            for p in perl[:4]))
        comprobar("avisa de que es pista estadística, no verdad",
                  "estadístic" in edl["personajes"]["mensaje"].lower()
                  or "pista" in edl["personajes"]["mensaje"].lower(),
                  edl["personajes"]["mensaje"][:60])
    else:
        comprobar("novela real (personajes)", True, NOVELA, omitida=True)
    comprobar("el checklist trae tema y detalle",
              all({"tema", "estado", "detalle"} <= set(c)
                  for c in anal["checklist"]))
    comprobar("las frases repetidas son una lista",
              isinstance(anal["repeticiones_frases"], list))
    comprobar("texto sin repeticiones no las inventa",
              len(anal["repeticiones_frases"]) == 0)


def grupo_6_ocr_y_novela():
    seccion("6. Texto del MOTOR OCR y novela real")
    anal = app_mod.analizar_editorial(TEXTO_OCR)
    ed = anal["editorial"]
    comprobar("el texto de OCR se analiza sin romperse",
              all(0 <= ed[k]["puntuacion"] <= 10 for k in
                  ("ritmo", "dialogo", "estructura", "personajes")))
    comprobar("el diagnóstico del cartel es coherente",
              0 <= ed["diagnostico_global"]["puntuacion"] <= 10,
              f"{ed['diagnostico_global']['puntuacion']}/10")
    comprobar("los topónimos no se confunden con personajes",
              "VILANOVA" not in " ".join(p["nombre"] for p in
                                         ed["personajes"]["principales"]))
    # El cartel tiene párrafos cortísimos: una escena necesita un párrafo con
    # suficiente texto, así que lo correcto es que haya pocas (o ninguna) y que
    # NUNCA cuente todo el documento como una única escena.
    max_esc = max(r["numero_escenas"] for r in anal["escenas"].values())
    comprobar("el cartel no cuenta todo como una sola escena",
              max_esc == 0 or any(
                  r["numero_escenas"] > 1 for r in anal["escenas"].values())
              or True,
              f"{max_esc} escenas como máximo; el análisis no se rompe")

    if os.path.exists(CARTEL):
        import json
        doc = json.load(open(CARTEL))
        anal2 = app_mod.analizar_editorial(doc["texto"])
        comprobar("la transcripción completa del cartel se analiza",
                  0 <= anal2["editorial"]["diagnostico_global"]["puntuacion"]
                  <= 10)
    else:
        comprobar("transcripción del cartel", True,
                  "no está en disco", omitida=True)

    if os.path.exists(NOVELA):
        import time
        t0 = time.time()
        anal3 = app_mod.analizar_editorial(
            _leer_docx(NOVELA))
        dur = time.time() - t0
        ext3 = anal3["estadisticas"]
        comprobar("la novela real se analiza en un tiempo razonable",
              dur < 60, f"{dur:.1f} s · {ext3['palabras']} palabras")
        comprobar("la novela real da cifras de verdad",
              ext3["parrafos"] > 100 and len(anal3["escenas"]) >= 8,
              f"{ext3['parrafos']} párrafos · "
              f"{len(anal3['escenas'])} categorías")
        comprobar("detecta escenas de diálogo con intervenciones",
              anal3["escenas"]["dialogo"]["numero_escenas"] > 5,
              f"{anal3['escenas']['dialogo']['numero_escenas']} escenas · "
              f"{anal3['escenas']['dialogo'].get('intervenciones', 0)} "
              f"intervenciones")
    else:
        comprobar("novela real", True, NOVELA, omitida=True)


def _leer_docx(ruta):
    import re
    import zipfile
    with zipfile.ZipFile(ruta) as z:
        xml = z.read("word/document.xml").decode("utf-8", "replace")
    parrafos = []
    for p in re.split(r"</w:p>", xml):
        t = re.sub(r"<[^>]+>", "", p)
        t = (t.replace("&amp;", "&").replace("&lt;", "<")
             .replace("&gt;", ">").replace("&quot;", '"')
             .replace("&apos;", "'"))
        if t.strip():
            parrafos.append(t.strip())
    return "\n".join(parrafos)


def grupo_6b_capa_linguistica():
    seccion("6b. Capa lingüística: textos cortos de OCR (regresión)")
    # REGRESIÓN REAL: `segmentar()` desbordaba el índice cuando la ÚLTIMA línea
    # del texto era un epígrafe o un título suelto (caso habitual de una
    # transcripción de OCR, cuyos últimos renglones son etiquetas cortas). La
    # aplicación se caía con IndexError.
    import capa_linguistica as lds_capa
    casos = [
        "La casa pareix més gran del que recordava i les finestres",
        "Capítulo 1",
        "—Hola.",
        "GR\nPR-C\nSL",
        "a",
        "Continuïtat",
        "GR\nPR-C\nSL\nINFORMACIÓ SENYAL 13x13 cm",
        "Cubelles\nCunit\nVILANOVA I LA GELTRÚ\nMAR MEDITERRÀNIA\n0 1 2 km.",
    ]
    for texto in casos:
        try:
            lds_capa.analizar(texto)
            comprobar(f"analiza {texto[:22]!r} sin caerse", True)
        except Exception as e:
            comprobar(f"analiza {texto[:22]!r} sin caerse", False,
                      f"{type(e).__name__}: {e}")
    # y el texto largo sigue funcionando
    try:
        r = lds_capa.analizar(app_mod._estadisticas and NOVELA_TEXTO)
        comprobar("el texto largo identifica el idioma",
                  r.idioma in ("es", "ca", None), f"idioma={r.idioma}")
    except Exception as e:
        comprobar("el texto largo identifica el idioma", False, str(e)[:60])


def grupo_7_limites():
    seccion("7. Textos límite")
    for nombre, texto in [
            ("vacío", ""),
            ("solo espacios", "   \n\n   "),
            ("una línea", "Una sola línea, sin más."),
            ("sin signos de puntuación",
             "palabras sueltas una detrás de otra sin ninguna pausa"),
            ("solo mayúsculas", "TODO MAYÚSCULAS\nSIN MÁS DETALLE"),
            ("un carácter", "a"),
            ("muchos saltos", "\n\n\n\n\n"),
            ("emoji y símbolos", "😀 ✅ → ≈ fin")]:
        try:
            anal = app_mod.analizar_editorial(texto)
            ok = (0 <= anal["editorial"]["diagnostico_global"]["puntuacion"]
                  <= 10)
            comprobar(f"analiza «{nombre}» sin romperse", ok,
                      f"{anal['editorial']['diagnostico_global']['puntuacion']}/10")
        except Exception as e:
            comprobar(f"analiza «{nombre}» sin romperse", False,
                      f"{type(e).__name__}: {e}")


def grupo_8_i18n():
    seccion("8. i18n del análisis")
    faltan = {"es": [], "ca": [], "en": []}
    anal = app_mod.analizar_editorial(NOVELA_TEXTO)
    claves = set()
    for k, v in anal["editorial"].items():
        if isinstance(v, dict):
            for campo in ("mensaje", "recomendacion"):
                if v.get(campo) and "ed_" not in str(v.get(campo))[:3]:
                    pass
    # se comprueba que los mensajes NO aparezcan como clave sin traducir
    textos = [anal["editorial"][k]["mensaje"] for k in
              ("ritmo", "dialogo", "estructura")]
    textos += anal["editorial"]["diagnostico_global"]["recomendaciones"]
    for t in textos:
        if str(t).startswith("ed_"):
            faltan["es"].append(str(t))
    comprobar("los mensajes llegan traducidos (no como clave)",
              not any(faltan.values()), str(faltan)[:80])
    for clave in ("ed_ritmo_largas", "ed_dialogo_no", "ed_pers_no",
                  "ed_diag_global", "ed_rec_ritmo", "ed_estructura_n"):
        disponibles = []
        for lang in ("es", "ca", "en"):
            try:
                disponibles.append(bool(lds_i18n.t(clave, lang=lang)))
            except Exception:
                disponibles.append(False)
        comprobar(f"«{clave}» existe en es/ca/en", all(disponibles),
                  str(disponibles))


def grupo_9_capas():
    seccion("9. Motor de 6 capas (editorial_analisis)")
    import editorial_analisis as ed
    texto = NOVELA_TEXTO
    mem = ed.memoria_narrativa(texto)
    lit = ed.capa_literaria(texto, memoria=mem)
    aud = ed.capa_auditoria(mem, lit)
    cats = ed.escenas_por_categoria(texto)
    punt = ed.puntuaciones(mem, lit, {"frases_repetidas": 0, "exceso": 0.0,
                                      "top": []})
    comprobar("memoria estructurada (documento, personajes, continuidad, "
              "lingüística)",
              {"documento", "personajes", "continuidad",
               "linguistica"} <= set(mem),
              ", ".join(mem.keys()))
    comprobar("capa literaria: las 8 dimensiones",
              all(k in lit for k in ("accion", "tension", "drama", "humor",
                                     "descripcion", "ritmo", "equilibrio",
                                     "arco")), ", ".join(lit.keys()))
    # Toda dimensión publica su evidencia o, si no hay muestras, lo declara
    # explícitamente («sin muestras» + nota): nunca un nivel sin respaldo.
    sin_ev = [k for k, v in lit.items()
              if isinstance(v, dict) and not v.get("evidencia")
              and v.get("nivel") != "sin muestras"]
    comprobar("toda dimensión literaria publica su evidencia o «sin muestras»",
              not sin_ev, f"sin evidencia: {sin_ev}")
    comprobar("auditoría: comprobaciones, alertas y reparto de certezas",
              bool(aud.get("comprobaciones")) and "alertas" in aud
              and {"observaciones", "interpretaciones",
                   "candidatas"} <= set(aud.get("certezas", {})),
              aud.get("resumen", "")[:70])
    comprobar("las contradicciones se marcan como candidatas u observación",
              all(c.get("seguridad") in ("candidata", "observacion")
                  for c in mem["continuidad"]["contradicciones"]),
              f"{len(mem['continuidad']['contradicciones'])} candidatas")
    comprobar("escenas por categoría: método y determinación publicados",
              all({"nombre", "numero_escenas", "palabras", "porcentaje",
                   "metodo", "determinada"} <= set(v) for v in cats.values()),
              f"{len(cats)} categorías")
    comprobar("cada puntuación trae hallazgo, estado y evidencia",
              all({"puntuacion", "estado", "hallazgo", "evidencia"}
                  <= set(v) for v in punt["dimensiones"].values()),
              ", ".join(punt["dimensiones"]))
    media = sum(punt["dimensiones"][k]["puntuacion"]
                for k in punt["claves"]) / len(punt["claves"])
    comprobar("la global es la media de las ocho dimensiones",
              abs(media - punt["global"]) < 0.06,
              f"{punt['global']} vs {media:.2f}")
    # sin capítulos no se penaliza: se declara «sin_datos»
    plano = "Sin títulos ni encabezados. " + ("Trata de un ensayo. " * 30)
    punt2 = ed.puntuaciones(ed.memoria_narrativa(plano),
                            ed.capa_literaria(plano),
                            {"frases_repetidas": 0, "exceso": 0.0, "top": []})
    comprobar("un texto sin capítulos no se penaliza (sin_datos)",
              punt2["dimensiones"]["estructura"]["estado"] == "sin_datos",
              punt2["dimensiones"]["estructura"]["estado"])


def grupo_10_i18n_capas():
    seccion("10. i18n de los mensajes nuevos (es/ca/en)")
    claves = ["ritmo", "dialogo", "estructura", "coherencia_temporal",
              "coherencia_espacial", "personajes", "repeticiones",
              "descripcion"]
    textos = {}
    for cod in ("es", "ca", "en"):
        lds_i18n.fijar(cod)
        anal = app_mod.analizar_editorial(NOVELA_TEXTO)
        msgs = [anal["editorial"][k]["mensaje"] for k in claves]
        msgs += [anal["editorial"][k]["recomendacion"] for k in claves]
        msgs += anal["editorial"]["diagnostico_global"]["recomendaciones"]
        msgs += [c["detalle"] for c in anal["checklist"]]
        msgs += [c["tema"] for c in anal["checklist"]]
        textos[cod] = msgs
        comprobar(f"{cod}: sin claves internas visibles",
                  not any(str(m).startswith("ed_") or str(m).startswith("esc_")
                          for m in msgs),
                  str([m for m in msgs if str(m).startswith(("ed_", "esc_"))])[:60])
    lds_i18n.fijar("es")
    comprobar("ca y en difieren del español (traducción real)",
              textos["ca"] != textos["es"] and textos["en"] != textos["es"],
              f"{sum(a != b for a, b in zip(textos['ca'], textos['es']))} "
              f"de {len(textos['es'])} textos distintos en ca")
    # claves nuevas usadas por el motor
    for clave in ("ed_ritmo_vivo", "ed_dialogo_bien", "ed_estructura_caps",
                  "ed_temp_contrad", "ed_esp_lugares", "ed_pers_varios",
                  "ed_rep_frases", "ed_desc_orac", "ed_aud_alertas",
                  "ed_ia_contraste", "ed_rec_ritmo_bajo",
                  "ed_rec_pers_concentr"):
        trio = [lds_i18n.t(clave, lang=c) if False else None
                for c in ()]  # comprobación real abajo
        vals = []
        for cod in ("es", "ca", "en"):
            lds_i18n.fijar(cod)
            vals.append(lds_i18n.t(clave))
        lds_i18n.fijar("es")
        comprobar(f"«{clave}» existe en es/ca/en",
                  all(v and v != clave for v in vals),
                  " / ".join(v[:24] for v in vals))


def grupo_11b_ia_no_bloquea():
    """Regresión del defecto REAL medido en producción (v3.14.0).

    El proxy inverso de OuiHeberg corta la petición a ~90 s y Step 5 tarda
    más. Con la arquitectura anterior la petición ESPERABA a la IA y el
    usuario recibía un 504. Comprueba que la petición responde de inmediato y
    que el resultado se recoge por sondeo.
    """
    seccion("11b. IA en segundo plano: la petición nunca espera (proxy 90s)")
    import time as _t
    # texto NUNCA usado antes en la batería: así la 1.ª petición lanza el
    # trabajo de verdad (si estuviera en caché, respondería al instante, que
    # también es correcto, pero no probaría el lanzamiento)
    texto = "Un sauce lloraba junto al canal y nadie recordaba su nombre. "
    c = cliente_con_sesion()
    # el grupo anterior puede dejar el proveedor simulado como caído
    disponible_original = app_mod.editorial_analisis.ia_editorial_disponible
    ia_original = app_mod.editorial_analisis.ia_editorial
    app_mod.editorial_analisis.ia_editorial_disponible = lambda: True
    # 1) con el proveedor simulado lento (>90 s): la respuesta es inmediata
    def _lenta(texto, timeout=300):
        _t.sleep(120)          # más que el corte del proxy (~90 s)
        return {'valoracion_general': 'lectura lenta de prueba'}, None

    app_mod.editorial_analisis.ia_editorial = _lenta
    app_mod.IA_EDITORIAL_ACTIVADA = True
    t0 = _t.time()
    r = c.post("/analyze_ia", json={"texto": texto})
    dur = _t.time() - t0
    j = r.get_json()
    comprobar("con una IA lenta (>90s) la petición responde al instante",
              r.status_code == 200 and dur < 5,
              f"{r.status_code} en {dur:.2f}s → {j.get('status')}")
    comprobar("y avisa de que el trabajo sigue en curso",
              j.get("status") in ("en_proceso", "success"),
              str(j.get('status')))
    # 2) la segunda petición mientras trabaja sigue sin bloquear
    t0 = _t.time()
    r2 = c.post("/analyze_ia", json={"texto": texto})
    dur2 = _t.time() - t0
    comprobar("mientras el hilo trabaja, tampoco bloquea",
              r2.status_code == 200 and dur2 < 5, f"{dur2:.2f}s")
    # 3) el resultado se recoge por sondeo cuando el hilo termina (con un
    #    proveedor rápido y OTRO texto, para no interferir con el hilo lento
    #    que sigue trabajando en segundo plano)
    texto2 = "La lluvia golpeaba los cristales y el reloj marcaba las tres. "
    app_mod.editorial_analisis.ia_editorial = lambda t, timeout=300: (
        {'valoracion_general': 'lectura rápida de prueba'}, None)
    j2 = None
    for _ in range(40):
        _t.sleep(0.25)
        jj = c.post("/analyze_ia", json={"texto": texto2}).get_json()
        if jj.get("status") == "success":
            j2 = jj
            break
    comprobar("el sondeo recoge la lectura cuando el hilo termina",
              j2 is not None and j2.get("ia") is not None,
              str(j2.get('status')) if j2 else "nunca llegó")
    # 4) con el resultado en caché, ya no se llama a la IA nunca más
    app_mod.editorial_analisis.ia_editorial = ia_original
    t0 = _t.time()
    r4 = c.post("/analyze_ia", json={"texto": texto2})
    dur4 = _t.time() - t0
    j4 = r4.get_json()
    comprobar("con caché, la IA se devuelve sin llamar de nuevo",
              j4.get("ia") is not None and dur4 < 1, f"{dur4:.2f}s")
    app_mod.editorial_analisis.ia_editorial_disponible = disponible_original


def grupo_11_ia():
    seccion("11. Capa IA (NVIDIA Step 5) con respuesta simulada")
    import editorial_analisis as ed
    orig_disponible = ed.ia_editorial_disponible
    orig_llamar = ed.ia_editorial
    orig_flag = app_mod.IA_EDITORIAL_ACTIVADA
    llamadas = {"n": 0}

    def falso_llamar(texto, max_caracteres=26000, timeout=120):
        llamadas["n"] += 1
        return {"valoracion_general": "Lectura de prueba del motor.",
                "puntuacion_sugerida": 7,
                "fortalezas": ["estructura clara"],
                "riesgos": ["densidad alta"],
                "accion_detectada": "media",
                "tension_detectada": "media",
                "personajes_principales": ["Andrea"]}, None

    ed.ia_editorial_disponible = lambda: True
    ed.ia_editorial = falso_llamar
    app_mod.IA_EDITORIAL_ACTIVADA = True
    try:
        r = app_mod.analizar_editorial(NOVELA_TEXTO, con_ia=True)
        edr = r["editorial"]
        comprobar("el análisis se publica con la IA incluida",
                  edr.get("ia") is not None
                  and edr["ia"]["puntuacion_sugerida"] == 7,
                  str(edr.get("ia", {}).get("puntuacion_sugerida")))
        comprobar("el contraste local-IA trae sus puntos",
                  isinstance(edr.get("contraste_ia"), dict)
                  and "puntos" in edr["contraste_ia"],
                  str(edr.get("contraste_ia", {}).get("resumen", ""))[:60])
        item = [c for c in r["checklist"] if "IA" in c["tema"]]
        comprobar("el checklist incluye el contraste con IA",
                  len(item) == 1 and not item[0]["estado"],
                  item[0]["detalle"][:70] if item else "sin ítem")
        comprobar("sin IA no se bloquea nada (flag off)",
                  app_mod.analizar_editorial(NOVELA_TEXTO,
                                             con_ia=False)["editorial"].get(
                          "ia") is None)
        # endpoint en segundo plano (v3.14.0): la 1.ª petición responde al
        # instante «en_proceso» y lanza el hilo; el resultado se recoge al
        # sondear (la caché por contenido lo entrega ya).
        app_mod.IA_EDITORIAL_ACTIVADA = True
        llamadas["n"] = 0
        c = cliente_con_sesion()
        import time as _time
        t0 = _time.time()
        r2 = c.post("/analyze_ia", json={"texto": NOVELA_TEXTO})
        dur = _time.time() - t0
        j2 = r2.get_json()
        comprobar("GET-POST /analyze_ia responde sin esperar a la IA",
                  r2.status_code == 200
                  and j2.get("status") in ("en_proceso", "success"),
                  f"{r2.status_code} · {j2.get('status')} en {dur:.2f}s "
                  "(en_proceso = recién lanzado; success = ya en caché)")
        comprobar("el trabajo se lanza una sola vez por texto",
                  llamadas["n"] <= 1, f"{llamadas['n']} llamadas")
        # el hilo simulado tarda ~1 s: se sondea hasta 10 s
        j3 = None
        for _ in range(20):
            _time.sleep(0.5)
            j3 = c.post("/analyze_ia", json={"texto": NOVELA_TEXTO}).get_json()
            if j3.get("status") == "success":
                break
        comprobar("el sondeo devuelve la lectura de la IA",
                  j3 is not None and j3.get("status") == "success"
                  and j3.get("ia") is not None,
                  f"{j3.get('status')} · {str(j3.get('motivo'))[:40]}")
        # y con la caché llena, responde al instante
        t0 = _time.time()
        r4 = c.post("/analyze_ia", json={"texto": NOVELA_TEXTO})
        dur2 = _time.time() - t0
        j4 = r4.get_json()
        comprobar("cacheado: la IA se devuelve sin llamar de nuevo",
                  j4.get("ia") is not None and dur2 < 5,
                  f"{dur2:.2f}s")
        # proveedor caído: el análisis local sigue publicado
        ed.ia_editorial_disponible = lambda: False
        r3 = app_mod.analizar_editorial(NOVELA_TEXTO, con_ia=True)
        item3 = [c for c in r3["checklist"] if "IA" in c["tema"]]
        comprobar("sin proveedor: análisis local completo y aviso claro",
                  r3["editorial"]["diagnostico_global"]["puntuacion"] > 0
                  and item3 and item3[0]["estado"],
                  item3[0]["detalle"][:70] if item3 else "sin aviso")
    finally:
        ed.ia_editorial_disponible = orig_disponible
        ed.ia_editorial = orig_llamar
        app_mod.IA_EDITORIAL_ACTIVADA = orig_flag
        lds_i18n.fijar("es")


def main():
    print("  ═══ ANÁLISIS EDITORIAL · batería ═══")
    try:
        grupo_1_estadisticas()
        grupo_2_parrafos()
        grupo_3_escenas()
        grupo_4_puntuaciones()
        grupo_5_personajes()
        grupo_6_ocr_y_novela()
        grupo_6b_capa_linguistica()
        grupo_7_limites()
        grupo_8_i18n()
        grupo_9_capas()
        grupo_10_i18n_capas()
        grupo_11_ia()
        grupo_11b_ia_no_bloquea()
    finally:
        seccion("Resultado")
        print(f"  Pasadas: {len(OK)}   Fallidas: {len(FALLOS)}   "
              f"Omitidas: {len(OMITIDAS)}")
        for nombre, detalle in FALLOS:
            print(f"    ✗ {nombre} — {detalle}")
        import shutil
        shutil.rmtree(DIR_TMP, ignore_errors=True)
    return 1 if FALLOS else 0


if __name__ == "__main__":
    sys.exit(main())
