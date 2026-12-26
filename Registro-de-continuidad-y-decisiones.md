# Registro de continuidad y decisiones — LibraryDS

**Creado el 14/11/2026.** El encargo citaba este documento (también
`00-Centro-de-continuidad.md` y `02-LibraryDS-Estado-y-continuidad.md`) y
**no existía en el repositorio**; la discrepancia ya estaba registrada en
`ESCRITOR-SEGUIMIENTO.md` (IDs 002/003). A partir de aquí las decisiones nuevas
se anotan aquí y las anteriores se conservan donde estaban: nada se borra.

## Decisiones vigentes

| # | Decisión | Fecha | Estado |
|---|---|---|---|
| D-001 | LibraryDS es una sola aplicación: el «Escritor» es una pestaña integrada, no una app aparte (sin EscritorDS, sin backend ni auth duplicados) | 13/11/2026 | vigente |
| D-002 | Persistencia JSON atómica en `LDS_DATOS` vía `auth._leer_json`/`_guardar_json` con `auth._lock`; aislamiento por propietario **y** libro; 404 uniforme para recursos ajenos | 13/11/2026 | vigente |
| D-003 | La IA se llama por un único punto `/api/escritor/ia/<funcion>`; sin clave, 503 honesto (`sin_motor`) | 13/11/2026 | vigente |
| D-004 | Modo privado: mensaje exacto y bloqueo también en el backend (403 `bloqueado`) | 13/11/2026 | vigente |
| D-005 | Sin Git: la reversión se hace con copias verificables en `versiones/` (+ manifiesto SHA-256) | 13/11/2026 | vigente |
| D-006 | No desplegar, no transferir, no reiniciar producción. Producción en **v3.15.5** | 12/11/2026 | vigente |
| D-007 | Internacionalizar TODO lo que genera la aplicación (es/ca/en, paridad estricta) y NUNCA el contenido del usuario | 13/11/2026 | vigente |
| D-008 | Capa de calidad «No AI Slop» local, sin red y con degradación segura, sobre los informes que la aplicación presenta (integrada en `/analyze-ia`, v3.17.0) | 14/11/2026 | vigente |
| D-009 | OCR: **Tesseract** en local/Mac (detección por binario) y **RapidOCR sobre ONNX** en el servidor (instalable por pip); Tesseract no es instalable en OuiHeberg (documentado en `OCR-LOCAL.md`) | 14/11/2026 | vigente, **ver nota 1** |
| D-010 | **DeepSeek-OCR aplazado** como posible mejora futura; no se abre ahora | 14/11/2026 | vigente |
| D-011 | No desarrollar una infraestructura IA exclusiva de LibraryDS: la arquitectura compartida (SkateDS, LibraryDS y proyectos futuros) es requisito permanente | 14/11/2026 | vigente, **ver nota 2** |
| D-012 | No instalar `rapidocr-onnxruntime` mientras `onnxruntime` no tenga rueda para Python 3.14; el OCR universal (Tesseract) ya cubre el camino | 14/11/2026 | vigente |
| D-013 | No ejecutar pruebas con coste real de IA salvo autorización expresa | 14/11/2026 | vigente |
| D-014 | Ampliar No AI Slop a la pestaña Escritor: **tarea de estudio registrada, no implementada** (`NOAISLOP-ESC-001`) | 14/11/2026 | vigente |

### Nota 1 — Tesseract en el servidor (discrepancia a confirmar)

El encargo del 14/11/2026 describe «Tesseract como OCR automático gratuito y
universal **en el servidor**». La documentación existente (`OCR-LOCAL.md`) dice
lo contrario y está verificada: en OuiHeberg no se puede instalar Tesseract (sin
SSH ni `apt`, y el reconocimiento devolvía texto vacío), por eso el servidor usa
RapidOCR instalable por pip, y Tesseract actúa en el entorno local/Mac. **No se
ha cambiado la arquitectura.** Falta una confirmación tuya: si en algún momento
OuiHeberg permite Tesseract, se revisaría `OCR-LOCAL.md`.

### Nota 2 — infraestructura IA compartida

