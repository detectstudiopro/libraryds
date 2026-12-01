# LibraryDS — Plan de despliegue a producción (documentado, NO ejecutado)

**Fecha:** 31/10/2026 · **Versión local:** v2.3.0 · **Producción:** v1.11.2
**Estado:** **DESPLIEGUE EJECUTADO el 31/10/2026 a las 09:54** con autorización
del usuario (`./despliegue/subir.sh publicar`). Producción en **v2.3.0**;
verificación posterior completa sin incidencias (ver PROGRESO.md, entrada
«DESPLIEGUE A PRODUCCIÓN EJECUTADO»). Copias previas de reversión
`app.bak_predeploy_manual_20261031_095202` (v1.11.2 + uploads, idéntica
byte a byte) y `datos_predeploy_v230_20261031_095118.tar.gz` verificadas.

> Este documento solo planifica. La ejecución requiere autorización expresa del
> usuario. Producción sigue en v1.11.2 y no se ha modificado.

**Verificado frente a la realidad (no solo redactado):**
- Paquete de `subir.sh` reconstruido: 73 ficheros, sin copias ni documentos.
- Ruta real de los uploads en producción (`app/backend/uploads`), antes mal
  indicada en este plan.
- `version.py --subir publicar` confirmado como el modo SIN subida de versión
  (el modo por defecto de `subir.sh` subiría a v2.3.1).
- Copia de seguridad previa al despliegue confirmada en el script.
- Compatibilidad: las 6 referencias del frontend de v1.11.2 pasan el guardián
  de estáticos y la API solo añade campos (`identidad`, `invitada`).

---

## 1. Diferencias entre v1.11.2 (producción) y la versión local

| Área | Producción v1.11.2 | Local v2.3.0 |
|---|---|---|
| Aislamiento de datos por identidad | Claves genéricas de `localStorage` (`libraryds_doc`, `libraryds_comentarios`, …) compartidas por todas las identidades del navegador | Espacio propio por identidad: `libraryds_user_<usuario>_*` para cuentas y `libraryds_inv_<id>_*` para cada sesión anónima (identidad fijada por el servidor) |
| Acceso del Administrador a documentos ajenos | **Sí** (excepción de rol en `GET /api/documents/<id>/text`) | **No**: propiedad sin excepciones de rol; ninguna función administrativa lee documentos |
| Ruta `/archivos/<nombre>` | Servía cualquier fichero de `uploads/` con solo tener sesión | Comprueba la propiedad del fichero (registro de propietario); 404 genérico si es ajeno |
| Nombres de disco en `/imagen/mejorar` | Nombre original del usuario (colisión entre identidades) | Nombre de disco único (uuid + saneado) |
| Sesión anónima | Identidad compartida `«Invitado»`: una sesión caducada dejaba sus datos visibles a la siguiente | Identidad única por sesión (`inv_…`); datos previos aislados en cuarentena |
| Análisis IA (Bloque C) | Barras precargadas (70/20/10) antes de analizar; botón «Analizar Autoría» | Estado inicial limpio, botón único «🧠 Preparar texto», indicadores explicados, evidencias, limitaciones, análisis por bloques |
| Exportación | TXT, RTF, DOCX, PDF | 10 formatos: + ODT, HTML, CSV, XLSX, ODS, PNG (sin dependencias nuevas) |
| Botón «Exportar datos» | No existía | En Editorial (cabecera de la columna izquierda) y Literario (cabecera), con menú en dos grupos |
| Validación de entradas | `texto` no cadena → HTTP 500 con mensaje interno | HTTP 400 con mensaje comprensible; límite de texto (2.000.000 caracteres) |
| Límite de subida | 413 con mensaje interno de Flask | 413 con mensaje claro en español |
| Ficheros internos del frontend | Descargables con sesión (copias `.bak_*`, temporales) | Bloqueados (404) |
| Rendimiento de los motores | Coste cuadrático: una línea muy larga sin terminadores bloqueaba el servidor; manuscritos largos, muy lentos | Recorrido lineal verificado (equivalencia exacta); manuscrito de 200.000 palabras en ~4 s |
| Caracteres de control en exportación | Se exportaban corruptos | Filtrados en el punto de entrada (los 10 formatos) |
| Mensajes de error | Genéricos («no se pudo completar») | Mensaje concreto del servidor cuando existe |

## 1b. Ficheros EXACTOS que se desplegarían

Verificado reconstruyendo el paquete de `subir.sh` (líneas 37-39): **73 ficheros**,
ninguno de ellos copia de seguridad ni documento interno.

- `backend/` (6 ficheros `.py`): `app.py`, `auth.py`, `exportadores.py`,
  `crear_admin.py`, `prueba_importacion.py`, `verificar_entorno.py`
  + `backend/version.txt`.
