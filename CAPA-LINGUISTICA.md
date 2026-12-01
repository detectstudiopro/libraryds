# Capa lingüística previa (v3.4.0)

## Qué es

`backend/capa_linguistica.py`: una capa **independiente** que analiza el texto
antes de que llegue al motor de corrección. No corrige nada: le da al motor la
información que antes tenía que adivinar.

```
texto ──► capa_linguistica.analizar() ──► Contexto ──► correccion.corregir(texto, contexto)
             │                            │
             │ segmentación documental    │ · unidad_de(pos)      → título / encabezado / diálogo…
             │ morfología general         │ · sujeto_de(pos)      → SN expreso o None (tácito)
             │ oraciones y cláusulas      │ · forma_valida(pal)   → ¿forma flexionada válida?
             └── sintaxis + morfologia ───┘
```

El motor funciona **sin la capa** (v3.3.0), así que la integración es reversible.

## Segmentación documental multimodal

`segmentar()` combina seis señales, no una:

| Señal | Qué aporta |
|---|---|
| Marcado explícito | `#`, «Capítulo N», numeración de lista |
| Ausencia de cierre | sin `.` `!` `?` `…` al final |
| Longitud y palabras | cortas y pocas palabras |
| Proporción de mayúsculas | títulos con muchas iniciales |
| Línea siguiente en blanco | aislamiento tipográfico |
| Ausencia de verbos conjugados | un título rara vez los lleva |

Un título se reconoce **aunque no tenga punto final**.

## Morfología general

`forma_valida(palabra)` responde si una palabra es forma flexionada válida:

1. conjugación regular generada desde el léxico (`morfologia.formas_verbales`);
2. participios y gerundios regulares;
3. pronombres enclíticos (`llevarlo`, `dámelo`).

**Ninguna lista de palabras permitidas**: se deduce de la conjugación. Es lo que
hace imposible, por construcción, el falso positivo `olía → hola`.

## Efecto medido

| | v3.3.0 | v3.4.0 |
|---|---|---|
| Las 8 incidencias históricas | resueltas | **resueltas (mismo resultado)** |
| Corpus de referencia (133 casos) | 61 VP · 0 FP · 1 FN · 3 CI | **61 VP · 0 FP · 1 FN · 3 CI** |
| Documento de 20 capítulos | 135 hallazgos · 0,9 s | **135 hallazgos · 0,9 s** |
| Repeticiones título↔párrafo | evitado por oración | **evitado por unidad estructural** |
| `olía` → `hola` | evitado por lenguma | **evitado por morfología** |

## Herramientas externas evaluadas y descartadas

| Herramienta | Por qué no |
|---|---|
| **spaCy** | Ruedas compiladas + modelos externos (`es_dep_news_trf`, ~50 MB con torch). No hay mejora demostrable sobre la capa propia para los casos medidos. |
| **Stanza** | Descarga de modelos (~100 MB) y dependencia de torch. Igual. |
| **UDPipe / FreeLing** | Binarios externos o bindings; no instalables por pip en el entorno previsto. |

La capa propia cuesta ~1 s por documento de 2.000 palabras y 0 MB de modelos
extraños: usa el léxico que ya tenía el proyecto.

## Ficheros

Nuevo: `backend/capa_linguistica.py`. Modificados: `backend/correccion.py`
(consume el contexto), `version.txt`, `CAMBIOS.txt`, `frontend/index.html`.
Copia de v3.3.0: `/tmp/lds_backup_v330/`.

## Limitaciones

- La segmentación es probabilística: un párrafo corto puede clasificarse como
  título. El umbral (0,55) es conservador a propósito.
- `forma_valida` no cubre irregulares poco frecuentes.
- El análisis sintáctico sigue siendo ligero: aposiciones y relativos sin coma
  no se analizan.
