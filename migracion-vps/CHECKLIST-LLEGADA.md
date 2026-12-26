# Cuando vuelvas — hoja de ruta (VPS)

Todo queda montado en `migracion-vps/`. Lo que necesitas de tu lado es **contratar
el VPS y darme la IP**; del resto me encargo yo. Orden para no dejar nada a la
intemperie.

## Paso 0 — das permisos a los scripts (una vez, en el Mac)
```bash
cd ~/LibraryDS/migracion-vps && chmod +x *.sh
```

## Paso 1 — contratas el VPS (solo tú; es dinero)
- Proveedor: **Hetzner Cloud** (o el que prefieras). **Debian 12 estable**.
- Tamaño: **CX32** ≈ 4 vCPU / 8 GB / 80 GB (80 GB pensando en el vídeo de SkateDS).
  Con CX22 (40 GB) tira LibraryDS+SoundDS; para SkateDS mejor 80 GB.
- Confirma el precio en su web antes de crear (es orientativo).
- Anota la **IP** del servidor.

## Paso 2 — me pasas la IP y entro
```bash
ssh-copy-id root@IP_DEL_VPS        # para no usar contraseña cada vez
```
Luego me dices la IP (o el usuario) y ejecuto yo:
```bash
VPS_HOST=root@IP_DEL_VPS
ssh root@IP 'bash -s' < migracion-vps/preparar-vps.sh     # Fase 0: base del servidor
```
`preparar-vps.sh` deja: cortafuegos, fail2ban, nginx, Python/ffmpeg, carpetas
`/opt/*` y `/srv/*-datos`, los **3 servicios systemd** y los bloques de nginx.

## Paso 3 — DNS de los tres dominios → nueva IP (solo tú, 5 min)
En DuckDNS, cambia el A record de `libraryds`, `soundds`, `skateds` a la IP del
VPS. (Nada más cambia de dominio.) Recomiendo **TTL bajo** (~60 s) para poder volver
atrás rápido si hace falta.

## Paso 4 — Fase 1: LibraryDS (la primero; aquí llega LanguageTool) — lo hago yo
1. Copio el código a `/opt/libraryds`, creo `venv`, `pip install -r requirements.txt`.
2. Copio tu `/datos` actual **intacto** (usuarios, uploads, config) a `/srv/lds-datos`.
3. `certbot --nginx -d libraryds.duckdns.org` (HTTPS automático).
4. **Regresión completa** en el VPS: `90 / 70 / 30 / 40 / 781` ✔ antes de cantar victoria.
5. (Opcional, tras verlo estable) instalar Java + servidor LanguageTool y activar el
   módulo opcional de corrección.

## Paso 4B — FreeLLMAPI COMPARTIDO (uno para las tres) — lo hago yo
Decidido (Albert): **un solo router** para LibraryDS + SoundDS + SkateDS.
1. Bajo de OuiHeberg (SFTP, no del Mac) la instalación **linux**: `bin/node`, `freellmapi/`
   (`server.mjs`, `arrancar.mjs`, `client-dist`, **`node_modules`**) y los datos `freeapi.db` +
   `.encryption-key` + `freellmapi.token` (permisos 0700/0600).
2. Los dejo en `/opt/freellmapi` (código) y `/srv/freellmapi-datos` (BD/clave/token).
3. Arranco `freellmapi.service` y compruebo `curl 127.0.0.1:31415/api/ping` → ok.
4. Reconcillo las claves de proveedores en ESE router (si SkateDS tenía alguna que LibraryDS
   no, se re-añade) **antes** de apagar OuiHeberg.
5. Despliego LibraryDS y SkateDS **SIN `bin/node` ni `freellmapi/`** (consumen el compartido);
   apunto SoundDS `ia.freellmapi_url` a `127.0.0.1:31415/v1`.
6. Prueba real de IA desde cada app antes de seguir.

## Paso 5 — Fase 2: SoundDS · Paso 6: Fase 3: SkateDS
Igual patrón, una a una. En SkateDS añado **limpieza automática de descargas de
vídeo** (cron) para no llenar el disco de 80 GB.

## Paso 7 — Copias y monitor
- Configuras tu remoto `rclone` en el VPS (una vez) y activas `lds-backup.timer`.
- UptimeRobot / healthchecks.io a `/health` de las tres (aviso si cae o si caduca TLS).

## Cierre
Cuando todo lleve ~2 semanas estable, **cancelas OuiHeberg**. Hasta entonces se
queda caliente (vuelta atrás = cambiar el DNS otra vez).

---

## Volver atrás (si algo no cuadra)
1. En DuckDNS, vuelve a apuntar los dominios a **88.151.197.44** (OuiHeberg).
2. En minutos estás como hoy. Los datos de OuiHeberg no se tocan hasta el cierre.

## Aparte: el resolvedor de casa (SoundDS)
En `~/MusicDetectStudio/soundds/utilidades/resolvedor-DIAGNOSTICO.md` te dejé qué
verificar. Ni el VPS lo arregla ni lo empeora: es tema de IP residencial.