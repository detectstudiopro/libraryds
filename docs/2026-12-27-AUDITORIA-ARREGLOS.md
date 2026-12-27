# Auditoria 27/12/2026 — arreglos (LibraryDS)

Auditoria externa de només lectura (6 apps, GitHub + VPS) verificada
punt per punt abans de tocar res. Errors de l'informe: la VPS és
Time4VPS (no OuiHeberg, cancel·lat, acaba 07/01/2027) i FreeLLMAPI
de la Pi es va desinstal·lar el 23/12 (el que corre és a la VPS).

## 1. Producció 1 commit darrere de GitHub — ARREGLAT

- GitHub cap `1da4076` (fix CI, 26/12 22:26 UTC); producció 4.5.6
  sense el fix «PDF no tiene páginas» ni la resta del commit.
- Desplegats a producció els 6 fitxers del commit (CHANGELOG,
  backend/app.py, backend/capa_linguistica.py, backend/correccion.py,
  backend/pruebas_traduccion.py, docs/NOTAS-CI.md), hashes md5
  idèntics als de GitHub. Còpies prèvies:
  `/srv/copias/libraryds-4.5.6-20261227-pre-ci-fix.tgz` i la del
  script de desplegament. Servei actiu, HTTP 200, version.txt 4.5.6.
- Mecanisme de desplegament clarificat i documentat al nou
  `despliegue/desplegar-vps.sh`: GitHub main és la font de veritat,
  un sol push verificat en local, després desplegament fitxer a
  fitxer a /srv/apps/libraryds amb còpia prèvia, reinici i
  verificació. No hi ha timer ni clon git a la VPS (decisió
  conscient: desplegament manual explícit, mai toca dades/secrets).
- Scripts obsolets marcats com a tals a la capçalera:
  `despliegue/subir.sh` (apuntava a la Pi) i
  `migracion-vps/desplegar.sh` (apuntava a /opt/libraryds).

## 2. Backups a Google Drive — PENDENT DE REAUTORITZACIÓ D'ALBERT

- Token OAuth de rclone caducat/revocat des del 26/12/2026
  (`invalid_grant`). Afecta SoundDS, SkateDS i LibraryDS.
  Les còpies locals diàries (03:30/03:45) sí es fan: 26 i 27/12
  presents a /srv/backups. Les dues còpies de rclone.conf existents
  tenen el token mort; no hi ha arreglo sense credencials noves.
- Preparat `/srv/backups/reconnectar-drive.sh`: Albert l'executa,
  autoritza amb el seu compte de Google, i el script comprova
  l'accés i puja les còpies del 26 i 27/12 de les tres apps.
- `rclone.conf` endurit a permisos 600.

## 4. Escombraries .bak — ARREGLAT

- 114 fitxers `.bak*` (6,9 MB) a l'arbre de producció: inventari i
  còpia prèvia a `/srv/copias/escombraries-20261227/`
  (libraryds-bak.tgz + libraryds-bak-inventari.txt), després
  esborrats. Queden 0. HTTP 200 després.
- Pendent conegut: /srv/copias acumula 3,4 GB de còpies pre-desplegament;
  neteja per antiguitat pendent de decisió d'Albert.

## Tancament Drive — FET I VERIFICAT (27/12/2026, ~07:30 CET)

- Albert va afegir `http://127.0.0.1:53682/` als URI de
  redireccionament del client OAuth propi i va publicar l'app
  (de «Proves» a «Producció»: era la causa de la caducitat als
  7 dies; el client per defecte de rclone donava
  `rate_limit_exceeded` i es va descartar).
- Reautoritzat amb `reconnectar-drive-mobil.sh` (enllaç a Safari
  + adreça d'error enganxada al xat; callback HTTP 200). Token
  nou desat i sincronitzat a les dues `rclone.conf` (600).
- Pujades i verificades a Drive (`drive:mds/`) les còpies del
  26 i 27/12 de SoundDS, SkateDS i LibraryDS (6 fitxers,
  llistat rclone confirmat amb mides).
- Cron 03:30/03:45 reprèn la pujada diària automàtica.
  Pendent: confirmar la primera pujada automàtica (28/12).
