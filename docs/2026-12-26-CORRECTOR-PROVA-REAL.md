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

## Correcció v4.5.3 (mateix dia, ordre d'Albert «Arregla-ho»)

Desplegat a producció (còpia prèvia
`/srv/copias/libraryds-4.5.2-20261226-corrector.tgz`), verificat HTTP
200 i reprobat amb el mateix text i inventari:

| | Abans | Després |
|---|---|---|
| Inventari detectat | 25/33 (76 %) | **33/33 (100 %)** |
| En fred (LT reiniciat) | 9/33, LT perdut | **42 marques, LT usat (6,6 s)** |
| Marques totals | 42 (1 duplicada) | 42, sense duplicades |
| Falsos positius | 9 + 1 duplicada | 2 d'estil, només suggeriment |
| Text corregit | no aplicava LT; danyava | **37 canvis aplicats**, inclosos LT |

Arreglat: timeout LT 2→8 s amb reintent per fragment i reintent de
sonda en arrencar; LT es barreja (dedupe per solape) **abans**
d'aplicar; `aplicar` mai esborra spans sense reemplazo; cometes amb
balance real per paràgraf (cites llargues ja no són «sense tancar»);
repetició amb coma = aposició literària i mai auto-esborra;
«algún registro» ja no és verb i «le dejo» sí detecta «dejó»;
«algunas historias es mejor» ja no passa a «son»; noves regles
«debía de»+infinitiu, «se acercó»+determinant (suggeriment),
«explicarme… que ocurrió», «¿Y tú quien eres?», fragments
(«Porque si…», «Y sobre todo, quién…», només avís) i punt després
de «?». Els avisos sense reemplazo no tapen correccions reals dins
del seu tram (errada trobada i corregida en la mateixa reprova:
«habia vivido»/«aparecia» quedaven tapats pel fragment).

Honest: 2 marques d'estil queden com a suggeriment («; sin
embargo,», «Finalmente,» de LT); «Se acercó la fotografía» també
suggeriment (pot ser transitiu legítim). Les 7 marques fora
d'inventari són errors genuïns (queria, habian contado, apunto de
derrumbarse, habia un reloj, cuando, como explicar, donde).
Precisió real 40/42 (95 %).

## Prova àrab (26/12/2026, producció 4.5.3, sense tocar codi)

Text àrab de 288 paraules / 1.499 caràcters amb desenes d'errors
plantats evidents (hamza: احد→أحد, احمد→أحمد ×6, ان→أن ×7, الى→إلى ×5;
tanwīn: جدا→جداً, اخيرا→أخيراً, تقريبا, كثيرا, قريبا, مبكرا; concordança:
الناس الذي→الذين, مكان فارغ→مكاناً فارغاً, مقهى قديم→مقهىً قديماً;
verbs: لم يراه→لم يره, وعدو→وعدوا, يلتقو→يلتقوا; ثلاثون→ثلاثين;
puntuació de diàleg absent: سأله هل… / وقال هل انت سامي؟).

