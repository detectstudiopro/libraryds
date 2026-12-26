# Despliegue de LibraryDS v2.7.0 — registro, verificación y recuperación

> Instancia de validación técnica (puerto 5110), 06/11/2026.
> Esta instancia **no ejecutó** ningún despliegue: todo lo relativo a producción
> se comprobó en **solo-lectura** (HTTPS `/health`, `md5sum` remotos, `ls` de copias).

## 1. Estado

- **v2.7.0 está desplegada en producción** desde el 06/11/2026 ~09:28, ejecutado por
  la instancia de despliegue con autorización expresa del usuario (anotada en
  `PROGRESO.md`, entrada «Despliegue v2.7.0 a producción»).
- Verificación independiente de esta instancia (06/11/2026, ~09:55):

| Comprobación (solo lectura) | Resultado |
|---|---|
| `https://libraryds.duckdns.org:5002/health` | `{"status":"ok","version":"2.7.0"}` ✓ |
| Sellos `?v=` en el HTML servido | 8 × `?v=2.7.0`, 0 × `2.5.16` ✓ |
| md5 local ↔ Pi (8 ficheros clave) | idénticos: script.js, style.css, index.html, i18n.js, auth.js, fuente woff2, idiomas/es.json, backend/app.py ✓ |
| `/fonts/libre-baskerville-400-latin.woff2` | 200 · 33852 B (igual que local) ✓ |
| `/idiomas/es.json`, `/i18n.js?v=2.7.0` | 200 ✓ |
| `POST /analyze` sin sesión | 401 ✓ |
| `GET /api/admin/usuarios` sin sesión | 401 ✓ |
| Backup remoto pre-despliegue | presente: `/share/libraryds/backups/app.bak_predeploy_20261106_092859` (29,4 M, `backend/version.txt` = **2.6.0**) ✓ |

## 2. Manifiesto (archivos y hashes)

- `despliegue/manifiesto_v270.sha256` — **99 ficheros**: `backend/*.py` +
  `backend/version.txt`, frontend base (index/script/style/auth/i18n/manifest),
  `frontend/idiomas/`, `frontend/img/`, `frontend/fonts/`, `despliegue/addon/`
  (config.yaml, Dockerfile, iconos), `subir.sh`, `version.py`.
- Verificación en cualquier momento:

```bash
cd /Users/albertruiz/LibraryDS        # raíz del proyecto
shasum -a 256 -c despliegue/manifiesto_v270.sha256
```

- Delta frente al estado previo (backup 04/11): **5 ficheros nuevos**
  (`backend/pruebas_v270.py` + 4 woff2 de `frontend/fonts/`) y **10 modificados**
  (`backend/app.py`, `backend/pruebas_auth_oauth.py`, `backend/version.txt`,
  `frontend/{auth.js,index.html,script.js,style.css}`, `frontend/idiomas/{es,ca,en}.json`).
  Nada eliminado. `frontend/img/` sin cambios (hashes idénticos).

## 3. Copias de seguridad disponibles

| Copia | Cuándo | Verificación |
|---|---|---|
| `.backups/libraryds_pre_mejoras_20261104_093127.tar.gz` (6,3 M) | previo a TODO el trabajo v2.7.0 | SHA256 `9b2d573253a2f928714287ab7b8e7f7848efe1136c14fef39602937551086720` ✓ (copiado desde el temporal para que sea durable) |
| `.backups/libraryds_pre_deploy_v2.7.0_20261106_092856.tar.gz` (69 ficheros) | 06/11 09:28, previo al despliegue | existe ✓ |
| `versiones/integracion_v270_20261106_062229/` + `SHA256SUMS` | 06/11 06:22, estado validado | 987/987 OK ✓ |
| Pi: `/share/libraryds/backups/app.bak_predeploy_20261106_092859` (29,4 M) | 06/11 09:28, app **2.6.0** | presente ✓ |

