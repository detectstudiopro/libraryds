# REGISTRO DE DESPLIEGUE — Misión `SEO-MANUAL-PUBLICO-001` (solo frontal)

**Fecha:** 21 de noviembre de 2026 · **Servicio:** OuiHeberg #75382
(`gm59-mrs.ouiheberg.com`, SFTP 2022) · **Autorización:** expresa del propietario
en la conversación, **limitada a los tres ficheros del frontal** modificados.

## 1. Contenido (tres ficheros, ningún fichero de backend)

| Fichero local | Ruta remota | Bytes | SHA-256 (local = remoto) |
|---|---|---|---|
| `frontend/manual/index.html` | `/LibraryDS-OuiHeberg/frontend/manual/index.html` | 37.000 | `8c3fb33d9ae719f395ca873d8fe40db1f4fccad4434c3fb74f0f25bb56491896` |
| `frontend/index.html` | `/LibraryDS-OuiHeberg/frontend/index.html` | 91.741 | `8b87ced925e7621e45a31c0460e88c61dc0e672e4a8a854635e86f98eff26728` |
| `frontend/style.css` | `/LibraryDS-OuiHeberg/frontend/style.css` | 126.608 | `306321f316d7f986d3483436210d523b9b58e3120cd8cbb8b19abaa54eac5fea` |

Orden de subida: de menor a mayor tamaño (el método se valida pronto).
`version.txt` **no se ha subido** (ver §5). Nada más se ha tocado en el servidor.

## 2. Estado previo comprobado

- `/health` → `{"status":"ok","version":"3.20.21"}` antes y después.
- `/manual/index.html` medía 19.074 B (= el fichero anterior exacto).
- `/style.css` medía 126.429 B, que es el fichero anterior exacto: la diferencia de
  179 B son las líneas añadidas en esta misión.

## 3. Copia de seguridad previa

`versiones/SEO-MANUAL-PUBLICO-001/backup_remoto_pre_v3.20.22/`
Descarga íntegra por SFTP de los tres ficheros remotos antes de escribir nada, con
`MANIFIESTO-SHA256.txt`. **Verificada dos veces**: los SHA-256 descargados coinciden
con los de los ficheros previos locales (producción estaba exactamente en el estado
anterior), así que la reversión es real y comprobada.

```
3cdd0890582c653e767db18a976ec7170e686b34d90c5a4da34a1f7b340c4d34  frontend/index.html   (antiguo)
9d71a57933ef029e16c5265164f736428907d36bc9f4f81f025127df34e  frontend/manual/index.html (antiguo)
90b22bd8ea9f9739a0da8835b0a916ce45601622b7c244232aafa51e8a32afcc  frontend/style.css     (antiguo)
```

## 4. Incidencias

- El `ls -l` posterior a cada `put` no se supo interpretar por el guion de
  comprobación (la expresión regular esperaba otro formato de columna), por lo que
  la comparación de tamaño quedó vacía. **No afectó a la transferencia**: la
  verificación real se hizo por descarga de vuelta y **SHA-256 idéntico en los tres
  ficheros**, que es la comprobación que manda en este servidor (no ofrece hash
  remoto). Queda anotado para no repetir el patrón.

## 5. `version.txt`: por qué no se subió

No era necesario y habría falseado la versión:
- El servidor lee `backend/version.txt`/`version.txt` **en cada petición**
  (`_version()`), así que subirlo habría hecho declarar `3.20.22` a un proceso
  Gunicorn que sigue ejecutando el código de **3.20.21** — exactamente el «estado
  híbrido» que el procedimiento de OuiHeberg advierte.
- Los estáticos se sirven con `Cache-Control: no-cache` (medido antes de subir), así
  que los navegadores revalidan y descargan el contenido nuevo sin necesidad de
  cambiar el sello `?v=` de los recursos.
Consecuencia deliberada y coherente: **`/health` sigue diciendo 3.20.21**, que es la
versión real del backend en ejecución. El cambio del frontal está activo.

## 6. Reinicio: no hizo falta

Los tres ficheros son del frontal y Flask los lee del disco en cada petición
(`static_folder=FRONTEND_DIR`). **No se ha reiniciado ni parado ningún servicio**,
no ha habido ventana de caída y no se ha tocado OuiPanel.

## 7. Comprobaciones desde sesión anónima (producción)

| Comprobación | Resultado |
|---|---|
| Portada accesible | **HTTP 200** (91.629 B servidos) |
| Enlace al manual visible | **Sí**: dos `<a href="manual/index.html">`; el del pie de página se ve sin sesión; `window.open` eliminado (0 coincidencias) |
| Manual accesible directamente | **HTTP 200** (37.000 B) |
| Contenido completo sin JavaScript | **15.839 caracteres** de texto real (antes 31) |
| Índice y enlaces internos | **20** enlaces `#cap-…`; al pulsar uno salta al capítulo (scroll medido) |
| Selector ES/CA/EN | ES ⇄ CA ⇄ EN sin recargar, con el índice de 20 entradas siempre |
| Buscador | «exportar» → 4 capítulos (9, 12, 14, 16) |
| Impresión | botón «Imprimir el manual» y `@media print` presentes |
| Escritorio | 1.413 × 830 px, capítulos completos |
| Móvil | 390 × 844 px emulado: columna única (350 px) e índice arriba |
| Consola del navegador | **cero errores** en portada y manual |
| Recursos del manual | los 4 SVG, el `.png` del icono y `dic_manual.js` → 200 todos |
| Consola/versión del backend | `/health` → **3.20.21** (coherente con el código en memoria); `version.txt` remoto intacto |
| Rutas privadas | `/api/admin/estado`, `/api/estado`, `/api/usuarios`, `/api/documentos`, `/admin` → **401 todas**; `/datos/` no expuesto (401) |
| `sitemap.xml` y `robots.txt` | **intactos**, no se han tocado en esta misión |

Capturas reales (producción, navegador):
`prod1_portada_enlace_manual.png`, `prod2_manual_contenido_escritorio.png`,
`prod3_manual_movil_390px.png` (en `versiones/SEO-MANUAL-PUBLICO-001/`).

## 8. Reversión

Con autorización, restaurar los tres ficheros desde la copia de seguridad con SFTP
(la copia conserva los SHA-256 de los ficheros que había en producción):

```bash
cd versiones/SEO-MANUAL-PUBLICO-001/backup_remoto_pre_v3.20.22
# por cada fichero, una sesión SFTP: cd /LibraryDS-OuiHeberg/frontend[ /manual] + put
```
Verificación: SHA-256 remoto = SHA-256 de la copia. No hace falta reinicio (frontal).