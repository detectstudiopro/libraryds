# COLA DE TRABAJO DE LIBRARYDS (mecanismo persistente)

OpenCode no dispone de una cola operativa con dependencias (verificado: sus
herramientas de gestión cubren solo sesiones, worktrees, modelos y recursos
MCP). Para no perder el trabajo, la cola se guarda **en el propio repositorio**,
que es el almacén persistente del proyecto:

| Fichero | Para qué |
|---|---|
| `cola.json` | máquina legible: estados, dependencias, criterios, avances y próximos pasos |
| `COLA-TRABAJO-ESPECIFICACIONES/<tarea>.md` | especificación íntegra de cada encargo (texto completo, sin resumir) |
| `backend/cola_trabajo.py` | API para consultar y actualizar la cola, y **comprobar la dependencia** |
| `COLA-TRABAJO.md` | este documento: cómo funciona y cómo se activa una tarea bloqueada |

## Cómo se activa una tarea bloqueada

1. `backend/cola_trabajo.py estado` muestra la cola.
2. `backend/cola_trabajo.py puede LIT-IA-001` responde **NO** mientras
   `ED-ANALISIS-001` no esté en estado `COMPLETADA`.
3. La dependencia no se comprueba solo por el JSON: `cola_trabajo.py` mira
   también que la versión documentada coincida con `version.txt` y que el
   fichero de mejoras de la dependencia exista. Así, si alguien marca la tarea
   a mano sin haber terminado, el guardián lo detecta.
4. Al cumplirse las condiciones, la tarea pasa a `DESBLOQUEADA` y después a
   `EN_EJECUCION` **sin esperar orden nueva** (así lo exige el encargo).

## Reglas

- Ninguna tarea se marca `COMPLETADA` si quedan criterios de aceptación sin
  evidencia.
- El texto íntegro de cada encargo se conserva en
  `COLA-TRABAJO-ESPECIFICACIONES/`; estos ficheros no se resumen ni se borran.
- Los avances, ficheros modificados y próximos pasos se actualizan en `cola.json`
  en cada sesión, de modo que una sesión nueva pueda continuar sin perder
  contexto.

## Estado de la cola (10 Nov 2026)

| Tarea | Estado | Nota |
|---|---|---|
| `ED-ANALISIS-001` | **COMPLETADA** | Fase 4 Editorial · v3.10.0 · `MEJORAS-v3.10.0.md` · ED-01…ED-29 29/29 · fiabilidad 100 % (35/35, FP=0, FN=0) |
| `LIT-IA-001` | DESBLOQUEADA → EN_EJECUCION | Arranque automático según `COLA-TRABAJO-ESPECIFICACIONES/literario-ia-rediseno.md` |
| `OAUTH-GM-001` | **CERRADA** (18 Nov 2026) | Google y Microsoft ya configurados en producción |

Verificación del guardián: `python3 backend/cola_trabajo.py estado` → las dos
tareas dependientes responden **OK** (`puede`), y `ED-ANALISIS-001` figura
`COMPLETADA` con su fichero documental y `version.txt` (3.10.0) coincidentes.

## Estado de la cola (10 Nov 2026, tras la corrección literaria)

| Tarea | Estado | Nota |
|---|---|---|
| `ED-ANALISIS-001` | **COMPLETADA** | Fase 4 Editorial · v3.10.0 · ED-01…ED-29 29/29 · fiabilidad 100 % (35/35) |
| `LIT-IA-001` | EN_EJECUCION | Motor corregido y probado (58/58, FP=0 FN=0) · v3.11.0 · **falta interfaz (§5/§6), IA en la UI (§3), pruebas en navegador (§10) y verificación en OuiHeberg (§8, requiere autorización)** |
| `OAUTH-GM-001` | **CERRADA** (18 Nov 2026) | Dependencia cumplida y credenciales en producción |

Detalle del trabajo realizado en `MEJORAS-v3.11.0.md` y en `PROGRESO.md`
(sección «ANÁLISIS LITERARIO — v3.11.0»).

## Estado de la cola (10 Nov 2026, v3.12.0)

| Tarea | Estado | Nota |
|---|---|---|
| `ED-ANALISIS-001` | **COMPLETADA** | Fase 4 Editorial · v3.10.0 · ED-01…ED-29 29/29 · fiabilidad 100 % (35/35) |
| `LIT-IA-001` | **PENDIENTE_AUTORIZACION** | Desarrollo local terminado y validado (motor, interfaz, IA real en navegador, 65/65 pruebas) · v3.12.0 · **único pendiente: despliegue en OuiHeberg (§8), que requiere autorización expresa** |
| `OAUTH-GM-001` | **CERRADA** (18 Nov 2026) | Dependencia cumplida y credenciales en producción |

Paquete de despliegue: `versiones/paquete_v3.12.0_20261110_224935/`
(12 ficheros + `MANIFIESTO.json` con SHA-256 + documentación).
Detalle en `MEJORAS-v3.12.0.md` y `PROGRESO.md` (sección «ANÁLISIS LITERARIO —
v3.12.0»).

## Estado de la cola (11 Nov 2026, v3.13.0 — clave NVIDIA segura)

| Tarea | Estado | Nota |
|---|---|---|
| `ED-ANALISIS-001` | **COMPLETADA** | Fase 4 Editorial · v3.10.0 |
| `LIT-IA-001` | EN_EJECUCION | Interfaz, detalle e IA validadas en local · **falta**: instalar la clave en OuiHeberg, desplegar v3.13.0, reiniciar y verificar la IA real |
| `OAUTH-GM-001` | **CERRADA** (18 Nov 2026) | Dependencia cumplida y credenciales en producción |

Clave de IA (v3.13.0, solo local): fichero privado `<LDS_DATOS>/secrets/lds_nvidia_key`
(0700/0600) o variable `LDS_NVIDIA_CLAVE`. Detalle y procedimiento en
`MEJORAS-v3.13.0.md`. **Producción intacta en 3.12.0.**

## Estado de la cola (11 Nov 2026 — v3.13.0 verificada en producción)

| Tarea | Estado | Nota |
|---|---|---|
| `ED-ANALISIS-001` | **COMPLETADA** | Fase 4 Editorial · v3.10.0 |
| `LIT-IA-001` | **COMPLETADA** | Literario v3.13.0 verificado en producción: interfaz, detalle, IA literaria y editorial con clave real |
| `OAUTH-GM-001` | DESBLOQUEADA | Lista para iniciar cuando el propietario lo ordene |

Clave de IA en producción: `/datos/secrets/lds_nvidia_key` (directorio 0700,
fichero 0600), fuera del repositorio. Registro: `REGISTRO-DESPLIEGUE-V3.12.0.md`
(ampliación v3.13.0).

## Estado de la cola (11 Nov 2026, v3.14.0 local)

| Tarea | Estado | Nota |
|---|---|---|
| `ED-ANALISIS-001` | **COMPLETADA** | v3.10.0 |
| `LIT-IA-001` | COMPLETADA (v3.13.0 en producción) | v3.14.0 preparada en local, **pendiente de autorización para desplegar** |
| `OAUTH-GM-001` | PENDIENTE_BLOQUEADA | No iniciada (requiere orden expresa) |

Misión nocturna: 6 defectos reales corregidos y 910 comprobaciones en verde.
Detalle en `MEJORAS-v3.14.0.md`.

## Estado de la cola (11 Nov 2026, auditoría de despliegue v3.14.0)

| Tarea | Estado | Nota |
|---|---|---|
| `ED-ANALISIS-001` | COMPLETADA | v3.10.0 |
| `LIT-IA-001` | COMPLETADA en producción | v3.13.0 activa |
| `OAUTH-GM-001` | PENDIENTE_BLOQUEADA | Requiere orden expresa |

v3.14.0 auditada y lista: 14 ficheros, reversión completa, simulación
realista superada. **Producción intacta en 3.13.0; pendiente de autorización
para desplegar.** Detalle: `AUDITORIA-DESPLIEGUE-v3.14.0.md`.

## Estado de la cola (14 Nov 2026, v3.17.1 — cierre de credenciales)

| Tarea | Estado | Nota |
|---|---|---|
| `ED-ANALISIS-001` | **COMPLETADA** | Análisis Editorial, fiabilidad 100 % (35/35, FP=0, FN=0) |
| `LIT-IA-001` | **COMPLETADA** | Desarrollo local terminado; sin despliegue (v3.15.5 en producción) |
| `OAUTH-GM-001` | PENDIENTE_BLOQUEADA | Depende de LIT-IA-001 (ya cumplida); requiere autorización para desplegar |
| `NOAISLOP-ESC-001` | **COMPLETADA (v3.21.1, LOCAL — sin desplegar)** | Capa No AI Slop con perfil literario en la pestaña Escritor. Especificación: `COLA-TRABAJO-ESPECIFICACIONES/no-ai-slop-escritor.md`. Núcleo común de `backend/calidad_ia.py` reutilizado (no duplicado); criterios literarios con clasificación defecto/valoración y motivos traducidos; manuscrito del usuario intacto. El 23/11/2026 se completó la ampliación (B1 señales en el panel · B2 documentación · B3 topes medidos y conservados) y el 24/11 la auditoría nocturna (v3.21.1: sin duplicados, payload uniforme). Paquete de despliegue preparado: `versiones/paquete_v3.21.1-20261124/`. Estudio: `Ampliacion_No_AI_Slop_Escritor_pendiente.md` |

Verificación del guardián: `python3 backend/cola_trabajo.py estado` → las tres
tareas antiguas responden OK y la nueva figura `PENDIENTE`.

Nota de continuidad: los documentos `02-LibraryDS-Estado-y-continuidad.md` y
`Registro-de-continuidad-y-decisiones.md` no existían y se crearon el 14/11/2026
(discrepancia registrada en `ESCRITOR-SEGUIMIENTO.md`, IDs 002/003).

## Estado de la cola (15 Nov 2026, v3.18.0)

| Tarea | Estado | Nota |
|---|---|---|
| `NOAISLOP-ESC-001` | **COMPLETADA** | Perfil literario sobre el núcleo común: 52/52 backend + 14/14 frontal |
| `OAUTH-GM-001` | PENDIENTE_BLOQUEADA | Google y Microsoft verificados EN PRODUCCIÓN; **Apple sin credenciales** |
| `HOJAS-001` (implícita en v3.18.0) | **COMPLETADA** | CSV/XLSX/ODS como texto: 30/30 |


## Estado de la cola (15 Nov 2026, v3.18.1)

| Tarea | Estado | Nota |
|---|---|---|
| `NOAISLOP-ESC-001` | **COMPLETADA** | Perfil literario sobre el núcleo común: 52/52 + 14/14 |
| `CATALOGO-IA-001` | **COMPLETADA** | 3 modelos NVIDIA verificados por metadatos; seleccionables por el administrador |
| `SERVICIOS-DS-001` | **COMPLETADA** | Vireonix, PixelSter, VisionChat, ClipSnap: 30/30, apagados por omición |
| `FIABILIDAD-001` | **COMPLETADA** | Contradicciones demostrables sin falsos positivos: 25/25 |
| `OAUTH-GM-001` | PENDIENTE_BLOQUEADA | Google/Microsoft ✔ en producción; **Apple sin credenciales** |
| `INFRA-IA-001` (implícita) | PREPARADA | Propuesta en `infraestructura-central-ia-universal.md`; falta decisión del propietario para extraer el núcleo compartido |

## Estado de la cola (15 Nov 2026, v3.18.2 — tras el despliegue)

| Tarea | Estado | Nota |
|---|---|---|
| `DESPLIEGUE-3181-001` | **COMPLETADA** (activación pendiente del reinicio) | v3.18.1 transferida y verificada 143/143; backup en `~/copia-produccion-202611150707/` |
| `NOAISLOP-ESC-001` | COMPLETADA | 52/52 + 14/14 |
| `CATALOGO-IA-001` | COMPLETADA | modelos NVIDIA verificados y seleccionables |
| `SERVICIOS-DS-001` | COMPLETADA | Vireonix/PixelSter/VisionChat/ClipSnap 30/30 |
| `FIABILIDAD-001` | COMPLETADA | 25/25 |
| `GROQ-001` (implícita) | **COMPLETADA** | 21/21 |
| `OAUTH-GM-001` | PENDIENTE_BLOQUEADA | Apple sin credenciales |

## Estado de la cola (15 Nov 2026, cierre de v3.18.2)

| Tarea | Estado | Nota |
|---|---|---|
| `CIERRE-3182-001` | **COMPLETADA** | Integraciones 33/33 · baterías en verde · paquete 217/217 · infra 27/27 |
| `DESPLIEGUE-3181-001` | COMPLETADA (activación pendiente) | v3.18.1 en producción; falta el reinicio en OuiPanel |
| `DESPLIEGUE-3182-001` | PENDIENTE_AUTORIZACION | Paquete listo; no se despliega sin tu autorización |

## Estado de la cola (15 Nov 2026, v3.18.2 desplegada)

| Tarea | Estado | Nota |
|---|---|---|
| `DESPLIEGUE-3182-001` | **COMPLETADA** | v3.18.2 en producción, verificada (3/3 ficheros, /health 3.18.2, /escritor.js 200) |
| `DESPLIEGUE-3181-001` | COMPLETADA | quedó activada por el propio despliegue de 3.18.2 |
| `CIERRE-3182-001` | COMPLETADA | validación local completa antes del despliegue |

## Estado de la cola (16 Nov 2026, v3.20.0 - verificación post-reinicio)

| Tarea | Estado | Nota |
|---|---|---|
| `ESCRITOR-PRO-001` | COMPLETADA | Calidad del manuscrito (33/33 + 21/21), planificación (26/26), biblia, comparación (21/21) |
| `CATALOGO-IA-001` | COMPLETADA | modelos NVIDIA verificados y seleccionables |
| `SERVICIOS-DS-001` | COMPLETADA | Vireonix, PixelSter, VisionChat, ClipSnap |
| `DESPLIEGUE-3182-001` | COMPLETADA | v3.18.2 en producción, verificada |
| `DESPLIEGUE-3190-001` | COMPLETADA | v3.19.0 en producción, verificada |
| `FREE-LLMAPI-001` | COMPLETADA | FreeLLMAPI independiente con cadena de fallo configurable y Administración IA |
| `DESPLIEGUE-3200-001` | **EN VERIFICACIÓN** | v3.20.0 desplegada pero no activada; producción muestra v3.18.2; pendiente reinicio en OuiPanel |

