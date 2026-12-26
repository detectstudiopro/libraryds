# -*- coding: utf-8 -*-
"""El ganxo per a coautors: «on som, què ha passat, què queda obert i
com podem continuar» per a llibres escrits entre diverses persones.

LibraryDS, nit del 22 al 23 de desembre de 2026. Mòdul **local i
extractiu**, sense IA externa ni xarxa; no edita els mòduls existents
ni toca producció. Pensat perquè un coautor que agafa el llibre a
mitges (o l'autor que torna després de setmanes) es posi al dia sense
rellegir-ho tot i sense que el sistema s'inventi res.

Entrades (totes opcionals menys una amb text):

* ``capitulos``: ``[{"id","titulo","texto","autor"?}, ...]`` o
  ``[str, ...]`` (mateix format que ``asesor_libro``).
* ``texto``: el document sencer; es divideix per encapçalaments de
  capítol/acte si n'hi ha, i si no, és una sola secció (no s'inventen
  capítols).
* ``universo``: sortida de ``libro_completo.consolidar`` (personatges,
  llocs, objectes, escenes, documentació). Si hi és, els fils de
  personatge surten d'allà; si no, de noms recurrents detectats aquí.
* ``decisiones``: decisions preses/intencionals declarades pels
  autors (llista de textos o dicts). Es retornen marcades com a
  declarades, mai verificades pel sistema.
* ``genero``: resultat de ``genero_documento.detectar_genero`` o clau
  de gènere. Si no es passa, es detecta del text. En poesia/autoajuda/
  assaig **no** s'inventen personatges ni escenes: els fils són temes
  recurrents i preguntes obertes.

Regles de veritat: tot el que afirma porta proves exactes
``texto_del_capitulo[inicio:fin] == fragmento``; els resums són frases
literals triades (extractiu, marcat ``inferida``); les propostes de
continuació van marcades ``sugerencia`` i mai com a fets.

API pública (docs/2026-12-23-GENERE-I-GANXO.md):

    generar_gancho(capitulos=None, texto=None, universo=None,
                   idioma=None, genero=None, decisiones=None) -> dict
    validar_pruebas_gancho(gancho, capitulos) -> (validas, rechazadas)

Tot JSON-serialitzable, en català, castellà o anglès segons l'idioma.
"""

import re
import unicodedata

try:
    import genero_documento as _genero
except Exception:  # pragma: no cover
    _genero = None

MOTOR = "local_extractivo_gancho"
IDIOMAS = ("ca", "es", "en")
_GENEROS_NARRATIVOS = ("novela", "relato", "teatro", "infantil")

_PALABRA = re.compile(r"[A-Za-zÀ-ÖØ-öø-ÿĀ-ž']+")
_FRASE = re.compile(r"[^.!?…\n]+(?:[.!?…]+|$)")
_RE_ENCABEZADO = re.compile(
    r"^\s*(?:cap[íi]tulo|cap[íi]tol|chapter|acto|acte|act|escena|"
    r"scene|parte|part)\s+(?:\d+|[ivxlc]+|primer[oa]?|segund[oa]|"
    r"tercer[oa]|one|two|three|first|second|third)\b.*$",
    re.IGNORECASE)
