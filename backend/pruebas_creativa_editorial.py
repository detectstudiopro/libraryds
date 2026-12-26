#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Pruebas Fase 5 (ayuda creativa) + Fase 6 (salida editorial).

Sin red, sin IA externa real (solo respuestas simuladas), sin tocar
producción ni ningún manuscrito: todo el texto es inventado para la prueba.

Uso: python3 backend/pruebas_creativa_editorial.py
"""
import io
import os
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import ayuda_creativa as AC          # noqa: E402
import salida_editorial as SE        # noqa: E402

OK, FALLO = [], []


def ok(nombre, cond, detalle=""):
    (OK if cond else FALLO).append(nombre)
    print("  %s %s%s" % ("✔" if cond else "✗", nombre,
                         (" — " + detalle) if detalle and not cond else ""))


def seccion(t):
    print("\n" + "─" * 74 + "\n  " + t + "\n" + "─" * 74)


# ─────────────────────────────────────────────────────────────────────────────
seccion("1. Fase 5 · solicitudes y límite (nunca la novela entera)")
# ─────────────────────────────────────────────────────────────────────────────
s = AC.crear_solicitud("Jo miro el mar i penso en la Marta.", "persona", "ca")
ok("solicitud creada con hechos", s["estado"] == "solicitud_creada"
   and "Marta" in s["hechos"]["nombres"])
larga = AC.crear_solicitud("paraula " * (AC.LIMITE_PALABRAS + 1),
                           "reescribir_escena", "ca")
ok("novela entera rechazada con error claro",
   larga["estado"] == "error" and "mai la novel·la sencera" in larga["error"])
ok("tipo desconocido rechazado",
   AC.crear_solicitud("text", "escriu_tot", "ca")["estado"] == "error")
ok("fragmento vacío rechazado",
   AC.crear_solicitud("  ", "persona", "es")["estado"] == "error")

# ─────────────────────────────────────────────────────────────────────────────
seccion("2. Fase 5 · transformaciones locales ca/es/en (borrador mecánico)")
# ─────────────────────────────────────────────────────────────────────────────
casos = [
    ("ca", "Jo miro el port i penso en la Marta. «Jo no vinc», va dir.",
     "persona", {"persona_destino": "ell"}, "Ell mira", "«Jo no vinc»"),
    ("ca", "Ella mira el port i pensa en la Marta.",
     "persona", {"persona_destino": "jo"}, "Jo miro", None),
    ("es", "Yo miro el puerto y pienso en Marta. «Yo no voy», dijo.",
     "persona", {"persona_destino": "ella"}, "Ella mira", "«Yo no voy»"),
    ("en", "I look at the harbour and think of Marta. \"I won't go.\"",
     "persona", {"persona_destino": "she"}, "She looks", "\"I won't go.\""),
    ("ca", "La Marta mira el mar i camina cap al far.",
     "tiempo", {"tiempo_destino": "pasado"}, "mirava", None),
    ("es", "Marta miraba el mar y caminaba hacia el faro.",
     "tiempo", {"tiempo_destino": "presente"}, "Marta mira", None),
    ("en", "Marta looks at the sea and walks to the lighthouse.",
     "tiempo", {"tiempo_destino": "pasado"}, "looked", None),
]
for idioma, texto, tipo, opciones, esperado, dialogo in casos:
    sol = AC.crear_solicitud(texto, tipo, idioma, opciones)
    p = AC.propuesta_local(sol)
    ok("%s %s → «%s»" % (idioma, tipo, esperado),
       p["estado"] == "pendiente_aprobacion"
       and esperado in p["texto_propuesto"]
       and p["origen"] == "local_mecanico" and p["sustituciones"]
       and p["diff"]["resumen"]["cambio"] and not p["insertado"],
       str(p)[:200])
    if dialogo:
        ok("%s diálogo intacto" % idioma, dialogo in p["texto_propuesto"])
    ok("%s aviso de borrador mecánico" % idioma,
       any("mecànic" in a or "mecánico" in a or "mechanical" in a
           for a in p["avisos"]))

sin = AC.propuesta_local(AC.crear_solicitud(
    "El cel era gris sobre les teulades del poble.", "persona", "ca"))
ok("sin sustituciones: no disfraza el mismo texto",
   sin["estado"] in ("sin_cambios", "pendiente_aprobacion")
   and (sin["estado"] == "sin_cambios" or sin["sustituciones"]))

# ─────────────────────────────────────────────────────────────────────────────
seccion("3. Fase 5 · lo que las reglas no pueden hacer: necesita_motor")
# ─────────────────────────────────────────────────────────────────────────────
for tipo in ("reescribir_escena", "parrafo_alternativo", "punto_de_vista"):
    p = AC.propuesta_local(AC.crear_solicitud(
        "La Marta va entrar a la cuina. Tot era igual que sempre, "
        "i tanmateix res no era igual.", tipo, "ca"))
    ok("%s → necesita_motor con diagnóstico" % tipo,
       p["estado"] == "necesita_motor" and p["diagnostico"]["frases"] == 2
       and not p["insertado"])

ap = AC.propuesta_local(AC.crear_solicitud(
    "Era un matí com qualsevol altre al poble. La Marta va obrir la "
    "finestra i va respirar. «Avui no», va dir en veu baixa. "
    "Després va baixar les escales.", "apertura", "ca"))
ok("apertura: reordena el gancho sin escribir palabras nuevas",
   ap["estado"] == "pendiente_aprobacion"
   and ap["texto_propuesto"].startswith("«Avui no»")
   and ap["origen"] == "local_reorden", str(ap)[:200])

# ─────────────────────────────────────────────────────────────────────────────
seccion("4. Fase 5 · contrato externo: bloqueos y validación simulada")
# ─────────────────────────────────────────────────────────────────────────────
privada = AC.crear_solicitud("Jo miro el mar amb la Marta, 3 cops.",
                             "reescribir_escena", "ca", modo_privado=True)
envio = AC.preparar_envio_externo(privada, proveedor="X",
                                  coste_estimado=0.01, techo=0.10,
                                  confirmado=True)
ok("modo privado bloquea aunque haya confirmación",
   envio["estado"] == "bloqueado_privado" and not envio["enviado"])

publica = AC.crear_solicitud("Jo miro el mar amb la Marta, 3 cops.",
                             "reescribir_escena", "ca", modo_privado=False)
ok("sin confirmar bloquea",
   AC.preparar_envio_externo(publica)["estado"] == "bloqueado_sin_confirmar")
ok("coste sobre el techo bloquea",
   AC.preparar_envio_externo(publica, "X", 0.50, 0.10, True)["estado"]
   == "bloqueado_techo")
paquete = AC.preparar_envio_externo(publica, "ProveïdorSimulat", 0.02, 0.10,
                                    True)
ok("paquete preparado, NO enviado, con hechos y esquema en el prompt",
   paquete["estado"] == "preparat_no_enviat" and not paquete["enviado"]
   and "Marta" in paquete["prompt"] and "hechos_nuevos" in paquete["prompt"])

simulada = {"variantes": [
    {"texto": "Miro el mar amb la Marta, 3 cops, i el mar em mira a mi.",
     "ventajas": ["tanca el cercle"], "riesgos": ["una mica cursi"],
     "hechos_nuevos": []},
    {"texto": "El mar, 3 cops, sense ningú més.",
     "ventajas": [], "riesgos": [], "hechos_nuevos": ["soledat nova"]}]}
val = AC.validar_respuesta_externa(publica, simulada)
ok("respuesta simulada válida → 2 propuestas con diff",
   val["estado"] == "propuestas_validadas" and len(val["propuestas"]) == 2
   and all(p["diff"]["resumen"]["cambio"] for p in val["propuestas"]))
ok("hecho perdido detectado (Marta en la variante 2)",
   val["propuestas"][1]["hechos_perdidos"]["nombres"] == ["Marta"])
ok("hecho nuevo marcado como propuesta en avisos",
   any("soledat nova" in a for a in val["propuestas"][1]["avisos"]))
ok("JSON roto → respuesta_invalida",
   AC.validar_respuesta_externa(publica, "{no json")["estado"]
   == "respuesta_invalida")
ok("sin variantes → respuesta_invalida",
   AC.validar_respuesta_externa(publica, {"variantes": []})["estado"]
   == "respuesta_invalida")

# ─────────────────────────────────────────────────────────────────────────────
seccion("5. Fase 5 · decisión del autor: registro, nunca inserción")
# ─────────────────────────────────────────────────────────────────────────────
prop = val["propuestas"][0]
reg = AC.decidir(prop, "aceptar", fecha="2026-12-23")
ok("aceptar registra fragmento y origen, sin insertar",
   reg["estado"] == "aceptada" and reg["origen"] == "externo"
   and reg["texto_final"] == prop["texto_propuesto"]
   and not reg["insertado"] and reg["huella_final"])
reg2 = AC.decidir(prop, "editar", texto_editado="Text meu, editat.")
ok("editar guarda el texto del autor",
   reg2["estado"] == "aceptada_editada"
   and reg2["texto_final"] == "Text meu, editat.")
ok("editar sin texto → error",
   AC.decidir(prop, "editar")["estado"] == "error")
reg3 = AC.decidir(prop, "rechazar")
ok("rechazar no deja texto final",
   reg3["estado"] == "rechazada" and reg3["texto_final"] is None)

# ─────────────────────────────────────────────────────────────────────────────
seccion("6. Fase 6 · vista de lectura papel / EPUB y avisos")
# ─────────────────────────────────────────────────────────────────────────────
LIBRO = {
    "titulo": "El far de les hores", "autor": "Autora Exemple",
    "idioma": "ca",
    "capitulos": [
        {"titulo": "Capítol 1. La tornada",
         "texto": "La Marta va tornar al poble després de deu anys "
                  "d'absència i el far continuava allà, pacient, com si "
                  "l'hagués estat esperant tota la vida sencera.\n\n"
                  "Va caminar pel moll amb la maleta a la mà i va "
                  "comptar les barques: dotze, com sempre, ni una més."},
        {"titulo": "Capítol 2. La carta",
         "texto": "La carta era sobre la taula de la cuina, sense remitent "
                  "i amb la lletra tremolosa de la seva àvia, que feia "
                  "anys que no escrivia a ningú del poble.\n\n"
                  "La Marta la va obrir a poc a poc, amb por i amb una "
                  "alegria estranya que no sabia explicar a ningú."},
    ],
}
papel = SE.vista_lectura_html(LIBRO, "papel", tamano="6x9")
ok("papel: @page 6x9, cabecera, numeración, sangría",
   "@page" in papel["html"] and "6in" in papel["html"]
   and "counter(page)" in papel["html"] and "text-indent" in papel["html"]
   and "El far de les hores" in papel["html"])
ok("papel declara fiel vs aproximado",
   papel["fidelidad"]["fiel"] and papel["fidelidad"]["aproximado"])
epub_html = SE.vista_lectura_html(LIBRO, "epub")
ok("epub html: índice navegable con anclas",
   'href="#cap-1"' in epub_html["html"] and 'id="cap-2"' in epub_html["html"]
   and "max-width: 38em" in epub_html["html"])

def tipos_aviso(libro, indice=None):
    return {a["tipo"] for a in SE.avisos_maquetacion(libro, indice)}

ok("aviso título huérfano / capítulo corto",
   "titulo_huerfano_probable" in tipos_aviso(
       {"capitulos": [{"titulo": "Curt", "texto": "Tres paraules només."}]}))
ok("aviso imagen que parte una frase",
   "imagen_parte_frase" in tipos_aviso({"capitulos": [
       {"titulo": "X", "texto": "La Marta va obrir la porta "
                                "[imatge: el far] i va sortir corrents "
                                "cap al moll sense mirar enrere mai més."}]}))
ok("aviso texto solo en imagen",
   "texto_solo_en_imagen" in tipos_aviso({"capitulos": [
       {"titulo": "X", "texto": "Un paràgraf sencer i correcte aquí.\n\n"
                                "[imatge: text de la carta escanejada]"}]}))
ok("aviso índice desajustado",
   "indice_desajustado" in tipos_aviso(LIBRO, indice=["Un", "Dos", "Tres"]))
ok("índice correcto no avisa",
   "indice_desajustado" not in tipos_aviso(
       LIBRO, indice=[c["titulo"] for c in LIBRO["capitulos"]]))
ok("aviso caracteres de riesgo y título duplicado",
   {"caracteres_riesgo", "titulo_duplicado"} <= tipos_aviso(
       {"capitulos": [{"titulo": "X", "texto": "text � trencat " * 10},
                      {"titulo": "X", "texto": "altre text sencer " * 10}]}))

# ─────────────────────────────────────────────────────────────────────────────
seccion("7. Fase 6 · EPUB real y portada PIL local")
# ─────────────────────────────────────────────────────────────────────────────
portada = SE.generar_portada("El far de les hores", "Autora Exemple",
                             subtitulo="Una novel·la del retorn",
                             estilo="tipografica", paleta="nit",
                             destino="epub")
ok("portada EPUB 1600×2560, PNG, contraste ≥4.5",
   portada["medidas"]["ancho"] == 1600
   and portada["medidas"]["alto"] == 2560
   and portada["png_bytes"][:8] == b"\x89PNG\r\n\x1a\n"
   and portada["contraste_texto_fondo"] >= 4.5)
ok("miniatura 120 px y título legible en miniatura",
   portada["medidas"]["miniatura"][0] == 120
   and portada["medidas"]["titulo_en_miniatura_px"] >= 7
   and len(portada["miniatura_png_bytes"]) < len(portada["png_bytes"]))
ok("derechos registrados: todo local, sin imágenes externas",
   portada["registro_derechos"]["imagenes_externas"] == []
   and "local" in portada["registro_derechos"]["origen"])

papel_portada = SE.generar_portada("El far de les hores", "Autora Exemple",
                                   estilo="minimalista", paleta="paper",
                                   destino="papel")
ok("portada papel 1800×2700 con aviso de sangrado/lomo",
   papel_portada["medidas"]["ancho"] == 1800
   and any("sangrado" in a for a in papel_portada["avisos"]))

mala = SE.generar_portada("Títol", "Autor", paleta_personalizada={
    "fondo": (200, 200, 200), "texto": (190, 190, 190),
    "acento": (180, 180, 180)})
ok("paleta ilegible corregida y avisada",
   mala["contraste_texto_fondo"] >= 4.5
   and any("Contraste" in a for a in mala["avisos"]))
ok("contraste WCAG blanco/negro = 21",
   SE.contraste_wcag((255, 255, 255), (0, 0, 0)) == 21.0)

epub = SE.generar_epub(LIBRO, portada_png=portada["png_bytes"])
z = zipfile.ZipFile(io.BytesIO(epub["epub_bytes"]))
nombres = z.namelist()
ok("EPUB: mimetype primero sin comprimir",
   nombres[0] == "mimetype"
   and z.getinfo("mimetype").compress_type == zipfile.ZIP_STORED
   and z.read("mimetype") == b"application/epub+zip")
ok("EPUB: container, OPF, nav y capítulos",
   {"META-INF/container.xml", "OEBPS/content.opf", "OEBPS/nav.xhtml",
    "OEBPS/cap-001.xhtml", "OEBPS/cap-002.xhtml",
    "OEBPS/portada.png"} <= set(nombres))
opf = z.read("OEBPS/content.opf").decode("utf-8")
nav = z.read("OEBPS/nav.xhtml").decode("utf-8")
ok("EPUB: OPF con título/autor/idioma y nav enlazado",
   "El far de les hores" in opf and "Autora Exemple" in opf
   and "<dc:language>ca</dc:language>" in opf
   and 'href="cap-001.xhtml"' in nav)

# ─────────────────────────────────────────────────────────────────────────────
seccion("8. Fase 6 · piezas ca/es/en y sinopsis extractiva con evidencia")
# ─────────────────────────────────────────────────────────────────────────────
for idioma in ("ca", "es", "en"):
    libro = dict(LIBRO, idioma=idioma)
    res = SE.piezas_libro(libro)
    tipos = {p["tipo"] for p in res["piezas"]}
    ok("%s: todas las piezas" % idioma,
       {"prologo_autor", "carta_lectores", "nota_autor", "dedicatoria",
        "agradecimientos", "biografia", "epilogo", "sinopsis_corta",
        "sinopsis_larga", "contraportada"} <= tipos)
    ok("%s: plantillas marcadas y editables" % idioma,
       all(p["editable"] and p["origen"] for p in res["piezas"]))

res = SE.piezas_libro(LIBRO)
sin = next(p for p in res["piezas"] if p["tipo"] == "sinopsis_corta")
texto_libro = " ".join(c["texto"] for c in LIBRO["capitulos"])
ok("sinopsis extractiva: frases literales del texto",
   sin["origen"] == "extractiva_del_texto" and sin["evidencia"]
   and all(e["frase"] in texto_libro for e in sin["evidencia"]))
ok("sinopsis con evidencia de capítulo y posición",
   all(e["capitulo"] in (1, 2) and e["posicion_en_capitulo"] >= 0
       for e in sin["evidencia"]))
contra = next(p for p in res["piezas"] if p["tipo"] == "contraportada")
ok("contraportada = plantilla + extractiva, marcado",
   contra["origen"] == "plantilla+extractiva"
   and sin["texto"] in contra["texto"])
vacia = SE.piezas_libro({"titulo": "X", "autor": "Y", "idioma": "ca",
                         "capitulos": [{"titulo": "C", "texto": "Hola."}]})
sin_vacia = next(p for p in vacia["piezas"] if p["tipo"] == "sinopsis_corta")
ok("sin texto aprovechable: sinopsis vacía avisada, no inventada",
   sin_vacia["texto"] == "" and sin_vacia["aviso"])

print("\n" + "─" * 74)
print("  %d ✔ · %d ✗" % (len(OK), len(FALLO)))
if FALLO:
    print("  FALLOS:")
    for f in FALLO:
        print("   - " + f)
sys.exit(1 if FALLO else 0)
