# VERIFICACIÓN-v3.15.4.md — Comprobación real del despliegue en producción

**Fecha y hora:** 12/11/2026 16:28 – 16:50 (CET)
**Proyecto:** `/Users/albertruiz/LibraryDS` (LibraryDS; no se ha accedido a SkateDS ni NucleoIA)
**Versión local:** **v3.15.4** (`version.txt`)
**Versión real de producción:** **v3.15.4 ejecutándose en memoria** — demostrado, no supuesto (ver §1)

---

## 1. Prueba de que el proceso en memoria ejecuta v3.15.4

`/health` **no es prueba suficiente**: lee `version.txt` del disco en cada petición,
así que habría dicho `3.15.4` incluso con el código viejo en memoria. La prueba
real es comparar el HTML **servido** con el que hay **en disco**:

| | Marcadores `{{LDS_VERSION}}` | Referencias `?v=3.15.4` | Bytes |
|---|---|---|---|
| HTML **servido** por producción | **0** | **13** | 54 812 |
| HTML **en disco** (SFTP) | **13** | 0 | 54 929 |

`servido == disco.replace("{{LDS_VERSION}}", "3.15.4")` → **True**.

La sustitución solo puede hacerla el código nuevo (`index()` + `_leer_portada()` de
la v3.15.4); el proceso antiguo servía el fichero tal cual, con los marcadores a la
vista. **El proceso Python/Gunicorn tiene cargados los ficheros nuevos.**

Pruebas complementarias del código nuevo vivo:

- La URL real de autorización de Google se genera con el código desplegado:
  `302 → accounts.google.com/o/oauth2/v2/auth` con `redirect_uri=
  https://libraryds.duckdns.org/api/auth/oauth/google/callback`, `scope=openid
  email`, `state`, `nonce` y `code_challenge_method=S256` (PKCE) presentes.
- `/traducir` responde con la forma actual (`estado`, `huella`, `edad_s`) y
  `/traducir/motores` informa con honestidad de que Argos no está operativo
  (`ModuleNotFoundError: No module named 'ctranslate2'`), igual que en v3.15.3.
- Sesión de **invitado real** creada (HTTP 200) y análisis de texto real
  completado (HTTP 200 con datos), sobre el código desplegado.

---

## 1b. Microsoft pasó a estar CONFIGURADO durante la verificación

A las **16:33**, mientras se verificaba, se guardaron las credenciales de Microsoft
en Administración. Evidencia (sin leer ningún valor):

| Recurso | Antes (16:28) | Después (16:33) |
|---|---|---|
| `/datos/config_ia.json` | 190 B, claves `google_client_id`, `google_client_secret`, `stirling_activo` | **322 B**, añade `microsoft_client_id` y `microsoft_client_secret` |
| Permisos del fichero | `-rw-------` (0600) | `-rw-------` (0600), sin cambio |
| Credenciales de Google | presentes | **siguen presentes** ✔ (la conservación al guardar funciona en producción) |
| `/api/auth/oauth/estado` | `microsoft: false` | `microsoft: true` |
| `/api/auth/oauth/microsoft/inicio` | 400 «no está configurado» | **302 → `login.microsoftonline.com/common/oauth2/v2.0/authorize`** |

URL real de autorización de Microsoft medida: `redirect_uri=
https://libraryds.duckdns.org/api/auth/oauth/microsoft/callback`,
`response_type=code`, `scope=openid email profile`, con `state`, `nonce` y
`code_challenge_method=S256`. El callback sin código responde con error honesto
(`#auth=error&motivo=el proveedor no devolvió código de autorización`): **no crea
sesiones falsas**.

El script de verificación se adaptó para reconocer los dos estados de Microsoft
(configurado / no configurado) en lugar de dar por fallida una buena noticia.

## 2. Las 23 comprobaciones de `despliegue/verificar_produccion.sh`

Ejecutado completo, sin interrumpir:

| # | Comprobación | Resultado |
|---|---|---|
| 1 | `/health` identifica 3.15.4 | ✔ |
| 2 | Portada con 13 referencias `?v=3.15.4` (≥13) | ✔ |
| 3 | Portada sin marcadores `{{LDS_VERSION}}` visibles | ✔ |
| 4 | Portada sin caché (`Cache-Control: no-cache`) | ✔ |
| 5 | `/auth.js` contiene la lógica nueva de credenciales | ✔ |
| 6 | `/auth.js` distingue «ausente» de «el servidor no informa» | ✔ |
| 7 | `/idiomas/es.json` con las claves nuevas | ✔ |
| 8 | `/idiomas/ca.json` con las claves nuevas | ✔ |
| 9 | `/idiomas/en.json` con las claves nuevas | ✔ |
| 10 | `/api/admin/oauth` sin sesión → 401 | ✔ |
| 11 | `/api/auth/login` sin datos → 401 | ✔ |
| 12 | Login fallido genérico (sin enumerar cuentas) | ✔ |
| 13 | Google sigue declarado operativo | ✔ |
| 14 | El estado público no lleva credenciales | ✔ |
| 15 | Google: inicio redirige a `accounts.google.com` | ✔ |
| 16 | Google: callback HTTPS correcto en la URL | ✔ |
| 17 | Microsoft CONFIGURADO: redirige a `login.microsoftonline.com` | ✔ |
| 17b | Microsoft: callback HTTPS correcto en la URL | ✔ |
| 17c | Microsoft: PKCE S256, state y nonce en la URL | ✔ |
| 17d | Microsoft callback sin código avisa del error (no sesión falsa) | ✔ |
| 18 | `/traducir` sin sesión → 401 (ruta protegida viva) | ✔ |
| 19 | `/manifest.webmanifest` → 200 | ✔ |
| 20 | Portada sin la versión fija antigua `?v=3.14.0` | ✔ |

