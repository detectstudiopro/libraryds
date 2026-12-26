# Prova real forense — El vuelo, Consumo del pensar (+ contrast El salto, Esa página final)

23/12/2026, tot en local a `~/workspace/libraryds-audit/`. Cap desplegament,
cap text enviat fora. Tot extractiu local. Còpia prèvia dels fitxers tocats:
`backup-20261223-prova-real/`. Principi aplicat: millor no avisar que avisar fals.

## Documents provats

| Document | Format | Paraules | Nota |
|---|---|---:|---|
| *El vuelo* `1-30_El_vuelo_ACTUALIZADOS_2110_1013_28_4_xb21.docx` | DOCX | 88.579 | versió més recent indicada |
| *Consumo del pensar* `CONSUMO_DEL_PENSAR_-2.pdf` | PDF | 8.254 | esborrany sense corregir, no publicat |
| *El salto* (EPUB publicat) | EPUB | 79.623 | contrast novel·la |
| *Esa página final* `ESA_PAGINA_FINAL_Libro.SI.pdf` | PDF | 31.080 | contrast novel·la esborrany |

Per a cada document: extracció → seccions → gènere+pla → llibre sencer/univers →
assessor sense entitats i amb les entitats de l'univers (com a l'app, amb el
gènere detectat). Cada avís final s'ha llegit i classificat a mà:
veritable / fals / intencional probable. Cap fragment llarg citat aquí.

## Resultats abans → després

### El vuelo (88.579 paraules, es)

| | Abans | Després |
|---|---|---|
| Seccions | índex de **88.245 paraules**, 0 capítols | preliminar 20, pròleg 314, índex 94, **30 capítols** |
| Gènere | novel·la 0,81 però híbrid amb tècnic/manual; pla afegia anàlisi tècnica | novel·la 0,89, no híbrid; pla `libro_completo+asesor` |
| Univers | buit (0 personatges) | 32 personatges, 11 llocs, 12 objectes, 211 escenes, 80 relacions, 63 cronologia |
| Assessor | 0 avisos — **net fals**: no hi havia capítols | sense entitats **8 avisos, tots `fils` menors**; amb entitats 10 `fils` menors. Cap crítica ni moderada |

Classificació dels 8 finals: Elena, Corinne, Peter, Derek, Javier, Giuseppe i
Lena són secundaris reals que deixen d'aparèixer (cap. 16–20 de 30):
intencional probable, avís menor útil. Madrid és un lloc, no un fil de
personatge: únic avís mal tipat restant en mode sense entitats (amb entitats
conegudes no surt). Avisos falsos eliminats pel camí: «Marc/Marx» (era
«hermanos Marx», intencional) i «Clara/Cara» («Cara a cara»).

Entitats restants dubtoses (candidates, no afirmades): Gott, Zeit, Ordnung,
Juegos/Juegos Olímpicos, Sena, Agencia, Lancaster Studio com a personatge;
Lena i Saint com a lloc. Són propostes editables, no dades afirmades.

### Consumo del pensar (8.254 paraules, es, esborrany)

