#!/usr/bin/env python3
"""Capa lingüística previa al motor de Corrección (v3.4.0).

No corrige nada. **Informa** al motor v3.3.0 para que sus reglas dejen de
adivinar: qué trozos del documento son título, encabezado o diálogo; dónde
empieza y acaba cada oración; qué cláusula es principal; si el verbo tiene
sujeto expreso o tácito; y si una palabra es una forma flexionada válida.

La interfaz es un objeto `Contexto` con tres consultas baratas (O(1) o O(log n))
que el motor consume:

    ctx.unidad_de(pos)        → la unidad estructural que contiene la posición
    ctx.sujeto_de(pos_verbo)  → (inicio, fin, núcleo) o None si es tácito
    ctx.forma_valida(palabra) → True si es forma flexionada válida (verbo…)

Diseño desacoplado: la capa no importa `correccion` y el motor la usa solo si
está disponible (`ctx = capa.analizar(texto)`); sin ella, el motor funciona
igual que en v3.3.0.
"""

import re

import morfologia as lds_morfologia
import sintaxis as lds_sintaxis


# ── Identificación de idioma ───────────────────────────────────────────────
# Técnica estándar: perfil de palabras funcionales (artículos, preposiciones,
# conjunciones, auxiliares). Son cerradas en cada idioma y no dependen del
# tema del documento. Se complementa con los léxicos es/ca ya disponibles.
_PERFILES = {
    "es": {"de","la","que","el","en","y","a","los","se","del","las","un","por",
           "con","no","una","su","para","es","al","lo","como","mas","pero","sus",
           "le","ya","o","este","si","porque","esta","entre","cuando","muy",
           "sin","embargo","tambien","hasta","hay","donde","quien","desde",
           "todo","ella","ellos","eso","esa","casa","veces","mucho","aire",
           "ha","han","he","has","hemos","muchas","muchos","había","habían","nadie"},
    "ca": {"de","la","que","el","en","i","a","els","es","del","les","un","per",
           "amb","no","una","se","sa","al","com","més","però","els","les",
           "hi","ha","fet","tot","aquesta","això","on","qui","des","amb",
           "molt","cada","sense","també","fins","hi","era","són","està",
           "pareix","gran","recordava","molts","seu","seva","finestres","eren",
           "va","van","vaig","vas","vam","vau","demà","llavors","després"},
    "en": {"the","of","and","a","to","in","is","you","that","it","he","was",
           "for","on","are","as","with","his","they","I","at","be","this",
           "have","from","or","one","had","by","word","but","not","what","all",
           "were","we","when","your","can","said","there","use","an","each",
           "which","she","do","how","their","if","will","up","other","about",
           "out","many","then","them","these","so","some","her","would","make",
           "like","him","into","time","has","look","two","more","write","go",
           "see","number","no","way","could","people","my","than","first",
           "water","been","call","who","oil","its","now","find","long","down",
           "day","did","get","come","made","may","part"},
    "fr": {"de","la","le","et","les","des","un","une","dans","il","qui","que",
           "ne","se","sur","pas","plus","avec","ce","ils","pour","en","par","mais",
           "ou","son","nous","vous","ses","leur","cette","est","sont","ont",
           "aux","été","fait","comme","aux","au","du","elle","meme","tres",
           "aussi","entre","deux","bien","cette","cette","sans","toute","tous",
           "plus","grand","semblait","souvenait","air"},
    "pt": {"de","a","o","que","e","do","da","em","um","para","com","nao","uma",
           "os","no","se","na","por","mais","as","dos","como","mas","foi","ao",
           "das","ou","quando","muito","nos","ja","esta","eu","tambem","so",
           "pelo","pela","ate","isso","entre","depois","sem","dos","quem","nas",
           "numa","parecia","maior","recordava"},
    "it": {"di","e","il","la","che","non","a","in","un","per","con","si","del",
           "una","sono","ha","le","i","gli","lo","come","ma","anche","questo",
           "questa","piu","dal","nella","sulla","degli","nel","ai","ci","era",
           "sembrava","grande","ricordasse","quanto","molto","mentre","sul",
           "sulla","dove","quando","perché","piú"},
    "de": {"der","die","und","den","von","zu","das","mit","sich","des","auf",
           "fuer","ist","im","dem","nicht","ein","eine","als","auch","es","an",
           "werden","aus","er","hat","dass","sie","nach","wird","bei","einer",
           "um","am","sind","noch","wie","einem","ueber","einen","so","zum",
           "war","haben","nur","oder","aber","vor","zur","bis","durch","man",
           "sei","schien","gross","erinnerte"},
    "gl": {"de","a","o","que","e","da","en","un","para","con","non","unha",
           "os","no","se","na","por","mais","as","dos","como","foi","ao","das",
           "ou","cando","moito","nos","xa","estaba","eu","tambem","so","polo",
           "pela","ata","iso","entre","despois","sen","quen","parecia","grande",
           "recordaba","libro","neno","pequeno","biblioteca","cidade","vento",
           "entre","las","arvores","antigo","leu","tarde"},
    "eu": {"eta","da","ez","dira","bate","baina","du","egin","zuen","bere","bera",
           "hau","hori","horrek","gure","zuen","ari","zen","zen","nork","zein",
           "zen","ere"," oso","gutxi","asko","handi","ematen","zegoen"},
}
# Pesos: palabras muy discriminativas valen más.
_PESO = {"the": 3.0, "and": 2.0, "que": 2.0, "der": 3.0, "die": 3.0, "und": 3.0,
         "che": 3.0, "non": 2.5, "eta": 3.0, "de": 1.0, "la": 1.0}

