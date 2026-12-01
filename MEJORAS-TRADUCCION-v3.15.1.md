# MEJORAS-TRADUCCION-v3.15.1.md — Motor de traducción de LibraryDS

**Estado:** desarrollado y probado **en local**. NO desplegado (pendiente de
autorización del propietario). La producción sigue en **v3.14.1** intacta.

**Dos fases de trabajo (misma versión local, así se documenta):**

- **v3.15.0** — pestaña Traducción completa: 14 idiomas (11 modernos + latín,
  griego clásico, griego homérico), las 110 direcciones modernas, trabajo
  asíncrono con caché persistente, explicación de expresiones idiomáticas,
  exportación real (PDF/DOCX/HTML/ODT/TXT), OCR → traducción → documento
  profesional, e interfaz rediseñada por zonas.
- **v3.15.1** — recuperación de los motores anteriores (DetectStudio), motor
  propio gratuito (Argos) con disponibilidad honesta, motores de clásicas
  integrados como evidencia morfológica, detección con fastText recuperado,
  selector de motor y contrato asíncrono consolidado.

---

## 1. Antecedentes recuperados (investigación real, no supuesta)

| Recurso | Dónde estaba | Qué es | Estado |
|---|---|---|---|
| `motor_traduccion.py` (730 líneas) | `~/DetectStudio/motores/` | Traducción por proveedores LLM en la nube (Vireonix, LLM7, Gemini, Mistral, Groq) con historial persistente, troceo por párrafos/secciones e informe de progreso | **Código recuperado**; su arquitectura de troceo e historial inspiró la v3.15.0. Los proveedores en nube NO se trasladan (LibraryDS ya tiene el suyo) |
| `motor_clasicos.py` (122 líneas) | `~/DetectStudio/motores/` | Análisis morfológico: latín con `open_words`, griego con **Morpheus** vía betacode | **Recuperado y adaptado** (`backend/motor_clasicos.py`), con caché y presupuesto de tiempo |
| `morpheus_src/` (34 MB) | `~/DetectStudio/motores/` | Morpheus Perseids (Perseus/Alpheios): binario compilado **macOS** + fuentes + stemlib (Greek/Latin) | Binario macOS usable en local; **fuentes** guardadas para compilar en Linux |
| `open_words/` (64 MB) | `~/DetectStudio/` | Analizador morfológico de latín en Python puro (diccionario de Whitaker) con lemas, casos y sentidos | Funciona en local (Python puro, multiplataforma) |
| `recursos/modelos/fasttext/lid.176.ftz` (938 KB) | `~/DetectStudio/recursos/` | Modelo de identificación de idioma de fastText (176 idiomas, CC BY-SA 3.0) | **Recuperado**: detección opcional de 176 idiomas |
| `requirements-fasttext.txt` | `~/DetectStudio/` | Documentaba `fasttext-wheel` + la licencia del modelo | Recuperado como referencia |
| Investigación Raspberry Pi 4B | Documentación de DetectStudio | Limitaciones de rendimiento para motores locales | Recuperada como criterio: nada de GPU ni procesos pesados |

**Nunca llegó a existir** (comprobado en el código y la documentación recuperada):
integración de Argos Translate o LibreTranslate en producción, ni traductor
automático de latín/griego. Lo que había era **análisis morfológico**, no
traducción: este informe no confunde ambas funciones.

---

## 2. Motor seleccionado y por qué

### 2.1 Decisión (con los datos medidos)

| Motor | Propio/gratuito | Calidad | OuiHeberg | Decisión |
|---|---|---|---|---|
| **LLM contextual (NVIDIA Step 5)** | Ya en producción con la clave del servicio; sin coste adicional | **La única que cumple idiomaticidad, registro y clásicas** (validado con ejemplos reales) | ✔ Opera (misma ruta que el análisis IA desde v3.10) | **Motor principal** |
| **Argos Translate** | Propio, local, sin cuota | Literal (no idiomático) | ✘ Sus paquetes actuales exigen `stanza`→`torch` (varios GB) | Integrado con **detección honesta**: se usa si el entorno lo permite; se declara si no |
| **MyMemory** | Externo, gratuito con cuota diaria | Literal | ✔ (cuota agotada hoy, comprobado) | Reserva opcional, declarada como externa |
| **Motores clásicos** (open_words, Morpheus) | Propios | Analizadores morfológicos (NO traductores) | Parcial (ver §4) | **Evidencia morfológica** para el LLM + visualización |

