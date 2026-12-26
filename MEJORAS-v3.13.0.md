# Mejoras v3.13.0 — Clave de NVIDIA desde fichero privado externo al código

**Estado: implementado y probado en LOCAL. NADA transferido a producción.**
**Producción sigue en v3.12.0. Este documento no autoriza ningún despliegue.**

Tarea derivada de `LIT-IA-001` (configuración segura de la clave de IA).
Trabajo **exclusivamente local**, como se ha indicado.

---

## 1. Diagnóstico del mecanismo actual (verificado, no supuesto)

| Aspecto | Situución encontrada |
|---|---|
| Dónde se leía la clave | Llavero de macOS mediante `security find-generic-password` (servicio `ia_nvidia`), codificado en `editorial_analisis.ia_editorial_disponible()` y `literario_analisis.ia_literaria_disponible()` |
| Puntos de uso | `app.py` (3 comprobaciones), `editorial_analisis.py` (función de disponibilidad + cabecera `Authorization`), `literario_analisis.py` (2 indicadores de disponibilidad + cabecera) |
| Problema real | `security` **no existe en el servidor** (OuiHeberg, Linux): la función devolvía `False`, la IA degradaba y las capas IA de Editorial y Literario no podían autenticarse |
| Hallazgo paralelo | `ocr_orquestador.py` tiene su propio `nvidia_disponible()` con el mismo patrón de Llavero → el OCR con visión **tampoco** puede autenticar en producción. **No se ha tocado** (módulo OCR, fuera de este encargo): queda anotado como mejora futura con el mismo mecanismo |
| Directorio de datos | `LDS_DATOS` → en producción `/home/container/datos` (usuarios, sesiones, configuración); por defecto `backend/` |
| Rutas que sirven ficheros | Frontal desde `LDS_FRONTEND`; documentos desde `<LDS_DATOS>/uploads` (`/archivos/<nombre>`, con `send_from_directory`, que bloquea `..`). **Ninguna alcanza `<LDS_DATOS>/secrets/`** |
| Arranque | `python3.13 -m gunicorn … wsgi:application` (comprobado: `Server: gunicorn` en el puerto 3276). No hay fichero de entorno (`.env` ni similar) en el contenedor |

## 2. Solución implementada

Módulo nuevo **`backend/clave_nvidia.py`** (hoja, sin dependencias, solo `os`):

- `clave_nvidia()` → clave efectiva o `None`.
- `disponible()`, `origen()`, `estado()`, `olvidar()`, `ruta_clave()`,
  `instalar(clave)` (solo para el procedimiento de instalación autorizado).
- **Origen 1 (prioridad): variable de entorno** `LDS_NVIDIA_CLAVE`, o en su
  defecto `NVIDIA_API_KEY`. Override explícito del operario; se conserva la
  compatibilidad total.
- **Origen 2: fichero privado** `<LDS_DATOS>/secrets/lds_nvidia_key`
  (`/home/container/datos/secrets/lds_nvidia_key` en producción).
- La prioridad es **entorno → fichero**. Si se quiere que el fichero mande
  siempre, basta no definir la variable.
- Fichero vacío, ilegible o sin permisos → se trata como «no hay clave»:
  **nunca lanza** y nunca filtra nada.
- La caché se sostiene en memoria del proceso; `olvidar()` la vacía (pruebas y
  rotación).

Cambios en los motores (una sola fuente de verdad):

| Fichero | Cambio |
|---|---|
| `backend/editorial_analisis.py` | `ia_editorial_disponible()` y la cabecera `Authorization` usan `clave_nvidia`; se retira la lectura del Llavero de macOS |
| `backend/literario_analisis.py` | igual, con la misma función compartida |

**No se ha tocado**: `ocr_orquestador.py`, `app.py` (salvo el `?v=`), el frontal,
ni ningún fichero de `/datos/`.

## 3. Archivos modificados o creados

