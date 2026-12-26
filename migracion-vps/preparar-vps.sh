#!/usr/bin/env bash
# preparar-vps.sh — se ejecuta UNA VEZ en el VPS recién creado (como root).
# Deja la base: cortafuegos, nginx, Python, ffmpeg, carpetas, los tres servicios
# (systemd) y los bloques de nginx. NO instala dependencias de cada app ni
# emite TLS: eso va en el CHECKLIST-LLEGADA (Fase 1) para no hacerlo a ciegas.
#
#   ssh root@IP 'bash -s' < preparar-vps.sh
set -euo pipefail
echo "==> Paquete base (Debian estable)…"
export DEBIAN_FRONTEND=noninteractive
apt-get update -y
apt-get install -y nginx python3-venv python3-pip git rsync restic rclone \
                    openssl ufw fail2ban ffmpeg certbot python3-certbot-nginx

echo "==> Cortafuegos: solo SSH/HTTP/HTTPS…"
ufw default deny incoming
ufw default allow outgoing
ufw allow OpenSSH
ufw allow 'Nginx Full'
ufw --force enable
systemctl enable --now fail2ban

echo "==> Carpetas de código y datos…"
mkdir -p /opt/libraryds /opt/soundds /opt/skateds
mkdir -p /srv/lds-datos /srv/soundds-datos /srv/skateds-datos

# Usuario sin privilegios que EJECUTA las apps (mejor que root por app).
id deploy >/dev/null 2>&1 || useradd -m -s /bin/bash deploy
chown -R deploy:deploy /opt/libraryds /opt/soundds /opt/skateds /srv/lds-datos /srv/soundds-datos /srv/skateds-datos

echo "==> Servicios systemd…"
# ── LibraryDS (gunicorn wsgi:application, 1 worker) ──
cat > /etc/systemd/system/libraryds.service <<'UNIT'
[Unit]
Description=LibraryDS (gunicorn wsgi:application)
After=network.target

[Service]
Type=simple
User=deploy
WorkingDirectory=/opt/libraryds
Environment=LDS_DATOS=/srv/lds-datos
ExecStart=/opt/libraryds/venv/bin/gunicorn --bind 127.0.0.1:5001 \
          --workers 1 --threads 4 --timeout 180 wsgi:application
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
UNIT

# ── SoundDS (python servidor.py, loopback) ──  # CONFIRMA puerto/host en su inicio.sh
cat > /etc/systemd/system/soundds.service <<'UNIT'
[Unit]
Description=SoundDS (servidor.py)
After=network.target

[Service]
Type=simple
User=deploy
WorkingDirectory=/opt/soundds
Environment=SOUNDDS_HOST=127.0.0.1
Environment=SOUNDDS_PUERTO=8210
ExecStart=/opt/soundds/venv/bin/python servidor.py 8210
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
UNIT

# ── SkateDS (python app.py, loopback) ──          # CONFIRMA puerto/host en su arranque
cat > /etc/systemd/system/skateds.service <<'UNIT'
[Unit]
Description=SkateDS (app.py)
After=network.target

[Service]
Type=simple
User=deploy
WorkingDirectory=/opt/skateds
Environment=SKATEDS_HOST=127.0.0.1
Environment=SKATEDS_PUERTO=8206
ExecStart=/opt/skateds/venv/bin/python app.py
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
UNIT

echo "==> FreeLLMAPI COMPARTIDO (un router para las 3 apps, decision de Albert)…"
mkdir -p /opt/freellmapi /srv/freellmapi-datos/freellmapi
chown -R deploy:deploy /opt/freellmapi /srv/freellmapi-datos
# Servicio PROPIO: reiniciar una app no tumba el IA de las otras.
cat > /etc/systemd/system/freellmapi.service <<'UNIT2'
[Unit]
Description=FreeLLMAPI compartido (LibraryDS + SoundDS + SkateDS)
After=network.target

[Service]
Type=simple
User=deploy
WorkingDirectory=/opt/freellmapi
Environment=FL_HOST=127.0.0.1
Environment=FL_PORT=31415
Environment=FREEAPI_DB_PATH=/srv/freellmapi-datos/freellmapi/freeapi.db
Environment=CLIENT_DIST=/opt/freellmapi/freellmapi/client-dist
Environment=FL_TOKEN_RUTA=/srv/freellmapi-datos/freellmapi.token
Environment=FREEAPI_DB_DIR_HARDENING=1
# bin/node y freellmapi/ se migran desde OuiHeberg (linux), NO desde el Mac.
ExecStart=/opt/freellmapi/bin/node freellmapi/arrancar.mjs
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
UNIT2
# OJO: /opt/libraryds y /opt/skateds se despliegan SIN bin/node ni freellmapi/,
# para que flm_arranque.asegurar() no lance router propio y consuman el compartido.

systemctl daemon-reload
systemctl enable libraryds soundds skateds freellmapi

echo "==> Bloques de nginx (HTTP primero; TLS en la Fase 1)…"
for par in "libraryds:5001" "soundds:8210" "skateds:8206"; do
  dom="${par%%:*}"; port="${par##*:}"
  cat > "/etc/nginx/sites-available/$dom" <<NG
server {
  server_name ${dom}.duckdns.org;
  location / { proxy_pass http://127.0.0.1:${port};
               proxy_set_header Host \$host;
               proxy_set_header X-Real-IP \$remote_addr;
               proxy_http_version 1.1;
               # para subidas de documentos/vídeo:
               client_max_body_size 512m;
               proxy_read_timeout 300s; }
}
NG
  ln -sf "/etc/nginx/sites-available/$dom" "/etc/nginx/sites-enabled/$dom"
done
nginx -t && systemctl reload nginx

echo "==> Listo. Falta: DNS a este VPS, emitir TLS (certbot) y desplegar cada app."
echo "    IP de este VPS: $(hostname -I | awk '{print $1}')"