- `frontend/`: `index.html`, `script.js`, `style.css`, `auth.js`,
  `manifest.webmanifest` y la carpeta `img/` (6 iconos).

**NO viajan** (queda claro para evitar dudas): `*.bak_*`, `*.tmp`, `*.log`,
`PROGRESO.md`, `CAMBIOS.txt`, `PLAN-DESPLIEGUE.md`, `requirements.txt`,
`libraryds.plist`, `despliegue/` ni los `uploads/` locales.

## 1c. Variables de entorno verificadas en el código

| Variable | La usa | Efecto |
|---|---|---|
| `LDS_DATOS` | `auth.py` (`_d`) y `run.sh` | Carpeta de datos (usuarios, sesiones, claves, IA) |
| `LDS_FRONTEND` | `app.py` (`FRONTEND_DIR`) | Carpeta del frontend que se sirve |
| `LDS_SSL_CERT` / `LDS_SSL_KEY` | `app.py` (`app.run(ssl_context=…)`) | HTTPS si existen los ficheros |
| `LIBRARYDS_HOST` / `LIBRARYDS_PORT` | `app.py` (`app.run`) | 0.0.0.0:5002 en el add-on |
| `GROQ_API_KEY` | `auth.py` (`groq_clave`) | Clave Groq de respaldo (la principal la guarda el admin) |
| `LDS_MYMEMORY_DE` | `app.py` (`traducir`) | Email para cuota ampliada de MyMemory |

## 2. Cambios de arquitectura

1. **Identidad determinada por el servidor** (`_identidad_sesion` en `app.py`).
   La cookie `lds_sesion` es la única fuente: cuentas → nombre de usuario;
   anónimas → `invitado_id` único. El frontend usa esa identidad como prefijo de
   sus datos y la captura antes de cada petición larga.
2. **Registro de propietarios de ficheros** (`PROPIETARIOS_ARCHIVOS`, en
   memoria): cada documento subido e imagen generada queda asociado a su
   identidad; `/archivos/<nombre>` lo comprueba.
3. **Cuarentena de espacios** (`_cuarentenar_espacio` en `script.js`): los datos
   de una identidad que deja de estar activa se mueven a
   `libraryds_huerfano_<identidad>_*`. No se borran ni se reasignan.
4. **Motor de exportación ampliado** (`exportadores.py`): ODF (`mimetype`
   primero, `META-INF/manifest.xml`), XLSX mínimo válido, CSV con columnas, PNG
   con barras (PIL), HTML autocontenido. Degradación por máquina conservada.
5. **Validación centralizada** de entradas de análisis (`_texto_peticion`) y
   filtrado de caracteres de control en exportación (`_limpiar_control`).

## 3. Almacenamiento y migraciones

- **Base de datos:** no hay base de datos relacional. El estado vive en JSON
  dentro de `LDS_DATOS` (`usuarios.json`, `sesiones.json`, `claves_pro.json`,
  `config_ia.json`) y en `localStorage` del navegador.
- **Rutas REALES en producción** (verificadas en el código y en `run.sh` del
  add-on; el código se ejecuta desde `/share/libraryds/app`):

  | Dato | Ruta en producción | ¿Viaja en el paquete de `subir.sh`? |
  |---|---|---|
  | Usuarios, sesiones, claves Pro, clave IA | `/share/libraryds/{usuarios,sesiones,claves_pro,config_ia}.json` | **No** (`LDS_DATOS`, nunca se toca) |
  | Subidas (documentos e imágenes) | `/share/libraryds/app/backend/uploads/` | **No** (el tar solo extrae `backend/*.py` y `frontend/…`; la carpeta `uploads/` no se borra) |
  | Log | `/share/libraryds/app.log` | No |
  | Certificados TLS | `/share/libraryds/tls/` | No |
  | Código | `/share/libraryds/app/` | Sí |

  > Corrección frente a la versión anterior de este plan: los **uploads NO están
  > en la raíz de datos** sino en `app/backend/uploads` (lo fija
  > `app.config['UPLOAD_FOLDER']`, que es el directorio del propio `app.py`).
  > Home Assistant incluye todo `/share` en sus copias, así que quedan cubiertos.
- **Documentos**: `DOCUMENTOS` está **en memoria**: los documentos subidos se
  pierden al reiniciar el servicio (comportamiento existente, no cambia). Los
  documentos de trabajo del usuario viven en su espacio de `localStorage`.
