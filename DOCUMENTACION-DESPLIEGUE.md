# LibraryDS — Autenticación, despliegue y acceso remoto (v1.6.0)

**Fecha:** 28/10/2026 · **Versión:** backend 1.6.0 / add-on 1.6.0
**Mecanismo replicado de:** SkateDS (`MusicDetectStudio/despliegue-pi/`, add-on `local_mds`)

## 1. Qué se añadió en v1.5

- **Autenticación y roles** (réplica del patrón de SkateDS, con almacenes PROPIOS):
  - Módulo `backend/auth.py`: PBKDF2-SHA256 con 200.000 iteraciones, sesiones
    por cookie **`lds_sesion`** (HttpOnly, SameSite=Lax, 30 días), roles
    **free / pro / admin**, bloqueo temporal tras 10 fallos de login,
    claves Pro de un solo uso con caducidad (365 días).
  - Almacenes en el directorio de datos (`LDS_DATOS`; por defecto `backend/`,
    en producción `/share/libraryds/`): `usuarios.json` (0600), `sesiones.json`,
    `claves_pro.json`, `config_ia.json` (clave Groq, 0600, **nunca se sirve**).
  - **Nada se comparte con SkateDS**: ni cookie, ni usuarios, ni ficheros.
- **Protección en el servidor** (`app.py`, gancho `before_request`, lista de
  permitidos): públicos solo `/`, `index.html`, `script.js`, `auth.js`,
  `style.css`, `favicon.ico`, `/health` y `/api/auth/*`. **Todo lo demás exige
  sesión** — incluidas las rutas de análisis sin prefijo (`/analyze`,
  `/literario`, `/correccion`, `/traducir`, `/consultar`, `/archivos/*`,
  `/imagen/*`) — y **`/api/admin/*` exige rol admin** (403 para free/pro).
- **Endpoints nuevos**: `/api/auth/{session,login,logout,cambiar-contrasena,
  activar-pro}` y `/api/admin/{usuarios,usuarios,claves,ia,estado}` (usuarios
  con CRUD y roles, claves Pro generables/revocables, estado de IA).
- **Clave Groq por administración**: `POST /api/admin/ia/groq/clave` la guarda
  en `config_ia.json` (0600); `groq_disponible()`/`groq_chat()` la leen del
  fichero primero y del entorno como respaldo. La API `/api/admin/ia` informa
  del estado **sin revelar la clave**.
- **Frontend**: `frontend/auth.js` (fichero nuevo, autocontenido — no toca
  `script.js` ni `style.css` del editor/DSWORD): overlay de login, distintivo
  de usuario, cambio de contraseña propia, botón **⚙️ Admin visible solo para
  administradores**, ventana **🛡️ Servidor** (usuarios, roles, claves Pro,
  clave Groq) solo para admin, y reacción global a 401. Único cambio en
  `index.html`: la línea `<script src="auth.js"></script>`.
- **Adaptaciones para el despliegue**: `LDS_DATOS`, `LDS_FRONTEND`,
  `LIBRARYDS_HOST`, `LIBRARYDS_PORT` y TLS opcional (`LDS_SSL_CERT`/`LDS_SSL_KEY`).
  En el Mac todo sigue igual que antes (host local 127.0.0.1:5002).

## 2. Despliegue en la Raspberry Pi (Home Assistant OS)

- **Add-on local propio**: `/local_apps/libraryds/` (Dockerfile + config.yaml +
  run.sh; copia espejo en `/addons/libraryds/`) — patrón idéntico al add-on
  `local_mds` de SkateDS. Imagen `ghcr.io/home-assistant/base:3.21` con Python,
  Flask, Flask-CORS, Pillow, certifi, tesseract (spa+eng+cat) y pyspellchecker.
  Slug instalado: **`local_libraryds`**.
- **Código en vivo**: `/share/libraryds/app/` (backend + frontend). Actualizar
  = copiar ficheros y **Reiniciar** el add-on en Home Assistant, sin
  reconstruir imagen (igual que SkateDS).
