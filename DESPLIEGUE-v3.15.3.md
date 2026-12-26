# DESPLIEGUE-v3.15.3.md — Acceso con Microsoft y correcciones OAuth

**Estado: DESPLEGADO Y VERIFICADO EN PRODUCCIÓN** el 12/11/2026 a las 11:2x.
`https://libraryds.duckdns.org/health` → `{"status":"ok","version":"3.15.3"}`.

- **Versión anterior:** v3.15.1 · **Nueva:** v3.15.3
- **Servidor:** OuiHeberg #75382 (`gm59-mrs.ouiheberg.com`, SFTP puerto 2022;
  directorio remoto `/LibraryDS-OuiHeberg/`; datos en `/datos/`).
- **Paquete desplegado:** `versiones/paquete_v3.15.3_20261112_102000/`
  (32 ficheros + `MANIFIESTO.json`).
- **Respaldo de producción previo:** `versiones/copia_produccion_v3.15.1_antes_v3.15.3_20261112_111922/`
  (13 ficheros con SHA-256; coincide con la v3.15.1 desplegada, comprobado).
- **Rollback:** restaurar ese respaldo (o `versiones/rollback_v3.15.1_desde_v3.15.2_20261112_093016/`)
  y reiniciar por OuiPanel → `/health` → `3.15.1`.

---

## 1. Respaldo previo (antes de transferir nada)

| Comprobación | Resultado |
|---|---|
| Producción en v3.15.1 | ✔ `/health` → `3.15.1` |
| Dominio responde | ✔ HTTP 200 |
| Respaldo por SFTP de los 13 ficheros sustituidos | ✔ con SHA-256 |
| El respaldo coincide con la v3.15.1 desplegada | ✔ 10/10 ficheros comparables |
| `backend/terceros/` no existía en 3.15.1 | ✔ (se crea en 3.15.3) |

## 2. Transferencia y verificación

**19 ficheros de ejecución** (10 modificados + 9 nuevos), uno por sesión SFTP con
verificación de tamaño en sesión, todos al primer intento:

`backend/{app.py, auth.py, oauth_externo.py, traductor.py, motor_clasicos.py,
motor_argos.py, version.txt}`, `version.txt`, `requirements.txt`,
`frontend/idiomas/{es,ca,en}.json`, `frontend/auth.js` y
`backend/terceros/betacode/{__init__.py, _cli.py, _map.py, _version, conv.py, py.typed}`.

**Verificación por descarga + SHA-256 contra `MANIFIESTO.json`: 19/19 idénticos**
(18 por Hash y `py.typed` —fichero vacío por diseño— por su Hash canónico
`e3b0c442…` y su existencia remota).

**No transferidos** (no cambian o no son de ejecución): `frontend/i18n.js`
(15790 B, 7 nov — intacto, expresamente excluido), `frontend/script.js`,
`frontend/index.html`, `frontend/style.css` (idénticos a los desplegados),
pruebas y documentación.

**Excepción documentada**: `frontend/auth.js` **sí** se transfirió. La copia de
producción tenía un parche cosmético antiguo (estilos en línea en tres botones
de cabecera) que la clase CSS `.lds-btn-cabecera` ya desplegada sustituye; el
contenido funcional se conserva y se añade Microsoft.

## 3. Reinicio y arranque

Reinicio pulsado por el propietario en OuiPanel. Comprobado **después** del
reinicio (no solo el estado `running` del contenedor):

| Comprobación | Resultado |
|---|---|
| `/health` | ✔ `{"status":"ok","version":"3.15.3"}` |
| Dominio | ✔ HTTP 200, 55 336 B |
| Código nuevo vivo | ✔ `/traducir` responde con la forma v3.15.3 (`estado`, `huella`, `edad_s`) |
| Sin errores de importación/arranque | ✔ (`/health`, OAuth, módulos y sesión responden) |
| `i18n.js` intacto | ✔ 15790 B del 7 de noviembre |

## 4. OAuth en producción

