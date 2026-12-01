# Ampliación de la capa «No AI Slop» a la pestaña Escritor — ESTUDIO y EJECUCIÓN

**Fecha del estudio:** 23 de noviembre de 2026 · **Autorización:** B1 + B2 + B3
concedida por el propietario el 23/11/2026 · **Versión resultante:** 3.21.0
**Estado:** IMPLEMENTADO EN LOCAL — **NO DESPLEGADO** (producción sigue en
v3.20.25).

> Este documento **reconstruyó** el estudio pendiente del 14/11/2026 y lo puso al
> día con el estado real del repositorio (la capa ya estaba implementada desde
> v3.18.0/v3.20.2; la cola no se había actualizado). Su conclusión fue cerrar la
> brecha concreta que quedaba: las señales literarias no se veían en la interfaz.
> Esa brecha quedó **cerrada el 23/11/2026** (B1), con la documentación
> actualizada (B2) y los topes medidos y conservados (B3). Lo que sigue vigente
> de este documento es la arquitectura (§2), el catálogo de criterios (§4) y los
> riesgos (§8); las brechas de §5 quedaron resueltas —ver §10—.

---

## 1. Lo acordado el 14/11/2026 (reconstruido)

De la especificación original y del registro de aquel día:

1. Ampliar los **mismos principios** de «No AI Slop» (ya vivos en *Análisis IA*,
   `/analyze-ia`, `backend/calidad_ia.py`, 36/36) a los textos que genera la
   pestaña **Escritor**.
2. **Reutilizar el núcleo común** sin duplicar el motor de calidad.
3. **Criterios literarios propios** —naturalidad, diálogos, ritmo, redundancias,
   voz narrativa, expresividad— que no se confundan con los de autoría.
4. **Distinguir** defectos reales, recursos literarios intencionados y casos
   dudosos; **no uniformar** la escritura ni perjudicar la voz del autor.
5. **No sustituir** los motores actuales: complementar, no reemplazar.
6. **Coste cero**: capa local, sin proveedores nuevos.
7. No modificar el manuscrito ni el contenido del usuario: solo los textos que
   la aplicación genera como análisis o sugerencia.
8. Degradación segura: si la capa falla, el texto original se presenta igual.
9. Pruebas específicas y regresión completa sin cambios.
10. Producción: no desplegar sin autorización expresa.

---

## 2. Arquitectura actual REAL (verificada hoy, 23/11/2026)

### 2.1 Mapa de módulos

| Módulo | Tamaño | Rol | Reutiliza |
|---|---|---|---|
| `backend/calidad_ia.py` | 22,3 KB | **Núcleo común**. `revisar_informe(informe, documento, idioma)` para *Análisis IA*. Primitivas: `_frases`, `_palabras_clave`, `_concreto`, `_limpiar_bordes`, `_sustancial`, diccionarios `RELLENO`, `GRANDILOCUENCIA`, `METADISCURSO`, `REVELACION`, `ATRIBUCION`, `SUPERFICIAL`, `INTENSIFICADORES`, `BINARIA` | — (es el núcleo) |
| `backend/calidad_escritor.py` | 14,7 KB | **Perfil literario** de Escritor. `revisar(texto, idioma, funcion)` → `(texto, calidad)`; `revisar_literario(...)` → solo señales | `import calidad_ia as _nucleo` |
| `backend/calidad_literaria.py` | 19,5 KB | **8 detectores de criterio literario**, solo señalan. `revisar_criterios(texto, idioma)` → lista de hallazgos (`[]` si falla) | `import calidad_ia as _nucleo` |
| `backend/calidad_manuscrito.py` | 13,2 KB | Informe de calidad **del manuscrito del usuario** (informa, no reescribe) | `import calidad_escritor as _literario` |
| `backend/i18n.py` (claves `lit_*`) | — | Motivos **traducidos por el BACKEND** (es/ca/en) con respaldo español incrustado | — |

### 2.2 Puntos de integración reales

- `backend/app.py:6843` — `POST /api/escritor/ia/<funcion>`: **punto único de
  salida a IA** desde Escritor (funciones `consulta`, `resumen`, `mejorar`;
  `escritor.py:1177` `FUNCIONES_IA`).
- `backend/app.py:6947-6962` — llamada a la capa sobre la respuesta del motor:
  `calidad_escritor.revisar(...)` + fusión de `revisar_literario(...)`.
  Degradación segura con `try/except`: ante fallo, `revisado: false` y la
  respuesta original intacta.
