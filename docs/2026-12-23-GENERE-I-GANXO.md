# LibraryDS — Detector de gènere + pla segons gènere i ganxo per a coautors

Data: 23 de desembre de 2026 (nit del 22 al 23)
Estat: **construït i provat en local. No desplegat, producció intacta.**
No s'ha editat `app.py`, `escritor.py`, el frontend ni cap mòdul
existent: són dos mòduls nous que el coordinador connecta.

## Fitxers

- `backend/genero_documento.py` — detector de gènere + pla d'anàlisi.
- `backend/gancho_coautores.py` — el ganxo per a coautors.
- `backend/pruebas_genero_gancho.py` — bateria nova (65 proves).

Tots dos: motor local de regles, sense IA externa ni xarxa, funcions
pures, sortida JSON-serialitzable, català/castellà/anglès. Reutilitzen
`idiomas.detectar` si hi és (amb detecció pròpia mínima de reserva).

## A. Detector de gènere

Gèneres: `novela`, `relato`, `poesia`, `prosa_poetica` (prosa poètica /
reflexions), `ensayo`, `autoayuda` (autoajuda / creixement personal),
`teatro`, `memorias_diario`, `infantil`, `tecnico_manual` i `otro`
(altre/dubtós).

Senyals (forma + lèxic, ca/es/en): línies curtes en estrofes (vers),
noms en majúscula que parlen + actes/escenes + acotacions (teatre),
diàleg narratiu amb guió, capítols numerats, passat narratiu,
extensió (només separa novel·la de relat si ja hi ha narrativa),
consells en segona persona/imperatiu i temes de creixement personal
(autoajuda), connectors argumentatius (assaig), passos numerats i
lèxic de manual (tècnic), dates d'entrada i lèxic de memòria
(memòries/diari), fórmules i personatges de conte (infantil),
paràgrafs breus en primera persona amb imatgeria lírica (prosa
poètica).

Regles de veritat:

- Cada senyal porta evidència exacta `texto[inicio:fin] == fragmento`
  (o el recompte global del qual surt). El text plegat per comparar
  conserva la longitud, perquè els accents no desplacin posicions.
- Confiança amb sostre 0,92, mai certesa. Senyals febles → `otro`
  amb `dudoso=True` i el motiu dit; competència entre dos gèneres →
  `segunda_opcion` i `dudoso` si no és un híbrid clar.
- **Híbrids reals**: si el segon gènere té pes propi (≥3 punts i
  ≥45 % del primer), `es_mixto=True` i el pla combina tots dos.
  Exemple d'Albert: un document estil *Consumo del pensar* de Dídac
  Ruiz Aguilar (poesia contemporània + prosa poètica + reflexions +
  autoajuda: mirar cap endins, aturar el soroll exterior, autoestima,
  família/amistats, emocions, seguir endavant) surt com a híbrid
  autoajuda + prosa poètica amb poesia tercera molt a prop, **mai com
  a novel·la**, i el pla prohibeix l'esquema personatges/escenes.
  No tenim el fitxer real: la prova usa un text sintètic d'aquest
  estil, escrit per a la bateria.

### Pla d'anàlisi segons gènere

`plan_analisis(genero_o_resultado, idioma)` retorna
`{generos, flujo_sugerido, aplicar:[{analisis, descripcion}],
evitar:[...], extraer_entidades, preguntar_al_autor, nota}` perquè el
coordinador triï flux:

| Gènere | Flux | Aplicar (resum) | Evitar |
|---|---|---|---|
| novel·la | `libro_completo+asesor` | univers, continuïtat, cronologia, anàlisi de text, ganxo | mètrica, tesi |
| relat | `analisis_texto+universo_ligero` | tema/recursos, personatges/llocs, estructura | mètrica, cronologia llarga |
| poesia | `analisis_texto_poetico` | mètrica/ritme/estrofes, recursos, tema/imatges, to | **personatges/escenes de novel·la**, continuïtat, cronologia |
| prosa poètica | `analisis_texto_poetico` | tema/imatges, recursos, to, estructura de reflexions | **esquema de novel·la**, mètrica estricta |
| assaig | `analisis_argumentativo` | tesi/arguments, estructura, tema, ganxo | esquema de novel·la, mètrica |
| autoajuda | `analisis_temas_consejos` | temes de creixement, estructura de consells, to en 2a persona, ganxo | **esquema de novel·la**, continuïtat |
| teatre | `analisis_teatral` | actes/escenes, personatges que parlen, diàleg/acotacions, ganxo | narrador de novel·la |
| memòries/diari | `analisis_memoria` | cronologia personal, vivències, persones amb cautela, ganxo | fitxes de ficció, continuïtat de ficció |
| infantil | `analisis_infantil` | llegibilitat/edat, personatges del conte, repeticions/ritme, valors | tesi, cronologia llarga |
| tècnic/manual | `analisis_tecnico` | estructura de passos, claredat, terminologia consistent | esquema de novel·la, tema literari |
| altre/dubtós | `preguntar_autor` | correcció, anàlisi general | esquema de novel·la |