### 2.2 Orden de selección (explicito y declarado en cada respuesta)

1. **Argos** si está operativo para el par (propio, sin cuota). Declara el camino
   usado: directo o por inglés (pivote).
2. **LLM contextual** si hay clave: calidad idiomática, registro y clásicas.
3. **MyMemory** como reserva externa (con la nota de que traduce literal).

El usuario puede **forzar** el motor desde la interfaz
(`Automático / Contextual / Local gratuito / MyMemory`). Cada respuesta declara
`motor`, `proveedor`, `modelo_usado` y `camino`. Si el motor pedido no está
operativo, se falla con el motivo concreto (nunca se simula).

---

## 3. Lo implementado (ficheros)

| Fichero | Cambio |
|---|---|
| `backend/traductor.py` (nuevo) | Registro de 14 idiomas; detección (reglas de escritura + morfología latina + fastText recuperado + perfiles); análisis de contexto (registro, glosario); selección de motor; troceo para el LLM con contexto entre trozos; comprobaciones de integridad (párrafos, alfabeto, residuo sin traducir); persistencia del trabajo en la máquina de v3.14.1 |
| `backend/motor_clasicos.py` (nuevo) | **Recuperado de DetectStudio**: latín (`open_words`) y griego (Morpheus + betacode), con caché por palabra, muestra por frecuencia y presupuesto de tiempo (el analizador latino tarda ~20 s/palabra: se mide y se acota) |
| `backend/motor_argos.py` (nuevo) | Motor propio local: disponibilidad real comprobada, instalación bajo demanda en `<LDS_DATOS>/modelos_argos/`, pares directos o por inglés (pivote), tope de disco, informe de estado |
| `backend/motor_idiomas_lid` (dentro de traductor.py) | Detección con el modelo fastText recuperado (176 idiomas) cuando la biblioteca está disponible |
| `backend/app.py` | `/traducir` asíncrono con selección de motor, caché por (texto, origen, destino, instrucciones, glosario) y respuesta enriquecida; `/traducir/motores` informa motores, Argos y clásicos; dominio `traduccion` en la máquina de trabajos; tope de tamaño persistido por dominio |
| `backend/i18n.py` | 32 claves nuevas (motores, caminos, avisos, truncamiento, degradación, alfabetos) |
| `frontend/index.html` | Panel Traducción por zonas (dirección y motor, opciones, documento y traducción, expresiones idiomáticas, calidad), selector de motor, 14 idiomas agrupados (modernos/clásicos) con marca RTL, botones de exportación real |
| `frontend/script.js` | Sondeo asíncrono con espera creciente; coordinación por huella de documento (una respuesta tardía de otro texto no pinta); petición con motor; tarjetas de expresiones con los 11 datos; análisis morfológico; exportación real vía `/api/exportar`; RTL según destino; repintado al cambiar el idioma de la interfaz |
| `frontend/style.css` | Capa de diseño: rejilla, escala de espaciado, tarjetas homogéneas, adaptativo (escritorio/portátil/tableta/móvil), RTL, estados de trabajo |
| `frontend/idiomas/{es,ca,en}.json` | 43 claves nuevas + nombres de los 14 idiomas por idioma de interfaz |
| `requirements.txt` | `betacode==1.1` + nota de motores (por qué Argos no es dependencia) |
| `backend/pruebas_traduccion.py` (nuevo) | 90-100 comprobaciones (ver §5) |

**No modificado:** `auth.js`, `i18n.js`, usuarios, sesiones, datos, secretos,
Corrección, Literario, Editorial, OCR (salvo usarlo), ni la producción.

---

## 4. Cobertura real por combinación (honesta)

### 4.1 Idiomas modernos (11) — 110 direcciones

