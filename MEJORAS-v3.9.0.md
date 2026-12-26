# Mejoras v3.9.0 — Motor OCR universal multimotor y Análisis Editorial

**Estado: terminado y probado en LOCAL. NO desplegado en producción.**
**Producción sigue en v3.8.1 (OuiHeberg #75382): este documento no autoriza
ningún despliegue.**

---

## 1. Versión

`3.8.1 → 3.9.0`

Ficheros nuevos o modificados:

| Fichero | Qué es |
|---|---|
| `backend/ocr_orquestador.py` | **NUEVO** · motor OCR universal multimotor (924 → 1.200 líneas) |
| `backend/pruebas_ocr_orquestador.py` | **NUEVO** · 81 comprobaciones del motor |
| `backend/pruebas_editorial.py` | **NUEVO** · 78 comprobaciones del Análisis Editorial |
| `backend/pruebas_ocr_orquestador.py` | **NUEVO** · 81 comprobaciones del motor |
| `backend/pruebas_ocr_profundo.py` | **NUEVO** · 18 comprobaciones de extremo a extremo (con `--lento`) |
| `backend/app.py` | integración: subida de imágenes, PDF escaneado, OCR profundo |
| `backend/capa_linguistica.py` | corrección de un `IndexError` real |
| `backend/ocr_local.py` | **NO modificado** (sus límites cambiaron antes de esta sesión) |
| `frontend/ocr-profundo.js` | **NUEVO** · progreso real del OCR con visión |
| `frontend/script.js`, `frontend/index.html` | oferta del OCR profundo tras subir |
| `frontend/idiomas/{es,ca,en}.json` | +10 claves (`orqp_*`) |
| `resultados-ocr/IMG_2885-transcripcion.md` | **NUEVO** · transcripción del cartel de referencia |

---

## 2. Qué se ha construido: un motor, no un parche

El encargo era un motor capaz de leer **cualquier imagen desconocida** con el
mismo nivel de exigencia, y la fotografía `IMG_2885.png` como prueba de
aceptación, **nunca como plantilla de programación**.

`backend/ocr_orquestador.py` es ese motor. No contiene ni una excepción, ni una
coordenada, ni una lista de palabras propias del cartel (lo comprueba la
batería, grupo 13, con una inspección del código fuente).

### 2.1 Arquitectura

```
imagen
  │
  ├─ 1 · preproceso      enderezado (OpenCV, con reserva en PIL) sobre copias
  ├─ 2 · segmentación    RapidOCR si está; si no, Tesseract TSV (psm 3, nivel 5)
  ├─ 3 · agrupación      palabras → líneas → trozos (columnas) → párrafos
  ├─ 4 · idioma          por región, con confianza
  ├─ 5 · contraste      marcas de confianza baja / sin leer (nunca inventa)
  ├─ 6 · reconstrucción  orden de lectura por bandas (arriba-abajo, izq-dcha)
  ├─ 7 · IA multimodal  NVIDIA Step 5 Preview, con división en franjas
  └─ 8 · salida         documento estructurado + informe de cobertura
```

### 2.2 Los problemas reales que se encontraron y su causa

| # | Síntoma | Causa raíz | Solución |
|---|---|---|---|
| 1 | La IA devolvía 0 caracteres | Step 5 Preview es modelo **de razonamiento**: con `max_tokens` bajos gastaba todo el presupuesto en razonar (medido: 15.663 tokens de razonamiento, 0 de salida) | `max_tokens = 24576` |
| 2 | Regiones anchas daban HTTP 504 | el proxy rechaza payloads grandes | división en **franjas horizontales** con reintento más estrecho |
| 3 | Una imagen en blanco se leyó como 1 región | segmentación por contornos de OpenCV: acertaba en gráficos, no en texto | segmentación por **bloques del propio Tesseract** (él dice dónde está cada palabra y con qué confianza) |
| 4 | Filas fantasma con confianza inventada | una palabra con salto de línea dentro partía la fila del TSV y el trozo sobrante se parseaba como palabra con coordenadas falsas | filtro por `level=5`, `word_num>0` y texto sin tabulador/salto |
| 5 | Importes («12,00») y códigos desaparecían | un filtro de filas fantasma descartaba también las palabras numéricas reales | filtro que solo mira el tabulador/salto |
| 6 | Columnas fundidas en una sola caja | el agrupador unía trozos vecinos sin mirar su anchura | corte por huecos grandes + fusión con **control de proporción de anchura** |
| 7 | Fila de cabecera del TSV en el texto | mismo origen que #4 | filtro de nivel |
| 8 | **Dos procesos se pisaban la imagen** | rutas temporales FIJAS (`/tmp/lds_tess_full.png`): dos subidas a la vez leían la imagen del otro | `tempfile.mkstemp`, fichero único por llamada |
| 9 | La marca de «dudoso» se perdía | `_lineas()` no la propagaba al bloque | se propaga; si la IA lee la región, la lectura de visión manda |
| 10 | `nvidia_disponible()` daba False con clave presente | se usaba `--a` en vez de `-a` en `security` | corregido |
| 11 | `NameError: json` / `io` | imports dentro de funciones | módulo |
| 12 | `IndexError` en `segmentar()` | la última línea del texto podía ser epígrafe: `j = i + 1` salía del rango | `j = min(i + 1, n - 1)` |

### 2.3 Lo que mide el motor (y lo que no)

| Motor | Función medida |
|---|---|
| Tesseract 5.5.3 (163 idiomas) | segmentación (TSV) y lectura local; mejor catalán |
| RapidOCR | detección de regiones cuando está instalado (no lo está en este equipo: el motor degrada y funciona) |
| NVIDIA Step 5 Preview (visión) | transcripción de cada región: **corrige lo que Tesseract lee mal** («hàbils per a passejades amb cavall», «Sant Miquel d'Olèrdola») |
| OpenCV | enderezado |
| pypdfium2 | renderizado de PDF escaneados al mismo pipeline |

---

## 3. Integración en LibraryDS

### 3.1 Subida de imágenes (`_texto_de_imagen`)

Orden real: **motor universal (local) → RapidOCR → Stirling → OCR del navegador**.
El motor universal se intenta primero y degrada sin lanzar: si no puede, el
recorrido de siempre sigue intacto.

La subida devuelve ahora, además de lo de siempre:

```json
{
  "ocr": true,
  "motor": "orquestador (tesseract)",
  "ocr_regiones": 7,
  "ocr_idiomas": ["ca", "es", "fr"],
  "ocr_profundo": true
}
```

Y el documento guarda `ocr_doc`: las **regiones con su idioma, posición, motor y
confianza**, para que Corrección, Traducción, Literario y Editorial reciban la
organización del original, no una cadena plana.

### 3.2 PDF escaneado (Fase C)

Con RapidOCR ausente, el motor universal renderiza cada página con pypdfium2 y
aplica el mismo pipeline. Las páginas que ya tenían texto **no se releen** (no
se duplica). Esto arregló 12 comprobaciones de `pruebas_ocr_flujo.py` que
estaban en rojo por el entorno.

### 3.3 OCR profundo con progreso real (nuevo)

Tres rutas nuevas, todas con la comprobación de propiedad de siempre:

| Ruta | Para qué |
|---|---|
| `POST /api/documents/<id>/ocr/profundo` | arranca la pasada con visión en **segundo plano** |
| `GET /api/documents/<id>/ocr/profundo` | progreso real: %, fase, segundos, regiones hechas/pendientes, motores |
| `POST /api/documents/<id>/ocr/profundo/aplicar` | aplica la transcripción terminada |

Nunca se lanza sola: la subida la **ofrece** (`ocr_profundo: true`) y decide el
usuario. La interfaz no cambia: se reutiliza el mismo panel de progreso del OCR
del navegador (`frontend/ocr-profundo.js`, +10 claves de i18n en es/ca/en).

**Reanudación:** cada región transcrita se guarda en
`backend/datos/ocr_progreso/<md5>.json`. Si el proceso se interrumpe, el
siguiente reutiliza lo ya hecho (emparejado por posición) y no vuelve a
consumir cuota.

---

## 4. Análisis Editorial (Fase 4)

### 4.1 Defectos reales corregidos

| Síntoma | Causa | Corrección |
|---|---|---|
| «Texto sin división en varios párrafos» sobre una novela de 80.000 palabras | `_PARRAFOS_RE` partía **solo por línea en blanco**: un .docx (un párrafo por línea) contaba como UN párrafo | párrafo = línea en blanco **o** línea nueva con mayúscula/cifra; las líneas partidas (minúscula o renglón previo sin puntuación) se unen |
| «1 escena, 79.809 palabras, 100 %» en todas las categorías | `_escenas()` partía por línea en blanco: un texto con un párrafo por línea daba un único bloque | usa `_parrafos()`: la novela real da 331 escenas románticas, 616 de diálogo con 1.079 intervenciones, 370 de descripción |
| `IndexError` con textos cortos de OCR | `segmentar()` desbordaba el índice con la última línea como epígrafe | `j = min(i + 1, n - 1)` + prueba de regresión |

### 4.2 Resultado medido con la novela real

`Los cuatro vértices del corazón_ El salto` (79.666 palabras, 3,1 s):

| Dimensión | Puntuación | Qué dice |
|---|---|---|
| ritmo | 10.0 | longitud media de oración equilibrada (11,68 palabras) |
| diálogo | 7.3 | 41 % de las líneas contiene diálogo |
| estructura | 5.8 | 1.531 párrafos, media de 52 palabras |
| coherencia temporal | 2.7 | 680 referencias (0,9 %) |
| coherencia espacial | 2.4 | 397 marcadores (0,5 %) |
| personajes | 10.0 | Andrea (987), Marc (799), Laura (277) |
| repeticiones | 9.1 | sin repeticiones relevantes |
| descripción | 10.0 | léxico descriptivo 2,0 % (1.610 marcas) |
| **global** | **7.2/10** | 2 recomendaciones accionables |

Las ocho puntuaciones están **explicadas** (mensaje + recomendación cada una) y
la lista de personajes avisa de que es pista estadística, no verdad.

---

## 5. Validación universal con imágenes que el motor no había visto

8 imágenes de `~/Desktop/Textos_prova/` (fotografías, capturas, imágenes
restauradas), sin ninguna adaptación por imagen:

| Imagen | Resultado | Corrección |
|---|---|---|
| fotografía de dos niños (003BN.jpg) | 0 regiones | **correcto**: no hay texto |
| cuadro/pintura (resultado_consulta.png) | 0 regiones | **correcto**: no hay texto |
| foto de pantalla con documento (mejor.vision.jpg, 4032×3024) | 10 regiones, 1.224 caracteres, ca/es/fr | lee «versión definitiva perfecta de todos los diccionarios» |
| foto recortada (mejor_recortada.png, 3928×3008) | 8 regiones, 1.264 caracteres | lee «Objetivo de esta sesión: sustituir pyspellchecker» |
| foto de objeto con etiqueta (objetivo_calidad.png) | 3 regiones, 40 caracteres | lee parcialmente la marca |
| imágenes restauradas | 0 regiones | correcto: no hay texto |

---

## 6. Pruebas

17 baterías ejecutadas en local (más `pruebas_ocr_profundo.py`, que hace falta
lanzar con `--lento`: la pasada de visión es real y tarda ~8 min; resultado
medido: **18/18**).

```
BATERÍA                             OK  FALLO   OMIT
pruebas_regresion                    90      0      0
pruebas_consolidacion                69      0      0
pruebas_i18n                         70      0      0     (antes 69/1)
pruebas_i18n_backend                  6      0      0
pruebas_ocr_backend                  18      0      0
pruebas_ocr_flujo                    22      0      1     (antes 10/12)
pruebas_ocr_local                    19      1      7     (antes 18/1)
pruebas_correccion                  118      0      0
pruebas_cierre_correccion            42      0      0
pruebas_aislamiento                  50      0      0
pruebas_free_trial                   36      0      0
pruebas_auth_oauth                   95      0      0
pruebas_v270                         66      2      0
pruebas_auditoria_v2515              29      0      0
pruebas_idiomas                      34      0      0
pruebas_editorial                    78      0      0     NUEVA
pruebas_ocr_orquestador              81      0      0     NUEVA
────────────────────────────────────────────────────────
TOTAL                               923      3      8
```

Los dos grupos nuevos (`pruebas_editorial`, `pruebas_ocr_orquestador`) cubren,
entre otras cosas, los defectos reales encontrados: párrafos partidos por líneas
duros, escenas contadas como una sola, números borrados por el filtro del TSV,
colisiones entre procesos por rutas temporales fijas, `IndexError` en la capa
lingüística, y la genericidad del motor (inspección del código fuente para
comprobar que no contiene reglas ni listas de la imagen de referencia).

### Fallos que NO son de este trabajo (verificados)

- `pruebas_ocr_local` 13.1: `ocr_local.py` se modificó el 9-nov 18:43 (antes de
  esta sesión) y sus límites ya no coinciden con los que espera la prueba
  (10 páginas / 200 ppp / 45 s / 1 simultáneo / 128 MB frente a 100/100/300/4/48).
- `pruebas_v270` C.7 y C.9: comprueban el formulario de acceso en `auth.js`,
  rediseñado el 9-nov 14:35 (copia en
  `COPIA-ANTES-REDISENO-LOGIN-20261109-025305/`).

Las pruebas 9.2/9.2b y 13.3/13.3b de `pruebas_ocr_local` se reescribieron porque
su premisa cambió: con dos motores independientes, romper RapidOCR ya no deja el
documento sin texto. Ahora comprueban las dos cosas: que el orquestador lo lee
igual, y que con **los dos** motores fuera la aplicación degrada como siempre.

---

## 7. Resultados exportables

| Fichero | Contenido |
|---|---|
| `resultados-ocr/IMG_2885-transcripcion.md` | transcripción completa del cartel + informe de cobertura |
| `resultados-ocr/IMG_2885-comparativa-motores.md` | comparativa Tesseract / RapidOCR / IA |
| `resultados-ocr/IMG_2885-validacion-universal.md` | validación con otras 8 imágenes |
| `backend/ocr_orquestador.py` | el motor |
| `backend/datos/ocr_progreso/` | resultados parciales (reanudación) |

## 8. Lo que queda sin resolver (dicho con claridad)

1. **RapidOCR no está instalado en este equipo.** La segmentación recae en
   Tesseract TSV, que funciona; el motor está probado en ese modo, pero la ruta
   RapidOCR no se ha podido medir aquí.
2. **Dos de cada seis franjas de una región muy ancha dan 504** la primera vez;
   se resuelve con el reintento más estrecho, pero el proceso completo de un
   cartel grande tarda ~27 minutos.
3. **Etiquetas pequeñas del mapa** del cartel de referencia no se recuperan
   todas: están inventariadas como dudosas en el apartado 8, no completadas.
4. Los fallos previos de `pruebas_ocr_local` (13.1) y `pruebas_v270` (C.7, C.9)
   siguen ahí porque su causa es anterior a este trabajo y corregirlos implicaría
  tocar configuración de producción y el rediseño del acceso, que no están en
  este encargo.