- `backend/app.py:6404-6444` — `/api/escritor/libros/<id>/calidad` y
  `.../calidad/descartar`: informe de calidad del manuscrito (sobre texto del
  usuario, **solo lectura**; el descarte es del aviso, no del texto).
- `frontend/escritor.js:81` — `notaCalidad(caja, calidad)`: pinta la nota
  honesta **solo si `calidad.cambios > 0`**, con `esc_calidad_titulo` /
  `esc_calidad_nota` en es/ca/en (`frontend/idiomas/*.json:421-422`).
- `frontend/escritor.js:1351` — `notaCalidad(resp, r.datos.calidad)`.

### 2.3 Flujo de datos actual

```
motor IA (Groq/FLM/…) ──► respuesta
                              │
              calidad_escritor.revisar() ──► texto MEJORADO (cortes)
                              │                    └─ calidad.cambios, .hallazgos
              calidad_literaria.revisar_criterios() ──► SEÑALES (no reescribe)
                              │                    └─ motivo traducido (lit_*)
                              ▼
        JSON { ok, respuesta, calidad{ revisado, cambios, hallazgos[…],
        avisos, perfil:"literario" }, motor }
                              │
        frontal: nota SOLO si cambios>0  ── hallazgos = NO se muestran
```

### 2.4 Pruebas medidas hoy (backend, motor simulado, coste cero)

| Batería | Resultado hoy |
|---|---|
| `pruebas_calidad_ia.py` (núcleo / Análisis IA) | **36/36** |
| `pruebas_calidad_escritor.py` (perfil literario + ruta real) | **52/52** |
| `pruebas_calidad_literaria.py` (criterios ampliados) | **45/45** |
| `pruebas_calidad_manuscrito.py` (informe del manuscrito) | **33/33** |

Frontal (`pruebas_frontend/calidad_escritor.js`, 14/14 registrado el 16/11):
**no ejecutado hoy** — requiere `jsdom` en `/tmp/lds_jsdom/node_modules`, que no
está presente tras el reinicio del Mac. Pendiente de re-ejecución antes de dar
por cerrada cualquier ampliación (ver §9).

---

## 3. Cobertura: qué textos entran y cuáles no (y por qué)

**Dentro de la capa (corregido):** la prosa que genera la aplicación en
`POST /api/escritor/ia/<funcion>` — `consulta`, `resumen`, `mejorar`.

**Fuera, documentado y deliberado:**

| Superficie | Por qué fuera |
|---|---|
| `/api/escritor/libros/<id>/analisis` | Devuelve **números y listas** (`analisis_local`: palabras, capítulos, elementos…), no prosa generada. No hay nada que «revisar» con criterios literarios. |
| `/api/escritor/libros/<id>/continuidad` | Devuelve **hallazgos concretos** (capítulo vacío, posición repetida…) con `mensaje` ya accionable. Tampoco es prosa. |
| `/api/escritor/libros/<id>/calidad` | Trabaja **sobre el texto del usuario**: informa y permite descartar avisos; nunca reescribe. Es una superficie distinta a la de esta tarea. |
| `/analyze-ia` (Análisis IA) | Tiene su propio perfil de autoría intacto; esta misión no lo toca. |

---

## 4. Catálogo de criterios literarios vigente

### 4.1 Cortan el texto (defectos reales, cambios mínimos)

| Código | Criterio |
|---|---|
| `repeticion` | Frase **literalmente duplicada** (relleno). La repetición **deliberada** con función NO se corta. |
| `relleno`, `grandilocuencia`, `atribucion`, `metadiscurso`… |heredados del núcleo común |
| `cliche_emocional` | Metáforas hechas («un torbellino de emociones», es/ca/en). |
| `abstraccion_vacia` | Reflexión que valdría para cualquier texto: se corta **quedándose con los datos concretos**. |

### 4.2 Solo señalan (pueden ser voz del autor — nunca reescriben)

| Código | Criterio |
|---|---|
| `prosa_violenta` | Intensidad sin hecho («el silencio gritaba»). |
| `adverbios_cadena` | ≥3 adverbios en «-mente» en la misma frase. |
| `ritmo_monotono` / `ritmo_ahogado` | Frases de longitud casi idéntica / más de 35 palabras seguidas (con mínimo de muestra). |
| `apertura_repetida` | Variedad sintáctica: muchas frases empiezan igual. |
| `lenguaje_generico` | Especificidad: abstracciones sin dato concreto. |
| `estereotipo` | Tópicos reconocibles. |
| `transicion_repetida` | Muletillas de engaraje («en conclusión», «sin embargo»…). |
| `explica_en_vez_de_mostrar` | Emoción declarada en vez de mostrada. |
| `dialogo_uniforme` | Diálogos planos o sin registro propio. |
| `registro_mezclado` | Tonos y registros mezclados en la misma respuesta. |

