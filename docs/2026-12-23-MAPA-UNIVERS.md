# Vista visual de l'univers de LibraryDS — 2026-12-23

Petició d'Albert: dos mapes visuals de la seva trilogia com a
**referència gràfica** (les dades dels exemples no són cànon i no s'han
copiat com a fets), amb iconografia **pròpia però professional**:
acabat editorial, línia fina, llum, color amb intenció; res de dibuix
infantil ni clipart, i tipografia neta abans que una icona dolenta.

Treball en local (`~/workspace/libraryds-audit/`), **sense desplegar**;
versió intacta. Còpia prèvia dels fitxers tocats a
`backup-20261223-mapa-univers/`.

## On és

Escriptor → univers del llibre → primera pestanya **«Mapa de
l'univers»**. Es genera des de les **dades reals** del llibre:

- extracció local dels capítols (`libro_completo`: personatges, llocs,
  objectes, escenes, relacions, cronologia, documentació, amb proves
  literals),
- elements i relacions que l'autor ja té a Escriptor (el manual mana
  sobre l'extret: nom, descripció, fitxa i etiqueta de relació),
- conflictes de l'assessor (`asesor_libro`), amb els recursos
  narratius vàlids a part (no són errors),
- temes de l'anàlisi de text (`analisis_texto`) **només si hi són**
  amb evidència suficient (mínim 3 mencions amb prova; per sota no
  s'afirma cap tema).

Res inventat: sense dades, estat buit honest que explica com omplir-lo;
cada secció sense dades ho diu en lloc de fingir contingut.

## Què s'hi veu

1. **Resum en xifres** i **semàfor d'escriptura** amb el criteri
   declarat a la mateixa pantalla.
2. **Mapa central de relacions (SVG)**: al centre qui més connecta,
   mida per aparicions reals, fletxes corbes amb **etiqueta**,
   línia sencera = explícit o de l'autor, discontínua = inferit
   (coaparició), puntejada = dubtós; color per tipus (terracota
   personatges, sàlvia llocs, or objectes), inicials en tipografia
   editorial, disc de semàfor amb símbol, guies cartogràfiques fines
   i llum radial suau sobre marfil. Màxim 18 nodes dibuixats (els
   principals); la resta són a les llistes i es diu quants.
   Llista de relacions accessible a sota, amb certesa, confiança,
   motiu del semàfor i prova literal.
3. **Arcs i evolució per personatge, pas a pas**: presència,
   aparicions, edats explícites i descripcions literals per capítol,
   més personalitat/motivacions/objectius/evolució de la fitxa de
   l'autor. Personatge només de fitxa: ho diu, sense passos inventats.
4. **Cronologia visual**: línia de temps amb dates (ISO quan el text
   la dona sencera), edats i durades relatives tal com les diu el
   text; la data numèrica ambigua surt dubtosa i sense ISO inventat.
5. **Estructura per capítols amb icona pròpia**: pes en paraules
   (barra), escenes, personatges presents, veu/temps de l'assessor
   si hi és i resum extractiu literal. El títol que mana és el de
   l'autor, no l'encapçalament sintètic d'anàlisi.
6. **Grans conflictes amb icona pròpia per tipus** (continuïtat: nus;
   noms: etiqueta; dates: calendari; veu: ona; fils: fil solt):
   què passa, per què importa, proves literals i correcció proposada.
7. **Temes** amb mencions, evidència i certesa inferida marcada.
8. **Llavors per al llibre següent**: candidates amb **criteri
   declarat** (fil obert de l'assessor, present al final, objecte
   recurrent, relació inferida sense confirmar, tema amb mencions),
   mai intencions afirmades. L'autor les guarda o descarta.

## Semàfor d'escriptura (criteri declarat)

Icona + text sempre (fulla/fanalet/segell de `semafor.js`), mai només
color, amb el motiu escrit a cada element:

| Nivell | Criteri |
|---|---|
| 🟢 **Desenvolupar ara** | dada explícita o confirmada per l'autor, sense avisos |
| 🟠 **Tractar amb cura** | inferida/dubtosa sense confirmar, avís menor o moderat relacionat, absència llarga (≥5 capítols o un terç), possible àlies, conflicte de tipus, fitxa sense motivacions/objectius/evolució ni descripció |
| 🔴 **No precipitar** | avís crític de l'assessor que anomena l'element, o dada dubtosa amb confiança < 45 % |

L'avís només tenyeix qui anomena al «què passa»: que un nom surti de
passada en una prova no el posa vermell (trobat i corregit en prova).

## Editable, amb el manual protegit

Cada node, relació, tema i llavor té **Editar**: etiqueta al mapa,
nota de l'autor, semàfor manual (o tornar a l'automàtic) i ocultar
del mapa (amb restauració visible). Les edicions viuen en un magatzem
separat (`escritor_mapa_universo.json`, per propietari i llibre, amb
aïllament i esborrat en cascada en esborrar el llibre): **cap
reanàlisi les toca**. Les llavors es guarden/descarten amb un clic i
les descartades no desapareixen en silenci.