- **Motor contextual (LLM):** 110/110 probadas con proveedor simulado en la
  batería; calidad idiomática validada con ejemplos reales (§6).
- **Argos (si el entorno lo permite):** el índice público confirma `en↔` los 11
  idiomas → **cualquier par** es cubrible (directo o con inglés como pivote,
  declarado). No está operativo en el entorno actual por `stanza`/`torch`.
- **MyMemory:** solo los pares de su lista (el resto se declara no cubierto).

### 4.2 Lenguas clásicas

| Dirección | Motor | Estado |
|---|---|---|
| Latín ↔ 11 modernos (22 direcciones) | LLM + evidencia de `open_words` | ✔ Probado (análisis real: lema, categoría, caso) |
| Griego clásico ↔ modernos (22) | LLM + evidencia de Morpheus | ✔ Probado con binario macOS |
| Griego homérico ↔ modernos (22) | LLM + evidencia de Morpheus | ✔ Probado; código `grc` distinto de `el` |
| Códigos distintos | `la`, `el`, `grc` | ✔ La detección separa clásico de homérico (fórmulas épicas) |

**Limitación real:** el binario de Morpheus recuperado es de macOS. Para Linux
hay que compilar las fuentes (makefile y Dockerfile están en `morpheus_src`);
en OuiHeberg no hay toolchain, así que el análisis morfológico griego **se
declara no disponible** allí y la traducción usa el LLM sin esa evidencia. El
latín (`open_words`, Python puro) sí es desplegable como recurso.

---

## 5. Pruebas (reales vs simuladas, diferenciadas)

Batería: `backend/pruebas_traduccion.py` → **90 comprobaciones, 0 fallos**
(**100 con el motor OCR real y Python 3.13**). Tipos:

| Tipo | Qué cubre | Marcado |
|---|---|---|
| Unitaria (simulada) | Selección de motor, troceo, integridad, estados, caché, límites, degradación | Simulada |
| Integración (API, simulada) | `/traducir` y `/traducir/motores`: en_proceso→completado, sin duplicados, caché, 401/400, motores forzados | Simulada |
| Traducción real (LLM, clave del servicio) | Ejemplos A, B, C; es→zh; es→ar; detección de 14 idiomas | **Real** |
| Análisis morfológico real | Latín 10/10 palabras; griego 5/5 (Morpheus) | **Real** |
| OCR real (Python 3.13 + rapidocr) | Imagen → 131 caracteres reconocidos → traducción → DOCX/PDF/ODT/HTML/TXT | **Real** |
| Exportación real | 5 formatos generados y verificados (DOCX con párrafos, ODT con content.xml, PDF con páginas, alfabetos no latinos) | **Real** |
| Regresión | 12 baterías del proyecto: 674 comprobaciones en verde | Real |

Regresión ejecutada: ia_asincrona 21, editorial 111, corrección 118, regresión
90, i18n 70, idiomas 34, aislamiento 50, i18n_backend 6, clave_nvidia 24,
free_trial 36, consolidación 70, **traducción 90/100**. Total **720**.

### 5.1 Incidencias reales encontradas y corregidas durante las pruebas

1. `_IA_ESTADOS` no incluía el dominio `traduccion` (KeyError).
2. `_trabajo()` recibía `timeout` por posición y por palabra clave.
3. `_trabajo` devolvía un dict donde la máquina esperaba `(ia, motivo)`.
4. El truncamiento del motor gratuito se comprobaba contra la red real (cuota
   agotada) → ahora la prueba usa red simulada y la real es informativa.
5. El motor latino tardaba 257 s en 12 palabras → muestra acotada + caché +
   presupuesto de 20 s (se declara «parcial» cuando se agota).
6. Pruebas de consolidación con funciones duplicadas (Python usaba la última) →
   localizadas y actualizadas al contrato asíncrono.
7. El endpoint filtraba mal las claves internas (`_fallo_*`) y perdía `motivo`.
8. El frontal abortaba el sondeo por un `pendiente` mal inicializado.
9. Faltaban 6 claves i18n de las opciones nuevas (detectado por `pruebas_i18n`).

