# LIBRARYDS — FICHA DE TAREA
# Consultas IA · Imagen → Imagen no obedece la instrucción (no transforma la imagen cargada)

Identificador: `CONSULTAS-IMG2IMG-001` · Estado final: **COMPLETADA**

## 1. Qué se pedía

«La IA no devuelve correctamente lo que se le pide. He pedido: convertir la imagen en personajes del futuro. Debes investigar los motores y las IA utilizadas en DetectStudio para aplicar estos cambios.»

## 2. Qué se hizo (resumen)

Imagen → Imagen usa PixelSter (Flux Kontext Dev, el mismo motor que usaba DetectStudio), que de verdad recibe la imagen. Si no está activo o falla, lo dice: ya no devuelve una imagen nueva que ignora la del usuario.

## 3. Trazabilidad

- 19/11/2026: encargo recibido y archivado (con la captura del propietario)
- 19/11/2026: CAUSA MEDIDA — con imagen cargada se seguía usando Pollinations, que recibe la imagen por la URL (`&image=…`) y la ignora si no es minúscula: generaba una imagen NUEVA solo con el prompt (el propietario pidió «personajes del futuro» y recibió un callejón con niebla)
- 19/11/2026: RESUELTO — con imagen cargada, el primer y único camino es PixelSter (`imageBase64` por POST); si no está activo → error honesto que explica cómo activarlo; si falla → 503 con el motivo. Nunca se degrada a una imagen que no es la del usuario
- 19/11/2026: el campo «modelo» dice el motor real («PixelSter (Flux Kontext Dev)»)
- 19/11/2026: pruebas nuevas en pruebas_servicios_externos.py: 44/44 (motor declarado, error honesto sin PixelSter, y fallo sin disfrazar de éxito)
- 19/11/2026: CAUSA MEDIDA — con imagen cargada se seguía usando Pollinations, que recibe la imagen por la URL y la ignora si no es minúscula
- 19/11/2026: pruebas nuevas en pruebas_servicios_externos.py: 46/46
- 19/11/2026: v3.20.13 empaquetada y SUBIDA a produccion (22/22 por hash)

## 4. Criterios de aceptación

- La imagen cargada se transforma siguiendo la instrucción escrita (no se genera una imagen nueva ignorando la original)
- Se declara con honestidad si el motor elegido no admite imagen de entrada
- Probado con una imagen real y una instrucción real del propietario

---
*Ficha generada el 19/11/2026 a partir del registro de la tarea en `cola.json`.
El relato completo de cada sesión queda en `CHANGELOG.md` y `PROGRESO.md`.*
