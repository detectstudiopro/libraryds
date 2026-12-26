#!/usr/bin/env python3
"""Proves de l'anàlisi de text estil examen (motor local, sense xarxa).

Textos ca/es/en amb recursos plantats i un fragment de domini públic
(Bécquer). Es verifica: detecció de recursos, cites exactes a tot arreu
(texto[inicio:fin] == fragmento), context no inventat, comentari
redactat en l'idioma del text i contracte d'IA externa (bloquejos +
validació contra evidència amb resposta simulada).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analisis_texto as at  # noqa: E402

OK, FALLOS = [], []


def comprobar(nombre, condicion, detalle=""):
    if condicion:
        OK.append(nombre)
        print("  ✓ %s" % nombre)
    else:
        FALLOS.append((nombre, detalle))
        print("  ✗ %s%s" % (nombre, " — " + detalle if detalle else ""))


def evidencias_exactas(texto, nodo):
    """Tota evidència de l'estructura ha de ser literal i exacta."""
    if isinstance(nodo, dict):
        if {"fragmento", "inicio", "fin"} <= set(nodo):
            if texto[nodo["inicio"]:nodo["fin"]] != nodo["fragmento"]:
                return False
        return all(evidencias_exactas(texto, v) for v in nodo.values())
    if isinstance(nodo, list):
        return all(evidencias_exactas(texto, v) for v in nodo)
    return True


CA = (
    "La Marta va obrir la porta de la casa vella i el vent plorava "
    "entre els arbres del jardí. El seu cor era un mar de records: "
    "havia estimat en Joan amb un amor que encara li cremava, i la "
    "mort d'en Joan li havia deixat una absència que no s'acabava. "
    "Marta caminava com una ombra pel carrer, i la llum de la tarda "
    "lluitava amb la foscor que li creixia a dins. Havia llegit la "
    "carta mil vegades; la carta era l'últim que li quedava d'ell, "
    "i cada nit tornava a la carta com qui torna a una ferida.\n\n"
    "Quina sort, pensava Marta, quina sort tan gran: tot el que "
    "estimava era mort i la casa era buida. Joan li havia promès "
    "que tornaria a la primavera, però la primavera va passar i la "
    "porta va continuar tancada. El silenci de la casa xiuxiuejava "
    "el seu nom, i Marta escoltava el silenci com s'escolta la mar "
    "des de lluny. Per què havia de ser ella qui esperés sempre?\n\n"
    "Aquella nit, Marta va deixar la carta sobre la taula i va obrir "
    "la porta de bat a bat. L'amor no havia mort, va entendre, però "
    "havia canviat de forma: ara era memòria, i la memòria, com la "
    "llum del matí, li permetia continuar vivint amb l'absència de "
    "Joan sense que l'absència la matés a ella."
)

ES = (
    "Lucía guardaba la carta en el cajón de la casa de su madre y la "
    "leía cada noche como quien reza. Su corazón era un espejo roto: "
    "había amado a Tomás con un amor tranquilo y la muerte de Tomás "
    "le había dejado un vacío que el tiempo no llenaba. Lucía "
    "caminaba como una sombra por la calle del pueblo, y la luz de "
    "la tarde peleaba con la oscuridad que le crecía dentro. Había "
    "leído la carta mil veces; la carta era lo último que le quedaba "
    "de él, y volvía a la carta cada noche.\n\n"
    "Qué suerte, pensaba Lucía, qué suerte tan grande: todo lo que "
    "amaba estaba muerto y la casa seguía vacía. El viento lloraba "
    "entre los árboles del jardín y el silencio de la casa "
    "susurraba su nombre. Tomás le había prometido volver en "
    "primavera, pero la primavera pasó y la puerta siguió cerrada. "
    "¿Por qué tenía que ser ella quien esperara siempre?\n\n"
    "Aquella noche, Lucía dejó la carta sobre la mesa y abrió la "
    "puerta de par en par. El amor no había muerto, entendió, pero "
    "había cambiado de forma: ahora era memoria, y la memoria, como "
    "la luz de la mañana, le permitía seguir viviendo con la "
    "ausencia de Tomás sin que la ausencia la matara a ella."
)

EN = (
    "Mary kept the letter in the drawer of her mother's house and "
    "read it every night like a prayer. Her heart was a broken "
    "mirror: she had loved Thomas with a quiet love, and the death "
    "of Thomas had left an absence that time could not fill. Mary "
    "walked like a shadow down the village street, and the light of "
    "the afternoon fought the darkness growing inside her. She had "
    "read the letter a thousand times; the letter was the last "
    "thing she had of him, and she returned to the letter every "
    "night as one returns to a wound.\n\n"
    "How lucky, Mary thought, how lucky indeed: everything she "
    "loved was dead and the house was still empty. The wind wept "
    "among the trees of the garden and the silence of the house "
    "whispered her name. Thomas had promised to return in spring, "
    "but spring went by and the door stayed shut. Why did she "
    "always have to be the one who waited?\n\n"
    "That night, Mary left the letter on the table and opened the "
    "door wide. Love had not died, she understood, but it had "
    "changed its shape: now it was memory, and memory, like the "
    "morning light, let her go on living with the absence of "
    "Thomas without the absence killing her too."
)

