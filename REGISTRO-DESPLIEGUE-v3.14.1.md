# REGISTRO-DESPLIEGUE-v3.14.1.md — LibraryDS

**Estado: v3.14.1 DESPLEGADA Y VALIDADA EN PRODUCCIÓN el 11/11/2026**
(`https://libraryds.duckdns.org/health` → `{"status":"ok","version":"3.14.1"}`).
Preparación, ejecución y validación real con clave NVIDIA, más abajo.

- **Paquete desplegado:** `versiones/paquete_v3.14.1_20261111_184334/` (16 ficheros +
  `MANIFIESTO.json` con SHA-256 de cada uno).
- **Copia previa (rollback local):** `versiones/pre_v3141_20261111_153959/`
  (`backend/app.py`, `frontend/script.js`, `idiomas/{es,ca,en}.json`,
  `version.txt` × 2 tal como estaban en v3.14.0).
- **Respaldo de producción previo al despliegue (verificado):**
  `versiones/copia_produccion_v3.14.0_antes_v3.14.1_20261111_190519/`
  (7 ficheros, SHA-256 idénticos al paquete v3.14.0 desplegado).
- **Rollback a v3.14.0:** `versiones/paquete_v3.14.0_20261111_090733/`
  (14 ficheros, todos íntegros).

---

## 1. Qué cambia respecto a v3.14.0

### Backend (`backend/app.py`)
- Máquina de estados del trabajo de IA por contenido y dominio:
  `pendiente → en_proceso → completado | fallo`, con la edad real del trabajo.
- `_ia_atender(dominio, huella, texto, funcion_ia)` único para `/analyze_ia` y
  `/literario_ia`: lanza si no hay trabajo, responde ya, distingue en curso /
  cacheado / fallo vigente / fallo caducado.
- Persistencia en `<LDS_DATOS>/cache_ia.json` (0600, escritura atómica tmp +
  `os.replace`): sobrevive a recargas de página y a reinicios del servicio.
  Contenido: versión, dominios, huellas SHA-256, estado, marcas de tiempo, lectura
  o motivo. **Nunca claves ni datos de usuario.**
- Fallo con TTL de 300 s: durante ese margen se devuelve el motivo sin reintentar
  (sin martilleo al proveedor ni duplicados); caducado, se permite reintentar.
- Memoria acotada: 40 trabajos recordados por dominio; 200 persistidos.
- Respuestas enriquecidas (`estado`, `edad_s`, `huella`, `desde_cache`,
  `motivo`) manteniendo `status` por compatibilidad.

### Frontal (`frontend/script.js`)
- Coordinación documento ↔ trabajo ↔ resultado por huella local
  (`iaHuellaDocumento`, `iaSeguimiento`, `iaGeneracion`).
- El seguimiento lo crean solo la acción del usuario (`analizarDocumento`) y la
  reanudación (`iaReanudarPendiente`); una consulta tardía con otro texto aborta.
- `iaEsDocumentoActivo`: guarda de documento en el pintado editorial y literario.
- Cambio / borrado / sustitución → `iaInvalidarDocumento()` (detiene sondeos, borra
  marcador). Los resultados válidos siguen cacheados en el servidor.
- Sondeo: espera creciente 1,5 s → 15 s, 200 intentos (horizonte ~50 min, muy por
  encima de los 14 min del peor caso medido); al agotarlo, mensaje honesto.
- Reanudación al cargar (marcador por identidad) con corrección de la carrera con
  `auth.js`; bloque de lectura reconstruible si el panel se re-renderiza.
- 5 claves i18n nuevas en es/ca/en (`ia_llegando_con_min`, `ia_fallo_mensaje`,
  `ia_sigue_curso`, `ia_recuperando`, `ia_nota_recuperada`).

### Pruebas y documentación
- `backend/pruebas_v3141.py` (nueva, 50 comprobaciones).
- `backend/preparar_ui_v3141.py` (nuevo): reconstruye el árbol aislado de pruebas de
  interfaz con proveedor SIMULADO (reproduce los 12 escenarios sin NVIDIA).
- `backend/pruebas_literario.py`: grupo 10 endurecido.
- `CHANGELOG.md`, `MEJORAS-v3.14.1.md`, `REGISTRO-DESPLIEGUE-v3.14.1.md`,
  `PROGRESO.md`, `cola.json` actualizados.

