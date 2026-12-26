# -*- coding: utf-8 -*-
"""Sistema de novedades de LibraryDS (v3.20.0).

Aviso de novedades la primera vez que un usuario entra tras una nueva versión:

  · Cuenta atrás configurable (10 s por omisión) y cierre manual con X.
  · Una sola aparición por usuario y versión: cerrar sesión y volver a entrar
    no lo repite.
  · Botón permanente «Novedades de la versión» bajo «Versión: XX.XX.XX» con
    acceso al historial de versiones anteriores.
  · Duración configurable desde Administración, guardada en el servidor
    (`config_ia.json`), y **cambiar la duración no hace reaparecer el aviso** a
    quien ya lo vio.

Coste 0: no llama a ningún servicio. Responde en el idioma de la interfaz.
"""

import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor

DURACION_POR_OMISION = 10          # segundos de la cuenta atrás
MAX_DURACION = 120                 # tope de seguridad
CLAVE_DURACION = "novedades_duracion"

# Textos por idioma (la aplicación genera estos mensajes; no traduce el
# contenido del usuario).
_TEXTOS = {
    "es": {"titulo": "Novedades de la versión",
           "cierre": "Cerrar",
           "visto": "Entendido",
           "historial": "Ver novedades anteriores",
           "sin_novedades": "No hay novedades registradas para esta versión."},
    "ca": {"titulo": "Novetats de la versió",
           "cierre": "Tancar",
           "visto": "Entès",
           "historial": "Veure novetats anteriors",
           "sin_novedades": "No hi ha novetats registrades per a aquesta versió."},
    "en": {"titulo": "What's new in this version",
           "cierre": "Close",
           "visto": "Got it",
           "historial": "See previous versions",
           "sin_novedades": "No news recorded for this version."},
}


def _leer(nombre, defecto):
    import auth as lds_auth
    return lds_auth._leer_json(nombre, defecto) or defecto


def _guardar(nombre, datos):
    import auth as lds_auth
    lds_auth._guardar_json(nombre, datos)


def duracion():
    """Segundos de la cuenta atrás (configurable por el administrador)."""
    try:
        cfg = _leer("config_ia.json", {}) or {}
        v = cfg.get(CLAVE_DURACION, DURACION_POR_OMISION)
        return max(1, min(MAX_DURACION, int(v)))
    except Exception:
        return DURACION_POR_OMISION


def fijar_duracion(segundos):
    """Guarda la duración elegida (solo administrador)."""
    v = max(1, min(MAX_DURACION, int(segundos)))
    cfg = _leer("config_ia.json", {}) or {}
    cfg[CLAVE_DURACION] = v
    _guardar("config_ia.json", cfg)
    return v


def vista(usuario, version, idioma="es", changelog="", solo_usuario=False):
    """¿Debe mostrarse el aviso a este usuario con esta versión?

    Devuelve (mostrar, datos) con los textos ya resueltos en su idioma.
    """
    idioma = idioma if idioma in _TEXTOS else "es"
    vistas = _leer("novedades_vistas.json", {}) or {}
    visto = vistas.get(usuario) == version
    avisos = {}
    datos = {
        "mostrar": not visto,
        "version": version,
        "duracion": duracion(),
        "titulo": _TEXTOS[idioma]["titulo"],
        # v3.20.8: las viñetas del CHANGELOG llegan en el idioma de la
        # interfaz (el fichero solo está en español).
        "puntos": traducir_puntos(puntos_version(changelog, version, solo_usuario),
                                  version, idioma, avisos),
        "idioma": idioma,
    }
    # v3.20.23 · aviso honesto si algo no se pudo traducir (cuota agotada y sin
    # motor local para ese par): mejor decirlo que enseñar español como si fuera
    # la traducción pedida.
    if avisos.get("sin_traducir"):
        datos["aviso_traduccion"] = aviso_traduccion(idioma)
    return (not visto), datos


