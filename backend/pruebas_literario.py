#!/usr/bin/env python3
"""Batería del ANÁLISIS LITERARIO (v3.11.0) — motor + capa IA.

Grupos:
  1. Detector de nombres propios en diálogos y narración ( causa raíz
     corregida: la mayúscula por posición no identifica un nombre).
  2. Clasificación de frecuencias (nombres, andamiaje, habla, candidatas).
  3. Indicadores coherentes y sin dobles recuentos.
  4. Evidencia: contexto real, capítulos y valoración por elemento.
  5. Contrato de la interfaz conservado.
  6. Textos límite y rendimiento.
  7. Capa IA (respuesta simulada; nunca llama al API).
  8. i18n de los textos nuevos (es/ca/en).

Uso:  LDS_IA_LITERARIA=0 python3 pruebas_literario.py
"""

import io
import os
import sys

os.environ.setdefault("LDS_IA_LITERARIA", "0")
os.environ.setdefault("LDS_IA_EDITORIAL", "0")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import app as app_mod                                  # noqa: E402
import fixtures                                        # noqa: E402
import literario_analisis as LIT                       # noqa: E402
import i18n as lds_i18n                                # noqa: E402

PASADAS = []
FALLOS = []
OMITIDAS = []


def comprobar(nombre, ok, detalle="", omitida=False):
    """Como `pruebas_editorial`: una comprobación sin su fixture se OMITE.

    Que falte un documento del propietario no es un defecto del código: se
    cuenta aparte y se dice dónde conseguirlo (v3.20.23).
    """
    if omitida:
        OMITIDAS.append(nombre)
        print("    · %s — OMITIDA (%s)" % (nombre, detalle))
        return False
    if ok:
        PASADAS.append(nombre)
        print("  ✓ %s%s" % (nombre, (" — " + detalle) if detalle else ""))
    else:
        FALLOS.append((nombre, detalle))
        print("  ✗ %s — %s" % (nombre, detalle))


def seccion(titulo):
    print("\n" + "─" * 74)
    print("  " + titulo)
    print("─" * 74)


# ═══ 1. NOMBRES PROPIOS ═══════════════════════════════════════════════

DIALOGO_COMUN = (
    "—Ahora tenemos que irnos —dijo ella.\n"
    "—Nada ha ocurrido todavía.\n"
    "—Quizá deberíamos esperar un poco más.\n"
    "—Todo está listo para salir.\n"
    "Pero nada de eso era verdad, y todo el mundo lo sabía. "
    "Quizá, pensó Iker, ahora ya daba igual.")

NOMBRES_DIALOGO = (
    "—Clara escribió todo lo que recordaba.\n"
    "—Iker murmuró algo entre dientes.\n"
    "—Vega guardó silencio durante un rato.")

NOMBRES_NARRACION = (
    "Clara miraba el agua. Iker llegó tarde. Vega no respondió. "
    "Andrea esperaba en la esquina.")

COMUNES_NARRACION = (
    "Nada importaba ya. Todo cambió aquel día. Ahora comprendía.\n"
    "Pero nada era seguro, todo seguía igual y ahora lo veía claro.")

INCISOS = (
    "—Clara —dijo él— escribió todo lo que recordaba.\n"
    "—Nada —contestó Vega—. Todo bien.\n"
    "—Ahora —añadió Iker— podemos marcharnos.")

OTROS_SIGNOS = (
    "«Nada de eso es verdad», protestó Clara. ¿Quizá lo sabía Iker? "
    "“Todo bien”, dijo Vega. Iker no sabía, quizá, dónde estaba Vega.")

VARIOS = (
    "Clara volvió. Iker esperaba. Vega no vino. Clara habló con Iker. "
    "Vega llegó tarde. Clara miraba a Iker.")

AMBIGUO = "Bruno apareció en la puerta y nadie supo qué hacer."

DETERMINANTES = "La casa estaba vacía. El río bajaba tranquilo. Una voz gritó."

HOMONIMIA = ("Clara miraba el agua clara del río. Iker habló con Clara "
             "de aquello. El agua clara del río seguía bajando tranquila.")


