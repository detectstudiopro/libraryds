# 02 — LibraryDS: estado y continuidad
> **Nota de reconciliación (15/11/2026).** El documento de continuidad CANÓNICO
> de LibraryDS es el que mantiene el propietario fuera del repositorio:
> `~/Desktop/chatGPT/02-LibraryDS-Estado-y-continuidad.md` (y el centro de
> continuidad `~/Desktop/chatGPT/00-Centro-de-continuidad*.md`). Este fichero
> cubre el estado **interno del repositorio** (código, pruebas, paquetes); las
> dos versiones se actualizaron el mismo día y no se contradicen.


**Documento específico de estado y continuidad de LibraryDS.**
Creado el 14/11/2026: el encargo citaba este documento (junto con
`00-Centro-de-continuidad.md` y `Registro-de-continuidad-y-decisiones.md`) pero
**no existía en el repositorio** —discrepancia ya registrada en
`ESCRITOR-SEGUIMIENTO.md` (IDs 002/003)—. Este fichero cubre ese hueco con el
estado real y verificado, sin borrar ni contradecir decisiones anteriores.

## 1. Estado actual

| Concepto | Valor |
|---|---|
| Versión local | **3.17.1** (`version.txt`) |
| Producción | **33.15.5 intacta** en OuiHeberg (#75382), desplegada el 12/11/2026, verificada 38/38. **Sin despliegues ni transferencias desde entonces** |
| Repositorio Git | no (`git rev-parse` falla): la reversión se hace con copias en `versiones/` y `.backups/` |
| Intérprete | Python 3.14.7 (`/usr/local/bin/python3`), Node 24 |
| Pruebas | ver sección 4 |

> **Nota del 21/11/2026 (misión `SEO-MANUAL-PUBLICO-001`, v3.20.22).** La tabla de
> arriba quedó desfasada: el estado real hoy es **local 3.20.22** (esta misión) y
> **producción 3.20.21 intacta**, desplegada el 20/11/2026 y reiniciada por el
> propietario en OuiPanel (`/health` → 3.20.21). Sin repositorio Git: la
> recuperación sigue siendo por copias (`versiones/SEO-MANUAL-PUBLICO-001/copia_pre/`
> con SHA-256). Lo hecho en esta versión está en `CHANGELOG.md` v3.20.22 y en
> `versiones/SEO-MANUAL-PUBLICO-001/INFORME.md`. Ese mismo día se **desplegó en
> producción** el frontal de la misión `SEO-MANUAL-PUBLICO-001` (3 ficheros, SFTP
> verificado por SHA-256, sin reinicio; `version.txt` no se subió, así que
> `/health` sigue dando 3.20.21 con el backend de 3.20.21). Registro en
> `REGISTRO-DESPLIEGUE-SEO-MANUAL-PUBLICO-001.md` y copia previa en
> `versiones/SEO-MANUAL-PUBLICO-001/backup_remoto_pre_v3.20.22/`.

> **Nota del 21/11/2026 noche (misión de corrección integral, v3.20.23).**
> Estado real: **local y producción en 3.20.23**. Desplegados 12 ficheros por SFTP
> (verificados por SHA-256, uno por sesión) y **reinicio hecho por el propietario en
> OuiPanel**; `/health` → 3.20.23. Incluye: el fallo crítico `NameError: _es_ingles`
> de `traductor.py` (HTTP 500 en `/imagen/generar`), resuelto con el módulo hoja
> `backend/prompt_idioma.py`; el respaldo local de Argos en Novedades con aviso
> honesto de traducción incompleta (`nov_sin_traducir`); y los seis arreglos de
> infraestructura de pruebas (`backend/fixtures.py`, rutas absolutas, código de
> salida 2 para «limitación del entorno», claves i18n reales). Registro:
> `REGISTRO-DESPLIEGUE-v3.20.23.md`; copia previa:
> `versiones/BACKUP-PRE-V3.20.23-20261121/`. Pendiente conocido (ajeno a esta
> misión): `pruebas_auth_oauth` 7.3, carrera real de `/api/auth/nombre`, que falla
> igual con el código original.

## 2. Credenciales (estado tras la intervención del 14/11/2026 22:00)

| Credencial | Dónde vive | Quién la usa | Estado |
|---|---|---|---|
| NVIDIA (A) | `backend/secrets/lds_nvidia_key` (0600) | `editorial_analisis`, `literario_analisis` (vía `clave_nvidia`) | vigente, **sin rotar** (bloqueo documentado) |
| NVIDIA (B) | Llavero de macOS `ia_nvidia` | `ocr_orquestador` (OCR profundo) | vigente, **sin rotar** |
| Groq | `backend/config_ia.json` → `groq_api_key` (0600) | IA de Escritor | vigente; **expuesta en dos `.tar.gz` antiguos que ya están saneados** |

Rutas de lectura: variable `LDS_NVIDIA_CLAVE`, alternativa `NVIDIA_API_KEY`,
fichero `<LDS_DATOS>/secrets/lds_nvidia_key`, y el Llavero para el OCR profundo.
**Ninguna credencial se ha impreso ni copiado a ningún documento.**

## 3. Continuidad: qué existe y qué se hizo el 14/11/2026

- **Paquete limpio recuperable:** `versiones/paquete_v3.17.1_local_20261114_210039/`
  (**manifiesto 197/197 verificado**; sin `uploads/`, `secrets/`, `datos/`, sin
  JSON de datos, sin `.bak`/`.pyc`).
- **Copias verificadas:** `copia_pre_cierres_v3.17.0_20261114_163427` (196/196),
  `copia_pre_cred_cierre_v3.17.1_20261114_215056` (245/245),
  `copia_pre_saneamiento_v3.16.0_20261114_074811` (1428/1428).
- **Acta de la limpieza:** `versiones/EVIDENCIA-LIMPIEZA-SECRETOS-20261114.md`
  (qué se eliminó, por qué, con qué alternativa; solo huellas, sin secretos).
- **Eliminados** (contenían la credencial y datos): cinco paquetes
  `paquete_v3.16.0_local_20261113_043039/070035/081838`,
  `paquete_v3.16.0_local_20261114_042348` y
  `paquete_v3.17.0_local_20261114_095402`.
- **Saneados en el sitio:** `copia_pre_saneamiento`, `.backups/libraryds_integrado_v1.8.0`,
  `.backups/libraryds_pre_deploy_v2.7.0` y `.backups/libraryds_pre_mejoras_20261104`
  (repack sin credenciales ni datos; recuperación de código conservada).
- **Datos legítimos intactos en el árbol:** `uploads/` (1126),
  `datos/` (11), `config_ia.json`, `secrets/`, cuentas y sesiones locales.

## 4. Pruebas: estado real (no se repiten las ya cerradas)

| Batería | Resultado | Nota |
|---|---|---|
| literario | **70/70** | fixtures recuperadas (v3.17.1) |
| dom_traduccion | **20/20** | árbol UI + servidor aislado |
| No AI Slop | **36/36** y **12/12** | backend y frontal |
| ocr_profundo `--lento` | **18/18** | 618 s; horizonte corregido |
| Escritor (b1–b5) | 362/362 | |
| Frontal total | 395/395 | |
| Regresión, aislamiento, auth_oauth, i18n, traducción, consolidación, corrección, editorial, free_trial, cierre_correccion, auditoría, clave_nvidia, manual, v3141, ia_asincrona, v270, calidad_ia, ocr_backend/flujo/local/orquestador | todas en verde | detalles en `CHANGELOG.md` v3.17.1 |
| OCR local (motor real) | 7 omitidas | falta `onnxruntime` para Python 3.14 |
| IA con motor real | no ejecutada | coste no autorizado |
| `ocr_profundo` post-arreglo | no reejecutada | coste real; validado por simulación |

**En esta misión no se ejecutó ninguna prueba con coste ni se repitieron las
cerradas**; solo se comprobó que la aplicación arranca y lee las credenciales
sin llamar a la API (health 3.17.1, `/` 200, `clave_nvidia.disponible()` y
`ocr_orquestador.nvidia_disponible()` → true).

## 5. Próxima tarea registrada

`NOAISLOP-ESC-001` — ampliar No AI Slop a la pestaña Escritor (**solo estudio**;
no implementada). Especificación en
`COLA-TRABAJO-ESPECIFICACIONES/no-ai-slop-escritor.md`.

## 6. Recuperación y reversión

Procedimiento completo y actualizado en `REVERSION.md`. En resumen: copia de
seguridad previa verificable → restaurar `backend/ frontend/ pruebas_frontend/`
desde el paquete elegido → ejecutar `pruebas_regresion`, `pruebas_escritor` y
`pruebas_calidad_ia`. Los datos NO están en los paquetes (se respaldan aparte,
con 0600/0700, y nunca entran en un paquete).