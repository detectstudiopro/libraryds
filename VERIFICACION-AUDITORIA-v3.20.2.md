# Auditoría y verificación v3.20.2 — FreeLLMAPI, Gestión de IA y Escritor

**Fecha:** 16–17/11/2026 · **Verificador:** OpenCode
**Misión:** comprobar, completar y dejar operativo lo que v3.20.1 había dejado
bloqueado. Regla aplicada: nada se declara terminado sin una prueba que lo
demuestre, y una configuración declarada no es una funcionalidad operativa.

---

## 1 · Estado inicial real (antes de tocar nada)

| Comprobación | Hallazgo |
|---|---|
| Árbol válido | `/Users/albertruiz/LibraryDS`, v3.20.1, **sin Git** (D-005: reversión por copias verificadas) |
| Espejo local | `/Users/albertruiz/LibraryDS-OuiHeberg` = v3.8.1, sin `flm_admin.py` ni `cadena_ia.py` (obsoleto, no tocado) |
| Runtime FreeLLMAPI | **no existía**: `bin/`, `freellmapi/`, `server.mjs` y `arrancar.mjs` ausentes (comprobado con `find`) |
| Hook de arranque | presente en `backend/app.py` (corregido en v3.20.1), pero sin runtime con el que lanzar nada |
| Gestión de IA | catálogo + claves; faltaban proveedores, CRUD de modelos, pruebas por modelo, sincronización y asignación |
| No AI Slop en Escritor | **parcial**: 3 criterios implementados, 8 de los del encargo sin cubrir |
| Producción | **v3.18.2** (verificado por `/health`); no modificada en toda la sesión |

**No supuse que el informe de v3.20.1 describía el estado actual:** volví a
comprobarlo fichero a fichero antes de actuar.

---

## 2 · BLOQUE A — FreeLLMAPI propio y operativo

### 2.1 · De dónde salió el runtime (recuperado, no inventado)

El servidor estaba dentro del bundle de la aplicación de escritorio:
`/Applications/FreeLLMAPI.app/Contents/Resources/app.asar`. Se extrajo
escribiendo un lector de asar propio (la cabecera es un pickle + JSON; la
longitud del JSON va en el byte 12 y los datos empiezan en `8 + pickle_size`).
**Resultado: 491 ficheros extraídos, 0 fallos.**

Verificado byte a byte:

| Componente | Origen | Destino |
|---|---|---|
| Servidor 0.16.3 (4,9 MB, todo empaquetado) | `build/server.mjs` del asar | `freellmapi/server.mjs` |
| Panel web (6,5 MB) | `Resources/client-dist/` | `freellmapi/client-dist/` |
| Dependencias (24 MB) | `node_modules/` del asar | `freellmapi/node_modules/` |
| Node 24.20.0 **linux-x64** (ELF) | `nodejs.org/dist/v24.20.0/…linux-x64.tar.xz` | `bin/node` |
| `better-sqlite3` nativo **ABI 137** | release oficial `WiseLibs/better-sqlite3` v12.10.0 | `freellmapi/node_modules/better-sqlite3/build/Release/` |

Dos detalles que habrían roto el arranque y se comprobaron a tiempo:

- **`bindings` es hermano de `better-sqlite3`** en `node_modules/`. Copiando
  solo `better-sqlite3` el router muere con `Cannot find module 'bindings'`.
- El `.node` del bundle está compilado para **Electron (ABI 139)**; Node 24
  exige **ABI 137**. Con el binario equivocado: `ERR_DLOPEN_FAILED`.

### 2.2 · La causa real de los «arranques silenciosos»

`freellmapi/server.mjs` **no es un punto de entrada**: expone `startServer()`,
`getDb()`, `getUnifiedApiKey()` y `ensureSessionToken()`. La app de escritorio
lo invoca desde `build/main.mjs`. Por eso `node server.mjs` **sale con código 0
sin escuchar nada** — que es exactamente lo que parecía un «arranque en
silencio». `freellmapi/arrancar.mjs` lo invoca y, además, publica el **puerto
real**: `listenWithScan` sube de puerto si el preferido está ocupado, así que
31415 no está garantizado.

