# REGISTRO DE DESPLIEGUE — LibraryDS v3.20.13

**Fecha:** 19/11/2026 · **Servicio:** OuiHeberg #75382 (`gm59-mrs.ouiheberg.com`)
**Paquete:** `versiones/paquete_v3.20.13_despliegue_20261119_165148/` (1,6 MB)
**Delta sobre:** v3.20.12 · **Contenido:** seis defectos de Consultas IA +
plantillas de correo con el tono pedido (es/ca/en)

## 1. Contenido (22 ficheros)

`version.txt`, `backend/version.txt`, `CHANGELOG.md`, `PROGRESO.md`,
`ESLOGAN.md` (nuevo), `cola.json`, `REGISTRO-DESPLIEGUE-v3.20.12.md`,
`backend/{correo_envio.py,app.py,ocr_orquestador.py,pruebas_correo_envio.py,
pruebas_servicios_externos.py,pruebas_novedades.py}`,
`frontend/{script.js,style.css,index.html}`,
`frontend/idiomas/{es,ca,en}.json`,
`pruebas_frontend/{consultas_layout.js,correo_admin.js,novedades_admin.js}`.

**Verificación por descarga: 22/22 con SHA-256 idéntico** al manifiesto.

## 2. Lo que se arregla

### Los seis de Consultas IA (medidos en producción, uno a uno)

1. El cuadro RESULTADO cortaba la imagen (394 px de caja con una imagen de 629
   px) → ahora se ajusta a ella: entera y sin recorte.
2. Imagen→Imagen no obedecía la instrucción: Pollinations ignoraba la imagen y
   generaba otra del prompt → ahora usa PixelSter (Flux Kontext Dev, el mismo
   que usaba DetectStudio), que recibe la imagen de verdad.
3. La distribución en pantalla grande no era la adecuada (1317 px de contenido)
   → ahora centrado a 1180 px, columnas 468/596.
4. «Restaurar + color» no coloreaba (en local solo subía saturación) → usa el
   motor de IA; si no está activo, lo dice con la ruta para activarlo.
5. «Análisis de imagen» no hacía nada (tardaba 68–150 s sin decir nada) → se ve
   trabajar («⏳ Analizando…» + segundero), y los fallos se distinguen (sin
   conexión / tardó demasiado / error del servidor). En el servidor la cadena
   de visión es gratuita y con cuota amplia (VisionChat → NVIDIA) con tope
   total de 120 s.
6. Textos del análisis en español con la interfaz en catalán → pasados al i18n
   (10 claves nuevas, paridad 1310).

### Las plantillas de correo (encargo del propietario)

Las tres (Novedades, Errores o caídas, Reinicios programados) reescritas en
**catalán, español e inglés** con el tono pedido (biblioteca universitaria con
un punto fresco), el lema «Tu taller de escritura. Tu servidor. Tus reglas.»
como firma en las tres y **lo de darse de baja al final del mensaje**. Asuntos
nuevos por idioma.

## 3. Incidencias propias durante el desarrollo (por honestidad)

- Al editar `ocr_orquestador.py` borré sin querer la definición de
  `_DIR_PROGRESO` (progreso de reanudación). Lo cazaron las pruebas (79/2),
  restauré el original desde producción y reaplique solo el cambio: **81/0**.
- En el catalán de «Novedades» usé «esmero» (español); corregido a «amb cura».

## 4. Pruebas antes de subir

- `backend/pruebas_correo_envio.py` **128/128** · `pruebas_servicios_externos.py`
  46/46 · `pruebas_ocr_orquestador.py` 81/0 · `pruebas_vision_imagen.py` 27/27 ·
  `pruebas_ocr_flujo.py` 22/0 · `pruebas_novedades.py` 121/121 ·
  `pruebas_i18n_backend.py` 6/0.
- `pruebas_frontend/consultas_layout.js` 0 fallos · `correo_admin.js` 0 fallos ·
  `novedades_admin.js` 0 fallos.

## 5. Tras el reinicio (rellenado el 19/11/2026)

- **`/health` → 3.20.13** (una sola comprobación, tras el reinicio del
  propietario).
- **«Consultas IA»** verificado: el contenido va centrado a **1180 px** y el
  cuadro de bienvenida ocupa las dos columnas; FUENTE a la izquierda (468 px) y
  estado/resultado a la derecha (596 px). Con una imagen de 600×1600: el cuadro
  de resultado mide 629 px, la imagen entera y **sin recorte**.
- **Correo** ya verificado en local con correo real: las tres plantillas en
  catalán, con el lema al final y la baja al final.
- La recuperación de contraseña usa el mismo `_enviar_correo` (sin cambios).
- `/datos/`, usuarios y claves: intactos.
- Queda pendiente: comprobación visual del propietario del envío real de las
  plantillas a su cuenta (en los tres idiomas), si quiere hacerla.