def marcar_vista(usuario, version):
    """Registra que el usuario ya ha visto las novedades de esta versión."""
    with __import__("auth")._lock:
        vistas = _leer("novedades_vistas.json", {}) or {}
        vistas[usuario] = version
        _guardar("novedades_vistas.json", vistas)


def _texto_llano(t):
    """Markdown de énfasis → texto plano: `**negritas**`, `código` y *cursiva*.

    El cuadro de novedades se lee como una frase normal; dejar `**` y
    backticks visibles parecía un error de maquetación al usuario.
    """
    t = re.sub(r"\*\*([^*]+)\*\*", r"\1", t)
    t = re.sub(r"`([^`]+)`", r"\1", t)
    t = re.sub(r"(?<!\w)\*([^*\n]+)\*(?!\w)", r"\1", t)
    return t.strip()


def _puntos_bloque(bloque, limite=8, solo_usuario=False):
    """Viñetas de un bloque de versión, legibles de extremo a extremo.

    El CHANGELOG escribe cada punto en varias líneas: la primera con la
    viñeta y las siguientes sangradas dos espacios. Coger solo la primera
    cortaba las frases por la mitad («…se extrajo» sin decir de dónde).

    · Une las continuaciones sangradas a la viñETA que las precede.
    · También lee las listas NUMERADAS («1. …», «2. …»): el CHANGELOG escribe
      así las mejoras de algunas versiones (medido en producción con la
      v3.20.13: el cuadro del usuario se quedaba SOLO con las internas).
    · Limpia el markdown de énfasis (texto plano para el usuario).
    · **Deja de captar en la primera subsección (`###`), pero solo si ya ha
      encontrado viñetas.** Medido en producción con la v3.20.4: las
      viñetas de `### Pruebas` («pruebas_vision_imagen.py 27/25…») se
      colaban en el cuadro del usuario, que no son notas para él sino
      trabajo de desarrollo. Cortar sin condiciones tampoco servía: la
      v3.20.2 pone sus viñetas reales DEBAJO de `### BLOQUE A`, y se
      quedaba en cero viñetas («sin novedades» habiéndolas).
    · Si el bloque no usa viñetas (párrafos `**…**`, como v3.20.1),
      toma esos párrafos: no se pierde información que antes sí se
      mostraba.
    """
    puntos, dentro = [], False
    for l in bloque.splitlines()[1:]:
        if l.lstrip().startswith("#"):
            if puntos:
                break                       # empieza el material técnico
            continue
        if re.match(r"^\s*([-*]|\d+\.)\s+\S", l):
            puntos.append(re.sub(r"^([-*]|\d+\.)\s*", "", l).strip())
            dentro = True
        elif dentro and re.match(r"^\s{2,}\S", l):
            puntos[-1] += " " + l.strip()        # continuación sangrada
        else:
            dentro = False
    if not puntos:
        # Bloque sin viñetas: párrafos de énfasis (patrón de v3.20.1).
        # Se unen también sus líneas continuación hasta la línea en blanco.
        parrafos, actual = [], None
        for l in bloque.splitlines()[1:]:
            t = l.strip()
            if not t:
                actual = None
            elif t.startswith("**") and actual is None:
                actual = t
                parrafos.append(actual)
            elif actual is not None and not t.startswith("#"):
                parrafos[-1] += " " + t
        puntos = parrafos
    if not puntos:
        # Bloque en párrafos planos (p. ej. v4.3.0): sin esto la versión
        # salía «sin novedades» y el correo automático no podía enviar.
        parrafos, actual = [], None
        for l in bloque.splitlines()[1:]:
            t = l.strip()
            if not t:
                actual = None
            elif t.startswith("#") or t.startswith(">"):
                actual = None
            elif actual is None:
                actual = t
                parrafos.append(actual)
            else:
                parrafos[-1] += " " + t
        puntos = parrafos
    puntos = [_texto_llano(p) for p in puntos if _texto_llano(p)]
    # v3.20.14 · lo interno (trabajo técnico, pruebas, infraestructura) lleva la
    # marca 🔧 en el CHANGELOG y NO lo ven Free ni Pro: para ellos es ruido.
    # El Admin lo ve todo. El marcador se escribe en el CHANGELOG y lo respeta
    # todo lo que lee de ahí.
    if solo_usuario:
        puntos = [p for p in puntos if not p.strip().startswith("🔧")]
    return puntos[:limite]