### 2.3 · Cuatro defectos reales corregidos en `flm_arranque.py`

1. **Falso positivo de servicio.** `_disponible()` interrogaba el puerto
   configurado; en el Mac responde la **app de escritorio** en 31415, así que
   `_preparar()` daba el arranque por bueno **sin haber lanzado nada** (medido:
   0 procesos propios, `router.out` vacío, «router respondiendo» en el registro).
   Corregido con `_operativo()`: exige proceso propio + `puerto-real.txt`.
2. **Bootstrap consumido sin cuenta.** `_bootstrap()` aceptaba HTTP 409 como
   éxito y borraba el fichero de credenciales; el 409 venía del **proceso
   ajeno**, y la BD propia tenía **0 usuarios**. Corregido: se verifica con el
   recuento de la BD (`_contar_usuarios()`) antes de consumir, y la URL del
   router se fija al puerto real (`_fijar_url_router`) antes de tocar la API.
3. **Clave de cifrado inválida.** Se generaba `"lds-flm-" + 64 hex` = 72
   caracteres; el router exige **exactamente 64 hexadecimales** y abortaba con
   `Invalid ENCRYPTION_KEY (env)`. Corregido: `secrets.token_hex(32)` y
   validación al leer.
4. **Variables de entorno que el router no lee.** Se pasaban `FLLM_HOST` /
   `FLLM_PORT`; el router lee `FL_HOST` / `FL_PORT` / `FREEAPI_DB_PATH` /
   `CLIENT_DIST`. Corregido, y añadidos `FL_TOKEN_RUTA` y
   `FREEAPI_DB_DIR_HARDENING=1`.

### 2.4 · Verificación de extremo a extremo (con binarios nativos locales)

No se puede ejecutar un ELF de Linux en macOS, así que la prueba se hizo con el
node del Mac y el `.node` nativo darwin, intercambiando solo los binarios y
dejando el resto idéntico. **Así se verifica el contrato de mi código, no la
arquitectura del Mac.**

```
_preparar()                      -> True (4 s)
puerto REAL del hijo             -> 31416 (el 31415 lo ocupaba la app)
freellmapi_url fijada            -> http://127.0.0.1:31416
usuarios en la BD del router     -> 1              (cuenta propia creada)
freellmapi.token (0600)          -> escrito
flm_modelo por omisión           -> meta/llama-3.2-90b-vision-instruct
LOGIN en el router propio        -> OK
/api/keys/providers              -> 71 proveedores
/api/models                      -> 475 modelos, 42 plataformas
```

Sobre la observación del encargo («en SkateDS se ven 384 modelos»): nuestra
instancia sincroniza el catálogo de `api.freellmapi.co` y llega a **475 modelos
gestionados / 327 en el catálogo de chat**, porque acaba de sincronizar y tiene
sus propias claves. La cifra depende del estado de cada instalación, no de un
fallo: **no confundo el catálogo de una instalación con el de otra.**

---

## 3 · BLOQUE B — «Gestión de IA» en Administración

### 3.1 · Formas de respuesta COMPROBADAS (no supuestas)

Antes de escribir el cliente se midieron contra el router real:

| Ruta | Forma real | Error que habría cometido al suponerla |
|---|---|---|
| `GET /api/keys/providers` | `{providers: [...], summary: {...}}` | — |
| `GET /api/keys` | **LISTA directa** | leerla como `{keys: [...]}` |
| `GET /api/models` | **LISTA directa** | leerla como `{models: [...]}` |
| `POST /api/models/:id/test` | **200 incluso cuando el modelo FALLA**; el veredicto va en `success` | contar el 200 como acierto |
| `POST /api/auth/setup` | 201 `{token, email}` (solo la 1.ª cuenta) | — |

### 3.2 · Funciones y rutas añadidas

