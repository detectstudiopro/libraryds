# Desplegament LibraryDS 4.3.0 — 23/12/2026

L'«ou» sencer desplegat per ordre expressa d'Albert («desplega»)
després del treball nocturn local: fases 2-6 (llibre sencer amb
progrés real, univers complet editable amb prova exacta, assessor
d'incoherències, ajuda creativa amb diff i res inserit sense
aprovació, sortida editorial paper/EPUB/portada/pròleg-carta-sinopsi),
anàlisi de text estil examen, detector de gènere, ganxo per a coautors
i recomanacions setmanals preparades sense enviar. Repassada completa
d'anàlisis amb correccions del català i de dues dades falses.
Informe: `docs/2026-12-23-NIT-LIBRARYDS.md`.

- Còpia prèvia: `/srv/copias/libraryds-4.2.0-20261223.tgz` (400 MB,
  excloent `venv`/`datos`/`archivos`; dins, `version.txt` = 4.2.0).
- Regressió: `tar xzf /srv/copias/libraryds-4.2.0-20261223.tgz -C /srv/apps && systemctl restart libraryds`
- Arxius pujats per scp: `version.txt`, `CHANGELOG.md`,
  `backend/{version.txt,app.py,calidad_manuscrito.py,capa_linguistica.py,correccion.py,idiomas.py,literario_analisis.py,traductor.py,analisis_texto.py,asesor_libro.py,ayuda_creativa.py,gancho_coautores.py,genero_documento.py,libro_completo.py,recomendaciones.py,salida_editorial.py,pruebas_analisis_texto.py,pruebas_asesor_libro.py,pruebas_creativa_editorial.py,pruebas_genero_gancho.py,pruebas_libro_completo.py,pruebas_nit_integracion.py,pruebas_recomendaciones.py,pruebas_v410_correccion.py}`,
  `frontend/{escritor.js,style.css,idiomas/{ca,es,en}.json}`,
  `docs/2026-12-23-*.md`.
- Proves locals abans de pujar: integració nit 21/21, importació
  llesca 1 36/36, Escriptor 66/66, paritat i18n 1.455 claus ca/es/en,
  `node --check frontend/escritor.js`.
- Dades d'usuaris no tocades. Cap manuscrit enviat a serveis externs.
- Pendent del judici d'Albert: prova amb un llibre real sencer,
  qualitat de traducció amb motor real i motor semàntic
  (proveïdor/privacitat/sostre).
