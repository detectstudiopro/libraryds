#!/usr/bin/env python3
"""Pruebas v4.10 (corrección): interrogativa indirecta, apertura ¿/¡ y
aviso de léxico ausente.

Origen: docs/2026-12-22-PROVES-EPUB-REAL.md, arreglos 1, 9 y 10.
  1. La regla interrogativa indirecta generaba ~136 acentos falsos en
     una novela real («No dijo que…», «como un ladrón», «cuando
     estás»): disparaba con «no/se/sabe» a 1-2 palabras del candidato.
  9. La puntuación decía 0 errores con 9 preguntas y ~42 exclamaciones
     sin ¿/¡ de apertura: un «¿» en los 120 caracteres anteriores
     suprimía la detección.
 10. Sin léxico (backend/datos/ ausente en la copia local) la
     corrección degradaba en silencio y la UI diría «léxico {}».

Criterio: precisión > cobertura. Ninguna sugerencia mala; perder un
caso ambiguo («Ignoro que pasó» sin contexto inequívoco) es aceptable,
proponer «qué» donde va «que» no.

Solo importa correccion.py (sin Flask ni red): corre en local tal cual.
Uso: python3 backend/pruebas_v410_correccion.py
"""

import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import correccion as C                     # noqa: E402

OK, FALLOS = [], []


def comprobar(nombre, condicion, detalle=""):
    if condicion:
        OK.append(nombre)
        print("  ✓ %s" % nombre)
    else:
        FALLOS.append((nombre, detalle))
        print("  ✗ %s — %s" % (nombre, detalle))
    return bool(condicion)


def seccion(titulo):
    print("\n" + "─" * 74)
    print("  " + titulo)
    print("─" * 74)


def corregir(texto, idioma="es"):
    errores = C.corregir(texto, idioma)
    return errores, C.aplicar(texto, errores)[0]


def reglas(texto, idioma="es"):
    return [e["regla"] for e in C.corregir(texto, idioma)]


# ──────────────────────────────────────────────────────────────────────
# 1. Interrogativa indirecta: positivos reales
# ──────────────────────────────────────────────────────────────────────
def pruebas_interrogativa_positivos():
    seccion("1. Interrogativa indirecta · positivos reales")
    casos = [
        ("No se que quieres que haga con esto.",
         "No sé qué quieres que haga con esto."),
        ("No sé que quieres.", "No sé qué quieres."),
        ("Dime como lo hizo.", "Dime cómo lo hizo."),
        ("Preguntó cuando vendría.", "Preguntó cuándo vendría."),
        ("No sé donde está la salida.", "No sé dónde está la salida."),
        ("Dime donde vives ahora.", "Dime dónde vives ahora."),
        ("Preguntó quien vendría a cenar.",
         "Preguntó quién vendría a cenar."),
        ("No sé quien viene mañana.", "No sé quién viene mañana."),
        ("Dime cuanto cuesta el libro.", "Dime cuánto cuesta el libro."),
        ("No sé cual elegir de los dos.", "No sé cuál elegir de los dos."),
        ("No entiendo como pudo hacerlo.",
         "No entiendo cómo pudo hacerlo."),
        ("Entiende como funciona el motor.",
         "Entiende cómo funciona el motor."),
        ("No recuerdo cuando fue la fiesta.",
         "No recuerdo cuándo fue la fiesta."),
        ("Depende de como lo mires.", "Depende de cómo lo mires."),
        ("No sé con quien hablar de esto.",
         "No sé con quién hablar de esto."),
        ("Dime para que sirve esto.", "Dime para qué sirve esto."),
        ("No sé de que hablas exactamente.",
         "No sé de qué hablas exactamente."),
        ("Quiero saber que pasó ayer.", "Quiero saber qué pasó ayer."),
        ("Preguntó que pasó en la reunión.",
         "Preguntó qué pasó en la reunión."),
        ("Dime que hora es ahora.", "Dime qué hora es ahora."),
        ("No sé que hacer con esto.", "No sé qué hacer con esto."),
        ("No sabemos que decirle todavía.",
         "No sabemos qué decirle todavía."),
        ("Dime cuando quieres salir.", "Dime cuándo quieres salir."),
        ("Ya se que vendrá mañana.", "Ya sé que vendrá mañana."),
        ("No entiendo porqué actúa así.",
         "No entiendo por qué actúa así."),
    ]
    for texto, esperado in casos:
        _e, corregido = corregir(texto)
        comprobar("1 · «%s»" % texto[:44], corregido == esperado,
                  "motor: «%s»" % corregido)


