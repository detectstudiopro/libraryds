# Repassada completa de les anàlisis reals — LibraryDS local (23/12/2026, nit)

Còpia local 4.2.0 (`~/workspace/libraryds-audit/`). **Producció no tocada, res
desplegat, res al Mac d'Albert.** Llibres de prova descarregats a `/tmp`
(2,5 MB en total) i esborrats en acabar; només queden les xifres d'aquest
informe. Flask/flask-cors instal·lats només en un temporal de `/tmp` perquè
el Python d'aquesta màquina no els tenia (sense això, 8 bateries ni
arrancaven); també esborrat.

Context: `docs/2026-12-22-PROVES-EPUB-REAL.md` (falsos accents, pretèrit 0,
escenes >500 %, títol repetit) i el desplegament 4.1.0 que ho va corregir.
Aquesta repassada comprova si allò aguanta amb textos variats i llibres
reals, i busca el mateix tipus de dada falsa a la resta d'anàlisis.

**Resum en una frase:** les correccions de la 4.1.0 aguanten (temps verbals,
escenes que sumen 100 %, mencions exactes, capítols editorials 126/126 al
Quixot); el problema gros que quedava era el **català**: el detector d'idioma
el confonia amb castellà, la correcció li exigia ¿¡ com si fos castellà, el
literari no veia la protagonista si portava article personal («la Marta») i
la traducció automàtica el detectava com a castellà. Tot això s'ha corregit
en local (vegeu §6). Queden dues dades falses importants **sense corregir
perquè viuen a `app.py`** (autoria IA i estadístiques), amb la correcció
proposada exacta a §7, pendent de l'OK d'Albert.

---

## 1. Inventari d'anàlisis i com s'executen sense servidor

| Anàlisi | Motor | Entrada per codi |
|---|---|---|
| Ortografia, accents, gramàtica, puntuació, repeticions | `backend/correccion.py` (+ `morfologia.py`, `sintaxis.py`, `capa_linguistica.py`; LanguageTool opcional si hi és) | `correccion.revisar(text, idioma=None)` |
| Editorial (6 capes: lingüística/temps, escenes, personatges, continuïtat, literària, auditoria, notes) | `backend/editorial_analisis.py` | `memoria_narrativa()`, `capa_literaria()`, `escenas_por_categoria()`, `analizar_linguistica()`; l'embolcall amb notes és `app.analizar_editorial()` |
| Literària (categories, duplicats, frases repetides, freqüències, noms, llegibilitat, riquesa) | `backend/literario_analisis.py` | `literario_analisis.analizar(text)` |
| Detecció d'autoria IA | `app.analysar_autoria()` (heurística local) | només via `app.py` |
| Estadístiques (paraules, oracions, paràgrafs, capítols, síl·labes, freqüents) | `app._estadisticas()` | només via `app.py` |
| Detecció d'idioma | **tres** detectors: `idiomas.detectar()`, `capa_linguistica.detectar_idioma()` (correcció), `traductor.detectar_idioma()` + heurística pròpia dins del literari | — |
| Traducció | `backend/traductor.py` (LLM / MyMemory extern / Argos local) | `validar_par()`, `resumen_motor()`, `comprobar_integridad()` sense xarxa |
| Qualitat manuscrit / criteris literaris / «No AI Slop» | `calidad_manuscrito.py`, `calidad_literaria.py`, `calidad_escritor.py`, `calidad_ia.py` | `analizar(caps)`, `revisar_criterios()`, `revisar_literario()` |
| Extracció de documents (epub/docx/odt/pptx/pdf) | `formatos_texto.py` | `texto_de_documento()` |
| Capes IA d'editorial/literari (contrast Step 5) | `ia_editorial()`, `ia_literaria()` | sense clau en local: `ia_disponible=False`, **no executades** |

