# Documentación técnica — LibraryDS consolidada

Estado: **v2.5.19 → v2.8.1 local**. Producción: **v2.7.0** (no desplegada).

## 1. Carpeta principal

`/Users/albertruiz/LibraryDS` — única instalación de desarrollo. No existen
carpetas duplicadas: las dos líneas de trabajo coexistieron en el mismo árbol.

## 2. Puerto local definitivo

**5002** — único servidor de desarrollo.

- Arrancar: `python3 backend/app.py` (desde la carpeta del proyecto).
- Datos: `backend/` (por defecto) o la carpeta que indique `LDS_DATOS`.
- Rutas nuevas públicas: `/manual/`, `/fonts/`, `/idiomas/<id>.json`, `/i18n.js`,
  `/img/banderas/{espana,senyera,inglaterra}.png`.
- Instancias aisladas detenidas: 5004, 5104, 5110. Sus datos quedaron respaldados
  en `versiones/datos_instancias_aisladas_20261106_171745`.

## 3. Base de datos y almacenamiento

- Usuarios, sesiones y claves: `LDS_DATOS/usuarios.json`, `sesiones.json`,
  `config_ia.json` (modo 0600, escritura atómica).
- Documentos subidos: `LDS_DATOS/uploads/`.
- Glosario: por identidad, en el navegador (localStorage con prefijo).
- Producción (referencia, NO tocada): `/share/libraryds/` en la Raspberry.

## 4. Copias de seguridad

- Instantáneas de código: `versiones/*/` con `SHA256SUMS` verificado.
- Datos de instancias aisladas: `versiones/datos_instancias_aisladas_20261106_171745`.
- Previa a la consolidación: `versiones/pre_admin_auth_idiomas_20261102_165148`
  y las de `post_carrera`, `post_auditoria`, `integracion_v261`, `final_v2518`.
- Producción: `/share/libraryds/backups/` en el Pi.

## 5. Versionado

`despliegue/version.py --subir <pequeno|mediano|base> "descripción"`:

- espeja `version.txt` y `backend/version.txt`;
- sincroniza `despliegue/addon/config.yaml`;
- estampa `?v=` en los recursos de `RECURSOS`;
- anota en `CAMBIOS.txt`.

Número actual: **2.8.1**. Siguiente coherente: 2.8.2 (pequeño) o 2.9.0 (mediano).

## 6. Diccionarios de interfaz

`frontend/idiomas/{es,ca,en}.json` — 382 claves por idioma, mismo conjunto y
mismo orden. Se generan con `despliegue/generar_diccionarios_i18n.py` (source of
truth: el diccionario `T` de ese fichero). **Aviso**: regenerar sin añadir antes
las claves nuevas al generador las borra (fue la causa de la pérdida de las 10
claves recuperada en esta consolidación).

Prefijos: `app_`, `nav_`, `ribbon_`, `tt_` (tooltips), `dlg_`, `msg_`, `est_`,
`btn_`, `comun_`, `error_`, `auth_`, `free_`, `cuenta_`, `reset_`, `oauth_`,
`smtp_`, `admin_`, `doc_`, `editorial_`, `lit_`, `panel_`, `trad_`, `consultas_`,
`correccion_`, `glossary_`, `ia_`, `idioma_`, `val_`, `aviso_`, `tt_`.

## 7. Manual de usuario

- Ruta: `/manual/index.html` (página propia, pública).
- Generador de esquemas: `herramientas/manual_esquemas.py`.
- Contenidos: `frontend/manual/index.html` + `frontend/manual/dic_manual.js`
  (es/ca/en) + 8 SVG en `frontend/manual/img/`.
- Acceso: enlace 📖 **Manual** del grupo AYUDA del ribbon y enlace en el pie de
  la portada (única zona visible sin sesión). Ambos son `<a href="manual/index.html">`
  reales; ya no se usa `window.open` (v3.20.22).
- El texto de los capítulos está **en el HTML** (pre-renderizado desde
  `dic_manual.js` por `herramientas/manual_pre_render.py`, guion idempotente):
  sin JavaScript se leen los 20 capítulos (~15.800 caracteres). El JavaScript
  sigue siendo el encargado de catalán/inglés, del buscador y de la impresión.
- Pruebas: `backend/pruebas_manual.py` (21/21, incluye texto real sin JS y
  enlace desde la portada).

## 8. Baterías de prueba

| Batería | Comprobaciones |
|---|---|
| `pruebas_regresion` | 90 |
| `pruebas_aislamiento` | 50 |
| `pruebas_auth_oauth` | 141 |
| `pruebas_consolidacion` | 69 |
| `pruebas_free_trial` | 36 |
| `pruebas_i18n` | 70 |
| `pruebas_auditoria_v2515` | 29 |
| `pruebas_v270` | 68 |
| `pruebas_manual` | 10 |
| **Total** | **532** |

Ejecutar: `/Library/Frameworks/Python.framework/Versions/3.14/bin/python3 backend/<batería>.py`

Pruebas del frontal (requieren jsdom, dependencia de PRUEBA, no de la aplicación):

| Batería | Comprobaciones |
|---|---|
| `pruebas_frontend/zona_acceso.js` | 9 |
| `pruebas_frontend/oauth_admin.js` | 29 |

Ejecutar: `LDS_REPO=<raíz> LDS_JSDOM=<ruta/a/jsdom> node pruebas_frontend/<batería>.js`

## 9. Despliegue

Procedimiento: `./despliegue/subir.sh publicar "descripción"` (republica la
versión vigente sin bump) o con `pequeno/mediano/base` para subir versión.
Requiere autorización expresa del usuario. **No ejecutado**: la versión local
preparada es **2.8.1** y producción sigue en **2.7.0**.

Rollback: restaurar `app.bak_predeploy_*` desde `/share/libraryds/backups/` y
reiniciar el add-on (`local_libraryds`).

## 10. Estado de las dos instancias antiguas

- No se eliminó ninguna carpeta ni base de datos original.
- Los servidores duplicados se detuvieron; sus datos están respaldados.
- Todo el trabajo útil de ambas líneas está integrado en el árbol único.

## 11. Autenticación externa (Google / Microsoft) y administración de credenciales

### 11.1 Dónde viven las credenciales

`LDS_DATOS/config_ia.json`, modo **0600**, escritura atómica (mismo mecanismo que
el resto de llaves de LibraryDS: no hay sistema paralelo). En producción:
`/datos/config_ia.json` en el servidor. **Nunca** se devuelven al cliente.

### 11.2 Reglas de guardado (`backend/oauth_externo.py`)

| Acción | Efecto |
|---|---|
| `valores` con un campo de secreto **vacío** | se **conserva** el secreto guardado (el formulario nunca lo muestra, así que vacío = «no lo toques») |
| `valores` con un secreto **nuevo** | sustituye al anterior |
| `valores` vacíos (`{}`) = «Quitar» | elimina **todos** los campos de ese proveedor (la interfaz pide `confirm()` antes) |
| Client ID / URLs vacíos | sí se borran (son públicos y editables) |

### 11.3 Lo que ve el cliente

`resumen_config()` (consumido por `GET /api/admin/oauth`) devuelve los Client ID
—públicos— y los booleanos `google_secreto`, `microsoft_secreto`,
`apple_secreto`. **Ningún valor de secreto viaja al frontal**: ni en JSON, ni en
HTML, ni en localStorage. El campo de secreto del formulario es `type=password`
con `autocomplete="off"` y se muestra vacío.

Estados que muestra Administración (por proveedor):

- «Credenciales completas» — Client ID y secreto guardados.
- «Credenciales incompletas» — falta uno de los dos (la línea inferior indica
  cuál: «Client ID: guardado/ausente · Secreto: guardado/ausente»).
- «sin credenciales» — no hay nada guardado.

### 11.4 Estado de credenciales ≠ estado de funcionamiento

- **Credenciales**: lo que hay guardado en el servidor (11.3).
- **Funcionamiento**: `GET /api/auth/oauth/estado` indica si el proveedor puede
  *iniciar* el acceso. Con ello el botón público «Continuar con Google/Microsoft»
  se muestra o se oculta, y la zona entera se oculta si no hay ningún proveedor.
- **No** existe ninguna marca automática de «Autenticación verificada». Solo una
  sesión completada con una cuenta real del proveedor la demostraría; Apple
  permanece «Aplazado» (sin campos ni acciones).

URI de redirección (HTTPS, mostrados en Administración):

```
https://libraryds.duckdns.org/api/auth/oauth/google/callback
https://libraryds.duckdns.org/api/auth/oauth/microsoft/callback
```

### 11.5 Versión de los recursos: la pone el servidor

`frontend/index.html` lleva marcadores `?v={{LDS_VERSION}}` (13 referencias) y
`backend/app.py` → `index()` los sustituye por la versión real de `version.txt`
en cada respuesta, con `Cache-Control: no-cache, must-revalidate`.

**Motivo**: con la versión fija en el HTML, un navegador conservaba la URL
antigua en cachá y seguía usando ficheros de versiones anteriores aunque se
desplegara código nuevo (fue la causa raíz de que en producción no aparecieran
los campos de Microsoft: `auth.js?v=3.14.0` seguía apuntando a la copia vieja).
Así cada versión sirve URLs distintas y el navegador descarga lo nuevo.