# Marques d'autoria explícites dins del text (conservador: només
# formes inequívoques; un guió amb nom al final no n'és una).
_RE_AUTOR = (
    re.compile(r"\[\s*(?:autor|autora|escrito por|escrit per|"
               r"written by)\s*[:\-]\s*([^\]\n]{2,60})\]", re.IGNORECASE),
    re.compile(r"^\s*(?:autor|autora|escrito por|escrit per|"
               r"written by)\s*[:\-]\s*(.{2,60})\s*$",
               re.IGNORECASE | re.MULTILINE),
)
# Preguntes/misteris que el text deixa oberts de forma explícita.
_MISTERIO = (
    "nadie sabía", "nadie sabe", "ningú no sabia", "ningú sabia",
    "no one knew", "nobody knew", "quedaba por saber",
    "quedava per saber", "remained to be seen", "aún no sabía",
    "encara no sabia", "still did not know", "still didn't know",
    "sin respuesta", "sense resposta", "unanswered",
    "quién había", "qui havia", "who had", "qué había pasado",
    "què havia passat", "what had happened",
)
_TEMAS = {
    "amor": ("amor", "love", "enamora", "beso", "petó", "kiss"),
    "muerte_y_perdida": ("muerte", "mort", "death", "duelo", "dol",
                         "grief", "pérdida", "pèrdua", "loss"),
    "tiempo_y_memoria": ("tiempo", "temps", "time", "memoria",
                         "memòria", "memory", "recuerdo", "record",
                         "pasado", "passat", "past"),
    "libertad": ("libertad", "llibertat", "freedom", "libre",
                 "lliure", "free"),
    "soledad": ("soledad", "solitud", "loneliness", "solo", "sola",
                "sol", "alone"),
    "miedo": ("miedo", "por", "fear", "temor", "espant"),
    "esperanza": ("esperanza", "esperança", "hope"),
    "identidad": ("identidad", "identitat", "identity", "quién soy",
                  "qui sóc", "who i am"),
    "familia": ("familia", "família", "family", "madre", "mare",
                "mother", "padre", "pare", "father"),
    "amistad": ("amistad", "amistat", "friendship", "amigos",
                "amics", "friends"),
    "autoestima": ("autoestima", "self-esteem", "amor propio",
                   "amor propi", "self-love"),
    "emociones": ("emociones", "emocions", "emotions", "ansiedad",
                  "ansietat", "anxiety", "tristeza", "tristesa",
                  "sadness"),
    "superacion": ("seguir adelante", "seguir endavant", "keep going",
                   "superar", "overcome", "crecer", "créixer", "grow"),
    "silencio_y_ruido": ("silencio", "silenci", "silence", "ruido",
                         "soroll", "noise"),
    "naturaleza": ("mar", "sea", "río", "riu", "river", "bosque",
                   "bosc", "forest", "luna", "moon"),
    "poder": ("poder", "power", "guerra", "war", "rey", "rei",
              "king"),
}
_ETIQUETA_TEMA = {
    "amor": {"ca": "l'amor", "es": "el amor", "en": "love"},
    "muerte_y_perdida": {"ca": "la mort i la pèrdua",
                         "es": "la muerte y la pérdida",
                         "en": "death and loss"},
    "tiempo_y_memoria": {"ca": "el temps i la memòria",
                         "es": "el tiempo y la memoria",
                         "en": "time and memory"},
    "libertad": {"ca": "la llibertat", "es": "la libertad",
                 "en": "freedom"},
    "soledad": {"ca": "la solitud", "es": "la soledad",
                "en": "loneliness"},
    "miedo": {"ca": "la por", "es": "el miedo", "en": "fear"},
    "esperanza": {"ca": "l'esperança", "es": "la esperanza",
                  "en": "hope"},
    "identidad": {"ca": "la identitat", "es": "la identidad",
                  "en": "identity"},
    "familia": {"ca": "la família", "es": "la familia",
                "en": "family"},
    "amistad": {"ca": "l'amistat", "es": "la amistad",
                "en": "friendship"},
    "autoestima": {"ca": "l'autoestima", "es": "la autoestima",
                   "en": "self-esteem"},
    "emociones": {"ca": "les emocions", "es": "las emociones",
                  "en": "emotions"},
    "superacion": {"ca": "seguir endavant", "es": "seguir adelante",
                   "en": "moving forward"},
    "silencio_y_ruido": {"ca": "el silenci i el soroll",
                         "es": "el silencio y el ruido",
                         "en": "silence and noise"},
    "naturaleza": {"ca": "la natura", "es": "la naturaleza",
                   "en": "nature"},
    "poder": {"ca": "el poder", "es": "el poder", "en": "power"},
}

