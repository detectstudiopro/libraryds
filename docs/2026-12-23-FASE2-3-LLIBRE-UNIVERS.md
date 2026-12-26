# LibraryDS — Fase 2 (llibre sencer) + Fase 3 (univers complet)

Data: 23 de desembre de 2026, nit
Estat: **construït i provat en local. No desplegat, producció v4.2.0 intacta.**
No s'ha editat `app.py`, `escritor.py` ni el frontend: la integració la fa
el coordinador amb l'API d'aquí sota.

## Fitxers

- `backend/libro_completo.py` — mòdul nou, funcions pures sobre estat
  JSON-serialitzable. Sense IA externa, sense xarxa, sense magatzems.
- `backend/pruebas_libro_completo.py` — bateria nova (83 proves).
- Reutilitza: `importacion_escritor.analizar_capitulo` (llesca 1) per
  capítol, `formatos_texto` per a l'EPUB, `idiomas.detectar` per a
  l'idioma. El DOCX es llegeix amb stdlib ZIP+XML (`formatos_texto` no
  el cobreix; a `app.py` hi ha la via python-docx).

## Què fa

### Fase 2 — llibre sencer

- Importa **DOCX, EPUB, TXT i MD** des d'una ruta o des de bytes.
  EPUB: índex de navegació/portada fora i pròleg conservat (lector de
  la casa); títol detectat de l'OPF o del `docProps/core.xml` del DOCX.
  TXT no-UTF-8 es llegeix com a cp1252 i queda dit a `codificacion`.
  Truncat honest: `truncado=True` si passa de 2.000.000 de caràcters.
- Divideix en seccions: `indice`, `prologo`, `parte`, `capitulo`,
  `epilogo`, `preliminar`, `sin_titulo`. Encapçalaments
  Capítol/Capítulo/Chapter amb número en dígits, romans, ordinals
  («Capítol primer») o cardinals («Chapter One»); numeració sola
  («1», «III», «3. La casa») només si forma seqüència creixent en
  línies pròpies; les entrades d'índex («Capítulo 1 .... 5») no obren
  capítol i dins de l'índex només se'n surt quan ve prosa de debò.
  L'índex i les parts no s'analitzen; el pròleg s'analitza marcat
  `en_cuerpo=False`. Sense encapçalaments reconeixibles: una sola
  secció `sin_titulo` amb confiança 0,4 — no s'inventen capítols.
- Anàlisi capítol a capítol amb el motor de la llesca 1. Capítols de
  més de 60.000 caràcters es parteixen en blocs per paràgrafs/frases
  (posicions sempre exactes sobre el text original; l'encapçalament
  es buida conservant la longitud perquè no contamini escenes).
- **Progrés real**: `progreso(estado)` dona capítols
  completats/processats/pendents/amb error, percentatge i la llista
  d'errors per capítol. Un capítol que falla (p. ex. massa curt)
  queda marcat `error` amb el motiu i la resta continua; els
  resultats parcials es conserven i `consolidar` funciona amb el
  parcial dient `completo=False`.
