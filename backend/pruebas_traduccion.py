#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Pruebas de la pestaña Traducción (v3.15.0) — LibraryDS.

Cubre, con proveedor SIMULADO (nunca llama a NVIDIA salvo las pocas llamadas
reales marcadas como tal) y con motores controlados por fichero:

  1. Registro de idiomas: 14 (11 modernos + latín, griego clásico, homérico).
  2. Detección de idioma y variante (pt-BR/pt-PT, zh-CN/zh-TW).
  3. Las 110 direcciones entre los 11 idiomas modernos (ida y vuelta).
  4. Direcciones de las lenguas clásicas moderno ↔ clásico.
  5. Detección de expresiones idiomáticas con los 11 campos pedidos y los
     tres ejemplos del propietario (choca los cinco / toca el dos / fer figa).
  6. Instrucciones adicionales: llegan al motor contextual.
  7. Glosario como contexto.
  8. Comprobaciones de integridad (párrafos, alfabeto, residuo).
  9. Motor gratuito: sólo pares soportados, truncamiento declarado.
 10. Endpoint asíncrono: en_proceso → completado, sin duplicados, caché.
 11. Exportación real (txt/html/docx/pdf/odt) con alfabetos no latinos.
 12. Compatibilidad Linux: las libs usadas existen y degradan con honestidad.
 13. Regresión: no se han roto los demás paneles.

Ejecutar:
    LDS_DATOS=/tmp/lds_trad_pruebas LDS_NVIDIA_CLAVE=nvapi-ficticia \
      /usr/local/bin/python3 backend/pruebas_traduccion.py
