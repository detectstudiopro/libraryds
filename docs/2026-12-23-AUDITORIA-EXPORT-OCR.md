# LibraryDS — Auditoria forense EXPORTACIÓ / PDF / OCR

Data: 2026-12-23 · Treball **en local** a `~/workspace/libraryds-audit/` · **No desplegat**

> Criteri d'Albert: «exportació en tots els formats de l'app i que es vegi
> exactament com l'original, no maquillatge; editar/canviar PDFs; OCR brutal
> detectant text; ni una opció sense provar; cost 0 € lleuger VPS».
> Nivell forense: cada exportació/OCR/PDF amb evidència executada i fidelitat
> mesurada. Res donat per bo sense provar-ho.

## 0. Resum honest

- **Exportació corregida i mesurada** en els 10 formats de l'app
  (txt, rtf, docx, odt, html, csv, xlsx, ods, png, pdf) amb un corpus ric
  (títols, negreta/cursiva/subratllat/tatxat, color, enllaç, accents
  çñàèéíòóúü·l, símbols —–…«»“”€→✓αβ🛼, alineació, cita, llistes niades,
  `ol start=5`, taula amb cel·la buida, imatge data-URL, hr, pre, sub/sup,
  paraula de 120 caràcters). Jutge extern: LibreOffice headless + `pdftotext`
  + render visual + validació XML/ZIP.
- **Importació corregida**: DOCX amb taula/capçalera/peu, ODT sense text
  esborrat ni nota duplicada, EPUB/PPTX/ODP, XLSX/ODS/CSV, RTF, PDF xifrat
  amb missatge clar.
- **Edició PDF real**: abans gairebé inexistent. Nou mòdul local
  `backend/pdf_editar.py` (pypdf, ja a requirements, 0 €) amb fusionar,
  extreure/dividir, rotar, esborrar/reordenar pàgines, metadades,
  xifrar/desxifrar i comprimir. **Provate a nivell de mòdul; encara no
  connectat a endpoint/UI** (altres agents tocaven `app.py`/frontend en
  paral·lel; connectar-ho és el pas següent, no s'ha fingit fet).
- **OCR mesurat CER/WER** ca/es/en amb RapidOCR local. Millores grans en
  text petit, columnes, factura i EXIF correcte. Límits reals queden:
  accents/ñ/€/«» del model xinès/anglès, Tesseract no verificat aquí,
  OCR de navegador no verificable (`frontend/vendor/` buit en aquest arbre).
- **Sense desplegar.** Cap credencial ni dada personal usada; corpus generat.

## 1. Inventari verificat

### Exportació
- `POST /api/exportar`: txt, rtf, docx, odt, html, csv, xlsx, ods, png, pdf
  via `backend/exportadores.py`.
- Exportació exacta: mateix format que l'original (o `original`) amb
  `doc_id` propi retorna l'original **byte a byte** (llegit al codi; no
  provat via API en aquesta auditoria).
- Frontend: documents pdf/html/png/docx/odt/txt/rtf + dades csv/xlsx/ods;
  traducció docx/pdf/html/odt; Consultes IA amb imatge png/jpg/webp per
  canvas i PDF client amb imatge incrustada.
- Escriptor: export JSON de dades de l'usuari, no formats de llibre.
- `backend/salida_editorial.py`: vista paper/EPUB, `generar_epub`,
  `generar_portada`, `piezas_libro`, `avisos_maquetacion`. **Només
  avisos+piezas estan connectats** a
  `/api/escritor/libros/<id>/salida-editorial`; EPUB/portada/vista de
  lectura **no són accessibles des de la UI** (només tests). Forat P0.

### Importació
txt, md, csv/xlsx/ods (`hojas.py`), docx (python-docx o fallback ZIP),
pdf (pypdfium2 → pypdf → OCR), rtf, odt/epub/pptx/odp
(`formatos_texto.py`), imatges png/jpg/jpeg/tif/tiff/jp2/j2k/j2c/webp/
bmp/gif/ppm/pgm + heic/heif si hi ha pillow-heif.

### Vista «Original»
PDF/DOCX via `frontend/visor-exacto.js` (pdf.js/docx-preview), ODT/ODP via
`maquetar.py`, xlsx/ods/csv com a quadrícula. EPUB/PPTX sense visor exacte.
**`frontend/vendor/` és buit en aquest arbre**: OCR de navegador, visor
PDF/DOCX i firma/dibuix no poden arrencar en local
(`/vendor/tesseract/tesseract.min.js → 404`, confirmat per bateria).
Si producció els té, no verificat des d'aquí.

### OCR (tres vies)
1. Servidor RapidOCR+pypdfium2 (`ocr_local.py`): 10 pàgines/doc, 200 ppp,
   45 s, 128 MB, 1 simultani, llindar 40 caràcters/pàgina.
