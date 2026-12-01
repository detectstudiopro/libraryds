# AUDITORIA-TRADUCCION-v3.15.1.md — Estado real de la pestaña Traducción

**Fecha:** 11/11/2026 · **Alcance:** pestaña Traducción de LibraryDS (local).
Producción intacta en v3.14.1. Documento de trabajo: `MEJORAS-TRADUCCION-v3.15.1.md`.

## 1. Inventario de lo que existía (v3.14.1)

### Interfaz (panel `#panel-traducciones`)
| Control | Estado |
|---|---|
| Origen del texto (documento/selección) + Cargar | ✔ funcionaba |
| Glosario como contexto | ✔ funcionaba |
| Idiomas origen/destino | ⚠ 7 idiomas (es/en/ca/fr/de/it/pt) |
| Instrucciones adicionales | ⚠ solo las aplicaba Groq |
| Traducir / Borrar / Copiar / Reemplazar / Exportar .txt | ✔ (exportar solo .txt del navegador) |
| Exportación profesional, expresiones idiomáticas, RTL, trabajos largos, caché | ✘ no existían |

### Backend (`/traducir`, síncrono)
- Groq (`llama-3.1-8b-instant`, 6 000 caracteres) → MyMemory (4 000, literal).
- Detección con `idiomas.detectar` (7 perfiles).
- Sin caché, sin asincronía, sin idiomática, sin clásicas, sin comprobaciones.
- Mensajes del servidor solo en español.

### Antecedentes recuperados (DetectStudio/SkateDS)
- `motor_traduccion.py`: traducción por LLM en la nube (Vireonix/LLM7/Gemini/
  Mistral/Groq) con historial persistente y troceo estructural. **Código
  recuperado**, proveedores no trasladados.
- `motor_clasicos.py` + `morpheus_src/` + `open_words/`: **análisis morfológico**
  de latín y griego (NO traducción). Recuperados y adaptados.
- `recursos/modelos/fasttext/lid.176.ftz`: detector de 176 idiomas. Recuperado.
- **No existió** en producción: Argos, LibreTranslate, ni traductor automático
  de clásicas. Distinción importante: analizador ≠ traductor ≠ diccionario.

## 2. Deficiencias numeradas y su resolución

| # | Deficiencia | Resuelta en |
|---|---|---|
| D1 | Solo 7 idiomas, sin clásicas | ✔ 11 modernos + la/el/grc |
| D2 | 110 direcciones sin cubrir | ✔ todas (LLM; Argos por pivote si opera) |
| D3 | Traducción literal sin contexto | ✔ LLM contextual + análisis de registro |
| D4 | Sin expresiones idiomáticas | ✔ detección + 11 campos de explicación |
| D5 | Instrucciones perdidas con el motor gratuito | ✔ declaradas; aplicadas por el contextual |
| D6 | Petición síncrona (proxy ~90 s) | ✔ asíncrona con sondeo y estado |
| D7 | Sin caché | ✔ persistente por (texto,idiomas,instrucciones,glosario) |
| D8 | Sin comprobaciones de integridad | ✔ párrafos, alfabeto, residuo |
| D9 | Mensajes solo en español | ✔ i18n del servidor (es/ca/en) |
| D10 | Interfaz sin jerarquía ni RTL | ✔ 5 zonas, rejilla, adaptativo, RTL |
| D11 | MyMemory como motor obligatorio | ✔ reserva opcional y declarada |
| D12 | Motores clásicos perdidos | ✔ recuperados como evidencia morfológica |

## 3. Decisiones técnicas (con evidencia)

1. **Motor principal: LLM contextual del servidor** (NVIDIA Step 5). Motivo:
   calidad demostrada (idiomas, registro, clásicas) y ausencia de coste nuevo.
   Argos se integra pero **no puede operar** en el hosting compartido: sus
   paquetes actuales requieren `stanza`→`torch` (comprobado: `pip install
   stanza` falla por torch; los paquetes de Argos construyen una
   `stanza.Pipeline`). MyMemory queda como reserva externa con cuota.
2. **Detección combinada** (porque cada capa falla en algo): escritura
   (árabe/griego/CJK) → morfología latina → fastText recuperado → perfiles.
   fastText no separa latín de francés ni siempre gallego de portugués: por eso
   las reglas van primero y la ambigüedad gl/pt se documenta.
3. **Evidencia morfológica** de los motores clásicos: se analiza una muestra
   (por frecuencia) con presupuesto de tiempo y se pasa al LLM como
   instrucciones; también se muestra en la interfaz.
4. **Trabajo asíncrono** reutilizando la máquina de v3.14.1 (mismo fichero de
   caché, dominio nuevo `traduccion`, tope de tamaño por dominio).

## 4. Verdad sobre cada afirmación

- «110 direcciones probadas»: **con proveedor simulado** en la batería (la
  lógica de selección/troceo/estados), más **reales** en los ejemplos de calidad.
- «Argos cubre los 11 idiomas»: verificado contra el **índice público** de
  Argos (existen pares `en↔X`), no contra una traducción real.
- «Griego homérico distinto del clásico»: código y detección distintos;
  Morpheus analiza ambos con el mismo binario (comportamiento heredado).
- «OCR real»: con Python 3.13 + `rapidocr-onnxruntime` (como producción), 35 s
  la primera página y 6 s con el motor caliente.

## 5. Lo que queda pendiente (honesto)

1. Comprobaciones visuales específicas de v3.15.1 en navegador (la conexión se
   perdió): tarjetas de expresiones rendersizadas, árabe RTL en pantalla, vista
   móvil, exportación desde la interfaz.
2. Prueba real extremo a extremo en OuiHeberg (tras despliegue autorizado).
3. Binario Linux de Morpheus (requiere compilar las fuentes en un entorno con
   toolchain; el host no lo permite).
4. `open_words` (64 MB) como recurso instalable en `/datos/recursos/`.