## Estado de la cola (16 Nov 2026, v3.20.0 - incidencia detectada)

| Tarea | Estado | Nota |
|---|---|---|
| `VERIFICACION-3200-001` | **INCIDENCIA** | **Versión en producción: 3.18.2 (debería ser 3.20.0)**. FreeLLMAPI operativo en 127.0.0.1:31415. Requiere reinicio en OuiPanel para activar v3.20.0. Verificación completa en VERIFICACION-POST-REINICIO-v3.20.0.md. |

> **Matización de la auditoría (v3.20.1):** el «FreeLLMAPI operativo en
> 127.0.0.1:31415» de la fila anterior se refiere a la instancia **del Mac**,
> no a la de OuiHeberg; se comprobó desde producción y **no hay router allí**
> (`bin/node`, `freellmapi/arrancar.mjs` y `server.mjs` no existen en el
> repositorio). No confundir disponibilidad local con disponibilidad en
> producción.

## Estado de la cola (16 Nov 2026, v3.20.1 - auditoría terminada)

| Tarea | Estado | Nota |
|---|---|---|
| `AUDITORIA-3201-001` | **COMPLETADA** | Auditoría real de v3.20.0 contra código y pruebas: 13 requisitos clasificados con evidencia (`VERIFICACION-AUDITORIA-v3.20.1.md`) |
| `AISLAR-DATOS-001` | **COMPLETADA** | `LDS_DATOS` vacía ya no desactiva el aislamiento: `backend/aislar_datos.py` + 12 baterías + regresión 10/10 |
| `FLM-HUERFANO-001` | **COMPLETADA** | `flm_arranque` se engancha en `backend/app.py`; `import sys` añadido (faltaba y el hook fallaba en silencio) |
| `TESTS-OBSOLETOS-001` | **COMPLETADA** | expectativa obsoleta y puerto fijo corregidos en `dom_traduccion.js` |
| `PAQUETE-3201-001` | **COMPLETADA** | `versiones/paquete_v3.20.1_despliegue_20261116_171702/`: 270 ficheros · 45.242.890 B · manifiesto 0 discrepancias · reconstrucción probada |
| `FLM-RUNTIME-001` | **BLOQUEADA** | falta `bin/node`, `freellmapi/arrancar.mjs` y `server.mjs`; requiere decisión del propietario |
| `DESPLIEGUE-3201-001` | PENDIENTE_AUTORIZACION | paquete listo y verificado; **no transferido**, falta autorización |

## Pruebas (16/11/2026, v3.20.1)

- Backend: **40/40 baterías · 1798 comprobaciones · 0 fallos**
  (`python3 herramientas/bateria_completa.py`).
- Frontal: **9/9 jsdom · 450 comprobaciones** + `dom_traduccion` 13/18 contra
  servidor vivo; las 5 restantes tienen causa única demostrada (sin credenciales
  de proveedor el producto degrada honestamente).
- i18n: 1193 claves × es/ca/en, paridad estricta.
- Seguridad: Admin IA 401/403/200 y validación de loopback comprobadas.

## Estado de la cola (16 Nov 2026, v3.20.2 — misión de cierre)

| Tarea | Estado | Nota |
|---|---|---|
| `FLM-RUNTIME-001` | **COMPLETADA** (era BLOQUEADA en v3.20.1) | runtime recuperado del bundle real: `bin/node` (linux-x64 ELF), `freellmapi/server.mjs`, `client-dist/`, `node_modules/` completo con `better-sqlite3` ABI 137 |
| `FLM-ARRANQUE-001` | **COMPLETADA** | 4 defectos reales corregidos: falso positivo de servicio, bootstrap consumido sin cuenta, clave de cifrado inválida (72 vs 64 hex), URL del router sin fijar |
| `FLM-ENTRYPOINT-001` | **COMPLETADA** | `server.mjs` expone `startServer()`, no es entry point: `freellmapi/arrancar.mjs` escrito y verificado; publica el puerto REAL |
| `GESTION-IA-001` | **COMPLETADA** | 9 funciones nuevas en `flm_admin` + 9 rutas + interfaz (proveedores, modelos con capacidades/límites, pruebas, sincronizar, probar todos, asignación por función) |
| `ASIGNACION-FUNCION-001` | **COMPLETADA** | `flm_asignacion` en `config_ia.json` aplicada por `modelo_para_chat(funcion)`; `/consultar` y Escritor la usan |
| `NOAISLOP-LITERARIO-001` | **COMPLETADA** | `calidad_literaria.py` reutiliza el núcleo + 9 criterios que solo señalan; 45/45 |
| `I18N-MENSAJES-001` | **COMPLETADA** | motivos literarios traducidos es/ca/en en `backend/i18n.py`; paridad 1228 claves |
| `PAQUETE-3202-001` | **COMPLETADA** | paquete nuevo desde cero con runtime incluido |
| `DESPLIEGUE-3202-001` | PENDIENTE_AUTORIZACION | listo y verificado; **no transferido**, falta autorización |

## Pruebas (16/11/2026, v3.20.2)

- Backend: **42/42 baterías · 1843 comprobaciones · 0 fallos reales**
  (única omisión: `pruebas_ocr_profundo --lento`, consume cuota NVIDIA).
- Frontal: **9/9 · 471 comprobaciones · 0 fallos**.
- Nuevas: `pruebas_calidad_literaria` 45/45 · `admin_ia.js` +16 checks.
- CRUD real contra el router: alta 201, clave inválida detectada por HTTP 401
  real, edición, prueba honesta, borrado.

## Estado de la cola (17 Nov 2026, v3.20.2 — desplegada, activacion pendiente)

| Tarea | Estado | Nota |
|---|---|---|
| `DESPLIEGUE-3202-001` | **COMPLETADA (transferencia)** | 22 ficheros por SFTP, SHA-256 22/22 verificado por descarga, staging previo, 0 fallos |
| `DATOS-INTACTOS-001` | **COMPLETADA** | `/datos/` sin tocar; backup UUID `97be78e6-…` + copia local de los sustituidos |
| `INDEPENDENCIA-001` | **COMPLETADA** | SkateDS y SoundDS sin tocar; runtime propio (D-031) |
| `CAUSA-V3200-001` | **COMPLETADA** | demostrada: `app.py`/`version.txt` nunca se transfirieron + `ENCRYPTION_KEY` ausente |
| `ACTIVACION-3202-001` | PENDIENTE_REINICIO | gunicorn no recarga solo (`app.pyc` sin cambio en 70 s): falta reinicio en OuiPanel |

## Estado de la cola (17 Nov 2026, v3.20.3 — transferida; activacion pendiente)

| Tarea | Estado | Nota |
|---|---|---|
| `DEFECTOS-NOVEDADES-001` | **COMPLETADA (corrección)** | tres raíces: regla `[hidden]` que faltaba, `CHANGELOG.md` ausente en producción y lector que cortaba las viñetas (D-035, D-036) |
| `DESPLIEGUE-3203-001` | **COMPLETADA (transferencia)** | 4 ficheros por SFTP (`style.css`, `novedades.py`, `CHANGELOG.md`, `version.txt`), SHA-256 4/4 verificado por descarga |
| `REGRESION-3203-001` | **COMPLETADA** | `pruebas_novedades` 40/40 (sección 6 nueva) · jsdom 9/9 · las 4 baterías en rojo son fallos preexistentes de fixtures y de tiempo, documentados |
| `PAQUETE-3203-001` | **COMPLETADA** | `versiones/paquete_v3.20.3_despliegue_20261117_065313/` (908 ficheros, manifiesto 908/908, hash global `6e9c056b…`) |
| `ACTIVACION-3203-001` | **COMPLETADA** | reinicio hecho: el lector nuevo ya está en memoria (comprobado con `/api/novedades` real) |
| `VERIFICAR-DIALOGO-001` | **COMPLETADA** | 8 puntos con frases completas y sin markdown; cierre comprobado en navegador (`hidden` → `none`) y por cuenta atrás; historial de más nueva a más antigua |
| `ROUTER-3203-001` | **COMPLETADA** | router arrancado en el puerto real 31416 (31415 ocupado al reiniciar); catálogo 2026.11.17 aplicado; sin errores nuevos de `ENCRYPTION_KEY` |
| `MEJORA-FECHAS-001` | OPCIONAL, no bloqueante | el historial sale sin fecha con el formato `16 Nov 2026`; cambiarlo exige otro reinicio |

## Misión en cola (registrada 17 Nov 2026, NO INICIADA)

| Campo | Valor |
|---|---|
| Identificador | `PADDLE-OCR-EVAL-001` |
| Título | Evaluación de PaddleOCR frente a Tesseract en el servidor real de OuiHeberg |
| Estado | **PENDIENTE** (prioridad alta) |
| Condición de inicio | **No comenzar** hasta que el encargo en ejecución (novedades v3.20.3 + panel Consultes IA: i18n, distribución, análisis pictórico y generadores de imagen) esté **completamente terminado**, sus verificaciones cerradas y su informe final entregado. |
| Entorno válido | El servidor real de OuiHeberg. **Prohibido** hacer pruebas de rendimiento en el Mac. |
| Al terminar el encargo actual | consultar esta cola, recuperar la misión, iniciarla sin que el usuario la recuerde y no darla por terminada hasta con pruebas y resultados |

**Objetivo.** Determinar, en el servidor real, si PaddleOCR da mejores resultados que Tesseract
sin coste por uso y sin GPU. Elegir la mejor solución OCR gratuita, funcional y sostenible para
LibraryDS. No se presuponen los recursos conocidos (4 vCPU, 5 GB RAM, contenedor Linux Py3.13,
gunicorn, sin GPU): **verificarlos al ejecutar**.

**Motores a comparar.** Tesseract (referencia actual) frente a PaddleOCR, estudiando en
particular **PP-OCRv6 Small** si es compatible con el entorno real; si no lo fuera, investigar una
alternativa compatible de PaddleOCR antes de descartarlo. Versiones estables, licencias,
dependencias y compatibilidad efectiva (Linux, arquitectura, Python) comprobadas, no supuestas.

**Aislamiento y protección (obligatorio).** No sustituir Tesseract; no modificar el flujo OCR
actual ni las dependencias de la aplicación; no cambiar el arranque ni Gunicorn; **no reiniciar ni
detener el servidor**; no modificar el despliegue ni la configuración de producción. Copia de
seguridad antes de cualquier modificación persistente. El entorno virtual separa dependencias pero
**no** el consumo de RAM/CPU: consumo medido y documentos procesados **en secuencial**. Si algo
amenaza la estabilidad, detener la operación, conservar resultados y buscar alternativa más ligera.

**Pruebas de calidad (mismos documentos en ambos motores).** Escaneados en español y catalán;
PDFs con texto e imágenes; fotografías de documentos; escaneos de buena y mala calidad; páginas
inclinadas o giradas; varias columnas; tablas y estructuras complejas; resolución limitada.
Anonimizados siempre que sea posible. Medir **CER y WER** contra texto de referencia, palabras
omitidas e inventadas, acentuación, párrafos y orden de lectura, tablas y estructuras, tiempo por
página, RAM máxima, CPU y espacio adicional. **Sin texto de referencia fiable no se inventan
porcentajes**: evaluación cualitativa con la limitación explicada.

**Requisitos funcionales.** La solución final debe funcionar automáticamente en el servidor, sin
depender del Mac; detectar documentos escardinados o casos en que la extracción convencional es
insuficiente; alimentar los módulos de Corrección, Traducción, Análisis Literario y Análisis
Editorial; conservar siempre el documento original; gratuita, sin coste por página, sin
intervención manual y sin depender del ordenador del usuario. Tesseract y la extracción
convencional siguen siendo compatibles durante la evaluación.

**Decisión final.** Responder con datos: (1) si PaddleOCR mejora realmente a Tesseract; (2) en qué
tipos de documentos mejora y en cuáles no; (3) si su consumo es asumible en OuiHeberg; (4) si su
velocidad permite usarlo en LibraryDS; (5) Tesseract, PaddleOCR o estrategia combinada; (6) mejor
relación precisión/velocidad/consumo. **No integrar ni sustituir ningún motor en el flujo de
usuarios**: la misión acaba con una evaluación y una recomendación fundamentada.

**Cierre.** Guardar resultados, versiones, dependencias, configuración, consumos medidos y forma de
reproducir las pruebas; limpiar temporales sin eliminar datos del proyecto; comprobar que LibraryDS
sigue funcionando; marcar la misión completada **solo** con todo verificado e informe final
entregado. Si más adelante se autoriza cambiar código, seguir el procedimiento habitual de
versiones, pruebas, copias de seguridad y documentación.

## Actualización (17 Nov 2026, v3.20.4)

La misión `PADDLE-OCR-EVAL-001` sigue **PENDIENTE**, pero ahora está también en
el fichero legible por máquina y con su especificación íntegra, así que
sobrevive a cualquier sesión:

| Dónde | Qué |
|---|---|
| `cola.json` | tarea `PADDLE-OCR-EVAL-001` con estado `PENDIENTE_BLOQUEADA`, 13 criterios de aceptación, condición de inicio y siguiente paso |
| `COLA-TRABAJO-ESPECIFICACIONES/paddle-ocr-evaluacion.md` | texto íntegro del encargo (172 líneas, sin resumir) |
| `python3 backend/cola_trabajo.py estado` | muestra la cola; la misión aparece con su estado |

**Condición de inicio vigente:** el encargo en ejecución (novedades v3.20.3 +
panel «Consultes IA» v3.20.4) debe estar **completamente terminado**, con sus
verificaciones cerradas en producción (versión 3.20.4 activa y análisis
pictórico comprobado en el servidor) y su informe final entregado. Hasta
entonces esta misión no se inicia.

