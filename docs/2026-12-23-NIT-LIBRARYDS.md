# LibraryDS — Nit del 22 al 23 de desembre de 2026

**Tot local. Producció v4.2.0 intacta. Res desplegat, res enviat fora,
res al Mac d'Albert.** Còpia prèvia: `backup-20261223-nit/` (8,9 MB).
Albert es lleva a les 4:45; això és el que trobarà.

## Resum en una frase

Les fases 2-6, l'anàlisi de text estil examen, el detector de gènere,
el ganxo per a coautors i les recomanacions setmanals estan construïts
i provats en local, integrats amb rutes i un panell a Escriptor →
Assistent → Anàlisi («Llibre sencer, assessor i anàlisi de text · prova
local»), i la repassada de totes les anàlisis ha corregit el català i
dues dades falses d'autoria/estadístiques. Falta el seu vistiplau per
desplegar i provar amb els seus llibres reals sencers.

## Fase 2 — Llibre sencer ✅ local
`backend/libro_completo.py` (1.888 línies). Importa DOCX/EPUB/TXT/MD,
divideix índex/pròleg/parts/capítols/epíleg, analitza capítol a capítol
amb progrés real i errors per capítol sense aturar el llibre, parcials
conservats, pausa/represa via estat JSON amb empremta.
**Proves: 83/83** (ca/es/en multi-capítol, DOCX/EPUB generats,
pausa/represa idèntica a una passada, evidència falsa rebutjada).
Mesura: 30 capítols/27.630 paraules en 2,2 s, 1.828 proves vàlides.
Detall: `2026-12-23-FASE2-3-LLIBRE-UNIVERS.md`.

## Fase 3 — Univers complet ✅ local (extractiu, honest)
Personatges/llocs sense duplicats amb presència i evolució per capítol,
edats explícites, descripcions amb prova exacta, objectes candidats,
relacions explícites + coaparició marcada inferida, cronologia sense
inventar dates, documentació extractiva, gènere candidat o cap.
Tot explícit/inferit/dubtós amb confiança i porta de veritat
`text[inici:fi]==fragment`. **Límit:** no és semàntic; no inventa
personalitat ni motivacions. Això necessita motor semàntic i decisió
de privacitat d'Albert.

## Fase 4 — Assessor ✅ local
`backend/asesor_libro.py`. Incoherències conservadores amb proves
enfrontades i correcció exacta: edat que canvia, nom de dues maneres,
dates impossibles o que no quadren, dos llocs alhora només si és
explícit, objecte que canvia de mans sense entrega, recompte de grup,
personatge desaparegut (avís menor). Veu/persona/temps per capítol;
flashback/somni/carta/canvi de narrador = **recurs vàlid explicat, no
error**. Decisions acceptar/editar/rebutjar/intencional persistents;
intencional no es torna a avisar. **Proves: 55/55.**
Detall: `2026-12-23-FASE4-ASSESSOR.md`. **Pendent:** mesurar falsos
avisos amb un manuscrit real sencer abans de connectar-ho del tot.

## Fase 5 — Ajuda creativa ✅ local (sense enviar res)
`backend/ayuda_creativa.py`. Límit dur 4.000 paraules (mai la novel·la
sencera). Local: canvi de persona/temps marcat «esborrany mecànic» amb
diff; reescriptura/POV = `necesita_motor` amb diagnòstic, sense fingir
literatura. Extern: flux preparat amb confirmació proveïdor/cost/sostre
i bloqueig en mode privat, **provat amb simulacions, res enviat**.
Res s'insereix sense aprovació; registre del fragment acceptat.

## Fase 6 — Sortida editorial ✅ local
`backend/salida_editorial.py`. Vista lectura paper/EPUB amb fidelitat
declarada (què és fidel, què aproximat), avisos de maquetació, EPUB 3
real generat (no validat amb epubcheck/KDP: no disponibles), portada
tipogràfica/minimalista local amb contrast WCAG mesurat i miniatura,
peces de llibre (pròleg, carta als lectors, sinopsi extractiva amb
evidència, contraportada, dedicatòria...). Exemples a
`docs/exemples-fase6/`. **Proves fases 5+6: 67/67.**
Detall: `2026-12-23-FASE5-6-CREATIVA-EDITORIAL.md`.

## Anàlisi de text estil examen ✅ local
`backend/analisis_texto.py`. Comentari complet en 10 seccions en
l'idioma del text: tema/subtemes, intenció de l'autor amb evidència,
estructura, narrador, personatges, espai/temps, estil i recursos
(metàfores/comparacions/símbols/ironia/repeticions amb exemples citats
exactes), to/registre, context (mai inventat), interpretació
desenvolupada i conclusió com un examen. Cada afirmació amb cita o
marcada interpretació/candidat. **Proves: 47/47**, inclòs Bécquer
(domni públic) sense inventar context. Exemple:
`docs/exemple-analisi-text.md`. Detall: `2026-12-23-ANALISI-DE-TEXT.md`.

## Afegits d'Albert
- **Ganxo per a coautors** (`gancho_coautores.py`): on som, què ha
  passat, fils oberts i com continuar (suggeriments marcats), autoria
  si hi ha marques, decisions. Pensat per a llibres de diversos autors.
- **Recomanacions setmanals** (`recomendaciones.py`): 21 clàssics de
  domini públic ca/es/en amb ganxo d'anàlisi, rotació determinista
  sense repetir, opt-in/out. **Res s'envia**: activar enviaments és
  decisió d'Albert. Proves 42/42.
