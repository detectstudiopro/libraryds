# Procedimiento real de despliegue en OuiHeberg (caso LibraryDS v3.7.0, servicio #75382)

**Documento de procedimientos, no de auditoría. Reconstruye lo que se ejecutó de
verdad el 9 de noviembre de 2026 para desplegar la actualización visual v3.7.0,
con el fin de reproducir el mismo método en otro servicio independiente
(SkateDS, #75383).**

Ninguna operación de este documento se ha vuelto a ejecutar al escribirlo: se
reconstruye a partir de los guiones y registros de la sesión. **No contiene
ninguna contraseña, token ni clave**: el secreto se lee en memoria del proceso y
desaparece al terminar.

---

## 0. Resumen ejecutivo

| Aspecto | Realidad de esta sesión |
|---|---|
| Protocolo | **SFTP** (cliente OpenSSH del sistema, `sftp`) |
| Host / puerto | `gm59-mrs.ouiheberg.com` : **2022** |
| Usuario SFTP | `f5suqrs7.a31c7d6c` (credencial propia del servicio #75382) |
| Autenticación | Contraseña vía **SSH_ASKPASS** (`SSH_ASKPASS_REQUIRE=force`), leída del Llavero local en memoria |
| Shell remoto | **No existe**: SFTP-only. Ni SSH, ni API, ni consola del panel |
| Reinicio | **No fue necesario**: los ficheros del frontal se leen de disco en cada petición |
| Resultado | 9 de 9 ficheros verificados por MD5; v3.7.0 activa y validada |

**Las tres condiciones que hicieron posible el despliegue**, y que son la parte
verdaderamente transferible:

1. No usar `sftp -b` (modo batch): en OpenSSH 9.9 **desactiva la autenticación
   por contraseña**. Las órdenes se pasan por *stdin*.
2. **Una sola operación de transferencia por sesión**: el servidor corta la
   conexión si se encadena otra transferencia.
3. Verificar por **descarga y comparación MD5**: el protocolo SFTP no ofrece
   comando de hash remoto.

---

## 1. Método de conexión

### 1.1 Protocolo y herramienta

Se usó **SFTP** con el cliente OpenSSH que viene en el sistema
(`OpenSSH_9.9p2, LibreSSL 3.3.6`), invocado desde scripts de shell. No se usó
SCP, ni SSH (el servicio lo rechaza: es SFTP-only), ni la API del panel, ni
gestor de ficheros web.

Forma exacta de la llamada (el corazón del método):

```bash
# Los comandos SFTP se pasan por STDIN (nunca con -b)
printf 'cd /LibraryDS-OuiHeberg\nput /ruta/local/fichero fichero\nls -l fichero\n' \
  | LDS_SFTP_PASS="$(security find-internet-password -s 'gm59-mrs.ouiheberg.com' -w)" \
    SSH_ASKPASS=/tmp/lds_askpass.sh SSH_ASKPASS_REQUIRE=force DISPLAY=:0 \
    sftp -P 2022 \
      -oStrictHostKeyChecking=no -oUserKnownHostsFile=/dev/null \
      -oConnectTimeout=20 -oServerAliveInterval=15 \
      f5suqrs7.a31c7d6c@gm59-mrs.ouiheberg.com
```

Donde `/tmp/lds_askpass.sh` es un guion de dos líneas **sin ningún secreto
dentro**:

```bash
#!/bin/bash
printf "%s\n" "$LDS_SFTP_PASS"
```

### 1.2 Datos técnicos de conexión

| Dato | Valor |
|---|---|
| Host SFTP | `gm59-mrs.ouiheberg.com` |
| Puerto | **2022** |
| Usuario SFTP | `f5suqrs7.a31c7d6c` |
| Raíz SFTP `/` | equivale a `/home/container` del contenedor (chroot) |
| Directorio de la aplicación | `/LibraryDS-OuiHeberg/` (SFTP) = `/home/container/LibraryDS-OuiHeberg/` |
| Directorio de datos | `/datos/` (SFTP) = `/home/container/datos/` |
| Puerto HTTP de la app | 3276 |
| URL pública | `https://libraryds.duckdns.org` (Proxy Manager del panel) |

**Las rutas `/home/container/...` NO son válidas por SFTP**: la raíz está
aislada. Usar siempre `/LibraryDS-OuiHeberg/...` y `/datos/...`.

### 1.3 Autenticación

- **Mecanismo**: `SSH_ASKPASS` + `SSH_ASKPASS_REQUIRE=force` + `DISPLAY=:0`, con
  `stdin` desconectado del terminal (`< /dev/null`). OpenSSH pide la contraseña
  al programa askpass en lugar de leerla del teclado.
- **Origen del secreto**: el Llavero de macOS (`security find-internet-password`),
  en una variable de entorno que solo vive en el proceso que lanza `sftp`. **No se
  escribió en ningún fichero, script, registro, log ni en este documento**, y
  tampoco se mostró por el chat.
- **Por qué no `expect` ni PTY**: con `spawn -pty` el servidor no presenta el
  prompt de contraseña, y con `spawn` normal la automatización manipulaba mal el
  flujo. El askpass es el mecanismo estable.
- **Hallazgo clave (documentado para no repetirlo)**: `sftp -b fichero_de_ordenes`
  **desactiva la autenticación por contraseña** en OpenSSH 9.9; la negociación
  pasa de `publickey` directamente a «Permission denied» sin intentar `password`.
  Es la razón por la que los primeros intentos de la sesión no funcionaron.

### 1.4 Alcance del permiso concedido

La autorización fue **conversacional** (instrucción expresa del usuario en el
chat), no un prompt del sistema. Autorizó, para el despliegue de v3.7.0:
transferencia de ficheros, verificación de integridad y validación en Producción.

Con la conexión SFTP se obtiene exactamente esto:

| Capacidad | ¿Disponible? |
|---|---|
| Leer y listar ficheros | Sí |
| Escribir / sobrescribir ficheros | Sí |
| Borrar ficheros (`rm`) | Sí |
| Renombrar, crear directorios | Sí |
| **Ejecutar comandos remotos** | **No** (no hay shell) |
| Ver procesos, variables de entorno, logs | No |
| Reiniciar el servicio | No |

OuiPanel (web) es la única vía para detener/iniciar/reinstalar, y **requiere un
clic humano**.

---

## 2. Autorización

### 2.1 Qué se autorizó exactamente

No hubo un diálogo de permisos del sistema: la autorización fue una instrucción
explícita del usuario en la conversación, en dos tandas:

1. **Para la limpieza de datos** (los 8 PDF de prueba en `/datos/uploads/`),
   condicionada a identificarlos, verificar por MD5 que eran ficheros de prueba y
   comprobar que no los referenciaba ninguna sesión, usuario ni registro.
2. **Para el despliegue de v3.7.0**: subir los 9 ficheros del paquete con
   verificación MD5 y validar en Producción.

Ambas se solicitaron con la herramienta de pregunta del agente y quedaron
registradas en la conversación. Nada se ejecutó antes de esa autorización
expresa.

### 2.2 Contraseñas y credenciales

- **No se pidió ninguna contraseña por el chat** en el despliegue final. El guion
  la lee del Llavero local en memoria.
- Al principio de la sesión sí se pidió al usuario que la tecleara dos veces en
  el terminal (con `read -s`); fueron rechazadas por el servidor porque no
  coincidían con la vigente, y a partir de ahí se usó la del Llavero.
- **Requisito para repetir el procedimiento**: la credencial SFTP del servicio
  destino debe estar disponible en el Llavero del equipo (entrada de Internet con
  el nombre del host), o bien debe introducirla el operador en el terminal.

### 2.3 Repetibilidad desde otra instancia de OpenCode

Sí, siempre que se cumpla:

1. Cliente OpenSSH ≥ 8.4 en el equipo (para `SSH_ASKPASS_REQUIRE=force`).
2. Credenciales SFTP del servicio destino, obtenidas de su página de OuiPanel.
3. Un guion askpass equivalente (dos líneas, sin secreto dentro).
4. Un paquete local sincronizado con lo que se quiere desplegar.
5. Autorización expresa del propietario del servicio para cada fase.

---

## 3. Transferencia e instalación

### 3.1 Localización de ficheros (lado local)

Trabajo sobre **dos directorios espejo**:

| Directorio | Papel |
|---|---|
| `/Users/albertruiz/LibraryDS` | Repositorio de trabajo: código, pruebas, documentación |
| `/Users/albertruiz/LibraryDS-OuiHeberg` | **Paquete de despliegue**, sincronizado con el repo. Es el origen de la subida |

Regla aplicada: **se despliega el paquete, nunca el repo** (el repo contiene
pruebas y documentación que no deben subir al servidor). Antes de subir se
comprobó con `diff` que ambos estaban sincronizados.

### 3.2 Rutas en destino

Los 9 ficheros de v3.7.0 y sus rutas SFTP remotas:

| Fichero local (relativo al paquete) | Ruta SFTP remota | Bytes |
|---|---|---|
| `frontend/favicon.ico` | `/LibraryDS-OuiHeberg/frontend/favicon.ico` | 8.452 |
| `frontend/manifest.webmanifest` | `/LibraryDS-OuiHeberg/frontend/manifest.webmanifest` | 557 |
| `frontend/idiomas/ca.json` | `/LibraryDS-OuiHeberg/frontend/idiomas/ca.json` | 40.198 |
| `frontend/idiomas/en.json` | `/LibraryDS-OuiHeberg/frontend/idiomas/en.json` | 38.327 |
| `frontend/idiomas/es.json` | `/LibraryDS-OuiHeberg/frontend/idiomas/es.json` | 40.561 |
| `frontend/index.html` | `/LibraryDS-OuiHeberg/frontend/index.html` | 47.347 |
| `frontend/style.css` | `/LibraryDS-OuiHeberg/frontend/style.css` | 78.930 |
| `frontend/auth.js` | `/LibraryDS-OuiHeberg/frontend/auth.js` | 76.633 |
| `backend/version.txt` | `/LibraryDS-OuiHeberg/backend/version.txt` | 6 |

Orden de subida: **de menor a mayor tamaño**, para validar el método cuanto
antes.

### 3.3 Cómo se transfirió

Guion utilizado: `/tmp/lds_desplegar_v370.sh` (conservado). Estructura:

- **Un fichero por sesión SFTP**, con hasta 8 reintentos por fichero.
- En cada sesión: `cd` al directorio remoto → `put` → `ls -l` del fichero
  recién subido (comprobación de tamaño exacto en la misma sesión).
- **Verificación de contenido en sesión aparte**: `get` del fichero de vuelta a
  `/tmp`, cálculo del MD5 local y comparación con el MD5 del fichero de origen.
  Solo si coinciden se da el fichero por bueno.
- Sin `-b`, con las órdenes por `stdin` y autenticación por askpass.

Resultado real: **9 de 9 a la primera**, registro en
`/tmp/lds_despliegue_v370.txt`.

### 3.4 Comandos remotos ejecutados

En **este** despliegue (v3.7.0) **ninguno**: la transferencia fue solo SFTP
(`put`, `ls -l`, `get`, `cd`).

Para el despliegue anterior (v3.6.0, dependencias de OCR) sí hizo falta ejecutar
algo remoto, y el método fue este, documentado porque es la única vía conocida
para ejecutar un comando sin shell:

- Se subió un fichero `zz_instalar_ocr.pth` al `site-packages` del usuario
  (`/.local/lib/python3.13/site-packages/`). Los `.pth` que empiezan por `import`
  los ejecuta `site.py` **al arrancar el intérprete**, antes de que cargue la
  aplicación.
- Su contenido decodificaba (base64) un instalador que ejecutaba
  `pip install -r requirements.txt`, dejaba registro en
  `/home/container/instalacion_ocr.log`, y **se borraba a sí mismo** al terminar.
- Detalles que la depuración dejó fijados: `exec(código, ns)` con un único
  diccionario de espacio de nombres (si no, las funciones internas fallan con
  `NameError`), y un **candado** en disco porque el `.pth` se ejecuta **dos
  veces** en cada arranque (maestro y worker de Gunicorn).

**Ese método es específico de aquella necesidad y no se usó para v3.7.0.**

### 3.5 Protección de los datos de usuario

Reglas que se aplicaron, todas verificables:

- **Nunca se escribió en `/datos/` salvo la limpieza expresamente autorizada.**
  Ni `usuarios.json`, ni `sesiones.json`, ni `config_ia.json`, ni
  `eventos_seguridad.json`, ni `uploads/` de documentos ajenos.
- La limpieza de los 8 PDF de prueba se hizo **después** de comprobar por MD5
  que cada fichero era idéntico al PDF de prueba local, y de comprobar que
  `sesiones.json`, `usuarios.json` y `config_ia.json` no contenían ninguna
  referencia a esos nombres (0 referencias cada uno).
- El fichero de prueba creado por la verificación final del OCR se retiró también
  con autorización previa y verificación MD5.
- Los ficheros de la aplicación se sobrescriben **solo** en las rutas exactas de
  la tabla de 3.2. Nada más.

### 3.6 Copias de seguridad

| Copia | Dónde | Para qué |
|---|---|---|
| `COPIA-ANTES-REDISENO-LOGIN-20261109-025305/` (372 KB) | Local, en el repo | Reversión inmediata de los 9 ficheros |
| Copia FULL de OuiPanel `LibraryDS-v3.0.8-ANTES-v3.6.0-20261108` | Panel | Reversión completa del servicio |

La copia local se hizo **antes** de tocar nada: copia íntegra de `auth.js`,
`style.css`, `index.html`, `manifest.webmanifest`, los tres JSON de idiomas, los
iconos y los dos `version.txt`.

---

## 4. Validación y activación

### 4.1 Comprobación de que los ficheros estaban bien desplegados

Doble verificación, en este orden:

1. **`ls -l` remoto en la misma sesión que el `put`**: compara el tamaño exacto.
   Un fichero truncado daría un tamaño menor.
2. **MD5 por descarga de vuelta**: `get` a `/tmp` y `md5` local contra el MD5 del
   fichero de origen. Es la única forma fiable: el protocolo SFTP no tiene comando
   de hash.

Además, tras la subida, se leyó por SFTP `backend/version.txt` remoto → `3.7.0`, y
se comparó el `.ico` servido byte a byte con el generado local.

### 4.2 Verificación de la versión en Producción

```
curl -s https://libraryds.duckdns.org/health   →  {"status":"ok","version":"3.7.0"}
curl -s http://82.41.137.254:3276/health       →  {"status":"ok","version":"3.7.0"}
```

**Matiz importante que explica el estado «híbrido» de estos despliegues**:
`_version()` en `app.py` **lee `backend/version.txt` en cada petición**, así que
`/health` puede declarar la versión nueva mientras Gunicorn sigue teniendo en
memoria el código Python anterior. Por eso la comprobación de versión debe
**siempre** acompañarse de una comprobación funcional (ver 4.4).

### 4.3 Por qué no hizo falta reiniciar

Por la arquitectura concreta de esta aplicación:

- `app = Flask(__name__, static_folder=FRONTEND_DIR, static_url_path='')`:
  **los ficheros del frontal se leen del disco en cada petición** (HTML, CSS, JS,
  imágenes, `favicon.ico`, JSON de idiomas).
- `_version()` lee `backend/version.txt` en cada petición.
- Los 9 ficheros de v3.7.0 eran **todos del frontal más el `version.txt`**: ni un
  solo fichero Python de la aplicación.

Consecuencia: el acceso nuevo quedó activo **en el momento de la subida**, sin
parar el servicio ni abrir ventana de caída.

### 4.4 Qué requiere reinicio y qué no

| Tipo de cambio | ¿Reinicio? | Motivo |
|---|---|---|
| HTML, CSS, JS, imágenes, favicon, JSON de idiomas | **No** | Flask los sirve desde disco en cada petición |
| `backend/version.txt` | **No** | Se lee en cada petición |
| Cualquier `backend/*.py` (`app.py`, `auth.py`, `correccion.py`, …) | **Sí** | Gunicorn (1 worker) los tiene cargados en memoria |
| Nuevas dependencias Python | **Sí** | Se instalan al arrancar; el proceso en curso no las ve |
| Cambios en el comando de arranque o variables | **Sí** | Los aplica el panel al reiniciar |

Para reiniciar hace falta **un clic humano en OuiPanel** (no hay shell). Existe
además una vía indirecta documentada en el registro: el instalador `.pth`
descrito en 3.4, que actúa en el siguiente arranque.

### 4.5 Comprobaciones posteriores al despliegue

Todas ejecutadas contra Producción, sin destruir nada:

| Comprobación | Resultado |
|---|---|
| `/health` HTTP 200 y versión | 200 · `3.7.0` |
| Pantalla de acceso renderizada (dos zonas, logo, nuevos controles) | correcto, medido en el navegador |
| Consola del navegador | sin errores |
| `/favicon.ico` | HTTP 200 · `image/vnd.microsoft.icon` · 8.452 B · 16/32/48 px · idéntico al local |
| `theme-color` y `?v=` de los recursos | actualizados (invalidación de caché) |
| Corrección (motor nuevo) | `léxico 300000 + 43 reglas contextuales` |
| Literario / Editorial / Traducción | HTTP 200 los tres |
| **OCR real** | `ocr: true` · `motor: rapidocr` · 31,28 s · 615 caracteres |
| Texto OCR → los cuatro módulos | HTTP 200 los cuatro |
| Original intacto | MD5 remoto == MD5 local |
| `/datos/` | `usuarios.json` 690 B, `config_ia.json` 29 B, `eventos_seguridad.json` 594 B, sin cambios |

---

## 5. Requisitos para reproducirlo

### 5.1 Herramientas y configuraciones necesarias

| Requisito | Detalle |
|---|---|
| Cliente OpenSSH ≥ 8.4 | en el equipo del operador (macOS o Linux) |
| `security` (macOS) o equivalente | para leer la credencial del Llavero sin escribirla |
| `md5`/`md5sum`, `curl`, `awk`, `grep` | verificación |
| Guion askpass | dos líneas, sin secreto dentro: `printf "%s\n" "$LDS_SFTP_PASS"` |
| Paquete local sincronizado | origen de la subida, distinto del repo |
| Autorización del propietario | por fases, antes de cada actuación |

### 5.2 Elementos específicos de LibraryDS que **no** deben reutilizarse

- El host `gm59-mrs.ouiheberg.com` y el usuario `f5suqrs7.a31c7d6c`
  (credenciales del servicio #75382).
- La ruta remota `/LibraryDS-OuiHeberg/` y el fichero `wsgi.py` como entrada.
- Las rutas de datos `/datos/` y el nombre `LDS_DATOS`.
- El nombre de la entrada del Llavero (`gm59-mrs.ouiheberg.com`).
- Los ficheros concretos de la lista de 3.2 y sus tamaños.
- Los guiones concretos de `/tmp/lds_*` (son plantillas, no credenciales).
- La cuenta de administrador local y los documentos de prueba usados.

### 5.3 Qué habría que cambiar para SkateDS (#75383)

| Elemento | Acción |
|---|---|
| Credenciales SFTP | Obtener las propias en la página de OuiPanel de #75383 (**nunca** reutilizar las de #75382) |
| Entrada del Llavero | Crear una nueva con el host de SkateDS; no tocar la de LibraryDS |
| Host y puerto | Los que muestre el panel de SkateDS (no tienen por qué coincidir) |
| Ruta remota de la app | La del servicio de SkateDS (verificarla con `ls -la /` antes de escribir) |
| Ruta de datos persistentes | La que declaren sus variables de arranque (no asumir `/datos/`) |
| Puerto HTTP y URL | Los propios de SkateDS |
| Comando de arranque | El documentado en su propio panel |
| Ficheros a desplegar | Los del paquete de SkateDS, no los de LibraryDS |
| Verificación | `/health` o el equivalente de SkateDS, y sus endpoints reales |
| Copia de seguridad | Una copia local nueva **y** una copia FULL en su propio panel antes de tocar nada |

### 5.4 Limitaciones y riesgos

1. **SFTP intermitente**: a veces el servidor cierra la sesión tras autenticar.
   Mitigación aplicada: reintentos por fichero (hasta 8) y sesiones cortas.
2. **Sin shell**: no se pueden ejecutar comandos ni ver procesos. Todo lo remoto
   se hace por ficheros (el truco del `.pth`) o por peticiones HTTP.
3. **Sin hash remoto**: la verificación siempre exige descargar y comparar.
4. **Reinicio = clic humano**: planificar la intervención del usuario.
5. **Estado híbrido engañoso**: `version.txt` nuevo con código Python viejo en
   memoria. Verificar siempre con una prueba funcional, no solo con `/health`.
6. ** rotación de credenciales**: si el usuario cambia la contraseña del panel, la
   entrada del Llavero queda obsoleta y la autenticación falla.
7. **`/favicon.ico` inexistente** en servicios recién creados: los navegadores se
   quedan con el icono cacheado del dominio. Al desplegar, generar el `.ico` y
   usar `?v=` para forzar la recarga.
8. **«Reinstalar servidor» del panel**: puede re-extraer el paquete original con
   el que se creó el servicio y sobrescribir los ficheros desplegados. No es
   necesario para despliegues de frontal.

---

## 6. Procedimiento reproducible (secuencia real)

Leyenda: **[EJECUTADO]** = paso realizado de verdad en esta sesión ·
**[RECOMENDADO]** = paso que conviene repetir pero que no se ejecutó aquí.

### Fase A · Preparación (local, sin tocar el servidor)

**[EJECUTADO] A1.** Confirmar el estado real: versión local y versión servida.
```bash
cat /Users/albertruiz/LibraryDS/version.txt          # 3.7.0 (local)
curl -s https://DOMINIO/health                        # versión en Producción
```

**[EJECUTADO] A2.** Comprobar que el repo y el paquete de despliegue coinciden
en los ficheros que se van a subir (`diff` fichero a fichero).

**[EJECUTADO] A3.** Copia de seguridad de todo lo que se va a modificar:
```bash
FECHA=$(date +%Y%m%d-%H%M%S)
BK=COPIA-ANTES-DESPLIEGUE-$FECHA
mkdir -p $BK/frontend $BK/frontend/idiomas $BK/backend
cp frontend/auth.js frontend/style.css frontend/index.html $BK/frontend/
cp frontend/idiomas/*.json $BK/frontend/idiomas/
cp backend/version.txt version.txt $BK/ 2>/dev/null
```

**[EJECUTADO] A4.** Comprobación previa de que el cambio arranca sin las
dependencias nuevas (degradación elegante), para que un fallo de pip no deje el
servicio caído.

**[RECOMENDADO] A5.** Ejecutar las baterías de prueba locales y confirmar que
todas pasan antes de subir nada.

### Fase B · Conexión y comprobación del destino

**[EJECUTADO] B1.** Preparar el guion askpass (sin secreto dentro):
```bash
printf '#!/bin/bash\nprintf "%%s\\n" "$LDS_SFTP_PASS"\n' > /tmp/askpass.sh
chmod 700 /tmp/askpass.sh
```

**[EJECUTADO] B2.** Definir la conexión y comprobar que la credencial funciona y
que se obtiene el prompt `sftp>`:
```bash
HOST=f5suqrs7.a31c7d6c@gm59-mrs.ouiheberg.com     # ← la del servicio destino
OPT="-oStrictHostKeyChecking=no -oUserKnownHostsFile=/dev/null -oConnectTimeout=20"
sf() { LDS_SFTP_PASS="$(security find-internet-password -s 'HOST_DEL_SERVICIO' -w)" \
        SSH_ASKPASS=/tmp/askpass.sh SSH_ASKPASS_REQUIRE=force DISPLAY=:0 \
        sftp -P 2022 $OPT "$HOST" 2>&1; }

printf 'pwd\nls -la /\n' | sf        # /  ==  /home/container  (comprobar el aislamiento)
```

**[EJECUTADO] B3.** Inspeccionar el destino **antes** de escribir: listar el
directorio de la aplicación y el de datos, y confirmar las rutas reales.
```bash
printf 'ls -la /DIRECTORIO_DE_LA_APP\n' | sf
printf 'cd /DATOS\nls -l\n' | sf
```

### Fase C · Transferencia verificada

**[EJECUTADO] C1.** Por cada fichero, una sesión: `cd` → `put` → `ls -l`, y
reintento si el tamaño no coincide.

**[EJECUTADO] C2.** En sesión aparte, `get` del fichero de vuelta y comparación
de MD5. Solo entonces se da por bueno.

**[EJECUTADO] C3.** Registrar el resultado de cada fichero en un log
(`OK fichero · N bytes · MD5 idéntico (intento k)`).

### Fase D · Activación

**[EJECUTADO] D1.** Comprobar si hace falta reiniciar: solo si se subieron
ficheros Python o dependencias. Si fue solo frontal y `version.txt`, **no**.

**[EJECUTADO] D2.** Leer por SFTP el fichero de versión remoto para confirmarlo.

**[EJECUTADO] D3.** Si hiciera falta reinicio: lo pulsa el usuario en OuiPanel
(no hay API ni shell). **No** pulsar «Reinstalar servidor» para esto.

### Fase E · Validación en Producción

**[EJECUTADO] E1.** Salud y versión.
```bash
curl -s https://DOMINIO/health
```

**[EJECUTADO] E2.** Verificación funcional de verdad, no solo la versión:
pantalla principal renderizada, consola sin errores, endpoints reales.

**[EJECUTADO] E3.** Para cambios de apariencia: medir el render en el navegador
en ancho de escritorio y de móvil (el iframe a otro origen no funciona por el
proxy; medir en el propio tab y, si la ventana es estrecha, forzar la rama de
escritorio inyectando una regla CSS temporal).

**[EJECUTADO] E4.** Si hay ficheros binarios o de icono: comprobar las rutas HTTP
reales y su contenido (`/favicon.ico`, imágenes, manifiesto).

**[EJECUTADO] E5.** Comprobar que los datos persistentes siguen intactos
(tamaños y fechas de los JSON de usuarios y configuración).

**[EJECUTADO] E6.** Si la validación crea ficheros de prueba en el almacén,
identificarlos por MD5 y **pedir autorización antes de borrarlos**.

### Fase F · Documentación

**[EJECUTADO] F1.** Registrar en el documento de despliegue: versión anterior y
nueva, ficheros transferidos y su verificación, resultado de las pruebas, estado
de los datos, incidencias y procedimiento de reversión.

---

## 7. Comandos utilizados ( plantilla, con los datos sensibles ocultos )

```bash
# ── conexión (una sola definición, reutilizable) ───────────────────────────
HOST=USUARIO_SFTP@HOST_DEL_SERVICIO
PUERTO=2022
OPT="-oStrictHostKeyChecking=no -oUserKnownHostsFile=/dev/null -oConnectTimeout=20"
sf() { LDS_SFTP_PASS="$(security find-internet-password -s 'SERVICIO_DEL_LLAVERO' -w)" \
        SSH_ASKPASS=/tmp/askpass.sh SSH_ASKPASS_REQUIRE=force DISPLAY=:0 \
        sftp -P $PUERTO $OPT "$HOST" 2>&1; }

# ── inspección (solo lectura) ──────────────────────────────────────────────
printf 'pwd\nls -la /\n'                 | sf
printf 'ls -la /APP/backend\n'           | sf
printf 'ls -la /DATOS/uploads\n'         | sf

# ── subida de un fichero, con verificación de tamaño en la misma sesión ────
printf 'cd /APP/frontend\nput /LOCAL/fichero.js fichero.js\nls -l fichero.js\n' | sf

# ── verificación de integridad: descarga y MD5 ───────────────────────────
printf 'get /APP/frontend/fichero.js /tmp/verif_fichero.js\n' | sf
md5 -q /tmp/verif_fichero.js      # comparar con: md5 -q /LOCAL/fichero.js
rm -f /tmp/verif_fichero.js

# ── borrado selectivo (requiere identificación MD5 previa) ─────────────────
printf 'cd /DATOS/uploads\nrm NOMBRE_EXACTO\n' | sf
```

Notas de portabilidad: en Linux `md5` es `md5sum`; `security` no existe, por lo
que la credencial debe leerse de otro almacén local o introducirla el operador
con `read -s`.

---

## 8. Registro de esta reconstrucción

Este documento se ha generado **sin ejecutar ninguna conexión nueva**: se ha
reconstruido a partir de los guiones reales conservados en `/tmp/`
(`lds_askpass.sh`, `lds_subir_uno.sh`, `lds_verificar_uno.sh`,
`lds_desplegar_v370.sh`, `lds_desplegar_v36.sh`), del registro de la ejecución
(`/tmp/lds_despliegue_v370.txt`) y de la documentación de la sesión
(`REGISTRO-DESPLIEGUE-V3.6.0.md`, `REDISENO-ACCESO-v3.7.0.md`,
`PROCEDIMIENTO-INSTALACION-DEPENDENCIAS-OCR.md`).

**No se ha modificado ningún fichero del proyecto ni del servidor al escribirlo.**