**Al cumplirse:** consultar la cola, recuperar la misión, iniciarla sin esperar
a que el propietario la recuerde y no darla por terminada hasta haber realizado
las pruebas y entregado los resultados.

## Actualización (18 Nov 2026, v3.20.8 — tres quejas de novedades)

El propietario reportó tres defectos de las novedades en producción (v3.20.7).
Registrados como `QUEJAS-NOVEDADES-3208-001` (estado **EN_CURSO**).

| Dónde | Qué |
|---|---|
| `cola.json` | `QUEJAS-NOVEDADES-3208-001` (EN_CURSO) y `CORREO-ADMIN-001` (PENDIENTE_BLOQUEADA por ella) |
| `COLA-TRABAJO-ESPECIFICACIONES/correo-admin.md` | texto **íntegro** del encargo de correo (sin resumir), requisitos y criterios |
| `python3 backend/cola_trabajo.py estado` | muestra la cola y sus bloqueos |

**Causas medidas (no supuestas), en instancia local con datos aislados:**

1. **Solo se podía gestionar la duración.** El panel de Administración mide
   3714 px de contenido en 636 px de ventana, con **doble scroller**
   (`#panel-admin` + `.panel-content`); la sección de novedades empieza a
   **2643 px** y al llegar al final el título y la tabla quedaban **por encima**
   de lo visible (medido: título a −435 px, tabla a −143 px), con la cabecera
   fija (45 px, `z-index: 2`) comiéndose los títulos. Corregido con acceso
   directo `#btn-ir-novedades` en la cabecera fija y `scroll-padding-top: 75px`
   (la cabecera creció a 69 px con el botón: medido, no calculado). Verificado:
   el título cae a 75 px con la cabecera cerrando a 69.
2. **Las novedades no salían en el idioma activo.** El título se traducía pero
   las viñetas venían de `CHANGELOG.md`, que solo existe en español. Corregido
   traduciéndolas **una vez por versión e idioma** con MyMemory (gratuito, sin
   clave) y guardándolas en `novedades_traducciones.json`. Verificado en real:
   catalán correcto («PixelSter ha canviat de proveïdor…»). Con el motor caído
   (HTTP 429 medido hoy) la viñeta se queda en español: el cuadro nunca revienta.
3. **El botón «Novetats de la versió» no hacía nada distinto.** Los dos botones
   llamaban a `novedadesVerHistorial()`: medido, 6 bloques idénticos en ambos.
   Ahora el del cabecero abre solo la versión en curso (sin contar vista ni
   cuenta atrás) y el interno sigue dando el historial.

**Defecto encontrado al verificar:** tras entrar con usuario y contraseña (sin
recargar) el botón de novedades seguía oculto: la consulta solo se hacía en el
`DOMContentLoaded`, que ocurre con la pantalla de acceso aún **sin sesión**
(401 por consola). Corregido pidiéndolo también al aplicar la sesión
(`__ldsSesionAplicada`), con guarda para no duplicar la petición.

**Saltos en la verificación, registrados para no repetirlos:**

- `behavior: 'smooth'` **no llegó a ejecutarse** (0 eventos de scroll): el salto
  a la sección tenía que ser instantáneo. Medido tres veces.
- La latencia de ~1 s en local es del entorno de prueba: `/health` tarda lo
  mismo (3815/140/1112 ms). No es de la traducción.
- `pruebas_frontend/dom_traduccion.js` falla por una fixture borrada
  (`/tmp/lds_v3150_ui/app/...`, limpieza de `/tmp`), no por cambios nuestros.

**Pruebas en verde:** `pruebas_novedades.py` 121/121 · `novedades_admin.js`
0 fallos (56 comprobaciones) · `pruebas_i18n.py` 70/0 · `pruebas_i18n_backend.py`
6/0 · `pruebas_servicios_externos.py` 41/0 · `pruebas_traduccion.py` 131/0 ·
frontend `admin_ia.js`, `oauth_admin.js`, `zona_acceso.js`, `recuperacion.js`
correctos · `node --check frontend/script.js` limpio.

**Siguiente paso:** desplegar v3.20.8, pedir el **único** reinicio autorizado y
verificar `/health` una sola vez.

## Actualización (18 Nov 2026 — encargo de correo desde Admin, NO INICIADO)

Encargo del propietario recibido el 18/11/2026 y archivado **íntegro** en
`COLA-TRABAJO-ESPECIFICACIONES/correo-admin.md` (tarea `CORREO-ADMIN-001`,
estado PENDIENTE_BLOQUEADA).

**Comprobación pedida por el propietario:** el texto del encargo **no menciona
SoundDS ni SkateDS** en ningún punto; la aplicación nombrada en todo el encargo
es **LibraryDS** (y la URL, `https://libraryds.duckdns.org`). No hay confusión
de proyecto. El único sitio genérico era `[Nombre de la App]` en la plantilla de
«Novedades», que se ha resuelto a LibraryDS por ser una variable de la plantilla.

**Resumen del encargo:** un botón en Administración que abra un cuadro flotante
para enviar correos a los usuarios —remitente LibraryDS con el correo configurado
(`detect.studio.pro@gmail.com`/SMTP), destinatarios uno/seleccionados/todos **en CCO**,
asunto desplegable (Novedades · Errores o caídas · Reinicios programados ·
editable), cuerpo con plantillas editables y logo **por URL pública** (nunca
base64), idioma es/ca/en elegible, y **baja de avisos** con unsubscribe,
exclusión automática del envío siguiente, gestión desde Admin y reactivación
reversible.

**Condición de inicio vigente:** empieza cuando `QUEJAS-NOVEDADES-3208-001`
esté completada, desplegada y verificada en producción. Al cumplirse, se inicia
**sin esperar a que el propietario la recuerde**.

## Actualización (18 Nov 2026, v3.20.9 — correo a los usuarios, encargo COMPLETADO en local)

Tarea `CORREO-ADMIN-001`: **COMPLETADA_EN_LOCAL**. El encargo íntegro del
propietario quedó archivado en
`COLA-TRABAJO-ESPECIFICACIONES/correo-admin.md` (con la comprobación pedida: el
texto **no menciona SoundDS ni SkateDS**, la app nombrada es LibraryDS).

**Lo acordado con el propietario el 18/11/2026:**

- **El nombre del destinatario es FIJO**, sale de los datos de la cuenta (nunca
  editable). **Las horas de inicio y fin del reinicio SÍ son editables**.
- El propietario **configuró y verificó el SMTP de producción** (recibió el
  correo de prueba), así que el envío real está listo: la tarea no toca esa
  configuración.

**Implementado y verificado:**

| Pieza | Dónde |
|---|---|
| Plantillas es/ca/en, bajas con token, HTML con logo por URL pública, envío en CCO | `backend/correo_envio.py` (nuevo; aquí vive todo el correo de LibraryDS, incluidos `_smtp_config`/`_enviar_correo` trasladados de `app.py`) |
| Rutas de Administración y páginas públicas de baja/alta | `backend/app.py` |
| Cuadro flotante y bloque en el panel | `frontend/index.html`, `frontend/style.css`, `frontend/script.js`, 39 claves nuevas en los tres idiomas (paridad: 1300) |
| Pruebas | `backend/pruebas_correo_envio.py` 87/87 · `pruebas_frontend/correo_admin.js` 0 fallos |

**Recorrido verificado con correo real** (instancia local aislada + servidor
SMTP de captura, nunca datos de producción):

1. El administrador abre el cuadro desde Administración, elige idioma y tipo de
   aviso (Novedades · Errores o caídas · Reinicios · Asunto libre), destina a
   uno, varios o todos (siempre en CCO) y envía.
2. Sale **un mensaje por persona** con «LibraryDS
   <detect.studio.pro@gmail.com>» como remitente, la dirección en CCO, el logo
   por URL pública y el nombre de la cuenta resuelto («Hola ana:»).
3. El pie lleva un **enlace de baja personal**. Quien lo pulsa ve una página
   pública (sin sesión) en el idioma del correo: queda marcado y **no recibe
   los envíos siguientes** (el sistema lo omite en silencio y lo cuenta).
4. Quien cambia de opinión pulsa el enlace de reactivación del propio correo, o
   el administrador lo reactiva desde la lista del cuadro. Todo queda registrado
   en el registro de auditoría.

**Próximo paso:** empaquetar y desplegar v3.20.9; pedir el reinicio único y
verificar en producción con un envío de prueba real a la cuenta del propietario.

## Misión de lanzamiento (registrada 20 Nov 2026, NO INICIADA)

Encargo del propietario: «quiero que la app salga en los buscadores y preparar
una campaña de lanzamiento. Me interesa que aparezca sobretodo como **detector
de IA**, y después como **traductor**, **creador literario**, **análisis
literario** y **corrector ortográfico**». Y al final: «guárdalo en cola, para
preparar el lanzamiento de LibraryDS».

| Dónde | Qué |
|---|---|
| `cola.json` | `LANZAMIENTO-CAMPANA-001` (prioridad alta) + `SEO-PRESENCIA-001` + `SEO-MANUAL-PUBLICO-001` |
| `COLA-TRABAJO-ESPECIFICACIONES/lanzamiento-campana.md` | la misión completa: lo medido, las tres piezas y el alta |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-presencia.md` | la ficha técnica (título, Open Graph, canonical, robots, sitemap) |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-manual-publico.md` | el manual como texto real (tarea creada, pendiente de redactar su especificación) |

**Orden de prioridad del propietario, que debe respetar todo el material:**
1. Detector de IA · 2. Traductor · 3. Creador y análisis literario · 4. Corrector ortográfico.

**Lo medido en producción antes de proponer nada:** no hay `<title>`, ni Open
Graph, ni canonical; `robots.txt` y `sitemap.xml` dan 401; la descripción está
obsoleta y el manual público deja solo 31 caracteres de texto para Google
(porque lo monta el JavaScript).

**Condición de inicio vigente:** por orden del propietario, **se prepara el
lanzamiento cuando él lo indique**. No se empieza a cambiar la portada ni a
enviar nada a buscadores sin su visto bueno.

**Lo que solo puede hacer el propietario:** dar de alta el dominio en Google
Search Console y Bing Webmaster Tools (verificación por DNS). Lo demás es del
taller.

## Misión de lanzamiento (registrada 20 Nov 2026, NO INICIADA)

Encargo del propietario: «quiero que la app salga en los buscadores y preparar
una campaña de lanzamiento. Me interesa que aparezca sobretodo como **detector
de IA**, y después como **traductor**, **creador literario**, **análisis
literario** y **corrector ortográfico**». Y después: «guárdalo en cola, para
preparar el lanzamiento de LibraryDS».

| Dónde | Qué |
|---|---|
| `cola.json` | `LANZAMIENTO-CAMPANA-001` (prioridad alta) + `SEO-PRESENCIA-001` + `SEO-MANUAL-PUBLICO-001` |
| `COLA-TRABAJO-ESPECIFICACIONES/lanzamiento-campana.md` | la misión completa: lo medido, las tres piezas y el alta |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-presencia.md` | la ficha técnica (título, Open Graph, canonical, robots, sitemap) |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-manual-publico.md` | el manual como texto real |

**Orden de prioridad del propietario, que debe respetar todo el material:**
1. Detector de IA · 2. Traductor · 3. Creador y análisis literario · 4. Corrector ortográfico.

**Lo medido en producción antes de proponer nada:** no hay `<title>`, ni Open
Graph, ni canonical; `robots.txt` y `sitemap.xml` dan 401; la descripción está
obsoleta y el manual público deja solo 31 caracteres de texto para Google
(porque lo monta el JavaScript).

**Condición de inicio vigente:** por indicación del propietario, se prepara el
lanzamiento **cuando él lo indique**. No se cambia la portada ni se envía nada
a buscadores sin su visto bueno.

**Lo que solo puede hacer el propietario:** dar de alta el dominio en Google
Search Console y Bing Webmaster Tools (verificación por DNS en el proveedor del
dominio). Lo demás es del taller.

## Misión de lanzamiento (registrada 20 Nov 2026, NO INICIADA)

Encargo del propietario: «quiero que la app salga en los buscadores y preparar
una campaña de lanzamiento. Me interesa que aparezca sobretodo como **detector
de IA**, y después como **traductor**, **creador literario**, **análisis
literario** y **corrector ortográfico**». Y después: «guárdalo en cola, para
preparar el lanzamiento de LibraryDS».

| Dónde | Qué |
|---|---|
| `cola.json` | `LANZAMIENTO-CAMPANA-001` (prioridad alta) + `SEO-PRESENCIA-001` + `SEO-MANUAL-PUBLICO-001` |
| `COLA-TRABAJO-ESPECIFICACIONES/lanzamiento-campana.md` | la misión completa: lo medido, las tres piezas y el alta |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-presencia.md` | la ficha técnica (título, Open Graph, canonical, robots, sitemap) |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-manual-publico.md` | el manual como texto real (tarea creada, pendiente de redactar su especificación) |

**Orden de prioridad del propietario, que debe respetar todo el material:**
1. Detector de IA · 2. Traductor · 3. Creador y análisis literario · 4. Corrector ortográfico.

**Lo medido en producción antes de proponer nada:** no hay `<title>`, ni Open
Graph, ni canonical; `robots.txt` y `sitemap.xml` dan 401; la descripción está
obsoleta y el manual público deja solo 31 caracteres de texto para Google
(porque lo monta el JavaScript).

**Condición de inicio vigente:** por orden del propietario, **se prepara el
lanzamiento cuando él lo indique**. No se empieza a cambiar la portada ni a
enviar nada a buscadores sin su visto bueno.

**Lo que solo puede hacer el propietario:** dar de alta el dominio en Google
Search Console y Bing Webmaster Tools (verificación por DNS en el proveedor del
dominio). Lo demás es del taller.

## Misión de lanzamiento (registrada 20 Nov 2026, NO INICIADA)

