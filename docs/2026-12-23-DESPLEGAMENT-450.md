# Desplegament LibraryDS 4.5.0 — 23/12/2026

Comparació de relacions, edició de PDF a la interfície i
recomanacions opt-in desplegades com a prova controlada per ordre
d'Albert. Informes: `docs/2026-12-23-COMPARACIO-RELACIONS.md`,
`docs/2026-12-23-PDF-UI.md`, `docs/2026-12-23-RECOMANACIONS-OPTIN.md`.

Contingut: combinació de relacions (coaparició inferida com a base,
semàntica FreeLLMAPI com a proposta etiquetada que no substitueix);
panell «Editar PDF · prova» a Escriptor → Assistent → Eines
(ca/es/en, semàfor visual; no edita el text de dins de la pàgina i
ho diu clar); recomanacions setmanals només per a usuaris que s'hi
apunten dins l'app (opt-in, desactivat per defecte, baixa fàcil).

- Proves locals rerun abans de pujar: comparació relacions 31/31,
  PDF UI 19/19, recomanacions opt-in 17/17, recomanacions 42/42,
  llengua/recomanacions 49/49, integració nit 21/21, importació
  llesca 1 36/36, Escriptor 66/66, paritat i18n 1.638 claus ca/es/en,
  `node --check` net a `escritor.js` i `pdf-editar.js`.
- Còpia prèvia: `/srv/copias/libraryds-4.4.0-20261223.tgz` (399 MB,
  excloent `venv`/`datos`/`archivos`/`backend/datos`; dins,
  `version.txt` = 4.4.0 verificat).
- Regressió: `sudo tar xzf /srv/copias/libraryds-4.4.0-20261223.tgz -C /srv/apps && sudo systemctl restart libraryds`
- Pujats per scp només els fitxers canviats (backend, frontend,
  idiomes, CHANGELOG, version.txt, docs); propietari `albert:albert`.
- Verificació en producció: servei `libraryds` active, gunicorn net,
  `https://libraryds.duckdns.org/` 200, endpoints nous sense sessió
  401 (`/api/pdf/info`, `/api/pdf/editar`, verificats a la VPS;
  assessor i recomanacions 401 des de fora), `version.txt` i
  `backend/version.txt` = 4.5.0.
- Dades d'usuaris no tocades. Cap correu real enviat. Cap credencial
  escrita enlloc.
- Pendent del judici d'Albert: ullada visual en producció i qualitat
  de traducció amb motor real.