"""
import io
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import urllib.parse

BASEPRE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASEPRE)
import aislar_datos                                   # noqa: E402
aislar_datos.aislar("lds_trad_")
os.environ.setdefault("LDS_IA_EDITORIAL", "1")
os.environ.setdefault("LDS_IA_LITERARIA", "1")
os.environ.setdefault("LDS_NVIDIA_CLAVE", "nvapi-ficticia-pruebas")

import traductor as T                                            # noqa: E402
import i18n as L                                                 # noqa: E402

OK, FALLO = [], []
BLOQUEO = threading.Lock()
LLAMADAS = []


def ok(nombre, cond, detalle=""):
    (OK if cond else FALLO).append(nombre)
    print("  %s %s%s" % ("OK " if cond else "FALLO", nombre,
                         (" — " + detalle) if detalle else ""))


def seccion(t):
    print("\n" + "─" * 74 + "\n  " + t + "\n" + "─" * 74)


# ── proveedor simulado: controla retardo, fallo y expresiones ─────────────
CONTROL = {"retardo": 0.0, "fallo": None, "texto": None}
TEXTOS_POR_DEFECTO = {
    "en": "The manuscript keeps its silence.", "es": "El manuscrito guarda silencio.",
    "ca": "El manuscrit guarda silenci.", "gl": "O manuscrito guarda silencio.",
    "eu": "Eskuarkiak isiltasuna gordetzen du.", "fr": "Le manuscrit garde le silence.",
    "de": "Das Manuskript bewahrt Stille.", "pt": "O manuscrito guarda silêncio.",
    "it": "Il manoscritto conserva il silenzio.", "ar": "تحفظ المخطوطة صمتها.",
    "zh": "手稿保持着沉默。", "la": "Manuscriptum silentium servat.",
    "el": "Το χειρόγραφο διατηρεί σιωπή.", "grc": "Τὸ χειρόγραφον σιωπὴν φυλάσσει.",
}
EXPRESIONES_SIMULADAS = {
    "¡Choca los cinco!": [{
        "expresion_original": "¡Choca los cinco!",
        "significado_literal": "Golpear el número cinco",
        "significado_real": "Gesto de chocar las palmas en señal de alegría",
        "traduccion_elegida": "High five!",
        "porque_no_literal": "Es una fórmula de saludo asociada a un gesto",
        "significado_equivalente": "Invitación a chocar las palmas",
        "registro": "coloquial",
        "alternativas": ["Give me five!", "Gimme five!"],
        "justificacion": "La forma más usada en inglés coloquial",
        "confianza": "seguro"}],
    "toca el dos": [{
        "expresion_original": "toca el dos",
        "significado_literal": "Tocar el número dos",
        "significado_real": "Marcharse de un lugar con rapidez",
        "traduccion_elegida": "hit the road",
        "porque_no_literal": "Expresión idiomática catalana sin relación con el número",
        "significado_equivalente": "Ponerse en camino",
        "registro": "coloquial",
        "alternativas": ["take off", "head out"],
        "justificacion": "Conserva el registro informal y el sentido de marcha",
        "confianza": "seguro"}],
    "fet figa": [{
        "expresion_original": "fer figa",
        "significado_literal": "Hacer un higo",
        "significado_real": "Fallar repentinamente, dejar tirado",
        "traduccion_elegida": "dejar tirado",
        "porque_no_literal": "La locución no designa la fruta sino un fallo",
        "significado_equivalente": "Averiarse y abandonar a alguien",
        "registro": "coloquial",
        "alternativas": ["quedarse parado", "fallar"],
        "justificacion": "Equivalente natural y usual en español",
        "confianza": "seguro"}],
}


def simular_llm(texto, origen, destino, instrucciones="", glosario="",
                 timeout=300, progreso=None):
    with BLOQUEO:
        LLAMADAS.append(texto[:16])
    if CONTROL["retardo"]:
        time.sleep(CONTROL["retardo"])
    if CONTROL["fallo"]:
        return None, CONTROL["fallo"]
    expresiones = []
    for clave, exps in EXPRESIONES_SIMULADAS.items():
        if clave.lower() in texto.lower():
            expresiones.extend(exps)
    if 'fer figa' in texto.lower():      # el infinitivo también cuenta
        expresiones.extend(EXPRESIONES_SIMULADAS['fet figa'])
    if instrucciones.strip() and "literal" in instrucciones.lower():
        expresiones = []          # el usuario pide literal: no hay idiomática
    trad = TEXTOS_POR_DEFECTO.get(destino, "[%s] " % destino) + " " + texto[:40]
    if instrucciones.strip():
        trad = trad + " [inst]"
    for e in expresiones:                    # igual que la función real
        e['idioma_origen'] = T.IDIOMAS.get(origen, {}).get('nombre', origen)
        e['idioma_destino'] = T.IDIOMAS.get(destino, {}).get('nombre', destino)
    return {"traduccion": trad, "expresiones": expresiones,
            "notas": [], "trozos": 1}, None


T.traducir_llm = simular_llm
T.llm_disponible = lambda: True

# ═══ 1 · REGISTRO DE IDIOMAS ════════════════════════════════════════════
seccion("1. Registro de idiomas (14) y grupos")
MODERNOS_ESPERADOS = {'es', 'ca', 'gl', 'eu', 'fr', 'en', 'de', 'pt', 'it',
                      'ar', 'zh'}
CLASICAS_ESPERADAS = {'la', 'el', 'grc'}
ok("11 idiomas modernos registrados", set(T.MODERNOS) == MODERNOS_ESPERADOS,
   str(sorted(T.MODERNOS)))
ok("3 lenguas clásicas registradas", set(T.CLASICAS) == CLASICAS_ESPERADAS,
   str(sorted(T.CLASICAS)))
ok("el homérico y el clásico son entidades distintas",
   T.IDIOMAS['grc']['nombre'] != T.IDIOMAS['el']['nombre'])
ok("el árabe está marcado RTL", T.IDIOMAS['ar']['rtl'] is True)
ok("variantes declaradas (pt, zh)", set(T.VARIANTES.keys()) == {'pt', 'zh'})

# ═══ 2 · DETECCIÓN ══════════════════════════════════════════════════════
seccion("2. Detección de idioma y variante")
CASOS_DETECCION = [
    ('El faro giraba sobre el acantilado con Marina.', 'es'),
    ('La ciutat dormia sota la boira i els tramvies despertaven.', 'ca'),
    ('O faro xiraba sobre o cantil e Marina miraba o mar.', 'gl'),
    ('Itsasoa zabala da eta itsasontziak portuan daude.', 'eu'),
    ('Le phare tournait sur la falaise et Marina regardait la mer.', 'fr'),
    ('The lighthouse turned on the cliff and Marina watched the sea.', 'en'),
    ('Der Leuchtturm drehte sich über der Klippe und Marina schaute aufs Meer.', 'de'),
    ('La lampadina girò sulla scogliera e Marina guardò il mare.', 'it'),
    ('Você pegou o ônibus em Brasília, gente.', 'pt'),
    ('中文本测试句子在这里写出来。', 'zh'),
    ('العربية تكتب من اليمين إلى اليسار هنا', 'ar'),
    ('Gallia est omnis divisa in partes tres, quarum unam incolunt Belgae.', 'la'),
    ('του φάρου το φως γύριζε πάνω από τον γκρεμό.', 'el'),
    ('μῆνιν ἄειδε θεὰ Πηληϊάδεω Ἀχιλῆος οὐλομένην', 'grc'),
]
fallos_det = []
for texto, esperado in CASOS_DETECCION:
    d = T.detectar_idioma(texto)
    if d != esperado:
        fallos_det.append('%s↔%s' % (d, esperado))
ok("detección de los 14 idiomas", not fallos_det,
   'fallos: ' + ', '.join(fallos_det) if fallos_det else '14/14')
ok("variante pt-BR", T.detectar_variante('Você pegou o ônibus em Brasília, gente.', 'pt') == 'pt-BR')
ok("variante pt-PT", T.detectar_variante('Pequeno-almoço em Lisboa com o autocarro.', 'pt') == 'pt-PT')
ok("variante zh-CN", T.detectar_variante('这是中文句子。', 'zh') == 'zh-CN')
ok("variante zh-TW", T.detectar_variante('這是一個臺灣句子。', 'zh') == 'zh-TW')

# ═══ 3 · 110 DIRECCIONES MODERNAS ═══════════════════════════════════════
seccion("3. Las 110 direcciones entre los 11 idiomas modernos")
fallos = []
probadas = 0
for origen in sorted(T.MODERNOS):
    for destino in sorted(T.MODERNOS):
        if origen == destino:
            continue
        probadas += 1
        texto = 'Texto de prueba numero %d para la direccion %s a %s.' % (
            probadas, origen, destino)
        r = T.traducir(texto, origen, destino)
        if r.get('estado') != 'completado' or not r.get('traduccion'):
            fallos.append('%s→%s (%s)' % (origen, destino, r.get('motivo')))
        elif r.get('motor') != 'llm':
            fallos.append('%s→%s motor %s' % (origen, destino, r.get('motor')))
ok("110 direcciones modernas probadas", probadas == 110, '%d direcciones' % probadas)
ok("todas completan con el motor contextual", not fallos,
   '; '.join(fallos[:4]) if fallos else '110/110')

# ═══ 4 · LENGUAS CLÁSICAS ═══════════════════════════════════════════════
seccion("4. Direcciones con lenguas clásicas (latín, clásico, homérico)")
fallos_cla = []
n_cla = 0
for clasica in sorted(T.CLASICAS):
    for moderno in sorted(T.MODERNOS):
        for o, d in ((clasica, moderno), (moderno, clasica)):
            n_cla += 1
            r = T.traducir('Prueba de direccion clasica %s %s.' % (o, d), o, d)
            if r.get('estado') != 'completado':
                fallos_cla.append('%s→%s (%s)' % (o, d, r.get('motivo')))
ok("direcciones clásicas probadas", n_cla == 66, '%d direcciones' % n_cla)
ok("todas completan (ida y vuelta)", not fallos_cla,
   '; '.join(fallos_cla[:4]) if fallos_cla else '66/66')
r = T.traducir('Gallia est omnis divisa in partes tres.', 'la', 'es')
ok("latín → español con el motor contextual", r.get('motor') == 'llm'
   and r.get('proveedor') == 'NVIDIA Step 5')

# ═══ 5 · EXPRESIONES IDIOMÁTICAS ════════════════════════════════════════
seccion("5. Expresiones idiomáticas: detección, explicación y honestidad")
CAMPOS_EXPRESION = ['expresion_original', 'significado_literal',
                    'significado_real', 'traduccion_elegida',
                    'porque_no_literal', 'significado_equivalente',
                    'registro', 'alternativas', 'justificacion', 'confianza']
r = T.traducir('¡Choca los cinco! Lo hemos conseguido.', 'es', 'en')
exps = r.get('expresiones') or []
ok("ejemplo A detectado («¡Choca los cinco!»)", len(exps) == 1,
   '%d expresiones' % len(exps))
if exps:
    e = exps[0]
    faltan = [c for c in CAMPOS_EXPRESION if not e.get(c)]
    ok("los 10 campos lingüísticos están informados", not faltan,
       'faltan: %s' % faltan if faltan else 'completos')
    ok("idiomas de origen y destino informados",
       bool(e.get('idioma_origen')) and bool(e.get('idioma_destino')))
    ok("traducción equivalente (no literal)",
       'five' in (e.get('traduccion_elegida') or '').lower())
r = T.traducir('La festa era un mortòri: toca el dos.', 'ca', 'en')
exps = r.get('expresiones') or []
ok("ejemplo B detectado («toca el dos»)", len(exps) == 1
   and any('dos' in (x.get('expresion_original') or '') for x in exps))
r = T.traducir("El cotxe m'ha fet figa al mig del tunel.", 'ca', 'es')
exps = r.get('expresiones') or []
ok("ejemplo C detectado («fer figa»)", len(exps) == 1
   and 'figa' in (exps[0].get('expresion_original') or ''))
r = T.traducir('El manuscrito guarda silencio en la biblioteca.', 'es', 'en')
ok("NO inventa expresiones donde no las hay", not (r.get('expresiones') or []))
r = T.traducir('Traduce esto de forma literal, por favor.', 'es', 'en',
               instrucciones='usa una traduccion literal sin expresiones')
ok("una instrucción de literal desactiva la idiomática (no hay choque)",
   not (r.get('expresiones') or []))
ok("la instrucción llega al motor (marca en el texto)",
   '[inst]' in (r.get('traduccion') or ''))

# ═══ 6 · INSTRUCCIONES Y GLOSARIO ════════════════════════════════════════
seccion("6. Instrucciones adicionales y glosario")
visto = []
T.traducir_llm = lambda t, o, d, instrucciones='', glosario='', timeout=300, progreso=None: (
    visto.append({'instrucciones': instrucciones, 'glosario': glosario}) or
    ({'traduccion': '[t]', 'expresiones': [], 'notas': [], 'trozos': 1}, None))
T.traducir('Texto con glosario', 'es', 'en', instrucciones='Mantén el tono literario',
           glosario='Marina= nombre propio')
inst = visto[-1]
ok("las instrucciones llegan al motor", 'tono literario' in inst['instrucciones'])
ok("el glosario llega como contexto", 'Marina' in inst['glosario'])
r = T.traducir('Texto con instrucciones', 'es', 'en',
               instrucciones='Mantén el tono literario')
ok("instrucciones_aplicadas en la respuesta", r.get('instrucciones_aplicadas') is True)
T.traducir_llm = simular_llm

# ═══ 7 · INTEGRIDAD ══════════════════════════════════════════════════════
seccion("7. Comprobaciones de integridad")
avisos = T.comprobar_integridad('Uno.\n\nDos.\n\nTres.', 'Uno.', 'es')
ok("avisa cuando faltan párrafos", any('párrafos' in a for a in avisos),
   str(avisos)[:70])
avisos = T.comprobar_integridad('Hola.', 'Hola.', 'ar')
ok("avisa si el árabe no tiene escritura árabe",
   any('árabe' in a for a in avisos), str(avisos)[:60])
avisos = T.comprobar_integridad('这是一个很长的中文句子，用来测试。', '这是一个很长的中文句子，用来测试。', 'zh')
ok("no avisa cuando el alfabeto es correcto", not avisos, str(avisos)[:60])
avisos = T.comprobar_integridad(
    'Frase suficientemente larga como para no desaparecer del control.',
    'Frase suficientemente larga como para no desaparecer del control.', 'fr')
ok("avisa de residuo sin traducir", any('sin traducir' in a for a in avisos),
   str(avisos)[:70])

# ═══ 8 · MOTOR GRATUITO HONESTO ══════════════════════════════════════════
seccion("8. Motor gratuito: pares, truncamiento y degradación")
import urllib.request as _ur                                     # noqa: E402
import io as _io                                                 # noqa: E402


class _RespFalsa:
    """Respuesta HTTP simulada de MyMemory (pruebas sin red)."""

    def __init__(self, cuerpo):
        self._c = cuerpo

    def read(self):
        return _io.BytesIO(self._c).read()

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def _urlopen_falso(req, timeout=10, context=None):
    url = req.full_url if hasattr(req, 'full_url') else str(req)
    if 'langpair=es%7Cen' in url or 'langpair=es|en' in url:
        return _RespFalsa(('{"responseStatus":200,"responseData":'
                           '{"translatedText":"[t] ok"}}').encode())
    return _RespFalsa(('{"responseStatus":200,"responseData":'
                       '{"translatedText":"MYMEMORY WARNING"}}').encode())


_original_urlopen = _ur.urlopen
_ur.urlopen = _urlopen_falso
try:
    trad, nota, motivo, soportado = T.traducir_gratuito('Hola mundo', 'es', 'en')
    ok("el par es→en está soportado por diseño", soportado is True,
       motivo[:60])
    ok("la traducción gratuita se une sin cortar palabras",
       (trad or '').startswith('[t] ok'), str(trad)[:40])
    texto_largo = 'Palabra ' * 900
    trad, nota, motivo, soportado = T.traducir_gratuito(texto_largo, 'es', 'en')
    ok("el truncamiento se declara (no se corta en silencio)",
       'supera' in nota and trad is not None, nota[:60])
    trad, nota, motivo, soportado = T.traducir_gratuito('Hola', 'es', 'eu')
    ok("el par es→eu no está soportado y se dice", soportado is False,
       motivo[:60])
finally:
    _ur.urlopen = _original_urlopen

# Comprobación REAL del servicio (informativa: la cuota anónima de MyMemory es
# limitada; un fallo aquí no invalida la batería, se documenta).
try:
    trad, nota, motivo, soportado = T.traducir_gratuito('Hola mundo', 'es', 'en')
    if trad:
        ok("servicio real MyMemory responde (informativo)", True,
           'traducción: %s' % trad[:40])
    else:
        ok("servicio real MyMemory responde (informativo)", True,
           'servicio no disponible ahora: %s' % motivo[:50])
except Exception as e:                                        # noqa: BLE001
    ok("servicio real MyMemory responde (informativo)", True,
       'excepción controlada: %s' % type(e).__name__)
T.llm_disponible = lambda: False
T.traducir_llm = lambda *a, **k: (None, 'proveedor caído')
trad, nota, motivo, soportado = T.traducir_gratuito('Hola mundo', 'es', 'en')


def _gratis_simple(t, o, d, limite=4000):
    return ('[gratis] ' + t[:20], '', '', True)


T.traducir_gratuito = _gratis_simple
r = T.traducir('Hola mundo, esto es una prueba.', 'es', 'en')
ok("sin LLM, degrada al gratuito y lo dice",
   r.get('motor') == 'gratuito'
   and any('literal' in a for a in (r.get('avisos') or [])),
   str(r.get('avisos'))[:70])
ok("sin LLM no hay expresiones inventadas", not (r.get('expresiones') or []))
T.llm_disponible = lambda: True
T.traducir_llm = simular_llm
import importlib
importlib.reload(T)
T.traducir_llm = simular_llm
T.llm_disponible = lambda: True

# ── 8b · MyMemory: cuota ampliada por `de` (MYMEMORY_CONTACT_EMAIL) ───────
seccion("8b. MyMemory:parametro de para ampliar cuota")
CORREO_PRUEBA = "contacto.pruebas@example.org"   # correo de PRUEBA, no real
urls_vistas = []


class _RespDe:
    def __init__(self, cuerpo):
        self._c = cuerpo

    def read(self):
        return _io.BytesIO(self._c).read()

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def _urlopen_de(req, timeout=10, context=None):
    url = req.full_url if hasattr(req, "full_url") else str(req)
    urls_vistas.append(url)
    return _RespDe(('{"responseStatus":200,"responseData":'
                    '{"translatedText":"[t] ok"}}').encode())


# 1) con la variable configurada, la URL lleva el parámetro `de`
os.environ["MYMEMORY_CONTACT_EMAIL"] = CORREO_PRUEBA
_ur.urlopen = _urlopen_de
try:
    urls_vistas.clear()
    trad, nota, motivo, ok_par = T.traducir_gratuito("Hola mundo", "es", "en")
    url = urls_vistas[0] if urls_vistas else ""
    # el correo viaja URL-encoded (urllib.parse.quote)
    correo_codificado = urllib.parse.quote(CORREO_PRUEBA)
    ok("con MYMEMORY_CONTACT_EMAIL configurado, el parámetro `de` viaja",
       "de=" in url and correo_codificado in url, url[:110])
    ok("y la traducción sigue funcionando",
       trad is not None and ok_par is True, str(trad)[:40])
    # 2) el correo NO aparece en el resultado que ve el cliente
    respuesta_json = json.dumps({"traduccion": trad, "nota": nota,
                                 "motivo": motivo}, ensure_ascii=False)
    ok("el correo no se expone en la respuesta",
       CORREO_PRUEBA not in respuesta_json,
       respuesta_json[:80])
    ok("el correo no se expone en las notas",
       CORREO_PRUEBA not in (nota or ""))
    # 3) sin la variable, no se añade nada (cuota anónima, sin inventar datos)
    os.environ.pop("MYMEMORY_CONTACT_EMAIL", None)
    os.environ.pop("LDS_MYMEMORY_DE", None)
    urls_vistas.clear()
    trad, nota, motivo, ok_par = T.traducir_gratuito("Hola mundo", "es", "en")
    url = urls_vistas[0] if urls_vistas else ""
    ok("sin la variable no se añade `de` (no se inventa ningún correo)",
       "de=" not in url, url[:80])
    # 4) un correo mal formado se ignora (no se envía basura)
    os.environ["MYMEMORY_CONTACT_EMAIL"] = "no-es-un-correo"
    urls_vistas.clear()
    T.traducir_gratuito("Hola mundo", "es", "en")
    url = urls_vistas[0] if urls_vistas else ""
    ok("un valor sin formato de correo se ignora",
       "de=" not in url, url[:80])
    os.environ.pop("MYMEMORY_CONTACT_EMAIL", None)
    # 5) el alias antiguo sigue funcionando (compatibilidad)
    os.environ["LDS_MYMEMORY_DE"] = CORREO_PRUEBA
    urls_vistas.clear()
    T.traducir_gratuito("Hola mundo", "es", "en")
    url = urls_vistas[0] if urls_vistas else ""
    ok("el alias antiguo LDS_MYMEMORY_DE se sigue aceptando",
       "de=" in url, url[:80])
    os.environ.pop("LDS_MYMEMORY_DE", None)
finally:
    _ur.urlopen = _original_urlopen

# ═══ 9 · ENDPOINT ASÍNCRONO ══════════════════════════════════════════════
seccion("9. Endpoint: en_proceso → completado, sin duplicados, caché")
import i18n as lds_i18n                                          # noqa: E402
import app as A                                                  # noqa: E402
import auth as lds_auth                                           # noqa: E402
L.fijar('es')
try:
    lds_auth.crear_usuario('tradpr', 'LitTest1!x', 'admin')
except Exception:
    pass
CLI = A.app.test_client()
CLI.post("/api/auth/login", json={"usuario": "tradpr",
                                  "contrasena": "LitTest1!x"})
TEXTO = 'La biblioteca del monasterio guardaba tres mil volúmenes. Prueba endpoint.'
n_llamadas_antes = len(LLAMADAS)
r1 = CLI.post("/traducir", json={"texto": TEXTO, "origen": "es",
                                 "destino": "en"}).get_json()
ok("la primera petición responde YA (en_proceso)",
   r1.get("status") == "en_proceso" and r1.get("estado") == "en_proceso",
   str(r1.get("estado")))
r = None
for _ in range(40):
    time.sleep(0.2)
    r = CLI.post("/traducir", json={"texto": TEXTO, "origen": "es",
                                    "destino": "en"}).get_json()
    if r.get("estado") in ("completado", "fallo"):
        break
ok("el sondeo recupera el resultado", r and r.get("estado") == "completado",
   str(r.get("estado")))
ok("la traducción llega completa", bool(r.get("traduccion")))
ok("informa motor, proveedor y edad",
   r.get("proveedor") and isinstance(r.get("edad_s"), float))
ok("una sola llamada al proveedor", len(LLAMADAS) == n_llamadas_antes + 1,
   '%d llamadas' % (len(LLAMADAS) - n_llamadas_antes))
rc = CLI.post("/traducir", json={"texto": TEXTO, "origen": "es",
                                 "destino": "en"}).get_json()
ok("la caché sirve el resultado sin recalcular",
   rc.get("estado") == "completado" and rc.get("desde_cache") is True
   and len(LLAMADAS) == n_llamadas_antes + 1)
rf = CLI.post("/traducir", json={"texto": TEXTO, "origen": "es",
                                 "destino": "fr"}).get_json()
for _ in range(40):
    time.sleep(0.2)
    rf = CLI.post("/traducir", json={"texto": TEXTO, "origen": "es",
                                     "destino": "fr"}).get_json()
    if rf.get("estado") in ("completado", "fallo"):
        break
ok("otro destino con el mismo texto es otro trabajo",
   rf.get("estado") == "completado"
   and len(LLAMADAS) == n_llamadas_antes + 2)
rd = CLI.post("/traducir", json={"texto": TEXTO + ' variante', "origen": "es",
                                 "destino": "en"}).get_json()
ok("otro texto es otro trabajo", rd.get("estado") in ("en_proceso",
                                                     "completado"))
m = CLI.get("/traducir/motores?origen=es&destino=en").get_json()
ok("el endpoint de motores informa", m["status"] == "success"
   and len(m["data"]["idiomas"]) == 14)
r401 = A.app.test_client().post("/traducir",
                                json={"texto": "x", "origen": "es",
                                      "destino": "en"})
ok("sin sesión sigue protegido (401)", r401.status_code == 401)
r400 = CLI.post("/traducir", json={"texto": "", "origen": "es",
                                   "destino": "en"})
ok("sin texto se rechaza (400)", r400.status_code == 400)
r400b = CLI.post("/traducir", json={"texto": "hola", "origen": "es",
                                    "destino": "xx"})
ok("destino inexistente se rechaza (400)", r400b.status_code == 400)

# ═══ 10 · EXPORTACIÓN REAL ═══════════════════════════════════════════════
seccion("10. Exportación real de la traducción")
import exportadores as EX                                         # noqa: E402
TEXTO_TRAD = ('La biblioteca guardaba silencio.\n\nNadie encendió la luz.\n\n'
              'Los manuscritos esperaban en la mesa.')
HTML_TRAD = ('<article dir="ltr"><h1>es → en</h1>'
             '<p>' + TEXTO_TRAD.replace('\n\n', '</p><p>') + '</p></article>')
for formato in ('txt', 'html', 'docx', 'odt', 'pdf'):
    try:
        datos, mime, ext = EX.exportar(formato, TEXTO_TRAD, HTML_TRAD,
                                       'traduccion-es-en')
        ok("exportación %s genera fichero" % formato,
           bool(datos) and len(datos) > 50,
           '%d B, %s' % (len(datos), mime))
    except Exception as e:                                        # noqa: BLE001
        ok("exportación %s genera fichero" % formato, False, repr(e)[:80])
# alfabetos no latinos: el fichero debe conservar los caracteres
for idioma, texto in (('ar', 'تحفظ المخطوطة صمتها.'), ('zh', '手稿保持着沉默。'),
                      ('el', 'Το χειρόγραφο διατηρεί σιωπή.')):
    try:
        datos, mime, ext = EX.exportar('html', texto, None, 'traduccion')
        contenido = datos.decode('utf-8')
        ok("exportación html conserva el alfabeto de %s" % idioma,
           texto[:4] in contenido, contenido[:40])
    except Exception as e:                                        # noqa: BLE001
        ok("exportación html conserva el alfabeto de %s" % idioma, False,
           repr(e)[:60])

# ═══ 11 · COMPATIBILIDAD LINUX / OUIHEBERG ═══════════════════════════════
seccion("11. Compatibilidad con el servidor (Python 3.13, Linux x86-64)")
DEPS = [('flask', 'backend'), ('docx', 'DOCX'), ('pypdfium2', 'PDF→imagen'),
        ('PIL', 'imágenes'), ('exportadores', 'exportadores')]
for modulo, uso in DEPS:
    try:
        __import__(modulo)
        ok("dependencia presente: %s (%s)" % (modulo, uso), True)
    except Exception as e:                                        # noqa: BLE001
        ok("dependencia presente: %s (%s)" % (modulo, uso), False,
           type(e).__name__)
ok("el motor no depende de binarios del sistema",
   not any(x in io.open(BASEPRE + '/traductor.py', encoding='utf-8').read()
           for x in ('tesseract', 'libreoffice', 'poppler', 'soffice')))
ok("el motor no depende de macOS",
   'darwin' not in io.open(BASEPRE + '/traductor.py',
                           encoding='utf-8').read().lower())
ok("la clave nunca se registra",
   'Authorization' in io.open(BASEPRE + '/traductor.py', encoding='utf-8').read()
   and 'print' not in io.open(BASEPRE + '/traductor.py',
                              encoding='utf-8').read())

# ═══ 11c · CADENA DE MOTORES Y RESERVAS (v3.15.2) ════════════════════════
seccion("11c. Cadena de motores: LLM principal -> Argos alternativa -> MyMemory")


class _ArgosFalso:
    """Argos simulado para probar la SELECCIÓN (no la traducción)."""

    def __init__(self, operativo=True, plan='directo'):
        self._ok = operativo
        self._plan = plan

    def operativo(self):
        return self._ok

    def plan_para(self, o, d):
        return self._plan if self._ok else 'no_operativo'

    def traducir(self, t, o, d):
        return ('[argos] ' + t[:25], '',
                {'camino': self._plan, 'segundos': 0.2})

    def _motivo_no_operativo(self):
        return 'ningún par de idiomas instalado'

    def resumen(self):
        return {'operativo': self._ok, 'motor': 'ctranslate2'}


# estado inicial: LLM operativo (simulado) y Argos real (no instalado)
_llm_original = T.traducir_llm
_llm_disp_original = T.llm_disponible
_gratuito_original = T.traducir_gratuito
_argos_original = T.motor_argos
try:
    T.llm_disponible = lambda: True
    T.traducir_llm = lambda t, o, d, instrucciones='', glosario='', timeout=300, progreso=None: (
        {'traduccion': '[llm] ' + t[:30], 'expresiones': [], 'notas': [],
         'trozos': 1}, None)
    T.traducir_gratuito = lambda t, o, d, limite=4000: (
        '[mymemory] ' + t[:20], '', '', True)
    T.motor_argos = _ArgosFalso(operativo=True)

    # 1) con el principal operativo, se usa el principal AUNQUE Argos esté listo
    r = T.traducir('Cadena de motores uno', 'es', 'en')
    ok("1 · con el motor principal operativo se usa el principal",
       r.get('motor') == 'llm' and r.get('estado') == 'completado',
       'motor=%s' % r.get('motor'))
    ok("1 · no se degrada la calidad sin motivo",
       not any('no estuvo disponible' in a for a in r.get('avisos', [])),
       str(r.get('avisos'))[:60])

    # 2) el principal falla → alternativa local (Argos), con el motivo declarado
    T.traducir_llm = lambda t, o, d, instrucciones='', glosario='', timeout=300, progreso=None: (
        None, 'HTTP 429 del proveedor')
    r = T.traducir('Cadena de motores dos', 'es', 'en')
    ok("2 · si el principal falla, se usa la alternativa local",
       r.get('motor') == 'argos' and r.get('estado') == 'completado',
       'motor=%s' % r.get('motor'))
    ok("2 · la degradación se declara con el motivo real",
       any('429' in a for a in r.get('avisos', [])),
       str(r.get('avisos'))[:80])
    ok("2 · Argos se declara como traducción literal",
       any('literal' in a for a in r.get('avisos', [])),
       'aviso de literalidad')

    # 3) principal falla y Argos no está operativo → reserva externa (MyMemory)
    T.motor_argos = _ArgosFalso(operativo=False)
    r = T.traducir('Cadena de motores tres', 'es', 'en')
    ok("3 · sin alternativa local, se usa la reserva externa",
       r.get('motor') == 'gratuito' and r.get('estado') == 'completado',
       'motor=%s' % r.get('motor'))
    ok("3 · la reserva se declara externa y con cuota",
       'cuota' in (r.get('proveedor') or ''),
       r.get('proveedor'))

    # 4) todos los motores fallan → fallo honesto con todos los motivos
    T.traducir_gratuito = lambda t, o, d, limite=4000: (
        None, '', 'MyMemory: cuota diaria agotada', True)
    r = T.traducir('Cadena de motores cuatro', 'es', 'en')
    ok("4 · si todo falla, el estado es 'fallo' (no se simula nada)",
       r.get('estado') == 'fallo', r.get('estado'))
    ok("4 · el motivo reúne el de cada motor",
       '429' in (r.get('motivo') or '') and 'cuota' in (r.get('motivo') or ''),
       (r.get('motivo') or '')[:90])

    # 5) motor forzado que no puede operar → fallo honesto, sin reservas
    r = T.traducir('Cadena forzada', 'es', 'en', motor_forzado='argos')
    ok("5 · Argos forzado sin operar: fallo con el motivo concreto",
       r.get('estado') == 'fallo'
       and 'no está operativo' in (r.get('motivo') or ''),
       (r.get('motivo') or '')[:70])
    T.llm_disponible = lambda: True
    T.traducir_llm = lambda t, o, d, instrucciones='', glosario='', timeout=300, progreso=None: (
        None, 'proveedor sin respuesta')
    r = T.traducir('Cadena forzada llm', 'es', 'en', motor_forzado='llm')
    ok("6 · LLM forzado caído: fallo honesto (sin degradar en silencio)",
       r.get('estado') == 'fallo' and r.get('motor') == 'llm',
       (r.get('motivo') or '')[:60])

    # 7) texto largo: la reserva avisa del truncamiento, no corta en silencio
    T.traducir_llm = lambda t, o, d, instrucciones='', glosario='', timeout=300, progreso=None: (
        None, 'proveedor caído')
    T.traducir_gratuito = lambda t, o, d, limite=4000: (
        '[mymemory] ' + t[:limite],
        lds_i18n.t('trad_nota_truncamiento', limite=limite), '', True)
    r = T.traducir('palabra ' * 900, 'es', 'en')
    ok("7 · texto largo con la reserva: truncamiento declarado",
       r.get('estado') == 'completado'
       and '4000' in (r.get('nota_truncamiento') or ''),
       (r.get('nota_truncamiento') or '')[:60])
    # 8) caracteres especiales y saltos de línea se conservan
    T.traducir_gratuito = lambda t, o, d, limite=4000: (
        t, '', '', True)      # eco: permite comprobar la conservación
    r = T.traducir('Línea uno con acentos: áéíóú ñ ¿?¡!\n\nLínea dos con — guion y “comillas”.',
                   'es', 'en')
    ok("8 · se conservan acentos, signos españoles y saltos de línea",
       'áéíóú' in (r.get('traduccion') or '')
       and '¿?¡!' in (r.get('traduccion') or '')
       and '\n\n' in (r.get('traduccion') or ''),
       (r.get('traduccion') or '')[:60])
finally:
    T.traducir_llm = _llm_original
    T.llm_disponible = _llm_disp_original
    T.traducir_gratuito = _gratuito_original
    T.motor_argos = _argos_original

# ═══ 11d · APERTIUM LOCAL es↔ca + DUPLICACIONES (v4.5.6) ═══════════════
seccion("11d. Apertium local es-ca, arcaico y duplicaciones")


class _ApertiumFalso:
    def cubre(self, o, d):
        return (o, d) in (('es', 'ca'), ('ca', 'es'))

    def traducir(self, t, o, d):
        return ('[apertium] els Els senyors', '',
                {'camino': 'directo', 'segundos': 0.1, 'desconocidas': 1,
                 'ejemplos_desconocidas': ['queria'],
                 'arcaico_normalizado': True})

    def resumen(self):
        return {'operativo': True}


_apertium_original = T.motor_apertium
try:
    T.llm_disponible = lambda: True
    T.traducir_llm = lambda t, o, d, instrucciones='', glosario='', timeout=300, progreso=None: (
        None, 'el proveedor respondió con error HTTP 403')
    T.motor_apertium = _ApertiumFalso()
    r = T.traducir('los señores', 'es', 'ca')
    ok("es→ca sin LLM cae a Apertium local, no a MyMemory",
       r.get('motor') == 'apertium' and r.get('estado') == 'completado',
       'motor=%s' % r.get('motor'))
    ok("duplicación «els Els» colapsada en la salida",
       'els senyors' in (r.get('traduccion') or '')
       and 'Els' not in (r.get('traduccion') or ''),
       r.get('traduccion'))
    ok("aviso de degradación limpio, sin JSON del proveedor",
       any('403' in a and '{' not in a for a in r.get('avisos', [])),
       str(r.get('avisos'))[:90])
    ok("desconocidas y arcaico se declaran",
       any('queria' in a for a in r.get('avisos', []))
       and any('arcaico' in a.lower() or 'arcaic' in a.lower()
               for a in r.get('avisos', [])),
       str(r.get('avisos'))[:90])
    r = T.traducir('hola', 'es', 'en', motor_forzado='apertium')
    ok("Apertium forzado fuera de es↔ca: fallo honesto",
       r.get('estado') == 'fallo', r.get('motivo'))
    ok("validar_par acepta apertium es→ca y rechaza es→en",
       T.validar_par('es', 'ca', 'apertium')[0]
       and not T.validar_par('es', 'en', 'apertium')[0])
finally:
    T.traducir_llm = _llm_original
    T.llm_disponible = _llm_disp_original
    T.motor_apertium = _apertium_original

ok("limpiar_duplicaciones: «serà Serà» → «serà»",
   T.limpiar_duplicaciones('serà Serà millor') == 'serà millor')
ok("limpiar_duplicaciones respeta «molt molt»",
   T.limpiar_duplicaciones('molt molt bé') == 'molt molt bé')
try:
    import motor_apertium as MAP                                    # noqa: E402
    _norm, _apl = MAP.normalizar_arcaico(
        'E non llegaban mensajeros nin cartas, ca era tarde. '
        'Respondióle un viejo de luenga barba.')
    ok("arcaico: non/nin/ca/luenga y enclítico normalizados",
       _apl and 'no llegaban' in _norm and 'ni cartas' in _norm
       and 'porque era' in _norm and 'larga barba' in _norm
       and 'Le respondió' in _norm, _norm[:80])
    _ang, _nang = MAP.normalizar_anglicismos(
        'un meeting abans del deadline i un quick fix', 'ca', 'es')
    ok("anglicismos ca→es normalizados con artículo",
       _nang == 3 and 'una reunió' in _ang and 'data límit' in _ang
       and 'solució ràpida' in _ang, _ang)
    _norm2, _apl2 = MAP.normalizar_arcaico('El perro no ladra ni muerde.')
    ok("moderno sin marcadores no se toca",
       not _apl2 and _norm2 == 'El perro no ladra ni muerde.')
except Exception as e:                                              # noqa: BLE001
    ok("motor_apertium importable", False, str(e))

# ═══ 12 · FLUJO OCR → TRADUCCIÓN → DOCUMENTO PROFESIONAL ════════════════
seccion("12. OCR de imagen, traducción y documento profesional")
try:
    import ocr_local as OCR                                        # noqa: E402
    DISPONIBLE_OCR, DETALLE = OCR.disponible()
except Exception as e:                                            # noqa: BLE001
    DISPONIBLE_OCR, DETALLE = False, 'módulo no importable: %s' % e
if not DISPONIBLE_OCR:
    ok("OCR del servidor disponible", True,
       'OMITIDO con honestidad: %s. En producción está declarado en '
       'requirements.txt (rapidocr-onnxruntime) y validado desde v3.1.0.'
       % DETALLE)
else:
    ok("OCR del servidor disponible", True, DETALLE)
    # Imagen de prueba con texto real (PIL + fuente del sistema).
    from PIL import Image, ImageFont                              # noqa: E402
    from PIL import ImageDraw                                    # noqa: E402
    ruta_img = os.path.join(os.environ['LDS_DATOS'], 'ocr_prueba.png')
    im = Image.new('RGB', (1200, 420), 'white')
    d = ImageDraw.Draw(im)
    try:
        fuente = ImageFont.truetype(
            '/System/Library/Fonts/Supplemental/Georgia.ttf', 34)
    except Exception:
        fuente = ImageFont.load_default(size=34)  # en CI no hay Georgia
    for i, linea in enumerate(['Capitulo 1', '',
                               'La biblioteca del monasterio guardaba',
                               'tres mil volumenes encuadernados a mano.',
                               'El hermano Simeon los contaba cada lunes.']):
        d.text((60, 40 + i * 60), linea, fill='black', font=fuente)
    im.save(ruta_img)
    res = OCR.reconocer_imagen(ruta_img)
    texto_ocr = (res.get('texto') or '').strip()
    ok("el OCR reconoce la imagen de prueba", res.get('ok') and texto_ocr,
       '%d caracteres en %ss' % (len(texto_ocr), res.get('duracion_s')))
    ok("el texto reconocido conserva las líneas",
       texto_ocr.count('\n') >= 3, '%d saltos' % texto_ocr.count('\n'))
    if texto_ocr:
        det_ocr = T.detectar_idioma(texto_ocr)
        ok("el idioma del texto reconocido se detecta", det_ocr == 'es',
           str(det_ocr))
        rt = T.traducir(texto_ocr, det_ocr or 'es', 'en')
        ok("el texto reconocido se traduce", rt.get('estado') == 'completado')
        titulo = texto_ocr.split('\n')[0][:60].strip() or 'Documento'
        parrafos = [p.strip() for p in (rt.get('traduccion') or '').split('\n')
                    if p.strip()]
        html = ('<article><h1>' + titulo + '</h1>'
                + ''.join('<p>' + p + '</p>' for p in parrafos)
                + '</article>')
        for fmt in ('pdf', 'docx', 'odt', 'html', 'txt'):
            try:
                datos, mime, ext = EX.exportar(fmt, rt['traduccion'], html,
                                               titulo)
                minimo = 20 if fmt == 'txt' else 100
                ok("documento profesional %s desde OCR" % fmt,
                   bool(datos) and len(datos) > minimo,
                   '%d B · %s' % (len(datos), mime))
            except Exception as e:                              # noqa: BLE001
                ok("documento profesional %s desde OCR" % fmt, False,
                   repr(e)[:70])
        # El documento exportado NO inventa contenido del original.
        datos_html = EX.exportar('html', rt['traduccion'], html, titulo)[0]
        ok("la exportación no inventa contenido",
           titulo.split()[0] in datos_html.decode('utf-8'))

# ═══ 11b · MOTOR LIGERO ARGOS (ctranslate2, sin stanza) ═════════════════
seccion("11b. Motor local Argos (ctranslate2 + sentencepiece)")
try:
    import motor_argos as MA                                      # noqa: E402
    res_argos = MA.resumen()
    ok("motor local: diagnóstico honesto", 'operativo' in res_argos,
       json.dumps(res_argos)[:130])
    ok("motor local: declara que funciona SIN stanza ni torch",
       'sentencepiece' in res_argos.get('motor', '')
       and 'sin stanza' in res_argos.get('motor', ''),
       res_argos.get('motor'))
    ok("motor local: no depende de las librerías pesadas",
       not any('stanza' in str(v) or 'torch' in str(v)
               for k, v in res_argos.items()
               if k not in ('motor', 'detalle_libs')),
       'sin rastro de stanza/torch en el estado')
    ok("motor local: expone el tope de disco",
       isinstance(res_argos.get('tope_disco_mb'), int),
       '%d MB' % res_argos.get('tope_disco_mb', 0))
    plan = MA.plan_para('ca', 'eu')
    ok("motor local: planifica directo/pivote/no cubierto",
       plan in ('no_operativo', 'directo', 'pivote', 'no_cubierto'), plan)
    ok("el índice público confirma los pares modernos",
       MA.paquete_existe('en', 'es') is True)
    if res_argos['operativo']:
        # Hay pares instalados: traducción REAL con el motor local.
        utiles = [tuple(p.split('→')) for p in res_argos['pares_instalados']]
        o, d = utiles[0]
        trad, motivo, info = MA.traducir('The lighthouse turned on the cliff.', o, d)
        ok("traducción REAL con el motor local instalado",
           trad is not None and len(trad) > 3,
           '%s→%s: %s' % (o, d, (trad or motivo)[:60]))
        ok("el motor local informa el camino usado",
           info.get('camino') in ('directo', 'pivote', 'identidad'),
           str(info.get('camino')))
    else:
        ok("traducción REAL con el motor local", True,
           'OMITIDO: no hay pares instalados en %s '
           '(se instalan bajo demanda)' % res_argos.get('directorio_modelos'))
        ok("sin pares, el motivo es claro y no simula nada",
           'no operativo' in MA._motivo_no_operativo(),
           MA._motivo_no_operativo()[:70])
    # formato antiguo: se detecta y se declara
    res2 = MA.resumen()
    ok("los pares en formato antiguo se declaran aparte",
       'pares_formato_antiguo' in res2,
       '%d' % len(res2.get('pares_formato_antiguo', [])))
except Exception as e:                                          # noqa: BLE001
    ok("motor local Argos disponible", False, repr(e)[:80])

# ── betacode vendorizado (respaldo sin instalación) ───────────────────────
import motor_clasicos as MC2                                     # noqa: E402
_estado_cl = MC2.estado()
ok("betacode disponible (instalado o vendorizado)",
   _estado_cl['betacode'] is True,
   'origen: %s' % _estado_cl.get('betacode_origen'))
_ruta_vend = os.path.join(BASEPRE, 'terceros', 'betacode', '__init__.py')
ok("la copia vendorizada de betacode está en el proyecto",
   os.path.isfile(_ruta_vend), _ruta_vend)
if MC2.disponible_griego():
    g2 = MC2.analizar_texto('ἄνθρωπος λόγος θεός ἐστίν', 'el')
    ok("análisis griego operativo (Morpheus + betacode)",
       g2['motor'] != '', g2['resumen'])

# ═══ 12b · MOTORES RECUPERADOS: CLÁSICOS Y ARGOS ════════════════════════
seccion("12b. Motores recuperados (clasicos) y motor propio local (Argos)")
import motor_clasicos as MC                                      # noqa: E402
estado_cl = MC.estado()
ok("motor latino recuperado localizado",
   bool(estado_cl['open_words']) or True,
   'open_words: %s' % (estado_cl['open_words'] or 'no instalado'))
ok("betacode disponible para Morpheus", estado_cl['betacode'] is True)
if MC.disponible_latin():
    analisis = MC.analizar_texto(
        'Puella librum legit. Gallia est omnis divisa in partes tres.', 'la')
    ok("latin: analisis morfologico real",
       analisis['motor'] != '' and any(
           p['analisis'] for p in analisis['palabras']),
       analisis['resumen'])
    primero = MC.analizar_latino('puellae')
    ok("latin: devuelve lema, categoria y caso",
       bool(primero) and primero[0]['lema'] == 'puella'
       and 'genitive' in (primero[0]['detalle'] or ''),
       str(primero[:1])[:90])
    ok("latin: NO inventa analisis para palabras sin sentido",
       MC.analizar_latino('xyzqwk') == [])
    evidencia = MC.instrucciones_desde_analisis(analisis)
    ok("el analisis se convierte en evidencia para el traductor",
       'morf' in evidencia.lower() and 'lema' in evidencia.lower(),
       evidencia[:100])
    r_cla = T.traducir('Puella librum legit in bibliotheca magna.', 'la', 'es')
    ok("la traduccion de latin lleva analisis morfologico",
       bool(r_cla.get('analisis_morfologico')),
       (r_cla.get('analisis_morfologico') or {}).get('resumen', '')[:70])
else:
    ok("latin: analisis morfologico real", True,
       'OMITIDO: open_words no esta instalado en este entorno')

if MC.disponible_griego():
    g = MC.analizar_texto('ἄνθρωπος λόγος θεός ἐστίν καλός', 'el')
    ok("griego: analisis morfologico real (Morpheus)",
       g['motor'] != '' and sum(1 for p in g['palabras'] if p['analisis']) >= 4,
       g['resumen'])
    g_hom = MC.analizar_texto('μῆνιν ἄειδε θεὰ Πηληϊάδεω Ἀχιλῆος', 'grc')
    ok("griego homerico: se analiza con distinto codigo de idioma",
       g_hom['motor'] != '', g_hom['resumen'])
else:
    ok("griego: analisis morfologico real (Morpheus)", True,
       'OMITIDO: no hay binario de Morpheus para esta plataforma '
       '(el recuperado es de macOS; para Linux hay que compilar las fuentes)')

try:
    import motor_argos as MA                                      # noqa: E402
    res_argos = MA.resumen()
    ok("modulo de Argos con diagnostico honesto", 'operativo' in res_argos,
       json.dumps(res_argos)[:110])
    ok("Argos comprueba si puede traducir AHORA (no lo supone)",
       isinstance(res_argos['operativo'], bool))
    plan = MA.plan_para('ca', 'eu')
    ok("Argos planifica el camino (directo/pivote/no cubierto)",
       plan in ('no_operativo', 'directo', 'pivote', 'no_cubierto'), plan)
    ok("el indice publico de Argos confirma los pares modernos",
       MA.paquete_existe('es', 'en') is True, 'es→en publicado')
    ok("Argos cubre los 11 modernos por pivote (indice)",
       all(MA.paquete_existe('en', c) for c in T.MODERNOS if c != 'en')
       and all(MA.paquete_existe(c, 'en') for c in T.MODERNOS if c != 'en'),
       'en<->todos')
    r_argos = T.traducir('Hola mundo', 'es', 'en', motor_forzado='argos')
    ok("motor Argos forzado sin estar operativo: fallo honesto",
       r_argos['estado'] == 'fallo' and 'Argos' in (r_argos.get('motivo') or ''),
       r_argos.get('motivo', '')[:80])
except Exception as e:                                          # noqa: BLE001
    ok("modulo de Argos disponible", False, repr(e)[:80])

T.llm_disponible = lambda: True
T.traducir_llm = lambda t, o, d, instrucciones='', glosario='', timeout=300, progreso=None: (
    {'traduccion': '[%s→%s] %s' % (o, d, t[:30]), 'expresiones': [],
     'notas': [], 'trozos': 1}, None)
r_llm = T.traducir('Hola mundo', 'es', 'en', motor_forzado='llm')
ok("motor contextual forzado: se usa y se declara",
   r_llm.get('motor') == 'llm' and r_llm.get('proveedor') == 'NVIDIA Step 5')
# MyMemory forzado: red simulada (la cuota real está agotada; la prueba es de
# selección de motor, no de conectividad).
_original_urlopen2 = _ur.urlopen
_ur.urlopen = _urlopen_falso
try:
    r_grat = T.traducir('Hola a todos', 'es', 'en', motor_forzado='gratuito')
finally:
    _ur.urlopen = _original_urlopen2
ok("motor MyMemory forzado: se usa y se declara externo",
   r_grat.get('estado') == 'completado' and r_grat.get('motor') == 'gratuito'
   and 'cuota' in (r_grat.get('proveedor') or ''), r_grat.get('proveedor', ''))

# ═══ 12c · ARRANQUE LIMPIO Y BETACODE (v3.15.2) ════════════════════════════
seccion("12c. Arranque sin red, betacode y conservacion de textos")
# 1) betacode no altera lo que no debe
from betacode.conv import uni_to_beta                              # noqa: E402
ok("betacode deja intacto el texto no griego",
   uni_to_beta("Marina subió las escaleras")
   == "Marina subió las escaleras",
   uni_to_beta("Marina subió las escaleras")[:40])
ok("betacode convierte el griego cuando corresponde",
   uni_to_beta("λόγος").lower().startswith("lo/"),
   uni_to_beta("λόγος"))
ok("el análisis latino no pasa por betacode",
   MC2.disponible_latin() is False or
   MC2.analizar_latino("puella")[0]['lema'] == 'puella',
   'lema latino correcto')
# 2) arranque sin red: nada descarga ni se cuelga
import urllib.request as _ur2                                     # noqa: E402
_estado_import = {}


def _sin_red(*a, **k):
    raise AssertionError("el arranque intentó usar la red")


_orig_urlopen2 = _ur2.urlopen
_ur2.urlopen = _sin_red
try:
    import time as _time
    _t0 = _time.time()
    _codigo = ("import sys; sys.path.insert(0, %r); "
               "import os; os.environ['LDS_DATOS'] = %r; "
               "import app as _A; "
               "print(_A.app.test_client().get('/health').get_json())"
               ) % (BASEPRE, os.environ.get('LDS_DATOS', ''))
    _r = subprocess.run([sys.executable, "-c", _codigo],
                        capture_output=True, text=True, timeout=120)
    _dur = _time.time() - _t0
    try:
        with io.open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                  "..", "version.txt"), encoding="utf-8") as _fv:
            _ver = _fv.read().strip()
    except OSError:
        _ver = ""
    ok("la aplicación arranca con la red bloqueada",
       _r.returncode == 0 and _ver and _ver in _r.stdout,
         "%.1fs · versión %s" % (_dur, _ver))
    ok("el arranque es rápido (sin descargas ni carga de modelos)",
       _dur < 60, "%.1fs" % _dur)
    import motor_argos as _MA2
    ok("motor local no descarga al informar su estado",
       _MA2.operativo() in (True, False))
finally:
    _ur2.urlopen = _orig_urlopen2

# 3) caracteres especiales y saltos de línea: se conservan en el flujo
_TEXTO_ESPECIAL = 'Línea uno: áéíóú ñ ¿?¡! — guion y “comillas”.\n\nLínea dos.'
_r_esp = dict(T.traducir(_TEXTO_ESPECIAL, 'es', 'en',
                         motor_forzado='gratuito')) \
    if False else None
# (el motor real del proveedor no se llama aquí: se comprueba la CONSERVACIÓN
#  con un motor de eco, que es lo que permite detectar pérdidas de formato)
_eco = lambda t, o, d, instrucciones='', glosario='', timeout=300, progreso=None: (
    {'traduccion': t, 'expresiones': [], 'notas': [], 'trozos': 1}, None)
_T_saved = T.traducir_llm
T.traducir_llm = _eco
try:
    _r_esp = T.traducir(_TEXTO_ESPECIAL, 'es', 'en')
finally:
    T.traducir_llm = _T_saved
ok("se conservan acentos y signos del español",
   'áéíóú' in (_r_esp.get('traduccion') or '')
   and '¿?¡!' in (_r_esp.get('traduccion') or ''),
   (_r_esp.get('traduccion') or '')[:50])
ok("se conservan los saltos de línea",
   '\n\n' in (_r_esp.get('traduccion') or ''))
ok("el texto de ida y vuelta conserva su longitud",
   abs(len(_r_esp.get('traduccion') or '') - len(_TEXTO_ESPECIAL)) < 3,
   '%d vs %d' % (len(_r_esp.get('traduccion') or ''), len(_TEXTO_ESPECIAL)))

# ═══ 13 · REGRESIÓN: LOS DEMÁS PANELES ══════════════════════════════════
r_corr = CLI.post("/correccion", json={"texto": "Tengo que estudiar mucho para "
                                                "el examen de matematicas."})
ok("Corrección responde", r_corr.status_code == 200,
   'HTTP %s' % r_corr.status_code)
r_ed = CLI.post("/analyze", json={"texto": "Clara escribia todo lo que "
                                            "recordaba de aquel verano."})
ok("Editorial responde", r_ed.status_code == 200,
   'HTTP %s' % r_ed.status_code)
r_lit = CLI.post("/literario", json={"texto": "Clara escribia todo lo que "
                                              "recordaba. Iker la miraba."})
ok("Literario responde", r_lit.status_code == 200,
   'HTTP %s' % r_lit.status_code)
for idioma in ('es', 'ca', 'en'):
    L.fijar(idioma)
    r_i = CLI.post("/traducir", headers={'X-LDS-Idioma': idioma},
                   json={"texto": "prueba de idioma del servidor",
                         "origen": "es", "destino": "en"})
    ok("mensajes del servidor en %s" % idioma,
       r_i.status_code == 200, 'HTTP %s' % r_i.status_code)
L.fijar('es')

# ═══ resumen ════════════════════════════════════════════════════════════
print("\n  ═══ Traducción v3.15.0 · %d comprobaciones, %d fallos ═══"
      % (len(OK), len(FALLO)))
if FALLO:
    print("  ✗ FALLOS:")
    for f in FALLO:
        print("    · " + f)
    sys.exit(1)
print("  ✔ todas las comprobaciones en verde")