Limitació de partida, igual que el 22/12: a la còpia local **falta
`backend/datos/`** (lèxic es/ca buit, `estado_lexico` = `ausente`, 0
paraules). Tot el que depèn del lèxic (ortografia de paraules desconegudes,
concordança determinant-nom, enumeracions) **no es pot verificar en local**;
la correcció ho avisa bé (`avisos: [lexico_ausente]`, ja no degrada en
silenci). En producció el lèxic hi és; cal portar-lo a la còpia o provar-ho
allà.

## 2. Bateries existents (resultats reals, abans → després de §6)

| Bateria | Abans | Després | Nota |
|---|---|---|---|
| `pruebas_v410_correccion` | 120/0 | **118/2** | Els 2 que fallen són l'expectativa antiga «el català també marca ¿¡» (§6.1): el test codifica la norma equivocada, cal actualitzar-lo |
| `pruebas_v410_editorial` | 52/0 | 52/0 | |
| `pruebas_v410_literario` | 34/0 | 34/0 | |
| `pruebas_v410_puntuacion` | 12/0 | 12/0 | |
| `pruebas_idiomas` | 31/3 | **32/2** | Els 2 restants són concordança/enumeració sense lèxic local |
| `pruebas_literario` | 18/1, 8 omeses | **19/0**, 8 omeses | «Vega» ja es detecta (§6.4). Omeses: falta el fixture `lds_doc20.txt` a la còpia |
| `pruebas_editorial` | 111/0, 3 omeses | 111/0, 3 omeses | |
| `pruebas_correccion` | 96/22 | 96/22 | VP 39 · **FP 0** · FN 12 · CI 13; els FN són ortografia/concordança/enumeració sense lèxic |
| `pruebas_formatos` | 28/0 | 28/0 | |
| `pruebas_calidad_literaria` | 45/0 | 45/0 | |
| `pruebas_calidad_manuscrito` | 33/0 | 33/0 | |
| `pruebas_calidad_ia` | 36/0 | 36/0 | |
| `pruebas_calidad_escritor` | 80/0 | 80/0 | |
| `pruebas_fiabilidad` | 23/2 | 23/2 | «texto con errores: se detectan — 1 errores»: sense lèxic només en troba 1 |
| `pruebas_traduccion` | 106 OK, 4 FALLO i després petada | (no reexecutada sencera) | Els 4 FALLO: `betacode` vendorizat **buit** a la còpia (`backend/terceros/betacode/` sense fitxers) i `pypdfium2` absent en aquest Python; la bateria peta a la secció 12c amb `ModuleNotFoundError: betacode` |

## 3. Textos sintètics variats (ca/es/en × novel·la, assaig, diàleg, poesia)

9 textos nets (3 idiomes × novel·la amb diàleg, assaig, poesia) i 3 amb
errors plantats coneguts, més novel·la curta de 2 capítols en ca i es,
assaig en anglès i poesia catalana amb totes les anàlisis.

**Textos nets — falsos positius de correcció:**

| | Abans | Després |
|---|---|---|
| es novel·la/assaig/poesia | 0, 0, 0 | 0, 0, 0 ✅ |
| ca novel·la | **3** (¿¡ exigits en català) | 0 ✅ |
| ca assaig / poesia | 0 / 0 (poesia detectada com a castellà per `capa_linguistica`, però sense marques) | 0 / 0 |
| en novel·la amb diàleg | **1** (coma davant de cometes de tancament) | 0 ✅ |
| en assaig / poesia | 0, 0 | 0, 0 ✅ |

**Errors plantats** (12 en castellà: ortografia ×2, tu/tú, haber impersonal,
dequeísmo, concordança, enumeració, ¿/¡ ×2, repetició, esta/está):
detectats **7/12**; els 5 que falten depenen del lèxic absent en local
(estava, hambbre, «los niño», enumeració) o de regla inexistent («el esta en
casa» sense accent no es marca; sí «estas→estás»). Cap suggerència dolenta.
En català plantat (hi havien, de que, els nen, enumeració…): **0 detectats**
— la cobertura catalana és només lèxica i, sense lèxic local, nul·la; ho
declara (`cobertura=lexico` + avís), però Albert ha de saber que avui la
correcció gramatical en català pràcticament no existeix. En anglès plantat:
1/6 (repetició); cobertura `ninguna` declarada, correcte.