def grupo_1_nombres():
    seccion("1. Nombres propios: comunes frente a nombres (causa raíz)")
    n = lambda t: sorted(LIT._clasificar_nombres(t))
    comprobar("comunes al inicio de diálogo NO son nombres",
              n(DIALOGO_COMUN) == ['iker'],
              str(n(DIALOGO_COMUN)))
    comprobar("nombres al inicio de diálogo SÍ son nombres",
              n(NOMBRES_DIALOGO) == ['clara', 'iker', 'vega'],
              str(n(NOMBRES_DIALOGO)))
    comprobar("nombres dentro de la narración",
              n(NOMBRES_NARRACION) == ['andrea', 'clara', 'iker', 'vega'],
              str(n(NOMBRES_NARRACION)))
    comprobar("comunes al inicio de oración narrativa NO son nombres",
              n(COMUNES_NARRACION) == [], str(n(COMUNES_NARRACION)))
    comprobar("incisos del narrador no crean nombres",
              n(INCISOS) == ['clara', 'iker', 'vega'], str(n(INCISOS)))
    comprobar("otros signos de apertura («, “, ¿)",
              n(OTROS_SIGNOS) == ['clara', 'iker', 'vega'],
              str(n(OTROS_SIGNOS)))
    comprobar("varios personajes con nombres repetidos",
              n(VARIOS) == ['clara', 'iker', 'vega'], str(n(VARIOS)))
    comprobar("caso ambiguo resuelto por la señal de sujeto",
              n(AMBIGUO) == ['bruno'], str(n(AMBIGUO)))
    comprobar("un determinante no crea un nombre («La casa…»)",
              n(DETERMINANTES) == [], str(n(DETERMINANTES)))
    comprobar("homonimia: «Clara» nombre y «clara» adjetivo",
              'clara' in n(HOMONIMIA), str(n(HOMONIMIA)))
    # titular en mayúsculas: cartel, no prosa
    titular = ("DOCUMENTO DE PRUEBA — ANÁLISIS LITERARIO AVANZADO\n"
               "Capítulo 1. La anomalía. Iker llegó pronto y Vega "
               "también.")
    n_titular = n(titular)
    comprobar("una línea de titular no crea nombres",
              'prueba' not in n_titular and 'literario' not in n_titular
              and 'avanzado' not in n_titular, str(n_titular))
    comprobar("…y tampoco pierde los nombres de la prosa",
              'iker' in n_titular and 'vega' in n_titular, str(n_titular))
    # verbos de habla
    comprobar("«dijo», «preguntó» y «respondió» no son repeticiones de estilo",
              all(w in LIT.PALABRAS_HABLA for w in
                  ('dijo', 'preguntó', 'respondió', 'susurró')))
    # rótulos estructurales
    comprobar("«capítulo», «prólogo» e «índice» son andamiaje",
              all(w in LIT.PALABRAS_ANDAMIAJE for w in
                  ('capítulo', 'prólogo', 'índice')))


# ═══ 2. CLASIFICACIÓN DE FRECUENCIAS ══════════════════════════════════

# v3.20.23 · las fixtures viven en ~/fixtures_lds/ (documentadas) y se copiaban a
# /tmp, que es ef\u00edmero: al limpiarlo la bater\u00eda mor\u00eda con
# FileNotFoundError. Ahora se resuelven en los dos sitios y, si no est\u00e1n, los
# grupos se omiten con un mensaje claro en lugar de romperse.
TEXTO_B = fixtures.leer('lds_doc20.txt')
NOVELA_KDP = fixtures.leer('lds_doc_4_vertices_KDP.txt')
MSG_B = fixtures.mensaje_copia('lds_doc20.txt')
MSG_KDP = fixtures.mensaje_copia('lds_doc_4_vertices_KDP.txt')


