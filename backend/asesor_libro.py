# -*- coding: utf-8 -*-
"""Fase 4 de l'ou de LibraryDS: assessor personal del llibre (local).

Motor determinista, sense IA externa i sense inventar dades:

* Cada avís porta proves enfrontades exactes: per a cada prova,
  ``texto_del_capitulo[inicio:fin] == fragmento`` (verificable amb
  :func:`validar_avisos`, la mateixa porta de veritat que
  ``importacion_escritor.validar_propuestas``).
* Conservador: només s'avisa del que les regles poden sostenir amb el
  text a la mà. Millor pocs avisos certs que molts de falsos.
* Els canvis de veu/persona/temps amb senyal de flashback, somni, carta
  o canvi de narrador es classifiquen com a recurs narratiu vàlid i
  s'expliquen; no són errors.
* Les decisions de l'autor (acceptar/editar/rebutjar/intencional) són
  un estat serialitzable en JSON. El que es marca intencional (o es
  rebutja/accepta) no es torna a avisar en reanalitzar.

API de funcions pures; el coordinador la connecta a app.py/escritor.py.
No llegeix ni escriu fitxers, no fa xarxa.
"""

import datetime
import hashlib
import json
import re
import unicodedata

try:  # detecció d'idioma existent; si no hi és, heurística pròpia
    import idiomas as _idiomas
except Exception:  # pragma: no cover
    _idiomas = None

IDIOMAS_SOPORTADOS = ("ca", "es", "en")
ACCIONES = ("aceptar", "editar", "rechazar", "intencional")
_ESTADO_POR_ACCION = {
    "aceptar": "aceptada",
    "editar": "editada",
    "rechazar": "rechazada",
    "intencional": "intencional",
}
# Estats que silencien l'avís en reanalitzar (l'autor ja ha decidit).
_ESTADOS_SILENCIADOS = {"aceptada", "editada", "rechazada", "intencional"}

_PALABRA = re.compile(r"[A-Za-zÀ-ÖØ-öø-ÿĀ-ž']+")
_NOMBRE_TOKEN = re.compile(r"(?<![\wÀ-ÿ])([A-ZÀ-ÖØ-Þ][a-zà-öø-ÿ']{1,30})(?![\wÀ-ÿ])")


def _plegar(texto):
    texto = unicodedata.normalize("NFKD", str(texto or ""))
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", texto).strip().lower()


# ── Nombres en paraules (ca/es/en) ────────────────────────────────────
_NUMEROS = {
    "ca": {"zero": 0, "un": 1, "una": 1, "dos": 2, "dues": 2, "tres": 3,
           "quatre": 4, "cinc": 5, "sis": 6, "set": 7, "vuit": 8, "nou": 9,
           "deu": 10, "onze": 11, "dotze": 12, "tretze": 13, "catorze": 14,
           "quinze": 15, "setze": 16, "disset": 17, "divuit": 18,
           "dinou": 19, "vint": 20, "trenta": 30, "quaranta": 40,
           "cinquanta": 50, "seixanta": 60, "setanta": 70, "vuitanta": 80,
           "noranta": 90, "cent": 100},
    "es": {"cero": 0, "un": 1, "una": 1, "uno": 1, "dos": 2, "tres": 3,
           "cuatro": 4, "cinco": 5, "seis": 6, "siete": 7, "ocho": 8,
           "nueve": 9, "diez": 10, "once": 11, "doce": 12, "trece": 13,
           "catorce": 14, "quince": 15, "dieciséis": 16, "dieciseis": 16,
           "diecisiete": 17, "dieciocho": 18, "diecinueve": 19, "veinte": 20,
           "treinta": 30, "cuarenta": 40, "cincuenta": 50, "sesenta": 60,
           "setenta": 70, "ochenta": 80, "noventa": 90, "cien": 100},
    "en": {"zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
           "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
           "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14,
           "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18,
           "nineteen": 19, "twenty": 20, "thirty": 30, "forty": 40,
           "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80,
           "ninety": 90, "hundred": 100},
}
# Compostos: vint-i-quatre / veinticuatro / twenty-four, etc.
for _decena, _base in (("vint", 20), ("trenta", 30), ("quaranta", 40),
                       ("cinquanta", 50), ("seixanta", 60), ("setanta", 70),
                       ("vuitanta", 80), ("noranta", 90)):
    for _unidad, _u in (("un", 1), ("dos", 2), ("tres", 3), ("quatre", 4),
                        ("cinc", 5), ("sis", 6), ("set", 7), ("vuit", 8),
                        ("nou", 9)):
        _NUMEROS["ca"]["%s-i-%s" % (_decena, _unidad)] = _base + _u
for _palabra, _valor in (("veintiuno", 21), ("veintidós", 22),
                         ("veintidos", 22), ("veintitrés", 23),
                         ("veintitres", 23), ("veinticuatro", 24),
                         ("veinticinco", 25), ("veintiséis", 26),
                         ("veintiseis", 26), ("veintisiete", 27),
                         ("veintiocho", 28), ("veintinueve", 29)):
    _NUMEROS["es"][_palabra] = _valor
for _decena, _base in (("twenty", 20), ("thirty", 30), ("forty", 40),
                       ("fifty", 50), ("sixty", 60), ("seventy", 70),
                       ("eighty", 80), ("ninety", 90)):
    for _unidad, _u in (("one", 1), ("two", 2), ("three", 3), ("four", 4),
                        ("five", 5), ("six", 6), ("seven", 7),
                        ("eight", 8), ("nine", 9)):
        _NUMEROS["en"]["%s-%s" % (_decena, _unidad)] = _base + _u

_PALABRA_NUMERO = {
    "ca": {2: "dos", 3: "tres", 4: "quatre", 5: "cinc", 6: "sis",
           7: "set", 8: "vuit", 9: "nou", 10: "deu"},
    "es": {2: "dos", 3: "tres", 4: "cuatro", 5: "cinco", 6: "seis",
           7: "siete", 8: "ocho", 9: "nueve", 10: "diez"},
    "en": {2: "two", 3: "three", 4: "four", 5: "five", 6: "six",
           7: "seven", 8: "eight", 9: "nine", 10: "ten"},
}


def _numero(token):
    token = str(token or "").strip().lower()
    if token.isdigit():
        return int(token)
    for tabla in _NUMEROS.values():
        if token in tabla:
            return tabla[token]
    return None


def _alt_numero():
    palabras = sorted({p for t in _NUMEROS.values() for p in t},
                      key=len, reverse=True)
    return r"(?:\d{1,3}|" + "|".join(re.escape(p) for p in palabras) + r")"


_ALT_NUM = _alt_numero()

# ── Senyals de recurs narratiu i de pas de temps ──────────────────────
_SENYALES_RECURSO = {
    "flashback": [
        r"feia (?:molts )?anys", r"anys enrere", r"en aquell temps",
        r"recordava", r"va recordar", r"recordà", r"memòria d'aquell",
        r"hacía (?:muchos )?años", r"años atrás", r"en aquel tiempo",
        r"recordaba", r"recordó", r"years earlier", r"years ago",
        r"back then", r"remembered", r"in those days",
        r"temps enrere", r"tiempo atrás",
    ],
    "somni": [
        r"somniava", r"va somiar", r"somià", r"en el somni", r"somni\b",
        r"soñaba", r"soñó", r"en el sueño", r"sueño\b",
        r"dreamed", r"dreamt", r"in the dream", r"dream\b",
    ],
    "carta": [
        r"\bcarta\b", r"\bdiari\b", r"estimat\b", r"estimada\b",
        r"\bquerido\b", r"\bquerida\b", r"\bdiario\b",
        r"\bletter\b", r"\bdiary\b", r"dear [A-Z]",
    ],
    "canvi_narrador": [
        r"ara (?:jo|parlo jo)", r"ahora (?:yo|hablo yo)",
        r"ahora que lo pienso", r"ara que hi penso",
        r"ahora lo entiendo", r"ara ho entenc",
        r"my turn", r"now i\b", r"veu de\b", r"voz de\b",
        r"narrador\b", r"narrator\b",
    ],
    "escena_paralela": [
        r"mentrestant", r"mentre tant", r"mientras tanto",
        r"meanwhile", r"a l'altra banda", r"al otro lado",
        r"on the other side",
    ],
}
_RE_RECURSO = {
    tipo: re.compile("|".join("(?:%s)" % p for p in patrones), re.I)
    for tipo, patrones in _SENYALES_RECURSO.items()
}

# Pas de temps declarat: (patró, anys per unitat o None si genèric llarg)
_PASO_TIEMPO = [
    (re.compile(r"\b(%s)\s+(?:anys|años|years?)\s+(?:després|después|later)\b"
                % _ALT_NUM, re.I), 1),
    (re.compile(r"\b(?:van passar|va passar|pasaron|pasó|passed)\s+(%s)\s+"
                r"(?:anys|años|years?)\b" % _ALT_NUM, re.I), 1),
    (re.compile(r"\b(%s)\s+(?:mesos|meses|months?)\s+(?:després|después|later)\b"
                % _ALT_NUM, re.I), 1.0 / 12),
    (re.compile(r"\b(?:un any|un año|a year|one year)\s+"
                r"(?:després|después|later)\b", re.I), 1),
    (re.compile(r"\b(?:molts anys|muchos años|many years)\s+"
                r"(?:després|después|later)\b", re.I), None),
    (re.compile(r"\b(?:anys|años|years)\s+(?:després|después|later)\b", re.I),
     None),
]


def _paso_declarado(texto_entre):
    """Anys de pas declarat entre dos punts; None si genèric, 0 si res."""
    mejor = 0
    for patron, factor in _PASO_TIEMPO:
        for m in patron.finditer(texto_entre):
            if factor is None:
                return None  # "anys després": pas llarg sense xifra
            n = _numero(m.group(1)) if m.groups() and m.group(1) else 1
            if n is not None:
                mejor = max(mejor, n * factor)
    return mejor


def _recurso_en(texto):
    for tipo, patron in _RE_RECURSO.items():
        m = patron.search(texto or "")
        if m:
            return tipo, m
    return None, None


# ── Normalització d'entrada ───────────────────────────────────────────
def _normalizar_capitulos(capitulos):
    salida = []
    for i, cap in enumerate(capitulos or []):
        if isinstance(cap, str):
            cap = {"texto": cap}
        if not isinstance(cap, dict):
            continue
        texto = cap.get("texto")
        if texto is None:
            texto = cap.get("contenido") or cap.get("text") or ""
        salida.append({
            "indice": i,
            "id": cap.get("id"),
            "titulo": cap.get("titulo") or cap.get("título")
                      or cap.get("title") or "",
            "texto": str(texto or ""),
            "idioma": (cap.get("idioma") or cap.get("language") or None),
        })
    return salida


def _nombres_entidades(entidades, clave):
    if not isinstance(entidades, dict):
        return []
    salida = []
    for e in entidades.get(clave) or []:
        if isinstance(e, dict):
            nombre = e.get("nombre") or e.get("name") or ""
        else:
            nombre = str(e or "")
        nombre = nombre.strip()
        if nombre:
            salida.append(nombre)
    return salida


def _detectar_idioma(texto):
    if _idiomas is not None:
        try:
            principal = _idiomas.detectar(texto).get("principal")
            if principal in IDIOMAS_SOPORTADOS:
                return principal
        except Exception:
            pass
    palabras = [p.lower() for p in _PALABRA.findall(texto)]
    marcas = {
        "ca": {"però", "amb", "aquest", "aquesta", "també", "quan",
               "sense", "molt", "els", "les", "seva", "perquè"},
        "es": {"pero", "con", "este", "esta", "también", "cuando",
               "sin", "muy", "los", "las", "porque", "estaba"},
        "en": {"the", "and", "with", "this", "when", "without", "very",
               "was", "were", "she", "they", "because"},
    }
    puntos = {k: sum(p in v for p in palabras) for k, v in marcas.items()}
    mejor = max(puntos, key=puntos.get)
    return mejor if puntos[mejor] else "ca"