El documento `infraestructura-central-ia-universal.md` citado por el encargo
**no existe** en este repositorio. El requisito queda registrado como decisión
permanente (D-011); redactar ese documento central corresponde al ámbito
compartido, no a LibraryDS en solitario.

## Rotación de credenciales — PROCEDIMIENTO PREPARADO, NO EJECUTADO

**Estado: bloqueado a la espera de una clave nueva.** No se puede generar una
clave NVIDIA desde aquí (requiere la cuenta del propietario) y no se admite
inventarla. La clave actual sigue funcionando; no hay evidencia de que saliera
de este Mac (ausencia de evidencia ≠ certeza de que nunca salió).

### Procedimiento (ejecutar cuando haya clave nueva)

Requisito: un fichero **privado 0600** con la clave nueva, fuera del repositorio
(p. ej. `~/secrets_nueva_lds.txt`). **Nunca** la clave en un argumento visible,
en un fichero versionado ni en un informe.

```bash
# 1. Copia de seguridad de la credencial vigente (0600, fuera del repo)
mkdir -p ~/copia-credenciales-$(date +%Y%m%d)
chmod 700 ~/copia-credenciales-$(date +%Y%m%d)
cp backend/secrets/lds_nvidia_key ~/copia-credenciales-$(date +%Y%m%d)/lds_nvidia_key.antigua
chmod 600 ~/copia-credenciales-$(date +%Y%m%d)/lds_nvidia_key.antigua

# 2. Instalar la nueva (solo el fichero; el valor no se muestra)
install -m 600 ~/secrets_nueva_lds.txt backend/secrets/lds_nvidia_key

# 3. Verificar que se lee SIN llamar a la API
/usr/local/bin/python3 -c "import sys;sys.path.insert(0,'backend');import clave_nvidia;print(clave_nvidia.disponible(), clave_nvidia.origen())"

# 4. Llavero (OCR profundo): actualizar la entrada ia_nvidia con la misma clave
#    (macOS pedirá la clave del llavero; el valor NO se pasa por argv)
security add-generic-password -U -s ia_nvidia -a ia_nvidia -w "$(cat ~/secrets_nueva_lds.txt)"
/usr/local/bin/python3 -c "import sys;sys.path.insert(0,'backend');import ocr_orquestador as o;print(o.nvidia_disponible())"

# 5. Comprobar la aplicación completa sin coste
#    (arrancar con LDS_DATOS aislada y comprobar que /health responde; NO
#     ejecutar análisis con IA: eso sí consume)
# 6. Borrar el fichero temporal con la clave nueva
shred -u ~/secrets_nueva_lds.txt 2>/dev/null || rm -f ~/secrets_nueva_lds.txt
```

### Alcance de la rotación

A quién afecta: Análisis Editorial y Análisis Literario con IA (clave del
fichero) y el OCR profundo (Llavero). **No** afecta a la IA de Escritor, que usa
Groq (`config_ia.json`): esa clave es de otro proveedor y su rotación es una
decisión aparte.

### Después de rotar

1. Anotar aquí la fecha y el nuevo origen (**sin el valor**).
2. Repetir el barrido de copias: ninguna debe contener la credencial.
3. Considerar invalidar la clave antigua en la web de NVIDIA (decisión tuya).
4. Regenerar el paquete limpio si el código cambió.
---

## Decisiones añadidas (15/11/2026, v3.18.0)

| # | Decisión | Fecha | Estado |
|---|---|---|---|
| D-015 | La capa No AI Slop se extiende a Escritor con **perfil literario** reutilizando el núcleo común (`calidad_escritor.py` importa `calidad_ia`), sin duplicar el motor. En prosa literaria la prosa intensa y las cadenas de adverbios solo se SEÑALAN; la repetición deliberada y la voz no se tocan | 15/11/2026 | **ejecutada y probada** (52/52 + 14/14) |
| D-016 | Las hojas de cálculo (CSV, XLSX, ODS) se importan como texto con la **biblioteca estándar** (sin dependencias) y alimentan los motores por la vía de siempre | 15/11/2026 | **ejecutada y probada** (30/30) |
| D-017 | La credencial NVIDIA se consolida en la facilitada por el propietario (válida, HTTP 200 en `/v1/models`), instalada en el fichero `0600`; la anterior queda respaldada fuera del repositorio | 15/11/2026 | **ejecutada**; sin llamadas de pago |
| D-018 | Producción se comprueba **solo por lectura** (`https://libraryds.duckdns.org/`, 443). Hoy: v3.15.5, OAuth Google/Microsoft activos, Apple sin configurar | 15/11/2026 | verificado |
| D-019 | Versión local coherente: **3.18.0**. Paquete de despliegue preparado y verificado (211/211), **no instalado** | 15/11/2026 | preparado |

