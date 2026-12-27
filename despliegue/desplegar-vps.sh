#!/usr/bin/env bash
# desplegar-vps.sh — mecanisme VIGENT de desplegament de LibraryDS (27/12/2026).
#
# Producció: VPS Time4VPS, /srv/apps/libraryds, servei systemd «libraryds»,
# https://libraryds.duckdns.org . NO és un clon git i NO hi ha timer:
# el desplegament és manual i explícit, fitxer a fitxer.
#
# Ordre obligatori:
#   1. Canvi verificat en local i pujat a GitHub (detectstudiopro/libraryds,
#      main) en UN sol push. GitHub és la font de veritat del codi.
#   2. Desplegar a producció els mateixos fitxers amb aquest script.
#   3. Verificar servei actiu + HTTP 200 + version.txt.
#   4. Documentar a CHANGELOG/PENDIENTES (regla d'Albert, 26/12/2026).
#
# Ús (des de la màquina de Muse, amb accés Tailscale a la VPS):
#   ./despliegue/desplegar-vps.sh fitxer1 [fitxer2 ...]
#   Exemple: ./despliegue/desplegar-vps.sh backend/app.py version.txt
#
# Què fa: còpia prèvia dels fitxers afectats a /srv/copias/, puja els
# fitxers per scp via proxy Tailscale (port 3130), reinicia el servei i
# verifica. MAI toca dades d'usuari, secrets, venv ni uploads: si un
# fitxer demanat és d'aquestes zones, s'atura.
#
# Scripts antics (NO usar): despliegue/subir.sh apuntava a la Pi
# (LibraryDS ja no hi viu) i migracion-vps/desplegar.sh a /opt/libraryds
# (ruta vella de la migració). Tots dos marcats OBSOLETS.
set -euo pipefail
cd "$(dirname "$0")/.."
[ $# -ge 1 ] || { echo "ús: $0 fitxer1 [fitxer2 ...]"; exit 2; }
for f in "$@"; do
  case "$f" in
    *secrets*|*datos*|*uploads*|venv/*|*.env*|*rclone.conf*)
      echo "ATURAT: $f és zona de dades/secrets, no es desplega"; exit 1;;
  esac
  [ -f "$f" ] || { echo "ATURAT: no existeix $f"; exit 1; }
done
cp ~/workspace/connect_proxy.py /tmp/connect_proxy.py
SSH=(ssh -o StrictHostKeyChecking=accept-new -o ConnectTimeout=15 -o BatchMode=yes
     -o IdentitiesOnly=yes -i ~/.ssh/id_ed25519
     -o ProxyCommand="python3 /tmp/connect_proxy.py %h %p" root@100.121.29.81)
SCP=(scp -o StrictHostKeyChecking=accept-new -o ConnectTimeout=15 -o BatchMode=yes
     -o IdentitiesOnly=yes -i ~/.ssh/id_ed25519
     -o ProxyCommand="python3 /tmp/connect_proxy.py %h %p")
FECHA=$(date +%Y%m%d-%H%M)
echo "== còpia prèvia =="
"${SSH[@]}" "cd /srv/apps/libraryds && tar -czf /srv/copias/libraryds-pre-despliegue-$FECHA.tgz $* version.txt 2>/dev/null; ls -lh /srv/copias/libraryds-pre-despliegue-$FECHA.tgz"
echo "== pujada =="
for f in "$@"; do
  "${SSH[@]}" "mkdir -p /srv/apps/libraryds/$(dirname "$f")"
  "${SCP[@]}" "$f" "root@100.121.29.81:/srv/apps/libraryds/$f"
  echo "  $f"
done
echo "== reinici i verificació =="
"${SSH[@]}" 'systemctl restart libraryds; sleep 3; systemctl is-active libraryds; cat /srv/apps/libraryds/version.txt'
curl -s -o /dev/null -w 'https://libraryds.duckdns.org HTTP %{http_code}\n' https://libraryds.duckdns.org/
echo "Fet. Recorda documentar-ho a GitHub (CHANGELOG/PENDIENTES)."
