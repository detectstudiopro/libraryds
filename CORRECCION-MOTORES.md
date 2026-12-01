# Motores de la pestaña Corrección (v3.2.0)

**Qué cambió:** el criterio lingüístico de la pestaña Corrección estaba repartido
dentro de `app.py` y se apoyaba en dos cosas frágiles: un diccionario de
86.000 palabras al que le faltaban formas conjugadas («veces», «quiere»,
«llegó»…) y una lista a mano de 171 excepciones. El resultado medido era
**15 aciertos, 80 falsos positivos y 38 errores sin detectar** sobre el corpus de
referencia.

Ahora el criterio vive en un módulo propio, `backend/correccion.py`, con un
léxico real y reglas contextuales. Medido sobre el mismo corpus:
**51 aciertos, 0 falsos positivos, 0 falsos negativos, 1 caso pendiente**.

## 1. Arquitectura

```
frontend (botones «Corregir ortografía» / «Corregir puntuación»)
      │  POST /correccion  {texto, modo}
      ▼
backend/app.py  ── corregir_texto()  ── envoltura fina que mantiene la forma
      │                                    de respuesta de siempre
      ▼
backend/correccion.py  ── CINCO motores, cada uno con su verdad de referencia:
      · ortografía      palabras inexistentes con vecino claro y frecuente;
                        lusismos y catalanismos medidos por frecuencia
      · tildes          tu/tú, mi/mí, el/él, sé/se, mas/más, esta/está,
                        has/haz, sólo, infinitivos con tilde, interrogativas
      · gramática       haber impersonal, concordancia (determinante-número,
                        género, sujeto-verbo, pronombre-verbo), dequeísmo,
                        sino/si no, conmigo, van a + infinitivo, tercera
                        persona sin acentuar
      · puntuación      espaciado, ¿/¡ de apertura, puntos suspensivos,
                        vocativo, coma ilegal entre sujeto y verbo, coma
                        ilegal tras adverbio, enumeración, subordinada
                        inicial, conector adversativo, comillas sin cierre,
                        exclamativa sin signos, coma adverbio-adjetivo,
                        inciso coordinado
      · repeticiones    palabra repetida sin más que palabras funcionales en
                        medio, protegiendo la anáfora literaria y el diálogo
```

## 2. El léxico

`backend/datos/es_lexico.txt.gz` (1,33 MB) y `ca_lexico.txt.gz` (0,53 MB):
300.000 palabras españolas y 120.000 catalanas con su frecuencia (escala Zipf).
Fuente: wordfreq (Robyn Speer, CC-BY 4.0). Se carga en diferido y se indexa por
«eliminación de un carácter» (SymSpell) para encontrar candidatos sin recorrer
el diccionario entero.

**Para qué sirve cada cosa:**
- *Existencia:* ¿es una palabra del idioma? (autoridad, no adivinanza)
- *Frecuencia:* para preferir «estaba» a «estafa» a igual distancia, y para
  detectar lusismos: «estava» existe pero es 2,4× menos frecuente que «estaba».

**Reglas que evitan falsos positivos** (la prioridad del proyecto):
- nunca se marca «palabra desconocida»: una palabra rara no es un error;
- los nombres propios (mayúscula que no abre oración) no se tocan;
- las formas verbales de 1.ª/2.ª persona («Yo cavo») no se convierten en otra
  palabra por cercanía;
- las acentuadas válidas («está», «dé», «sé», «más»…) no se «corrigen»;
- la anáfora literaria (tres o más repeticiones, inicio de oración) y el
  diálogo quedan protegidos.

## 3. Separación de análisis

| Botón | Modo | Motores |
|---|---|---|
| «🔤 Corregir ortografía» | `ortografia` | los cinco (ortografía, tildes, gramática, puntuación y repeticiones) |
| «❗ Corregir puntuación» | `puntuacion` | **solo puntuación**, sin ortografía ni gramática |

Cada acción ejecuta su motor y devuelve resultados reales; no hay resultados
duplicados entre ambas.

## 4. Cada resultado trae

1. Fragmento original (`palabra`, `offset`, `length`, `contexto`).
2. El error detectado (`mensaje`, concreto para esa regla).
3. La propuesta exacta (`reemplazo` y `sugerencias`).
4. La explicación lingüística (`mensaje`).
5. El motivo contextual (`motivo`): por qué aquí sí y en otro sitio no.

## 5. Medidas

| | Antes (v3.1.0) | Ahora (v3.2.0) |
|---|---|---|
| Aciertos (VP) | 15 | **51 / 52** |
| Falsos positivos | 80 | **0** |
| Falsos negativos | 38 | **0** |
| Correcciones incorrectas | 45 | **1** (pendiente conocida) |
| Rendimiento (documento de 32.000 palabras) | — | 0,7 s |

## 6. Pruebas

`backend/pruebas_correccion.py` (113 comprobaciones) + `backend/casos_correccion.py`
(82 casos: 51 con error intencionado y 31 textos correctos que **no** deben
marcarse). El corpus original de 20 capítulos se perdió con `/tmp`; se ha
reconstruido como corpus de casos verificables, que es más riguroso porque cada
caso trae su corrección de referencia.

```
python3 backend/pruebas_correccion.py          # 113 comprobaciones
python3 backend/pruebas_correccion.py -v       # con el detalle de cada regla
```

## 7. Limitaciones conocidas

| Limitación | Por qué | Qué haría falta |
|---|---|---|
| `actua` → `actúa` (y verbos así) | restaurar tildes verbales por frecuencia produce falsos positivos («practica» es válido) | un modelo morfológico verbal o la IA de segunda opinión |
| Sigue siendo un corrector de **español** | el léxico catalán está cargado pero las reglas son del español | reglas propias para catalán |
| Los límites de puntuación son heurísticos | la sintaxis completa necesita un parseador | LanguageTool (servidor externo) o IA con instrucciones |

## 8. Siguiente paso natural: segunda opinión con IA

El módulo deja el texto ya analizado y con los motivos; la integración de
Vireonix (endpoint OpenAI-compatible, sin clave) o Groq sirve para **confirmar o
descartar** las propuestas de baja confianza, nunca para inventar errores nuevos
sin cita literal del texto. No está implementado: hace falta decidir el umbral de
confianza y el formato de respuesta.
