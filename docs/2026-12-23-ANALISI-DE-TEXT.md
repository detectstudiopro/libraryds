# LibraryDS — Anàlisi de text estil examen d'institut

Data: 23 de desembre de 2026 (nit del 22 al 23)
Estat: **local, API pura per al coordinador**. No s'ha editat `app.py`,
`escritor.py` ni el frontend; res desplegat, producció intacta.

## Què és

Nova funció estrella: donat un text en català, castellà o anglès,
produeix un **comentari de text complet com el d'un examen**
(«Desenvolupa el tema»), redactat en paràgrafs en l'idioma del text,
més l'estructura de dades que el sosté. Deu seccions:

1. Tema i subtemes · 2. Intenció de l'autor («vol dir X per això i per
això», amb obertura i tancament citats) · 3. Estructura
(obertura/desenvolupament/tancament) · 4. Narrador i veu ·
5. Personatges · 6. Espai i temps · 7. Estil i recursos ·
8. To i registre · 9. Context · 10. Interpretació desenvolupada i
conclusió.

No duplica els motors existents: `literario_analisis.py` fa recomptes i
capes de tot el llibre i `editorial_analisis.py` lingüística i
continuïtat; això és el comentari d'un text concret.

## Mètode (motor local extractiu/regles)

- **Tema/subtemes:** camps semàntics ca/es/en (amor, mort i pèrdua,
  temps i memòria, llibertat, solitud, por, esperança, poder i
  injustícia, natura, identitat) comptats per arrel de paraula — arrels
  curtes només com a paraula sencera o plural («mar» no compta dins
  «Marta», «sol» no dins «sobre»). El tema és el camp dominant i els
  subtemes els següents, amb els recomptes a la vista.