| | Abans | Després |
|---|---|---|
| PDF | `libro_completo` el rebutjava | extret amb pypdfium2/pypdf; PDF escanejat = error clar derivant a OCR |
| Seccions | **74 «capítols»** que eren números de pàgina | 1 secció `sin_titulo` |
| Gènere | poesia 0,61 + autoajuda, pla poètic correcte | poesia 0,69 + autoajuda, mateix pla correcte, `extraer_entidades=False` |
| Univers | personatges «Te», «Lucha»; 63 escenes; **gènere candidat terror 0,75** | 1 personatge (nom de l'autor al text), Barcelona, 6 escenes, **cap gènere candidat** |
| Assessor | 6 avisos, **tots falsos** (verbs a inici de vers com a variants de nom, canvi de veu entre poemes, fil «Todos») | **0 avisos** |

El pla d'anàlisi era i és correcte: anàlisi poètica + temes/consells, sense
esquema de novel·la, sense continuïtat de personatges ni cronologia.

### El salto (contrast, EPUB publicat)

| | Abans | Després |
|---|---|---|
| Gènere | novel·la 0,85, híbrid absurd novel·la+relat | novel·la 0,85, no híbrid |
| Consolidació univers | **>110 s** (timeout; relacions O(frases×noms²)) | llibre sencer ~12 s en la passada final |
| Entitats | 70, amb «Ya», «Cómo», «Tú», «Joder», verbs… | 31 personatges + 13 llocs |
| Assessor | **94 avisos** (69 noms + 25 fils), gairebé tots falsos: «Como/Cómo», «Marc/Marcó», «Ella/Elsa», «Para/Park»… | **4 avisos, tots `fils` menors** (Julián, Andreu, Pep, Amposta); amb entitats 10 `fils` menors |

Restants a l'univers (candidates): variants estrangeres de lloc com a
personatge (Spain, Spagna, Espagne, France, Italy, Italie), Roma/Piazza
Navona/Trastevere/Támesis/Ciudad Eterna com a personatge, Helena/Nadine com a
lloc, «Tomó Andrea», objectes abstractes «secreto/secret». Amposta (lloc) surt
com a fil en mode sense entitats; els altres tres fils són secundaris reals.

### Esa página final (contrast, PDF esborrany)

| | Abans | Després |
|---|---|---|
| Seccions | índex de 30.280 paraules, 0 capítols, assessor 0 fals | **22 capítols** + material final separat |
| Gènere | novel·la 0,64, híbrid novel·la+relat | novel·la 0,63, no híbrid |
| Assessor | 0 (fals) | sense entitats **2 `fils` menors** (Sánchez, Ana, secundaris reals); amb entitats 6 `fils` menors |

Falsos eliminats: «Aguilera/Aguilar» (Aguilar és el cognom de l'autor a la
bio), «Sole/Sale» («—¡Sale mi abuela!»), «Sole/Solté», i l'avís de veu
passat→present que era el salt a «SOBRE EL AUTOR» dins l'últim capítol.
Univers: 13 personatges (Aina, Sole, Ernesto, Joel…), 1 lloc mal tipat
(Carla), 29 escenes, 56 relacions.

## Correccions (cada una amb evidència real)

`backend/libro_completo.py`
- PDF a `extraer_texto` (pypdfium2→pypdf, com l'app); corrupte/escanejat =
  error clar, mai text buit fingit.
- Sortida de l'índex: finestra de 20 línies / cos >25 línies o >120 paraules /
  últim candidat. Abans *El vuelo* i *Esa página* quedaven sencers dins «índex».
- Entrades d'índex amb punts de guia repetits («……… 192») ja no creen capítol
  espuri.
- Numeració sola: només capítols si seqüència única creixent des de ≤2, ≥80%
  passos consecutius i mediana ≥100 paraules entre numeracions. Els números de
  pàgina de *Consumo* ja no són 74 capítols.
- «Sobre el autor / About the author / Bibliografía…» = material final no
  analitzable, no cos.
- Entitats: fora menció única i forma comuna en minúscula ≥3 cops al llibre.
- Gènere candidat de l'univers: densitat ≥2/mil paraules, ≥2 termes, ≥1,5× el
  segon; confiança per densitat. *Consumo* ja no és «terror».
- Rendiment: cache de patrons, prefiltre per substring, relacions explícites
  amb un sol regex. Consolidació d'*El salto*: >110 s → segons.

`backend/asesor_libro.py`
- Noms probables: mig-frase, minúscules del llibre, paraules comunes ca/es/en,
  «¡¿» com a inici de frase, variant només en frase estrangera = intencional,
  variant com a cognom d'altri o «hermanos X» = altra persona, variant comuna
  en minúscula encara que el canon sigui conegut, accent-only amb dominància.
- Desapareguts només per a noms probables; mort propera per capítols.
- Gènere no narratiu (poesia/prosa poètica/autoajuda/assaig/tècnic): només
  dates impossibles; res de continuïtat de novel·la. L'app passa el gènere
  detectat (`app.py`, ruta de l'assessor).
- Recurs «ahora que lo pienso / ara que hi penso» reconegut.
- Rendiment: ocurrències sense copiar prefixos, variants agrupades per
  inicial/longitud, edats calculades una vegada.

`backend/genero_documento.py`
- Porta de densitat lèxica (≥0,8/mil en documents ≥3.000 paraules) per a
  consell/autoajuda/assaig/tècnic: el soroll lèxic d'una novel·la llarga ja no
  crea híbrid tècnic.
- Passos numerats: cal densitat de línies i que no siguin només l'índex
  inicial. L'índex d'*El vuelo* ja no és un manual.
- Famílies {novel·la, relat} i {poesia, prosa poètica} no són híbrid.
- `_plegar` ràpid i text plegat reutilitzat (gènere d'*El vuelo* ~11 s amb CPU
  compartida; els temps varien molt entre passades, no són xifra única).

`backend/importacion_escritor.py`
- Paraules comunes fora de candidats; comparació plegada coherent (abans
  «cómo» mai casava amb la forma plegada «como»); «¡¿» inici de frase.

Nota de concurrència: altres blocs editaven `asesor_libro.py`,
`genero_documento.py` i `app.py` en paral·lel; les correccions s'han aplicat
sobre el seu estat sense sobreescriure fitxers sencers.

## Bateries executades (venv local, exit 0 totes)

- `pruebas_asesor_libro.py`: **59/59** (inclou 4 de prova real: verbs/pronoms/
  estranger sense avís, Katarina/Katerina detectada, fil Joan sí i «Joder» no,
  poesia sense avisos de continuïtat).
- `pruebas_genero_gancho.py`: **67/67** (inclou novel·la llarga amb índex sense
  híbrid tècnic i pla sense anàlisi tècnica).
- `pruebas_libro_completo.py`: **91/91** (inclou índex que no es menja el
  llibre, punts de guia, números de pàgina, PDF corrupte, entitats falses
  fora, gènere candidat per densitat).
- `pruebas_importacion_escritor.py`: **36/36**.
- `pruebas_nit_integracion.py`: **21/21**.

## Límits honestos que queden

- L'univers continua sent **candidats extractius editables**: queden llocs com
  a personatge i a l'inrevés, variants estrangeres i objectes abstractes
  («secreto»). No s'afirmen com a fets; l'autor accepta/rebutja.
- Els `fils` menors són majoritàriament secundaris que desapareixen de debò:
  útils com a pregunta, no com a error. En mode sense entitats un lloc
  (Madrid, Amposta) pot sortir com a fil.
- Relacions = coaparició (cap explícita detectada als 4 llibres); cronologia
  extractiva (durades/edats), no línia temporal semàntica.
- Cap avís veritable d'error de continuïtat als 4 manuscrits després de les
  guardes: o no n'hi ha, o el detector conservador no els veu. Les proves
  sintètiques amb errors plantats segueixen detectant-los (59/59).
- Res desplegat. Producció intacta fins a l'OK d'Albert.