En un híbrid s'uneixen els `aplicar` i només s'evita el que eviten
tots dos gèneres; salvaguarda de la casa: sense gènere narratiu, el
pla sempre evita `personajes_escenas_novela` i
`extraer_entidades=False`. Si és dubtós, el flux comença per
`confirmar_con_autor+…`.

## B. El ganxo per a coautors

`generar_gancho(capitulos=None, texto=None, universo=None,
idioma=None, genero=None, decisiones=None)`:

- Entrades: capítols `[{"id","titulo","texto","autor"?}]` o `[str]`
  (format d'`asesor_libro`), o el text sencer (es divideix per
  encapçalaments de capítol/acte; sense encapçalaments, una sola
  secció — no s'inventen capítols; seccions que són només
  encapçalament es fusionen amb la següent), i opcionalment
  l'`universo` de `libro_completo.consolidar` i les `decisiones`
  declarades pels autors.
- **On som**: últim capítol (índex, títol, autor si consta), estat en
  una frase, tancament literal (últimes frases, amb proves) i
  personatges presents a l'últim capítol si el gènere és narratiu.
- **Què ha passat**: resum extractiu per capítol (fins a 3 frases
  literals triades per mencions i posició, com la documentació de
  `libro_completo`), marcat `inferida`, amb proves exactes i
  personatges presents per capítol.
- **Fils oberts** (conservador, cada un amb proves):
  - personatge presentat (≥2 capítols o ≥3 aparicions) absent ≥2
    capítols o un terç del llibre fins al final (`inferida`);
  - objecte recurrent de l'univers que deixa de sortir (`dudosa`);
  - pregunta als dos últims capítols sense resposta detectable
    (`dudosa`) i misteri que el text declara («nadie sabía…»,
    «ningú no sabia…», «no one knew…») (`inferida`);
  - temes recurrents en ≥2 capítols (`inferida`). En poesia/
    autoajuda/assaig aquest és el fil principal: **cap personatge ni
    escena inventats**, encara que es passi un univers de novel·la
    per error (es descarta).
- **Com continuar**: propostes derivades dels fils (recuperar el
  personatge absent, respondre la pregunta, fer tornar o tancar el
  tema), totes marcades `certeza="sugerencia"` amb la base i la prova
  del fil; més el recordatori de repassar continuïtat i decisions
  declarades, i en gèneres no narratius el de no forçar esquema de
  novel·la. Cap suggeriment es presenta com a fet.
- **Qui ha escrit què**: metadada `autor` per capítol o marca
  explícita al text (`[Autor: X]`, `Escrito por: X`, `Escrit per: X`,
  `Written by: X`), amb la font i la prova de la marca. Sense marques
  ni metadades, no s'atribueix res a ningú i es diu.
- **Decisions preses**: les que se li passen retornen marcades
  `declarada` (declarades pels autors, no verificades pel sistema).
- `texto_gancho`: Markdown en l'idioma del document, llest per
  compartir amb els coautors (On som / Què ha passat / Fils oberts /
  Com continuar / Qui ha escrit què / Decisions).
- Sense text: `{"error": "sin_texto", ...}`, cap ganxo inventat.
- `validar_pruebas_gancho(gancho, capitulos)` → `(vàlides,
  rebutjades)`: porta de veritat com la de la resta de motors.

## API

```python
import genero_documento as gd
import gancho_coautores as gc

resultado = gd.detectar_genero(texto, idioma=None)
# {idioma, genero_principal, etiqueta, confianza, certeza, dudoso,
#  es_mixto, segunda_opcion, generos:[{genero, etiqueta, puntos,
#  peso_relativo}], senales:[{tipo, descripcion, apoya, peso, conteo,
#  evidencias:[{inicio, fin, fragmento}]}], metricas, nota,
#  plan_analisis}
plan = gd.plan_analisis(resultado)        # o gd.plan_analisis("poesia", "ca")

gancho = gc.generar_gancho(capitulos=caps, universo=universo,
                           decisiones=[{"texto": "...", "autor": "..."}])
# {idioma, genero, donde_estamos, que_ha_pasado, hilos_abiertos,
#  como_continuar, autoria, decisiones, texto_gancho}
validas, rechazadas = gc.validar_pruebas_gancho(gancho, caps)
```

## Com integrar-ho (coordinador)

