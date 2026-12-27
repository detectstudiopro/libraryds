# CHANGELOG — LibraryDS

## 4.5.7 — LibraryDS Pro 15 €/any, botó «Pagar»/«Pay» (27/12/2026)

Albert: LibraryDS Pro **15 € / 365 dies**, com SoundDS i SkateDS.
Producte/preu/Payment Link creats al compte DETECTSTUDIO (targeta i
PayPal a la pàgina de pagament; a l'app només «Pagar» ca/es, «Pay» en).
Botó al modal de sol·licitud Pro amb `client_reference_id` i correu
preomplert. Paritat d'idiomes 1640/1640/1640 i clau `pro_pagar` també
a `despliegue/generar_diccionarios_i18n.py`. Activació Pro manual en
rebre l'avís fins que el webhook acrediti automàticament. Ningú cobrat
per provar. Detall a `docs/PAGAMENTS.md`.

## Auditoria 27/12/2026 — producció al dia, desplegament clar, .bak fora

Verificada l'auditoria externa punt per punt (errors seus: VPS
Time4VPS, no OuiHeberg; FreeLLMAPI de la Pi tret el 23/12).
Desplegat a producció el commit CI `1da4076` (6 fitxers, hashes
idèntics a GitHub, còpia prèvia a /srv/copias, servei actiu,
HTTP 200, 4.5.6): producció ja no va 1 commit darrere.
Mecanisme vigent documentat a `despliegue/desplegar-vps.sh`
(GitHub primer, un push, després fitxer a fitxer amb còpia
prèvia); `despliegue/subir.sh` (Pi) i `migracion-vps/desplegar.sh`
(/opt) marcats OBSOLETS. Escombraries: 114 `.bak*` (6,9 MB)
inventariats i copiats a /srv/copias/escombraries-20261227/
abans d'esborrar-los; queden 0. Backups Drive: token rclone
caducat des del 26/12 (SoundDS/SkateDS/LibraryDS; còpies locals
OK), pendent reautorització d'Albert amb
/srv/backups/reconnectar-drive.sh preparat; rclone.conf a 600.
Detall a `docs/2026-12-27-AUDITORIA-ARREGLOS.md`.

## CI — suite d'1 h 26 min arreglada · 26/12/2026

Cada push 4.5.1–4.5.6 disparava una CI que trigava ~1 h 26 min i
fallava, amb un correu per run. Causa: el reintent en fred de
LanguageTool (4.5.3) dormia 10 s a CADA `revisar()` quan el servei
no responia — en producció respon, en CI no existeix — i la suite
fa centenars de revisions. Ara l'espera/reintent només es paga si
l'última sonda és vella (>300 s); la sonda normal segueix cada
60 s i detecta el servei quan torna. Regressions de 4.5.3–4.5.5
que la suite va destapar sense LanguageTool, arreglades:
repeticions i «sin embargo» tornen a autoaplicar-se (l'aposició
amb coma segueix exclosa), concordança «Mis amigas es…» → «son»
sense tocar «historias es mejor», «el publico» → «público»,
«aver si» → «a ver si», comilla de diàleg tancada abans de la coma
d'atribució, frase curta sense paraules funcionals («Habían
muchas personas.») ja no cau a desconegut, PDF de zero pàgines
diu «no tiene páginas» (no «corrupto») i font OCR de la prova de
traducció restaurada a mida 34. Verificat en local abans de pujar:
suite sencera ~9 min amb només les fràgils declarades
(auth_oauth, ocr_local, v3141) fallant; cierre 41/41, corrección
118/118, fiabilidad 25/25, consolidación 70/70, traducción,
idiomas i gramàtica àrab verds; groenlandès segueix 0 dany.
Pendent: desplegar aquests canvis a producció (no tocada) i
cancel·lar els runs antics en cua — l'API sense token no ho
permet i el connector no exposa Actions; cada run vell que acabi
encara enviarà el seu correu.

## v4.5.6 — Traducció es↔ca local amb Apertium, sense quota · 26/12/2026

Albert: «Però ho podem fer, no?» després de la prova es→ca que
queia a MyMemory extern amb quota (NVIDIA 403, Argos sense es→ca:
el seu es→en és format antic bpe i el pivot no existeix; el
paquet publicat es→en 1.9 és el mateix format). Instal·lat a la
VPS `apertium` + `apertium-spa-cat` + `cg3` + `apertium-lex-tools`
+ `lttoolbox` de Debian 12 (0 €, ~12 MB de dades). Nou
`backend/motor_apertium.py`: es↔ca directe local, segon motor en
automàtic (LLM → Apertium → Argos → MyMemory), forçable des de la
UI («Local gratuït es↔ca (Apertium)», ca/es/en). Normalització
declarada: castellà arcaic (non/nin/ca/aquestas/luenga, enclític
«Respondióle» → «Le respondió») i anglicismes d'oficina amb
glossari tancat (meeting/deadline/quick fix…; sense això Apertium
feia «call» → «callo» i «quick fix» → «quick fijo»). Paraules
desconegudes comptades i avisades, mai fingides. Postprocés de
duplicacions («els Els», «serà Serà») a tots els motors, sense
tocar «molt molt». Avís de degradació net: sense el JSON cru del
proveïdor i nomenant el motor local usat (abans deia «el
gratuito» també per a Argos).

Reprova en producció (mateixos textos + ca→es amb anglicismes
d'Albert): antic completat per Apertium en 0,73 s, «mercès»
correcte i sense duplicació (MyMemory: 2,8 s, «gràcies»,
«els Els»); modern amb diàleg 0,67 s, «tres quarts de set» i
«serà millor» bé, però les paraules amb error d'accent de
l'original (queria, penso, habian…) queden sense traduir i
s'avisen (7) — MyMemory les absorbia; pluja 0,60 s, «A fora
plovia i feia fred»; anglicismes ca→es 0,63 s, 29 anglicismes
traduïts pel seu equivalent, castellà net amb errors menors
(«fecha tope», «estaban rotos» per funcionalitats). Suite
`pruebas_traduccion.py`: 144/145; l'únic fallo («el idioma del
texto reconocido se detecta», OCR) és aliè a aquest canvi.
Còpia prèvia `/srv/copias/libraryds-4.5.5-20261226-traduccio-esca.tgz`.
Pendent: judici d'Albert, llibre sencer, i la clau NVIDIA en 403
(`llm_disponible` continua dient `true`). Detalle en
`docs/2026-12-26-TRADUCCIO-ES-CA-PROVA.md`.

## v4.5.5 — Corrector: idioma desconegut mai és castellà · 26/12/2026