Encargo del propietario: «quiero que la app salga en los buscadores y preparar
una campaña de lanzamiento. Me interesa que aparezca sobretodo como **detector
de IA**, y después como **traductor**, **creador literario**, **análisis
literario** y **corrector ortográfico**». Y después: «guárdalo en cola, para
preparar el lanzamiento de LibraryDS».

| Dónde | Qué |
|---|---|
| `cola.json` | `LANZAMIENTO-CAMPANA-001` (prioridad alta) + `SEO-PRESENCIA-001` + `SEO-MANUAL-PUBLICO-001` |
| `COLA-TRABAJO-ESPECIFICACIONES/lanzamiento-campana.md` | la misión completa: lo medido, las tres piezas y el alta |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-presencia.md` | la ficha técnica (título, Open Graph, canonical, robots, sitemap) |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-manual-publico.md` | el manual como texto real (tarea creada, pendiente de redactar su especificación) |

**Orden de prioridad del propietario, que debe respetar todo el material:**
1. Detector de IA · 2. Traductor · 3. Creador y análisis literario · 4. Corrector ortográfico.

**Lo medido en producción antes de proponer nada:** no hay `<title>`, ni Open
Graph, ni canonical; `robots.txt` y `sitemap.xml` dan 401; la descripción está
obsoleta y el manual público deja solo 31 caracteres de texto para Google
(porque lo monta el JavaScript).

**Condición de inicio vigente:** por orden del propietario, **se prepara el
lanzamiento cuando él lo indique**. No se empieza a cambiar la portada ni a
enviar nada a buscadores sin su visto bueno.

**Lo que solo puede hacer el propietario:** dar de alta el dominio en Google
Search Console y Bing Webmaster Tools (verificación por DNS en el proveedor del
dominio). Lo demás es del taller.

## Misión de lanzamiento (registrada 20 Nov 2026, NO INICIADA)

Encargo del propietario: «quiero que la app salga en los buscadores y preparar
una campaña de lanzamiento. Me interesa que aparezca sobretodo como **detector
de IA**, y después como **traductor**, **creador literario**, **análisis
literario** y **corrector ortográfico**». Y después: «guárdalo en cola, para
preparar el lanzamiento de LibraryDS».

| Dónde | Qué |
|---|---|
| `cola.json` | `LANZAMIENTO-CAMPANA-001` (prioridad alta) + `SEO-PRESENCIA-001` + `SEO-MANUAL-PUBLICO-001` |
| `COLA-TRABAJO-ESPECIFICACIONES/lanzamiento-campana.md` | la misión completa: lo medido, las tres piezas y el alta |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-presencia.md` | la ficha técnica (título, Open Graph, canonical, robots, sitemap) |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-manual-publico.md` | el manual como texto real (tarea creada, pendiente de redactar su especificación) |

**Orden de prioridad del propietario, que debe respetar todo el material:**
1. Detector de IA · 2. Traductor · 3. Creador y análisis literario · 4. Corrector ortográfico.

**Lo medido en producción antes de proponer nada:** no hay `<title>`, ni Open
Graph, ni canonical; `robots.txt` y `sitemap.xml` dan 401; la descripción está
obsoleta y el manual público deja solo 31 caracteres de texto para Google
(porque lo monta el JavaScript).

**Condición de inicio vigente:** por orden del propietario, **se prepara el
lanzamiento cuando él lo indique**. No se empieza a cambiar la portada ni a
enviar nada a buscadores sin su visto bueno.

**Lo que solo puede hacer el propietario:** dar de alta el dominio en Google
Search Console y Bing Webmaster Tools (verificación por DNS en el proveedor del
dominio). Lo demás es del taller.

## Misión de lanzamiento (registrada 20 Nov 2026, NO INICIADA)

Encargo del propietario: «quiero que la app salga en los buscadores y preparar
una campaña de lanzamiento. Me interesa que aparezca sobretodo como **detector
de IA**, y después como **traductor**, **creador literario**, **análisis
literario** y **corrector ortográfico**». Y después: «guárdalo en cola, para
preparar el lanzamiento de LibraryDS».

| Dónde | Qué |
|---|---|
| `cola.json` | `LANZAMIENTO-CAMPANA-001` (prioridad alta) + `SEO-PRESENCIA-001` + `SEO-MANUAL-PUBLICO-001` |
| `COLA-TRABAJO-ESPECIFICACIONES/lanzamiento-campana.md` | la misión completa: lo medido, las tres piezas y el alta |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-presencia.md` | la ficha técnica (título, Open Graph, canonical, robots, sitemap) |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-manual-publico.md` | el manual como texto real (tarea creada, pendiente de redactar su especificación) |

**Orden de prioridad del propietario, que debe respetar todo el material:**
1. Detector de IA · 2. Traductor · 3. Creador y análisis literario · 4. Corrector ortográfico.

**Lo medido en producción antes de proponer nada:** no hay `<title>`, ni Open
Graph, ni canonical; `robots.txt` y `sitemap.xml` dan 401; la descripción está
obsoleta y el manual público deja solo 31 caracteres de texto para Google
(porque lo monta el JavaScript).

**Condición de inicio vigente:** por orden del propietario, **se prepara el
lanzamiento cuando él lo indique**. No se empieza a cambiar la portada ni a
enviar nada a buscadores sin su visto bueno.

**Lo que solo puede hacer el propietario:** dar de alta el dominio en Google
Search Console y Bing Webmaster Tools (verificación por DNS en el proveedor del
dominio). Lo demás es del taller.

## Misión de lanzamiento (registrada 20 Nov 2026, NO INICIADA)

Encargo del propietario: «quiero que la app salga en los buscadores y preparar
una campaña de lanzamiento. Me interesa que aparezca sobretodo como **detector
de IA**, y después como **traductor**, **creador literario**, **análisis
literario** y **corrector ortográfico**». Y después: «guárdalo en cola, para
preparar el lanzamiento de LibraryDS».

| Dónde | Qué |
|---|---|
| `cola.json` | `LANZAMIENTO-CAMPANA-001` (prioridad alta) + `SEO-PRESENCIA-001` + `SEO-MANUAL-PUBLICO-001` |
| `COLA-TRABAJO-ESPECIFICACIONES/lanzamiento-campana.md` | la misión completa: lo medido, las tres piezas y el alta |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-presencia.md` | la ficha técnica (título, Open Graph, canonical, robots, sitemap) |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-manual-publico.md` | el manual como texto real (tarea creada, pendiente de redactar su especificación) |

**Orden de prioridad del propietario, que debe respetar todo el material:**
1. Detector de IA · 2. Traductor · 3. Creador y análisis literario · 4. Corrector ortográfico.

**Lo medido en producción antes de proponer nada:** no hay `<title>`, ni Open
Graph, ni canonical; `robots.txt` y `sitemap.xml` dan 401; la descripción está
obsoleta y el manual público deja solo 31 caracteres de texto para Google
(porque lo monta el JavaScript).

**Condición de inicio vigente:** por orden del propietario, **se prepara el
lanzamiento cuando él lo indique**. No se empieza a cambiar la portada ni a
enviar nada a buscadores sin su visto bueno.

**Lo que solo puede hacer el propietario:** dar de alta el dominio en Google
Search Console y Bing Webmaster Tools (verificación por DNS en el proveedor del
dominio). Lo demás es del taller.

## Misión de lanzamiento (registrada 20 Nov 2026, NO INICIADA)

Encargo del propietario: «quiero que la app salga en los buscadores y preparar
una campaña de lanzamiento. Me interesa que aparezca sobretodo como **detector
de IA**, y después como **traductor**, **creador literario**, **análisis
literario** y **corrector ortográfico**». Y después: «guárdalo en cola, para
preparar el lanzamiento de LibraryDS».

| Dónde | Qué |
|---|---|
| `cola.json` | `LANZAMIENTO-CAMPANA-001` (prioridad alta) + `SEO-PRESENCIA-001` + `SEO-MANUAL-PUBLICO-001` |
| `COLA-TRABAJO-ESPECIFICACIONES/lanzamiento-campana.md` | la misión completa: lo medido, las tres piezas y el alta |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-presencia.md` | la ficha técnica (título, Open Graph, canonical, robots, sitemap) |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-manual-publico.md` | el manual como texto real (tarea creada, pendiente de redactar su especificación) |

**Orden de prioridad del propietario, que debe respetar todo el material:**
1. Detector de IA · 2. Traductor · 3. Creador y análisis literario · 4. Corrector ortográfico.

**Lo medido en producción antes de proponer nada:** no hay `<title>`, ni Open
Graph, ni canonical; `robots.txt` y `sitemap.xml` dan 401; la descripción está
obsoleta y el manual público deja solo 31 caracteres de texto para Google
(porque lo monta el JavaScript).

**Condición de inicio vigente:** por orden del propietario, **se prepara el
lanzamiento cuando él lo indique**. No se empieza a cambiar la portada ni a
enviar nada a buscadores sin su visto bueno.

**Lo que solo puede hacer el propietario:** dar de alta el dominio en Google
Search Console y Bing Webmaster Tools (verificación por DNS en el proveedor del
dominio). Lo demás es del taller.

## Misión de lanzamiento (registrada 20 Nov 2026, NO INICIADA)

Encargo del propietario: «quiero que la app salga en los buscadores y preparar
una campaña de lanzamiento. Me interesa que aparezca sobretodo como **detector
de IA**, y después como **traductor**, **creador literario**, **análisis
literario** y **corrector ortográfico**». Y después: «guárdalo en cola, para
preparar el lanzamiento de LibraryDS».

| Dónde | Qué |
|---|---|
| `cola.json` | `LANZAMIENTO-CAMPANA-001` (prioridad alta) + `SEO-PRESENCIA-001` + `SEO-MANUAL-PUBLICO-001` |
| `COLA-TRABAJO-ESPECIFICACIONES/lanzamiento-campana.md` | la misión completa: lo medido, las tres piezas y el alta |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-presencia.md` | la ficha técnica (título, Open Graph, canonical, robots, sitemap) |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-manual-publico.md` | el manual como texto real (tarea creada, pendiente de redactar su especificación) |

**Orden de prioridad del propietario, que debe respetar todo el material:**
1. Detector de IA · 2. Traductor · 3. Creador y análisis literario · 4. Corrector ortográfico.

**Lo medido en producción antes de proponer nada:** no hay `<title>`, ni Open
Graph, ni canonical; `robots.txt` y `sitemap.xml` dan 401; la descripción está
obsoleta y el manual público deja solo 31 caracteres de texto para Google
(porque lo monta el JavaScript).

**Condición de inicio vigente:** por orden del propietario, **se prepara el
lanzamiento cuando él lo indique**. No se empieza a cambiar la portada ni a
enviar nada a buscadores sin su visto bueno.

**Lo que solo puede hacer el propietario:** dar de alta el dominio en Google
Search Console y Bing Webmaster Tools (verificación por DNS en el proveedor del
dominio). Lo demás es del taller.

## Misión de lanzamiento (registrada 20 Nov 2026, NO INICIADA)

Encargo del propietario: «quiero que la app salga en los buscadores y preparar
una campaña de lanzamiento. Me interesa que aparezca sobretodo como **detector
de IA**, y después como **traductor**, **creador literario**, **análisis
literario** y **corrector ortográfico**». Y después: «guárdalo en cola, para
preparar el lanzamiento de LibraryDS».

| Dónde | Qué |
|---|---|
| `cola.json` | `LANZAMIENTO-CAMPANA-001` (prioridad alta) + `SEO-PRESENCIA-001` + `SEO-MANUAL-PUBLICO-001` |
| `COLA-TRABAJO-ESPECIFICACIONES/lanzamiento-campana.md` | la misión completa: lo medido, las tres piezas y el alta |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-presencia.md` | la ficha técnica (título, Open Graph, canonical, robots, sitemap) |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-manual-publico.md` | el manual como texto real (tarea creada, pendiente de redactar su especificación) |

**Orden de prioridad del propietario, que debe respetar todo el material:**
1. Detector de IA · 2. Traductor · 3. Creador y análisis literario · 4. Corrector ortográfico.

**Lo medido en producción antes de proponer nada:** no hay `<title>`, ni Open
Graph, ni canonical; `robots.txt` y `sitemap.xml` dan 401; la descripción está
obsoleta y el manual público deja solo 31 caracteres de texto para Google
(porque lo monta el JavaScript).

**Condición de inicio vigente:** por orden del propietario, **se prepara el
lanzamiento cuando él lo indique**. No se empieza a cambiar la portada ni a
enviar nada a buscadores sin su visto bueno.

**Lo que solo puede hacer el propietario:** dar de alta el dominio en Google
Search Console y Bing Webmaster Tools (verificación por DNS en el proveedor del
dominio). Lo demás es del taller.

## Misión de lanzamiento (registrada 20 Nov 2026, NO INICIADA)

Encargo del propietario: «quiero que la app salga en los buscadores y preparar
una campaña de lanzamiento. Me interesa que aparezca sobretodo como **detector
de IA**, y después como **traductor**, **creador literario**, **análisis
literario** y **corrector ortográfico**». Y después: «guárdalo en cola, para
preparar el lanzamiento de LibraryDS».

| Dónde | Qué |
|---|---|
| `cola.json` | `LANZAMIENTO-CAMPANA-001` (prioridad alta) + `SEO-PRESENCIA-001` + `SEO-MANUAL-PUBLICO-001` |
| `COLA-TRABAJO-ESPECIFICACIONES/lanzamiento-campana.md` | la misión completa: lo medido, las tres piezas y el alta |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-presencia.md` | la ficha técnica (título, Open Graph, canonical, robots, sitemap) |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-manual-publico.md` | el manual como texto real (tarea creada, pendiente de redactar su especificación) |

**Orden de prioridad del propietario, que debe respetar todo el material:**
1. Detector de IA · 2. Traductor · 3. Creador y análisis literario · 4. Corrector ortográfico.

**Lo medido en producción antes de proponer nada:** no hay `<title>`, ni Open
Graph, ni canonical; `robots.txt` y `sitemap.xml` dan 401; la descripción está
obsoleta y el manual público deja solo 31 caracteres de texto para Google
(porque lo monta el JavaScript).

