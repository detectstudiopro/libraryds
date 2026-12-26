# Corpus de proves amb llibres reals de domini públic — 23/12/2026

Auditoria forense, bloc CORPUS. Tot en local a `~/workspace/libraryds-audit/`.
**No s'ha desplegat res ni s'ha tocat producció.** Còpia local `4.3.0` en
començar. Cada xifra d'aquest document ve d'una execució real sobre els
llibres descarregats; el que no s'ha mesurat es diu com a pendent.

## Mètode

- 16 llibres descarregats de veritat de Project Gutenberg, text pla, amb
  capçalera i peu de Gutenberg retirats. Català, castellà i anglès;
  novel·la, relat, poesia, teatre, assaig i reflexió/autoajuda clàssica.
  Autors diferents dels ja provats (sense Quixot/Bécquer/Dickens).
- Corpus conservat a `corpus-proves/` perquè és petit i permet repetir
  les proves: **3.227.675 bytes de text net, 3,2 MB en disc** amb el
  manifest (`corpus-proves/manifest.json`, amb URL i SHA de cada llibre).
- Es va intentar afegir assaig català (*El somni*, Bernat Metge, via
  Viquitexts), però les pàgines trobades eren de desambiguació amb
  extractes de 257 i 453 caràcters. No hi ha assaig català al corpus;
  sí assaig es/en i reflexió en.
- Dues passades completes sobre els 16 llibres: línia base abans de
  corregir i passada final després. Per llibre: idioma, gènere, seccions
  (`libro_completo`), assessor, anàlisi de text, correcció, editorial
  (`memoria_narrativa` + `capa_literaria`) i literària/llegibilitat.
- L'anàlisi de text va sobre el text complet si té ≤110.000 caràcters;
  si no, sobre un extracte de ~70.000 caràcters des del 12 % del llibre,
  alineat a paràgraf. La resta d'anàlisis van sobre el llibre sencer.
- Limitació de la còpia local: falta `backend/datos/` i el lèxic es/ca
  és absent; la correcció ho avisa amb `lexico_ausente`. L'ortografia de
  paraules desconegudes **no** s'ha pogut verificar en local.
- Ortografia històrica: Oller, Guimerà i Maragall són pre-Fabra; Valera,
  Calderón i Darío porten ortografia del seu segle. Una marca de
  correcció sobre aquests textos no és automàticament un error.
- Hi havia altres blocs editant el mateix arbre en paral·lel. Abans de
  cada edició es va comprovar el `mtime` i es van fer còpies a
  `backup-20261223-corpus/`. Les correccions de llegibilitat per idioma
  són d'un altre bloc; aquí només s'han provat.

## Llibres

| Llibre | Autor | Idioma | Gènere esperat | Gutenberg | Paraules |
|---|---|---|---|---|---|
| L'escanya-pobres | Narcís Oller | ca | novel·la | 72856 | 20.798 |
| La Mare-Balena | Víctor Català | ca | relat | 14816 | 23.339 |
| Enllà: Poesies | Joan Maragall | ca | poesia | 56866 | 5.721 |
| Jesús que torna | Àngel Guimerà | ca | teatre | 75809 | 26.486 |
| Pepita Jiménez | Juan Valera | es | novel·la epistolar | 17223 | 56.657 |
| Platero y yo | Juan Ramón Jiménez | es | prosa poètica | 39209 | 12.283 |
| Ariel | José Enrique Rodó | es | assaig | 22899 | 25.714 |
| Cuentos de amor de locura y de muerte | Horacio Quiroga | es | relats | 13507 | 49.907 |
| Azul... | Rubén Darío | es | poesia + relat | 52894 | 31.955 |
| Teatro selecto, tomo I | Calderón de la Barca | es | teatre + estudi crític | 54436 | 81.812 |
| Alice's Adventures in Wonderland | Lewis Carroll | en | infantil | 11 | 27.427 |
| The Importance of Being Earnest | Oscar Wilde | en | teatre | 844 | 21.041 |
| As a Man Thinketh | James Allen | en | autoajuda/reflexió | 4507 | 7.632 |
| Meditations | Marc Aureli (trad. Casaubon) | en | assaig/reflexió | 2680 | 71.982 |
| Songs of Innocence and of Experience | William Blake | en | poesia | 1934 | 5.638 |
| Dubliners | James Joyce | en | relats | 2814 | 69.240 |