# ──────────────────────────────────────────────────────────────────────
# 2. Interrogativa indirecta: negativos (cero sugerencias malas)
# ──────────────────────────────────────────────────────────────────────
def pruebas_interrogativa_negativos():
    seccion("2. Interrogativa indirecta · negativos sin falso positivo")
    casos = [
        # los falsos de la novela real
        "No dijo que vendría a la fiesta.",
        "Se coló como un ladrón en la casa.",
        "Sonríe cuando estás con nosotros.",
        "Cuando estás con nosotros, todo cambia.",
        "Quien sabe que vendrá mañana, que lo diga.",
        "Espero que solo sea un susto.",
        "No creo que solo sea eso.",
        "Claro que sí, vendré mañana.",
        "Dijo que no vendría; nadie le creyó.",
        # completivas y relativas normales
        "Sé que vendrá mañana temprano.",
        "Se quedó donde estaba, sin moverse.",
        "Recuerdo cuando era niño y jugaba aquí.",
        "Él lo sabe cuando lo ve con sus ojos.",
        "La casa donde vive es muy antigua.",
        "Cuanto más lo pienso, menos lo entiendo.",
        "Se comporta como siempre, sin prisa.",
        "Es importante saber que vendrá gente.",
        "Depende de que venga a tiempo.",
        "La pregunta cuando llegó quedó sin respuesta.",
        # imperativo + subjuntivo: temporal/relativa, sin tilde
        "Dime cuando llegues a casa.",
        "Hazlo como quieras, sin prisa.",
        "Dime como quieras y lo apunto.",
        # límites de oración: el gobernante no cruza el punto
        "—Dime. Como quieras, lo hacemos.",
        "No. Que venga quien quiera.",
        # catalán dentro de un texto forzado a castellano: com/quan/on
        # no llevan tilde en catalán y no deben tocarse
        "No sé com ho va fer ahir.",
        "No sé quan vindrà en Joan.",
        "Digues-me com ho va fer.",
    ]
    for texto in casos:
        errores, corregido = corregir(texto)
        malas = [e for e in errores
                 if e["regla"] in ("interrogativa_indirecta",
                                   "interrogativa_directa", "se_se",
                                   "porque_por_que")]
        comprobar("2 · no marca «%s»" % texto[:44], not malas,
                  "; ".join("%s→%s" % (e["palabra"], e["reemplazo"])
                            for e in malas) + " · «%s»" % corregido)
    # En catalán e inglés la regla ni siquiera se ejecuta.
    comprobar("2 · tildes(ca) no inventa acentos castellanos",
              C.tildes("No sé com ho va fer ni quan vindrà.", "ca") == [])
    comprobar("2 · tildes(en) no inventa acentos castellanos",
              C.tildes("I do not know how he did it.", "en") == [])


# ──────────────────────────────────────────────────────────────────────
# 3. Directa sin apertura: ¿/¡ + tilde a la vez
# ──────────────────────────────────────────────────────────────────────
def pruebas_directa():
    seccion("3. Interrogativa/exclamativa directa sin apertura")
    casos = [
        ("Como estas?", "¿Cómo estás?"),
        ("Que quieres?", "¿Qué quieres?"),
        ("Quien viene a cenar?", "¿Quién viene a cenar?"),
        ("Cuando llega el tren?", "¿Cuándo llega el tren?"),
        ("Donde está la salida?", "¿Dónde está la salida?"),
        ("Cuanto cuesta el libro?", "¿Cuánto cuesta el libro?"),
        ("Cual prefieres de los dos?", "¿Cuál prefieres de los dos?"),
        ("Cuanto tiempo sin verte!", "¡Cuánto tiempo sin verte!"),
        ("Como te quiero!", "¡Cómo te quiero!"),
        ("¿Como estas después de tanto tiempo?",
         "¿Cómo estás después de tanto tiempo?"),
    ]
    for texto, esperado in casos:
        _e, corregido = corregir(texto)
        comprobar("3 · «%s»" % texto[:44], corregido == esperado,
                  "motor: «%s»" % corregido)
    # Sin tilde: subjuntivo, comparativo, completivo fragmentario.
    for texto in ("Que venga yo?", "Como un niño?",
                  "Cuando llegues me avisas?"):
        malas = [e for e in C.corregir(texto, "es")
                 if e["regla"] == "interrogativa_directa"]
        comprobar("3 · sin tilde en «%s»" % texto, not malas,
                  str([(e["palabra"], e["reemplazo"]) for e in malas]))


