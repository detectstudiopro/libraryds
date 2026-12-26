# LibraryDS — L’ou complet

**Disseny exacte del manuscrit que reomple Escriptor i de l’assessor personal del llibre**  
Data: 22 de desembre de 2026  
Estat: disseny aprovat per començar la llesca 1 el 22 de desembre a les 22:13. Llesca 1 local construïda i provada; no desplegar res a producció sense el vistiplau d’Albert.

## 1. La promesa

> Carregues el manuscrit i LibraryDS et reomple l’univers, et revisa tot el llibre i t’ajuda a deixar-lo rodó en català, castellà o anglès.

L’autor no torna a introduir a mà el que el llibre ja diu. Obre Escriptor i hi troba:

- gènere, subgènere i estil detectats;
- personatges amb descripció, personalitat, motivacions, objectius i evolució;
- relacions i com canvien;
- llocs, objectes i documentació;
- parts, capítols i escenes;
- cronologia i estat de cada personatge en cada moment;
- incoherències i punts febles ordenats per importància;
- correcció exacta proposada, on va i què passa si s’aplica;
- correcció lingüística, anàlisi editorial i literària, orientació sobre si sona a IA i traducció, tot connectat amb el mateix llibre;
- ajuda per reescriure capítols o escenes encallats i provar paràgrafs o punts de vista;
- vista de lectura en paper i EPUB/KDP, portada i peces com pròleg, carta de l’autor, dedicatòria, agraïments i sinopsi.

No és un informe mort. És un univers viu: si l’autor accepta una correcció o modifica un capítol, LibraryDS actualitza les fitxes afectades i torna a comprovar només el que cal.

**Tot el que LibraryDS reompli és modificable.** L’autor pot corregir, esborrar, fusionar o dividir personatges, llocs, objectes, relacions, escenes i classificacions. Quan ho toca, passa a ser dada manual protegida: una reanàlisi posterior pot proposar un canvi, però no tornar-ho a deixar com estava sense permís.

## 2. L’ou: rovell, clara i closca

### Rovell — el valor

El nucli diferencial:

1. **Reomplir Escriptor des del manuscrit.**
2. **Assessor personal amb proves i correccions aplicables.**
3. **Tota la cadena en un sol lloc:** continuïtat, correcció, editorial, literari, so d’IA i traducció.
4. **Català, castellà i anglès de debò**, no una interfície traduïda amb anàlisi anglesa disfressada.

### Clara — el que sosté el rovell

- Model de dades amb procedència i proves.
- Extracció per capítols i consolidació de tot el llibre.
- Resolució d’àlies i entitats duplicades.
- Estat dels personatges i relacions capítol a capítol.
- Safata de propostes: acceptar, editar, rebutjar o marcar com a intencionat.
- Treball asíncron amb progrés real, pausa, represa i resultats parcials.
- Reanàlisi incremental quan canvia un capítol.

### Closca — el que impedeix que es trenqui

- Cap dada sense prova.
- Cap sobrescriptura silenciosa del que l’autor ha escrit a mà.
- Cap progrés fals.
- Cap enviament extern sense saber quin proveïdor rep què.
- Mode privat total respectat al servidor.
- Còpia prèvia i reversió abans d’aplicar canvis.
- Proves amb textos variats en català, castellà i anglès, no només amb els llibres d’Albert.

## 3. Flux exacte per a l’autor

### 3.1 Entrada

A Escriptor, en crear o obrir un llibre, dues opcions clares:

- **Començar de zero** — com ara.
- **Carregar un manuscrit i reomplir-ho tot** — nou.

Formats inicials: DOCX, EPUB, PDF amb text, ODT, TXT i Markdown. Si el PDF és escanejat, s’ofereix OCR abans de continuar i s’avisa de la qualitat.

### 3.2 Revisió prèvia, abans d’analitzar

LibraryDS mostra una sola pantalla de confirmació:

- títol detectat;
- idioma detectat: català, castellà o anglès, amb selector manual;
- paraules, capítols i parts detectades;
- imatges o contingut no textual que no podrà llegir;
- si el llibre és nou/buit o si ja té fitxes manuals;
- mode d’anàlisi:
  - **Privat local:** només regles i motors locals; abast limitat i dit clarament.
  - **Anàlisi completa:** proveïdor extern concret, què s’envia, estimació de temps/cost i sostre màxim.
- botó **Analitza i reomple**.

