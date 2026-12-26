# LibraryDS — Fase 4: assessor personal del llibre

**Data:** 23 de desembre de 2026 (nit del 22 al 23)
**Estat:** mòdul local construït i provat. **No desplegat.** No s'ha tocat
producció, ni `app.py`, ni `escritor.py`, ni el frontend, ni el Mac
d'Albert. El coordinador connecta l'API quan toqui.

Fitxers nous:

- `backend/asesor_libro.py` — motor local de regles, funcions pures.
- `backend/pruebas_asesor_libro.py` — 55 proves executades, 0 fallades.

Segueix el disseny de `2026-12-22-DISSENY-OU-LIBRARYDS.md`, secció 5
(assessor) i 4.1 (veu/persona/temps), i la mateixa porta de veritat que
`importacion_escritor.py`: cap avís surt sense proves exactes
`texto[inicio:fin] == fragmento`.

## Principis

- **Local i determinista.** Sense IA externa, sense xarxa, sense fitxers.
  Mateixa entrada, mateixa sortida.
- **Conservador.** Només s'avisa del que les regles poden sostenir amb el
  text a la mà. Millor pocs avisos certs que molts de falsos.
- **Error probable vs misteri possible.** Cada avís porta
  `interpretacion`: `error_probable`, `posible_misterio_intencionado` o
  `posible_error` (veu sense senyal). Els canvis amb senyal de flashback,
  somni, carta, canvi de narrador o escena paral·lela van a `recursos`
  com a recurs narratiu vàlid explicat; **no són avisos d'error**.
- **Decisió de l'autor persistent.** Acceptar/editar/rebutjar/intencional
  és un estat JSON serialitzable. El que es marca intencional (o rebutjat,
  acceptat, editat) no es torna a avisar en reanalitzar; es compta a
  `resumen.silenciados_por_decision`. L'`id` de cada avís és estable
  entre reanàlisis (categoria + clau semàntica, no posicions).

## Què detecta

Tot en català, castellà i anglès, amb els textos de l'avís en l'idioma
del llibre (o en `idioma_avisos` si es demana un altre).

1. **Edat que canvia sense pas de temps declarat** (`continuidad`).
   Edats explícites lligades a un nom («Andrea, de 19 anys», «tenía
   diecinueve años», «was 24 years old»; xifres i paraules, compostos
   inclosos: vint-i-quatre/veinticuatro/twenty-four). Disminuir sense
   senyal de flashback és crític; augmentar ≥2 anys sense pas declarat
   suficient («cinc anys després», «pasaron tres años», «years later»)
   és moderat. Augmentar 1 any no s'avisa: un aniversari no declarat és
   plausible. Edat menor amb senyal de flashback/somni/carta a prop →
   recurs vàlid, no error.
2. **Nom escrit de dues maneres** (`nombres`). Variants properes
   (distància d'edició 1, o 2 en noms llargs) amb una forma consolidada
   (≥3 aparicions) i l'altra rara (≤2), o variants que només difereixen
   en accents. Si les dues formes són personatges coneguts diferents
   (passats a `entidades`), no s'avisa.
3. **Dates contradictòries** (`fechas`).
   - Dia de la setmana que no quadra amb la data («lunes 12 de marzo de
     2024», que era dimarts) — comprovat amb el calendari real.
   - Data inexistent («31 de febrero»).
   - Dues dates (o anys) de naixement del mateix personatge.
   - Edat dita que no quadra amb l'any de naixement i un any explícit
     de l'escena (marge d'1 any).
4. **Personatge en dos llocs alhora** (`continuidad`, crític, marcat com
   a possible misteri intencionat). Només quan el text ho diu de forma
   explícita i simultània («Marc era a Girona i, al mateix temps, Marc
   també era a Barcelona»). Sense simultaneïtat declarada, no s'infereix.