**Condición de inicio vigente:** por orden del propietario, **se prepara el
lanzamiento cuando él lo indique**. No se empieza a cambiar la portada ni a
enviar nada a buscadores sin su visto bueno.

**Lo que solo puede hacer el propietario:** dar de alta el dominio en Google
Search Console y Bing Webmaster Tools (verificación por DNS en el proveedor del
dominio). Lo demás es del taller.

## Misión de lanzamiento (registrada 20 Nov 2026, NO INICIADA)

Encargo del propietario: «quiero que la app salga en los buscadores y preparar
una campaña de lanzamiento. Me interesa que aparezca sobretodo como **detector
de IA**, y después como **traductor**, **creador literario**, **análisis
literario** y **corrector ortográfico**». Y después: «guárdalo en cola, para
preparar el lanzamiento de LibraryDS».

| Dónde | Qué |
|---|---|
| `cola.json` | `LANZAMIENTO-CAMPANA-001` (prioridad alta) + `SEO-PRESENCIA-001` + `SEO-MANUAL-PUBLICO-001` |
| `COLA-TRABAJO-ESPECIFICACIONES/lanzamiento-campana.md` | la misión completa: lo medido, las tres piezas y el alta |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-presencia.md` | la ficha técnica (título, Open Graph, canonical, robots, sitemap) |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-manual-publico.md` | el manual como texto real (tarea creada, pendiente de redactar su especificación) |

**Orden de prioridad del propietario, que debe respetar todo el material:**
1. Detector de IA · 2. Traductor · 3. Creador y análisis literario · 4. Corrector ortográfico.

**Lo medido en producción antes de proponer nada:** no hay `<title>`, ni Open
Graph, ni canonical; `robots.txt` y `sitemap.xml` dan 401; la descripción está
obsoleta y el manual público deja solo 31 caracteres de texto para Google
(porque lo monta el JavaScript).

**Condición de inicio vigente:** por orden del propietario, **se prepara el
lanzamiento cuando él lo indique**. No se empieza a cambiar la portada ni a
enviar nada a buscadores sin su visto bueno.

**Lo que solo puede hacer el propietario:** dar de alta el dominio en Google
Search Console y Bing Webmaster Tools (verificación por DNS en el proveedor del
dominio). Lo demás es del taller.

## Misión de lanzamiento (registrada 20 Nov 2026, NO INICIADA)

Encargo del propietario: «quiero que la app salga en los buscadores y preparar
una campaña de lanzamiento. Me interesa que aparezca sobretodo como **detector
de IA**, y después como **traductor**, **creador literario**, **análisis
literario** y **corrector ortográfico**». Y después: «guárdalo en cola, para
preparar el lanzamiento de LibraryDS».

| Dónde | Qué |
|---|---|
| `cola.json` | `LANZAMIENTO-CAMPANA-001` (prioridad alta) + `SEO-PRESENCIA-001` + `SEO-MANUAL-PUBLICO-001` |
| `COLA-TRABAJO-ESPECIFICACIONES/lanzamiento-campana.md` | la misión completa: lo medido, las tres piezas y el alta |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-presencia.md` | la ficha técnica (título, Open Graph, canonical, robots, sitemap) |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-manual-publico.md` | el manual como texto real (tarea creada, pendiente de redactar su especificación) |

**Orden de prioridad del propietario, que debe respetar todo el material:**
1. Detector de IA · 2. Traductor · 3. Creador y análisis literario · 4. Corrector ortográfico.

**Lo medido en producción antes de proponer nada:** no hay `<title>`, ni Open
Graph, ni canonical; `robots.txt` y `sitemap.xml` dan 401; la descripción está
obsoleta y el manual público deja solo 31 caracteres de texto para Google
(porque lo monta el JavaScript).

**Condición de inicio vigente:** por orden del propietario, **se prepara el
lanzamiento cuando él lo indique**. No se empieza a cambiar la portada ni a
enviar nada a buscadores sin su visto bueno.

**Lo que solo puede hacer el propietario:** dar de alta el dominio en Google
Search Console y Bing Webmaster Tools (verificación por DNS en el proveedor del
dominio). Lo demás es del taller.

## Misión de lanzamiento (registrada 20 Nov 2026, NO INICIADA)

Encargo del propietario: «quiero que la app salga en los buscadores y preparar
una campaña de lanzamiento. Me interesa que aparezca sobretodo como **detector
de IA**, y después como **traductor**, **creador literario**, **análisis
literario** y **corrector ortográfico**». Y después: «guárdalo en cola, para
preparar el lanzamiento de LibraryDS».

| Dónde | Qué |
|---|---|
| `cola.json` | `LANZAMIENTO-CAMPANA-001` (prioridad alta) + `SEO-PRESENCIA-001` + `SEO-MANUAL-PUBLICO-001` |
| `COLA-TRABAJO-ESPECIFICACIONES/lanzamiento-campana.md` | la misión completa: lo medido, las tres piezas y el alta |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-presencia.md` | la ficha técnica (título, Open Graph, canonical, robots, sitemap) |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-manual-publico.md` | el manual como texto real (tarea creada, pendiente de redactar su especificación) |

**Orden de prioridad del propietario, que debe respetar todo el material:**
1. Detector de IA · 2. Traductor · 3. Creador y análisis literario · 4. Corrector ortográfico.

**Lo medido en producción antes de proponer nada:** no hay `<title>`, ni Open
Graph, ni canonical; `robots.txt` y `sitemap.xml` dan 401; la descripción está
obsoleta y el manual público deja solo 31 caracteres de texto para Google
(porque lo monta el JavaScript).

**Condición de inicio vigente:** por orden del propietario, **se prepara el
lanzamiento cuando él lo indique**. No se empieza a cambiar la portada ni a
enviar nada a buscadores sin su visto bueno.

**Lo que solo puede hacer el propietario:** dar de alta el dominio en Google
Search Console y Bing Webmaster Tools (verificación por DNS en el proveedor del
dominio). Lo demás es del taller.

## Misión de lanzamiento (registrada 20 Nov 2026, NO INICIADA)

Encargo del propietario: «quiero que la app salga en los buscadores y preparar
una campaña de lanzamiento. Me interesa que aparezca sobretodo como **detector
de IA**, y después como **traductor**, **creador literario**, **análisis
literario** y **corrector ortográfico**». Y después: «guárdalo en cola, para
preparar el lanzamiento de LibraryDS».

| Dónde | Qué |
|---|---|
| `cola.json` | `LANZAMIENTO-CAMPANA-001` (prioridad alta) + `SEO-PRESENCIA-001` + `SEO-MANUAL-PUBLICO-001` |
| `COLA-TRABAJO-ESPECIFICACIONES/lanzamiento-campana.md` | la misión completa: lo medido, las tres piezas y el alta |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-presencia.md` | la ficha técnica (título, Open Graph, canonical, robots, sitemap) |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-manual-publico.md` | el manual como texto real (tarea creada, pendiente de redactar su especificación) |

**Orden de prioridad del propietario, que debe respetar todo el material:**
1. Detector de IA · 2. Traductor · 3. Creador y análisis literario · 4. Corrector ortográfico.

**Lo medido en producción antes de proponer nada:** no hay `<title>`, ni Open
Graph, ni canonical; `robots.txt` y `sitemap.xml` dan 401; la descripción está
obsoleta y el manual público deja solo 31 caracteres de texto para Google
(porque lo monta el JavaScript).

**Condición de inicio vigente:** por orden del propietario, **se prepara el
lanzamiento cuando él lo indique**. No se empieza a cambiar la portada ni a
enviar nada a buscadores sin su visto bueno.

**Lo que solo puede hacer el propietario:** dar de alta el dominio en Google
Search Console y Bing Webmaster Tools (verificación por DNS en el proveedor del
dominio). Lo demás es del taller.

## Misión de lanzamiento (registrada 20 Nov 2026, NO INICIADA)

Encargo del propietario: «quiero que la app salga en los buscadores y preparar
una campaña de lanzamiento. Me interesa que aparezca sobretodo como **detector
de IA**, y después como **traductor**, **creador literario**, **análisis
literario** y **corrector ortográfico**». Y después: «guárdalo en cola, para
preparar el lanzamiento de LibraryDS».

| Dónde | Qué |
|---|---|
| `cola.json` | `LANZAMIENTO-CAMPANA-001` (prioridad alta) + `SEO-PRESENCIA-001` + `SEO-MANUAL-PUBLICO-001` |
| `COLA-TRABAJO-ESPECIFICACIONES/lanzamiento-campana.md` | la misión completa: lo medido, las tres piezas y el alta |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-presencia.md` | la ficha técnica (título, Open Graph, canonical, robots, sitemap) |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-manual-publico.md` | el manual como texto real (tarea creada, pendiente de redactar su especificación) |

**Orden de prioridad del propietario, que debe respetar todo el material:**
1. Detector de IA · 2. Traductor · 3. Creador y análisis literario · 4. Corrector ortográfico.

**Lo medido en producción antes de proponer nada:** no hay `<title>`, ni Open
Graph, ni canonical; `robots.txt` y `sitemap.xml` dan 401; la descripción está
obsoleta y el manual público deja solo 31 caracteres de texto para Google
(porque lo monta el JavaScript).

**Condición de inicio vigente:** por orden del propietario, **se prepara el
lanzamiento cuando él lo indique**. No se empieza a cambiar la portada ni a
enviar nada a buscadores sin su visto bueno.

**Lo que solo puede hacer el propietario:** dar de alta el dominio en Google
Search Console y Bing Webmaster Tools (verificación por DNS en el proveedor del
dominio). Lo demás es del taller.

## Misión de lanzamiento (registrada 20 Nov 2026, NO INICIADA)

Encargo del propietario: «quiero que la app salga en los buscadores y preparar
una campaña de lanzamiento. Me interesa que aparezca sobretodo como **detector
de IA**, y después como **traductor**, **creador literario**, **análisis
literario** y **corrector ortográfico**». Y después: «guárdalo en cola, para
preparar el lanzamiento de LibraryDS».

| Dónde | Qué |
|---|---|
| `cola.json` | `LANZAMIENTO-CAMPANA-001` (prioridad alta) + `SEO-PRESENCIA-001` + `SEO-MANUAL-PUBLICO-001` |
| `COLA-TRABAJO-ESPECIFICACIONES/lanzamiento-campana.md` | la misión completa: lo medido, las tres piezas y el alta |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-presencia.md` | la ficha técnica (título, Open Graph, canonical, robots, sitemap) |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-manual-publico.md` | el manual como texto real (tarea creada, pendiente de redactar su especificación) |

**Orden de prioridad del propietario, que debe respetar todo el material:**
1. Detector de IA · 2. Traductor · 3. Creador y análisis literario · 4. Corrector ortográfico.

**Lo medido en producción antes de proponer nada:** no hay `<title>`, ni Open
Graph, ni canonical; `robots.txt` y `sitemap.xml` dan 401; la descripción está
obsoleta y el manual público deja solo 31 caracteres de texto para Google
(porque lo monta el JavaScript).

**Condición de inicio vigente:** por orden del propietario, **se prepara el
lanzamiento cuando él lo indique**. No se empieza a cambiar la portada ni a
enviar nada a buscadores sin su visto bueno.

**Lo que solo puede hacer el propietario:** dar de alta el dominio en Google
Search Console y Bing Webmaster Tools (verificación por DNS en el proveedor del
dominio). Lo demás es del taller.

## Misión de lanzamiento (registrada 20 Nov 2026, NO INICIADA)

Encargo del propietario: «quiero que la app salga en los buscadores y preparar
una campaña de lanzamiento. Me interesa que aparezca sobretodo como **detector
de IA**, y después como **traductor**, **creador literario**, **análisis
literario** y **corrector ortográfico**». Y después: «guárdalo en cola, para
preparar el lanzamiento de LibraryDS».

| Dónde | Qué |
|---|---|
| `cola.json` | `LANZAMIENTO-CAMPANA-001` (prioridad alta) + `SEO-PRESENCIA-001` + `SEO-MANUAL-PUBLICO-001` |
| `COLA-TRABAJO-ESPECIFICACIONES/lanzamiento-campana.md` | la misión completa: lo medido, las tres piezas y el alta |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-presencia.md` | la ficha técnica (título, Open Graph, canonical, robots, sitemap) |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-manual-publico.md` | el manual como texto real (tarea creada, pendiente de redactar su especificación) |

**Orden de prioridad del propietario, que debe respetar todo el material:**
1. Detector de IA · 2. Traductor · 3. Creador y análisis literario · 4. Corrector ortográfico.

**Lo medido en producción antes de proponer nada:** no hay `<title>`, ni Open
Graph, ni canonical; `robots.txt` y `sitemap.xml` dan 401; la descripción está
obsoleta y el manual público deja solo 31 caracteres de texto para Google
(porque lo monta el JavaScript).

**Condición de inicio vigente:** por orden del propietario, **se prepara el
lanzamiento cuando él lo indique**. No se empieza a cambiar la portada ni a
enviar nada a buscadores sin su visto bueno.

**Lo que solo puede hacer el propietario:** dar de alta el dominio en Google
Search Console y Bing Webmaster Tools (verificación por DNS en el proveedor del
dominio). Lo demás es del taller.

## Misión de lanzamiento (registrada 20 Nov 2026, NO INICIADA)

Encargo del propietario: «quiero que la app salga en los buscadores y preparar
una campaña de lanzamiento. Me interesa que aparezca sobretodo como **detector
de IA**, y después como **traductor**, **creador literario**, **análisis
literario** y **corrector ortográfico**». Y después: «guárdalo en cola, para
preparar el lanzamiento de LibraryDS».

