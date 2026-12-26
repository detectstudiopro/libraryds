# -*- coding: utf-8 -*-
"""Escritor — espacio de trabajo para escritores DENTRO de LibraryDS.

No es una aplicación independiente: este módulo solo añade la lógica de negocio
y se apoya en lo que LibraryDS ya tiene:

  · autenticación y sesión  → `auth.py` (cookie `lds_sesion`, roles)
  · almacenamiento atómico  → `auth._leer_json` / `auth._guardar_json`
  · bloqueo de concurrencia → `auth._lock` (no es reentrante: nunca se anida)
  · permisos de rutas       → `app._proteger` (las rutas nuevas no las salta)

Almacenes (JSON en LDS_DATOS, todos con el propietario dentro del registro):

  escritor_libros.json     {libros:    [{id, propietario, titulo, creado_ts, mod_ts}]}
  escritor_elementos.json  {elementos: [{id, libro, propietario, tipo, nombre,
                                         descripcion, notas, orden, creado_ts, mod_ts}]}
  escritor_relaciones.json {relaciones:[{id, libro, propietario, origen, destino,
                                         tipo, nota, creado_ts}]}
  escritor_manuscrito.json {partes:[…], capitulos:[…], notas:[…]}
  escritor_config.json     {privado: {usuario: bool}}   (modo privado total)

Regla de aislamiento: TODA consulta filtra por propietario Y por libro. El
identificador de libro que envía el navegador se comprueba contra el dueño.
"""

import json
import os
import secrets
import shutil
import time

import auth as lds_auth
import fichas
import importacion_escritor

# Tipos de elemento del Universo del libro (los seis acordados, ni uno más).
TIPOS_ELEMENTO = ("personaje", "lugar", "objeto", "evento")

# Alias aceptados al crear (plural y catalán, como se ven en la interfaz):
# se guardan siempre con el tipo canónico de arriba.
_ALIAS_TIPO = {
    "personaje": "personaje", "personajes": "personaje",
    "personatge": "personaje", "personatges": "personaje",
    "lugar": "lugar", "lugares": "lugar",
    "lloc": "lugar", "llocs": "lugar",
    "objeto": "objeto", "objetos": "objeto",
    "objecte": "objeto", "objectes": "objeto",
    "evento": "evento", "eventos": "evento",
    "esdeveniment": "evento", "esdeveniments": "evento",
    "cronologia": "evento", "cronología": "evento",
}


def normalizar_tipo(tipo):
    """Tipo canónico de elemento, o None si no es un tipo válido."""
    return _ALIAS_TIPO.get(str(tipo or "").strip().lower())
# El manuscrito se guarda en un único almacén con tres colecciones.

LIMITE_TEXTO = 400000        # ~un manuscrito extenso; límite técnico documentado

# --- planificacion (v3.19.0): estados de capitulo y escenas ---
ESTADOS_CAPITULO = ("pendiente", "en_desarrollo", "revisado", "terminado")
LIMITE_ESCENAS = 40          # escenas por capitulo
LIMITE_CAMPOS_ESCENA = 10    # campos por escena
LIMITE_NOMBRE = 120


# ──────────────────────────────────────────────────────────────
# Lectura/escritura con bloqueo (igual que el resto de LibraryDS)
# ──────────────────────────────────────────────────────────────

def _leer(nombre, defecto):
    return lds_auth._leer_json(nombre, defecto)


def _guardar(nombre, datos):
    lds_auth._guardar_json(nombre, datos, modo=0o600)


def _ahora():
    return time.time()


def _nuevo_id(prefijo):
    return prefijo + secrets.token_hex(8)


# ──────────────────────────────────────────────────────────────
# Modo privado total
# ──────────────────────────────────────────────────────────────

def modo_privado(usuario):
    """¿Está activo el modo privado total de este usuario?"""
    cfg = _leer("escritor_config.json", {"privado": {}})
    return bool(cfg.get("privado", {}).get(usuario))


def fijar_modo_privado(usuario, activo):
    """Activa o desactiva el modo privado total.Devuelve el estado final."""
    with lds_auth._lock:
        cfg = _leer("escritor_config.json", {"privado": {}})
        if not isinstance(cfg.get("privado"), dict):
            cfg["privado"] = {}
        if activo:
            cfg["privado"][usuario] = True
        else:
            cfg["privado"].pop(usuario, None)
        _guardar("escritor_config.json", cfg)
    return modo_privado(usuario)


def ia_permitida(usuario):
    """Punto ÚNICO de decisión para enviar contenido de Escritor a un motor IA.

    Si el modo privado total está activo, ninguna función IA de Escritor puede
    ejecutarse (el backend rechaza; no basta con ocultar botones).
    """
    return not modo_privado(usuario)


# ──────────────────────────────────────────────────────────────
# Libros (contexto común de los tres universos)
# ──────────────────────────────────────────────────────────────

def libros(usuario):
    """Libros del usuario, del más reciente al más antiguo."""
    return [l for l in _leer("escritor_libros.json", {"libros": []})["libros"]
            if l.get("propietario") == usuario]


def libro(usuario, libro_id):
    """Libro del usuario por id, o None (también si es de otro)."""
    for l in libros(usuario):
        if l.get("id") == libro_id:
            return l
    return None


def crear_libro(usuario, titulo):
    """Crea un libro para el usuario. (registro, motivo)"""
    titulo = str(titulo or "").strip()
    if not titulo:
        return None, "El libro necesita un título."
    if len(titulo) > LIMITE_NOMBRE:
        return None, "El título no puede pasar de %d caracteres." % LIMITE_NOMBRE
    if len(libros(usuario)) >= 50:
        return None, "Has alcanzado el máximo de libros (50)."
    with lds_auth._lock:
        datos = _leer("escritor_libros.json", {"libros": []})
        reg = {"id": _nuevo_id("lb_"), "propietario": usuario, "titulo": titulo,
               "creado_ts": _ahora(), "mod_ts": _ahora()}
        datos["libros"].append(reg)
        _guardar("escritor_libros.json", datos)
    return reg, None


def renombrar_libro(usuario, libro_id, titulo):
    titulo = str(titulo or "").strip()
    if not titulo:
        return False, "El libro necesita un título."
    if len(titulo) > LIMITE_NOMBRE:
        return False, "El título no puede pasar de %d caracteres." % LIMITE_NOMBRE
    with lds_auth._lock:
        datos = _leer("escritor_libros.json", {"libros": []})
        for l in datos["libros"]:
            if l.get("id") == libro_id and l.get("propietario") == usuario:
                l["titulo"] = titulo
                l["mod_ts"] = _ahora()
                _guardar("escritor_libros.json", datos)
                return True, None
    return False, "Ese libro no existe o no es tuyo."


def borrar_libro(usuario, libro_id):
    """Elimina un libro y su contenido. (ok, motivo)

    Borrado en cascada controlado: solo alcanza a los almacenes de Escritor y
    siempre filtrado por propietario y libro. No toca documentos ni nada más.
    """
    with lds_auth._lock:
        datos = _leer("escritor_libros.json", {"libros": []})
        antes = len(datos["libros"])
        datos["libros"] = [l for l in datos["libros"]
                           if not (l.get("id") == libro_id
                                   and l.get("propietario") == usuario)]
        if len(datos["libros"]) == antes:
            return False, "Ese libro no existe o no es tuyo."
        _guardar("escritor_libros.json", datos)
        for nombre, clave in (("escritor_elementos.json", "elementos"),
                              ("escritor_relaciones.json", "relaciones")):
            d = _leer(nombre, {clave: []})
            d[clave] = [x for x in d[clave]
                        if not (x.get("libro") == libro_id
                                and x.get("propietario") == usuario)]
            _guardar(nombre, d)
        man = _leer("escritor_manuscrito.json",
                    {"partes": [], "capitulos": [], "notas": []})
        for clave in ("partes", "capitulos", "notas"):
            man[clave] = [x for x in man.get(clave, [])
                          if not (x.get("libro") == libro_id
                                  and x.get("propietario") == usuario)]
        _guardar("escritor_manuscrito.json", man)
        imp = _leer("escritor_importaciones.json",
                    {"importaciones": [], "propuestas": []})
        for clave in ("importaciones", "propuestas"):
            imp[clave] = [x for x in imp.get(clave, [])
                          if not (x.get("libro") == libro_id
                                  and x.get("propietario") == usuario)]
        _guardar("escritor_importaciones.json", imp)
        mapa = _leer("escritor_mapa_universo.json", {"ediciones": []})
        mapa["ediciones"] = [x for x in mapa.get("ediciones", [])
                             if not (x.get("libro") == libro_id
                                     and x.get("propietario") == usuario)]
        _guardar("escritor_mapa_universo.json", mapa)
    return True, None


# ──────────────────────────────────────────────────────────────
# Universo del libro: elementos (personajes, lugares, objetos, cronología)
# ──────────────────────────────────────────────────────────────

def _t_valido(valor):
    """Posición en la línea temporal del relato: entero o None.

    NO se convierten referencias narrativas («hace tres años», «al amanecer») en
    fechas: eso inventaría precisión que el texto no tiene. El usuario coloca el
    acontecimiento donde corresponde; si no lo hace, se ordena por creación.
    """
    if valor in (None, "", "null"):
        return None
    try:
        return int(valor)
    except (TypeError, ValueError):
        return None


def _elementos(usuario, libro_id, tipo=None):
    """Elementos del libro. La cronología se ordena por su posición en la línea
    temporal (`t`); los que no la tienen quedan al final, por orden manual.
    Las demás categorías se ordenan por el orden que fije el usuario."""
    out = []
    for e in _leer("escritor_elementos.json", {"elementos": []})["elementos"]:
        if e.get("propietario") == usuario and e.get("libro") == libro_id:
            if tipo is None or e.get("tipo") == tipo:
                out.append(e)
    if tipo == "evento":
        # posición conocida primero (por t), después los sin posición (por orden)
        out.sort(key=lambda e: (e.get("t") is None, e.get("t") or 0,
                                e.get("orden", 0)))
    else:
        out.sort(key=lambda e: (e.get("orden", 0), e.get("creado_ts", 0)))
    return out


