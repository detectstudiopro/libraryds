# REGISTRO DE DESPLIEGUE — LibraryDS v3.26.2 (el índice no son capítulos)

**Fecha:** 9 de diciembre de 2026 · **Servicio:** OuiHeberg #75382 (`a31c7d6c`)
**Versión anterior:** v3.26.1 · **Versión desplegada:** **v3.26.2**
**Autorización:** expresa del propietario («si»), después de probar con su
manuscrito real de 1023 páginas y reportar: «No hay tantos capítulos en este
manuscrito. Está mal. Y faltan 2 botones Ir al principio e Ir al final. Aparte
hay formatos que aún no están bien, como los *** que en el manuscrito está
centrado, o palabras separadas».

## 1. Ficheros transferidos (9, verificados por SHA-256 local = remoto)

| Fichero | Bytes | SHA-256 |
|---|---|---|
| `frontend/index.html` | 96.509 | `9262523905157a9f…` |
| `frontend/script.js` | 334.423 | `ccc2ca1e6440ff87…` |
| `frontend/style.css` | 139.995 | `a6eb34f1104c29d6…` |
| `frontend/idiomas/es.json` | 82.854 | `475b34c8bc8e0bc6…` |
| `frontend/idiomas/ca.json` | 82.180 | `75032ba5d7f6eeab…` |
| `frontend/idiomas/en.json` | 78.515 | `b236d677b41789d3…` |
| `backend/version.txt` | 7 | `194a88f71c8c55a2…` (3.26.2) |
| `version.txt` | 7 | `194a88f71c8c55a2…` (3.26.2) |
| `CHANGELOG.md` | 144.910 | `dabd1aecd0fc6a1a…` |

Método: SFTP + verificación por descarga y comparación byte a byte.
**9/9 al primer intento.** Paquete: `versiones/paquete_v3.26.2-20261209/`.

## 2. Lo que se arregló (todo medido con el manuscrito real)

1. **El índice del documento ya no se toma por capítulos.** El manuscrito trae
   «Capítulo 110 · Capítulo 238 · Capítulo 364…» (título y número de página
   seguidos) y el libro se inventaba 27 capítulos. Regla nueva: una línea con
   forma de capítulo que va en una **racha de 3 o más iguales** es índice del
   documento → se pinta como línea de índice, no abre página y no aparece en el
   índice navegable.
2. **Botones ⏮ Ir al principio y ⏭ Ir al final** en la barra del libro
   (traducidos a es/ca/en).
3. **Separadores de escena centrados**: `***`, `---`, `___`, `•••` se pintan
   centrados como en el manuscrito, no como párrafo a la izquierda.
4. **Sin partir palabras con guiones**: se quita `hyphens: auto`; las palabras
   se parten solo donde las parte el documento («indivi-dualmente» →
   «individualmente»).

## 3. Reinicio

**NO hace falta**: `backend/app.py` no cambia.

## 4. Comprobaciones ejecutadas tras la subida

| Comprobación | Resultado |
|---|---|
| `/health` | **200 · `{"status":"ok","version":"3.26.2"}`** |
| Portada | **200** |
| Botón `libro-fin` servido | **presente** |
| `script.js` servido | **`libroRachasIndice`** (2 apariciones) |
| `style.css` servido | **`.libro-separador`** y **0 `hyphens: auto`** |
| `idiomas/es.json` servido | **`libro_ir_final`** traducido |
| `robots.txt` · `sitemap.xml` | **200** · **200** |
| Rutas privadas (`/api/usuarios`) | **401** |
| Integridad | **9/9** ficheros remotos = paquete local |

Peticiones con `User-Agent: LDS-VERIFICACION-V3.26.2` (09/12/2026).

## 5. Pendiente del propietario

Refresco fuerte y abrir el manuscrito: el índice debe tener **solo los capítulos
de verdad**, los `***` centrados, palabras enteras, y los botones ⏮ ⏭ en la
barra del libro.

## 6. Reversión

Subir los 9 ficheros de `versiones/backup-pre-despliegue-v3.26.2-20261209/`
(mismo bucle + SHA). **Sin reinicio.**