**No se tocan:** `auth.js`, `i18n.js`, `/datos/` (usuarios, sesiones, secretos,
subidas), `wsgi.py`, `requirements.txt`, imágenes/fuentes/vendor. Sin dependencias
nuevas. Independencia de SkateDS y NucleoIA intacta.

---

## 2. Hashes (SHA-256) — el paquete es lo probado

| Fichero | SHA-256 (16) | Bytes |
|---|---|---|
| `backend/app.py` | `33242822a007003e…` | 216 238 |
| `backend/version.txt` | `e1cff692a42a11c5…` | 6 |
| `backend/pruebas_literario.py` | `57af44ef88f8577c…` | 21 594 |
| `backend/pruebas_v3141.py` | `c8dd87e4d2031ec9…` | 13 721 |
| `backend/preparar_ui_v3141.py` | `139aca914998924a…` | 4 998 |
| `frontend/script.js` | `75193b2e4d405e86…` | 222 948 |
| `frontend/idiomas/es.json` | `8f9a64a97775d3ba…` | 47 522 |
| `frontend/idiomas/ca.json` | `75cb342fd1f30b12…` | 47 088 |
| `frontend/idiomas/en.json` | `c101f1d7fd6f0398…` | 45 028 |
| `version.txt` | `e1cff692a42a11c5…` | 6 |
| `documentacion/CHANGELOG.md` | `6398175757f82a8a…` | 6 487 |
| `documentacion/COLA-TRABAJO.md` | `40abed6d5bf82cee…` | 6 133 |
| `documentacion/MEJORAS-v3.14.1.md` | `a9006464956e481c…` | 12 781 |
| `documentacion/REGISTRO-DESPLIEGUE-v3.14.1.md` | ver `MANIFIESTO.json` | 8 368* |
| `documentacion/PROGRESO.md` | `9da3dd09d70e4bf8…` | 172 270 |
| `documentacion/cola.json` | `b4d0009ed355268d…` | 9 249 |

Hashes completos en `MANIFIESTO.json` del paquete. Verificado: cada fichero del
paquete coincide byte a byte con el repositorio del que se probó (comprobación
`shasum -a 256` repo ↔ paquete, 14/14 idénticos).

---

## 3. Pruebas ejecutadas (resumen; detalle en `MEJORAS-v3.14.1.md`)

- **Batería específica** `pruebas_v3141.py`: **50 comprobaciones, 0 fallos**
  (respuesta inmediata, trabajo único, estados, persistencia con reinicio simulado
  por subproceso, fallo vigente/caducado, 10 peticiones simultáneas sin duplicar,
  tamaños de texto, invariantes del frontal, i18n es/ca/en, ausencia de excepciones
  por documento o usuario).
- **Regresión**: 574 comprobaciones en verde — ia_asincrona 21, editorial 111,
  corrección 118, regresión 90, i18n 70, idiomas 34, i18n_backend 6, clave_nvidia
  24, aislamiento 50, free_trial 36, consolidación 69.
  `pruebas_literario`: 3 fallos de la fixture `/tmp/lds_doc20.txt`, idénticos con el
  código previo (no regresión).
- **Interfaz (navegador real, servidor de pruebas aislado en 127.0.0.1:5401 con
  proveedor simulado)**: los 12 escenarios pedidos, todos ✔:
  1 análisis rápido · 2 y 3 trabajos más largos que el horizonte (escalado:
  horizonte real de 16 s, trabajo de 35 s; horizonte por defecto ~50 min ≫ 14 min
  del peor caso) · 4 cambio de documento con análisis activo · 5 borrado con
  análisis activo · 6 respuesta tardía del análisis anterior · 7 recuperación de un
  trabajo tras recargar · 8 recuperación desde caché · 9 fallo del proveedor con
  motivo real · 10 sin duplicados (15 llamadas para 8 documentos; 3 re-análisis del
  mismo documento → 0 llamadas) · 11 conservación de resultados · 12 Literario y
  Editorial operativos.
- **Persistencia real**: con el servidor reiniciado (memoria vacía), la lectura se
  recuperó desde `cache_ia.json` en 0,25 s.