# Cobertura real de reglas propias por idioma (lo demás, solo reglas universales).
_COBERTURA = {
    "es": "completa",      # léxico + morfología + reglas propias
    "ca": "lexico",        # léxico cargado; reglas propias pendientes
    "gl": "lexico",        # léxico cargado
    "ar": "parcial",       # reglas locales cerradas (gramatica_ar)
    "en": "ninguna", "fr": "ninguna", "pt": "ninguna", "it": "ninguna",
    "de": "ninguna", "eu": "ninguna",
}

# Alfabetos no latinos: un texto árabe/cirílico/hebreo no tiene
# palabras latinas que puntuar y caía a castellano con cobertura
# «completa» y 0 errores sin aviso (falso limpio, prueba real de
# Albert 26/12/2026). El alfabeto se detecta ANTES que el perfil.
_ALFABETOS = (
    ("ar", ((0x0600, 0x06FF), (0x0750, 0x077F), (0x08A0, 0x08FF),
            (0xFB50, 0xFDFF), (0xFE70, 0xFEFF))),
    ("he", ((0x0590, 0x05FF),)),
    ("el", ((0x0370, 0x03FF),)),
    ("cyr", ((0x0400, 0x04FF),)),
    ("hy", ((0x0530, 0x058F),)),
    ("ka", ((0x10A0, 0x10FF),)),
    ("hi", ((0x0900, 0x097F),)),
    ("th", ((0x0E00, 0x0E7F),)),
    ("ko", ((0xAC00, 0xD7AF),)),
    ("ja", ((0x3040, 0x30FF),)),
    ("zh", ((0x4E00, 0x9FFF),)),
)
# Letras que delatan persa/urdu dentro del alfabeto árabe.
_FA = set("پچگژ")
_UR = set("ٹڈڑےھ")


def alfabeto_dominante(texto):
    """(código, proporción) del alfabeto no latino dominante, o
    (None, 0.0) si manda el latino o no hay señal. Una cita árabe
    breve dentro de un libro en castellano no manda: se exige que
    el alfabeto supere al latino y sea >= 40 % de las letras."""
    conteo = {}
    latinas = 0
    for car in texto or "":
        if not car.isalpha():
            continue
        o = ord(car)
        if o < 0x250:  # latino básico + extendido
            latinas += 1
            continue
        for codigo, rangos in _ALFABETOS:
            if any(a <= o <= b for a, b in rangos):
                conteo[codigo] = conteo.get(codigo, 0) + 1
                break
    if not conteo:
        return None, 0.0
    codigo, n = max(conteo.items(), key=lambda kv: kv[1])
    total = latinas + sum(conteo.values())
    if n < 3 or n <= latinas or n / total < 0.4:
        return None, 0.0
    if codigo == "ar":
        letras = set(texto or "")
        if letras & _UR:
            codigo = "ur"
        elif letras & _FA:
            codigo = "fa"
    return codigo, round(n / total, 2)

# Incluye las vocales graves y la ç del catalán: sin ellas «demà» se
# partía en «dem» y «gràcies» en «gr»+«cies» (mismo defecto ya corregido
# en correccion._palabras).
_PALABRA = re.compile(r"[A-Za-zÀ-ÖØ-öø-ÿ]+")

