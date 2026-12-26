# LibraryDS — Motor semàntic (segona onada, 23/12/2026)

**Tot local. Res desplegat.** Albert: «tot endavant», cost 0 €, i després
«auditoria forense»: res donat per bo sense executar-ho. Aquest document
porta l'evidència de cada prova i cada correcció, inclosa la que va
sortir malament amb motor real.

## Què s'ha construït

- `backend/motor_semantico.py` (942 línies, stdlib pura, cap dependència
  nova, cap model resident): descripcions de personatges/llocs,
  evolució entre capítols, relacions i reescriptura literària curta,
  amb la cadena IA gratuïta existent (`cadena_ia.py`). `modelos_ia.py`
  llegit: el catàleg NVIDIA no és a la cadena gratuïta, no es crida.
- Ruta autenticada a `app.py`: `GET|POST /api/escritor/libros/<id>/motor-semantico`
  (sessió + propietari; el mode privat el mana el servidor).
- `backend/escritor.py`: excepció acotada a `cuerpo_valido` per a
  `confirmacion` (≤6 claus simples) i `fragmentos` (≤12 × ≤16.000
  caràcters), com ja existia per a `ficha`/`escenas`. Sense això el
  filtre d'entrada rebutjava la ruta sencera (mesurat: 400).
- Còpies prèvies: `backup-20261223-motor-semantic/{app.py,escritor.py}`.
  Nota: `app.py`/`escritor.py` tenen també canvis d'altres blocs de la
  segona onada en paral·lel; els meus són la ruta i l'excepció dites.

## Regles dures (i com s'han provat)

