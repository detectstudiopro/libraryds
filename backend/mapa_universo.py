# -*- coding: utf-8 -*-
"""Vista visual de l'univers de LibraryDS (2026-12-23).

Construeix el mapa de l'univers d'un llibre NOMÉS des de dades reals:

  · l'univers extractiu de ``libro_completo.consolidar`` (personatges,
    llocs, objectes, escenes, relacions explícites/inferides marcades,
    cronologia i documentació, tot amb proves exactes),
  · els elements i relacions que l'autor ja té a Escriptor (manuals o
    importats acceptats: manen sobre l'extret),
  · els avisos de l'assessor (``asesor_libro``) com a conflictes,
  · els temes de l'anàlisi de text (``analisis_texto``) només si hi són
    amb evidència suficient.

Res no s'inventa: sense dades, cada secció surt buida i la interfície
ho diu. Les «llavors per al llibre següent» són candidates amb el
criteri declarat (fil obert de l'assessor, presència real, objecte
recurrent, relació inferida sense confirmar, tema amb mencions), mai
una afirmació d'intenció de l'autor.

Semàfor d'escriptura per element, amb criteri declarat (motius amb
codi perquè el frontend els tradueixi ca/es/en):

  · verd «desenvolupar ara»: dada explícita o manual, sense avisos de
    l'assessor que l'afectin i amb presència o fitxa que la sosté.
  · taronja «tractar amb cura»: dada inferida o dubtosa, avís menor o
    moderat relacionat, absència llarga, o fitxa de personatge sense
    motivacions/objectius/evolució ni descripció.
  · vermell «no precipitar»: avís crític relacionat, o dada dubtosa
    amb confiança baixa (< 0,45), o conflicte de tipus/àlies sense
    resoldre amb confiança baixa.

L'autor pot corregir: etiqueta, nota, semàfor manual, marcar llavor o
descartar-la i ocultar un element del mapa. Aquestes edicions viuen en
un magatzem separat (``escritor_mapa_universo.json``, per propietari i
llibre) i cap reanàlisi les toca: el manual queda protegit.
"""
import copy
import hashlib
import json
import re
import time
import unicodedata

NIVELES = ("ok", "alerta", "error")
CERTEZAS = ("explicita", "inferida", "dudosa", "manual")
LIMITE_ETIQUETA = 120
LIMITE_NOTA = 1000
LIMITE_CLAVE = 200
# Tema de l'anàlisi de text: només es mostra amb aquest mínim de
# mencions amb evidència; per sota és soroll i no s'afirma res.
MIN_MENCIONES_TEMA = 3

_CACHE = {}
_CACHE_MAX = 4


