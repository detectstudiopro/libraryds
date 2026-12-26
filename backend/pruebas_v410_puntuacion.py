import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import correccion as C
fallos=[]
def reglas(t): return [e['regla'] for e in C.puntuacion(t,'es')]
def ok(nombre,cond):
    print(('✔ ' if cond else '✘ ')+nombre)
    if not cond: fallos.append(nombre)
ok('diálogo correcto sin raya', 'raya_inciso' not in reglas('—Ya hemos llegado —anunció el padre.\n—Vale —dijo—.'))
ok('raya palabra—palabra sí', 'raya_inciso' in reglas('Volver—dijo en voz baja.'))
ok('hora sin falso espaciado', 'espaciado_signos' not in reglas('Eran las 21:30 y cenaron.'))
ok('-mente con coma correcto', 'coma_adverbio_adjetivo' not in reglas('Lo miró inmediatamente, sintiendo miedo.'))
ok('muy, inteligente sí', 'coma_adverbio_adjetivo' in reglas('Es muy, inteligente.'))
ok('Que subordinada no exclamativa', 'exclamativa_sin_signos' not in reglas('Supo que había terminado. Que aquel beso era el primero.'))
ok('Cómo subordinado no', 'exclamativa_sin_signos' not in reglas('Sintió algo. Cómo el silencio se cerraba a su alrededor.'))
ok('Qué exclamativa sí', 'exclamativa_sin_signos' in reglas('Qué alegría verte por aquí.'))
ok('apertura tras suspensivos no duplica', 'apertura_interrogacion' not in reglas('—¿Por qué... por qué nunca me dijiste nada?'))
ok('cita con apertura no duplica', 'apertura_interrogacion' not in reglas('Dijo: ¿«Te echo de menos»?'))
ok('anuncio francés no marca', 'apertura_exclamacion' not in reglas('—Mesdames et Messieurs, bienvenue aux Championnats!'))
ok('pregunta sin apertura sí', 'apertura_interrogacion' in reglas('Seguro que quieres venir?'))
print(f"{12-len(fallos)} pasadas, {len(fallos)} fallos"); sys.exit(1 if fallos else 0)
