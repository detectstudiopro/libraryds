# Auditoria forense UI — LibraryDS (2026-12-23, nit)

Bloc UI de l'auditoria completa. **Local, sense desplegar.** App aixecada en
local (`127.0.0.1:5317`, Flask del venv `/tmp/lds-venv`, dades aïllades a
`/tmp/lds-ui-datos` amb usuaris de prova admin/pro/free; les dades reals no
s'han tocat). Proves amb Playwright + Chromium headless (clics, teclat,
mesures de geometria i captures reals), més inspecció DOM/JS i HTTP.
Còpia prèvia: `backup-20261223-ui/`.

## Inventari real

- 9 panells: Documento, Editorial, Literario, Corrección, Traducciones,
  Análisis IA, Consultas IA, Escritor + Admin (finestra superposada).
- HTML estàtic: 96 botons, 44 inputs, 8 textarea, 20 select, 311 ids únics
  (sense duplicats), 325 claus `data-i18n*`.
- Ribbon: 35 controls en 8 grups (Portapapeles, Texto, Párrafo, Estilos,
  Revisar, Insertar, Vistas, Ayuda).
- Diccionaris: mateixes claus en ca/es/en (1.460 a l'inici de la nit;
  1.606 al tancament, amb les claus noves d'aquesta auditoria i les dels
  blocs en paral·lel), sense valors buits, placeholders `{...}` idèntics
  entre idiomes, etiquetes HTML internes idèntiques.
- Manual: 20 capítols, índex de 20, imatges OK en ca/es/en.

## Defectes trobats i corregits (amb evidència abans → després)

1. **La interfície queia a castellà en arrencar (ca 6/10, en 8/10
   arrencades) i reescrivia la preferència guardada a `es`.** Causa:
   `i18n.js` inicialitzava `actual='es'` i `auth.js` demanava
   `cambiar(idioma())` en paral·lel amb `arrancar()`; guanyava l'última
   promesa. Correcció: `actual` arranca des de `localStorage` i l'últim
   canvi demanat guanya (seqüència). **Després: ca 10/10, en 10/10.**
2. **El ribbon mostrava el tooltip com a etiqueta** («Poner tu firma en
   el documento» en lloc de «Firma», «Ortografía y gramática», «Modo
   lectura sin distracciones»…): `aplicarDOM` copiava el text de
   `data-i18n-title` sobre l'`<span data-i18n>` interior. Corregit.
   Amplada del ribbon a 1440px: **2.669px → 1.972px** (ca).
3. **Ribbon desalineat**: controls de 24/30/36/46px, grups de 51–72px,
   `y` diferents dins del grup. Ara tots els controls fan **44px**, tots
   a la mateixa `y`, els 8 grups fan **70px** (mesurat en ca/es/en).
   Segueix amb scroll horitzontal (1.972 > 1.390 de client): és el
   disseny actual (barra oculta); Insertar/Vistas/Ayuda queden fora de
   pantalla fins a desplaçar. **Pendent de decisió d'Albert** si vol
   que càpiga tot sense scroll (caldria compactar més o dues files).
4. **Iconografia d'estoc (emoji) al ribbon, navegació, capçalera i
   títols de panell.** Nou joc propi professional: 38 icones SVG de
   línia fina (1,5px) en paleta de la casa (tinta `#3e2723`, terracota,
   or, verd sàvia; fons crema suau), variants clares per a la navegació
   sobre marró fosc, a `frontend/img/iconos-ui/`. B/I/U/S queden
   tipogràfics. Full de contacte i captura:
   `docs/img-ui-20261223/iconos-contacte.png`,
   `docs/img-ui-20261223/lds-ribbon-despres.png`.
   Fora d'aquest abast encara hi ha emoji en botons interiors de panell
   (Exportar, Esborrar, categories d'Escriptor…): pendent si Albert vol
   estendre el joc propi a tota la interfície.
5. **Firma i Dibujo trencats del tot**: carregaven
   `/vendor/signature_pad.min.js` i `/vendor/atrament.min.js`, que no
   existeixen (404; `frontend/vendor/` és buit), i els textos sortien en
   cru (`herr_firma_titulo`) perquè el pont `__herramientasT` mai es va
   connectar. Correcció: traducció via `window.i18n` i **llienç propi**
   amb Pointer Events (ratolí/dit, 0 €, sense dependències) si la
   llibreria vendorizada no hi és. Provat: dibuixar i inserir signatura
   i dibuix al document en ca, textos correctes.
6. **Mida de lletra del ribbon no s'aplicava**: Chrome crea
   `span style="font-size: large"` i el codi només normalitzava
   `<font size="4">`. Ara 22px demanats = `font-size: 22px` real.
7. **Glossari: error fals després d'afegir bé** («Escriu el terme…» amb
   el terme ja afegit): el botó és `type=submit` i hi havia handler de
   clic + de submit; s'executava dues vegades. Corregit.