- **Recursos amb patrons conservadors ca/es/en:** comparacions
  (`com/como/like`, `semblava/parecía/seemed`, `tan…com/tan…como/
  as…as`, `como lágrimas del día`), metàfores candidates (còpula +
  vehicle metafòric: «era un mar»), personificacions candidates
  (subjecte inanimat just abans d'un verb humà: «el vent plorava»),
  hipèrboles (fórmules: «mil vegades»), ironia candidata (marcador
  positiu + context negatiu a la mateixa frase), antítesis
  (llum/foscor…), preguntes (possibles retòriques), exclamacions,
  al·literacions (tres inicials seguides), repeticions reals comptades
  (fora noms propis i auxiliars), anàfores (arrencades de frase
  repetides) i símbols candidats (objecte concret recurrent en
  paràgrafs diferents).
- **Narrador:** recompte de marques de primera/tercera persona i accés
  a la interioritat («sabia que…») com a candidat a omnisciència.
- **Personatges:** noms propis recurrents amb almenys una aparició que
  no sigui a principi de frase, amb mencions comptades.
- **Espai/temps:** lèxic de llocs i expressions temporals explícites.
- **To/registre:** lèxic positiu/negatiu, marcadors formals/col·loquials
  exactes, llargada mitjana de frase, puntuació expressiva.

## Regles de veritat

- Cada afirmació porta `tipo`: `evidencia` (amb cites), `interpretacion`
  (lectura raonada, marcada), `candidato` (metàfora/ironia/símbol/
  personificació/pregunta retòrica: a confirmar) o `no_encontrado`
  (buscat i no trobat; no s'inventa).
- Cada cita és verificable: `texto[inicio:fin] == fragmento`. Les
  proves ho comproven recursivament a tota l'estructura.
- **Context:** només anys explícits escrits al text. Sense dates, es
  diu que època/autor/moviment no són determinables des del fragment.
  Mai inferits de l'estil (provat amb Bécquer: no diu segle XIX).
- Llargada del comentari segons el text (`breve`/`estandar`/`extensa`,
  o automàtica per paraules): canvia quants recursos es comenten.

## Límits honestos

- És un motor de regles, no una lectura humana: el tema és el camp
  semàntic dominant (en empats, l'ordre és el del lèxic i els
  recomptes es mostren); una metàfora sense còpula ni vehicle conegut
  no es detectarà; la ironia fina sense marcador tampoc. Per això
  tot el dubtós neix com a **candidat**.
- La intenció i la interpretació són plantilles de lectura ancorades
  en obertura/tancament/tema reals, marcades `interpretacion`: són
  una bastida d'examen, no la veritat sobre l'autor.
- Personatges: només noms propis; veus sense nom no s'identifiquen.
- Rang: 120–120.000 caràcters; fora d'això, error explícit.

## API (per al coordinador)

```python
import analisis_texto as at

resultado, error = at.analizar_texto(texto, idioma=None, extension=None)
# idioma None -> detecció amb idiomas.detectar; 'ca'|'es'|'en'
# extension None -> automàtica; 'breve'|'estandar'|'extensa'
# error: 'texto_demasiado_corto' | 'texto_demasiado_largo' |
#        'idioma_no_soportado'
```

`resultado`: `idioma`, `extension`, `palabras`, `parrafos`,
`tema_principal`/`subtemas` (amb mencions i evidències), `personajes`,
`lugares`, `marcas_temporales`, `narrador`, `recursos` (tipus, estat,
nota, evidències), `tono_registro`, `contexto`
(`determinable` + pistes), `secciones` (les 10 seccions, cada
afirmació `{texto, tipo, evidencias, confianza}`) i
`comentario_redactado` (Markdown, paràgrafs, idioma del text).
Àlies català: `at.analitzar_text`.

Integració suggerida: ruta autenticada a `app.py` que cridi
`analizar_texto` amb el text enganxat o el capítol triat, mostri
`comentario_redactado` i, si es vol, les evidències en passar-hi per
sobre (inicis/finals ja venen calculats). Cap canvi de dades.

## Contracte IA externa (preparat, sense enviar res)

- `preparar_peticion_ia(texto, proveedor, modelo, coste_estimado,
  techo, confirmado, modo_privado)` → `(peticion, error)`. Bloquejos:
  mode privat (`modo_privado_bloquea_ia_externa`), sense confirmació,
  sense proveïdor/model, sense estimació/sostre, cost sobre el sostre.
  La petició declara proveïdor, model, cost, sostre, caràcters a
  enviar i l'esquema JSON exigit. **No envia res.**
- `validar_respuesta_ia(respuesta, texto)` → `{aceptadas, rechazadas}`:
  només seccions i tipus coneguts; `evidencia`/`candidato` exigeixen
  cita exacta (`texto[inicio:fin] == fragmento`); cita inventada o
  desplaçada, afirmació sense cita i secció desconeguda es rebutgen
  amb motiu. Provat amb resposta simulada.

## Fitxers

- `backend/analisis_texto.py` — motor + redacció + contracte IA.
- `backend/pruebas_analisis_texto.py` — proves (47 OK, 0 fallos).
- `docs/exemple-analisi-text.md` — exemple complet generat.
- Aquest document.

## Proves executades

`python3 backend/pruebas_analisis_texto.py` → **47 OK, 0 fallos**:

- ca/es/en amb recursos plantats (comparació, metàfora, personificació,
  hipèrbole, antítesi, repetició, pregunta): detectats, idioma
  detectat, personatge principal, tema amb evidència, comentari en
  l'idioma amb les 10 seccions, afirmacions marcades, metàfora com a
  candidata i **totes les cites exactes** a tota l'estructura.
- Domini públic: Bécquer, Rima LIII (fragment) — comparació «como
  lágrimas» i exclamació detectades; context no inventat.
- Context explícit: text amb «1936» → determinable amb la pista citada.
- Límits: text curt/llarg/idioma no suportat rebutjats; text pla
  administratiu analitzat sense inventar context.
- IA externa: els cinc bloquejos i la validació amb resposta simulada
  (accepta la bona i la interpretació; rebutja cita inventada, sense
  cita i secció desconeguda).
