# Idioma del documento — capa lingüística común (v2.5.15)

## 1. Qué problema había

Cada función resolvía el idioma por su cuenta:

- la **lectura en voz alta** usaba un ajuste MANUAL (`idiomaDocumento`, fijo en
  `es`) y traducía todo lo que no era español o inglés a `es-ES`: un documento
  en catalán se pronunciaba con acento español;
- la **corrección** marcaba como falta cualquier palabra que no estuviera en su
  diccionario español, incluidas las citas en otro idioma;
- la **traducción** tenía su propio detector interno, ajeno a los demás.

## 2. Arquitectura: una sola capa para todas

`backend/idiomas.py` — sin dependencias nuevas (solo `re` y `unicodedata`), toda
local, sin red, sin modelos.

```
┌──────────────────────────────────────────────────────────────┐
│  idiomas.py (capa única)                                     │
│  detectar(texto)          → predominante + idiomas presentes  │
│  detectar_fragmentos(t)   → idioma de cada oración            │
│  distribucion_fragmentos  → reparto real de caracteres        │
│  lang_tts(codigo)         → es-ES / ca-ES / en-US …           │
└───────────────┬──────────────────────────────────────────────┘
                │  POST /api/idiomas
    ┌───────────┼───────────┬──────────────┬──────────────┐
 Documento   Corrección   Traducción   Lectura     (futuro:
 (resumen)   (aviso)      (origen)     (voz)       análisis)
```

### Cómo detecta (tres niveles de peso)

| Nivel | Peso | Qué es |
|---|---|---|
| `comunes` | 1 | palabras que también usa otra lengua (`de`, `la`, `que`) |
| `senales` | 2 | formas frecuentes y propias del idioma (`amb`, `ellos`, `the woods are`) |
| `marcas` | 3 | formas claramente exclusivas (`però`, `aquest`, `més`, `també`) |

Más una **señal de acentos**: `à/è/ò/ï/ü/l·l/ç` solo existen en catalán y
`á/ñ` nunca en catalán. Es la pista más fiable en texto bien escrito.

Separar niveles es lo que evita que el catalán se lea como español: comparten
casi todas las palabras comunes y sin marcas la señal queda empatada.

### Cautela: no afirmar sin señal

Con menos de 2 marcas (o acentos equivalentes) **no se afirma idioma**: el
sistema dice «no hay señal suficiente» en lugar de inventar «español» por
defecto, que era el comportamiento anterior.

## 3. Presencia de varios idiomas

No se asigna una sola etiqueta al documento:

- `idiomas` — lista con todos los idiomas por encima del 2 %, con su porcentaje;
- `distribucion_fragmentos()` — reparto real de caracteres por idioma, oración a
  oración (una cita larga en inglés se ve aquí);
- cada fragmento lleva su idioma, con **herencia**: si una oración no tiene
  señal propia, adopta la del documento. Para saltarse el idioma del documento
  hacen falta **dos marcas** y que ese idioma concentre el 40 % de la señal del
  fragmento: una palabra ambigua no cambia el idioma de una frase entera.

Ejemplo real (texto español con una cita en inglés):

```
principal: es · confianza 0,45
es 43 % · ca 24 % · fr 12 % · en 5,7 %
reparto por fragmentos: es 78 % · en 22 %
fragmentos: [es] [es] [es] [en ← la cita] [es]
```

## 4. Muestreo en documentos grandes

Un manuscrito de 600 000 caracteres no se analiza entero en cada petición:

- `detectar()` muestrea **inicio, centro y final** (3 ventanas de 6 000
  caracteres) cuando el texto pasa de 20 000. La decisión no cambia y el
  resultado es reproducible: mismo texto, mismo idioma.
- `detectar_fragmentos()` clasifica uno a uno los primeros **1 500 fragmentos**;
  el resto hereda el idioma del documento.

Medido en local (Mac; en la Raspberry Pi la proporción se mantiene, son
operaciones de texto):

| Documento | Detección | Fragmentos |
|---|---|---|
| 20 000 car. | 6,6 ms | 436 en 29 ms |
| 200 000 car. | 5,8 ms | 4 348 en 80 ms |
| 600 000 car. | 10,8 ms | 13 044 en 134 ms |

Sin este muestreo, los 13 044 fragmentos de la obra grande costaban 739 ms en
cada acción de leer o corregir.

## 5. Integración por módulo

**Documento** — línea «Idioma» bajo el contador con el idioma predominante y la
distribución; se recalcula al cargar o cambiar el texto (con pausa de 1,2 s para
no llamar al servidor en cada tecla). El botón del Ribbon abre el detalle
completo y permite fijar un idioma a mano (excepción, no la norma).

**Corrección** — antes de la lista de faltas se muestran los idiomas detectados
con el aviso de que el corrector revisa sobre el idioma principal y que las
palabras de los demás pueden marcarse sin serlo.

**Traducción** — el origen «auto» usa la capa común (`_detectar_idioma`).

**Lectura en voz alta** — cada fragmento se lee con su idioma: `ca-ES` para
catalán, `en-US` para inglés, etc. Safari entrega las voces de forma asíncrona,
así que se espera `voiceschanged` (con respaldo de 2 s) antes de elegir voz: sin
eso, `getVoices()` devuelve `[]` y el texto sale con la voz por defecto, que es
el defecto que se observó. Si no hay voz para un idioma detectado, **se avisa**
(en lugar de fingir que sí) y se indica dónde se descargan las voces en iPhone.

**Editorial / Literario / Consultas IA** — no se ha integrado todavía: el resumen
de idioma es de Documento y las funciones lingüísticas son las tres de arriba.
Queda anotado como ampliación posible, no como pendiente de esta ronda.

## 6. Limitaciones (documentadas, no simuladas)

1. **Citas cortas inline**: una cita de 5–6 palabras en inglés dentro de una
   frase española puede no alcanzar las dos marcas necesarias y heredar el
   español (lectura con acento, corrección que la marca). Lo se ve el aviso de
   corrección. La solución completa sería un diccionario por idioma, que no cabe
   en una Raspberry de 1 GB.
2. **Variantes regionales**: no distingue `es-ES` de `es-MX`; el código es de
   idioma, no de región.
3. **Textos muy cortos** (< 12 palabras): no se afirma nada.
4. **Mezclas muy equilibradas**: si dos idiomas quedan cerca, el predominante
   puede cambiar con una sola palabra nueva.
5. **Gallego**: no se incluye. SkateDS lo trata con una heurística específica
   porque allí hace falta; aquí no hay panel gallego y añadirlo sin wordslists
   propias daría falsos positivos con español y portugués.
6. **Nombres propios y tecnicismos**: no se identifican como tales; el aviso de
   corrección es la mitigación honesta.

## 7. Privacidad y rendimiento

- **Privacidad**: todo el análisis ocurre en el servidor local con el texto que
  ya está en el dispositivo. Ningún dato sale a Internet.
- **Rendimiento**: sin modelos pesados (fastText de 176 idiomas ocupa ~130 MB y
  falla en ARM64; por eso SkateDS tuvo que retirarlo). La capa pesa unos pocos
  cientos de KB en memoria.
- **No bloquea**: el análisis se lanza al cargar el documento, no mientras se
  escribe.