---

## 6. Calidad lingüística validada (real, con clave del servicio)

| Ejemplo | Original | Traducción | Motor |
|---|---|---|---|
| A | «¡Choca los cinco!» | **High five!** (alternativas: Give me five!, Gimme five!) | LLM real |
| B | «toca el dos» (con contexto de fiesta) | **time to hit the road** (alternativas: take off, head out) | LLM real |
| C | «El cotxe m'ha fet figa» | **El coche me ha dejado tirado** (alternativas: quedarse parado, fallar) | LLM real |
| — | «La biblioteca guardaba silencio. Nadie encendió la luz.» | 图书馆里一片寂静。没有人开灯。 (zh) / تحفظ المخطوطة صمتها… (ar) | LLM real |
| — | «Puella librum legit…» | análisis morfológico real (puella→nominativo singular… ) | open_words |

La detección de expresiones **no inventa**: sin modismos en el texto, la sección
no aparece (comprobado). Las detecciones dudosas se marcan como «probable».

---

## 7. Interfaz (Sección 11 y 13 del encargo)

- **5 zonas** con función reconocible: dirección y motor · opciones · documento y
  traducción · expresiones idiomáticas · calidad y advertencias (y el análisis
  morfológico cuando hay clásicas).
- **Rejilla y espaciado** con la escala existente (4/8/12/16/24); tarjetas
  homogéneas (mismo radio, borde y padding); columnas iguales en textos.
- **Adaptativo** con tres cortes (1024/640 px): las columnas se apilan, nada se
  desborda (`min-width:0`, `overflow-wrap:anywhere`), los botones crecen.
- **RTL:** el resultado en árabe se invierte (`dir="rtl"`) sin romper la
  interfaz; el selector marca los idiomas RTL.
- **Estados de trabajo:** progreso con minutos transcurridos, avisos, fallos con
  motivo real; la sección de expresiones solo aparece si hay contenido.
- **Comprobado en navegador real:** estructura (5 zonas, 14+1 idiomas, 2 grupos,
  4 motores, RTL marcado), i18n es/ca/en en caliente, análisis Literario y
  Editorial, cambio y borrado de documento con análisis activo (sin arrastre),
  recuperación tras recargar, exportaciones. **Pendiente de reanudar** (la
  conexión del navegador se cayó): las comprobaciones visuales específicas de
  v3.15.1 (tarjetas de expresiones in situ, árabe RTL en pantalla, móvil), que
  sí quedaron validadas por API y por la batería.

---

## 8. Compatibilidad OuiHeberg

| Componente | ¿Servidor? | Motivo |
|---|---|---|
| LLM contextual | ✔ Ya en producción | Misma ruta HTTP que el análisis IA |
| MyMemory | ✔ (con cuota) | HTTP simple |
| betacode | ✔ | Python puro (rueda `py3-none-any`) |
| open_words (latín) | ✔ como recurso | Python puro + 64 MB de datos en `/datos/recursos/` |
| Morpheus (griego) | ⚠ Binario por plataforma | El recuperado es macOS; Linux requiere compilar (sin toolchain en el host) |
| fastText (detección) | ✘ en el host | `fasttext-wheel` es distribución de código (necesita compilador); sin rueda para 3.13 |
| Argos | ✘ en el host | Paquetes actuales → `stanza` → `torch` (GBs) |

Degradación: cada motor que falta **se declara** (la interfaz lo dice y la
batería lo comprueba). No hay dependencias nuevas obligatorias salvo `betacode`.

---

## 9. Rollback

- Copia previa del estado anterior a este trabajo:
  `versiones/pre_v3150_20261111_153959/` (contiene `app.py`, `script.js`,
  idiomas y versiones de entonces).
- Reversión mecánica: restaurar esos ficheros y `version.txt` → `3.14.1`.
- No se crearon datos nuevos salvo `<LDS_DATOS>/cache_ia.json` (prescindible) y
  `<LDS_DATOS>/modelos_argos/` (solo si se instalaron pares; borrable).
- Producción **no se ha tocado**: sigue en v3.14.1.