Cap anàlisi completa comença sense aquesta confirmació. Si el mode privat total està actiu, l’opció externa queda bloquejada al servidor, no només amagada a la interfície.

### 3.3 Progrés real

La pantalla mostra feina feta, no una barra decorativa:

- capítols llegits: `12/30`;
- escenes detectades;
- personatges i llocs trobats fins ara;
- incoherències confirmades fins ara;
- fase actual: estructura, extracció, consolidació, continuïtat, correcció, editorial/literari;
- errors per capítol i possibilitat de reintentar només aquell capítol;
- botons **Pausa**, **Continua** i **Atura i conserva el parcial**.

Si un proveïdor falla, no es simula que tot ha anat bé. Es conserva el parcial, es diu quin capítol falta i es pot reprendre.

### 3.4 Resultat

En acabar, Escriptor s’obre ja reomplert. A dalt, un resum curt:

- gènere i estil;
- X personatges, X llocs, X objectes, X escenes i X relacions;
- X incoherències crítiques, X moderades i X menors;
- X correccions lingüístiques;
- X decisions que només pot prendre l’autor.

Després, una **llista de feina ordenada**, no cinquanta panells desconnectats.

## 4. Què reomple exactament

### 4.1 Llibre

- Títol, idioma principal i idiomes secundaris.
- Gènere, subgènere, públic probable i to.
- Veu narrativa, persona, temps verbal dominant i punt de vista per capítol i escena: primera persona, tercera limitada, narrador omniscient, narrador testimoni, etc.
- Canvis de persona, punt de vista o temps verbal, amb el motiu probable: flashback, somni, carta, canvi de narrador, escena paral·lela o possible error.
- Temes, motius recurrents i promesa narrativa.
- Estructura: parts, capítols, escenes, girs i fils oberts/tancats.

Cada classificació porta confiança i proves. Si el gènere és dubtós, es presenten les dues opcions, no una certesa falsa.

### 4.2 Personatges

Fitxa existent ampliada amb procedència:

- nom canònic, àlies, diminutius i variants;
- edat o edats segons el moment;
- trets físics i manera de vestir quan el text ho diu;
- personalitat, motivacions, objectius, pors i contradiccions;
- veu i manera de parlar;
- primera aparició i presència per capítol;
- relacions i evolució de cada relació;
- què sap, què ignora i què descobreix en cada moment;
- estat físic/emocional per capítol;
- arc i evolució amb proves.

Exemple: si el manuscrit diu que l’Andrea té 19 anys, és esportista, extrovertida i s’enamora del Marc i de la Clara, això entra a la seva fitxa amb els capítols i fragments que ho sostenen. Si una característica només s’insinua, queda marcada com a **inferència per confirmar**, no com a fet.

Els atributs sensibles —orientació, salut, religió, origen o similars— només es registren si el text els fa rellevants i amb prova. Mai per estereotip.

### 4.3 Llocs i objectes

- Nom canònic i variants.
- Descripció, funció narrativa i rellevància.
- Qui hi és, quan hi passa cada escena i com canvia el lloc.
- Objectes importants, propietari, ubicació i recorregut.
- Regles del món quan el text les estableix.

### 4.4 Escenes

Cada capítol queda dividit en escenes amb:

- títol curt generat o extret;
- objectiu narratiu;
- resum;
- personatges presents i esmentats;
- lloc i moment;
- conflicte, gir i conseqüència;
- fils que obre, avança o tanca;
- proves: inici i final exactes dins del capítol.

Les escenes s’escriuen a l’estructura actual d’Escriptor (`titulo`, `objetivo`, `resumen`, `personajes`, `lugares`, `eventos`), ampliada amb identificadors i proves.

### 4.5 Cronologia

- Ordre de lectura i ordre real dels fets, separats.
- Dates, edats, durades, viatges i embarassos o processos amb compte enrere quan el text dona dades.
- Flashbacks i salts temporals marcats.
- Si el text diu «fa tres anys» sense data absoluta, es guarda com a relació temporal. No s’inventa una data.

### 4.6 Relacions

- Tipus de relació i direcció quan no és simètrica.
- Estat inicial, canvis per capítol i estat final.
- Secrets: qui sap què de qui.
- Conflictes, dependències i aliances.

## 5. L’assessor personal

### 5.1 Tipus d’avís