### **Resultado: 23/23 correctas, 0 fallidas.**

*(La verificación original, antes de que se guardaran las credenciales de
Microsoft, dio 20/20. Al ampliar el script para reconocer el estado de Microsoft
pasó a 23 comprobaciones, todas en verde.)*

---

## 3. Comprobaciones adicionales realizadas

| Comprobación | Resultado |
|---|---|
| SHA-256 de los 9 ficheros desplegados vs locales | **9/9 idénticos** |
| Barrido de 16 rutas y métodos (GET/POST) buscando 5xx | **0 respuestas 5xx** |
| Barrido en navegador real de los 16 recursos de la portada | 15 ✔ · **1 fallo** (ver §4) |
| Errores de JavaScript en la portada | **0** (`pageerror: 0`) |
| `/datos/usuarios.json` | ✔ 690 B del 8 nov (intacto) |
| `/datos/config_ia.json` (credenciales OAuth) | ✔ 190 B del 12 nov 11:39, **anterior al despliegue**: no modificado |
| `/datos/secrets/lds_nvidia_key` | ✔ 70 B del 11 nov (intacto) |
| `/datos/eventos_seguridad.json` | ✔ 594 B del 8 nov; 6 eventos; **ninguno contiene secretos** |
| `/datos/cache_ia.json` (buzón local) | ✔ 0 correos pendientes; **el correo de prueba no creó entrada** (sin enumeración de cuentas) |
| `wsgi.py` | ✔ 1463 B del 7 nov (no tocado) |
| `backend/auth.py`, `traductor.py`, `motor_*.py`, `i18n.js`, `script.js`, `style.css` | ✔ idénticos a los desplegados (no se han tocado) |
| `/manual/index.html` | ✔ 200 |
| Rutas de administración sin sesión (`usuarios`, `oauth`, `eventos`, `correo`, `stirling`) | ✔ 401 (protegidas) |
| Recuperación de contraseña con correo inexistente | ✔ 200 genérico + `pendiente_correo` |
| `/api/auth/recuperar/confirmar` con token falso | ✔ 400 |
| `/api/auth/invitado` + `/analyze` + `/traducir` con sesión de invitado | ✔ 200 con datos reales |

---

### Pantalla de acceso con el estado REAL de producción

El navegador del propietario tiene sesión abierta (por eso la portada no muestra la
pantalla de acceso), así que se comprobó con jsdom cargando el `auth.js` **real** y
el estado **real** de producción (`/api/auth/oauth/estado` en vivo:

`{"apple":false,"google":true,"microsoft":true}`):

| Elemento | Resultado |
|---|---|
| Zona de acceso | ✔ visible |
| Botón «Continuar con Google» | ✔ **visible** |
| Botón «Continuar con Microsoft» | ✔ **visible** |
| Textos «pendiente» / «construcción» | ✔ **0** |

## 3b. Reejecución tras guardar las credenciales de Microsoft

| Momento | Resultado |
|---|---|
| 16:28 (antes de guardar Microsoft) | 20/20 |
| 16:45 (después de guardar Microsoft, script ampliado) | **23/23** |

## 4. Incidencia encontrada (NO corregida: requiere autorización)

### `frontend/ocr-profundo.js` no existe en producción

| | |
|---|---|
| Síntoma | La portada pide `ocr-profundo.js?v=3.15.4` y el servidor responde **401/404** (no está el fichero) |
| **Causa raíz** | El fichero se añadió al árbol **local** el 10/11/2026 (v3.9.0, OCR profundo con IA multimodal) y **nunca se transfirió al servidor**. No es un fallo de v3.15.4: el `index.html` desplegado en v3.15.3 ya lo referenciaba (`ocr-profundo.js?v=3.9.0`) y el fichero tampoco estaba |
| Alcance | Solo el frontal de la función. El **backend sí está desplegado** (`/api/documents/<id>/ocr/profundo`, POST y GET, en `app.py`) |
| Impacto real | La función «OCR profundo» queda **silenciosamente inhabilitable** en producción. `script.js` la llama con guarda (`if (window.ldsProfundo && …)`), así que **no hay error de JavaScript**: la portada carga con 0 errores y el resto de la aplicación funciona |
| Evidencia | Inventario remoto de `/LibraryDS-OuiHeberg/frontend/`: no aparece `ocr-profundo.js`. Local: 9324 B, SHA-256 `ee515561ecc7ffaff13dc71cff292898879e2f03526fb4f0a1a99301619daccc` |