- **Pausa/represa**: l'estat és un dict JSON-serialitzable amb el text
  sencer, les seccions i els resultats per capítol.
  `procesar(estado, max_capitulos=N)` processa N capítols i retorna un
  estat **nou** (no muta l'entrada). Pausar = desar l'estat;
  reprendre = `deserializar_estado` + `procesar`. La represa verifica
  l'empremta del text: un estat manipulat es rebutja, no es reprèn a
  cegues. `reintentar_errores=True` torna els capítols en error a la
  cua.

### Fase 3 — univers consolidat

`consolidar(estado)` retorna personatges, llocs, objectes, escenes,
relacions, cronologia i documentació, més `propuestas` (tot junt) i
el bloc `libro` (idioma, seccions, veu/temps per vot de capítols,
gènere candidat). Cada proposta porta `clave` estable
(`personaje:andrea`, `relacion:clara|andrea|hermana`…), `tipo`,
`datos`, `confianza`, `origen="local_extractivo"`, `certeza`,
`capitulos` i `pruebas`.

- **Sense duplicats**: la clau d'entitat és el nom plegat; el mateix
  personatge a cinc capítols és una proposta amb aparicions
  acumulades (comptades exactes al text), `capitulos_presente`,
  primera/última aparició i evolució per capítol. Si un nom surt com
  a personatge i com a lloc, guanya el tipus amb més aparicions i el
  conflicte queda marcat (`certeza_dato="dudosa"`, `nota_tipo`).
  Àlies possibles (Andrea / Andrea Ruiz) es marquen a
  `posibles_alias` i **no** es fusionen.
- **Descripcions amb evidència exacta**: afirmacions `descripcion`
  (còpula: «Andrea era alta y pelirroja»), `apariencia` (frase literal
  amb verb d'aparença) i `edad`. El `valor` és text literal del
  llibre, mai una paràfrasi; la prova és la frase sencera. Sense
  frase que ho digui, no hi ha afirmació. La fitxa suggerida omple
  `rasgos`, `primera_aparicion` i `evolucion` (presència + edats
  explícites) amb els camps de `fichas.py`.
- **Evolució per capítols**: presència, aparicions, edats explícites
  (dígits o paraules ca/es/en, aniversaris marcats) i descripcions
  per capítol. L'edat només s'atribueix si la frase nomena un sol
  personatge conegut; si no, `dudosa`.
- **Objectes**: lèxic tancat multilingüe (clau/llave/key, carta…);
  només es proposa si torna a sortir i almenys una vegada en context
  de possessió/ús. Candidat `inferida`/`dudosa`, mai fet.
- **Relacions**: explícites («Clara era la hermana de Andrea»,
  germana/sister…) dirigides i `explicita`; coaparició a la mateixa
  escena com a tipus `coaparición`, `inferida`, amb recompte
  d'escenes i proves que contenen els dos noms (o dues proves de la
  mateixa escena). Mai s'inventa parentiu ni amistat. Les escenes
  recalculen personatges/llocs amb el tipus consolidat de tot el
  llibre.
- **Cronologia**: dates amb mes en paraula → ISO (`explicita`); mes+any
  i any sol; dates numèriques 03/04/1998 → `dudosa` i **sense ISO**
  (dia/mes ambigu); edats; durades amb direcció («tres años después»
  → `despues`, «hacía dos meses» → `antes`) com a relació temporal,
  mai convertides en data absoluta.
- **Documentació**: resum extractiu per capítol (fins a 3 frases
  literals triades per mencions d'entitats i posició, en ordre del
  text), `inferida`.
- **Gènere candidat** per lèxic (fantasia, ciència-ficció, misteri,
  romanç, terror, històric): mínim 3 senyals i 2 termes distints,
  `inferida` o `dudosa` amb proves i alternatives. Sense senyal, cap
  gènere afirmat.
- **Porta de veritat**: tota prova compleix
  `texto[inicio_global:fin_global] == fragmento` i
  `texto_del_capitulo[inicio:fin] == fragmento`, verificat per codi a
  `aplicar_validacion` abans de retornar l'univers. Una proposta o
  afirmació que es queda sense prova vàlida cau i es compta a
  `rechazadas_sin_prueba`. `validar_pruebas(universo, estado)` compta
  (vàlides, rebutjades) de qualsevol univers, també d'un extractor
  futur.
- **Certesa**: `explicita` (el text ho diu), `inferida` (coaparició,
  selecció extractiva, gènere), `dudosa` (senyal feble/ambigu),
  sempre amb `confianza`. Per compatibilitat amb la llesca 1,
  personatge/lloc/escena porten `certeza="candidato"` i el matís a
  `certeza_dato`.

## API

```python
import libro_completo as lc

extraido = lc.extraer_texto(ruta_o_bytes, nombre=None)
# {texto, formato, titulo_detectado, caracteres, truncado,
#  codificacion, huella}  o ValueError amb el motiu

secciones = lc.dividir_en_secciones(texto)

estado, error = lc.crear_estado(texto, idioma=None, titulo=None,
                                formato=None, truncado=False)
estado, error = lc.crear_estado_desde_archivo(origen, nombre=None,
                                              idioma=None, titulo=None)
estado = lc.procesar(estado, max_capitulos=1)     # pausa/represa
prog   = lc.progreso(estado)                      # progrés real
universo = lc.consolidar(estado)                  # parcial o sencer
validas, rechazadas = lc.validar_pruebas(universo, estado)
limpio, rechazadas  = lc.aplicar_validacion(universo, estado)
guardado = lc.serializar_estado(estado)           # JSON
estado   = lc.deserializar_estado(guardado)       # verifica empremta
universo, estado, error = lc.analizar_libro(texto, idioma=None)
```

L'estat conté el text sencer: s'ha de desar al servidor, lligat a
propietari+llibre, i **no** s'ha d'enviar sencer al frontend
(`progreso()` i `universo["libro"]["secciones"]` són la vista segura).

## Com integrar-ho (coordinador)

1. Ruta autenticada d'importació de llibre: `crear_estado_desde_archivo`
   amb els bytes pujats; desar l'estat (JSON) per propietari+llibre;
   respondre amb `progreso()` + seccions detectades per a la pantalla
   de confirmació (títol, idioma, capítols).
2. Treball per lots: cridar `procesar(estado, max_capitulos=N)` en
   segon pla, desar l'estat després de cada lot i exposar
   `progreso()`; botons Pausa/Continua = deixar de cridar / tornar a
   cridar. Errors per capítol ja venen a `progreso()["errores"]`.
3. En acabar (o amb el parcial), `consolidar(estado)` i bolcar
   `universo["propuestas"]` a la safata existent. Mapeig:
   - `personaje`/`lugar`: mateixa forma que la llesca 1
     (`datos.nombre`, `datos.ficha`, `datos.edad` si n'hi ha);
     `aceptar_propuesta` ja els sap crear/enllaçar sense sobrescriure.
   - `escena`: `datos.capitulo` és l'índex de secció; cal mapar-lo a
     l'id del capítol creat a Escriptor. `datos.inicio/fin` són
     posicions dins del text de la secció **incloent-hi la línia
     d'encapçalament**: si el capítol es desa amb el text de la secció
     tal qual, les posicions quadren; si es treu l'encapçalament, cal
     desplaçar-les.
   - `objeto`/`evento`: són tipus d'element vàlids
     (`escritor.TIPOS_ELEMENTO`); `aceptar_propuesta` avui només
     accepta personatge/lloc/escena, cal ampliar-la. Per a `evento`,
     `datos.cuando` porta el valor textual i
     `datos.valor_normalizado` l'ISO o la durada estructurada.
   - `relacion`: crear amb `escritor.crear_relacion` **després**
     d'acceptar els dos personatges (necessita ids; els noms van a
     `datos.origen_nombre/destino_nombre`). Compte: `crear_relacion`
     rebutja una segona relació entre la mateixa parella, així que
     una relació explícita i una coaparició de la mateixa parella
     s'han de presentar com una de sola (l'univers ja les fusiona).
   - `documentacion`: `fichas.py` té camps de documentació però
     `TIPOS_ELEMENTO` no inclou el tipus; decidir si va a notes del
     capítol o s'amplia el tipus.