1. **Continuïtat:** edats, dates, llocs, objectes, trets físics, coneixement, presència i regles del món.
2. **Estructura:** fils oberts, promeses sense resposta, escenes duplicades, girs sense preparació i finals que no tanquen.
3. **Personatges:** arcs plans, motivacions que canvien sense causa, veus iguals, personatges que desapareixen.
4. **Veu, punt de vista i temps:** canvis de primera a tercera persona, omniscient a limitat, present a passat o passat a present. Si el canvi és un flashback, somni, carta o canvi de narrador reconeixible, es classifica com a recurs narratiu i s’explica per què no és incorrecte. Només s’avisa com a possible error si no hi ha senyal ni motiu i trenca la lectura.
5. **Estil i literatura:** repeticions, explicació després de mostrar, registre irregular, metàfores mortes, ritme i densitat.
6. **Editorial:** gènere, públic, extensió, comparables interns, punts forts i febles.
7. **Llengua:** ortografia, gramàtica, puntuació, tipografia i coherència de noms.
8. **So d’IA:** orientació per fragments, mai una acusació ni una prova d’autoria.
9. **Forats del document:** imatges amb text, missatges, cartes o documents que l’anàlisi no ha pogut llegir.

### 5.2 Format de cada avís

Cada avís ha de tenir:

- severitat: crítica, moderada o menor;
- categoria;
- què passa, en una frase clara;
- per què importa per al lector;
- proves enfrontades: capítol i fragment exacte;
- si sembla error, misteri intencionat o convenció del gènere;
- correcció proposada;
- on va exactament;
- efecte secundari possible;
- accions: **Aplica**, **Edita**, **Rebutja**, **És intencionat**.

Tipus de correcció:

- inserir una frase entre dues àncores exactes;
- substituir una frase o bloc;
- esborrar una duplicació;
- moure un fragment;
- canviar un nom, data, edat o dada;
- afegir una transició curta;
- convertir una imatge amb text en text del cos;
- no tocar res i registrar la intenció de l’autor.

L’assessor no moralitza. Explica la conseqüència narrativa una vegada, proposa la correcció mínima i accepta la decisió de l’autor.

### 5.3 Aplicar una correcció

Abans d’aplicar:

- es crea versió del capítol;
- es mostra diferència abans/després;
- es comprova que l’àncora encara existeix exactament;
- si el text ha canviat, no s’aplica a cegues: es demana revisió.

Després d’aplicar:

- l’avís queda resolt;
- es reanalitzen el capítol i les entitats/afectacions relacionades;
- si la correcció crea una nova incoherència, apareix com a avís nou;
- es pot desfer.

### 5.4 Ajuda creativa sense escriure la novel·la sencera

LibraryDS no escriu el llibre per l’autor, però sí que l’ajuda quan s’encalla:

- reescriure un capítol o escena encallats;
- proposar paràgrafs alternatius;
- proposar una escena nova, una transició o un final d’escena;
- provar el mateix moment des d’un altre punt de vista;
- canviar persona o temps verbal per comparar l’efecte;
- obrir o tancar un capítol amb més força;
- convertir explicació en acció o diàleg;
- donar dues o tres variants amb avantatges i riscos de cadascuna.

Regles:

- conserva veu, fets, noms, cronologia i decisions intencionades;
- no inventa fets nous sense marcar-los com a proposta;
- mostra diferència amb l’original;
- l’autor accepta, edita o rebutja;
- res no entra al manuscrit sense aprovació;
- queda registrat quin fragment és proposta acceptada, per si l’autor vol revisar-lo o declarar-ho.

## 6. Model de dades

Es reutilitza l’estructura actual d’Escriptor. No es crea una app paral·lela.

### 6.1 Existents que es mantenen

- Llibres.
- Elements: `personaje`, `lugar`, `objeto`, `evento`, `documentacion`.
- Fitxes estructurades de `fichas.py`.
- Relacions.
- Parts, capítols, escenes, notes, versions i documents.
- Mode privat, auditoria, còpies, exportació i esborrat.

### 6.2 Nous registres

