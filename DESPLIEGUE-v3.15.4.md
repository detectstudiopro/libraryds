# DESPLIEGUE-v3.15.4.md — Administración OAuth fiable

**Estado: DESPLEGADA, ACTIVADA Y VERIFICADA EN PRODUCCIÓN.**

Reinicio realizado por el propietario en OuiPanel el 12/11/2026 (pasadas las
15:00). Verificación completa: **20/20 comprobaciones** (`VERIFICACION-v3.15.4.md`),
con el código nuevo demostrado en memoria (el HTML servido no es el del disco) y
9/9 ficheros idénticos por SHA-256.

⚠ Incidencia encontrada en la verificación y **pendiente de autorización**:
`frontend/ocr-profundo.js` no se había transferido nunca (defecto anterior a esta
versión). Detalles y corrección preparada: `VERIFICACION-v3.15.4.md` §4.

| | |
|---|---|
| Versión anterior en producción | v3.15.3 |
| Versión transferida | **v3.15.4** |
| Servidor | OuiHeberg #75382 — `gm59-mrs.ouiheberg.com`, SFTP puerto 2022, `/LibraryDS-OuiHeberg/`, datos en `/datos/` |
| Ficheros transferidos | 9 (verificados por descarga + SHA-256: **9/9 idénticos**) |
| Respaldo previo | `versiones/copia_produccion_v3.15.3_antes_v3.15.4_20261112_134509/` (17 ficheros) |
| Paquete local | `versiones/paquete_v3.15.4_local_20261112_131352/` (22 ficheros + `MANIFIESTO.json`) |

> **Activación:** reinicio pulsado por el propietario en OuiPanel el 12/11/2026.
> Antes del reinicio el proceso seguía con la v3.15.3 en memoria (y `/health`
> mentía: lee `version.txt` del disco, no memoria); la comprobación que lo delataba
> era la portada, que servía los `{{LDS_VERSION}}` sin sustituir.

---

## 0. Procedimiento adaptado (incidencia resuelta antes de tocar producción)

**Problema conocido confirmado:** `despliegue/version.py --subir` reescribía las
referencias de `frontend/index.html` con la versión **literal**
(`auth.js?v=3.15.4`). Eso destruía exactamente la corrección de cachá de la
v3.15.4 y devolvía el defecto que causó el incidente original (el navegador
seguiría usando copias viejas tras cada despliegue futuro).

**Corrección aplicada a `despliegue/version.py` (función `index()`):**

1. Las referencias `?v=` literales se reescriben a la versión dada (recursos
   antiguos que aún la lleven).
2. **Cualquier `?v=` literal se convierte de nuevo en el marcador
   `?v={{LDS_VERSION}}`**: la versión la inyecta el backend al servir.
3. `--subir` mantiene el resto de su comportamiento (espeja `version.txt` raíz y
   `backend/version.txt`, sincroniza `despliegue/addon/config.yaml`, anota en
   `CAMBIOS.txt`).

**Verificado con una prueba real** (copia aislada del árbol, una referencia
literal antigua a propósito): tras `--subir pequeno`, el HTML queda con **13
marcadores y 0 referencias literales**. El árbol real no se modificó.

No se ejecutó `--subir` sobre el proyecto: la versión ya estaba fijada en 3.15.4
y el bump se hizo a mano (documentado en `MEJORAS-v3.15.4.md`).

---

## 1. Respaldo previo (antes de transferir nada)

| Comprobación | Resultado |
|---|---|
| Producción en v3.15.3 | ✔ `/health` → `3.15.3` al iniciar |
| Dominio responde | ✔ HTTP 200, 55 336 B |
| Respaldo por SFTP de 17 ficheros | ✔ con SHA-256 |
| `/datos/` intacto | ✔ `usuarios.json` 690 B (8 nov), `config_ia.json` 190 B, `secrets/lds_nvidia_key` 70 B, `uploads/` |
| Credenciales OAuth | ✔ presentes y **no modificadas** (google_client_id + secreto, 190 B) |
| Estructura remota revisada | ✔ `wsgi.py` y `/datos/` excluidos del despliegue por diseño |

