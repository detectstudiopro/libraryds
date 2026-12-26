# RUNBOOK — Migrar LibraryDS + SoundDS + SkateDS a una sola VPS

**Base:** el runbook de preparación de la otra instancia (arquitectura, `git pull`,
`proxy_buffering off`, copia consistente de SQLite) + lo que faltaba: **FreeLLMAPI
compartido**, endurecimiento, copias off-site y los **datos reales medidos**.

**Estado:** preparación. No ejecuta nada. Los comandos son para copiar en la VPS por SSH.

---

## 0. Los datos REALES (medidos, no supuestos)

### Tamaños medidos hoy (OuiHeberg, producción)

| Qué | Dónde | Tamaño |
|---|---|---|
| LibraryDS código | `/LibraryDS-OuiHeberg` | ~10 MB |
| LibraryDS datos (`/datos`) | usuarios, sesiones, config | **0,28 MB** |
| LibraryDS FreeLLMAPI | `/datos/freellmapi` (freeapi.db + WAL) | **8,23 MB** ⚠️ WAL con datos en vuelo |
| LibraryDS uploads | `/datos/uploads` (64 ficheros) | **64,75 MB** |
| LibraryDS `bin/node` | `/LibraryDS-OuiHeberg/bin/node` (linux-x64) | **126,88 MB** |
| LibraryDS léxicos | `backend/datos` (es/ca_lexico.txt.gz) | ~2 MB |
| SoundDS datos | `datos/` (BD + música + letras) | ~1 MB |
| SkateDS datos | sin vídeo medido | por confirmar |

**El disco NO es el criterio:** las tres juntas caben en <500 MB. **El criterio es la RAM**
(LibraryDS-OCR + FreeLLMAPI-Node + SoundDS juntos) → 4 GB justas, 8 GB holgadas.

### Comandos y puertos reales

| App | Arranque | Puerto | Datos |
|---|---|---|---|
| LibraryDS | `gunicorn --workers 1 --threads 4 --timeout 180 wsgi:application` | 5001 (loopback) | `/srv/lds-datos` (antes `/datos`) |
| SoundDS | `python3 servidor.py 8210` | 8210 | `/srv/apps/soundds/datos` |
| SkateDS | `python3 app.py` | 8206 | `/srv/apps/skateds/datos` |
| **FreeLLMAPI compartido** | `bin/node freellmapi/arrancar.mjs` | **31415** | `/srv/freellmapi-datos` |

---

## 1. Preparar la VPS (una sola vez)

```bash
# Como root:
adduser albert && usermod -aG sudo albert
apt update && apt upgrade -y
apt install -y nginx python3-certbot-nginx ufw fail2ban sqlite3 rsync
ufw default deny incoming && ufw default allow outgoing
ufw allow OpenSSH && ufw allow 'Nginx Full'
ufw --force enable && systemctl enable --now fail2ban
mkdir -p /srv/apps /srv/lds-datos /srv/freellmapi-datos/freellmapi
chown -R albert:albert /srv/apps /srv/lds-datos /srv/freellmapi-datos
```

## 1.1 Swap (para que un pico de LibraryDS-OCR nunca tume nada)

Con 4 GB es importante; con 8 GB, cinturón y tirantes. Un pico de RAM entra en
swap y va lento un rato; sin swap, el kernel mata procesos (OOM).

```bash
sudo fallocate -l 4G /swapfile
sudo chmod 600 /swapfile
sudo mkswap /swapfile && sudo swapon /swapfile
echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
# Solo entra en swap en picos reales, no para cosas que caben en RAM:
echo 'vm.swappiness=10' | sudo tee -a /etc/sysctl.conf
sudo sysctl -p
```

## 2. FreeLLMAPI compartido (UN router para las 3 — decisión de Albert)

**Sin esto, la IA local de LibraryDS y SoundDS muere en la VPS.**

```bash
# 2.1  Bajar de OuiHeberg al Mac (SFTP, NO del Mac al VPS: binarios linux):
#   /LibraryDS-OuiHeberg/bin/node              (126 MB, Node 24 linux-x64)
#   /LibraryDS-OuiHeberg/freellmapi/           (server.mjs, arrancar.mjs, client-dist, node_modules)
#   /datos/freellmapi/                          (freeapi.db + WAL + .encryption-key)
#   /datos/freellmapi.token                     (0600)
# 2.2  Subir a la VPS:
sudo rsync -av bin/node /srv/freellmapi-datos/… # según estructura elegida
sudo rsync -av freellmapi/ /opt/freellmapi/
sudo rsync -av datos-freellmapi/ /srv/freellmapi-datos/freellmapi/
sudo chmod 700 /srv/freellmapi-datos/freellmapi
sudo chmod 600 /srv/freellmapi-datos/freellmapi/* 2>/dev/null || true
```

