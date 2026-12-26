# Semàfor visual de LibraryDS — 2026-12-23

Petició d'Albert: «a la gent li agrada veure les coses visualment.
Verd = correcte, taronja = alerta, vermell = alguna cosa està
malament», amb un entorn amigable i **iconografia pròpia, càlida i
reconeixible de LibraryDS, no genèriques d'estoc**, també als estats
semàfor. Treball en local (`~/workspace/libraryds-audit/`), **sense
desplegar**; versió intacta (4.3.0). Còpia prèvia dels fitxers tocats
a `backup-20261223-semafor/`.

## El component (una sola font de veritat)

- **`frontend/semafor.js`** (nou, es carrega després d'`i18n.js` i
  abans de `script.js`/`escritor.js`): `LDSemafor.badge(nivel, extra)`,
  `leyenda()` i els criteris `nivelConfianza / nivelSeveridad /
  nivelGravedad / nivelConteo / nivelPuntuacion / nivelFuncion`.
  Cap pantalla inventa el seu criteri de colors.
- **Icones pròpies en SVG amb acabat editorial professional**
  (correcció d'Albert el mateix dia: «No em creis icones dibuixades
  a mà com d'un nen petit» — la primera versió, de traç gruixut, es
  va descartar): graella de 24, **línia fina (1,6)**, geometria
  neta i simètrica, i llum subtil (ompliment suau del mateix color;
  la flama del fanalet plena). Motius de taller de llibres, cap
  símbol d'estoc ni clipart:
  - 🟢 **Correcte** — fulla amb la nervadura central fina.
  - 🟠 **Alerta · revisa** — fanalet de lectura simètric, amb
    costelles i la flama encesa.
  - 🔴 **Malament · corregeix** — segell de doble anell amb la creu.
  El badge acompanya amb tipografia neta (vora fina d'1 px, pes 650).
  Detall a `docs/semafor-captures/icones-detall.png`.
- **Mai només color** (accessibilitat/daltonisme): cada badge porta
  icona + etiqueta de text + `aria-label`; la forma també codifica
  (fulla / fanalet / segell) i la vora canvia (sòlida / discontínua /
  gruixuda). Si `semafor.js` no carregués, queda l'etiqueta de text.
- **CSS reutilitzable** al final de `frontend/style.css`
  (`.lds-sem`, `.lds-sem--ok/alerta/error`, `.lds-sem-leyenda`,
  `.lds-sem-lista`, `.lds-sem-aviso--*`, variables `--sem-*`),
  amb `forced-colors` i impressió.
- **Contrast mesurat** (prova automàtica): text/fons 6,71:1 (verd),
  7,32:1 (taronja), 7,82:1 (vermell) — tots ≥ 4,5:1; vora/fons
  4,31 / 4,02 / 5,49:1 — tots ≥ 3:1.
- **i18n**: 17 claus noves `sem_*` en ca/es/en amb paritat exacta i
  mateix ordre (diccionaris 1460 → 1477 claus). La llegenda es
  repinta sola en canviar l'idioma (observador d'`i18n.js`).

## Criteris de nivell (dades reals → color)

| Dada | Verd | Taronja | Vermell |
|---|---|---|---|
| Confiança | ≥ 70 % | 45–69 % o dubtosa | < 45 % |
| Severitat de l'assessor | sense avisos | moderada / menor | crítica |
| Gravetat (qualitat) | sense troballes | mitjana / baixa | alta |
| Correcció | 0 errors i 0 suggeriments | només suggeriments | errors |
| Puntuació d'indicador | ≥ 7/10 | 5–6,9/10 | < 5/10 |
| Estat de funció | actiu/disponible | desactivat/sense configurar | fallada |
| Progrés | completat | en curs | error |

Nivell desconegut o confiança nul·la cauen a **alerta**, mai a verd.

## On s'aplica

- **Llegenda** sempre visible sota la navegació (`index.html`,
  `#lds-semafor-leyenda`), en l'idioma actiu; en mòbil s'amaguen les
  descripcions i queden els tres badges.
