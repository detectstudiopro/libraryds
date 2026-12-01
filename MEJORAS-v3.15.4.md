# MEJORAS-v3.15.4.md — Administración OAuth: credenciales fiables y sin sorpresas

**Estado:** probado en local y **transferido a producción** el 12/11/2026
(9 ficheros, verificados por SHA-256). **Falta el reinicio en OuiPanel**
para activarla: hasta entonces el proceso sigue ejecutando el código de la
v3.15.3 en memoria. Registro completo: `DESPLIEGUE-v3.15.4.md`.

**Origen:** incidencia real reportada sobre producción v3.15.3 — en
Administración → *Acceso con Google/Microsoft*, el bloque de Microsoft no
mostraba los campos de Client ID y Client Secret, y en Google no había ninguna
indicación fiable de si el Client ID y el secreto estaban guardados.

---

## 1. Causa raíz (verificada, no supuesta)

El código desplegado **sí contenía** los campos: el `auth.js` de producción es
byte a byte idéntico al local (SHA-256 `4a5f8cddaed8b885…` en ambos), y al
renderizar la sección real con jsdom los campos `lds-oa-mid` y `lds-oa-msecret`
aparecen en el DOM.

La causa era la **caché del navegador**: `frontend/index.html` cargaba los
recursos con la versión **fija en el fichero**:

```html
<script src="auth.js?v=3.14.0"></script>
<script src="script.js?v=3.14.0"></script>
```

La versión real del producto era 3.15.3, pero el HTML seguía apuntando a
`?v=3.14.0`. El navegador tenía esa URL en cachá desde hacía varias versiones y
**seguía sirviendo su copia antigua** de `auth.js`, la que no tenía el bloque de
Microsoft. Es decir: no faltaba código, faltaba que el navegador se enterase de
que el código había cambiado.

Por eso el defecto se veía en producción y no en local (donde la cachá se había
limpiado al probar) y por eso el usuario veía el título, los botones y las
instrucciones —todo lo que ya existía en versiones antiguas— pero no los campos.

### Corrección de raíz

La versión ya **no se escribe en el HTML**: el backend la inyecta en cada
respuesta.

- `frontend/index.html`: las 13 referencias `?v=…` pasan a ser `?v={{LDS_VERSION}}`.
- `backend/app.py` → `index()` lee la portada del disco, sustituye
  `{{LDS_VERSION}}` por la versión real (la de `version.txt`, la misma que
  publica `/health`) y añade `Cache-Control: no-cache, must-revalidate`.

Consecuencia: cada versión sirve URLs distintas (`auth.js?v=3.15.4`), así que
**ningún navegador puede seguir usando una copia anterior**, y la portada misma
no se queda en cachá. Esto arregla el incidente y evita que vuelva a pasar con
cualquier recurso del frontal, no solo con `auth.js`.

---

## 2. Segundo defecto encontrado al investigar: el secreto se borraba al guardar

`fijar_config()` trataba **todos** los campos igual: si el valor llegaba vacío,
lo borraba de `config_ia.json`. Como el formulario nunca muestra el secreto
guardado (por seguridad), el campo llega **siempre vacío** al pulsar
«Guardar» salvo que el administrador escriba uno nuevo. Resultado: **cada guardar
normal destruía el Client Secret existente**.

```
antes:  guardar {google_client_id: "X", google_client_secret: ""}
        → borra google_client_secret   → el proveedor queda inutilizable
ahora:  → "" en un campo de secreto significa «no lo toques»
        → «Quitar» (valores {}) es la única acción que borra
```

Regla documentada en el código: `valor` vacío en `*_secret` o `apple_clave_pem`
se conserva; el resto de campos (Client ID, URLs) sí se pueden vaciar.

---

## 3. Estado de credenciales visible y honesto

Antes el panel solo distinguía «activo» / «sin credenciales», y «activo» se
calculaba con Client ID **y** secreto, pero la interfaz no dejaba ver *cuál* de
los dos faltaba. Ahora se diferencian, para Google y Microsoft:

| Situación | Texto que ve el administrador |
|---|---|
| Client ID y secreto guardados | «Credenciales completas (Client ID y secreto guardados)» |
| Solo uno de los dos | «Credenciales incompletas» + «Client ID: guardado · Secreto: ausente» |
| Ninguno | «sin credenciales» + «Client ID: ausente · Secreto: ausente» |

- `oauth_externo.resumen_config()` añade `google_secreto`, `microsoft_secreto` y
  `apple_secreto` como **booleanos**. El valor del secreto **nunca** viaja al
  cliente.
- `auth.js` pinta, bajo los botones de cada proveedor, la línea
  «Client ID: guardado/ausente · Secreto: guardado/ausente».
- El campo de secreto se muestra **vacío** siempre (`type="password"`,
  `autocomplete="off"`): no se rellena nunca con el valor guardado.

### Estado de credenciales ≠ estado de funcionamiento

Se mantienen separados a propósito:

- **Credenciales**: lo que hay guardado en el servidor (arriba).
- **Funcionamiento**: `/api/auth/oauth/estado` dice si el proveedor *puede
  iniciar* el acceso. Ninguna prueba automática puede demostrar que el acceso
  real funciona: eso requiere una cuenta de Google/Microsoft. **Ningún proveedor
  se marca «Autenticación verificada»**.
- **Apple** continúa «Aplazado»: solo texto, sin campos ni botones.

### Limpieza: claves muertes que podían mentir

`resumen_config()` publicaba además `google_configurado` y
`apple_configurado`, que **solo miraban el secreto** (podían decir «configurado»
incluso con el Client ID vacío) y **no las usaba nadie**. Se han eliminado, y una
prueba fija ahora el conjunto exacto de claves del resumen para que no vuelvan a
colarse estados ficticios.

---

## 4. «Quitar» pide confirmación y refresca el acceso público

- Los botones «Quitar» (Google y Microsoft) muestran
  `confirm(...)` antes de enviar; si se cancela, **no se llama al servidor**.
- Tras quitar o guardar, se vuelve a pintar la zona de acceso público
  (`pintarOAuthLogin()`), extraída a función reutilizable: el botón
  «Continuar con Google/Microsoft» aparece o desaparece **según el estado real**,
  sin recargar la página.

---

## 5. Archivos modificados

| Fichero | Cambio |
|---|---|
| `frontend/index.html` | 13 referencias `?v=` → `?v={{LDS_VERSION}}` |
| `backend/app.py` | `index()` inyecta la versión real + `Cache-Control`; helper `_leer_portada()` |
| `backend/oauth_externo.py` | `resumen_config()` con booleanos de secreto (y sin las claves muertas `*_configurado`); `fijar_config()` conserva el secreto si el campo llega vacío |
| `frontend/auth.js` | estado de credenciales por proveedor, `pintarCredenciales()`, `pintarOAuthLogin()` reutilizable, `quitarProveedor()` con confirmación |
| `frontend/idiomas/{es,ca,en}.json` | 7 claves nuevas cada uno (`srv_cred_*`, `srv_quitar_confirmar`) + título de la sección OAuth corregido (decía «Google/Apple», omitía Microsoft) |
| `backend/pruebas_auth_oauth.py` | sección 5b nueva: 23 comprobaciones de guardar/conservar/sustituir/quitar/aislar |
| `pruebas_frontend/oauth_admin.js` | **nuevo**: 26 comprobaciones del DOM real de administración |
| `version.txt`, `backend/version.txt`, `despliegue/addon/config.yaml` | 3.15.3 → 3.15.4 |

Sin cambios en: usuarios, sesiones, documentos, `MYMEMORY_CONTACT_EMAIL`,
SkateDS ni NucleoIA.

---

## 6. Pruebas ejecutadas (todas en local, datos aislados)

| Batería | Resultado |
|---|---|
| `backend/pruebas_auth_oauth.py` | **141 pasadas, 0 fallidas** (118 de antes + 23 nuevas) |
| `backend/pruebas_regresion.py` | **90 pasadas, 0 fallidas** |
| `backend/pruebas_aislamiento.py` | **50 pasadas, 0 fallidas** |
| `backend/pruebas_i18n.py` | **70 pasadas, 0 fallidas** |
| `backend/pruebas_idiomas.py` | **34 pasadas, 0 fallidas** |
| `backend/pruebas_traduccion.py` | **131 comprobaciones, 0 fallos** |
| `backend/pruebas_i18n_backend.py` | **6 comprobaciones, 0 fallos** |
| `pruebas_frontend/zona_acceso.js` (jsdom) | **9/9** |
| `pruebas_frontend/oauth_admin.js` (jsdom) | **26/26** |

Comprobaciones nuevas destacadas:

- guardar con el campo de secreto vacío **conserva** el secreto guardado, y tras
  ello el proveedor sigue activo;
- un secreto nuevo **sustituye** al anterior;
- «Quitar» deja Client ID y secreto vacíos y el proveedor inactivo;
- «Quitar» de Microsoft **no afecta** a las credenciales de Google;
- el resumen JSON y las respuestas HTTP (`GET`/`POST /api/admin/oauth`) **no
  contienen ningún valor de secreto**;
- proveedor no válido → 400; usuario no administrador → 403;
- el HTML del panel de administración no contiene valores de secreto;
- el URI de redirección de Google y de Microsoft es exactamente
  `https://libraryds.duckdns.org/api/auth/oauth/{google,microsoft}/callback`;
- inyección de versión: portada con 13 referencias `?v=3.15.4`, 0 marcadores
  sin sustituir, 0 versiones fijas antiguas, `/health` → `3.15.4`.

### Verificación del incidente original

Renderizando la sección real con jsdom (idiomas reales en español):

```
Google   : Client ID: guardado · Secreto: guardado
Microsoft: Client ID: ausente · Secreto: ausente
campos: lds-oa-gid (text) · lds-oa-gsecret (password)
        lds-oa-mid  (text) · lds-oa-msecret (password)
```