def linea_temporal(usuario, libro_id):
    """Cronología: acontecimientos en orden con su referencia temporal.

    Devuelve también si hay posiciones repetidas (dos acontecimientos en el mismo
    punto) para que la interfaz pueda avisar en vez de decidir en silencio.
    """
    evs = _elementos(usuario, libro_id, "evento")
    posiciones = {}
    for e in evs:
        if e.get("t") is not None:
            posiciones.setdefault(e["t"], []).append(e["nombre"])
    return {"eventos": evs,
            "repetidas": {k: v for k, v in posiciones.items() if len(v) > 1}}


def elemento(usuario, libro_id, elemento_id):
    for e in _elementos(usuario, libro_id):
        if e.get("id") == elemento_id:
            return e
    return None


def crear_elemento(usuario, libro_id, tipo, nombre, descripcion="", notas="",
                   cuando="", t=None, ficha=None, origen="manual",
                   pruebas=None):
    """Crea un elemento del universo. (registro, motivo)

    `ficha` (v3.19.0) son los campos estructurados de la biblia del libro
    (rasgos, personalidad, motivaciones…). Se validan con `fichas.limpiar`.
    """
    tipo = normalizar_tipo(tipo)
    if tipo not in TIPOS_ELEMENTO:
        return None, "Tipo de elemento no válido."
    if not libro(usuario, libro_id):
        return None, "Ese libro no existe o no es tuyo."
    nombre = str(nombre or "").strip()
    if not nombre:
        return None, "El elemento necesita un nombre."
    if len(nombre) > LIMITE_NOMBRE:
        return None, "El nombre no puede pasar de %d caracteres." % LIMITE_NOMBRE
    if len(str(descripcion or "")) > LIMITE_TEXTO or len(str(notas or "")) > LIMITE_TEXTO:
        return None, "El texto es demasiado largo."
    hermanos = _elementos(usuario, libro_id, tipo)
    if any(h.get("nombre", "").lower() == nombre.lower() for h in hermanos):
        return None, "Ya existe %s con ese nombre en este libro." % tipo.capitalize()
    ficha_limpia, error_ficha = fichas.limpiar(ficha, tipo)
    if error_ficha:
        return None, error_ficha
    with lds_auth._lock:
        datos = _leer("escritor_elementos.json", {"elementos": []})
        reg = {"id": _nuevo_id("el_"), "libro": libro_id, "propietario": usuario,
               "tipo": tipo, "nombre": nombre,
               "descripcion": str(descripcion or "").strip(),
               "notas": str(notas or "").strip(),
               "cuando": str(cuando or "").strip(),
               "t": _t_valido(t),
               "orden": len(hermanos), "creado_ts": _ahora(), "mod_ts": _ahora(),
               "ficha": ficha_limpia or {},
               "origen": str(origen or "manual")[:40],
               "pruebas": pruebas if isinstance(pruebas, list) else []}
        datos["elementos"].append(reg)
        _guardar("escritor_elementos.json", datos)
    return reg, None


def editar_elemento(usuario, libro_id, elemento_id, **campos):
    """Edita un elemento. (ok, motivo) — solo los campos enviados."""
    with lds_auth._lock:
        datos = _leer("escritor_elementos.json", {"elementos": []})
        for e in datos["elementos"]:
            if (e.get("id") == elemento_id and e.get("propietario") == usuario
                    and e.get("libro") == libro_id):
                if "nombre" in campos:
                    nombre = str(campos["nombre"] or "").strip()
                    if not nombre:
                        return False, "El elemento necesita un nombre."
                    if len(nombre) > LIMITE_NOMBRE:
                        return False, ("El nombre no puede pasar de %d caracteres."
                                     % LIMITE_NOMBRE)
                    for h in datos["elementos"]:
                        if (h is not e and h.get("libro") == libro_id
                                and h.get("tipo") == e.get("tipo")
                                and h.get("nombre", "").lower() == nombre.lower()):
                            return False, ("Ya existe %s con ese nombre en este "
                                           "libro." % e.get("tipo", "").capitalize())
                    e["nombre"] = nombre
                for campo in ("descripcion", "notas", "cuando"):
                    if campo in campos and len(str(campos[campo] or "")) <= LIMITE_TEXTO:
                        e[campo] = str(campos[campo] or "").strip()
                if "t" in campos:
                    e["t"] = _t_valido(campos["t"])
                if "ficha" in campos:
                    ficha_limpia, error_ficha = fichas.limpiar(
                        campos["ficha"], e.get("tipo"))
                    if error_ficha:
                        return False, error_ficha
                    e["ficha"] = ficha_limpia or {}
                if any(c in campos for c in
                       ("nombre", "descripcion", "notas", "cuando", "ficha")):
                    # Lo que toca el autor manda sobre cualquier reanálisis.
                    e["origen"] = "manual"
                e["mod_ts"] = _ahora()
                _guardar("escritor_elementos.json", datos)
                return True, None
    return False, "Ese elemento no existe o no es tuyo."


def borrar_elemento(usuario, libro_id, elemento_id):
    """Elimina un elemento y las relaciones que apuntan a él. (ok, motivo)"""
    with lds_auth._lock:
        datos = _leer("escritor_elementos.json", {"elementos": []})
        antes = len(datos["elementos"])
        datos["elementos"] = [e for e in datos["elementos"]
                              if not (e.get("id") == elemento_id
                                      and e.get("propietario") == usuario
                                      and e.get("libro") == libro_id)]
        if len(datos["elementos"]) == antes:
            return False, "Ese elemento no existe o no es tuyo."
        _guardar("escritor_elementos.json", datos)
        # integridad: las relaciones que lo usaban dejan de tener sentido
        rel = _leer("escritor_relaciones.json", {"relaciones": []})
        rel["relaciones"] = [r for r in rel["relaciones"]
                             if r.get("origen") != elemento_id
                             and r.get("destino") != elemento_id]
        _guardar("escritor_relaciones.json", rel)
    return True, None


def ordenar_elementos(usuario, libro_id, tipo, ids):
    """Reordena los elementos de un tipo. (ok, motivo)"""
    tipo = normalizar_tipo(tipo) or tipo
    if not isinstance(ids, list):
        return False, "Orden no válido."
    with lds_auth._lock:
        datos = _leer("escritor_elementos.json", {"elementos": []})
        mios = {e["id"]: e for e in datos["elementos"]
                if e.get("propietario") == usuario and e.get("libro") == libro_id
                and e.get("tipo") == tipo}
        if sorted(ids) != sorted(mios.keys()):
            return False, "La lista de elementos no corresponde a este libro."
        for pos, eid in enumerate(ids):
            mios[eid]["orden"] = pos
        _guardar("escritor_elementos.json", datos)
    return True, None


# ──────────────────────────────────────────────────────────────
# Universo del libro: relaciones (sencillas y consultables)
# ──────────────────────────────────────────────────────────────

def relaciones(usuario, libro_id):
    return [r for r in _leer("escritor_relaciones.json",
                             {"relaciones": []})["relaciones"]
            if r.get("propietario") == usuario and r.get("libro") == libro_id]


def crear_relacion(usuario, libro_id, origen, destino, tipo="", nota=""):
    if origen == destino:
        return None, "Un elemento no puede relacionarse consigo mismo."
    elementos = {e["id"] for e in _elementos(usuario, libro_id)}
    if origen not in elementos or destino not in elementos:
        return None, "Solo se pueden relacionar elementos de este libro."
    for r in relaciones(usuario, libro_id):
        if {r.get("origen"), r.get("destino")} == {origen, destino}:
            return None, "Esos elementos ya están relacionados."
    with lds_auth._lock:
        datos = _leer("escritor_relaciones.json", {"relaciones": []})
        reg = {"id": _nuevo_id("rl_"), "libro": libro_id, "propietario": usuario,
               "origen": origen, "destino": destino,
               "tipo": str(tipo or "").strip()[:LIMITE_NOMBRE],
               "nota": str(nota or "").strip()[:LIMITE_TEXTO],
               "creado_ts": _ahora()}
        datos["relaciones"].append(reg)
        _guardar("escritor_relaciones.json", datos)
    return reg, None


def editar_relacion(usuario, libro_id, relacion_id, tipo=None, nota=None,
                    origen=None, destino=None):
    """Modifica una relación. (ok, motivo)

    Si se cambian los elementos, se comprueba que sigan siendo de este libro y
    que no exista ya otra relación equivalente (sin duplicar).
    """
    with lds_auth._lock:
        datos = _leer("escritor_relaciones.json", {"relaciones": []})
        for r in datos["relaciones"]:
            if (r.get("id") == relacion_id and r.get("propietario") == usuario
                    and r.get("libro") == libro_id):
                if origen is not None or destino is not None:
                    o = origen if origen is not None else r["origen"]
                    d = destino if destino is not None else r["destino"]
                    if o == d:
                        return False, "Un elemento no puede relacionarse consigo mismo."
                    del_libro = {e["id"] for e in _elementos(usuario, libro_id)}
                    if o not in del_libro or d not in del_libro:
                        return False, "Solo se pueden relacionar elementos de este libro."
                    for otra in datos["relaciones"]:
                        if (otra is not r and otra.get("libro") == libro_id
                                and {otra.get("origen"), otra.get("destino")} == {o, d}):
                            return False, "Esos elementos ya están relacionados."
                    r["origen"], r["destino"] = o, d
                if tipo is not None:
                    r["tipo"] = str(tipo or "").strip()[:LIMITE_NOMBRE]
                if nota is not None:
                    r["nota"] = str(nota or "").strip()[:LIMITE_TEXTO]
                r["mod_ts"] = _ahora()
                _guardar("escritor_relaciones.json", datos)
                return True, None
    return False, "Esa relación no existe o no es tuya."


def borrar_relacion(usuario, libro_id, relacion_id):
    with lds_auth._lock:
        datos = _leer("escritor_relaciones.json", {"relaciones": []})
        antes = len(datos["relaciones"])
        datos["relaciones"] = [r for r in datos["relaciones"]
                               if not (r.get("id") == relacion_id
                                       and r.get("propietario") == usuario
                                       and r.get("libro") == libro_id)]
        if len(datos["relaciones"]) == antes:
            return False, "Esa relación no existe o no es tuya."
        _guardar("escritor_relaciones.json", datos)
    return True, None