- **Hallazgos durante el desarrollo** (4 defectos reales corregidos): carrera
  identidad↔sesión en la reanudación; horizonte medido desde la edad del trabajo;
  «toma del control» por una consulta tardía; bloque huérfano tras re-renderizar el
  panel.

---

## 4. Procedimiento de despliegue (CUANDO EL PROPIETARIO AUTORICE)

1. **Prechecks**: `/health` en producción → `3.14.0`; `auth.js` e `i18n.js` con
   fecha y tamaño previos anotados; `/datos/` intacto.
2. **Copia de seguridad** de los ficheros a sobrescribir (los 8 de código + los 3
   idiomas) desde producción por SFTP, con SHA-256 por descarga.
3. **Transferencia**: un fichero por sesión SFTP (puerto 2022), verificando tamaño
   en sesión; ruta remota `/LibraryDS-OuiHeberg/`. Orden: `backend/app.py` →
   `backend/version.txt` → `frontend/idiomas/*.json` → `frontend/script.js` →
   `version.txt` → (pruebas y documentación, opcionales: no las sirve el frontal).
4. **Verificación por descarga**: SHA-256 remoto ↔ `MANIFIESTO.json`, 14/14
   (o los transferidos). Frontal servido byte a byte.
5. **Reinicio**: botón de OuiPanel (SFTP-only; solo el propietario puede pulsarlo).
6. **Comprobaciones tras el reinicio**: `/health` → `3.14.1`; `en_proceso` inmediato
   en `/analyze_ia` y `/literario_ia`; ciclo completo con clave real; recarga de
   página con recuperación; cambio de documento con trabajo activo; i18n; rutas
   protegidas 401/403; `/datos/` y `auth.js` intactos.

## 5. Rollback

1. Copiar `versiones/pre_v3141_20261111_153959/` sobre los ficheros cambiados
   (`backend/app.py`, `frontend/script.js`, `frontend/idiomas/{es,ca,en}.json`,
   `version.txt`, `backend/version.txt`).
2. Reiniciar por OuiPanel; `/health` → `3.14.0`.
3. En producción, alternativa ya conocida: re-desplegar el paquete v3.14.0
   (`versiones/paquete_v3.14.0_20261111_090733/`) siguiendo el registro de entonces.
4. `cache_ia.json` (si existe) es prescindible: borrarlo no rompe nada (el motor
   calcula bajo demanda).

## 6. Incidencias

- Ninguna. Las pruebas con proveedor real quedan pendientes del despliegue
  autorizado (igual que en v3.14.0, la validación real con clave NVIDIA se hace en
  producción tras el reinicio).

---

## 7. DESPLIEGUE EJECUTADO (11/11/2026, autorizado por el propietario)

### 7.1 Clave NVIDIA (sin revelar nada)

- `~/Desktop/nvidia.txt` localizado (70 B, accesible, no vacío); leído de forma
  protegida (variable de shell / fichero de configuración 0600 efímero), **nunca
  mostrado ni registrado**. El fichero del Escritorio no se ha modificado ni borrado.
- **Comparación con producción por hash:** el secreto de producción
  (`/datos/secrets/lds_nvidia_key`, 0600, 70 B) tiene el **mismo SHA-256** que la
  clave del Escritorio → **no se transfirió ni se tocó el secreto** (no había nada
  que actualizar).
- **Validación real del proveedor** (antes de desplegar): petición mínima a
  `https://integrate.api.nvidia.com/v1/chat/completions` → **HTTP 200 en 0,57 s**,
  modelo `stepfun-ai/step-5-preview` operativo (el `content` vacío con
  `max_tokens` límite es el comportamiento conocido de Step 5: gasta el presupuesto
  en razonamiento; el flujo de LibraryDS no limita tokens).

### 7.2 Comprobaciones previas (todas correctas)