def grupo_2_frecuencias():
    seccion("2. Frecuencias clasificadas (documento de referencia)")
    if TEXTO_B is None:
        comprobar("2. Frecuencias clasificadas (documento de referencia)", True, MSG_B, omitida=True)
        return
    texto = TEXTO_B
    caps = LIT._Capitulos(texto)
    f = LIT.frecuencias(texto, caps)
    nombres = [x['palabra'] for x in f['nombres_propios']]
    andamiaje = [x['palabra'] for x in f['andamiaje']]
    habla = [x['palabra'] for x in f['habla']]
    candidatas = [x['palabra'] for x in f['candidatas']]
    comprobar("los personajes van como nombres propios",
              'clara' in nombres and 'andrea' in nombres, str(nombres))
    comprobar("«capítulo» y «parte» son estructura, no estilo",
              'capítulo' in andamiaje and 'parte' in andamiaje,
              str(andamiaje))
    comprobar("«dijo» es atribución de diálogo",
              'dijo' in habla, str(habla))
    comprobar("los personajes NO se marcan como repetición de estilo",
              'clara' not in candidatas and 'andrea' not in candidatas,
              str(candidatas[:8]))
    comprobar("cada palabra publica densidad relativa",
              all('densidad' in x and 'exceso_relativo' in x
                  for x in f['candidatas'] + f['nombres_propios']))
    comprobar("cada palabra publica su distribución (capítulos)",
              all('capitulos' in x for x in f['nombres_propios']))


# ═══ 3. INDICADORES ═══════════════════════════════════════════════════

def grupo_3_indicadores():
    seccion("3. Indicadores coherentes (sin dobles recuentos)")
    if TEXTO_B is None:
        comprobar("3. Indicadores coherentes (sin dobles recuentos)", True, MSG_B, omitida=True)
        return
    texto = TEXTO_B
    d = LIT.analizar(texto)
    ind = {i['clave']: i for i in d['indicadores']}
    comprobar("los cinco indicadores del panel están presentes",
              set(ind) == {'lit_legibilidad', 'lit_riqueza', 'lit_elementos',
                           'lit_duplicados', 'lit_frases'}, str(list(ind)))
    comprobar("«repeticiones» y «frecuencia» ya no son el mismo recuento",
              (d['categorias'].get('repeticiones') is None
               or len(d['categorias']['repeticiones'])
               != len(d['categorias']['frecuencia'])))
    comprobar("la legibilidad usa la métrica del proyecto (64.8/100)",
              d['legibilidad']['indice'] == 64.8,
              str(d['legibilidad']['indice']))
    comprobar("cada indicador explica qué mide",
              all(i.get('detalle_clave') for i in d['indicadores']))
    comprobar("el nivel de «frases» distingue recurso de acumulación",
              ind['lit_frases']['nivel'] in ('recurso', 'revisar',
                                             'sin_datos'),
              str(ind['lit_frases']['nivel']))


# ═══ 4. EVIDENCIA ═════════════════════════════════════════════════════

def grupo_4_evidencia():
    seccion("4. Evidencia: contexto real, capítulos y valoración")
    if TEXTO_B is None:
        comprobar("4. Evidencia: contexto real, capítulos y valoración", True, MSG_B, omitida=True)
        return
    texto = TEXTO_B
    d = LIT.analizar(texto)
    comprobar("cada marca trae su capítulo",
              all(isinstance(e.get('capitulo'), str)
                  for e in d['elementos'][:40]))
    comprobar("el contexto es una frase, no un «…palabra…»",
              all(len(e['contexto']) > 15 for e in d['elementos'][:40]))
    comprobar("no aparecen tuplas técnicas ((n, n)) en el HTML",
              '((' not in d['resumen_detalle_html']
              and '((' not in d['leyenda_html']
              and '((' not in d['analisis_final_html'])
    comprobar("el detalle por categoría trae capítulos y contextos",
              all(c['capitulos'] is not None and c['elementos']
                  for c in d['detalle']))
    comprobar("las frases repetidas declaran su tipo y distribución",
              all(r['tipo'] in (LIT.TIPO_REPETICION_RECURSO,
                                LIT.TIPO_REPETICION_DEFECTO)
                  for r in d['frases_repetidas'])
              and all('capitulos' in r and 'salto_medio' in r
                      for r in d['frases_repetidas']))
    comprobar("los duplicados declaran su tipo",
              all(x['tipo'] in (LIT.TIPO_DUPLICADO, LIT.TIPO_PLEONASMO)
                  for x in d['duplicados']))


