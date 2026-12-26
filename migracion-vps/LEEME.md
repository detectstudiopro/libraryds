# Migración a VPS — LibraryDS + SoundDS + SkateDS

Plan para sacar las tres apps del hosting compartido de OuiHeberg (que se satura
los días de mucho tráfico, p. ej. partidos de LaLiga) y llevarlas a un VPS que
controlemos nosotros, por el mismo o menor coste mensual.

> **Estado:** kit de preparación. No se ha creado ningún servidor ni se ha
> tocado producción ni el DNS. Cuando tengas el VPS, ejecutamos las fases.

---

## ¿Compensa? (veredicto honesto)

**Sí**, dadas tus circunstancias concretas:
- Pagas ~6–7 €/mes por DOS servicios de OuiHeberg; un único VPS para las tres
  apps ronda ~4–7 €/mes (confirmar precio vigente del proveedor).
- Ya sufres caídas recurrentes por saturación del nodo compartido de OuiHeberg.
- Desbloquea: LanguageTool (LibraryDS), disco para vídeo (SkateDS), libs de
  audio reales (SoundDS), paquetes del sistema, TLS y copias bajo tu control.

**El coste real no es dinero, es tu tiempo** (pasar a ser quien administra el
servidor). Se reduce mucho porque dejamos scripts hechos. Y hay salida: si no
te convence, se vuelve a OuiHeberg cambiando el DNS (ver «Vuelta atrás»).

---

## Dónde está cada cosa HOY (verificado)

| App | Dónde corre hoy | Dominio | Cómo arranca |
|---|---|---|---|
| LibraryDS | OuiHeberg · panel Python (cuenta `a31c7d6c@gm59-mrs`) | libraryds.duckdns.org | gunicorn `wsgi:application` (workers 1) |
| SoundDS | OuiHeberg · Pterodactyl (cuenta `a721612f@gm08-dc04`, puerto 8210) | soundds.duckdns.org | `python app.py` |
| SkateDS | mismo contenedor Pterodactyl (puerto 8206) | skateds.duckdns.org | `python app.py` |

Las tres apuntan a la **misma IP 88.151.197.44** (proxy OpenResty compartido de
OuiHeberg), **NO a Cloudflare** (comprobado: sin cabecera `cf-ray`). Ese edge
compartido es el que se satura en días de mucho tráfico.

---

## Arquitectura en el VPS (para 3 apps Python de bajo tráfico)

- **Sin panel** (opción recomendada): `systemd` (un servicio por app) + `nginx`
  (proxy inverso y TLS) + `certbot` (HTTPS automático).
  «Casero» = tú, pero son 4 ficheros de configuración y scripts que dejo hechos.
- Opcional más adelante: Pterodactyl auto-alojado (el mismo panel que conoces)
  o Cloudflare delante con el origen cerrado a la IP del VPS.

Ubicaciones propuestas en el VPS (ajustables):
```
/opt/libraryds/     código + venv   (gunicorn wsgi:application)
/opt/soundds/       código + venv   (python app.py  · puerto 8210 loopback)
/opt/skateds/       código + venv   (python app.py  · puerto 8206 loopback)
/srv/lds-datos/     datos persistentes ( LibraryDS /datos )
/srv/soundds-datos/ /srv/skateds-datos/   (respectivos datos)
```
nginx escucha en 443 por nombre de host y reenvía a `127.0.0.1:<puerto>`.

---

## FreeLLMAPI — DOS routers en un solo VPS (a tener muy en cuenta)

**Decisión (Albert): UN router compartido para las tres.** Hoy cada servicio corre el suyo
(Dec. D-031: LibraryDS en 31415, SkateDS en 31415, SoundDS consume el de SkateDS). En el VPS
hay **un único FreeLLMAPI**, y las tres apps apuntan a él. Es lo más simple y lo que menos
claves exige migrar.

### Un router, no «el de una app»
Para que reiniciar LibraryDS **no** tumba el IA de SkateDS/SoundDS (y al revés), el router
NO lo lanza ninguna app: vive como **su propio servicio**.

- Servicio: `freellmapi.service` (systemd) → `/opt/freellmapi/bin/node freellmapi/arrancar.mjs`.
- Escucha **solo** en `127.0.0.1:31415` (loopback; jamás sale a Internet).
- Datos en `/srv/freellmapi-datos/freellmapi/` (`freeapi.db` = claves de proveedores,
  `.encryption-key`, `router.*`), token en `/srv/freellmapi-datos/freellmapi.token` (0600),
  datos del dir 0700.
- **Las apps NO deben lanzar su propio router:** en `/opt/libraryds` y `/opt/skateds` **no**
  se copia `bin/node` ni `freellmapi/`. Así `flm_arranque.asegurar()` de cada app detecta que
  no hay nada que lanzar y **solo consume** el de 31415 (verificado: `asegurar()` corta limpio
  si falta `bin/node`). Cada app mantiene su `config` apuntando a `http://127.0.0.1:31415`
  (LibraryDS `config_ia.json: freellmapi_url`; SoundDS `ia.freellmapi_url=…/31415/v1`).

### Migración del router compartido (pasos concretos)
1. **Bajar de OuiHeberg** (SFTP, no del Mac) la instalación linux: `bin/node`,
   `freellmapi/` (arrancar.mjs, server.mjs, client-dist, node_modules) y los datos
   `<LDS_DATOS>/freellmapi/` + `freellmapi.token` + `.encryption-key`. `node_modules` de Mac
   **no sirven** (binarios nativos de linux).
2. **Cuyos datos son la «fuente» de claves:** por omisión los de LibraryDS (router más nuevo).
   Si SkateDS tenía proveedores/claves que LibraryDS no tiene, se **re-añaden** en el panel del
   router compartido (son pocas claves; se verifica antes de apagar OuiHeberg).