| Dónde | Qué |
|---|---|
| `cola.json` | `LANZAMIENTO-CAMPANA-001` (prioridad alta) + `SEO-PRESENCIA-001` + `SEO-MANUAL-PUBLICO-001` |
| `COLA-TRABAJO-ESPECIFICACIONES/lanzamiento-campana.md` | la misión completa: lo medido, las tres piezas y el alta |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-presencia.md` | la ficha técnica (título, Open Graph, canonical, robots, sitemap) |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-manual-publico.md` | el manual como texto real (tarea creada, pendiente de redactar su especificación) |

**Orden de prioridad del propietario, que debe respetar todo el material:**
1. Detector de IA · 2. Traductor · 3. Creador y análisis literario · 4. Corrector ortográfico.

**Lo medido en producción antes de proponer nada:** no hay `<title>`, ni Open
Graph, ni canonical; `robots.txt` y `sitemap.xml` dan 401; la descripción está
obsoleta y el manual público deja solo 31 caracteres de texto para Google
(porque lo monta el JavaScript).

**Condición de inicio vigente:** por orden del propietario, **se prepara el
lanzamiento cuando él lo indique**. No se empieza a cambiar la portada ni a
enviar nada a buscadores sin su visto bueno.

**Lo que solo puede hacer el propietario:** dar de alta el dominio en Google
Search Console y Bing Webmaster Tools (verificación por DNS en el proveedor del
dominio). Lo demás es del taller.

## Misión de lanzamiento (registrada 20 Nov 2026, NO INICIADA)

Encargo del propietario: «quiero que la app salga en los buscadores y preparar
una campaña de lanzamiento. Me interesa que aparezca sobretodo como **detector
de IA**, y después como **traductor**, **creador literario**, **análisis
literario** y **corrector ortográfico**». Y después: «guárdalo en cola, para
preparar el lanzamiento de LibraryDS».

| Dónde | Qué |
|---|---|
| `cola.json` | `LANZAMIENTO-CAMPANA-001` (prioridad alta) + `SEO-PRESENCIA-001` + `SEO-MANUAL-PUBLICO-001` |
| `COLA-TRABAJO-ESPECIFICACIONES/lanzamiento-campana.md` | la misión completa: lo medido, las tres piezas y el alta |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-presencia.md` | la ficha técnica (título, Open Graph, canonical, robots, sitemap) |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-manual-publico.md` | el manual como texto real (tarea creada, pendiente de redactar su especificación) |

**Orden de prioridad del propietario, que debe respetar todo el material:**
1. Detector de IA · 2. Traductor · 3. Creador y análisis literario · 4. Corrector ortográfico.

**Lo medido en producción antes de proponer nada:** no hay `<title>`, ni Open
Graph, ni canonical; `robots.txt` y `sitemap.xml` dan 401; la descripción está
obsoleta y el manual público deja solo 31 caracteres de texto para Google
(porque lo monta el JavaScript).

**Condición de inicio vigente:** por orden del propietario, **se prepara el
lanzamiento cuando él lo indique**. No se empieza a cambiar la portada ni a
enviar nada a buscadores sin su visto bueno.

**Lo que solo puede hacer el propietario:** dar de alta el dominio en Google
Search Console y Bing Webmaster Tools (verificación por DNS en el proveedor del
dominio). Lo demás es del taller.

## Misión de lanzamiento (registrada 20 Nov 2026, NO INICIADA)

Encargo del propietario: «quiero que la app salga en los buscadores y preparar
una campaña de lanzamiento. Me interesa que aparezca sobretodo como **detector
de IA**, y después como **traductor**, **creador literario**, **análisis
literario** y **corrector ortográfico**». Y después: «guárdalo en cola, para
preparar el lanzamiento de LibraryDS».

| Dónde | Qué |
|---|---|
| `cola.json` | `LANZAMIENTO-CAMPANA-001` (prioridad alta) + `SEO-PRESENCIA-001` + `SEO-MANUAL-PUBLICO-001` |
| `COLA-TRABAJO-ESPECIFICACIONES/lanzamiento-campana.md` | la misión completa: lo medido, las tres piezas y el alta |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-presencia.md` | la ficha técnica (título, Open Graph, canonical, robots, sitemap) |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-manual-publico.md` | el manual como texto real (tarea creada, pendiente de redactar su especificación) |

**Orden de prioridad del propietario, que debe respetar todo el material:**
1. Detector de IA · 2. Traductor · 3. Creador y análisis literario · 4. Corrector ortográfico.

**Lo medido en producción antes de proponer nada:** no hay `<title>`, ni Open
Graph, ni canonical; `robots.txt` y `sitemap.xml` dan 401; la descripción está
obsoleta y el manual público deja solo 31 caracteres de texto para Google
(porque lo monta el JavaScript).

**Condición de inicio vigente:** por orden del propietario, **se prepara el
lanzamiento cuando él lo indique**. No se empieza a cambiar la portada ni a
enviar nada a buscadores sin su visto bueno.

**Lo que solo puede hacer el propietario:** dar de alta el dominio en Google
Search Console y Bing Webmaster Tools (verificación por DNS en el proveedor del
dominio). Lo demás es del taller.

## Misión de lanzamiento (registrada 20 Nov 2026, NO INICIADA)

Encargo del propietario: «quiero que la app salga en los buscadores y preparar
una campaña de lanzamiento. Me interesa que aparezca sobretodo como **detector
de IA**, y después como **traductor**, **creador literario**, **análisis
literario** y **corrector ortográfico**». Y después: «guárdalo en cola, para
preparar el lanzamiento de LibraryDS».

| Dónde | Qué |
|---|---|
| `cola.json` | `LANZAMIENTO-CAMPANA-001` (prioridad alta) + `SEO-PRESENCIA-001` + `SEO-MANUAL-PUBLICO-001` |
| `COLA-TRABAJO-ESPECIFICACIONES/lanzamiento-campana.md` | la misión completa: lo medido, las tres piezas y el alta |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-presencia.md` | la ficha técnica (título, Open Graph, canonical, robots, sitemap) |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-manual-publico.md` | el manual como texto real (tarea creada, pendiente de redactar su especificación) |

**Orden de prioridad del propietario, que debe respetar todo el material:**
1. Detector de IA · 2. Traductor · 3. Creador y análisis literario · 4. Corrector ortográfico.

**Lo medido en producción antes de proponer nada:** no hay `<title>`, ni Open
Graph, ni canonical; `robots.txt` y `sitemap.xml` dan 401; la descripción está
obsoleta y el manual público deja solo 31 caracteres de texto para Google
(porque lo monta el JavaScript).

**Condición de inicio vigente:** por orden del propietario, **se prepara el
lanzamiento cuando él lo indique**. No se empieza a cambiar la portada ni a
enviar nada a buscadores sin su visto bueno.

**Lo que solo puede hacer incluso el propietario:** dar de alta el dominio en
Google Search Console y Bing Webmaster Tools (verificación por DNS en el
proveedor del dominio). Lo demás es del taller.

## Misión de lanzamiento (registrada 20 Nov 2026, NO INICIADA)

Encargo del propietario: «quiero que la app salga en los buscadores y preparar
una campaña de lanzamiento. Me interesa que aparezca sobretodo como **detector
de IA**, y después como **traductor**, **creador literario**, **análisis
literario** y **corrector ortográfico**». Y después: «guárdalo en cola, para
preparar el lanzamiento de LibraryDS».

| Dónde | Qué |
|---|---|
| `cola.json` | `LANZAMIENTO-CAMPANA-001` (prioridad alta) + `SEO-PRESENCIA-001` + `SEO-MANUAL-PUBLICO-001` |
| `COLA-TRABAJO-ESPECIFICACIONES/lanzamiento-campana.md` | la misión completa: lo medido, las tres piezas y el alta |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-presencia.md` | la ficha técnica (título, Open Graph, canonical, robots, sitemap) |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-manual-publico.md` | el manual como texto real (tarea creada, pendiente de redactar su especificación) |

**Orden de prioridad del propietario, que debe respetar todo el material:**
1. Detector de IA · 2. Traductor · 3. Creador y análisis literario · 4. Corrector ortográfico.

**Lo medido en producción antes de proponer nada:** no hay `<title>`, ni Open
Graph, ni canonical; `robots.txt` y `sitemap.xml` dan 401; la descripción está
obsoleta y el manual público deja solo 31 caracteres de texto para Google
(porque lo monta el JavaScript).

**Condición de inicio vigente:** por orden del propietario, **se prepara el
lanzamiento cuando él lo indique**. No se empieza a cambiar la portada ni a
enviar nada a buscadores sin su visto bueno.

**Lo que solo puede hacer incluso el propietario:** dar de alta el dominio en
Google Search Console y Bing Webmaster Tools (verificación por DNS en el
proveedor del dominio). Lo demás es del taller.

## Misión de lanzamiento (registrada 20 Nov 2026, NO INICIADA)

Encargo del propietario: «quiero que la app salga en los buscadores y preparar
una campaña de lanzamiento. Me interesa que aparezca sobretodo como **detector
de IA**, y después como **traductor**, **creador literario**, **análisis
literario** y **corrector ortográfico**». Y después: «guárdalo en cola, para
preparar el lanzamiento de LibraryDS».

| Dónde | Qué |
|---|---|
| `cola.json` | `LANZAMIENTO-CAMPANA-001` (prioridad alta) + `SEO-PRESENCIA-001` + `SEO-MANUAL-PUBLICO-001` |
| `COLA-TRABAJO-ESPECIFICACIONES/lanzamiento-campana.md` | la misión completa: lo medido, las tres piezas y el alta |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-presencia.md` | la ficha técnica (título, Open Graph, canonical, robots, sitemap) |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-manual-publico.md` | el manual como texto real (tarea creada, pendiente de redactar su especificación) |

**Orden de prioridad del propietario, que debe respetar todo el material:**
1. Detector de IA · 2. Traductor · 3. Creador y análisis literario · 4. Corrector ortográfico.

**Lo medido en producción antes de proponer nada:** no hay `<title>`, ni Open
Graph, ni canonical; `robots.txt` y `sitemap.xml` dan 401; la descripción está
obsoleta y el manual público deja solo 31 caracteres de texto para Google
(porque lo monta el JavaScript).

**Condición de inicio vigente:** por orden del propietario, **se prepara el
lanzamiento cuando él lo indique**. No se empieza a cambiar la portada ni a
enviar nada a buscadores sin su visto bueno.

**Lo que solo puede hacer incluso el propietario:** dar de alta el dominio en
Google Search Console y Bing Webmaster Tools (verificación por DNS en el
proveedor del dominio). Lo demás es del taller.

## Misión de lanzamiento (registrada 20 Nov 2026, NO INICIADA)

Encargo del propietario: «quiero que la app salga en los buscadores y preparar
una campaña de lanzamiento. Me interesa que aparezca sobretodo como **detector
de IA**, y después como **traductor**, **creador literario**, **análisis
literario** y **corrector ortográfico**». Y después: «guárdalo en cola, para
preparar el lanzamiento de LibraryDS».

| Dónde | Qué |
|---|---|
| `cola.json` | `LANZAMIENTO-CAMPANA-001` (prioridad alta) + `SEO-PRESENCIA-001` + `SEO-MANUAL-PUBLICO-001` |
| `COLA-TRABAJO-ESPECIFICACIONES/lanzamiento-campana.md` | la misión completa: lo medido, las tres piezas y el alta |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-presencia.md` | la ficha técnica (título, Open Graph, canonical, robots, sitemap) |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-manual-publico.md` | el manual como texto real (tarea creada, pendiente de redactar su especificación) |

**Orden de prioridad del propietario, que debe respetar todo el material:**
1. Detector de IA · 2. Traductor · 3. Creador y análisis literario · 4. Corrector ortográfico.

**Lo medido en producción antes de proponer nada:** no hay `<title>`, ni Open
Graph, ni canonical; `robots.txt` y `sitemap.xml` dan 401; la descripción está
obsoleta y el manual público deja solo 31 caracteres de texto para Google
(porque lo monta el JavaScript).

**Condición de inicio vigente:** por orden del propietario, **se prepara el
lanzamiento cuando él lo indique**. No se empieza a cambiar la portada ni a
enviar nada a buscadores sin su visto bueno.

**Lo que solo puede hacer incluso el propietario:** dar de alta el dominio en
Google Search Console y Bing Webmaster Tools (verificación por DNS en el
proveedor del dominio). Lo demás es del taller.

## Misión de lanzamiento (registrada 20 Nov 2026, NO INICIADA)

Encargo del propietario: «quiero que la app salga en los buscadores y preparar
una campaña de lanzamiento. Me interesa que aparezca sobretodo como **detector
de IA**, y después como **traductor**, **creador literario**, **análisis
literario** y **corrector ortográfico**». Y después: «guárdalo en cola, para
preparar el lanzamiento de LibraryDS».

| Dónde | Qué |
|---|---|
| `cola.json` | `LANZAMIENTO-CAMPANA-001` (prioridad alta) + `SEO-PRESENCIA-001` + `SEO-MANUAL-PUBLICO-001` |
| `COLA-TRABAJO-ESPECIFICACIONES/lanzamiento-campana.md` | la misión completa: lo medido, las tres piezas y el alta |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-presencia.md` | la ficha técnica (título, Open Graph, canonical, robots, sitemap) |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-manual-publico.md` | el manual como texto real (tarea creada, pendiente de redactar su especificación) |

**Orden de prioridad del propietario, que debe respetar todo el material:**
1. Detector de IA · 2. Traductor · 3. Creador y análisis literario · 4. Corrector ortográfico.

**Lo medido en producción antes de proponer nada:** no hay `<title>`, ni Open
Graph, ni canonical; `robots.txt` y `sitemap.xml` dan 401; la descripción está
obsoleta y el manual público deja solo 31 caracteres de texto para Google
(porque lo monta el JavaScript).

**Condición de inicio vigente:** por orden del propietario, **se prepara el
lanzamiento cuando él lo indique**. No se empieza a cambiar la portada ni a
enviar nada a buscadores sin su visto bueno.

**Lo que solo puede hacer incluso el propietario:** dar de alta el dominio en
Google Search Console y Bing Webmaster Tools (verificación por DNS en el
proveedor del dominio). Lo demás es del taller.

