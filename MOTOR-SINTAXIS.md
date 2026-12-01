# Motor sintáctico de la Corrección (v3.3.0)

## Por qué existía el problema

Las reglas de corrección deducían la gramática de una **ventana de tokens**:
veían «determinante + palabra + verbo» y de ahí concluían el número del sujeto.
Eso funciona en frases simples y falla en cuanto la oración se complica.

`backend/sintaxis.py` da la estructura que faltaba, y ninguna regla necesita ya
adivinar el sujeto.

## Qué se implementó

| Pieza | Qué hace |
|---|---|
| `oraciones()` | límites reales de oración. La raya del inciso (—) **no** los crea; el punto y los signos de cierre sí; un salto de línea cierra salvo que la línea siguiente empiece en minúscula o raya. |
| `encabezados()` | qué líneas son título o estructura (`#`, «Capítulo N», línea corta sin cierre, línea en mayúsculas). No se analiza su gramática ni se buscan repeticiones ahí. |
| `clausulas()` | subdivisión por comas y conjunciones subordinantes, marcando subordinada frente a principal. |
| `sujeto_expreso()` | el sintagma nominal que precede al verbo **en su cláusula**, o `None` si el sujeto es tácito. Un sujeto tácito nunca fuerza número. |

## Cómo se corrigieron las 8 incidencias (todas de raíz)

| Incidencia | Causa real | Corrección |
|---|---|---|
| «¿Estas segura…?» → «Estas seguras» | la regla de tildes no reconocía la pregunta | `estas_estas` se aplica también al abrir interrogación → **«¿Estás segura…?»** |
| «No la abras» → «las abras» | `abras` es forma verbal, no un nombre sin s | la concordancia de determinante **singular** excluye formas verbales |
| «Llegaron a la estación» → «llegó» | el «sujeto» salto de línea: venía del título de encima | sujeto y verbo deben estar en la **misma oración** |
| «Cuando terminó la explicación, salieron…» → «salió» | el sujeto de la subordinada contagiaba a la principal | hace falta **cláusula sin coma** entre sujeto y verbo |
| «olía» → «hola» | `oler` (4 letras) quedaba fuera del generador verbal | infinitivos desde 4 letras; `olía` ya es forma válida |
| «Clara sonrió. Sonrió…» → repetición | no se respetaba el límite de oración | la repetición exige **la misma oración** |
| Título «La casa» + texto «La casa…» | el título se analizaba como contenido | encabezados excluidos del análisis |
| «sobra espacio antes del punto» inexistente | aviso generado sin mirar la posición real | el espaciado se calcula sobre el carácter real |

## Medidas

| | Antes (v3.2.0) | Ahora (v3.3.0) |
|---|---|---|
| Incidencias del documento de 20 capítulos | 8 falsos positivos | **0** |
| Errores reales del mismo documento | — | **se siguen detectando** (135 hallazgos) |
| Tiempo, 1.893 palabras | 10,8 s (antes de optimizar) | **1,2 s** |
| Corpus de referencia (133 casos) | 61 aciertos · 0 FP · 1 FN · 3 CI | **61 aciertos · 0 FP · 1 FN · 3 CI** |

## Limitaciones conocidas

1. `actua`→`actúa` y las tildes verbales: resueltas por morfología, pero una
   palabra como `ultimo` es ambigua (adjetivo o verbo) y se marca.
2. El analizador es ligero (no es un parseador completo): las aposiciones, los
   relativos sin coma y las inversiones siguen sin analizarse.
3. `lio`, `practica` y formas iguales con y sin tilde quedan sin marcar por
   precaución (son ambigüedades reales, no omisiones).

## Ficheros

Nuevo: `backend/sintaxis.py`. Modificados: `backend/correccion.py`
(concordancia, repeticiones, tildes), `backend/morfologia.py` (umbrales),
`version.txt`, `CAMBIOS.txt`, `frontend/index.html`.
Copia de v3.2.0: `/tmp/lds_backup_corr_v320/`.