# ──────────────────────────────────────────────────────────────
# Documentación del libro — REUTILIZA el almacén de LibraryDS
# --------------------------------------------------------------
# Los ficheros se guardan en el mismo directorio que usa LibraryDS
# (`UPLOAD_FOLDER`, vía `app.config`), con nombre único por uuid, y se sirven
# por una ruta propia que comprueba propietario y libro. No se crea un sistema
# de ficheros paralelo: solo el registro (quién, a qué libro, a qué elemento)
# vive en `escritor_documentos.json`, porque el registro en memoria de
# LibraryDS se pierde al reiniciar.
# ──────────────────────────────────────────────────────────────

LIMITE_DOC_MB = 32


def _dir_docs():
    """Directorio de documentos de LibraryDS (el mismo que usan sus subidas)."""
    try:
        import app as _app                      # ya importado en el proceso
        ruta = _app.config.get("UPLOAD_FOLDER")
        if ruta:
            os.makedirs(ruta, exist_ok=True)
            return ruta
    except Exception:
        pass
    ruta = os.path.join(os.environ.get("LDS_DATOS")
                        or os.path.dirname(os.path.abspath(__file__)),
                        "uploads")
    os.makedirs(ruta, exist_ok=True)
    return ruta


def _docs_registro():
    return _leer("escritor_documentos.json", {"documentos": []})


def documentos(usuario, libro_id, elemento_id=None):
    out = [d for d in _docs_registro()["documentos"]
           if d.get("propietario") == usuario and d.get("libro") == libro_id]
    if elemento_id is not None:
        out = [d for d in out if d.get("elemento") == elemento_id]
    out.sort(key=lambda d: d.get("ts", 0), reverse=True)
    return out


def documento(usuario, libro_id, doc_id):
    for d in documentos(usuario, libro_id):
        if d.get("id") == doc_id:
            return d
    return None


def guardar_documento(usuario, libro_id, archivo, elemento_id=None):
    """Guarda un fichero de documentación. (registro, motivo)

    `archivo` es un fichero de Flask (`request.files`). El nombre en disco es
    único; el original se conserva para mostrarlo.
    """
    if not libro(usuario, libro_id):
        return None, "Ese libro no existe o no es tuyo."
    if archivo is None or not getattr(archivo, "filename", ""):
        return None, "No se ha seleccionado ningún archivo."
    if elemento_id and not elemento(usuario, libro_id, elemento_id):
        return None, "Ese elemento no existe en este libro."
    nombre = str(archivo.filename)
    from werkzeug.utils import secure_filename
    base = secure_filename(nombre) or "documento"
    if "." not in base:
        return None, "El archivo no tiene extensión."
    import uuid
    disco = "%s_%s" % (uuid.uuid4().hex[:12], base)
    ruta = os.path.join(_dir_docs(), disco)
    tam = 0
    try:
        archivo.save(ruta)
        tam = os.path.getsize(ruta)
    except Exception:
        try:
            os.remove(ruta)
        except OSError:
            pass
        return None, "No se ha podido guardar el archivo."
    if tam == 0:
        try:
            os.remove(ruta)
        except OSError:
            pass
        return None, "El archivo está vacío."
    if tam > LIMITE_DOC_MB * 1024 * 1024:
        try:
            os.remove(ruta)
        except OSError:
            pass
        return None, ("El archivo supera los %d MB." % LIMITE_DOC_MB)
    with lds_auth._lock:
        datos = _docs_registro()
        reg = {"id": _nuevo_id("dc_"), "libro": libro_id, "propietario": usuario,
               "elemento": elemento_id or None, "original": nombre,
               "disco": disco, "bytes": tam,
               "extension": base.rsplit(".", 1)[1].lower()[:10],
               "ts": _ahora()}
        datos["documentos"].append(reg)
        _guardar("escritor_documentos.json", datos)
    return reg, None


def ruta_documento(usuario, libro_id, doc_id):
    """Ruta en disco del documento, o None si no es del usuario."""
    d = documento(usuario, libro_id, doc_id)
    if not d:
        return None
    return os.path.join(_dir_docs(), d.get("disco", ""))


def borrar_documento(usuario, libro_id, doc_id):
    """Elimina el registro y el fichero. (ok, motivo)"""
    with lds_auth._lock:
        datos = _docs_registro()
        reg = next((d for d in datos["documentos"]
                    if d.get("id") == doc_id
                    and d.get("propietario") == usuario
                    and d.get("libro") == libro_id), None)
        if not reg:
            return False, "Ese documento no existe o no es tuyo."
        datos["documentos"] = [d for d in datos["documentos"] if d is not reg]
        _guardar("escritor_documentos.json", datos)
        try:
            os.remove(os.path.join(_dir_docs(), reg.get("disco", "")))
        except OSError:
            pass
    return True, None


def asociar_documento(usuario, libro_id, doc_id, elemento_id):
    """Asocia (o desasocia, con elemento_id vacío) un documento a un elemento."""
    if elemento_id and not elemento(usuario, libro_id, elemento_id):
        return False, "Ese elemento no existe en este libro."
    with lds_auth._lock:
        datos = _docs_registro()
        for d in datos["documentos"]:
            if (d.get("id") == doc_id and d.get("propietario") == usuario
                    and d.get("libro") == libro_id):
                d["elemento"] = elemento_id or None
                _guardar("escritor_documentos.json", datos)
                return True, None
    return False, "Ese documento no existe o no es tuyo."


# ──────────────────────────────────────────────────────────────
# Búsqueda básica DENTRO de un libro (nunca entre libros ni usuarios)
# ──────────────────────────────────────────────────────────────

def buscar(usuario, libro_id, texto, limite=30):
    """Busca por nombre y contenido en el universo y el manuscrito.

    Devuelve resultados con el contexto necesario (en qué elemento o capítulo
    aparece) y un fragmento alrededor de la coincidencia. Si no hay texto, no
    inventa resultados.
    """
    q = str(texto or "").strip().lower()
    if not q or not libro(usuario, libro_id):
        return {"elementos": [], "capitulos": [], "notas": [], "documentos": [],
                "total": 0}
    if len(q) > 80:
        q = q[:80]

    def frag(campo):
        c = str(campo or "")
        i = c.lower().find(q)
        if i < 0:
            return ""
        a, b = max(0, i - 40), min(len(c), i + len(q) + 40)
        return ("…" if a else "") + c[a:b] + ("…" if b < len(c) else "")

    res = {"elementos": [], "capitulos": [], "notas": [], "documentos": [],
           "total": 0}
    for e in _elementos(usuario, libro_id):
        if (q in str(e.get("nombre", "")).lower()
                or q in str(e.get("descripcion", "")).lower()
                or q in str(e.get("notas", "")).lower()
                or q in str(e.get("cuando", "")).lower()):
            copia = dict(e)
            copia["fragmento"] = (frag(e.get("nombre")) or frag(e.get("descripcion"))
                                  or frag(e.get("notas")) or frag(e.get("cuando")))
            res["elementos"].append(copia)
    for c in capitulos(usuario, libro_id):
        if (q in str(c.get("titulo", "")).lower()
                or q in str(c.get("contenido", "")).lower()):
            copia = dict(c)
            copia["fragmento"] = frag(c.get("titulo")) or frag(c.get("contenido"))
            copia.pop("versiones", None)      # no hace falta en los resultados
            res["capitulos"].append(copia)
    for n in notas(usuario, libro_id):
        if q in str(n.get("texto", "")).lower():
            copia = dict(n)
            copia["fragmento"] = frag(n.get("texto"))
            res["notas"].append(copia)
    for d in documentos(usuario, libro_id):
        if (q in str(d.get("nombre", "")).lower()
                or q in str(d.get("original", "")).lower()):
            res["documentos"].append(d)
    res["total"] = (len(res["elementos"]) + len(res["capitulos"])
                    + len(res["notas"]) + len(res["documentos"]))
    for clave in ("elementos", "capitulos", "notas", "documentos"):
        res[clave] = res[clave][:limite]
    return res


# ──────────────────────────────────────────────────────────────
# Universo Manuscrito: partes, capítulos, notas y versiones
# ──────────────────────────────────────────────────────────────

def _manuscrito():
    return _leer("escritor_manuscrito.json",
                 {"partes": [], "capitulos": [], "notas": []})


def _mios(datos, clave, usuario, libro_id):
    return [x for x in datos.get(clave, [])
            if x.get("propietario") == usuario and x.get("libro") == libro_id]


def partes(usuario, libro_id):
    out = _mios(_manuscrito(), "partes", usuario, libro_id)
    out.sort(key=lambda p: p.get("orden", 0))
    return out


def ordenar_partes(usuario, libro_id, ids):
    """Reordena las partes. (ok, motivo)"""
    if not isinstance(ids, list):
        return False, "Orden no válido."
    with lds_auth._lock:
        man = _manuscrito()
        mios = {p["id"]: p for p in man.get("partes", [])
                if p.get("propietario") == usuario and p.get("libro") == libro_id}
        if sorted(ids) != sorted(mios.keys()):
            return False, "La lista de partes no corresponde a este libro."
        for pos, pid in enumerate(ids):
            mios[pid]["orden"] = pos
        _guardar("escritor_manuscrito.json", man)
    return True, None


def capitulos(usuario, libro_id):
    out = _mios(_manuscrito(), "capitulos", usuario, libro_id)
    out.sort(key=lambda c: c.get("orden", 0))
    return out


def notas(usuario, libro_id):
    out = _mios(_manuscrito(), "notas", usuario, libro_id)
    out.sort(key=lambda n: n.get("mod_ts", 0), reverse=True)
    return out


def crear_parte(usuario, libro_id, titulo):
    if not libro(usuario, libro_id):
        return None, "Ese libro no existe o no es tuyo."
    titulo = str(titulo or "").strip()
    if not titulo:
        return None, "La parte necesita un título."
    if len(titulo) > LIMITE_NOMBRE:
        return None, "El título no puede pasar de %d caracteres." % LIMITE_NOMBRE
    with lds_auth._lock:
        man = _manuscrito()
        n = len(_mios(man, "partes", usuario, libro_id))
        reg = {"id": _nuevo_id("pt_"), "libro": libro_id, "propietario": usuario,
               "titulo": titulo, "orden": n, "creado_ts": _ahora(),
               "mod_ts": _ahora()}
        man.setdefault("partes", []).append(reg)
        _guardar("escritor_manuscrito.json", man)
    return reg, None


