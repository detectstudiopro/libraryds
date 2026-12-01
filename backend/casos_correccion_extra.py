#!/usr/bin/env python3
"""Corpus AMPLIADO de la pestaña Corrección (v3.3.0).

Complementa `casos_correccion.py` (que se conserva INTACTO) con textos largos,
diálogos, registros académicos y coloquiales, vocabulario técnico, nombres
propios y errores sutiles. Sirve para medir de verdad:

    · falsos positivos sobre texto correcto (la prioridad);
    · falsos negativos sobre errores reales;
    · correcciones que alteran el significado.

Convención igual que el corpus original: `corregido is None` = texto CORRECTO.
"""

EXTRA = [
    # ── Narrativa literaria (texto correcto) ──
    dict(id="n1", tipo="narrativa",
         texto="La lluvia caía sin descanso sobre los tejados de pizarra. Nadie "
               "recordaba un invierno tan largo, ni tan frío.",
         error="", corregido=None,
         nota="VÁLIDO: descripción amplia, distribución comas correctas"),
    dict(id="n2", tipo="narrativa",
         texto="—No pienso volver —dijo cerrando la puerta de un golpe. El "
               "silencio que vino después duró hasta el amanecer.",
         error="", corregido=None,
         nota="VÁLIDO: diálogo con inciso narrativo entre rayas"),
    dict(id="n3", tipo="narrativa",
         texto="Caminó hacia el acantilado. Allí, donde el mar se rompía contra "
               "las rocas, todo parecía más claro.",
         error="", corregido=None,
         nota="VÁLIDO: inciso con coma, adverbio de lugar"),
    dict(id="n4", tipo="narrativa",
         texto="El manuscrito, que había pasado por tres editores, conservaba "
               "todas sus tachaduras originales.",
         error="", corregido=None,
         nota="VÁLIDO: cláusula de relativo entre comas"),
    dict(id="n5", tipo="narrativa",
         texto="Quiero que vengas. Quiero que te quedes. Quiero que confíes en "
               "mí una vez más.",
         error="", corregido=None,
         nota="VÁLIDO: anáfora deliberada (tres repeticiones)"),
    dict(id="n6", tipo="narrativa",
         texto="María salió de casa sin paraguas, cruzó la plaza vacía y "
               "desapareció tras la esquina de la iglesia.",
         error="", corregido=None,
         nota="VÁLIDO: serie de acciones separadas por comas"),
    dict(id="n7", tipo="narrativa",
         texto="—¿Vendrás esta noche? —preguntó ella sin levantar la vista del "
               "libro.",
         error="", corregido=None,
         nota="VÁLIDO: pregunta dentro del diálogo"),
    dict(id="n8", tipo="narrativa",
         texto="La casa olía a café recién hecho y a madera mojada.",
         error="", corregido=None,
         nota="VÁLIDO: oración copulativa corta"),

    # ── Narrativa con errores reales ──
    dict(id="n9", tipo="narrativa",
         texto="La lluvia caía sin descanso sobre los tejados de pizarra. Nadie "
               "recordava un invierno tan largo, ni tan frío.",
         error="«recordava» es vulgarismo: «recordaba».",
         corregido="La lluvia caía sin descanso sobre los tejados de pizarra. "
                   "Nadie recordaba un invierno tan largo, ni tan frío."),
    dict(id="n10", tipo="narrativa",
         texto="—No pienso volver—dijo cerrando la puerta. El silencio que "
               "vino despues duró hasta el amanecer.",
         error="«despues» sin tilde y raya de inciso pegada a la palabra.",
         corregido="—No pienso volver —dijo cerrando la puerta. El silencio que "
                   "vino después duró hasta el amanecer."),
    dict(id="n11", tipo="narrativa",
         texto="El niño jugaba en el patio. De repente, se oyó un ruido "
               "procedente del sotano.",
         error="«sotano» → «sótano» (tilde morfológica).",
         corregido="El niño jugaba en el patio. De repente, se oyó un ruido "
                   "procedente del sótano."),

    # ── Académico (correcto) ──
    dict(id="a1", tipo="académico",
         texto="El presente estudio analiza la incidencia de la lectura "
               "compartida en el desarrollo léxico de niños de cuatro a seis "
               "años.",
         error="", corregido=None,
         nota="VÁLIDO: registro académico"),
    dict(id="a2", tipo="académico",
         texto="Los resultados obtenidos, aunque preliminares, apuntan en la "
               "misma dirección que los de investigaciones anteriores.",
         error="", corregido=None,
         nota="VÁLIDO: inciso con «aunque» entre comas"),
    dict(id="a3", tipo="académico",
         texto="Conviene distinguir entre competencia lectora y competencia "
               "comprensiva; la segunda incluye procesos que la primera no "
               "requiere.",
         error="", corregido=None,
         nota="VÁLIDO: punto y coma correctamente usado"),
    dict(id="a4", tipo="académico",
         texto="Se consideraron tres variables: edad, nivel socioeconómico y "
               "frecuencia de lectura en el hogar.",
         error="", corregido=None,
         nota="VÁLIDO: dos puntos con enumeración"),

    # ── Académico con errores ──
    dict(id="a5", tipo="académico",
         texto="El estudio analiza la incidencia de la lectura compartida en "
               "el desarollo léxico de los niños.",
         error="«desarollo» → «desarrollo» (ortografía).",
         corregido="El estudio analiza la incidencia de la lectura compartida "
                   "en el desarrollo léxico de los niños."),
    dict(id="a6", tipo="académico",
         texto="Los resultados obtenidos, son preliminares y apuntan en la "
               "misma dirección.",
         error="La coma separa el sujeto del verbo.",
         corregido="Los resultados obtenidos son preliminares y apuntan en la "
                   "misma dirección."),
    dict(id="a7", tipo="académico",
         texto="Hubieron varios estudios que confirmaron la hipótesis inicial "
               "del trabajo.",
         error="«Hubieron» → «Hubo» (haber impersonal).",
         corregido="Hubo varios estudios que confirmaron la hipótesis inicial "
                   "del trabajo."),

    # ── Coloquial (correcto) ──
    dict(id="c1", tipo="coloquial",
         texto="Pues no sé, a mí me parece que al final no va a venir nadie.",
         error="", corregido=None,
         nota="VÁLIDO: registro coloquial con muletillas"),
    dict(id="c2", tipo="coloquial",
         texto="Oye, ¿te vienes o qué? Es que tengo el coche ahí aparcado.",
         error="", corregido=None,
         nota="VÁLIDO: vocativo con coma y pregunta directa"),
    dict(id="c3", tipo="coloquial",
         texto="A ver si nos vemos un día de estos y charlamos con calma.",
         error="", corregido=None,
         nota="VÁLIDO: expresión coloquial"),
    dict(id="c4", tipo="coloquial",
         texto="¡Cuánto tiempo sin verte! Estás igual, te conservas muy bien.",
         error="", corregido=None,
         nota="VÁLIDO: exclamación con tilde"),

    # ── Coloquial con errores ──
    dict(id="c5", tipo="coloquial",
         texto="Pues no se que hacer con tanto lio en el trabajo ultimamente.",
         error="«no se que» → «no sé qué»; «lio» → «lío».",
         corregido="Pues no sé qué hacer con tanto lío en el trabajo "
                   "últimamente."),
    dict(id="c6", tipo="coloquial",
         texto="Han habido muchos problemas con el pedido que hicimos ayer "
               "tarde.",
         error="«Han habido» → «Ha habido» (haber impersonal).",
         corregido="Ha habido muchos problemas con el pedido que hicimos ayer "
                   "tarde."),

    # ── Técnico (correcto: vocabulario específico) ──
    dict(id="t1", tipo="técnico",
         texto="El pipeline procesa los chunks en lotes de 512 tokens antes de "
               "pasarlos por el transformer.",
         error="", corregido=None,
         nota="VÁLIDO: anglicismos técnicos asentados"),
    dict(id="t2", tipo="técnico",
         texto="Se aplicó el teorema de Pitágoras al triángulo rectángulo de "
               "la figura 3.",
         error="", corregido=None,
         nota="VÁLIDO: nombre propio matemático"),
    dict(id="t3", tipo="técnico",
         texto="La amortización del inmovilizado se calculó por el método de "
               "cuotas constantes.",
         error="", corregido=None,
         nota="VÁLIDO: contabilidad, palabras largas"),
    dict(id="t4", tipo="técnico",
         texto="El paciente presentaba taquicardia sinusal y ligera "
               "hipertensión arterial.",
         error="", corregido=None,
         nota="VÁLIDO: términos médicos"),

    # ── Técnico con errores ──
    dict(id="t5", tipo="técnico",
         texto="El pipeline procesa los chunks en lotes de 512 token antes de "
               "pasarlos por el transformador.",
         error="«token» → «tokens» (concordancia de número).",
         corregido="El pipeline procesa los chunks en lotes de 512 tokens "
                   "antes de pasarlos por el transformador."),

    # ── Nombres propios (no deben marcarse) ──
    dict(id="p1", tipo="nombres propios",
         texto="García Márquez publicó Cien años de soledad en 1967.",
         error="", corregido=None,
         nota="VÁLIDO: apellidos y títulos de obras"),
    dict(id="p2", tipo="nombres propios",
         texto="Vive en Torrelodones desde que dejó Alcalá de Henares.",
         error="", corregido=None,
         nota="VÁLIDO: topónimos que parecen mal escritos"),
    dict(id="p3", tipo="nombres propios",
         texto="El DOCX que enviaste no se abre en el Windows viejo.",
         error="", corregido=None,
         nota="VÁLIDO: siglas en mayúsculas"),
    dict(id="p4", tipo="nombres propios",
         texto="Iker y Ane fueron a Bilbao en el Ave del viernes por la tarde.",
         error="", corregido=None,
         nota="VÁLIDO: nombres vascos y siglas"),

    # ── Casos ambiguos que exigen contexto (correctos) ──
    dict(id="m1", tipo="ambiguo",
         texto="Practica todos los días desde que era niño.",
         error="", corregido=None,
         nota="VÁLIDO: «practica» es verbo (él practica), no sustantivo"),
    dict(id="m2", tipo="ambiguo",
         texto="Valido el formulario cada vez que cambian las condiciones.",
         error="", corregido=None,
         nota="VÁLIDO: «valido» es verbo (yo valido)"),
    dict(id="m3", tipo="ambiguo",
         texto="Solo quedan tres ejemplares en el almacén.",
         error="", corregido=None,
         nota="VÁLIDO: «solo» adverbio, sin tilde (RAE 2010)"),
    dict(id="m4", tipo="ambiguo",
         texto="Aun si lo dices tú, no pienso cambiar de opinión.",
         error="", corregido=None,
         nota="VÁLIDO: «aun» con valor de «incluso si»"),
    dict(id="m5", tipo="ambiguo",
         texto="Té de jazmín, por favor, y un cruasán para llevar.",
         error="", corregido=None,
         nota="VÁLIDO: «Té» sustantivo con tilde"),
    dict(id="m6", tipo="ambiguo",
         texto="El equipo entero estaba de acuerdo con el plan original.",
         error="", corregido=None,
         nota="VÁLIDO: sujeto plural-distancia con verbo singular"),
    dict(id="m7", tipo="ambiguo",
         texto="Fue entonces cuando comprendí el verdadero motivo de su viaje.",
         error="", corregido=None,
         nota="VÁLIDO: construcción con «fue… cuando»"),
    dict(id="m8", tipo="ambiguo",
         texto="De haberlo sabido, habríamos venido antes.",
         error="", corregido=None,
         nota="VÁLIDO: infinitivo compuesto con coma"),

    # ── Casos ambiguos con error ──
    dict(id="m9", tipo="ambiguo",
         texto="Practica mucho la guitarra ultimamente.",
         error="«ultimamente» → «últimamente» (tilde morfológica).",
         corregido="Practica mucho la guitarra últimamente."),
    dict(id="m10", tipo="ambiguo",
         texto="El informe está incompleto porque faltan datos fundamentales "
               "del proyecto.",
         error="", corregido=None,
         nota="VÁLIDO: oración larga correcta"),

    # ── Puntuación en párrafo largo ──
    dict(id="L1", tipo="párrafo largo",
         texto=("Cuando el sol se ponía detrás de la colina, los pastores "
                "recogían el ganado y volvían a sus cabañas. Algunos, los más "
                "jóvenes, se demoraban junto al río; los viejos, en cambio, "
                "apuraban el paso. Nadie hablaba. El viento era el único "
                "sonido que quedaba."),
         error="", corregido=None,
         nota="VÁLIDO: párrafo largo con punto y coma e incisos"),
    dict(id="L2", tipo="párrafo largo",
         texto=("Cuando el sol se ponía detras de la colina, los pastores "
                "recogian el ganado y volvían a sus cabañas. Algunos, los más "
                "jóvenes, se demoraban junto al río; los viejos, en cambio, "
                "apuraban el paso. Nadie ablabla."),
         error="«detras» → «detrás»; «recogian» → «recogían»; «ablabla» → "
               "«hablaba».",
         corregido=("Cuando el sol se ponía detrás de la colina, los pastores "
                    "recogían el ganado y volvían a sus cabañas. Algunos, los "
                    "más jóvenes, se demoraban junto al río; los viejos, en "
                    "cambio, apuraban el paso. Nadie hablaba.")),
]

if __name__ == "__main__":
    print("Casos extra: %d · con error: %d · texto correcto: %d"
          % (len(EXTRA), sum(1 for c in EXTRA if c["corregido"]),
             sum(1 for c in EXTRA if c["corregido"] is None)))