# ── Proves exactes ────────────────────────────────────────────────────
def _frase_en(texto, inicio, fin):
    ini = max(texto.rfind(".", 0, inicio), texto.rfind("!", 0, inicio),
              texto.rfind("?", 0, inicio), texto.rfind("\n", 0, inicio)) + 1
    candidatos = [p for p in (texto.find(".", fin), texto.find("!", fin),
                              texto.find("?", fin), texto.find("\n", fin))
                  if p >= 0]
    fi = min(candidatos) + 1 if candidatos else len(texto)
    while ini < len(texto) and texto[ini].isspace():
        ini += 1
    while fi > ini and texto[fi - 1].isspace():
        fi -= 1
    if fi - ini > 420:
        ini = max(0, inicio - 160)
        fi = min(len(texto), fin + 220)
        while ini < inicio and not texto[ini].isspace():
            ini += 1
        while fi > fin and not texto[fi - 1].isspace():
            fi -= 1
    return ini, fi


def _prueba(cap, inicio, fin):
    ini, fi = _frase_en(cap["texto"], inicio, fin)
    fragmento = cap["texto"][ini:fi]
    return {
        "capitulo_indice": cap["indice"],
        "capitulo_id": cap["id"],
        "capitulo_titulo": cap["titulo"],
        "inicio": ini,
        "fin": fi,
        "fragmento": fragmento,
        "huella": hashlib.sha256(fragmento.encode("utf-8")).hexdigest()[:16],
    }


def _donde(cap, inicio, fin):
    return {
        "capitulo_indice": cap["indice"],
        "capitulo_id": cap["id"],
        "capitulo_titulo": cap["titulo"],
        "inicio": inicio,
        "fin": fin,
        "fragmento_original": cap["texto"][inicio:fin],
    }


def _id_aviso(categoria, clave):
    bruto = categoria + "|" + _plegar(clave)
    return "av_" + hashlib.sha256(bruto.encode("utf-8")).hexdigest()[:14]


# ── Textos dels avisos (ca/es/en) ─────────────────────────────────────
_T = {
    "ca": {
        "edad_que": "{nom} té {a1} anys i després en té {a2}, sense que el text declari el pas de temps que ho explicaria.",
        "edad_porque": "El lector fa comptes amb les edats: si canvien sense motiu, perd confiança en la cronologia sencera.",
        "edad_corr": "Canviar la segona edat per {a1} anys, o declarar el pas de temps entre les dues escenes.",
        "nombre_que": "El nom apareix com a «{canon}» ({n1} vegades) i com a «{var}» ({n2} vegades): sembla el mateix nom escrit de dues maneres.",
        "nombre_porque": "Dues grafies fan dubtar si són dues persones i trenquen cerques, fitxes i traducció.",
        "nombre_corr": "Substituir «{var}» per «{canon}» en aquest punt.",
        "fecha_semana_que": "La data «{frag}» no quadra: aquell dia no era {dia}.",
        "fecha_semana_corr": "Corregir el dia de la setmana o la data perquè coincideixin.",
        "fecha_invalida_que": "La data «{frag}» no existeix al calendari.",
        "fecha_corr": "Corregir la data per una de vàlida.",
        "nacimiento_que": "{nom} neix en dues dates diferents: {f1} i {f2}.",
        "nacimiento_porque": "La data de naixement sosté edats, aniversaris i tota la cronologia del personatge.",
        "nacimiento_corr": "Deixar una sola data de naixement: canviar la segona per {f1} o a l'inrevés.",
        "edad_fecha_que": "{nom} nascut el {any_naix}, l'any {any} tindria {esperada} anys, però el text en diu {dita}.",
        "lugar_que": "{nom} és a {l1} i, al mateix temps, també és a {l2}.",
        "lugar_porque": "Un personatge en dos llocs alhora trenca l'escena si no és un recurs declarat (doble, somni, etc.).",
        "lugar_corr": "Canviar el segon lloc per {l1}, o aclarir al text que hi ha una explicació.",
        "objeto_que": "«{obj}» és de {p1} i després és de {p2}, sense cap entrega ni cessió explicada entre mig.",
        "objeto_porque": "Els objectes importants són fils que el lector segueix; si canvien de mans sense motiu, sembla un descuit.",
        "objeto_corr": "Canviar el segon propietari per {p1}, o afegir l'entrega entre les dues escenes.",
        "objeto_lugar_que": "«{obj}» és a {l1} i després és a {l2}, sense que ningú l'hi porti entre mig.",
        "objeto_lugar_corr": "Canviar el segon lloc per {l1}, o afegir qui el mou entre les dues escenes.",
        "grupo_que": "El text diu «{frag}» ({n} persones) però l'enumeració en nomena {m}: {llista}.",
        "grupo_porque": "El recompte de grup és de les coses que el lector comprova sense voler; si no quadra, desconfia de la resta.",
        "grupo_corr": "Canviar el nombre per «{correcte}» o afegir/treure un nom de l'enumeració.",
        "desaparece_que": "{nom} apareix fins al capítol {ultim} i després no torna en {n} capítols (fins al {fi}).",
        "desaparece_porque": "Un personatge presentat que s'esvaeix sense tancament deixa un fil obert; pot ser intencionat, però convé decidir-ho.",
        "desaparece_corr": "Inserir una frase de record o de tancament al capítol següent a la seva última aparició, o marcar-ho com a intencionat.",
        "desaparece_frase": "Mentrestant, ningú no havia tornat a veure {nom}.",
        "voz_que": "La veu canvia de {a} a {b} sense cap senyal de flashback, somni, carta ni canvi de narrador.",
        "voz_porque": "Un canvi de persona o de temps sense senyal es llegeix com un descuit i descol·loca el lector.",
        "voz_corr": "Inserir una frase de transició que declari el canvi, o harmonitzar persona/temps amb la resta.",
        "voz_frase_pasado": "Anys enrere, ",
        "voz_frase_presente": "Ara, ",
        "voz_frase_primera": "Jo, ",
        "generico_porque": "És una incoherència que el lector pot detectar i que costa poc de resoldre ara.",
        "efecto": "Si el canvi era intencionat (misteri, recurs), marca l'avís com a intencionat i no es tornarà a avisar.",
        "recurso": "Canvi de {a} a {b} amb senyal de {tipo}: recurs narratiu vàlid, no és un error.",
    },
    "es": {
        "edad_que": "{nom} tiene {a1} años y después tiene {a2}, sin que el texto declare el paso de tiempo que lo explicaría.",
        "edad_porque": "El lector hace cuentas con las edades: si cambian sin motivo, pierde confianza en toda la cronología.",
        "edad_corr": "Cambiar la segunda edad por {a1} años, o declarar el paso de tiempo entre las dos escenas.",
        "nombre_que": "El nombre aparece como «{canon}» ({n1} veces) y como «{var}» ({n2} veces): parece el mismo nombre escrito de dos maneras.",
        "nombre_porque": "Dos grafías hacen dudar si son dos personas y rompen búsquedas, fichas y traducción.",
        "nombre_corr": "Sustituir «{var}» por «{canon}» en este punto.",
        "fecha_semana_que": "La fecha «{frag}» no cuadra: aquel día no era {dia}.",
        "fecha_semana_corr": "Corregir el día de la semana o la fecha para que coincidan.",
        "fecha_invalida_que": "La fecha «{frag}» no existe en el calendario.",
        "fecha_corr": "Corregir la fecha por una válida.",
        "nacimiento_que": "{nom} nace en dos fechas distintas: {f1} y {f2}.",
        "nacimiento_porque": "La fecha de nacimiento sostiene edades, cumpleaños y toda la cronología del personaje.",
        "nacimiento_corr": "Dejar una sola fecha de nacimiento: cambiar la segunda por {f1} o al revés.",
        "edad_fecha_que": "{nom}, nacido en {any_naix}, en {any} tendría {esperada} años, pero el texto dice {dita}.",
        "lugar_que": "{nom} está en {l1} y, al mismo tiempo, también está en {l2}.",
        "lugar_porque": "Un personaje en dos sitios a la vez rompe la escena si no es un recurso declarado (doble, sueño, etc.).",
        "lugar_corr": "Cambiar el segundo lugar por {l1}, o aclarar en el texto que hay una explicación.",
        "objeto_que": "«{obj}» es de {p1} y después es de {p2}, sin ninguna entrega ni cesión explicada entre medias.",
        "objeto_porque": "Los objetos importantes son hilos que el lector sigue; si cambian de manos sin motivo, parece un descuido.",
        "objeto_corr": "Cambiar el segundo propietario por {p1}, o añadir la entrega entre las dos escenas.",
        "objeto_lugar_que": "«{obj}» está en {l1} y después está en {l2}, sin que nadie lo lleve entre medias.",
        "objeto_lugar_corr": "Cambiar el segundo lugar por {l1}, o añadir quién lo mueve entre las dos escenas.",
        "grupo_que": "El texto dice «{frag}» ({n} personas) pero la enumeración nombra {m}: {llista}.",
        "grupo_porque": "El recuento de grupo es de las cosas que el lector comprueba sin querer; si no cuadra, desconfía del resto.",
        "grupo_corr": "Cambiar el número por «{correcte}» o añadir/quitar un nombre de la enumeración.",
        "desaparece_que": "{nom} aparece hasta el capítulo {ultim} y después no vuelve en {n} capítulos (hasta el {fi}).",
        "desaparece_porque": "Un personaje presentado que se desvanece sin cierre deja un hilo abierto; puede ser intencionado, pero conviene decidirlo.",
        "desaparece_corr": "Insertar una frase de recuerdo o de cierre en el capítulo siguiente a su última aparición, o marcarlo como intencionado.",
        "desaparece_frase": "Mientras tanto, nadie había vuelto a ver a {nom}.",
        "voz_que": "La voz cambia de {a} a {b} sin ninguna señal de flashback, sueño, carta ni cambio de narrador.",
        "voz_porque": "Un cambio de persona o de tiempo sin señal se lee como un descuido y descoloca al lector.",
        "voz_corr": "Insertar una frase de transición que declare el cambio, o armonizar persona/tiempo con el resto.",
        "voz_frase_pasado": "Años atrás, ",
        "voz_frase_presente": "Ahora, ",
        "voz_frase_primera": "Yo, ",
        "generico_porque": "Es una incoherencia que el lector puede detectar y que cuesta poco resolver ahora.",
        "efecto": "Si el cambio era intencionado (misterio, recurso), marca el aviso como intencionado y no se volverá a avisar.",
        "recurso": "Cambio de {a} a {b} con señal de {tipo}: recurso narrativo válido, no es un error.",
    },
    "en": {
        "edad_que": "{nom} is {a1} years old and later is {a2}, with no declared passage of time to explain it.",
        "edad_porque": "Readers keep track of ages: if they change for no reason, trust in the whole chronology drops.",
        "edad_corr": "Change the second age to {a1}, or declare the passage of time between the two scenes.",
        "nombre_que": "The name appears as “{canon}” ({n1} times) and as “{var}” ({n2} times): it looks like the same name spelled two ways.",
        "nombre_porque": "Two spellings make readers wonder if there are two people and break searches, cards and translation.",
        "nombre_corr": "Replace “{var}” with “{canon}” at this point.",
        "fecha_semana_que": "The date “{frag}” does not match: that day was not a {dia}.",
        "fecha_semana_corr": "Fix the weekday or the date so they agree.",
        "fecha_invalida_que": "The date “{frag}” does not exist in the calendar.",
        "fecha_corr": "Replace it with a valid date.",
        "nacimiento_que": "{nom} is born on two different dates: {f1} and {f2}.",
        "nacimiento_porque": "The birth date supports ages, birthdays and the character's whole chronology.",
        "nacimiento_corr": "Keep a single birth date: change the second to {f1}, or the other way round.",
        "edad_fecha_que": "{nom}, born in {any_naix}, would be {esperada} in {any}, but the text says {dita}.",
        "lugar_que": "{nom} is in {l1} and, at the same time, also in {l2}.",
        "lugar_porque": "A character in two places at once breaks the scene unless it is a declared device (double, dream, etc.).",
        "lugar_corr": "Change the second place to {l1}, or make the explanation explicit in the text.",
        "objeto_que": "“{obj}” belongs to {p1} and later belongs to {p2}, with no handover explained in between.",
        "objeto_porque": "Important objects are threads readers follow; changing hands for no reason looks like an oversight.",
        "objeto_corr": "Change the second owner to {p1}, or add the handover between the two scenes.",
        "objeto_lugar_que": "“{obj}” is in {l1} and later in {l2}, with nobody moving it in between.",
        "objeto_lugar_corr": "Change the second place to {l1}, or add who moves it between the two scenes.",
        "grupo_que": "The text says “{frag}” ({n} people) but the list names {m}: {llista}.",
        "grupo_porque": "Group counts are something readers check without trying; if it does not add up, they distrust the rest.",
        "grupo_corr": "Change the number to “{correcte}” or add/remove a name from the list.",
        "desaparece_que": "{nom} appears up to chapter {ultim} and then does not return for {n} chapters (through {fi}).",
        "desaparece_porque": "An introduced character who fades away with no closure leaves an open thread; it may be intentional, but it is worth deciding.",
        "desaparece_corr": "Insert a reminder or closing line in the chapter after the last appearance, or mark it intentional.",
        "desaparece_frase": "Meanwhile, nobody had seen {nom} again.",
        "voz_que": "The voice shifts from {a} to {b} with no signal of flashback, dream, letter or narrator change.",
        "voz_porque": "A person or tense shift with no signal reads as an oversight and unsettles the reader.",
        "voz_corr": "Insert a transition line that declares the shift, or harmonise person/tense with the rest.",
        "voz_frase_pasado": "Years earlier, ",
        "voz_frase_presente": "Now, ",
        "voz_frase_primera": "I, ",
        "generico_porque": "It is an inconsistency readers can spot, and it is cheap to fix now.",
        "efecto": "If the change was intentional (mystery, device), mark the warning intentional and it will not be raised again.",
        "recurso": "Shift from {a} to {b} with a {tipo} signal: a valid narrative device, not an error.",
    },
}


