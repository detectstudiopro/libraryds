#!/usr/bin/env bash
# backup.sh — copia de seguridad diaria del VPS. Corre EN EL SERVIDOR.
# Empuja código + datos a un remoto que configuras UNA vez con rclone.
#
# En el VPS:
#   rclone config                       # crea un remoto, p. ej. "mac_backup" (tu Mac por SSH)
#                                       # o "hetzner" (Storage Box), lo que prefieras
#   sudo cp backup.sh /usr/local/sbin/ && sudo chmod +x /usr/local/sbin/backup.sh
#   # temporizador diario (systemd):
#   #   /etc/systemd/system/lds-backup.service  → ExecStart=/usr/local/sbin/backup.sh
#   #   /etc/systemd/system/lds-backup.timer    → OnCalendar=daily
#   #   sudo systemctl enable --now lds-backup.timer
#
# Segunda red (recomendada, sin script): snapshot del proveedor (Hetzner, 1 clic).
set -euo pipefail
REMOTO="${RCLONE_REMOTE:-mac_backup:/backups-lds}"   # <-- cámbialo por tu remoto
FECHA="$(date +%Y%m%d-%H%M)"
DEST="$REMOTO/$FECHA"

log(){ echo "[backup $(date +%F' '%T)] $*"; }

# 1) Datos primero (usuarios, uploads, bases de SoundDS, config).
#    LibraryDS guarda documentos en memoria: eso NO se puede respaldar (ya es así
#    hoy); las copias cubren disco. Se avisa para que no haya falsa sensación.
for d in /srv/lds-datos /srv/soundds-datos /srv/skateds-datos; do
  [ -d "$d" ] && rclone copy "$d" "$DEST$( echo $d | tr '/' '-' )" --transfers 4 && log "datos $d ok"
done

# 2) Código (por si hay que reconstruir el venv).
rclone copy /opt/libraryds "$DEST/opt-libraryds" --exclude 'venv/**' --exclude '**/__pycache__/**' && log "codigo libraryds ok"
[ -d /opt/soundds ] && rclone copy /opt/soundds "$DEST/opt-soundds" --exclude 'venv/**' --exclude '**/__pycache__/**'
[ -d /opt/skateds ] && rclone copy /opt/skateds "$DEST/opt-skateds" --exclude 'venv/**' --exclude '**/__pycache__/**'

# 3) Config del sistema (por si hay que reproducir el servidor).
rclone copy /etc/nginx/sites-available "$DEST/etc-nginx" && log "nginx ok"
for u in libraryds soundds skateds; do
  [ -f "/etc/systemd/system/$u.service" ] && rclone copy "/etc/systemd/system/$u.service" "$DEST/etc-systemd/"
done

# 4) Retención: quédate solo con las últimas 14 copias diarias (no llenes disco).
rclone lsf "$REMOTO" --dirs-only | sort -r | tail -n +15 | while read -r vieja; do
  rclone purge "$REMOTO/$vieja"; log "borrada copia antigua: $vieja"
done
log "copia completa en $DEST"