- **Anàlisis** (`script.js`): indicadors editorials i diagnòstic
  global (badge amb la puntuació), checklist de coherència
  (substitueix el `⚠️/✓` sol), confiança de l'anàlisi IA, confiança
  del detall literari i confiança de l'idioma detectat.
- **Correcció** (`script.js`): recompte d'errors/suggeriments,
  categoria de cada suggeriment (ortografia = vermell, resta =
  taronja), avisos del motor, sense text, en curs i error de
  servidor; també el resultat d'ortografia del ribbon.
- **Assessor** (`escritor.js`): els avisos ja no surten com a JSON cru
  en un `<pre>`; resum amb recomptes per severitat i llista amb
  badge, què passa, per què importa, proves i correcció proposada.
  Sense avisos = badge verd «Sense avisos: tot correcte».
- **Gènere/confiança** (`escritor.js`): badge amb etiqueta del gènere,
  percentatge i nivell de confiança (si el motor el marca dubtós,
  mai verd), nota i comentari. També la confiança de les propostes
  d'importació.
- **Estat de funcions/progrés**: barra de progrés dels anàlisis
  («En curs»), estat guardat/guardant/error d'Escriptor, continuïtat,
  qualitat del manuscrit, avisos de traducció, i a Administració IA:
  motor local, Groq, IA en temps real, prova de model i proveïdors
  (substitueix el punt `■` de color sol per badge amb etiqueta).
- **Manual** (`frontend/manual/`): apartat «Com llegir els colors» al
  capítol 2 amb els tres badges i les mateixes icones; 8 claus
  `cap_semafor_*` en ca/es/en a `dic_manual.js` (el manual duplica
  els colors perquè no carrega `style.css`; la prova ho verifica).

## Evidència

- `backend/pruebas_semafor.py` (nova): **91 passades, 0 fallades** —
  paritat i ordre de claus, render real de `semafor.js` amb node en
  ca/es/en (icona + etiqueta + classe + llegenda), criteris de
  nivell, contrast WCAG i cablejat a les pantalles i al manual.
  Una fallada real trobada i corregida: confiança `null` sortia
  vermella; ara cau a alerta, i la bateria torna a passar sencera.
  També verifica l'acabat de les icones (línia fina, llum suau) i
  que les del manual són idèntiques a les de `semafor.js`.
- `backend/pruebas_manual.py`: **21 correctes, 0 fallos**.
- `node --check` net a `semafor.js`, `script.js`, `escritor.js` i
  `dic_manual.js`.
- Captures amb Chromium headless i el CSS/JS reals:
  - `docs/semafor-captures/semafor-ca-es-en.png` — llegenda, correcció,
    gènere/confiança, en curs/completat i avisos de l'assessor en
    ca/es/en (icones redibuixades més grans després de veure la
    primera captura: el segell semblava un ull; i refetes amb
    acabat professional després de la correcció d'Albert).
  - `docs/semafor-captures/manual-semafor.png` — apartat del manual.
  - La llegenda a l'`index.html` real servit en local es va verificar
    al DOM renderitzat («Cómo leer los colores» + badges); la
    captura de portada no serveix d'evidència perquè la pantalla
    d'accés la tapa, i s'ha esborrat.
- No executat: `backend/pruebas_i18n.py` importa l'app Flask i en
  aquest entorn no hi ha Flask (`ModuleNotFoundError`); la paritat de
  diccionaris que comprova queda coberta per `pruebas_semafor.py`.
  Tampoc s'ha provat amb sessió real ni al mòbil d'Albert: pendent de
  la seva ullada en desplegar.

## Fitxers tocats

Nous: `frontend/semafor.js`, `backend/pruebas_semafor.py`, aquest
document i `docs/semafor-captures/`.
Modificats: `frontend/index.html`, `frontend/style.css`,
`frontend/script.js`, `frontend/escritor.js`,
`frontend/idiomas/{ca,es,en}.json`, `frontend/manual/index.html`,
`frontend/manual/dic_manual.js`.
