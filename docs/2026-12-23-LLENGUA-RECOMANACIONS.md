# LibraryDS — Segona onada: llengua + recomanacions (23/12/2026)

**Tot local, res desplegat per aquesta onada, cap correu enviat, cost
0 €.** Base: v4.3.0. Còpia prèvia dels fitxers tocats:
`backup-20261223-llengua/`. Nivell forense: cada afirmació d'aquest
document té la prova executada al darrere; el que no s'ha pogut
executar es diu com a no verificat, sense maquillar.

Bateria nova: `backend/pruebas_llengua_recomanacions.py` —
**49 OK · 0 fallades** (executada sencera, amb rutes de l'app via
Flask instal·lat només a `/tmp/lds-deps` per a les proves locals).

## 1. Gramàtica catalana (abans 0/6 plantats)

Nou `backend/gramatica_ca.py` (36 KB, sense dependències ni xarxa),
integrat a `correccion.corregir()` quan l'idioma és català. Regles
estretes, precisió primer, llistes tancades:

- **Apostrofació**: el/la/de + a/e/o o h+a/e/o («la escola» →
  «l'escola»); l'/d' + consonant. Davant i/u **no** es marca
  («la universitat» vs «l'illa» depèn de l'accent tònic; límit
  declarat al mòdul).
- **Concordança determinant–nom**: nombre («les casa» → «les cases»,
  «la cases» → «les cases») i gènere per sufix segur («el ciutat» →
  «la ciutat», «la moment» → «el moment»; excepcions «la ment»,
  «la imatge», «el resultat»…).
- **Concordança subjecte–verb**: ell/ella/ells/elles/jo/nosaltres/
  vosaltres amb llistes tancades; «la gent són» → «és». Amb coma
  entre subjecte i verb no es toca.
- **Haver-hi impersonal**: «hi havien/han/hauran/hagin + quantificador»
  → singular. Amb participi («hi han anat») és correcte i no es marca.
- **Pronoms febles bàsics**: infinitiu + lo/ho/hi/li/me/te/se sense
  guió («comprar lo» → «comprar-lo»; la/les/els no, poden ser
  article), «sen va» → «se'n va», «li ho» → «l'hi».
- **Preposicions**: dequeisme amb verbs de dir/pensar («diu de que» →
  «diu que»), «per a que» → «perquè», «des de que» → «des que»,
  «abans/després de que», «amb jo» → «amb mi».
- **Altres**: «tenir que» → «haver de» (amb apostrofació: «he
  d'anar»), «hi ha que» → «cal», «lo que» → «el que», dos/dues i
  un altre/una altra amb noms coneguts, és/es, són/son, més/mes,
  què/que i per què en contextos tancats, ser/estar amb adjectius
  no ambigus («és cansat» → «està cansat»; «és trist/tancat/nerviós»
  no es marquen: poden ser caràcter).

Evidència executada:

| Prova | Resultat |
|---|---|
| Errors plantats ca (36, un per regla i variants) | **36/36 detectats** amb la regla esperada |
| Corpus net ca variat (14 textos: narrativa, diàleg, periodisme, tècnic, recepta, infantil, acadèmic, carta, esport, temps, jurídic, poesia, ciència, història) | **0 falsos positius** |
| Corpus net es (6 textos variats) / en (3) | **0 falsos positius** de gramàtica / 0 marques locals |
| Plantats es (haber impersonal, concordança, dequeisme) | 3/3 |
| «Las casa» es (depèn del lèxic) | **OMESA declarada**: lèxic absent en local (`estado_lexico: ausente, 0 paraules`); verificable només amb `backend/datos/` de producció |

Troballa de la passada: un fals positiu castellà preexistent —
«Por la tarde pueden aparecer nubes» marcava «pueden» (sintagma
preposicional pres per subjecte). Corregit a `correccion.py` amb
control al corpus net es.

Límits honestos: no hi ha analitzador sintàctic; concordances
llunyanes i pronoms complexos queden per a LanguageTool. La cobertura
catalana ara es declara «regles pròpies parcials» a la interfície
(abans deia «sin reglas propias», que ja era fals).

### Client LanguageTool opcional (degradació declarada)

`correccion.py`: URL configurable `LDS_LANGUAGETOOL_URL` (defecte
`http://127.0.0.1:8081/v2/check`, el servei local de la VPS),
`LDS_LANGUAGETOOL=0` desactiva, timeout per fragment
(`LDS_LANGUAGETOOL_TIMEOUT`, defecte 2 s, sostre 10 s), sostre de
caràcters per revisió (`LDS_LANGUAGETOOL_MAX_CHARS`, defecte
100.000; abans es truncava a 40.000 en silenci). Sonda
`GET /v2/languages` amb caché de 60 s, sense enviar cap text.
Fragments de ≤20.000 caràcters tallats per paràgraf/frase amb offset
correcte. Si no respon: avís visible `languagetool_no_disponible`,
camp `languagetool {activado, disponible, usado, parcial, motivo,
avisos}` a la resposta, i `languagetool` només surt a `motores` si
s'ha usat de veritat. La clau de caché de revisió porta l'estat de
LanguageTool: si apareix o cau, no se serveix el resultat vell.

Evidència executada (servidor LanguageTool **simulat** en local; el
real de la VPS no s'ha tocat des d'aquí):

| Prova | Resultat |
|---|---|
| Sonda contra simulat | disponible |
| Plantats en «goed/teh/recieve» via simulat | 3 avisos barrejats, `usado` declarat |
| Plantat més enllà de 20.000 caràcters | offset exacte al fragment 2+ |
| Sostre 5.000 caràcters forçat | `parcial: true` + avís visible |
| LanguageTool absent (port tancat) | avís visible + gramàtica ca viva; `languagetool` fora de `motores` |
| `LDS_LANGUAGETOOL=0` | estat `desactivado`, sense avís d'absència |

**No verificat**: el LanguageTool real de producció (regles ca/es/en
reals, temps de resposta a la VPS). Cal una revisió de prova a
producció quan Albert ho digui; el client ja declara l'estat perquè
es vegi si respon o no.

## 2. Llegibilitat per idioma

Nou `backend/legibilidad.py`, integrat a `literario_analisis` (indicador,
HTML final), `app._legibilidad_fernandez` (compatibilitat: mateixa
signatura, fórmula per idioma) i frontend (targeta, files i informe
mostren la fórmula). Etiquetes i18n genèriques: la fórmula concreta
viatja amb la dada (`formula` + `formula_etiqueta` ca/es/en).

| Idioma del text | Fórmula | Etiqueta que veu l'usuari |
|---|---|---|
| Castellà | Fernández-Huerta 206,84 − 0,60·P − 1,02·F | «Fernández-Huerta (castellà)» |
| Català | Szigriszt-Pazos 206,835 − 62,3·síl/paraula − paraules/frase, sil·labificació catalana | «Szigriszt-Pazos amb sil·labificació catalana (**adaptació declarada**; fórmula nascuda per al castellà)» |
| Anglès | Flesch Reading Ease 206,835 − 1,015·paraules/frase − 84,6·síl/paraula | «Flesch Reading Ease (anglès)» |
| Altre / no determinat | — | índex `None` + avís; no s'inventa |

Sil·labificació amb hiats (abans: grups vocàlics, río/día/teatro/
poeta/caos = 1/1/2/2/1). Evidència: síl·labes es 14/14, ca 14/14
(història 4, família 4, aigua 2, raïm 2, iogurt 2…), en 9/9.
Textos reals curts, fàcil vs difícil administratiu:

| | Fàcil (narrativa) | Difícil (administratiu) |
|---|---|---|
| ca | 100,0 | 0,0 |
| es | 100,0 | 18,3 |
| en | 100,0 | 0,0 |

Corpus ca variat (els 14 textos nets): índexs 60,7–100,0, no tots
saturats (tècnic 60,7; acadèmic 61,6; ciència 65,6; periodisme
67,2; narrativa 88,4; jurídic 96,7; poesia 100,0). Saturació: les
fórmules clàssiques saturen a 100 amb narrativa molt fàcil i a 0
amb administratiu molt dens; és comportament de la fórmula, declarat
aquí, i els índexs **no són comparables entre idiomes**
(`comparable_entre_idiomas: false` a la dada). Text <30 paraules:
avís `texto_corto`. Un text francès de control ja no es confon amb
català (marcadors de reserva corregits després de mesurar-ho).

## 3. Traducció: intent local real, qualitat NO verificada

Intent executat de veritat, sense xarxa, amb el motor existent
forçat a local (`traductor.traducir(..., motor_forzado="argos")`):

- es→ca: `estado=fallo` — «el motor local (Argos) no está operativo:
  faltan las librerías (ModuleNotFoundError: No module named
  'ctranslate2')».
- ca→es: el mateix.

En local no hi ha `ctranslate2`/`sentencepiece`, els models de
`backend/modelos_argos/` són incomplets (sense `model.bin`), no hi ha
clau LLM (`llm_disponible: false`) i **no s'ha enviat res a MyMemory**
ni a cap servei extern, ni tan sols la mostra sintètica. Per tant:
**la qualitat de traducció continua sense verificar**. El que sí que
queda fet és l'instrument de mesura i la mostra perquè Albert jutgi
quan s'executi amb motor real (producció):

Nou `backend/evaluacion_traduccion.py`: chrF (n-grames de caràcter
1..6, β=2), F1 de tokens, conservació de números i noms propis,
ràtio de longitud i chrF de retrotraducció (adequació, no fluïdesa;
declarat). Evidència que l'instrument discrimina:

| Candidata | chrF vs referència | F1 tokens | chrF retrotraducció | Conservació |
|---|---|---|---|---|
| Referència humana (ella mateixa) | 1,0000 | 1,0000 | 1,0000 | 12 ✓, Marta ✓ |
| Degradada («La dona va posar uns papers en una caixa») | 0,1162 | 0,2128 | 0,0996 | falten «12» i «Marta», detectat |

### Mostra sintètica per al judici d'Albert

Original castellà (sintètic, escrit per a aquesta prova):

> La bibliotecaria guardó los 12 manuscritos en una caja de madera y
> le dijo a Marta que el archivo abriría el lunes a las nueve. Fuera
> llovía, pero el pueblo entero esperaba la fiesta de la cosecha.

Referència humana al català (per puntuar la sortida del motor, no
és sortida de cap motor):

> La bibliotecària va guardar els 12 manuscrits en una caixa de
> fusta i va dir a la Marta que l'arxiu obriria dilluns a les nou.
> A fora plovia, però tot el poble esperava la festa de la collita.

I a la inversa (original català = la referència de dalt; referència
castellana = l'original de dalt). Quan Albert autoritzi executar-la
amb motor real (Argos a la VPS si hi és operatiu, LLM o MyMemory),
la sortida es puntua amb `evaluacion_traduccion.evaluar()` contra
aquesta referència i amb retrotraducció, i el judici final és seu
sobre la mostra a la vista. Cap puntuació sola és «qualitat
verificada».

## 4. Recomanacions setmanals dins l'app

`backend/recomendaciones.py` + rutes + panell:

- **Opt-in persistent per usuari** (`recomendaciones_usuarios.json`
  via magatzem d'auth, aïllat per usuari): `activo` True/False/None
  (None = no preguntat; dins l'app pot demanar el llibre, però no
  rep res recurrent), idioma, gustos, historial de rotació i
  consentiment de correu. Rutes: `GET /api/recomendacion-semanal`,
  `POST /api/recomendacion-semanal/preferencias` (401 sense sessió).
- **Rotació sense cremar**: mateixa setmana ISO = mateix llibre sense
  avançar l'historial (recarregar no crema recomanacions); setmana
  nova = següent sense repetir fins a exhaurir el catàleg filtrat.
- **Panell** a Escriptor → Assistent → Anàlisi: botons «Llibre de la
  setmana», «Vull el llibre de la setmana», «No vull recomanacions»,
  nota visible «Dins l'app, sense correus: l'enviament per correu
  està desactivat», i la recomanació es mostra llegible (no JSON cru).
  i18n ca/es/en amb paritat (1.460 claus a cada idioma).
- **Correu preparat i DESACTIVAT per defecte**
  (`preparar_envio_correo`): calen activació global decidida per
  Albert + consentiment explícit + destinatari confirmat; sense les
  tres, ni tan sols es prepara el cos amb destinatari
  (`destinatario: None`). Amb les tres, el text queda
  `listo_para_enviar` perquè la infraestructura existent
  (`correo_envio.py`, amb la seva baixa) l'enviï el dia que s'activi;
  aquest mòdul no importa xarxa ni correu (verificat a la bateria) i
  **no s'ha enviat cap correu**. L'opt-out apaga també el
  consentiment de correu; el consentiment sense opt-in previ no
  s'accepta.

Evidència executada: opt-in pendent → llibre + correu tancat; mateixa
setmana → mateix llibre, estat intacte; **rotació de 21 setmanes
sense repetir** (catàleg sencer); opt-out → sense llibre; porta de
correu: **només 1 de 8 combinacions** queda llesta; rutes: 401 sense
sessió, recarregar torna el mateix llibre, opt-out desat, aïllament
entre usuaris (l'opt-out de l'ana no afecta en luis), opt-in +
consentiment desats amb `correo_activado: false`.

## 5. Consum VPS esperat (mesurat en local)

| Peça | Mesura | Resident? |
|---|---|---|
| `gramatica_ca` sobre 83.200 paraules / 438.400 caràcters | **2,8 s** (una passada, CPU compartida d'aquesta màquina) | No: mòdul de 36 KB, sense estat |
| `legibilidad` sobre el mateix text | **1,0 s** | No |
| Recomanació per usuari | <0,01 s; estat JSON petit per usuari | No |
| Sonda LanguageTool absent | 0,5 s (timeout d'1 s, caché 60 s) | El servei ja és resident a la VPS; el client no afegeix procés |
| LanguageTool present | fragments ≤20.000 caràcters, sostre 100.000/revisió, timeout 2 s/fragment | Cost del servei existent, acotat pel sostre |

Res pesat nou resident, cap dependència nova, cap descàrrega.

## 6. Bateries afectades (executades)

| Bateria | Resultat | Nota forense |
|---|---|---|
| `pruebas_llengua_recomanacions` (nova) | **49/49** | — |
| `pruebas_recomendaciones` | 42/42 | — |
| `pruebas_v410_correccion` | **120/120** | 2 expectatives actualitzades: l'avís de LanguageTool absent conviu amb el de lèxic |
| `pruebas_nit_integracion` | 21/21 | — |
| `pruebas_literario` | 19 passades, 0 fallades, 8 omeses | omeses = fixtures absents en local (preexistent) |
| `pruebas_editorial` | 111/111, 3 omeses | — |
| `pruebas_i18n_backend` | 6/6 | — |
| `node --check` script.js + escritor.js | OK | — |
| `pruebas_correccion` | 46 ✗ | **Idèntic abans i després** (mateixa bateria sobre la còpia prèvia: 46 ✗, diff de fallades buit) = lèxic absent en local, preexistent, no regressió |
| `pruebas_idiomas` | 32/2 | documentat preexistent (lèxic local) |
| `pruebas_traduccion` | falla en dependències locals (pypdfium2/betacode) | preexistent en aquesta còpia; el diagnòstic Argos honest passa |
| `pruebas_i18n` | 3 ✗ (imatges de banderes absents) | preexistent, no tocat |

## 7. Fitxers

Nous: `backend/gramatica_ca.py`, `backend/legibilidad.py`,
`backend/evaluacion_traduccion.py`,
`backend/pruebas_llengua_recomanacions.py`, aquest document.
Modificats: `backend/correccion.py` (gramàtica ca, client
LanguageTool, avisos, fals positiu es), `backend/literario_analisis.py`,
`backend/app.py` (llegibilitat compat, rutes recomanació),
`backend/i18n.py` (etiquetes), `backend/recomendaciones.py` (estat
per usuari, porta de correu), `backend/pruebas_v410_correccion.py`
(2 expectatives), `frontend/escritor.js` (panell opt-in),
`frontend/script.js` (fórmula visible),
`frontend/idiomas/{ca,es,en}.json` (5 claus noves, paritat 1.460).

## 8. Verificat / no verificat

**Verificat executant-ho**: plantats ca 36/36 i es 3/3; 0 falsos
positius al corpus net variat ca/es/en; client LanguageTool contra
simulat/absent/desactivat amb degradació declarada; fórmules de
llegibilitat per idioma amb etiqueta i síl·labes amb hiats;
intent de traducció local real amb fallada honesta i avaluador que
discrimina; opt-in persistent, rotació 21 setmanes, porta de correu
1/8, rutes amb aïllament; consum mesurat; bateries afectades sense
regressió (fallades preexistents demostrades idèntiques abans).

**No verificat**: LanguageTool real de producció; qualitat de
traducció de cap motor (mostra i instrument preparats per al judici
d'Albert); ortografia/concordança dependents del lèxic (absent en
local); falsos positius de gramàtica ca sobre manuscrits reals
llargs (corpus net de 14 textos curts, no un llibre sencer);
enllaços legals concrets del catàleg de recomanacions (segueixen
sense URL inventada); cap enviament de correu (desactivat per
defecte, decisió d'Albert).
