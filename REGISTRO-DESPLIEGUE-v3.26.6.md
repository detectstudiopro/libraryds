# REGISTRO DE DESPLIEGUE — LibraryDS v3.26.6 (Runcomputer gratuito en la cadena de IA y en visión)

**Fecha:** 11 de diciembre de 2026 · **Servicio:** OuiHeberg #75382 (`a31c7d6c`)
**Versión anterior:** v3.26.5 · **Versión desplegada:** **v3.26.6**
**Autorización:** expresa del propietario («si añadelo»), tras validar a mano el
proveedor Runcomputer (`deepseek-v4.1-flash-1017`, 0 $, visión y tools).

## 1. Ficheros transferidos (10, verificados por MD5 local = remoto)

| Fichero | Verificación |
|---|---|
| `backend/app.py` | MD5 idéntico (`e58b48aa…`) |
| `backend/cadena_ia.py` | MD5 idéntico (`e5198f44…`) |
| `backend/ocr_orquestador.py` | MD5 idéntico (`a0332ef3…`) |
| `frontend/script.js` | MD5 por HTTP idéntico (`797f96d3…`) |
| `frontend/idiomas/es.json` | MD5 por HTTP idéntico (`974bda82…`) |
| `frontend/idiomas/ca.json` | MD5 por HTTP idéntico (`522ca27b…`) |
| `frontend/idiomas/en.json` | MD5 por HTTP idéntico (`c17baae3…`) |
| `version.txt` | `3.26.6` |
| `backend/version.txt` | `3.26.6` |
| `CHANGELOG.md` | entradas 3.26.5 y 3.26.6 |

`/health` ya responde `{"status":"ok","version":"3.26.6"}`.

## 2. Lo que cambia (coste 0)

1. **Segunda opción de la cadena de Consultas IA**: `freeinference →
   runcomputer → freellmapi → groq → local`. Runcomputer (DeepSeek V4.1 Flash
   1017, 0 $) entra como respaldo directo cuando FreeInference agota cuota.
2. **Respaldo de visión** en «Análisis de imagen» y OCR profundo: motor nuevo
   `_runcomputer_vision` que va **antes** que NVIDIA (medido: 7,6 s en local;
   NVIDIA medido en producción: 75 s sin respuesta, y con el orden anterior se
   comía el presupuesto y el análisis terminaba sin texto). NVIDIA queda como
   respaldo con el presupuesto restante; plazo propio de Runcomputer:
   `_PLAZO_RC_VISION = 45`.
3. **Panel «Control de IA»**: `freeinference` y `runcomputer` ya tienen nombre y
   etiqueta traducida (es/ca/en) en el orden de la cadena.
4. `subq-savant-1.4-free` (0 $, 4M de contexto) queda disponible para contextos
   enormes vía `runcomputer_modelo_largo`.

## 3. Secreto

`/datos/secrets/runcomputer-api-key` (48 bytes, permisos **600**), misma clave
que la configurada en OpenCode. Se puede cambiar con `runcomputer_key_path`.

## 4. Reinicio — IMPRESCINDIBLE, lo hace el propietario

`backend/app.py`, `backend/cadena_ia.py` y `backend/ocr_orquestador.py` cambian:
sin reiniciar el contenedor OuiPanel, el código nuevo no está en memoria.

**Orden decidido a propósito:** primero se sube el código, se reinicia, y SOLO
después se actualiza `/datos/config_ia.json` para añadir `runcomputer` a
`ia_cadena`. Así no existe ninguna ventana en la que el código viejo vea un
proveedor que no conoce (lo habría tratado como `local`).

## 5. Verificado en producción

| Comprobación | Resultado |
|---|---|
| `/health` | **200 · 3.26.6** |
| `/api/admin/ia/control` | orden `freeinference → runcomputer → freellmapi → groq → local`; Runcomputer activo, clave presente, coste 0 |
| Consulta real (FreeInference) | HTTP 200 · 2,5 s · respuesta correcta |
| Consulta real con FreeInference desactivado | **Runcomputer** · 5,8 s · respuesta correcta (prueba reversible, ya restaurado) |
| Análisis de imagen (con NVIDIA) | **falló a los 75 s** → motivo del reorden: Runcomputer pasa a ir primero |
| Análisis de imagen (código nuevo, local) | **Runcomputer · 7,6 s** · texto y color correctos |
| Análisis de imagen (PRODUCCIÓN tras reinicio) | **Runcomputer · 14,4 s** · «dos niños pequeños posando junto a una pared» |
| Consulta tras reinicio | FreeInference · 0,8 s · respuesta correcta |

## 6. Segundo reinicio (por el reorden de visión)

`ocr_orquestador.py` volvió a subirse (MD5 `e4e7e17d…` verificado) con
Runcomputer antes que NVIDIA. Requiere un segundo reinicio del contenedor para
que el análisis de imagen deje de esperar 75 s a NVIDIA.