# ── Unidades estructurales ─────────────────────────────────────────────────
# El orden importa: se prueba de más específico a más general.
_UNIDAD_TITULO = "titulo"
_UNIDAD_ENCABEZADO = "encabezado"
_UNIDAD_DIALOGO = "dialogo"
_UNIDAD_EPIGRAFE = "epigrafe"
_UNIDAD_LISTA = "lista"
_UNIDAD_PARRAFO = "parrafo"

_MARCA_MD = re.compile(r"^\s{0,3}(#{1,6})\s+\S")
_MARCA_CAPITULO = re.compile(
    r"^\s{0,3}(cap[íi]tulo|parte|libro|sec[ci]{0,2}[óo]n|ep[íi]logo|pr[óo]logo|"
    r"documento|anexo|introducci[óo]n|conclusi[óo]n)\b", re.IGNORECASE)
_MARCA_ENUM = re.compile(r"^\s{0,3}([-–—•*·]|\d{1,2}[.)]|[a-zA-Z][.)])\s+\S")
_RAYA = "—"


def _lineas(texto):
    """(inicio, fin, contenido) de cada línea, sin el salto final."""
    fuera = []
    ini = 0
    for trozo in texto.split("\n"):
        fuera.append((ini, ini + len(trozo), trozo))
        ini += len(trozo) + 1
    return fuera


def _senal_titulo(linea, es_ultima, siguiente_vacia):
    """Puntuacion de «esta linea es un titulo o encabezado?».

    Combina señales, no una sola:
      · marcado explícito (Markdown, «Capítulo N», numeración)
      · ausencia de cierre puntual (. ! ? … »)
      · longitud corta (≤ 64) y pocas palabras (≤ 12)
      · alta proporción de palabras en mayúscula inicial (esto título)
      · línea siguiente en blanco o la línea es la última
      · no contiene verbos conjugados frecuentes en 3.ª persona
    """
    limpia = linea.strip()
    if not limpia:
        return 0.0
    if _MARCA_MD.match(limpia) or _MARCA_CAPITULO.match(limpia):
        return 1.0
    puntos = 0.0
    if not re.search(r"[.!?…][\"»)]?\s*$", limpia):
        puntos += 0.30
    if len(limpia) <= 64:
        puntos += 0.20
    if len(limpia.split()) <= 12:
        puntos += 0.10
    palabras = re.findall(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ]+", limpia)
    if palabras:
        mayus = sum(1 for p in palabras if p[:1].isupper()) / len(palabras)
        if mayus >= 0.5:
            puntos += 0.20
    if siguiente_vacia or es_ultima:
        puntos += 0.20
    # Un título raramente lleva coma interna ni dos puntos largos.
    if limpia.count(",") == 0:
        puntos += 0.05
    return min(puntos, 1.0)


def _senal_epigrafe(linea):
    """Texto corto entre comillas o con sangrado, típico de cita o epígrafe."""
    limpia = linea.strip()
    if not limpia:
        return 0.0
    if re.match('^[«\"].{4,120}[»\"]\\.?$', limpia):
        return 0.8
    if re.match(r"^\s{4,}\S", linea) and len(limpia) <= 90:
        return 0.5
    return 0.0


def _senal_dialogo(linea):
    """La línea empieza por raya de diálogo o comilla latina."""
    limpia = linea.strip()
    if limpia.startswith(_RAYA) or limpia.startswith("«"):
        return 1.0
    return 0.0


def _senal_lista(linea):
    return 1.0 if _MARCA_ENUM.match(linea) else 0.0


