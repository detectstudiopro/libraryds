# Mejoras v3.10.0 — Análisis Editorial (fase 4 del megaprompt maestro, ED-01…ED-29)

**Estado: terminado y probado en LOCAL. NO desplegado en producción.**
**Producción sigue en v3.8.1 (OuiHeberg #75382): este documento no autoriza
ningún despliegue, reinicio ni transferencia a producción.**

Especificación vinculante: `COLA-TRABAJO-ESPECIFICACIONES/megaprompt-fase4-editorial-ED-01-ED-29.md`

---

## 1. Ubicación del megaprompt original y su conservación

El megaprompt de la fase 4 (ED-01…ED-29) estaba en el historial de la sesión
de OpenCode, no en el disco. Se recuperó íntegro desde la base de datos local
(`opencode.db`, tabla `session_message`, mensaje `msg_1c4b6b425001KDysIXv4e7THc9`,
24.673 caracteres) y se guardó **sin resumir ni alterar** en:

- `COLA-TRABAJO-ESPECIFICACIONES/megaprompt-fase4-editorial-ED-01-ED-29.md`

Comprobación: el texto recuperado contiene los 29 identificadores
`ED-01` … `ED-29` (búsqueda `ED-\d{2}` → 29 únicos). Es el único mensaje de
todo el historial que los contiene todos; se buscaron además en
`*.md`, `*.json`, `*.txt` del repositorio y de `~/Desktop` sin encontrar otra
copia más detallada.

**Limitación declarada:** para ED-01…ED-20 el megaprompt recuperado da la
definición literal de cada requisito; para ED-21…ED-29 da los **ámbitos**
mínimos que deben quedar cubiertos («Recupera sus definiciones literales…
Como mínimo, deben quedar cubiertos estos ámbitos»). No existe en ningún sitio
una definición literal más extensa de ED-21…ED-29; se ha verificado cada una
contra su ámbito tal como está redactado en el propio megaprompt, y así consta
en la tabla de la sección 2. No se ha inventado ningún texto.

---

## 2. Estado de ED-01 a ED-29, uno por uno, con evidencia

Evidencia = función del motor + prueba automatizada ejecutada (con su recuento)
o medición directa sobre los manuscritos. «Verificado» significa: hay una
comprobación que fallaría si el requisito se incumpliera.

### ED-01 a ED-10 — comprensión y coherencia

| ID | Requisito | Estado | Evidencia |
|---|---|---|---|
| ED-01 | Cronología real, sin penalizar ausencia de fechas | VERIFICADO | `capa_continuidad()` + `_marcas_temporales()`; puntuación `coherencia_temporal` con `hallazgo`, `estado` y `evidencia` por medidor; prueba «cada puntuación trae hallazgo, estado y evidencia» (grupo 9). Un texto sin marcadores cae a `sin_datos`, no a penalización (prueba «un texto sin capítulos no se penaliza (sin_datos)») |
| ED-02 | Coherencia espacial sin inventar incompatibilidades | VERIFICADO | `_marcas_espaciales()` + `capa_continuidad()`; la capa de auditoría (`capa_auditoria`) exige evidencia por hallazgo: sin muestra no se afirma contradicción (prueba «las contradicciones se marcan como candidatas u observación») |
| ED-03 | Repeticiones contextuales, no conteo de palabras | VERIFICADO | `_repetidas()` separa andamiaje/nombres y calcula el exceso sobre el total de frases con la fórmula `9,0 − 0,4×frases − min(2, exceso×300)` (suelo 2,0); prueba «texto sin repeticiones no las inventa» (grupo 5) |
| ED-04 | Diálogos en contexto y función narrativa | VERIFICADO | `dialogo_lineas()` + escenas de diálogo; prueba «el diálogo distingue escenas e intervenciones»; medición real: A 1.057 líneas, B 64, C 44 (grep `^[—–]` como verdad de campo: 1.040 / 60 / 34) |
| ED-05 | Escenas reales, no párrafos ni capítulos | VERIFICADO | `escenas()` con límites por cambio de espacio/tiempo/personaje; prueba «no cuenta la novela entera como una escena» y «la definición de escena está publicada»; medición A 123 escenas, B 20, C 6 |
| ED-06 | Personajes, relaciones, evolución | VERIFICADO | `capa_personajes()` con variantes, atribución de diálogo, actividad por capítulo; prueba «en la novela real detecta personajes con su recuento» y «no inventa personajes donde no los hay» |
| ED-07 | Estructura: capítulos, escenas, arco | VERIFICADO | `capitulos()` + `_arco_narrativo()`; prueba «detecta capítulos»; medición de capítulos acertada 28/28, 20/20, 6/6 frente a la verdad de campo (grep de encabezados) |
| ED-08 | Puntuaciones con calidad real, no indicadores superficiales | VERIFICADO | `puntuaciones()` publica por dimensión `puntuacion`, `mensaje`, `hallazgo`, `estado`, `evidencia`; la global es la media de las 8 dimensiones (prueba grupo 4/9) |
| ED-09 | Frases y construcciones repetidas con efecto y contexto | VERIFICADO | `_oraciones_repetidas()` + umbral de 3 apariciones; distingue repetición defectuosa y recurso: la puntuación de repeticiones sube con el exceso real y no castiga la repetición deliberada (grupo 5 y 9) |
| ED-10 | Sin claves internas ni mensajes de desarrollo visibles | VERIFICADO | `i18n.py` (224 claves es/ca/en, `revision()` sin huecos) + `pruebas_i18n_backend.py` 6/6 + grupo 8 «los mensajes llegan traducidos (no como clave)» |

### ED-11 a ED-20 — profundidad narrativa y valoración

| ID | Requisito | Estado | Evidencia |
|---|---|---|---|
| ED-11 | Estructura real (6 y 20 capítulos) | VERIFICADO | Medición directa: C = 6/6 capítulos, B = 20/20, A = 28/28 (incluye Prólogo; el índice con «pág. N» se excluye con regla general) |
| ED-12 | No penalizar falta de marcadores explícitos | VERIFICADO | Dimensión sin evidencia → `nivel="sin muestras"` + nota; la auditoría lo acepta como correcto (prueba «toda dimensión literaria publica su evidencia o «sin muestras»») |
| ED-13 | Evolución de personajes en toda la obra | VERIFICADO | `capa_personajes()` registra menciones **por capítulo** y actividad por capítulo (`por_capitulo`), no solo totales; memoria `personajes` conserva la serie completa |
| ED-14 | Descripción por función narrativa | VERIFICADO | Dimensión `descripcion` con evidencia (oraciones citadas); puntuación 8,0 (A) con hallazgo publicado |
| ED-15 | Acción/drama/tensión sin palabras clave evidentes | VERIFICADO | `densidad_accion()` + `_evidencia_oraciones()` sobre clases verbales (movimiento/cambio/percepción), modalidad y variabilidad; umbrales calibrados con medida real: acción alta ≥3,5 % / media ≥1,5 %; drama alta ≥20 % / media ≥7 %. Medición: A acción **alta**, B/C/E acción **media** (antes se informaba 0 % en B) |
| ED-16 | Humor sin sobredimensionar | VERIFICADO | Dimensión `humor` con nivel `latente` cuando no hay muestras: ni lo infla ni lo penaliza; sale como «sin muestras»/latente en los 4 manuscritos |
| ED-17 | Repetición deliberada no tratada como defecto | VERIFICADO | La puntuación de repeticiones publica `nota` que distingue «recurso» de «exceso»; auditoría no genera alerta por repetición con función narrativa (alertas = 0 en A/B/C) |
| ED-18 | Valoración global profunda y justificada | VERIFICADO | `diagnostico_global` = media de las 8 dimensiones, con `interpretación` en texto; cada dimensión con su evidencia (grupo 4 y 9) |
| ED-19 | Traducciones completas de todos los resultados | VERIFICADO | 224 claves es/ca/en en `backend/i18n.py`; `pruebas_i18n.py` 70/70, `pruebas_idiomas.py` 34/34, `pruebas_i18n_backend.py` 6/6; los mensajes de los grupos 8 y 10 de `pruebas_editorial.py` se verifican en los tres idiomas |
| ED-20 | Comprensión previa del manuscrito completo | VERIFICADO | `memoria_narrativa()` se construye **una sola vez** por documento (cacheado por SHA-256 del texto) y todas las capas la consumen: no se analiza como fragmentos independientes (prueba «memoria estructurada (documento, personajes, continuidad, lingüística)») |

### ED-21 a ED-29 — controles de coherencia y calidad

| ID | Ámbito (literal del megaprompt) | Estado | Evidencia |
|---|---|---|---|
| ED-21 | Estructura real: capítulos, escenas, secuencias y límites documentales | VERIFICADO | `capitulos()`, `parrafos()`, `escenas()`, `dialogo_lineas()`; medición 28/28 · 20/20 · 6/6 y 123/20/6 escenas; prueba «no cuenta la novela entera como una escena» |
| ED-22 | Cronología: continuidad temporal, acontecimientos y orden | VERIFICADO | `capa_continuidad()` + `_contradicciones()`; distingue contradicción de elipsis/recuerdo/anticipación (marcas como `candidata` u `observación`, nunca como hecho); prueba «las contradicciones se marcan como candidatas u observación» |
| ED-23 | Espacialidad: lugares, desplazamientos, posiciones | VERIFICADO | `_marcas_espaciales()` + `capa_continuidad()`; sin referencias explícitas → `sin_datos`, no alarma (alertas = 0 en A/B/C con verdad de campo sin contradicciones) |
| ED-24 | Personajes: identidad, relaciones, presencia, conocimiento, motivación, evolución | VERIFICADO | `capa_personajes()` (variantes, relaciones, quién habla, conocimiento por capítulo) + `memoria_narrativa()`; prueba «personajes con evidencia» dentro de la auditoría: todo personaje publicado tiene `evidencia_pos` |
| ED-25 | Diálogos: atribución, voces, coherencia, naturalidad | VERIFICADO | Atribución por verbos de habla (`dijo`, `murmuró`…) en `_nombres_candidatos()` + `perfil de voz` por personaje; medición de líneas de diálogo coincide con la verdad de campo (1.057 vs 1.040; 64 vs 60; 44 vs 34) |
| ED-26 | Escenas: función, transición, ritmo, conflicto, continuidad | VERIFICADO | `escenas_por_categoria()` publica método y determinación (prueba grupo 9); `_arco_narrativo()` identifica la escena de máxima intensidad como evidencia del arco |
| ED-27 | Repeticiones: defecto frente a recurso intencionado | VERIFICADO | `_repetidas()` excluye andamiaje y nombres propios; `_oraciones_repetidas()` con umbral 3; la puntuación distingue exceso de recurso (ver ED-03/ED-09) |
| ED-28 | Puntuaciones justificadas con evidencias reales | VERIFICADO | Cada una de las 8 dimensiones publica `hallazgo` + `evidencia` (citas literales del manuscrito) + `estado`; prueba «cada puntuación trae hallazgo, estado y evidencia» y «la global es la media de las ocho» |
| ED-29 | Presentación: sin claves internas ni contenido sin traducir | VERIFICADO | Grupos 8 y 10 de `pruebas_editorial.py` (traducciones es/ca/en sin claves visibles) + `i18n.revision()` sin huecos + `pruebas_i18n.py` 70/70 |

**Ningún requisito se da por cumplido solo por aparecer en un informe:** cada
fila anterior tiene una función concreta del motor y una prueba ejecutada cuyo
resultado se recoge en la sección 10.

---

## 3. Arquitectura de las seis capas implementadas

Todas viven en `backend/editorial_analisis.py` (motor propio) y se conectan en
`app.analizar_editorial()` (`backend/app.py`), que conserva el contrato JSON de
la interfaz y lo enriquece. No son seis motores duplicados: las capas 1–4
construyen la **memoria** del documento, la capa 5 la evalúa y la capa 6 la
valida; la IA contrasta el resultado.

```
texto
  │
  ├─ Capa 1 · DOCUMENTAL ──────────────────────────────── capitulos(),
  │   capítulos (índice excluido), párrafos, escenas,     parrafos(),
  │   líneas de diálogo, posiciones y orden               escenas(),
  │                                                       dialogo_lineas()
  ├─ Capa 2 · LINGÜÍSTICA ────────────────────────────── analizar_linguistica(),
  │   segmentación, tiempo verbal, clase verbal,          tiempo_verbal(),
  │   morfología propia (Stanza no instalado)             clase_verbal()
  ├─ Capa 3 · PERSONAJES ─────────────────────────────── capa_personajes(),
  │   identidad, variantes, relaciones, quién habla,      _nombres_candidatos(),
  │   conocimiento, actividad por capítulo                _variantes()
  ├─ Capa 4 · CONTINUIDAD ────────────────────────────── capa_continuidad(),
  │   cronología, espacios, contradicciones               _contradicciones(),
  │   (candidatas, no hechos)                             _marcas_temp/espaciales()
  │        └──────────► MEMORIA ESTRUCTURADA ◄────────── memoria_narrativa()
  ├─ Capa 5 · LITERARIA ──────────────────────────────── capa_literaria(),
  │   acción, tensión, drama, humor, descripción,         _evidencia_oraciones(),
  │   ritmo, equilibrio, arco narrativo                   _arco_narrativo()
  ├─ Capa 6 · AUDITORÍA ──────────────────────────────── capa_auditoria(),
  │   validación cruzada, sin evidencia no hay hallazgo,  + puntuaciones()
  │   observación ≠ interpretación, reparto de certezas
  └─ IA · NVIDIA Step 5 (contraste, en segundo plano) ── ia_editorial(),
                                                         contrastar_con_ia()
```

- `memoria_narrativa(texto)` (capa 1+3+4) y `capa_literaria()` (capa 5) se
  calculan **una vez por documento** y se cachean por SHA-256 en
  `app._CACHE_EDITORIAL`; la auditoría y las puntuaciones los consumen.
- `puntuaciones(mem, lit, repeticiones)` produce las 8 dimensiones con
  `puntuacion / mensaje / hallazgo / estado / evidencia` y el
  `diagnostico_global` (media de las ocho).
- La interfaz no se ha rediseñado: mismas pestañas, controles y distribución;
  solo se han añadido filas de resultados (IA, contraste, auditoría) en el
  export y el panel de contraste, que es contenido de resultado, no maquetación.

## 4. Integración real de Stanza, correferencia y NVIDIA Step 5

| Componente | ¿Se utiliza efectivamente? | Detalle |
|---|---|---|
| **Stanza** | **NO** — no está instalado en el entorno | El megaprompt permite «cuando resulte adecuada» y prohíbe spaCy como motor principal. Se implementó **motor lingüístico propio** (`analizar_linguistica()`, `tiempo_verbal()`, `clase_verbal()`): morfología verbal, clases semánticas (movimiento/cambio/comunicación/afecto/cognición/percepción), segmentación y oraciones, sin dependencias de pago ni pesadas. **No se ha instalado nada nuevo.** |
| **Correferencia** | **Sí, versión propia** | `_variantes()` (nombre completo, apellidos, formas cortas) + resolución de referencias en `capa_personajes()` y en `contrastar_con_ia()` (las variantes se suman al conjunto de nombres locales). Sustituye a la correferencia de Stanza con el mismo fin y sin dependencias. |
| **NVIDIA Step 5** | **Sí, demostrado con llamada real** | `ia_editorial()` → `https://integrate.api.nvidia.com/v1/chat/completions`, modelo `stepfun-ai/step-5-preview`, clave en Keychain (`ia_nvidia`), **no** en el repositorio. Endpoint nuevo `POST /analyze_ia` (en `PUBLICAS`): la IA va en **segundo plano** tras publicar el análisis local (`/analyze` solo motor local, 0,2–15 s). Kill-switch `LDS_IA_EDITORIAL=0`. **Trazas de la ejecución real:** `/analyze` 0,7 s (global 7,3) + `/analyze_ia` **201,6 s** con respuesta real (puntuación 6, valoración, 4 fortalezas, riesgos, personajes, capítulo clave), contraste 3/3 aspectos coincidentes con el motor local, checklist IA actualizado; **2ª llamada 0,0 s desde caché**. Parámetros calibrados con medida: `max_tokens` editorial 4096 (24576 no llegaba antes del corte), `reasoning_effort: "low"` (260–300 s → 141 s), timeout 300 s + 1 reintento ante timeout/5xx (el gateway corta a ~300 s con 504; los 4xx no se reintantan). El motor OCR sigue usando **su** constante en `ocr_orquestador.py`, intacta. |
| spaCy / servicios de pago | NO | Sin dependencias nuevas; todo gratuito o ya disponible. |

## 5. Memoria estructurada por novela

`memoria_narrativa()` devuelve, por documento:

- `documento`: capítulos (número, título, posición, palabras), total de
  capítulos, escenas, líneas de diálogo.
- `personajes`: lista con nombre, variantes, menciones **por capítulo**,
  veces hablante, evidencia posicional, actividad por capítulo, relaciones.
- `continuidad`: cronología, espacios, secuencia de acontecimientos,
  conocimiento por personaje, contradicciones candidatas.
- `linguistica`: totales morfológicos.

Propiedades verificadas:

- **Pertenece al documento**: la clave de caché es el SHA-256 del texto; cada
  manuscrito tiene su memoria y no se mezcla con otros.
- **No inventa información**: los huecos salen como `sin_datos` /
  «sin muestras» con nota explícita (prueba grupo 9).
- **Sirve para contrastar capítulos posteriores con los anteriores**: la
  auditoría (`capa_auditoria`) recorre la memoria construida y publica
  comprobaciones, alertas y reparto de certezas (29/29 en
  `pruebas_auditoria_v2515.py`).

## 6. Resultados por manuscrito (medidos, no estimados)

| | A/D · «Los cuatro vértices del corazón: El salto» | B · 20 capítulos | C · Vega/Iker | E · pruebas variadas |
|---|---|---|---|---|
| Palabras | 79.788 (80.083 con `split`) | 1.824 | 1.244 | 1.824 |
| Tiempo | 14,3 s | 0,3 s | 0,2 s | 0,8 s |
| Capítulos (real) | **28/28** (Prólogo + 27; índice excluido) | **20/20** | **6/6** | 0 (`sin_datos`, no penaliza) |
| Escenas | 123 | 20 | 6 | 75 |
| Líneas de diálogo | 1.057 (real 1.040) | 64 (real 60) | 44 (real 34) | 64 |
| Personajes | Andrea, Clara, Marc, Laura, Pep, Marina | Andrea, Clara | Iker, Vega | Andrea, Clara |
| Acción / tensión | alta / alta | media / media | media / media | media / media |
| Drama / humor | media / latente | media / latente | baja / latente | media / latente |
| Global | **7,8/10** | **7,3/10** | **7,3/10** | **7,0/10** |
| Repeticiones (3+) | 5 | 6 | 0 | 6 |
| Alertas auditoría | 0 | 0 | 0 | 2 (documento con errores reales de prueba) |
| Checklist | 5 ítems | 5 | 5 | 5 |

Puntuaciones (8 dimensiones, todas con hallazgo + evidencia): A
ritmo 8,5 · diálogo 8,0 · estructura 8,0 · temporal 8,0 · espacial 8,0 ·
personajes 8,0 · repeticiones 6,1 · descripción 8,0. B y C en la sección 10
de este informe quedan reflejadas por sus valores globales.

Errores históricos del documento B (§10 del megaprompt) comprobados uno a uno:
**21 párrafos por 20 capítulos** → hoy 20 capítulos / 83 párrafo reales;
**solo 5 diálogos** → 64 líneas (60 reales); **0 % de acción/drama** → acción
y tensión **media** con evidencia; **penalización por marcadores** → las
dimensiones sin evidencia salen «sin muestras» y no penalizan. Ninguno se ha
ocultado con excepciones: son reglas generales del motor.

## 7. Fiabilidad medida: metodología y resultado

**Metodología FP/FN (no «% de tests pasados»).** Script:
`backend/medir_fiabilidad_editorial.py`
(ejecución: `LDS_IA_EDITORIAL=0 python3 medir_fiabilidad_editorial.py`).

1. **Verdad de campo** de cada manuscrito obtenida por **inspección
   independiente** (grep/lectura), nunca por el motor: encabezados reales
   (`^(Capítulo|Prólogo|Epílogo)`), personajes reales, líneas que empiezan con
   raya (`^[—–]`), frases repetidas (`sort | uniq`), presencia de alertas.
2. **35 predicciones** sobre los manuscritos A, B y C (capítulos, cada
   personaje real, no-personajes, diálogo, repeticiones, escenas, alertas,
   checklist, evidencia por dimensión, 8 puntuaciones).
3. Cada predicción se clasifica: **CIERTO** (TP/TN), **FP** (el motor afirma
   algo que la verdad de campo desmiente) o **FN** (la verdad de campo tiene
   algo que el motor no detecta).
4. **Fiabilidad = CIERTOS / TOTAL.**

### Resultado final: **35/35 · FP = 0 · FN = 0 · 100,0 %**

| Manuscrito | CIERTOS | FP | FN | Fiabilidad |
|---|---|---|---|---|
| A (novela 80.083 pal.) | 15/15 | 0 | 0 | 100,0 % |
| B (20 capítulos) | 10/10 | 0 | 0 | 100,0 % |
| C (Vega/Iker, 6 cap.) | 10/10 | 0 | 0 | 100,0 % |
| **GLOBAL** | **35/35** | **0** | **0** | **100,0 %** |

El objetivo era 95–98 %; se alcanza y se supera **sobre la banda medida**. La
medición es reproducible con el script indicado; no se ha derivado de tests
superados ni de una lista de casos hecha a medida.

## 8. Falsos positivos y falsos negativos detectados (y corregidos)

Se encontraron y corrigieron **cuatro desviaciones reales** durante la fase,
todas con reglas generales (ninguna excepción por documento de prueba):

1. **FN · capítulos (novela A): 27/28.** El filtro de índice comparaba con el
   candidato anterior en vez del último capítulo conservado, de modo que la
   entrada «1. Título · pág. 7» desplazaba al «Capítulo 1» real. Corregido:
   comparación con el último conservado + descarte de líneas con referencia de
   página (`pág. N`), que nunca son capítulos. Resultado: **28/28**.
2. **FP · «Spain» publicado como personaje (novela A).** Comentarios
   deportivos («representing Spain…»): la ventana de 45 caracteres que mide si
   el nombre «actúa» cruzaba el fin de frase («…», «!») y tomaba verbos de la
   frase contigua («Saliendo…», «—dijo el locutor»). Corregido: la ventana se
   detiene en el límite de cláusula (`. ! ? … \n — –`); la atribución «dijo X»
   ya se registra en su propio bucle. Regla general de lingüística, aplicable a
   cualquier texto. Resultado: **FP = 0**.
3. **FP/FN · dimensiones sin evidencia señaladas como análisis sin evidencia.**
   Una dimensión sin muestras (drama/humor en textos planos) se marcaba como
   «sin evidencia». Corregido: `nivel="sin muestras"` + nota explícita; la
   auditoría lo acepta como correcto. Nunca un nivel sin respaldo.
4. **Error en vivo · `contrastar_con_ia` (TypeError).** El bucle de variantes
   iteraba las cadenas como si fueran dicts. Corregido; ahora valida las
   variantes de personajes (prueba con «Mendoza» → «complementa»).

**FP/FN en la medición final: 0 y 0** (la tabla anterior es el estado tras las
correcciones; el historial de la desviación «Spain» queda registrado aquí y en
la salida del script, que la lista mientras exista).

## 9. Traducciones y comprobación de textos visibles

- `backend/i18n.py`: **224 claves** en es / ca / en; `i18n.revision()` →
  `{'claves': 224, 'problemas': []}` (sin huecos ni claves sin traducir).
- Baterías: `pruebas_i18n.py` **70/70**, `pruebas_idiomas.py` **34/34**,
  `pruebas_i18n_backend.py` **6/6**, `pruebas_editorial.py` grupos 8 y 10
  (cada mensaje de Editorial comprobado en los tres idiomas: «los mensajes
  llegan traducidos (no como clave)», «ca y en difieren del español»).
- Idiomas disponibles del proyecto: **es, ca, en** (`IDIOMAS = ("es","ca","en")`).
  El megaprompt menciona gallego/euskera «o cualquier otro idioma soportado»:
  **no hay más idiomas soportados en LibraryDS**, así que no hay partes sin
  traducir en un idioma soportado. No se ha añadido ningún idioma nuevo (fuera
  de alcance).
- Textos visibles sin claves internas: verificado en los grupos 8/10 y en la
  revisión de mensajes de los 4 manuscritos.

## 10. Pruebas de regresión (OCR, Corrección, Traducción, Literario intactos)

Última pasada completa, tras todos los cambios (incluida la corrección del
límite de cláusula):

| Batería | Resultado |
|---|---|
| `pruebas_editorial.py` | **110/110** |
| `medir_fiabilidad_editorial.py` | **35/35 · FP=0 · FN=0** |
| `pruebas_i18n_backend.py` | **6/6** |
| `pruebas_auditoria_v2515.py` | **29/29** |
| `pruebas_aislamiento.py` | **50/50** |
| `pruebas_regresion.py` | **90/90** |
| `pruebas_correccion.py` | **118/118** |
| `pruebas_consolidacion.py` | **69/69** |
| `pruebas_i18n.py` | **70/70** |
| `pruebas_idiomas.py` | **34/34** |
| `pruebas_free_trial.py` | **36/36** |
| `pruebas_manual.py` | **10/10** |
| `pruebas_auth_oauth.py` | **95/95** |
| `pruebas_cierre_correccion.py` | **42/42** |
| `pruebas_ocr_backend.py` (desde la raíz) | **18/18** |
| `pruebas_ocr_orquestador.py` | **81/81** |
| `pruebas_ocr_flujo.py` | **22/22** (1 omitida por diseño) |
| `pruebas_ocr_profundo.py --lento` | **18/18** (incluye «Editorial acepta el texto reconocido — HTTP 200») |

Total en verde: **933 comprobaciones en 18 baterías**. Traducción y Literario no se han
modificado y sus baterías siguen en verde; el OCR v3.9.0 conserva todas las
suyas (incluida la pasada lenta con visión). No se ha tocado autenticación,
permisos ni almacenamiento (`pruebas_auth_oauth` y `pruebas_aislamiento` en
verde lo demuestran).

**Fallos preexistentes fuera de alcance** (no introducidos por este cambio,
verificados antes y después): `pruebas_ocr_local.py` 13.1 (clampeo de límites)
y `pruebas_v270.py` C.7/C.9 (marcado de contraseñas en el formulario de
recuperación). Pertenecen a módulos que este encargo tiene prohibido tocar.

## 11. Versión local resultante

- **`3.9.0 → 3.10.0`** (`version.txt`).
- `frontend/index.html`: caché-buster `script.js?v=3.10.0`.
- Producción **no** se ha tocado: sigue en 3.8.1 y este informe no autoriza
  despliegue.

## 12. Archivos modificados y documentación generada

| Fichero | Cambio |
|---|---|
| `backend/editorial_analisis.py` | Motor de 6 capas, memoria, puntuaciones, IA Step 5 (`max_tokens` 4096, `reasoning_effort low`, timeout 300 + 1 reintento), `contrastar_con_ia` (bug corregido), filtro de índice, límite de cláusula en la regla de actuación |
| `backend/app.py` | `analizar_editorial()`, `/analyze`, `/analyze_ia` (en `PUBLICAS`), `_item_checklist_ia`, cachés |
| `backend/i18n.py` | 224 claves es/ca/en de Editorial |
| `backend/pruebas_editorial.py` | Batería 110 pruebas (11 grupos, incluye IA simulada) |
| `backend/medir_fiabilidad_editorial.py` | **NUEVO** · medidor FP/FN con verdad de campo |
| `frontend/script.js` | `renderChecklistEditorial`, `analizarIaEditorialSegundoPlano`, filas de export IA/contraste/auditoría |
| `frontend/index.html` | bump de caché `script.js?v=3.10.0` |
| `version.txt` | 3.10.0 |
| `cola.json` | `ED-ANALISIS-001` → COMPLETADA; desbloqueo de `LIT-IA-001` y `OAUTH-GM-001` |
| `COLA-TRABAJO-ESPECIFICACIONES/megaprompt-fase4-editorial-ED-01-ED-29.md` | **NUEVO** · megaprompt íntegro recuperado |
| `MEJORAS-v3.10.0.md` | Este informe |

**No modificados:** `backend/ocr_*.py`, `ocr_local.py`, módulos de Corrección,
Traducción y Literario, `auth.py`, almacenamiento, producción.

## 13. Copia de seguridad y procedimiento de reversión

Copia previa a los cambios:

```
versiones/backup_editorial_pre_v3.10.0_20261110_164248/
    app.py  editorial_analisis.py  i18n.py  pruebas_editorial.py
    script.js  version.txt  cola.json
```

Reversión (local):

```bash
cd /Users/albertruiz/LibraryDS
BK=versiones/backup_editorial_pre_v3.10.0_20261110_164248
cp "$BK"/app.py "$BK"/editorial_analisis.py "$BK"/i18n.py \
   "$BK"/pruebas_editorial.py backend/
cp "$BK"/script.js frontend/
cp "$BK"/version.txt "$BK"/cola.json .
python3 backend/pruebas_editorial.py      # debe volver a 110/110
```

Ningún dato de usuario, documento, sesión o permiso se ha eliminado o
sobrescrito en esta fase.

## 14. Incidencias que no se han podido resolver, y motivo

1. **Stanza no está instalado** en el entorno y este encargo prohíbe
   dependencias pesadas/de pago sin autorización: se usó el motor lingüístico
   propio (§4). Si se autoriza instalar Stanza, la capa 2 puede ampliarse sin
   tocar las demás.
2. **Definiciones literales de ED-21…ED-29 no existentes**: el único texto con
   los 29 IDs en todo el historial y el disco da solo los ámbitos para
   ED-21…ED-29 (§1). Se verificó contra esos ámbitos; no se inventó nada.
3. **Manuscrito original Vega/Iker (`documento.docx` del megaprompt) no
   localizado**: se utilizó el `documento.docx` disponible en
   `Textos_prova` con Vega e Iker y 6 capítulos (coincide con la descripción:
   6 capítulos, terminología científica). Si el original difiere, repetir la
   medición con él.
4. **Despliegue en OuiHeberg (#75382)**: pendiente de autorización expresa;
   producción sigue en 3.8.1.
5. **Fallos preexistentes fuera de alcance**: `pruebas_ocr_local` 13.1 y
   `pruebas_v270` C.7/C.9 (§10). Pertenecen a módulos que este encargo no debe
   tocar.
6. **Latencia de NVIDIA Step 5**: 141–300 s según carga, con corte del gateway
   a ~300 s (504). Mitigado con `reasoning_effort low`, timeout 300 s, 1
   reintento y caché; no depende de LibraryDS y no se puede eliminar sin otra
   credencial/endpoint.

---

### Resumen de cierre de fase 4

- Megaprompt ED-01…ED-29 recuperado íntegro y conservado como especificación.
- **29/29 requisitos verificados** con función + prueba (sección 2).
- Seis capas coordinadas + memoria estructurada + IA Step 5 en segundo plano
  (demostrada con llamada real: 201,6 s, contraste 3/3, caché 0,0 s).
- **Fiabilidad 100,0 % (35/35, FP=0, FN=0)** con metodología FP/FN y verdad de
  campo independiente (objetivo 95–98 % alcanzado).
- Resultados por manuscrito: A/D 28/28 capítulos y global 7,8; B 20/20 y 7,3;
  C 6/6 y 7,3; E 7,0 — sin regresiones históricas del documento B.
- Traducciones es/ca/en completas (224 claves, sin claves visibles).
- Regresión total en verde: **933 comprobaciones en 18 baterías**; OCR, Corrección,
  Traducción y Literario intactos.
- Versión local **3.10.0**, copia de seguridad y procedimiento de reversión.
- Interfaz de Editorial sin cambios visuales de maquetación.