**Aviso para el mantenimiento**: `despliegue/version.py --subir` **ya está
corregido** (v3.15.4): su función `index()` reescribe las referencias `?v=`
literales que puedan quedar y **devuelve al marcador `{{LDS_VERSION}}` cualquier
versión literal**, de modo que la inyección dinámica sobrevive a cada subida de
versión. Verificado con prueba real (13 marcadores, 0 literales tras `--subir`).

**Verificación del despliegue**: `despliegue/verificar_produccion.sh` comprueba en
producción la versión de `/health`, la inyección en la portada, los recursos
nuevos, las rutas de autenticación y administración, el callback HTTPS de Google
y la respuesta honesta de Microsoft. No necesita credenciales.

## 12. Recuperación de contraseña, identidad y Free/Pro (v3.15.5)

### 12.1 Recuperación: código de 6 cifras y enlace

`lds_auth.solicitar_recuperacion(email)` devuelve `{token, codigo, caduca,
sin_contrasena, proveedor}` y guarda en `recuperaciones.json` **solo los hashes**
(`token_hash`, `codigo_hash`). Reglas:

| Regla | Valor |
|---|---|
| Validez | 15 minutos (`RECUP_MINUTOS`) |
| Uso | uno solo (el registro se borra al consumirlo) |
| Código nuevo | invalida el anterior (un registro activo por cuenta) |
| Intentos del código | 5 (`RECUP_CODIGO_INTENTOS`): superados, se invalida |
| Peticiones | 3 por correo y ventana de 15 min (`RECUP_MAX_PETICIONES`) |
| Enumeración | **prohibida**: la respuesta HTTP es siempre la misma |

Rutas: `POST /api/auth/recuperar/solicitar`, `POST /api/auth/recuperar/verificar`
(comprueba el código sin consumirlo) y `POST /api/auth/recuperar/confirmar`
(acepta código o token; valida que las dos contraseñas coincidan).

Si el envío falla **no se simula**: se registra `correo_fallido` y el correo queda
en el buzón local para el administrador; la respuesta al usuario no cambia.

### 12.2 Nombre de usuario

- Se toma del **perfil** del proveedor (`nombre_desde_perfil`); si está ocupado se
  añade sufijo numérico.
- `POST /api/auth/nombre` → unicidad comprobada **dentro del candado** (dos
  peticiones simultáneas no pueden dejarla pasar). Mensaje de ocupado:
  `Nombre de usuario ya en uso, prueba otro`.
- `GET /api/auth/nombre/disponible?nombre=…` informa mientras se escribe.
- Las sesiones y las vinculaciones OAuth se reapuntan al nombre nuevo; el
  identificador interno (`id`) no cambia, así que los documentos no se afectan.

### 12.3 Cuentas duplicadas y vínculo

En el callback OAuth, si el proveedor **verificó** el correo y ya existe una cuenta
con ese correo, la identidad se vincula (`vincular_por_email_verificado`). Sin
verificación no se vincula nada. Ninguna fusión por coincidencia insegura.

### 12.4 Free / Pro

- Vigencia Pro: **365 días** (`PRO_DIAS`) sobre fechas reales (`pro_desde`,
  `pro_hasta`). Renovación: se suma a la vigencia que quedara.
- Aviso a **7 días** (`PRO_AVISO_DIAS`): se envía **un correo por ciclo** de
  vigencia (registro en `avisos_pro.json`, en disco: un reinicio no lo repite).
- Solicitudes: `solicitudes_pro.json`. Rutas de usuario (`/api/auth/pro`,
  `/api/auth/pro/solicitar`) y de administración (`/api/admin/pro/solicitudes`,
  `/api/admin/pro/resolver`). Un usuario **nunca** puede aprobarse a sí mismo.
- Bandas Free y Pro: mismo estilo discreto (`#lds-banner-prueba`), texto traducido.

### 12.5 Pruebas del frontal

`pruebas_frontend/recuperacion.js` (57 comprobaciones) cubre las tres pantallas y
los diccionarios de los tres idiomas; `pruebas_frontend/oauth_admin.js` (45)
cubre administración OAuth, «Mi cuenta», avisos y solicitud Pro.

## 13. Escritor — espacio de trabajo para escritores (v3.16.0)

Escritor **no es una aplicación independiente**: es una sección de LibraryDS que
reutiliza su autenticación, sus permisos, su almacén JSON atómico, su i18n y su
identidad visual.

### 13.1 Módulos

| Fichero | Responsabilidad |
|---|---|
| `backend/escritor.py` | lógica de negocio (libros, elementos, relaciones, manuscrito, versiones, modo privado) |
| `backend/app.py` (rutas `/api/escritor/*`) | HTTP, autorización (`_proteger`), validación de libro |
| `frontend/escritor.js` | vista de los tres universos y sus categorías |
| `frontend/style.css` (reglas `.esc-*`) | estilos con las variables de color existentes |
| `frontend/index.html` | pestaña «Escritor» + panel `#panel-escritor` |
| `pruebas_frontend/escritor.js` · `backend/pruebas_escritor.py` | pruebas |

### 13.2 Almacenes (JSON en LDS_DATOS, modo 0600)

`escritor_libros.json`, `escritor_elementos.json`, `escritor_relaciones.json`,
`escritor_manuscrito.json` (partes, capítulos con versiones, notas) y
`escritor_config.json` (modo privado por usuario). Cada registro lleva
`propietario` y `libro`: **no hay consulta que pueda cruzar usuarios**.

### 13.3 Rutas principales

`GET /api/escritor/estado` · `POST /api/escritor/libros` ·
`POST|DELETE /api/escritor/libros/<id>` ·
`GET …/universo` · `POST|DELETE …/elementos[/<eid>]` · `POST …/orden` ·
`POST|DELETE …/relaciones[/<rid>]` · `GET …/manuscrito` ·
`POST|DELETE …/partes[/<pid>]` · `POST …/orden-partes` ·
`POST|DELETE …/capitulos[/<cid>]` ·
`POST|DELETE …/notas[/<nid>]` · `POST …/capitulos/<cid>/versiones` ·
`GET …/analisis` · `GET …/continuidad` ·
`POST …/versiones/<vid>/recuperar` · `POST /api/escritor/privado` ·
`POST /api/escritor/ia/<funcion>`.

Todas exigen sesión (401) y devuelven **404** si el libro no es del usuario.

### 13.4 Modo privado total

`escritor.ia_permitida(usuario)` es el **único** punto que decide si una
operación IA puede salir. La ruta `/api/escritor/ia/<funcion>` comprueba ese
punto **antes** de cualquier llamada: con el modo activo responde 403 y la
petición no llega a ningún proveedor (también si se llama directamente, sin
interfaz). Las funciones convencionales (escribir, guardar, versiones) siguen
operativas.

### 13.5 Persistencia y protección del contenido

- Persistencia en servidor con escritura atómica bajo `_lock`.
- Autoguardado en el editor con temporizador (1,5 s tras la última modificación)
  y **gestión de respuestas tardías**: si llega una petición más nueva, la
  anterior no pisa el estado.
- Estados explícitos: guardando · guardado · cambios pendientes · error.
  En error el texto **no** se borra ni se marca como guardado.
- Versiones: copia real del contenido; al recuperar se guarda antes el estado
  actual como versión («antes de recuperar»).

### 13.6 Internacionalización

137 claves `esc_*` (incluida `nav_escritor`) en
`frontend/idiomas/{es,ca,en}.json` (1074 claves por idioma, paridad
verificada por `pruebas_i18n.py`). Los textos de reserva del HTML están completos para que
la sección no quede a medias si i18n no llega a cargar.

### 13.7 Universo del libro (bloque 2)

- **Personajes, Lugares y Objetos**: mismos campos (nombre, descripción, notas).
  Unicidad por categoría y libro; la edición no crea duplicados.
- **Cronología**: `cuando` (referencia textual libre) + `t` (posición relativa,
  entera, puede ser negativa). `linea_temporal()` devuelve el orden y las
  posiciones repetidas. No se generan fechas a partir del texto.
- **Relaciones**: `editar_relacion` y `borrar_relacion`; no se permiten entre
  libros distintos ni duplicadas; al borrar un elemento se limpian las suyas.
- **Documentación**: `guardar_documento` guarda en `UPLOAD_FOLDER` (nombre
  único uuid + `secure_filename`, límite 32 MB, rechaza vacíos) y registra en
  `escritor_documentos.json` con propietario, libro, elemento y tamaños.
  `ruta_documento` comprueba propietario y libro antes de servir.
- **Búsqueda**: `buscar(usuario, libro_id, texto)` sobre elementos, capítulos,
  notas y documentos del libro, con fragmento de ±40 caracteres y total.

### 13.8 Universo Manuscrito (bloque 3)

- **Partes**: `crear_parte`, `editar_parte`, `ordenar_partes(usuario, libro,
  ids)` (valida que la lista completa corresponda al libro) y `borrar_parte`.
  Borrar una parte **no borra sus capítulos**: quedan con `parte = None`.
- **Capítulos**: crear con o sin parte, editar, `ordenar(que='capitulos')` y
  borrar. El contenido se guarda **tal cual** (sin normalizar) hasta
  `LIMITE_TEXTO`.