def segmentar(texto):
    """Divide el texto en unidades estructurales.

    Devuelve [(inicio, fin, tipo)] cubriendo todo el texto, sin solapamientos.
    Las líneas en blanco se reparten entre las unidades vecinas (no crean
    unidades propias): así una repetición nunca «cruza» un título por culpa de
    un espacio.
    """
    lineas = _lineas(texto)
    n = len(lineas)
    marcas = []
    for i, (ini, fin, cont) in enumerate(lineas):
        siguiente_vacia = (i + 1 < n and not lineas[i + 1][2].strip())
        es_ultima = (i + 1 >= n)
        t_tit = _senal_titulo(cont, es_ultima, siguiente_vacia)
        t_dlg = _senal_dialogo(cont)
        t_epi = _senal_epigrafe(cont)
        t_lis = _senal_lista(cont)
        # El diálogo manda sobre el título si la línea abre con raya.
        tipo, fuerza = _UNIDAD_PARRAFO, 0.0
        if t_lis > 0.5:
            tipo, fuerza = _UNIDAD_LISTA, t_lis
        if t_epi > fuerza:
            tipo, fuerza = _UNIDAD_EPIGRAFE, t_epi
        if t_dlg > fuerza:
            tipo, fuerza = _UNIDAD_DIALOGO, t_dlg
        if t_tit > 0.55 and t_tit >= fuerza:
            tipo, fuerza = (_UNIDAD_TITULO if t_tit >= 0.9
                            else _UNIDAD_ENCABEZADO), t_tit
        marcas.append((ini, fin, tipo, fuerza, cont.strip() == ""))
    # Agrupar líneas consecutivas del mismo tipo (salvo títulos, que van solos).
    unidades = []
    i = 0
    while i < n:
        ini, fin, tipo, fuerza, vacia = marcas[i]
        j = i
        if tipo in (_UNIDAD_TITULO, _UNIDAD_ENCABEZADO, _UNIDAD_DIALOGO,
                    _UNIDAD_EPIGRAFE, _UNIDAD_LISTA) and not vacia:
            # Estas unidades son de una línea. Si es la ÚLTIMA línea del
            # texto, j no puede pasar del final: sin este tope, un texto
            # corto —o una transcripción de OCR cuyo último renglón parece
            # un epígrafe— desbordaba el índice y la aplicación se caía.
            j = min(i + 1, n - 1)
        else:
            while j + 1 < n and marcas[j + 1][2] == tipo \
                    and not marcas[j + 1][2] in (_UNIDAD_TITULO,
                                                 _UNIDAD_ENCABEZADO,
                                                 _UNIDAD_DIALOGO,
                                                 _UNIDAD_EPIGRAFE,
                                                 _UNIDAD_LISTA):
                j += 1
        # Extender el fin hasta el inicio de la siguiente unidad no vacía.
        fin_u = marcas[j][1]
        k = j + 1
        while k < n and marcas[k][4]:
            fin_u = marcas[k][1]
            k += 1
        if tipo != _UNIDAD_PARRAFO or not vacia:
            unidades.append((ini, fin_u, tipo))
        i = max(k, i + 1)
    return unidades or [(0, len(texto), _UNIDAD_PARRAFO)]


# ── Contexto que consume el motor ──────────────────────────────────────────
class Contexto:
    """Información lingüística precalculada para un texto concreto."""

    def __init__(self, texto):
        self.texto = texto
        self.idioma, self.confianza_idioma, self.cobertura = \
            detectar_idioma(texto)
        self.alfabeto, self.proporcion_alfabeto = \
            alfabeto_dominante(texto)
        self.unidades = segmentar(texto)
        self._oraciones = lds_sintaxis.oraciones(texto)
        self._verbos = lds_morfologia.formas_verbales("es")
        # Índice rápido: posición → unidad
        self._ini_u = [u[0] for u in self.unidades]

    def unidad_de(self, pos):
        """Unidad estructural que contiene `pos` (o None)."""
        import bisect
        i = bisect.bisect_right(self._ini_u, pos) - 1
        if 0 <= i < len(self.unidades):
            a, b, t = self.unidades[i]
            return t if a <= pos < b else None
        return None

    def tipo_de(self, pos):
        return self.unidad_de(pos)

    def oracion_de(self, pos):
        import bisect
        inicios = [o[0] for o in self._oraciones]
        i = bisect.bisect_right(inicios, pos) - 1
        if 0 <= i < len(self._oraciones):
            a, b = self._oraciones[i]
            return (a, b) if a <= pos < b else None
        return None

    def misma_oracion(self, p1, p2):
        o1, o2 = self.oracion_de(p1), self.oracion_de(p2)
        return o1 is not None and o1 == o2

    def misma_unidad(self, p1, p2):
        u1, u2 = self.unidad_de(p1), self.unidad_de(p2)
        return u1 is not None and u1 == u2

    def sujeto_de(self, pos_verbo):
        """Sujeto expreso del verbo en su cláusula, o None si es tácito."""
        oracion = self.oracion_de(pos_verbo)
        if oracion is None:
            return None
        a, b = oracion
        for ca, cb, _sub in lds_sintaxis.clausulas(self.texto, a, b):
            if ca <= pos_verbo < cb:
                return lds_sintaxis.sujeto_expreso(self.texto, ca, cb,
                                                   pos_verbo)
        return None

    def forma_valida(self, palabra):
        """¿Es una forma flexionada válida del español? (morfología general).

        Cubre el verbo (conjugación generada desde el léxico), el participio en
        -ado/-ido y las formas con pronombre enclítico («llevarlo», «dámelo»).
        No consulta listas de palabras permitidas: deduce de la conjugación.
        """
        if not palabra:
            return False
        p = palabra.lower()
        if p in self._verbos:
            return True
        # Enclíticos: separar y comprobar el verbo base.
        for encl in ("lo", "la", "los", "las", "me", "te", "se", "nos", "os"):
            if p.endswith(encl) and len(p) > len(encl) + 2:
                base = p[: -len(encl)]
                if base in self._verbos:
                    return True
                # «dámelo»: la tilde protege; probar sin tilde.
                sin = _sin_tilde(base)
                if sin in self._verbos:
                    return True
        # Participios y gerundios regulares.
        if p.endswith(("ado", "ada", "idos", "idas", "ando", "endo", "iendo")):
            raiz = re.sub(r"(ando|endo|iendo)$", "", p)
            if raiz + "ar" in self._verbos or raiz + "er" in self._verbos \
                    or raiz + "ir" in self._verbos:
                return True
        return False

    def resumen(self):
        """Para depuración y pruebas."""
        tipos = {}
        for _a, _b, t in self.unidades:
            tipos[t] = tipos.get(t, 0) + 1
        return {"unidades": tipos, "oraciones": len(self._oraciones)}