1. **Importació:** fitxer, empremta, format, idioma, estat, progrés, errors i proveïdor autoritzat.
2. **Prova:** llibre, capítol, posició inicial/final, fragment curt i empremta del fragment.
3. **Afirmació:** entitat, camp, valor, tipus (`explícita`, `inferida`, `incerta`, `intencionada`), confiança, proves i estat de revisió.
4. **Proposta:** canvi a fitxa, escena, relació o manuscrit; origen; estat (`pendent`, `acceptada`, `editada`, `rebutjada`, `intencionada`).
5. **Avís:** categoria, severitat, proves, explicació, correcció i resolució.
6. **Execució d’anàlisi:** versió del motor, idioma, capítols processats, proveïdor/model, temps, cost estimat/real i errors. Mai contingut del manuscrit als registres.

### 6.3 Procedència

Cada camp reomplert guarda:

- origen: `manual`, `importat`, `acceptat`, `editat`;
- confiança;
- proves;
- data i execució que el va crear;
- si l’autor l’ha confirmat.

Regla d’or: **el manual mana**. Una reanàlisi pot proposar un canvi sobre una fitxa manual, però no sobrescriure-la.

### 6.4 Acceptació automàtica

Recomanació inicial:

- Llibre nou i buit: les afirmacions explícites d’alta confiança es reomplen automàticament, però queden marcades i reversibles.
- Inferències, àlies dubtosos, fusions d’entitats i atributs sensibles van a la safata de propostes.
- Llibre amb contingut manual: tot va com a proposta; res no se sobrescriu.
- Correccions al manuscrit: mai automàtiques. Sempre les aprova l’autor.

## 7. Motor d’anàlisi

### 7.1 Fases

1. **Extracció documental:** text, estructura, capítols, imatges no llegides i metadades.
2. **Normalització:** paràgrafs, diàlegs, títols, índex i material preliminar separats del cos.
3. **Anàlisi local determinista:** recompte, noms recurrents, dates, edats, repeticions, puntuació i correcció lingüística.
4. **Extracció semàntica per capítol:** escenes, entitats, relacions, estats i afirmacions amb proves.
5. **Consolidació:** àlies, duplicats, evolució, cronologia i fils de tot el llibre.
6. **Continuïtat i assessor:** enfrontar afirmacions i detectar incoherències.
7. **Editorial/literari/so d’IA:** connectar els motors actuals amb el mateix model de llibre.
8. **Traducció:** glossari de noms i termes, traducció per blocs, revisió de coherència i comparació amb l’original.

### 7.2 Fragmentació

- Un capítol és la unitat principal.
- Capítols molt llargs es divideixen per escenes o blocs amb solapament controlat.
- Cada bloc porta identificadors estables i posicions al text original.
- La consolidació no torna a enviar tot el llibre si pot treballar amb afirmacions i proves ja extretes.
- Els resultats es desen per capítol: una fallada no obliga a repetir tot.

### 7.3 Validació de sortida

Cap resposta del model entra directament a Escriptor. Abans:

- esquema JSON estricte;
- identificadors i tipus vàlids;
- proves comprovades contra el text: el fragment ha d’existir;
- noms propis sense traduir ni catalanitzar;
- confiança dins de rang;
- duplicats i àlies revisats;
- afirmacions sense prova rebutjades o degradades a incertes.

### 7.4 Proveïdors

L’endpoint actual d’IA d’Escriptor és per a consultes curtes i no serveix per a un llibre sencer. Cal un treball asíncron separat.

Regles:

- cadena de proveïdors configurable;
- canvi de proveïdor només dins de la mateixa classe de privacitat autoritzada;
- estimació prèvia de blocs, temps i cost;
- sostre aprovat per l’autor;
- aturada i represa si s’arriba al sostre;
- registre de proveïdor/model/temps/cost, sense text;
- si no hi ha motor, es diu. No s’inventa una anàlisi.

## 8. Català, castellà i anglès

La paritat no és només traduir botons. Per a cada idioma cal:

- interfície completa;
- detecció i selector manual;
- regles de correcció i puntuació;
- diàlegs i tipografia propis;
- prompts i exemples propis;
- noms de persona i lloc sense traduir;
- anàlisi editorial i literària amb criteris de l’idioma;
- proves pròpies.

Detalls:

- **Català:** variants general, valenciana i balear quan la correcció ho permeti; punt volat, pronoms febles, diacrítics i castellanismes.
- **Castellà:** variants peninsular i americanes; `¿`, `¡`, diàlegs amb guió i accentuació.
- **Anglès:** variants britànica i americana; cometes, diàlegs i ortografia propis.

Traducció entre els tres idiomes amb glossari persistent de noms, llocs, objectes i termes del món. La traducció no canvia els noms propis ni les decisions registrades com a intencionades.