# ──────────────────────────────────────────────────────────────────────
# 4. Apertura ¿/¡: positivos con inserción en el sitio exacto
# ──────────────────────────────────────────────────────────────────────
def pruebas_apertura_positivos():
    seccion("4. Apertura ¿/¡ · positivos (diálogo, citas, ensayo)")
    casos = [
        ("Pero te quiero!", "¡Pero te quiero!"),
        ("Trajiste el documento que te pedí ayer?",
         "¿Trajiste el documento que te pedí ayer?"),
        ("—Claro que sí!", "—¡Claro que sí!"),
        ("—Claro —dijo— que sí!", "—¡Claro —dijo— que sí!"),
        ("Sonrió. Claro que sí! —dijo.",
         "Sonrió. ¡Claro que sí! —dijo."),
        ("Le gritó: ven aquí!", "Le gritó: ¡ven aquí!"),
        ("Dijo: «ven aquí!»", "Dijo: «¡ven aquí!»"),
        ("Vino tarde; qué sorpresa!", "Vino tarde; ¡qué sorpresa!"),
        ("El Sr. Pérez viene mañana?", "¿El Sr. Pérez viene mañana?"),
        # la pregunta anterior bien abierta ya no suprime la siguiente
        ("¿Seguro que viene? Y mañana?",
         "¿Seguro que viene? ¿Y mañana?"),
        ("—¿Vienes? No lo sé. Y tú qué quieres?",
         "—¿Vienes? No lo sé. ¿Y tú qué quieres?"),
        ("—¿Vienes mañana? —preguntó. Claro que sí!",
         "—¿Vienes mañana? —preguntó. ¡Claro que sí!"),
        # catalán: también abre (decisión de la tarea)
        ("Segur que vols venir?", "¿Segur que vols venir?"),
        ("Què vols fer demà?", "¿Què vols fer demà?"),
        ("Hola! Cuanto tiempo sin verte por aquí.",
         "¡Hola! ¡Cuánto tiempo sin verte por aquí."),
    ]
    for texto, esperado in casos:
        _e, corregido = corregir(texto)
        comprobar("4 · «%s»" % texto[:44], corregido == esperado,
                  "motor: «%s»" % corregido)


# ──────────────────────────────────────────────────────────────────────
# 5. Apertura ¿/¡: negativos (otra lengua, ya abre, código)
# ──────────────────────────────────────────────────────────────────────
def pruebas_apertura_negativos():
    seccion("5. Apertura ¿/¡ · negativos sin falso positivo")
    casos = [
        "—¿Puedo pasar? —preguntó ella desde el umbral.",
        "¿Vienes o te vas!",            # apertura ¿ con cierre !
        "¡Qué bien?",                   # apertura ¡ con cierre ?
        "«What are you doing here?» preguntó en inglés.",
        "Welcome to the show! The crowd went wild!",
        "Bonjour tout le monde! Comment allez-vous ?",
        "Grazie mille, arrivederci!",
        "Merci!",
        "Stop!",
        "La presentadora gritó: Welcome to the show! "
        "Y el público aplaudió.",
        "Preguntó en francés: «Comment allez-vous ?» "
        "y nadie respondió.",
        "El anuncio decía Welcome to the show! en letras enormes.",
        "Welcome to the show, señoras y señores!",
    ]
    for texto in casos:
        malas = [e for e in C.corregir(texto, "es")
                 if e["regla"].startswith("apertura_")]
        comprobar("5 · no marca «%s»" % texto[:44], not malas,
                  str([(e["regla"], e["offset"]) for e in malas]))
    # Documento en otra lengua: puntuación no marca apertura.
    comprobar("5 · puntuacion(en) sin apertura",
              not [e for e in C.puntuacion(
                  "What are you doing here? Welcome!", "en")
                   if e["regla"].startswith("apertura_")])
    comprobar("5 · puntuacion(fr) sin apertura",
              not [e for e in C.puntuacion(
                  "Comment allez-vous ? Bonjour tout le monde!", "fr")
                   if e["regla"].startswith("apertura_")])
    # Nit 23/12: en català ¿/¡ són opcionals; marcar-ho era fals positiu.
    comprobar("5 · puntuacion(ca) NO marca apertura (opcional en ca)",
              not [e for e in C.puntuacion(
                  "Segur que vols venir?", "ca")
                   if e["regla"].startswith("apertura_")])


