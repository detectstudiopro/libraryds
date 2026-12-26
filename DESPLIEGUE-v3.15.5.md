# DESPLIEGUE-v3.15.5.md — Cuentas, identidad, correo y Free/Pro

**Estado: DESPLEGADA, ACTIVADA Y VERIFICADA EN PRODUCCIÓN.**

Reinicio realizado por el propietario en OuiPanel el 12/11/2026 (~22:20). El
proceso en memoria ejecuta **v3.15.5** (demostrado por rutas que no existían en
3.15.4 y por textos que cambiaron). Verificación: **38/38** comprobaciones.

**Incidencia propia corregida**: en la primera transferida omití
`frontend/style.css` (la corrección de contraste). La detectó la validación en
navegador real, se transfirió (96909 B, SHA-256 verificado) y se comprobó el
contraste medido en producción: **12,78:1**.

| | |
|---|---|
| Versión anterior en producción | v3.15.4 |
| Versión transferida | **v3.15.5** |
| Servidor | OuiHeberg #75382 — `gm59-mrs.ouiheberg.com`, SFTP 2022, `/LibraryDS-OuiHeberg/`, datos en `/datos/` |
| Ficheros transferidos | 10 (todos verificados por descarga + SHA-256) |
| Copia recuperable previa | `/Users/albertruiz/LibraryDS-BACKUPS/copia_produccion_v3.15.4_antes_v3.15.5_20261112_214616` (178 ficheros, 91 MB, **fuera de `versiones/`**, con `MANIFIESTO.json` + `RESTAURACION-PRUEBA.txt`) |
| Prueba de restauración | ✔ 157/157 ficheros restaurados coinciden con el SHA-256 y la aplicación restaurada arranca con sus datos |
| Estado del proceso | ⚠ **sigue ejecutando la v3.15.4 en memoria** (gunicorn no recarga solo) |

> **Nota sobre la activación**: la portada por sí sola **no** demostraba que el
> código nuevo estuviera en memoria (el `index()` de la versión anterior también
> sustituye los marcadores leyendo `version.txt` del disco). La prueba real fue el
> comportamiento del API. Durante la ventana sin reinicio se comprobó que las
> rutas nuevas daban 405 y el mensaje de recuperación seguía hablando de «enlace».

---

## 1. Copia recuperable previa (antes de tocar nada)

| Comprobación | Resultado |
|---|---|
| Árbol completo de la aplicación | ✔ `backend/` (47), `frontend/` (98), `wsgi.py`, `app.py`, `requirements.txt`, `version.txt`, docs |
| Datos | ✔ `usuarios.json`, `sesiones.json`, `config_ia.json` (credenciales), `vinculaciones.json`, `cache_ia.json`, `eventos_seguridad.json`, `free_prueba.json`, `secrets/lds_nvidia_key` |
| Documentos de usuario | ✔ `datos/uploads` (16 ficheros, 50 MB) |
| Integridad | ✔ `MANIFIESTO.json` con SHA-256 de los 157 ficheros (89,8 MB), 0 discrepancias |
| **Prueba de restauración real** | ✔ desempaquetado en área aislada: 157/157 coinciden; la app importa `auth.py`/`oauth_externo.py`; usuarios, vinculaciones y credenciales de Google y Microsoft presentes y correctos |
| Ubicación | `/Users/albertruiz/LibraryDS-BACKUPS/…` — **fuera del repositorio y fuera de `versiones/`**, a propósito (una limpieza de `versiones/` no puede alcanzarla) |

Excluido de la copia: `__pycache__` (no necesario para restaurar).

## 2. Protección de datos y otros proyectos

| Recurso | Estado |
|---|---|
| `/datos/` (usuarios, sesiones, credenciales, documentos) | ✔ intacto: mismos tamaños y fechas |
| `wsgi.py`, `app.py` raíz, `requirements.txt`, `LEEME-OUIPANEL.md` | ✔ no transferidos |
| `backend/terceros/`, `traductor.py`, `motor_*.py`, `correccion.py`, … | ✔ no transferidos |
| `frontend/script.js`, `style.css`, `i18n.js`, `ocr*.js`, `img/`, `fonts/`, `manual/`, `vendor/` | ✔ no transferidos |
| SkateDS / NucleoIA | ✔ no tocados |
| `versiones/` | ✔ no borrada ni reorganizada |

Los scripts de despliegue (`despliegue/version.py`, `despliegue/verificar_produccion.sh`)
solo leen/escriben ficheros del propio proyecto: ninguna ruta alcanza a otros.

## 3. Transferencia y verificación

**10 ficheros**, uno por sesión SFTP con verificación de tamaño en sesión, y
**verificación posterior por descarga + SHA-256: 10/10 idénticos** al código local:

`backend/{app.py, auth.py, oauth_externo.py, version.txt}`,
`frontend/{auth.js, index.html, idiomas/{es,ca,en}.json}`, `version.txt`.

Orden: los 9 de código primero y `frontend/index.html` el último, para minimizar la
ventana entre el fichero en disco y el proceso que lo sirve.

## 4. Validación en producción

`LDS_VERSION_ESPERADA=3.15.5 bash despliegue/verificar_produccion.sh` →
**38/38 correctas** (0 fallidas), tras el reinicio y la transferencia de
`style.css`.

