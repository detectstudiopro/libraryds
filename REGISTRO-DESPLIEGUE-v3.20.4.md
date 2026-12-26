# Registro de despliegue · LibraryDS v3.20.4

Cuatro defectos del panel «Consultes IA» medidos en producción con la v3.20.3 ya
desplegada (17/11/2026). Servicio OuiHeberg #75382. Continúa el formato del
registro de v3.20.3: qué fallaba, por qué, qué se cambió y cómo se verifica.

## 1 · Qué fallaba (cuatro causas raíz, medidas)

| # | Síntoma | Causa raíz (verificada) |
|---|---|---|
| 1 | «Análisis de imagen» con una fotografía sin texto respondía «no se reconoció texto… prueba con una imagen que contenga texto» | La ruta solo hacía OCR local y respondía **sobre el texto reconocido**. Sin texto no había respuesta: un informe de motor disfrazado de análisis. No existía camino alguno hacia el motor de visión. |
| 2 | La visión no funcionaba en el servidor (y nadie lo sabía) | `ocr_orquestador.nvidia_disponible()` leía la clave **únicamente del Llavero de macOS** (`security find-generic-password`), comando que no existe en el contenedor Linux. Medido en local con una clave vieja: `HTTP 403`. El servidor tiene clave válida en `/datos/secrets/lds_nvidia_key`, pero el código no la pedía: la capa de visión (OCR profundo incluido) quedaba muda sin mensaje alguno. |
| 3 | Para generar una imagen había que buscar el cargador **debajo del resultado** | La zona IMAGEN estaba al final de la columna derecha del panel, después del resultado. El usuario leía la respuesta y aún no había visto dónde se carga la imagen. |
| 4 | «Texto → imagen» con un prompt en catalán o español devolvía una imagen que no tenía que ver (medido: «un nen amb un gelat…» → retrato de mujer adulta) y, cuando Pollinations agotaba la cuota, llegaba «Error del generador: 402» | El generador gratuito (flux) solo entiende prompts en inglés, y el prompt se enviaba tal cual se escribía. Además el HTTP 402 se propagaba al usuario como código crudo. |

## 2 · Correcciones

- **`backend/ocr_orquestador.py`**: nuevo `_llave_nvidia()` — pide la clave
  primero a `clave_nvidia` (variable de entorno o fichero privado
  `<datos>/secrets/lds_nvidia_key`, válido en Linux y macOS) y deja el Llavero
  como reserva del Mac. `_nvidia_llamar()` acepta `prompt=` (describe en vez de
  transcribir) y `timeout=` (180 s: nadie espera 15 minutos en el navegador).
  Nueva `analizar_visual(imagen, prompt)` con el mismo motor que el OCR profundo
  (NVIDIA, o AHM7x si se activa), que degrada a `(None, motivo)` sin inventar
  descripción, y `_b64_para_vision()` que respeta el límite de peso del
  endpoint. `_motor_vision()` no cambia.
- **`backend/app.py`**: `/imagen/analizar` llama a `analizar_visual()` y
  devuelve `analisis_visual`, `motor_analisis` y `aviso_vision` (motivo real
  cuando falla). El OCR y los metadatos se conservan igual. `/imagen/generar`
  traduce el prompt con la cadena de IA (`_prompt_para_generador`), maneja el
  402 con mensaje explicativo y alternativa PixelSter, y admite
  `pollinations_modelo` en `config_ia.json`.
- **`backend/i18n.py`**: cuatro claves nuevas en es/ca/en (`img_analisis_pictorico`,
  `img_sin_motor`, `img_respuesta_ocr`, `img_aviso_vision`).
- **`frontend/index.html`**: la zona IMAGEN se mueve a la columna izquierda,
  antes de la instrucción y del botón; se retira el bloque antiguo de la
  columna derecha (verificado: un solo `id="zona_imagen"` y un solo
  `id="selector_imagen"`).
- **`frontend/style.css`**: `#zona_imagen` / `#zona_instruccion` con el aspecto
  de tarjeta de `.fuente-caja`, para que el recorrido se lea de un vistazo.
- **`frontend/script.js`**: el resultado de imagen pinta primero el análisis
  pictórico, con el motor que lo hizo, y debajo el OCR y los metadatos; la
  cabecera distingue «ANÁLISIS PICTOGRÁFICO» de «ANÁLISIS LOCAL». El generador
  muestra la nota del prompt cuando se tradujo (o no se pudo traducir).
