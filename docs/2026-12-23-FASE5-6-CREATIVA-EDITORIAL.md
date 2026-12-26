# Fases 5 i 6 — Ajuda creativa i sortida editorial (local, sense desplegar)

Data: 2026-12-23 (nit). Disseny: `2026-12-22-DISSENY-OU-LIBRARYDS.md` §5.4,
§10.1, §10.2, §10.3. Mòduls nous d'API pura; **no s'ha editat** `app.py`,
`escritor.py` ni el frontend, no s'ha desplegat res, no ha sortit res fora
(cap IA externa, cap manuscrit d'Albert: tot el text de proves/exemples és
inventat).

## Fitxers

| Fitxer | Què és |
|---|---|
| `backend/ayuda_creativa.py` | Fase 5: sol·licituds, transformacions locals, contracte extern preparat, validació de respostes, registre de decisió |
| `backend/salida_editorial.py` | Fase 6: vista de lectura paper/EPUB, avisos de maquetació, EPUB real, portada PIL, peces del llibre |
| `backend/pruebas_creativa_editorial.py` | 67 proves, sense xarxa (respostes externes simulades) |
| `docs/exemples-fase6/` | Portada d'exemple (còpia reduïda 640×1024; la real EPUB és 1600×2560), miniatura 120 px, vistes de lectura paper/EPUB i `llibre-exemple.epub`, amb un llibre inventat de 2 capítols |

Proves: `python3 backend/pruebas_creativa_editorial.py` → **67 ✔ · 0 ✗**
(ca/es/en on aplica). Una fallada real trobada i corregida pel camí: la
taula inversa de temps en castellà convertia «miraba» en «miro» (1a i 3a
persona comparteixen imperfecte); ara guanya la 3a persona, listada primer.

## Fase 5 — Ajuda creativa (`ayuda_creativa.py`)

Tipus: `reescribir_escena`, `parrafo_alternativo`, `punto_de_vista`,
`persona`, `tiempo`, `apertura`, `cierre`.

- `crear_solicitud(texto, tipo, idioma, opciones, modo_privado=True)` —
  valida i extreu fets a conservar (noms propis heurístics + xifres).
  **Límit dur: 4.000 paraules / 30.000 caràcters** amb error clar en
  ca/es/en («mai la novel·la sencera»). No genera ni envia res.
- `propuesta_local(solicitud)` — sense motor extern:
  - `persona` / `tiempo`: transformació determinista amb taules limitades
    de pronoms i verbs freqüents ca/es/en (`opciones.persona_destino`:
    ell/ella/jo, él/ella/yo, he/she/i; `tiempo_destino`: pasado/presente).
    Marcat **«esborrany mecànic»**, amb llista de substitucions i diff
    (`diferencias.comparar`). El diàleg entre cometes **no es toca**. Si
    cap substitució aplica, retorna `sin_cambios`: no disfressa el mateix
    text de proposta.
  - `apertura` / `cierre`: si hi ha una frase ganxo (diàleg, pregunta o
    frase curta) a prop del borde, proposa reordenar-la al principi/final
    sense escriure cap paraula nova (`origen: local_reorden`); si no,
    `necesita_motor`.
  - `reescribir_escena` / `parrafo_alternativo` / `punto_de_vista`:
    **`necesita_motor`** amb diagnòstic local útil (frases >35 paraules,
    paraules repetides, obertura/tancament). No es fingeix qualitat
    literària amb regles.
- `preparar_envio_externo(solicitud, proveedor, coste_estimado, techo,
  confirmado)` — **prepara, mai envia** (el mòdul no importa xarxa ni
  coneix claus). Bloquejos en ordre: mode privat
  (`bloqueado_privado`), sense confirmació explícita de
  proveïdor/cost/sostre (`bloqueado_sin_confirmar`), cost sobre el sostre
  (`bloqueado_techo`). Si tot és correcte: `preparat_no_enviat` amb
  prompt (conserva veu/fets/noms/xifres, fets nous marcats, 2-3 variants
  amb avantatges/riscos, límit de mida) i `ESQUEMA_RESPUESTA`.
- `validar_respuesta_externa(solicitud, respuesta)` — accepta dict o JSON;
  valida esquema, màxim 3 variants, límit de paraules per variant, i
  comprova fets conservats: noms/xifres perduts i `hechos_nuevos` surten
  com a avisos. Cada proposta porta diff abans/després i queda
  `pendiente_aprobacion`.
- `decidir(propuesta, 'aceptar'|'editar'|'rechazar', texto_editado,
  fecha)` — registre del fragment acceptat (origen, empremtes, diff) i
  `texto_final` perquè l'apliqui el coordinador on l'autor digui.
  **`insertado` és sempre `False`**: aquest mòdul no toca cap manuscrit.

### Límits honestos Fase 5

- Les taules de persona/temps són petites (pronoms + ~30 verbs freqüents
  per idioma): verbs fora de taula queden sense convertir i les
  concordances poden quedar malament. És un esborrany mecànic per
  comparar l'efecte, no una reescriptura; l'avís ho diu sempre.
- L'extracció de noms propis és heurística (majúscula fora d'inici de
  frase): pot perdre noms a inici de frase o marcar falsos positius.
  Serveix per avisar, no per bloquejar.
- El flux extern està provat només amb respostes simulades; la crida real,
  el cost real i la qualitat del proveïdor queden per quan Albert ho
  autoritzi amb proveïdor/cost/sostre concrets.

