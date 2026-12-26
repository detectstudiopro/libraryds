# REGISTRO DE DESPLIEGUE — LibraryDS v3.26.0 (el documento TAL COMO ES)

**Fecha:** 9 de diciembre de 2026 · **Servicio:** OuiHeberg #75382 (`a31c7d6c`)
**Versión anterior:** v3.25.1 · **Versión desplegada:** **v3.26.0**
**Autorización:** expresa del propietario («Sí, desplegar»), después de pedir
explícitamente qué autorización hacía falta. Misión: «que se muestre
EXACTAMENTE, no que se parezca» (DOCX/PDF/ODT con formato) + firma, dibujos e
imágenes.

## 1. Ficheros transferidos (20, verificados por SHA-256 local = remoto)

| Fichero | Bytes | SHA-256 |
|---|---|---|
| `backend/app.py` | 343.648 | `d8a631e2842b9a4c…` |
| `backend/maquetar.py` (**nuevo**) | 24.309 | `14fc130c16be79bf…` |
| `backend/pruebas_maquetar.py` (**nuevo**) | 16.700 | `8e4167073b0efe40…` |
| `backend/version.txt` | 7 | `2e11c6f2925af8d6…` (3.26.0) |
| `frontend/index.html` | 96.152 | `bbd0fec2ff509aba…` |
| `frontend/script.js` | 329.081 | `dd4980fe3336204c…` |
| `frontend/style.css` | 139.113 | `ddca6ef1a438bc22…` |
| `frontend/auth.js` | 111.499 | `957ed7440b0deeb5…` |
| `frontend/i18n.js` | 18.307 | `5cdae9ff1b5bf0d9…` |
| `frontend/visor-exacto.js` (**nuevo**) | 11.589 | `3f6b9055b48c71bc…` |
| `frontend/firma-dibujo.js` (**nuevo**) | 10.446 | `e325c12d8bbcb278…` |
| `frontend/idiomas/{es,ca,en}.json` | 82.548 / 81.878 / 78.211 | `f12df0c1…` / `2f6cc17f…` / `f148776c…` |
| `frontend/vendor/jszip.min.js` (**nuevo**, MIT) | 97.781 | `7f839b2d4688b845…` |
| `frontend/vendor/docx-preview.min.js` (**nuevo**, Apache-2.0) | 75.527 | `c4a133c65a112799…` |
| `frontend/vendor/signature_pad.min.js` (**nuevo**, MIT) | 16.219 | `396f2d34d0ac1abb…` |
| `frontend/vendor/atrament.min.js` (**nuevo**, MIT) | 7.327 | `c2ca052fa50fb9d2…` |
| `version.txt` | 7 | `2e11c6f2925af8d6…` (3.26.0) |
| `CHANGELOG.md` | 141.694 | `372fc03441e25ccb…` |

Método: SFTP + verificación por descarga y comparación byte a byte.
**20/20 al primer intento.** Paquete: `versiones/paquete_v3.26.0-20261209/`
(manifiesto SHA-256 verificado).

## 2. Copias de seguridad

`versiones/backup-pre-despliegue-v3.26.0-20261209/`: los 11 ficheros que ya
estaban en producción (v3.25.1), con su SHA. Reversión byte a byte.

## 3. Reinicio — IMPRESCINDIBLE, lo hace el propietario (30 segundos)

`backend/app.py` cambia (endpoint nuevo + lista de estáticos permitidos), así
que **sin reinicio**:

* `/api/documents/<id>/maqueta` → 404 (no existe en el proceso viejo);
* `/visor-exacto.js` y `/firma-dibujo.js` → 404 (la lista de permitidos que
  filtra ficheros del frontal está en memoria del proceso viejo).

Es decir: la app sigue funcionando, pero la vista Original y los botones de
Firma/Dibujo/Imagen no pintan nada hasta reiniciar. `/health` ya dice 3.26.0
porque lee `version.txt` del disco.

## 4. Lo que se estrenó

* **Vista Original** en el ribbon (junto a Documento, Libro, Páginas y
  Tipografía): el documento tal como es —PDF página a página con PDF.js, DOCX
  maquetado con docx-preview, ODT/ODP con su estilo real—. Los formatos sin
  visor (PPTX, XLSX, ODS, EPUB) lo dicen y ofrecen el original.
* **Exportación exacta**: mismo formato que el original → el fichero original
  byte a byte.
* **Firma, Dibujo e Imagen** en el panel Documento, insertados donde está el
  cursor.
* **Libro de verdad**: sangría, capitular, capítulos en página nueva a la
  derecha e índice navegable.

## 5. Comprobaciones ejecutadas tras la subida (antes del reinicio)

| Comprobación | Resultado |
|---|---|
| `/health` | **200 · `3.26.0`** |
| Portada | **200** |
| Combo de vistas servido | **opción `original` presente** |
| `vendor/jszip`, `docx-preview`, `signature_pad`, `atrament` | **200** los cuatro |
| `robots.txt` · `sitemap.xml` | **200** · **200** |
| Rutas privadas (`/api/usuarios`) | **401** |
| Integridad | **20/20** ficheros remotos = paquete local |
| `visor-exacto.js` · `firma-dibujo.js` | **404 hasta el reinicio** (esperado) |

Peticiones con `User-Agent: LDS-VERIFICACION-V3.26.0` (09/12/2026).

## 6. Lo verificado en el navegador real (antes de desplegar)

* DOCX de python-docpy: Georgia, `#a04000`, su página ✅
* ODT de odfpy: fuentes, color, centrado, capítulo como `h1` ✅
* PDF de nuestro exportador: una página 900×1272 con su folio ✅
* Fallos que solo se ven ahí y se corrigieron: faltaba **JSZip** (docx-preview
  revienta sin él), los dos ficheros nuevos **no estaban en la lista de
  estáticos permitidos** (404 en producción), y el PDF podía quedarse colgado
  (ahora tiene tiempo de espera y ofrece descargar el original).

## 7. Pendiente del propietario

1. **Reiniciar el servicio** en OuiPanel (30 s). Es el paso que activa todo.
2. Refresco fuerte (⌘⇧R) y: subir un **PDF**, un **DOCX** y un **ODT** reales →
   vista **Original**. Probar **Firma / Dibujo / Imagen**. Exportar en el mismo
   formato y comprobar que baja el original.
3. Si algo no se ve: **recargar dos veces** (el primer refresco pilla los
   ficheros nuevos).

## 8. Reversión

Subir los 11 ficheros de `versiones/backup-pre-despliegue-v3.26.0-20261209/`
(mismo bucle + SHA), **borrar** de producción `backend/maquetar.py`,
`backend/pruebas_maquetar.py`, `frontend/visor-exacto.js`,
`frontend/firma-dibujo.js` y los cuatro de `frontend/vendor/`, y **un solo
reinicio**. Nada que reinstalar.