**Nota de integridad**: tras la instantánea (06:22) se modificaron 4 ficheros a
propósito, todos fuera del código en ejecución salvo uno: `frontend/index.html`
(sello obsoleto `i18n.js?v=2.5.16` → `2.7.0`), `despliegue/version.py`
(`i18n.js` añadido a `RECURSOS` para que `--index` lo estampe), `PROGRESO.md`
(entrada del despliegue) y `despliegue/subir.sh` (ver §5). El árbol actual
coincide con la instantánea en los otros 983 ficheros
(`shasum -a 256 -c versiones/integracion_v270_20261106_062229/SHA256SUMS`
desde la raíz: 983 OK + los 4 esperados).

## 4. Procedimiento de recuperación (rollback a 2.6.0)

Solo si hay que volver atrás. **No toca datos** (`/share/libraryds`: usuarios,
sesiones, claves y uploads viven fuera de `/share/libraryds/app`).

```bash
PI=192.168.0.58; KEY=~/.ssh/mds_rpi
BAK=/share/libraryds/backups/app.bak_predeploy_20261106_092859

# 0) Salvaguarda del estado actual (por si acaso)
ssh -i $KEY root@$PI "cp -r /share/libraryds/app \
  /share/libraryds/backups/app.bak_rollback_\$(date +%Y%m%d_%H%M%S)"

# 1) Restaurar el código en /share y en los contextos de build
ssh -i $KEY root@$PI "
  rm -rf /share/libraryds/app && cp -r $BAK /share/libraryds/app
  rm -rf /local_apps/libraryds/backend /local_apps/libraryds/frontend
  cp -r /share/libraryds/app/backend /share/libraryds/app/frontend /local_apps/libraryds/
  rm -rf /addons/libraryds/backend /addons/libraryds/frontend
  cp -r /share/libraryds/app/backend /share/libraryds/app/frontend /addons/libraryds/
"

# 2) Manifest del add-on previo (config.yaml = 2.6.1, está en la copia previa
#    a todo el trabajo v2.7.0, ya en .backups/)
tar -xzf .backups/libraryds_pre_mejoras_20261104_093127.tar.gz \
    despliegue/addon/config.yaml -O > /tmp/config_rollback.yaml
scp -i $KEY /tmp/config_rollback.yaml root@$PI:/addons/libraryds/config.yaml
scp -i $KEY /tmp/config_rollback.yaml root@$PI:/local_apps/libraryds/config.yaml

# 3) Reiniciar el add-on y verificar
ssh -i $KEY root@$PI '
  curl -s -X POST -H "Authorization: Bearer $SUPERVISOR_TOKEN" \
       http://supervisor/addons/local_libraryds/restart >/dev/null
  sleep 6; curl -sk --max-time 8 https://127.0.0.1:5002/health; echo'
curl -sk --max-time 8 https://libraryds.duckdns.org:5002/health   # debe decir 2.6.0
```

- El `Dockerfile` del add-on **no cambió** en 2.7.0 → no hay que restaurarlo.
- Tras el rollback (o tras cualquier despliegue), el HTML se cachea 12 h en
  Werkzeug: en el iPhone hace falta recarga firme para ver la vuelta atrás.
- Rollback documentado pero **no necesario**: el despliegue 2.7.0 verificó OK.

## 5. Notas de este despliegue

- `despliegue/subir.sh` quedó parcheado en esta sesión: añade `frontend/fonts`
  al tar de subida (v2.7.0 autoaloja las woff2 de Libre Baskerville; sin este
  paso la tipografía no llegaría a producción). El despliegue real de 2.7.0 ya
  incluyó las fuentes por el procedimiento «frontend limpio» de la instancia
  de despliegue (verificado: 4 woff2 presentes en el árbol remoto).
- `subir.sh publicar` (sin bump) es el nivel correcto para republicar 2.7.0;
  `pequeno|mediano|base` crearían una versión superior.
- `backend/config_ia.json` (credenciales SMTP) **no viaja** en el tar: la
  configuración de producción se conserva en cada actualización.
- **Pendiente humano**: verificación visual en iPhone/Safari (caché de HTML,
  render de la tipografía nueva y de los estados vacíos en dispositivo real).
