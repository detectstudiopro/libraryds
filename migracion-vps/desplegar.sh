#!/usr/bin/env bash
# OBSOLET (27/12/2026): apuntava a /opt/libraryds (ruta de la migració). Producció: /srv/apps/libraryds a la VPS Time4VPS. Mecanisme vigent: despliegue/desplegar-vps.sh. No usar.
# desplegar.sh — sube el código de una app al VPS y la reinicia. Sustituye el
# ciclo «subir ficheros por SFTP + botón de reiniciar» de OuiHeberg.
#
# Uso:
#   export VPS_HOST="root@IP_DEL_VPS"
#   ./desplegar.sh libraryds      # (o soundds | skateds)
#
# NO copia el entorno virtual ni los datos: el venv se crea UNA vez en el
# servidor (ver CHECKLIST-LLEGADA.md) y los datos viven fuera de /opt.
set -euo pipefail
VPS="${VPS_HOST:?exporta VPS_HOST=usuario@ip}"
AQUI="$(cd "$(dirname "$0")" && pwd)"
app="${1:?uso: desplegar.sh [libraryds|soundds|skateds]}"

case "$app" in
  libraryds) src="/Users/albertruiz/LibraryDS";        dst="/opt/libraryds";;
  soundds)   src="/Users/albertruiz/MusicDetectStudio/soundds"; dst="/opt/soundds";;
  skateds)   src="/Users/albertruiz/MusicDetectStudio";         dst="/opt/skateds";;
  *) echo "app desconocida: $app"; exit 2;;
esac

echo "→ desplegando $app  ($src → $VPS:$dst) …"
# Exclusiones: entorno virtual, datos, basura de Python. El código viaja; los
# datos y las dependencias NO se pisan.
rsync -az --delete \
  --exclude '.git' --exclude 'venv' --exclude '.venv' --exclude '__pycache__' \
  --exclude 'node_modules' --exclude '*.pyc' --exclude '.DS_Store' \
  --exclude 'datos' --exclude 'uploads' --exclude '*.log' \
  -e ssh "$src"/ "$VPS:$dst"/

# Si el app trae requirements y el venv remoto no existe, avisa (no instala a
# ciegas: primero se monta una vez; ver CHECKLIST-LLEGADA.md).
ssh "$VPS" "[ -x $dst/venv/bin/python ] && echo '  venv OK' || echo '  OJO: sin venv en $dst (primera vez: ejecutar el paso de dependencias)'"

"$AQUI/reiniciar.sh" "$app"
echo "→ $app desplegado y reiniciado."