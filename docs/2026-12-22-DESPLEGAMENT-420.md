# Desplegament LibraryDS 4.2.0 — 22/12/2026

Llesca 1 de l’«ou» en prova controlada, amb el vistiplau d’Albert:
importar un capítol a Escriptor → Assistent → Anàlisi, propostes locals
de personatges/llocs/escenes amb proves exactes, editar/acceptar/rebutjar.
Res no es crea sense acceptació; rebutjar un personatge i acceptar una
escena no el fa reaparèixer (prova nova). Motor local, mode privat OK.

- Còpia prèvia: `/srv/copias/libraryds-4.1.0-20261222.tgz`
  (excloent `venv`/`datos`/`archivos`; dins, `version.txt` = 4.1.0).
- Regressió: `tar xzf /srv/copias/libraryds-4.1.0-20261222.tgz -C /srv/apps && systemctl restart libraryds`
- Arxius pujats per scp: `version.txt`, `CHANGELOG.md`,
  `backend/{version.txt,app.py,escritor.py,importacion_escritor.py,pruebas_importacion_escritor.py}`,
  `frontend/{escritor.js,style.css,idiomas/{ca,es,en}.json}`,
  `docs/2026-12-22-{DISSENY-OU-LIBRARYDS,LLESCA1-IMPORTACIO-LOCAL,DESPLEGAMENT-420}.md`.
- Proves locals: importació 36/36, Escriptor 66/66, v4.0.5 en verd,
  paritat i18n 1.446 claus ca/es/en, `node --check frontend/escritor.js`.
- Dades d’usuaris no tocades. Cap text enviat a serveis externs.