# Domini públic: Gustavo Adolfo Bécquer, Rima LIII (fragment).
BECQUER = (
    "Volverán las oscuras golondrinas en tu balcón sus nidos a "
    "colgar, y otra vez con el ala a sus cristales jugando llamarán. "
    "Pero aquellas que el vuelo refrenaban tu hermosura y mi dicha "
    "a contemplar, aquellas que aprendieron nuestros nombres, "
    "¡ésas... no volverán! Volverán las tupidas madreselvas de tu "
    "jardín las tapias a escalar, y otra vez a la tarde aún más "
    "hermosas sus flores se abrirán. Pero aquellas, cuajadas de "
    "rocío cuyas gotas mirábamos temblar y caer como lágrimas del "
    "día, ¡ésas... no volverán!"
)

ESPERADOS = {
    "ca": (CA, {"comparacion", "metafora", "personificacion",
                "hiperbole", "antitesis", "repeticion", "pregunta"},
           "Marta", "1. Tema i subtemes"),
    "es": (ES, {"comparacion", "metafora", "personificacion",
                "hiperbole", "antitesis", "repeticion", "pregunta"},
           "Lucía", "1. Tema y subtemas"),
    "en": (EN, {"comparacion", "metafora", "personificacion",
                "hiperbole", "antitesis", "repeticion", "pregunta"},
           "Mary", "1. Theme and subthemes"),
}


def pruebas_idiomas():
    print("\n═ ca/es/en amb recursos plantats")
    for idioma, (texto, tipos, personaje, titulo) in ESPERADOS.items():
        r, error = at.analizar_texto(texto)
        comprobar("%s: sense error i idioma detectat" % idioma,
                  not error and r["idioma"] == idioma, str(error))
        encontrados = {x["tipo"] for x in r["recursos"]}
        comprobar("%s: recursos plantats detectats" % idioma,
                  tipos <= encontrados,
                  "falten %s" % (tipos - encontrados))
        comprobar("%s: totes les cites exactes" % idioma,
                  evidencias_exactas(texto, r))
        comprobar("%s: personatge principal" % idioma,
                  any(p["nombre"] == personaje for p in r["personajes"]),
                  str([p["nombre"] for p in r["personajes"]]))
        comprobar("%s: tema principal amb evidència" % idioma,
                  r["tema_principal"] is not None
                  and bool(r["tema_principal"]["evidencias"]))
        comprobar("%s: context NO inventat" % idioma,
                  r["contexto"]["determinable"] is False
                  and r["secciones"]["contexto"][0]["tipo"]
                  == "no_encontrado")
        comprobar("%s: comentari redactat en l'idioma, 10 seccions"
                  % idioma,
                  titulo in r["comentario_redactado"]
                  and r["comentario_redactado"].count("\n## ") == 10)
        tipos_afirmacion = {a["tipo"] for sec in r["secciones"].values()
                            for a in sec}
        comprobar("%s: afirmacions marcades (evidència/interpretació/"
                  "candidat)" % idioma,
                  {"evidencia", "interpretacion", "candidato"}
                  <= tipos_afirmacion, str(tipos_afirmacion))
        metaforas = [x for x in r["recursos"] if x["tipo"] == "metafora"]
        comprobar("%s: metàfora com a candidata, no com a fet" % idioma,
                  metaforas and all(x["estado"] == "candidato"
                                    for x in metaforas))


def pruebas_becquer():
    print("\n═ Domini públic (Bécquer, Rima LIII)")
    r, error = at.analizar_texto(BECQUER)
    comprobar("sense error, castellà", not error and r["idioma"] == "es",
              str(error))
    comprobar("cites exactes", evidencias_exactas(BECQUER, r))
    tipos = {x["tipo"] for x in r["recursos"]}
    comprobar("comparació «como lágrimas» detectada",
              "comparacion" in tipos, str(tipos))
    comprobar("exclamació detectada", "exclamacion" in tipos)
    comprobar("context no inventat (no diu segle XIX ni Bécquer)",
              r["contexto"]["determinable"] is False
              and "Bécquer" not in r["comentario_redactado"]
              and "siglo" not in r["comentario_redactado"].lower())


def pruebas_contexto_explicito():
    print("\n═ Context només si el text el dona")
    texto = ("En 1936 la Marta va deixar Girona i va creuar la "
             "frontera amb una maleta de cartró. Marta recordava la "
             "casa del carrer Major, el mercat i la llum de la "
             "tarda, i sabia que la guerra li havia pres la joventut "
             "i l'amor de la seva vida. Cada any, Marta tornava en "
             "secret a mirar la porta tancada de la casa, i cada any "
             "la memòria li feia més mal que l'any anterior, perquè "
             "el temps no cura res: només ensenya a conviure amb "
             "l'absència i amb la mort dels que estimàvem.")
    r, error = at.analizar_texto(texto)
    comprobar("any explícit → context determinable amb pista",
              not error and r["contexto"]["determinable"]
              and r["contexto"]["pistas"][0]["pista"] == "1936")
    comprobar("cites exactes", evidencias_exactas(texto, r))