**Idioma:** novel·la curta catalana (89 paraules): `idiomas` deia
**español 92,5 %**, el literari «espanol», el traductor «es»; només
`capa_linguistica` encertava. Després de §6: els quatre diuen català.
Assaig català llarg (~190 paraules): `idiomas` ja encertava (ca 75 %) però
el **traductor deia «es»**; ara «ca». Castellà equivalent: es 100 % abans i
després. Text curt castellà amb errors («Ha llegao tarde…»): ara es en tots
els detectors. Una sola frase: `idiomas` no afirma res (correcte, honest);
el traductor sí decideix i encerta en ca/es/en. Poesia catalana curta (46
paraules): `idiomas` diu es 100 % — text massa curt i amb paraules
compartides; queda com a limitació coneguda. Barreja es+ca a parts iguals:
63/37 (abans 93/7).

**Editorial sintètic:** diàleg mesurat exacte (text amb 10/32 paraules de
diàleg → 31,2 % ✅). Temps verbals sintètics es/ca/en: passat, present,
futur i condicional separats sense errors (en passat anglès 7 pretèrit + 1
imperfecte + 1 present per «was singing/read», raonable). Notes: coherència
temporal/espacial **8,0 per defecte** fins i tot en un text de 68 paraules;
diàleg/personatges/descripció també surten 7–8 sense gaire discriminació
(ja ho deia l'informe del 22/12; continua igual).

**Literari sintètic:** noms es ✅ (María/Pedro/Juan) però «Perdona» (imperatiu
a inici de diàleg) surt com a nom; ca: faltava **Marta** (7 mencions, la
protagonista) i sobrava «perdona» → ara Marta/Pere/Joan (+perdona). Anglès:
«Reading/However/Therefore/Moreover» com a noms → ara només «Come». En
textos molt curts, paraules amb **1 sola aparició** surten com a «frecuencia
especialmente alta» (estació ×1): el llindar relatiu no té mínim absolut.

**Autoria IA sintètica:** mateixa frase genèrica repetida 8 cops («Además, es
importante destacar que…») → **ambigu, IA 44 %** (no ho detecta com a IA;
«inicios repetidos» 0 perquè «Además» és iniciador comú). Text humà variat
en català → humano 96 % ✅.

**Qualitat:** manuscrit net es 0 troballes ✅; plantat (clixés, adverbis en
cadena, exclamacions, «dijo» ×5) 6 troballes de 6 tipus ✅. Però net en
català i en anglès donava 1 fals «repetición cercana» («va… va… va»,
«was/she») → corregit (§6.5), ara 0.

## 4. Llibres de domini públic (Project Gutenberg, cos sense capçalera PG)

| | *Lazarillo* (es, #320) | *A Christmas Carol*, Dickens (en, #46) | *Don Quijote*, Cervantes (es, #2000) — fatiga |
|---|---|---|---|
| Mida descarregada | 129 KB | 178 KB | 2,2 MB |
| Paraules: independent / app / literari | 20.096 / 20.096 / 20.096 ✅ | 28.849 / **29.253** / 28.857 | 383.633 / 383.637 / 383.717 |
| Oracions: independent ≈ / app / literari | ~700 / **542** / 711 | ~1.984 / **1.501** / 1.993 | ~9.712 / 9.456 / 9.865 |
| Capítols: real / app / editorial / literari | 7 tratados / 0 / 0 / 0 | 5 staves / 0 / 0 / 0 | 126 / **73** / **126 ✅** / **126 ✅** |
| Paràgrafs app vs blocs en blanc | 398 vs 363 | 875 vs 722 | 6.083 vs 5.334 |
| Idioma detectat | es 98,7 % ✅ | en 100 % ✅ | es 98,6 % ✅ |
| Editorial | 3,8 s · 128 escenes · nota 7,1 | 5,9 s · 158 escenes · nota 7,6 | **67,0 s** · 1.325 escenes · nota 7,6 |
| Literari | 0,9 s · llegib. 99,1 · riquesa 0,722 | llegib. **100** · riquesa 0,716 | 13,6 s · llegib. 95,7 · riquesa 0,706 |
| Autoria IA | ambigu (IA 37) | **ambigu (IA 39)** | **ambigu (IA 42)** |
| Correcció | 0,7 s · 55 marques | 1,7 s · 209 → **16** després de §6.2 | 33,4 s · 1.067 marques |
| Estadístiques | 0,03 s | 0,04 s | 0,5 s |
| Autoria (temps) | 0,2 s | 0,4 s | 22,4 s |

Què hi troba bé, contrastat amb recompte independent (`grep`/regex propi):

- **Mencions exactes**: Scrooge 361 = 361 ✅, Lázaro 26 = 26 ✅.
- **Escenes per categoria**: la principal suma **100,0 %** en tots dos
  llibres petits (la correcció de la 4.1.0 aguanta); «con marca» suma
  305 %/180 % però va declarat com a solapat, amb mètode escrit.
- **Temps verbals**: Lazarillo pretèrit 575 + imperfecte 611 + present 992
  (narració en passat amb present de diàleg, plausible); Dickens pretèrit
  2.270 dominant ✅. Res de pretèrit 0.
- **Personatges principals** correctes (Quijote/Sancho/Dulcinea/Rocinante;
  Scrooge/Marley/Cratchit).
- **Duplicats i frases repetides** reals i amb capítols reals (Quixot:
  «Barrabás te acompañe» ×4 al cap. LVII ✅).

Què hi falla (dades falses o enganyoses):

1. **Autoria IA marca Dickens i Cervantes com a «ambiguos»** (IA 39/42 %).
   Causa mesurada: el comptador de connectors compta **subcadenes**, i la
   llista inclou «y» d'una lletra: a Dickens compta 2.307 «connectors»
   (densitat 7,9/100) quan de connectors castellans de paraula sencera n'hi
   ha **0**; al Quixot 27.811 vs 20.812 reals. A més «inicios repetidos»
   surt 20.171 al Quixot, **més que les 9.456 oracions** del mateix informe
   (la segmentació interna compta 3.506 «frases» de narració a Dickens vs
   1.501 oracions de les estadístiques: dos recomptes incompatibles sense
   denominador). Viu a `app.py`: no corregit, proposta a §7.
2. **Llegibilitat Fernández-Huerta 95–100 «muy fácil»** per a Lazarillo,
   Dickens i Quixot, i 97–98 per a un assaig anglès i una novel·la catalana
   sintètics. La fórmula és castellana i el comptador de síl·labes per grup
   vocàlic subestima hiats (río/día/teatro/poeta/caos compten 1/1/2/2/1 en
   comptes de 2/2/3/3/2), cosa que infla l'índex ~10 punts. Aplicar-la a
   anglès/català sense avís és una dada enganyosa.
3. **Capítols**: l'editorial i el literari compten 126/126 al Quixot ✅,
   però les **estadístiques d'`app.py` diuen 73** (deduplica per número:
   la segona part trepitja la primera). I cap motor reconeix «Tratado
   Primero» (Lazarillo, 7) ni «Stave» (Dickens, 5): 0 capítols.
4. **Seccions que s'empassen el llibre**: el pròleg del Lazarillo «té»
   20.073 paraules (tot el llibre) i l'índex de Dickens 28.480; el recompte
   de paraules per secció és fals quan no hi ha capítols després.
5. **Paraules**: l'app parteix el català per les vocals greves i l'apòstrof
   (novel·la ca: app 93, independent 90, literari 89 — tres xifres per al
   mateix text) i l'anglès per l'apòstrof («don't» = 2; Dickens +404
   paraules vs independent). `palabras_frecuentes` publica duplicats
   («casa 2, casa 1, casa 1» perquè compta per caixa exacta i després passa
   a minúscula).
6. **Correcció en clàssics**: al Quixot, 1.067 marques; les primeres són
   falses o d'època («¡qué» proposat en subordinades, «Sólo»→«solo» ×197,
   coma subjecte-verbo ×115, concordança ×59). Al Lazarillo, «mas» (= però)
   → «más» ×12, suggerència dolenta si s'aplica. En text modern net no passa
   (FP 0 a la bateria), però amb ortografia antiga la correcció proposa
   canvis que empitjoren. Cal avís d'època o no aplicar en bloc.
