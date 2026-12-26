# REGISTRO DE DESPLIEGUE — LibraryDS v3.24.0 (EPUB, PPTX, ODP y ODT por párrafos)

**Fecha:** 8 de diciembre de 2026 · **Servicio:** OuiHeberg #75382 (`a31c7d6c`)
**Versión anterior:** v3.23.4 · **Versión desplegada:** **v3.24.0**
**Autorización:** expresa del propietario («Sí, desplegar»), tras revisar en el
navegador que producción efectivamente era LibraryDS y estaba en 3.23.4.
Petición de origen: encargo Filee («¿nos sirve este conversor?»), que se
descartó como componente y se convirtió en leer más formatos.

## 1. Ficheros transferidos (7, verificados por SHA-256 local = remoto)

| Fichero | Bytes | SHA-256 |
|---|---|---|
| `backend/app.py` | 338.545 | `d022e911e7927660…` |
| `backend/formatos_texto.py` (**nuevo**) | 13.012 | `736676befd4da906…` |
| `backend/pruebas_formatos.py` | 12.709 | `dcb86461a6b5773a…` |
| `backend/version.txt` | 7 | `bd55fa8916c0153c…` (3.24.0) |
| `frontend/index.html` | 91.794 | `473c1095ff75baec…` |
| `version.txt` | 7 | `bd55fa8916c0153c…` (3.24.0) |
| `CHANGELOG.md` | 131.410 | `fa89d2148aa5e3ac…` |

Método: SFTP, verificación por **descarga + comparación byte a byte** de cada
fichero tras subirlo. **7/7 correctos al primer intento.** El diff de
`app.py` contra producción es de **17 líneas**, todas de esta misión (rama
`.odt` por párrafos + ramas `.epub/.pptx/.odp`).

`formatos_texto.py` es obligatorio: sin él `app.py` no arranca (lo importa al
leer un documento). Los dos van juntos.

## 2. Copias de seguridad

- `versiones/backup-pre-despliegue-v3.24.0-20261208/`: los 4 ficheros reales de
  producción (v3.23.4) descargados **antes** de subir —reversión byte a byte—.
  SHA de `app.py` = `2912b1064e5653fd…`, el mismo que se subió el 26/11:
  producción estaba intacta.
- `versiones/paquete_v3.24.0-20261126/comparacion-produccion/`: referencia de la
  misma v3.23.4.

## 3. Reinicio — PENDIENTE, lo hace el propietario (30 segundos)

**Un solo reinicio en OuiPanel.** No es opcional: con `app.py` modificado, el
proceso Gunicorn mantiene el código anterior en memoria hasta entonces. Está
probado dos veces en esta casa: en v3.23.0 `POST /api/correo/baja/x` daba 405
antes del reinicio y 200 después; en v3.23.4 `robots.txt` seguía sirviendo el
`Disallow: /` hasta el reinicio.

`/health` ya dice 3.24.0 porque lee `version.txt` del disco; **eso no significa
que el código nuevo esté activo**.

## 4. Comprobaciones ejecutadas tras la subida (sin reinicio aún)

| Comprobación | Resultado |
|---|---|
| `/health` | **200 · `{"status":"ok","version":"3.24.0"}`** |
| Portada | **200** |
| `frontend/index.html` servido | **contiene `accept` con `.epub`** (y `.pptx`, `.odp`) |
| `robots.txt` | **200** |
| `sitemap.xml` | **200** |
| Ruta privada `/api/usuarios` | **401** |
| Integridad remota | **7/7** ficheros remotos = paquete local |

Peticiones con `User-Agent: LDS-VERIFICACION-V3.24.0` (08/12/2026).

## 5. Pendiente de comprobar por el propietario (tras el reinicio)

Prueba real, que es la que manda: iniciar sesión y subir **un documento de cada
formato** al panel de Documento.

1. Un `.odt` de siempre → el texto debe salir **en varias líneas** (por
   párrafos), no en una sola y sin los metadatos del documento.
2. Un `.epub`, un `.pptx` y un `.odp` reales → se leen (antes daban error de
   formato no soportado).
3. Un fichero renombrado (p. ej. un `.txt` llamado `.epub`) → mensaje claro,
   no un error 500.

Pruebas locales que respaldan esto: `backend/pruebas_formatos.py` **22/22** con
ficheros reales construidos en la propia prueba, y regresión completa en verde
(formatos 22 · hojas 30 · regresión 90 · correo 161+59 · calidad 80+36 · i18n 70
· novedades 130 · escritor 66/84/96 · manual 21 · literario 70 · consolidación 70
· sitemap 0 fallos). Además la suite se ejecutó **contra el `app.py` que se ha
subido**, sobre un árbol aparte, antes de autorizar el despliegue.

## 6. Nota de formato (por qué no se subió el `app.py` tal cual estaba en local)

El `app.py` local se había reformateado tras el despliegue de 3.23.4 (comillas
simples → dobles y líneas en blanco): 6.181 líneas de diff que eran **solo
estilo**. Se comprobó con el AST que ambos ficheros son el mismo programa, así
que se reconstruyó el `app.py` del paquete **sobre la copia de producción** y se
aplicó encima únicamente el cambio de esta misión. Local y servidor quedan ahora
byte a byte con el fichero desplegado.

## 7. Reversión (si hiciera)

Subir los 4 ficheros de `versiones/backup-pre-despliegue-v3.24.0-20261208/`
(mismo bucle SFTP + verificación), **borrar** `backend/formatos_texto.py` de
producción y **un solo reinicio**. No hace falta reinstalar nada: son ficheros
de la biblioteca estándar de Python.

## 8. Sobre el CHANGELOG

La línea «**No desplegado.** Producción sigue en v3.23.4.» del CHANGELOG se
dejó como se escribió el 26/11, igual que las cinco versiones anteriores: el
CHANGELOG es registro histórico y el estado real del despliegue vive en este
fichero y en `versiones/cola.json`.