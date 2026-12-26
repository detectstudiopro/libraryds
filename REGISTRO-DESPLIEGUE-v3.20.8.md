# REGISTRO DE DESPLIEGUE — LibraryDS v3.20.8

**Fecha:** 18/11/2026 · **Servicio:** OuiHeberg #75382 (`gm59-mrs.ouiheberg.com`)
**Paquete:** `versiones/paquete_v3.20.8_despliegue_20261118_165441/` (1,1 MB)
**Delta sobre:** v3.20.7 · **Referencia de rollback:** `paquete_v3.20.7_despliegue_20261118_070835/`

## 1. Contenido (12 ficheros)

| Fichero | SHA-256 (16) | Bytes |
|---|---|---|
| `version.txt` | `d5328230da733adf` | 7 |
| `backend/version.txt` | `d5328230da733adf` | 7 |
| `CHANGELOG.md` | `9a2039238fb16738` | 77379 |
| `backend/novedades.py` | `10ed24085d9dbf86` | 23247 |
| `backend/app.py` | `3f2bcdb4876257d1` | 309361 |
| `backend/pruebas_novedades.py` | `d9c8a7f2dec03d60` | 31061 |
| `frontend/script.js` | `085282fdb9eb3f60` | 285956 |
| `frontend/index.html` | `5ebdb8cc4b03c71b` | 81748 |
| `frontend/style.css` | `036c8508c4b60cdc` | 116837 |
| `frontend/idiomas/es.json` | `64101e3167edb327` | 74800 |
| `frontend/idiomas/ca.json` | `d64e549dd404c508` | 74206 |
| `frontend/idiomas/en.json` | `4e910091600e97d1` | 70840 |

*(hashes completos y hash global en `HASH-GLOBAL.txt` del paquete)*

## 2. Transferencia y verificación

- Subida por SFTP al directorio `/LibraryDS-OuiHeberg/` (patrón `lcd` + `put`,
  ya que `lput` y rutas absolutas remotas las rechaza el servidor).
- **Verificación por descarga: 12/12 ficheros con SHA-256 idéntico** al
  manifiesto del paquete (comprobado el 18/11/2026 a las 17:20).
- Datos de producción (`/datos/`), credenciales, `bin/`, `freellmapi/` y
  `wsgi.py`: **intactos**, no se han tocado.

## 3. Estado

| Parte | Estado |
|---|---|
| Frontal (HTML/JS/CSS/idiomas) | **ya servido** a los usuarios (ficheros estáticos) |
| Backend (`novedades.py`, `app.py`) | **transferido pero NO activo**: gunicorn sigue con el código en memoria |
| Activación | **PENDIENTE del reinicio en OuiPanel** (lo pulsa el propietario) |

Sin el reinicio, los ficheros nuevos de `backend/` no surten efecto: las
viñetas del historial seguirían saliendo en español y el acceso directo del
panel (que es frontal) ya funciona.

## 4. Qué se arregla (las tres quejas + el defecto encontrado)

1. **Gestión de novedades inalcanzable** → acceso directo en la cabecera fija
   del panel y `scroll-padding-top: 75 px` (cabecera medida: 69 px).
2. **Novedades solo en español** → traducción de las viñetas una vez por
   versión e idioma (MyMemory, sin clave) con caché en
   `novedades_traducciones.json` y degradación honesta a español si el motor
   falla.
3. **Los dos botones hacían lo mismo** → el del cabecero abre solo la versión
   en curso (sin contar vista ni cuenta atrás); el interno sigue con el
   historial.
4. **Botón oculto tras entrar sin recargar** → el aviso se pide también al
   aplicar la sesión, no solo en el `DOMContentLoaded` (401 sin sesión).

## 5. Pruebas en verde antes de subir

- `backend/pruebas_novedades.py` **121/121** (sección nueva).
- `pruebas_frontend/novedades_admin.js` **0 fallos / 56 comprobaciones**.
- `pruebas_i18n.py` 70/0 · `pruebas_i18n_backend.py` 6/0 ·
  `pruebas_servicios_externos.py` 41/0 · `pruebas_traduccion.py` 131/0.
- Frontal: `admin_ia.js`, `oauth_admin.js`, `zona_acceso.js`,
  `recuperacion.js` correctos. `node --check frontend/script.js` limpio.
- `dom_traduccion.js` mantiene sus fallos preexistentes (fixture de `/tmp`
  borrada), no relacionados con este cambio.

## 6. Tras el reinicio (rellenado el 18/11/2026)

- **`/health` → 3.20.8** (comprobado una sola vez, tras el reinicio del propietario).
- **`/api/novedades` en catalán: viñetas traducidas** (1953 ms la primera,
  MyMemory real desde el servidor). En inglés, también (2131 ms). En español
  239 ms. Queja 2 **resuelta en producción**.
- **`/api/novedades/historial` en catalán**: 6 versiones traducidas
  (3.20.7 → 3.20.2); la primera petición pagó la traducción (40 s, seis
  versiones de golpe) y a partir de ahí va por caché: inglés **72 ms**,
  catalán 1304 ms.
- **Queja 3**: el botón del cabecero abre **solo la versión en curso**
  (sin bloques de versión, sin cuenta atrás) y el de dentro sigue dando las
  **6 versiones anteriores**. Medido en producción con la sesión abierta.
- **Queja 1**: el acceso de la cabecera salta de scroll 0 a 2818 px y deja el
  título a **75 px** con la cabecera cerrando a **69 px**: ni tapado ni
  descuadrado, y la tabla queda visible (vacía porque el almacén de notas está
  vacío: correcto, se leen las del CHANGELOG).
- El botón de novedades aparece tras entrar con usuario y contraseña sin
  recargar (medido también en la instancia local).
- `/datos/`, usuarios y claves: intactos.
</content>