def _t(idioma, clave, **kw):
    plantilla = _T.get(idioma, _T["ca"]).get(clave) or _T["ca"][clave]
    try:
        return plantilla.format(**kw)
    except (KeyError, IndexError):
        return plantilla


def _aviso(idioma, categoria, severidad, interpretacion, clave_id,
           que, porque, pruebas, correccion):
    return {
        "id": _id_aviso(categoria, clave_id),
        "severidad": severidad,            # critica | moderada | menor
        "categoria": categoria,            # continuidad|nombres|fechas|...
        "interpretacion": interpretacion,  # error_probable |
        # posible_misterio_intencionado | posible_error | recurs_valid
        "que_pasa": que,
        "por_que_importa": porque,
        "pruebas": pruebas,
        "correccion": correccion,
        "efecto_secundario": _t(idioma, "efecto"),
        "acciones": list(ACCIONES),
        "estado": "pendiente",
    }


def _correccion(tipo, descripcion, donde, texto_propuesto):
    return {"tipo": tipo, "descripcion": descripcion, "donde": donde,
            "texto_propuesto": texto_propuesto}


# ── Noms propis recurrents ────────────────────────────────────────────
_NO_NOMBRES_BRUT = {
    "capítulo", "capitulo", "capítol", "chapter", "parte", "part",
    "prólogo", "pròleg", "prologue", "epílogo", "epíleg", "epilogue",
    "lunes", "martes", "miércoles", "jueves", "viernes", "sábado",
    "domingo", "dilluns", "dimarts", "dimecres", "dijous", "divendres",
    "dissabte", "diumenge", "monday", "tuesday", "wednesday", "thursday",
    "friday", "saturday", "sunday", "enero", "febrero", "marzo", "abril",
    "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
    "noviembre", "diciembre", "gener", "febrer", "març", "maig", "juny",
    "juliol", "agost", "setembre", "novembre", "desembre", "january",
    "february", "march", "april", "may", "june", "july", "august",
    "september", "october", "november", "december", "pero", "però",
    "but", "cuando", "quan", "when", "entonces", "llavors", "then",
    "después", "després", "after", "antes", "abans", "before", "aquí",
    "here", "allí", "allà", "there", "esto", "això", "this", "eso",
    "allò", "that", "una", "uno", "one", "the", "la", "el", "los",
    "las", "els", "les", "un", "en", "in", "de", "del", "dels", "al",
    "als", "y", "i", "and", "o", "or", "no", "sí", "si", "yes",
    "qué", "que", "què", "what", "cómo", "com", "how", "dónde", "on",
    "where", "quién", "qui", "who", "mentre", "mientras", "while",
    "mentrestant", "meanwhile", "ara", "ahora", "now", "dear",
    "estimat", "estimada", "querido", "querida",
    # Pronoms/interrogatius/adverbis que surten en majúscula a principi
    # de frase o de diàleg (corpus 23/12/2026: Allí/Allá, Ella/Elià,
    # Cómo/Como, Este/Ésta, Quina/Quin, Tots/Tota...).
    "allí", "allá", "allà", "aquí", "acá", "ella", "ell", "él", "ellos",
    "ellas", "ells", "elles", "ello", "este", "esta", "esto", "estos",
    "estas", "aquest", "aquesta", "aquests", "aquestes", "ese", "esa",
    "eso", "esos", "esas", "aquell", "aquella", "aquells", "aquelles",
    "cómo", "com", "cuál", "quin", "quina", "quins", "quines", "cuánto",
    "quant", "quanta", "todo", "toda", "todos", "todas", "tot", "tota",
    "tots", "totes", "otro", "otra", "altre", "altra", "mismo", "misma",
    "mateix", "mateixa", "cada", "algún", "alguna", "ningún", "ninguna",
    "cap", "entre", "sobre", "desde", "hasta", "fins", "després",
    "después", "antes", "abans", "luego", "després", "siempre", "sempre",
    "nunca", "mai", "también", "també", "tampoco", "tampoc", "muy",
    "molt", "más", "més", "menos", "menys", "bien", "bé", "mal", "así",
    "així", "pues", "doncs", "bueno", "bé", "vale", "vaja", "ostres",
    "hombre", "home", "mujer", "dona", "donya", "doña", "don", "señor",
    "señora", "senyor", "senyora", "padre", "mare", "madre", "pare",
    "dios", "déu", "deu", "rey", "rei", "reina", "príncipe", "príncep",
    "conde", "comte", "duque", "duc", "santo", "santa", "sant",
}
# _plegar() treu accents: sense plegar, «allí» mai coincideix amb
# «alli» (bug del corpus: Allí/Allá avisats com a noms). Però plegar
# sense més fa col·lidir «març» amb el nom Marc i «abril» amb Abril:
# comparació exacta primer i excepcions de noms reals després.
_NO_NOMBRES = {_plegar(x) for x in _NO_NOMBRES_BRUT}
_NOMBRES_QUE_SEMBLEN_COMUNS = {"marc", "abril", "don", "deu", "rei",
                               "rey", "cap", "mar", "sol"}


def _es_no_nombre(forma):
    bajo = str(forma or "").lower()
    if bajo in _NOMBRES_QUE_SEMBLEN_COMUNS:
        return False
    return bajo in _NO_NOMBRES_BRUT or _plegar(bajo) in _NO_NOMBRES


# Prova real 2026-12-23 (El salto publicat, Consumo): pronoms,
# interrogatius, interjeccions, adverbis i formes verbals molt comuns
# capitalitzades a inici de frase/diàleg es convertien en «personatges»
# (Ya, Tú, Ah, Joder, Todos, Pienso…) i en variants de nom falses.
# Són paraules comunes ca/es/en, mai noms propis d'un manuscrit.
_PALABRAS_COMUNES = {
    "ah", "oh", "eh", "mierda", "pues", "coño", "hostia", "òstia", "ya", "ja", "tú", "tu", "vosotros", "vosotras",
    "ella", "ellas", "ellos", "nadie", "alguien", "ningú", "algú",
    "todos", "todas", "todo", "toda", "tots", "totes", "tot", "tota",
    "otra", "otro", "otros", "otras", "altra", "altre", "altres",
    "muy", "molt", "más", "més", "menos", "menys", "también", "també",
    "tampoco", "tampoc", "todavía", "encara", "aún", "aunque", "encara",
    "porque", "perquè", "gracias", "gràcies", "joder", "basta", "vale",
    "bueno", "buenos", "buenas", "bien", "bé", "mal", "mis", "tus",
    "sus", "nuestro", "nuestra", "nuestros", "nuestras", "nostre",
    "nostra", "cuánto", "cuánta", "cuántos", "cuántas", "quant",
    "quanta", "quants", "quantes", "cuál", "cuáles", "quin", "quina",
    "quins", "quines", "estoy", "estás", "está", "estamos", "estáis",
    "están", "estaba", "estabas", "estábamos", "estaban", "estaré",
    "estará", "estarán", "estic", "estàs", "està", "estem", "esteu",
    "estan", "estava", "estaven", "soy", "eres", "es", "somos", "son",
    "era", "eras", "éramos", "eran", "fue", "fueron", "sóc", "ets",
    "és", "som", "sou", "són", "eren", "fou", "foren", "voy", "vas",
    "va", "vamos", "van", "iba", "ibas", "íbamos", "iban", "vaig",
    "anava", "anaven", "había", "habían", "hubo", "hay", "habrá",
    "hi", "havia", "havien", "vio", "ve", "ves", "veo", "veig", "veu",
    "sigues", "sigue", "siguen", "segueix", "segueixen", "llevo",
    "llevas", "lleva", "llevamos", "llevan", "llego", "llega", "llegan",
    "lleno", "llena", "pienso", "piensa", "piensan", "penso", "pensa",
    "pensan", "quiero", "quieres", "quiere", "quería", "vull", "vol",
    "puedo", "puedes", "puede", "podía", "puc", "pot", "podia", "sé",
    "sabes", "sabe", "sabía", "saben", "sabia", "tenía", "tenían",
    "tengo", "tienes", "tiene", "tenia", "tenien", "hacia", "hacía",
    "feia", "tres", "tras", "solo", "sólo", "para",
    "pasa", "pasó", "pasaron", "pase", "primero", "primera", "primer",
    "primera", "segundo", "segunda", "segon", "segona", "aquella",
    "aquellas", "aquello", "aquellos", "aquell", "aquella", "este",
    "esta", "estos", "estas", "aquest", "aquesta", "ese", "esa",
    "esos", "esas", "aquel", "aquella", "dime", "dice", "dije",
    "diu", "digues", "ahora", "ara", "hoy", "avui", "ayer", "ahir",
    "mañana", "demà", "noche", "nit", "día", "dia", "casa", "vida",
    "papá", "mamá", "pare", "mare", "señor", "señora", "senyor",
    "senyora", "dios", "déu", "caminaron", "llevamos", "permanecieron",
    "sonrió", "apoyó", "escribía", "parecía", "sintiendo", "sonriendo",
    "gracias", "perdón", "perdó", "hola", "adiós", "adéu", "vamos",
    "venga", "vinga", "mira", "mireu", "oye", "escolta", "claro",
    "clar", "seguro", "segur", "quizá", "quizás", "potser", "acaso",
    "vez", "vegada", "siempre", "sempre", "nunca", "mai",
    "jamás", "luego", "després", "pronto", "aviat", "tarde", "tard",
    "temprano", "d'hora", "cerca", "prop", "lejos", "lluny", "dentro",
    "dins", "fuera", "fora", "arriba", "dalt", "abajo", "baix",
    "delante", "davant", "detrás", "darrere", "encima", "sobre",
    "debajo", "sota", "entre", "contra", "desde", "des", "hasta",
    "fins", "hacia", "cap", "según", "segons", "sin", "sense", "con",
    "amb", "por", "per", "para", "per", "the", "and", "but", "when",
    "then", "after", "before", "here", "there", "this", "that",
    "what", "how", "where", "who", "why", "all", "every", "each",
    "some", "any", "no", "yes", "well", "now", "today", "tonight",
    "please", "thanks", "sorry", "hello", "goodbye", "mr", "mrs",
}

# Mateix bug que a importacion_escritor: accents contra forma plegada.
_NO_NOMBRES = {_plegar(x) for x in _NO_NOMBRES | _PALABRAS_COMUNES}