## Iconografia professional

Pròpia, de traç fi (1,5) i formes geomètriques serenes: constel·lació
de relacions, bust amb coll en V, arcada de lloc, clau antiga,
rellotge de sorra, arc amb passos, línia de temps amb fites, llibre
obert, nus, etiqueta, calendari, ona de veu, fil solt, brot de tema i
de llavor. Paleta de la casa: marfil, tinta marró, terracota, sàlvia
i or; versaletes i filets fins; inicials tipogràfiques als nodes en
lloc d'icona. Sense emoji al mòdul (provat).

## API

- `GET /api/escritor/libros/<id>/mapa-universo` — mapa complet
  (sessió + propietari; tot local, també en mode privat). Amb memòria
  cau per empremta d'entrades: reobrir no reanalitza.
- `POST /api/escritor/libros/<id>/mapa-universo/ediciones` — correcció
  de l'autor (`clave`, `etiqueta`, `nota`, `semafor`, `semilla`,
  `oculto`; `null`/buit torna a l'extret). Retorna el mapa actualitzat.
- Motor pur: `backend/mapa_universo.py`
  (`construir_mapa`, `analizar_y_construir`, `semafor_elemento`,
  `limpiar_edicion`, `aplicar_ediciones`, persistència d'edicions).
- Frontend: `frontend/mapa-universo.js` (render pur, provable amb
  node) + `vistaMapa` a `escritor.js`. De passada, `semafor.js` i
  `mapa-universo.js` entren a les llistes d'estàtics permesos de
  `app.py` (el semàfor no hi era: en producció hauria donat 401/404).
- i18n: 106 claus noves `mapa_*` + `esc_cat_mapa` en ca/es/en amb
  paritat exacta i mateix ordre (diccionaris 1480 → 1586).

## Evidència

- `backend/pruebas_mapa_universo.py`: **60 passades, 0 fallades** —
  llibre sintètic multi-capítol (relació explícita verda, inferida de
  coaparició discontínua, arc 19→22 anys, cronologia ISO/dubtosa,
  estructura, llavors amb criteri), conflicte crític d'edat (vermell
  només per a qui l'avís anomena), tema només amb evidència, manual
  que mana, edicions protegides de reanàlisi, criteri del semàfor,
  buit honest, i18n, render node en ca/es/en i integració Flask
  (401/404, persistència, estàtics servits).
- Regressió: `pruebas_semafor` 91/91, `pruebas_manual` 21/21,
  `pruebas_escritor` 66/66, `pruebas_libro_completo` 91/91.
  `pruebas_i18n` només falla 3 comprovacions d'imatges de banderes
  (8.2), sense relació amb aquest bloc.
- Captura amb Chromium headless, CSS/JS reals i llibre sintètic en
  català: `docs/mapa-captures/mapa-univers-ca.png` (generador:
  `docs/mapa-captures/generar_demo.py`). La primera captura va revelar
  i es van corregir: capítols comptats des de 0, semàfor de l'arc no
  actualitzat per l'edició, confiança % en dades manuals, evolució
  extreta duplicada, notes plantilla en castellà, títol sintètic
  «Capítulo» i mapa massa dispers. Reprovat després de cada correcció.
- No verificat: sessió real al navegador d'Albert, mòbil, ni un
  manuscrit real sencer (el sintètic és net); pendent de la seva
  ullada en desplegar. El mapa dibuixa com a molt 18 nodes; amb un
  univers molt gran caldrà veure si la disposició en anells aguanta.

## Fitxers

Nous: `backend/mapa_universo.py`, `backend/pruebas_mapa_universo.py`,
`frontend/mapa-universo.js`, aquest document i `docs/mapa-captures/`.
Modificats: `backend/app.py` (rutes + estàtics), `backend/escritor.py`
(esborrat en cascada), `frontend/escritor.js` (pestanya, vista,
editor), `frontend/index.html`, `frontend/style.css`,
`frontend/idiomas/{ca,es,en}.json`.