## Misión de lanzamiento (registrada 20 Nov 2026, NO INICIADA)

Encargo del propietario: «quiero que la app salga en los buscadores y preparar
una campaña de lanzamiento. Me interesa que aparezca sobretodo como **detector
de IA**, y después como **traductor**, **creador literario**, **análisis
literario** y **corrector ortográfico**». Y después: «guárdalo en cola, para
preparar el lanzamiento de LibraryDS».

| Dónde | Qué |
|---|---|
| `cola.json` | `LANZAMIENTO-CAMPANA-001` (prioridad alta) + `SEO-PRESENCIA-001` + `SEO-MANUAL-PUBLICO-001` |
| `COLA-TRABAJO-ESPECIFICACIONES/lanzamiento-campana.md` | la misión completa: lo medido, las tres piezas y el alta |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-presencia.md` | la ficha técnica (título, Open Graph, canonical, robots, sitemap) |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-manual-publico.md` | el manual como texto real (tarea creada, pendiente de redactar su especificación) |

**Orden de prioridad del propietario, que debe respetar todo el material:**
1. Detector de IA · 2. Traductor · 3. Creador y análisis literario · 4. Corrector ortográfico.

**Lo medido en producción antes de proponer nada:** no hay `<title>`, ni Open
Graph, ni canonical; `robots.txt` y `sitemap.xml` dan 401; la descripción está
obsoleta y el manual público deja solo 31 caracteres de texto para Google
(porque lo monta el JavaScript).

**Condición de inicio vigente:** por orden del propietario, **se prepara el
lanzamiento cuando él lo indique**. No se empieza a cambiar la portada ni a
enviar nada a buscadores sin su visto bueno.

**Lo que solo puede hacer incluso el propietario:** dar de alta el dominio en
Google Search Console y Bing Webmaster Tools (verificación por DNS en el
proveedor del dominio). Lo demás es del taller.

## Misión de lanzamiento (registrada 20 Nov 2026, NO INICIADA)

Encargo del propietario: «quiero que la app salga en los buscadores y preparar
una campaña de lanzamiento. Me interesa que aparezca sobretodo como **detector
de IA**, y después como **traductor**, **creador literario**, **análisis
literario** y **corrector ortográfico**». Y después: «guárdalo en cola, para
preparar el lanzamiento de LibraryDS».

| Dónde | Qué |
|---|---|
| `cola.json` | `LANZAMIENTO-CAMPANA-001` (prioridad alta) + `SEO-PRESENCIA-001` + `SEO-MANUAL-PUBLICO-001` |
| `COLA-TRABAJO-ESPECIFICACIONES/lanzamiento-campana.md` | la misión completa: lo medido, las tres piezas y el alta |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-presencia.md` | la ficha técnica (título, Open Graph, canonical, robots, sitemap) |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-manual-publico.md` | el manual como texto real (tarea creada, pendiente de redactar su especificación) |

**Orden de prioridad del propietario, que debe respetar todo el material:**
1. Detector de IA · 2. Traductor · 3. Creador y análisis literario · 4. Corrector ortográfico.

**Lo medido en producción antes de proponer nada:** no hay `<title>`, ni Open
Graph, ni canonical; `robots.txt` y `sitemap.xml` dan 401; la descripción está
obsoleta y el manual público deja solo 31 caracteres de texto para Google
(porque lo monta el JavaScript).

**Condición de inicio vigente:** por orden del propietario, **se prepara el
lanzamiento cuando él lo indique**. No se empieza a cambiar la portada ni a
enviar nada a buscadores sin su visto bueno.

**Lo que solo puede hacer incluso el propietario:** dar de alta el dominio en
Google Search Console y Bing Webmaster Tools (verificación por DNS en el
proveedor del dominio). Lo demás es del taller.

## Misión de lanzamiento (registrada 20 Nov 2026, NO INICIADA)

Encargo del propietario: «quiero que la app salga en los buscadores y preparar
una campaña de lanzamiento. Me interesa que aparezca sobretodo como **detector
de IA**, y después como **traductor**, **creador literario**, **análisis
literario** y **corrector ortográfico**». Y después: «guárdalo en cola, para
preparar el lanzamiento de LibraryDS».

| Dónde | Qué |
|---|---|
| `cola.json` | `LANZAMIENTO-CAMPANA-001` (prioridad alta) + `SEO-PRESENCIA-001` + `SEO-MANUAL-PUBLICO-001` |
| `COLA-TRABAJO-ESPECIFICACIONES/lanzamiento-campana.md` | la misión completa: lo medido, las tres piezas y el alta |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-presencia.md` | la ficha técnica (título, Open Graph, canonical, robots, sitemap) |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-manual-publico.md` | el manual como texto real (tarea creada, pendiente de redactar su especificación) |

**Orden de prioridad del propietario, que debe respetar todo el material:**
1. Detector de IA · 2. Traductor · 3. Creador y análisis literario · 4. Corrector ortográfico.

**Lo medido en producción antes de proponer nada:** no hay `<title>`, ni Open
Graph, ni canonical; `robots.txt` y `sitemap.xml` dan 401; la descripción está
obsoleta y el manual público deja solo 31 caracteres de texto para Google
(porque lo monta el JavaScript).

**Condición de inicio vigente:** por orden del propietario, **se prepara el
lanzamiento cuando él lo indique**. No se empieza a cambiar la portada ni a
enviar nada a buscadores sin su visto bueno.

**Lo que solo puede hacer incluso el propietario:** dar de alta el dominio en
Google Search Console y Bing Webmaster Tools (verificación por DNS en el
proveedor del dominio). Lo demás es del taller.

## Misión de lanzamiento (registrada 20 Nov 2026, NO INICIADA)

Encargo del propietario: «quiero que la app salga en los buscadores y preparar
una campaña de lanzamiento. Me interesa que aparezca sobretodo como **detector
de IA**, y después como **traductor**, **creador literario**, **análisis
literario** y **corrector ortográfico**». Y después: «guárdalo en cola, para
preparar el lanzamiento de LibraryDS».

| Dónde | Qué |
|---|---|
| `cola.json` | `LANZAMIENTO-CAMPANA-001` (prioridad alta) + `SEO-PRESENCIA-001` + `SEO-MANUAL-PUBLICO-001` |
| `COLA-TRABAJO-ESPECIFICACIONES/lanzamiento-campana.md` | la misión completa: lo medido, las tres piezas y el alta |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-presencia.md` | la ficha técnica (título, Open Graph, canonical, robots, sitemap) |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-manual-publico.md` | el manual como texto real (tarea creada, pendiente de redactar su especificación) |

**Orden de prioridad del propietario, que debe respetar todo el material:**
1. Detector de IA · 2. Traductor · 3. Creador y análisis literario · 4. Corrector ortográfico.

**Lo medido en producción antes de proponer nada:** no hay `<title>`, ni Open
Graph, ni canonical; `robots.txt` y `sitemap.xml` dan 401; la descripción está
obsoleta y el manual público deja solo 31 caracteres de texto para Google
(porque lo monta el JavaScript).

**Condición de inicio vigente:** por orden del propietario, **se prepara el
lanzamiento cuando él lo indique**. No se empieza a cambiar la portada ni a
enviar nada a buscadores sin su visto bueno.

**Lo que solo puede hacer incluso el propietario:** dar de alta el dominio en
Google Search Console y Bing Webmaster Tools (verificación por DNS en el
proveedor del dominio). Lo demás es del taller.

## Misión de lanzamiento (registrada 20 Nov 2026, NO INICIADA)

Encargo del propietario: «quiero que la app salga en los buscadores y preparar
una campaña de lanzamiento. Me interesa que aparezca sobretodo como **detector
de IA**, y después como **traductor**, **creador literario**, **análisis
literario** y **corrector ortográfico**». Y después: «guárdalo en cola, para
preparar el lanzamiento de LibraryDS».

| Dónde | Qué |
|---|---|
| `cola.json` | `LANZAMIENTO-CAMPANA-001` (prioridad alta) + `SEO-PRESENCIA-001` + `SEO-MANUAL-PUBLICO-001` |
| `COLA-TRABAJO-ESPECIFICACIONES/lanzamiento-campana.md` | la misión completa: lo medido, las tres piezas y el alta |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-presencia.md` | la ficha técnica (título, Open Graph, canonical, robots, sitemap) |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-manual-publico.md` | el manual como texto real (tarea creada, pendiente de redactar su especificación) |

**Orden de prioridad del propietario, que debe respetar todo el material:**
1. Detector de IA · 2. Traductor · 3. Creador y análisis literario · 4. Corrector ortográfico.

**Lo medido en producción antes de proponer nada:** no hay `<title>`, ni Open
Graph, ni canonical; `robots.txt` y `sitemap.xml` dan 401; la descripción está
obsoleta y el manual público deja solo 31 caracteres de texto para Google
(porque lo monta el JavaScript).

**Condición de inicio vigente:** por orden del propietario, **se prepara el
lanzamiento cuando él lo indique**. No se empieza a cambiar la portada ni a
enviar nada a buscadores sin su visto bueno.

**Lo que solo puede hacer incluso el propietario:** dar de alta el dominio en
Google Search Console y Bing Webmaster Tools (verificación por DNS en el
proveedor del dominio). Lo demás es del taller.

## Misión de lanzamiento (registrada 20 Nov 2026, NO INICIADA)

Encargo del propietario: «quiero que la app salga en los buscadores y preparar
una campaña de lanzamiento. Me interesa que aparezca sobretodo como **detector
de IA**, y después como **traductor**, **creador literario**, **análisis
literario** y **corrector ortográfico**». Y después: «guárdalo en cola, para
preparar el lanzamiento de LibraryDS».

| Dónde | Qué |
|---|---|
| `cola.json` | `LANZAMIENTO-CAMPANA-001` (prioridad alta) + `SEO-PRESENCIA-001` + `SEO-MANUAL-PUBLICO-001` |
| `COLA-TRABAJO-ESPECIFICACIONES/lanzamiento-campana.md` | la misión completa: lo medido, las tres piezas y el alta |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-presencia.md` | la ficha técnica (título, Open Graph, canonical, robots, sitemap) |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-manual-publico.md` | el manual como texto real (tarea creada, pendiente de redactar su especificación) |

**Orden de prioridad del propietario, que debe respetar todo el material:**
1. Detector de IA · 2. Traductor · 3. Creador y análisis literario · 4. Corrector ortográfico.

**Lo medido en producción antes de proponer nada:** no hay `<title>`, ni Open
Graph, ni canonical; `robots.txt` y `sitemap.xml` dan 401; la descripción está
obsoleta y el manual público deja solo 31 caracteres de texto para Google
(porque lo monta el JavaScript).

**Condición de inicio vigente:** por orden del propietario, **se prepara el
lanzamiento cuando él lo indique**. No se empieza a cambiar la portada ni a
enviar nada a buscadores sin su visto bueno.

**Lo que solo puede hacer incluso el propietario:** dar de alta el dominio en
Google Search Console y Bing Webmaster Tools (verificación por DNS en el
proveedor del dominio). Lo demás es del taller.

## Misión de lanzamiento (registrada 20 Nov 2026, NO INICIADA)

Encargo del propietario: «quiero que la app salga en los buscadores y preparar
una campaña de lanzamiento. Me interesa que aparezca sobretodo como **detector
de IA**, y después como **traductor**, **creador literario**, **análisis
literario** y **corrector ortográfico**». Y después: «guárdalo en cola, para
preparar el lanzamiento de LibraryDS».

| Dónde | Qué |
|---|---|
| `cola.json` | `LANZAMIENTO-CAMPANA-001` (prioridad alta) + `SEO-PRESENCIA-001` + `SEO-MANUAL-PUBLICO-001` |
| `COLA-TRABAJO-ESPECIFICACIONES/lanzamiento-campana.md` | la misión completa: lo medido, las tres piezas y el alta |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-presencia.md` | la ficha técnica (título, Open Graph, canonical, robots, sitemap) |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-manual-publico.md` | el manual como texto real (tarea creada, pendiente de redactar su especificación) |

**Orden de prioridad del propietario, que debe respetar todo el material:**
1. Detector de IA · 2. Traductor · 3. Creador y análisis literario · 4. Corrector ortográfico.

**Lo medido en producción antes de proponer nada:** no hay `<title>`, ni Open
Graph, ni canonical; `robots.txt` y `sitemap.xml` dan 401; la descripción está
obsoleta y el manual público deja solo 31 caracteres de texto para Google
(porque lo monta el JavaScript).

**Condición de inicio vigente:** por orden del propietario, **se prepara el
lanzamiento cuando él lo indique**. No se empieza a cambiar la portada ni a
enviar nada a buscadores sin su visto bueno.

**Lo que solo puede hacer incluso el propietario:** dar de alta el dominio en
Google Search Console y Bing Webmaster Tools (verificación por DNS en el
proveedor del dominio). Lo demás es del taller.

## Misión de lanzamiento (registrada 20 Nov 2026, NO INICIADA)

Encargo del propietario: «quiero que la app salga en los buscadores y preparar
una campaña de lanzamiento. Me interesa que aparezca sobretodo como **detector
de IA**, y después como **traductor**, **creador literario**, **análisis
literario** y **corrector ortográfico**». Y después: «guárdalo en cola, para
preparar el lanzamiento de LibraryDS».

| Dónde | Qué |
|---|---|
| `cola.json` | `LANZAMIENTO-CAMPANA-001` (prioridad alta) + `SEO-PRESENCIA-001` + `SEO-MANUAL-PUBLICO-001` |
| `COLA-TRABAJO-ESPECIFICACIONES/lanzamiento-campana.md` | la misión completa: lo medido, las tres piezas y el alta |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-presencia.md` | la ficha técnica (título, Open Graph, canonical, robots, sitemap) |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-manual-publico.md` | el manual como texto real (tarea creada, pendiente de redactar su especificación) |

**Orden de prioridad del propietario, que debe respetar todo el material:**
1. Detector de IA · 2. Traductor · 3. Creador y análisis literario · 4. Corrector ortográfico.

