# Desplegament LibraryDS 4.1.0 — 22/12/2026

Dades que no menteixen, amb qualsevol text (arreglos per gravetat de
`2026-12-22-PROVES-EPUB-REAL.md`). Verificat amb l'epub real i textos
sintètics es/ca/en; tests nous 120+34+52+12 en verd.

- Còpia prèvia: `/srv/copias/libraryds-4.0.5-20261222.tgz` (400 MB,
  excloent `venv`/`datos`/`archivos`; dins, `version.txt` = 4.0.5).
- Regressió: `tar xzf /srv/copias/libraryds-4.0.5-20261222.tgz -C /srv/apps && systemctl restart libraryds`
- Arxius pujats per scp: `version.txt`, `CHANGELOG.md`,
  `backend/{version.txt,app.py,correccion.py,literario_analisis.py,formatos_texto.py,editorial_analisis.py,pruebas_literario.py,pruebas_v410_*.py}`,
  `frontend/{script.js,index.html,idiomas/{es,ca,en}.json}`,
  `docs/2026-12-22-TRADUCCIO-PROVA-PREPARADA.md` i aquest document.
- Propietat `albert:albert`, `systemctl restart libraryds`.
- Dades d'usuaris no tocades. El llibre d'Albert no s'ha enviat a cap
  servei extern.
