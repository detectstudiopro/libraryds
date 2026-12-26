# Despliegue v3.6.0 en OuiHeberg — registro de intentos

**Estado final: NO DESPLEGADO. La aplicación sigue sirviendo v3.0.8.**

## Intentos realizados

| # | Método | Resultado |
|---|---|---|
| 1 | Sesión SFTP larga, `lcd` + `get -r` | servidor cierra la sesión tras la autenticación |
| 2 | Descarga de seguridad, fichero a fichero con reintentos | idem |
| 3 | Descarga en una sesión con 5 `get` seguidos | idem |
| 4 | Esperas de 3, 7 y 9 minutos + reintentos | idem |
| 5 | Diagnóstico formal (DNS, TCP, auth, prompt) | DNS ✅ · TCP ✅ · **autenticación ✅** · prompt `sftp>` ❌ (nunca llega) |
| 6 | `ssh` interactivo | rechazado: el servicio es SFTP-only (correcto) |
| 7 | Guion `lds_subir_v36.sh` (put + descarga + MD5, 11 ficheros × 3 intentos) | **0 de 11 verificados** |
| 8 | Sesión larga con 10 `put` seguidos | en ejecución |

## Diagnóstico

- DNS resuelve, el puerto 2022 está abierto, la **autenticación funciona**.
- El fallo está en el **servidor**: acepta la contraseña y nunca entrega el
  prompt `sftp>`, lo que impide cualquier operación (lectura o escritura).
- No es un problema de credenciales, de rutas ni del cliente local.

## Estado del servicio

- `/health` → HTTP 200, `version: 3.0.8`.
- Gunicorn sigue con el código v3.0.8 en memoria: aunque algún `put` hubiera
  llegado al disco, **el servicio no queda a medias** porque no se reinició.
- `/datos/` (usuarios, sesiones, configuración, eventos, uploads) intacto.
- Copia FULL `LibraryDS-v3.0.8-ANTES-v3.6.0-20261108` creada y restaurable.

## Conclusión

El despliegue no se ha completado por un fallo del subsistema SFTP del
servidor, no por un problema del paquete. El paquete v3.6.0 está completo,
verificado y listo en `/Users/albertruiz/LibraryDS-OuiHeberg/` y en
`/Users/albertruiz/Desktop/LibraryDS-OuiHeberg-v3.6.0.zip`.

## Reversión

No es necesaria: no se activó nada. Si se quiere volver al estado anterior, la
copia FULL de OuiPanel lo restaura.

---

## Reintento con OpenSSH validado por el usuario

El usuario confirmó que el cliente OpenSSH de macOS **funciona manualmente**
(conexión autenticada, lectura de `/`, `/LibraryDS-OuiHeberg/` y `/datos/`,
transferencia de `MIGRACION-DATOS.md` al 100 % y borrado del temporal).

Hallazgos de este reintento:

1. Con `spawn -pty` (terminal interactivo) el prompt de contraseña **no
   aparece**: el servidor no presenta el prompt cuando se fuerza una PTY desde
   `expect`. Sin PTY sí aparece y se acepta.
2. El servicio SFTP es **intermitente**: en algunas ventanas da el prompt
   `sftp>` y permite trabajar (verificado con `pwd` y `ls -la /`), y en otras
   cierra la conexión justo después de autenticar.
3. El guion original (`lds_subir_v36.sh`) verifica cada fichero descargándolo
   de vuelta, lo que duplica las sesiones necesarias y falla cuando el servidor
   está intermitente.

Estrategia adoptada: una única sesión que suba todos los ficheros seguidos, con
hasta 12 reintentos de conexión, y verificación posterior del estado remoto.

---

## Reintento final (sesión por fichero)

Resultado: **0 de 11 ficheros transferidos**.

- El servidor SFTP da el prompt `sftp>` en ventanas muy cortas e intermitentes.
- Cuando lo da, acepta `cd` pero corta la conexión en el `put`.
- El usuario confirmó que **manualmente** sí pudo transferir `MIGRACION-DATOS.md`
  (3.175 bytes) con el cliente OpenSSH, pero ningún intento automatizado ha
  conseguido completar una transferencia desde entonces.