- **Datos en `/share/libraryds/`** (fuera de `app/`): usuarios, sesiones,
  claves, uploads, `app.log`, copias de respaldo — incluidos en los backups
  de Home Assistant y nunca tocados al actualizar.
- **Servicio persistente**: el add-on arranca con HA (`boot: auto`,
  `startup: services`) y se reinicia solo si cae (supervisor).
- **HTTPS**: `run.sh` copia los certificados de Let's Encrypt (`/ssl`, que
  renueva el add-on DuckDNS) a `/share/libraryds/tls` y la app sirve **HTTPS
  en el puerto 5002** (mismo patrón que SkateDS en el 8642).

## 3. Dominio y acceso remoto

- Dominio **`libraryds.duckdns.org`** (creado manualmente en la cuenta DuckDNS;
  resuelve a la IP de casa, verificado el 27/10/2026).
- Añadido a la **lista de dominios del add-on DuckDNS** (con copia previa de
  sus opciones en `/share/libraryds/backups/duckdns_options_backup.json` y
  respaldo local). Certbot emitió certificado que cubre los **tres** dominios
  (libraryds + musicds + ruizalonso). Home Assistant y SkateDS no se vieron
  afectados (renuevan el mismo certificado al reiniciar).
- **Acceso previsto**: `https://libraryds.duckdns.org:5002`
  (el 443 lo ocupa Home Assistant; el 8642, SkateDS).
- **PENDIENTE (acción del administrador en el router)**: regla de
  **reenvío de puerto TCP 5002 externo → 192.168.0.58:5002**, igual que la
  existente del 8642. Sin ella, el dominio resuelve pero el puerto no contesta
  desde fuera (comprobado por hairpin el 27/10/2026).

## 4. Actualización y recuperación

**Actualizar (procedimiento normal, desde el Mac):**
```
./despliegue/subir.sh [pequeno|mediano|base] "descripción del cambio"
```
El script: sube la versión (version.txt + config.yaml del add-on + CAMBIOS.txt),
estampa `?v=X.Y.Z` en frontend/index.html (caché-busting: el iPhone descarga
ficheros nuevos), copia backend/ + frontend/ a `/share/libraryds/app` y a los
contextos de build, copia `icon.png`/`logo.png` del add-on, reinicia
`local_libraryds` y comprueba `/health` público. Los DATOS de
`/share/libraryds` (usuarios, sesiones, claves, uploads) nunca se tocan.

**OJO con las DEPENDENCIAS (Dockerfile)**: `subir.sh` cubre código. Si cambia
`despliegue/addon/Dockerfile` (paquetes nuevos), hay que RECONSTRUIR la imagen:
copiar el Dockerfile a `/local_apps/libraryds/` y `/addons/libraryds/`, recargar el
almacén (`POST /store/reload`) y ejecutar `ha apps update local_libraryds` (equivale a
Actualizar en Home Assistant). Así se instaló python-docx (v1.7.0); sin ese paso, el
código nuevo no encontraría el paquete.

**Tras actualizar**: comprobar en el iPhone que `/health` devuelve la versión
nueva (sin login) y recargar la app (el ?v= fuerza los ficheros nuevos).

**Recuperación**:
- Código: la imagen del add-on lleva copia interna; si `/share/libraryds/app`
  se pierde, el add-on usa la copia de la imagen.
- Datos: `/share/libraryds/` entra en los backups automáticos de Home
  Assistant (Google Drive Backup instalado) — restaurar la carpeta.
- Backups de código previos a cada despliegue:
  `/share/libraryds/backups/app.bak_predeploy_*` (los crea subir.sh).
- Opciones de DuckDNS: `/share/libraryds/backups/duckdns_options_backup.json`.
- Copias en el Mac: `~/LibraryDS/.backups/libraryds_pre_*.tar.gz`.