3. Copia **exacta** e íntegra de `freeapi.db`, `.encryption-key` y el token, con permisos
   0700/0600. ⚠️ Si se pierde `.encryption-key`, las credenciales guardadas quedan **ilegibles**.
4. Arrancar `freellmapi.service`, comprobar `curl 127.0.0.1:31415/api/ping` → ok.
5. Apuntar las tres apps a 31415 y **probar una consulta real** desde cada una antes de cantar
   victoria.

### Riesgo (honesto) y por qué lo asumimos
Si cae el router único, las tres pierden IA local **a la vez**; pero las tres **degeneran** y
tiran de proveedores externos (freeinference/runcomputer/groq/local, ya en sus cadenas). No se
cae ninguna app. A cambio, una sola clave de cifrado y una sola BD que migrar ⇒ **menos riesgo**
que arrastrar dos.

---

## Fases (nunca las tres a la intemperie a la vez)

### Fase 0 — Preparar el VPS (lo hace el propietario + yo)
1. Crear el VPS con **Debian 12 estable**, ~2–4 vCPU / 4–8 GB / 80 GB
   (80 GB pensando en el vídeo de SkateDS).
2. Endurecer: usuario no-root, `ufw` (solo 22/80/443), `fail2ban`, clave SSH.
3. Instalar base: `nginx`, `certbot`, `python3-venv`, `git`, `rsync`, `restic`
   (o `rclone`).
4. Copia de seguridad diaria al Mac + snapshot del proveedor.

### Fase 1 — LibraryDS (la más ligera; aquí ganamos LanguageTool)
- Subir código a `/opt/libraryds`, crear `venv`, `pip install -r requirements.txt`.
- Unidad systemd `libraryds.service` (gunicorn wsgi:application).
- nginx + certbot para `libraryds.duckdns.org`.
- Mover `/datos` intacto. **Ejecutar la regresión completa** (90/70/30/40/781).
- (Después) instalar Java + servidor LanguageTool y activar el módulo opcional.

### Fase 2 — SoundDS
- Igual, con sus libs de audio. Puerto 8210. nginx + TLS. Regresión.

### Fase 3 — SkateDS
- Puerto 8206 + **política de borrado de descargas de vídeo** (cron) para no
  llenar el disco. nginx + TLS. Regresión.

### Cierre
- Cuando todo lleve ~2 semanas estable en el VPS, cancelas OuiHeberg.
  Hasta entonces, OuiHeberg se queda **caliente** como vuelta atrás.

---

## Quién hace qué

| Tarea | Quién |
|---|---|
| Crear el VPS y pagarlo | **Tú** (necesita tu cuenta/tarjeta) |
| Darme IP + acceso SSH de root | **Tú** |
| Configurar servicios, nginx, TLS, systemd | Yo (por SSH) |
| Scripts de desplegar/reiniciar/copia | Yo (los dejo hechos aquí) |
| Decisiones de cancelar OuiHeberg | **Tú** |

---

## Bloques listos (copiar/pegar cuando exista el VPS)

### Unidad systemd — LibraryDS (`/etc/systemd/system/libraryds.service`)
```ini
[Unit]
Description=LibraryDS (gunicorn wsgi:application)
After=network.target

[Service]
Type=simple
User=libraryds
WorkingDirectory=/opt/libraryds
Environment=LDS_DATOS=/srv/lds-datos
ExecStart=/opt/libraryds/venv/bin/gunicorn --bind 127.0.0.1:5001 \
          --workers 1 --threads 4 --timeout 180 wsgi:application
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
```
(SoundDS/SkateDS: igual, pero `ExecStart=/opt/<app>/venv/bin/python app.py` y
`--bind`/puerto según el app, escuchando en loopback.)

### nginx + TLS
```bash
# /etc/nginx/sites-available/libraryds  (symlink a sites-enabled)
server {
  server_name libraryds.duckdns.org;
  location / { proxy_pass http://127.0.0.1:5001;
               proxy_set_header Host $host; proxy_set_header X-Real-IP $remote_addr; }
}
certbot --nginx -d libraryds.duckdns.org   # HTTPS + renovación automática
systemctl enable --now certbot.timer      # renueva solo
```

### DNS (DuckDNS)
Nada cambia de dominio: solo se apunta al VPS. Pon la IP del VPS como A record
de `libraryds`, `soundds`, `skateds` (o ejecuta el actualizador de DuckDNS en el
VPS con tu token). La IP de Hetzner es fija mientras viva el servidor.

### Copias de seguridad
- `backup.sh` (en esta carpeta): copia código + `/datos` y los empuja a un
  remoto `rclone` que configuras una vez. `systemd` timer diario.
- Snapshot del proveedor (Hetzner, un clic) como segunda red.

### Monitor de caídas (gratis)
UptimeRobot o healthchecks.io: un ping a `/health` de cada app; si falla, te
avisa. También pillaría un TLS mal renovado.

---

## Vuelta atrás (en cualquier momento)
1. En OuiHeberg todo sigue intacto (no lo tocaremos hasta el cierre).
2. Cambia los A record de DuckDNS de vuelta a `88.151.197.44`.
3. En minutos vuelves a estar como hoy. Sin pérdida: OuiHeberg tenía tus datos.

---

## Coste (orientativo, CONFIRMAR en la web del proveedor)
Hetzner Cloud CX22 (2 vCPU/4 GB/40 GB) ≈ 3–4 €/mes; CX32 (4/8/80) ≈ 5–7 €/mes.
Alternativas parecidas: OVH, Netcup, Contabo.Compara con los ~6–7 € actuales:
normalmente **igual o más barato** por las tres apps juntas.

> Nada de esto usa GPU. Todo corre en CPU.