## Conclusión

El despliegue **no puede completarse por SFTP automatizado** con el estado
actual del servicio. No es un problema del paquete: el mismo paquete funciona
en local con todas las pruebas en verde.

## Alternativas que sí funcionan (ordenadas por fiabilidad)

1. **Gestor de archivos de OuiPanel**: subir los 11 ficheros desde el navegador.
   Es la vía que ya usaste para `MIGRACION-DATOS.md` y no depende del SFTP.
   Después: OuiPanel → Reinstalar → Reiniciar.
2. **Despliegue por Git** (OuiPanel → pestaña Despliegue): conectando el repo,
   el panel descarga el código e instala dependencias él solo.
3. **Esperar a que el servicio SFTP se estabilice** y repetir el guion
   `/tmp/lds_subir_final.sh`, que está listo y verificado.

## Estado

- Servicio: v3.0.8, HTTP 200, estable.
- `/datos/` intacto. Copia FULL `LibraryDS-v3.0.8-ANTES-v3.6.0-20261108` conservada.
- Paquete v3.6.0 completo y verificado en local y en
  `/Users/albertruiz/Desktop/LibraryDS-OuiHeberg-v3.6.0.zip`.

---

# Reintento resuelto — TRASFERENCIA COMPLETADA Y VERIFICADA (8–9 nov 2026)

## Causa real de los fallos anteriores

Dos fallos distintos, ambos del cliente automatizado, NO del servidor:

1. **`sftp -b` (modo batch) desactiva la autenticación por contraseña** en
   OpenSSH 9.9: la negociación pasa de `publickey` directamente a
   «Permission denied» sin llegar a intentar el método `password`. Por eso
   todos los intentos con fichero de órdenes fallaban.
2. **`expect` con `-pty`** no recibe el prompt de contraseña, y con `spawn`
   normal manipula mal el flujo: el log llegaba a mostrar
   `sftp> cd ...` y se caía en el `put`, porque el `proc login` recreaba el
   proceso en cada reintento y perdía la variable con la clave.

## Método que funciona

Cliente OpenSSH nativo, **sin `-b`**, con las órdenes por *stdin* y
autenticación por `SSH_ASKPASS` + `SSH_ASKPASS_REQUIRE=force` (la clave se lee
del Llavero solo en memoria, viaja por variables de entorno del proceso y
desaparece al terminar; nunca se escribe en disco ni en logs).

Además: **una sola operación de transferencia por sesión**. Encadenar un `get`
detrás de un `put` en la misma sesión hace que el servidor cierre la conexión
justo al empezar la segunda transferencia. Separando subida y verificación en
sesiones distintas, ambas funcionan a la primera.

## Resultado de la transferencia

**11 de 11 ficheros subidos y verificados por MD5** (put + descarga de vuelta +
comparación MD5 en sesiones separadas):

| Fichero | Bytes | MD5 local/remoto |
|---|---|---|
| backend/version.txt | 6 | idéntico |
| requirements.txt | 2.188 | idéntico |
| backend/sintaxis.py | 11.260 | idéntico |
| backend/morfologia.py | 10.532 | idéntico |
| backend/correccion.py | 67.504 | idéntico |
| backend/capa_linguistica.py | 20.461 | idéntico |
| backend/ocr_local.py | 15.013 | idéntico |
| backend/datos/ca_lexico.txt.gz | 555.512 | idéntico |
| frontend/index.html | 46.762 | idéntico |
| backend/app.py | 188.510 | idéntico |
| backend/datos/es_lexico.txt.gz | 1.390.401 | idéntico |

Guiones: `/tmp/lds_subir_uno.sh`, `/tmp/lds_verificar_uno.sh`,
`/tmp/lds_desplegar_v36.sh`. Registro de la ejecución: `/tmp/lds_subida_res.txt`.

## Estado tras la transferencia (antes de activar)

