# REGISTRO DE DESPLIEGUE — LibraryDS v3.26.1 (los tres fallos del móvil)

**Fecha:** 9 de diciembre de 2026 · **Servicio:** OuiHeberg #75382 (`a31c7d6c`)
**Versión anterior:** v3.26.0 · **Versión desplegada:** **v3.26.1**
**Autorización:** expresa del propietario («Sí»), después de probar el 3.26.0 en
el iPhone y reportar tres fallos. Origen: «Las opciones deben estar en el
ribbon, no aquí» · «El libro no se ve en el móvil» · «Aparece error de red».

## 1. Ficheros transferidos (10, verificados por SHA-256 local = remoto)

| Fichero | Bytes | SHA-256 |
|---|---|---|
| `frontend/index.html` | 96.141 | `e152df3437646899…` |
| `frontend/script.js` | 332.334 | `c08b8c3cdb5f4ef1…` |
| `frontend/style.css` | 139.713 | `d54f03a5b6925489…` |
| `frontend/i18n.js` | 18.937 | `b55cf30e3c8fd9aa…` |
| `frontend/idiomas/es.json` | 82.779 | `c2911412e3ad578d…` |
| `frontend/idiomas/ca.json` | 82.102 | `36407d33898f26bc…` |
| `frontend/idiomas/en.json` | 78.434 | `156d909b5b590225…` |
| `backend/version.txt` | 7 | `315fbdce58545d81…` (3.26.1) |
| `version.txt` | 7 | `315fbdce58545d81…` (3.26.1) |
| `CHANGELOG.md` | 143.559 | `82b5db8fdd8f84e9…` |

Método: SFTP + verificación por descarga y comparación byte a byte.
**10/10 al primer intento.** Paquete: `versiones/paquete_v3.26.1-20261209/`.

## 2. Lo que se arregló (todo medido en el móvil del propietario)

1. **Ribbon**: Firma, Dibujo e Imagen salen del panel y son el grupo
   **INSERTAR** del ribbon, con el mismo tamaño que el resto. El panel se queda
   como estaba.
2. **Libro en móvil**: una página con **forma de página** (centrada, máx. 420 px,
   70 vh de alto, esquina redondeada, sombra, número de página), no un
   rectángulo vacío a todo el ancho.
3. **Error de red**: la subida informa del **porcentaje** (XHR), los ficheros
   >20 MB **avisan antes**, el error distingue **red cortada** de **fallo del
   servidor** («se cortó la conexión, comprueba la cobertura») y la petición del
   texto **se reintenta una vez**.
4. **Caché de idiomas**: los diccionarios se piden con `?v=` de la versión, así
   que al desplegar el navegador los vuelve a bajar (si no, salen claves crudas
   como `libro_vacio`).
5. **Vista por defecto**: la vista **ya no se guarda** entre sesiones; se abre
   siempre en **Documento** (pedido expreso: «por defecto debe ser vista
   documento, no libro»).

## 3. Reinicio

**NO hace falta**: `backend/app.py` no cambia. Los ficheros del frontal se
sirven del disco.

## 4. Comprobaciones ejecutadas tras la subida

| Comprobación | Resultado |
|---|---|
| `/health` | **200 · `{"status":"ok","version":"3.26.1"}`** |
| Portada | **200** |
| Combo de vistas servido | **grupo `INSERTAR` presente** |
| `i18n.js` servido | **pide los diccionarios con `?v=`** |
| `script.js` servido | **`subirConProgreso`** y **vista sin persistir** |
| `style.css` servido | **regla de móvil `min(100%, 420px)`** |
| `robots.txt` · `sitemap.xml` | **200** · **200** |
| Rutas privadas (`/api/usuarios`) | **401** |
| Integridad | **10/10** ficheros remotos = paquete local |

Peticiones con `User-Agent: LDS-VERIFICACION-V3.26.1` (09/12/2026).

## 5. Pendiente del propietario (en el móvil)

**Refresco fuerte** (en iPhone: pestaña privada o recargar sin caché) y comprobar:

1. Se abre en la vista **Documento**.
2. Firma / Dibujo / Imagen están **en el ribbon**.
3. El **libro** se ve como una página de verdad.
4. Al subir un PDF grande se **ve el porcentaje** y, si falla, dice **por qué**.

## 6. Reversión

Subir los 10 ficheros de `versiones/backup-pre-despliegue-v3.26.1-20261209/`
(mismo bucle + SHA). **Sin reinicio.**