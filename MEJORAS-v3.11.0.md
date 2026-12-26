# Mejoras v3.11.0 — Análisis Literario: corrección del detector de nombres propios

**Estado: implementado y probado en LOCAL. NO desplegado.**
**Producción sigue en v3.8.1 (OuiHeberg #75382): este documento no autoriza
ningún despliegue ni reinicio.**

Tarea: `LIT-IA-001` (COLA-TRABAJO-ESPECIFICACIONES/literario-ia-rediseno.md),
bloque resuelto en esta entrega: **detección de nombres propios en diálogos y
narración**.

---

## 1. Incidencia resuelta

**Síntoma.** Palabras comunes que abren una intervención de diálogo se
clasificaban como nombres propios («—Ahora tenemos que irnos», «—Nada ha
ocurrido», «—Quizá deberíamos esperar»), y algunos nombres reales se perdían.

**Causa raíz.** El detector decidía únicamente por la **POSICIÓN** de la
mayúscula. En español la mayúscula es obligatoria al abrir una oración o una
intervención, así que la posición no distingue:

| Situación | Mayúscula | Naturaleza |
|---|---|---|
| «—Clara escribió…» | inicial | obligatoria + nombre |
| «dijo Clara» | no inicial | solo la tiene un nombre propio |
| «—Ahora tenemos…» | inicial | obligatoria, palabra común |
| «El agua **clara**» | minúscula | adjetivo (homónimo del nombre) |

El síntoma aparecía tras **raya de diálogo, comillas («, “), ¿ y dos puntos**:
todos esos signos abren intervención u oración y obligan a la mayúscula.
El primer arreglo (excluir todo lo que va tras esos signos) eliminaba el falso
positivo pero causaba **falsos negativos** en nombres reales que aparecen al
abrir una intervención.

## 2. Solución implementada (reglas generales, sin listas de palabras)

En `backend/literario_analisis.py`, función `_clasificar_nombres(texto)`, con
cuatro señales independientes:

| Señal | Regla | Naturaleza |
|---|---|---|
| **A** | mayúscula en posición **no inicial** y la palabra nunca aparece en minúscula no inicial | posición no inicial → solo un nombre propio se capitaliza ahí |
| **A′** | mayúscula no inicial + la palabra también existe como común (homonimia) + actúa como sujeto de un verbo, va **tras preposición** o es destinatario de una **atribución** de diálogo | separa «Clara» la persona de «clara» el adjetivo |
| **B** | la palabra aparece en minúscula en posición no inicial | palabra común que a veces se capitaliza por posición → **NO nombre** |
| **C** | solo mayúsculas iniciales: hace falta corroboración (atribución, vocativo o **sujeto agente** en su propia cláusula) | sin evidencia suficiente no se publica: el motor no inventa un personaje |

Señales morfológicas auxiliares (ninguna es una lista de palabras):

- `_senal_sujete()`: verbo con **clase semántica** (comunicación, movimiento,
  cognición, percepción, afecto, cambio) o **pretérito en «-ó»** tras la
  mayúscula → sujeto agente. La búsqueda se limita a la **cláusula propia**
  (hasta el primer punto, coma, cierre de cita o salto): buscar más lejos
  atribuía a la palabra el verbo de otra cláusula («—Todo está listo… y todo
  el mundo lo sabía» tomaba «sabía», cuyo sujeto es «todo el mundo»).
  También descarta la 1.ª persona del plural («-mos», «-íamos»), el auxiliar
  más participio («ha ocurrido»), los sustantivos derivados por sufijo
  («verdad» no es el verbo que parece), y el determinante inmediato
  («La casa…»).
- `_vocativos()`: llama real («—Clara, ven»). Rechaza lo que va tras coma con
  determinante («Fuera, el viento…»), con infinitivo («Primero, aislar el
  nodo») o con otra mayúscula (el vocativo es «Clara», no «Hola»), y las
  palabras que existen en minúscula no inicial («Mientras tanto,» no es una
  llamada).
- `_linea_titular()`: una línea con mayoría de mayúsculas y sin puntuación de
  cierre es un cartel («DOCUMENTO DE PRUEBA — ANÁLISIS LITERARIO AVANZADO»),
  no prosa narrativa.
- `_es_url_o_identificador()`: `https://…`, `www.…`, `…/…`, `….json` no son
  palabras del manuscrito.
- Se **reutiliza** `editorial_analisis._RE_ATRIBUCION` para los verbos de
  habla: un mismo fenómeno gramatical no se implementa dos veces con criterios
  distintos.

Separación de responsabilidades: el motor editorial sigue clasificando
personajes por relevancia para su capa de personajes; el motor literario
clasifica **léxico** (nombre propio frente a palabra común) con su propio
contexto (intervenciones, incisos, citas).

## 3. Pruebas ejecutadas

Batería nueva `backend/pruebas_literario.py` (**58 comprobaciones**), grupo 1,
con los ocho casos exigidos:

| # | Caso | Resultado |
|---|---|---|
| 1 | comunes al comienzo de diálogos | 0 nombres (solo «Iker», que sí lo es) |
| 2 | nombres propios al comienzo de diálogos | Clara, Iker, Vega ✔ |
| 3 | nombres dentro de la narración | Andrea, Clara, Iker, Vega ✔ |
| 4 | comunes al comienzo de oraciones narrativas | 0 nombres |
| 5 | diálogos con incisos del narrador | Clara, Iker, Vega ✔ |
| 6 | otros signos de apertura («, “, ¿) | Clara, Iker, Vega ✔ |
| 7 | varios personajes y nombres repetidos | Clara, Iker, Vega ✔ |
| 8 | caso ambiguo con una sola aparición | Bruno ✔ (sujeto agente) |
| — | determinantes («La casa…») | 0 nombres |
| — | homonimia («Clara» / «clara» el adjetivo) | Clara ✔ |
| — | línea de titular en mayúsculas | 0 nombres inventados |

Además, medido sobre los tres manuscritos reales (sin ajustar el motor a
ellos):

| Manuscrito | Nombres detectados | Falsos positivos | Falsos negativos |
|---|---|---|---|
| A · «Los cuatro vértices…» (80.083 pal.) | Andrea, Clara, Marc, Laura | 0 | 0 |
| B · documento de referencia (20 caps.) | Clara, Andrea | 0 | 0 |
| C · Vega/Iker (6 caps.) | Iker, Vega, Valdemora (lugar real) | 0 | 0 |

Baterías existentes ejecutadas tras el cambio: `pruebas_literario.py` 58/58,
`pruebas_i18n_backend.py` 6/6, `pruebas_regresion.py` 90/90.

## 4. Archivos

| Fichero | Cambio |
|---|---|
| `backend/literario_analisis.py` | **NUEVO**: motor literario determinista + capa IA (`ia_literaria`, `ia_literaria_por_capitulos`, `contrastar_con_ia`) y `_clasificar_nombres` |
| `backend/pruebas_literario.py` | **NUEVO**: 58 comprobaciones, incluidos los 8 casos del diálogo |
| `backend/app.py` | `/literario` delegado en el motor (contrato conservado) + `/literario_ia` en segundo plano (pública) |
| `backend/i18n.py` | +9 claves es/ca/en (detalle por categoría, indicadores, lectura IA): 224 → 233 |

Copia de seguridad previa: `versiones/backup_literario_pre_v3.11.0_20261110_175837/`
(app.py, i18n.py, script.js, index.html, style.css, i18n.js, version.txt,
cola.json, idiomas/{es,ca,en}.json). Los dos ficheros nuevos no existían antes,
de modo que la reversión es: restaurar los ficheros del backup y borrar
`backend/literario_analisis.py` y `backend/pruebas_literario.py`.

## 5. Versión

`3.10.0 → 3.11.0` (`version.txt`). Producción no modificada (3.8.1).

## 6. Incidencias registradas

1. **Fallo de rendimiento ajeno al alcance**: `pruebas_consolidacion.py` F5
   («corrección de 120k caracteres en menos de 15 s» → 16,3 s). Es de
   **Corrección**, módulo que esta tarea no toca; la máquina está con el
   disco casi lleno (≈900 MB libres), así que es un test de tiempo inestable.
   Se deja documentado y se repetirá cuando haya espacio.
2. **Copia de referencia del rediseño (§6 de la especificación)**: la captura
   del 10 de noviembre no se ha localizado en el disco; se trabaja sobre la
   descripción textual de los ocho problemas del propio §6.
3. **Pendiente de LIT-IA-001**: panel Detalle enriquecido y rediseño de la
   rejilla (§5 y §6), IA literaria en la interfaz (§3), pruebas con el
   documento de referencia en el navegador y verificación en OuiHeberg
   (§8, requiere autorización expresa de despliegue).
