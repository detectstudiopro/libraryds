# REGISTRO DE DESPLIEGUE — LibraryDS v3.27.0 (cuadrícula para hojas + PDF más rápido)

**Fecha:** 16 de diciembre de 2026 · **Servicio:** OuiHeberg #75382 (`a31c7d6c`), SFTP 2022 (`gm59-mrs.ouiheberg.com`)
**Versión anterior:** v3.26.6 · **Versión desplegada:** **v3.27.0** (Fases 1 + 2 inspiradas en «Mceld» y «Mpdf» de MSoft)
**Autorización:** expresa del propietario («vamos con el despliegue de 1 y 2»).

## 1. Ficheros transferidos (11, verificados byte a byte por SHA-256 remoto == paquete)

| Fichero | Ruta remota | SHA-256 (remoto == paquete) |
|---|---|---|
| `backend/app.py` | `/LibraryDS-OuiHeberg/backend/app.py` | `8d1669f5…` ✅ |
| `backend/hojas.py` | `/LibraryDS-OuiHeberg/backend/hojas.py` | `3953d330…` ✅ |
| `backend/version.txt` | `/LibraryDS-OuiHeberg/backend/version.txt` | `408b02e4…` ✅ |
| `frontend/visor-exacto.js` | `…/frontend/visor-exacto.js` | `aa253b3b…` ✅ |
| `frontend/script.js` | `…/frontend/script.js` | `48671013…` ✅ |
| `frontend/style.css` | `…/frontend/style.css` | `ca55f4cf…` ✅ |
| `frontend/idiomas/es.json` | `…/frontend/idiomas/es.json` | `2dd17621…` ✅ |
| `frontend/idiomas/ca.json` | `…/frontend/idiomas/ca.json` | `c81f9f48…` ✅ |
| `frontend/idiomas/en.json` | `…/frontend/idiomas/en.json` | `ecbf33fc…` ✅ |
| `version.txt` (raíz) | `/LibraryDS-OuiHeberg/version.txt` | `408b02e4…` ✅ |
| `CHANGELOG.md` | `/LibraryDS-OuiHeberg/CHANGELOG.md` | `4d639fd3…` ✅ |

Descargas de vuelta → `find/shasum` sobre los 11 ficheros remotos: **coincidencia total** con el
`MANIFIESTO-SHA256.txt` del paquete (`versiones/paquete_v3.27.0-20261216/`).

No se tocó `index.html` (no cambió): el servidor sustituye `{{LDS_VERSION}}` por el `version.txt`
al servir, así que subir `version.txt` a 3.27.0 ya fuerza `?v=3.27.0` en CSS, JS e idiomas.

## 2. Copia de seguridad previa (cancelación)

`versiones/respaldo-remoto-pre-v3.27.0/` — los **11 ficheros remotos tal y como estaban en 3.26.6**
descargados íntegros antes de escribir nada, con tamaños idénticos al `ls` remoto y su SHA-256
en `SHA256-remoto-antes.txt`. Para volver atrás: subir estos 11 ficheros y reiniciar.

Además, copias locales del estado anterior: `versiones/respaldo-pre-tablas-20261216-0842/` y
`versiones/respaldo-pre-pdfium-20261216-0936/`.

## 3. Lo que cambia (coste 0, sin dependencias nuevas)

1. **Fase 1 · Vista de cuadrícula para hojas (XLSX/ODS/CSV), inspirada en «Mceld»**: nuevo
   endpoint `GET /api/documents/<id>/tabla` que devuelve cada hoja como `{nombre, filas:[[celda…]]}`
   con el **mismo motor stdlib** de `hojas.py` (sin dependencias, sin tocar el archivo). El visor
   «Original» pinta una `<table>` por hoja. Claves i18n nuevas `visor_hojas` / `visor_vacio`.
2. **Fase 2 · Extracción de PDF más rápida, inspirada en «Mpdf»**: el PDF se lee con **pypdfium2**
   (nativo, ya instalado para el OCR) en vez de pypdf (Python puro). Medido en un PDF de 300
   páginas: **24,5 s → 13,9 s (≈1,76×)** con el mismo texto. Se conserva la página-a-página
   (`texto_paginas`: lo necesitan el OCR y `_coser_letras`); si falta pypdfium2 se cae a pypdf.
   `paginas_archivo` también prefiere pypdfium2.
3. El archivo subido por el usuario **nunca** se modifica.

## 4. REINICIO — IMPRESCINDIBLE, lo hace el propietario

`wsgi.py` sirve `backend/app.py` con **gunicorn `--workers 1`** (estado en memoria).
`backend/app.py` y `backend/hojas.py` cambian: **sin reiniciar el contenedor en OuiPanel, el nuevo
código no entra en memoria**. El frontal (CSS/JS/JSON) ya se sirve nuevo porque es estático.

## 5. Verificado antes del reinicio

| Comprobación | Resultado |
|---|---|
| Subida 11/11 | SHA-256 remoto == paquete, byte a byte |
| `/health` | 200 · `version:3.27.0` (lee `version.txt` en vivo) |
| `index.html` servido | contiene `?v=3.27.0` (cache-buster automático) |
| `idiomas/es.json` por HTTP | 200 · JSON válido · `visor_hojas` + `visor_vacio` presentes |
| Local (antes de subir) | hojas 40 · formatos 30 · regresión 90 · i18n 70 · maquetar 30 · frontal 781 ✔ |

## 6. Tras el reinicio — VERIFICADO EN PRODUCCIÓN (16/12/2026, sesión de invitado real)

Reinicio del contenedor hecho por el propietario. Comprobado de extremo a extremo
con una sesión de invitado real (`POST /api/auth/invitado`):

| Comprobación | Resultado |
|---|---|
| `/health` | 200 · 3.27.0 |
| `POST /api/auth/invitado` | 200 · sesión `free` creada |
| Subir `.csv` (fila con coma interna: `"capital, grande"`) | `POST /api/documents/upload` → 200 con `id` |
| `GET /api/documents/<id>/tabla` | **200** · `{formato:'CSV', hojas:[{nombre:'Hoja 1', filas:[[…3 filas…]]}]}` · **la coma interna de la celda se conserva** ✅ |
| Subir `.pdf` de 3 páginas con capa de texto | 200 con `id` |
| `GET /api/documents/<id>/text` | **200** · texto correcto · **las 3 páginas extraídas** (18 líneas = 6×3) · estructura por página intacta (base del OCR) ✅ |

Conclusión: el código 3.27.0 **corre en producción**; la cuadrícula de hojas y la
extracción de PDF con pypdfium2 funcionan con datos reales.

**Estado:** ✅ DESPLEGADO, REINICIADO Y VERIFICADO EN PRODUCCIÓN (v3.27.0).