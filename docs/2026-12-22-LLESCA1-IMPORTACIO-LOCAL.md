# LibraryDS — Llesca 1 local construïda

Data: 22 de desembre de 2026, nit  
Estat: **construïda i provada en local. No desplegada a producció.**

## Què fa ara

A Escriptor → Assistent → Anàlisi hi ha **«Importa un capítol i reomple Escriptor»**:

- enganxar el text d’un capítol (fins a 60.000 caràcters);
- detectar català, castellà o anglès, o triar l’idioma manualment;
- guardar el capítol al manuscrit;
- proposar personatges, llocs i escenes candidats;
- mostrar confiança, aparicions, edat explícita si el text la diu i proves exactes;
- editar nom/títol/resum abans d’acceptar;
- acceptar o rebutjar cada proposta;
- en acceptar, crear l’element o afegir l’escena amb origen i proves;
- si l’element ja existeix, enllaçar-lo sense sobrescriure’l;
- funcionar amb el mode privat total, perquè el motor és local i extractiu.

## Què no fa encara

- No importa el llibre sencer ni fitxers DOCX/EPUB des d’aquesta pantalla.
- No descriu personalitat, motivacions ni evolució amb comprensió semàntica.
- No detecta relacions, objectes, cronologia ni incoherències.
- No fa servir cap proveïdor extern.
- Les escenes són candidates per separadors i blocs; el títol i el resum són extractius i editables.
- Els personatges/llocs són candidats estadístics amb proves, no certeses.

Això és deliberat: la llesca 1 prova la porta de veritat abans d’ampliar.

## Fitxers

- `backend/importacion_escritor.py` — motor local i validació de proves.
- `backend/escritor.py` — importacions, propostes, acceptació/rebuig, exportació, esborrat, integritat i còpies.
- `backend/app.py` — rutes autenticades i aïllades per propietari/llibre.
- `frontend/escritor.js` — formulari i safata de propostes.
- `frontend/style.css` — estils de propostes i proves.
- `frontend/idiomas/{ca,es,en}.json` — 24 claus noves per idioma.
- `backend/pruebas_importacion_escritor.py` — bateria nova.
- Còpia prèvia dels fitxers tocats: `backup-20261222-llesca1/`.

## Proves executades

- `pruebas_importacion_escritor.py`: **35/35**.
  - català, castellà i anglès;
  - Andrea/Clara personatges, Girona lloc, dues escenes;
  - proves exactes per posició;
  - edat explícita;
  - prova falsa rebutjada;
  - sense sessió 401, llibre d’un altre 404;
  - mode privat permet el motor local;
  - res no es crea abans d’acceptar;
  - duplicat rebutjat;
  - acceptar amb edició, rebutjar, acceptar lloc i escena;
  - exportació, integritat i esborrat complet.
- `pruebas_escritor.py`: **66/66**.
- `pruebas_v405.py`: tot verd.
- Paritat i18n: **1.446 claus** en català, castellà i anglès, sense diferències.
- `node --check frontend/escritor.js`: correcte.
- `pruebas_i18n.py`: 67 passades i 3 fallades preexistents de hash de banderes a la còpia local; no s’han tocat aquests fitxers.

## Prova amb document real

Capítol inicial d’*El vuelo* extret localment del DOCX, sense enviar-lo fora:

- castellà detectat;
- 5.422 paraules;
- personatges: Andrea, Clara, Marc, Laura, Pep i Herr Müller;
- llocs: Barcelona i Zúrich;
- 7 escenes candidates;
- sense els falsos candidats inicials de diàleg alemany («Beine», «Schwanz», «Córrete», «Vale»).

La primera passada va revelar aquests falsos candidats i es va corregir el motor abans de donar la llesca per bona.

## Pendent abans de producció

1. Que Albert ho vegi i decideixi si la safata de propostes li és clara.
2. Decidir el motor semàntic i la privacitat per descripcions/evolució/relacions.
3. Importació de fitxer i llibre sencer per capítols amb progrés/represa.
4. Còpia prèvia de producció, desplegament i verificació en viu només amb el seu vistiplau.