- **Migraciones necesarias:**
  1. `localStorage`: las claves genéricas se ponen en cuarentena
     (`libraryds_huerfano_*`) en el primer arranque; no se reasignan a nadie.
  2. `localStorage`: el espacio anónimo genérico heredado
     (`libraryds_invitado_*`) se aísla (`libraryds_huerfano_invitado_*`).
  3. Sesiones existentes: siguen válidas; **una sesión anónima creada antes de
     v2.2.0 no tiene `invitado_id`** y usará la identidad `«Invitado»` hasta que
     caduque (30 días). No requiere acción: las sesiones nuevas ya son únicas.
  4. Sin migración de usuarios, roles ni claves Pro.
- **Umbral de compatibilidad**: la app antigua y la nueva coexisten sin
  conflicto porque los datos antiguos quedan intactos (cuarentena, no borrado).

## 4. Copias de seguridad necesarias antes de desplegar

1. `LDS_DATOS` completo de producción (`/share/libraryds/`): `usuarios.json`,
   `sesiones.json`, `claves_pro.json`, `config_ia.json`, `tls/`, `app.log`.
   Home Assistant ya incluye `/share` en sus copias; verificar antes.
2. **Las subidas**: `/share/libraryds/app/backend/uploads/` (ruta real, dentro
   de `/share`, también cubierta por las copias de Home Assistant).
3. Instantánea de la versión actual publicada (`/share/libraryds/app`) para
   poder volver atrás. **`subir.sh` ya crea una copia automática** antes de
   sobrescribir: `/share/libraryds/backups/app.bak_predeploy_<aaaaMMdd_hhmmss>`
   (verificado leyendo el script, líneas 40-43).
4. Copia local de los ficheros que se van a sustituir (`backend/app.py`,
   `backend/auth.py`, `backend/exportadores.py`, `frontend/script.js`,
   `frontend/auth.js`, `frontend/index.html`, `frontend/style.css`).
5. **Verificar** que la copia es recuperable (tamaño y ficheros presentes) antes
   de tocar nada.

## 5. Dependencias

- **Sin dependencias nuevas**: las exportaciones ODF/hojas de cálculo/HTML/PNG
  usan solo la biblioteca estándar más PIL, que ya está en la imagen.
- Producción (imagen del add-on) instala: `py3-flask`, `py3-flask-cors`,
  `py3-pillow`, `py3-certifi`, `py3-lxml`, `tesseract-ocr` (+ spa/eng/cat) y por
  pip `pyspellchecker`, `python-docx`, `pypdf`.
- **No está en producción ni hace falta:** `weasyprint` (en local sí, para PDF
  con tipografía real). En la Pi el PDF se genera con el escritor mínimo
  incluido, que produce PDF válido multipágina.
- `requirements.txt` documenta el entorno local (Flask 3.1.3, flask-cors,
  certifi, pypdf, python-docx, Pillow, pyspellchecker).

## 6. Configuración y variables de entorno

| Variable | Local | Producción | Notas |
|---|---|---|---|
| `LDS_DATOS` | `backend/` (por defecto) | `/share/libraryds` | Definida en el Dockerfile y en `libraryds.plist` |
| `PORT` | 5002 | 5002 (add-on) | Sin cambios |
| `GROQ_API_KEY` | opcional | opcional | La clave la guarda el administrador desde la app (fichero 0600), nunca se envía al cliente |
| `LDS_MYMEMORY_DE` | — | opcional | Email para cuota ampliada de MyMemory |

Sin cambios de configuración respecto a v1.11.2.

## 7. Compatibilidad con el entorno actual de producción

- **Raspberry Pi / Home Assistant**: el add-on copia `backend/` y `frontend/`;
  la arquitectura (ARM) no cambia y no se añaden binarios.
- **Rendimiento en la Pi**: las correcciones de rendimiento **mejoran** el
  comportamiento en hardware modesto (un manuscrito largo dejaba de ser
  viable). El coste de memoria de los motores es equivalente.
- **Frontend**: mismo contrato de API salvo dos rutas ampliadas
  (`/api/auth/session` y `/api/auth/invitado` devuelven también `identidad`) y
  una validación más estricta que devuelve 400 en lugar de 500. **La app antigua
  sigue funcionando contra el backend nuevo** (los campos nuevos son
  adicionales).
- **Producción no expuesta a Internet**: sin cambios de router, DNS, proxy ni
  certificados.

## 8. Riesgos

