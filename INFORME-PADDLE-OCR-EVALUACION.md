# Evaluación PaddleOCR frente a Tesseract — LibraryDS

**Misión:** `PADDLE-OCR-EVAL-001` · **Estado:** evaluación **NO EJECUTADA** en el
servidor real (bloqueo de ejecución, explicado abajo). Lo que aquí se afirma está
comprobado; lo que no, se dice.

## 1. Por qué no está ejecutada (y no se simula)

| Vía | Resultado |
|---|---|
| SSH al hosting | **Cerrado**: `exec request failed on channel 0` (SFTP-only) |
| Consola web de OuiPanel | **No ejecuta**: cargada con la sesión del propietario el 19/11/2026, `echo hola > ~/pc.txt` **no creó el fichero** (comprobado por SFTP). Muestra los registros de gunicorn pero no atiende comandos |
| Tareas planificadas de OuiPanel | **Sin campo de comando**: en modo simple y experto solo hay nombre, activar y los cinco campos del cron. No permiten lanzar scripts propios |
| Ejecutar en el Mac del propietario | **Prohibido** por el propio encargo (y el Mac va justo de recursos) |

**Dato útil recogido en el intento:** la app corre con **Python 3.13.18** (`/home/container/
LibraryDS-OuiHeberg`, `LDS_DATOS=/datos`, gunicorn con 1 worker y 4 hilos en el puerto 3276) y
la memoria en vivo marcaba **0,21 GB**. Ese último dato es una advertencia seria para PaddleOCR:
sus modelos necesitan del orden de 1–2 GB de RAM, muy por encima de lo que este servidor
parece tener libre ahora mismo.

Sin ejecución real no se inventan porcentajes de CER/WER, tiempos ni consumo.
La medición queda **pendiente** de una vía de ejecución.

## 2. Lo que SÍ está comprobado

- **Coste y licencia.** PaddleOCR es de código abierto (Apache-2.0) y los modelos
  se descargan sin coste por página: encaja con la regla de coste 0 del proyecto.
- **Compatibilidad sobre el papel (no supuesta).** `paddlepaddle 3.3.1` publica
  rueda **CPU** para `cp313 / manylinux / x86_64` (≈ 186 MB), que es el perfil de
  un alojamiento Python 3.13 en Linux x86_64 como el de OuiHeberg. No necesita
  GPU para los modelos `*_mobile`.
- **Tamaño de la descarga.** Unas 500 MB con dependencias (PaddleOCR trae
  OpenCV, Pillow, NumPy…), más 10–20 MB por modelo. El script de evaluación mide
  el disco real antes y después y **se niega a instalar si queda menos de 2 GB**.
- **Tesseract sigue siendo el motor del flujo.** La evaluación no sustituye nada:
  el OCR actual (extracción convencional + Tesseract) sigue intacto y operativo.

## 3. Lo que haría el script cuando se pueda ejecutar

Ya está escrito, probado y **subido al servidor** (`~/eval_paddle.py`, verificado
por SHA-256):

```
cd ~ && python3 -u eval_paddle.py
```

Informa del entorno (RAM, CPU, disco, versión de Tesseract), genera seis páginas
sintéticas **con texto de referencia conocido** (limpia, con ruido de escaneo y
torcida), mide **CER/WER y tiempo** de Tesseract y de PaddleOCR, y mide la RAM
pico. No toca la app, ni Gunicorn, ni los modelos de Tesseract, ni reinicia nada.

## 4. Recomendación con lo que hay hoy

1. **No cambiar el motor del flujo.** Tesseract sigue siendo la opción
   predeterminada: funciona, no cuesta y no añade ~500 MB al servidor.
2. **PaddleOCR es candidato real, no descartable**, y es la mejora más probable
   en escaneos difíciles (torcidos, ruidosos, varias columnas): es para lo que
   está diseñado. Pero **la decisión necesita la medición**, no esta lectura.
3. **Cuándo repetir la medición:** en cuanto haya una vía de ejecución —
   consola de OuiPanel arreglada (recargar la pestaña, probar otro navegador o
   sin extensiones), tarea programada del panel, o acceso SSH si OuiHeberg lo
   habilita. El script ya está allí: es una orden.

## 5. Si el propietario autoriza medir fuera del servidor

El encargo prohíbe medir en el Mac. Si el propietario levantara esa prohibición
para una **prueba de concepto acotada** (una sola página, entorno aislado, datos
anonimizados), se obtendrían tiempos y CER/WER orientativos — que no sustituyen
la medida en el servidor real, pero adelantan la decisión.
