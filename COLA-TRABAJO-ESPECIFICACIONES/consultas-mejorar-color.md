# LIBRARYDS — FICHA DE TAREA
# Consultas IA · «Restaurar + color» no colorea la imagen

Identificador: `CONSULTAS-MEJORAR-COLOR-001` · Estado final: **COMPLETADA**

## 1. Qué se pedía

«En Millorar la imatge, la opción de Restaurar + color, no colorea la imagen. Debes investigar los motores y las IA utilizados en DetectStudio.»

## 2. Qué se hizo (resumen)

«Restaurar + color» colorea con el motor de IA (el mismo de DetectStudio) y, si no está activo, lo dice con la ruta exacta para activarlo. Ya no devuelve la misma foto en gris haciendo como que sí.

## 3. Trazabilidad

- 19/11/2026: encargo recibido y archivado (con la captura del propietario)
- 19/11/2026: CAUSA MEDIDA — en local «colorear» era subir la saturación, y una foto en blanco y negro no tiene saturación que subir
- 19/11/2026: pruebas nuevas: 46/46 en pruebas_servicios_externos.py
- 19/11/2026: v3.20.13 empaquetada y SUBIDA a produccion (22/22 por hash)

## 4. Criterios de aceptación

- «Restaurar + color» devuelve la imagen coloreada de verdad
- Si el motor no puede colorear, se dice en lugar de devolver la original
- Probado con una foto en blanco y negro real

---
*Ficha generada el 19/11/2026 a partir del registro de la tarea en `cola.json`.
El relato completo de cada sesión queda en `CHANGELOG.md` y `PROGRESO.md`.*