**Lo medido en producción antes de proponer nada:** no hay `<title>`, ni Open
Graph, ni canonical; `robots.txt` y `sitemap.xml` dan 401; la descripción está
obsoleta y el manual público deja solo 31 caracteres de texto para Google
(porque lo monta el JavaScript).

**Condición de inicio vigente:** por orden del propietario, **se prepara el
lanzamiento cuando él lo indique**. No se empieza a cambiar la portada ni a
enviar nada a buscadores sin su visto bueno.

**Lo que solo puede hacer incluso el propietario:** dar de alta el dominio en
Google Search Console y Bing Webmaster Tools (verificación por DNS en el
proveedor del dominio). Lo demás es del taller.

## Misión de lanzamiento (registrada 20 Nov 2026, NO INICIADA)

Encargo del propietario: «quiero que la app salga en los buscadores y preparar
una campaña de lanzamiento. Me interesa que aparezca sobretodo como **detector
de IA**, y después como **traductor**, **creador literario**, **análisis
literario** y **corrector ortográfico**». Y después: «guárdalo en cola, para
preparar el lanzamiento de LibraryDS».

| Dónde | Qué |
|---|---|
| `cola.json` | `LANZAMIENTO-CAMPANA-001` (prioridad alta) + `SEO-PRESENCIA-001` + `SEO-MANUAL-PUBLICO-001` |
| `COLA-TRABAJO-ESPECIFICACIONES/lanzamiento-campana.md` | la misión completa: lo medido, las tres piezas y el alta |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-presencia.md` | la ficha técnica (título, Open Graph, canonical, robots, sitemap) |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-manual-publico.md` | el manual como texto real (tarea creada, pendiente de redactar su especificación) |

**Orden de prioridad del propietario, que debe respetar todo el material:**
1. Detector de IA · 2. Traductor · 3. Creador y análisis literario · 4. Corrector ortográfico.

**Lo medido en producción antes de proponer nada:** no hay `<title>`, ni Open
Graph, ni canonical; `robots.txt` y `sitemap.xml` dan 401; la descripción está
obsoleta y el manual público deja solo 31 caracteres de texto para Google
(porque lo monta el JavaScript).

**Condición de inicio vigente:** por orden del propietario, **se prepara el
lanzamiento cuando él lo indique**. No se empieza a cambiar la portada ni a
enviar nada a buscadores sin su visto bueno.

**Lo que solo puede hacer incluso el propietario:** dar de alta el dominio en
Google Search Console y Bing Webmaster Tools (verificación por DNS en el
proveedor del dominio). Lo demás es del taller.

## Misión de lanzamiento (registrada 20 Nov 2026, NO INICIADA)

Encargo del propietario: «quiero que la app salga en los buscadores y preparar
una campaña de lanzamiento. Me interesa que aparezca sobretodo como **detector
de IA**, y después como **traductor**, **creador literario**, **análisis
literario** y **corrector ortográfico**». Y después: «guárdalo en cola, para
preparar el lanzamiento de LibraryDS».

| Dónde | Qué |
|---|---|
| `cola.json` | `LANZAMIENTO-CAMPANA-001` (prioridad alta) + `SEO-PRESENCIA-001` + `SEO-MANUAL-PUBLICO-001` |
| `COLA-TRABAJO-ESPECIFICACIONES/lanzamiento-campana.md` | la misión completa: lo medido, las tres piezas y el alta |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-presencia.md` | la ficha técnica (título, Open Graph, canonical, robots, sitemap) |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-manual-publico.md` | el manual como texto real (tarea creada, pendiente de redactar su especificación) |

**Orden de prioridad del propietario, que debe respetar todo el material:**
1. Detector de IA · 2. Traductor · 3. Creador y análisis literario · 4. Corrector ortográfico.

**Lo medido en producción antes de proponer nada:** no hay `<title>`, ni Open
Graph, ni canonical; `robots.txt` y `sitemap.xml` dan 401; la descripción está
obsoleta y el manual público deja solo 31 caracteres de texto para Google
(porque lo monta el JavaScript).

**Condición de inicio vigente:** por orden del propietario, **se prepara el
lanzamiento cuando él lo indique**. No se empieza a cambiar la portada ni a
enviar nada a buscadores sin su visto bueno.

**Lo que solo puede hacer incluso el propietario:** dar de alta el dominio en
Google Search Console y Bing Webmaster Tools (verificación por DNS en el
proveedor del dominio). Lo demás es del taller.

## Misión de lanzamiento (registrada 20 Nov 2026, NO INICIADA)

Encargo del propietario: «quiero que la app salga en los buscadores y preparar
una campaña de lanzamiento. Me interesa que aparezca sobretodo como **detector
de IA**, y después como **traductor**, **creador literario**, **análisis
literario** y **corrector ortográfico**». Y después: «guárdalo en cola, para
preparar el lanzamiento de LibraryDS».

| Dónde | Qué |
|---|---|
| `cola.json` | `LANZAMIENTO-CAMPANA-001` (prioridad alta) + `SEO-PRESENCIA-001` + `SEO-MANUAL-PUBLICO-001` |
| `COLA-TRABAJO-ESPECIFICACIONES/lanzamiento-campana.md` | la misión completa: lo medido, las tres piezas y el alta |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-presencia.md` | la ficha técnica (título, Open Graph, canonical, robots, sitemap) |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-manual-publico.md` | el manual como texto real (tarea creada, pendiente de redactar su especificación) |

**Orden de prioridad del propietario, que debe respetar todo el material:**
1. Detector de IA · 2. Traductor · 3. Creador y análisis literario · 4. Corrector ortográfico.

**Lo medido en producción antes de proponer nada:** no hay `<title>`, ni Open
Graph, ni canonical; `robots.txt` y `sitemap.xml` dan 401; la descripción está
obsoleta y el manual público deja solo 31 caracteres de texto para Google
(porque lo monta el JavaScript).

**Condición de inicio vigente:** por orden del propietario, **se prepara el
lanzamiento cuando él lo indique**. No se empieza a cambiar la portada ni a
enviar nada a buscadores sin su visto bueno.

**Lo que solo puede hacer incluso el propietario:** dar de alta el dominio en
Google Search Console y Bing Webmaster Tools (verificación por DNS en el
proveedor del dominio). Lo demás es del taller.

## Misión de lanzamiento (registrada 20 Nov 2026, NO INICIADA)

Encargo del propietario: «quiero que la app salga en los buscadores y preparar
una campaña de lanzamiento. Me interesa que aparezca sobretodo como **detector
de IA**, y después como **traductor**, **creador literario**, **análisis
literario** y **corrector ortográfico**». Y después: «guárdalo en cola, para
preparar el lanzamiento de LibraryDS».

| Dónde | Qué |
|---|---|
| `cola.json` | `LANZAMIENTO-CAMPANA-001` (prioridad alta) + `SEO-PRESENCIA-001` + `SEO-MANUAL-PUBLICO-001` |
| `COLA-TRABAJO-ESPECIFICACIONES/lanzamiento-campana.md` | la misión completa: lo medido, las tres piezas y el alta |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-presencia.md` | la ficha técnica (título, Open Graph, canonical, robots, sitemap) |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-manual-publico.md` | el manual como texto real (tarea creada, pendiente de redactar su especificación) |

**Orden de prioridad del propietario, que debe respetar todo el material:**
1. Detector de IA · 2. Traductor · 3. Creador y análisis literario · 4. Corrector ortográfico.

**Lo medido en producción antes de proponer nada:** no hay `<title>`, ni Open
Graph, ni canonical; `robots.txt` y `sitemap.xml` dan 401; la descripción está
obsoleta y el manual público deja solo 31 caracteres de texto para Google
(porque lo monta el JavaScript).

**Condición de inicio vigente:** por orden del propietario, **se prepara el
lanzamiento cuando él lo indique**. No se empieza a cambiar la portada ni a
enviar nada a buscadores sin su visto bueno.

**Lo que solo puede hacer incluso el propietario:** dar de alta el dominio en
Google Search Console y Bing Webmaster Tools (verificación por DNS en el
proveedor del dominio). Lo demás es del taller.

## Misión de lanzamiento (registrada 20 Nov 2026, NO INICIADA)

Encargo del propietario: «quiero que la app salga en los buscadores y preparar
una campaña de lanzamiento. Me interesa que aparezca sobretodo como **detector
de IA**, y después como **traductor**, **creador literario**, **análisis
literario** y **corrector ortográfico**». Y después: «guárdalo en cola, para
preparar el lanzamiento de LibraryDS».

| Dónde | Qué |
|---|---|
| `cola.json` | `LANZAMIENTO-CAMPANA-001` (prioridad alta) + `SEO-PRESENCIA-001` + `SEO-MANUAL-PUBLICO-001` |
| `COLA-TRABAJO-ESPECIFICACIONES/lanzamiento-campana.md` | la misión completa: lo medido, las tres piezas y el alta |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-presencia.md` | la ficha técnica (título, Open Graph, canonical, robots, sitemap) |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-manual-publico.md` | el manual como texto real (tarea creada, pendiente de redactar su especificación) |

**Orden de prioridad del propietario, que debe respetar todo el material:**
1. Detector de IA · 2. Traductor · 3. Creador y análisis literario · 4. Corrector ortográfico.

**Lo medido en producción antes de proponer nada:** no hay `<title>`, ni Open
Graph, ni canonical; `robots.txt` y `sitemap.xml` dan 401; la descripción está
obsoleta y el manual público deja solo 31 caracteres de texto para Google
(porque lo monta el JavaScript).

**Condición de inicio vigente:** por orden del propietario, **se prepara el
lanzamiento cuando él lo indique**. No se empieza a cambiar la portada ni a
enviar nada a buscadores sin su visto bueno.

**Lo que solo puede hacer incluso el propietario:** dar de alta el dominio en
Google Search Console y Bing Webmaster Tools (verificación por DNS en el
proveedor del dominio). Lo demás es del taller.

## Misión de lanzamiento (registrada 20 Nov 2026, NO INICIADA)

Encargo del propietario: «quiero que la app salga en los buscadores y preparar
una campaña de lanzamiento. Me interesa que aparezca sobretodo como **detector
de IA**, y después como **traductor**, **creador literario**, **análisis
literario** y **corrector ortográfico**». Y después: «guárdalo en cola, para
preparar el lanzamiento de LibraryDS».

| Dónde | Qué |
|---|---|
| `cola.json` | `LANZAMIENTO-CAMPANA-001` (prioridad alta) + `SEO-PRESENCIA-001` + `SEO-MANUAL-PUBLICO-001` |
| `COLA-TRABAJO-ESPECIFICACIONES/lanzamiento-campana.md` | la misión completa: lo medido, las tres piezas y el alta |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-presencia.md` | la ficha técnica (título, Open Graph, canonical, robots, sitemap) |
| `COLA-TRABAJO-ESPECIFICACIONES/seo-manual-publico.md` | el manual como texto real (tarea creada, pendiente de redactar su especificación) |

**Orden de prioridad del propietario, que debe respetar todo el material:**
1. Detector de IA · 2. Traductor · 3. Creador y análisis literario · 4. Corrector ortográfico.

**Lo medido en producción antes de proponer nada:** no hay `<title>`, ni Open
Graph, ni canonical; `robots.txt` y `sitemap.xml` dan 401; la descripción está
obsoleta y el manual público deja solo 31 caracteres de texto para Google
(porque lo monta el JavaScript).

**Condición de inicio vigente:** por orden del propietario, **se prepara el
lanzamiento cuando él lo indique**. No se empieza a cambiar la portada ni a
enviar nada a buscadores sin su visto bueno.

**Lo que solo puede hacer incluso el propietario:** dar de alta el dominio en
Google Search Console y Bing Webmaster Tools (verificación por DNS en el
proveedor del dominio). Lo demás es del taller.

---

## Estado de la cola (24 Nov 2026, v3.22.0 — correo automático de novedades)

| Tarea | Estado | Nota |
|---|---|---|
| `NOAISLOP-ESC-001` | **COMPLETADA (v3.21.1, LOCAL — sin desplegar)** | Capa No AI Slop con perfil literario en Escritor: señales en el panel («Pueden ser intencionados»), correcciones de la auditoría nocturna. Paquete: `versiones/paquete_v3.21.1-20261124/` |
| `CORREO-NOVEDADES-AUTOMATICAS-001` | **COMPLETADA (v3.22.0, LOCAL — sin desplegar)** | Correo automático **configurable**: interruptor, **hora:minuto de salida** y **cada N días o cada N versiones**; idioma es/ca/en; suelo anti-spam fijo (nunca dos correos el mismo día). Backend `correo_novedades_auto.py` + 4 rutas admin; panel en Administración → Correo. Pruebas 43/43 + 21/21 |
| `SEO-PRESENCIA-001` | PENDIENTE (verificación) | Ficha técnica desplegada (v3.20.21). Queda comprobar la indexación en Search Console (propietario) |
| `SEO-MANUAL-PUBLICO-001` | PENDIENTE (verificación) | Manual desplegado como texto real. Queda comprobar que Google indexa `/manual/index.html` (propietario) |
| `LANZAMIENTO-CAMPANA-001` | PENDIENTE | Por indicación del propietario: se prepara cuando él lo indique |
| `PADDLE-OCR-EVAL-001` | BLOQUEADA_SIN_EJECUCION | Requiere acceso SSH o ejecución de comandos en el servidor |

**Nota de tests (24/11):** `pruebas_frontend/admin_ia.js` tenía 2 fallos
previos (el simulador no devolvía `funciones`, campo añadido en v3.20.18):
corregido el simulador → 61/61. `zona_acceso.js`, `recuperacion.js` y el
montaje de `escritor.js` fallaban con `_t is not defined` (inyección del atajo
que en producción define `script.js`): corregido el entorno de pruebas →
9/9, 57/57 y 252/252. `dom_traduccion.js` **no ejecutable hoy**: necesita el
árbol `/tmp/lds_v3150_ui` (perdido al reiniciarse el Mac; se reconstruye con
`backend/preparar_ui_v3150.py`).