**No se ha modificado nada en producción.** Corrección preparada en local, pendiente
de tu autorización:

1. `bash /tmp/lds_subir_abs.sh frontend/ocr-profundo.js /LibraryDS-OuiHeberg/frontend/ocr-profundo.js`
   (un solo fichero estático: **no requiere reinicio**, se sirve desde disco).
2. Verificar: `curl -s -o /dev/null -w '%{http_code}' https://libraryds.duckdns.org/ocr-profundo.js`
   → debe dar **200**.
3. Recargar la portada en el navegador y comprobar que desaparece el error de consola.

Riesgo de la corrección: nulo (fichero estático nuevo, no sustituye a nada, no toca
datos ni credenciales). Rollback: borrar el fichero remoto (vuelve al estado actual).

---

## 5. Estado de Google OAuth (credenciales conservadas tras el cambio)

Propietario guardó también Microsoft sin volver a escribir el secreto de Google:
`config_ia.json` conserva `google_client_id` y `google_client_secret` intactos
(verificado a las 16:33). **Es la prueba real de que la corrección de
conservación del secreto funciona en producción.**

| Aspecto | Estado |
|---|---|
| Credenciales en el servidor | ✔ intactas (`config_ia.json`, 190 B, mtime previo al despliegue) |
| Proveedor operativo | ✔ `/api/auth/oauth/estado` → `google: true` |
| URI de redirección | ✔ **HTTPS** correcto, medido en la URL real de autorización |
| state / nonce / PKCE | ✔ presentes en la URL real (`state`, `nonce`, `code_challenge_method=S256`) |
| **Inicio de sesión real** | ⚠ **PENDIENTE**: requiere que pulses «Continuar con Google» con tu cuenta |

**Google NO se declara verificado** hasta completar un inicio de sesión real.

## 6. Estado de Microsoft OAuth

| Aspecto | Estado |
|---|---|
| Código del proveedor | ✔ desplegado y vivo |
| **Credenciales de Entra** | ✔ **guardadas el 12/11/2026 a las 16:33** ( Client ID y secreto, 0600) |
| Cliente ID / secreto guardados | ✔ ambos presentes; **el secreto no viaja al cliente** |
| Inicio del flujo | ✔ 302 a `login.microsoftonline.com/common/oauth2/v2.0/authorize` con callback HTTPS, `scope=openid email profile`, state, nonce y PKCE S256 |
| Botón público «Continuar con Microsoft» | ✔ visible (el proveedor está configurado) |
| Callback sin código | ✔ error honesto, sin sesión falsa |
| **Inicio de sesión real** | ⚠ **PENDIENTE**: falta completar un acceso con una cuenta Microsoft |

**Microsoft NO se declara verificado** hasta completar un inicio de sesión real.

## 7. Apple OAuth

Aplazado, sin cambios: «Aplazado» en administración, fuera de la pantalla de acceso.

---

## 8. Conclusión

- **El despliegue de v3.15.4 está activo y verificado**: 23/23 comprobaciones, 9/9
  ficheros idénticos por SHA-256, código nuevo demostrado en memoria, 0 errores 5xx,
  0 errores de JavaScript en la portada, datos y credenciales intactos.
- **Producción SÍ puede considerarse verificada a nivel técnico** (versión, recursos,
  rutas, integridad, aislamiento, ausencia de errores).
- **NO puede considerarse verificada a nivel funcional de OAuth**: faltan los inicios
  de sesión reales con Google y con Microsoft (las credenciales de Microsoft ya están
  guardadas, pero nadie ha completado todavía un acceso).
- **Una incidencia pendiente de autorización**: `ocr-profundo.js` sin desplegar
  (§4), anterior a esta versión.

---

## 9. Acciones pendientes del propietario

1. *(Opcional, recomendado)* Autorizar la subida de `frontend/ocr-profundo.js`
   (§4) para recuperar la función de OCR profundo.
2. **Inicio de sesión real con Google**: en `https://libraryds.duckdns.org`,
   «Continuar con Google» y completar el acceso.
3. **Inicio de sesión real con Microsoft**: «Continuar con Microsoft» (las
   credenciales ya están guardadas) y completar el acceso con una cuenta Microsoft.
4. *(Recomendado)* Comprobar con su sesión de administrador que Google y Microsoft
   muestran «Client ID: guardado · Secreto: guardado».
5. Verificar que las páginas y recursos cargan correctamente en su navegador
   (recarga forzada: Cmd+Opción+R, para vaciar la cachá de la versión anterior).