Font de tots: `https://www.gutenberg.org/cache/epub/{id}/pg{id}.txt`
(URL exacta i SHA al manifest).

## Resultats abans → després

Gènere principal exacte: **7/16 → 12/16**. Els 4 restants tenen el
gènere esperat en segona posició (vegeu pendents). Avisos de l'assessor
en total: **395 → 83** a la passada final, i **72** després de les
últimes correccions reprovades llibre a llibre (Guimerà 5→0, Earnest
5→2, Calderón 20→15, Platero 3→2). Escenes editorials en total:
**3.128 → 955**.

| Llibre | Gènere base → final | Assessor base → final | Escenes base → final | Diàleg base → final | Llegibilitat base → final |
|---|---|---|---|---|---|
| Oller | novel·la → novel·la | 26 → 1 | 119 → 34 | 20 → 217 | 84,3 → 94,1 (es, fals) |
| La Mare-Balena | prosa poètica → novel·la | 23 → 4 | 181 → 54 | 4 → 6 | 82,8 → 76,5 ca |
| Maragall | poesia → poesia | 4 → 2 | 25 → 8 | 110 → 131 | 92,5 → 89,7 ca |
| Guimerà | poesia → teatre | 60 → 0 | 124 → 27 | 4 → 1.159 | 84,4 → 91,3 ca |
| Valera | prosa poètica → novel·la | 42 → 4 | 266 → 99 | 4 → 194 | 77,8 → 88,8 es |
| Platero | prosa poètica → poesia | 9 → 2 | 129 → 34 | 3 → 35 | 75,6 → 88,2 es |
| Ariel | assaig → assaig | 8 → 2 | 19 → 13 | 27 → 29 | 65,8 → 78,6 es |
| Quiroga | prosa poètica → relat | 82 → 4 | 554 → 149 | 6 → 755 | 68,3 → 81,1 es |
| Darío | teatre → poesia | 23 → 1 | 248 → 127 | 34 → 126 | 76,4 → 86,2 es |
| Calderón | teatre → teatre | 9 → 15* | 351 → 117 | 27 → 2.162 | 72,0 → 87,2 es |
| Alice | novel·la → novel·la (infantil 2a) | 7 → 4 | 168 → 47 | 715 → 718 | 100 → 79,8 en |
| Earnest | teatre → teatre | 13 → 2 | 171 → 40 | 0 → 889 | 90,4 → 75,8 en |
| Allen | prosa poètica → prosa poètica (autoajuda 2a) | 3 → 1 | 16 → 7 | 19 → 19 | 97,2 → 50,5 en |
| Meditations | novel·la → assaig | 30 → 13 | 129 → 35 | 68 → 71 | 100 → 64,5 en |
| Blake | poesia → poesia | 8 → 1 | 92 → 17 | 0 → 6 | 100 → 80,7 en |
| Dubliners | novel·la → relat | 48 → 13 | 536 → 147 | 1.009 → 1.010 | 100 → 76,4 en |

