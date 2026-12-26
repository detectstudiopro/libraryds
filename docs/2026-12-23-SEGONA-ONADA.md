# LibraryDS — Segona onada + auditoria forense (23/12/2026)

Tot en local a `~/workspace/libraryds-audit/`. **Res desplegat per
aquest flux** (la 4.3.0 la desplega el flux principal); llest per
desplegar com a prova controlada després de verificació. Cost 0 €,
res pesat resident, Mac d'Albert intacte. Dades reals: cada bloc
etiqueta verificat / no verificat; res donat per bo sense executar-ho.

## 1. Motor semàntic gratuït — `2026-12-23-MOTOR-SEMANTIC.md`
`backend/motor_semantico.py` + ruta autenticada. Privat total bloqueja
tot extern; fora només amb confirmació de proveïdor + sostre € i de
caràcters; mai failover silenciós. Cada afirmació amb cita literal +
àncora de nom + control de xifres o rebutjada; explícit/inferit marcat;
tot proposta pendent d'aprovació. Proves 64/64, 16 mentides plantades,
0 falsos positius. Motor real Groq (només sintètics): va inventar
«nou anys» citant «dinou» → control de xifres creat i reprovat;
evolució i reescriptura correctes; **relacions rendiment 0** amb Groq
(no produeix, però no menteix). No verificat: FreeInference/
Runcomputer/FreeLLMAPI en local, UI de decisions.

## 2. Prova real El vuelo / Consumo — `2026-12-23-PROVA-REAL-VUELO-CONSUMO.md`
Tot local, cap text fora. *El vuelo* sencer: abans índex de 88.245
paraules i 0 capítols (assessor net fals); després 30 capítols,
novel·la 0,89, univers 32 personatges/11 llocs/211 escenes, assessor
8 avisos `fils` menors classificats a mà (secundaris reals,
intencional probable). *Consumo* (esborrany): poesia+autoajuda amb
pla correcte sense forçar novel·la, 74 «capítols» de número de pàgina
corregits, assessor 6 falsos → 0. Contrast *El salto* 94 avisos → 4;
*Esa página final* 0 fals → 22 capítols i 2 fils menors.

## 3. Corpus de domini públic — `2026-12-23-CORPUS-PROVES.md`
16 llibres descarregats de veritat de Project Gutenberg (Oller, Víctor
Català, Maragall, Guimerà; Valera, Juan Ramón, Rodó, Quiroga, Darío,
Calderón; Carroll, Wilde, Allen, Marc Aureli, Blake, Joyce), 3,2 MB
amb manifest URL+SHA. Gènere exacte 7/16 → 12/16; avisos assessor
395 → 72; escenes 3.128 → 955 (encara inflades, declarat); diàleg de
teatre recuperat. Pendents: Oller pre-Fabra detectat castellà, 4
gèneres híbrids amb l'esperat segon, marques de correcció d'època.

## 4. Gramàtica ca, llegibilitat, traducció, recomanacions — `2026-12-23-LLENGUA-RECOMANACIONS.md`
Gramàtica catalana nova: plantats 36/36 (abans 0/6), 0 falsos
positius en corpus net variat ca/es/en; client LanguageTool honest
(sonda, sostre declarat, avís si no respon; **LT real de la VPS no
verificat**). Llegibilitat per idioma amb fórmula etiquetada
(Fernández-Huerta es, Szigriszt-Pazos ca adaptada declarada, Flesch
en). Traducció: intent local real fallat honestament (falten
dependències), **qualitat NO verificada**, instrument d'avaluació fet
i mostra perquè Albert jutgi amb motor real. Recomanacions: opt-in
persistent, 21 setmanes sense repetir, correu preparat i desactivat
per defecte (3 condicions), cap correu enviat. Bateria 49/49.

