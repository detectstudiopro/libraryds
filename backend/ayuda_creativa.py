#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Ayuda creativa (Fase 5, diseño 2026-12-22 §5.4). API pura, sin red.

LibraryDS no escribe la novela por el autor: ayuda cuando se atasca en un
fragmento (escena/capítulo, párrafo alternativo, punto de vista, persona,
tiempo, apertura/cierre más fuertes).

Honestidad del módulo, por diseño:

- En modo privado total NO sale nada fuera y NO se finge calidad literaria.
  Solo hay transformaciones locales deterministas cuando son honestas:
  cambio de persona y de tiempo verbal con tablas limitadas de pronombres
  y verbos frecuentes (ca/es/en), marcadas como «borrador mecánico» con la
  lista de sustituciones y el aviso de lo que no se ha convertido. El
  diálogo entre comillas no se toca (la voz de un personaje no cambia
  porque cambie el narrador).
- Reescribir una escena, un párrafo alternativo o un cambio real de punto
  de vista no se pueden hacer con reglas sin inventar: el módulo devuelve
  «necesita_motor» con un diagnóstico local útil (frases largas,
  repeticiones) en vez de una falsa reescritura.
- Con IA externa: solo se PREPARA el envío (proveedor, coste estimado,
  techo y confirmación explícita; bloqueado en modo privado). Este módulo
  nunca envía nada: no importa red ni conoce claves. La respuesta externa
  se valida contra un esquema, se comprueba que conserva nombres y cifras
  del original y se presenta con diff antes/después.
- Nada se inserta sin aprobación: aceptar/editar devuelve un registro del
  fragmento aceptado y el texto listo para que lo aplique el coordinador;
  este módulo no modifica ningún manuscrito.
