# Prova traducció es→ca (26/12/2026, producció 4.5.5)

Prova real en producció, camí real del motor (`traductor.traducir`
a la VPS, origen automàtic → català). Producció no modificada;
HTTP 200 després. Prova principal: text en castellà antic d'Albert
(899 bytes, 3 paràgrafs). Controls: fragment modern amb diàleg
(títol + primer paràgraf + 10 intervencions de la cafeteria del
text amb errors del corrector) i frase de pluja.

## Motor real que ha traduït: MyMemory, no el principal

- `resumen_motor('es','ca')` diu motor `llm` («NVIDIA Step 5»,
  `llm_disponible: true`), però les tres traduccions han caigut al
  motor **gratuito (MyMemory extern, amb quota diària)** perquè el
  contextual retorna **HTTP 403 «Authorization failed»** del
  proveïdor. L'avís de degradació és honest i visible, però en
  castellà i amb el JSON cru de l'error.
- Argos local no cobreix es→ca: només té instal·lat `en→ca`
  utilitzable (`es→en` és format antic); `plan_para('es','ca')`
  = `no_cubierto`, sense pivot possible.
- Temps: antic 2,8 s, modern 2,4 s, pluja 1,0 s.
- Detecció d'origen automàtica: `es` correcte en els tres casos,
  també amb castellà antic.

## Castellà antic (prova principal): entès, registre modernitzat

Traducció completa i coherent. Exemples:

- «falló una villa pequeña, cercada de grandes muros» → «va trobar
  un petit poble envoltat de grans muralles» (vila→poble,
  acceptable; sentit intacte).
- «ca hacía muchos días que non llegaban mensajeros nin cartas» →
  «perquè feia molts dies que no arribaven missatgers ni cartes»:
  l'arcaisme (ca/non/nin/antaño/aquestas) es **modernitza**; no
  queda cap rastre del registre antic en català.
- «Respondióle un viejo de luenga barba» → «Un vell de barba llarga
  li va respondre»: correcte, ordre natural.
- **Error:** «e que los señores han perdido la concordia» → «i que
  **els Els senyors** han perdut la concòrdia» (article duplicat
  amb majúscula).
- «ha otorgado mercedes a quien non las merece» → «ha concedit
  **gràcies** a qui no les mereix» (mercès seria el terme).
- «Gran desventura es que la justicia sea vencida por la codicia»
  → «És una gran desgràcia que la justícia sigui vençuda per la
  cobdícia»: correcte i natural.

## Modern amb diàleg: bo, noms i tractament conservats

- «las siete menos cuarto» → «**tres quarts de set**» (idiomàtic,
  correcte). «apunto de derrumbarse» → «a punt d'ensorrar-se»;
  els errors d'accent de l'original (penso, habian) no contaminen
  la traducció.
- Noms propis: Marcos i Antonio Ruiz intactes («en Marcos»,
  «L'Antonio Ruiz?», article català correcte). **San Bartolomé →
  Sant Bartomeu**: topònim traduït; discutible si és nom propi
  del relat.
- Diàleg: puntuació amb — conservada; distinció tu/vostè
  conservada («Depèn del que vulguis» / «Disculpi, però no veig
  quin problema hi ha»).
- **Error:** «será mejor que te marches» → «**serà Serà millor**
  que te'n vagis» (duplicació amb majúscula, mateix patró que
  «els Els senyors»).

## Pluja: sense l'error històric

«A fuera llovía y hacía frío» → «**Fora plovia i feia fred**».
Cap «Fuera plovent» de la mostra del 23/12. «empezó a llover con
mucha fuerza» → «va començar a ploure molt fort».

## Conclusió honesta

- La qualitat es→ca real d'avui és **bona en sentit i naturalitat**
  (MyMemory), molt millor que la mostra sintètica del 23/12; no
  s'ha reproduït l'error tipus «Fuera plovent».