⚠️ **ANTES de copiar `freeapi.db`:** tiene un WAL de 4,78 MB con datos en vuelo.
Parar el router en OuiHeberg (o forzar `PRAGMA wal_checkpoint(FULL);`) y luego
copiar. Si se pierde `.encryption-key`, las credenciales de proveedores quedan
**ilegibles**.

`/etc/systemd/system/freellmapi.service`:
```ini
[Unit]
Description=FreeLLMAPI compartido (3 apps)
After=network.target
[Service]
Type=simple
User=albert
WorkingDirectory=/opt/freellmapi
Environment=FL_HOST=127.0.0.1
Environment=FL_PORT=31415
Environment=FREEAPI_DB_PATH=/srv/freellmapi-datos/freellmapi/freeapi.db
Environment=CLIENT_DIST=/opt/freellmapi/freellmapi/client-dist
Environment=FL_TOKEN_RUTA=/srv/freellmapi-datos/freellmapi.token
Environment=FREEAPI_DB_DIR_HARDENING=1
ExecStart=/opt/freellmapi/bin/node freellmapi/arrancar.mjs
Restart=always
RestartSec=3
[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl enable --now freellmapi
curl -s http://127.0.0.1:31415/api/ping   # debe responder ok
```

**Y las apps NO llevan su propio router:** desplegar `/opt/libraryds` y
`/opt/skateds` **sin `bin/node` ni `freellmapi/`** → `flm_arranque.asegurar()`
detecta que no hay nada que lanzar y **consume el compartido** (verificado: corta
limpio si falta `bin/node`).

## 3. LibraryDS

```bash
# Código (no es repo git: rsync desde el Mac, o subirlo a GitHub antes):
rsync -av --exclude venv --exclude '__pycache__' --exclude '.git' \
      --exclude 'bin' --exclude 'freellmapi' \
      /Users/albertruiz/LibraryDS/ albert@IP:/srv/apps/libraryds/
# Datos REALES (usuarios, sesiones, uploads, config — 65 MB):
sudo rsync -av root@OUIHEBERG:/datos/ /srv/lds-datos/
# venv + dependencias:
cd /srv/apps/libraryds && python3 -m venv venv && venv/bin/pip install -r requirements.txt
```

`/etc/systemd/system/libraryds.service`:
```ini
[Unit]
Description=LibraryDS (gunicorn wsgi:application)
After=network.target
[Service]
Type=simple
User=albert
WorkingDirectory=/srv/apps/libraryds
Environment=LDS_DATOS=/srv/lds-datos
ExecStart=/srv/apps/libraryds/venv/bin/gunicorn --bind 127.0.0.1:5001 --workers 1 --threads 4 --timeout 180 wsgi:application
Restart=always
RestartSec=3
[Install]
WantedBy=multi-user.target
```

vhost nginx (mismo patrón que el de SoundDS, `proxy_pass http://127.0.0.1:5001`,
`client_max_body_size 512m` para subir documentos).

## 4. SoundDS y SkateDS

Según el runbook base (SoundDS: git clone + `servidor.py 8210`; SkateDS: `app.py 8206`),
**sin** su `freellmapi/` ni `bin/node` propios. Para SoundDS, copia consistente de la BD
con la app parada:
```bash
sqlite3 datos/soundds.db ".backup 'soundds-backup.db'"
```

## 5. Copias de seguridad

**Cron diario** (como el runbook base) **+ off-site**: `rclone` a una copia fuera de la
VPS (el Mac está justo de disco, ~2,8 GB; mejor un Storage Box o similar). Retención
14 días. **Una sola copia, no acumular.**

## 6. Comprobaciones finales

- `systemctl status freellmapi libraryds soundds skateds` — las 4 activas
- `curl http://127.0.0.1:31415/api/ping` → ok
- Los 3 dominios por HTTPS, login OK, **una consulta IA real en cada app** (verifica el router)
- `sudo certbot renew --dry-run`
- Copia de seguridad genera fichero

## 7. Vuelta atrás

DuckDNS → IP antigua (segundos). Nada se borra de la VPS hasta 1 semana estable.

## 8. Orden recomendado

1. VPS base + **FreeLLMAPI compartido** (¡antes que las apps!)
2. LibraryDS + dominio + 1 semana
3. SoundDS + dominio
4. SkateDS + dominio
5. Copias off-site funcionando
6. Semana de margen → baja OuiHeberg