7. **Categories literàries per llista**: «tío» com a col·loquialisme al
   Lazarillo (és tractament d'època), «venga» ×130 al Quixot (subjuntiu
   normal), «Ghost/Spirit/Christmas» com a noms propis a Dickens,
   «finalmente» com a nom al Lazarillo (corregit el de «finalmente», §6.4).
8. **Temps de fatiga**: Quixot sencer ≈ **136 s** sumant anàlisis
   (editorial 67 + correcció 33 + autoria 22 + literari 14). Per a una
   novel·la normal (~80.000 paraules, com la d'Albert) l'editorial ja era
   ~9 s; amb 384.000 es dispara de forma superlineal. Si algú puja un llibre
   molt llarg, l'editorial pot passar del minut: caldria avís o límit
   declarat, no espera muda.

## 5. Taula per anàlisi

| Anàlisi | Verificat ✅ | Falla ❌ / millora |
|---|---|---|
| Ortografia (es) | FP 0 a la bateria; net 0 | No verificable en local sense `datos/`; FN 12/51 casos |
| Accents/gramàtica (es) | tu/tú, haber, dequeísmo, estas ✅; indirecta ja no dispara en subordinades normals | «el esta» no es marca; en clàssics proposa canvis dolents (mas→más) |
| Puntuació | ¿¡ en castellà ✅; diàleg amb ratlla ✅ | Exigia ¿¡ en català ❌→corregit; 196 falsos a Dickens per coma+cometes ❌→corregit (queden 3) |
| Repeticions | Detecta duplicats reals | Marca anàfora/recurs («tal y tal», «dos en dos») com a descuit |
| Correcció ca | Ja no exigeix ¿¡; net 0 | Gramàtica catalana gairebé inexistent (0/6 plantats); només lèxic |
| Correcció en | Cobertura `ninguna` honesta; net 0 després de §6.2 | — |
| Editorial: ritme/diàleg | Diàleg exacte 31,2 %; ritme recalculat idèntic (22/12) | — |
| Editorial: temps verbals | Sintètics es/ca/en perfectes; llibres plausibles | — |
| Editorial: escenes | Principal suma 100 %; evidències amb marques | Acció 76 % al Lazarillo / 55 % a Dickens: categoria per defecte massa ampla |
| Editorial: personatges | Mencions exactes (361, 26) | «Perdona/Come» com a noms (literari); principals sense article personal ja corregit |
| Editorial: coherència/notes | Declara «orientativa» | 8,0 per defecte gairebé sempre; no detecta contradiccions reals (fiabilitat A–G sí que passa els casos sintètics) |
| Literari: freqüències/duplicats | Recomptes exactes, capítols reals, sense marques en massa | ×1 com a «frecuencia alta» en textos curts; categories per llista amb falsos d'època |
| Literari: llegibilitat/riquesa | MATTR correcte; FH aritmèticament correcte | FH inflat i aplicat a ca/en sense avís: 95–100 «muy fácil» en clàssics |
| Autoria IA | Text humà variat → humano; declara limitacions | Dickens/Cervantes «ambiguos»; connectors per subcadena; inicios > oracions; repetit genèric no detectat |
| Estadístiques | Paraules es exactes; capítols editorial/literari 126 | App: capítols 73, paraules ca/en partides, freqüents duplicades, oracions −25 % a Dickens |
| Idioma | es/en llargs ✅; ca ara ✅ en els 4 detectors | Poesia ca curta → es; tres detectors + heurística = criteris que poden divergir |
| Traducció | Detecció (ara ca ✅), validació de parells, integritat, degradació honesta | **Qualitat no verificada** (vegeu §8) |
| Qualitat manuscrit/literària | Net 0, plantat 6/6; bateries 33+45+80+36 en verd | Falsos ca/en per stopwords ❌→corregit; clixés de la llista no sempre disparen |
| Extracció formats | Bateria 28/0; epub sintètic sense `<title>`/índex (34/0) | No provat amb epub real nou aquesta nit (sí el 22/12) |
| Capes IA (editorial/literari/autoria 2a opinió) | Degraden amb avís clar sense clau | **No verificades** amb motor real |

## 6. Correccions aplicades en local (només fitxers d'anàlisi)

Còpia prèvia de tots els fitxers tocats a
`backup-20261223-nit-repassada/backend/`. **No s'ha tocat `app.py`,
`escritor.py` ni frontend.** Res desplegat: això és local i espera l'OK
d'Albert com la resta de la nit.

1. **`correccion.py` — ¿¡ només en castellà.** En català el signe
   d'obertura és opcional (normativa: només el de tancament; obertura com a
   molt en frases llargues). Abans: novel·la catalana neta 3 errors; després
   0. El castellà continua marcant (verificat). ⚠️ `pruebas_v410_correccion`
   té 2 expectatives que codifiquen la norma antiga: cal actualitzar el
   test, no revertir la correcció.