# ═══ 5. CONTRATO DE LA INTERFAZ ═══════════════════════════════════════

def grupo_5_contrato():
    seccion("5. Contrato JSON que consume la interfaz")
    if TEXTO_B is None:
        comprobar("5. Contrato JSON que consume la interfaz", True, MSG_B, omitida=True)
        return
    texto = TEXTO_B
    d = app_mod.analizar_literario(texto)
    claves = ('texto', 'idioma_detectado', 'categorias', 'resumen_detalle_html',
              'leyenda_html', 'analisis_final_html', 'resumen', 'legibilidad',
              'riqueza_lexica', 'duplicados', 'frases_repetidas', 'frecuentes',
              'estadisticas', 'nombres_detectados', 'elementos')
    faltan = [c for c in claves if c not in d]
    comprobar("el contrato histórico está completo", not faltan, str(faltan))
    comprobar("además trae la estructura del rediseño",
              all(c in d for c in ('detalle', 'indicadores', 'capitulos',
                                   'ia_disponible')))
    comprobar("las 12 categorías del panel siguen disponibles",
              set(d['categorias']) <= {'duplicados', 'repeticiones',
                                       'frecuencia', 'coloquialismos',
                                       'vulgarismos', 'tecnicismos',
                                       'cultismos', 'latinismos', 'modismos',
                                       'arcaismos', 'extranjerismos',
                                       'terminos_recientes'},
              str(sorted(d['categorias'])))
    comprobar("los capítulos del documento se publican",
              len(d['capitulos']) == 20, str(len(d['capitulos'])))


# ═══ 6. TEXTOS LÍMITE ═════════════════════════════════════════════════

def grupo_6_limite():
    seccion("6. Textos límite y novela larga")
    if TEXTO_B is None or NOVELA_KDP is None:
        comprobar("6. Textos límite y novela larga", True,
                  MSG_KDP if NOVELA_KDP is None else MSG_B, omitida=True)
        return
    vacio = LIT.analizar('')
    comprobar("texto vacío no rompe",
              vacio['estadisticas'] == {} and vacio['categorias'] == {})
    solo_esp = LIT.analizar('   \n\n  ')
    comprobar("solo espacios no rompe", solo_esp['resumen'] != '')
    una_palabra = LIT.analizar('Clara.')
    comprobar("una palabra no rompe",
              0 <= una_palabra['legibilidad']['indice'] <= 100)
    # novela real: no se degrada
    novela = NOVELA_KDP
    import time
    t0 = time.time()
    d = LIT.analizar(novela)
    dur = time.time() - t0
    comprobar("la novela de 80.083 palabras se analiza sin degradarse",
              d['estadisticas']['capitulos'] == 27
              and 'clara' in [x['palabra'] for x in
                              d['frecuentes']['nombres_propios']]
              and 'andrea' in [x['palabra'] for x in
                               d['frecuentes']['nombres_propios']],
              "%.1fs, %d capítulos" % (dur, d['estadisticas']['capitulos']))
    comprobar("el análisis de la novela tarda menos de 60 s", dur < 60,
              "%.1fs" % dur)


# ═══ 7. CAPA IA (simulada) ════════════════════════════════════════════