Cada hallazgo lleva `codigo`, `donde`, `antes` (fragmento real) y **`motivo`
ya traducido** al idioma activo (claves `lit_*` de `backend/i18n.py`, con
respaldo español incrustado: un aviso nunca se queda sin motivo).

---

## 5. Brechas reales pendientes (conclusión del estudio)

**B1 — Las señales no llegan al usuario (la brecha concreta).**
El backend ya devuelve `calidad.hallazgos` con motivo traducido, pero
`notaCalidad()` (frontend/escritor.js:81) **solo pinta la nota cuando
`cambios > 0`**: si la respuesta solo tiene avisos (ritmo monótono, diálogo
plano, transición artificial…), el usuario no ve nada. El acuerdo del 14/11 —
«distinguir defectos reales, recursos intencionados y casos dudosos»— está
cumplido en el motor y **a medias en la interfaz**.

**B2 — La cola está desactualizada.** `NOAISLOP-ESC-001` dice «PENDIENTE (solo
estudio), no implementar todavía», pero la capa se implementó y probó en
**v3.18.0** (15/11, perfil literario, 52/52 + 14/14 frontal) y se amplió en
**v3.20.2** (16/11, criterios literarios, 45/45). Corrección de registro
pendiente (documentación, sin código).

**B3 — Topes de avisos sin medir.** `revisar_criterios` devuelve `únicos[:8]`
y la fusión de `app.py` recorta `hallazgos[:20]` con `avisos = len(...)`.
Con B1 resuelta, hay que comprobar si 8 señales bastan o si el recorte esconde
información relevante en respuestas largas.

---

## 6. Propuesta de integración (mínima)

**Alcance:** únicamente visualizar lo que el backend ya produce. **Ningún motor
nuevo, ningún proveedor, ningún coste.**

1. **Frontend** (`frontend/escritor.js`): bajo la nota existente, pintar la
   lista de `calidad.hallazgos` cuando haya avisos, usando `motivo` tal cual
   (ya traducido) y `antes` como fragmento. Encabezado del tipo «Puntos a
   revisar — pueden ser intencionados» (es/ca/en). Reemplazar (no acumular) en
   cada consulta, igual que hace ya la nota.
2. **Claves i18n de interfaz** nuevas (`esc_calidad_aviso_titulo` y afines) en
   `frontend/idiomas/{es,ca,en}.json` con paridad estricta, como el resto.
3. **Backend: sin cambios** salvo que B3 lo exija tras medir (p. ej. subir el
   tope de 8 señales o hacerlo explícito en la respuesta).
4. **No se tocan:** `calidad_ia.py` y `/analyze-ia`, los motores IA, el
   manuscrito del usuario, `/analisis`, `/continuidad`, ni las puntuaciones de
   Escritor.
5. **Alternativa B (si no se quiere cambio de interfaz):** cerrar la tarea como
   documental: registrar que la capa está implementada y que las señales se
   consideran para una versión futura. Implica solo B2 (cola y seguimiento).

---

## 7. Reutilización del núcleo sin duplicar (patrón vigente, D-015)

- `calidad_escritor` **importa** `calidad_ia` y usa sus primitivas; no hay un
  segundo motor de división de frases, palabras clave ni limpieza.
- `calidad_literaria` **también** se apoya en el núcleo (`_frases`,
  `_palabras`) y solo añade detectores de señal.
- `calidad_manuscrito` importa el perfil literario (`_literario`) en lugar de
  reescribirlo.
- El núcleo ganó un parámetro compatible
  (`_limpiar_bordes(t, conservar_coma=True)`, v3.18.0) con el comportamiento
  anterior por defecto: *Análisis IA* no cambió.
- La ampliación propuesta **no añade motor**: consume el `calidad` que la ruta
  ya devuelve.

---

## 8. Riesgos y mitigaciones

