# MEJORAS-v3.15.5.md — Cuentas, identidad, correo y Free/Pro

**Estado:** desarrollado y probado **en local**. **NO desplegado** (producción sigue
en v3.15.4). Versión anterior: 3.15.4.

**Origen:** encargo de revisión completa del sistema de cuentas, autenticación,
recuperación de contraseña, correo y gestión Free/Pro, con una corrección
explícita sobre la recuperación: el usuario pulsó «He olvidado la contraseña» y
**no recibió ningún correo** (el correo con un código de 6 cifras que se creía
recibido procedía de una prueba independiente de otro proyecto).

---

## 1. Recuperación de contraseña: ahora funciona de verdad

### 1.1 Lo que ocurría

- El backend generaba un **enlace** (`/?recuperar=<token>`) y lo guardaba solo
  como hash (correcto), pero el correo no salía porque **el envío SMTP exigía
  AUTH siempre**: un servidor sin AUTH hacía fallar el envío completo
  (`SMTP AUTH extension not supported`).
- Si el correo fallaba, la respuesta al usuario cambiaba de texto («No se ha
  podido enviar…» frente al genérico): **esa diferencia revelaba si la dirección
  tenía cuenta** (enumeración de cuentas).
- Las cuentas creadas por Google/Microsoft **no tienen contraseña**, así que la
  recuperación se rechazaba en silencio: el usuario recibía el mensaje genérico y
  ninguna explicación.

### 1.2 Lo que se ha hecho

- **Código de 6 cifras + enlace**, equivalentes para el servidor:
  - el correo trae el código **y** el enlace (por si un cliente rompe el enlace);
  - en disco se guarda **solo el hash** de los dos;
  - 15 minutos de validez, **un solo uso**, y un código nuevo **invalida el
    anterior**;
  - **5 intentos** por código: superados, el código se invalida (fuerza bruta);
  - 3 peticiones por correo y ventana de 15 minutos.
- **Pantalla 2** (antes inexistente): campo para las 6 cifras, botón «Verificar
  código» y «Enviar otro código», con la caducidad a la vista. Solo con el código
  correcto aparece el formulario de la contraseña nueva.
- **Pantalla 3**: contraseña nueva + repetir, con validación de coincidencia en
  el servidor (no solo en el navegador).
- **Pantalla 4**: confirmación y vuelta al acceso.
- **Respuesta sin enumeración**: el mensaje es siempre el mismo, exista o no la
  cuenta. Si el envío falla, **se registra** (`correo_fallido`) y se guarda en el
  buzón local para el administrador: la respuesta al usuario no cambia.
- **Cuentas de proveedor**: no se fija contraseña por recuperación (sería
  secuestrar la cuenta con saber el correo). Se avisa **por correo** de que el
  acceso es el proveedor, y la interfaz lo explica.
- **Textos corregidos**: ya no se habla de enlaces; dicen «código de 6 cifras» y
  «15 minutos» en es/ca/en. Textos de reserva completos en el HTML (si i18n no
  carga, la pantalla no queda a medias).

### 1.3 Defectos reales encontrados y corregidos

| Defecto | Corrección |
|---|---|
| El envío SMTP exigía AUTH siempre → ningún envío sin AUTH | `SMTPNotSupportedError` se tolera; si las credenciales son incorrectas el error **sí** se propaga (nunca se da por enviado lo que no salió) |
| La respuesta distinguía «no existe» de «existe pero no se pudo enviar» | respuesta constante + registro para el administrador |
| `consumir_recuperacion` trataba el token en claro como si fuera su hash → el enlace del correo no servía | distingue código de 6 cifras (con correo) de token real |
| `_evento` dentro de un bloque `with _lock` → **cuelgue de la petición** al aprobar una solicitud | los eventos se registran fuera del candado |
| `desvincular_externo` comprobaba la contraseña en una copia vieja del registro → bloqueaba el desvínculo aunque ya hubiera contraseña | lee el estado real de disco dentro del candado |

## 2. Identidad y nombre de usuario