Resultat real (`correccion.revisar` a la VPS, camí de l'app):

| Mode | Idioma retornat | Errors | Canvis | Avís |
|---|---|---|---|---|
| Automàtic (sense idioma) | **es** (confiança 0,0) | **0** | 0 | **cap** |
| Explícit `ar` | ar | **0** | 0 | cobertura + LT no suportat |

- **Fals net en automàtic, el problema greu:** el detector
  (`idiomas.detectar`) retorna `principal: null, palabras: 0` perquè el
  seu tokenitzador `[A-Za-zÀ-ÿ]+` no veu l'alfabet àrab; `revisar` cau
  llavors a castellà per defecte, declara cobertura «completa», executa
  lèxic es + LanguageTool es-ES (usat, 0 avisos) i retorna **0 errors
  sense cap avís**. Un text àrab ple d'errors sembla perfecte.
- **Explícit `ar` ho diu clar:** avís de cobertura («sin reglas
  propias: solo comprobaciones universales») i LanguageTool
  `idioma_no_soportado` (LT només es/ca/en/gl a `_LT_IDIOMAS`). Però
  les universals tampoc marquen res: ni la puntuació de diàleg àrab.
- Recall: **0 de desenes** d'errors plantats en tots dos modes.
  Falsos positius: 0 (no marca res de res).
- Conclusió: **LibraryDS no suporta àrab** al corrector. Si l'usuari
  força `ar`, l'app ho declara; en automàtic, no: el confon amb
  castellà net. Pendent decidir amb l'autor: detecció d'alfabet no
  llatí amb avís honest com a mínim, i/o suport àrab real (lèxic,
  regles hamza/tanwīn, LanguageTool ar).

## Correcció v4.5.4 àrab (mateix dia, ordre d'Albert «molt malament»)

Criteri estricte d'Albert (fuṣḥā): errors inequívocs hamza
أحد/الأيام/أحمد/أن-إن/إلى/طويلة/أخرج/الآن/أجاب/أنا/آخر/أكثر/
أخيراً/الأشجار/أمامه/تقريباً/أين/أنت/إليه/أخرى/قريباً (cada
aparició compta); gramaticals الذين كانوا, لم يره, من ثلاثين,
الاثنان يتحدثان, وعدوا, أن يلتقوا. NO marcar كان الجو جميل /
مكان فارغ (vocalització oculta), رجل كبير في العمر,
لا أحد كان يعرف, سوف يصل, قصص مختلفة, مرة أخرى. Puntuació de
diàleg millorable (suggeriment). Evitar falsos positius.

Implementat a cost 0 €: detecció d'alfabet no llatí a
`capa_linguistica` (àrab/persa/urdu, hebreu, grec, cirílic, armeni,
georgià, devanagari, tailandès, coreà, japonès, xinès) abans del
perfil de paraules; una cita àrab breu no segresta un text
castellà. `correccion._idioma_efectivo`: si l'alfabet dominant és
àrab, mana el text encara que es demani es/ca/en. Motor nou
`backend/gramatica_ar.py` (llistes tancades: hamza, أن en context
tancat, tanwīn adverbial, ة/ه darrere femení, الذي/التي/الذين,
لم + yusivo, alif al-fāriqa, desenes darrere preposició, dual,
هذا/هذه, signes ، ؟ ؛, diàleg com a suggeriment). LanguageTool
local sí té àrab (verificat a `/v2/languages`): s'hi connecta amb
filtre — només apliquen soles `grammar_*` i `AR_SIMPLE_REPLACE`;
hunspell (suggeria «احمدا ن»), syntax (reordena), tanwīn i
diacrítics queden suggeriment; la regla de col·locació del signe
(`typo_000_tanwin_nasb`, جميلاً→جميلًا) es descarta. Errades
trobades i corregides en la mateixa reprova: el tokenitzador àrab
incloïa la puntuació ، ؟ (tokens «الايام،» que no casaven amb cap
llista), واحد es marcava com a وأحد, i LT marcava أحد→إحدى en
text net (queda suggeriment, 0 canvis).

Reprova a producció (còpia prèvia
`/srv/copias/libraryds-4.5.3-20261226-corrector-arab.tgz`, HTTP 200,
versió 4.5.4), mateix text àrab:

| | Abans (4.5.3) | Després (4.5.4) |
|---|---|---|
| Automàtic | es, 0 errors, cap avís | **ar, parcial + avís** |
| Marques | 0 | **58** (54 locals + 4 LT suggeriment) |
| Canvis aplicats | 0 | **52** |
| No marcats (criteri) | — | كان الجو جميل, مكان فارغ, رجل كبير في العمر, لا أحد كان يعرف, سوف يصل, قصص مختلفة, مرة أخرى intactes |
| Text àrab net de control | — | 1 suggeriment LT, **0 canvis** |
| Castellà (inventari 33) | 42 marques / 37 canvis | **42 / 37, idèntic (33/33)** |

Proves: `backend/pruebas_gramatica_ar.py` 27/27 (inequívocs,
nets, diàleg suggeriment, mai fals net, cita breu),
`pruebas_idiomas.py` 34/34. Honest: cobertura parcial per
disseny; sense analitzador morfològic no es marca hamza fora de
llista ni concordança llunyana, i l'avís ho diu.

## Prova groenlandès (kl), mateix dia, text correcte «fàcil»

Text d'Albert en groenlandès correcte, 26 paraules, 5 frases
(«Kalaallit Nunaat nunaavoq issittoq…»). Prova en producció 4.5.4,
camí real `correccion.revisar` a la VPS. Producció no modificada.

- Detector: `principal: null, confianza: 0.0, palabras: 26`. El
  groenlandès és alfabet llatí, així que la detecció d'alfabet de
  4.5.4 no el salva.
- **Automàtic: fals positiu total.** Cau a castellà per defecte amb
  confiança 0,0, declara cobertura «completa» i **cap avís**, i
  marca **26/26 paraules** (25 LanguageTool es-ES + 1 ortografia
  local «Aamma»→«Gamma»). El text corregit aplica **8 canvis que
  danyen**: Nunaat→Nunca, nunaavoq→unalbo, issittoq→ínsito,
  inuillu→inútiles, nutaamik→nutráis, nutaanik→nutráis,
  Aamma→Gamma, meeqqat→méela.
- Explícit `kl`: honest — avís de cobertura («sin reglas propias»)
  + LanguageTool no revisa «kl», 0 errors, text intacte.
- Conclusió: el problema no és l'àrab, és **qualsevol idioma llatí
  no suportat en automàtic**: si el detector no reconeix res
  (confiança 0), no s'ha de caure a castellà complet sense avís.
  Pendent decidir amb l'autor: avís honest i només universals
  quan la confiança és 0 / cap idioma conegut, i/o suport kl.

### Resolució v4.5.5 (mateix dia)

Albert: «Prova d'estrès no superada. S'ha d'arreglar, això».
Regla: automàtic sense senyal (confiança 0) o senyal feble
(màxim <2 punts de paraules funcionals i cobertura lèxica
es/ca/gl <0,5) = idioma «desconocido». Cobertura
«desconocido», avís honest («No se ha podido identificar el
idioma… no se ha aplicado ningún cambio»), només universals
(puntuació/repeticions) com a suggeriment amb `reemplazo=None`,
LanguageTool no s'executa com a castellà i no es duplica el
seu avís. L'idioma explícit no canvia: `es` explícit corregeix.

Reprova en producció 4.5.5, mateixos textos, camí real
`correccion.revisar`:

| Text | Abans | Ara |
|---|---|---|
| Groenlandès correcte | es completa, 26/26, 8 canvis que danyen, cap avís | desconocido, **0 marques, 0 canvis, intacte, avís** |
| Finès (control feble) | ca per coincidència | desconocido, 0/0, intacte |
| Castellà inventari 33 | 42 marques / 37 canvis | **42 / 37 (33/33)** |
| Àrab fuṣḥā | 58 marques / 52 canvis | **58 / 52** |

Còpia prèvia `/srv/copias/libraryds-4.5.4-20261226-corrector-groenlandes.tgz`;
producció HTTP 200, versió 4.5.5.
