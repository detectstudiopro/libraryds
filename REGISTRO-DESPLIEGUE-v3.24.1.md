# REGISTRO DE DESPLIEGUE — LibraryDS v3.24.1 (los EPUB con `<div>` salen por líneas)

**Fecha:** 8 de diciembre de 2026 · **Servicio:** OuiHeberg #75382 (`a31c7d6c`)
**Versión anterior:** v3.24.0 · **Versión desplegada:** **v3.24.1**
**Autorización:** expresa del propietario («Sí, desplegar»).
**Origen:** fallo medido en producción con un libro real —«sale todo sin saltos
de línea ni de página»— el 08/12/2026, nada más desplegar 3.24.0.

## 1. Ficheros transferidos (5, verificados por SHA-256 local = remoto)

| Fichero | Bytes | SHA-256 |
|---|---|---|
| `backend/formatos_texto.py` | 14.371 | `687c858ec7f76b38…` |
| `backend/pruebas_formatos.py` | 15.405 | `2c852a3f525cea1c…` |
| `backend/version.txt` | 7 | `cfac38d5eec78734…` (3.24.1) |
| `version.txt` | 7 | `cfac38d5eec78734…` (3.24.1) |
| `CHANGELOG.md` | 132.911 | `8672a1e30b20b34b…` |

Método: SFTP + verificación por descarga y comparación byte a byte.
**5/5 al primer intento.** `app.py` y `frontend/index.html` **no cambian**: el
arreglo está íntegramente en `formatos_texto.py`.

## 2. Copias de seguridad

- `versiones/backup-pre-despliegue-v3.24.1-20261208/`: `version.txt`,
  `backend/version.txt` y `CHANGELOG.md` de producción (3.24.0).
- `formatos_texto.py` de 3.24.0 sigue disponible en
  `versiones/paquete_v3.24.0-20261126/backend/formatos_texto.py` (13.012 B).

## 3. Reinicio — RECOMENDADO (un único reinicio en OuiPanel)

No es imprescindible por las rutas (`app.py` no cambia), pero hay un detalle
real: `import formatos_texto` se hace **dentro** de la rama de lectura, así que
el módulo queda en `sys.modules` del proceso que lo importó. El worker que leyó
el EPUB de la prueba del propietario mantiene en memoria la versión anterior
hasta que se reinicie. Un reinicio garantiza que todos los workers usen la
nueva. (House precedent: en 3.23.0 y 3.23.4 el código nuevo no se activó hasta
el reinicio.)

## 4. El fallo y la causa (verificada antes y después del arreglo)

**Síntoma:** un EPUB real salía todo en una línea, sin saltos.

**Dónde NO estaba:** en la pantalla. Medido en el navegador real (CSS
auténtico del editor, `white-space: pre-wrap`): `innerText` con `\n` pinta los
saltos —tres variantes midieron el mismo alto (420 px, 8 líneas)—. El texto
llegaba al navegador ya sin un solo `\n`.

**Dónde estaba:** `formatos_texto._a_texto_plano` solo convertía en salto
`<br>` y `</p>`. Ese EPUB marca los párrafos con `<div>` (y en una sola línea
del XHTML): no había nada que convertir. Reproducido con ficheros EPUB reales
construidos en la prueba: 0 saltos antes del arreglo, 3 después.

**Arreglo:** abrir o cerrar cualquier etiqueta de bloque (`div`, `h1`-`h6`,
`li`, `ul`, `ol`, `blockquote`, `section`, `article`, `header`, `footer`,
`aside`, `nav`, `figure`, `figcaption`, `table`, `tr`, `td`, `th`, `dl`, `dt`,
`dd`, `br`, `hr`, `pre`, `address`, `main`, `body`, `html`) es un salto de
línea; las inline (`i`, `b`, `span`, `a`, `em`, `strong`…) un espacio;
comentarios y `<?xml?>`/`<!DOCTYPE>` eliminados. Ahora también los títulos van
en su propia línea y los `<div>` anidados no duplican texto.

**Caso que no se puede arreglar:** un XHTML con el texto en una línea y sin
ninguna etiqueta de bloque —el fichero perdió la estructura.

## 5. Comprobaciones ejecutadas tras la subida

| Comprobación | Resultado |
|---|---|
| `/health` | **200 · `{"status":"ok","version":"3.24.1"}`** |
| Portada | **200** |
| `backend/formatos_texto.py` remoto | **contiene `_BLOQUES_XHTML`** (el arreglo) |
| Integridad | **5/5** ficheros remotos = paquete local |

Peticiones con `User-Agent: LDS-VERIFICACION-V3.24.1` (08/12/2026).

## 6. Prueba final (la hace el propietario)

Subir **el mismo EPUB** que dio el fallo: los párrafos deben ir en líneas
separadas, con el título del capítulo en la suya. Si se ve bien, el fallo está
cerrado.

Respaldo local: `backend/pruebas_formatos.py` **26/26** (4 nuevas, con EPUB
reales construidos en la prueba) y regresión completa en verde: hojas 30 ·
regresión 90 · correo 161+59 · calidad 80+36 · i18n 70 · novedades 130 ·
escritor 66/84 b2 84 b5 96 · manual 21 · literario 70 · consolidación 70 ·
sitemap 0 fallos. La suite se ejecutó además sobre el `formatos_texto.py`
**exacto del paquete**, en un árbol aparte.

## 7. Reversión (si hiciera)

Subir `versiones/paquete_v3.24.0-20261126/backend/formatos_texto.py` a
`/LibraryDS-OuiHeberg/backend/formatos_texto.py`, devolver los tres ficheros de
`versiones/backup-pre-despliegue-v3.24.1-20261208/` y **un reinicio**. No hace
falta reinstalar nada.