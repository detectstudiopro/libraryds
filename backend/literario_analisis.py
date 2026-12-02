#!/usr/bin/env python3
"""Motor de ANÁLISIS LITERARIO de LibraryDS (v3.11.0).

Dos capas, con la misma separación que el Análisis Editorial:

1. **Motor determinista local** — clasifica los elementos del manuscrito con
   evidencia (posición, capítulo, contexto) y distinguie *observación* de
   *interpretación*. Corrige los defectos históricos medidos sobre el
   documento de referencia de 20 capítulos:

     · «Clara»/«Capítulo»/«dijo» publicados como **frecuencia** (eran
       personajes, marcadores estructurales y verbos de atribución);
     · umbrales ABSOLUTOS de repetición, que producen falsos positivos al
       escalar el manuscrito (11 repeticiones en un texto de 1.872 palabras
       y 0 en uno de 80.083);
     · duplicados «nada nada» tratados igual que una repetición deliberada;
     · indicadores que cuentan lo mismo con criterios distintos.

2. **Capa IA (NVIDIA Step 5)** — `ia_literaria()`: lectura literaria del
   manuscrito con prompt propio, en la misma arquitectura que
   `editorial_analisis.ia_editorial()` (mismo endpoint, mismos parámetros
   calibrados, 1 reintento, nunca bloquea). `contrastar_con_ia()` compara la
   lectura de la IA con los hallazgos locales.

Nada de aquí inventa datos: si el manuscrito no permite saber algo, se dice.
"""

import bisect
import json as _json
import re
import sys
import time
import urllib.error
import urllib.request

# ── reutilización de componentes existentes (no duplica motores) ─────────
import editorial_analisis as _ed


def _de_app(nombre):
    """Componentes que ya existen en `app` (palabras funcionales, métrica de
    legibilidad): se reutilizan en lugar de duplicarlos. El acceso es diferido
    para no crear una importación circular al cargar el módulo."""
    mod = sys.modules.get('app')
    if mod is None:
        try:
            import app as mod          # noqa: F811
        except Exception:
            return None
    return getattr(mod, nombre, None)

# ═══════════════════════════════════════════════════════════════════════
#  CONSTANTES Y LISTAS DE CATEGORÍAS
# ═══════════════════════════════════════════════════════════════════════
# Andamiaje: marcadores estructurales que NUNCA son estilo. Antes «Capítulo»
# salía como palabra de frecuencia especial (medido: ((158, 12)) en la
# referencia). Los topónimos y los títulos se apartan igual.
PALABRAS_ANDAMIAJE = {
    'capítulo', 'capitulo', 'capitulo:', 'capítulos', 'capitulos', 'chapter',
    'parte', 'libro', 'epílogo', 'epilogo', 'prólogo', 'prologo', 'anexo',
    'índice', 'indice', 'autor', 'autora', 'nota', 'notas', 'tabla',
}

# Verbos y nombres de habla: no describen el estilo del narrador, sino la
 # atribución de diálogo. «dijo» era la 2.ª palabra de frecuencia de la
# referencia (22 apariciones) y no dice nada del manuscrito.
PALABRAS_HABLA = {
    'dijo', 'dice', 'dije', 'dijeron', 'decía', 'decia', 'decir', 'digamos',
    'respondió', 'respondio', 'responder', 'contestó', 'contesto', 'contestar',
    'preguntó', 'pregunto', 'preguntar', 'pregunta', 'añadió', 'anadio',
    'agregó', 'agrego', 'continuó', 'continuo', 'continuar', 'murmuró',
    'murmuro', 'susurró', 'susurro', 'gritó', 'grito', 'gritar', 'exclamó',
    'exclamo', 'afirmó', 'afirmo', 'afirmar', 'negó', 'nego', 'negar',
    'replicó', 'replico', 'insistió', 'insistio', 'explicó', 'explico',
    'explicar', 'comentó', 'comento', 'interrumpió', 'interrumpio',
    'admitió', 'admitio', 'confesó', 'confeso', 'ordenó', 'ordeno',
    'suplicó', 'suplico', 'amenazó', 'amenazo', 'suspiró', 'suspiro',
    'sonrió', 'sonrio', 'advirtió', 'advirtio', 'anunció', 'anuncio',
    'aseguró', 'aseguro', 'murmullo', 'voz', 'voz',
}

CATEGORIAS = {
    'coloquialismos': ['vale', 'venga', 'oye', 'uf', 'bah', 'guay', 'flipar',
                       'currar', 'tío', 'chulo', 'chaval', 'mola', 'mogollón',
                       'un montón', 'en plan', 'o sea'],
    'vulgarismos': ['joder', 'coño', 'gilipollas', 'imbécil', 'imbecil',
                    'cabrón', 'cabron', 'estúpido', 'estupido', 'idiota',
                    'maldito', 'mierda'],
    'tecnicismos': ['algoritmo', 'ciberseguridad', 'circuito', 'compilador',
                    'entropía', 'entropia', 'homeostasis', 'neurotransmisor',
                    'sinapsis', 'termodinámica', 'termodinamica', 'fotosíntesis',
                    'fotosintesis', 'gradiente', 'hemoglobina', 'isótopo',
                    'isotopo', 'latencia', 'metadato', 'microservicio',
                    'vector', 'voltaje'],
    'cultismos': ['arcano', 'diáfano', 'diafano', 'ignoto', 'incólume',
                  'incolume', 'inefable', 'inexorable', 'inextricable',
                  'inmarcesible', 'lóbrego', 'lobrego', 'ubérrimo', 'ubérrimo',
                  'subrepticio', 'proceloso', 'apodíctico', 'apodictico',
                  'perenne'],
    'latinismos': ['ad hoc', 'a priori', 'a posteriori', 'carpe diem',
                   'de facto', 'in extremis', 'in situ', 'ipso facto',
                   'mea culpa', 'per se', 'sine qua non', 'status quo',
                   'vice versa'],
    'modismos': ['tirar la toalla', 'entre la espada y la pared',
                 'romper el hielo', 'dar en el clavo', 'meter la pata',
                 'estar en las nubes', 'no pegar ojo', 'quedarse de piedra',
                 'salir por la tangente', 'ver las estrellas', 'echar una mano',
                 'tener la mosca detrás de la oreja'],
    'arcaismos': ['antaño', 'antano', 'hogaño', 'hogano', 'otrora', 'feraz',
                  'maguer', 'soñar', 'sonar', 'empero', 'feligrés', 'feligres',
                  'gallardo', 'hueste'],
    'extranjerismos': ['software', 'hardware', 'marketing', 'blog', 'e-mail',
                       'email', 'hobby', 'shock', 'standard', 'target',
                       'buffer', 'cookie'],
    'terminos_recientes': ['selfi', 'selfie', 'app', 'hashtag', 'streaming',
                           'viral', 'meme', 'post', 'wifi', 'smartphone',
                           'podcast', 'influencer'],
}

# Pleonasmos: siempre candidatos, salvo que formen parte de una cita literal.
# Lista CORTA y conservadora: solo lo que casi nunca es correcto en prosa
# (no se incluyen «muy bien» o «de que», que son correctos en su contexto:
# marcarlos produciría falsos positivos).
PLEONASMOS = ('muy mucho', 'subir arriba', 'bajar abajo', 'salir afuera',
              'entrar adentro', 'el día de hoy', 'el dia de hoy')

# Tipologías de hallazgo: qué significa cada uno para el autor.
TIPO_DUPLICADO = 'duplicacion_involuntaria'
TIPO_PLEONASMO = 'pleonasmo'
TIPO_REPETICION_DEFECTO = 'repeticion_no_justificada'
TIPO_REPETICION_RECURSO = 'repeticion_con_funcion'
TIPO_FRECUENCIA_ALTA = 'frecuencia_alta_relativa'
TIPO_NOMBRE_PROPIO = 'nombre_propio'
TIPO_ESTRUCTURA = 'elemento_estructural'
TIPO_VERBO_HABLA = 'atribucion_de_dialogo'

