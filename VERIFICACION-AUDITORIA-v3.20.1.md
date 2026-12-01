# Auditoría real de v3.20.0 y correcciones → v3.20.1

**Fecha:** 16/11/2026 · **Verificador:** OpenCode
**Regla aplicada:** nada se declara terminado por existir código ni por haber
pasado pruebas antes; cada punto se contrasta con el código y con una prueba.

---

## 1 · Instancia válida y estado inicial

| Comprobación | Resultado |
|---|---|
| Repositorio de trabajo | `/Users/albertruiz/LibraryDS` (versión local 3.20.0 → **3.20.1**) |
| Git | **no es repositorio Git** (`git status` → fatal). Es lo previsto: D-005 fija la reversión por copias verificadas en `versiones/` |
| Instancias duplicadas | `/Users/albertruiz/LibraryDS-OuiHeberg` = espejo local de subida, **obsoleto: v3.8.1, `backend/app.py` del 9/11, sin `flm_admin.py` ni `cadena_ia.py`**. No se ha tocado ni sobrescrito |
| Árbol de trabajo | 2,4 GB, de los que **445 MB son `backend/uploads`** y **48 MB `backend/uploads.cuarentena`** (documentos y basura de prueba: `g50.bin.basura_de_prueba_50MB`) |
| Misión recuperada | `COLA-TRABAJO-ESPECIFICACIONES/` (4 especificaciones) + `Registro-de-continuidad-y-decisiones.md` (decisiones D-001…D-030; **D-031/D-032 no constan en el registro**, solo en documentos de trabajo) |

**Discrepancia documental encontrada:** `DOCUMENTACION-TECNICA.md` §23.1
afirmaba «Parche en `wsgi.py`: inicio automático al arrancar la aplicación» y
«Verificación SHA-256: binario, node_modules y client bundle verificados en
producción». Ninguna de las dos cosas es cierta en el árbol local: **no hay
`wsgi.py`** y no existe `bin/node`, `freellmapi/` ni manifiesto de esos
artefactos. Ver incidencia 2.

---

## 2 · Auditoría por requisito

Estados usados: **Completado y verificado / Implementado, pendiente de
verificación / Parcial / Pendiente / Bloqueado**.

| # | Requisito | Estado | Evidencia |
|---|---|---|---|
| 1 | Motor estadístico coherente | **Completado y verificado** | `pruebas_literario` 70/70, `pruebas_editorial` 111/111, `pruebas_corregir` 118/118, `pruebas_escritor` 66/84/57/59 |
| 2 | Clasificaciones contextualizadas | **Completado y verificado** | baterías editorial y literario en verde |
| 3 | Segunda capa de IA operativa | **Parcial** | la cadena funciona y degrada honestamente (verificado contra servidor vivo), **pero el primer eslabón no puede arrancar** (incidencia 2 + runtime ausente → Bloqueado) |
| 4 | Análisis con evidencias | **Completado y verificado** | `pruebas_fiabilidad` 25/25, `pruebas_calidad_ia` 36/36, `pruebas_calidad_escritor` 52+14 |
| 5 | Panel Detalle | **Completado y verificado** | baterías frontales sobre DOM real |
| 6 | Interfaz reorganizada | **Completado y verificado** | `escritor` 252, `admin_ia` 40, `zona_acceso` 9/45 |
| 7 | Adaptable a escritorio y móvil | **Implementado, pendiente de verificación** | 23 `@media` y `<meta viewport>` presentes; **no existe batería automatizada** que lo compruebe |
| 8 | es/ca/en completos | **Completado y verificado** | **1193 claves por idioma, 0 faltantes, 0 sobrantes** en los tres; 47 claves `admin_ia` |
| 9 | Herramientas adicionales | **Completado** (no se necesitan más) | no hay componentes instalados sin uso |
| 10 | Funcionamiento real en OuiHeberg | **NO VERIFICABLE** | producción ejecuta **v3.18.2**; no se puede desplegar ni reiniciar sin autorización |
| 11 | Pruebas con documento de referencia | **Completado y verificado** | `pruebas_regresion` 90/90, `pruebas_documentos` con `.docx` real |
| 12 | Ausencia de regresiones | **Completado y verificado** | **40/40 baterías, 1798 comprobaciones, 0 fallos** |
| 13 | Documentación y recuperación | **Completado** | este informe + `DESPLIEGUE-v3.20.1.md` + `REVERSION.md` |

### Administración IA y catálogo (comprobado contra servidor vivo)

| Comprobación | Resultado |
|---|---|
| Sin sesión en `/api/admin/ia/{estado,catalogo,claves,probar}` | **401** ✔ |
| Usuario con rol `free` | **403** en las tres rutas comprobadas ✔ (separación de roles real) |
| Usuario administrador | `/estado` **200** ✔ |
| URL de router no loopback (`http://ejemplo.com:31415`) | **rechazada**: «LibraryDS solo se conecta a su propia instancia (loopback).» ✔ |
| URL loopback válida | aceptada ✔ |
| Sin router disponible | `/catalogo` **503** y `/claves` **502** con «sin sesión de administración del router», **sin inventar datos** ✔ |

### Cadena `freellmapi → groq → local`

- La configuración existe y se lee: `orden: ['freellmapi','groq','local']`.
- Comportamiento verificado: **sin token del router, `freellmapi` se excluye en
  silencio** → `intenta: ['groq','local']`. Es honesto (no anuncia un proveedor
  que no puede usarse) pero **también silencioso**: la interfaz debe mostrarlo
  con claridad, y de hecho `/api/admin/ia/estado` publica `token: false`.
