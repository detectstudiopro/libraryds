# Prova real del corrector en producció — 26/12/2026

Primera verificació en viu de LanguageTool (pendent núm. 3 de
`PENDIENTES.md`) amb un text en castellà aportat per l'autor amb errors
plantats a propòsit: «El pueblo donde nadie queria escuchar»,
14.576 caràcters, 2.339 paraules.

## Camí provat

La ruta HTTP `POST /correccion` sense sessió respon 401 (correcte), així
que s'ha executat el mateix motor que crida la ruta
(`backend/correccion.py: revisar(texto, "es")`) amb el codi i el venv de
producció a la VPS (v4.5.2), amb LanguageTool local a
`127.0.0.1:8081`. Producció no modificada; text i resultats a `/tmp` de
la VPS durant la prova.

Inventari de referència de l'autor: **33 incidències** (26
ortogràfiques/accents, 3 gramaticals, 2 sintàctiques, 2 de puntuació):
penso, tenian, parecia, dejo, habia querido, coincidia, habia
despertado, habia vivido, porqué guardaba, habia estado, aparecia,
como alguien, podia, habia un jardín, quien eres, que problema, que
hizo, Habían solamente, habían varias cartas, observandola, como
funcionan, Tu eres, que ocurrió, Denunció porqué, se preguntaba
porqué, que le pasaba, encontraras, apunto de marcharse, «debía de
hacer» → «debía hacer», «Se acercó la fotografía» → «Se acercó a…»,
els fragments «Porque si…» i «Y sobre todo, quién…», i el punt després
de «estado?.». Les xifres principals es mesuren contra aquest
inventari. A més, el text conté altres errors genuïns fora de
l'inventari (queria al títol, habian contado, apunto de derrumbarse,
habia un reloj, cuando estarán, como explicar, donde está, «vio como
una mujer», «tenían desaparecido»); es compten a part perquè no
inflin ni la precisió ni el recall de referència.

## Resultat

### Primera passada: LanguageTool fa timeout en fred

- 3,25 s; `languagetool: {disponible: true, usado: false,
  motivo: TimeoutError}` amb l'avís visible
  `languagetool_no_disponible` (degradació declarada, bé).
- Només motor local: **21 marques, 9 de les 33 de l'inventari
  (recall 27 %)**, 4 errors genuïns fora d'inventari i 8 falsos
  positius.
- LanguageTool en cru, immediatament després: 200 en 0,57 s i
  30 matches. És a dir: el servidor respon, però la primera crida en
  fred supera el timeout per fragment de 2 s
  (`LDS_LANGUAGETOOL_TIMEOUT`, defecte 2) i la revisió sencera es queda
  sense LanguageTool.

### Segona passada: LanguageTool calent

- 1,88 s; `languagetool: {usado: true, avisos: 21}`, sense avisos.
- **42 marques: 25 de les 33 incidències de l'inventari detectades
  (recall 76 %)**, 1 marca duplicada («habían varias cartas», local +
  LanguageTool), 7 errors genuïns fora d'inventari també detectats
  (queria, habian contado, apunto de derrumbarse, habia un reloj,
  cuando estarán, como explicar, donde está) i 9 falsos positius o
  suggeriments d'estil.
- Precisió estricta contra l'inventari: 26/42 marques (62 %; 25/41
  sense comptar la duplicada). Precisió real comptant els 7 errors
  genuïns fora d'inventari com a encerts: 32/41 marques úniques
  (78 %).
- LanguageTool sol: 30 matches — 23 de l'inventari (recall 70 %), 6
  errors genuïns fora d'inventari i 1 suggeriment d'estil
  («Finalmente,» amb coma).
- El motor local hi afegeix 2 encerts de l'inventari que LanguageTool
  no veu: «como alguien podia» i «como funcionan» → «cómo» (i un tercer
  fora d'inventari: «como explicar»).

### Incidències de l'inventari NO detectades (8 de 33)

1. «le **dejo** una pequeña casa» → «dejó» (forma vàlida en present).
2. «¿Y tú **quien** eres?» → «quién».
3. «explicarme de una vez **que** ocurrió» → «qué».
4. «lo que realmente **debía de hacer**» → «debía hacer».
5. «**Se acercó la fotografía**» → «Se acercó a la fotografía».
6. Fragment «**Porque si** su abuelo habia vivido…».
7. Fragment «**Y sobre todo, quién** era aquella mujer…».
8. «nunca habia estado**?.**» — punt després de l'interrogant.

Fora d'inventari, tampoc detectats: «las puertas **tenían
desaparecido**» → «habían desaparecido» i «vio **como** una mujer
mayor salía» → «cómo».

### Falsos positius (9 + 1 duplicada)

- **4 × `comilla_sin_cierre`** sobre cites «…» correctament tancades
  («…decir la verdad».», «…de esta manera».», «…demostrar la
  verdad».», «…para reconocerlo».»). És el fals positiu més greu:
  el text corregit automàtic insereix un «»» de més en llocs absurds
  («1968».», «verla».», «aquí»,», «equivocado»,»).
- «algún **registro** antiguo» → «registró» (substantiu marcat com a
  verb de tercera persona).
- «era **mentira, una mentira** enorme» marcat com a repetició per
  descuit; el text corregit **esborra «mentira, una»** i destrossa
  l'anàfora intencionada.
- «algunas historias **es** mejor dejarlas» → «son» (el subjecte és
  l'infinitiu; «es» és correcte).
- «antes, **sin embargo,** decidió» → suggeriment «; sin embargo,»
  (estil, no error).
- «**Finalmente** descubrió» → «Finalmente,» (LanguageTool, estil).
- Duplicada: «Dentro **habían** varias cartas» marcat dues vegades,
  pel motor local («había varias») i per LanguageTool («había»),
  perquè la deduplicació compara offset+longitud i les longituds
  difereixen.

### Text corregit automàtic (`texto_corregido`, `cambios: 21`)

- **Els encerts de LanguageTool NO s'apliquen** al text corregit:
  s'aplica abans d'afegir els avisos de LanguageTool, així que
  «penso», «apunto» ×2, «Habían solamente», «que problema», «Tu eres»,
  «observandola», «donde», «encontraras», etc. queden sense corregir
  al text retornat, tot i estar detectats a la llista.
- Sí que s'apliquen els falsos positius locals: «registro» →
  «registró», «es» → «son», els 4 «»» inserits i l'esborrat de
  «mentira, una».

## Conclusió honesta

La detecció combinada és raonable quan LanguageTool respon: **25 de
33 incidències de l'inventari (recall 76 %)**, amb LanguageTool
aportant-ne 23 i el motor local els «cómo» indirectes. El que no veu
cap dels dos és sobretot sintaxi («debía de hacer», «Se acercó la
fotografía», fragments) i accents contextuals difícils (dejo, quien,
que ocurrió). Hi ha tres problemes reals, per ordre:

1. **En fred, LanguageTool cau per timeout de 2 s** i la revisió es
   queda amb el 27 % de l'inventari (9/33, motor local sol, amb avís
   visible, això sí).
2. **El text corregit automàtic no aplica LanguageTool** i sí que
   aplica falsos positius que danyen el text (cometes inserides,
   paraules esborrades, «registró»).
3. Falsos positius locals: cometes «» llargues, «registro», repetició
   anafòrica i concordança amb infinitiu.

Producció no modificada en aquesta prova. Pendent decidir correccions
(timeout/fragmentació de LanguageTool, aplicar els seus encerts al text
corregit, regles locals de cometes/repetició/concordança) amb l'autor.