8. **Menú d'exportació tot en castellà en ca/en** (formats i nota).
   Ara per claus `exp_*` en els tres idiomes (verificat en ca).
9. **Opció «Detección automática» en castellà en ca/en**: el node dinàmic
   no es traduïa perquè `aplicarDOM(nodo)` no incloïa el node arrel.
   Corregit (també `data-i18n-aria`, que no es traduïa mai: els × de
   tancar deien «Cerrar» en ca/en).
10. **Botó Exportar amb la clau en cru** (`btn_exportar`) si naixia
    abans que el diccionari: ara porta `data-i18n`.
11. **Escriptor: en crear el primer llibre, la capçalera seguia dient
    «Encara no tens cap llibre»** sobre l'univers ja obert. Corregit
    (verificat amb usuari nou: capçalera amb selector i nom).
12. **Textos durs en castellà corregits**: avís d'idiomes del corrector
    ortogràfic, progrés de «Preparar anàlisi» (3 etapes), etiquetes del
    generador d'imatge de Consultes, títol «GENERADOR DE IMAGEN»,
    aria/title del selector d'idioma; clau `adm_error_generico` creada
    (sortia en cru a Admin); ca «Guardar» → «Desar» (coherència amb la
    resta de la interfície ca).
13. `semafor.js`/`mapa-universo.js` donaven 404 (no eren a la llista
    blanca d'estàtics del backend); el bloc en paral·lel ja els hi ha
    afegit i amb el servidor reiniciat responen 200.

Regressió nova: `backend/pruebas_ui.py` (14/14). Existents:
`pruebas_manual.py` 21/21 (+HTTP 27/27), `pruebas_i18n.py` 67/70 — els 3
fallos són el hash dels PNG de banderes «originals de DetectStudio»
(8.2), preexistents en aquesta còpia; l'expectativa 3.1 s'ha actualitzat
(sense emoji a `nav_documento`).

## Matriu funció × idioma (resultat real executat)

Llegenda: ✓ provat i correcte · ◐ provat amb observació · — no provat
en aquest bloc.

| Funció | ca | es | en | Evidència |
|---|---|---|---|---|
| Arrencada amb preferència guardada | ✓ 10/10 | ✓ | ✓ 10/10 | recompte Playwright |
| Login (correcte/dolent), ull contrasenya | ✓ | ✓ | ◐ | error del servidor en castellà (vegeu pendents) |
| He oblidat la contrasenya (pantalla) | ✓ | ✓ | — | no s'ha enviat codi real |
| Entrar com a Free (convidat) | — | — | ✓ mòbil 390px | sense Admin, sense overflow |
| Selector d'idioma UI | ✓ | ✓ | ✓ | canvi sense recarregar |
| Nav 8 panells | ✓ | ✓ | ✓ | panell actiu correcte |
| Ribbon: retallar/copiar/enganxar/desfer/refer | ✓ | ◐ etiquetes | ◐ etiquetes | portapapers real verificat |
| Ribbon: B/I/U/S, alineacions, sagnies, llistes | ✓ | — | — | efecte DOM verificat |
| Ribbon: font, mida, estil | ✓ | — | — | mida corregida (22px) |
| Ribbon: color/ressaltat (modal) | ◐ obre | — | — | aplicar el color no verificat |
| Ribbon: comptar, idioma, ajuda, ortografia | ✓ modal | — | — | ortografia: avís ara traduït |
| Ribbon: traduir → panell, comentari desat | ✓ | — | — | marca + localStorage |
| Ribbon: llegir (TTS) | ◐ | — | — | headless sense veus; no peta |
| Ribbon: firma/dibuix (dibuixar+inserir) | ✓ | — | — | després de la correcció |
| Ribbon: imatge (selector de fitxer) | ◐ | — | — | no s'ha inserit fitxer real |
| Ribbon: vistes (5), lectura + sortida/Esc | ✓ | — | — | Original sense fitxer: avisa |
| Ribbon: manual (enllaç amb `?idioma=`) | ✓ | ✓ | ✓ | |
| Document: escriure + Preparar anàlisi | ✓ | — | — | 69 paraules, 3 paràgrafs |
| Exportar document (menú + TXT) | ✓ | — | — | descàrrega `documento.txt` |
| Editorial/Literari/IA: exportar (menú) | ✓ | — | — | descàrrega no verificada |
| Correcció ortografia/puntuació | ◐ | — | — | avisos del backend en castellà |
| Traduccions: carregar origen, glossari | ✓ | — | — | glossari corregit |
| Traduccions: traduir ca→es | ◐ falla | — | — | MyMemory 429 + sense clau IA (extern) |
| Consultes IA: analitzar | ◐ | — | — | no reconeix el document escrit; resposta en castellà |
| Escriptor: crear llibre, personatge (9 camps) | ✓ desat | — | — | persisteix en recarregar |
| Escriptor: 7 categories, manuscrit, assistent | ✓ inventari | — | — | sense crear a cada categoria |
| Paleta d'accions (cerca + Esc) | ✓ | — | — | |
| Novetats (botó + diàleg) | ◐ | — | — | títol del servidor en castellà |
| El meu compte | ✓ | — | — | sense canviar contrasenya |
| Admin: inventari (59 camps visibles) | ✓ | — | — | camps omplerts sense desar |
| Quadres de text (42 provats) | ✓ | — | — | 6 «falles» = inputs numèrics que rebutgen text (correcte) |
| Manual complet + cerca | ✓ 20 cap. | ✓ 20 cap. | ✓ 20 cap. | sense imatges trencades ni overflow |
| Mòbil 390px (Free) | — | — | ✓ | ribbon amb scroll, sense overflow de pàgina |

Escombrada de botons visibles per panell (ca, amb document preparat):
14 botons, tots OK o omesos per destructius (Esborrar document/
traducció); sense errors JS de pàgina (només l'error de consola de
l'iframe de vista prèvia de correu amb `sandbox=""`, no visible).

## Pendents honestos (no corregits en aquest bloc)

- **Missatges del backend en castellà dins la UI ca/en**: error de
  login («usuario o contraseña incorrectos»), avisos de correcció
  («Idioma «es» sin reglas propias…», LanguageTool), etiqueta
  «MyMemory (gratuito, literal)», títol de Novetats compost al
  servidor, resposta de l'assistent local de Consultes («Proveedor: …
  Escribe o carga un documento…») i codi en cru `no_disponible` a la
  lectura literària IA. Cal i18n al backend o traducció al client.
- **Consultes IA no reconeix el document escrit a l'editor** (font
  «documento» després de Preparar anàlisi): diu que no hi ha document.
  A revisar amb el bloc d'anàlisi.
- **Traducció ca→es va fallar** en local: MyMemory HTTP 429 i sense
  clau de proveïdor; el motor local Argos no es va triar en automàtic.
- `frontend/vendor/` buit també per a pdfjs/heic/tesseract: OCR i
  vista Original de PDF depenen de fitxers que no són en aquesta còpia
  (blocs OCR/PDF).
- Admin: la llista de pestanyes visibles no inclou Escriptor (7
  pestanyes antigues); «Cargando…» i altres textos d'Admin encara
  barregen castellà; botons de desar d'Admin no exercitats (només
  camps), per no tocar configuració.
- Activació Pro amb clau i codi gratuït per correu: pantalles
  inventariades, flux complet no executat.
- Pujada de fitxers (Document/Documentació/imatge): no executada en
  aquest bloc.
- Emoji restants fora de ribbon/nav/capçalera/títols (botons interiors,
  categories d'Escriptor, diccionari en general): decidir si s'estén
  la iconografia pròpia.
- Ribbon amb scroll horitzontal a 1440px i a mòbil (vegeu punt 3).
