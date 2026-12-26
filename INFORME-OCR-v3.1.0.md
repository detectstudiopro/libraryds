# Informe final — OCR local en el servidor (v3.1.0)

**Alcance:** implementación LOCAL exclusivamente. No se ha desplegado nada en
OuiHeberg ni en la Raspberry Pi; no se ha tocado DNS, proxy, certificados ni
servicios externos; no se ha borrado el PNG de diagnóstico pendiente.

## 1. Implementado

| Pieza | Fichero | Qué hace |
|---|---|---|
| Motor OCR | `backend/ocr_local.py` (nuevo) | RapidOCR (ONNX Runtime) + pypdfium2. Carga diferida y en caché, semáforo de concurrencia, límites, resultado estructurado (`texto`, `texto_por_pagina`, `motor`, `paginas_procesadas`, `paginas_sin_texto`, `duracion_s`, `errores`, `limite`, `omitido`) y **nunca lanza**. Registro de motores sustituible. No descarga nada de Internet (los modelos van dentro de la rueda). |
| Integración | `backend/app.py` | La extracción convencional (pypdf) se mantiene **primera** y ahora es por páginas; el OCR solo actúa en las páginas con menos de 40 caracteres; el texto reconocido sustituye a esas páginas (nunca se duplica); si no hay texto en ninguna página se intenta Stirling (como estaba) y finalmente se admite con «necesita_ocr». La respuesta de subida declara `ocr`, `motor`, `ocr_paginas` y `ocr_duracion_s`. El fichero original no se toca. |
| Dependencias | `requirements.txt` | `pypdfium2==5.15.1`, `rapidocr-onnxruntime==1.2.3` (persistentes: se instalan al arrancar y en cada despliegue; la Raspberry degrada sin ellas). |
| Pruebas | `backend/pruebas_ocr_local.py` (nuevo) | 13 grupos + sección de idiomas. |
| Documentación | `OCR-LOCAL.md` | instalación, flujo, límites, consumo, recuperación, cola con CRON. |

## 2. Pruebas ejecutadas y resultados

| Batería | Resultado |
|---|---|
| `pruebas_ocr_local.py` (nueva) | **53 pasadas · 0 fallidas · 1 pendiente conocida** |
| `pruebas_regresion.py` | 90 / 0 |
| `pruebas_i18n.py` | 70 / 0 |
| `pruebas_i18n_backend.py` | 6 / 0 |
| `pruebas_ocr_backend.py` | 18 / 0 |
| `pruebas_consolidacion.py` | 69 / 0 |
| **Total** | **306 comprobaciones en verde** (más 1 pendiente conocida) |

Cubren: PDF convencional sin OCR innecesario (0 llamadas al motor), PDF
escaneado, PDF mixto sin duplicación, PDF corrupto/protegido/vacío, imagen con
texto, varias páginas en orden, límites de páginas/tiempo/tamaño, fallo del
motor sin caída, ausencia del módulo sin caída, integridad SHA-256 del original
y llegada del texto a Corrección, Traducción, Literario y Editorial.

Defecto real encontrado y corregido durante las pruebas: el motor recibía un
objeto PIL, que RapidOCR no admite (`str | np.ndarray | bytes | Path`): la
excepción quedaba absorbida y el OCR devolvía vacío. Ahora se convierte a array
y el último error del motor queda registrado en `estado()`.

## 3. Idiomas realmente validados

es 91 % · ca 92 % · en 92 % · pt 92 % · it 100 % · fr 85 % · gl 85 % ·
**alemán 58 % (INSUFICIENTE, pendiente conocido)**: el modelo por defecto no
reconoce ä/ö/ü/ß, y no es de resolución (probado a 44/60/80 px de glifo).

## 4. Rendimiento y consumo (medido)

200 ppp: render 0,26 s · OCR 9,4 s/página · RAM pico 486 MB · modelos 13 MB.
150 ppp: 5,5 s y 311 MB. 300 ppp: 18,6 s y 904 MB. En x86_64 contar 1,5–3× más.
Dentro de la batería (HTTP, con CPU compartida) la primera página tardó 20,9 s
incluyendo la carga de modelos.

## 5. Limitaciones pendientes

1. **Alemán** sin diacríticos (modelo). Pendiente de modelo latino/europeo.
2. **Cola con CRON** para documentos grandes: documentada, no implementada
   (hoy se procesa en la petición con `paginas_max`).
3. **Sin endpoint de administración** para cambiar los límites sin editar
   `config_ia.json`.
4. **Arranque en frío**: la primera página de un escaneado paga la carga de
   modelos (~2–3 s); se podría prefalentar al arrancar.

## 6. Ficheros modificados y versión

Nuevos: `backend/ocr_local.py`, `backend/pruebas_ocr_local.py`, `OCR-LOCAL.md`.
Modificados: `backend/app.py`, `requirements.txt`, `version.txt`,
`frontend/index.html`, `CAMBIOS.txt`, `despliegue/addon/config.yaml`.
**Versión: 3.0.8 → 3.1.0.** Copias de seguridad previas en
`/tmp/lds_backup_ocr_20261108_0132/` (con SHA-256).
Paquete de despliegue `LibraryDS-OuiHeberg/` sincronizado a 3.1.0 (preparado,
**sin subir**).

## 7. Procedimiento para desplegar en el futuro (cuando lo autorices)

1. Revisar el diff de `backend/app.py` y `requirements.txt`.
2. Copiar por SFTP al servicio #75382: `backend/ocr_local.py`,
   `backend/pruebas_ocr_local.py`, `backend/app.py`, `requirements.txt`,
   `backend/version.txt` y `frontend/index.html`.
3. En OuiPanel: **Reinstalar** (instala las dos ruedas nuevas) y reiniciar.
4. Verificar: `GET /health`, subir un PDF escaneado de 1 página y comprobar
   `ocr: true`, `motor: "rapidocr"` y `word_count > 0`; medir el tiempo.
5. Si algo falla: `ocr_local.fijar_config(activo=False)` y volver al paquete
   anterior (`LibraryDS-OuiHeberg-anterior/`).
