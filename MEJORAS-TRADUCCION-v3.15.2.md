# MEJORAS-TRADUCCION-v3.15.2.md — Motores locales, MyMemory y calidad

**Estado:** desarrollado y probado **en local**. NO desplegado (producción en
v3.15.1). Requiere autorización expresa del propietario para desplegar.

**Versión local:** 3.15.2 (parche sobre la 3.15.1 desplegada).

---

## 0. Corrección de raíz: orden de motores (AUTO)

**Problema encontrado al revisar la integración real:** con Argos operativo, el
orden anterior probaba Argos **antes** que el LLM, de modo que el motor local
sustituiría al motor principal (NVIDIA Step 5) en cuanto se instalara un par —
exactamente lo que el encargo prohíbe («NVIDIA Step 5 debe continuar siendo el
motor principal», «no sustituyas un motor que haya funcionado correctamente por
otro de menor calidad»).

**Orden corregido y probado (AUTO):**

1. **LLM contextual (NVIDIA Step 5)** — motor principal.
2. **Argos local** — alternativa propia y gratuita, **solo** si el principal no
   está disponible o falla (declarando el motivo).
3. **MyMemory** — reserva externa con cuota, último recurso.

El usuario puede forzar cualquier motor desde el selector; un motor forzado que
no puede operar devuelve fallo honesto, nunca una sustitución silenciosa.
Verificado en la batería (sección 11c): los seis caminos de la cadena.

## 1. Argos Translate sin stanza ni torch (motor propio real)

### 1.1 El problema (medido, no supuesto)
La biblioteca `argostranslate` construye **siempre** una `stanza.Pipeline`
(comprobado en su código fuente: `apply_packaged_translation`). `stanza`
depende de `torch` (varios GB), inviable en un alojamiento Python compartido.

### 1.2 La solución implementada
Los modelos de Argos son de **CTranslate2 + SentencePiece**. `backend/motor_argos.py`
(v3.15.2) usa directamente esas dos librerías —ambas ligeras y con **ruedas
publicadas para Linux x86_64 / Python 3.13** (comprobado en PyPI: ctranslate2
hasta 4.9.0 y sentencepiece 0.2.1)— y segmenta las frases con la capa lingüística
del proyecto (`idiomas`), la misma que usan Corrección y Traducción.

**Traducción real comprobada** (Python 3.13, paquete descargado del índice
público de Argos, sin torch ni stanza):

| Prueba | Resultado |
|---|---|
| Instalación bajo demanda (en→es) | ✔ 83 MB en 8,2 s, en `<LDS_DATOS>/modelos_argos/` |
| `en→es`: «The lighthouse turned on the cliff and Marina watched the sea every night.» | ✔ «El faro se encendió en el acantilado y Marina vio el mar cada noche.» (0,87 s) |
| `ca→es` por **pivote inglés** | ✔ «La ciudad durmió bajo la niebla y las tranvías se despertaron cada mañana.» (2,59 s), camino declarado |
| Memoria/ disco | 546 MB para 4 pares; tope configurable (`LDS_ARGOS_TOPE_MB`, 1200 MB por defecto) |

### 1.3 Honestidad sobre formatos y límites
- Algunos pares publicados (p. ej. `es→en` 1_9) están en **formato antiguo
  (`bpe.model`)**: el motor los detecta y los declara en
  `pares_formato_antiguo`; **no finge** que traducen.
- El disco del hosting limita cuántos pares caben (≈8-10 con el tope de 1200 MB):
  la instalación es **bajo demanda** y el resto de combinaciones las cubre el
  motor contextual.

---

## 2. MyMemory: cuota ampliada por `de` (correo del propietario)

- Variable de entorno **`MYMEMORY_CONTACT_EMAIL`** (alias antiguo
  `LDS_MYMEMORY_DE`). Si está configurada, el backend añade el parámetro oficial
  `de` a las peticiones de MyMemory (cuota anónima 5.000 → 50.000 caracteres/día).
- **Comprobado con una llamada real** usando el correo facilitado por el
  propietario: la URL se construye con `&de=detect.studio.pro%40gmail.com` y el
  servicio responde correctamente.
- **El correo nunca se expone**: no viaja al frontal, ni en respuestas de API, ni
  en registros (comprobado por la batería: sección 8b).