_T = {
    "donde": {"ca": "On som", "es": "Dónde estamos", "en": "Where we are"},
    "pasado": {"ca": "Què ha passat", "es": "Qué ha pasado",
               "en": "What has happened"},
    "hilos": {"ca": "Fils oberts", "es": "Hilos abiertos",
              "en": "Open threads"},
    "continuar": {"ca": "Com continuar (suggeriments)",
                  "es": "Cómo continuar (sugerencias)",
                  "en": "How to continue (suggestions)"},
    "autoria": {"ca": "Qui ha escrit què", "es": "Quién ha escrito qué",
                "en": "Who wrote what"},
    "decisiones": {"ca": "Decisions preses (declarades pels autors)",
                   "es": "Decisiones tomadas (declaradas por los autores)",
                   "en": "Decisions taken (declared by the authors)"},
    "ultimo_cap": {
        "ca": "L'últim capítol escrit és «{titulo}» (capítol {n} de {total}).",
        "es": "El último capítulo escrito es «{titulo}» (capítulo {n} de {total}).",
        "en": "The last written chapter is “{titulo}” (chapter {n} of {total})."},
    "ultimo_cap_autor": {
        "ca": "L'últim capítol escrit és «{titulo}» (capítol {n} de {total}), de {autor}.",
        "es": "El último capítulo escrito es «{titulo}» (capítulo {n} de {total}), de {autor}.",
        "en": "The last written chapter is “{titulo}” (chapter {n} of {total}), by {autor}."},
    "cierre": {
        "ca": "El text s'atura aquí (últimes frases literals):",
        "es": "El texto se detiene aquí (últimas frases literales):",
        "en": "The text stops here (last literal sentences):"},
    "sin_hilos": {
        "ca": "No s'ha detectat cap fil obert amb les regles conservadores; "
              "això no vol dir que no n'hi hagi.",
        "es": "No se ha detectado ningún hilo abierto con las reglas "
              "conservadoras; eso no significa que no los haya.",
        "en": "No open thread was detected with the conservative rules; "
              "that does not mean there are none."},
    "hilo_ausente": {
        "ca": "{nombre} apareix als capítols {caps} i no torna des del "
              "capítol {ultimo} ({ausente} capítols sense aparèixer).",
        "es": "{nombre} aparece en los capítulos {caps} y no vuelve desde "
              "el capítulo {ultimo} ({ausente} capítulos sin aparecer).",
        "en": "{nombre} appears in chapters {caps} and has not returned "
              "since chapter {ultimo} ({ausente} chapters absent)."},
    "hilo_pregunta": {
        "ca": "Pregunta sense resposta detectable a prop del final "
              "(capítol {cap}):",
        "es": "Pregunta sin respuesta detectable cerca del final "
              "(capítulo {cap}):",
        "en": "Question with no detectable answer near the end "
              "(chapter {cap}):"},
    "hilo_misterio": {
        "ca": "El text declara un misteri obert (capítol {cap}):",
        "es": "El texto declara un misterio abierto (capítulo {cap}):",
        "en": "The text declares an open mystery (chapter {cap}):"},
    "hilo_tema": {
        "ca": "Tema recurrent: {tema} (capítols {caps}).",
        "es": "Tema recurrente: {tema} (capítulos {caps}).",
        "en": "Recurring theme: {tema} (chapters {caps})."},
    "hilo_objeto": {
        "ca": "Objecte que torna a sortir: {nombre} (capítols {caps}).",
        "es": "Objeto que vuelve a salir: {nombre} (capítulos {caps}).",
        "en": "Recurring object: {nombre} (chapters {caps})."},
    "sug_ausente": {
        "ca": "Recuperar {nombre} o tancar el seu fil (una menció, una "
              "explicació o una escena) perquè no quedi penjat.",
        "es": "Recuperar a {nombre} o cerrar su hilo (una mención, una "
              "explicación o una escena) para que no quede colgado.",
        "en": "Bring {nombre} back or close their thread (a mention, an "
              "explanation or a scene) so it does not hang."},
    "sug_pregunta": {
        "ca": "Respondre o fer créixer la pregunta oberta del capítol "
              "{cap} en el proper capítol.",
        "es": "Responder o hacer crecer la pregunta abierta del capítulo "
              "{cap} en el próximo capítulo.",
        "en": "Answer or build on the open question from chapter {cap} "
              "in the next chapter."},
    "sug_tema": {
        "ca": "Fer tornar el tema de {tema} amb una variació, o "
              "tancar-lo amb una reflexió final.",
        "es": "Hacer volver el tema de {tema} con una variación, o "
              "cerrarlo con una reflexión final.",
        "en": "Bring the theme of {tema} back with a variation, or "
              "close it with a final reflection."},
    "sug_coherencia": {
        "ca": "Abans d'escriure, repassar la continuïtat amb l'assessor "
              "(asesor_libro) i les decisions declarades: el que ja s'ha "
              "decidit intencional no s'ha de «corregir».",
        "es": "Antes de escribir, repasar la continuidad con el asesor "
              "(asesor_libro) y las decisiones declaradas: lo ya decidido "
              "como intencional no debe «corregirse».",
        "en": "Before writing, check continuity with the advisor "
              "(asesor_libro) and the declared decisions: what was "
              "decided as intentional must not be “fixed”."},
    "sug_genero": {
        "ca": "És {genero}: continuar en la mateixa forma, sense forçar "
              "personatges ni escenes de novel·la.",
        "es": "Es {genero}: seguir en la misma forma, sin forzar "
              "personajes ni escenas de novela.",
        "en": "It is {genero}: keep the same form, without forcing "
              "novel characters or scenes."},
    "resumen_nota": {
        "ca": "Resum extractiu: frases literals del capítol, sense reescriure.",
        "es": "Resumen extractivo: frases literales del capítulo, sin reescribir.",
        "en": "Extractive summary: literal sentences from the chapter, "
              "not rewritten."},
    "sin_autoria": {
        "ca": "No hi ha marques d'autoria als capítols ni metadades; "
              "no s'atribueix res a ningú.",
        "es": "No hay marcas de autoría en los capítulos ni metadatos; "
              "no se atribuye nada a nadie.",
        "en": "There are no authorship marks in the chapters or "
              "metadata; nothing is attributed to anyone."},
    "declarada": {
        "ca": "declarada pels autors, no verificada pel sistema",
        "es": "declarada por los autores, no verificada por el sistema",
        "en": "declared by the authors, not verified by the system"},
    "sugerencia": {"ca": "suggeriment", "es": "sugerencia",
                   "en": "suggestion"},
    "inferida": {"ca": "inferida", "es": "inferida", "en": "inferred"},
    "dudosa": {"ca": "dubtosa", "es": "dudosa", "en": "uncertain"},
    "capitulo": {"ca": "capítol", "es": "capítulo", "en": "chapter"},
    "sin_titulo": {"ca": "sense títol", "es": "sin título",
                   "en": "untitled"},
}