def puntos_version(changelog, version, solo_usuario=False):
    """Puntos de la versión en curso, leídos del CHANGELOG (texto para users)."""
    if not changelog:
        return []
    bloques = re.split(r"\n##\s+", changelog)
    for b in bloques[1:]:
        linea = b.splitlines()[0].strip()
        m = re.match(r"(v?\d+\.\d+\.\d+)", linea)
        if not m or m.group(1).lstrip("v") != str(version).lstrip("v"):
            continue
        return _puntos_bloque(b, 8, solo_usuario)
    return []


def _version_num(v):
    m = re.match(r"\s*(\d+)\.(\d+)\.(\d+)", str(v or ""))
    return tuple(int(x) for x in m.groups()) if m else (0, 0, 0)


# ──────────────────────────────────────────────────────────────────────────────
#  Idioma de las viñetas del CHANGELOG (v3.20.8)
#
# El CHANGELOG solo existe en español. El título del cuadro ya llegaba
# traducido (lo compone el backend), pero las viñetas salían en español
# también en catalán e inglés: queja real de producción —«las novedades no
# se ven en el idioma activo».
#
# Se traducen UNA VEZ por versión e idioma y se guardan en
# `novedades_traducciones.json`. MyMemory es gratuito y sin clave, así que
# el coste sigue siendo 0 y cada viñeta se traduce una sola vez para todo
# el mundo, no una vez por usuario.
#
# Reglas, por este orden:
#   1. Español, lista vacía o sin versión → se devuelve tal cual, sin candado.
#   2. Si el motor falla, esa viñeta se queda EN ESPAÑOL: el cuadro de
#      novedades nunca se rompe por un servicio externo caído.
#   3. Si el CHANGELOG cambia bajo la misma versión, la caché no vale y se
#      vuelve a traducir (se compara el texto de origen guardado).
#   4. Todo va bajo un candado: como mucho hay HILOS_TRAD peticiones
#      simultáneas a MyMemory en TODO el servidor, en lugar de una ráfaga
#      por cada usuario que abre el cuadro.
# ──────────────────────────────────────────────────────────────────────────────
IDIOMAS_TRADUCIDOS = ("ca", "en")     # el español ya es el origen
CACHE_TRAD = "novedades_traducciones.json"
HILOS_TRAD = 8                        # viñetas en paralelo por lote
TOPE_TRAD_SEG = 15                    # no colgar la petición si el motor va lento
ESPERA_TRAD_SEG = 60                  # tras un fallo total, sin reintentos

_CANDADO_TRAD = threading.Lock()
_FALLO_HASTA = 0.0                    # time.monotonic() hasta el que no se reintenta


def _traducir_uno(punto, idioma, origen="es"):
    """Una viñeta al idioma pedido, o None si ningún motor pudo (coste 0).

    v3.20.23 · respaldo local. MyMemory es gratuito pero tiene cuota: cuando
    devuelve HTTP 429 (o falla la red), se prueba `motor_argos`, que traduce en
    el servidor con modelos propios, sin cuota ni clave. Si tampoco puede, se
    devuelve None y la viñeta se queda en su idioma: nunca se inventa una
    traducción ni se presenta como traducida.
    """
    trad = None
    try:
        from traductor import traducir_gratuito
        texto, _nota, _fallo, soportado = traducir_gratuito(punto, origen, idioma)
        trad = str(texto).strip() if (soportado and texto) else None
    except Exception:                                  # noqa: BLE001
        trad = None
    if trad:
        return trad
    # Respaldo local: solo para los pares que el motor tenga instalados.
    try:
        import motor_argos
        if motor_argos.operativo():
            texto, _motivo, _info = motor_argos.traducir(punto, origen, idioma)
            trad = str(texto).strip() if texto else None
    except Exception:                                  # noqa: BLE001
        trad = None
    return trad


