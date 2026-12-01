# Motor multilingüe (v3.5.0)

## 1. Los dos falsos positivos: qué ocurría realmente

Comprobé los dos casos que reportaste en **todas las rutas** (motor directo,
`/correccion` en sus dos modos, documento completo, CRLF, markdown, títulos sin
punto, cortos, con números) y **ya no se reproducían**. La causa de que los
sintieras como vivos es más grave que los propios síntomas:

> **`revisar()` no pasaba el contexto a `corregir()`.**

La capa de v3.4.0 filtraba repeticiones por unidad estructural y validaba
formas verbales, pero esas dos funciones nunca recibían el contexto: eran
**código muerto**. Solo funcionaban las defensas antiguas (filtro por oración y
el léxico). Lo he cableado y ahora ambas protecciones están activas.

## 2. Detección de idioma (propia, sin servicios externos)

Tres señales combinadas, ninguna es una lista de excepciones:

1. **Perfil de palabras funcionales** por idioma (artículos, preposiciones,
   auxiliares): técnica estándar de identificación de idioma.
2. **Cobertura léxica**: proporción de palabras del texto que existen en el
   léxico del idioma. Es lo único que separa español de catalán, porque ambos
   comparten «de», «la», «que»…
3. **Acuerdo mínimo**: el léxico solo decide si las palabras funcionales
   también apoyan (≥ 2), para que «casa» y «grande» —que existen en el léxico
   catalán— no conviertan un texto italiano en catalán.

**Resultado medido: 9 de 10 idiomas correctos** (es, ca, en, fr, pt, it, de en
textos cortos y largos). El gallego se confunde con el portugués: comparten
casi todas las palabras funcionales y no tengo léxico gallego. Limitación
documentada, no ocultada.

## 3. Enrutamiento por idioma

| Idioma | Cobertura | Reglas que actúan |
|---|---|---|
| español | completa | todas (ortografía, tildes, gramática, morfología, puntuación, repeticiones) |
| catalán, gallego | léxico | solo existencia de palabras + universales |
| otros (en, fr, pt, it, de, eu) | ninguna | **solo universales** + aviso |

Cuando no hay cobertura, el sistema **no inventa errores** y lo dice:
«Idioma «en» sin reglas propias: se aplican solo las comprobaciones universales».

Si el detector no puede determinar el idioma (texto muy corto), el valor por
defecto es el español, idioma de la aplicación; no se bloquean las reglas.

## 4. Producción OuiHeberg: qué es viable y qué no

Verificado sobre el despliegue real (Python 3.13, sin SSH ni apt, solo pip,
5 GB RAM, 15 GB disco):

| Herramienta | Veredicto | Por qué |
|---|---|---|
| **LanguageTool** | ❌ no viable | Exige Java y un proceso servidor persistente. OuiHeberg ejecuta **un solo** proceso (el de la app) y no hay shell ni systemd que levante un segundo. |
| **Stanza** | ⚠️ no ahora | Modelos de 50-100 MB por idioma descargados en runtime; 9 idiomas serían > 500 MB y varios GB de RAM. |
| **spaCy** | ⚠️ no ahora | Igual: modelos por idioma, ruedas compiladas, cientos de MB. |
| **FreeLing** | ❌ no viable | Binario del sistema; no hay apt. |
| **Capa propia** | ✅ ya en producción | ~1 s por documento de 2.000 palabras, 0 MB de modelos externos, funciona con lo que ya se despliega. |

No he añadido ninguna dependencia nueva. Si más adelante se contrata un plan
con Java o se acepta el peso de spaCy, la arquitectura por capas permite
añadirlo sin reescribir el motor.

## 5. Medidas comparativas (reproducibles)

| | v3.4.0 | v3.5.0 |
|---|---|---|
| Batería de regresión | 90/0 | **90/0** |
| Batería de corrección | 118/0 | **118/0** |
| Batería multilingüe (nueva) | — | **34/0** |
| Corpus 133 casos | 61 VP · 0 FP · 1 FN · 3 CI | **igual** |
| Documento 20 capítulos | 135 hallazgos | **135 hallazgos**, 1,1 s |
| Caso A (título + párrafo) | ya limpio | **limpio por unidad estructural activa** |
| Caso B («olía») | ya limpio | **limpio por morfología activa** |

## 6. Ficheros y recuperación

Modificados: `backend/capa_linguistica.py` (detección de idioma),
`backend/correccion.py` (cableado del contexto y enrutamiento).
Nuevo: `backend/pruebas_idiomas.py`. Versión **3.5.0**.
Copia recuperable de v3.4.0: `/tmp/lds_backup_v340/`.
**Nada desplegado**: OuiHeberg sigue en v3.0.8, la Raspberry Pi intacta.

## 7. Limitaciones

- Gallego confundido con portugués (falta léxico propio).
- Sin cobertura, los errores reales en otros idiomas no se detectan (decisión
  deliberada: mejor no inventar).
- La detección se hace sobre el documento completo; los cambios de idioma
  dentro de un documento se detectan por fragmento con umbral alto.
