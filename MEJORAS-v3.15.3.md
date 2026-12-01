# MEJORAS-v3.15.3.md — Acceso con Microsoft y correcciones OAuth

**Estado:** desarrollado y probado **en local**. NO desplegado (producción en
v3.15.1). Incrementa la versión de parche sobre v3.15.2 pendiente de despliegue.

---

## 1. Microsoft como proveedor de acceso (nuevo)

### 1.1 Implementado
- **`backend/oauth_externo.py`**: proveedor `microsoft` con los endpoints
  OFICIALES de Microsoft Identity Platform (`login.microsoftonline.com/common`,
  OAuth 2.0 v2.0), alcance `openid email profile`.
- **Emisor variable**: los id_token de Microsoft llevan el GUID del inquilino,
  así que la validación acepta `https://login.microsoftonline.com/<guid>/v2.0`
  por **prefijo + sufijo** (no por comparación exacta, que fallaría siempre).
- **Correo**: `email` o, si falta, `preferred_username` (Microsoft no siempre
  rellena `email` en cuentas personales); se descarta si no tiene `@`.
- **Canje**: se envía también el `scope` pedido, que Microsoft valida estricto.
- **`backend/auth.py`**: `microsoft` admitido en vinculaciones, métodos de
  acceso y validaciones de proveedor (5 sitios).
- **`backend/app.py`**: el administrador puede guardar y quitar credenciales de
  Microsoft (`/api/admin/oauth`).
- **Callback acordado**:
  `https://libraryds.duckdns.org/api/auth/oauth/microsoft/callback`

### 1.2 Frontal (`frontend/auth.js`)
- La zona de acceso público muestra **Google** y **Microsoft**, cada uno **solo
  si el servidor lo tiene configurado**. Microsoft no operativo → su botón está
  oculto: **ningún texto de «Pendiente de configurar», «En construcción» ni
  similar llega al usuario**, y Apple desaparece de la zona pública.
- El botón de Microsoft dice «Continuar con Microsoft».
- **Administración**: bloque de Google (como estaba), bloque de Microsoft con
  Client ID + secreto, guardar/quitar y el URI de redirección con las
  instrucciones de registro en Microsoft Entra; y **Apple marcado «Aplazado»**
  (solo texto: sin campos ni acciones).

### 1.3 Pruebas (118 en `pruebas_auth_oauth.py`, 0 fallos)
Flujo completo con id_token REALES firmados aquí (RS256) contra un proveedor
simulado local: estado, nonce, PKCE, firma, emisor por GUID de inquilino,
audiencia, caducidad, rechazo de firma alterada, rechazo de emisor y audiencia
ajenos, CSRF por state inválido, cancelación del usuario, **correo ya usado por
otra cuenta → aviso y sin fusión automática**, segundo acceso sin duplicar,
cuenta sin contraseña que no se toma por contraseña, y administración
(guardar/quitar/**el secreto nunca viaja al cliente**).

La zona de acceso se verifica además con el `auth.js` real en jsdom
(`pruebas_frontend/zona_acceso.js`, 9 comprobaciones): botones visibles solo
cuando el proveedor está activo y ausencia total de textos de «pendiente».

## 2. Corrección de raíz: URL pública tras el proxy (crítico)

**Medido en producción:** `/api/auth/oauth/google/inicio` enviaba a Google
`redirect_uri=http://…` en lugar de `https://…`, lo que Google rechaza por
`redirect_uri_mismatch`. Es la causa de que el botón de Google no completa el
acceso aunque figure como activo.

- **Causa**: OuiHeberg termina TLS y reenvía en HTTP; sin `ProxyFix`, Flask ve
  `http://` y construía la URL pública equivocada.
- **Corregido** con `ProxyFix` (`x_proto`/`x_host`) y un helper `_base_publica()`
  que, por orden de autoridad, usa `LDS_URL_PUBLICA` si está definida, las
  cabeceras del proxy y, en su defecto, el host de la petición forzando https
  salvo que sea local. Se usa en el callback OAuth, en el inicio OAuth y en los
  enlaces de recuperación de contraseña.
- **Comprobado en la batería**: el callback viaja con `https://` y es el
  acordado.

## 3. Corrección de raíz: el botón «Quitar» no borraba

`fijar_config(proveedor, {})` (valores vacíos = «quitar») no hacía nada: el
bucle recorría un diccionario vacío. **Nunca** se pudo quitar una credencial
desde la administración. Corregido: sin valores se borran todos los campos del
proveedor. Con prueba de regresión para Google, Microsoft y Apple.

## 4. Estado de los proveedores

| Proveedor | Estado en local | Producción |
|---|---|---|
| Google | Implementado y probado (flujo completo simulado) | Activo (credenciales ya configuradas); **con la corrección del callback https** podrá completar el acceso |
| Microsoft | Implementado y probado (flujo completo simulado) | No configurado (a la espera de credenciales de Entra) |
| Apple | No implementado: marcado «Aplazado» en administración | Aplazado |

## 5. Requisitos para Microsoft en producción (documentados)

1. Microsoft Entra (portal de Azure) → **Registros de aplicaciones** → nuevo
   registro con el proyecto de **LibraryDS**.
2. Tipo de cuenta admitido: «Cuentas de Microsoft e inquilinos concretos» o
   «Multiorganización + personal».
3. **URI de redirección** (plataforma: Web) exactamente:
   `https://libraryds.duckdns.org/api/auth/oauth/microsoft/callback`
4. Certificados y secretos → **nuevo secreto de cliente** (copiar el VALOR, no
   el ID).
5. En LibraryDS → Administración → «Acceso con Google/Apple» → bloque
   **Microsoft**: pegar el **Id. de aplicación (cliente)** y el **secreto**, y
   Guardar. El botón aparecerá en el acceso y dirá «Continuar con Microsoft».
6. Permisos delegados: `openid`, `email`, `profile` (los añade la plataforma;
   no se requieren permisos de administración).

## 6. Rollback

- Copia previa de esta fase: `versiones/pre_v3153_20261112_*/` (código,
  frontal y diccionarios anteriores).
- Reversión: restaurar esos ficheros y `version.txt` → `3.15.1`/`3.15.2`.
- Producción **no tocada** en ningún paso.