# ──────────────────────────────────────────────────────────────────────
# 6. Textos sintéticos completos: novela, ensayo, diálogo ca/en
# ──────────────────────────────────────────────────────────────────────
NOVELA = (
    "Andrea no dijo que vendría, pero Clara se coló como un ladrón "
    "por la puerta del gimnasio. Cuando estás con nosotros, todo "
    "parece más fácil, pensó. Quien sabe que el verano acabaría "
    "pronto guardó silencio. Espero que solo sea un susto, se "
    "repitió. No sé que quieres, le confesó al fin. Dime como lo "
    "hizo, pidió. Marc preguntó cuando vendría la entrenadora. "
    "—Claro que sí! —respondió Clara. —Seguro que esto es lo que "
    "quieres? El cartel anunciaba Welcome to the show! y debajo, en "
    "francés, Bonjour tout le monde! Pero te quiero! gritó alguien "
    "desde la grada."
)
ENSAYO = (
    "El ensayo sostiene que la memoria no es un archivo. No se sabe "
    "como se forma un recuerdo ni se sabe cuando se pierde. Depende "
    "de como se mire: quien sabe que vendrá después no siempre "
    "acierta. Como señala la autora, cuando el texto se cierra, la "
    "pregunta queda abierta. ¿Acaso importa? Importa, y mucho!"
)
CATALA = (
    "La Marta va preguntar quan vindria en Joan. No sé com ho va fer "
    "ni on va anar. Segur que vols venir? Què vols fer demà? "
    "—I tant! —va respondre."
)
ENGLISH = (
    "The house seemed bigger than she remembered. What are you "
    "doing here? Welcome to the show! She did not know where the "
    "keys were."
)


def pruebas_textos():
    seccion("6. Novela / ensayo / catalán / inglés sintéticos")
    r = reglas(NOVELA)
    comprobar("6 · novela: 3 interrogativas indirectas reales",
              r.count("interrogativa_indirecta") == 3, str(r))
    comprobar("6 · novela: 3 aperturas (diálogo sí, anuncio no)",
              r.count("apertura_interrogacion") == 1
              and r.count("apertura_exclamacion") == 2, str(r))
    r = reglas(ENSAYO)
    comprobar("6 · ensayo: cómo/cuándo/cómo indirectos, nada más",
              r.count("interrogativa_indirecta") == 3, str(r))
    comprobar("6 · ensayo: 1 apertura de exclamación",
              r.count("apertura_exclamacion") == 1
              and r.count("apertura_interrogacion") == 0, str(r))
    res_ca = C.revisar(CATALA)
    reglas_ca = [e["regla"] for e in res_ca["errores"]]
    comprobar("6 · catalán detectado y sin acentos castellanos",
              res_ca["idioma"] == "ca"
              and "interrogativa_indirecta" not in reglas_ca,
              "idioma=%s reglas=%s" % (res_ca["idioma"], reglas_ca))
    comprobar("6 · catalán: sense apertures ¿/¡ (opcionals en ca)",
              reglas_ca.count("apertura_interrogacion") == 0
              and reglas_ca.count("apertura_exclamacion") == 0,
              str(reglas_ca))
    res_en = C.revisar(ENGLISH)
    reglas_en = [e["regla"] for e in res_en["errores"]]
    comprobar("6 · inglés: sin apertura ni reglas del español",
              res_en["idioma"] == "en"
              and not [x for x in reglas_en
                       if x.startswith("apertura_")
                       or x == "interrogativa_indirecta"],
              "idioma=%s reglas=%s" % (res_en["idioma"], reglas_en))
    comprobar("6 · inglés: aviso de cobertura, sin aviso de léxico",
              bool(res_en.get("aviso_cobertura"))
              and res_en.get("aviso_lexico") is None
              and res_en.get("lexico_disponible") is None,
              str(res_en.get("avisos")))