def plegar(texto):
    """Nom plegat per comparar (sense accents, minúscules)."""
    t = unicodedata.normalize("NFKD", str(texto or ""))
    t = "".join(c for c in t if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", t).strip().lower()


def _fragmentos(pruebas, maximo=3):
    salida = []
    for p in pruebas or []:
        if isinstance(p, dict) and p.get("fragmento"):
            salida.append({
                "capitulo": p.get("capitulo"),
                "fragmento": str(p["fragmento"])[:600],
            })
        if len(salida) >= maximo:
            break
    return salida


def _certeza(propuesta):
    c = (propuesta or {}).get("certeza_dato") or (propuesta or {}).get("certeza")
    if c in ("explicita", "inferida", "dudosa"):
        return c
    return "inferida"          # candidat sense matís: mai explícit


# ──────────────────────────────────────────────────────────────────
# Semàfor d'escriptura (criteri declarat, motius amb codi)
# ──────────────────────────────────────────────────────────────────
def semafor_elemento(nodo, avisos_relacionados, total_capitulos):
    """(nivel, [motivos]) per a un node, des de les seves dades reals."""
    motivos = []
    severidades = {a.get("severidad") for a in avisos_relacionados or []}
    confianza = nodo.get("confianza")
    certeza = nodo.get("certeza")
    manual = nodo.get("origen") in ("manual", "importado_aceptado", "mixto")

    if "critica" in severidades:
        motivos.append({"codigo": "aviso_critico",
                        "n": sum(1 for a in avisos_relacionados
                                 if a.get("severidad") == "critica")})
        return "error", motivos
    if certeza == "dudosa" and isinstance(confianza, (int, float)) \
            and confianza < 0.45:
        motivos.append({"codigo": "dudosa_confianza_baja",
                        "confianza": confianza})
        return "error", motivos
    if nodo.get("nota_tipo") and isinstance(confianza, (int, float)) \
            and confianza < 0.45:
        motivos.append({"codigo": "conflicto_tipo"})
        return "error", motivos

    nivel = "ok"
    if severidades & {"moderada", "menor"}:
        nivel = "alerta"
        motivos.append({"codigo": "aviso_relacionado",
                        "n": len(avisos_relacionados)})
    if certeza == "inferida" and not manual:
        nivel = "alerta"
        motivos.append({"codigo": "inferida_sin_confirmar"})
    elif certeza == "dudosa" and not manual:
        nivel = "alerta"
        motivos.append({"codigo": "dudosa"})
    if nodo.get("posibles_alias"):
        nivel = "alerta"
        motivos.append({"codigo": "posible_alias",
                        "alias": list(nodo["posibles_alias"])[:3]})
    if nodo.get("nota_tipo"):
        nivel = "alerta"
        motivos.append({"codigo": "conflicto_tipo"})
    presente = nodo.get("capitulos_presente") or []
    if total_capitulos and presente and nodo.get("tipo") == "personaje":
        ausencia = total_capitulos - max(presente)
        if ausencia >= 5 or (total_capitulos >= 8
                             and ausencia >= total_capitulos // 3):
            nivel = "alerta"
            motivos.append({"codigo": "ausencia_larga", "n": ausencia})
    if nodo.get("tipo") == "personaje" and not manual:
        ficha = nodo.get("ficha") or {}
        if not (ficha.get("motivaciones") or ficha.get("objetivos")
                or ficha.get("evolucion")) and not nodo.get("descripcion"):
            nivel = "alerta"
            motivos.append({"codigo": "ficha_incompleta"})
    if nivel == "ok":
        if manual:
            motivos.append({"codigo": "manual_confirmado"})
        elif certeza == "explicita":
            motivos.append({"codigo": "explicita_sin_avisos"})
        else:
            motivos.append({"codigo": "sin_avisos"})
    return nivel, motivos


# ──────────────────────────────────────────────────────────────────
# Construcció del mapa des de les fonts reals
# ──────────────────────────────────────────────────────────────────
def _nodo_desde_propuesta(p):
    datos = p.get("datos") or {}
    nombre = str(datos.get("nombre") or "").strip()
    tipo = p.get("tipo") or "personaje"
    return {
        "clave": "%s:%s" % (tipo, plegar(nombre)),
        "id": p.get("clave") or "%s:%s" % (tipo, plegar(nombre)),
        "tipo": tipo,
        "nombre": nombre,
        "etiqueta": nombre,
        "descripcion": str(datos.get("descripcion") or "")[:1000],
        "apariciones": datos.get("apariciones") or 0,
        "capitulos_presente": list(datos.get("capitulos_presente") or []),
        "primera_capitulo": (datos.get("primera_aparicion") or {}).get("capitulo"),
        "ultima_capitulo": (datos.get("ultima_aparicion") or {}).get("capitulo"),
        "certeza": _certeza(p),
        "confianza": p.get("confianza"),
        "origen": "local_extractivo",
        "elemento_id": None,
        "ficha": datos.get("ficha") or {},
        "notas": "",
        "afirmaciones": [
            {"campo": a.get("campo"), "valor": a.get("valor"),
             "certeza": a.get("certeza"), "capitulo": a.get("capitulo")}
            for a in (datos.get("afirmaciones") or [])][:12],
        "evolucion": [
            {"capitulo": e.get("capitulo"),
             "apariciones": e.get("apariciones") or 0,
             "edades": [x.get("edad") for x in (e.get("edades") or [])
                        if isinstance(x, dict)],
             "descripciones": list(e.get("descripciones") or [])[:3]}
            for e in (datos.get("evolucion") or [])],
        "posibles_alias": list(datos.get("posibles_alias") or []),
        "nota_tipo": datos.get("nota_tipo") or "",
        "pruebas": _fragmentos(p.get("pruebas")),
        "nota_autor": "",
        "oculto": False,
    }


def _fusionar_elemento(nodo, elemento):
    """L'element de l'autor mana: nom, descripció, fitxa i origen."""
    nodo["elemento_id"] = elemento.get("id")
    nodo["id"] = elemento.get("id") or nodo["id"]
    nodo["nombre"] = elemento.get("nombre") or nodo["nombre"]
    if not nodo.get("etiqueta") or nodo["etiqueta"] == nodo["nombre"]:
        nodo["etiqueta"] = nodo["nombre"]
    if elemento.get("descripcion"):
        nodo["descripcion"] = str(elemento["descripcion"])[:1000]
    if elemento.get("notas"):
        nodo["notas"] = str(elemento["notas"])[:1000]
    ficha = elemento.get("ficha") or {}
    mezclada = dict(nodo.get("ficha") or {})
    if not ficha.get("evolucion"):
        # L'evolució extreta no és de l'autor: la diuen els passos.
        mezclada.pop("evolucion", None)
    mezclada.update({k: v for k, v in ficha.items() if v})
    nodo["ficha"] = mezclada
    origen_el = elemento.get("origen") or "manual"
    nodo["origen"] = "mixto" if nodo["origen"] == "local_extractivo" \
        else origen_el
    if origen_el == "manual":
        nodo["certeza"] = "manual"
    return nodo


def _nodo_desde_elemento(elemento):
    tipo = elemento.get("tipo") or "personaje"
    nombre = str(elemento.get("nombre") or "").strip()
    nodo = {
        "clave": "%s:%s" % (tipo, plegar(nombre)),
        "id": elemento.get("id"),
        "tipo": tipo,
        "nombre": nombre,
        "etiqueta": nombre,
        "descripcion": str(elemento.get("descripcion") or "")[:1000],
        "apariciones": 0,
        "capitulos_presente": [],
        "primera_capitulo": None,
        "ultima_capitulo": None,
        "certeza": "manual" if (elemento.get("origen") or "manual") == "manual"
                   else "inferida",
        "confianza": None,
        "origen": elemento.get("origen") or "manual",
        "elemento_id": elemento.get("id"),
        "ficha": elemento.get("ficha") or {},
        "notas": str(elemento.get("notas") or "")[:1000],
        "afirmaciones": [],
        "evolucion": [],
        "posibles_alias": [],
        "nota_tipo": "",
        "pruebas": _fragmentos(elemento.get("pruebas")),
        "nota_autor": "",
        "oculto": False,
    }
    return nodo


def construir_mapa(extraido=None, elementos=None, relaciones=None,
                   capitulos=None, asesor=None, analisis=None,
                   ediciones=None):
    """Mapa complet des de les fonts; funció pura i JSON-serialitzable."""
    extraido = copy.deepcopy(extraido) if extraido else {}
    # Els índexs de secció de libro_completo són 0-based si no hi ha
    # pròleg: per a l'autor, els capítols es compten des d'1 en ordre
    # de lectura de les seccions analitzades.
    _secciones = ((extraido.get("libro") or {}).get("secciones") or [])
    _analizables = [s.get("indice") for s in _secciones
                    if s.get("analizable") and isinstance(s.get("indice"), int)]
    if _analizables:
        _desplazamiento = 1 - min(_analizables)
        if _desplazamiento:
            _visitados = set()

            def _renumerar(nodo):
                # Les propostes viuen a dues llistes amb el mateix
                # objecte: sense visitats es renumerarien dues vegades.
                if id(nodo) in _visitados:
                    return
                if isinstance(nodo, (dict, list)):
                    _visitados.add(id(nodo))
                if isinstance(nodo, dict):
                    for clave, valor in list(nodo.items()):
                        if clave in ("capitulo", "indice") \
                                and isinstance(valor, int):
                            nodo[clave] = valor + _desplazamiento
                        elif clave in ("capitulos_presente", "capitulos") \
                                and isinstance(valor, list):
                            nodo[clave] = [
                                v + _desplazamiento if isinstance(v, int) else v
                                for v in valor]
                        else:
                            _renumerar(valor)
                elif isinstance(nodo, list):
                    for elemento in nodo:
                        _renumerar(elemento)
            _renumerar(extraido)
    elementos = elementos or []
    relaciones = relaciones or []
    capitulos = capitulos or []
    asesor = asesor or {}
    analisis = analisis or {}

    fuentes = []
    if extraido:
        fuentes.append("libro_completo")
    if elementos or relaciones:
        fuentes.append("escritor")
    if asesor:
        fuentes.append("asesor")
    if analisis:
        fuentes.append("analisis_texto")

    # ── Nodes: extrets + elements de l'autor (el manual mana) ─────
    nodos = {}
    for clave_lista in ("personajes", "lugares", "objetos"):
        for p in extraido.get(clave_lista) or []:
            nodo = _nodo_desde_propuesta(p)
            if nodo["nombre"]:
                nodos[nodo["clave"]] = nodo
    por_id = {}
    for el in elementos:
        if el.get("tipo") == "evento":
            continue                    # els esdeveniments van a cronologia
        clave = "%s:%s" % (el.get("tipo"), plegar(el.get("nombre")))
        if clave in nodos:
            _fusionar_elemento(nodos[clave], el)
        else:
            nodos[clave] = _nodo_desde_elemento(el)
        if el.get("id"):
            por_id[el["id"]] = nodos[clave]

    def buscar(nombre):
        p = plegar(nombre)
        for tipo in ("personaje", "lugar", "objeto", "evento"):
            if "%s:%s" % (tipo, p) in nodos:
                return nodos["%s:%s" % (tipo, p)]
        return None

    # ── Arestes: relacions extretes + de l'autor, fusionades ──────
    aristas = {}
    for p in extraido.get("relaciones") or []:
        datos = p.get("datos") or {}
        a, b = buscar(datos.get("origen_nombre")), buscar(datos.get("destino_nombre"))
        if not a or not b or a["clave"] == b["clave"]:
            continue
        par = tuple(sorted((a["clave"], b["clave"])))
        etiqueta = str(datos.get("tipo_relacion") or "").strip()
        aristas[par] = {
            "clave": "relacion:%s|%s" % par,
            "origen": a["clave"], "destino": b["clave"],
            "origen_nombre": a["nombre"], "destino_nombre": b["nombre"],
            "etiqueta": etiqueta,
            "es_coaparicion": plegar(etiqueta) in (
                "coaparicion", "coaparicio", "co-appearance", "coappearance"),
            "certeza": _certeza(p),
            "certeza_extraida": _certeza(p),
            "confianza": p.get("confianza"),
            "coapariciones_escenas": datos.get("coapariciones_escenas") or 0,
            "capitulos": list(datos.get("capitulos_presente") or p.get("capitulos") or []),
            "nota": str(datos.get("nota") or "")[:500],
            "nota_autor": "",
            "relacion_id": None,
            "pruebas": _fragmentos(p.get("pruebas")),
            "oculto": False,
        }
    for r in relaciones:
        a, b = por_id.get(r.get("origen")), por_id.get(r.get("destino"))
        if not a or not b or a["clave"] == b["clave"]:
            continue
        par = tuple(sorted((a["clave"], b["clave"])))
        etiqueta = str(r.get("tipo") or "").strip()
        if par in aristas:
            ar = aristas[par]
            ar["relacion_id"] = r.get("id")
            if etiqueta:                # l'etiqueta de l'autor mana
                ar["etiqueta"] = etiqueta
                ar["es_coaparicion"] = False
            ar["certeza"] = "manual"
            if r.get("nota"):
                ar["nota"] = str(r["nota"])[:500]
        else:
            aristas[par] = {
                "clave": "relacion:%s|%s" % par,
                "origen": a["clave"], "destino": b["clave"],
                "origen_nombre": a["nombre"], "destino_nombre": b["nombre"],
                "etiqueta": etiqueta,
                "es_coaparicion": False,
                "certeza": "manual",
                "certeza_extraida": None,
                "confianza": None,
                "coapariciones_escenas": 0,
                "capitulos": [],
                "nota": str(r.get("nota") or "")[:500],
                "nota_autor": "",
                "relacion_id": r.get("id"),
                "pruebas": [],
                "oculto": False,
            }

    # ── Conflictes: avisos de l'assessor (recursos vàlids a part) ─
    conflictos = []
    for av in asesor.get("avisos") or []:
        conflictos.append({
            "id": av.get("id"),
            "categoria": av.get("categoria") or "",
            "severidad": av.get("severidad") or "menor",
            "interpretacion": av.get("interpretacion") or "",
            "que_pasa": str(av.get("que_pasa") or "")[:1000],
            "por_que_importa": str(av.get("por_que_importa") or "")[:1000],
            "correccion": str((av.get("correccion") or {}).get("descripcion") or "")[:1000],
            "pruebas": [{
                "capitulo": (pr.get("capitulo_indice") + 1)
                if isinstance(pr.get("capitulo_indice"), int) else pr.get("capitulo"),
                "fragmento": str(pr.get("fragmento") or "")[:600],
            } for pr in (av.get("pruebas") or [])[:4] if pr.get("fragmento")],
            "estado": av.get("estado") or "pendiente",
        })
    recursos = [{
        "categoria": r.get("categoria") or "recurso",
        "que_pasa": str(r.get("que_pasa") or r.get("descripcion") or "")[:1000],
        "pruebas": _fragmentos(r.get("pruebas"), 2),
    } for r in (asesor.get("recursos") or [])]

    def avisos_de(nodo):
        nombre = plegar(nodo["nombre"])
        if not nombre:
            return []
        salida = []
        for av in asesor.get("avisos") or []:
            # Només el «què passa»: les proves poden esmentar altres
            # noms de passada i no han de tenyir-los de vermell.
            texto = plegar(str(av.get("que_pasa") or ""))
            if re.search(r"(?<![a-z0-9])" + re.escape(nombre) +
                         r"(?![a-z0-9])", texto):
                salida.append(av)
        return salida

    secciones = ((extraido.get("libro") or {}).get("secciones") or [])
    total_capitulos = max(
        [s.get("indice") or 0 for s in secciones] + [len(capitulos), 0])

    lista_nodos = sorted(
        nodos.values(),
        key=lambda n: ({"personaje": 0, "lugar": 1, "objeto": 2}.get(n["tipo"], 3),
                       -(n.get("apariciones") or 0), plegar(n["nombre"])))
    for nodo in lista_nodos:
        nivel, motivos = semafor_elemento(
            nodo, avisos_de(nodo), total_capitulos)
        nodo["semafor"] = {"nivel": nivel, "motivos": motivos, "manual": False}
    for ar in aristas.values():
        if ar["certeza"] == "manual" or ar["certeza"] == "explicita":
            nivel, codigo = "ok", ("manual_confirmado" if ar["certeza"] == "manual"
                                   else "explicita_sin_avisos")
        elif ar["certeza"] == "dudosa":
            nivel, codigo = "alerta", "dudosa"
        else:
            nivel, codigo = "alerta", "inferida_sin_confirmar"
        ar["semafor"] = {"nivel": nivel,
                         "motivos": [{"codigo": codigo}], "manual": False}

    # ── Arcs/evolució per personatge ──────────────────────────────
    arcos = []
    for nodo in lista_nodos:
        if nodo["tipo"] != "personaje":
            continue
        ficha = nodo.get("ficha") or {}
        arcos.append({
            "clave": nodo["clave"], "nombre": nodo["nombre"],
            "etiqueta": nodo["etiqueta"],
            "apariciones": nodo["apariciones"],
            "capitulos_presente": nodo["capitulos_presente"],
            "primera_capitulo": nodo["primera_capitulo"],
            "ultima_capitulo": nodo["ultima_capitulo"],
            "pasos": nodo["evolucion"],
            "descripcion": nodo["descripcion"],
            "personalidad": ficha.get("personalidad") or "",
            "motivaciones": ficha.get("motivaciones") or "",
            "objetivos": ficha.get("objetivos") or "",
            # L'evolució de fitxa només si és de l'autor: l'extreta ja
            # la diuen els passos, i duplicar-la confon.
            "evolucion_ficha": (ficha.get("evolucion") or "")
            if nodo["origen"] in ("manual", "mixto", "importado_aceptado")
            else "",
            "certeza": nodo["certeza"], "confianza": nodo["confianza"],
            "semafor": nodo["semafor"],
        })

    # ── Cronologia visual ─────────────────────────────────────────
    cronologia = []
    for p in extraido.get("cronologia") or []:
        datos = p.get("datos") or {}
        cronologia.append({
            "clave": p.get("clave") or "evento:%s" % plegar(datos.get("nombre")),
            "nombre": str(datos.get("nombre") or ""),
            "tipo_evento": datos.get("tipo_evento") or "",
            "valor_texto": str(datos.get("valor_texto") or datos.get("cuando") or ""),
            "valor_normalizado": datos.get("valor_normalizado"),
            "entidad": datos.get("entidad"),
            "capitulo": datos.get("capitulo"),
            "certeza": _certeza(p), "confianza": p.get("confianza"),
            # Les notes plantilla del motor van en castellà; la
            # interfície ja etiqueta el tipus en l'idioma actiu.
            "nota": "" if str(datos.get("nota") or "").startswith(
                ("Fecha numérica", "Relación temporal"))
            else str(datos.get("nota") or "")[:500],
            "pruebas": _fragmentos(p.get("pruebas"), 1),
            "elemento_id": None,
        })
    nombres_crono = {plegar(c["nombre"]) for c in cronologia}
    for el in elementos:
        if el.get("tipo") != "evento":
            continue
        if plegar(el.get("nombre")) in nombres_crono:
            continue
        cronologia.append({
            "clave": "evento:%s" % plegar(el.get("nombre")),
            "nombre": str(el.get("nombre") or ""),
            "tipo_evento": "manual",
            "valor_texto": str(el.get("cuando") or ""),
            "valor_normalizado": None,
            "entidad": None, "capitulo": None,
            "certeza": "manual", "confianza": None,
            "nota": str(el.get("descripcion") or "")[:500],
            "pruebas": _fragmentos(el.get("pruebas"), 1),
            "elemento_id": el.get("id"), "t": el.get("t"),
        })

    # ── Estructura per capítols ───────────────────────────────────
    escenas_por_cap = {}
    personajes_por_cap = {}
    for p in extraido.get("escenas") or []:
        datos = p.get("datos") or {}
        cap = datos.get("capitulo")
        escenas_por_cap[cap] = escenas_por_cap.get(cap, 0) + 1
        personajes_por_cap.setdefault(cap, set()).update(
            datos.get("personajes_nombres") or [])
    resumen_por_cap = {}
    for p in extraido.get("documentacion") or []:
        datos = p.get("datos") or {}
        resumen_por_cap[datos.get("capitulo")] = str(datos.get("resumen") or "")[:800]
    voz_por_titulo = {}
    for v in asesor.get("voz_por_capitulo") or []:
        voz_por_titulo[plegar(v.get("capitulo_titulo"))] = {
            "persona": v.get("persona"), "tiempo": v.get("tiempo")}

    estructura = []
    if secciones:
        # El títol real de l'autor mana sobre l'encapçalament sintètic
        # («Capítulo N: …») amb què s'ha assemblat el text d'anàlisi.
        titulos_autor = [str(c.get("titulo") or "") for c in capitulos]
        orden_capitulo = 0
        for s in secciones:
            if s.get("tipo") == "indice":
                continue
            titulo = s.get("titulo") or ""
            if s.get("tipo") == "capitulo":
                if orden_capitulo < len(titulos_autor) \
                        and titulos_autor[orden_capitulo]:
                    titulo = titulos_autor[orden_capitulo]
                orden_capitulo += 1
            estructura.append({
                "indice": s.get("indice"), "tipo": s.get("tipo"),
                "titulo": titulo, "numero": s.get("numero"),
                "palabras": s.get("palabras") or 0,
                "estado": s.get("estado") or "",
                "escenas": escenas_por_cap.get(s.get("indice"), 0),
                "personajes": sorted(personajes_por_cap.get(s.get("indice"), [])),
                "resumen": resumen_por_cap.get(s.get("indice"), ""),
                "voz": voz_por_titulo.get(plegar(s.get("titulo"))),
                "capitulo_id": None,
            })
    else:
        for i, c in enumerate(capitulos):
            texto = c.get("contenido") or c.get("texto") or ""
            estructura.append({
                "indice": i, "tipo": "capitulo",
                "titulo": c.get("titulo") or "", "numero": i + 1,
                "palabras": len(texto.split()),
                "estado": c.get("estado") or "",
                "escenas": len(c.get("escenas") or []),
                "personajes": sorted({
                    n for e in (c.get("escenas") or [])
                    for n in (e.get("personajes_nombres") or [])}),
                "resumen": "", "voz": voz_por_titulo.get(plegar(c.get("titulo"))),
                "capitulo_id": c.get("id"),
            })

    # ── Temes (només si l'anàlisi en dona amb evidència) ──────────
    temas = []
    principal = analisis.get("tema_principal") or {}
    candidatos = ([principal] if principal else []) + list(analisis.get("subtemas") or [])
    for t in candidatos:
        if not t or (t.get("menciones") or 0) < MIN_MENCIONES_TEMA:
            continue
        temas.append({
            "clave": "tema:%s" % plegar(t.get("tema")),
            "tema": str(t.get("tema") or ""),
            "menciones": t.get("menciones") or 0,
            "es_principal": t is principal,
            "certeza": "inferida",
            "pruebas": _fragmentos(t.get("evidencias"), 2),
            "nota_autor": "", "oculto": False,
            "semafor": {"nivel": "alerta",
                        "motivos": [{"codigo": "inferida_sin_confirmar"}],
                        "manual": False},
        })
    genero = (extraido.get("libro") or {}).get("genero_candidato")

    # ── Llavors candidates per al llibre següent (criteri declarat) ─
    semillas = []

    def semilla(clave, titulo, criterio, datos=None):
        semillas.append({
            "clave": clave, "titulo": titulo, "criterio": criterio,
            "datos": datos or {}, "estado": "candidata",
            "nota_autor": "", "oculto": False,
        })

    for av in asesor.get("avisos") or []:
        if av.get("categoria") == "fils":
            semilla("semilla:fil:%s" % (av.get("id") or plegar(av.get("que_pasa"))),
                    str(av.get("que_pasa") or "")[:300], "fil_abierto_asesor",
                    {"severidad": av.get("severidad")})
    ultimo = total_capitulos
    for nodo in lista_nodos:
        presente = nodo.get("capitulos_presente") or []
        if nodo["tipo"] == "personaje" and presente and ultimo \
                and max(presente) >= ultimo - 1 and len(presente) >= 2:
            semilla("semilla:personaje:%s" % plegar(nodo["nombre"]),
                    nodo["nombre"], "presente_al_final",
                    {"ultima_capitulo": max(presente),
                     "apariciones": nodo["apariciones"]})
        if nodo["tipo"] == "objeto" and len(presente) >= 2:
            semilla("semilla:objeto:%s" % plegar(nodo["nombre"]),
                    nodo["nombre"], "objeto_recurrente",
                    {"capitulos": presente,
                     "apariciones": nodo["apariciones"]})
    for ar in aristas.values():
        if ar["certeza"] == "inferida" and ar["es_coaparicion"] \
                and (ar["coapariciones_escenas"] or 0) >= 2:
            semilla("semilla:relacion:%s" % ar["clave"],
                    "%s — %s" % (ar["origen_nombre"], ar["destino_nombre"]),
                    "relacion_inferida",
                    {"escenas": ar["coapariciones_escenas"]})
    for t in temas:
        semilla("semilla:%s" % t["clave"], t["tema"], "tema_con_menciones",
                {"menciones": t["menciones"]})

    mapa = {
        "motor": "mapa_universo_local",
        "fuentes": fuentes,
        "libro": {
            "titulo": (extraido.get("libro") or {}).get("titulo") or "",
            "idioma": (extraido.get("libro") or {}).get("idioma"),
            "palabras": (extraido.get("libro") or {}).get("palabras") or 0,
            "completo": extraido.get("completo"),
            "genero_candidato": genero,
        },
        "resumen": {
            "personajes": sum(1 for n in lista_nodos if n["tipo"] == "personaje"),
            "lugares": sum(1 for n in lista_nodos if n["tipo"] == "lugar"),
            "objetos": sum(1 for n in lista_nodos if n["tipo"] == "objeto"),
            "relaciones": len(aristas),
            "escenas": len(extraido.get("escenas") or []),
            "capitulos": len([e for e in estructura if e["tipo"] == "capitulo"]),
            "conflictos": len(conflictos),
            "temas": len(temas),
            "semillas": len(semillas),
            "cronologia": len(cronologia),
        },
        "nodos": lista_nodos,
        "aristas": sorted(aristas.values(),
                          key=lambda a: (a["certeza"] == "inferida",
                                         plegar(a["origen_nombre"]))),
        "arcos": arcos,
        "cronologia": cronologia,
        "estructura": estructura,
        "conflictos": conflictos,
        "recursos": recursos,
        "temas": temas,
        "semillas": semillas,
        "criterios": {
            "semafor": ["ok", "alerta", "error"],
            "min_menciones_tema": MIN_MENCIONES_TEMA,
        },
    }
    mapa["vacio"] = not (lista_nodos or estructura or cronologia
                         or conflictos or temas)
    if ediciones:
        aplicar_ediciones(mapa, ediciones)
    return mapa


# ──────────────────────────────────────────────────────────────────
# Edicions de l'autor (protegides: cap reanàlisi les toca)
# ──────────────────────────────────────────────────────────────────
def limpiar_edicion(datos):
    """Valida una edició de l'autor. (edicio_neta, error)"""
    if not isinstance(datos, dict):
        return None, "Edición no válida."
    clave = str(datos.get("clave") or "").strip()
    if not clave or len(clave) > LIMITE_CLAVE:
        return None, "Falta el elemento a editar."
    edicion = {"clave": clave}
    if "etiqueta" in datos:
        etiqueta = datos.get("etiqueta")
        edicion["etiqueta"] = None if etiqueta is None else \
            str(etiqueta).strip()[:LIMITE_ETIQUETA]
    if "nota" in datos:
        nota = datos.get("nota")
        edicion["nota"] = None if nota is None else \
            str(nota).strip()[:LIMITE_NOTA]
    if "semafor" in datos:
        nivel = datos.get("semafor")
        if nivel is not None and nivel not in NIVELES:
            return None, "Semáforo no válido."
        edicion["semafor"] = nivel
    if "semilla" in datos:
        estado = datos.get("semilla")
        if estado is not None and estado not in ("marcada", "descartada"):
            return None, "Estado de semilla no válido."
        edicion["semilla"] = estado
    if "oculto" in datos:
        edicion["oculto"] = bool(datos.get("oculto"))
    if len(edicion) == 1:
        return None, "Nada que guardar."
    return edicion, None


def aplicar_ediciones(mapa, ediciones):
    """Aplica la capa de l'autor sobre el mapa (in situ, retorna mapa)."""
    if not isinstance(ediciones, dict):
        return mapa
    colecciones = []
    for nombre in ("nodos", "aristas", "temas", "semillas", "cronologia"):
        colecciones.extend(mapa.get(nombre) or [])
    por_clave = {x.get("clave"): x for x in colecciones if x.get("clave")}
    for clave, ed in ediciones.items():
        if not isinstance(ed, dict):
            continue
        objetivo = por_clave.get(clave)
        if objetivo is None:
            continue
        if ed.get("etiqueta"):
            objetivo["etiqueta"] = ed["etiqueta"]
            if "es_coaparicion" in objetivo:
                objetivo["es_coaparicion"] = False
        if ed.get("nota"):
            objetivo["nota_autor"] = ed["nota"]
        if ed.get("semafor") in NIVELES and isinstance(
                objetivo.get("semafor"), dict):
            objetivo["semafor"] = {
                "nivel": ed["semafor"],
                "motivos": [{"codigo": "manual_autor"}],
                "manual": True,
            }
        if ed.get("oculto"):
            objetivo["oculto"] = True
        if ed.get("semilla") in ("marcada", "descartada") \
                and "estado" in objetivo:
            objetivo["estado"] = ed["semilla"]
    # Els arcs comparteixen clau amb el node: etiqueta i semàfor de
    # l'autor hi han de manar igual.
    for arco in mapa.get("arcos") or []:
        ed = ediciones.get(arco.get("clave")) or {}
        if ed.get("etiqueta"):
            arco["etiqueta"] = ed["etiqueta"]
        if ed.get("semafor") in NIVELES:
            arco["semafor"] = {"nivel": ed["semafor"],
                               "motivos": [{"codigo": "manual_autor"}],
                               "manual": True}
    # Les llavors marcades per l'autor surten primer; les descartades,
    # al final i marcades com a tals (no s'esborren en silenci).
    orden = {"marcada": 0, "candidata": 1, "descartada": 2}
    mapa["semillas"] = sorted(
        mapa.get("semillas") or [],
        key=lambda s: orden.get(s.get("estado"), 1))
    mapa["resumen"]["semillas"] = len(
        [s for s in mapa["semillas"] if s.get("estado") != "descartada"])
    return mapa


# ── Persistència de les edicions (magatzem separat, amb propietari) ─
def ediciones(usuario, libro_id):
    import auth as lds_auth
    datos = lds_auth._leer_json("escritor_mapa_universo.json",
                                {"ediciones": []})
    for reg in datos.get("ediciones", []):
        if reg.get("propietario") == usuario and reg.get("libro") == libro_id:
            return dict(reg.get("por_clave") or {})
    return {}


def guardar_edicion(usuario, libro_id, datos):
    """Desa una edició de l'autor. (ediciones, error) — mai la trepitja
    cap reanàlisi perquè viu fora de les dades extretes."""
    edicion, error = limpiar_edicion(datos)
    if error:
        return None, error
    import auth as lds_auth
    with lds_auth._lock:
        almacen = lds_auth._leer_json("escritor_mapa_universo.json",
                                      {"ediciones": []})
        reg = None
        for r in almacen.get("ediciones", []):
            if r.get("propietario") == usuario and r.get("libro") == libro_id:
                reg = r
                break
        if reg is None:
            reg = {"propietario": usuario, "libro": libro_id, "por_clave": {}}
            almacen.setdefault("ediciones", []).append(reg)
        por_clave = reg.setdefault("por_clave", {})
        actual = dict(por_clave.get(edicion["clave"]) or {})
        for campo, valor in edicion.items():
            if campo == "clave":
                continue
            if valor is None or valor == "" or valor is False:
                actual.pop(campo, None)     # null/buit = tornar a l'extret
            else:
                actual[campo] = valor
        if actual:
            por_clave[edicion["clave"]] = actual
        else:
            por_clave.pop(edicion["clave"], None)
        reg["mod_ts"] = time.time()
        lds_auth._guardar_json("escritor_mapa_universo.json", almacen,
                               modo=0o600)
        return dict(por_clave), None


def borrar_ediciones_libro(usuario, libro_id):
    import auth as lds_auth
    with lds_auth._lock:
        almacen = lds_auth._leer_json("escritor_mapa_universo.json",
                                      {"ediciones": []})
        antes = len(almacen.get("ediciones", []))
        almacen["ediciones"] = [
            r for r in almacen.get("ediciones", [])
            if not (r.get("propietario") == usuario
                    and r.get("libro") == libro_id)]
        if len(almacen["ediciones"]) != antes:
            lds_auth._guardar_json("escritor_mapa_universo.json", almacen,
                                   modo=0o600)


# ──────────────────────────────────────────────────────────────────
# Anàlisi completa des dels capítols d'Escriptor (tot local)
# ──────────────────────────────────────────────────────────────────
def _texto_para_analisis(capitulos):
    """Text del llibre amb el títol de cada capítol com a encapçalament,
    perquè la divisió en seccions respecti els capítols de l'autor."""
    partes = []
    for i, c in enumerate(capitulos or []):
        texto = (c.get("contenido") or c.get("texto") or "").strip()
        if not texto:
            continue
        titulo = str(c.get("titulo") or "").strip()
        if re.match(r"(?i)^(cap[ií]tulo|cap[ií]tol|chapter)\b", titulo):
            encabezado = titulo
        elif titulo:
            encabezado = "Capítulo %d: %s" % (i + 1, titulo)
        else:
            encabezado = "Capítulo %d" % (i + 1)
        partes.append(encabezado + "\n" + texto)
    return "\n\n".join(partes)


def analizar_y_construir(capitulos, elementos=None, relaciones=None,
                         ediciones=None, idioma=None):
    """Executa els motors locals sobre els capítols i construeix el mapa.

    Amb memòria cau per empremta de les entrades (sense les edicions de
    l'autor, que s'apliquen després): reobrir el mapa no reanalitza.
    """
    capitulos = capitulos or []
    huella = hashlib.sha256(json.dumps(
        {"caps": [[c.get("titulo"), c.get("contenido") or c.get("texto")]
                  for c in capitulos],
         "els": elementos or [], "rels": relaciones or [],
         "idioma": idioma},
        ensure_ascii=False, sort_keys=True, default=str).encode("utf-8")
    ).hexdigest()
    if huella in _CACHE:
        mapa = copy.deepcopy(_CACHE[huella])
        if ediciones:
            aplicar_ediciones(mapa, ediciones)
        return mapa

    texto = _texto_para_analisis(capitulos)
    extraido, asesor, analisis = {}, {}, {}
    if texto.strip():
        import libro_completo
        universo, _estado, error = libro_completo.analizar_libro(
            texto, idioma=idioma)
        if not error and universo:
            extraido = universo
        import asesor_libro
        entidades = {"personajes": [], "lugares": [], "objetos": []}
        for el in elementos or []:
            clave = {"personaje": "personajes", "lugar": "lugares",
                     "objeto": "objetos"}.get(el.get("tipo"))
            if clave and el.get("nombre"):
                entidades[clave].append(el["nombre"])
        asesor = asesor_libro.analizar_libro(
            [{"id": c.get("id"), "titulo": c.get("titulo", ""),
              "texto": c.get("contenido") or c.get("texto") or ""}
             for c in capitulos],
            idioma=idioma, entidades=entidades)
        import analisis_texto
        resultado, motivo = analisis_texto.analizar_texto(
            texto, idioma=idioma)
        if not motivo and resultado:
            analisis = resultado
    mapa = construir_mapa(extraido=extraido, elementos=elementos,
                          relaciones=relaciones, capitulos=capitulos,
                          asesor=asesor, analisis=analisis)
    if len(_CACHE) >= _CACHE_MAX:
        _CACHE.pop(next(iter(_CACHE)))
    _CACHE[huella] = copy.deepcopy(mapa)
    if ediciones:
        aplicar_ediciones(mapa, ediciones)
    return mapa