2. **`correccion.py` — coma davant de tancament de cita.** «"I do," said…»
   ja no proposa «, "». Dickens: espaciado 196 → 3; l'espaiat real
   («pan , huevos», «ven ,pronto») continua marcant.
3. **`idiomas.py` — detector.** Í/ó/ú deixen de ser «exclusius del
   castellà» (el català els usa: estació, camí, lluminós); fora «para/por»
   del perfil català; entren va/van/els/per/i (ca) i y/ha/han (es).
   Novel·la ca: español 92,5 % → **català 100 %**; castellà curt amb errors
   continua es; assaig es 100 %.
4. **`literario_analisis.py` — noms i idioma.** L'article personal ja no
   descarta el nom («la Marta» visible); es proven totes les aparicions
   inicials («Vega» detectada, bateria 18/1 → 19/0); funcionals
   (however/therefore/moreover/finalmente…) mai noms ni vocatius; marques
   catalanes (va/van/molt/demà/és/per) a l'heurística d'idioma pròpia.
5. **`calidad_manuscrito.py` — stopwords ca/en** i «va dir/said» al detector
   de «dijo» repetit. Textos nets ca/en: 1 fals → 0.
6. **`traductor.py` — fusió de perfils.** `_puntuar_perfiles` substituïa el
   perfil català complet pel mínim propi (puntuava 0): la traducció
   automàtica detectava tot el català com a castellà. Ara fusiona:
   novel·la i assaig catalans → ca; castellà i anglès intactes.
