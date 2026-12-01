# LIBRARYDS — FICHA DE TAREA
# Consultas IA · mensajes del servidor sin traducir (salen en español con la interfaz en catalán)

Identificador: `CONSULTAS-I18N-BACKEND-001` · Estado final: **COMPLETADA**

## 1. Qué se pedía

«Hay textos sin traducir» en los mensajes del servidor de Consultas IA (salían en español con la interfaz en catalán).

## 2. Qué se hizo (resumen)

Los mensajes del análisis de imagen salen en el idioma activo: los del servidor ya venían traducidos y los del frente estaban escritos en español («IMAGEN · ANÁLISIS LOCAL», «Sin conexión…»).

## 3. Trazabilidad

- 19/11/2026: encargo recibido y archivado
- Visto por el propietario con la interfaz en catalán: «IMAGEN · MEJORA LOCAL» y «Sin conexión con el motor de imagen.»
- 19/11/2026: pasados al i18n los cinco textos del frente; 10 claves nuevas con paridad (1310 por idioma)
- 19/11/2026: v3.20.13 empaquetada y SUBIDA a produccion (22/22 por hash)

## 4. Criterios de aceptación

- Los mensajes que genera el backend en Consultas IA salen en el idioma activo (es/ca/en)
- Incluye los de error («Sin conexión con el motor de imagen», «IMAGEN · MEJORA LOCAL», avisos del OCR)
- Comprobado en catalán y en inglés, no solo en español

---
*Ficha generada el 19/11/2026 a partir del registro de la tarea en `cola.json`.
El relato completo de cada sesión queda en `CHANGELOG.md` y `PROGRESO.md`.*