## 5. Auditoria forense UI — `2026-12-23-AUDITORIA-UI.md`
Playwright/Chromium real: 9 panells, ribbon 35 controls, 96 botons,
72 camps, manual 20 capítols ×3 idiomes. Greus corregits: UI queia a
castellà en arrencar (ara 10/10 ca/en), ribbon desalineat i amb
tooltip com a etiqueta (ara controls 44px alineats), 38 SVG propis
professionals substituint emoji d'estoc, Firma/Dibujo trencats
reparats, menú d'exportació traduït. Pendent honest: missatges del
backend en castellà dins UI ca/en, `vendor/` buit en aquest arbre,
ribbon amb scroll horitzontal a 1440px (decisió d'Albert).

## 6. Auditoria forense exportació/PDF/OCR — `2026-12-23-AUDITORIA-EXPORT-OCR.md`
10 formats d'exportació corregits (ODT era XML invàlid; PDF taula
retallat → A4 amb 80/80 files), importació DOCX/ODT/EPUB/PPTX/XLSX/
CSV/RTF/PDF corregida, injecció CSS tancada, edició PDF real nova
`pdf_editar.py` (fusionar/dividir/rotar/xifrar…; **no connectat
encara a endpoint/UI**), Stirling als endpoints actuals, OCR amb
CER/WER mesurats i millorats (columnes 0,535→0,013). No verificat:
Tesseract/WeasyPrint/Stirling viu en aquest entorn, visor amb
`vendor/` buit.

## 7. Auditoria forense admin/seguretat — `2026-12-23-AUDITORIA-ADMIN.md`
55 rutes admin amb permisos provats (anònim 401, free/pro 403),
bateria 95/95 (abans 64/95). Greus corregits: revocar Pro 404, admin
degradat a pro en activar Pro, reset sense revocar sessions, esborrar
usuari heretava llibres en recrear el nom, SMTP que esborrava la
contrasenya, URL FreeLLMAPI per subcadena (credencials a host aliè),
arxiu sense propietari servit a qualsevol, XSS a prèvia de correu.
Credencial transitòria no escrita enlloc. Pendents: UI models IA,
panell de trials, tokens en clar als JSON 0600.

## 8. Semàfor visual + iconografia professional — `2026-12-23-SEMAFOR-VISUAL.md`
Verd correcte / taronja alerta / vermell malament, icona+text+aria
(mai només color), llegenda ca/es/en, aplicat a anàlisis, assessor,
correcció, gènere, estat, manual i resultats. Icones pròpies
d'acabat editorial (fulla/fanalet/segell), contrast mesurat >6,7:1.
Proves 91/91 en la rerun d'integració.

## 9. Mapa visual de l'univers — `2026-12-23-MAPA-UNIVERS.md`
Escriptor → «Mapa de l'univers»: mapa SVG de relacions amb fletxes
etiquetades des de dades reals (explícit/inferit/dubtós per tipus de
línia), arcs/evolució, cronologia visual, estructura per capítols,
grans conflictes amb icona pròpia, temes amb evidència, llavors per
al llibre següent i semàfor d'escriptura (desenvolupar ara / tractar
amb cura / no precipitar) amb criteri i motiu per element. Editable
amb el manual protegit; sense dades, buit honest. Dades dels mapes
d'exemple no copiades com a cànon. Proves 60/60.

## Integració final executada pel coordinador
Rerun conjunt: motor semàntic 64/64 · llengua/recomanacions 49/49 ·
semàfor 91/91 · mapa 60/60 · admin forense 95/95 · corpus 14/14 ·
UI 14/14 · integració nit 21/21 · Escriptor 66/66 · llesca 1 36/36 ·
export/OCR forense 40 correctes, 1 fallada i 1 omesa en aquest
entorn (la bateria del bloc va donar 42/42 amb les seves dependències;
aquí falten Tesseract/vendor). i18n paritat 1.606 claus ca/es/en;
`node --check` net als JS nous. Versió local 4.3.0 intacta.

## Consum VPS esperat
Res resident nou. Gramàtica ca 2,8 s/83k paraules, llegibilitat 1 s,
motor semàntic ~ms de validació + 1 HTTPS per crida confirmada,
mapa amb cau per empremta, corpus 3,2 MB de proves (no cal pujar-lo).

## Què necessita judici d'Albert
1. Desplegar aquesta segona onada com a prova controlada.
2. Ullada visual: semàfor, icones, mapa de l'univers, ribbon (scroll
   horitzontal a 1440px sí/no).
3. Traducció amb motor real i el seu judici de qualitat.
4. Relacions semàntiques: Groq no en produeix; provar FreeLLMAPI de
   la VPS o acceptar coaparició marcada inferida.
5. Connectar `pdf_editar.py` i EPUB/portada a endpoint/UI.
6. Activar correus de recomanacions (ara desactivats) i panell de
   trials admin.
