# Desplegament LibraryDS 4.4.0 — 23/12/2026

Segona onada + auditoria forense desplegades com a prova controlada
per ordre d'Albert («Tot endavant», desplegar com a prova controlada,
auditoria forense). Informe: `docs/2026-12-23-SEGONA-ONADA.md`.

Contingut: motor semàntic gratuït amb privacitat explícita i evidència
obligatòria; prova real amb El vuelo/Consumo i corpus de 16 llibres de
domini públic ca/es/en; gramàtica catalana, llegibilitat per idioma,
recomanacions setmanals amb opt-in i correu desactivat; auditoria
forense UI/exportació/PDF/OCR/admin-seguretat; semàfor visual
verd/taronja/vermell; mapa visual de l'univers editable.

- Proves locals rerun abans de pujar: integració nit 21/21, importació
  llesca 1 36/36, Escriptor 66/66, motor semàntic 64/64, semàfor
  91/91, mapa 60/60, llengua/recomanacions 49/49, paritat i18n
  1.606 claus ca/es/en, `node --check` net.
- Còpia prèvia: `/srv/copias/libraryds-4.3.0-20261223.tgz` (398 MB,
  excloent `venv`/`datos`/`archivos`/`backend/datos`; dins,
  `version.txt` = 4.3.0 verificat).
- Regressió: `sudo tar xzf /srv/copias/libraryds-4.3.0-20261223.tgz -C /srv/apps && sudo systemctl restart libraryds`
- Pujats per scp només els 120 fitxers canviats (backend, frontend,
  idiomes, CHANGELOG, version.txt, docs de la segona onada);
  propietari `albert:albert`. Corpus de proves no pujat.
- Verificació en producció: servei `libraryds` active, gunicorn net,
  `https://libraryds.duckdns.org/` 200, endpoints nous sense sessió
  401 (asesor, analisis-texto, libro-completo, gancho,
  salida-editorial, recomendaciones, motor-semantico, mapa-universo),
  `version.txt` i `backend/version.txt` = 4.4.0.
- Dades d'usuaris no tocades. Cap manuscrit enviat a serveis externs.
  Cap credencial escrita enlloc.
- Pendent del judici d'Albert: ullada visual (semàfor, icones, mapa,
  ribbon), qualitat de traducció amb motor real, relacions
  semàntiques, connectar edició PDF a UI, correus de recomanacions.