- **El nombre sale del perfil** del proveedor (`name` de Google/Microsoft); si no
  es utilizable, se deriva del correo; como último recurso, el `persona_…` de
  siempre. Al crear la cuenta, si el nombre está ocupado se añade un sufijo
  numérico (nunca se rechaza la entrada por ello).
- **Cambio de nombre** desde «Mi cuenta»:
  - validación (3-40 caracteres, sin reservar «Invitado», caracteres permitidos);
  - **unicidad comprobada en el servidor dentro del candado**: tres peticiones
    simultáneas con el mismo nombre → solo una tiene éxito (probado con hilos);
  - mensaje exacto pideido: **«Nombre de usuario ya en uso, prueba otro»**;
  - consulta de disponibilidad mientras se escribe (mismo mensaje que al guardar);
  - las sesiones y las vinculaciones OAuth se apuntan al nombre nuevo: **no se
    expulsa** y el identificador interno no cambia (documentos intactos).
- **Sin cuentas duplicadas**: cuando el proveedor **verificó** el correo y ya
  existe una cuenta con ese correo, la identidad se **vincula** a esa cuenta (no
  se crea otra). Sin verificación (Microsoft no siempre la envía) **no** se
  vincula: se pide entrar con contraseña y vincular desde «Mi cuenta».

## 3. «Mi cuenta»: métodos de acceso

- **Microsoft aparece** junto a Google y Apple, con su estado real de vínculo
  («vinculada» / «sin vincular») y botón «Vincular» solo si el servidor lo tiene
  configurado.
- Los botones **actúan de verdad** en el servidor (probado en jsdom: vinculan y
  desvinculan por HTTP).
- **Protección del último método**: no se puede desvincular el proveedor que deja
  la cuenta sin ningún acceso (antes hay que definir una contraseña).
- El campo del nombre arranca con el nombre real de la cuenta.

## 4. Correo (SMTP) y administración

- **Botón «Enviar correo de prueba»** en Administración → Correo: envía un correo
  **real** y muestra el resultado verdadero (éxito o motivo del fallo). Nunca
  afirma un envío que no ha ocurrido.
- Configuración existente (Gmail) **conservada**: no se tocan credenciales.

## 5. Usuarios Free

- **Banda superior discreta**: mismo tamaño, estilo y comportamiento; el texto
  sale de los diccionarios (antes estaba fijo en español).
- **Aviso al iniciar sesión** (una vez, no durante la navegación): recuerda que
  está en la versión Free y anima a pedir la Pro, con lenguaje profesional y sin
  presión. Botón **«Solicitar cuenta Pro»** que abre el formulario.
- **Formulario de solicitud**: envía la petición al servidor, confirma la
  recepción y evita el doble envío.

## 6. Usuarios Pro

- **Vigencia de 365 días** con fechas reales (`pro_desde`, `pro_hasta`); los días
  restantes se calculan de las fechas, no de contadores. Pro caducado se ve como
  Free sin tocar los datos.
- **Banda Pro** del mismo estilo discreto: «Eres Pro · Te quedan X días de uso».
- **Aviso a los 7 días** al iniciar sesión + **correo** de aviso, **una sola vez
  por ciclo de vigencia** (el registro queda en disco: un reinicio del servidor
  no lo repite; si el envío falla, se reintenta).
- **Renovación** por el mismo mecanismo administrativo; al aprobar, la vigencia
  se suma a la que quedara (no se pierden días ni se alarga sin aprobación).

## 7. Administración: solicitudes Pro

- Sección nueva en el panel: lista de solicitudes con usuario, correo, fecha y
  estado; **Aprobar** / **Rechazar**.
- Aprobar convierte la cuenta en Pro (365 días) y **avisa al usuario por correo**.
- Solo el administrador puede aprobar o rechazar (un usuario no puede concederse
  Pro a sí mismo: 403).
- Sin duplicados: una sola solicitud pendiente por cuenta.

## 8. Contraste de la pantalla de recuperación

- Los textos «Recuperar contraseña», el explicativo, el mensaje de envío y «o
  entra con» usaban gris `#475569` y marrón `#6d4c41` sobre el fondo marrón de la
  columna izquierda: **contraste medido de 1,8:1 (ilegible)**.