- Sin la variable, el motor funciona igual con la cuota anónima; un valor sin
  formato de correo se ignora.
- **MyMemory sigue siendo solo reserva**: NVIDIA Step 5 es el motor principal y
  MyMemory no se consulta cuando el contextual está disponible.

### Cómo configurarlo (para el propietario)

**Local (macOS):**
```bash
export MYMEMORY_CONTACT_EMAIL="detect.studio.pro@gmail.com"
```
(o en el `.plist`/launchd si el servicio local se arranca así).

**OuiHeberg (panel del hosting → variables de entorno del servicio #75382):**
```
Nombre:  MYMEMORY_CONTACT_EMAIL
Valor:   detect.studio.pro@gmail.com
```
Al guardar, OuiPanel reinicia el servicio con la variable en el entorno. No hace
falta tocar código ni requisitos: el cambio es solo de configuración.

---

## 3. Motor clásico: betacode vendorizado y evidencia morfológica

- **`betacode` (conversión Unicode↔beta code para Morpheus) se ha VENDORIZADO**
  en `backend/terceros/betacode/` (Python puro, 32 KB) con carga por ruta de
  fichero como respaldo: **funciona aunque el hosting no instale el paquete**
  (comprobado bloqueando el paquete del sistema: origen `vendorizado`, análisis
  griego 5/5 palabras).
- `open_words` (latín, 64 MB) sigue siendo un recurso externo opcional:
  `<LDS_DATOS>/recursos/open_words` o la variable `LDS_OPEN_WORDS`. Funciona ya
  en local (10/10 palabras con lema, categoría, caso y sentido) y se instala en
  el servidor con una sola transferencia SFTP cuando el propietario lo autorice.
- La evidencia morfológica se pasa al motor contextual como instrucciones
  («Análisis morfológico del original (respétalo): lemas …; categorías …») y se
  muestra en la interfaz. Con presupuesto de tiempo (el analizador latino tarda
  ~20 s por palabra) y declaración honesta de análisis parcial.
- Limitaciones comunicadas al usuario: cuando el recurso no está disponible, la
  zona muestra «El análisis morfológico no está disponible en este entorno».

---

## 4. Calidad de traducción (comprobada con clave real)

| Caso | Resultado |
|---|---|
| Voz narrativa literaria (es→en) | «Clara wrote down everything she remembered…» registro y tiempos correctos |
| Registro jurídico (es→de) | «Der Präsident unterzeichnete die Verordnung; die Vertragspartei wurde…» |
| Modismo popular con homofonía (es→ca) | «A nunca darás el dos» → «Ni parlar-hi! Em donaràs el dos.» |
| Párrafos y puntuación china (es→zh) | tres frases con `。` correctos |
| Continuidad RTL (es→ar) | tres frases árabes encadenadas |
| Contexto en la idiomática (ca→en) | con contexto de fiesta: «time to hit the road»; con contexto ambiguo («que es tarde»): traducción literal honesta **sin inventar** la expresión |

---

## 5. Pruebas

| Conjunto | Resultado |
|---|---|
| `pruebas_traduccion.py` | **131 comprobaciones, 0 fallos** (8b MyMemory `de`, 11b motor local, 11c cadena de motores y reservas, 12c arranque sin red y betacode) |
| Regresión (11 baterías) | **630 comprobaciones, 0 fallos** |
| `pruebas_literario` | 3 fallos de la fixture perdida (idénticos con código previo; no regresión) |
| Motor local real | instalación + traducción + pivote (Python 3.13) |
| Calidad real | 6 casos con clave del servicio |
| MyMemory real | llamada real con `de` configurado |
| Arranque sin red | import con red bloqueada: 1,18 s · `/health` 0,10 s · sin descargas |

## 6. Rollback y alcance

- Copia previa: `versiones/pre_v3152_20261112_…/` (estado exacto de v3.15.1).
- Reversión: restaurar esa copia y `version.txt` → `3.15.1`.
- Solo backend: `backend/motor_argos.py`, `backend/motor_clasicos.py`,
  `backend/traductor.py`, `backend/terceros/betacode/`,
  `backend/pruebas_traduccion.py`, `version.txt` ×2, documentación.
- **Producción no tocada** (sigue en 3.15.1 saludable). No se ha transferido nada
  ni reiniciado el servicio.