\* Calderón puja perquè abans l'assessor només analitzava 12.060 de
81.812 paraules (un fals índex s'empassava la resta); ara analitza el
llibre sencer i els avisos són sobretot parelles de noms de l'estudi
crític (Lope/Lopez, Fernando/Fernandez), que són persones diferents:
falsos positius reals, documentats com a pendent.

Cap excepció en cap anàlisi en cap llibre, ni a la base ni al final.
Temps pitjors a la base: correcció de Calderón 82,6 s i Dubliners
39,4 s sobre text complet; editorial de Dubliners 32,4 s; gènere de
Calderón 27,7 s. La resta, segons o pocs segons per llibre.

## Què era fals i què s'ha corregit

### Gènere (`backend/genero_documento.py`)

- Guimerà sortia poesia: parlants TitleCase amb dos punts, actes
  `## Acte primer` i acotacions `_..._` no es reconeixien. Ara teatre
  12,5 punts, confiança 0,91.
- Darío sortia teatre pels títols en majúscules (2,1 % de línies) i
  Maragall tenia teatre segon a 7,0 punts. Porta de densitat de
  parlants: teatre real Earnest 30 %, Calderón 13 %.
- Diàleg `--` sense espai (Quiroga, 747 línies) no comptava.
- La «i» catalana comptava com a primera persona anglesa «I»: a
  *La Mare-Balena*, 978 conjuncions donaven 46,6 primeres persones per
  mil. Primera persona ara per idioma.
- L'extensió convertia assaigs llargs en novel·la (Meditations) i els
  reculls llargs també (Dubliners, Quiroga). Senyal de passat per
  densitat, extensió només amb narrativa clara i senyal de recull de
  peces (≥8 títols independents, mida mitjana per peça raonable).
- Infantil fals a Darío per 2 mencions de drac/princesa en contes
  d'adults. Ara exigeix ≥3 mencions i ≥2 termes diferents.
- Regressió honesta: *Platero y yo* ha passat de prosa poètica exacta
  a poesia amb prosa poètica segona (6,17 vs 5,60). Frontera real entre
  els dos gèneres; queda com a pendent, no maquillat.

### Seccions (`backend/libro_completo.py`)

- Capítols `## I.` d'Oller no es detectaven (punt final). Ara 9
  capítols analitzables.
- «cap d'avall de la seva faixa» era un capítol 500 a *La Mare-Balena*
  (`cap` + `d` com a romà). `cap` només és abreviatura amb punt i els
  romans de capítol van en majúscula.
- Actes de teatre com a seccions: Guimerà ara té 3 actes analitzables.
- Un índex no pot empassar-se el llibre: a Alice, Allen, Quiroga i
  Dubliners tot el cos quedava dins «Contents/INDICE» i no s'analitzava
  (l'assessor deia «net» fals). Si l'índex és >25 % del llibre i no hi
  ha capítols, és cos mal etiquetat i s'analitza.
- Prosa que comença «contenido era...» (Darío, 6.178 paraules) o
  «contenido en cifra...» (Calderón, 69.732) era un fals índex. Una
  secció anomenada ha de ser encapçalament, no frase.
- «part one to another.» (Meditations) era una part; actes de l'índex
  d'Earnest eren capítols de 9 i 11 paraules. Tancats tots dos.

### Assessor (`backend/asesor_libro.py`)

Mostra revisada de la base: gairebé tots els avisos de noms eren falsos
(Allí/Allá, Tota/Tots, Deu/Dèu, Això/Aixo, Ella/Elià, Este/Ésta,
Padre/Padres, Cómo/Como, Todo/Tomo, Thought/Though, Queen/Queens,
Would/Wouldn...). Causes i correccions:

- La llista de no-noms portava accents però la comparació els treia:
  «allí» mai coincidia amb «alli». Comparació exacta primer i plegada
  després, amb excepcions de noms reals (Marc no és març, Abril, Rei,
  Rey, Mar, Sol...).
- La porta «ha d'aparèixer enmig de frase» estava anul·lada per un
  fallback. Restaurada.
- Paraula que surt ≥3 vegades en minúscula no és nom, llevat de
  personatge declarat per l'autor.
- Plurals, possessius anglesos (Gringoire/Gringoire's) i
  diminutius/augmentatius (Antoñona/Antoñita, Platero/Platerón) ja no
  són variants ortogràfiques.
- El diàleg `--` i les línies de parlant de teatre contaminaven la veu
  narrativa. Una salutació epistolar llarga («Querida Clara:...») no és
  parlant de teatre.
- Canvi intern de temps: un paràgraf en present històric envoltat de
  passat ja no avisa; només si el temps nou es manté.
- Teatre sense narrador: Guimerà rebia 5 avisos de veu pels diàlegs
  dels personatges. Un capítol amb ≥25 % de línies de parlant no té
  veu narrativa que canviï. Guimerà ara: **0 avisos**.
- El que queda és en gran part plausible: Groc/Groch (Oller),
  Pasqual/Pascual i Nieves/Nievas (*La Mare-Balena*), Cencias/Cintias
  i Genazahar/Genahazar (Valera), Paraná/Paranaí (Quiroga). Semblen
  variants reals o errors de l'edició, que és el que l'assessor ha de
  dir. Falsos que queden: Quédate/Quedarme i Linda/Lindo (Quiroga),
  Bunbury/Bunburyed i Rector/Rectory (Earnest), parelles de l'estudi
  crític de Calderón i part dels 13 de Dubliners i Meditations.

### Anàlisi de text (`backend/analisis_texto.py`)

- Personatges falsos Què, Més, Per, Ella, Ell, Qué, Por, And, You,
  They, Such, How: llista de no-noms ampliada i porta de paraula comuna
  en minúscula. Queden casos de vers/edició: Cantemos (Darío), Yes
  (Earnest), How/Ideal (Allen), Hay (Ariel).
- Narrador fals per diàleg: Oller, Guimerà, Earnest i Quiroga sortien
  primera persona pels diàlegs dels personatges. Ara es treu diàleg
  citat, amb guió (inclòs `--`) i de parlant de teatre; el teatre surt
  «no determinat» i un empat de pronoms (Oller 30/30) ja no és primera
  persona.
- Temes enganyosos per arrels ambigües: ca «sol» (sol, no solitud),
  «espera» (esperar), es «solo» (solamente), «poder» verb, anys/años,
  vell/viejo, nom/nombre. Retirades. Ànima/alma/esperit també: feien
  que *Pepita Jiménez* sortís «pensament» per davant d'«amor»; ara amor
  50, pensament 32.
- Nou tema ment/pensament en ca/es/en: Allen passa de «power and
  injustice» (49) a «mind and thought» (183); Ariel i Meditations
  surten pensament, com toca. Alice surt «mind and thought» 59 contra
  «time and memory» 53: límit conegut, el «think» d'Alice és constant.
- Recursos (comparació, repetició, exclamació, pregunta, anàfora,
  al·literació, símbol): deteccions plausibles com a candidats; no
  s'ha fet revisió manual completa de precisió i no s'afirma.

### Editorial (`backend/editorial_analisis.py`)

- Escenes inflades (Quiroga 554, Dubliners 536, Calderón 351): una
  marca temporal o espacial en qualsevol punt dels 400 caràcters
  següents tallava escena. Ara la marca ha d'obrir el paràgraf i cal
  un cos mínim de 200 paraules. Total 3.128 → 955. Encara probablement
  sobrecomptades en absolut (Quiroga 149 en 50k paraules); no s'ha
  pujat el mínim per no perdre escenes curtes reals. Pendent declarat.
- Diàleg gairebé invisible en formats reals (Earnest 0, Guimerà 4,
  Quiroga 6): ara `--`, parlants TitleCase amb dos punts (inclòs
  «Comte d'Orlof:») i parlants en majúscules repetits ≥3 vegades, amb
  numerals romans sols exclosos (Darío comptava II/III com a parlants).
- Personatges falsos Pues, Illustration, Vanse, Master/Power/Love:
  llista ampliada i porta de paraula comuna. Queden títols com a noms
  a la literària (Visió/Poesies a Maragall, Illustration a Darío).

### Correcció: soroll d'època i tipografia, no errors

No s'ha editat `correccion.py` en aquest bloc (altres blocs hi
treballaven). Mesura de la base: **4.395 marques en total, de les
quals 1.887 (42,9 %) són `suspensivos`**, és a dir, convertir `...` en
`…`: conversió tipogràfica, no error. Per llibre: *La Mare-Balena* 657
marques amb 508 suspensius; Quiroga 644 amb 424; Guimerà 472 amb 282.
La resta és en gran part ortografia històrica correcta a la seva època
(`sólo` a Valera 50 i Calderón 114, obertura d'interrogació absent al
teatre en vers de Calderón 337, apostrofació pre-Fabra a Guimerà 68) i
soroll tipogràfic anglès (`raya_inciso` 125 a Alice, espaiat 98 a
Earnest, espai després de `:` en `:--` a Allen i en una URL a
Maragall). Falsos clars moderns en mostra: `ca_pronom_sense_guio` a
«El gendre ho havia...» i «mar te canta», `ca_ser_estar` a «son dret».
Conclusió: el recompte brut de correcció **no** es pot presentar com a
nombre d'errors sense classificar per regla, època i gènere. Pendent
per al bloc de correcció.

### Literària i llegibilitat

A la base, Fernández-Huerta s'aplicava a tot: Alice, Meditations i
Blake sortien 100 «muy fácil» i Oller sortia castellà. Un altre bloc
ha creat `legibilidad.py` amb fórmula per idioma; provat aquí: anglès
amb Flesch (Alice 79,8; Allen 50,5; Meditations 64,5; Blake 80,7),
català amb Szigriszt-Pazos adaptada declarada (*La Mare-Balena* 76,5;
Maragall 89,7; Guimerà 91,3) i castellà amb Fernández-Huerta. Valors
raonables i fórmula etiquetada. Oller continua detectat com a castellà
i per tant amb fórmula castellana: és el fals d'idioma pendent.

### Idioma

Correcte a 15/16. **Oller (català pre-Fabra) surt castellà 89,5 %**,
i això arrossega gènere (confiança 0,74), literària i llegibilitat.
Pendent: detecció d'idioma amb ortografia històrica catalana.

## Bateries executades al final

- `pruebas_corpus.py` (nova, patrons sintètics del corpus): **14 OK, 0 fallos**
- `pruebas_genero_gancho.py`: **67 OK, 0 fallos**
- `pruebas_asesor_libro.py`: **59 proves correctes, 0 fallades**
- `pruebas_analisis_texto.py`: **47 OK, 0 fallos**
- `pruebas_v410_editorial.py`: **52 passades, 0 fallidas**
- `pruebas_libro_completo.py`: **91/91 proves correctes** (una fallada
  de numeració sola que hi havia a mitja nit, d'un altre bloc, ja està
  resolta a la passada final)
- `pruebas_editorial.py` no arrenca en aquest Python perquè importa
  `app.py` i falta Flask (`ModuleNotFoundError`). Limitació d'entorn,
  no de les correccions.

## Pendents declarats

1. Idioma d'Oller: català pre-Fabra detectat com a castellà.
2. Gènere: *Platero* poesia vs prosa poètica; *La Mare-Balena* novel·la
   curta vs relat; Alice novel·la vs infantil; Allen prosa poètica vs
   autoajuda. Tots quatre amb l'esperat segon i híbrid defensable.
3. Escenes editorials encara probablement sobrecomptades.
4. Correcció: classificar marques per regla/època/gènere abans de
   presentar cap recompte com a errors; falsos moderns citats.
5. Assessor: parelles falses en estudis crítics i noms de persona
   diferent amb arrel comuna (Calderón, Dubliners, Meditations).
6. Personatges de vers/edició (Cantemos, Yes, How) i títols com a noms
   a la literària (Visió, Poesies, Illustration).
7. Rendiment de correcció i editorial en llibres de 70–80k paraules
   (desenes de segons en local).
8. Sense assaig català al corpus; sense lèxic es/ca en local, l'ortografia
   de paraules desconegudes queda sense verificar.

Temporals de `/tmp` netejats en acabar. El corpus queda a
`corpus-proves/` (3,2 MB) amb el seu manifest per poder repetir-ho tot.