### Pruebas de que el PROCESO EN MEMORIA ejecuta v3.15.5

| Prueba | Resultado |
|---|---|
| `POST /api/auth/recuperar/verificar` (ruta inexistente en 3.15.4) | ✔ **400** (existe y valida) |
| `POST /api/auth/nombre` | ✔ **401** (existe, protegida) |
| `POST /api/auth/pro/solicitar` | ✔ **401** |
| `GET /api/auth/nombre/disponible` | ✔ **401** |
| `POST /api/admin/correo/prueba` | ✔ **401** |
| `POST /api/auth/recuperar/confirmar` sin token | ✔ «Falta el **código** recibido.» (texto nuevo) |
| `GET /api/auth/recuperar/solicitar` | ✔ habla del «**código** de recuperación de 6 cifras» (texto nuevo) |

### En navegador real

| Pantalla | Resultado |
|---|---|
| «Recuperar contraseña» | ✔ visible; texto del **código de 6 cifras** y 15 minutos; botón «Enviarme un **código**» |
| Pantalla del código | ✔ campo de 6 cifras, «Verificar código», «Enviar otro código», caducidad visible |
| Código incorrecto | ✔ error «codigo no valido» y **no** aparece el formulario de contraseña |
| Contraste medido | ✔ título y texto: `rgba(250,246,233,.92)` → **12,78:1** (antes 1,8:1) |

### Seguridad del flujo (sin cuenta válida)

| Intento | Respuesta |
|---|---|
| Código inventado `123456` | ✔ «código o enlace no válido» |
| Token inventado (64 hex) | ✔ «código o enlace no válido o ya utilizado» |
| Contraseña corta | ✔ rechazada |

### ✔ En verde (38)

- `/health` responde; portada sin marcadores `{{LDS_VERSION}}` visibles ni caché.
- Recursos nuevos **ya servidos desde disco** (openresty sirve estáticos del disco):
  `auth.js` con la pantalla del código de 6 cifras, el reenvío y la repetición de
  contraseña; `es/ca/en.json` con los textos nuevos; `auth.js` con el cambio de
  nombre en «Mi cuenta».
- Rutas de administración sin sesión → 401 (protegidas).
- Login sin datos / con datos falsos → 401 sin enumerar cuentas.
- Google operativo con **callback HTTPS correcto**; Microsoft configurado con
  callback HTTPS, PKCE S256, state y nonce; callback sin código → error honesto.
- `/traducir` → 401 (protegida viva); `/manifest.webmanifest` → 200.
- Contraseña corta rechazada en recuperación.

### ✗ Ninguna

Las 5 que quedaron pendientes antes del reinicio pasaron a verde tras activarlo
(ytras transferir `style.css`).

## 5. Incidencias

| Incidencia | Resolución |
|---|---|
| El proceso de producción seguía con la v3.15.4 en memoria tras transferir los ficheros | **reinicio del propietario en OuiPanel** (el acceso SFTP no permite ejecutar comandos remotos: `exec request failed`). Sin reinicio las rutas nuevas daban 405 |
| La portada parecía ya actualizada **sin** reinicio | se comprobó la causa: `index()` de la versión anterior también sustituye los marcadores leyendo `version.txt` del disco; **no es prueba de activación**. La prueba real es el comportamiento del API |
| **Olvidé transferir `frontend/style.css`** (la corrección de contraste) | lo detectó la validación en navegador real (los textos medían 1,8:1 todavía); se transfirió (96909 B, SHA-256 verificado) y se midió en producción: **12,78:1**. Lección: la verificación debe medir el resultado en el navegador, no solo contar ficheros |
| `/api/auth/oauth/microsoft` y `/api/auth/oauth/google` siguen pendientes de prueba real de extremo a extremo | Microsoft se denegó la autorización en la prueba manual; Google funciona desde v3.15.4 |

## 6. Rollback

- Copia recuperable completa y **verificada por restauración real**:
  `/Users/albertruiz/LibraryDS-BACKUPS/copia_produccion_v3.15.4_antes_v3.15.5_20261112_214616`
  (instrucciones en `RESTAURACION-PRUEBA.txt` de esa carpeta).
- Procedimiento: detener el servicio → subir `backend/`, `frontend/`, `wsgi.py`,
  `app.py`, `requirements.txt`, `version.txt` de la copia → `/health` debe volver a
  decir `3.15.4` → arrancar. **No tocar `/datos/`.**

## 7. Lo que falta para terminar

1. **Reiniciar** el servicio en OuiPanel (propietario).
2. Ejecutar `LDS_VERSION_ESPERADA=3.15.5 bash despliegue/verificar_produccion.sh`
   → debe dar **38/38**.
3. **Probar el envío real por Gmail**: Administración → Correo → «Enviar correo de
   prueba» (la contraseña de aplicación ya está configurada; el SMTP aparece activo
   en `/api/auth/oauth/estado` → `smtp: true`).
4. **Recibir el código real** de recuperación y completar el cambio de contraseña.
5. **Microsoft de extremo a extremo**: completar la autorización (en la prueba
   manual se denegó).
6. Comprobar con sesión de administrador: «Mi cuenta» (Microsoft, nombre),
   solicitudes Pro y la banda Pro.