Copias descargadas: `backend/{app,auth,oauth_externo,traductor,motor_clasicos,
motor_argos}.py`, `backend/version.txt`, `frontend/{auth.js,i18n.js,script.js,
style.css,index.html}`, `frontend/idiomas/{es,ca,en}.json`, `requirements.txt`,
`version.txt`.

## 2. Comparativa local ↔ producción (decisión de qué transferir)

| Fichero | Estado | Acción |
|---|---|---|
| `backend/app.py` | distinto | **transferido** |
| `backend/oauth_externo.py` | distinto | **transferido** |
| `backend/version.txt` | distinto | **transferido** |
| `frontend/auth.js` | distinto | **transferido** |
| `frontend/idiomas/{es,ca,en}.json` | distinto | **transferido** (3) |
| `frontend/index.html` | distinto | **transferido** |
| `version.txt` | distinto | **transferido** |
| `backend/auth.py`, `traductor.py`, `motor_*.py` | idénticos | no se tocan |
| `frontend/{i18n.js,script.js,style.css}`, `requirements.txt` | idénticos | no se tocan |

**Total: 9 ficheros**, todos con verificación de tamaño en sesión SFTP y
**verificación posterior por descarga + SHA-256: 9/9 idénticos** al paquete local.

## 3. Cambio aplicado durante el despliegue (antes de activar)

Revisando el código transferido se detectó una incoherencia latente propia de
esta versión: `_leer_portada()` calculaba la ruta de `frontend/index.html` por su
cuenta en lugar de usar `FRONTEND_DIR` (la que usa Flask para los estáticos). Con
`LDS_FRONTEND` definido en producción, portada y recursos podrían salir de sitios
distintos. **Corregido** (`ruta = os.path.join(FRONTEND_DIR, "index.html")`),
compilado, verificado localmente (portada con 13 referencias `?v=3.15.4`,
`Cache-Control` correcto, `/auth.js` 200) y **vuelto a transferir y verificar**
(`9c00e82357915af4…` → `app.py` 219 534 B).

## 4. Endurecimiento para la ventana sin reiniciar

**Hallazgo real:** los ficheros estáticos se sirven **desde disco en cada
petición**, pero el código Python sigue en memoria hasta el reinicio.Durante esa
ventana el frontal nuevo (que lee `*_secreto`) convive con el backend antiguo
(que no lo envía) y habría mostrado **«Secreto: ausente»** para Google, siendo
falso: un estado ficticio, justo lo que se quería evitar.

**Corregido:** `credencialesTexto()` y `pintarCredenciales()` distinguen ahora
«ausente» (el servidor dice `false`) de **«el servidor no informa de este dato»**
(clave ausente). Con Google activo se sigue afirmando «Credenciales completas»
(el estado público ya exige Client ID y secreto). Añadida la clave i18n
`srv_cred_sindato` en es/ca/en y **3 comprobaciones nuevas** en
`pruebas_frontend/oauth_admin.js` (29/29 en verde).

## 5. Comprobaciones en producción (estado actual, pre-reinicio)

| Comprobación | Resultado |
|---|---|
| `/health` | ✔ responde (lee `version.txt` del disco → `3.15.4`) |
| Portada | ✔ HTTP 200, 55 455 B |
| `/idiomas/es.json` servido | ✔ 51 669 B con las claves nuevas |
| `/auth.js` servido | ✔ contiene la lógica nueva |
| `/api/auth/oauth/estado` | ✔ `{"google":true,"microsoft":false,"apple":false}` (inalterado) |
| `/api/admin/oauth` sin sesión | ✔ **401** |
| `/api/auth/login` sin datos / con datos falsos | ✔ 401 / 401 sin enumerar cuentas |
| Secretos en respuestas | ✔ ninguno (el endpoint público no lleva configuración) |
| SkateDS / NucleoIA | ✔ no tocados |

**No se pudo comprobar con sesión de administrador**: no se disponía de
credenciales de producción y no se han probado contraseñas contra el servidor.
Queda para el propietario (ver §7).

## 6. Pruebas locales previas al despliegue (no repetidas por rutina)