def traducir_puntos(puntos, version, idioma, avisos=None):
    """Viñetas del CHANGELOG en el idioma de la interfaz, con caché permanente.

    Devuelve la MISMA lista cuando no hay nada que hacer (español, sin
    viñetas o sin versión) y, en caso contrario, la lista con lo traducido.
    Lo que el motor no pudo traducir se queda en español: nunca se rompe.

    v3.20.23 · `avisos`: diccionario opcional donde se deja constancia honesta
    de lo que NO se pudo traducir (`avisos['sin_traducir'] = n`), para que la
    interfaz pueda decírselo al usuario en lugar de enseñarle texto en español
    como si fuera la traducción pedida.
    """
    global _FALLO_HASTA
    if avisos is not None:
        avisos['sin_traducir'] = 0
    if not puntos or idioma not in IDIOMAS_TRADUCIDOS:
        return puntos
    clave = str(version or "").strip()
    if not clave:
        return puntos
    puntos = list(puntos)
    with _CANDADO_TRAD:
        if time.monotonic() < _FALLO_HASTA:
            # El motor acaba de fallar: no se reintenta (sin latencia), pero el
            # texto SIGUE sin traducir, así que hay que contarlo para el aviso.
            if avisos is not None:
                avisos['sin_traducir'] = len(puntos)
            return puntos
        cache = _leer(CACHE_TRAD, {}) or {}
        entrada = (cache.get(clave) or {}).get(idioma) or {}
        if entrada.get("origen") == puntos and \
                len(entrada.get("puntos") or []) == len(puntos):
            base = list(entrada["puntos"])
        else:
            base = [None] * len(puntos)    # el texto cambió: se traduce otra vez
        pendientes = [i for i, v in enumerate(base)
                      if not (isinstance(v, str) and v)]
        if pendientes:
            marca = time.monotonic()
            logrados = {}
            for inicio in range(0, len(pendientes), HILOS_TRAD):
                if time.monotonic() - marca >= TOPE_TRAD_SEG:
                    break                  # lo que quede se reintenta después
                lote = pendientes[inicio:inicio + HILOS_TRAD]
                with ThreadPoolExecutor(max_workers=len(lote)) as ex:
                    resultados = list(ex.map(
                        lambda i: _traducir_uno(puntos[i], idioma), lote))
                for i, t in zip(lote, resultados):
                    if t:
                        logrados[i] = t
            if logrados:
                for i, t in logrados.items():
                    base[i] = t
                # Se guarda también lo conseguido a medias: los huecos (None)
                # se reintentan solos en la próxima petición.
                cache = _leer(CACHE_TRAD, {}) or {}
                cache.setdefault(clave, {})[idioma] = {"origen": puntos,
                                                       "puntos": base}
                _guardar(CACHE_TRAD, cache)
            elif pendientes:
                # Nada traducido: se deja un minuto de tregua para no volver
                # a castigar un servicio que acaba de fallar.
                _FALLO_HASTA = time.monotonic() + ESPERA_TRAD_SEG
    salida = [base[i] if isinstance(base[i], str) and base[i] else puntos[i]
              for i in range(len(puntos))]
    if avisos is not None:
        # Cuántas viñetas se quedaron en español: el aviso se construye con el
        # texto de origen, que es lo que el usuario está viendo sin traducir.
        avisos['sin_traducir'] = sum(1 for i in range(len(salida))
                                     if salida[i] == puntos[i])
    return salida