def _ocurrencias_nombres(caps):
    """{forma: [(cap, inicio, fin, es_inicio_frase, palabra_anterior)]}"""
    salida = {}
    for cap in caps:
        texto = cap["texto"]
        for m in _NOMBRE_TOKEN.finditer(texto):
            forma = m.group(1)
            if _es_no_nombre(forma) or len(forma) < 3:
                continue
            # Sense copiar el prefix (O(n²) per capítol, El salto 11 s):
            # només cal l'últim caràcter no blanc anterior.
            j = m.start() - 1
            while j >= 0 and texto[j].isspace():
                j -= 1
            inicio_frase = (j < 0 or texto[j] in ".!?…\n:;—-«\"“(¡¿")
            previas = _PALABRA.findall(texto[max(0, m.start() - 40):m.start()])
            anterior = previas[-1].lower() if previas else ""
            salida.setdefault(forma, []).append(
                (cap, m.start(1), m.end(1), inicio_frase, anterior))
    return salida


def _distancia(a, b):
    if abs(len(a) - len(b)) > 2:
        return 99
    fila = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        nueva = [i]
        for j, cb in enumerate(b, 1):
            nueva.append(min(fila[j] + 1, nueva[j - 1] + 1,
                             fila[j - 1] + (ca != cb)))
        fila = nueva
    return fila[-1]


# ── Detector 1: edats ─────────────────────────────────────────────────
_RE_EDAD = re.compile(
    r"(?:\b[Ll]'|\b(?i:el|la|en|na)\s+)?"
    r"(?P<nombre>[A-ZÀ-ÖØ-Þ][\wÀ-ÿ']+)"
    r"(?:\s*,\s*(?i:de\s+|amb\s+|con\s+|aged\s+)?"
    r"|\s+(?i:tenía|tiene|té|tenia|tenen|tienen|era de|és de|es de|"
    r"was|is|turned|va fer|feia|hizo|cumplió|cumple|fa)\s+"
    r"|\s*\(\s*)"
    r"(?P<edad>(?i:" + _ALT_NUM + r"))\s+(?i:años|anys|years?\s+old)\b"
)


def _edades(caps):
    """[(nombre_plegado, nombre, edad, cap, ini_edad, fin_edad, ini, fin)]"""
    salida = []
    for cap in caps:
        for m in _RE_EDAD.finditer(cap["texto"]):
            nombre = m.group("nombre")
            if _es_no_nombre(nombre):
                continue
            edad = _numero(m.group("edad"))
            if edad is None or not (0 < edad < 130):
                continue
            # «fa X anys» sense nom a prop ja queda fora pel patró; però
            # «Marc fa tres anys que...» no és edat:
            resto = cap["texto"][m.end():m.end() + 12].lower()
            if resto.startswith((" que", " que ", " ago")):
                continue
            salida.append((_plegar(nombre), nombre, edad, cap,
                           m.start("edad"), m.end(), m.start(), m.end()))
    salida.sort(key=lambda x: (x[3]["indice"], x[6]))
    return salida


def _texto_entre(caps, cap1, fin1, cap2, ini2):
    if cap1["indice"] == cap2["indice"]:
        return cap1["texto"][fin1:ini2]
    partes = [cap1["texto"][fin1:]]
    for cap in caps:
        if cap1["indice"] < cap["indice"] < cap2["indice"]:
            partes.append(cap["texto"])
    partes.append(cap2["texto"][:ini2])
    return "\n".join(partes)


def _detectar_edades(caps, idioma, recursos):
    avisos = []
    por_nombre = {}
    for reg in _edades(caps):
        por_nombre.setdefault(reg[0], []).append(reg)
    for clave, regs in por_nombre.items():
        for anterior, actual in zip(regs, regs[1:]):
            _, nombre, e1, cap1, _, fin_edad1, ini1, fin1 = anterior
            _, _, e2, cap2, ini_edad2, fin_edad2, ini2, fin2 = actual
            if e1 == e2:
                continue
            # Senyal de flashback a prop de la segona edat: recurs vàlid.
            ventana = cap2["texto"][max(0, ini2 - 600):ini2] + " " + \
                cap2["titulo"]
            tipo, _m = _recurso_en(ventana)
            if tipo in ("flashback", "somni", "carta") and e2 < e1:
                recursos.append({
                    "tipo": tipo, "categoria": "continuidad",
                    "descripcion": _t(idioma, "recurso",
                                      a="%s anys" % e1, b="%s anys" % e2,
                                      tipo=tipo),
                    "pruebas": [_prueba(cap1, ini1, fin1),
                                _prueba(cap2, ini2, fin2)],
                })
                continue
            entre = _texto_entre(caps, cap1, fin1, cap2, ini2)
            paso = _paso_declarado(entre)
            diferencia = e2 - e1
            if diferencia > 0:
                if paso is None or paso >= diferencia:
                    continue  # pas declarat suficient
                if diferencia == 1:
                    continue  # un aniversari no declarat és plausible
            severidad = "critica" if diferencia < 0 else "moderada"
            fragmento_edad = cap2["texto"][ini_edad2:fin_edad2]
            propuesto = re.sub(r"^\S+", str(e1), fragmento_edad, count=1)
            avisos.append(_aviso(
                idioma, "continuidad", severidad, "error_probable",
                "edad|%s|%s|%s" % (clave, e1, e2),
                _t(idioma, "edad_que", nom=nombre, a1=e1, a2=e2),
                _t(idioma, "edad_porque"),
                [_prueba(cap1, ini1, fin1), _prueba(cap2, ini2, fin2)],
                _correccion("sustituir",
                            _t(idioma, "edad_corr", a1=e1),
                            _donde(cap2, ini_edad2, fin_edad2), propuesto),
            ))
    return avisos


# ── Detector 2: variants de nom ───────────────────────────────────────
def _minusculas_libro(caps):
    """{forma plegada: vegades en minúscula} de tot el llibre."""
    from collections import Counter
    conteo = Counter()
    for cap in caps:
        for tok in _PALABRA.findall(cap["texto"]):
            if tok.islower():
                conteo[_plegar(tok)] += 1
    return conteo


def _es_nombre_probable(forma, regs, minusculas, minimo_mitad=2):
    """Nom propi probable: mig frase i no comú en minúscula.

    Prova real 2026-12-23 (El salto publicat): sense això, «Iba»,
    «Joder», «Gracias» o «Muy» eren personatges desapareguts i les
    variants de verbs eren noms escrits de dues maneres.
    """
    if _es_no_nombre(forma):
        return False
    if sum(1 for r in regs if not r[3]) < minimo_mitad:
        return False
    return minusculas.get(_plegar(forma), 0) < 3


# Marques d'una altra llengua a la frase: variants estrangeres
# intencionals (Italia/Italie, China/Cina, Europa/Europe en anuncis
# de competició d'El salto) no són errades de nom.
_MARCAS_EXTRANJERAS = {
    "fr": {"au", "aux", "et", "les", "des", "est", "pour", "avec",
           "mesdames", "messieurs", "bienvenue", "représentant",
           "prochaine", "championnats", "gymnastique", "artistique"},
    "it": {"è", "per", "i", "il", "lo", "gli", "corpo", "libero",
           "rappresentante", "pieno", "hotel", "signore", "certo",
           "ecco", "mondiali", "cina", "italia"},
    "en": {"the", "and", "welcome", "ladies", "gentlemen", "european",
           "artistic", "gymnastics", "championships", "representing"},
    "de": {"und", "die", "der", "das", "ist", "nicht", "bitte"},
}


def _frase_extranjera(cap, inicio, fin, idioma_libro):
    ini, fi = _frase_en(cap["texto"], inicio, fin)
    palabras = {p.lower() for p in _PALABRA.findall(cap["texto"][ini:fi])}
    return any(lengua != idioma_libro
               and len(palabras & marcas) >= 2
               for lengua, marcas in _MARCAS_EXTRANJERAS.items())


def _detectar_variantes(caps, idioma, personajes_conocidos):
    avisos = []
    ocurrencias = _ocurrencias_nombres(caps)
    conocidos = {_plegar(n.split()[0]) for n in personajes_conocidos}
    # Paraules comunes: si la forma surt sovint en minúscula al text
    # («torna», «sols», «thought», «padre»), la majúscula és principi
    # de frase, no un nom. Corpus 23/12/2026: 25-58 avisos de noms
    # per llibre clàssic, gairebé tots d'aquest tipus.
    _minusculas = _minusculas_libro(caps)
    # Agrupades per inicial i longitud semblant: comparar tot contra
    # tot era el coll d'ampolla en novel·les senceres.
    por_inicial = {}
    for forma in ocurrencias:
        por_inicial.setdefault(_plegar(forma)[0], []).append(forma)
    pares = []
    for grupo in por_inicial.values():
        grupo = sorted(grupo)
        for i, forma_a in enumerate(grupo):
            for forma_b in grupo[i + 1:]:
                if abs(len(forma_a) - len(forma_b)) <= 2:
                    pares.append((forma_a, forma_b))
    for forma_a, forma_b in pares:
        if True:
            pa, pb = _plegar(forma_a), _plegar(forma_b)
            if pa == pb:
                # Només difereixen en accents/majúscules. Sense guarda
                # de freqüència això avisava Como/Cómo (49/22 a El
                # salto publicat): cal consolidada i variant rara.
                canon, var = (forma_a, forma_b) \
                    if len(ocurrencias[forma_a]) >= len(ocurrencias[forma_b]) \
                    else (forma_b, forma_a)
                if len(ocurrencias[canon]) < 3 \
                        or len(ocurrencias[var]) > 2 \
                        or len(ocurrencias[canon]) \
                        < len(ocurrencias[var]) * 2:
                    continue
            else:
                if pa[0] != pb[0] or min(len(pa), len(pb)) < 4:
                    continue
                dist = _distancia(pa, pb)
                limite = 1 if min(len(pa), len(pb)) < 7 else 2
                if dist > limite:
                    continue
                # Conservador: una forma consolidada i l'altra rara, i
                # no dos personatges coneguts diferents.
                if pa in conocidos and pb in conocidos:
                    continue
                na, nb = len(ocurrencias[forma_a]), len(ocurrencias[forma_b])
                canon, var = (forma_a, forma_b) if na >= nb \
                    else (forma_b, forma_a)
                n_canon, n_var = max(na, nb), min(na, nb)
                if n_canon < 3 or n_var > 2 or n_canon < n_var * 2:
                    continue
            # Paraula comuna en minúscula: no és nom (llevat que
            # l'autor l'hagi declarat personatge conegut).
            # La variant comuna en minúscula («Cara a cara» contra
            # Clara coneguda) no és variant encara que el canon sigui
            # personatge declarat.
            if (_minusculas.get(_plegar(var), 0) >= 3
                    and _plegar(var) not in conocidos) or (
                    _minusculas.get(_plegar(canon), 0) >= 3
                    and _plegar(canon) not in conocidos):
                continue
            # Només plural («Padre/Padres», «Pireneu/Pireneus»): és
            # flexió, no variant ortogràfica d'un nom.
            _pc, _pv = _plegar(canon), _plegar(var)
            if (_pc + "s" == _pv or _pv + "s" == _pc
                    or _pc + "es" == _pv or _pv + "es" == _pc) \
                    and _pc not in conocidos:
                continue
            # Possessiu anglès («Gringoire/Gringoire's») i diminutiu/
            # augmentatiu («Antoñona/Antoñita», «Platero/Platerón»):
            # formes volgudes de l'autor, no errors d'escriptura.
            if _pv in (_pc + "'s", _pc + "’s") or _pc in (_pv + "'s",
                                                         _pv + "’s"):
                continue
            _pref = 0
            for _a, _b in zip(_pc, _pv):
                if _a != _b:
                    break
                _pref += 1
            _suf = ("ita", "ito", "eta", "ete", "on", "ona")
            if _pref >= 5 and (_pv[_pref:] in _suf
                               or _pc[_pref:] in _suf
                               or (_pv[_pref:] in ("o", "a")
                                   and _pc[_pref:] in _suf)
                               or (_pc[_pref:] in ("o", "a")
                                   and _pv[_pref:] in _suf)):
                continue
            # Les dues formes han d'aparèixer enmig de frase alguna
            # vegada (si no, pot ser una paraula comuna capitalitzada
            # a principi de frase/diàleg). Abans el fallback
            # «or ocurrencias[var]» anul·lava aquesta porta.
            regs_var = [r for r in ocurrencias[var] if not r[3]]
            regs_canon = [r for r in ocurrencias[canon] if not r[3]]
            if not regs_var and _plegar(var) not in conocidos:
                continue
            if len(regs_canon) < 2:
                if _plegar(canon) not in conocidos:
                    continue
                regs_canon = regs_canon or ocurrencias[canon]
            regs_var = regs_var or ocurrencias[var]
            # Variant com a cognom d'una altra persona o referència
            # familiar («hermanos Marx», «Ruiz Aguilar» a la bio):
            # paraula anterior «hermanos/familia» o nom capitalitzat
            # diferent del canon = una altra persona, no errada.
            def _contexto_otra_persona(reg):
                cap_r, ini_r = reg[0], reg[1]
                previas = _PALABRA.findall(
                    cap_r["texto"][max(0, ini_r - 40):ini_r])
                if not previas:
                    return False
                anterior = previas[-1]
                if anterior.lower() in ("hermanos", "germans",
                                        "familia", "família",
                                        "brothers", "sisters"):
                    return True
                return (anterior[:1].isupper()
                        and _plegar(anterior) != _plegar(canon)
                        and _plegar(anterior) not in _NO_NOMBRES)
            if all(_contexto_otra_persona(r) for r in regs_var):
                continue
            # Variant només en frases d'una altra llengua: intencional
            # (anuncis de competició, diàleg estranger citat).
            if all(_frase_extranjera(r[0], r[1], r[2], idioma)
                   for r in regs_var):
                continue
            cap_v, ini_v, fin_v = regs_var[0][0], regs_var[0][1], regs_var[0][2]
            cap_c, ini_c, fin_c = (regs_canon[0][0], regs_canon[0][1],
                                   regs_canon[0][2])
            avisos.append(_aviso(
                idioma, "nombres", "moderada", "error_probable",
                "nombre|%s|%s" % (_plegar(canon), _plegar(var)),
                _t(idioma, "nombre_que", canon=canon,
                   n1=len(ocurrencias[canon]), var=var,
                   n2=len(ocurrencias[var])),
                _t(idioma, "nombre_porque"),
                [_prueba(cap_c, ini_c, fin_c), _prueba(cap_v, ini_v, fin_v)],
                _correccion("sustituir",
                            _t(idioma, "nombre_corr", var=var, canon=canon),
                            _donde(cap_v, ini_v, fin_v), canon),
            ))
    return avisos