2. Orquestrador (`ocr_orquestador.py`): RapidOCR o Tesseract TSV, columnes,
   idioma per regió, IA de visió NVIDIA opcional (envia retalls fora:
   cost/privadesa), PDF fins a 60 pàgines/900 s.
3. Navegador tesseract.js + pdf.js (`frontend/ocr.js`, spa/cat/eng) i
   Stirling opcional.
Pes: RapidOCR arrossega opencv/numpy/onnxruntime; les dependències de prova
van ocupar ~507 MB. En VPS petita és el cost real a vigilar (CPU/RAM/disk),
encara que sigui 0 € de tercers.

## 2. Matriu format × resultat (abans → després)

| Format | Abans (mesurat) | Després (mesurat) |
|---|---|---|
| TXT | Cel·la buida eliminada (columnes desplaçades), ol com a «-» | Numeració real 5/6, sangria niada, `>` cita, totes les cel·les, URL d'enllaç |
| RTF | Files enganxades, `\plain` matava títol, sense color/enllaç/imatge | Taula RTF real, colortbl, hyperlink, `\pict` png/jpeg; LibreOffice: 5/6 i taula |
| DOCX (python-docx) | ol començava a 1, niada aplanada, sense color/enllaç/imatge | Color, hyperlink, imatge, sub/sup, alineació, reinici ol; LO: 5/6 |
| DOCX mínim | `numPr` sense numbering.xml, esquema invàlid | numbering.xml bullet/decimal 9 nivells + `startOverride`, styles, rels, mitjans; LO: 5/6, subpunt ◦ |
| ODT | **XML invàlid** (`unbound prefix`); la pròpia app el rebutjava | Namespaces complets, estils per run, llistes amb start, `text:a`, imatge+manifest; XML vàlid, rellegit i maquetat per l'app; LO: 5/6 |
| HTML | `<thead>` sense `<tr>`, sense color/enllaç/imatge/blockquote/pre/sub/sup | thead>tr+tbody, color/font/mida/enllaç/imatge, llistes niades amb start; LO: 5/6 |
| CSV | Ignorava la taula HTML; `@SUM(...)` exportat com a fórmula | Font = taula HTML si n'hi ha; anti-injecció (`'=2+2`); BOM UTF-8 |
| XLSX | >26 columnes amb referències invàlides, tot text, fila 1 buida | Columnes AA…AD vàlides, números tipats (incl. 1.234,56), amples, freeze, capçalera negreta |
| ODS | Mateixos problemes de font/tipus | Float + capçalera, manifest; LibreOffice l'obre |
| PNG | Línies truncades a 34/52 caràcters, taules desaparegudes | Línies embolicades mesurant DejaVu, taules incloses, límit 220 línies declarat a la imatge |
| PDF propi | **MediaBox 387×842** amb taula, text retallat, paraules enganxades («ambnegreta»), taula 80 files només fins a «Fila 43», `→✓αβ🛼`→`?`, sense metadades/pàgines | **A4 595.28×841.89**, anchos AFM reals, transliteració explícita (`->`, `[ok]`, `alfa beta`, `[emoji]`), taula partida entre pàgines amb capçalera repetida (**80/80 files**), enllaços URI, imatge JPEG, peu «n / total», metadades UTF-16 (`Títol çñàè — prova`) |

Fidelitat declarada del PDF propi: Helvetica WinAnsi; fora de WinAnsi es
translitera, no es perd en silenci. WeasyPrint només si
`LDS_PDF_MOTOR=weasyprint` (no present aquí, no verificat).

### Importació (abans → després)
| Format | Abans | Després |
|---|---|---|
| DOCX | Taula desapareixia sencera; capçalera/peu perduts | Ordre real cos: paràgrafs+taules amb tabuladors; `[Encabezado: …]`/`[Pie: …]`; només-taula `Només\ttaula` |
| ODT | Text esborrat inclòs; nota duplicada sense marcar; `text:s/tab` enganxats | Sense tracked-changes/comentaris; nota una vegada `[Nota: …]`; espais/tabulador/salt; fila de taula amb tabuladors |
| EPUB | href `../fora.xhtml` perdut; portada `linear=no` inclosa; alt perdut | href normalitzat POSIX sense fragment; `linear=no` fora; `[imagen: alt]`; taula per files |
| PPTX | Ordre per nom de fitxer; notes perdudes | Ordre `presentation.xml`+rels; notes marcades `[Notas: …]` |
| ODP | Notes com a diapositiva; maqueta perdia `custom-shape` | Notes marcades; formes/grups recursius a maqueta |
| XLSX | Cel·les disperses desplaçades; data `46379`; booleà `1`; % `0.15`; ordre per fitxer | Posició per referència; data `23/12/2026`; `VERDADERO`; `15%`; ordre/noms via workbook rels; fórmula sense cache marcada |
| ODS | Covered-cell no comptada; repetits/date ignorats | Covered-cell com a buida, repetits acotats, date/boolean/time |
| CSV | UTF-16 escombraries amb NUL; cp1252 controls | UTF-16 BOM/sense BOM; cp1252 (`“cometes” €`); delimitador robust amb decimals `1.234,56` |
| RTF | Hex `\pict` com a text; taula `A1B1`; `\uc0` menjava caràcter; `\'93` control | `[imagen]`, `\cell`→tab, `\row`→salt, `\uc` respectat, `\'hh` cp1252, nota marcada |
| PDF | Xifrat petava amb `FileNotDecryptedError` cru | `ValueError` clar: «El PDF está protegido con contraseña… El archivo original no se ha modificado.» Corrupte també clar. Original intacte (SHA) |
| Maquetar ODT/ODP | Sense `styles.xml` petava; **injecció CSS** (`body{display:none}`) i `javascript:` conservat; herència ignorada | Guard `None`, whitelist CSS (color/font-weight/text-align/font-family), href només http/https/mailto/#, `parent-style-name` amb guarda de cicles, espais/`text:s`, colspan/rowspan/repetits, `;` a `.doc-papel`, límit imatge 12 MB, `<ol>` si l'estil és numerat |
| Salida editorial | uid només del títol (col·lisions), `modified` fix, marca d'imatge literal, títol amb cometes `&quot;` dins CSS, portada sense dpi | uid amb huella SHA títol+autor, modified=ara UTC, sense `dc:creator` buit, escape CSS del títol, portada dpi=(300,300), autor/subtítol que encongeix/embolicar, paleta validada |