`flm_admin`: `proveedores()`, `modelos()` (capacidades, rangos y **límites**:
`rpm`, `rpd`, `tpm`, `tpd`, presupuesto mensual), `credenciales_guardar()`,
`editar_clave()`, `alta_modelo()`, `editar_modelo()`, `probar_modelo()`,
`baja_modelo()`, `refrescar_catalogo()`, `probar_modelos()` (concurrencia 3),
`claves_estado()` y `proveedores_estado()` con **salud real** (verde/amarillo/
rojo según lo que el router ha comprobado, nunca según exista una clave).

Rutas nuevas, todas bajo `_proteger()` (401 sin sesión, 403 sin rol admin):
`GET /api/admin/ia/proveedores`, `GET|POST /api/admin/ia/modelos`,
`PATCH|DELETE /api/admin/ia/modelos/<id>`,
`POST /api/admin/ia/modelos/<id>/probar`, `POST /api/admin/ia/sincronizar`,
`POST /api/admin/ia/probar-modelos`, `PATCH /api/admin/ia/claves/<id>`,
`POST /api/admin/ia/credenciales`.

### 3.3 · La asignación por función se aplica de verdad

`config_ia.json` → `flm_asignacion = {consultas: "plataforma/modelo", …}`.
`modelo_para_chat(funcion)` y `modelos_para_chat(funcion)` lo usan como primer
candidato; `/consultar` pasa `consultas` y el Escritor pasa su función real
(`consulta`, `resumen`, `mejorar`). Si el asignado falla, se itera por el resto
de candidatos y luego por el resto de la cadena. Comprobado en el test frontal
(3b.14/3b.15): el POST lleva función y modelo, y el valor se lee del servidor.

### 3.4 · Verificación contra servidor vivo

| Prueba | Resultado |
|---|---|
| Sin sesión en proveedores/modelos/estado | **401** en las tres |
| Proveedores con admin | **200**, 71 proveedores, resumen honesto (0 configurados) |
| Modelos con admin | **200**, 475 modelos, 42 plataformas, con límites |
| `PATCH` modelo (desactivar/reactivar) | **200**, el estado cambia de verdad |
| `probar_modelo` sin clave válida | **502** con el motivo real del router (no un falso OK) |
| `PATCH` clave inexistente | **400** `Key not found` (fallo limpio) |
| Credenciales con contraseña corta | **400** |
| Sincronizar | **502** «el router sincroniza solo cada 12 h» (no finge) |

**CRUD real con clave inválida a propósito** (coste 0): alta → 201 con máscara;
el router la valida y la marca **roja: «Groq key validation failed (HTTP 401):
Invalid API Key»** (salud real, no deducida); desactivar → «clave desactivada»;
borrar → 200 y estado limpio.

---

## 4 · BLOQUE C — No AI Slop en Escritor

Estado inicial: **parcial** (3 de 11 criterios). `calidad_escritor.py` ya
reutilizaba el núcleo (`import calidad_ia as _nucleo`), así que **no se duplicó
el motor**: se añadió `backend/calidad_literaria.py`, que también importa el
núcleo (D-015).

Criterios añadidos (todos **señalan, ninguno reescribe** — D-026/D-027):
`ritmo_monotono`, `ritmo_ahogado`, `apertura_repetida`, `lenguaje_generico`,
`estereotipo`, `transicion_repetida`, `explica_en_vez_de_mostrar`,
`dialogo_uniforme`, `registro_mezclado`.

Diseño conservador a propósito: se mide la **proporción** sobre el total, se
exige una muestra mínima, y las repeticiones se perdona(n) cuando pueden ser
anáfora deliberada. Los motivos se traducen al idioma activo del backend
(D-007).

Comprobado con textos reales:

| Texto | Hallazgos | ¿Correcto? |
|---|---|---|
| Literario pulido (monasterio, escenas) | **0** | ✔ no se penaliza el estilo |
| Segundo texto literario (casa, pan, taller) | **0** | ✔ |
| Prosa intensa + anáfora deliberada | **0** | ✔ no se confunde con defecto |
| Repetición expresiva («No volvió el lunes…») | **0** | ✔ no es redundancia |
| Texto mecánico (abstractores, conectores) | **2** | ✔ `lenguaje_generico` (57 %) + `estereotipo` |
| Diálogo con el mismo verbo 5/5 | **1** | ✔ `dialogo_uniforme` |
| Sin diálogo | **0** | ✔ no habla de lo que no hay |

