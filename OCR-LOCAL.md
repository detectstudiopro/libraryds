# OCR local del servidor (v3.1.0) — RapidOCR + pypdfium2

**Qué es:** reconocimiento de texto (OCR) que funciona **dentro de LibraryDS**,
en el servidor, sin Tesseract, sin Poppler, sin FFmpeg, sin servicios externos y
sin descargar nada de Internet mientras se ejecuta.

**Por qué existe:** Tesseract no se puede instalar en OuiHeberg. El alojamiento
Python no da SSH ni `apt` (solo pip: «cualquier paquete de PyPI se instala desde
el panel») y el contenedor no trae el binario —se comprobó ejecutando el
reconocimiento de la propia aplicación, que devolvía texto vacío—. Este módulo
aporta un motor que **sí es instalable y permanente por pip**.

El diagnóstico completo está en `LibraryDS-OuiHeberg/OCR-TESSERACT-OUIHEBERG.md`
(en el paquete de despliegue).

---

## 1. Instalación

Las dos dependencias ya están en `requirements.txt`:

| Paquete | Para qué | Por qué no hace falta nada del sistema |
|---|---|---|
| `pypdfium2==5.15.1` | PDF → imagen | trae **PDFium compilado dentro de la rueda** (Linux, macOS, Windows): Sustituye a Poppler/`pdftoppm` |
| `rapidocr-onnxruntime==1.2.3` | reconocimiento de texto | trae los **modelos ONNX incluidos en la rueda** (13 MB): Sustituye a Tesseract y a sus `traineddata` |

Ambas se instalan con las demás en cada arranque del servidor
(`pip install -r requirements.txt`, que OuiPanel ejecuta solo) y en cada
despliegue, así que **sobreviven a reinicios y actualizaciones**.

En OuiHeberg no hay que hacer nada más: el panel instala lo que declara
`requirements.txt`.

En la Raspberry Pi **no cambia nada**: si esas dos ruedas no están instaladas,
`backend/ocr_local.py` se importa igual y degrada por su cuenta; la aplicación
arranca exactamente igual que antes y los PDF escaneados se reconocen en el
navegador (OCR local de siempre).

Para desactivarlo sin desinstalar nada, en `config_ia.json` (fichero `0600`
dentro del directorio de datos):

```json
{ "ocr_local_activo": false }
```

O desde Python: `ocr_local.fijar_config(activo=False)`.

---

## 2. Cómo funciona (flujo real)

```
subida de un .pdf
   │
   ├─ pypdf extrae el texto página a página            ← extracción convencional
   │
   ├─ ¿alguna página con menos de 40 caracteres?
   │     NO  → se devuelve el texto tal cual. EL OCR NO INTERVIENE.
   │     SÍ  → PDF escaneado o MIXTO
   │            │
   │            ├─ OCR local (RapidOCR sobre las páginas que faltan)
   │            │     · pypdfium2 renderiza cada página a 200 ppp en memoria
   │            │     · el motor reconoce y devuelve {índice: texto}
   │            │     · SOLO se sustituyen las páginas sin texto → nunca se duplica
   │            │
   │            ├─ ¿se obtuvo texto? → SÍ: se devuelve combinado, en orden
   │            │
   │            └─ NO → se intenta Stirling PDF (si el admin lo configuró)
   │                     y, si sigue sin texto, se admite el documento con
   │                     «necesita_ocr» para el OCR del navegador
   │
   └─ el fichero original NO se toca nunca (se trabaja sobre una copia en memoria)
```

El texto resultante entra por la **vía de siempre** (`DOCUMENTOS` +
`/api/documents/<id>/text`), así que Corrección, Traducción, Análisis Literario
y Análisis Editorial lo leen sin saber de dónde viene. **No hay un circuito de
análisis independiente.**

La respuesta de subida indica qué ha pasado:

```json
{ "id": "doc-…", "word_count": 87, "page_count": 3,
  "ocr": true, "motor": "rapidocr", "ocr_paginas": 1, "ocr_duracion_s": 6.4 }
```

---

## 3. Límites (y por qué)