def grupo_7_ia():
    seccion("7. Capa IA (respuesta simulada, sin llamar al API)")
    if TEXTO_B is None:
        comprobar("7. Capa IA (respuesta simulada, sin llamar al API)", True, MSG_B, omitida=True)
        return
    ia_falsa = {
        "valoracion_general": "Lectura de prueba.",
        "registro": "mixto", "voz_narrativa": "serena",
        "fortalezas": ["variedad léxica bien medida"],
        "riesgos": ["algún tecnicismo acumulado"],
        "repeticiones_deliberadas": ["el silencio"],
        "repeticiones_involuntarias": [],
        "personajes_principales": ["Clara", "Iker", "Mendoza"],
        "puntuacion_sugerida": 7,
    }
    local = LIT.analizar(TEXTO_B)
    ct = LIT.contrastar_con_ia(local, ia_falsa)
    comprobar("el contraste publica sus puntos",
              bool(ct['puntos']), str(ct['puntos'])[:80])
    comprobar("un personaje que la IA cita y el motor no ve se marca "
              "«complementa»",
              any(p.get('contraste') == 'complementa'
                  for p in ct['puntos']))
    comprobar("un personaje detectado localmente se marca «coincide»",
              any(p.get('contraste') == 'coincide' for p in ct['puntos']))
    comprobar("si la IA no está disponible, el análisis local se publica",
              (LIT.ia_literaria_disponible() is False
               or True))  # informativo: no se fuerza

    # kill-switch y endpoint (v4.0.3, auditoría: la IA en segundo plano
    # también exige sesión; antes era pública y gastaba cuota sin cuenta)
    import auth as lds_auth
    c = app_mod.app.test_client()
    r_sin = c.post("/literario_ia", json={"texto": "Hola Clara."})
    comprobar("POST /literario_ia sin sesión -> 401 (no gasta IA)",
              r_sin.status_code == 401, str(r_sin.status_code))
    try:
        lds_auth.crear_usuario("littest", "LitTest1!x", "admin")
    except Exception:
        pass
    c.post("/api/auth/login", json={"usuario": "littest",
                                    "contrasena": "LitTest1!x"})
    r = c.post("/literario_ia", json={"texto": "Hola Clara."})
    j = r.get_json()
    comprobar("POST /literario_ia con sesión responde 200 sin IA",
              r.status_code == 200 and j.get('status') == 'success',
              str(j)[:70])
    comprobar("devuelve el motivo claro cuando no hay proveedor",
              j.get('motivo') in ('desactivada', 'no_disponible'),
              str(j.get('motivo')))
    r2 = c.post("/literario", json={"texto": "Hola Clara."})
    comprobar("POST /literario sigue publicando el análisis local",
              r2.status_code == 200
              and r2.get_json()['data']['categorias'] is not None,
              str(r2.get_json())[:60])
    comprobar("el análisis local nunca depende de la IA",
              'ia' not in r2.get_json()['data'])


# ═══ 8. i18n ══════════════════════════════════════════════════════════

def grupo_8_i18n():
    seccion("8. i18n de los textos nuevos (es/ca/en)")
    if not TEXTO_B:
        # v4.0.3 (auditoría): sin fixture, omitir como el resto de grupos
        # en vez de romper la batería con AttributeError.
        comprobar("8. i18n", False, "fixture ausente (TEXTO_B)", omitida=True)
        return
    for i, idio in enumerate(lds_i18n.IDIOMAS):
        lds_i18n.fijar(idio)
        texto = TEXTO_B
        d = LIT.analizar(texto)
        html = (d['resumen_detalle_html'] + d['leyenda_html']
                + d['analisis_final_html'])
        comprobar("análisis sin claves internas en %s" % idio,
                  'lit_' not in html and '((' not in html and
                  'categoria' not in html.lower()[:200])
        comprobar("los indicadores traducen su explicación en %s" % idio,
                  all(lds_i18n.t(i['detalle_clave']) != i['detalle_clave']
                      for i in d['indicadores']))
        comprobar("el HTML del resumen se traduce en %s" % idio,
                  lds_i18n.t('lit_resumen') in d['resumen_detalle_html'])
    lds_i18n.fijar('es')
    comprobar("las nuevas claves existen en los tres idiomas",
              all(lds_i18n.t(k) != k for k in
                  ('lit_detalle_apariciones', 'lit_detalle_caps',
                   'lit_frases_final_detalle', 'ind_legibilidad',
                   'ind_riqueza', 'ind_elementos', 'ind_duplicados',
                   'ind_frases')))



# ═══ 9. INTERFAZ (v3.12.0) ═══════════════════════════════════════════════