AVISO_TRADUCCION = {
    'es': 'Algunas viñetas no se han podido traducir y se muestran en su '
          'idioma original.',
    'ca': 'Algunes vinyetes no s\u2019han pogut traduir i es mostren en el seu '
          'idioma original.',
    'en': 'Some entries could not be translated and are shown in their original '
          'language.',
}


def aviso_traduccion(idioma):
    """Texto del aviso de traducción incompleta, en el idioma de la interfaz."""
    return AVISO_TRADUCCION.get(idioma) or AVISO_TRADUCCION['es']


def historial(changelog, version_actual, limite=6, idioma="es", solo_usuario=False):
    """Novedades de versiones anteriores, leídas del CHANGELOG.

    Devuelve [{version, fecha, puntos: [...]}] de más nueva a más antigua,
    sin repetir la versión en curso. Las viñetas llegan en `idioma` (v3.20.8):
    el CHANGELOG está en español y el cuadro se pinta en el idioma activo.
    """
    if not changelog:
        return []
    bloques = re.split(r"\n##\s+", changelog)
    salida = []
    for b in bloques[1:]:
        linea = b.splitlines()[0].strip()
        m = re.match(r"(v?\d+\.\d+\.\d+)[^\n]*?(\d{1,2}[/\-]\d{1,2}[/\-]\d{2,4})?", linea)
        if not m:
            continue
        version = m.group(1).lstrip("v")
        if _version_num(version) >= _version_num(version_actual):
            continue
        avisos = {}
        puntos = traducir_puntos(_puntos_bloque(b, 8, solo_usuario), version,
                                 idioma, avisos)
        if not puntos:
            continue
        entrada = {"version": version,
                   "fecha": m.group(2) or "",
                   "puntos": puntos}
        # v3.20.23 · aviso honesto si alguna viñeta no se pudo traducir.
        if avisos.get("sin_traducir"):
            entrada["aviso_traduccion"] = aviso_traduccion(idioma)
        salida.append(entrada)
    # El CHANGELOG no está ordenado en el archivo (v3.15.3 abre el fichero y
    # v3.20.2 lo cierra): sin ordenar, «anteriores» empezaba por la versión
    # más antigua. Orden estable por número de versión, de nueva a vieja.
    salida.sort(key=lambda e: _version_num(e["version"]), reverse=True)
    return salida[:limite]


def estado():
    """Resumen para Administración (sin datos de usuarios)."""
    vistas = _leer("novedades_vistas.json", {}) or {}
    return {"duracion": duracion(),
            "usuarios_avisados": len(vistas),
            "textos": sorted(_TEXTOS)}


# ──────────────────────────────────────────────────────────────────────────────
#  Almacén de novedades editables (v3.20.6)
#
#  Hasta ahora las novedades se LEÍAN del CHANGELOG.md: cómodo para quien
#  escribe el código, pero el administrador no podía publicar ni corregir una
#  nota sin tocar un fichero del repositorio y redesplegar.
#
#  Este almacén (`novedades.json`, en el directorio de datos, fuera del
#  código) permite crear, editar y borrar novedades desde Administración:
#  título, versión, fecha, viñetas, audiencia, activa y vistas máximas, con
#  los textos en los idiomas de la aplicación.
#
#  Reglas que se comprueban en las pruebas (pruebas_novedades.py):
#    · si el almacén tiene alguna novedad ACTIVA, manda él; si está vacío,
#      se sigue leyendo el CHANGELOG (un despliegue antiguo no se queda en
#      blanco);
#    · una novedad se muestra como máximo `max_vistas` veces por usuario;
#    · `audiencia` = «todos» o «admin» (para notas internas de gestión);
#    · los textos se resuelven en el idioma del usuario y, si falta, en
#      español: nunca se enseña una nota vacía.
# ──────────────────────────────────────────────────────────────────────────────
FICHERO_NOVEDADES = "novedades.json"
IDIOMAS_TEXTO = ("es", "ca", "en")
AUDIENCIAS = ("todos", "admin")