| Riesgo | Mitigación |
|---|---|
| Uniformar la voz / ahogar al autor con avisos | Las señales **nunca reescriben**; el encabezado dirá «pueden ser intencionados»; los avisos se pintan con el fragmento real, no como veredicto |
| Falsos positivos en diálogo y repetición deliberada | `dialogos` y `repeticion` están calibrados (pruebas con diálogo real y anáfora intencionada, 52/52 y 45/45) |
| Ruido: demasiados avisos en respuestas largas | Medir B3 antes de subir topes; recorte explícito y documentado |
| Pérdida de paridad es/ca/en | Los motivos los traduce el backend (`lit_*` + respaldo ES); las claves nuevas del frontal se prueban con paridad, como el resto |
| Degradación: un fallo de la capa deja al usuario sin respuesta | `try/except` por nivel (perfil, criterios, detector individual): el texto original siempre se presenta; `revisado: false` informa |
| Tocar lo prohibido (motores, manuscrito, autoría) | Alcance acotado a la visualización; §6.4 lista de no-toques |

---

## 9. Pruebas necesarias

**Ya en verde (medidas hoy, backend):** 36/36 + 52/52 + 45/45 + 33/33.

**A diseñar para la ampliación (B1):**

1. **Frontend DOM real** (`pruebas_frontend/…`, con `jsdom`): la lista de
   señales aparece solo si hay `hallazgos`; no se acumula entre consultas;
   `motivo` visible sin marcadores sin traducir; paridad es/ca/en de las claves
   nuevas; la respuesta del motor se muestra igual (sin regresión).
2. **Backend:** `hallazgos` con `motivo` no vacío y en el idioma activo;
   degradación (`revisar_literario` → `revisado:false`) deja el texto intacto;
   el recorte de señales no rompe `avisos`.
3. **Regresión completa** sin cambios: baterías de Escritor (`pruebas_escritor*`),
   `i18n`, `calidad_*` y el resto de la suite, en el mismo estado.

**Pendiente de re-ejecutar hoy:** `pruebas_frontend/calidad_escritor.js`
(14/14 registrado el 16/11) — falta `jsdom` en `/tmp` tras el reinicio del Mac.

---

## 10. Resultado de la ejecución (23/11/2026 — v3.21.0, LOCAL)

### 10.1 B1 — Implementado

El panel de Escritor distingue ahora defectos de señales:

| Dónde | Qué se hizo |
|---|---|
| `backend/calidad_escritor.py` | hallazgos etiquetados `tipo: "defecto"`/`"valoracion"`; `prosa_violenta` y `adverbios_cadena` publican `motivo` traducido; `avisos` = hallazgos publicados (corregido: antes contaba solo `adverbios_cadena`) |
| `backend/calidad_literaria.py` | sus señales se etiquetan en la fuente |
| `backend/i18n.py` | claves nuevas `lit_prosa_violenta` y `lit_adverbios_cadena` (es/ca/en + respaldo español) |
| `frontend/escritor.js` | `notaCalidad()`: nota de mejoras + lista de **defectos** (fragmento original y resultado) + lista de **valoraciones** bajo **«Pueden ser intencionados»**; sin duplicados, sin estados vacíos, reemplazo por consulta, solo `textContent` |
| `frontend/idiomas/{es,ca,en}.json` | `esc_calidad_defectos_titulo`, `esc_calidad_valora_titulo` (paridad verificada) |
| `frontend/style.css` | estilos discretos: las señales nunca se pintan como error |

### 10.2 B3 — Topes medidos y conservados

Medición con textos de 30-60 frases (`/tmp/medir_topes_noaislop.py`, fuera del
repositorio):

- Cada detector produce **como máximo una señal**; solo las transiciones y los
  diálogos emiten una por patrón detectado. Peor caso sintetizado: **4 señales**
  (franjas por debajo del tope `[:8]`, que no pierde nada).
- El tope `[:20]` del perfil solo muerde en un texto patológico (40 frases
  duplicadas: 30 hallazgos, 10 ocultos, **todos del mismo código `repeticion`**,
  cuyo total ya publica `cambios`).
- **Conclusión: se conservan 8 y 20.** No hay evidencia de que oculten señales
  relevantes o eliminen información necesaria.

### 10.3 Pruebas ejecutadas (local, motor simulado, coste cero)

| Batería | Resultado |
|---|---|
| `pruebas_calidad_ia.py` | **36/36** |
| `pruebas_calidad_escritor.py` (grupo 10 nuevo) | **67/67** |
| `pruebas_calidad_literaria.py` | **45/45** |
| `pruebas_calidad_manuscrito.py` | **33/33** |
| `pruebas_i18n.py` (paridad) | **70/70** |
| `pruebas_escritor` · `b2` · `b3` · `b4` · `b5` | 66/66 · 84/84 · 57/57 · 59/59 · 96/96 |
| `pruebas_literario` · `pruebas_manual` · `pruebas_regresion` | 70/70 · 21/21 · 90/90 |
| `pruebas_frontend/calidad_escritor_senales.js` (**nuevo, sin jsdom**) | **27/27** |