---

## 5 · Incidencias encontradas y corregidas durante la misión

1. **Seis funciones nuevas pasaban el método HTTP como argumento posicional** y
   colisionaba con `token` (`TypeError: peticion() got multiple values for
   argument 'token'`). Corregido en las seis: la firma es
   `peticion(ruta, datos, token=…, metodo=…)`.
2. **El mock de `pruebas_admin_ia` tenía una firma obsoleta**
   (`lambda limite=6`) y rompía el failover real: devolvía `{}` en 5
   comprobaciones. Adaptado a la API real (`funcion=None`), no rebajado.
3. **Un `NameError` en `especificidad` quedaba tapado** por el `try/except`
   global de `revisar_criterios` y **anulaba TODOS los detectores**. Dos
   lecciones aplicadas: cada detector va ahora aislado, y el test comprueba
   expresamente que un detector roto no tumba a los demás.
4. **El runner de batería daba 900 s por batería**, así que un cuelgue
   degeneraba en timeout sin decir cuál. Nuevo
   `herramientas/bateria_con_tope.py` (tope por batería + lista de colgadas).
5. **Textos de reserva en catalán sin clave propia** en `index.html`
   (preexistentes, detectados por `pruebas_i18n` 5.1): corregidos y con
   `data-i18n` en el título que lo faltaba.
6. **Falsos positivos de mi propio runner** (`cwd` incorrecto y `LDS_DATOS=""`
   forzado): corregidos, y el runner ahora elimina la variable si viene vacía.

---

## 6 · Pruebas ejecutadas (resultados reales)

| Prueba | Resultado |
|---|---|
| Backend completo (`bateria_con_tope.py`) | **42/42 baterías · 1843 comprobaciones · 0 fallos reales** |
| Frontal jsdom | **9/9 · 471 comprobaciones · 0 fallos** |
| **Nueva** `pruebas_calidad_literaria` | **45/45** |
| **Ampliada** `pruebas_frontend/admin_ia.js` | +16 comprobaciones (sección 3b), todo en verde |
| CRUD real contra el router | alta 201 · clave inválida detectada por HTTP 401 real · edición · prueba honesta · borrado |
| i18n | **1228 claves × es/ca/en, paridad estricta, 0 faltantes** |
| Reconstrucción desde el paquete | app arranca, `/health` 3.20.2, login vacío 401, **18 rutas Admin IA**; `admin_ia` 51/51, `calidad_literaria` 45/45 y `aislamiento_datos` 10/10 **ejecutados dentro del paquete** |

**Única omisión:** `pruebas_ocr_profundo --lento` (consume cuota NVIDIA).

---

## 7 · Estado final y pendientes

**Versión local definitiva: 3.20.2** (verificada: `version.txt`, `/health`,
CHANGELOG y paquete coinciden).

- **Paquete:** `versiones/paquete_v3.20.2_despliegue_20261116_235921/`
  (877 ficheros · 203,1 MB · manifiesto verificado · hash global en
  `HASH-GLOBAL.txt`). Incluye el runtime; excluye datos, secretos, `uploads`,
  cuarentena y el estado en tiempo de ejecución del router.
- **PENDIENTE (requiere tu decisión):** despliegue a OuiHeberg y reinicio.
  Producción sigue en **v3.18.2**, verificado por `/health`. Procedimiento
  completo en `DESPLIEGUE-v3.20.2.md`, con reversión incluida.
- **NO VERIFICABLE desde aquí:** prueba real contra proveedor de pago (D-013).
  Los caminos de error **sí** están probados con clave inválida.
- **Coste del trabajo: 0 €.** Solo se usó el catálogo público de
  `api.freellmapi.co` y una clave inválida a propósito.