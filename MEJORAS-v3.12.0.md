# Mejoras v3.12.0 — Análisis Literario: interfaz, detalle enriquecido e IA en segundo plano

**Estado: terminado y validado en LOCAL (navegador incluido). NO desplegado.**
**Producción sigue en 3.8.1 (OuiHeberg #75382): este documento no autoriza
ningún despliegue ni reinicio.**

Tarea: `LIT-IA-001` (`COLA-TRABAJO-ESPECIFICACIONES/literario-ia-rediseno.md`).
Paquete de despliegue preparado:
`versiones/paquete_v3.12.0_20261110_224935/` (12 ficheros + documentación +
`MANIFIESTO.json` con SHA-256 de cada uno).

---

## 1. Lo que se ha terminado

### §5 · Panel Detalle enriquecido
Al pulsar un elemento resaltado, el panel muestra (antes solo «Categoría:
duplicados · Apariciones: 1 · Contexto: «…nada nada…»»):

- categoría con su **nombre traducido** y su explicación («cómo lo detecta el
  motor»);
- apariciones reales y **capítulos** donde está;
- **contextos completos** (frases enteras del manuscrito, no fragmentos);
- **tipo real** del elemento: nombre propio, elemento estructural,
  atribución de diálogo o repetición candidata;
- **por qué merece o no revisión**, con la **recomendación** razonada;
- **confianza** (alta/media/baja según el número de apariciones);
- botón para volver al resumen, que nunca se destruye.

Un nombre propio, un rótulo de capítulo o un verbo de atribución **nunca** se
recomiendan revisar: el motor declara su tipo y la interfaz lo respeta.

### §6 · Rediseño de la rejilla
- **Indicadores superiores equilibrados**: cinco tarjetas de la misma altura,
  misma tipografía y una línea de «qué mide» cada una (antes iban comprimidas y
  sin explicación).
- **Manuscrito como elemento principal**: columna ancha con la medida de línea
  legible; **Detalle** con columna propia y amplia; **Leyenda** proporcionada.
- Sin espacio vacío a la derecha y **sin solapes** (medido en el navegador:
  texto/detalle/leyenda en la misma fila, sin intersección).
- **Móvil**: los tres cuadros se apilan en columna en el orden útil.
- **Referencias técnicas eliminadas**: las tuplas `((6, 5))`, `((158, 12))` y
  `((167, 8))` que publicaba la leyenda y el resumen **ya no se emiten**
  (comprobado: 0 tuplas en el HTML de los tres idiomas).

### §3 · Segunda capa de IA en la interfaz
- `POST /literario_ia` (pública, como `/analyze_ia` en Editorial): se llama
  **después** de publicar el análisis local y añade al panel Detalle la lectura
  de NVIDIA Step 5 con valoración, registro, voz narrativa, fortalezas, riesgos,
  repeticiones deliberadas/involuntarias, personajes citados y el **contraste**
  con el motor local.
- Si la IA tarda, se muestra «la lectura está llegando…»; si falla o no está,
  se dice y **el análisis local queda intacto** (nunca se bloquea la interfaz).
- Kill-switch `LDS_IA_EDITORIAL`/`LDS_IA_LITERARIA=0` para las baterías.
- Parámetros calibrados en Editorial y reutilizados: `max_tokens` 4096,
  `reasoning_effort: low`, timeout 300 s con 1 reintento.

## 2. Causa raíz corregida en el motor (v3.11.0, verificada en v3.12.0)
Ya documentada en `MEJORAS-v3.11.0.md`: la mayúscula por posición no identifica
un nombre propio. Señales A/A′/B/C + morfología general del español.
**FP = 0 y FN = 0** en los 10 casos de prueba y en los tres manuscritos reales
(A: Andrea/Clara/Marc/Laura; B: Clara/Andrea; C: Iker/Vega/Valdemora).

## 3. Pruebas ejecutadas

| Prueba | Resultado |
|---|---|
| `backend/pruebas_literario.py` (9 grupos, 65 comprobaciones) | **65/65** |
| Documento de referencia íntegro (11.889 caracteres, 20 capítulos) | 0,17 s · 0 tuplas técnicas · correcto en es/ca/en |
| Flujo en navegador (cargar documento → Preparar análisis → panel Literario) | franja, rejilla, 49 marcas, resumen traducido |
| Detalle enriquecido al pulsar una marca | categoría, capítulos, contextos reales, tipo, motivo, recomendación, confianza |
| IA literaria **con proveedor real** (Step 5) | 110,6 s desde la interfaz; valoración, fortalezas con citas del manuscrito, riesgos, registro, voz y contraste «2 de 3 aspectos comparados coinciden» |
| IA desactivada | aviso claro, análisis local intacto |
| `pruebas_i18n_backend.py` | 6/6 |
| `pruebas_regresion.py` | 90/90 |
| `pruebas_idiomas.py` | 34/34 |
| Paridad de diccionarios de interfaz es/ca/en | 817 claves × 3, sin diferencias |

**No ejecutado, a propósito** (por Indicación tuya y por el disco): baterías de
OCR local, OCR profundo y corrección masiva. No afectan a este cambio: los
módulos implicados no se han tocado (verificado con `py_compile` y con las
regresiones anteriores en verde).

## 4. Incidencias resueltas durante la validación en navegador

1. **`/ocr-profundo.js` devuelve 404**: `ESTATICOS_PERMITIDOS` (backend/app.py)
   no incluye esa ruta, así que el navegador recibe JSON de error y el módulo
   de OCR profundo no carga. Es de OCR, **fuera del alcance de esta tarea**;
   queda documentada para su dueño. No afecta al panel Literario (usa
   `script.js`, que sí se sirve).
2. **Dos fuentes de verdad para la versión**: `backend/version.txt` (3.9.0) y la
   raíz (3.11.0). Corregido: `ARCHIVO_VERSION` apunta a la raíz y
   `backend/version.txt` se sincroniza. Medido: el badge pasó de «v3.9.0» a
   «v3.11.0».
3. **La rejilla literaria se apilaba por un `@media (max-width: 1024px)`
   genérico** que incluía `.lit-grid` (la caja del manuscrito quedaba a 34 px,
   inservible). Corregido: la rejilla literaria tiene su propio responsive y
   ese bloque ya no la toca.
4. **Palabras de titular contadas como repeticiones de estilo**
   («DOCUMENTO», «PRUEBA»): ahora una palabra que vive en líneas de titular se
   clasifica como **elemento estructural**.

## 5. Archivos

| Fichero | Cambio |
|---|---|
| `frontend/index.html` | panel Literario: franja con «qué mide», rejilla de tres columnas, bloque de detalle enriquecido |
| `frontend/style.css` | rejilla protagonista, tarjetas uniformes, `.lit-elemento`, `.lit-ia`, responsive propio |
| `frontend/script.js` | detalle enriquecido, `pintarIndicadoresLit`, `analizarIaLiterariaSegundoPlano`, `htmlLecturaIaLit` |
| `frontend/idiomas/{es,ca,en}.json` | +42 claves (817 × 3, paridad total) |
| `backend/literario_analisis.py` | nombre/explicación/nivel traducidos, tipo por marca, titulares = estructura |
| `backend/i18n.py` | +10 claves (234) |
| `backend/app.py` | ruta de `version.txt` corregida |
| `backend/pruebas_literario.py` | **NUEVO** 65 comprobaciones |
| `despliegue/version.py` | usado para subir a 3.12.0 (sincroniza raíz/backend, estampa `?v=`) |
| `MEJORAS-v3.12.0.md`, `PROGRESO.md`, `COLA-TRABAJO.md`, `cola.json` | documentación y cola |

Copia previa: `versiones/backup_literario_pre_v3.12.0_20261110_214243/`.
Copia previa del motor: `versiones/backup_literario_pre_v3.11.0_20261110_175837/`.

## 6. Paquete de despliegue y reversión

`versiones/paquete_v3.12.0_20261110_224935/`:

- 12 ficheros de código, `MANIFIESTO.json` con SHA-256 y bytes de cada uno
  (para comprobar en destino que la subida es íntegra), y carpeta
  `documentacion/` con `MEJORAS-v3.12.0.md`, `PROGRESO.md`,
  `COLA-TRABAJO.md` y `cola.json`.

**Reversión**: restaurar en producción los ficheros de la copia de seguridad
de la versión anterior y `version.txt` a 3.8.1; no hay migraciones de datos ni
cambios de esquema, así que la reversión es solo de ficheros.

**Antes de subir** (obligatorio, requiere autorización expresa):
1. Copia de seguridad completa de producción.
2. Comprobar el manifiesto con SHA-256 en destino.
3. Verificar `/health` (versión) y una sesión de prueba.
4. Si algo falla, reversión con la copia.

## 7. Lo que queda pendiente de LIT-IA-001
- **§8 · verificación real en OuiHeberg**: requiere autorización expresa de
  despliegue, que no tengo. El paquete está listo.
- Pruebas en navegador sobre producción (derivan de lo anterior).

## 8. Versión
`3.11.0 → 3.12.0` (raíz y backend sincronizados, `?v=` estampado).
Producción no modificada (3.8.1).