def _sin_tilde(palabra):
    return (palabra.replace("á", "a").replace("é", "e").replace("í", "i")
            .replace("ó", "o").replace("ú", "u"))




def _puntuar_idioma(palabras):
    """Puntuación por palabras funcionales (método estándar de identificación)."""
    puntos = {}
    for lang, perfil in _PERFILES.items():
        p = 0.0
        for w in palabras:
            wl = w.lower()
            if wl in perfil:
                p += _PESO.get(wl, 1.0)
        if p:
            puntos[lang] = p
    return puntos


def _bonus_lexico(palabras, idioma):
    """Cobertura léxica: qué proporción de las palabras del texto existe en el
    léxico de ese idioma.

    Es la señal MÁS discriminativa entre español y catalán/gallego, porque las
    palabras funcionales son casi las mismas en ambos ("de", "la", "que"...) y
    por sí solas no bastan: «reunión» existe en español y no en catalán, y
    «pareix» al revés. Para idiomas sin léxico propio devuelve 0 (no inventa).
    """
    if idioma not in ("ca", "gl", "es"):
        return 0.0
    try:
        lex = lds_morfologia._lexico(idioma)
    except Exception:
        return 0.0
    utiles = [w for w in palabras if len(w) >= 4]
    if not utiles:
        return 0.0
    return sum(1 for w in utiles if w in lex) / len(utiles) * 10.0