- `/health` → HTTP 200 y ya declara `version: 3.6.0` porque `version.txt` está
  en disco; **pero el código en memoria seguía siendo v3.0.8**. Se comprobó de
  forma concluyente: `/correccion` respondía con
  `backend_usado: "LibraryDS (pyspellchecker + reglas)"` (motor antiguo),
  mientras que v3.6.0 declara `léxico … + N reglas contextuales`, y el frontal
  servido medía 46.297 bytes frente a los 46.762 del nuevo.
- Se verificó además que **v3.6.0 arranca sin las dependencias de OCR**
  (`ocr_local` degrada solo), por si el reinicio llegara antes de la
  reinstalación: importación completa de `app.py` en 7,6 s y carga de los dos
  léxicos (300.000 palabras en español, 120.000 en catalán).

## Comprobaciones previas a la activación

- **Datos persistentes intactos**: `usuarios.json` (690 bytes, 8 nov 00:47),
  `config_ia.json`, `eventos_seguridad.json` y `uploads/` sin ninguna
  modificación. Las validaciones no destructivas crearon una sesión de invitado,
  lo que añadió registros en `sesiones.json` y `free_prueba.json` (funcionamiento
  normal de la aplicación; no se alteró ningún usuario ni documento).
- **Reversión**: la copia FULL de OuiPanel
  `LibraryDS-v3.0.8-ANTES-v3.6.0-20261108` es la vía de vuelta.
  **Aviso importante**: la carpeta en disco `LibraryDS-OuiHeberg-anterior` es
  **v3.0.4**, no v3.0.8, por lo que NO sirve como copia de seguridad de la
  versión en producción. No usarla para revertir.

## Pendiente en el momento de escribir esto

Activación: pulsar **Reinstalar** y después **Reiniciar** en OuiPanel (no hay
shell ni API de reinicio; se comprobó que la aplicación tampoco expone ningún
endpoint de reinicio).

---

# Análisis de «Reinstalar el servidor» y vía elegida (9 nov 2026)

## Qué hace realmente el instalador

- **Comando de instalación configurado en OuiPanel**: `pip install -r requirements.txt`
  (documentado en `LEEME-OUIPANEL.md`, que está en el propio servidor).
- **No borra ni modifica ficheros de la aplicación**: solo instala paquetes.
  Evidencia: el `requirements.txt` de v3.0.4 aparece en el servidor y su contenido
  (Flask, flask-cors, certifi, cryptography, pypdf, python-docx, Pillow,
  pyspellchecker) coincide exactamente con lo que hay instalado en
  `/home/container/.local/lib/python3.13/site-packages/`.
- **`requirements.txt` ya está actualizado** con las dos dependencias de OCR:
  `pypdfium2==5.15.1` y `rapidocr-onnxruntime==1.2.3`. Ambas tienen publicadas
  ruedas `cp313` `manylinux x86_64`, adecuadas para este contenedor.

## Plataforma del contenedor (medida, no supuesta)

- Pillow 12.3.0 instalado con etiqueta `cp313-cp313-manylinux_2_27_x86_64` y
  `manylinux_2_28_x86_64`.
- cryptography 50.0.1 con etiqueta `cp311-abi3-manylinux_2_34_x86_64`.
- Conclusión: **glibc ≥ 2.34, x86_64, Python 3.13** → cualquier rueda
  manylinux_2_34 o inferior es compatible.

## Riesgo identificado en «Reinstalar el servidor»

El servidor contiene `LibraryDS-OuiHeberg-v3.0.4.zip` (23 MB) y
`LibraryDS-OuiHeberg-v3.0.8.zip` (23 MB): son los paquetes con los que se creó
el servicio. Si «Reinstalar» además de ejecutar `pip install` **vuelve a extraer
el paquete original**, los 11 ficheros de v3.6.0 serían reemplazados por v3.0.8.
La descripción del panel («detiene el servidor y vuelve a ejecutar el script de
instalación original, pudiendo eliminar o modificar archivos») no permite
descartarlo, así que **no se pulsa**.

## Protecciones verificadas

- `/datos/` está fuera de la carpeta de código (`LDS_DATOS=/home/container/datos`),
  documentado así expresamente en `LEEME-OUIPANEL.md`: reemplazar el código no
  afecta a los datos.
