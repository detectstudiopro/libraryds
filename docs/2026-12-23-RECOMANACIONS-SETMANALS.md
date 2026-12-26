# LibraryDS — Recomanacions setmanals de llibres

Data: 23 de desembre de 2026
Estat: **preparat en local, no integrat, res desplegat, res s'envia.**
No s'ha tocat `app.py`, `escritor.py` ni el frontend.

## La idea

D'Albert: si les anàlisis de LibraryDS captiven, la gent voldrà llegir
els llibres. Cada setmana, un clàssic de domini públic amb un «ganxo
d'anàlisi» en miniatura — com el comentari de text de
`backend/analisis_texto.py`, però abans de llegir: **per què captiva,
tema, recurs/idea clau i una pregunta per pensar**. La recomanació és
la porta; l'anàlisi completa, quan l'usuari llegeixi el llibre, és la
casa.

## Què hi ha

- `backend/recomendaciones.py` — mòdul executable i importable, sense
  cap dependència nova ni xarxa.
  - **Catàleg local de 21 clàssics de domini públic** (6 ca, 7 es, 8 en):
    títol, autor, any, idioma original, gèneres, temes, extensió
    aproximada (marcada com a tal) i font legal com a tipus (domini
    públic; on cercar-lo: Project Gutenberg, Viquitexts, Biblioteca
    Virtual Miguel de Cervantes). **Cap text complet**, només metadades
    i el ganxo redactat aquí, en català, castellà i anglès per a cada
    llibre.
  - **Cap cita**: el camp `cita` és sempre `None`. No s'inventen cites
    ni se'n reprodueixen de dubtoses.
  - `recomendacion_semanal(fecha, perfil, historial, idioma)`:
    determinista per setmana ISO (mateixa setmana + perfil + historial
    = mateix llibre, qualsevol dia de la setmana), amb perfil de gustos
    opcional (gèneres/temes/idiomes originals; els noms valen en
    ca/es/en i el no reconegut s'avisa, no filtra en silenci).
  - **Rotació sense repetir fins a exhaurir** el catàleg filtrat, amb
    historial serialitzable en JSON (`{vistos: [...], ultima_semana}`)
    per desar per usuari. En exhaurir-se comença un cicle nou amb un
    ordre nou, sense repetir l'últim llibre.
  - **Opt-in/opt-out**: amb opt-out no hi ha recomanació
    (`estado: opt_out`); filtre sense resultats es diu
    (`sin_resultados`), no s'inventa un llibre fora del perfil.
  - **Idioma de la recomanació ca/es/en**, independent de l'idioma
    original del llibre (es pot recomanar *Dracula* en català).
  - `preparar_envio(resultado, canal)` — **contracte d'enviament futur**
    (correu/notificació): retorna assumpte i cos preparats amb
    `estado: no_enviado`, `destinatario: None` i
    `requiere_decision_albert: True`. No hi ha cap adreça, cap import
    de xarxa/correu i res s'envia.
  - CLI de prova: `python3 backend/recomendaciones.py --fecha
    2026-12-23 --idioma ca` (opcions `--generos/--temas/--idiomas/
    --opt-out`), imprimeix el JSON sencer.
- `backend/pruebas_recomendaciones.py` — **42 proves, totes verdes**:
  catàleg vàlid i només metadades, determinisme setmanal (7 dies de la
  mateixa setmana ISO), rotació sense repetició amb i sense historial,
  cicle nou, perfil que filtra (gènere/tema/idioma, noms en ca/es/en),
  opt-in/opt-out, ganxo complet en els tres idiomes, contracte
  d'enviament que no envia res i absència d'imports de xarxa.

## Límits (dits clarament)

- **Enllaços legals pendents de verificació**: la font s'indica com a
  tipus i on cercar-la, sense URL. Abans d'integrar-ho cal verificar
  l'enllaç concret de cada llibre (que existeix i és domini públic a
  aquella font); no s'han inventat URL.
- **Extensió aproximada**: paraules arrodonides de memòria editorial,
  marcades `aproximada: True`; serveixen per dir «breu/mitjana/llarga»,
  no com a dada exacta.
- **Garantia de no repetició**: completa amb l'historial desat per
  usuari (el que farà la integració). Sense historial, la garantia és
  dins de cada bloc de cicle i mai el mateix llibre dues setmanes
  seguides; en creuar de cicle sense historial un llibre podria
  reaparèixer abans d'exhaurir el catàleg sencer.
- **Catàleg tancat de 21 títols**: a ritme setmanal són uns 5 mesos per
  cicle sense filtre; amb filtres estrets (p. ex. només terror) el
  cicle és curt i es repeteix abans. Ampliar-lo és afegir entrades amb
  el mateix format (el validador `validar_catalogo` ho comprova).
- **El ganxo és una lectura, no una anàlisi del text**: no s'ha llegit
  cap fitxer dels llibres; és coneixement literari general, sense
  cites. Si un dia es vol el ganxo generat des del text real, haurà de
  passar per les regles d'evidència de l'ou.
- **Cap enviament real**: ni correu ni notificació, cap adreça, cap
  xarxa. El cos preparat inclou el peu d'opt-out, però el mecanisme
  real de baixa no existeix encara.

## Integració (quan Albert ho decideixi)

1. **Decisió d'Albert per activar enviaments**: canal (correu i/o
   notificació a l'app), dia i hora, i text de l'opt-in. Sense aquesta
   decisió, la funció pot viure només dins l'app («llibre de la
   setmana») sense enviar res a ningú.
2. Desar per usuari: opt-in/opt-out, perfil de gustos, idioma i
   historial (el JSON que retorna el mòdul), amb les mateixes regles
   d'aïllament de dades que la resta de LibraryDS.
3. Verificar i omplir els enllaços legals concrets del catàleg.
4. Si s'envia correu: fer-ho amb la infraestructura existent
   (`correo_envio.py`) i les seves regles (consentiment, baixa real,
   res d'adreces fora del seu lloc), mai des d'aquest mòdul.
5. Punt d'entrada a la UI (p. ex. targeta setmanal) en ca/es/en,
   reutilitzant `construir_recomendacion` perquè el text sigui el
   mateix a l'app i al correu.