def pruebas_limites():
    print("\n═ Límits honestos")
    r, error = at.analizar_texto("Massa curt.")
    comprobar("text curt rebutjat", r is None
              and error == "texto_demasiado_corto")
    r, error = at.analizar_texto("x " * 70000)
    comprobar("text massa llarg rebutjat", r is None
              and error == "texto_demasiado_largo")
    r, error = at.analizar_texto(CA, idioma="fr")
    comprobar("idioma no suportat rebutjat",
              error == "idioma_no_soportado")
    # Text sense recursos ni tema clar: no inventa.
    plano = ("El informe describe el procedimiento de registro de "
             "documentos en la oficina central durante el trimestre. "
             "Cada departamento entrega una copia firmada y el archivo "
             "conserva el original en la planta segunda del edificio. "
             "Los formularios se revisan los lunes y se archivan por "
             "orden alfabético en las estanterías del pasillo norte.")
    r, error = at.analizar_texto(plano)
    comprobar("text pla: analitza sense inventar context",
              not error and r["contexto"]["determinable"] is False)
    comprobar("text pla: cites exactes", evidencias_exactas(plano, r))


def pruebas_ia():
    print("\n═ Contracte IA externa (preparat, sense enviar res)")
    p, e = at.preparar_peticion_ia(CA, proveedor="X", modelo="m",
                                   coste_estimado=0.01, techo=0.05,
                                   confirmado=True, modo_privado=True)
    comprobar("mode privat bloqueja", p is None
              and e == "modo_privado_bloquea_ia_externa")
    p, e = at.preparar_peticion_ia(CA, proveedor="X", modelo="m",
                                   coste_estimado=0.01, techo=0.05,
                                   confirmado=False)
    comprobar("sense confirmació bloqueja",
              e == "falta_confirmacion_autor")
    p, e = at.preparar_peticion_ia(CA, coste_estimado=0.01, techo=0.05,
                                   confirmado=True)
    comprobar("sense proveïdor bloqueja", e == "falta_proveedor_o_modelo")
    p, e = at.preparar_peticion_ia(CA, proveedor="X", modelo="m",
                                   coste_estimado=0.10, techo=0.05,
                                   confirmado=True)
    comprobar("cost sobre el sostre bloqueja", e == "coste_supera_techo")
    p, e = at.preparar_peticion_ia(CA, proveedor="X", modelo="m",
                                   coste_estimado=0.01, techo=0.05,
                                   confirmado=True)
    comprobar("petició preparada amb esquema exigit",
              not e and p["proveedor"] == "X"
              and "literalmente" in p["instruccion"])

    # Resposta simulada: una afirmació bona, una amb cita inventada,
    # una d'evidència sense cita i una interpretació sense cita.
    ini = CA.index("com una ombra")
    simulada = {"afirmaciones": [
        {"seccion": "estilo_recursos", "tipo": "evidencia",
         "texto": "Comparació de la protagonista amb una ombra.",
         "citas": [{"fragmento": "com una ombra", "inicio": ini,
                    "fin": ini + len("com una ombra")}]},
        {"seccion": "contexto", "tipo": "evidencia",
         "texto": "Text del segle XIX.",
         "citas": [{"fragmento": "segle XIX", "inicio": 0, "fin": 9}]},
        {"seccion": "tema", "tipo": "evidencia",
         "texto": "El tema és l'amor.", "citas": []},
        {"seccion": "interpretacion", "tipo": "interpretacion",
         "texto": "Lectura: el dol es transforma en memòria.",
         "citas": []},
        {"seccion": "inventada", "tipo": "evidencia",
         "texto": "?", "citas": []},
    ]}
    v = at.validar_respuesta_ia(simulada, CA)
    comprobar("validació: accepta la bona i la interpretació",
              len(v["aceptadas"]) == 2, str(v))
    motivos = {x["motivo"] for x in v["rechazadas"]}
    comprobar("validació: rebutja cita inventada, sense cita i secció",
              motivos == {"cita_inventada_o_desplazada", "sin_cita_exacta",
                          "seccion_desconocida"}, str(motivos))
    v2 = at.validar_respuesta_ia({"no": "esquema"}, CA)
    comprobar("validació: esquema invàlid rebutjat",
              v2["rechazadas"][0]["motivo"] == "esquema_invalido")


if __name__ == "__main__":
    pruebas_idiomas()
    pruebas_becquer()
    pruebas_contexto_explicito()
    pruebas_limites()
    pruebas_ia()
    print("\n%d OK, %d fallos" % (len(OK), len(FALLOS)))
    sys.exit(1 if FALLOS else 0)