## 9. Privacitat i seguretat

- Aïllament per propietari i llibre en totes les rutes.
- Mode privat total: cap sortida externa, comprovat al servidor.
- Abans d’una anàlisi externa: proveïdor, model, què s’envia i sostre.
- Enviar només els blocs necessaris; no enviar metadades ni altres llibres.
- No afirmar «no entrena amb el teu text» si les condicions del proveïdor no ho garanteixen.
- Registres sense manuscrit, claus ni fragments llargs.
- Exportació completa de l’univers, proves, propostes i decisions.
- Esborrat complet d’importacions, proves, afirmacions, avisos i fitxers.
- Còpia prèvia abans d’importar sobre un llibre existent i abans d’aplicar correccions.
- Permisos de fitxer restrictius i rutes que mai serveixin registres interns.

## 10. Interfície

Sense crear un quart univers. Es mantenen **Llibre**, **Manuscrit** i **Assistent**.

- Botó d’importació en crear/obrir llibre.
- A **Assistent > Anàlisi**: resum, safata de propostes i llista de feina.
- A **Assistent > Continuïtat**: incoherències amb proves enfrontades.
- A cada fitxa: valor, origen, confiança i botó **Veure proves**.
- A cada escena: personatges, lloc, objectiu, resum i fragment d’origen.
- A cada avís: aplicar, editar, rebutjar o marcar intencionat.
- Indicadors d’estat honestos: pendent, analitzant, parcial, error, acabat.

Mòbil i ordinador han de poder revisar propostes sense taules desbordades ni botons amagats.

### 10.1 Vista de lectura i previsualització KDP

Una vista neta per llegir el llibre com a lector, sense panells d’anàlisi:

- **Paper:** mida de pàgina, marges, sagnia, cos i interlineat, capçaleres, numeració, salts de capítol i pàgines en blanc.
- **EPUB/KDP:** flux de text, mida adaptable, índex navegable, enllaços, imatges, notes i comportament en pantalla petita i gran.
- **Comparació:** mateix capítol en paper i EPUB, costat a costat a l’ordinador i alternable al mòbil.
- **Avisos de maquetació:** imatges que es mouen o parteixen frases, títols orfes, línies vídues/òrfenes, índex desajustat, text que només existeix en imatge i caràcters que poden fallar.

La previsualització ha de dir què és fidel i què és aproximació. No prometre que KDP ho deixarà idèntic si no s’ha comprovat amb l’eina o fitxer real de KDP.

### 10.2 Creació de portada

- Propostes de portada a partir de gènere, to, temes i públic, no només una imatge bonica.
- Variants: fotogràfica, il·lustrada, tipogràfica i minimalista.
- Títol, subtítol i nom d’autor editables.
- Contraportada i llom per a paper quan calgui, amb sinopsi i codi de barres/ISBN si l’autor el dona.
- Mides i resolució per a EPUB/KDP i paper, zona segura i prova en miniatura.
- Comprovació de llegibilitat: títol visible petit, contrast, noms correctes i cap personatge etiquetat com un altre.
- Drets i procedència de cada imatge registrats; cap recurs sense llicència clara entra com a portada final.

### 10.3 Pròlegs, carta i peces de llibre

Propostes editables, mai imposades:

- pròleg de l’autor;
- pròleg d’una altra veu, si l’autor el demana;
- carta de l’autor als lectors;
- nota de l’autor;
- dedicatòria;
- agraïments;
- sinopsi curta i llarga;
- text de contraportada;
- biografia breu de l’autor;
- epíleg o nota sobre la continuació, quan correspongui.

Cada peça indica to, extensió i què revela o no revela. L’autor pot demanar variants, editar-les o descartar-les. Si una peça fa afirmacions sobre fets del llibre, es comprova contra l’univers reomplert.

## 11. Construcció per llesques

### Llesca 1 — Prova de l’ou

Objectiu: demostrar que no inventa.

- Importar un capítol o text curt.
- Detectar idioma i estructura.
- Proposar personatges, llocs i escenes amb proves.
- Acceptar/rebutjar propostes.
- Proves en català, castellà i anglès.

No es passa a tot el llibre si aquesta llesca inventa dades.

### Llesca 2 — Llibre sencer reomplert