# ── Detector 3: dates ─────────────────────────────────────────────────
_MESES = {}
for _i, _nombres in enumerate([
        ("gener", "enero", "january"), ("febrer", "febrero", "february"),
        ("març", "marzo", "march"), ("abril", "abril", "april"),
        ("maig", "mayo", "may"), ("juny", "junio", "june"),
        ("juliol", "julio", "july"), ("agost", "agosto", "august"),
        ("setembre", "septiembre", "september"),
        ("octubre", "octubre", "october"),
        ("novembre", "noviembre", "november"),
        ("desembre", "diciembre", "december")], 1):
    for _n in _nombres:
        _MESES[_n] = _i
_ALT_MESES = "|".join(sorted(_MESES, key=len, reverse=True))
_DIAS_SEMANA = {}
for _i, _nombres in enumerate([
        ("dilluns", "lunes", "monday"), ("dimarts", "martes", "tuesday"),
        ("dimecres", "miércoles", "miercoles", "wednesday"),
        ("dijous", "jueves", "thursday"),
        ("divendres", "viernes", "friday"),
        ("dissabte", "sábado", "sabado", "saturday"),
        ("diumenge", "domingo", "sunday")]):
    for _n in _nombres:
        _DIAS_SEMANA[_n] = _i
_ALT_DIAS = "|".join(sorted(_DIAS_SEMANA, key=len, reverse=True))

_RE_FECHA = re.compile(
    r"(?:(?P<dia_semana>" + _ALT_DIAS + r")\s*,?\s+)?"
    r"(?:(?P<d1>\d{1,2})\s+(?:de\s+)?(?P<m1>" + _ALT_MESES + r")"
    r"(?:\s+(?:de\s+)?(?P<a1>\d{4}))?"
    r"|(?P<m2>" + _ALT_MESES + r")\s+(?P<d2>\d{1,2})(?:st|nd|rd|th)?"
    r"(?:\s*,\s*(?P<a2>\d{4}))?)",
    re.I)
_RE_NACIMIENTO = re.compile(
    # Nom i verb de naixement gairebé adjacents: si hi ha un altre nom
    # entre mig («Clara leyó que Marc había nacido»), el subjecte és
    # l'últim nom, no el primer de la frase.
    r"(?P<nombre>[A-ZÀ-ÖØ-Þ][\wÀ-ÿ']+)"
    r"(?:\s*,\s*|\s+)(?:[a-zà-öø-ÿ']+\s+){0,2}?"
    r"\b(?i:va néixer|havia nascut|nascut|nascuda|nació|había nacido|"
    r"nacido|nacida|was born|born)\b")
_RE_ANY_NACIMIENTO = re.compile(
    r"^\s*(?:el|la|en|in|on|al|a)?\s*(?:\d{1,2}\s+(?:de\s+)?\w+\s+"
    r"(?:de\s+)?)?(?P<any>1[5-9]\d\d|20\d\d)\b", re.I)
_RE_ANY = re.compile(r"\b(?:l'any|el año|en el año|in the year|in|el|en)\s+"
                     r"(?P<any>1[5-9]\d\d|20\d\d)\b", re.I)


def _fechas(caps):
    salida = []
    for cap in caps:
        for m in _RE_FECHA.finditer(cap["texto"]):
            dia = int(m.group("d1") or m.group("d2"))
            mes = _MESES[(m.group("m1") or m.group("m2")).lower()]
            anyo = m.group("a1") or m.group("a2")
            salida.append({
                "cap": cap, "inicio": m.start(), "fin": m.end(),
                "dia": dia, "mes": mes,
                "anyo": int(anyo) if anyo else None,
                "dia_semana": _DIAS_SEMANA[m.group("dia_semana").lower()]
                if m.group("dia_semana") else None,
                "dia_semana_texto": m.group("dia_semana"),
            })
    return salida


def _detectar_fechas(caps, idioma):
    avisos = []
    fechas = _fechas(caps)
    for f in fechas:
        cap, ini, fin = f["cap"], f["inicio"], f["fin"]
        frag = cap["texto"][ini:fin]
        valida = True
        if f["anyo"]:
            try:
                fecha = datetime.date(f["anyo"], f["mes"], f["dia"])
            except ValueError:
                valida = False
                fecha = None
        else:
            try:
                datetime.date(2001, f["mes"], f["dia"])
                fecha = None
            except ValueError:
                valida = False
                fecha = None
        if not valida:
            avisos.append(_aviso(
                idioma, "fechas", "moderada", "error_probable",
                "fecha_invalida|%s" % _plegar(frag),
                _t(idioma, "fecha_invalida_que", frag=frag),
                _t(idioma, "generico_porque"),
                [_prueba(cap, ini, fin)],
                _correccion("sustituir", _t(idioma, "fecha_corr"),
                            _donde(cap, ini, fin), frag),
            ))
            continue
        if fecha and f["dia_semana"] is not None \
                and fecha.weekday() != f["dia_semana"]:
            avisos.append(_aviso(
                idioma, "fechas", "moderada", "error_probable",
                "fecha_semana|%s" % _plegar(frag),
                _t(idioma, "fecha_semana_que", frag=frag,
                   dia=f["dia_semana_texto"]),
                _t(idioma, "generico_porque"),
                [_prueba(cap, ini, fin)],
                _correccion("sustituir",
                            _t(idioma, "fecha_semana_corr"),
                            _donde(cap, ini, fin), frag),
            ))
    # Naixements contradictoris del mateix personatge.
    nacimientos = {}
    for cap in caps:
        for m in _RE_NACIMIENTO.finditer(cap["texto"]):
            nombre = m.group("nombre")
            if _es_no_nombre(nombre):
                continue
            # La data ha de venir just després del verb de naixement.
            resto = cap["texto"][m.end():m.end() + 60]
            mf = _RE_FECHA.search(resto)
            if mf and mf.start() <= 25:
                dia = int(mf.group("d1") or mf.group("d2"))
                mes = _MESES[(mf.group("m1") or mf.group("m2")).lower()]
                anyo = mf.group("a1") or mf.group("a2")
                fecha = (int(anyo) if anyo else None, mes, dia)
                fin = m.end() + mf.end()
                texto_fecha = resto[mf.start():mf.end()]
            else:
                # Només l'any: «nació en 1990» vs «nació en 1992».
                ma = _RE_ANY_NACIMIENTO.match(resto)
                if not ma:
                    continue
                fecha = (int(ma.group("any")), None, None)
                fin = m.end() + ma.end()
                texto_fecha = resto[:ma.end()].strip()
            nacimientos.setdefault(_plegar(nombre), []).append({
                "nombre": nombre, "cap": cap,
                "inicio": m.start(), "fin": fin,
                "fecha": fecha, "texto_fecha": texto_fecha,
            })
    for clave, regs in nacimientos.items():
        distintas = []
        for r in regs:
            if r["fecha"] not in [d["fecha"] for d in distintas]:
                distintas.append(r)
        if len(distintas) < 2:
            continue
        r1, r2 = distintas[0], distintas[1]
        avisos.append(_aviso(
            idioma, "fechas", "critica", "error_probable",
            "nacimiento|%s|%s|%s" % (clave, r1["fecha"], r2["fecha"]),
            _t(idioma, "nacimiento_que", nom=r1["nombre"],
               f1=r1["texto_fecha"], f2=r2["texto_fecha"]),
            _t(idioma, "nacimiento_porque"),
            [_prueba(r1["cap"], r1["inicio"], r1["fin"]),
             _prueba(r2["cap"], r2["inicio"], r2["fin"])],
            _correccion("sustituir",
                        _t(idioma, "nacimiento_corr", f1=r1["texto_fecha"]),
                        _donde(r2["cap"], r2["inicio"], r2["fin"]),
                        r2["cap"]["texto"][r2["inicio"]:r2["fin"]]),
        ))
        # Edat dita vs any de naixement i any explícit de l'escena.
    edades_libro = _edades(caps)
    for clave, regs in nacimientos.items():
        anyo_nac = next((r["fecha"][0] for r in regs if r["fecha"][0]), None)
        if not anyo_nac:
            continue
        for _c, nombre, edad, cap, ini_e, fin_e, ini, fin in edades_libro:
            if _c != clave:
                continue
            ventana = cap["texto"][max(0, ini - 120):ini]
            ma = None
            for ma in _RE_ANY.finditer(ventana):
                pass
            if not ma:
                continue
            anyo_escena = int(ma.group("any"))
            esperada = anyo_escena - anyo_nac
            if abs(edad - esperada) <= 1:
                continue
            avisos.append(_aviso(
                idioma, "fechas", "moderada", "error_probable",
                "edad_fecha|%s|%s|%s" % (clave, anyo_escena, edad),
                _t(idioma, "edad_fecha_que", nom=nombre,
                   any_naix=anyo_nac, any=anyo_escena,
                   esperada=esperada, dita=edad),
                _t(idioma, "edad_porque"),
                [_prueba(regs[0]["cap"], regs[0]["inicio"], regs[0]["fin"]),
                 _prueba(cap, ini, fin)],
                _correccion("sustituir",
                            _t(idioma, "edad_corr", a1=esperada),
                            _donde(cap, ini_e, fin_e),
                            re.sub(r"^\S+", str(esperada),
                                   cap["texto"][ini_e:fin_e], count=1)),
            ))
    return avisos


# ── Detector 4: dos llocs alhora (explícit) ───────────────────────────
_RE_DOS_LUGARES = re.compile(
    r"(?P<nombre>[A-ZÀ-ÖØ-Þ][\wÀ-ÿ']+)\s+"
    r"(?i:era|estava|estaba|was|is|és)\s+(?i:a|en|al|at|in)\s+"
    r"(?P<l1>[A-ZÀ-ÖØ-Þ][\wÀ-ÿ']+)"
    r"[^.!?\n]{0,80}?"
    r"(?i:al mateix temps|al mismo tiempo|at the same time|alhora|"
    r"a la vegada|a la vez|simultàniament|simultáneamente|"
    r"simultaneously|mentre|mientras|while)"
    r"[^.!?\n]{0,80}?"
    r"(?:(?P=nombre)\s+)?(?i:també\s+|también\s+|also\s+)?"
    r"(?i:era|estava|estaba|was|is|és)\s+(?i:a|en|al|at|in)\s+"
    r"(?P<l2>[A-ZÀ-ÖØ-Þ][\wÀ-ÿ']+)")