def editar_parte(usuario, libro_id, parte_id, titulo=None):
    with lds_auth._lock:
        man = _manuscrito()
        for p in man.get("partes", []):
            if (p.get("id") == parte_id and p.get("propietario") == usuario
                    and p.get("libro") == libro_id):
                if titulo is not None:
                    titulo = str(titulo or "").strip()
                    if not titulo:
                        return False, "La parte necesita un título."
                    if len(titulo) > LIMITE_NOMBRE:
                        return False, ("El título no puede pasar de %d caracteres."
                                     % LIMITE_NOMBRE)
                    p["titulo"] = titulo
                p["mod_ts"] = _ahora()
                _guardar("escritor_manuscrito.json", man)
                return True, None
    return False, "Esa parte no existe o no es tuya."


def borrar_parte(usuario, libro_id, parte_id, mover_capitulos=True):
    """Elimina una parte. Los capítulos que contiene NO se borran: pasan a
    quedar sin parte (mover_capitulos=True) para no destruir texto. (ok, motivo)"""
    with lds_auth._lock:
        man = _manuscrito()
        antes = len(man.get("partes", []))
        man["partes"] = [p for p in man.get("partes", [])
                         if not (p.get("id") == parte_id
                                 and p.get("propietario") == usuario
                                 and p.get("libro") == libro_id)]
        if len(man["partes"]) == antes:
            return False, "Esa parte no existe o no es tuya."
        if mover_capitulos:
            for c in man.get("capitulos", []):
                if (c.get("parte") == parte_id
                        and c.get("propietario") == usuario):
                    c["parte"] = None
        _guardar("escritor_manuscrito.json", man)
    return True, None


def escenas_validas(escenas):
    """¿La lista de escenas es admisible? (ok, motivo)"""
    if escenas is None:
        return [], None
    if not isinstance(escenas, list):
        return None, "Las escenas deben ser una lista."
    if len(escenas) > LIMITE_ESCENAS:
        return None, "Demasiadas escenas para un capítulo."
    salida = []
    for e in escenas:
        if not isinstance(e, dict):
            return None, "Cada escena debe ser un objeto."
        limpia = {}
        for campo in ("titulo", "objetivo", "resumen", "personajes",
                      "lugares", "eventos", "personajes_nombres",
                      "lugares_nombres"):
            if campo not in e:
                continue
            v = e[campo]
            if campo in ("personajes", "lugares", "eventos",
                         "personajes_nombres", "lugares_nombres"):
                if not isinstance(v, list) or len(v) > LIMITE_IDS:
                    return None, "Asociaciones de escena no válidas."
                v = [str(x)[:120] for x in v if isinstance(x, str)]
            else:
                v = str(v or "").strip()[:LIMITE_CADENA]
            if v:
                limpia[campo] = v
        if not limpia:
            continue
        if isinstance(e.get("id"), str) and e["id"].startswith("sc_"):
            limpia["id"] = e["id"][:40]
        else:
            limpia["id"] = _nuevo_id("sc_")
        if isinstance(e.get("origen"), str):
            limpia["origen"] = e["origen"][:40]
        if isinstance(e.get("inicio"), int) and isinstance(e.get("fin"), int):
            limpia["inicio"] = e["inicio"]
            limpia["fin"] = e["fin"]
        if isinstance(e.get("pruebas"), list):
            pruebas = []
            for prueba in e["pruebas"][:5]:
                if not isinstance(prueba, dict):
                    continue
                if (isinstance(prueba.get("inicio"), int)
                        and isinstance(prueba.get("fin"), int)
                        and isinstance(prueba.get("fragmento"), str)):
                    pruebas.append({
                        "inicio": prueba["inicio"],
                        "fin": prueba["fin"],
                        "fragmento": prueba["fragmento"][:1000],
                        "huella": str(prueba.get("huella") or "")[:40],
                    })
            if pruebas:
                limpia["pruebas"] = pruebas
        salida.append(limpia)
    return salida, None


def estado_valido(estado):
    if estado is None or estado == "":
        return "pendiente"
    return estado if estado in ESTADOS_CAPITULO else None


def crear_capitulo(usuario, libro_id, titulo, parte=None, estado=None,
                   escenas=None):
    if not libro(usuario, libro_id):
        return None, "Ese libro no existe o no es tuyo."
    titulo = str(titulo or "").strip()
    if not titulo:
        return None, "El capítulo necesita un título."
    if len(titulo) > LIMITE_NOMBRE:
        return None, "El título no puede pasar de %d caracteres." % LIMITE_NOMBRE
    if parte and not any(p.get("id") == parte
                         for p in partes(usuario, libro_id)):
        return None, "Esa parte no existe en este libro."
    escenas_limpias, error_esc = escenas_validas(escenas)
    if error_esc:
        return None, error_esc
    est = estado_valido(estado)
    if est is None:
        return None, "Estado de capítulo no válido."
    with lds_auth._lock:
        man = _manuscrito()
        n = len(_mios(man, "capitulos", usuario, libro_id))
        reg = {"id": _nuevo_id("cp_"), "libro": libro_id, "propietario": usuario,
               "parte": parte or None, "titulo": titulo, "contenido": "",
               "orden": n, "versiones": [], "creado_ts": _ahora(),
               "estado": est, "escenas": escenas_limpias,
               "mod_ts": _ahora()}
        man.setdefault("capitulos", []).append(reg)
        _guardar("escritor_manuscrito.json", man)
    return reg, None


def capitulo(usuario, libro_id, capitulo_id):
    for c in capitulos(usuario, libro_id):
        if c.get("id") == capitulo_id:
            return c
    return None


def editar_capitulo(usuario, libro_id, capitulo_id, titulo=None, contenido=None,
                    parte=None, estado=None, escenas=None):
    """Edita título/contenido/parte. El contenido vacío NO sobrescribe uno
    existente salvo que se envíe explícitamente `contenido=""` con vaciar=True."""
    with lds_auth._lock:
        man = _manuscrito()
        for c in man.get("capitulos", []):
            if (c.get("id") == capitulo_id and c.get("propietario") == usuario
                    and c.get("libro") == libro_id):
                if titulo is not None:
                    titulo = str(titulo or "").strip()
                    if not titulo:
                        return False, "El capítulo necesita un título."
                    if len(titulo) > LIMITE_NOMBRE:
                        return False, ("El título no puede pasar de %d caracteres."
                                     % LIMITE_NOMBRE)
                    c["titulo"] = titulo
                if contenido is not None:
                    if len(contenido) > LIMITE_TEXTO:
                        return False, ("El capítulo es demasiado largo (límite %d "
                                     "caracteres)." % LIMITE_TEXTO)
                    c["contenido"] = contenido
                if parte is not None:
                    if parte and not any(p.get("id") == parte
                                         for p in _mios(man, "partes", usuario,
                                                        libro_id)):
                        return False, "Esa parte no existe en este libro."
                    c["parte"] = parte or None
                if estado is not None:
                    est = estado_valido(estado)
                    if est is None:
                        return False, "Estado de capítulo no válido."
                    c["estado"] = est
                if escenas is not None:
                    escenas_limpias, error_esc = escenas_validas(escenas)
                    if error_esc:
                        return False, error_esc
                    c["escenas"] = escenas_limpias
                c["mod_ts"] = _ahora()
                _guardar("escritor_manuscrito.json", man)
                return True, None
    return False, "Ese capítulo no existe o no es tuyo."


def borrar_capitulo(usuario, libro_id, capitulo_id):
    with lds_auth._lock:
        man = _manuscrito()
        antes = len(man.get("capitulos", []))
        man["capitulos"] = [c for c in man.get("capitulos", [])
                            if not (c.get("id") == capitulo_id
                                    and c.get("propietario") == usuario
                                    and c.get("libro") == libro_id)]
        if len(man["capitulos"]) == antes:
            return False, "Ese capítulo no existe o no es tuyo."
        _guardar("escritor_manuscrito.json", man)
    return True, None


def ordenar_capitulos(usuario, libro_id, ids):
    if not isinstance(ids, list):
        return False, "Orden no válido."
    with lds_auth._lock:
        man = _manuscrito()
        mios = {c["id"]: c for c in man.get("capitulos", [])
                if c.get("propietario") == usuario and c.get("libro") == libro_id}
        if sorted(ids) != sorted(mios.keys()):
            return False, "La lista de capítulos no corresponde a este libro."
        for pos, cid in enumerate(ids):
            mios[cid]["orden"] = pos
        _guardar("escritor_manuscrito.json", man)
    return True, None


def crear_nota(usuario, libro_id, texto, capitulo_id=None, parte_id=None):
    texto = str(texto or "").strip()
    if not texto:
        return None, "La nota no puede estar vacía."
    if len(texto) > LIMITE_TEXTO:
        return None, "La nota es demasiado larga."
    if capitulo_id and not capitulo(usuario, libro_id, capitulo_id):
        return None, "Ese capítulo no existe en este libro."
    with lds_auth._lock:
        man = _manuscrito()
        reg = {"id": _nuevo_id("nt_"), "libro": libro_id, "propietario": usuario,
               "texto": texto, "capitulo": capitulo_id or None,
               "parte": parte_id or None, "creado_ts": _ahora(),
               "mod_ts": _ahora()}
        man.setdefault("notas", []).append(reg)
        _guardar("escritor_manuscrito.json", man)
    return reg, None


AUSENTE = object()  # marcador: la clave no se ha enviado (no se toca)


def editar_nota(usuario, libro_id, nota_id, texto, capitulo_id=AUSENTE, parte_id=AUSENTE):
    texto = str(texto or "").strip()
    if not texto:
        return False, "La nota no puede estar vacía."
    if capitulo_id not in (AUSENTE, None) and not capitulo(usuario, libro_id, capitulo_id):
        return False, "Ese capítulo no existe en este libro."
    if parte_id not in (AUSENTE, None) and not any(
            p.get("id") == parte_id for p in partes(usuario, libro_id)):
        return False, "Esa parte no existe en este libro."
    with lds_auth._lock:
        man = _manuscrito()
        for n in man.get("notas", []):
            if (n.get("id") == nota_id and n.get("propietario") == usuario
                    and n.get("libro") == libro_id):
                if len(texto) > LIMITE_TEXTO:
                    return False, "La nota es demasiado larga."
                n["texto"] = texto
                if capitulo_id is not AUSENTE:
                    n["capitulo"] = capitulo_id or None
                if parte_id is not AUSENTE:
                    n["parte"] = parte_id or None
                n["mod_ts"] = _ahora()
                _guardar("escritor_manuscrito.json", man)
                return True, None
    return False, "Esa nota no existe o no es tuya."