Límits ZIP: membre descomprimit acotat a 64 MB a `formatos_texto.py`,
`hojas.py` i `maquetar.py` (zip-bomb).

## 3. Edició PDF: què es pot canviar de veritat

**Abans:** només descarregar original byte a byte, regenerar PDF des del
text de l'editor (no edita l'original) i fusió admin via Stirling si està
configurat. No hi havia split/rotate/reorder/extract/delete, metadades,
xifrat ni compressió locals. La firma dibuixada s'insereix com a `<img>` a
l'editor; el comentari «se exporta (DOCX/ODT/RTF/HTML la incrustan)» era
fals en el codi mesurat (sortia `[imagen]`; la reescriptura ho corregeix
per a imatges data-URL).

**Ara (`backend/pdf_editar.py`, provat):**
- `fusionar`, `extraer_paginas`, `dividir`, `rotar` (múltiples de 90),
  `borrar_paginas`, `reordenar`, `metadatos`, `cifrar`, `descifrar`,
  `comprimir` (no retorna un «comprimit» més gran que l'original en bytes),
  `info`. Entrada mai modificada; xifrat sense clau = error clar.
- **No fa** (declarat, no fingit): editar text dins la pàgina,
  anotar/ressaltar, redactar, signar criptogràficament, formularis.
- **Pendent:** connectar endpoint/UI amb permisos per usuari. No s'ha fet
  en aquesta passada per no xocar amb altres agents a `app.py`/frontend.

**Stirling:** endpoints del codi vell (`/api/v1/merge`, `/api/v1/ocr`,
`/health`) **no existeixen** a Stirling-PDF actual (verificat a la web
2026-12-23). Corregit a `POST /api/v1/general/merge-pdfs`,
`POST /api/v1/misc/ocr-pdf` (`languages=cat+spa+eng`, `ocrType=force-ocr`),
estat `GET /api/v1/info/status`, amb fallback antic només davant 404,
validació que la resposta és PDF, límit de mida i filename sanititzat.
Sense configurar: desactivat i honrat. **No provat contra un Stirling viu.**

## 4. OCR mesurat (CER/WER)

Corpus generat DejaVu Serif 44px (petit 20px), RapidOCR recent a
`.audit-tmp/deps` (producció pinna `rapidocr-onnxruntime 1.2.3`: els
números són indicatius, no garantia de producció). CPU 1.5 cores,
~3–10 s/imatge petita després de correccions.

| Cas | ocr_local abans | ocr_local després | orquestador abans | orquestador després |
|---|---|---|---|---|
| ca net | 0.034/0.132 | **0.034/0.132** | 0.034/0.132 (ca) | **0.034/0.132 (ca)** |
| es net | 0.052/0.222 | 0.052/0.222 | 0.052/0.222 (idioma «ca»!) | 0.052/0.222 (**es**) |
| en net | 0.016/0.057 | 0.016/0.057 | 0.016/0.057 | 0.016/0.057 |
| ca petit 20px | 0.193/0.921 | **0.028/0.105** | **1.0/1.0, 0 regions** | **0.028/0.105 (ca)** |
| ca sans/contrast/inclinat/borrós | 0.023–0.034 | 0.023–0.034 | similar | similar |
| ca EXIF foto | 0.71/0.868 | **0.034/0.132** (*) | 0.631/0.789 | **0.034/0.132 (ca)** (*) |
| ca dues columnes | 0.535/0.654 | **0.013/0.077** | 0.624/0.808 | **0.013/0.077 (ca,ca)** |
| ca factura/taula | 0.085/0.333 | 0.085/0.333 | 0.434/0.667 | **0.094/0.333** |

(*) El primer corpus EXIF era inconsistent (píxels girats CW amb EXIF 6);
amb EXIF correcte (8) i `ImageOps.exif_transpose`, l'ordre és el correcte.
Es documenta perquè l'evidència anterior no era vàlida per a aquest cas.

Correccions OCR: EXIF transpose, alfa sobre blanc, TIFF multipàgina,
ampliació si costat <1400px (text petit deixava de sortir pegat),
ordre de lectura per canal vertical (columnes) i files per solape real,
filtre de confiança baixa, dedup que no mata línies repetides legítimes,
`TAM_MIN_REGION` 24→10, idioma ca/es distingible (ñ/ç/l·l/àèò i paraules
funcionals), `contrastar()` usa Tesseract de veritat si hi és,
`analizar_pdf` en streaming pàgina a pàgina (abans ~700 MB amb 60 pàgines
a 200 ppp) amb límit declarat al resultat.

Errors típics que **queden** (model xinès/anglès): `«»`→`<>`, `€` perdut o
`f`, `ñ`→`n` (`ano`), accents caiguts (`tenia`, `demà`→`dema`),
`l'any`→`I'any`, «El1» espuri. Això no es maquilla: per a ca/es fiables
caldria Tesseract cat/spa o un model millor, provat a la VPS.

**No verificat:** via Tesseract (no hi és aquí; la bateria ho marca com a
fallada «0 idiomas», no com a èxit), OCR de navegador (vendor buit),
IA de visió NVIDIA (no s'ha enviat res fora), RapidOCR 1.2.3 pinat.

## 5. Bateries executades

- Nova regressió: `backend/pruebas_export_ocr_forense.py` — **42/42**.
- Existents: `pruebas_formatos` **28/28**, `pruebas_maquetar` **24/24**,
  `pruebas_hojas` **40/40**, `pruebas_creativa_editorial` **67/67**.
- `pruebas_ocr_orquestador`: **73 passades, 1 fallada** (idiomes Tesseract
  = 0, perquè no hi ha Tesseract aquí), 1 omesa (imatge de referència
  absent a `~/Desktop/Textos_prova/IMG_2885.png`).
- `pruebas_ocr_backend`: falla només `/vendor/tesseract/tesseract.min.js
  → 404` (vendor buit en aquest arbre).
- LibreOffice final: docx, docx mínim, odt, rtf i html mostren subpunt niat
  i **5/6**; PDF ric A4 1 pàgina amb títol correcte; taula alta **80 files**.

## 6. Fitxers tocats

- `backend/exportadores.py` (reescrit), `backend/formatos_texto.py`,
  `backend/hojas.py` (reescrit), `backend/maquetar.py`,
  `backend/salida_editorial.py`, `backend/ocr_local.py`,
  `backend/ocr_orquestador.py`, `backend/stirling.py`,
  `backend/app.py` (mínim: DOCX taules/capçalera/peu, RTF, PDF xifrat).
- Nous: `backend/pdf_editar.py`, `backend/pruebas_export_ocr_forense.py`,
  aquest document.
- Còpia prèvia: `backup-20261223-export-ocr/`.
- Dependències només de prova a `.audit-tmp/deps` (~507 MB): **esborrades
  en acabar** per no carregar disc Mac/VPS. Scripts exploratoris a
  `.audit-tmp/` (forense1/2/3, forense_ocr, forense_pdf).

## 7. Pendents prioritzats (no fingits)

1. Connectar `pdf_editar.py` a endpoint/UI amb permisos i descàrrega.
2. Connectar EPUB/portada/vista de lectura de `salida_editorial.py` a la UI.
3. Restaurar/verificar `frontend/vendor/` (pdf.js, docx-preview,
   tesseract.js + tessdata ca/es/en) i provar visor/OCR navegador/firma.
4. Provar Tesseract cat/spa/eng i RapidOCR 1.2.3 pinat a la VPS; mesurar
   RAM/CPU amb PDF escanejat real d'Albert.
5. Provar Stirling viu si es desplega; si no, valorar retirar-lo en favor
   de `pdf_editar.py` local.
6. Verdict d'Albert amb documents reals (iPhone/Mac): això és
   builder-tested, no «provat per Albert».