| Ajuste | Valor por defecto | Motivo |
|---|---|---|
| `paginas_max` | 10 páginas por documento | el OCR cuesta ~5–20 s por página; más páginas serían minutos de espera |
| `ppp` | 200 | por debajo se pierden acentos; por encima sube el tiempo y la RAM |
| `tiempo_max` | 90 s por documento | si se agota, se devuelve lo reconocido hasta ese momento (`limite: "tiempo"`) |
| `tamano_max_mb` | 128 MB | el techo de subida del propio Flask (`MAX_CONTENT_LENGTH = 128 MB`); el clampeo admite hasta 256 MB |
| `simultaneos` | 1 | cada motor carga entre 0,3 y 0,9 GB de RAM; el plan Alpha tiene 5 GB |

Todos los valores se **clampean** al guardarlos (páginas 1–100, ppp 100–400,
tiempo 10–300 s, MB 1–256 (Flask corta igualmente a 128 MB), simultáneos 1–4): una configuración absurda o
maliciosa no puede agotar el servidor.

Si se alcanza un límite, el documento **se admite igual** con el texto que se
haya conseguido (o con «necesita_ocr»), el original queda intacto y el usuario
recibe un mensaje claro. LibraryDS nunca se cae por esto.

---

## 4. Consumo medido

Medido en local con Python 3.13 (el mismo intérprete que OuiHeberg), una página
A4 de texto limpio:

| Resolución | Render | Carga de modelos (1ª vez) | OCR | RAM pico |
|---|---|---|---|---|
| 150 ppp | 0,12 s | ~2 s | 5,5 s | 311 MB |
| **200 ppp (por defecto)** | 0,26 s | ~2,5 s | 9,4 s | 486 MB |
| 300 ppp | 0,18 s | ~3 s | 18,6 s | 904 MB |

En un servidor x86_64 (los vCores Xeon del plan Alpha) hay que contar entre 1,5
y 3 veces más de tiempo que en un Mac con silicio de Apple.

La carga de modelos se paga **una sola vez** por proceso (queda en caché); las
siguientes llamadas no la repiten.

Medición real dentro de la batería de pruebas (subida por HTTP, con el resto de
la suite compitiendo por CPU): la primera página de un PDF escaneado tardó
**20,9 s** (incluye la carga de modelos).

---

## 5. Idiomas realmente validados

Precisión medida sobre frases sintéticas de una línea (prueba `--idiomas`),
contando palabras reconocidas correctamente:

| Idioma | Resultado | Observaciones |
|---|---|---|
| español | **91 %** | fiable |
| catalán | **92 %** | fiable |
| inglés | **92 %** | fiable |
| portugués | **92 %** | fiable |
| italiano | **100 %** | fiable |
| francés | **85 %** | fiable (algún acento perdido) |
| gallego | **85 %** | fiable (algún acento perdido) |
| **alemán** | **58 % — INSUFICIENTE** | el modelo PP-OCR por defecto **no reconoce ä/ö/ü/ß** (`läuft`→`lauft`, `Straße`→`StraBe`). No es de resolución: se probó a 44, 60 y 80 px de glifo y los diacríticos siguen perdidos |

Conclusión honesta: **NO hay ocho idiomas plenamente soportados**. Siete idiomas
latinos quedan por encima del 85 % de palabras; el alemán se reconoce a medias
(texto legible pero sin diacríticos) y **no es apto** para un texto que después
vaya a corrección o traducción. Queda anotado como limitación pendiente de
cambiar el modelo por uno latino/europeo específico.


---

## 6. Documentos grandes: cola (CRON de OuiPanel)

Un manuscrito escaneado de 200 páginas no debe bloquear la subida. El diseño
previsto, con el programador de tareas oficial de OuiHeberg (CRON), es:

1. Al subir, si el PDF pasa de `paginas_max` (o del tiempo razonable), se guarda
   el documento con `necesita_ocr` y se apunta en una cola persistente
   (`/datos/cola_ocr.json`).
2. Una tarea CRON (p. ej. cada 10 minutos) ejecuta un script del backend que
   procesa N documentos de la cola, respetando `simultaneos` y el tiempo.