| Comprobación | Resultado |
|---|---|
| Estado público de proveedores | ✔ `{"google":true,"microsoft":false,"apple":false}` |
| **Callback de Google con HTTPS** | ✔ `redirect_uri=https://libraryds.duckdns.org/api/auth/oauth/google/callback` (corregido: antes salía `http://`) |
| `state`, `nonce`, PKCE (S256) en el inicio | ✔ presentes en la URL de autorización |
| Client ID público / secreto | ✔ el Client ID viaja (es público por diseño); **el secreto no aparece en ninguna respuesta** |
| Ruta de callback de Google viva | ✔ responde 302 con error honesto si no hay código |
| **Microsoft** | Código desplegado y ruta viva; sin credenciales → `/inicio` responde **400 «microsoft no está configurado»** (honesto, no simula) |
| Botón de Microsoft en el frontal servido | ✔ presente y oculto mientras `microsoft:false` |
| Textos de «Pendiente de configurar» en el frontal | ✔ **cero** |
| Apple | ✔ fuera de la pantalla de acceso; en administración como «Aplazado» |
| Acceso real con Google/Microsoft | ⚠ **PENDIENTE**: requiere una cuenta real del proveedor; la corrección del callback HTTPS queda desplegada y verificada |

## 5. Regresión funcional en producción

| Comprobación | Resultado |
|---|---|
| Sesión de invitado | ✔ 200 con identidad aislada |
| Login tradicional con contraseña incorrecta | ✔ 401 con mensaje claro |
| Rutas de administración sin sesión | ✔ 403 |
| Documentos del invitado (aislamiento) | ✔ 404 (su espacio no tiene documentos) |
| Cierre de sesión | ✔ 200; después, ruta protegida → 401 |
| Recuperación de contraseña (correo inexistente) | ✔ respuesta genérica (sin enumeración de cuentas) |
| Traducción | ✔ `/traducir` operativo (motor LLM del servicio) |
| Motores declarados con honestidad | ✔ `/traducir/motores` informa que Argos no está operativo en el hosting (`falta ctranslate2`; se instala al reconstruir el entorno) |
| Claves i18n nuevas servidas | ✔ `auth_microsoft`, `srv_aplazado`, etc. en `es.json` |

## 6. Integridad de datos y configuración

| Recurso | Estado |
|---|---|
| `/datos/usuarios.json` | ✔ 690 B del 8 de noviembre (sin cambios) |
| `/datos/sesiones.json` | crecimiento normal por sesiones de invitado de las pruebas |
| `/datos/secrets/lds_nvidia_key` | ✔ 0600, 70 B (sin cambios) |
| `/datos/uploads/` | ✔ intacto (los ficheros nuevos son de uso del propietario) |
| `/datos/config_ia.json` | credenciales OAuth de Google; **no modificado** por este despliegue |
| `MYMEMORY_CONTACT_EMAIL` | ✔ **no modificada**: el despliegue no toca variables de entorno ni `config_ia.json`; la corrección de la cuota ampliada quedó validada en la release anterior |
| SkateDS / NucleoIA | ✔ no tocados |

## 7. Incidencias

- **`py.typed` (0 B)**: la verificación por descarga exigía tamaño > 0; se
  comprobó por existencia remota y Hash canónico del fichero vacío. Sin impacto.
- **Argos en producción**: `ctranslate2`/`sentencepiece` están declarados en
  `requirements.txt` (con ruedas cp313 Linux x86_64) pero el hosting los instala
  al reconstruir el entorno Python, no en cada reinicio. El módulo lo detecta y
  lo informa; la traducción sigue operando con el motor contextual.

## 8. Resultado final

**Despliegue completado y verificado**, con una verificación externa pendiente:
el acceso real con Google y Microsoft (requiere cuenta del proveedor; el
callback HTTPS de Google ya queda corregido y comprobado, y el botón de
Microsoft aparecerá en cuanto se introduzcan las credenciales en
Administración → «Acceso con Google/Apple» → bloque Microsoft).

**Rollback inmediato**: restaurar
`versiones/copia_produccion_v3.15.1_antes_v3.15.3_20261112_111922/` (13
ficheros) sobre `/LibraryDS-OuiHeberg/` y reiniciar por OuiPanel; eliminar
`backend/terceros/`. No afecta a datos, usuarios ni credenciales.