def _leer_store():
    datos = _leer(FICHERO_NOVEDADES, {}) or {}
    novs = datos.get("novedades")
    return [n for n in novs if isinstance(n, dict)] if isinstance(novs, list) else []


def _guardar_store(novedades):
    _guardar(FICHERO_NOVEDADES, {"novedades": novedades})


def _nuevo_id(novedades):
    import uuid
    while True:
        idc = "n_" + uuid.uuid4().hex[:8]
        if not any(n.get("id") == idc for n in novedades):
            return idc


def _textos_validos(textos):
    """Normaliza el bloque de idiomas: solo idiomas conocidos, sin vacíos."""
    salida = {}
    if not isinstance(textos, dict):
        return salida
    for idioma, valor in textos.items():
        if idioma not in IDIOMAS_TEXTO or not isinstance(valor, dict):
            continue
        titulo = str(valor.get("titulo") or "").strip()[:200]
        def _lista(v):
            # Una cadena NO es una lista de viñetas (se iteraba letra a letra).
            if not isinstance(v, list):
                return []
            return [str(p).strip()[:1000] for p in v[:50] if str(p).strip()]
        puntos = _lista(valor.get("puntos"))
        admin = _lista(valor.get("puntos_admin"))
        if titulo or puntos:
            salida[idioma] = {"titulo": titulo, "puntos": puntos,
                              "puntos_admin": admin}
    return salida


def _version_num_tupla(v):
    return _version_num(v)


def _orden(n):
    """Orden de presentación: versión descendente y, a igualdad, fecha."""
    return (_version_num(n.get("version")), str(n.get("fecha") or ""))


def _max_vistas(valor):
    try:
        return max(1, min(100, int(valor)))
    except (TypeError, ValueError):
        return 1


def _crear_sin_lock(campos):
    """Crea una novedad. Devuelve (novedad, error)."""
    if not isinstance(campos, dict):
        return None, "datos no válidos"
    if "max_vistas" in campos and campos.get("max_vistas") is not None:
        try:
            int(campos["max_vistas"])
        except (TypeError, ValueError):
            return None, "max_vistas no válido"
    textos = _textos_validos(campos.get("textos"))
    if not textos:
        return None, "falta el título o las viñetas en algún idioma"
    novedades = _leer_store()
    nueva = {
        "id": _nuevo_id(novedades),
        "version": str(campos.get("version") or "").strip()[:20],
        "fecha": str(campos.get("fecha") or "").strip()[:20],
        "activa": bool(campos.get("activa", True)),
        "audiencia": (campos.get("audiencia")
                      if campos.get("audiencia") in AUDIENCIAS else "todos"),
        "max_vistas": _max_vistas(campos.get("max_vistas")),
        "textos": textos,
        "vistas": {},
    }
    novedades.append(nueva)
    _guardar_store(novedades)
    return nueva, ""


def _actualizar_sin_lock(id_, campos):
    """Actualiza una novedad existente. Devuelve (novedad, error).

    Los textos se FUSIONAN por idioma: corregir la nota en español no deja
    la catalana ni la inglesa en blanco (medido: sustituir el bloque entero
    borraba de golpe las traducciones que costó escribir). Si el resultado
    se queda sin ningún idioma con contenido, se rechaza.
    """
    novedades = _leer_store()
    actual = next((n for n in novedades if n.get("id") == id_), None)
    if actual is None:
        return None, "la novedad no existe"
    if "textos" in campos:
        entrantes = campos.get("textos") or {}
        if isinstance(entrantes, dict) and entrantes:
            nuevos = _textos_validos(entrantes)
            fusion = dict(actual.get("textos") or {})
            # Un idioma que llega con contenido sustituye al anterior; uno que
            # llega VACÍO se borra (así el formulario puede limpiar un idioma
            # sin llevarse por delante los demás).
            for idioma in entrantes:
                if idioma in nuevos:
                    fusion[idioma] = nuevos[idioma]
                else:
                    fusion.pop(idioma, None)
            if not fusion:
                return None, "la nota quedaría sin título ni viñetas"
            actual["textos"] = fusion
    for clave in ("version", "fecha"):
        if clave in campos:
            actual[clave] = str(campos.get(clave) or "").strip()[:20]
    if "activa" in campos:
        actual["activa"] = bool(campos.get("activa"))
    if "audiencia" in campos and campos.get("audiencia") in AUDIENCIAS:
        actual["audiencia"] = campos["audiencia"]
    if "max_vistas" in campos:
        try:
            int(campos.get("max_vistas"))
        except (TypeError, ValueError):
            return None, "max_vistas no válido"
        actual["max_vistas"] = _max_vistas(campos.get("max_vistas"))
    _guardar_store(novedades)
    return actual, ""


