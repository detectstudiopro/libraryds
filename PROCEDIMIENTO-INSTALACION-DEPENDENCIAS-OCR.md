# Instalación de las dependencias de OCR en OuiHeberg #75382

**Estado: procedimiento corregido el 9 nov 2026. La vía CRON se descartó.**

## Por qué se descarta la CRON

OuiPanel V4 → Configuración → Planificación **solo tiene campos de frecuencia**
(minuto, hora, día del mes, mes, día de la semana), en modo simple y en modo
experto. **No hay ningún campo para escribir un comando.** Por tanto no se puede
ejecutar un comando arbitrario desde la Planificación. La planificación sirve
para acciones del propio servicio (rearranques, informes), no para comandos
libres: la documentación de OuiHeberg la describe como «Task scheduler —
recurring script, daily report, nightly restart», y confirma que **no se puede
ejecutar código desde la interfaz**: «Can I run code directly from the
interface? No.»

## Cómo se instalan realmente los paquetes Python (documentación oficial)

Dos mecanismos documentados, ninguno de los cuales necesita la Planificación:

1. **«Add them to your requirements.txt and restart the application: the
   packages are installed at startup.»**
   El panel ejecuta `pip install -r requirements.txt` **al arrancar** la
   aplicación. Como `requirements.txt` de v3.6.0 ya está subido y ya contiene
   `pypdfium2==5.15.1` y `rapidocr-onnxruntime==1.2.3`, **un rearranque normal
   instala las dependencias**.

2. **Sección «ADDITIONAL PYTHON PACKAGES»** (OuiPanel → Configuración): se
   escriben los nombres de los paquetes separados por espacios y se pulsa
   **Reinstall**. Es el mecanismo pensado para instalar paquetes puntuales.

Ninguno de los dos es «Reinstalar el servidor», así que **no se pulsa ese
botón** y no hay riesgo de que se vuelva a extraer el ZIP original.

## Qué hacer, en orden

### Paso 1 — Rearrancar la aplicación (esto instala las dependencias)

En OuiPanel → **Consola**, pulsar **Reiniciar** (o **Iniciar** si está parada).

No hace falta pegar ningún comando: el panel ejecuta por dentro
`pip install -r requirements.txt` con el `requirements.txt` de v3.6.0.

Qué esperar en la consola del panel:

```
Collecting pypdfium2==5.15.1
Collecting rapidocr-onnnruntime==1.2.3
...
Successfully installed numpy-2.5.4 onnxruntime-1.23.2 opencv-python-headless-...
    pypdfium2-5.15.1 pyclipper-... rapidocr-onnxruntime-1.2.3 shapely-...
[INFO] Listening at: http://0.0.0.0:3276
[INFO] Booting worker with pid: ...
```

### Paso 2 — Avisar para verificar

Sin cerrar nada, avisar. Se comprueba, por SFTP y **sin tocar nada**:

- que existen `/home/container/.local/lib/python3.13/site-packages/` con
  `onnxruntime`, `pypdfium2`, `cv2`, `numpy`, `pyclipper`, `shapely` y
  `rapidocr_onnxruntime`;
- `/health` → HTTP 200 y `version: 3.6.0`;
- que `/correccion` responde con el motor nuevo
  (`léxico … + N reglas contextuales`) y ya no con el antiguo;
- subida de PDF normal, escaneado y mixto, con OCR real;
- que el original queda intacto (MD5 local == MD5 en `/datos/uploads`).

### Paso 3 — Si las dependencias NO aparecieran

Solo en ese caso: OuiPanel → Configuración → **ADDITIONAL PYTHON PACKAGES**,
escribir `pypdfium2 rapidocr-onnxruntime` y pulsar **Reinstall**. Después,
volver al Paso 2.

## Por qué es seguro

| Riesgo | Respuesta |
|---|---|
| Borrar ficheros de la aplicación | No: `pip install` solo instala paquetes |
| Perder `/datos/` | No: `LDS_DATOS=/home/container/datos`, fuera del código |
| Quedarse sin servicio si algo falla | No: si la instal falla, el panel rearranca la versión anterior |
| Binarios incompatibles | No: Python 3.13, glibc ≥ 2.34 (medido en las ruedas instaladas); ambas ruedas tienen publicada versión `cp313 manylinux x86_64` |
| ROM/SSD insuficiente | No: plan Alpha = 15 GB; las dependencias ocupan ~200 MB |

## Cuándo es seguro rearrancar Gunicorn

En cuanto se confirme que los paquetes están instalados, o directamente: el
rearranque es la operación normal del panel y es precisamente la que activa
v3.6.0 (ahora mismo Gunicorn todavía tiene el código v3.0.8 en memoria).
