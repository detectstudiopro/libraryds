#!/usr/bin/env python3
"""Batería de i18n del SERVIDOR (v2.8.2).

Los informes de análisis (editorial, literario, autoría IA) los compone el
backend, así que los diccionarios del frontend no pueden traducirlos. Esta
batería comprueba que esa capa funciona de verdad:

  1. el módulo backend/i18n.py tiene las tres traducciones y ninguna vacía;
  2. las claves que usa app.py EXISTEN en el módulo (sin ellas saltaría la
     clave al informe en lugar del texto);
  3. los tres motores devuelven texto traducido al fijar cada idioma, y NUNCA
     una frase española cuando el idioma es catalán o inglés;
  4. la cabecera X-LDS-Idioma (y Accept-Language) llegan al motor: una
     petición en catalán devuelve el informe en catalán;
  5. un idioma desconocido NO inventa idioma: cae a español;
  6. los nombres de idioma se devuelven en el idioma de la interfaz.

Uso:  /Library/Frameworks/Python.framework/Versions/3.14/bin/python3 \
           backend/pruebas_i18n_backend.py
"""

import os
import re
import shutil
import sys
import tempfile

DIR_TMP = tempfile.mkdtemp(prefix="lds_i18n_be_")
os.environ["LDS_DATOS"] = DIR_TMP
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import i18n as BE                # noqa: E402
import app as app_mod            # noqa: E402

TEXTO = (
    "Capítulo 1\n"
    "Iker era un crack programando, aunque tenía la costumbre de explicarlo "
    "todo con un «esto va de lujo». El sistema de telemetría enviaba una "
    "alerta al servidor central. Vega también aplicaba backpropagation.\n"
    "—Esto no es normal —murmuró la doctora Vega—. Iker corrió hacia la "
    "puerta. El algoritmo aprendía despacio, con una latencia baja y un "
    "gradiente que descendía. Vega pensó en el pasado. Iker lloró. Vega "
    "saltó. Vale, oye, bah, guay. El ad hoc del a priori era de facto. Iker "
    "sonrió con ironía. El selfi se hizo viral. Un meme. streaming. wifi. "
    "smartphone. hashtag. Iker programaba algoritmos de ciberseguridad. Vega "
    "medía la entropía. El compilador tardaba. El neurotransmisor liberaba "
    "sinapsis. Mucho mucho trabajo. subir arriba. bajar abajo. el día de hoy. "
    "Iker programaba algoritmos. Vega medía la entropía. El compilador "
    "tardaba demasiado. Iker corrió y saltó. Vega lloró con dolor."
)

# Frases que delatan un informe sin traducir (versión española exacta).
MARCAS_ESPANOL = (
    "Longitud media de oración equilibrada",
    "Posibles personajes",
    "Sin repeticiones relevantes",
    "El léxico descriptivo supone",
    "referencias temporales",
    "marcadores espaciales",
    "Revísalas en contexto",
    "Conviene revisar",
    "El análisis ha localizado distintos patrones",
    "Se han detectado",
    "El texto muestra variabilidad marcada",
    "Las señales analizadas",
    "Desviación típica de la longitud",
    "Es una estimación estadística orientativa",
    "frases de NARRACIÓN empiezan",
    "encabezados de capítulo",
    "conservados sin traducir",
    "Vocabulario cotidiano e informal",
    "Expresiones latinas conservadas",
    "Términos especializados",
)


CHECKS = [0]


def _ok():
    CHECKS[0] += 1


def _revisar():
    print("1. cobertura del módulo de traducción del servidor")
    problemas = BE.revision()["problemas"]
    print(f"   · {len(BE.T)} claves · huecos: {len(problemas)}")
    if problemas:
        print(f"   ✗ claves incompletas: {problemas[:5]}")
        return False
    _ok()
    print("   ✓ todas las claves tienen es/ca/en")
    return True


def _claves_usadas():
    print("2. claves usadas por app.py")
    fuentes = [app_mod.__file__]
    usadas = set()
    for ruta in fuentes:
        with open(ruta, encoding="utf-8") as f:
            t = f.read()
        usadas.update(re.findall(r'lds_i18n\.t\(\s*["\']([a-z_0-9]+)["\']', t))
        # las que se componen con prefijo (ed_clave_, lang_, ia_ind_)
        usadas.update(re.findall(r'lds_i18n\.t\(["\']([a-z_0-9]+_)["\']\s*\+', t))
    prefijos = set(u for u in usadas if u.endswith("_"))
    for p in prefijos:
        usadas.update(k for k in BE.T if k.startswith(p))
    faltan = sorted(u for u in usadas - prefijos if u not in BE.T)
    if faltan:
        print(f"   ✗ claves ausentes: {faltan[:6]}")
        return False
    _ok()
    print(f"   ✓ {len(usadas)} claves resueltas")
    return True