- `probar_chat`: **no ejecutable** (no hay router con clave; requiere coste real,
  D-013).
- Failover entre proveedores: verificado en simulación (51/51 en
  `pruebas_admin_ia`, sección 5: con router caído la consulta **nunca** queda
  sin respuesta y cae al asistente local). **Real contra router propio: no
  verificado** por inexistencia del runtime.

---

## 3 · Incidencias encontradas y corregidas

### Incidencia 1 — el aislamiento de datos de las pruebas se desactivaba en silencio
**Gravedad: alta.** Causa raíz: `os.environ.setdefault("LDS_DATOS", mkdtemp(...))`
en 12 baterías. `setdefault` solo sustituye si la variable **no existe**; con
`LDS_DATOS=""` la respetaba, `auth._d()` caía en
`os.environ.get("LDS_DATOS") or backend/` y **las pruebas operaban sobre los
DATOS REALES**. Medido: 19 cuentas de prueba creadas en `backend/usuarios.json`
en una sola ejecución y «Groq sin clave propia → 404» devolviendo **200** por
leer la clave real.

**Corregido de raíz:** módulo `backend/aislar_datos.py` + aplicación a las 12
baterías y a `medir_fiabilidad_editorial.py`; queda fijado por la batería nueva
`backend/pruebas_aislamiento_datos.py` (10 comprobaciones). También se corrigió
un `setdefault` con comillas simples dentro de una cadena de código de subproceso
en `pruebas_traduccion.py` (había escapado al parche).
**Verificado:** tras la corrección, la batería completa no crea ni borra ningún
usuario en datos reales y `config_ia.json` queda byte a byte igual.

### Incidencia 2 — el bootstrap de FreeLLMAPI estaba huérfano
**Gravedad: alta.** `flm_arranque.asegurar()` es el punto de entrada documentado
y su docstring dice que lo llama `wsgi.py`, pero **ninguna línea de la
aplicación lo importaba ni lo llamaba** (la única coincidencia de `flm_arranque`
en todo el código era un comentario de prueba) y **no hay `wsgi.py` en el árbol**.
Consecuencia: en producción el router no arrancaría nunca, `freellmapi.token` no
se crearía nunca y el primer eslabón de la cadena estaría muerto por diseño.

**Corregido de raíz:** el hook se engancha en `backend/app.py` —el módulo que
carga gunicorn (`wsgi.py` hace `from app import app`) y que **sí** viaja en todos
los paquetes— con `try/except` total, hilo daemon y carga por **ruta exacta** con
`importlib` (no se añade la raíz a `sys.path`, que podría ensombrecer módulos).
Además se añadió `import sys`, que faltaba en `app.py` (sin él el hook fallaba
en silencio: detectado y corregido durante la propia verificación).

### Incidencia 3 — expectativa obsoleta en el test de traducción
`dom_traduccion.js` exigía `manuscrito|volúmenes|monastery` mientras su propio
texto de muestra es «¡Choca los cinco! …», que el producto traduce bien
(«High five! We did it.»). La comprobación se alinea con el texto de muestra.

### Incidencia 4 — puerto fijo en el test DOM
`dom_traduccion.js` usaba `5402` escrito a mano y chocaba con un servidor local
ya levantado (lo estaba). Ahora usa `LDS_PUERTO`, igual que `LIBRARYDS_PORT`.

---

## 4 · Bloqueado: el runtime de FreeLLMAPI no existe

**`bin/node`, `freellmapi/arrancar.mjs` y `server.mjs` no están en ningún sitio
del repositorio** (comprobado con `find`), tampoco en el último paquete real
`paquete_v3.19.0_despliegue`. `flm_arranque.asegurar()` devuelve `False` sin
ellos incluso en Linux. Recuperarlos exige una decisión del propietario: no se
inventan ni se descargan binarios.

---

## 5 · Pruebas ejecutadas (resultados reales)

| Batería | Resultado |
|---|---|
| Backend completo (`herramientas/bateria_completa.py`) | **40/40 baterías · 1798 comprobaciones · 0 fallos** |
| Frontal jsdom (`herramientas/bateria_frontal.py`) | 9/9 verdes · 450 comprobaciones; `dom_traduccion` **18 comprobaciones, 5 fallos** |
| `dom_traduccion` (contra servidor vivo) | 13/18; **las 5 fallas tienen una única causa demostrada** |
| Nueva `pruebas_aislamiento_datos` | **10/10** |
| Manifiesto del paquete | 242 ficheros, **0 discrepancias** |
| App reconstruida desde el paquete | arranca, `/health` → 3.20.1, login vacío → 401, 8 rutas Admin IA, `pruebas_regresion` 90/90 desde dentro del paquete |

**Causa única de las 5 fallas de `dom_traduccion`, demostrada:** el entorno de
prueba no tiene credenciales de proveedor, así que `traductor.traducir_llm()`
devuelve `sin clave de proveedor configurada` y el producto **degrada
honestamente** al motor gratuito literal (MyMemory). Sin motor contextual no hay
detección de expresiones idiomáticas (0 tarjetas), la cabecera dice MyMemory y no
«NVIDIA Step 5», el árabe no se traduce y el análisis morfológico no aparece.
No es un defecto del producto: **no es verificable aquí sin credenciales**, y
usarlas consumiría cuota (D-013).

---

## 6 · Estado final

- **Versión local definitiva: 3.20.1** (subida coherente: se modificó
  `backend/app.py`, código de aplicación).
- Pendientes que requieren decisión externa: **runtime de FreeLLMAPI**,
  **despliegue a OuiHeberg** y **reinicio** (producción sigue en v3.18.2).