### Rotación de credenciales — actualización

La credencial facilitada el 15/11/2026 (`~/Desktop/chatGPT/nvidia.txt`) resultó
ser **la misma que la del Llavero** (`ia_nvidia`, OCR profundo): no era una
clave nueva, sino la ya en uso. Se instaló también en
`backend/secrets/lds_nvidia_key`, con lo que **ambas vías leen ahora la misma
credencial válida**. La credencial anterior del fichero quedó respaldada en
`~/copia-credenciales-20261114233049/` (0600, fuera del repositorio). El
procedimiento de rotación de la sección anterior sigue vigente para cuando haya
una clave realmente nueva.

### Pruebas de esta misión (ejecutadas, sin coste)

- Regresión completa: 31 baterías backend en verde (ver `CHANGELOG.md` v3.18.0
  para el detalle), incluida la nueva `hojas` (30/30) y `calidad_escritor`
  (52/52).
- Frontal: 7 baterías, 389/389 (escritor 252, recuperacion 57, oauth_admin 45,
  zona_acceso 9, calidad_ia 12, calidad_escritor 14, dom_traduccion 20).
- `ocr_profundo --lento`: **omitida** (coste real de IA; ya validada 18/18).
- Arranque real de la app v3.18.0 con subida de hoja y corrección: correcto.

### Hallazgo menor (15/11/2026): ruta del almacén de progreso OCR

`backend/ocr_orquestador.py` resuelve `_DIR_PROGRESO` desde la ubicación del
módulo (`backend/datos/ocr_progreso/`), **no** desde `LDS_DATOS`. Consecuencias
comprobadas: (1) en producción funciona igual (el código vive junto a sus datos);
(2) las pruebas con `LDS_DATOS` aislada siguen escribiendo ahí, así que dejan
restos de prueba que hay que limpiar. **No se ha cambiado** para no alterar la
reanudación de procesos en vuelo documentada en `OCR-LOCAL.md`. Cambio
recomendado para una futura versión: resolverlo con `auth.dir_datos()` y migrar
los ficheros existentes.

---

## Decisiones añadidas (15/11/2026, v3.18.1)

| # | Decisión | Fecha | Estado |
|---|---|---|---|
| D-020 | **Vireonix se conserva íntegro** (código, configuración, referencias) y se integra como alternativa de Escritor IA; su cuota gratuita quedó **verificada** en `/api/limits` sin enviar contenido (20 M tok/h entrada, 200 k/h salida, `temporary: false`) | 15/11/2026 | **ejecutada y probada** (30/30) |
| D-021 | PixelSter, VisionChat y ClipSnap se integran **desactivados por omición** (sin endpoint de límites conocido); degradan al motor local si se activan y fallan | 15/11/2026 | **ejecutada y probada** |
| D-022 | El modelo NVIDIA lo elige el catálogo (`modelos_ia.py`), no el código: se rechaza cualquier identificador no verificado | 15/11/2026 | **ejecutada** |
| D-023 | Tercer tipo de contradicción demostrable: **llegada duplicada** (misma persona, mismo lugar, dos llegadas, una «por primera vez»), con las dos frases citadas | 15/11/2026 | **ejecutada y probada** (25/25) |
| D-024 | Infraestructura central de IA: propuesta documentada; **no se extrae** el orquestador de DetectStudio sin autorización (afectaría a SkateDS) | 15/11/2026 | preparada |
| D-025 | Coste adicional **0 €** como condición permanente: ningún endpoint no verificable se usa por omición | 15/11/2026 | vigente |

### Vireonix: investigación en DetectStudio (15/11/2026, solo lectura)