### 10.4 Incidencias pendientes (sin resolver)

1. **jsdom no disponible** en este Mac (se perdió `/tmp/lds_jsdom` en el
   reinicio): `pruebas_frontend/calidad_escritor.js` (14/14 registrado) y
   `escritor.js` (252/252 registrado) **no se han re-ejecutado**. La prueba
   nueva cubre el panel real sin jsdom, pero no la carga completa de la página.
2. **No desplegado.** Producción sigue en **v3.20.25**. El paquete a subir si se
   autoriza: `backend/calidad_escritor.py`, `backend/calidad_literaria.py`,
   `backend/i18n.py`, `frontend/escritor.js`, `frontend/style.css`,
   `frontend/idiomas/{es,ca,en}.json`, `version.txt`, `backend/version.txt`
   (`app.py` no cambia en esta misión) + **un solo reinicio**.
3. Backup previo: `versiones/backup-pre-NoAISLOP-panel-20261123/` (16 ficheros +
   `MANIFIESTO-SHA256.txt`, incluidos `cola.json` y `COLA-TRABAJO.md`).

### 10.5 B2 — Documentación actualizada

- `COLA-TRABAJO.md` y `cola.json`: `NOAISLOP-ESC-001` → **COMPLETADA (v3.21.0,
  LOCAL)**.
- `CHANGELOG.md`: entrada **v3.20.25** (el sitemap desplegado, que faltaba),
  entrada **v3.21.0** (la ampliación) y **v3.21.1** (correcciones de la
  auditoría nocturna del 24/11).
- `DOCUMENTACION-TECNICA.md` §17: interfaz ampliada.
- `ESCRITOR-SEGUIMIENTO.md`: registro de implementación con incidencias.
- `Ampliacion_No_AI_Slop_Escritor_pendiente.md` (este documento).

### 10.6 Madrugada del 24/11/2026: auditoría nocturna (v3.21.1)

**jsdom resuelto**: reinstalado en `/tmp/lds_jsdom` (22 MB, solo para pruebas,
fuera del proyecto). La batería grande fallaba con `_t is not defined`: en
producción `script.js` define ese atajo antes que `auth.js`; el entorno de
pruebas no lo hacía. Adaptado **el entorno de pruebas** (no la aplicación) →
`pruebas_frontend/escritor.js` **252/252** y `calidad_escritor.js` **14/14**.

**Matriz funcional de 16 textos** (limpio, defectos, señales, ambos, breve,
vacío, especiales, repeticiones, prosa violenta, adverbios, experimental, 300
frases, catalán, inglés, idioma inválido) → dos defectos reales corregidos:

| Defecto | Corrección (v3.21.1) |
|---|---|
| Hallazgos duplicados (300 frases iguales → 299 avisos idénticos) | deduplicación por (código, fragmento) al publicar; `cambios` sigue contando los cambios reales |
| Payload degradado sin `avisos` | misma forma en todas las rutas (degradación incluida) |

**Pruebas**: calidad_escritor 75/75 · i18n 70/70 · escritor 66/66 · b2 84/84 ·
b3 57/57 · b4 59/59 · b5 96/96 · literario 70/70 · manual 21/21 · regresión
90/90 · frontal 14/14 + 252/252 + 27/27 · matriz 0 invariantes fallidas.

**Paquete de despliegue preparado (NO desplegado)**:
`versiones/paquete_v3.21.1-20261124/` — 10 ficheros + `MANIFIESTO-SHA256.txt` +
`INSTRUCCIONES-DESPLIEGUE.md` (subida verificada por SHA, un solo reinicio,
comprobaciones post-despliegue) + `comparacion-produccion/` (los ficheros reales
de producción del 24/11, para una reversión byte a byte). `app.py` **no viaja**
(mismo SHA que producción).
### 10.7 Despliegue (24/11/2026, ~05:40)

**DESPLEGADO en producción**: 10 ficheros por SFTP verificados por SHA-256 y un
solo reinicio del propietario. `/health` → **3.21.1**; rutas privadas 401;
sitemap y robots intactos; `app.py` intacto (no viajó). Registro:
`REGISTRO-DESPLIEGUE-v3.21.1.md`. Reversión disponible byte a byte en
`versiones/paquete_v3.21.1-20261124/comparacion-produccion/`.

Pendiente del propietario: comprobar el panel «Pueden ser intencionados» con una
consulta IA real (requiere su sesión).