def _detectar_dos_lugares(caps, idioma):
    avisos = []
    for cap in caps:
        for m in _RE_DOS_LUGARES.finditer(cap["texto"]):
            if _plegar(m.group("l1")) == _plegar(m.group("l2")):
                continue
            if _es_no_nombre(m.group("nombre")):
                continue
            avisos.append(_aviso(
                idioma, "continuidad", "critica",
                "posible_misterio_intencionado",
                "dos_lugares|%s|%s|%s" % (_plegar(m.group("nombre")),
                                          _plegar(m.group("l1")),
                                          _plegar(m.group("l2"))),
                _t(idioma, "lugar_que", nom=m.group("nombre"),
                   l1=m.group("l1"), l2=m.group("l2")),
                _t(idioma, "lugar_porque"),
                [_prueba(cap, m.start(), m.end())],
                _correccion("sustituir",
                            _t(idioma, "lugar_corr", l1=m.group("l1")),
                            _donde(cap, m.start("l2"), m.end("l2")),
                            m.group("l1")),
            ))
    return avisos


# ── Detector 5: objecte que canvia de propietari/lloc ─────────────────
_RE_OBJETO_PROPIETARIO = re.compile(
    r"\b(?i:la|el|l'|the)\s+(?P<obj>[a-zà-öø-ÿ']{3,20})\s+"
    r"(?i:era de|és de|es de|pertanyia a|pertenecía a|belonged to|"
    r"era del|era de la|és del|es del)\s+"
    r"(?:(?i:el|la|en|na)\s+)?(?P<prop>[A-ZÀ-ÖØ-Þ][\wÀ-ÿ']+)")
_RE_OBJETO_LUGAR = re.compile(
    r"\b(?i:la|el|l'|the)\s+(?P<obj>[a-zà-öø-ÿ']{3,20})\s+"
    r"(?i:era|estava|estaba|was|is|és)\s+(?i:a|en|al|at|in)\s+"
    r"(?P<lugar>[A-ZÀ-ÖØ-Þ][\wÀ-ÿ']+)")
_VERBOS_ENTREGA = re.compile(
    r"\b(?:va donar|donà|va entregar|entregà|va passar|passà|va regalar|"
    r"regalà|va deixar|dio|entregó|regaló|dejó|pasó|gave|handed|passed|"
    r"lent|returned|va tornar|devolvió)\b", re.I)
_OBJETOS_ABSTRACTOS = {
    "casa", "vida", "història", "historia", "idea", "veritat", "verdad",
    "culpa", "raó", "razón", "por", "miedo", "nit", "noche", "dia",
    "día", "ciutat", "ciudad", "família", "familia", "veu", "voz",
    "mirada", "somriure", "sonrisa", "mañana", "matí", "tarde", "tarda",
}


def _detectar_objetos(caps, idioma, objetos_conocidos):
    avisos = []
    conocidos = {_plegar(o) for o in objetos_conocidos}
    for patron, campo, clave_que, clave_corr in (
            (_RE_OBJETO_PROPIETARIO, "prop", "objeto_que", "objeto_corr"),
            (_RE_OBJETO_LUGAR, "lugar", "objeto_lugar_que",
             "objeto_lugar_corr")):
        por_objeto = {}
        for cap in caps:
            for m in patron.finditer(cap["texto"]):
                obj = m.group("obj").lower()
                if obj in _OBJETOS_ABSTRACTOS:
                    continue
                if conocidos and _plegar(obj) not in conocidos \
                        and not any(_plegar(obj) in c for c in conocidos):
                    continue
                por_objeto.setdefault(_plegar(obj), []).append(
                    (obj, m.group(campo), cap, m))
        for clave, regs in por_objeto.items():
            for (obj1, val1, cap1, m1), (obj2, val2, cap2, m2) in \
                    zip(regs, regs[1:]):
                if _plegar(val1) == _plegar(val2):
                    continue
                entre = _texto_entre(caps, cap1, m1.end(), cap2, m2.start())
                if _VERBOS_ENTREGA.search(entre) and re.search(
                        r"(?<![\wÀ-ÿ])%s(?![\wÀ-ÿ])" % re.escape(obj1),
                        entre, re.I):
                    continue  # hi ha entrega explicada
                avisos.append(_aviso(
                    idioma, "continuidad", "moderada",
                    "posible_misterio_intencionado",
                    "objeto|%s|%s|%s|%s" % (clave, campo, _plegar(val1),
                                            _plegar(val2)),
                    _t(idioma, clave_que, obj=obj1, p1=val1, p2=val2,
                       l1=val1, l2=val2),
                    _t(idioma, "objeto_porque"),
                    [_prueba(cap1, m1.start(), m1.end()),
                     _prueba(cap2, m2.start(), m2.end())],
                    _correccion("sustituir",
                                _t(idioma, clave_corr, p1=val1, l1=val1),
                                _donde(cap2, m2.start(campo), m2.end(campo)),
                                val1),
                ))
    return avisos


# ── Detector 6: recompte de grup ──────────────────────────────────────
_RE_GRUPO = re.compile(
    r"\b(?i:els|les|los|las|the|tots|totes|todos|todas|all|eren|eran|"
    r"were|érem|éramos)\s+"
    r"(?P<num>(?i:dos|dues|tres|quatre|cuatro|four|cinc|cinco|five|sis|"
    r"seis|six|set|siete|seven|vuit|ocho|eight|nou|nueve|nine|deu|diez|"
    r"ten))"
    r"\b(?P<resto>[^.!?\n]{0,120})")
_RE_LISTA_NOMBRES = re.compile(
    r"[:—–-]\s*"
    r"((?:[A-ZÀ-ÖØ-Þ][\wÀ-ÿ']+)(?:\s*,\s*[A-ZÀ-ÖØ-Þ][\wÀ-ÿ']+)*"
    r"(?:\s+(?:i|y|and|e)\s+[A-ZÀ-ÖØ-Þ][\wÀ-ÿ']+)?)")


def _detectar_grupo(caps, idioma):
    avisos = []
    for cap in caps:
        for m in _RE_GRUPO.finditer(cap["texto"]):
            resto = m.group("resto")
            ml = _RE_LISTA_NOMBRES.search(resto)
            if not ml:
                continue
            nombres = [n for n in re.split(r"\s*,\s*|\s+(?:i|y|and|e)\s+",
                                           ml.group(1).strip()) if n]
            nombres = [n for n in nombres
                       if not _es_no_nombre(n)]
            declarado = _numero(m.group("num"))
            if not declarado or len(nombres) < 2 \
                    or len(nombres) == declarado:
                continue
            correcto = _PALABRA_NUMERO.get(idioma, {}).get(
                len(nombres), str(len(nombres)))
            frag = cap["texto"][m.start():m.start() + len(m.group(0))]
            avisos.append(_aviso(
                idioma, "continuidad", "moderada", "error_probable",
                "grupo|%s|%s|%s" % (declarado, len(nombres),
                                    _plegar(",".join(nombres))),
                _t(idioma, "grupo_que", frag=cap["texto"][m.start():m.end("num")],
                   n=declarado, m=len(nombres), llista=", ".join(nombres)),
                _t(idioma, "grupo_porque"),
                [_prueba(cap, m.start(), m.end())],
                _correccion("sustituir",
                            _t(idioma, "grupo_corr", correcte=correcto),
                            _donde(cap, m.start("num"), m.end("num")),
                            correcto),
            ))
            _ = frag
    return avisos


# ── Detector 7: personatge que desapareix ─────────────────────────────
_RE_MUERTE = re.compile(
    r"\b(?:va morir|morí|mort|morta|murió|muerto|muerta|died|dead|"
    r"enterrat|enterrado|buried)\b", re.I)