| Riesgo | Probabilidad | Impacto | Mitigación |
|---|---|---|---|
| Un usuario con sesión anónima abierta ve su espacio vacío tras el despliegue | Alta (una vez) | Bajo | Esperado: su sesión antigua carece de `invitado_id`; al entrar de nuevo tiene identidad propia. Los datos previos quedan en cuarentena, no se pierden. |
| El límite de texto (2.000.000 caracteres) rechaza un documento excepcional | Baja | Medio | Mensaje claro solicitando dividir el texto; 300.000 palabras de holgura |
| `localStorage` lleno por varias identidades en el mismo navegador | Baja | Bajo | La cuarentena mueve, no duplica; cada documento ocupa su propio espacio |
| Regresión en la carga de documentos | Baja | Alto | Batería de 249 comprobaciones + 171 de exportación ejecutadas; procedimiento de reversión disponible |
| Diferencia de PDF entre local (weasyprint) y Pi (escritor mínimo) | Cierta | Bajo | Ambos producen PDF válido; el de la Pi es más sobio. Probar un PDF real tras el despliegue |
| Backups `.bak_*` dentro de `frontend/` | Cierta | Medio | Ya bloqueados por el guardián de estáticos; aun así conviene limpiarlos fuera de producción |

## 9. Procedimiento de despliegue (solo con autorización)

**Modo correcto: `publicar` (SIN subir de versión).** Verificado en
`despliegue/version.py`: `--subir publicar` (o `actual`) republica la versión
vigente sincronizando `version.txt` (raíz y backend), `config.yaml` del addón y
`?v=` del frontend, **sin añadir entrada a CAMBIOS ni cambiar el número**.
Si se ejecuta `subir.sh` sin argumentos, el nivel por defecto es `pequeno` y
**subiría a v2.3.1**: se publicaría algo distinto de lo autorizado.

1. **Comprobar** que producción sigue en v1.11.2 (`/health`).
2. **Copia de seguridad** de `LDS_DATOS`, uploads y app publicada (apartado 4).
3. **Verificar** la copia (ficheros y tamaños) antes de continuar.
4. Publicar la versión ya auditada: `./despliegue/subir.sh publicar`
   (sincroniza versión, `config.yaml` y `?v=2.3.0`; copia `backend/*.py`,
   `backend/version.txt` y los ficheros de `frontend/` a `/share/libraryds/app`
   y a los contextos de build; sincroniza `config.yaml` y `Dockerfile` del
   addón; reinicia `local_libraryds` y comprueba `/health`).
5. **Comprobaciones posteriores** (apartado 11) antes de dar el despliegue por
   bueno.

## 10. Procedimiento de reversión

La copia automática que crea `subir.sh` antes de sobrescribir
(`/share/libraryds/backups/app.bak_predeploy_<fecha>`) permite recuperar la
versión anterior **junto con sus uploads** (los uploads viven dentro de la
carpeta de la app). Los datos (`LDS_DATOS`) no se tocan nunca al actualizar, así
que no hay que restaurarlos salvo que se hayan modificado a propósito.

1. Detener el addón desde Home Assistant.
2. Restaurar la app anterior:
   ```
   mv /share/libraryds/app /share/libraryds/app.nueva      # guardar la fallida
   cp -r /share/libraryds/backups/app.bak_predeploy_<fecha> /share/libraryds/app
   ```
3. Arrancar de nuevo el addón.
4. Verificar `/health` → **v1.11.2** y una carga de documento real.
5. Documentar la incidencia y el motivo de la reversión.

> La reversión recupera v1.11.2 **y los datos previos** porque: (a) el backup
> incluye la app completa con sus `uploads/`; (b) `usuarios.json`, sesiones,
> claves y `config_ia.json` viven en `/share/libraryds`, fuera del paquete que
> se sobrescribe.

## 11. Comprobaciones posteriores al despliegue

- [ ] `/health` devuelve la versión nueva.
- [ ] Login de admin, pro y free; y acceso Free sin cuenta.
- [ ] Cargar un documento `.txt`, `.docx` y `.pdf`.
- [ ] «Preparar análisis» con un manuscrito de longitud real (Editorial +
      Literario) y medir el tiempo.
- [ ] «🧠 Preparar texto» en el panel de Análisis IA.
- [ ] Exportar en los 10 formatos y abrir al menos PDF, DOCX, ODT y XLSX.
- [ ] Cambiar de identidad y comprobar que no hay documentos de la anterior.
- [ ] Consola del navegador sin errores.
- [ ] Comprobar que `/api/admin/*` responde 403 a un usuario free.

---

## 12. Nota sobre las tareas aparcadas

- **Lectura en voz alta multilingüe (TTS):** pendiente. Requisitos técnicos
  identificados (sin implementar): motor local o servicios externos por idioma,
  control de voz/velocidad, y coste en la Pi (la síntesis en servidor consume
  CPU; conviene valorar `espeak` del sistema o síntesis en el navegador con
  `speechSynthesis`).
- **Prueba gratuita de siete días:** pendiente de decisión del usuario
  (incluido si se comparte con SkateDS). No se ha implementado nada.
