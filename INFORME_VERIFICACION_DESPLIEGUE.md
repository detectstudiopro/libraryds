# Informe de verificación previa al despliegue — LibraryDS

Fecha: 2026-10-27 · Ámbito: backend y despliegue (coordinado con el agente de frontend)
Proyecto: `/Users/albertruiz/LibraryDS` · Dominio objetivo: `libraryds.duckdns.org`

---

## 1. Confirmación del destino real (no por nombres ni comentarios)

Verificado por SSH con la clave `~/.ssh/mds_rpi` contra `homeassistant.local`:

| Comprobación | Evidencia |
|---|---|
| Es la Raspberry Pi con HAOS | `hostname` = `core-ssh`; kernel `6.18.39-haos-raspi`, `aarch64`, Alpine 3.24.1 |
| Add-on SkateDS vivo y intacto | `ha apps info local_mds` → `state: started`, `version 1.1.0` |
| SkateDS responde | `curl -k https://192.168.0.58:8642/` → **200**, `<title>Entrar — SkateDS</title>` |
| IP real de la Pi en LAN | `homeassistant.local` → `192.168.0.58` |
| Destino LibraryDS preparado | `/share/libraryds/` (app, backups, usuarios.json 0600) y `/local_apps/libraryds/` (Dockerfile, config.yaml, run.sh), creados 21:28 por el agente de frontend |
| Add-on movido a la tienda | `/addons/libraryds` existe (21:44); **instalado y arrancado** por el agente de frontend: `ha apps info local_libraryds` → `state: started`, `version 1.5.0` |
| LibraryDS responde en la Pi | `curl -sk https://192.168.0.58:5002/health` → **200** `{"status":"ok"}`; `/` → 200 con `<title>LibraryDS - Análisis Literario</title>`; login vacío → 401 (ruta de auth viva) |

Nota: en la red interna de HAOS, los puertos mapeados de los add-ons se alcanzan
desde los contenedores en `172.30.32.1` (así lo aprovecha el nginx de SkateDS);
desde la LAN, en la IP de la Pi (`192.168.0.58`).

## 2. Errata «Patata»

- `grep -ri patata` en `/Users/albertruiz/LibraryDS` → **0 archivos**.
- En `/Users/albertruiz/MusicDetectStudio` → **0 líneas**.
- En los ficheros ya desplegados en la Pi (`/local_apps/libraryds`, `/share/libraryds`) → **0 apariciones**.
- Origen: fue una errata en un mensaje del asistente («Patata Pi» por «Raspberry Pi»). No entró en ningún archivo ni comando.

## 3. Copias de seguridad (recuperables, verificadas)

| Copia | Verificación |
|---|---|
| `.backups/libraryds_pre_auth_20261027.tar.gz` (agente frontend, 20:08) | `tar -tzf` OK (43 entradas), extracción de prueba OK |
| `.backups/libraryds_pre_despliegue_20261027_212155.tar.gz` (esta sesión) | sha256 `de795992…cc115`, 8 entradas, extracción de prueba OK y `cmp` de `backend/app.py` idéntico |
| `.bak_*` de frontend | 12 copias fechadas (ribbon, admin modal, segunda doc…), convención del proyecto |
| Pi: `/share/libraryds/backups/` | contiene `instalacion.log` del despliegue; los DATOS (usuarios.json) viven fuera de `app/` y no se tocan al actualizar |
| Restauración Mac | `tar -xzf .backups/<copia>.tar.gz -C <destino>` y `launchctl kickstart -k gui/$(id -u)/com.albertruiz.libraryds` |

## 4. Diferencias LibraryDS ↔ SkateDS (sin mezcla posible)

| Recurso | SkateDS (verificado) | LibraryDS (desplegado/preparado) |
|---|---|---|
| Add-on (slug real) | `local_mds` | `local_libraryds` (config.yaml `slug: libraryds`) |
| Puerto | 8642 | 5002 (mapeo propio del add-on) |
| Carpeta de datos en la Pi | `/share/musicdetectstudio` | `/share/libraryds` |
| Código vivo en la Pi | `/share/musicdetectstudio/app` | `/share/libraryds/app` |
| Origen de compilación | `/local_apps/mds` | `/local_apps/libraryds` |
| Cookie de sesión | `mds_sesion` | `lds_sesion` (comentario verificado en `backend/auth.py`) |
| Fichero de usuarios | `usuarios.json` en su DATOS | `usuarios.json` en `LDS_DATOS` propio |
| Dominio | `musicds.duckdns.org` | `libraryds.duckdns.org` (pendiente de alta en DuckDNS, ver §7) |
| Claves/proveedores IA | propios | propios (clave Groq gestionada por admin, fichero 0600) |