| Fichero | Estado |
|---|---|
| `backend/clave_nvidia.py` | **NUEVO** (mecanismo de clave) |
| `backend/pruebas_clave_nvidia.py` | **NUEVO** (24 comprobaciones, solo local) |
| `backend/editorial_analisis.py` | modificado (usa `clave_nvidia`) |
| `backend/literario_analisis.py` | modificado (usa `clave_nvidia`) |
| `version.txt`, `backend/version.txt`, `frontend/index.html` | 3.13.0 + `?v=3.13.0` |
| `MEJORAS-v3.13.0.md`, `PROGRESO.md`, `COLA-TRABAJO.md`, `cola.json` | documentación y cola |

Copia local previa a los cambios:
`versiones/copia_local_secrets_pre_v3.13.0_20261111_003622/`
(`editorial_analisis.py` y `literario_analisis.py` originales).

**La clave real no está en ningún fichero del proyecto**: verificado buscando el
patrón `nvapi-` en el código, en el paquete desplegado y en la copia de
producción (0 resultados en todos). La única coincidencia en el disco es un
documento subido por ti en la instancia local (`backend/uploads/…api_keys.txt`),
que no es código, no se ha desplegado y no se ha abierto.

## 4. Pruebas ejecutadas (todas locales, con clave FICTICIA)

Batería: `LDS_IA_EDITORIAL=0 python3 backend/pruebas_clave_nvidia.py`
→ **24/24**.

| # | Requisito | Resultado |
|---|---|---|
| 1 | Lectura desde fichero privado | ✔ `secrets/lds_nvidia_key`, ruta bajo `LDS_DATOS` |
| 2 | Lectura desde variable de entorno | ✔ `LDS_NVIDIA_CLAVE` y también `NVIDIA_API_KEY` |
| 3 | Sin ninguna clave | ✔ `None`, aplicación en pie |
| 4 | Fichero vacío | ✔ se trata como «no hay clave» |
| 5 | Sin permisos de lectura | ✔ `None`, sin excepción |
| 6 | Nunca en registros | ✔ la clave ficticia no aparece en el `logging` |
| 7 | Ningún endpoint HTTP la devuelve | ✔ `/health`, `/`, `/idiomas/es.json`, `/literario_ia`, `/analyze_ia` |
| — | El fichero de secretos no es accesible por HTTP | ✔ `secrets/lds_nvidia_key`, `../secrets/...` (URL-encode) y traversal → sin fuga |
| 8 | Los errores no revelan el secreto | ✔ el motivo de error no contiene la clave |
| 9 | El motor NVIDIA se inicializa con clave de prueba | ✔ **prueba de transporte con credencial ficticia**: Step 5 respondió `HTTP 403 "Authorization failed"` en 0,27 s (la petición se construye y se envía bien). **No valida la clave real** |
| 10 | LibraryDS sigue sin NVIDIA | ✔ análisis literario íntegro; `ia_literaria` → `None` + «clave NVIDIA no disponible»; endpoint público responde `no_disponible` |
| 11 | Sin regresiones | ✔ `pruebas_literario.py` 65/65 · `pruebas_editorial.py` 105/0 (2 omitidas: buscan el DOCX original del manuscrito A, que no está en esa ruta — condición del entorno, no del cambio) · `pruebas_i18n_backend.py` 6/6 · `pruebas_regresion.py` 90/90 |

**Distinción honesta:** las pruebas con clave ficticia demuestran el
**transporte** y la **gestión de errores**. La **conexión real con la clave
verdadera** solo puede comprobarse en producción, una vez instalado el secreto.

## 5. Procedimiento exacto para instalar el secreto en OuiHeberg

> **No ejecutado.** Requiere tu autorización expresa. Nada de esto se ha
> transferido ni se transferirá hasta que la des.

La clave se instala **fuera del código y fuera del repositorio**, por SFTP, con
permisos restrictivos. Desde el Mac:

```bash
# 1 · comprobar que existe la clave local (NO mostrarla)
test -f ~/Desktop/nvidia.txt && echo "clave local presente"

# 2 · crear el directorio privado en el servidor y subir la clave tal cual,
#     sin pasar su valor por ningún comando que quede registrado
printf 'mkdir /datos/secrets\nchmod 700 /datos/secrets\nput ~/Desktop/nvidia.txt /datos/secrets/lds_nvidia_key\nls -l /datos/secrets\n' \
  | LDS_SFTP_PASS="$(security find-internet-password -s 'gm59-mrs.ouiheberg.com' -w)" \
    SSH_ASKPASS=/tmp/lds_askpass.sh SSH_ASKPASS_REQUIRE=force DISPLAY=:0 \
    sftp -P 2022 -oStrictHostKeyChecking=no -oUserKnownHostsFile=/dev/null \
    f5suqrs7.a31c7d6c@gm59-mrs.ouiheberg.com

# 3 · reforzar permisos (sftp no siempre los conserva): si el servidor los
#     deja en 644, el procedimiento del panel o el «Gestor de archivos»
#     permite fijar 0600 sobre el fichero y 0700 sobre el directorio.
```

Después:

1. **Desplegar v3.13.0** (4 ficheros de `backend/`: `clave_nvidia.py`,
   `editorial_analisis.py`, `literario_analisis.py`, `i18n.py` si cambia; el
   `version.txt`; y el frontal si se quiere el `?v=`). Un fichero por sesión
   SFTP, verificación por descarga + MD5.
2. **Reiniciar** el servicio (OuiPanel → Reiniciar): el backend Python cambia.
3. **Comprobar que la IA está activa sin revelar la clave**:
   ```bash
   curl -s -X POST https://libraryds.duckdns.org/literario_ia \
     -H 'Content-Type: application/json' \
     -d '{"texto":"Clara escribió todo lo que recordaba. Iker la miraba en silencio."}' \
   ```
   La respuesta debe traer `"ia"` con contenido (valoración, registro, voz) y
   `"motivo": null`. Si la clave no estuviera, seguiría devolviendo
   `"ia": null` y `"motivo": "no_disponible"` — que es la degradación correcta.
   **En ningún caso la respuesta incluye la clave** (comprobado en la batería).

### Reversión

1. Detener el servicio (OuiPanel).
2. Restaurar los ficheros anteriores desde
   `versiones/copia_local_secrets_pre_v3.13.0_20261111_003622/`
   (`editorial_analisis.py`, `literario_analisis.py`; `clave_nvidia.py` puede
   quedarse, es inerte si no se usa) y el `version.txt` a 3.12.0.
3. Si se quiere retirar por completo la clave: borrar
   `/datos/secrets/lds_nvidia_key` (el directorio puede permanecer).
4. Iniciar y comprobar `/health` y un análisis local.

## 6. Riesgos y limitaciones conocidos

1. **No hay verificación real de la clave en producción** hasta instalar el
   secreto y reiniciar (requiere tu autorización). Lo local prueba el
   transporte, no la autenticación.
2. **La copia de OuiPanel `antes-clave-NVIDIA` (482,3 MiB, etiquetada
   `standard`) no se presenta como garantía de restauración independiente**:
   el panel no confirma si es completa o incremental. La copia local de los
   ficheros modificados sí es completa y está verificada.
3. **`ocr_orquestador.py` sigue leyendo la clave del Llavero de macOS**: el OCR
   con visión no autenticará en producción hasta que se le aplique el mismo
   mecanismo. No se ha tocado por estar fuera del alcance autorizado.
4. **Gunicorn con `--timeout 180`**: una lectura de Step 5 muy larga puede ser
   cortada por el trabajador (medido: ~35 s en textos cortos, más en
   manuscritos largos). No se cambia el comando de arranque sin justificación
   técnica y autorización.
5. **Permisos del fichero en destino**: `sftp put` puede no preservar 0600;
   hay que confirmarlo tras la subida (paso 3 del procedimiento).

## 7. Versión

`3.12.0 → 3.13.0` (raíz y `backend/version.txt` sincronizados, `?v=` estampado).
**Producción: 3.12.0, sin modificar.**