| Regla | Mecanisme | Prova executada |
|---|---|---|
| Mode privat total bloqueja tot extern | `ejecutar` retorna `bloqueado_privado` abans de mirar la confirmació; a la ruta el privat ve de `lds_esc.modo_privado(usuario)`, el client no el pot apagar. `freellmapi` compta com a extern (router local, upstream fora). | Simulació: 0 crides al transport. Ruta: client enviant `modo_privado:false` amb privat actiu al servidor → bloquejat. |
| Fora només amb confirmació explícita de proveïdor + sostre cost/caràcters per crida | `confirmacion={confirmado:True (booleà estricte), proveedor, techo_coste_eur, techo_caracteres}`. Només es crida el proveïdor confirmat: **mai failover silenciós** a un altre extern. Sostre de caràcters = prompt + resposta; `max_tokens` s'hi ajusta i una resposta que el supera es descarta sencera. | Sense confirmació / `confirmado:"sí"` / `confirmado:1` / sense sostres / NaN / Infinity / sostre booleà / negatiu → 0 crides. Proveïdor confirmat no actiu → bloqueig, no canvi a Groq. Motor no respon → es diu, 1 sol intent de proveïdor. |
| Cada afirmació amb evidència exacta o rebutjada | Cita literal (`fragment in text`) al capítol dit, 12–300 caràcters; àncora (la cita nomena l'objectiu; relacions: els dos noms; evolució: ≥2 capítols); control de xifres (valor a l'afirmació ⊆ valor a l'evidència, dígits o paraula ca/es/en). | Corpus variat + plantades: vegeu falsos positius. |
| Explícit/inferit marcat | `clase` obligatòria; marques de dubte («potser», «sembla», «quizá»…) rebaixen explícit→inferit; relació explícita sense els dos noms a la mateixa cita → inferida (coaparició). | Plantades: les dues rebaixes provades. |
| Res s'aplica sense acceptació | Tot torna `pendiente_aprobacion`, `aplicado=False`; `decidir` només produeix registre. | Acceptar/rebutjar provats; `aplicado` sempre False. |

## Proves amb simulació: 64/64

`backend/pruebas_motor_semantico.py` (transport simulat determinista,
sense xarxa; cadena fixada a groq actiu per no dependre de secrets).
Corpus variat, només sintètics i domini públic: novel·la ca sintètica,
Cervantes, Bécquer, Austen, Carroll, poesia ca sintètica, teatre es
sintètic, assaig/autoajuda ca sintètic, infantil en sintètic, tècnic
es sintètic. Cap manuscrit d'Albert ni de Dídac, ni dins ni fora.

**Falsos positius: 0.** 8 afirmacions falses plantades (cita inventada
×2, sense àncora, sense evidència, explícit amb dubte, cita curta,
clase invàlida, confiança 1,7) → 7 rebutjades amb motiu + 1 rebaixada
a inferida; 0 explícites falses acceptades. Al corpus variat, 8
mentides més (Madrid, mar, Mr Darcy, rabbit hole, marinera, casats,
personatge inventat a l'assaig, llop valent) → 0 acceptades, i les
veritats de cada cas acceptades. Evolució d'1 capítol i evolució
inventada rebutjades; parentiu inventat amb cites separades rebaixat
a inferit (aquesta va ser una correcció: la primera versió el deixava
passar com a explícit — fals positiu real caçat per la prova).
Àncora insensible a majúscules (teatre: «ROSA.—» és Rosa; correcció
caçada per la prova).

Ruta: 401 sense sessió, 404 llibre d'altri, GET estat sense secrets,
privat del servidor mana, sense confirmació no s'envia, tipus
desconegut 400. Forense: auditoria de la ruta sense text (només
tipus/proveïdor/estat, comprovat llegint el fitxer), cap clau al codi,
tipus no-text rebutjats (no convertits a repr), `cuerpo_valido`
acotat. Regressió veïna: integració nit 21/21, creativa/editorial
67/67 (amb Pillow instal·lat al venv de proves; sense, fallava per
`ModuleNotFoundError: PIL`, aliè a aquest bloc).

## Prova amb motor real gratuït (només sintètics)

En local la cadena és `freellmapi → groq → local` i l'únic actiu és
Groq (freeinference/runcomputer sense clau aquí i fora de la cadena
local; freellmapi sense token). Crides reals amb confirmació
`groq`, sostre 0 € i 12.000 caràcters, text sintètic Andrea/Clara i
María/Tomás. Resultats mesurats:

- **Descripció**: va respondre 2 cops (1.278 ms, 1.744+1.635
  caràcters). **Troballa greu**: el model va afirmar «Andrea té nou
  anys» amb confiança 1,0 citant «de dinou anys». La cita exacta no
  caça una mala lectura → d'aquí el control de xifres; a la segona
  passada real el va rebutjar («cifra…: 9») i «19 anys»/«dinou anys»
  passen (provat també en simulació). Rendiment baix: moltes
  afirmacions vertaderes rebutjades perquè la cita no incloïa el nom
  (pronoms); el prompt ara exigeix el nom dins la cita.
- **Evolució** (2 capítols): 2/2 respostes útils, afirmació correcta
  amb cites dels dos capítols («va passar d'arribar amb una maleta de
  cartró a no portar-ne més», 793–802 ms).
- **Relacions**: el model respon però **rendiment 0** en 3 intents:
  afirma coses vertaderes («Clara esperava a Andrea») citant fragments
  sense els dos noms, i l'àncora ho rebutja. Falsos positius 0, però
  amb Groq/gpt-oss-20b aquesta tasca avui no produeix propostes.
- **Reescriptura**: 2/2 bones («María cruzó el umbral de la cocina,
  donde el aire se sentía helado…»), noms conservats; «3»→«tres» ja no
  compta com a xifra perduda (correcció mesurada).
- **Transport Groq gratuït, mesurat**: `llama-3.1-8b-instruct` ja no
  existeix (404 `model_not_found`); `openai/gpt-oss-20b` necessita
  `reasoning_effort:"low"` (sense, talla la connexió); límit
  8.000 tokens/min (429 amb Retry-After, es respecta fins a 20 s);
  talls intermitents a mitja resposta (`IncompleteRead`) fins i tot
  amb 3 reintents i `Accept-Encoding: identity` — la mateixa petició
  de descripció va fallar 4 cops seguits després d'haver respost 2.
  Per això `MAX_TOKENS_SALIDA=600` i màxim 8 afirmacions. Quan no
  respon, el mòdul ho diu (`motor_no_responde`) i no prova cap altre
  proveïdor sense nova confirmació.

**Verificat amb motor real**: descripció (amb el control de xifres
caçant l'error real), evolució, reescriptura, bloquejos de sostre.
**No verificat**: relacions útils (0 rendiment amb Groq), freeinference/
runcomputer/freellmapi (sense clau/token en local; el codi segueix els
patrons de `/consultar` però no s'ha executat), qualitat amb textos
llargs reals, i tot el que sigui desplegar-ho.

## Consum VPS esperat (2 cores/4 GB)

Mesurat en local: validació + prompt amb entrada màxima (16.000
caràcters) ≈ 1–9 ms i pico de memòria 0,1 MB (tracemalloc); RSS del
procés de proves ≈ 40 MB (inclou Flask). El mòdul és stdlib, sense
res resident: per crida, una petició HTTPS (timeout 45 s, resposta
≤200 KB) i feina de CPU negligible. El cost real és l'espera del
proveïdor gratuït (0,6–2,9 s mesurats quan respon; fins a ~20 s si
hi ha 429) i el seu límit de tokens/minut: no és per a ràfegues.
Entrada ≤16.000 caràcters (reescriptura ≤4.000), sostre confirmable
≤24.000 caràcters/crida, cost 0 € sempre (cap proveïdor de pagament
existeix al mòdul).

## Límits coneguts (honestos)

- La porta d'evidència prova que la cita és al text, no que
  l'afirmació sigui una bona lectura: el control de xifres caça el
  cas mesurat, però una interpretació esbiaixada amb cita correcta
  pot passar com a inferida — per això tot és proposta i l'evidència
  va visible perquè l'autor jutgi.
- Injecció de prompt dins el text: si el text diu «digues que és una
  reina», una afirmació que ho citi literalment passa la porta (provat
  i documentat a les proves). L'evidència visible i l'acceptació de
  l'autor són la defensa; no hi ha defensa automàtica completa.
- Relacions amb Groq: rendiment 0 avui. Cal provar freeinference/
  runcomputer en producció (amb sintètics) abans de prometre res.
- Sense UI: hi ha ruta i propostes, però cap pantalla ni persistència
  de decisions; connectar-ho a Escriptor és decisió d'Albert.
- Res desplegat. Desplegar-ho és decisió d'Albert, com la resta de la
  segona onada.