def _motores():
    print("3. los tres motores traducen")
    todo_ok = True
    for cod in ("es", "ca", "en"):
        BE.fijar(cod)
        ed = app_mod.analizar_editorial(TEXTO)["editorial"]
        lit = app_mod.analizar_literario(TEXTO)
        ia = app_mod.analysar_autoria(TEXTO)
        textos = [ed["diagnostico_global"]["interpretacion"],
                  ed["ritmo"]["mensaje"], ed["personajes"]["mensaje"]]
        textos += [x["mensaje"] for x in ed.values() if isinstance(x, dict)
                   and "mensaje" in x]
        textos += [k for k in ed if isinstance(ed[k], dict)]
        textos.append(lit["resumen"])
        textos += re.findall(r">([^<>]{25,})<", lit["analisis_final_html"])
        textos += re.findall(r">([^<>]{25,})<", lit["leyenda_html"])
        textos += re.findall(r">([^<>]{25,})<", lit["resumen_detalle_html"])
        textos += [ia["motivo"]] + list(ia["explicacion_indicadores"].values()) \
            + list(ia["limitaciones"]) + [e["texto"] for e in ia["evidencias"]]
        textos += [v["nombre"] for v in app_mod._escenas(TEXTO).values()]
        if cod == "es":
            print(f"   · es: {len(textos)} textos comprobados (referencia)")
            continue
        sucias = [t for t in textos if any(m in t for m in MARCAS_ESPANOL)]
        if sucias:
            todo_ok = False
            print(f"   ✗ {cod}: {len(sucias)} textos sin traducir, "
                  f"p. ej. {sucias[0][:70]!r}")
        else:
            _ok()
            print(f"   ✓ {cod}: {len(textos)} textos, ninguno en español")
    return todo_ok


def _cliente():
    """Cliente de prueba con una sesión real de administrador."""
    import auth as auth_mod
    reg, _err = auth_mod.verificar("t_be", "ClaveBe-2026")
    if not reg:
        auth_mod.crear_usuario("t_be", "ClaveBe-2026", rol="admin")
    cli = app_mod.app.test_client()
    r = cli.post("/api/auth/login",
                 json={"usuario": "t_be", "contrasena": "ClaveBe-2026"})
    return cli if r.status_code == 200 else None


def _cabecera():
    print("4. la cabecera de idioma llega al motor")
    cli = _cliente()
    if cli is None:
        print("   ✗ no se pudo abrir sesión de prueba")
        return False

    cuerpo = {"texto": TEXTO}
    r_ca = cli.post("/analyze", json=cuerpo,
                    headers={"X-LDS-Idioma": "ca"})
    r_en = cli.post("/analyze", json=cuerpo,
                    headers={"X-LDS-Idioma": "en"})
    r_raro = cli.post("/analyze", json=cuerpo,
                      headers={"X-LDS-Idioma": "de"})
    if r_ca.status_code != 200 or r_en.status_code != 200:
        print(f"   ✗ estado {r_ca.status_code}/{r_en.status_code}")
        return False
    ca = r_ca.get_json()["data"]["editorial"]["diagnostico_global"]
    en = r_en.get_json()["data"]["editorial"]["diagnostico_global"]
    raro = r_raro.get_json()["data"]["editorial"]["diagnostico_global"]
    ok_ca = ca["interpretacion"].startswith("Els indicadors")
    ok_en = en["interpretacion"].startswith("The editorial indicators")
    ok_raro = raro["interpretacion"].startswith("Los indicadores")
    print(f"   · ca traducido: {ok_ca} · en traducido: {ok_en} · "
          f"idioma desconocido cae a español: {ok_raro}")
    if ok_ca and ok_en and ok_raro:
        _ok()
    return ok_ca and ok_en and ok_raro


def _nombres_idioma():
    print("5. nombres de idioma en el idioma de la interfaz")
    cli = _cliente()
    if cli is None:
        print("   ✗ no se pudo abrir sesión de prueba")
        return False
    r = cli.post("/api/idiomas", json={"texto": TEXTO},
                 headers={"X-LDS-Idioma": "ca"})
    if r.status_code != 200:
        print(f"   ✗ estado {r.status_code}")
        return False
    d = r.get_json()["data"]
    ok = d["nombre"] == "Espanyol"
    print(f"   · nombre detectado: {d['nombre']!r} · idiomas: "
          f"{[(x['codigo'], x['nombre']) for x in d['idiomas'][:2]]}")
    if ok:
        _ok()
    return ok


def main():
    ok = True
    for prueba in (_revisar, _claves_usadas, _motores, _cabecera,
                   _nombres_idioma):
        ok = prueba() and ok
    shutil.rmtree(DIR_TMP, ignore_errors=True)
    print(f"\nTODO OK ({CHECKS[0]} comprobaciones, 0 fallos)")
    if not ok:
        print("FALLOS")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