1. En pujar un document, abans d'analitzar: `detectar_genero(texto)`.
   Mostrar gènere + confiança (+ segona opció/híbrid si n'hi ha) a la
   pantalla de confirmació perquè l'autor el pugui corregir; si
   `dudoso`, preguntar-li abans de triar flux.
2. Triar flux amb `plan_analisis`: novel·la → `libro_completo` +
   `asesor_libro`; poesia/prosa/autoajuda → `analisis_texto` (tema,
   recursos, to) **sense** bolcar personatges/escenes a Escriptor;
   teatre → actes/escenes i parlants; etc. La correcció s'aplica a
   tots, suau en poesia/infantil.
3. Botó «Ganxo per a coautors» a Escriptor: recollir capítols en
   ordre (amb `autor` si el llibre el desa per capítol), l'univers
   consolidat si existeix i les decisions declarades (estat de
   l'assessor marcat intencional pot alimentar `decisiones`), cridar
   `generar_gancho` i mostrar `texto_gancho` amb les proves a un clic.
4. Tot local: compatible amb mode privat total, sense permisos d'IA.

## Proves executades

`cd backend && python3 pruebas_genero_gancho.py` → **65 OK, 0 fallos**
(0,3 s):

- Gènere: novel·la multi-capítol (es), document estil *Consumo del
  pensar* híbrid autoajuda + prosa poètica (poesia tercera) i **no**
  novel·la, amb pla sense entitats; teatre curt (parlants MARIA/JOAN);
  assaig; autoajuda pura; infantil; manual tècnic; memòries/diari;
  relat; poesia en anglès; text administratiu i text massa curt →
  altre/dubtós sense gènere inventat. Confiança sempre ≤0,92.
- Totes les evidències de gènere exactes `texto[inicio:fin] ==
  fragmento`, accents inclosos (això va destapar i corregir un bug:
  el text plegat escurçava accents i desplaçava posicions).
- Ganxo novel·la multi-autor: últim capítol de Dídac, tancament
  literal, 4 resums extractius, fil de Clara absent des del capítol
  2, pregunta/misteri del final, suggeriments marcats, autoria
  Albert caps. 1–2 / Dídac caps. 3–4 (metadada + marca `[Autor: …]`),
  decisió declarada no verificada, 23 proves exactes.
- Ganxo amb univers fet a mà i amb univers **real** de
  `libro_completo.analizar_libro` sobre el mateix text: personatges
  per capítol sense inventar-ne, proves exactes.
- Ganxo *Consumo*: no narratiu, zero personatges, fils de tema,
  suggeriment de no forçar esquema de novel·la, cap autoria
  atribuïda. Ganxo teatre i assaig. Sense text → error honest.
  Ganxo en català amb capçaleres en català.
- Regressió: `pruebas_libro_completo.py` 83/83 i
  `pruebas_asesor_libro.py` 55/55 continuen verdes (no s'ha tocat
  cap mòdul existent).

## Límits honestos

- **Regles i lèxic, no lectura semàntica.** Un document híbrid pot
  sortir amb l'ordre dels dos gèneres intercanviat (l'exemple
  *Consumo* surt autoajuda + prosa poètica perquè els imperatius hi
  pesen molt; amb menys consell directe sortiria poesia/prosa +
  autoajuda). Per això es retornen els gèneres ordenats amb punts i
  l'autor confirma: el que no ha de passar mai és forçar novel·la, i
  això està provat.
- Novel·la contra relat es decideix per capítols/extensió: un
  fragment curt de novel·la sense encapçalaments pot sortir relat
  (o a l'inrevés un relat llarg amb capítols). La confiança ho
  reflecteix només en part; és correcció de l'autor.
- Lèxics tancats: un assaig sense connectors típics o una autoajuda
  sense imperatius poden caure a prosa poètica/altre. Millor dubtós
  que fals.
- El ganxo no entén la trama: resums extractius, fils per presència/
  absència, preguntes i temes per lèxic. Una promesa narrativa sense
  pregunta ni misteri declarat no es detecta; un personatge absent
  pot ser una decisió artística (per això és fil `inferida` i
  suggeriment, no error, i les decisions declarades hi van al costat).
- Autoria només amb metadada o marca explícita: no s'atribueix per
  estil, mai.
- Els índexs de capítol de l'univers de `libro_completo` són de
  secció; si el coordinador passa capítols que no coincideixen amb
  les seccions de l'univers, la presència per capítol pot no quadrar
  (les proves que no quadren es descarten, no s'inventen). Passar
  els capítols en el mateix ordre/granularitat que les seccions.
- Encara no provat amb documents reals sencers (el *Consumo del
  pensar* real, una obra de teatre real, *El vuelo*): és el pas
  següent amb Albert abans de connectar-ho a la interfície.