def borrar_nota(usuario, libro_id, nota_id):
    with lds_auth._lock:
        man = _manuscrito()
        antes = len(man.get("notas", []))
        man["notas"] = [n for n in man.get("notas", [])
                        if not (n.get("id") == nota_id
                                and n.get("propietario") == usuario
                                and n.get("libro") == libro_id)]
        if len(man["notas"]) == antes:
            return False, "Esa nota no existe o no es tuya."
        _guardar("escritor_manuscrito.json", man)
    return True, None


# ──────────────────────────────────────────────────────────────
# Versiones: copia REAL del contenido, no una etiqueta
# ──────────────────────────────────────────────────────────────

MAX_VERSIONES = 20


def crear_version(usuario, libro_id, capitulo_id, etiqueta=""):
    """Guarda una copia del contenido actual. (registro, motivo)"""
    with lds_auth._lock:
        man = _manuscrito()
        for c in man.get("capitulos", []):
            if (c.get("id") == capitulo_id and c.get("propietario") == usuario
                    and c.get("libro") == libro_id):
                version = {"id": _nuevo_id("vr_"), "ts": _ahora(),
                           "etiqueta": str(etiqueta or "").strip()[:LIMITE_NOMBRE],
                           "contenido": c.get("contenido", "")}
                c.setdefault("versiones", []).insert(0, version)
                c["versiones"] = c["versiones"][:MAX_VERSIONES]
                _guardar("escritor_manuscrito.json", man)
                return version, None
    return None, "Ese capítulo no existe o no es tuyo."


def versiones(usuario, libro_id, capitulo_id):
    c = capitulo(usuario, libro_id, capitulo_id)
    if not c:
        return []
    return c.get("versiones", [])


def recuperar_version(usuario, libro_id, capitulo_id, version_id):
    """Restaura una versión. (ok, motivo)

    Antes de sobrescribir, guarda el estado actual como versión automática: así
    recuperar nunca destruye el contenido que había justo antes.
    """
    with lds_auth._lock:
        man = _manuscrito()
        for c in man.get("capitulos", []):
            if (c.get("id") == capitulo_id and c.get("propietario") == usuario
                    and c.get("libro") == libro_id):
                version = next((v for v in c.get("versiones", [])
                                if v.get("id") == version_id), None)
                if not version:
                    return False, "Esa versión no existe."
                actual = c.get("contenido", "")
                if actual and actual != version.get("contenido", ""):
                    c.setdefault("versiones", []).insert(0, {
                        "id": _nuevo_id("vr_"), "ts": _ahora(),
                        "etiqueta": "antes de recuperar",
                        "contenido": actual})
                    c["versiones"] = c["versiones"][:MAX_VERSIONES]
                c["contenido"] = version.get("contenido", "")
                c["mod_ts"] = _ahora()
                _guardar("escritor_manuscrito.json", man)
                return True, None
    return False, "Ese capítulo no existe o no es tuyo."


# ──────────────────────────────────────────────────────────────
# Importación local de un capítulo y propuestas con pruebas (llesca 1)
# ──────────────────────────────────────────────────────────────

def _datos_importaciones():
    datos = _leer("escritor_importaciones.json",
                  {"importaciones": [], "propuestas": []})
    if not isinstance(datos, dict):
        datos = {"importaciones": [], "propuestas": []}
    datos.setdefault("importaciones", [])
    datos.setdefault("propuestas", [])
    return datos


def importaciones(usuario, libro_id):
    if not libro(usuario, libro_id):
        return None
    datos = _datos_importaciones()
    return {
        "importaciones": [
            x for x in datos["importaciones"]
            if x.get("propietario") == usuario and x.get("libro") == libro_id
        ],
        "propuestas": [
            x for x in datos["propuestas"]
            if x.get("propietario") == usuario and x.get("libro") == libro_id
        ],
    }


def crear_importacion_capitulo(usuario, libro_id, titulo, texto, idioma=None):
    """Importa un capítulo y guarda propuestas locales con pruebas.

    No envía texto fuera y no crea personajes/lugares/escenas hasta que el
    autor acepta cada propuesta. El capítulo sí queda en el manuscrito,
    porque es el texto que el autor acaba de importar.
    """
    if not libro(usuario, libro_id):
        return None, "Ese libro no existe o no es tuyo."
    titulo = str(titulo or "").strip()
    if not titulo:
        return None, "El capítulo necesita un título."
    if len(titulo) > LIMITE_NOMBRE:
        return None, "El título no puede pasar de %d caracteres." % LIMITE_NOMBRE
    texto = str(texto or "")
    analisis, error = importacion_escritor.analizar_capitulo(texto, idioma)
    if error:
        return None, error

    existentes = importaciones(usuario, libro_id)["importaciones"]
    if any(x.get("huella") == analisis["huella"] for x in existentes):
        return None, "Ese capítulo ya se había importado en este libro."

    capitulo_reg, error = crear_capitulo(usuario, libro_id, titulo)
    if error:
        return None, error
    ok, error = editar_capitulo(
        usuario, libro_id, capitulo_reg["id"], contenido=texto)
    if not ok:
        borrar_capitulo(usuario, libro_id, capitulo_reg["id"])
        return None, error

    importacion = {
        "id": _nuevo_id("im_"),
        "propietario": usuario,
        "libro": libro_id,
        "capitulo": capitulo_reg["id"],
        "titulo": titulo,
        "idioma": analisis["idioma"],
        "idioma_detectado": analisis["idioma_detectado"],
        "confianza_idioma": analisis["confianza_idioma"],
        "palabras": analisis["palabras"],
        "caracteres": analisis["caracteres"],
        "parrafos": analisis["parrafos"],
        "huella": analisis["huella"],
        "motor": analisis["motor"],
        "voz_tiempo": analisis["voz_tiempo"],
        "rechazadas_sin_prueba": analisis["rechazadas_sin_prueba"],
        "estado": "completada",
        "creado_ts": _ahora(),
    }
    propuestas = []
    for p in analisis["propuestas"]:
        propuestas.append({
            "id": _nuevo_id("pr_"),
            "propietario": usuario,
            "libro": libro_id,
            "importacion": importacion["id"],
            "capitulo": capitulo_reg["id"],
            "tipo": p["tipo"],
            "datos": p["datos"],
            "pruebas": p["pruebas"],
            "confianza": p["confianza"],
            "origen": p["origen"],
            "certeza": p["certeza"],
            "estado": "pendiente",
            "editada": False,
            "resultado_id": None,
            "creado_ts": _ahora(),
            "mod_ts": _ahora(),
        })

    with lds_auth._lock:
        datos = _datos_importaciones()
        if any(x.get("propietario") == usuario
               and x.get("libro") == libro_id
               and x.get("huella") == analisis["huella"]
               for x in datos["importaciones"]):
            duplicada = True
        else:
            duplicada = False
            datos["importaciones"].append(importacion)
            datos["propuestas"].extend(propuestas)
            _guardar("escritor_importaciones.json", datos)
    if duplicada:
        borrar_capitulo(usuario, libro_id, capitulo_reg["id"])
        return None, "Ese capítulo ya se había importado en este libro."
    return {"importacion": importacion, "propuestas": propuestas}, None


def _propuesta(usuario, libro_id, propuesta_id):
    for p in _datos_importaciones()["propuestas"]:
        if (p.get("id") == propuesta_id
                and p.get("propietario") == usuario
                and p.get("libro") == libro_id):
            return p
    return None


def _actualizar_propuesta(usuario, libro_id, propuesta_id, **campos):
    with lds_auth._lock:
        datos = _datos_importaciones()
        for p in datos["propuestas"]:
            if (p.get("id") == propuesta_id
                    and p.get("propietario") == usuario
                    and p.get("libro") == libro_id):
                if p.get("estado") != "pendiente":
                    return None, "Esa propuesta ya se había resuelto."
                p.update(campos)
                p["mod_ts"] = _ahora()
                _guardar("escritor_importaciones.json", datos)
                return p, None
    return None, "Esa propuesta no existe o no es tuya."


def aceptar_propuesta(usuario, libro_id, propuesta_id, cambios=None):
    """Acepta una propuesta, con edición opcional del autor.

    Si el elemento ya existe, se enlaza y no se sobrescribe. Si es una
    escena, se añade al capítulo importado sin tocar su texto.
    """
    propuesta = _propuesta(usuario, libro_id, propuesta_id)
    if not propuesta:
        return None, "Esa propuesta no existe o no es tuya."
    if propuesta.get("estado") != "pendiente":
        return None, "Esa propuesta ya se había resuelto."
    cambios = cambios if isinstance(cambios, dict) else {}
    datos = dict(propuesta.get("datos") or {})
    editada = False
    for campo in ("nombre", "titulo", "resumen"):
        if campo in cambios:
            valor = str(cambios.get(campo) or "").strip()
            if valor and valor != str(datos.get(campo) or ""):
                datos[campo] = valor[:1000]
                editada = True

    resultado_id = None
    if propuesta["tipo"] in ("personaje", "lugar"):
        nombre = str(datos.get("nombre") or "").strip()
        if not nombre:
            return None, "La propuesta necesita un nombre."
        existentes = _elementos(usuario, libro_id, propuesta["tipo"])
        existente = next(
            (e for e in existentes
             if e.get("nombre", "").lower() == nombre.lower()), None)
        if existente:
            resultado_id = existente["id"]
        else:
            ficha = dict(datos.get("ficha") or {})
            notas = ""
            if datos.get("edad"):
                notas = "Edad confirmada al aceptar la propuesta: %s" % datos["edad"]
            reg, error = crear_elemento(
                usuario, libro_id, propuesta["tipo"], nombre,
                descripcion=str(datos.get("descripcion") or ""),
                notas=notas,
                ficha=ficha,
                origen="importado_aceptado",
                pruebas=propuesta.get("pruebas") or [],
            )
            if error:
                return None, error
            resultado_id = reg["id"]
    elif propuesta["tipo"] == "escena":
        cap = capitulo(usuario, libro_id, propuesta.get("capitulo"))
        if not cap:
            return None, "El capítulo de la propuesta ya no existe."
        escenas = list(cap.get("escenas") or [])
        duplicada = next(
            (e for e in escenas
             if e.get("inicio") == datos.get("inicio")
             and e.get("fin") == datos.get("fin")), None)
        if duplicada:
            resultado_id = duplicada.get("id")
        else:
            elementos = _elementos(usuario, libro_id)

            def ids_de(tipo, nombres):
                salida = []
                for nombre in nombres or []:
                    encontrado = next(
                        (e for e in elementos
                         if e.get("tipo") == tipo
                         and e.get("nombre", "").lower() == nombre.lower()),
                        None)
                    if encontrado:
                        salida.append(encontrado["id"])
                return salida

            escena = {
                "id": _nuevo_id("sc_"),
                "titulo": str(datos.get("titulo") or "Escena")[:LIMITE_NOMBRE],
                "objetivo": str(datos.get("objetivo") or ""),
                "resumen": str(datos.get("resumen") or "")[:1000],
                "personajes": ids_de(
                    "personaje", datos.get("personajes_nombres")),
                "lugares": ids_de("lugar", datos.get("lugares_nombres")),
                "eventos": [],
                "personajes_nombres": datos.get("personajes_nombres") or [],
                "lugares_nombres": datos.get("lugares_nombres") or [],
                "inicio": datos.get("inicio"),
                "fin": datos.get("fin"),
                "origen": "importado_aceptado",
                "pruebas": propuesta.get("pruebas") or [],
            }
            escenas.append(escena)
            ok, error = editar_capitulo(
                usuario, libro_id, cap["id"], escenas=escenas)
            if not ok:
                return None, error
            resultado_id = escena["id"]
    else:
        return None, "Tipo de propuesta no válido."

    actualizada, error = _actualizar_propuesta(
        usuario, libro_id, propuesta_id,
        estado="aceptada", editada=editada, datos=datos,
        resultado_id=resultado_id)
    if error:
        return None, error
    return actualizada, None


