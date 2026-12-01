# LIBRARYDS — FICHA DE TAREA
# Consultas IA · el cuadro RESULTADO corta la imagen (Imagen → Imagen)

Identificador: `CONSULTAS-RESULTADO-001` · Estado final: **COMPLETADA**

## 1. Qué se pedía

«En consultas IA, el campo resultado en Imagen→Imagen se corta; con alargar el cuadro resultado al tamaño real de la imagen, se soluciona.»

## 2. Qué se hizo (resumen)

El cuadro RESULTADO se ajusta a la imagen en lugar de recortarla.

## 3. Trazabilidad

- 19/11/2026: encargo recibido y archivado (con la captura del propietario)
- 19/11/2026: RESUELTA — CSS: `.resultado-caja.con-imagen { max-height:none; overflow:visible }` e imagen con `max-height:74vh`; JS: `mostrarEnResultado()` marca la caja cuando el resultado lleva `<img`
- 19/11/2026: MEDIDO en el navegador con una imagen de 600x1600: comportamiento viejo → caja de 394 px con 629 px de imagen (RECORTADA); con el arreglo → caja de 629 px, imagen entera (563 px) y sin scroll interno
- 19/11/2026: prueba nueva en pruebas_frontend/consultas_layout.js (4 comprobaciones mas, 14 en total, 0 fallos)
- PENDIENTE: desplegar (se empaquetará con el resto de arreglos de la cola)
- 19/11/2026: MEDIDO en el navegador con una imagen de 600x1600: comportamiento viejo → caja de 394 px con 629 px de imagen (RECORTADA); con el arreglo → caja de 629 px, imagen entera (563 px) y sin scroll interno
- 19/11/2026: prueba nueva en pruebas_frontend/consultas_layout.js (0 fallos)
- 19/11/2026: v3.20.13 empaquetada y SUBIDA a produccion (22/22 por hash)

## 4. Criterios de aceptación

- La imagen generada se ve ENTERA, sin recorte, en cualquier alto de ventana
- El cuadro resultado se adapta al tamaño real de la imagen
- Sin regresión en los demás tipos de fuente (texto, análisis, mejorar)

---
*Ficha generada el 19/11/2026 a partir del registro de la tarea en `cola.json`.
El relato completo de cada sesión queda en `CHANGELOG.md` y `PROGRESO.md`.*