def _t(idioma, clave, **kw):
    texto = _T[clave][idioma]
    return texto.format(**kw) if kw else texto


def _plegar(texto):
    """Minúscules sense accents **conservant la longitud**: les
    posicions del text plegat han de ser les del text original o
    l'evidència deixaria de ser exacta."""
    salida = []
    for c in str(texto or ""):
        base = [d for d in unicodedata.normalize("NFKD", c)
                if not unicodedata.combining(d)]
        salida.append((base[0] if base else " ").lower())
    return "".join(salida)


def _normalizar_capitulos(capitulos, texto, idioma):
    caps = []
    if capitulos:
        for i, cap in enumerate(capitulos):
            if isinstance(cap, dict):
                caps.append({
                    "indice": i,
                    "id": cap.get("id") or "cap%d" % (i + 1),
                    "titulo": (cap.get("titulo") or "").strip() or None,
                    "texto": str(cap.get("texto") or ""),
                    "autor": (str(cap["autor"]).strip()
                              if cap.get("autor") else None),
                })
            else:
                caps.append({"indice": i, "id": "cap%d" % (i + 1),
                             "titulo": None, "texto": str(cap or ""),
                             "autor": None})
        return [c for c in caps if c["texto"].strip()]
    texto = str(texto or "")
    if not texto.strip():
        return []
    # Divisió per encapçalaments; sense encapçalaments, una secció.
    lineas, pos, cortes = [], 0, []
    for trozo in texto.split("\n"):
        if _RE_ENCABEZADO.match(trozo):
            cortes.append((pos, trozo.strip()))
        lineas.append(trozo)
        pos += len(trozo) + 1
    if len(cortes) < 2:
        return [{"indice": 0, "id": "cap1", "titulo": None,
                 "texto": texto, "autor": None}]
    for i, (inicio, titulo) in enumerate(cortes):
        fin = cortes[i + 1][0] if i + 1 < len(cortes) else len(texto)
        caps.append({"indice": i, "id": "cap%d" % (i + 1),
                     "titulo": titulo, "texto": texto[inicio:fin],
                     "autor": None})
    # Seccions que són només encapçalament («ACTO PRIMERO» seguit
    # d'«ESCENA 1») es fusionen amb la següent: cap secció buida.
    fusionadas = []
    for cap in caps:
        if fusionadas and len(
                _PALABRA.findall(fusionadas[-1]["texto"])) < 8:
            fusionadas[-1]["texto"] += cap["texto"]
        else:
            fusionadas.append(cap)
    caps = fusionadas
    for i, cap in enumerate(caps):
        cap["indice"] = i
    # Pròleg/preliminar abans del primer encapçalament: es conserva
    # només si té cos; no es llença text de l'autor.
    if cortes[0][0] > 0 and len(texto[:cortes[0][0]].split()) >= 30:
        caps.insert(0, {"indice": 0, "id": "preliminar",
                        "titulo": None,
                        "texto": texto[:cortes[0][0]], "autor": None})
        for i, cap in enumerate(caps):
            cap["indice"] = i
    return caps


def _frases(texto):
    salida = []
    for m in _FRASE.finditer(texto):
        frase = m.group(0).strip()
        if len(_PALABRA.findall(frase)) >= 3:
            ini = texto.find(frase, m.start())
            salida.append((ini, ini + len(frase), frase))
    return salida


def _prueba(cap, inicio, fin):
    return {"capitulo_indice": cap["indice"],
            "capitulo": cap["titulo"] or cap["id"],
            "inicio": inicio, "fin": fin,
            "fragmento": cap["texto"][inicio:fin]}


def _resumen_capitulo(cap, nombres):
    frases = [(i, f, s) for i, f, s in _frases(cap["texto"])
              if 35 <= len(s) <= 340]
    if not frases:
        frases = _frases(cap["texto"])[:3]
    if not frases:
        return "", []
    puntuadas = []
    for pos, (ini, fin, frase) in enumerate(frases):
        puntos = sum(2 for n in nombres if n in frase)
        puntos += 2 if pos == 0 else 1 if pos < 3 else 0
        puntos += 1 if pos == len(frases) - 1 else 0
        puntuadas.append((puntos, pos, ini, fin, frase))
    elegidas = sorted(sorted(puntuadas, reverse=True)[:3],
                      key=lambda x: x[1])
    resumen = " ".join(f for _, _, _, _, f in elegidas)
    pruebas = [_prueba(cap, ini, fin) for _, _, ini, fin, _ in elegidas]
    return resumen[:1500], pruebas