4. Dedupe/idempotència de la safata: usar `propuesta["clave"]` +
   empremta del llibre; una reanàlisi no ha de duplicar propostes ja
   acceptades/rebutjades ni tocar fitxes manuals (regla de la casa).
5. Mode privat total: tot el motor és local; no cal cap permís
   d'IA ni cap sortida externa.

## Proves executades

`/tmp/lds-venv/bin/python backend/pruebas_libro_completo.py` →
**83/83** (1,2 s):

- Llibres sintètics multi-capítol en **ca, es i en** (índex, pròleg,
  2 capítols): idioma detectat, índex/pròleg separats, Andrea una
  sola vegada amb aparicions acumulades, edat explícita 19→22 amb
  evolució per capítol, descripció extreta, Girona lloc únic,
  objectes candidats, relació explícita de germanes, data ISO
  1998-05-12, durades relatives sense data inventada, documentació
  extractiva, 140–152 proves exactes per llibre i
  `text[inici:fi] == fragment` a tot arreu.
- Data numèrica ambigua marcada dubtosa sense ISO.
- Pausa/represa: processar 1/3, consolidació parcial incompleta,
  JSON anada i tornada, univers reanudat **idèntic** al d'una sola
  passada, estat manipulat rebutjat, `procesar` no muta l'entrada.