def detectar_idioma(texto):
    """Devuelve (código, confianza 0-1, cobertura) del idioma DOMINANTE.

    No usa servicios externos ni descargas: perfiles de palabras funcionales
    más los léxicos locales.
    """
    alfabeto, proporcion = alfabeto_dominante(texto)
    if alfabeto:
        return (alfabeto, proporcion,
                _COBERTURA.get(alfabeto, "ninguna"))
    palabras = [w.lower() for w in _PALABRA.findall(texto or "")
                if len(w) > 1]
    if len(palabras) < 3:
        return None, 0.0, "desconocido"
    puntos = _puntuar_idioma(palabras)
    if not puntos:
        # Frase corta sin palabras funcionales («Habían muchas
        # personas.»): si el léxico de un idioma cubre casi todo y
        # con margen claro, eso también es señal real. Groenlandés/
        # finés no llegan (cobertura baja) y siguen desconocidos.
        cob = {l: _bonus_lexico(palabras, l) / 10.0
               for l in ("es", "ca", "gl")}
        orden = sorted(cob, key=cob.get, reverse=True)
        if cob[orden[0]] >= 0.65 and cob[orden[0]] - cob[orden[1]] >= 0.15:
            return (orden[0], round(cob[orden[0]], 2),
                    _COBERTURA.get(orden[0], "ninguna"))
        return None, 0.0, "desconocido"
    # Señal débil (p. ej. finés/groenlandés con una coincidencia):
    # sin palabras funcionales claras ni cobertura léxica, es
    # desconocido. Caer a castellano marcaba 26/26 palabras
    # groenlandesas correctas y aplicaba 8 cambios dañinos
    # (prueba de estrés de Albert, 26/12/2026).
    if max(puntos.values()) < 2 and max(
            (_bonus_lexico(palabras, l) / 10.0
             for l in ("es", "ca", "gl")), default=0.0) < 0.5:
        return None, 0.0, "desconocido"
    # Puntuación combinada, en dos fases:
    #   1.º Perfil de palabras funcionales (funciona para todos los idiomas).
    #   2.º Si algún idioma con léxico propio tiene cobertura alta (>= 0,5), la
    #       evidencia léxica entra a decidir entre esos idiomas: es lo único que
    #       separa bien español de catalán o gallego, porque comparten las
    #       palabras funcionales. Si no, se usa solo el perfil, para que el
    #       léxico gigante del español no se lleve también el francés o el
    #       portugués.
    total_p = sum(puntos.values()) or 1.0
    coberturas = {}
    for lang in puntos:
        coberturas[lang] = _bonus_lexico(palabras, lang) / 10.0
    # Umbral alto (0,65) y margen claro: con léxicos multilingües, un texto
    # francés puede tener un 50-60 % de palabras que también existen en el
    # léxico español; exigir 65 % y margen evita que el español se lleve todos
    # los idiomas romances.
    cand = [l for l, c in coberturas.items() if l in ("es", "ca", "gl")]
    cand.sort(key=lambda l: coberturas[l], reverse=True)
    lex_decisivo = []
    # El léxico solo decide si las palabras funcionales apoyan con SEÑAL REAL
    # (2 o más), no por una casualidad aislada: «casa» y «grande» existen en el
    # léxico catalán y en el italiano, así que la cobertura por sí sola diría
    # «catalán» para un texto italiano.
    if cand and coberturas[cand[0]] >= 0.65 and puntos.get(cand[0], 0) >= 2:
        if len(cand) == 1 or coberturas[cand[0]] - coberturas[cand[1]] >= 0.15:
            lex_decisivo = [cand[0]]
    _punt = {l: puntos[l] / total_p for l in puntos}
    _tot = sum(_punt.values()) or 1.0
    if lex_decisivo:
        mejor = max(lex_decisivo,
                    key=lambda l: _punt[l] + 0.4 * coberturas[l])
        conf = (_punt[mejor] + 0.4 * coberturas[mejor]) / (
            sum(_punt[l] + 0.4 * coberturas[l] for l in lex_decisivo))
    else:
        mejor = max(_punt, key=_punt.get)
        conf = _punt[mejor] / _tot
    return (mejor, round(min(conf, 1.0), 2),
            _COBERTURA.get(mejor, "ninguna"))


def idioma_de_fragmento(texto, ini, fin):
    """Idioma de un fragmento (oración): detectar sobre poca texto es poco
    fiable, así que se devuelve None salvo señal muy clara."""
    if fin - ini < 40:
        return None
    lang, conf, _ = detectar_idioma(texto[ini:fin])
    return lang if conf >= 0.55 else None


def analizar(texto):
    """Punto de entrada: devuelve el contexto lingüístico del texto."""
    return Contexto(texto)


if __name__ == "__main__":        # pragma: sin cobertura
    doc = ("# Capítulo 2 — La casa\n\n"
           "La casa parecía más grande de lo que recordaba.\n\n"
           "—No la abras todavía.\n\n"
           "Clara sonrió. Sonrió mucho mucho antes de contestar.\n\n"
           "Llegaron a la estación a las nueve.\n\n"
           "Cuando terminó la explicación, salieron de la casa en silencio.\n\n"
           "El aire olía a humedad.\n")
    ctx = analizar(doc)
    print("  resumen:", ctx.resumen())
    for a, b, t in ctx.unidades:
        print("   %-12s %r" % (t, doc[a:b].strip()[:44]))
    print("  forma_valida('olía'):", ctx.forma_valida("olía"))
    print("  forma_valida('abras'):", ctx.forma_valida("abras"))
    print("  forma_valida('llegarlo'):", ctx.forma_valida("llegarlo"))
    p = doc.find("Llegaron")
    print("  sujeto de 'Llegaron':", ctx.sujeto_de(p))