3. Al terminar, el texto se deposita en el documento por la **misma vía** que
   usa el OCR del navegador (`POST /api/documents/<id>/ocr`), así los módulos lo
   leen sin cambios.

**Este mecanismo de cola NO está implementado todavía**: la versión actual
procesa en la propia petición con los límites de la tabla. Es el siguiente paso
natural y no requiere tocar la arquitectura.

---

## 7. Recuperación y planes B

| Situación | Qué hacer |
|---|---|
| El OCR da problemas en producción | `ocr_local.fijar_config(activo=False)` (o `ocr_local_activo: false` en `config_ia.json`): los PDF escaneados vuelven a ofrecer el OCR del navegador |
| Falta una dependencia (p. ej. rueda incompatible) | el módulo degrada solo: la app arranca y funcionа igual |
| Se quiere otro motor | añadir una entrada a `_MOTORES` en `ocr_local.py` (p. ej. `"tesseract": _cargar_tesseract` si algún día existe el binario): los llamadores no cambian |
| Hay que volver atrás | copia de seguridad previa + revertir `app.py` (el módulo queda huérfano pero inocuo) |

---

## 8. Qué NO hace

- No sustituye la extracción convencional: solo actúa donde falta texto.
- No modifica ni renombra el fichero subido.
- No envía documentos a ningún sitio (ni la nube ni la Pi).
- No decide por su cuenta: si el motor falla, LibraryDS sigue como estaba.
- No depende del Mac del usuario ni del navegador.

## 9. Ficheros

| Fichero | Qué es |
|---|---|
| `backend/ocr_local.py` | el motor: carga diferida, caché, límites, resultados estructurados, registro de motores |
| `backend/app.py` | integración: extracción por páginas, decisión de cuándo reconocer, marca de OCR en la respuesta |
| `backend/pruebas_ocr_local.py` | batería de pruebas del subsistema (uso: `python3 backend/pruebas_ocr_local.py [--idiomas]`) |
| `requirements.txt` | `pypdfium2` y `rapidocr-onnxruntime` |

---

## 6 · Decisiones vigentes de arquitectura (registradas el 14/11/2026)

- **Detección:** un documento es escaneado o insuficiente cuando una página
  extrae menos de 40 caracteres con la extracción convencional (pypdf).
- **Conservación:** el archivo original del usuario **nunca se modifica**; el
  texto reconocido se guarda aparte y se combina con la extracción convencional
  (solo se sustituyen las páginas sin texto, nunca se duplica).
- **Destino del texto:** entra por la vía de siempre (`DOCUMENTOS` +
  `/api/documents/<id>/text`), así que lo consumen **Corrección, Traducción,
  Análisis Literario y Análisis Editorial** sin saber de dónde viene. No hay un
  circuito de análisis independiente.
- **Independencia:** no depende del Mac del usuario; el motor corre en el mismo
  servicio, por pip, y degrada solo si falta.
- **DeepSeek-OCR: aplazado** como posible mejora futura. No se abre ahora.
- **RapidOCR/onnx:** sigue bloqueado en este equipo por `onnxruntime` (sin rueda
  para Python 3.14.7). No se instala hasta que exista rueda compatible; el OCR
  universal (Tesseract) cubre el camino en local.

### Tesseract: local frente a servidor (discrepancia a confirmar)

- **En este Mac (local/desarrollo):** Tesseract está instalado y el
  orquestador lo detecta (`/usr/local/bin/tesseract`), por eso las baterías
  `ocr_flujo`, `ocr_orquestador` y `ocr_local` funcionan con motor real.
- **En OuiHeberg (producción):** **Tesseract no es instalable** (sin SSH ni
  `apt`; el reconocimiento devolvía texto vacío). Por eso el servidor declara
  `rapidocr-onnxruntime` + `pypdfium2` en `requirements.txt`, que OuiPanel
  instala por pip.
- El propietario describió el 14/11/2026 «Tesseract como OCR automático gratuito
  y universal en el servidor». **No se ha cambiado la arquitectura**: si en algún
  momento OuiHeberg permite instalar Tesseract, se revisará este documento. La
  discrepancia queda anotada para confirmación explícita.