# ──────────────────────────────────────────────────────────────────────
# 7. Léxico ausente/vacío: aviso estructurado visible
# ──────────────────────────────────────────────────────────────────────
def pruebas_lexico():
    seccion("7. Léxico ausente/vacío · aviso estructurado")
    texto = "Texto de prueba sin errores evidentes en esta frase larga."
    guardado = {i: C._LEXICO.get(i) for i in ("es", "ca")}
    C._LISTO.update(("es", "ca"))
    try:
        # Sin léxico: aviso claro, motores honestos, API intacta.
        C._LEXICO["es"] = {}
        C._CACHE_REVISION.clear()
        r = C.revisar(texto, "es")
        comprobar("7 · sin léxico: aviso_lexico visible",
                  bool(r.get("aviso_lexico"))
                  and "Corrección incompleta" in r["aviso_lexico"]
                  and "no garantiza" in r["aviso_lexico"],
                  str(r.get("aviso_lexico")))
        # Segona onada: a més de l'avís de lèxic hi pot haver el de
        # LanguageTool no disponible (degradació declarada en local).
        _av_lex = [a for a in (r.get("avisos") or [])
                   if a["codigo"] == "lexico_ausente"]
        comprobar("7 · sin léxico: avisos estructurados",
                  len(_av_lex) == 1
                  and _av_lex[0]["nivel"] == "aviso"
                  and _av_lex[0]["idioma"] == "es"
                  and _av_lex[0]["lexico_palabras"] == 0
                  and _av_lex[0]["motores_afectados"]
                  == ["ortografia"]
                  and _av_lex[0]["mensaje"] == r["aviso_lexico"],
                  str(r.get("avisos")))
        comprobar("7 · sin léxico: campos de estado",
                  r["lexico_disponible"] is False
                  and r["lexico_palabras"] == 0
                  and r["lexico_idioma"] == "es",
                  str({k: r.get(k) for k in ("lexico_disponible",
                                             "lexico_palabras",
                                             "lexico_idioma")}))
        comprobar("7 · sin léxico: motores no declaran léxico",
                  "lexico_es" not in r["motores"]
                  and "ortografia" not in r["motores"]
                  and "puntuacion" in r["motores"], str(r["motores"]))
        comprobar("7 · API anterior intacta",
                  all(k in r for k in ("errores", "texto_corregido",
                                       "cambios", "idioma",
                                       "confianza_idioma", "cobertura",
                                       "aviso_cobertura", "motores")))
        # Modo solo puntuación: el léxico no interviene, no se avisa.
        r_punt = C.revisar(texto, "es", modos=("puntuacion",))
        comprobar("7 · solo puntuación: sin aviso de léxico",
                  r_punt.get("aviso_lexico") is None
                  and r_punt.get("lexico_disponible") is None
                  and not [a for a in r_punt["avisos"]
                           if a["codigo"].startswith("lexico")],
                  str(r_punt.get("avisos")))
        # Léxico truncado: también avisa, con otro código.
        C._LEXICO["es"] = {"palabra%d" % i: 4.0 for i in range(10)}
        r_corto = C.revisar(texto, "es")
        comprobar("7 · léxico insuficiente (10 palabras) avisa",
                  r_corto["lexico_disponible"] is False
                  and any(a["codigo"] == "lexico_insuficiente"
                          for a in r_corto["avisos"]),
                  str(r_corto.get("avisos")))
        # Léxico presente: sin aviso y motores completos. Mismo texto
        # que antes: la caché no debe servir el resultado con aviso.
        C._LEXICO["es"] = {"palabra%d" % i: 4.0 for i in range(1500)}
        r_ok = C.revisar(texto, "es")
        comprobar("7 · con léxico: sin aviso (caché no sirve el viejo)",
                  r_ok.get("aviso_lexico") is None
                  and r_ok["lexico_disponible"] is True
                  and r_ok["lexico_palabras"] == 1500
                  and "lexico_es" in r_ok["motores"]
                  and "ortografia" in r_ok["motores"],
                  str(r_ok.get("avisos")))
        # Catalán sin léxico: aviso del léxico catalán.
        C._LEXICO["ca"] = {}
        C._CACHE_REVISION.clear()
        r_ca = C.revisar(CATALA)
        comprobar("7 · catalán sin léxico: aviso ca",
                  r_ca["idioma"] == "ca"
                  and r_ca["lexico_idioma"] == "ca"
                  and bool(r_ca.get("aviso_lexico"))
                  and "catalán" in r_ca["aviso_lexico"],
                  str(r_ca.get("avisos")))
        # estado_lexico público, para backend_usado de la interfaz.
        estado = C.estado_lexico("ca")
        comprobar("7 · estado_lexico(ca) contrato",
                  estado == {"idioma": "ca", "disponible": False,
                             "palabras": 0,
                             "motivo": estado["motivo"]}
                  and estado["motivo"] in ("ausente", "vacio"),
                  str(estado))
    finally:
        for idioma, valor in guardado.items():
            if valor is None:
                C._LEXICO.pop(idioma, None)
                C._LISTO.discard(idioma)
            else:
                C._LEXICO[idioma] = valor
        C._CACHE_REVISION.clear()


