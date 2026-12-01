# LIBRARYDS — FICHA DE TAREA
# Consultas IA · la distribución en pantalla grande (Mac) no es la adecuada

Identificador: `CONSULTAS-DISTRIBUCION-001` · Estado final: **COMPLETADA**

## 1. Qué se pedía

«La distribución en pantalla grande (Mac) no es la adecuada.»

## 2. Qué se hizo (resumen)

El contenido va centrado con un ancho máximo de 1180 px: la distribución es la misma en pantalla grande y las columnas quedan proporcionadas.

## 3. Trazabilidad

- 19/11/2026: encargo recibido y archivado (con la captura del propietario)
- 19/11/2026: MEDIDO antes — 1317 px de contenido sin límite, columnas de 572 y 726 px y líneas de texto larguísimas
- 19/11/2026: RESUELTO — `.app-main { max-width: 1180px; margin-inline: auto }`; medido después: contenido de 1180 px CENTRADO (117 px a cada lado), columnas de 468 y 596 px y la línea más larga en 696 px
- 19/11/2026: prueba nueva en pruebas_frontend/consultas_layout.js (0 fallos)
- 19/11/2026: MEDIDO antes — 1317 px de contenido sin límite; después — 1180 px CENTRADO (117 px a cada lado), columnas de 468 y 596 px
- 19/11/2026: v3.20.13 empaquetada y SUBIDA a produccion (22/22 por hash)

## 4. Criterios de aceptación

- Proporciones correctas medidas en pantalla ancha (Mac)
- Sin columnas estiradas ni espacios muertos; resultado legible
- Y sin romper la distribución en pantalla estrecha

---
*Ficha generada el 19/11/2026 a partir del registro de la tarea en `cola.json`.
El relato completo de cada sesión queda en `CHANGELOG.md` y `PROGRESO.md`.*