def _detectar_desaparecidos(caps, idioma, personajes_conocidos,
                            lugares_conocidos):
    avisos = []
    total = len(caps)
    if total < 8:
        return avisos
    ocurrencias = _ocurrencias_nombres(caps)
    lugares = {_plegar(l.split()[0]) for l in lugares_conocidos}
    candidatos = {}
    if personajes_conocidos:
        for nombre in personajes_conocidos:
            forma = nombre.split()[0]
            if forma in ocurrencias:
                candidatos[forma] = ocurrencias[forma]
    else:
        minusculas = _minusculas_libro(caps)
        for forma, regs in ocurrencias.items():
            capitulos = {r[0]["indice"] for r in regs}
            if len(regs) < 4 or len(capitulos) < 2:
                continue
            if not _es_nombre_probable(forma, regs, minusculas,
                                       minimo_mitad=2):
                continue
            if _plegar(forma) in lugares:
                continue
            # Si gairebé sempre va precedit de preposició de lloc, és lloc.
            de_lugar = sum(1 for r in regs
                           if r[4] in {"a", "en", "al", "at", "in", "cap",
                                       "desde", "des", "hacia", "to", "from"})
            if de_lugar >= max(2, len(regs) - 1):
                continue
            candidatos[forma] = regs
    umbral = max(5, total // 3)
    for forma, regs in candidatos.items():
        indices = sorted({r[0]["indice"] for r in regs})
        ultimo = indices[-1]
        ausencia = (total - 1) - ultimo
        if ausencia < umbral or ultimo >= total - umbral:
            continue
        # Si el text diu que ha mort, no és un fil obert: mort a prop
        # d'una menció, capítol a capítol (sense unir tot el text
        # posterior per a cada candidat).
        muerto = False
        for cap in caps:
            if cap["indice"] < ultimo or forma not in cap["texto"]:
                continue
            for mm in _RE_MUERTE.finditer(cap["texto"]):
                if forma in cap["texto"][max(0, mm.start() - 120):
                                         mm.end() + 120]:
                    muerto = True
                    break
            if muerto:
                break
        if muerto:
            continue
        cap_ult, ini_ult, fin_ult = [(r[0], r[1], r[2]) for r in regs
                                     if r[0]["indice"] == ultimo][-1]
        cap_siguiente = caps[ultimo + 1] if ultimo + 1 < total else cap_ult
        # Punt d'inserció: final del primer paràgraf del capítol següent.
        texto_sig = cap_siguiente["texto"]
        corte = texto_sig.find("\n\n")
        punto = corte if corte > 0 else min(len(texto_sig), 400)
        avisos.append(_aviso(
            idioma, "fils", "menor", "posible_misterio_intencionado",
            "desaparece|%s|%s" % (_plegar(forma), ultimo),
            _t(idioma, "desaparece_que", nom=forma, ultim=ultimo + 1,
               n=ausencia, fi=total),
            _t(idioma, "desaparece_porque"),
            [_prueba(cap_ult, ini_ult, fin_ult),
             _prueba(cap_siguiente, 0, max(1, punto))],
            _correccion("insertar", _t(idioma, "desaparece_corr"),
                        _donde(cap_siguiente, punto, punto),
                        "\n\n" + _t(idioma, "desaparece_frase", nom=forma)),
        ))
    return avisos


# ── Veu, persona i temps ──────────────────────────────────────────────
_LEXICO = {
    "ca": {
        "primera": {"jo", "em", "me", "meu", "meva", "meus", "meves",
                    "nosaltres", "nostre", "nostra", "sóc", "estic",
                    "tinc", "vaig", "sé", "vull", "puc", "miro", "penso",
                    "camino", "arribo", "entro", "surto", "ric", "ploro",
                    "dormo", "menjo", "escric", "obro", "tanco", "torno",
                    "quedo", "visc", "faig", "dic", "veig", "sento"},
        "tercera": {"ell", "ella", "ells", "elles", "seu", "seva",
                    "seus", "seves"},
        "presente": {"és", "són", "està", "estan", "té", "tenen", "fa",
                     "fan", "diu", "diuen", "mira", "miren", "camina",
                     "caminen", "arriba", "arriben", "entra", "entren",
                     "surt", "surten", "seu", "riu", "riuen", "plora",
                     "pensa", "pensen", "sap", "saben", "vol", "volen",
                     "pot", "poden", "dorm", "dormen", "menja", "beu",
                     "escriu", "llegeix", "obre", "tanca", "agafa",
                     "deixa", "torna", "queda", "sembla", "viu", "mor",
                     "corre", "parla", "veu", "sent", "somriu", "espera",
                     "mira", "respira", "tremola", "calla", "crida",
                     "sóc", "estic", "tinc", "sé", "vull", "puc", "miro",
                     "penso", "camino", "arribo", "entro", "surto",
                     "ric", "ploro", "dormo", "menjo", "escric", "obro",
                     "tanco", "torno", "quedo", "visc", "faig", "dic",
                     "veig", "sento"},
        "pasado": {"era", "eren", "estava", "estaven", "tenia", "tenien",
                   "feia", "feien", "deia", "deien", "sabia", "sabien",
                   "volia", "podia", "dormia", "mirava", "caminava",
                   "arribava", "pensava", "semblava", "vivia", "digué",
                   "féu", "veié", "arribà", "mirà", "entrà", "sortí",
                   "rigué", "plorà", "pensà", "dormí", "menjà", "escriví",
                   "obrí", "tancà", "agafà", "deixà", "tornà", "quedà",
                   "visqué", "morí", "corregué", "parlà", "sentí",
                   "somrigué", "esperà", "cridà", "callà", "fou", "foren",
                   "tingué", "pogué", "volgué", "suposà", "recordava",
                   "recordà", "somniava", "somià"},
    },
    "es": {
        "primera": {"yo", "me", "mí", "mi", "mis", "nosotros", "nosotras",
                    "nuestro", "nuestra", "soy", "estoy", "tengo", "sé",
                    "quiero", "puedo", "miro", "pienso", "camino",
                    "llego", "entro", "salgo", "río", "lloro", "duermo",
                    "como", "escribo", "abro", "cierro", "vuelvo",
                    "quedo", "vivo", "hago", "digo", "veo", "siento",
                    "voy", "fui", "tuve", "estuve"},
        "tercera": {"él", "ella", "ellos", "ellas", "su", "sus"},
        "presente": {"es", "son", "está", "están", "tiene", "tienen",
                     "hace", "hacen", "dice", "dicen", "mira", "miran",
                     "camina", "caminan", "llega", "llegan", "entra",
                     "entran", "sale", "salen", "ríe", "ríen", "llora",
                     "piensa", "piensan", "sabe", "saben", "quiere",
                     "quieren", "puede", "pueden", "duerme", "duermen",
                     "come", "bebe", "escribe", "lee", "abre", "cierra",
                     "coge", "deja", "vuelve", "queda", "parece", "vive",
                     "muere", "corre", "habla", "ve", "siente", "sonríe",
                     "espera", "respira", "tiembla", "calla", "grita",
                     "va", "van", "soy", "estoy", "tengo", "sé",
                     "quiero", "puedo", "miro", "pienso", "camino",
                     "llego", "entro", "salgo", "río", "lloro", "duermo",
                     "como", "escribo", "abro", "cierro", "vuelvo",
                     "quedo", "vivo", "hago", "digo", "veo", "siento",
                     "voy"},
        "pasado": {"era", "eran", "estaba", "estaban", "tenía", "tenían",
                   "hacía", "decía", "sabía", "quería", "podía", "dormía",
                   "miraba", "caminaba", "llegaba", "pensaba", "parecía",
                   "vivía", "fue", "fueron", "dijo", "llegó", "miró",
                   "entró", "salió", "rió", "lloró", "pensó", "supo",
                   "quiso", "pudo", "durmió", "comió", "escribió",
                   "abrió", "cerró", "cogió", "dejó", "volvió", "quedó",
                   "vivió", "murió", "corrió", "habló", "sintió",
                   "sonrió", "esperó", "gritó", "calló", "tuvo",
                   "recordaba", "recordó", "soñaba", "soñó"},
    },
    "en": {
        "primera": {"i", "me", "my", "mine", "we", "us", "our", "am",
                    "i'm", "i've", "i'll", "i'd"},
        "tercera": {"he", "she", "they", "him", "her", "his", "hers",
                    "their", "them", "himself", "herself"},
        "presente": {"is", "are", "has", "have", "does", "says", "goes",
                     "walks", "looks", "arrives", "enters", "leaves",
                     "sits", "laughs", "cries", "thinks", "knows",
                     "wants", "can", "sleeps", "eats", "drinks",
                     "writes", "reads", "opens", "closes", "takes",
                     "returns", "seems", "lives", "dies", "stands",
                     "runs", "speaks", "sees", "hears", "feels",
                     "keeps", "holds", "turns", "smiles", "nods",
                     "waits", "watches", "listens", "breathes", "am"},
        "pasado": {"was", "were", "had", "did", "said", "went", "walked",
                   "looked", "arrived", "entered", "left", "sat",
                   "laughed", "cried", "thought", "knew", "wanted",
                   "could", "slept", "ate", "drank", "wrote", "opened",
                   "closed", "took", "returned", "seemed", "lived",
                   "died", "stood", "ran", "spoke", "saw", "heard",
                   "felt", "kept", "held", "turned", "smiled", "nodded",
                   "waited", "watched", "listened", "breathed",
                   "remembered", "dreamed", "dreamt"},
    },
}
_NO_PASADO_SUFFIX = {"alegría", "historia", "història", "família",
                     "familia", "poesia", "poesía", "teoria", "teoría",
                     "día", "vía", "guía", "policía", "energía",
                     "compañía", "melodía", "filosofía", "geografía",
                     "biografía", "fotografía", "economía", "mayoría",
                     "minoría", "fantasía", "poesía", "ironía"}


def _sin_dialogo(texto):
    """Text sense diàleg citat, per comptar la veu narrativa."""
    texto = re.sub(r"«[^»]*»", " ", texto)
    texto = re.sub(r"“[^”]*”", " ", texto)
    texto = re.sub(r'"[^"\n]*"', " ", texto)
    lineas = []
    for linea in texto.splitlines():
        desnuda = linea.lstrip()
        # Diàleg amb guió (—/–/-- de Gutenberg, Quiroga) i parlant de
        # teatre («Comte d'Orlof: ...», Guimerà): no és veu narrativa.
        if desnuda.startswith(("—", "–", "- ", "--")):
            continue
        # Línia curta: una salutació epistolar («Querida Clara: yo
        # camino...», paràgraf sencer) no és un parlant de teatre.
        if len(desnuda) <= 100 and not re.match(
                r"(?i)^(querid[oa]|estimad[oa]|dear|benvolgut|benvolguda)"
                r"\b", desnuda) and re.match(
                r"^[A-ZÀ-Þ][\wÀ-ÿ']+(?:\s+(?:de|del|la|el)\s+"
                r"[A-ZÀ-Þ][\wÀ-ÿ']+|\s+[dl]['’][A-ZÀ-Þ][\wÀ-ÿ']+"
                r"|\s+[A-ZÀ-Þ][\wÀ-ÿ']+){0,2}"
                r"(?:\s*,\s*_[^_]{1,40}_)?\s*:\s+\S", desnuda):
            continue
        lineas.append(linea)
    return "\n".join(lineas)


def _conteo_voz(texto, idioma):
    lex = _LEXICO.get(idioma, _LEXICO["ca"])
    limpio = _sin_dialogo(texto)
    palabras = [p.lower() for p in _PALABRA.findall(limpio)]
    conteo = {k: sum(p in lex[k] for p in palabras)
              for k in ("primera", "tercera", "presente", "pasado")}
    # Sufixos verbals segurs en minúscula (noms propis fora).
    for p in palabras:
        if p in lex["pasado"] or p in _NO_PASADO_SUFFIX:
            continue
        if idioma == "ca" and (p.endswith(("ava", "aven", "àrem", "aren",
                                            "eren", "iren"))
                               or (p.endswith("à") and len(p) > 3)):
            conteo["pasado"] += 1
        elif idioma == "es" and (p.endswith(("aba", "aban", "ía", "ían"))
                                 or (p.endswith("ó") and len(p) > 3)):
            conteo["pasado"] += 1
        elif idioma == "en" and p.endswith("ed") and len(p) > 4:
            conteo["pasado"] += 1
    if idioma == "ca":
        # Perifràstic: va/van/vam/vas + infinitiu = passat.
        conteo["pasado"] += len(re.findall(
            r"\b(?:vaig|vas|va|vam|vau|van)\s+\w+(?:ar|er|ir|re)\b",
            limpio.lower()))
    # Nom propi com a subjecte seguit de verb: senyal de tercera persona.
    verbos = lex["presente"] | lex["pasado"]

    def es_verbo(palabra):
        p = palabra.lower()
        if p in verbos:
            return True
        if p in _NO_PASADO_SUFFIX:
            return False
        if idioma == "ca":
            return p.endswith(("ava", "aven", "aren", "eren", "iren")) \
                or (p.endswith("à") and len(p) > 3)
        if idioma == "es":
            return p.endswith(("aba", "aban", "ía", "ían")) \
                or (p.endswith("ó") and len(p) > 3)
        return p.endswith("ed") and len(p) > 4

    tokens = [(m.group(0), m.start()) for m in _PALABRA.finditer(limpio)]
    for (palabra, _pos), (siguiente, _p2) in zip(tokens, tokens[1:]):
        if palabra[:1].isupper() and not _es_no_nombre(palabra) \
                and es_verbo(siguiente):
            conteo["tercera"] += 1
    conteo["palabras"] = len(palabras)
    return conteo


def _dominante(a, b, etiqueta_a, etiqueta_b, minimo=5, ratio=0.62):
    total = a + b
    if total < minimo:
        return None, 0.0
    mayor = max(a, b)
    if mayor / total < ratio:
        return None, round(mayor / total, 2)
    return (etiqueta_a if a > b else etiqueta_b), round(mayor / total, 2)


def voz_capitulo(texto, idioma):
    """Persona i temps dominants d'un text, amb recompte. Funció pura."""
    idioma = idioma if idioma in IDIOMAS_SOPORTADOS else "ca"
    texto = str(texto or "")
    _lineas = [l.strip() for l in texto.splitlines() if l.strip()]
    _parlants = sum(1 for l in _lineas if len(l) <= 100 and (
        re.fullmatch(r"[A-ZÀ-Þ][A-ZÀ-Þ']{2,}"
                     r"(?:\s+[A-ZÀ-Þ][A-ZÀ-Þ']+){0,2}\.?", l)
        or re.match(
        r"^[A-ZÀ-Þ][\wÀ-ÿ']+(?:\s+(?:de|del|la|el)\s+"
        r"[A-ZÀ-Þ][\wÀ-ÿ']+|\s+[dl]['’][A-ZÀ-Þ][\wÀ-ÿ']+"
        r"|\s+[A-ZÀ-Þ][\wÀ-ÿ']+){0,2}"
        r"(?:\s*,\s*_[^_]{1,40}_)?\s*:\s+\S", l)))
    c = _conteo_voz(texto, idioma)
    if _lineas and _parlants >= 10 and _parlants / len(_lineas) >= 0.25:
        return {"persona": None, "confianza_persona": 0.0,
                "tiempo": None, "confianza_tiempo": 0.0,
                "conteo": {k: c[k] for k in ("primera", "tercera",
                                             "presente", "pasado",
                                             "palabras")},
                "es_teatro": True}
    persona, conf_p = _dominante(c["primera"], c["tercera"],
                                 "primera", "tercera")
    tiempo, conf_t = _dominante(c["presente"], c["pasado"],
                                "presente", "pasado")
    return {
        "persona": persona, "confianza_persona": conf_p,
        "tiempo": tiempo, "confianza_tiempo": conf_t,
        "conteo": {k: c[k] for k in ("primera", "tercera", "presente",
                                     "pasado", "palabras")},
    }


def _prueba_voz(cap, idioma, categoria_lexico):
    """Primera frase exacta amb una paraula del recompte demanat."""
    lex = _LEXICO.get(idioma, _LEXICO["ca"])[categoria_lexico]
    for m in _PALABRA.finditer(cap["texto"]):
        if m.group(0).lower() in lex:
            return _prueba(cap, m.start(), m.end())
    return _prueba(cap, 0, min(len(cap["texto"]), 80)) if cap["texto"] \
        else None


_ETIQUETA_VOZ = {
    "ca": {"primera": "primera persona", "tercera": "tercera persona",
           "presente": "present", "pasado": "passat"},
    "es": {"primera": "primera persona", "tercera": "tercera persona",
           "presente": "presente", "pasado": "pasado"},
    "en": {"primera": "first person", "tercera": "third person",
           "presente": "present tense", "pasado": "past tense"},
}


def _detectar_voz(caps, idioma_libro, recursos):
    avisos = []
    voces = []
    for cap in caps:
        idioma = cap["idioma"] if cap["idioma"] in IDIOMAS_SOPORTADOS \
            else idioma_libro
        v = voz_capitulo(cap["texto"], idioma)
        v["capitulo_indice"] = cap["indice"]
        v["capitulo_id"] = cap["id"]
        v["capitulo_titulo"] = cap["titulo"]
        v["idioma"] = idioma
        voces.append(v)

    def registrar_cambio(cap_a, cap_b, campo, valor_a, valor_b,
                         ventana_senyal, punto_insercion):
        idioma = idioma_libro
        etiquetas = _ETIQUETA_VOZ[idioma]
        tipo, _m = _recurso_en(ventana_senyal)
        pruebas = [p for p in (_prueba_voz(cap_a, idioma, valor_a),
                               _prueba_voz(cap_b, idioma, valor_b)) if p]
        if tipo:
            recursos.append({
                "tipo": tipo, "categoria": "voz",
                "descripcion": _t(idioma, "recurso",
                                  a=etiquetas[valor_a], b=etiquetas[valor_b],
                                  tipo=tipo),
                "pruebas": pruebas,
            })
            return
        frase = _t(idioma, "voz_frase_" + valor_b) \
            if valor_b in ("pasado", "presente", "primera") else ""
        avisos.append(_aviso(
            idioma, "voz", "moderada", "posible_error",
            "voz|%s|%s|%s|%s" % (campo, valor_a, valor_b,
                                  cap_b["indice"]),
            _t(idioma, "voz_que", a=etiquetas[valor_a],
               b=etiquetas[valor_b]),
            _t(idioma, "voz_porque"),
            pruebas,
            _correccion("insertar", _t(idioma, "voz_corr"),
                        _donde(cap_b, punto_insercion, punto_insercion),
                        frase),
        ))

    # Canvis entre capítols.
    for (cap_a, voz_a), (cap_b, voz_b) in zip(zip(caps, voces),
                                              zip(caps[1:], voces[1:])):
        for campo in ("persona", "tiempo"):
            va, vb = voz_a[campo], voz_b[campo]
            if va and vb and va != vb:
                ventana = cap_b["titulo"] + "\n" + cap_b["texto"][:900]
                registrar_cambio(cap_a, cap_b, campo, va, vb, ventana, 0)
    # Canvis dins del capítol: blocs de paràgrafs amb senyal clar.
    for cap, voz in zip(caps, voces):
        if voz.get("es_teatro"):
            continue  # teatre: no hi ha veu narrativa que canviï
        idioma = voz["idioma"]
        parrafos = [(m.start(), m.group(0)) for m in
                    re.finditer(r"[^\n]+(?:\n(?!\n)[^\n]+)*", cap["texto"])
                    if m.group(0).strip()]
        bloques = []
        for ini, texto_p in parrafos:
            v = voz_capitulo(texto_p, idioma)
            if v["tiempo"] and v["conteo"]["presente"] \
                    + v["conteo"]["pasado"] >= 4:
                bloques.append((ini, texto_p, v["tiempo"]))
        for _ib, ((ini_a, _ta, ta), (ini_b, texto_b, tb)) in enumerate(
                zip(bloques, bloques[1:])):
            if ta == tb:
                continue
            # Present històric / reflexió d'un paràgraf envoltat del
            # temps dominant: recurs normal, no canvi de veu. Només
            # avisa si el temps nou es manté (no torna l'antic en els
            # dos blocs següents). Corpus 23/12/2026: tots els
            # clàssics rebien 1-2 avisos de veu per aquest soroll.
            _seguents = [b[2] for b in bloques[_ib + 2:_ib + 4]]
            if ta in _seguents:
                continue
            # Només si el bloc nou contradiu el dominant del capítol o
            # el bloc anterior era el dominant: evita soroll.
            if voz["tiempo"] and tb == voz["tiempo"] and ta != voz["tiempo"]:
                continue
            ventana = cap["texto"][max(0, ini_b - 400):ini_b + 2000]
            registrar_cambio(cap, cap, "tiempo_interno", ta, tb,
                             ventana, ini_b)
    return avisos, voces


# ── Decisions de l'autor (estat serialitzable) ────────────────────────
def estado_vacio():
    return {"version": 1, "decisiones": {}}


def aplicar_decision(estado, aviso_id, accion, nota=None,
                     texto_editado=None):
    """Retorna un estat nou amb la decisió registrada. No muta l'entrada."""
    if accion not in _ESTADO_POR_ACCION:
        raise ValueError("Acción no válida: %r (válidas: %s)"
                         % (accion, ", ".join(ACCIONES)))
    nuevo = json.loads(json.dumps(estado or estado_vacio()))
    nuevo.setdefault("version", 1)
    nuevo.setdefault("decisiones", {})
    decision = {"accion": accion, "estado": _ESTADO_POR_ACCION[accion]}
    if nota:
        decision["nota"] = str(nota)
    if texto_editado is not None:
        decision["texto_editado"] = str(texto_editado)
    nuevo["decisiones"][str(aviso_id)] = decision
    return nuevo


def _decisiones_de(estado):
    if not isinstance(estado, dict):
        return {}
    decisiones = estado.get("decisiones")
    if isinstance(decisiones, dict):
        return decisiones
    # Format llista tolerat: [{id/aviso_id, accion/estado, ...}]
    salida = {}
    for d in estado.get("decisiones") or []:
        if isinstance(d, dict) and (d.get("id") or d.get("aviso_id")):
            salida[str(d.get("id") or d.get("aviso_id"))] = d
    return salida


# ── Porta de veritat i aplicació de correccions ───────────────────────
def validar_avisos(avisos, capitulos):
    """(válidos, rechazados): cada prueba debe ser texto[inicio:fin] exacto."""
    caps = _normalizar_capitulos(capitulos)
    por_indice = {c["indice"]: c for c in caps}
    validos, rechazados = [], 0
    for aviso in avisos or []:
        if not isinstance(aviso, dict) or not aviso.get("pruebas"):
            rechazados += 1
            continue
        ok = True
        for prueba in aviso["pruebas"]:
            cap = por_indice.get(prueba.get("capitulo_indice"))
            ini, fin = prueba.get("inicio"), prueba.get("fin")
            if cap is None or not isinstance(ini, int) \
                    or not isinstance(fin, int) \
                    or not (0 <= ini < fin <= len(cap["texto"])) \
                    or cap["texto"][ini:fin] != prueba.get("fragmento"):
                ok = False
                break
        if ok:
            validos.append(aviso)
        else:
            rechazados += 1
    return validos, rechazados


def aplicar_correccion_texto(texto, correccion):
    """Aplica una correcció sobre el text d'un capítol, verificant l'àncora.

    Llança ValueError si el fragment original ja no hi és exactament:
    mai aplicar a cegues sobre un text que ha canviat.
    """
    donde = (correccion or {}).get("donde") or {}
    ini, fin = donde.get("inicio"), donde.get("fin")
    original = donde.get("fragmento_original", "")
    propuesto = (correccion or {}).get("texto_propuesto", "")
    if not isinstance(ini, int) or not isinstance(fin, int) \
            or texto[ini:fin] != original:
        raise ValueError("El ancla de la corrección ya no coincide con "
                         "el texto; hay que revisar el aviso.")
    return texto[:ini] + propuesto + texto[fin:]


# ── API principal ─────────────────────────────────────────────────────
# Gèneres on la continuïtat de novel·la no aplica (pla de
# genero_documento: evitar continuidad_asesor). Prova real
# 2026-12-23: l'assessor sobre els poemes de Consumo donava 6 avisos
# falsos. Amb gènere no narratiu, només dates impossibles.
_GENEROS_SIN_CONTINUIDAD = {"poesia", "prosa_poetica", "autoayuda",
                            "ensayo", "tecnico_manual"}


def analizar_libro(capitulos, idioma=None, entidades=None, decisiones=None,
                   idioma_avisos=None, genero=None):
    """Analitza el llibre sencer. Funció pura, resultat JSON-serialitzable.

    capitulos: [{"id", "titulo", "texto", "idioma"?}, ...] o [str, ...]
    entidades: {"personajes": [...], "lugares": [...], "objetos": [...]}
               (noms o dicts amb "nombre"); opcional, millora precisió.
    decisiones: estat de aplicar_decision(); els avisos decidits
               (intencional/rebutjat/acceptat/editat) no es tornen a
               avisar i es compten a resumen["silenciados"].
    """
    caps = _normalizar_capitulos(capitulos)
    texto_total = "\n".join(c["texto"] for c in caps)
    idioma = idioma if idioma in IDIOMAS_SOPORTADOS \
        else _detectar_idioma(texto_total)
    idioma_avisos = idioma_avisos if idioma_avisos in IDIOMAS_SOPORTADOS \
        else idioma
    personajes = _nombres_entidades(entidades, "personajes")
    lugares = _nombres_entidades(entidades, "lugares")
    objetos = _nombres_entidades(entidades, "objetos")

    sin_continuidad = genero in _GENEROS_SIN_CONTINUIDAD
    recursos = []
    avisos = []
    if not sin_continuidad:
        avisos += _detectar_edades(caps, idioma_avisos, recursos)
        avisos += _detectar_variantes(caps, idioma_avisos, personajes)
    avisos += _detectar_fechas(caps, idioma_avisos)
    if not sin_continuidad:
        avisos += _detectar_dos_lugares(caps, idioma_avisos)
        avisos += _detectar_objetos(caps, idioma_avisos, objetos)
        avisos += _detectar_grupo(caps, idioma_avisos)
        avisos += _detectar_desaparecidos(caps, idioma_avisos, personajes,
                                          lugares)
    avisos_voz, voces = _detectar_voz(caps, idioma, recursos)
    if sin_continuidad:
        avisos_voz = []  # la veu per capítol es compta, no s'avisa
    # Els avisos de veu es redacten en l'idioma del llibre; si l'autor
    # demana un altre idioma d'avisos, es regeneren els textos bàsics.
    avisos += avisos_voz

    # Porta de veritat: cap avís sense prova exacta surt d'aquí.
    avisos, rechazados = validar_avisos(avisos, caps)
    recursos_validos = []
    for recurso in recursos:
        if recurso.get("pruebas"):
            ok, _ = validar_avisos([recurso], caps)
            if ok:
                recursos_validos.append(recurso)

    # Decisions prèvies: silencien i deixen constància de l'estat.
    previas = _decisiones_de(decisiones)
    visibles, silenciados = [], 0
    vistos = set()
    for aviso in avisos:
        if aviso["id"] in vistos:
            continue
        vistos.add(aviso["id"])
        decision = previas.get(aviso["id"]) or {}
        estado = decision.get("estado") or _ESTADO_POR_ACCION.get(
            decision.get("accion"), "pendiente")
        aviso["estado"] = estado
        if estado in _ESTADOS_SILENCIADOS:
            silenciados += 1
            continue
        visibles.append(aviso)

    orden = {"critica": 0, "moderada": 1, "menor": 2}
    visibles.sort(key=lambda a: (orden.get(a["severidad"], 3),
                                 a["categoria"], a["id"]))
    resumen = {
        "capitulos": len(caps),
        "palabras": len(_PALABRA.findall(texto_total)),
        "avisos": len(visibles),
        "criticas": sum(a["severidad"] == "critica" for a in visibles),
        "moderadas": sum(a["severidad"] == "moderada" for a in visibles),
        "menores": sum(a["severidad"] == "menor" for a in visibles),
        "recursos_validos": len(recursos_validos),
        "silenciados_por_decision": silenciados,
        "rechazados_sin_prueba": rechazados,
    }
    return {
        "idioma": idioma,
        "genero": genero,
        "nota_genero": (
            "Género no narrativo (%s): no se aplican avisos de "
            "continuidad de novela; solo fechas imposibles." % genero
            if sin_continuidad else None),
        "motor": "local_reglas",
        "avisos": visibles,
        "recursos": recursos_validos,
        "voz_por_capitulo": voces,
        "resumen": resumen,
    }