_RE_PALABRA = re.compile(r'\b([A-Za-zÁÉÍÓÚÜÑáéíóúüñ]{2,})\b')
_RE_DUP = re.compile(r'\b([A-Za-zÁÉÍÓÚÜÑáéíóúüñ]{2,})(\s+)\1\b', re.I)

# ── capa IA: mismos parámetros calibrados que en Editorial (medidos) ────
# v3.18.1: el modelo lo decide el catálogo (backend/modelos_ia.py).
def _modelo_texto():
    try:
        import modelos_ia
        return modelos_ia.modelo_texto()
    except Exception:
        return "stepfun-ai/step-5-preview"


NVIDIA_MODELO = _modelo_texto()
NVIDIA_ENDPOINT = "https://integrate.api.nvidia.com/v1/chat/completions"
NVIDIA_MAX_TOKENS = 4096
_PROMPT_LITERARIO = (
    "Eres un editor literario profesional. Lee el manuscrito que te envío y "
    "devuelve SOLO un objeto JSON con esta forma exacta:\n"
    '{"valoracion_general": "texto de 2 a 4 frases",'
    '"registro": "coloquial|culto|neutro|mixto",'
    '"voz_narrativa": "descripcion breve de la voz y su coherencia",'
    '"fortalezas": ["hasta 4, cada una con su motivo"],'
    '"riesgos": ["hasta 4, cada una con su motivo"],'
    '"repeticiones_deliberadas": ["palabra o expresion que funciona como recurso"],'
    '"repeticiones_involuntarias": ["palabra o expresion que sobra"],'
    '"personajes_principales": ["nombres"],'
    '"capitulo_clave": "numero o titulo del capitulo donde cambia la historia"}\n'
    "Reglas: no inventes personajes ni hechos que no esten en el texto; si algo "
    "no se puede saber, dilo; no corrijas la ortografia del original; no "
    "resumas la trama; cita solo fragmentos que existan de verdad.")


# ═══════════════════════════════════════════════════════════════════════
#  UTILIDADES
# ═══════════════════════════════════════════════════════════════════════