def rechazar_propuesta(usuario, libro_id, propuesta_id):
    return _actualizar_propuesta(
        usuario, libro_id, propuesta_id, estado="rechazada")


# ──────────────────────────────────────────────────────────────
# Asistente: análisis y continuidad LOCALES (sin motores IA) + contexto
# para las funciones IA, que salen SOLO por /api/escritor/ia/<funcion>.
# ──────────────────────────────────────────────────────────────

def _palabras(texto):
    return len(str(texto or "").split())


def analisis_local(usuario, libro_id):
    """Estadísticas reales del libro, calculadas aquí mismo.

    No usa ningún motor IA: son números que se pueden comprobar sumando.
    Devuelve None si el libro no existe o no es del usuario.
    """
    if not libro(usuario, libro_id):
        return None
    caps = capitulos(usuario, libro_id)
    elems = _elementos(usuario, libro_id)
    por_tipo = {}
    for e in elems:
        por_tipo[e.get("tipo")] = por_tipo.get(e.get("tipo"), 0) + 1
    textos = [c.get("contenido", "") for c in caps]
    palabras = sum(_palabras(t) for t in textos)
    ct = linea_temporal(usuario, libro_id)
    versiones = sum(len(c.get("versiones", [])) for c in caps)
    return {
        "partes": len(partes(usuario, libro_id)),
        "capitulos": len(caps),
        "capitulos_vacios": [c["titulo"] for c in caps
                             if not str(c.get("contenido", "")).strip()],
        "palabras": palabras,
        "caracteres": sum(len(t) for t in textos),
        "media_palabras": (round(palabras / len(caps), 1) if caps else 0),
        "capitulo_mas_largo": (
            max(caps, key=lambda c: _palabras(c.get("contenido", "")))["titulo"]
            if caps and palabras else None),
        "elementos": por_tipo,
        "notas": len(notas(usuario, libro_id)),
        "relaciones": len(relaciones(usuario, libro_id)),
        "versiones": versiones,
        "eventos": len(ct["eventos"]),
        "posiciones_repetidas": len(ct["repetidas"]),
    }


def continuidad_local(usuario, libro_id):
    """Comprobaciones de continuidad que se resuelven SIN motor IA.

    Cada hallazgo lleva código, mensaje y dónde está, para que la interfaz
    pueda enseñarlo tal cual. Lista vacía = no se ha encontrado nada.
    """
    if not libro(usuario, libro_id):
        return None
    hallazgos = []
    caps = capitulos(usuario, libro_id)
    ids_caps = {c["id"] for c in caps}

    # 1) capítulos sin texto
    vacios = [c["titulo"] for c in caps if not str(c.get("contenido", "")).strip()]
    if vacios:
        hallazgos.append({"codigo": "capitulo_vacio",
                          "mensaje": "%d capítulo(s) sin texto: %s"
                          % (len(vacios), ", ".join(vacios[:5])),
                          "donde": "manuscrito"})

    # 2) cronología con posiciones repetidas
    ct = linea_temporal(usuario, libro_id)
    for pos, nombres in ct["repetidas"].items():
        hallazgos.append({"codigo": "posicion_repetida",
                          "mensaje": "Dos acontecimientos ocupan la posición %s: %s"
                          % (pos, " y ".join(nombres)),
                          "donde": "cronologia"})

    # 3) acontecimientos sin posición (no se inventa: se avisa)
    sin_pos = [e["nombre"] for e in ct["eventos"] if e.get("t") is None]
    if sin_pos:
        hallazgos.append({"codigo": "sin_posicion",
                          "mensaje": "%d acontecimiento(s) sin posición: %s"
                          % (len(sin_pos), ", ".join(sin_pos[:5])),
                          "donde": "cronologia"})

    # 4) notas que apuntan a un capítulo que ya no existe
    rotas = [n for n in notas(usuario, libro_id)
             if n.get("capitulo") and n["capitulo"] not in ids_caps]
    if rotas:
        hallazgos.append({"codigo": "nota_rota",
                          "mensaje": "%d nota(s) asociada(s) a un capítulo "
                                     "eliminado" % len(rotas),
                          "donde": "notas"})

    # 5) nombres repetidos dentro de la misma categoría
    vistos = {}
    for e in _elementos(usuario, libro_id):
        clave = (e.get("tipo"), str(e.get("nombre", "")).strip().lower())
        vistos.setdefault(clave, []).append(e.get("nombre"))
    for (tipo, _), nombres in vistos.items():
        if len(nombres) > 1:
            hallazgos.append({"codigo": "nombre_repetido",
                              "mensaje": "Elementos con el mismo nombre en %s: %s"
                              % (tipo, ", ".join(nombres)),
                              "donde": tipo})

    # 6) relaciones huérfanas (apuntan a elementos que ya no están)
    ids_elems = {e["id"] for e in _elementos(usuario, libro_id)}
    huerfanas = [r for r in relaciones(usuario, libro_id)
                 if r.get("origen") not in ids_elems
                 or r.get("destino") not in ids_elems]
    if huerfanas:
        hallazgos.append({"codigo": "relacion_huerfana",
                          "mensaje": "%d relación(es) con elementos ya "
                                     "eliminados" % len(huerfanas),
                          "donde": "relaciones"})

    return {"hallazgos": hallazgos, "total": len(hallazgos)}


def contexto_libro(usuario, libro_id, limite=6000):
    """Contexto del libro para las funciones IA: SOLO este libro.

    Nunca incluye datos de otros libros ni de otras cuentas. Se recorta al
    límite indicado para no enviar manuscritos enteros sin control.
    """
    if not libro(usuario, libro_id):
        return ""
    lineas = []
    for e in _elementos(usuario, libro_id)[:80]:
        desc = str(e.get("descripcion", ""))[:160]
        lineas.append("%s: %s%s" % (e.get("tipo"), e.get("nombre"),
                                    (" — " + desc) if desc else ""))
    for p in partes(usuario, libro_id):
        lineas.append("Parte: " + p.get("titulo", ""))
    for c in caps_para_ctx(usuario, libro_id):
        lineas.append(c)
    for n in notas(usuario, libro_id)[:40]:
        lineas.append("Nota: " + str(n.get("texto", ""))[:200])
    return "\n".join(lineas)[:limite]


def caps_para_ctx(usuario, libro_id):
    """Títulos + arranque de cada capítulo (para el contexto IA)."""
    salida = []
    for c in capitulos(usuario, libro_id)[:60]:
        arranque = str(c.get("contenido", ""))[:300].replace("\n", " ")
        salida.append("Capítulo «%s»: %s" % (c.get("titulo", ""), arranque))
    return salida


# Funciones IA permitidas desde Escritor (lista corta y cerrada).
FUNCIONES_IA = ("consulta", "resumen", "mejorar")


def preparar_ia(usuario, libro_id, funcion, entrada):
    """Valida y construye la petición IA. (ok, motivo, mensajes|None)

    Este es el ÚNICO punto desde el que Escritor prepara datos para salir:
    comprueba modo privado, libro propio, función conocida y longitud.
    """
    if not ia_permitida(usuario):
        return False, "privado", None
    if funcion not in FUNCIONES_IA:
        return False, "funcion", None
    if not libro(usuario, libro_id):
        return False, "libro", None
    entrada = str(entrada or "").strip()
    if not entrada:
        return False, "vacio", None
    if len(entrada) > 4000:
        return False, "largo", None

    contexto = contexto_libro(usuario, libro_id)
    if funcion == "consulta":
        sistema = ("Eres el asistente editorial del escritor de este libro. "
                   "Responde en su idioma, con precisión y sin inventar "
                   "personajes ni hechos que no estén en el contexto. "
                   "Si el contexto no contiene la respuesta, dilo con claridad.\n\n"
                   "CONTEXTO DEL LIBRO:\n" + contexto)
        mensajes = [{"role": "system", "content": sistema},
                    {"role": "user", "content": entrada}]
    elif funcion == "resumen":
        mensajes = [{"role": "system",
                     "content": "Resume el libro del escritor en español, "
                                "máximo 150 palabras, sin inventar nada que "
                                "no esté en el contexto.\n\nCONTEXTO:\n"
                                + contexto},
                    {"role": "user", "content": "Resumen del libro"}]
    else:  # mejorar
        mensajes = [{"role": "system",
                     "content": "Mejora este pasaje del escritor sin cambiar "
                                "su sentido ni añadir hechos nuevos. Devuelve "
                                "solo el texto mejorado.\n\nCONTEXTO DEL "
                                "LIBRO:\n" + contexto},
                    {"role": "user", "content": entrada}]
    return True, None, mensajes