| Comprobación | Resultado |
|---|---|
| Producción en v3.14.0 antes del despliegue | ✔ `/health` → `3.14.0` |
| Integridad del paquete (16 ficheros + SHA-256) | ✔ 16/16 según MANIFIESTO.json |
| Paquete == versión probada | ✔ 10/10 ficheros de código idénticos al repo probado |
| Respaldo recuperable de los ficheros a sustituir | ✔ 7/7 descargados y coincidentes con v3.14.0 |
| Rollback a v3.14.0 disponible | ✔ 14/14 ficheros íntegros |
| Protegidos y datos anotados antes | ✔ `auth.js` 76 633 B (9 nov), `i18n.js` 15 790 B (7 nov), `/datos/` (usuarios 690 B, sesiones 6 866 B, secretos 0600) |

### 7.3 Transferencia y verificación

- **7 ficheros** transferidos por SFTP (uno por sesión, con verificación de tamaño
  en sesión): `backend/app.py`, `backend/version.txt`,
  `frontend/idiomas/{es,ca,en}.json`, `frontend/script.js`, `version.txt`.
  (Pruebas y documentación quedan en el repositorio/paquete: no las sirve el frontal,
  igual que en el despliegue de v3.14.0.)
- **Verificación por descarga + SHA-256: 7/7 idénticos** al MANIFIESTO.
- **Incidencia resuelta sin daño:** el primer intento de subida usó rutas relativas y
  el servidor SFTP trabaja en `/`: los ficheros cayeron en la raíz. Se detectaron,
  se eliminaron de la raíz (sin tocar `/datos/` ni `/LibraryDS-OuiHeberg/`) y se
  re-subieron con rutas absolutas. Producción no llegó a servir esos ficheros.
- **Reinicio:** pulsado por el propietario en OuiPanel. El código nuevo quedó
  confirmado por la forma de la respuesta (`estado`, `huella`, `edad_s`).

### 7.4 Validación NVIDIA real (en producción, con la clave del servicio)

- `/literario_ia`: `en_proceso` (0 s) → **completado en 25,7 s** con lectura real
  completa (valoración, 4 fortalezas, 4 riesgos, registro culto, voz narrativa) y
  contraste con el motor local («1 de 2 aspectos comparados coinciden…»).
- `/analyze_ia`: **completado** con lectura real, checklist («la IA discrepa en 2
  aspectos…») y contraste (0 de 4 aspectos medidos coinciden).
- **Camino de fallo real observado:** tras varias llamadas seguidas, NVIDIA devolvió
  **HTTP 429 Too Many Requests**; la interfaz mostró el motivo real («La IA no pudo
  completar la lectura: HTTP 429 … El análisis local está completo.») con el análisis
  local intacto y sin fugas de clave. El camino de éxito se volvió a comprobar en la
  interfaz con la lectura real recuperada desde la caché persistente.
- **Persistencia:** `/datos/cache_ia.json` (12 186 B, 0600) con 12 entradas
  (7 completadas, 5 fallos); campos solo `estado/ia/inicio/motivo/ts`; sin claves ni
  datos de usuario (verificado).

### 7.5 Pruebas funcionales en producción (interfaz real)

| Comprobación | Resultado |
|---|---|
| `/health` → v3.14.1 | ✔ |
| Carga de la aplicación | ✔ (versión visible) |
| Login / sesión (invitado) | ✔ identidad asignada, sesión conservada tras recargar |
| Idiomas es/ca/en | ✔ conmutación real verificada |
| Usuarios y datos intactos | ✔ usuarios 690 B, uploads, config, eventos sin cambios |
| Análisis Literario (local) | ✔ 27 marcas, 10 métricas, resumen |
| Análisis Editorial (local) | ✔ 11 indicadores, 9 ítems de checklist |
| Trabajos largos activos | ✔ trabajo real de 25,7 s seguido activo hasta completarse |
| Cambio de documento con análisis activo | ✔ huella del seguimiento = documento nuevo; resultados del anterior fuera |
| Borrado de documento | ✔ seguimiento y marcador invalidados, 0 resultados residuales |
| Recuperación tras recargar | ✔ documento y sesión restaurados |
| Caché persistente | ✔ lectura real servida desde caché sin llamar al proveedor |
| Rutas protegidas sin sesión | ✔ 401 en `/literario`, `/analyze`, `/correccion`, `/traducir`, `/api/idiomas` |
| Errores nuevos en consola | ✔ ninguno (solo el aviso preexistente de `ocr-profundo.js`) |
| `auth.js`, `i18n.js`, `/datos/`, secretos | ✔ intactos |
