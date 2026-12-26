# Auditoría de despliegue v3.14.0 — informe técnico

**Fecha:** 11 de noviembre de 2026
**Alcance:** auditoría previa al despliegue de v3.14.0 en OuiHeberg (#75382).
**Producción: INTACTA en v3.13.0. No se ha transferido nada, no se ha
modificado ningún dato, no se ha escrito ninguna clave y no se ha reiniciado.**

---

## 1. Compatibilidad real con el servidor

| Comprobación | Resultado | Evidencia |
|---|---|---|
| Código local ↔ producción | **idéntico** salvo los 5 ficheros que cambian | MD5/tamaño de los 19 módulos de `backend/` |
| Versión de Python | producción **3.13**; paquete validado con **AST de 3.13** y ejecutado con el que tiene **Flask 3.1.3** (la versión exacta que producción declara) | `requirements.txt` remoto + simulación |
| Dependencias nuevas | **ninguna** (todo lo añadido es librería estándar: `threading`, `os`, `re`, `time`, `hashlib`) | comparación de imports producción → paquete |
| Sintaxis | los 6 ficheros Python del paquete, correctos | AST |
| Servidor web | gunicorn tras proxy openresty (puerto 3276, HTTPS por duckdns) | cabecera `Server: gunicorn` |
| Tiempo de ejecución | proxy ≈ 90 s | medido: 3 peticiones reales cortadas a los 90 s exactos |
| Permisos y rutas | `/datos/` con `usuarios.json` 0600, `secrets/` 0700, fichero de clave 0600 | SFTP |
| Variables de entorno | solo `PORT` y `LDS_DATOS` en el arranque | procedimiento de OuiPanel |

**Conclusión de compatibilidad:** v3.14.0 no necesita ninguna dependencia
nueva y no cambia ninguna ruta existente salvo añadir el comportamiento
asíncrono a dos endpoints que ya existen.

## 2. Dos hallazgos que cambian el despliegue

### H1 · `frontend/auth.js` de producción es MÁS NUEVO que el local
Producción tiene la versión del rediseño de acceso v3.7.0 (66.633 B); el repo
local conserva una anterior (76.175 B con la 3.8.0). **Sobrescribirla sería una
regresión de acceso.** → **`auth.js` queda EXCLUIDO del paquete** y se conserva
en producción. Documentado en el manifiesto (`no_sobrescribir`).

### H2 · `capa_linguistica.py` tiene en producción un fallo no corregido
Un `IndexError` real en textos cortos o transcripciones de OCR (`j = i + 1`
sin tope). Corregido y probado en local desde v3.11.0, pero **nunca
desplegado**. Se ha incluido en el paquete (con su grupo de pruebas 6b, 9/9).

## 3. Integridad del paquete

Paquete definitivo: `versiones/paquete_v3.14.0_20261111_090733/`
**14 ficheros**, todos con SHA-256 verificado contra `MANIFIESTO.json`; el
manifiesto declara además 14 rutas que **no** deben sobrescribirse.
Sin ficheros temporales, sin `.pyc`, sin secretos (la coincidencia `nvapi-` en
la documentación es la palabra que describe la búsqueda, no una clave).

## 4. Revisión de los cambios

| Cambio | Qué hace | Prueba |
|---|---|---|
| IA asíncrona (`app.py`) | responde `en_proceso` al instante, lanza un hilo único por contenido, guarda fallos para que el sondeo termine | 21 comprobaciones (`pruebas_ia_asincrona.py`) |
| Sondeo del frontal (`script.js`) | consulta cada 20 s hasta 6 min; detiene si cambia la sesión | 5 comprobaciones nuevas en `pruebas_literario.py` (grupo 10) |
| Resumen literario | todas las frases repetidas con su tipo; matiz de duplicados; recuento legible; plurales | auditoría 29/29 |
| i18n | +7 claves con singular/plural | i18n 70/70 |
| `capa_linguistica.py` | corrige el `IndexError` de producción | grupo 6b (9/9) |

**Pérdida detectada y corregida durante la auditoría:** el sondeo del frontal
había desaparecido del paquete (una restauración intermedia sobreescribió
`script.js`). Restaurado y ahora protegido por el grupo 10.

## 5. Pruebas ejecutadas (todas en local)

**948 comprobaciones en verde** en 19 baterías, más 21 del asíncrono:
editorial 112, literario 70, auditoría 29, i18n 70, regresión 90, corrección
118, consolidación 69, aislamiento 50, auth 95, cierre 42, free trial 36,
idiomas 34, i18n backend 6, manual 10, clave NVIDIA 24, OCR backend 18, OCR
orquestador 81, OCR flujo 22, **asíncrono 21**.

## 6. Evidencia del funcionamiento asíncrono

| Requisito | Evidencia |
|---|---|
| Respuesta inmediata | 0,016 s con `en_proceso` |
| Un solo trabajo por contenido | 1 llamada al proveedor con 7 peticiones |
| Sondeo que recupera el resultado | sí, en 2,1 s (proveedor simulado) |
| Sin duplicados | verificado también con 3 documentos concurrentes |
| Tamaños | 55 / 12.004 / 120.007 caracteres, una llamada cada uno |
| Concurrentes | 3 documentos a la vez, 3 resultados correctos, 3 llamadas |
| Aislamiento | caché por contenido; nunca resultados de otro texto |
| Errores | fallo del proveedor → motivo honesto y checklist de aviso |
| Abandonado | el trabajo termina y queda disponible |
| Límite de caché | 4-5 análisis; al superarse se recalcula (coste de tiempo, nunca error) |
| Reconexión | el sondeo puede reiniciarse: el resultado sigue en caché |
| Detrás del proxy | **pendiente de validación real** (ver §10) |

## 7. Autenticación, sesiones y aislamiento

Verificado con almacén aislado (no toca producción): admin, pro y free inician
sesión; `/documentos` y `/api/admin/usuarios` devuelven **401 sin sesión**; los
análisis de dos usuarios son independientes; cada usuario ve solo sus
documentos. Las peticiones asíncronas no alteran la autenticación (las rutas de
IA son públicas por diseño desde v3.12.0, como `/analyze_ia`).

## 8. OCR

- Convencional y orquestador: **81/81 y 22/22**, sin cambios.
- Detección de escaneado y dependencias del servidor: intactas.
- **OCR con visión**: sigue dependiendo del Llavero de macOS; **no se ha
  tocado** ni se ha copiado ninguna clave. Tarea independiente.

## 9. Reversión completa comprobada

Copia exacta de los **14 ficheros** que v3.14.0 sobrescribe, descargados del
servidor antes de tocar nada:
`versiones/copia_produccion_v3.13.0_antes_v3.14.0_20261111_083010/`
con `REVERSION-v3.13.0.md` y verificación SHA-256 + tamaño remoto de cada uno.
**No se restaura nada en producción** (solo está preparado).

## 10. Demostrado, simulado y pendiente

| | Qué |
|---|---|
| **Demostrado en producción (solo lectura)** | versión 3.13.0, código idéntico, 504 a los 90 s (defecto D1), caché que sí conserva el resultado, dependencias y rutas reales, `/datos/` intacto |
| **Simulado en local (entorno aislado, ficheros reales del paquete)** | 14/14 ficheros instalados con SHA-256 correcto, arranque, `/health` 3.14.0, `en_proceso` instantáneo, sondeo con 403 real de NVIDIA (transporte), secreto no servido por HTTP, admin exige sesión, reinicio y recuperación |
| **Pendiente de validación real en producción** | que el sondeo funcione **detrás del proxy** con la latencia real de Step 5; el flujo de interfaz con sesión; la recepción final en el navegador del usuario |

## 11. Riesgos residuales

1. **Validación real pendiente**: lo simulado no garantiza el comportamiento
   tras el proxy. Plan de comprobación inmediato preparado (§12).
2. **`auth.js` queda como está en producción**: si en el futuro se quiere
   sincronizar, habrá que hacerlo a propósito (no en este despliegue).
3. **Caché de 4-5 análisis**: con muchos documentos seguidos, el más antiguo se
   recalcula (coste de tiempo, nunca resultado incorrecto).
4. **Timeout de gunicorn (180 s)**: una lectura de Step 5 muy larga puede ser
   cortada por el trabajador aunque la petición HTTP ya haya respondido. Con el
   sondeo, el usuario reintenta y el resultado aparece cuando el hilo termina.
5. **Copia de OuiPanel `antes-clave-NVIDIA`**: etiquetada `standard`; no se
   presenta como garantía independiente de restauración.

## 12. Plan de despliegue (preparado, NO ejecutado)

1. Copia de seguridad en OuiPanel (el propietario) + verificación de la copia
   local `copia_produccion_v3.13.0_antes_v3.14.0_20261111_083010/`.
2. Subir los 14 ficheros, **uno por sesión SFTP**, en orden de menor a mayor,
   verificando tamaño en la misma sesión y **SHA-256 por descarga**.
3. **No tocar**: `auth.js`, `i18n.js`, `ocr*.js`, `favicon.ico`,
   `manifest.webmanifest`, `img/`, `fonts/`, `manual/`, `vendor/`, `/datos/`,
   `wsgi.py`, `requirements.txt`.
4. Reiniciar el servicio (OuiPanel).
5. Comprobación inmediata: `/health` = 3.14.0 · carga de `/` · login ·
   documento de referencia · `/literario_ia` responde `en_proceso` y el sondeo
   entrega la lectura · `/analyze_ia` igual · traducciones es/ca/en · ausencia
   de 504 · aislamiento por usuario.
6. Si algo falla: reversión con la copia local y reinicio.

## 13. Versión candidata definitiva

**v3.14.0** · 14 ficheros · `versiones/paquete_v3.14.0_20261111_090733/`
con `MANIFIESTO.json` (SHA-256) y `documentacion/`.

---

# SEGUNDA AUDITORÍA (11 nov, pre-despliegue) — proxy, auth.js, errores NVIDIA y flujo

## A. Estado inicial
- Producción: **v3.13.0** (`/health` verificado). Local: **v3.14.0**.
- Paquete `versiones/paquete_v3.14.0_20261111_090733/`: **14 ficheros, SHA-256
  correctos y sin cambios locales posteriores** (0 ficheros difieren del repo).
- Copia de reversión `copia_produccion_v3.13.0_antes_v3.14.0_20261111_083010/`:
  **14/14 ficheros con el contenido exacto de producción**. (6 de ellos son
  idénticos también en v3.14.0 —restaurarlos es un no-op inocuo— y 8 son los
  que realmente restauran v3.13.0.)

## B. Prueba del proxy (A/B real, con proxy que corta)
Proxy local que corta la conexión a los **12 s** y trabajo de IA de **30 s**
(equivalentes proporcionales de los ~90 s reales y la latencia de Step 5):

| | v3.13.0 (producción) | v3.14.0 (candidata) |
|---|---|---|
| Petición inicial | **cortada a los 12 s** → reproduce el 504 real | **`en_proceso` en 0,02 s** |
| El trabajo del servidor continuó tras el corte | sí (1 llamada) | sí (1 llamada) |
| Recuperación | solo por consulta directa | **sondeo por el proxy: resultado en 32 s** |
| Llamadas al proveedor | 1 | **1 (sin duplicados)** |
| Servidor tras la prueba | sigue sirviendo | sigue sirviendo |

**Pendiente de validación real (no simulado):** el recorrido a través del
openresty de producción con la latencia real de Step 5. Requiere desplegar.

## C. Compatibilidad con el `auth.js` real de producción
- `auth.js` envuelve `window.fetch` y reacciona a **401** («sesión caducada») y
  **403** (`prueba_caducada`). El `apiFetch` del paquete usa el `fetch` global,
  por tanto **hereda esa reacción**: si la sesión caduca durante el sondeo, el
  usuario ve el aviso.
- `API_BASE = window.location.origin` y `fetch` sin `credentials` → valor por
  defecto **`same-origin`**: la cookie `lds_sesion` viaja en todas las
  peticiones, incluido el sondeo (verificado con sesión iniciada).
- El paquete **no referencia ningún símbolo de `auth.js`** (0 coincidencias de
  `ldsAuth`/`LDS_AUTH`/`authUi`) y **no llama a ninguna ruta `/api/auth`**:
  esas 20 rutas las sigue usando el `auth.js` de producción, que no se toca.
- El paquete no modifica cookies ni sesión.

## D. Flujo completo de interfaz (sesión autenticada, servidor aislado v3.14.0)
Verificado en navegador con usuario administrador de prueba:
1. Inicio de sesión → overlay retirado, «Usuario: flujo».
2. Documento cargado (6 capítulos, 3.669 caracteres).
3. «Preparar análisis» → **resumen local publicado al instante**.
4. Bloque IA: «La lectura de la IA está llegando…».
5. **Sondeo periódico** → resultado recuperado con valoración, fortalezas,
   riesgos, repeticiones deliberadas, personajes (Clara, Iker), registro y
   **contraste con el motor local**.
6. Pestaña Editorial: 8 indicadores + checklist con «Contraste con IA
   (Step 5): discrepa en 2 aspectos… se muestran las dos lecturas».
7. Documento nuevo (sin capítulos) → elementos y legibilidad distintos, IA
   recibida de nuevo por sondeo.
8. **Caída del servidor**: la interfaz sigue viva, mantiene el resultado
   anterior y no inventa lectura; al volver el servidor, un análisis nuevo
   funciona.

**Limitación honesta detectada:** si la conexión se pierde *durante* el sondeo,
el bloque queda en «está llegando…» hasta agotar los 18 intentos (~6 min) y
después se detiene en silencio. No es un cuelgue ni un dato inventado, pero
convendría un mensaje final de «no se pudo completar».

## E. Errores de NVIDIA
Con proveedor simulado se comprobó que un fallo (HTTP/timeout) termina con
`status: success`, `ia: null` y **`motivo` concreto**, más el ítem de checklist
de aviso; la clave ficticia nunca apareció en la respuesta. **Pendiente en
producción:** distinguir 401/403/429/timeout con la clave real (el diseño ya
distingue 4xx —no reintenta— de 5xx/timeout —1 reintento—).

## F. Regresiones
Ningún fichero del repo cambió desde la pasada completa: las **948
comprobaciones siguen vigentes**. Sin dependencias nuevas, sin secretos, sin
temporales.

---

# TERCERA PARTE — DESPLIEGUE EJECUTADO Y VALIDADO EN PRODUCCIÓN (11 nov)

## G. Despliegue
- Transferidos **14/14** ficheros (uno por sesión SFTP, al primer intento).
- **SHA-256 idéntico al paquete en 14/14** (verificación por descarga).
- Frontal servido byte a byte idéntico; `auth.js` e `i18n.js` intactos.
- Reinicio por el propietario en OuiPanel. Registro: `REGISTRO-DESPLIEGUE-v3.14.0.md`.

## H. Validación real tras openresty (con clave NVIDIA real)
- **Gunicorn en 3.14.0** por prueba funcional (`en_proceso` en 0,14 s; el código
  viejo daba 504 a los 90 s).
- **Camino de éxito**: `en_proceso` 0,20 s → **lectura completa en 18 s**; un trabajo
  devolvió `contraste_ia` completo con el motor local.
- **Camino de fallo honesto**: trabajos de 507 s y 586 s → `success`, `ia: null`,
  `motivo` («The read operation timed out»); interfaz: «La IA no estaba disponible:
  el análisis local está completo.»; 0 fugas de clave.
- **`--timeout 180` no corta los hilos**: dos trabajos >500 s con estado persistido.
- Sesión de invitado con cookie en **18 sondeos**; rutas protegidas 401 (sin sesión)
  y 403 (Free en admin); módulos 200; i18n es/ca/en; documento nuevo ✔.

## I. Incidencia del proveedor (externa)
`stepfun-ai/step-5-preview` colgó con read timeout ~1 h (desde dos redes, con la
misma clave); endpoint+clave sanos (otro modelo responde 410 en 0,2 s) y
`clave_nvidia.py` idéntico al de v3.13.0 → no es del despliegue. Se recuperó y el
camino de éxito se validó después.

## J. Limitaciones nuevas (documentadas, no corregidas sin autorización)
1. Bloque IA con lectura del documento anterior si el trabajo supera el ciclo de
   sondeo del frontal (~7 min).
2. Un trabajo puede tardar hasta ~14 min (2 × 300 s + reintento) → supera la ventana.
3. 401/403/429 reales sin caso de prueba.

## K. `/datos/` y sesiones
`usuarios.json` (690 B), `config_ia.json` (29 B), `eventos_seguridad.json` (594 B),
`uploads/` y `secrets/` sin cambios. `sesiones.json` +1 invitado de mis pruebas
(dos cerradas con logout). `free_prueba.json` +874 B por un acceso Free anónimo
(función normal del producto para cualquier visitante).

## L. Dictamen
**Despliegue satisfactorio.** Riesgo residual identificado con precisión: la
ventana del sondeo frontal vs trabajos muy largos con proveedor degradado.
