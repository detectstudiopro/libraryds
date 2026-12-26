# REGISTRO DE DESPLIEGUE — LibraryDS v3.26.3 (el índice de capítulos ya no se inventa capítulos)

**Fecha:** 9 de diciembre de 2026 · **Servicio:** OuiHeberg #75382 (`a31c7d6c`)
**Versión anterior:** v3.26.2 · **Versión desplegada:** **v3.26.3**
**Autorización:** expresa del propietario («si»), después de reportar con su
manuscrito de 1062 páginas: «Y los capítulos, siguen igual» y «Mira la palabra
No. Pone N o».

## 1. Ficheros transferidos (7, verificados por SHA-256 local = remoto)

| Fichero | Bytes | SHA-256 |
|---|---|---|
| `backend/app.py` | 344.650 | `6df2d359dc880282…` |
| `backend/version.txt` | 7 | `b8e04d2b5c13c281…` (3.26.3) |
| `frontend/index.html` | 96.509 | `9262523905157a9f…` |
| `frontend/script.js` | 335.299 | `d879c2dbb5cc8691…` |
| `frontend/style.css` | 141.271 | `02023862cbbf05cc…` |
| `version.txt` | 7 | `b8e04d2b5c13c281…` (3.26.3) |
| `CHANGELOG.md` | 146.834 | `a41cc50d97dad7e3…` |

Método: SFTP + verificación por descarga y comparación byte a byte.
**7/7 correctos.** Paquete: `versiones/paquete_v3.26.3-20261209/`.

*(Nota de proceso: la primera verificación dio 3 falsos fallos porque la carpeta
de descarga no existía; se repitió y quedó 7/7. Los ficheros subieron bien la
primera vez.)*

## 2. Lo que se arregló

1. **El índice de capítulos del documento ya no se toma por capítulos.** El
   manuscrito trae, además del índice de títulos, uno de capítulos («Capítulo
   110 · 238 · 364…»): el libro se inventaba 27 capítulos y abría 27 páginas
   nuevas. Regla: **una línea de capítulo cuya siguiente línea con texto (a
   menos de dos, saltando blancos) también tiene forma de capítulo es entrada de
   índice**; un capítulo de verdad va seguido de su título o del texto. Probado
   con entradas seguidas y con línea en blanco por medio.
2. **«N o» → «No»**: pypdf inserta un espacio donde el kerning de la fuente deja
   un hueco. Se cose una mayúscula seguida de una minúscula **solo en el texto
   de los PDF** (`.txt` y `.md` no pasan por ahí: lo que escribe el usuario no
   se toca).
3. **El índice navegable** se veía como botones del navegador; ahora es un
   índice (puntos de línea, número de página, cabecera, altura acotada).

## 3. Reinicio — IMPRESCINDIBLE, lo hace el propietario (30 segundos)

`backend/app.py` cambió. **Sin reinicio**, el texto de los PDF sigue saliendo
con las letras sueltas («N o»), aunque el libro ya muestre el índice correcto
(eso va en el frontal, que se sirve del disco).

## 4. Comprobaciones ejecutadas tras la subida (antes del reinicio)

| Comprobación | Resultado |
|---|---|
| `/health` | **200 · `{"status":"ok","version":"3.26.3"}`** |
| Portada | **200** |
| `script.js` servido | **`libroRachasIndice`** (2) y **`libro-ind-linea`** (1) |
| `style.css` servido | **`.libro-indice-item`** (6 reglas) |
| `backend/app.py` en el servidor | **344.650 bytes** = paquete |
| `robots.txt` · `sitemap.xml` | **200** · **200** |
| Rutas privadas (`/api/usuarios`) | **401** |
| Integridad | **7/7** ficheros remotos = paquete local |

Peticiones con `User-Agent: LDS-VERIFICACION-V3.26.3` (09/12/2026).

## 5. Pendiente del propietario

1. **Reiniciar el servicio** en OuiPanel (30 s).
2. Refresco fuerte y abrir el manuscrito: el índice debe tener **solo los
   capítulos de verdad** y las palabras enteras («No», no «N o»).
3. Si al abrir el PDF viejo sigue el fallo de las letras, hay que **volver a
   cargar el archivo** (el texto se extrajo y se guardó con el fallo).

## 6. Reversión

Subir los 7 ficheros de `versiones/backup-pre-despliegue-v3.26.3-20261209/`
(mismo bucle + SHA) y **un solo reinicio**.