#!/usr/bin/env bash
# OBSOLET (27/12/2026): apuntava a la Raspberry Pi; LibraryDS viu a la VPS Time4VPS (/srv/apps/libraryds). Mecanisme vigent: despliegue/desplegar-vps.sh. No usar.
# Sube LibraryDS a la Raspberry Pi y reinicia el add-on
# (convención de despliegue-pi/subir.sh de SkateDS, adaptada).
#
# Qué hace:
#   1. Versión: version.py --subir <nivel> (pequeno/mediano/base, o «publicar»
#      sin bump) espeja version.txt raíz+backend, sincroniza el config.yaml del
#      add-on y estampa ?v=X.Y.Z en frontend/index.html (caché-busting: el
#      iPhone descarga los ficheros nuevos en vez de servir copia vieja).
#   2. Copia backend/ + frontend/ a /share/libraryds/app (código en vivo)
#      y a los contextos de build (/local_apps/libraryds, /addons/libraryds)
#      para que las reconstrucciones futuras sean coherentes.
#   3. Reinicia el add-on local_libraryds y comprueba /health por HTTPS.
#
# Los DATOS (/share/libraryds: usuarios, sesiones, claves, uploads) NUNCA
# se tocan al actualizar.
#
# Uso:  ./despliegue/subir.sh [pequeno|mediano|base|publicar] "descripción"
#       «publicar» = SIN bump: republica la versión vigente (p. ej. publicar
#       exactamente una versión ya auditada/autorizada sin crear la siguiente).
#       LDS_PI=192.168.0.58  LDS_KEY=~/.ssh/mds_rpi  (por defecto)

set -uo pipefail
cd "$(dirname "$0")/.."

PI="${LDS_PI:-192.168.0.58}"
KEY="${LDS_KEY:-$HOME/.ssh/mds_rpi}"
NIVEL="${1:-pequeno}"
DESCRIPCION="${2:-}"

echo "== 1/4 versión =="
V=$(python3 despliegue/version.py --subir "$NIVEL" "$DESCRIPCION")
echo "   versión: $V"

echo "== 2/4 copia al Pi =="
T=$(mktemp -d)
tar -czf "$T/lds.tgz" backend/*.py backend/version.txt \
    frontend/index.html frontend/script.js frontend/style.css \
    frontend/auth.js frontend/i18n.js frontend/idiomas \
    frontend/manifest.webmanifest frontend/img frontend/fonts \
    frontend/ocr.js frontend/ocr-ui.js frontend/vendor
ssh -i "$KEY" -o BatchMode=yes "root@$PI" '
  mkdir -p /share/libraryds/backups
  cp -r /share/libraryds/app "/share/libraryds/backups/app.bak_predeploy_$(date +%Y%m%d_%H%M%S)" 2>/dev/null
  mkdir -p /share/libraryds/app/frontend/img /share/libraryds/app/frontend/vendor /local_apps/libraryds /addons/libraryds
' || { echo "ERROR: sin acceso SSH al Pi"; exit 1; }
cat "$T/lds.tgz" | ssh -i "$KEY" -o BatchMode=yes "root@$PI" '
  tar -xzf - -C /share/libraryds/app/
  find /share/libraryds/app -name "._*" -delete
  rm -rf /local_apps/libraryds/backend /local_apps/libraryds/frontend
  cp -r /share/libraryds/app/backend /share/libraryds/app/frontend /local_apps/libraryds/
  rm -rf /addons/libraryds/backend /addons/libraryds/frontend
  cp -r /share/libraryds/app/backend /share/libraryds/app/frontend /addons/libraryds/
  cp /local_apps/libraryds/despliegue/addon/icon.png /local_apps/libraryds/ 2>/dev/null || true
'
rm -rf "$T"

# El manifiesto del add-on (versión que muestra Home Assistant) viaja con el
# paquete: sin este paso el add-on seguiría mostrando la versión anterior.
scp -i "$KEY" -o BatchMode=yes despliegue/addon/config.yaml \
    "root@$PI:/addons/libraryds/config.yaml" >/dev/null \
&& scp -i "$KEY" -o BatchMode=yes despliegue/addon/config.yaml \
    "root@$PI:/local_apps/libraryds/config.yaml" >/dev/null \
&& echo "   config.yaml del add-on sincronizado" \
|| echo "   AVISO: no se pudo sincronizar el config.yaml del add-on"

# El Dockerfile del addón viaja también: sin él la imagen no se reconstruye
# con las dependencias pip (p. ej. pypdf, necesario para leer PDF en producción).
scp -i "$KEY" -o BatchMode=yes despliegue/addon/Dockerfile \
    "root@$PI:/addons/libraryds/Dockerfile" >/dev/null \
&& scp -i "$KEY" -o BatchMode=yes despliegue/addon/Dockerfile \
    "root@$PI:/local_apps/libraryds/Dockerfile" >/dev/null \
&& echo "   Dockerfile del add-on sincronizado" \
|| echo "   AVISO: no se pudo sincronizar el Dockerfile del add-on"

echo "== 3/4 icono del add-on (icon.png + logo.png) =="
scp -i "$KEY" -o BatchMode=yes despliegue/addon/icon.png despliegue/addon/logo.png \
    "root@$PI:/local_apps/libraryds/" >/dev/null \
&& ssh -i "$KEY" -o BatchMode=yes "root@$PI" '
  cp /local_apps/libraryds/icon.png /local_apps/libraryds/logo.png /addons/libraryds/ 2>/dev/null
  cp /local_apps/libraryds/icon.png /local_apps/libraryds/logo.png /share/libraryds/ 2>/dev/null
  echo "   iconos actualizados"' \
|| echo "   AVISO: no se pudieron copiar los iconos del add-on"

echo "== 4/4 reinicio y verificación =="
ssh -i "$KEY" -o BatchMode=yes "root@$PI" '
  curl -s -X POST -H "Authorization: Bearer $SUPERVISOR_TOKEN" \
       http://supervisor/addons/local_libraryds/restart >/dev/null
  sleep 6
  curl -sk --max-time 8 https://127.0.0.1:5002/health && echo
'
echo "== verificación pública =="
curl -sk --max-time 8 "https://libraryds.duckdns.org:5002/health" && echo
echo "Subida completada: v$V en https://libraryds.duckdns.org:5002"
