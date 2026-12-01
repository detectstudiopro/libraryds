# Infraestructura central de IA universal — propuesta técnica (v3.18.1)

**Estado:** propuesta **documentada**, no desplegada. Redactado el 15/11/2026
porque el documento citado por el encargo (`infraestructura-central-ia-universal.md`)
**no existía** en el repositorio (discrepancia registrada en
`ESCRITOR-SEGUIMIENTO.md`, IDs 002/003). Este texto es la base para que
LibraryDS, SkateDS y los proyectos futuros compartan una sola infraestructura
sin duplicar motores ni credenciales.

**Objetivo económico: 0 € adicionales.** Todo lo propuesto se ejecuta con
biblioteca estándar de Python y recursos ya existentes; no requiere servidores,
tarjetas ni servicios nuevos.

---

## 1. Lo que YA existe (verificado el 15/11/2026)

### 1.1 DetectStudio — la infraestructura central está construida

`/Users/albertruiz/DetectStudio/core/orquestador/` (solo lectura; no se modifica):

| Componente | Fichero | API | Qué aporta |
|---|---|---|---|
| Registro de modelos | `registro.py` | `RegistroModelos.fichas()`, `.obtener(clave)`, `.registrar(ficha)` | catálogo con **13 modelos de 8 proveedores** (Cline, Gemini, Groq, LLM7, Local, Mistral, NVIDIA, Vireonix), todos con `gratuito=True` |
| Ficha de modelo | `fichas.py` | `FichaModelo`, `LimitesModelo` | capacidades, licencia, `acceso_gratuito` (permanente/trial), límites con **procedencia y fecha** |
| Política de pago | `politica.py` | `PoliticaPago.cargar/guardar` | política `SOLO_GRATUITO` por defecto y `presupuesto_maximo_diario` |
| Enrutador | `router.py` | `Router.evaluar/ordenar(solicitud)` | elige modelo por función y capacidades |
| Failover | `failover.py` | `clasificar(resultado)`, `Cortacircuitos`, `segundos_de_retry_after` | clasifica 402 antes que 429, respeta `Retry-After`, corta el circuito |
| Estado de tarea | `estado.py` | `EstadoTarea.crear/cargar` | persistencia y recuperación |
| Auditoría | `auditoria.py` | `Auditoria.registrar/leer` | trazabilidad sin secretos |
| Consolidador / Ejecutor | `consolidador.py`, `ejecutor.py` | — | une resultados parciales y ejecuta con failover |

Límites **publicados y con procedencia** que ya están fichados (referencia
directa para LibraryDS):

| Modelo | Límite | Fuente |
|---|---|---|
| Groq (`qwen/qwen3.8-27b`) | 30 peticiones/min · 1000/día · 8000 tokens/min · 200 000/día | tabla Free de `console.groq.com/docs/rate-limits`, ago-2026 |
| NVIDIA (cualquiera) | sin límites publicados; ~40 RPM observado | documentado como «aprender en runtime» |
| Vireonix (`auto`) | 20 000 000 tokens/h de entrada · 200 000/h de salida, ventana horaria | `GET https://vireonix.ai/api/limits`, comprobado el 15/11/2026 |
| MyMemory | 4000 caracteres por petición y pares soportados explícitos | `backend/traductor.py` (`LIMITE_GRATUITO`, `MYMEMORY_PARES`) |

### 1.2 LibraryDS — integración propia, aún no centralizada

| Componente | Fichero | Qué hace hoy |
|---|---|---|
| Credencial NVIDIA | `backend/clave_nvidia.py` | variable de entorno, alternativa, fichero 0600 o Llavero |
| Catálogo de 3 modelos | `backend/modelos_ia.py` (nuevo) | catálogo verificado contra `/v1/models` y selección texto/visión |
| Proveedor de chat | `backend/app.py` (`groq_chat`) | Groq para Escritor y segunda opinión |
| Servicios heredados | `backend/servicios_externos.py` (nuevo) | Vireonix, PixelSter, VisionChat, ClipSnap: endpoints sin clave, desactivados por omisión |
| OCR profundo | `backend/ocr_orquestador.py` | visión NVIDIA (motor alternativo VisionChat añadido) |

## 2. Lo que falta