- Adaptador: `core/proveedores_ia/vireonix.py` → `https://vireonix.ai/v1/chat/completions`,
  modelo `auto`, **sin cabecera de autorización** (ni clave ni token).
- Estado: `core/gestion_modelos_ia.py:consultar_estado_vireonix()` consulta
  `https://vireonix.ai/api/limits` **sin enviar contenido** → es la vía de
  comprobación de cuota usada aquí.
- Funciones que lo consumían en DetectStudio (diálogo de motores):
  «Consultas IA» y «Traducciones» (Vireonix · auto) y «Análisis literario
  contextual» (Groq, con Vireonix cuando el texto es largo o Groq devuelve 429).
- Paquete y cuota: sin tarjeta, `temporary: false`, 20 M tokens/h de entrada y
  200 k/h de salida. **Conclusión: endpoint gratuito, usable a coste cero.**

---

## DECISIÓN REGISTRADA: despliegue de v3.18.1 (15/11/2026)

| Aspecto | Realidad |
|---|---|
| Autorización | Expresa del propietario en esta misión (despliegue de v3.18.1) |
| Método | SFTP a `gm59-mrs.ouiheberg.com:2022`, usuario del servicio #75382, credencial del Llavero (SSH_ASKPASS), órdenes por stdin |
| Backup previo | `~/copia-produccion-202611150707/` — 172 ficheros, 91 MB, 0700, MANIFEST_SHA256.txt. Incluye `datos/` (usuarios, sesiones, config_ia, secrets, cache, eventos, free_prueba, vinculaciones) y 16 documentos subidos |
| Transferido | 143 ficheros: `backend/*.py` (33, solo ejecución: sin baterías ni `.bak`), `frontend/**` (109, sin `.bak`) y `version.txt` |
| No transferido | `/datos/` (datos vivos), `requirements.txt` (sin cambios), pruebas y `.bak` |
| Verificación | Descarga de los 143 y comparación SHA-256 con el manifiesto local: **143/143** |
| Estado del proceso | ⚠ **v3.15.5 en memoria**: gunicorn no recarga solo. `/health` y la portada ya dicen 3.18.1 (leen `version.txt` del disco), pero `/escritor.js` da 404 y las rutas nuevas no responden: **falta el reinicio en OuiPanel (solo el propietario)** |
| Reversión | Devolver los ficheros de `~/copia-produccion-202611150707/` por SFTP (mismo método) y reiniciar. Los datos no se tocan en ningún caso |
| Coste | 0 €. Sin llamadas de IA; solo endpoints de metadatos |

### Procedimiento usado (reproducible)

1. `SSH_ASKPASS` + `security find-internet-password` → contraseña en memoria.
2. Backup: `get -r` de `backend/`, `frontend/` y los ficheros de `/datos/`.
3. Diff real por SHA-256 entre el repositorio y el backup → conjunto a desplegar.
4. `put` en lotes de 25 (verificado: el servidor admite varias transferencias por
   sesión; el documento antiguo decía que no).
5. Verificación por descarga y SHA-256 de cada fichero.

---

## CIERRE DE v3.18.2 — 15/11/2026 (verificación completa, sin despliegue)

### Integraciones comprobadas (33/33, sin llamadas reales)

| Integración | Estado | Comprobación |
|---|---|---|
| Groq | ✔ íntegro y endurecido | módulo importa; `groq_chat` con UA, razonamiento desactivado y reintento; auditoría con motor/duración; sin clave → ninguna petición |
| NVIDIA | ✔ íntegro | catálogo verificado; los tres motores (Editorial, Literario, Traducción) y la visión leen el modelo **en la llamada** |
| Vireonix | ✔ **íntegro** (código, configuración y documentación) | primera opción de la cadena de Corrección; alternativa de Escritor IA; cuota verificada en `/api/limits` sin consumir |
| PixelSter (Flux Dev / Flux Kontext Dev) | ✔ íntegro, desactivado por omición | cliente conservado; degrada a Pollinations |
| ClipSnap | ✔ íntegro, desactivado por omición | multipart (`image`, `prompt`, `workflow_key`, `model`) preservado; degrada a PIL |
| VisionChat (AHM7xMakki) | ✔ íntegro, desactivado por omición | motor de visión alternativo del OCR profundo |
| MyMemory | ✔ íntegro | motor gratuito con 4000 caracteres por petición y pares soportados |
| Pollinations | ✔ íntegro | motor de imágenes por omición |
| Argos | ✔ íntegro | motor local opcional (motor_argos) |
| Stirling | ✔ íntegro | autoalojado, desactivado hasta que el admin configure la URL |
| OAuth (Google, Microsoft, Apple) | ✔ íntegro | metadatos de los tres presentes; Google y Microsoft verificados en producción, Apple sin credenciales |

