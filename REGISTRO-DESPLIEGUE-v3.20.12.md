# REGISTRO DE DESPLIEGUE — LibraryDS v3.20.12

**Fecha:** 19/11/2026 · **Servicio:** OuiHeberg #75382 (`gm59-mrs.ouiheberg.com`)
**Paquete:** `versiones/paquete_v3.20.12_despliegue_20261119_033932/` (1,5 MB)
**Delta sobre:** v3.20.11 · **Origen:** defecto de distribución visto por el
propietario en «Consultes IA»

## 1. Contenido (18 ficheros)

`version.txt`, `backend/version.txt`, `CHANGELOG.md`, `PROGRESO.md`,
`cola.json`, `REGISTRO-DESPLIEGUE-v3.20.11.md`,
`backend/{correo_envio.py,app.py,pruebas_correo_envio.py}`,
`frontend/{script.js,style.css,index.html}`,
`frontend/idiomas/{es,ca,en}.json`,
`pruebas_frontend/{consultas_layout.js,correo_admin.js,novedades_admin.js}`.

Hashes completos en `HASH-GLOBAL.txt` del paquete. **Verificación: 18/18 por
descarga con SHA-256 idéntico.**

## 2. El defecto y el arreglo

**Medido en producción** (no supuesto): `.consultas-layout` tenía **tres hijos**
en una rejilla de dos columnas, porque `estadoVacio()` inserta el cuadro de
bienvenida como primer hijo de `.panel-content`, y en este panel el contenido
**es** la rejilla. El cuadro ocupaba la columna izquierda y empujaba FUENTE a la
derecha (591 px del borde), con el resultado debajo del cuadro.

Arreglo: el cuadro ocupa **las dos columnas** (`grid-column: 1 / -1`, en CSS y
en el JS que lo crea, para cualquier panel cuyo contenido sea rejilla).

**Verificado tras el reinicio:** cuadro a 1317 px a lo ancho, FUENTE a 0 px
(571 px de columna) y estado/resultado a 591 px (726 px).

## 3. Incidencia de transferencia (propia, corregida y sin daño)

En el primer envío usé `lcd /frontend` creyendo que cambiaba la carpeta remota:
`lcd` es **local**, así que esos `put` fallaron sin leer fichero y no llegaron a
subir. La verificación por descarga lo detectó (12/18) y se rehizo completo
(18/18). **Comprobado expresamente: el `app.py` de la raíz de producción sigue
con sus 2239 bytes originales** y la raíz no recibió ningún fichero extraño.
Lección ya aplicada: rutas locales absolutas + verificación por hash siempre.

## 4. Pruebas

- `pruebas_frontend/consultas_layout.js` (nueva) **0 fallos**.
- `pruebas_frontend/correo_admin.js` 0 fallos · `pruebas_frontend/novedades_admin.js`
  0 fallos · `backend/pruebas_correo_envio.py` 88/88 ·
  `backend/pruebas_novedades.py` 121/121.

## 5. Tras el reinicio (rellenado el 19/11/2026)

- `/health` → **3.20.12** (una sola comprobación).
- «Consultes IA» distribuida correctamente: **verificado**.
- Prueba final del correo: **reactivación desde el panel** (bajas a 0) y envío
  posterior correcto («Enviat a 1 usuari(s)»): **verificado**. El ciclo
  baja → exclusión automática → reactivación → entrega queda cerrado.
- `/datos/`, usuarios y claves: intactos.