# ──────────────────────────────────────────────────────────────
# BLOQUE 5 — persistencia, privacidad y seguridad (121–150)
# ──────────────────────────────────────────────────────────────

# Almacenes de Escritor: todo lo que se revisa, se copia y se borra está
# en esta lista (ficheros de datos, nunca la carpeta de LibraryDS entera).
ALMACENES = ("escritor_libros.json", "escritor_elementos.json",
             "escritor_relaciones.json", "escritor_manuscrito.json",
             "escritor_documentos.json", "escritor_config.json",
             "escritor_auditoria.json", "escritor_importaciones.json")

LIMITE_AUDITORIA = 500            # eventos de auditoría conservados
LIMITE_RESPALDOS = 5              # copias de seguridad conservadas
LIMITE_IDS = 500                  # ids en una sola ordenación
LIMITE_CAMPOS = 30                # claves en un cuerpo de petición
LIMITE_CUERPO = 40 * 1024 * 1024  # cuerpo JSON de una petición (40 MB)
# Tope por cadena en un cuerpo: solo evita basura desmesurada. El límite
# REAL de cada campo lo fija su ruta con su mensaje claro («demasiado
# largo…»), que es lo que el usuario necesita leer.
LIMITE_CADENA = 1024 * 1024


def _legible(nombre):
    """¿El almacén se puede leer como JSON?  (ok, motivo_de_fallo)"""
    ruta = lds_auth._d(nombre)
    if not os.path.exists(ruta):
        return True, None            # ausente = valores por defecto, no fallo
    try:
        with open(ruta, "r", encoding="utf-8") as f:
            json.load(f)
        return True, None
    except ValueError:
        return False, "El contenido no es JSON válido."
    except OSError:
        return False, "No se puede leer el fichero."


def asegurar_permisos():
    """Fuerza permisos 0600 en los almacenes: su contenido solo lo puede
    leer su dueño. Única corrección automática que hace la revisión (no
    toca el contenido)."""
    tocados = []
    for nombre in ALMACENES:
        ruta = lds_auth._d(nombre)
        if not os.path.exists(ruta):
            continue
        try:
            if (os.stat(ruta).st_mode & 0o077) != 0:
                os.chmod(ruta, 0o600)
                tocados.append(nombre)
        except OSError:
            pass
    return tocados


def integridad(usuario):
    """Revisión de los almacenes de Escritor.

    Comprueba legibilidad, permisos y referencias de ESTE usuario. Informa
    sin reparar el contenido (una reparación automática podría perder
    trabajo del usuario): solo se corrigen solos los permisos.
    """
    asegurar_permisos()
    ficheros = []
    for nombre in ALMACENES:
        ruta = lds_auth._d(nombre)
        info = {"nombre": nombre, "existe": os.path.exists(ruta)}
        if info["existe"]:
            try:
                modo = os.stat(ruta).st_mode & 0o777
            except OSError:
                modo = 0
            info["permisos"] = oct(modo)
            info["privado"] = (modo & 0o077) == 0
            ok, motivo = _legible(nombre)
            info["legible"] = ok
            if motivo:
                info["motivo"] = motivo
        ficheros.append(info)

    hallazgos = []

    def _ag(codigo, donde, detalle):
        hallazgos.append({"codigo": codigo, "donde": donde,
                          "detalle": str(detalle)[:LIMITE_NOMBRE]})

    libs = {l.get("id") for l in
            _leer("escritor_libros.json", {"libros": []}).get("libros", [])
            if l.get("propietario") == usuario}
    elems = _leer("escritor_elementos.json",
                  {"elementos": []}).get("elementos", [])
    mios_elems = {e.get("id") for e in elems
                  if e.get("propietario") == usuario}
    for e in elems:
        if e.get("propietario") != usuario:
            continue
        if e.get("libro") not in libs:
            _ag("elemento_huerfano", "elementos", e.get("nombre", ""))
    for r in _leer("escritor_relaciones.json",
                   {"relaciones": []}).get("relaciones", []):
        if r.get("propietario") != usuario:
            continue
        if r.get("origen") not in mios_elems or \
                r.get("destino") not in mios_elems:
            _ag("relacion_rota", "relaciones",
                r.get("nota") or r.get("tipo") or r.get("id", ""))

    man = _leer("escritor_manuscrito.json",
                {"partes": [], "capitulos": [], "notas": []})
    partes = {p.get("id") for p in man.get("partes", [])
              if p.get("propietario") == usuario}
    caps = set()
    for c in man.get("capitulos", []):
        if c.get("propietario") != usuario:
            continue
        caps.add(c.get("id"))
        if c.get("parte") and c.get("parte") not in partes:
            _ag("capitulo_sin_parte", "manuscrito", c.get("titulo", ""))
    for n in man.get("notas", []):
        if n.get("propietario") != usuario:
            continue
        if n.get("capitulo") and n.get("capitulo") not in caps:
            _ag("nota_rota", "manuscrito", n.get("texto", ""))
        if n.get("parte") and n.get("parte") not in partes:
            _ag("nota_sin_parte", "manuscrito", n.get("texto", ""))

    raiz = os.path.realpath(_dir_docs())
    for d in _docs_registro().get("documentos", []):
        if d.get("propietario") != usuario:
            continue
        if d.get("elemento") and d.get("elemento") not in mios_elems:
            _ag("documento_huerfano", "documentos", d.get("nombre", ""))
        disco = str(d.get("disco") or "")
        ruta_d = (os.path.realpath(os.path.join(_dir_docs(), disco))
                  if disco else "")
        if not disco or not ruta_d.startswith(raiz + os.sep) \
                or not os.path.isfile(ruta_d):
            _ag("documento_sin_fichero", "documentos", d.get("nombre", ""))
    imp = _datos_importaciones()
    importaciones_mias = {
        x.get("id") for x in imp["importaciones"]
        if x.get("propietario") == usuario
    }
    for x in imp["importaciones"]:
        if x.get("propietario") != usuario:
            continue
        if x.get("libro") not in libs:
            _ag("importacion_huerfana", "importaciones", x.get("titulo", ""))
        if x.get("capitulo") and x.get("capitulo") not in caps:
            _ag("importacion_sin_capitulo", "importaciones",
                x.get("titulo", ""))
    for p in imp["propuestas"]:
        if p.get("propietario") != usuario:
            continue
        if p.get("libro") not in libs or p.get("importacion") not in importaciones_mias:
            _ag("propuesta_huerfana", "propuestas", p.get("tipo", ""))
    return {"ficheros": ficheros, "hallazgos": hallazgos}


# ── Copias de seguridad locales ─────────────────────────────

def _dir_respaldo():
    return os.path.join(os.path.dirname(lds_auth._d("escritor_libros.json")),
                        "respaldos_escritor")


def _es_nombre_respaldo(n):
    """20261113_073828 (o 20261113_073828-2 si hubo varias en el
    mismo segundo)."""
    if len(n) < 15 or n[8] != "_" or not n[:8].isdigit():
        return False
    base, _, suf = n[9:].partition("-")
    if len(base) != 6 or not base.isdigit():
        return False
    return (not suf) or suf.isdigit()


def respaldo():
    """Copia de seguridad de los almacenes de Escritor, SOLO en este
    entorno (LDS_DATOS), con permisos 0600/0700.

    Se conservan las últimas LIMITE_RESPALDOS copias: las más antiguas
    rotan. Devuelve (nombre, ficheros_copiados) o (None, motivo)."""
    base = _dir_respaldo()
    ts = time.strftime("%Y%m%d_%H%M%S")
    nombre = ts
    n = 2
    while os.path.exists(os.path.join(base, nombre)):
        nombre = "%s-%d" % (ts, n)      # varias copias en el mismo segundo
        n += 1
    destino = os.path.join(base, nombre)
    copiados = []
    with lds_auth._lock:
        try:
            os.makedirs(destino, exist_ok=True)
            for f in ALMACENES:
                origen = lds_auth._d(f)
                if not os.path.exists(origen):
                    continue
                copia = os.path.join(destino, f)
                shutil.copyfile(origen, copia)
                os.chmod(copia, 0o600)
                copiados.append(f)
            os.chmod(destino, 0o700)
            # rotación por fecha real (los nombres del mismo segundo
            # llevan sufijo y no se solapan)
            viejas = sorted(
                (d for d in os.listdir(base)
                 if _es_nombre_respaldo(d)),
                key=lambda d: os.path.getmtime(os.path.join(base, d)))
            for d in viejas[:-LIMITE_RESPALDOS] if \
                    len(viejas) > LIMITE_RESPALDOS else []:
                shutil.rmtree(os.path.join(base, d), ignore_errors=True)
        except OSError:
            return None, "No se ha podido crear la copia de seguridad."
    if not copiados:
        return None, "No hay ningún almacén que copiar."
    return nombre, copiados


def lista_respaldos():
    """Copias existentes (solo nombre y cifras: nunca rutas del servidor)."""
    base = _dir_respaldo()
    if not os.path.isdir(base):
        return []
    salida = []
    for n in os.listdir(base):
        if not _es_nombre_respaldo(n):
            continue
        ruta = os.path.join(base, n)
        try:
            ficheros = len([f for f in os.listdir(ruta)
                            if os.path.isfile(os.path.join(ruta, f))])
            ts = os.path.getmtime(ruta)
        except OSError:
            continue
        salida.append({"nombre": n, "ts": ts, "ficheros": ficheros})
    salida.sort(key=lambda x: x["ts"], reverse=True)
    return salida[:10]


# ── Exportación y borrado de los datos del usuario ──────────