- **`frontend/escritor.js` / `script.js`**: el universo del Escritor y el botón
  de novedades se registran en `ldsRegistrarRepintado`, que ya existía, para
  repintarse al cambiar de idioma (antes el botón se quedaba en el idioma
  anterior).
- **Versión**: `3.20.3` → `3.20.4`, con su sección en el CHANGELOG. Como la
  versión cambia, el aviso de novedades se muestra una vez más.

## 3 · Ficheros modificados (subida por SFTP)

| Fichero | Motivo |
|---|---|
| `backend/app.py` | rutas `/imagen/analizar` y `/imagen/generar` |
| `backend/ocr_orquestador.py` | clave portable, `analizar_visual()`, timeout |
| `backend/i18n.py` | cuatro claves nuevas |
| `frontend/script.js` | resultado del análisis y nota del prompt, repintado |
| `frontend/escritor.js` | repintado al cambiar de idioma |
| `frontend/index.html` | orden del panel Consultes IA |
| `frontend/style.css` | tarjetas de IMAGEN e INSTRUCCIÓN |
| `backend/pruebas_vision_imagen.py` | batería nueva |
| `backend/pruebas_generador_imagen.py` | batería nueva |
| `CHANGELOG.md` | sección v3.20.4 (la lee el aviso de novedades) |
| `version.txt` | 3.20.4 |

## 4 · Verificación en local antes de subir

- `backend/pruebas_vision_imagen.py` 27/27, `backend/pruebas_generador_imagen.py`
  25/25 (motor y generador simulados: sin gasto).
- Sin regresión: `pruebas_ocr_orquestador.py` 81/81, `pruebas_clave_nvidia.py`
  24/24, `pruebas_i18n_backend.py` 6/6.
- Frontal: `node --check` limpio en `script.js`, `escritor.js`, `auth.js`;
  baterías jsdom correctas (salvo `dom_traduccion.js`, con 10 fallos
  **preexistentes** reproducibles con el paquete v3.20.3).

## 5 · Verificación en producción (después del reinicio)

Pendiente de completar con evidencia: versión 3.20.4 en el badge, diálogo de
novedades con las viñetas de v3.20.4, y análisis pictórico real sobre la imagen
de prueba (que en local devuelve 0 caracteres de OCR: solo el motor de visión
puede describirla).

## 6 · Reversión

Si hiciera falta: los ficheros originales v3.20.3 están en
`versiones/paquete_v3.20.3_despliegue_20261117_065313/`. `ocr_orquestador.py` y
`app.py` requieren reinicio; `style.css`, `index.html` y `script.js`, solo
recargar la página.

## 5 · Verificación en producción (después del reinicio)

| Comprobación | Resultado |
|---|---|
| `/health` | `{"status":"ok","version":"3.20.4"}` — la versión activa es la nueva |
| Frontal servido (`/`) | 200; `?v=3.20.4` en todos los activos (CSS, JS, imágenes) |
| `frontend/script.js` | **idéntico** al del paquete (SHA-256) |
| `frontend/style.css` | **idéntico** al del paquete (SHA-256) |
| `frontend/escritor.js` | **idéntico** al del paquete (SHA-256) |
| `frontend/index.html` | **idéntico** salvo `{{LDS_VERSION}}` → `3.20.4` que sustituye el servidor (comprobado normalizando esa marca) |
| Panel «Consultes IA» en el HTML servido | orden correcto: `zona_mejorar_imagen` → `zona_imagen` → `zona_instruccion` → `acciones-izquierda` → `resultado_derecha`, un solo `id="zona_imagen"` y un solo `id="selector_imagen"` |
| Registro remoto (LS por SFTP) | `backend/app.py` 305465 B, `backend/i18n.py` 75867 B, `backend/ocr_orquestador.py` 53601 B y los 4 ficheros del frontal con la fecha y el tamaño del paquete |

El servidor sustituye `{{LDS_VERSION}}` al servir `index.html`, así que la
comparación byte a byte solo es válida normalizando esa marca: es el único
motivo por el que el hash del `index.html` remoto no coincide con el del
paquete, y queda documentado aquí para no confundirlo con una subida fallida.