# ──────────────────────────────────────────────────────────────────────
# 8. Corpus existente: cero falsos positivos (precisión)
# ──────────────────────────────────────────────────────────────────────
def pruebas_corpus():
    seccion("8. Corpus de referencia · cero falsos positivos")
    from casos_correccion import CASOS
    from casos_correccion_extra import EXTRA
    for nombre, casos in (("base", CASOS), ("extra", EXTRA)):
        fp = vp = fn = ci = 0
        for caso in casos:
            r = C.revisar(caso["texto"])
            if caso["corregido"] is None:
                fp += len(r["errores"])
            else:
                if r["errores"]:
                    vp += 1
                else:
                    fn += 1
                if " ".join(r["texto_corregido"].split()) != \
                        " ".join(caso["corregido"].split()):
                    ci += 1
        print("    corpus %s: %d casos · VP %d · FP %d · FN %d · CI %d"
              " (FN/CI preexistentes sin léxico en local)"
              % (nombre, len(casos), vp, fp, fn, ci))
        comprobar("8 · corpus %s sin falsos positivos" % nombre, fp == 0,
                  "%d FP" % fp)


# ──────────────────────────────────────────────────────────────────────
# 9. Rendimiento con texto largo tipo novela
# ──────────────────────────────────────────────────────────────────────
def pruebas_rendimiento():
    seccion("9. Rendimiento (novela sintética repetida)")
    grande = "\n\n".join([NOVELA] * 300)
    t0 = time.time()
    errores = C.corregir(grande, "es")
    dur = time.time() - t0
    n_ind = sum(1 for e in errores
                if e["regla"] == "interrogativa_indirecta")
    n_ap = sum(1 for e in errores if e["regla"].startswith("apertura_"))
    print("    %d caracteres · %.2f s · indirectas %d · aperturas %d"
          % (len(grande), dur, n_ind, n_ap))
    comprobar("9 · cuentas escalan sin falsos (300×3 y 300×3)",
              n_ind == 900 and n_ap == 900,
              "indirectas=%d aperturas=%d" % (n_ind, n_ap))
    comprobar("9 · tiempo razonable", dur < 10, "%.2f s" % dur)


def main():
    pruebas_interrogativa_positivos()
    pruebas_interrogativa_negativos()
    pruebas_directa()
    pruebas_apertura_positivos()
    pruebas_apertura_negativos()
    pruebas_textos()
    pruebas_lexico()
    pruebas_corpus()
    pruebas_rendimiento()
    seccion("Resultado")
    print("  Pasadas: %d   Fallidas: %d" % (len(OK), len(FALLOS)))
    for nombre, detalle in FALLOS:
        print("    ✗ %s — %s" % (nombre, detalle))
    return 1 if FALLOS else 0


if __name__ == "__main__":
    sys.exit(main())
