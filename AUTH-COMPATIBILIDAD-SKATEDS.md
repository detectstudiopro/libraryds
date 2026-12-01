# Autenticación y acceso Free — compatibilidad con SkateDS (v2.5.13–2.5.14)

## 1. Origen

SkateDS (hoy `MusicDetectStudio`) tiene el flujo de acceso Free probado y en
producción. Este documento registra **qué se ha reutilizado**, **qué se ha
adaptado** y **qué queda desactivado**, para que la comparación sea verificable
sin volver a leer los dos proyectos.

Se han inspeccionado en **solo lectura**: `servidor.py`, `js/motores/roles.js`,
`docs/AUTENTICACION.md`, `docs/FREE-7D-ARQUITECTURA.md`,
`docs/FREE-LIBRARYDS-COORDINACION.md` y las baterías de
`herramientas/`. **No se ha modificado ni copiado un solo byte de SkateDS.**

## 2. Reutilizado (arquitectura, no código)

| Mecanismo de SkateDS | Dónde vive ahora en LibraryDS |
|---|---|
| Registro propio de la prueba (`free_prueba.json`) | `backend/auth.py` (`_free_leer`, `_free_guardar`) |
| Código por correo **hasheado** (PBKDF2-SHA256, 120 000 vueltas) y de un solo uso | `_free_codigo_hash`, `free_solicitar`, `free_verificar` |
| Token de acceso de un solo uso que abre la sesión; el `usuario_id` nunca viaja desde el navegador | `free_consumir_acceso`, `/api/auth/free/entrar` |
| Fechas de inicio y caduca **en el servidor** (7 días) | `PRUEBA_DIAS`, `prueba_caduca` en la sesión |
| Prueba caducada: entran, consultan estado y activan clave Pro; el resto se cierra | `@app.before_request` + `LIBERADAS_SIN_PRO` |
| Aviso obligatorio al caducar, con los datos intactos | `avisarPruebaCaducada()` (frontend) |
| Límites antiabuso: reenvío, envíos/hora, intentos por código, una prueba por dispositivo, máximo por red resumida | `free_solicitar`, `_free_ip_resumida` |
| Dispositivo aleatorio persistente (sin datos personales) | `dispositivo()` (localStorage `lds.dispositivo`) |
| Rol declarado por el servidor, cliente arranca negado | `/api/auth/session`, `aplicarSesion()` |
| Revocación de sesiones al cambiar rol/estado/bloquear/borrar | `revocar_sesiones()` (ya existente, v2.5.2) |

## 3. Adaptado (diferencias necesarias entre los dos proyectos)

| SkateDS | LibraryDS | Motivo |
|---|---|---|
| Todo en un `servidor.py` de 9 426 líneas | `backend/auth.py` (645 líneas) + rutas en `app.py` | LibraryDS ya tenía auth separado: no se duplica |
| `free_prueba.json` con `email` obligatorio y verificado | `free_prueba.json` con **dos caminos**: correo verificado **o** dispositivo anónimo | LibraryDS ofrece acceso Free sin cuenta desde v1.9.0: se mantiene, pero con el mismo control de 7 días |
| HTTP **402** al caducar | HTTP **403** con `prueba_caducada: true` | LibraryDS ya usa 401/403; 402 no se usaba en ningún sitio |
| Aviso modal en cada acceso | Banner de días restantes + aviso al caducar | LibraryDS no tenía sistema de modales propio; se reutiliza el estilo del panel de administración |
| Cuentas Free creadas desde el registro central | Sesión «Free» sin cuenta (rol free) | LibraryDS no necesita cuentas Free con contraseña: el acceso es la prueba |

## 4. Política entre proyectos: SIN cambios

El documento `FREE-LIBRARYDS-COORDINACION.md` de SkateDS deja la decisión de
compartir identidad o periodo **pendiente de autorización**. Esta ronda
implementa la **Opción A (trials independientes)**:

- LibraryDS tiene su propio `free_prueba.json`;
- **no** se lee, escribe ni comparte ningún dato con SkateDS;
- **no** se copian correos, dispositivos ni identificadores entre proyectos.

Las Opciones B (identidad compartida) y C (periodo compartido) **no se han
implementado**: requieren autorización explícita.

## 5. Google / Apple (OpenID Connect): sigue desactivado

Estado actual de LibraryDS (`backend/oauth_externo.py`):

- Implementación completa: `state`, `nonce`, PKCE S256, validación RS256 **sin
  dependencias externas** (RSA puro con `pow()`), caché de JWKS, comprobación
  de `iss`, `aud`, `exp` y `nonce`.
- **Arranca desactivado**: sin Client ID configurado el endpoint responde 404 y
  el botón aparece deshabilitado («Pendiente de configurar»).
- Las credenciales se guardan **fuera del código** (Administración → Acceso con
  Google y Apple) y **nunca** viajan al navegador.
- **No se ha activado ningún proveedor**: no se han creado ni copiado
  credenciales. Activar Google requiere las oficiales del usuario.

Pendiente del usuario: pruebas con Safari/iPhone reales.

## 6. Verificación

- `backend/pruebas_free_trial.py` — **36/36** (flujo anónimo, caducidad, correo,
  antiabuso, roles, aislamiento).
- `pruebas_regresion` 90/90 · `pruebas_aislamiento` 50/50 ·
  `pruebas_auth_oauth` 91/91 · `pruebas_consolidacion` 69/69.
- Navegador: acceso Free con banner de 7 días, badge «Acceso Free · Invitado»,
  botón «Identificarme», aviso de caducidad y cierre real de funciones (403)
  conservando los datos.
- **No ejecutadas aquí**: Safari/iPhone real y envío real de correo (SMTP
  desactivado).