def exportar_usuario(usuario):
    """TODOS los datos de Escritor de ESTE usuario en un solo JSON.

    Local: el fichero nunca sale de este entorno por esta función y no
    incluye nada de otros usuarios. Los documentos se listan por registro
    (el contenido binario se descarga aparte, uno a uno)."""
    man = _leer("escritor_manuscrito.json",
                {"partes": [], "capitulos": [], "notas": []})
    return {
        "formato": "libraryds-escritor",
        "version": 1,
        "usuario": usuario,
        "exportado_ts": _ahora(),
        "libros": libros(usuario),
        "elementos": [e for e in
                      _leer("escritor_elementos.json",
                            {"elementos": []}).get("elementos", [])
                      if e.get("propietario") == usuario],
        "relaciones": [r for r in
                       _leer("escritor_relaciones.json",
                             {"relaciones": []}).get("relaciones", [])
                       if r.get("propietario") == usuario],
        "manuscrito": {
            "partes": [p for p in man.get("partes", [])
                       if p.get("propietario") == usuario],
            "capitulos": [c for c in man.get("capitulos", [])
                          if c.get("propietario") == usuario],
            "notas": [n for n in man.get("notas", [])
                      if n.get("propietario") == usuario],
        },
        "documentos": [d for d in _docs_registro().get("documentos", [])
                       if d.get("propietario") == usuario],
        "importaciones": [
            x for x in _datos_importaciones()["importaciones"]
            if x.get("propietario") == usuario
        ],
        "propuestas": [
            x for x in _datos_importaciones()["propuestas"]
            if x.get("propietario") == usuario
        ],
        "modo_privado": modo_privado(usuario),
        "auditoria": eventos_auditoria(usuario, LIMITE_AUDITORIA),
    }


def borrar_todo_usuario(usuario):
    """Borra TODOS los datos de Escritor de este usuario (la cuenta
    queda intacta). Solo se tocan registros con ese propietario y los
    ficheros de SUS documentos. Devuelve un resumen con los recuentos."""
    resumen = {"libros": 0, "elementos": 0, "relaciones": 0, "partes": 0,
               "capitulos": 0, "notas": 0, "documentos": 0,
               "importaciones": 0, "propuestas": 0}
    with lds_auth._lock:
        d = _leer("escritor_libros.json", {"libros": []})
        lista = d.get("libros", [])
        resumen["libros"] = sum(1 for l in lista
                                if l.get("propietario") == usuario)
        d["libros"] = [l for l in lista if l.get("propietario") != usuario]
        _guardar("escritor_libros.json", d)

        d = _leer("escritor_elementos.json", {"elementos": []})
        lista = d.get("elementos", [])
        resumen["elementos"] = sum(1 for e in lista
                                   if e.get("propietario") == usuario)
        d["elementos"] = [e for e in lista
                          if e.get("propietario") != usuario]
        _guardar("escritor_elementos.json", d)

        d = _leer("escritor_relaciones.json", {"relaciones": []})
        lista = d.get("relaciones", [])
        resumen["relaciones"] = sum(1 for r in lista
                                    if r.get("propietario") == usuario)
        d["relaciones"] = [r for r in lista
                           if r.get("propietario") != usuario]
        _guardar("escritor_relaciones.json", d)

        docs = _docs_registro()
        raiz = os.path.realpath(_dir_docs())
        for reg in docs.get("documentos", []):
            if reg.get("propietario") != usuario:
                continue
            disco = str(reg.get("disco") or "")
            if not disco:
                continue
            ruta = os.path.realpath(os.path.join(_dir_docs(), disco))
            if ruta.startswith(raiz + os.sep) and os.path.isfile(ruta):
                try:
                    os.remove(ruta)
                except OSError:
                    pass
        resumen["documentos"] = sum(1 for r in docs.get("documentos", [])
                                    if r.get("propietario") == usuario)
        docs["documentos"] = [r for r in docs.get("documentos", [])
                              if r.get("propietario") != usuario]
        _guardar("escritor_documentos.json", docs)

        man = _leer("escritor_manuscrito.json",
                    {"partes": [], "capitulos": [], "notas": []})
        for clave in ("partes", "capitulos", "notas"):
            lista = man.get(clave) or []
            resumen[clave] = sum(1 for x in lista
                                 if x.get("propietario") == usuario)
            man[clave] = [x for x in lista
                          if x.get("propietario") != usuario]
        _guardar("escritor_manuscrito.json", man)

        imp = _datos_importaciones()
        for clave in ("importaciones", "propuestas"):
            lista = imp.get(clave) or []
            resumen[clave] = sum(1 for x in lista
                                 if x.get("propietario") == usuario)
            imp[clave] = [x for x in lista
                          if x.get("propietario") != usuario]
        _guardar("escritor_importaciones.json", imp)

        cfg = _leer("escritor_config.json", {"privado": {}})
        if isinstance(cfg.get("privado"), dict):
            cfg["privado"].pop(usuario, None)
        _guardar("escritor_config.json", cfg)

        aud = _leer("escritor_auditoria.json", {"eventos": []})
        aud["eventos"] = [e for e in aud.get("eventos", [])
                          if e.get("usuario") != usuario]
        _guardar("escritor_auditoria.json", aud)
    return resumen


# ── Auditoría de accesos (local, solo el propio) ────────────

def migrar_usuario(viejo, nuevo):
    """Apunta todos los registros de Escritor del nombre viejo al nuevo
    (auditoria admin 2026-12-23: renombrar la cuenta dejaba los libros
    huérfanos bajo el nombre anterior, y quien recreara ese nombre los
    heredaba). Solo campos propietario/usuario de primer nivel."""
    if not viejo or viejo == nuevo:
        return 0
    tocados = 0
    with lds_auth._lock:
        for nombre, defecto in (
                ("escritor_libros.json", {"libros": []}),
                ("escritor_elementos.json", {"elementos": []}),
                ("escritor_relaciones.json", {"relaciones": []}),
                ("escritor_documentos.json", {"documentos": []})):
            d = _leer(nombre, defecto)
            for lista in d.values():
                if not isinstance(lista, list):
                    continue
                for reg in lista:
                    if isinstance(reg, dict) \
                            and reg.get("propietario") == viejo:
                        reg["propietario"] = nuevo
                        tocados += 1
            _guardar(nombre, d)
        man = _leer("escritor_manuscrito.json",
                    {"partes": [], "capitulos": [], "notas": []})
        for clave in ("partes", "capitulos", "notas"):
            for reg in man.get(clave, []):
                if isinstance(reg, dict) and reg.get("propietario") == viejo:
                    reg["propietario"] = nuevo
                    tocados += 1
        _guardar("escritor_manuscrito.json", man)
        imp = _datos_importaciones()
        for clave in ("importaciones", "propuestas"):
            for reg in imp.get(clave, []):
                if isinstance(reg, dict) and reg.get("propietario") == viejo:
                    reg["propietario"] = nuevo
                    tocados += 1
        _guardar("escritor_importaciones.json", imp)
        cfg = _leer("escritor_config.json", {"privado": {}})
        if isinstance(cfg.get("privado"), dict) \
                and viejo in cfg["privado"]:
            cfg["privado"][nuevo] = cfg["privado"].pop(viejo)
        _guardar("escritor_config.json", cfg)
        aud = _leer("escritor_auditoria.json", {"eventos": []})
        for e in aud.get("eventos", []):
            if isinstance(e, dict) and e.get("usuario") == viejo:
                e["usuario"] = nuevo
        _guardar("escritor_auditoria.json", aud)
    return tocados


def auditar(usuario, accion, detalle=""):
    """Añade un evento a la auditoría de Escritor.

    Se llama FUERA de auth._lock (el candado no es reentrante). El registro
    se limita a LIMITE_AUDITORIA eventos: los más antiguos rotan."""
    with lds_auth._lock:
        datos = _leer("escritor_auditoria.json", {"eventos": []})
        ev = datos.get("eventos")
        if not isinstance(ev, list):
            ev = []
        ev.append({"ts": _ahora(), "usuario": str(usuario),
                   "accion": str(accion)[:60],
                   "detalle": str(detalle or "")[:200]})
        if len(ev) > LIMITE_AUDITORIA:
            del ev[:-LIMITE_AUDITORIA]
        datos["eventos"] = ev
        _guardar("escritor_auditoria.json", datos)


def eventos_auditoria(usuario, limite=100):
    """Eventos de ESTE usuario, del más reciente al más antiguo."""
    ev = _leer("escritor_auditoria.json",
               {"eventos": []}).get("eventos", [])
    mios = [e for e in ev if e.get("usuario") == usuario]
    return list(reversed(mios[-limite:]))


# ── Límites de entrada (compartidos con las rutas) ──────────

def limite_ids(ids):
    """¿Lista de ids válida? (tipo correcto y longitud acotada)"""
    return (isinstance(ids, list) and len(ids) <= LIMITE_IDS
            and all(isinstance(i, str) for i in ids))


def cuerpo_valido(p):
    """¿El cuerpo JSON de una petición de Escritor es admisible?

    Claves acotadas y valores de tipos simples (texto, número, booleano,
    nulo o lista corta de textos): nada de objetos anidados ni cadenas
    interminables, que es como llegan los abusos de entrada.

    Excepción acotada y validada aparte: `ficha` (v3.19.0), que es un objeto
    de campos de texto de la biblia del libro. Se comprueba con
    `fichas.limpiar` (número de campos y longitud por campo), así que no es un
    agujero: sigue siendo una estructura cerrada y pequeña.
    """
    if not isinstance(p, dict) or len(p) > LIMITE_CAMPOS:
        return False

    def _v(v):
        if isinstance(v, str):
            return len(v) <= LIMITE_CADENA
        if isinstance(v, bool) or v is None:
            return True
        if isinstance(v, (int, float)):
            return True
        if isinstance(v, list):
            return (len(v) <= LIMITE_IDS
                    and all(isinstance(x, str) and len(x) <= LIMITE_CADENA
                            for x in v))
        return False

    for clave, valor in p.items():
        if clave == "ficha" and isinstance(valor, dict):
            # La validación fina (campos, tamaños) la hace la ruta, que sabe
            # dar el mensaje concreto; aquí solo se admite la forma.
            continue
        if clave == "escenas" and isinstance(valor, list):
            continue
        if clave == "confirmacion" and isinstance(valor, dict):
            # Motor semàntic: confirmació tancada i petita (proveïdor,
            # sostres). Valors simples; la ruta valida el contingut.
            if len(valor) > 6 or not all(
                    isinstance(k, str) and _v(v)
                    for k, v in valor.items()):
                return False
            continue
        if clave == "fragmentos" and isinstance(valor, list):
            # Motor semàntic: ≤12 fragments {capitulo, texto} acotats.
            if len(valor) > 12 or not all(
                    isinstance(f, dict) and len(f) <= 3 and all(
                        isinstance(k, str) and isinstance(v, str)
                        and len(v) <= 16000 for k, v in f.items())
                    for f in valor):
                return False
            continue
        if not _v(valor):
            return False
    return True