## Fase 6 — Sortida editorial (`salida_editorial.py`)

Entrada comuna: `{"titulo", "autor", "idioma", "capitulos":
[{"titulo", "texto"}, ...]}` (text pla, paràgrafs per línia en blanc;
marques d'imatge `[imatge: …]`/`[imagen: …]`/`[image: …]` i `![alt](ruta)`).

- `vista_lectura_html(libro, formato='papel'|'epub', tamano='6x9'|'a5'|'a4',
  pagina_blanca_entre_capitulos=False)` — HTML net de lectura. Paper:
  `@page` amb mida/marges, capçalera amb títol, numeració amb comptador
  CSS, sagnia de primera línia (sense sagnia rere títol), salts de
  capítol i pàgines en blanc opcionals. EPUB: flux adaptable, índex
  navegable amb ancores, media query de pantalla petita. Retorna també
  `avisos` i **`fidelidad: {fiel, aproximado}`** declarant què és fidel
  (text, ordre, índex) i què aproximat (paginació, numeració simulada,
  tipografia del sistema; res no promet identitat amb KDP sense la seva
  eina).
- `avisos_maquetacion(libro, indice=None)` — títol orfe probable
  (capítol <40 paraules, estimació marcada), capítol buit/sense títol,
  imatge que parteix una frase, text que només existeix en imatge, línia
  vídua probable (estimació), caràcters de control/�, paraula >30
  caràcters, títols duplicats i **índex desajustat** contra la llista de
  títols del manuscrit si es passa.
- `generar_epub(libro, portada_png=None)` — **EPUB 3 real** amb zipfile:
  `mimetype` primer sense comprimir, `container.xml`, OPF
  (manifest/spine, títol/autor/idioma), `nav.xhtml` navegable, un XHTML
  per capítol, portada opcional com a `cover-image`. Nota inclosa:
  comprovar amb el previsualitzador de KDP abans de publicar.
- `generar_portada(titulo, autor, subtitulo, estilo='tipografica'|
  'minimalista', paleta, destino='epub'|'papel',
  paleta_personalizada=None)` — PIL local, cap imatge externa. Mides:
  EPUB **1600×2560**, paper 6×9" a 300 dpi **1800×2700** (amb avís: sense
  sangrado ni llom/contraportada, que KDP demana segons pàgines). Zona
  segura 9%, títol auto-ajustat (màx. 4 línies), **contrast WCAG mesurat**
  (si la paleta <4.5, corregeix el color del text a negre/blanc i avisa),
  **prova de miniatura** 120 px amb alçada estimada de la línia de títol
  (avís si <7 px), i `registro_derechos` (tot generat localment, font del
  sistema DejaVu/Liberation amb ruta registrada). Paletes: `nit`, `paper`,
  `mar`, `bosc`, `minimal`.
- `piezas_libro(libro)` — peces editables ca/es/en, cadascuna amb
  `origen`, to, extensió objectiu i què revela: plantilles guiades
  (pròleg de l'autor, carta als lectors, nota, dedicatòria, agraïments,
  biografia, epíleg — buides amb guia entre corxets, no afirmen res del
  llibre), **sinopsi curta/llarga extractiva** (frases literals puntuades
  per freqüència de paraules clau i posició, amb `evidencia` de capítol i
  posició; si no hi ha frases aprofitables, buida i avisada, mai
  inventada) i contraportada (`plantilla+extractiva`: ganxo de l'autor +
  sinopsi curta).

### Límits honestos Fase 6

- La vista paper simula paginació/numeració amb CSS: el navegador i la
  imprenta/KDP paginaran diferent. És per llegir com a lector, no la
  maqueta final.
- Els avisos d'orfes/vídues són estimacions per recompte, no mesures de
  pàgina real; depenen del lector i la mida de lletra.
- Portada només tipogràfica/minimalista local (fons, formes, text): les
  variants fotogràfica/il·lustrada del disseny §10.2 no hi són (demanarien
  imatges amb llicència o generació externa, fora d'aquesta nit). Sense
  llom/contraportada/codi de barres encara.
- La sinopsi extractiva pot triar una frase clau que reveli de més:
  marcada per revisar. No comprova afirmacions contra l'univers
  reomplert (això és de l'assessor, fase anterior); les plantilles no
  afirmen fets.
- L'EPUB no s'ha validat amb epubcheck ni amb l'eina de KDP (no
  disponibles en local aquesta nit); sí amb zipfile i lectura de
  l'estructura a les proves.

## Integració per al coordinador

API pura, sense estat ni fitxers: tot entra i surt com a dicts/bytes.
Punts d'enganxada suggerits (decisió del coordinador, no fets aquí):

1. Rutes noves a `app.py` (amb sessió, com la resta d'Escriptor) que
   cridin aquestes funcions amb els capítols del llibre obert; el
   frontend mostra proposta + diff i botons acceptar/editar/rebutjar.
2. En acceptar, aplicar `texto_final` on l'autor digui i guardar el
   registre de `decidir()` amb el llibre (procedència del fragment).
3. El flux extern real (crida al proveïdor) va fora d'aquests mòduls,
   només amb `preparat_no_enviat` + OK d'Albert sobre
   proveïdor/cost/sostre; la resposta passa sempre per
   `validar_respuesta_externa` abans de mostrar-se.
4. Portada/EPUB: servir `png_bytes`/`epub_bytes` com a descàrrega;
   guardar `registro_derechos` amb el llibre.