def _borrar_sin_lock(id_):
    """Borra una novedad. Devuelve True si existía."""
    novedades = _leer_store()
    restantes = [n for n in novedades if n.get("id") != id_]
    if len(restantes) == len(novedades):
        return False
    _guardar_store(restantes)
    return True


def _resolver(n, idioma, es_admin=False):
    """Textos de la novedad en el idioma pedido, con respaldo en español.

    v3.20.14 · «Los textos deben ir en el idioma escogido en la app» (queja del
    propietario: solo salían en español). Si la nota no está escrita en el
    idioma elegido, se traduce UNA VEZ (MyMemory, con respaldo local de Argos,
    y con la misma caché que el CHANGELOG) y se guarda, en lugar de caer al
    español.

    v3.20.23 · si algo no se pudo traducir, se devuelve `aviso_traduccion` para
    que la interfaz lo diga: antes esas viñetas salían en español sin más.
    """
    textos = n.get("textos") or {}
    orden = [idioma] if idioma in textos else []
    orden += [i for i in ("es", "ca", "en") if i != idioma and i in textos]
    if not orden:
        return None
    if idioma not in textos and idioma != "es":
        fuente = textos.get("es") or textos.get(orden[0])
        if fuente:
            base = dict(fuente)
            # Clave de la caché: la nota concreta (su id), no la versión.
            clave = "nota-%s" % (n.get("id") or n.get("version") or "")
            avisos_t, avisos_p, avisos_a = {}, {}, {}
            t = traducir_puntos([fuente.get("titulo") or ""], clave, idioma,
                                avisos_t)
            if t and t[0]:
                base["titulo"] = t[0]
            base["puntos"] = traducir_puntos(fuente.get("puntos") or [], clave,
                                             idioma, avisos_p)
            base["puntos_admin"] = traducir_puntos(fuente.get("puntos_admin") or [],
                                                   clave + "-admin", idioma,
                                                   avisos_a)
            sin_traducir = sum(v.get("sin_traducir", 0)
                               for v in (avisos_t, avisos_p, avisos_a))
            if sin_traducir:
                base["aviso_traduccion"] = aviso_traduccion(idioma)
            salida = base
        else:
            salida = dict(textos[orden[0]])
    else:
        salida = dict(textos[orden[0]])
    # Las notas internas de gestión solo las ve el administrador.
    if not es_admin:
        salida["puntos_admin"] = []
    return salida


def pendiente(usuario, idioma="es", es_admin=False, version_actual=""):
    """La novedad que toca ver a este usuario, o None.

    Respeta `max_vistas` (una nota puede enseñarse más de una vez, por
    ejemplo tras un cambio importante) y la audiencia.
    """
    candidatas = []
    for n in _leer_store():
        if not n.get("activa"):
            continue
        if n.get("audiencia") == "admin" and not es_admin:
            continue
        vistas = (n.get("vistas") or {}).get(usuario, 0)
        if vistas >= _max_vistas(n.get("max_vistas")):
            continue
        if not _resolver(n, idioma, es_admin):
            continue
        candidatas.append(n)
    if not candidatas:
        return None
    candidatas.sort(key=_orden, reverse=True)
    n = candidatas[0]
    salida = _resolver(n, idioma, es_admin)
    salida.update({"id": n.get("id"), "version": n.get("version"),
                   "fecha": n.get("fecha"),
                   "max_vistas": _max_vistas(n.get("max_vistas")),
                   "vistas": (n.get("vistas") or {}).get(usuario, 0)})
    return salida