Albert: «Prova d'estrès no superada. S'ha d'arreglar» després del
groenlandès correcte marcat 26/26 amb 8 canvis que danyaven.
Regla nova: automàtic sense senyal (confiança 0) o senyal feble
(<2 paraules funcionals i cobertura lèxica <0,5) = idioma
«desconocido», cobertura «desconocido», avís honest visible,
només comprovacions universals com a suggeriment i **cap canvi
aplicat**. LanguageTool no s'executa com a castellà.
Reprova en producció amb els mateixos textos: groenlandès
**0 marques, 0 canvis, text intacte, avís de cobertura**;
finès de control igual; castellà 42 marques / 37 canvis
(33/33 de l'inventari, sense regressió); àrab 58 marques /
52 canvis (sense regressió). Castellà explícit continua
corregint. Còpia prèvia
`/srv/copias/libraryds-4.5.4-20261226-corrector-groenlandes.tgz`.
Detall a `docs/2026-12-26-CORRECTOR-PROVA-REAL.md`.

## v4.5.4 — Corrector àrab fuṣḥā: mai fals net · 26/12/2026

Albert: «molt malament» després de la prova àrab (0 detectats, fals
net en automàtic). Ara, amb el mateix text a producció: idioma
`ar` detectat per alfabet, cobertura «parcial» amb avís honest,
**58 marques, 52 canvis aplicats** (54 locals + 4 de LanguageTool
àrab com a suggeriment), 1,8 s. Criteri estricte d'Albert: només
errors inequívocs (hamza أحد/الأيام/أحمد/إلى/أخرج/الآن/أجاب/أنا/
آخر/أكثر/أخيراً/الأشجار/أمامه/أين/أنت/إليه/أخرى, أن/إن en
context, tanwīn adverbial جداً/تقريباً/قريباً, طويلة, الذين كانوا,
لم يره, من ثلاثين, الاثنان يتحدثان, وعدوا, أن يلتقوا); NO es
marca la vocalització oculta (كان الجو جميل, مكان فارغ) ni
رجل كبير في العمر, لا أحد كان يعرف, سوف يصل, قصص مختلفة,
مرة أخرى; la puntuació de diàleg és només suggeriment.
Qualsevol alfabet no llatí sense regles (cirílic, hebreu…) avisa
honest en lloc de caure a castellà net. LanguageTool àrab només
aplica sol regles inequívoques (grammar_*, AR_SIMPLE_REPLACE);
hunspell/syntax/tanwīn/diacrítics queden com a suggeriment i la
regla de col·locació del signe es descarta. Sense regressió:
castellà 42 marques / 37 canvis, idèntic a v4.5.3 (33/33).
Proves: `backend/pruebas_gramatica_ar.py` 27/27,
`pruebas_idiomas.py` 34/34. Còpia prèvia
`/srv/copias/libraryds-4.5.3-20261226-corrector-arab.tgz`.
Detall a `docs/2026-12-26-CORRECTOR-PROVA-REAL.md`.

## v4.5.3 — Corrector arreglat: 33/33 de l'inventari · 26/12/2026

Albert: «Arregla-ho» després de la prova real (25/33, LT perdut en
fred, text corregit sense aplicar LT i amb falsos positius que
danyaven). Ara: **33/33 detectats**, en fred amb LT reiniciat també
(42 marques, 37 canvis, 6,6 s), 2 falsos d'estil només com a
suggeriment. Detall i xifres a
`docs/2026-12-26-CORRECTOR-PROVA-REAL.md`. Còpia prèvia
`/srv/copias/libraryds-4.5.2-20261226-corrector.tgz`.

## v4.5.2 — OCR profundo manuscrita: reserva VisionChat · 26/12/2026

Albert: la manuscrita és el que més interessa. Prova real amb foto
«Vacances» (dates 2023/2024): OCR local en producció només llegia
«Del Del» (27,8 % local); el profund fallava perquè NVIDIA respon
HTTP 403 (autorització) i Runcomputer no té clau configurada.
VisionChat (AHM7x, gratuït, sense clau, ja existent a l'app) va
transcriure les 7 línies exactes en ~73 s. Ara `ia_transcribir` el
prova automàticament com a reserva quan el motor configurat falla o
no està disponible, amb prompt de transcripció literal. Cost 0 €,
sense secrets nous. Límit honest: VisionChat és lent (~1 min) i
intermitent; si també falla, es retorna el motiu dels dos motors.

## v4.5.1 — OCR mejorado: gótica y letra a mano · 26/12/2026

Orden de Albert tras la prueba real: mejorar el OCR, incluida la letra a
mano. Cambios en `backend/ocr_orquestador.py`, a coste 0 € y sin cargar
la VPS (una segunda pasada ligera + corrección con los léxicos que ya
trae la app):

- Segunda pasada sobre copia en gris con autocontraste y ampliación,
  fusionada por línea quedándose con la lectura de mejor calidad léxica;
  recupera líneas que la primera pasada no detectaba.
- Corrección post-OCR catalana/castellana con `datos/ca_lexico.txt.gz` y
  `es_lexico.txt.gz`: solo se toca una palabra si no está en el léxico
  (o es rarísima en línea de confianza baja) y existe candidata clara por
  confusiones típicas (b/v, t/c, r/c, f/i, j/i…), acentos perdidos o una
  edición simple. Sin candidata clara no se inventa nada.
- Aviso de confianza baja en el resultado: si puede ser letra a mano o
  decorativa, se recomienda el OCR profundo con visión (`/ocr/profundo`).

Cifras (misma foto gótica real, palabras exactas sin contar acentos):
producción antes **54 % (72/133)** → local con la mejora **85,0 %
(113/133)**. Texto impreso normal de control: **100 % (25/25)**, sin
regresión. Letra a mano real (foto «Vacances», fechas 2023/2024): el
motor local solo lee **27,8 %** — la letra a mano sigue siendo floja en
local y su vía es el OCR profundo con visión; no presentarla como
resuelta. Errores que quedan en la gótica: mayúsculas decorativas
ilegibles y alguna palabra sin candidata en el léxico («pestis» por
«prestis», que no está en el léxico).

## README corregido — 26/12/2026 (sin cambio de versión: 4.5.0)

Albert detectó una contradicción en el README: el encabezado de la
sección 4.1.0–4.5.0 decía «código aún no en este repo», resto de la
documentación previa a la sincronización, y contradecía la
sincronización del 26/12/2026 anunciada al principio. Corregido: el
código 4.5.0 está sincronizado en este repo desde el 26/12/2026; el
22–23/12/2026 es la fecha del despliegue original en producción, no la
de sincronización. Revisados CHANGELOG y PENDIENTES: sin contradicciones
equivalentes (las menciones al repo en 3.23.4 están en pasado).

## CI arreglada — 26/12/2026 (sin cambio de versión: 4.5.0)

La sincronización 4.5.0 (12 commits) disparó la CI en cada push y llegaron
12 correos de fallo: la suite estaba rota desde antes contra el código 4.x
(tests sin sesión tras v4.0.3, rutas del Mac del autor, generador de
imágenes real sin simular, evaluación manual de PaddleOCR corriendo como
prueba, mocks con id no numérico, etc.). Arreglada en un solo push
verificado en local; detalle completo en `docs/NOTAS-CI.md`. Único cambio
de código de app: un PDF sin páginas ahora dice «no tiene páginas» en vez
del genérico «corrupto». Guardián de datos intacto. Producción no tocada
(este cambio llega a producción solo cuando se despliegue).

## Sincronización con GitHub — 26/12/2026 (sin cambio de versión: 4.5.0)

El código 4.5.0 de producción, desplegado por `scp` desde el 22/12/2026
con el repositorio parado en 3.23.4, quedó sincronizado en GitHub
(detectstudiopro/libraryds) por orden de Albert. Sin secretos ni datos de
usuarios: excluidos `venv/`, modelos Argos, subidas, estado de usuarios,
`backend/secrets/`, `backend/clave_nvidia.py`, copias `.bak*` y
`morpheus_src/` (terceros). Escaneo de secretos previo: solo claves
ficticias de prueba. Producción no se tocó.


## v4.5.0 — Relacions combinades, PDF a la UI i recomanacions opt-in · prova controlada (23/12/2026)

Desplegat per ordre d'Albert com a prova controlada. Comparació
FreeLLMAPI contra coaparició inferida amb els mateixos textos:
combinació guanyadora, coaparició com a base i semàntica com a
proposta etiquetada que no substitueix (`docs/2026-12-23-COMPARACIO-RELACIONS.md`).
Edició de PDF connectada a la interfície (Escriptor → Assistent →
Eines, «Editar PDF · prova», ca/es/en, semàfor visual; no edita el
text de dins de la pàgina i ho diu clar). Recomanacions setmanals
activades només per a usuaris que s'hi apunten dins l'app (opt-in,
desactivat per defecte, baixa fàcil; cap correu real enviat en les
proves). Informe: `docs/2026-12-23-DESPLEGAMENT-450.md`.

## v4.4.0 — Segona onada + auditoria forense · prova controlada (23/12/2026)

Desplegat per ordre d'Albert («Tot endavant», auditoria forense).
Motor semàntic gratuït amb privacitat explícita i evidència obligatòria
(privat total bloqueja tot extern; fora només amb confirmació i sostre;
cap manuscrit enviat fora en les proves). Prova real amb El vuelo
sencer i Consumo del pensar (esborrany) i corpus de 16 llibres de
domini públic en ca/es/en: falsos avisos de l'assessor i del gènere
comptats i corregits. Gramàtica catalana nova, llegibilitat per idioma
amb fórmula etiquetada, recomanacions setmanals amb opt-in i correu
desactivat per defecte. Auditoria forense completa: UI (ribbon alineat,
manual 20 capítols ×3 idiomes, 38 SVG propis professionals), exportació
en 10 formats fidels a l'original, importació corregida, edició PDF i
OCR amb error mesurat, admin/seguretat (55 rutes amb permisos provats).
Semàfor visual verd/taronja/vermell amb icona i text, i mapa visual de
l'univers (relacions, arcs, cronologia, conflictes, semàfor
d'escriptura) des de dades reals i editable. Qualitat de traducció
encara NO verificada sense motor real; judici d'Albert pendent.
Informe: `docs/2026-12-23-SEGONA-ONADA.md`.

## v4.3.0 — L'ou sencer: fases 2-6 + anàlisi de text (23/12/2026)

Desplegat per ordre expressa d'Albert després del treball nocturn local.
Fases 2-6: importar el llibre sencer (DOCX/EPUB/TXT) amb progrés real,
pausa/represa i propostes consolidades; univers complet editable
(personatges, llocs, objectes, relacions, cronologia i evolució amb
prova exacta, sense inventar personalitat); assessor d'incoherències
amb proves enfrontades i correcció exacta (flashback/somni/carta =
recurs vàlid, no error); ajuda creativa amb diff i res inserit sense
aprovació (extern preparat amb proveïdor/cost/sostre, res enviat);
sortida editorial amb vista paper/EPUB de fidelitat declarada, EPUB 3,
portada local i pròleg/carta/sinopsi. Nova anàlisi de text estil
examen (tema, intenció amb evidència, metàfores i recursos citats,
conclusió desenvolupada), detector de gènere segons el document,
ganxo per a coautors i recomanacions setmanals preparades sense
enviar. Repassada completa d'anàlisis: correccions del català i de
dues dades falses (connectors d'autoria i capítols sense deduplicar);
qualitat de traducció encara no verificada sense motor real.
Informe: `docs/2026-12-23-NIT-LIBRARYDS.md`.

## v4.2.0 — Importa un capítulo y rellena Escritor · prueba (22/12/2026)

Primera llesca del «ou» de LibraryDS, en prova controlada. A Escriptor →
Assistent → Anàlisi es pot enganxar un capítol (ca/es/en) i l’app el
desa al manuscrit i proposa personatges, llocs i escenes amb proves
exactes del text. Res no es crea sense acceptació: cada proposta es pot
editar, acceptar o rebutjar; rebutjar un personatge i acceptar després
una escena no el fa reaparèixer. Motor local extractiu, també en mode
privat total; cap text surt del servidor. Encara no és el llibre sencer
ni l’assessor d’incoherències: això continua en local.

Proves: `pruebas_importacion_escritor.py`, `pruebas_escritor.py`,
`pruebas_v405.py`, paritat i18n ca/es/en.

## v4.1.0 — Datos que no mienten, con cualquier texto (22/12/2026)

Arreglos por gravedad tras las pruebas con un epub real de 80.000 palabras
(`docs/2026-12-22-PROVES-EPUB-REAL.md`), verificados además con textos
sintéticos en castellano, catalán e inglés (novela, ensayo y diálogo):

1. **Corrección**: la regla de interrogativa indirecta ya no propone
   acentos falsos (136 falsos → 4 marcas en el libro real); exige
   gobernante interrogativo real. La puntuación detecta ¿/¡ de apertura
   ausentes sin marcar citas en otra lengua, y se arregló una excepción
   oculta que dejaba la puntuación en «0 errores» en libros enteros
   (reglas de raya/coma/exclamativa recortadas: 2.111 marcas ruidosas →
   417, de las que 400 son «...» por «…»).
2. **Editorial**: tiempos verbales reales (pretérito 0 → 2.557 en una
   novela en pasado; condicional 0 → 116), con acentos conservados y
   criterio declarado. Escenas por categoría principal: el reparto suma
   100 %; las marcas solapadas van aparte y declaradas.
3. **Literario**: «elementos marcados» ya no incluye 4.500 palabras
   normales; las frecuencias van como tabla de datos. En el libro real
   quedan 27 marcas revisables.
4. **EPUB**: fuera el `<title>` repetido por fichero (31 → 1) y el índice
   del análisis; el prólogo se conserva.
5. **Distribución**: capítulos reales por posición, no «capitulos =
   veces». Categorías con límites de palabra («o sea» ya no sale dentro
   de «solo sea»); fuera «sonar» de arcaísmos y «circuito» de tecnicismos.
6. **Párrafos**: epub/docx ya no fusiona párrafos sin punto final
   (1.442 → 2.637 en el libro real). Capítulos unificados: prólogo e
   índice no son capítulo (28 → 27 en todas las pestañas).
7. **Sin léxico, aviso visible** en la interfaz; nunca degradación
   silenciosa ni «léxico {}».
8. **Traducción**: no se ha enviado el libro a ningún servicio externo.
   Queda preparada la prueba con muestra corta y referencia en
   `docs/2026-12-22-TRADUCCIO-PROVA-PREPARADA.md`; falta ejecutarla en
   producción con el motor real y contrastarla.

Pruebas nuevas: `pruebas_v410_correccion.py` (120/120),
`pruebas_v410_literario.py` (34/34), `pruebas_v410_editorial.py` (52/52),
`pruebas_v410_puntuacion.py` (12/12).

### Català
Dades que no menteixen, amb qualsevol text: correcció sense accents
falsos, puntuació que detecta ¿/¡ absents, temps verbals reals, escenes
per categoria principal que sumen 100 %, marques literàries revisables
(27, no 4.540), epub sense títol repetit ni índex, paràgrafs i capítols
ben comptats, i avís visible si falta el lèxic. La traducció real queda
preparada amb mostra curta, sense enviar el llibre fora.

## v4.0.5 — Escritor: guardar elementos vuelve a funcionar (22/12/2026)

Al guardar un elemento nuevo en la pestaña Escritor (Personajes, Lugares,
Objetos, Cronología) salía «Tipo de elemento no válido.» en rojo y no se
guardaba nada. Causa: el formulario (`frontend/escritor.js`) no enviaba el
campo `tipo` y el servidor lo exige al crear; editar uno existente sí
funcionaba, por eso parecía que fallaba «en todos los apartados».

### Arreglado
1. **El formulario envía `tipo`** (`personaje`/`lugar`/`objeto`/`evento`)
   al guardar, igual que ya mandaba nombre, descripción, notas y ficha.
2. **El servidor normaliza alias** (`backend/escritor.py`): acepta también
   el plural y el catalán tal como se ven en la interfaz (`personatges`,
   `llocs`, `objectes`, `cronologia`, `personajes`…) y guarda siempre el
   tipo canónico. Un tipo inventado se sigue rechazando.
3. **Escenas del manuscrito**: la etiqueta catalana decía «Objectiu
   narrative» (mezcla ca/en); ahora «Objectiu narratiu». Revisadas las 197
   etiquetas `esc_*` en catalán: también corregidos «descubriment» →
   «descobriment» y «Es guardà» → «S'ha desat». Los campos Escena y
   Objetivo narrativo salían pequeños y desalineados porque
   `.esc-escena input` no tenía estilo (solo el `select`); ahora van a
   ancho completo, con la misma etiqueta, relleno y borde que el resto de
   campos del formulario.
4. **Pruebas**: `backend/pruebas_v405.py` crea un elemento de cada tipo con
   su ficha como lo manda el formulario, lo recupera del almacén, lo edita
   y comprueba alias y rechazo de tipos inválidos (26/26). La batería de
   Escritor completa sigue en verde (66/66).

### Català
En desar un element nou a la pestanya Escriptor (Personatges, Llocs,
Objectes, Cronologia) sortia «Tipo de elemento no válido.» i no es desava
res: el formulari no enviava el camp `tipo` i el servidor l'exigeix en
crear. Ara l'envia, i el servidor també accepta el plural i el català
(`personatges`, `llocs`, `objectes`, `cronologia`) desant sempre el tipus
canònic. L'etiqueta «Objectiu narrative» passa a «Objectiu narratiu» i
els camps Escena/Objectiu van a amplada completa com la resta. Proves noves `backend/pruebas_v405.py` (26/26) i bateria
d'Escriptor en verd (66/66).

## v4.0.4 — EPUB limpio, manual en tu idioma, corrección y traducción por trozos — LOCAL, SIN DESPLEGAR (22/12/2026)

Correcciones tras probar en producción con un EPUB de 79.966 palabras.
**Nada desplegado**: despliegue manual con copia previa, como siempre.

### Arreglado
1. **EPUB sin espacios espurios**: las etiquetas inline (`span`, `i`, `b`…)
   se convertían en espacio y partían palabras («N o era», «E l Calor»).
   Ahora se convierten en nada (el espacio real ya vive en el texto), se
   decodifican todas las entidades (`&#8230;`…) y se limpia el espacio
   ante signos de cierre.
2. **Manual en el idioma de la app**: leía `libraryds_config.idioma`, que
   nadie escribía; ahora lee `?idioma=` y `ls_idioma` (la clave de la app),
   el enlace del ribbon lleva el idioma, y cambiarlo en el manual también
   lo cambia en la app. Las figuras (esquemas SVG) ahora existen en
   castellano, catalán e inglés y cambian con el idioma.
3. **Corrección rápida y sin repetir**: dos regex de puntuación que
   probaban cada posición (coma ilegal, enumeración) ahora van anclados;
   búsqueda de oración por bisección; ortografía sin `texto[:ini].split()`
   cuadrático. Puntuación ejecuta solo puntuación (antes todos los motores
   y filtraba) y hay caché por contenido: repetir sobre el mismo texto
   sale de caché. Libro sintético de 79.750 palabras: revisión completa
   4,0 s → 1,0 s en local; puntuación sola 0,5 s; repetida, 0 s.
4. **Traducción alineada**: la rejilla tenía 4 columnas para 5 elementos
   (origen, De, flecha, A, motor) y el motor caía a otra fila; ahora 5
   columnas, etiquetas y selectores a la misma altura, «Cargar» junto a
   su selector. En móvil, una columna.
5. **Traducción por trozos con progreso**: barra y «X de Y trozos (%)»,
   traducción parcial visible mientras llega, timeout por trozo (≤55 s,
   ninguna llamada larga), reintento de cada trozo y caché de trozos: si
   algo falla y se reintenta, lo ya traducido no se repite.
6. **Detección de idioma fiable**: un castellano largo salía «latín»
   (morfología compartida: porque/tiene/viene, y dos palabras del léxico
   latino bastaban). Ahora un perfil moderno fuerte manda sobre el latín
   y la morfología latina se endurece. El idioma detectado se muestra al
   empezar («Idioma detectado: …») para corregirlo en el selector «De»,
   y el par/motor se valida ANTES de lanzar: si no está cubierto, aviso
   inmediato, sin esperar minutos.

### Pendiente (decisión de Albert)
- Análisis literario y leyenda sin colores: se mirará pestaña a pestaña.
- Capturas reales del manual (hoy esquemas SVG en 3 idiomas).

## v4.0.3 — Auditoría completa: seguridad y arreglos — LOCAL, SIN DESPLEGAR (21/12/2026)

Auditoría botón a botón (móvil y ordenador) y de seguridad sobre la copia
local. **Nada desplegado**: queda pendiente el visto bueno de Albert.
Informe completo: `docs/2026-12-21-AUDITORIA.md`.

### Arreglado
1. **Subir documentos por la interfaz volvía a funcionar**: quedaba un
   `if (!resp.ok)` con `resp` inexistente tras la subida con progreso;
   toda carga caía en «error de red» aunque el servidor guardara el
   documento. Era el fallo más grave de la auditoría.
2. **La IA en segundo plano exige sesión**: `/analyze_ia` y
   `/literario_ia` eran públicas y cualquiera podía gastar la cuota de
   IA sin cuenta. Ahora piden la misma sesión que el resto.
3. **Firma/Dibujo y vista Original cargan**: `firma-dibujo.js` y
   `visor-exacto.js` recibían 401 antes del login y quedaban rotos tras
   entrar sin recargar. Ahora son JS públicos de la cáscara, como el resto.
4. **El texto OCR se persiste**: el reconocimiento del navegador y el OCR
   profundo aplicado vivían solo en memoria; un reinicio los perdía.
5. **La purga borra también el original**: caducidad (30 días) y límite
   por usuario solo retiraban el texto y dejaban el fichero huérfano.
6. **Propietarios de `/archivos/` persistentes**: el registro sobrevive a
   reinicios y los ficheros internos (`.texto.json`, registro) ya no se
   sirven por esa ruta.
7. **Comprobación de Origin en POST/PUT/PATCH/DELETE** (defensa CSRF en
   profundidad, además de la cookie SameSite=Lax).
8. **gzip de texto y HSTS** (este último solo bajo TLS): `script.js`
   deja de viajar entero en cada carga.
9. **Sin módulo de clave IA, la app degrada**: el análisis literario
   local y el estado admin devolvían 500 si `clave_nvidia` no existía;
   ahora la IA se declara no disponible y lo local sigue.

### Pendiente de decisión (ver informe)
- CSP completa y gzip en nginx (propuesta documentada; el gzip ya va en
  la app).
- Ficheros huérfanos antiguos en producción (originales sin texto tras
  purgas viejas) y permiso 644 de `clave_nvidia.py` en el VPS (→ 600).
- Imágenes generadas antes de esta versión sin propietario registrado.

### Català
Auditoria completa botó a botó (mòbil i ordinador) i de seguretat sobre
la còpia local. **Res desplegat**: pendent del vistiplau de l'Albert.
Informe complet: `docs/2026-12-21-AUDITORIA.md`.

1. **Pujar documents per la interfície torna a funcionar**: quedava un
   `if (!resp.ok)` amb `resp` inexistent i tota càrrega queia en «error
   de xarxa» tot i que el servidor desava el document.
2. **La IA en segon pla exigeix sessió**: `/analyze_ia` i
   `/literario_ia` eren públiques i qualsevol podia gastar la quota
   d'IA sense compte.
3. **Signatura/Dibuix i vista Original carreguen**: rebien 401 abans
   d'entrar i quedaven trencats sense recarregar.
4. **El text OCR es persisteix** (navegador i OCR profund aplicat).
5. **La purga esborra també l'original**, no només el text.
6. **Propietaris de `/archivos/` persistents** i fitxers interns mai
   servits per aquesta ruta.
7. **Comprovació d'Origin** en POST/PUT/PATCH/DELETE (CSRF).
8. **gzip de text i HSTS** sota TLS.
9. **Sense mòdul de clau IA, l'app degrada** sense 500: l'anàlisi local
   continua i la IA es declara no disponible.

Pendent de decisió: CSP completa i gzip a nginx (proposta documentada),
fitxers orfes antics en producció, permís 644 de `clave_nvidia.py` al
VPS (→ 600) i imatges generades antigues sense propietari registrat.

## v4.0.2 — Fix IndexedDB: BD pre-existente sin store (verificado E2E) — (21/12/2026)

Durante la prueba real del borrador detecté un caso que dejaba el respaldo
roto en silencio: si la base de datos `libraryds_borrador` existía antes
(creada por un script externo o una versión previa) **sin el store `docs`**,
`indexedDB.open(..., 1)` no disparaba `onupgradeneeded` (ya estaba en v1) y
todas las escrituras fallaban tragadas por el `.catch`.

**Fix**: `_idbAbrir` comprueba al abrir si el store existe; si no, cierra y
reabre con `version+1` para que el upgrade lo cree. Probado en ese estado
roto: la primera escritura repara la BD y el ciclo completo pasa.

### Verificación end-to-end (navegador real, sesión anónima)
1. Escribir en el editor → a los ~1,5 s (debounce) el borrador está en
   localStorage Y en IndexedDB ✅
2. Limpiar localStorage (simula quota llena o limpieza del navegador) ✅
3. Recargar → el borrador se restaura desde IndexedDB en <500 ms ✅
4. Borrar a propósito → IndexedDB no lo revive ✅

## v4.0.1 — Borrador local robusto (debounce + IndexedDB) — EN PRODUCCIÓN (21/12/2026)

### Qué cambia para quien escribe
1. **Escribir sin tirones**: antes, cada tecla serializaba el documento entero
   para guardarlo. Con una novela grande (80.000 palabras) se notaba como lag.
   Ahora el guardado real va 1,5 s después de la última tecla (debounce);
   mientras tanto, el texto ya está en pantalla al instante.
2. **El borrador sobrevive a un localStorage lleno o limpiado**: el mismo
   borrador se copia en IndexedDB del navegador (aguanta cientos de MB frente
   a los ~5 MB de localStorage). Al volver, si localStorage no tiene el
   borrador, se recupera de IndexedDB con aviso en el nombre del documento.
3. **Borrar a propósito sigue siendo borrar**: si el usuario vacía el
   documento, IndexedDB no lo revive en la siguiente visita.

### Privacidad
El borrador NO sale del dispositivo: IndexedDB es del navegador del usuario.
El servidor solo recibe lo que ya recibía (análisis, exportación, la copia
de multi-dispositivo de v4.0.0 con sus 30 días de caducidad).

## v4.0.0 — Documentos persistentes en disco + PDF 60× más rápido — EN PRODUCCIÓN (21/12/2026) — Documentos persistentes en disco + PDF 60× más rápido — EN PRODUCCIÓN (21/12/2026)

**Major**: cambia la semántica de almacenamiento de documentos, visible para el usuario.

### 1 · Persistencia de documentos en disco (la memoria ya no es la verdad)
- El texto de cada documento se guarda junto al original:
  `uploads/<archivo>.texto.json` (escritura atómica tmp+replace).
- La memoria del worker es **solo caché de lectura**: reiniciar el servidor
  ya no pierde ningún documento (verificado: 2 reinicios con una novela de
  463.555 caracteres, lectura desde disco en <0,8 s).
- Medido antes del cambio: un worker con 3 novelas llegó a **1,3 GB de RAM**
  que nunca se liberaban (sin `max-requests` en gunicorn, no se recicla).
  Después: **74 MB** estables.
- **Caducidad**: 30 días sin tocar → purgado al arrancar. El borrador de
  trabajo del usuario vive en su dispositivo; esta copia es la de servidor
  (multi-dispositivo, exportación).
- **Límite**: 40 documentos por usuario; al pasarse se purgan primero los
  más viejos del propio usuario (nunca los de otro).
- Privacidad intacta: la propiedad por identidad y el 404 silencioso se
  mantienen; el texto en disco solo se lee para el dueño.

### 2 · PDF con portada de imagen: de 2m21s a 2,6s
- Un PDF con UNA página sin texto (portada solo imagen) caía al orquestador
  Tesseract, que re-leía el libro entero (129 s medidos con 389 páginas)
  para devolver texto que luego se descartaba.
- Ahora el orquestador solo entra si RapidOCR **no llegó a procesar nada**
  (no instalado…). Si procesó las páginas y están vacías, es que son vacías.
- Subida del PDF de prueba: **2m21s → 2,6s**; texto idéntico (el Tesseract
  solo aportaba ruido en la portada).

### Corrección durante el desarrollo
- El primer parche de persistencia tenía una recursión infinita
  (`_doc_cargar` se llamaba a sí misma dentro del candado) por un
  reemplazo global demasiado amplio. Detectado perfilando paso a paso;
  corregido y verificado el ciclo completo ×2.

### Versiones internas
- v3.27.2 · fix del PDF (orquestador condicionado).
- v3.27.3 · capa de persistencia (se cierra como v4.0.0).
- Backups del código: `app.py.bak-pdf-20261221`, `app.py.bak-pdf2-20261221`,
  `app.py.bak-docs-20261221` (en `backend/`).

## v3.27.1 — LanguageTool integrado (corrector gramatical extra) — EN PRODUCCIÓN (18/12/2026) — LanguageTool integrado (corrector gramatical extra) — EN PRODUCCIÓN (18/12/2026)

### La mejora
La pestaña de corrección ahora **mezcla los avisos del corrector propio con los de
un servidor LanguageTool local** (instalado en el VPS). Resultado medido con un
texto de prueba: de 2 avisos propios a **7 en total** — caza «haber → a ver»,
«por que → porque», «tube → tuve», «lei → leí», errores que el corrector propio
no detectaba.

### Cómo funciona
- Si el servicio LanguageTool responde (127.0.0.1:8081, timeout 2 s), sus avisos se
  añaden a los propios **deduplicando** (mismo offset+longitud → manda el aviso propio).
- Si no responde (o no está instalado), **la corrección sigue exactamente igual** —
  degradación elegante, sin dependencia dura.
- Idiomas con LT: es-ES, ca-ES, en-US, gl-ES.
- El motor aparece como «languagetool» en la lista de motores del informe.

### Parche de sugerencias (falsos positivos de LT)
LT proponía «ley» como primera sugerencia para «lei» (el sustantivo). Ahora el
conector **prioriza la forma tildada** cuando la palabra original no lleva tilde
(«lei → leí», «tube → tuve»): en prosa moderna el verbo conjugado es lo común.
Verificado: `lei → [leí, ley, le]`.

### Servidor (VPS)
- `languagetool.service`: Java 17 headless + LT 6.6, puerto interno 8081, RAM limitada
  a 512 MB, en `/opt/languagetool/LanguageTool-6.6/` (392 MB). Renovación/reinicio
  automáticos vía systemd.
- Conector: `backend/correccion.py` (`_errores_languagetool()`), integrado en `revisar()`.

### Pruebas
- En VPS: texto de prueba → 7 avisos (2 propios + 5 de LT), orden de sugerencias
  corregido. En Mac sin LT: 2 avisos, sin error (degradación OK).
- Compilación py OK.

## v3.27.0 — Vista de cuadrícula para hojas + extracción de PDF más rápida (pypdfium2) — LOCAL, PENDIENTE DE DESPLIEGUE (16/12/2026)

Registro de versiones desplegada en producción (OuiHeberg, servicio #75382).
Documentación ampliada en `MEJORAS-vX.Y.Z.md` (qué se cambió y por qué) y
`REGISTRO-DESPLIEGUE-vX.Y.Z.md` (despliegue y validación).

## v3.27.0 — Vista de cuadrícula para hojas + extracción de PDF más rápida (pypdfium2) — LOCAL, PENDIENTE DE DESPLIEGUE (16/12/2026)

Inspirada en «Mceld» y «Mpdf» de MSoft. Son las dos primeras de tres mejoras
inspiradas en el catálogo de MSoft (tablas → PDFium → anotación), hechas por
fases y con copia de seguridad para poder volver atrás.

### Vista de cuadrícula para hojas (XLSX/ODS/CSV)
* **Nuevo endpoint** `GET /api/documents/<id>/tabla`: devuelve cada hoja como
  `{nombre, filas: [[celda, …], …]}`. Usa el **mismo motor stdlib** que
  `hojas.py`, así que **no añade dependencias** y no modifica el archivo
  original. Responde 415 con `formato` si no es hoja y 404 si no es tu
  documento (misma comprobación de propiedad que `/text` y `/maqueta`).
* **Frontend**: `visor-exacto.js` pinta la cuadrícula con una tabla por hoja
  (nombre, primera columna resaltada, filas alternas, scroll horizontal).
  Máximos de seguridad (50.000 celdas / 5.000 filas por hoja) con truncado
  honesto.
* **i18n**: nuevas claves `visor_hojas` y `visor_vacio` en los tres idiomas.

### Extracción de PDF más rápida (pypdfium2, como «Mpdf»)
* El PDF ya no se lee con pypdf (Python puro) por defecto: se usa
  **pypdfium2** (nativo, el mismo que ya usaba el OCR para PDF→imagen).
  Medido con un PDF de 300 páginas: **pypdf 24,5 s frente a pypdfium2 13,9 s
  (≈1,76× más rápido)** con el mismo texto.
* Se conserva la página-a-página (`texto_paginas`), que es lo que necesitan el
  OCR y `_coser_letras`. Si pypdfium2 no está instalado o falla, se cae a pypdf
  (degradación elegante). `paginas_archivo` también prefiere pypdfium2.
* Mismo motor de fabricante y coste: pypdfium2 ya estaba instalado en el
  backend para el OCR; **no hay dependencias nuevas**.

### Detalle técnico

**Añadido/corregido:** `backend/hojas.py` (`filas_de_hoja`, `_filas_de_csv/ods/xlsx`)
· `backend/app.py` (`/tabla`, extracción de PDF con pypdfium2 y `paginas_archivo`)
· `frontend/visor-exacto.js` (`pintarTabla`, conexión con `info.id`) ·
`frontend/script.js` (pasa `id` al visor) · `frontend/style.css` (`.visor-tabla*`)
· `frontend/idiomas/{es,ca,en}.json` · `pruebas_formatos.py` (sección 10 PDF).

**Pruebas:** `pruebas_hojas.py` sección 7 (cuadrícula XLSX/CSV, `/tabla`,
despachador) — **40 correctas** · `pruebas_formatos.py` sección 10 (PDF con
pypdfium2) — **30 correctas** · regresión **90**, i18n **70** · frontal **781 ✔**
(vista_libro Q/R incluidas).

## v3.26.6 — Runcomputer (gratuito) en la cadena de IA y en visión — LOCAL, PENDIENTE DE DESPLIEGUE (11/12/2026)

**Respaldo de coste 0** para las dos rutas que se quedaron sin servicio:

- `cadena_ia.py`: proveedor nuevo `runcomputer` (API OpenAI-compatible,
  `https://api.runcomputer.id/v1`), clave en `secrets/runcomputer-api-key`
  (configurable con `runcomputer_key_path`) o `runcomputer_api_key`.
  Modelo por omisión `deepseek-v4.1-flash-1017` (0 $, visión y tools);
  `subq-savant-1.4-free` (0 $, 4M de contexto) disponible para documentos
  enormes. `activos()` y `resumen()` lo reflejan.
- `app.py` `/consultar`: bloque `runcomputer` como segunda opción de la
  cadena, con el mismo patrón que FreeInference (reintento de la cadena si
  responde vacío o falla; el motivo queda en `intentos`).
- `ocr_orquestador.py`: `_runcomputer_vision()` y paso 3 de
  `analizar_visual()` — respaldo de visión cuando NVIDIA no está o no
  responde, respetando `PRESUPUESTO_VISION` y `_PLAZO_INTENTO_VISION`
  (medido: 9,9 s describiendo una imagen con texto).
- `frontend`: nombres y etiquetas i18n (es/ca/en) de `freeinference` y
  `runcomputer` en el orden de la cadena del panel «Control de IA».
- Tests: `pruebas_admin_ia.py` ya no depende del estado previo de
  `config_ia.json` (60/60); batería completa sin regresiones nuevas.

## v3.26.5 — 504 del análisis de imagen y FreeInference como primera opción — EN PRODUCCIÓN (10/12/2026)

**Motivo:** una foto de 5000×3500 devolvía 504 (OuiHeberg corta a 90 s) y
FreeLLMAPI respondía 503; la cadena se quedaba sin proveedor útil.

- `app.py` `/imagen/analizar`: la imagen se reduce a 2048 px en el lado
  mayor antes del OCR y del motor de visión; OCR con plazo de 30 s para no
  comerse el del análisis. Medido: HTTP 200 en 57 s y el texto se lee.
- `ocr_orquestador.py`: regla de plazo de visión
  (`transcurrido + plazo ≤ PRESUPUESTO_VISION`), un intento por tamaño y
  nunca se arranca un intento que no pueda terminar.
- Cadena de Consultas IA: FreeInference (GLM 5.3 Flash, 1M de contexto)
  como primera opción, con User-Agent de navegador (Cloudflare rechaza el
  de Python-urllib con error 1010) y clave en `secrets/freeinference-api-key`.
- `groq_chat()`: reintento con `openai/gpt-oss-20b` cuando el modelo
  configurado devuelve 404.

## v3.26.4 — Restauración fotográfica de 2 pasos con preservación de identidad — EN PRODUCCIÓN (09/12/2026)

**Restaurar / Restaurar + color** (pestaña Consultas IA → Mejorar imagen):

- Nuevo flujo validado con la propietaria sobre una fotografía familiar real:
  1) ClipSnap restaura en B/N preservando identidad («es perfecta»);
  2) ClipSnap colorea sobre la restaurada con prompt «hand-tinted»
     (colorear a la vez modificaba la cara, medido);
  3) mezcla LAB local en PIL: luminancia del paso 1 + color del paso 2.
- `servicios_externos.py`: prompt nuevo `CLIPSNAP_PROMPT_COLOR`; fix del
  formato de ClipSnap (ahora devuelve JSON con URL del resultado y hay que
  descargarla — antes se esperaban bytes directos y el motor daba None);
  degradación con gracia: si el paso 2 falla, se sirve la restaurada B/N.
- `app.py`: flujo de 2 pasos + mezcla LAB en `/imagen/mejorar`; la respuesta
  incluye `nota_motor` (motivo de degradación visible, antes se silenciaba).
- `frontend/script.js`: muestra `nota_motor` cuando existe.
- Tests: `pruebas_servicios_externos.py` 51/51.

## v3.15.3 — Acceso con Microsoft y correcciones OAuth — DESPLEGADA el 12/11/2026

**Motivo:** completar los proveedores de acceso (Microsoft nuevo, Apple
aplazado) y corregir dos defectos reales encontrados al verificar la
integración.

**Implementado:**
- **Microsoft Identity Platform** (OAuth 2.0 v2.0, endpoint `common`):
  proveedor completo con state + nonce + PKCE, validación de id_token con
  **emisor variable** (GUID de inquilino: prefijo + sufijo), correo
  (`email` o `preferred_username`), canje con el ámbito pedido, y creación/
  recuperación de cuenta sin duplicados ni fusión automática por correo.
  Botón «Continuar con Microsoft» en el acceso, visible **solo** cuando el
  proveedor está configurado; bloque de administración con instrucciones de
  registro en Entra y el callback `https://libraryds.duckdns.org/api/auth/oauth/microsoft/callback`.
- **Apple**: marcado «Aplazado» en administración; eliminado de la pantalla de
  acceso pública (no se presenta como disponible).
- **Corrección de raíz (medido en producción)**: el callback OAuth se enviaba
  con `http://` → `redirect_uri_mismatch` en Google. Añadidos `ProxyFix` y
  `_base_publica()` (LDS_URL_PUBLICA → cabeceras del proxy → https forzado
  salvo local), usados en los callbacks OAuth y en los enlaces de recuperación.
- **Corrección de raíz**: el botón «Quitar» credenciales no borraba nada
  (`fijar_config` con valores vacíos no hacía nada). Corregido para Google,
  Microsoft y Apple, con prueba de regresión.

**Pruebas:** OAuth 118/118 (flujo completo Microsoft, rechazos, CSRF, sin
duplicados, sin fusión, administración sin filtrar el secreto), zona de acceso
9/9 con el `auth.js` real, traducción 131/131, regresión 90 + aislamiento 50 +
i18n 70 + idiomas 34 = **693 comprobaciones, 0 fallos**.

**Verificado en producción**: `/health` → `3.15.3`; callback de Google con
`redirect_uri=https://libraryds.duckdns.org/api/auth/oauth/google/callback`
(antes salía `http://`, causa del `redirect_uri_mismatch`); «Quitar» credenciales
operativo; botón de Microsoft oculto mientras no haya credenciales y **cero**
textos de «pendiente» en la pantalla de acceso; Apple «Aplazado»; inicio de
sesión, aislamiento, cierre de sesión y recuperación de contraseña comprobados;
`/datos/`, credenciales y `MYMEMORY_CONTACT_EMAIL` intactos; 19/19 ficheros
verificados por SHA-256 tras descarga.
**Pendiente en producción**: acceso real con Google/Microsoft (necesita cuenta
del proveedor) e instalación de `ctranslate2`/`sentencepiece` al reconstruir el
entorno Python para el motor local Argos.
Detalles: `DESPLIEGUE-v3.15.3.md`. Requisitos de Entra: `MEJORAS-v3.15.3.md`.

## v3.16.0 · Escritor: persistencia, privacidad y seguridad (bloque 5) — LOCAL — 13/11/2026

**Añadido en el bloque 5 (acciones 121–150):**
- **Integridad de los almacenes** (`GET /api/escritor/integridad`): legibilidad,
  permisos y referencias de ESTE usuario (elemento huérfano, relación rota,
  capítulo sin parte, nota rota, documento sin fichero). Informa y no repara el
  contenido; corrige solo los permisos (fuerza 0600).
- **Copias de seguridad locales** (`POST /api/escritor/respaldo`,
  `GET /api/escritor/respaldos`): copia de los almacenes en
  `LDS_DATOS/respaldos_escritor/` con ficheros 0600 y carpeta 0700, con
  rotación de las últimas 5 copias (por fecha real). La lista solo da nombres y
  cifras, nunca rutas del servidor.
- **Exportación de datos** (`GET /api/escritor/exportar`): todo el contenido
  del propio usuario en un JSON (`formato: libraryds-escritor`), con descarga
  real (`Content-Disposition: attachment`).
- **Borrado total con confirmación** (`POST /api/escritor/borrar-datos`):
  exige escribir `BORRAR`; sin ella ni una coma se borra. Borra solo lo del
  propietario (incluidos los ficheros de sus documentos) y deja la cuenta
  intacta.
- **Auditoría de accesos** (`GET /api/escritor/auditoria`): registrar local de
  las acciones sensibles (exportar, copiar, borrar libros, borrar todo, modo
  privado, IA y sus bloqueos) con tope de 500 eventos y consulta limitada a lo
  propio.
- **Límites de entrada centralizados** (cuerpo ≤ 40 MB, 30 claves, listas de
  orden ≤ 500 textos) aplicados DESPUÉS de la sesión (401 manda), sin tapar los
  mensajes claros de cada ruta; 401 en las 34 rutas y 404 uniforme para todo
  recurso ajeno.
- **Interfaz «Mis datos»** dentro de Herramientas (sin añadir categorías al
  Asistente): integridad, copias, exportar, auditoría y borrado confirmado.

## v3.16.0 · Escritor: Asistente e IA (bloque 4) — LOCAL — 13/11/2026

**Añadido en el bloque 4 (acciones 091–120):**
- **Asistente con SUS 4 categorías reales** (consultas, continuidad, análisis,
  herramientas); ninguna queda «En desarrollo».
- **Análisis LOCAL** (`GET …/analisis`): cifras calculadas en el propio
  entorno (palabras, capítulos, vacíos, media, elemento por tipo, versiones…)
  que **cuadran con los datos enviados** y no usan ningún motor IA.
- **Continuidad LOCAL** (`GET …/continuidad`): hallazgos con código, mensaje y
  dónde están — capítulo vacío, posiciones repetidas, acontecimiento sin
  posición, nota rota, nombre repetido y relación huérfana. Libro limpio →
  lista vacía, sin mensajes inventados.
- **Punto ÚNICO de IA cerrado y validado**: `POST /api/escritor/ia/<funcion>`
  con lista cerrada (consulta, resumen, mejorar) que valida función, libro
  (404 uniforme), entrada y longitud **antes** de preparar nada, y
  `contexto_libro()` que **nunca mezcla libros ni cuentas** y respeta el
  límite de envío.
- **Motor real, no simulado**: se usa el proveedor LLM ya existente en
  LibraryDS; sin clave responde **503 con `sin_motor: true`** y explica qué
  hacer — jamás inventa una respuesta.
- **Modo privado total**: 403 con `bloqueado: true` en las tres funciones
  IA, aplicado **en backend** aunque se llame directamente a la ruta; el
  análisis y la continuidad locales siguen operativos (no sacan datos).
- **Interfaz**: consulta con la respuesta o el error real junto al
  formulario, continuidad con lista de hallazgos, análisis en tabla y
  herramientas (resumen/mejorar) por la ruta única.
- Pruebas: `backend/pruebas_escritor_b4.py` (**59/59**) y
  `pruebas_frontend/escritor.js` (**183/183**); regresión completa en verde.

Seguimiento detallado: `ESCRITOR-SEGUIMIENTO.md`. **NO desplegado: producción
sigue en v3.15.5.** Pendiente: bloques 5–6.

## v3.16.0 · Escritor: Universo Manuscrito completo (bloque 3) — LOCAL — 13/11/2026

**Añadido en el bloque 3 (acciones 061–090):**
- **Partes**: crear, renombrar y **reordenar** (`POST …/orden-partes` con la
  lista completa, validada contra el libro). Al borrar una parte **sus
  capítulos no se borran**: quedan sin parte.
- **Capítulos**: crear con o sin parte, editar (título/contenido/parte),
  reordenar sin duplicados y borrar; cada uno conserva SU contenido.
- **Editor de escritura con estados reales**: `guardando` → `guardado` →
  `pendiente` → `error`, **autoguardado con debounce** (1,5 s) y «la última
  petición gana» para no corromper el texto con guardados encadenados.
- **Nada se pierde al navegar**: antes de cambiar de capítulo, universo o libro
  se vacía lo pendiente (`vaciarEditor`/`navegarSeguro`); **si el guardado
  falla, el texto sigue en pantalla** y se avisa, en lugar de cambiar de vista
  y perderlo.
- **Texto íntegro**: párrafos, acentos, signos y tabuladores se guardan tal
  cual (no se normaliza la prosa del escritor); límite técnico documentado con
  mensaje claro.
- **Notas separadas del manuscrito**, ahora asociables a libro, **parte** o
  capítulo (marcador `AUSENTE`: sin clave no se toca, con clave vacía se vacía).
- **Versiones recuperables**: guardan el contenido real del momento; al
  recuperar, **el estado anterior se guarda como versión** (nunca se pierde).
- Manuscritos extensos (~150 KB) verificados íntegros y recuperables tras una
  interrupción.
- Pruebas: `backend/pruebas_escritor_b3.py` (**57/57**) y
  `pruebas_frontend/escritor.js` (**139/139**); regresión completa en verde
  (24 baterías, ver `ESCRITOR-SEGUIMIENTO.md`).

Seguimiento detallado: `ESCRITOR-SEGUIMIENTO.md`. **NO desplegado: producción
sigue en v3.15.5.** Pendiente: bloques 4–6.

## v3.16.0 · Escritor: Universo del libro completo (bloques 1 y 2) — LOCAL — 13/11/2026

**Añadido en el bloque 2 (acciones 031–060):**
- **Personajes, Lugares y Objetos**: crear, editar, consultar y eliminar de forma
  segura, con nombre/descripción/notas y validación de unicidad por categoría y
  libro (nunca se duplica por un doble clic).
- **Cronología real**: cada acontecimiento tiene una referencia textual libre
  («hace tres años») y una **posición relativa** (`t`, puede ser negativa). El
  orden se calcula de ellas; **no se inventan fechas** y las posiciones repetidas
  se avisan en vez de decidirse en silencio.
- **Relaciones**: crear, **editar** (elementos, tipo y nota), eliminar y
  consultar; no se permiten entre elementos de libros distintos ni duplicadas, y
  al eliminar un elemento sus relaciones se limpian.
- **Documentación integrada**: subida, listado, asociación a elementos, descarga
  y borrado **reutilizando el almacén de documentos de LibraryDS**
  (`UPLOAD_FOLDER`), con nombre único y propiedad comprobada; un documento de
  otra cuenta responde 404.
- **Búsqueda básica** dentro del libro (elementos, capítulos, notas y
  documentos) con fragmento y contexto; nunca cruza libros ni cuentas.
- Aislamiento reforzado: 6 rutas devuelven **404 uniforme** para recursos ajenos
  (no revelan si un identificador existe).
- Pruebas: `backend/pruebas_escritor_b2.py` (**84/84**) y
  `pruebas_frontend/escritor.js` (**109/109**).

**Correcciones:** ficheros de 0 bytes rechazados; `T()` del frontal reenvía
variables de i18n; `pruebas_traduccion` lee la versión de `version.txt` en lugar
de fijar `'3.15'`.

Seguimiento detallado: `ESCRITOR-SEGUIMIENTO.md`. **NO desplegado: producción
sigue en v3.15.5.** Pendiente: bloques 3–6 (autorización requerida).

## v3.16.0 · Escritor: sección integrada (bloque 1 de 6) — LOCAL, NO desplegada — 13/11/2026

**Motivo:** incorporar a LibraryDS un espacio de trabajo para escritores
(**Escritor**) con tres universos: Universo del libro, Universo Manuscrito y
Asistente y análisis. **No es una aplicación independiente**: reutiliza la
autenticación, los permisos, el almacén JSON atómico, el i18n y la identidad
visual de LibraryDS.

**Implementado en el bloque 1 (acciones 001–030):**
- 🔧 `backend/escritor.py` (nuevo): libros, elementos (personajes, lugares, objetos,
  cronología), relaciones, partes, capítulos, notas y **versiones con contenido
  real**; aislamiento por propietario **y** libro en todas las funciones.
- 20 rutas nuevas `/api/escritor/*` en `app.py`, protegidas por `_proteger`
  (401 sin sesión) y con 404 uniforme para recursos ajenos.
- **Modo privado total**: punto único de bloqueo IA en el backend
  (`ia_permitida`) + ruta `/api/escritor/ia/<funcion>` que rechaza con 403; el
  front muestra el mensaje exacto acordado.
- 🔧 `frontend/escritor.js` (nuevo) + pestaña «Escritor» **después de «Consultas
  IA»** + panel con los tres universos y sus 15 categorías exactas.
- 64 reglas `.esc-*` en `style.css` que **reutilizan las variables de color**
  existentes (identidad marrón/crema) y adaptación a móvil.
- 87 claves i18n nuevas en es/ca/en (1023 por idioma).
- Editor de escritura con autoguardado, guardado manual y estados
  «guardando / guardado / cambios pendientes / error» (el texto no se borra ni se
  marca como guardado si falla).
- Pruebas: `backend/pruebas_escritor.py` (**64/64**) y
  `pruebas_frontend/escritor.js` (**99/99**); regresión completa en verde.
- Backup externo (fuera de `versiones/`):
  `/Users/albertruiz/LibraryDS-BACKUPS/pre_escritor_bloque1_20261112_234542/`.

**Documentado:** `ESCRITOR-SEGUIMIENTO.md` (estado de las 30 acciones,
incidencias y decisiones). **Pendiente:** bloques 2–6 (031–180), que requieren
autorización expresa. **NO desplegado: producción sigue en v3.15.5.**

## v3.15.5 — Cuentas, identidad, correo y Free/Pro — DESPLEGADA Y VERIFICADA el
12/11/2026

**Motivo:** la recuperación de contraseña no funcionaba (el usuario pulsó «He
olvidado la contraseña» y no recibió ningún correo), «Mi cuenta» no mostraba
Microsoft, el nombre de usuario salía como `persona_…`, se podían crear cuentas
duplicadas al entrar con Google y Microsoft, y no existía forma de solicitar una
cuenta Pro.

**Causa raíz del correo:** `_enviar_correo` exigía AUTH siempre, así que un
servidor sin AUTH hacía fallar el envío completo; además la respuesta al usuario
cambiaba cuando el envío fallaba, revelando si el correo tenía cuenta.

**Implementado:**
- **Recuperación con código de 6 cifras** (y enlace equivalente): hash en disco,
  15 minutos, un solo uso, código nuevo invalida el anterior, 5 intentos máximo,
  sin enumeración de cuentas. Pantalla para introducir el código + contraseña
  nueva + repetir + confirmación.
- **Envío SMTP corregido** (tolera servidores sin AUTH) y **botón «Enviar correo
  de prueba»** en Administración con resultado real.
- **Nombre desde el perfil** del proveedor y **cambio de nombre** con unicidad
  real en el servidor (mensaje exacto: «Nombre de usuario ya en uso, prueba
  otro»; probado con peticiones simultáneas).
- **Sin cuentas duplicadas**: con correo verificado por el proveedor, la identidad
  se vincula a la cuenta existente.
- **«Mi cuenta»**: Microsoft visible con vincular/desvincular reales y protección
  del último método de acceso (defecto real corregido: se comprobaba una copia
  vieja del registro).
- **Free**: banda discreta con texto traducido + aviso al iniciar sesión +
  «Solicitar cuenta Pro».
- **Pro**: 365 días de vigencia con fechas reales, banda discreta, aviso a los 7
  días con correo único por ciclo, renovación por aprobación administrativa.
- **Administración**: sección de solicitudes Pro (aprobar/rechazar).
- **Contraste corregido** en la pantalla de recuperación (1,8:1 → >11:1).
- **Dos defectos graves corregidos**: un `_evento` dentro de `with _lock` colgaba
  las peticiones, y el token del enlace se trataba como su hash.

Detalles: `MEJORAS-v3.15.5.md`. Despliegue: `DESPLIEGUE-v3.15.5.md`
(**10/10 ficheros verificados por SHA-256**; copia recuperable completa y probada
por restauración real en `/Users/albertruiz/LibraryDS-BACKUPS/`, fuera de
`versiones/`; datos, credenciales y otros proyectos intactos).

**Verificación en producción: 38/38** (tras el reinicio en OuiPanel). El proceso en
memoria ejecuta v3.15.5, demostrado por rutas que no existían en 3.15.4
(`/api/auth/recuperar/verificar`, `/api/auth/nombre`, `/api/auth/pro/solicitar`,
`/api/admin/correo/prueba`) y por los textos nuevos del flujo de recuperación.
Contraste medido en producción: **12,78:1** (antes 1,8:1).

**Incidencia de despliegue corregida**: se omitió `frontend/style.css` en la
primera transferencia; la detectó la validación en navegador real y se transfirió
con SHA-256 verificado.

**Pendiente de prueba real**: envío por Gmail (botón «Enviar correo de prueba»),
recepción del código de recuperación y acceso real con Microsoft (se denegó la
autorización en la prueba manual).

## v3.15.4 — Administración OAuth fiable — DESPLEGADA Y VERIFICADA el 12/11/2026

**Motivo:** en producción v3.15.3 la sección Administración → Microsoft no
mostraba los campos de Client ID y Client Secret, y en Google no había forma
fiable de saber si el Client ID y el secreto estaban guardados.

**Causa raíz:** `index.html` cargaba los recursos con la versión **fija**
(`auth.js?v=3.14.0`), así que el navegador seguía usando su copia en cachá de
versiones antiguas. El código correcto estaba desplegado; no llegaba al
navegador. **Corregido de raíz:** el backend inyecta la versión real en cada
respuesta (`?v={{LDS_VERSION}}` + `Cache-Control: no-cache`), de modo que cada
versión sirve URLs distintas.

**Implementado:**
- **Conservación del secreto**: guardar con el campo de secreto vacío ya no
  borra el secreto guardado (antes cada «Guardar» lo destruía). Solo «Quitar»,
  con confirmación previa, elimina la configuración del proveedor.
- **Estado de credenciales explícito** en Administración, para Google y
  Microsoft: «Credenciales completas» / «Credenciales incompletas» / «sin
  credenciales», con línea «Client ID: guardado/ausente · Secreto:
  guardado/ausente». El valor del secreto **nunca** viaja al cliente
  (`resumen_config()` solo devuelve booleanos).
- Separación explícita entre **estado de credenciales** y **estado de
  funcionamiento**: ningún proveedor se marca «Autenticación verificada» sin una
  prueba real; Apple sigue «Aplazado».
- `pintarOAuthLogin()` extraída a función reutilizable: el botón público de
  Google/Microsoft aparece o desaparece al guardar o quitar, sin recargar.
- Título de la sección OAuth corregido (decía «Google/Apple», omitía Microsoft).
- **Despliegue**: 9 ficheros transferidos a producción y verificados por
  descarga + SHA-256 (9/9 idénticos); respaldo previo de la v3.15.3 en
  `versiones/copia_produccion_v3.15.3_antes_v3.15.4_20261112_134509/`;
  script de verificación `despliegue/verificar_produccion.sh`.
- 7 claves i18n nuevas en es/ca/en; pruebas nuevas: sección 5b en
  `pruebas_auth_oauth.py` (23 comprobaciones) y `pruebas_frontend/oauth_admin.js`
  (26 comprobaciones sobre el DOM real).

**Pendiente:** acceso real con Google (cuenta del propietario) y con Microsoft
(introducir credenciales de Entra y completar un inicio de sesión). Sin ellos no
se puede declarar la autenticación verificada.

Detalles: `MEJORAS-v3.15.4.md`. Despliegue: `DESPLIEGUE-v3.15.4.md`
(activada por reinicio en OuiPanel). Verificación: `VERIFICACION-v3.15.4.md`
(**20/20** comprobaciones, código nuevo demostrado en memoria, 9/9 ficheros
idénticos por SHA-256, 0 errores 5xx, 0 errores de JS).

**Incidencia encontrada en la verificación**: `frontend/ocr-profundo.js` nunca se
transfirió al servidor (omisión anterior a esta versión, desde v3.9.0): la función
de OCR profundo queda inhabilitada en producción aunque el backend está
desplegado. Corrección preparada (un fichero estático, sin reinicio) **pendiente
de autorización** del propietario.

## v3.15.2 — Motores locales, cuota MyMemory y betacode (LOCAL, sin desplegar)

**Motivo:** completar los elementos pendientes de v3.15.1: motor propio local
viable en el hosting, cuota ampliada de MyMemory y motor clásico sin depender del
entorno.

**Implementado:**
- **Argos Translate sin stanza ni torch** (`backend/motor_argos.py`): usa
  directamente `ctranslate2` + `sentencepiece` (ruedas ligeras con soporte
  Linux x86_64 / Python 3.13 comprobado en PyPI) sobre los ficheros del paquete
  Argos, y segmenta con la capa lingüística del proyecto. **Traducción real
  probada**: en→es en 0,87 s y pivote ca→es en 2,59 s, camino declarado. Los
  pares en formato antiguo (`bpe`) se detectan y se declaran, no se fingen. Tope
  de disco configurable; instalación bajo demanda.
- **MyMemory con cuota ampliada** mediante `MYMEMORY_CONTACT_EMAIL` (alias
  `LDS_MYMEMORY_DE`): el backend añade el parámetro oficial `de` a las
  peticiones. Comprobado con una llamada real. El correo no se expone nunca al
  frontal, a las respuestas ni a los registros. MyMemory sigue siendo solo reserva.
- **betacode vendorizado** (`backend/terceros/betacode/`, 32 KB, Python puro) con
  carga por ruta de fichero: el análisis morfológico del griego ya no depende de
  que el hosting instale el paquete (probado bloqueando el paquete del sistema).
- **Corrección de raíz del orden de motores**: con Argos operativo, el orden
  anterior habría sustituido al motor principal (NVIDIA) por el local. Ahora
  AUTO es LLM → Argos (alternativa local solo si el principal falla, con el
  motivo declarado) → MyMemory (reserva). Verificado con seis caminos de prueba.
- `requirements.txt` declara la pila ligera (`ctranslate2`, `sentencepiece==0.2.1`,
  ambos con rueda cp313 Linux x86_64 comprobada en PyPI) y documenta que el
  arranque no descarga ni carga nada (comprobado con la red bloqueada).
- Pruebas: batería específica 131/131, regresión 630 comprobaciones, 6 casos de
  calidad real con clave del servicio, MyMemory real con `de`, arranque sin red.

**Configuración pendiente para el propietario** (no es código): definir la
variable `MYMEMORY_CONTACT_EMAIL` en el panel de OuiHeberg con el valor del
correo de contacto. Procedimiento completo en
`MEJORAS-TRADUCCION-v3.15.2.md`.

**NO desplegado.** Producción intacta en v3.15.1.
Documentación: `MEJORAS-TRADUCCION-v3.15.2.md` (esta versión amplía
`MEJORAS-TRADUCCION-v3.15.1.md`).

## v3.15.1 — Traducción: motor propio, clásicas e idiomática — DESPLEGADA el 12/11/2026

**Motivo:** la pestaña Traducción era un traductor literal de 7 idiomas, sin
expresiones idiomáticas, sin lenguas clásicas, sin exportación profesional y con
una petición que moría contra el proxy de OuiHeberg (~90 s). El encargo pedía
además recuperar el trabajo anterior de LibraryDS y DetectStudio en lugar de
empezar de cero.

**Antecedentes recuperados (DetectStudio):** motor de traducción por LLM con
troceo e historial, `motor_clasicos.py` (latín con `open_words`, griego con
**Morpheus** + betacode, 34 MB de stemlib) y el modelo de detección
**fastText** de 176 idiomas (CC BY-SA 3.0). Nunca existió en producción Argos ni
LibreTranslate ni traductor automático de clásicas: lo recuperado es análisis
morfológico, y así se usa.

**Implementado:**
- **14 idiomas** (11 modernos + latín, griego clásico, griego homérico) y las
  110 direcciones modernas + 66 con clásicas, con detección combinada
  (escritura → morfología latina → fastText recuperado → perfiles) y variantes
  pt-BR/pt-PT y zh-CN/zh-TW.
- **Arquitectura de motores**: Argos (propio, local, sin cuota) con
  disponibilidad **comprobada** (no supuesta) y pivote por inglés declarado;
  LLM contextual del servidor (calidad idiomática, registro, clásicas); MyMemory
  como reserva externa con cuota. Cada respuesta declara motor, proveedor, modelo
  y camino. El usuario puede forzar el motor.
- **Motores clásicos integrados como evidencia**: el análisis morfológico real
  (lema, categoría, caso, sentido) se pasa al traductor y se muestra en la
  interfaz, con caché y presupuesto de tiempo (el analizador latino tarda ~20 s
  por palabra).
- **Expresiones idiomáticas explicadas**: detección real durante la traducción
  con 11 datos por expresión (original, sentido literal/real, equivalente,
  por qué no literal, significado del equivalente, registro, alternativas,
  justificación, confianza) y marca de «probable» cuando la detección es dudosa.
- **Trabajo asíncrono + caché persistente** (máquina de v3.14.1), coordinación
  por documento (una respuesta tardía de otro texto no pinta), instrucciones de
  usuario efectivas y glosario como contexto.
- **Comprobaciones de integridad**: párrafos, alfabeto del destino (árabe,
  chino, griego) y residuo sin traducir.
- **Exportación real** (PDF/DOCX/HTML/ODT/TXT) con el documento traducido y su
  estructura; flujo OCR → traducción → documento profesional validado con motor
  OCR real (Python 3.13).
- **Interfaz rediseñada**: 5 zonas, rejilla, tarjetas homogéneas, adaptativo,
  RTL para árabe, análisis morfológico visible, selector de motor.
- **i18n** del servidor y del frontal (es/ca/en) para todos los mensajes nuevos.

**Compatibilidad OuiHeberg (comprobada, no supuesta):** el LLM contextual y
MyMemory operan; `betacode` es Python puro (añadido a requirements); `open_words`
(64 MB) se instala como recurso en `/datos/recursos/`; Morpheus necesita binario
por plataforma (fuentes recuperadas); fastText y Argos **no** son instalables en
el host compartido (distribución de código que requiere compilador / torch) y el
código lo declara con honestidad en lugar de simularlo.

**Pruebas:** batería específica 90/100 ✔ (100 con OCR real), regresión 720
comprobaciones ✔, calidad idiomática validada con clave real («¡Choca los cinco!»
→ High five!; «toca el dos» → time to hit the road; «El cotxe m'ha fet figa» →
«El coche me ha dejado tirado»).

**Validado en producción** (14/14 ficheros verificados por SHA-256 tras descarga):
traducción real completada en ~50 s con el proveedor del servicio; idiomática real
(«¡Choca los cinco!» → High five! con los 11 datos); árabe real con 48 caracteres
RTL; `/traducir/motores` declara honestamente que Argos y los motores clásicos no
están operativos en el hosting (motivo exacto); rutas protegidas 401; `auth.js`,
`i18n.js` y `/datos/` intactos. Pendiente conocido: instalar `betacode` al
reconstruir el entorno Python para activar la evidencia morfológica griega
(`open_words` sigue siendo recurso opcional en `/datos/recursos/`).
Detalles: `REGISTRO-DESPLIEGUE-v3.15.1.md`.

## v3.14.1 — DESPLEGADA el 11/11/2026

**Motivo:** las dos limitaciones que v3.14.0 dejó anotadas, ambas medidas en
producción: (1) si un trabajo de IA tardaba más que el ciclo de sondeo del frontal
(~7 min), el bloque podía seguir mostrando la lectura del documento anterior;
(2) un trabajo podía tardar ~14 min (dos esperas de 300 s + reintento) mientras el
frontal dejaba de sondear a los ~7 min.

**Corregido (backend + frontal):**

- **Coordinación explícita documento ↔ trabajo ↔ resultado** (`script.js`): cada
  documento tiene una huella local; el seguimiento de la IA solo lo crean la acción
  del usuario y la reanudación al cargar. Una consulta tardía con el texto de OTRO
  documento ya no toma el control del bloque (defecto real encontrado y corregido en
  las pruebas: la lectura del documento anterior se pintaba sobre el nuevo).
- **Guarda de documento activo** (`iaEsDocumentoActivo`): si el documento cambia o
  se borra mientras el motor local responde, sus resultados no se pintan.
- **Cambio / borrado / sustitución invalidan al instante** (`iaInvalidarDocumento`):
  se detienen los sondeos y se borra el marcador; los resultados válidos siguen
  cacheados en el servidor para cuando se pidan.
- **Bloque huérfano**: si el panel Literario se re-renderiza, el bloque de lectura se
  reconstruye (antes un resultado tardío pintaba en un elemento ya desconectado).
- **Reanudación al recargar / al volver a entrar** (`iaReanudarPendiente`): el
  marcador por identidad conserva el documento con trabajo; al cargar se REANUDA la
  consulta (nunca se relanza el trabajo). Corregida la carrera con `auth.js`: la
  reanudación se rehace si la identidad llegó después.
- **Máquina de estados del trabajo** (`app.py`): `pendiente → en_proceso →
  completado | fallo`, con la edad real del trabajo; el frontal distingue los cinco
  estados y muestra el motivo real cuando el proveedor falla.
- **Persistencia del resultado** (`<LDS_DATOS>/cache_ia.json`, 0600, escritura
  atómica): la lectura o el motivo sobreviven a recargas de página y a reinicios del
  servicio (nunca contiene claves ni datos de usuario).
- **Sondeo mientras el trabajo siga activo**: espera creciente (1,5 s → 15 s) y
  horizonte muy superior al peor caso medido; si se agota, se dice la verdad
  («sigue en curso y no se ha perdido») sin inventar resultado ni darlo por perdido.
  El horizonte mide el esfuerzo de ESTA sesión, no la edad total del trabajo.
- **Sin duplicados**: un solo trabajo por documento y dominio; el resultado cacheado
  no recalcula; un fallo vigente no reintenta (TTL 300 s).

**Validado en local y en producción.** En local: 50 comprobaciones de la batería
específica + 574 de regresión en verde y los 12 escenarios de la interfaz con
proveedor simulado. En producción (clave NVIDIA real del servicio —misma que la del
Escritorio, comprobado por hash, sin transferir ni tocar—): `/literario_ia`
`en_proceso` (0 s) → lectura completa en 25,7 s; `/analyze_ia` completado con
checklist y contraste; camino de fallo real con HTTP 429 mostrando el motivo real y
el análisis local intacto; lectura real recuperada desde la caché persistente
(`/datos/cache_ia.json`, 0600) sin llamar al proveedor; cambio y borrado de
documento invalidando resultados anteriores; sesión conservada tras recargar; i18n
es/ca/en; rutas protegidas 401; `/datos/`, `auth.js` e `i18n.js` intactos; 7/7
ficheros verificados por SHA-256 tras la descarga.
Detalles: `MEJORAS-v3.14.1.md` y `REGISTRO-DESPLIEGUE-v3.14.1.md`.

## v3.14.0 — desplegada el 11/11/2026

**Motivo:** la lectura de la IA (NVIDIA Step 5) nunca llegaba al usuario en
producción: el proxy inverso (openresty) corta la petición a ~90 s mientras el
modelo tarda 80-300 s → 504 medido con textos de 350, 4 000 y 11 889 caracteres.

**Corregido / añadido (14 ficheros; D1-D6):**

- **D1 — IA asíncrona** (`app.py`, `script.js`): la petición responde al instante
  (`en_proceso`), el trabajo se lanza en un hilo **una sola vez por contenido** y el
  frontal sondea cada 20 s. El resultado se cachea por identidad de texto, así que
  reintentar o recargar no repite la llamada al proveedor.
- **D2 — frases repetidas** (`literario_analisis.py`): el resumen ya lista TODAS las
  frases que se repiten (antes el usuario veía 4 categorías y ninguna frase).
- **D3 — matización de duplicados**: una repetición puede ser deliberada (énfasis,
  cita, voz del personaje); la recomendación ya no dice «eliminar sin más».
- **D4 — recuento legible** al leer texto sin etiquetas (espacio antes de los dos
  puntos).
- **D5 — concordancia**: «1 aparición (1 elemento distinto)» vs «54 apariciones
  (24 elementos distintos)».
- **D6 — textos por defecto traducidos** en la franja de indicadores (idiomas es/ca/en).
- `capa_linguistica.py`: corrige un `IndexError` real existente en producción.

**Validado en producción** (recorrido real tras openresty, clave NVIDIA real):
camino de éxito `en_proceso` (0,2 s) → lectura completa en 18 s; camino de fallo
honesto (`motivo`, sin fugas de clave, interfaz: «La IA no estaba disponible: el
análisis local está completo»); trabajos de 507/586 s sin que gunicorn cortase el
hilo (`--timeout 180` no aplica a los hilos); sesión conservada en 18 sondeos;
pestañas Literario/Editorial; documento nuevo; i18n; rutas protegidas 401/403.
Detalles e incidencias: `REGISTRO-DESPLIEGUE-v3.14.0.md`.

**Pendiente conocida** (para una futura versión, a decisión del propietario): si un
trabajo tarda más que el ciclo de sondeo del frontal (~7 min), el bloque IA puede
seguir mostrando la lectura del documento anterior.

## v3.13.0 — desplegada el 11/11/2026

Clave NVIDIA del servicio desde fichero privado (`/datos/secrets/lds_nvidia_key`,
0700/0600) en lugar de variable de entorno; nunca expuesta. Verificado en
producción: `/literario_ia` 85,2 s y `/analyze_ia` 79,2 s con lectura real.

## Historial anterior

`MEJORAS-v3.6.0.md`, `MEJORAS-v3.7.0.md` (rediseño de acceso), `MEJORAS-v3.9.0.md`,
`MEJORAS-v3.10.0.md`, `MEJORAS-v3.11.0.md`, `MEJORAS-v3.12.0.md` (endpoints
`/literario_ia`, `/analyze_ia`) y `REGISTRO-DESPLIEGUE-V3.12.0.md` (incluye la
ampliación v3.13.0).

## v3.16.0 · Escritor bloque 6 — Acabado y regresión final — LOCAL, 13 Nov 2026

- **Recuperación del estado cortado**: `backend/app.py` había quedado truncado
  durante la sesión anterior. Restaurado desde el paquete del bloque 5 y
  re-aplicado el arreglo de estáticos descubierto en el navegador:
  `/escritor.js` y `/ocr-profundo.js` faltaban en `PUBLICAS` y
  `ESTATICOS_PERMITIDOS`, así que la sección Escritor se abría VACÍA (401
  silencioso). Ahora se sirven y cada `/api/…` sigue exigiendo sesión.
- **Ayuda contextual en los tres universos**: una frase i18n (`esc_ayuda_libro`,
  `esc_ayuda_manuscrito`, `esc_ayuda_asistente`) bajo la barra de categorías,
  enlazada al arranque, al cambio de pestaña y a cada repintado.
- **Títulos de categorías sin pluralizar a ojo**: mapa explícito
  `TITULOS_ELEMENTO` en `escritor.js` («Lugares», no «Lugars»); la prueba del
  frontal recorre las 17 categorías de los 3 universos y falla si una clave i18n
  se escapa a la pantalla (esto es lo que cazó el fallo en el navegador).
- **7 claves i18n nuevas** en es/ca/en con paridad exacta (1 098 por idioma).
- 🔧 **Pruebas**: Escritor 362/362 backend · frontal 363/363 · regresión completa
  de LibraryDS en verde. Limitaciones del entorno documentadas en
  `ESCRITOR-SEGUIMIENTO.md` (fixture perdida de `pruebas_literario`, credenciales
  IA de `pruebas_ia_asincrona`, dependencias OCR, `--lento` de OCR profundo).
- **Producción NO modificada** (v3.15.5).

## v3.17.0 · Saneamiento y capa de calidad «No AI Slop» — LOCAL, 14 Nov 2026

- **Saneamiento del paquete de recuperación**: el paquete del 14/11 04:23
  contenía datos de desarrollo (clave IA, cuentas y sesiones locales) y 102
  copias `.bak`/`.backup`. Nuevo paquete **limpio** (`versiones/
  paquete_v3.16.0_limpio_…`) sin secretos, sin `.bak` y sin `.pyc`, con
  manifiesto SHA-256 verificado (1 339 entradas) y un `LEEME.txt` que explica
  qué datos respaldar aparte y cómo restaurar.
- **`REVERSION.md` corregido**: apunta a las copias REALES (`versiones/`),
  porque las carpetas `~/LibraryDS-BACKUPS/` citadas antes ya no existen.
- **`PROGRESO.md`**: la sección obsoleta del bloque 6 (enfoque i18n-skeleton
  abandonado) queda marcada como OBSOLETA, con la decisión conservada como
  historial.
- 🔧 **Pruebas pendientes resueltas**:
  · `pruebas_ia_asincrona` 21/21 — la ruta comprueba
    `ia_editorial_disponible()` antes de llamar al motor, así que la prueba
    simulaba solo el motor y se quedaba en «no_disponible»; ahora declara
    disponible el motor simulado (misma simulación, no se falsea producción).
  · `pruebas_v270` 68/68 — las aserciones C.9/C.10 buscaban el cierre del
    formulario con comillas simples; `auth.js` (v2.7.0) usa comillas dobles.
  · `pruebas_literario` sigue SIN PODERSE ejecutar: su fixture
    `/tmp/lds_doc20.txt` se perdió al limpiar `/tmp` y exige una puntuación
    Fernández exacta (64.8) del texto original; no se regenera sin inventar
    datos.
  · `pruebas_ocr_local`: omitida por diseño — falta
    `rapidocr-onnxruntime` (dependencia ML grande; no se instala sin evaluar
    su necesidad).
- **Capa de calidad «No AI Slop» (nuevo)**: segunda pasada LOCAL sobre los
  informes de la pestaña «Análisis IA» (`/analyze-ia`), antes de presentarlos:
  corta relleno y puntualiza atribuciones o cifras que el documento no
  respalda, conservando siempre toda conclusión válida. Sin llamadas IA
  adicionales (coste cero) y con degradación segura: si la capa falla, el
  informe original se presenta tal cual. El frontal muestra una nota honesta
  solo cuando hubo mejoras. Módulo `backend/calidad_ia.py`, pruebas
  `pruebas_calidad_ia.py` (36/36) y `pruebas_frontend/calidad_ia.js` (12/12).
- **Traducciones**: 2 claves nuevas (`ia_calidad_titulo`, `ia_calidad_nota`)
  en es/ca/en con paridad exacta (1 100 por idioma).
- **Producción NO modificada** (sigue en v3.15.5).

## v3.17.1 · Cierres pendientes — LOCAL, 14 Nov 2026

- **`pruebas_literario` 70/70 (antes 3 fallos por fixture): fixtures RECUPERADAS
  de fuentes propias del Mac, no inventadas.** `/tmp/lds_doc20.txt` se
  reconstruye desde el `.docx` original (legibilidad 64.8/100 con la métrica del
  proyecto, la referencia que la batería exige) y `/tmp/lds_doc_4_vertices_KDP.txt`
  desde el PDF corregido de «Los cuatro vértices del corazón — El salto»
  (28 capítulos, Clara y Andrea), reparando solo los límites de línea que la
  extracción del PDF había fundido. Ubicación duradera en `~/fixtures_lds/`
  (fuera del repo y de los paquetes) con su `LEEME.txt` de procedencia.
- **`pruebas_ocr_local` 21/0 (antes 19/1): corregido el fallo preexistente de
  13.1.** La expectativa esperaba `tamano_max_mb == 48`, pero desde v3.8.0 el
  techo real es `MAX_CONTENT_LENGTH` de Flask (128 MB) y el clampeo
  documentado es 1–256 MB. Se comprueba ahora el comportamiento real en los dos
  extremos (13.1 nuevos límites, 13.1b valores imposibles) y se devuelve la
  configuración al estado que espera 13.4. `OCR-LOCAL.md` actualizado.
- **`dom_traduccion` ejecutada (20/20):** se prepara el árbol UI
  (`preparar_ui_v3150.py`), se arranca el servidor aislado en 127.0.0.1:5402 con
  clave NVIDIA ficticia (sin coste) y jsdom por `NODE_PATH`. Listas es/ca/en,
  RTL, motor declarado, tarjetas de expresiones, exportación y seguimiento por
  documento, todos correctos.
- **OCR local: recomendación documentada, nada instalado.** El bloqueo real es
  `onnxruntime` (no hay distribución para Python 3.14.7), no «rapidocr»:
  `pip install --dry-run` devuelve `ResolutionImpossible` y
  `No matching distribution found for onnxruntime`. El resto de dependencias
  (opencv-python, shapely, pyclipper) sí tendría ruedas. Coste si algún día
  procede: ~200 MB y 0,3–0,9 GB de RAM por motor. El OCR universal (Tesseract)
  funciona hoy.
- **IA con motor real: pendiente por coste.** La clave NVIDIA existe y es válida
  en local sin aislar (`backend/secrets/lds_nvidia_key`, 0600); las pruebas
  aisladas la ocultan por diseño y usan motor simulado. No se ha hecho ninguna
  llamada real: requiere autorización expresa.
- **Capa «No AI Slop» reverificada:** 0 referencias de red en
  `backend/calidad_ia.py`; la batería propia cubre la degradación segura y el
  informe conservado sin cambios (`pruebas_calidad_ia.py` 36/36,
  `pruebas_frontend/calidad_ia.js` 12/12).
- **Documentación:** `ESCRITOR-SEGUIMIENTO.md` (sección «CIERRES PENDIENTES»),
  `OCR-LOCAL.md`, `DOCUMENTACION-TECNICA.md` §14.
- **Producción NO modificada** (sigue en v3.15.5).

## v3.17.1 · Cierre de credenciales y continuidad — LOCAL, 14 Nov 2026

- **Credenciales inventariadas (sin rotar).** Tres credenciales localizadas:
  NVIDIA (A) en `backend/secrets/lds_nvidia_key` (0600, la usan Análisis
  Editorial y Literario), NVIDIA (B) en el Llavero de macOS (`ia_nvidia`, la usa
  el OCR profundo) y Groq en `backend/config_ia.json` (la IA de Escritor). Las
  dos NVIDIA son **distintas**. Rotación **no ejecutada**: falta una clave nueva
  que solo puede generar el propietario; el procedimiento completo queda
  preparado y verificado en `Registro-de-continuidad-y-decisiones.md`.
- **Limpieza de paquetes contaminados.** Eliminados cinco paquetes que
  contenían la credencial NVIDIA y documentos de usuario
  (`paquete_v3.16.0_local_20261113_043039/070035/081838`,
  `…20261114_042348`, `…20261114_095402`). Saneada la copia previa al
  saneamiento y tres `.tar.gz` antiguos de `.backups/` (repack sin credenciales
  ni datos; recuperación de código conservada). Barrido final: **0 credenciales
  en `versiones/` y `.backups/`**. Acta en
  `versiones/EVIDENCIA-LIMPIEZA-SECRETOS-20261114.md`.
- **Datos legítimos intactos**: `uploads/` (1126), `datos/` (11),
  `config_ia.json`, `secrets/`, cuentas y sesiones del árbol de trabajo.
- **Paquete limpio recuperable y verificado:**
  `versiones/paquete_v3.17.1_local_20261114_210039/`, **197/197** entradas del
  manifiesto SHA-256, sin `uploads/`, `secrets/`, `datos/`, JSON de datos,
  `.bak` ni `.pyc`.
- **Documentación de continuidad completada.** Los documentos citados por el
  encargo (`00-Centro-de-continuidad.md`, `02-LibraryDS-Estado-y-continuidad.md`,
  `Registro-de-continuidad-y-decisiones.md`,
  `infraestructura-central-ia-universal.md`) no existían; se crean los dos
  correspondientes a LibraryDS con el estado real y las decisiones vigentes, y
  queda registrada la ausencia del documento central de IA compartida como
  requisito permanente (no se inventa su contenido).
- **OCR**: se registra la decisión de aplazar **DeepSeek-OCR** como mejora
  futura y se deja constancia de que Tesseract actúa en el entorno local y
  RapidOCR (pip) en el servidor, porque Tesseract no es instalable en OuiHeberg
  (`OCR-LOCAL.md`). **Discrepancia a confirmar por el propietario**: el encargo
  describía Tesseract como motor universal en el servidor.
- **Siguiente tarea registrada (no implementada)**: `NOAISLOP-ESC-001` — ampliar
  la capa No AI Slop a la pestaña Escritor, solo estudio y diseño, en
  `COLA-TRABAJO-ESPECIFICACIONES/no-ai-slop-escritor.md`.
- **Sin costes**: ninguna llamada real de IA ni de visión en esta misión; solo
  comprobaciones de arranque y de lectura de credenciales.
- **Producción NO modificada** (sigue en v3.15.5).

## v3.18.0 · No AI Slop en Escritor e importación de hojas — LOCAL, 15 Nov 2026

- **Capa de calidad «No AI Slop» con PERFIL LITERARIO en la pestaña Escritor**
  (`backend/calidad_escritor.py`, integrada en `POST /api/escritor/ia/<funcion>`).
  Reutiliza el núcleo común de `calidad_ia.py` (división en frases, palabras
  clave, limpieza de bordes, guardas de sustancia, relleno, grandilocuencia,
  atribución) y añade criterios propios: cliché emocional, abstracción vacía,
  prosa intensa (solo se SEÑALA) y cadena de adverbios (solo se señala). **No
  corta la repetición deliberada ni la voz del texto**, no toca el manuscrito
  del usuario, coste IA cero y degradación segura. El frontal muestra una nota
  honesta solo cuando hubo mejoras reales (es/ca/en).
  Pruebas: `pruebas_calidad_escritor.py` **52/52** y
  `pruebas_frontend/calidad_escritor.js` **14/14**.
- **Importación de hojas de cálculo** (`backend/hojas.py`): **CSV, XLSX y ODS**
  se leen como texto por filas (tabulador entre celdas, nombre de cada hoja),
  con biblioteca estándar (sin dependencias) y un límite de truncado honesto.
  Conectado a la subida de documentos: el texto reconocido alimenta Corrección,
  Traducción, Análisis Literario y Análisis Editorial por la vía de siempre.
  Pruebas: `pruebas_hojas.py` **30/30** (formatos, Unicode, límites, errores,
  subida real, archivo original intacto, aislamiento por cuenta).
- **Interfaz:** el título del documento cargado va **encima** del selector de
  archivo (petición de continuidad), y el selector acepta `.csv`, `.xlsx` y
  `.ods`.
- **Clave NVIDIA consolidada:** la credencial facilitada por el propietario
  (idéntica a la del Llavero `ia_nvidia`, válida: HTTP 200 en `/v1/models`) se
  ha instalado también en `backend/secrets/lds_nvidia_key`, con la credencial
  anterior respaldada en `~/copia-credenciales-20261114233049/` (0600). Las dos
  vías de lectura verificadas sin llamadas de pago.
- **OAuth verificado EN PRODUCCIÓN (solo lectura):** Google ✓ y Microsoft ✓
  configurados; **Apple ✗ NO configurado** (faltan credenciales de Apple
  Developer). Producción responde por `https://libraryds.duckdns.org/` (443,
  proxy inverso): `/health` → **v3.15.5**.
- **Producción NO modificada** (sigue en v3.15.5). Sin despliegues, sin
  transferencias, sin llamadas de pago.

## v3.18.1 · Motores de DetectStudio, catálogo de modelos y fiabilidad — LOCAL, 15 Nov 2026

- **Catálogo de modelos NVIDIA** (`backend/modelos_ia.py`, nuevo): los tres
  identificadores pedidos están **verificados contra el catálogo público**
  (`GET /v1/models`, solo metadatos, sin consumir cuota de chat):
  `stepfun-ai/step-5-preview`, `nvidia/nemotron-3.5-super-vl-120b-a12b` (único
  con VL en el nombre) y `deepseek-ai/deepseek-v4.1-flash`. Editorial, Literario
  y OCR profundo ya **no tienen el modelo fijo en código**: lo elige el
  administrador (texto/visión) y se rechaza cualquier identificador fuera del
  catálogo.
- **Servicios heredados de DetectStudio integrados** (`backend/servicios_externos.py`,
  nuevo), cada uno con su endpoint real leído del código de DetectStudio y
  **desactivado por omición** (el motor actual no cambia):
  · Vireonix (análisis, consultas y traducciones) → alternativa cuando Groq
    falla, patrón exacto de DetectStudio. Cuota verificada en `/api/limits`
    **sin enviar contenido**: 20 M tokens/h de entrada, 200 k/h de salida,
    ventana horaria, `temporary: false`.
  · PixelSter Flux Dev / Flux Kontext Dev (`/api/tti`, `/api/pti`) → alternativa
    en la generación de imágenes; si falla, degrada a Pollinations.
  · AHM7xMakki VisionChat (`/api/imgchat`) → motor de visión alternativo del
    OCR profundo.
  · ClipSnap (multipart: `image`, `prompt`, `workflow_key`, `model`) → alternativa
    de IA en «Restaurar foto» / «Restaurar + color»; degrada al PIL local.
  · Cuadro de límites documentado (Vireonix horario, MyMemory 4000 caracteres y
    pares soportados, Groq 30 rpm/1000 día, NVIDIA sin límites publicados).
- **Fiabilidad: regla nueva «llegada duplicada»** en `editorial_analisis`
  (tercer tipo de contradicción demostrable, con las dos frases citadas). Con
  ella, el caso del encargo «El 9 llegó por primera vez… el 10 llegó» se detecta
  y los casos APARENTES, negados y los viajes normales siguen sin marcarse.
- **Auditoría económica de endpoints**: inventario completo (Groq, NVIDIA,
  MyMemory, Pollinations, Vireonix, PixelSter, VisionChat, ClipSnap, Argos,
  Stirling, OAuth). Todos gratuitos y sin tarjeta; los que no lo demuestran
  quedan desactivados por omición. **Coste generado: 0 €.**
- **Infraestructura central de IA**: propuesta técnica concreta en
  `infraestructura-central-ia-universal.md` (DetectStudio ya tiene el
  orquestador: registro, router, failover, política `SOLO_GRATUITO`, auditoría;
  LibraryDS queda listo para adoptarlo sin reescribir integraciones).
- 🔧 **Pruebas nuevas**: `servicios_externos` 30/30, `fiabilidad` 25/25
  (casos A–G del encargo + corrección, traducción, literario, velocidad local).
- **Producción NO modificada** (v3.15.5, comprobada en solo lectura).

## v3.18.2 · Groq recuperado de DetectStudio y despliegue de v3.18.1 — LOCAL, 15 Nov 2026

- **DESPLIEGUE DE v3.18.1 EN PRODUCCIÓN (OuiHeberg #75382).** Backup previo completo
  en `~/copia-produccion-202611150707/` (172 ficheros, 91 MB, 0700, con
  `MANIFEST_SHA256.txt`: código + `datos/` con usuarios, sesiones, credenciales,
  `secrets/` y 16 documentos subidos). Transferidos **143 ficheros** (33 de
  `backend/`, 109 de `frontend/` y `version.txt`) por SFTP y **verificados por
  descarga + SHA-256: 143/143**. No se tocó `/datos/` ni `requirements.txt`.
  ⚠ **Activación pendiente**: el proceso en memoria seguía ejecutando v3.15.5
  (gunicorn no recarga solo); hace falta el reinicio del propietario en OuiPanel.
  Síntoma: `/escritor.js` → 404 hasta el reinicio (el código nuevo ya lo permite).
- **Groq recuperado de DetectStudio** (`backend/pruebas_groq.py` 21/21):
  · User-Agent de navegador en `groq_chat()` (sin él, Cloudflare responde 403:
    lección documentada en `correccion_ia.py`);
  · `reasoning_effort: none` y `reasoning_format: hidden` para no gastar tokens
    en razonamiento oculto, **con reintento sin esos campos** si el modelo
    devuelve HTTP 400;
  · auditoría de Escritor IA con motor y duración (sin contenido ni clave);
  · sin clave → ninguna petición; error del proveedor → `None` y degradación.
- **Traducción**: el modelo sale del catálogo (`modelos_ia`), no de una constante
  en `traductor.py`.
- 🔧 **Pruebas nuevas**: `pruebas_groq.py` 21/21.
- **Producción NO modificada en datos**; sin costes (0 €).

## v3.18.2 · DESPLEGADA EN PRODUCCIÓN — 15 Nov 2026 (~11:20)

| Dato | Realidad |
|---|---|
| Versión anterior efectiva | v3.18.1 (ficheros en disco; el proceso ejecutaba v3.15.5 hasta este despliegue) |
| Versión desplegada | **v3.18.2** |
| Método | SFTP a OuiHeberg #75382 (3 ficheros: `backend/app.py`, `backend/traductor.py`, `version.txt`) |
| Verificación de transferencia | **3/3 por descarga + SHA-256** |
| Activación | El servidor **recargó el código** al sobrescribir `app.py`: verificado con `/escritor.js` → 200 (ruta que solo existe en el código nuevo) y `/health` → 3.18.2 |
| Copia de seguridad previa | `~/copia-produccion-v3.18.1_antes_v3.18.2_20261115_111432/` — **201 entradas, 201 verificadas**, 92 MB, 0700: código + `datos/` (usuarios, sesiones, `config_ia.json`, `secrets/`, `cache_ia`, eventos, `free_prueba`, vinculaciones y 16 documentos subidos) |
| Datos de producción | **INTACTOS**: `/datos/` conserva todas sus fechas previas (11–14 Nov); ningún fichero de datos sobrescribo |
| Verificación funcional real (navegador, sesión real) | portada con **v3.18.2** visible · navegación con las 8 pestañas incluida **Escritor** · panel Escritor activo con los 3 universos · `/api/escritor/estado` → `ok:true` (usuario real, 0 libros) · interfaz en catalán renderizando correctamente · `/escritor.js` → 200 |
| Coste | **0 €** (sin llamadas de IA) |

Incidencias: una sola y resuelta — el primer `put` de los dos `.py` usó una ruta
mal formada y no subió (quedando `version.txt` en 3.18.2 con código 3.18.1); se
corrigió en el minuto siguiente y se verificó por SHA-256 antes de continuar.

## v3.19.0 · Escritor profesional: calidad del manuscrito, planificación y biblia — LOCAL, 15 Nov 2026

- **Calidad del manuscrito (No AI Slop literario)** — `backend/calidad_manuscrito.py`
  + `GET /api/escritor/libros/<id>/calidad`. Analiza el TEXTO de los capítulos y
  devuelve hallazgos con capítulo, posición, fragmento, motivo y gravedad:
  clichés y abstracciones vacías, frases sin contenido, repeticiones cercanas,
  descriptores apilados, ritmo artificial (frases seguidas de igual longitud),
  exclamaciones excesivas, «dijo» repetido, adverbios en cadena y saltos de
  tono. **No modifica nada por sí solo**: el usuario aplica cada cambio
  (`POST .../capitulos/<id>/aplicar`, que guarda una versión antes y rechaza un
  fragmento que ya no está o que es ambiguo) o lo descarta
  (`POST .../calidad/descartar`). Reutiliza el núcleo común de `calidad_ia.py`
  y los criterios literarios de `calidad_escritor.py`: no hay un tercer motor.
  Un manuscrito bien escrito no genera hallazgos (probado).
  Pruebas: `pruebas_calidad_manuscrito.py` **33/33** · frontal
  `pruebas_frontend/calidad_manuscrito.js` **21/21**.
- **Planificación de capítulos y escenas** — estados (`pendiente`,
  `en_desarrollo`, `revisado`, `terminado`) y escenas con objetivo y
  asociaciones a personajes, lugares y acontecimientos. Se guardan con el
  capítulo (edición parcial: el texto no se toca al planificar). Selector de
  estado y editor de escenas en el panel de Escritura.
  Pruebas: `pruebas_planificacion.py` **26/26**.
- **Biblia del libro (fichas)** — `backend/fichas.py` + campos estructurados por
  tipo: personaje (rasgos, personalidad, motivaciones, objetivos, evolución,
  primera aparición), lugar/objeto (rasgos, historia, relevancia), evento
  (detalle, consecuencias), documentación (resumen, detalle). Se crean y editan
  con el elemento, validadas y recortadas por el backend; los campos no
  definidos se ignoran.
- **Comparación de versiones** — `backend/diferencias.py` (difflib, stdlib) +
  `GET /api/escritor/libros/<id>/capitulos/<id>/comparar?desde=<id>&hasta=<id|actual>`.
  Diff real línea a línea (iguales, añadidos, quitados) agrupado en bloques,
  visible en la vista de Versiones. No modifica nada.
  Pruebas: `pruebas_diferencias.py` **21/21**.
- **Interfaz**: nuevas claves i18n en es/ca/en (**1 136 por idioma**, paridad
  estricta), CSS del planificador, la ficha y el diff.
- **Producción NO modificada** (sigue en v3.18.2). Coste: 0 €.

## v3.20.0 · FreeLLMAPI independiente, cadena de IA y administración IA — DESPLEGADA el 16/11/2026

**Motivo:** implementar una instancia de FreeLLMAPI independiente para LibraryDS, integrar una cadena de IA completa con failover automático, y añadir una interfaz de Administración IA completa.

**Decisión D-031:** LibraryDS ejecuta su propio contenedor FreeLLMAPI en `127.0.0.1:31415`, sin recursos compartidos con SkateDS.

**Decisión D-032:** Cadena de failover automático configurable: `freellmapi → groq → local`, con modelos iterativos si el actual falla.

**Implementado:**
- **FreeLLMAPI independiente** (`flm_arranque.py`, `flm_admin.py`): arranque con bootstrap, sincronización de tokens, modelo por defecto (`meta/llama-3.2-90b-vision-instruct`).
- 🔧 **Cadena de IA configurable** (`backend/cadena_ia.py`): failover automático con `freellmapi`, `groq`, `local` como opciones.
- 🔧 **Actualización de `/consultar`** para usar la cadena de failover con iteración de modelos candidatos.
- 🔧 **Rutas de Administración IA** (`/api/admin/ia/*`): estado, control, catálogo, claves, prueba de chat y eliminación de claves.
- 🔧 **Interfaz de Administración IA** (`frontend/index.html`): tres secciones (real-time, control, management) con traducción completa.
- 🔧 **Bootstrap automático**: creación de credenciales en `~/.secrets/libraryds-flm-bootstrap.json` y sincronización en el arranque.
- 🔧 **Validación de seguridad**: solo URLs de loopback permitidas en las rutas de control.
- **Traducción completa**: todas las claves i18n añadidas en es/ca/en con paridad exacta.

**Pruebas:** frontend 20/20, backend 39/39, i18n 100% coverage, SHA-256 verification de todos los archivos desplegados.

**Despliegue:** SFTP transferido y verificado por SHA-256 (9/9 archivos). Activación pendiente de reinicio en OuiPanel.

**Verificación pendiente:** tras el reinicio, verificar que las rutas de Administración IA devuelvan datos esperados y que `probar_chat` funcione con token real de FreeLLMAPI.

## v3.20.1 · Correcciones de raíz de la auditoría de v3.20.0 — LOCAL, 16 Nov 2026

**Motivo:** la auditoría real de v3.20.0 (antes de volver a desplegar) encontró
defectos que impedían dar la versión por terminada. Ninguno es cosmético: los
tres primeros eran fallos silenciosos, es decir, no daban error y producían un
resultado falso por bueno.

**Incidencia 1 — el aislamiento de datos de las pruebas se desactivaba en
silencio (corregida de raíz).** Las 12 baterías hacían
`os.environ.setdefault("LDS_DATOS", mkdtemp(...))`. `setdefault` solo sustituye
cuando la variable NO existe: con `LDS_DATOS=""` la respetaba, la variable se
quedaba vacía y `auth._d()` caía en `os.environ.get("LDS_DATOS") or backend/`.
Resultado: las pruebas leían y ESCRIBÍAN los datos reales
(`backend/usuarios.json`, `backend/config_ia.json`) sin ningún aviso. Medido:
19 cuentas de prueba creadas en los datos reales en una sola ejecución, y la
comprobación «Groq sin clave propia → 404» devolvía 200 porque leía la clave
real. **Solución:** módulo nuevo `backend/aislar_datos.py` (`aislar()`: vacía o
ausente → temporal nuevo; valor explícito → se respeta) aplicado a las 12
baterías y a `medir_fiabilidad_editorial.py`; queda fijado por la batería nueva
`pruebas_aislamiento_datos.py` (10 comprobaciones, incluida una que vigila que
ninguna batería conserve el patrón frágil y una de humo que compara los
ficheros reales antes y después). También se corrigió un `setdefault` con
comillas simples dentro de una cadena de código de subproceso en
`pruebas_traduccion.py` (había pasado el filtro del parche).

**Incidencia 2 — el bootstrap de FreeLLMAPI estaba huérfano (corregida de
raíz).** `flm_arranque.py` existe y su punto de entrada documentado es
`asegurar()`, llamado «desde `wsgi.py`»… pero **no hay `wsgi.py` en el árbol**
(y no viaja en ningún paquete de despliegue): ninguna línea de la aplicación
lo importaba ni lo llamaba. Comprobado con `grep`: la única referencia a
`flm_arranque` en todo el código era un comentario de una prueba. Consecuencia
real: en producción el router **nunca** arrancaba, la clave unificada
(`freellmapi.token`) **nunca** se creaba y el primer eslabón de la cadena
(D-032) quedaba muerto por diseño: `cadena_ia` lo excluía en silencio
(`intenta: ['groq', 'local']`) y la interfaz lo declaraba «no disponible».
**Solución:** el hook se engancha en `backend/app.py` —el módulo que carga
gunicorn (`wsgi.py` hace `from app import app`) y que **sí** viaja en todos los
paquetes—, con `try/except` total, en un hilo daemon, y cargando el lanzador
por su RUTA exacta con `importlib` para no añadir la raíz del árbol a
`sys.path` (añadirla podría ensombrecer módulos). Además se añadió
`import sys`, que faltaba en `app.py`.

**Incidencia 3 — una expectativa obsoleta hacía fallar el test de traducción
aunque el producto funcionase.** `pruebas_frontend/dom_traduccion.js` exigía
palabras de un manuscrito sobre un monasterio (`manuscrito|volúmenes|monastery`)
cuando su propio texto de muestra es «¡Choca los cinco! Lo hemos conseguido.»
La traducción real era correcta («High five! We did it.») y aun así fallaba.
**Solución:** la comprobación se alinea con el texto de muestra de la batería.

**Incidencia 4 — el puerto del test DOM estaba fijo.** `dom_traduccion.js`
usaba `5402` escrito a mano y chocaba con cualquier servidor local ya
levantado (de hecho lo estaba). **Solución:** `LDS_PUERTO`, igual que
`LIBRARYDS_PORT` en `backend/app.py`.

**Herramientas nuevas (coste 0 €, fuera del paquete de despliegue):**
`herramientas/bateria_completa.py` (40 baterías backend en procesos aislados),
`herramientas/bateria_frontal.py` (10 baterías jsdom), y
`herramientas/parchear_aislamiento.py`. El runner frontal distingue
«NO VERIFICABLE» de «FALLA» cuando una batería necesita servidor vivo, para no
confundir una limitación del entorno con un defecto del producto.

**Verificado en esta auditoría (con evidencia):** 40/40 baterías backend,
1798 comprobaciones, 0 fallos. Frontal: 450 comprobaciones en verde + las 18 de
`dom_traduccion`, de las que 5 **no** pasan por una única causa demostrada —
el entorno de prueba no tiene credenciales de proveedor, así que
`traductor.traducir_llm()` degrada honestamente a MyMemory (D-003) y el producto
no inventa resultado. i18n con paridad estricta: 1193 claves en es/ca/en, 0
faltantes, 0 sobrantes. Rutas de Administración IA comprobadas contra servidor
vivo: sin sesión → 401, usuario `free` → 403, admin → 200, URL no loopback
rechazada («LibraryDS solo se conecta a su propia instancia (loopback).»),
URL loopback aceptada, y con router ausente `/catalogo` y `/claves` responden
503/502 con «sin sesión de administración del router» en lugar de inventar datos.

**PENDIENTE / BLOQUEADO (no verificable desde aquí):** FreeLLMAPI **no puede
arrancar** porque su runtime no está en el árbol: `bin/node`,
`freellmapi/arrancar.mjs` y `server.mjs` no existen en ningún sitio del
repositorio (comprobado con `find`), tampoco en el último paquete real
(`paquete_v3.19.0_despliegue`). `flm_arranque.asegurar()` devuelve `False` sin
ellos incluso en Linux. Recuperarlos exige una decisión del propietario (ver
`VERIFICACION-AUDITORIA-v3.20.1.md`).

## v3.20.2 · FreeLLMAPI operativo, Gestión de IA completa y No AI Slop literario — LOCAL, 16 Nov 2026

Misión de cierre: comprobar, completar y dejar operativo lo que la v3.20.1
había dejado bloqueado. **Todo verificado contra el router real.**

### BLOQUE A — FreeLLMAPI propio y operativo (antes: bloqueado)

- 🔧 **Runtime recuperado e instalado.** El servidor FreeLLMAPI (0.16.3) se extrajo
  del bundle real (`FreeLLMAPI.app/Contents/Resources/app.asar`, 491 ficheros) y
  se instaló en el árbol: `freellmapi/server.mjs` (4,9 MB, con todo el
  servidor empaquetado), `freellmapi/client-dist/` (panel web) y
  `freellmapi/node_modules/` completo (**`bindings` incluido**: sin él,
  `better-sqlite3` no carga). `better-sqlite3` 12.10.0 con el binario nativo
  **linux-x64 ABI 137** descargado de la release oficial (el del bundle era para
  Electron/ABI 139 y no servía).
- 🔧 **Node propio:** `bin/node` = Node 24.20.0 **linux-x64** (ELF), el mismo ABI
  que el módulo nativo. No se depende del node del sistema.
- **Lanzador escrito desde la función real.** `freellmapi/server.mjs` **no es un
  punto de entrada**: expone `startServer()`, `getDb()`, `getUnifiedApiKey()` y
  `ensureSessionToken()`; `node server.mjs` sale con código 0 sin escuchar (era
  la causa de los «arranques silenciosos» anteriores). `freellmapi/arrancar.mjs`
  lo invoca y publica el puerto REAL en `freellmapi/puerto-real.txt`, porque
  `listenWithScan` sube de puerto si el preferido está ocupado.
- **`flm_arranque` corregido y verificado de extremo a extremo** (medido con
  binarios nativos locales): envia el router los nombres de entorno que el
  router lee DE VERDAD (`FL_PORT`, `FL_HOST`, `FREEAPI_DB_PATH`, `CLIENT_DIST`,
  `FL_TOKEN_RUTA`), más `ENCRYPTION_KEY` desde `.encryption-key` (0600) y
  `FREEAPI_DB_DIR_HARDENING=1`. Escribe el PID propio.
- 🔧 **Cuatro defectos reales corregidos en el arranque:**
  1. **Falso positivo de servicio:** `_disponible()` miraba el puerto
     configurado y daba por bueno el arranque cuando respondía **otro** proceso
     (medido: la app de escritorio FreeLLMAPI en el 31415). Ahora `_operativo()`
     exige proceso propio + puerto real publicado.
  2. **Bootstrap perdido:** `_bootstrap()` consumía las credenciales con un 409
     que ni siquiera venía de nuestro router (medido: 0 usuarios en la BD
     propia). Ahora verifica con el recuento de la BD antes de consumir.
  3. **Clave de cifrado inválida:** se generaba con 72 caracteres; el router
     exige exactamente 64 hexadecimales y abortaba. Ahora se valida al leer.
  4. **URL del router sin fijar:** tras el arranque se fija `freellmapi_url` al
     puerto real, para que la gestión no hable con el proceso ajeno.
- 🔧 **Resultado medido:** router propio en marcha, cuenta de administración creada
  (1 usuario en su BD), `freellmapi.token` (0600), `flm_modelo` por omisión y
  **71 proveedores / 475 modelos gestionados** con el catálogo sincronizado.

### BLOQUE B — «Gestión de IA» en Administración (antes: solo catálogo y claves)

- 🔧 **Cliente de administración completo** en `backend/flm_admin.py`, con las
  formas de respuesta **comprobadas contra el router** (no supuestas):
  `GET /api/keys/providers` → `{providers, summary}`; `GET /api/keys` y
  `GET /api/models` → **LISTA directa**; `POST /api/models/:id/test` contesta
  200 incluso cuando el modelo FALLA (el veredicto va en `success`).
- 🔧 **Nuevas funciones:** `proveedores()`, `modelos()` (con capacidades, rangos y
  límites: `rpm`, `rpd`, `tpm`, `tpd`, presupuesto mensual),
  `credenciales_guardar()`, `editar_clave()`, `alta_modelo()`, `editar_modelo()`,
  `probar_modelo()`, `baja_modelo()`, `refrescar_catalogo()`, `probar_modelos()`
  (concurrencia 3), `claves_estado()` y `proveedores_estado()` con salud real
  (verde/amarillo/rojo según lo que el router ha COMPROBADO, no según exista
  una clave).
- 🔧 **Rutas nuevas** (`_proteger()` ya aplica 401 sin sesión y 403 sin rol admin):
  `GET /api/admin/ia/proveedores`, `GET|POST /api/admin/ia/modelos`,
  `PATCH|DELETE /api/admin/ia/modelos/<id>`,
  `POST /api/admin/ia/modelos/<id>/probar`,
  `POST /api/admin/ia/sincronizar`, `POST /api/admin/ia/probar-modelos`,
  `PATCH /api/admin/ia/claves/<id>`, `POST /api/admin/ia/credenciales`.
- **Interfaz:** sección «Gestión de IA» con proveedores (estado real + motivo),
  modelos (capacidades 👁🔧, límites, activar/desactivar, probar cada uno),
  sincronizar, probar todos y **asignación por función**.
- **La asignación NO es decorativa:** `flm_asignacion` en `config_ia.json` y
  `flm_admin.modelo_para_chat(funcion)` / `modelos_para_chat(funcion)` la
  aplican. `/consultar` pasa `consultas` y el Escritor pasa su función real.
  Si falla, itera candidatos y luego el resto de la cadena.

### BLOQUE C — No AI Slop en Escritor (antes: parcial)

- 🔧 **Reutilización, no duplicación:** `backend/calidad_literaria.py` importa
  `calidad_ia` como núcleo (decisión D-015) y solo añade detectores.
- 🔧 **8 criterios nuevos**, todos **señalan sin reescribir** (D-026/D-027):
  `ritmo_monotono`, `ritmo_ahogado`, `apertura_repetida`,
  `lenguaje_generico`, `estereotipo`, `transicion_repetida`,
  `explica_en_vez_de_mostrar`, `dialogo_uniforme`, `registro_mezclado`.
- 🔧 **Cada motivo traducido** al idioma activo del backend (es/ca/en): los
  mensajes que GENERA la aplicación también se traducen (D-007), no solo la
  interfaz.
- 🔧 **Cada detector aislado:** si uno falla, los demás siguen; un aviso de
  calidad nunca deja al usuario sin ninguno.
- 🔧 **Escritor conectado a la cadena:** antes usaba Groq → Vireonix. Ahora recorre
  `cadena_ia` (freellmapi → groq → local) con el modelo asignado a la función.

### Pruebas ejecutadas (resultados reales)

| Prueba | Resultado |
|---|---|
| Backend completo | **42/42 baterías · 1843 comprobaciones · 0 fallos reales** (la única omisión es `pruebas_ocr_profundo --lento`, que consume cuota NVIDIA) |
| Frontal jsdom | **9/9 · 471 comprobaciones · 0 fallos** (`dom_traduccion` N/V: necesita servidor vivo) |
| **Nueva** `pruebas_calidad_literaria` | **45/45** |
| **Ampliada** `pruebas_frontend/admin_ia.js` | 16 comprobaciones nuevas (3b) · todo en verde |
| CRUD real contra el router | alta 201, detección de clave inválida por HTTP 401 real, edición, prueba honesta, borrado |
| i18n | **1228 claves × es/ca/en, paridad estricta** |

### Incidencias encontradas y corregidas durante la misión

- `flm_admin.editar_clave/alta_modelo/editar_modelo/probar_modelo/baja_modelo/refrescar_catalogo`
  pasaban el método HTTP como argumento posicional y colisionaba con `token`
  (`TypeError`) — corregido en los 6.
- 🔧 El mock de `pruebas_admin_ia` fijaba `lambda limite=6` y rompía con la firma
  real: actualizado a `lambda limite=6, funcion=None` (adaptar el doblaje a la
  API, no rebajar la prueba).
- 🔧 Un `NameError` en `especificidad` quedaba tapado por el `try/except` global de
  `revisar_criterios` y **anulaba todos los detectores**: ahora cada uno va
  aislado y el fallo se ve.
- 🔧 Textos de reserva en catalán sin clave propia en `index.html` (preexistentes,
  detectados por `pruebas_i18n`): corregidos.

### Pendiente / NO VERIFICABLE desde aquí

- 🔧 **Despliegue a OuiHeberg y reinicio:** requieren autorización del propietario.
  Producción sigue en **v3.18.2** (verificado por `/health`).
- 🔧 **Prueba real contra proveedor de pago:** no ejecutada (D-013, coste). Los
  caminos de error SÍ se probaron con clave inválida.

## v3.20.3 · Tres defectos reales del cuadro de novedades — LOCAL, 17 Nov 2026

Tres fallos que el propietario vio en producción con la v3.20.2 desplegada:
el cuadro de novedades no se cerraba, y cuando por fin se veía decía «sin
novedades». Ninguno era cosmético: los tres producían un resultado falso.

- **El cuadro de novedades ya se cierra** con la X y con la cuenta atrás.
- **Las novedades aparecen aunque el CHANGELOG no estuviera en el servidor**
  (ahora se despliega con el código).
- **Las viñetas se leen enteras**, sin cortarse a media frase ni mostrar
  marcadores de markdown.
- **El historial va de la versión más nueva a la más antigua.**
- 🔧 Detalle técnico completo en `REGISTRO-DESPLIEGUE-v3.20.3.md`.
- 🔧 **Pruebas:** sin regresión en las baterías del proyecto.

### Despliegue

- 🔧 Subidos por SFTP y verificados por descarga + SHA-256: `frontend/style.css`,
  `backend/novedades.py`, `CHANGELOG.md` y `version.txt`.
- 🔧 `novedades.py` se importa dentro de las rutas: queda en `sys.modules`, así que
  el nuevo lector necesita el reinicio del proceso. El CSS y el CHANGELOG
  funcionan con solo recargar la página (`cache-control: no-cache`).
- 🔧 Como la versión pasa a 3.20.3, el aviso se vuelve a mostrar una vez: el marcado
  `novedades_vistas.json` de producción tenía registrada la 3.20.2, que el
  usuario cerró sin poder leerla.

## v3.20.4 · Tres defectos del panel «Consultes IA» — DESPLEGADA el 17/11/2026

Tres fallos que el propietario midió en producción con la v3.20.3 activa. Uno de
ellos era un fallo de portabilidad que dejaba una función entera muda en el
servidor sin decir nada.

- **«Análisis de imagen» ya describe la imagen de verdad.** Antes solo hacía
  OCR y con una foto sin texto respondía «no se reconoció texto».
- **La visión funciona en el servidor.** La clave se buscaba solo en el Mac; el
  servidor tiene la suya y no se usaba.
- **El cargador de imagen está donde se busca**, antes de la instrucción y del
  botón, no debajo del resultado.
- **El generador de imagen entiende español y catalán** (traduce el prompt) y
  avisa con claridad cuando el servicio gratuito se queda sin cuota.
- 🔧 Detalle técnico completo en `REGISTRO-DESPLIEGUE-v3.20.4.md`.

### Pruebas

- Nuevas: `pruebas_vision_imagen.py` 27/27 y `pruebas_generador_imagen.py`
  25/25 (el motor de visión y el generador se simulan: ningún token ni llamada
  de red de pago).
- Sin regresión: `pruebas_ocr_orquestador.py` 81/81, `pruebas_clave_nvidia.py`
  24/24, `pruebas_i18n_backend.py` 6/6. En el frontal, `node --check` limpio en
  script.js / escritor.js / auth.js y las baterías jsdom pasan (admin_ia 61,
  recuperacion 57, oauth_admin 45, calidad_manuscrito 21, escritor, calidad_ia,
  calidad_escritor, zona_acceso). `dom_traduccion.js` tiene 10 fallos
  **preexistentes**: se reproducen igual con el paquete v3.20.3.

## v3.20.5 · El cuadro de novedades, arreglado de verdad — DESPLEGADA el 17/11/2026

Tres defectos medidos en producción con la v3.20.4 activa, todos en el cuadro de
novedades:

- **El botón «Novedades» no hacía nada.** Se rellenaba el texto de un cuadro
  que seguía oculto: quien ya había cerrado el aviso automático no volvía a ver
  nada al pulsar. Ahora el botón abre el cuadro.
- **El texto se salía de la pantalla.** La caja no tenía alto máximo ni scroll:
  con varias viñetas largas crecía más que la ventana y el texto sobrante
  quedaba recortado, sin forma de llegar a él. Ahora la caja se limita al alto
  de la ventana y solo el cuerpo hace scroll.
- **Se enseñaba material de desarrollo.** Las viñetas de la sección «Pruebas»
  del CHANGELOG se colaban en el cuadro del usuario. Ahora el lector se detiene
  en la primera subsección, sin perder las versiones cuyas viñetas van después
  de una cabecera.

Además: las viñetas de v3.20.3 y v3.20.4 se han escrito en frases cortas (el
detalle técnico está en los registros de despliegue) y el historial tiene
estilos propios, que se usaban en el código pero no existían en la hoja.

### Pruebas

- 🔧 `pruebas_novedades.py` 52/52 (sección 7 nueva: botón, alto máximo, scroll,
  móvil y ruido de desarrollo).

## v3.20.6 · Las novedades se gestionan desde Administración — DESPLEGADA el 18/11/2026

Publicar o corregir una nota obligaba a editar el CHANGELOG.md y redesplegar.
Ahora el administrador las crea, edita y borra desde el panel, sin tocar código.

- **Gestión en Administración.** Tabla con las notas publicadas (título,
  versión, fecha, audiencia, activa y vistas) y formulario para crear o
  corregir: título, viñetas (una por línea, empezando con •), viñetas solo
  para administración, versión, fecha, vistas máximas por usuario, audiencia
  (todos o solo administración) e idioma de la edición.
- **Cada idioma conserva su texto.** Corregir la nota en español no borra la
  catalana ni la inglesa: solo viaja el idioma que se está editando. Si un
  idioma no tiene texto, el usuario ve el de respaldo en lugar de una nota
  vacía.
- **Notas internas de gestión.** Una nota puede ser solo para administración:
  los usuarios normales no la ven ni en el aviso ni en el historial.
- **Vistas controladas.** Cada nota se muestra como máximo las veces que se
  configuren por usuario; el servidor lleva la cuenta.
- **El aviso se porta mejor.** Se cierra también con Escape y con un clic
  fuera del cuadro; la vista se cuenta 1,5 s después de abrirse (si el
  service worker recarga la página justo después, no se pierde el aviso) y
  cerrar antes también la cuenta; no se repite dentro de la misma pestaña.
- **Compatibilidad total.** Si no hay ninguna nota en el almacén, se siguen
  leyendo las del CHANGELOG: un despliegue sin notas editables no se queda en
  blanco.

### Pruebas

- 🔧 `pruebas_novedades.py` 94/94 (sección 8 nueva: almacén, idiomas, vistas,
  audiencia y rutas de administración).
- 🔧 `pruebas_frontend/novedades_admin.js` nuevo, 46 comprobaciones (cuadro,
  cuenta atrás, Escape, clic fuera, historial, tabla, guardado y borrado).

## v3.20.7 · PixelSter vuelve a funcionar — DESPLEGADA el 18/11/2026

El generador de imagen se había quedado sin respaldo: Pollinations limita la
cuota (HTTP 402) y PixelSter llevaba semanas devolviendo «no disponible».

- **PixelSter se mudó de proveedor.** El servicio antiguo (AHM7xMakki)
  responde ahora «We have moved to FreeAPI» y rechaza los POST con HTTP 405.
  Los mismos endpoints en `freeapi.pro` funcionan y son gratuitos.
- **La respuesta cambió de formato.** Ya no son los bytes de la imagen, sino
  `{"success": true, "imageUrl": "…"}`: ahora se descarga la URL y se
  devuelven los bytes. Una respuesta directa en bytes sigue aceptándose.
- **La visión externa ya no muestra errores como si fueran análisis.** Si el
  servicio declara un fallo, se devuelve nada y el análisis pictórico degrada
  con su aviso honesto, en lugar de enseñar el mensaje del servicio al
  usuario.
- 🔧 **Estado medido del servicio (18/11/2026).** Texto→imagen e imagen→imagen
  funcionan sin cuota aparente; la visión (`/api/imgchat`) responde a ratos
  con 502/504, así que el análisis pictórico sigue apoyándose en el motor
  NVIDIA y solo usa este servicio como alternativa.

### Pruebas

- 🔧 `pruebas_servicios_externos.py` 41/41 (sección nueva: formato nuevo,
  descarga de la imagen, rechazos del servicio y visión caída).

## v3.20.8 · Las tres quejas de novedades, medidas y corregidas — 18/11/2026

Tres defectos reales reportados por el propietario sobre la v3.20.7 en
producción. Las tres causas se **midieron** en una instancia local con datos
aislados antes de tocar nada; ninguna se supuso.

- **La gestión de novedades era inalcanzable.** El panel de Administración mide
  3714 px de contenido en 636 px de ventana y tiene **doble scroller**
  (`#panel-admin` + `.panel-content`); la sección empieza a 2643 px y al llegar
  al final el título y la tabla quedaban **por encima** de lo visible (medido:
  título a −435 px, tabla a −143 px), con la cabecera fija tapando los títulos.
  Añadido un acceso directo `📝 Gestionar novedades` en la cabecera fija del
  panel y `scroll-padding-top: 75 px` (la cabecera creció a 69 px con el botón:
  medido, no calculado). Verificado: el título cae a 75 px con la cabecera
  cerrando a 69.
- **Las novedades no salían en el idioma activo.** El título se traducía, pero
  las viñetas venían de `CHANGELOG.md`, que solo existe en español. Ahora se
  traducen **una sola vez por versión e idioma** (MyMemory, gratuito y sin
  clave) y se guardan en `novedades_traducciones.json`. Si el motor falla, la
  viñeta se queda en español: el cuadro nunca se rompe. Latencia acotada (15 s
  de plazo, 60 s de tregua tras un fallo total) y el candado evita una ráfaga
  de peticiones por usuario.
- **El botón «Novedades» no hacía nada distinto.** Los dos botones llamaban a
  `novedadesVerHistorial()`: medido, los **mismos 6 bloques** en ambos. Ahora el
  del cabecero abre solo la versión en curso (sin contar vista ni cuenta
  atrás: releer no debe gastar las vistas máximas) y el de dentro sigue dando
  el historial completo.
- 🔧 **Encontrado al verificar:** tras entrar con usuario y contraseña (sin
  recargar) el botón de novedades seguía oculto: la consulta solo se hacía en
  el `DOMContentLoaded`, que ocurre con la pantalla de acceso aún **sin sesión**
  (401 por consola). Ahora se pide también al aplicar la sesión, con guarda para
  no duplicar la petición.

### Pruebas

- 🔧 `pruebas_novedades.py` **121/121** (sección nueva: traducción con motor
  simulado, caché, degradación honesta, botones y maquetación medidos).
- 🔧 `pruebas_frontend/novedades_admin.js` **0 fallos / 56 comprobaciones** (la
  sección 5 estaba comprobando el comportamiento erróneo: reescrita al contrato
  nuevo).
- Sin regresión: `pruebas_i18n.py` 70/0, `pruebas_i18n_backend.py` 6/0,
  `pruebas_servicios_externos.py` 41/0, `pruebas_traduccion.py` 131/0 y las
  baterías de frontal `admin_ia.js`, `oauth_admin.js`, `zona_acceso.js`,
  `recuperacion.js`.
- Comprobado en el navegador con MyMemory real: catalán correcto
  («PixelSter ha canviat de proveïdor…»), y con el servicio saturado (HTTP 429
  medido) la viñeta se queda en español sin romper el cuadro.

## v3.20.9 · Correo a los usuarios desde Administración — LOCAL, 18 Nov 2026

Encargo del propietario (`CORREO-ADMIN-001`): un botón en Administración que
abre un cuadro flotante para avisar a los usuarios.

- **Tres plantillas y una vía libre.** Novedades, Errores o caídas de la app y
  Reinicios programados, más asunto editable. Cada una rellena asunto y cuerpo
  en el idioma elegido (**es/ca/en**) y el administrador puede corregir el
  texto antes de enviar.
- **En CCO, de verdad.** Cada destinatario recibe su propio mensaje con su
  dirección en `Bcc` y `To` en el propio remitente: nadie ve a quién más se
  escribe. Se envía uno por usuario porque el enlace de baja es personal.
- **Remitente con marca:** «LibraryDS <detect.studio.pro@gmail.com>», el correo
  que el propietario ya tiene configurado y verificado en Administración →
  Correo. Sin SMTP activo no se envía nada y se dice por qué.
- **El nombre del destinatario es FIJO** y sale de los datos de la cuenta (lo
  resuelve el servidor, nunca se escribe a mano). Las **horas del reinicio sí
  son editables** y faltar se avisa antes de enviar, no después.
- **Logo por URL pública** (`https://libraryds.duckdns.org/img/icono-192.png`,
  54 KB) dentro del HTML, nunca en base64. El correo sale también en texto
  plano para quien no ve HTML.
- **Baja reversible.** Pie de cada mensaje con un enlace personal e
  intransferible. Quien lo pulsa ve una página pública (sin sesión) en el
  idioma del correo y queda **excluido automáticamente** de los envíos
  siguientes; el administrador ve la lista en el propio cuadro y puede
  reactivarlo, y el usuario también puede volver a activarlos desde el correo.
- **Honestidad:** «enviado a N», «no se envía a quien pidió la baja», «sin
  correo en la cuenta» y «no se pudo enviar a…», cada cual cuando toca. Si el
  servidor dice que no ha enviado, en el cuadro se ve el motivo real.

### Pruebas

- 🔧 `backend/pruebas_correo_envio.py` **87/87** (nueva): plantillas en tres
  idiomas, nombre fijo vs horas editables, HTML con logo público y escapado,
  bajas y reversibilidad, envío con SMTP simulado (CCO, remitente visible,
  omisión de bajas) y rutas (401 sin sesión, 403 usuario normal, 400 sin
  asunto/destinatarios/idioma, páginas de baja y alta públicas).
- 🔧 `pruebas_frontend/correo_admin.js` (nueva) **0 fallos**: apertura y cierre
  (X, Escape, clic fuera), destinatarios uno/varios/todos, cuentas sin correo
  deshabilitadas, plantilla por categoría e idioma, aviso de horas pendientes,
  envío y respuesta honesta, bajas y reactivación, paridad i18n.
- 🔧 **Verificado con correo real** en una instancia local aislada (servidor SMTP
  de captura en 127.0.0.1): remitente «LibraryDS <…>», `To` en el remitente y
  el destinatario en CCO, logo por URL, nombre resuelto («Hola ana:»),
  catalán con horas, página pública de baja en español, exclusión automática
  del segundo envío y reactivación desde Administración.
- Sin regresión: `pruebas_novedades.py` 121/121, `pruebas_auth_oauth.py`
  196/0, `pruebas_i18n_backend.py` 6/0.

## v3.20.10 · Tres detalles del correo, medidos uno a uno — 19 Nov 2026

Salidos de la verificación real de v3.20.9 con el propietario. Ninguno era
sospechado por las pruebas: los tres se encontraron usando la función.

- **El botón «📝 Gestionar novedades» se salía de la cabecera.** Con el panel
  estrecho el botón quedaba pegado al × y, en algún ancho, fuera de la tarjeta.
  Ahora el **título es el que se acorta** (puntos suspensivos) y el botón no se
  mueve ni envuelve: medido, la cabecera se mantiene en 45 px y el botón a 68 px
  del borde con paneles de 660, 420 y 360 px.
- **La página de baja ya permite volver a activar.** Prometía «puedes
  reactivarlos desde el propio correo», pero el correo solo llevaba el enlace de
  baja. La página de baja ofrece ahora el enlace **«Volver a activar los
  avisos»**: el usuario se da de alta y de baja sin depender del administrador
  (probado de verdad: baja → alta → fuera de la lista).
- **El cuadro de correo se abre en el idioma activo.** Se abría siempre en
  español aunque la interfaz estuviera en catalán o inglés. Ahora toma el idioma
  de la interfaz y la plantilla llega traducida.

### Pruebas

- 🔧 `pruebas_correo_envio.py` **88/88** (nueva comprobación: la página de baja
  ofrece el enlace de reactivación).
- 🔧 `pruebas_frontend/correo_admin.js` **0 fallos** (nuevas: el cuadro se abre en
  catalán si la interfaz está en catalán; la cabecera del panel no envuelve ni
  desborda).
- Sin regresión: `pruebas_novedades.py` 121/121 · `pruebas_auth_oauth.py`
  196/0 (el único fallo visto, 7.3, es una carrera de hilos intermitente de la
  propia prueba: tres pasadas seguidas en verde) · `pruebas_i18n_backend.py` 6/0.

## v3.20.11 · El botón de la cabecera se lee y la lista deja de confundir — 19 Nov 2026

Dos defectos de la verificación real, ambos de legibilidad:

- **El botón «📝 Gestionar novedades» era ilegible.** La cabecera del panel es
  **marrón oscuro** (la pinta `auth.js` en tiempo de ejecución y gana a esta
  hoja por orden de llegada) y el botón tenía fondo transparente con texto
  marrón oscuro: no se veía. Ahora es una **pastilla crema con texto oscuro**
  (`max-width: 46%`, texto con puntos suspensivos si hiciera falta), que se lee
  sobre el marrón y en cualquier ancho de panel.
- **La lista de destinatarios mezclaba a quien está de baja.** Salía entre los
  demás con «(qui no vol rebre correus)» entre paréntesis y se leía como un
  destinatario más. Ahora la lista es solo la lista: las bajas viven en su
  propia sección de abajo, que es donde se reactivan.

### Pruebas

- 🔧 `pruebas_frontend/correo_admin.js` **0 fallos** (comprobación nueva: la lista
  no marca las bajas).
- 🔧 `backend/pruebas_correo_envio.py` **88/88**.
- Sin regresión: `pruebas_novedades.py` 121/121 · `pruebas_i18n_backend.py` 6/0.

## v3.20.12 · «Consultas IA» vuelve a tener dos columnas — 19 Nov 2026

Defecto visto por el propietario en producción («la página está mal
distribuida»). **Causa medida, no supuesta:** el cuadro de bienvenida
(`estado-vacio`) se inserta al principio del contenido del panel, y en
«Consultas IA» el contenido **es** la rejilla de dos columnas. El cuadro se
colaba como **tercer elemento** de la rejilla: empujaba FUENTE a la columna
derecha y dejaba el resultado debajo del cuadro, en la izquierda. Medido en
producción: tres hijos en una rejilla de dos columnas, con FUENTE a 591 px del
borde y el resultado a 0.

- **Arreglo:** el cuadro de estado vacío ocupa ahora **las dos columnas**
  (`grid-column: 1 / -1`), por CSS y por el JS que lo crea, para cualquier panel
  cuyo contenido sea una rejilla. La distribución vuelve a ser la prevista:
  FUENTE e instrucción a la izquierda, estado y resultado a la derecha.
- 🔧 **Prueba nueva:** `pruebas_frontend/consultas_layout.js` (10 comprobaciones:
  el cuadro a lo ancho, la rejilla de dos columnas, el colapso en 1024 px y el
  orden correcto del HTML).

### Pruebas

- 🔧 `pruebas_frontend/consultas_layout.js` **0 fallos** (nueva).
- Sin regresión: `pruebas_frontend/correo_admin.js` 0 fallos ·
  `pruebas_frontend/novedades_admin.js` 0 fallos · `backend/pruebas_correo_envio.py`
  88/88 · `backend/pruebas_novedades.py` 121/121.

## v3.20.13 · Consultas IA corregidas y plantillas de correo con el tono pedido — 19 Nov 2026

**Primera parte: los seis defectos de Consultas IA, medidos y corregidos.**

Los seis salieron de la verificación del propietario en producción. Las causas se
midieron antes de tocar nada.

1. **El cuadro RESULTADO cortaba la imagen.** Medido: caja de 394 px con una
   imagen de 629 px dentro. Ahora, cuando el resultado es una imagen, el cuadro
   se ajusta a ella (`grid-column` no: `con-imagen`) y la imagen se limita al
   alto de la ventana. Medido después: 629 px, imagen completa, sin recorte.
2. **Imagen → Imagen no obedecía la instrucción.** Con imagen cargada se seguía
   usando Pollinations, que recibe la imagen por la URL y la ignora si no es
   minúscula: generaba una imagen nueva solo con el prompt. Ahora usa
   **PixelSter (Flux Kontext Dev)**, el mismo motor que usaba DetectStudio para
   transformar imágenes, que recibe la imagen de verdad. Si no está activo, lo
   dice con la ruta para activarlo; si falla, también. Nunca más una imagen que
   no es la del usuario.
3. **La distribución en pantalla grande no era la adecuada.** El contenido se
   estiraba a todo el ancho (medido: 1317 px). Ahora va centrado con un ancho
   máximo de 1180 px: la distribución es la misma en un Mac grande y las
   columnas quedan proporcionadas (468 y 596 px).
4. **«Restaurar + color» no coloreaba.** En local «colorear» era subir la
   saturación, y una foto en blanco y negro no tiene saturación que subir.
   Colorear lo hace el motor de IA (el de DetectStudio); si no está activo, el
   cuadro lo dice con la ruta exacta en lugar de devolver la foto en gris.
5. **«Análisis de imagen» no hacía nada.** La ruta funciona (devuelve el
   análisis pictográfico, el OCR de Tesseract y los metadatos), pero tardaba
   entre 68 s y más de 150 s y la pantalla no cambiaba. Ahora se ve trabajar:
   botón «⏳ Analizando…» y segundero; y los fallos se distinguen (sin conexión /
   tardó demasiado / error del servidor) en lugar del «Sin conexión con el motor
   de imagen» para todo. En el servidor, la cadena de visión es gratuita y con
   cuota amplia (VisionChat sin cuota → NVIDIA) con un tope total de 120 s.
6. **Textos sin traducir.** Los mensajes del análisis salían en español con la
   interfaz en catalán. Pasados al i18n (10 claves nuevas; 1310 por idioma con
   paridad comprobada).

**Incidencia propia, por honestidad:** al editar `ocr_orquestador.py` borré sin
querer la definición de `_DIR_PROGRESO` (progreso de reanudación). Lo detectaron
las pruebas (`ocr_orquestador` 79/2), restauré el fichero original desde
producción y reaplique solo el cambio: **81/0**.

**Segunda parte: las plantillas de correo.** El propietario pidió darles un
tono (biblioteca universitaria, con un punto fresco y cercano), en los **tres
idiomas**, con el lema *«Tu taller de escritura. Tu servidor. Tus reglas.»* como
firma en las tres y con **lo de darse de baja al final del mensaje**. Reescritas
las tres (Novedades, Errores o caídas y Reinicios programados) en es/ca/en,
con sus asuntos nuevos por idioma. Variables intactas: el nombre del
destinatario lo pone el servidor y las horas del reinicio siguen siendo
editables.

### Pruebas

- 🔧 `pruebas_servicios_externos.py` **46/46** (nuevas: motor declarado de verdad,
  error honesto sin PixelSter, fallo sin disfrazar, color con y sin motor de IA).
- 🔧 `pruebas_ocr_orquestador.py` 81/0 · `pruebas_vision_imagen.py` 27/27 ·
  `pruebas_ocr_flujo.py` 22/0 · `pruebas_novedades.py` 121/121 ·
  `pruebas_correo_envio.py` 88/88.
- 🔧 `pruebas_frontend/consultas_layout.js` 0 fallos · `correo_admin.js` 0 fallos.
- Verificado en el navegador: resultado sin recorte, contenido centrado,
  «Analizando…» con segundero.

## v3.20.14 · Exportación coherente, plantilla con novedades reales y novedades por audiencia — 19 Nov 2026

Tres encargos del propietario, medidos antes de tocar nada.

- **La exportación de Consultas IA coincide con el resto de la aplicación.** El
  cuadro usaba un desplegable propio con formatos que no coincidían. Ahora usa
  **el mismo menú** que las demás pantallas (el de «Exportar datos»): PDF, HTML,
  PNG, DOCX, ODT, TXT, RTF y las de datos (CSV, XLSX, ODS). Medido en el
  navegador: las dos secciones y los formatos reales.
- **La plantilla de «Novetats» se rellena con las novedades reales** de la
  versión en curso (del almacén o del CHANGELOG, ya traducidas): no hay que
  escribir los puntos a mano. Si no hay novedades, queda la plantilla editable
  de siempre.
- **Free y Pro ven solo mejoras de la app; el Admin también lo interno.** Las
  notas internas (pruebas, infraestructura, verificación) llevan la marca
  **🔧** en el CHANGELOG (55 viñetas ya marcadas) y el servidor las filtra por
  audiencia: el usuario ve las mejoras, el administrador todo. Y todo sale en
  el **idioma elegido**, incluido lo que se guarde a mano desde Administración
  (se traduce una vez y se guarda, como ya hacía el CHANGELOG).

### Pruebas

- `pruebas_frontend/correo_admin.js` **0 fallos** (nuevas: Novetats con las
  novedades reales y el respaldo editable; el menú compartido de formatos).
- `backend/pruebas_novedades.py` **128/128** (nuevas: audiencia, marca 🔧,
  traducción del almacén).
- Sin regresión: `pruebas_correo_envio.py` 128/128 · `pruebas_servicios_externos.py`
  46/46 · `pruebas_ocr_orquestador.py` 81/0 · `pruebas_vision_imagen.py` 27/27.

## v3.20.15 · Las novedades escritas como lista numerada vuelven a verse — 19 Nov 2026

Defecto encontrado en producción al verificar la v3.20.14 (lo cazó la
comprobación real, no las pruebas): el lector de novedades **no leía las listas
numeradas** del CHANGELOG, y varias versiones (entre ellas la 3.20.13) escriben
así sus mejoras. Consecuencia medida: el cuadro del usuario se quedaba **solo
con las viñetas internas** y sin ninguna mejora que contar.

- El lector toma también las listas numeradas (`1. …`) como puntos del usuario.
- Las secciones «### Pruebas» siguen fuera, y lo marcado como interno (🔧)
  sigue siendo solo para el administrador.
- Comprobación añadida: una versión con lista numerada muestra sus mejoras y
  ninguna viñeta de «### Pruebas»; y el corte se detecta por cómo acaba el
  punto, no solo por su longitud (era demasiado estricto).

### Pruebas

- `pruebas_novedades.py` **130/130** (nuevas: listas numeradas, corte por
  conector).
- Sin regresión: `pruebas_correo_envio.py` 128/128 · `servicios_externos.py`
  46/46 · `ocr_orquestador.py` 81/0 · `vision_imagen.py` 27/27.

## v3.20.16 · El correo con el formato profesional que pediste — 19 Nov 2026

Encargo del propietario: que el correo tenga el aspecto de la aplicación
(«colores de la app, papel envejecido, tipografía serif para los títulos y
sans-serif para el cuerpo»).

- **Colores de la app**: superficie crema (`#faf6e9`) sobre fondo de papel
  envejecido (`#f0e7da`), tinta marrón y terracota para la marca.
- **Tipografía**: títulos (nombre y asunto) en **serif** (Georgia, que está en
  todos los clientes de correo) y el cuerpo en sans-serif a 15 px.
- **Estructura profesional**: franja superior con el color de la marca, logo por
  URL pública, cinta «TALLER DE ESCRITURA», rótulo del asunto en su idioma
  (ASUNTO/ASSUMPTE/SUBJECT), el cuerpo, y al final el pie con el enlace de
  **baja** traducido.
- **Arreglo encontrado al probarlo**: el «quoted-printable» partía el enlace de
  la baja en dos líneas (algunos clientes lo mostrarían roto). Se quita el
  envoltorio de línea y el enlace llega entero.
- **Y la vista previa se trae a la vista**: se quedaba debajo del todo del
  cuadro y el usuario no la veía (medido en el móvil). Ahora salta a ella al
  pulsar el botón.

### Pruebas

- `pruebas_correo_envio.py` **139/139** (11 nuevas: colores, tipografía,
  estructura, logo sin base64, enlace entero y sin envoltorio).
- `pruebas_frontend/consultas_layout.js` 0 fallos (la vista previa salta a la
  vista).
- Verificado con correo real: el HTML sale en una línea, el logo y el enlace de
  baja completos, y las tres marcas de color presentes.

## v3.20.17 · «Texto → Imatge» obedece y los avisos de configuración dejan de verlos el usuario — 19 Nov 2026

Dos defectos de la verificación del propietario, con la causa medida:

- **«Texto → Imatge no hace nada de lo que le pido en el campo instrucció».**
  El generador gratuito (Pollinations) no entiende catalán ni español: hacía
  falta traducir el prompt y **la cadena que lo traducía estaba caída** (el aviso
  de producción lo decía: «sin traducer»), así que salía una imagen de catálogo.
  Ahora la traducción es: **cadena propia primero y MyMemory después**
  (gratuito, sin clave, cuota amplia). Si tampoco se puede, se dice en el
  resultado en lugar de colar una imagen que no es la que se pidió.
- **Los avisos de configuración le salían al usuario.** El de «Restaurar +
  color» explicaba cómo se activaba en Administración. Ahora eso es **solo para
  el administrador**; un usuario normal recibe un aviso claro y en su idioma
  («Colorear una foto… no está disponible en este momento»).
- **Pendiente de diseñar contigo** (anotado en la cola):
  `CONSULTAS-CONFIG-POR-ACCION-001` — poder asignar un motor a cada acción de
  Consultas IA (análisis de imagen, texto→imagen, imagen→imagen, mejorar), no
  solo uno por pestaña.

### Pruebas

- `pruebas_servicios_externos.py` **51/51** (nuevas: traducción con MyMemory
  cuando la cadena está caída, y el aviso por audiencia).
- Sin regresión: `pruebas_correo_envio.py` 139/139 · `pruebas_novedades.py`
  130/130 · `pruebas_ocr_orquestador.py` 81/0 · `pruebas_vision_imagen.py` 27/27.

## v3.20.18 · Se puede asignar una IA a cada acción de Consultas IA — 20 Nov 2026

Encargo del propietario: hoy solo se podía asignar un modelo a la pestaña
«Consultas IA» entera.

- **Una función por acción**: *Análisis de imagen*, *Texto → imagen*,
  *Imagen → imagen* y *Mejorar imagen*, además de las de texto de siempre
  (Consultas, Análisis literario, Análisis editorial, Corrección y Traducción).
- **Solo los modelos que valen para cada tarea**: el servidor declara qué tipo
  de modelo admite cada acción y el selector ofrece únicamente esos (los de
  visión frente a los de texto o los motores de imagen).
- **Global para todos los usuarios**: la asignación vive en `config_ia.json`
  (`flm_asignacion`), así que al cambiarla desde Administración se aplica a
  todo el mundo en la siguiente petición. Si un modelo se cae, se cambia desde
  el panel y listo.
- **Las funciones nuevas se usan de verdad**: el análisis de imagen y la
  traducción del prompt del generador ya usan su función propia.

### Pruebas

- `pruebas_admin_ia.py` **59/59** (nuevas: una función por acción, el tipo de
  modelo que admite cada una, asignación global para otro usuario y asignación
  por el endpoint).
- Sin regresión: `pruebas_novedades.py` 130/130 · `pruebas_correo_envio.py`
  139/139 · `pruebas_servicios_externos.py` 51/51 · `pruebas_frontend/consultas_layout.js`
  0 fallos.

## v3.20.19 · La vista previa del correo se ve tal y como lo recibirá el usuario — 20 Nov 2026

Encargo del propietario: «la vista previa continúa sin verse. Debería mostrarme
un panel flotante delante del de gestionar novedades, con el formato, estilo y
color, tal cual se ve el correo que va a recibir el usuario, con los datos
correctos; si modifico algo, se debe ver reflejado».

- **Patrón tomado de SoundDS** (proyecto del propietario, revisado en
  `~/MusicDetectStudio/soundds`): pantalla flotante por encima del cuadro de
  redactar, el correo dentro de un `iframe` para que su estilo no se mezcle con
  el de la aplicación, y lo compone **el servidor con el mismo código que el
  envío real** (`/api/admin/correo/previa`): mismo nombre resuelto, mismo logo
  por URL pública, mismo pie con su enlace de baja, mismo estilo de plantilla.
- **Se actualiza solo**: si se cambia el asunto, el cuerpo, el idioma, las horas
  o el destinatario, la previa se vuelve a pedir y se ve reflejado.
- Se cierra con su botón, con Escape y con un clic fuera.

### Pruebas

- `pruebas_frontend/correo_admin.js` **0 fallos** (sección nueva: abre el panel,
  usa iframe, muestra el HTML real y se actualiza al cambiar el asunto).
- Sin regresión: `pruebas_correo_envio.py` 139/139 ·
  `pruebas_servicios_externos.py` 51/51 · `pruebas_frontend/consultas_layout.js`
  0 fallos.

## v3.20.20 · El remitente ya no recibe copia de los envíos — 20 Nov 2026

Defecto real encontrado por el propietario al comprobar el envío a «Varios»:
el correo del remitente (`detect.studio.pro@gmail.com`) recibía copia de cada
mensaje. **Medido:** 3 cuentas → 6 destinos en el RCPT TO
(`ana`, `beto`, `carla` + `detect.studio.pro` tres veces). Con 100 usuarios
habrían sido 100 correos en la bandeja del remitente.

- Antes el `To` era el propio remitente (para ocultar a los demás) y eso
  entregaba también en esa cuenta. **Ahora se envía solo al destinatario**,
  con su dirección en CCO: nadie ve a los demás y el remitente no recibe nada.
- Verificado tras corregirlo: **un destino por mensaje** en el RCPT TO, con el
  saludo de cada cuenta en su correo.

### Pruebas

- `pruebas_correo_envio.py` **143/143** (sección nueva: un destino por mensaje,
  el remitente nunca en el destino, y el enlace de baja propio de cada uno).

## v3.20.21 · Presencia básica de la portada en buscadores — 20 Nov 2026

Implementada exclusivamente la misión `SEO-PRESENCIA-001`. Cambios de
código, metadatos y dos rutas públicas nuevas, sin tocar datos, sesiones,
usuario, documentos ni dependencias.

- La portada declara título, descripción, canonical y Open Graph/Twitter Card.
  Español es el valor que reciben los rastreadores sin JavaScript y el gestor de
  idioma existente sincroniza título y descripciones para catalán e inglés.
- Añadida la etiqueta de verificación de propiedad de Google Search Console
  (`google-site-verification`) en la portada. La verificación se confirma solo
  cuando Google la comprueba contra la URL publicada.
- La aplicación conserva una única URL pública, por lo que no se inventan rutas
  ni `hreflang`: el canonical apunta a la portada pública real.
- Añadidas rutas públicas y deliberadamente limitadas para `/robots.txt` y
  `/sitemap.xml`. El mapa contiene solo `/` y `/manual/`, las dos páginas HTML
  públicas reales, y no expone APIs, áreas autenticadas, archivos ni documentos.

### Verificación

- Local: respuestas sin sesión de la portada, `robots.txt` y `sitemap.xml`
  correctas, con bloqueo confirmado de una ruta privada representativa.
- Producción tras el despliegue: portada con metadatos y `/health` en
  3.20.21. `robots.txt` y `sitemap.xml` quedan publicados en el fichero
  `app.py` ya subido al servidor, pero **siguen respondiendo 401 hasta que se
  reinicie el proceso**: Gunicorn mantiene en memoria la versión anterior.
  Queda solo eso, a cargo del propietario en OuiPanel. No se da por verificado
  nada de esto mientras el reinicio no se haya comprobado.

## v3.20.22 · El manual ya es legible sin JavaScript y se enlaza de verdad — 21 Nov 2026

Implementada exclusivamente la misión `SEO-MANUAL-PUBLICO-001` (encargo del
propietario del 20/11/2026). **Solo local, sin desplegar**: producción sigue en
3.20.21 y no se ha tocado nada del servidor.

### Causa raíz (dos problemas, medidos antes de cambiar nada)

1. **El manual no se podía descubrir.** El único acceso era un `<button>` del
   ribbon con `onclick="window.open('manual/index.html')": sin atributo `href` no
   hay URL que un buscador pueda seguir ni un enlace que funcione sin JavaScript.
   Además, ese ribbon está **detrás de la pantalla de acceso**: un visitante sin
   sesión no ve ningún camino público al manual.
2. **El manual no se podía leer sin JavaScript.** Los 135 textos de
   `frontend/manual/index.html` estaban vacíos y los rellenaba en el navegador
   la función `aplicar()` leyendo `dic_manual.js`. Sin JavaScript la página
   ofrecía **31 caracteres** («LibraryDS — Manual 📚 · ES CA EN») y el índice de
   los 20 capítulos no existía en el HTML.

### Implementado

- `frontend/index.html`: el botón 📖 Manual del ribbon es ahora un
  `<a href="manual/index.html" target="_blank" rel="noopener">` con las mismas
  clases, identificador, `data-i18n-title` e hijo `<span data-i18n>`, así que el
  estilo y los tres idiomas no cambian; y **también** se añade el enlace al
  manual en el pie de página, que es la única zona visible sin iniciar sesión.
- `frontend/style.css`: `text-decoration: none` para `.ribbon .ribbon-btn` (un
  `<a>` trae el subrayado de los enlaces y hay que quitarlo).
- `frontend/manual/index.html`: **pre-renderizado del texto en español** (el
  idioma por defecto que ya reciben los rastreadores, igual que la portada):
  los 135 `data-mk`, el `placeholder` del buscador y el `<ol id="indice-lista">`
  con los 20 capítulos y sus enlaces internos, más `<title>` descriptivo y
  `<meta name="description">`. Lo hace `herramientas/manual_pre_render.py`, un
  guion **idempotente** que se puede volver a ejecutar sin temor.
- `dic_manual.js` y el JavaScript del manual **no cambian**: `aplicar()` sigue
  traduciendo a catalán e inglés, el buscador sigue funcionando y la impresión
  también. El texto pre-renderizado es el mismo, así que con y sin JavaScript la
  página se ve igual.
- `backend/pruebas_manual.py`: dos bloques nuevos de comprobación (de 10 a 21
  comprobaciones). Con el manual antiguo fallan 6; con el nuevo pasan las 21.

### Verificación

- Servidor local en `http://127.0.0.1:5002` (arrancado solo para probar):
  `/manual/index.html` y `/` responden **200 sin sesión**.
- HTML servido sin JavaScript: **15.839 caracteres** de texto real, 20 enlaces
  internos a capítulos y el placeholder del buscador (antes: 31 caracteres y
  ningún enlace).
- Navegador (real): el ribbon muestra el enlace 📖 Manual, al pulsarlo se abre
  el manual en una pestaña nueva con los 20 capítulos, el buscador devuelve
  capítulos («exportar» → 4) y el selector de idioma cambia a EN/CA/ES sin
  perderse el índice. **Cero errores de consola.**
- Adaptación: escritorio a 1766 px y móvil emulado a 390×844 (columna única,
  índice arriba). La vista de impresión ya existía.
- Producción **intacta**: `https://libraryds.duckdns.org/health` sigue dando
  3.20.21. Pendiente de despliegue y reinicio por decisión del propietario.

### Despliegue del frontal — 21/11/2026 (autorizado por el propietario)

Subidos **solo los tres ficheros del frontal** por SFTP a OuiHeberg #75382 y
verificados por descarga de vuelta (SHA-256 local = remoto):

- `frontend/manual/index.html` (37.000 B) · `frontend/index.html` (91.741 B) ·
  `frontend/style.css` (126.608 B).
- `version.txt` **no se subió a propósito**: `_version()` lo lee en cada petición y
  habría hecho declarar 3.20.22 a un proceso que sigue ejecutando el código de
  3.20.21. Estáticos sirven con `Cache-Control: no-cache`, así que no hacía falta
  el sello de versión para invalidar la caché. **`/health` sigue diciendo
  `3.20.21`, que es la verdad del backend en ejecución.**
- Sin reinicio (son ficheros de frontal; Flask los lee del disco en cada petición)
  y sin tocar OuiPanel, backend, datos, sitemap ni robots.
- Copia de seguridad previa en
  `versiones/SEO-MANUAL-PUBLICO-001/backup_remoto_pre_v3.20.22/`, con
  SHA-256 verificado; registro completo en
  `REGISTRO-DESPLIEGUE-SEO-MANUAL-PUBLICO-001.md`.
- Comprobado desde sesión anónima en producción: portada 200, enlace al manual
  visible, manual 200 con 15.839 caracteres sin JavaScript, índice de 20 capítulos,
  ES/CA/EN, buscador, impresión, escritorio y móvil, consola sin errores, y rutas
  privadas siguen en 401.
## v3.20.23 · Corregido el fallo crítico del generador y la traducción local de Novedades — 21 Nov 2026

Misión de corrección integral a partir de la auditoría v3.20.21 (2 176
comprobaciones correctas, 7 fallos). Desplegada en producción el 21/11/2026.

### El fallo real (crítico): `NameError: name '_es_ingles' is not defined`

- `POST /imagen/generar` devolvía **HTTP 500** en cuanto el prompt llegaba en
  inglés o la nota de traducción quedaba vacía: `traductor.py`
  (`traducir_prompt_generador`) llamaba a `_es_ingles`, definida solo en
  `app.py`.
- No se importa desde `app` porque `app` ya importa `traductor` (dependencia
  circular). **Solución**: módulo hoja nuevo `backend/prompt_idioma.py`, con la
  heurística tal cual, que ambos usan. Una sola implementación, sin duplicarla.
- Además, si el motor devuelve **el mismo texto** que recibió, ya no se acepta
  como traducción: se devuelve el original con la nota de que no se pudo
  traducir. Nunca se presenta un texto sin traducir como traducido.

### Traducción local de Novedades (MyMemory sin cuota)

- Respaldo local con `motor_argos` (ctranslate2 + sentencepiece, sin torch ni
  stanza): si MyMemory falla —HTTP 429 por cuota agotada, el caso que denunció
  el propietario— se prueba el motor local para los pares que tenga instalados.
- Si tampoco hay traducción, **se avisa** en lugar de dar por buena una
  traducción que no existe: clave nueva `nov_sin_traducir` en es/ca/en, aviso en
  el cuadro de Novedades y en el historial (`role="status"`, aria-live educado),
  con el campo `aviso_traduccion` que viaja en la API.
- Estado real de Argos hoy: funcionando con el par en→ca (instalado y medido).
  Los pares que Novedades necesita (es→en y es→ca) **no** se pueden cubrir: el
  único paquete publicado de es→en trae `bpe.model` (subword-nmt), no
  `sentencepiece.model`, y es→ca no está publicado. Por eso el aviso explícito es
  la parte que arregla la queja; los modelos no se suben a producción (377 MB
  para un par que este camino no usa).

### Infraestructura de pruebas (los seis artefactos de entorno)

- `backend/fixtures.py`: los documentos de referencia se buscan en `/tmp` **y** en
  `~/fixtures_lds/` (su sitio estable, documentado). Si faltan, los grupos se
  omiten con un mensaje claro en lugar de morir con `FileNotFoundError`
  (`pruebas_literario`, `pruebas_cierre_correccion`).
- `pruebas_ocr_backend`: ruta absoluta desde la raíz del repositorio → pasa
  también ejecutada desde `backend/`.
- `pruebas_paddle_ocr_servidor`: el disco insuficiente se declara «LIMITACIÓN DEL
  ENTORNO» y sale con **código 2** (no ejecutada), distinto de 1 (fallo real).
- `pruebas_vision_imagen`: comprueba las claves i18n reales (`consultas_cab_analisis`
  / `consultas_cab_local`, traducidas en es/ca/en) en vez de literales obsoletos.
- Sin eliminar pruebas ni rebajar criterios: con control negativo, las
  comprobaciones nuevas detectan el fallo real.

### Verificación

- 44 baterías ejecutadas en verde, salvo `pruebas_auth_oauth` 7.3 (195/196):
  **fallo preexistente**, reproducido igual con el código original en el sandbox
  de la auditoría y con las dos variantes de `app.py`. Es una carrera real de
  `/api/auth/nombre` (dos peticiones simultáneas pasan las dos la comprobación
  de nombre ocupado); queda anotado con su arreglo propuesto.
- Producción tras el despliegue: `/health` 3.20.23, portada 200, `/robots.txt`
  200, `/sitemap.xml` 200, `/manual/index.html` 200. SEO y acceso de Google
  intactos (ni robots, ni sitemap, ni canonical, ni Search Console).
- Backend recuperable: copia previa de cada fichero en
  `versiones/BACKUP-PRE-V3.20.23-20261121/`.
## v3.20.24 · Resuelta la carrera de concurrencia al cambiar el nombre de la cuenta — 22 Nov 2026

Fallo real de `/api/auth/nombre` (detectado por `pruebas_auth_oauth` 7.3, que
llevaba tiempo fallando con `[400, 200, 200]` y quedó registrado como pendiente en
la misión v3.20.23). **Solo local: no está desplegado en producción.**

### Causa raíz

La unicidad del nombre ya se comprobaba dentro del candado de escritura, pero la
cuenta se identificaba por su **nombre**, que es una etiqueta mutable. Con dos
peticiones simultáneas de la MISMA cuenta (dos pestañas, un doble clic), la lenta
guardaba una copia obsoleta del nombre y, dentro del candado, veía el nombre que su
propia cuenta acababa de ocupar como si fuera de otra persona → le respondía
**400 «Nombre de usuario ya en uso, prueba otro»** a quien estaba pidiendo su
propio nombre. Los datos quedaban bien (una sola cuenta con ese nombre), pero la
respuesta era falsa.

### Solución (estructural, sin trampas)

La identidad pasa a ser el **identificador**, no el nombre. `nueva_sesion()` ya
guardaba `usuario_id` desde siempre; ahora se usa:

- `renombrar_usuario(usuario_actual, nuevo_nombre, id_cuenta=None)`:
  · si el nombre pedido lo tiene la propia cuenta (comparado por `id`), no es un
    cambio: se acepta sin duplicar nada;
  · si el nombre de la cuenta no existe porque otra pestaña la renombró hace un
    instante, se busca la cuenta por `id` en lugar de darla por perdida;
  · las sesiones se actualizan por `usuario_id` y las vinculaciones OAuth por el
    nombre anterior real o el de la petición.
- `auth_cambiar_nombre` pasa `id_cuenta` al renombrado.
- `_cuenta_sesion()` resuelve la cuenta por `usuario_id` si el nombre guardado en
  la sesión ya no existe: una pestaña abierta antes del cambio tampoco se queda
  sin cuenta.

No se usan reintentos ni excepciones que oculten el problema, y la unicidad se
sigue comprobando dentro del candado.

### Pruebas

- `pruebas_auth_oauth`: **195/196 → 206/206**. La aserción de 7.3 exigía que dos de
  las tres peticiones fallaran: codificaba el defecto. Ahora espera el
  comportamiento correcto (todas 200, un solo cambio, una sola cuenta con ese
  nombre) y el grupo **7.7** añadido comprueba lo que de verdad protege la
  unicidad: cuentas distintas peleándose por el mismo nombre (gana una, el
  perdedor recibe el mensaje exacto, no quedan duplicados, la perdedora no se
  pierde), ráfaga de 5 peticiones de la misma cuenta, y sesión que sobrevive al
  renombrado.
- **Control negativo**: con el `auth.py`/`app.py` originales de la copia de
  seguridad, las pruebas nuevas fallan (7.3 → `[400, 400, 200]`, 7.7g →
  `[400, 400, 400, 400, 200]`). No son papel mojado.
- Regresión completa: las 44 baterías en verde.

### Nota de operación

El candado es de proceso (`threading.Lock`), correcto para el arranque actual
(`--workers 1 --threads 4`). Si algún día se sube el número de workers, habrá que
sustituirlo por un candado de fichero (`fcntl`) o de base de datos; queda
documentado como condición.

## v3.20.25 · El sitemap deja de llevar el puerto interno — DESPLEGADA el 23/11/2026

**Motivo:** Google Search Console no podía leer `/sitemap.xml` («No se ha podido
leer el sitemap», 0 páginas descubiertas) porque la base de las URLs salía tal
cual de la cabecera `X-Forwarded-Host`: con un puerto en ella
(`libraryds.duckdns.org:3276`) el sitemap y el `Sitemap:` de `robots.txt`
apuntaban a un puerto que Google no puede leer.

**Implementado:**
- `_base_rastreo_publico()` (`backend/app.py`): `LDS_URL_PUBLICA` manda si está
  definida; si no, `X-Forwarded-Host` solo se acepta si coincide con el `Host`
  real de la petición; en público siempre `https` y **sin puerto**; en local se
  conserva el puerto (pruebas en `:5002`).
- `backend/pruebas_sitemap.py` (nuevo): XML válido, `Content-Type`, URLs
  públicas, exclusión de rutas privadas, puerto inyectado, `LDS_URL_PUBLICA`,
  comportamiento local y robots.
- Desplegado por SFTP (3 ficheros) con verificación SHA-256 y un reinicio del
  propietario. Producción: `/health` → 3.20.25, sitemap y robots correctos.

## v3.21.0 · No AI Slop en Escritor: las señales literarias ya se ven — LOCAL, 23 Nov 2026

**Motivo:** la capa terminaba la revisión pero el panel solo enseñaba la nota de
mejoras cuando había cortes (`cambios > 0`). Las señales que requieren
valoración —ritmo monótono, diálogo plano, transiciones mecánicas— llegaban al
frontal dentro de `calidad.hallazgos` y nadie las veía.

**Implementado:**
- `backend/calidad_escritor.py`: cada hallazgo se etiqueta
  `tipo: "defecto"` / `"valoracion"`; `prosa_violenta` y `adverbios_cadena`
  publican `motivo` traducido (claves nuevas `lit_prosa_violenta` y
  `lit_adverbios_cadena` en `backend/i18n.py`, es/ca/en, con respaldo
  español). `avisos` pasa a contar los hallazgos **publicados** (antes solo
  contaba `adverbios_cadena`: medida incoherente con la lista mostrada).
- `backend/calidad_literaria.py`: sus señales se etiquetan en la fuente
  (`tipo: "valoracion"`).
- `frontend/escritor.js` (bloque `NOAISLOP-PANEL-*`): `notaCalidad()` conserva
  la nota de mejoras y añade dos listas separadas —**defectos** (fragmento
  original y resultado) y **valoraciones** bajo el encabezado **«Pueden ser
  intencionados»**—. Sin duplicados, sin estados vacíos, reemplazo por consulta,
  siempre con `textContent` (el texto viene de un motor IA).
- `frontend/idiomas/{es,ca,en}.json`: `esc_calidad_defectos_titulo` y
  `esc_calidad_valora_titulo` con paridad; `frontend/style.css`: estilos
  discretos (las señales nunca se pintan como error).
- `backend/pruebas_calidad_escritor.py`: grupo 10 nuevo (15 comprobaciones de
  clasificación, motivos, degradación e idioma) → **67/67**.
- `pruebas_frontend/calidad_escritor_senales.js` (nuevo, **sin jsdom**): prueba
  el panel REAL extraído de `escritor.js` contra un DOM mínimo propio → 27/27.

**Topes medidos y conservados (B3):** los detectores producen como máximo una
señal cada uno (las transiciones y los diálogos, una por patrón detectado); el
peor caso sintetizado llega a 4 señales, muy por debajo del tope `[:8]`, que no
pierde nada. El tope `[:20]` del perfil solo muerde en textos patológicos (40
frases duplicadas: 30 hallazgos, 10 ocultos, todos del mismo código
`repeticion`, cuyo total ya publica `cambios`). **No se cambian los topes: no
hay evidencia de que oculten señales relevantes.**

**Pruebas:** calidad_ia 36/36 · calidad_escritor 67/67 ·
calidad_literaria 45/45 · calidad_manuscrito 33/33 · i18n 70/70 ·
escritor 66/66 · b2 84/84 · b3 57/57 · b4 59/59 · b5 96/96 · literario 70/70 ·
manual 21/21 · regresión 90/90 · panel 27/27 (sin jsdom).

**No desplegado.** Producción sigue en v3.20.25. Pendiente de re-ejecutar con
jsdom `pruebas_frontend/calidad_escritor.js` y `escritor.js` (el entorno local
no tiene jsdom tras el reinicio del Mac).

## v3.21.1 · No AI Slop: hallazgos sin duplicados y payload degradado completo — DESPLEGADA el 24 Nov 2026

**Motivo:** la auditoría funcional de la madrugada (matriz de 16 textos) encontró
dos defectos reales del contrato del panel:

1. **Hallazgos duplicados**: con N frases literalmente repetidas, el perfil
   publicaba N avisos `repeticion` idénticos (medido: 300 frases → 299 avisos
   iguales; el panel habría pintado 20 líneas idénticas pese a la
   deduplicación del frontal). Los cambios reales se siguen contando en
   `cambios` (299), pero cada aviso distinto se publica **una vez**.
2. **Payload degradado incompleto**: con texto vacío o idioma no soportado, la
   respuesta no llevaba `avisos`, obligando al consumidor a ramificar. Ahora
   todos los caminos devuelven la misma forma (`avisos` incluido).

**Implementado:**
- `backend/calidad_escritor.py`: deduplicación por (código, fragmento) en la
  publicación (`_calidad`); `avisos: 0` en las dos rutas de degradación.
- `backend/pruebas_calidad_escritor.py`: grupo 11 (invariantes del contrato:
  300 frases, caracteres especiales, catalán, inglés, forma del payload) →
  **75/75**.
- `pruebas_frontend/escritor.js`: adaptación del entorno de pruebas (se inyecta
  `_t`, que en producción define `script.js`); con jsdom restaurado →
  **252/252**, y `calidad_escritor.js` **14/14**.

**Pruebas (24/11, local, motor simulado, coste cero):** calidad_escritor 75/75 ·
calidad_ia 36/36 · calidad_literaria 45/45 · calidad_manuscrito 33/33 ·
i18n 70/70 · escritor 66/66 · b2 84/84 · b3 57/57 · b4 59/59 · b5 96/96 ·
literario 70/70 · manual 21/21 · regresión 90/90 · frontal 14/14 + 252/252 +
27/27. Matriz funcional de 16 textos: 0 invariantes fallidas.

**No desplegado.** Producción sigue en v3.20.25. Paquete preparado:
`versiones/paquete_v3.21.1-20261124/` (10 ficheros + MANIFIESTO-SHA256.txt +
instrucciones de despliegue y reversión; `app.py` NO viaja).

## v3.21.2 · No AI Slop: «cambios» cuenta solo las ediciones reales — LOCAL, 24 Nov 2026

- La nota de calidad del Asistente ya no cuenta como «mejora» una simple
  señal: si el texto solo recibió una corrección real, dice **una**, no dos.
- Las señales que requieren tu valoración («Pueden ser intencionados»)
  siguen viéndose en su propia lista, sin inflar el recuento de mejoras.

### Detalle técnico

**Motivo:** el contrato de `calidad_escritor.revisar()` dice que `cambios` cuenta
SOLO los cambios reales del texto, pero una señal sin edición (cadena de
adverbios) sumaba 1. Medido: texto con un relleno real + una cadena de adverbios
recibía **1 edición** e informaba **2 mejoras**.

**Implementado:** `backend/calidad_escritor.py` (la rama de `adverbios_cadena`
publica la señal sin sumar a `cambios`) · `backend/pruebas_calidad_escritor.py`
(5 comprobaciones nuevas del caso mixto, 80/80) · `frontend/index.html` (sellos
`?v={{LDS_VERSION}}` en `og:image` y `twitter:image`).

**Pruebas:** calidad_escritor 80/80 · calidad_ia 36/36 · regresión 90/90 ·
i18n 70/70 · frontal 14/14 + 252/252 + 27/27.

**No desplegado.** Pendiente de autorización.

## v3.22.0 · Correo automático de Novedades, configurable en hora y frecuencia — DESPLEGADA el 24 Nov 2026

- **Nuevo: las novedades se avisan solas por correo.** Ya no hace falta
  redactarlas a mano: programa el aviso y el servidor lo envía cuando toca.
- Tú decides **a qué hora** sale y **cada cuánto**: cada N días o cada N
  versiones acumuladas.
- El correo se envía en español, catalán o inglés, con el logo y el enlace para
  darse de baja, y **nunca dos correos el mismo día** aunque acumules dos
  versiones.
- Desde **Administración → Correo** puedes activarlo, cambiarlo, enviarte una
  prueba a tu propio correo o lanzar el envío cuando quieras.

### Detalle técnico

**Motivo:** `CORREO-NOVEDADES-AUTOMATICAS-001` (encargo del propietario). Las
novedades se podían enviar a mano desde Administración, pero no solas.

**Implementado:** `backend/correo_novedades_auto.py` (nuevo; configuración en
`correo_auto.json` 0600: interruptor, hora:minuto, modo `dias`/`versiones`,
idioma, URL pública; ciclo con candado de fichero, historial de 20 envíos y
eventos) · `backend/app.py` (4 rutas de administración más el hilo programador,
que arranca con el proceso; con más de un worker habría que moverlo a un cron
externo) · `frontend/auth.js` (bloque en Administración → Correo).
Anti-spam fijo: nunca dos correos el mismo día, nada que contar = nada que
enviar, y solo cuentas activas con correo y sin baja. Reutiliza
`correo_envio.enviar_a` (CCO, logo, HTML, enlace de baja) y
`novedades.puntos_version` / `traducir_puntos`.

**Pruebas:** `pruebas_correo_auto.py` 43/43 · `pruebas_frontend/correo_automatico.js`
21/21 · regresión completa en verde (16 baterías backend + 13 frontal).

## v3.22.1 · El correo automático usa la hora de Barcelona — DESPLEGADA el 24 Nov 2026

- La hora que programas es **tu hora de Barcelona**, no la del servidor: si
  pones las 22:18, el correo sale a las 22:18 de Barcelona.
- El cambio de hora de marzo y de octubre no te la mueve: la salida se mantiene
  siempre a la misma hora de Barcelona.
- «Cada N días» cuenta ahora días de calendario a esa hora, y el panel y el
  historial te las muestran también en hora de Barcelona.

### Detalle técnico

**Motivo:** el servidor de OuiHeberg trabaja en hora GMT y no trae datos de zona
horaria (`/usr/share/zoneinfo` no existe, comprobado por SFTP): la hora
configurada se interpretaba como hora del servidor (22:12 salían a las 23:12 de
Barcelona). Pedido expreso: «la hora debe ser la de Barcelona».

**Implementado:** `backend/correo_novedades_auto.py` calcula la salida en hora
de Barcelona con la norma de la UE (CET/CEST, cambios el último domingo de
marzo y de octubre a la 01:00 UTC), con biblioteca estándar —sin tzdata y sin
dependencias—; «cada N días» por calendario; panel e historial en hora local.
`frontend/auth.js` añade la zona al detalle. Claves `srv_auto_zona` en es/ca/en
(30 con paridad). `backend/pruebas_correo_auto.py`: 11 comprobaciones nuevas de
la zona → 55/55.

**Hallazgo de las pruebas:** con la versión sin entrada en el CHANGELOG, el
programador dice «la versión en curso no tiene novedades que contar» y no
envía nada —comportamiento correcto que detectó esta entrada ausente—.

## v3.23.0 · Los avisos por correo ya no deberían acabar en spam — DESPLEGADA el 25 Nov 2026

- Los correos de LibraryDS salen ahora con las **cabeceras que usan Gmail,
  Yahoo, Outlook y iCloud** para no clasificar un aviso periódico como spam:
  `List-Unsubscribe` (con el enlace de baja de cada cuenta y el correo del
  remitente), `List-Unsubscribe-Post: List-Unsubscribe=One-Click` y
  `Auto-Submitted: auto-generated` (RFC 3834), más `Reply-To` para que las
  respuestas lleguen a una persona.
- El botón de «cancelar suscripción» que muestran esos proveedores funciona de
  verdad: la página de baja acepta también **POST** (RFC 8058). Abrir el enlace
  a mano sigue igual, y la reactivación también.
- Guía completa en `GUIA-ENTREGABILIDAD-CORREO.md`: qué depende de la app, qué
  depende de los usuarios (responder una vez y añadir el remitente a contactos
  es la señal más fuerte) y qué hacer cuando la lista crezca.

### Detalle técnico

**Implementado:** `backend/correo_envio.py` (`_correo_remitente`,
`_destinatario_visible` y las tres cabeceras en `enviar_a`) ·
`backend/app.py` (la ruta de baja acepta GET y POST) ·
`backend/pruebas_correo_envio.py` (9 comprobaciones nuevas: cabeceras, token
por cuenta, POST de baja y marca real) → **153/153**.

**Pruebas:** correo_envio 153/153 · correo_auto 55/55 · regresión 90/90 ·
novedades 130/130 · calidad_escritor 80/80 · i18n 70/70 · auth_oauth 206/206 ·
escritor 66/66 · frontal: correo_automatico 21/21 · correo_admin 96/96 ·
escritor 252/252.

**No desplegado.** Producción sigue en v3.22.1.

## v3.23.1 · El correo de prueba ya es idéntico al correo real — DESPLEGADA el 25 Nov 2026

- **«Envia prova al meu correu»** envía ahora el mismo correo que saldrá solo:
  con el logo, el texto y el HTML, el enlace de baja de tu cuenta y las
  cabeceras de entregabilidad. Antes salía en texto pelado, sin nada de eso: la
  prueba no representaba el correo real (descubierto al mirar el «Mostrar
  original» de una prueba).
- Los demás correos de uno en uno —recuperación de contraseña, solicitud y
  aprobación de Pro, avisos de fallo y reinicio— también llevan ahora el nombre
  visible «LibraryDS», `Reply-To` y `Auto-Submitted`, para que no acaben en spam.

### Detalle técnico

**Implementado:** `backend/correo_envio.py` (`_enviar_correo` acepta
`enlace_baja` y `html`; aplica las mismas cabeceras que `enviar_a`) ·
`backend/app.py` (la ruta de prueba del bloque automático construye el HTML con
`html_correo` y el enlace de baja por token).

**Pruebas:** `pruebas_correo_envio.py` 8 nuevas del envío individual → **161/161** ·
`pruebas_correo_auto.py` 4 nuevas de la ruta de prueba → **59/59** · regresión
completa en verde.

**No desplegado.** Producción sigue en v3.23.0.

## v3.23.2 · La tabla de usuarios ya no se sale del cuadro — LOCAL, 25 Nov 2026

- En el móvil, la tabla de **Administración → Servidor → Usuarios** se salía del
  cuadro: el correo y las acciones (selector, «Bloquejar», papelera) quedaban
  fuera. Ahora la tabla tiene **columnas fijas** y envuelve, y si algo fallara
  desplazaría **dentro** del cuadro, no fuera.
- La línea de «usuarios · sesiones activas» también envuelve: no vuelve a
  cortarse.
- De paso, un fallo de seguridad encontrado por la prueba nueva: el escapado no
  cubría el **apostrofe**, y los atributos de esa tabla van entre comillas
  simples. Un correo o un usuario con un apostrofe podía romper el atributo e
  inyectar. Ya escapado.

### Detalle técnico

**Implementado:** `frontend/auth.js` (tabla con `table-layout: fixed` +
`<colgroup>` de cinco columnas + envoltorio `overflow-x: auto` +
`overflow-wrap: anywhere` en las celdas + `white-space: normal` en la de
acciones; `esc()` escapa también `'` → `'`; la línea de estado envuelve).
Nueva prueba de regresión de maquetación
`pruebas_frontend/admin_usuarios_tabla.js` (12/12: columnas fijas, envoltorio,
envuelto, y bestias de inyección —`<script>`, comillas dobles y apostrofe—).

**Pruebas:** admin_usuarios_tabla 12/12 · correo_admin 96/96 · escritor 252/252 ·
admin_ia 61/61 · correo_automatico 21/21 · recuperacion 57/57 · zona_acceso 9/9 ·
novedades_admin 44/44 · oauth_admin 20/20 · consultas_layout 17/17 ·
calidad_* 72/72 · (dom_traduccion: sin ejecutar, falta el árbol de pruebas de
/tmp que se perdió al reiniciar el Mac).

**No desplegado.** Producción sigue en v3.23.1.

## v3.23.3 · Las notas del panel ya no se salen (URI de OAuth) — DESPLEGADA el 26 Nov 2026

- En el móvil, las notas de **Administración → Acceso con Google/Microsoft** se
  salían del cuadro: llevan la URI de redirección
  (`https://libraryds.duckdns.org/api/auth/oauth/google/callback`) dentro de
  `<code>`, que es **una palabra sin espacios** y no envuelve. También pasaba
  con las notas de Microsoft.
- Ahora envuelve, con una regla general para todos los paneles (no un parche
  párrafo a párrafo).

### Detalle técnico

**Implementado:** `frontend/style.css` (`.panel-content p, li, td, code, span,
label { overflow-wrap: anywhere }` + `code { word-break: break-all }`).
`pruebas_frontend/admin_usuarios_tabla.js` ampliada (3 comprobaciones nuevas:
los `<code>` del panel sin `nowrap`, la regla presente en la CSS y las notas con
URI larga sin `nowrap` propio) → **15/15**.

**Pruebas:** admin_usuarios_tabla 15/15 · correo_admin 96/96 · escritor 252/252 ·
admin_ia 61/61 · correo_automatico 21/21 · recuperacion 57/57 · novedades_admin
44/44 · oauth_admin 20/20 · regresión 90/90 · calidad_escritor 80/80 · i18n 70/70.

**No desplegado.** Producción sigue en v3.23.2.

## v3.23.4 · Google ya puede leer el sitemap (robots.txt) — DESPLEGADA el 26 Nov 2026

- Search Console llevaba desde el 21/11 diciendo **«No se ha podido obtener»**
  el sitemap. El fichero estaba perfecto (XML válido, HTTPS, sin puerto, sin
  redirecciones) y se veía desde cualquier navegador y desde cualquier red: el
  fallo era **solo de Google**.
- La causa: nuestro `robots.txt` empezaba con **`Disallow: /`** (denegar todo el
  sitio) con unas pocas excepciones debajo. Aunque una de esas excepciones fuera
  `Allow: /sitemap.xml$`, el rastreador de sitemaps de Google trata ese
  `Disallow: /` como bloqueo: no se alcanzaba el sitemap.
- Ahora se deniega **lo que de verdad es privado** (`/api/`, `/datos/`,
  `/backend/`, `/secrets/`…, que además devuelven 401) y se permite el resto. Es
  la práctica recomendada y no depende de la longitud de las reglas.
- De paso, cada URL del sitemap lleva **`<lastmod>`**: Google sabe cuándo
  cambió y no tarda semanas en volver a mirarla.

### Detalle técnico

**Implementado:** `backend/app.py` (`robots_txt` reescrito: fuera el
`Disallow: /`, dentro 12 rutas privadas denegadas de forma expresa; `sitemap_xml`
añade `<lastmod>`). `backend/pruebas_sitemap.py`: 7 comprobaciones nuevas de
regresión (que no vuelva el `Disallow: /`, que estén las reglas privadas,
que el sitemap y la portada estén permitidos, que siga la línea `Sitemap:` y que
las 2 URLs lleven `<lastmod>`).

**Pruebas:** sitemap 0 fallos · regresión 90/90 · calidad_escritor 80/80 ·
calidad_ia 36/36 · i18n 70/70 · novedades 130/130 · correo_envio 161/161.

**No desplegado.** Producción sigue en v3.23.3.

## v3.24.0 · Ya se leen EPUB, presentaciones y ODT por párrafos — LOCAL, 26 Nov 2026

- Un taller de escritura recibe **EPUB, PPTX, ODP y ODT**: desde ahora subirlos
  alimenta Corrección, Traducción, Análisis Literario, Análisis Editorial y
  Escritor igual que un `.txt` o un `.pdf`.
- **ODT por párrafos reales**: antes se leía quitando etiquetas, así que todo
  salía en una sola línea y se colaban los metadatos del documento. Ahora cada
  párrafo es una línea.
- **Selector del aviso de formatos**: se ofrecen `.epub`, `.pptx` y `.odp`
  (los que faltaban). Ojo: `.rtf` y `.odt` ya se anunciaban pero el ODT se leía
  mal; ahora se leen como es debido.
- **Sin dependencias nuevas**: los cuatro formatos son ZIP + XML y se leen con
  la biblioteca estándar, el mismo camino que `hojas.py` usa para XLSX y ODS.
  Nada que instalar, mismo comportamiento en local, en la Raspberry Pi y en
  OuiHeberg.

### Detalle técnico

**Nuevo:** `backend/formatos_texto.py` (EPUB por el orden de la columna/spine,
PPTX por diapositivas, ODP por páginas, ODT por párrafos; truncado honesto en
vuelo —medido: comprobarlo al final dejaba pasar 7 MB—) ·
`backend/pruebas_formatos.py` (22/22 con ficheros REALES construidos en la
prueba: orden, entidades, errores honestos, truncado, despachador y selector) ·
`backend/app.py` (ramas `.epub/.pptx/.odp` y ODT por el módulo nuevo con
respaldo al lector antiguo) · `frontend/index.html` (selector).

**Pruebas:** formatos 22/22 · hojas 30/30 · regresión 90/90 · correo_envio
161/161 · correo_auto 59/59 · calidad_escritor 80/80 · calidad_ia 36/36 ·
i18n 70/70 · novedades 130/130 · escritor 66/84 b2 84 b5 96 · manual 21 ·
literario 70 · consolidación 70 · sitemap 0 fallos.

**No desplegado.** Producción sigue en v3.23.4.

## v3.24.1 · Los EPUB con párrafos en `<div>` ya salen por líneas — 8 Dic 2026

**Fallo medido en producción, con un libro real:** un EPUB cuyos párrafos están
marcados con `<div>` (y sin `<br>`) salía **todo en una sola línea**, sin un
salto. El lector solo convertía en salto `<br>` y `</p>`; ahora **abrir o cerrar
cualquier etiqueta de bloque** (`div`, `h1`-`h6`, `li`, `section`, `table`…) es
un salto de línea, y las etiquetas inline (`i`, `b`, `span`…) un espacio.

De paso: los títulos ya no se pegan al párrafo siguiente, los `<div>` anidados
no duplican texto, y los comentarios y la declaración `<?xml?>` del XHTML no se
cuelan en el documento.

**Sin dependencias nuevas**, mismo módulo (`backend/formatos_texto.py`): solo
cambia la conversión de XHTML a texto. El resto de formatos no se toca.

### Detalle técnico

**Corregido:** `_a_texto_plano` (conversión de etiquetas → salto/espacio, con
`_BLOQUES_XHTML`; limpieza final línea a línea).

**Pruebas:** `backend/pruebas_formatos.py` **26/26** (4 nuevas, con ficheros
EPUB reales construidos en la prueba) y regresión completa en verde: hojas 30 ·
regresión 90 · correo 161+59 · calidad 80+36 · i18n 70 · novedades 130 ·
escritor 66/84 b2 84 b5 96 · manual 21 · literario 70 · consolidación 70 ·
sitemap 0 fallos.

**Nota:** la pantalla no tenía ningún fallo —se comprobó en el navegador real
que `innerText` con `white-space: pre-wrap` pinta los saltos—: el texto llegaba
ya sin ellos.

## v3.25.0 · Vista LIBRO de verdad: dos páginas y se pasan — 8 Dic 2026

Pedido del propietario: «la vista Libro ahora es todo de corrido como un Word;
debería haber otra que sea visualmente un libro que pasa las páginas, al estilo
de un EPUB».

- **La vista continua se llama ahora DOCUMENTO** (sigue siendo la de por
  defecto y se ve igual que siempre: papel crema, texto de corrido, editable).
- **Nueva vista LIBRO**: el documento se pinta como un libro abierto —dos
  páginas con lomo en medio, número de página abajo— y **se pasan las hojas**:
  botones ‹ ›, clic en cada mitad, o las flechas ← → del teclado. La hoja gira
  en 3D sobre el lomo (con el dorso pintado, como en un lector de EPUB) y, si
  el sistema pide menos animaciones, el cambio es instantáneo.
- **Paginación real, no troceada a ojo**: el texto se mide contra una página
  oculta con las métricas exactas (tipo de letra, tamaño, interlineado) y se
  rellena a trozos crecientes con bisección: un libro entero se pagina en
  decenas de mediciones, no en una por palabra. Los párrafos, los títulos y
  los saltos se mantienen.
- **En móvil**, el libro abierto no cabe: se lee una página centrada.
- La vista Libro es de **lectura**: el documento de verdad sigue siendo el
  editor de siempre (los análisis, la corrección, el guardado y la exportación
  leen de ahí, no hay copias que se desincronicen). Para editar o ver los
  comentarios, se vuelve a la vista Documento. Al cargar otro texto o aplicar
  una corrección estando en Libro, las páginas se recalculan solas.
- Sin dependencias nuevas: JavaScript y CSS de la casa.

### Detalle técnico

**Nuevo:** `frontend/script.js` (`aplicarVista` con 4 vistas; motor de libro:
`libroTokens`/`libroPaginar`/`libroPintar`/`libroGirar`/`libroEventos`;
`docSetText` re-pagina en modo libro; reajuste al cambiar el tamaño) ·
`frontend/style.css` (`.libro-*`, `.doc-editor.vista-documento`, hoja 3D,
respaldo `prefers-reduced-motion`, móvil) · `frontend/index.html` (combo con 4
opciones + marco del libro) · 7 textos nuevos en `frontend/idiomas/{es,ca,en}.json`.

**Pruebas:** `pruebas_frontend/vista_libro.js` **39/39** (combo, CSS, y DOM
real con jsdom: entrar, paginar, pasar y retroceder página, teclado, campos de
texto protegidos, recarga al cambiar texto, idiomas). Las otras 15 baterías de
frontal, en verde (772 comprobaciones). Registro de Python sin cambios
(i18n 70, regresión 90, novedades 130, v270 68, v3141 50, consolidación 70 —
su prueba F5 de 120k es de tiempo y ayer osciló entre 15 y 17,8 s: se anota,
no es de este cambio).

## v3.25.1 · Los avisos de sesión ya no salen con las claves en crudo — 8 Dic 2026

Fallo medido en producción (lo vio el propietario al entrar con una cuenta Free):
el aviso salía con los textos crudos —`free_aviso_titulo`, `free_aviso_texto`,
`free_aviso_boton`, `free_aviso_cerrar`—.

**Causa:** los textos se traducían al *llamar* al aviso, y la sesión se aplicaba
antes de que `i18n` acabara de cargar su diccionario (dos cargas asíncronas
independientes: ganaba la que ganaba). Comprobado con el `auth.js` de
producción: el aviso aparecía antes que el diccionario.

**Arreglo:**

1. Los avisos reciben ahora **claves** y se traducen **al pintar**, con un único
   observador que repinta el aviso abierto si el diccionario llega tarde o el
   usuario cambia de idioma (y se suelta al cerrar, no acumula observadores).
2. El arranque espera al diccionario **solo si se puede saber que falta**
   (`i18n.lista()`, nuevo) y se le puede pedir que cargue (`i18n.cambiar`). Si
   i18n no está, es antiguo o no carga, se pinta igual: una pantalla sin
   traducir un instante es mejor que una pantalla en blanco.
3. `i18n` público: **`lista()`** —¿está el diccionario cargado?—.

Aprovechado además de las tres pruebas de la vista Libro medidas en el navegador
real (solo se ven ahí): el medidor de paginación vivía en el `body` y medía otro
ancho que la página (460 px frente a 416 px: el texto se salía), y al entrar en
Libro con el marco aún oculto la paginación daba 0 px y dejaba todo el libro en
una página. Los dos, corregidos y con prueba que los fija.

### Detalle técnico

**Corregido:** `frontend/auth.js` (`avisoSesion` pinta claves, `conDiccionario`,
`repintarAvisoSesionSiAbierto`) · `frontend/i18n.js` (`lista()`) ·
`frontend/script.js` (medidor dentro del libro abierto; el marco se muestra
antes de medir) · `frontend/style.css` (medidor absoluto dentro del libro).

**Pruebas:** `pruebas_frontend/aviso_sesion.js` **20/20** nuevas (reproducen la
carrera real con el diccionario llegando tarde) · `vista_libro.js` **39/39** ·
resto del frontal en verde (**727 comprobaciones**; `dom_traduccion.js` necesita
servidor local vivo y falla igual con el código de producción: 9 fallos en
ambos, comprobado).

## v3.26.0 · El documento TAL COMO ES: vista Original, firma, dibujo e imágenes — 9 Dic 2026

Pedido del propietario: «si abro un word, pdf, odt… que tiene un formato,
colores, títulos, capitulares, tipo de letra, sangrías, párrafos, saltos de
página… que se muestre EXACTAMENTE, no que se parezca. Y lo mismo al exportar».

### Lo que se ve ahora EXACTO (sin parecerse)

* **PDF**: se renderiza página a página con **PDF.js** (el que ya estaba
  autoalojado para el OCR). Es el PDF real: su maquetación, sus páginas.
* **DOCX**: se maqueta en el navegador con **docx-preview** (Apache-2.0,
  autoalojado): fuentes, tamaños, colores, sangrías, tablas e imágenes del
  documento, con sus saltos de página.
* **ODT y ODP**: nuevo `backend/maquetar.py` convierte el fichero a HTML **con
  su estilo real** —familia y tamaño de letra, peso, cursiva, color, subrayado,
  tachado, fondos, alineación, sangrías e interlineado, encabezados con nivel,
  tablas con sus anchos/bordes/fondos, imágenes incrustadas y saltos de página—
  resolviendo los estilos de `styles.xml` y los automáticos de `content.xml`, y
  con el tamaño de página y los márgenes del documento.
* **El resto** (PPTX, XLSX, ODS, EPUB): la vista Original lo **dice sin adornos**
  y ofrece descargar el fichero. Está anotado el camino de cada uno; no sale a
  medias.

### Exportación exacta

Si se pide el **mismo formato** que el fichero original, se entrega el original
byte a byte (con su tipo MIME y sin caché). Convertir un DOCX a DOCX solo puede
perder formato: el original es la única versión sin pérdida.

### Firma, dibujo e imágenes

Tres botones nuevos en el panel Documento, todos en el navegador:

* **Firma** — signature_pad (MIT), con el dedo o el ratón.
* **Dibujo** — atrament (MIT), con cinco colores.
* **Imagen** — cualquier fichero del disco (PNG, JPG, SVG, WEBP, GIF…).

Se insertan donde está el cursor, como `<img>` dentro del documento: se ven en
todas las vistas, viajan con el texto y se guardan con él. Nada sale a ningún
servidor.

### Vista Libro, de verdad (v3.26.0)

Además de lo de 3.25.0: párrafos con **sangría** y sin línea en blanco (como en
un libro impreso), capitular en el primer párrafo de cada capítulo, capítulos
reconocidos —`Capítulo 1`, `Capítol III`, `CHAPTER 4`, con o sin tilde— que
**empiezan página nueva y a la derecha**, índice del documento con puntos de
línea y **índice navegable** para saltar a cada capítulo, y el HTML de las
páginas escapado (un documento no puede inyectar etiquetas).

### Detalle técnico

**Nuevo:** `backend/maquetar.py` (ODT/ODP → HTML con estilo; ODT real de odfpy en
las pruebas) · `backend/pruebas_maquetar.py` (30/30) · `frontend/visor-exacto.js`
(PDF con PDF.js, DOCX con docx-preview, ODT/ODP con el HTML del servidor) ·
`frontend/firma-dibujo.js` (firma, dibujo e imagen) · `frontend/vendor/`
(docx-preview 75 KB, signature_pad 16 KB, atrament 7 KB; todo autoalojado) ·
index.html (5 vistas, índice del libro, 3 botones) · CSS del libro, del visor y
de las herramientas.

**Backend:** `GET /api/documents/<id>/maqueta` (HTML con estilo, cacheado en
memoria, propiedad comprobada) · `POST /api/exportar` acepta `doc_id`: mismo
formato → el fichero original.

**Pruebas:** maquetar 30/30 · formatos 26/26 · hojas 30/30 · regresión 90 ·
i18n 70 · novedades 130 · consolidación 70 · frontal **748 comprobaciones**
(`vista_libro.js` 62/62, `aviso_sesion.js` 20/20).

### Lo que falta, dicho claro

PPTX, XLSX/ODS y EPUB no tienen todavía vista exacta (se anuncia y se descarga).
La firma y el dibujo se ven en el documento y en la vista Original, pero las
exportaciones a DOCX/RTF/HTML todavía no incrustan las imágenes (el original
sí, si no se ha tocado). Y «exacto» en DOCX es «como lo maqueta docx-preview»:
para el 100 % de un PDF ya es el PDF real.

## v3.26.1 · Los tres fallos del móvil, corregidos — 9 Dic 2026

Medidos por el propietario en el iPhone, con el 3.26.0 recién desplegado:

1. **«Las opciones deben estar en el ribbon, no aquí»** — Firma, Dibujo e Imagen
   estaban como tres botones enormes apilados en el panel Documento. Ahora son
   un grupo **INSERTAR** en el ribbon, junto a Revisar y Vistas, con el mismo
   tamaño que los demás. El panel se queda como estaba (Preparar análisis).
2. **«El libro no se ve en el móvil»** — la vista Libro pintaba un rectángulo
   vacío a todo el ancho. Ahora, en pantalla estrecha, se lee **una página con
   forma de página**: centrada, con un ancho máximo de libro (420 px), altura
   real (70 vh / mínimo 60 vh), esquina redondeada y sombra, con su número de
   página abajo. Las páginas se pasan igual (‹ ›, clic o flechas).
3. **«Aparece error de red»** — con un PDF de mil páginas la subida se quedaba
   muda y al final decía «error de red» sin más. Ahora:
   * la subida informa del **porcentaje** real (XHR, no fetch);
   * los ficheros de más de 20 MB **avisan antes** («es grande, puede tardar»);
   * si la red se corta, se distingue de un fallo del servidor y el mensaje lo
     dice («se cortó la conexión, comprueba la cobertura») en lugar de un
     «error de red» a secas;
   * la petición del texto del documento se **reintenta una vez** (era el paso
     que reventaba con las conexiones móviles que se duermen).

### Y un fallo de caché que salió en las capturas

Las captas mostraban «libro_vacio» en crudo: el navegador servía el **JSON de
idiomas viejo** de su caché, así que las cadenas nuevas no estaban. Los
diccionarios se piden ahora con la misma versión que lleva `index.html` en sus
`<script src=?v=…>`: al desplegar, cambian de URL y el navegador los vuelve a
bajar.

## v3.26.2 · El índice no son capítulos, y tres cosas más del libro — 9 Dic 2026

Medido por el propietario con su manuscrito real de 1023 páginas:

1. **«No hay tantos capítulos en este manuscrito. Está mal.»** — el manuscrito
   trae su propio índice («Capítulo 110 · Capítulo 238 · Capítulo 364…», título y
   número de página seguidos) y el libro se lo tomaba por capítulos: **27
   capítulos falsos** en el índice navegable, y cada uno abriendo página nueva.
   Ahora una línea con forma de capítulo que va en una **racha de tres o más
   iguales** es el índice del documento: se pinta como línea de índice, no abre
   página y no aparece en el índice navegable. Los capítulos de verdad (2 en ese
   manuscrito) siguen abriendo página a la derecha.
2. **Faltaban dos botones**: **Ir al principio** (⏮) e **Ir al final** (⏭), en la
   barra del libro, traducidos a los tres idiomas.
3. **Los `***` del manuscrito van centrados** y salían como un párrafo pegado a
   la izquierda. Ahora los separadores de escena (`***`, `---`, `___`, `•••`) se
   pintan centrados, como en el original.
4. **El libro partía palabras con guiones** que el original no lleva
   («indivi-dualmente», «cum-plir»). Se quita la partición automática: las
   palabras se parten solo donde las parte el documento.

## v3.26.3 · El índice de capítulos ya no se inventa capítulos — 9 Dic 2026

Dso fallos medidos por el propietario con su manuscrito de 1062 páginas:

1. **«Y los capítulos, siguen igual.»** — el manuscrito trae, además del índice
   de títulos, un índice de capítulos («Capítulo 110 · 238 · 364…», título y
   número de página seguidos) y el libro se lo tomaba por capítulos: 27 falsos
   en el índice navegable y 27 páginas nuevas. Regla definitiva: **una línea de
   capítulo cuya siguiente línea con texto (a menos de dos, saltando blancos)
   también tiene forma de capítulo es una entrada de índice**. Un capítulo de
   verdad no va seguido de otro capítulo: va seguido de su título o del texto.
   Probado con las dos formas reales: entradas seguidas y entradas con línea en
   blanco por medio.
2. **«Mira la palabra No. Pone N o»** — pypdf mide la posición de cada glifo y,
   cuando el kerning deja un hueco, inserta un espacio donde no lo hay («N o»,
   «E l»). Se cose **una mayúscula seguida de una minúscula** en el texto de los
   PDF (nunca en lo que escribe el usuario a mano: `.txt` y `.md` no pasan por
   ahí). «A un», «y o» y compañía se quedan como están.
3. El **índice navegable** se veía como una fila de botones del navegador:
   ahora es un índice de verdad (puntos de línea, número de página, cabecera y
   altura acotada).

### Detalle técnico

**Corregido:** `frontend/script.js` (`libroRachasIndice` definitivo,
`libro-ind-linea`) · `frontend/style.css` (`.libro-indice*`) ·
`backend/app.py` (`_coser_letras`, solo en la ruta del PDF).

**Pruebas:** `vista_libro.js` secciones P/Q/R (índice con blancos por medio,
capítulos de verdad intactos, aspecto del índice, cosido de letras con sus
casos límite) · **781 comprobaciones** de frontal en verde · Python: regresión
90, i18n 70, formatos 26, hojas 30, maquetar 30.
