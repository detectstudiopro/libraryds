# Administración y roles — diagnóstico y solución (v2.5.13)

## 1. Problema observado

Un usuario con rol **Admin** no veía la rueda dentada (acceso a Administración)
en producción.

## 2. Investigación realizada

Se comprobó el camino completo del rol, en el orden que marca la autorización:

| Dónde | Qué se comprobó | Resultado |
|---|---|---|
| Almacén | `backend/auth.py`: `usuarios.json` con `rol` (`admin`/`pro`/`free`) y `sesiones.json` con el rol copiado al abrir sesión | correcto |
| Endpoint de identidad | `GET /api/auth/session` devolvía `ses.get("rol")` | **devuelto tal cual se guardó** |
| Frontend | `pintarCabecera()` mostraba el botón solo con `estado.rol === "admin"` | correcto |
| CSS | `.app-header` es flex `space-between`; se midió que a 390 px caben título (157 px) + acciones (65 px) + margen | **no era el ancho del iPhone** |
| Restauración de sesión | recarga con cookie válida → `aplicarSesion()` → `pintarCabecera()` | correcto |
| Caché | ficheros servidos en producción idénticos byte a byte a los locales (SHA-256) | no era caché |
| Producción | sesiones reales: `admin` y `albertruiz` con `rol: admin` | el dato estaba bien |
| Producción (peritaje) | el iPhone del usuario **sí abrió `/api/admin/*` con 200** el 2-Nov a las 05:24, 09:19, 16:04 y 20:17 | el panel funcionaba |

### Conclusión del diagnóstico

**No se pudo reproducir el defecto con el código desplegado**: el mecanismo
funcionaba en local para Admin, Free, Pro y sesión restaurada, y en producción
para las sesiones admin reales. Las causas que sí eran reales y se han corregido
son las tres de más abajo; la más probable para lo que vio el usuario es la
**#3** (sesión «Invitado» abierta por haber pulsado el acceso Free).

## 3. Defectos reales corregidos

### #1 — La rueda se veía por defecto para todos

El botón `#btn-abrir-admin` nacía **visible** en el HTML y dependía de que
JavaScript corriera para ocultarlo a Free/Pro. Un fallo de JS, de red o de
caché dejaba la rueda a la vista de quien no debía.

**Solución (patrón probado de SkateDS, que arranca oculto):** el botón nace con
`style="display:none"` y **solo** se muestra cuando el servidor confirma el rol
`admin` (`frontend/index.html` + `pintarCabecera()` en `frontend/auth.js`).

### #2 — El rol se congelaba al abrir sesión

`sesiones.json` guarda el rol con el que se inició la sesión y
`/api/auth/session` lo devolvía **sin volver a derivarlo de la cuenta**. La
autorización de `/api/admin/*` (comprobada en `@app.before_request`) lee ese
mismo campo. Un ascenso, descenso o bloqueo que no pasara por las rutas que
revocan sesiones dejaba al usuario con permisos obsoletos hasta 30 días.

**Solución (patrón SkateDS, que recalcula el rol en `/api/rol`):**
`sesion_valida()` deriva ahora el rol **efectivo** de la cuenta en cada
validación (`_rol_efectivo` en `backend/auth.py`):

- sesión de cuenta → se busca por `usuario_id` y se aplica `rol_real()`;
- cuenta **bloqueada** → la sesión muere (401);
- sesión anónima («Invitado») → sigue siendo `free`, nunca asciende;
- fichero de usuarios ilegible o cuenta no encontrada → se conserva el rol
  guardado: **un fallo de lectura nunca expulsa a todos los usuarios a la vez**.

La revocación de sesiones al cambiar rol/estado se mantiene como segunda
defensa. Verificado por API: con la sesión ya abierta como `free`, al ascender
el rol en el fichero la misma sesión pasa a `admin` y entra a `/api/admin/*`
(200); al bloquear la cuenta, la sesión queda muerta (401).

### #3 — La sesión Free anónima no se distinguía de una cuenta propia

Quien pulsaba el acceso Free veía el badge «Usuario: Invitado» y ningún engranaje,
sin indicación clara de que estaba en una sesión sin cuenta ni camino visible
para volver a su cuenta.

**Solución:** el badge dice ahora **«Acceso Free · Invitado»** y la pila de
cabecera ofrece **«Identificarme»**, que lleva a la pantalla de acceso para
entrar con la cuenta propia.

## 4. Flujo de permisos (cómo queda)

```
login ──► rol_real(cuenta) se guarda en la sesión
              │
              ▼
cada petición ──► sesion_valida(token)
                     ├── caducidad ───────────► inválida (401)
                     ├── cuenta bloqueada ────► inválida (401)
                     ├── rol derivado de la cuenta (rol_real)
                     └── sesión anónima ──────► free (no asciende)
              │
              ▼
pantalla ──► /api/auth/session → rol efectivo
              └── admin  → ⚙️ visible + panel montado
                  pro    → ⚙️ oculto, «Mi cuenta» visible
                  free   → ⚙️ oculto, «Mi cuenta» visible
                  Invitado → «Acceso Free · Invitado» + «Identificarme»

back-end ──► @app.before_request: /api/admin/* exige rol admin efectivo (403)
```

Reglas que se mantienen: el último administrador no puede degradarse ni
bloquearse; cambiar rol/estado revoca las sesiones de la cuenta afectada; el
rol nunca lo fija el cliente.

## 5. Pruebas ejecutadas

| Prueba | Resultado |
|---|---|
| Admin entra → ⚙️ visible y panel completo (8 secciones, lista de usuarios) | ✔ |
| Pro entra → ⚙️ oculto, «Mi cuenta» visible | ✔ |
| Free entra → ⚙️ oculto | ✔ |
| Sesión restaurada (recarga) → comportamiento correcto | ✔ |
| Cerrar sesión → volver a entrar como admin → ⚙️ visible sin recarga manual | ✔ |
| Acceso Free → badge «Acceso Free · Invitado» + «Identificarme» → login → admin → ⚙️ | ✔ |
| ⚙️ oculto antes de iniciar sesión (defecto #1) | ✔ |
| Ascenso de rol con sesión ya abierta, sin revocar (defecto #2) | ✔ por API |
| Cuenta bloqueada con sesión abierta (defecto #2) | ✔ por API |
| Baterías: 90 + 50 + 91 + 69 | **300/300** |

## 6. Lo que NO se ha podido demostrar

- **No se reprodujo** el fallo original con el código desplegado: en producción
  el panel de administración respondía 200 para las sesiones admin del usuario
  el mismo día del informe (05:24, 09:19, 16:04 y 20:17). La hipótesis más
  probable para lo que se vio es la #3 (sesión Free anónima abierta), resuelta.
- Pendiente de prueba física por el usuario: iPhone/Safari.