- Ahora usan el **mismo crema** que el resto de la pantalla (contraste > 11:1) y
  el aviso de error usa un rojo claro legible. No se ha rediseñado nada más.

## 9. Archivos modificados

| Fichero | Cambio |
|---|---|
| `backend/auth.py` | recuperación con código + enlace; nombre desde perfil; `renombrar_usuario` con unicidad real; `vincular_por_email_verificado`; solicitudes Pro; vigencia y avisos; corrección del deadlock y del desvínculo |
| `backend/app.py` | rutas `/recuperar/verificar`, `/auth/nombre`, `/auth/nombre/disponible`, `/auth/pro`, `/auth/pro/solicitar`, `/admin/pro/solicitudes`, `/admin/pro/resolver`, `/admin/correo/prueba`; callback con perfil y autoenlace verificado; sesión con estado Pro; respuesta sin enumeración; tolerancia a SMTP sin AUTH |
| `frontend/auth.js` | 3 pantallas de recuperación; «Mi cuenta» con Microsoft y nombre; avisos Free y Pro; banda Pro; solicitud Pro; botón de correo de prueba; sección de solicitudes en administración |
| `frontend/style.css` | contraste de la columna izquierda de la pantalla de acceso |
| `frontend/idiomas/{es,ca,en}.json` | ~60 claves nuevas/actualizadas (936 por idioma) |
| `backend/pruebas_auth_oauth.py` | sección 1 reescrita (24 comprobaciones) + secciones 7 y 8 nuevas |
| `pruebas_frontend/recuperacion.js` | **nuevo**: 57 comprobaciones |
| `pruebas_frontend/oauth_admin.js` | +18 comprobaciones (Mi cuenta, avisos, solicitud) |
| `version.txt`, `backend/version.txt`, `despliegue/addon/config.yaml` | 3.15.4 → 3.15.5 |

## 10. Pruebas ejecutadas

| Batería | Resultado |
|---|---|
| `pruebas_auth_oauth.py` | **196 / 196** |
| `pruebas_regresion.py` | **90 / 90** |
| `pruebas_aislamiento.py` | **50 / 50** |
| `pruebas_i18n.py` | **70 / 70** |
| `pruebas_idiomas.py` | **34 / 34** |
| `pruebas_traduccion.py` | **131 / 131** |
| `pruebas_i18n_backend.py` | **6 / 6** |
| `pruebas_frontend/zona_acceso.js` | **9 / 9** |
| `pruebas_frontend/oauth_admin.js` | **45 / 45** |
| `pruebas_frontend/recuperacion.js` | **57 / 57** |

Además, verificado con **servidor SMTP real local** (aiosmtpd): el correo de
recuperación sale con el código de 6 cifras y el enlace; el código incorrecto se
rechaza; el correcto abre el formulario; la contraseña nueva funciona y la
anterior deja de servir; el código no se puede reutilizar; 5 fallos lo invalidan.

## 11. Lo que NO se ha podido probar (y por qué)

1. **Envío real por Gmail**: no se dispone de la contraseña de aplicación del
   usuario. Está probado el camino completo contra un servidor SMTP real local
   (mismo protocolo, misma validación de AUTH/STARTTLS). **Falta**: pulsar
   «Enviar correo de prueba» en Administración → Correo en producción y confirmar
   la recepción.
2. **Recepción real del código de recuperación**: depende de lo anterior.
3. **Microsoft de extremo a extremo**: el usuario completó la verificación de
   Microsoft (Authenticator) pero **denegó la autorización**, así que el callback
   no se probó con una cuenta real. Está probado el flujo completo con id_token
   firmados de verdad (state, nonce, PKCE, emisor, audiencia) y la persistencia de
   la sesión tras el callback.
4. **Google de extremo a extremo**: funcionaba en v3.15.4 y se ha conservado
   (pruebas de regresión + vínculo y desvínculo).

## 12. Rollback

- Copia previa de los ficheros modificados:
  `versiones/copia_pre_v3155_20261112_173040/`.
- Restaurar esos ficheros y devolver `version.txt` a `3.15.4`. Producción no se ha
  tocado: el rollback en producción es **no desplegar**.