- **Protección del texto en el frontal**: `editor` centraliza el estado;
  `vaciarEditor()` guarda lo pendiente y `navegarSeguro()` envuelve cualquier
  cambio de capítulo, universo o libro. Si el guardado falla **el texto se
  queda en pantalla** y se avisa (`esc_no_pierdes_texto`); nunca se cambia de
  vista sobre texto sin guardar.
- **Autoguardado**: 1,5 s de espera, `_contador` para que la última petición
  gane sobre las anteriores.
- **Notas**: asociables a libro, **parte** o capítulo. `editar_nota` usa el
  marcador `AUSENTE`: clave ausente = no se toca; clave vacía = se vacía.
- **Versiones**: guardan el contenido real; al recuperar, el estado anterior se
  guarda como versión («antes de recuperar»), de modo que recuperar es
  reversible. Versiones inexistentes → 400; ajenas → 404.

### 13.9 Asistente e IA (bloque 4)

- **Análisis local** `analisis_local(usuario, libro_id)`: cifras reales
  (palabras, caracteres, media, capítulo más largo, vacíos, elementos por
  tipo, versiones…). Sin motores IA.
- **Continuidad local** `continuidad_local(usuario, libro_id)`: hallazgos con
  `codigo`, `mensaje` y `donde` — `capitulo_vacio`, `posicion_repetida`,
  `sin_posicion`, `nota_rota`, `nombre_repetido`, `relacion_huerfana`.
  Lista vacía cuando no hay nada que avisar.
- **Punto único de IA**: `preparar_ia(usuario, libro_id, funcion, entrada)`
  con `FUNCIONES_IA = ("consulta", "resumen", "mejorar")`. Valida modo
  privado → motivo `privado` (403), función → `funcion` (404), libro → `libro`
  (404 uniforme), entrada → `vacio` (400) y longitud → `largo` (400).
- **Contexto**: `contexto_libro(usuario, libro_id, limite)` construye el
  contexto SOLO con datos de ese libro y lo recorta al límite (6000 por
  defecto). `contexto_libro` de un libro ajeno devuelve cadena vacía.
- **Motor**: la ruta usa `groq_chat` (proveedor LLM ya existente en
  LibraryDS). Sin clave → **503** con `sin_motor: true` e instrucciones;
  con clave pero sin respuesta → 502. **Nunca se simula una respuesta.**
- **Modo privado**: 403 + `bloqueado: true` ANTES de preparar cualquier cosa,
  en las tres funciones. El análisis y la continuidad locales no salen del
  entorno y siguen operativos con el modo activo.

### 13.10 Persistencia, privacidad y seguridad (bloque 5)

- **Almacenes**: los siete ficheros JSON de Escritor
  (`libros`, `elementos`, `relaciones`, `manuscrito`, `documentos`,
  `config`, `auditoria`), todos en `LDS_DATOS`, con escritura atómica
  (temporal + `rename`) y permisos **0600** garantizados por
  `asegurar_permisos()`.
- **Integridad**: `integridad(usuario)` → `GET /api/escritor/integridad`
  informa de legibilidad, permisos y referencias propias; **no repara el
  contenido** (solo corrige permisos).
- **Copias**: `respaldo()` / `GET|POST /api/escritor/respaldo(s)` copian los
  almacenes a `LDS_DATOS/respaldos_escritor/<fecha>/` (ficheros 0600,
  directorio 0700) y rotan las últimas 5 por `mtime`. El listado no contiene
  rutas del servidor.
- **Exportación**: `exportar_usuario(usuario)` →
  `GET /api/escritor/exportar`, JSON `libraryds-escritor` v1 con libros,
  elementos, relaciones, manuscrito (contenido real incluido), documentos por
  registro, modo privado y auditoría propia. Descarga con
  `Content-Disposition: attachment`.
- **Borrado total**: `borrar_todo_usuario(usuario)` exige
  `{"confirmar": "BORRAR"}`; borra solo registros del propietario y los
  ficheros de sus documentos (comprobando `realpath` dentro de la carpeta de
  documentos) y deja la cuenta intacta.
- **Auditoría**: `auditar()` → `escritor_auditoria.json` (500 eventos, rotados);
  `GET /api/escritor/auditoria` devuelve solo lo propio (máximo 100). Se llama
  siempre fuera de `auth._lock` (no reentrante).
- **Entrada**: `cuerpo_valido()` + `LIMITE_CUERPO` (40 MB) + `limite_ids()`
  (≤ 500 textos) aplicados DESPUÉS de `_proteger` (401 manda); el límite real
  de cada campo lo dice su ruta con su mensaje claro.

### 13.11 Estado

Implementado: **bloques 1–5 de 6** (acciones 001–150). Pendiente: bloque 6
(151–180, acabado).

---

## 14 · Capa de calidad «No AI Slop» sobre los informes de Análisis IA (v3.17.0)

`backend/calidad_ia.py`. Segunda pasada **local** que revisa los TEXTOS del
informe de la pestaña «Análisis IA» (`POST /analyze-ia`) antes de presentarlos.
No es un motor independiente ni duplica la IA: se apoya en lo que el informe
ya trae y **no hace ninguna llamada a proveedores** (coste cero, sin clave,
sin latencia añadida).

**Punto de integración**: `analyze_ia()` en `app.py`, después de construir el
resultado (incluida la segunda opinión LLM, si la hay):

```python
resultado, calidad = calidad_ia.revisar_informe(resultado, texto,
                                               lds_i18n.actual())
resultado['calidad'] = calidad
```

en un `try/except` con degradación segura: si la capa falla,
`calidad = {'revisado': False, 'cambios': 0}` y el informe original se
presenta tal cual.

**Qué revisa** (patrones con nombre, por idioma es/ca/en, evaluados EN
CONTEXTO — no hay listas rígidas de palabras prohibidas):