def _nombres_recurrentes(caps):
    """Noms propis recurrents amb aparició que no és principi de frase.
    Només per a gèneres narratius i només si no hi ha univers."""
    conteo, caps_de, pruebas = {}, {}, {}
    for cap in caps:
        for m in re.finditer(r"[A-ZÀ-Þ][a-zà-ÿ]{2,}", cap["texto"]):
            nombre = m.group(0)
            antes = cap["texto"][:m.start()].rstrip()
            if not antes or antes[-1] in ".!?…\n—«\"“":
                continue  # principi de frase/línia: no prova nom propi
            conteo[nombre] = conteo.get(nombre, 0) + 1
            caps_de.setdefault(nombre, set()).add(cap["indice"])
            pruebas.setdefault(nombre, (cap, m.start(), m.end()))
    salida = []
    for nombre, n in sorted(conteo.items(), key=lambda x: -x[1]):
        if n >= 3:
            cap, ini, fin = pruebas[nombre]
            # Evidència: la frase sencera que conté el nom.
            frase = next(((i, f) for i, f, s in _frases(cap["texto"])
                          if i <= ini < f), (ini, fin))
            salida.append({
                "nombre": nombre, "apariciones": n,
                "capitulos_presente": sorted(caps_de[nombre]),
                "pruebas": [_prueba(cap, frase[0], frase[1])],
                "origen": "nombres_recurrentes",
            })
    return salida


def _entidades_universo(universo, caps):
    """Personatges/objectes de libro_completo, amb índexs de capítol
    traduïts a posició dins de ``caps`` quan es pot (els índexs de
    l'univers són de secció; si coincideixen amb la llista rebuda,
    s'usen tal qual i es diu a ``origen``)."""
    personajes, objetos = [], []
    if not isinstance(universo, dict):
        return personajes, objetos
    for tipo, destino in (("personajes", personajes),
                          ("objetos", objetos)):
        for ent in universo.get(tipo) or []:
            datos = ent.get("datos") or {}
            nombre = datos.get("nombre")
            if not nombre:
                continue
            presente = datos.get("capitulos_presente") \
                or ent.get("capitulos") or []
            presente = sorted({int(c) for c in presente
                               if isinstance(c, (int, float))
                               and 0 <= int(c) < len(caps)})
            if not presente:
                # Sense presència fiable no s'afirma cap fil.
                continue
            pruebas = []
            for p in (ent.get("pruebas") or [])[:2]:
                idx = p.get("capitulo")
                if isinstance(idx, int) and 0 <= idx < len(caps) \
                        and isinstance(p.get("inicio"), int) \
                        and isinstance(p.get("fin"), int) \
                        and caps[idx]["texto"][p["inicio"]:p["fin"]] \
                        == p.get("fragmento"):
                    pruebas.append(_prueba(caps[idx], p["inicio"],
                                           p["fin"]))
            destino.append({
                "nombre": nombre,
                "apariciones": datos.get("apariciones"),
                "capitulos_presente": presente,
                "pruebas": pruebas,
                "origen": "universo_libro_completo",
            })
    return personajes, objetos


def _autoria(caps):
    """Qui ha escrit què: metadades ``autor`` o marques explícites."""
    por_autor = {}
    for cap in caps:
        autor, fuente, pruebas = cap.get("autor"), None, []
        if autor:
            fuente = "metadato_capitulo"
        else:
            for patron in _RE_AUTOR:
                m = patron.search(cap["texto"])
                if m:
                    autor = m.group(1).strip(" .")
                    fuente = "marca_explicita_en_texto"
                    pruebas = [_prueba(cap, m.start(), m.end())]
                    break
        if autor:
            entrada = por_autor.setdefault(autor, {
                "autor": autor, "capitulos": [], "fuentes": set(),
                "pruebas": []})
            entrada["capitulos"].append(cap["indice"])
            entrada["fuentes"].add(fuente)
            entrada["pruebas"].extend(pruebas[:1])
    salida = []
    for entrada in por_autor.values():
        entrada["fuentes"] = sorted(entrada["fuentes"])
        salida.append(entrada)
    return sorted(salida, key=lambda e: e["capitulos"][0])


def _temas_por_capitulo(caps):
    temas = {}
    for cap in caps:
        bajo = _plegar(cap["texto"])
        for tema, raices in _TEMAS.items():
            for raiz in raices:
                # Arrels curtes com a paraula sencera: «sol» no compta
                # dins «soltar» ni «mar» dins «Marta».
                fin = r"(?![a-z])" if len(raiz) <= 4 else ""
                m = re.search(r"(?<![a-z])%s%s"
                              % (re.escape(_plegar(raiz)), fin), bajo)
                if m:
                    entrada = temas.setdefault(tema, {
                        "capitulos": set(), "prueba": None})
                    entrada["capitulos"].add(cap["indice"])
                    if entrada["prueba"] is None:
                        frase = next(
                            ((i, f) for i, f, s in _frases(cap["texto"])
                             if i <= m.start() < f),
                            (m.start(), m.end()))
                        entrada["prueba"] = _prueba(cap, frase[0],
                                                    frase[1])
                    break
    return temas