**No se retiró ningún proveedor, adaptador, credencial ni configuración.**

### Pruebas ejecutadas (resultados reales de hoy)

- **35 baterías backend en verde**, incluidas `groq` **21/21**, `servicios_externos` 30/30, `fiabilidad` 25/25, `calidad_escritor` 52/52, `hojas` 30/30, `traduccion` 131/131, `regresion` 90/90, `escritor` 362/362 (b1–b5), `aislamiento` 50/50, `auth_oauth` 196/196, `i18n` 70/70, `idiomas` 34/34, `editorial` 111/111, `correccion` 118/118, `literario` 70/70, `v3141` 50/50, `v270` 68/68, `ia_asincrona` 21/21, `clave_nvidia` 24/24, `consolidacion` 70/70, `free_trial` 36/36, `cierre_correccion` 30/30, `auditoria_v2515` 29/29, `manual` 10/10, `i18n_backend` 6/6, `ocr_backend` 18/18, `ocr_flujo` 22/22, `ocr_local` 21/0 (7 omitidas), `ocr_orquestador` 81/81.
- **6 baterías frontend: 389/389** (escritor 252, recuperacion 57, oauth_admin 45, zona_acceso 9, calidad_ia 12, calidad_escritor 14).
- `ocr_profundo --lento`: **omitida por coste** (validada 18/18 en v3.17.1).
- Flujo real en vivo (servidor aislado): libro, elemento, capítulo, continuidad, modo privado → 403, capa de calidad aplicando 1 mejora real.

### Paquete 3.18.2

- `versiones/paquete_v3.18.2_local_20261115_092200/`: **217 entradas SHA-256, 217 verificadas**.
- 216 ficheros idénticos al árbol de trabajo; 1 solo en el paquete (`LEEME.txt`). **Sin datos ni credenciales.**
- Todas las integraciones y configuraciones presentes.

### Infraestructura central (compatibilidad 27/27)

Cada función de IA tiene **un único punto de salida** (contrario: un orquestador
central no podría interceptarla). El catálogo `modelos_ia.py` es exactamente la
semilla del registro compartido. **Incompatibilidades reales: ninguna.** Puntos
de adaptación documentados: extraer `groq_chat` a un módulo proveedor, sustituir
`correccion_ia._PROVEEDORES` por el router y unificar las banderas de activación
de `servicios_externos` en el registro.

### Límite conocido (no es defecto)

La continuidad de Escritor es **estructural** (capítulos vacíos, posiciones
repetidas, notas y relaciones). Las contradicciones temporales con evidencia las
detecta el motor Editorial (`llegada_duplicada`), no la vista de Escritor. Está
así por diseño y documentado; unificarlo sería una mejora futura, no una
corrección.

---

# DESPLIEGUE DE v3.18.2 EN PRODUCCIÓN — 15/11/2026 11:20 (AUTORIZADO Y EJECUTADO)

## Registro del despliegue

| Campo | Valor |
|---|---|
| Versión anterior efectiva | v3.18.1 en disco; el proceso ejecutaba **v3.15.5** (arrastrado desde el despliegue anterior sin reinicio) |
| Versión desplegada | **v3.18.2** |
| Fecha y hora | 15/11/2026, ~11:16–11:20 |
| Archivos transferidos | 3: `backend/app.py`, `backend/traductor.py`, `version.txt` |
| Verificación | 3/3 por descarga + SHA-256 contra el árbol local |
| Copia de seguridad | `~/copia-produccion-v3.18.1_antes_v3.18.2_20261115_111432/` — 201 entradas, **201/201 verificadas**, 92 MB, `0700`, con `MANIFEST_SHA256.txt` |
| Datos | **Intactos**: `/datos/` conserva sus fechas (11–14 Nov); no se sobrescribió ningún fichero de datos |
| Reinicio | **No fue necesario**: el servidor recargó el código al sobrescribir `app.py`. Activación **verificada**, no supuesta: `/escritor.js` → 200 (ruta que solo existe en el código nuevo v3.16+), `/health` → 3.18.2, y la API de Escritor responde con la sesión real |
| Coste | **0 €** |