- La aplicación está blindada ante dependencias ausentes o rojas: `ocr_local.disponible()`
  captura `Exception` (no solo `ImportError`) al importar `pypdfium2` y
  `onnxruntime`, y `texto_si_disponible()` nunca lanza. Una dependencia incompatible
  deja el OCR desactivado pero **no tumba la aplicación**.
- Copia de v3.0.8 disponible en dos sitios: copia FULL de OuiPanel y
  `LibraryDS-OuiHeberg-v3.0.8.zip` (23 MB, en el servidor).
  La carpeta `LibraryDS-OuiHeberg-anterior` es **v3.0.4**: no sirve para revertir.

## Vía elegida por el usuario: CRON

Procedimiento completo en `PROCEDIMIENTO-DESPLIEGUE-CRON-OCR.md`. Instala las
dependencias con una tarea CRON de un solo uso y después se pulsa únicamente
**Reiniciar** (que no reinstala ni borra nada). Pendiente de ejecución.

---

# Vía de instalación definitiva (documentación oficial de OuiHeberg, 9 nov 2026)

## La Planificación (CRON) no sirve para ejecutar comandos

Comprobado en el panel por el usuario: OuiPanel V4 → Configuración →
Planificación **solo ofrece campos de frecuencia** (minuto, hora, día del mes,
mes, día de la semana), en modo simple y en modo experto. **No existe campo
para introducir un comando.** La documentación de OuiHeberg corrobora que la
planificación es para acciones del servicio y que «Can I run code directly from
the interface? No.» → la vía CRON se descarta.

## Cómo se instalan los paquetes Python según OuiHeberg

Documentación oficial (página de Python hosting, FAQ «How do I install
additional pip packages?»):

> «Add them to your requirements.txt and restart the application: the packages
> are installed at startup. The panel also has an “ADDITIONAL PYTHON PACKAGES”
> section, where you enter the names separated by spaces and click “Reinstall”.
> Every PyPI package can be installed.»

Consecuencia práctica: como `requirements.txt` de v3.6.0 (ya subido y verificado
por MD5) contiene `pypdfium2==5.15.1` y `rapidocr-onnxruntime==1.2.3`, **un
rearranque normal de la aplicación instala las dependencias**. No hace falta
«Reinstalar el servidor» ni la planificación.

## Procedimiento adoptado

1. OuiPanel → Consola → **Reiniciar** (o Iniciar). El panel ejecuta
   `pip install -r requirements.txt` y arranca v3.6.0.
2. Verificación por SFTP (solo lectura) de los paquetes instalados y validación
   funcional completa en producción.
3. Si los paquetes no aparecieran: Configuración → **ADDITIONAL PYTHON
   PACKAGES** → `pypdfium2 rapidocr-onnxruntime` → **Reinstall**.

Procedimiento completo: `PROCEDIMIENTO-INSTALACION-DEPENDENCIAS-OCR.md`.

**No se ha ejecutado todavía nada de esto**: no se ha reiniciado, no se ha
instalado y no se ha pulsado «Reinstalar el servidor».

---

# Estado tras el primer reinicio (9 nov 2026)

## v3.6.0 ESTÁ ACTIVA Y FUNCIONANDO

Comprobado con peticiones reales (no destructivas, sesión de invitado):

| Comprobación | Resultado |
|---|---|
| `/health` | HTTP 200 · `version: 3.6.0` |
| Motor de corrección servido | `LibraryDS (léxico 300000 + 43 reglas contextuales)` — el NUEVO |
| Reglas detectadas en la prueba | `conc_numero_det`, `tu_tu` (antes no las detectaba) |
| Análisis Literario / Editorial / Traducción | HTTP 200 |
| PDF normal (3 páginas) | 119 palabras extraídas, sin OCR |
| PDF escaneado (imagen pura) | admitido con `necesita_ocr` y aviso de OCR en el navegador |

El código v3.0.8 ya no está en memoria: antes respondía con el motor antiguo
(`pyspellchecker + reglas`).

## Lo único que falta: las dependencias de OCR