1. **Un único registro de modelos** con límites y procedencia (hoy repartido
   entre `modelos_ia.py`, `servicios_externos.py` y las fichas de DetectStudio).
2. **Política de pago explícita** (`SOLO_GRATUITO`) aplicable desde cualquier
   proyecto: hoy es una convención, no un mecanismo.
3. **Enrutador por función** (qué modelo para corrección, traducción, análisis,
   visión…) con failover y cortacircuitos.
4. **Capa de capacidades** (¿el modelo hace visión? ¿JSON?) para no proponer un
   modelo incompatible.
5. **Aislamiento por aplicación**: mismo código, distinta configuración,
   credenciales y datos.

## 3. Propuesta concreta de implementación (3 fases, 0 €)

### Fase 1 · Paquete compartido `ia_central/` (biblioteca estándar)

Copiar **una sola vez** el núcleo de DetectStudio (`registro`, `fichas`,
`router`, `failover`, `politica`, `estado`, `auditoria`, `ejecutor`,
`consolidador`) a un paquete independiente, sin dependencias externas, con:

- **rutas por aplicación** (`ia_central/config/<app>/`): LibraryDS, SkateDS y
  futuras apps comparten código y **nunca** mezclan credenciales ni datos;
- **semilla del catálogo** con las 13 fichas de DetectStudio más las 3 de NVIDIA
  y los 4 servicios heredados ya verificados, cada una con `gratuito`,
  `acceso_gratuito`, `capacidades`, `limites` y `procedencia`;
- **política por defecto `SOLO_GRATUITO`** con `presupuesto_maximo_diario=None`
  (no se permite ningún gasto) y lista de modelos de pago vacía.

### Fase 2 · Adaptadores que LibraryDS ya tiene

LibraryDS no necesita reescribir sus integraciones: se conectan al registro.

| Función de LibraryDS | Proveedor actual | Clave de catálogo propuesta |
|---|---|---|
| Corrección (segunda opinión) | Groq + Vireonix | `groq/openai/gpt-oss-20b`, `vireonix/auto` |
| Traducción | MyMemory / Argos local / NVIDIA | `mymemory/gratuito`, `nvidia/…` |
| Análisis Literario y Editorial (IA) | NVIDIA | `nvidia/<seleccionado>` |
| Escritor: consultas, resumen, mejora | Groq (+ Vireonix si falla) | `groq/llama-3.1-8b-instant`, `vireonix/auto` |
| OCR profundo (visión) | NVIDIA (+ VisionChat) | `nvidia/<seleccionado>`, `ahm7x/visionchat` |
| Imágenes texto→imagen | Pollinations (+ PixelSter) | `pollinations/flux`, `pixelster/flux-dev` |
| Restauración de fotos | PIL local (+ ClipSnap) | `local/pil`, `clipsnap/photo_restoration_default` |

### Fase 3 · Orquestador y failover en LibraryDS

- Cada función pide al **enrutador** el candidato según capacidades y límites.
- Si el candidato devuelve 402/429, el **failover** pasa al siguiente gratuito
  respetando `Retry-After` y con cortacircuitos (igual que DetectStudio).
- La **auditoría** registra proveedor, modelo, duración y motivo, **sin
  secretos ni contenido privado**.

## 4. Recursos necesarios en OuiHeberg

| Recurso | Necesidad | Coste |
|---|---|---|
| Ejecución | proceso Python existente (biblioteca estándar) | 0 € |
| Almacenamiento | ficheros JSON de configuración por app (0600) | 0 € |
| Memoria | la de ahora: los modelos corren en servicios externos gratuitos | 0 € |
| Servicios nuevos | **ninguno** | 0 € |
| Reinicios | los habituales al desplegar | 0 € |

## 5. Decisión Pendiente

Extraer el núcleo de DetectStudio a un paquete compartido es una **decisión de
arquitectura** que afecta a SkateDS. LibraryDS queda lista para adoptarlo (su
integración ya está aislada por módulo y con catálogo propio), pero **no se
extrae nada sin tu autorización**, para no romper DetectStudio ni SkateDS.

**Mientras tanto**, LibraryDS mantiene sus módulos actuales y el catálogo de
`modelos_ia.py`, que es exactamente el formato que el paquete compartido
necesita: la migración será copiar las fichas, no reescribir integraciones.