def historial_store(usuario, idioma="es", es_admin=False, excluir_id=None):
    """Todas las novedades visibles, de más nueva a más antigua."""
    salida = []
    for n in _leer_store():
        if not n.get("activa"):
            continue
        if n.get("audiencia") == "admin" and not es_admin:
            continue
        if n.get("id") == excluir_id:
            continue
        textos = _resolver(n, idioma, es_admin)
        if not textos:
            continue
        salida.append({"id": n.get("id"), "version": n.get("version"),
                       "fecha": n.get("fecha"), "titulo": textos.get("titulo"),
                       "puntos": textos.get("puntos", []),
                       "puntos_admin": textos.get("puntos_admin", [])})
    salida.sort(key=lambda e: (_version_num(e.get("version")),
                               str(e.get("fecha") or "")), reverse=True)
    return salida


def hay_activas():
    """¿Hay novedades activas en el almacén? Decide si manda el almacén o el
    CHANGELOG (así un despliegue sin notas editables sigue mostrando las del
    fichero)."""
    return any(n.get("activa") for n in _leer_store())


def _contar_vista_sin_lock(usuario, id_):
    """Suma una vista a la novedad indicada (o a la que toque)."""
    novedades = _leer_store()
    objetivo = next((n for n in novedades if n.get("id") == id_), None)
    if objetivo is None:
        # Sin id concreto: la que esté pendiente para este usuario.
        p = pendiente(usuario)
        if not p:
            return None
        objetivo = next((n for n in novedades if n.get("id") == p["id"]), None)
        if objetivo is None:
            return None
    vistas = objetivo.setdefault("vistas", {})
    vistas[usuario] = int(vistas.get(usuario, 0)) + 1
    _guardar_store(novedades)
    return objetivo.get("id")

# Auditoria admin 2026-12-23: escritures del magatzem sota candado (dues
# peticions simultànies perdien notes/vistes).
def crear(campos):
    import auth as _a
    with _a._lock:
        return _crear_sin_lock(campos)


def actualizar(id_, campos):
    import auth as _a
    if not isinstance(campos, dict):
        return None, "datos no válidos"
    with _a._lock:
        return _actualizar_sin_lock(id_, campos)


def borrar(id_):
    import auth as _a
    with _a._lock:
        return _borrar_sin_lock(id_)


def contar_vista(usuario, id_):
    import auth as _a
    with _a._lock:
        return _contar_vista_sin_lock(usuario, id_)


def quitar_usuario(usuario):
    """Borra las vistas del usuario (cuenta eliminada)."""
    import auth as _a
    with _a._lock:
        vistas = _leer("novedades_vistas.json", {}) or {}
        vistas.pop(usuario, None)
        _guardar("novedades_vistas.json", vistas)
        novs = _leer_store()
        for n in novs:
            if isinstance(n.get("vistas"), dict):
                n["vistas"].pop(usuario, None)
        _guardar_store(novs)


def migrar_usuario(viejo, nuevo):
    """Las vistas siguen a la cuenta renombrada."""
    import auth as _a
    with _a._lock:
        vistas = _leer("novedades_vistas.json", {}) or {}
        if viejo in vistas:
            vistas[nuevo] = vistas.pop(viejo)
            _guardar("novedades_vistas.json", vistas)
        novs = _leer_store()
        for n in novs:
            v = n.get("vistas")
            if isinstance(v, dict) and viejo in v:
                v[nuevo] = v.pop(viejo)
        _guardar_store(novs)
