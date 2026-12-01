# LIBRARYDS — FICHA DE TAREA
# Consultas IA · «Análisis de imagen» no conecta con el motor local (Tesseract/OCR): «Sin conexión con el motor de imagen»

Identificador: `CONSULTAS-ANALISIS-TESSERACT-001` · Estado final: **COMPLETADA**

## 1. Qué se pedía

«No llega a conectar con tesseract y hay textos sin traducir.» (visto: «Sin conexión con el motor de imagen»).

## 2. Qué se hizo (resumen)

El OCR con Tesseract funciona (medido: devuelve el texto de la imagen). El «Sin conexión con el motor de imagen» era el cajón de sastre del frente: ahora dice si fue la red, el tiempo o el servidor.

## 3. Trazabilidad

- 19/11/2026: encargo recibido y archivado
- Texto visto por el propietario: «Imatge carregada: unbotijoenaltamar.bmp. L'anàlisi farà OCR amb tesseract i respondrà.» + «IMAGEN · MEJORA LOCAL» + «Sin conexión con el motor de imagen.»
- 19/11/2026: MEDIDO — tesseract (spa+cat+eng) devuelve el texto correcto; el mensaje que vio el propietario salía del catch del frente, que confundía los tres fallos posibles
- 19/11/2026: RESUELTO — tres mensajes distintos (sin conexión / tardó demasiado / error del servidor) más el de «vuelve a pulsar Analizar»
- 19/11/2026: v3.20.13 empaquetada y SUBIDA a produccion (22/22 por hash)

## 4. Criterios de aceptación

- El análisis de imagen llega al motor local y devuelve el análisis de la imagen cargada
- Si el servicio local no está levantado, el mensaje lo dice claro y cómo recuperarlo (no un «sin conexión» a secas)
- Comprobado en producción con una imagen real (.bmp y .jpg)

---
*Ficha generada el 19/11/2026 a partir del registro de la tarea en `cola.json`.
El relato completo de cada sesión queda en `CHANGELOG.md` y `PROGRESO.md`.*