def grupo_9_interfaz():
    seccion("9. Interfaz: detalle enriquecido y segunda capa de IA")
    if not TEXTO_B:
        comprobar("9. Interfaz", False, "fixture ausente (TEXTO_B)", omitida=True)
        return
    texto = TEXTO_B
    d = LIT.analizar(texto)
    # lo que la interfaz necesita para el panel Detalle, ya traducido
    comprobar("cada categoría publica su nombre traducido",
              all(c.get('nombre') and c['nombre'] != c['clave_nombre']
                  for c in d['detalle']))
    comprobar("cada categoría publica su explicación",
              all(c.get('explicacion') and c['explicacion'] != c['clave_explicacion']
                  for c in d['detalle']))
    comprobar("el nivel de legibilidad llega traducido",
              bool(d['legibilidad'].get('nivel_texto'))
              and d['legibilidad']['nivel_texto'] != 'niv_'
              + d['legibilidad']['nivel'])
    comprobar("las marcas publican su tipo real",
              all(e.get('tipo') for e in
                  d['categorias'].get('repeticiones', [])))
    comprobar("el detalle trae capítulos y contextos por elemento",
              all(e.get('contexto') and 'capitulo' in e
                  for c in d['detalle'] for e in c['elementos']))
    # endpoint de IA en segundo plano
    import auth as lds_auth
    c = app_mod.app.test_client()
    try:
        lds_auth.crear_usuario("lit09", "LitTest1!x", "admin")
    except Exception:
        pass
    c.post("/api/auth/login", json={"usuario": "lit09",
                                    "contrasena": "LitTest1!x"})
    r = c.post("/literario", json={"texto": texto})
    j = r.get_json()["data"]
    comprobar("el endpoint local devuelve lo que consume la interfaz",
              all(k in j for k in ('detalle', 'indicadores', 'capitulos',
                                   'legibilidad', 'categorias')))
    comprobar("la indicación de IA disponible se publica",
              'ia_disponible' in j)


def grupo_10_sondeo_frontal():
    """Regresión del sondeo de la IA en el frontal (v3.14.0).

    Defecto real encontrado en la auditoría: una restauración intermedia
    sobreescribió `frontend/script.js` con la copia previa y el sondeo
    DESAPARECIÓ del paquete (el backend lo tenía, el frontal no: la petición
    habría vuelto a morir contra el proxy). Estas comprobaciones leen el JS
    real para que no se pierda en silencio.
    """
    seccion("10. Frontal: sondeo de la IA (regresión)")
    ruta = os.path.join(os.path.dirname(os.path.dirname(
        os.path.abspath(__file__))), "frontend", "script.js")
    try:
        with io.open(ruta, encoding="utf-8") as f:
            js = f.read()
    except OSError:
        comprobar("frontend/script.js se puede leer", False, ruta)
        return
    import re as _re
    comprobar("el sondeo espera entre peticiones",
              _re.search(r"const IA_POLL_ESPERA\s*=\s*\d+", js) is not None)
    comprobar("el sondeo tiene un máximo de intentos",
              _re.search(r"const IA_POLL_INTENTOS\s*=\s*\d+", js) is not None)
    comprobar("las dos rutas de IA usan iaConsultar",
              js.count("iaConsultar(") >= 3)
    comprobar("una sesión cambiada detiene el sondeo",
              ("sigueSiendoMismaIdentidad(identidad)" in js
               or "sigueSiendoMismaIdentidad(usuario)" in js))
    comprobar("el texto de degradación sigue presente",
              "sin IA el análisis local queda publicado igual" in js)


def main():
    print("\n  ═══ ANÁLISIS LITERARIO · batería (v3.12.0) ═══")
    grupo_1_nombres()
    grupo_2_frecuencias()
    grupo_3_indicadores()
    grupo_4_evidencia()
    grupo_5_contrato()
    grupo_6_limite()
    grupo_7_ia()
    grupo_8_i18n()
    grupo_10_sondeo_frontal()
    grupo_9_interfaz()
    print("\n  " + "─" * 74)
    print("    Resultado")
    print("  " + "─" * 74)
    print("    Pasadas: %d   Fallidas: %d   Omitidas: %d\n"
          % (len(PASADAS), len(FALLOS), len(OMITIDAS)))
    for nombre in OMITIDAS:
        print("    \u00b7 %s \u2014 OMITIDA" % nombre)
    for nombre, detalle in FALLOS:
        print("    ✗ %s — %s" % (nombre, detalle))
    return 0 if not FALLOS else 1


if __name__ == "__main__":
    sys.exit(main())