def _palabras(texto):
    return [m.group(0) for m in re.finditer(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ']+", texto)]


def _n_palabras(texto):
    return len(_palabras(texto))


def _normaliza(s):
    return re.sub(r'\s+', ' ', s).strip().lower()


def _contexto(texto, inicio, fin, margen=110):
    """Frase o fragmento legible alrededor de un hallazgo (no un «…palabra…»)."""
    a = max(0, inicio - margen)
    b = min(len(texto), fin + margen)
    ini_frase = texto.rfind('.', a, inicio)
    if ini_frase == -1:
        ini_frase = texto.rfind('\n', a, inicio)
    if ini_frase != -1:
        a = ini_frase + 1
    fin_frase = texto.find('.', fin, b)
    if fin_frase == -1:
        fin_frase = texto.find('\n', fin, b)
    if fin_frase != -1:
        b = fin_frase + 1
    trozo = re.sub(r'\s+', ' ', texto[a:b]).strip()
    return trozo if len(trozo) <= 260 else trozo[:257] + '…'


class _Capitulos:
    """Posiciones de capítulo + numero para ubicar cada hallazgo."""

    def __init__(self, texto):
        caps = _ed.capitulos(texto) or [
            {"inicio": 0, "fin": len(texto), "numero": None, "texto": texto}]
        self.pos = [c["inicio"] for c in caps]
        self.num = [c.get("numero") for c in caps]
        self.titulos = [c.get("titulo") for c in caps]
        self.total = len(caps)

    def de(self, pos):
        i = bisect.bisect_right(self.pos, pos) - 1
        if i < 0:
            return None
        return self.num[i]

    def lista(self):
        return [{"numero": n, "titulo": t} for n, t in
                zip(self.num, self.titulos)]


def _distribucion(posiciones):
    """Dispersión de un elemento: nº de capítulos y salto medio entre usos."""
    if not posiciones:
        return {"capitulos": 0, "salto_medio": None}
    saltos = [b - a for a, b in zip(posiciones, posiciones[1:])]
    return {
        "capitulos": len(set(posiciones)),
        "salto_medio": (sum(saltos) / len(saltos)) if saltos else None,
    }


# ═══════════════════════════════════════════════════════════════════════
#  DETECCIÓN POR CATEGORÍAS
# ═══════════════════════════════════════════════════════════════════════

def _detectar_categoria(texto, claves, caps):
    """Apariciones reales de cada clave, con capítulo y contexto."""
    salida = []
    for p in claves:
        if ' ' in p:
            buscador = [(m.start(), m.end()) for m in
                        re.finditer(re.escape(p), texto, re.I)]
        else:
            buscador = [(m.start(), m.end()) for m in
                        re.finditer(r'\b' + re.escape(p) + r'\b', texto,
                                    re.I)]
        for a, b in buscador:
            salida.append({
                'texto': texto[a:b], 'inicio': a, 'fin': b,
                'capitulo': caps.de(a),
                'contexto': _contexto(texto, a, b),
            })
    salida.sort(key=lambda d: d['inicio'])
    return salida


def duplicados(texto, caps):
    """Palabra repetida seguida y pleonasmos, con su valoración.

    «extraño extraño» y «nada nada» se marcan como candidatos reales, pero
    declarando el tipo; un pleonasmo dentro de una cita o de un diálogo se
    señala igualmente (el autor decide), nunca se oculta.
    """
    salida = []
    for m in _RE_DUP.finditer(texto):
        a, b = m.start(), m.end()
        salida.append({
            'texto': m.group(0), 'inicio': a, 'fin': b,
            'capitulo': caps.de(a), 'contexto': _contexto(texto, a, b),
            'tipo': TIPO_DUPLICADO,
        })
    low = texto.lower()
    for pleo in PLEONASMOS:
        for m in re.finditer(re.escape(pleo), low):
            a, b = m.start(), m.end()
            salida.append({
                'texto': texto[a:b], 'inicio': a, 'fin': b,
                'capitulo': caps.de(a), 'contexto': _contexto(texto, a, b),
                'tipo': TIPO_PLEONASMO,
            })
    salida.sort(key=lambda d: d['inicio'])
    return salida


def frases_repetidas(texto, caps, minimo=3, maximo=40):
    """Frases que se repiten, con su distribución y su valoración.

    Una frase repetida en varios capítulos, en boca de un personaje o como
    estribillo es un RECURSO; la misma frase repetida en el mismo capítulo,
    seguida, es un defecto. Se publica la diferencia con datos (nº de
    capítulos, salto medio, contexto), no con una regla ad hoc.
    """
    vistas = {}
    inicio = 0
    for m in re.finditer(r'[.!?…]', texto):
        pos = m.start()
        tramo = texto[inicio:pos + 1]
        corte = tramo.rfind('\n')
        ini = inicio + corte + 1 if corte >= 0 else inicio
        frase = _normaliza(texto[ini:pos + 1])
        if len(frase) >= 25:
            vistas.setdefault(frase, []).append(ini)
        inicio = pos + 1
    salida = []
    for frase, posiciones in vistas.items():
        if len(posiciones) < minimo:
            continue
        dist = _distribucion(posiciones)
        if dist['capitulos'] >= 2:
            tipo = TIPO_REPETICION_RECURSO
        else:
            tipo = TIPO_REPETICION_DEFECTO
        caps_lista = []
        for p in posiciones:
            n = caps.de(p)
            if n is not None and n not in caps_lista:
                caps_lista.append(n)
        salida.append({
            'frase': frase[:90], 'veces': len(posiciones),
            'capitulos': dist['capitulos'],
            'capitulos_lista': caps_lista,
            'salto_medio': dist['salto_medio'],
            'tipo': tipo,
            'contextos': [_contexto(texto, p, p + len(frase))
                          for p in posiciones[:3]],
        })
    salida.sort(key=lambda x: -x['veces'])
    return salida[:maximo]


def _funcionales():
    """Palabras funcionales del proyecto (conectores, auxiliares, tildes…).

    Se REUTILIZA la lista de `app` (`PALABRAS_FUNCIONALES`) en lugar de
    mantener una segunda copia: sin ella, «pero», «todo» o «había» se
    publicaban como repeticiones de estilo y generaban falsos positivos.
    """
    lista = _de_app('PALABRAS_FUNCIONALES')
    return set(lista) if lista else set()


def frecuencias(texto, caps, n_top=12):
    """Palabras frecuentes CLASIFICADAS, con densidad relativa.

    Sin umbrales absolutos: la comparación es con el propio documento (la
    densidad de las 10 palabras de contenido más frecuentes), de modo que un
    manuscrito largo no genera falsos positivos por el mero tamaño.
    """
    n_pal = max(1, _n_palabras(texto))
    funcionales = _funcionales()
    nombres = _clasificar_nombres(texto)
    freq = {}
    posiciones = {}
    for m in _RE_PALABRA.finditer(texto):
        w = m.group(1)
        baja = w.lower()
        if len(baja) < 4 or baja in funcionales:
            continue
        freq[baja] = freq.get(baja, 0) + 1
        posiciones.setdefault(baja, []).append(m.start())
    if not freq:
        return {'candidatas': [], 'nombres_propios': [], 'andamiaje': [],
                'habla': [], 'total_palabras': n_pal}
    salida = {'candidatas': [], 'nombres_propios': [], 'andamiaje': [],
              'habla': [], 'total_palabras': n_pal}
    orden = sorted(freq.items(), key=lambda x: -x[1])
    # umbral RELATIVO: densidad media de las 10 palabras de contenido más
    # frecuentes. Un manuscrito de 80.000 palabras no se penaliza por tener
    # 40 apariciones de una palabra.
    top10 = [1000.0 * c / n_pal for _, c in orden[:10]]
    referencia = sum(top10) / len(top10) if top10 else 0.0
    for w, c in orden[:120]:
        densidad = 1000.0 * c / n_pal
        if w in PALABRAS_ANDAMIAJE:
            destino = 'andamiaje'
            tipo = TIPO_ESTRUCTURA
        elif w in PALABRAS_HABLA:
            destino = 'habla'
            tipo = TIPO_VERBO_HABLA
        elif w in nombres:
            destino = 'nombres_propios'
            tipo = TIPO_NOMBRE_PROPIO
        else:
            destino = 'candidatas'
            tipo = TIPO_FRECUENCIA_ALTA
        # una palabra que aparece sobre todo en líneas de titular o de
        # rótulo es ESTRUCTURA, no repetición de estilo (medido: «DOCUMENTO»
        # del documento de referencia salía como repetición candidata)
        en_titular = sum(1 for p in posiciones[w]
                         if _linea_titular(texto, p))
        if destino == 'candidatas' and en_titular * 2 >= len(posiciones[w]):
            destino = 'andamiaje'
            tipo = TIPO_ESTRUCTURA
        dist = _distribucion(posiciones[w])
        salida[destino].append({
            'palabra': w, 'veces': c, 'densidad': round(densidad, 2),
            'capitulos': dist['capitulos'],
            'salto_medio': dist['salto_medio'], 'tipo': tipo,
            'capitulo_primero': caps.de(posiciones[w][0]),
            'exceso_relativo': (round(densidad / referencia, 2)
                                if referencia else None),
            'contextos': [_contexto(texto, p, p + len(w))
                          for p in posiciones[w][:2]],
        })
    # cada bloque se recorta a su tope
    for k, tope in (('candidatas', n_top * 2), ('nombres_propios', n_top),
                    ('andamiaje', 6), ('habla', 6)):
        salida[k] = salida[k][:tope]
    return salida


def _senal_sujeto(texto, pos_fin):
    """¿La palabra que termina en `pos_fin` actúa como SUJETO de un verbo en
    3.ª persona del singular? (señal de que ES un nombre propio)

    Regla lingüística general: en español el sujeto precede al verbo DENTRO
    de su propia cláusula. Por eso la búsqueda se limita al segmento que va
    desde la palabra hasta el primer signo que cierra la cláusula (punto,
    coma, punto y coma, dos puntos, cierre de cita o salto de línea). Buscar
    más lejos atribuía a la palabra el verbo de OTRA cláusula: «—Todo está
    listo… y todo el mundo lo sabía» tomaba «sabía», cuyo sujeto es «todo el
    mundo», y publicaba «Todo» como nombre propio.

    Otras señales morfológicas del español (no listas de palabras):

      · verbo con clase semántica (comunicación, movimiento, cognición,
        percepción, afecto, cambio) o pretérito en «-ó» tras el nombre:
        sujeto agente («—Clara escribió…», «Vega murmuró…»);
      · «-mos»/«-íamos»: 1.ª persona del plural («tenemos», «deberíamos»),
        nunca el verbo de un nombre propio en esa posición;
      · «-ía» pelado NO vale (adverbios: «todavía», «alegría»): solo si el
        motor lo reconoce como imperfecto;
      · auxiliar + participio («ha ocurrido») no decide;
      · si la palabra va seguida inmediatamente de coma es un adjunto o un
        vocativo, no un sujeto: sin evidencia de sujeto se devuelve None
        (los vocativos se detectan por su propia señal);
      · un inciso del narrador («—Clara —dijo él— escribió…») se salta: el
        verbo principal está tras la raya de cierre.

    Devuelve True / False / None (None = no hay evidencia suficiente).
    """
    ventana = texto[pos_fin:pos_fin + 160]
    if not ventana.strip():
        return None
    # la cita se analiza DENTRO de sus comillas: «protestó Clara» es del
    # narrador, no del sujeto de la cita
    for cierre_cita in ('»', '”', '"'):
        corte = ventana.find(cierre_cita)
        if corte != -1:
            ventana = ventana[:corte]
    limpia = ventana.lstrip()
    if limpia[:1] in ('—', '–'):        # inciso con raya: tras el cierre
        resto = limpia[1:]
        cierre = max(resto.find('—', 1), resto.find('–', 1))
        if cierre != -1:
            limpia = resto[cierre + 1:].lstrip()
    if limpia[:1] in (',',):
        # adjunto o vocativo («Quizá, pensó Iker, ahora…»): no es sujeto
        return None
    # la cláusula de la palabra: hasta el primer signo que la cierra
    corte_clausula = len(limpia)
    for signo in ('.', '!', '?', '…', ',', ';', ':', '\n'):
        pos = limpia.find(signo)
        if pos != -1 and pos < corte_clausula:
            corte_clausula = pos
    clausula = limpia[:corte_clausula]
    tokens = [m.group(0) for m in
              re.finditer(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ]{3,}", clausula)][:4]
    if not tokens:
        return None
    # «Fuera, el viento movía las ramas»: el sujeto es «el viento», la
    # mayúscula inicial es un adjunto. Un determinante inmediato deshace la
    # señal (los nombres propios no los llevan).
    if tokens[0].lower() in _DETERMINANTES:
        return False
    for p in tokens:
        baja = p.lower()
        if baja in ('que', 'para', 'como', 'cuando', 'donde', 'porque',
                    'pero', 'aunque', 'pues', 'aun', 'algo', 'bien',
                    'siempre', 'nunca', 'luego', 'despues', 'después',
                    'eso', 'esto', 'aquel', 'aquella', 'ello'):
            continue
        if baja in ('ha', 'han', 'he', 'hay', 'fue', 'es', 'son', 'ella',
                    'el', 'ellos'):
            continue                      # auxiliar/pronombre: no decide
        if baja.endswith('mos') or baja.endswith('íamos') \
                or baja.endswith('imos'):
            return False                  # 1.ª persona del plural
        if baja.endswith(_SUFIJOS_NOMINALES):
            continue      # sustantivo derivado: no es verbo conjugado
        if baja.endswith(('ado', 'ido', 'to', 'so', 'cho')) \
                and len(baja) > 4:
            continue                      # participio: no decide solo
        clase = _ed.clase_verbal(p)
        tiempo = _ed.tiempo_verbal(p)
        if clase is not None:
            return True                   # verbo con clase semántica
        if baja.endswith('ó'):
            return True                   # pretérito simple 3.ª persona
        if tiempo == 'imperfecto' and (baja.endswith('ba')
                                      or baja.endswith('ía')):
            return True
    return None


# Sufijos que forman SUSTANTIVOS derivados en español: un sustantivo no es
# nunca el verbo conjugado que la señal de sujeto busca. Sin esto, el léxico
# del motor (que contiene «verdad» como forma de percepción) hacía que
# «Nada de eso era verdad» publicara «Nada» como nombre propio.
_SUFIJOS_NOMINALES = ('dad', 'tad', 'ción', 'cion', 'sión', 'sion',
                      'miento', 'mientos', 'anza', 'anza', 'encia', 'ancia',
                      'aje', 'ura', 'eza', 'ismo', 'ista', 'idor', 'edora',
                      'edor', 'ero', 'era', 'ista')

# Preposiciones del español (categoría gramatical cerrada): los nombres
# propios aparecen tras ellas («con Clara», «de Andrea»), y las palabras
# comunes no se capitalizan en esa posición.
_PREPOSICIONES = ('a', 'ante', 'bajo', 'cabe', 'con', 'contra', 'de',
                  'desde', 'durante', 'en', 'entre', 'hacia', 'hasta',
                  'mediante', 'para', 'por', 'según', 'segun', 'sin',
                  'sobre', 'tras')

# Determinantes: un nombre propio no los lleva («La casa» no es nombre).
_DETERMINANTES = {'la', 'el', 'los', 'las', 'un', 'una', 'unos', 'unas',
                  'lo', 'al', 'del', 'esta', 'este', 'estas', 'estos',
                  'esa', 'ese', 'esas', 'esos', 'aquella', 'aquel',
                  'nuestra', 'nuestro', 'vuestra', 'vuestro'}


def _linea_titular(texto, pos):
    """¿La mayúscula está en una línea de TITULAR?

    «DOCUMENTO DE PRUEBA — ANÁLISIS LITERARIO AVANZADO»: la mayoría de sus
    palabras van en mayúscula, así que la mayúscula no indica nombre propio
    sino un cartel. Regla general (proporción de mayúsculas de la línea), no
    una lista de títulos. Una línea de prosa con varias oraciones tiene
    puntuación de cierre; un titular, no.
    """
    inicio_linea = texto.rfind('\n', 0, pos)
    inicio_linea = 0 if inicio_linea == -1 else inicio_linea + 1
    fin_linea = texto.find('\n', pos)
    fin_linea = len(texto) if fin_linea == -1 else fin_linea
    linea = texto[inicio_linea:fin_linea]
    if re.search(r'[.!?](?:\s|$)', linea):
        return False
    palabras_linea = re.findall(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ]{3,}", linea)
    if len(palabras_linea) < 4:
        return False
    mayus = sum(1 for w in palabras_linea if w[:1].isupper())
    return mayus * 2 >= len(palabras_linea)


def _atribuciones(texto):
    """Verbos de atribución de diálogo («… —dijo Clara», «respondió Vega»).

    Se REUTILIZA el patrón del motor editorial cuando existe
    (`_RE_ATRIBUCION`): un mismo fenómeno gramatical no se implementa dos
    veces con criterios distintos.
    """
    nombres = set()
    patron = getattr(_ed, '_RE_ATRIBUCION', None)
    if patron is None:
        return nombres
    try:
        for m in patron.finditer(texto):
            for parte in m.group(1).split():
                if len(parte) >= 4:
                    nombres.add(parte.lower())
    except Exception:
        return set()
    return nombres


def _es_url_o_identificador(texto, inicio, fin):
    """¿La palabra forma parte de una URL o de un identificador técnico?

    Señal general por el contexto inmediato (no una lista de tecnologías):
    «https://…», «www.…», un punto antes (sub.dominio), una barra después o
    un punto después (fichero.json). Medido: sin esto, el manuscrito de
    Vega/Iker publicaba «https», «json» y «kubernetes» como nombres propios.
    """
    antes = texto[max(0, inicio - 8):inicio]
    despues = texto[fin:fin + 6]
    if re.search(r'(?:https?://|www\.|\.[a-z]{2,}/)$', antes, re.I):
        return True
    if re.match(r'^://', despues):
        return True
    if re.match(r'^[\./]', despues) and not re.match(r'^\.[\s,;:]', despues):
        return True
    return False


def _vocativos(texto, comunes):
    """Nombres propios usados como VOCATIVO («—Clara, ven aquí»).

    No vale cualquier mayúscula seguida de coma: «Quizá, pensó Iker, ahora…»
    es un inciso del narrador tras un adjunto. Tres filtros generales:
      · la palabra no debe existir en minúscula no inicial (una palabra
        funcional como «mientras» o «nada» aparece así, y «Mientras tanto,»
        no es una llamada a nadie);
      · tras la coma no debe venir un determinante («Fuera, el viento…») ni
        un infinitivo («Primero, aislar el nodo»);
      · si tras la coma viene un verbo de habla o de pensamiento seguido de
        un nombre o un pronombre, es un inciso del narrador.
    """
    salida = set()
    for m in re.finditer(r'\b([A-ZÁÉÍÓÚÜÑ][a-záéíóúüñ]{3,})\s*,', texto):
        palabra = m.group(1).lower()
        if len(palabra) < 4 or palabra in comunes:
            continue
        tras = texto[m.end():m.end() + 60]
        # se capturan también las palabras de 2 letras: «Fuera, el viento…»
        # necesita ver «el» para saber que no es una llamada
        tokens = [t.group(0) for t in
                  re.finditer(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ]{2,}", tras)][:2]
        if not tokens:
            salida.add(palabra)
            continue
        primero = tokens[0].lower()
        if primero in _DETERMINANTES:
            continue
        # «—Hola, Clara»: el vocativo es Clara, no «Hola». Si tras la coma
        # viene otra palabra mayúscula, la anterior no es una llamada.
        if tokens[0][:1].isupper():
            continue
        if primero.endswith(('ar', 'er', 'ir')) and len(primero) >= 5:
            continue
        if _ed.clase_verbal(primero) in ('comunicacion', 'cognicion'):
            segundo = tokens[1].lower() if len(tokens) > 1 else ''
            if segundo in ('él', 'ella', 'yo', 'ellos', 'ella') \
                    or (len(tokens) > 1 and tokens[1][:1].isupper()):
                continue                  # inciso del narrador, no vocativo
        salida.add(palabra)
    return salida


def _clasificar_nombres(texto):
    """Conjunto de palabras del manuscrito que son NOMBRES PROPIOS.

    Causa raíz: la mayúscula por SÍ sola no identifica un nombre. En español
    la mayúscula es obligatoria al abrir una oración o una intervención
    («—Ahora tenemos que irnos», «Nada ha ocurrido»), así que la POSICIÓN de
    la mayúscula confunde mayúscula ortográfica con mayúscula de nombre.

    Cuatro señales independientes (ninguna es una lista de palabras del
    dominio ni una excepción por documento):

      A. La palabra aparece alguna vez con mayúscula en posición NO inicial
         («dijo Clara», «de Andrea») y nunca en minúscula no inicial: nombre.
      B. Aparece en minúscula en posición no inicial («no dijo nada»): es
         palabra común que a veces se capitaliza por posición: NO nombre.
      C. Solo aparece al inicio (mayúscula inicial): se exige CORROBORACIÓN,
         porque la posición inicial es ambigua por naturaleza:
           · atribución de diálogo («—Clara —dijo él—…» → «dijo Clara»);
           · vocativo («—Clara, ven»);
           · la misma palabra mayúscula inicial en ≥2 capítulos distintos y
             con verbo de acción tras ella (`_senal_sujeto`).
      D. Si no hay corroboración, el resultado es AMBIGUO y el motor NO
         publica la palabra como nombre: no se inventa un personaje por una
         mayúscula.
    """
    mayus_no_ini = set()
    minus_no_ini = set()
    mayus_ini = set()
    pos_fin = {}
    pos_inicio = {}
    previos = {}
    caps_ini = {}

    def _pos_no_inicial(pos):
        antes = texto[max(0, pos - 3):pos]
        # Signos que ABREN oración o intervención: la mayúscula que viene
        # detrás es obligatoria, no de nombre. Incluye las comillas
        # tipográficas («“Todo bien”») y el ASCII, la raya, la apertura de
        # interrogación y exclamación, y los dos puntos.
        return not re.search(
            r"""(?:[.!?…:;]\s*$|^\s*$|[\n—–«»“”¿¡"'`]\s*$)""", antes)

    def _previo_no_determinante(pos):
        antes = texto[max(0, pos - 12):pos].lower()
        m = re.search(r'([a-záéíóúüñ]{2,4})\s*$', antes)
        if not m:
            return True
        return m.group(1) not in _DETERMINANTES

    def _previo_de_nombre(pos):
        """¿La mayúscula está en una posición TÍPICA de nombre propio?

        En español los nombres propios aparecen tras una preposición («con
        Clara», «de Andrea») o como destinatario de un verbo de habla
        («dijo Vega»). Una palabra común no se capitaliza ahí. Señal por
        categorías gramaticales, no por listas de palabras.
        """
        antes = texto[max(0, pos - 24):pos].lower()
        m = re.search(r'([a-záéíóúüñ]{3,})\s*$', antes)
        if m:
            if m.group(1) in _PREPOSICIONES:
                return True
            if _ed.clase_verbal(m.group(1)) in ('comunicacion', 'cognicion'):
                return True
        return False

    for m in _RE_PALABRA.finditer(texto):
        w = m.group(1)
        baja = w.lower()
        if len(baja) < 4:
            continue
        if _linea_titular(texto, m.start(1)):
            continue                      # cartel o titular: no es prosa
        # URL o identificador técnico («https://…», «www.…», «app/v1»): no es
        # una palabra del manuscrito, aunque vaya entre espacios.
        if _es_url_o_identificador(texto, m.start(1), m.end(1)):
            continue
        if _pos_no_inicial(m.start(1)):
            if w[:1].isupper():
                mayus_no_ini.add(baja)
                pos_fin[baja] = m.end(1)
                pos_inicio[baja] = m.start(1)
                previos[baja] = _previo_no_determinante(m.start(1))
            else:
                minus_no_ini.add(baja)
        elif w[:1].isupper():
            mayus_ini.add(baja)
            pos_fin.setdefault(baja, m.end(1))
            previos.setdefault(baja, _previo_no_determinante(m.start(1)))
            caps_ini.setdefault(baja, []).append(m.start(1))

    atribuidas = _atribuciones(texto)
    vocativos = _vocativos(texto, minus_no_ini)
    mapa_caps = _Capitulos(texto)

    nombres = set()
    # A · mayúscula en posición no inicial
    for w in mayus_no_ini:
        if not previos.get(w, True):
            continue
        if w not in minus_no_ini:
            nombres.add(w)
            continue
        # HOMONIMIA: la misma palabra existe como nombre propio y como
        # palabra común («Clara» la protagonista / «el agua clara»). La
        # señal que las separa es sintáctica, no una lista: la forma
        # mayúscula actúa como sujeto de un verbo o es destinatario de una
        # atribución; el adjetivo, no.
        if (w in atribuidas or w in vocativos
                or _senal_sujeto(texto, pos_fin.get(w, 0)) is True
                or _previo_de_nombre(pos_inicio.get(w, 0))):
            nombres.add(w)
    # C (solo mayúsculas iniciales: hacen falta corroboración)
    for w in mayus_ini:
        if w in nombres or not previos.get(w, True):
            continue
        corroborada = w in atribuidas or w in vocativos
        con_verbo = _senal_sujeto(texto, pos_fin.get(w, 0)) is True
        if not corroborada and con_verbo:
            if w not in minus_no_ini:
                corroborada = True      # mayúscula consistente + sujeto agente
        # (Sin rama adicional: una palabra que también existe en minúscula no
        # inicial y que solo se ve mayúscula al principio de oración no es
        # distinguible de «Ahora comprendía» o «Nadie dijo nada». Medido: esa
        # rama publicaba «nadie», «cada» y «mientras» como nombres en los
        # tres manuscritos reales.)
        if corroborada:
            nombres.add(w)
    return nombres


def _parece_nombre_propio(texto, palabra):
    """True si `palabra` (en minúscula) es nombre propio en el manuscrito."""
    return palabra in _clasificar_nombres(texto)


def _legibilidad(texto):
    """Legibilidad: se REUTILIZA la métrica del proyecto (`app`
    Fernández-Huata) en lugar de mantener una segunda fórmula con resultados
    distintos (la captura de referencia publica 64.8/100 con esa métrica)."""
    funcion = _de_app('_legibilidad_fernandez')
    if funcion is not None:
        try:
            indice, _nivel = funcion(texto)
        except Exception:
            indice, _nivel = None, None
        if indice is not None:
            return {'indice': indice, 'nivel': _nivel_de(indice),
                    'medida': 'indice_fernandez_huerta',
                    'origen': 'metrica_del_proyecto'}
    # reserva (si app no está disponible): cálculo propio equivalente
    n_pal = max(1, _n_palabras(texto))
    oraciones = max(1, len(re.findall(r'[.!?…]', texto)))
    silabas = sum(_silabas(p) for p in _palabras(texto))
    p = silabas / n_pal * 100
    f = oraciones / n_pal * 100
    fh = 206.84 - 0.60 * p - 1.02 * f
    fh = max(0, min(100, fh))
    return {'indice': round(fh, 1), 'nivel': _nivel_de(fh),
            'medida': 'indice_fernandez_huerta', 'origen': 'motor_literario'}


def _nivel_de(fh):
    if fh >= 90:
        return 'muy_facil'
    if fh >= 70:
        return 'facil'
    if fh >= 60:
        return 'algo_facil'
    if fh >= 50:
        return 'normal'
    if fh >= 30:
        return 'dificil'
    return 'muy_dificil'


def _silabas(palabra):
    grupos = re.findall(r'[aeiouáéíóúü]', palabra, re.I)
    return max(1, len(grupos))


def _riqueza_lexica(texto):
    """MATTR (media móvil): estable en textos largos, a diferencia del TTR."""
    palabras = [w.lower() for w in _palabras(texto)]
    if not palabras:
        return 0.0
    if len(palabras) <= 100:
        return round(len(set(palabras)) / len(palabras), 3)
    ventana = 100
    valores = []
    for i in range(0, len(palabras) - ventana + 1, 50):
        v = palabras[i:i + ventana]
        valores.append(len(set(v)) / ventana)
    return round(sum(valores) / len(valores), 3)


# ═══════════════════════════════════════════════════════════════════════
#  ANÁLISIS COMPLETO
# ═══════════════════════════════════════════════════════════════════════

def analizar(texto):
    """Análisis literario determinista con evidencia por elemento.

    Devuelve el mismo contrato que consumía la interfaz (`categorias`,
    `resumen_detalle_html`, `leyenda_html`, `analisis_final_html`, `resumen`,
    `legibilidad`, `riqueza_lexica`, `duplicados`, `frases_repetidas`,
    `frecuentes`, `estadisticas`, `nombres_detectados`, `elementos`) MÁS la
    estructura enriquecida que pide el rediseño: `detalle` (por categoría,
    con capítulos, contextos y valoración), `indicadores` (qué mide cada
    cifra) y `capitulos`.
    """
    import i18n as _i18n
    vacio = not (texto or '').strip()
    caps = _Capitulos(texto)
    n_pal = max(1, _n_palabras(texto))

    if vacio:
        return {
            'texto': texto[:200], 'idioma_detectado': 'pendiente',
            'categorias': {}, 'resumen_detalle_html': '',
            'leyenda_html': '', 'analisis_final_html': '',
            'resumen': _i18n.t('lit_sin_texto_plano'),
            'legibilidad': {'indice': 0, 'nivel': 'sin_datos'},
            'riqueza_lexica': 0.0, 'duplicados': [],
            'frases_repetidas': [], 'frecuentes': {},
            'estadisticas': {}, 'nombres_detectados': [], 'elementos': [],
            'detalle': [], 'indicadores': [], 'capitulos': caps.lista(),
            'ia_disponible': ia_literaria_disponible(),
        }

    categorias = {}
    for cat, claves in CATEGORIAS.items():
        encontrados = _detectar_categoria(texto, claves, caps)
        if encontrados:
            categorias[cat] = encontrados
    dups = duplicados(texto, caps)
    if dups:
        categorias['duplicados'] = dups
    reps = frases_repetidas(texto, caps)
    freq = frecuencias(texto, caps)

    # ── REPETICIONES: solo lo que se repite MÁS de lo que el propio
    #    documento justifica (densidad relativa). Antes eran las mismas 355
    #    marcas que «frecuencia»: un doble recuento que la auditoría del
    #    proyecto ya había corregido en otra caja. ──
    referencia = 0.0
    top10 = [f['densidad'] for f in freq['candidatas'][:10]]
    if top10:
        referencia = sum(top10) / len(top10)
    rep_rangos = []
    for f in freq['candidatas']:
        if not f.get('exceso_relativo') or f['exceso_relativo'] < 1.2:
            continue
        for m in re.finditer(r'\b' + re.escape(f['palabra']) + r'\b', texto,
                             re.I):
            rep_rangos.append({'texto': m.group(0), 'inicio': m.start(),
                               'fin': m.end(), 'capitulo': caps.de(m.start()),
                               'contexto': _contexto(texto, m.start(), m.end()),
                               'tipo': f['tipo']})
    if rep_rangos:
        categorias['repeticiones'] = rep_rangos

    # ── FRECUENCIA: las palabras de contenido más densas del documento
    #    (informativo, no es un error por sí mismo). ──
    frec_alta = []
    for f in freq['candidatas']:
        for m in re.finditer(r'\b' + re.escape(f['palabra']) + r'\b', texto,
                             re.I):
            frec_alta.append({'texto': m.group(0), 'inicio': m.start(),
                              'fin': m.end(), 'capitulo': caps.de(m.start()),
                              'contexto': _contexto(texto, m.start(), m.end()),
                              'tipo': f['tipo']})
    if frec_alta:
        categorias['frecuencia'] = frec_alta

    # ── detalle por categoría (lo que pide el panel) ──
    detalle = []
    etiquetas = {
        'duplicados': 'cat_duplicados', 'repeticiones': 'cat_repeticiones',
        'frecuencia': 'cat_frecuencia', 'coloquialismos': 'cat_coloquialismos',
        'vulgarismos': 'cat_vulgarismos', 'tecnicismos': 'cat_tecnicismos',
        'cultismos': 'cat_cultismos', 'latinismos': 'cat_latinismos',
        'modismos': 'cat_modismos', 'arcaismos': 'cat_arcaismos',
        'extranjerismos': 'cat_extranjerismos',
        'terminos_recientes': 'cat_terminos_recientes',
    }
    explicaciones = {
        'duplicados': 'def_duplicados',
        'repeticiones': 'def_repeticiones',
        'frecuencia': 'def_frecuencia',
        'coloquialismos': 'def_coloquialismos',
        'vulgarismos': 'def_vulgarismos',
        'tecnicismos': 'def_tecnicismos',
        'cultismos': 'def_cultismos',
        'latinismos': 'def_latinismos',
        'modismos': 'def_modismos',
        'arcaismos': 'def_arcaismos',
        'extranjerismos': 'def_extranjerismos',
        'terminos_recientes': 'def_terminos_recientes',
    }
    for cat, datos in categorias.items():
        caps_vistos = []
        for d in datos:
            n = d.get('capitulo')
            if n is not None and n not in caps_vistos:
                caps_vistos.append(n)
        distintas = len({str(d.get('texto', '')).casefold() for d in datos})
        detalle.append({
            'categoria': cat,
            'clave_nombre': etiquetas.get(cat, 'cat_' + cat),
            'clave_explicacion': explicaciones.get(cat, 'def_' + cat),
            # texto ya traducido: la interfaz no tiene por qué conocer las
            # claves internas (el idioma llega en la cabecera X-LDS-Idioma)
            'nombre': _i18n.t(etiquetas.get(cat, 'cat_' + cat)),
            'explicacion': _i18n.t(explicaciones.get(cat, 'def_' + cat)),
            'apariciones': len(datos),
            'distintas': distintas,
            'capitulos': caps_vistos,
            'elementos': [
                {'texto': d.get('texto', '')[:40],
                 'capitulo': d.get('capitulo'),
                 'contexto': d.get('contexto', ''),
                 'tipo': d.get('tipo')}
                for d in datos[:8]],
        })

    # ── indicadores con su significado (evita dobles recuentos) ──
    leg = _legibilidad(texto)
    ttr = _riqueza_lexica(texto)
    total_marcas = sum(len(v) for v in categorias.values())
    indicadores = [
        {'clave': 'lit_legibilidad', 'valor': leg['indice'],
         'mostrar': f"{leg['indice']}/100", 'detalle_clave': 'ind_legibilidad',
         'nivel': leg['nivel'],
         'nivel_texto': _i18n.t('niv_' + leg['nivel'])},
        {'clave': 'lit_riqueza', 'valor': ttr, 'mostrar': str(ttr),
         'detalle_clave': 'ind_riqueza'},
        {'clave': 'lit_elementos', 'valor': total_marcas,
         'mostrar': str(total_marcas), 'detalle_clave': 'ind_elementos',
         'nivel': 'sin_datos' if total_marcas == 0 else 'normal'},
        {'clave': 'lit_duplicados', 'valor': len(dups),
         'mostrar': str(len(dups)), 'detalle_clave': 'ind_duplicados',
         'nivel': 'normal' if dups else 'sin_datos'},
        {'clave': 'lit_frases', 'valor': len(reps), 'mostrar': str(len(reps)),
         'detalle_clave': 'ind_frases', 'nivel': 'sin_datos' if not reps else
         ('recurso' if any(r['tipo'] == TIPO_REPETICION_RECURSO for r in reps)
          else 'revisar')},
    ]

    # ── HTML legado (se mantiene: la interfaz antigua sigue funcionando) ──
    resumen_detalle_html = _html_resumen(texto, categorias, dups, reps, freq,
                                         n_pal)
    leyenda_html = _html_leyenda(categorias)
    analisis_final_html = _html_final(categorias, leg, ttr, reps, dups, n_pal)

    # ── idioma (heurística real) ──
    low = texto.lower()
    p_es = sum(low.count(m) for m in (' de ', ' que ', ' la ', ' el ', ' en '))
    p_en = sum(low.count(m) for m in (' the ', ' and ', ' of ', ' to ', ' in '))
    idioma = 'espanol' if p_es >= p_en else ('ingles' if p_en > 0
                                             else 'no_determinado')

    return {
        'texto': texto[:200],
        'idioma_detectado': idioma,
        'categorias': categorias,
        'resumen_detalle_html': resumen_detalle_html,
        'leyenda_html': leyenda_html,
        'analisis_final_html': analisis_final_html,
        'resumen': _i18n.t('lit_resumen_detectadas', n=len(categorias)),
        'legibilidad': dict(leg, nivel_texto=_i18n.t('niv_' + leg['nivel'])),
        'riqueza_lexica': ttr,
        'duplicados': dups,
        'frases_repetidas': reps,
        'frecuentes': freq,
        'estadisticas': {'palabras': n_pal,
                         'capitulos': caps.total,
                         'oraciones': len([1 for _ in re.finditer(r'[.!?…]',
                                                                  texto)])},
        'nombres_detectados': [f['palabra'] for f in
                               freq['nombres_propios'][:6]],
        'elementos': [{'tipo': c, 'texto': d['texto'],
                       'inicio': d['inicio'], 'capitulo': d.get('capitulo'),
                       'contexto': d.get('contexto', '')}
                      for c, lista in categorias.items()
                      for d in lista][:60],
        'detalle': detalle,
        'indicadores': indicadores,
        'capitulos': caps.lista(),
        'ia_disponible': ia_literaria_disponible(),
    }


def _html_resumen(texto, categorias, dups, reps, freq, n_pal):
    """Resumen del análisis: UNA fila por categoría, con el mismo criterio de
    recuento en todas (apariciones), más las frases que se repiten —TODAS, no
    un recorte— y la matización de que una repetición puede ser intencionada.

    Defectos reales corregidos (v3.14.0), detectados por la batería de
    auditoría v2.5.15 con el documento de referencia:
      1. las frases repetidas no aparecían en el resumen (el usuario veía 4
         categorías y ninguna frase, mientras el análisis final las citaba);
      2. los duplicados se recomendaban eliminar «sin más», sin distinguir la
         repetición deliberada (énfasis, cita, voz del personaje);
      3. el recuento de duplicados quedaba con un espacio antes de los dos
         puntos al leer el texto sin etiquetas.
    """
    import i18n as _i18n
    filas = []
    for cat in ('duplicados', 'repeticiones', 'frecuencia', 'coloquialismos',
                'vulgarismos', 'tecnicismos', 'cultismos', 'latinismos',
                'modismos', 'arcaismos', 'extranjerismos',
                'terminos_recientes'):
        datos = categorias.get(cat) or []
        if not datos:
            continue
        distintas = len({str(d.get('texto', '')).casefold() for d in datos})
        caps_vistos = []
        for d in datos:
            n = d.get('capitulo')
            if n is not None and n not in caps_vistos:
                caps_vistos.append(n)
        # número en singular o plural: «1 aparición (1 elemento distinto)»
        # frente a «54 apariciones (24 elementos distintos)». Defecto real
        # detectado en la prueba de interfaz del documento artificial
        # (v3.14.0): antes decía siempre «1 elementos distintos».
        apar = (_i18n.t('lit_detalle_apariciones_una') if len(datos) == 1
        else _i18n.t('lit_detalle_apariciones_varias',
        n=len(datos)))
        dist = (_i18n.t('lit_detalle_distintas_una') if distintas == 1
        else _i18n.t('lit_detalle_distintas_varios', n=distintas))
        detalle = '%s (%s)' % (apar, dist)

        if caps_vistos:
            detalle += ' · ' + _i18n.t('lit_detalle_caps',
                                       caps=', '.join(str(c) for c in
                                                      caps_vistos[:6]))
        filas.append(f'<li><b>{_i18n.t(_CLAVE_CAT.get(cat, cat))}</b>: '
                     f'{detalle}</li>')
    # Matización: una repetición no es un error automático (ED-17/ED-27)
    if dups:
        filas.append(
            f'<li><b>{_i18n.t("cat_duplicados")}</b>: '
            + _i18n.t('lit_resumen_dups', n=len(dups),
                      matiz=_i18n.t('lit_resumen_dups_matiz'))
            + '</li>')
    # Frases que se repiten: TODAS, con su función declarada (recurso o
    # acumulación), para que el resumen y el análisis final se correspondan
    if reps:
        piezas = []
        for r in reps:
            if r.get('tipo') == TIPO_REPETICION_RECURSO:
                tipo = _i18n.t('lit_frases_recurso')
            else:
                tipo = _i18n.t('lit_frases_defecto')
            caps = ', '.join(str(c) for c in r.get('capitulos_lista', [])
                             [:6]) if r.get('capitulos_lista') else ''
            piezas.append('«%s» ×%d (%s%s)' % (
                r['frase'][:40], r['veces'], tipo,
                ' · ' + _i18n.t('lit_detalle_caps', caps=caps) if caps else ''))
        filas.append(
            f'<li><b>{_i18n.t("lit_frases_repetidas")}</b>: '
            + '; '.join(piezas) + '</li>')
    if not filas:
        return (f'<p><b>{_i18n.t("lit_resumen")}</b></p>'
                f'<p>{_i18n.t("lit_resumen_vacio")}</p>')
    cuerpo = ''.join(filas)
    return (f'<p><b>{_i18n.t("lit_resumen")}</b></p>'
            f'<p>{_i18n.t("lit_resumen_lista")}</p><ul>{cuerpo}</ul>'
            f'<p>{_i18n.t("lit_click_detalle")}</p>')


_CLAVE_CAT = {
    'duplicados': 'cat_duplicados', 'repeticiones': 'cat_repeticiones',
    'frecuencia': 'cat_frecuencia', 'coloquialismos': 'cat_coloquialismos',
    'vulgarismos': 'cat_vulgarismos', 'tecnicismos': 'cat_tecnicismos',
    'cultismos': 'cat_cultismos', 'latinismos': 'cat_latinismos',
    'modismos': 'cat_modismos', 'arcaismos': 'cat_arcaismos',
    'extranjerismos': 'cat_extranjerismos',
    'terminos_recientes': 'cat_terminos_recientes',
}


def _html_leyenda(categorias):
    import i18n as _i18n
    bloques = [f'<p><b>{_i18n.t("lit_titulo_generico")}</b></p>']
    activas = [(c, len(v)) for c, v in categorias.items() if v]
    if not activas:
        bloques.append(f'<p>{_i18n.t("lit_leyenda_vacia")}</p>')
    for cat, cant in activas:
        bloques.append(
            f"<p><b>{_i18n.t(_CLAVE_CAT.get(cat, cat))}</b> ({cant})</p>")
    return ''.join(bloques)


def _html_final(categorias, leg, ttr, reps, dups, n_pal):
    import i18n as _i18n
    bloques = [f'<p><b>{_i18n.t("lit_titulo_generico")}</b></p>']
    if not categorias:
        bloques.append(f'<p>{_i18n.t("lit_final_vacio")}</p>')
    else:
        bloques.append(f'<p>{_i18n.t("lit_final_intro")}</p>')
    recurso = [r for r in reps if r['tipo'] == TIPO_REPETICION_RECURSO]
    defecto = [r for r in reps if r['tipo'] == TIPO_REPETICION_DEFECTO]
    if recurso or defecto:
        bloques.append(
            f"<p><b>{_i18n.t('cat_repeticiones')}</b>: "
            + _i18n.t('lit_frases_final_detalle', recurso=len(recurso),
                      defecto=len(defecto)) + '</p>')
    if dups:
          bloques.append(f"<p><b>{_i18n.t('cat_duplicados')}: "
                         f"{len(dups)}</b> "
                         + _i18n.t('lit_dup_final', n=len(dups)) + '</p>')
    bloques.append(f"<p><b>{_i18n.t('lit_legibilidad_lbl')}</b>: "
                   f"{leg['indice']}/100 ({_i18n.t('niv_' + leg['nivel'])}). "
                   + _i18n.t('lit_legibilidad_txt') + '</p>')
    bloques.append(f"<p><b>{_i18n.t('lit_mattr_lbl')}</b>: {ttr}. "
                   + _i18n.t('lit_mattr_txt') + '</p>')
    return ''.join(bloques)


# ═══════════════════════════════════════════════════════════════════════
#  CAPA IA · NVIDIA Step 5 (contraste, nunca sustituto)
# ═══════════════════════════════════════════════════════════════════════

def _clave():
    """Clave vigente (fuente única: clave_nvidia)."""
    import clave_nvidia
    return clave_nvidia.clave_nvidia()


def ia_literaria_disponible():
    """¿Hay clave de NVIDIA disponible?

    Fuente única de verdad: `clave_nvidia`. Mismo mecanismo que el motor
    Editorial, para que un solo sitio decida cómo se guarda el secreto.
    """
    import clave_nvidia
    return clave_nvidia.disponible()


def _extraer_json(t):
    if not t:
        return None
    try:
        return _json.loads(t)
    except Exception:
        pass
    i = t.find('{')
    f = t.rfind('}')
    if i >= 0 and f > i:
        try:
            return _json.loads(t[i:f + 1])
        except Exception:
            return None
    return None


def _llamar_step5(mensajes, timeout=300):
    """Llamada única a Step 5 con los parámetros calibrados en Editorial."""
    cuerpo = {"model": _modelo_texto(), "max_tokens": NVIDIA_MAX_TOKENS,
              "temperature": 0.1, "reasoning_effort": "low",
              "messages": mensajes}
    t0 = time.time()
    for intento in range(2):
        try:
            req = urllib.request.Request(
                NVIDIA_ENDPOINT, data=_json.dumps(cuerpo).encode(),
                method="POST",
                headers={"Content-Type": "application/json",
                         "Authorization": "Bearer " + _clave()})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                d = _json.loads(r.read().decode())
            bruto = (d["choices"][0]["message"].get("content") or "").strip()
            respuesta = _extraer_json(bruto)
            if respuesta is None:
                return None, "la IA no devolvió un JSON válido"
            respuesta["_duracion"] = round(time.time() - t0, 1)
            respuesta["_intentos"] = intento + 1
            return respuesta, None
        except urllib.error.HTTPError as e:
            try:
                detalle = e.read().decode()[:160]
            except Exception:
                detalle = ""
            if 400 <= e.code < 500:
                return None, "HTTP %s: %s" % (e.code, detalle)
            ultimo = "HTTP %s: %s" % (e.code, detalle)
        except Exception as e:
            ultimo = str(e)[:160]
        if intento == 0:
            time.sleep(2)
    return None, ultimo or "timeout"


def ia_literaria(texto, max_caracteres=26000, timeout=300):
    """Lectura literaria de Step 5. No lanza nunca; si falla, devuelve None
    con el motivo y el análisis local se publica igual."""
    if not ia_literaria_disponible():
        return None, "clave NVIDIA no disponible"
    recortado = False
    if len(texto) > max_caracteres:
        texto = texto[:max_caracteres]
        recortado = True
    respuesta, motivo = _llamar_step5([
        {"role": "system", "content": _PROMPT_LITERARIO},
        {"role": "user", "content": texto}], timeout=timeout)
    if respuesta is not None:
        respuesta["_recortado"] = recortado
    return respuesta, motivo


def ia_literaria_por_capitulos(texto, caps, max_caracteres=9000, solape=600,
                               timeout=300):
    """Manuscritos largos: lectura por capítulos con solape, síntesis
    intermedia y valoración global final. Nunca se pierde la continuidad
    (los capítulos se solapan) ni se manda un fragmento aislado sin contexto.

    Devuelve ({global, capitulos, motivo}|None, motivo).
    """
    if not ia_literaria_disponible():
        return None, "clave NVIDIA no disponible"
    caps = caps or [{"numero": None, "titulo": None, "texto": texto}]
    # capítulos demasiado largos se parten en bloques solapados
    bloques = []
    for c in caps:
        t = c.get("texto") or ""
        if len(t) <= max_caracteres:
            bloques.append({"numero": c.get("numero"),
                            "titulo": c.get("titulo"),
                            "texto": t, "inicio": c.get("inicio")})
        else:
            i = 0
            while i < len(t):
                bloques.append({
                    "numero": c.get("numero"), "titulo": c.get("titulo"),
                    "texto": t[i:i + max_caracteres + solape],
                    "inicio": (c.get("inicio") or 0) + i})
                i += max_caracteres
    if not bloques:
        return None, "manuscrito sin capítulos"
    lecturas = []
    for i, b in enumerate(bloques):
        titulo = b.get("titulo") or ("Capítulo %s" % b.get("numero")
                                     if b.get("numero") else "fragmento %d"
                                     % (i + 1))
        anterior = bloques[i - 1]["texto"][-solape:] if i else ""
        r, motivo = _llamar_step5([
            {"role": "system", "content": _PROMPT_LITERARIO},
            {"role": "user", "content":
             ("Capítulo/fragmento: %s\n\n" % titulo)
             + (("Continúa la lectura. Fragmento anterior para contexto:\n"
                 + anterior + "\n\n") if anterior else "")
             + b["texto"][:max_caracteres + solape]}], timeout=timeout)
        if r is None:
            return None, motivo
        r["_capitulo"] = b.get("numero")
        r["_titulo"] = titulo
        lecturas.append(r)
    # síntesis global: se le manda a la IA el resumen estructurado de las
    # lecturas (no el texto entero otra vez)
    resumen = "\n".join(
        "— %s: %s | registro %s" % (l.get("_titulo"),
                                    str(l.get("valoracion_general", ""))[:200],
                                    l.get("registro", "?")) for l in lecturas)
    global_lectura, motivo = _llamar_step5([
        {"role": "system", "content": _PROMPT_LITERARIO},
        {"role": "user", "content":
         "A partir de estas lecturas por capítulos de UN mismo manuscrito, "
         "devuelve la valoración global de la obra completa (JSON de la misma "
         "forma, sin repetir lo particular):\n\n" + resumen}], timeout=timeout)
    if global_lectura is None:
        return None, motivo
    return {"global": global_lectura, "capitulos": lecturas,
            "n_fragmentos": len(bloques)}, None


def contrastar_con_ia(local, ia):
    """Compara la lectura de la IA con los hallazgos locales.

    `local` es el resultado de `analizar()`; `ia` el dict de Step 5. Se
    publican los puntos coincidentes y las discrepancias; nunca se afirma
    que la IA «tiene razón» sin evidencia.
    """
    puntos = []
    discrepancias = []
    # registro: la IA lo declara, el motor no lo mide: se PUBLICa como lectura
    # de la IA, no como comprobación local.
    if ia.get('registro'):
        puntos.append({'punto': 'registro', 'ia': ia['registro'],
                      'local': None, 'contraste': 'solo_ia'})
    # personajes: nombres que la IA cita y el motor no detecta
    nombres = {p['palabra'].lower() for p in
               (local.get('frecuentes', {}).get('nombres_propios') or [])}
    nombres |= {n.lower() for n in (local.get('nombres_detectados') or [])}
    for n in (ia.get('personajes_principales') or []):
        if not isinstance(n, str):
            continue
        clave = n.lower().split()[0] if n.strip() else ''
        if clave and clave in nombres:
            puntos.append({'punto': 'personaje', 'ia': n, 'local': 'detectado',
                           'contraste': 'coincide'})
        elif clave:
            puntos.append({'punto': 'personaje', 'ia': n,
                           'local': 'no detectado localmente',
                           'contraste': 'complementa'})
    # riqueza léxica: la IA no la mide; se contrasta su percepción con el dato
    # real solo si habla de monotonía o variedad (no se inventa la cifra).
    for f in (ia.get('fortalezas') or []):
        if isinstance(f, str) and ('variedad' in f.lower()
                                   or 'léxico' in f.lower()
                                   or 'lexico' in f.lower()):
            puntos.append({'punto': 'riqueza léxica',
                           'local': str(local.get('riqueza_lexica')),
                           'ia': f[:120], 'contraste': 'complementa'})
    coinciden = sum(1 for p in puntos if p.get('contraste') == 'coincide')
    complementa = sum(1 for p in puntos if p.get('contraste') == 'complementa')
    solo_ia = sum(1 for p in puntos if p.get('contraste') == 'solo_ia')
    if not puntos:
        resumen = 'sin puntos comparables entre la lectura de la IA y el motor'
    else:
        resumen = ('%d de %d aspectos comparados coinciden; %d los completa la '
                   'IA y %d son solo de su lectura' % (coinciden,
                                                       len(puntos), complementa,
                                                       solo_ia))
    return {'resumen': resumen, 'puntos': puntos,
            'discrepancias': discrepancias}