5. **Objecte que canvia de propietari o de lloc** (`continuidad`,
   possible misteri). Només afirmacions explícites («la clau era de
   Marc» → «la clau era de Clara»; «the key was in Girona» → «in
   Barcelona») sense cap entrega/moviment explicat entre mig (si hi ha
   «va donar la clau», no s'avisa). Si es passa `entidades.objetos`,
   només es vigilen aquests objectes.
6. **Recompte de grup que no quadra** (`continuidad`). «Els quatre
   amics —Marc, Clara i Joan—», «los cuatro…», «the four friends —…—»:
   nombre declarat contra noms enumerats a la mateixa frase. La
   correcció proposa el nombre correcte en l'idioma del text.
7. **Personatge que desapareix** (`fils`, avís menor, no error). Amb
   ≥8 capítols: personatge presentat (conegut o recurrent) absent
   ≥5 capítols (o un terç del llibre) fins al final. Si el text diu que
   ha mort a prop d'una menció, no s'avisa. La correcció proposa una
   frase de record/tancament inserida després de la seva última
   aparició, o marcar-ho intencionat.
8. **Veu, persona i temps verbal** (`voz`). Per capítol:
   primera/tercera persona i present/passat dominants amb recompte
   (`voz_por_capitulo[].conteo`), excloses les cites de diàleg perquè no
   contaminin la veu narrativa. Només s'afirma dominant amb senyal clar
   (≥5 marques i ≥62 %). Canvis entre capítols i dins del capítol
   (blocs de paràgrafs amb senyal clar):
   - amb senyal de flashback («feia anys», «recordava», «años atrás»,
     «years earlier», «remembered»…), somni, carta/diari, canvi de
     narrador o escena paral·lela → `recursos`, explicat com a recurs
     vàlid, **no error**;
   - sense cap senyal → avís moderat `posible_error`, amb proves dels
     dos costats i correcció proposada (inserir transició que declari
     el canvi, o harmonitzar).

Cada avís porta: `id`, `severidad` (`critica`/`moderada`/`menor`),
`categoria`, `interpretacion`, `que_pasa`, `por_que_importa`, `pruebas`
enfrontades (capítol, `inicio`, `fin`, `fragmento` exacte, `huella`),
`correccion` (`tipo`: `sustituir`/`insertar`, `descripcion`, `donde`
amb l'àncora exacta i `fragmento_original`, `texto_propuesto`),
`efecto_secundario`, `acciones`
(`aceptar`/`editar`/`rechazar`/`intencional`) i `estado`.

## Què NO detecta (honest)

Això és un motor de regles locals, no una lectura semàntica. No detecta:

- Incoherències que exigeixen entendre el significat: trets físics que
  canvien («ulls verds» → «ulls blaus») si no segueixen els patrons
  explícits de dalt, coneixement que un personatge no hauria de tenir,
  motivacions que canvien sense causa, arcs plans, veus iguals,
  promeses narratives sense resposta, escenes duplicades en contingut,
  girs sense preparació. Això és feina del motor semàntic (fase amb
  proveïdor autoritzat), no d'aquest mòdul.
- Edats, dates o propietats dites amb pronoms o sense nom a prop
  («ella tenia 24 anys» sense nom a la frase), o amb formes no
  previstes («rondava la vintena», «a punt de fer-ne vint-i-cinc»).
- Dos llocs alhora inferits de cronologies paral·leles entre capítols
  sense simultaneïtat declarada al text.
- Objectes amb article indefinit, amb adjectius entre article i nom
  («la vella clau era de…»), o anomenats amb sinònims («la clau» /
  «la llave» dins del mateix llibre no es relacionen).
- Recomptes de grup sense enumeració de noms a la mateixa frase
  («els quatre van entrar» sense llista no es pot comprovar).
- Variants de nom amb més distància que la prevista, diminutius i àlies
  (Andrea/Andy no es fusionen ni s'avisen: correcte, són decisió de
  l'autor), ni noms compostos complets (es treballa amb el primer nom).
- Persona/temps en capítols curts o amb poc senyal: torna `null` amb el
  recompte, no una certesa falsa. El recompte és per lèxic i sufixos
  segurs; verbs irregulars no llistats no compten. Diàleg sense cometes
  ni guió pot contaminar una mica el recompte.
- Fils oberts que no siguin desaparició de personatge (objectes,
  promeses, subtrames).
- Res d'estil, editorial, so d'IA ni correcció lingüística: són altres
  motors existents; aquest mòdul només és continuïtat + veu.

Falsos positius possibles, assumits i mitigats: un misteri intencionat
(doble, objecte que canvia de mans en secret) s'avisarà una vegada com
a `posible_misterio_intencionado`; marcant-lo intencional no torna.
Una variant de nom pot ser un personatge secundari real amb nom semblant;
per això s'exigeix forma consolidada contra forma rara.

## API (funcions pures, `backend/asesor_libro.py`)

```python
import asesor_libro

resultado = asesor_libro.analizar_libro(
    capitulos,                 # [{"id","titulo","texto","idioma"?}, ...] o [str, ...]
    idioma=None,               # "ca"|"es"|"en"; si None, es detecta
    entidades=None,            # {"personajes":[...],"lugares":[...],"objetos":[...]}
    decisiones=None,           # estat de aplicar_decision()
    idioma_avisos=None,        # idioma dels textos; per defecte el del llibre
)
# -> {"idioma", "motor": "local_reglas", "avisos": [...],
#     "recursos": [...], "voz_por_capitulo": [...], "resumen": {...}}
# Tot JSON-serialitzable.

estado = asesor_libro.estado_vacio()
estado = asesor_libro.aplicar_decision(estado, aviso_id, "intencional",
                                       nota="És un misteri del llibre")
# accions: "aceptar" | "editar" (texto_editado=...) | "rechazar" | "intencional"
# No muta l'estat d'entrada; llança ValueError si l'acció no és vàlida.

voz = asesor_libro.voz_capitulo(texto, "ca")
# -> {"persona","confianza_persona","tiempo","confianza_tiempo","conteo"}

validos, rechazados = asesor_libro.validar_avisos(avisos, capitulos)
# Porta de veritat: cada prova ha de ser texto[inicio:fin] == fragmento.

nuevo_texto = asesor_libro.aplicar_correccion_texto(texto_capitulo, correccion)
# Verifica l'àncora exacta; si el text ha canviat, ValueError.
# Mai aplicar a cegues.
```

## Integració (per al coordinador, no fet aquí)

1. Endpoint nou a `app.py` (amb sessió i aïllament per propietari, com la
   resta d'Escriptor) que reculli els capítols del llibre en ordre,
   les entitats de les fitxes (`personaje`/`lugar`/`objeto`) i l'estat
   de decisions desat per llibre, i cridi `analizar_libro`.
2. Desar l'estat de decisions per llibre (JSON) quan l'autor prem
   acceptar/editar/rebutjar/intencional via `aplicar_decision`.
3. «Aplica» d'una correcció: còpia prèvia/versió del capítol, mostrar
   diferència abans/després, aplicar amb `aplicar_correccion_texto`
   (si l'àncora ja no coincideix, demanar revisió, no forçar) i
   reanalitzar. Tot això és del coordinador; aquest mòdul no escriu res.
4. Interfície: llista de feina a Assistent > Continuïtat amb proves
   enfrontades i les quatre accions, segons el disseny (secció 10).
5. Mode privat total: aquest motor és local, compatible sense canvis.

## Proves

`cd backend && python3 pruebas_asesor_libro.py` →
**55 proves correctes, 0 fallades** (executat la nit del 22 al 23 de
desembre de 2026).

Cobreixen, en català, castellà i anglès:

- error plantat detectat: edat 19→24 sense pas declarat (xifres i
  paraules), variant Katarina/Katerina, dues dates de naixement, dia de
  la setmana que no quadra, 31 de febrer, «els quatre»/«the four» amb
  3 noms, dos llocs alhora, objecte que canvia de propietari/lloc;
- no-error correcte: «cinc anys després» explica l'edat, entrega
  explicada de l'objecte, data correcta, text net sense cap avís;
- flashback (entre capítols i dins del capítol), somni en anglès i carta
  en castellà **no** marcats com a error i registrats com a recurs;
  canvi de temps sense senyal avisat com a `posible_error`;
- personatge que desapareix 8 capítols: avís menor de fil;
- intencional i rebutjat silenciats en reanalitzar, `id` estable,
  estat JSON-serialitzable, acció invàlida rebutjada;
- evidència exacta de totes les proves de tots els avisos i recursos
  (`texto[inicio:fin] == fragmento`), porta de veritat que rebutja una
  prova falsa, correcció aplicada que canvia només l'àncora i àncora
  trencada que no s'aplica a cegues;
- detecció d'idioma sense paràmetre i resultat JSON-serialitzable.

No provat encara: un manuscrit real sencer (p. ex. *El vuelo*) per
mesurar falsos avisos en text de veritat; és el pas següent abans de
connectar-ho a la interfície.