- Nunca la novela entera: límite duro de tamaño con error claro.
"""
import hashlib
import json
import re

try:
    import diferencias
except ImportError:  # importado como backend.ayuda_creativa
    from . import diferencias

LIMITE_PALABRAS = 4000
LIMITE_CARACTERES = 30000

TIPOS = ("reescribir_escena", "parrafo_alternativo", "punto_de_vista",
         "persona", "tiempo", "apertura", "cierre")

_IDIOMAS = ("ca", "es", "en")

_MSG = {
    "ca": {
        "limite": ("Fragment massa llarg (%d paraules; màxim %d). L'ajuda "
                   "creativa treballa per escena o capítol, mai la novel·la "
                   "sencera: retalla el fragment i torna-ho a provar."),
        "vacio": "El fragment és buit.",
        "tipo": "Tipus d'ajuda desconegut: %s",
        "privat": ("Mode privat total: no s'envia res a cap motor extern. "
                   "Desactiva el mode privat i confirma proveïdor, cost i "
                   "sostre si vols fer servir IA externa."),
        "sense_confirmar": ("Cal confirmar explícitament proveïdor, cost "
                            "estimat i sostre abans de preparar l'enviament."),
        "sostre": ("El cost estimat (%s) supera el sostre confirmat (%s): "
                   "enviament no preparat."),
        "necesita_motor": ("Això no es pot fer honestament amb regles "
                           "locals sense inventar literatura: cal un motor "
                           "d'IA (extern, amb confirmació) o fer-ho a mà. "
                           "Et deixo el diagnòstic local del fragment."),
        "mecanic": ("Esborrany mecànic local: substitucions de taula "
                    "limitada, no una reescriptura literària. Revisa verbs "
                    "i concordances abans d'acceptar."),
        "dialeg_intacte": "El diàleg entre cometes no s'ha tocat.",
        "sense_canvis": ("Cap substitució aplicable amb les taules locals: "
                         "no et torno el mateix text disfressat de proposta."),
    },
    "es": {
        "limite": ("Fragmento demasiado largo (%d palabras; máximo %d). La "
                   "ayuda creativa trabaja por escena o capítulo, nunca la "
                   "novela entera: recorta el fragmento y reinténtalo."),
        "vacio": "El fragmento está vacío.",
        "tipo": "Tipo de ayuda desconocido: %s",
        "privat": ("Modo privado total: no se envía nada a ningún motor "
                   "externo. Desactiva el modo privado y confirma "
                   "proveedor, coste y techo si quieres IA externa."),
        "sense_confirmar": ("Hay que confirmar explícitamente proveedor, "
                            "coste estimado y techo antes de preparar el envío."),
        "sostre": ("El coste estimado (%s) supera el techo confirmado (%s): "
                   "envío no preparado."),
        "necesita_motor": ("Esto no se puede hacer honestamente con reglas "
                           "locales sin inventar literatura: hace falta un "
                           "motor de IA (externo, con confirmación) o hacerlo "
                           "a mano. Te dejo el diagnóstico local del fragmento."),
        "mecanic": ("Borrador mecánico local: sustituciones de tabla "
                    "limitada, no una reescritura literaria. Revisa verbos y "
                    "concordancias antes de aceptar."),
        "dialeg_intacte": "El diálogo entre comillas no se ha tocado.",
        "sense_canvis": ("Ninguna sustitución aplicable con las tablas "
                         "locales: no te devuelvo el mismo texto disfrazado "
                         "de propuesta."),
    },
    "en": {
        "limite": ("Fragment too long (%d words; maximum %d). Creative help "
                   "works per scene or chapter, never the whole novel: trim "
                   "the fragment and try again."),
        "vacio": "The fragment is empty.",
        "tipo": "Unknown help type: %s",
        "privat": ("Full private mode: nothing is sent to any external "
                   "engine. Turn private mode off and confirm provider, "
                   "cost and ceiling to use external AI."),
        "sense_confirmar": ("Provider, estimated cost and ceiling must be "
                            "explicitly confirmed before preparing the send."),
        "sostre": ("Estimated cost (%s) exceeds the confirmed ceiling (%s): "
                   "send not prepared."),
        "necesita_motor": ("This cannot be done honestly with local rules "
                           "without inventing literature: it needs an AI "
                           "engine (external, with confirmation) or a human "
                           "hand. Here is the local diagnosis of the fragment."),
        "mecanic": ("Local mechanical draft: limited table substitutions, "
                    "not a literary rewrite. Check verbs and agreement "
                    "before accepting."),
        "dialeg_intacte": "Quoted dialogue was left untouched.",
        "sense_canvis": ("No substitution applies with the local tables: I "
                         "will not hand back the same text dressed as a "
                         "proposal."),
    },
}


def _msg(idioma, clave):
    return _MSG.get(idioma, _MSG["ca"])[clave]


def _palabras(texto):
    return re.findall(r"[\wÀ-ÿ']+", texto or "", flags=re.UNICODE)


def hechos_del_fragmento(texto):
    """Nombres propios y cifras que cualquier propuesta debe conservar.

    Nombre propio = palabra con mayúscula inicial que no abre frase (o que
    se repite con mayúscula). Es una heurística declarada, no una verdad:
    sirve para avisar si una respuesta externa pierde nombres, no para
    bloquear al autor.
    """
    texto = texto or ""
    nombres = []
    for m in re.finditer(r"[A-ZÀ-Þ][\wÀ-ÿ'-]*", texto):
        antes = texto[:m.start()].rstrip()
        if antes and antes[-1] not in ".!?…\n»\"”":
            if m.group(0) not in nombres:
                nombres.append(m.group(0))
    cifras = sorted(set(re.findall(r"\d+(?:[.,]\d+)?", texto)))
    return {"nombres": nombres, "cifras": cifras}


def crear_solicitud(texto, tipo, idioma="ca", opciones=None,
                    modo_privado=True):
    """Valida y registra una petición. No genera ni envía nada."""
    idioma = idioma if idioma in _IDIOMAS else "ca"
    texto = str(texto or "")
    if tipo not in TIPOS:
        return {"estado": "error", "error": _msg(idioma, "tipo") % tipo}
    if not texto.strip():
        return {"estado": "error", "error": _msg(idioma, "vacio")}
    n = len(_palabras(texto))
    if n > LIMITE_PALABRAS or len(texto) > LIMITE_CARACTERES:
        return {"estado": "error",
                "error": _msg(idioma, "limite") % (n, LIMITE_PALABRAS),
                "palabras": n, "limite_palabras": LIMITE_PALABRAS}
    huella = hashlib.sha256(
        (tipo + "\0" + idioma + "\0" + texto).encode("utf-8")).hexdigest()[:16]
    return {
        "estado": "solicitud_creada",
        "id": "ac-" + huella,
        "tipo": tipo,
        "idioma": idioma,
        "texto": texto,
        "palabras": n,
        "opciones": dict(opciones or {}),
        "modo_privado": bool(modo_privado),
        "hechos": hechos_del_fragmento(texto),
        "insertado": False,
    }


# ── Diagnóstico local (útil sin inventar literatura) ────────────────────────

def diagnostico_local(texto):
    frases = [f.strip() for f in re.split(r"(?<=[.!?…])\s+", texto or "")
              if f.strip()]
    largas = [{"frase": f[:160], "palabras": len(_palabras(f))}
              for f in frases if len(_palabras(f)) > 35]
    conteo = {}
    for p in _palabras((texto or "").lower()):
        if len(p) > 4:
            conteo[p] = conteo.get(p, 0) + 1
    repetidas = sorted(({"palabra": p, "veces": c}
                        for p, c in conteo.items() if c >= 4),
                       key=lambda x: -x["veces"])[:10]
    primera = frases[0] if frases else ""
    ultima = frases[-1] if frases else ""
    return {
        "frases": len(frases),
        "palabras": len(_palabras(texto)),
        "frases_largas": largas,
        "palabras_repetidas": repetidas,
        "apertura": {"primera_frase": primera[:200],
                     "palabras": len(_palabras(primera)),
                     "es_dialogo": primera[:1] in "—«\"“",
                     "es_pregunta": primera.rstrip().endswith("?")},
        "cierre": {"ultima_frase": ultima[:200],
                   "palabras": len(_palabras(ultima)),
                   "es_dialogo": ultima[:1] in "—«\"“",
                   "es_pregunta": ultima.rstrip().endswith("?")},
    }


# ── Transformaciones mecánicas limitadas ────────────────────────────────────
# Tablas pequeñas y declaradas: pronombres + verbos frecuentes. Lo que no
# está en la tabla NO se convierte y se avisa; nunca se adivina morfología.

_PERSONA = {
    # (idioma, destino): {forma origen: forma destino}
    ("ca", "ell"): {
        "jo": "ell", "em": "el", "meu": "seu", "meva": "seva",
        "meus": "seus", "meves": "seves", "mi": "ell",
        "sóc": "és", "estic": "està", "tinc": "té", "vaig": "va",
        "dic": "diu", "miro": "mira", "camino": "camina", "penso": "pensa",
        "sé": "sap", "vull": "vol", "puc": "pot", "faig": "fa",
        "veig": "veu", "sento": "sent", "escolto": "escolta",
        "arribo": "arriba", "entro": "entra", "surto": "surt",
        "torno": "torna", "obro": "obre", "tanco": "tanca",
        "agafo": "agafa", "deixo": "deixa", "espero": "espera",
        "busco": "busca", "trobo": "troba", "recordo": "recorda",
        "decideixo": "decideix", "somric": "somriu", "respiro": "respira",
    },
    ("ca", "ella"): {},   # se rellena abajo desde "ell"
    ("ca", "jo"): {
        "ell": "jo", "ella": "jo", "seu": "meu", "seva": "meva",
        "seus": "meus", "seves": "meves",
        "és": "sóc", "està": "estic", "té": "tinc", "va": "vaig",
        "diu": "dic", "mira": "miro", "camina": "camino", "pensa": "penso",
        "sap": "sé", "vol": "vull", "pot": "puc", "fa": "faig",
        "veu": "veig", "sent": "sento", "escolta": "escolto",
        "arriba": "arribo", "entra": "entro", "surt": "surto",
        "torna": "torno", "obre": "obro", "tanca": "tanco",
        "agafa": "agafo", "deixa": "deixo", "espera": "espero",
        "busca": "busco", "troba": "trobo", "recorda": "recordo",
        "decideix": "decideixo", "somriu": "somric", "respira": "respiro",
    },
    ("es", "él"): {
        "yo": "él", "me": "lo", "mi": "su", "mis": "sus",
        "conmigo": "con él",
        "soy": "es", "estoy": "está", "tengo": "tiene", "voy": "va",
        "digo": "dice", "miro": "mira", "camino": "camina",
        "pienso": "piensa", "sé": "sabe", "quiero": "quiere",
        "puedo": "puede", "hago": "hace", "veo": "ve", "siento": "siente",
        "escucho": "escucha", "llego": "llega", "entro": "entra",
        "salgo": "sale", "vuelvo": "vuelve", "abro": "abre",
        "cierro": "cierra", "cojo": "coge", "dejo": "deja",
        "espero": "espera", "busco": "busca", "encuentro": "encuentra",
        "recuerdo": "recuerda", "decido": "decide", "sonrío": "sonríe",
        "respiro": "respira",
    },
    ("es", "ella"): {},
    ("es", "yo"): {
        "él": "yo", "ella": "yo", "su": "mi", "sus": "mis",
        "es": "soy", "está": "estoy", "tiene": "tengo", "va": "voy",
        "dice": "digo", "mira": "miro", "camina": "camino",
        "piensa": "pienso", "sabe": "sé", "quiere": "quiero",
        "puede": "puedo", "hace": "hago", "ve": "veo", "siente": "siento",
        "escucha": "escucho", "llega": "llego", "entra": "entro",
        "sale": "salgo", "vuelve": "vuelvo", "abre": "abro",
        "cierra": "cierro", "coge": "cojo", "deja": "dejo",
        "espera": "espero", "busca": "busco", "encuentra": "encuentro",
        "recuerda": "recuerdo", "decide": "decido", "sonríe": "sonrío",
        "respira": "respiro",
    },
    ("en", "he"): {
        "i": "he", "my": "his", "me": "him", "mine": "his",
        "am": "is", "have": "has", "go": "goes", "say": "says",
        "look": "looks", "walk": "walks", "think": "thinks",
        "know": "knows", "want": "wants", "can": "can", "do": "does",
        "see": "sees", "feel": "feels", "listen": "listens",
        "arrive": "arrives", "enter": "enters", "leave": "leaves",
        "return": "returns", "open": "opens", "close": "closes",
        "take": "takes", "wait": "waits", "search": "searches",
        "find": "finds", "remember": "remembers", "decide": "decides",
        "smile": "smiles", "breathe": "breathes",
    },
    ("en", "she"): {},
    ("en", "i"): {
        "he": "I", "she": "I", "his": "my", "her": "my", "him": "me",
        "is": "am", "has": "have", "goes": "go", "says": "say",
        "looks": "look", "walks": "walk", "thinks": "think",
        "knows": "know", "wants": "want", "does": "do", "sees": "see",
        "feels": "feel", "listens": "listen", "arrives": "arrive",
        "enters": "enter", "leaves": "leave", "returns": "return",
        "opens": "open", "closes": "close", "takes": "take",
        "waits": "wait", "searches": "search", "finds": "find",
        "remembers": "remember", "decides": "decide", "smiles": "smile",
        "breathes": "breathe",
    },
}
_PERSONA[("ca", "ella")] = dict(_PERSONA[("ca", "ell")],
                               jo="ella", em="la", mi="ella")
_PERSONA[("es", "ella")] = dict(_PERSONA[("es", "él")],
                                yo="ella", me="la", conmigo="con ella")
_PERSONA[("en", "she")] = dict(_PERSONA[("en", "he")],
                               i="she", my="her", me="her", mine="hers")

# Presente -> pasado (imperfecto ca/es, pasado simple en) y al revés.
_TIEMPO = {
    ("ca", "pasado"): {
        "és": "era", "està": "estava", "té": "tenia", "va": "anava",
        "diu": "deia", "mira": "mirava", "camina": "caminava",
        "pensa": "pensava", "sap": "sabia", "vol": "volia",
        "pot": "podia", "fa": "feia", "veu": "veia", "sent": "sentia",
        "escolta": "escoltava", "arriba": "arribava", "entra": "entrava",
        "surt": "sortia", "torna": "tornava", "obre": "obria",
        "tanca": "tancava", "agafa": "agafava", "deixa": "deixava",
        "espera": "esperava", "busca": "buscava", "troba": "trobava",
        "recorda": "recordava", "somriu": "somreia", "respira": "respirava",
        "sóc": "era", "estic": "estava", "tinc": "tenia", "vaig": "anava",
        "dic": "deia", "miro": "mirava", "camino": "caminava",
        "penso": "pensava", "sé": "sabia", "vull": "volia",
        "puc": "podia", "faig": "feia", "veig": "veia", "sento": "sentia",
    },
    ("es", "pasado"): {
        "es": "era", "está": "estaba", "tiene": "tenía", "va": "iba",
        "dice": "decía", "mira": "miraba", "camina": "caminaba",
        "piensa": "pensaba", "sabe": "sabía", "quiere": "quería",
        "puede": "podía", "hace": "hacía", "ve": "veía",
        "siente": "sentía", "escucha": "escuchaba", "llega": "llegaba",
        "entra": "entraba", "sale": "salía", "vuelve": "volvía",
        "abre": "abría", "cierra": "cerraba", "deja": "dejaba",
        "espera": "esperaba", "busca": "buscaba",
        "encuentra": "encontraba", "recuerda": "recordaba",
        "sonríe": "sonreía", "respira": "respiraba",
        "soy": "era", "estoy": "estaba", "tengo": "tenía", "voy": "iba",
        "digo": "decía", "miro": "miraba", "camino": "caminaba",
        "pienso": "pensaba", "sé": "sabía", "quiero": "quería",
        "puedo": "podía", "hago": "hacía", "veo": "veía",
        "siento": "sentía",
    },
    ("en", "pasado"): {
        "is": "was", "am": "was", "are": "were", "has": "had",
        "have": "had", "goes": "went", "go": "went", "says": "said",
        "say": "said", "looks": "looked", "look": "looked",
        "walks": "walked", "walk": "walked", "thinks": "thought",
        "think": "thought", "knows": "knew", "know": "knew",
        "wants": "wanted", "want": "wanted", "does": "did", "do": "did",
        "sees": "saw", "see": "saw", "feels": "felt", "feel": "felt",
        "listens": "listened", "arrives": "arrived", "enters": "entered",
        "leaves": "left", "returns": "returned", "opens": "opened",
        "closes": "closed", "takes": "took", "waits": "waited",
        "finds": "found", "remembers": "remembered",
        "decides": "decided", "smiles": "smiled", "breathes": "breathed",
    },
}
for _idi in ("ca", "es", "en"):
    # Inversa pasado->presente: gana la PRIMERA forma (3ª persona, listada
    # antes que la 1ª), porque el imperfecto ca/es comparte forma
    # («miraba» es de «mira» y de «miro»): sin esto salía «miro».
    _inversa = {}
    for _pres, _pas in _TIEMPO[(_idi, "pasado")].items():
        _inversa.setdefault(_pas, _pres)
    _TIEMPO[(_idi, "presente")] = _inversa

_COMILLAS = re.compile(r"(«[^»]*»|“[^”]*”|\"[^\"]*\"|—[^\n]*)")


def _aplicar_tabla(texto, tabla):
    """Sustituye palabras de la tabla fuera del diálogo. Devuelve
    (texto_nuevo, sustituciones[{de,a,veces}])."""
    conteo = {}

    def cambia(m):
        palabra = m.group(0)
        destino = tabla.get(palabra.lower())
        if destino is None or destino == palabra.lower():
            return palabra
        if palabra[:1].isupper():
            destino = destino[:1].upper() + destino[1:]
        conteo[(palabra.lower(), destino.lower())] = \
            conteo.get((palabra.lower(), destino.lower()), 0) + 1
        return destino

    partes = _COMILLAS.split(texto)
    for i, parte in enumerate(partes):
        if i % 2 == 1:      # diálogo: intacto
            continue
        partes[i] = re.sub(r"[\wÀ-ÿ']+", cambia, parte, flags=re.UNICODE)
    sustituciones = [{"de": de, "a": a, "veces": c}
                     for (de, a), c in sorted(conteo.items())]
    return "".join(partes), sustituciones


def _propuesta(solicitud, texto_nuevo, origen, avisos, extra=None):
    p = {
        "estado": "pendiente_aprobacion",
        "solicitud_id": solicitud["id"],
        "tipo": solicitud["tipo"],
        "idioma": solicitud["idioma"],
        "origen": origen,            # local_mecanico | externo | local_reorden
        "texto_original": solicitud["texto"],
        "texto_propuesto": texto_nuevo,
        "diff": diferencias.comparar(solicitud["texto"], texto_nuevo),
        "avisos": avisos,
        "insertado": False,
    }
    if extra:
        p.update(extra)
    return p


def propuesta_local(solicitud):
    """Propuesta sin motor externo, o «necesita_motor» honesto.

    opciones: persona_destino ('ell'|'ella'|'jo'|'él'|'yo'|'he'|'she'|'i'),
    tiempo_destino ('pasado'|'presente').
    """
    if solicitud.get("estado") == "error":
        return solicitud
    idioma, tipo = solicitud["idioma"], solicitud["tipo"]
    opciones = solicitud.get("opciones") or {}
    diag = diagnostico_local(solicitud["texto"])

    if tipo in ("persona", "tiempo"):
        if tipo == "persona":
            defecto = {"ca": "ell", "es": "él", "en": "he"}[idioma]
            destino = str(opciones.get("persona_destino") or defecto).lower()
            tabla = _PERSONA.get((idioma, destino))
        else:
            destino = str(opciones.get("tiempo_destino") or "pasado").lower()
            tabla = _TIEMPO.get((idioma, destino))
        if not tabla:
            return {"estado": "error", "solicitud_id": solicitud["id"],
                    "error": "Destino no soportado: %s (%s)" % (destino, idioma)}
        nuevo, sust = _aplicar_tabla(solicitud["texto"], tabla)
        if not sust:
            return {"estado": "sin_cambios", "solicitud_id": solicitud["id"],
                    "tipo": tipo, "diagnostico": diag,
                    "mensaje": _msg(idioma, "sense_canvis"), "insertado": False}
        return _propuesta(
            solicitud, nuevo, "local_mecanico",
            [_msg(idioma, "mecanic"), _msg(idioma, "dialeg_intacte")],
            {"destino": destino, "sustituciones": sust,
             "diagnostico": diag})

    if tipo in ("apertura", "cierre"):
        # Reordenación mecánica honesta: si hay una frase gancho (diálogo,
        # pregunta o frase corta con tensión) lejos del borde, se propone
        # moverla al principio/final. No se escribe ni una palabra nueva.
        frases = [f.strip() for f in
                  re.split(r"(?<=[.!?…])\s+", solicitud["texto"].strip())
                  if f.strip()]
        gancho = None
        for i, f in enumerate(frases):
            es_gancho = (f[:1] in "—«\"“" or f.rstrip().endswith("?")
                         or len(_palabras(f)) <= 6)
            if tipo == "apertura" and es_gancho and 0 < i <= 3:
                gancho = i
                break
            if tipo == "cierre" and es_gancho and len(frases) - 4 <= i < len(frases) - 1:
                gancho = i
        if gancho is None or len(frases) < 3:
            return {"estado": "necesita_motor",
                    "solicitud_id": solicitud["id"], "tipo": tipo,
                    "diagnostico": diag,
                    "mensaje": _msg(idioma, "necesita_motor"),
                    "insertado": False}
        resto = frases[:gancho] + frases[gancho + 1:]
        orden = ([frases[gancho]] + resto) if tipo == "apertura" \
            else (resto + [frases[gancho]])
        return _propuesta(
            solicitud, " ".join(orden), "local_reorden",
            [_msg(idioma, "mecanic")],
            {"frase_movida": frases[gancho], "diagnostico": diag})

    # reescribir_escena / parrafo_alternativo / punto_de_vista
    return {"estado": "necesita_motor", "solicitud_id": solicitud["id"],
            "tipo": tipo, "diagnostico": diag,
            "mensaje": _msg(idioma, "necesita_motor"), "insertado": False}


# ── Contrato con IA externa (preparado, nunca enviado desde aquí) ──────────

ESQUEMA_RESPUESTA = {
    "variantes": [{
        "texto": "string (fragmento reescrito, mismo idioma)",
        "ventajas": ["string"],
        "riesgos": ["string"],
        "hechos_nuevos": ["string: hecho inventado, marcado como propuesta"],
    }],
}


def preparar_envio_externo(solicitud, proveedor=None, coste_estimado=None,
                           techo=None, confirmado=False):
    """Prepara (NO envía) el paquete para un motor externo.

    Bloqueos, en orden: modo privado, falta de confirmación explícita de
    proveedor/coste/techo, coste por encima del techo. El coordinador es
    quien, con el OK del autor, haría la llamada real fuera de este módulo.
    """
    idioma = solicitud.get("idioma", "ca")
    if solicitud.get("estado") == "error":
        return solicitud
    if solicitud.get("modo_privado", True):
        return {"estado": "bloqueado_privado",
                "solicitud_id": solicitud["id"],
                "mensaje": _msg(idioma, "privat"), "enviado": False}
    if not confirmado or not proveedor or coste_estimado is None \
            or techo is None:
        return {"estado": "bloqueado_sin_confirmar",
                "solicitud_id": solicitud["id"],
                "mensaje": _msg(idioma, "sense_confirmar"), "enviado": False}
    if float(coste_estimado) > float(techo):
        return {"estado": "bloqueado_techo",
                "solicitud_id": solicitud["id"],
                "mensaje": _msg(idioma, "sostre") % (coste_estimado, techo),
                "enviado": False}
    hechos = solicitud["hechos"]
    prompt = (
        "Ets un ajudant d'escriptura. Tasca: %s sobre el fragment següent, "
        "en el mateix idioma (%s).\n"
        "Regles obligatòries: conserva veu, fets, noms (%s), xifres (%s), "
        "cronologia i decisions intencionades; no inventis fets nous sense "
        "llistar-los a «hechos_nuevos»; dóna 2 o 3 variants amb avantatges "
        "i riscos; no escriguis la novel·la sencera, només aquest fragment "
        "(màxim %d paraules per variant).\n"
        "Respon NOMÉS amb JSON segons aquest esquema: %s\n\n"
        "Fragment:\n%s"
        % (solicitud["tipo"], idioma,
           ", ".join(hechos["nombres"]) or "—",
           ", ".join(hechos["cifras"]) or "—",
           LIMITE_PALABRAS,
           json.dumps(ESQUEMA_RESPUESTA, ensure_ascii=False),
           solicitud["texto"]))
    return {
        "estado": "preparat_no_enviat",
        "solicitud_id": solicitud["id"],
        "proveedor": proveedor,
        "coste_estimado": coste_estimado,
        "techo": techo,
        "prompt": prompt,
        "esquema_respuesta": ESQUEMA_RESPUESTA,
        "enviado": False,
        "nota": ("Paquete preparado y validado; este módulo no envía nada. "
                 "La llamada real la hace el coordinador solo con el OK "
                 "del autor sobre proveedor, coste y techo."),
    }


def validar_respuesta_externa(solicitud, respuesta):
    """Valida una respuesta (dict o JSON) del motor contra el esquema y
    contra los hechos del original. Devuelve propuestas con diff, listas
    para aprobación; nunca inserta nada."""
    idioma = solicitud.get("idioma", "ca")
    if isinstance(respuesta, str):
        try:
            respuesta = json.loads(respuesta)
        except ValueError:
            return {"estado": "respuesta_invalida",
                    "solicitud_id": solicitud["id"],
                    "errores": ["La respuesta no es JSON válido."],
                    "propuestas": [], "insertado": False}
    errores = []
    variantes = respuesta.get("variantes") if isinstance(respuesta, dict) \
        else None
    if not isinstance(variantes, list) or not variantes:
        errores.append("Falta «variantes» (lista no vacía).")
        variantes = []
    if len(variantes) > 3:
        errores.append("Más de 3 variantes: se quedan las 3 primeras.")
        variantes = variantes[:3]
    propuestas = []
    for i, v in enumerate(variantes):
        if not isinstance(v, dict) or not str(v.get("texto") or "").strip():
            errores.append("Variante %d sin «texto»." % (i + 1))
            continue
        texto = str(v["texto"]).strip()
        if len(_palabras(texto)) > LIMITE_PALABRAS:
            errores.append("Variante %d supera el límite de %d palabras."
                           % (i + 1, LIMITE_PALABRAS))
            continue
        perdidos = [n for n in solicitud["hechos"]["nombres"]
                    if n not in texto]
        cifras_perdidas = [c for c in solicitud["hechos"]["cifras"]
                           if c not in texto]
        avisos = []
        if perdidos:
            avisos.append("Nombres del original que no aparecen: %s"
                          % ", ".join(perdidos))
        if cifras_perdidas:
            avisos.append("Cifras del original que no aparecen: %s"
                          % ", ".join(cifras_perdidas))
        hechos_nuevos = [str(h) for h in (v.get("hechos_nuevos") or [])]
        if hechos_nuevos:
            avisos.append("Hechos nuevos marcados como propuesta: %s"
                          % "; ".join(hechos_nuevos))
        propuestas.append(_propuesta(
            solicitud, texto, "externo", avisos,
            {"variante": i + 1,
             "ventajas": [str(x) for x in (v.get("ventajas") or [])],
             "riesgos": [str(x) for x in (v.get("riesgos") or [])],
             "hechos_nuevos": hechos_nuevos,
             "hechos_perdidos": {"nombres": perdidos,
                                 "cifras": cifras_perdidas}}))
    return {
        "estado": "propuestas_validadas" if propuestas
                  else "respuesta_invalida",
        "solicitud_id": solicitud["id"],
        "errores": errores,
        "propuestas": propuestas,
        "insertado": False,
    }


# ── Decisión del autor: registro, nunca inserción automática ───────────────

def decidir(propuesta, decision, texto_editado=None, fecha=None):
    """decision: 'aceptar' | 'editar' | 'rechazar'.

    Devuelve el registro del fragmento (para que conste qué es propuesta
    aceptada y de qué origen) y, si procede, el texto final para que el
    coordinador lo aplique donde el autor diga. `insertado` es siempre
    False: este módulo no toca el manuscrito.
    """
    if propuesta.get("estado") != "pendiente_aprobacion":
        return {"estado": "error",
                "error": "Solo se puede decidir sobre una propuesta "
                         "pendiente de aprobación."}
    if decision not in ("aceptar", "editar", "rechazar"):
        return {"estado": "error", "error": "Decisión desconocida: %s"
                % decision}
    registro = {
        "solicitud_id": propuesta["solicitud_id"],
        "tipo": propuesta["tipo"],
        "origen": propuesta["origen"],
        "decision": decision,
        "fecha": fecha,               # la pone el coordinador (reloj real)
        "huella_original": hashlib.sha256(
            propuesta["texto_original"].encode("utf-8")).hexdigest()[:16],
        "insertado": False,
    }
    if decision == "rechazar":
        registro.update({"estado": "rechazada", "texto_final": None})
        return registro
    final = (str(texto_editado).strip() if decision == "editar"
             and str(texto_editado or "").strip()
             else propuesta["texto_propuesto"])
    if decision == "editar" and not str(texto_editado or "").strip():
        return {"estado": "error",
                "error": "«Editar» necesita el texto editado por el autor."}
    registro.update({
        "estado": "aceptada" if decision == "aceptar" else "aceptada_editada",
        "texto_final": final,
        "huella_final": hashlib.sha256(
            final.encode("utf-8")).hexdigest()[:16],
        "diff": diferencias.comparar(propuesta["texto_original"], final),
        "nota": ("Fragmento aceptado registrado; aplicarlo al manuscrito "
                 "es decisión y acción del autor/coordinador."),
    })
    return registro