- Evidència falsa: prova inventada detectada; proposta i afirmació
  sense prova vàlida cauen de l'univers.
- **DOCX i EPUB generats en prova** (amb índex de navegació EPUB i
  títol als metadades): extracció i anàlisi sencera; TXT en bytes;
  fitxers corruptes/no suportats rebutjats amb motiu.
- Capítol curt enmig: error registrat, la resta continua, univers
  incomplet, reintent possible. Capítol de >60.000 caràcters per
  blocs. Numeració sola en seqüència i romana. Sense encapçalaments:
  secció única amb confiança baixa.
- Àlies Andrea/Andrea Ruiz marcat sense fusionar; gènere fantasia
  inferit amb proves; sense senyal, cap gènere.

Mesura extra (no és una prova de la bateria): llibre sintètic de
30 capítols / 27.630 paraules analitzat en 2,2 s, 610 propostes,
1.828 proves vàlides i 0 rebutjades.

## Límits honestos

- **Extractiu, no semàntic**: descriu amb frases literals i patrons
  (còpula, aparença, parentiu «era la hermana de»). Personalitat,
  motivacions, objectius i arcs amb comprensió continuen pendents del
  motor semàntic que decideixi Albert; aquí no s'inventen.
- **Candidats heretats de la llesca 1**: un nom que només surt a
  principi de frase no es proposa; la «a» personal («miró a Andrea»)
  compta com a senyal de lloc en aquell capítol. La consolidació ho
  corregeix per majoria de tot el llibre i marca conflictes, però un
  personatge secundari amb poques mencions febles es pot perdre o
  sortir amb el tipus equivocat. Tot va a la safata per revisar.
- **Àlies de debò** (diminutius, sobrenoms) no es resolen: només es
  marca el cas nom dins nom llarg.
- **Objectes** només del lèxic tancat: un objecte clau fora de la
  llista no es proposa; un de la llista repetit es proposa encara que
  sigui decorat. Per això són candidats inferits.
- **Relacions** només parentiu/rol amb patró «era el/la X de» i
  coaparició. «Su hermana Andrea» sense nom del posseïdor no
  s'atribueix.
- **Cronologia** sense ordre real dels fets: es registren dates,
  edats i durades tal com les diu el text, en ordre de lectura. No es
  detecten flashbacks ni incoherències (això és la Fase 4).
- **Capítols amb títol lliure** sense número ni paraula «capítol»
  (típic d'alguns EPUB) no es separen si no hi ha cap altre senyal:
  el llibre cau a secció única o a la divisió que donin els
  encapçalaments que sí que hi hagi.
- **Proves sintètiques**: encara no s'ha provat amb un llibre real
  sencer (el disseny demana *El vuelo* + un text real en català i un
  en anglès abans de dir-ho fet). Els textos sintètics són nets;
  un manuscrit real tindrà diàlegs, noms ambigus i encapçalaments
  irregulars que caldrà mirar amb Albert.
- L'estat desa el text sencer (fins a 2 M de caràcters): el
  coordinador ha de decidir on viu, amb quins permisos i quan
  s'esborra (exportació/esborrat complet de la importació).