def generar_gancho(capitulos=None, texto=None, universo=None,
                   idioma=None, genero=None, decisiones=None):
    """Genera el ganxo per a coautors.

    Retorna dict JSON amb ``donde_estamos``, ``que_ha_pasado`` (resum
    extractiu per capítol), ``hilos_abiertos``, ``como_continuar``
    (suggeriments marcats), ``autoria``, ``decisiones`` i
    ``texto_gancho`` (Markdown llest per compartir amb els coautors).
    Sense text: ``{"error": "sin_texto", ...}``, no un ganxo inventat.
    """
    idioma = idioma if idioma in IDIOMAS else None
    texto_completo = texto or "\n\n".join(
        (c.get("texto") or "") if isinstance(c, dict) else str(c or "")
        for c in (capitulos or []))
    if not texto_completo.strip():
        return {"motor": MOTOR, "error": "sin_texto",
                "donde_estamos": None, "que_ha_pasado": [],
                "hilos_abiertos": [], "como_continuar": [],
                "autoria": [], "decisiones": [], "texto_gancho": ""}

    # Gènere: resultat passat, clau passada o detecció pròpia.
    resultado_genero = None
    if isinstance(genero, dict):
        resultado_genero = genero
        genero_clave = genero.get("genero_principal") or "otro"
        idioma = idioma or genero.get("idioma")
    elif isinstance(genero, str) and genero:
        genero_clave = genero
    elif _genero is not None:
        resultado_genero = _genero.detectar_genero(texto_completo, idioma)
        genero_clave = resultado_genero["genero_principal"]
        idioma = idioma or resultado_genero["idioma"]
    else:  # pragma: no cover
        genero_clave = "otro"
    idioma = idioma if idioma in IDIOMAS else "es"
    narrativo = genero_clave in _GENEROS_NARRATIVOS or (
        resultado_genero and resultado_genero.get("es_mixto")
        and resultado_genero.get("segunda_opcion")
        in _GENEROS_NARRATIVOS)

    caps = _normalizar_capitulos(capitulos, texto, idioma)
    if not caps:
        return {"motor": MOTOR, "error": "sin_texto",
                "donde_estamos": None, "que_ha_pasado": [],
                "hilos_abiertos": [], "como_continuar": [],
                "autoria": [], "decisiones": [], "texto_gancho": ""}
    ultimo = caps[-1]
    autoria = _autoria(caps)
    autor_ultimo = next(
        (a["autor"] for a in autoria
         if ultimo["indice"] in a["capitulos"]), None)

    personajes, objetos = _entidades_universo(universo, caps)
    if narrativo and not personajes:
        personajes = _nombres_recurrentes(caps)
    if not narrativo:
        # Poesia/autoajuda/assaig: cap personatge forçat, encara que
        # un univers de novel·la s'hagi calculat per error.
        personajes, objetos = [], []
    nombres = [p["nombre"] for p in personajes]

    # ── On som ──────────────────────────────────────────────────────
    frases_ultimo = _frases(ultimo["texto"])
    cierre = frases_ultimo[-2:] if frases_ultimo else []
    titulo_ultimo = ultimo["titulo"] or "%s %d" % (
        _t(idioma, "capitulo"), ultimo["indice"] + 1)
    if autor_ultimo:
        estado = _t(idioma, "ultimo_cap_autor", titulo=titulo_ultimo,
                    n=ultimo["indice"] + 1, total=len(caps),
                    autor=autor_ultimo)
    else:
        estado = _t(idioma, "ultimo_cap", titulo=titulo_ultimo,
                    n=ultimo["indice"] + 1, total=len(caps))
    donde = {
        "ultimo_capitulo": {
            "indice": ultimo["indice"], "id": ultimo["id"],
            "titulo": ultimo["titulo"], "autor": autor_ultimo,
            "palabras": len(_PALABRA.findall(ultimo["texto"])),
        },
        "total_capitulos": len(caps),
        "estado": estado,
        "cierre_literal": " ".join(f for _, _, f in cierre),
        "pruebas_cierre": [_prueba(ultimo, i, f) for i, f, _ in cierre],
        "personajes_en_ultimo_capitulo": [
            p["nombre"] for p in personajes
            if ultimo["indice"] in p["capitulos_presente"]],
    }

    # ── Què ha passat (extractiu per capítol) ───────────────────────
    # Si l'univers ja porta documentació extractiva vàlida, es reutilitza.
    doc_universo = {}
    if isinstance(universo, dict):
        for doc in universo.get("documentacion") or []:
            datos = doc.get("datos") or {}
            if isinstance(datos.get("capitulo"), int) \
                    and datos.get("resumen"):
                doc_universo[datos["capitulo"]] = datos["resumen"]
    que_ha_pasado = []
    for cap in caps:
        resumen, pruebas = _resumen_capitulo(cap, nombres)
        que_ha_pasado.append({
            "capitulo_indice": cap["indice"], "id": cap["id"],
            "titulo": cap["titulo"],
            "autor": next((a["autor"] for a in autoria
                           if cap["indice"] in a["capitulos"]), None),
            "resumen_extractivo": resumen,
            "certeza": "inferida",
            "nota": _t(idioma, "resumen_nota"),
            "personajes_presentes": [
                p["nombre"] for p in personajes
                if cap["indice"] in p["capitulos_presente"]],
            "pruebas": pruebas,
        })

    # ── Fils oberts ─────────────────────────────────────────────────
    hilos = []
    total = len(caps)
    for p in personajes:
        presente = p["capitulos_presente"]
        if not presente or presente[-1] == ultimo["indice"]:
            continue
        ausente = ultimo["indice"] - presente[-1]
        # Conservador: presentat de debò (≥2 capítols o ≥3 aparicions)
        # i absent almenys 2 capítols o un terç del llibre.
        presentado = len(presente) >= 2 or (p.get("apariciones") or 0) >= 3
        if presentado and total >= 3 and \
                (ausente >= 2 or ausente >= max(1, total // 3)):
            hilos.append({
                "tipo": "personaje_ausente", "nombre": p["nombre"],
                "descripcion": _t(
                    idioma, "hilo_ausente", nombre=p["nombre"],
                    caps=", ".join(str(c + 1) for c in presente),
                    ultimo=presente[-1] + 1, ausente=ausente),
                "certeza": "inferida", "origen": p["origen"],
                "capitulos_presente": presente,
                "capitulos_ausente": ausente,
                "pruebas": p["pruebas"],
            })
    for o in objetos:
        presente = o["capitulos_presente"]
        if len(presente) >= 2 and presente[-1] != ultimo["indice"]:
            hilos.append({
                "tipo": "objeto_recurrente", "nombre": o["nombre"],
                "descripcion": _t(
                    idioma, "hilo_objeto", nombre=o["nombre"],
                    caps=", ".join(str(c + 1) for c in presente)),
                "certeza": "dudosa", "origen": o["origen"],
                "capitulos_presente": presente,
                "pruebas": o["pruebas"],
            })
    # Preguntes prop del final i misteris declarats.
    for cap in caps:
        es_final = cap["indice"] >= max(0, total - 2) or total <= 2
        for ini, fin, frase in _frases(cap["texto"]):
            bajo = _plegar(frase)
            if any(m in bajo for m in _MISTERIO):
                hilos.append({
                    "tipo": "misterio_declarado",
                    "descripcion": _t(idioma, "hilo_misterio",
                                      cap=cap["indice"] + 1),
                    "certeza": "inferida",
                    "capitulo_indice": cap["indice"],
                    "pruebas": [_prueba(cap, ini, fin)],
                })
            elif es_final and "?" in frase and len(frase) >= 15:
                hilos.append({
                    "tipo": "pregunta_sin_respuesta",
                    "descripcion": _t(idioma, "hilo_pregunta",
                                      cap=cap["indice"] + 1),
                    "certeza": "dudosa",
                    "capitulo_indice": cap["indice"],
                    "pruebas": [_prueba(cap, ini, fin)],
                })
    # Temes recurrents (en tots els gèneres; en no narratius és el fil
    # principal). Només si tornen en ≥2 capítols/seccions o, amb una
    # sola secció, si el tema hi és present de forma clara.
    temas = _temas_por_capitulo(caps)
    for tema, datos in sorted(temas.items(),
                              key=lambda x: -len(x[1]["capitulos"])):
        if len(datos["capitulos"]) >= 2 or (total == 1 and not narrativo):
            hilos.append({
                "tipo": "tema_recurrente", "tema": tema,
                "descripcion": _t(
                    idioma, "hilo_tema",
                    tema=_ETIQUETA_TEMA[tema][idioma],
                    caps=", ".join(str(c + 1)
                                   for c in sorted(datos["capitulos"]))),
                "certeza": "inferida",
                "capitulos_presente": sorted(datos["capitulos"]),
                "pruebas": [datos["prueba"]] if datos["prueba"] else [],
            })
        if sum(1 for h in hilos if h["tipo"] == "tema_recurrente") >= 5:
            break

    # ── Com continuar: suggeriments, mai fets ───────────────────────
    continuar = []
    for hilo in hilos:
        if hilo["tipo"] == "personaje_ausente":
            texto_sug = _t(idioma, "sug_ausente", nombre=hilo["nombre"])
        elif hilo["tipo"] in ("pregunta_sin_respuesta",
                              "misterio_declarado"):
            texto_sug = _t(idioma, "sug_pregunta",
                           cap=hilo["capitulo_indice"] + 1)
        elif hilo["tipo"] == "tema_recurrente":
            texto_sug = _t(idioma, "sug_tema",
                           tema=_ETIQUETA_TEMA[hilo["tema"]][idioma])
        else:
            continue
        continuar.append({
            "tipo": "sugerencia", "certeza": "sugerencia",
            "sugerencia": texto_sug,
            "base": hilo["descripcion"],
            "pruebas": hilo["pruebas"][:1],
        })
    if not narrativo and _genero is not None:
        continuar.append({
            "tipo": "sugerencia", "certeza": "sugerencia",
            "sugerencia": _t(
                idioma, "sug_genero",
                genero=_genero.etiqueta_genero(genero_clave, idioma)),
            "base": None, "pruebas": [],
        })
    continuar.append({
        "tipo": "sugerencia", "certeza": "sugerencia",
        "sugerencia": _t(idioma, "sug_coherencia"),
        "base": None, "pruebas": [],
    })

    # ── Decisions declarades ────────────────────────────────────────
    decisiones_salida = []
    for decision in decisiones or []:
        if isinstance(decision, dict):
            texto_dec = str(decision.get("texto")
                            or decision.get("decision") or "").strip()
            autor_dec = decision.get("autor")
        else:
            texto_dec, autor_dec = str(decision).strip(), None
        if texto_dec:
            decisiones_salida.append({
                "texto": texto_dec, "autor": autor_dec,
                "certeza": "declarada",
                "nota": _t(idioma, "declarada"),
            })

    gancho = {
        "motor": MOTOR,
        "idioma": idioma,
        "genero": {
            "genero_principal": genero_clave,
            "etiqueta": _genero.etiqueta_genero(genero_clave, idioma)
            if _genero else genero_clave,
            "es_mixto": bool(resultado_genero
                             and resultado_genero.get("es_mixto")),
            "segunda_opcion": resultado_genero.get("segunda_opcion")
            if resultado_genero else None,
            "narrativo": bool(narrativo),
        },
        "donde_estamos": donde,
        "que_ha_pasado": que_ha_pasado,
        "hilos_abiertos": hilos,
        "como_continuar": continuar,
        "autoria": autoria,
        "autoria_nota": None if autoria else _t(idioma, "sin_autoria"),
        "decisiones": decisiones_salida,
    }
    gancho["texto_gancho"] = _texto_gancho(gancho, idioma)
    return gancho


def _texto_gancho(gancho, idioma):
    lineas = ["## %s" % _t(idioma, "donde"), "",
              gancho["donde_estamos"]["estado"]]
    if gancho["donde_estamos"]["cierre_literal"]:
        lineas += ["", _t(idioma, "cierre"),
                   "> %s" % gancho["donde_estamos"]["cierre_literal"]]
    lineas += ["", "## %s" % _t(idioma, "pasado"), ""]
    for cap in gancho["que_ha_pasado"]:
        titulo = cap["titulo"] or "%s %d" % (
            _t(idioma, "capitulo"), cap["capitulo_indice"] + 1)
        autor = " (%s)" % cap["autor"] if cap["autor"] else ""
        lineas.append("- **%s**%s: %s" % (titulo, autor,
                                          cap["resumen_extractivo"]))
    lineas += ["", "## %s" % _t(idioma, "hilos"), ""]
    if gancho["hilos_abiertos"]:
        for hilo in gancho["hilos_abiertos"]:
            cita = ""
            if hilo["pruebas"]:
                cita = " «%s»" % hilo["pruebas"][0]["fragmento"].strip()
            lineas.append("- (%s) %s%s" % (
                _t(idioma, hilo["certeza"]), hilo["descripcion"], cita))
    else:
        lineas.append("- %s" % _t(idioma, "sin_hilos"))
    lineas += ["", "## %s" % _t(idioma, "continuar"), ""]
    for sug in gancho["como_continuar"]:
        lineas.append("- (%s) %s" % (_t(idioma, "sugerencia"),
                                     sug["sugerencia"]))
    if gancho["autoria"]:
        lineas += ["", "## %s" % _t(idioma, "autoria"), ""]
        for autor in gancho["autoria"]:
            lineas.append("- %s: %s %s" % (
                autor["autor"], _t(idioma, "capitulo"),
                ", ".join(str(c + 1) for c in autor["capitulos"])))
    if gancho["decisiones"]:
        lineas += ["", "## %s" % _t(idioma, "decisiones"), ""]
        for decision in gancho["decisiones"]:
            autor = " (%s)" % decision["autor"] if decision["autor"] \
                else ""
            lineas.append("- %s%s" % (decision["texto"], autor))
    return "\n".join(lineas) + "\n"


def validar_pruebas_gancho(gancho, capitulos):
    """Porta de veritat: (vàlides, rebutjades) sobre totes les proves
    del ganxo contra els capítols originals."""
    caps = _normalizar_capitulos(capitulos, None, "es") \
        if capitulos else []
    validas = rechazadas = 0

    def recorrer(nodo):
        nonlocal validas, rechazadas
        if isinstance(nodo, dict):
            if {"capitulo_indice", "inicio", "fin", "fragmento"} \
                    <= set(nodo):
                idx = nodo["capitulo_indice"]
                ok = isinstance(idx, int) and 0 <= idx < len(caps) \
                    and caps[idx]["texto"][nodo["inicio"]:nodo["fin"]] \
                    == nodo["fragmento"]
                if ok:
                    validas += 1
                else:
                    rechazadas += 1
            for valor in nodo.values():
                recorrer(valor)
        elif isinstance(nodo, list):
            for valor in nodo:
                recorrer(valor)

    recorrer(gancho)
    return validas, rechazadas