**PWA / iconos (v1.6.0)**: el icono maestro es `despliegue/icono_maestro.icns`
(diseño de DetectStudio); `despliegue/icono.py` genera todos los tamaños
(frontend/img + icon.png/logo.png del add-on). El iPhone lo añade con
Compartir → «Añadir a pantalla de inicio» (usa apple-touch-icon 180 y el
manifest, display standalone, theme #10151b).

**Desinstalar el motor**: HA → Aplicaciones → LibraryDS → Desinstalar (los
datos de `/share/libraryds` se conservan; borrarlos aparte si se quiere).

## 5. Pruebas ejecutadas (evidencia en la sesión del 27/10/2026)

| Prueba | Local (Mac 5102 y 5002) | Producción (Pi, HTTPS) |
|---|---|---|
| `/health`, cáscara y estáticos públicos | 200 | 200 |
| `/analyze`, `/literario`, `/config-ia`, `/archivos` sin sesión | 401 | 401 |
| login con contraseña errónea | 401 | 401 |
| login admin correcto | 200 + cookie | 200 + cookie |
| `/api/admin/*` con usuario free | 403 | 403 |
| crear usuario, listar, cambiar rol/estado | OK | OK (crear/listar) |
| clave Pro: generar, activar, reutilizar rechazada | OK | OK |
| logout → acceso posterior | 401 | 401 |
| `/analyze` y `/consultar` con sesión (funciones intactas) | 200 | 200 |
| HTTPS en 5002 + certificado con las 3 SANs | — | ✔ |
| `https://libraryds.duckdns.org:5002` desde fuera | **PENDIENTE regla router** |

## 6. Notas de seguridad

- La clave de la API de Groq (si se configura) vive solo en el servidor (0600)
  y jamás se devuelve al cliente; el panel solo dice si está activa.
- El token de DuckDNS está en las opciones del add-on (como siempre estuvo);
  al manipularlas por API se llegó a imprimir en un registro de sesión
  interna: conviene **regenerarlo en duckdns.org** si se quiere ser estricto
  y actualizarlo en HA → DuckDNS → Configuración.
- La contraseña del usuario `admin` se entregó por mensaje directo y debe
  cambiarse en el primer acceso (botón 🔑 de la cabecera).

---

## 7. Incidencia conocida y CORREGIDA: ficheros nuevos fuera del paquete (3 Nov 2026)

### Qué pasó
En el despliegue de **v2.5.16** (Bloque D, internacionalización) el procedimiento
copió todo lo que siempre copia, pero el Bloque D había añadido dos rutas
**nuevas** que no estaban en la lista:

- `frontend/i18n.js` (cargador y diccionarios de interfaz)
- `frontend/idiomas/{es,ca,en}.json` (los diccionarios)

Consecuencia: la app arrancaba en 2.5.16, pero la pantalla de acceso habría
quecido sin traducir y el selector de idioma sin efecto. **No llegó a afectar al
usuario**: se detectó en la verificación de hashes posterior al despliegue
(comparación byte a byte local vs. Pi), antes de dar el despliegue por bueno.

### Corrección definitiva aplicada
Una línea en `despliegue/subir.sh` (lista de ficheros del tar):

```
frontend/auth.js frontend/i18n.js frontend/idiomas \
frontend/manifest.webmanifest frontend/img
```

Repositorio actualizado y despliegue **republicado y verificado** (12/12 ficheros
idénticos byte a byte).

### Prevención para futuros despliegues
1. **Toda ruta nueva del frontend debe añadirse a la lista del tar en
   `subir.sh`** en el mismo cambio que la crea. Si se olvida, el síntoma es
   siempre el mismo: la app funciona pero le falta el activo nuevo.
2. **Verificación obligatoria tras desplegar**: comparar hashes de los ficheros
   desplegados con los locales, incluidos los nuevos. El procedimiento anterior
   ya incluía `/health`; la comparación de hashes es la que detecta este fallo.
3. Para un frontend que crezca mucho, la alternativa es empaquetar
   `frontend/` completo salvo exclusiones (copias `.bak*`, temporales), que es
   lo que ya hace el filtro de estáticos del backend.

### Estado
**Resuelto.** No queda ningún fichero nuevo fuera del paquete en v2.5.16.