Nada compartido: ni ficheros, ni cookies, ni usuarios, ni puertos. Verificado en
código (`auth.py` declara explícitamente los almacenes independientes) y en la Pi
(carpeta y add-on separados; `local_mds` sigue `started`).

## 5. Estado del backend y despliegue local (Mac)

- Servicio `com.albertruiz.libraryds` (launchd, puerto 5002) **recargado** esta
  sesión con el backend v1.5 tras pasar la puerta de seguridad:
  - `py_compile` de `app.py`, `auth.py`, `crear_admin.py` → OK
  - Arranque aislado (LDS_DATOS temporal, puerto 5103) → `/health` OK,
    `POST /api/auth/login` vacío → 401, `/api/admin/estado` → 401, `/` → 200
- Verificación tras recargar: `/health` = `{"status":"ok"}`; login → 401 (antes,
  con el código antiguo del domingo, devolvía 405); `/` → 200.
- Herramienta nueva: `backend/verificar_entorno.py` (lectura por defecto;
  `--arrancar` ejecuta la prueba aislada). Resultado actual: **apto** (puerto
  5002 ocupado = el propio servicio, aviso esperado).
- Arranque de primer admin en una máquina nueva: `python3 backend/crear_admin.py`.

## 6. Qué NO se ha tocado

- **Frontend** (`index.html`, `script.js`, `style.css`, `auth.js`): del agente de
  frontend. Sin una sola escritura.
- **`backend/app.py`, `auth.py`, `crear_admin.py`**: leídos para verificar el
  contrato (`LDS_DATOS`, `LDS_FRONTEND`, `LIBRARYDS_PORT/HOST`, `LDS_SSL_CERT/KEY`),
  nunca escritos.
- **SkateDS / MusicDetectStudio**: solo lecturas puntuales de `despliegue-pi/`
  para conocer el procedimiento. Sin modificaciones.
- **Home Assistant, DuckDNS, nginx, router**: sin cambios (ver §7).
- **`/Users/albertruiz/DetectStudio`**: nada (proyecto distinto).

## 7. Pasos restantes que afectan a servicios COMPARTIDOS (requieren tu OK)

1. **Alta del dominio en DuckDNS**: el certificado actual de `/ssl` cubre
   `musicds.duckdns.org` y `ruizalonso.duckdns.org`. Para `libraryds.duckdns.org`
   hay que añadir el subdominio en la configuración del add-on **Duck DNS** y
   dejar que renueve el certificado (afecta a un add-on compartido de HA).
2. **Proxy NGINX**: una vez el certificado cubra el dominio, instalar
   `lds.conf` en la carpeta que incluye el add-on NGINX (`/share/nginx_proxy/`,
   mismo mecanismo que `mds.conf`) con `server_name libraryds.duckdns.org` y
   `proxy_pass https://172.30.32.1:5002`. Instalarlo antes del certificado
   rompería la recarga de NGINX y afectaría al acceso remoto de SkateDS: por eso
   va al final y con confirmación.
3. **Instalación del add-on en la Pi**: completada por el agente de frontend
   (`local_libraryds` started, v1.5.0). Verificación de extremo a extremo desde
   el Mac: health 200, frontend 200, auth activa (401 sin credenciales).

## 8. Verificación final realizada (27 Oct 2026, ~22:05)

```bash
curl -sk https://192.168.0.58:5002/health    # {"status":"ok"}  (200)
curl -sk https://192.168.0.58:5002/          # <title>LibraryDS - Análisis Literario</title> (200)
curl -sk -X POST -d '{}' https://192.168.0.58:5002/api/auth/login  # 401 (auth activa)
ha apps info local_libraryds                  # state: started, version 1.5.0
curl -sk https://192.168.0.58:8642/          # 200, SkateDS intacto
```

Pendiente solo el acceso remoto, que requiere los pasos de §7 (DuckDNS + nginx):

```bash
curl -sk https://libraryds.duckdns.org/health     # acceso remoto, tras §7
```
Y prueba manual en Safari/Chrome: login, 7 paneles, Ribbon, subida de documentos.