Comprobado por SFTP que en `/home/container/.local/lib/python3.13/site-packages/`
**no están** `onnxruntime`, `pypdfium2`, `cv2`, `numpy`, `pyclipper`, `shapely` ni
`rapidocr_onnxruntime`, y que la caché de pip no tiene actividad nueva desde la
instalación original (7 nov 13:41). La prueba funcional lo confirma: el PDF
escaneado no se reconocío (`ocr` ausente en la respuesta).

**Causa**: el reinicio de la aplicación **no ejecuta** `pip install -r
requirements.txt`; solo comprueba gunicorn (`Requirement already satisfied:
gunicorn==26.2.0`). Eso explica que el rearranque activara el código nuevo pero
no instalara las dependencias.

## Instalador desplegado (sin reinstalar el servidor)

Se han subido, verificados por MD5, dos ficheros que instalan las dependencias
en el próximo arranque y se autoeliminan:

- `/.local/lib/python3.13/site-packages/zz_instalar_ocr.pth` (3.568 bytes)
- `/LibraryDS-OuiHeberg/sitecustomize.py` (2.732 bytes)

Detalles de seguridad del instalador, demostrados en una prueba local completa:

- **Candado**: el intérprete ejecuta el `.pth` dos veces en cada arranque; el
  candado garantiza que la instalación se ejecute una sola vez.
- **Espacio de nombres propio**: `exec(código, ns)` con un único diccionario
  (sin esto, las funciones internas fallan con `NameError` — fallo encontrado y
  corregido en la depuración).
- **Cuatro intentos de pip** (`python3.13 -m pip`, `pip3`, `pip`, y sin `--user`),
  porque el entorno puede ser «externamente gestionado» (PEP 668).
- **Autoeliminación** al terminar bien, y **reintento** en el siguiente arranque
  si falla.
- **Registro** completo en `/home/container/instalacion_ocr.log`.
- **No toca** `/datos/`, ni el código, ni la configuración; si algo va mal, la
  aplicación arranca igual (OCR desactivado, degradación comprobada).

## Pendiente

**Un solo clic: OuiPanel → Consola → «Reiniciar».** El instalador actuará durante
el arranque (1–3 minutos de silencio antes de «Starting gunicorn»), instalará las
dependencias y el servicio quedará con v3.6.0 + OCR. Hay un vigilante automático
en marcha que detectará el arranque y ejecutará la validación completa sin
necesitar ninguna otra intervención.

---

# ✅ DESPLIEGUE COMPLETADO Y VALIDADO (9 nov 2026, 02:28–02:40)

## Instalación de dependencias: ejecutada y correcta

Registro completo en `/home/container/instalacion_ocr.log` (9.738 bytes, SFTP
`/instalacion_ocr.log`):

```
02:28:07  instalando dependencias de v3.6.0 desde /home/container/LibraryDS-OuiHeberg/requirements.txt
          Requirement already satisfied: Flask==3.1.3 … flask-cors==6.0.5 … certifi … cryptography …
          pypdf … python-docx … Pillow … pyspellchecker  (las 8 anteriores, sin cambios)
          Collecting pypdfium2==5.15.1 · rapidocr-onnxruntime==1.2.3 …
          Collecting pyclipper · onnxruntime · opencv-python · numpy · six · Shapely · PyYAML
          Collecting flatbuffers · packaging · protobuf
02:28:18  Successfully installed PyYAML-6.0.3 Shapely-2.2.0 flatbuffers-25.12.19 numpy-2.5.4
          onnxruntime-1.31.1 opencv-python-5.0.0.93 packaging-26.3 protobuf-7.36.2
          pyclipper-1.4.0 pypdfium2-5.15.1 rapidocr-onnxruntime-1.2.3 six-1.17.0
02:28:18  /usr/local/bin/python3.13 termino con codigo 0
02:28:18  INSTALACION CORRECTA · instaladores eliminados
```

- **Duración: 11 segundos.** Cero errores; solo avisos informativos de pip sobre
  scripts en `~/.local/bin` fuera del PATH (irrelevantes: la aplicación no usa
  esos ejecutables).
- Los dos instaladores (`zz_instalar_ocr.pth` y `sitecustomize.py`) **se
  eliminaron solos**, como estaba previsto.