7. **`capa_linguistica.py` — perfils i tokenització.** ha/han al castellà,
   va/van/demà/llavors/després al català, i vocals greves+ç al regex de
   paraula. `pruebas_idiomas` 31/3 → 32/2.

Verificació després: 9 textos nets 0 falsos; bateries de §2; abans/després
mesurat amb el mateix script (ca correcció 3→0, ca idioma es→ca, noms
[pere,joan,perdona]→[marta,pere,joan,perdona], Vega ✗→✅, Dickens
espaciado 196→3, qualitat ca/en 1→0).

## 7. Correccions proposades NO aplicades (viuen a `app.py` o són decisió)

1. **Autoria IA (`app.analysar_autoria`)**: comptar connectors per paraula
   sencera (regex `\b`), treure «y» solta o comptar-la bé, afegir connectors
   ca/en o declarar que l'indicador és només castellà, i publicar
   «inicios repetidos» amb denominador (x de y frases de narració). Amb això
   Dickens passaria de densitat 7,9 a 0 i Cervantes de 7,2 a 5,4.
2. **Estadístiques (`app.py`)**: `detectar_capitulos` sense deduplicar per
   número (126, no 73); regex de paraules amb vocals greves/ç i apòstrof
   intern (ca/en); `palabras_frecuentes` comptant en minúscula;
   `_oraciones` acceptant tancament amb cometes («…?"»).
3. **Llegibilitat**: o fórmula per idioma (Flesch per a anglès; per a català
   declarar-la orientativa) o avís visible «mètrica castellana» quan el text
   no és castellà; comptador de síl·labes amb hiats (í/ú accentuades trenquen
   diftong).
4. **Capítols**: reconèixer «Tratado», «Stave», «Part/Parte» com a divisió, o
   dir «0 capítols numerats detectats» en comptes de 0 a seques; seccions
   (pròleg/índex) amb recompte de paraules només fins a la secció següent.
5. **Correcció en clàssics**: avís si el text sembla d'ortografia antiga, o
   no proposar «mas→más/sólo→solo» en bloc sense context.
6. **Editorial**: notes de coherència que discriminin o es declarin «sense
   dades» en textos curts; categoria «acción» menys per defecte.
7. **Literari**: mínim absolut (≥3) per a «frecuencia alta»; «perdona/come»
   imperatius a inici de diàleg no són noms.
8. **Rendiment**: editorial superlineal; amb >150.000 paraules, avís de
   temps o anàlisi per capítols.

## 8. Traducció: què està verificat i què no

- ✅ **Verificat sense xarxa**: detecció d'idioma (ara també català),
  validació de parells (es→ca acceptat; la→ca i es→ja amb motor gratuït
  rebutjats a l'instant amb motiu), límits del motor gratuït, comprovació
  d'integritat (buit/sense paràgrafs avisa; igual a l'original no avisa —
  millorable), degradació honesta d'Argos (libs absents i **models locals
  incomplets**: `modelos_argos/` només té metadades i sentencepiece d'en→ca,
  sense `model.bin`; el motor ho declara `pares: []`, no fingeix).