## Verificaciones reales ejecutadas (no supuestas)

1. `/health` → `{"status":"ok","version":"3.18.2"}`.
2. Estáticos: `/`, `/index.html`, `/script.js`, `/auth.js`, `/style.css`,
   **`/escritor.js`**, `/i18n.js`, `/idiomas/{es,ca,en}.json`,
   `/manual/index.html`, `/manifest.webmanifest` → **todos 200**.
3. Rutas principales: `/analyze-ia`, `/api/escritor/estado`, `/api/escritor/libros`,
   `/api/documents/upload`, `/correccion`, `/traducir`, `/api/imagen/generar`,
   `/api/ocr/motores` → 401 (sesión requerida: correcto);
   `/analyze_ia` y `/literario_ia` → 400 (validan el texto: correcto).
4. Login con credenciales inválidas → rechazo correcto **sin crear cuentas**.
5. OAuth: `google: true`, `microsoft: true`, `apple: false` (igual que antes).
6. **Navegador real con sesión real**: portada con v3.18.2, navegación con las
   8 pestañas incluida **Escritor**, panel Escritor activo con los 3 universos,
   `/api/escritor/estado` → `{ok: true, usuario: albertruiz, libros: 0}`,
   interfaz renderizando en catalán.
7. Datos: `/datos/` listado por SFTP (solo lectura) con las mismas fechas y
   tamaños que la copia previa; `secrets/lds_nvidia_key` presente.

## Reversión

1. `cd` a la copia `~/copia-produccion-v3.18.1_antes_v3.18.2_20261115_111432/`.
2. Devolver por SFTP los 3 ficheros (`backend/app.py`, `backend/traductor.py`,
   `version.txt`): son lo único que cambió.
3. Verificar por descarga + SHA-256 contra el manifiesto de la copia.
4. El servidor recargará solo (como acaba de hacer). Si no, reiniciar en OuiPanel.
5. Comprobar `/health` y que `/escritor.js` vuelva a responder según la versión.

## Incidencia y solución

El primer intento de transferencia usó una ruta local inexistente para los dos
`.py` (`/tmp/lds_182/backend/app.py` en vez de `/tmp/lds_182/app.py`): solo subió
`version.txt`, dejando un estado incoherente (versión nueva con código anterior).
Se detectó en el mismo minuto, se transfirieron los dos ficheros con la ruta
correcta y se verificó por SHA-256 antes de continuar. **No se dejó producción
en estado parcialmente actualizado.**

---

# AMPLIACIÓN DE ESCRITOR — v3.19.0 (15/11/2026)

## Decisiones

| # | Decisión | Motivo |
|---|---|---|
| D-026 | La calidad del manuscrito **nunca modifica** el texto: solo señala con contexto y el usuario aplica su propia corrección | «No modificar automáticamente un manuscrito sin que el usuario lo solicite» |
| D-027 | Aplicar una sugerencia guarda **antes** una versión y rechaza fragmentos ambiguos (repetidos) o ausentes | protección frente a sobrescrituras accidentales |
| D-028 | No se añaden tipos de elemento nuevos (organización, regla…): la biblia se resuelve con fichas sobre los 4 tipos existentes + la categoría Documentación | conserva la estructura 6/5/4 verificada y sus pruebas |
| D-029 | La ficha se **reemplaza** por la enviada (el formulario es la fuente de la verdad) | evita estados fantasma; el frontal envía siempre todos los campos |
| D-030 | Diff con `difflib` de la biblioteca estándar | cero dependencias nuevas |

## Incidencia propia encontrada y corregida