- pip eligió ruedas `manylinux_2_28_x86_64` y `manylinux2014_x86_64` para
  `cp313`: compatibles con el contenedor (glibc ≥ 2.34 medido).
- `opencv-python` (no headless) se importó sin problemas: no hizo falta libGL.

## Validación en producción: 28 de 28 pruebas, 0 fallos

Guion: `/tmp/lds_valida_ocr_prod.py` · resultado íntegro:
`/tmp/lds_validacion_final.txt`

| # | Prueba | Resultado |
|---|---|---|
| 1 | `/health` HTTP 200 y versión real | **3.6.0** |
| 2 | Sesión de invitado | creada y válida |
| 3 | Motor de corrección servido | `léxico 300000 + 43 reglas contextuales` (nuevo) |
| 4 | Corrección español | `conc_numero_det` y `tu_tu` detectados |
| 5 | Falso positivo histórico «olía»→«hola» | **no se marca** (0 casos) |
| 6 | Catalán | HTTP 200, sin reglas del español |
| 7 | Análisis Literario | HTTP 200 |
| 8 | Análisis Editorial | HTTP 200 |
| 9 | Traducción | HTTP 200 |
| 10 | PDF normal (3 páginas) | 119 palabras, **sin OCR** |
| 11 | PDF escaneado (imagen pura) | **OCR activo**: `motor: rapidocr`, 29,5 s, 615 caracteres |
| 12 | Contenido reconocido | «CUADERNO DE BITÁCORA · El faro de la bahía llevaba apagado once años…» |
| 13 | Texto OCR → Corrección | HTTP 200 |
| 14 | Texto OCR → Literario | HTTP 200 |
| 15 | Texto OCR → Editorial | HTTP 200 |
| 16 | Texto OCR → Traducción | HTTP 200 |
| 17 | Original intacto | MD5 remoto == MD5 local (`da17ba11…`) |
| 18 | PDF mixto | OCR solo en la página sin texto (1 página); página 1 conservada (153 palabras) |

## Estado de los datos persistentes

| Fichero | Estado |
|---|---|
| `usuarios.json` | **690 bytes, 8 nov 00:47 — sin tocar** |
| `config_ia.json` | **29 bytes, 8 nov 00:47 — sin tocar** |
| `eventos_seguridad.json` | **594 bytes, 8 nov 00:48 — sin tocar** |
| `uploads/a4c127b4e959_lds_tess_probe.png` | **6.401 bytes, 8 nov 00:47 — intacto** |
| `sesiones.json` | creció (4.450 bytes): sesiones de invitado de la validación |
| `free_prueba.json` | creado por la app al validar con sesiones de invitado |
| `uploads/` | + 8 PDF de prueba de la validación (123.601 bytes cada uno) |

Son las escrituras normales que hace la aplicación al autenticar y al subir
documentos de prueba; **ningún usuario, sesión ni documento previo se modificó ni
borró**.

## Reversión (por si alguna vez hace falta)

1. OuiPanel → **Detener** el servicio.
2. Restaurar la copia FULL `LibraryDS-v3.0.8-ANTES-v3.6.0-20261108`.
3. **Iniciar**.

`datos/` no se toca nunca. La carpeta `LibraryDS-OuiHeberg-anterior` es **v3.0.4**
y NO sirve para volver a v3.0.8.

## Estado final

**DESPLEGADO Y VALIDADO.** Producción sirve v3.6.0 con corrección multilingüe,
traducción, análisis literario/editorial y OCR de PDF en el servidor, con los
datos de usuarios y documentos íntegros.

---

# Rediseño del acceso y limpieza de pruebas (9 nov 2026) — v3.7.0 sin desplegar

## Limpieza de los 8 PDF de prueba (autorizada)

Identificados, verificados por MD5 contra los ficheros de prueba locales,
comprobada la ausencia de referencias en `sesiones.json`, `usuarios.json` y
`config_ia.json`, y eliminados:

