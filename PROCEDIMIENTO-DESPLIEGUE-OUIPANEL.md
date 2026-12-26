# Procedimiento de despliegue en OuiHeberg (preparado, NO ejecutado)

**Estado actual:** local v3.6.0 (Corrección multilingüe + OCR integrado) ·
remoto OuiHeberg v3.0.8 · Raspberry Pi v3.0.3 intacta.

> **No se ha desplegado nada. Este documento es el procedimiento para cuando
> el propietario lo autorice expresamente.**

## 1. Requisitos previos

- Acceso SFTP al servicio #75382 (datos en el Llavero de macOS, contraseña de
  Internet «OuiHeberg LibraryDS SFTP», servidor `gm59-mrs.ouiheberg.com`,
  puerto 2022).
- Acceso a OuiPanel (panel de gestión) para pulsar **Reinstalar** y **Reiniciar**.
- Copia de seguridad previa: en OuiPanel, *Copias de seguridad* → crear una
  manual antes de tocar nada (hay 5 plazas incluidas).

## 2. Qué cambia respecto a v3.0.8

| Área | v3.0.8 (remoto) | v3.6.0 (local) |
|---|---|---|
| Corrección | diccionario de 86.000 palabras + 171 excepciones a mano | léxico de 300.000 palabras, 42 reglas, capa morfológica y sintáctica |
| Multilingüe | no existía | detección de idioma y enrutamiento (10 idiomas probados) |
| OCR en servidor | no existía | pypdfium2 + RapidOCR, 13,1 MB de modelos dentro de la rueda |
| Dependencias | 8 paquetes | + `pypdfium2`, `rapidocr-onnxruntime` |

## 3. Ficheros que hay que subir (por SFTP, a `/LibraryDS-OuiHeberg/`)

```
backend/app.py                    (corregido, integración OCR + corrección)
backend/correccion.py             (nuevo: motor lingüístico)
backend/capa_linguistica.py       (nuevo: capa previa)
backend/sintaxis.py               (nuevo: oraciones y sujetos)
backend/morfologia.py             (nuevo: conjugación generada)
backend/ocr_local.py              (nuevo: OCR del servidor)
backend/version.txt               → 3.6.0
frontend/index.html               (con ?v=3.6.0)
requirements.txt                  (con las dos dependencias OCR)
```

Los datos (`/datos/`) **no se tocan**: usuarios, sesiones y documentos se
mantienen.

## 4. Pasos

1. **Copia de seguridad en OuiPanel** (botón *Copias de seguridad*).
2. **Subir los ficheros** de la tabla anterior por SFTP, conservando rutas.
3. **Comprobar MD5** de cada fichero subido (descargar y comparar).
4. **OuiPanel → Reinstalar**: instala `pypdfium2` y `rapidocr-onnxruntime`
   desde `requirements.txt`. **Los modelos ONNX van dentro de la rueda: no se
   descarga nada en cada arranque.**
5. **Reiniciar** la aplicación.
6. **Comprobar**:
   - `GET /health` responde y `version` es 3.6.0.
   - Cargar un PDF normal → NO debe marcarse OCR.
   - Cargar un PDF escaneado → texto reconocido y motor declarado.
   - Corrección: cargar un texto con errores → los detecta.
7. **Si algo falla**, revertir con el botón *Volver a esta versión* de OuiPanel
   (guarda el historial de despliegues) o con la copia manual del paso 1.

## 5. Reversión

- **Opción A (recomendada):** OuiPanel → Historial de despliegues →
  *Volver a esta versión* (vuelve a v3.0.8 sin tocar `/datos/`).
- **Opción B:** restaurar la copia manual del paso 1.
- **Opción C:** desactivar solo el OCR sin revertir: subir `backend/ocr_local.py`
  con `fijar_config` desactivado, o dejar `requirements.txt` sin las dos
  dependencias (el módulo degrada solo y la app arranca igual).

## 6. Persistencia de los modelos

Los tres modelos ONNX (detección, reconocimiento, clasificación de líneas,
13,1 MB en total) viajan **dentro de la rueda `rapidocr-onnxruntime`**, es
decir dentro del paquete Python que OuiPanel instala. No están en `/datos/`,
no se descargan en cada petición y sobreviven a reinicios y actualizaciones
porque se reinstalan con `pip install -r requirements.txt`.

## 7. Lo que NO se ha tocado

- Raspberry Pi (`libraryds.duckdns.org:5002`, add-on `local_libraryds`).
- DNS, dominios, Proxy Manager, certificados.
- Usuarios, sesiones y documentos de `/datos/`.
- `libraryds2.duckdns.org` y otras instalaciones antiguas.
