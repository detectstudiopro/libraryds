# Rediseño de la pantalla de acceso e identidad visual — v3.7.0

**Estado: DESPLEGADO Y VALIDADO EN PRODUCCIÓN el 9 nov 2026 (v3.7.0).**
Transferencia: 9 de 9 ficheros verificados por MD5. No hizo falta reiniciar:
los ficheros del frontal se sirven desde disco en cada petición.

## 1. Qué se ha cambiado

| Fichero | Cambio |
|---|---|
| `frontend/auth.js` | Pantalla de acceso reconstruida a dos zonas; controles nuevos (mostrar/ocultar contraseña, recordar sesión); fallos corregidos; mensajes traducidos |
| `frontend/style.css` | Nuevo sistema visual del acceso (+11.850 bytes, todo con prefijo `.lds-login-`) |
| `frontend/index.html` | Favicon propio, `theme-color` de LibraryDS, versión de los recursos a 3.7.0 |
| `frontend/favicon.ico` | **Nuevo** · 8.452 bytes · 16, 32 y 48 px en un solo fichero |
| `frontend/manifest.webmanifest` | Colores de LibraryDS (#3e2723) en lugar del azulado #10151b |
| `frontend/idiomas/{es,ca,en}.json` | +32 cadenas cada uno (725 en total, las mismas en los tres) |
| `version.txt`, `backend/version.txt` | 3.6.0 → **3.7.0** |

## 2. La pantalla de acceso

### Escritorio (dos zonas)

```
┌────────────────────────── tarjeta (máx. 1000 px) ──────────────────────────┐
│                                    [selector de idioma]                    │
├───────────────────────────────────────┬─────────────────────────────────────┤
│ IZQUIERDA · ACCESO                    │ DERECHA · REGISTRO Y ACTIVACIÓN     │
│  [logo] LibraryDS                     │ Prueba gratuita de 7 días           │
│         Análisis literario y editorial│  correo  [Enviarme un código]       │
│                                       │  código  [Verificar y entrar]       │
│ Usuario                              │  [Enviar otro código]               │
│ Contraseña  [👁]                      │ [Entrar como Free]                  │
│ ☑ Recordar sesión  ¿He olvidado…?    │ ─ o ─                                │
│ [Entrar]                              │ Clave Pro [........] [Activar Pro]  │
│   · vistas de recuperar / reset      │   (aviso: escribe también usuario…) │
│   · Google / Apple (si hay)          │                                     │
└───────────────────────────────────────┴─────────────────────────────────────┘
```

### Móvil (≤860 px)

Una sola columna, en el orden natural: identidad y acceso primero, registro y
activación después. Objetivos táctiles de 44 px o más, texto de 16 px en los
campos (así Safari para iPhone no amplía la página al enfocar) y respeto de las
áreas seguras (`env(safe-area-inset-*)`).

## 3. Fallos encontrados y corregidos

| # | Fallo | Causa raíz | Corrección |
|---|---|---|---|
| 1 | **El encabezado y el logo se recortaban** (y los botones de abajo quedaban inalcanzables) en la pantalla de acceso | El contenedor usaba `display:flex; align-items:center` sin desplazamiento: cuando la tarjeta medía más que la ventana, el recorte caía por arriba y por abajo y no había forma de llegar | `margin:auto` en la tarjeta + `overflow-y:auto` en el fondo + `padding` con áreas seguras. Ahora se desplaza en lugar de recortarse |
| 2 | El logo podía deformarse | Sin `object-fit` ni proporción fija | Tamaño fijo, proporción 1:1 (el icono es cuadrado, 180×180) y `object-fit: contain` |
| 3 | «Entrar» provocaba **dos** peticiones de acceso | El `<form>` tenía registrado el evento `submit` dos veces | Se deja un solo registro |
| 4 | Pulsar Enter en «Usuario» **accedía** con la contraseña vacía | El `keydown` movía el foco y el navegador además enviaba el formulario | Se mantiene el movimiento de foco y se cancela el envío |
| 5 | La pantalla se veía en español aunque la interfaz estuviera en catalán o inglés | Se construía después de que i18n pintara el DOM y nadie la traducía | Se aplica el idioma activo al crear la pantalla |
| 6 | El favicon era el de Home Assistant | **`/favicon.ico` daba 404**: Safari y Chrome lo piden por su cuenta y, al no existir, se quedaban con el que tenían cacheado del dominio | `favicon.ico` propio (16/32/48) + PNG declarados + `?v=3.7.0` para forzar la recarga |
| 7 | El botón del ojo mostraba el texto `&#128073;` | Una entidad HTML escrita con `textContent` no se decodifica | Caracteres Unicode directos: 👁 / 🙈 |
| 8 | Mensajes del acceso fijos en español dentro de una interfaz multilingüe | Literales en los manejadores | 40+ mensajes pasados a `T("clave")` con traducción a los tres idiomas |

## 4. Identidad visual

Marrón, crema y dorado, con la tipografía de la aplicación (Libre Baskerville):

- Fondo crema con dos degradados discretos (oro y marrón) sobre `--marfil`.
- Tarjeta con esquinas redondeadas (14–20 px) y sombra suave.
- Zona izquierda en degradado marrón (identidad) sobre fondo crema en la derecha.
- Botón principal en degradado marrón; botones secundarios en crema con borde dorado.
- Todo con las variables que ya existen en `:root` de `style.css`.
- **No** se usa la identidad morada y azul de SkateDS.

## 5. Pruebas realizadas (entorno local, puerto 5002)

| Prueba | Resultado |
|---|---|
| Baterías backend | regresión 90/0 · consolidación 69/0 · i18n 70/0 · i18n_backend 6/0 · OCR backend 18/0 · free trial 36/0 · auth/oauth 95/0 |
| Frontal (node) | `pruebas_ocr.js` 34/0 |
| JSON de idiomas | Los tres ficheros, **las mismas 725 claves** |
| Avisos de consola del navegador | **Ninguno** (se detectó y corrigió el `ReferenceError: VERSION`) |
| Escritorio (dos zonas forzadas) | Columnas 387×573 iguales, nada fuera de la tarjeta |
| Móvil (ventana real de 840 px) | Una columna, tarjeta desplazable, logo 67×67 íntegro |
| Logo | 180×180 de origen → 67×67 al pintar, proporción 1:1, `object-fit: contain`, cargado |
| Mostrar/ocultar contraseña | 👁 ↔ 🙈, `aria-pressed` y título cambian |
| Recordar sesión | Guarda el usuario y lo recupera al recargar |
| Acceso real | `adminlocal` entra y la aplicación se muestra |
| Cambio de idioma en el acceso | es → ca → en correctos, también al recargar |
| Favicon | `/favicon.ico` → HTTP 200, `image/x-icon`, 3 imágenes (16/32/48) |
| Versión servida | 3.7.0 |

## 6. Copias de seguridad

`/Users/albertruiz/LibraryDS/COPIA-ANTES-REDISENO-LOGIN-20261109-025305/`
(372 KB · `auth.js`, `style.css`, `index.html`, `manifest.webmanifest`,
`idiomas/{es,ca,en}.json`, `img/icono-180.png`, `img/icono-32.png`,
`version.txt`, `backend/version.txt`)

También sigue en pie la copia FULL de OuiPanel
`LibraryDS-v3.0.8-ANTES-v3.6.0-20261108`.

## 7. Despliegue (realizado)

Ficheros a subir a `/LibraryDS-OuiHeberg/`, todos ya sincronizados en
`/Users/albertruiz/LibraryDS-OuiHeberg/`:

```
frontend/auth.js            frontend/favicon.ico      backend/version.txt
frontend/style.css          frontend/idiomas/es.json  version.txt
frontend/index.html         frontend/idiomas/ca.json
frontend/manifest.webmanifest  frontend/idiomas/en.json
```

Realizado el 9 nov 2026: los 9 ficheros se subieron por SFTP con verificación
MD5 (`/tmp/lds_desplegar_v370.sh`) y quedaron activos sin necesidad de
reiniciar, porque los ficheros del frontal se leen de disco en cada petición.
No hubo que reinstalar dependencias: este cambio no añade ninguna.

### Reversión

Restaurar los ficheros de
`COPIA-ANTES-REDISENO-LOGIN-20261109-025305/` y Reiniciar. O usar la copia FULL
de OuiPanel para volver al estado anterior completo.

## 8. Limpieza de PDF de prueba en producción (apartado 2, realizado)

Se identificaron **8 ficheros**, se comprobó por **MD5** que son idénticos a los
PDF de prueba de la validación OCR, se comprobó que no los referencia ninguna
sesión, usuario ni registro de `/datos/`, y se eliminaron:

```
6f6853ed40f0_pdf_normal.pdf      b25efa44230a_pdf_escaneado.pdf
bf430e142649_pdf_normal.pdf      481200b52828_pdf_escaneado.pdf
cbd069c22864_pdf_normal.pdf      5550319d3c6c_pdf_escaneado.pdf
eb71fe435007_pdf_mixto.pdf       682af35d921e_pdf_escaneado.pdf
```

**Conservado** (no es de esta validación, del 8 de noviembre a las 00:47):
`a4c127b4e959_lds_tess_probe.png` (6.401 bytes).

`usuarios.json`, `config_ia.json`, `eventos_seguridad.json` y el resto de
`/datos/` quedaron intactos.