| Código | Patrón | Acción |
|---|---|---|
| `relleno` | muletillas de apertura/cierre («cabe destacar que», «it's worth noting that») | corte mínimo; si la frase entera es relleno y el campo quedaría vacío, se conserva el original |
| `grandilocuencia` | importancia hinchada sin hecho («desempeña un papel fundamental») | corta la cláusula; conserva el hecho concreto |
| `metadiscurso` | frases que le dicen al lector qué pensar («como se puede ver») | corte mínimo con guarda de sustancia |
| `revelacion` | montaje de falsa profundidad («lo que la mayoría omite:») | corta el montaje, mantiene la afirmación |
| `atribucion` | fuentes sin nombre («los expertos coinciden») | **matiza**: «(atribución no verificable en el documento)»; nunca inventa fuente |
| `no_fundamentada` | cifras citadas (% o año) que no están en el documento | **matiza**: «(cifra no localizada en el documento; revísala)»; nunca endurece la afirmación |
| `superficial` | cláusulas en gerundio que fingen explicar («…, mostrando el compromiso») | corta la cláusula si no aporta datos |
| `binaria` | «no es X, es Y» | deja la Y |
| `intensificador` | adverbios vacíos al abrir frase | corte si queda sustancia |
| `repeticion` | frase literal repetida en el mismo campo | elimina la copia |

**Reglas de seguridad** (del principio No AI Slop): cambios mínimos; un campo
nunca queda vacío; si la revisión no mejora nada, el texto original se
conserva sin cambios (y sin contar cambios); las mediciones del propio
análisis (rangos, medias) NO se tocan — solo las cifras con forma de cita.

**Interfaz**: cuando `calidad.cambios > 0` el frontal pinta una nota honesta
(`ia_calidad_nota`, es/ca/en) que dice cuántas mejoras hubo y que las cifras
del análisis no cambian. Sin cambios, ninguna nota.

**Pruebas**: `backend/pruebas_calidad_ia.py` (36: informe bueno conservado,
genérico mejorado, superficial depurado, no fundamentada matizada, tres
idiomas, degradación segura, ruta real) y `pruebas_frontend/calidad_ia.js`
(12: nota aparece/desaparece según `cambios`, traducida en es/ca/en, paridad
de claves).

---

## 15 · OCR local: estado, bloqueo real y procedimiento (v3.17.1)

`backend/ocr_local.py` mantiene **dos caminos** para leer documentos:

1. **Motor universal** (Tesseract, ya instalado): funciona hoy. Cubierto por
   `pruebas_ocr_flujo` (22), `pruebas_ocr_orquestador` (81),
   `pruebas_ocr_backend` (18) y `pruebas_ocr_local` 13.2/13.3/13.3b.
2. **RapidOCR sobre ONNX** (`rapidocr-onnxruntime`): **no instalable en este
   entorno**.

### Bloqueo exacto medido el 14/11/2026

| Dato | Medición |
|---|---|
| Intérprete | Python 3.14.7 (`/usr/local/bin/python3`) |
| `onnxruntime` | `pip index versions` → «No matching distribution found» (no hay rueda cp314) |
| `rapidocr-onnxruntime` | `pip install --dry-run` → `ResolutionImpossible`; la última versión resoluble es la 1.2.3 (`requires_python` < 3.13 en las nuevas) |
| Dependencias con rueda compatible | opencv-python, shapely, pyclipper, PyYAML, six, tqdm, Pillow, numpy 2.5.2, pypdfium2 5.13 |
| Ya resuelto por el sistema | `pypdfium2` (renderizado de PDF), Pillow (imagen), numpy |

**Coste si en el futuro se desbloquea:** rueda de ~14 MB con modelos incluidos,
más opencv-python (~90 MB) y ~200 MB instalados; RAM de 0,3–0,9 GB por motor
según las notas de `ocr_local.py`. Sin `onnxruntime`, la ruta RapidOCR queda
desactivada por configuración y la aplicación **degrada de forma honesta**
(pruebas 13.2, 13.3, 13.3b).

### Decisión

No se instala. Dos caminos futuros, ambos a valorar por el propietario:

1. Esperar a que `onnxruntime` publique ruedas para cp314 (entonces
   `pip install rapidocr-onnxruntime` resolverá solo).
2. Un intérprete Python 3.13 exclusivo para el motor OCR (cambio de
   arquitectura: proceso/servicio separado), solo si el OCR local se vuelve
   imprescindible.

### Fixtures de `pruebas_literario` (procedencia verificable)

No están en el repositorio (son documentos del propietario). Viven en
`~/fixtures_lds/` con su `LEEME.txt` de procedencia y se copian a `/tmp`
antes de ejecutar la batería:

```
cp ~/fixtures_lds/lds_doc20.txt ~/fixtures_lds/lds_doc_4_vertices_KDP.txt /tmp/
```

- `lds_doc20.txt`: texto del `.docx` de
  `~/Desktop/Textos_prova/DetectStudio_documento_prueba_errores_20_paginas.docx`
  (legibilidad 64.8/100 con `_legibilidad_fernandez`, la referencia de la
  prueba).
- `lds_doc_4_vertices_KDP.txt`: texto del PDF corregido
  `~/Documents/Codex/2026-08-17/…/tmp/render-kdp/El_Salto_Bueno_KDP_6x9_corregido.pdf`
  (novela «Los cuatro vértices del corazón — El salto»), con tres reparaciones
  mecánicas de artefactos de extracción descritas en el `LEEME.txt` de
  `~/fixtures_lds/` (índice, encabezados «Capítulo N», formato «HH:MM»).

---

## 16 · Credenciales y saneamiento de paquetes (v3.17.1, 14/11/2026)

### 16.1 Dónde vive cada credencial

| Credencial | Ubicación | Permisos | La consume |
|---|---|---|---|
| NVIDIA (fichero) | `backend/secrets/lds_nvidia_key`, resuelto como `<LDS_DATOS>/secrets/lds_nvidia_key` | 0600 | `editorial_analisis`, `literario_analisis` (vía `clave_nvidia`) |
| NVIDIA (Llavero) | entrada genérica `ia_nvidia` del Llavero de macOS | las del sistema | `ocr_orquestador.nvidia_disponible()` (OCR profundo) |
| Groq | `backend/config_ia.json` → `groq_api_key` | 0600 | IA de Escritor |

Orden de resolución (`clave_nvidia.py`): variable `LDS_NVIDIA_CLAVE`,
alternativa `NVIDIA_API_KEY`, y después el fichero privado. **Ninguna
credencial aparece en el frontal, en los informes ni en la documentación.**

### 16.2 Reglas de saneamiento aplicadas

Un paquete de recuperación contiene **código**, nunca datos ni credenciales:

```
excluir: backend/uploads/  backend/datos/  backend/secrets/
         backend/config_ia.json  backend/usuarios.json
         backend/sesiones.json  backend/free_prueba.json
         *.bak  *.backup  *.pyc  __pycache__  .DS_Store
```

Verificación obligatoria tras empaquetar (las dos, no basta una):

```bash
find <paquete> -name 'lds_nvidia_key' -o -name 'config_ia.json' \
     -o -name 'usuarios.json' -o -name 'sesiones.json' -o -name 'free_prueba.json'   # → 0
cd <paquete> && shasum -a 256 -c MANIFEST_SHA256.txt                                   # → todas OK
```

### 16.3 Barrido de `.tar.gz` históricos

Los `.tar.gz` de `.backups/` se revisan con `tar -tzf <archivo> | grep -E
'config_ia\.json|usuarios\.json|sesiones\.json|secrets/'`. Los que dieron
positivo (contenían la clave Groq vigente) se **saneados por repack**:
extraer a un directorio temporal, borrar los ficheros de credenciales y datos,
volver a empaquetar, verificar y sustituir. Los datos legítimos permanecen en el
árbol de trabajo.

---

## 17 · Capa de calidad «No AI Slop» con perfil literario (Escritor, v3.18.0)

`backend/calidad_escritor.py`. Segunda pasada **local** sobre la respuesta que
el motor IA de Escritor devuelve en `POST /api/escritor/ia/<funcion>`
(consultas, resumen y mejora). **No duplica el motor de calidad:** importa
`calidad_ia` y reutiliza sus primitivas (`_frases`, `_palabras_clave`,
`_limpiar_bordes` —con el nuevo parámetro `conservar_coma=False`—, `_sustancial`,
`RELLENO`, `GRANDILOCUENCIA`, `ATRIBUCION`).

### Reglas literarias (además de las compartidas)

| Código | Patrón | Acción |
|---|---|---|
| `relleno` | muletillas de apertura/cierre (compartidas + literarias) | corte mínimo conservando el contenido |
| `cliche_emocional` | metáforas hechas («un torbellino de emociones») | corta la cláusula; la frase sigue legible |
| `abstraccion_vacia` | reflexiones que valdrían para cualquier texto | corta quedándose con los datos concretos |
| `prosa_violenta` | intensidad sin hecho («el silencio gritaba») | **solo señala**: cortar deja prosa rota |
| `adverbios_cadena` | 3+ adverbios en «-mente» en una frase | **solo señala**: puede ser voz del autor |
| `repeticion` | frase literalmente duplicada | elimina la copia |
| `atribucion` | fuente sin nombre | matiza («atribución no verificable…») |

### Límites obligatorios

- **No modifica el manuscrito ni el texto del usuario**: solo la respuesta que
  la aplicación genera.
- **No corta la repetición deliberada** ni uniforma la voz.
- Un campo nunca queda vacío; si la revisión no mejora nada, el texto original
  se devuelto intacto y `cambios` es 0 (los avisos sin cambio se publican igual
  en `hallazgos`, sin tocar el texto).
- Cada hallazgo va etiquetado `tipo: "defecto"` (se corrigió) o
  `tipo: "valoracion"` (solo se señala: puede ser voz del autor), y `avisos`
  es el número de hallazgos publicados (v3.21.0).
- **Sin duplicados** (v3.21.1): un aviso con el mismo código y el mismo
  fragmento se publica una sola vez; los cambios reales se siguen contando en
  `cambios`. Todas las rutas —incluida la degradación segura— devuelven el
  payload con la misma forma (`avisos` siempre presente).
- Degradación segura: si la capa falla, la respuesta original se presenta y
  `calidad.revisado` es `false`.
- Coste cero: ninguna llamada a proveedores.

### Interfaz (v3.18.0, ampliada en v3.21.0)

`frontend/escritor.js` → `notaCalidad(caja, calidad)` añade un párrafo
`.esc-ia-calidad` cuando hay algo que contar, traducido con
`esc_calidad_titulo` / `esc_calidad_nota` (es/ca/en). Desde v3.21.0 ese panel
también lista, separados:

- **defectos** (`esc_calidad_defectos_titulo`, «Mejoras aplicadas»): cada
  hallazgo con su fragmento original y el resultado (`antes → despues`);
- **valoraciones** (`esc_calidad_valora_titulo`, **«Pueden ser
  intencionados»**): las señales con su `motivo` (ya traducido por el backend,
  claves `lit_*`) y su fragmento. Nunca se pintan como error ni como orden de
  corrección.

Todo se pinta con `textContent` (el texto viene de un motor IA) y el panel se
**reemplaza** en cada consulta (no se acumula). Si no hay defectos ni señales,
no se añade nada. El código del panel vive entre los marcadores
`NOAISLOP-PANEL-INICIO/FIN` para poder probarlo sin jsdom
(`pruebas_frontend/calidad_escritor_senales.js`).

En Análisis IA la nota equivalente es `ia_calidad_*`.

---

## 18 · Importación de hojas de cálculo (CSV, XLSX, ODS — v3.18.0)

`backend/hojas.py` (biblioteca estándar: `csv`, `zipfile`, `xml.etree`).

| Formato | Cómo se lee | Salida |
|---|---|---|
| `.csv` | `csv.Sniffer` detecta separador (`,` `;` tabulador `|`) | una línea por fila, celdas separadas por tabulador |
| `.xlsx` | ZIP + XML: `xl/sharedStrings.xml` (cadenas), `xl/worksheets/sheetN.xml` (celdas `t="s"`, numéricas y `inlineStr`), nombres de hoja de `xl/workbook.xml` | `── <hoja> ──` y una línea por fila |
| `.ods` | ZIP + `content.xml`: `table:table`, `table:table-row`, `table:table-cell` (texto, `office:value`, columnas repetidas) | `── <hoja> ──` y una línea por fila |

- Integrado en `_extraer_texto_archivo()` (`backend/app.py`), así que una hoja
  subida se comporta como cualquier documento: **Corrección, Traducción,
  Análisis Literario y Análisis Editorial** la leen sin saber su origen.
- El archivo original **no se modifica** (se trabaja sobre una copia).
- Límite de seguridad: 200 000 celdas; por encima, truncado honesto con aviso.
- Errores claros (ValueError) ante archivos vacíos, corruptos o formatos no
  soportados.
- Selector de archivo del frontal: `.txt .md .csv .xlsx .ods .docx .pdf .rtf
  .odt` e imágenes.

---

## 19 · Servicios externos, catálogo de modelos y límites (v3.18.1)

### 19.1 Catálogo de modelos (`backend/modelos_ia.py`)

Verificado el 15/11/2026 contra `GET https://integrate.api.nvidia.com/v1/models`
(solo metadatos: **no consume cuota de chat**):

| Identificador | Existe | Visión | Texto | Nota |
|---|---|---|---|---|
| `stepfun-ai/step-5-preview` | ✔ exacto | ✔ (medido en OCR profundo) | ✔ | razonamiento: necesita presupuesto amplio de tokens |
| `nvidia/nemotron-3.5-super-vl-120b-a12b` | ✔ exacto | ✔ (VL) | ✔ | sin prueba real (coste 0 €) |
| `deepseek-ai/deepseek-v4.1-flash` | ✔ exacto | — | ✔ | orientado a texto/velocidad; sin prueba real |

Selección: `nvidia_modelo_texto` y `nvidia_modelo_vision` en `config_ia.json`
(0600). `fijar()` rechaza cualquier modelo fuera del catálogo y la visión en
modelos sin esa capacidad. Los tres motores (Editorial, Literario, OCR profundo)
leen el modelo **en el momento de la llamada**: ya no hay identificadores fijos
en el código.

### 19.2 Servicios externos (`backend/servicios_externos.py`)

Todos **sin clave y sin tarjeta**; endpoints leídos del código de DetectStudio.
**Desactivados por omición**: el motor actual de cada función no cambia.

| Servicio | Endpoint | Dónde se usa en LibraryDS | Límites tenidos en cuenta |
|---|---|---|---|
| Vireonix | `https://vireonix.ai/v1/chat/completions` (modelo `auto`) | alternativa de Escritor IA cuando Groq falla (patrón de DetectStudio) | cuota horaria verificada en `/api/limits`: 20 M tok/h entrada, 200 k/h salida, reinicio horario, `temporary: false` |
| PixelSter | `https://ahm7xmakki.com/api/tti` y `/api/pti` | alternativa en `/imagen/generar`; degrada a Pollinations | sin endpoint de límites conocido → desactivado por omición |
| AHM7xMakki VisionChat | `https://ahm7xmakki.com/api/imgchat` | motor de visión alternativo del OCR profundo (`ocr_profundo_motor`) | ídem |
| ClipSnap | `https://api-img.clipsnap.com/image/generate-workflow` (multipart: `image`, `prompt`, `workflow_key`, `model`) | alternativa en «Restaurar foto» / «Restaurar + color»; degrada a PIL | ídem |

Activación (una por una, solo administrador, `config_ia.json` 0600):
`vireonix_activo`, `pixelster_activo`, `imagen_motor` = `pixelster`,
`ahm7x_activo`, `ocr_profundo_motor` = `ahm7x`, `clipsnap_activo`.

**Peticiones por bloques**: los textos se reparten en bloques de 6000
caracteres (`_MAX_CARACTERES_BLOQUE`) y cada bloque es una petición
independiente, para no acercarse a los límites de entrada.

### 19.3 Límites de los motores gratuitos ya integrados

| Motor | Límite | Dónde está implementado |
|---|---|---|
| MyMemory | 4000 caracteres por petición; solo pares de `MYMEMORY_PARES` | `backend/traductor.py` (`LIMITE_GRATUITO`, degradación honesta sin gastar la petición) |
| Groq | 30 peticiones/min · 1000/día · 8000 tokens/min · 200 000/día (fuente: tabla Free de la documentación de Groq) | contador propio pendiente (fase 2 de la infraestructura central) |
| NVIDIA | sin límites publicados; ~40 RPM observado | `backend/modelos_ia.py` (nota en la ficha) |
| Pollinations | sin clave; motor por omición para imágenes | `backend/app.py` |
| Stirling PDF | autoalojado, **desactivado** hasta que el administrador configure la URL | `backend/stirling.py` |

### 19.4 Regla económica permanente (coste adicional 0 €)

Ningún endpoint cuya economía no sea verificable se usa por omición. La
comprobación de Vireonix se hace contra `/api/limits` **sin enviar contenido**
(`servicios_externos.estado_vireonix()`), que es la única forma de verificar
cuota gratis. La política por defecto del registro compartido será
`SOLO_GRATUITO` con presupuesto máximo diario `None`.

---

## 20 · Groq: integración y lecciones de DetectStudio (v3.18.2)

`app.groq_chat()` es el punto único de salida a Groq. Proveedor usado por:
Escritor IA (consultas, resumen, mejora), la segunda opinión de «Análisis IA»
(`usar_groq`) y el asistente de «Consultas IA». La clave la guarda el
administrador en `config_ia.json` (0600) o en `GROQ_API_KEY`; **nunca viaja al
navegador**.

Recuperado de `DetectStudio/core/motor_ia.py` (leído el 15/11/2026):

| Mecanismo de DetectStudio | En LibraryDS v3.18.2 |
|---|---|
| `User-Agent: DetectStudio/1.0` (la API rechaza el de Python con 403 de Cloudflare) | ✔ User-Agent de navegador en `groq_chat()` |
| `reasoning_effort: none`, `reasoning_format: hidden` | ✔ con reintento sin esos campos si el modelo responde HTTP 400 |
| `MAX_PETICIONES_GROQ_ANALISIS = 5` (presupuesto por análisis) | no aplica: las llamadas son de un solo turno y con entrada acotada |
| `TAMANO_BLOQUE = 2200` (textos largos por bloques) | no aplica: la entrada de Escritor está limitada a 4000 y el contexto de consultas a 6000 |
| Credencial en el **Llavero** (`security find-generic-password`) | `config_ia.json`/entorno (convención de LibraryDS, 0600) |
| Medición por petición (modelo, estado, tokens) | ✔ auditoría con motor y duración en Escritor IA (sin contenido) |
| `EstadoTarea` persistente | la auditoría de Escritor ya rota eventos |

Modelo por defecto: `llama-3.1-8b-instant`. Parámetros: `temperature` 0.3,
`max_tokens` 700, timeout 20 s. Pruebas: `backend/pruebas_groq.py` 21/21
(simulando `urlopen`: **ninguna llamada real**).

---

## 21 · Despliegue en OuiHeberg (procedimiento verificado, v3.18.2)

| Aspecto | Realidad comprobada |
|---|---|
| Transporte | SFTP (`gm59-mrs.ouiheberg.com:2022`), usuario del servicio #75382, contraseña del Llavero mediante `SSH_ASKPASS` (nunca escrita en ficheros ni en logs) |
| Rutas remotas | `/LibraryDS-OuiHeberg/` (código) y `/datos/` (usuarios, sesiones, `config_ia.json`, `secrets/`, `cache_ia`, eventos, subidas) |
| Backup | `get -r` de `backend/`, `frontend/`, raíz y `/datos/` a una carpeta `0700` fuera del repo, con `MANIFEST_SHA256.txt` verificado |
| Conjunto a transferir | diff por SHA-256 entre el repositorio y el backup: **solo lo que cambia** (v3.18.2 = 3 ficheros) |
| Verificación | descarga de cada fichero transferido y comparación SHA-256 |
| Activación | el servidor **recarga al sobrescribir un `.py`** (verificado: `/escritor.js` pasó de 404 a 200 sin tocar OuiPanel). Si una versión no se activara, el reinicio en OuiPanel lo resuelve |
| Comprobación de activación | una ruta que **solo existe en el código nuevo** (`/escritor.js` → 200) más `/health` y la API con sesión real |
| Reversión | devolver los ficheros cambiados desde la copia y verificar por SHA-256 |

**Lección registrada**: no basta `/health` para demostrar la versión en memoria
(lee `version.txt` del disco). La prueba de activación es el **comportamiento**
de una ruta nueva.

---

## 22 · Escritor profesional (v3.19.0)

### 22.1 Calidad del manuscrito (`backend/calidad_manuscrito.py`)

Segunda capa LOCAL sobre el texto de los capítulos. Reutiliza `calidad_ia`
(frases, palabras clave, limpieza) y los criterios literarios de
`calidad_escritor` (clichés, abstracciones vacías, prosa intensa).

| Código | Señal | Qué hace |
|---|---|---|
| `cliche` | expresión hecha o abstracción vacía | señala con contexto |
| `frase_vacia` | frase sin dato ni imagen | señala |
| `repeticion_cercana` | misma palabra de contenido a <25 palabras | señala |
| `adjetivos_acumulados` | 4+ palabras con sufijo adjetival, o cadena de 3+ separadas por comas | señala |
| `ritmo_artificial` | 4+ frases seguidas con longitud casi idéntica | señala |
| `exclamaciones_excesivas` | 3+ signos en un párrafo | señala |
| `dijo_repetido` | 4+ «dijo» en un párrafo | señala |
| `adverbios_cadena` | 3+ adverbios en -mente | señala |
| `salto_tono` | el registro dominante de un fragmento desaparece en el siguiente | señala |

**No modifica el manuscrito.** El usuario aplica su propia corrección
(`POST /api/escritor/libros/<id>/capitulos/<id>/aplicar` con `original` y
`nuevo`): la ruta comprueba que el fragmento original aparece **exactamente una
vez**, guarda una versión («antes de aplicar una sugerencia de calidad») y solo
entonces sustituye. `POST /api/escritor/libros/<id>/calidad/descartar` marca un
hallazgo como revisado (no vuelve a aparecer).

### 22.2 Planificación

`escritor.py`: `ESTADOS_CAPITULO` y `escenas_validas()`. Cada capítulo puede
llevar `estado` y `escenas` [{titulo, objetivo, resumen, personajes, lugares,
eventos}]. `editar_capitulo` solo actualiza los campos que recibe: planificar no
toca el texto y editar el texto no toca la planificación.

### 22.3 Biblia del libro (`backend/fichas.py`)

Campos por tipo (personaje: rasgos, personalidad, motivaciones, objetivos,
evolución, primera aparición; lugar/objeto: rasgos, historia, relevancia;
evento: detalle, consecuencias; documentación: resumen, detalle). Límite de
2000 caracteres por campo, 12 campos, recorte en lugar de error. Los campos no
definidos se ignoran.

### 22.4 Comparación (`backend/diferencias.py`)

`difflib.SequenceMatcher` sobre líneas, agrupado en bloques (igual / añadido /
quitado) con recuento. Se usa desde
`GET /api/escritor/libros/<id>/capitulos/<id>/comparar?desde=<id>&hasta=<id|actual>`.

---

## 23 · FreeLLMAPI independiente y Administración IA (v3.20.0)

### 23.1 FreeLLMAPI independiente

Implementación de instancia propia de FreeLLMAPI para LibraryDS, con características:

- **Despliegue**: Ejecución local en `127.0.0.1:31415` (D-031)
- **Bootstrap automático**: `flm_arranque.py` arranca el servicio y sincroniza tokens
- **Modelo por defecto**: `meta/llama-3.2-90b-vision-instruct` si no está configurado

**Configuración**:
- Ficheros: `flm_arranque.py` (raíz), `backend/flm_admin.py`, `backend/cadena_ia.py`
- Arranque automático: **enganchado en `backend/app.py`** (v3.20.1), no en
  `wsgi.py` — porque `wsgi.py` no viaja en ningún paquete de despliegue y el
  hook quedaba huérfano. Se carga `flm_arranque` por su ruta exacta con
  `importlib` y con `try/except` total: un fallo del router nunca impide
  arrancar LibraryDS.
- Bootstrap credentials: `~/.secrets/libraryds-flm-bootstrap.json`

> **OPERATIVO (v3.20.2, verificado contra el router real):** el runtime está en
> el árbol y en el paquete: `bin/node` (Node 24.20.0 **linux-x64**, ELF),
> `freellmapi/server.mjs` (0.16.3, con el servidor empaquetado),
> `freellmapi/arrancar.mjs`, `freellmapi/client-dist/` y
> `freellmapi/node_modules/` completo (**`bindings` incluido**; sin él
> `better-sqlite3` no carga), con el binario nativo ABI 137.
>
> **`server.mjs` NO es un punto de entrada**: expone `startServer()`,
> `getDb()`, `getUnifiedApiKey()` y `ensureSessionToken()`. `node server.mjs`
> sale con código 0 sin escuchar (esa era la causa de los «arranques
> silenciosos»). `freellmapi/arrancar.mjs` lo invoca y publica el **puerto
> real** en `freellmapi/puerto-real.txt`, porque `listenWithScan` sube de puerto
> si el preferido está ocupado. Detalle:
> `VERIFICACION-AUDITORIA-v3.20.2.md`.

### 23.2 Cadena de fallo IA

Implementación configurable en `backend/cadena_ia.py` con secuencia:

1. FreeLLMAPI local (`127.0.0.1:31415`)
2. Groq (si está configurado en `config_ia.json`)
3. Motor local (fallback final)

**Características**:
- Validación de loopback: solo URLs `127.0.0.1:*` aceptadas
- Modelo actual en `cadena_ia.resumen` para seguimiento
- `modelo_para_chat()` filtra catálogos obsoletos
- `probar_chat()` itera candidatos automáticamente

### 23.3 Interfaz de Administración IA

Tres secciones reales en `/admin/ia`:

#### 23.3.1 Tiempo real
- Estado del sistema: conexión, modelo activo, versión
- Monitoreo en tiempo real con actualizaciones cada 5s
- Indicadores visuales de actividad y estado

#### 23.3.2 Control
- Selección de modelo del catálogo
- Prueba de chat con mensajes de ejemplo
- Sincronización automática de tokens

#### 23.3.3 Gestión
- CRUD de claves API (añadir, editar, eliminar)
- Gestión de proveedores (Groq, NVIDIA, etc.)
- Exportación de configuración

**Validación**:
- Loopback check: solo `127.0.0.1:*` permitido
- 39/39 pruebas backend pasadas
- 20/20 pruebas frontend pasadas
- i18n: paridad es/ca/en con 6 claves nuevas

### 23.4 API de backend

Endpoints implementados en `/api/admin/ia/*`:

- `GET /api/admin/ia/estado`: estado del sistema
- `GET /api/admin/ia/control`: modelos disponibles
- `GET /api/admin/ia/catalogo`: catálogo completo
- `GET /api/admin/ia/claves`: claves configuradas
- `POST /api/admin/ia/probar`: prueba de chat
- `DELETE /api/admin/ia/claves/<id>`: eliminar clave

**Seguridad**:
- Validación de origen (loopback)
- Tokens gestionados por `flm_admin.py`
- Sin exposición de claves al frontend

### 23.5 Despliegue y verificación

**Proceso**:
1. Build y transferencia via SFTP
2. Verificación SHA-256 de todos los ficheros
3. Bootstrap credentials generadas y subidas
4. Versión actualizada a 3.20.0

**Resultado**:
- Producción: v3.20.0 transferida (143/143) y verificada
- Coste: 0 € (proveedores gratuitos)
- Compatibilidad: integración total con existente

---

## 18 · Módulos nuevos y estado de los motores (v3.20.23, 21/11/2026)

| Módulo | Qué es | Notas |
|---|---|---|
| `backend/prompt_idioma.py` | Heurística «¿el prompt ya está en inglés?». **Módulo hoja** (sin dependencias de LibraryDS) | nació del fallo crítico `NameError: _es_ingles` que dejaba `POST /imagen/generar` en HTTP 500. La usa `app.py` (como `_es_ingles`) y `traductor.traducir_prompt_generador()`, sin que ninguno importe al otro |
| `backend/fixtures.py` | Busca los documentos de referencia de las baterías | orden: `/tmp/<nombre>` → `~/fixtures_lds/<nombre>` (su sitio estable, con `LEEME.txt` de procedencia). Si no están, la batería **omite** esos grupos con un mensaje claro (convención `omitida=True`), no falla |
| `backend/motor_argos.py` (ya existente) | Traducción local con `ctranslate2` + `sentencepiece` (sin torch ni stanza) | estado real: **operativo con el par en→ca** (instalado y medido). Los pares que necesita Novedades (es→en, es→ca) **no** se pueden cubrir: el único paquete publicado de es→en trae `bpe.model` (subword-nmt), no `sentencepiece.model`; es→ca no está publicado |

### Respaldo de traducción de Novedades (v3.20.23)

`novedades._traducir_uno()`: **MyMemory primero** (gratuito, con cuota) y, si falla
—HTTP 429 por cuota agotada, el caso que denunció el propietario—, **Argos local**
para los pares que tenga instalados. Si ningún motor puede, la viñeta se queda en su
idioma y la API lo dice: campo `aviso_traduccion` + clave i18n `nov_sin_traducir`
(es/ca/en), pintado en el cuadro y en el historial con `role="status"`.

### Fixtures y baterías (v3.20.23)

- `pruebas_literario` y `pruebas_cierre_correccion` leen sus documentos mediante
  `fixtures.leer(...)` (ya no de `/tmp` a secas).
- `pruebas_ocr_backend` resuelve las rutas desde la raíz del repositorio: pasa
  también ejecutada desde `backend/`.
- `pruebas_paddle_ocr_servidor` distingue la limitación de disco: aviso
  «LIMITACIÓN DEL ENTORNO» y **código de salida 2** (no ejecutada), distinto de 1
  (fallo real). Códigos: 0 = hecha · 1 = fallo real · 2 = no ejecutada por entorno.
- `pruebas_vision_imagen` comprueba las claves i18n reales (`consultas_cab_analisis`,
  `consultas_cab_local`, traducidas en es/ca/en) en lugar de literales obsoletos.

---

## 19 · Identidad de la cuenta y candado (v3.20.24, 22/11/2026)

- La identidad de una cuenta es su **`id`** (`u_…`, no cambia nunca), no su nombre.
  Las sesiones lo llevan desde siempre en `usuario_id`.
- `renombrar_usuario(usuario_actual, nuevo_nombre, id_cuenta=None)`: acepta como
  «ya es el suyo» el nombre que ocupa la propia cuenta (comparado por `id`), y si
  el nombre de la cuenta no existe porque otra pestaña la renombró hace un
  instante, la busca por `id`. Las sesiones se refrescan por `usuario_id`.
- `_cuenta_sesion()` resuelve la cuenta por `usuario_id` cuando el nombre guardado
  en la sesión ya no existe.
- **Candado**: `auth._lock` es un `threading.Lock()` de proceso. Válido para el
  arranque actual de producción (`--workers 1 --threads 4`, todas las peticiones
  son hilos del mismo proceso). Si se aumenta `--workers`, deja de bastar y hace
  falta un candado de fichero (`fcntl`) o de base de datos.
- Pruebas: `backend/pruebas_auth_oauth.py`, grupos 7.3 y 7.7 (concurrencia).

---

## 22 · Correo automático de Novedades, configurable (v3.22.0)

`backend/correo_novedades_auto.py` + hilo demonio arrancado por `app.py`.

| Decisión del administrador | Dónde | Valores |
|---|---|---|
| Interruptor general | `correo_auto.json` | activo sí/no |
| **Hora de salida** | `correo_auto.json` | hora 0-23, minuto 0-59 (hora del servidor) |
| **Cada cuánto** | `correo_auto.json` | modo `dias` (1-30) o `versiones` (1-10 acumuladas) |
| Idioma del correo | `correo_auto.json` | es / ca / en (las viñetas del CHANGELOG se traducen con el motor local; si falla, queda en español) |
| URL pública | `correo_auto.json` | la de los enlaces (baja, logo); la ve y la corrige el administrador |

**Reglas fijas (anti-spam, no configurables a la baja)**
- Nunca dos correos el mismo día, aunque se acumulen dos versiones (suelo de 24 h).
- Si la versión en curso no tiene novedades que contar, no se envía nada.
- Solo cuentas activas con correo y que no estén de baja (respeta el enlace de
  cancelación del propio correo).
- El envío pasa por `correo_envio.enviar_a` (CCO, logo, HTML, resumen honesto).

**Rutas (solo admin)**
- `GET /api/admin/correo/automatico` — estado: configuración, próximo/último
  envío, motivo, destinatarios e historial.
- `POST /api/admin/correo/automatico` — guardar (validado; ante error conserva
  la configuración anterior).
- `POST /api/admin/correo/automatico/probar` — un correo REAL al correo del
  administrador (resultado honesto, nunca simulado).
- `POST /api/admin/correo/automatico/ejecutar` — una ronda ahora (mismas reglas
  que el programador).

**Arquitectura**: hilo demonio en el proceso, correcto para el arranque actual
(`--workers 1 --threads 4`); con más de un worker debe pasar a un cron externo.
El ciclo se protege con un candado de fichero (`correo_auto.lock`, se rompe a
los 15 min), así que dos procesos no ejecutan la misma ronda. Cualquier fallo
queda como evento de seguridad y no interrumpe LibraryDS.

**Pruebas**: `backend/pruebas_correo_auto.py` 43/43 (validación, cuándo toca,
anti-spam, destinatarios, contenido es/ca/en, ciclo honesto, candado, rutas) y
`pruebas_frontend/correo_automatico.js` 21/21 (panel real, escapado del
historial, respuestas honestas, paridad i18n).

### Zona horaria: Barcelona (v3.22.1)

El servidor de OuiHeberg va en **hora GMT** y no trae datos de zona horaria
(`/usr/share/zoneinfo` no existe), así que `ZoneInfo` fallaría allí. La capa
implementa la norma de la UE para España con biblioteca estándar: **CET (+1)**
en invierno y **CEST (+2)** en verano, con el cambio el último domingo de marzo
y de octubre a la 01:00 UTC. Consecuencias:

- La hora que configura el administrador es **su hora de Barcelona**, no la del
  servidor (22:12 de Barcelona = 21:12 UTC en invierno, 20:12 UTC en verano).
- «Cada N días» cuenta **días de calendario** a la hora configurada, no N×24 h:
  el cambio de hora no mueve la salida.
- El panel muestra la zona y las fechas en hora de Barcelona, y el historial
  también.
- El servidor no necesita tzdata ni ninguna dependencia nueva.

---

## 23 · Entregabilidad del correo (v3.23.0)

Cada envío de `correo_envio.enviar_a` añade, junto al texto y al HTML:

| Cabecera | Valor | Para qué |
|---|---|---|
| `Reply-To` | dirección real del remitente | las respuestas llegan a una persona |
| `Auto-Submitted` | `auto-generated` (RFC 3834) | declara que es un aviso automático; evita respuestas de vacaciones |
| `List-Unsubscribe` | `<https://…/api/correo/baja/TOKEN?i=ca>, <mailto:remitente?subject=unsubscribe (usuario)>` | Gmail/Yahoo/Outlook/iCloud muestran el botón «cancelar suscripción»: menos quejas de spam |
| `List-Unsubscribe-Post` | `List-Unsubscribe=One-Click` | el botón funciona **de verdad** (RFC 8058) |

La ruta `/api/correo/baja/<token>` acepta **GET y POST** (el POST lo exigen los
proveedores para el un clic; el GET sigue mostrando la página con «volver a
activarlos»). Guía para el propietario: `GUIA-ENTREGABILIDAD-CORREO.md`.

**Pruebas:** `pruebas_correo_envio.py` 153/153 (9 nuevas: cabeceras, token por
cuenta, POST de baja y marca real de la baja).

### Envío individual (v3.23.1)

`correo_envio._enviar_correo(para, asunto, cuerpo, enlace_baja="", html=None)`
aplica las mismas cabeceras que `enviar_a` (nombre visible, `Reply-To`,
`Auto-Submitted` y `List-Unsubscribe` cuando se pasa el enlace). La ruta
`POST /api/admin/correo/automatico/probar` lo usa con el HTML y el token de
baja del administrador: la prueba es el correo real, no un texto pelado.

### Tabla de usuarios de Administración (v3.23.2)

Maquetación a prueba de desbordes: `table-layout: fixed` con `<colgroup>` de
cinco columnas, `overflow-wrap: anywhere` en todas las celdas, `white-space:
normal` en la de acciones y un envoltorio con `overflow-x: auto` (si algo
fallara, desplaza dentro del cuadro, no fuera). `esc()` escapa además el
apostrofe (`'` → `'`), porque los atributos de esa tabla van entre comillas
simples: sin eso, un usuario o correo con apostrofe podía romper el atributo e
inyectar (encontrado por `pruebas_frontend/admin_usuarios_tabla.js`, 12/12).

### Texto largo dentro de los paneles (v3.23.3)

Las notas de Administración llevan la URI de callback de OAuth dentro de
`<code>`: es una palabra sin espacios y se salía del cuadro en el móvil. Regla
general en `style.css` (`.panel-content p, li, td, code, span, label {
overflow-wrap: anywhere }`, más `code { word-break: break-all }`) para todos los
paneles, no un parche por párrafo. Cubierto por
`pruebas_frontend/admin_usuarios_tabla.js` (15/15).

---

## 24 · `robots.txt` y el sitemap: por qué Google no los leía (v3.23.4)

**Síntoma:** Search Central → Sitemaps → «No se ha podido obtener» desde el
21/11/2026, con el sitemap aparentemente perfecto (XML válido, HTTPS, 200
desde cualquier navegador y desde cualquier red).

**Causa:** `robots.txt` empezaba con `Disallow: /`, que niega todo el sitio, con
`Allow` para unas rutas concretas. El rastreador de **sitemaps** de Google
interpreta ese `Disallow: /` como bloqueo: aunque haya un
`Allow: /sitemap.xml$` más específico, Search Central no obtiene el fichero. Lo
que descartamos antes de tocar nada: red y DNS (accesible desde una tercera
red), cadena SSL (`Verify return code: 0`), redirecciones (0), user-agent de
Googlebot (200), falta de AAAA (no aplaza), ausencia de filtros por IP o UA en
la app.

**Corregido:** robots sin el bloqueo global; se deniegan de forma expresa las 12
rutas privadas (que además devuelven 401) y se permite el resto. El sitemap
lleva `<lastmod>` para que Google sepa cuándo ha cambiado cada URL.
`backend/pruebas_sitemap.py` incluye ahora una batería de regresión que falla
si vuelve a aparecer un `Disallow: /` suelto.

---

## 25 · Formatos de documento que se leen (v3.24.0)

`backend/formatos_texto.py` lee, con biblioteca estándar (ZIP + XML, sin
dependencias):

| Formato | Qué saca | Notas |
|---|---|---|
| `.epub` | texto por capítulos **en el orden de la columna** (spine) | entidades y acentos correctos; el ZIP no manda |
| `.pptx` | texto de cada diapositiva, en orden numérico | cada `a:p` es una línea |
| `.odp` | texto por página de Impress | separa páginas y párrafos |
| `.odt` | texto por párrafos, sin metadatos | sustituye al lector antiguo (una línea + metadatos); si el nuevo falla, se vuelve al antiguo |

Reglas comunes: el archivo original no se modifica; truncado **en vuelo** con
aviso explícito; ZIP corrupto, XML ilegible y documento sin texto dan mensajes
distintos y honestos. Pruebas: `backend/pruebas_formatos.py` 22/22.

---

## 25.bis · EPUB: la estructura no depende de `<p>` (v3.24.1)

Medido el 08/12/2026 con un libro real subido a producción: un EPUB cuyos
párrafos están marcados con `<div>` salía **entero en una línea**. La pantalla
no era el problema (verificado en el navegador: con `white-space: pre-wrap`,
`innerText` pinta los saltos): el texto llegaba al navegador sin ninguno.

`formatos_texto._a_texto_plano` ahora trata **abrir o cerrar una etiqueta de
bloque** (`div`, `h1`-`h6`, `li`, `ul`, `ol`, `blockquote`, `section`,
`article`, `table`, `tr`, `td`, `th`, `dl`, `dt`, `dd`, `br`, `hr`, `pre`,
`header`, `footer`, `aside`, `nav`, `figure`, `figcaption`, `body`, `html`) como
salto de línea, y las etiquetas inline (`i`, `b`, `span`, `a`, `em`,
`strong`…) como espacio. Los comentarios y `<?xml?>`/`<!DOCTYPE>` se eliminan.

Consecuencias: títulos en su propia línea, `<div>` anidados sin duplicar texto y
una línea por párrafo en todos los EPUB, no solo en los que usan `<p>`.

El único caso que no se puede arreglar es un XHTML con el texto **en una sola
línea y sin ninguna etiqueta de bloque**: ahí el fichero ha perdido la
estructura y no hay nada que recuperar.

---

## 26 · Las cuatro vistas del panel Documento (v3.25.0)

El combo VISTAS del ribbon ofrece ahora cuatro vistas. **No duplican el
documento**: `#doc-editor` sigue siendo el texto de verdad; las vistas cambian
cómo se muestra.

| Vista | Qué es | Para qué |
|---|---|---|
| **Documento** (por defecto) | texto de corrido, papel crema, editable | escribir y corregir; es la antigua «Libro» |
| **Libro** | lector de dos páginas con lomo y paso de hoja | leer |
| **Páginas** | el texto con rayado de líneas de página | medir el texto a ojo |
| **Tipografía** | sans-serif, interlineado alto | revisar la forma de la letra |

### Cómo funciona la vista Libro

`aplicarVista('libro')` marca `body.modo-libro`, oculta el editor y pinta
`#libro-marco`. El texto se parte en **tokens** (palabras y saltos, con el mismo
criterio de `<br>`/bloques que `docGetText`, para que no haya dos formas de
entender los párrafos) y se rellena un **medidor oculto** con las métricas
exactas de una página. El relleno es a trozos crecientes (40 tokens, luego
duplicando) y, al pasarse, se afina con **bisección**: las mediciones por
página son del orden de log(tamaño), no una por palabra. Libro de 100.000
palabras ≈ decenas de mediciones.

Paso de hoja: `#libro-hoja` es una hoja única anclada al lomo
(`transform-origin: left center`, `preserve-3d`) con dos caras
(`backface-visibility: hidden`). Al avanzar, el frente es la página derecha
actual y el dorso la izquierda del destino; al retroceder, al revés y partiendo
ya girada. El destino se pinta **debajo** antes de girar, así que la hoja tapa
justo lo que cambia. Con `prefers-reduced-motion` el cambio es instantáneo.

Es vista de **lectura**: `docSetText` (cargar archivo, aplicar una corrección,
traducir) vuelve a paginar si el modo libro está activo, y el texto sigue
guardándose en el editor. Los comentarios y el formato en línea se ven en la
vista Documento.

### Pruebas

`pruebas_frontend/vista_libro.js`: 38 comprobaciones (combo, CSS, y DOM real
con jsdom y `script.js` real). jsdom necesita dos puentes que se declaran en la
prueba: `innerText` (jsdom no maqueta) y `matchMedia` en modo sin animación,
para que el paso de página sea determinista.

---

## 25.bis-2 · Carrera entre la sesión y el diccionario (v3.25.1)

`auth.js` se carga al final, pero responde antes que el JSON de idiomas: si la
sesión se aplicaba primero, los avisos se pintaban con las **claves** en crudo
(`free_aviso_titulo`…). Dos reglas, que valen para cualquier texto que dependa
del idioma:

1. **Traducir al pintar, no al llamar.** Los avisos reciben claves; un único
   observador (`i18n.registrar`) repinta el aviso abierto si el diccionario
   llega tarde o cambia el idioma, y se suelta al cerrar.
2. **Esperar solo cuando se puede.** `i18n.lista()` (nuevo) dice si el
   diccionario está cargado; `conDiccionario(fn)` espera a `i18n.cambiar`
   únicamente si sabe que falta y puede pedirlo. Si i18n no está, es una
   versión sin `lista` o no carga, se pinta igual: nunca una pantalla en blanco.

Medido con el `auth.js` de producción (el aviso salía antes que el diccionario)
y con el nuevo (no sale hasta que llega): `pruebas_frontend/aviso_sesion.js`.

## 25.bis-3 · Dos fallos de la vista Libro que solo se ven en un navegador (v3.25.1)

La vista Libro se midió en un navegador de verdad (Chrome) porque jsdom no
maqueta, y aparecieron dos fallos que las pruebas no veían:

| Fallo | Causa | Arreglo |
|---|---|---|
| El texto se salía de la página | el medidor vivía en el `body`: sus `min(46%, 460px)` resolvían contra otro contenedor (460 px de medidor frente a 416 px de página) | el medidor vive **dentro** del libro abierto, en absoluto: mismos porcentajes, misma caja |
| Al entrar en Libro salía «Página 1 de 1» | la paginación medía con el marco aún `hidden`: 0 px de ancho, y todo cabía | el marco se muestra **antes** de medir; además, entrar en Libro activa el panel Documento (no se lee en un panel oculto) |

Lección para la casa: **un elemento que mide debe vivir en el mismo contenedor
que lo medido**, y **nunca se mide un elemento que está oculto**. Ambas quedan
fijadas en `pruebas_frontend/vista_libro.js`.

---

## 27 · Ver el documento TAL COMO ES (v3.26.0) — estado honesto por formato

Pedido: «que se muestre EXACTAMENTE, no que se parezca». Respuesta por formato,
con el motor que se usa y sus límites reales:

| Formato | Motor | Dónde corre | Qué conserva | Límite honesto |
|---|---|---|---|---|
| `.pdf` | PDF.js (autoalojado) | navegador | el PDF real, página a página | se ve como imagen: el texto se saca con el OCR de siempre |
| `.docx` | docx-preview (Apache-2.0, 75 KB) | navegador | fuentes, tamaños, colores, sangrías, tablas, imágenes, saltos de página | no es Word: el 99 % de los documentos quedan iguales, no todos |
| `.odt` | `maquetar.py` (biblioteca estándar) | servidor, una vez | familia/tamaño/peso/cursiva/color/subrayado/fondos, alineación, sangrías, interlineado, encabezados, tablas (anchos, bordes, fondos), imágenes, saltos, tamaño de página y márgenes | viñetas como lista normal; notas al pie se omiten |
| `.odp` | `maquetar.py` | servidor, una vez | texto de cada diapositiva con su estilo | transiciones y animaciones, no |
| `.pptx` `.xlsx` `.ods` `.epub` | — | — | **se dice que no hay visor y se descarga el original** | roadmap abajo |

### Cómo se decide

La regla de la casa manda: **sin dependencias nuevas y sin instalar nada en el
servidor**. Con eso, hay dos caminos honestos:

1. **Motor de maquetación de verdad en el servidor** (LibreOffice headless, ~1 GB
   y 1–5 s por documento): sería el 100 % para ODT/PPTX/XLSX/DOCX. En el
   alojamiento compartido de OuiHeberg no se puede instalar; si algún día se
   pasa a un VPS, es la mejora natural y está anotada aquí a propósito.
2. **Lo que hay ahora**: para cada formato, el mejor motor que puede ejecutarse
   con lo instalado —PDF.js y docx-preview en el navegador (coste 0 de servidor)
   y `maquetar.py`, nuestro, para ODT/ODP—. Lo que no llegue al 100 % se dice.

### Roadmap por formato (orden por valor/esfuerzo)

1. **XLSX/ODS** → tabla HTML: `hojas.py` ya lee celdas y estilos; sale casi solo.
2. **PPTX** → diapositivas HTML: `formatos_texto.py` ya lee formas y notas.
3. **EPUB** → `epub.js` (autoalojado, ~200 KB): el lector nativo del formato.
4. **Imágenes en la exportación**: incrustar `<img>` en DOCX/ODT/RTF/HTML
   (python-docx ya sabe; HTML ya funciona).
5. **YACC/LibreOffice**: solo con VPS.

### Herramientas de la comunidad usadas (coste 0, autoalojadas)

| Librería | Licencia | Tamaño minificado | Para qué |
|---|---|---|---|
| pdf.js (ya estaba) | Apache-2.0 | ~1 MB (pdf + worker) | PDF exacto, página a página |
| docx-preview 0.4.1 | Apache-2.0 | 75 KB | DOCX con su formato |
| signature_pad 5.1 | MIT | 16 KB | firma |
| atrament 5.1 | MIT | 7 KB | dibujo |

Descartadas por peso o licencia: fabric.js (~350 KB, para un lienzo de dibujo
que no hace falta), tldraw (licencia propia, y es una pizarra, no un editor),
SheetJS (licencia restrictiva fuera de la versión Community), LibreOffice
(1 GB, no instalable en el alojamiento). Todo se carga desde nuestro propio
`/vendor/`: **nada se descarga en tiempo de ejecución**.