- Però **no és el motor promès**: el contextual NVIDIA està en
  403 d'autorització (mateix 403 vist a l'OCR profund) i
  `llm_disponible` continua dient `true`. Sense clau vàlida, tota
  traducció es→ca depèn de MyMemory extern amb quota.
- Errors reals trobats: duplicacions amb majúscula («els Els»,
  «serà Serà»), topònim traduït (Sant Bartomeu), «gràcies» per
  mercès, i pèrdua total del registre arcaic en castellà antic.
- Sense verificar encara: llibre sencer, quota de MyMemory amb
  textos llargs, i judici de l'autor. No presentarla com a
  resolta del tot.

## Arreglo v4.5.6 (26/12/2026, misma noche): Apertium local es↔ca

Albert: «Però ho podem fer, no?» y segunda prueba ca→es con
anglicismos. Diagnóstico del pivot: Argos no publica es→ca y su
es→en publicado (1.9) es el formato antiguo bpe ya instalado,
sin sentencepiece: el pivote es→en→ca no es viable con el motor
actual. En su lugar, modelo directo descargable: **Apertium
spa-cat** de Debian 12 en la VPS (`apertium`, `apertium-spa-cat`,
`cg3`, `apertium-lex-tools`, `lttoolbox`; 0 €). Nuevo
`backend/motor_apertium.py`, segundo en automático
(LLM → Apertium → Argos → MyMemory) y forzable en la UI ca/es/en.

Correcciones incluidas:

- Normalización declarada de castellano arcaico (léxico cerrado:
  non/nin/ca/aquestas/luenga, enclítico «Respondióle» → «Le
  respondió»). Sin ella Apertium dejaba «*acaesció» y hacía
  «non» → «senar».
- Normalización declarada de anglicismos de oficina (glosario
  cerrado con artículo/género). Sin ella: «call» → «callo»,
  «quick fix» → «quick fijo», «was going on» → «was going
  dónde», «posar-nos les piles» → «posarnos las pilas».
- Postproceso de duplicaciones en todos los motores:
  «els Els» → «els», «serà Serà» → «serà»; «molt molt» intacto.
- Aviso de degradación limpio: sin el JSON crudo del proveedor
  («el proveedor respondió con error HTTP 403») y nombrando el
  motor local usado; antes decía «se usó el gratuito» también
  cuando traducía Argos.
- Palabras desconocidas contadas y avisadas con ejemplos; la
  marca `*` de Apertium no llega al texto.

Reprueba en producción 4.5.6 (camino real `traductor.traducir`,
automático; el LLM sigue en 403 y se declara):

| Prueba | Antes (MyMemory) | Ahora (Apertium local) |
|---|---|---|
| Castellano antiguo | 2,8 s, «gràcies», «els Els senyors» | **0,73 s**, «ha atorgat mercès», «els senyors», arcaico declarado |
| Moderno con diálogo | 2,4 s, «serà Serà millor», acentos erróneos absorbidos | **0,67 s**, «serà millor», «tres quarts de set»; 7 palabras con error de acento quedan sin traducir y se avisan (queria, penso, habian…) |
| Lluvia | 1,0 s, «Fora plovia i feia fred» | **0,60 s**, «A fora plovia i feia fred» |
| ca→es anglicismos (nueva) | sin probar | **0,63 s**, 29 anglicismos por su equivalente; castellano limpio con errores menores («fecha tope», «estaban rotos» por funcionalidades, «e intentar») |

Errores/restos honestos: el registro arcaico sigue sin
conservarse (se declara); «En la plaça principal» y «que
problema» en el moderno; «Perquè llavors» por «Pues entonces»;
topónimo «Sant Bartolomé» conservado (antes «Sant Bartomeu»);
la clave NVIDIA sigue en 403 y `llm_disponible` dice `true`.
Suite `pruebas_traduccion.py` en producción: **144/145**; el
fallo («el idioma del texto reconocido se detecta», flujo OCR)
es ajeno a este cambio. Copia previa:
`/srv/copias/libraryds-4.5.5-20261226-traduccio-esca.tgz`.
Pendiente: juicio de Albert y libro entero.