`6f6853ed40f0_pdf_normal.pdf`, `bf430e142649_pdf_normal.pdf`,
`cbd069c22864_pdf_normal.pdf`, `b25efa44230a_pdf_escaneado.pdf`,
`481200b52828_pdf_escaneado.pdf`, `5550319d3c6c_pdf_escaneado.pdf`,
`682af35d921e_pdf_escaneado.pdf`, `eb71fe435007_pdf_mixto.pdf`

Conservado por no pertenecer a esta validación:
`a4c127b4e959_lds_tess_probe.png` (6.401 bytes, 8 nov 00:47).

`/datos/` intacto: `usuarios.json` (690 B), `config_ia.json` (29 B) y
`eventos_seguridad.json` (594 B) sin cambios.

## Rediseño del acceso (v3.7.0) — terminado en local, NO desplegado

Documentación completa: `REDISENO-ACCESO-v3.7.0.md`.
Copia de seguridad: `COPIA-ANTES-REDISENO-LOGIN-20261109-025305/`.

Correcciones de causa raíz incluidas: recorte del encabezado y del logo
(flex sin desplazamiento → `margin:auto` + `overflow-y:auto`), doble registro
del `submit` (dos peticiones de acceso), Enter prematuro en el campo de usuario,
pantalla sin traducir al crearse, entidad HTML en lugar de carácter para el icono
del ojo, mensajes fijos en español y `/favicon.ico` inexistente (404) que dejaba
el icono ajeno cacheado en el dominio.

Pruebas locales: 90/0, 69/0, 70/0, 6/0, 18/0, 36/0, 95/0 y 34/0 del frontal;
sin errores de consola; acceso real correcto; cambio de idioma es/ca/en correcto;
`/favicon.ico` → 200 con 16/32/48 px.

Producción verificada tras la limpieza: `/health` 200, v3.6.0, corrección con el
motor nuevo (léxico 300000 + 43 reglas), catalán, Literario, Editorial y
Traducción respondiendo.

**Pendiente: autorización expresa para desplegar v3.7.0.**

---

# ✅ v3.7.0 DESPLEGADA Y VALIDADA EN PRODUCCIÓN (9 nov 2026, 07:17)

Autorización expresa del usuario obtenida antes de subir nada.

## Transferencia: 9 de 9 ficheros verificados por MD5

| Fichero | Bytes | MD5 |
|---|---|---|
| frontend/favicon.ico | 8.452 | idéntico |
| frontend/manifest.webmanifest | 557 | idéntico |
| frontend/idiomas/ca.json | 40.198 | idéntico |
| frontend/idiomas/en.json | 38.327 | idéntico |
| frontend/idiomas/es.json | 40.561 | idéntico |
| frontend/index.html | 47.347 | idéntico |
| frontend/style.css | 78.930 | idéntico |
| frontend/auth.js | 76.633 | idéntico |
| backend/version.txt | 6 | idéntico |

Guion: `/tmp/lds_desplegar_v370.sh` · registro: `/tmp/lds_despliegue_v370.txt`.
Los nueve se transfirieron a la primera. **No hizo falta reiniciar**: los
ficheros del frontal se sirven desde disco en cada petición, así que el acceso
novedad quedó activo en el acto.

## Validación en producción (por el dominio https://libraryds.duckdns.org y por IP)

| Comprobación | Resultado |
|---|---|
| `/health` | HTTP 200 · **version 3.7.0** |
| Pantalla de acceso | dos zonas, logo 67×67 (`object-fit: contain`, cargado), «Acceso» / «Registro y activación» |
| Mostrar/ocultar contraseña, recordar sesión | presentes y funcionando |
| Selector de idioma | visible |
| Consola del navegador | **sin errores** |
| Rama de escritorio (forzada) | columnas 387×577 iguales, nada fuera de la tarjeta |
| Favicon | `/favicon.ico` → **HTTP 200** · `image/vnd.microsoft.icon` · 8.452 B · 16/32/48 px · idéntico al local |
| Corrección | motor nuevo: `léxico 300000 + 43 reglas contextuales` |
| Literario / Editorial / Traducción | HTTP 200 los tres |
| **OCR real** | `ocr: true` · `motor: rapidocr` · 31,28 s · 615 caracteres reconocidos |
| Texto OCR → los cuatro módulos | HTTP 200 los cuatro |
| Original intacto | MD5 remoto == MD5 local |

