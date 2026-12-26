# Mejoras v3.14.0 — IA en segundo plano con sondeo y coherencia del Literario

**Estado: implementado y probado en LOCAL. NO DESPLEGADO (producción sigue en
v3.13.0). Este documento no autoriza ningún despliegue.**

Objetivo de la misión: comprobar el funcionamiento real en producción, evaluar
la calidad de los resultados y corregir en local los defectos encontrados.

---

## 1. Estado inicial comprobado

| Aspecto | Realidad comprobada |
|---|---|
| Versión local | 3.13.0 |
| Versión producción (OuiHeberg #75382) | `{"status":"ok","version":"3.13.0"}` |
| Código local ↔ producción | **idéntico** (MD5 iguales en `clave_nvidia.py`, `editorial_analisis.py`, `literario_analisis.py`, `index.html`) |
| Documentos adjuntos | **todos disponibles** (los dos del pendrive se copiaron a `versiones/docs_nocturnos_20261111/`: novela 80.239 pal. y 89.259 pal.) |
| Secreto NVIDIA | instalado en producción en `/datos/secrets/lds_nvidia_key` (0700/0600), sin exponerse |

## 2. Defectos reales encontrados y corregidos

### D1 · La IA nunca llegaba al usuario en producción (504)
**Evidencia**: tras el reinicio de v3.13.0, `POST /literario_ia` con el
documento de referencia devolvió **HTTP 504**; repitiendo con textos de 350,
4.000 y 11.889 caracteres, **los tres morían a los 90 s exactos**.
**Diagnóstico**: el proxy inverso corta la petición a ~90 s y la lectura de
Step 5 tarda 80-300 s. La petición *esperaba* a la IA, así que el usuario
recibía un error y perdía el resultado. **Comprobado además que el trabajador
de gunicorn terminaba igual y guardaba el resultado en caché** (un reintento
posterior lo devolvía en 0 s): la arquitectura estaba a un paso de funcionar.
**Solución** (`backend/app.py`, `frontend/script.js`):
- La petición **nunca espera**: lanza el trabajo en un hilo (una sola vez por
  contenido, candado mediante) y responde al instante
  `{"status": "en_proceso"}`.
- El frontal **consulta** cada 20 s hasta 6 minutos (`iaConsultar`) y pinta el
  resultado cuando está; si la IA falla, lo dice y el análisis local queda
  intacto.
- Si el trabajo termina con fallo, se guarda el motivo para que el sondeo
  pueda terminar con un mensaje honesto (no se queda consultando para siempre).
- Se aplica **a los dos motores**: `/literario_ia` y `/analyze_ia` (el de
  Editorial tenía el mismo defecto: su `catch` se lo tragaba en silencio).
**Pruebas**: batería 11b nueva (4 comprobaciones) + prueba real de 141 s con
Step 5 (`en_proceso` en 0,10 s → sondeo → lectura con contraste).

### D2 · Las frases repetidas no aparecían en el resumen
**Evidencia**: batería de auditoría v2.5.15, comprobación 3.2, con el documento
de referencia: «7 frases, ausentes alguna en el resumen» → **faltaban las 7**.
**Causa**: al reescribir el resumen se perdió el bloque de frases.
**Solución**: el resumen lista **todas** las frases con su tipo declarado
(recurso narrativo / acumulación por revisar) y sus capítulos.

### D3 · Los duplicados se recomendaban eliminar «sin más»
**Evidencia**: auditoría 3.3 — «sigue diciendo que conviene eliminarlas sin
más».
**Solución**: matiz explícito (una repetición inmediata puede ser énfasis, cita
o voz de un personaje: revisarla en contexto antes de cambiarla), acorde con
ED-17/ED-27.

### D4 · Recuento ilegible por el espacio antes de los dos puntos
**Evidencia**: auditoría 3.1 — el texto sin etiquetas decía «palabras duplicadas
seguidas : 6».
**Solución**: el recuento va dentro del `<b>`.

### D5 · Concordancia de número: «1 elementos distintos»
**Evidencia**: prueba de interfaz con documento artificial.
**Solución**: singular/plural en es/ca/en («1 aparición (1 elemento distinto)»).

### D6 · Textos por defecto sin traducción en la franja de indicadores
**Evidencia**: `pruebas_i18n.py` 5.1 — «qué mide» como texto visible sin clave.
**Solución**: los cinco `<small>` llevan su traducción española real.
**Resultado**: i18n pasa de 69/1 a **70/0**.

## 3. Pruebas ejecutadas (todas en local)

| Batería | Antes | Después |
|---|---|---|
| `pruebas_editorial.py` | 105/0 (2 om.) | **112/0** (2 om.) |
| `pruebas_literario.py` | 65/0 | **65/0** |
| `pruebas_auditoria_v2515.py` | 26/**3** | **29/0** |
| `pruebas_i18n.py` | 69/**1** | **70/0** |
| `pruebas_clave_nvidia.py` | — | **24/0** |
| `pruebas_regresion.py` | 90/0 | 90/0 |
| `pruebas_correccion.py` | 118/0 | 118/0 |
| `pruebas_consolidacion.py` | 69/0 | 69/0 |
| `pruebas_idiomas.py` | 34/0 | 34/0 |
| `pruebas_aislamiento.py` | 50/0 | 50/0 |
| `pruebas_free_trial.py` | 36/0 | 36/0 |
| `pruebas_cierre_correccion.py` | 42/0 | 42/0 |
| `pruebas_auth_oauth.py` | 95/0 | 95/0 |
| `pruebas_manual.py` | 10/0 | 10/0 |
| `pruebas_i18n_backend.py` | 6/0 | 6/0 |
| OCR: `ocr_backend` (raíz) | 18/0 | 18/0 |
| OCR: `ocr_orquestador` | 81/0 | 81/0 |
| OCR: `ocr_flujo` | 22/0 (1 om.) | 22/0 (1 om.) |
| **Total** | — | **910 comprobaciones en verde** |

**No ejecutado** (por indicación expresa): `pruebas_ocr_local` y
`pruebas_ocr_profundo --lento`. La razón está registrada: no tocan el código
modificado y su coste en disco/tiempo es alto.

## 4. Verificación en producción (solo lectura, sin modificar nada)

| Comprobación | Resultado |
|---|---|
| `/health` | 3.13.0, 200 |
| `POST /literario_ia` (documento de referencia) | **504 a los 90 s** → defecto D1 |
| `POST /literario_ia` (350 / 4.000 / 11.889 car.) | **504 a los 90 s** en los tres |
| Reintento tras esperar al trabajador | **0 s, IA con contenido** → confirma el diagnóstico |
| `POST /analyze_ia` | mismo patrón |
| Clave en respuestas/errores | 0 coincidencias |
| `/datos/` | intacto |

## 5. Archivos modificados

| Fichero | Cambio |
|---|---|
| `backend/app.py` | IA en segundo plano (`_ia_lanzar`, `_ia_en_curso`, `_ia_anotar_fallo`) en `/literario_ia` y `/analyze_ia` |
| `frontend/script.js` | `iaConsultar` (sondeo) para las dos IA |
| `backend/literario_analisis.py` | frases repetidas en el resumen, matiz de duplicados, recuento dentro de `<b>`, capítulos de cada frase, concordancia de número |
| `backend/i18n.py` | +7 claves (238): matiz, tipos de repetición, plurales |
| `frontend/index.html` | `?v=3.14.0` y textos por defecto traducidos |
| `version.txt`, `backend/version.txt` | 3.14.0 |
| `backend/pruebas_editorial.py` | grupo 11b (regresión de D1) |

Copia previa: `versiones/copia_local_ia504_pre_v3.14.0_20261111_022658/`.
Documentos de prueba copiados: `versiones/docs_nocturnos_20261111/`.

## 6. Versión candidata y paquete

**3.14.0** · Paquete local: `versiones/paquete_v3.14.0_20261111_080143/`
(13 ficheros + `MANIFIESTO.json` con SHA-256 + documentación).
**No transferido, no desplegado, producción intacta en 3.13.0.**

## 7. Reversión

1. Restaurar de `versiones/copia_local_ia504_pre_v3.14.0_20261111_022658/`
   (`app.py`, `script.js`) y `version.txt` a 3.13.0.
2. `literario_analisis.py` e `i18n.py` pueden quedarse: sus cambios solo
   afectan a textos del resumen (si se quieren revertir, están en la copia de
   `backup_literario_pre_v3.11.0_20261110_175837/`).
3. Reiniciar (producción) y comprobar `/health`.

## 8. Limitaciones conocidas

- **Verificación real de la IA en producción**: solo posible desplegando y
  reiniciando (requiere autorización expresa).
- **Pestañas que exigen sesión** (Documento, Corrección, Traducciones, OCR):
  la prueba gratuita está limitada por red, así que no pude abrir sesión en
 producción. Se validaron por los endpoints públicos (que ejecutan el análisis
  local completo) y por la batería local con el mismo código (MD5 idénticos).
- **OCR con visión**: sigue leyendo la clave del Llavero de macOS → no
  autenticará en producción. Tarea independiente, no abordada.