- **Gèneres més enllà de la prosa** (`genero_documento.py`): novel·la,
  relat, poesia, prosa poètica, assaig, autoajuda, teatre, memòries,
  infantil, tècnic, dubtós; amb pla d'anàlisi segons gènere. Proves
  gènere+ganxo: **65/65**. Detall: `2026-12-23-GENERE-I-GANXO.md`.

## Prova real amb els esborranys de Dídac (només local)
Albert va pujar **esborranys sense corregir** dels dos llibres del seu
fill Dídac Ruiz Aguilar. **No són les versions publicades**; les finals
les té Dídac. Text no enviat fora ni citat en llarg aquí.
- *Consumo del pensar* (esborrany, 90 pàg., 8.348 paraules, castellà):
  gènere detectat **poesia + autoajuda (híbrid, confiança 0,61)**,
  pla poètic/temes-consells, **sense forçar esquema de novel·la**
  (`extraer_entidades=False`). La primera passada el deia teatre
  (títols de poema en majúscula semblaven parlants): corregit exigint
  parlants repetits o actes, i reprovat.
- *Esa página final* (esborrany, 256 pàg., 31.466 paraules): gènere
  **novel·la** (0,64) amb relat segon; els salts de línia del PDF
  semblaven vers i es va corregir el pes quan hi ha capítols i diàleg.
- Correcció sobre els esborranys: *Consumo* 74 marques (58 repeticions
  —en poesia moltes seran anàfora volguda, fals positiu a vigilar—,
  12 puntuació, 2 gramàtica, 2 ortografia); *Esa página final* 68
  marques (31 tipografia, 14 puntuació, 13 llenguatge, 9 gramàtica,
  1 ortografia). És a dir: detecta errades d'esborrany, amb el
  soroll dit honestament.

## Repassada completa de les anàlisis ✅ amb correccions
Detall sencer: `2026-12-23-REPASSADA-ANALISIS.md`. Llibres de domini
públic petits a /tmp (2,5 MB) i temporals esborrats.
- Les correccions de la 4.1.0 aguanten (pretèrit real, escenes 100 %,
  mencions exactes, capítols 126/126 al Quixot editorial/literari).
- **El català era el problema gros, corregit en local:** detecció
  d'idioma (novel·la ca ja no surt «español 92,5 %»), ¿/¡ opcionals en
  català (3 falsos errors → 0), «la Marta» visible com a nom,
  traducció que detectava tot el català com a castellà, etc.
- **Dues dades falses d'`app.py` corregides pel coordinador:**
  connectors d'autoria per paraula sencera (Dickens 2.307 falsos → 0),
  capítols sense deduplicar per número + Tratado/Stave, paraules
  freqüents fusionades, regex ca/en amb greves/ç/apòstrof, oracions
  amb cometes de tancament. Tests ¿/¡ actualitzats: **120/120**.
- **Fatiga Quixot sencer (383.633 paraules):** estadístiques 0,5 s,
  editorial 67 s, literari 13,6 s, autoria 22,4 s, correcció 33,4 s
  (≈136 s total). Amb llibres molt llargs cal avís de temps.
- **Traducció, etiqueta honesta:** detecció/parells/límits verificats;
  **qualitat NO verificada** sense motor real en local. La prova
  es→ca en producció amb el judici d'Albert continua pendent.
- Pendents de la repassada: llegibilitat per idioma o avís, gramàtica
  catalana gairebé inexistent (0/6 plantats), correcció en clàssics
  que proposa canvis dolents, falta `backend/datos/` en local per
  verificar ortografia/concordança.

## Integració feta pel coordinador
Rutes autenticades i aïllades per propietari/llibre a `app.py`:
`libro-completo` (fitxer, progrés+univers, l'estat amb text no viatja
al navegador), `asesor`, `analisis-texto` (+gènere i pla), `gancho`,
`creativa`, `salida-editorial`, `recomendacion-semanal`. Panell a
Escriptor → Assistent → Anàlisi amb botons i resultat; i18n ca/es/en
1.455 claus amb paritat. **Proves d'integració: 21/21**
(`pruebas_nit_integracion.py`: 401/404, mode privat, llesca 1 viva).

## Proves executades aquesta nit (resum)
Llibre/univers 83/83 · assessor 55/55 · creativa/editorial 67/67 ·
anàlisi de text 47/47 · gènere/ganxo 65/65 · recomanacions 42/42 ·
integració 21/21 · llesca 1 36/36 · Escriptor 66/66 · v4.0.5 verd ·
correcció v4.10 120/120 · editorial 111/0 · `node --check` ok.
`pruebas_idiomas` 32/2 (falta lèxic local, preexistent).

## Què necessita decisió d'Albert
1. Desplegar aquesta nit com a prova controlada (com la llesca 1) o
   seguir local.
2. Motor semàntic per a descripcions/evolució/relacions de veritat i
   reescriptura literària: proveïdor, privacitat i sostre de cost.
3. Provar amb *El vuelo* sencer i el *Consumo* real per mesurar falsos
   avisos de l'assessor i del gènere.
4. Activar o no enviaments de recomanacions setmanals.
5. Invertir o no en gramàtica catalana i llegibilitat per idioma.
6. Prova de traducció en producció i judici de qualitat.

## Com provar-ho ell (local, quan digui)
Escriptor → Assistent → Anàlisi → panell «Llibre sencer, assessor i
anàlisi de text · prova local»: pujar un DOCX/EPUB/TXT, o prémer
Assessor / Anàlisi de text / Ganxo sobre els capítols del llibre.