- ❌ **No verificat**: la qualitat de traducció de cap motor real. En local
  no hi ha clau LLM, Argos no té llibreries ni pesos (descarregar-los són
  desenes de MB per parell: no s'ha fet per espai), i MyMemory és extern —
  **no s'ha enviat cap text fora**, ni sintètic. La prova preparada del
  22/12 (`docs/2026-12-22-TRADUCCIO-PROVA-PREPARADA.md`, mostra es→ca amb
  referència manual) continua pendent d'executar en producció i que Albert
  la jutgi. Fins llavors, etiquetar la traducció com a «no provada» és
  l'única cosa honesta.

## 9. Pendents per decisió d'Albert

1. Actualitzar les 2 expectatives de `pruebas_v410_correccion` (¿¡ en
   català) i desplegar les correccions de §6, o deixar-les en local.
2. Autoritzar tocar `app.py` per a autoria IA i estadístiques (§7.1–7.2), o
   deixar-ho com a dada coneguda enganyosa.
3. Llegibilitat: fórmula per idioma, avís, o treure-la per a ca/en (§7.3).
4. Portar `backend/datos/` (lèxic) a la còpia local per poder verificar
   ortografia sense producció.
5. Executar en producció la prova de traducció es→ca preparada i jutjar-la;
   igualment les capes IA d'editorial/literari amb motor real.
6. Correcció gramatical en català: avui gairebé no existeix. Decidir si
   s'inverteix en regles catalanes (hi havien, de que, concordança) o es
   declara «només ortografia» a la interfície.
7. Fixture `lds_doc20.txt` i `betacode` vendorizat buit: completar la còpia
   perquè les bateries no ometin ni petin.