- Importació completa per capítols.
- Consolidació d’àlies i entitats.
- Fitxes, relacions, escenes i cronologia.
- Progrés, pausa, represa i parcials.
- Prova amb *El vuelo* i amb un text real en català i un en anglès.

### Llesca 3 — Assessor i ajuda creativa

- Incoherències amb proves enfrontades.
- Veu, punt de vista i temps verbal, distingint flashback/recurs d’error.
- Correccions exactes aplicables.
- Reescriptura de capítols/escenes encallats i variants de paràgraf o punt de vista.
- Decisions intencionades persistents.
- Reanàlisi després d’aplicar.

### Llesca 4 — Cadena completa

- Correcció, editorial, literari i so d’IA dins la mateixa llista de feina.
- Traducció ca/es/en amb glossari.
- Continuïtat entre volums d’una sèrie.
- Imatges amb text detectades i proposta de conversió a text.
- Vista de lectura paper/EPUB/KDP.
- Portada, contraportada i llom.
- Pròlegs, carta de l’autor, dedicatòria, agraïments, sinopsi i biografia.

## 12. Proves d’acceptació

No es dirà «fet» fins que passi això:

1. **Veritat:** cap afirmació explícita sense prova localitzable.
2. **Àlies:** Andrea/Andy o Marc/Marquitos no es fusionen sense prova o confirmació.
3. **Evolució:** una relació que canvia no queda com una foto fixa.
4. **Cronologia:** dates i edats plantades com a errors es detecten; misteris intencionats no es tornen a avisar.
5. **Veu i temps:** un flashback en passat dins d’una narració en present es reconeix com a recurs; un canvi present→passat sense senyal ni motiu s’avisa amb proves.
6. **Idiomes:** mateix flux complet en català, castellà i anglès, amb textos diferents i no traduïts a mà per fer trampes.
7. **Gèneres:** novel·la, relat, assaig i no-ficció no reben la mateixa plantilla forçada.
8. **Document real:** DOCX i EPUB reals, amb índex, pròleg, imatges i capítols irregulars.
9. **Modificabilitat:** l’autor canvia una fitxa reomplerta i una reanàlisi no la desfà.
10. **Ajuda creativa:** una reescriptura conserva fets i veu, mostra diferències i no entra sense aprovació.
11. **Publicació:** vista paper i EPUB/KDP detecta imatges mogudes, índex trencat i text només en imatge; portada llegible en miniatura i amb drets registrats.
12. **Fallades:** proveïdor caigut, capítol buit, text massa llarg i importació interrompuda deixen parcial honest i represa.
13. **Privacitat:** mode privat bloqueja sortides; un usuari no veu llibres ni proves d’un altre.
14. **No regressió:** Escriptor manual, correcció, editorial, literari i traducció actuals continuen funcionant.

Mètriques que importen:

- afirmacions falses trobades en revisió humana;
- incoherències reals detectades i falsos avisos;
- propostes acceptades, editades i rebutjades;
- temps estalviat a l’autor;
- capítols completats sense error.

Res de puntuacions boniques sense definició.

## 13. Decisions per defecte

Si Albert no diu el contrari, construïm així:

1. Llibre nou: reompliment automàtic només d’afirmacions explícites d’alta confiança, sempre modificable per l’autor.
2. Llibre existent: tot com a proposta.
3. Anàlisi completa externa: confirmació per llibre, amb proveïdor i sostre visibles.
4. Mode privat: només local i amb abast explicat.
5. Correccions al manuscrit: mai automàtiques.
6. Primera construcció: local, una llesca petita, sense tocar producció.

## 14. Fora d’abast inicial

- Escriure la novel·la sencera per l’autor. Sí que entren reescriptures de capítols/escenes encallats i propostes de paràgrafs, escenes i punts de vista.
- Prometre que un detector sap qui ha escrit un text.
- Publicar automàticament a KDP sense revisió de l’autor. Sí que entren vista prèvia paper/EPUB/KDP, portada i peces de llibre.
- Col·laboració multiusuari en temps real.
- Afirmar exclusivitat mundial sense una cerca de mercat actualitzada i comprovable.

## 15. Següent pas

La **Llesca 1 local** està construïda i provada (vegeu `2026-12-22-LLESCA1-IMPORTACIO-LOCAL.md`). Següent decisió d’Albert: revisar la safata de propostes i triar si ampliem a fitxer/llibre sencer i motor semàntic, o si primer despleguem aquesta llesca.