| Batería | Resultado |
|---|---|
| `pruebas_auth_oauth.py` | **141 / 141** |
| `pruebas_regresion.py` | **90 / 90** |
| `pruebas_aislamiento.py` | **50 / 50** |
| `pruebas_i18n.py` | **70 / 70** |
| `pruebas_idiomas.py` | **34 / 34** |
| `pruebas_traduccion.py` | **131 / 131** |
| `pruebas_i18n_backend.py` | **6 / 6** |
| `pruebas_frontend/zona_acceso.js` | **9 / 9** |
| `pruebas_frontend/oauth_admin.js` | **29 / 29** |

Todas ejecutadas sobre el código finalmente transferido.

## 7. Verificación final (12/11/2026 16:28) — `VERIFICACION-v3.15.4.md`

- **Script oficial**: `despliegue/verificar_produccion.sh` → **20/20 correctas**.
- **Código nuevo en memoria demostrado**: el HTML servido (0 marcadores, 13
  referencias `?v=3.15.4`) es exactamente el del disco con los marcadores
  sustituidos; solo el código nuevo puede hacer esa sustitución.
- **Integridad**: 9/9 ficheros idénticos por SHA-256 entre local y servidor.
- **Sin errores**: 0 respuestas 5xx en 16 rutas y métodos; 0 errores de JavaScript
  en la portada (comprobado en navegador real).
- **Datos y credenciales intactos**: `usuarios.json`, `config_ia.json`,
  `secrets/lds_nvidia_key`, `eventos_seguridad.json`, `wsgi.py`, `auth.py`,
  `script.js`, `i18n.js`, `style.css` sin cambios.
- **Pendiente del propietario**: inicio de sesión real con Google; credenciales de
  Entra y acceso real con Microsoft; y (recomendado) autorizar la subida de
  `frontend/ocr-profundo.js`, que nunca se transfirió (§ Incidencias).

**No se declara Google ni Microsoft verificados** hasta completar esos inicios de
sesión reales.

## 8. Rollback

- **Respaldo completo de la v3.15.3 real**:
  `versiones/copia_produccion_v3.15.3_antes_v3.15.4_20261112_134509/`
  (17 ficheros con SHA-256, coincidentes con lo que había en producción).
- **Procedimiento**: subir por SFTP los 17 ficheros del respaldo a
  `/LibraryDS-OuiHeberg/` (mismas rutas) y reiniciar en OuiPanel → `/health`
  debe volver a decir `3.15.3`.
- **Datos**: `/datos/` no se ha tocado en ningún momento, así que el rollback no
  afecta a usuarios, sesiones, documentos ni credenciales.
- **Alternativa**: `versiones/paquete_v3.15.3_20261112_102000/` (versión
  desplegada anteriormente).

## 9. Incidencias

| Incidencia | Resolución |
|---|---|
| `version.py --subir` habría destruido los marcadores `{{LDS_VERSION}}` | corregido y verificado con prueba real antes de desplegar |
| Ventana sin reinicio: frontal nuevo + backend antiguo mostraba «Secreto: ausente» (falso) | endurecido el frontal para distinguir «ausente» de «el servidor no informa»; 3 pruebas nuevas |
| `_leer_portada()` usaba una ruta distinta de `FRONTEND_DIR` | unificado; `app.py` vuelto a transferir y verificar |
| Acceso SSH al hosting rechazado (`exec request failed`): solo SFTP | el reinicio se hace desde OuiPanel por el propietario |
| Panel `dash.ouiheberg.com` tras Cloudflare y sin sesión iniciada | no se reintenta ni se fuerza: queda como acción del propietario (el reinicio lo pulsó él) |
| **`frontend/ocr-profundo.js` no existe en producción** | detectado en la verificación final (§4 de `VERIFICACION-v3.15.4.md`); omisión de despliegue anterior a v3.15.4; corrección preparada (1 fichero estático, sin reinicio) **pendiente de autorización** |

## 10. Registro de cambios de herramientas de despliegue

`despliegue/version.py` — función `index()` reescrita para preservar
`{{LDS_VERSION}}`. Es una herramienta de desarrollo: **no se transfiere al
servidor** (no forma parte del código de ejecución). Documentada en
`DOCUMENTACION-TECNICA.md` §5 y §11.5.
