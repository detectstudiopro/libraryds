#!/usr/bin/env bash
# reiniciar.sh — el «botón de reiniciar» del VPS, pero sin panel.
# Se ejecuta EN TU MAC y le da la orden al servidor por SSH. Es el sustituto del
# botón «Reiniciar» de OuiPanel.
#
# Uso:
#   export VPS_HOST="root@IP_DEL_VPS"          # o usuario con sudo
#   ./reiniciar.sh [libraryds|soundds|skateds|todo|estado]
#
# Necesitas poder entrar sin contraseña: copia tu clave una vez
#   ssh-copy-id "$VPS_HOST"
set -euo pipefail
VPS="${VPS_HOST:?exporta VPS_HOST=usuario@ip  (p. ej. root@88.x.x.x)}"
serv="${1:-todo}"

# Reinicio por SSH. systemd mantiene cada app arriba (Restart=always), así que
# «reiniciar» = cargar el código nuevo en memoria. Igual que el botón de OuiHeberg.
ssh "$VPS" "SUDO=\$(command -v sudo || true); R=\"\$SUDO systemctl\"; case '$serv' in
  estado) \$R is-active libraryds soundds skateds; exit 0 ;;
  libraryds|soundds|skateds) \$R restart '$serv' ;;
  todo) \$R restart libraryds soundds skateds ;;
  *) echo 'uso: reiniciar.sh [libraryds|soundds|skateds|todo|estado]'; exit 2 ;;
esac
\$R is-active libraryds soundds skateds"

echo "→ reiniciado: $serv  (comprueba 'estado' = active en las tres)"