---

## 7. Lo que NO se ha podido probar (y por qué)

- **Acceso real con Google**: requiere cuenta de Google del propietario. El
  proveedor simulado local firma id_token RS256 de verdad y valida state, nonce,
  PKCE, firma, emisor, audiencia y caducidad; la credential real contra
  `accounts.google.com` queda pendiente.
- **Acceso real con Microsoft**: además requiere que el propietario introduzca
  en administración el Client ID y el Client Secret de la aplicación registrada
  en Microsoft Entra, y complete un inicio de sesión con una cuenta Microsoft.
- **Persistencia en producción**: `/datos/config_ia.json` del servidor no se ha
  tocado (las pruebas usan `LDS_DATOS` aislado). La conservación del secreto de
  Google en producción queda confirmada por el hecho de que **no se ha ejecutado
  ninguna escritura contra producción**.

Procedimiento listo para la prueba real (pasos del propietario): entrar en
Administración → *Acceso con Google/Microsoft*, comprobar que Google muestra
«Client ID: guardado · Secreto: guardado», escribir las credenciales de Entra en
Microsoft, pulsar «Guardar Microsoft» y, con el navegador en
`https://libraryds.duckdns.org`, usar «Continuar con Microsoft».

---

## 8. Backup y procedimiento de reversión

- Copias previas de los ficheros modificados: `/tmp/auth_pre_fix.py.bak`,
  `/tmp/index_pre_fix.bak`, `/tmp/app_pre_fix2.bak`,
  `/tmp/oauth_pre_fix2.bak`, `/tmp/{es,ca,en}_pre_cred.json.bak`,
  `/tmp/oauth_tests_pre.bak`, `/tmp/version_pre_3154.bak`,
  `/tmp/version_backend_pre.bak`, `/tmp/configyaml_pre.bak`.
- Instantánea local completa con manifiesto SHA-256:
  `versiones/paquete_v3.15.4_local_20261112_*/`
- Rollback: restaurar esos ficheros (o el paquete) y volver a `version.txt` a
  `3.15.3`. Producción no se ha tocado, así que el rollback de producción es
  simplemente **no desplegar**.

---

## 9. Documentación relacionada

- `DESPLIEGUE-v3.15.3.md` — estado de producción (v3.15.3 desplegada).
- `DOCUMENTACION-TECNICA.md` § Autenticación — actualizado con las reglas de
  guardado de credenciales y el esquema de inyección de versión.


---

## 10. Endurecimiento descubierto al desplegar

### 10.1 La ventana sin reinicio

Los ficheros estáticos se sirven **desde disco en cada petición**, pero el código
Python sigue en memoria hasta que se reinicia el servicio. Al transferir la
v3.15.4, el frontal nuevo (que lee `*_secreto`) convivió unos minutos con el
backend antiguo (que no lo envía) y habría mostrado **«Secreto: ausente»** para
Google: un estado ficticio.

`credencialesTexto()` y `pintarCredenciales()` distinguen ahora:

| Lo que dice el servidor | Lo que muestra el panel |
|---|---|
| `true` | «guardado» |
| `false` | «ausente» |
| clave ausente (respuesta antigua) | **«el servidor no informa de este dato»** |

Con Google operativo se sigue afirmando «Credenciales completas», porque el
estado público ya exige Client ID **y** secreto. Clave i18n nueva:
`srv_cred_sindato`. Tres comprobaciones nuevas en
`pruebas_frontend/oauth_admin.js` (29/29).

### 10.2 `_leer_portada()` y `FRONTEND_DIR`

La ruta de `frontend/index.html` se calcula ahora con `FRONTEND_DIR`, la misma
que usa Flask para los estáticos: con `LDS_FRONTEND` definido, portada y recursos
no pueden salir de sitios distintos.

## 11. Despliegue en producción (12/11/2026)

- **Autorizado por el propietario** (código + reinicio).
- **Transferidos 9 ficheros** por SFTP con verificación de tamaño en sesión y
  **verificación posterior por descarga + SHA-256: 9/9 idénticos**.
- **Respaldo previo**: `versiones/copia_produccion_v3.15.3_antes_v3.15.4_20261112_134509/`
  (17 ficheros). Rollback: subir el respaldo y reiniciar → `3.15.3`.
- **`/datos/`, credenciales, `MYMEMORY_CONTACT_EMAIL`, usuarios y sesiones**: sin
  cambios. SkateDS y NucleoIA: sin tocar.
- **Procedimiento de despliegue corregido**: `despliegue/version.py --subir` ya
  no destruye los marcadores `{{LDS_VERSION}}` (verificado con prueba real).
- **Herramienta de verificación**: `despliegue/verificar_produccion.sh`
  (20 comprobaciones reales; ejecutada antes del reinicio: 18/20, las 2
  pendientes son la inyección de versión en la portada).
- **Pendiente**: reinicio en OuiPanel (propietario) y, con él, las verificaciones
  con sesión de administrador y los accesos reales con Google y Microsoft.
