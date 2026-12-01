# AUDITORIA-TRADUCCION-v3.15.0.md — LibraryDS, pestaña Traducción

**Fecha:** 11/11/2026 · **Estado:** auditoría real sobre el código en producción
(v3.14.1) y el repositorio local. **Nada modificado todavía.**

## 1. Inventario de lo que existe

### 1.1 Interfaz (`frontend/index.html`, panel `#panel-traducciones`)

| Control | Estado real |
|---|---|
| Origen del texto (`#trad-origen-texto`: documento completo / selección) + botón Cargar | ✔ Funciona; carga del editor o de la selección recordada |
| Glosario del documento (`#glosario-caja`) | ✔ Se adjunta como contexto a las instrucciones |
| Área de texto origen (`#trad-texto-origen`) | ✔ Pegado manual |
| Idioma de origen (`#idioma-origen`): auto + es/en/ca/fr/de/it/pt | ⚠ Solo 7 idiomas; faltan gl, eu, ar, zh y las clásicas |
| Idioma de destino (`#idioma-destino`): en/es/ca/fr/de/it/pt | ⚠ Ídem |
| Instrucciones adicionales (`#trad-instrucciones`) | ⚠ Solo las aplica Groq; MyMemory las ignora (se avisa) |
| Botón Traducir / Borrar | ✔ |
| Resultado (`#resultado-traduccion`) | ✔ Texto + cabecera de proveedor + aviso de truncamiento |
| Copiar / Exportar .txt / Reemplazar documento | ✔ Copiar y reemplazar; **exportar solo .txt por el navegador** |
| Exportación profesional (DOCX/PDF/HTML/ODT) | ✗ No existe en Traducción (sí en Documento vía `/api/exportar`) |
| Explicación de expresiones idiomáticas | ✗ No existe |
| Estados de trabajo largo (progreso, sondeo) | ✘ La petición es síncrona; sin progreso ni reintento |
| Soporte RTL (árabe) | ✗ No tratado |

### 1.2 Backend (`backend/app.py`, `/traducir`)

- **Motores:** 1) Groq (`llama-3.1-8b-instant`) si hay clave y `usar_groq`,
  primeros 6 000 caracteres; 2) MyMemory (gratuito, sin clave), 4 000 caracteres,
  troceado a 450 en fronteras de palabra, traducción **literal**.
- **Detección de idioma:** `idiomas.detectar` — perfiles para es/ca/en/pt/fr/de/it
  (`backend/idiomas.py`). Sin gl/eu/ar/zh ni clásicas.
- **Instrucciones:** solo llegan al prompt de Groq.
- **Mensajes de error:** en español incrustado en el código (no pasan por
  `lds_i18n`).
- **Caché:** ninguna. Cada Traducir repite la llamada al proveedor.
- **Asincronía:** ninguna (la petición HTTP espera al proveedor).
- **Expresiones idiomáticas:** no existen.
- **Lenguas clásicas (latín, griego clásico, homérico):** no existen.

### 1.3 Infraestructura ya disponible y reutilizable

| Recurso | Dónde | Aprovechable |
|---|---|---|
| `/api/exportar` + `exportadores.py` (txt/rtf/docx/odt/html/pdf/csv/xlsx/ods/png) | `backend/exportadores.py`, 1 469 líneas | ✔ DOCX real (python-docx), PDF (weasyprint + motor propio), ODT propio, HTML |
| OCR local del servidor (RapidOCR + pypdfium2, en `requirements.txt`) | `backend/ocr_local.py`, 574 líneas | ✔ Sin binarios de sistema; degrada si falta |
| Motor IA NVIDIA Step 5 (clave en `/datos/secrets/lds_nvidia_key`) | `clave_nvidia.py`, `literario_analisis.py` | ✔ Calidad idiomática y de registro; ya en producción |
| Máquina de trabajos largos + caché persistente (v3.14.1) | `app.py` (`_ia_atender`, `_IA_ESTADOS`), `/datos/cache_ia.json` | ✔ Patrón probado para seguimiento y recuperación |
| Perfiles de idioma | `backend/idiomas.py` | ✔ Ampliable a gl/eu/ar/zh/clásicas |
| Glosario como contexto | frontal + instrucciones | ✔ Ya funciona |
| Argos Translate (instalado localmente: ca→en, es→en) | pip | ⚠ Opcional; pesado para el servidor compartido |

### 1.4 Deficiencias detectadas (numeradas)

- **D1 — Cobertura de idiomas:** 7 de 14 necesarios; sin gl/eu/ar/zh ni clásicas.
- **D2 — Calidad:** MyMemory traduce literal; sin análisis de registro, tono ni
  contexto de documento; sin glosario aplicado de verdad (solo como texto de
  instrucciones).
- **D3 — Expresiones idiomáticas:** inexistentes (ni detección ni explicación).
- **D4 — Instrucciones:** se pierden con el motor gratuito.
- **D5 — Trabajos largos:** petición síncrona; un texto largo puede exceder el
  corte del proxy (~90 s) y el usuario pierde el resultado.
- **D6 — Caché:** nula; repeticiones innecesarias al proveedor.
- **D7 — Exportación:** solo .txt por el navegador; sin DOCX/PDF/HTML/ODT.
- **D8 — OCR:** no conectado a Traducción (existe para Documento).
- **D9 — i18n del backend:** mensajes solo en español.
- **D10 — Interfaz:** sin jerarquía visual, sin RTL, sin zona de explicaciones,
  sin estados de carga largos, sin información de calidad/advertencias.
- **D11 — Integridad:** no se comprueba que la traducción esté completa
  (párrafos omitidos) ni que el texto de destino esté realmente en el idioma
  destino.

## 2. Conclusión de la auditoría

La pestaña Traducción es un traductor literal con siete idiomas y una interfaz
básica. Todo lo necesario para hacerla profesional **ya existe en el proyecto**
(motor LLM, exportadores reales, OCR, trabajos largos, caché persistente): el
trabajo es integrarlo y completarlo, no construirlo desde cero.Ver documento de
diseño en `MEJORAS-TRADUCCION-v3.15.0.md`.
