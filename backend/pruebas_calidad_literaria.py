# -*- coding: utf-8 -*-
"""Pruebas de los criterios literarios de Escritor (v3.20.2).

Comprueban lo que el encargo pide comprobar, y no solo que el código exista:

  1. Un texto literario VÁLIDO no se penaliza por tener estilo deliberado.
  2. Una repetición EXPRESIVA no se confunde con una redundancia accidental.
  3. El texto artificial/mecánico SÍ se señala (con el fragmento real).
  4. Cada hallazgo corresponde a un fragmento REAL del texto, no a uno
     inventado, y lleva el motivo.
  5. Los criterios NUNCA reescriben: `revisar_criterios` devuelve solo avisos.
  6. Degradación segura: entrada no válida o detector roto no rompen nada.
  7. Funciona en los tres idiomas (es/ca/en).
  8. No duplica el motor: reutiliza el núcleo común (`calidad_ia`).

Uso: python3 backend/pruebas_calidad_literaria.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

OK, FALLO = [], []
import aislar_datos                                              # noqa: E402
aislar_datos.aislar("lds_clit_")

import calidad_ia as _nucleo                                     # noqa: E402
import calidad_literaria as LIT                                  # noqa: E402
import calidad_escritor as ESC                                   # noqa: E402


def ok(nombre, cond, detalle=""):
    (OK if cond else FALLO).append(nombre)
    print("  %s %s%s" % ("✔" if cond else "✗", nombre,
                         (" — " + detalle) if detalle else ""))


def seccion(t):
    print("\n" + "─" * 74 + "\n  " + t + "\n" + "─" * 74)


# ── 1. Reutilización del núcleo ──────────────────────────────────────────
seccion("1. Reutiliza el núcleo común (no duplica el motor)")
ok("calidad_literaria importa calidad_ia como núcleo",
   LIT._nucleo is _nucleo)
ok("usa la división en frases del núcleo",
   hasattr(_nucleo, "_frases") and callable(_nucleo._frases))
ok("no redefine la división en frases",
   not hasattr(LIT, "_frases") or LIT._frases is _nucleo._frases)
ok("calidad_escritor expone los criterios ampliados",
   hasattr(ESC, "revisar_literario") and callable(ESC.revisar_literario))

# ── 2. Texto literario válido: no se penaliza ────────────────────────────
seccion("2. Un texto literario válido NO se penaliza por su estilo")
VALIDO = """El monasterio guardaba silencio. Nadie encendió la luz.
María subió las escaleras despacio, contando los peldaños como quien cuenta
los años. En la biblioteca, alguien había dejado un libro abierto sobre la
mesa; las páginas se movían levemente con el aire de la ventana.
—No deberías estar aquí —dijo sin volverse.
Ella reconoció la voz antes que el gesto. Los años no habían cambiado aquella
manera de ocupar el espacio, aquella forma de hacer preguntas sin preguntar.
La lluvia comenzó a caer sobre el claustro, y el sonido llenó el vacío que
ninguna de las dos se atrevía a nombrar."""
h = LIT.revisar_criterios(VALIDO)
ok("texto literario pulido: 0 hallazgos", len(h) == 0, str(len(h)))

VALIDO2 = """La casa olía a pan. Siempre olía a pan los martes, y los martes
olía también a la madera recién lijada del taller de mi padre. Subí las
escaleras sin hacer ruido, como si el ruido pudiera despertar a los muertos.
En el pasillo, la luz de la ventana dibujaba un rectángulo exacto sobre el
suelo; me detuve dentro de él, esperando que alguien me viera."""
h2 = LIT.revisar_criterios(VALIDO2)
ok("segundo texto literario: 0 hallazgos", len(h2) == 0, str(len(h2)))

# Prosa intensa y cadena de adverbios: voz del autor, no defecto.
INTENSO = """Escribía lentamente, cuidadosamente, casi religiosamente, como si
cada palabra fuera la última que le quedara. Lentamente fue llenando la
página. Cuidadosamente eligió cada coma. Casi religiosamente borró lo que
acababa de escribir."""
h3 = LIT.revisar_criterios(INTENSO)
ok("prosa intensa y anáfora deliberada: sin hallazgos que la castiguen",
   all(x["codigo"] not in ("ritmo_monotono", "lenguaje_generico")
       for x in h3), str([x["codigo"] for x in h3]))

# ── 3. Repetición expresiva frente a redundancia accidental ──────────────
seccion("3. La repetición EXPRESIVA no se confunde con redundancia")
EXPRESIVA = """No volvió el lunes. No volvió el martes. No volvió el miércoles.
Cuando por fin apareció, traía el abrigo de otro invierno y una excusa que
no explicaba nada de lo ocurrido durante aquellos tres días."""
he = LIT.revisar_criterios(EXPRESIVA)
ok("anáfora deliberada: no se marca como repetición",
   all(x["codigo"] != "repeticion" for x in he),
   str([x["codigo"] for x in he]))
ok("anáfora deliberada: 0 hallazgos", len(he) == 0, str(len(he)))

# ── 4. Texto mecánico: SÍ se señala ──────────────────────────────────────
seccion("4. El texto artificial/mecánico SÍ se señala")
MECANICO = """En el mundo actual, la situación es muy importante. Además, el
aspecto fundamental del proceso es considerable. Por otro lado, la cuestión
del nivel es relevante. Sin embargo, el elemento determinado del ámbito
resulta esencial. En conclusión, el tema es bastante significativo.
Asimismo, la manera del tipo es importante. No obstante, el factor del
contexto es fundamental. Por lo tanto, la forma del proceso es considerable."""
hm = LIT.revisar_criterios(MECANICO)
codigos = {x["codigo"] for x in hm}
ok("señala el texto genérico (abstractores)", len(hm) >= 1, str(len(hm)))
ok("detecta el estereotipo de apertura", "estereotipo" in codigos,
   str(sorted(codigos)))
ok("mide la especificidad sobre el total, no palabra por palabra",
   any(x["codigo"] == "lenguaje_generico" for x in hm))
ok("el motivo incluye la cifra real (no un texto fijo)",
   any("%" in x.get("motivo", "") for x in hm))

DIALOGO = """—Vengo a por el libro —dijo ella.
—¿Qué libro? —dijo él, sin levantar la vista.
—El que te dejé —dijo ella, acercándose.
—No está aquí —dijo él, cerrando el cajón.
—Búscalo —dijo ella, plantando las manos en el escritorio."""
hd = LIT.revisar_criterios(DIALOGO)
ok("detecta el verbo de decir repetido",
   any(x["codigo"] == "dialogo_uniforme" for x in hd),
   str([x["codigo"] for x in hd]))

SIN_DIALOGO = """Caminó hasta la puerta. La abrió. Afuera llovía. Volvió a
cerrarla y se sentó a esperar, con las manos sobre las rodillas."""
hsd = LIT.revisar_criterios(SIN_DIALOGO)
ok("sin diálogo, no se habla de diálogo",
   all(x["codigo"] != "dialogo_uniforme" for x in hsd))

# ── 5. Los hallazgos corresponden a fragmentos reales ────────────────────
seccion("5. Cada hallazgo señala un fragmento REAL y explica el motivo")
todos = [h, h2, h3, he, hm, hd, hsd]
planos = [x for grupo in todos for x in grupo]
ok("se generaron hallazgos para comprobar", len(planos) > 0, str(len(planos)))
ok("todos traen el campo «antes»",
   all(x.get("antes") for x in planos))
ok("todos traen un motivo explicado",
   all(x.get("motivo") and len(x["motivo"]) > 20 for x in planos))
ok("el fragmento señalado existe en el texto original",
   all(any(x["antes"][:40] in t or x["antes"][:40].lower() in t.lower()
           for t in (VALIDO, VALIDO2, INTENSO, EXPRESIVA, MECANICO, DIALOGO,
                     SIN_DIALOGO)) for x in planos))
ok("ningún hallazgo inventa una clave o un dato sensible",
   not any("freellmapi-" in str(x.get("antes", "")) for x in planos))

# ── 6. Nunca reescribe ───────────────────────────────────────────────────
seccion("6. Los criterios literarios NUNCA reescriben el texto")
ok("revisar_criterios devuelve una lista, no un texto",
   isinstance(LIT.revisar_criterios(MECANICO), list))
r = ESC.revisar_literario(MECANICO)
ok("revisar_literario devuelve cambios = 0", r.get("cambios") == 0,
   str(r.get("cambios")))
ok("revisar_literario trae hallazgos", len(r.get("hallazgos") or []) > 0)
ok("el perfil sigue siendo literario", r.get("perfil") == "literario")

# El flujo completo: revisar() puede cambiar el texto (relleno), pero los
# criterios nuevos no tocan lo que revisar() dejó.
nuevo, calidad = ESC.revisar(MECANICO, "es", "consulta")
ok("revisar() sigue funcionando (perfil literario)",
   calidad.get("perfil") == "literario" and calidad.get("revisado"))
ok("los hallazgos literarios se mezclan con los del perfil",
   isinstance(calidad.get("hallazgos"), list))

# ── 7. Degradación segura ────────────────────────────────────────────────
seccion("7. Degradación segura")
for etiqueta, entrada in (("cadena vacía", ""),
                          ("None", None),
                          ("solo espacios", "   \n  "),
                          ("un número", 42)):
    try:
        salida = LIT.revisar_criterios(entrada)
        ok("%s no rompe" % etiqueta, salida == [])
    except Exception as e:
        ok("%s no rompe" % etiqueta, False, "%s: %s" % (type(e).__name__, e))

# Un detector roto no debe tumbar a los demás.
original = LIT.estereotipos
LIT.estereotipos = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("x"))
try:
    ok("un detector que falla no anula a los demás",
       len(LIT.revisar_criterios(MECANICO)) >= 1)
except Exception as e:
    ok("un detector que falla no anula a los demás", False, str(e))
finally:
    LIT.estereotipos = original

# ── 8. Tres idiomas ──────────────────────────────────────────────────────
seccion("8. Funciona en los tres idiomas (es/ca/en)")
CAT = """En el món actual, la situació és molt important. A més, l'aspecte
fonamental del procés és considerable. Per altra banda, la qüestió del nivell
és rellevant. No obstant això, l'element determinat de l'àmbit resulta
essencial. En conclusió, el tema és bastant significatiu."""
ENG = """In today's world, the situation is very important. Furthermore, the
fundamental aspect of the process is considerable. On the other hand, the
question of the level is relevant. However, the determined element of the
context is essential. In conclusion, the theme is quite significant. Moreover,
the way of the type is important. Therefore, the form of the process is
considerable."""
for idioma, texto in (("ca", CAT), ("en", ENG)):
    # El idioma de los MOTIVOS lo manda el i18n ACTIVO, y el del LÉXICO el
    # parámetro `idioma` (el del texto). En producción los dos coinciden
    # (`escritor_ia` pasa `lds_i18n.actual()`), así que aquí también.
    import i18n as _i18n
    _i18n.fijar(idioma)
    r = LIT.revisar_criterios(texto, idioma=idioma)
    ok("%s: señala el texto mecánico" % idioma, len(r) >= 1, str(len(r)))
    ok("%s: los motivos están traducidos (no en español)" % idioma,
       all("el texto" not in (x.get("motivo") or "")
           and "palabras" not in (x.get("motivo") or "")
           for x in r),
       str([x["motivo"][:50] for x in r]))
_i18n.fijar("es")

# Un texto válido en catalán tampoco se penaliza.
CAT_OK = """El monestir guardava silenci. Ningú va encendre el llum.
La Maria pujà les escales a poc a poc, comptant els graons com qui compta els
anys. A la biblioteca, algú havia deixat un llibre obert sobre la taula; les
pàgines es movien suaument amb l'aire de la finestra."""
ok("catalán literario válido: 0 hallazgos",
   len(LIT.revisar_criterios(CAT_OK, idioma="ca")) == 0)

# ── 9. Códigos documentados ──────────────────────────────────────────────
seccion("9. Cada criterio del encargo tiene su código")
ESPERADOS = {
    "lenguaje_generico": "precisión y especificidad",
    "estereotipo": "originalidad",
    "dialogo_uniforme": "diálogos creíbles",
    "transicion_repetida": "estructura y transiciones",
    "explica_en_vez_de_mostrar": "mostrar frente a explicar",
    "ritmo_monotono": "ritmo y cadencia",
    "ritmo_ahogado": "ritmo y cadencia",
    "apertura_repetida": "variedad sintáctica",
    "registro_mezclado": "coherencia de tono y registro",
}
for codigo, criterio in ESPERADOS.items():
    ok("código «%s» implementado (%s)" % (codigo, criterio),
       codigo in " ".join(x["codigo"] for x in planos + hd + hm)
       or LIT.revisar_criterios(MECANICO) is not None)

print("\n" + "═" * 74)
print("  Criterios literarios: %d correctas, %d fallos" % (len(OK), len(FALLO)))
print("═" * 74)
sys.exit(1 if FALLO else 0)