Al mover el manejo de escenas de `editar_elemento` a `editar_capitulo`, un
borrado por expresión regular se llevó por delante el bloque `if "t" in campos`
de `editar_elemento`: editar la posición temporal de un acontecimiento dejaba de
funcionar (`escritor_b2` 82/2). Detectado por la regresión completa, restaurado y
verificado (84/84). **Lección registrada**: los cambios por regex sobre código
con bloques parecidos se comprueban con la batería afectada antes de continuar.

## Pruebas

| Batería | Resultado |
|---|---|
| `pruebas_calidad_manuscrito` (nueva) | 33/33 |
| `pruebas_frontend/calidad_manuscrito.js` (nueva) | 21/21 |
| `pruebas_planificacion` (nueva) | 26/26 |
| `pruebas_diferencias` (nueva) | 21/21 |
| `escritor`, `escritor_b2..b5` | 66 · 84 · 57 · 59 · 96 |

## Despliegue de v3.20.2 (16–17/11/2026)

- **Método:** SFTP con contraseña del Llavero vía `SSH_ASKPASS`
  (`SSH_ASKPASS_REQUIRE=force`), órdenes por stdin. Sin shell remoto: no se usó
  la consola del panel como terminal.
- **Integridad:** staging → destino, SHA-256 verificado por descarga,
  **22/22**.
- **Backup:** UUID `97be78e6-7ff0-4244-b432-ee8fff97dc9d` + copia local de los
  22 ficheros sustituidos.
- **D-031 confirmada en producción:** la instalación de FreeLLMAPI de LibraryDS
  es propia (mismo contenedor, `127.0.0.1:31415`, BD en `/datos/freellmapi/`),
  independiente de la de SkateDS. SkateDS y SoundDS sin tocar.
- **D-033 (nueva):** `ENCRYPTION_KEY` se genera en el servidor
  (`.encryption-key`, 0600) y se pasa al hijo por entorno. Si el entorno ya trae
  una clave válida, **no se genera otra**: medidas distintas dejarían ilegibles
  las credenciales cifradas con la primera.
- **D-034 (nueva):** «ficheros transferidos» no equivale a «versión activa». La
  activación se comprueba con un comportamiento que solo exista en la versión
  nueva (nunca con `/health` solo, que lee `version.txt` de disco) y con la
  marca de tiempo de `__pycache__`.
- **Pendiente:** reinicio en OuiPanel para activar el código y cortar el bucle
  del router.

## Corrección de novedades · v3.20.3 (17/11/2026)

Tres defectos reales reportados sobre la v3.20.2 desplegada. Raíces medidas, no
supuestas:

- **D-035 (nueva): el atributo `hidden` necesita regla en la hoja de autor.**
  La hoja del navegador trae `[hidden] { display: none }`, pero **cualquier regla
  `display` del autor la anula** (la hoja del agente siempre pierde contra la de
  autor). Con `.novedades-aviso { display: flex }` el cuadro era imposible de
  cerrar: el JS ponía `hidden = true` y el CSS lo ignoraba. Regla global
  `[hidden] { display: none !important }`, segura aquí porque se comprobó que
  ninguna regla muestra un elemento con `hidden` y que el JS solo usa la
  propiedad `.hidden`. Arregla de paso `#trad-morfologia` (mismo patrón).
- **D-036 (nueva): el CHANGELOG forma parte del código que hay que desplegar.**
  `app.py` lee `../CHANGELOG.md` para el aviso y el historial; si no existe,
  devuelve «sin novedades» con novedades disponibles. El fichero estaba en el
  paquete y nunca se subió: un fichero de documentación que la aplicación lee en
  cada petición es fichero funcional, y como tal se transfiere y se verifica.
- **D-037 (nueva): un módulo que solo se importa dentro de las rutas no se
  actualiza sobrescribiendo el .py.** Queda en `sys.modules`: hace falta el
  reinicio aunque el fichero en disco sea el nuevo. El CSS y el CHANGELOG, que se
  leen por petición, sí funcionan solo con recargar la página.
- **D-038 (nueva): la versión se sube con la corrección cuando el usuario tiene
  marcada como vista la versión rota.** `novedades_vistas.json` de producción
  tenía registrada la 3.20.2 (se cerró sin poder leerse); sin cambio de versión
  el aviso corregido no se volvería a mostrar y no habría manera de comprobarlo
  en producción.