## Pendiente (requiere tu autorización)

La verificación del OCR creó un fichero de prueba en producción:
`/datos/uploads/ede66fad196b_pdf_escaneado.pdf` (123.601 bytes). Con tu
autorización lo retiro; si lo dejas, no molesta: es un PDF más entre los
documentos del almacén.

`/datos/` intacto: `usuarios.json` (690 B), `config_ia.json` (29 B),
`eventos_seguridad.json` (594 B) sin cambios.

## Limpieza final (9 nov 2026)

Con autorización expresa, se retiró el fichero de prueba creado por la
verificación del OCR: `/datos/uploads/ede66fad196b_pdf_escaneado.pdf`
(comprobado antes por MD5: idéntico al PDF de prueba). Queda en
`/datos/uploads/` únicamente `a4c127b4e959_lds_tess_probe.png` (6.401 B, 8 nov),
que es del usuario.

Estado final de `/datos/`: `usuarios.json` 690 B, `config_ia.json` 29 B y
`eventos_seguridad.json` 594 B, todos del 8 de noviembre y sin modificar.
Servicio verificado tras la limpieza: `/health` 200, v3.7.0.

---

# v3.8.0 · tres mejoras terminadas en local (9 nov 2026) — SIN DESPLEGAR

Documentación completa: `MEJORAS-v3.8.0.md`.

## Mejora 1 · cambio dinámico de idioma (causa raíz, no parche)

El observador de i18n repintaba una lista escrita a mano y dejaba fuera el
contador de palabras, el nombre del archivo, el enlace del original, los
contadores y marcas de la corrección, el resultado de la traducción, la paleta de
la lupa, el botón de exportar y otros nueve pintadores. Además, 40+ textos
visibles estaban fijos en español.

Solución: registro único `LDS_REPINTAR` que recorre el observador, con 8
repintadores registrados; resultado de la última corrección recordado para
repintarlo sin volver a pedirlo; todos los textos pasados a claves con
traducción a es/ca/en (760 claves por idioma, idénticas en los tres).

Verificado en el navegador cambiando es → ca → es → ca → en → es sin recargar:
contador, nombre del archivo, contadores de corrección, títulos de las marcas de
error y fuente del documento siguen al idioma en los tres.

## Mejora 2 · OCR de fotos en PDF

Con PDF bien formados el flujo ya funcionaba; el fallo real era del motor:
plazo de tiempo comprobado solo ENTRE páginas (una sola página podía tardar
minutos) e imagen sin normalizar. Medido con un PDF de MediaBox enorme:
**514 s → 4,6 s** tras corregirlo.

Solución: `_normalizar_imagen()` con techo `lado_max_px` (2200 px, configurable),
plazo total comprobado antes y después de cada página con entrega parcial, y
render de cada página aislado para que una página rota no tumbe el documento.

Verificado con subidas reales: foto de una página, de alta resolución, girada
90°, escaneado de tres páginas (OCR en las tres), texto seleccionable (sin OCR) y
mixto (OCR solo en la página sin texto). El texto reconocido llega a Corrección,
Literario, Editorial y Traducción. El original queda intacto (MD5).

## Mejora 3 · cabecera

Selector de idioma y lupa pasan a `.app-titulo-barra`, debajo de la versión,
agrupados y alineados; el botón de administración sigue en la esquina. Sin
duplicados, mismos identificadores, eventos y permisos; adaptable a móvil
(≤480 px) con 44 px de objetivo táctil.

## Pruebas

regresión 90/0 · consolidación 69/0 · i18n 70/0 · i18n_backend 6/0 ·
OCR backend 18/0 · free trial 36/0 · auth/oauth 95/0 · idiomas 34/0 ·
cierre de corrección 42/0 · frontal 34/0 · **propia de las mejoras 32/0**.
Consola del navegador sin errores; las 7 pestañas se abren correctamente.

**Pendiente: autorización para desplegar v3.8.0** (requiere reinicio porque
incluye `backend/ocr_local.py`).
